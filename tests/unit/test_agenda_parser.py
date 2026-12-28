"""Unit tests for the agenda PDF parser.

Birmingham council agenda PDFs follow a consistent format:
- Items are introduced by `ITEM N.`, `CONSENT ITEM N.`, or `CONSENT(ph) ITEM N.`
- Item body extends from the marker to the next marker
- Sponsor in `(Submitted by ...)` parenthetical
- Page headers `Agenda – Month DD, YYYY N` appear between items and are noise

Tests run against the real 5/19/2026 BHM agenda PDF (102 items) as fixture.
"""

from pathlib import Path

import pytest

from docket.analysis.agenda_parser import (
    ParsedAgendaItem,
    parse_agenda,
    parse_minutes_approval,
)
from docket.analysis.minutes_parser import extract_text_from_pdf


FIXTURE = Path(__file__).parent.parent / "fixtures" / "granicus_bham_agenda_2026_05_19.pdf"


@pytest.fixture(scope="module")
def fixture_text() -> str:
    """Real BHM 5/19 agenda PDF text. Loaded once per test module."""
    return extract_text_from_pdf(FIXTURE.read_bytes())


@pytest.fixture(scope="module")
def items(fixture_text: str) -> list[ParsedAgendaItem]:
    return parse_agenda(fixture_text)


class TestParseAgendaCounts:
    """Item-count and id-numbering sanity."""

    def test_returns_102_items(self, items):
        # Independently verified by regex over the raw text: 5 + 12 + 85 = 102
        assert len(items) == 102

    def test_item_numbers_are_consecutive_1_to_102(self, items):
        nums = [int(i.item_number) for i in items]
        assert nums == list(range(1, 103))

    def test_item_number_is_str(self, items):
        # item_number is TEXT in the DB; keep types consistent
        assert all(isinstance(i.item_number, str) for i in items)


class TestSubstantiveItem:
    """Item 1 — substantive, sets public hearing for mayor's budget."""

    def test_item_1_marker_yields_is_consent_false(self, items):
        assert items[0].item_number == "1"
        assert items[0].is_consent is False

    def test_item_1_title_extracted(self, items):
        # First line of body is the working title
        assert "public hearing" in items[0].title.lower()
        assert items[0].title.startswith("A Resolution")

    def test_item_1_body_complete(self, items):
        body = items[0].body
        # Whole body of item 1 (single sentence)
        assert "Mayor" in body
        assert "budgets" in body
        # Body must NOT spill into item 2's content
        assert "Angels Enterprises" not in body
        assert "Beer and Wine License" not in body

    def test_item_1_sponsor_extracted(self, items):
        assert items[0].sponsor is not None
        assert "Woods" in items[0].sponsor


class TestConsentItem:
    """Item 2 — CONSENT(ph) — consent with public hearing."""

    def test_item_2_is_consent_true(self, items):
        assert items[1].item_number == "2"
        assert items[1].is_consent is True

    def test_item_2_body_extracts(self, items):
        body = items[1].body
        assert "Angels Enterprises" in body
        assert "Star Food Mart" in body

    def test_item_2_sponsor_extracted(self, items):
        assert items[1].sponsor is not None
        assert "Tate" in items[1].sponsor


class TestConsentItemNoPublicHearing:
    """Item 50 — CONSENT (no `(ph)` suffix) — most common shape."""

    def test_item_50_is_consent(self, items):
        item_50 = items[49]
        assert item_50.item_number == "50"
        assert item_50.is_consent is True

    def test_item_50_body_about_unsafe_building(self, items):
        body = items[49].body
        assert "unsafe" in body.lower()
        # Verify the page-header noise is stripped
        assert "Agenda – May 19, 2026" not in body


class TestPageHeaderStripping:
    """The PDF interleaves `Agenda – May 19, 2026 N` page headers between
    items. These must not appear in item bodies."""

    def test_no_item_body_contains_page_header(self, items):
        for item in items:
            assert "Agenda – May 19, 2026" not in item.body, (
                f"Item {item.item_number} body contains page header noise"
            )

    def test_no_item_title_contains_page_header(self, items):
        for item in items:
            assert "Agenda – May 19, 2026" not in item.title


class TestItemBoundaries:
    """Each item's body must end before the next marker — no spillover."""

    def test_item_n_body_does_not_contain_next_marker(self, items):
        for i, item in enumerate(items[:-1]):
            next_num = items[i + 1].item_number
            # The body must not contain the literal "ITEM {next_num}." marker
            assert f"ITEM {next_num}." not in item.body, (
                f"Item {item.item_number} body spills into ITEM {next_num}"
            )


class TestSponsorExtraction:
    """Sponsor is the content of (Submitted by ...). Should appear on most items."""

    def test_most_items_have_a_sponsor(self, items):
        with_sponsor = sum(1 for i in items if i.sponsor)
        # Empirical: nearly all items carry a (Submitted by ...) line
        assert with_sponsor >= len(items) * 0.9, (
            f"Only {with_sponsor}/{len(items)} items have a sponsor — too few"
        )

    def test_sponsor_does_not_include_recommended_by(self, items):
        # The PDF has both (Submitted by ...) and (Recommended by ...) — only
        # the first should be captured as sponsor.
        for item in items:
            if item.sponsor:
                assert "Recommended by" not in item.sponsor


class TestEdgeCases:
    def test_empty_input_returns_empty_list(self):
        assert parse_agenda("") == []

    def test_no_items_in_input_returns_empty_list(self):
        text = "AGENDA\nROLL CALL\nADJOURNMENT"
        assert parse_agenda(text) == []


class TestParseMinutesApproval:
    """The un-numbered "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: ..." preamble
    line is how the council adopts earlier minutes. It has no ITEM marker, so
    parse_agenda never sees it."""

    def test_extracts_approval_line_from_real_agenda(self, fixture_text):
        assert parse_minutes_approval(fixture_text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026"
        )

    def test_returns_none_when_only_minutes_not_ready(self):
        text = (
            "ROLL CALL\n"
            "MINUTES NOT READY: March 3, 2026 – May 19, 2026\n"
            "COMMUNICATIONS FROM THE MAYOR\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) is None

    def test_matches_clerk_typo_without_of(self):
        text = (
            "ROLL CALL\n"
            "APPROVAL MINUTES FROM PREVIOUS MEETINGS: May 5, 12, 19 and 26, 2026\n"
            "MINUTES NOT READY: June 2, 2026 – July 14, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL MINUTES FROM PREVIOUS MEETINGS: May 5, 12, 19 and 26, 2026"
        )

    def test_joins_date_list_wrapped_onto_next_line(self):
        text = (
            "ROLL CALL\n"
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9, 16,\n"
            "23 & 30, 2026\n"
            "MINUTES NOT READY: July 7, 2026 – August 25, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9, 16, 23 & 30, 2026"
        )

    def test_matches_previous_minutes_wording(self):
        """Real 2025-07-08 agenda wording."""
        text = (
            "ROLL CALL\n"
            "APPROVAL OF PREVIOUS MINUTES: March 4, 11, 18 and 25, 2025\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF PREVIOUS MINUTES: March 4, 11, 18 and 25, 2025"
        )

    def test_joins_continuation_when_first_line_already_has_a_year(self):
        text = (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: Dec. 2, 9, 16, 23 & 30, 2025, January 6, 13,\n"
            "20 & 27, 2026\n"
            "MINUTES NOT READY: February 3, 2026 – April 28, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: Dec. 2, 9, 16, 23 & 30, 2025, "
            "January 6, 13, 20 & 27, 2026"
        )

    def test_joins_continuation_across_a_whitespace_only_line(self):
        text = (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9, 16,\n"
            " \n"
            "23 & 30, 2026\n"
            "MINUTES NOT READY: July 7, 2026 – August 25, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9, 16, 23 & 30, 2026"
        )

    def test_complete_line_does_not_absorb_a_later_date_line(self):
        """Once the approval line ends in a year it is finished; a date further
        down the preamble (a header, a not-ready range) is not part of it."""
        text = (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026\n"
            "\n"
            "\n"
            "May 19, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3 – 24, 2026"
        )

    def test_does_not_absorb_the_minutes_not_ready_line(self):
        """A yearless approval line must not borrow the year from the next header."""
        text = (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9 & 16\n"
            "MINUTES NOT READY: July 7, 2026 – August 25, 2026\n"
            "ITEM 1.\nA Resolution doing a thing.\n"
        )
        assert parse_minutes_approval(text) == (
            "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: June 2, 9 & 16"
        )

    def test_ignores_approval_wording_inside_item_bodies(self):
        text = (
            "ROLL CALL\n"
            "ITEM 1.\nA Resolution authorizing the\n"
            "Approval of Minutes from January 6, 2026 as corrected.\n"
        )
        assert parse_minutes_approval(text) is None

    def test_empty_input_returns_none(self):
        assert parse_minutes_approval("") is None


# ---------------------------------------------------------------------------
# Plan `birmingham-items-match-city-documents`, M1: every marker the clerk
# writes, and a body that ends at the next marker, section heading or closing
# note. The texts below are in the shape pdfplumber gives: each marker alone
# on its line, headings alone on their lines, a page header alone on its line.
# ---------------------------------------------------------------------------

AGENDAS = Path(__file__).parent.parent / "fixtures" / "agendas"

FIRST = "ITEM 90.\nA Resolution about the first thing. (Submitted by the Mayor)\n"
FIRST_BODY = "A Resolution about the first thing. (Submitted by the Mayor)"

SECTION_HEADINGS = (
    "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS",
    "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE",
    "CONSIDERATION OF CONSENT AGENDA",
    "COMMUNICATIONS FROM THE CITY CLERK",
)
CLOSING_HEADINGS = (
    "OLD AND NEW BUSINESS",
    "PRESENTATIONS",
    "REQUEST FROM THE PUBLIC",
    "ADJOURNMENT",
    "REGULAR MEETING OF THE COUNCIL",
)
CLOSING_NOTE = "NOTE: The following matters were withdrawn"


class TestMarkerPrefixes:
    """A marker's whole prefix belongs to the marker, never to the body before."""

    @pytest.mark.parametrize(
        "marker, number, consent",
        [
            ("P ITEM 6.", "6", False),
            ("(ph) ITEM 2.", "2", False),
            ("P(ph) ITEM 1.", "1", False),
            ("P (ph) ITEM 1.", "1", False),
            ("CONSENT (ph) ITEM 2.", "2", True),
            ("CONSENT(ph) ITEM 2.", "2", True),
            ("CONSENT ( ph ) ITEM 2.", "2", True),
            ("Consent (PH) ITEM 2.", "2", True),
        ],
    )
    def test_prefix_is_not_left_on_the_body_before(self, marker, number, consent):
        text = FIRST + marker + "\nA Resolution about the second thing.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["90", number]
        assert items[0].body == FIRST_BODY
        assert items[1].body == "A Resolution about the second thing."
        assert items[1].is_consent is consent

    @pytest.mark.parametrize("word", ["ADDENDUM", "ADDENUM"])
    def test_addendum_marker_is_found_and_the_word_not_left_behind(self, word):
        number = "76" if word == "ADDENDUM" else "77"
        text = FIRST + f"{word} ITEM {number}.\nA Resolution added on the floor.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["90", number]
        assert items[0].body == FIRST_BODY
        assert items[1].body == "A Resolution added on the floor."
        assert items[1].is_consent is False

    def test_addendum_before_p_with_tabs_leaves_nothing_behind(self):
        text = FIRST + "ADDENDUM      P\t\tITEM 46.\nAn Ordinance added on the floor.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["90", "46"]
        assert items[0].body == FIRST_BODY
        assert items[1].is_consent is False

    def test_addendum_before_consent_is_a_consent_item(self):
        text = FIRST + "ADDENDUM CONSENT ITEM 76.\nA Resolution added on the floor.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["90", "76"]
        assert items[0].body == FIRST_BODY
        assert items[1].is_consent is True

    def test_p_at_the_end_of_the_line_before_stays_on_the_body(self):
        text = (
            "ITEM 4.\nA Resolution adopting the schedule in\nAppendix P\n"
            "ITEM 5.\nA Resolution about the fifth thing.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["4", "5"]
        assert items[0].body == "A Resolution adopting the schedule in Appendix P"

    def test_a_letter_before_p_is_not_a_prefix(self):
        text = "ITEM 4.\nA Resolution about the MAP ITEM 5.\nAn Ordinance.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["4", "5"]
        assert items[0].body == "A Resolution about the MAP"

    def test_addendum_at_the_end_of_the_line_before_stays_on_the_body(self):
        text = (
            "ITEM 4.\nA Resolution adopting the changes set out in the Addendum\n"
            "ITEM 5.\nA Resolution about the fifth thing.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["4", "5"]
        assert items[0].body == "A Resolution adopting the changes set out in the Addendum"

    def test_item_at_the_end_of_a_longer_word_is_not_a_marker(self):
        text = "ITEM 4.\nA Resolution amending budget LINEITEM 5. The rest follows.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["4"]
        assert items[0].body == "A Resolution amending budget LINEITEM 5. The rest follows."

    def test_marker_with_damage_in_front_is_still_found(self):
        text = FIRST + "ONSENT ITEM 12.\nA Resolution about the twelfth thing.\n"
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["90", "12"]
        assert items[1].body == "A Resolution about the twelfth thing."


class TestMarkerStop:
    """The full stop may follow a space, and may be missing at a line's end."""

    def test_space_before_the_full_stop_yields_two_items(self):
        text = (
            "CONSENT ITEM 51.\nA Resolution about fifty-one.\n"
            "CONSENT ITEM 52 .\nA Resolution about fifty-two.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["51", "52"]
        assert items[0].body == "A Resolution about fifty-one."
        assert items[1].body == "A Resolution about fifty-two."
        assert items[1].is_consent is True

    def test_no_full_stop_alone_on_its_line_yields_an_item(self):
        text = (
            "CONSENT ITEM 27.\nA Resolution about twenty-seven.\n"
            "CONSENT ITEM 28\nA Resolution about twenty-eight.\n"
            "CONSENT ITEM 29.\nA Resolution about twenty-nine.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["27", "28", "29"]
        assert items[0].body == "A Resolution about twenty-seven."
        assert items[1].body == "A Resolution about twenty-eight."
        assert items[1].is_consent is True

    def test_no_full_stop_at_the_end_of_the_text_yields_an_item(self):
        items = parse_agenda("ITEM 1.\nA Resolution.\nITEM 2")
        assert [i.item_number for i in items] == ["1", "2"]

    def test_no_full_stop_inside_a_sentence_is_not_a_marker(self):
        text = (
            "CONSENT ITEM 27.\nA Resolution as amended by CONSENT ITEM 28 of\n"
            "the budget, and for other purposes.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["27"]
        assert "CONSENT ITEM 28 of the budget" in items[0].body

    def test_item_in_mixed_case_in_prose_is_not_a_marker(self):
        text = (
            "ITEM 4.\nA Resolution amending the contract pursuant to Item 5. The Director\n"
            "of Finance is authorized to pay.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["4"]
        assert "pursuant to Item 5. The Director of Finance" in items[0].body


class TestBodyEnds:
    """A body ends at the next marker, section heading or closing note."""

    def test_section_heading_and_page_header_between_items_are_on_neither(self):
        text = (
            "CONSENT (ph) ITEM 2.\nA Resolution authorizing the abatement of the following\n"
            "ID Number 012900173028005000\n"
            "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS\n"
            "Agenda – December 2, 2025 8\n"
            "CONSENT ITEM 19.\nAn Ordinance to further amend the budget.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["2", "19"]
        assert items[0].body == (
            "A Resolution authorizing the abatement of the following "
            "ID Number 012900173028005000"
        )
        assert items[1].body == "An Ordinance to further amend the budget."

    @pytest.mark.parametrize("heading", SECTION_HEADINGS + ("ADDENDUM",))
    def test_each_section_heading_is_dropped_from_the_end(self, heading):
        text = FIRST + f"  {heading}  \n\nITEM 91.\nA Resolution.\n"
        items = parse_agenda(text)
        assert items[0].body == FIRST_BODY

    def test_two_section_headings_in_a_row_are_both_dropped(self):
        text = (
            FIRST
            + "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE\n"
            + "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS\n"
            + "ITEM 91.\nA Resolution.\n"
        )
        assert parse_agenda(text)[0].body == FIRST_BODY

    def test_section_heading_inside_a_body_is_kept(self):
        """Only trailing headings go; a heading's words in the middle of an
        item's text are the item's."""
        text = (
            "ITEM 4.\nA Resolution moving this matter to\n"
            "CONSIDERATION OF CONSENT AGENDA\nat the next meeting.\n"
        )
        assert parse_agenda(text)[0].body == (
            "A Resolution moving this matter to CONSIDERATION OF CONSENT AGENDA "
            "at the next meeting."
        )

    def test_closing_headings_are_not_on_the_last_item(self):
        text = (
            FIRST
            + "OLD AND NEW BUSINESS\nPRESENTATIONS\nREQUEST FROM THE PUBLIC\n"
            + "Agenda – July 7, 2026 26\nADJOURNMENT\n"
        )
        items = parse_agenda(text)
        assert len(items) == 1
        assert items[0].body == FIRST_BODY

    @pytest.mark.parametrize("heading", CLOSING_HEADINGS)
    def test_each_closing_heading_ends_the_body(self, heading):
        text = FIRST + f" {heading} \nWords that belong to no item.\n"
        assert parse_agenda(text)[0].body == FIRST_BODY

    def test_closing_note_is_not_on_the_last_item(self):
        text = (
            FIRST
            + "NOTE: The following matters were withdrawn:\n"
            + "Those properties declared by Resolution No. 1204-26 to be noxious:\n"
            + "EEN2026-02417 22-26-4-26-14.000 RR; 1230 16TH ST N\n"
        )
        items = parse_agenda(text)
        assert len(items) == 1
        assert items[0].body == FIRST_BODY

    def test_items_on_an_addendum_page_after_the_note_are_found(self):
        text = (
            "CONSENT ITEM 75.\nA Resolution about seventy-five.\n"
            "OLD AND NEW BUSINESS\nPRESENTATIONS\nREQUEST FROM THE PUBLIC\nADJOURNMENT\n"
            "NOTE: The following matters were withdrawn:\n"
            "EEN2026-02417 22-26-4-26-14.000 RR; 1230 16TH ST N\n"
            "ADDENDUM\nREGULAR MEETING OF THE COUNCIL\nCITY OF BIRMINGHAM, ALABAMA\n"
            "July 7, 2026 – 9:30 A.M.\n"
            "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE\n"
            "ITEM 76.\nA Resolution about seventy-six.\n"
            "P ITEM 77.\nAn Ordinance about seventy-seven.\n"
        )
        items = parse_agenda(text)
        assert [i.item_number for i in items] == ["75", "76", "77"]
        assert [i.body for i in items] == [
            "A Resolution about seventy-five.",
            "A Resolution about seventy-six.",
            "An Ordinance about seventy-seven.",
        ]

    def test_addendum_page_straight_after_an_item_is_not_on_it(self):
        text = (
            "CONSENT ITEM 75.\nA Resolution about seventy-five.\n"
            "ADDENDUM\nREGULAR MEETING OF THE COUNCIL\nCITY OF BIRMINGHAM, ALABAMA\n"
            "ITEM 76.\nA Resolution about seventy-six.\n"
        )
        items = parse_agenda(text)
        assert [i.body for i in items] == [
            "A Resolution about seventy-five.",
            "A Resolution about seventy-six.",
        ]

    def test_trailing_line_of_capitals_that_is_no_heading_is_kept(self):
        text = (
            "CONSENT ITEM 3.\nA Resolution authorizing the abatement of weeds at\n"
            "1230 16TH ST N; LOT 9 BLK 3\nBANFILL TRACT\n"
            "CONSENT ITEM 4.\nA Resolution.\n"
        )
        assert parse_agenda(text)[0].body == (
            "A Resolution authorizing the abatement of weeds at "
            "1230 16TH ST N; LOT 9 BLK 3 BANFILL TRACT"
        )

    def test_note_of_another_kind_is_kept(self):
        text = "ITEM 4.\nA Resolution about a thing.\nNOTE: This item requires five votes.\n"
        assert parse_agenda(text)[0].body == (
            "A Resolution about a thing. NOTE: This item requires five votes."
        )


def _assert_clean_bodies(items):
    for item in items:
        for phrase in SECTION_HEADINGS + CLOSING_HEADINGS + (CLOSING_NOTE,):
            assert phrase not in item.body, (
                f"item {item.item_number} holds {phrase!r}"
            )
        last = item.body.split()[-1] if item.body.split() else ""
        assert last not in ("P", "CONSENT", "(ph)", "ADDENDUM"), (
            f"item {item.item_number} ends in the prefix {last!r}"
        )


class TestWholeAgendas:
    """The city's agendas of clips 1994 and 1931 as `extract_text_from_pdf`
    gave them on 2026-12-21, and clip 1994 again as `pdftotext -layout` gave
    it (counts only on that one: its spacing is not what production reads)."""

    def test_clip_1994_pdfplumber(self):
        items = parse_agenda((AGENDAS / "agenda-1994-pdfplumber.txt").read_text())
        assert [int(i.item_number) for i in items] == list(range(1, 66))
        assert sum(1 for i in items if i.is_consent) == 60
        _assert_clean_bodies(items)

    def test_clip_1994_item_28_has_no_full_stop_and_is_its_own_item(self):
        items = parse_agenda((AGENDAS / "agenda-1994-pdfplumber.txt").read_text())
        by_number = {i.item_number: i for i in items}
        assert "5769 Martin Luther Avenue" in by_number["28"].body
        assert "5769 Martin Luther Avenue" not in by_number["27"].body

    def test_clip_1994_last_agenda_item_and_addendum_item(self):
        items = parse_agenda((AGENDAS / "agenda-1994-pdfplumber.txt").read_text())
        by_number = {i.item_number: i for i in items}
        assert by_number["64"].body.endswith("and the Planning and Zoning Committee)**")
        assert by_number["65"].body.startswith(
            "An Ordinance authorizing temporary protective security services"
        )
        assert by_number["65"].is_consent is False

    def test_clip_1931_pdfplumber(self):
        items = parse_agenda((AGENDAS / "agenda-1931-pdfplumber.txt").read_text())
        assert len(items) == 73
        assert len({i.item_number for i in items}) == 73
        assert sum(1 for i in items if i.is_consent) == 69
        _assert_clean_bodies(items)

    def test_clip_1994_layout_text_counts(self):
        items = parse_agenda((AGENDAS / "agenda-1994-layout.txt").read_text())
        assert len(items) == 65
        assert sum(1 for i in items if i.is_consent) == 60


# --- item_sections: the section heading each item stands under ------------------------
#
# Plan `birmingham-vote-linking-pilot`, M3. The three fixtures are whole agendas of tuning
# meetings of the pilot, as `extract_text_from_pdf` gave them: clip 482 (2010-09-21), clip 985
# (2016-06-28) and clip 1602 (2022). `item_sections` is imported inside each test, so the
# file collects before the function exists.

PILOT = Path(__file__).parent.parent / "fixtures" / "agendas" / "pilot"
FINAL_PASSAGE = "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE"
INTRODUCTION = "INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS"
CLERK = "COMMUNICATIONS FROM THE CITY CLERK"
CONSENT_AGENDA = "CONSIDERATION OF CONSENT AGENDA"

PILOT_AGENDAS = {
    "482": ("ba13946e96a25429125297164a5c21dc3e72415841f88f064a094f909e4bc15c",
            [(1, 30, INTRODUCTION)]),
    "985": ("2f711fbbdad54147fb9dd037bbaf8f1736403c19f64cdbf34e340d984e71af2f",
            [(1, 6, FINAL_PASSAGE), (7, 69, INTRODUCTION)]),
    "1602": ("109b299892db06ade359be1d8ec3060c3343fb6c284da642d97558da8784bc2a",
             [(1, 6, FINAL_PASSAGE), (7, 31, INTRODUCTION), (32, 33, CLERK)]),
}


@pytest.mark.parametrize("clip", sorted(PILOT_AGENDAS))
def test_item_sections_of_a_whole_agenda(clip):
    import hashlib

    from docket.analysis.agenda_parser import item_sections

    sha256, runs = PILOT_AGENDAS[clip]
    raw = (PILOT / f"agenda-{clip}.txt").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == sha256
    text = raw.decode("utf-8")
    expected = {str(n): heading for first, last, heading in runs for n in range(first, last + 1)}
    sections = item_sections(text)
    assert sections == expected
    # In the order of the text, and the items are parse_agenda's.
    assert list(sections) == [item.item_number for item in parse_agenda(text)]
    # The consent agenda's heading stands in the order of business, before the first item, and
    # another heading follows it: no item is under it.
    assert f"\n{CONSENT_AGENDA}\n" in text and CONSENT_AGENDA not in sections.values()


def _sections(text: str):
    from docket.analysis.agenda_parser import item_sections

    return item_sections(text)


def test_an_item_before_any_heading_has_no_section():
    text = f"REGULAR MEETING OF THE COUNCIL\nITEM 1.\nA Resolution.\n{INTRODUCTION}\nCONSENT ITEM 2.\nAn Ordinance.\n"
    assert _sections(text) == {"1": None, "2": INTRODUCTION}


def test_an_items_section_is_the_last_heading_line_before_its_marker():
    text = (f"{CONSENT_AGENDA}\n{FINAL_PASSAGE}\nITEM 1.\nA Resolution.\nITEM 2.\nAnother.\n"
            f"{INTRODUCTION}\nP ITEM 3.\nAn Ordinance.\n{CLERK}\nADDENDUM\nADDENDUM ITEM 4.\nAdded.\n")
    assert _sections(text) == {"1": FINAL_PASSAGE, "2": FINAL_PASSAGE, "3": INTRODUCTION, "4": "ADDENDUM"}


def test_a_headings_words_inside_a_body_are_not_a_heading():
    text = (f"{FINAL_PASSAGE}\nITEM 1.\nA Resolution received under {CLERK} on May 5, 2016, and listed\n"
            f"under the {INTRODUCTION}: of the agenda.\n{INTRODUCTION} (continued)\nITEM 2.\nAnother.\n")
    assert _sections(text) == {"1": FINAL_PASSAGE, "2": FINAL_PASSAGE}


def test_a_heading_line_may_be_set_in_from_the_margin_with_spaces_and_tabs():
    text = f"ITEM 1.\nA Resolution.\n \t{INTRODUCTION}\t \nITEM 2.\nAnother.\n"
    assert _sections(text) == {"1": None, "2": INTRODUCTION}
    # Spaces and tabs only: any other character on the line and it is not the heading.
    assert _sections(f"ITEM 1.\nA Resolution.\n*{INTRODUCTION}\nITEM 2.\nAnother.\n") == {"1": None, "2": None}
    assert _sections(f"ITEM 1.\nA Resolution.\n{INTRODUCTION.title()}\nITEM 2.\nAnother.\n") == {"1": None, "2": None}


def test_an_item_number_met_twice_keeps_its_first_section():
    text = (f"{FINAL_PASSAGE}\nITEM 1.\nA Resolution.\n{INTRODUCTION}\nITEM 2.\nAnother.\n"
            f"{CLERK}\nITEM 1.\nPrinted again.\n")
    assert _sections(text) == {"1": FINAL_PASSAGE, "2": INTRODUCTION}


def test_item_sections_finds_every_form_of_marker_parse_agenda_finds():
    text = (f"{INTRODUCTION}\nP(ph) ITEM 1.\nOne.\nCONSENT ITEM 2\nTwo.\nADDENUM CONSENT ITEM 3 .\nThree.\n"
            "pursuant to Item 4. of the agenda\n")
    assert _sections(text) == {"1": INTRODUCTION, "2": INTRODUCTION, "3": INTRODUCTION}
    assert list(_sections(text)) == [item.item_number for item in parse_agenda(text)]


def test_item_sections_of_text_with_no_marker_is_empty():
    assert _sections("") == {}
    assert _sections(f"REGULAR MEETING OF THE COUNCIL\n{INTRODUCTION}\nMINUTES NOT READY\n") == {}
