"""Set each vote's own passage of Birmingham's minutes against the full text of its meeting's agenda items.

`propose_links(passages, text, items)` takes the `VotePassage` list `read_passages` gives for
one meeting's minutes, that minutes text, and the meeting's item lines (the lines of the
pilot's item files: `item_id`, `printed_number`, `marker`, `is_consent`, `title`,
`description`, `position`), and returns one `Proposal` for each passage, in order: a link to
an item with the method that found it, no item, or unlinked with the reason. Pure: no
database, no network, and it writes nothing. It is a pilot's tool (plan
`birmingham-vote-linking-pilot-rematch`, M5; the rule for like items of one series is of plan
`birmingham-vote-linking-fixes`, M2); nothing in the daily path calls it, and the daily
matcher (`docket.analysis.vote_matcher`) is not changed by it.

What is matched is the unit, not the vote. A unit is the votes that name one opening vote as
their `unit`: a motion for unanimous consent and the adoption after it, an amendment, a
deferral, a reconsideration of one document. Every vote of a unit gets the unit's item. The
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

The consent agenda's vote takes every consent item of the meeting, less each item another
unit took (an item voted on by itself was pulled from the consent agenda) and less each
withdrawn item. Method
`consent_section`. With no consent item left it is `unlinked`, reason `no_consent_items`. A
vote that is not the consent agenda's own and names it as its unit is `unlinked`, reason
`consent_unit`.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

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
REASONS = (PROCEDURAL, ROLE_UNKNOWN, NO_UNIT, NO_ITEMS, NO_CANDIDATE, TWO_OR_MORE, NO_CONSENT_ITEMS, CONSENT_UNIT)

TEXT_FLOOR = 0.5
TEXT_LEAD = 0.15
SERIES_SHARE = 0.6
SERIES_LEAD = 0.3


@dataclass(frozen=True)
class Proposal:
    """What is proposed for one vote of the minutes."""

    index: int                     # the vote's place among the passages
    unit: int                      # the reader's unit: the index of the opening vote, or -1
    kind: str                      # `link`, `no_item` or `unlinked`
    item_ids: tuple[int, ...]      # of a link: the item, by the first row of its merge group; many for a consent vote
    other_rows: tuple[int, ...]    # the other rows of the merge groups of `item_ids`
    method: str | None             # a value of METHODS for a link, else None
    evidence: str | None           # the tokens, or the scores, that decided a link
    reason: str | None             # a value of REASONS for `no_item` and `unlinked`, else None


@dataclass(frozen=True)
class _Item:
    place: int                     # its place in the agenda, from 0
    ids: tuple[int, ...]           # its rows, in agenda order
    consent: bool
    text: str
    withdrawn: bool = False        # the agenda prints `WITHDRAWN` on one of its rows


_AMOUNT_RE = re.compile(r"\$\s*(\d[\d,]*\.\d\d)(?!\d)")
_CASE_RE = re.compile(r"\b(ZAC|SUB)\s*(\d{4})\s*-\s*(\d{5})\b")
_CITED_RE = re.compile(r"\b(?:Resolution|Ordinance)\s+No\.?\s*(\d+-[\dA-Z]+)\b", re.IGNORECASE)
_WORD_RE = re.compile(r"[a-z0-9]+")
_CONSENT_RE = re.compile(r"CONSENT")
_WITHDRAWN_RE = re.compile(r"\bWITHDRAWN\b")


def _amounts(text: str) -> set[str]:
    return {found.replace(",", "") for found in _AMOUNT_RE.findall(text)}


def _cases(text: str) -> set[str]:
    return {"".join(found) for found in _CASE_RE.findall(text)}


def _cited(text: str) -> set[str]:
    return {found.upper() for found in _CITED_RE.findall(text)}


_TOKENS = {AMOUNT: _amounts, CASE_NUMBER: _cases, CITED_NUMBER: _cited}


def _words(text: str) -> set[str]:
    return set(_WORD_RE.findall(text.lower()))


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
              withdrawn=any(_WITHDRAWN_RE.search(f"{row.get('title') or ''}\n{_row_text(row)}") for row in group))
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

    def settle(vote: VotePassage, kind: str, reason: str | None = None, found: tuple | None = None) -> None:
        item, method, evidence = found or (None, None, None)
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
    counts: dict[str, int] = {}
    for words in item_words:
        for word in words:
            counts[word] = counts.get(word, 0) + 1
    weight = {word: 1 / count for word, count in counts.items()}
    opening = {vote.index: vote for vote in passages}

    taken: dict[int, tuple[_Item, str, str]] = {}                 # unit -> its item, the method, the evidence
    several: dict[int, list[tuple[str, list[int], str]]] = {}     # unit -> each method that named two or more
    series: dict[int, tuple[_Item, str, str]] = {}                # unit -> the item its telling words name
    consent_units = [unit for unit in members if opening[unit].role == "consent_block"]
    for unit in sorted(members):
        if unit in consent_units:
            continue
        words = unit_text(passages, text, unit)
        unit_words = _words(words)
        held_words = _scores(unit_words, item_words, weight)
        scores = [0.0 if item.withdrawn else score for item, score in zip(agenda, held_words)]
        ranked = sorted(range(len(agenda)), key=lambda place: (-scores[place], place))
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
                break
            if named:
                several.setdefault(unit, []).append(
                    (name, sorted(named), " ".join(token for place in sorted(named) for token in named[place])))
        else:
            second = scores[ranked[1]] if len(ranked) > 1 else 0.0
            if scores[top] >= TEXT_FLOOR:
                evidence = f"{scores[top]:.3f} over {second:.3f}"
                if scores[top] - second >= TEXT_LEAD:
                    taken[unit] = (agenda[top], TEXT, evidence)
                else:
                    near = [place for place in ranked
                            if scores[place] >= TEXT_FLOOR and scores[top] - scores[place] < TEXT_LEAD]
                    several.setdefault(unit, []).append((TEXT, near, evidence))
                    found = _series(near, item_words, unit_words)
                    if found:
                        series[unit] = (agenda[found[0]], TEXT + SERIES, found[1])

    # Agenda order, among the items a method left and the series rule did not settle: between the
    # items of the units on either side.
    firm = sorted(taken)
    chosen: dict[int, tuple[_Item, str, str]] = dict(series)
    for unit, methods in several.items():
        if unit in taken or unit in chosen:
            continue
        before = [taken[other][0].place for other in firm if other < unit]
        after = [taken[other][0].place for other in firm if other > unit]
        if not before or not after:
            continue
        low, high = sorted((before[-1], after[0]))
        for name, places, evidence in methods:
            between = [place for place in places if low < place < high]
            if len(between) == 1:
                chosen[unit] = (agenda[between[0]], name + ORDER, evidence)
                break
    taken.update(chosen)

    for unit, votes in members.items():
        if unit in consent_units:
            continue
        for vote in votes:
            if unit in taken:
                settle(vote, LINK, found=taken[unit])
            else:
                settle(vote, UNLINKED, TWO_OR_MORE if unit in several else NO_CANDIDATE)

    pulled = {item.place for item, _method, _evidence in taken.values()}
    block = [item for item in agenda if item.consent and not item.withdrawn and item.place not in pulled]
    for unit in consent_units:
        for vote in members[unit]:
            if vote.index != unit:
                settle(vote, UNLINKED, CONSENT_UNIT)
            elif not block:
                settle(vote, UNLINKED, NO_CONSENT_ITEMS)
            else:
                proposals[vote.index] = Proposal(
                    index=vote.index, unit=vote.unit, kind=LINK,
                    item_ids=tuple(item.ids[0] for item in block),
                    other_rows=tuple(row for item in block for row in item.ids[1:]),
                    method=CONSENT_SECTION, evidence=f"{len(block)} consent items", reason=None)
    return [proposals[passage.index] for passage in passages]
