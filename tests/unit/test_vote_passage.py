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
    # One of them is printed `RESOLUTION NO. 1273-10_` and is read since M2 of plan
    # `birmingham-vote-linking-pilot-rematch`: 23 headings, where 22 were read before.
    assert len(passages[2].heading_numbers) == 23 and passages[2].number is None
    assert passages[2].heading_numbers[9:12] == ("1272-10", "1273-10", "1274-10")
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
    ("the motion to approve the application NOT adopted and the above resolution adopted", "adoption", "passed"),
    ("the motion to approve the application adopted and said resolution NOT adopted", "adoption", "failed"),
    ("the motion to approve adopted and the ordinances adopted", "adoption", "passed"),
])
def test_the_role_and_the_result_are_the_declarations(declared, role, result):
    p = _one(declared)
    assert (p.declared_text, p.role, p.declared_result) == (declared, role, result)


@pytest.mark.parametrize("declared, role, result", [
    ("the motion to go into executive session adopted", "procedural", "passed"),
    ("the substitute motion adopted", "procedural", "passed"),
    ("the matter withdrawn", "unknown", None),
    ("the appeal denied", "unknown", "failed"),
    ("the item adopted", "unknown", "passed"),
    ("the readopted item", "unknown", None),
])
def test_a_declaration_that_names_no_kind_of_motion_where_no_motion_is_printed(declared, role, result):
    # With a motion printed the role would be the motion's (plan
    # `birmingham-vote-linking-pilot-rematch`, M2); here none is.
    (p,) = _read(HEAD + _document() + ROLL + _tally() + _declared(declared) + AFTER)
    assert (p.motion_kind, p.declared_text, p.role, p.declared_result) == (None, declared, role, result)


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
    # Nothing was declared in words that were read; the role is the motion's (`moved its adoption`).
    assert (p.declared_text, p.role, p.declared_result) == (None, "adoption", None)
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
    # Its role is its motion's, `that unanimous consent be granted`.
    assert (first.declared_text, first.declared_result, first.role) == (None, None, "unanimous_consent")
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
    assert (p.declared_text, p.role, p.declared_result, p.declared_end) == (None, "adoption", None, vote.block_end)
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


# --- The mend, part one: the motion's kind, the role and the unit ---------------------
#
# Plan `birmingham-vote-linking-pilot-rematch`, M1. Eight more whole minutes texts of tuning
# meetings, the ones that hold the votes the operator ruled wrong for a vote tied to the
# nearest earlier, different document or for a role taken from the declaration when the
# motion was something else. Only the readings this milestone mends are asserted of them;
# the rest of each text waits on M2 of that plan (a role the declaration leaves `unknown`,
# an introduction the reader does not see yet). Clips 984, 992 and 1005 are copied for M2
# and only their hashes are checked here.

MEND_MINUTES = {
    "447": "134751e367cd0caaa1d866446a0205a896a3dc8051be20a78f677751263bf80c",
    "451": "042ab0bea6f40d82dfed1ce9efe60472463008df4e3cb53cd6c289678950c372",
    "467": "a803a46df32ce3f44c56a849c71b07fcf2d3352dd93d022efbb512566ed5b69b",
    "468": "bb2a71cbe217c20745f118d76d7063d4777a01bdb399ee45dec69f565265ff89",
    "470": "5314255c78186d63f5b39210e534fda6d89d2ad7d2bc5e2103067c7f682f1639",
    "944": "63c616ad677b7d689e27aa00dfe2491c68dbfd1c807a0b019543354c2a0e1cf4",
    "984": "cca82c165653694173baae65723dbee522a476adfb983241017f16780931f05a",
    "992": "90caf2d319f23d6d2e9c6ed3ed21c41f92f7b488bfd3dcf412d106730c7a24fe",
    "1005": "45176d8b5ced6175bd7d64f1f7271e10ff56a0f4739a762b8764cb2badacd0d6",
    "1010": "d8323c4f8844873bfc73f6b23f9d6ec8f09fbc5c7a5b29637523c9657385e5c2",
    "1579": "dcc52e30bbff10af6b7633b7e57d72f70134f4719dedf2c835e69ddc9a869e65",
}

# clip: {index: (opens a document, number, role, declared result, unit, the motion's kind)}.
MEND_READINGS = {
    # A motion to go into Executive Session after Resolution 859-10 and its two votes; the
    # clerk's declaration is the form `said resolution adopted`.
    "467": {3: (True, "859-10", "unanimous_consent", "passed", 3, "unanimous_consent"),
            4: (False, None, "adoption", "passed", 3, "adoption"),
            5: (False, None, "procedural", "passed", -1, "procedural")},
    # Under THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE, two motions that each name the
    # matter they refer, after Resolution 904-10 (16, 17).
    "468": {12: (True, "10-87", "defer", "failed", 12, "defer"),
            17: (False, None, "adoption", "passed", 16, "adoption"),
            18: (True, None, "defer", "passed", 18, "defer"),
            19: (True, None, "defer", "passed", 19, "defer")},
    # One ordinance, moved four times: to defer (lost), to amend (carried), to amend (lost),
    # to adopt. Each is declared `the ordinance adopted` or `the ordinance NOT adopted`.
    "1010": {4: (True, None, "defer", "failed", 4, "defer"),
             5: (False, None, "amend", "passed", 4, "amend"),
             6: (False, None, "amend", "failed", 4, "amend"),
             7: (False, None, "adoption", "passed", 4, "adoption"),
             8: (True, "2955-16", "adoption", "passed", 8, "adoption")},
    # Item No. 39 is adopted on a motion that names it (15), after Resolution 307-16 (14);
    # after Resolution 308-16 and its two votes (16, 17) it is amended (18), adopted as
    # amended (19) and refused unanimous consent (21).
    "944": {14: (True, "307-16", "adoption", "passed", 14, "adoption"),
            15: (True, None, "adoption", "passed", 15, "adoption"),
            17: (False, None, "adoption", "passed", 16, "adoption"),
            18: (False, None, "amend", "passed", 15, "amend"),
            19: (False, None, "adoption", "passed", 15, "adoption"),
            21: (False, None, "unanimous_consent", "failed", 15, "unanimous_consent")},
    # Under THE FOLLOWING MATTERS WERE DEFERRED, a motion that names the resolution deferred.
    "447": {5: (False, None, "adoption", "passed", 4, "adoption"),
            6: (True, None, "defer", "passed", 6, "defer")},
    # After an executive session, a motion for unanimous consent to consider a resolution it names.
    "451": {22: (True, "296-10", "adoption", "passed", 22, "adoption"),
            23: (True, None, "unanimous_consent", "failed", 23, "unanimous_consent")},
}


def _mend_fixture(clip: str) -> str:
    raw = (PILOT / f"minutes-{clip}.txt").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == MEND_MINUTES[clip]
    return raw.decode("utf-8")


def _six(p):
    return (p.opens_document, p.number, p.role, p.declared_result, p.unit, p.motion_kind)


@pytest.mark.parametrize("clip", sorted(MEND_READINGS))
def test_the_mended_readings_of_a_whole_minutes_text(clip):
    passages = _read(_mend_fixture(clip))
    assert {index: _six(passages[index]) for index in MEND_READINGS[clip]} == MEND_READINGS[clip]


# The minutes copied for the matcher's tests alone (plan `birmingham-vote-linking-fixes`, M2: clips 945,
# 993 and 1578; M3: clips 980, 1003, 949, 943, 937, 477, 971 and 1541; M4: the 24 meetings of the consent
# items the minutes dispose of otherwise; M8: clips 1440 and 714, tuning meetings of 2021 and 2013);
# `tests/unit/test_vote_item_match.py` checks their hashes and this file reads none of them.
MATCHER_MINUTES = {"945", "993", "1578", "980", "1003", "949", "943", "937", "477", "971", "1541",
                   "448", "449", "450", "456", "474", "479", "483", "485", "487", "950", "976", "987", "995", "997",
                   "1009", "1521", "1532", "1536", "1542", "1581", "1597", "1599", "1605", "1609", "1440", "714"}


def test_every_minutes_text_of_the_mend_is_the_one_copied():
    assert sorted(MEND_MINUTES) == sorted(
        path.name[len("minutes-"):-len(".txt")] for path in PILOT.glob("minutes-*.txt")
        if path.name[len("minutes-"):-len(".txt")] not in {*PILOT_MINUTES, *MATCHER_MINUTES})
    for clip in MEND_MINUTES:
        _mend_fixture(clip)
    # The unit and the motion of what M2 of the plan will give a role: the kind is read now.
    passages = _read(_mend_fixture("470"))
    assert [(passages[i].unit, passages[i].motion_kind) for i in (11, 13)] == [(10, "adoption"), (12, "adoption")]
    passages = _read(_mend_fixture("468"))
    assert (passages[13].unit, passages[13].motion_kind) == (12, "adoption")
    assert passages[13].motion_text == ("The Presiding Officer called for the vote on the original motion to adopt "
                                        "the ordinance and upon the roll being called, the vote was as follows:")
    passages = _read(_mend_fixture("944"))
    assert [(passages[i].unit, passages[i].motion_kind) for i in (6, 7, 8)] == [
        (6, "defer"), (6, "defer"), (6, "adoption")]


def test_a_vote_that_opens_its_own_matter_has_no_introduction_number_or_caption():
    text = _mend_fixture("468")
    refer = _read(text)[19]
    assert (refer.opens_document, refer.unit, refer.introductions) == (True, 19, 0)
    assert (refer.number, refer.caption, refer.heading_numbers) == (None, None, ())
    assert refer.start == refer.span_start
    assert _single(refer.text).startswith(
        "Councilmember Rafferty made a motion which was seconded by Councilmember Abbott, and adopted “An "
        "Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET”")
    assert "by appropriating $234,000.00 to Municipal Court" in _single(refer.text)


def test_the_three_first_minutes_texts_give_each_motion_its_kind():
    kinds = {clip: [p.motion_kind for p in _read(_fixture(clip))] for clip in PILOT_MINUTES}
    assert kinds["478"] == ["unanimous_consent", "adoption", "adoption", "adoption", "adoption",
                            "unanimous_consent", "adoption"]
    # The ordinance referred and then, on a motion `to adopt the following Ordinance:`, lost.
    assert kinds["985"] == ["adoption", "adoption", "adoption", "defer", "adoption", "adoption",
                            "unanimous_consent", "adoption"]
    # The last vote of clip 1602 has no motion printed.
    assert kinds["1602"][-1] is None and set(kinds["1602"][:-1]) == {"unanimous_consent", "adoption"}


def _motioned(motion: str, declared: str = "the resolution adopted"):
    """The reading of one vote on one document, moved in the words given."""
    (p,) = _read(HEAD + _document() + motion + ROLL + _tally() + _declared(declared) + AFTER)
    return p


SECONDED = " which motion was seconded by Councilmember Hoyt, "
READ = "The resolution was read by the City Clerk, whereupon Councilmember Abbott "


@pytest.mark.parametrize("words, kind", [
    ("moved its adoption", "adoption"),
    ("moved their adoption", "adoption"),
    ("moved the adoption of the resolution", "adoption"),
    ("made a motion that said resolution be adopted,", "adoption"),
    ("made a motion to adopt the resolution", "adoption"),
    ("MADE A MOTION TO ADOPT THE RESOLUTION", "adoption"),
    ("made a motion that unanimous consent be granted to adopt said resolution,", "unanimous_consent"),
    ("made a motion to amend the resolution", "amend"),
    ("made a motion to amended the resolution", "amend"),
    ("made a motion that the resolution be amended to read as first presented", "amend"),
    ("made a motion to defer the resolution for two weeks", "defer"),
    ("made a motion to delay the resolution", "defer"),
    ("made a substitute motion to refer the resolution to the Budget and Finance Committee", "defer"),
    ("made a motion to table the resolution", "defer"),
    ("made a motion to continue the public hearing", "defer"),
    ("made a motion to hold the resolution over", "defer"),
    ("made a motion to carry the resolution over", "defer"),
    ("made a motion that the resolution be deferred for two weeks", "defer"),
    ("made a motion that the resolution be delayed", "defer"),
    ("made a motion that the resolution be referred to the Public Safety Committee", "defer"),
    ("made a motion that the resolution be tabled", "defer"),
    ("made a motion that the hearing be continued", "defer"),
    ("made a motion that the resolution be held over", "defer"),
    ("made a motion that the resolution be carried over", "defer"),
    ("made a motion to reconsider the resolution", "reconsider"),
    ("made a motion that the resolution be reconsidered", "reconsider"),
    ("made a motion to override the Mayor’s Veto of the resolution", "reconsider"),
    ("made a motion to substitute the resolution", "substitute"),
    ("made a motion to go into Executive Session with the City Attorney", "procedural"),
    ("made a motion that the Council enter executive session", "procedural"),
    ("made a motion to go into a work session", "procedural"),
    ("made a motion to recess", "procedural"),
    ("made a motion to adjourn", "procedural"),
    ("made a motion to suspend the rules", "procedural"),
    ("made a motion to approve the application", None),
    ("made a motion to readopt the resolution", None),
    ("made a motion that the resolution not be unadopted", None),
    # The kind whose words stand first is the motion's.
    ("made a motion to defer the motion to amend the resolution", "defer"),
    ("made a motion to amend the resolution and to defer it", "amend"),
    ("made a motion to adopt the resolution and to go into executive session", "adoption"),
    # `unanimous consent having been granted` is not a motion for it.
    ("made a motion, unanimous consent having been previously granted, to adopt the resolution", "adoption"),
    ("made a motion to reconsider the vote to adopt the resolution", "reconsider"),
    ("made a motion to substitute the resolution and adopt it, and that it be adopted", "substitute"),
    ("made a motion to recess and then to reconsider the resolution", "procedural"),
    # A title's own words, in quotation marks, are not the motion's.
    ("made a motion that “An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” and to amend\nTitle 2 of the "
     "General Code” be deferred for two weeks", "defer"),
    ("made a motion that \"An Ordinance to amend Title 2 of the General Code\" be deferred", "defer"),
    ("made a motion to adopt “A Resolution to refer the fee schedule to the Mayor”", "adoption"),
])
def test_the_kind_of_a_motion(words, kind):
    p = _motioned(READ + words + SECONDED)
    assert p.motion_kind == kind
    # Declared `the resolution adopted`, the role is the motion's when it has another kind.
    assert (p.role, p.declared_result) == (kind or "adoption", "passed")
    # A procedural vote has no unit, though its passage opens the document.
    assert (p.opens_document, p.number, p.unit) == (True, "100-16", -1 if kind == "procedural" else 0)


def test_a_vote_with_no_motion_printed_has_no_kind():
    (p,) = _read(HEAD + _document() + "and upon the roll being called " + _tally() + _declared("the resolution adopted"))
    assert (p.motion_kind, p.role) == (None, "adoption")


def test_the_kind_is_the_last_motions():
    p = _motioned("The ordinance was read by the City Clerk, whereupon Councilmember Abbott moved its adoption which "
                  "motion was seconded by Councilmember Parker. Whereupon Councilmember Scales made a substitute "
                  "motion to refer the ordinance to the Budget and Finance Committee" + SECONDED,
                  declared="the ordinance NOT adopted")
    assert (p.motion_kind, p.role, p.declared_result) == ("defer", "defer", "failed")
    p = _motioned("Councilmember Tyson made a motion to defer the resolution, which was seconded and lost. "
                  + READ + "moved its adoption" + SECONDED)
    assert (p.motion_kind, p.role) == ("adoption", "adoption")


def test_the_presiding_officers_call_for_the_vote_is_a_motion():
    called = ("Councilmember Tyson moved to amend the resolution, and the motion was withdrawn.\n"
              "The Presiding Officer called for the vote on the original motion to adopt the resolution ")
    p = _motioned(called)
    assert (p.motion_kind, p.role) == ("adoption", "adoption")
    assert p.motion_text == ("The Presiding Officer called for the vote on the original motion to adopt the "
                             "resolution and upon the roll being called, the vote was as follows:")
    p = _motioned("The Presiding Officer called\nfor the vote\non the motion to refer the resolution ")
    assert (p.motion_kind, p.role) == ("defer", "defer")


@pytest.mark.parametrize("opening", [
    "to adopt the resolution as amended as follows:",
    "to adopt the resolution AS AMENDED  as\nfollows :",
    "to adopt the following Resolution:",
    "to adopt the following ordinance:",
])
def test_a_document_printed_after_the_motion_is_no_part_of_it(opening):
    printed = ("RESOLUTION NO. 101-16\n"
               "WHEREAS, Councilmember Tyson moved to amend the schedule and the fee was to be deferred; and\n"
               "BE IT RESOLVED that the hearing be continued and the rules be suspended.\n")
    p = _motioned("Whereupon Councilmember Abbott made a motion which was seconded by Councilmember Hoyt\n"
                  + opening + "\n" + printed)
    assert (p.motion_kind, p.role, p.declared_result) == ("adoption", "adoption", "passed")
    # Without those words the document's own `moved to amend` would be the last motion.
    p = _motioned("Whereupon Councilmember Abbott made a motion which was seconded by Councilmember Hoyt\n"
                  "to adopt the resolution as amended, to wit:\n" + printed)
    assert (p.motion_kind, p.role) == ("amend", "amend")


def test_the_words_before_a_printed_document_hold_the_motion_or_there_is_none():
    # The first such words of the passage are the limit, and the last motion before them is the motion.
    body = ("Councilmember Tyson moved to defer the resolution, which was lost. Whereupon Councilmember\n"
            "Abbott made a motion to adopt the following resolution:\nRESOLUTION NO. 101-16\n"
            "BE IT RESOLVED that Councilmember Hoyt moved to adjourn and that the Council adopt the following\n"
            "ordinance: none. Councilmember Hoyt moved to recess.\n")
    p = _motioned(body)
    assert p.motion_kind == "adoption"
    # With no motion before them there is no clause, though the document after them says `moved`.
    p = _motioned("The Clerk read the following resolution:\nRESOLUTION NO. 101-16\nIt was moved to adjourn.\n")
    assert (p.motion_kind, p.role) == (None, "adoption")


@pytest.mark.parametrize("motion, declared, kind, role, result", [
    # The declaration reads as an adoption and the motion was another: the motion's role, the declaration's result.
    ("made a motion to amend the resolution", "the resolution NOT adopted", "amend", "amend", "failed"),
    ("made a motion to amend the resolution", "said resolution adopted", "amend", "amend", "passed"),
    ("made a motion to defer the resolution", "the resolution lost", "defer", "defer", "failed"),
    ("made a motion to go into Executive Session", "said resolution adopted", "procedural", "procedural", "passed"),
    ("made a motion that unanimous consent be granted to adopt said resolution,", "the resolution adopted",
     "unanimous_consent", "unanimous_consent", "passed"),
    # A declaration that names its own motion stands.
    ("made a motion to defer the resolution", "the motion to amend the resolution adopted", "defer", "amend", "passed"),
    ("made a motion to amend the resolution", "the motion to give unanimous consent NOT granted",
     "amend", "unanimous_consent", "failed"),
    ("made a motion to adopt the resolution", "the motion to refer the resolution to committee adopted",
     "adoption", "defer", "passed"),
    # The denial form: the declaration speaks of the application, and the vote decided the document.
    ("made a motion to approve the application", "the motion to approve the application NOT adopted and the "
     "above resolution adopted", None, "adoption", "passed"),
    ("made a substitute motion to refer the application to the Public Safety Committee",
     "the substitute motion to refer the application NOT adopted and the above resolution adopted",
     "defer", "adoption", "passed"),
    ("made a motion to table the application", "the motion to table the Application adopted and said resolution "
     "NOT adopted", "defer", "adoption", "failed"),
    # Without that word the document's clause is an adoption like any other, and the motion's kind is the role.
    ("made a motion to table the request", "the motion to table the request NOT adopted and the above "
     "resolution adopted", "defer", "defer", "passed"),
])
def test_the_role_is_the_motions_where_the_declaration_says_only_adopted(motion, declared, kind, role, result):
    p = _motioned(READ + motion + SECONDED, declared=declared)
    assert (p.motion_kind, p.role, p.declared_result, p.declared_text) == (kind, role, result, declared)


def test_the_consent_agendas_vote_keeps_its_role_whatever_its_motion():
    block = ("The following resolutions and ordinances designated as Consent Agenda items were\n"
             "introduced by the Presiding Officer:\n"
             "RESOLUTION NO. 1-16\nBE IT RESOLVED that the first be done.\n"
             "The resolutions and ordinances introduced as consent agenda matters were read by the City\n"
             "Clerk, and unanimous consent having been previously granted, Councilmember Abbott moved\n"
             "their adoption which motion was seconded by Councilmember Hoyt, " + ROLL)
    (p,) = _read(HEAD + block + _tally() + _declared("said resolutions and ordinances adopted"))
    assert (p.role, p.motion_kind, p.declared_result, p.unit) == ("consent_block", "adoption", "passed", 0)


def test_a_failed_motion_to_amend_and_then_the_adoption_are_one_unit():
    amend = (READ + "made a motion to amend the resolution to strike the second paragraph" + SECONDED + ROLL)
    adopt = ("Whereupon Councilmember Hoyt made a motion to adopt the resolution which was seconded by\n"
             "Councilmember Abbott, " + ROLL)
    text = (HEAD + _document() + amend + _tally("Abbott", "Austin, Hoyt, Parker") + _declared("the resolution NOT adopted")
            + adopt + _tally() + _declared("the resolution adopted") + AFTER)
    first, second = _read(text)
    assert _six(first) == (True, "100-16", "amend", "failed", 0, "amend")
    assert _six(second) == (False, None, "adoption", "passed", 0, "adoption")


EXECUTIVE = ("Councilmember Tyson made a motion to go into Executive Session with the City Attorney to discuss a\n"
             "matter with legal implications which motion was seconded by Councilmember Hoyt ")


def test_a_motion_to_go_into_executive_session_after_a_resolution_is_tied_to_nothing():
    amend = "Whereupon Councilmember Abbott made a motion to amend the resolution" + SECONDED + ROLL
    text = (HEAD + _document() + CONSENT_MOTION + _tally() + _declared(UC_RESOLUTION)
            + SAID_MOTION + _tally() + _declared("said resolution adopted")
            + EXECUTIVE + ROLL + _tally() + _declared("said resolution adopted")
            + amend + _tally() + _declared("the motion to amend the resolution adopted") + AFTER)
    consent, adoption, session, after = _read(text)
    assert _six(consent) == (True, "100-16", "unanimous_consent", "passed", 0, "unanimous_consent")
    assert _six(adoption) == (False, None, "adoption", "passed", 0, "adoption")
    # Declared in the clerk's form for the resolution before it; the motion says what it was.
    assert _six(session) == (False, None, "procedural", "passed", -1, "procedural")
    assert (session.caption, session.heading_numbers, session.declared_text) == (None, (), "said resolution adopted")
    # And the next motion that names nothing still reaches the resolution, not the session.
    assert _six(after) == (False, None, "amend", "passed", 0, "amend")


BUDGET = ("“An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2016,\n"
          "by appropriating $234,000.00 to Municipal Court, Professional Services”")
REFERRED = "the motion to refer the ordinance to the Budget and Finance Committee adopted"


def test_a_floor_motion_that_names_a_matter_no_earlier_vote_holds_opens_its_own():
    refer = ("THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:\n"
             "Councilmember Abbott made a motion which was seconded by Councilmember Hoyt, that\n"
             + BUDGET + " be referred to the Budget and Finance Committee " + ROLL)
    said = "Whereupon Councilmember Abbott made a motion that said ordinance be adopted," + SECONDED + ROLL
    text = (HEAD + _adoption("100-16") + refer + _tally() + _declared(REFERRED)
            + said + _tally() + _declared("said ordinance adopted") + AFTER)
    first, floor, after = _read(text)
    assert _six(first) == (True, "100-16", "adoption", "passed", 0, "adoption")
    assert _six(floor) == (True, None, "defer", "passed", 1, "defer")
    assert (floor.introductions, floor.caption, floor.heading_numbers) == (0, None, ())
    assert floor.start == floor.span_start == first.declared_end
    assert floor.text.lstrip().startswith("THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:")
    # The matter it opened is the current one: a motion that names nothing reaches it.
    assert _six(after) == (False, None, "adoption", "passed", 1, "adoption")


MASTERS = ("“A Resolution authorizing the Council President to sign the contract of Masters Solutions LLC and\n"
           "the “Lobbyist Registration” document.”")


def _item_39() -> str:
    adopt = ("Councilmember Lundy made a motion which motion was seconded by Councilmember Scales, to adopt\n"
             + MASTERS + " " + ROLL)
    return adopt + _tally() + _declared("the resolution adopted")


def test_a_motion_that_names_a_matter_an_earlier_vote_holds_is_of_that_votes_unit():
    amend = ("Councilmember Austin made a motion which was seconded by Councilmember Hoyt to amend\n"
             "“A Resolution authorizing the Council President to sign the contract of Masters Solutions LLC and\n"
             "the “Lobbyist Registration” document” by striking its mention of a resolution honoring the\n"
             "Birmingham Barons baseball club of 2016 " + ROLL)
    again = "Councilmember Lundy made a motion to adopt the resolution as amended" + SECONDED + ROLL
    text = (HEAD + _item_39() + _adoption("100-16") + _adoption("101-16")
            + amend + _tally() + _declared("the resolution adopted")
            + again + _tally() + _declared("the resolution adopted as amended") + AFTER)
    named, one, two, amended, adopted = _read(text)
    assert _six(named) == (True, None, "adoption", "passed", 0, "adoption")
    assert [p.unit for p in (one, two)] == [1, 2]
    # Across the two resolutions between, to the vote whose passage holds the title; of the two titles
    # the motion names, the first is the matter moved.
    assert _six(amended) == (False, None, "amend", "passed", 0, "amend")
    # And the matter named is the current one from then on.
    assert _six(adopted) == (False, None, "adoption", "passed", 0, "adoption")


def test_a_title_named_before_the_motion_serves_when_the_motion_names_none():
    reconsidered = ("Councilmember Austin made a motion which was seconded by Councilmember Lundy and adopted to\n"
                    "reconsider Item No. 39 " + MASTERS + "\n"
                    "Councilmember Austin made a motion which was seconded by Councilmember Hoyt to amend the item\n"
                    "changing it from a resolution to an ordinance. " + ROLL)
    text = (HEAD + _item_39() + _adoption("100-16")
            + reconsidered + _tally() + _declared("the resolution adopted") + AFTER)
    named, _between, amended = _read(text)
    assert named.unit == 0
    # `a resolution to an ordinance` is too short to be a title; the item is named in the sentence before.
    assert _six(amended) == (False, None, "amend", "passed", 0, "amend")
    # Of two titles before the motion the last is the one meant.
    two = ("Councilmember Tyson presented a resolution honoring the Birmingham Barons baseball club of 2016.\n"
           + reconsidered)
    text = (HEAD + _item_39() + _adoption("100-16") + two + _tally() + _declared("the resolution adopted") + AFTER)
    assert _read(text)[2].unit == 0
    # And a title the motion itself names comes before any the sentences before it name.
    own = ("Councilmember Austin made a motion which was seconded and adopted to reconsider Item No. 39\n"
           + MASTERS + "\nCouncilmember Tyson made a motion to adopt a resolution honoring the Birmingham "
           "Barons baseball club of 2016" + SECONDED + ROLL)
    text = (HEAD + _item_39() + _adoption("100-16") + own + _tally() + _declared("the resolution adopted") + AFTER)
    assert _six(_read(text)[2]) == (True, None, "adoption", "passed", 2, "adoption")


HIGHWAY = "relative to the Highway 280 Overpass Project"


@pytest.mark.parametrize("motion", [
    "made a motion that “A Resolution " + HIGHWAY + "” be sent to the Mayor",
    "made a motion that “A Resolution " + HIGHWAY + "”, be sent to the Mayor",
    "made a motion that unanimous consent be granted to consider a resolution " + HIGHWAY + ", which motion was "
    "seconded by Councilmember Austin",
    "made a motion to defer a resolution " + HIGHWAY + " which motion was seconded by Councilmember Austin",
    "made a motion to defer a resolution " + HIGHWAY + ", and upon the roll being called",
    "made a motion to defer a resolution " + HIGHWAY + " and upon the roll being called",
    "made a motion to defer a resolution " + HIGHWAY + " upon the roll being called",
    "made a motion that a resolution " + HIGHWAY + " be referred to the Transportation Committee",
    "made a motion that a resolution " + HIGHWAY + " be deferred for two weeks",
    "made a motion that a resolution " + HIGHWAY + " be amended to name the contractor",
    "made a motion that a resolution " + HIGHWAY + " be adopted",
    "made a motion that a resolution " + HIGHWAY + " be reconsidered",
    "made a motion to defer AN ORDINANCE RELATIVE TO THE HIGHWAY 280 OVERPASS PROJECT, which motion was seconded",
])
def test_where_a_title_ends(motion):
    first = ("Councilmember Lundy made a motion to adopt “A Resolution " + HIGHWAY + ".”" + SECONDED + ROLL
             + _tally() + _declared("the resolution adopted"))
    text = (HEAD + first + _adoption("100-16") + "Councilmember Abbott " + motion + " the vote was as follows:\n"
            "Ayes: Abbott, Austin, Hoyt, Parker\nNays: None\n" + _declared("the motion adopted") + AFTER)
    opened, _between, named = _read(text)
    assert (opened.opens_document, opened.unit) == (True, 0)
    assert (named.opens_document, named.unit) == (False, 0)


@pytest.mark.parametrize("words", [
    # Fewer than 20 letters and digits are no title.
    "made a motion to defer a resolution on the fee schedule",
    "made a motion that “A Resolution of thanks to them” be deferred",
    # `a resolution be`, `as`, `was`, `is`: the words after are the sentence's, not a title's.
    "made a motion that a resolution be prepared honoring the Birmingham Barons baseball club and that it be deferred",
    "made a motion to defer the item, a resolution as presented by the Budget and Finance Committee today",
    "made a motion to defer the item since a resolution was presented by the Budget and Finance Committee",
    "made a motion to defer the item since a resolution is needed from the Budget and Finance Committee",
    # `said resolution` and `the resolution` name nothing.
    "made a motion to defer said resolution for the Budget and Finance Committee to consider it again",
])
def test_a_motion_that_names_no_title_is_of_the_current_matter(words):
    motion = "Councilmember Abbott " + words + SECONDED + ROLL
    text = HEAD + _adoption("100-16") + motion + _tally() + _declared("the motion to defer the resolution adopted")
    _first, deferred = _read(text)
    assert _six(deferred) == (False, None, "defer", "passed", 0, "defer")


def test_a_title_of_fewer_than_20_letters_and_digits_is_none():
    def motioned(title: str):
        motion = "Councilmember Abbott made a motion to defer a resolution " + title + SECONDED + ROLL
        text = HEAD + _adoption("100-16") + motion + _tally() + _declared("the motion to defer the resolution adopted")
        return _read(text)[1]

    assert len(re.sub(r"[^a-z0-9]", "", "on fees for parking lots")) == 20
    assert (motioned("on fees for parking lots").opens_document, motioned("on fees for parking lots").unit) == (True, 1)
    assert (motioned("on fees for parking lot").opens_document, motioned("on fees for parking lot").unit) == (False, 0)


def test_of_two_earlier_votes_that_hold_a_title_the_nearer_is_taken():
    first = ("Councilmember Lundy made a motion to adopt “A Resolution " + HIGHWAY + ".” " + ROLL
             + _tally() + _declared("the resolution adopted"))
    rescind = ("Councilmember Tyson made a motion to adopt a resolution rescinding the earlier resolution "
               + HIGHWAY + SECONDED + ROLL + _tally() + _declared("the resolution adopted"))
    named = "Councilmember Abbott made a motion to defer a resolution " + HIGHWAY + SECONDED + ROLL
    text = HEAD + first + rescind + _adoption("100-16") + named + _tally() + _declared(
        "the motion to defer the resolution adopted")
    opened, rescinded, _between, deferred = _read(text)
    assert [(p.opens_document, p.unit) for p in (opened, rescinded)] == [(True, 0), (True, 1)]
    assert (deferred.opens_document, deferred.unit) == (False, 1)


def test_the_digits_of_a_title_are_part_of_its_key():
    first = ("Councilmember Lundy made a motion to adopt “A Resolution " + HIGHWAY + ".”" + SECONDED + ROLL
             + _tally() + _declared("the resolution adopted"))
    named = ("Councilmember Abbott made a motion to defer a resolution relative to the Highway 31 Overpass Project"
             + SECONDED + ROLL)
    text = HEAD + first + named + _tally() + _declared("the motion to defer the resolution adopted")
    _opened, other = _read(text)
    assert (other.opens_document, other.unit) == (True, 1)


def test_a_title_is_known_by_its_first_60_letters_and_digits():
    title = "authorizing the Mayor to execute an agreement with Acme Paving Company of Birmingham for the paving of "

    def letters(words: str) -> str:
        return re.sub(r"[^a-z0-9]", "", words.lower())

    cut = next(at for at in range(len(title)) if len(letters(title[:at])) == 60)
    assert title[:cut].endswith("Paving Company") and title[cut:].startswith(" of Birmingham")
    first = ("Councilmember Lundy made a motion to adopt “A Resolution " + title + "First Avenue North.” " + ROLL
             + _tally() + _declared("the resolution adopted"))

    def then(named: str) -> str:
        motion = "Councilmember Abbott made a motion to reconsider “A Resolution " + named + "” " + ROLL
        return HEAD + first + _adoption("100-16") + motion + _tally() + _declared("the motion to reconsider adopted")

    # The same 60 and other words from the 61st on: the same matter.
    assert _read(then(title + "Second Avenue South"))[2].unit == 0
    assert _read(then(title[:cut] + " in Hoover for the sewers"))[2].unit == 0
    # A difference at the 60th: another matter, which the vote opens.
    other = _read(then(title[:cut - 1] + "r" + title[cut:] + "First Avenue North"))[2]
    assert (other.opens_document, other.unit) == (True, 2)
    # Capitals, spaces, line ends and punctuation are not letters or digits.
    assert _read(then(title.upper().replace(" ", "\n") + "FIRST AVENUE"))[2].unit == 0
    assert _read(then(title.replace(" to ", ", to: ")))[2].unit == 0


def test_a_named_number_is_of_the_vote_whose_headings_hold_it():
    amend = ("Councilmember Abbott made a motion to amend Resolution No. 100-16 by striking its last line"
             + SECONDED + ROLL)
    text = (HEAD + _adoption("100-16") + _adoption("101-16")
            + amend + _tally() + _declared("the motion to amend the resolution adopted") + AFTER)
    first, second, amended = _read(text)
    assert [first.unit, second.unit] == [0, 1]
    assert _six(amended) == (False, None, "amend", "passed", 0, "amend")
    # `ORDINANCE NO.` in capitals, a line end inside, and a number with a letter.
    amend = "Councilmember Abbott made a motion to amend ORDINANCE\nNO. 2065-G" + SECONDED + ROLL
    text = (HEAD + _adoption("2065-G") + _adoption("101-16")
            + amend + _tally() + _declared("the motion to amend the ordinance adopted") + AFTER)
    assert _read(text)[2].unit == 0
    # A number no earlier vote's headings hold: the vote opens its own matter, under the number named.
    amend = ("Councilmember Abbott made a motion to amend Resolution No. 55-15 by striking its last line"
             + SECONDED + ROLL)
    text = (HEAD + _adoption("100-16") + _adoption("101-16")
            + amend + _tally() + _declared("the motion to amend the resolution adopted") + AFTER)
    alone = _read(text)[2]
    assert _six(alone) == (True, "55-15", "amend", "passed", 2, "amend")
    assert alone.heading_numbers == ("55-15",)
    # A number in the words before the motion, or cited in a document, names nothing.
    cited = ("Resolution No. 100-16 was discussed. Councilmember Abbott made a motion to amend the resolution"
             + SECONDED + ROLL)
    text = (HEAD + _adoption("100-16") + _adoption("101-16")
            + cited + _tally() + _declared("the motion to amend the resolution adopted") + AFTER)
    assert _read(text)[2].unit == 1


def test_the_consent_agendas_vote_holds_no_named_matter():
    block = ("The following resolutions and ordinances designated as Consent Agenda items were\n"
             "introduced by the Presiding Officer:\n"
             "RESOLUTION NO. 1-16\nBE IT RESOLVED that a resolution " + HIGHWAY + " be prepared.\n"
             "The resolutions and ordinances introduced as consent agenda matters were read by the City\n"
             "Clerk, and unanimous consent having been previously granted, Councilmember Abbott moved\n"
             "their adoption which motion was seconded by Councilmember Hoyt, " + ROLL)
    named = "Councilmember Abbott made a motion to defer a resolution " + HIGHWAY + SECONDED + ROLL
    numbered = "Councilmember Abbott made a motion to amend Resolution No. 1-16" + SECONDED + ROLL
    text = (HEAD + block + _tally() + _declared("said resolutions and ordinances adopted")
            + named + _tally() + _declared("the motion to defer the resolution adopted")
            + numbered + _tally() + _declared("the motion to amend the resolution adopted"))
    consent, deferred, amended = _read(text)
    assert (consent.role, consent.heading_numbers) == ("consent_block", ("1-16",))
    assert (deferred.opens_document, deferred.unit) == (True, 1)
    assert (amended.opens_document, amended.unit) == (True, 2)


def test_nothing_is_tied_through_a_procedural_vote():
    first = ("Councilmember Lundy made a motion to adopt “A Resolution " + HIGHWAY + ".” " + ROLL
             + _tally() + _declared("the resolution adopted"))
    session = ("Councilmember Tyson made a motion to go into executive session to discuss a resolution "
               + HIGHWAY + SECONDED + ROLL)
    named = "Councilmember Abbott made a motion to defer a resolution " + HIGHWAY + SECONDED + ROLL
    text = (HEAD + first + _adoption("100-16")
            + session + _tally() + _declared("the motion to go into executive session adopted")
            + named + _tally() + _declared("the motion to defer the resolution adopted"))
    opened, _between, procedural, deferred = _read(text)
    assert (procedural.role, procedural.unit, procedural.opens_document) == ("procedural", -1, False)
    assert (deferred.opens_document, deferred.unit) == (False, 0)


def test_a_document_opened_in_a_procedural_votes_passage_is_reached_by_its_number():
    recess = ("Councilmember Tyson made a motion to go into recess which motion was seconded by\n"
              "Councilmember Hoyt, " + ROLL)
    amend = "Councilmember Abbott made a motion to amend Resolution No. 100-16" + SECONDED + ROLL
    text = (HEAD + _adoption("90-16") + _document("100-16") + recess + _tally()
            + _declared("the motion to go into recess adopted") + _adoption("101-16")
            + amend + _tally() + _declared("the motion to amend the resolution adopted") + AFTER)
    _first, procedural, _between, amended = _read(text)
    assert (procedural.role, procedural.unit, procedural.number) == ("procedural", -1, "100-16")
    assert (amended.opens_document, amended.unit) == (False, 1)


def test_a_vote_with_no_motion_printed_is_of_the_current_matter():
    quoting = "The Clerk read a resolution honoring the Birmingham Barons baseball club of 2016 and its manager.\n"
    text = (HEAD + _adoption("100-16") + quoting + "and upon the roll being called " + _tally()
            + _declared("the resolution adopted"))
    _first, second = _read(text)
    assert _six(second) == (False, None, "adoption", "passed", 0, None)


# --- The mend, the other kinds (plan `birmingham-vote-linking-pilot-rematch`, M2) --------
#
# A role the motion states where the declaration gives none; a motion to reconsider, and
# one to override a veto; `The following Resolution was introduced` and `The following item
# was picked up from the table:`; a heading number with an underscore after it; the number
# printed after `as amended as follows:`.

# clip: each vote in order: (opens a document, number, role, declared result, unit).
WHOLE_READINGS = {
    "944": [
        (True, None, "consent_block", "passed", 0),
        (True, "303-16", "adoption", "passed", 1),
        (True, None, "unanimous_consent", "passed", 2),
        (False, None, "adoption", "passed", 2),
        (True, "16-29", "adoption", "failed", 4),
        (True, "16-30", "adoption", "passed", 5),
        # Ordinance 16-31: a motion to refer and a motion to defer, each declared `the motion not
        # adopted`, and the motion to adopt, declared `the motion adopted`.
        (True, "16-31", "defer", "failed", 6),
        (False, None, "defer", "failed", 6),
        (False, None, "adoption", "passed", 6),
        # Two resolutions printed with no number, amended, and adopted `as amended as follows:`.
        (True, None, "amend", "passed", 9),
        (False, "304-16", "adoption", "passed", 9),
        (True, None, "amend", "passed", 11),
        (False, "305-16", "adoption", "passed", 11),
        (True, "306-16", "adoption", "passed", 13),
        (True, "307-16", "adoption", "passed", 14),
        (True, None, "adoption", "passed", 15),
        (True, "308-16", "unanimous_consent", "passed", 16),
        (False, None, "adoption", "passed", 16),
        (False, None, "amend", "passed", 15),
        (False, None, "adoption", "passed", 15),
        # `adopted to reconsider Item No. 39`, declared `the motion to be reconsider adopted`.
        (False, None, "reconsider", "passed", 15),
        (False, None, "unanimous_consent", "failed", 15),
    ],
    "468": [
        (True, None, "consent_block", "passed", 0),
        (True, "896-10", "adoption", "passed", 1),
        (True, "897-10", "adoption", "passed", 2),
        (True, "898-10", "adoption", "passed", 3),
        (True, "10-86", "unanimous_consent", "passed", 4),
        (False, None, "adoption", "passed", 4),
        (True, "899-10", "adoption", "passed", 6),
        (True, "900-10", "adoption", "passed", 7),
        (True, "901-10", "unanimous_consent", "passed", 8),
        (False, None, "adoption", "passed", 8),
        (True, "902-10", "unanimous_consent", "passed", 10),
        (False, None, "adoption", "passed", 10),
        (True, "10-87", "defer", "failed", 12),
        # `called for the vote on the original motion to adopt the ordinance`, declared `the
        # original motion to approve the ordinance adopted`.
        (False, None, "adoption", "passed", 12),
        (True, "903-10", "unanimous_consent", "passed", 14),
        (False, None, "adoption", "passed", 14),
        (True, "904-10", "unanimous_consent", "passed", 16),
        (False, None, "adoption", "passed", 16),
        (True, None, "defer", "passed", 18),
        (True, None, "defer", "passed", 19),
    ],
    "1010": [
        (True, None, "consent_block", "passed", 0),
        (True, "2954-16", "adoption", "passed", 1),
        (True, "16-236", "unanimous_consent", "passed", 2),
        (False, None, "adoption", "passed", 2),
        (True, None, "defer", "failed", 4),
        (False, None, "amend", "passed", 4),
        (False, None, "amend", "failed", 4),
        (False, None, "adoption", "passed", 4),
        (True, "2955-16", "adoption", "passed", 8),
        (True, "2956-16", "adoption", "passed", 9),
        (True, "2957-16", "adoption", "passed", 10),
    ],
    "470": [
        (True, "979-10", "unanimous_consent", "passed", 0),
        (False, None, "adoption", "passed", 0),
        (True, None, "consent_block", "passed", 2),
        (True, "990-10", "unanimous_consent", "passed", 3),
        (False, None, "adoption", "passed", 3),
        (True, "10-92", "unanimous_consent", "passed", 5),
        (False, None, "adoption", "passed", 5),
        (True, "991-10", "adoption", "passed", 7),
        (True, "992-10", "adoption", "passed", 8),
        # The heading is printed `ORDINANCE NO. 10-93_`.
        (True, "10-93", "adoption", "passed", 9),
        (True, "10-94", "defer", "failed", 10),
        (False, None, "adoption", "passed", 10),
        (True, "10-95", "defer", "failed", 12),
        (False, None, "adoption", "passed", 12),
        (True, "10-96", "adoption", "passed", 14),
        (True, "10-97", "adoption", "passed", 15),
        (True, "10-98", "adoption", "passed", 16),
        (True, "10-99", "adoption", "passed", 17),
        (True, "993-10", "adoption", "passed", 18),
    ],
}

# clip: {index: (opens a document, number, role, declared result, unit)}.
SINGLE_READINGS = {
    # `The following Resolution was introduced`, with a capital R, six times after Ordinance 16-129.
    "984": {4: (True, "16-129", "adoption", "passed", 4),
            5: (True, "1200-16", "adoption", "passed", 5),
            6: (True, "1201-16", "adoption", "passed", 6),
            7: (True, "1202-16", "adoption", "passed", 7),
            8: (True, "1203-16", "adoption", "passed", 8),
            9: (True, "1204-16", "adoption", "passed", 9),
            10: (True, "1205-16", "adoption", "passed", 10)},
    # `that said resolution be adopted`, and the minutes print `the Presiding Officer declared` and
    # then no object; and a motion for unanimous consent with no declaration at all.
    "1005": {1: (True, "2628-16", "unanimous_consent", "passed", 1),
             2: (False, None, "adoption", None, 1),
             4: (True, "16-218", "unanimous_consent", None, 4)},
    "447": {6: (True, None, "defer", "passed", 6)},
    "451": {23: (True, None, "unanimous_consent", "failed", 23)},
    # `adopted to override the Mayor’s Veto of Resolution No. 1515-16`, a resolution of another meeting.
    "992": {3: (True, "1515-16", "reconsider", "passed", 3),
            4: (True, "1692-16", "adoption", "passed", 4)},
    # After an executive session, `The following item was picked up from the table:`, twice.
    "1579": {12: (False, None, "procedural", "passed", -1),
             13: (True, "22-122", "adoption", "passed", 13),
             14: (True, "1455-22", "adoption", "passed", 14)},
}


def _five(p):
    return (p.opens_document, p.number, p.role, p.declared_result, p.unit)


@pytest.mark.parametrize("clip", sorted(WHOLE_READINGS))
def test_every_reading_of_a_whole_minutes_text_after_both_mends(clip):
    passages = _read(_mend_fixture(clip))
    assert [_five(p) for p in passages] == WHOLE_READINGS[clip]


@pytest.mark.parametrize("clip", sorted(SINGLE_READINGS))
def test_the_single_readings_after_both_mends(clip):
    passages = _read(_mend_fixture(clip))
    assert {index: _five(passages[index]) for index in SINGLE_READINGS[clip]} == SINGLE_READINGS[clip]


def test_the_passages_of_the_introductions_the_first_mend_did_not_see():
    passages = _read(_mend_fixture("984"))
    assert passages[9].introductions == 1
    assert passages[9].text.startswith("The following Resolution was introduced by Councilmember Abbott:\n")
    assert passages[9].caption.startswith("RESOLUTION NO. 1204-16")
    passages = _read(_mend_fixture("1579"))
    for index in (13, 14):
        assert passages[index].introductions == 1
        assert passages[index].text.startswith("The following item was picked up from the table:\n")
    assert passages[14].caption.startswith("RESOLUTION NO. 1455-22 WHEREAS, the City or Birmingham")
    # The veto: no document is introduced, and the number is the one the motion names.
    veto = _read(_mend_fixture("992"))[3]
    assert (veto.introductions, veto.heading_numbers, veto.caption) == (0, ("1515-16",), None)
    assert (veto.motion_kind, veto.declared_text) == (
        "reconsider", "the motion to override the Veto or Resolution No. 1515-16 adopted")


def test_a_vote_with_a_number_holds_it_among_its_heading_numbers():
    for clip in sorted(MEND_MINUTES):
        for p in _read(_mend_fixture(clip)):
            assert p.number is None or p.number in p.heading_numbers, (clip, p.index)


@pytest.mark.parametrize("motion, declared, kind, role, result", [
    # The declaration names no kind of motion: the role is the motion's, the result the declaration's.
    ("moved its adoption", "the motion adopted", "adoption", "adoption", "passed"),
    ("made a motion to defer the ordinance for 1 week", "the motion not adopted", "defer", "defer", "failed"),
    ("moved to amend the agreement to strike paragraph 4", "the motion NOT adopted due to a tie vote",
     "amend", "amend", "failed"),
    ("made a motion that said resolution be adopted,", "the original motion to approve the resolution adopted",
     "adoption", "adoption", "passed"),
    ("made a motion that unanimous consent be granted to adopt said resolution,", "the item adopted",
     "unanimous_consent", "unanimous_consent", "passed"),
    ("made a motion that said resolution be adopted,", "the matter withdrawn", "adoption", "adoption", None),
    # The declaration is a motion's and names none of the kinds: procedural, and then the motion's.
    ("made a motion to reconsider the resolution", "the motion to be reconsider adopted",
     "reconsider", "reconsider", "passed"),
    ("made a motion to override the Mayor’s Veto of the resolution", "the motion to override the Veto adopted",
     "reconsider", "reconsider", "passed"),
    ("made a motion to override the Mayor’s Veto of the resolution", "the motion to override the Veto NOT adopted",
     "reconsider", "reconsider", "failed"),
    ("made a substitute motion to refer the resolution to the Budget and Finance Committee",
     "the substitute motion adopted", "defer", "defer", "passed"),
    ("made a motion to go into Executive Session", "the motion to go into executive session adopted",
     "procedural", "procedural", "passed"),
    # A motion of no kind leaves the declaration's role.
    ("made a motion to approve the application", "the appeal denied", None, "unknown", "failed"),
    ("made a motion to approve the application", "the substitute motion adopted", None, "procedural", "passed"),
])
def test_the_role_is_the_motions_where_the_declaration_names_no_kind(motion, declared, kind, role, result):
    p = _motioned(READ + motion + SECONDED, declared=declared)
    assert (p.motion_kind, p.role, p.declared_result, p.declared_text) == (kind, role, result, declared)


def test_an_unknown_declaration_with_a_motion_to_adopt_is_an_adoption_of_its_document():
    # As clip 1005 prints it: the declaration breaks off after `declared`.
    text = (HEAD + _document() + CONSENT_MOTION + _tally() + _declared(UC_RESOLUTION)
            + SAID_MOTION + _tally() + ANNOUNCED + "declared\nCouncilmember Lundy absented himself.\n")
    consent, adoption = _read(text)
    assert _five(consent) == (True, "100-16", "unanimous_consent", "passed", 0)
    assert adoption.declared_text == "Councilmember Lundy absented himself"
    assert _five(adoption) == (False, None, "adoption", None, 0)


def test_a_motion_to_reconsider_is_of_the_matter_it_names():
    reconsider = ("Councilmember Austin made a motion which was seconded by Councilmember Scales and\n"
                  "adopted to reconsider Resolution No. 100-16. " + ROLL)
    text = (HEAD + _adoption("100-16") + _adoption("101-16")
            + reconsider + _tally() + _declared("the motion to be reconsider adopted") + SAID_MOTION + _tally()
            + _declared("said resolution adopted") + AFTER)
    _first, _second, reconsidered, again = _read(text)
    assert _six(reconsidered) == (False, None, "reconsider", "passed", 0, "reconsider")
    # And the vote after it, which names nothing, is of the matter reconsidered.
    assert _six(again) == (False, None, "adoption", "passed", 0, "adoption")


def test_a_motion_to_override_a_veto_opens_the_matter_whose_number_it_names():
    override = ("Councilmember Austin made a motion which was seconded by Councilmember Lundy and\n"
                "adopted to override the Mayor’s Veto of Resolution No. 55-15.\nUpon the roll being called ")
    again = "Councilmember Austin made a motion to reconsider Resolution No. 55-15" + SECONDED + ROLL
    text = (HEAD + _adoption("100-16")
            + override + _tally() + _declared("the motion to override the Veto of Resolution No. 55-15 adopted")
            + _adoption("101-16")
            + again + _tally() + _declared("the motion to reconsider the resolution adopted") + AFTER)
    _first, veto, _between, reconsidered = _read(text)
    assert _six(veto) == (True, "55-15", "reconsider", "passed", 1, "reconsider")
    assert (veto.introductions, veto.heading_numbers, veto.caption) == (0, ("55-15",), None)
    assert veto.start == veto.span_start
    # A later motion that names the number reaches the vote on the veto.
    assert _six(reconsidered) == (False, None, "reconsider", "passed", 1, "reconsider")


@pytest.mark.parametrize("line", [
    "The following Resolution was introduced by Councilmember Abbott:",
    "The following ORDINANCE was introduced by Councilmember Abbott:",
    "The following Ordinances were introduced by the Presiding Officer:",
    "The following item was picked up from the table:",
    "  The following items were picked up from the table:",
    "The following item was picked up from the table by Councilmember Abbott:",
])
def test_a_line_that_introduces_a_document(line):
    document = line + "\nRESOLUTION NO. 100-16\nBE IT RESOLVED that the Mayor be authorized to sign.\n"
    text = (HEAD + _adoption("90-16") + document + MOVED + _tally() + _declared("the resolution adopted") + AFTER)
    _first, second = _read(text)
    assert _five(second) == (True, "100-16", "adoption", "passed", 1)
    assert second.introductions == 1 and second.text.startswith(line + "\nRESOLUTION NO. 100-16\n")
    assert second.caption == "RESOLUTION NO. 100-16 BE IT RESOLVED that the Mayor be authorized to sign."


@pytest.mark.parametrize("line", [
    "The following item was tabled:",
    "The following items were read by the City Clerk:",
    "The following item was picked up:",
    "The Council heard that the following item was picked up from the table:",
])
def test_a_line_that_introduces_no_document(line):
    document = line + "\nRESOLUTION NO. 100-16\nBE IT RESOLVED that the Mayor be authorized to sign.\n"
    text = (HEAD + _adoption("90-16") + document + MOVED + _tally() + _declared("the resolution adopted") + AFTER)
    _first, second = _read(text)
    assert _five(second) == (False, None, "adoption", "passed", 0)
    assert second.introductions == 0


def test_an_item_picked_up_from_the_table_with_no_heading_has_its_caption_after_the_line():
    document = ("The following item was picked up from the table:\n"
                "An Ordinance to further amend the General Fund Budget.\n")
    (p,) = _read(HEAD + document + MOVED + _tally() + _declared("the ordinance adopted") + AFTER)
    assert (p.opens_document, p.number, p.caption) == (True, None, "An Ordinance to further amend the General Fund Budget.")


@pytest.mark.parametrize("heading, number", [
    ("RESOLUTION NO. 123-16_", "123-16"),
    ("ORDINANCE NO. 16-93__  ", "16-93"),
    ("  RESOLUTION NO. 123-16_", "123-16"),
])
def test_a_heading_number_with_an_underscore_after_it_is_read(heading, number):
    document = ("The following resolution was introduced by Councilmember Abbott:\n" + heading + "\n"
                "BE IT RESOLVED that the Mayor be authorized to sign.\n")
    text = HEAD + document + MOVED + _tally() + _declared("the resolution adopted") + AFTER
    (p,) = _read(text)
    assert (p.heading_numbers, p.number) == ((number,), number)
    # The passage is the minutes' own words, underscore and all.
    assert heading + "\n" in p.text and text[p.start:p.end] == p.text


@pytest.mark.parametrize("heading", [
    "RESOLUTION NO. ________",
    "RESOLUTION NO. 123-16_A",
    "RESOLUTION NO. 123-16_ of the Council",
])
def test_a_heading_line_that_gives_no_number(heading):
    document = ("The following resolution was introduced by Councilmember Abbott:\n" + heading + "\n"
                "BE IT RESOLVED that the Mayor be authorized to sign.\n")
    (p,) = _read(HEAD + document + MOVED + _tally() + _declared("the resolution adopted") + AFTER)
    assert (p.opens_document, p.heading_numbers, p.number) == (True, (), None)


BLANK_DOCUMENT = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. ________\n"
                  "BE IT RESOLVED that the Mayor be authorized to sign agreement with Walker Law Firm.\n")
TO_AMEND = ("Councilmember Roberson made a motion to amend to change Walker Law Firm to Evonne Green Davis"
            + SECONDED + ROLL)
AS_AMENDED = ("Whereupon Councilmember Abbott made a motion which was seconded by Councilmember Hoyt\n"
              "to adopt the resolution as amended as follows:\n")
AMENDED = "BE IT RESOLVED that the Mayor be authorized to sign agreement with Evonne Green Davis.\n"


def _amended_then(adoption: str, declared: str = "the resolution adopted as amended"):
    text = (HEAD + _adoption("90-16") + BLANK_DOCUMENT + TO_AMEND + _tally()
            + _declared("the motion to amend the resolution adopted")
            + adoption + ROLL + _tally() + _declared(declared) + AFTER)
    _first, amend, adopted = _read(text)
    assert _five(amend) == (True, None, "amend", "passed", 1)
    return adopted


def test_the_number_printed_after_as_amended_as_follows_is_the_votes():
    adopted = _amended_then(AS_AMENDED + "RESOLUTION NO. 304-16\n" + AMENDED)
    # It opens nothing and keeps its unit.
    assert _six(adopted) == (False, "304-16", "adoption", "passed", 1, "adoption")
    assert (adopted.heading_numbers, adopted.introductions, adopted.caption) == (("304-16",), 0, None)
    assert adopted.start == adopted.span_start


def test_the_first_heading_after_those_words_and_none_before_them():
    cited = "The Clerk read the resolution, which had been printed as\nRESOLUTION NO. 9-15\nin the agenda.\n"
    quoting = "WHEREAS, the following was adopted in 2015:\nRESOLUTION NO. 7-15\n"
    adopted = _amended_then(cited + AS_AMENDED + "RESOLUTION NO. 304-16\n" + quoting + AMENDED)
    assert (adopted.heading_numbers, adopted.number, adopted.unit) == (("304-16", "7-15"), "304-16", 1)
    # In capitals, across a line end, with a space before the colon, and an underscore after the number.
    words = "Whereupon Councilmember Abbott moved to adopt the resolution AS AMENDED  as\nfollows :\n"
    adopted = _amended_then(words + "RESOLUTION NO. 304-16_\n" + AMENDED)
    assert (adopted.heading_numbers, adopted.number, adopted.unit) == (("304-16",), "304-16", 1)


def test_without_those_words_or_a_heading_after_them_the_vote_has_no_number():
    # No heading after the words.
    adopted = _amended_then(AS_AMENDED + AMENDED)
    assert (adopted.opens_document, adopted.heading_numbers, adopted.number, adopted.unit) == (False, (), None, 1)
    # A heading, and other words before it.
    adopted = _amended_then("Whereupon Councilmember Abbott made a motion which was seconded by Councilmember Hoyt\n"
                            "to adopt the following resolution:\nRESOLUTION NO. 304-16\n" + AMENDED)
    assert (adopted.opens_document, adopted.heading_numbers, adopted.number, adopted.unit) == (False, (), None, 1)


def test_a_vote_that_opens_a_document_takes_its_first_heading_whatever_follows_those_words():
    document = ("The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n"
                "BE IT RESOLVED that the Mayor be authorized to sign agreement with Walker Law Firm.\n")
    text = (HEAD + document + AS_AMENDED + "RESOLUTION NO. 101-16\n" + AMENDED + ROLL + _tally()
            + _declared("the resolution adopted as amended") + AFTER)
    (p,) = _read(text)
    assert _six(p) == (True, "100-16", "adoption", "passed", 0, "adoption")
    assert p.heading_numbers == ("100-16", "101-16")


# --- Plan `birmingham-vote-passages`, M1: three mends of `D277` and the stored columns ----------
#
# The mends: (1) a motion that manages the floor is procedural; (2) a heading number between
# underscores is read; (4) a document printed with no introduction line, straight after the
# declaration before, opens a document. Kind (3) of `D277` is left as the reader reads it. Then
# `passage_columns`, the one function the daily ingest and the backfill share, on clip 478.

FLOOR_WORDS = ["to cut off debate", "to close debate", "to call the question", "to challenge the ruling of the chair"]


@pytest.mark.parametrize("words", FLOOR_WORDS)
def test_a_motion_that_manages_the_floor_is_procedural_and_tied_to_nothing(words):
    # Under debate on the resolution, after a failed motion to amend it: the floor motion is
    # declared in words that name no kind (`the motion adopted`), so the motion's own kind is the role.
    floor = "Councilmember Tyson made a motion " + words + SECONDED + ROLL
    text = (HEAD + _document() + TO_AMEND + _tally() + _declared("the motion to amend the resolution NOT adopted")
            + floor + _tally() + _declared("the motion adopted")
            + SAID_MOTION + _tally() + _declared("said resolution adopted") + AFTER)
    amend, managed, adoption = _read(text)
    assert [(p.role, p.unit) for p in (amend, managed, adoption)] == [("amend", 0), ("procedural", -1), ("adoption", 0)]
    assert (managed.motion_kind, managed.opens_document, managed.number) == ("procedural", False, None)
    assert managed.motion_text.startswith("Councilmember Tyson made a motion " + words)


def test_the_floor_words_are_read_in_the_declaration_too():
    p = _motioned(READ + "made a motion to cut off debate" + SECONDED, declared="the motion to cut off debate adopted")
    assert (p.motion_kind, p.role, p.declared_result) == ("procedural", "procedural", "passed")


@pytest.mark.parametrize("heading, number", [
    ("ORDINANCE NO. _1896-G__", "1896-G"),
    ("RESOLUTION NO. __2069-16___", "2069-16"),
    ("RESOLUTION NO._1602-26_", "1602-26"),
    ("RESOLUTION NO. _123-16", "123-16"),
])
def test_a_heading_number_between_underscores_is_read(heading, number):
    document = ("The following resolution was introduced by Councilmember Abbott:\n" + heading + "\n"
                "BE IT RESOLVED that the Mayor be authorized to sign.\n")
    text = HEAD + document + MOVED + _tally() + _declared("the resolution adopted") + AFTER
    (p,) = _read(text)
    assert (p.heading_numbers, p.number) == ((number,), number)
    assert p.caption.startswith(heading.strip())
    # The passage is the minutes' own words, underscores and all.
    assert heading + "\n" in p.text and text[p.start:p.end] == p.text


NOTE = "Councilmember Scales returned and took her seat as a Councilmember.\n"
SECOND = ("RESOLUTION NO. 101-16\n"
          "BE IT RESOLVED by the Council of the City of Birmingham that the Mayor be authorized\n"
          "to sign agreement 101-16 with Acme Paving Company.\n")


def _then(between: str):
    """The reading of the vote after an adopted resolution, with `between` and then a second
    document printed with no introduction line, moved and adopted."""
    text = HEAD + _adoption("100-16") + between + SECOND + MOVED + _tally() + _declared("the resolution adopted") + AFTER
    first, p = _read(text)
    assert _five(first) == (True, "100-16", "adoption", "passed", 0)
    return text, p


@pytest.mark.parametrize("between", ["", NOTE, "AUG 24 2010 233\n" + NOTE, NOTE + "AUG 24 2010 233\n"])
def test_a_document_printed_with_no_introduction_line_straight_after_the_declaration_opens(between):
    text, p = _then(between)
    assert _six(p) == (True, "101-16", "adoption", "passed", 1, "adoption")
    assert (p.introductions, p.heading_numbers) == (0, ("101-16",))
    # The passage begins at the heading line, not at the note or the stamp before it.
    assert text[p.start:p.end] == p.text == SECOND + MOVED + "the vote was as follows:\n"
    assert p.caption == ("RESOLUTION NO. 101-16 BE IT RESOLVED by the Council of the City of Birmingham that "
                         "the Mayor be authorized to sign agreement 101-16 with Acme Paving Company.")
    assert p.motion_text == _single(MOVED + "the vote was as follows:")


@pytest.mark.parametrize("between", [
    # The heading stands more than 400 characters after the span's start.
    "".join(f"Councilmember {name} returned and took a seat as a Councilmember.\n"
            for name in ("Scales", "Tyson", "Hoyt", "Parker", "Austin", "Lundy", "Rafferty")),
    # Motion words stand before it: the document printed is the one the motion adopts as amended.
    "Whereupon Councilmember Abbott moved to adopt the resolution as amended as follows.\n",
    # The heading stands in the middle of a sentence: a citation, not a document.
    "The Clerk read the resolution, which had been printed as\n",
])
def test_a_heading_after_a_motion_or_far_from_the_declaration_or_inside_a_sentence_opens_nothing(between):
    text, p = _then(between)
    assert (p.opens_document, p.number, p.unit, p.introductions) == (False, None, 0, 0)
    assert p.start == p.span_start and p.role == "adoption"


def test_the_first_heading_of_the_span_decides_though_a_later_one_would_open():
    # The first heading is a citation inside a sentence; the document printed after it, though it
    # stands after a full stop and within 400 characters, is not the first heading of the span.
    cited = "The Clerk read the resolution, which had been printed as\nRESOLUTION NO. 9-15\nin the agenda.\n"
    text, p = _then(cited)
    assert (p.opens_document, p.number, p.unit, p.heading_numbers) == (False, None, 0, ())
    assert text.index("RESOLUTION NO. 101-16") - p.span_start < 400


STORED_KEYS = {"index", "passage", "passage_start", "passage_end", "caption", "motion_text", "declared_text",
               "vote_role", "unit_index", "passage_reader"}


def test_the_columns_stored_for_each_vote_of_clip_478():
    from docket.analysis.vote_passage import CONSENT_KEEP, READER_VERSION, passage_columns, read_passages

    text = _fixture("478")
    rows = passage_columns(text)
    passages = read_passages(text)
    assert [row["index"] for row in rows] == list(range(7)) == [p.index for p in passages]
    assert all(set(row) == STORED_KEYS for row in rows)
    # A unanimous-consent pair: the second vote's unit is the first vote's index. A vote that is
    # its own unit has none to store.
    assert [row["unit_index"] for row in rows] == [None, 0, None, None, None, None, 5]
    assert [row["vote_role"] for row in rows] == [p.role for p in passages]
    assert rows[0]["vote_role"] == "unanimous_consent" and rows[1]["vote_role"] == "adoption"
    # The consent agenda's block is stored capped; its offsets are the whole block's.
    block, whole = rows[2], passages[2]
    assert whole.role == "consent_block" and len(whole.text) > 2 * CONSENT_KEEP
    left_out = len(whole.text) - 2 * CONSENT_KEEP
    assert block["passage"] == whole.text[:CONSENT_KEEP] + f" [... {left_out} characters ...] " + whole.text[-CONSENT_KEEP:]
    assert (block["passage_start"], block["passage_end"]) == (whole.start, whole.end)
    assert text[block["passage_start"]:].startswith("The following resolutions and ordinances")
    assert text[block["passage_end"]:].startswith("Ayes:")
    # Every other passage is stored whole, the long ordinance of vote 4 included.
    assert len(passages[4].text) > 2 * CONSENT_KEEP
    for row, p in zip(rows, passages):
        if row is not block:
            assert row["passage"] == p.text
        assert (row["passage_start"], row["passage_end"]) == (p.start, p.end)
        assert (row["caption"], row["motion_text"], row["declared_text"]) == (p.caption, p.motion_text, p.declared_text)
        assert row["passage_reader"] == READER_VERSION == "vote_passage/2"
    assert CONSENT_KEEP == 3000


def test_a_short_consent_block_is_stored_whole_and_a_procedural_vote_has_no_unit_to_store():
    from docket.analysis.vote_passage import passage_columns, stored_text

    block = ("The following resolutions and ordinances designated as Consent Agenda items were\n"
             "introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\nBE IT RESOLVED that the Mayor be authorized to sign.\n"
             "Councilmember Abbott moved their adoption" + SECONDED + ROLL)
    session = "Councilmember Tyson made a motion to go into executive session" + SECONDED + ROLL
    text = (HEAD + block + _tally() + _declared(BLOCK) + session + _tally()
            + _declared("the motion to go into executive session adopted")
            + _document("101-16") + CONSENT_MOTION + _tally() + _declared(UC_RESOLUTION)
            + SAID_MOTION + _tally() + _declared("said resolution adopted") + AFTER)
    rows = passage_columns(text)
    passages = _read(text)
    assert [(row["vote_role"], row["unit_index"]) for row in rows] == [
        ("consent_block", None), ("procedural", None), ("unanimous_consent", None), ("adoption", 2)]
    assert [p.unit for p in passages] == [0, -1, 2, 2]
    assert rows[0]["passage"] == passages[0].text == stored_text(passages[0])
    assert "[..." not in rows[0]["passage"]
    assert rows[2]["passage_start"] < rows[3]["passage_start"] and text[rows[3]["passage_end"]:].startswith("Ayes:")
