"""The agenda items of a city whose own documents say why no vote was taken on them: the listing the operator
reads, the one write that puts the value on `agenda_items.no_vote_reason`, and the check.

The rules are `docket.analysis.no_vote_reason`'s; this module finds the items they are asked about, and owns
the transactions. An item is asked about when its meeting is an archived one (`external_id` all digits) that
holds minutes votes the rematch reads (`source` `minutes_text`, no `minutes_reader`), is not in `hold_clips`, and
the item is no heading, has no active vote link, and would get none from the rematch
(`docket.services.vote_passage_rematch.plan_rematch` over the same year: its `new_link` items are counted
`planned` and left to it). A row whose printed number has another row with a link, or one the rematch would
link, is a duplicate of that row and is not asked about either.

`list_no_vote_items(slug, year, minutes_dir=..., agendas_dir=..., hold_clips=...)` reads `minutes-<clip>.txt` and
`<clip>.txt` from the two directories and the database in transactions declared read-only. It returns `{"slug",
"year", "reader", "migrated", "meetings", "counts", "items"}`. `items` holds one record for each item the
documents give a value, in date and agenda order: `item_id`, `meeting_id`, `clip`, `meeting_date`,
`printed_number`, `no_vote_reason`, `source` (`agenda` or `minutes`), `basis`, `words` (the document's own),
`text` (the head of the item's), `words_md5` (of the row's title and description as the value was read from
them) and `state`: `would mark`; `already marked`; or `marked <value>, left alone`, where the row carries
another one (a value is never written over). `counts` has `meetings`, `held`, `no_agenda_text` and
`no_minutes_text` (meetings read without that text), `items`, `linked`, `planned`, `duplicates`, `asked`,
`by_reason` (each value), `withheld` (items a rule gave a value and the minutes' own roll call took it back),
`no_value` (each of the analysis's NO_VALUE), and `would_mark`, `already_marked`, `marked_otherwise`.

`apply_no_vote(slug, listing, expect=..., save_path=..., write=...)` writes the listing's `would mark` items, and
computes nothing again, so that what is written is what was read. `expect` is their count. It finds which of them
still stand as listed: the city's row, with no value, no active vote link, and the same title and description
(`words_md5`); the others are counted under `skipped` by why. Without `write` the transaction is declared
read-only and stops there. With it, the standing rows are read under `FOR UPDATE`, which a new link to one of
them waits for; their ids and values are saved to `save_path`, opened with `"x"` and synced; and one UPDATE,
which repeats every condition, sets `no_vote_reason` and nothing else (the table's trigger computes `search_vector`
again from the same words and search cards, as at every update of an item). A row count that is not the
standing rows' rolls the transaction back and removes the file. The outcome is one of the four of
`docket.services.heading_links`: `nothing to do` (nothing stands, which is every second run), `not as
expected`, `dry run`, `written`. The undo is the statement of
`docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql` over the save file.

`check_no_vote(slug)` counts the city's items by value and lists the one fault there is: a value on an item
that has an active vote link, which the matcher or a ruling made since. The page prints the vote and not
the value, so the fault misleads no reader; it says the value is to be cleared.

Plan `birmingham-vote-rematch`, M6; decision `0184`.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

import psycopg2.extras

from docket.analysis.no_vote_reason import NO_VALUE, headings_above, read_meeting
from docket.db import db
from docket.models.no_vote import NO_VOTE_REASONS
from docket.services.heading_links import (
    DRY_RUN,
    NOT_AS_EXPECTED,
    NOTHING_TO_DO,
    WRITTEN,
    Refused,
    _city_id,
    _has_column,
)
from docket.services.vote_passage_rematch import (
    MINUTES_SOURCE,
    _groups,
    items_of,
    plan_rematch,
)

MIGRATION = "056_no_vote_reason"
WOULD_MARK = "would mark"
ALREADY_MARKED = "already marked"
TEXT_MAX = 120

# Why a listed item no longer stands when the apply looks at it.
GONE = "no such item"
MARKED = "has a value"
LINKED = "has an active link"
OTHER_WORDS = "other words"
SKIPS = (GONE, MARKED, LINKED, OTHER_WORDS)

# The words a value was read from, as one fingerprint; the listing and the two statements of the apply share it.
_WORDS_MD5 = "md5(COALESCE(ai.title, '') || E'\\x1f' || COALESCE(ai.description, ''))"


def _refuse_unmigrated(cur) -> None:
    if not _has_column(cur, "agenda_items", "no_vote_reason"):
        raise Refused("refused: this database has no column agenda_items.no_vote_reason "
                      f"(migration {MIGRATION} is not applied); nothing written")


def _text(directory: Path, name: str) -> str | None:
    path = Path(directory) / name
    return path.read_text(encoding="utf-8") if path.is_file() else None


def list_no_vote_items(slug: str, year: int, *, minutes_dir: Path, agendas_dir: Path,
                       hold_clips: Sequence[str] = ()) -> dict:
    """The items of the city's meetings of `year` whose documents say why no vote was taken; the module's
    docstring states the record. Reads only. Raises ValueError for an unknown slug."""
    plan = plan_rematch(slug, minutes_dir, years=[year], hold_clips=hold_clips)
    # What the apply would write, and no item a method switched off proposes beside it for a consent vote.
    planned = {item_id for meeting in plan["meetings"] for write in meeting["writes"] for item_id in write["item_ids"]}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        city_id = _city_id(cur, slug)
        migrated = _has_column(cur, "agenda_items", "no_vote_reason")
        cur.execute(
            """SELECT m.id, m.external_id AS clip, m.meeting_date
                 FROM meetings m
                WHERE m.municipality_id = %s AND m.external_id ~ '^[0-9]+$'
                  AND EXTRACT(YEAR FROM m.meeting_date)::int = %s
                  AND EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = %s
                                 AND v.minutes_reader IS NULL)
                ORDER BY m.meeting_date, m.id""",
            (city_id, year, MINUTES_SOURCE),
        )
        meetings = cur.fetchall()
        meeting_ids = [meeting["id"] for meeting in meetings]
        items = items_of(cur, meeting_ids)
        cur.execute(
            f"""SELECT ai.id, ai.meeting_id, ai.title, ai.description, ai.section, {_WORDS_MD5} AS words_md5,
                       {'ai.no_vote_reason' if migrated else 'NULL::text'} AS no_vote_reason,
                       EXISTS (SELECT 1 FROM vote_agenda_items vai
                                WHERE vai.agenda_item_id = ai.id AND vai.is_active) AS linked
                  FROM agenda_items ai WHERE ai.meeting_id = ANY(%s) ORDER BY ai.meeting_id, ai.id""",
            (meeting_ids,),
        )
        rows_of: dict[int, list[dict]] = {meeting_id: [] for meeting_id in meeting_ids}
        for row in cur.fetchall():
            rows_of[row["meeting_id"]].append(row)

    counts = Counter()
    by_reason: Counter = Counter()
    no_value: Counter = Counter()
    listed: list[dict] = []
    held = {str(clip) for clip in hold_clips}
    for meeting in meetings:
        counts["meetings"] += 1
        if meeting["clip"] in held:
            counts["held"] += 1
            continue
        rows = {row["id"]: row for row in rows_of[meeting["id"]]}
        meeting_items = items[meeting["id"]]
        settled = {item["item_id"] for item in meeting_items if rows[item["item_id"]]["linked"]}
        counts["items"] += len(meeting_items)
        counts["linked"] += len(settled)
        would_link = {item["item_id"] for item in meeting_items if item["item_id"] in planned} - settled
        counts["planned"] += len(would_link)
        settled |= would_link
        duplicates = {item_id for item_id, group in _groups(meeting_items).items() if group & settled} - settled
        counts["duplicates"] += len(duplicates)
        asked = {item["item_id"] for item in meeting_items} - settled - duplicates
        counts["asked"] += len(asked)
        minutes_text = _text(minutes_dir, f"minutes-{meeting['clip']}.txt")
        agenda_text = _text(agendas_dir, f"{meeting['clip']}.txt")
        counts["no_minutes_text"] += minutes_text is None
        counts["no_agenda_text"] += agenda_text is None
        readings = read_meeting(meeting_items, wanted=asked, above=headings_above(rows_of[meeting["id"]]),
                                agenda_text=agenda_text, minutes_text=minutes_text)
        for item in meeting_items:
            reading = readings.get(item["item_id"])
            if reading is None:
                continue
            if reading.reason is None:
                no_value[reading.basis] += 1
                counts["withheld"] += reading.withheld is not None
                continue
            row = rows[item["item_id"]]
            by_reason[reading.reason] += 1
            if row["no_vote_reason"] is None:
                state = WOULD_MARK
                counts["would_mark"] += 1
            elif row["no_vote_reason"] == reading.reason:
                state = ALREADY_MARKED
                counts["already_marked"] += 1
            else:
                state = f"marked {row['no_vote_reason']}, left alone"
                counts["marked_otherwise"] += 1
            listed.append({
                "item_id": item["item_id"], "meeting_id": meeting["id"], "clip": meeting["clip"],
                "meeting_date": meeting["meeting_date"].isoformat(), "printed_number": item["printed_number"],
                "no_vote_reason": reading.reason, "source": reading.source, "basis": reading.basis,
                "words": reading.words, "text": " ".join((row["description"] or row["title"] or "").split())[:TEXT_MAX],
                "words_md5": row["words_md5"], "state": state,
            })
    names = ("meetings", "held", "no_agenda_text", "no_minutes_text", "items", "linked", "planned", "duplicates",
             "asked", "withheld", "would_mark", "already_marked", "marked_otherwise")
    return {
        "slug": slug, "year": year, "reader": plan["reader"], "migrated": migrated,
        "counts": {**{name: counts[name] for name in names},
                   "by_reason": {reason: by_reason[reason] for reason in NO_VOTE_REASONS},
                   "no_value": {basis: no_value[basis] for basis in NO_VALUE}},
        "items": listed,
    }


_STANDING_SQL = f"""SELECT ai.id, {_WORDS_MD5} AS words_md5, ai.no_vote_reason,
       EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id = ai.id AND vai.is_active) AS linked
  FROM agenda_items ai
  JOIN meetings m ON m.id = ai.meeting_id
 WHERE ai.id = ANY(%s) AND m.municipality_id = %s
 ORDER BY ai.id"""

# Every condition again, in the statement itself.
_MARK_SQL = f"""UPDATE agenda_items ai
   SET no_vote_reason = w.reason
  FROM unnest(%s::int[], %s::text[], %s::text[]) AS w(item_id, reason, words_md5)
 WHERE ai.id = w.item_id
   AND ai.no_vote_reason IS NULL
   AND {_WORDS_MD5} = w.words_md5
   AND EXISTS (SELECT 1 FROM meetings m WHERE m.id = ai.meeting_id AND m.municipality_id = %s)
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id = ai.id AND vai.is_active)"""


def _skip(item: dict, row: dict | None) -> str | None:
    """Why a listed item no longer stands, or None."""
    if row is None:
        return GONE
    if row["no_vote_reason"] is not None:
        return MARKED
    if row["linked"]:
        return LINKED
    if row["words_md5"] != item["words_md5"]:
        return OTHER_WORDS
    return None


def apply_no_vote(slug: str, listing: dict, *, expect: int, save_path: Path, write: bool = False) -> dict:
    """Write a listing's values, guarded as the module's docstring states.

    Returns `{"slug", "outcome", "listed", "would_mark", "skipped", "marked", "save_path"}`: `listed` the
    listing's `would mark` items, `would_mark` those that still stand, `skipped` the others counted by why (each
    of `SKIPS`), `marked` the statement's row count. Raises `ValueError` for an unknown slug; `FileExistsError`,
    before any row is written, when `save_path` exists; `Refused`, with nothing written, on a database without
    migration 056 and on a row count that is not the standing rows'.
    """
    listed = [item for item in listing["items"] if item["state"] == WOULD_MARK]
    result = {"slug": slug, "outcome": NOTHING_TO_DO, "listed": len(listed), "would_mark": 0,
              "skipped": dict.fromkeys(SKIPS, 0), "marked": 0, "save_path": None}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        if not write:
            cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        _refuse_unmigrated(cur)
        if not listed:
            return result
        if len(listed) != expect:
            result["outcome"] = NOT_AS_EXPECTED
            return result
        # Under the lock no other writer changes a row, or links one, before the statement below.
        cur.execute(_STANDING_SQL + (" FOR UPDATE OF ai" if write else ""),
                    ([item["item_id"] for item in listed], city_id))
        rows = {row["id"]: row for row in cur.fetchall()}
        standing = []
        for item in listed:
            why = _skip(item, rows.get(item["item_id"]))
            if why is None:
                standing.append(item)
            else:
                result["skipped"][why] += 1
        result["would_mark"] = len(standing)
        if not standing:
            return result
        if not write:
            result["outcome"] = DRY_RUN
            return result

        save_path = Path(save_path)
        if save_path.exists():
            raise FileExistsError(f"{save_path} exists and is not written over; name a save file that does not exist")
        document = json.dumps({"slug": slug, "year": listing["year"], "rows": [
            {"id": item["item_id"], "no_vote_reason": item["no_vote_reason"], "clip": item["clip"],
             "printed_number": item["printed_number"]} for item in standing]}, indent=1)
        try:
            with open(save_path, "x", encoding="utf-8") as handle:
                handle.write(document + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            cur.execute(_MARK_SQL, ([item["item_id"] for item in standing],
                                    [item["no_vote_reason"] for item in standing],
                                    [item["words_md5"] for item in standing], city_id))
            if cur.rowcount != len(standing):
                raise Refused(f"refused: {cur.rowcount} rows would change where {len(standing)} were to be marked; "
                              "rolled back")
        except FileExistsError:
            raise   # another run's file, made since the line above looked
        except BaseException:
            # Nothing of this transaction is kept, so the file would describe a write that was not made.
            save_path.unlink(missing_ok=True)
            raise
        result.update(outcome=WRITTEN, marked=cur.rowcount, save_path=save_path)
        return result


def check_no_vote(slug: str) -> dict:
    """The city's items counted by value, and every item that has both a value and an active vote link.

    Returns `{"slug", "items", "marked", "by_reason", "linked_and_marked", "ok"}`: `items` every row of
    `agenda_items` of the city, `marked` those with a value, `by_reason` a count for each of `NO_VOTE_REASONS`,
    `linked_and_marked` one `{"item_id", "clip", "meeting_date", "no_vote_reason"}` per fault, and `ok` true when
    there is none. One transaction, declared read-only. Raises `ValueError` for an unknown slug and `Refused` on
    a database without migration 056.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        city_id = _city_id(cur, slug)
        _refuse_unmigrated(cur)
        cur.execute(
            """SELECT ai.no_vote_reason, count(*) AS n FROM agenda_items ai
                 JOIN meetings m ON m.id = ai.meeting_id
                WHERE m.municipality_id = %s GROUP BY 1""",
            (city_id,),
        )
        by_value = {row["no_vote_reason"]: row["n"] for row in cur.fetchall()}
        cur.execute(
            """SELECT ai.id AS item_id, m.external_id AS clip, m.meeting_date, ai.no_vote_reason
                 FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id
                WHERE m.municipality_id = %s AND ai.no_vote_reason IS NOT NULL
                  AND EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id = ai.id AND vai.is_active)
                ORDER BY m.meeting_date, ai.id""",
            (city_id,),
        )
        faults = [dict(row) for row in cur.fetchall()]
    items = sum(by_value.values())
    return {"slug": slug, "items": items, "marked": items - by_value.get(None, 0),
            "by_reason": {reason: by_value.get(reason, 0) for reason in NO_VOTE_REASONS},
            "linked_and_marked": faults, "ok": not faults}
