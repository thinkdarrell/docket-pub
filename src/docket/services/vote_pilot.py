"""The vote-linking pilot's files: what its local copy holds, read and written out for part two.

The pilot (plan `birmingham-vote-linking-pilot`) reads a copy of three years of Birmingham's
rows on the operator's machine. This service reads that copy and writes to no database: every
transaction here is declared read-only. Nothing in the daily path calls it.

`list_items` gives a city's agenda items that are not headings, each with its full text, its
printed number and the section heading of the agenda it stands under, the items of tuning
meetings apart from the items of held meetings (`held_out` and `reserve`,
`docket.services.pilot_snapshot.meeting_class`). No session of the pilot reads the held list
row by row; `scripts/vote_pilot.py items` writes the two to separate files.

`read_texts` counts what the passage reader (`docket.analysis.vote_passage.read_passages`)
gives over cached minutes texts, `minutes-<clip>.txt`. It opens no database and returns
totals only, no vote's reading, so it may be run over the texts of held meetings.
"""

from __future__ import annotations

import re
import statistics
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading, leading_marker
from docket.analysis.agenda_parser import item_sections
from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_passage import ROLES, read_passages
from docket.db import db
from docket.services.pilot_snapshot import meeting_class

TUNING = "tuning"

_FULL_TEXT_RE = re.compile(r"\S")


def _new_year() -> dict:
    return {"items": 0, "headings": 0, "full_text": 0, "with_section": 0, "consent": 0,
            "sections": {}, "meetings_no_text": 0}


def _place(item: dict) -> tuple:
    """Where an item stands in its meeting: by its printed number read as an integer, then its
    id; an item whose number is not all digits, or that has none, after the numbered ones."""
    number = item["printed_number"]
    if number is not None and number.isdigit():
        return (0, int(number), item["item_id"])
    return (1, 0, item["item_id"])


def list_items(slug: str, since: date, until: date, cache_dir: Path) -> dict:
    """The items of a city's archived meetings dated `since` to `until` that are not headings.

    Returns `{"tuning", "held", "years"}`. `tuning` holds the items of meetings whose class is
    `tuning` and `held` those of `held_out` and `reserve` meetings, each list in the order of
    the meeting's date, the meeting's id and the item's place. An item is `{"item_id",
    "meeting_id", "clip", "meeting_date", "class", "printed_number", "marker", "is_consent",
    "section", "title", "description", "position"}`.

    A heading (`docket.analysis.agenda_match.is_heading`: no leading marker and no
    description) is left out and counted. `printed_number` is the number of the title's
    leading marker, or the row's `item_number` when it has no marker: a player row's
    `item_number` is its place in the video player's list and not the number the agenda
    prints. `marker` is the marker's text, or None. `section` is what
    `docket.analysis.agenda_parser.item_sections` gives that number in the meeting's cached
    agenda text, `cache_dir/<clip>.txt`; None when the text is not there, when it prints no
    such number, and when no heading stands before the item. `position` counts from 1 in the
    order of the printed number, then the id.

    `years` holds, for each year with an item or a heading, `items` (not headings),
    `headings`, `full_text` (items whose description holds a character that is not white
    space), `with_section`, `consent`, `sections` (each heading seen with its count) and
    `meetings_no_text` (meetings that hold an item that is not a heading and have no cached
    agenda text).

    Reads in one transaction declared read-only, and writes nothing. An unknown city raises
    ValueError.
    """
    cache_dir = Path(cache_dir)
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
        city = cur.fetchone()
        if city is None:
            raise ValueError(f"no municipality with slug {slug!r}")
        cur.execute(
            """SELECT m.id, m.external_id, m.meeting_date
                 FROM meetings m
                WHERE m.municipality_id = %s
                  AND m.external_id ~ '^[0-9]+$'
                  AND m.meeting_date >= %s
                  AND m.meeting_date <= %s
                ORDER BY m.meeting_date, m.id""",
            (city["id"], since, until),
        )
        meetings = [dict(row) for row in cur.fetchall()]
        rows_by_meeting: dict[int, list[dict]] = {}
        if meetings:
            cur.execute(
                """SELECT id, meeting_id, item_number, title, description, is_consent
                     FROM agenda_items
                    WHERE meeting_id = ANY(%s)
                    ORDER BY id""",
                ([m["id"] for m in meetings],),
            )
            for row in cur.fetchall():
                rows_by_meeting.setdefault(row["meeting_id"], []).append(dict(row))

    result: dict = {"tuning": [], "held": [], "years": {}}
    for meeting in meetings:
        rows = rows_by_meeting.get(meeting["id"], [])
        if not rows:
            continue
        clip = str(meeting["external_id"])
        klass = meeting_class(clip)
        year = result["years"].setdefault(meeting["meeting_date"].year, _new_year())
        text_path = cache_dir / f"{clip}.txt"
        sections = item_sections(text_path.read_text()) if text_path.exists() else None

        items: list[dict] = []
        for row in rows:
            if is_heading(row):
                year["headings"] += 1
                continue
            marker = leading_marker(row["title"])
            if marker is not None:
                number = marker.number
            else:
                number = None if row["item_number"] is None else str(row["item_number"])
            items.append({
                "item_id": row["id"],
                "meeting_id": meeting["id"],
                "clip": clip,
                "meeting_date": meeting["meeting_date"].isoformat(),
                "class": klass,
                "printed_number": number,
                "marker": marker.marker if marker is not None else None,
                "is_consent": row["is_consent"],
                "section": sections.get(number) if sections is not None and number is not None else None,
                "title": row["title"],
                "description": row["description"],
            })
        if not items:
            continue
        if sections is None:
            year["meetings_no_text"] += 1
        items.sort(key=_place)
        for position, item in enumerate(items, start=1):
            item["position"] = position
            year["items"] += 1
            year["full_text"] += bool(_FULL_TEXT_RE.search(item["description"] or ""))
            year["consent"] += bool(item["is_consent"])
            if item["section"] is not None:
                year["with_section"] += 1
                year["sections"][item["section"]] = year["sections"].get(item["section"], 0) + 1
        result[TUNING if klass == TUNING else "held"].extend(items)
    return result


# --- The passage reader over cached minutes texts ------------------------------------------

_MINUTES_FILE_RE = re.compile(r"^minutes-(\d+)\.txt$")


def _cached_clips(cache_dir: Path) -> list[str]:
    """The clips whose minutes text the cache holds, in the order of their numbers."""
    found = (_MINUTES_FILE_RE.match(path.name) for path in cache_dir.iterdir())
    return sorted((match.group(1) for match in found if match), key=int)


def read_texts(cache_dir: Path, clips: Sequence[str] | None = None) -> dict:
    """What `read_passages` gives over cached minutes texts, counted. Opens no database.

    Reads `cache_dir/minutes-<clip>.txt` for each clip named, or for every such file; a
    clip named whose text is not cached is a ValueError. Returns totals over the votes read:

    - `texts`, `votes`;
    - `declared` (a declaration was read), `declared_result` (it gives a result),
      `differs_from_count` (that result is not the one the tally's count gives: failed when
      the nays outnumber the ayes, else passed);
    - `opens_document`, `with_number`, `motion`, `caption`;
    - `earlier_unit` (opens nothing and takes an earlier vote's unit), `no_unit`;
    - `two_introductions` (the span holds two or more introduction lines), `heading_differs`
      (a vote with a number whose passage's last heading line prints another: where
      `own_number`, the daily reader's rule, would differ);
    - `roles`, a count for each value of `ROLES`;
    - `units` (documents opened that a vote names as its unit) and `units_with_more_votes`
      (those two or more votes name);
    - `consent_failed_against_count` (a unanimous-consent motion declared failed whose count
      passes) and `unread_tallies` (passages that hold an `Ayes:` label no vote was read from);
    - `passage_chars`: how many passages are under 600 characters, 600 to 1,499, 1,500 to
      4,999, 5,000 and over, and the median length (the lower of two middle values).
    """
    names = list(clips) if clips is not None else _cached_clips(cache_dir)
    for clip in names:
        if not (cache_dir / f"minutes-{clip}.txt").is_file():
            raise ValueError(f"no minutes text of clip {clip} in {cache_dir}")
    totals = {key: 0 for key in (
        "texts", "votes", "declared", "declared_result", "differs_from_count", "opens_document",
        "with_number", "motion", "caption", "earlier_unit", "no_unit", "two_introductions",
        "heading_differs")}
    totals["roles"] = {role: 0 for role in ROLES}
    totals.update(units=0, units_with_more_votes=0, consent_failed_against_count=0, unread_tallies=0)
    lengths: list[int] = []
    for clip in names:
        text = (cache_dir / f"minutes-{clip}.txt").read_text(encoding="utf-8")
        votes = parse_minutes(text).votes
        passages = read_passages(text)
        totals["texts"] += 1
        totals["votes"] += len(passages)
        named: dict[int, int] = {}
        for vote, passage in zip(votes, passages):
            lengths.append(len(passage.text))
            totals["roles"][passage.role] += 1
            totals["declared"] += passage.declared_text is not None
            if passage.declared_result is not None:
                totals["declared_result"] += 1
                if passage.declared_result != vote.result:
                    totals["differs_from_count"] += 1
                    totals["consent_failed_against_count"] += (
                        passage.role == "unanimous_consent" and passage.declared_result == "failed")
            totals["opens_document"] += passage.opens_document
            totals["with_number"] += passage.number is not None
            totals["motion"] += passage.motion_text is not None
            totals["caption"] += passage.caption is not None
            totals["earlier_unit"] += not passage.opens_document and passage.unit >= 0
            totals["no_unit"] += passage.unit < 0
            totals["two_introductions"] += passage.introductions >= 2
            totals["heading_differs"] += (
                passage.number is not None and passage.heading_numbers[-1] != passage.number)
            totals["unread_tallies"] += passage.unread_tallies > 0
            if passage.unit >= 0:
                named[passage.unit] = named.get(passage.unit, 0) + 1
        totals["units"] += len(named)
        totals["units_with_more_votes"] += sum(1 for count in named.values() if count > 1)
    totals["passage_chars"] = {
        "under_600": sum(1 for n in lengths if n < 600),
        "600_to_1499": sum(1 for n in lengths if 600 <= n < 1500),
        "1500_to_4999": sum(1 for n in lengths if 1500 <= n < 5000),
        "5000_and_over": sum(1 for n in lengths if n >= 5000),
        "median": statistics.median_low(lengths) if lengths else 0,
    }
    return totals
