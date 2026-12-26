"""Parse Birmingham council meeting minutes PDFs for attendance and votes.

Birmingham minutes follow a consistent format:
- Roll call near the top lists Present/Absent members
- A vote record is a tally: an `Ayes:` label, the names up to the next `Nays:`
  label, and the nays on that label's own line. One vote is read for each
  printed tally, in the order the minutes print them, and a tally never runs
  past another `Ayes:` label (`_parse_votes` states the rule)
- A resolution or ordinance number is a heading line (`RESOLUTION NO. 1970-25`)
  between the tally before a vote and the vote's own tally
"""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass, field

import pdfplumber
import requests

from docket.analysis.vote_resolution_extractor import own_number

logger = logging.getLogger(__name__)


PRE_VOTE_WINDOW = 1500
POST_VOTE_WINDOW = 200

CONSENT_BLOCK_PHRASES = (
    "the resolutions and ordinances introduced as consent agenda matters",
    "consent agenda matters were read by the city clerk",
    "all items on the consent agenda",
    "items on consent",
)


def _contains_consent_phrase(text: str) -> bool:
    """True if the text contains any canonical consent-block phrase."""
    lowered = text.lower()
    return any(phrase in lowered for phrase in CONSENT_BLOCK_PHRASES)


@dataclass
class AttendanceRecord:
    """Roll call attendance for a meeting."""

    present: list[str]
    absent: list[str]
    meeting_date: str | None = None


@dataclass
class ParsedVote:
    """A single vote extracted from minutes text."""

    ayes: list[str]
    nays: list[str]
    abstentions: list[str]
    result: str  # 'passed' | 'failed' | 'tabled'
    resolution_number: str | None = None
    context: str = ""        # full pre-vote window (was: trailing 200 chars)
    raw_text: str = ""       # full pre + vote block + post window
    is_likely_consent: bool = False
    # Where the vote stands in the text that was parsed (offsets into it):
    # the preamble phrase directly before the label, or the label; the vote's
    # own `Ayes:` label; the end of the last line read (`Nays:` or `Abstain`).
    block_start: int = -1
    tally_start: int = -1
    tally_end: int = -1
    block_end: int = -1
    read_by: str = ""        # votes_as_first_read only: 'block' or 'bare'


@dataclass
class MinutesParseResult:
    """Full parse result from a minutes PDF."""

    attendance: list[AttendanceRecord]
    votes: list[ParsedVote]
    full_text: str = ""
    errors: list[str] = field(default_factory=list)


def download_minutes_pdf(url: str) -> bytes | None:
    """Download a minutes PDF from a URL (follows redirects)."""
    try:
        resp = requests.get(url, timeout=30, allow_redirects=True)
        resp.raise_for_status()
        if not resp.content[:5] == b"%PDF-":
            logger.warning("URL did not return a PDF: %s", url)
            return None
        return resp.content
    except requests.RequestException as e:
        logger.error("Failed to download minutes from %s: %s", url, e)
        return None


def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract all text from a PDF."""
    pages = []
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n".join(pages)


def parse_minutes(text: str) -> MinutesParseResult:
    """Parse attendance and votes from Birmingham minutes text."""
    errors: list[str] = []
    attendance = _parse_attendance(text)
    votes = _parse_votes(text)

    return MinutesParseResult(
        attendance=attendance,
        votes=votes,
        full_text=text,
        errors=errors,
    )


# --- Attendance parsing -------------------------------------------------------

# Match "Present on Roll Call:" block followed by names, then optionally "Absent:"
_ROLL_CALL_RE = re.compile(
    r"Present\s+on\s+Roll\s+Call:\s*"
    r"(?:Council\s+President\s+)?"
    r"(.*?)"
    r"(?:Absent:\s*(.*?))?"
    r"(?:\n\n|\nThe\s|\nPre-Council|\nCouncilmember\s+\w+\s+arrived)",
    re.DOTALL | re.IGNORECASE,
)


def _parse_attendance(text: str) -> list[AttendanceRecord]:
    """Extract roll call attendance records from minutes text."""
    records = []

    for match in _ROLL_CALL_RE.finditer(text):
        present_raw = match.group(1)
        absent_raw = match.group(2) or ""

        present = _extract_names(present_raw)
        absent = _extract_names(absent_raw)

        if present:
            records.append(AttendanceRecord(present=present, absent=absent))

    return records


def _extract_names(text: str) -> list[str]:
    """Extract council member last names from a block of text.

    Handles formats like:
    - "Council President Alexander"
    - "Councilmembers Gunn, Smith, Vasa"
    - "Councilmembers Gunn\n Smith\n Vasa"
    - "O'Quinn" (names with apostrophes)
    """
    # Remove role prefixes
    cleaned = re.sub(
        r"Council\s*(?:President|member|members)\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    # Remove parenthetical notes like "(Arrived as herein indicated)"
    cleaned = re.sub(r"\([^)]*\)", "", cleaned)

    # Split on commas and newlines
    parts = re.split(r"[,\n]+", cleaned)

    names = []
    for part in parts:
        name = part.strip()
        # Valid last name: starts with uppercase letter, may contain apostrophe
        if name and re.match(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$", name):
            names.append(name)

    return names


# --- Vote parsing -------------------------------------------------------------

_AYES_LABEL_RE = re.compile(r"\bAyes?:", re.IGNORECASE)
_NAYS_LABEL_RE = re.compile(r"\bNays?:", re.IGNORECASE)
# The preamble phrase, when only colons and white space stand between it and
# the place the search ends (the vote's `Ayes:` label).
_PREAMBLE_RE = re.compile(
    r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)[:\s]*\Z",
    re.IGNORECASE,
)
_PREAMBLE_REACH = 300
# What follows a label on its own line; a line may end at the end of the text.
_REST_OF_LINE_RE = re.compile(r"[ \t]*([^\n]*)(?:\n|\Z)")
# One following line that is not empty.
_NEXT_LINE_RE = re.compile(r"[ \t]*([^\n]+)(?:\n|\Z)")
_ABSTAIN_LINE_RE = re.compile(r"[ \t]*Abstain(?:ing|ed)?:[ \t]*([^\n]*)(?:\n|\Z)", re.IGNORECASE)
_NAME_RE = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")


def _only_names(text: str) -> bool:
    """True when the text holds a token and every token is name-shaped."""
    tokens = [token.rstrip(",.") for token in re.split(r"[,\s]+", text.strip()) if token]
    return bool(tokens) and all(_NAME_RE.match(token) for token in tokens)


def _is_none(text: str) -> bool:
    return text.strip().rstrip(".").lower() == "none"


def _result(ayes: list[str], nays: list[str]) -> str:
    # Ties go to passed in Birmingham (the president breaks them).
    return "failed" if len(nays) > len(ayes) else "passed"


def _parse_votes(text: str) -> list[ParsedVote]:
    """Extract the vote records of minutes text, one for each printed tally, in the order of the text.

    A tally begins at an `Ayes:` label that does not lie inside a tally
    already read, and its ayes run to the next `Nays:` label; with no `Nays:`
    label after it there is no vote. A tally never runs past another `Ayes:`
    label: when one stands before the `Nays:` label there is no vote from
    this label, unless only white space stands between that repeated label
    and the `Nays:` label and the text before it is only names; then the ayes
    end at the repeated label, which belongs to this tally.

    The nays are what follows the `Nays:` label on its own line. Only when
    nothing but spaces and tabs follows it there is the next line looked at,
    and that line is the nays only when it is `None` or only names; otherwise
    the vote has no nays and ends at its `Nays:` line. An `Abstain` line
    directly after the last nays line is read on its own line too. A line may
    end at the end of the text. A tally with no aye and no nay is no vote.
    """
    votes: list[ParsedVote] = []
    consumed = 0
    labels = list(_AYES_LABEL_RE.finditer(text))
    for index, label in enumerate(labels):
        if label.start() < consumed:
            continue
        nays_label = _NAYS_LABEL_RE.search(text, label.end())
        if nays_label is None:
            continue
        ayes_end = nays_label.start()
        between = [other for other in labels[index + 1:] if other.start() < nays_label.start()]
        if between:
            # White space alone after the first of them means it is the only one.
            repeated = between[0]
            if (not text[repeated.end():nays_label.start()].strip()
                    and _only_names(text[label.end():repeated.start()])):
                ayes_end = repeated.start()
            else:
                continue

        rest = _REST_OF_LINE_RE.match(text, nays_label.end())
        nays_text, end = rest.group(1), rest.end()
        if not nays_text.strip():
            following = _NEXT_LINE_RE.match(text, end)
            if following and (_is_none(following.group(1)) or _only_names(following.group(1))):
                nays_text, end = following.group(1), following.end()
        abstain = _ABSTAIN_LINE_RE.match(text, end)
        if abstain:
            end = abstain.end()

        ayes = _parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
        nays = _parse_vote_names(nays_text.strip().rstrip(","))
        abstentions = _parse_vote_names((abstain.group(1) if abstain else "").strip().rstrip(","))
        if not ayes and not nays:
            continue

        preamble = _PREAMBLE_RE.search(text, max(0, label.start() - _PREAMBLE_REACH), label.start())
        start = preamble.start() if preamble else label.start()
        # The vote's own number is its heading line, read from the whole
        # passage since the tally before and not from the stored window, so a
        # heading further back than PRE_VOTE_WINDOW is still found. The
        # minutes are cut at the end of the vote's own label, so that a
        # repeated label is not taken for the vote's own tally.
        votes.append(_vote_at(
            text, start, end, ayes, nays, abstentions,
            resolution_number=own_number(text[:label.end()]),
            tally_start=label.start(), tally_end=label.end(),
        ))
        consumed = end
    return votes


def _vote_at(text: str, start: int, end: int, ayes: list[str], nays: list[str],
             abstentions: list[str], *, resolution_number: str | None,
             tally_start: int, tally_end: int, read_by: str = "") -> ParsedVote:
    """The vote whose block is `text[start:end]`, with its stored windows."""
    pre_start = max(0, start - PRE_VOTE_WINDOW)
    post_end = min(len(text), end + POST_VOTE_WINDOW)
    raw_text = text[pre_start:post_end].strip()
    return ParsedVote(
        ayes=ayes,
        nays=nays,
        abstentions=abstentions,
        result=_result(ayes, nays),
        resolution_number=resolution_number,
        context=text[pre_start:start].strip(),
        raw_text=raw_text,
        is_likely_consent=_contains_consent_phrase(raw_text),
        block_start=start,
        tally_start=tally_start,
        tally_end=tally_end,
        block_end=end,
        read_by=read_by,
    )


# --- The reading before the tally rule ------------------------------------------

# A preamble, `Ayes:`, any text up to a line that begins `Nays:`, that line,
# and an optional `Abstain` line. Where the clerk does not print the tally so,
# the match runs on to the `Nays:` line of a later vote.
_FIRST_BLOCK_RE = re.compile(
    r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)"
    r"[:\s]*\n?"
    r"\s*Ayes?:\s*(.+?)\n"
    r"\s*Nays?:\s*(.+?)\n"
    r"(?:\s*Abstain(?:ing|ed)?:\s*(.+?)\n)?",
    re.DOTALL | re.IGNORECASE,
)

# `Ayes:` and `Nays:` on consecutive lines, without the preamble.
_FIRST_AYES_NAYS_RE = re.compile(
    r"Ayes?:\s*(.+?)\n"
    r"\s*Nays?:\s*(.+?)\n"
    r"(?:\s*Abstain(?:ing|ed)?:\s*(.+?)\n)?",
    re.IGNORECASE,
)


def votes_as_first_read(text: str) -> list[ParsedVote]:
    """The votes of minutes text as they were read before plan `birmingham-votes-end-at-their-own-tally`.

    Kept so that a stored row can be found by the words that reading stored
    for it: a row stored from a block that ran past its own tally holds a
    text no vote of `parse_minutes` has. Ingest does not call it.

    The order is that reading's and not the text's: the votes its block
    pattern read, then those its bare pattern read. Each vote's number is
    that reading's (the minutes cut at the end of the match), `block_start`
    and `block_end` are the match's start and end, `tally_start` and
    `tally_end` are the first `Ayes:` label at or after the match's start,
    and `read_by` is `block` or `bare`.
    """
    votes = []
    seen_positions: set[int] = set()

    for match in _FIRST_BLOCK_RE.finditer(text):
        seen_positions.add(match.start())
        vote = _first_read_vote(text, match, "block")
        if vote:
            votes.append(vote)

    # The bare pattern, for matches the block pattern did not already read.
    for match in _FIRST_AYES_NAYS_RE.finditer(text):
        if any(abs(match.start() - pos) < 50 for pos in seen_positions):
            continue
        seen_positions.add(match.start())
        vote = _first_read_vote(text, match, "bare")
        if vote:
            votes.append(vote)

    return votes


def _first_read_vote(text: str, match: re.Match, read_by: str) -> ParsedVote | None:
    ayes = _parse_vote_names(match.group(1).strip().rstrip(","))
    nays = _parse_vote_names(match.group(2).strip().rstrip(","))
    abstentions = _parse_vote_names((match.group(3) or "").strip().rstrip(","))
    if not ayes and not nays:
        return None
    label = _AYES_LABEL_RE.search(text, match.start())
    return _vote_at(
        text, match.start(), match.end(), ayes, nays, abstentions,
        resolution_number=own_number(text[:match.end()]),
        tally_start=label.start() if label else -1,
        tally_end=label.end() if label else -1,
        read_by=read_by,
    )


def _parse_vote_names(raw: str) -> list[str]:
    """Parse names from a vote line like 'Gunn, Smith, Vasa, Alexander'."""
    if not raw or raw.strip().lower() == "none":
        return []

    parts = re.split(r"[,\s]+", raw)
    names = []
    for part in parts:
        name = part.strip().rstrip(",.")
        if name and re.match(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$", name):
            names.append(name)
    return names
