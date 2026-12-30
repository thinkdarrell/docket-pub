"""Is a cached agenda file an agenda, and why did a stored row match no item of it.

Two rules a program applies from the stored row and the agenda's text alone,
with no database and no network; `docket.services.agenda_text` calls both for
the agenda-text command and nothing in the daily path does. The match itself
is `docket.analysis.agenda_match`'s and is not changed here.

The agenda-file check (`agenda_file_flags`) reads one cached text and returns
the flags that fit, in the order of `AGENDA_FLAGS`:

  - `same_as_minutes`: the text is, byte for byte, the meeting's cached
    minutes text. A meeting whose minutes are not given is not asked.
  - `reads_as_minutes`: the text holds a roll-call tally (a line that begins
    `Ayes:` and one that begins `Nays:`), or the words `upon the roll being
    called` (across a line break too), or a line that is `RESOLUTION NO.` and
    a number with, somewhere after it, the word `adopted` or `adoption`.
  - `little_text`: fewer than 200 characters that are not white space.
  - `date_differs`: the first date printed in the first 25 lines, before the
    first item's marker, is more than one day from the meeting's date. A date
    is a month's whole name, a day and a four-digit year on one line. A text
    with no such date there is not flagged.

The codes (`row_code`) say of each unmatched row which of four things it is:

  - `addendum` (explained): a bare marker that says ADDENDUM, or a row whose
    number is above the highest number the PDF prints.
  - `clerk_note` (explained): a worded row that differs from the PDF item of
    its number, holds eight words or fewer after its marker, and none of its
    words of five characters or more is a word of that item's title or body.
  - `gap` (unexplained): a row whose number the PDF does not print though it
    is at or below the PDF's highest.
  - `differs` (unexplained): every other worded row that differs.

Words are runs of letters and digits, compared in lower case; the stored text
is read with its mis-decoded signs mended, as the match reads it.

Plan `birmingham-item-text-2008-2023`, M2.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import date

from docket.analysis import agenda_match
from docket.analysis.agenda_parser import _ITEM_MARKER_RE

SAME_AS_MINUTES = "same_as_minutes"
READS_AS_MINUTES = "reads_as_minutes"
LITTLE_TEXT = "little_text"
DATE_DIFFERS = "date_differs"
AGENDA_FLAGS = (SAME_AS_MINUTES, READS_AS_MINUTES, LITTLE_TEXT, DATE_DIFFERS)
# The flags that are listed and skip nothing unless the caller says so.
REPORT_ONLY_FLAGS = (READS_AS_MINUTES, LITTLE_TEXT, DATE_DIFFERS)

ADDENDUM = "addendum"
CLERK_NOTE = "clerk_note"
GAP = "gap"
DIFFERS = "differs"
CODES = (ADDENDUM, CLERK_NOTE, GAP, DIFFERS)
EXPLAINED = frozenset({ADDENDUM, CLERK_NOTE})
UNEXPLAINED = frozenset({GAP, DIFFERS})

# Fewer characters that are not white space than this is `little_text`.
LITTLE_TEXT_BELOW = 200
# The lines of a text in which its own date is looked for.
DATE_WITHIN_LINES = 25
# A printed date this many days from the meeting's, or fewer, is the meeting's.
DATE_DAYS_APART = 1
# A clerk's note holds at most this many words after the marker,
NOTE_WORDS_AT_MOST = 8
# and none of its words of this many characters or more is in the PDF item.
NOTE_WORD_LENGTH = 5

_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september",
           "october", "november", "december")
_DATE_RE = re.compile(
    r"\b(?P<month>" + "|".join(_MONTHS) + r")[ \t]+(?P<day>\d{1,2})(?:st|nd|rd|th)?[ \t]*,?[ \t]*(?P<year>\d{4})\b",
    re.IGNORECASE,
)
_AYES_RE = re.compile(r"^[ \t]*Ayes:", re.MULTILINE)
_NAYS_RE = re.compile(r"^[ \t]*Nays:", re.MULTILINE)
_ROLL_RE = re.compile(r"upon\s+the\s+roll\s+being\s+called", re.IGNORECASE)
_RESOLUTION_HEADING_RE = re.compile(r"^[ \t]*RESOLUTION NO\.[ \t]*\S+[ \t]*$", re.MULTILINE)
_ADOPTION_RE = re.compile(r"\badopt(?:ed|ion)\b", re.IGNORECASE)
_WORD_RE = re.compile(r"[^\W_]+")


def _reads_as_minutes(text: str) -> bool:
    if _AYES_RE.search(text) and _NAYS_RE.search(text):
        return True
    if _ROLL_RE.search(text):
        return True
    heading = _RESOLUTION_HEADING_RE.search(text)
    return heading is not None and _ADOPTION_RE.search(text, heading.end()) is not None


def printed_date(text: str) -> date | None:
    """The first date printed in the first 25 lines of `text`, before its first item marker.

    None when no line there holds a month's name, a day and a four-digit year,
    or when what it holds is no day of the calendar (`February 30, 2012`).
    """
    marker = _ITEM_MARKER_RE.search(text)
    head = text[: marker.start()] if marker else text
    for line in head.split("\n")[:DATE_WITHIN_LINES]:
        found = _DATE_RE.search(line)
        if found is None:
            continue
        try:
            return date(int(found.group("year")), _MONTHS.index(found.group("month").lower()) + 1,
                        int(found.group("day")))
        except ValueError:
            return None
    return None


def agenda_file_flags(agenda_text: str, minutes_text: str | None, meeting_date: date) -> list[str]:
    """The flags that fit one cached agenda text, in the order of `AGENDA_FLAGS`.

    `minutes_text` is the meeting's cached minutes text, or None when there is
    none to compare with. An ordinary agenda gets an empty list.
    """
    flags: list[str] = []
    if minutes_text is not None and agenda_text == minutes_text:
        flags.append(SAME_AS_MINUTES)
    if _reads_as_minutes(agenda_text):
        flags.append(READS_AS_MINUTES)
    if len("".join(agenda_text.split())) < LITTLE_TEXT_BELOW:
        flags.append(LITTLE_TEXT)
    printed = printed_date(agenda_text)
    if printed is not None and abs((printed - meeting_date).days) > DATE_DAYS_APART:
        flags.append(DATE_DIFFERS)
    return flags


def _words(text: str | None) -> list[str]:
    return [word.lower() for word in _WORD_RE.findall(text or "")]


def is_clerk_note(stored_title: str, marker: agenda_match.LeadingMarker, parsed) -> bool:
    """True when the stored text after the marker is eight words or fewer and
    none of its words of five characters or more is in the PDF item's title or body."""
    words = _words(agenda_match.mend_misdecoded(stored_title[marker.end:]))
    if len(words) > NOTE_WORDS_AT_MOST:
        return False
    item_words = set(_words(parsed.title)) | set(_words(parsed.body)) if parsed is not None else set()
    return not any(len(word) >= NOTE_WORD_LENGTH and word in item_words for word in words)


def row_code(match: agenda_match.RowMatch, parsed_items: Sequence) -> str | None:
    """The code of one unmatched row, or None for a row that is not unmatched.

    `match` is a `RowMatch` of `agenda_match.match_rows`; `parsed_items` are
    the items of the same PDF, for the highest number it prints.
    """
    if match.outcome not in agenda_match.UNMATCHED:
        return None
    if match.outcome == agenda_match.ADDENDUM_BARE:
        return ADDENDUM
    if match.outcome == agenda_match.NOT_IN_PDF:
        highest = max((int(p.item_number) for p in parsed_items), default=0)
        return ADDENDUM if int(match.marker.number) > highest else GAP
    return CLERK_NOTE if is_clerk_note(match.row.get("title") or "", match.marker, match.parsed) else DIFFERS
