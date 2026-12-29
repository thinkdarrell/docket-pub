"""Unit tests for GenericCMS date parsing from filenames."""

import logging
from datetime import date
from unittest.mock import MagicMock, patch

import pytest
import requests

from docket.adapters.generic_cms import GenericCMSAdapter


class TestParseDateFromFilename:
    """Tests for GenericCMSAdapter._parse_date_from_filename().

    Homewood uses MMDDYY prefixes with varying separators:
        042726+Council+Agenda.pdf      -> 2026-04-27 (plus signs)
        03+23+26+Council+Agenda.pdf    -> 2026-03-23 (spaces in date)
        051925_Council_Agenda_.pdf     -> 2025-05-19 (underscores)
        040824 Council Agenda .pdf     -> 2024-04-08 (spaces)
        032723%20Council%20Agenda.pdf  -> 2023-03-27 (URL encoded)
    """

    parse = staticmethod(GenericCMSAdapter._parse_date_from_filename)

    # --- Standard MMDDYY formats -------------------------------------------

    def test_plus_separator(self):
        assert self.parse("042726+Council+Agenda.pdf") == date(2026, 4, 27)

    def test_underscore_separator(self):
        assert self.parse("051925_Council_Agenda_.pdf") == date(2025, 5, 19)

    def test_space_separator(self):
        assert self.parse("040824 Council Agenda .pdf") == date(2024, 4, 8)

    def test_url_encoded_spaces(self):
        assert self.parse("032723%20Council%20Agenda.pdf") == date(2023, 3, 27)

    # --- Spaced digits in date ----------------------------------------------

    def test_spaced_digits(self):
        """03+23+26 -> month=03, day=23, year=26."""
        assert self.parse("03+23+26+Council+Agenda.pdf") == date(2026, 3, 23)

    def test_spaced_digits_with_real_spaces(self):
        assert self.parse("03 11 24 Council Agenda .pdf") == date(2024, 3, 11)

    # --- Special meeting types ----------------------------------------------

    def test_special_called(self):
        assert self.parse("012926+Special+Called+Council+Meeting+Agenda.pdf") == date(2026, 1, 29)

    def test_minutes(self):
        assert self.parse("030926+Council+Meeting+Minutes.pdf") == date(2026, 3, 9)

    # --- Edge cases ---------------------------------------------------------

    def test_no_date_prefix(self):
        assert self.parse("Hwd+Org+Chart.pdf") is None

    def test_budget_presentation(self):
        assert self.parse("Budget_Presentation.pdf") is None

    def test_invalid_month(self):
        assert self.parse("130126+Council.pdf") is None

    def test_invalid_day(self):
        assert self.parse("013226+Council.pdf") is None

    def test_suffix_version_number(self):
        """Filenames with _2 suffix should still parse the date."""
        assert self.parse("042726+Council+Agenda_2.pdf") == date(2026, 4, 27)

    def test_audio_file(self):
        assert self.parse("052225_Special_Called_Council.wav") == date(2025, 5, 22)

    def test_oldest_in_archive(self):
        assert self.parse("011022+Council+Agenda.pdf") == date(2022, 1, 10)


class TestListMeetingsUnreadArchives:
    """A listing of which no archive page could be read is a failed listing.

    Plan `four-debts-before-the-big-jobs`, M5: with every page unread the
    method used to return [], which the ingest counted as a clean visit.
    One page of several unread is still a listing (decision `0173`'s rule
    for one city of several, applied inside one city).
    """

    PAGE_A = "https://example.invalid/city-council-archives"
    PAGE_B = "https://example.invalid/bza-archives"

    @staticmethod
    def _response(text: str = "", status_error: Exception | None = None):
        resp = MagicMock()
        resp.text = text
        if status_error is not None:
            resp.raise_for_status.side_effect = status_error
        return resp

    def test_list_meetings_raises_when_no_archive_page_could_be_read(self):
        adapter = GenericCMSAdapter("homewood", {"archive_urls": [self.PAGE_A, self.PAGE_B]})
        with patch(
            "docket.adapters.generic_cms.requests.get",
            side_effect=requests.ConnectionError("network down"),
        ) as get, patch("docket.adapters.generic_cms.time.sleep"):
            with pytest.raises(requests.RequestException) as raised:
                adapter.list_meetings()
        assert str(raised.value).startswith("no archive page could be read (2 of 2 failed")
        assert "network down" in str(raised.value)
        assert [c.args[0] for c in get.call_args_list] == [self.PAGE_A, self.PAGE_B]

    def test_list_meetings_raises_when_the_only_page_answers_an_error_status(self):
        adapter = GenericCMSAdapter("homewood", {"archive_urls": [self.PAGE_A]})
        resp = self._response(status_error=requests.HTTPError("500 Server Error"))
        with patch("docket.adapters.generic_cms.requests.get", return_value=resp), \
                patch("docket.adapters.generic_cms.time.sleep"):
            with pytest.raises(requests.RequestException) as raised:
                adapter.list_meetings()
        assert str(raised.value).startswith("no archive page could be read (1 of 1 failed")
        assert "500 Server Error" in str(raised.value)

    def test_list_meetings_returns_what_it_read_when_one_page_of_two_failed(self, caplog):
        adapter = GenericCMSAdapter("homewood", {"archive_urls": [self.PAGE_A, self.PAGE_B]})
        page = self._response('<a href="/files/042726+Council+Agenda.pdf">AGENDA</a>')
        with patch(
            "docket.adapters.generic_cms.requests.get",
            side_effect=[requests.ConnectionError("network down"), page],
        ), patch("docket.adapters.generic_cms.time.sleep"):
            with caplog.at_level(logging.WARNING, logger="docket.adapters.generic_cms"):
                meetings = adapter.list_meetings()
        assert [m.meeting_date for m in meetings] == [date(2026, 4, 27)]
        warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        assert warnings[0].startswith("Failed to fetch https://example.invalid/")

    def test_list_meetings_returns_no_meeting_for_a_page_with_no_pdf_link(self):
        adapter = GenericCMSAdapter("homewood", {"archive_urls": [self.PAGE_A]})
        page = self._response("<p>nothing posted</p>")
        with patch("docket.adapters.generic_cms.requests.get", return_value=page), \
                patch("docket.adapters.generic_cms.time.sleep"):
            assert adapter.list_meetings() == []

    def test_list_meetings_with_no_archive_page_configured_returns_no_meeting(self):
        """No page asked for is not a page that failed: nothing raises."""
        adapter = GenericCMSAdapter("homewood", {"archive_urls": []})
        with patch("docket.adapters.generic_cms.requests.get") as get, \
                patch("docket.adapters.generic_cms.time.sleep"):
            assert adapter.list_meetings() == []
        get.assert_not_called()
