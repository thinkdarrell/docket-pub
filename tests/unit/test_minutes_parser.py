"""Tests for minutes parser context capture and consent-phrase detection."""

from docket.analysis.minutes_parser import parse_minutes, _contains_consent_phrase


CONSENT_BLOCK_TEXT = """
Some preceding text describing item 12 about a contract for paving services
authorized by ordinance 1854-25 with HCL Contracting at $2.3M.

The resolutions and ordinances introduced as consent agenda matters were read by the
City Clerk, all public hearings having been announced, and unanimous consent having been
previously granted, Councilmember Alexander moved their adoption which motion was
seconded by Councilmember Smitherman, and upon the roll being called, the vote was as
follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn
Nays: None
"""

SUBSTANTIVE_VOTE_TEXT = """
A Resolution authorizing the Mayor to execute an agreement with HCL Contracting Inc.
in the amount of two million three hundred thousand dollars ($2,300,000) for paving
services on 9th Avenue North, said work being more particularly described in the
attached Exhibit A.

The resolution was read by the City Clerk, whereupon Councilmember Smitherman moved
its adoption which motion was seconded by Councilmember Williams, and upon the roll
being called, the vote was as follows:
Ayes: Alexander, Smitherman, Williams, O'Quinn
Nays: None
"""


def test_parser_captures_1500_char_window():
    """The parser must capture pre-vote context up to 1500 chars (was effectively 200)."""
    long_preamble = "X " * 800  # ~1600 chars of filler
    text = long_preamble + SUBSTANTIVE_VOTE_TEXT
    result = parse_minutes(text)
    assert len(result.votes) == 1
    vote = result.votes[0]
    # context should include text from the resolution body, not just the trailing boilerplate
    assert "HCL Contracting" in vote.context, \
        "Parser must capture far enough back to include the resolution body"


def test_parser_persists_raw_text_with_pre_and_post_window():
    text = SUBSTANTIVE_VOTE_TEXT
    result = parse_minutes(text)
    vote = result.votes[0]
    assert vote.raw_text, "raw_text must be populated"
    assert "HCL Contracting" in vote.raw_text
    assert "Ayes:" in vote.raw_text


def test_parser_flags_likely_consent_block():
    """is_likely_consent must be True when consent phrase is present in the captured window."""
    result = parse_minutes(CONSENT_BLOCK_TEXT)
    assert len(result.votes) == 1
    assert result.votes[0].is_likely_consent is True


def test_parser_flags_substantive_vote_as_not_consent():
    result = parse_minutes(SUBSTANTIVE_VOTE_TEXT)
    assert len(result.votes) == 1
    assert result.votes[0].is_likely_consent is False


def test_contains_consent_phrase_detects_each_canonical_phrase():
    assert _contains_consent_phrase("the resolutions and ordinances introduced as consent agenda matters were read")
    assert _contains_consent_phrase("...consent agenda matters were read by the city clerk...")
    assert _contains_consent_phrase("X all items on the consent agenda Y")
    assert _contains_consent_phrase("items on consent")
    assert not _contains_consent_phrase("this is just a regular resolution being voted on")


# --- The vote's own number (plan `birmingham-items-match-city-documents`, M2) --

_PREVIOUS_MOTION = (
    "RESOLUTION NO. 1969-25\n"
    "BE IT RESOLVED by the Council of the City of Birmingham that the Mayor is\n"
    "authorized to execute an agreement with the Birmingham Museum of Art.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Tate moved its\n"
    "adoption, which motion was seconded by Councilmember Woods, and upon the roll being\n"
    "called, the vote was as follows:\n"
    "Ayes: Alexander, Tate, Woods\n"
    "Nays: None\n"
    "The President declared the resolution adopted.\n"
)

_AMENDING_BODY = (
    "BE IT RESOLVED by the Council of the City of Birmingham that Resolution No. 970-25,\n"
    "adopted by the Council on June 17, 2025, be and hereby is amended to read as follows.\n"
)

_OWN_MOTION_AND_TALLY = (
    "The resolution was read by the City Clerk, whereupon Councilmember Smitherman moved\n"
    "its adoption, which motion was seconded by Councilmember Williams, and upon the roll\n"
    "being called, the vote was as follows:\n"
    "Ayes: Alexander, Smitherman, Williams\n"
    "Nays: None\n"
    "The President declared the resolution adopted.\n"
)


def test_vote_1378_shape_takes_its_own_heading_not_the_number_it_amends():
    """Vote 1378 is RESOLUTION NO. 1970-25 and amends Resolution No. 970-25."""
    text = _PREVIOUS_MOTION + "RESOLUTION NO. 1970-25\n" + _AMENDING_BODY + _OWN_MOTION_AND_TALLY
    result = parse_minutes(text)
    assert len(result.votes) == 2
    assert result.votes[0].resolution_number == "1969-25"
    assert result.votes[1].resolution_number == "1970-25"


def test_vote_with_no_heading_does_not_take_the_previous_motions_number():
    text = (
        _PREVIOUS_MOTION
        + "Councilmember Smitherman made a motion to suspend the rules.\n"
        + _OWN_MOTION_AND_TALLY
    )
    result = parse_minutes(text)
    assert len(result.votes) == 2
    assert result.votes[0].resolution_number == "1969-25"
    assert result.votes[1].resolution_number is None


def test_heading_further_back_than_the_window_is_found():
    """The stored window is 1,500 characters; the number is read from the whole
    passage since the previous tally, and the window itself is not widened."""
    long_body = "WHEREAS, the property described below is a public nuisance; and\n" * 40
    assert len(long_body) > 2000
    text = _PREVIOUS_MOTION + "ORDINANCE NO. 2091-G\n" + long_body + _OWN_MOTION_AND_TALLY
    result = parse_minutes(text)
    assert len(result.votes) == 2
    vote = result.votes[1]
    assert vote.resolution_number == "2091-G"
    assert "2091-G" not in vote.raw_text
    assert len(vote.context) <= 1500


def test_tally_on_the_line_of_its_preamble_still_bounds_the_passage():
    """A tally that does not begin its line ends the motion before all the same."""
    text = (
        "RESOLUTION NO. 1969-25\nbody of the first.\n"
        "Upon the roll being called, the vote was as follows: Ayes: Alexander, Tate\n"
        "Nays: None\n"
        "A motion with no heading. Upon the roll being called, the vote was as follows: Ayes: Tate, Woods\n"
        "Nays: None\n"
    )
    result = parse_minutes(text)
    assert len(result.votes) == 2
    assert result.votes[0].resolution_number == "1969-25"
    assert result.votes[1].resolution_number is None
