"""Read each vote's own passage from the text of Birmingham's minutes.

`read_passages(text)` gives one `VotePassage` for each vote `parse_minutes(text)` reads, in
the text's order: where the vote's own stretch of the minutes begins and ends, the passage
its document is printed in, the number and the opening of that document, the motion, what
the presiding officer declared, the declared result, the part the vote played (a value of
`votes.vote_role`) and the vote that opened its document. Pure: no database, no network.
`parse_minutes` and `own_number` are not changed. The daily path calls this module in one
place, `raw_votes_from_parse` in `docket.adapters.granicus`, which asks `passage_columns` once for
each meeting's minutes text (plan `birmingham-vote-passages`, M2); the matcher of plan
`birmingham-vote-linking-pilot` reads `VotePassage`. `passage_columns(text)` is what is to be
stored of each vote, the one reading the daily ingest and the operator's backfill share (plan
`birmingham-vote-passages`: M1 builds it, M2 and M3 call it): the passage as `stored_text` gives
it, its offsets, the caption, the motion, the declaration, the role, the index of the vote that
opened its document and `READER_VERSION`, the name of the reader's rules as they stand, changed
whenever a rule changes so that rows read by an older reader can be told.

How the minutes print a vote. A document is introduced (`The following resolution was
introduced by Councilmember ...:`), printed whole under its heading line (`RESOLUTION NO.
1264-10`), moved, and voted on: the tally is an `Ayes:` line and a `Nays:` line. After the
tally one sentence says what was decided: `The vote was then announced by the City Clerk,
whereupon the Presiding Officer declared the resolution adopted.` That sentence, the
declaration, stands after the `Nays:` line, so a vote's own stretch runs from the end of the
declaration of the vote before to the end of its own declaration, and takes text from both
sides of its tally.

A field that was not read says so and is never guessed: `number`, `caption`, `motion_text`,
`declared_text` and `declared_result` are None, `role` is `unknown`, `unit` is -1.

The rules, in the order they are applied to each vote.

A page stamp is a line the minutes print at each page break, the date and the page number
in either order (`AUG 24 2010 233`, `234 AUG 24 2010`, `APR 12, 2016 39`). It is found on
whole lines of the minutes and left out of every stretch before the stretch is read.

The declaration is looked for from the end of the vote's tally to 400 characters after it,
or to the next vote's `Ayes:` label when that is nearer: the words `Presiding Officer
declared`, then at most 300 characters up to the first full stop that white space or the end
follows. The full stop of `No.` does not end it (`Resolution No. 12`). Where the clerk
printed no full stop, it ends with the line whose last word is the result (`adopted`,
`granted`, `carried`, `denied`, `failed`, `lost`) when the next line begins with a capital
letter.

The span of a vote runs from the end of the declaration of the vote before (from the end of
that vote's tally when no declaration was read for it, from the start of the text for the
first vote) to the vote's own `Ayes:` label.

The role and the declared result are read from the declaration (`_role_and_result`).
The result is always the declaration's. The role is the motion's where the declaration
says only that a document was adopted or not and the motion was something else, and where
the declaration names no kind of motion at all (below).

An introduction line begins `The following resolution(s)` or `The following ordinance(s)`,
the noun in either case (`The following Resolution was introduced`), or `The following item
was picked up from the table` (`items were`). A vote whose span holds one opens a document, and its passage begins at the last such line
of the span (at the first for the consent agenda's vote, which introduces many); the passage
of a vote that opens nothing begins where its span does. A passage ends at the vote's
`Ayes:` label. An `Ayes:` label inside the span is a tally `parse_minutes` did not read
(`Nays Roberson`, with no colon); the passage then holds another vote's words, and
`unread_tallies` counts such labels so that a reader of the passage can tell.

A document the clerk printed with no introduction line, straight after the declaration before
(plan `birmingham-vote-passages`, M1; clips 714 and 1008), opens a document all the same when
its heading line is the first heading of the span, begins within 400 characters of the span's
start, and what the span holds before it is nothing, or ends with a full stop and holds no
motion words: a note of the clerk's may stand between (`Councilmember Scales returned and took
her seat as a Councilmember.`), but not a motion, after which a printed document is the one
the motion adopts as amended, and not the middle of a sentence, where a heading is a citation
(`which had been printed as RESOLUTION NO. 9-15 in the agenda`). The passage of such a vote
begins at its heading line, and it has no introduction.

The number of a vote that opens a document is the first heading line of its passage: a
document quotes other documents, and the last heading may be one it quotes. The consent
agenda's vote has no number of its own. A heading the clerk printed with underscores after
its number (`ORDINANCE NO. 10-93_`), or before it and after it (`ORDINANCE NO. _1896-G__`,
`RESOLUTION NO. __2069-16___`; plan `birmingham-vote-passages`, M1), is read as the number
without them: the line is cleaned before the headings are read, and the passage keeps the
minutes' own words.

A vote that opens nothing has a number in one case (plan
`birmingham-vote-linking-pilot-rematch`, M2): its motion is `to adopt the resolution as
amended as follows:` and the clerk prints the document again under the number it was
adopted by. The first heading after those words is the vote's number, and the headings
after them its heading numbers; it still opens nothing and keeps its unit.

The caption is the opening of the document: from its first heading line (with none, from
the end of the introduction line) to the first full stop that ends a line.

The motion is the sentence of the passage's last 1,500 characters that holds the last `made
a motion`, `made a substitute motion`, `moved` or `called for the vote on`, to the end of
the passage, cut at 600 characters; when the sentence is so long that the cut would take
those words, it begins at their line.

The motion clause and its kind (plan `birmingham-vote-linking-pilot-rematch`, M1). The
clause runs from the last motion words of the passage that stand before the limit, to the
limit; the limit is the end of the first `as amended as follows:`, `the following
resolution:` or `the following ordinance:` of the passage, after which the clerk prints a
document, or the passage's end. The kind is read from the clause with its quoted words
(from the first opening to the last closing double quotation mark) left out, since a title
says `to amend` of the code and not of the motion: the earliest of unanimous consent
(`unanimous consent be`), adoption (`to adopt`, `be adopted`, `its adoption`), amend (`to
amend`, `to amended`, `be amended`), defer (to defer, delay, refer, table, continue, hold
or carry, or be so), reconsider (`to reconsider`, `be reconsidered`, `to override`),
substitute (`to substitute`) and procedural (`executive session`, `to go into`, `to
recess`, `to adjourn`, `to suspend`, and the management of the floor, plan
`birmingham-vote-passages`, M1: `to cut off debate`, `to close debate`, `to call the
question`, `to challenge the ruling` of the chair). With no motion words, or none of these,
it is None.

The role, again. Where the declaration reads as an adoption (`the ordinance NOT adopted`)
and the motion's kind is another, the role is the motion's: the clerk declares a failed
motion to amend an ordinance in the words of a failed ordinance. The declaration's role
stands for the consent agenda's block and for the denial form, whose declaration speaks
of the `application` (decision `0166`). Where the declaration's role is `unknown` (`the
motion adopted`, `the original motion to approve the ordinance adopted`, or nothing read)
or `procedural` (a motion's declaration that names none of the kinds: `the motion to be
reconsider adopted`, `the motion to override the Veto adopted`) and the motion has a
kind, the role is the motion's (M2). A motion to override a veto is read `reconsider`: the
roles have no value for it. A declaration that names its motion's kind stands.

The unit is the index of the vote that opened this vote's matter. A vote whose span holds
an introduction line opens its document and is its own unit. A procedural vote has none.
Any other vote is a motion with no document introduced before it, and its unit is read
from what the motion names. A title is the words after `a resolution` or `an ordinance`
(not `a resolution be`, `as`, `was` or `is`), cut at the closing quotation mark before
`be`, at `which motion`, at `upon the roll` or at `be referred`, `deferred`, `amended`,
`adopted` or `reconsidered`; its key is the first 60 of its letters and digits, in small
letters, and fewer than 20 are no key. The key is the first the motion clause gives, or
failing that the last the span gives before the clause. A named number is `Resolution
No.` or `Ordinance No.` and a number in the motion clause. With a key or a named number,
the unit is that of the nearest earlier vote, the consent agenda's block apart, whose
passage holds the key in its letters and digits or whose heading numbers hold the number;
with no such vote, the vote opens its own matter (`opens_document` is true, the unit is
its own index, and it has no introduction or caption; its number, and its one heading
number, is the number the motion names, or it has none). With neither, the unit is
the current matter: the unit of the most recent vote that has one, where a vote that opens
a document is the current matter from then on, a procedural one included. So the second
vote of a unanimous-consent pair, which only moves `said resolution`, reaches the document
through the first; a motion to go into executive session after a resolution is tied to
nothing; and a floor motion to refer a named ordinance is not tied to the resolution
before it.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass

from docket.analysis.minutes_parser import parse_minutes
from docket.analysis.vote_resolution_extractor import _HEADING_RE, heading_numbers

# The values of the CHECK on `votes.vote_role` (migration 053_vote_link_reasons).
ROLES = ("adoption", "unanimous_consent", "amend", "substitute", "defer", "reconsider",
         "consent_block", "procedural", "unknown")

DECLARATION_REACH = 400
HEADING_REACH = 400   # how far into its span a document printed with no introduction line may begin
MOTION_REACH = 1500
MOTION_MAX = 600
CAPTION_MAX = 400
# The name of the reader's rules as they stand, written to `votes.passage_reader`; changed
# whenever a rule of this module changes.
READER_VERSION = "vote_passage/2"
# The consent agenda's block is stored as its first and last CONSENT_KEEP characters.
CONSENT_KEEP = 3000


@dataclass(frozen=True)
class VotePassage:
    """What the minutes print for one vote. Every offset is an offset in the minutes text."""

    index: int                    # the vote's place among parse_minutes(text).votes
    span_start: int               # where the vote's own stretch begins: the end of the declaration before
    start: int                    # where the passage begins: its introduction line, or span_start
    end: int                      # the vote's tally_start
    declared_end: int             # where the vote's own stretch ends: the end of its declaration,
                                  # or of its tally when none was read
    text: str                     # the passage, minutes[start:end], page-stamp lines removed
    opens_document: bool
    introductions: int            # how many introduction lines the span holds
    unread_tallies: int           # `Ayes:` labels inside the span: tallies parse_minutes did not read
    heading_numbers: tuple[str, ...]
    number: str | None
    caption: str | None
    motion_text: str | None
    declared_text: str | None
    declared_result: str | None   # 'passed', 'failed' or None
    role: str                     # a value of ROLES
    unit: int                     # index of the vote that opened this vote's matter; -1 for none
    motion_kind: str | None       # the kind of the motion clause, a value of ROLES, or None


_PAGE_STAMP_RE = re.compile(
    r"^[ \t]*(?:\d{1,4}[ \t]+)?[A-Z]{3,9}\.?[ \t]+\d{1,2},?[ \t]+\d{4}(?:[ \t]+\d{1,4})?[ \t]*$\n?",
    re.MULTILINE,
)
# The sentence ends at a full stop that white space or the end follows, or, where the clerk
# printed none, at the end of a line whose last word is the result when the next line begins
# with a capital letter (`declared the\nordinance adopted\nCouncilmember Tate absented herself.`).
_DECLARATION_RE = re.compile(
    r"Presiding\s+Officer\s+declared\s+(.{0,300}?)"
    r"(?:(?<![Nn][Oo])\.(?=\s|\Z)"
    r"|(?:(?<=adopted)|(?<=granted)|(?<=carried)|(?<=denied)|(?<=failed)|(?<=lost))[ \t]*\n(?=[A-Z]))",
    re.DOTALL)
_AYES_LABEL_RE = re.compile(r"\bAyes?:", re.IGNORECASE)
_INTRODUCTION_RE = re.compile(
    r"^[ \t]*The following (?:(?i:resolution|ordinance)s?\b|items? (?:was|were) picked up from the table)[^\n]*",
    re.MULTILINE)
# A heading line whose number the clerk printed with underscores after it (`ORDINANCE NO. 10-93_`)
# or on both sides of it (`ORDINANCE NO. _1896-G__`).
_UNDERSCORED_HEADING_RE = re.compile(
    r"^([ \t]*(?:RESOLUTION|ORDINANCE)[ \t]+NO\.[ \t]*)_*([^\n_]*?[\dA-Za-z])_*[ \t]*$", re.MULTILINE)
# After these words the clerk prints the document again, under the number it was adopted by.
_AS_AMENDED_RE = re.compile(r"as\s+amended\s+as\s+follows\s*:", re.IGNORECASE)
_LEADING_WORDS_RE = re.compile(r"^(?:(?:the|said|above)\s+)+", re.IGNORECASE)
_FAILED_RE = re.compile(r"\bnot\s+adopted\b|\bnot\s+granted\b|\blost\b|\bfailed\b|\bdenied\b", re.IGNORECASE)
_PASSED_RE = re.compile(r"\badopted\b|\bgranted\b|\bcarried\b", re.IGNORECASE)
# ` and the above resolution adopted`: the document's own clause after a motion's.
_DOCUMENT_CLAUSE_RE = re.compile(
    r"\sand\s+(?:(?:the|said|above)\s+)*(?:resolution|ordinance)s?\b", re.IGNORECASE)
_DEFER_RE = re.compile(r"\bmotion\s+to\s+(?:defer|delay|refer|table|continue|hold|carry)\b", re.IGNORECASE)
_MOTION_RE = re.compile(
    r"made\s+a\s+(?:substitute\s+)?motion|\bmoved\b|called\s+for\s+the\s+vote\s+on", re.IGNORECASE)
# After these words the clerk prints a document, which is no part of the motion.
_CLAUSE_LIMIT_RE = re.compile(
    r"(?:as\s+amended\s+as\s+follows|the\s+following\s+(?:resolution|ordinance))\s*:", re.IGNORECASE)
_QUOTED_RE = re.compile(r"[“\"].*[”\"]", re.DOTALL)
_MOTION_KINDS = (
    ("unanimous_consent", re.compile(r"\bunanimous\s+consent\s+be\b", re.IGNORECASE)),
    ("adoption", re.compile(r"\bto\s+adopt\b|\bbe\s+adopted\b|\b(?:its|their|the)\s+adoption\b", re.IGNORECASE)),
    ("amend", re.compile(r"\bto\s+amend(?:ed)?\b|\bbe\s+amended\b", re.IGNORECASE)),
    ("defer", re.compile(
        r"\bto\s+(?:defer|delay|refer|table|continue|hold|carry)\b"
        r"|\bbe\s+(?:deferred|delayed|referred|tabled|continued|held|carried)\b", re.IGNORECASE)),
    ("reconsider", re.compile(r"\bto\s+reconsider\b|\bbe\s+reconsidered\b|\bto\s+override\b", re.IGNORECASE)),
    ("substitute", re.compile(r"\bto\s+substitute\b", re.IGNORECASE)),
    ("procedural", re.compile(
        r"\bexecutive\s+session\b|\bto\s+go\s+into\b|\bto\s+recess\b|\bto\s+adjourn\b|\bto\s+suspend\b"
        r"|\bto\s+cut\s+off\s+debate\b|\bto\s+close\s+debate\b|\bto\s+call\s+the\s+question\b"
        r"|\bto\s+challenge\s+the\s+ruling\b",
        re.IGNORECASE)),
)
_TITLE_RE = re.compile(r"\ban?\s+(?:resolution|ordinance)\b(?!\s+(?:be|as|was|is)\b)", re.IGNORECASE)
_TITLE_END_RE = re.compile(
    r"”\s*,?\s*be\b|\s+which\s+motion|\s+and\s+upon\s+the\s+roll|\bupon\s+the\s+roll\b"
    r"|\bbe\s+(?:referred|deferred|amended|adopted|reconsidered)\b", re.IGNORECASE)
_NAMED_NUMBER_RE = re.compile(r"\b(?:Resolution|Ordinance)\s+No\.\s*(\d+-[\dA-Z]+)\b", re.IGNORECASE)
_NOT_KEY_RE = re.compile(r"[^a-z0-9]")
KEY_MAX = 60
KEY_MIN = 20
_SENTENCE_END_RE = re.compile(r"\.\s")
# A full stop that ends a line; the full stop of an initial (`Jeffrey V.`) does not.
_CAPTION_END_RE = re.compile(r"(?<!\s[A-Z])\.[ \t]*\n")
_SPACE_RE = re.compile(r"\s+")


def _single_spaced(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip()


class _Minutes:
    """A minutes text and its page-stamp lines, so that a stretch can be read without them."""

    def __init__(self, text: str):
        self.text = text
        self.stamps = [match.span() for match in _PAGE_STAMP_RE.finditer(text)]

    def stretch(self, start: int, end: int) -> tuple[str, list[int], list[int]]:
        """`text[start:end]` with the page-stamp lines left out, and where each kept piece
        begins in the stretch and in the minutes."""
        pieces, at, origins, at_clean, clean = [], [], [], 0, start
        for stamp_start, stamp_end in self.stamps:
            if stamp_end <= start or stamp_start >= end:
                continue
            if stamp_start > clean:
                pieces.append(self.text[clean:stamp_start])
                at.append(at_clean)
                origins.append(clean)
                at_clean += stamp_start - clean
            clean = stamp_end
        if clean < end:
            pieces.append(self.text[clean:end])
            at.append(at_clean)
            origins.append(clean)
        return "".join(pieces), at, origins


def _offset(position: int, at: list[int], origins: list[int]) -> int:
    """The offset in the minutes of a position in a stretch read without its page stamps."""
    piece = bisect_right(at, position) - 1
    return origins[piece] + position - at[piece]


def _clause_result(clause: str) -> str | None:
    if _FAILED_RE.search(clause):
        return "failed"
    if _PASSED_RE.search(clause):
        return "passed"
    return None


def _role_and_result(declared: str | None) -> tuple[str, str | None]:
    """The part a vote played and what was declared of it, from the declaration's words.

    With no declaration the role is `unknown` and nothing was declared. Leading `the`,
    `said` and `above` are left out. A clause is failed when it says `not adopted`, `not
    granted`, `lost`, `failed` or `denied`, and otherwise passed when it says `adopted`,
    `granted` or `carried`.

    A declaration that begins `motion to` or `substitute motion` is a motion's. When it
    does not speak of unanimous consent and goes on ` and the above resolution adopted`,
    the vote decided the document, and the result is that last clause's. Otherwise it is
    a motion for unanimous consent, to amend, to substitute, to defer (defer, delay, refer,
    table, continue, hold, carry), to reconsider, or, failing each, procedural.

    `resolutions` or `ordinances`, in the plural, is the consent agenda's block; in the
    singular an adoption. Anything else is `unknown`, with whatever result its words give.
    """
    if declared is None:
        return "unknown", None
    said = _LEADING_WORDS_RE.sub("", declared)
    low = said.lower()
    if low.startswith(("motion to", "substitute motion")):
        if "unanimous consent" not in low:
            clauses = list(_DOCUMENT_CLAUSE_RE.finditer(said))
            if clauses:
                return "adoption", _clause_result(said[clauses[-1].start():])
        if "unanimous consent" in low:
            role = "unanimous_consent"
        elif "motion to amend" in low:
            role = "amend"
        elif "motion to substitute" in low:
            role = "substitute"
        elif _DEFER_RE.search(said):
            role = "defer"
        elif "motion to reconsider" in low:
            role = "reconsider"
        else:
            role = "procedural"
        return role, _clause_result(said)
    if low.startswith(("resolutions", "ordinances")):
        return "consent_block", _clause_result(said)
    if low.startswith(("resolution", "ordinance")):
        return "adoption", _clause_result(said)
    return "unknown", _clause_result(said)


def _caption(passage: str) -> str | None:
    heading = _HEADING_RE.search(passage)
    if heading:
        start = heading.start()
    else:
        start = _INTRODUCTION_RE.match(passage).end()
    stop = _CAPTION_END_RE.search(passage, start)
    end = stop.start() + 1 if stop else len(passage)
    caption = _single_spaced(passage[start:end])[:CAPTION_MAX].rstrip()
    return caption or None


def _motion(passage: str) -> str | None:
    floor = max(0, len(passage) - MOTION_REACH)
    found = None
    for found in _MOTION_RE.finditer(passage, floor):
        pass
    if found is None:
        return None
    start = 0
    for stop in _SENTENCE_END_RE.finditer(passage, 0, found.start()):
        start = stop.end()
    if len(_single_spaced(passage[start:found.end()])) > MOTION_MAX:
        # A sentence so long that the cut would take the motion's own words: from their line.
        start = passage.rfind("\n", 0, found.start()) + 1
    return _single_spaced(passage[start:])[:MOTION_MAX].rstrip()


def _motion_clause(passage: str) -> tuple[int, int] | None:
    """Where the motion clause begins and ends in the passage, or None with no motion words."""
    limit = _CLAUSE_LIMIT_RE.search(passage)
    end = limit.end() if limit else len(passage)
    found = None
    for found in _MOTION_RE.finditer(passage, 0, end):
        pass
    if found is None:
        return None
    return found.start(), end


def _motion_kind(clause: str) -> str | None:
    """The kind whose words stand earliest in the clause, its quoted words left out."""
    bare = _QUOTED_RE.sub(" ", clause)
    first = None
    for kind, pattern in _MOTION_KINDS:
        found = pattern.search(bare)
        if found and (first is None or found.start() < first[0]):
            first = (found.start(), kind)
    return first[1] if first else None


def _headings(passage: str) -> tuple[str, ...]:
    """The numbers on the heading lines of a passage, an underscore after a number left out."""
    return tuple(heading_numbers(_UNDERSCORED_HEADING_RE.sub(r"\1\2", passage)))


def _letters(text: str) -> str:
    return _NOT_KEY_RE.sub("", text.lower())


def _title_keys(text: str) -> list[str]:
    """The key of each title the text names, in the text's order."""
    keys = []
    for title in _TITLE_RE.finditer(text):
        rest = text[title.end():]
        stop = _TITLE_END_RE.search(rest)
        key = _letters(rest[:stop.start()] if stop else rest)[:KEY_MAX]
        if len(key) >= KEY_MIN:
            keys.append(key)
    return keys


def _named(span: str, clause: tuple[int, int] | None) -> tuple[str | None, str | None]:
    """The key and the number of the matter a motion names, each None when it names none."""
    if clause is None:
        return None, None
    words = span[clause[0]:clause[1]]
    keys = _title_keys(words)
    key = keys[0] if keys else None
    if key is None:
        before = _title_keys(span[:clause[0]])
        key = before[-1] if before else None
    number = _NAMED_NUMBER_RE.search(words)
    return key, number.group(1) if number else None


def read_passages(text: str) -> list[VotePassage]:
    """One `VotePassage` for each vote of `parse_minutes(text).votes`, in the text's order."""
    votes = parse_minutes(text).votes
    minutes = _Minutes(text)
    passages: list[VotePassage] = []
    letters: dict[int, str] = {}   # the letters and digits of a passage, kept once asked for
    own_end = 0          # where the vote before stopped: the end of its declaration, or of its tally
    current = -1         # the current matter: the unit of the most recent vote that has one
    for index, vote in enumerate(votes):
        # The declaration, after the tally.
        reach = vote.block_end + DECLARATION_REACH
        if index + 1 < len(votes):
            reach = min(reach, votes[index + 1].tally_start)
        after, at, origins = minutes.stretch(vote.block_end, min(reach, len(text)))
        declaration = _DECLARATION_RE.search(after)
        declared_text = _single_spaced(declaration.group(1)) if declaration else None
        declared_end = vote.block_end
        if declaration:
            # The end of the sentence, not of the line end a sentence with no full stop was cut at.
            ends = declaration.start() + len(declaration.group(0).rstrip())
            declared_end = _offset(ends - 1, at, origins) + 1
        declared_role, declared_result = _role_and_result(declared_text)

        # The span, and the passage inside it.
        span_start = own_end
        span, at, origins = minutes.stretch(span_start, vote.tally_start)
        introductions = list(_INTRODUCTION_RE.finditer(span))
        opens = bool(introductions)
        begins = 0
        if opens:
            begins = (introductions[0] if declared_role == "consent_block" else introductions[-1]).start()
        else:
            # A document printed with no introduction line, straight after the declaration before.
            heading = _HEADING_RE.search(span)
            if heading and heading.start() <= HEADING_REACH:
                before = span[:heading.start()].rstrip()
                if (before == "" or before.endswith(".")) and not _MOTION_RE.search(before):
                    opens, begins = True, heading.start()
        passage = span[begins:]
        start = _offset(begins, at, origins) if opens else span_start

        # The motion's kind, and the role: the motion's where the declaration says only `adopted`.
        clause = _motion_clause(passage)
        motion_kind = _motion_kind(passage[clause[0]:clause[1]]) if clause else None
        role = declared_role
        if motion_kind is not None and (
                declared_role in ("unknown", "procedural")
                or (declared_role == "adoption" and "application" not in declared_text.lower())):
            role = motion_kind

        numbers = _headings(passage) if opens else ()
        is_block = role == "consent_block"
        number = numbers[0] if numbers and not is_block else None
        caption = _caption(passage) if opens and not is_block else None

        if opens:
            unit = -1 if role == "procedural" else index
            current = index
        elif role == "procedural":
            unit = -1
        else:
            key, named_number = _named(passage, clause)
            if key is None and named_number is None:
                unit = current
            else:
                unit = -1
                for earlier in reversed(passages):
                    if earlier.role == "consent_block":
                        continue
                    matter = earlier.unit if earlier.unit >= 0 else (earlier.index if earlier.opens_document else -1)
                    if matter < 0:
                        continue
                    if key is not None and earlier.index not in letters:
                        letters[earlier.index] = _letters(earlier.text)
                    if ((key is not None and key in letters[earlier.index])
                            or (named_number is not None and named_number in earlier.heading_numbers)):
                        unit = matter
                        break
                if unit < 0:
                    # The motion names a matter no earlier vote holds: it opens its own,
                    # under the number the motion names.
                    opens, unit = True, index
                    if named_number is not None:
                        numbers, number = (named_number,), named_number
            if unit >= 0:
                current = unit
        if not opens:
            # The document printed again after the motion, under its number.
            amended = _AS_AMENDED_RE.search(passage)
            if amended:
                numbers = _headings(passage[amended.end():])
                number = numbers[0] if numbers else None

        passages.append(VotePassage(
            index=index, span_start=span_start, start=start, end=vote.tally_start,
            declared_end=declared_end, text=passage, opens_document=opens,
            introductions=len(introductions), unread_tallies=len(_AYES_LABEL_RE.findall(span)),
            heading_numbers=numbers, number=number,
            caption=caption, motion_text=_motion(passage), declared_text=declared_text,
            declared_result=declared_result, role=role, unit=unit, motion_kind=motion_kind,
        ))
        own_end = declared_end
    return passages


def stored_text(passage: VotePassage) -> str:
    """The passage's text as `votes.passage` stores it: whole, or for the consent agenda's block
    its first and last `CONSENT_KEEP` characters with ` [... N characters ...] ` between, N the
    characters left out, when the text is longer than twice `CONSENT_KEEP`."""
    text = passage.text
    if passage.role != "consent_block" or len(text) <= 2 * CONSENT_KEEP:
        return text
    left_out = len(text) - 2 * CONSENT_KEEP
    return f"{text[:CONSENT_KEEP]} [... {left_out} characters ...] {text[-CONSENT_KEEP:]}"


def passage_columns(text: str) -> list[dict]:
    """What is stored of each vote of `read_passages(text)`, one dict per vote in the text's order.

    The keys: `index`, `passage` (`stored_text`), `passage_start` and `passage_end` (the
    passage's offsets into the minutes text, whole even where the stored text is capped),
    `caption`, `motion_text`, `declared_text`, `vote_role` (the role), `unit_index` (the index
    of the vote that opened this vote's document; None where the vote is its own unit or has
    none) and `passage_reader` (`READER_VERSION`). The daily ingest and the backfill store these
    and nothing else of a reading (plan `birmingham-vote-passages`, M1).
    """
    rows = []
    for passage in read_passages(text):
        rows.append({
            "index": passage.index,
            "passage": stored_text(passage),
            "passage_start": passage.start,
            "passage_end": passage.end,
            "caption": passage.caption,
            "motion_text": passage.motion_text,
            "declared_text": passage.declared_text,
            "vote_role": passage.role,
            "unit_index": None if passage.unit < 0 or passage.unit == passage.index else passage.unit,
            "passage_reader": READER_VERSION,
        })
    return rows
