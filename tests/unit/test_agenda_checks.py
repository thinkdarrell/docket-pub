"""docket.analysis.agenda_checks: is a cached agenda file an agenda, and why did a row not match.

Two rules a program applies, with no database and no network (plan
`birmingham-item-text-2008-2023`, M2). `agenda_file_flags` reads one cached
agenda text and says which of four flags fit it. `row_code` gives each
unmatched row of `docket.analysis.agenda_match` one of four codes, two of
them explained (`addendum`, `clerk_note`) and two not (`gap`, `differs`).
The texts and rows here are built by the tests. The module's names are
imported inside each test, so the file collects before the module exists.
"""

from __future__ import annotations

from datetime import date

import pytest

from docket.analysis.agenda_match import (
    ADDENDUM_BARE,
    MATCHED_NUMBER_ONLY,
    MATCHED_TEXT,
    NOT_AN_ITEM,
    NOT_IN_PDF,
    PDF_ROW,
    TAIL_DIFFERS,
    TEXT_DIFFERS,
    RowMatch,
    leading_marker,
)
from docket.analysis.agenda_parser import ParsedAgendaItem, parse_agenda

DAY = date(2012, 3, 6)
TITLE = (
    "A Resolution authorizing the Mayor to execute an agreement with Acme Paving Company, "
    "Birmingham, Alabama, in an amount not to exceed $125,000.00, for the resurfacing of streets "
    "in the Ensley neighborhood, said funds to come from the Capital Fund"
)
ATTRIBUTION = " (Submitted by the Mayor) (Recommended by the Director of Finance)**"


def _agenda(day_line: str | None = "March 6, 2012 – 9:30 A.M.", items: int = 3, before_items: tuple = ()) -> str:
    """An agenda's text as the PDF reader gives it: the header, the order of business, the items."""
    lines = ["REGULAR MEETING OF THE COUNCIL", "CITY OF BIRMINGHAM, ALABAMA"]
    if day_line is not None:
        lines.append(day_line)
    lines += ["ROLL CALL", "MINUTES NOT READY", *before_items,
              "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE"]
    for n in range(1, items + 1):
        lines += [f"ITEM {n}.", f"{TITLE}, matter {n}{ATTRIBUTION}"]
    lines += ["OLD AND NEW BUSINESS", "ADJOURNMENT"]
    return "\n".join(lines) + "\n"


MINUTES = "\n".join([
    "REGULAR MEETING OF THE COUNCIL", "March 6, 2012", "The Council of the City of Birmingham met",
    "RESOLUTION NO. 412-12",
    "BE IT RESOLVED by the Council of the City of Birmingham that the agreement be approved.",
    "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its adoption, which",
    "motion was seconded by Councilmember Abbott, and upon the roll",
    "being called the vote was as follows:",
    "Ayes: Abbott, Hoyt, Parker",
    "Nays: None",
    "The vote was then announced, whereupon the Presiding Officer declared said resolution adopted.",
]) + "\n"


def _flags(text: str, minutes: str | None = None, day: date = DAY) -> list[str]:
    from docket.analysis.agenda_checks import agenda_file_flags

    return agenda_file_flags(text, minutes, day)


# --- the agenda-file check -----------------------------------------------------


def test_the_flags_and_the_codes_are_named_once():
    from docket.analysis import agenda_checks

    assert agenda_checks.AGENDA_FLAGS == ("same_as_minutes", "reads_as_minutes", "little_text", "date_differs")
    assert agenda_checks.REPORT_ONLY_FLAGS == ("reads_as_minutes", "little_text", "date_differs")
    assert agenda_checks.CODES == ("addendum", "clerk_note", "gap", "differs")
    assert agenda_checks.EXPLAINED == frozenset({"addendum", "clerk_note"})
    assert agenda_checks.UNEXPLAINED == frozenset({"gap", "differs"})


def test_an_ordinary_agenda_gets_no_flag():
    assert _flags(_agenda()) == []
    # Nor beside minutes that are another text.
    assert _flags(_agenda(), MINUTES) == []


def test_an_agenda_that_is_its_minutes_byte_for_byte_is_same_as_minutes():
    assert "same_as_minutes" in _flags(MINUTES, MINUTES)
    # One byte more and it is not the same file.
    assert "same_as_minutes" not in _flags(MINUTES, MINUTES + " ")
    # A meeting whose minutes are not cached is not asked that question.
    assert "same_as_minutes" not in _flags(MINUTES, None)


@pytest.mark.parametrize("lines", [
    ["Ayes: Abbott, Hoyt, Parker", "Nays: None"],
    ["motion was seconded by Councilmember Abbott, and upon the roll", "being called the vote was as follows:"],
    ["RESOLUTION NO. 412-12", "BE IT RESOLVED that the agreement be approved.",
     "whereupon the Presiding Officer declared said resolution adopted."],
])
def test_a_text_that_holds_a_roll_call_or_an_adopted_resolution_reads_as_minutes(lines):
    text = _agenda() + "\n".join(lines) + "\n"
    assert _flags(text) == ["reads_as_minutes"]


@pytest.mark.parametrize("lines", [
    ["Ayes: Abbott, Hoyt, Parker"],                       # a tally needs both lines
    ["Nays: None"],
    ["RESOLUTION NO. 412-12", "BE IT RESOLVED that the agreement be approved."],   # a heading and no adoption
    ["whereupon the Presiding Officer declared said resolution adopted.", "RESOLUTION NO. 412-12"],  # before it
    ["amending Resolution No. 412-12, adopted March 1, 2011"],     # an item's own words are not a heading
])
def test_half_a_sign_of_minutes_does_not_read_as_minutes(lines):
    text = _agenda() + "\n".join(lines) + "\n"
    assert _flags(text) == []


def test_fewer_than_200_characters_that_are_not_white_space_is_little_text():
    header = "REGULAR MEETING OF THE COUNCIL\nMarch 6, 2012\n"
    kept = len("".join(header.split()))
    exactly = header + "y" * (200 - kept) + "\n   \t\n"
    assert len("".join(exactly.split())) == 200
    assert _flags(exactly) == []
    assert _flags(header + "y" * (199 - kept) + "\n   \t\n") == ["little_text"]
    assert "little_text" in _flags("")


@pytest.mark.parametrize("line, flagged", [
    ("March 6, 2012 – 9:30 A.M.", False),
    ("March 7, 2012 – 9:30 A.M.", False),          # one day off: a meeting recessed over midnight, a clerk's slip
    ("March 5, 2012", False),
    ("March 8, 2012 – 9:30 A.M.", True),
    ("March 4, 2012", True),
    ("Tuesday, March 13, 2012", True),
    ("MARCH 6 2012", False),
    ("March 6, 2013", True),
])
def test_a_printed_date_more_than_one_day_from_the_meetings_is_date_differs(line, flagged):
    assert _flags(_agenda(line)) == (["date_differs"] if flagged else [])


def test_a_text_with_no_date_in_its_first_25_lines_is_not_date_differs():
    assert _flags(_agenda(None)) == []
    # A date on line 26 is not read.
    late = "\n".join(["REGULAR MEETING OF THE COUNCIL"] + ["ORDER OF BUSINESS"] * 24 + ["April 9, 2019"]) + "\n" + _agenda(None)
    assert late.split("\n")[25] == "April 9, 2019"
    assert _flags(late) == []
    # On line 25 it is.
    assert _flags(late.replace("ORDER OF BUSINESS\n", "", 1)) == ["date_differs"]


def test_the_first_date_printed_is_the_one_read():
    # The header's date is the meeting's; the minutes not ready are of other days.
    assert _flags(_agenda(before_items=("MINUTES NOT READY: June 21, 2011 – February 28, 2012",))) == []
    assert _flags(_agenda("March 20, 2012", before_items=("Agenda – March 6, 2012 2",))) == ["date_differs"]


def test_a_date_inside_an_item_is_not_the_date_the_agenda_prints():
    # No date in the header; the first item sets a hearing for another day.
    text = "REGULAR MEETING OF THE COUNCIL\nITEM 1.\n" + TITLE + ", and setting a hearing for January 6, 2026\n" + \
        "ITEM 2.\n" + TITLE + "\nADJOURNMENT\n"
    assert _flags(text) == []


def test_the_flags_come_in_the_order_they_are_named():
    text = "RESOLUTION NO. 1-12\nadopted\nMarch 20, 2012\n"
    assert _flags(text, text) == ["same_as_minutes", "reads_as_minutes", "little_text", "date_differs"]


# --- the codes -----------------------------------------------------------------

ITEMS = [
    ParsedAgendaItem(item_number=str(n), title=f"{TITLE}, matter {n}", body=f"{TITLE}, matter {n}{ATTRIBUTION}",
                     sponsor="the Mayor", is_consent=False)
    for n in range(1, 13)
]


def _match(title: str, outcome: str) -> RowMatch:
    marker = leading_marker(title)
    parsed = next((p for p in ITEMS if marker is not None and p.item_number == marker.number), None)
    return RowMatch({"id": 1, "title": title, "description": None}, outcome, parsed=parsed, marker=marker)


def _code(title: str, outcome: str):
    from docket.analysis.agenda_checks import row_code

    return row_code(_match(title, outcome), ITEMS)


def test_a_bare_addendum_marker_is_an_addendum():
    assert _code("ADDENDUM ITEM 5.", ADDENDUM_BARE) == "addendum"
    # Whatever its number: nothing but the word says where it stands.
    assert _code("ADDENDUM ITEM 40.", ADDENDUM_BARE) == "addendum"


@pytest.mark.parametrize("number, code", [(13, "addendum"), (76, "addendum"), (12, "gap"), (11, "gap"), (1, "gap")])
def test_a_row_the_pdf_does_not_print_is_an_addendum_above_its_highest_number_and_a_gap_at_or_below(number, code):
    # The PDF prints 1 to 12. A number the PDF's own run should hold and does not is a gap.
    assert _code(f"ITEM {number}.\nA Resolution the council added on the floor", NOT_IN_PDF) == code


def test_the_highest_number_is_read_as_a_number():
    from docket.analysis.agenda_checks import row_code

    # "9" sorts above "12" as text.
    items = [p for p in ITEMS if p.item_number in ("9", "12")]
    assert row_code(_match("ITEM 10.\nA Resolution", NOT_IN_PDF), items) == "gap"
    assert row_code(_match("ITEM 13.\nA Resolution", NOT_IN_PDF), items) == "addendum"


@pytest.mark.parametrize("outcome", [TEXT_DIFFERS, TAIL_DIFFERS])
def test_eight_words_or_fewer_none_of_them_in_the_item_is_a_clerks_note(outcome):
    assert _code("ITEM 3.\nWithdrawn", outcome) == "clerk_note"
    eight = "ITEM 3.\nDeferred until the second Tuesday following next recess"
    assert len(eight.split("\n")[1].split()) == 8
    assert _code(eight, outcome) == "clerk_note"


@pytest.mark.parametrize("outcome", [TEXT_DIFFERS, TAIL_DIFFERS])
def test_nine_words_is_differs(outcome):
    nine = "ITEM 3.\nDeferred until the second Tuesday following next recess week"
    assert len(nine.split("\n")[1].split()) == 9
    assert _code(nine, outcome) == "differs"


@pytest.mark.parametrize("outcome", [TEXT_DIFFERS, TAIL_DIFFERS])
def test_eight_words_one_of_five_letters_that_the_item_holds_is_differs(outcome):
    # "Mayor" has five letters and the item says "the Mayor".
    eight = "ITEM 3.\nDeferred until the second Tuesday following MAYOR recess"
    assert len(eight.split("\n")[1].split()) == 8
    assert _code(eight, outcome) == "differs"
    # So does a word only the attribution holds: the item is its title and its body.
    assert _code("ITEM 3.\nDeferred by the Director", outcome) == "differs"


def test_a_word_of_four_letters_that_the_item_holds_does_not_unmake_a_clerks_note():
    # "said", "fund", "with", "the" are in the item and are under five letters.
    assert _code("ITEM 3.\nHeld with said Fund, the Clerk", TEXT_DIFFERS) == "clerk_note"


def test_words_are_runs_of_letters_and_digits_compared_in_lower_case():
    # "Ensley" inside punctuation is still the item's word.
    assert _code("ITEM 3.\n[ENSLEY]", TEXT_DIFFERS) == "differs"
    # "$125,000.00" is three words; "125" and "000" are under five characters.
    assert _code("ITEM 3.\n$125,000.00", TEXT_DIFFERS) == "clerk_note"
    # The words are counted after the marker, not with it.
    assert _code("CONSENT ITEM 3.   WITHDRAWN", TEXT_DIFFERS) == "clerk_note"


def test_stored_text_that_was_decoded_wrongly_is_read_before_its_words_are_taken():
    # `â€œEnsleyâ€` is “Ensley” read as Windows-1252; its word is the item's.
    assert _code("ITEM 3.\n\u00e2\u20ac\u0153Ensley\u00e2\u20ac\u009d", TEXT_DIFFERS) == "differs"


def test_a_worded_row_compared_with_no_item_text_is_differs_only_by_its_length():
    from docket.analysis.agenda_checks import row_code

    blank = [ParsedAgendaItem(item_number="3", title="", body="", sponsor=None, is_consent=False)]
    match = RowMatch({"title": "ITEM 3.\nWithdrawn"}, TEXT_DIFFERS, parsed=blank[0],
                     marker=leading_marker("ITEM 3.\nWithdrawn"))
    assert row_code(match, blank) == "clerk_note"


@pytest.mark.parametrize("title, outcome", [
    ("ITEM 3.\n" + TITLE, MATCHED_TEXT), ("ITEM 3.", MATCHED_NUMBER_ONLY), ("ROLL CALL", NOT_AN_ITEM),
    ("A Resolution", PDF_ROW)])
def test_a_row_that_is_not_unmatched_has_no_code(title, outcome):
    assert _code(title, outcome) is None


def test_every_unmatched_row_of_a_meeting_gets_one_of_the_four_codes():
    from docket.analysis import agenda_checks
    from docket.analysis.agenda_match import UNMATCHED, match_rows

    parsed = parse_agenda(_agenda(items=4))
    rows = [
        {"title": "ITEM 1.\n" + TITLE + ", matter 1", "description": None, "item_number": "1"},
        {"title": "ITEM 2.\nWITHDRAWN", "description": None, "item_number": "2"},
        {"title": "ITEM 3.\nAn Ordinance of another matter altogether", "description": None, "item_number": "3"},
        {"title": "ADDENDUM ITEM 4.", "description": None, "item_number": "4"},
        {"title": "ITEM 9.\nA Resolution the council added on the floor", "description": None, "item_number": "5"},
        {"title": "ROLL CALL", "description": None, "item_number": None},
    ]
    matched = match_rows(rows, parsed)
    codes = [agenda_checks.row_code(m, parsed) for m in matched.rows]
    assert codes == [None, "clerk_note", "differs", "addendum", "addendum", None]
    assert all((code is not None) == (m.outcome in UNMATCHED) for code, m in zip(codes, matched.rows))
