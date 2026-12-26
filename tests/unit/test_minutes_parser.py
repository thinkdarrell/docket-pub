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


# --- One vote for each printed tally (plan `birmingham-votes-end-at-their-own-tally`, M1) --

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"
EIGHT = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Tyson"
MEMBERS = set(NINE.split(", "))
PRE = (
    "RESOLUTION NO. 1953-13\n"
    "BE IT RESOLVED that the application for a liquor license be and is NOT approved.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
    "adoption, which motion was seconded by Councilmember Tyson, and upon the roll being\n"
    "called the vote was as follows:\n"
)
NEXT = (
    "RESOLUTION NO. 1954-13\n"
    "BE IT RESOLVED by the Council of the City of Birmingham that the claim be paid.\n"
    "The resolution was read by the City Clerk, whereupon Councilmember Scales moved its\n"
    "adoption, which motion was seconded by Councilmember Abbott, and upon the roll being\n"
    "called the vote was as follows:\n"
    f"Ayes: {NINE}\n"
    "Nays: None\n"
    "The President of the Council announced that the ayes had it.\n"
)
DECL = "The President declared the resolution adopted.\n"
FORM_A = PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
FORM_A1 = PRE + f"Ayes: {NINE} Nays: None\n" + DECL + NEXT
FORM_B = PRE + f"Ayes:\nNays: {NINE}\n" + DECL + NEXT
FORM_C = PRE + f"Ayes: {NINE}\nAyes: Nays: None\n" + DECL + NEXT
FORM_D = PRE + f"Ayes: {NINE}\nNays: None\n" + DECL + NEXT
FORM_E = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy,\nParker, Rafferty\nNays: Tyson\nAbstained: Scales\n" + DECL + NEXT
FORM_F = PRE + f"Ayes: {NINE}\n" + DECL + NEXT
FORM_G = (
    PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL
    + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT
)
FORM_N = (
    "Councilmember Hoyt made a motion to close the nominations, which motion was seconded, "
    "and upon the roll being called the vote was as follows:\n"
    "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales Nays: None\n"
    "The roll was called on the appointment and the vote was as follows:\n"
    "Carly Miller: Abbott, Austin, Hoyt, Lundy, Parker\nDavid Russell: Rafferty, Roberson\n"
    "Bernard Kincaid: Scales\n"
    "The President declared Carly Miller appointed.\n"
) + NEXT
FORM_H = PRE + f"Ayes: {NINE}\nNays:\n" + DECL + NEXT
FORM_I = PRE + f"Ayes: {EIGHT}\nNays:\nAbstained: Scales\n" + DECL + NEXT
FORM_J = PRE + f"Ayes: {NINE}\nNays: None\nAbstained:\n" + DECL + NEXT
FORM_K = NEXT.rstrip("\n").rsplit("\n", 1)[0]  # ends "Nays: None" with no line end
FORM_L = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales\nNays: Hoyt\n" + DECL + NEXT
FORM_M = PRE + f"Ayes: {NINE}\nAyes:\nNays: None\n" + DECL + NEXT
FORM_P = PRE + f"Ayes: {NINE}\nNays:\nOCT 8 2013 65\n" + DECL + NEXT


def _tally(vote) -> tuple:
    """Ayes, nays, abstentions as numbers, the result, and the number."""
    return (len(vote.ayes), len(vote.nays), len(vote.abstentions), vote.result, vote.resolution_number)


def test_nays_label_on_the_ayes_line_with_none_on_the_next_line_ends_the_vote():
    """Form A (clip 1152): `Ayes: <names> Nays:` and `None` on the line after."""
    votes = parse_minutes(FORM_A).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    assert FORM_A[:votes[0].block_end].endswith("Nays:\nNone\n")
    # `none` in small letters is the nays as well, and the vote runs to its end,
    # so the abstention printed after it is read.
    small = PRE + f"Ayes: {EIGHT}\nNays:\nnone\nAbstained: Scales\n" + DECL + NEXT
    first = parse_minutes(small).votes[0]
    assert (first.nays, first.abstentions) == ([], ["Scales"])


def test_nays_none_on_the_ayes_line_ends_the_vote():
    """Form A1, the form row D254 names: `Nays: None` on the `Ayes:` line."""
    votes = parse_minutes(FORM_A1).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]


def test_an_empty_ayes_line_is_a_vote_of_no_ayes():
    """Form B (clips 383 and 924): nobody voted yes."""
    votes = parse_minutes(FORM_B).votes
    assert len(votes) == 2
    assert _tally(votes[0]) == (0, 9, 0, "failed", "1953-13")
    assert votes[0].ayes == [] and set(votes[0].nays) == MEMBERS
    assert _tally(votes[1]) == (9, 0, 0, "passed", "1954-13")
    # A tally with no aye and no nay is no vote.
    nobody = PRE + "Ayes:\nNays: None\n" + DECL + NEXT
    assert [_tally(v) for v in parse_minutes(nobody).votes] == [(9, 0, 0, "passed", "1954-13")]


def test_a_repeated_empty_ayes_label_belongs_to_the_tally_before_it():
    """Form C (clip 625): `Ayes: <names>` and then a line `Ayes: Nays: None`."""
    votes = parse_minutes(FORM_C).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    assert FORM_C[:votes[0].block_end].endswith("Ayes: Nays: None\n")


def test_three_tallies_in_a_row_are_three_votes():
    """Form G: two tallies with `Nays:` on the `Ayes:` line, then an ordinary one."""
    votes = parse_minutes(FORM_G).votes
    assert [_tally(v) for v in votes] == [
        (9, 0, 0, "passed", "1953-13"), (2, 1, 0, "passed", "1952-13"), (9, 0, 0, "passed", "1954-13"),
    ]
    assert (votes[1].ayes, votes[1].nays) == (["Abbott", "Austin"], ["Hoyt"])


def test_an_ayes_line_with_no_nays_of_its_own_is_no_vote():
    """Form F: the next `Nays:` label is the next vote's, so the first label yields nothing."""
    votes = parse_minutes(FORM_F).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1954-13")]
    assert set(votes[0].ayes) == MEMBERS
    # Names and then another label with names of its own: the second label's is the vote.
    two_lines = "Ayes: Abbott, Austin\n" + f"Ayes: {NINE}\nNays: None\n"
    votes = parse_minutes(two_lines).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", None)]
    assert two_lines[votes[0].tally_start:].startswith(f"Ayes: {NINE}")
    # Names, then words, then an empty label before `Nays: None`: the words are no ayes.
    words = f"Ayes: {NINE}\n" + DECL + "Ayes:\nNays: None\n"
    assert parse_minutes(words).votes == []


def test_names_wrapped_over_two_lines_and_an_abstention_are_read_as_before():
    """Form E. A pin: this reads the same before and after the tally rule."""
    votes = parse_minutes(FORM_E).votes
    assert len(votes) == 2
    assert votes[0].ayes == ["Abbott", "Austin", "Hoyt", "Lundy", "Parker", "Rafferty"]
    assert (votes[0].nays, votes[0].abstentions) == (["Tyson"], ["Scales"])
    assert _tally(votes[0]) == (6, 1, 1, "passed", "1953-13")


def test_no_name_is_a_word_between_two_tallies():
    for text in (FORM_A, FORM_B, FORM_C, FORM_G):
        votes = parse_minutes(text).votes
        assert votes
        for vote in votes:
            names = vote.ayes + vote.nays + vote.abstentions
            assert set(names) <= MEMBERS, names
            assert not {"None", "The", "President", "RESOLUTION", "NO"} & set(names)


def test_a_roll_call_by_candidate_name_is_no_vote_and_the_motion_beside_it_is_its_own():
    """Form N: members name one of three candidates; only the motion beside it is ayes and nays."""
    votes = parse_minutes(FORM_N).votes
    assert [_tally(v)[:4] for v in votes] == [(8, 0, 0, "passed"), (9, 0, 0, "passed")]
    for vote in votes:
        names = vote.ayes + vote.nays + vote.abstentions
        assert not {"Miller", "Russell", "Kincaid"} & set(names)
        assert len(names) <= 9


def test_votes_are_in_the_order_the_minutes_print_them():
    """A bare tally printed before a tally with a preamble comes first."""
    text = "Ayes: Abbott, Austin\nNays: None\n" + DECL + NEXT
    votes = parse_minutes(text).votes
    assert [len(v.ayes) for v in votes] == [2, 9]
    assert [v.tally_start for v in votes] == sorted(v.tally_start for v in votes)
    assert [v.tally_start for v in parse_minutes(FORM_G).votes] == sorted(
        v.tally_start for v in parse_minutes(FORM_G).votes
    )


def test_the_first_reading_is_kept_and_reads_as_before():
    """`votes_as_first_read` is the reading before the tally rule: form A as one vote of 36 ayes."""
    from docket.analysis.minutes_parser import votes_as_first_read

    votes = votes_as_first_read(FORM_A)
    assert len(votes) == 2
    merged, bare = votes
    assert (_tally(merged), merged.read_by) == ((36, 0, 0, "passed", "1954-13"), "block")
    assert (_tally(bare), bare.read_by) == ((9, 0, 0, "passed", "1954-13"), "bare")
    # Where each stood: the merged vote's label is the first of the text, and its block
    # runs from its preamble to the end of the second vote's `Nays:` line.
    assert FORM_A[merged.tally_start:merged.tally_end] == "Ayes:"
    assert merged.tally_start == FORM_A.index("Ayes:")
    assert FORM_A[merged.block_start:].startswith("the vote was as follows:")
    assert FORM_A[:merged.block_end].endswith(f"Ayes: {NINE}\nNays: None\n")
    assert bare.tally_start == bare.block_start == FORM_A.rindex("Ayes:")
    assert bare.block_end == merged.block_end


def test_a_one_tally_block_of_the_first_reading_is_read_the_same():
    """Forms D and E: a vote the first reading read with one tally in its block is left exactly as it was."""
    from docket.analysis.minutes_parser import votes_as_first_read

    for text in (FORM_D, FORM_E):
        first = votes_as_first_read(text)
        new = {v.tally_start: v for v in parse_minutes(text).votes}
        assert len(first) == 2 and len(new) == 2
        for old in first:
            assert old.read_by == "block"
            vote = new[old.tally_start]
            for name in ("ayes", "nays", "abstentions", "result", "resolution_number", "context", "raw_text",
                         "is_likely_consent", "block_start", "tally_end", "block_end"):
                assert getattr(vote, name) == getattr(old, name), name


def test_an_empty_nays_line_before_the_clerks_sentence_is_no_nays():
    """Form H (clip 1142): `Nays:` alone on its line, and the clerk's sentence after it."""
    votes = parse_minutes(FORM_H).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    for vote in votes:
        assert not {"The", "President"} & set(vote.ayes + vote.nays + vote.abstentions)
    assert FORM_H[:votes[0].block_end].endswith("Nays:\n")


def test_an_empty_nays_line_before_an_abstained_line_reads_the_abstention():
    """Form I (clip 598): the line after the empty `Nays:` is the abstention, not a nay."""
    first = parse_minutes(FORM_I).votes[0]
    assert _tally(first) == (8, 0, 1, "passed", "1953-13")
    assert (first.nays, first.abstentions) == ([], ["Scales"])


def test_an_empty_abstained_line_is_no_abstention():
    """Form J: `Abstained:` alone on its line does not take the next line."""
    votes = parse_minutes(FORM_J).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    # The line after a `Nays:` line that is not empty is never looked at for nays: an
    # abstention printed without its colon (clip 877) is not read, and is no nay either.
    no_colon = PRE + f"Ayes: {EIGHT}\nNays: None\nAbstained Scales\n" + DECL + NEXT
    first = parse_minutes(no_colon).votes[0]
    assert (_tally(first), first.nays) == ((8, 0, 0, "passed", "1953-13"), [])


def test_an_empty_nays_line_before_a_page_header_is_no_nays():
    """Form P (clip 1190): a page header after the empty `Nays:` line."""
    votes = parse_minutes(FORM_P).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    for vote in votes:
        assert "OCT" not in vote.ayes + vote.nays + vote.abstentions


def test_the_last_vote_of_a_text_that_ends_on_its_nays_line_is_read():
    """Form K: no line end after `Nays: None`."""
    assert FORM_K.endswith("Nays: None")
    votes = parse_minutes(FORM_K).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1954-13")]
    assert votes[0].block_end == len(FORM_K)
    # So is a text that ends on the line after an empty `Nays:` line, or on an `Abstained` line.
    on_none = PRE + f"Ayes: {NINE}\nNays:\nNone"
    votes = parse_minutes(on_none).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13")] and votes[0].block_end == len(on_none)
    on_abstained = PRE + f"Ayes: {EIGHT}\nNays: None\nAbstained: Scales"
    votes = parse_minutes(on_abstained).votes
    assert [_tally(v) for v in votes] == [(8, 0, 1, "passed", "1953-13")] and votes[0].abstentions == ["Scales"]


def test_a_member_printed_among_the_ayes_and_the_nays_is_kept_in_both():
    """Form L. A pin: the clerk printed a member twice, and both stay as printed."""
    first = parse_minutes(FORM_L).votes[0]
    assert _tally(first) == (8, 1, 0, "passed", "1953-13")
    assert first.nays == ["Hoyt"] and "Hoyt" in first.ayes


def test_a_repeated_ayes_label_on_its_own_line_belongs_to_the_tally_before_it():
    """Form M: a line `Ayes:` alone between the names and `Nays: None`."""
    votes = parse_minutes(FORM_M).votes
    assert [_tally(v) for v in votes] == [(9, 0, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13")]
    # The repeated label lies inside the tally already read and starts no vote of its own.
    with_a_nay = PRE + f"Ayes: {EIGHT}\nAyes:\nNays: Scales\n" + DECL + NEXT
    assert [_tally(v) for v in parse_minutes(with_a_nay).votes] == [
        (8, 1, 0, "passed", "1953-13"), (9, 0, 0, "passed", "1954-13"),
    ]


def test_the_vote_after_a_repeated_label_and_after_a_roll_call_by_name_keeps_its_own_number():
    """A pin: the last vote of forms C and N reads its own heading."""
    for text in (FORM_C, FORM_N):
        last = parse_minutes(text).votes[-1]
        assert _tally(last) == (9, 0, 0, "passed", "1954-13")
