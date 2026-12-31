"""Parse Birmingham council agenda PDFs into structured items.

The Granicus AgendaViewer page serves a PDF for upcoming meetings (before
a clip_id is assigned). Each agenda item is introduced by a marker: the
word ITEM in capitals, a number, and a full stop, with an optional prefix on
the same line. The forms the clerk writes:

    ITEM N.                  — substantive, non-consent
    P ITEM N.                — substantive, first reading or set aside
    (ph) ITEM N.             — with a public hearing
    P(ph) ITEM N.            — both; also written `P (ph) ITEM N.`
    CONSENT ITEM N.          — on the consent agenda
    CONSENT(ph) ITEM N.      — consent with a public hearing; also written
                               `CONSENT (ph) ITEM N.`
    ADDENDUM ITEM N.         — added after the agenda was printed; the word
                               (also misspelt ADDENUM) may stand before `P`
                               or `CONSENT`
    CONSENT ITEM N .         — a space before the full stop
    CONSENT ITEM N           — no full stop, only at the end of a line

Item body extends from the marker to the next marker, and ends sooner at one
of the clerk's closing headings or the closing note; a section heading left
at its end belongs to the next section and is dropped. Page headers of the
form "Agenda – Month DD, YYYY N" appear between items as noise and must
be stripped. Sponsor is the content of "(Submitted by ...)".

This module is the pre-recording counterpart to `minutes_parser.py`, which
parses the post-meeting minutes PDF for votes and attendance.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from docket.analysis.minutes_approval import MONTH_PATTERN, is_adoption_title


# Item marker. Group `prefix` is everything the clerk writes before the word
# ITEM on the same line; group `num` is the item number. Every form:
#   ITEM N.   P ITEM N.   (ph) ITEM N.   P(ph) ITEM N.   P (ph) ITEM N.
#   CONSENT ITEM N.   CONSENT(ph) ITEM N.   CONSENT (ph) ITEM N.
#   ADDENDUM ITEM N.   ADDENUM ITEM N.   ADDENDUM P ITEM N.
#   ADDENDUM CONSENT ITEM N.   CONSENT ITEM N .   CONSENT ITEM N<end of line>
# The rules, each pinned in tests/unit/test_agenda_parser.py:
#   - the prefix is part of the match, so it is never left on the body before;
#   - the parts of the prefix are separated by spaces and tabs only, so a
#     prefix never reaches back over a line break ("Appendix P" / "ITEM 5.");
#   - `P` is a prefix only when the character before it is not a letter or
#     digit ("MAP ITEM 5." keeps its MAP);
#   - case is ignored in the prefix and not in the word ITEM, so "pursuant to
#     Item 5. The Director" in a body is not a marker;
#   - the full stop may follow spaces or tabs; with no full stop the marker
#     must end its line, so "as amended by CONSENT ITEM 28 of the budget" is
#     not a marker.
# The marker is not anchored to the start of a line: two markers in the
# agendas of 2024 to 2026 carry scanning damage in front ("ONSENT ITEM 12.").
_ITEM_MARKER_RE = re.compile(
    r"(?P<prefix>(?i:"
    r"(?:ADDEND?UM[ \t]+)?"
    r"(?:(?:(?<![A-Za-z0-9])P|CONSENT)[ \t]*)?"
    r"(?:\([ \t]*ph[ \t]*\)[ \t]*)?"
    r"))"
    r"\bITEM[ \t]+(?P<num>\d+)(?:[ \t]*\.|(?=[ \t]*(?:\n|$)))"
)

# The clerk's fixed headings, compared with a whole stripped line. They are a
# fixed list and not "any line in capitals": weed-lot and vehicle lists inside
# an item end in lines of capitals (street names, "BANFILL TRACT") that are
# the item's own text.
#
# A closing heading ends the body: nothing after it belongs to the item. The
# last of them is the title line of an addendum page, which some agendas
# append after the closing note; the items on that page are found by their
# own markers, the cut applies inside one item's body only.
_CLOSING_HEADINGS = frozenset({
    "OLD AND NEW BUSINESS",
    "PRESENTATIONS",
    "REQUEST FROM THE PUBLIC",
    "ADJOURNMENT",
    "REGULAR MEETING OF THE COUNCIL",
})

# The closing note lists matters withdrawn; it ends the body the same way.
_CLOSING_NOTE_START = "NOTE: The following matters were withdrawn"

# A section heading left at the end of a body introduces the next section and
# is dropped; the same words inside a body are the item's and are kept.
_SECTION_HEADINGS = frozenset({
    "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS",
    "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE",
    "CONSIDERATION OF CONSENT AGENDA",
    "COMMUNICATIONS FROM THE CITY CLERK",
    "ADDENDUM",
})

# Page header lines like "Agenda – May 19, 2026 12". The em-dash variants
# (– U+2013, — U+2014, plain hyphen) all appear in the wild depending on
# how the PDF was generated.
_PAGE_HEADER_RE = re.compile(
    r"^[ \t]*Agenda\s*[–—\-]\s*\w+\s+\d+,\s*\d{4}\s+\d+[ \t]*$",
    re.MULTILINE,
)

# Sponsor: capture text inside (Submitted by ...). Stops at the first
# closing paren so "(Recommended by ...)" isn't accidentally included.
_SPONSOR_RE = re.compile(r"\(Submitted\s+by\s+([^)]+?)\)", re.IGNORECASE)

# Title is the body up to the first parenthetical metadata (Submitted by /
# Recommended by). For the few items with no such parenthetical, title is
# the entire body.
_TITLE_CUTOFF_RE = re.compile(
    r"\s*\((?:Submitted|Recommended)\s+by\b",
    re.IGNORECASE,
)

# A wrapped continuation of the minutes-approval line holds nothing but more
# dates: day numbers, separators, "and", and month names.
_DATE_CONTINUATION_RE = re.compile(
    rf"^(?:\d|[\s,&.\-–—]|\band\b|\b(?:{MONTH_PATTERN})\b)+$",
    re.IGNORECASE,
)


_YEAR_AT_END_RE = re.compile(r"\b(?:19|20)\d{2}\.?$")


@dataclass
class ParsedAgendaItem:
    """A single agenda item extracted from the agenda PDF."""

    item_number: str
    title: str
    body: str
    sponsor: str | None
    is_consent: bool


def parse_agenda(text: str) -> list[ParsedAgendaItem]:
    """Extract agenda items from agenda PDF text.

    Returns items in agenda order. Empty list if no markers found.
    """
    if not text:
        return []

    markers = list(_ITEM_MARKER_RE.finditer(text))
    if not markers:
        return []

    items: list[ParsedAgendaItem] = []
    for i, m in enumerate(markers):
        prefix = m.group("prefix") or ""
        item_number = m.group("num")
        is_consent = "consent" in prefix.lower()

        # Body: from end of this marker to start of next (or end of text)
        body_start = m.end()
        body_end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
        raw_body = text[body_start:body_end]

        body = _clean_body(raw_body)
        title = _extract_title(body)
        sponsor = _extract_sponsor(body)

        items.append(
            ParsedAgendaItem(
                item_number=item_number,
                title=title,
                body=body,
                sponsor=sponsor,
                is_consent=is_consent,
            )
        )

    return items


def item_sections(text: str) -> dict[str, str | None]:
    """The section heading each item of an agenda stands under, by item number.

    A heading line is a line that, stripped of spaces and tabs, is exactly one
    of the clerk's section headings (`_SECTION_HEADINGS`); the same words
    inside a line of a body are the item's own. An item's section is the last
    heading line before its marker, or None when none stands before it. The
    items are those `parse_agenda` finds, in the order of the text; a number
    met twice keeps its first section.

    The consent agenda's heading stands in the order of business, before the
    first item, and another heading follows it, so no item is under it: a
    consent item is known by its marker. Plan `birmingham-vote-linking-pilot`,
    M3; nothing in the daily path calls this.
    """
    if not text:
        return {}
    headings: list[tuple[int, str]] = []
    offset = 0
    for line in text.split("\n"):
        stripped = line.strip(" \t")
        if stripped in _SECTION_HEADINGS:
            headings.append((offset, stripped))
        offset += len(line) + 1

    sections: dict[str, str | None] = {}
    section: str | None = None
    upcoming = 0
    for marker in _ITEM_MARKER_RE.finditer(text):
        while upcoming < len(headings) and headings[upcoming][0] < marker.start():
            section = headings[upcoming][1]
            upcoming += 1
        sections.setdefault(marker.group("num"), section)
    return sections


def parse_minutes_approval(text: str) -> str | None:
    """Return the un-numbered preamble line by which the council adopts earlier
    minutes, e.g. "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026".

    Only the preamble (before the first item marker) is searched, so approval
    wording inside an item body is never mistaken for it. A long date list
    that wraps is rejoined. None if absent — most weeks the agenda carries
    only "MINUTES NOT READY".
    """
    if not text:
        return None

    first_item = _ITEM_MARKER_RE.search(text)
    preamble = text[: first_item.start()] if first_item else text

    lines = preamble.split("\n")
    for i, line in enumerate(lines):
        if not is_adoption_title(line):
            continue
        approval = line.strip()
        for following in lines[i + 1:]:
            # A line that already ends in a year is finished; only a list left
            # hanging (no year yet, or a trailing separator) continues below.
            if _YEAR_AT_END_RE.search(approval):
                break
            if not following.strip():
                continue
            if not _DATE_CONTINUATION_RE.match(following.strip()):
                break
            approval = f"{approval} {following.strip()}"
        return re.sub(r"\s+", " ", approval)
    return None


def _clean_body(raw: str) -> str:
    """Strip page-header noise, end the body where the item ends, and
    normalize whitespace."""
    # Remove page header lines
    cleaned = _PAGE_HEADER_RE.sub("", raw)
    cleaned = "\n".join(_own_lines(cleaned.split("\n")))
    # Collapse runs of internal whitespace (incl. PDF-induced line breaks
    # mid-sentence) to single spaces, then trim.
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _own_lines(lines: list[str]) -> list[str]:
    """The lines of a raw body that are the item's own: everything before the
    first closing heading or closing note, less any section headings (and
    empty lines) left at the end."""
    own: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped in _CLOSING_HEADINGS or stripped.startswith(_CLOSING_NOTE_START):
            break
        own.append(line)
    while own and (not own[-1].strip() or own[-1].strip() in _SECTION_HEADINGS):
        own.pop()
    return own


def _extract_title(body: str) -> str:
    """Title is the body up to the first sponsor/recommendation parenthetical."""
    match = _TITLE_CUTOFF_RE.search(body)
    if match:
        return body[: match.start()].strip()
    return body


def _extract_sponsor(body: str) -> str | None:
    """Capture the contents of `(Submitted by ...)`. Returns None if absent."""
    match = _SPONSOR_RE.search(body)
    if not match:
        return None
    # Normalize whitespace (PDFs often inject mid-name line breaks)
    return re.sub(r"\s+", " ", match.group(1)).strip()
