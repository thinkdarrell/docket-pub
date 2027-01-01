"""Granicus platform adapter.

Scrapes meeting data from Granicus publisher pages (used by Birmingham and
potentially other Alabama cities). Implements MunicipalSourceAdapter protocol.

Config keys (stored in municipalities.adapter_config):
    base_url:  e.g. "https://bhamal.granicus.com"
    view_id:   e.g. 2
"""

from __future__ import annotations

import logging
import re
import time
from datetime import date, datetime, time as wall_time
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from docket.adapters._helpers import classify_meeting, is_consent_item
from docket.analysis.agenda_match import (
    MATCHED,
    TAIL_DIFFERS,
    TEXT_DIFFERS,
    UNMATCHED,
    match_rows,
    new_values,
)
from docket.analysis.agenda_parser import parse_agenda, parse_minutes_approval
from docket.analysis.minutes_parser import (
    MinutesParseResult,
    download_minutes_pdf,
    extract_text_from_pdf,
    parse_minutes,
)
from docket.analysis.vote_passage import passage_columns
from docket.models.protocol import RawAgendaItem, RawMeeting, RawVote

logger = logging.getLogger(__name__)


# Granicus writes a row's hidden timestamp on its own Pacific clock: the number
# is the wall time the city lists, encoded as if the city were in Pacific time.
_GRANICUS_CLOCK = ZoneInfo("America/Los_Angeles")


def _listed_date_and_time(ts: int) -> tuple[date, wall_time | None]:
    """The date and wall-clock time a publisher row lists, from its hidden timestamp.

    Reading the number as an instant and converting it to the city's zone stores a
    time two hours late for Birmingham (issue #88). An archive row lists a date and
    no time, and its timestamp is midnight; midnight is returned as no time.
    """
    listed = datetime.fromtimestamp(ts, tz=_GRANICUS_CLOCK)
    start = listed.time().replace(microsecond=0)
    return listed.date(), (start if start != wall_time(0, 0) else None)

# Why a clip's items are the player's rows and not the agenda's text. The
# fifth reason is the match's own (`docket.analysis.agenda_match.NUMBER_TWICE`).
NO_AGENDA_LINK = "no agenda link"
AGENDA_FETCH_FAILED = "the agenda fetch failed"
AGENDA_NOT_A_PDF = "the agenda is not a PDF"
AGENDA_HAS_NO_ITEM = "no item found in the agenda"
AGENDA_UNREADABLE = "the agenda PDF could not be read"


def _no_enrichment(title: str, description: str | None, is_consent: bool) -> dict:
    """Stands where `new_values` takes the enrich function: the adapter
    returns the agenda's title as parsed, and ingest cleans it when it stores
    the item."""
    return {}


# A player label with no word ITEM that still begins with a number and a full
# stop after at most three words (`ADDENDUM 54.`); `ROLL CALL` does not.
_NUMBERED_LABEL = re.compile(r"[^\S\n]*(?:[A-Za-z()]+[^\S\n]+){0,3}\d{1,3}[^\S\n]*\.")


def _has_text(text: str) -> bool:
    return any(char.isalnum() for char in text)


_DURATION_RE = re.compile(r"^(?:(\d+)h)?\s*(?:(\d+)m)?\s*(?:(\d+)s)?$")


def parse_duration_cell(text: str) -> int | None:
    """Seconds from a publisher-page Duration cell such as ``01h 27m``.

    The live page separates the tokens with a non-breaking space, so
    whitespace is normalised first; any of the hour, minute, and second
    tokens may be absent. An empty cell, or one with no token, is None.
    """
    normalised = " ".join((text or "").split())
    match = _DURATION_RE.match(normalised)
    if not normalised or not match or not any(match.groups()):
        return None
    hours, minutes, seconds = (int(g) if g else 0 for g in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def _passage_columns(result: MinutesParseResult, meeting_external_id: str) -> list[dict] | None:
    """The reader's columns for each vote of `result`, in its order (`passage_columns` on the
    meeting's text, asked once), or None when the reader read another number of votes from the
    text than the parse holds, which is logged as a warning and fills nothing: a reader fault
    never loses a vote (plan `birmingham-vote-passages`, M2)."""
    if not result.votes:
        return None
    columns = passage_columns(result.full_text)
    if len(columns) != len(result.votes):
        logger.warning(
            "Passage reader read %d votes where the parse holds %d in the minutes of %s; "
            "no passage columns stored for this meeting",
            len(columns), len(result.votes), meeting_external_id,
        )
        return None
    return columns


def raw_votes_from_parse(result: MinutesParseResult, meeting_external_id: str) -> list[RawVote]:
    """What ingest stores for each parsed vote of a meeting's minutes, in the order of `result.votes`.

    One `RawVote` per vote: `external_id` `<meeting>-vote-<n>` with n the
    vote's place in the list from 1, the three counts, the last 200
    characters of its context as `match_context`, its `raw_text`, one
    member entry per name read (`yea`, `nay`, `abstain`) plus `absent` for
    each member the meeting's last roll call lists as absent and the vote
    does not name, and what the reader of a vote's own passage read for it
    (`docket.analysis.vote_passage.passage_columns`, asked once for the
    meeting's text; plan `birmingham-vote-passages`, M2): `passage`,
    `passage_start`, `passage_end`, `caption`, `motion_text`,
    `declared_text`, `vote_role`, `unit_index` (the place, from 0, of the
    vote that opened this vote's document) and `passage_reader`. The
    reader reads the votes `parse_minutes` reads, so its list has the
    length and order of `result.votes`; when it has not, a warning is
    logged and the nine are None on every vote. `fetch_votes` and the
    re-read of stored votes (`docket.services.minutes_reread`) both call
    this, so a vote written again is written as ingest writes it (the
    re-read's own INSERT leaves the nine to the backfill).
    """
    columns = _passage_columns(result, meeting_external_id)
    raw_votes = []
    for i, vote in enumerate(result.votes):
        member_votes = []
        for name in vote.ayes:
            member_votes.append({"member": name, "vote": "yea"})
        for name in vote.nays:
            member_votes.append({"member": name, "vote": "nay"})
        for name in vote.abstentions:
            member_votes.append({"member": name, "vote": "abstain"})

        # Mark absent members from attendance record
        if result.attendance:
            # Use the last attendance record (regular meeting, not pre-council)
            att = result.attendance[-1]
            voted_names = {n for n in vote.ayes + vote.nays + vote.abstentions}
            for name in att.absent:
                if name not in voted_names:
                    member_votes.append({"member": name, "vote": "absent"})

        read = columns[i] if columns is not None else {}
        raw_votes.append(
            RawVote(
                external_id=f"{meeting_external_id}-vote-{i + 1}",
                meeting_external_id=meeting_external_id,
                agenda_item_external_id=None,
                result=vote.result,
                yeas=len(vote.ayes),
                nays=len(vote.nays),
                abstentions=len(vote.abstentions),
                member_votes=member_votes,
                source="minutes_text",
                confidence="high",
                resolution_number=vote.resolution_number,
                match_context=vote.context[-200:] if vote.context else None,
                raw_text=vote.raw_text or None,
                passage=read.get("passage"),
                passage_start=read.get("passage_start"),
                passage_end=read.get("passage_end"),
                caption=read.get("caption"),
                motion_text=read.get("motion_text"),
                declared_text=read.get("declared_text"),
                vote_role=read.get("vote_role"),
                unit_index=read.get("unit_index"),
                passage_reader=read.get("passage_reader"),
            )
        )
    return raw_votes


class GranicusAdapter:
    """Adapter for cities using the Granicus CMS."""

    def __init__(self, municipality_slug: str, config: dict):
        self.municipality_slug = municipality_slug
        self.base_url = config["base_url"]
        self.view_id = config["view_id"]
        self.delay = config.get("delay", 1.0)

    # --- URL builders -------------------------------------------------------

    def _publisher_url(self) -> str:
        return f"{self.base_url}/ViewPublisher.php?view_id={self.view_id}"

    def _player_url(self, clip_id: int) -> str:
        return f"{self.base_url}/MediaPlayer.php?view_id={self.view_id}&clip_id={clip_id}"

    def _agenda_url(self, clip_id: int) -> str:
        return f"{self.base_url}/AgendaViewer.php?view_id={self.view_id}&clip_id={clip_id}"

    def _agenda_url_by_event_id(self, event_id: int) -> str:
        return f"{self.base_url}/AgendaViewer.php?view_id={self.view_id}&event_id={event_id}"

    def _minutes_url(self, clip_id: int) -> str:
        return f"{self.base_url}/MinutesViewer.php?view_id={self.view_id}&clip_id={clip_id}"

    def _download_url(self, clip_id: int) -> str:
        return f"{self.base_url}/DownloadFile.php?view_id={self.view_id}&clip_id={clip_id}"

    def _source_url(self, clip_id: int) -> str:
        return f"{self.base_url}/player/clip/{clip_id}?view_id={self.view_id}"

    # --- Protocol methods ---------------------------------------------------

    def list_meetings(self, since: date | None = None) -> list[RawMeeting]:
        """Scrape the Granicus publisher page for all meeting rows."""
        logger.info("Fetching %s ...", self._publisher_url())
        resp = requests.get(self._publisher_url(), timeout=60)
        resp.raise_for_status()
        return self._parse_publisher_page(resp.text, since=since)

    def _parse_publisher_page(
        self, html: str, since: date | None = None
    ) -> list[RawMeeting]:
        """Parse a Granicus ViewPublisher page into RawMeetings.

        Reads both the `#upcoming` table (events not yet recorded — keyed
        by event_id) and the `#archive` table (recorded meetings — keyed
        by clip_id). Returns the union. Split from list_meetings so unit
        tests can exercise parsing without HTTP.
        """
        soup = BeautifulSoup(html, "html.parser")
        row_pattern = re.compile(r"^(even|odd)$")
        meetings: list[RawMeeting] = []

        upcoming_table = soup.find("table", id="upcoming")
        if upcoming_table:
            for row in upcoming_table.find_all("tr", class_=row_pattern):
                meeting = self._parse_upcoming_row(row)
                if meeting is None:
                    continue
                if since and meeting.meeting_date < since:
                    continue
                meetings.append(meeting)

        archive_table = soup.find("table", id="archive")
        if not archive_table:
            tables = soup.find_all("table")
            archive_table = tables[1] if len(tables) > 1 else (tables[0] if tables else None)

        if archive_table:
            for row in archive_table.find_all("tr", class_=row_pattern):
                meeting = self._parse_archive_row(row)
                if meeting is None:
                    continue
                if since and meeting.meeting_date < since:
                    continue
                meetings.append(meeting)

        logger.info("Parsed %d meetings (both tables)", len(meetings))
        return meetings

    def fetch_agenda_items(self, meeting: RawMeeting) -> list[RawAgendaItem]:
        """Fetch agenda items for a meeting.

        An upcoming meeting (external_id of shape `event-N`) has no
        MediaPlayer page yet: its items are parsed from the agenda PDF.

        An archived meeting (a clip) has the player's index points, which
        carry the video times, and usually an agenda PDF, which carries the
        text. When the PDF gives at least one item the points are matched to
        its items by the rule of `docket.analysis.agenda_match` (the number
        in the point's marker, then the text), and what comes back is, in
        the player's order:

          - for the first point matched to a PDF item, one item with the
            PDF's title, body, sponsor and consent flag, the printed number
            as `item_number`, and the point's time and chapter id. A note
            the clerk put on the label (`WITHDRAWN`, `AFTER TABLE`) stays
            at the start of the title, with the marker, as the clerk wrote
            it. A later point matched to the same PDF item is not returned;
          - for a point that carries an item marker and matches no PDF item
            (an item added on the floor, a clerk's reworded item), the
            player row as `fetch_index_points` gives it. When the PDF has
            an item of that number and the text differs, that PDF item is
            not returned as well;
          - for a point with no item marker (`ROLL CALL`), nothing;

        then one item for each PDF item no point names, with the id
        `agenda-<clip>-<number>` and no time, and last the minutes-approval
        line. With no agenda link, a failed fetch, a body that is not a PDF,
        a PDF that cannot be read, one in which no item is found, or one
        that prints a number twice, the player's rows are returned as they
        are and the reason is logged.

        Every request is followed by the adapter's delay whether it was
        answered, answered with an error status, or not answered. A
        player-page error is raised after the pause, so a caller that goes
        on to the next meeting never sends its requests back to back.

        Plan `birmingham-items-match-city-documents`, M5.
        """
        if meeting.external_id.startswith("event-"):
            return self._fetch_agenda_items_from_pdf(meeting)

        points = self.fetch_index_points(meeting)
        try:
            parsed, text, reason = self._read_agenda_pdf(meeting)
        except Exception as e:
            # A body that begins `%PDF-` and cannot be read as one. The
            # player's rows are there to fall back on, which an upcoming
            # meeting has not; that path lets the error rise, as before.
            logger.warning(
                "Agenda PDF from %s could not be read: %s", meeting.agenda_url, e
            )
            parsed, text, reason = [], "", AGENDA_UNREADABLE
        match = match_rows(
            [{"title": p.title, "description": None, "item_number": p.item_number} for p in points],
            parsed,
        ) if reason is None else None
        if match is not None and match.skip_reason:
            reason = match.skip_reason
        if reason is not None:
            logger.info("clip %s: player rows kept: %s", meeting.external_id, reason)
            return points
        return self._clip_items(meeting, points, match.rows, parsed, text)

    def fetch_index_points(self, meeting: RawMeeting) -> list[RawAgendaItem]:
        """A clip's MediaPlayer index points, one item per point that has a time.

        The title is the point's label, `item_number` its position in the
        player's list, `external_id` its chapter id (`data-id`), and
        `video_timestamp_seconds` its time; there is no description. One
        player-page request, followed by the adapter's delay whether it was
        answered, answered with an error status, or not answered; the error
        is raised after the pause.

        `_backfill_video_timestamps` (`docket.services.ingest`) reads the
        points through this call, because it reads `ITEM N` from each label.
        """
        clip_id = int(meeting.external_id)
        url = self._player_url(clip_id)

        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
        finally:
            time.sleep(self.delay)

        soup = BeautifulSoup(resp.text, "html.parser")
        index_points = soup.find_all("div", class_="index-point")

        items = []
        for i, point in enumerate(index_points):
            timestamp = point.get("time")
            meta_id = point.get("data-id")
            description = point.get_text(strip=True)

            if timestamp is not None:
                items.append(
                    RawAgendaItem(
                        external_id=meta_id or f"{clip_id}-{i}",
                        meeting_external_id=meeting.external_id,
                        item_number=str(i + 1),
                        title=description,
                        description=None,
                        section=None,
                        is_consent=is_consent_item(description),
                        sponsor=None,
                        video_timestamp_seconds=float(timestamp),
                    )
                )

        return items

    def _clip_items(self, meeting, points, rows, parsed, text) -> list[RawAgendaItem]:
        """A clip's items from its matched points and its parsed agenda.

        `rows` is the match's outcome for each of `points`, in order.
        """
        clip_id = meeting.external_id

        # The first point matched to each PDF item, and what its title is.
        first: dict[str, int] = {}
        titles: dict[int, str] = {}
        withheld: set[str] = set()
        noted: set[str] = set()
        later_notes = 0
        for index, row in enumerate(rows):
            if row.outcome in (TEXT_DIFFERS, TAIL_DIFFERS):
                withheld.add(row.parsed.item_number)
            if row.outcome not in MATCHED:
                continue
            number = row.parsed.item_number
            if number in first and number in noted:
                continue
            values = new_values(row.row, row.parsed, row.outcome, _no_enrichment)
            if values is None:
                # A PDF item with no text of its own: the point stays a player row.
                withheld.add(number)
                continue
            # What the clerk wrote on the label besides the marker is a note.
            label_kept = values["title"][: len(values["title"]) - len(row.parsed.title)]
            note = label_kept[: row.marker.start] + label_kept[row.marker.end:]
            if number not in first:
                first[number] = index
                titles[index] = row.parsed.title
            elif not _has_text(note):
                continue
            if _has_text(note):
                # The first note the clerk wrote on any point of the item goes
                # on its title (`CONSENT ITEM 2. WITHDRAWN` on a later point),
                # with the first point's time and chapter id.
                noted.add(number)
                later_notes += first[number] != index
                titles[first[number]] = values["title"]

        items: list[RawAgendaItem] = []
        with_text = player_rows = no_marker = later = 0
        for index, (point, row) in enumerate(zip(points, rows)):
            if row.marker is None:
                if _NUMBERED_LABEL.match(point.title or ""):
                    # A numbered point with no word ITEM (`ADDENDUM 54.`): an
                    # item added on the floor, kept as the player gives it.
                    player_rows += 1
                    items.append(point)
                else:
                    no_marker += 1
            elif index in titles:
                with_text += 1
                items.append(
                    RawAgendaItem(
                        external_id=point.external_id,
                        meeting_external_id=clip_id,
                        item_number=row.parsed.item_number,
                        title=titles[index],
                        description=row.parsed.body,
                        section=None,
                        is_consent=row.parsed.is_consent,
                        sponsor=row.parsed.sponsor,
                        video_timestamp_seconds=point.video_timestamp_seconds,
                    )
                )
            elif row.outcome in UNMATCHED or row.parsed.item_number not in first:
                player_rows += 1
                items.append(point)
            else:
                later += 1

        unnamed = [
            p for p in parsed if p.item_number not in first and p.item_number not in withheld
        ]
        items.extend(self._pdf_items(meeting, f"agenda-{clip_id}", unnamed, None))
        approval = parse_minutes_approval(text)
        items.extend(self._pdf_items(meeting, f"agenda-{clip_id}", [], approval))

        logger.info(
            "clip %s: %d items with agenda text and a player time, %d player rows the "
            "agenda does not match, %d agenda items no point names, %d points with no "
            "item marker left out, %d later points of an item already taken left out "
            "(%d gave its title a note)",
            clip_id, with_text, player_rows, len(unnamed), no_marker, later, later_notes,
        )
        return items

    def _read_agenda_pdf(self, meeting: RawMeeting) -> tuple[list, str, str | None]:
        """Download the meeting's agenda PDF and parse its items.

        Returns the parsed items, the PDF's text, and None, or no items and
        the reason there are none. The request is followed by the adapter's
        delay whatever came back (a PDF, another body, an error status, no
        answer); a meeting with no agenda link makes no request and no pause.
        One helper for an upcoming meeting and for a clip, so the pause, the
        `%PDF-` check and the logging are the same for both.
        """
        if not meeting.agenda_url:
            return [], "", NO_AGENDA_LINK

        try:
            resp = requests.get(meeting.agenda_url, timeout=60, allow_redirects=True)
            resp.raise_for_status()
        except requests.RequestException as e:
            logger.error("Failed to fetch agenda PDF from %s: %s", meeting.agenda_url, e)
            return [], "", AGENDA_FETCH_FAILED
        finally:
            time.sleep(self.delay)

        if resp.content[:5] != b"%PDF-":
            logger.warning(
                "Expected PDF from %s, got %s — skipping", meeting.agenda_url, resp.content[:20]
            )
            return [], "", AGENDA_NOT_A_PDF

        text = extract_text_from_pdf(resp.content)
        parsed = parse_agenda(text)
        if not parsed:
            return [], text, AGENDA_HAS_NO_ITEM
        return parsed, text, None

    @staticmethod
    def _pdf_items(meeting: RawMeeting, id_prefix: str, parsed, approval: str | None) -> list[RawAgendaItem]:
        """Items with the agenda PDF's text and no video time: one per parsed
        item, id `<id_prefix>-<number>`, and one for the minutes-approval
        line when there is one, id `<id_prefix>-minutes-approval`.

        The minutes-approval line has no ITEM marker but the adoption sweep
        (services/minutes_adoption.py) keys off it, so it is carried as an
        un-numbered item. NULL item_number sorts it after the numbered items.
        """
        items = [
            RawAgendaItem(
                external_id=f"{id_prefix}-{p.item_number}",
                meeting_external_id=meeting.external_id,
                item_number=p.item_number,
                title=p.title,
                description=p.body,
                section=None,
                is_consent=p.is_consent,
                sponsor=p.sponsor,
                video_timestamp_seconds=None,
            )
            for p in parsed
        ]
        if approval:
            items.append(
                RawAgendaItem(
                    external_id=f"{id_prefix}-minutes-approval",
                    meeting_external_id=meeting.external_id,
                    item_number=None,
                    title=approval,
                    description=None,
                    section=None,
                    is_consent=False,
                    sponsor=None,
                    video_timestamp_seconds=None,
                )
            )
        return items

    def _fetch_agenda_items_from_pdf(self, meeting: RawMeeting) -> list[RawAgendaItem]:
        """Download the AgendaViewer PDF and parse items from it.

        Used for pre-recording (event-*) meetings where there's no
        MediaPlayer page yet. Items come back without video timestamps —
        those backfill later via `_backfill_video_timestamps` after the
        meeting is recorded and reconciliation upgrades the row to a
        clip_id.

        The request is followed by the adapter's delay whatever came back
        (a PDF, another body, an error status, no answer); a meeting with no
        agenda link makes no request and no pause.
        """
        parsed, text, _ = self._read_agenda_pdf(meeting)
        # The approval line never on its own: a PDF with no item markers must
        # still read as an empty scrape so repair_empty_agendas retries it.
        approval = parse_minutes_approval(text) if parsed else None
        return self._pdf_items(meeting, meeting.external_id, parsed, approval)

    def _download_minutes_pdf(self, url: str) -> bytes | None:
        """Download a minutes PDF, then sleep the adapter's delay.

        The pause follows the request whatever came back (a PDF, another
        body, an error status, no answer; `download_minutes_pdf` returns
        None for all but the first), so a caller that goes on to the next
        meeting never sends its requests back to back.
        """
        try:
            return download_minutes_pdf(url)
        finally:
            time.sleep(self.delay)

    def fetch_minutes_text(self, meeting: RawMeeting) -> str | None:
        """Download minutes PDF and extract text."""
        if meeting.minutes_url is None:
            return None

        pdf_bytes = self._download_minutes_pdf(meeting.minutes_url)
        if pdf_bytes is None:
            return None

        text = extract_text_from_pdf(pdf_bytes)
        return text or None

    def fetch_votes(self, meeting: RawMeeting) -> list[RawVote]:
        """Extract votes from minutes PDF.

        Downloads the minutes PDF, parses attendance and vote records,
        and returns RawVote objects with member positions.
        """
        if meeting.minutes_url is None:
            return []

        pdf_bytes = self._download_minutes_pdf(meeting.minutes_url)
        if pdf_bytes is None:
            return []

        text = extract_text_from_pdf(pdf_bytes)
        if not text:
            return []

        raw_votes = raw_votes_from_parse(parse_minutes(text), meeting.external_id)

        logger.info(
            "Parsed %d votes from minutes for %s (%s)",
            len(raw_votes),
            meeting.external_id,
            meeting.meeting_date,
        )
        return raw_votes

    # --- Row parsing --------------------------------------------------------

    def _parse_archive_row(self, row) -> RawMeeting | None:
        """Extract meeting data from a single archived-table row (has clip_id)."""
        cells = row.find_all("td")
        if len(cells) < 4:
            return None

        # Title
        name_cell = row.find("td", headers="Name")
        title = name_cell.get_text(strip=True) if name_cell else ""

        # Date
        date_cell = row.find("td", headers="Date")
        meeting_date = None
        start_time = None
        if date_cell:
            hidden_span = date_cell.find("span", style=re.compile(r"display:\s*none"))
            if hidden_span:
                try:
                    meeting_date, start_time = _listed_date_and_time(
                        int(hidden_span.get_text(strip=True))
                    )
                except (ValueError, OSError):
                    pass
            if not meeting_date:
                date_text = date_cell.get_text(strip=True)
                try:
                    meeting_date = datetime.strptime(date_text, "%m/%d/%Y").date()
                except ValueError:
                    pass

        if meeting_date is None:
            logger.warning("Could not parse date for meeting '%s', using today", title)
            meeting_date = date.today()

        duration_cell = row.find("td", headers="Duration")
        duration_s = parse_duration_cell(duration_cell.get_text()) if duration_cell else None

        # Extract clip_id from any link
        clip_id = self._extract_clip_id(row)
        if not clip_id:
            return None

        # Check for document links
        has_agenda = bool(
            row.find("td", headers="Agenda") and row.find("td", headers="Agenda").find("a")
        )
        has_minutes = bool(
            row.find("td", headers="Minutes") and row.find("td", headers="Minutes").find("a")
        )
        # Two ways the publisher row can advertise a video: a MediaPlayer onclick,
        # or a direct .mp4 link to archive-video.granicus.com. Either way, we link
        # the citizen UI to the player page — direct .mp4 / DownloadFile.php URLs
        # trigger a browser download instead of embedded playback.
        has_video = (
            bool(row.find("a", onclick=re.compile(r"MediaPlayer")))
            or bool(row.find("a", href=re.compile(r"archive-video\.granicus\.com")))
        )

        # Build URLs
        video_url = self._player_url(clip_id) if has_video else None

        agenda_url = self._agenda_url(clip_id) if has_agenda else None
        minutes_url = self._minutes_url(clip_id) if has_minutes else None

        return RawMeeting(
            external_id=str(clip_id),
            municipality_slug=self.municipality_slug,
            title=title,
            meeting_date=meeting_date,
            meeting_type=classify_meeting(title),
            agenda_url=agenda_url,
            minutes_url=minutes_url,
            video_url=video_url,
            source_url=self._source_url(clip_id),
            start_time=start_time,
            duration_s=duration_s,
        )

    @staticmethod
    def _extract_clip_id(row) -> int | None:
        """Find a clip_id in any link in the row."""
        for link in row.find_all("a", href=True):
            match = re.search(r"clip_id=(\d+)", link["href"])
            if match:
                return int(match.group(1))
        for link in row.find_all("a", onclick=True):
            match = re.search(r"clip_id=(\d+)", link["onclick"])
            if match:
                return int(match.group(1))
        return None

    @staticmethod
    def _extract_event_id(row) -> int | None:
        """Find an event_id in any link in the row.

        Upcoming-table rows reference meetings by event_id rather than
        clip_id (the latter is assigned only when a recording exists).
        Mirrors _extract_clip_id's two-pass href/onclick search.
        """
        for link in row.find_all("a", href=True):
            match = re.search(r"event_id=(\d+)", link["href"])
            if match:
                return int(match.group(1))
        for link in row.find_all("a", onclick=True):
            match = re.search(r"event_id=(\d+)", link["onclick"])
            if match:
                return int(match.group(1))
        return None

    def _parse_upcoming_row(self, row) -> RawMeeting | None:
        """Extract meeting data from a single upcoming-table row (has event_id).

        Returns None if no event_id is present — e.g., placeholder rows where
        the agenda hasn't been published yet.

        Upcoming meetings carry an `event-{event_id}` external_id, which the
        ingest reconciliation step will later upgrade to a plain clip_id
        string once the meeting is recorded and migrates to the archive table.
        """
        event_id = self._extract_event_id(row)
        if not event_id:
            return None

        title_cell = row.find("td", headers=re.compile(r"^EventName"))
        title = title_cell.get_text(strip=True) if title_cell else ""

        date_cell = row.find("td", headers=re.compile(r"^EventDate"))
        meeting_date = None
        start_time = None
        if date_cell:
            hidden_span = date_cell.find("span", style=re.compile(r"display:\s*none"))
            if hidden_span:
                try:
                    meeting_date, start_time = _listed_date_and_time(
                        int(hidden_span.get_text(strip=True))
                    )
                except (ValueError, OSError):
                    pass

        if meeting_date is None:
            logger.warning(
                "Could not parse date for upcoming meeting '%s', using today", title
            )
            meeting_date = date.today()

        agenda_url = self._agenda_url_by_event_id(event_id)

        return RawMeeting(
            external_id=f"event-{event_id}",
            municipality_slug=self.municipality_slug,
            title=title,
            meeting_date=meeting_date,
            meeting_type=classify_meeting(title),
            agenda_url=agenda_url,
            minutes_url=None,
            video_url=None,
            source_url=agenda_url,
            start_time=start_time,
        )


