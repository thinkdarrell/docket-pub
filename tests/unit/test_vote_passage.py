"""docket.analysis.vote_passage: the reader of a vote's own passage in Birmingham's minutes.

Plan `birmingham-vote-linking-pilot`, M4. The three fixtures are whole minutes texts of
tuning meetings of the pilot, as the city serves them and `extract_text_from_pdf` gave them:
clip 478 (2010-08-24), clip 985 (2016-06-28) and clip 1602 (2022-10-25). The expected
readings were checked against the words of each passage. Everything the three do not hold
is a constructed text, built from the sentences the clerk writes. The reader is imported
inside each test, so the file collects before the module exists.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pytest

from docket.analysis.minutes_parser import parse_minutes

PILOT = Path(__file__).parent.parent / "fixtures" / "minutes" / "pilot"

UC_RESOLUTION = "the motion to give unanimous consent for adoption of said resolution adopted"
UC_ORDINANCE = "the motion to give unanimous consent for adoption of said ordinance adopted"
BLOCK = "said resolutions and ordinances adopted"

# index: opens a document, number, role, declared result, unit, the declaration.
PILOT_MINUTES = {
    "478": ("6040746f85abd3b6b1692eedbed7f1ea99d3e59241a927fe2e27abf62062350e", [
        (True, "1264-10", "unanimous_consent", "passed", 0, UC_RESOLUTION),
        (False, None, "adoption", "passed", 0, "said resolution adopted"),
        (True, None, "consent_block", "passed", 2, BLOCK),
        (True, "10-111", "adoption", "passed", 3, "the ordinance adopted"),
        (True, "10-112", "adoption", "passed", 4, "the ordinance adopted"),
        (True, "1286-10", "unanimous_consent", "passed", 5, UC_RESOLUTION),
        (False, None, "adoption", "passed", 5, "said resolution adopted"),
    ]),
    "985": ("3e20953ca98aa6c38c9902b1ce75991e7a7f7c106bad820929ec01f6b96b5b37", [
        (True, None, "consent_block", "passed", 0, BLOCK),
        (True, "1168-16", "adoption", "passed", 1, "the resolution adopted"),
        (True, "16-125", "adoption", "passed", 2, "the ordinance adopted"),
        (True, None, "defer", "passed", 3,
         "the substitute motion to refer the ordinance to the Committee of Whole adopted"),
        (False, None, "adoption", "failed", 3, "the ordinance NOT adopted"),
        (True, "1169-16", "adoption", "passed", 5, "the resolution adopted"),
        (True, "1170-16", "unanimous_consent", "passed", 6, UC_RESOLUTION),
        (False, None, "adoption", "passed", 6, "said resolution adopted"),
    ]),
    "1602": ("17c7f0d33171f9fe237f9622f6205d1ee64657cdceea66776446e9dcaddf3a8d", [
        (True, "1839-22", "unanimous_consent", "passed", 0, UC_RESOLUTION),
        (False, None, "adoption", "passed", 0, "said resolution adopted"),
        (True, None, "consent_block", "passed", 2, BLOCK),
        (True, "2065-G", "adoption", "passed", 3, "the ordinance adopted"),
        # The clerk printed no full stop: `declared the\nordinance adopted\nCouncilmember Tate
        # absented herself.` The declaration is the ordinance's and ends with its line.
        (True, "2066-G", "adoption", "passed", 4, "the ordinance adopted"),
        (True, "22-146", "adoption", "passed", 5, "the ordinance adopted"),
        (True, "1861-22", "adoption", "passed", 6, "the resolution adopted"),
        (True, "1862-22", "adoption", "passed", 7, "the resolution adopted"),
        (True, "22-147", "unanimous_consent", "passed", 8, UC_ORDINANCE),
        (False, None, "adoption", "passed", 8, "said ordinance adopted"),
        (True, "1863-22", "adoption", "passed", 10, "the resolution adopted"),
        (True, "1864-22", "adoption", "passed", 11, "the resolution adopted"),
        (True, "1865-22", "adoption", "passed", 12, "the resolution adopted"),
        (True, "1866-22", "adoption", "passed", 13, "the resolution adopted"),
    ]),
}

# The page stamp as the plan gives it, written out again here so that the test of the
# passages' text does not lean on the reader's own pattern.
STAMP_LINE = re.compile(r"[ \t]*(?:\d{1,4}[ \t]+)?[A-Z]{3,9}\.?[ \t]+\d{1,2},?[ \t]+\d{4}(?:[ \t]+\d{1,4})?[ \t]*")


def _read(text: str):
    from docket.analysis.vote_passage import read_passages

    return read_passages(text)


def _fixture(clip: str) -> str:
    raw = (PILOT / f"minutes-{clip}.txt").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PILOT_MINUTES[clip][0]
    return raw.decode("utf-8")


def _single(text: str) -> str:
    return " ".join(text.split())


def _no_stamps(stretch: str) -> str:
    return "".join(line for line in stretch.splitlines(keepends=True)
                   if not STAMP_LINE.fullmatch(line.rstrip("\n")))


# --- The three whole minutes -----------------------------------------------------


@pytest.mark.parametrize("clip", sorted(PILOT_MINUTES))
def test_the_readings_of_a_whole_minutes_text(clip):
    text = _fixture(clip)
    passages = _read(text)
    expected = PILOT_MINUTES[clip][1]
    assert [(p.opens_document, p.number, p.role, p.declared_result, p.unit, p.declared_text)
            for p in passages] == expected
    assert [p.index for p in passages] == list(range(len(expected)))


@pytest.mark.parametrize("clip", sorted(PILOT_MINUTES))
def test_each_vote_has_its_own_stretch_of_a_whole_minutes_text(clip):
    text = _fixture(clip)
    votes = parse_minutes(text).votes
    passages = _read(text)
    assert len(passages) == len(votes)
    assert passages[0].span_start == 0
    for vote, p in zip(votes, passages):
        # The passage ends at the vote's own tally, and the declaration is after the tally.
        assert p.end == vote.tally_start and text[p.end:].startswith("Ayes:")
        assert p.span_start <= p.start < p.end < vote.block_end < p.declared_end
        # The stretch ends with the declaration's own words, wherever its line breaks fall.
        assert _single(text[vote.block_end:p.declared_end]).rstrip(".").endswith("declared " + p.declared_text)
        # The text is the minutes from the passage's start to the tally, less the page stamps.
        assert p.text == _no_stamps(text[p.start:p.end])
        assert not any(STAMP_LINE.fullmatch(line) for line in p.text.splitlines())
        # A vote that opens a document begins at its introduction; another where its stretch does.
        if p.opens_document:
            assert text[p.start:].startswith(("The following resolution", "The following ordinance"))
            assert p.introductions == 1
        else:
            assert p.start == p.span_start and p.introductions == 0
    # The stretches follow one another: a vote's begins where the one before it ended.
    for before, p in zip(passages, passages[1:]):
        assert p.span_start == before.declared_end
    assert text[passages[-1].declared_end - 8:passages[-1].declared_end] == "adopted."


def test_the_numbers_of_clip_478():
    passages = _read(_fixture("478"))
    # The consent agenda's vote holds every heading of the block and has no number of its own.
    assert passages[2].heading_numbers[:3] == ("1265-10", "1266-10", "1267-10")
    assert len(passages[2].heading_numbers) == 22 and passages[2].number is None
    assert passages[2].caption is None
    # Ordinance 10-112 quotes Resolution 1197-10 in a recital: the first heading is its own,
    # and the last, which `own_number` takes, is the quoted one.
    assert passages[4].heading_numbers == ("10-112", "1197-10")
    assert parse_minutes(_fixture("478")).votes[4].resolution_number == "1197-10"
    assert [p.heading_numbers for p in passages if not p.opens_document] == [(), ()]


def test_the_captions_and_motions_of_clip_478():
    passages = _read(_fixture("478"))
    assert passages[5].caption == (
        "RESOLUTION NO. 1286-10 BE IT RESOLVED by the Council of the City of Birmingham that a "
        "resolution expressing condolences to the family of Cecil Whitmire to be prepared by "
        "Councilmember Johnathan Austin and is hereby adopted by reference in a form to be approved "
        "by the President of the Council as if set out in full herein.")
    assert passages[3].caption.startswith("ORDINANCE NO. 10-111 BE IT ORDAINED by the Council")
    assert [p.caption for p in passages if not p.opens_document] == [None, None]
    assert all(len(p.caption) <= 400 for p in passages if p.caption)
    assert passages[6].motion_text == (
        "Whereupon Councilmember Austin made a motion that said resolution be adopted, which motion "
        "was seconded by Councilmember Rafferty, and upon the roll being called, the vote was as follows:")
    assert passages[5].motion_text.startswith(
        "The resolution was read by the Deputy City Clerk, whereupon Councilmember Austin made a "
        "motion that unanimous consent be granted to adopt said resolution")
    assert passages[2].motion_text.startswith(
        "The resolutions and ordinances introduced as consent agenda matters were read by")
    assert "Councilmember Rafferty moved their adoption" in passages[2].motion_text


def test_the_referred_ordinance_of_clip_985():
    """An ordinance is introduced with no heading line, a substitute motion refers it, and
    after a motion to reconsider, whose tally `parse_minutes` does not read (`Nays Roberson`,
    no colon), it is moved again and not adopted."""
    passages = _read(_fixture("985"))
    refer, adopt = passages[3], passages[4]
    assert refer.heading_numbers == () and refer.number is None
    assert refer.caption.startswith(
        "“A An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending")
    assert refer.motion_text == (
        "Whereupon Councilmember Hoyt made a substitute motion to refer the ordinance to the Committee "
        "of the Whole which motion was seconded by Councilmember Austin, and upon the roll being "
        "called, the vote was as follows:")
    assert adopt.motion_text.startswith(
        "Whereupon Councilmember Hoyt made a motion which was seconded by Councilmember Scales to "
        "adopt the following Ordinance: ORDINANCE NO._____________________ AN ORDINANCE TO FURTHER AMEND")
    assert len(adopt.motion_text) <= 600 and adopt.motion_text.endswith("Non Departmentl (001_000)")
    # The tally that was not read stands inside the passage, and the passage says so.
    assert "declared the motion to reconsider the ordinance adopted." in _single(adopt.text)
    assert [p.unread_tallies for p in passages] == [0, 0, 0, 0, 1, 0, 0, 0]
    # The vote of nine members, two for and seven against, failed by its count as well.
    assert adopt.declared_result == "failed" and adopt.unit == 3


def test_the_residues_of_clip_1602():
    passages = _read(_fixture("1602"))
    text = _fixture("1602")
    # A declaration with no full stop ends with its line, and the next vote's stretch begins there.
    assert text[passages[4].declared_end - 17:passages[4].declared_end + 14] == "ordinance adopted\nCouncilmember"
    # A resolution picked up from the table is voted on with no motion printed.
    assert passages[13].motion_text is None
    assert text[passages[13].start:].startswith("The following resolution was picked up from the table:")
    assert [p.index for p in passages if p.motion_text is None] == [13]
    # The full stop of an initial that ends a line does not end the caption.
    assert passages[10].caption.startswith(
        "RESOLUTION NO. 1863-22 BE IT RESOLVED by the Council of the City of Birmingham, Alabama that "
        "Jeffrey V. Havercroft be and he hereby is appointed")
    assert all(p.unread_tallies == 0 for p in passages)


# --- Constructed texts -------------------------------------------------------------

HEAD = "REGULAR MEETING OF THE COUNCIL OF THE CITY OF BIRMINGHAM\nThe Council met at 9:30 a.m.\n"
ANNOUNCED = "The vote was then announced by the City Clerk, whereupon the Presiding Officer\n"
ROLL = "and upon the roll being called, "
MOVED = ("The resolution was read by the City Clerk, whereupon Councilmember Abbott moved its\n"
         "adoption which motion was seconded by Councilmember Hoyt, " + ROLL)
CONSENT_MOTION = ("The resolution was read by the City Clerk, whereupon Councilmember Abbott made a\n"
                  "motion that unanimous consent be granted to adopt said resolution, which motion was\n"
                  "seconded by Councilmember Hoyt, " + ROLL)
SAID_MOTION = ("Whereupon Councilmember Abbott made a motion that said resolution be adopted, which\n"
               "motion was seconded by Councilmember Hoyt, " + ROLL)
AFTER = "Councilmember Hoyt absented himself.\n"


def _tally(ayes: str = "Abbott, Austin, Hoyt, Parker", nays: str = "None") -> str:
    return f"the vote was as follows:\nAyes: {ayes}\nNays: {nays}\n"


def _declared(words: str) -> str:
    return f"{ANNOUNCED}declared {words}.\n"


def _document(number: str = "100-16", kind: str = "resolution") -> str:
    return (f"The following {kind} was introduced by Councilmember Abbott:\n"
            f"{kind.upper()} NO. {number}\n"
            "BE IT RESOLVED by the Council of the City of Birmingham that the Mayor be authorized\n"
            f"to sign agreement {number} with Acme Paving Company.\n")


def _adoption(number: str = "100-16", declared: str = "the resolution adopted") -> str:
    return _document(number) + MOVED + _tally() + _declared(declared)


def _one(declared: str):
    """The reading of one vote on one document, with the declaration given."""
    passages = _read(HEAD + _adoption(declared=declared) + AFTER)
    assert len(passages) == 1
    return passages[0]


def test_an_adoption_as_the_clerk_writes_it():
    text = HEAD + _adoption() + AFTER
    (p,) = _read(text)
    assert (p.index, p.span_start, p.opens_document, p.introductions) == (0, 0, True, 1)
    assert text[p.start:p.end] == p.text == _document() + MOVED + "the vote was as follows:\n"
    assert (p.heading_numbers, p.number) == (("100-16",), "100-16")
    assert p.caption == ("RESOLUTION NO. 100-16 BE IT RESOLVED by the Council of the City of Birmingham "
                         "that the Mayor be authorized to sign agreement 100-16 with Acme Paving Company.")
    assert p.motion_text == _single(MOVED + "the vote was as follows:")
    assert (p.declared_text, p.declared_result, p.role, p.unit) == ("the resolution adopted", "passed", "adoption", 0)
    assert text[:p.declared_end].endswith("declared the resolution adopted.")
    assert p.unread_tallies == 0


def test_no_vote_no_passage():
    assert _read("") == []
    assert _read(HEAD + _document() + "The resolution was laid on the table.\n") == []


@pytest.mark.parametrize("declared, role, result", [
    ("the resolution adopted", "adoption", "passed"),
    ("said ordinance adopted", "adoption", "passed"),
    ("the above resolution adopted as amended", "adoption", "passed"),
    ("THE RESOLUTION ADOPTED", "adoption", "passed"),
    ("the resolution carried", "adoption", "passed"),
    ("the ordinance NOT adopted", "adoption", "failed"),
    ("the ordinance not adopted and held over to the regular meeting on Tuesday", "adoption", "failed"),
    ("the resolution lost", "adoption", "failed"),
    ("the resolution failed", "adoption", "failed"),
    ("the ordinance denied", "adoption", "failed"),
    ("the resolution withdrawn", "adoption", None),
    ("the resolution appropriating $1,500.00 to the Fund adopted", "adoption", "passed"),
    ("said resolutions and ordinances adopted", "consent_block", "passed"),
    ("the ordinances adopted", "consent_block", "passed"),
    ("said resolutions NOT adopted", "consent_block", "failed"),
    ("the motion to give unanimous consent for adoption of said resolution adopted", "unanimous_consent", "passed"),
    ("the motion to give unanimous consent granted", "unanimous_consent", "passed"),
    ("the motion to give unanimous consent NOT granted", "unanimous_consent", "failed"),
    ("the motion to give unanimous consent adopted and said resolution adopted", "unanimous_consent", "passed"),
    ("the motion to amend the resolution adopted", "amend", "passed"),
    ("the motion to amend the resolution lost", "amend", "failed"),
    ("the motion to substitute the resolution adopted", "substitute", "passed"),
    ("the substitute motion to refer the ordinance to the Committee of Whole adopted", "defer", "passed"),
    ("the motion to defer the resolution for two weeks adopted", "defer", "passed"),
    ("the motion to delay the resolution adopted", "defer", "passed"),
    ("the motion to refer the resolution to committee NOT adopted", "defer", "failed"),
    ("the motion to table the resolution adopted", "defer", "passed"),
    ("the motion to continue the public hearing adopted", "defer", "passed"),
    ("the motion to hold the resolution over adopted", "defer", "passed"),
    ("the motion to carry the resolution over adopted", "defer", "passed"),
    ("the motion to reconsider the ordinance adopted", "reconsider", "passed"),
    ("the motion to go into executive session adopted", "procedural", "passed"),
    ("the substitute motion adopted", "procedural", "passed"),
    ("the motion to approve the application NOT adopted and the above resolution adopted", "adoption", "passed"),
    ("the motion to approve the application adopted and said resolution NOT adopted", "adoption", "failed"),
    ("the motion to approve adopted and the ordinances adopted", "adoption", "passed"),
    ("the matter withdrawn", "unknown", None),
    ("the appeal denied", "unknown", "failed"),
    ("the item adopted", "unknown", "passed"),
    ("the readopted item", "unknown", None),
])
def test_the_role_and_the_result_are_the_declarations(declared, role, result):
    p = _one(declared)
    assert (p.declared_text, p.role, p.declared_result) == (declared, role, result)


def test_every_role_is_a_value_of_the_votes_table():
    from docket.analysis.vote_passage import ROLES

    migration = Path(__file__).parents[2] / "src" / "docket" / "migrations" / "053_vote_link_reasons.py"
    check = re.search(r"CHECK \(vote_role IN \(([^)]*)\)\)", migration.read_text())
    assert tuple(re.findall(r"'(\w+)'", check.group(1))) == ROLES


def test_a_unanimous_consent_motion_with_a_nay_fails_though_its_count_passes():
    text = (HEAD + _document() + CONSENT_MOTION + _tally(nays="Tyson")
            + _declared("the motion to give unanimous consent NOT granted") + AFTER)
    (vote,) = parse_minutes(text).votes
    (p,) = _read(text)
    assert (len(vote.ayes), len(vote.nays), vote.result) == (4, 1, "passed")
    assert (p.role, p.declared_result) == ("unanimous_consent", "failed")
    assert p.number == "100-16" and p.unit == 0
    assert "made a motion that unanimous consent be granted to adopt said resolution" in p.motion_text


def test_a_declaration_cut_by_a_page_stamp():
    text = (HEAD + _document() + MOVED + _tally()
            + ANNOUNCED + "declared the\nAPR 12, 2016 39\nresolution adopted.\n" + AFTER)
    (p,) = _read(text)
    assert (p.declared_text, p.role, p.declared_result) == ("the resolution adopted", "adoption", "passed")
    assert text[:p.declared_end].endswith("APR 12, 2016 39\nresolution adopted.")


def test_the_full_stop_of_a_number_does_not_end_the_declaration():
    p = _one("the motion to amend Resolution No. 12 adopted")
    assert (p.declared_text, p.role) == ("the motion to amend Resolution No. 12 adopted", "amend")
    p = _one("the motion to amend Resolution no. 12 NOT adopted")
    assert (p.declared_text, p.declared_result) == ("the motion to amend Resolution no. 12 NOT adopted", "failed")


def test_a_declaration_with_no_full_stop_ends_with_its_line():
    text = (HEAD + _document() + MOVED + _tally() + ANNOUNCED + "declared the\nresolution adopted\n"
            + "Councilmember Tate absented herself.\n" + _adoption("101-16"))
    first, second = _read(text)
    assert (first.declared_text, first.role, first.declared_result) == ("the resolution adopted", "adoption", "passed")
    assert text[:first.declared_end].endswith("declared the\nresolution adopted")
    assert second.span_start == first.declared_end
    # A line that ends with the result and goes on in small letters is not the end.
    text = (HEAD + _document() + MOVED + _tally() + ANNOUNCED + "declared the resolution adopted\n"
            + "as amended.\n" + AFTER)
    (p,) = _read(text)
    assert p.declared_text == "the resolution adopted as amended"
    # Nor is a line that ends with another word.
    text = (HEAD + _document() + MOVED + _tally() + ANNOUNCED + "declared the resolution adopted by\n"
            + "Reference and approved.\n" + AFTER)
    (p,) = _read(text)
    assert p.declared_text == "the resolution adopted by Reference and approved"


def test_a_declaration_of_more_than_300_characters_is_not_read():
    words = "the resolution " + "as amended and amended again " * 10 + "adopted"
    assert 300 < len(words) < 320
    text = HEAD + _document() + MOVED + _tally() + "The Presiding Officer declared " + words + ".\n" + AFTER
    (p,) = _read(text)
    assert (p.declared_text, p.role, p.declared_result) == (None, "unknown", None)
    shorter = "the resolution " + "as amended and amended again " * 9 + "adopted"
    text = HEAD + _document() + MOVED + _tally() + "The Presiding Officer declared " + shorter + ".\n" + AFTER
    (p,) = _read(text)
    assert (p.declared_text, p.role, p.declared_result) == (shorter, "adoption", "passed")


def test_a_tally_with_no_declaration_before_the_next_tally():
    text = (HEAD + _document() + CONSENT_MOTION + _tally() + SAID_MOTION + _tally()
            + _declared("said resolution adopted") + AFTER)
    votes = parse_minutes(text).votes
    first, second = _read(text)
    # The first is not given the declaration that follows the second's tally.
    assert (first.declared_text, first.declared_result, first.role) == (None, None, "unknown")
    assert first.declared_end == votes[0].block_end
    assert (first.opens_document, first.number, first.unit) == (True, "100-16", 0)
    assert second.span_start == votes[0].block_end
    assert second.text == SAID_MOTION + "the vote was as follows:\n"
    assert (second.declared_text, second.role, second.unit) == ("said resolution adopted", "adoption", 0)


def test_a_declaration_is_looked_for_in_the_400_characters_after_the_tally():
    filler = "Councilmember Hoyt spoke at length on the matter before the Council today.\n"
    near = HEAD + _document() + MOVED + _tally() + filler * 3 + _declared("the resolution adopted") + AFTER
    (p,) = _read(near)
    assert p.declared_text == "the resolution adopted"
    far = HEAD + _document() + MOVED + _tally() + filler * 6 + _declared("the resolution adopted") + AFTER
    (vote,) = parse_minutes(far).votes
    (p,) = _read(far)
    assert (p.declared_text, p.role, p.declared_result, p.declared_end) == (None, "unknown", None, vote.block_end)
    # Still its own unit, with its number: only what was not read says so.
    assert (p.number, p.unit) == ("100-16", 0)


def test_the_passage_begins_at_the_last_introduction_of_its_span():
    tabled = ("The following resolution was introduced by Councilmember Tyson:\nRESOLUTION NO. 99-16\n"
              "BE IT RESOLVED by the Council that the fee be waived.\n"
              "Councilmember Tyson made a motion which was seconded and adopted that the resolution be\n"
              "laid on the table.\n")
    text = HEAD + tabled + _adoption("100-16") + AFTER
    (p,) = _read(text)
    assert p.introductions == 2 and p.opens_document
    assert text[p.start:p.end] == p.text == _document("100-16") + MOVED + "the vote was as follows:\n"
    assert (p.heading_numbers, p.number) == (("100-16",), "100-16")
    assert p.span_start == 0


def test_the_words_of_an_introduction_inside_a_line_are_no_introduction():
    quoting = ("The Council heard that the following resolution was adopted in 2015 and that\n"
               "RESOLUTION NO. 7-15\nstands. The following resolution was cited by the Clerk as well.\n")
    text = HEAD + _adoption("100-16") + quoting + SAID_MOTION + _tally() + _declared("said resolution adopted")
    _first, second = _read(text)
    assert (second.opens_document, second.introductions, second.heading_numbers) == (False, 0, ())
    assert (second.number, second.caption, second.unit) == (None, None, 0)
    for words in ("The following ordinances were introduced:\n", "  The following resolutions were read:\n"):
        (p,) = _read(HEAD + words + MOVED + _tally() + _declared("the resolution adopted"))
        assert p.opens_document and p.text.startswith(words)
    (p,) = _read(HEAD + "The following persons appeared:\n" + MOVED + _tally() + _declared("the resolution adopted"))
    assert not p.opens_document and p.start == 0


def test_the_number_is_the_first_heading_and_not_a_quoted_one():
    quoted = ("The following ordinance was introduced by Councilmember Abbott:\n"
              "ORDINANCE NO. 16-9\nWHEREAS, the following resolution was adopted:\n"
              "RESOLUTION NO. 55-15\nBE IT RESOLVED that the codes be adopted by reference.\n")
    text = HEAD + quoted + MOVED + _tally() + _declared("the ordinance adopted") + AFTER
    (vote,) = parse_minutes(text).votes
    (p,) = _read(text)
    assert (p.heading_numbers, p.number) == (("16-9", "55-15"), "16-9")
    assert vote.resolution_number == "55-15"
    assert p.caption.startswith("ORDINANCE NO. 16-9 WHEREAS, the following resolution was adopted: RESOLUTION NO. 55-15")


def test_the_consent_agendas_vote_begins_at_its_first_introduction_and_has_no_number():
    block = ("The following resolutions and ordinances designated as Consent Agenda items were\n"
             "introduced by the Presiding Officer:\n"
             "RESOLUTION NO. 1-16\nBE IT RESOLVED that the first be done.\n"
             "The following ordinance was among them:\n"
             "ORDINANCE NO. 16-2\nBE IT ORDAINED that the second be done.\n"
             "The resolutions and ordinances introduced as consent agenda matters were read by the City\n"
             "Clerk, and unanimous consent having been previously granted, Councilmember Abbott moved\n"
             "their adoption which motion was seconded by Councilmember Hoyt, " + ROLL)
    text = HEAD + block + _tally() + _declared("said resolutions and ordinances adopted") + _adoption("100-16")
    block_vote, after = _read(text)
    assert (block_vote.role, block_vote.introductions) == ("consent_block", 2)
    assert text[block_vote.start:].startswith("The following resolutions and ordinances designated")
    assert block_vote.heading_numbers == ("1-16", "16-2")
    assert (block_vote.number, block_vote.caption, block_vote.unit) == (None, None, 0)
    assert "Councilmember Abbott moved their adoption" in block_vote.motion_text
    assert (after.number, after.unit) == ("100-16", 1)


def test_a_procedural_vote_between_the_two_votes_of_a_pair():
    session = ("Councilmember Tyson made a motion to go into executive session which motion was seconded\n"
               "by Councilmember Hoyt, " + ROLL)
    text = (HEAD + _document() + CONSENT_MOTION + _tally() + _declared(UC_RESOLUTION)
            + session + _tally() + _declared("the motion to go into executive session adopted")
            + SAID_MOTION + _tally() + _declared("said resolution adopted") + AFTER)
    consent, procedural, adoption = _read(text)
    assert [p.role for p in (consent, procedural, adoption)] == ["unanimous_consent", "procedural", "adoption"]
    assert [p.unit for p in (consent, procedural, adoption)] == [0, -1, 0]
    assert [p.opens_document for p in (consent, procedural, adoption)] == [True, False, False]
    assert (procedural.number, procedural.caption, procedural.heading_numbers) == (None, None, ())
    assert procedural.motion_text.startswith("Councilmember Tyson made a motion to go into executive session")


def test_a_procedural_vote_whose_passage_opens_a_document_has_no_unit_and_the_next_vote_reaches_it():
    recess = ("Councilmember Tyson made a motion to go into recess which motion was seconded by\n"
              "Councilmember Hoyt, " + ROLL)
    text = (HEAD + _adoption("90-16") + _document("100-16") + recess + _tally()
            + _declared("the motion to go into recess adopted")
            + SAID_MOTION + _tally() + _declared("said resolution adopted") + AFTER)
    _first, procedural, adoption = _read(text)
    assert (procedural.role, procedural.unit, procedural.opens_document) == ("procedural", -1, True)
    # The document's opening is in the procedural vote's passage, and the adoption names that vote.
    assert procedural.number == "100-16" and procedural.caption.startswith("RESOLUTION NO. 100-16")
    assert (adoption.opens_document, adoption.number, adoption.unit) == (False, None, 1)


def test_a_vote_with_no_document_before_it_has_no_unit():
    text = HEAD + SAID_MOTION + _tally() + _declared("said resolution adopted") + _adoption("100-16")
    first, second = _read(text)
    assert (first.role, first.opens_document, first.unit) == ("adoption", False, -1)
    assert (first.start, first.span_start, first.number, first.caption) == (0, 0, None, None)
    assert first.text == HEAD + SAID_MOTION + "the vote was as follows:\n"
    assert second.unit == 1


@pytest.mark.parametrize("stamp", [
    "AUG 24 2010 233", "234 AUG 24 2010", "APR 12, 2016 39", "SEPT. 13, 2016 5", "  OCT 25 2022 31  ",
    "JUNE 28, 2016",
])
def test_a_page_stamp_is_left_out_of_the_passage(stamp):
    body = ("The following resolution was introduced by Councilmember Abbott:\n"
            f"{stamp}\n"
            "RESOLUTION NO. 100-16\nBE IT RESOLVED that the Mayor be authorized to\n"
            f"{stamp}\n"
            "sign the agreement with Acme Paving Company.\n")
    text = HEAD + body + MOVED + _tally() + _declared("the resolution adopted") + AFTER
    (p,) = _read(text)
    assert stamp.strip() not in p.text
    assert p.text == body.replace(f"{stamp}\n", "") + MOVED + "the vote was as follows:\n"
    assert p.caption == ("RESOLUTION NO. 100-16 BE IT RESOLVED that the Mayor be authorized to sign the "
                         "agreement with Acme Paving Company.")
    assert text[p.start:].startswith("The following resolution") and text[p.end:].startswith("Ayes:")


@pytest.mark.parametrize("line", [
    "June 24, 2016", "DATE: JUNE 24, 2016", "On AUG 24 2010 233 persons appeared", "AUG 24 2010 233 and",
    "ROANOKE 24, 20161", "AB 24 2010",
])
def test_a_line_that_is_not_a_page_stamp_alone_stays(line):
    body = _document() + line + "\n"
    (p,) = _read(HEAD + body + MOVED + _tally() + _declared("the resolution adopted"))
    assert p.text == body + MOVED + "the vote was as follows:\n"


def test_a_page_stamp_at_the_start_of_a_span_and_before_the_introduction():
    text = (HEAD + _adoption("90-16") + "234 AUG 24 2010\n" + _document("100-16") + "AUG 24 2010 235\n"
            + MOVED + _tally() + _declared("the resolution adopted"))
    _first, second = _read(text)
    assert text[second.span_start:].startswith("\n234 AUG 24 2010\nThe following")
    assert text[second.start:].startswith("The following resolution was introduced")
    assert second.text == _document("100-16") + MOVED + "the vote was as follows:\n"


def test_the_caption_of_a_document_with_no_heading_begins_after_its_introduction_line():
    body = ("The following ordinance was introduced by Councilmember Abbott:\n"
            "An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year\n"
            "ending June 30, 2016. It was read.\nSection 2. More.\n")
    (p,) = _read(HEAD + body + MOVED + _tally() + _declared("the ordinance adopted"))
    assert (p.opens_document, p.number, p.heading_numbers) == (True, None, ())
    assert p.caption == "An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2016. It was read."


def test_the_caption_ends_at_the_first_full_stop_that_ends_a_line():
    body = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
            "BE IT RESOLVED as follows: Section 1. That Jeffrey V.\nHavercroft, of St. Cloud, be appointed.  \n"
            "Section 2. That this take effect at once.\n")
    (p,) = _read(HEAD + body + MOVED + _tally() + _declared("the resolution adopted"))
    assert p.caption == ("RESOLUTION NO. 100-16 BE IT RESOLVED as follows: Section 1. That Jeffrey V. "
                         "Havercroft, of St. Cloud, be appointed.")
    # With no such full stop the caption runs to the end of the passage.
    body = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
            "BE IT RESOLVED that the fee be waived\n")
    (p,) = _read(HEAD + body + ROLL + _tally() + _declared("the resolution adopted"))
    assert p.caption == "RESOLUTION NO. 100-16 BE IT RESOLVED that the fee be waived and upon the roll being called, the vote was as follows:"


def test_a_document_with_nothing_after_its_introduction_line_has_no_caption():
    (p,) = _read(HEAD + "The following resolution was picked up from the table:\n"
                 + "Ayes: Abbott, Austin, Hoyt\nNays: None\n" + _declared("the resolution adopted"))
    assert (p.opens_document, p.caption, p.number, p.unit) == (True, None, None, 0)


def test_the_caption_is_cut_at_400_characters():
    long = "WHEREAS, the City supports economic development within the City; and\n" * 12
    body = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
            + long + "BE IT RESOLVED that it be done.\n")
    (p,) = _read(HEAD + body + MOVED + _tally() + _declared("the resolution adopted"))
    assert len(p.caption) == 400
    assert p.caption == _single("RESOLUTION NO. 100-16\n" + long)[:400]
    # A space at the cut is dropped.
    long = "WHEREAS, the City supports strong development in the City; and\n" * 12
    body = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
            + long + "BE IT RESOLVED that it be done.\n")
    (p,) = _read(HEAD + body + MOVED + _tally() + _declared("the resolution adopted"))
    assert _single("RESOLUTION NO. 100-16\n" + long)[399] == " "
    assert p.caption == _single("RESOLUTION NO. 100-16\n" + long)[:399] and len(p.caption) == 399


def test_a_vote_with_no_motion_printed_has_none():
    (p,) = _read(HEAD + _document() + "and upon the roll being called " + _tally() + _declared("the resolution adopted"))
    assert p.motion_text is None
    assert (p.role, p.number) == ("adoption", "100-16")


def test_the_motion_is_the_last_one_of_the_passage():
    earlier = "Councilmember Tyson moved to suspend the rules. The motion was seconded and adopted.\n"
    (p,) = _read(HEAD + _document() + earlier + MOVED + _tally() + _declared("the resolution adopted"))
    assert p.motion_text == _single(MOVED + "the vote was as follows:")
    substitute = ("Councilmember Abbott moved its adoption which motion was seconded by Councilmember Hoyt. "
                  "Whereupon Councilmember Hoyt made a substitute motion to\nrefer the ordinance to committee, " + ROLL)
    (p,) = _read(HEAD + _document() + substitute + _tally() + _declared("the substitute motion to refer adopted"))
    assert p.motion_text == ("Whereupon Councilmember Hoyt made a substitute motion to refer the ordinance to "
                             "committee, and upon the roll being called, the vote was as follows:")
    upper = "WHEREUPON COUNCILMEMBER ABBOTT MOVED ITS ADOPTION, " + ROLL
    (p,) = _read(HEAD + _document() + upper + _tally() + _declared("the resolution adopted"))
    assert p.motion_text.startswith("WHEREUPON COUNCILMEMBER ABBOTT MOVED ITS ADOPTION")
    # `removed` is not `moved`.
    (p,) = _read(HEAD + _document() + "The item was removed from the table, " + ROLL + _tally()
                 + _declared("the resolution adopted"))
    assert p.motion_text is None


def test_the_motion_is_looked_for_in_the_last_1500_characters():
    schedule = "Fund 001 General Fund Appropriation 30,000.00\n" * 40          # 1,840 characters
    moved_first = "Whereupon Councilmember Hoyt made a motion to adopt the following Ordinance:\n"
    (p,) = _read(HEAD + _document() + moved_first + schedule + ROLL + _tally() + _declared("the ordinance adopted"))
    assert p.motion_text is None
    shorter = "Fund 001 General Fund Appropriation 30,000.00\n" * 20           # 920 characters
    (p,) = _read(HEAD + _document() + moved_first + shorter + ROLL + _tally() + _declared("the ordinance adopted"))
    assert p.motion_text == _single(moved_first + shorter + ROLL + "the vote was as follows:")[:600].rstrip()
    assert p.motion_text.startswith("Whereupon Councilmember Hoyt made a motion to adopt the following Ordinance: Fund 001")
    assert len(_single(moved_first + shorter + ROLL)) > 700


def test_a_motion_whose_sentence_is_longer_than_the_cut_begins_at_its_own_line():
    recital = "WHEREAS the City supports economic development within the City and its neighbors; and\n" * 9
    body = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
            + recital + "BE IT RESOLVED that it be done, and thereupon the Clerk having read it\n"
            "Councilmember Abbott moved its adoption which motion was seconded by Councilmember Hoyt, " + ROLL)
    (p,) = _read(HEAD + body + _tally() + _declared("the resolution adopted"))
    assert p.motion_text == ("Councilmember Abbott moved its adoption which motion was seconded by "
                             "Councilmember Hoyt, and upon the roll being called, the vote was as follows:")
