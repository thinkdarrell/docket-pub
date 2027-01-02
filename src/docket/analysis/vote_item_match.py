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
token stands after the vote of its M8; the rules of an item's matter, at the end, of the rules
milestone of plan `birmingham-vote-rulings`, and the consent vote's stretch with the three
conditions on like documents of its second); nothing in the daily path calls it, and the daily
matcher (`docket.analysis.vote_matcher`) is not changed by it.

Beside its decision, each `Proposal` reports the unit's candidates (plan `birmingham-vote-rematch`,
M1): the `CANDIDATES` best-scoring items by the `text` rule below, in the rule's order, each a
`Candidate` with the item's id (the first row of its merge group), its printed number, its score and
its lead, which is its score less the next item's (less nothing for the last item of the agenda,
as the rule reads a second that is not there). They are read from the ranking `propose_links`
builds for the rule and decide nothing: the rules, thresholds and refusals decision `0175` pinned
are unchanged. Every vote of a unit the rule scored carries the unit's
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
  called on. An amount that many items of the city print (`COMMON_AMOUNTS`: `$10,000.00`) names
  an item only when the unit's text also holds a name of the item's own (`no_own_name`, below);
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

An item a token named by an amount, or words alone by their lead (`text`), gives way to the one
the rules of an item's matter name (`text+body`, `text+fact`, at the foot), where they name
another: the votes of the unit then have that item and that method. A passage holds most of the
words of a like item whose notes the agenda prints fewer of, and its sum stands in the budget
ordinance that pays for it; what is the item's own stands in one. Not where the amount first
stands in a second document the unit holds (`token_after_vote`, below), which it names rightly.

A link by words alone (`text`, `text+order`, `text+series`) is not proposed when one of the
refusals named in `REFUSALS` takes it; they are asked in this order, and the unit is then
`unlinked` with the refusal's name as its reason and, as its evidence, the item and what
showed it. A link a token made is never refused by these, but for a common amount's (above).
The first two are asked of the rules of an item's matter too.

- `no_own_name`: the item prints names of its own and the unit's text holds none. A name is a word
  of the item's matter begun with a capital that few items of the city print: it is not among
  `COMMON_WORDS` (`docket.analysis.item_words`, counted by a script over the items of the
  development meetings), and stands after the item's opening words (`A Resolution`), where it has
  them: what the agenda prints before them (`REVISED`) is a note. It stands in a text when a word there begins with it, a plural's `s` left
  off. A resolution from the floor that finds one event a public purpose shares forty words with
  the agenda's resolution on another, and neither the event's name nor its place. An item that
  prints no such name is asked for none;
- `consent_document`: a document the consent agenda's vote adopted holds the item's matter better
  than the unit's text does, by `TEXT_LEAD`: the item is that document, and the unit's is one like
  it. Not asked of a unit that introduces no document, since a bare motion names an item it does
  not print;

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
unit took by whatever method (an item voted on by itself was pulled from the consent agenda),
less each withdrawn item, and less each item the minutes dispose of otherwise (`disposed`). Method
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

The council takes up items the agenda does not mark consent with those it does, and the clerk
prints their documents among the others, before the one roll call. They are `Proposal.stretch`,
method `consent_stretch`, beside the vote's own proposal and no part of it, so that each method is
judged and switched on alone; a consent vote with no consent item left is `unlinked` and may
carry them all the same. The vote's own stretch is cut at the clerk's heading lines
(`RESOLUTION NO. 1355-09`) into `documents`, and each document is asked which item it is, over every
item of the meeting: the one the rules `text+body` and `text+fact` name in its words; failing
them, the one whose own amount (none of `COMMON_AMOUNTS`) or case number the document prints and no
other item does, when its matter's score there is at least `TEXT_FLOOR` and it is not nameless there.
Where two items could be the one document, neither is. The items so named are the vote's, less
each consent item (the other method's), each withdrawn item, each item another unit took, each
item the minutes list as deferred, referred or withdrawn (its matter's score is at least
`TEXT_FLOOR` in a disposing stretch, read up to the first document printed whole in it, for the
minutes of 2026 print every document again behind that list), and each item whose matter another
unit's text holds as well as the document does, to within `TEXT_LEAD`: the minutes may then hold a
roll call of its own that no rule read. Each carries its evidence: the heading of the document
and what named it.

The rules of an item's matter are asked last, for each unit that no token and no lead by `text`
gave an item, and what they find stands in place of what agenda order or the series rule chose.
Each proposes under a method of its own, so that each is judged apart, and none is switched on
(`METHODS_ON` of `docket.services.vote_passage_rematch`). An item's matter is its text less what
the agenda prints beside it: its marker; the notes on who submitted it, who recommended it, from
when it was deferred or held over and which reading it is; and what is run on after it, the
headings of the agenda's next section or how to join a virtual meeting's hearing. An item that
holds its marker and no words has no matter and stands beside none. Words weigh, and pairs are
an item's own, over the matters as they do over the texts. `MATTER_RULES` names the rules in
force, in the order they are asked; the first that names an item gives the unit's votes the link:

- `text+motion`: a bare motion introduces no document, and its stretch runs from the vote before
  over every matter the clerk disposed of between. Its motion's own words (`motion_text`) are read
  by the two rules at the foot of this list, and nothing else of the stretch; where they name no
  item these rules give the unit none;
- `amount+fund`: an ordinance whose title, up to `BE IT ORDAINED`, amends a fund's budget, and the
  one item that says it amends that fund and holds the sum the Mayor recommends or the Director of
  Finance certifies. The table between is often not to be read, and the sum may stand in items of
  other funds, so that no amount names the item;
- `text+account`: a resolution that approves employees' expense accounts, or their advance or
  estimated ones, and the one item that approves the accounts of that kind `of city employees`,
  naming nobody. Not where a vote of the unit moved unanimous consent (such an account came from
  the floor), nor where the item is a consent item, nor where another unit left without an item is
  a resolution of the kind;
- `text+body`: the `text` rule over the matters, with its floor and its lead, when the passage also
  holds `THIN_PAIRS` of the item's own pairs or, of an item with few, more than half of them: a
  resolution from the floor holds the words of a like item and not its phrases;
- `text+fact`: several items within the lead of the highest. A near item's telling pairs are the
  pairs of its matter that stand in no other near item (a fund's name, a date, a series letter, a
  house number and its street), and the item with the highest share of them in the passage is taken
  by the series rule's two thresholds, `SERIES_SHARE` and `SERIES_LEAD`; where one near item has
  none, nothing is taken. It reads pairs where the series rule reads words, since every passage
  prints `Birmingham` and `fund`, and `birmingham fund` is printed by one.

None takes an item the agenda prints withdrawn, and none of the last two, nor `text+motion`, an
item when it and the passage each print a case number, or each a series designation, and share
none, nor one whose names the passage lacks.
"""

from __future__ import annotations

import re
from collections import namedtuple
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from fractions import Fraction
from itertools import pairwise

from docket.analysis.agenda_match import is_heading
from docket.analysis.item_words import COMMON_AMOUNTS, COMMON_WORDS
from docket.analysis.vote_passage import VotePassage

LINK = "link"
NO_ITEM = "no_item"
UNLINKED = "unlinked"

CONSENT_SECTION = "consent_section"
CONSENT_STRETCH = "consent_stretch"
AMOUNT = "amount"
CASE_NUMBER = "case_number"
CITED_NUMBER = "cited_number"
TEXT = "text"
ORDER = "+order"
SERIES = "+series"
MOTION = "+motion"
FUND = "+fund"
ACCOUNT = "+account"
BODY = "+body"
FACT = "+fact"
ANCHORS = (AMOUNT, CASE_NUMBER, CITED_NUMBER)
# The rules of an item's matter that are in force, in the order a unit is asked them.
MATTER_RULES = (TEXT + MOTION, AMOUNT + FUND, TEXT + ACCOUNT, TEXT + BODY, TEXT + FACT)
METHODS = (CONSENT_SECTION, CONSENT_STRETCH, *ANCHORS, TEXT, *(name + ORDER for name in (*ANCHORS, TEXT)), TEXT + SERIES,
           TEXT + MOTION, AMOUNT + FUND, TEXT + ACCOUNT, TEXT + BODY, TEXT + FACT)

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
NO_OWN_NAME = "no_own_name"
CONSENT_DOCUMENT = "consent_document"
REASONS = (PROCEDURAL, ROLE_UNKNOWN, NO_UNIT, NO_ITEMS, NO_CANDIDATE, TWO_OR_MORE, NO_CONSENT_ITEMS, CONSENT_UNIT,
           THIN_TEXT, KIND_DIFFERS, SERIES_DIFFERS, TOKEN_AFTER_VOTE, NO_OWN_NAME, CONSENT_DOCUMENT)

TEXT_FLOOR = 0.5
TEXT_LEAD = 0.15
SERIES_SHARE = 0.6
SERIES_LEAD = 0.3
THIN_SCORE = 0.60
THIN_PAIRS = 3
# How many best-scoring items a proposal reports beside its decision; they decide nothing.
CANDIDATES = 5
# The refusals of a link by words alone that are in force; the module's docstring says why `kind_differs` is not.
REFUSALS = (NO_OWN_NAME, CONSENT_DOCUMENT, THIN_TEXT, SERIES_DIFFERS)
# The refusals of a link a token made that are in force.
ANCHOR_REFUSALS = (TOKEN_AFTER_VOTE,)


# One of the best-scoring items of a unit by the `text` rule: the item's id (the first row of its merge group),
# its printed number, its score, and its lead over the next item (its score, when there is none).
Candidate = namedtuple("Candidate", "item_id printed_number score lead")

# An item the agenda does not mark consent whose own document the consent agenda's vote adopted: the item's id (the first row
# of its merge group), the group's other rows, and the heading of the document with what named the item in it.
StretchItem = namedtuple("StretchItem", "item_id other_rows evidence")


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
    stretch: tuple[StretchItem, ...] = ()    # of the consent agenda's vote, whatever its kind: the items by `consent_stretch`


@dataclass(frozen=True)
class _Item:
    place: int                     # its place in the agenda, from 0
    ids: tuple[int, ...]           # its rows, in agenda order
    consent: bool
    text: str
    withdrawn: bool = False        # the agenda prints `WITHDRAWN` on one of its rows
    number: object = None          # the rows' `printed_number`, as given; None for a row with none
    matter: str = ""               # its text less its marker, the agenda's notes on it and the section after it
    names: frozenset[str] = frozenset()   # the names its matter prints that few items of the city do


@dataclass(frozen=True)
class _Matters:
    """The items by their matter, and what tells each from the others: one entry an item, in agenda order."""

    items: tuple[_Item, ...]
    words: tuple[set[str], ...]                  # of each item, the words of its matter
    weight: Mapping[str, float]                  # of each word, one over the count of matters that hold it
    pairs: tuple[set[tuple[str, str]], ...]      # of each item, its matter's pairs
    own: tuple[set[tuple[str, str]], ...]        # of each item, its matter's pairs that stand in no other matter

    def scores(self, text: str) -> list[float]:
        """Of each item, the share of its matter's words a text holds, each word by its weight."""
        return _scores(_words(text), self.words, self.weight)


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
# What a row prints beside its matter: its marker (`ADDENDUM ITEM 53.`, `P ITEM 9.`), once or twice; the agenda's
# notes on it (who submitted it, who recommended it, from when it was deferred, which reading it is); and, run on
# after it, how to join the hearing of a virtual meeting or, after a section's last item, the headings of the next.
_ROW_MARKER_RE = re.compile(
    r"\A(?:\W*(?:(?:CONSENT|ADDENDUM|WITHDRAWN|P|PH)\b\W*)*ITEM\W{0,3}\d+\b\W*(?:(?:ADDENDUM|WITHDRAWN)\b\W*)*)+",
    re.IGNORECASE)
_ROW_NOTE_RE = re.compile(
    r"\(\s*(?:Submitted|Recommended|No Recommendation|Deferred|Held Over)\b[^)]*\)?|\[(?:First|Second|Third) Reading\]",
    re.IGNORECASE)
_NEXT_SECTION_RE = re.compile(
    r"\b(?:ANNOUNCEMENT OF|CONSIDERATION OF|STATEMENT OF CONDUCT|MINUTES NOT READY|COMMUNICATIONS FROM|"
    r"This is a public hearing item)\b.*", re.DOTALL)
# The title of an ordinance that amends a budget, the funds an item says it amends, and the sum the Mayor
# recommends or the Director of Finance certifies.
_ORDAINED_TITLE_RE = re.compile(r"\bAN\s+ORDINANCE\b(.{0,300}?)\bBE\s+IT\s+ORDAINED\b", re.DOTALL)
_AMENDED_FUND_RE = re.compile(r"\bAMEND\s+THE\s+(\S.{1,70}?)\s+FUND\s+BUDGET", re.IGNORECASE | re.DOTALL)
_APPROPRIATED_RE = re.compile(
    r"\b(?:appropriation\s+in\s+the\s+amount\s+of|Budget\s+of\s+the\s+City\s+of\s+Birmingham|"
    r"additional\s+appropriation\s+of)\s*\$\s*(\d[\d,]*\.\d\d)(?!\d)", re.IGNORECASE)
# A resolution that approves employees' accounts for payment, and the item that says so and names nobody.
_UNIT_ACCOUNTS_RE = re.compile(
    r"\bthat\s+the\s+employee\W+(estimated\s+expense|expense|advance)\W+accounts?\s+of\s*\d*\s*the\s+following\b",
    re.IGNORECASE)
_ITEM_ACCOUNTS_RE = re.compile(
    r"\bapproving\s+the\s+(itemized|estimated|advanced)?\s*(?:employee\s+)?expense\s+accounts?\s+of\s+(?:city\s+)?employees\b",
    re.IGNORECASE)
# A name as an item prints it, a word begun with a capital; and a note cut short at the end of an item's text (`(Subm`).
_NAME_RE = re.compile(r"\b[A-Z][A-Za-z]+\b")
_CUT_NOTE_RE = re.compile(r"\([^()]*\Z")
# The heading line of a document in the consent agenda's stretch; the number may be missing (`RESOLUTION NO. ______`).
_DOCUMENT_RE = re.compile(r"^[ \t]*(?:RESOLUTION|ORDINANCE)[ \t]+NO\.?[^\n]*$", re.MULTILINE)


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


def _base(word: str) -> str:
    """A word without a plural's `s`."""
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def _names(matter: str) -> frozenset[str]:
    """The names a matter prints that few items of the city do, in small letters, without a plural's `s`: from its opening
    words on, `A Resolution` or `An Ordinance`, where it has them (`CORRECTION: 4 MEMBERS` before them is the agenda's note)."""
    opening = _ITEM_KIND_RE.search(matter)
    printed = _CUT_NOTE_RE.sub("", matter[opening.start():] if opening else matter)
    return frozenset(_base(name.lower()) for name in _NAME_RE.findall(printed)) - COMMON_WORDS


def _nameless(words: str, item: _Item) -> bool:
    """Whether an item prints names of its own and a passage holds none: no word of it begins with one (a name cut short
    at the end of the item's text, `Maintena`, begins the word)."""
    return bool(item.names) and not any(word.startswith(tuple(item.names)) for word in _words(words))


def _refused(score: float, words: str, item: _Item, own: set[tuple[str, str]]) -> tuple[str, str] | None:
    """Why a link by words alone of a unit's text (`words`) to `item` is not proposed, and what shows it; or None."""
    if NO_OWN_NAME in REFUSALS and _nameless(words, item):
        return NO_OWN_NAME, f"item {item.ids[0]}: none of {' '.join(sorted(item.names))}"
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


def _matter(text: str) -> str:
    """A row's text less its marker, the agenda's notes on the item and the headings of the section after it."""
    return _ROW_NOTE_RE.sub(" ", _NEXT_SECTION_RE.sub("", _ROW_MARKER_RE.sub("", text)))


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
              number=group[0].get("printed_number"),
              matter="\n".join(_matter(_row_text(row)) for row in group),
              names=frozenset().union(*(_names(_matter(_row_text(row))) for row in group)))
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


def _matters(agenda: Sequence[_Item]) -> _Matters:
    """What the rules of an item's matter read of the agenda; an item that holds its marker and no words scores nothing."""
    words = [_words(item.matter) for item in agenda]
    pairs = [_pairs(item.matter) for item in agenda]
    holders: dict[tuple[str, str], int] = {}
    for of_item in pairs:
        for pair in of_item:
            holders[pair] = holders.get(pair, 0) + 1
    return _Matters(items=tuple(agenda), words=tuple(words), weight=_weight(words), pairs=tuple(pairs),
                    own=tuple({pair for pair in of_item if holders[pair] == 1} for of_item in pairs))


def _another_number(words: str, item: _Item) -> bool:
    """Whether a passage and an item each print a case number, or each a series designation, and share none."""
    return any(of_unit and of_item and not of_unit & of_item for of_unit, of_item in (
        (_cases(words), _cases(item.matter)), (_designations(words), _designations(item.matter))))


def _by_matter(matters: _Matters, words: str, scores: Sequence[float] | None = None) -> tuple[_Item, str, str] | None:
    """The item whose matter a passage's words name: the item, `BODY` or `FACT`, and what showed it; or None. `scores`:
    each item's score by its matter in the passage, when it is at hand."""
    scores = scores or matters.scores(words)
    ranked = sorted(range(len(scores)), key=lambda place: (-scores[place], place))
    top = ranked[0]
    if scores[top] < TEXT_FLOOR:
        return None
    held = _pairs(words)
    near = [place for place in ranked if scores[top] - scores[place] < TEXT_LEAD]
    if len(near) == 1:
        # One item leads: its own pairs must stand too, `THIN_PAIRS` of them or more than half of fewer.
        own = matters.own[top]
        shared = len(own & held)
        second = scores[ranked[1]] if len(ranked) > 1 else 0.0
        place, rule = top, BODY
        evidence = f"{scores[top]:.3f} over {second:.3f}, {shared} of its {len(own)} own pairs"
        if shared < THIN_PAIRS and 2 * shared <= len(own):
            return None
    else:
        # Several items alike: the pairs of each that stand in no other of them tell it, and every one must have some.
        telling = [matters.pairs[place] - set().union(*(matters.pairs[other] for other in near if other != place))
                   for place in near]
        if not all(telling):
            return None
        shares = sorted(((Fraction(len(pairs & held), len(pairs)), place) for pairs, place in zip(telling, near)),
                        key=lambda found: (-found[0], found[1]))
        (first, place), (second, _other) = shares[:2]
        rule, evidence = FACT, f"{float(first):.3f} over {float(second):.3f} of the telling pairs"
        if first < SERIES_SHARE or first - second < SERIES_LEAD:
            return None
    item = matters.items[place]
    if item.withdrawn or _another_number(words, item) or (NO_OWN_NAME in REFUSALS and _nameless(words, item)):
        return None
    return item, rule, evidence


def _by_fund(matters: _Matters, words: str) -> tuple[_Item, str] | None:
    """The one item that amends a fund an amending ordinance's title names and holds the sum it appropriates."""
    title = _ORDAINED_TITLE_RE.search(words)
    if not title or "AMEND" not in title.group(1):
        return None

    def spoken(text: str) -> str:
        return " " + " ".join(word for word in _WORD_RE.findall(text.lower()) if word not in ("the", "fund")) + " "

    sums = {found.replace(",", "") for found in _APPROPRIATED_RE.findall(words)}
    named = []
    for item in matters.items:
        funds = [fund for fund in _AMENDED_FUND_RE.findall(item.matter) if spoken(fund) in spoken(title.group(1))]
        held = sorted(sums & _amounts(item.matter))
        if funds and held and not item.withdrawn:
            named.append((item, f"{' '.join(held)} in the {' '.join(funds[0].split())} Fund"))
    return named[0] if len(named) == 1 else None


def _accounts(pattern: re.Pattern, text: str) -> str | None:
    """Which accounts a resolution or an item approves: `advance`, `expense`, or None for neither."""
    found = pattern.search(text)
    if not found:
        return None
    return "advance" if (found.group(1) or "").lower().startswith(("advance", "estimated")) else "expense"


def documents(stretch: str) -> list[tuple[str, str]]:
    """The documents the clerk prints in a stretch of the minutes: each one's heading line, and its words from that line to
    the next heading or the end. What stands before the first heading is no document's."""
    headings = list(_DOCUMENT_RE.finditer(stretch))
    return [(" ".join(heading.group(0).split()), stretch[heading.start():following.start() if following else len(stretch)])
            for heading, following in zip(headings, [*headings[1:], None])]


def _document_item(matters: _Matters, own: Mapping[str, Sequence[set[str]]], words: str) -> tuple[int, float, str] | None:
    """The one item a document of the consent agenda's stretch is: its place, its score there by its matter, and what named
    it. The rules of the matter name it; failing them, an amount or a case number that no other item prints (`own`)."""
    scores = matters.scores(words)
    found = _by_matter(matters, words, scores)
    if found:
        return found[0].place, scores[found[0].place], found[2]
    for name, held in own.items():
        named = {place: tokens for place, tokens in _named(_TOKENS[name](words), held).items()
                 if scores[place] >= TEXT_FLOOR and not matters.items[place].withdrawn and not _nameless(words, matters.items[place])}
        if len(named) == 1:
            (place, tokens), = named.items()
            return place, scores[place], f"{' '.join(tokens)}, {scores[place]:.3f}"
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
    consent_units = [unit for unit in members if opening[unit].role == "consent_block"]

    # The documents the consent agenda's vote adopted: of each item one of them is, its best score there, the document's
    # heading and what named the item in it.
    matters = _matters(agenda)
    own_tokens = {AMOUNT: [_amounts(item.matter) - COMMON_AMOUNTS for item in agenda],
                  CASE_NUMBER: [_cases(item.matter) for item in agenda]}
    adopted: dict[int, dict[int, tuple[float, str]]] = {unit: {} for unit in consent_units}
    for unit, of_unit in adopted.items():
        for heading, document in documents(text[opening[unit].start:opening[unit].declared_end]):
            named = _document_item(matters, own_tokens, document)
            if named and named[1] > of_unit.get(named[0], (0.0, ""))[0]:
                of_unit[named[0]] = named[1], f"{heading}: {named[2]}"

    taken: dict[int, tuple[_Item, str, str]] = {}                 # unit -> its item, the method, the evidence
    named_by: dict[int, set[str]] = {}                            # unit -> the tokens that named its item
    several: dict[int, list[tuple[str, list[int], str]]] = {}     # unit -> each method that named two or more
    series: dict[int, tuple[_Item, str, str]] = {}                # unit -> the item its telling words name
    refused: dict[int, tuple[str, str]] = {}                      # unit -> why its link by words is not proposed
    by_words: dict[int, tuple[str, list[float]]] = {}             # unit -> its text and each item's score
    candidates: dict[int, tuple[Candidate, ...]] = {}             # unit -> its best-scoring items, reported, deciding nothing

    def printed_better(unit: int, item: _Item, words: str) -> tuple[str, str] | None:
        """Why a unit that introduces a document is not the vote on `item`: a document the consent agenda's vote adopted
        holds the item's matter better than the unit's words do, by `TEXT_LEAD`; or None."""
        if CONSENT_DOCUMENT not in REFUSALS or opening[unit].introductions == 0:
            return None
        score = matters.scores(words)[item.place]
        for best, evidence in (of_unit[item.place] for of_unit in adopted.values() if item.place in of_unit):
            if best - score >= TEXT_LEAD:
                return CONSENT_DOCUMENT, f"item {item.ids[0]} at {score:.3f}, and {best:.3f} in the consent vote's {evidence}"
        return None

    def by_words_alone(unit: int, place: int, method: str, evidence: str) -> tuple[_Item, str, str] | None:
        """The link by words of `unit` to the item at `place`, or None when a refusal takes it (and `refused` says why)."""
        words, scores = by_words[unit]
        found = _refused(scores[place], words, agenda[place], own_pairs[place]) or printed_better(unit, agenda[place], words)
        if found:
            refused[unit] = found
            return None
        return agenda[place], method, evidence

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
                         if (held_words[place] >= TEXT_FLOOR or held_words[place] == max(held_words))
                         and not (NO_OWN_NAME in REFUSALS and COMMON_AMOUNTS.issuperset(found)
                                  and _nameless(words, agenda[place]))}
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

    # An item an amount or a lead by words named gives way to the one the rules of the matter name; but not where the
    # amount stands in a second document of the unit, whose votes alone it names.
    for unit, (item, method, _evidence) in list(taken.items()):
        if method not in (AMOUNT, TEXT) or (unit in named_by and any(
                _token_after(passages, text, unit, vote, method, named_by[unit]) for vote in members[unit])):
            continue
        named = _by_matter(matters, unit_text(passages, text, unit))
        if named and named[0] is not item and TEXT + named[1] in MATTER_RULES:
            taken[unit] = named[0], TEXT + named[1], named[2]
            named_by.pop(unit, None)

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

    # The rules of an item's matter, for each unit that no token and no lead by words gave an item: what agenda
    # order or the series rule chose gives way to them.
    left = {unit: unit_text(passages, text, unit) for unit in members if unit not in consent_units and unit not in firm}
    accounts = {unit: _accounts(_UNIT_ACCOUNTS_RE, words) for unit, words in left.items()
                if all(vote.role != "unanimous_consent" for vote in _unit_votes(passages, unit))}
    for unit, words in left.items():
        found = None
        if opening[unit].introductions == 0:
            # A bare motion introduces no document: its own words are read, and not the matters disposed of before it.
            named = _by_matter(matters, opening[unit].motion_text or "") if TEXT + MOTION in MATTER_RULES else None
            found = named and (named[0], TEXT + MOTION, named[2])
        else:
            if AMOUNT + FUND in MATTER_RULES:
                named = _by_fund(matters, words)
                found = named and (named[0], AMOUNT + FUND, named[1])
            kind = accounts.get(unit)
            if not found and TEXT + ACCOUNT in MATTER_RULES and kind and list(accounts.values()).count(kind) == 1:
                named = [item for item in matters.items if not item.consent and not item.withdrawn
                         and _accounts(_ITEM_ACCOUNTS_RE, item.matter) == kind]
                found = (named[0], TEXT + ACCOUNT, f"the one item of employees' {kind} accounts") if len(named) == 1 else None
            if not found:
                named = _by_matter(matters, words)
                found = named and TEXT + named[1] in MATTER_RULES and (named[0], TEXT + named[1], named[2])
        why = found and printed_better(unit, found[0], words)
        if why:
            taken.pop(unit, None)
            refused[unit] = why
        elif found:
            taken[unit] = found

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

    # An item another unit took was pulled from the consent agenda, by whatever method.
    pulled = {item.place for item, _method, _evidence in taken.values()}
    block = [item for item in agenda if item.consent and not item.withdrawn and item.place not in pulled]
    stretches = disposing_stretches(passages, text)
    disposing = [_scores(_words(stretch), item_words, weight) for stretch in stretches]
    # What the minutes list under a heading of disposition, before the first document printed whole after it; and the
    # words of every roll call but the consent agenda's: both by the items' matter.
    listed = [matters.scores(_DOCUMENT_RE.split(stretch, maxsplit=1)[0]) for stretch in stretches]
    rolls = [matters.scores(unit_text(passages, text, unit)) for unit in members if unit not in consent_units]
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
            stretch = tuple(
                StretchItem(item_id=agenda[place].ids[0], other_rows=agenda[place].ids[1:], evidence=evidence)
                for place, (score, evidence) in sorted(adopted[unit].items())
                if not agenda[place].consent and place not in pulled
                and not any(scores[place] >= TEXT_FLOOR for scores in listed)
                and not any(score - scores[place] < TEXT_LEAD for scores in rolls))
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
            proposals[vote.index] = replace(proposals[vote.index], stretch=stretch)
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
