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

`plan_passages` pairs every stored minutes vote with the vote its meeting's cached minutes
print and gives each paired vote's reading, the tuning meetings' apart from the held
meetings', with each year's figures. Its lists of single votes name tuning meetings only; of
the held meetings it gives counts. `sample_passages` draws the sample of readings a person
rules on, from the tuning list alone.

`sample_held` draws the reader's second sample from the reserve lines of the held list (plan
`birmingham-vote-linking-pilot-rematch`): rows to read blind, which hold the minutes' words
around each tally and nothing the reader read, and the keyed rows, which hold the reader's
values. `compare_sample` sets a blind reading against the keyed rows. Neither opens a
database.

`rematch` sets each vote's own passage against its meeting's items
(`docket.analysis.vote_item_match.propose_links`) for the meetings of one class and gives one
proposal for each paired vote, with counts; `sample_links` draws the sample of proposals a
reading rules on, blind rows apart from keyed rows, and `compare_links` sets the reading
against the keyed rows. None of the three opens a database, and a proposal is a line of a
file: nothing here writes a link.
"""

from __future__ import annotations

import hashlib
import re
import statistics
from collections.abc import Iterable, Sequence
from datetime import date
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading, leading_marker
from docket.analysis.agenda_parser import item_sections
from docket.analysis.minutes_parser import parse_minutes, votes_as_first_read
from docket.analysis.vote_item_match import (
    CONSENT_SECTION,
    LINK,
    METHODS,
    NO_ITEM,
    REASONS,
    UNLINKED,
    propose_links,
    unit_text,
)
from docket.analysis.vote_passage import ROLES, read_passages
from docket.db import db
from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_number_recovery import _find_vote, _norm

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


# --- The passages of the stored votes -------------------------------------------------------

# The clips whose passages the plan's author and M4 read row by row; the sample leaves them out.
AUTHOR_READ_CLIPS = ("478", "482", "483", "955", "985", "991", "1602", "1611")

BY_TEXT = "by its text"
BY_FIRST_READING = "by the first reading"
NOT_FOUND = "not found in the minutes"
PAIRED_TWICE = "paired twice"
RESULT_DIFFERS = "result differs"
NO_MINUTES_LINK = "no minutes link"
NOT_FETCHED = "minutes not fetched"
SHARES = "shares its minutes"

CONSENT_KEEP = 3000          # of a consent agenda's passage, the first and the last so many characters
AFTER_TALLY = 400            # the minutes' own words after a tally, kept beside the reading
CUT_MARK = "\n[...]\n"

_PASSAGE_FIELDS = ("index", "span_start", "start", "end", "declared_end", "text", "opens_document",
                   "introductions", "unread_tallies", "heading_numbers", "number", "caption", "motion_text",
                   "declared_text", "declared_result", "role", "unit")
_COUNTS = (
    "meetings", "minutes_read", "no_minutes_link", "not_fetched", "shares",
    "minutes_votes", "by_text", "by_first_reading", "not_found", "paired_twice",
    "votes_no_minutes_link", "votes_not_fetched", "votes_shares", "printed_not_stored", "video_votes",
    "declared", "declared_result", "same_as_stored", "differs",
    "opens_document", "earlier_unit", "no_unit", "two_introductions", "unit_stored",
    "with_number", "number_same", "number_differs", "stored_not_read", "read_not_stored", "number_neither",
    "heading_differs", "motion", "caption", "consent_failed_against_count", "unread_tallies",
    "raw_text_bytes", "passage_bytes")


def _new_passage_counts() -> dict:
    counts: dict = {key: 0 for key in _COUNTS}
    counts["roles"] = {role: 0 for role in ROLES}
    counts["lengths"] = []
    return counts


def _bands(lengths: list[int]) -> dict:
    return {
        "under_600": sum(1 for n in lengths if n < 600),
        "600_to_1499": sum(1 for n in lengths if 600 <= n < 1500),
        "1500_to_4999": sum(1 for n in lengths if 1500 <= n < 5000),
        "5000_and_over": sum(1 for n in lengths if n >= 5000),
        "median": statistics.median_low(lengths) if lengths else 0,
    }


def _pair(row: dict, parsed: list, first: list) -> tuple[str, int | None]:
    """How a stored minutes vote is found in its minutes, and the place of the vote it is.

    First as the recovery finds it (`_find_vote`: the parsed vote at the place its
    `external_id` names when the texts agree, else the one parsed vote with its text). Failing
    that, when its text is the text of exactly one vote of the reading before the tally rule,
    it is the rule's vote at that vote's `Ayes:` label. Otherwise it is not found.
    """
    hit = _find_vote(parsed, row)
    if hit is not None:
        return BY_TEXT, next(place for place, vote in enumerate(parsed) if vote is hit)
    stored = _norm(row["raw_text"])
    same = [vote for vote in first if _norm(vote.raw_text) == stored]
    if len(same) == 1:
        for place, vote in enumerate(parsed):
            if vote.tally_start == same[0].tally_start:
                return BY_FIRST_READING, place
    return NOT_FOUND, None


def _passage_line(meeting: dict, row: dict, how: str, vote, passage, text: str,
                  unit_vote_id: int | None, item_ids: list[int]) -> dict:
    line = {
        "vote_id": row["id"],
        "meeting_id": meeting["id"],
        "clip": meeting["clip"],
        "meeting_date": meeting["meeting_date"].isoformat(),
        "class": meeting["class"],
        "paired": how,
        "raw_text_md5": hashlib.md5((row["raw_text"] or "").encode("utf-8")).hexdigest(),
        "result": row["result"],
        "resolution_number": row["resolution_number"],
        "yeas": row["yeas"],
        "nays": row["nays"],
        "abstentions": row["abstentions"],
    }
    for name in _PASSAGE_FIELDS:
        line[name] = getattr(passage, name)
    line["heading_numbers"] = list(passage.heading_numbers)
    if passage.role == "consent_block" and len(passage.text) > 2 * CONSENT_KEEP:
        line["text"] = passage.text[:CONSENT_KEEP] + CUT_MARK + passage.text[-CONSENT_KEEP:]
    line["unit_vote_id"] = unit_vote_id
    line["passage_chars"] = len(passage.text)
    line["tally"] = text[vote.tally_start:vote.block_end].strip()
    line["after_tally"] = text[vote.block_end:vote.block_end + AFTER_TALLY]
    line["minutes_url"] = meeting["minutes_url"]
    line["item_ids"] = item_ids
    return line


def _count_reading(counts: dict, row: dict, vote, line: dict) -> None:
    counts["roles"][line["role"]] += 1
    counts["lengths"].append(line["passage_chars"])
    counts["declared"] += line["declared_text"] is not None
    if line["declared_result"] is not None:
        counts["declared_result"] += 1
        counts["same_as_stored" if line["declared_result"] == row["result"] else "differs"] += 1
        counts["consent_failed_against_count"] += (
            line["role"] == "unanimous_consent" and line["declared_result"] == "failed"
            and vote.result == "passed")
    counts["opens_document"] += line["opens_document"]
    counts["earlier_unit"] += not line["opens_document"] and line["unit"] >= 0
    counts["no_unit"] += line["unit"] < 0
    counts["unit_stored"] += line["unit_vote_id"] is not None
    counts["two_introductions"] += line["introductions"] >= 2
    read, stored = line["number"], row["resolution_number"]
    counts["with_number"] += read is not None
    if read is not None and stored is not None:
        counts["number_same" if read == stored else "number_differs"] += 1
    elif stored is not None:
        counts["stored_not_read"] += 1
    elif read is not None:
        counts["read_not_stored"] += 1
    else:
        counts["number_neither"] += 1
    counts["heading_differs"] += read is not None and line["heading_numbers"][-1] != read
    counts["motion"] += line["motion_text"] is not None
    counts["caption"] += line["caption"] is not None
    counts["unread_tallies"] += line["unread_tallies"] > 0
    counts["raw_text_bytes"] += len((row["raw_text"] or "").encode("utf-8"))
    counts["passage_bytes"] += len(line["text"].encode("utf-8"))


def plan_passages(slug: str, since: date, until: date, cache_dir: Path,
                  clips: Sequence[str] | None = None) -> dict:
    """Every stored minutes vote of a city's archived meetings dated `since` to `until`, paired
    with the vote its minutes print, and that vote's reading. Writes nothing.

    The minutes of clip N are `cache_dir/minutes-N.txt`. `clips`, when given, names the
    meetings to read; the others of the window are left out of every figure.

    A meeting that holds a minutes vote is in one of four states. With no `minutes_url` its
    votes are `no minutes link`; with no cached text, `minutes not fetched`. When one of its
    minutes votes holds, word for word, the stored text of a minutes vote of a meeting of the
    city of another date, it `shares its minutes` with that meeting: nobody knows which of the
    two the minutes belong to, and its votes are counted and not read. Otherwise its minutes
    are read with `read_passages`, and each stored minutes vote is paired (`_pair`): `by its
    text`, `by the first reading`, or `not found in the minutes`. Two or more stored votes
    paired with one printed vote are `paired twice` and none of them is read. A printed vote
    no stored vote is paired with is counted `printed_not_stored`.

    Returns `{"tuning", "held", "years", "all", "listed", "held_counts", "shares"}`.

    `tuning` and `held` hold one line for each vote paired once, the lines of meetings whose
    class is `tuning` apart from those of `held_out` and `reserve` meetings, in the order of
    the meeting's date, its id and the vote's place in the minutes. A line holds `vote_id`,
    `meeting_id`, `clip`, `meeting_date`, `class`, `paired`, `raw_text_md5` (of the stored
    text as stored), the stored `result`, `resolution_number`, `yeas`, `nays` and
    `abstentions`; every field of the `VotePassage` (`text` whole, but for a consent agenda's
    vote its first and last 3,000 characters with `[...]` on a line between); `unit_vote_id`
    (the stored vote paired once with the vote that opened this vote's document, its own id
    when it opened it, or None); `passage_chars` (the length of the whole passage); `tally`
    (the tally as the minutes print it); `after_tally` (the minutes' next 400 characters, as
    they stand, the declaration among them); `minutes_url`; and `item_ids`, the items its
    active links name.

    `years` holds the counts of each year with a minutes vote and `all` their sums: the
    meetings by state, the minutes votes by how they were paired, and, over the votes paired
    once, how many have each field read, how the declared result and the number read compare
    with the stored `result` and `resolution_number`, the roles, and `passage_chars`.

    `listed` names single votes of tuning meetings only: one `{"kind", "vote_id",
    "meeting_date", "clip", ...}` for each declared result that is not the stored one (`result
    differs`, with `result`, `yeas`, `nays` and `declared_text`), each vote `not found in the
    minutes` and each `paired twice`. `held_counts` gives the same three kinds of the held
    meetings as numbers. `shares` names the tuning meetings that share their minutes, each
    with the other clip and its votes; `held_counts["shares"]` counts the held ones.

    Reads in one transaction declared read-only. An unknown city raises ValueError.
    """
    cache_dir = Path(cache_dir)
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
        city = cur.fetchone()
        if city is None:
            raise ValueError(f"no municipality with slug {slug!r}")
        cur.execute(
            """SELECT m.id, m.external_id AS clip, m.meeting_date, m.minutes_url
                 FROM meetings m
                WHERE m.municipality_id = %s
                  AND m.external_id ~ '^[0-9]+$'
                  AND m.meeting_date BETWEEN %s AND %s
                  AND (%s::text[] IS NULL OR m.external_id = ANY(%s::text[]))
                ORDER BY m.meeting_date, m.id""",
            (city["id"], since, until, list(clips) if clips is not None else None,
             list(clips) if clips is not None else None),
        )
        meetings = [dict(row) for row in cur.fetchall()]
        ids = [m["id"] for m in meetings]
        rows_by_meeting: dict[int, list[dict]] = {}
        video_by_meeting: dict[int, int] = {}
        links: dict[int, list[int]] = {}
        twins: dict[int, str] = {}
        if ids:
            cur.execute(
                """SELECT v.id, v.meeting_id, v.external_id, v.source, v.result, v.yeas, v.nays, v.abstentions,
                          v.resolution_number, v.raw_text
                     FROM votes v
                    WHERE v.meeting_id = ANY(%s)
                    ORDER BY v.id""",
                (ids,),
            )
            for row in cur.fetchall():
                if row["source"] == "minutes_text":
                    rows_by_meeting.setdefault(row["meeting_id"], []).append(dict(row))
                elif row["source"] == "video_ocr":
                    video_by_meeting[row["meeting_id"]] = video_by_meeting.get(row["meeting_id"], 0) + 1
            cur.execute(
                """SELECT l.vote_id, l.agenda_item_id
                     FROM vote_agenda_items l
                     JOIN votes v ON v.id = l.vote_id
                    WHERE v.meeting_id = ANY(%s) AND l.is_active
                    ORDER BY l.vote_id, l.agenda_item_id""",
                (ids,),
            )
            for row in cur.fetchall():
                links.setdefault(row["vote_id"], []).append(row["agenda_item_id"])
            # The statement of the plan's count P5: a meeting of another date that holds one of
            # this meeting's minutes votes word for word.
            cur.execute(
                """SELECT DISTINCT v.meeting_id, m2.external_id AS clip, m2.meeting_date, m2.id
                     FROM votes v
                     JOIN meetings m1 ON m1.id = v.meeting_id
                     JOIN votes w ON w.raw_text = v.raw_text AND w.source = 'minutes_text'
                     JOIN meetings m2 ON m2.id = w.meeting_id AND m2.municipality_id = m1.municipality_id
                                     AND m2.meeting_date <> m1.meeting_date
                    WHERE v.meeting_id = ANY(%s) AND v.source = 'minutes_text'
                    ORDER BY v.meeting_id, m2.meeting_date, m2.id""",
                (ids,),
            )
            for row in cur.fetchall():
                twins.setdefault(row["meeting_id"], str(row["clip"]))

    plan: dict = {"tuning": [], "held": [], "years": {}, "listed": [],
                  "held_counts": {RESULT_DIFFERS: 0, NOT_FOUND: 0, PAIRED_TWICE: 0, "shares": 0},
                  "shares": []}

    def name(kind: str, meeting: dict, row: dict, **more) -> None:
        if meeting["class"] == TUNING:
            plan["listed"].append({"kind": kind, "vote_id": row["id"],
                                   "meeting_date": meeting["meeting_date"].isoformat(),
                                   "clip": meeting["clip"], **more})
        else:
            plan["held_counts"][kind] += 1

    for meeting in meetings:
        meeting["clip"] = str(meeting["clip"])
        meeting["class"] = meeting_class(meeting["clip"])
        year = meeting["meeting_date"].year
        video = video_by_meeting.get(meeting["id"], 0)
        rows = rows_by_meeting.get(meeting["id"], [])
        if not rows:
            if video:
                plan["years"].setdefault(year, _new_passage_counts())["video_votes"] += video
            continue
        counts = plan["years"].setdefault(year, _new_passage_counts())
        counts["video_votes"] += video
        counts["meetings"] += 1
        counts["minutes_votes"] += len(rows)
        text_path = cache_dir / f"minutes-{meeting['clip']}.txt"
        if not meeting["minutes_url"]:
            counts["no_minutes_link"] += 1
            counts["votes_no_minutes_link"] += len(rows)
            continue
        if not text_path.is_file():
            counts["not_fetched"] += 1
            counts["votes_not_fetched"] += len(rows)
            continue
        if meeting["id"] in twins:
            counts["shares"] += 1
            counts["votes_shares"] += len(rows)
            if meeting["class"] == TUNING:
                plan["shares"].append({"clip": meeting["clip"], "meeting_date": meeting["meeting_date"].isoformat(),
                                       "with": twins[meeting["id"]], "votes": len(rows)})
            else:
                plan["held_counts"]["shares"] += 1
            continue

        counts["minutes_read"] += 1
        text = text_path.read_text(encoding="utf-8")
        parsed = parse_minutes(text).votes
        first = votes_as_first_read(text)
        passages = read_passages(text)
        found: dict[int, list[tuple[dict, str]]] = {}
        for row in rows:
            how, place = _pair(row, parsed, first)
            if place is None:
                counts["not_found"] += 1
                name(NOT_FOUND, meeting, row)
            else:
                found.setdefault(place, []).append((row, how))
        counts["printed_not_stored"] += len(parsed) - len(found)
        once = {place: pairs[0] for place, pairs in found.items() if len(pairs) == 1}
        for place in sorted(found):
            if place not in once:
                for row, _how in found[place]:
                    counts["paired_twice"] += 1
                    name(PAIRED_TWICE, meeting, row)
                continue
            row, how = once[place]
            counts["by_text" if how == BY_TEXT else "by_first_reading"] += 1
            passage = passages[place]
            unit_row = once.get(passage.unit)
            line = _passage_line(meeting, row, how, parsed[place], passage, text,
                                 unit_row[0]["id"] if unit_row else None, links.get(row["id"], []))
            _count_reading(counts, row, parsed[place], line)
            if line["declared_result"] is not None and line["declared_result"] != row["result"]:
                name(RESULT_DIFFERS, meeting, row, result=row["result"], yeas=row["yeas"], nays=row["nays"],
                     declared_text=line["declared_text"])
            plan[TUNING if meeting["class"] == TUNING else "held"].append(line)

    total = _new_passage_counts()
    for counts in plan["years"].values():
        for key in _COUNTS:
            total[key] += counts[key]
        for role in ROLES:
            total["roles"][role] += counts["roles"][role]
        total["lengths"] += counts["lengths"]
    for counts in [*plan["years"].values(), total]:
        counts["passage_chars"] = _bands(counts.pop("lengths"))
    plan["all"] = total
    return plan


# --- The sample of readings ------------------------------------------------------------------

SAMPLE_PER_YEAR = 30
SAMPLE_RARE = 30
RARE = "rare"
_COMMON_ROLES = ("adoption", "unanimous_consent", "consent_block")
SAMPLE_COLUMNS = ("n", "stratum", "vote_id", "clip", "meeting_date", "role", "declared_result", "stored_result",
                  "number", "unit_vote_id", "opens_document", "proposed", "wrong_fields", "quote", "operator",
                  "operator_note")


def _sample_key(line: dict) -> str:
    return hashlib.md5(f"passage-sample:{line['vote_id']}".encode()).hexdigest()


def _is_rare(line: dict) -> bool:
    return (line["role"] not in _COMMON_ROLES
            or (line["declared_result"] is not None and line["declared_result"] != line["result"])
            or line["introductions"] >= 2)


def _minutes_order(line: dict) -> tuple:
    return (line["meeting_date"], line["meeting_id"], line["index"])


def sample_passages(passages: Iterable[dict]) -> list[dict]:
    """The sample of readings a person rules on, drawn from the lines of the tuning file.

    Every line must be a tuning meeting's; a line of another class is a ValueError, so the
    held file cannot be sampled. The population is the lines whose clip is not one of
    `AUTHOR_READ_CLIPS`. The year stratum is, for each year, the 30 votes with the lowest
    `md5('passage-sample:' + str(vote_id))`. The rare stratum is drawn from the rest: the
    votes whose role is not `adoption`, `unanimous_consent` or `consent_block`, or whose
    declared result is not the stored one, or whose span holds two or more introductions;
    the 30 of them with the lowest such md5, all when there are fewer.

    Returns one row for each vote drawn, the years' strata in the order of the years and
    then the rare one, each in the order of the minutes: the sixteen `SAMPLE_COLUMNS` (`n`
    from 1; `stratum` the year or `rare`; the last five empty), and beside them `passage`,
    the line itself, and `unit_passage`, the line of the vote `unit_vote_id` names when that
    is another vote of the file, else None. The same lines give the same rows.
    """
    lines = list(passages)
    for line in lines:
        if line["class"] != TUNING:
            raise ValueError(f"a line of a {line['class']} meeting: the sample is drawn from tuning meetings only")
    by_id = {line["vote_id"]: line for line in lines}
    population = [line for line in lines if line["clip"] not in AUTHOR_READ_CLIPS]
    drawn: list[tuple[str, dict]] = []
    taken: set[int] = set()
    for year in sorted({line["meeting_date"][:4] for line in population}):
        of_year = sorted((line for line in population if line["meeting_date"][:4] == year), key=_sample_key)
        stratum = sorted(of_year[:SAMPLE_PER_YEAR], key=_minutes_order)
        drawn += [(year, line) for line in stratum]
        taken |= {line["vote_id"] for line in stratum}
    rest = sorted((line for line in population if line["vote_id"] not in taken and _is_rare(line)), key=_sample_key)
    drawn += [(RARE, line) for line in sorted(rest[:SAMPLE_RARE], key=_minutes_order)]

    rows = []
    for n, (stratum, line) in enumerate(drawn, start=1):
        unit = line["unit_vote_id"]
        rows.append({
            "n": n, "stratum": stratum, "vote_id": line["vote_id"], "clip": line["clip"],
            "meeting_date": line["meeting_date"], "role": line["role"],
            "declared_result": line["declared_result"], "stored_result": line["result"],
            "number": line["number"], "unit_vote_id": unit, "opens_document": line["opens_document"],
            "proposed": "", "wrong_fields": "", "quote": "", "operator": "", "operator_note": "",
            "passage": line,
            "unit_passage": by_id.get(unit) if unit is not None and unit != line["vote_id"] else None,
        })
    return rows


# --- The second sample: the reserve lines of the held file, read blind ----------------------

RESERVE = "reserve"
TWIN_CLIPS = ("453", "454", "952", "953")     # the four meetings that share their minutes (debt row D263)
SHEET_BEFORE = 1500          # the minutes' own words before a tally, on the blind sheet
HELD_COLUMNS = (*SAMPLE_COLUMNS, "unit")
BLIND_COLUMNS = ("n", "vote_id", "clip", "meeting_date", "stored_tally", "index", "tally_offset", "earlier_tallies",
                 "role", "result", "number", "opens", "unit", "quote", "note")
# The five judged fields: the keyed file's column, and the blind file's.
JUDGED = (("role", "role"), ("declared_result", "result"), ("number", "number"), ("opens_document", "opens"),
          ("unit", "unit"))
OWN = "own"
RIGHT = "right"
DIFFERS = "differs"


def _held_key(line: dict) -> str:
    return hashlib.md5(f"passage-sample-2:{line['vote_id']}".encode()).hexdigest()


def sample_held(passages: Iterable[dict], klass: str, cache_dir: Path) -> dict:
    """The reader's second sample, drawn from the reserve lines of the held file. Opens no database.

    `klass` must be `reserve`: any other is a ValueError, as is a line of a tuning meeting (the
    file is not the held file) and a line of one of `TWIN_CLIPS`, of whatever class. The
    population is the lines whose class is `klass`; the lines of the other held class are passed
    over and counted. The year stratum is, for each year, the 30 lines with the lowest
    `md5('passage-sample-2:' + str(vote_id))`, all when there are fewer. The rare stratum is every
    line of the rest that `_is_rare` (part one's rule), with no limit. The rows stand in the
    order of that md5, every stratum together, numbered from 1.

    Returns `{"rows", "blind", "counts"}`, the first two of one length and one order.

    `rows` is the keyed file: the sixteen `SAMPLE_COLUMNS` as `sample_passages` gives them
    (`stratum` the year or `rare`, the reader's values, the last five empty) and `unit`, the
    reader's unit as a blind reading names it: `own`, `none` (a vote that acts on no document),
    or the index of the earlier tally whose document the vote acts on.

    `blind` is what a reading is made from, and holds no value of `read_passages`, no stratum
    and nothing of the passages file but what the store and the tally parser gave it: the
    fifteen `BLIND_COLUMNS` (`stored_tally` the stored yeas, nays and abstentions; `index` the
    place of the vote's tally among the tallies `parse_minutes` finds in the meeting's minutes,
    from 0; `tally_offset` where that tally starts in `cache_dir/minutes-<clip>.txt`;
    `earlier_tallies` each earlier tally of the meeting as `<index>@<offset>`; the last seven
    empty, for the reading), and `minutes_url`, `before` (the minutes' 1,500 characters before
    the tally, or as many as there are), `tally` (the tally as the minutes print it) and
    `after` (the next 400 characters). The minutes of a meeting a row is drawn from are read;
    a text that is not there, or whose tally at the line's index is not the line's `tally`, is
    a ValueError.

    `counts` holds `lines`, `of_class`, `passed_over`, and for each year of the population
    `votes`, `meetings`, `of_the_year` and `rare` (rows of each stratum), `meetings_with_a_row`,
    `meetings_with_none` and `votes_of_those` (the votes of the meetings with no row).
    """
    if klass != RESERVE:
        raise ValueError(f"class {klass}: the second sample is drawn from the reserve class only")
    lines = list(passages)
    for line in lines:
        if line["class"] == TUNING:
            raise ValueError("a line of a tuning meeting: the second sample is drawn from the held file")
        if line["clip"] in TWIN_CLIPS:
            raise ValueError(f"a line of clip {line['clip']}, which shares its minutes with another meeting")
    population = [line for line in lines if line["class"] == klass]
    strata: dict[int, str] = {}
    years = sorted({line["meeting_date"][:4] for line in population})
    for year in years:
        of_year = sorted((line for line in population if line["meeting_date"][:4] == year), key=_held_key)
        strata.update({line["vote_id"]: year for line in of_year[:SAMPLE_PER_YEAR]})
    strata.update({line["vote_id"]: RARE for line in population if line["vote_id"] not in strata and _is_rare(line)})
    drawn = sorted((line for line in population if line["vote_id"] in strata), key=_held_key)

    cache_dir = Path(cache_dir)
    read: dict[str, tuple[str, list]] = {}
    rows, blind = [], []
    for n, line in enumerate(drawn, start=1):
        clip, index = line["clip"], line["index"]
        if clip not in read:
            path = cache_dir / f"minutes-{clip}.txt"
            if not path.is_file():
                raise ValueError(f"no minutes text of clip {clip} in {cache_dir}")
            text = path.read_text(encoding="utf-8")
            read[clip] = (text, parse_minutes(text).votes)
        text, votes = read[clip]
        if index >= len(votes) or text[votes[index].tally_start:votes[index].block_end].strip() != line["tally"]:
            raise ValueError(f"the minutes text of clip {clip} is not the one its lines were read from")
        vote = votes[index]
        unit = line["unit"]
        rows.append({
            "n": n, "stratum": strata[line["vote_id"]], "vote_id": line["vote_id"], "clip": clip,
            "meeting_date": line["meeting_date"], "role": line["role"],
            "declared_result": line["declared_result"], "stored_result": line["result"],
            "number": line["number"], "unit_vote_id": line["unit_vote_id"], "opens_document": line["opens_document"],
            "proposed": "", "wrong_fields": "", "quote": "", "operator": "", "operator_note": "",
            "unit": OWN if unit == index else "none" if unit < 0 else unit,
        })
        blind.append({
            "n": n, "vote_id": line["vote_id"], "clip": clip, "meeting_date": line["meeting_date"],
            "stored_tally": "-".join("" if line[k] is None else str(line[k]) for k in ("yeas", "nays", "abstentions")),
            "index": index, "tally_offset": vote.tally_start,
            "earlier_tallies": " ".join(f"{place}@{votes[place].tally_start}" for place in range(index)),
            "role": "", "result": "", "number": "", "opens": "", "unit": "", "quote": "", "note": "",
            "minutes_url": line["minutes_url"],
            "before": text[max(0, vote.tally_start - SHEET_BEFORE):vote.tally_start],
            "tally": text[vote.tally_start:vote.block_end],
            "after": text[vote.block_end:vote.block_end + AFTER_TALLY],
        })

    counts: dict = {"lines": len(lines), "of_class": len(population), "passed_over": len(lines) - len(population),
                    "years": {}}
    for year in years:
        of_year = [line for line in population if line["meeting_date"][:4] == year]
        meetings = {line["clip"] for line in of_year}
        with_a_row = {line["clip"] for line in of_year if line["vote_id"] in strata}
        counts["years"][year] = {
            "votes": len(of_year), "meetings": len(meetings),
            "of_the_year": sum(1 for line in of_year if strata.get(line["vote_id"]) == year),
            "rare": sum(1 for line in of_year if strata.get(line["vote_id"]) == RARE),
            "meetings_with_a_row": len(with_a_row), "meetings_with_none": len(meetings - with_a_row),
            "votes_of_those": sum(1 for line in of_year if line["clip"] not in with_a_row),
        }
    return {"rows": rows, "blind": blind, "counts": counts}


def _said(value: str) -> str:
    """A cell as it is compared: without the space around it or its capitals, and empty when it
    says `none` or is a dash."""
    said = value.strip().lower()
    return "" if said in ("none", "-") else said


def compare_sample(blind: Sequence[dict], keyed: Sequence[dict]) -> list[dict]:
    """A blind reading set against the keyed file. Both are rows of cells as their TSV holds them.

    The two must hold the same rows, by `n` and `vote_id`, in one order, and every blind row
    must have a `role`: else a ValueError, and for the second it names the rows. Returns the
    keyed rows, each a new dict, with `proposed` `right` where the five judged fields of the
    blind reading (`JUDGED`) are the reader's and `differs` where not, and `wrong_fields` the
    keyed names of the fields that differ, in the order of `JUDGED`, with commas between.

    Cells are compared as `_said` gives them, so an empty cell, `none` and a dash are one, and
    a blind `unit` that is the row's own `index` is `own`.
    """
    if [(row["n"], row["vote_id"]) for row in blind] != [(row["n"], row["vote_id"]) for row in keyed]:
        raise ValueError("the two files do not hold the same rows")
    unread = [row["n"] for row in blind if not row["role"].strip()]
    if unread:
        raise ValueError(f"no role on rows {', '.join(unread)} of the blind file: every row is read before the comparison")
    out = []
    for own, read in zip(blind, keyed):
        wrong = []
        for name, column in JUDGED:
            said = _said(own[column])
            if name == "unit" and said == _said(own["index"]):
                said = OWN
            if said != _said(read[name]):
                wrong.append(name)
        out.append({**read, "proposed": DIFFERS if wrong else RIGHT, "wrong_fields": ",".join(wrong)})
    return out


# --- The rematch: each vote's own passage set against its meeting's items --------------------

CLASSES = (TUNING, "held_out", RESERVE)
PROPOSED_FIELDS = ("vote_id", "clip", "meeting_date", "class", "index", "unit", "unit_vote_id", "role", "number",
                   "proposal", "item_ids", "other_rows", "method", "evidence", "reason", "stored_item_ids")


def _new_rematch_counts() -> dict:
    return {
        "votes": 0, LINK: 0, NO_ITEM: 0, UNLINKED: 0,
        "votes_by_method": {method: 0 for method in METHODS},
        "links_by_method": {method: 0 for method in METHODS},
        "reasons": {reason: 0 for reason in REASONS},
        "against_stored": {method: {"agree": 0, "differ": 0, "new": 0} for method in METHODS},
        "stored_links": 0, "stored_without": 0,
    }


def _minutes_of(cache_dir: Path, clip: str) -> str:
    try:
        return (cache_dir / f"minutes-{clip}.txt").read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"no minutes text of clip {clip} in {cache_dir}") from None


def _of_class(lines: list[dict], klass: str) -> list[dict]:
    """The lines of one class of a passages or proposals file; a class that is none, or a twin clip, is refused."""
    if klass not in CLASSES:
        raise ValueError(f"class {klass}: a class is one of {', '.join(CLASSES)}")
    of_class = [line for line in lines if line["class"] == klass]
    twins = [line["clip"] for line in of_class if line["clip"] in TWIN_CLIPS]
    if twins:
        raise ValueError(f"a line of clip {twins[0]}, which shares its minutes with another meeting")
    return of_class


def _merge_rows(items: Iterable[dict]) -> dict[int, frozenset]:
    """Of each item row, the rows of its merge group: those of its meeting that print its number."""
    groups: dict[tuple, set] = {}
    for item in items:
        number = item["printed_number"]
        groups.setdefault((item["clip"], ("row", item["item_id"]) if number is None else number), set()).add(
            item["item_id"])
    return {row: frozenset(group) for group in groups.values() for row in group}


def rematch(passages: Iterable[dict], items: Iterable[dict], klass: str, cache_dir: Path) -> dict:
    """A proposal for each paired vote of the meetings of one class. Opens no database, writes nothing.

    `passages` are the lines of a passages file and `items` those of an item file; the lines of
    `klass` (`tuning`, `held_out` or `reserve`) are taken and the others passed over. A class
    that is none of the three, a file with no line of the class, a line of one of `TWIN_CLIPS`,
    a meeting whose minutes are not in `cache_dir`, and minutes whose tally at a line's `index`
    is not the line's `tally` are each a ValueError.

    Each meeting's minutes are read again with `read_passages` and set against the meeting's
    item lines with `propose_links`; a stored vote is the printed vote at its line's `index`.

    Returns `{"lines", "years", "all"}`. `lines` holds one dict for each line of the class, in
    the file's order, with the `PROPOSED_FIELDS`: the vote and its meeting; `index` and, as read
    now, `unit`, `role` and `number`; `unit_vote_id`, the stored vote paired with the unit's
    opening vote, or None; `proposal` (`link`, `no_item` or `unlinked`), `item_ids`,
    `other_rows`, `method`, `evidence` and `reason` as the `Proposal` has them; and
    `stored_item_ids`, the items the vote's active links name.

    `years` holds the counts of each year and `all` their sums: `votes`; the votes of each
    proposal; `votes_by_method` and `links_by_method` (a consent vote is one vote and as many
    links as it takes items); `reasons`, the votes with no link by reason; and against the
    stored active links, for each method, how many proposed links `agree` (the vote has an
    active link to a row of the proposed item's merge group), `differ` (it has active links and
    none to that item) and are `new` (it has none), with `stored_links` and `stored_without`,
    the stored active links to a row no proposal for the vote names.
    """
    cache_dir = Path(cache_dir)
    lines = _of_class(list(passages), klass)
    if not lines:
        raise ValueError(f"no line of class {klass} in the passages file")
    by_clip: dict[str, list[dict]] = {}
    for line in lines:
        by_clip.setdefault(line["clip"], []).append(line)
    items_by_clip: dict[str, list[dict]] = {}
    for item in items:
        if item["clip"] in by_clip:
            items_by_clip.setdefault(item["clip"], []).append(item)
    rows_of = _merge_rows(item for of_clip in items_by_clip.values() for item in of_clip)

    proposed: dict[int, dict] = {}
    years: dict[str, dict] = {}
    for clip, of_clip in by_clip.items():
        text = _minutes_of(cache_dir, clip)
        votes = parse_minutes(text).votes
        read = read_passages(text)
        for line in of_clip:
            printed = votes[line["index"]] if line["index"] < len(votes) else None
            if printed is None or text[printed.tally_start:printed.block_end].strip() != line["tally"]:
                raise ValueError(f"the minutes text of clip {clip} is not the one its lines were read from")
        proposals = propose_links(read, text, items_by_clip.get(clip, []))
        stored_at = {line["index"]: line["vote_id"] for line in of_clip}
        for line in of_clip:
            passage, proposal = read[line["index"]], proposals[line["index"]]
            stored = set(line["item_ids"])
            proposed[line["vote_id"]] = {
                "vote_id": line["vote_id"], "clip": clip, "meeting_date": line["meeting_date"], "class": klass,
                "index": line["index"], "unit": passage.unit, "unit_vote_id": stored_at.get(passage.unit),
                "role": passage.role, "number": passage.number, "proposal": proposal.kind,
                "item_ids": list(proposal.item_ids), "other_rows": list(proposal.other_rows),
                "method": proposal.method, "evidence": proposal.evidence, "reason": proposal.reason,
                "stored_item_ids": list(line["item_ids"]),
            }
            counts = years.setdefault(line["meeting_date"][:4], _new_rematch_counts())
            counts["votes"] += 1
            counts[proposal.kind] += 1
            named: set[int] = set()
            if proposal.kind == LINK:
                counts["votes_by_method"][proposal.method] += 1
                counts["links_by_method"][proposal.method] += len(proposal.item_ids)
                against = counts["against_stored"][proposal.method]
                for item_id in proposal.item_ids:
                    named |= rows_of[item_id]
                    against["new" if not stored else "agree" if stored & rows_of[item_id] else "differ"] += 1
            else:
                counts["reasons"][proposal.reason] += 1
            counts["stored_links"] += len(stored)
            counts["stored_without"] += len(stored - named)

    total = _new_rematch_counts()
    for counts in years.values():
        for key, value in counts.items():
            if isinstance(value, int):
                total[key] += value
            elif key == "against_stored":
                for method, against in value.items():
                    for how, count in against.items():
                        total[key][method][how] += count
            else:
                for name, count in value.items():
                    total[key][name] += count
    return {"lines": [proposed[line["vote_id"]] for line in lines], "years": dict(sorted(years.items())),
            "all": total}


# --- The sample of proposals, read blind ------------------------------------------------------

LINKS_PER_METHOD = 30
UNLINKED_PER_YEAR = 20
ITEM_SHOWN = 300             # of an item's text, the characters the sheet shows
CONSENT_BEFORE = 600         # of the consent agenda's vote, the minutes' words shown before its tally
LINK_COLUMNS = ("n", "stratum", "vote_id", "clip", "meeting_date", "proposal", "method", "reason", "item_id",
                "printed_number", "evidence", "proposed", "quote", "operator", "operator_note")
BLIND_LINK_COLUMNS = ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")
SHOULD_LINK = "should link"
YES = "yes"


def _link_key(key: str, vote_id: int, item_id: int | str) -> str:
    return hashlib.md5(f"{key}:{vote_id}:{item_id}".encode()).hexdigest()


def _item_text(item: dict) -> str:
    description = item.get("description") or ""
    return description if description.strip() else (item.get("title") or "")


def sample_links(proposed: Iterable[dict], items: Iterable[dict], klass: str, cache_dir: Path, key: str,
                 per_method: int = LINKS_PER_METHOD, unlinked_per_year: int = UNLINKED_PER_YEAR,
                 leave_out: Sequence[str] = ()) -> dict:
    """The sample of proposals a reading rules on, drawn from the lines `rematch` wrote. Opens no database.

    Every line of `proposed` must be of `klass`: a line of another class is a ValueError, as is
    a class that is none of the three and a line of one of `TWIN_CLIPS`. The lines of the
    clips of `leave_out` are passed over and counted.

    A proposed link is one vote and one item, so a consent vote gives as many as it takes
    items. For each method, the `per_method` links with the lowest
    `md5('<key>:<vote id>:<item id>')` are drawn, all when there are fewer; for each year, the
    `unlinked_per_year` votes proposed `no_item` or `unlinked` with the lowest
    `md5('<key>:<vote id>:')`. The rows stand in the order of that md5, links and votes with
    none together, numbered from 1.

    Returns `{"rows", "blind", "agendas", "counts"}`, the first two of one length and order.

    `rows` is the keyed file: the fifteen `LINK_COLUMNS` (`stratum` the method, or the year for
    a vote with no link; `item_id` and `printed_number` of the proposed item, empty for a vote
    with none; the last four empty).

    `blind` is what a reading is made from and holds no proposal, method, reason or stratum:
    the nine `BLIND_LINK_COLUMNS` (`asks` is empty where the question is which item of the
    meeting, if any, the vote acted on; for a link of the consent agenda's vote it is the
    printed number of the item asked about, and the question is whether that vote adopted that
    item; `item`, `quote` and `note` are empty, for the reading) and `words`, the minutes' own
    words: the vote's unit text in full (`docket.analysis.vote_item_match.unit_text`) and,
    where that does not hold it, the vote's own stretch; for the consent agenda's vote, the
    600 characters before its tally, the tally and the declaration. A consent row has
    `asked`, the text of the item asked about.

    `agendas` holds, for each clip with a row, the meeting's items that are not headings, one
    for each printed number in agenda order: `printed_number`, `marker` and `text` (the rows'
    texts joined). `counts` holds `lines`, `left_out`, `links` and `drawn` by method, and
    `unlinked` and `unlinked_drawn` by year.
    """
    cache_dir = Path(cache_dir)
    lines = list(proposed)
    others = sorted({line["class"] for line in lines} - {klass})
    if len(_of_class(lines, klass)) != len(lines):
        raise ValueError(f"a line of a {others[0]} meeting in a sample of class {klass}")
    population = [line for line in lines if line["clip"] not in leave_out]

    links: dict[str, list[tuple[str, dict, int]]] = {}
    unlinked: dict[str, list[tuple[str, dict, None]]] = {}
    for line in population:
        if line["proposal"] == LINK:
            for item_id in line["item_ids"]:
                links.setdefault(line["method"], []).append((_link_key(key, line["vote_id"], item_id), line, item_id))
        else:
            unlinked.setdefault(line["meeting_date"][:4], []).append((_link_key(key, line["vote_id"], ""), line, None))
    drawn = [draw for of_method in links.values() for draw in sorted(of_method, key=lambda d: d[0])[:per_method]]
    drawn += [draw for of_year in unlinked.values() for draw in sorted(of_year, key=lambda d: d[0])[:unlinked_per_year]]
    drawn.sort(key=lambda d: d[0])

    clips = {line["clip"] for _key, line, _item in drawn}
    by_clip: dict[str, list[dict]] = {}
    for item in items:
        if item["clip"] in clips and not is_heading(item):
            by_clip.setdefault(item["clip"], []).append(item)
    agendas: dict[str, list[dict]] = {}
    number_of: dict[int, str] = {}
    text_of: dict[int, str] = {}
    for clip, of_clip in by_clip.items():
        groups: dict[object, list[dict]] = {}
        for item in sorted(of_clip, key=lambda item: item["position"]):
            number = item["printed_number"]
            groups.setdefault(("row", item["item_id"]) if number is None else number, []).append(item)
        agendas[clip] = []
        for group in groups.values():
            entry = {"printed_number": group[0]["printed_number"], "marker": group[0]["marker"],
                     "text": "\n".join(_item_text(item) for item in group)}
            agendas[clip].append(entry)
            for item in group:
                number_of[item["item_id"]] = entry["printed_number"]
                text_of[item["item_id"]] = entry["text"]

    read: dict[str, tuple[str, list, list]] = {}
    rows, blind = [], []
    for n, (_key, line, item_id) in enumerate(drawn, start=1):
        clip = line["clip"]
        if clip not in read:
            text = _minutes_of(cache_dir, clip)
            read[clip] = (text, parse_minutes(text).votes, read_passages(text))
        text, votes, passages = read[clip]
        passage, vote = passages[line["index"]], votes[line["index"]]
        consent = line["method"] == CONSENT_SECTION
        own = text[passage.span_start:passage.declared_end]
        if consent:
            words = text[max(passage.span_start, vote.tally_start - CONSENT_BEFORE):passage.declared_end]
        elif passage.unit >= 0:
            words = unit_text(passages, text, passage.unit)
            if passage.role == "unknown" and passage.unit != passage.index:
                words += "\n" + own
        else:
            words = own
        rows.append({
            "n": n, "stratum": line["method"] if item_id is not None else line["meeting_date"][:4],
            "vote_id": line["vote_id"], "clip": clip, "meeting_date": line["meeting_date"],
            "proposal": line["proposal"], "method": line["method"], "reason": line["reason"], "item_id": item_id,
            "printed_number": number_of[item_id] if item_id is not None else None, "evidence": line["evidence"],
            "proposed": "", "quote": "", "operator": "", "operator_note": "",
        })
        blind.append({
            "n": n, "vote_id": line["vote_id"], "clip": clip, "meeting_date": line["meeting_date"],
            "index": line["index"], "asks": number_of[item_id] if consent else "",
            "item": "", "quote": "", "note": "", "words": words,
            "asked": text_of[item_id] if consent else None,
        })

    counts = {
        "lines": len(lines), "left_out": len(lines) - len(population),
        "links": {method: len(links.get(method, ())) for method in METHODS},
        "drawn": {method: sum(1 for row in rows if row["item_id"] is not None and row["method"] == method)
                  for method in METHODS},
        "unlinked": {year: len(of_year) for year, of_year in sorted(unlinked.items())},
        "unlinked_drawn": {year: sum(1 for row in rows if row["item_id"] is None and row["meeting_date"][:4] == year)
                           for year in sorted(unlinked)},
    }
    return {"rows": rows, "blind": blind, "agendas": agendas, "counts": counts}


def compare_links(blind: Sequence[dict], keyed: Sequence[dict]) -> list[dict]:
    """A blind reading of the sample of proposals set against the keyed file. Rows of cells, as the TSVs hold them.

    The two must hold the same rows, by `n` and `vote_id`, in one order, and every blind row
    must have an `item` (the printed number of the item the vote acted on, or `none`; for a
    consent row `yes` or `no`): else a ValueError, and for the second it names the rows.
    Returns the keyed rows, each a new dict, with `proposed` filled. For a proposed link:
    `right` when the reading's item is the proposed item's printed number (the rows of a merge
    group print one number), or, for a link of the consent agenda's vote, when the reading says
    `yes`; else `differs`. For a vote proposed no link: `right` when the reading found no item
    (`none`), else `should link`. Cells are compared as `_said` gives them.
    """
    same = len(blind) == len(keyed) and all(
        (own["n"], own["vote_id"]) == (row["n"], row["vote_id"]) for own, row in zip(blind, keyed))
    if not same:
        raise ValueError("the two files do not hold the same rows")
    no_item = [row["n"] for row in blind if not row["item"].strip()]
    if no_item:
        raise ValueError(f"no item on rows {', '.join(no_item)} of the blind file: every row is read before the comparison")
    out = []
    for own, row in zip(blind, keyed):
        said = _said(own["item"])
        if row["proposal"] != LINK:
            verdict = RIGHT if not said else SHOULD_LINK
        elif row["method"] == CONSENT_SECTION:
            verdict = RIGHT if said == YES else DIFFERS
        else:
            verdict = RIGHT if said == _said(row["printed_number"]) else DIFFERS
        out.append({**row, "proposed": verdict})
    return out
