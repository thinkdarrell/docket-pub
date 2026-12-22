"""Unit tests for GranicusAdapter parsing logic.

Covers the upcoming-meetings reconciliation path: event_id extraction,
event-id-based agenda URL builder, upcoming-row parser, and the
dual-table read in list_meetings (via _parse_publisher_page so HTTP
stays out of the unit suite).
"""

from dataclasses import replace
from datetime import date, time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import requests
from bs4 import BeautifulSoup

from docket.adapters.granicus import GranicusAdapter
from docket.models.protocol import RawMeeting


ADAPTER_CONFIG = {"view_id": 2, "base_url": "https://bhamal.granicus.com"}


def _adapter() -> GranicusAdapter:
    return GranicusAdapter("birmingham", ADAPTER_CONFIG)


# Real upcoming-row HTML captured 2026-05-16 from bhamal.granicus.com.
# The 5/19 BHM regular meeting — agenda posted Friday 5/15.
UPCOMING_ROW_HTML = """
<tr class="odd">
  <td class="listItem" headers="EventName" id="Regular-City-Council-Meeting" scope="row">
    Regular City Council Meeting
  </td>
  <td class="listItem" headers="EventDate Regular-City-Council-Meeting">
    <span style="display:none;">1779206400</span>
    May 19, 2026 - 09:00 AM
  </td>
  <td class="listItem">
    <a href="//bhamal.granicus.com/AgendaViewer.php?view_id=2&amp;event_id=2692">Agenda</a>
  </td>
  <td class="listItem" headers="EventLink Regular-City-Council-Meeting"></td>
</tr>
"""

# Real archive-row HTML (5/12 meeting), simplified for tests.
ARCHIVE_ROW_HTML = """
<tr class="even">
  <td class="listItem" headers="Name" id="Regular-City-Council-Meeting" scope="row">
    Regular City Council Meeting
  </td>
  <td class="listItem" headers="Date Regular-City-Council-Meeting">
    <span style="display:none;">1778569200</span>
    May 12, 2026
  </td>
  <td class="listItem" headers="Duration Regular-City-Council-Meeting">01h 27m</td>
  <td class="listItem" headers="Agenda Regular-City-Council-Meeting">
    <a href="//bhamal.granicus.com/AgendaViewer.php?view_id=2&amp;clip_id=1980">Agenda</a>
  </td>
  <td class="listItem" headers="Minutes Regular-City-Council-Meeting"></td>
  <td class="listItem" headers="VideoLink Regular-City-Council-Meeting">
    <a href="javascript:void(0);" onclick="window.open('//bhamal.granicus.com/MediaPlayer.php?view_id=2&amp;clip_id=1980')">Video</a>
  </td>
</tr>
"""


class TestExtractEventId:
    """Tests for GranicusAdapter._extract_event_id()."""

    def test_finds_in_href(self):
        row = BeautifulSoup(UPCOMING_ROW_HTML, "html.parser")
        assert GranicusAdapter._extract_event_id(row) == 2692

    def test_finds_in_onclick(self):
        html = """
        <tr><td>
          <a href="#" onclick="window.open('//x/AgendaViewer.php?event_id=999')">Agenda</a>
        </td></tr>
        """
        row = BeautifulSoup(html, "html.parser")
        assert GranicusAdapter._extract_event_id(row) == 999

    def test_returns_none_when_only_clip_id(self):
        row = BeautifulSoup(ARCHIVE_ROW_HTML, "html.parser")
        assert GranicusAdapter._extract_event_id(row) is None

    def test_returns_none_when_no_links(self):
        row = BeautifulSoup("<tr><td>no links</td></tr>", "html.parser")
        assert GranicusAdapter._extract_event_id(row) is None


class TestAgendaUrlByEventId:
    """Tests for GranicusAdapter._agenda_url_by_event_id()."""

    def test_builds_canonical_url(self):
        adapter = _adapter()
        assert (
            adapter._agenda_url_by_event_id(2692)
            == "https://bhamal.granicus.com/AgendaViewer.php?view_id=2&event_id=2692"
        )

    def test_respects_view_id_config(self):
        adapter = GranicusAdapter("other", {"view_id": 7, "base_url": "https://other.granicus.com"})
        assert (
            adapter._agenda_url_by_event_id(42)
            == "https://other.granicus.com/AgendaViewer.php?view_id=7&event_id=42"
        )


class TestParseUpcomingRow:
    """Tests for GranicusAdapter._parse_upcoming_row()."""

    def test_parses_real_upcoming_row(self):
        adapter = _adapter()
        row = BeautifulSoup(UPCOMING_ROW_HTML, "html.parser").find("tr")
        meeting = adapter._parse_upcoming_row(row)

        assert meeting is not None
        assert meeting.external_id == "event-2692"
        assert meeting.municipality_slug == "birmingham"
        assert meeting.title == "Regular City Council Meeting"
        assert meeting.meeting_date == date(2026, 5, 19)
        assert meeting.meeting_type == "council"
        assert (
            meeting.agenda_url
            == "https://bhamal.granicus.com/AgendaViewer.php?view_id=2&event_id=2692"
        )
        assert meeting.minutes_url is None
        assert meeting.video_url is None
        # source_url is the agenda page itself for upcoming meetings — no
        # player page exists yet, and source_url is non-optional on RawMeeting.
        assert meeting.source_url == meeting.agenda_url

    def test_returns_none_when_no_event_id(self):
        # Row that looks upcoming-shape but has no event_id link
        # (e.g., "Agenda Coming Soon" placeholder before publication)
        html = """
        <tr class="odd">
          <td headers="EventName">Some Meeting</td>
          <td headers="EventDate"><span style="display:none;">1779206400</span>May 19, 2026</td>
          <td><span>Agenda Coming Soon</span></td>
          <td headers="EventLink"></td>
        </tr>
        """
        row = BeautifulSoup(html, "html.parser").find("tr")
        adapter = _adapter()
        assert adapter._parse_upcoming_row(row) is None


class TestParsePublisherPage:
    """Tests for GranicusAdapter._parse_publisher_page() — the HTTP-free
    seam that list_meetings calls into. Covers the dual-table read."""

    def test_returns_both_upcoming_and_archive_meetings(self):
        html = f"""
        <html><body>
          <table id="upcoming">{UPCOMING_ROW_HTML}</table>
          <table id="archive">{ARCHIVE_ROW_HTML}</table>
        </body></html>
        """
        adapter = _adapter()
        meetings = adapter._parse_publisher_page(html)

        external_ids = sorted(m.external_id for m in meetings)
        assert external_ids == ["1980", "event-2692"]

    def test_handles_missing_upcoming_table(self):
        # Some Granicus deployments may not have an upcoming section
        html = f"""
        <html><body>
          <table id="archive">{ARCHIVE_ROW_HTML}</table>
        </body></html>
        """
        adapter = _adapter()
        meetings = adapter._parse_publisher_page(html)
        assert [m.external_id for m in meetings] == ["1980"]

    def test_handles_empty_upcoming_table(self):
        # Upcoming section present but no rows (no meetings scheduled)
        html = f"""
        <html><body>
          <table id="upcoming"></table>
          <table id="archive">{ARCHIVE_ROW_HTML}</table>
        </body></html>
        """
        adapter = _adapter()
        meetings = adapter._parse_publisher_page(html)
        assert [m.external_id for m in meetings] == ["1980"]

    def test_since_filter_applies_to_both_tables(self):
        html = f"""
        <html><body>
          <table id="upcoming">{UPCOMING_ROW_HTML}</table>
          <table id="archive">{ARCHIVE_ROW_HTML}</table>
        </body></html>
        """
        adapter = _adapter()
        # Cutoff after the archive row (5/12) but before the upcoming row (5/19)
        meetings = adapter._parse_publisher_page(html, since=date(2026, 5, 15))
        assert [m.external_id for m in meetings] == ["event-2692"]


# --- fetch_agenda_items dispatch tests -------------------------------------

FIXTURE_PDF = (
    Path(__file__).parent.parent / "fixtures" / "granicus_bham_agenda_2026_05_19.pdf"
)


def _upcoming_meeting() -> RawMeeting:
    """The 5/19 BHM upcoming meeting fixture."""
    return RawMeeting(
        external_id="event-2692",
        municipality_slug="birmingham",
        title="Regular City Council Meeting",
        meeting_date=date(2026, 5, 19),
        meeting_type="council",
        agenda_url="https://bhamal.granicus.com/AgendaViewer.php?view_id=2&event_id=2692",
        minutes_url=None,
        video_url=None,
        source_url="https://bhamal.granicus.com/AgendaViewer.php?view_id=2&event_id=2692",
    )


def _archive_meeting() -> RawMeeting:
    return RawMeeting(
        external_id="1980",
        municipality_slug="birmingham",
        title="Regular City Council Meeting",
        meeting_date=date(2026, 5, 12),
        meeting_type="council",
        agenda_url="https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=1980",
        minutes_url=None,
        video_url=None,
        source_url="https://bhamal.granicus.com/player/clip/1980?view_id=2",
    )


def _mock_pdf_response(pdf_bytes: bytes) -> MagicMock:
    """Build a mock requests.Response object carrying a PDF body."""
    resp = MagicMock()
    resp.status_code = 200
    resp.content = pdf_bytes
    resp.raise_for_status = MagicMock(return_value=None)
    return resp


class TestFetchAgendaItemsEventPath:
    """For event-* meetings, fetch_agenda_items must download the AgendaViewer
    PDF and return items parsed from it (not the legacy MediaPlayer path)."""

    def test_returns_real_items_from_pdf(self):
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())

        # 102 numbered items + the un-numbered minutes-approval line
        assert len(items) == 103
        # First item: substantive, sponsor mentions Woods
        assert items[0].item_number == "1"
        assert items[0].is_consent is False
        assert items[0].sponsor and "Woods" in items[0].sponsor
        # Item 2: consent-with-public-hearing
        assert items[1].item_number == "2"
        assert items[1].is_consent is True

    def test_emits_minutes_approval_line_as_unnumbered_item(self):
        """The adoption sweep keys off this agenda item; without it docket.pub
        never learns the council adopted earlier minutes."""
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())

        approvals = [i for i in items if i.external_id == "event-2692-minutes-approval"]
        assert len(approvals) == 1
        approval = approvals[0]
        assert approval.title == "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026"
        assert approval.item_number is None
        assert approval.is_consent is False
        assert approval.meeting_external_id == "event-2692"

    def test_approval_line_alone_does_not_count_as_a_scraped_agenda(self):
        """If the PDF yields no ITEM markers, return nothing so the meeting is
        retried by repair_empty_agendas instead of looking scraped with one item."""
        adapter = _adapter()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(b"%PDF-1.7 stub"),
        ), patch(
            "docket.adapters.granicus.extract_text_from_pdf",
            return_value=(
                "ROLL CALL\n"
                "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026\n"
            ),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())

        assert items == []

    def test_items_have_no_video_timestamps(self):
        """Pre-recording — there's no MediaPlayer index points yet."""
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())
        assert all(i.video_timestamp_seconds is None for i in items)

    def test_items_carry_namespaced_external_ids(self):
        """Item external_ids should be unique per (event_id, item_number)."""
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())
        ids = [i.external_id for i in items]
        # Unique
        assert len(set(ids)) == len(ids)
        # All carry the event prefix + item number
        assert all("event-2692" in eid for eid in ids)
        assert items[0].external_id == "event-2692-1"
        assert items[1].external_id == "event-2692-2"

    def test_meeting_external_id_propagated(self):
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ):
            items = adapter.fetch_agenda_items(_upcoming_meeting())
        assert all(i.meeting_external_id == "event-2692" for i in items)

    def test_http_target_is_agenda_url(self):
        """Adapter must request the AgendaViewer URL, not MediaPlayer."""
        adapter = _adapter()
        pdf_bytes = FIXTURE_PDF.read_bytes()
        with patch(
            "docket.adapters.granicus.requests.get",
            return_value=_mock_pdf_response(pdf_bytes),
        ) as mock_get:
            adapter.fetch_agenda_items(_upcoming_meeting())
        # The single GET should be against the agenda_url
        url = mock_get.call_args.args[0]
        assert "AgendaViewer.php" in url
        assert "event_id=2692" in url
        assert "MediaPlayer.php" not in url


class TestFetchAgendaItemsClipPathUntouched:
    """Existing MediaPlayer path for archived meetings must still work.

    Restated for plan `birmingham-items-match-city-documents`, M5: the
    meeting has no agenda link, because a clip that has one now takes its
    item text from the agenda PDF (`TestClipTakesItsItemsFromTheAgendaPdf`).
    """

    def test_clip_meeting_uses_media_player(self):
        adapter = _adapter()
        meeting = replace(_archive_meeting(), agenda_url=None)
        # A minimal MediaPlayer-like response with one index point
        html = (
            "<html><body>"
            "<div class=\"index-point\" time=\"123.5\" data-id=\"abc\">"
            "Roll Call"
            "</div>"
            "</body></html>"
        )
        resp = MagicMock()
        resp.text = html
        resp.raise_for_status = MagicMock(return_value=None)
        with patch(
            "docket.adapters.granicus.requests.get", return_value=resp
        ) as mock_get:
            items = adapter.fetch_agenda_items(meeting)
        # MediaPlayer URL was fetched, not AgendaViewer
        url = mock_get.call_args.args[0]
        assert "MediaPlayer.php" in url
        assert "clip_id=1980" in url
        # Item came through with its video timestamp
        assert len(items) == 1
        assert items[0].video_timestamp_seconds == 123.5


class TestPlayerPageRequestIsFollowedByThePause:
    """Every player-page request is followed by the adapter's delay, the
    ones that fail too: a caller that goes on to the next meeting after an
    error must not send its requests back to back (`GOALS.md`, polite
    scraping).

    The first test is restated for plan `birmingham-items-match-city-documents`,
    M5: its meeting has no agenda link, because a clip that has one makes a
    second request, for the agenda PDF, and pauses after that one too
    (`TestClipAgendaPdfRequestIsFollowedByThePause`)."""

    def test_page_that_is_read_is_followed_by_one_pause(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.text = '<div class="index-point" time="5" data-id="371101">ITEM 1</div>'
        resp.raise_for_status = MagicMock(return_value=None)
        meeting = replace(_archive_meeting(), agenda_url=None)
        with patch("docket.adapters.granicus.requests.get", return_value=resp), \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            assert len(adapter.fetch_agenda_items(meeting)) == 1
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,)]

    def test_error_status_is_raised_after_one_pause(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("503 Server Error")
        with patch("docket.adapters.granicus.requests.get", return_value=resp), \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            with pytest.raises(requests.HTTPError, match="503"):
                adapter.fetch_agenda_items(_archive_meeting())
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,)]

    def test_request_that_gets_no_answer_is_raised_after_one_pause(self):
        adapter = _adapter()
        with patch("docket.adapters.granicus.requests.get",
                   side_effect=requests.ConnectionError("connection refused")), \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            with pytest.raises(requests.ConnectionError):
                adapter.fetch_agenda_items(_archive_meeting())
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,)]


class TestAgendaPdfRequestIsFollowedByThePause:
    """Every agenda-PDF request is followed by the adapter's delay, whatever
    came back; a meeting with no agenda link makes no request and waits for
    nothing."""

    def _fetch(self, meeting=None, **get):
        adapter = _adapter()
        with patch("docket.adapters.granicus.requests.get", **get) as mock_get, \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            items = adapter.fetch_agenda_items(meeting or _upcoming_meeting())
        return items, mock_get.call_count, [c.args for c in sleep.call_args_list], adapter.delay

    def test_pdf_that_is_read_is_followed_by_one_pause(self):
        items, requested, sleeps, delay = self._fetch(
            return_value=_mock_pdf_response(FIXTURE_PDF.read_bytes()))
        assert len(items) > 0
        assert (requested, sleeps) == (1, [(delay,)])

    def test_error_status_is_followed_by_one_pause(self):
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("503 Server Error")
        items, requested, sleeps, delay = self._fetch(return_value=resp)
        assert items == []          # this path logs the failure and returns nothing
        assert (requested, sleeps) == (1, [(delay,)])

    def test_request_that_gets_no_answer_is_followed_by_one_pause(self):
        items, requested, sleeps, delay = self._fetch(
            side_effect=requests.ConnectionError("connection refused"))
        assert items == []
        assert (requested, sleeps) == (1, [(delay,)])

    def test_answer_that_is_not_a_pdf_is_followed_by_one_pause(self):
        items, requested, sleeps, delay = self._fetch(
            return_value=_mock_pdf_response(b"<html>No agenda has been posted</html>"))
        assert items == []
        assert (requested, sleeps) == (1, [(delay,)])

    def test_meeting_with_no_agenda_link_makes_no_request_and_no_pause(self):
        meeting = replace(_upcoming_meeting(), agenda_url=None)
        items, requested, sleeps, _ = self._fetch(meeting, return_value=MagicMock())
        assert (items, requested, sleeps) == ([], 0, [])


# --- a clip that was never an upcoming row (plan
# `birmingham-items-match-city-documents`, M5) -------------------------------
#
# A clip's item text is the agenda PDF's and its video time is the player's.
# The player page and the agenda are both patched: the page is built from
# (time, chapter id, label) triples, and the agenda's text is handed to the
# parser in the shape pdfplumber gives, so no PDF is read.

TITLE_1 = (
    "An Ordinance to amend the Zoning District Map of the City of Birmingham for "
    "the property at 100 First Avenue North from a residential district to a mixed "
    "use district, and to declare when the Ordinance takes effect."
)
TITLE_2 = (
    "A Resolution authorizing the Mayor to execute an agreement with Acme Paving "
    "Company for the resurfacing of streets in the Ensley neighborhood."
)
TITLE_3 = (
    "A Resolution approving payment to Jones Supply Company for office furniture "
    "for the Department of Finance in the amount of $4,000.00."
)
TITLE_4 = (
    "A Resolution setting a public hearing on the proposed vacation of Twelfth "
    "Alley South between Fifth and Sixth Streets."
)
APPROVAL_LINE = "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026"

AGENDA_TEXT = (
    "REGULAR MEETING OF THE COUNCIL\n"
    f"{APPROVAL_LINE}\n"
    "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE\n"
    "ITEM 1.\n"
    f"{TITLE_1}\n"
    "(Submitted by the City Attorney)\n"
    "CONSENT ITEM 2.\n"
    f"{TITLE_2}\n"
    "(Submitted by the Mayor)\n"
    "CONSENT ITEM 3.\n"
    f"{TITLE_3}\n"
    "(Submitted by the Mayor)\n"
    "CONSENT ITEM 4.\n"
    f"{TITLE_4}\n"
    "(Submitted by the City Attorney)\n"
    "OLD AND NEW BUSINESS\n"
    "ADJOURNMENT\n"
)


def _cut(marker: str, title: str, length: int = 120) -> str:
    """A player label: the marker, a line break, and the text cut short, as
    the player cuts it. A space the cut ends on is dropped, as the adapter
    drops the white space around a label."""
    return f"{marker}\n{title}"[:length].rstrip()


# The player's points of one meeting, in the player's order.
ROLL_CALL = (5.0, "371100", "ROLL CALL")
POINT_1 = (60.0, "371101", _cut("ITEM 1.", TITLE_1))
POINT_2 = (120.0, "371102", _cut("CONSENT ITEM 2.", TITLE_2))
POINT_3 = (180.0, "371103", _cut("CONSENT ITEM 3.", TITLE_3))
POINT_4 = (240.0, "371104", _cut("CONSENT ITEM 4.", TITLE_4))
ADJOURNMENT = (900.0, "371199", "ADJOURNMENT")


def _player_html(points) -> str:
    from html import escape

    return "<html><body>" + "".join(
        f'<div class="index-point" time="{seconds}" data-id="{chapter}">{escape(label)}</div>'
        for seconds, chapter, label in points
    ) + "</body></html>"


def _player_response(points) -> MagicMock:
    resp = MagicMock()
    resp.text = _player_html(points)
    resp.raise_for_status = MagicMock(return_value=None)
    return resp


def _fetch_clip(points, *, agenda_text=AGENDA_TEXT, agenda=None, meeting=None,
                method="fetch_agenda_items"):
    """Call the adapter for a clip with the player page and the agenda patched.

    `agenda` is what the agenda request gives: a response, or an exception
    to raise; by default a PDF whose text is `agenda_text`. Returns the
    items, the URLs requested in order, and the pauses.
    """
    adapter = _adapter()
    if agenda is None:
        agenda = _mock_pdf_response(b"%PDF-1.7 stub")
    requested: list[str] = []

    def get(url, **kwargs):
        requested.append(url)
        if "MediaPlayer.php" in url:
            return _player_response(points)
        if isinstance(agenda, Exception):
            raise agenda
        return agenda

    with patch("docket.adapters.granicus.requests.get", side_effect=get), \
            patch("docket.adapters.granicus.extract_text_from_pdf", return_value=agenda_text), \
            patch("docket.adapters.granicus.time.sleep") as sleep:
        items = getattr(adapter, method)(meeting or _archive_meeting())
    return items, requested, [c.args for c in sleep.call_args_list], adapter.delay


def _player_row(position: int, point):
    """The item `fetch_agenda_items` returned for an index point before M5."""
    from docket.adapters._helpers import is_consent_item
    from docket.models.protocol import RawAgendaItem

    seconds, chapter, label = point
    return RawAgendaItem(
        external_id=chapter,
        meeting_external_id="1980",
        item_number=str(position),
        title=label,
        description=None,
        section=None,
        is_consent=is_consent_item(label),
        sponsor=None,
        video_timestamp_seconds=seconds,
    )


ALL_POINTS = [ROLL_CALL, POINT_1, POINT_2, POINT_3, POINT_4, ADJOURNMENT]


class TestFetchIndexPoints:
    """`fetch_index_points` is what `fetch_agenda_items` did for a clip
    before M5: one player-page request, the pause, one item per index point."""

    def test_returns_the_player_rows_for_a_clip_that_has_an_agenda(self):
        items, requested, sleeps, delay = _fetch_clip(ALL_POINTS, method="fetch_index_points")
        assert items == [_player_row(i + 1, point) for i, point in enumerate(ALL_POINTS)]
        assert len(requested) == 1 and "MediaPlayer.php" in requested[0]
        assert sleeps == [(delay,)]

    def test_point_with_no_time_is_left_out_and_keeps_its_place_in_the_count(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.text = (
            '<div class="index-point" data-id="1">ITEM 1.</div>'
            '<div class="index-point" time="7" data-id="2">ITEM 2.</div>'
        )
        resp.raise_for_status = MagicMock(return_value=None)
        with patch("docket.adapters.granicus.requests.get", return_value=resp), \
                patch("docket.adapters.granicus.time.sleep"):
            items = adapter.fetch_index_points(_archive_meeting())
        assert [(i.item_number, i.title, i.external_id) for i in items] == [("2", "ITEM 2.", "2")]

    def test_point_with_no_chapter_id_gets_the_clip_and_position(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.text = '<div class="index-point" time="7">ITEM 1.</div>'
        resp.raise_for_status = MagicMock(return_value=None)
        with patch("docket.adapters.granicus.requests.get", return_value=resp), \
                patch("docket.adapters.granicus.time.sleep"):
            items = adapter.fetch_index_points(_archive_meeting())
        assert [i.external_id for i in items] == ["1980-0"]

    def test_error_status_is_raised_after_one_pause(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("503 Server Error")
        with patch("docket.adapters.granicus.requests.get", return_value=resp), \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            with pytest.raises(requests.HTTPError, match="503"):
                adapter.fetch_index_points(_archive_meeting())
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,)]


class TestClipTakesItsItemsFromTheAgendaPdf:
    """A clip with a player page and a readable agenda PDF: the text is the
    PDF's, the time and the chapter id are the player's."""

    def test_matched_points_carry_the_pdf_text_and_the_points_times_and_chapter_ids(self):
        items, requested, _, _ = _fetch_clip(ALL_POINTS)
        numbered = [i for i in items if i.item_number is not None]
        assert [(i.item_number, i.title, i.external_id, i.video_timestamp_seconds)
                for i in numbered] == [
            ("1", TITLE_1, "371101", 60.0),
            ("2", TITLE_2, "371102", 120.0),
            ("3", TITLE_3, "371103", 180.0),
            ("4", TITLE_4, "371104", 240.0),
        ]
        assert numbered[0].description == f"{TITLE_1} (Submitted by the City Attorney)"
        assert numbered[1].description == f"{TITLE_2} (Submitted by the Mayor)"
        assert [i.sponsor for i in numbered] == [
            "the City Attorney", "the Mayor", "the Mayor", "the City Attorney"]
        assert all(i.meeting_external_id == "1980" and i.section is None for i in items)
        assert ["MediaPlayer.php" in u for u in requested] == [True, False]
        assert requested[1] == _archive_meeting().agenda_url

    def test_consent_flag_is_the_pdfs_and_not_the_labels(self):
        """The label of item 2 does not say CONSENT; the agenda does. The
        label of item 1 says CONSENT; the agenda does not."""
        points = [
            (60.0, "371101", _cut("CONSENT ITEM 1.", TITLE_1)),
            (120.0, "371102", _cut("ITEM 2.", TITLE_2)),
        ]
        items, _, _, _ = _fetch_clip(points)
        by_number = {i.item_number: i for i in items}
        assert by_number["1"].is_consent is False
        assert by_number["2"].is_consent is True

    def test_point_with_a_withdrawn_note_keeps_the_note_at_the_start_of_the_title(self):
        label = f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"[:120]
        items, _, _, _ = _fetch_clip([POINT_1, (120.0, "371102", label)])
        item = {i.item_number: i for i in items}["2"]
        assert item.title == f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"
        assert item.description == f"{TITLE_2} (Submitted by the Mayor)"
        assert (item.external_id, item.video_timestamp_seconds) == ("371102", 120.0)

    def test_withdrawn_note_is_still_read_by_wave_0(self):
        from docket.ai.wave0 import is_withdrawn_or_deferred

        label = f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"[:120]
        items, _, _, _ = _fetch_clip([(120.0, "371102", label)])
        item = {i.item_number: i for i in items}["2"]
        assert is_withdrawn_or_deferred(label) is True
        assert is_withdrawn_or_deferred(item.title) is True

    def test_note_on_the_line_after_the_marker_is_kept_as_the_clerk_wrote_it(self):
        label = f"ITEM 1.\n[REVISED AGENDA WORDING] {TITLE_1}"[:140]
        items, _, _, _ = _fetch_clip([(60.0, "371101", label)])
        item = {i.item_number: i for i in items}["1"]
        assert item.title == f"ITEM 1.\n[REVISED AGENDA WORDING] {TITLE_1}"

    def test_words_in_front_of_the_marker_are_a_note(self):
        label = f"AFTER TABLE P  ITEM 1.\n{TITLE_1}"[:120]
        items, _, _, _ = _fetch_clip([(60.0, "371101", label)])
        item = {i.item_number: i for i in items}["1"]
        assert item.title == f"AFTER TABLE P  ITEM 1.\n{TITLE_1}"

    def test_bare_marker_takes_the_pdf_title_alone(self):
        items, _, _, _ = _fetch_clip([(120.0, "371102", "CONSENT(ph)\t\tITEM 2.")])
        item = {i.item_number: i for i in items}["2"]
        assert item.title == TITLE_2
        assert item.description == f"{TITLE_2} (Submitted by the Mayor)"
        assert (item.external_id, item.video_timestamp_seconds) == ("371102", 120.0)

    def test_bare_marker_with_words_in_front_keeps_them_and_a_line_break(self):
        items, _, _, _ = _fetch_clip([(60.0, "371101", "AFTER TABLE P  ITEM 1.  ")])
        item = {i.item_number: i for i in items}["1"]
        assert item.title == f"AFTER TABLE P  ITEM 1.\n{TITLE_1}"

    def test_item_no_point_names_has_no_time_and_the_agenda_id(self):
        items, _, _, _ = _fetch_clip([ROLL_CALL, POINT_1, POINT_3])
        by_number = {i.item_number: i for i in items if i.item_number is not None}
        for number, title in (("2", TITLE_2), ("4", TITLE_4)):
            item = by_number[number]
            assert item.external_id == f"agenda-1980-{number}"
            assert item.video_timestamp_seconds is None
            assert item.title == title
            assert item.description.startswith(title)
            assert item.is_consent is True
        assert by_number["1"].video_timestamp_seconds == 60.0
        assert by_number["3"].video_timestamp_seconds == 180.0

    def test_two_points_for_one_number_yield_one_item_with_the_first_points_time(self):
        again = (700.0, "371150", _cut("CONSENT ITEM 2.", TITLE_2))
        items, _, _, _ = _fetch_clip([POINT_1, POINT_2, POINT_3, again, POINT_4])
        twos = [i for i in items if i.item_number == "2"]
        assert [(i.external_id, i.video_timestamp_seconds) for i in twos] == [("371102", 120.0)]
        assert "371150" not in [i.external_id for i in items]
        assert len([i for i in items if i.item_number is not None]) == 4

    def test_second_bare_point_for_one_number_is_not_returned_either(self):
        again = (700.0, "371150", "CONSENT ITEM 2.")
        items, _, _, _ = _fetch_clip([POINT_2, again])
        assert [i.external_id for i in items if i.item_number == "2"] == ["371102"]
        assert "371150" not in [i.external_id for i in items]

    def test_addendum_point_whose_number_the_pdf_lacks_is_a_player_row(self):
        label = "ADDENDUM ITEM 76.\nA Resolution added on the floor to honor the Ramsay High School band."
        addendum = (800.0, "371176", label)
        points = [ROLL_CALL, POINT_1, POINT_2, POINT_3, POINT_4, addendum]
        items, _, _, _ = _fetch_clip(points)
        assert _player_row(6, addendum) in items
        row = next(i for i in items if i.external_id == "371176")
        assert (row.title, row.video_timestamp_seconds, row.description, row.item_number) == (
            label, 800.0, None, "6")

    @pytest.mark.parametrize("label", [
        # the text differs from the start
        "CONSENT ITEM 3.\nA Resolution accepting the bid of Smith Brothers for the paving of Avenue W.",
        # the opening agrees and the tail does not
        "CONSENT ITEM 3.\nA Resolution approving payment to Jones Supply Company for office "
        "furniture for the Department of Public Works in the amount of $9,000.00.",
        # a marker with a note and nothing else is compared as text
        "CONSENT ITEM 3. WITHDRAWN",
    ])
    def test_point_whose_text_differs_is_a_player_row_and_the_pdf_item_is_not_returned(self, label):
        differs = (180.0, "371103", label)
        points = [ROLL_CALL, POINT_1, POINT_2, differs, POINT_4]
        items, _, _, _ = _fetch_clip(points)
        assert _player_row(4, differs) in items
        assert TITLE_3 not in [i.title for i in items]
        assert "agenda-1980-3" not in [i.external_id for i in items]
        assert len([i for i in items if i.item_number is not None]) == 4

    def test_point_that_differs_and_a_later_point_that_matches_give_both(self):
        """The player row is kept under the clerk's words, and the point that
        agrees with the agenda takes the PDF item."""
        differs = (180.0, "371103", "CONSENT ITEM 3.\nA Resolution accepting the bid of Smith Brothers.")
        items, _, _, _ = _fetch_clip([differs, POINT_3])
        assert _player_row(1, differs) in items
        pdf_item = next(i for i in items if i.title == TITLE_3)
        assert (pdf_item.external_id, pdf_item.video_timestamp_seconds) == ("371103", 180.0)

    def test_bare_addendum_marker_is_a_player_row_and_the_pdf_item_of_its_number_waits_for_a_time(self):
        """The number alone does not say which item an addendum is, so the
        point is not matched; the agenda's own item 3 is still stored."""
        bare = (800.0, "371176", "ADDENDUM ITEM 3.")
        items, _, _, _ = _fetch_clip([POINT_1, bare])
        assert _player_row(2, bare) in items
        three = next(i for i in items if i.title == TITLE_3)
        assert (three.external_id, three.video_timestamp_seconds) == ("agenda-1980-3", None)

    def test_pdf_item_with_no_text_leaves_its_point_a_player_row(self):
        """Two markers with nothing between them: the agenda has an item 5
        and no text for it, so the point keeps its label and the empty item
        is not stored beside it."""
        text = AGENDA_TEXT.replace("OLD AND NEW BUSINESS\n", "CONSENT ITEM 5.\nOLD AND NEW BUSINESS\n")
        bare = (300.0, "371105", "CONSENT ITEM 5.")
        items, _, _, _ = _fetch_clip([POINT_1, bare], agenda_text=text)
        assert _player_row(2, bare) in items
        assert "agenda-1980-5" not in [i.external_id for i in items]
        assert "" not in [i.title for i in items]

    def test_note_on_a_later_point_of_an_item_is_carried_to_its_title(self):
        """Was debt row D244: the clerk opens item 2 and later marks it withdrawn."""
        from docket.ai.wave0 import is_withdrawn_or_deferred

        later = (300.0, "371150", f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"[:120])
        items, _, _, _ = _fetch_clip([POINT_1, POINT_2, later])
        twos = [i for i in items if i.item_number == "2"]
        assert [(i.title, i.external_id, i.video_timestamp_seconds) for i in twos] == [
            (f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}", "371102", 120.0)]
        assert twos[0].description == f"{TITLE_2} (Submitted by the Mayor)"
        assert is_withdrawn_or_deferred(twos[0].title) is True
        assert "371150" not in [i.external_id for i in items]

    def test_note_on_the_first_point_is_not_replaced_by_a_later_points(self):
        first = (120.0, "371102", f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"[:120])
        later = (300.0, "371150", f"AFTER TABLE CONSENT ITEM 2.\n{TITLE_2}"[:120])
        items, _, _, _ = _fetch_clip([first, later])
        assert [i.title for i in items if i.item_number == "2"] == [
            f"CONSENT ITEM 2. WITHDRAWN\n{TITLE_2}"]

    def test_numbered_point_with_no_word_item_is_a_player_row(self):
        """Was debt row D245: an item added on the floor that the clerk labels `ADDENDUM 54.`."""
        label = "ADDENDUM 54.\nA Resolution authorizing the Mayor to accept a grant of $50,000.00"
        items, _, _, _ = _fetch_clip([ROLL_CALL, POINT_1, (400.0, "371160", label)])
        floor = [i for i in items if i.external_id == "371160"]
        assert [(i.title, i.description, i.item_number, i.video_timestamp_seconds)
                for i in floor] == [(label, None, "3", 400.0)]
        assert "ROLL CALL" not in [i.title for i in items]

    @pytest.mark.parametrize("label", ["ROLL CALL", "ADJOURNMENT", "June 3, 2024 Budget Hearing",
                                       "Approval of the minutes of May 5, 2026"])
    def test_point_that_is_no_numbered_item_is_still_left_out(self, label):
        items, _, _, _ = _fetch_clip([POINT_1, (400.0, "371160", label)])
        assert "371160" not in [i.external_id for i in items]

    def test_point_with_no_item_marker_is_not_returned(self):
        items, _, _, _ = _fetch_clip(ALL_POINTS)
        assert "ROLL CALL" not in [i.title for i in items]
        assert "ADJOURNMENT" not in [i.title for i in items]
        assert not {"371100", "371199"} & {i.external_id for i in items}

    def test_item_number_is_the_printed_one_for_pdf_text_and_the_position_for_a_player_row(self):
        addendum = (800.0, "371176", "ADDENDUM ITEM 76.\nA Resolution added on the floor.")
        items, _, _, _ = _fetch_clip([ROLL_CALL, ADJOURNMENT, POINT_4, addendum])
        by_id = {i.external_id: i.item_number for i in items}
        assert by_id["371104"] == "4"          # third in the player's list
        assert by_id["371176"] == "4"          # fourth in the player's list
        assert by_id["agenda-1980-1"] == "1"

    def test_items_come_in_the_players_order_then_the_unnamed_ones_then_the_approval_line(self):
        addendum = (30.0, "371176", "ADDENDUM ITEM 76.\nA Resolution added on the floor.")
        items, _, _, _ = _fetch_clip([addendum, POINT_4, ROLL_CALL, POINT_2])
        assert [i.external_id for i in items] == [
            "371176", "371104", "371102",
            "agenda-1980-1", "agenda-1980-3",
            "agenda-1980-minutes-approval",
        ]

    def test_minutes_approval_line_is_carried_as_an_unnumbered_item(self):
        """The adoption sweep reads this line by its title; a clip that never
        was an upcoming row must hold it as one that was does."""
        items, _, _, _ = _fetch_clip(ALL_POINTS)
        approval = items[-1]
        assert approval.external_id == "agenda-1980-minutes-approval"
        assert (approval.title, approval.item_number, approval.description) == (
            APPROVAL_LINE, None, None)
        assert (approval.is_consent, approval.sponsor, approval.video_timestamp_seconds) == (
            False, None, None)
        assert approval.meeting_external_id == "1980"

    def test_agenda_with_no_approval_line_adds_no_unnumbered_item(self):
        text = AGENDA_TEXT.replace(f"{APPROVAL_LINE}\n", "")
        items, _, _, _ = _fetch_clip(ALL_POINTS, agenda_text=text)
        assert all(i.item_number is not None for i in items)
        assert len(items) == 4

    def test_player_page_with_no_points_yields_the_agendas_items_with_no_time(self):
        items, _, _, _ = _fetch_clip([])
        assert [i.external_id for i in items] == [
            "agenda-1980-1", "agenda-1980-2", "agenda-1980-3", "agenda-1980-4",
            "agenda-1980-minutes-approval",
        ]
        assert all(i.video_timestamp_seconds is None for i in items)

    def test_counts_of_each_kind_are_logged_for_the_clip(self, caplog):
        import logging

        addendum = (800.0, "371176", "ADDENDUM ITEM 76.\nA Resolution added on the floor.")
        again = (700.0, "371150", _cut("CONSENT ITEM 2.", TITLE_2))
        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            _fetch_clip([ROLL_CALL, POINT_1, POINT_2, again, addendum])
        lines = [r.getMessage() for r in caplog.records if r.levelno == logging.INFO]
        assert lines == [
            "clip 1980: 2 items with agenda text and a player time, 1 player rows the agenda "
            "does not match, 2 agenda items no point names, 1 points with no item marker left "
            "out, 1 later points of an item already taken left out (0 gave its title a note)"
        ]

    def test_player_page_error_is_raised_and_the_agenda_is_not_asked_for(self):
        adapter = _adapter()
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("503 Server Error")
        with patch("docket.adapters.granicus.requests.get", return_value=resp) as get, \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            with pytest.raises(requests.HTTPError, match="503"):
                adapter.fetch_agenda_items(_archive_meeting())
        assert get.call_count == 1
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,)]


class TestClipFallsBackToThePlayerRows:
    """With no agenda to read, a clip's items are the player's rows exactly
    as before M5, and the reason is logged."""

    PLAYER_ROWS = [_player_row(i + 1, point) for i, point in enumerate(ALL_POINTS)]

    def _reason(self, caplog) -> list[str]:
        return [r.getMessage() for r in caplog.records
                if r.name == "docket.adapters.granicus" and "player rows kept" in r.getMessage()]

    def test_no_agenda_link(self, caplog):
        import logging

        meeting = replace(_archive_meeting(), agenda_url=None)
        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, requested, sleeps, delay = _fetch_clip(ALL_POINTS, meeting=meeting)
        assert items == self.PLAYER_ROWS
        assert len(requested) == 1 and sleeps == [(delay,)]
        assert self._reason(caplog) == ["clip 1980: player rows kept: no agenda link"]

    @pytest.mark.parametrize("error", [
        requests.HTTPError("404 Client Error"),
        requests.ConnectionError("connection refused"),
    ])
    def test_agenda_fetch_fails(self, error, caplog):
        import logging

        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, requested, sleeps, delay = _fetch_clip(ALL_POINTS, agenda=error)
        assert items == self.PLAYER_ROWS
        assert len(requested) == 2 and sleeps == [(delay,), (delay,)]
        assert self._reason(caplog) == ["clip 1980: player rows kept: the agenda fetch failed"]
        errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
        assert errors == [f"Failed to fetch agenda PDF from {_archive_meeting().agenda_url}: {error}"]

    def test_agenda_error_status(self, caplog):
        import logging

        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("404 Client Error")
        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, requested, sleeps, delay = _fetch_clip(ALL_POINTS, agenda=resp)
        assert items == self.PLAYER_ROWS
        assert len(requested) == 2 and sleeps == [(delay,), (delay,)]
        assert self._reason(caplog) == ["clip 1980: player rows kept: the agenda fetch failed"]

    def test_agenda_body_is_not_a_pdf(self, caplog):
        import logging

        page = _mock_pdf_response(b"<html>No agenda has been posted</html>")
        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, requested, sleeps, delay = _fetch_clip(ALL_POINTS, agenda=page)
        assert items == self.PLAYER_ROWS
        assert len(requested) == 2 and sleeps == [(delay,), (delay,)]
        assert self._reason(caplog) == ["clip 1980: player rows kept: the agenda is not a PDF"]
        warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        assert warnings[0].startswith(f"Expected PDF from {_archive_meeting().agenda_url}, got ")

    def test_agenda_pdf_cannot_be_read(self, caplog):
        """A body that begins `%PDF-` and that the PDF reader refuses."""
        import logging

        adapter = _adapter()

        def get(url, **kwargs):
            if "MediaPlayer.php" in url:
                return _player_response(ALL_POINTS)
            return _mock_pdf_response(b"%PDF-1.7 stub")

        with patch("docket.adapters.granicus.requests.get", side_effect=get), \
                patch("docket.adapters.granicus.extract_text_from_pdf",
                      side_effect=ValueError("No /Root object")), \
                patch("docket.adapters.granicus.time.sleep") as sleep, \
                caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items = adapter.fetch_agenda_items(_archive_meeting())
        assert items == self.PLAYER_ROWS
        assert [c.args for c in sleep.call_args_list] == [(adapter.delay,), (adapter.delay,)]
        assert self._reason(caplog) == [
            "clip 1980: player rows kept: the agenda PDF could not be read"]
        warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert warnings == [
            f"Agenda PDF from {_archive_meeting().agenda_url} could not be read: No /Root object"]

    def test_upcoming_meeting_whose_pdf_cannot_be_read_raises_as_before(self):
        adapter = _adapter()
        with patch("docket.adapters.granicus.requests.get",
                   return_value=_mock_pdf_response(b"%PDF-1.7 stub")), \
                patch("docket.adapters.granicus.extract_text_from_pdf",
                      side_effect=ValueError("No /Root object")), \
                patch("docket.adapters.granicus.time.sleep"):
            with pytest.raises(ValueError, match="No /Root object"):
                adapter.fetch_agenda_items(_upcoming_meeting())

    def test_parser_finds_no_item(self, caplog):
        import logging

        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, _, sleeps, delay = _fetch_clip(
                ALL_POINTS, agenda_text=f"ROLL CALL\n{APPROVAL_LINE}\nADJOURNMENT\n")
        assert items == self.PLAYER_ROWS
        assert sleeps == [(delay,), (delay,)]
        assert self._reason(caplog) == ["clip 1980: player rows kept: no item found in the agenda"]

    def test_agenda_prints_one_number_twice(self, caplog):
        import logging

        text = AGENDA_TEXT.replace("CONSENT ITEM 4.", "CONSENT ITEM 3.")
        with caplog.at_level(logging.INFO, logger="docket.adapters.granicus"):
            items, _, _, _ = _fetch_clip(ALL_POINTS, agenda_text=text)
        assert items == self.PLAYER_ROWS
        assert self._reason(caplog) == ["clip 1980: player rows kept: number twice in PDF"]


class TestClipAgendaPdfRequestIsFollowedByThePause:
    """A clip's agenda request is followed by the adapter's delay whatever
    came back, as the player-page request before it is: two requests, two
    pauses, and none for an agenda that is not asked for."""

    def test_pdf_that_is_read(self):
        items, requested, sleeps, delay = _fetch_clip(ALL_POINTS)
        assert len(items) == 5
        assert (len(requested), sleeps) == (2, [(delay,), (delay,)])

    def test_error_status(self):
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("503 Server Error")
        _, requested, sleeps, delay = _fetch_clip(ALL_POINTS, agenda=resp)
        assert (len(requested), sleeps) == (2, [(delay,), (delay,)])

    def test_request_that_gets_no_answer(self):
        _, requested, sleeps, delay = _fetch_clip(
            ALL_POINTS, agenda=requests.ConnectionError("connection refused"))
        assert (len(requested), sleeps) == (2, [(delay,), (delay,)])

    def test_answer_that_is_not_a_pdf(self):
        _, requested, sleeps, delay = _fetch_clip(
            ALL_POINTS, agenda=_mock_pdf_response(b"<html>No agenda has been posted</html>"))
        assert (len(requested), sleeps) == (2, [(delay,), (delay,)])

    def test_clip_with_no_agenda_link_makes_one_request_and_one_pause(self):
        meeting = replace(_archive_meeting(), agenda_url=None)
        _, requested, sleeps, delay = _fetch_clip(ALL_POINTS, meeting=meeting)
        assert (len(requested), sleeps) == (1, [(delay,)])

    def test_agenda_is_asked_for_as_the_upcoming_path_asks(self):
        """One helper makes the request for both callers: the same timeout
        and redirects."""
        adapter = _adapter()
        calls = []

        def get(url, **kwargs):
            calls.append((url, kwargs))
            if "MediaPlayer.php" in url:
                return _player_response(ALL_POINTS)
            return _mock_pdf_response(b"%PDF-1.7 stub")

        with patch("docket.adapters.granicus.requests.get", side_effect=get), \
                patch("docket.adapters.granicus.extract_text_from_pdf", return_value=AGENDA_TEXT), \
                patch("docket.adapters.granicus.time.sleep"):
            adapter.fetch_agenda_items(_archive_meeting())
            adapter.fetch_agenda_items(_upcoming_meeting())
        assert calls[1][1] == calls[2][1] == {"timeout": 60, "allow_redirects": True}


class TestEventMeetingBehavesAsBefore:
    """An upcoming meeting reads the agenda PDF and never the player page."""

    def test_event_meeting_reads_no_index_points(self):
        adapter = _adapter()
        with patch("docket.adapters.granicus.requests.get",
                   return_value=_mock_pdf_response(b"%PDF-1.7 stub")) as get, \
                patch("docket.adapters.granicus.extract_text_from_pdf", return_value=AGENDA_TEXT), \
                patch("docket.adapters.granicus.time.sleep"), \
                patch.object(GranicusAdapter, "fetch_index_points", create=True) as points:
            items = adapter.fetch_agenda_items(_upcoming_meeting())
        points.assert_not_called()
        assert get.call_count == 1
        assert [(i.external_id, i.item_number, i.title, i.video_timestamp_seconds) for i in items] == [
            ("event-2692-1", "1", TITLE_1, None),
            ("event-2692-2", "2", TITLE_2, None),
            ("event-2692-3", "3", TITLE_3, None),
            ("event-2692-4", "4", TITLE_4, None),
            ("event-2692-minutes-approval", None, APPROVAL_LINE, None),
        ]


MINUTES_URL = "https://bhamal.granicus.com/MinutesViewer.php?view_id=2&clip_id=1980"


class TestMinutesPdfDownloadIsFollowedByThePause:
    """Every minutes-PDF download the adapter makes is followed by its delay,
    whatever came back; a meeting with no minutes link makes no request and
    waits for nothing. `download_minutes_pdf` returns None for an error
    status, no answer, or a body that is not a PDF."""

    def _call(self, method: str, *, pdf, text="", minutes_url=MINUTES_URL):
        adapter = _adapter()
        meeting = replace(_archive_meeting(), minutes_url=minutes_url)
        with patch("docket.adapters.granicus.download_minutes_pdf", return_value=pdf) as download, \
                patch("docket.adapters.granicus.extract_text_from_pdf", return_value=text), \
                patch("docket.adapters.granicus.time.sleep") as sleep:
            result = getattr(adapter, method)(meeting)
        return (result, [c.args for c in download.call_args_list],
                [c.args for c in sleep.call_args_list], adapter.delay)

    def test_minutes_text_download_that_fails_is_followed_by_one_pause(self):
        result, downloads, sleeps, delay = self._call("fetch_minutes_text", pdf=None)
        assert result is None
        assert (downloads, sleeps) == ([(MINUTES_URL,)], [(delay,)])

    def test_minutes_text_that_is_read_is_followed_by_one_pause(self):
        result, downloads, sleeps, delay = self._call(
            "fetch_minutes_text", pdf=b"%PDF-1.7", text="Present on Roll Call")
        assert result == "Present on Roll Call"
        assert (downloads, sleeps) == ([(MINUTES_URL,)], [(delay,)])

    def test_minutes_text_with_no_minutes_link_makes_no_request_and_no_pause(self):
        result, downloads, sleeps, _ = self._call("fetch_minutes_text", pdf=b"%PDF-1.7",
                                                  minutes_url=None)
        assert (result, downloads, sleeps) == (None, [], [])

    def test_votes_download_that_fails_is_followed_by_one_pause(self):
        result, downloads, sleeps, delay = self._call("fetch_votes", pdf=None)
        assert result == []
        assert (downloads, sleeps) == ([(MINUTES_URL,)], [(delay,)])

    def test_votes_pdf_with_no_text_is_followed_by_one_pause(self):
        result, downloads, sleeps, delay = self._call("fetch_votes", pdf=b"%PDF-1.7", text="")
        assert result == []
        assert (downloads, sleeps) == ([(MINUTES_URL,)], [(delay,)])

    def test_votes_pdf_that_is_read_is_followed_by_one_pause(self):
        result, downloads, sleeps, delay = self._call(
            "fetch_votes", pdf=b"%PDF-1.7", text="Minutes with no recorded vote")
        assert result == []
        assert (downloads, sleeps) == ([(MINUTES_URL,)], [(delay,)])

    def test_votes_with_no_minutes_link_makes_no_request_and_no_pause(self):
        result, downloads, sleeps, _ = self._call("fetch_votes", pdf=b"%PDF-1.7",
                                                  minutes_url=None)
        assert (result, downloads, sleeps) == ([], [], [])


# --- start_time extraction tests -------------------------------------------


def _row(html: str):
    return BeautifulSoup(html, "html.parser").find("tr")


def test_upcoming_row_stores_the_time_the_city_lists():
    """The real 2026-05-19 row lists "09:00 AM" beside the hidden timestamp
    1779206400. Granicus writes that number as the listed wall time on a Pacific
    clock (16:00Z is 09:00 PDT), so the stored time is 09:00, not the 11:00 that
    reading it as an instant in Chicago gives (issue #88)."""
    raw = _adapter()._parse_upcoming_row(_row(UPCOMING_ROW_HTML))

    assert raw.meeting_date == date(2026, 5, 19)
    assert raw.start_time == time(9, 0)


def test_upcoming_row_in_winter_stores_the_listed_time():
    """Synthetic row: 1768325400 is 2026-01-13 17:30Z, 09:30 on a Pacific clock
    in standard time. The reading holds on both sides of the clock change."""
    html = UPCOMING_ROW_HTML.replace("1779206400", "1768325400").replace(
        "May 19, 2026 - 09:00 AM", "January 13, 2026 - 09:30 AM"
    )
    raw = _adapter()._parse_upcoming_row(_row(html))

    assert raw.meeting_date == date(2026, 1, 13)
    assert raw.start_time == time(9, 30)


def test_archive_row_has_a_date_and_no_start_time():
    """The real 2026-05-12 archive row lists a date and no time, and its hidden
    timestamp 1778569200 is midnight on a Pacific clock. Midnight is the absence
    of a time, so nothing is stored; the old reading stored 02:00 (issue #88)."""
    raw = _adapter()._parse_archive_row(_row(ARCHIVE_ROW_HTML))

    assert raw.meeting_date == date(2026, 5, 12)
    assert raw.start_time is None


def test_archive_row_in_winter_has_a_date_and_no_start_time():
    """Synthetic row: 1768291200 is midnight Pacific standard time on 2026-01-13."""
    html = ARCHIVE_ROW_HTML.replace("1778569200", "1768291200").replace(
        "May 12, 2026", "January 13, 2026"
    )
    raw = _adapter()._parse_archive_row(_row(html))

    assert raw.meeting_date == date(2026, 1, 13)
    assert raw.start_time is None


# --- duration extraction (plans/completed/youtube-council-channel.md, M2) ------
# `parse_duration_cell` is imported inside each test so the file still
# collects before the function exists.


class TestDuration:
    def test_archive_row_reads_its_duration_cell(self):
        row = BeautifulSoup(ARCHIVE_ROW_HTML, "html.parser").find("tr")
        raw = _adapter()._parse_archive_row(row)
        assert raw is not None
        assert raw.duration_s == 5220

    def test_archive_row_with_the_live_non_breaking_space(self):
        html = ARCHIVE_ROW_HTML.replace(">01h 27m<", ">01h&nbsp;27m<")
        row = BeautifulSoup(html, "html.parser").find("tr")
        assert _adapter()._parse_archive_row(row).duration_s == 5220

    def test_upcoming_row_has_no_duration(self):
        row = BeautifulSoup(UPCOMING_ROW_HTML, "html.parser").find("tr")
        raw = _adapter()._parse_upcoming_row(row)
        assert raw is not None
        assert raw.duration_s is None

    def test_parse_duration_cell(self):
        from docket.adapters.granicus import parse_duration_cell

        assert parse_duration_cell("01h\xa027m") == 5220
        assert parse_duration_cell("01h 27m") == 5220
        assert parse_duration_cell("43m") == 2580
        assert parse_duration_cell("01h 27m 12s") == 5232
        assert parse_duration_cell("45s") == 45
        assert parse_duration_cell("00h 06m") == 360
        assert parse_duration_cell("") is None
        assert parse_duration_cell("Video") is None
