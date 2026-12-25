"""Tests for analysis/vote_resolution_extractor.py."""

import pytest

from docket.analysis.vote_resolution_extractor import extract_resolution_number


def test_extracts_simple_resolution_number():
    text = "RESOLUTION 1854-25 A Resolution authorizing the Mayor..."
    assert extract_resolution_number(text) == "1854-25"


def test_extracts_ordinance_with_no_dot():
    text = "ORDINANCE NO 23-101 An Ordinance approving..."
    assert extract_resolution_number(text) == "23-101"


def test_extracts_ordinance_with_dot():
    text = "ORDINANCE NO. 23-101 An Ordinance approving..."
    assert extract_resolution_number(text) == "23-101"


def test_extracts_resolution_with_letter_prefix():
    text = "Resolution No. R-2024-0419 honoring the staff"
    assert extract_resolution_number(text) == "R-2024-0419"


def test_extracts_with_slash_separator():
    text = "ORDINANCE 22/2024 was adopted"
    assert extract_resolution_number(text) == "22/2024"


def test_returns_none_when_no_match():
    text = "The City Clerk read the minutes from last meeting."
    assert extract_resolution_number(text) is None


def test_returns_none_for_empty_input():
    assert extract_resolution_number("") is None
    assert extract_resolution_number(None) is None  # type: ignore[arg-type]


def test_picks_last_match_before_tally_marker():
    """When raw_text references multiple resolutions, pick the one being voted on."""
    text = (
        "Resolution 1100-25 was adopted last week. "
        "Today, RESOLUTION 1854-25 is presented for approval. "
        "Upon the roll being called, the vote was as follows: "
        "Ayes: All. Nays: None."
    )
    # Substring before the tally marker contains both 1100-25 and 1854-25;
    # we want the rightmost (1854-25, the one being voted on).
    assert extract_resolution_number(text) == "1854-25"


def test_falls_back_to_full_text_when_no_tally_marker():
    text = "RESOLUTION 1854-25 A Resolution authorizing..."
    assert extract_resolution_number(text) == "1854-25"


def test_case_insensitive_keyword():
    text = "resolution 1854-25 A Resolution authorizing..."
    assert extract_resolution_number(text) == "1854-25"


def test_does_not_match_bare_numbers():
    text = "The amount was $11,155.25 paid in 2025."
    assert extract_resolution_number(text) is None


def test_does_not_glue_onto_adjacent_text():
    """[-/] are the only separators; spaces and other chars don't extend the number."""
    text = "RESOLUTION 1854-25.adopted"
    # Stops at .adopted — not a separator
    assert extract_resolution_number(text) == "1854-25"


def test_minutes_parser_does_not_take_a_number_from_running_text():
    """A number the vote's text only cites is not the vote's number.

    Until plan `birmingham-items-match-city-documents`, M2, this test was
    `test_minutes_parser_populates_resolution_number_from_raw_text` and pinned
    the opposite: that `RESOLUTION R-2024-0419` in running text, which the
    parser's own pattern missed, was filled in by `extract_resolution_number`
    as a fallback. The parser now takes a number only from a heading line.
    """
    from docket.analysis.minutes_parser import parse_minutes

    running_text = (
        "RESOLUTION R-2024-0419 A Resolution honoring the fire department. "
        "Upon the roll being called, the vote was as follows:\n"
        "Ayes: Smith\n"
        "Nays: None\n"
    )
    result = parse_minutes(running_text)
    assert len(result.votes) == 1
    assert result.votes[0].resolution_number is None

    headed = (
        "RESOLUTION NO. 419-24\n"
        "A Resolution honoring the fire department. "
        "Upon the roll being called, the vote was as follows:\n"
        "Ayes: Smith\n"
        "Nays: None\n"
    )
    result = parse_minutes(headed)
    assert len(result.votes) == 1
    assert result.votes[0].resolution_number == "419-24"


# --- The vote's own passage, its own number, and the numbers it cites --------
# Plan `birmingham-items-match-city-documents`, M2. The three functions are
# imported inside each test so the file collects before they exist.

PREVIOUS_MOTION = (
    "RESOLUTION NO. 1969-25\n"
    "BE IT RESOLVED by the Council of the City of Birmingham that the Mayor is\n"
    "authorized to execute an agreement, as first approved by Resolution No. 44-19.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Tate moved its\n"
    "adoption, which motion was seconded by Councilmember Woods, and upon the roll being\n"
    "called, the vote was as follows:\n"
    "Ayes: Alexander, Tate, Woods\n"
    "Nays: None\n"
)

OWN_BODY = (
    "BE IT RESOLVED by the Council of the City of Birmingham that Resolution No. 970-25,\n"
    "adopted by the Council on June 17, 2025, be and hereby is amended, the same having\n"
    "been amended before by Ordinance No. 2091-G and by Resolution\n"
    "No. 12-24.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Smitherman moved\n"
    "its adoption, which motion was seconded by Councilmember Williams, and upon the roll\n"
    "being called, the vote was as follows:\n"
)

OWN_TALLY = (
    "Ayes: Alexander, Smitherman, Williams\n"
    "Nays: None\n"
    "The President declared the resolution adopted.\n"
)

# The shape of vote 1378's stored text: the end of the motion before, the
# vote's own heading, text that cites the resolution it amends, the tally.
VOTE_1378_SHAPE = PREVIOUS_MOTION + "RESOLUTION NO. 1970-25\n" + OWN_BODY + OWN_TALLY


def test_own_passage_runs_from_the_previous_tally_to_the_votes_own():
    from docket.analysis.vote_resolution_extractor import own_passage

    passage = own_passage(VOTE_1378_SHAPE)
    assert passage.startswith("\nRESOLUTION NO. 1970-25\n")
    assert passage.endswith("the vote was as follows:\n")
    assert "1969-25" not in passage
    assert "Tate" not in passage
    assert "Ayes" not in passage and "Nays" not in passage


def test_own_passage_starts_at_the_start_when_no_tally_comes_before():
    from docket.analysis.vote_resolution_extractor import own_passage

    text = "RESOLUTION NO. 1970-25\n" + OWN_BODY + OWN_TALLY
    assert own_passage(text) == "RESOLUTION NO. 1970-25\n" + OWN_BODY


def test_own_passage_begins_after_the_ayes_line_when_the_previous_tally_has_no_nays_line():
    from docket.analysis.vote_resolution_extractor import own_passage

    text = "Ayes: Alexander, Tate\nRESOLUTION NO. 7-25\nbody\nAyes: Tate\nNays: None\n"
    assert own_passage(text) == "\nRESOLUTION NO. 7-25\nbody\n"


def test_own_passage_of_three_tallies_is_the_stretch_before_the_last():
    from docket.analysis.vote_resolution_extractor import own_passage

    text = (
        "RESOLUTION NO. 1-25\nAyes: A\nNays: None\n"
        "RESOLUTION NO. 2-25\nAyes: B\nNays: None\n"
        "RESOLUTION NO. 3-25\nAyes: C\nNays: None\n"
    )
    assert own_passage(text).strip() == "RESOLUTION NO. 3-25"


def test_own_passage_is_empty_without_a_tally_or_a_text():
    from docket.analysis.vote_resolution_extractor import own_passage

    assert own_passage("RESOLUTION NO. 5-25\nno roll was called") == ""
    assert own_passage("") == ""
    assert own_passage(None) == ""


def test_tally_count():
    from docket.analysis.vote_resolution_extractor import tally_count

    assert tally_count(VOTE_1378_SHAPE) == 2
    assert tally_count("RESOLUTION NO. 1970-25\n" + OWN_BODY + OWN_TALLY) == 1
    assert tally_count("the vote was as follows: ayes: Smith\nNays: None\n") == 1
    assert tally_count("no roll was called") == 0
    assert tally_count(None) == 0
    # The parser reads `Aye:` as it reads `Ayes:`.
    assert tally_count("Aye: Smith\nNay: None\n") == 1


def test_own_passage_ends_the_previous_tally_at_a_nays_line_in_any_case():
    from docket.analysis.vote_resolution_extractor import own_passage

    text = "AYES: Alexander\nNAYS: None\nRESOLUTION NO. 7-25\nbody\nAyes: Tate\nNays: None\n"
    assert own_passage(text) == "\nRESOLUTION NO. 7-25\nbody\n"
    text = "Aye: Alexander\nNay: None\nRESOLUTION NO. 7-25\nbody\nAyes: Tate\nNays: None\n"
    assert own_passage(text) == "\nRESOLUTION NO. 7-25\nbody\n"


def test_own_number_is_the_heading_and_not_the_number_the_text_cites():
    from docket.analysis.vote_resolution_extractor import extract_resolution_number, own_number

    assert own_number(VOTE_1378_SHAPE) == "1970-25"
    # The old rule, kept for the spike's script, reads the last number cited.
    assert extract_resolution_number(VOTE_1378_SHAPE) != "1970-25"


def test_own_number_is_none_when_the_heading_belongs_to_the_motion_before():
    from docket.analysis.vote_resolution_extractor import own_number

    assert own_number(PREVIOUS_MOTION + OWN_BODY + OWN_TALLY) is None


def test_own_number_is_none_for_a_number_in_running_text():
    from docket.analysis.vote_resolution_extractor import own_number

    assert own_number(OWN_BODY + OWN_TALLY) is None
    assert own_number("as amended by RESOLUTION NO. 970-25\nAyes: A\nNays: None\n") is None
    assert own_number("RESOLUTION NO. 970-25 is hereby amended\nAyes: A\nNays: None\n") is None


def test_own_number_is_the_last_heading_of_the_passage():
    from docket.analysis.vote_resolution_extractor import own_number

    text = "RESOLUTION NO. 10-25\nread and filed.\nORDINANCE NO. 11-25\nbody\nAyes: A\nNays: None\n"
    assert own_number(text) == "11-25"


def test_own_number_does_not_read_past_the_votes_own_tally():
    from docket.analysis.vote_resolution_extractor import own_number

    text = "body with no heading\nAyes: A\nNays: None\nRESOLUTION NO. 99-25\nthe next motion"
    assert own_number(text) is None


def test_own_number_without_a_tally_or_a_text_is_none():
    from docket.analysis.vote_resolution_extractor import own_number

    assert own_number("RESOLUTION NO. 5-25\nno roll was called") is None
    assert own_number("") is None
    assert own_number(None) is None



@pytest.mark.parametrize(
    "line, number",
    [
        ("RESOLUTION NO. 1970-25", "1970-25"),
        ("ORDINANCE NO. 25-101", "25-101"),
        ("Resolution No. 1970-25", "1970-25"),
        ("resolution no. 1970-25", "1970-25"),
        ("   RESOLUTION NO. 1970-25  ", "1970-25"),
        ("\tRESOLUTION  NO.\t1970-25", "1970-25"),
        ("ORDINANCE NO. 2091-G", "2091-G"),
        ("RESOLUTION NO. 78-25A", "78-25A"),
        ("RESOLUTION NO. NO. 26-37", "26-37"),
        ("RESOLUTION NO. 2129-26 (ADOPTED AS AMENDED)", "2129-26"),
        ("RESOLUTION NO. 2129-26 (WITHDRAWN AND RECONSIDERED)", "2129-26"),
        ("RESOLUTION NO. 2129-26(ADOPTED AS AMENDED)", "2129-26"),
        ("RESOLUTION NO. 2129-26 (ADOPTED AS AMENDED)  ", "2129-26"),
        ("RESOLUTION NO. 2129-26 Adopted as amended", "2129-26"),
        ("RESOLUTION NO. 2129-26 ADOPTED AS AMENDED", "2129-26"),
        ("RESOLUTION NO. 1970", "1970"),
    ],
)
def test_heading_forms_the_clerk_writes(line, number):
    from docket.analysis.vote_resolution_extractor import own_number

    assert own_number(f"the motion before\nAyes: A\nNays: None\n{line}\nbody\nAyes: B\nNays: None\n") == number


@pytest.mark.parametrize(
    "line",
    [
        "RESOLUTION NO. 2354-",
        "RESOLUTION NO. ______",
        "RESOLUTION NO.",
        "ORDINANCE NO",
        "RESOLUTION NO 1970-25",
        "RESOLUTION 1970-25",
        "RESOLUTION NO. 503- 26",
        "RESOLUTION NO. 1970-25 and others",
        "RESOLUTION NO. 1970-25 (ADOPTED AS AMENDED) again",
        "RESOLUTION NO. 78-25AB",
        "RESOLUTION NO. NO. NO. 26-37",
        "RESOLUTION NO. G-2091",
        "THE RESOLUTION NO. 1970-25",
        "SUBSTITUTE RESOLUTION NO. 1970-25",
        "MOTION NO. 1970-25",
    ],
)
def test_lines_that_are_not_a_heading_with_a_number(line):
    from docket.analysis.vote_resolution_extractor import own_number

    assert own_number(f"{line}\nbody\nAyes: B\nNays: None\n") is None


def test_cited_numbers_are_the_other_numbers_of_the_own_passage_last_first():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    # 970-25, then 2091-G, then 12-24 across a line break; the heading's own
    # 1970-25 is not cited, and neither are 1969-25 and 44-19 of the motion before.
    assert cited_numbers(VOTE_1378_SHAPE) == ["12-24", "2091-G", "970-25"]


def test_cited_numbers_have_no_duplicates():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    text = (
        "Resolution No. 5-20 and Ordinance No. 6-21 and again Resolution No. 5-20 and\n"
        "RESOLUTION 7-22 with no NO. and Ordinance No 8-23 with no stop\nAyes: A\nNays: None\n"
    )
    assert cited_numbers(text) == ["8-23", "7-22", "5-20", "6-21"]


def test_cited_numbers_leave_out_the_own_number_cited_again():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    text = "RESOLUTION NO. 1970-25\nthat Resolution No. 1970-25 amend Resolution No. 970-25.\nAyes: A\nNays: None\n"
    assert cited_numbers(text) == ["970-25"]


def test_cited_numbers_leave_out_an_earlier_heading_of_the_passage():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    text = "RESOLUTION NO. 10-25\nread and filed.\nORDINANCE NO. 11-25\ncites Resolution No. 3-19.\nAyes: A\nNays: None\n"
    assert cited_numbers(text) == ["3-19"]


def test_cited_numbers_do_not_take_a_number_cut_short():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    text = "by Resolution No. 285- and Resolution No. ______ and Resolution No. 31-25.\nAyes: A\nNays: None\n"
    assert cited_numbers(text) == ["31-25"]


def test_cited_numbers_do_not_read_past_the_votes_own_tally():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    text = "cites Resolution No. 3-19.\nAyes: A\nNays: None\nRESOLUTION NO. 99-25\ncites Resolution No. 4-19"
    assert cited_numbers(text) == ["3-19"]


def test_cited_numbers_without_a_tally_or_a_text_are_none():
    from docket.analysis.vote_resolution_extractor import cited_numbers

    assert cited_numbers("cites Resolution No. 3-19 and no roll was called") == []
    assert cited_numbers("") == []
    assert cited_numbers(None) == []


# --- the vote's own tally by its stored context (plan `birmingham-votes-carry-printed-numbers`, M6) ---

BEFORE = "the motion before\nAyes: Alexander\nNays: None\n"
CONTEXT = "RESOLUTION NO. 289-09\nthat the Mayor sign the agreement, and the vote was as follows:"
OWN = "\nAyes: Abbott, Austin\nNays: None\n"
NEXT = "Whereupon Councilmember Duncan moved its adoption\nAyes: Abbott, Duncan\nNays: None\n"


def test_heading_numbers_gives_each_number_once_in_order():
    from docket.analysis.vote_resolution_extractor import heading_numbers

    passage = (
        "ORDINANCE NO. 10-112\nbody that cites Resolution No. 5-10\nRESOLUTION NO. 1197-10\nbody\n"
        "ORDINANCE NO. 10-112\nRESOLUTION NO. 3-10 (ADOPTED AS AMENDED)\nRESOLUTION NO 4-10\n"
    )
    assert heading_numbers(passage) == ["10-112", "1197-10", "3-10"]
    assert heading_numbers("RESOLUTION NO. 7-25\nbody\nRESOLUTION NO. 7-25\n") == ["7-25"]
    assert heading_numbers("that Resolution No. 970-25 be amended\n") == []
    assert heading_numbers("") == []
    assert heading_numbers(None) == []


def test_own_text_cuts_at_the_tally_after_the_votes_own():
    from docket.analysis.vote_resolution_extractor import own_number, own_passage, own_text

    raw = BEFORE + CONTEXT + OWN + NEXT
    text = own_text(raw, CONTEXT)
    assert text == BEFORE + CONTEXT + OWN + "Whereupon Councilmember Duncan moved its adoption\n"
    # The passage then runs from the tally before to the vote's own, and holds its heading.
    assert own_passage(text) == "\n" + CONTEXT + "\n"
    assert own_number(text) == "289-09"
    # Read whole, the last tally passes for the vote's own and the heading is lost.
    assert own_number(raw) is None


def test_own_text_is_whole_when_the_context_is_missing_or_no_tally_follows_it():
    from docket.analysis.vote_resolution_extractor import own_text

    raw = BEFORE + CONTEXT + OWN + NEXT
    assert own_text(raw, None) == raw
    assert own_text(raw, "") == raw
    assert own_text(raw, "words the text does not hold") == raw
    # One tally after the context: it is the vote's own and the last.
    assert own_text(BEFORE + CONTEXT + OWN, CONTEXT) == BEFORE + CONTEXT + OWN
    # No tally after the context.
    assert own_text(BEFORE + CONTEXT, CONTEXT) == BEFORE + CONTEXT
    assert own_text(None, CONTEXT) == ""
    assert own_text("", CONTEXT) == ""


def test_own_text_takes_the_last_occurrence_of_the_context():
    from docket.analysis.vote_resolution_extractor import own_text

    motion = "Whereupon Councilmember Duncan made a motion that said ordinance be adopted"
    first = motion + "\nAyes: Abbott\nNays: None\n"
    second = motion + "\nAyes: Austin\nNays: None\n"
    after = "the next motion\nAyes: Duncan\nNays: None\n"
    raw = first + second + after
    # By the first occurrence the cut would fall before the second vote's tally.
    assert own_text(raw, motion) == first + second + "the next motion\n"
    # A tally that begins before the end of the context is not after it.
    assert own_text("x\nAyes: A\nNays: None\ny\nAyes: B\nNays: None\n", "x\nAyes: A") == (
        "x\nAyes: A\nNays: None\ny\nAyes: B\nNays: None\n")


def test_after_own_tally_begins_at_the_votes_own_tally():
    from docket.analysis.vote_resolution_extractor import after_own_tally, heading_numbers

    heading_after = "RESOLUTION NO. 290-09\n"
    raw = BEFORE + CONTEXT + OWN + heading_after + NEXT
    assert after_own_tally(raw, CONTEXT) == OWN.lstrip("\n") + heading_after + NEXT
    assert heading_numbers(after_own_tally(raw, CONTEXT)) == ["290-09"]
    # Without the context, or with no tally after it, nothing is known to be after the vote.
    assert after_own_tally(raw, None) == ""
    assert after_own_tally(raw, "") == ""
    assert after_own_tally(raw, "words the text does not hold") == ""
    assert after_own_tally(BEFORE + CONTEXT, CONTEXT) == ""
    assert after_own_tally(None, CONTEXT) == ""
