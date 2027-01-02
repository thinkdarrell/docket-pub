"""Like documents in docket.analysis.vote_item_match: what keeps a vote from the item its document only resembles.

Plan `birmingham-vote-rulings`, the second rules milestone. Three conditions: a link by words, or by an amount many items
print, needs a name of the item's own (`no_own_name`); an item named by an amount or by the lead of its words gives way to
the one the rules of an item's matter name; and an item whose document the consent agenda's vote adopted is not the item of
a like document after it (`consent_document`). The texts are the city's own sentences. `docket.analysis.item_words` holds the
words many items share, counted by a script whose arithmetic is tested at the foot. The module's names are read inside each
test, so the file collects before the conditions exist.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from tests.unit.test_vote_item_match import (
    AGENDA,
    PAVING,
    SAID,
    UC,
    UC_DECLARED,
    _block,
    _fixture,
    _one,
    _propose,
    _shape,
    document,
    item,
    motion,
)
from tests.unit.test_vote_item_matter import DEVELOPMENT

SCRIPT = Path(__file__).resolve().parents[2] / "docs" / "research" / "2027-01-01-vote-links-finish" / "count_item_words.py"

# What a councillor's resolution from the floor says of any event, and what the agenda says of one.
FLOOR = ("WHEREAS, the Council is periodically called upon to support public events that are organized and coordinated by local "
         "organizations for the purpose of projecting a positive image and goodwill in the City; and WHEREAS, recently, the "
         "Council extended an invitation to the {} that is being held during February at various venues; and WHEREAS, the Council "
         "has determined that it serves a public purpose; and BE IT RESOLVED that the Council finds that the event is a public "
         "purpose that promotes goodwill and serves a public interest. Therefore, we request that City funds be used to pay for "
         "this event.")
SUMMIT = item(61, 7, "A Resolution determining that the Economic Development Summit to be held March 2012 at the Sheraton Birmingham "
                     "Hotel serves a public purpose that promotes goodwill and serves a public interest, and requesting that City "
                     "funds be used to pay for this event.")


# The agenda's notes on an item, which no minutes repeat: with them its text falls under the floor, and its matter does not.
LONG_NOTES = (" (Submitted by Councilor Williams, Chairman, Planning and Zoning Committee, and Councilor Tate, Chairperson, Transportation "
              "and Communication Committee) (No Recommendation by the Utilities Committee) (Recommended by the Director of Planning, "
              "Engineering and Permits, the Acting Chief Financial Officer and the Deputy Chief of Staff) (Deferred from 4/6/21 to 4/13/21)")


def _refusals(monkeypatch, *names: str) -> None:
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "REFUSALS", names)


# --- A name of the item's own -----------------------------------------------------------------------


def test_a_resolution_for_one_event_is_not_the_item_of_another(monkeypatch):
    journey = _one(FLOOR.format("District 1 Black History Journey"), [*AGENDA, SUMMIT])
    assert _shape(journey) == ("unlinked", None, (), "no_own_name")
    assert journey.evidence == "item 61: none of hotel sheraton summit"
    assert journey.candidates[0].item_id == 61
    # Its own resolution is its item's, by any one of its names.
    for name in ("Economic Development Summit", "gathering at the Sheraton"):
        assert _shape(_one(FLOOR.format(name), [*AGENDA, SUMMIT])) == ("link", "text", (61,), None)
    _refusals(monkeypatch, "consent_document", "thin_text", "series_differs")
    assert _shape(_one(FLOOR.format("District 1 Black History Journey"), [*AGENDA, SUMMIT])) == ("link", "text", (61,), None)


def test_both_votes_of_a_unit_are_refused_and_the_item_stays_with_the_consent_agendas_vote():
    summit = {**SUMMIT, "is_consent": True}
    text = ("REGULAR MEETING\n" + _block(FLOOR.format("Economic Development Summit at the Sheraton Hotel"))
            + document("300-16", FLOOR.format("Black History Journey"), moved=UC, declared=UC_DECLARED) + SAID)
    block, first, second = _propose(text, [*AGENDA, summit])
    assert _shape(first) == _shape(second) == ("unlinked", None, (), "no_own_name")
    assert _shape(block) == ("link", "consent_section", (61,), None)


def test_the_rules_of_an_items_matter_ask_for_a_name_too(monkeypatch):
    noted = {**SUMMIT, "description": SUMMIT["description"] + LONG_NOTES}
    assert _shape(_one(FLOOR.format("Sheraton Summit"), [*AGENDA, noted]))[:3] == ("link", "text+body", (61,))
    journey = _one(FLOOR.format("Black History Journey"), [*AGENDA, noted])
    assert _shape(journey) == ("unlinked", None, (), "no_candidate")
    _refusals(monkeypatch)
    assert _shape(_one(FLOOR.format("Black History Journey"), [*AGENDA, noted]))[:3] == ("link", "text+body", (61,))


@pytest.mark.parametrize("printed, held", [
    ("the Huffman Festival", "the Huffman festival"), ("the Shields Gallery", "a gallery"),
    ("the Spirit of Vulcan", "the Spirits"), ("the Adjustments Board", "the Adjustment"),
    ("for the Cooperative Maintena", "cooperative maintenance"), ("the General Provisions (Ord No. 15-133)", "the Ordinance"),
])
def test_a_name_stands_in_a_passage_as_the_beginning_of_a_word_without_a_plurals_s(printed, held):
    from docket.analysis.vote_item_match import _items, _nameless

    (only,) = _items([item(1, 1, f"A Resolution on {printed}")])
    assert only.names and not _nameless(held, only)
    assert _nameless("another matter of the board", only)


@pytest.mark.parametrize("printed, names", [
    ("A Resolution authorizing the Mayor to pay the Birmingham Park Board in March", set()),
    ("An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2016", set()),
    ("A Resolution on the Vulcan Statue (Subm", {"vulcan", "statue"}),            # a note cut short at the end of the text
    ("CORRECTION: 4 MEMBERS REVISED A Resolution on the Vulcan Statue", {"vulcan", "statue"}),    # the agenda's note before it
    ("A Resolution on Gus and the Statues", {"gus", "statue"}),                    # three letters are left whole
    ("Vulcan Statue", {"vulcan", "statue"}),                                       # an addendum item that is a name
    ("A Resolution on vulcan statues and Case No. ZAC2016-00012", set()),          # no capital; a case number is no name
    ("A Resolution on the Vulcan (the “Statue”) and the EPA. (Submitted by Councilor Quimby)", {"vulcan", "statue", "epa"}),
])
def test_an_items_names_are_the_words_with_a_capital_that_few_items_print(printed, names):
    from docket.analysis.vote_item_match import _items

    (only,) = _items([item(1, 1, printed)])
    assert only.names == names


def test_the_rows_of_one_item_print_its_names_together():
    from docket.analysis.vote_item_match import _items

    (only,) = _items([item(1, 1, "A Resolution on the Vulcan Statue"), {**item(2, 1, "A Resolution on the Sheraton"), "position": 2}])
    assert only.names == {"vulcan", "statue", "sheraton"}


def test_an_item_that_prints_no_name_of_its_own_is_asked_for_none():
    plain = item(62, 5, "A Resolution rescinding the moratorium on spending for capital projects until the budget is adopted.")
    found = _one("BE IT RESOLVED that the moratorium on spending for capital projects be rescinded.", [*AGENDA, plain])
    assert _shape(found) == ("link", "text", (62,), None)


# --- An amount many items print ---------------------------------------------------------------------

DAY = item(63, 6, "A Resolution approving an amount not to exceed {} for the Titusville Day, with health, wellness and interactive "
                  "games, and declaring that said expenditures would serve a public purpose.")


def _day(amount: str) -> dict:
    return {**DAY, "description": DAY["description"].format(amount)}


def test_a_round_amount_names_an_item_only_beside_a_name_of_its_own(monkeypatch):
    walk = ("WHEREAS, the {} is meaningful for health, wellness and interactive games. The Mayor is authorized to expend funds in "
            "an amount not to exceed {}, and said expenditures would serve a public purpose.")
    sistah = _one(walk.format("Sistah Strut Warm Up Walk", "$10,000.00"), [*AGENDA, _day("$10,000.00")])
    assert _shape(sistah) == ("unlinked", None, (), "no_own_name")
    assert _shape(_one(walk.format("Titusville Day", "$10,000.00"), [*AGENDA, _day("$10,000.00")])) == ("link", "amount", (63,), None)
    # An amount few items print is the item's own, whatever it is called.
    assert _shape(_one(walk.format("Sistah Strut", "$10,764.50"), [*AGENDA, _day("$10,764.50")])) == ("link", "amount", (63,), None)
    _refusals(monkeypatch, "consent_document")
    assert _one(walk.format("Sistah Strut", "$10,000.00"), [*AGENDA, _day("$10,000.00")]).method == "amount"


def test_a_round_amount_beside_one_of_the_items_own_names_it():
    both = {**_day("$10,000.00"), "description": _day("$10,000.00")["description"] + " [$4,321.09]"}
    body = "BE IT RESOLVED that $10,000.00 and $4,321.09 be paid for health, wellness and interactive games, a public purpose."
    assert _shape(_one(body, [*AGENDA, both])) == ("link", "amount", (63,), None)


# --- The item the rules of the matter name ------------------------------------------------------------

ADOPT = ("An Ordinance “TO ADOPT THE {} FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012,” as presented by the Mayor on May 10, "
         "2011.")
FUEL = ("AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012, as presented by the Mayor on May 10, "
        "2011, and made a part hereof. Appropriations: Debt Service 716,150.00")
NOTES = " (Submitted by Councilor Williams, Chairman, Administration and Technology Committee) (Recommended by the Finance Director)"
# The Fuel Tax Fund's item carries the agenda's notes, which the minutes do not print; the Debt Service Fund's carries none.
BUDGETS = [item(64, 1, ADOPT.format("DEBT SERVICE")), item(65, 2, ADOPT.format("FUEL TAX") + NOTES)]


def test_an_item_the_lead_of_its_words_names_gives_way_to_the_one_its_matter_names(monkeypatch):
    from docket.analysis import vote_item_match

    fuel = _one(FUEL, BUDGETS, kind="ordinance")
    assert _shape(fuel) == ("link", "text+fact", (65,), None) and fuel.evidence.endswith("of the telling pairs")
    monkeypatch.setattr(vote_item_match, "MATTER_RULES", ())
    assert _shape(_one(FUEL, BUDGETS, kind="ordinance")) == ("link", "text", (64,), None)


def test_an_item_an_amount_names_gives_way_too_and_so_do_all_the_units_votes(monkeypatch):
    from docket.analysis import vote_item_match

    # The budget ordinance that pays for an agreement prints its sum; the agreement's own item does not.
    agreement = ("A Resolution authorizing the Mayor to execute an agreement with SanGuard Services to provide ordinary public safety "
                 "and security in and around Railroad Park at the expense of the City for one year.")
    items = [item(66, 1, "An Ordinance appropriating $219,876.00 to Railroad Park security per agreement."), item(67, 2, agreement)]
    text = ("REGULAR MEETING\n" + document("100-16", agreement + " The sum is $219,876.00.", moved=UC, declared=UC_DECLARED) + SAID
            + motion("that the resolution be reconsidered", "the motion to reconsider adopted"))
    assert [_shape(proposal) for proposal in _propose(text, items)] == [("link", "text+body", (67,), None)] * 3
    monkeypatch.setattr(vote_item_match, "MATTER_RULES", ("text+fact",))
    assert [_shape(proposal) for proposal in _propose(text, items)] == [("link", "amount", (66,), None)] * 3


def test_an_amount_of_a_second_document_in_the_unit_names_that_documents_votes_still():
    # A budget ordinance printed with no introduction after the agreement's vote, which the reader joins to the agreement (clip
    # 1047, 2017-06-13): its sum names its own item, and most of the unit's words are the agreement's.
    agreement = ("A Resolution authorizing the Mayor to execute a Project Agreement with the Humane Society for the ownership of the "
                 "Trinity Steel site on Sixth Avenue, and to lend the credit of the City in aid of its shelter and clinic.")
    items = [item(66, 1, "An Ordinance appropriating $654,785.86 to Legion Field improvements from various parks."), item(67, 2, agreement)]
    second = "JUN 13 2017 120\nAmount\nORDINANCE NO. 17-78\nVarious parks to Legion Field improvements $654,785.86\n"
    text = "REGULAR MEETING\n" + document("100-16", agreement) + second + SAID
    assert [_shape(proposal) for proposal in _propose(text, items)] == [
        ("unlinked", None, (), "token_after_vote"), ("link", "amount", (66,), None)]


def test_a_case_number_gives_way_to_nothing():
    zoned = [item(68, 1, "An Ordinance to change zone district boundaries from low density residential to commercial, filed by the "
                         "owner of both lots, Case No. ZAC2016-00012."), SUMMIT]
    body = FLOOR.format("Economic Development Summit at the Sheraton") + " Case No. ZAC2016-00012."
    assert _shape(_one(body, zoned)) == ("link", "case_number", (68,), None)


# --- The document the consent agenda's vote adopted ----------------------------------------------------

LICENCE = ("A Resolution relative to the application of Ascension Management for a Special Events License to be used at the Taste of "
           "Fourth Avenue Jazz Festival on September 27, 2008, at 1701 Fourth Avenue North.")
JAZZ = ("BE IT RESOLVED that the Taste of Fourth Avenue Jazz Festival on September 27, 2008 at Fourth Avenue North is a worthy event "
        "and the application of funds to it a public purpose.")


def _jazz(*consent: str, after: str, **more):
    return _propose("REGULAR MEETING\n" + _block(*consent) + after, [*AGENDA, item(69, 8, LICENCE, **more)])


def test_an_item_whose_document_the_consent_vote_adopted_is_not_the_item_of_a_like_document(monkeypatch):
    block, jazz = _jazz(LICENCE, after=document("300-16", JAZZ))
    assert _shape(jazz) == ("unlinked", None, (), "consent_document")
    assert jazz.evidence.startswith("item 69 at 0.") and " in the consent vote's RESOLUTION NO. 200-16: " in jazz.evidence
    assert [found.item_id for found in block.stretch] == [69]
    # With its document nowhere else the item is what the words name.
    _block_vote, jazz = _jazz(PAVING, after=document("300-16", JAZZ))
    assert _shape(jazz) == ("link", "text", (69,), None)
    _refusals(monkeypatch, "no_own_name", "thin_text", "series_differs")
    assert _shape(_jazz(LICENCE, after=document("300-16", JAZZ))[1]) == ("link", "text", (69,), None)


def test_a_document_printed_again_and_voted_on_by_itself_keeps_its_item():
    block, licence = _jazz(LICENCE, after=document("300-16", LICENCE))
    assert _shape(licence) == ("link", "text", (69,), None) and block.stretch == ()


def test_a_motion_on_an_item_the_consent_vote_adopted_keeps_it():
    named = motion("that “a Resolution relative to the application of Ascension Management for a Special Events License at the Taste of "
                   "Fourth Avenue Jazz Festival” be reconsidered", "the motion to reconsider adopted")
    assert _shape(_jazz(LICENCE, after=named)[1]) == ("link", "text", (69,), None)


def test_the_rules_of_the_matter_are_refused_so_too():
    items = [*AGENDA, item(69, 8, LICENCE + LONG_NOTES)]
    text = "REGULAR MEETING\n" + _block(LICENCE) + document("300-16", JAZZ)
    assert _shape(_propose(text, items)[1]) == ("unlinked", None, (), "consent_document")
    assert _shape(_propose(text.replace(LICENCE, PAVING), items)[1]) == ("link", "text+body", (69,), None)


def test_an_item_a_token_named_is_not_refused_for_its_like():
    paid = LICENCE + " The fee is $219.10."
    text = "REGULAR MEETING\n" + _block(paid) + document("300-16", "BE IT RESOLVED that $219.10 be paid for the Jazz Festival licence.")
    assert _shape(_propose(text, [*AGENDA, item(69, 8, paid)])[1]) == ("link", "amount", (69,), None)


# --- The switch, and the development meetings in the tree -------------------------------------------------


def test_the_reasons_and_their_switch():
    from docket.analysis import vote_item_match

    assert vote_item_match.REASONS[-2:] == ("no_own_name", "consent_document")
    assert vote_item_match.REFUSALS == ("no_own_name", "consent_document", "thin_text", "series_differs")


def test_no_link_of_the_development_meetings_in_the_tree_is_refused_for_either_reason(monkeypatch):
    after = {clip: [_shape(proposal) for proposal in _propose(*_fixture(clip))] for clip in DEVELOPMENT}
    _refusals(monkeypatch, "thin_text", "series_differs")
    assert {clip: [_shape(proposal) for proposal in _propose(*_fixture(clip))] for clip in DEVELOPMENT} == after
    assert sum(shape[0] == "link" for shapes in after.values() for shape in shapes) > 150


# --- The words many items share ----------------------------------------------------------------------


def _script():
    spec = importlib.util.spec_from_file_location("count_item_words", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_word_is_counted_once_an_item_by_its_matter_without_a_plurals_s():
    meetings = [[item(1, 1, "A Resolution on parks, a park and Parks for $1,000.00 and $1,000.00 (Submitted by the Mayor)"),
                 item(2, 1, "A Resolution on the same item's second row")],
                [item(3, 1, "A Resolution on Park 7"), {**item(4, 2, ""), "title": "CONSENT AGENDA", "printed_number": None, "marker": None}]]
    items, words, amounts = _script().count(meetings)
    assert items == 2 and words["park"] == 2 and words["resolution"] == 2 and words["row"] == 1
    assert words["mayor"] == words["parks"] == words["consent"] == 0 and amounts == {"1000.00": 1}


def test_the_module_holds_what_stands_in_as_many_items_as_the_script_says():
    written = _script().module_text(12345, {"park": 3, "lot": 2, "7": 9, "3rd": 9}, {"1000.00": 2, "5.00": 1}, 3, 2)
    namespace: dict = {}
    exec(written, namespace)
    assert (namespace["COMMON_WORDS"], namespace["COMMON_AMOUNTS"]) == ({"park"}, {"1000.00"})
    assert "12,345 items" in written and "3 or more" in written


def test_the_module_in_the_tree_is_the_scripts():
    from docket.analysis import item_words

    assert item_words.COMMON_WORDS >= {"resolution", "birmingham", "purpose", "event", "goodwill", "district", "citizen"}
    assert not item_words.COMMON_WORDS & {"summit", "sheraton", "titusville", "epa", "legion", "fuel"}
    assert item_words.COMMON_AMOUNTS >= {"10000.00", "500.00"} and "10764981.00" not in item_words.COMMON_AMOUNTS
    assert "docs/research/2027-01-01-vote-links-finish/count_item_words.py" in item_words.__doc__
