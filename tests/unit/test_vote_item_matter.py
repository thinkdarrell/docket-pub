"""The rules of an item's matter in docket.analysis.vote_item_match: what names an item for a unit that no token
and no lead by the item's whole text named one for.

Plan `birmingham-vote-rulings`, the rules milestone. The matter of an item is its text less what the agenda prints
beside it (its marker, who submitted it, the next section's headings). Five rules read it, each under a method of
its own and none switched on: `text+motion`, `amount+fund`, `text+account`, `text+body`, `text+fact`. The texts are
built from the sentences the clerk and the agenda print; the meetings at the foot are development meetings whose
files the matcher's own tests hold. `tests/unit/test_vote_item_match.py` tests the rules before these, with these
off. The module's names are read inside each test, so the file collects before the rules exist.
"""

from __future__ import annotations

from dataclasses import astuple

import pytest

from tests.unit.test_vote_item_match import (
    AGENDA,
    KENNEL,
    LIBRARY,
    LIKE,
    PAVING,
    ROLL,
    SAID,
    UC,
    UC_DECLARED,
    _block,
    _fixture,
    _meeting,
    _one,
    _propose,
    _shape,
    document,
    item,
    tally,
)

RULES = ("text+motion", "amount+fund", "text+account", "text+body", "text+fact")
NO_CANDIDATE, TWO_OR_MORE = ("unlinked", None, (), "no_candidate"), ("unlinked", None, (), "two_or_more")
# Meetings of the development half whose minutes and item lines are in the tree.
DEVELOPMENT = ("944", "1602", "468", "451", "470", "980", "992", "943", "937", "477", "971", "448", "483", "485",
               "950", "997", "1009", "1532", "1440", "714")


def _only(monkeypatch, *rules: str) -> None:
    """Leave these rules of an item's matter in force and no other."""
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "MATTER_RULES", rules)


def test_the_rules_have_methods_of_their_own_and_none_is_switched_on():
    from docket.analysis import vote_item_match
    from docket.services.vote_passage_rematch import METHODS_ON

    assert vote_item_match.MATTER_RULES == RULES == vote_item_match.METHODS[-5:]
    assert not set(RULES) & METHODS_ON


# --- The matter of an item ---------------------------------------------------------------------


@pytest.mark.parametrize("printed, matter", [
    ("A Resolution to buy a lot. (Submitted by the Mayor) (Recommended by the Director of Finance)**", "A Resolution to buy a lot."),
    ("A Resolution to buy a lot. (No Recommendation by the Public Safety Committee) (Deferred from 2/21/17 to 3/7/17)",
     "A Resolution to buy a lot."),
    ("An Ordinance on lots. [First Reading] (Submitted by Councilor Hoyt, Chairman,", "An Ordinance on lots."),
    ("P ITEM 9. An Ordinance on lots.", "An Ordinance on lots."),
    ("ADDENDUM ITEM 53. A Resolution to buy a lot.", "A Resolution to buy a lot."),
    ("ITEM 71. ADDENDUM An Ordinance on lots.", "An Ordinance on lots."),
    ("(ph) ITEM 43. A Resolution to buy a lot.", "A Resolution to buy a lot."),
    ("ITEM 24. ITEM 24. An Ordinance on lots.", "An Ordinance on lots."),
    ("CONSENT ITEM 19.", ""),
    ("WITHDRAWN ADDENDUM ITEM 54. A Resolution on a contract.", "A Resolution on a contract."),
    ("ITEM 27. WITHDRAWN A Resolution on a contract.", "A Resolution on a contract."),
    ("An Ordinance on lots. [Second Reading]", "An Ordinance on lots."),
    ("An Ordinance on lots. [Third Reading]", "An Ordinance on lots."),
    ("An Ordinance on lots. (Held Over From 1/11/11 to 1/18/11)", "An Ordinance on lots."),
    ("A Resolution setting a hearing. (Submitted by the Mayor) CONSIDERATION OF CONSENT AGENDA\nAll items are routine.",
     "A Resolution setting a hearing."),
    ("A Resolution setting a hearing. ANNOUNCEMENT OF BOARDS AND AGENCIES EXPIRATIONS", "A Resolution setting a hearing."),
    ("A Resolution setting a hearing. STATEMENT OF CONDUCT OF BUSINESS", "A Resolution setting a hearing."),
    ("A Resolution on terms. MINUTES NOT READY: August 13", "A Resolution on terms."),
    ("A Resolution on terms. COMMUNICATIONS FROM THE MAYOR", "A Resolution on terms."),
    ("A Resolution on a license. This is a public hearing item. Any persons who wish to speak may join the meeting.",
     "A Resolution on a license."),
    ("A Resolution (1) finding that Item 4 was held over (2) in consideration of a lot.",
     "A Resolution (1) finding that Item 4 was held over (2) in consideration of a lot."),
])
def test_an_items_matter_is_its_text_less_what_the_agenda_prints_beside_it(printed, matter):
    from docket.analysis.vote_item_match import _items

    (only,) = _items([{**item(1, 1, printed), "title": "ITEM 1."}])
    assert " ".join(only.matter.replace("**", " ").split()) == matter
    assert only.text == printed


# --- `text+body`: one item leads by its matter ---------------------------------------------------

NOTES = (" (Submitted by Councilor Williams, Chairman, Public Safety Committee, and Councilor Tate, Chairperson, Economic "
         "Development and Tourism Committee) (No Recommendation by the Public Safety Committee) (Recommended by the "
         "Director of Planning, Engineering and Permits and the Acting Chief Financial Officer) (Deferred from 4/6/21 to "
         "4/13/21)")
CTOWN = ("BE IT RESOLVED by the Council that the application submitted by C Town, Inc. to the City, dated August 4, "
         "2020 for the transfer of an Off Premise Retail Beer and Table Wine License to be used at C Town, 4010 Messer "
         "Airport Hwy., Ste B, be and the same is hereby approved")
LICENSE = item(51, 4, "A Resolution relative to the application of C Town, Inc. for the transfer of an Off Premise Beer "
                      "and Wine License to be used at C Town, 4010 Messer Airport Highway Suite B." + NOTES)


def test_an_item_held_under_the_floor_by_the_agendas_notes_on_it_is_named_by_its_matter(monkeypatch):
    proposal = _one(CTOWN, [*AGENDA, LICENSE])
    assert _shape(proposal) == ("link", "text+body", (51,), None)
    assert proposal.evidence == "0.860 over 0.155, 19 of its 29 own pairs"
    _only(monkeypatch, "text+motion", "amount+fund", "text+account", "text+fact")
    without = _one(CTOWN, [*AGENDA, LICENSE])
    assert _shape(without) == NO_CANDIDATE and without.candidates == proposal.candidates


def test_every_vote_of_a_unit_takes_the_item_its_matter_names():
    text = "REGULAR MEETING\n" + document("100-16", CTOWN, moved=UC, declared=UC_DECLARED) + SAID
    first, second = _propose(text, [*AGENDA, LICENSE])
    assert _shape(first) == _shape(second) == ("link", "text+body", (51,), None)


TEN = "alfa bravo charlie delta echo foxtrot golf hotel india juliet"
OWN_TEN = [{**item(61, 1, TEN + NOTES)}, item(62, 2, "kilo lima mike november oscar papa quebec romeo sierra tango")]


def test_the_matter_must_reach_the_floor_and_lead_by_the_lead():
    # Five of its ten words, side by side: the floor. Four: under it.
    assert _shape(_one("alfa bravo charlie delta echo", OWN_TEN)) == ("link", "text+body", (61,), None)
    assert _shape(_one("alfa bravo charlie delta", OWN_TEN)) == NO_CANDIDATE
    # Five against four of the other's ten is no lead; and neither item's own pairs reach the share that tells like items.
    assert _shape(_one("alfa bravo charlie delta echo kilo lima mike november", OWN_TEN)) == TWO_OR_MORE[:3] + ("no_candidate",)


def test_an_item_whose_words_stand_apart_is_not_its_matter():
    # The ten words are all there and no two of them side by side as the item prints them: a like resolution from
    # the floor. Two of the nine own pairs are too few, and three are enough.
    apart = "juliet india hotel golf foxtrot echo delta charlie bravo alfa"
    assert _shape(_one(apart, OWN_TEN)) == NO_CANDIDATE
    assert _shape(_one("alfa bravo charlie echo delta golf foxtrot", OWN_TEN)) == NO_CANDIDATE
    assert _shape(_one("alfa bravo charlie delta foxtrot echo", OWN_TEN)) == ("link", "text+body", (61,), None)


def test_an_item_of_few_pairs_of_its_own_needs_more_than_half_of_them():
    # `west annex` stands in two items, so the first has two pairs of its own, `repaint the` and `the west`.
    like = [item(61, 1, "repaint the west annex" + NOTES), item(62, 2, "kilo lima mike november west annex oscar papa")]
    assert _shape(_one("repaint the west annex", like)) == ("link", "text+body", (61,), None)
    assert _shape(_one("annex west, repaint the", like)) == NO_CANDIDATE


def test_an_item_that_holds_its_marker_and_no_words_is_no_second():
    # `CONSENT ITEM 19.` and `ADDENDUM ITEM 25.`: a passage that prints the words `consent` and `item` holds both whole.
    stubs = [item(71, 19, "CONSENT ITEM 19."), item(72, 25, "ADDENDUM ITEM 25.")]
    body = PAVING.replace("paving agreement", "consent addendum item 19 of 25, the paving agreement")
    assert _shape(_one(body, [*AGENDA, *stubs])) == ("link", "text+body", (11,), None)
    assert _shape(_one("consent addendum item 19 of 25", stubs)) == TWO_OR_MORE


def test_an_item_of_another_case_number_or_another_series_is_not_taken():
    zoning = item(81, 4, "A Resolution to reconsider the zoning of Cahaba Road, Case No. ZAC2008-00022" + NOTES)
    body = "A Resolution to reconsider the zoning of Cahaba Road"
    assert _shape(_one(body + ", Case No. ZAC2008-00054", [*AGENDA, zoning])) == NO_CANDIDATE
    assert _shape(_one(body, [*AGENDA, zoning])) == ("link", "text+body", (81,), None)
    bonds = item(82, 4, "An Ordinance to issue the refunding bonds of the parkway, Series 2014-C" + NOTES)
    body = "An Ordinance to issue the refunding bonds of the parkway"
    assert _shape(_one(body + ", Series 2014-D", [*AGENDA, bonds])) == NO_CANDIDATE
    assert _shape(_one(body + ", Series 2014-C", [*AGENDA, bonds])) == ("link", "text+body", (82,), None)


def test_an_item_the_agenda_prints_withdrawn_is_not_taken_and_still_stands_beside_a_like_one():
    withdrawn = {**LICENSE, "title": "WITHDRAWN ITEM 4."}
    assert _shape(_one(CTOWN, [*AGENDA, withdrawn])) == NO_CANDIDATE
    # Beside it an item like it: the passage is on the withdrawn one, and the like one is not taken in its place.
    other = item(52, 5, LICENSE["description"].replace("C Town, 4010 Messer Airport Highway Suite B",
                                                       "C Store, 1316 Bessemer Road"))
    assert _shape(_one(CTOWN, [*AGENDA, withdrawn, other])) == NO_CANDIDATE


# --- `text+fact`: several items alike, told apart by what one of them alone prints -----------------


def _title(fund: str) -> str:
    return (f"AN ORDINANCE TO ADOPT THE {fund} FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2026 BE IT ORDAINED by "
            f"the Council of the City of Birmingham that the {fund.title()} Fund Budget, as presented by the Mayor on May "
            f"20, 2025, attached hereto, be and the same is hereby adopted as the {fund.title()} Fund Budget")


def _adopts(item_id: int, number: int, fund: str) -> dict:
    return item(item_id, number, f"An Ordinance “TO ADOPT THE {fund} FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, "
                                 "2026,” as presented by the Mayor on May 20, 2025. (Submitted by the Mayor)")


FUNDS = [_adopts(91, 1, "CORRECTIONS"), _adopts(92, 2, "FUEL TAX"), _adopts(93, 3, "BIRMINGHAM")]


def test_like_titles_are_told_apart_by_the_words_side_by_side_that_one_of_them_prints(monkeypatch):
    # Every passage prints `Birmingham`, so the Birmingham Fund's one telling word is always held and the series
    # rule has no lead; `birmingham fund` side by side is printed by its own document alone.
    for fund, item_id in (("CORRECTIONS", 91), ("FUEL TAX", 92), ("BIRMINGHAM", 93)):
        proposal = _one(_title(fund), FUNDS, kind="ordinance")
        assert _shape(proposal) == ("link", "text+fact", (item_id,), None), fund
        assert proposal.evidence == "1.000 over 0.000 of the telling pairs"
    _only(monkeypatch, "text+motion", "amount+fund", "text+account", "text+body")
    assert _shape(_one(_title("CORRECTIONS"), FUNDS, kind="ordinance")) == TWO_OR_MORE


def test_a_document_that_prints_the_telling_words_of_two_like_items_is_given_neither():
    both = _title("CORRECTIONS") + " with a transfer to the Fuel Tax Fund"
    assert _shape(_one(both, FUNDS, kind="ordinance")) == TWO_OR_MORE
    assert _shape(_one(_title("DEBT SERVICE"), FUNDS[:2], kind="ordinance")) == TWO_OR_MORE


def test_two_items_of_one_matter_cannot_be_told_apart_whatever_the_notes_say():
    twice = [_adopts(91, 1, "CORRECTIONS"), _adopts(92, 2, "CORRECTIONS")]
    twice[1] = {**twice[1], "description": twice[1]["description"].replace("by the Mayor)", "by the City Attorney)")}
    assert _shape(_one(_title("CORRECTIONS"), twice, kind="ordinance")) == TWO_OR_MORE
    # Nor is a third item beside them told from the two, though the passage prints its telling pairs: the series rule's caution.
    assert _one(_title("FUEL TAX"), [*twice, _adopts(93, 3, "FUEL TAX")], kind="ordinance").method != "text+fact"


def _stem(*tails: str) -> list[dict]:
    """Two items of one long text that differ in the words given."""
    return [item(100 + n, n, f"{LIKE}, {tail}") for n, tail in enumerate(tails, start=1)]


def test_the_share_of_the_telling_pairs_and_its_lead_are_the_series_rules():
    # Five telling pairs each: `code alfa`, `alfa bravo`, ... Three of five are the share, and two are not.
    like = _stem("alfa bravo charlie delta echo", "golf hotel india juliet kilo")
    assert _shape(_one(f"{LIKE} alfa bravo charlie", like)) == ("link", "text+fact", (101,), None)
    assert _shape(_one(f"{LIKE} alfa bravo", like))[1] != "text+fact"
    # Four of five against two of five lead by more than the lead; against three of five they do not.
    held = f"{LIKE} alfa bravo charlie delta"
    assert _shape(_one(f"{held} golf hotel india", like)) == ("link", "text+fact", (101,), None)
    assert _shape(_one(f"{held} golf hotel india juliet", like))[1] != "text+fact"


def test_a_like_item_of_another_series_designation_is_not_taken():
    # The passage prints everything that tells the first item but its letter.
    like = _stem("by warrants of the first lien, Series 2020-A", "by bonds of the second lien, Series 2020-C")
    assert _shape(_one(f"{LIKE} by warrants of the first lien, Series 2020-B", like))[1] != "text+fact"
    assert _shape(_one(f"{LIKE} by warrants of the first lien, Series 2020-A", like)) == ("link", "text+fact", (101,), None)


# --- `text+motion`: a bare motion is read in its own words ------------------------------------------

BINGO = [item(110 + n, n, f"A Resolution relative to the application of {who} for a Class II Bingo Permit to be used at "
                          f"{where}, Birmingham, and the hearing of all interested parties." + NOTES)
         for n, (who, where) in enumerate((("the Elks Lodge", "6815 Second Avenue South"),
                                           ("the Dannon Project", "2708 Temple Drive"),
                                           ("Freedom Rain", "6434 First Avenue North")), start=1)]


def _deferrals(*orders: int) -> str:
    """Matters deferred with no roll call, and the last of them by one."""
    matters = [BINGO[n]["description"].split(" (Submitted")[0] for n in orders]
    quiet = "".join(f"Councilmember Abbott made a motion which was seconded by Councilmember Austin and adopted that, "
                    f"“{matter}” be deferred.\n" for matter in matters[:-1])
    return ("REGULAR MEETING\nTHE FOLLOWING MATTERS WERE DEFERRED:\n" + quiet
            + f"Councilmember Abbott made a motion that “{matters[-1]}” be deferred until November 3{ROLL}"
            + tally("the motion to defer adopted"))


def test_a_bare_motion_takes_the_matter_it_moves_and_not_one_disposed_of_before_it(monkeypatch):
    for orders, item_id in (((0, 1, 2), 113), ((2, 1, 0), 111), ((0, 2, 1), 112)):
        (proposal,) = _propose(_deferrals(*orders), BINGO)
        assert _shape(proposal) == ("link", "text+motion", (item_id,), None)
    _only(monkeypatch, "amount+fund", "text+account", "text+body", "text+fact")
    (proposal,) = _propose(_deferrals(0, 1, 2), BINGO)
    assert proposal.kind == "unlinked"


def test_a_bare_motion_whose_own_words_name_no_item_is_given_none_of_the_matters_before_it():
    matter = BINGO[0]["description"].split(" (Submitted")[0]
    text = ("REGULAR MEETING\nTHE FOLLOWING MATTERS WERE DEFERRED:\nCouncilmember Abbott made a motion which was seconded "
            f"by Councilmember Austin and adopted that, “{matter}” be deferred.\nCouncilmember Abbott made a motion "
            f"that a study of parade routes be deferred{ROLL}" + tally("the motion to defer adopted"))
    like = [BINGO[0], *AGENDA]
    (proposal,) = _propose(text, like)
    assert proposal.kind == "unlinked"
    # The same words under a document's own introduction are that document's.
    assert _shape(_one(matter, like)) == ("link", "text+body", (111,), None)


# --- `amount+fund`: a budget's amendment by its fund and its sum ------------------------------------


def _amends(fund: str, amount: str, *, more: str = "") -> str:
    return (f"AN ORDINANCE TO FURTHER AMEND THE {fund} FUND BUDGET BE IT ORDAINED by the Council that the budget be "
            f"amended as follows: FP P uE E nP P d1 1 1 4 4{more} Recommendation by the Mayor: I recommend the above "
            f"appropriation in the amount of ${amount}. Certification of the Director of Finance: there is available "
            f"in the budget ${amount} unencumbered")


def _amendment(item_id: int, number: int, fund: str, amount: str, what: str) -> dict:
    return item(item_id, number, f"An Ordinance “TO FURTHER AMEND THE {fund} FUND BUDGET” for the fiscal year ending "
                                 f"June 30, 2019, by transferring ${amount} from {what} for repairs and replacement "
                                 "under the awards received. (Submitted by the Mayor)")


STATION, LIBRARIES = "Fire Station Eight Kingston", "Powderly Library Improvements"
AMENDMENTS = [_amendment(121, 1, "CAPITAL", "50,000.00", STATION), _amendment(122, 2, "CAPITAL", "18,181.00", LIBRARIES),
              _amendment(123, 3, "GRANTS", "50,000.00", "the Library Services Act")]


def test_a_budgets_amendment_is_told_by_its_fund_and_the_sum_the_mayor_recommends(monkeypatch):
    # $50,000.00 stands in two items and the Capital Fund in two: one holds both.
    for fund, amount, item_id in (("CAPITAL", "50,000.00", 121), ("CAPITAL", "18,181.00", 122), ("GRANTS", "50,000.00", 123)):
        proposal = _one(_amends(fund, amount), AMENDMENTS, kind="ordinance")
        if item_id == 122:      # a sum that stands in one item is the amount rule's, which is asked first
            assert proposal.method == "amount" and proposal.item_ids == (122,)
        else:
            assert _shape(proposal) == ("link", "amount+fund", (item_id,), None)
            assert proposal.evidence == f"50000.00 in the {fund} Fund"
    _only(monkeypatch, "text+motion", "text+account", "text+body", "text+fact")
    assert _one(_amends("CAPITAL", "50,000.00"), AMENDMENTS, kind="ordinance").method != "amount+fund"


@pytest.mark.parametrize("body", [
    _amends("CAPITAL", "9,100.00"),                                          # no item holds the sum
    _amends("DONATIONS", "50,000.00"),                                       # no item amends the fund
    _amends("CAPITAL", "9,100.00", more=" Fire Station 50,000.00 $50,000.00"),       # a line of the table, not the sum
    _amends("CAPITAL", "50,000.00").replace("FURTHER AMEND", "ADOPT"),               # no amendment
    _amends("CAPITAL", "50,000.00").replace("BE IT ORDAINED", "BE IT RESOLVED"),     # no ordinance's title
])
def test_what_is_not_an_amendment_of_an_items_fund_by_its_sum(body):
    assert _one(body, AMENDMENTS, kind="ordinance").method != "amount+fund"


def test_two_items_of_one_fund_and_one_sum_or_one_withdrawn_name_nothing():
    twice = [*AMENDMENTS, _amendment(124, 4, "CAPITAL", "50,000.00", LIBRARIES)]
    assert _one(_amends("CAPITAL", "50,000.00"), twice, kind="ordinance").method != "amount+fund"
    gone = [{**AMENDMENTS[0], "title": "WITHDRAWN ITEM 1."}, *AMENDMENTS[1:]]
    assert _one(_amends("CAPITAL", "50,000.00"), gone, kind="ordinance").method != "amount+fund"


@pytest.mark.parametrize("words", [
    "I recommend the above appropriation in the amount of $50,000.00",
    "there is available in the Capital Fund Budget of the City of Birmingham $50,000.00 unencumbered",
    "sufficient to meet the additional appropriation of $50,000.00 provided for in the proposed ordinance",
])
def test_the_sum_is_the_mayors_or_the_director_of_finances(words):
    body = "AN ORDINANCE TO AMEND THE CAPITAL FUND BUDGET BE IT ORDAINED as follows: " + words
    assert _shape(_one(body, AMENDMENTS, kind="ordinance")) == ("link", "amount+fund", (121,), None)


# --- `text+account`: the employees' expense accounts --------------------------------------------------


def _approves(kind: str, who: str) -> str:
    return (f"BE IT RESOLVED by the Council of the City of Birmingham that the employee {kind} accounts of the following be "
            f"and the same is hereby approved for payment: {who}, Officer, Police Department, Florence, $835.90, to "
            "attend a Basic Crime Scene School")


ITEMIZED = item(131, 5, "A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) "
                        "(Recommended by the Director of Finance)**")
ADVANCED = item(132, 6, "A Resolution approving the advanced expense accounts of city employees. (Submitted by the Mayor) "
                        "(Recommended by the Director of Finance)**")
NAMED = item(133, 7, "A Resolution approving the following Expense Accounts: (Submitted by the Mayor)** Iris Kimbrough, "
                     "Committee Assistant, Montgomery, Alabama, $280.25")
ACCOUNTS = [*AGENDA, ITEMIZED, ADVANCED, NAMED]


@pytest.mark.parametrize("kind, item_id", [
    ("expense", 131), ("‘EXPENSE’", 131), ("‘ADVANCE’", 132), ("‘‘ADVANCE”", 132), ("estimated expense", 132)])
def test_the_one_item_of_the_employees_accounts_of_a_kind_is_the_resolutions(monkeypatch, kind, item_id):
    proposal = _one(_approves(kind, "Darryl Thomas"), ACCOUNTS)
    assert _shape(proposal) == ("link", "text+account", (item_id,), None)
    assert proposal.evidence == f"the one item of employees' {'expense' if item_id == 131 else 'advance'} accounts"
    _only(monkeypatch, "text+motion", "amount+fund", "text+body", "text+fact")
    assert _one(_approves(kind, "Darryl Thomas"), ACCOUNTS).method != "text+account"


def test_an_estimated_account_of_the_agenda_is_an_advance_and_a_plain_one_an_expense():
    estimated = {**ADVANCED, "description": ADVANCED["description"].replace("advanced", "estimated")}
    assert _one(_approves("‘ADVANCE’", "Darryl Thomas"), [*AGENDA, ITEMIZED, estimated]).item_ids == (132,)
    plain = {**ITEMIZED, "description": ITEMIZED["description"].replace("itemized ", "")}
    assert _one(_approves("‘EXPENSE’", "Darryl Thomas"), [*AGENDA, plain, ADVANCED]).item_ids == (131,)


def test_the_accounts_rule_takes_nothing_where_there_may_be_another():
    body = _approves("expense", "Darryl Thomas")

    def took(items: list[dict]) -> bool:
        return _one(body, items).method == "text+account"

    assert took(ACCOUNTS)
    assert not took([*ACCOUNTS, {**ITEMIZED, "item_id": 134, "printed_number": "8", "position": 8}])     # two of the kind
    assert not took([*AGENDA, {**ITEMIZED, "is_consent": True}, ADVANCED, NAMED])          # adopted with the consent agenda
    assert not took([*AGENDA, {**ITEMIZED, "title": "WITHDRAWN ITEM 5."}, ADVANCED, NAMED])
    # An item that approves one person's account is no account of the employees', with the kind printed or without.
    named = {**NAMED, "description": NAMED["description"].replace("the following Expense", "the Expense")}
    assert took([*AGENDA, ITEMIZED, ADVANCED, named]) and not took([*AGENDA, ADVANCED, named])
    # Two resolutions of the kind in the minutes, and one of each kind.
    first, second = _propose(_meeting(body, _approves("expense", "Henry Irby")), ACCOUNTS)
    assert {first.method, second.method} & {"text+account"} == set()
    first, second = _propose(_meeting(body, _approves("‘ADVANCE’", "Henry Irby")), ACCOUNTS)
    assert [(p.method, p.item_ids) for p in (first, second)] == [("text+account", (131,)), ("text+account", (132,))]


def test_an_account_brought_by_unanimous_consent_is_no_item_of_the_agendas():
    body = _approves("expense", "Darryl Thomas")
    pair = document("100-16", body, moved=UC, declared=UC_DECLARED) + SAID
    assert all(p.method != "text+account" for p in _propose("REGULAR MEETING\n" + pair, ACCOUNTS))
    # And it does not stand in the way of the one that is.
    proposals = _propose("REGULAR MEETING\n" + pair + document("101-16", _approves("expense", "Henry Irby")), ACCOUNTS)
    assert [p.method == "text+account" for p in proposals] == [False, False, True]


# --- Beside the other rules ---------------------------------------------------------------------------


def test_a_token_and_a_lead_by_the_whole_text_are_asked_first():
    text = _meeting(PAVING, LIBRARY, KENNEL)
    assert [p.method for p in _propose(text, AGENDA)] == ["text"] * 3
    paid = [*AGENDA, {**LICENSE, "description": LICENSE["description"] + " $12,345.67"}]
    assert _one(CTOWN + " for $12,345.67", paid).method == "amount"


def test_what_order_and_the_series_rule_chose_gives_way(monkeypatch):
    # The series rule takes the Fuel Tax Fund by its two words; the rule of the matter takes it by its pairs.
    fuel = _title("FUEL TAX")
    assert _shape(_one(fuel, FUNDS[:2], kind="ordinance")) == ("link", "text+fact", (92,), None)
    # Agenda order takes the item between the neighbours' items, which is not the one the title names.
    rows = [AGENDA[0], FUNDS[2], AGENDA[1], FUNDS[0], AGENDA[2]]
    rows = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(rows, start=1)]
    text = _meeting(PAVING, _title("CORRECTIONS"), LIBRARY)
    assert _shape(_propose(text, rows)[1]) == ("link", "text+fact", (91,), None)
    _only(monkeypatch)
    assert _shape(_propose(text, rows)[1]) == ("link", "text+order", (93,), None)
    assert _shape(_one(fuel, FUNDS[:2], kind="ordinance")) == ("link", "text+series", (92,), None)


def test_the_consent_agendas_vote_keeps_an_item_a_rule_of_the_matter_names():
    # While the rules are off their items are suggestions, and the consent agenda's proposal, which is on, is what it was.
    consent = [{**row, "is_consent": True} for row in (LICENSE, item(53, 6, "A Resolution accepting a bid for mowers."))]
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a bid for mowers be accepted.") + document("300-16", CTOWN)
    block, license_vote = _propose(text, [*AGENDA, *consent])
    assert _shape(license_vote) == ("link", "text+body", (51,), None)
    assert _shape(block) == ("link", "consent_section", (51, 53), None) and block.evidence == "2 consent items"


def test_no_proposal_by_a_token_by_text_or_of_the_consent_vote_changes(monkeypatch):
    """Over the development meetings in the tree: what the rules before these give, they give still, to the letter."""
    meetings = {clip: _fixture(clip) for clip in DEVELOPMENT}
    with_rules = {clip: _propose(*meeting) for clip, meeting in meetings.items()}
    _only(monkeypatch)
    before = {clip: _propose(*meeting) for clip, meeting in meetings.items()}
    changed = []
    for clip in DEVELOPMENT:
        for old, new in zip(before[clip], with_rules[clip], strict=True):
            if astuple(old) == astuple(new):
                assert new.method not in RULES
                continue
            assert old.method in (None, "text+order", "text+series") and old.kind != "no_item"
            assert new.method in RULES and new.kind == "link" and new.reason is None and new.evidence
            assert (new.index, new.unit, new.candidates) == (old.index, old.unit, old.candidates)
            changed.append((clip, new.index))
    assert len(changed) > 10


def test_the_votes_of_clips_1440_and_1602_take_the_items_their_readers_gave():
    # Read twice, blind: the two licences of C Town and the club licence; the parking authority's appointment.
    for clip, expected in (("1440", {4: ("text+body", "4"), 5: ("text+body", "5"), 6: ("text+body", "6")}),
                           ("1602", {10: ("text+fact", "19")})):
        text, items = _fixture(clip)
        number = {row["item_id"]: row["printed_number"] for row in items}
        took = {p.index: (p.method, number[p.item_ids[0]]) for p in _propose(text, items) if p.index in expected}
        assert took == expected
