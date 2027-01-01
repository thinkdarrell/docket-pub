"""Read the stored Birmingham minutes votes again from the city's minutes.

The minutes reader gives one vote for each printed tally
(`docket.analysis.minutes_parser`). The first-writer minutes votes stored
before that rule (`source = 'minutes_text'`, `minutes_reader IS NULL`) hold
what the reading before it gave (`votes_as_first_read`): a block that ran
past its own tally and stored two or more votes as one, or the line after an
empty `Nays:` line stored as the nays.

`detect` names the stored votes whose counts are not the tally their own
stored text prints. It reads the database in one statement, asks the city
for nothing, and writes nothing. `compare_texts` reads both readings of each
minutes text saved in a cache directory (`minutes-<clip>.txt`, the layout of
`docket.services.vote_number_recovery`) and counts how the votes differ; it
needs no database.

`fetch` keeps in that cache the minutes of the meetings named, or of those
`detect` names, asking the city through the recovery's
`fetch_meeting_texts`: one request at a time, never less than two seconds
apart, and never for a meeting the cache already answers for.

`plan_reread` reads the cache and the database and writes nothing. For each
meeting it reads the minutes both ways and pairs every stored vote with a
vote the minutes print, by its words:

1. A stored row whose text is a vote's of the tally rule is that vote. It is
   `unchanged` when its three stored counts are the numbers read, and
   `count corrected` when they are not. Member rows are not compared.
2. A stored row whose text is a vote's of the first reading is the rule's
   vote at the same `Ayes:` label: `tally corrected` when the first
   reading's block held more than one `Ayes:` label, else `count corrected`
   when a count differs, else `text corrected`. With no vote of the rule at
   that label it is `left alone, no Nays line of its own`; with that vote
   already another stored row's, `left alone, already stored as vote <id>`.
3. A stored row found neither way is `left alone, not found in the
   minutes`, and its meeting is not written.

Texts are compared with runs of white space collapsed, and rows and votes
that share a text are paired in order only when there are as many of one as
of the other. A vote of the rule no stored row claims is `new` when its
`Ayes:` label lies inside the stored block of a `tally corrected` row, and
otherwise `not stored, outside any stored block`: listed, never written.

A `tally corrected` or `new` vote's number is the one distinct heading
number of its own passage in the minutes, NULL when the passage holds none
or several, and NULL for a vote a written ruling holds back; no other
vote's number is looked at. A `tally corrected`, `count corrected` or `new`
vote carries the member rows to write: what ingest would store for it
(`raw_votes_from_parse`), for the names the roster resolves on the
meeting's day. A name it does not resolve gets no row and is named.

Of the links of a `tally corrected` vote, a manual link and an inactive
link are left as they are; of the active ones, those the matcher would make
again from the corrected vote are kept (for a consent vote its consent
links, for any other the link to the item the first answering tier names)
and the rest are to be set inactive. No other vote's links are looked at.
For a `tally corrected` vote left with no active link and for a `new` vote
the plan says what the worker's next daily matching would do with it.

`apply_reread` first saves, as JSON, every row it is about to change, and
refuses a save file that exists. It then writes one meeting per
transaction in at most five statements: the corrected rows, each only
while it still holds the text the plan read; the member rows of the
recounted ones deleted; the new votes; the member rows written; the links
hidden. Every statement after the first is limited to the rows the first
changed, and a statement with nothing to write is not issued. No link is
written or deleted and no vote is deleted.

A meeting may hold another meeting's minutes: the city's link for it serves
another day's file, and its stored votes are then word for word that other
meeting's. `plan_reread` reads neither of two meetings of different days
that share a stored vote's text (`shares its minutes with clip ...`), since
it cannot tell which of them the minutes belong to, until the operator names
the one that holds the wrong minutes (`not_its_minutes`): that one is `named
as not its minutes` and never read, and the other is read as any meeting.
Two clips of one day that share votes hold that day's minutes, both, and
are both read. `fetch` asks nothing for a named clip.

`plan_removal` lists the first-writer minutes votes of such a meeting, each
with the vote of another meeting it is word for word, and `apply_removal`
saves them, with their member rows and links, and deletes them in one
statement. It is refused unless every vote is word for word a vote of one
other meeting, and when any of their links was made by a person. Nothing
else of the meeting is touched: its `votes_scanned` flag stays set, so
ingest does not read the wrong file again.

`plan_passages` and `apply_passages` are the backfill of each stored
minutes vote's own passage (plan `birmingham-vote-passages`, M3). The plan
reads, in one transaction declared read-only, the city's archived meetings
of the years or clips asked and their first-writer minutes votes, then the
cache; it pairs each stored vote with a vote its minutes print as the pilot
paired them (`_find_vote` of the recovery, then the reading before the
tally rule, `_pair_stored`), and gives each paired vote the nine columns
`passage_columns` of `docket.analysis.vote_passage` reads for the vote at
its place, `unit_vote_id` resolved to the stored vote paired with the one
that opened its document. A meeting that shares its minutes with another
day's is listed and not read. The apply refuses a count of votes to write
other than the one the operator typed and a save file that exists, saves
the nine columns of every row it will write first, and writes one meeting
per transaction in one UPDATE guarded by the md5 of each row's `raw_text`
and `minutes_reader IS NULL`, rolling a meeting back whole when the
statement changes another count of rows than planned. A row already
holding the nine values is not written, so a second run has nothing to do.

Plan `birmingham-votes-end-at-their-own-tally`, M2 to M5; plan `birmingham-vote-passages`, M3.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import statistics
from collections.abc import Callable
from pathlib import Path

import psycopg2.extras

from docket.adapters.granicus import raw_votes_from_parse
from docket.analysis.minutes_parser import (
    _AYES_LABEL_RE,
    _NAYS_LABEL_RE,
    PRE_VOTE_WINDOW,
    parse_minutes,
    votes_as_first_read,
)
from docket.analysis.vote_matcher import is_archived_meeting
from docket.analysis.vote_passage import ROLES, passage_columns, read_passages
from docket.analysis.vote_resolution_extractor import heading_numbers, own_passage
from docket.db import db
from docket.services.member_votes import load_roster_index
from docket.services.vote_number_recovery import (
    CONSENT_BLOCK,
    MIN_DELAY,
    MOTION_LENGTH,
    NO_MINUTES_LINK,
    NOT_FETCHED,
    NOT_READ,
    SKIP_NO_LINK,
    WITHHELD,
    _city,
    _find_vote,
    _next_match,
    _norm,
    _skip_path,
    _text_path,
    fetch_meeting_texts,
)

# A vote's stored context ends where its block begins, at most
# PRE_VOTE_WINDOW characters into its stored text; the few characters more
# allow for the white space the stored text and the context were stripped of.
CONTEXT_END_LIMIT = PRE_VOTE_WINDOW + 5

_TEXT_FILE_RE = re.compile(r"^minutes-(.+)\.txt$")
_SPACES_TO_LINE_END_RE = re.compile(r"[ \t]*(?:\n|\Z)")


# --- detect -------------------------------------------------------------------


def _context_end(raw_text: str, context: str) -> int | None:
    """Where the vote's own context ends in its stored text, or None when the text does not hold it.

    The last occurrence that ends within the first `CONTEXT_END_LIMIT`
    characters, and the first occurrence when none ends there. The context
    of a vote may stand again later in its text, before a tally its block
    swallowed, and earlier in it, before the vote before; the vote's own is
    the one at the end of the window.
    """
    first = raw_text.find(context)
    if first < 0:
        return None
    end = first + len(context)
    at = first
    while True:
        at = raw_text.find(context, at + 1)
        if at < 0 or at + len(context) > CONTEXT_END_LIMIT:
            break
        end = at + len(context)
    return end


def _own_tally(raw_text: str | None, context: str | None) -> tuple[bool, tuple[int, int, int] | None]:
    """Whether a stored vote's own tally can be told, and the counts the tally rule reads there.

    The own tally is the first `Ayes:` label at or after the end of the
    vote's context. `(False, None)` when there is no text, no context, or
    the text does not hold the context. `(True, None)` when the rule reads
    no vote at that label, or no label follows the context.
    """
    if not raw_text or not context:
        return False, None
    end = _context_end(raw_text, context)
    if end is None:
        return False, None
    label = _AYES_LABEL_RE.search(raw_text, end)
    if label is None:
        return True, None
    for vote in parse_minutes(raw_text).votes:
        if vote.tally_start == label.start():
            return True, (len(vote.ayes), len(vote.nays), len(vote.abstentions))
    return True, None


def detect(slug: str) -> dict:
    """The first-writer minutes votes of a city whose counts are not their own stored text's tally.

    Returns `{"slug", "counts", "votes"}`. `votes` holds one `{"id",
    "meeting_id", "meeting_date", "clip", "stored", "read"}` per suspect
    vote, in the order of the meetings' dates: `stored` is the stored
    `(yeas, nays, abstentions)` and `read` the numbers of ayes, nays and
    abstentions the tally rule reads at the vote's own tally in its stored
    text, or None when the rule reads no vote there (its own `Ayes:` line
    has no `Nays:` line of its own). A member the clerk printed twice is
    read twice and stored twice, and is not suspect. A vote with no text or
    no context, or whose text does not hold its context, is counted
    `cannot_tell` and is not listed. Raises `ValueError` for an unknown
    city. One SELECT of the votes; nothing is written.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        cur.execute(
            """SELECT v.id, v.yeas, v.nays, v.abstentions, v.raw_text, v.match_context,
                      v.meeting_id, m.meeting_date, m.external_id AS clip
                 FROM votes v
                 JOIN meetings m ON m.id = v.meeting_id
                WHERE m.municipality_id = %s
                  AND v.source = 'minutes_text'
                  AND v.minutes_reader IS NULL
                ORDER BY m.meeting_date, m.id, v.id""",
            (city["id"],),
        )
        rows = cur.fetchall()

    votes: list[dict] = []
    cannot_tell = 0
    for row in rows:
        told, read = _own_tally(row["raw_text"], row["match_context"])
        if not told:
            cannot_tell += 1
            continue
        stored = (row["yeas"], row["nays"], row["abstentions"])
        if read == stored:
            continue
        votes.append({
            "id": row["id"],
            "meeting_id": row["meeting_id"],
            "meeting_date": row["meeting_date"],
            "clip": row["clip"],
            "stored": stored,
            "read": read,
        })
    return {
        "slug": slug,
        "counts": {
            "votes_read": len(rows),
            "suspect": len(votes),
            "no_nays_of_its_own": sum(1 for vote in votes if vote["read"] is None),
            "cannot_tell": cannot_tell,
            "meetings": len({vote["meeting_id"] for vote in votes}),
        },
        "votes": votes,
    }


# --- the two readings on saved texts ------------------------------------------

_KINDS = ("same", "tally_differs", "text_only", "no_longer_read", "added", "empty_nays", "other_block")


def _names(vote) -> tuple:
    return vote.ayes, vote.nays, vote.abstentions


def _same(first, new) -> bool:
    # The result follows from the names, so it is not compared apart.
    return (_names(first) == _names(new) and first.resolution_number == new.resolution_number
            and first.context == new.context and first.raw_text == new.raw_text)


def _nays_line_is_empty(text: str, first) -> bool:
    """True when the first `Nays:` label after the vote's `Ayes:` label has only spaces and tabs after it on its line."""
    label = _NAYS_LABEL_RE.search(text, first.tally_end)
    return label is not None and _SPACES_TO_LINE_END_RE.match(text, label.end()) is not None


def _compare(text: str) -> dict:
    """How the votes of the first reading of one text stand against the tally rule's."""
    first_votes = votes_as_first_read(text)
    new_votes = parse_minutes(text).votes
    new_at = {vote.tally_start: vote for vote in new_votes}
    row = {"first": len(first_votes), "new": len(new_votes), **{kind: 0 for kind in _KINDS}}
    for first in first_votes:
        new = new_at.get(first.tally_start)
        if new is None:
            kind = "no_longer_read"
        elif _same(first, new):
            kind = "same"
        elif _names(first) != _names(new):
            kind = "tally_differs"
        else:
            kind = "text_only"
        row[kind] += 1
        one_tally = len(_AYES_LABEL_RE.findall(text, first.block_start, first.block_end)) == 1
        empty_nays = (one_tally and kind == "tally_differs" and first.ayes == new.ayes
                      and _nays_line_is_empty(text, first))
        if empty_nays:
            row["empty_nays"] += 1
        elif one_tally and first.read_by == "block" and kind != "same":
            row["other_block"] += 1
    paired = {first.tally_start for first in first_votes}
    row["added"] = sum(1 for vote in new_votes if vote.tally_start not in paired)
    return row


def _clip_order(clip: str) -> tuple:
    return (0, int(clip), "") if clip.isdigit() else (1, 0, clip)


def compare_texts(cache_dir: Path) -> dict:
    """Compare the reading before the tally rule with the rule on every `minutes-<clip>.txt` of a directory.

    Returns `{"texts", "counts"}`: one row per text in the order of the
    clips' numbers, and the totals. Each vote of the first reading is paired
    with the rule's vote at the same `Ayes:` label and is `same` (names,
    and so the result, number, context and text equal), `tally_differs` (the names
    differ), `text_only` (the names are equal and the text or the number is
    not) or `no_longer_read` (the rule reads no vote at that label); a vote
    of the rule paired with none is `added`. `empty_nays` counts the
    `tally_differs` votes of one tally whose `Nays:` label stands alone on
    its line and whose ayes are the rule's ayes: the line after it was read
    as the nays. `other_block` counts the other votes of one tally the block
    pattern read that are not `same`; the rule's promise is that it is 0.
    `added_and_no_tally_differs` counts the texts that hold an `added` vote
    and no `tally_differs` vote. Raises `ValueError` when the directory does
    not exist. No database is opened.
    """
    cache_dir = Path(cache_dir)
    if not cache_dir.is_dir():
        raise ValueError(f"no directory {str(cache_dir)!r}")
    clips = sorted(
        (match.group(1) for match in map(_TEXT_FILE_RE.match, (p.name for p in cache_dir.iterdir())) if match),
        key=_clip_order,
    )
    texts = []
    for clip in clips:
        # Bytes, so the text is read as it was saved, line ends included.
        text = (cache_dir / f"minutes-{clip}.txt").read_bytes().decode("utf-8")
        texts.append({"clip": clip, **_compare(text)})
    counts = {"texts": len(texts)}
    for key in ("first", "new", *_KINDS):
        counts[key] = sum(text[key] for text in texts)
    counts["added_and_no_tally_differs"] = sum(
        1 for text in texts if text["added"] and not text["tally_differs"])
    return {"texts": texts, "counts": counts}


# --- the meetings read ----------------------------------------------------------

_MEETING_COLUMNS = ("id, external_id, title, meeting_date, meeting_type, "
                    "agenda_url, minutes_url, video_url, source_url")


def _twins(cur, city_id: int, meeting_ids: list[int]) -> dict[int, list[dict]]:
    """For each meeting given, the other meetings of the city that hold one of its votes word for word.

    A vote is a first-writer minutes vote, and two are word for word each
    other's when their stored texts are equal. One `{"meeting_id", "clip",
    "meeting_date", "shared"}` per other meeting, in the order of their
    dates: `shared` is how many of the meeting's own votes the other holds.
    One SELECT.
    """
    cur.execute(
        """SELECT v.meeting_id, w.meeting_id AS twin_id, m.external_id AS clip, m.meeting_date,
                  count(DISTINCT v.id) AS shared
             FROM votes v
             JOIN votes w ON w.raw_text = v.raw_text AND w.meeting_id <> v.meeting_id
             JOIN meetings m ON m.id = w.meeting_id
            WHERE v.meeting_id = ANY(%s)
              AND v.source = 'minutes_text'
              AND v.minutes_reader IS NULL
              AND w.source = 'minutes_text'
              AND w.minutes_reader IS NULL
              AND m.municipality_id = %s
            GROUP BY v.meeting_id, w.meeting_id, m.external_id, m.meeting_date
            ORDER BY v.meeting_id, m.meeting_date, w.meeting_id""",
        (meeting_ids, city_id),
    )
    twins: dict[int, list[dict]] = {}
    for row in cur.fetchall():
        twins.setdefault(row["meeting_id"], []).append({
            "meeting_id": row["twin_id"], "clip": row["clip"], "meeting_date": row["meeting_date"],
            "shared": row["shared"]})
    return twins


def _meetings_to_read(slug: str, clips: list[str] | None,
                      named: frozenset[str] | set[str] = frozenset()) -> tuple[dict, list[dict], dict]:
    """The city's row, the meetings to read, and for each the meetings that hold its votes word for word.

    The meetings are those `clips` names. With none named they are those
    `detect` names, each clip of `named` (the clips the operator names as
    not holding their own minutes), and each meeting that holds a vote of a
    `named` clip word for word. In the order of their dates. Raises
    `ValueError` for an unknown city and for a clip, of `clips` or of
    `named`, that the city holds no meeting for.
    """
    detected = None if clips else sorted({vote["meeting_id"] for vote in detect(slug)["votes"]})
    wanted = [str(clip) for clip in clips or ()]
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        asked = list(dict.fromkeys([*wanted, *sorted(named)]))
        meetings: list[dict] = []
        if asked:
            cur.execute(
                f"""SELECT {_MEETING_COLUMNS}
                      FROM meetings
                     WHERE municipality_id = %s AND external_id = ANY(%s)
                     ORDER BY meeting_date, id""",
                (city["id"], asked),
            )
            meetings = cur.fetchall()
            held = {meeting["external_id"] for meeting in meetings}
            missing = [clip for clip in asked if clip not in held]
            if missing:
                raise ValueError(f"no meeting of {slug!r} with clip {', '.join(missing)}")
        if clips:
            meetings = [meeting for meeting in meetings if meeting["external_id"] in wanted]
        else:
            ids = set(detected) | {meeting["id"] for meeting in meetings}
            if meetings:
                held_by = _twins(cur, city["id"], [meeting["id"] for meeting in meetings])
                ids |= {twin["meeting_id"] for twins in held_by.values() for twin in twins}
            cur.execute(
                f"""SELECT {_MEETING_COLUMNS}
                      FROM meetings
                     WHERE id = ANY(%s)
                     ORDER BY meeting_date, id""",
                (sorted(ids),),
            )
            meetings = cur.fetchall()
        twins = _twins(cur, city["id"], [meeting["id"] for meeting in meetings])
    return city, meetings, twins


def fetch(slug: str, cache_dir: Path, clips: list[str] | None = None, *,
          not_its_minutes: set[str] | None = None,
          delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]:
    """Keep in `cache_dir` the minutes text of the meetings named, or of the detected ones when none is named.

    One `{"clip", "meeting_date", "status", "reason"}` per meeting in date
    order, as `fetch_meeting_texts` of the recovery gives them: a meeting
    whose text is cached is not asked for, one recorded as skipped is asked
    for again only with `retry_skipped`, and the requests are never less
    than `MIN_DELAY` seconds apart. Nothing is asked for a clip of
    `not_its_minutes`, whose link serves another meeting's minutes; with no
    clip named, each meeting that holds a vote of such a clip word for word
    is taken beside the detected ones. The database is read and closed
    before the first request; nothing is written to it.
    """
    named = {str(clip) for clip in not_its_minutes or ()}
    city, meetings, _ = _meetings_to_read(slug, clips, named)
    meetings = [meeting for meeting in meetings if meeting["external_id"] not in named]
    return fetch_meeting_texts(slug, city, meetings, Path(cache_dir), delay=delay, retry_skipped=retry_skipped)


# --- the plan of the re-read ----------------------------------------------------

UNCHANGED = "unchanged"
TALLY_CORRECTED = "tally corrected"
COUNT_CORRECTED = "count corrected"
TEXT_CORRECTED = "text corrected"
LEFT_ALONE = "left alone"
NEW = "new"
NOT_STORED = "not stored, outside any stored block"

NO_NAYS_OF_ITS_OWN = "no Nays line of its own"
ALREADY_STORED = "already stored as vote"
NOT_FOUND = "not found in the minutes"

MINUTES_READ = "minutes read"
NOT_WRITTEN = "not written, a stored vote was not found"
NOT_ITS_MINUTES = "named as not its minutes"
SHARES_ITS_MINUTES = "shares its minutes with"

NO_HEADING = "no heading in its passage"

# What the plan says of each link of a tally-corrected vote.
KEPT = "kept"
TO_DEACTIVATE = "to deactivate"
MANUAL = "manual"
INACTIVE = "inactive"

# What the next daily matching would do with a vote left with no active link,
# when it is not an item: nothing, or the consent matcher's work.
NO_MATCH = "none"

_CONSENT_LINKS = ("consent_named", "consent_implicit")

_POSITION_RE = re.compile(r"-vote-(\d+)$")

_COUNT_OF_KIND = {
    UNCHANGED: "unchanged",
    TALLY_CORRECTED: "tally_corrected",
    COUNT_CORRECTED: "count_corrected",
    TEXT_CORRECTED: "text_corrected",
    LEFT_ALONE: "left_alone",
    NEW: "new",
    NOT_STORED: "not_stored",
}
_COUNT_OF_STATE = {
    MINUTES_READ: "minutes_read",
    NOT_WRITTEN: "minutes_read",
    NOT_FETCHED: "not_fetched",
    NOT_READ: "not_read",
    NO_MINUTES_LINK: "no_minutes_link",
    NOT_ITS_MINUTES: "named_as_not_its_minutes",
}
_COUNT_OF_NUMBER = {
    "kept": "number_kept",
    "changed": "number_changed",
    "set to NULL": "number_set_to_null",
    "set from NULL": "number_set_from_null",
    "withheld": "number_withheld",
}
_COUNT_OF_VERDICT = {
    KEPT: "links_kept",
    TO_DEACTIVATE: "links_to_deactivate",
    MANUAL: "links_manual",
    INACTIVE: "links_inactive",
}
_WRITTEN_KINDS = (TALLY_CORRECTED, COUNT_CORRECTED, TEXT_CORRECTED, NEW)
_RECOUNTED_KINDS = (TALLY_CORRECTED, COUNT_CORRECTED)


def _stored_order(row: dict) -> tuple:
    position = _POSITION_RE.search(row["external_id"] or "")
    return (0, int(position.group(1)), row["id"]) if position else (1, 0, row["id"])


def _pair_by_text(rows: list[dict], votes: list) -> tuple[list[tuple[dict, int]], list[dict]]:
    """Pair stored rows with parsed votes that share a text; the rows left over, in their order.

    Rows and votes of one text are paired in order, and only when there are
    as many of one as of the other. A pair is the row and the vote's place
    in `votes`.
    """
    places: dict[str, list[int]] = {}
    for place, vote in enumerate(votes):
        places.setdefault(_norm(vote.raw_text), []).append(place)
    sharing: dict[str, list[dict]] = {}
    for row in rows:
        sharing.setdefault(_norm(row["raw_text"]), []).append(row)
    place_of: dict[int, int] = {}
    for text, same in sharing.items():
        if len(places.get(text, ())) == len(same):
            for row, place in zip(same, places[text]):
                place_of[row["id"]] = place
    pairs = [(row, place_of[row["id"]]) for row in rows if row["id"] in place_of]
    return pairs, [row for row in rows if row["id"] not in place_of]


def _labels_in(text: str, start: int, end: int) -> int:
    return len(_AYES_LABEL_RE.findall(text, start, end))


def _counts_of(vote) -> tuple[int, int, int]:
    return len(vote.ayes), len(vote.nays), len(vote.abstentions)


def _counts_differ(row: dict, vote) -> bool:
    """True when a stored row's three counts are not the numbers of ayes, nays and abstentions read."""
    return _counts_of(vote) != (row["yeas"], row["nays"], row["abstentions"])


def _entry(meeting: dict, kind: str, *, row: dict | None = None, vote=None, reason: str | None = None,
           after_id: int | None = None, spanned: int | None = None) -> dict:
    """One vote of a meeting's plan, with nothing yet to write."""
    return {
        "id": row["id"] if row else None,
        "after_id": after_id,
        "meeting_id": meeting["id"],
        "clip": meeting["external_id"],
        "meeting_date": meeting["meeting_date"],
        "kind": kind,
        "reason": reason,
        "stored": (row["yeas"], row["nays"], row["abstentions"], row["result"]) if row else None,
        "read": (*_counts_of(vote), vote.result) if vote is not None else None,
        "ayes": list(vote.ayes) if vote is not None else None,
        "nays": list(vote.nays) if vote is not None else None,
        "abstentions": list(vote.abstentions) if vote is not None else None,
        "stored_text": row["raw_text"] if row else None,
        "raw_text": None,
        "match_context": None,
        "confidence": None,
        "number_old": row["resolution_number"] if row else None,
        "number_new": None,
        "number_change": None,
        "number_note": None,
        "headings": None,
        "members": None,
        "unresolved": [],
        "absent_unresolved": [],
        "links": None,
        "next_match": None,
        "tally_text": None,
        "motion": None,
        "spanned": spanned,
    }


def _plan_number(entry: dict, text: str, vote, withheld: dict[int, str]) -> None:
    """The number of a tally-corrected or new vote: the one distinct heading number of its own passage."""
    headings = heading_numbers(own_passage(text[:vote.tally_end]))
    entry["headings"] = headings
    if entry["id"] in withheld:
        entry["number_note"] = WITHHELD
    elif len(headings) == 1:
        entry["number_new"] = headings[0]
    else:
        entry["number_note"] = f"{len(headings)} headings in its passage" if headings else NO_HEADING
    if entry["kind"] != TALLY_CORRECTED:
        return
    old, new = entry["number_old"], entry["number_new"]
    if entry["id"] in withheld:
        entry["number_change"] = "withheld"
    elif new == old:
        entry["number_change"] = "kept"
    elif new is None:
        entry["number_change"] = "set to NULL"
    elif old is None:
        entry["number_change"] = "set from NULL"
    else:
        entry["number_change"] = "changed"


def _plan_members(entry: dict, raw, roster, on) -> None:
    """The member rows to write: what ingest would store, for the names the roster resolves on the day."""
    entry["members"] = []
    for member in raw.member_votes:
        member_id = roster.resolve(member["member"], on)
        if member_id is None:
            unresolved = entry["absent_unresolved"] if member["vote"] == "absent" else entry["unresolved"]
            if member["member"] not in unresolved:
                unresolved.append(member["member"])
            continue
        entry["members"].append(
            {"member_name": member["member"], "position": member["vote"], "council_member_id": member_id})


def _plan_meeting(meeting: dict, rows: list[dict], text: str, roster, withheld: dict[int, str]) -> tuple[list, bool]:
    """Every vote of one meeting, stored or printed, in the order of the minutes, and whether it may be written."""
    result = parse_minutes(text)
    new_votes = result.votes
    first_votes = votes_as_first_read(text)
    raws = raw_votes_from_parse(result, meeting["external_id"])
    place_at = {vote.tally_start: place for place, vote in enumerate(new_votes)}
    rows = sorted(rows, key=_stored_order)

    claimed: dict[int, int] = {}          # a vote's place among the rule's votes -> the stored row that is it
    blocks: list[tuple[int, int, int, int]] = []   # the stored blocks of tally-corrected rows
    placed: list[tuple[tuple, dict]] = []

    def describe(entry: dict, vote) -> None:
        entry["tally_text"] = text[vote.tally_start:vote.block_end]
        entry["motion"] = own_passage(text[:vote.tally_end])[-MOTION_LENGTH:]

    def to_write(entry: dict, place: int) -> None:
        entry["raw_text"] = raws[place].raw_text
        entry["match_context"] = raws[place].match_context
        entry["confidence"] = raws[place].confidence
        if entry["kind"] != TEXT_CORRECTED:
            _plan_members(entry, raws[place], roster, meeting["meeting_date"])
        if entry["kind"] in (TALLY_CORRECTED, NEW):
            _plan_number(entry, text, new_votes[place], withheld)

    # One: a stored row that holds the text of a vote the rule reads.
    pairs, rest = _pair_by_text(rows, new_votes)
    for row, place in pairs:
        vote = new_votes[place]
        claimed[place] = row["id"]
        same = not _counts_differ(row, vote)
        entry = _entry(meeting, UNCHANGED if same else COUNT_CORRECTED, row=row, vote=vote,
                       spanned=_labels_in(text, vote.block_start, vote.block_end))
        describe(entry, vote)
        if not same:
            to_write(entry, place)
        placed.append(((0, vote.tally_start, 0), entry))

    # Two: a stored row that holds the text of a vote the first reading read
    # is the rule's vote at the same label.
    pairs, rest = _pair_by_text(rest, first_votes)
    for row, first_place in pairs:
        first = first_votes[first_place]
        spanned = _labels_in(text, first.block_start, first.block_end)
        place = place_at.get(first.tally_start)
        if place is None or place in claimed:
            reason = NO_NAYS_OF_ITS_OWN if place is None else f"{ALREADY_STORED} {claimed[place]}"
            entry = _entry(meeting, LEFT_ALONE, row=row, reason=reason, spanned=spanned)
            describe(entry, first)
            placed.append(((0, first.tally_start, 1), entry))
            continue
        vote = new_votes[place]
        claimed[place] = row["id"]
        if spanned > 1:
            kind = TALLY_CORRECTED
            blocks.append((first.block_start, first.block_end, row["id"], spanned))
        elif _counts_differ(row, vote):
            kind = COUNT_CORRECTED
        else:
            kind = TEXT_CORRECTED
        entry = _entry(meeting, kind, row=row, vote=vote, spanned=spanned)
        describe(entry, vote)
        to_write(entry, place)
        placed.append(((0, vote.tally_start, 0), entry))

    # Three: a stored row found neither way. It has no place in the minutes.
    for order, row in enumerate(rest):
        placed.append(((1, order, 0), _entry(meeting, LEFT_ALONE, row=row, reason=NOT_FOUND)))

    # The votes of the minutes no stored row claims.
    blocks.sort()
    for place, vote in enumerate(new_votes):
        if place in claimed:
            continue
        block = next((block for block in blocks if block[0] <= vote.tally_start < block[1]), None)
        if block is not None:
            entry = _entry(meeting, NEW, vote=vote, after_id=block[2], spanned=block[3])
            describe(entry, vote)
            to_write(entry, place)
        else:
            before = [other for other in claimed if new_votes[other].tally_start < vote.tally_start]
            after_id = claimed[max(before, key=lambda other: new_votes[other].tally_start)] if before else None
            entry = _entry(meeting, NOT_STORED, vote=vote, after_id=after_id)
            describe(entry, vote)
        placed.append(((0, vote.tally_start, 0), entry))

    placed.sort(key=lambda item: item[0])
    return [entry for _, entry in placed], not rest


def _plan_links(planned: list[dict], slug: str) -> None:
    """The links of each tally-corrected vote, and the next match of a vote left with no active link.

    Asked of the matcher's own tiers (`_next_match` of the recovery) with
    the vote as it will be stored: its new text, context and number, and
    whether its meeting is a clip (`is_archived_meeting` of the meeting's
    `clip`), where the matcher does not ask the item-number tier. Three
    SELECTs, and none when no vote is tally-corrected or new.

    The tiers are asked twice where the two answers can differ. The link
    rule (is a link the vote holds still the one its corrected text names)
    is asked without the meeting's date, so of every tier, as it was before
    the matcher stopped asking the shared-facts and title's-words tiers of
    a meeting held before 2024 (`TEXT_TIERS_FROM` in
    docket.analysis.vote_matcher): that cut is on what the daily matching
    files, and hides no link here. The `next_match` of a vote left with no
    active link foretells the daily matching and is asked with the date.

    Both asks give `slug`, the city's. The matcher does not ask the
    resolution-number tier of a meeting before 2024 of a city its pause
    names (`number_tier_paused` in docket.analysis.vote_matcher; Birmingham,
    decision `0178`), and that pause needs the date: the link rule, asked
    without it, still asks the number tier in a meeting of any year, and
    the `next_match`, asked with it, does not.
    """
    looked = [vote for meeting in planned for vote in meeting["votes"] if vote["kind"] in (TALLY_CORRECTED, NEW)]
    if not looked:
        return
    meeting_ids = sorted({vote["meeting_id"] for vote in looked})
    archived = {meeting["meeting_id"]: is_archived_meeting(meeting["clip"]) for meeting in planned}
    held_on = {meeting["meeting_id"]: meeting["meeting_date"] for meeting in planned}
    items: dict[int, list[dict]] = {}
    links: dict[int, list[dict]] = {}
    surnames: dict[int, set[str]] = {}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """SELECT id, meeting_id, item_number, title, COALESCE(description, '') AS description
                 FROM agenda_items
                WHERE meeting_id = ANY(%s)
                ORDER BY id""",
            (meeting_ids,),
        )
        for item in cur.fetchall():
            items.setdefault(item["meeting_id"], []).append(item)
        cur.execute(
            """SELECT vai.vote_id, vai.agenda_item_id AS item_id, ai.item_number, ai.title,
                      vai.match_method, vai.association_type, vai.is_active, vai.is_manual
                 FROM vote_agenda_items vai
                 JOIN agenda_items ai ON ai.id = vai.agenda_item_id
                WHERE vai.vote_id = ANY(%s)
                ORDER BY vai.agenda_item_id""",
            ([vote["id"] for vote in looked if vote["kind"] == TALLY_CORRECTED],),
        )
        for link in cur.fetchall():
            links.setdefault(link.pop("vote_id"), []).append(dict(link))
        # The council's surnames on the day of each meeting, by the statement
        # `_match_substantive` reads them with.
        cur.execute(
            """SELECT m.id AS meeting_id, cm.name FROM council_members cm
               JOIN meetings m ON m.municipality_id = cm.municipality_id
               WHERE m.id = ANY(%s)
                 AND cm.active = TRUE
                 AND (cm.term_start IS NULL OR cm.term_start <= m.meeting_date)
                 AND (cm.term_end IS NULL OR cm.term_end >= m.meeting_date)""",
            (meeting_ids,),
        )
        for row in cur.fetchall():
            if row["name"] and row["name"].split():
                surnames.setdefault(row["meeting_id"], set()).add(row["name"].split()[-1])

    for vote in looked:
        asked = {"id": vote["id"], "resolution_number": vote["number_new"],
                 "match_context": vote["match_context"], "raw_text": vote["raw_text"]}
        # What the matcher's tiers, every one, name for the vote had it no link at all.
        match = _next_match(asked, items.get(vote["meeting_id"], []),
                            surnames.get(vote["meeting_id"], set()), None, [],
                            archived=archived[vote["meeting_id"]], meeting_date=None, city_slug=slug)
        own = links.get(vote["id"], []) if vote["kind"] == TALLY_CORRECTED else []
        for link in own:
            if link["is_manual"]:
                link["verdict"] = MANUAL
            elif not link["is_active"]:
                link["verdict"] = INACTIVE
            elif match == CONSENT_BLOCK:
                link["verdict"] = KEPT if link["association_type"] in _CONSENT_LINKS else TO_DEACTIVATE
            else:
                chosen = match is not None and match["item_id"] == link["item_id"]
                link["verdict"] = KEPT if chosen else TO_DEACTIVATE
        if vote["kind"] == TALLY_CORRECTED:
            vote["links"] = own
        # The daily matching takes up only a vote with no active link.
        if any(link["is_active"] and link["verdict"] != TO_DEACTIVATE for link in own):
            continue
        # What the daily matching would do with it: the tiers it asks of a meeting of that day.
        match = _next_match(asked, items.get(vote["meeting_id"], []),
                            surnames.get(vote["meeting_id"], set()), None, [],
                            archived=archived[vote["meeting_id"]],
                            meeting_date=held_on[vote["meeting_id"]], city_slug=slug)
        if match is None:
            vote["next_match"] = NO_MATCH
        elif match == CONSENT_BLOCK:
            vote["next_match"] = CONSENT_BLOCK
        else:
            vote["next_match"] = {
                "item_id": match["item_id"], "item_number": match["item_number"], "title": match["title"],
                "method": match["method"],
                # The matcher never sets a link active: one the vote already holds to the item stays hidden.
                "stays_hidden": any(link["item_id"] == match["item_id"] for link in own),
            }


def plan_reread(slug: str, cache_dir: Path, clips: list[str] | None = None,
                withheld: dict[int, str] | None = None,
                not_its_minutes: set[str] | None = None) -> dict:
    """Say, for each stored vote of the meetings read, how it stands against the votes its minutes print.

    The meetings are those `clips` names or, with none named, those `detect`
    names, each clip of `not_its_minutes` and each meeting that holds a vote
    of such a clip word for word. Returns `{"slug", "meetings", "counts"}`.
    A meeting has `meeting_id`, `clip`, `meeting_date`, `state`, `write`,
    `stored_votes`, `twins` and `votes`. The state is `minutes read`; `not
    written, a stored vote was not found`; or, as in the recovery, `no
    minutes link` or `minutes not read` (a skip file in the cache) or
    `minutes not fetched` (no text in it), and such a meeting holds no vote.
    `write` is true for a meeting read with every stored row found.

    `twins` holds the other meetings of the city that hold one of the
    meeting's first-writer minutes votes word for word, in date order, each
    `clip`, `meeting_date`, `shared` (how many of the meeting's votes it
    holds), `of` (how many the meeting has) and `same_day`. A clip of
    `not_its_minutes` has the state `named as not its minutes`, whatever
    the cache holds for it. Any other meeting with a twin of another day
    that is not so named has the state `shares its minutes with clip <c>
    (<date>), <n> of <m> votes word for word`, one clip after another
    joined by ` and `. Neither is read, and neither holds a vote. A twin of
    the same day is another clip of one meeting, and is no refusal.

    `votes` holds one entry per stored first-writer minutes vote and per
    vote of the minutes no stored row claims, in the order of the minutes
    (a row not found last). An entry has `id` (None for a vote not stored),
    `after_id` (for a `new` vote the row whose block swallowed it, for a
    vote `not stored` the stored vote before it, or None), `kind`,
    `reason` (of `left alone`), `stored` and `read` (ayes, nays,
    abstentions, result), the names read (`ayes`, `nays`, `abstentions`),
    `stored_text` (the text the plan read), `raw_text` and `match_context`
    (what to write, None when nothing is), `number_old`, `number_new`,
    `number_change` (`kept`, `changed`, `set to NULL`, `set from NULL` or
    `withheld`; None when the number is not looked at), `number_note`,
    `headings`, `members` (the rows to write, each `member_name`,
    `position`, `council_member_id`; None when none is written),
    `unresolved` and `absent_unresolved` (names read, and absent members of
    the roll call, that the roster does not resolve on the day), and for a
    person to read `tally_text`, `motion` and `spanned`. A `tally corrected`
    vote has `links`, one per link it holds (`item_id`, `item_number`,
    `title`, `match_method`, `association_type`, `is_active`, `is_manual`
    and `verdict`: `kept`, `to deactivate`, `manual` or `inactive`); every
    other vote has None. `next_match` is None for a vote the next daily
    matching would not take up or that is not asked about; for a `tally
    corrected` vote left with no active link and for a `new` vote it is
    `none`, `consent block`, or the item the first answering tier names
    (`item_id`, `item_number`, `title`, `method`, and `stays_hidden`, true
    when the vote already holds a link to that item, which the matcher
    never sets active again).

    `counts` holds the totals of every meeting read, a meeting not written
    included. Nothing is written, to the database or to the cache.
    """
    withheld = withheld or {}
    named = {str(clip) for clip in not_its_minutes or ()}
    cache_dir = Path(cache_dir)
    city, meetings, twins = _meetings_to_read(slug, clips, named)
    stored: dict[int, list[dict]] = {}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """SELECT v.id, v.meeting_id, v.external_id, v.yeas, v.nays, v.abstentions, v.result,
                      v.resolution_number, v.raw_text, v.match_context
                 FROM votes v
                WHERE v.meeting_id = ANY(%s)
                  AND v.source = 'minutes_text'
                  AND v.minutes_reader IS NULL
                ORDER BY v.id""",
            ([meeting["id"] for meeting in meetings],),
        )
        for row in cur.fetchall():
            stored.setdefault(row["meeting_id"], []).append(row)
    roster = load_roster_index(city["id"])

    counts = dict.fromkeys((
        "meetings", "minutes_read", "not_fetched", "not_read", "no_minutes_link",
        "shares_its_minutes", "named_as_not_its_minutes",
        "stored_votes", "unchanged", "tally_corrected", "count_corrected", "text_corrected", "new",
        "left_alone", "no_nays_of_its_own", "already_stored", "not_found",
        "not_stored", "meetings_not_written",
        "number_kept", "number_changed", "number_set_to_null", "number_set_from_null", "number_withheld",
        "links_kept", "links_to_deactivate", "links_manual", "links_inactive",
    ), 0)
    planned: list[dict] = []
    for meeting in meetings:
        clip = meeting["external_id"]
        rows = stored.get(meeting["id"], [])
        entry = {"meeting_id": meeting["id"], "clip": clip, "meeting_date": meeting["meeting_date"],
                 "state": None, "write": False, "stored_votes": 0, "votes": [],
                 "twins": [{"clip": twin["clip"], "meeting_date": twin["meeting_date"], "shared": twin["shared"],
                            "of": len(rows), "same_day": twin["meeting_date"] == meeting["meeting_date"]}
                           for twin in twins.get(meeting["id"], [])]}
        planned.append(entry)
        # A meeting of another day that holds this meeting's votes, and that the operator has not named.
        others = [twin for twin in entry["twins"] if not twin["same_day"] and twin["clip"] not in named]
        text_path, skip_path = _text_path(cache_dir, clip), _skip_path(cache_dir, clip)
        if clip in named:
            entry["state"] = NOT_ITS_MINUTES
        elif others:
            entry["state"] = f"{SHARES_ITS_MINUTES} " + " and ".join(
                f"clip {twin['clip']} ({twin['meeting_date']}), {twin['shared']} of {twin['of']} "
                "votes word for word" for twin in others)
        elif skip_path.exists():
            entry["state"] = NO_MINUTES_LINK if skip_path.read_text().strip() == SKIP_NO_LINK else NOT_READ
        elif not text_path.exists():
            entry["state"] = NOT_FETCHED
        else:
            text = text_path.read_bytes().decode("utf-8")
            entry["votes"], entry["write"] = _plan_meeting(meeting, rows, text, roster, withheld)
            entry["state"] = MINUTES_READ if entry["write"] else NOT_WRITTEN
            entry["stored_votes"] = len(rows)
    _plan_links(planned, slug)

    for meeting in planned:
        counts["meetings"] += 1
        counts[_COUNT_OF_STATE.get(meeting["state"], "shares_its_minutes")] += 1
        counts["meetings_not_written"] += meeting["state"] == NOT_WRITTEN
        counts["stored_votes"] += meeting["stored_votes"]
        for vote in meeting["votes"]:
            counts[_COUNT_OF_KIND[vote["kind"]]] += 1
            if vote["kind"] == LEFT_ALONE:
                key = {NO_NAYS_OF_ITS_OWN: "no_nays_of_its_own", NOT_FOUND: "not_found"}.get(
                    vote["reason"], "already_stored")
                counts[key] += 1
            if vote["number_change"] is not None:
                counts[_COUNT_OF_NUMBER[vote["number_change"]]] += 1
            for link in vote["links"] or ():
                counts[_COUNT_OF_VERDICT[link["verdict"]]] += 1
    return {"slug": slug, "meetings": planned, "counts": counts}


def planned_writes(plan: dict) -> list[dict]:
    """The votes of a plan that a write would touch: the corrected and the new votes of the meetings to write.

    In the plan's order. A meeting with a stored vote not found gives none,
    and neither does a vote left alone or one outside any stored block.
    """
    return [vote for meeting in plan["meetings"] if meeting["write"]
            for vote in meeting["votes"] if vote["kind"] in _WRITTEN_KINDS]


# --- the write --------------------------------------------------------------------


def _values(cur, template: str, rows: list[tuple]) -> str:
    """A VALUES list with every value quoted by the driver."""
    return ",".join(cur.mogrify(template, row).decode() for row in rows)


def _save_rows(slug: str, meetings: list[tuple[dict, list[dict]]], save_path: Path) -> None:
    """Write to `save_path` the rows a write would change, as they stand: three SELECTs, then the file.

    For each meeting the `votes` rows of its corrected votes with every
    column, their `member_votes` rows and their `vote_agenda_items` rows.
    Raises `FileExistsError` when the file exists; it is never written over.
    """
    ids = [vote["id"] for _, votes in meetings for vote in votes if vote["id"] is not None]
    saved = {
        vote["id"]: {"votes": [], "member_votes": [], "vote_agenda_items": []}
        for _, votes in meetings for vote in votes if vote["id"] is not None
    }
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        for table, key in (("votes", "id"), ("member_votes", "vote_id"), ("vote_agenda_items", "vote_id")):
            cur.execute(f"SELECT * FROM {table} WHERE {key} = ANY(%s) ORDER BY id", (ids,))
            for row in cur.fetchall():
                saved[row[key]][table].append(dict(row))
    document = {"slug": slug, "meetings": []}
    for meeting, votes in meetings:
        kept = {"meeting_id": meeting["meeting_id"], "clip": meeting["clip"],
                "meeting_date": meeting["meeting_date"], "votes": [], "member_votes": [], "vote_agenda_items": []}
        for vote in votes:
            for table, rows in saved.get(vote["id"], {}).items():
                kept[table] += rows
        for table in ("votes", "member_votes", "vote_agenda_items"):
            kept[table].sort(key=lambda row: row["id"])
        document["meetings"].append(kept)
    try:
        handle = open(save_path, "x")
    except FileExistsError:
        raise FileExistsError(
            f"{save_path} exists and is not written over; name a save file that does not exist") from None
    with handle:
        json.dump(document, handle, default=str, indent=1)
        handle.write("\n")


def _write_meeting(meeting: dict, votes: list[dict]) -> dict:
    """Write one meeting's corrected and new votes in one transaction of at most five statements."""
    meeting_id, clip = meeting["meeting_id"], meeting["clip"]
    corrected = [vote for vote in votes if vote["id"] is not None]
    done = {"meeting_id": meeting_id, "clip": clip, "corrected": 0, "added": 0, "links_deactivated": 0,
            "inserted": []}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        # One: the corrected rows, each only while it still holds the text the plan read.
        changed: set[int] = set()
        if corrected:
            values = _values(
                cur,
                "(%s::int, %s::text, %s::bool, %s::bool, %s::int, %s::int, %s::int, %s::text, %s::text, "
                "%s::text, %s::text)",
                [(vote["id"], vote["stored_text"], vote["kind"] in _RECOUNTED_KINDS,
                  vote["kind"] == TALLY_CORRECTED, *vote["read"], vote["number_new"],
                  vote["raw_text"], vote["match_context"]) for vote in corrected],
            )
            # The statement is whole: a text may hold a per cent sign, so no value is left to the driver here.
            cur.execute(
                f"""UPDATE votes v
                       SET yeas = CASE WHEN x.counted THEN x.yeas ELSE v.yeas END,
                           nays = CASE WHEN x.counted THEN x.nays ELSE v.nays END,
                           abstentions = CASE WHEN x.counted THEN x.abstentions ELSE v.abstentions END,
                           result = CASE WHEN x.counted THEN x.result ELSE v.result END,
                           resolution_number = CASE WHEN x.numbered THEN x.number ELSE v.resolution_number END,
                           raw_text = x.raw_text,
                           match_context = x.match_context
                      FROM (VALUES {values})
                           AS x(id, stored_text, counted, numbered, yeas, nays, abstentions, result, number,
                                raw_text, match_context)
                     WHERE v.id = x.id
                       AND v.raw_text = x.stored_text
                       AND v.meeting_id = {int(meeting_id)}
                       AND v.source = 'minutes_text'
                       AND v.minutes_reader IS NULL
                 RETURNING v.id"""
            )
            changed = {row["id"] for row in cur.fetchall()}
        done["corrected"] = len(changed)

        # Two: the member rows of the rows recounted.
        recounted = [vote for vote in corrected if vote["kind"] in _RECOUNTED_KINDS and vote["id"] in changed]
        if recounted:
            cur.execute("DELETE FROM member_votes WHERE vote_id = ANY(%s)", ([vote["id"] for vote in recounted],))

        # Three: the votes a corrected block had swallowed, numbered above every vote of the meeting.
        members: list[tuple] = [
            (vote["id"], member["council_member_id"], member["member_name"], member["position"])
            for vote in recounted for member in vote["members"]
        ]
        new = [vote for vote in votes if vote["kind"] == NEW and vote["after_id"] in changed]
        if new:
            prefix = f"{clip}-vote-"
            values = _values(
                cur,
                "(%s::int, %s::text, %s::int, %s::int, %s::int, %s::text, %s::text, %s::text, %s::text)",
                [(place, *vote["read"][3:], *vote["read"][:3], vote["confidence"], vote["number_new"],
                  vote["match_context"], vote["raw_text"]) for place, vote in enumerate(new, 1)],
            )
            head = cur.mogrify(
                "SELECT %s::int, %s::text || (top.n + x.place)::text,", (meeting_id, prefix)).decode()
            top = cur.mogrify(
                """SELECT COALESCE(max(substr(external_id, %s)::bigint), 0) AS n
                     FROM votes
                    WHERE meeting_id = %s
                      AND left(external_id, %s) = %s
                      AND substr(external_id, %s) ~ '^[0-9]+$'""",
                (len(prefix) + 1, meeting_id, len(prefix), prefix, len(prefix) + 1)).decode()
            cur.execute(
                f"""INSERT INTO votes (meeting_id, external_id, result, yeas, nays, abstentions,
                                       source, confidence, resolution_number, match_context, raw_text)
                    {head} x.result, x.yeas, x.nays, x.abstentions,
                           'minutes_text', x.confidence, x.number, x.match_context, x.raw_text
                      FROM (VALUES {values})
                           AS x(place, result, yeas, nays, abstentions, confidence, number, match_context, raw_text)
                     CROSS JOIN ({top}) AS top
                     ORDER BY x.place
                 RETURNING id, external_id"""
            )
            inserted = sorted(cur.fetchall(), key=lambda row: int(row["external_id"][len(prefix):]))
            for vote, row in zip(new, inserted):
                done["inserted"].append({"id": row["id"], "after_id": vote["after_id"],
                                         "external_id": row["external_id"]})
                members += [(row["id"], member["council_member_id"], member["member_name"], member["position"])
                            for member in vote["members"]]
            done["added"] = len(inserted)

        # Four: the member rows of the rows recounted and of the votes added, each with its member.
        if members:
            values = _values(cur, "(%s::int, %s::int, %s::text, %s::text)", members)
            cur.execute(
                f"INSERT INTO member_votes (vote_id, council_member_id, member_name, position) VALUES {values}")

        # Five: the links of the tally-corrected rows that the matcher would not make again.
        hide = [(vote["id"], link["item_id"]) for vote in corrected if vote["id"] in changed
                for link in vote["links"] or () if link["verdict"] == TO_DEACTIVATE]
        if hide:
            values = _values(cur, "(%s::int, %s::int)", hide)
            cur.execute(
                f"""UPDATE vote_agenda_items vai
                       SET is_active = FALSE, deactivated_reason = 'reread', updated_at = NOW()
                      FROM (VALUES {values}) AS x(vote_id, item_id)
                     WHERE vai.vote_id = x.vote_id
                       AND vai.agenda_item_id = x.item_id
                       AND vai.is_active
                       AND vai.is_manual = FALSE"""
            )
            done["links_deactivated"] = cur.rowcount
    return done


def apply_reread(slug: str, plan: dict, save_path: Path, *,
                 report: Callable[[dict], None] | None = None) -> dict:
    """Write a plan: the rows to change saved first, then one meeting per transaction.

    Returns `{"slug", "nothing_to_do", "save_path", "meetings", "counts"}`.
    With no corrected and no new vote to write (`planned_writes` is empty)
    nothing is written, the save file included: `nothing_to_do` is true and
    `save_path` None. Otherwise the rows are saved to `save_path` before
    the first write (`FileExistsError` when it exists, and nothing is
    written), and each meeting is written in at most five statements:

    1. One UPDATE of the corrected rows, each only while it still holds the
       text the plan read. A `tally corrected` row takes its counts, result,
       text, context and number; a `count corrected` row the same but the
       number; a `text corrected` row the text and the context.
    2. One DELETE of the member rows of the tally-corrected and
       count-corrected rows the first statement changed.
    3. One INSERT of the new votes whose swallowing row the first statement
       changed, each `<clip>-vote-<n>` with n above the highest such n of
       the meeting's votes of any source.
    4. One INSERT of member rows, for the rows of statement 2 and the votes
       of statement 3, each with its `council_member_id`.
    5. One UPDATE hiding the links to deactivate of the tally-corrected rows
       the first statement changed, only while active and not manual, each
       given `deactivated_reason` `reread`.

    A statement with nothing to write is not issued. A row the first
    statement did not change (another hand changed its text since the plan
    was read) keeps its member rows and its links, and a vote its block
    swallowed is not added. One entry per meeting in `meetings`
    (`meeting_id`, `clip`, `corrected`, `added`, `links_deactivated` and
    `inserted`, the `id`, `after_id` and `external_id` of each vote added),
    passed to `report` as soon as its transaction is committed; `counts`
    holds the totals, `meetings_written` counting the meetings in which a
    row was changed. Raises `ValueError` for a plan made for another city.
    """
    if plan.get("slug") != slug:
        raise ValueError(f"the plan was made for {plan.get('slug')!r}, not {slug!r}")
    meetings = []
    for meeting in plan["meetings"]:
        votes = [vote for vote in meeting["votes"] if vote["kind"] in _WRITTEN_KINDS] if meeting["write"] else []
        if votes:
            meetings.append((meeting, votes))
    result = {"slug": slug, "nothing_to_do": not meetings, "save_path": None, "meetings": [],
              "counts": {"meetings_written": 0, "corrected": 0, "added": 0, "links_deactivated": 0}}
    if not meetings:
        return result
    save_path = Path(save_path)
    _save_rows(slug, meetings, save_path)
    result["save_path"] = save_path
    for meeting, votes in meetings:
        done = _write_meeting(meeting, votes)
        result["meetings"].append(done)
        result["counts"]["meetings_written"] += done["corrected"] > 0
        for key in ("corrected", "added", "links_deactivated"):
            result["counts"][key] += done[key]
        if report is not None:
            report(done)
    return result


# --- the removal of a meeting's votes that are another meeting's -------------------


class RemovalRefused(Exception):
    """The meeting's votes are not all one other meeting's, or a person made one of their links."""


def plan_removal(slug: str, clip: str) -> dict:
    """List the first-writer minutes votes of a meeting that holds another meeting's minutes.

    Returns `{"slug", "clip", "meeting_id", "meeting_date", "votes", "twin",
    "refused"}`. `votes` holds one entry per first-writer minutes vote of
    the meeting, in id order: `id`; `twin`, the vote of another meeting of
    the city whose stored text is this vote's (`id`, `clip`,
    `meeting_date`; the earliest meeting's lowest id when there are
    several), or None; `member_rows`; and `links`, `links_active` and
    `links_manual`, the numbers of its links. `twin` is the one other
    meeting every vote is word for word a vote of (`clip`, `meeting_date`),
    or None. `refused` holds why the removal is refused, and is empty when
    it is not: a vote that is no other meeting's, votes that are more than
    one other meeting's, a vote with a manual link, active or not. A
    meeting with no such vote has nothing to remove and is not refused.
    Raises `ValueError` for an unknown city and for a clip the city holds
    no meeting for. Three SELECTs; nothing is written.
    """
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        cur.execute(
            "SELECT id, meeting_date FROM meetings WHERE municipality_id = %s AND external_id = %s",
            (city["id"], str(clip)),
        )
        meeting = cur.fetchone()
        if meeting is None:
            raise ValueError(f"no meeting of {slug!r} with clip {clip}")
        cur.execute(
            """SELECT v.id,
                      (SELECT count(*) FROM member_votes mv WHERE mv.vote_id = v.id) AS member_rows,
                      (SELECT count(*) FROM vote_agenda_items l WHERE l.vote_id = v.id) AS links,
                      (SELECT count(*) FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)
                          AS links_active,
                      (SELECT count(*) FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_manual)
                          AS links_manual
                 FROM votes v
                WHERE v.meeting_id = %s
                  AND v.source = 'minutes_text'
                  AND v.minutes_reader IS NULL
                ORDER BY v.id""",
            (meeting["id"],),
        )
        votes = [{"id": row["id"], "twin": None, "member_rows": row["member_rows"], "links": row["links"],
                  "links_active": row["links_active"], "links_manual": row["links_manual"]}
                 for row in cur.fetchall()]
        cur.execute(
            """SELECT v.id, w.id AS twin_id, m.external_id AS clip, m.meeting_date
                 FROM votes v
                 JOIN votes w ON w.raw_text = v.raw_text AND w.meeting_id <> v.meeting_id
                 JOIN meetings m ON m.id = w.meeting_id
                WHERE v.id = ANY(%s)
                  AND w.source = 'minutes_text'
                  AND w.minutes_reader IS NULL
                  AND m.municipality_id = %s
                ORDER BY m.meeting_date, w.id""",
            ([vote["id"] for vote in votes], city["id"]),
        )
        twins = cur.fetchall()

    by_id = {vote["id"]: vote for vote in votes}
    others: dict[str, dict] = {}        # the other meetings, in the order of their dates
    for row in twins:
        others.setdefault(row["clip"], {"clip": row["clip"], "meeting_date": row["meeting_date"]})
        if by_id[row["id"]]["twin"] is None:
            by_id[row["id"]]["twin"] = {"id": row["twin_id"], "clip": row["clip"],
                                        "meeting_date": row["meeting_date"]}
    refused: list[str] = []
    alone = [vote["id"] for vote in votes if vote["twin"] is None]
    if alone:
        refused.append("not word for word a vote of another meeting: "
                       + ", ".join(f"vote {vote_id}" for vote_id in alone))
    if len(others) > 1:
        refused.append("word for word votes of more than one other meeting: "
                       + ", ".join(f"clip {other}" for other in others))
    manual = [vote["id"] for vote in votes if vote["links_manual"]]
    if manual:
        refused.append("a manual link: " + ", ".join(f"vote {vote_id}" for vote_id in manual))
    one = next(iter(others.values())) if len(others) == 1 and not alone else None
    return {"slug": slug, "clip": str(clip), "meeting_id": meeting["id"], "meeting_date": meeting["meeting_date"],
            "votes": votes, "twin": one, "refused": refused}


def apply_removal(slug: str, clip: str, save_path: Path) -> int:
    """Remove the first-writer minutes votes of a meeting that holds another meeting's minutes; how many went.

    The meeting is read as `plan_removal` reads it, and `RemovalRefused` is
    raised, with nothing written, when that refuses it. With no vote to
    remove nothing is written, the save file included, and 0 is returned.
    Otherwise the votes' rows, their member rows and their links are saved
    to `save_path` as JSON, in the form `apply_reread` saves
    (`FileExistsError` when the file exists, and nothing is removed), and
    the votes are deleted in one statement, by id and meeting: their member
    rows and links go with them by cascade. Nothing else is written: the
    meeting, its `processing_status`, its agenda items and the votes of
    other sources and readers stay as they are.
    """
    plan = plan_removal(slug, clip)
    if plan["refused"]:
        raise RemovalRefused("; ".join(plan["refused"]))
    if not plan["votes"]:
        return 0
    meeting = {"meeting_id": plan["meeting_id"], "clip": plan["clip"], "meeting_date": plan["meeting_date"]}
    _save_rows(slug, [(meeting, plan["votes"])], Path(save_path))
    with db() as conn, conn.cursor() as cur:
        cur.execute(
            "DELETE FROM votes WHERE id = ANY(%s) AND meeting_id = %s",
            ([vote["id"] for vote in plan["votes"]], plan["meeting_id"]),
        )
        return cur.rowcount


# --- the backfill of each vote's own passage (plan `birmingham-vote-passages`, M3) --------

PASSAGE_COLUMNS = ("passage", "passage_start", "passage_end", "caption", "motion_text", "declared_text",
                   "vote_role", "unit_vote_id", "passage_reader")
"""The nine columns the backfill writes, in the order of its statement and of its save file."""

READ = "read"
NO_CACHED_TEXT = "no cached text"
READER_DISAGREES = "not read, the reader read another count of votes than the parse"

BY_TEXT = "by text"
BY_FIRST_READING = "by first reading"
NOT_PAIRED = "not found"
UNIT_NOT_PAIRED = "the vote that opened its document is not paired; unit stored as NULL"

# The pilot's shares on eight years of production (`docs/research/2026-12-28-vote-linking-pilot`,
# m5-figures.txt, `all`): paired, of the votes of the meetings read; a declaration read and a role
# `unknown`, of the paired. A year more than STOP_POINTS points outside any of them is a stop line.
PILOT_RANGES = {"paired": 99.8, "declared": 99.8, "unknown": 0.4}
STOP_POINTS = 2.0

_PASSAGE_COUNT_KEYS = (
    "meetings", "read", "no_cached_text", "no_minutes_link", "shares_its_minutes", "reader_disagrees",
    "stored_votes", "votes_not_read", "votes", "paired", "by_text", "by_first_reading", "not_found",
    "to_write", "same", "units_unpaired", "number", "opens", "motion_only", "declared", "unknown",
)
_COUNT_OF_PASSAGE_STATE = {
    READ: "read", NO_CACHED_TEXT: "no_cached_text", NO_MINUTES_LINK: "no_minutes_link",
    READER_DISAGREES: "reader_disagrees",
}


class UnknownCity(ValueError):
    """No municipality has the slug given."""


def _pair_stored(row: dict, parsed: list, first: list) -> tuple[str, int | None]:
    """How a stored minutes vote is found in its minutes, and the place of the vote it is.

    The rule of the pilot's `_pair` (`docket.services.vote_pilot`), which only the pilot's script
    may import, stated here again: first as the recovery finds it (`_find_vote`: the parsed vote at
    the place its `external_id` names when the texts agree, else the one parsed vote with its
    text); failing that, when its text is the text of exactly one vote of the reading before the
    tally rule, the rule's vote at that vote's `Ayes:` label; otherwise not found.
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
    return NOT_PAIRED, None


def _passage_meetings(cur, city_id: int, slug: str, clips, years) -> list[dict]:
    """The city's archived meetings (`external_id` all digits) of the clips or the years asked, in date order."""
    conditions = ["municipality_id = %s", "external_id ~ '^[0-9]+$'"]
    params: list = [city_id]
    if clips:
        conditions.append("external_id = ANY(%s)")
        params.append([str(clip) for clip in clips])
    elif years:
        conditions.append("extract(year from meeting_date)::int = ANY(%s)")
        params.append([int(year) for year in years])
    cur.execute(
        f"""SELECT id, external_id, meeting_date, minutes_url
              FROM meetings
             WHERE {' AND '.join(conditions)}
             ORDER BY meeting_date, id""",
        params,
    )
    meetings = cur.fetchall()
    if clips:
        held = {meeting["external_id"] for meeting in meetings}
        missing = [str(clip) for clip in clips if str(clip) not in held]
        if missing:
            raise ValueError(f"no archived meeting of {slug!r} with clip {', '.join(missing)}")
    return meetings


def _passage_entry(row: dict, how: str, place: int | None = None, note: str | None = None,
                   values: dict | None = None, reading: dict | None = None) -> dict:
    values = values or dict.fromkeys(PASSAGE_COLUMNS)
    return {
        "id": row["id"],
        "external_id": row["external_id"],
        "place": place,
        "paired": how,
        "note": note,
        "raw_text_md5": hashlib.md5((row["raw_text"] or "").encode("utf-8")).hexdigest(),
        **{column: values[column] for column in PASSAGE_COLUMNS},
        "same": how != NOT_PAIRED and all(row[column] == values[column] for column in PASSAGE_COLUMNS),
        "reading": reading,
    }


def _plan_passage_meeting(rows: list[dict], text: str) -> tuple[list[dict], str]:
    """Every stored vote of one meeting paired with the minutes' votes, each with the nine values to write."""
    parsed = parse_minutes(text).votes
    first = votes_as_first_read(text)
    passages = read_passages(text)
    columns = passage_columns(text)
    if not len(parsed) == len(passages) == len(columns):
        return [_passage_entry(row, NOT_PAIRED, note=READER_DISAGREES) for row in rows], READER_DISAGREES
    found: dict[int, list[int]] = {}           # a place among the parsed votes -> the stored rows that are it
    pairing: dict[int, tuple[str, int | None]] = {}
    for row in rows:
        pairing[row["id"]] = how, place = _pair_stored(row, parsed, first)
        if place is not None:
            found.setdefault(place, []).append(row["id"])
    once = {place: ids[0] for place, ids in found.items() if len(ids) == 1}
    entries = []
    for row in rows:
        how, place = pairing[row["id"]]
        if place is None:
            entries.append(_passage_entry(row, NOT_PAIRED))
            continue
        if place not in once:
            others = ", ".join(str(other) for other in found[place] if other != row["id"])
            entries.append(_passage_entry(row, NOT_PAIRED, note=f"vote {place + 1} of the minutes is also vote {others}'s"))
            continue
        given, passage = columns[place], passages[place]
        unit_index = given["unit_index"]
        values = {column: given[column] for column in PASSAGE_COLUMNS if column != "unit_vote_id"}
        values["unit_vote_id"] = once.get(unit_index) if unit_index is not None else None
        unit_unpaired = unit_index is not None and values["unit_vote_id"] is None
        reading = {
            "number": passage.number,
            "heading_numbers": list(passage.heading_numbers),
            "opens_document": passage.opens_document,
            "declared_result": passage.declared_result,
            "passage_chars": len(passage.text),
            "unit_index": unit_index,
        }
        entries.append(_passage_entry(row, how, place, UNIT_NOT_PAIRED if unit_unpaired else None, values, reading))
    return entries, READ


def _new_passage_counts() -> dict:
    return {**dict.fromkeys(_PASSAGE_COUNT_KEYS, 0), "roles": dict.fromkeys(ROLES, 0), "lengths": [], "bytes": 0}


def _count_passage_meeting(counts: dict, meeting: dict) -> None:
    counts["meetings"] += 1
    counts[_COUNT_OF_PASSAGE_STATE.get(meeting["state"], "shares_its_minutes")] += 1
    counts["stored_votes"] += meeting["stored_votes"]
    if meeting["state"] != READ:
        counts["votes_not_read"] += meeting["stored_votes"]
        return
    counts["votes"] += meeting["stored_votes"]
    for vote in meeting["votes"]:
        if vote["paired"] == NOT_PAIRED:
            counts["not_found"] += 1
            continue
        counts["paired"] += 1
        counts["by_text" if vote["paired"] == BY_TEXT else "by_first_reading"] += 1
        counts["same" if vote["same"] else "to_write"] += 1
        counts["units_unpaired"] += vote["note"] == UNIT_NOT_PAIRED
        reading = vote["reading"]
        counts["number"] += bool(reading["heading_numbers"] or reading["number"])
        counts["opens"] += reading["opens_document"]
        counts["motion_only"] += not reading["opens_document"] and vote["vote_role"] != "procedural"
        counts["declared"] += vote["declared_text"] is not None
        counts["unknown"] += vote["vote_role"] == "unknown"
        counts["roles"][vote["vote_role"]] += 1
        counts["lengths"].append(reading["passage_chars"])
        counts["bytes"] += len(vote["passage"].encode("utf-8"))


def _pct(part: int, whole: int) -> float | None:
    return round(100.0 * part / whole, 1) if whole else None


def _percentile(lengths: list[int], share: float) -> int:
    return lengths[max(0, math.ceil(share * len(lengths)) - 1)]


def _finish_passage_counts(counts: dict) -> dict:
    """The shares, the lengths' median, p90 and max, and the measures outside the pilot's ranges."""
    lengths = sorted(counts.pop("lengths"))
    counts["median"] = int(statistics.median(lengths)) if lengths else None
    counts["p90"] = _percentile(lengths, 0.9) if lengths else None
    counts["max"] = lengths[-1] if lengths else None
    counts["shares"] = {
        "paired": _pct(counts["paired"], counts["votes"]),
        **{key: _pct(counts[key], counts["paired"]) for key in ("number", "opens", "motion_only", "declared", "unknown")},
    }
    counts["pilot"] = dict(PILOT_RANGES)
    stop = []
    shares = counts["shares"]
    if shares["paired"] is not None and shares["paired"] < PILOT_RANGES["paired"] - STOP_POINTS:
        stop.append("paired")
    if shares["declared"] is not None and shares["declared"] < PILOT_RANGES["declared"] - STOP_POINTS:
        stop.append("declared")
    if shares["unknown"] is not None and shares["unknown"] > PILOT_RANGES["unknown"] + STOP_POINTS:
        stop.append("unknown")
    counts["stop"] = stop
    return counts


def plan_passages(slug: str, cache_dir: Path, *, clips: list[str] | None = None,
                  years: list[int] | None = None) -> dict:
    """Say, for each stored minutes vote of the meetings asked, the passage columns the backfill would write.

    The meetings are the city's archived ones (`external_id` all digits) of the `clips` named, else
    of the `years` named, else all of them; their votes are the `minutes_text` votes with
    `minutes_reader IS NULL`, in id order. Both are read in one transaction declared read-only;
    the cache (`minutes-<clip>.txt` in `cache_dir`) is read after it. Returns `{"slug", "meetings",
    "counts", "years"}`.

    A meeting has `meeting_id`, `clip`, `meeting_date`, `state`, `stored_votes` and `votes`. The
    state is `read`; `no minutes link` (the meeting has no minutes address); `no cached text` (no
    text in the cache); `shares its minutes with clip <c> (<date>), <n> of <m> votes word for word`
    (a meeting of another day holds one of its votes word for word, as the re-read names twins:
    listed, never written; a twin of the same day is another clip of one meeting and no refusal);
    or, should the reader ever give another count of votes than the parse, `not read, the reader
    read another count of votes than the parse`. Only a meeting `read` holds paired votes.

    A vote has `id`, `external_id`, `place` (its index among the minutes' votes, None when not
    paired), `paired` (`by text`: the recovery's `_find_vote`, the parsed vote at the place its
    `external_id` names when the texts agree or the one parsed vote with its text; `by first
    reading`: its text is one vote's of the reading before the tally rule, and it is the rule's
    vote at that tally; `not found`: neither, or the vote it is is another stored row's too),
    `note`, `raw_text_md5` (the md5 of its stored text, which the write repeats), the nine
    columns to write (`passage`, `passage_start`, `passage_end`, `caption`, `motion_text`,
    `declared_text`, `vote_role`, `unit_vote_id`, `passage_reader`: `passage_columns` of the
    minutes text at its place, `unit_vote_id` the id of the stored vote paired with the vote that
    opened its document, or None, with a `note`, when that vote is not paired), `same` (true when
    the row already holds exactly those nine values), and `reading` (`number`, `heading_numbers`,
    `opens_document`, `declared_result`, `passage_chars` and `unit_index`, for the figures).

    `years` holds one count dict per year of the meetings, by year, and `counts` the same for all
    of them: meetings by state (`meetings`, `read`, `no_cached_text`, `no_minutes_link`,
    `shares_its_minutes`, `reader_disagrees`), `stored_votes` and `votes_not_read` (of the meetings
    not read), `votes` (of the meetings read), `paired`, `by_text`, `by_first_reading`,
    `not_found`, `to_write`, `same`, `units_unpaired`, and of the paired votes `number` (a
    heading number or a named number read), `opens` (the vote opened a document), `motion_only`
    (it opened none and is not procedural), `declared` (a declaration read), `unknown` (role
    `unknown`), `roles` by value, `median`, `p90` and `max` of the passages' lengths in
    characters, `bytes` (the stored texts, the consent block's capped), `shares` (`paired` of
    `votes`, the rest of `paired`, in per cent to one decimal; None with nothing to divide by),
    `pilot` (`PILOT_RANGES`) and `stop` (the measures of `paired`, `declared` and `unknown` more
    than `STOP_POINTS` points outside the pilot's). Raises `UnknownCity` for a city with no row
    and `ValueError` for a clip the city holds no archived meeting for. Nothing is written.
    """
    cache_dir = Path(cache_dir)
    stored: dict[int, list[dict]] = {}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        try:
            city = _city(cur, slug)
        except ValueError as exc:
            raise UnknownCity(str(exc)) from None
        meetings = _passage_meetings(cur, city["id"], slug, clips, years)
        ids = [meeting["id"] for meeting in meetings]
        twins = _twins(cur, city["id"], ids) if ids else {}
        if ids:
            cur.execute(
                f"""SELECT v.id, v.meeting_id, v.external_id, v.raw_text, {', '.join('v.' + c for c in PASSAGE_COLUMNS)}
                      FROM votes v
                     WHERE v.meeting_id = ANY(%s)
                       AND v.source = 'minutes_text'
                       AND v.minutes_reader IS NULL
                     ORDER BY v.id""",
                (ids,),
            )
            for row in cur.fetchall():
                stored.setdefault(row["meeting_id"], []).append(dict(row))

    planned: list[dict] = []
    for meeting in meetings:
        clip = meeting["external_id"]
        rows = stored.get(meeting["id"], [])
        entry = {"meeting_id": meeting["id"], "clip": clip, "meeting_date": meeting["meeting_date"],
                 "state": None, "stored_votes": len(rows), "votes": []}
        others = [twin for twin in twins.get(meeting["id"], []) if twin["meeting_date"] != meeting["meeting_date"]]
        text_path = _text_path(cache_dir, clip)
        if others:
            entry["state"] = f"{SHARES_ITS_MINUTES} " + " and ".join(
                f"clip {twin['clip']} ({twin['meeting_date']}), {twin['shared']} of {len(rows)} votes word for word"
                for twin in others)
        elif not meeting["minutes_url"]:
            entry["state"] = NO_MINUTES_LINK
        elif not text_path.exists():
            entry["state"] = NO_CACHED_TEXT
        else:
            entry["votes"], entry["state"] = _plan_passage_meeting(rows, text_path.read_bytes().decode("utf-8"))
        planned.append(entry)

    years_counts: dict[int, dict] = {}
    total = _new_passage_counts()
    for meeting in planned:
        year = meeting["meeting_date"].year
        _count_passage_meeting(years_counts.setdefault(year, _new_passage_counts()), meeting)
        _count_passage_meeting(total, meeting)
    return {"slug": slug, "meetings": planned, "counts": _finish_passage_counts(total),
            "years": {year: _finish_passage_counts(counts) for year, counts in sorted(years_counts.items())}}


def passage_writes(plan: dict) -> tuple[list[tuple[dict, list[dict]]], int]:
    """The meetings read, each with its paired votes not yet holding the plan's values, and how many rows are the same."""
    meetings, same = [], 0
    for meeting in plan["meetings"]:
        if meeting["state"] != READ:
            continue
        paired = [vote for vote in meeting["votes"] if vote["paired"] != NOT_PAIRED]
        same += sum(1 for vote in paired if vote["same"])
        votes = [vote for vote in paired if not vote["same"]]
        if votes:
            meetings.append((meeting, votes))
    return meetings, same


def _save_passage_rows(slug: str, meetings: list[tuple[dict, list[dict]]], save_path: Path, expect: int) -> None:
    """Write to `save_path` the nine columns of every row about to be written, as they stand: one SELECT, then the file.

    Raises `ValueError` when the file exists; it is never written over. The file is flushed to disk
    (`fsync`) before the function returns, so the first statement never runs ahead of it.
    """
    ids = [vote["id"] for _, votes in meetings for vote in votes]
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            f"SELECT id, meeting_id, {', '.join(PASSAGE_COLUMNS)} FROM votes WHERE id = ANY(%s) ORDER BY id", (ids,))
        old = {row["id"]: dict(row) for row in cur.fetchall()}
    document = {"slug": slug, "expect": expect, "columns": list(PASSAGE_COLUMNS), "meetings": [
        {"meeting_id": meeting["meeting_id"], "clip": meeting["clip"], "meeting_date": meeting["meeting_date"],
         "votes": [old[vote["id"]] for vote in votes if vote["id"] in old]}
        for meeting, votes in meetings]}
    try:
        handle = open(save_path, "x")
    except FileExistsError:
        raise ValueError(
            f"{save_path} exists and is not written over; name a save file that does not exist") from None
    with handle:
        json.dump(document, handle, default=str, indent=1)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())


class _WriteRefused(Exception):
    """The statement changed another count of rows than the plan holds for the meeting."""


def _write_passages(meeting: dict, votes: list[dict]) -> dict:
    """Write one meeting's passage columns in one transaction of one statement, or none of them."""
    meeting_id = int(meeting["meeting_id"])
    done = {"meeting_id": meeting_id, "clip": meeting["clip"], "planned": len(votes), "written": 0, "refused": 0,
            "changed": None}
    try:
        with db() as conn, conn.cursor() as cur:
            values = _values(
                cur,
                "(%s::int, %s::text, %s::text, %s::int, %s::int, %s::text, %s::text, %s::text, %s::text, "
                "%s::int, %s::text)",
                [(vote["id"], vote["raw_text_md5"], *(vote[column] for column in PASSAGE_COLUMNS)) for vote in votes],
            )
            # The statement is whole: a passage may hold a per cent sign, so no value is left to the driver here.
            cur.execute(
                f"""UPDATE votes v
                       SET passage = w.passage,
                           passage_start = w.passage_start,
                           passage_end = w.passage_end,
                           caption = w.caption,
                           motion_text = w.motion_text,
                           declared_text = w.declared_text,
                           vote_role = w.vote_role,
                           unit_vote_id = w.unit_vote_id,
                           passage_reader = w.passage_reader
                      FROM (VALUES {values})
                           AS w(id, raw_text_md5, {', '.join(PASSAGE_COLUMNS)})
                     WHERE v.id = w.id
                       AND md5(coalesce(v.raw_text, '')) = w.raw_text_md5
                       AND v.minutes_reader IS NULL
                       AND v.meeting_id = {meeting_id}
                       AND v.source = 'minutes_text'"""
            )
            if cur.rowcount != len(votes):
                raise _WriteRefused(cur.rowcount)
        done["written"] = len(votes)
    except _WriteRefused as refused:
        done["refused"], done["changed"] = len(votes), refused.args[0]
    return done


def apply_passages(slug: str, plan: dict, save_path: Path, *, expect: int) -> dict:
    """Write a plan of `plan_passages`: the rows saved first, then one meeting per transaction.

    Refuses with `ValueError`, nothing written, when the plan was made for another city, when
    `expect` is not the plan's count of votes to write (the paired votes of the meetings read
    whose rows do not hold the nine values already), or when `save_path` exists. With nothing to
    write it writes no save file and returns `nothing_to_do` true. Otherwise the nine columns of
    every row it will write are saved to `save_path` as JSON before the first statement, and each
    meeting is written in one transaction of one UPDATE, each row only while its `raw_text` still
    hashes as the plan read it and `minutes_reader` is still NULL; a meeting whose statement
    changes another count of rows than planned is rolled back whole and counted `refused`. A row
    already the same is not written. Returns `{"slug", "nothing_to_do", "save_path", "expect",
    "meetings", "counts"}`: one entry per meeting written or refused (`meeting_id`, `clip`,
    `planned`, `written`, `refused`, `changed`: the rows the refused statement found), and the
    totals `to_write`, `written`, `refused`, `same`, `meetings_written` and `meetings_refused`.
    """
    if plan.get("slug") != slug:
        raise ValueError(f"the plan was made for {plan.get('slug')!r}, not {slug!r}")
    meetings, same = passage_writes(plan)
    to_write = sum(len(votes) for _, votes in meetings)
    if expect != to_write:
        raise ValueError(f"expected {expect} votes to write where the plan holds {to_write}; nothing written")
    result = {"slug": slug, "nothing_to_do": not meetings, "save_path": None, "expect": expect, "meetings": [],
              "counts": {"to_write": to_write, "written": 0, "refused": 0, "same": same,
                         "meetings_written": 0, "meetings_refused": 0}}
    if not meetings:
        return result
    save_path = Path(save_path)
    _save_passage_rows(slug, meetings, save_path, expect)
    result["save_path"] = save_path
    for meeting, votes in meetings:
        done = _write_passages(meeting, votes)
        result["meetings"].append(done)
        result["counts"]["written"] += done["written"]
        result["counts"]["refused"] += done["refused"]
        result["counts"]["meetings_written"] += done["written"] > 0
        result["counts"]["meetings_refused"] += done["refused"] > 0
    return result
