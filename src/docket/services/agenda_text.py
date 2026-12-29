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

Plan `birmingham-items-match-city-documents`, M3 (the reads) and M4 (the writes).
"""

from __future__ import annotations

import json
import shutil
import time
from collections.abc import Callable
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg2.extras
import requests

from docket.analysis import agenda_match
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


def plan_window(slug: str, since: date, until: date, cache_dir: Path, insert_empty: bool = False) -> dict:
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
    """
    cache_dir = Path(cache_dir)
    totals = _new_totals()
    if insert_empty:
        totals["meetings_given_items"] = 0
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
        whole_agenda = insert_empty and not rows
        if reason is None and not rows and not insert_empty:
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


def _apply_meeting(meeting: dict) -> tuple[list[int], list[int]]:
    """Write one meeting's changes and inserts in one transaction; the ids updated and inserted."""
    changes, inserts = meeting["changes"], meeting["inserts"]
    updated: list[int] = []
    inserted: list[int] = []
    with db() as conn, conn.cursor() as cur:
        if changes:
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


def apply_window(plan: dict, applied_path: Path, report: Callable[[str], None] = print) -> dict:
    """Write a plan's text onto the stored rows, meeting by meeting, newest first.

    `plan` is what `plan_window` returned. Nothing is written when the plan's
    `stop` is true or the database is larger than 800 MB; the size is read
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
    (None, "stop" or "size"), "bytes_before", "bytes_after", "meetings" (the
    lines written), "updated", "inserted", "guard_refused", "faulted" (one
    `{"meeting_id", "clip", "date", "error"}` per meeting rolled back),
    "stopped_for_size", "meetings_left" (clips)}`.
    """
    result = {
        "refused": None, "bytes_before": _database_bytes(), "bytes_after": None, "meetings": [],
        "updated": 0, "inserted": 0, "guard_refused": 0, "faulted": [],
        "stopped_for_size": False, "meetings_left": [],
    }
    size = result["bytes_after"] = result["bytes_before"]
    report(f"database size before={size} bytes")
    if plan["stop"]:
        result["refused"] = "stop"
        report(f"REFUSED: unmatched share {plan['totals']['unmatched_share'] * 100:.2f}% is above "
               f"{UNMATCHED_STOP_SHARE * 100:.0f}%; nothing written")
        return result
    if size > MAX_DATABASE_BYTES_TO_START:
        result["refused"] = "size"
        report(f"REFUSED: database size {size} bytes is above {MAX_DATABASE_BYTES_TO_START} bytes; nothing written")
        return result

    todo = sorted(
        (m for m in plan["meetings"] if m["status"] == "planned" and (m["changes"] or m["inserts"])),
        key=lambda m: (str(m["date"]), m["meeting_id"]),
        reverse=True,
    )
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
        try:
            updated, inserted = _apply_meeting(meeting)
        except Exception as exc:  # the meeting is rolled back; the run goes on
            error = (str(exc).strip().splitlines() or [type(exc).__name__])[0]
            result["faulted"].append({"meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                                      "date": str(meeting["date"]), "error": error})
            report(f"{where} FAULT, rolled back: {error}")
            continue
        refused = sorted({c["id"] for c in meeting["changes"]} - set(updated))
        line = {"slug": plan["slug"], "meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                "date": str(meeting["date"]), "updated": updated, "inserted": inserted, "refused": refused}
        _append(applied_path, line)
        result["meetings"].append(line)
        result["updated"] += len(updated)
        result["inserted"] += len(inserted)
        result["guard_refused"] += len(refused)
        report(f"{where} updated={len(updated)} inserted={len(inserted)} left alone by the guard={len(refused)}")
    else:
        size = _database_bytes()

    result["bytes_after"] = size
    report(f"meetings applied={len(result['meetings'])} faulted={len(result['faulted'])} "
           f"rows updated={result['updated']} items inserted={result['inserted']} "
           f"rows left alone by the guard={result['guard_refused']}")
    report(f"database size before={result['bytes_before']} after={size} bytes")
    return result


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
