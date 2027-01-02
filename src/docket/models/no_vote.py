"""Why no vote is linked to an agenda item, where the city's own words say it: the values of
`agenda_items.no_vote_reason`, the marks the clerk prints on an item, and the one line the item page prints.

`NO_VOTE_REASONS` is the vocabulary of the column (migration 056 states it again in its CHECK, and a test
holds the two together). A value is written only by the operator's `scripts/mark_no_vote_items.py`
(`docket.services.no_vote_items`), by the rules of `docket.analysis.no_vote_reason`, and never because a
vote was not found.

`agenda_mark(title, description)` reads the clerk's mark on the item itself, which the agenda prints beside
the item's number: WITHDRAWN (or WITHDRAW), TABLED, DEFERRED or CARRIED OVER (both the value `deferred`), and
NO ACTION. A mark is read in any case in the title's first line before the item's own text begins (`A
Resolution`, `An Ordinance`, `Receiving`, `A public ...`), and WITHDRAWN also in capitals anywhere in the
title or the description, as the agenda PDF prints it at an item's foot. The history `(Deferred from April 3
to April 10)` is no mark, since the item is on this agenda; nor is TABLED beside AFTER, which is an item
taken up again. Returns the value and the words that print it (the title's first line, or what stands around a
WITHDRAWN at an item's foot), or None.

`no_vote_line(reason, title, description)` is what the item page prints for an item with a value and no vote:
one sentence, and which of the meeting's two documents says it, `agenda` or `minutes`, so that the page links
that one. The column holds the value and not the document, so the document is told from the value and the
item's own words: `referred` and `held_over` are the minutes' alone; `withdrawn` and `deferred` are the
agenda's where the item carries the agenda's mark and the minutes' otherwise; every other value is the
agenda's. The sentence says "no vote was taken" only where the document takes the item off the table
(withdrawn, no action); a matter deferred, referred, held over or tabled is often moved and seconded with no
roll call, so there it says no roll call is recorded; and for an item that is not a matter to adopt, that no
vote is recorded. Plan `birmingham-vote-rematch`, M6; decision `0184`.
"""

from __future__ import annotations

import re
from typing import NamedTuple

WITHDRAWN = "withdrawn"
DEFERRED = "deferred"
REFERRED = "referred"
COMMUNICATION = "communication"
PRESENTATION = "presentation"
HEARING = "hearing"
TABLED = "tabled"
HELD_OVER = "held_over"
PRELIMINARY = "preliminary"
NOMINATION = "nomination"
NO_ACTION = "no_action"
NO_VOTE_REASONS = (WITHDRAWN, DEFERRED, REFERRED, COMMUNICATION, PRESENTATION, HEARING, TABLED, HELD_OVER,
                   PRELIMINARY, NOMINATION, NO_ACTION)

AGENDA = "agenda"
MINUTES = "minutes"

# Where the item's own text begins in a title that carries it after the marker.
_OWN_TEXT_RE = re.compile(r"\b(?:An?\s+(?:Resolution|Ordinance|public)|Receiving|Receipt)\b", re.IGNORECASE)
_WITHDRAWN_RE = re.compile(r"\bWITHDRAWN?\b", re.IGNORECASE)
_WITHDRAWN_CAPITALS_RE = re.compile(r"\bWITHDRAWN\b")
_TABLED_RE = re.compile(r"\bTABLED\b", re.IGNORECASE)
_AFTER_RE = re.compile(r"\bAFTER\b", re.IGNORECASE)
_DEFERRED_RE = re.compile(r"(?<!\()\bDEFERRED\b(?!\s+(?:FROM|TO|\d))|\bCARRIED OVER\b", re.IGNORECASE)
_NO_ACTION_RE = re.compile(r"\bNO ACTION\b", re.IGNORECASE)


def agenda_mark(title: str | None, description: str | None) -> tuple[str, str] | None:
    """The value the agenda's own mark on an item gives, and the words that print it; None for no mark."""
    line = (title or "").split("\n", 1)[0]
    own = _OWN_TEXT_RE.search(line)
    mark = line[:own.start()] if own else line
    if _WITHDRAWN_RE.search(mark):
        return WITHDRAWN, line
    for text in (title or "", description or ""):
        found = _WITHDRAWN_CAPITALS_RE.search(text)
        if found:
            return WITHDRAWN, text[max(0, found.start() - 100):found.end() + 60]
    if _TABLED_RE.search(mark) and not _AFTER_RE.search(mark):
        return TABLED, line
    if _DEFERRED_RE.search(mark):
        return DEFERRED, line
    if _NO_ACTION_RE.search(mark):
        return NO_ACTION, line
    return None


class NoVoteLine(NamedTuple):
    sentence: str
    source: str        # AGENDA or MINUTES: which of the meeting's documents says it, and so which one the page links


_NO_ROLL_CALL = "No roll call is recorded on this item: "
_NO_VOTE = "No vote is recorded on this item: "
SENTENCES = {
    (WITHDRAWN, AGENDA): "No vote was taken: the agenda marks this item withdrawn.",
    (WITHDRAWN, MINUTES): "No vote was taken: the minutes list this item among the matters withdrawn.",
    (DEFERRED, AGENDA): _NO_ROLL_CALL + "the agenda marks it deferred.",
    (DEFERRED, MINUTES): _NO_ROLL_CALL + "the minutes list it among the matters deferred.",
    (REFERRED, MINUTES): _NO_ROLL_CALL + "the minutes list it among the matters referred.",
    (HELD_OVER, MINUTES): _NO_ROLL_CALL + "the minutes list it among the matters held over.",
    (TABLED, AGENDA): _NO_ROLL_CALL + "the agenda marks it tabled.",
    (NO_ACTION, AGENDA): "No vote was taken: the agenda marks this item no action.",
    (COMMUNICATION, AGENDA): _NO_VOTE + "the agenda lists it as a communication to the council.",
    (PRESENTATION, AGENDA): _NO_VOTE + "the agenda lists it among the presentations and requests from the public.",
    (HEARING, AGENDA): _NO_VOTE + "the agenda lists it as a public hearing.",
    (NOMINATION, AGENDA): _NO_VOTE + "the agenda lists it among the nominations to boards and agencies.",
    (PRELIMINARY, AGENDA): _NO_VOTE + "the agenda lists it among the meeting's opening business.",
}


def no_vote_line(reason: str | None, title: str | None, description: str | None) -> NoVoteLine | None:
    """The item page's sentence for a `no_vote_reason` and the document it is read from; None for no value, or
    for one this module does not name."""
    if reason in (REFERRED, HELD_OVER):
        source = MINUTES
    elif reason in (WITHDRAWN, DEFERRED):
        mark = agenda_mark(title, description)
        source = AGENDA if mark is not None and mark[0] == reason else MINUTES
    else:
        source = AGENDA
    sentence = SENTENCES.get((reason, source))
    return None if sentence is None else NoVoteLine(sentence, source)
