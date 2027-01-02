"""The consent agenda's vote's whole set in docket.analysis.vote_item_match: the items the agenda does not mark consent whose
own documents the clerk prints in the vote's stretch of the minutes (`Proposal.stretch`, method `consent_stretch`).

Plan `birmingham-vote-rulings`, the second rules milestone. The texts are built from the sentences the clerk and the agenda
print; the meetings at the foot are development meetings whose files the matcher's own tests hold. The module's names are
read inside each test, so the file collects before the rule exists.
"""

from __future__ import annotations

import pytest

from tests.unit.test_vote_item_match import (
    AGENDA,
    KENNEL,
    LIBRARY,
    PAVING,
    _block,
    _fixture,
    _propose,
    _shape,
    document,
    item,
    motion,
)
from tests.unit.test_vote_item_matter import DEVELOPMENT

MARKED = item(91, 9, "A Resolution accepting the bid of Magic City Mowers for mowing equipment.", consent=True)
MOWERS = "BE IT RESOLVED that the bid of Magic City Mowers for mowing equipment be accepted."


def _meeting(*after: str, bodies=(MOWERS, PAVING), items=(*AGENDA, MARKED)):
    """The consent agenda's vote on `bodies`, and what the minutes print after it; its proposal is the first."""
    return _propose("REGULAR MEETING\n" + _block(*bodies) + "".join(after), list(items))


def _named(proposal) -> list[int]:
    return [found.item_id for found in proposal.stretch]


def test_an_unmarked_item_whose_document_the_consent_vote_adopted_is_named_apart_from_the_marked_ones():
    (block,) = _meeting()
    assert _shape(block) == ("link", "consent_section", (91,), None) and block.evidence == "1 consent items"
    (paving,) = block.stretch
    assert (paving.item_id, paving.other_rows) == (11, ())
    assert paving.evidence == "RESOLUTION NO. 201-16: 0.914 over 0.248, 10 of its 14 own pairs"


def test_the_method_has_a_name_of_its_own_and_neither_of_the_two_is_switched_on():
    from docket.analysis import vote_item_match
    from docket.services.vote_passage_rematch import CONSENT_METHODS, METHODS_ON

    assert vote_item_match.CONSENT_STRETCH == "consent_stretch" == vote_item_match.METHODS[1]
    assert CONSENT_METHODS == {"consent_section", "consent_stretch"} and not CONSENT_METHODS & METHODS_ON


def test_a_consent_vote_with_no_marked_item_still_names_the_items_of_its_stretch():
    (block,) = _meeting(items=AGENDA)
    assert _shape(block) == ("unlinked", None, (), "no_consent_items") and _named(block) == [11]


def test_the_items_stand_in_the_agendas_order_and_an_item_printed_nowhere_is_not_among_them():
    (block,) = _meeting(bodies=(KENNEL, MOWERS, PAVING))
    assert _named(block) == [11, 13]


def test_the_other_rows_of_an_item_are_named_beside_it():
    second = {**item(19, 1, "A Resolution authorizing the Mayor to execute a paving agreement with Dunn Construction for "
                            "Montclair Road."), "position": 2}
    (block,) = _meeting(items=(AGENDA[0], second, *AGENDA[1:], MARKED))
    assert [(found.item_id, found.other_rows) for found in block.stretch] == [(11, (19,))]


def test_no_other_vote_carries_the_items():
    again = motion("that the resolutions be reconsidered", "the motion to reconsider adopted")
    block, reconsidered, library = _meeting(again, document("300-16", LIBRARY))
    assert _named(block) == [11] and reconsidered.reason == "consent_unit"
    assert reconsidered.stretch == library.stretch == ()


# --- What is never added ----------------------------------------------------------------------------


def test_an_item_with_a_roll_call_of_its_own_is_not_the_consent_votes():
    block, paving = _meeting(document("300-16", PAVING))
    assert _shape(paving) == ("link", "text", (11,), None) and block.stretch == ()


def test_an_item_another_vote_took_by_its_number_is_not_added_though_that_vote_holds_few_of_its_words():
    zoned = item(73, 4, "An Ordinance to change zone district boundaries from residential to commercial, filed by the owner of both "
                        "lots on Vulcan Street, Case No. ZAC2016-00012.")
    body = ("AN ORDINANCE TO CHANGE ZONE DISTRICT BOUNDARIES from residential to commercial, filed by the owner of both lots on Vulcan "
            "Street, Case No. ZAC2016-00012")
    (block,) = _meeting(bodies=(MOWERS, body), items=(*AGENDA, zoned, MARKED))
    assert _named(block) == [73]
    block, own = _meeting(document("300-16", "Case No. ZAC2016-00012 is approved."), bodies=(MOWERS, body), items=(*AGENDA, zoned, MARKED))
    assert _shape(own) == ("link", "case_number", (73,), None) and block.stretch == ()


def test_an_item_whose_words_a_roll_call_left_without_an_item_holds_as_well_is_not_added(monkeypatch):
    from docket.analysis import vote_item_match

    # The same document voted on by itself, and no rule to say so: the minutes hold a vote that may be the item's own.
    monkeypatch.setattr(vote_item_match, "MATTER_RULES", ())
    monkeypatch.setattr(vote_item_match, "_refused", lambda *given: ("thin_text", "for the test"))
    for body, named in ((PAVING, []), (PAVING.replace("Dunn ", ""), []),
                        # A roll call that holds them less well, by the lead, is another document's.
                        ("BE IT RESOLVED that the paving of Montclair Road be studied by the Mayor.", [11])):
        block, paving = _meeting(document("300-16", body))
        assert paving.kind == "unlinked" and _named(block) == named, body


def test_an_item_the_agenda_prints_withdrawn_is_not_added():
    withdrawn = {**AGENDA[0], "title": "ITEM 1. WITHDRAWN"}
    (block,) = _meeting(items=(withdrawn, *AGENDA[1:], MARKED))
    assert block.stretch == ()


@pytest.mark.parametrize("heading", ["THE FOLLOWING MATTER(S) WERE DEFERRED:", "THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:",
                                     "THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND DEFERRED:",
                                     "NOTE: The following matters were withdrawn:"])
def test_an_item_the_minutes_list_as_disposed_of_is_not_added_though_its_document_is_printed(heading):
    listed = f"{heading}\n“A Resolution authorizing the Mayor to execute a paving agreement with Dunn Construction for Montclair Road.”\n"
    (block,) = _meeting(listed)
    assert block.stretch == ()
    # Under a heading that says something else, it is.
    (block,) = _meeting(listed.replace(heading, "ALL OTHER MATTERS WENT OVER"))
    assert _named(block) == [11]


def test_a_document_printed_whole_after_the_list_of_withdrawn_matters_is_no_part_of_the_list():
    # The minutes of 2026 print the consent agenda's documents again behind the signatures, after that list.
    foot = "NOTE: The following matters were withdrawn:\nA Resolution naming a street.\n"
    (block,) = _meeting(foot + "RESOLUTION NO. 201-16\n" + PAVING + "\n")
    assert _named(block) == [11]


def test_a_marked_item_is_the_other_methods():
    marked = {**AGENDA[0], "is_consent": True}
    (block,) = _meeting(items=(marked, *AGENDA[1:], MARKED))
    assert _shape(block) == ("link", "consent_section", (11, 91), None) and block.stretch == ()


# --- Which item a document is ------------------------------------------------------------------------

# Two items of one grant, whose words tell less than their sums: what each buys stands in no document of the minutes.
GRANTED = ("An Ordinance to further amend the Grants Fund Budget for the fiscal year ending June 30, 2015 by appropriating {} to "
           "Police, Transportation Security Administration, National Explosives Canine Team grant award accepted by the Council "
           "from the Department of Homeland Security under a cooperative agreement signed in Montgomery last autumn")
GRANTS = [item(71, 1, GRANTED.format("$63,125.29") + " for patrol radios, batteries and badges"),
          item(72, 2, GRANTED.format("$33,370.29") + " for kennel repairs, trainers and travel")]


def test_where_two_items_could_be_the_one_document_neither_is():
    twins = [item(71, 1, GRANTED.format("an award")), item(72, 2, GRANTED.format("an award"))]
    (block,) = _meeting(bodies=(MOWERS, GRANTED.format("")), items=(*twins, MARKED))
    assert block.stretch == ()


def test_an_amount_no_other_item_prints_tells_which_of_two_like_items_a_document_is():
    (block,) = _meeting(bodies=(MOWERS, GRANTED.format("$ 33,370.29")), items=(*GRANTS, MARKED))
    (found,) = block.stretch
    assert found.item_id == 72 and found.evidence.startswith("RESOLUTION NO. 201-16: 33370.29, 0.")
    # Both amounts in one document tell neither, and no amount tells none.
    for amounts in ("$ 33,370.29 and $ 63,125.29", ""):
        (block,) = _meeting(bodies=(MOWERS, GRANTED.format(amounts)), items=(*GRANTS, MARKED))
        assert block.stretch == ()


def test_an_amount_names_no_withdrawn_item_and_none_whose_names_the_document_lacks():
    document_of_72 = GRANTED.format("$ 33,370.29")
    withdrawn = [GRANTS[0], {**GRANTS[1], "title": "ITEM 2. WITHDRAWN"}]
    assert _meeting(bodies=(MOWERS, document_of_72), items=(*withdrawn, MARKED))[0].stretch == ()
    # The grant's own words with no capital, and each item's buyer named after them: a name the document does not print.
    plain = document_of_72.lower()
    named = [item(n, n - 70, f"{GRANTED.format(sum_).lower()}{buyer}") for n, sum_, buyer in (
        (71, "$63,125.29", " for the Shields Kennel"), (72, "$33,370.29", " for the Tuxedo Stable"))]
    assert _meeting(bodies=(MOWERS, plain), items=(*named, MARKED))[0].stretch == ()
    assert _named(_meeting(bodies=(MOWERS, plain + " for the stable"), items=(*named, MARKED))[0]) == [72]


def test_an_amount_many_items_of_the_city_print_tells_nothing():
    like = [GRANTS[0], {**GRANTS[1], "description": GRANTS[1]["description"].replace("$33,370.29", "$10,000.00")}]
    (block,) = _meeting(bodies=(MOWERS, GRANTED.format("$ 10,000.00")), items=(*like, MARKED))
    assert block.stretch == ()


def test_a_case_number_tells_too_and_an_amount_names_no_item_whose_words_are_not_there():
    lot = "An Ordinance to change zone district boundaries on Case No. {} from D-3 to C-1, filed by the owner."
    lots = [item(73, 1, lot.format("ZAC2016-00012")), item(74, 2, lot.format("ZAC2016-00015"))]
    body = "AN ORDINANCE TO CHANGE ZONE DISTRICT BOUNDARIES FROM D-3 TO C-1, filed by the owner, on Case No. ZAC2016-00015"
    (block,) = _meeting(bodies=(MOWERS, body), items=(*lots, MARKED))
    assert _named(block) == [74] and block.stretch[0].evidence == "RESOLUTION NO. 201-16: ZAC201600015, 1.000"
    (block,) = _meeting(bodies=(MOWERS, "BE IT RESOLVED that $33,370.29 be paid for gravel"), items=(*GRANTS, MARKED))
    assert block.stretch == ()


def test_an_item_whose_own_names_the_document_lacks_is_not_it():
    # A licence printed for another place, where the agenda's own licence is listed and its document is not.
    licence = ("A Resolution relative to the application of {} for a Lounge Retail Liquor Class II License to be used at {}, "
               "Birmingham, and the hearing of all interested parties.")
    items = (item(75, 1, licence.format("Randy Shunnarah", "Munchies Package Store")), MARKED)
    (block,) = _meeting(bodies=(MOWERS, licence.format("Krewe on First LLC", "Krewe Lounge")), items=items)
    assert block.stretch == ()
    (block,) = _meeting(bodies=(MOWERS, licence.format("Randy Shunnarah", "Munchies Package Store")), items=items)
    assert _named(block) == [75]


def test_the_stretch_is_cut_at_the_heading_lines():
    from docket.analysis.vote_item_match import documents

    stretch = ("The following resolutions were introduced:\nRESOLUTION NO. 1-16\nFirst, which repeals Resolution No. 7-15.\n"
               "  ORDINANCE NO: 16-2\nSecond\nRESOLUTION NO. _____\nThird\nof two lines")
    assert documents(stretch) == [
        ("RESOLUTION NO. 1-16", "RESOLUTION NO. 1-16\nFirst, which repeals Resolution No. 7-15.\n"),
        ("ORDINANCE NO: 16-2", "  ORDINANCE NO: 16-2\nSecond\n"), ("RESOLUTION NO. _____", "RESOLUTION NO. _____\nThird\nof two lines")]
    assert documents("no heading") == []


def test_two_documents_together_hold_an_item_that_neither_is():
    half, rest = "BE IT RESOLVED that the Mayor execute a paving", "agreement with Dunn Construction for Montclair Road"
    assert _named(_meeting(bodies=(MOWERS, half + " " + rest))[0]) == [11]
    assert _named(_meeting(bodies=(MOWERS, half, "BE IT RESOLVED as to an " + rest.split(" for ")[0]))[0]) == []


def test_of_two_documents_that_name_an_item_the_better_is_its_evidence():
    amended = PAVING.replace("the Mayor execute ", "")
    for bodies, number in (((MOWERS, amended, PAVING), "202-16"), ((MOWERS, PAVING, amended), "201-16")):
        (block,) = _meeting(bodies=bodies)
        assert [found.evidence.split(":")[0] for found in block.stretch] == [f"RESOLUTION NO. {number}"]


# --- The development meetings in the tree ---------------------------------------------------------------


def test_the_items_of_the_development_meetings_are_unmarked_and_have_no_vote_of_their_own():
    counts = {}
    for clip in DEVELOPMENT:
        text, items = _fixture(clip)
        proposals = _propose(text, items)
        marked = {row["item_id"] for row in items if row["is_consent"] or "CONSENT" in (row["marker"] or "")}
        linked = {item_id for proposal in proposals for item_id in proposal.item_ids}
        named = [item_id for proposal in proposals for item_id in _named(proposal)]
        assert not set(named) & (marked | linked)
        counts[clip] = len(named)
    assert counts == {"944": 5, "1602": 0, "468": 3, "451": 10, "470": 0, "980": 6, "992": 9, "943": 2, "937": 2, "477": 5,
                      "971": 10, "448": 3, "483": 0, "485": 3, "950": 2, "997": 1, "1009": 3, "1532": 0, "1440": 0, "714": 7}


def test_the_consent_vote_of_clip_992_has_the_item_its_readers_named_first():
    text, items = _fixture("992")
    number = {row["item_id"]: row["printed_number"] for row in items}
    (block,) = [proposal for proposal in _propose(text, items) if proposal.stretch]
    assert [number[item_id] for item_id in _named(block)] == ["1", "2", "3", "4", "5", "24", "99", "100", "109"]
    assert "1" not in {number[item_id] for item_id in block.item_ids}
