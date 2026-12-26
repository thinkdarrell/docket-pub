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

Plan `birmingham-votes-end-at-their-own-tally`, M2.
"""

from __future__ import annotations

import re
from pathlib import Path

import psycopg2.extras

from docket.analysis.minutes_parser import (
    _AYES_LABEL_RE,
    _NAYS_LABEL_RE,
    PRE_VOTE_WINDOW,
    parse_minutes,
    votes_as_first_read,
)
from docket.db import db
from docket.services.vote_number_recovery import _city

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
