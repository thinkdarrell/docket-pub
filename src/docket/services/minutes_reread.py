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

Plan `birmingham-votes-end-at-their-own-tally`, M2 and M3.
"""

from __future__ import annotations

import re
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
from docket.analysis.vote_resolution_extractor import heading_numbers, own_passage
from docket.db import db
from docket.services.member_votes import load_roster_index
from docket.services.vote_number_recovery import (
    MIN_DELAY,
    MOTION_LENGTH,
    NO_MINUTES_LINK,
    NOT_FETCHED,
    NOT_READ,
    SKIP_NO_LINK,
    WITHHELD,
    _city,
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


def _meetings_to_read(slug: str, clips: list[str] | None) -> tuple[dict, list[dict]]:
    """The city's row, and the meetings named by `clips` or, with none named, those `detect` names.

    In the order of their dates. Raises `ValueError` for an unknown city and
    for a clip the city holds no meeting for.
    """
    detected = None if clips else sorted({vote["meeting_id"] for vote in detect(slug)["votes"]})
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        city = _city(cur, slug)
        if clips:
            named = [str(clip) for clip in clips]
            cur.execute(
                f"""SELECT {_MEETING_COLUMNS}
                      FROM meetings
                     WHERE municipality_id = %s AND external_id = ANY(%s)
                     ORDER BY meeting_date, id""",
                (city["id"], named),
            )
            meetings = cur.fetchall()
            held = {meeting["external_id"] for meeting in meetings}
            missing = [clip for clip in named if clip not in held]
            if missing:
                raise ValueError(f"no meeting of {slug!r} with clip {', '.join(missing)}")
        else:
            cur.execute(
                f"""SELECT {_MEETING_COLUMNS}
                      FROM meetings
                     WHERE id = ANY(%s)
                     ORDER BY meeting_date, id""",
                (detected,),
            )
            meetings = cur.fetchall()
    return city, meetings


def fetch(slug: str, cache_dir: Path, clips: list[str] | None = None, *,
          delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]:
    """Keep in `cache_dir` the minutes text of the meetings named, or of the detected ones when none is named.

    One `{"clip", "meeting_date", "status", "reason"}` per meeting in date
    order, as `fetch_meeting_texts` of the recovery gives them: a meeting
    whose text is cached is not asked for, one recorded as skipped is asked
    for again only with `retry_skipped`, and the requests are never less
    than `MIN_DELAY` seconds apart. The database is read and closed before
    the first request; nothing is written to it.
    """
    city, meetings = _meetings_to_read(slug, clips)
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

NO_HEADING = "no heading in its passage"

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
}
_COUNT_OF_NUMBER = {
    "kept": "number_kept",
    "changed": "number_changed",
    "set to NULL": "number_set_to_null",
    "set from NULL": "number_set_from_null",
    "withheld": "number_withheld",
}
_WRITTEN_KINDS = (TALLY_CORRECTED, COUNT_CORRECTED, TEXT_CORRECTED, NEW)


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
        "number_old": row["resolution_number"] if row else None,
        "number_new": None,
        "number_change": None,
        "number_note": None,
        "headings": None,
        "members": None,
        "unresolved": [],
        "absent_unresolved": [],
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


def plan_reread(slug: str, cache_dir: Path, clips: list[str] | None = None,
                withheld: dict[int, str] | None = None) -> dict:
    """Say, for each stored vote of the meetings read, how it stands against the votes its minutes print.

    The meetings are those `clips` names or, with none named, those `detect`
    names. Returns `{"slug", "meetings", "counts"}`. A meeting has
    `meeting_id`, `clip`, `meeting_date`, `state`, `write`, `stored_votes`
    and `votes`. The state is `minutes read`; `not written, a stored vote
    was not found`; or, as in the recovery, `no minutes link` or `minutes
    not read` (a skip file in the cache) or `minutes not fetched` (no text
    in it), and such a meeting holds no vote. `write` is true for a meeting
    read with every stored row found.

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
    person to read `tally_text`, `motion` and `spanned`.

    `counts` holds the totals of every meeting read, a meeting not written
    included. Nothing is written, to the database or to the cache.
    """
    withheld = withheld or {}
    cache_dir = Path(cache_dir)
    city, meetings = _meetings_to_read(slug, clips)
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
        "stored_votes", "unchanged", "tally_corrected", "count_corrected", "text_corrected", "new",
        "left_alone", "no_nays_of_its_own", "already_stored", "not_found",
        "not_stored", "meetings_not_written",
        "number_kept", "number_changed", "number_set_to_null", "number_set_from_null", "number_withheld",
    ), 0)
    planned: list[dict] = []
    for meeting in meetings:
        clip = meeting["external_id"]
        entry = {"meeting_id": meeting["id"], "clip": clip, "meeting_date": meeting["meeting_date"],
                 "state": None, "write": False, "stored_votes": 0, "votes": []}
        planned.append(entry)
        text_path, skip_path = _text_path(cache_dir, clip), _skip_path(cache_dir, clip)
        if skip_path.exists():
            entry["state"] = NO_MINUTES_LINK if skip_path.read_text().strip() == SKIP_NO_LINK else NOT_READ
        elif not text_path.exists():
            entry["state"] = NOT_FETCHED
        else:
            rows = stored.get(meeting["id"], [])
            text = text_path.read_bytes().decode("utf-8")
            entry["votes"], entry["write"] = _plan_meeting(meeting, rows, text, roster, withheld)
            entry["state"] = MINUTES_READ if entry["write"] else NOT_WRITTEN
            entry["stored_votes"] = len(rows)

    for meeting in planned:
        counts["meetings"] += 1
        counts[_COUNT_OF_STATE[meeting["state"]]] += 1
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
    return {"slug": slug, "meetings": planned, "counts": counts}


def planned_writes(plan: dict) -> list[dict]:
    """The votes of a plan that a write would touch: the corrected and the new votes of the meetings to write.

    In the plan's order. A meeting with a stored vote not found gives none,
    and neither does a vote left alone or one outside any stored block.
    """
    return [vote for meeting in plan["meetings"] if meeting["write"]
            for vote in meeting["votes"] if vote["kind"] in _WRITTEN_KINDS]
