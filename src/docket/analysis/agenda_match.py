"""Match one meeting's stored agenda rows to the items of its agenda PDF.

An archived Birmingham council meeting holds two shapes of stored row. A
"player row" came from the labels on the city's video player: its title begins
with the clerk's marker (`CONSENT ITEM 13.`, a line break, then text the
player cut at about 255 characters) and it has no description. A "PDF row"
came from the agenda PDF: its title holds no marker and it has a description.
This module says, for each stored row, which item of the parsed PDF it is,
and what the row would hold if the PDF's text were written onto it. It reads
no database and no network; `docket.services.agenda_text` owns the reads.

The rules, each pinned in tests/unit/test_agenda_match.py:

  - A row whose title begins with a marker is matched by the number in that
    marker and then confirmed by text: the stored text after the marker,
    reduced to lower-case letters and digits, must contain the first 40 such
    characters of the PDF item's title (all of it when shorter) and agree with
    it from there to the end of the shorter. Anything stored before the point
    of agreement is the clerk's note (`WITHDRAWN`, `[REVISED ...]`).
  - A row that is only a marker is matched by number alone, except a marker
    that says ADDENDUM: the council adds such items on the floor and the
    number alone does not say which.
  - A row with a description and no marker is a PDF row, matched to the
    parsed item of its own `item_number`.
  - A row with no description and no marker (`ROLL CALL`) is not an item.
  - A PDF that prints one number twice cannot be matched by number at all.

A row with a marker takes the marker's path whether or not it has a
description, so a player row the text was already written onto is matched
again by its marker and never by its `item_number`, which on such a row is
its position in the player's list and not the printed number.

Plan `birmingham-items-match-city-documents`, M3.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

PDF_ROW = "pdf_row"
NOT_AN_ITEM = "not_an_item"
NOT_IN_PDF = "not_in_pdf"
ADDENDUM_BARE = "addendum_bare"
MATCHED_NUMBER_ONLY = "matched_number_only"
MATCHED_TEXT = "matched_text"
TEXT_DIFFERS = "text_differs"
TAIL_DIFFERS = "tail_differs"

OUTCOMES = (
    PDF_ROW, NOT_AN_ITEM, NOT_IN_PDF, ADDENDUM_BARE,
    MATCHED_NUMBER_ONLY, MATCHED_TEXT, TEXT_DIFFERS, TAIL_DIFFERS,
)
# A marker row the PDF's text can be written onto, and one it cannot.
MATCHED = frozenset({MATCHED_TEXT, MATCHED_NUMBER_ONLY})
UNMATCHED = frozenset({NOT_IN_PDF, ADDENDUM_BARE, TEXT_DIFFERS, TAIL_DIFFERS})

NUMBER_TWICE = "number twice in PDF"

# How many normalised characters of the PDF title must be found in the stored
# text before the two are compared to the end of the shorter.
HEAD_LENGTH = 40

# How far into the first line of a stored title a marker may begin: the clerk
# writes words in front of it (`AFTER TABLE P  ITEM 29.`).
MARKER_WITHIN = 40

# The marker at the start of a stored title. It is the agenda's marker
# (docket.analysis.agenda_parser) as the clerk types it on the video player,
# which is looser: the word ITEM in any case (`After Reconsideration Item 19`),
# a `#` before the number (`Addendum Item #41`), the full stop optional, and
# the word ADDENDUM after the number when it ends the line
# (`ITEM 76.  ADDENDUM`).
_LEADING_MARKER_RE = re.compile(
    r"(?:ADDEND?UM[ \t]+)?"
    r"(?:(?:(?<![A-Za-z0-9])P|CONSENT)[ \t]*)?"
    r"(?:\([ \t]*ph[ \t]*\)[ \t]*)?"
    r"\bITEM[ \t]+#?[ \t]*(?P<num>\d+)"
    r"(?:[ \t]*\.)?"
    r"(?:[ \t]+ADDEND?UM(?=[ \t]*$))?",
    re.IGNORECASE,
)
_ADDENDUM_RE = re.compile(r"ADDEND?UM", re.IGNORECASE)


@dataclass(frozen=True)
class LeadingMarker:
    """The marker a stored title begins with."""

    number: str
    marker: str
    is_addendum: bool
    start: int
    end: int


@dataclass
class RowMatch:
    """One stored row's outcome. `parsed` is the PDF item it was compared
    with (None when the PDF has none of its number); `marker` is None for a
    row that has no leading marker."""

    row: Mapping
    outcome: str
    parsed: object | None = None
    marker: LeadingMarker | None = None


@dataclass
class MeetingMatch:
    """`rows` holds one RowMatch per stored row, in the order given.
    `missing_items` are parsed items no stored PDF row has, in a meeting whose
    rows are PDF rows. When `skip_reason` is set nothing was matched."""

    rows: list[RowMatch] = field(default_factory=list)
    missing_items: list = field(default_factory=list)
    skip_reason: str | None = None


def leading_marker(title: str | None) -> LeadingMarker | None:
    """The marker in the first line of a stored title, or None.

    The marker may begin at most 40 characters into the line. `is_addendum`
    is true when the line says ADDENDUM (or ADDENUM) up to the marker's end.
    """
    if not title:
        return None
    first_line = title.split("\n", 1)[0]
    found = _LEADING_MARKER_RE.search(first_line)
    if found is None or found.start() > MARKER_WITHIN:
        return None
    return LeadingMarker(
        number=found.group("num"),
        marker=found.group(0),
        is_addendum=_ADDENDUM_RE.search(first_line[: found.end()]) is not None,
        start=found.start(),
        end=found.end(),
    )


def _normalised(text: str) -> tuple[str, list[int]]:
    """`text` as lower-case letters and digits only, and for each character
    kept its offset in `text`."""
    kept: list[str] = []
    offsets: list[int] = []
    for offset, char in enumerate(text):
        if char.isalnum():
            kept.append(char.lower())
            offsets.append(offset)
    return "".join(kept), offsets


def _compare(title: str, marker: LeadingMarker, parsed_title: str) -> tuple[str, int | None]:
    """Compare the stored text after the marker with a PDF item's title.

    Returns the outcome and, for `matched_text`, the offset in `title` of the
    first character that agrees.
    """
    stored, offsets = _normalised(title[marker.end:])
    wanted, _ = _normalised(parsed_title)
    head = wanted[:HEAD_LENGTH]
    if not head:
        return TEXT_DIFFERS, None
    at = stored.find(head)
    if at < 0:
        return TEXT_DIFFERS, None
    shorter = min(len(stored) - at, len(wanted))
    if stored[at:at + shorter] != wanted[:shorter]:
        return TAIL_DIFFERS, None
    return MATCHED_TEXT, marker.end + offsets[at]


def _is_bare(title: str, marker: LeadingMarker) -> bool:
    """True when nothing but the marker's line of punctuation follows it."""
    return not _normalised(title[marker.end:])[0]


def _has_description(row: Mapping) -> bool:
    return bool((row.get("description") or "").strip())


def is_heading(row: Mapping) -> bool:
    """True for a stored row with no leading marker and no description.

    `ROLL CALL` is the type case: a line of the video player's list that is
    not an item of business. This is the one statement of the rule; `match_rows`
    reads it for `not_an_item`, and the vote matcher reads it to keep such a
    row out of the rows a vote may be linked to (plan
    `birmingham-vote-links-stop-the-damage`, M2).
    """
    return leading_marker(row.get("title")) is None and not _has_description(row)


def match_rows(stored_rows: Sequence[Mapping], parsed_items: Sequence) -> MeetingMatch:
    """Give each stored row of one meeting its outcome against the parsed PDF.

    `stored_rows` are mappings with `title`, `description` and `item_number`;
    `parsed_items` are what `parse_agenda` returned.
    """
    numbers = Counter(p.item_number for p in parsed_items)
    if any(count > 1 for count in numbers.values()):
        return MeetingMatch(skip_reason=NUMBER_TWICE)
    by_number = {p.item_number: p for p in parsed_items}

    result = MeetingMatch()
    pdf_numbers: set[str] = set()
    marker_rows = 0
    for row in stored_rows:
        title = row.get("title") or ""
        marker = leading_marker(title)
        if marker is None:
            if is_heading(row):
                result.rows.append(RowMatch(row, NOT_AN_ITEM))
                continue
            number = None if row.get("item_number") is None else str(row["item_number"])
            pdf_numbers.add(number)
            result.rows.append(RowMatch(row, PDF_ROW, parsed=by_number.get(number)))
            continue

        marker_rows += 1
        parsed = by_number.get(marker.number)
        if parsed is None:
            outcome = NOT_IN_PDF
        elif _is_bare(title, marker):
            outcome = ADDENDUM_BARE if marker.is_addendum else MATCHED_NUMBER_ONLY
        else:
            outcome, _ = _compare(title, marker, parsed.title)
        result.rows.append(RowMatch(row, outcome, parsed=parsed, marker=marker))

    if pdf_numbers and not marker_rows:
        result.missing_items = [p for p in parsed_items if p.item_number not in pdf_numbers]
    return result


def _agreement_offset(title: str, marker: LeadingMarker, parsed_title: str, new_title: str) -> int:
    """Where in a matched row's stored title the PDF's text takes over.

    It is the first character that agrees, moved back over the punctuation
    the new title itself opens with (an opening quotation mark), so that mark
    is not written twice.
    """
    _, at = _compare(title, marker, parsed_title)
    opening = ""
    for char in new_title:
        if char.isalnum():
            break
        opening += char
    if opening and title[marker.end:at].endswith(opening):
        at -= len(opening)
    return at


def new_values(row: Mapping, parsed, outcome: str, enrich: Callable[[str, str | None, bool], dict]) -> dict | None:
    """What a matched row would hold once the PDF item's text is written on it.

    `enrich` is `docket.services.enrichment.enrich_agenda_item`, passed in
    because this layer may not import a service. The result holds `title`,
    `description`, `is_consent`, `sponsor`, `dollars_amount` and `topic`, the
    last four being what ingest stores for the parsed item, and nothing else:
    `item_number`, `external_id`, the video time and the AI columns are not
    this function's to give. None for an outcome with nothing to write, and
    for a PDF item with no text of its own: a title is never written empty.

    A matched player row keeps its stored title up to the point of agreement,
    byte for byte (the marker, the line break, the clerk's note), and the
    PDF's title follows. A bare marker keeps its whole stored title less
    trailing white space, then a line break, then the PDF's title.
    """
    if parsed is None or outcome not in MATCHED | {PDF_ROW}:
        return None
    if not parsed.title.strip():
        return None
    enriched = enrich(parsed.title, parsed.body, parsed.is_consent)
    pdf_title = enriched.get("clean_title") or parsed.title
    if outcome == PDF_ROW:
        title = pdf_title
    else:
        stored = row.get("title") or ""
        marker = leading_marker(stored)
        if outcome == MATCHED_NUMBER_ONLY:
            title = f"{stored.rstrip()}\n{pdf_title}"
        else:
            title = stored[: _agreement_offset(stored, marker, parsed.title, pdf_title)] + pdf_title
    return {
        "title": title,
        "description": parsed.body,
        "is_consent": parsed.is_consent,
        "sponsor": enriched.get("sponsor") or parsed.sponsor,
        "dollars_amount": enriched.get("dollars_amount"),
        "topic": enriched.get("topic"),
    }


def first_difference(stored_title: str | None, parsed_title: str | None, near: int = 20) -> dict | None:
    """Where a stored title and the PDF title it was compared with first differ.

    The two are compared as the match compares them (lower-case letters and
    digits), the stored text from the end of its marker. Where the opening of
    the PDF title is found in the stored text the comparison starts there,
    otherwise at the start of both. Returns `offset` (in the stored title)
    and `stored_near` and `pdf_near`, `near` characters either side of that
    place in each text as it is written, or None when one runs out before
    they differ.
    """
    stored_title = stored_title or ""
    parsed_title = parsed_title or ""
    marker = leading_marker(stored_title)
    start = marker.end if marker else 0
    stored, stored_at = _normalised(stored_title[start:])
    wanted, wanted_at = _normalised(parsed_title)
    head = wanted[:HEAD_LENGTH]
    begin = max(stored.find(head), 0) if head else 0
    for index in range(min(len(stored) - begin, len(wanted))):
        if stored[begin + index] != wanted[index]:
            s = start + stored_at[begin + index]
            p = wanted_at[index]
            return {
                "offset": s,
                "stored_near": stored_title[max(s - near, 0): s + near],
                "pdf_near": parsed_title[max(p - near, 0): p + near],
            }
    return None
