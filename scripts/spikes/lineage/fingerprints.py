"""Fingerprint rules of plan `birmingham-matter-linking-measured`, M2.

A fingerprint is an identifier read from an agenda item's text that a link
between two items can be built from. There are four: a case ID, an instrument
mention (an ordinance or resolution number with the role the item gives it),
a code section (with a role), and a held-over note. Every function here is
pure: text in, tuples out. Nothing opens a file or a database.

The rules are the ones the plan writes under Interfaces and Dependencies;
``selfcheck.py`` runs the plan's nine worked examples against them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

SAME_MATTER = "same_matter"
CITES = "cites"

_WS_RE = re.compile(r"\s+")

_CASE_RE = re.compile(r"\b(ZAC|SUB|EEN|NOP)\s?(\d{4})\s?-\s?(\d{1,6})\b")
_INSTRUMENT_RE = re.compile(
    r"\b(Ordinance|Resolution)\s+(?:No\.?|Number)\s*(\d{1,5}-\d{2,4})\b",
    re.IGNORECASE,
)
_SECTION_RE = re.compile(r"\bSection\s+(\d{1,2})-(\d{1,3})-(\d{1,3})\b", re.IGNORECASE)
_TITLE_CHAPTER_RE = re.compile(
    r"\bTitle\s+(\d{1,2})\b[^.;]{0,160}?\bChapter\s+(\d{1,3})\b"
    r"(?:[^.;]{0,80}?\bSection\s+(\d{1,3})\b)?",
    re.IGNORECASE,
)
_HELD_OVER_RE = re.compile(
    r"held\s+over\s+from\s+(\d{1,2})/(\d{1,2})/(\d{4})\s+to\s+(\d{1,2})/(\d{1,2})/(\d{4})",
    re.IGNORECASE,
)

# The role of a mention is read from the 80 characters before it.
ROLE_WINDOW = 80
_VERB_RE = re.compile(r"\b(?:recall|rescind|rescission|repeal|amend)\w*", re.IGNORECASE)
_CITING_RE = re.compile(
    r"\b(?:declared\s+by|defined\s+in|pursuant\s+to|in\s+accordance\s+with|"
    r"adopted\s+by|authorized\s+by|under)\b",
    re.IGNORECASE,
)
_AS_AMENDED_RE = re.compile(r"\s*,\s*as\s+amended", re.IGNORECASE)


@dataclass(frozen=True)
class Instrument:
    kind: str  # "O" or "R"
    number: str
    role: str


@dataclass(frozen=True)
class CodeSection:
    key: str  # "CODE:t-c" or "CODE:t-c-s"
    role: str


@dataclass(frozen=True)
class HeldOver:
    from_date: date
    to_date: date


def item_text(title: str | None, description: str | None) -> str:
    """Title, a space, description; every run of white space one space."""
    return _WS_RE.sub(" ", f"{title or ''} {description or ''}").strip()


def case_ids(text: str) -> list[str]:
    """``KIND<year>-<number padded to five>``, in order, without repeats."""
    seen: list[str] = []
    for m in _CASE_RE.finditer(text):
        value = f"{m.group(1)}{m.group(2)}-{int(m.group(3)):05d}"
        if value not in seen:
            seen.append(value)
    return seen


def role_of(text: str, start: int, end: int) -> str:
    """The role of the mention at ``text[start:end]``."""
    if _AS_AMENDED_RE.match(text, end):
        return CITES
    window = text[max(0, start - ROLE_WINDOW):start]
    verbs = list(_VERB_RE.finditer(window))
    if not verbs:
        return CITES
    if _CITING_RE.search(window, verbs[-1].end()):
        return CITES
    return SAME_MATTER


def instruments(text: str) -> list[Instrument]:
    out: list[Instrument] = []
    for m in _INSTRUMENT_RE.finditer(text):
        kind = "O" if m.group(1).lower() == "ordinance" else "R"
        found = Instrument(kind, m.group(2), role_of(text, m.start(), m.end()))
        if found not in out:
            out.append(found)
    return out


def code_sections(text: str) -> list[CodeSection]:
    """Every code section named, one entry per key.

    A key met more than once keeps ``same_matter`` if any mention has it.
    """
    roles: dict[str, str] = {}

    def note(key: str, role: str) -> None:
        if roles.get(key) != SAME_MATTER:
            roles[key] = role

    for m in _SECTION_RE.finditer(text):
        key = f"CODE:{int(m.group(1))}-{int(m.group(2))}-{int(m.group(3))}"
        note(key, role_of(text, m.start(), m.end()))
    for m in _TITLE_CHAPTER_RE.finditer(text):
        key = f"CODE:{int(m.group(1))}-{int(m.group(2))}"
        if m.group(3):
            key += f"-{int(m.group(3))}"
        note(key, role_of(text, m.start(), m.end()))
    return [CodeSection(k, r) for k, r in roles.items()]


def held_over(text: str) -> list[HeldOver]:
    out: list[HeldOver] = []
    for m in _HELD_OVER_RE.finditer(text):
        try:
            found = HeldOver(
                date(int(m.group(3)), int(m.group(1)), int(m.group(2))),
                date(int(m.group(6)), int(m.group(4)), int(m.group(5))),
            )
        except ValueError:
            continue
        if found not in out:
            out.append(found)
    return out
