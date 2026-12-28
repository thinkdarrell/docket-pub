"""docket.analysis.agenda_match: one meeting's stored rows against its agenda PDF.

The stored rows here are built in the shapes archived Birmingham council
meetings hold (plan `birmingham-items-match-city-documents`, M3): a player
row is a marker line, a line break, then the agenda's text cut at 255
characters, with no description; a bare marker is `(ph)`, two tabs, `ITEM 2.`
and nothing else; a clerk's note stands on the marker line; a PDF row has a
title with no marker and a description. The module's names are imported inside
each test, so the file collects before the module exists.
"""

from __future__ import annotations

import pytest

from docket.analysis.agenda_parser import ParsedAgendaItem

TITLE = (
    "A Resolution authorizing the Mayor to execute an agreement with Acme Paving Company, "
    "Birmingham, Alabama, in an amount not to exceed $125,000.00, for the resurfacing of streets "
    "in the Ensley neighborhood, said funds to come from the Capital Fund, and setting a public "
    "hearing for January 6, 2026, to hear all interested parties on the matter herein described"
)
OTHER_TITLE = (
    "An Ordinance to further amend the General Fund Budget for the fiscal year ending June 30, 2026, "
    "by appropriating $40,000.00 to the Department of Public Works"
)
ATTRIBUTION = " (Submitted by the Mayor) (Recommended by the Director of Finance)**"


def _parsed(number: str, title: str = TITLE, *, consent: bool = False, sponsor: str | None = "the Mayor"):
    return ParsedAgendaItem(
        item_number=number, title=title, body=title + ATTRIBUTION, sponsor=sponsor, is_consent=consent)


def _player(title: str, **more) -> dict:
    """A row from the video player: the label cut at 255 characters, no description."""
    return {"id": more.pop("id", 1), "title": title[:255], "description": None, "item_number": "7", **more}


def _pdf_row(number: str, title: str, **more) -> dict:
    return {"id": more.pop("id", 1), "title": title, "description": title + ATTRIBUTION,
            "item_number": number, **more}


def _enrich(title, description, is_consent):
    return {"clean_title": title, "sponsor": None, "dollars_amount": 125000, "topic": "roads"}


def _one(row: dict, *parsed):
    from docket.analysis.agenda_match import match_rows

    result = match_rows([row], list(parsed) or [_parsed("13")])
    assert result.skip_reason is None
    assert len(result.rows) == 1
    return result.rows[0]


# --- leading_marker -----------------------------------------------------------


@pytest.mark.parametrize(
    "title, number, marker, is_addendum",
    [
        ("CONSENT ITEM 13.\nA Resolution", "13", "CONSENT ITEM 13.", False),
        ("ITEM 5.\nAn Ordinance", "5", "ITEM 5.", False),
        ("P ITEM 6.\nAn Ordinance", "6", "P ITEM 6.", False),
        ("(ph)\t\tITEM 2.", "2", "(ph)\t\tITEM 2.", False),
        ("P(ph) ITEM 1. WITHDRAWN\nA Resolution", "1", "P(ph) ITEM 1.", False),
        ("CONSENT (ph) ITEM 2.\nA Resolution", "2", "CONSENT (ph) ITEM 2.", False),
        ("CONSENT(ph) ITEM 12.\nA Resolution", "12", "CONSENT(ph) ITEM 12.", False),
        ("( ph ) ITEM 3.\nA Resolution", "3", "( ph ) ITEM 3.", False),
        ("CONSENT ITEM 52 .\nA Resolution", "52", "CONSENT ITEM 52 .", False),
        ("ITEM 5. A Resolution on the marker's line", "5", "ITEM 5.", False),
        ("AFTER TABLE P  ITEM 29.", "29", "P  ITEM 29.", False),
        ("After Reconsideration Item 19", "19", "Item 19", False),
        ("ITEM 123.\nA Resolution", "123", "ITEM 123.", False),
        ("ADDENDUM ITEM 76.\nA Resolution", "76", "ADDENDUM ITEM 76.", True),
        ("ADDENUM ITEM 77.\nA Resolution", "77", "ADDENUM ITEM 77.", True),
        ("ADDENDUM      P\t\tITEM 46.", "46", "ADDENDUM      P\t\tITEM 46.", True),
        ("Addendum Item 54.\nA Resolution", "54", "Addendum Item 54.", True),
        ("Addendum Item #41", "41", "Addendum Item #41", True),
        ("ITEM 76.  ADDENDUM", "76", "ITEM 76.  ADDENDUM", True),
        ("ITEM 76.  ADDENDUM\nA Resolution", "76", "ITEM 76.  ADDENDUM", True),
        ("ADDENDUM - LATE ITEM 9.\nA Resolution", "9", "ITEM 9.", True),
    ],
)
def test_leading_marker_forms(title, number, marker, is_addendum):
    from docket.analysis.agenda_match import leading_marker

    found = leading_marker(title)
    assert (found.number, found.marker, found.is_addendum) == (number, marker, is_addendum)
    assert title[found.start:found.end] == marker


@pytest.mark.parametrize(
    "title",
    [
        None,
        "",
        "ROLL CALL",
        "ADJOURNMENT",
        "ADDENDUM 54.",
        "ITEM.",
        # The marker is sought in the first line only.
        "WITHDRAWN\nITEM 5.\nA Resolution",
        # And at most 40 characters into it.
        "A Resolution to amend the budget as in the ITEM 5. of last year",
    ],
)
def test_no_leading_marker(title):
    from docket.analysis.agenda_match import leading_marker

    assert leading_marker(title) is None


def test_marker_may_begin_exactly_forty_characters_in():
    from docket.analysis.agenda_match import leading_marker

    assert leading_marker("x" * 39 + " ITEM 5.").number == "5"
    assert leading_marker("x" * 40 + " ITEM 5.") is None


def test_an_addendum_in_the_text_after_the_marker_is_not_the_markers():
    from docket.analysis.agenda_match import leading_marker

    found = leading_marker("ITEM 5. Addendum to the agreement with Acme")
    assert (found.marker, found.is_addendum) == ("ITEM 5.", False)


def test_p_at_the_end_of_a_word_is_not_part_of_the_marker():
    from docket.analysis.agenda_match import leading_marker

    assert leading_marker("MAP ITEM 5.").marker == "ITEM 5."


# --- match_rows: the outcomes --------------------------------------------------


def test_player_row_cut_at_255_characters_is_matched_on_text():
    row = _player("CONSENT ITEM 13.\n" + TITLE)
    assert len(row["title"]) == 255 and len(TITLE) > 255
    match = _one(row)
    assert match.outcome == "matched_text"
    assert match.parsed.item_number == "13"
    assert match.marker.number == "13"


def test_the_number_is_the_markers_and_not_the_rows_position():
    match = _one(_player("CONSENT ITEM 13.\n" + TITLE, item_number="2"), _parsed("2", OTHER_TITLE), _parsed("13"))
    assert (match.outcome, match.parsed.item_number) == ("matched_text", "13")


def test_spacing_case_and_punctuation_do_not_count():
    stored = "CONSENT ITEM 13.\n" + TITLE.upper().replace(" ", "  ").replace(",", "").replace("  THE  ", "\nthe ")
    assert _one(_player(stored)).outcome == "matched_text"


def test_text_on_the_markers_line_is_matched():
    assert _one(_player("ITEM 13. " + TITLE)).outcome == "matched_text"


def test_clerks_note_before_the_text_is_matched():
    for note in (" WITHDRAWN\n", "\nAFTER TABLE\n", " [REVISED 12/1/2025]\n", "\nCORRECTION: CHANGE NAME TO ACME\n"):
        assert _one(_player("CONSENT ITEM 13." + note + TITLE)).outcome == "matched_text", note


def test_stored_text_longer_than_the_pdf_title_is_matched():
    short = "A Resolution accepting the bid of Acme Paving Company for street resurfacing"
    match = _one(_player("ITEM 13.\n" + short + ATTRIBUTION), _parsed("13", short))
    assert match.outcome == "matched_text"


def test_a_pdf_title_shorter_than_forty_characters_is_compared_whole():
    assert _one(_player("ITEM 13.\nA Resolution on paving"), _parsed("13", "A Resolution on paving")).outcome == "matched_text"
    assert _one(_player("ITEM 13.\nA Resolution on paving"), _parsed("13", "A Resolution on parks")).outcome == "text_differs"


def test_a_pdf_item_with_no_title_matches_no_stored_text():
    assert _one(_player("ITEM 13.\nA Resolution on paving"), _parsed("13", "")).outcome == "text_differs"
    assert _one(_player("ITEM 13.\nA Resolution on paving"), _parsed("13", "**")).outcome == "text_differs"


def test_bare_marker_is_matched_by_number_only():
    assert _one(_player("(ph)\t\tITEM 13.")).outcome == "matched_number_only"
    assert _one(_player("CONSENT ITEM 13.\n \t")).outcome == "matched_number_only"


def test_bare_marker_with_words_in_front_is_matched_by_number_only():
    assert _one(_player("AFTER TABLE P  ITEM 13.")).outcome == "matched_number_only"


def test_bare_addendum_marker_is_not_matched():
    for title in ("ADDENDUM ITEM 13.", "ADDENDUM      P\t\tITEM 13.", "Addendum Item #13", "ITEM 13.  ADDENDUM"):
        assert _one(_player(title)).outcome == "addendum_bare", title


def test_addendum_marker_with_text_is_matched_on_text():
    assert _one(_player("ADDENDUM ITEM 13.\n" + TITLE)).outcome == "matched_text"


def test_marker_whose_number_the_pdf_lacks_is_not_in_pdf():
    match = _one(_player("ADDENDUM ITEM 76.\n" + TITLE))
    assert (match.outcome, match.parsed) == ("not_in_pdf", None)
    assert _one(_player("ITEM 76.")).outcome == "not_in_pdf"


def test_text_that_does_not_hold_the_pdf_titles_opening_differs():
    match = _one(_player("CONSENT ITEM 13.\n" + OTHER_TITLE))
    assert (match.outcome, match.parsed.item_number) == ("text_differs", "13")


def test_the_opening_is_forty_letters_and_digits():
    # 39 agree and the 40th does not: the opening is not found.
    letters = [i for i, c in enumerate(TITLE) if c.isalnum()]
    at_40th = letters[39]
    assert _one(_player("ITEM 13.\n" + TITLE[:at_40th] + "#" + TITLE[at_40th + 1:])).outcome == "text_differs"
    # 40 agree and the 41st does not: the opening is found and the rest differs.
    at_41st = letters[40]
    assert _one(_player("ITEM 13.\n" + TITLE[:at_41st] + "q" + TITLE[at_41st + 1:])).outcome == "tail_differs"


def test_text_that_departs_after_the_opening_is_a_tail_that_differs():
    amended = TITLE.replace("$125,000.00", "$150,000.00")
    assert _one(_player("CONSENT ITEM 13.\n" + amended)).outcome == "tail_differs"


def test_row_with_no_marker_and_no_description_is_not_an_item():
    for title in ("ROLL CALL", "ADJOURNMENT", "APPROVAL OF MINUTES FROM PREVIOUS MEETINGS: February 3, 2026"):
        match = _one({"id": 1, "title": title, "description": None, "item_number": "1"})
        assert (match.outcome, match.parsed, match.marker) == ("not_an_item", None, None)
    assert _one({"id": 1, "title": "ROLL CALL", "description": "  ", "item_number": "1"}).outcome == "not_an_item"


def test_pdf_row_is_matched_by_its_item_number():
    match = _one(_pdf_row("13", "A stored title that is not the PDF's"), _parsed("2", OTHER_TITLE), _parsed("13"))
    assert (match.outcome, match.parsed.item_number, match.marker) == ("pdf_row", "13", None)


def test_pdf_row_whose_number_the_pdf_lacks_has_no_item():
    match = _one(_pdf_row("99", TITLE))
    assert (match.outcome, match.parsed) == ("pdf_row", None)


def test_row_with_a_marker_and_a_description_is_matched_by_its_marker():
    """A player row the text was written onto: its item_number is a position."""
    row = {"id": 1, "title": "CONSENT ITEM 13.\n" + TITLE, "description": TITLE + ATTRIBUTION, "item_number": "2"}
    match = _one(row, _parsed("2", OTHER_TITLE), _parsed("13"))
    assert (match.outcome, match.parsed.item_number) == ("matched_text", "13")


def test_one_outcome_per_row_in_the_order_given():
    from docket.analysis.agenda_match import match_rows

    rows = [
        {"id": 1, "title": "ROLL CALL", "description": None, "item_number": "1"},
        _player("CONSENT ITEM 13.\n" + TITLE, id=2),
        _player("CONSENT ITEM 13.\n" + TITLE, id=3),
        _player("ITEM 2.", id=4),
        _player("ADDENDUM ITEM 76.", id=5),
    ]
    result = match_rows(rows, [_parsed("2", OTHER_TITLE), _parsed("13")])
    assert [(m.row["id"], m.outcome) for m in result.rows] == [
        (1, "not_an_item"), (2, "matched_text"), (3, "matched_text"),
        (4, "matched_number_only"), (5, "not_in_pdf"),
    ]
    assert result.missing_items == []


def test_a_number_twice_in_the_pdf_skips_the_meeting():
    from docket.analysis.agenda_match import match_rows

    result = match_rows([_player("CONSENT ITEM 13.\n" + TITLE)], [_parsed("13"), _parsed("2", OTHER_TITLE), _parsed("13")])
    assert result.skip_reason == "number twice in PDF"
    assert result.rows == [] and result.missing_items == []


def test_pdf_item_no_pdf_row_holds_is_missing():
    from docket.analysis.agenda_match import match_rows

    rows = [_pdf_row("51", TITLE, id=1), _pdf_row("53", OTHER_TITLE, id=2),
            {"id": 3, "title": "APPROVAL OF MINUTES", "description": None, "item_number": None}]
    swallowed = _parsed("52", "A Resolution the item before had swallowed")
    result = match_rows(rows, [_parsed("51"), swallowed, _parsed("53", OTHER_TITLE)])
    assert result.missing_items == [swallowed]


def test_nothing_is_missing_in_a_meeting_of_player_rows():
    from docket.analysis.agenda_match import match_rows

    result = match_rows([_player("CONSENT ITEM 13.\n" + TITLE)], [_parsed("13"), _parsed("14", OTHER_TITLE)])
    assert result.missing_items == []
    # Nor where player rows and PDF rows stand together.
    mixed = match_rows([_player("CONSENT ITEM 13.\n" + TITLE), _pdf_row("13", TITLE, id=2)],
                       [_parsed("13"), _parsed("14", OTHER_TITLE)])
    assert mixed.missing_items == []
    # Nor in a meeting with no PDF row at all.
    assert match_rows([{"id": 1, "title": "ROLL CALL", "description": None, "item_number": "1"}],
                      [_parsed("13")]).missing_items == []


# --- new_values ----------------------------------------------------------------


def _values(row: dict, parsed=None, enrich=_enrich):
    from docket.analysis.agenda_match import new_values

    parsed = parsed or _parsed("13", consent=True)
    return new_values(row, parsed, _one(row, parsed).outcome, enrich)


def test_matched_row_gets_the_pdf_items_text_and_the_values_ingest_stores():
    values = _values(_player("CONSENT ITEM 13.\n" + TITLE))
    assert values == {
        "title": "CONSENT ITEM 13.\n" + TITLE,
        "description": TITLE + ATTRIBUTION,
        "is_consent": True,
        "sponsor": "the Mayor",
        "dollars_amount": 125000,
        "topic": "roads",
    }


def test_matched_title_begins_with_exactly_the_stored_bytes_up_to_the_agreement():
    for head in (
        "CONSENT ITEM 13.\n",
        "CONSENT ITEM 13. WITHDRAWN\n",
        "P(ph)\t\tITEM 13.  \n\n[REVISED 12/1/2025]\n",
        "AFTER TABLE P  ITEM 13.\r\n",
        "ITEM 13. ",
        "CONSENT ITEM 13.\nCORRECTION: CHANGE NAME TO ACME - ",
    ):
        values = _values(_player(head + TITLE.upper()))
        assert values["title"] == head + TITLE, head


def test_an_opening_quotation_mark_is_not_written_twice():
    quoted = "“TO FURTHER AMEND THE NEIGHBORHOOD REVITALIZATION FUND BUDGET” for the fiscal year ending June 30, 2026"
    values = _values(_player("CONSENT ITEM 13.\n" + quoted), _parsed("13", quoted))
    assert values["title"] == "CONSENT ITEM 13.\n" + quoted
    # A mark that belongs to the clerk's note stays the note's.
    noted = _values(_player("CONSENT ITEM 13. (WITHDRAWN) " + TITLE))
    assert noted["title"] == "CONSENT ITEM 13. (WITHDRAWN) " + TITLE


def test_bare_marker_keeps_its_whole_stored_title_then_the_pdf_title():
    assert _values(_player("(ph)\t\tITEM 13."))["title"] == "(ph)\t\tITEM 13.\n" + TITLE
    assert _values(_player("AFTER TABLE P  ITEM 13.\t \n"))["title"] == "AFTER TABLE P  ITEM 13.\n" + TITLE


def test_pdf_row_gets_the_pdf_items_title_and_body():
    values = _values(_pdf_row("13", "A stored title cut short"))
    assert values["title"] == TITLE
    assert values["description"] == TITLE + ATTRIBUTION
    assert set(values) == {"title", "description", "is_consent", "sponsor", "dollars_amount", "topic"}


def test_title_is_the_cleaned_one_and_falls_back_to_the_parsed():
    def cleaned(title, description, is_consent):
        return {"clean_title": "CLEANED", "sponsor": None, "dollars_amount": None, "topic": None}

    def empty(title, description, is_consent):
        return {"clean_title": "", "sponsor": None, "dollars_amount": None, "topic": None}

    assert _values(_pdf_row("13", "x"), enrich=cleaned)["title"] == "CLEANED"
    assert _values(_pdf_row("13", "x"), enrich=empty)["title"] == TITLE
    assert _values(_player("(ph)\t\tITEM 13."), enrich=cleaned)["title"] == "(ph)\t\tITEM 13.\nCLEANED"
    assert _values(_player("ITEM 13.\n" + TITLE), enrich=cleaned)["title"] == "ITEM 13.\nCLEANED"


def test_sponsor_is_the_enriched_one_and_falls_back_to_the_parsed():
    def sponsored(title, description, is_consent):
        return {"clean_title": title, "sponsor": "Councilor Smith", "dollars_amount": None, "topic": None}

    assert _values(_pdf_row("13", "x"), enrich=sponsored)["sponsor"] == "Councilor Smith"
    assert _values(_pdf_row("13", "x"))["sponsor"] == "the Mayor"
    assert _values(_pdf_row("13", "x"), _parsed("13", sponsor=None))["sponsor"] is None


def test_enrich_is_given_the_parsed_title_body_and_consent_flag():
    seen = []

    def recording(title, description, is_consent):
        seen.append((title, description, is_consent))
        return _enrich(title, description, is_consent)

    _values(_player("CONSENT ITEM 13.\n" + TITLE), enrich=recording)
    assert seen == [(TITLE, TITLE + ATTRIBUTION, True)]


def test_consent_flag_is_the_pdf_items():
    assert _values(_player("ITEM 13.\n" + TITLE), _parsed("13", consent=True))["is_consent"] is True
    assert _values(_player("CONSENT ITEM 13.\n" + TITLE), _parsed("13", consent=False))["is_consent"] is False


def test_unmatched_rows_get_no_values():
    from docket.analysis.agenda_match import new_values

    for row in (
        _player("ADDENDUM ITEM 13."),
        _player("ITEM 76.\n" + TITLE),
        _player("ITEM 13.\n" + OTHER_TITLE),
        _player("ITEM 13.\n" + TITLE.replace("$125,000.00", "$150,000.00")),
        {"id": 1, "title": "ROLL CALL", "description": None, "item_number": "1"},
        _pdf_row("99", TITLE),
    ):
        match = _one(row)
        assert match.outcome not in ("matched_text", "matched_number_only")
        assert new_values(row, match.parsed, match.outcome, _enrich) is None, row["title"]


def test_a_pdf_item_with_no_text_gives_no_values():
    """Two markers with nothing between them parse to an item with no title: nothing is written from it."""
    from docket.analysis.agenda_match import new_values

    blank = ParsedAgendaItem(item_number="13", title="", body="", sponsor=None, is_consent=False)
    for row in (_player("(ph)\t\tITEM 13."), _pdf_row("13", "A stored title")):
        match = _one(row, blank)
        assert match.outcome in ("matched_number_only", "pdf_row")
        assert new_values(row, blank, match.outcome, _enrich) is None


def test_the_real_enrichment_gives_what_ingest_stores():
    from docket.services.enrichment import enrich_agenda_item

    values = _values(_player("CONSENT ITEM 13.\n" + TITLE), enrich=enrich_agenda_item)
    expected = enrich_agenda_item(TITLE, TITLE + ATTRIBUTION, True)
    assert values["title"] == "CONSENT ITEM 13.\n" + TITLE
    assert float(values["dollars_amount"]) == 125000.0
    assert values["topic"] == expected["topic"]
    assert values["sponsor"] == "the Mayor"


def test_a_withdrawn_note_reads_the_same_on_the_new_title_as_on_the_old():
    from docket.ai.wave0 import is_withdrawn_or_deferred

    withdrawn = _player("CONSENT ITEM 13. WITHDRAWN\n" + TITLE)
    plain = _player("CONSENT ITEM 13.\n" + TITLE)
    assert is_withdrawn_or_deferred(withdrawn["title"]) is True
    assert is_withdrawn_or_deferred(_values(withdrawn)["title"]) is True
    assert is_withdrawn_or_deferred(plain["title"]) is False
    assert is_withdrawn_or_deferred(_values(plain)["title"]) is False


# --- first_difference -----------------------------------------------------------


def test_first_difference_of_a_tail_names_the_place_in_both_texts():
    from docket.analysis.agenda_match import first_difference

    stored = "CONSENT ITEM 13.\n" + TITLE.replace("$125,000.00", "$150,000.00")
    found = first_difference(stored, TITLE)
    assert stored[found["offset"]] == "5" and stored[found["offset"] - 1] == "1"
    assert found["stored_near"] == stored[found["offset"] - 20: found["offset"] + 20]
    at = TITLE.index("25,000.00")
    assert found["pdf_near"] == TITLE[at - 20: at + 20]


def test_first_difference_of_a_tail_passes_over_the_clerks_note():
    from docket.analysis.agenda_match import first_difference

    stored = "CONSENT ITEM 13. WITHDRAWN\n" + TITLE.replace("$125,000.00", "$150,000.00")
    found = first_difference(stored, TITLE)
    assert stored[found["offset"] - 2: found["offset"] + 1] == "$15"


def test_first_difference_of_other_text_starts_at_the_start_of_both():
    from docket.analysis.agenda_match import first_difference

    found = first_difference("CONSENT ITEM 13.\nA Resolution about parks", "A Resolution about paving")
    assert found["offset"] == len("CONSENT ITEM 13.\nA Resolution about pa")
    assert found["stored_near"] == " Resolution about parks"
    assert found["pdf_near"] == " Resolution about paving"


def test_no_first_difference_when_one_text_runs_out():
    from docket.analysis.agenda_match import first_difference

    assert first_difference("CONSENT ITEM 13.\nA Resolution", "A Resolution about paving") is None
    assert first_difference("ADDENDUM ITEM 76.", None) is None


# --- The heading rule has one owner (plan birmingham-vote-links-stop-the-damage, M2) ---


def test_is_heading_is_no_marker_and_no_description():
    """A heading is a stored row with no leading marker and no description (absent, empty or
    only white space). The rule catches rows that are real business too (a `UC REQUEST`, an
    `ADDENDUM 54.` with no word ITEM, the minutes-approval line); the plan says what is done
    about those. A marker, or a description, makes a row an item."""
    from docket.analysis.agenda_match import is_heading

    table = (
        ("ROLL CALL", None, True),
        ("OLD AND NEW BUSINESS", "", True),
        ("PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT", "   ", True),
        ("UC REQUEST COUNCILLOR AUSTIN RESOLUTION", None, True),
        ("ADDENDUM 54.\nA Resolution", None, True),
        ("Approval of Minutes from November 4, 2025", None, True),
        ("CONSENT ITEM 34.", None, False),
        ("AFTER TABLE P  ITEM 29.", None, False),
        ("Addendum Item #41", None, False),
        ("A Resolution authorizing the Mayor to execute", "A Resolution authorizing the Mayor to execute", False),
    )
    for title, description, heading in table:
        assert is_heading({"title": title, "description": description}) is heading, (title, description)
    # A row that carries no description key at all, and one with no title.
    assert is_heading({"title": "ROLL CALL"}) is True
    assert is_heading({"title": None, "description": None}) is True
    assert is_heading({"title": None, "description": "The body of an item"}) is False


def test_match_rows_calls_a_heading_not_an_item(monkeypatch):
    """`match_rows` gives a heading `not_an_item`, and it asks `is_heading` for the answer: with
    that one function made to say no, the same row is read as a PDF row."""
    from docket.analysis import agenda_match

    row = {"id": 1, "title": "ROLL CALL", "description": None, "item_number": "1"}
    assert agenda_match.match_rows([row], [_parsed("13")]).rows[0].outcome == "not_an_item"

    monkeypatch.setattr(agenda_match, "is_heading", lambda row: False)
    assert agenda_match.match_rows([row], [_parsed("13")]).rows[0].outcome == "pdf_row"
