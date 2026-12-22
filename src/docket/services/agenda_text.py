"""The text of a city's archived agenda items against its agenda PDFs: the reads.

An archived Birmingham council meeting's stored items mostly hold the labels
of the city's video player, cut at about 255 characters, and not the text of
the agenda PDF the city publishes for the same meeting. This service lists the
meetings of a window (`list_window`), fetches each one's agenda PDF into a
cache directory, politely (`fetch_agendas`), and says what would change if
the PDF's text were written onto the stored rows (`plan_window`). It writes
nothing to the database: `plan_window` reads in a transaction it declares
read-only. The rules of the match are `docket.analysis.agenda_match`'s.

The cache holds, per clip, `<clip>.pdf` and `<clip>.txt` (the PDF's text as
`extract_text_from_pdf` gives it, which is what ingest parses), or
`<clip>.skip`, one line saying why there is no text.

Plan `birmingham-items-match-city-documents`, M3.
"""

from __future__ import annotations

import shutil
import time
from datetime import date
from pathlib import Path

import psycopg2.extras
import requests

from docket.analysis import agenda_match
from docket.analysis.agenda_parser import parse_agenda
from docket.analysis.minutes_parser import extract_text_from_pdf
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

# Seconds after every request to the city, and the least a caller may ask for.
MIN_DELAY = 2.0

# Rows changed in meetings on or after this date are the AI re-run's count;
# rows before it keep their AI lines (the plan's Decision Log).
AI_RERUN_SINCE = date(2025, 1, 1)

NO_AGENDA = "no agenda"
FETCH_FAILED = "fetch failed"
NOT_FETCHED = "not fetched"
NO_MARKER = "no marker found in the text"
NO_STORED_ITEMS = "no stored items"
SHARE_ABOVE = "unmatched share above 25%"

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
    }


def _bump(counts: dict, key) -> None:
    counts[key] = counts.get(key, 0) + 1


def plan_window(slug: str, since: date, until: date, cache_dir: Path) -> dict:
    """What writing the cached agendas' text onto the stored rows would change.

    Returns `{"slug", "since", "until", "meetings", "totals", "stop"}`.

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

    The totals count rows by outcome and the unmatched share over every
    meeting that was compared (the ones skipped for their share included);
    everything else over planned meetings only. `stop` is true when the
    unmatched share is above 5%.
    """
    cache_dir = Path(cache_dir)
    totals = _new_totals()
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
        }
        meetings.append(entry)
        totals["meetings"] += 1
        rows = rows_by_meeting.get(meeting["id"], [])

        text, reason = _cached(cache_dir, clip)
        if reason is None and not rows:
            reason = NO_STORED_ITEMS
        parsed_items = parse_agenda(text) if reason is None else []
        if reason is None and not parsed_items:
            reason = NO_MARKER
        matched = agenda_match.match_rows(rows, parsed_items) if reason is None else None
        if matched is not None and matched.skip_reason:
            reason = matched.skip_reason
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
                entry["unmatched"].append(_unmatched_entry(match))
        totals["marker_rows"] += marker_rows
        totals["unmatched_rows"] += len(entry["unmatched"])
        if marker_rows and len(entry["unmatched"]) / marker_rows > MEETING_SKIP_SHARE:
            entry["reason"] = SHARE_ABOVE
            _bump(totals["meetings_skipped"], SHARE_ABOVE)
            continue

        entry["status"] = "planned"
        totals["meetings_planned"] += 1
        after_since = meeting["meeting_date"] >= AI_RERUN_SINCE
        groups: dict[str, list[int]] = {}
        for match in matched.rows:
            row = match.row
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
            for column in differing:
                if column in totals["columns_to_change"]:
                    totals["columns_to_change"][column] += 1
                if column in _ENRICHED and old[column] not in (None, "") and new[column] in (None, ""):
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

    if totals["marker_rows"]:
        totals["unmatched_share"] = totals["unmatched_rows"] / totals["marker_rows"]
    return {
        "slug": slug,
        "since": since,
        "until": until,
        "meetings": meetings,
        "totals": totals,
        "stop": totals["unmatched_share"] > UNMATCHED_STOP_SHARE,
    }

