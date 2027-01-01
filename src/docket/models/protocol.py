"""Adapter protocol and raw dataclasses for cross-platform municipal data."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time
from typing import Protocol


@dataclass(frozen=True)
class RawMeeting:
    """A meeting as returned by a platform adapter, before DB persistence."""

    external_id: str
    municipality_slug: str
    title: str
    meeting_date: date
    meeting_type: str  # the body: 'council' | 'committee' | 'planning' | 'board' | 'other'
    agenda_url: str | None
    minutes_url: str | None
    video_url: str | None
    source_url: str
    start_time: time | None = None
    duration_s: int | None = None  # recording length in seconds, when the source states it


@dataclass(frozen=True)
class RawMinutesFile:
    """A Minutes file a source lists, and the event it is attached to.

    The event is where the source filed it, which is not always the meeting
    the file is the minutes of; `docket.services.minutes_votes` pairs a file
    to a meeting by the date its own first page prints.
    """

    file_id: str
    url: str
    event_external_id: str  # the external id of the meeting made from that event
    event_date: date


@dataclass(frozen=True)
class RawAgendaItem:
    """An agenda item as returned by a platform adapter."""

    external_id: str
    meeting_external_id: str
    item_number: str | None
    title: str
    description: str | None
    section: str | None  # 'Consent Agenda', 'New Business', etc.
    is_consent: bool
    sponsor: str | None
    video_timestamp_seconds: float | None = None


@dataclass
class RawVote:
    """A vote as returned by a platform adapter."""

    external_id: str
    meeting_external_id: str
    agenda_item_external_id: str | None
    result: str  # 'passed' | 'failed' | 'tabled'
    yeas: int | None
    nays: int | None
    abstentions: int | None
    member_votes: list[dict] = field(default_factory=list)
    # Each dict: {"member": "...", "vote": "yea|nay|abstain|absent"}
    source: str = "api"  # 'video_ocr' | 'minutes_text' | 'api' | 'manual'
    confidence: str = "high"  # 'high' | 'medium' | 'low'
    resolution_number: str | None = None
    match_context: str | None = None
    raw_text: str | None = None
    # The vote's own passage of the minutes as the reader of a vote's own passage read it
    # (`docket.analysis.vote_passage.passage_columns`; plan `birmingham-vote-passages`, M2):
    # the passage (the consent agenda's block capped), its offsets into the minutes text, the
    # document's caption, the motion's words, the declaration's words, the role (a value of
    # `votes.vote_role`), the place from 0 in the meeting's list of the vote that opened this
    # vote's document (None where the vote opened its own or has none), and the reader's
    # version. Each None where the reader gave nothing; only the Granicus adapter fills them.
    passage: str | None = None
    passage_start: int | None = None
    passage_end: int | None = None
    caption: str | None = None
    motion_text: str | None = None
    declared_text: str | None = None
    vote_role: str | None = None
    unit_index: int | None = None
    passage_reader: str | None = None


class AgendaNotReady(Exception):
    """The source has not published this meeting's agenda yet.

    Raised by an adapter's ``fetch_agenda_items``; the caller leaves the
    meeting to be asked again, and does not take it for an empty agenda.
    """


class MunicipalSourceAdapter(Protocol):
    """Contract every platform adapter must implement."""

    municipality_slug: str

    def list_meetings(self, since: date | None = None) -> list[RawMeeting]: ...

    def fetch_agenda_items(self, meeting: RawMeeting) -> list[RawAgendaItem]: ...

    def fetch_minutes_text(self, meeting: RawMeeting) -> str | None: ...

    def fetch_votes(self, meeting: RawMeeting) -> list[RawVote]: ...
