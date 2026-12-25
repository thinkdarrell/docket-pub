"""Read a resolution or ordinance number from the text of a minutes vote.

Two rules live here.

The rule ingest uses (`own_passage`, `own_number`, `cited_numbers`): a vote's
number is the one on its own heading line, `RESOLUTION NO. 1970-25` alone on
its line, between the tally before and the vote's own tally. A number in
running text ("that Resolution No. 970-25 ... be amended") is one the vote
cites, not the vote's own. `analysis/minutes_parser.py` reads the own number
at ingest, `analysis/vote_matcher.py` tries the own number and then the cited
ones, and `services/vote_numbers.py` corrects stored votes by the same rule.

Three more functions serve a caller that holds a stored `raw_text`, which runs
200 characters past the vote and so may hold the tally of the vote after it.
`own_text` cuts such a text before that later tally, by the context stored
with the vote, and is what such a caller applies before `own_passage`;
`after_own_tally` gives what the text holds from the vote's own tally on; and
`heading_numbers` gives every number a passage's heading lines print, where
`own_number` gives only the last.

The old rule (`extract_resolution_number`): the rightmost number before any
tally marker. Nothing in ingest calls it; `scripts/spikes/lineage/link.py`
imports its pattern and its tally cut.
"""

from __future__ import annotations

import re

_VOTE_RES_RE = re.compile(
    r"\b(?:RESOLUTION|ORDINANCE)\s+(?:NO\.?\s*)?"
    r"(?P<num>(?:R|O)?-?\d{1,5}(?:[-/]\d{2,4})?)\b",
    re.IGNORECASE,
)

_TALLY_MARKERS = (
    "the vote was as follows",
    "upon the roll being called",
    "ayes:",
    "yeas:",
    "roll call:",
    "roll being called",
)


def _truncate_at_tally(text: str) -> str:
    """Return the substring of `text` ending at the earliest tally marker.

    If no marker is present, return the full text.
    """
    lowered = text.lower()
    earliest = len(text)
    for marker in _TALLY_MARKERS:
        idx = lowered.find(marker)
        if idx != -1 and idx < earliest:
            earliest = idx
    return text[:earliest]


def extract_resolution_number(text: str | None) -> str | None:
    """Return the rightmost RESOLUTION/ORDINANCE number before the tally, or None.

    This is the old rule: it gives the number a vote's text cites last, which
    is the vote's own only when nothing is cited after the heading. Nothing in
    ingest calls it; use `own_number`.
    """
    if not text:
        return None
    pre_tally = _truncate_at_tally(text)
    matches = list(_VOTE_RES_RE.finditer(pre_tally))
    if not matches:
        return None
    return matches[-1].group("num")


# --- The vote's own passage ---------------------------------------------------

# A tally is the word the parser's vote patterns read (`Ayes:` or `Aye:`),
# wherever on its line it stands: most begin a line, and one that follows its
# preamble on the same line ends the motion before all the same.
_TALLY_RE = re.compile(r"\bAyes?:", re.IGNORECASE)
_NAYS_LINE_RE = re.compile(r"\bNays?:[^\n]*", re.IGNORECASE)

# The number as the clerk writes it: digits and hyphens that begin with a digit
# and do not end with a hyphen, and at most one letter after, with or without a
# hyphen before it (`1970-25`, `2091-G`, `78-25A`).
_NUMBER = r"\d(?:[\d-]*\d)?(?:-?[A-Za-z])?"

# A heading line and nothing else. `NO.` may be written twice; after the number
# the line may hold only a note in brackets or the words `Adopted as amended`.
# `RESOLUTION NO. 2354-` and `RESOLUTION NO. ______` carry no number.
_HEADING_RE = re.compile(
    r"^[ \t]*(?:RESOLUTION|ORDINANCE)[ \t]+NO\.(?:[ \t]*NO\.)?[ \t]*"
    rf"(?P<num>{_NUMBER})"
    r"[ \t]*(?:\([^()\n]*\)|Adopted[ \t]+as[ \t]+amended)?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)

# A number in running text, where a line break may fall inside the citation.
# The number must end there: `285-` and `970-250` read as `970-25` are not taken.
_CITED_RE = re.compile(
    rf"\b(?:RESOLUTION|ORDINANCE)\s+(?:NO\.?\s*)?(?P<num>{_NUMBER})(?![A-Za-z0-9-])",
    re.IGNORECASE,
)


def tally_count(text: str | None) -> int:
    """How many tallies the text holds."""
    return len(_TALLY_RE.findall(text or ""))


def own_passage(text: str | None) -> str:
    """Return the stretch of a vote's text that is the vote's own.

    The vote's own tally is the last one in the text it is given, which is so
    for the minutes cut at the end of the vote, and for a stored `raw_text`
    once `own_text` has cut it: the stored window ends 200 characters after
    the vote's block and can hold the tally of the vote that follows, so a
    caller holding a stored text cuts it with `own_text` first. The passage
    runs from the end of
    the tally before it (the end of that tally's `Nays:` line when it has one),
    or from the start of the text when there is none, to the start of the own
    tally. A text with no tally has no passage.
    """
    if not text:
        return ""
    tallies = list(_TALLY_RE.finditer(text))
    if not tallies:
        return ""
    own_start = tallies[-1].start()
    start = 0
    if len(tallies) > 1:
        previous = tallies[-2]
        line_end = text.find("\n", previous.end(), own_start)
        start = own_start if line_end == -1 else line_end
        nays = _NAYS_LINE_RE.search(text, previous.end(), own_start)
        if nays:
            start = nays.end()
    return text[start:own_start]


def own_number(text: str | None) -> str | None:
    """Return the number on the last heading line of the vote's own passage, or None."""
    headings = list(_HEADING_RE.finditer(own_passage(text)))
    if not headings:
        return None
    return headings[-1].group("num")


def heading_numbers(passage: str | None) -> list[str]:
    """Return the numbers on the heading lines of a passage, each once, in the order they first appear."""
    numbers: list[str] = []
    for match in _HEADING_RE.finditer(passage or ""):
        if match.group("num") not in numbers:
            numbers.append(match.group("num"))
    return numbers


def _tallies_after_context(raw_text: str | None, context: str | None) -> list[re.Match] | None:
    """The tallies that start at or after the end of the last occurrence of `context`.

    None when there is no text, no context, or the context is not in the text.
    """
    if not raw_text or not context:
        return None
    at = raw_text.rfind(context)
    if at < 0:
        return None
    end = at + len(context)
    return [match for match in _TALLY_RE.finditer(raw_text) if match.start() >= end]


def own_text(raw_text: str | None, context: str | None) -> str:
    """Return a stored vote's own text: `raw_text` up to the next tally after the vote's own.

    `context` is what ingest stores beside the text (`votes.match_context`,
    the last characters before the vote's block), so the vote's own tally is
    the first tally at or after the end of its last occurrence. When a second
    tally follows, it is the next vote's, and the text is cut where it
    starts. Otherwise, and when the context is None, empty or not in the
    text, the text is returned whole (the empty string for None).
    """
    tallies = _tallies_after_context(raw_text, context)
    if tallies is None or len(tallies) < 2:
        return raw_text or ""
    return raw_text[:tallies[1].start()]


def after_own_tally(raw_text: str | None, context: str | None) -> str:
    """Return a stored vote's text from the start of its own tally to the end.

    The own tally is found as in `own_text`. The empty string when the
    context is missing or not in the text, or no tally follows it.
    """
    tallies = _tallies_after_context(raw_text, context)
    if not tallies:
        return ""
    return raw_text[tallies[0].start():]


def cited_numbers(text: str | None) -> list[str]:
    """Return the numbers the vote's own passage cites, last first, without duplicates.

    A heading line is not a citation, whichever heading of the passage it is,
    and the vote's own number cited again in the text is left out.
    """
    passage = own_passage(text)
    headings = [m.span() for m in _HEADING_RE.finditer(passage)]
    own = own_number(text)
    cited: list[str] = []
    for match in reversed(list(_CITED_RE.finditer(passage))):
        number = match.group("num")
        if any(start <= match.start() < end for start, end in headings):
            continue
        if number == own or number in cited:
            continue
        cited.append(number)
    return cited
