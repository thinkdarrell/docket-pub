"""The text of a city's archived agenda items against its agenda PDFs.

An archived Birmingham council meeting's stored items mostly hold the labels
of the city's video player, cut at about 255 characters, and not the text of
the agenda PDF the city publishes for the same meeting. This service lists the
meetings of a window (`list_window`), fetches each one's agenda PDF into a
cache directory, politely (`fetch_agendas`), and says what would change if
the PDF's text were written onto the stored rows (`plan_window`). Those three
write nothing to the database: `plan_window` reads in a transaction it
declares read-only. The rules of the match are `docket.analysis.agenda_match`'s.

The cache holds, per clip, `<clip>.pdf` and `<clip>.txt` (the PDF's text as
`extract_text_from_pdf` gives it, which is what ingest parses), or
`<clip>.skip`, one line saying why there is no text.

The writes are two. `apply_window` writes a plan's text onto the rows that
exist, one statement and one transaction per meeting, and inserts the items
the PDF holds and no row does; it never touches a row's id, `external_id`,
`item_number`, video time, `processing_status` or AI columns, and it appends
one line per meeting to a record file. `requeue` reads that record and sets
the changed rows of one meeting `pending` for the item pipeline;
`requeue_listing` says what is left to queue and what has been re-run, and
`requeue_and_run` queues one meeting, runs the counted item path on it, and
only then goes to the next.

With a record (`apply_window(..., record_path=FILE)`) the apply also writes,
for each meeting, a `pending` line before the transaction (the six columns of
every row before and after) and a `committed` line after it, each flushed
and synced to disk. `undo_record` reads that file and puts back every row
that still holds what the apply wrote, one transaction a meeting, and
`check_window` says per year what holds agenda text and what was left, and
whether every row a record names still holds what was written. `undo_record`
writes only when told to; `check_window` never writes.

Plan `birmingham-items-match-city-documents`, M3 (the reads) and M4 (the writes);
plan `birmingham-item-text-2008-2023`, M4 (the record, the undo and the check).
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import time
from collections.abc import Callable
from datetime import date, datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import psycopg2.extras
import requests

from docket.analysis import agenda_checks, agenda_match
from docket.analysis.agenda_parser import parse_agenda
from docket.analysis.minutes_parser import extract_text_from_pdf
from docket.config import AI_MAX_BATCH_SIZE
from docket.db import db
from docket.enrichment.hearings import read_hearing
from docket.services.enrichment import enrich_agenda_item

# The run stops, writing nothing, when the rows that carry an item marker and
# match no PDF item are more than this share of all rows that carry a marker,
# over every meeting of the window that was compared.
UNMATCHED_STOP_SHARE = 0.05
# A single meeting above this share is skipped and listed: its PDF is probably
# not the agenda the stored rows came from.
MEETING_SKIP_SHARE = 0.25

# In a window under the number-only guard, a year is held when the number-only rows the guard
# withholds are more than this share of the year's rows with a marker.
WITHHELD_HOLD_SHARE = 0.05

# Seconds after every request to the city, and the least a caller may ask for.
MIN_DELAY = 2.0

# Rows changed in meetings on or after this date are the AI re-run's count;
# rows before it keep their AI lines (the plan's Decision Log).
AI_RERUN_SINCE = date(2025, 1, 1)

# The apply does not start, and does not go on to the next meeting, while the
# database is larger than this: the production volume is 1 GB.
MAX_DATABASE_BYTES_TO_START = 800 * 1024 * 1024

# The statuses a re-queue takes. A `withdrawn` row has no AI lines to rewrite,
# a `cross_stage_conflict` row waits for an admin, and a skipped or failed row
# is not the re-queue's to revive.
REQUEUED_STATUSES = ("completed", "data_quality_skipped")

NO_AGENDA = "no agenda"
FETCH_FAILED = "fetch failed"
NOT_FETCHED = "not fetched"
NO_MARKER = "no marker found in the text"
NO_STORED_ITEMS = "no stored items"
SHARE_ABOVE = "unmatched share above 25%"
# The cached agenda file is, byte for byte, the meeting's cached minutes.
IS_THE_MINUTES = "agenda file is the minutes"
# The agenda-file check flagged the file and the flag skips: the caller said so,
# or the meeting would be given its items whole. The flags follow a colon.
AGENDA_FLAGGED = "agenda file flagged"
# The operator's ruling names the meeting: it is left out of the plan whole.
HELD_BY_RULING = "held by ruling"

# The report-only flags and the unexplained codes, for the command line, which calls
# this service and not the analysis layer.
REPORT_ONLY_AGENDA_FLAGS = agenda_checks.REPORT_ONLY_FLAGS
UNEXPLAINED_CODES = agenda_checks.UNEXPLAINED

# How many rows of each explained code the sample list holds for one year.
SAMPLE_ROWS = 20

_COLUMNS = ("title", "description", "is_consent", "sponsor", "dollars_amount", "topic")
_ENRICHED = ("sponsor", "dollars_amount", "topic")


def _city_id(cur, slug: str) -> int:
    cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"no municipality with slug {slug!r}")
    return row["id"]


def _window(cur, slug: str, since: date, until: date) -> list[dict]:
    cur.execute(
        """SELECT m.id, m.external_id, m.meeting_date, m.agenda_url
             FROM meetings m
            WHERE m.municipality_id = %s
              AND m.external_id ~ '^[0-9]+$'
              AND m.meeting_type = 'council'
              AND m.meeting_date >= %s
              AND m.meeting_date <= %s
            ORDER BY m.meeting_date DESC, m.id DESC""",
        (_city_id(cur, slug), since, until),
    )
    return [dict(row) for row in cur.fetchall()]


def list_window(slug: str, since: date, until: date) -> list[dict]:
    """The city's archived council meetings dated `since` to `until`, newest first.

    Archived means an all-digit `external_id` (a clip); each is returned as
    `{"id", "external_id", "meeting_date", "agenda_url"}`. An unknown city
    raises ValueError.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        return _window(cur, slug, since, until)


def _skip(cache_dir: Path, clip: str, reason: str) -> dict:
    (cache_dir / f"{clip}.skip").write_text(reason + "\n")
    return {"clip": clip, "status": "skipped", "reason": reason}


def fetch_agendas(
    meetings: list[dict],
    cache_dir: Path,
    seed_dir: Path | None = None,
    delay: float = MIN_DELAY,
    retry_skipped: bool = False,
) -> list[dict]:
    """Bring each meeting's agenda PDF and its text into the cache.

    One result per meeting, `{"clip", "status", "reason"}`, the status being
    `cached` (the text was already there), `seeded` (copied from
    `seed_dir/agenda-<clip>.pdf`), `fetched` (downloaded) or `skipped`. One
    request at a time, and `delay` seconds (never fewer than 2.0) after every
    request whatever came back. A meeting with no agenda link, an error
    status, no answer, a body that does not begin `%PDF-`, or a PDF whose text
    cannot be read is recorded as `<clip>.skip` holding the reason and is not
    asked for again unless `retry_skipped` is true.
    """
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)
    delay = max(float(delay), MIN_DELAY)
    results: list[dict] = []
    for meeting in meetings:
        clip = str(meeting["external_id"])
        text_path = cache_dir / f"{clip}.txt"
        skip_path = cache_dir / f"{clip}.skip"
        if text_path.exists():
            results.append({"clip": clip, "status": "cached", "reason": None})
            continue
        if skip_path.exists():
            if not retry_skipped:
                results.append({"clip": clip, "status": "skipped", "reason": skip_path.read_text().strip()})
                continue
            skip_path.unlink()

        status = "fetched"
        content: bytes | None = None
        seed = Path(seed_dir) / f"agenda-{clip}.pdf" if seed_dir is not None else None
        if seed is not None and seed.is_file():
            seeded = seed.read_bytes()
            if seeded[:5] == b"%PDF-":
                content, status = seeded, "seeded"
        if content is None:
            if not meeting.get("agenda_url"):
                results.append(_skip(cache_dir, clip, NO_AGENDA))
                continue
            try:
                response = requests.get(meeting["agenda_url"], timeout=60, allow_redirects=True)
                response.raise_for_status()
                content = response.content
            except requests.RequestException as exc:
                results.append(_skip(cache_dir, clip, f"{FETCH_FAILED}: {exc}"))
                continue
            finally:
                time.sleep(delay)
            if content[:5] != b"%PDF-":
                results.append(_skip(cache_dir, clip, f"{FETCH_FAILED}: the body is not a PDF"))
                continue

        try:
            text = extract_text_from_pdf(content)
        except Exception as exc:  # pdfplumber raises many kinds for a damaged file
            results.append(_skip(cache_dir, clip, f"{FETCH_FAILED}: the PDF's text could not be read: {exc}"))
            continue
        if status == "seeded":
            shutil.copyfile(seed, cache_dir / f"{clip}.pdf")
        else:
            (cache_dir / f"{clip}.pdf").write_bytes(content)
        text_path.write_text(text)
        results.append({"clip": clip, "status": status, "reason": None})
    return results


def _cached(cache_dir: Path, clip: str) -> tuple[str | None, str | None]:
    """The cached text of a clip's agenda, or the reason there is none."""
    text_path = cache_dir / f"{clip}.txt"
    if text_path.exists():
        return text_path.read_text(), None
    skip_path = cache_dir / f"{clip}.skip"
    if skip_path.exists():
        reason = skip_path.read_text().strip()
        return None, NO_AGENDA if reason == NO_AGENDA else FETCH_FAILED
    return None, NOT_FETCHED


def _hearing_change(old_title: str | None, new_title: str | None) -> str:
    old, new = read_hearing(old_title), read_hearing(new_title)
    if old is None and new is not None:
        return "newly_read"
    if old is not None and new is None:
        return "no_longer_read"
    if old is not None and new is not None and old.hearing_date != new.hearing_date:
        return "date_newly_found" if old.hearing_date is None else "date_differs"
    return "same"


def _unmatched_entry(match: agenda_match.RowMatch) -> dict:
    row = match.row
    pdf_title = match.parsed.title if match.parsed is not None else None
    differs = (
        agenda_match.first_difference(row["title"], pdf_title)
        if match.outcome in (agenda_match.TEXT_DIFFERS, agenda_match.TAIL_DIFFERS)
        else None
    )
    return {
        "id": row["id"],
        "outcome": match.outcome,
        "stored_title": row["title"],
        "pdf_title": pdf_title,
        "differs_at": differs["offset"] if differs else None,
        "stored_near": differs["stored_near"] if differs else None,
        "pdf_near": differs["pdf_near"] if differs else None,
    }


def _cached_minutes(minutes_cache_dir: Path | None, clip: str) -> str | None:
    """The cached minutes text of a clip, or None when no directory is given or it holds none."""
    if minutes_cache_dir is None:
        return None
    path = Path(minutes_cache_dir) / f"minutes-{clip}.txt"
    return path.read_text() if path.exists() else None


def _no_codes() -> dict:
    return dict.fromkeys(agenda_checks.CODES, 0)


def _unexplained(rows_by_code: dict) -> int:
    return sum(rows_by_code[code] for code in agenda_checks.UNEXPLAINED)


def _share(part: int, whole: int) -> float:
    return part / whole if whole else 0.0


def _insert_entry(clip: str, parsed) -> dict:
    """A swallowed PDF item as ingest would store it, for insertion."""
    enriched = enrich_agenda_item(parsed.title, parsed.body, parsed.is_consent)
    return {
        "external_id": f"agenda-{clip}-{parsed.item_number}",
        "item_number": parsed.item_number,
        "title": enriched["clean_title"] or parsed.title,
        "description": parsed.body,
        "is_consent": parsed.is_consent,
        "sponsor": enriched["sponsor"] or parsed.sponsor,
        "dollars_amount": enriched["dollars_amount"],
        "topic": enriched["topic"],
        "significance_score": enriched["significance_score"],
        "consent_placement_score": enriched["consent_placement_score"],
    }


def _new_totals() -> dict:
    return {
        "meetings": 0,
        "meetings_planned": 0,
        "meetings_skipped": {},
        "rows_by_outcome": dict.fromkeys(agenda_match.OUTCOMES, 0),
        "rows_to_change": 0,
        "rows_to_change_by_year": {},
        "items_to_insert": 0,
        "columns_to_change": dict.fromkeys(("is_consent", *_ENRICHED), 0),
        "values_to_become_empty": [],
        "hearings": dict.fromkeys(
            ("newly_read", "date_newly_found", "no_longer_read", "date_differs", "same"), 0),
        "merge_groups": 0,
        "merge_rows_to_retire": 0,
        "ai_rerun_rows": 0,
        "ai_rerun_rows_by_status": {},
        "before_ai_rerun_rows": 0,
        "before_ai_rerun_rows_by_status": {},
        "description_bytes_to_add": 0,
        "marker_rows": 0,
        "unmatched_rows": 0,
        "unmatched_share": 0.0,
        "rows_by_code": _no_codes(),
        "unexplained_rows": 0,
        "unexplained_share": 0.0,
        "by_year": {},
        "agenda_flags": {flag: [] for flag in agenda_checks.AGENDA_FLAGS},
    }


def _bump(counts: dict, key) -> None:
    counts[key] = counts.get(key, 0) + 1


def plan_window(
    slug: str,
    since: date,
    until: date,
    cache_dir: Path,
    insert_empty: bool = False,
    *,
    minutes_cache_dir: Path | None = None,
    skip_agenda_flags: tuple[str, ...] = (),
    allow_explained: bool = False,
    allow_withheld: bool = False,
    hold_clips: tuple[str, ...] = (),
) -> dict:
    """What writing the cached agendas' text onto the stored rows would change.

    Returns `{"slug", "since", "until", "meetings", "totals", "stop",
    "explained_allowed"}`.

    Each meeting holds `meeting_id`, `clip`, `date`, `status` (`planned` or
    `skipped`), `reason`, `rows_by_outcome`, `changes` (one `{"id", "outcome",
    "processing_status", "old", "new"}` per row that would change, old and new
    holding title, description, is_consent, sponsor, dollars_amount and
    topic), `unmatched` (each marker row no PDF item matched, with its stored
    title, the PDF title it was compared with, and where the two first
    differ), `inserts` (PDF items no stored PDF row holds) and `merge_groups`
    (the ids of player rows matched to one PDF item). A skipped meeting lists
    no change and no insert; one skipped for its unmatched share still lists
    its unmatched rows.

    A meeting is skipped for: no agenda link, a failed fetch, no fetch made,
    no stored item, no marker in the agenda's text, a number printed twice in
    the PDF, or more than 25% of its marker rows unmatched.

    With `insert_empty` true a meeting with no stored item is not skipped for
    that: when its agenda's text is cached, holds a marker and prints no
    number twice, it is `planned` with every item the agenda prints an insert,
    in agenda order, no change, and `"whole_agenda": True`; and the totals
    hold `meetings_given_items`, the count of such meetings. Without it (the
    default) no entry and no total holds either key, and the plan is what it
    was before the argument existed (plan `birmingham-vote-linking-fixes`, M1).

    The totals count rows by outcome and the unmatched share over every
    meeting that was compared (the ones skipped for their share included);
    everything else over planned meetings only. `stop` is true when the
    unmatched share is above 5%.

    The agenda-file check and the explained share (plan
    `birmingham-item-text-2008-2023`, M2; the rules are
    `docket.analysis.agenda_checks`'s). Every meeting's entry also holds
    `agenda_flags` (the flags of its cached agenda text, empty when there is
    none), `marker_rows`, `rows_by_code` (its unmatched rows by `addendum`,
    `clerk_note`, `gap` and `differs`), `unmatched_share` and
    `unexplained_share` (the rows coded `gap` or `differs` over its rows with
    a marker); each unmatched row holds its `code` and `pdf_body`, the whole
    PDF item it was compared with. The totals hold `rows_by_code`,
    `unexplained_rows`, `unexplained_share`, `agenda_flags` (the clips each
    flag names) and `by_year`, which gives for each year of a compared
    meeting the rows with a marker, the unmatched and unexplained rows and
    shares, the rows by code, and `consent_flips` (planned changes of
    `is_consent`). The codes and both shares are counted over every meeting
    compared; a row with a code is never given another item's text.

    With the three keyword arguments left as they are, no meeting is skipped
    that was not skipped before them and no row is planned differently: the
    flags are listed and nothing more. `minutes_cache_dir` names the
    directory of `minutes-<clip>.txt` files; a meeting whose agenda text is
    its minutes text is skipped as `agenda file is the minutes` before
    anything else is asked of it. `skip_agenda_flags` names report-only flags
    (`reads_as_minutes`, `little_text`, `date_differs`) that skip the meeting
    they fit, as `agenda file flagged: <flags>`; any other name raises
    ValueError. With `insert_empty`, a meeting with no stored item that would
    be given its agenda's items is, when the text carries any flag, skipped
    the same way and given none.
    `explained_allowed` is true only when `allow_explained` is, `stop` is,
    and the unexplained share is at or under 5%: `apply_window` then writes
    the plan though it says stop. It changes nothing else the plan says.

    The number-only guard (plan `birmingham-item-text-2008-2023`, M3 and M3b; the
    rules are `docket.analysis.agenda_checks`'s). It is asked only of a window
    whose `until` is before 2024-01-01; of any other window the plan holds
    none of the keys below and is what it was. Under the guard every meeting's
    entry also holds `shifted_rows` (its worded rows that differ from the PDF
    item of their number and hold another item's words, each `{"id",
    "stored_number", "pdf_number", "offset", "fits"}`), `version_mismatch`
    (they carry two or more different stored numbers), `withheld` (row ids) and `parity` (the two
    numberings side by side, for reading only; None for a meeting that was
    not compared). In a planned `version_mismatch` meeting every row matched
    by its number alone is listed in `withheld`, is planned no change and is
    in no merge group; its rows matched by text are planned as ever. One
    shifted row is listed and withholds nothing; so is one number shifted on
    two rows or more, which is in neither list of the totals and in neither
    count of its year (its entry's `shifted_rows` say it). A meeting skipped for its
    unmatched share is listed as `version_mismatch` and withholds nothing:
    nothing of it is written anyway. The totals hold `guard`:
    `version_mismatch_meetings` and `one_shifted_meetings` (clips, in the
    plan's order; the second holds the meetings with exactly one shifted row), `withheld_rows`, `withheld_share` (over the rows with a
    marker of every meeting compared) and `hold_years`, the years of which
    more than 5% of the rows with a marker are withheld; each year of
    `by_year` holds the two counts of meetings, `withheld_rows` and
    `withheld_share`. The plan holds `hold` (a year is held) and
    `withheld_allowed`, true only when `allow_withheld` is and `hold` is:
    `apply_window` writes nothing of a held plan otherwise.

    `hold_clips` names meetings the operator's ruling holds (plan
    `birmingham-item-text-2008-2023`, M4): each is skipped as `held by ruling`
    before its agenda is read, so no row of it is compared, counted in a
    share or planned. A clip the window does not hold is ignored. With none
    named the plan is what it was.
    """
    cache_dir = Path(cache_dir)
    held = frozenset(str(clip) for clip in hold_clips)
    not_report_only = [flag for flag in skip_agenda_flags if flag not in agenda_checks.REPORT_ONLY_FLAGS]
    if not_report_only:
        raise ValueError(
            f"skip_agenda_flags takes {', '.join(agenda_checks.REPORT_ONLY_FLAGS)}; not {', '.join(not_report_only)}")
    totals = _new_totals()
    if insert_empty:
        totals["meetings_given_items"] = 0
    # The number-only guard is of a window that ends before 2024; of any other the plan holds no key of it.
    guarded = agenda_checks.guard_applies(until)
    if guarded:
        totals["guard"] = {"version_mismatch_meetings": [], "one_shifted_meetings": [], "withheld_rows": 0,
                           "withheld_share": 0.0, "hold_years": []}
    meetings: list[dict] = []

    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        window = _window(cur, slug, since, until)
        rows_by_meeting: dict[int, list[dict]] = {}
        if window:
            cur.execute(
                """SELECT id, meeting_id, external_id, item_number, title, description, is_consent,
                          sponsor, dollars_amount, topic, processing_status::text AS processing_status
                     FROM agenda_items
                    WHERE meeting_id = ANY(%s)
                    ORDER BY id""",
                ([m["id"] for m in window],),
            )
            for row in cur.fetchall():
                rows_by_meeting.setdefault(row["meeting_id"], []).append(dict(row))

    for meeting in window:
        clip = str(meeting["external_id"])
        entry = {
            "meeting_id": meeting["id"],
            "clip": clip,
            "date": meeting["meeting_date"],
            "status": "skipped",
            "reason": None,
            "rows_by_outcome": {},
            "changes": [],
            "unmatched": [],
            "inserts": [],
            "merge_groups": [],
            "agenda_flags": [],
            "marker_rows": 0,
            "rows_by_code": _no_codes(),
            "unmatched_share": 0.0,
            "unexplained_share": 0.0,
        }
        if guarded:
            entry.update({"shifted_rows": [], "version_mismatch": False, "withheld": [], "parity": None})
        meetings.append(entry)
        totals["meetings"] += 1
        rows = rows_by_meeting.get(meeting["id"], [])
        if clip in held:
            entry["reason"] = HELD_BY_RULING
            _bump(totals["meetings_skipped"], HELD_BY_RULING)
            continue

        text, reason = _cached(cache_dir, clip)
        whole_agenda = insert_empty and not rows
        if text is not None:
            entry["agenda_flags"] = agenda_checks.agenda_file_flags(
                text, _cached_minutes(minutes_cache_dir, clip), meeting["meeting_date"])
            for flag in entry["agenda_flags"]:
                totals["agenda_flags"][flag].append(clip)
            # A file that is the minutes skips from the start, and so does a flag the
            # caller names. The other flags are listed and skip nothing here.
            skipping = [flag for flag in entry["agenda_flags"] if flag in skip_agenda_flags]
            if agenda_checks.SAME_AS_MINUTES in entry["agenda_flags"]:
                reason = IS_THE_MINUTES
            elif skipping:
                reason = f"{AGENDA_FLAGGED}: {', '.join(skipping)}"
        if reason is None and not rows and not insert_empty:
            reason = NO_STORED_ITEMS
        parsed_items = parse_agenda(text) if reason is None else []
        if reason is None and not parsed_items:
            reason = NO_MARKER
        matched = agenda_match.match_rows(rows, parsed_items) if reason is None else None
        if matched is not None and matched.skip_reason:
            reason = matched.skip_reason
        if reason is None and whole_agenda and entry["agenda_flags"]:
            # The meeting would be given its items whole from a file the check flagged:
            # any flag blocks that insert.
            reason = f"{AGENDA_FLAGGED}: {', '.join(entry['agenda_flags'])}"
        if reason is not None:
            entry["reason"] = reason
            _bump(totals["meetings_skipped"], reason)
            continue

        marker_rows = 0
        for match in matched.rows:
            _bump(entry["rows_by_outcome"], match.outcome)
            totals["rows_by_outcome"][match.outcome] += 1
            if match.marker is not None:
                marker_rows += 1
            if match.outcome in agenda_match.UNMATCHED:
                code = agenda_checks.row_code(match, parsed_items)
                entry["rows_by_code"][code] += 1
                entry["unmatched"].append({
                    **_unmatched_entry(match),
                    "code": code,
                    "pdf_body": match.parsed.body if match.parsed is not None else None,
                })
        totals["marker_rows"] += marker_rows
        totals["unmatched_rows"] += len(entry["unmatched"])
        entry["marker_rows"] = marker_rows
        entry["unmatched_share"] = _share(len(entry["unmatched"]), marker_rows)
        entry["unexplained_share"] = _share(_unexplained(entry["rows_by_code"]), marker_rows)
        year = totals["by_year"].setdefault(meeting["meeting_date"].year, {
            "marker_rows": 0, "unmatched_rows": 0, "unmatched_share": 0.0, "unexplained_rows": 0,
            "unexplained_share": 0.0, "rows_by_code": _no_codes(), "consent_flips": 0})
        year["marker_rows"] += marker_rows
        year["unmatched_rows"] += len(entry["unmatched"])
        for code, count in entry["rows_by_code"].items():
            year["rows_by_code"][code] += count
            totals["rows_by_code"][code] += count
        if guarded:
            for key in ("version_mismatch_meetings", "one_shifted_meetings", "withheld_rows"):
                year.setdefault(key, 0)
            year.setdefault("withheld_share", 0.0)
            entry["shifted_rows"] = agenda_checks.shifted_rows(matched.rows, parsed_items)
            entry["version_mismatch"] = agenda_checks.is_version_mismatch(entry["shifted_rows"])
            entry["parity"] = agenda_checks.number_parity(matched.rows, parsed_items)
            if entry["version_mismatch"]:
                totals["guard"]["version_mismatch_meetings"].append(clip)
                year["version_mismatch_meetings"] += 1
            elif len(entry["shifted_rows"]) == 1:
                totals["guard"]["one_shifted_meetings"].append(clip)
                year["one_shifted_meetings"] += 1
        if marker_rows and len(entry["unmatched"]) / marker_rows > MEETING_SKIP_SHARE:
            entry["reason"] = SHARE_ABOVE
            _bump(totals["meetings_skipped"], SHARE_ABOVE)
            continue

        entry["status"] = "planned"
        totals["meetings_planned"] += 1
        if whole_agenda:
            # No stored row to compare: the meeting is given the agenda's items, all of them.
            entry["whole_agenda"] = True
            entry["inserts"] = [_insert_entry(clip, parsed) for parsed in parsed_items]
            totals["items_to_insert"] += len(entry["inserts"])
            totals["meetings_given_items"] += 1
            continue
        after_since = meeting["meeting_date"] >= AI_RERUN_SINCE
        groups: dict[str, list[int]] = {}
        for match in matched.rows:
            row = match.row
            if guarded and entry["version_mismatch"] and match.outcome == agenda_match.MATCHED_NUMBER_ONLY:
                # The stored rows and the PDF are of different versions: a number alone is not written.
                entry["withheld"].append(row["id"])
                continue
            if match.outcome in agenda_match.MATCHED:
                groups.setdefault(match.parsed.item_number, []).append(row["id"])
            new = agenda_match.new_values(row, match.parsed, match.outcome, enrich_agenda_item)
            if new is None:
                continue
            old = {column: row[column] for column in _COLUMNS}
            differing = [column for column in _COLUMNS if old[column] != new[column]]
            if not differing:
                continue
            entry["changes"].append({
                "id": row["id"],
                "outcome": match.outcome,
                "processing_status": row["processing_status"],
                "old": old,
                "new": new,
            })
            totals["rows_to_change"] += 1
            _bump(totals["rows_to_change_by_year"], meeting["meeting_date"].year)
            if "is_consent" in differing:
                year["consent_flips"] += 1
            for column in differing:
                if column in totals["columns_to_change"]:
                    totals["columns_to_change"][column] += 1
                if new[column] in (None, ""):
                    totals["values_to_become_empty"].append({"id": row["id"], "column": column})
            totals["hearings"][_hearing_change(old["title"], new["title"])] += 1
            prefix = "ai_rerun_rows" if after_since else "before_ai_rerun_rows"
            totals[prefix] += 1
            _bump(totals[f"{prefix}_by_status"], row["processing_status"])
            totals["description_bytes_to_add"] += (
                len((new["description"] or "").encode()) - len((old["description"] or "").encode())
            )

        entry["merge_groups"] = [ids for ids in groups.values() if len(ids) > 1]
        totals["merge_groups"] += len(entry["merge_groups"])
        totals["merge_rows_to_retire"] += sum(len(ids) - 1 for ids in entry["merge_groups"])
        entry["inserts"] = [_insert_entry(clip, parsed) for parsed in matched.missing_items]
        totals["items_to_insert"] += len(entry["inserts"])
        if guarded:
            year["withheld_rows"] += len(entry["withheld"])
            totals["guard"]["withheld_rows"] += len(entry["withheld"])

    if totals["marker_rows"]:
        totals["unmatched_share"] = totals["unmatched_rows"] / totals["marker_rows"]
    totals["unexplained_rows"] = _unexplained(totals["rows_by_code"])
    totals["unexplained_share"] = _share(totals["unexplained_rows"], totals["marker_rows"])
    totals["by_year"] = dict(sorted(totals["by_year"].items()))
    for year in totals["by_year"].values():
        year["unmatched_share"] = _share(year["unmatched_rows"], year["marker_rows"])
        year["unexplained_rows"] = _unexplained(year["rows_by_code"])
        year["unexplained_share"] = _share(year["unexplained_rows"], year["marker_rows"])
    stop = totals["unmatched_share"] > UNMATCHED_STOP_SHARE
    plan = {
        "slug": slug,
        "since": since,
        "until": until,
        "meetings": meetings,
        "totals": totals,
        "stop": stop,
        # A window over the stop line may be written only by the operator's ruling, and
        # only when what is unmatched and unexplained is itself at or under the line.
        "explained_allowed": allow_explained and stop and totals["unexplained_share"] <= UNMATCHED_STOP_SHARE,
    }
    if guarded:
        guard = totals["guard"]
        guard["withheld_share"] = _share(guard["withheld_rows"], totals["marker_rows"])
        for number, year in totals["by_year"].items():
            year["withheld_share"] = _share(year["withheld_rows"], year["marker_rows"])
            if year["withheld_share"] > WITHHELD_HOLD_SHARE:
                guard["hold_years"].append(number)
        # A year the guard withholds too much of is the operator's to read before it is written.
        plan["hold"] = bool(guard["hold_years"])
        plan["withheld_allowed"] = allow_withheld and plan["hold"]
    return plan


def hold_line(plan: dict) -> str:
    """Which years of a held plan the guard withholds more than 5% of, in one clause."""
    years = ", ".join(str(year) for year in plan["totals"]["guard"]["hold_years"])
    return (f"the guard withholds more than {WITHHELD_HOLD_SHARE * 100:.0f}% of the rows with a marker of {years}")


def explained_line(plan: dict) -> str:
    """What a ruling on a plan over the stop line comes to, in one line."""
    totals = plan["totals"]
    raw = f"unmatched share {totals['unmatched_share'] * 100:.2f}% is above {UNMATCHED_STOP_SHARE * 100:.0f}%"
    unexplained = f"unexplained share {totals['unexplained_share'] * 100:.2f}%"
    if plan.get("explained_allowed"):
        return f"{raw}; {unexplained} is not"
    return f"refused, {unexplained} is above {UNMATCHED_STOP_SHARE * 100:.0f}%"


def _cell(value) -> str:
    """One value of a list file: a line break or a tab inside it is written as two characters."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")


def window_lists(plan: dict) -> dict[str, list[list[str]]]:
    """The lists the operator reads before a year is approved, by file name.

    Four for each year from the plan's `since` to its `until`, each a header
    row and then its rows, in the plan's order of meetings:

      - `consent-flips-<year>.tsv`: every planned change of `is_consent`, with
        the stored value, the new one and the marker the stored title begins
        with.
      - `explained-<year>.tsv`: every unmatched row of every meeting compared,
        with its outcome, its code, its stored title and the PDF title it was
        compared with.
      - `explained-sample-<year>.tsv`: for each explained code, the first 20
        of its rows of that year ordered by the md5 of `<year>:<code>:<row
        id>`, with the stored title and the whole PDF item.
      - `agenda-flags-<year>.tsv`: every flag of every agenda file, with what
        became of its meeting.
    """
    lists: dict[str, list[list[str]]] = {}
    for year in range(plan["since"].year, plan["until"].year + 1):
        meetings = [m for m in plan["meetings"] if m["date"].year == year]
        flips = [["clip", "date", "id", "stored", "new", "marker"]]
        explained = [["clip", "date", "status", "id", "outcome", "code", "stored_title", "pdf_title"]]
        flags = [["clip", "date", "flag", "status", "reason"]]
        coded: dict[str, list[tuple[str, dict, dict]]] = {code: [] for code in sorted(agenda_checks.EXPLAINED)}
        for meeting in meetings:
            where = [meeting["clip"], str(meeting["date"])]
            for change in meeting["changes"]:
                if change["old"]["is_consent"] != change["new"]["is_consent"]:
                    marker = agenda_match.leading_marker(change["old"]["title"])
                    flips.append([*where, _cell(change["id"]), _cell(bool(change["old"]["is_consent"])),
                                  _cell(bool(change["new"]["is_consent"])), _cell(marker.marker if marker else None)])
            for row in meeting["unmatched"]:
                explained.append([*where, meeting["status"], _cell(row["id"]), row["outcome"], row["code"],
                                  _cell(row["stored_title"]), _cell(row["pdf_title"])])
                if row["code"] in coded:
                    digest = hashlib.md5(f"{year}:{row['code']}:{row['id']}".encode()).hexdigest()
                    coded[row["code"]].append((digest, meeting, row))
            for flag in meeting["agenda_flags"]:
                flags.append([*where, flag, meeting["status"], _cell(meeting["reason"])])
        sample = [["code", "clip", "id", "stored_title", "pdf_text"]]
        for code, drawn in coded.items():
            for _, meeting, row in sorted(drawn, key=lambda found: found[0])[:SAMPLE_ROWS]:
                sample.append([code, meeting["clip"], _cell(row["id"]), _cell(row["stored_title"]),
                               _cell(row["pdf_body"])])
        lists[f"consent-flips-{year}.tsv"] = flips
        lists[f"explained-{year}.tsv"] = explained
        lists[f"explained-sample-{year}.tsv"] = sample
        lists[f"agenda-flags-{year}.tsv"] = flags
    return lists


def write_lists(plan: dict, lists_dir: Path) -> list[Path]:
    """Write `window_lists(plan)` into `lists_dir`, one tab-separated file each; the paths written."""
    lists_dir = Path(lists_dir)
    lists_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, rows in window_lists(plan).items():
        path = lists_dir / name
        path.write_text("".join("\t".join(row) + "\n" for row in rows))
        written.append(path)
    return written


def read_hold_clips(path: Path) -> list[str]:
    """The clips a file of held meetings names: one clip a line, in the file's order, each once.

    A blank line and a line that begins `#` are skipped. A line that is not
    all digits, and a file that does not exist, raise ValueError.
    """
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"no file of held clips {path}")
    clips: list[str] = []
    for number, line in enumerate(path.read_text().splitlines(), start=1):
        clip = line.strip()
        if not clip or clip.startswith("#"):
            continue
        if not clip.isdigit():
            raise ValueError(f"{path}: line {number} is not a clip id: {clip!r}")
        if clip not in clips:
            clips.append(clip)
    return clips


# --- the write --------------------------------------------------------------------

_APPLY_SQL = """
    UPDATE agenda_items a
       SET title = x.title,
           description = x.description,
           is_consent = x.is_consent,
           sponsor = x.sponsor,
           dollars_amount = x.dollars_amount,
           topic = x.topic
      FROM (VALUES %s) AS x(id, meeting_id, old_title, old_description, title, description,
                            is_consent, sponsor, dollars_amount, topic)
     WHERE a.id = x.id
       AND a.meeting_id = x.meeting_id
       AND a.title = x.old_title
       AND a.description IS NOT DISTINCT FROM x.old_description
    RETURNING a.id
"""
_APPLY_TEMPLATE = ("(%s::integer, %s::integer, %s::text, %s::text, %s::text, %s::text, %s::boolean, "
                   "%s::text, %s::numeric, %s::text)")

# With a record the guard reads all six columns: the record's "before" is then what the row
# held when it was written over, and not only what the plan read some time earlier.
_APPLY_RECORDED_SQL = """
    UPDATE agenda_items a
       SET title = x.title,
           description = x.description,
           is_consent = x.is_consent,
           sponsor = x.sponsor,
           dollars_amount = x.dollars_amount,
           topic = x.topic
      FROM (VALUES %s) AS x(id, meeting_id, old_title, old_description, title, description,
                            is_consent, sponsor, dollars_amount, topic,
                            old_is_consent, old_sponsor, old_dollars_amount, old_topic)
     WHERE a.id = x.id
       AND a.meeting_id = x.meeting_id
       AND a.title = x.old_title
       AND a.description IS NOT DISTINCT FROM x.old_description
       AND a.is_consent IS NOT DISTINCT FROM x.old_is_consent
       AND a.sponsor IS NOT DISTINCT FROM x.old_sponsor
       AND a.dollars_amount IS NOT DISTINCT FROM x.old_dollars_amount
       AND a.topic IS NOT DISTINCT FROM x.old_topic
    RETURNING a.id
"""
_APPLY_RECORDED_TEMPLATE = (_APPLY_TEMPLATE[:-1] + ", %s::boolean, %s::text, %s::numeric, %s::text)")

_INSERT_SQL = """
    INSERT INTO agenda_items (
        meeting_id, external_id, item_number, title, description, is_consent, sponsor,
        dollars_amount, topic, significance_score, consent_placement_score, video_timestamp_seconds
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NULL)
    ON CONFLICT (meeting_id, external_id) DO NOTHING
    RETURNING id
"""


def _database_bytes() -> int:
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_database_size(current_database())")
        return int(cur.fetchone()[0])


def _append(path: Path, line: dict) -> None:
    with Path(path).open("a") as out:
        out.write(json.dumps(line, default=str) + "\n")


# The record keeps `dollars_amount` as text, in the places the column keeps (NUMERIC(15, 2),
# migration 001): what the row will hold, not the figure the plan computed.
_DOLLARS_PLACES = Decimal("0.01")


def _dollars_text(value) -> str | None:
    if value is None:
        return None
    return str(Decimal(str(value)).quantize(_DOLLARS_PLACES, rounding=ROUND_HALF_UP))


def _recorded_six(values: dict) -> dict:
    """The six columns as a record line holds them: text, a truth value and the figure as text, or null."""
    return {
        "title": values["title"],
        "description": values["description"],
        "is_consent": values["is_consent"],
        "sponsor": values["sponsor"],
        "dollars_amount": _dollars_text(values["dollars_amount"]),
        "topic": values["topic"],
    }


def _record_ready(path: Path) -> None:
    """Make the record file ready for a run: it exists, it ends in a line break, and it is on disk.

    A run that died while it wrote a line leaves half a line at the end; the
    line break keeps it apart from the next line, and a reader skips it. The
    directory is synced too, so a file made now survives a crash.
    """
    path = Path(path)
    with path.open("ab+") as out:
        size = out.seek(0, os.SEEK_END)
        if size:
            out.seek(size - 1)
            if out.read(1) != b"\n":
                out.write(b"\n")
        out.flush()
        os.fsync(out.fileno())
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def _record_line(path: Path, line: dict) -> None:
    """Append one line to the record and do not return until it is on disk.

    The line is ASCII (every other sign escaped), so what is read back is
    what was written whatever the reader's encoding.
    """
    data = (json.dumps(line) + "\n").encode("ascii")
    with Path(path).open("ab") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _apply_meeting(meeting: dict, all_six: bool = False) -> tuple[list[int], list[int]]:
    """Write one meeting's changes and inserts in one transaction; the ids updated and inserted.

    With `all_six` (the apply has a record) a row is written only while all
    six columns are the ones the plan read; without it, while its title and
    description are, as before the record existed.
    """
    changes, inserts = meeting["changes"], meeting["inserts"]
    updated: list[int] = []
    inserted: list[int] = []
    with db() as conn, conn.cursor() as cur:
        if changes and all_six:
            returned = psycopg2.extras.execute_values(
                cur,
                _APPLY_RECORDED_SQL,
                [
                    (c["id"], meeting["meeting_id"], c["old"]["title"], c["old"]["description"], c["new"]["title"],
                     c["new"]["description"], c["new"]["is_consent"], c["new"]["sponsor"],
                     c["new"]["dollars_amount"], c["new"]["topic"], c["old"]["is_consent"], c["old"]["sponsor"],
                     c["old"]["dollars_amount"], c["old"]["topic"])
                    for c in changes
                ],
                template=_APPLY_RECORDED_TEMPLATE,
                page_size=len(changes),
                fetch=True,
            )
            updated = sorted(row[0] for row in returned)
        elif changes:
            # One statement for the meeting (decision 0026). The last two
            # conditions are the guard: a row another hand changed since the
            # plan was read is left alone. page_size keeps execute_values
            # from splitting the statement.
            returned = psycopg2.extras.execute_values(
                cur,
                _APPLY_SQL,
                [
                    (c["id"], meeting["meeting_id"], c["old"]["title"], c["old"]["description"], c["new"]["title"],
                     c["new"]["description"], c["new"]["is_consent"], c["new"]["sponsor"],
                     c["new"]["dollars_amount"], c["new"]["topic"])
                    for c in changes
                ],
                template=_APPLY_TEMPLATE,
                page_size=len(changes),
                fetch=True,
            )
            updated = sorted(row[0] for row in returned)
        for item in inserts:
            cur.execute(_INSERT_SQL, (
                meeting["meeting_id"], item["external_id"], item["item_number"], item["title"],
                item["description"], item["is_consent"], item["sponsor"], item["dollars_amount"],
                item["topic"], item["significance_score"], item["consent_placement_score"],
            ))
            row = cur.fetchone()
            if row is not None:
                inserted.append(row[0])
    return updated, inserted


def apply_window(plan: dict, applied_path: Path, report: Callable[[str], None] = print,
                 record_path: Path | None = None) -> dict:
    """Write a plan's text onto the stored rows, meeting by meeting, newest first.

    `plan` is what `plan_window` returned. Nothing is written when the plan's
    `stop` is true, unless its `explained_allowed` is true too (the operator's
    ruling on a window whose unexplained share is at or under 5%; an
    `ALLOWED:` line says so), or when its `hold` is true (the number-only
    guard withholds more than 5% of a year's rows with a marker), unless its
    `withheld_allowed` is true too (another `ALLOWED:` line), or the database
    is larger than 800 MB; the size is read
    again before every meeting, and above 800 MB the run stops there. Each
    planned meeting that has a change or an insert is one transaction: one
    UPDATE that sets title, description, is_consent, sponsor, dollars_amount
    and topic on the rows of that meeting whose stored title and description
    are still the ones the plan read (a row that differs is left alone and
    listed as refused), then one INSERT per item the PDF holds and no row
    does (for a meeting planned with `whole_agenda`, every item of its
    agenda), `ON CONFLICT (meeting_id, external_id) DO NOTHING`. A fault rolls
    that meeting back and the run goes on to the next. After each meeting
    one JSON line, `{"slug", "meeting_id", "clip", "date", "updated",
    "inserted", "refused"}`, is appended to `applied_path`; `requeue` reads it.

    Every line the operator should see goes to `report`. Returns `{"refused"
    (None, "stop", "hold" or "size"), "bytes_before", "bytes_after", "meetings" (the
    lines written), "updated", "inserted", "guard_refused", "faulted" (one
    `{"meeting_id", "clip", "date", "error"}` per meeting rolled back),
    "stopped_for_size", "meetings_left" (clips)}`.

    With `record_path` (plan `birmingham-item-text-2008-2023`, M4) every
    meeting is written in this order, and a step is not begun until the one
    before it is done:

      1. one `pending` line is appended to the record, flushed and synced:
         `{"kind", "run", "slug", "meeting_id", "clip", "date", "time",
         "rows", "inserts"}`, `rows` holding for each planned row `{"id",
         "before", "after"}` (the six columns, `dollars_amount` as text in
         the places the column keeps) and `inserts` the `external_id` of
         each item to insert;
      2. the meeting's transaction, whose guard then reads all six columns:
         a row is written only while every one of them is what the plan
         read, so that "before" is what the row held when it was written;
      3. one `committed` line, flushed and synced: `{"kind", "run", "slug",
         "meeting_id", "clip", "date", "time", "updated", "left_alone",
         "inserted"}` (ids);
      4. the meeting's line in `applied_path`, in the format it always had.

    So a run cut short before step 2 leaves a `pending` line and rows that
    hold "before"; one cut short after it leaves a `pending` line and rows
    that hold "after", which is how `undo_record` tells the two apart; one
    cut short after step 3 leaves the record whole and `applied_path`
    without the meeting, which the record names. A meeting that faults is
    rolled back and leaves its `pending` line alone. The record is made
    ready before anything is written (`REFUSED:` and `refused` `record` when
    it cannot be), and a file that cannot be written at step 1, 3 or 4 stops
    the run there with a `STOPPED:` line that says what became of the
    meeting. The result then also holds `run` (the run's id, on every line
    it wrote) and `stopped_for_file` (None, `record` or `applied`), and a
    line `record=<file> run=<id>` is reported before the first meeting.
    A `record_path` that is `applied_path` raises ValueError before anything.
    Without `record_path` nothing of this paragraph happens: the guard
    reads title and description, the meeting's line is appended after the
    transaction and outside any handler, and the result and the lines
    reported are what they were.
    """
    recorded = record_path is not None
    if recorded and Path(record_path).resolve() == Path(applied_path).resolve():
        # `requeue` reads every line of the applied file as a meeting's line.
        raise ValueError(f"the record and the applied file are one file, {record_path}")
    result = {
        "refused": None, "bytes_before": _database_bytes(), "bytes_after": None, "meetings": [],
        "updated": 0, "inserted": 0, "guard_refused": 0, "faulted": [],
        "stopped_for_size": False, "meetings_left": [],
    }
    if recorded:
        result.update({"run": None, "stopped_for_file": None})
    size = result["bytes_after"] = result["bytes_before"]
    report(f"database size before={size} bytes")
    if plan["stop"] and plan.get("explained_allowed"):
        report(f"ALLOWED: {explained_line(plan)}")
    elif plan["stop"]:
        result["refused"] = "stop"
        report(f"REFUSED: unmatched share {plan['totals']['unmatched_share'] * 100:.2f}% is above "
               f"{UNMATCHED_STOP_SHARE * 100:.0f}%; nothing written")
        return result
    if plan.get("hold") and plan.get("withheld_allowed"):
        report(f"ALLOWED: {hold_line(plan)}")
    elif plan.get("hold"):
        result["refused"] = "hold"
        report(f"REFUSED: {hold_line(plan)}; nothing written")
        return result
    if size > MAX_DATABASE_BYTES_TO_START:
        result["refused"] = "size"
        report(f"REFUSED: database size {size} bytes is above {MAX_DATABASE_BYTES_TO_START} bytes; nothing written")
        return result

    run = None
    if recorded:
        try:
            _record_ready(record_path)
        except OSError as exc:
            result["refused"] = "record"
            report(f"REFUSED: the record {record_path} cannot be written: {_one_line(exc)}; nothing written")
            return result
        # The time the run began and eight hex digits: one id on every line the run writes.
        run = result["run"] = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{secrets.token_hex(4)}"
        report(f"record={record_path} run={run}")

    todo = sorted(
        (m for m in plan["meetings"] if m["status"] == "planned" and (m["changes"] or m["inserts"])),
        key=lambda m: (str(m["date"]), m["meeting_id"]),
        reverse=True,
    )
    applied = 0

    def stop_for_file(kind: str, what: str, exc: OSError, became: str, left: list[dict]) -> None:
        result["stopped_for_file"] = kind
        result["meetings_left"] = [m["clip"] for m in left]
        clips = (": " + ", ".join(f"clip {clip}" for clip in result["meetings_left"])) if left else ""
        report(f"STOPPED: {what} could not be written ({_one_line(exc)}); {became}; "
               f"meetings left={len(left)}{clips}")

    for position, meeting in enumerate(todo):
        size = _database_bytes()
        if size > MAX_DATABASE_BYTES_TO_START:
            result["stopped_for_size"] = True
            result["meetings_left"] = [m["clip"] for m in todo[position:]]
            report(f"STOPPED: database size {size} bytes is above {MAX_DATABASE_BYTES_TO_START} bytes; "
                   f"meetings left={len(todo) - position}: "
                   + ", ".join(f"clip {clip}" for clip in result["meetings_left"]))
            break
        where = f"{meeting['date']} clip {meeting['clip']}"
        named = {"run": run, "slug": plan["slug"], "meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                 "date": str(meeting["date"])}
        if recorded:
            # Step 1: the pending line is on disk before the transaction is begun.
            pending = {"kind": "pending", **named, "time": _now(),
                       "rows": [{"id": c["id"], "before": _recorded_six(c["old"]), "after": _recorded_six(c["new"])}
                                for c in meeting["changes"]],
                       "inserts": [item["external_id"] for item in meeting["inserts"]]}
            try:
                _record_line(record_path, pending)
            except OSError as exc:
                stop_for_file("record", f"the record {record_path}", exc, f"{where} is not written", todo[position:])
                break
        try:
            updated, inserted = _apply_meeting(meeting, all_six=True) if recorded else _apply_meeting(meeting)
        except Exception as exc:  # the meeting is rolled back; the run goes on
            error = _one_line(exc)
            result["faulted"].append({"meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                                      "date": str(meeting["date"]), "error": error})
            report(f"{where} FAULT, rolled back: {error}")
            continue
        refused = sorted({c["id"] for c in meeting["changes"]} - set(updated))
        line = {"slug": plan["slug"], "meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                "date": str(meeting["date"]), "updated": updated, "inserted": inserted, "refused": refused}
        applied += 1
        result["updated"] += len(updated)
        result["inserted"] += len(inserted)
        result["guard_refused"] += len(refused)
        said = f"{where} updated={len(updated)} inserted={len(inserted)} left alone by the guard={len(refused)}"
        if not recorded:
            _append(applied_path, line)
            result["meetings"].append(line)
            report(said)
            continue
        report(said)
        # Step 3: the committed line; step 4: the applied line, from the same values.
        committed = {"kind": "committed", **named, "time": _now(), "updated": updated, "left_alone": refused,
                     "inserted": inserted}
        try:
            _record_line(record_path, committed)
        except OSError as exc:
            stop_for_file("record", f"the record {record_path}", exc,
                          f"{where} is written and its committed line is not in the record; "
                          "undo reads its pending line", todo[position + 1:])
            size = _database_bytes()
            break
        try:
            _append(applied_path, line)
        except OSError as exc:
            stop_for_file("applied", f"the --applied file {applied_path}", exc,
                          f"{where} is written and the record names it", todo[position + 1:])
            size = _database_bytes()
            break
        result["meetings"].append(line)
    else:
        size = _database_bytes()

    result["bytes_after"] = size
    report(f"meetings applied={applied} faulted={len(result['faulted'])} "
           f"rows updated={result['updated']} items inserted={result['inserted']} "
           f"rows left alone by the guard={result['guard_refused']}")
    report(f"database size before={result['bytes_before']} after={size} bytes")
    return result


def _one_line(exc: BaseException) -> str:
    return (str(exc).strip().splitlines() or [type(exc).__name__])[0]


# --- the undo ---------------------------------------------------------------------

_PENDING_KEYS = ("run", "slug", "meeting_id", "clip", "date", "rows")
_COMMITTED_KEYS = ("run", "slug", "meeting_id", "clip", "date", "updated", "left_alone", "inserted")

_HELD_SQL = """
    SELECT id, title, description, is_consent, sponsor, dollars_amount, topic
      FROM agenda_items
     WHERE id = ANY(%s)
       AND meeting_id = %s
     ORDER BY id
"""

_RESTORE_SQL = """
    UPDATE agenda_items a
       SET title = x.title,
           description = x.description,
           is_consent = x.is_consent,
           sponsor = x.sponsor,
           dollars_amount = x.dollars_amount,
           topic = x.topic
      FROM (VALUES %s) AS x(id, meeting_id, title, description, is_consent, sponsor, dollars_amount, topic)
     WHERE a.id = x.id
       AND a.meeting_id = x.meeting_id
    RETURNING a.id
"""
_RESTORE_TEMPLATE = "(%s::integer, %s::integer, %s::text, %s::text, %s::boolean, %s::text, %s::numeric, %s::text)"


def _read_record(record_path: Path) -> tuple[list[dict], int]:
    """The lines of a record file in the file's order, and how many of its lines could not be read.

    A line that is not JSON, or is not a `pending` or `committed` line with
    its keys, is not read: it is counted. Half a line left by a run that died
    is such a line. Each line read is given `at`, its place in the file. A
    file that does not exist raises ValueError.
    """
    record_path = Path(record_path)
    if not record_path.is_file():
        raise ValueError(f"no record file {record_path}")
    lines: list[dict] = []
    unreadable = 0
    for at, raw in enumerate(record_path.read_bytes().split(b"\n")):
        if not raw.strip():
            continue
        try:
            line = json.loads(raw)
        except ValueError:
            unreadable += 1
            continue
        keys = {"pending": _PENDING_KEYS, "committed": _COMMITTED_KEYS}.get(
            line.get("kind") if isinstance(line, dict) else None)
        if keys is None or any(key not in line for key in keys):
            unreadable += 1
            continue
        lines.append({**line, "at": at})
    return lines, unreadable


def _record_entries(lines: list[dict]) -> tuple[list[dict], int]:
    """Each `pending` line with the `committed` line of the same run and meeting, or None.

    One `{"pending", "committed", "at"}` per pending line, in the file's
    order, `at` being the place of its last line; and the count of committed
    lines that follow no pending line of their run and meeting, which hold
    no value to put back.
    """
    entries: list[dict] = []
    waiting: dict[tuple, dict] = {}
    orphans = 0
    for line in lines:
        key = (line["run"], line["meeting_id"])
        if line["kind"] == "pending":
            entry = {"pending": line, "committed": None, "at": line["at"]}
            entries.append(entry)
            waiting[key] = entry
        else:
            entry = waiting.pop(key, None)
            if entry is None:
                orphans += 1
            else:
                entry["committed"], entry["at"] = line, line["at"]
    return entries, orphans


def _held(row) -> dict:
    return dict(zip(_COLUMNS, row, strict=True))


def _same_six(held: dict, recorded: dict) -> bool:
    """Whether a stored row holds exactly the six values a record line gives.

    Text is compared sign for sign, an empty text is not a missing one, and
    the figure is compared as a number against the record's text.
    """
    for column in _COLUMNS:
        mine, theirs = held[column], recorded[column]
        if (mine is None) != (theirs is None):
            return False
        if mine is None:
            continue
        if column == "dollars_amount":
            if Decimal(str(mine)) != Decimal(str(theirs)):
                return False
        elif type(mine) is not type(theirs) or mine != theirs:
            return False
    return True


def _restore_rows(cur, meeting_id: int, values: list[tuple[int, dict]]) -> None:
    """Write the six recorded values onto each row named, in one statement; every row must take it."""
    returned = psycopg2.extras.execute_values(
        cur,
        _RESTORE_SQL,
        [(row_id, meeting_id, six["title"], six["description"], six["is_consent"], six["sponsor"],
          six["dollars_amount"], six["topic"]) for row_id, six in values],
        template=_RESTORE_TEMPLATE,
        page_size=len(values),
        fetch=True,
    )
    written = sorted(row[0] for row in returned)
    if written != sorted(row_id for row_id, _ in values):
        raise RuntimeError(f"the undo of meeting {meeting_id} reached {len(written)} of {len(values)} rows")


# What became of one row in an undo, the stronger word winning when two lines of the record name it.
_UNDO_RANK = {"never_written": 0, "already_before": 1, "changed": 2, "missing": 3, "restored": 4}


def _undo_meeting(meeting_id: int, entries: list[dict], write: bool) -> dict:
    """Put one meeting's rows back, in one transaction; what became of each row.

    `entries` are the meeting's lines, newest first. The rows are read once
    (locked, when writing), and each line is then asked in turn against what
    the rows hold after the lines before it: so a row two runs wrote goes
    back through both, and a dry run counts what the write would do.
    """
    ids = sorted({row["id"] for entry in entries for row in entry["pending"]["rows"]})
    inserted = sorted({i for entry in entries if entry["committed"] for i in entry["committed"]["inserted"]})
    maybe = {external_id: entry["pending"]["run"] for entry in entries if entry["committed"] is None
             for external_id in entry["pending"].get("inserts", [])}
    became: dict[int, str] = {}
    to_write: dict[int, dict] = {}

    def mark(row_id: int, what: str) -> None:
        if row_id not in became or _UNDO_RANK[what] > _UNDO_RANK[became[row_id]]:
            became[row_id] = what

    with db() as conn, conn.cursor() as cur:
        if write:
            cur.execute(_HELD_SQL + " FOR UPDATE", (ids, meeting_id))
        else:
            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute(_HELD_SQL, (ids, meeting_id))
        held = {row[0]: _held(row[1:]) for row in cur.fetchall()}
        for entry in entries:
            committed = entry["committed"]
            # With a committed line, only the rows it says were updated are the apply's. With none,
            # the row says: equal to "after", the commit happened; equal to "before", it did not.
            written = None if committed is None else set(committed["updated"])
            for row in entry["pending"]["rows"]:
                row_id = row["id"]
                if written is not None and row_id not in written:
                    mark(row_id, "never_written")
                elif row_id not in held:
                    mark(row_id, "missing")
                elif _same_six(held[row_id], row["after"]):
                    held[row_id] = dict(row["before"])
                    to_write[row_id] = row["before"]
                    mark(row_id, "restored")
                elif _same_six(held[row_id], row["before"]):
                    mark(row_id, "already_before")
                else:
                    mark(row_id, "changed")
        not_undone: list[dict] = []
        if inserted or maybe:
            # A row the apply inserted is never deleted: it is listed.
            cur.execute(
                """SELECT id, external_id FROM agenda_items
                    WHERE meeting_id = %s AND (id = ANY(%s) OR external_id = ANY(%s))
                    ORDER BY id""",
                (meeting_id, inserted, sorted(maybe)))
            for row_id, external_id in cur.fetchall():
                not_undone.append({"id": row_id, "run": None if row_id in inserted else maybe[external_id]})
        if write and to_write:
            _restore_rows(cur, meeting_id, sorted(to_write.items()))

    found = {what: sorted(i for i, b in became.items() if b == what) for what in _UNDO_RANK}
    found["inserted_not_undone"] = not_undone
    found["pending_only"] = [entry["pending"]["run"] for entry in entries if entry["committed"] is None]
    return found


def undo_record(record_path: Path, meeting_id: int | None = None, write: bool = False,
                report: Callable[[str], None] = print) -> dict:
    """Put back what an apply with a record wrote. A dry run unless `write` is true.

    The record is read whole, an earlier run's lines included, and each
    meeting it names (or only `meeting_id`) is one transaction, the meeting
    applied last first. For each `pending` line, the newest first:

      - with its `committed` line, only the rows that line lists as updated
        are the apply's; a row the apply's guard left alone is never touched;
      - with no `committed` line (the run was cut short, or the meeting
        faulted), every row of the line is read: one that holds "after" was
        written, one that holds "before" was not.

    A row is restored (its six columns set to "before") only while all six
    still equal "after". One that holds "before" already is counted and left;
    one that holds neither was changed by another hand since and is left and
    listed; one that is gone is listed. A row the apply inserted is never
    deleted: it is listed as not undone. Nothing else of a row is written:
    its status and AI columns stay, and the search column follows by the
    row's own trigger. Running it again restores nothing more, so an undo
    cut short is made whole by a second run. A dry run reads in a
    transaction it declares read-only.

    Returns `{"record": {"lines", "pending", "committed", "unreadable",
    "committed_without_pending"}, "write", "meetings" (one `{"meeting_id",
    "clip", "date", "restored", "already_before", "changed", "missing",
    "never_written", "inserted_not_undone", "pending_only"}` per meeting,
    ids and run ids), "restored", "already_before", "changed", "missing",
    "never_written", "inserted_not_undone" (counts), "left" (`{"id",
    "meeting_id", "clip", "why"}` per row changed or missing), "faulted",
    "bytes_before", "bytes_after"}`. A record file that does not exist, or
    that does not name `meeting_id`, raises ValueError.
    """
    lines, unreadable = _read_record(record_path)
    entries, orphans = _record_entries(lines)
    by_meeting: dict[int, list[dict]] = {}
    for entry in entries:
        by_meeting.setdefault(entry["pending"]["meeting_id"], []).append(entry)
    if meeting_id is not None:
        if meeting_id not in by_meeting:
            raise ValueError(f"the record {record_path} names no meeting {meeting_id}")
        by_meeting = {meeting_id: by_meeting[meeting_id]}
    counts = ("restored", "already_before", "changed", "missing", "never_written", "inserted_not_undone")
    result: dict = {
        "record": {"lines": len(lines) + unreadable,
                   "pending": sum(1 for line in lines if line["kind"] == "pending"),
                   "committed": sum(1 for line in lines if line["kind"] == "committed"),
                   "unreadable": unreadable, "committed_without_pending": orphans},
        "write": write, "meetings": [], **dict.fromkeys(counts, 0), "left": [], "faulted": [],
        "bytes_before": None, "bytes_after": None,
    }
    record = result["record"]
    report(f"undo record={record_path} lines={record['lines']} pending={record['pending']} "
           f"committed={record['committed']} unreadable={unreadable}"
           + (f" committed with no pending line={orphans}" if orphans else ""))
    if write:
        result["bytes_before"] = _database_bytes()

    def said(n: dict) -> str:
        return (f"already as before={n['already_before']} changed since and left={n['changed']} "
                f"missing={n['missing']} never written by the apply={n['never_written']} "
                f"inserted and not undone={n['inserted_not_undone']}")

    # The meeting applied last is undone first.
    for one in sorted(by_meeting, key=lambda m: max(entry["at"] for entry in by_meeting[m]), reverse=True):
        newest_first = sorted(by_meeting[one], key=lambda entry: entry["at"], reverse=True)
        head = newest_first[0]["pending"]
        where = f"{head['date']} clip {head['clip']} meeting {one}"
        try:
            found = _undo_meeting(one, newest_first, write)
        except Exception as exc:  # the meeting is rolled back; the undo goes on
            error = _one_line(exc)
            result["faulted"].append({"meeting_id": one, "clip": head["clip"], "date": head["date"], "error": error})
            report(f"{where} FAULT, rolled back: {error}")
            continue
        result["meetings"].append({
            "meeting_id": one, "clip": head["clip"], "date": head["date"],
            **{what: found[what] for what in _UNDO_RANK},
            "inserted_not_undone": [row["id"] for row in found["inserted_not_undone"]],
            "pending_only": found["pending_only"]})
        for what in counts:
            result[what] += len(found[what])
        report(f"{where}: {'restored' if write else 'would restore'}={len(found['restored'])} "
               + said({what: len(found[what]) for what in counts}))
        for run in found["pending_only"]:
            report(f"{where}: run {run} has a pending line and no committed line; resolved by reading its rows")
        for why, sentence in (("changed", "changed since the apply"), ("missing", "is missing")):
            for row_id in found[why]:
                result["left"].append({"id": row_id, "meeting_id": one, "clip": head["clip"], "why": why})
                report(f"left: item {row_id} of clip {head['clip']} {sentence}")
        for row in found["inserted_not_undone"]:
            report(f"not undone: item {row['id']} of clip {head['clip']} "
                   + ("was inserted by the apply" if row["run"] is None
                      else f"may have been inserted by an interrupted apply (run {row['run']})"))

    report(f"meetings={len(by_meeting)} rows {'restored' if write else 'to restore'}={result['restored']} "
           f"{said(result)} faulted={len(result['faulted'])}")
    if write:
        result["bytes_after"] = _database_bytes()
        report(f"database size before={result['bytes_before']} after={result['bytes_after']} bytes")
    else:
        report("nothing written; --yes writes")
    return result


# --- the check --------------------------------------------------------------------


def _check_record(cur, record_path: Path, slug: str, since: date, until: date) -> dict:
    """Whether the rows a record names hold what the apply wrote; `check_window` says what it returns."""
    lines, unreadable = _read_record(record_path)
    inside = [line for line in lines
              if line["slug"] == slug and since <= date.fromisoformat(line["date"]) <= until]
    entries, _ = _record_entries(inside)
    # The last committed line that names a row as updated is what the record says the row holds.
    last: dict[int, tuple[dict, dict]] = {}
    for entry in entries:
        if entry["committed"] is not None:
            updated = set(entry["committed"]["updated"])
            for row in entry["pending"]["rows"]:
                if row["id"] in updated:
                    last[row["id"]] = (row, entry)
    alone = [entry for entry in entries if entry["committed"] is None]
    ids = sorted(set(last) | {row["id"] for entry in alone for row in entry["pending"]["rows"]})
    held: dict[int, tuple[int, dict]] = {}
    if ids:
        cur.execute(
            """SELECT id, meeting_id, title, description, is_consent, sponsor, dollars_amount, topic
                 FROM agenda_items WHERE id = ANY(%s)""", (ids,))
        held = {row[0]: (row[1], _held(row[2:])) for row in cur.fetchall()}

    def holds(row: dict, meeting_id: int) -> str:
        found = held.get(row["id"])
        if found is None or found[0] != meeting_id:
            return "missing"
        if _same_six(found[1], row["after"]):
            return "after"
        return "before" if _same_six(found[1], row["before"]) else "neither"

    by_year: dict[int, dict] = {}
    not_after: list[dict] = []
    for row_id in sorted(last):
        row, entry = last[row_id]
        pending = entry["pending"]
        year = by_year.setdefault(date.fromisoformat(pending["date"]).year, dict.fromkeys(
            ("committed_rows", "hold_after", "hold_before", "hold_neither", "missing"), 0))
        what = holds(row, pending["meeting_id"])
        year["committed_rows"] += 1
        year["missing" if what == "missing" else f"hold_{what}"] += 1
        if what != "after":
            not_after.append({"id": row_id, "meeting_id": pending["meeting_id"], "clip": pending["clip"],
                              "date": pending["date"], "holds": what})
    pending_only: list[dict] = []
    unnamed = 0
    for entry in alone:
        pending = entry["pending"]
        counted = dict.fromkeys(("hold_after", "hold_before", "hold_neither", "missing", "named_later"), 0)
        for row in pending["rows"]:
            what = holds(row, pending["meeting_id"])
            counted["missing" if what == "missing" else f"hold_{what}"] += 1
            # A row that holds what this line would write and that a later committed line names
            # as updated is in the record after all.
            if what == "after" and row["id"] in last and last[row["id"]][1]["at"] > entry["at"]:
                counted["named_later"] += 1
        unnamed += counted["hold_after"] > counted["named_later"]
        pending_only.append({"meeting_id": pending["meeting_id"], "clip": pending["clip"], "date": pending["date"],
                             "run": pending["run"], "rows": len(pending["rows"]), **counted})
    return {
        "lines": len(lines) + unreadable,
        "pending": sum(1 for line in lines if line["kind"] == "pending"),
        "committed": sum(1 for line in lines if line["kind"] == "committed"),
        "unreadable": unreadable,
        "outside_window": len(lines) - len(inside),
        "by_year": dict(sorted(by_year.items())),
        "not_after": not_after,
        "pending_only": pending_only,
        "whole": not not_after and not unnamed,
    }


def check_window(
    slug: str,
    since: date,
    until: date,
    cache_dir: Path,
    record_path: Path | None = None,
    *,
    minutes_cache_dir: Path | None = None,
    skip_agenda_flags: tuple[str, ...] = (),
    hold_clips: tuple[str, ...] = (),
) -> dict:
    """Per year, what holds agenda text and what was left; and whether a record's rows hold what was written.

    Writes nothing: the window is planned as `plan_window` plans it (with
    the same three arguments, when the apply had them), and the stored rows
    and the record's rows are then read in one transaction declared
    read-only. The plan and the rows are two readings a moment apart.

    Returns `{"slug", "since", "until", "meetings", "by_year", "record"}`.
    Each year of a meeting of the window holds `meetings`, `marker_rows`
    (stored rows whose title begins with a marker) and, each such row in
    exactly one of them: `holding` (matched to a PDF item, with a
    description, and nothing left to change), `to_change` (matched, and the
    plan would still change it), `withheld` (by the number-only guard),
    `rows_by_code` (unmatched, by `addendum`, `clerk_note`, `gap` and
    `differs`), `no_text_to_write` (matched to a PDF item that has no text)
    and `in_skipped_meetings`, with `skipped` giving per reason the meetings
    and their rows with a marker. `other_rows_to_change` counts planned
    changes of rows with no marker, and `items_to_insert` the plan's.

    `record` is None without `record_path`. With it, of the record's lines
    of this city dated in the window: `lines`, `pending`, `committed` and
    `unreadable` (of the whole file), `outside_window`, `by_year` (for every
    row a `committed` line lists as updated, by the last such line:
    `committed_rows`, `hold_after`, `hold_before`, `hold_neither`,
    `missing`), `not_after` (each such row that does not hold "after":
    `{"id", "meeting_id", "clip", "date", "holds"}`), `pending_only` (each
    `pending` line with no `committed` line: its rows counted the same way,
    and `named_later`, those that hold "after" and that a later committed
    line lists as updated) and `whole`: every committed row holds "after",
    and no pending line alone has a row that holds "after" and that no
    later committed line names. An unknown city raises ValueError.
    """
    plan = plan_window(slug, since, until, cache_dir, minutes_cache_dir=minutes_cache_dir,
                       skip_agenda_flags=skip_agenda_flags, hold_clips=hold_clips)
    by_year: dict[int, dict] = {}
    record = None
    with db() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(
            "SELECT id, meeting_id, title, description FROM agenda_items WHERE meeting_id = ANY(%s) ORDER BY id",
            ([m["meeting_id"] for m in plan["meetings"]],))
        rows_by_meeting: dict[int, list[tuple]] = {}
        for row in cur.fetchall():
            rows_by_meeting.setdefault(row[1], []).append(row)
        if record_path is not None:
            record = _check_record(cur, record_path, slug, since, until)

    for meeting in plan["meetings"]:
        year = by_year.setdefault(meeting["date"].year, {
            "meetings": 0, "marker_rows": 0, "holding": 0, "to_change": 0, "withheld": 0,
            "rows_by_code": _no_codes(), "no_text_to_write": 0, "in_skipped_meetings": 0, "skipped": {},
            "other_rows_to_change": 0, "items_to_insert": 0})
        rows = rows_by_meeting.get(meeting["meeting_id"], [])
        described = {row[0]: row[3] not in (None, "") for row in rows
                     if agenda_match.leading_marker(row[2]) is not None}
        year["meetings"] += 1
        year["marker_rows"] += len(described)
        if meeting["status"] != "planned":
            year["in_skipped_meetings"] += len(described)
            skipped = year["skipped"].setdefault(meeting["reason"], {"meetings": 0, "marker_rows": 0})
            skipped["meetings"] += 1
            skipped["marker_rows"] += len(described)
            continue
        left = set(described)
        for change in meeting["changes"]:
            if change["id"] in left:
                left.discard(change["id"])
                year["to_change"] += 1
            else:
                year["other_rows_to_change"] += 1
        for row_id in meeting.get("withheld", []):
            if row_id in left:
                left.discard(row_id)
                year["withheld"] += 1
        for row in meeting["unmatched"]:
            if row["id"] in left:
                left.discard(row["id"])
                year["rows_by_code"][row["code"]] += 1
        for row_id in left:
            year["holding" if described[row_id] else "no_text_to_write"] += 1
        year["items_to_insert"] += len(meeting["inserts"])
    return {"slug": slug, "since": since, "until": until, "meetings": len(plan["meetings"]),
            "by_year": dict(sorted(by_year.items())), "record": record}


# --- the re-queue -----------------------------------------------------------------

_REQUEUE_SQL = """
    UPDATE agenda_items
       SET processing_status = 'pending'::processing_status_enum,
           ai_rewrite_version = NULL
     WHERE id = ANY(%s)
       AND meeting_id = %s
       AND processing_status::text = ANY(%s)
    RETURNING id
"""


def _read_lines(path: Path | None) -> list[dict]:
    if path is None or not Path(path).exists():
        return []
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def _applied_meetings(applied_path: Path) -> list[dict]:
    """The meetings of an applied record, newest first, each with every id any of its lines lists as updated."""
    by_meeting: dict[int, dict] = {}
    for line in _read_lines(applied_path):
        entry = by_meeting.setdefault(line["meeting_id"], {
            "meeting_id": line["meeting_id"], "clip": line["clip"], "slug": line["slug"],
            "date": date.fromisoformat(line["date"]), "updated": set()})
        entry["updated"].update(line["updated"])
    return sorted(by_meeting.values(), key=lambda m: (m["date"], m["meeting_id"]), reverse=True)


def _queued_ids(queued_path: Path | None) -> dict[int, set[int]]:
    """Per meeting in a queued record, every id any of its lines lists."""
    queued: dict[int, set[int]] = {}
    for line in _read_lines(queued_path):
        queued.setdefault(line["meeting_id"], set()).update(line["ids"])
    return queued


def _statuses(cur, ids) -> dict[int, str]:
    """The present status of each of `ids` that still exists."""
    cur.execute("SELECT id, processing_status::text FROM agenda_items WHERE id = ANY(%s)", (sorted(ids),))
    return dict(cur.fetchall())


def _queue_meeting(meeting: dict, queued_path: Path) -> list[int]:
    """Queue the changed rows of one applied meeting, and record what was queued."""
    with db() as conn, conn.cursor() as cur:
        cur.execute(_REQUEUE_SQL, (sorted(meeting["updated"]), meeting["meeting_id"], list(REQUEUED_STATUSES)))
        ids = sorted(row[0] for row in cur.fetchall())
    _append(queued_path, {"meeting_id": meeting["meeting_id"], "date": str(meeting["date"]), "ids": ids,
                          "time": datetime.now(timezone.utc).isoformat()})
    return ids


def meetings_dated(applied_path: Path, since: date, meeting_date: date) -> list[dict]:
    """The applied meetings dated `meeting_date`; ValueError when it is before `since` or none is."""
    if meeting_date < since:
        raise ValueError(f"{meeting_date} is before {since}: rows of meetings before it are never queued")
    meetings = [m for m in _applied_meetings(applied_path) if m["date"] == meeting_date]
    if not meetings:
        raise ValueError(f"no applied meeting is dated {meeting_date}")
    return meetings


def requeue(applied_path: Path, queued_path: Path, since: date, meeting_date: date) -> dict:
    """Queue, for the item pipeline, the rows the apply changed in the meeting dated `meeting_date`.

    One statement per meeting of that date: the rows the applied record lists
    as updated, of that meeting, whose status is `completed` or
    `data_quality_skipped`, get `processing_status = 'pending'` and
    `ai_rewrite_version = NULL` together, which is what makes the worker's
    claim take them. One JSON line, `{"meeting_id", "date", "ids", "time"}`,
    is appended to `queued_path`. A date before `since`, or one no applied
    meeting has, raises ValueError and writes nothing.

    Returns `{"meetings": [{"meeting_id", "date", "ids"}], "queued": <n>}`.
    """
    meetings = meetings_dated(applied_path, since, meeting_date)
    done = []
    for meeting in meetings:
        ids = _queue_meeting(meeting, queued_path)
        done.append({"meeting_id": meeting["meeting_id"], "date": str(meeting["date"]), "ids": ids})
    return {"meetings": done, "queued": sum(len(m["ids"]) for m in done)}


def requeue_listing(applied_path: Path, queued_path: Path | None, since: date = AI_RERUN_SINCE) -> dict:
    """What the re-queue would do now, and what has been re-run. Reads only.

    Returns `{"since", "meetings", "totals", "before_since"}`. Each applied
    meeting dated `since` or later, newest first, holds `meeting_id`, `clip`,
    `date`, `would_queue` (its changed rows the statement would take now),
    `left_alone` (its other changed rows, counted by status), `queued` (the
    rows the queued record names for it, or None when the record does not
    name it), `still_pending` (how many of those are `pending`) and `rerun`
    (it is in the queued record and none is pending). Only rows that still
    exist are counted. The totals are `meetings`, `meetings_rerun`,
    `meetings_not_rerun`, `rows_would_queue` (over the meetings not re-run),
    `rows_left_alone` and `rows_still_pending`. `before_since` is the changed
    rows of applied meetings before `since`, which are never queued:
    `{"meetings", "rows", "rows_by_status"}`.
    """
    applied = _applied_meetings(applied_path)
    queued = _queued_ids(queued_path)
    wanted = set().union(*(m["updated"] for m in applied), *queued.values())
    with db() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        status = _statuses(cur, wanted) if wanted else {}

    meetings = []
    totals = dict.fromkeys(("meetings", "meetings_rerun", "meetings_not_rerun", "rows_would_queue",
                            "rows_left_alone", "rows_still_pending"), 0)
    before = {"meetings": 0, "rows": 0, "rows_by_status": {}}
    for meeting in applied:
        live = [status[i] for i in meeting["updated"] if i in status]
        if meeting["date"] < since:
            before["meetings"] += 1
            before["rows"] += len(live)
            for value in live:
                _bump(before["rows_by_status"], value)
            continue
        left_alone: dict[str, int] = {}
        for value in live:
            if value not in REQUEUED_STATUSES:
                _bump(left_alone, value)
        would_queue = len(live) - sum(left_alone.values())
        named = queued.get(meeting["meeting_id"])
        named_live = [status[i] for i in named if i in status] if named is not None else []
        still_pending = sum(1 for value in named_live if value == "pending")
        rerun = named is not None and still_pending == 0
        meetings.append({
            "meeting_id": meeting["meeting_id"], "clip": meeting["clip"], "date": str(meeting["date"]),
            "would_queue": would_queue, "left_alone": left_alone,
            "queued": len(named_live) if named is not None else None,
            "still_pending": still_pending, "rerun": rerun,
        })
        totals["meetings"] += 1
        totals["meetings_rerun" if rerun else "meetings_not_rerun"] += 1
        if not rerun:
            totals["rows_would_queue"] += would_queue
        totals["rows_left_alone"] += sum(left_alone.values())
        totals["rows_still_pending"] += still_pending
    return {"since": since, "meetings": meetings, "totals": totals, "before_since": before}


def _other_pending(slug: str, own: set[int]) -> int:
    """Rows of the city that are `pending` and that the queued record does not name."""
    with db() as conn, conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute(
            """SELECT count(*)
                 FROM agenda_items a
                 JOIN meetings m ON m.id = a.meeting_id
                 JOIN municipalities mu ON mu.id = m.municipality_id
                WHERE mu.slug = %s
                  AND a.processing_status = 'pending'::processing_status_enum
                  AND NOT (a.id = ANY(%s))""",
            (slug, sorted(own)),
        )
        return cur.fetchone()[0]


def _pending_among(ids) -> int:
    with db() as conn, conn.cursor() as cur:
        return sum(1 for value in _statuses(cur, ids).values() if value == "pending") if ids else 0


def _rows(n: int) -> str:
    return "1 row" if n == 1 else f"{n} rows"


def requeue_and_run(applied_path: Path, queued_path: Path, since: date, max_meetings: int,
                    allow_other_pending: bool = False, report: Callable[[str], None] = print) -> dict:
    """Queue one applied meeting, run the counted item path on it at once, and only then take the next.

    The meetings are the applied ones dated `since` or later that are not
    re-run, newest first, at most `max_meetings`. For each: the statement of
    `requeue` (not issued for a meeting the queued record already names,
    whose rows still `pending` are run and whose finished rows are left as
    they are), then `docket.ai.worker.run_once(stage="items", limit=<rows of
    the meeting now pending>)`, more than once when that count is above the
    batch size. The loop stops, leaving the meetings after it unqueued, at
    the first meeting whose run raises (the daily budget included) or leaves
    a row of the meeting `pending`.

    The worker's claim takes the newest `pending` rows of any meeting, so
    before anything is queued the rows of the city already `pending` are
    counted (rows this command's own queued record names are its own and are
    not counted) and, when there are any, nothing is done unless
    `allow_other_pending` is true.

    Returns `{"refused_pending" (the count, or None), "meetings" (one
    `{"meeting_id", "clip", "date", "queued", "still_pending"}` per meeting
    taken), "stopped" (the reason, or None)}`.
    """
    from docket.ai import worker

    result = {"refused_pending": None, "meetings": [], "stopped": None}
    applied = _applied_meetings(applied_path)
    slugs = sorted({m["slug"] for m in applied})
    if len(slugs) > 1:
        raise ValueError(f"the applied record names more than one city: {', '.join(slugs)}")
    queued = _queued_ids(queued_path)
    own = set().union(*queued.values()) if queued else set()

    other = _other_pending(slugs[0], own) if slugs else 0
    report(f"rows already pending in the city={other}")
    if other and not allow_other_pending:
        result["refused_pending"] = other
        report(f"REFUSED: {_rows(other)} of the city {'is' if other == 1 else 'are'} already pending; "
               f"the item run would take {'it' if other == 1 else 'them'} too "
               "(--allow-other-pending runs anyway)")
        return result

    listing = requeue_listing(applied_path, queued_path, since)
    not_rerun = {m["meeting_id"] for m in listing["meetings"] if not m["rerun"]}
    todo = [m for m in applied if m["meeting_id"] in not_rerun][:max(int(max_meetings), 0)]
    for meeting in todo:
        where = f"{meeting['date']} clip {meeting['clip']}"
        # A meeting the queued record names was queued by an earlier run that
        # stopped part way: its finished rows are not queued again, and only
        # the rows still pending are run.
        named = queued.get(meeting["meeting_id"])
        ids = _queue_meeting(meeting, queued_path) if named is None else []
        mine = (named or set()) | set(ids)
        to_run = _pending_among(mine)
        report(f"{where} queued={len(ids)} to run={to_run}")
        entry = {"meeting_id": meeting["meeting_id"], "clip": meeting["clip"], "date": str(meeting["date"]),
                 "queued": len(ids), "still_pending": to_run}
        result["meetings"].append(entry)
        try:
            remaining = to_run
            while remaining > 0:
                limit = min(remaining, AI_MAX_BATCH_SIZE)
                worker.run_once(stage="items", limit=limit, notes="agenda_text_requeue")
                remaining -= limit
        except Exception as exc:  # the budget stop included; nothing after this meeting is queued
            result["stopped"] = f"the run of clip {meeting['clip']} raised: {exc}"
            report(f"STOPPED: {result['stopped']}")
            break
        entry["still_pending"] = _pending_among(mine)
        with db() as conn:
            spent = worker._today_spend(conn)
        report(f"{where} run; still pending={entry['still_pending']}; spent today=${spent:.4f}")
        if entry["still_pending"]:
            result["stopped"] = f"the run of clip {meeting['clip']} left {_rows(entry['still_pending'])} pending"
            report(f"STOPPED: {result['stopped']}")
            break
    return result
