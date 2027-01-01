"""Vote-related dataclasses."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_SAYS_FAILED = re.compile(r"\b(failed|denied)\b", re.IGNORECASE)
_SAYS_NOT_DECIDED = re.compile(r"\b(tabled|held\s+over|laid\s+over|withdrawn)\b", re.IGNORECASE)


@dataclass(frozen=True)
class MemberVote:
    """A single council member's position on a single vote."""

    member_name: str
    position: str  # "yea" | "nay" | "abstain" | "absent"
    council_member_id: int | None = None


@dataclass(frozen=True)
class AgendaItemLink:
    """A single link between a vote and an agenda item, with link-level metadata.

    Stored in the vote_agenda_items join table. One vote can have many links
    (consent block) or one (substantive). is_active=False marks a "ghost"
    link kept for audit only — items pulled from a consent agenda before
    the vote.
    """

    id: int
    agenda_item_id: int
    item_number: str | None
    title: str
    is_consent: bool
    association_type: str  # 'explicit' | 'consent_named' | 'consent_implicit' | 'positional'
    match_method: str | None
    match_confidence: float
    excerpt_context: str | None
    provisional: bool
    is_manual: bool
    is_active: bool


@dataclass(frozen=True)
class Vote:
    """A persisted vote row, with N:M agenda-item links attached."""

    id: int
    meeting_id: int
    external_id: str | None
    result: str  # 'passed' | 'failed' | 'tabled'
    yeas: int | None
    nays: int | None
    abstentions: int | None
    source: str  # 'video_ocr' | 'minutes_text' | 'api' | 'manual'
    confidence: str  # 'high' | 'medium' | 'low'
    header_result: str | None
    needs_review: bool
    review_reason: str | None
    resolution_number: str | None = None
    video_timestamp: float | None = None
    agenda_links: list[AgendaItemLink] = field(default_factory=list)
    member_votes: list[MemberVote] = field(default_factory=list)
    # What a minutes reader stores (`votes.minutes_reader` and the four columns beside it);
    # None on a row from any other writer. `minutes_page_url` is not a column: the page's
    # query builds it from the meeting's minutes link with `page_link`.
    minutes_reader: str | None = None
    source_page: int | None = None
    caption: str | None = None
    motion_text: str | None = None
    declared_text: str | None = None
    minutes_page_url: str | None = None
    # What Birmingham's passage reader stores of the vote's part (`votes.vote_role`; `role_label`
    # below prints it) and the vote that opens its unit (`votes.unit_vote_id`; None for the opener
    # itself); None on a row no passage reader read (plan `birmingham-vote-rematch`, M3).
    vote_role: str | None = None
    unit_vote_id: int | None = None

    @property
    def active_links(self) -> list[AgendaItemLink]:
        return [link for link in self.agenda_links if link.is_active]

    @property
    def is_consent_block(self) -> bool:
        return any(link.association_type.startswith("consent_") for link in self.active_links)

    @property
    def has_provisional_links(self) -> bool:
        return any(link.provisional for link in self.active_links)

    @property
    def primary_link(self) -> AgendaItemLink | None:
        active = self.active_links
        return active[0] if len(active) == 1 else None

    @property
    def excluded_links(self) -> list[AgendaItemLink]:
        return [link for link in self.agenda_links if not link.is_active]


def vote_label(result: str, declared_text: str | None) -> str:
    """The declaration when the row has one, else the stored result."""
    return declared_text or result


def vote_tone(result: str, declared_text: str | None) -> str:
    """How a page colours a vote: 'pass', 'fail', or '' for neither.

    'fail' when the result is failed or the declaration says failed or denied;
    '' when the declaration says tabled, held over, laid over or withdrawn, or the
    result is neither passed nor failed; 'pass' when the result is passed otherwise.
    Each word is matched whole, ignoring case. The first that applies decides, so a
    motion to deny that carried (result passed, "the waiver denied") is 'fail': the
    tone is about the thing voted on, as the declaration is.
    """
    declared = declared_text or ""
    if result == "failed" or _SAYS_FAILED.search(declared):
        return "fail"
    if _SAYS_NOT_DECIDED.search(declared) or result != "passed":
        return ""
    return "pass"


# What a page prints for `votes.vote_role`, the part a vote played for its item (plan
# `birmingham-vote-rematch`, M3). The adoption is the vote the item's page is about and gets
# no line; `unknown` (the reader could not tell) and NULL (no reader read the row) say
# nothing, so nothing is printed. The words are the role's, never the result's: `vote_label`
# and `vote_tone` above read `result` and `declared_text` alone.
ROLE_LABELS = {
    "unanimous_consent": "Motion for unanimous consent",
    "amend": "Motion to amend",
    "substitute": "Substitute motion",
    "defer": "Motion to defer",
    "reconsider": "Motion to reconsider",
    "consent_block": "Consent agenda vote",
    "procedural": "Procedural motion",
}

# The roles that say the vote was not the one that adopted the item. The consent agenda's
# vote adopted its items, so it is not among them; neither is `adoption`, nor `unknown` or
# NULL, which say nothing either way.
NOT_THE_ADOPTION = frozenset({"unanimous_consent", "amend", "substitute", "defer", "reconsider", "procedural"})


def role_label(vote_role: str | None) -> str:
    """The words a page prints before a vote's result for the part it played.

    '' for `adoption`, `unknown`, NULL and any role the mapping does not name.
    """
    return ROLE_LABELS.get(vote_role, "")


def not_the_adoption(vote_role: str | None) -> bool:
    """True when the role says this vote did not adopt the item: the item page then prints
    "This was not the vote that adopted the item." under the banner of a prevailing vote.

    False for `adoption` and `consent_block`, and for `unknown` and NULL, of which nothing
    is said (source or silence).
    """
    return vote_role in NOT_THE_ADOPTION


def page_link(url: str | None, page: int | None) -> str | None:
    """url with any fragment removed and '#page=<page>' added; None unless both are given."""
    if not url or page is None:
        return None
    return f"{url.split('#', 1)[0]}#page={page}"
