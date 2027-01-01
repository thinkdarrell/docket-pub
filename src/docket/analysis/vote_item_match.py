"""Set each vote's own passage of Birmingham's minutes against the full text of its meeting's agenda items.

`propose_links(passages, text, items)` takes the `VotePassage` list `read_passages` gives for
one meeting's minutes, that minutes text, and the meeting's item lines (the lines of the
pilot's item files: `item_id`, `printed_number`, `marker`, `is_consent`, `title`,
`description`, `position`), and returns one `Proposal` for each passage, in order: a link to
an item with the method that found it, no item, or unlinked with the reason. Pure: no
database, no network, and it writes nothing. It is a pilot's tool (plan
`birmingham-vote-linking-pilot-rematch`, M5; the rule for like items of one series, the
three refusals of a link by words alone and the consent items the minutes dispose of otherwise
are of plan `birmingham-vote-linking-fixes`, M2, M3 and M4, and the refusal of a link whose
token stands after the vote of its M8); nothing in the daily path calls it, and the daily
matcher (`docket.analysis.vote_matcher`) is not changed by it.

Beside its decision, each `Proposal` reports the unit's candidates (plan `birmingham-vote-rematch`,
M1): the `CANDIDATES` best-scoring items by the `text` rule below, in the rule's order, each a
`Candidate` with the item's id (the first row of its merge group), its printed number, its score and
its lead, which is its score less the next item's (less nothing for the last item of the agenda,
as the rule reads a second that is not there). They are read from the ranking `propose_links`
builds for the rule and decide nothing: the rules, thresholds and refusals of this module are
those decision `0175` pinned, unchanged. Every vote of a unit the rule scored carries the unit's
candidates, a vote of role `unknown` in such a unit included; a procedural vote (the reader gives
it no unit), the consent agenda's vote and a vote of a unit that was not scored (no unit, no
items, a unit of one vote of role `unknown`) carry none. `candidates_for(passages, text, items,
unit)` gives the same list for any unit, for the sheets a reader rules from.

What is matched is the unit, not the vote. A unit is the votes that name one opening vote as
their `unit`: a motion for unanimous consent and the adoption after it, an amendment, a
deferral, a reconsideration of one document. Every vote of a unit gets the unit's item, but
for a vote declared before the token that named the item (`token_after_vote`, below). The
unit's text (`unit_text`) is the minutes' own words for its votes, joined in the minutes'
order: of each vote, from where its passage starts to the end of its declaration. The
passage of a vote that opens a document starts at the line that introduces it, so what the
minutes print between the declaration before and that line is left out: there the clerk
records what was done with no roll call (an item laid on the table, a communication read),
which is of other items. The passage of any other vote starts where the vote before
stopped. It is never the 400-character caption, and the item's side is its whole text, never
its title's first line.

The rules, in the order they are applied.

A vote whose role is `procedural` takes no item: `no_item`, reason `procedural`. A motion
that only governs how the meeting is run is no part of a document's history (the operator's
line of 2026-12-28).

A vote whose role is `unknown` is `unlinked`, reason `role_unknown`, whatever unit the
reader gives it: the reader leaves a floor motion it does not know `unknown` and in the unit
of the document under debate. Its stretch is left out of its unit's text, unless it is the
unit's opening vote, whose stretch holds the document; the other votes of the unit are
matched as if it were not there.

Any other vote with no unit is `unlinked`, reason `no_unit`. With no item that is not a
heading, every other vote is `unlinked`, reason `no_items`.

An item is the rows of one printed number (a merge group): its text is the rows' texts
joined, its id the first row's in agenda order, and the other rows are named beside it. A
row's text is its description, or its title when it has none. A heading
(`docket.analysis.agenda_match.is_heading`) is no item. An item is a consent item when one
of its rows says so either way: its marker prints `CONSENT`, or its `is_consent` is true (a
row the agenda marks `made part of the consent` in its title has the second and not the
first). An item is withdrawn when the title or the text of one of its rows prints `WITHDRAWN`
in capitals, the agenda's own mark beside the marker (`CONSENT ITEM 27. WITHDRAWN`); the
minutes list such an item at their foot under `The following items were withdrawn:`.

A unit whose opening vote is the consent agenda's (`consent_block`) is left to the end. Every
other unit is tried against every item of the meeting by four methods in turn, and the first
that names exactly one item gives the link:

- `amount`: a dollar amount with cents (`$12,345.67`) of the unit's text that stands in
  exactly one item names that item, when the unit holds the item's words: its `text` score
  is at least `TEXT_FLOOR`, or no other item's is higher. A round amount (`$5,000.00`) can
  stand in one item of the agenda and in a document that is not that item's; and the notice
  of an emergency can be held better than the contract the amount stands in. Where the
  unit's amounts so name two or more items, the one whose amount stands last in the unit's
  text is taken: matters referred with no roll call are printed before the one the roll was
  called on;
- `case_number`: a planning or zoning case number (`ZAC2016-00012`, `SUB2010-00031`)
  likewise;
- `cited_number`: a resolution or ordinance number the unit's text cites (`Resolution No.
  1178-08`) that exactly one item cites, the heading numbers of the unit's own votes apart:
  the agenda prints no item's own number, so a unit's own number names nothing;
- `text`: each item is scored by the share of its words the unit's text holds, a word
  weighing one over the count of the meeting's items that hold it; the highest names its
  item when its score is at least `TEXT_FLOOR` and leads the second by at least `TEXT_LEAD`.
  A withdrawn item has no score here: it is named by no words, is no second, and is not
  among the items order chooses from. A token may still name it (an item withdrawn from the
  consent agenda and adopted by itself later in the meeting).

Where `text` leaves two or more items (those with a score of at least the floor and within
the lead of the highest: the near items) and no token named one, the unit may be of a series
of like items (nine quit deeds that differ by an account number, the budgets of sixteen
funds), and the words in which the near items differ may tell which: `text+series`. The
common words are the words every near item's text holds; an item's telling words are its
words less the common words. If a near item has no telling word (two items of one text, an
item whose every word another holds) the texts cannot be told apart and nothing is taken.
Otherwise each near item's share is the fraction of its telling words that the unit's text
holds, and the item with the highest share is taken when that share is at least
`SERIES_SHARE` and exceeds every other near item's by at least `SERIES_LEAD`; the evidence is
the two highest shares. So a document that names every member of its series (a capital
budget that lists the other funds) is given none of them, and neither is one that names
none. The words are unweighted and are the unit's whole text, not its caption.

Where a method names two or more items (for `text`: the near items) and the series rule took
none, agenda order may choose among them, after every unit has been tried: when exactly one
of them stands, in the agenda, between the item of the nearest unit before it in the minutes
that has one and the item of the nearest unit after, that item is taken and the method is
named with `+order`. A unit at either end of the minutes has no two neighbours and gets
nothing from order. A neighbour is a unit a token or `text` alone gave its item: a unit
placed by order or by the series rule is none. A unit no method names an item for is
`unlinked`: `two_or_more` when some method named several, else `no_candidate`.

A link by words alone (`text`, `text+order`, `text+series`) is not proposed when one of the
refusals named in `REFUSALS` takes it; they are asked in this order, and the unit is then
`unlinked` with the refusal's name as its reason and, as its evidence, the item and what
showed it. A link a token made is never refused by these.

- `thin_text`: the score of the item the link is to is under `THIN_SCORE` and the unit's text
  holds fewer than `THIN_PAIRS` of the item's own pairs. A pair is two words side by side in a
  text, the words as `text` cuts them; an item's own pairs are those of its text that stand in
  no other item of the meeting, withdrawn or not. A resolution from the floor shares the
  clerk's stock words with some item (`resolution no`, `city clerk`, `adopted by`) and no
  phrase of its own;
- `kind_differs`: the first `RESOLUTION NO.` or `ORDINANCE NO.` within the first 400
  characters of the unit's text is the one and the item's text opens, within its first 200
  characters, `An Ordinance` or `A Resolution`, the other. Where either side shows no kind it
  says nothing. It is built and is not in `REFUSALS`: the agenda calls a resolution what the
  minutes adopt as an ordinance, and on the pilot's years the rule took one such right link
  and no link not right that `thin_text` had left;
- `series_differs`: the unit's text and the item's text each print a designation of a series
  (`Series`, a year, a hyphen or none, a capital letter: `Series 2016-B`, `SERIES 2016A`) and
  they share none.

A unit whose link was refused is no neighbour that order reads, order is not asked about it,
and its item is not taken from the consent agenda's vote.

A link a token made (`amount`, `case_number`, `cited_number`; not one agenda order chose) is
not proposed for a vote of the unit that came before a second document, while
`token_after_vote` is named in `ANCHOR_REFUSALS`. The unit's votes are read in the minutes'
order, each one's stretch from the start of its passage to the end of its declaration; the
first stretch that holds one of the tokens that named the item is the token's. When the
token's stretch prints a document's heading (`RESOLUTION NO.` or `ORDINANCE NO.`, in
capitals), each vote of the unit before it is `unlinked`, reason `token_after_vote`, with the
item, the method and the tokens as its evidence. The votes of the unit from the token's
stretch on keep the link, and the unit keeps its item against the consent agenda's vote and
stays a neighbour that order reads. The reader of passages can join two documents in one unit
(a second document printed with no line of introduction, or opened by `to pick up the
following ordinance from the table:`), and a number of the second then names the second's
item for the votes on the first, which were taken before the second was read. A token that
first stands between two votes of a unit under no heading (the clerk's note of a case number
before the adoption) still names the item for every vote. A document printed again as
amended is read as a second document: where only it holds the token, the vote on the
amendment is left unlinked.

The consent agenda's vote takes every consent item of the meeting, less each item another
unit took (an item voted on by itself was pulled from the consent agenda), less each
withdrawn item, and less each item the minutes dispose of otherwise (`disposed`). Method
`consent_section`; the evidence is the count of items taken and, when any were left out as
disposed, `; disposed:` and their ids. With no consent item left it is `unlinked`, reason
`no_consent_items` (and the evidence `disposed:` and the ids, when that is why). A vote that
is not the consent agenda's own and names it as its unit is `unlinked`, reason
`consent_unit`.

An item is disposed of otherwise when the clerk prints it under a heading of disposition and
not in the consent agenda's stretch. A no-vote stretch is the minutes between the end of one
vote's declaration and the start of the next vote's passage, and from the last declaration to
the end of the text. In a no-vote stretch the clerk's headings are the lines in capitals that
begin `THE FOLLOWING` or `ALL OTHER MATTERS`, and the lines that begin `NOTE:` or read `The
following matters were withdrawn:`; a page stamp, a line of a legal description and a
signature line are none. A heading of disposition (`DISPOSITION_HEADINGS`) is one
that says the matters that follow were deferred (`THE FOLLOWING MATTER(S) WERE DEFERRED:`),
were referred (`THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:`), were introduced, read and
deferred or referred (`THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND DEFERRED:`), or were
withdrawn (`NOTE: The following matters were withdrawn:`, which the clerk prints in mixed
case at the foot of the minutes, after the signatures). A disposing stretch is what follows
such a heading up to the next heading of any kind (`ALL OTHER MATTERS WENT OVER`, another
heading of disposition, `THE FOLLOWING MATTER WAS INTRODUCED, READ, AND HELD OVER:`) or the
end of the no-vote stretch. A consent item is disposed when its `text` score in some
disposing stretch is at least `TEXT_FLOOR` and its score in the consent vote's own stretch
(from the start of its passage to the end of its declaration) is under `TEXT_FLOOR`: an item
whose words stand in both is kept, since the clerk lists under `withdrawn` the parcels struck
from a resolution the consent agenda adopted. Not reached, and left to the vote: an item laid
on the table or deferred by a motion printed under no heading, an item only `read by the City
Clerk`, a heading printed inside a vote's passage, and an item under a heading whose words the
consent agenda's long stretch also holds at the floor.
"""

from __future__ import annotations

import re
from collections import namedtuple
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from docket.analysis.agenda_match import is_heading
from docket.analysis.vote_passage import VotePassage

LINK = "link"
NO_ITEM = "no_item"
UNLINKED = "unlinked"

CONSENT_SECTION = "consent_section"
AMOUNT = "amount"
CASE_NUMBER = "case_number"
CITED_NUMBER = "cited_number"
TEXT = "text"
ORDER = "+order"
SERIES = "+series"
ANCHORS = (AMOUNT, CASE_NUMBER, CITED_NUMBER)
METHODS = (CONSENT_SECTION, *ANCHORS, TEXT, *(name + ORDER for name in (*ANCHORS, TEXT)), TEXT + SERIES)

PROCEDURAL = "procedural"
ROLE_UNKNOWN = "role_unknown"
NO_UNIT = "no_unit"
NO_ITEMS = "no_items"
NO_CANDIDATE = "no_candidate"
TWO_OR_MORE = "two_or_more"
NO_CONSENT_ITEMS = "no_consent_items"
CONSENT_UNIT = "consent_unit"
THIN_TEXT = "thin_text"
KIND_DIFFERS = "kind_differs"
SERIES_DIFFERS = "series_differs"
TOKEN_AFTER_VOTE = "token_after_vote"
REASONS = (PROCEDURAL, ROLE_UNKNOWN, NO_UNIT, NO_ITEMS, NO_CANDIDATE, TWO_OR_MORE, NO_CONSENT_ITEMS, CONSENT_UNIT,
           THIN_TEXT, KIND_DIFFERS, SERIES_DIFFERS, TOKEN_AFTER_VOTE)

TEXT_FLOOR = 0.5
TEXT_LEAD = 0.15
SERIES_SHARE = 0.6
SERIES_LEAD = 0.3
THIN_SCORE = 0.60
THIN_PAIRS = 3
# How many best-scoring items a proposal reports beside its decision; they decide nothing.
CANDIDATES = 5
# The refusals of a link by words alone that are in force; the module's docstring says why `kind_differs` is not.
REFUSALS = (THIN_TEXT, SERIES_DIFFERS)
# The refusals of a link a token made that are in force.
ANCHOR_REFUSALS = (TOKEN_AFTER_VOTE,)


# One of the best-scoring items of a unit by the `text` rule: the item's id (the first row of its merge group),
# its printed number, its score, and its lead over the next item (its score, when there is none).
Candidate = namedtuple("Candidate", "item_id printed_number score lead")


@dataclass(frozen=True)
class Proposal:
    """What is proposed for one vote of the minutes."""

    index: int                     # the vote's place among the passages
    unit: int                      # the reader's unit: the index of the opening vote, or -1
    kind: str                      # `link`, `no_item` or `unlinked`
    item_ids: tuple[int, ...]      # of a link: the item, by the first row of its merge group; many for a consent vote
    other_rows: tuple[int, ...]    # the other rows of the merge groups of `item_ids`
    method: str | None             # a value of METHODS for a link, else None
    evidence: str | None           # the tokens, or the scores, that decided a link; of a link refused, the item and why
    reason: str | None             # a value of REASONS for `no_item` and `unlinked`, else None
    candidates: tuple[Candidate, ...] = ()   # the unit's CANDIDATES best-scoring items; none for a procedural or consent vote


@dataclass(frozen=True)
class _Item:
    place: int                     # its place in the agenda, from 0
    ids: tuple[int, ...]           # its rows, in agenda order
    consent: bool
    text: str
    withdrawn: bool = False        # the agenda prints `WITHDRAWN` on one of its rows
    number: object = None          # the rows' `printed_number`, as given; None for a row with none


_AMOUNT_RE = re.compile(r"\$\s*(\d[\d,]*\.\d\d)(?!\d)")
_CASE_RE = re.compile(r"\b(ZAC|SUB)\s*(\d{4})\s*-\s*(\d{5})\b")
_CITED_RE = re.compile(r"\b(?:Resolution|Ordinance)\s+No\.?\s*(\d+-[\dA-Z]+)\b", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9]+")
_CONSENT_RE = re.compile(r"CONSENT")
_WITHDRAWN_RE = re.compile(r"\bWITHDRAWN\b")
_UNIT_KIND_RE = re.compile(r"\b(RESOLUTION|ORDINANCE) NO\.")
_ITEM_KIND_RE = re.compile(r"\b(?:A|An)\s+(Resolution|Ordinance)\b")
_DESIGNATION_RE = re.compile(r"\b(?:Series|SERIES)\s+(\d{4})\s*-?\s*([A-Z])\b")
# A heading of any kind in a no-vote stretch, a whole line: it ends the disposing stretch before it. The
# clerk's are in capitals, but for the notes at the foot.
_HEADING_RE = re.compile(
    r"^[ \t]*(?:THE FOLLOWING[^a-z\n]*|ALL OTHER MATTERS[^a-z\n]*|NOTE:.*|The following matters? (?:was|were) withdrawn:)[ \t]*$",
    re.MULTILINE)
# The clerk's headings of disposition, each the whole of a heading's line: the matters that follow were
# deferred, were referred, were introduced, read and deferred or referred, or were withdrawn.
_MATTERS = r"THE FOLLOWING (?:MATTERS?|MATTER\(S\)|ITEMS) (?:WAS|WERE) "
DISPOSITION_HEADINGS = (
    _MATTERS + r"DEFERRED:",
    _MATTERS + r"REFERRED.*",
    _MATTERS + r"INTRODUCED,? READ,? AND (?:DEFERRED:|REFERRED.*)",
    r"(?:NOTE: )?The following matters? (?:was|were) withdrawn:",
)
_DISPOSITION_RE = re.compile(r"[ \t]*(?:" + "|".join(DISPOSITION_HEADINGS) + r")[ \t]*")


def _amounts(text: str) -> set[str]:
    return {found.replace(",", "") for found in _AMOUNT_RE.findall(text)}


def _cases(text: str) -> set[str]:
    return {"".join(found) for found in _CASE_RE.findall(text)}


def _cited(text: str) -> set[str]:
    return {found.upper() for found in _CITED_RE.findall(text)}


_TOKENS = {AMOUNT: _amounts, CASE_NUMBER: _cases, CITED_NUMBER: _cited}


def _words(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


def _pairs(text: str) -> set[tuple[str, str]]:
    """The pairs of adjacent words of a text, the words as `_words` cuts them."""
    words = _WORD_RE.findall(text.lower())
    return set(pairwise(words))


def _designations(text: str) -> set[str]:
    """The series designations a text prints (`Series 2016-B`, `SERIES 2016A`), as the year and the letter."""
    return {year + letter for year, letter in _DESIGNATION_RE.findall(text)}


def _refused(score: float, words: str, item: _Item, own: set[tuple[str, str]]) -> tuple[str, str] | None:
    """Why a link by words alone of a unit's text (`words`) to `item` is not proposed, and what shows it; or None."""
    if THIN_TEXT in REFUSALS and score < THIN_SCORE:
        shared = len(own & _pairs(words))
        if shared < THIN_PAIRS:
            return THIN_TEXT, f"item {item.ids[0]} at {score:.3f}, {shared} of its {len(own)} own pairs"
    if KIND_DIFFERS in REFUSALS:
        of_unit, of_item = _UNIT_KIND_RE.search(words[:400]), _ITEM_KIND_RE.search(item.text[:200])
        if of_unit and of_item and of_unit.group(1) != of_item.group(1).upper():
            return KIND_DIFFERS, f"item {item.ids[0]}: {of_unit.group(0)} against {of_item.group(0)}"
    if SERIES_DIFFERS in REFUSALS:
        of_unit, of_item = _designations(words), _designations(item.text)
        if of_unit and of_item and not of_unit & of_item:
            return SERIES_DIFFERS, f"item {item.ids[0]}: {' '.join(sorted(of_unit))} against {' '.join(sorted(of_item))}"
    return None


def _row_text(row: Mapping) -> str:
    description = row.get("description") or ""
    return description if description.strip() else (row.get("title") or "")


def _items(rows: Sequence[Mapping]) -> list[_Item]:
    """The meeting's items in agenda order: the rows that are no heading, those of one printed number together."""
    kept = sorted((row for row in rows if not is_heading(row)), key=lambda row: row["position"])
    groups: dict[object, list[Mapping]] = {}
    for row in kept:
        number = row.get("printed_number")
        groups.setdefault(("row", row["item_id"]) if number is None else number, []).append(row)
    return [
        _Item(place=place, ids=tuple(row["item_id"] for row in group),
              consent=any(row.get("is_consent") or _CONSENT_RE.search(row.get("marker") or "") for row in group),
              text="\n".join(_row_text(row) for row in group),
              withdrawn=any(_WITHDRAWN_RE.search(f"{row.get('title') or ''}\n{_row_text(row)}") for row in group),
              number=group[0].get("printed_number"))
        for place, group in enumerate(groups.values())
    ]


def _unit_votes(passages: Sequence[VotePassage], unit: int) -> list[VotePassage]:
    """The votes whose words are a unit's text: its opening vote, and each other vote that names it and has a role."""
    return [vote for vote in passages
            if vote.index == unit or (vote.unit == unit and vote.role != "unknown")]


def unit_text(passages: Sequence[VotePassage], text: str, unit: int) -> str:
    """The minutes' own words for the unit whose opening vote has the index `unit`.

    Each vote's from the start of its passage to the end of its declaration, joined in the
    minutes' order. A vote of the unit whose role is `unknown` is left out unless it is the
    opening vote.
    """
    return "\n".join(text[vote.start:vote.declared_end] for vote in _unit_votes(passages, unit))


def _token_after(passages: Sequence[VotePassage], text: str, unit: int, vote: VotePassage, name: str,
                 tokens: set[str]) -> bool:
    """Whether the tokens that named a unit's item first stand after `vote`, in a stretch that prints a document of its own."""
    for other in _unit_votes(passages, unit):
        stretch = text[other.start:other.declared_end]
        if tokens & _TOKENS[name](stretch):
            return other.index > vote.index and bool(_UNIT_KIND_RE.search(stretch))
    return False


def disposing_stretches(passages: Sequence[VotePassage], text: str) -> list[str]:
    """The parts of the minutes' no-vote stretches that follow a heading of disposition, each up to the next heading."""
    bounds = [(before.declared_end, after.start) for before, after in pairwise(passages)]
    if passages:
        bounds.append((passages[-1].declared_end, len(text)))
    stretches = []
    for start, end in bounds:
        stretch = text[start:end]
        headings = list(_HEADING_RE.finditer(stretch))
        for heading, following in zip(headings, [*headings[1:], None]):
            if _DISPOSITION_RE.fullmatch(heading.group(0)):
                stretches.append(stretch[heading.end():following.start() if following else len(stretch)])
    return stretches


def _named(tokens: set[str], held: Sequence[set[str]]) -> dict[int, list[str]]:
    """The items a unit's tokens name: for each token that stands in exactly one item, that item."""
    named: dict[int, list[str]] = {}
    for token in sorted(tokens):
        holders = [place for place, of_item in enumerate(held) if token in of_item]
        if len(holders) == 1:
            named.setdefault(holders[0], []).append(token)
    return named


def _scores(unit_words: set[str], item_words: Sequence[set[str]], weight: Mapping[str, float]) -> list[float]:
    """Of each item, the share of its words the unit's text holds, each word by its weight."""
    scores = []
    for words in item_words:
        whole = sum(weight[word] for word in words)
        scores.append(sum(weight[word] for word in words & unit_words) / whole if whole else 0.0)
    return scores


def _weight(item_words: Sequence[set[str]]) -> dict[str, float]:
    """Of each word of the meeting's items, one over the count of items that hold it."""
    counts: dict[str, int] = {}
    for words in item_words:
        for word in words:
            counts[word] = counts.get(word, 0) + 1
    return {word: 1 / count for word, count in counts.items()}


def _ranked(agenda: Sequence[_Item], item_words: Sequence[set[str]], weight: Mapping[str, float],
            unit_words: set[str]) -> tuple[list[float], list[float], list[int]]:
    """Each item's `text` score for a unit's words; the same with a withdrawn item's at 0.0; the places by that score."""
    held_words = _scores(unit_words, item_words, weight)
    scores = [0.0 if item.withdrawn else score for item, score in zip(agenda, held_words)]
    ranked = sorted(range(len(agenda)), key=lambda place: (-scores[place], place))
    return held_words, scores, ranked


def _candidates(agenda: Sequence[_Item], scores: Sequence[float], ranked: Sequence[int]) -> tuple[Candidate, ...]:
    """The `CANDIDATES` best-ranked items, each with its score and its lead over the next ranked item (its score for the last)."""
    return tuple(
        Candidate(item_id=agenda[place].ids[0], printed_number=agenda[place].number, score=scores[place],
                  lead=scores[place] - (scores[ranked[rank + 1]] if rank + 1 < len(ranked) else 0.0))
        for rank, place in enumerate(ranked[:CANDIDATES]))


def _series(near: Sequence[int], item_words: Sequence[set[str]], unit_words: set[str]) -> tuple[int, str] | None:
    """Of the near items of one series, the one whose telling words the unit holds: its place, and the two highest shares."""
    common = set.intersection(*(item_words[place] for place in near))
    telling = [item_words[place] - common for place in near]
    if not all(telling):
        return None
    shares = sorted(((Fraction(len(words & unit_words), len(words)), place) for words, place in zip(telling, near)),
                    key=lambda found: (-found[0], found[1]))
    (first, place), (second, _other) = shares[:2]
    if first >= SERIES_SHARE and first - second >= SERIES_LEAD:
        return place, f"{float(first):.3f} over {float(second):.3f}"
    return None


def propose_links(passages: Sequence[VotePassage], text: str, items: Sequence[Mapping]) -> list[Proposal]:
    """One `Proposal` for each passage, in order. The module's docstring states the rules."""
    agenda = _items(items)
    indexes = {passage.index for passage in passages}
    proposals: dict[int, Proposal] = {}

    def settle(vote: VotePassage, kind: str, reason: str | None = None, found: tuple | None = None,
               why: str | None = None) -> None:
        item, method, evidence = found or (None, None, why)
        proposals[vote.index] = Proposal(
            index=vote.index, unit=vote.unit, kind=kind,
            item_ids=(item.ids[0],) if item else (), other_rows=item.ids[1:] if item else (),
            method=method, evidence=evidence, reason=reason)

    members: dict[int, list[VotePassage]] = {}
    for vote in passages:
        if vote.role == "procedural":
            settle(vote, NO_ITEM, PROCEDURAL)
        elif vote.role == "unknown":
            settle(vote, UNLINKED, ROLE_UNKNOWN)
        elif vote.unit not in indexes:
            settle(vote, UNLINKED, NO_UNIT)
        elif not agenda:
            settle(vote, UNLINKED, NO_ITEMS)
        else:
            members.setdefault(vote.unit, []).append(vote)

    held = {name: [tokens(item.text) for item in agenda] for name, tokens in _TOKENS.items()}
    item_words = [_words(item.text) for item in agenda]
    weight = _weight(item_words)
    item_pairs = [_pairs(item.text) for item in agenda]
    holders: dict[tuple[str, str], int] = {}
    for pairs in item_pairs:
        for pair in pairs:
            holders[pair] = holders.get(pair, 0) + 1
    own_pairs = [{pair for pair in pairs if holders[pair] == 1} for pairs in item_pairs]
    opening = {vote.index: vote for vote in passages}

    taken: dict[int, tuple[_Item, str, str]] = {}                 # unit -> its item, the method, the evidence
    named_by: dict[int, set[str]] = {}                            # unit -> the tokens that named its item
    several: dict[int, list[tuple[str, list[int], str]]] = {}     # unit -> each method that named two or more
    series: dict[int, tuple[_Item, str, str]] = {}                # unit -> the item its telling words name
    refused: dict[int, tuple[str, str]] = {}                      # unit -> why its link by words is not proposed
    by_words: dict[int, tuple[str, list[float]]] = {}             # unit -> its text and each item's score
    candidates: dict[int, tuple[Candidate, ...]] = {}             # unit -> its best-scoring items, reported, deciding nothing

    def by_words_alone(unit: int, place: int, method: str, evidence: str) -> tuple[_Item, str, str] | None:
        """The link by words of `unit` to the item at `place`, or None when a refusal takes it (and `refused` says why)."""
        words, scores = by_words[unit]
        found = _refused(scores[place], words, agenda[place], own_pairs[place])
        if found:
            refused[unit] = found
            return None
        return agenda[place], method, evidence
    consent_units = [unit for unit in members if opening[unit].role == "consent_block"]
    for unit in sorted(members):
        if unit in consent_units:
            continue
        words = unit_text(passages, text, unit)
        unit_words = _words(words)
        held_words, scores, ranked = _ranked(agenda, item_words, weight, unit_words)
        candidates[unit] = _candidates(agenda, scores, ranked)
        top = ranked[0]
        own = {number.upper() for vote in _unit_votes(passages, unit) for number in vote.heading_numbers}
        for name in ANCHORS:
            tokens = _TOKENS[name](words)
            named = _named(tokens - own if name == CITED_NUMBER else tokens, held[name])
            if name == AMOUNT:
                named = {place: found for place, found in named.items()
                         if held_words[place] >= TEXT_FLOOR or held_words[place] == max(held_words)}
                if len(named) > 1:
                    last = {found.group(1).replace(",", ""): found.start() for found in _AMOUNT_RE.finditer(words)}
                    place = max(named, key=lambda place: max(last[token] for token in named[place]))
                    named = {place: named[place]}
            if len(named) == 1:
                (place, found), = named.items()
                taken[unit] = (agenda[place], name, " ".join(found))
                named_by[unit] = set(found)
                break
            if named:
                several.setdefault(unit, []).append(
                    (name, sorted(named), " ".join(token for place in sorted(named) for token in named[place])))
        else:
            second = scores[ranked[1]] if len(ranked) > 1 else 0.0
            if scores[top] >= TEXT_FLOOR:
                evidence = f"{scores[top]:.3f} over {second:.3f}"
                by_words[unit] = (words, scores)
                if scores[top] - second >= TEXT_LEAD:
                    link = by_words_alone(unit, top, TEXT, evidence)
                    if link:
                        taken[unit] = link
                else:
                    near = [place for place in ranked
                            if scores[place] >= TEXT_FLOOR and scores[top] - scores[place] < TEXT_LEAD]
                    several.setdefault(unit, []).append((TEXT, near, evidence))
                    found = _series(near, item_words, unit_words)
                    link = found and by_words_alone(unit, found[0], TEXT + SERIES, found[1])
                    if link:
                        series[unit] = link

    # Agenda order, among the items a method left and the series rule did not settle: between the
    # items of the units on either side.
    firm = sorted(taken)
    chosen: dict[int, tuple[_Item, str, str]] = dict(series)
    for unit, methods in several.items():
        if unit in taken or unit in chosen or unit in refused:
            continue
        before = [taken[other][0].place for other in firm if other < unit]
        after = [taken[other][0].place for other in firm if other > unit]
        if not before or not after:
            continue
        low, high = sorted((before[-1], after[0]))
        for name, places, evidence in methods:
            between = [place for place in places if low < place < high]
            if len(between) == 1:
                link = (by_words_alone(unit, between[0], name + ORDER, evidence) if name == TEXT
                        else (agenda[between[0]], name + ORDER, evidence))
                if link:
                    chosen[unit] = link
                break
    taken.update(chosen)

    for unit, votes in members.items():
        if unit in consent_units:
            continue
        for vote in votes:
            if unit in taken:
                item, method, evidence = taken[unit]
                if (TOKEN_AFTER_VOTE in ANCHOR_REFUSALS and unit in named_by
                        and _token_after(passages, text, unit, vote, method, named_by[unit])):
                    settle(vote, UNLINKED, TOKEN_AFTER_VOTE, why=f"item {item.ids[0]} by {method}: {evidence}")
                else:
                    settle(vote, LINK, found=taken[unit])
            elif unit in refused:
                settle(vote, UNLINKED, refused[unit][0], why=refused[unit][1])
            else:
                settle(vote, UNLINKED, TWO_OR_MORE if unit in several else NO_CANDIDATE)

    pulled = {item.place for item, _method, _evidence in taken.values()}
    block = [item for item in agenda if item.consent and not item.withdrawn and item.place not in pulled]
    disposing = [_scores(_words(stretch), item_words, weight) for stretch in disposing_stretches(passages, text)]
    for unit in consent_units:
        for vote in members[unit]:
            if vote.index != unit:
                settle(vote, UNLINKED, CONSENT_UNIT)
                continue
            # Less each item the minutes print under a heading of disposition and not in this vote's own stretch.
            own = _scores(_words(text[vote.start:vote.declared_end]), item_words, weight)
            disposed = [item for item in block
                        if own[item.place] < TEXT_FLOOR and any(scores[item.place] >= TEXT_FLOOR for scores in disposing)]
            kept = [item for item in block if item not in disposed]
            why = "disposed: " + " ".join(str(item.ids[0]) for item in disposed) if disposed else None
            if not kept:
                settle(vote, UNLINKED, NO_CONSENT_ITEMS, why=why)
            else:
                proposals[vote.index] = Proposal(
                    index=vote.index, unit=vote.unit, kind=LINK,
                    item_ids=tuple(item.ids[0] for item in kept),
                    other_rows=tuple(row for item in kept for row in item.ids[1:]),
                    method=CONSENT_SECTION, evidence=f"{len(kept)} consent items" + (f"; {why}" if why else ""),
                    reason=None)
    # The candidates, beside every decision of a vote whose unit the text rule scored. A procedural vote has
    # no unit (the reader gives it -1), so it carries none, as the consent agenda's vote does.
    return [replace(proposal, candidates=candidates[proposal.unit]) if proposal.unit in candidates else proposal
            for proposal in (proposals[passage.index] for passage in passages)]


def candidates_for(passages: Sequence[VotePassage], text: str, items: Sequence[Mapping],
                   unit: int) -> tuple[Candidate, ...]:
    """The `CANDIDATES` best-scoring items of the unit whose opening vote has the index `unit`, by the `text` rule.

    The same items, scores and leads `propose_links` reports on the unit's votes, for any unit: the
    sheets a reader rules from ask it for a vote the matcher left unlinked. Empty when no passage has the
    index `unit` or no item is other than a heading. Pure, and it decides nothing.
    """
    agenda = _items(items)
    if not agenda or unit not in {passage.index for passage in passages}:
        return ()
    item_words = [_words(item.text) for item in agenda]
    _held, scores, ranked = _ranked(agenda, item_words, _weight(item_words), _words(unit_text(passages, text, unit)))
    return _candidates(agenda, scores, ranked)
