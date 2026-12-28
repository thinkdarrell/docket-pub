"""The vote-linking pilot's files: what its local copy holds, read and written out for part two.

The pilot (plan `birmingham-vote-linking-pilot`) reads a copy of three years of Birmingham's
rows on the operator's machine. This service reads that copy and writes to no database: every
transaction here is declared read-only. Nothing in the daily path calls it.

`list_items` gives a city's agenda items that are not headings, each with its full text, its
printed number and the section heading of the agenda it stands under, the items of tuning
meetings apart from the items of held meetings (`held_out` and `reserve`,
`docket.services.pilot_snapshot.meeting_class`). No session of the pilot reads the held list
row by row; `scripts/vote_pilot.py items` writes the two to separate files.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading, leading_marker
from docket.analysis.agenda_parser import item_sections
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
