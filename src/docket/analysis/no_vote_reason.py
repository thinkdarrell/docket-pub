"""Why an agenda item has no vote, read from the agenda's and the minutes' own words: the rules that give an item
a value of `agenda_items.no_vote_reason`, pure, over one meeting's items and its two texts.

Plan `birmingham-vote-rematch`, M6; the rules are the ones its M5 measured
(`docs/research/2027-01-01-vote-links-finish/no-vote-diagnosis.md`), narrowed as decision `0184` says.
`read_meeting(items, wanted=..., above=..., agenda_text=..., minutes_text=...)` gives one `Reading` for each
item asked about: a value of `docket.models.no_vote.NO_VOTE_REASONS` with the document that states it and its
words, or no value and what the minutes hold of the item instead. It is asked only about items with no linked
vote; it opens no transaction and decides nothing about links.

An item's words `stand in` a stretch of the minutes when its `text` score there, by the passage matcher's own
`_scores` and `_weight` over the meeting's items, is at least `TEXT_FLOOR` (0.5), the matcher's rule for a
disposed item; rows of one printed number are read as one item (`_items`). The stretches are the roll calls'
(each unit of votes of `read_passages`, the consent agenda's own vote apart), and what lies between one
declaration and the next passage, cut at the clerk's heading lines; a cut whose heading says withdrawn,
deferred, referred or held over is a stretch of disposition. Ties between the best scores go to the consent
agenda's vote, then the disposition, then a roll call, then the rest.

The rules, in order; the first that fits decides.

1. An item with fewer than three words beyond its marker gets no value (`no_text`), a mark included.
2. The agenda's own mark on the item (`docket.models.no_vote.agenda_mark`): WITHDRAWN, DEFERRED, CARRIED OVER
   (the value `deferred`) and NO ACTION decide by themselves, whatever the minutes hold; TABLED is a value only
   through the guard below, since an item laid on the table is often picked up again the same day and adopted
   (clip 919, item 33 of 2015-09-22).
3. Where the minutes are not at hand nothing more is read (`no_minutes`), since the guard cannot be.
4. The stretch of disposition that holds the item's words better than any other stretch gives its value
   (`withdrawn`, `deferred`, `referred`, `held_over`), but for a consent item whose words stand in the consent
   agenda's vote, which that vote adopted.
5. An item that is no matter to adopt: one whose own text does not begin `A Resolution` or `An Ordinance`, and
   that stands under a heading where nothing is adopted (`communication`, `presentation`, `nomination`,
   `preliminary`), or is a hearing (`A public hearing ...`, `A public show cause hearing ...`: `hearing`), or a
   notice received (`Receiving ...`, or NOTICE in capitals at its head: `communication`). The heading is the
   one the agenda's text prints above the item (`item_sections`), else the nearest heading row stored above it
   (`headings_above`; `agenda_items.section` where a city fills it, which Birmingham does not). `A Resolution
   setting a public hearing` is a resolution and not a hearing. A resolution or an ordinance that happens to
   stand under PRESENTATIONS in the video player's list is a matter for a vote and gets nothing from its place:
   every such item of the development meetings was one (42 of 42, two whole annual budgets among them).

The guard over 2 (TABLED), 4 and 5: no value where a roll call's stretch holds the item's words, or where the
consent agenda's vote holds them at least as well as the stretches with no vote do. The minutes then hold a
vote that may be this item's, and a page that said there was none would contradict the city's own record
(clip 1135, item 7 of 2018-10-23, listed among the matters referred and adopted by roll call the same day).
`withheld` names the value so held back.

An item with no value says in `basis` what the minutes hold of it: `no_text`, `no_minutes`, `consent_vote` (its
words stand best in the consent agenda's vote: a vote was taken and the link is missing), `roll_call` (the same
of another vote), `elsewhere` (in a stretch with no vote and no heading of disposition) or `nowhere`. None of
these is a reason no vote was taken, and no caller may write one as such.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from docket.analysis.agenda_match import is_heading
from docket.analysis.agenda_parser import item_sections
from docket.analysis.vote_item_match import (
    _HEADING_RE,
    _WORD_RE,
    TEXT_FLOOR,
    _items,
    _row_text,
    _scores,
    _weight,
    _words,
    unit_text,
)
from docket.analysis.vote_passage import read_passages
from docket.models.no_vote import (
    AGENDA,
    COMMUNICATION,
    DEFERRED,
    HEARING,
    HELD_OVER,
    MINUTES,
    NOMINATION,
    PRELIMINARY,
    PRESENTATION,
    REFERRED,
    TABLED,
    WITHDRAWN,
    agenda_mark,
)

# What a value was read from.
BY_MARK = "agenda_mark"
BY_HEADING = "minutes_heading"
BY_SECTION = "agenda_section"
BY_FORM = "agenda_form"
# What an item with no value is instead.
NO_TEXT = "no_text"
NO_MINUTES = "no_minutes"
CONSENT_VOTE = "consent_vote"
ROLL_CALL = "roll_call"
ELSEWHERE = "elsewhere"
NOWHERE = "nowhere"
NO_VALUE = (NO_TEXT, NO_MINUTES, CONSENT_VOTE, ROLL_CALL, ELSEWHERE, NOWHERE)

MIN_WORDS = 3
WORDS_MAX = 200
NOTICE_WITHIN = 120

_MARKER_WORDS = frozenset({"item", "consent", "addendum", "addenum", "p", "ph"})
# What stands before an item's own text in a title that carries it: the marker, the printed number, a mark.
_BEFORE_OWN_TEXT_RE = re.compile(
    r"[\W\d_]*(?:\b(?:P|PH|ITEM|CONSENT|ADDENDUM|ADDENUM|WITHDRAWN?|TABLED|DEFERRED)\b[\W\d_]*)*", re.IGNORECASE)
_TO_ADOPT_RE = re.compile(r"An?\s+(?:Joint\s+)?(?:Resolution|Ordinance)\b", re.IGNORECASE)
_HEARING_RE = re.compile(r"A public (?:show cause )?hearing\b", re.IGNORECASE)
_RECEIVING_RE = re.compile(r"Receiving\b", re.IGNORECASE)
_NOTICE_RE = re.compile(r"\bNOTICE\b")
_SPACE_RE = re.compile(r"\s+")

# The heading a section or a stored heading row prints, in capitals and letters only, and the value of an item
# under it that is no matter to adopt; None for the sections whose business is adopted. The first that fits.
_SECTIONS = (
    (re.compile(r"CONSENT AGENDA|APPROVAL OF (?:THE )?CONSENT|FINAL PASSAGE|FIRST READING"), None),
    (re.compile(r"^COMMUNICATIONS? FROM|MAYOR S REPORT"), COMMUNICATION),
    (re.compile(r"^PRESENTATIONS?\b|PROCLAMATION"), PRESENTATION),
    (re.compile(r"NOMINATIONS? TO BOARDS|APPOINTMENTS? TO|ANNOUNCEMENT OF BOARDS"), NOMINATION),
    (re.compile(r"REQUESTS? FROM THE PUBLIC|^SPEAKERS"), PRESENTATION),
    (re.compile(r"^ROLL CALL|^INVOCATION|^PLEDGE|MINUTES NOT READY|STATEMENT OF CONDUCT|SUSPEND THE RULES|"
                r"APPROVAL OF (?:CITY COUNCIL |THE )?MINUTES"), PRELIMINARY),
)


@dataclass(frozen=True)
class Reading:
    """What the agenda and the minutes say of one item that has no vote linked to it."""

    reason: str | None             # a value of NO_VOTE_REASONS, or None
    source: str | None             # of a value, the document that states it: AGENDA or MINUTES
    basis: str                     # of a value, what it was read from (BY_*); else a value of NO_VALUE
    words: str                     # of a value, the document's own words that state it
    withheld: str | None = None    # the value a rule gave and the guard held back


def _clean(text: str | None, limit: int = WORDS_MAX) -> str:
    return _SPACE_RE.sub(" ", text or "").strip()[:limit].rstrip()


def _own_text(row: Mapping) -> str:
    """The item's text without its marker, its printed number and the mark the agenda prints beside them."""
    text = _row_text(row)
    return text[_BEFORE_OWN_TEXT_RE.match(text).end():]


def _section_value(heading: str | None) -> str | None:
    """The value of an item that is no matter to adopt and stands under `heading`; None for every other heading."""
    line = (heading or "").split("\n", 1)[0]
    normalised = " ".join(re.sub(r"[^A-Za-z ]+", " ", line).upper().split())
    for pattern, value in _SECTIONS:
        if pattern.search(normalised):
            return value
    return None


def headings_above(rows: Sequence[Mapping]) -> dict[int, str | None]:
    """Of each of a meeting's rows that is not a heading, its `section`, else the title of the nearest heading row
    stored above it. `rows` are all the meeting's rows of `agenda_items`, in id order."""
    above: dict[int, str | None] = {}
    last = None
    for row in rows:
        if is_heading(row):
            last = row["title"]
        else:
            above[row["id"]] = row["section"] or last
    return above


def _disposition(heading: str) -> str | None:
    """The value a heading line of the minutes gives the matters under it, or None."""
    upper = heading.upper()
    for word, value in (("WITHDRAWN", WITHDRAWN), ("HELD OVER", HELD_OVER), ("DEFERRED", DEFERRED), ("REFERRED", REFERRED)):
        if word in upper:
            return value
    return None


class _Minutes:
    """The minutes of one meeting cut into stretches, each with every item's score in it."""

    def __init__(self, text: str, item_words: Sequence[set[str]], weight: Mapping[str, float]):
        self._weight = weight
        self.consent: list[list[float]] = []
        self.roll_calls: list[list[float]] = []
        self.disposing: list[tuple[str, str, str, list[float]]] = []   # the value, the heading, the matters, the scores
        self.rest: list[list[float]] = []

        def scores(body: str) -> list[float]:
            return _scores(_words(body), item_words, weight)

        passages = read_passages(text)
        indexes = {passage.index for passage in passages}
        for passage in passages:
            # A vote that belongs to another's document is read with the vote that opened it; one whose role
            # no rule could tell stands alone. A procedural vote (the minutes, an adjournment) is no item's.
            member = passage.unit in indexes and passage.unit != passage.index and passage.role != "unknown"
            if not member and passage.role != "procedural":
                stretches = self.consent if passage.role == "consent_block" else self.roll_calls
                stretches.append(scores(unit_text(passages, text, passage.index)))

        # What lies before the first passage, between one declaration and the next passage, and after the last.
        edges = [0, *(edge for passage in passages for edge in (passage.start, passage.declared_end)), len(text)]
        for start, end in zip(edges[::2], edges[1::2]):
            stretch = text[start:end]
            headings = list(_HEADING_RE.finditer(stretch))
            self.rest.append(scores(stretch[:headings[0].start()] if headings else stretch))
            for heading, following in zip(headings, [*headings[1:], None]):
                body = stretch[heading.end():following.start() if following else len(stretch)]
                value = _disposition(heading.group(0))
                if value is None:
                    self.rest.append(scores(body))
                else:
                    self.disposing.append((value, heading.group(0), body, scores(body)))

    def of(self, place: int) -> tuple[float, float, float, float]:
        """An item's best score in the consent agenda's vote, in a stretch of disposition, in a roll call, and in the rest."""
        disposing = [scores for _value, _heading, _body, scores in self.disposing]
        return tuple(max((scores[place] for scores in stretches), default=0.0)
                     for stretches in (self.consent, disposing, self.roll_calls, self.rest))

    def disposed(self, place: int, words: set[str]) -> tuple[str, str]:
        """The value of the stretch of disposition that holds the item best (of two alike, the later), and the
        clerk's words: its heading, and the line under it that holds most of the item's."""
        value, heading, body, _all = max(reversed(self.disposing), key=lambda entry: entry[3][place])
        best, held = "", 0.0
        for line in body.split("\n"):
            share = sum(self._weight.get(word, 1.0) for word in set(_WORD_RE.findall(line.lower())) & words)
            if share > held:
                best, held = line, share
        return value, _clean(f"{_clean(heading, 80)} | {_clean(best)}")


def read_meeting(items: Sequence[Mapping], *, wanted: Collection[int], above: Mapping[int, str | None],
                 agenda_text: str | None, minutes_text: str | None) -> dict[int, Reading]:
    """One `Reading` per item id of `wanted`, by the rules of the module's docstring.

    `items` are the meeting's rows that are no heading in the shape `propose_links` takes (the service's
    `items_of`), all of them, since an item's words are weighed over the meeting's; `above` is
    `headings_above` of the meeting's rows; the two texts are the meeting's agenda and minutes, or None.
    """
    if not wanted:
        return {}
    agenda = _items(items)
    place_of = {row_id: item.place for item in agenda for row_id in item.ids}
    item_words = [_words(item.text) for item in agenda]
    sections = item_sections(agenda_text) if agenda_text else {}
    minutes = None if minutes_text is None else _Minutes(minutes_text, item_words, _weight(item_words))
    readings = {}
    for row in items:
        if row["item_id"] in wanted:
            place = place_of[row["item_id"]]
            section = sections.get(row["printed_number"])
            readings[row["item_id"]] = _read(row, agenda[place].consent, section or above.get(row["item_id"]),
                                             minutes, place, item_words[place])
    return readings


def _read(row: Mapping, consent: bool, heading: str | None, minutes: _Minutes | None, place: int,
          words: set[str]) -> Reading:
    beyond = [word for word in _words(_row_text(row)) if word not in _MARKER_WORDS and not word.isdigit()]
    if len(beyond) < MIN_WORDS:
        return Reading(None, None, NO_TEXT, "")
    mark = agenda_mark(row.get("title"), row.get("description"))
    if mark is not None and mark[0] != TABLED:
        return Reading(mark[0], AGENDA, BY_MARK, _clean(mark[1]))
    if minutes is None:
        return Reading(None, None, NO_MINUTES, "")

    in_consent, in_disposition, in_roll_call, in_rest = minutes.of(place)
    standing = [(score, -order, name) for order, (score, name) in enumerate(
        ((in_consent, CONSENT_VOTE), (in_disposition, BY_HEADING), (in_roll_call, ROLL_CALL), (in_rest, ELSEWHERE)))
        if score >= TEXT_FLOOR]
    best = max(standing)[2] if standing else NOWHERE
    if consent and in_consent >= TEXT_FLOOR:
        best = CONSENT_VOTE

    given = None
    own = _own_text(row)
    if mark is not None:
        given = Reading(TABLED, AGENDA, BY_MARK, _clean(mark[1]))
    elif best == BY_HEADING:
        value, quoted = minutes.disposed(place, words)
        given = Reading(value, MINUTES, BY_HEADING, quoted)
    elif not _TO_ADOPT_RE.match(own):
        if (value := _section_value(heading)) is not None:
            given = Reading(value, AGENDA, BY_SECTION, _clean(f"under {_clean(heading, 80)}: {own}"))
        elif _HEARING_RE.match(own):
            given = Reading(HEARING, AGENDA, BY_FORM, _clean(own))
        elif _RECEIVING_RE.match(own) or _NOTICE_RE.search(own[:NOTICE_WITHIN]):
            given = Reading(COMMUNICATION, AGENDA, BY_FORM, _clean(own))
    basis = ELSEWHERE if best == BY_HEADING else best
    if given is None:
        return Reading(None, None, basis, "")
    if in_roll_call >= TEXT_FLOOR or (in_consent >= TEXT_FLOOR and in_consent >= max(in_disposition, in_rest)):
        return Reading(None, None, ROLL_CALL if in_roll_call >= TEXT_FLOOR else CONSENT_VOTE, "", withheld=given.reason)
    return given
