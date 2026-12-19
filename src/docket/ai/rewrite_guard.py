"""Checks made in code on an item and on what Stage 2 wrote about it.

A pure module: the standard library only, no database, no network. It
holds the rule for an item whose only text is its title, and the three
checks of a written line against the item's text: every dollar figure
the line carries must have exactly the value of a figure in the item's
title or description, the line must hold no bracketed placeholder
(plan `item-summaries-say-only-the-text`), and a count of ten or more
properties (or another noun of ``COUNT_NOUNS``) must be a number the
title or description states (plan `item-counts-come-from-the-text`).

Both sides of the dollar check are read by the same reader, so a form
the reader does not interpret (a scale such as "bn", a range joined by
a hyphen) reads the same wrong way on both sides or fails closed: the
worst case is a refused line, never an accepted figure the text lacks.
The check does not judge what an amount is: a ceiling or a running
total that the text states passes.

The count check does not count a list. It asks only whether the number
written stands by itself somewhere in the item's text, so a correct
count the model made itself is refused, and a wrong one whose number
happens to stand alone in the text passes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal

# A title shorter than this, with no description and no raw text, is a
# label and not a caption: nothing about consequences can be written
# from it. A longer title with no description is the city's whole
# caption and is treated as the item's text.
TITLE_ONLY_MAX_CHARS = 100


def has_no_description(item) -> bool:
    """True when the item's description and raw text are both empty
    after stripping white space, whatever the title's length."""
    description = (getattr(item, "description", None) or "").strip()
    raw_text = (getattr(item, "raw_text", None) or "").strip()
    return not description and not raw_text


def is_title_only(item) -> bool:
    """True when the item has no description and its title, stripped, is
    under ``TITLE_ONLY_MAX_CHARS`` characters."""
    title = (getattr(item, "title", None) or "").strip()
    return has_no_description(item) and len(title) < TITLE_ONLY_MAX_CHARS


@dataclass(frozen=True)
class Figure:
    """One dollar figure: ``text`` as it is written ("$1.3M"), ``value``
    as an amount of dollars (1300000)."""
    text: str
    value: Decimal


# A dollar sign, optional spaces, a number (which may begin with a decimal
# point), and an optional scale: the word million, billion or thousand
# after optional spaces, or MM, M, B or K written directly after the
# number and not followed by a letter. An unknown scale ("bn", "mil") is
# not matched, so the figure has the bare number's value.
_SIGN_FIGURE = re.compile(
    r"\$\s*(\d[\d,]*(?:\.\d+)?|\.\d+)"
    r"(?:\s*(million|billion|thousand)\b|(MM|[MBK])(?![A-Za-z]))?",
    re.IGNORECASE,
)

# An amount in words: a number, an optional scale word, and "dollar" or
# "dollars". The number must not be the tail of another number or follow
# a dollar sign.
_WORD_FIGURE = re.compile(
    r"(?<![\w$.,])(\d[\d,]*(?:\.\d+)?|\.\d+)"
    r"(?:\s+(million|billion|thousand))?\s+dollars?\b",
    re.IGNORECASE,
)

_SCALES = {
    "thousand": Decimal(1_000), "k": Decimal(1_000),
    "million": Decimal(1_000_000), "m": Decimal(1_000_000),
    "mm": Decimal(1_000_000),
    "billion": Decimal(1_000_000_000), "b": Decimal(1_000_000_000),
}

_COMMA_CENTS = re.compile(r",(\d\d)$")

_BRACKETED = re.compile(r"\[[^\]]*\]")

# A dollar sign and whatever follows it up to the next space.
_DOLLAR_SIGN = re.compile(r"\$\S*")

# A dollar sign in a written line that no number follows has no amount.
# No amount in a text is negative, so this value matches nothing.
_NO_AMOUNT = Decimal(-1)


def _number_value(number: str) -> Decimal:
    """The value of a number as written. The order is fixed: drop every
    comma at its end, then read a number with no decimal point that ends
    in a comma and exactly two digits as having those digits for cents
    (as ``docket.enrichment.dollars`` does for the stored amount), then
    remove the remaining commas."""
    number = number.rstrip(",")
    cents = None
    if "." not in number:
        m = _COMMA_CENTS.search(number)
        if m:
            cents = m.group(1)
            number = number[:m.start()]
    number = number.replace(",", "")
    return Decimal(f"{number}.{cents}" if cents is not None else number)


def _sign_figures(text: str) -> list[tuple[int, int, Figure]]:
    found = []
    for m in _SIGN_FIGURE.finditer(text):
        scale = (m.group(2) or m.group(3) or "").lower()
        value = _number_value(m.group(1)) * _SCALES.get(scale, Decimal(1))
        # With no scale the match ends at the number, whose trailing
        # commas belong to the sentence.
        written = m.group(0) if scale else m.group(0).rstrip(",")
        found.append((m.start(), m.end(), Figure(text=written, value=value)))
    return found


def _located_figures(text: str) -> list[tuple[int, Figure]]:
    """Every figure of ``text`` with the position it starts at, in order."""
    found = _sign_figures(text)
    spans = [(start, end) for start, end, _fig in found]
    for m in _WORD_FIGURE.finditer(text):
        # Words that follow a dollar-sign figure are part of it.
        if any(start <= m.start() < end for start, end in spans):
            continue
        scale = (m.group(2) or "").lower()
        value = _number_value(m.group(1)) * _SCALES.get(scale, Decimal(1))
        found.append((m.start(), m.end(), Figure(text=m.group(0), value=value)))
    return sorted(((start, fig) for start, _end, fig in found), key=lambda e: e[0])


def dollar_figures(text: str | None) -> list[Figure]:
    """Every dollar figure of ``text``, in the order written.

    A figure is a dollar sign and a number with an optional scale
    ("$1,300,000.00", "$1.3M", "$20k", "$5 million", "$.75"), or an
    amount in words ("5 million dollars", "31,000 dollars"). Words that
    follow a dollar-sign figure are part of it and are not read a second
    time. Every dollar sign followed by a number yields a figure; a
    range is not interpreted, and a scale belongs only to the figure it
    follows.
    """
    if not text:
        return []
    return [fig for _start, fig in _located_figures(text)]


def unsupported_figures(
    written: str | None, title: str | None, description: str | None,
) -> list[Figure]:
    """The figures of ``written`` whose value equals the value of no
    figure in the item's title and description, compared as ``Decimal``
    with no tolerance: a rounded figure or one with its cents dropped is
    a different value. A dollar sign in ``written`` that no number
    follows is returned too, with whatever follows it up to the next
    space as its text and a value that matches nothing.
    """
    if not written:
        return []
    given = {f.value for f in dollar_figures(f"{title or ''} {description or ''}")}
    found = [(start, fig) for start, fig in _located_figures(written)
             if fig.value not in given]
    read = {start for start, _end, _fig in _sign_figures(written)}
    for m in _DOLLAR_SIGN.finditer(written):
        if m.start() not in read:
            found.append((m.start(), Figure(text=m.group(0), value=_NO_AMOUNT)))
    return [fig for _start, fig in sorted(found, key=lambda e: e[0])]


def placeholder_brackets(text: str | None) -> list[str]:
    """Every span of ``text`` from a ``[`` to the next ``]``, in order.

    The Stage 2 prompts' examples are patterns with bracketed
    placeholders ("[Vendor] wins [amount] contract"), and a model shown
    them sometimes writes one out. Any bracketed span is returned, not a
    list of the placeholder words, so the check cannot drift from the
    prompts.
    """
    if not text:
        return []
    return _BRACKETED.findall(text)


# A count below this is not checked: the wrong counts seen were of long
# lists, and none under ten was seen wrong.
COUNT_FLOOR = 10

COUNT_NOUNS = ("properties", "parcels", "lots", "vehicles", "structures",
               "buildings", "addresses", "homes", "houses", "sites")

# A whole number, then one to four words of which the last is a counted noun.
_COUNT = re.compile(
    r"(?<![\w$.,/#-])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:[A-Za-z][A-Za-z'-]*\s+){0,3}?(?:"
    + "|".join(COUNT_NOUNS) + r")\b",
    re.IGNORECASE,
)

# A number the text states by itself: not part of an identifier, a
# street ordinal, a dollar amount, a decimal or a time.
_STATED_NUMBER = re.compile(r"(?<![\w$.,/#-])(\d{1,3}(?:,\d{3})+|\d+)(?![\w/-]|[.,:]\d)")

# A range of two whole numbers states both ends.
_STATED_RANGE = re.compile(r"(?<![\w$.,/#-])(\d+)\s*[-–]\s*(\d+)(?![\w/-]|[.,]\d)")


def _whole(number: str) -> int:
    return int(number.replace(",", ""))


def unsupported_counts(
    written: str | None, title: str | None, description: str | None,
) -> list[str]:
    """The counts of ``written`` (each as written, "97 properties") whose
    number is COUNT_FLOOR or more and is not a number the item's title
    and description state, in the order written.

    A stated number is one that stands by itself in the text, or either
    end of a range of two whole numbers ("35-40"). A number inside a
    parcel identifier ("13-26-3-00-129.000") is not stated, and a count
    written in words is not read. Nothing is counted: a list of 135
    parcels states no 135.
    """
    if not written:
        return []
    text = f"{title or ''} {description or ''}"
    stated = {_whole(m.group(1)) for m in _STATED_NUMBER.finditer(text)}
    for m in _STATED_RANGE.finditer(text):
        stated.update((int(m.group(1)), int(m.group(2))))
    return [
        m.group(0) for m in _COUNT.finditer(written)
        if _whole(m.group(1)) >= COUNT_FLOOR and _whole(m.group(1)) not in stated
    ]
