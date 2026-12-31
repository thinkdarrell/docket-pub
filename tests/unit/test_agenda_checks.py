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


# --- the number-only guard: shifted rows (plan `birmingham-item-text-2008-2023`, M3) ------------
#
# A bare marker has no word, so nothing on the row confirms its number; the guard reads the
# meeting's worded rows. A worded row is shifted when it differs from the PDF item of its own
# number and its words agree with a different item of the same PDF, by the match's own text
# comparison. Two shifted rows make the meeting `version_mismatch`.


def _shifted(*rows: tuple[str, str], items=None) -> list[dict]:
    from docket.analysis.agenda_checks import shifted_rows

    items = ITEMS if items is None else items
    matches = []
    for row_id, (title, outcome) in enumerate(rows, start=1):
        marker = leading_marker(title)
        parsed = next((p for p in items if marker is not None and p.item_number == marker.number), None)
        matches.append(RowMatch({"id": row_id, "title": title, "description": None}, outcome, parsed=parsed,
                                marker=marker))
    return shifted_rows(matches, items)


def _worded(number: int, matter: int) -> str:
    """A player row numbered `number` that holds the words of the PDF's item `matter`."""
    return f"ITEM {number}.\n{TITLE}, matter {matter}"


def test_the_text_comparison_has_a_public_form_that_gives_the_matchs_own_outcome():
    from docket.analysis import agenda_match

    for title, parsed_title in [(_worded(3, 3), f"{TITLE}, matter 3"), (_worded(3, 4), f"{TITLE}, matter 3"),
                                ("ITEM 3.\nWithdrawn", f"{TITLE}, matter 3"), ("ITEM 3.\nWithdrawn", "")]:
        marker = leading_marker(title)
        assert agenda_match.compare_text(title, marker, parsed_title) == \
            agenda_match._compare(title, marker, parsed_title)[0]
    assert agenda_match.compare_text(_worded(3, 3), leading_marker(_worded(3, 3)), f"{TITLE}, matter 3") == MATCHED_TEXT
    assert agenda_match.compare_text(_worded(3, 4), leading_marker(_worded(3, 4)), f"{TITLE}, matter 3") == TAIL_DIFFERS


@pytest.mark.parametrize("outcome", [TEXT_DIFFERS, TAIL_DIFFERS])
def test_a_row_whose_words_fit_another_item_of_the_pdf_is_shifted_and_the_offset_is_the_difference(outcome):
    # Stored as item 5, the words are the PDF's item 6: the PDF numbers it one higher.
    assert _shifted((_worded(5, 6), outcome)) == [
        {"id": 1, "stored_number": 5, "pdf_number": 6, "offset": 1, "fits": [6]}]
    # And the other way: stored as 9, the PDF prints it as 7.
    assert _shifted((_worded(9, 7), outcome)) == [
        {"id": 1, "stored_number": 9, "pdf_number": 7, "offset": -2, "fits": [7]}]


def test_a_clerks_note_is_not_shifted_it_agrees_with_nothing():
    assert _shifted(("ITEM 3.\nWITHDRAWN", TEXT_DIFFERS), ("CONSENT ITEM 4.   1 WEEK DELAY", TEXT_DIFFERS)) == []


def test_a_row_that_differs_and_fits_no_other_item_is_not_shifted():
    assert _shifted(("ITEM 3.\nAn Ordinance of another matter altogether", TEXT_DIFFERS),
                    (f"ITEM 3.\n{TITLE}, matter 0", TAIL_DIFFERS)) == []
    # (A row that ends `matter 99` would fit item 9: the comparison runs to the end of the shorter text.)


def test_a_row_that_fits_its_own_item_is_not_shifted():
    assert _shifted((_worded(3, 3), MATCHED_TEXT)) == []
    # Whatever else its words would fit: a cut title fits every item here, and the row matched its own.
    assert _shifted((f"ITEM 3.\n{TITLE}", MATCHED_TEXT)) == []


@pytest.mark.parametrize("title, outcome", [
    ("ITEM 3.", MATCHED_NUMBER_ONLY), ("ADDENDUM ITEM 3.", ADDENDUM_BARE), ("ROLL CALL", NOT_AN_ITEM),
    ("A Resolution", PDF_ROW)])
def test_only_a_worded_row_that_differs_is_asked(title, outcome):
    assert _shifted((title, outcome)) == []


def test_a_row_whose_number_the_pdf_does_not_print_is_not_shifted():
    # The rule is of a row that differs from the PDF item of its own number; this one has none.
    assert _shifted((_worded(40, 6), NOT_IN_PDF)) == []


def test_the_item_of_the_rows_own_number_is_not_another_item():
    # Called text_differs by the caller though its words are its own item's: its own number is never the shift.
    assert _shifted((_worded(3, 3), TEXT_DIFFERS)) == []


def test_a_row_that_fits_more_than_one_other_item_is_shifted_to_the_nearest_number():
    # "matter 1" cut there is the opening of items 1, 10, 11 and 12; the row is numbered 2.
    assert _shifted((_worded(2, 1), TAIL_DIFFERS)) == [
        {"id": 1, "stored_number": 2, "pdf_number": 1, "offset": -1, "fits": [1, 10, 11, 12]}]
    # Nearest in number, not lowest: numbered 11, the same words fit 1, 10 and 12, and 10 is named.
    assert _shifted((f"ITEM 11.\n{TITLE}, matter 1", TAIL_DIFFERS))[0]["fits"] == [1, 10, 12]
    assert _shifted((f"ITEM 11.\n{TITLE}, matter 1", TAIL_DIFFERS))[0]["pdf_number"] == 10
    # Numbered 11 it is as near to 10 as to 12: the lower number is named.
    cut = f"ITEM 11.\n{TITLE}, matter 1"
    items = [p for p in ITEMS if p.item_number in ("10", "11", "12")]
    assert _shifted((cut, TAIL_DIFFERS), items=items)[0]["fits"] == [10, 12]
    assert _shifted((cut, TAIL_DIFFERS), items=items)[0]["pdf_number"] == 10


def test_every_shifted_row_of_a_meeting_is_listed_in_the_order_of_its_rows():
    found = _shifted((_worded(1, 1), MATCHED_TEXT), (_worded(5, 6), TAIL_DIFFERS), ("ITEM 7.", MATCHED_NUMBER_ONLY),
                     ("ITEM 8.\nWITHDRAWN", TEXT_DIFFERS), (_worded(6, 7), TAIL_DIFFERS))
    assert [(row["id"], row["stored_number"], row["pdf_number"], row["offset"]) for row in found] == [
        (2, 5, 6, 1), (5, 6, 7, 1)]


def test_two_shifted_rows_make_a_version_mismatch_and_one_does_not():
    from docket.analysis import agenda_checks

    assert agenda_checks.SHIFTED_NUMBERS_FOR_MISMATCH == 2
    one = _shifted((_worded(5, 6), TAIL_DIFFERS))
    two = _shifted((_worded(5, 6), TAIL_DIFFERS), (_worded(6, 7), TAIL_DIFFERS))
    assert agenda_checks.is_version_mismatch([]) is False
    assert agenda_checks.is_version_mismatch(one) is False
    assert agenda_checks.is_version_mismatch(two) is True
    assert agenda_checks.is_version_mismatch(two + one) is True


# Plan `birmingham-item-text-2008-2023`, M3b: the guard counts the different stored numbers the
# shifted rows carry, not the rows. One video chapter stored twice (clip 488 of 2010: two rows
# titled as item 36 that both hold item 37's words) is one shifted number.


def test_the_shifted_numbers_of_a_meeting_are_its_different_stored_numbers_in_order():
    from docket.analysis import agenda_checks

    found = _shifted((_worded(6, 7), TAIL_DIFFERS), (_worded(5, 6), TAIL_DIFFERS), (_worded(6, 7), TEXT_DIFFERS))
    assert [row["stored_number"] for row in found] == [6, 5, 6]
    assert agenda_checks.shifted_numbers(found) == [5, 6]
    assert agenda_checks.shifted_numbers([]) == []


@pytest.mark.parametrize("rows", [2, 3])
def test_one_number_shifted_the_same_way_on_two_rows_or_three_is_one_shifted_number_and_no_version_mismatch(rows):
    from docket.analysis import agenda_checks

    found = _shifted(*[(_worded(5, 6), TAIL_DIFFERS)] * rows)
    assert [(row["id"], row["stored_number"], row["pdf_number"], row["offset"]) for row in found] == [
        (row_id, 5, 6, 1) for row_id in range(1, rows + 1)]
    assert agenda_checks.shifted_numbers(found) == [5]
    assert agenda_checks.is_version_mismatch(found) is False


def test_two_different_numbers_shifted_are_a_version_mismatch_however_many_rows_carry_each():
    from docket.analysis import agenda_checks

    two = _shifted((_worded(5, 6), TAIL_DIFFERS), (_worded(6, 7), TAIL_DIFFERS))
    three = _shifted((_worded(5, 6), TAIL_DIFFERS), (_worded(5, 6), TAIL_DIFFERS), (_worded(6, 7), TAIL_DIFFERS))
    assert (agenda_checks.shifted_numbers(two), agenda_checks.is_version_mismatch(two)) == ([5, 6], True)
    assert (agenda_checks.shifted_numbers(three), agenda_checks.is_version_mismatch(three)) == ([5, 6], True)


def test_the_number_counted_is_the_stored_one_not_the_pdfs():
    from docket.analysis import agenda_checks

    # Two stored numbers that hold the words of one PDF item are two shifted numbers,
    same_item = _shifted((_worded(5, 7), TAIL_DIFFERS), (_worded(6, 7), TAIL_DIFFERS))
    assert [(row["stored_number"], row["pdf_number"]) for row in same_item] == [(5, 7), (6, 7)]
    assert agenda_checks.is_version_mismatch(same_item) is True
    # and one stored number on two rows that hold the words of two PDF items is one.
    one_number = _shifted((_worded(5, 6), TAIL_DIFFERS), (_worded(5, 7), TAIL_DIFFERS))
    assert [(row["stored_number"], row["pdf_number"]) for row in one_number] == [(5, 6), (5, 7)]
    assert agenda_checks.is_version_mismatch(one_number) is False


@pytest.mark.parametrize("until, applies", [
    (date(2023, 12, 31), True), (date(2012, 12, 31), True), (date(2024, 1, 1), False), (date(2026, 12, 31), False)])
def test_the_guard_is_of_a_window_that_ends_before_2024(until, applies):
    from docket.analysis import agenda_checks

    assert agenda_checks.NUMBER_ONLY_GUARD_BEFORE == date(2024, 1, 1)
    assert agenda_checks.guard_applies(until) is applies


def test_the_parity_of_the_two_numberings_is_counted_for_the_operators_reading():
    from docket.analysis.agenda_checks import number_parity
    from docket.analysis.agenda_match import match_rows

    parsed = [p for p in ITEMS if p.item_number in ("1", "2", "4", "5", "9")]
    rows = [
        {"id": 1, "title": _worded(1, 1), "description": None, "item_number": "1"},
        {"id": 2, "title": "ITEM 2.", "description": None, "item_number": "2"},
        # The PDF prints no 3 though it prints higher numbers; and no 12, which is above its highest.
        {"id": 3, "title": "ITEM 3.", "description": None, "item_number": "3"},
        {"id": 4, "title": "ITEM 12.\nA Resolution the council added on the floor", "description": None,
         "item_number": "4"},
        # The same number twice is one number.
        {"id": 5, "title": "ITEM 2.\nWITHDRAWN", "description": None, "item_number": "5"},
        {"id": 6, "title": "ROLL CALL", "description": None, "item_number": None},
    ]
    assert number_parity(match_rows(rows, parsed).rows, parsed) == {
        "stored_numbers": 4, "pdf_numbers": 5, "stored_not_in_pdf": [3], "pdf_not_stored": [4, 5, 9]}
    # A PDF row carries its number too.
    pdf_rows = [{"id": 7, "title": "A Resolution", "description": "A Resolution, whole", "item_number": "4"}]
    assert number_parity(match_rows(pdf_rows, parsed).rows, parsed) == {
        "stored_numbers": 1, "pdf_numbers": 5, "stored_not_in_pdf": [], "pdf_not_stored": [1, 2, 5, 9]}
