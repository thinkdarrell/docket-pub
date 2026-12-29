"""docket.analysis.vote_item_match: a vote's own passage set against its meeting's items.

Plan `birmingham-vote-linking-pilot-rematch`, M5. The two fixtures are tuning meetings of
the pilot: the minutes of clips 944 (2016-02-23) and 1602 (2022-10-25), which
`tests/unit/test_vote_passage.py` reads vote by vote, and beside each the lines the pilot's
item file holds for the meeting (`tests/fixtures/items/pilot/`). The expected items were
checked against the words of each passage and of each item. Everything else is a
constructed text, built from the sentences the clerk writes, with items built beside it.
The matcher is imported inside each test, so the file collects before the module exists.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MINUTES = ROOT / "tests" / "fixtures" / "minutes" / "pilot"
ITEMS = ROOT / "tests" / "fixtures" / "items" / "pilot"

FIXTURES = {
    "944": ("63c616ad677b7d689e27aa00dfe2491c68dbfd1c807a0b019543354c2a0e1cf4",
            "cafd7cc7250ec2fe8af9bcd6685ff45babc2a716b0cfd6968047f6d12ffc4ffc"),
    "1602": ("17c7f0d33171f9fe237f9622f6205d1ee64657cdceea66776446e9dcaddf3a8d",
             "3a1ff631e501200f6b7de9dadfce4277eea6e358aed97c073a340a52a328a8b5"),
    # M6: two more tuning meetings, for the kinds of miss the tuning reading found.
    "468": ("bb2a71cbe217c20745f118d76d7063d4777a01bdb399ee45dec69f565265ff89",
            "79b9cac193a7d37e87df7f6280cf53a4510aa8f7b494a98ebfd1748f8a027cf1"),
    "451": ("042ab0bea6f40d82dfed1ce9efe60472463008df4e3cb53cd6c289678950c372",
            "8a5f52f10c999e7f223b0034e1c280b69dea4dae48c7dea5fb788b3a23e8d09f"),
    # Plan `birmingham-vote-linking-fixes`, M2: the meetings that hold like items of one series. Clip 470
    # is a tuning meeting of 2010; clips 945, 993 and 1578 are held_out meetings of 2016 and 2022 that the
    # pilot's final sample read. The minutes are the pilot's cached texts and the item lines are cut from
    # the item files that plan's M1 wrote (`items-tuning.jsonl`, `items-held.jsonl`), whole.
    "470": ("5314255c78186d63f5b39210e534fda6d89d2ad7d2bc5e2103067c7f682f1639",
            "8e0b36bf63f7f4c04ec8a7a1826e6fe8827e77079aaba575aff7ab41c02bc023"),
    "945": ("e8922bcac4ec2161e4877df566bb3d52a43ce63e731b95f642b0f716313b678c",
            "d79abcc4436b5626da20cbb9033125f462bed7ff67bf41d87c5722f302d74bf9"),
    "993": ("be22c6a46dd5f97162cce147187e7733e5bc22dbbb5e44a5763ff80a2697c390",
            "0886788c41acf04c88013d7dbfd6ed8c8514e34f190b730714d6bb464ddfd5be"),
    "1578": ("55449d7804e7370218dc777789ea0ce2416cab24b6ae3162c9552833f0878602",
             "663d550d8af966962f39eaa25c69f2e813100851051d3c570664d7f412852399"),
    # Plan `birmingham-vote-linking-fixes`, M3: the meetings of the links by words alone that must go and
    # that must stay. Clips 980, 992, 943, 937, 477 and 971 are tuning meetings of 2016 and 2010; clips
    # 1003, 949 and 1541 are held_out meetings of 2016 and 2022 that the pilot's final sample read. The
    # minutes are the pilot's cached texts (clip 992's was in the tree already, the same bytes) and the
    # item lines are cut whole from the item files that plan's M1 wrote.
    "980": ("f6a1469a431378c2d23469728cd05ca1fe4cd8ff472f0b49c7954c1b8c1ecdd1",
            "58ad1c000bb6e499018699cbc7d5a756b56884ac8ad83ca0dfd8c449d46d3b94"),
    "992": ("90caf2d319f23d6d2e9c6ed3ed21c41f92f7b488bfd3dcf412d106730c7a24fe",
            "41869ec09bff511d4c6c08c9af4c111b0bdea7d595413c16880b496aca3bafc2"),
    "1003": ("2a5fb1ed79c15ee4b5c0b78ef0a93e86593ba692a52807995ec5909d09e0850d",
             "912fb67c9b97649cdd8f76f7e1c785fe068cfeac07ac378bb8da682b1a4abc0d"),
    "949": ("c1cd17db6fb47c775e1547a386dc6be59fcbab4ab4917aa0953cf18cf76b716f",
            "8f9a2725430d27844971651830ea2749911ef8abdd32aaf95063f697497accc1"),
    "943": ("6e88b15914b0ca4a2e0da27ffd81b2a0a35066de0be6b45a4aa081db5634fd33",
            "5375a68d0c88fed9d4b5f70aa098fc950d40a9f458ddbb7eeba72aff5011063f"),
    "937": ("3896d574b98816b8769fb5c9df902f2c740079d375ebacf29e0595bbbe01d424",
            "22e22e070d9abdf417fc8929a13dc5b1a77114f0b934717ecbb651c5a46bf48d"),
    "477": ("c11d28bf2a884108e2d3cc5ffd0433097c8abe7beebd085b780e75ac53625ff1",
            "6ae88f52598c0c0019945d65892ee91a48ae0d8319dc8431f03ff7cc95de4d1e"),
    "971": ("710847bc11ecad67c83326b1f3d9cf07e9bddd71998bd2ce332dc3d794765369",
            "462aae997eb20f8d00a4fe934204662538b36f6da1c35cf586a0578a6901cc8d"),
    "1541": ("a0bf18d0ab54833cd245c029c74f4139fcf436931abdbee4df252b0215c518f4",
             "1b20129f78294b44936d0d00ec062878eaceb7d5cfa59388c7cf1d536ddbef62"),
}
# Of the fixtures M2 of plan `birmingham-vote-linking-fixes` added: the bytes of the minutes and of the item lines.
BYTES = {"470": (120326, 10822), "945": (103151, 61873), "993": (246277, 114431), "1578": (43101, 31433),
         # M3 of the same plan.
         "980": (224367, 123655), "992": (250135, 143100), "1003": (137781, 68159), "949": (167027, 66766),
         "943": (75299, 55792), "937": (102978, 64606), "477": (95869, 55279), "971": (122206, 82123),
         "1541": (121539, 76832)}


def _fixture(clip: str) -> tuple[str, list[dict]]:
    minutes = (MINUTES / f"minutes-{clip}.txt").read_bytes()
    items = (ITEMS / f"items-{clip}.jsonl").read_bytes()
    assert hashlib.sha256(minutes).hexdigest() == FIXTURES[clip][0]
    assert hashlib.sha256(items).hexdigest() == FIXTURES[clip][1]
    assert BYTES.get(clip, (len(minutes), len(items))) == (len(minutes), len(items))
    return minutes.decode("utf-8"), [json.loads(line) for line in items.decode("utf-8").splitlines()]


def _propose(text: str, items: list[dict]):
    from docket.analysis.vote_item_match import propose_links
    from docket.analysis.vote_passage import read_passages

    return propose_links(read_passages(text), text, items)


# --- A constructed meeting -------------------------------------------------------------------

ANNOUNCED = "The vote was then announced by the City Clerk, whereupon the Presiding Officer\ndeclared "
TALLY = "the vote was as follows:\nAyes: Abbott, Austin, Hoyt\nNays: None\n"
ROLL = ", which motion was seconded by Councilmember Austin, and upon the roll being called, "


def tally(declared: str | None) -> str:
    return TALLY + (ANNOUNCED + declared + ".\n" if declared else "")


def document(number: str, body: str, *, kind: str = "resolution", moved: str = "moved its adoption",
             declared: str | None = None) -> str:
    """One document as the minutes print it, and the first vote on it."""
    declared = f"the {kind} adopted" if declared is None else declared
    return (f"The following {kind} was introduced by Councilmember Abbott:\n{kind.upper()} NO. {number}\n{body}\n"
            f"The {kind} was read by the City Clerk, whereupon Councilmember Abbott {moved}{ROLL}" + tally(declared))


def motion(words: str, declared: str) -> str:
    """A vote with no document introduced before it."""
    return f"Councilmember Abbott made a motion {words}{ROLL}" + tally(declared)


UC = "made a motion that unanimous consent be granted to adopt said resolution"
UC_DECLARED = "the motion to give unanimous consent for adoption of said resolution adopted"
SAID = motion("that said resolution be adopted", "said resolution adopted")


def item(item_id: int, number: int, text: str, *, marker: str | None = None, consent: bool = False,
         position: int | None = None) -> dict:
    marker = marker if marker is not None else ("CONSENT\t\tITEM %d." if consent else "ITEM %d.") % number
    return {"item_id": item_id, "printed_number": str(number), "marker": marker, "is_consent": consent,
            "title": f"{marker}\n{text[:60]}", "description": text, "position": position or number}


# Three documents whose words are their own, and the items that are theirs.
PAVING = "BE IT RESOLVED that the Mayor execute a paving agreement with Dunn Construction for Montclair Road."
LIBRARY = "BE IT RESOLVED that Harriet Quimby be appointed to the Library Board for a term of four years."
KENNEL = "BE IT RESOLVED that the kennel license of Barkley Boarding on Oporto Avenue be revoked."
AGENDA = [
    item(11, 1, "A Resolution authorizing the Mayor to execute a paving agreement with Dunn Construction for "
                "Montclair Road. (Submitted by the Mayor)"),
    item(12, 2, "A Resolution appointing Harriet Quimby to the Library Board for a term of four years. (Submitted by "
                "the Mayor)"),
    item(13, 3, "A Resolution revoking the kennel license of Barkley Boarding on Oporto Avenue. (Submitted by the "
                "Mayor)"),
]


def _shape(proposal) -> tuple:
    return (proposal.kind, proposal.method, proposal.item_ids, proposal.reason)


def test_every_vote_of_a_unit_takes_the_units_item():
    text = "REGULAR MEETING\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED) + SAID
    first, second = _propose(text, AGENDA)
    assert (first.index, first.unit, second.index, second.unit) == (0, 0, 1, 0)
    assert _shape(first) == ("link", "text", (11,), None)
    assert _shape(second) == ("link", "text", (11,), None)
    assert first.evidence == second.evidence and first.other_rows == ()


def test_an_amendment_and_a_deferral_take_their_documents_item():
    text = ("REGULAR MEETING\n"
            + document("100-16", PAVING, moved="made a motion to defer the resolution for one week",
                       declared="the motion to defer NOT adopted")
            + motion("to amend the resolution by striking Section 2", "the motion to amend adopted")
            + motion("that the resolution be reconsidered", "the motion to reconsider adopted")
            + SAID)
    proposals = _propose(text, AGENDA)
    from docket.analysis.vote_passage import read_passages

    assert [p.role for p in read_passages(text)] == ["defer", "amend", "reconsider", "adoption"]
    assert [_shape(p) for p in proposals] == [("link", "text", (11,), None)] * 4
    assert [p.unit for p in proposals] == [0, 0, 0, 0]


def test_the_votes_of_clip_944_that_amend_defer_and_reconsider_take_their_documents_item():
    text, items = _fixture("944")
    proposals = _propose(text, items)
    from docket.analysis.vote_passage import read_passages

    roles = [p.role for p in read_passages(text)]
    number = {row["item_id"]: row["printed_number"] for row in items}
    took = [(p.index, roles[p.index], p.unit, p.method, number[p.item_ids[0]]) for p in proposals
            if p.unit in (6, 9, 11, 15)]
    assert took == [
        # Ordinance No. 16-31, the Crossplex redevelopment agreement: item 16.
        (6, "defer", 6, "text", "16"), (7, "defer", 6, "text", "16"), (8, "adoption", 6, "text", "16"),
        # The two refunding resolutions, each amended and then adopted: items 19 and 20.
        (9, "amend", 9, "text", "19"), (10, "adoption", 9, "text", "19"),
        (11, "amend", 11, "text", "20"), (12, "adoption", 11, "text", "20"),
        # The lobbyist's contract, adopted, amended, adopted again and reconsidered: item 39.
        (15, "adoption", 15, "text", "39"), (18, "amend", 15, "text", "39"), (19, "adoption", 15, "text", "39"),
        (20, "reconsider", 15, "text", "39"), (21, "unanimous_consent", 15, "text", "39"),
    ]


def test_a_procedural_vote_takes_no_item():
    text = ("REGULAR MEETING\n" + document("100-16", PAVING)
            + motion("to go into Executive Session", "the motion to go into Executive Session adopted"))
    adopted, session = _propose(text, AGENDA)
    assert _shape(adopted) == ("link", "text", (11,), None)
    assert _shape(session) == ("no_item", None, (), "procedural")
    assert session.unit == -1 and session.evidence is None


def test_a_procedural_vote_whose_passage_introduces_a_document_takes_no_item_and_the_documents_vote_takes_it():
    # A motion to suspend the rules stands between a document's introduction and its vote.
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to suspend the rules to allow a citizen to speak", "the motion to suspend the rules adopted")
            + SAID)
    suspended, adopted = _propose(text, AGENDA)
    assert _shape(suspended) == ("no_item", None, (), "procedural")
    assert (adopted.unit, _shape(adopted)) == (0, ("link", "text", (11,), None))


# A floor motion in words the reader does not know: it is left `unknown`, in the unit of the
# document under debate (rows 103 and 104 of the reader's second sample).
CUT_OFF = motion("to cut off debate on Case No. ZAC2016-00009", "the motion adopted")
ZONING = item(14, 4, "An Ordinance to change zone district boundaries, Case No. ZAC2016-00009. (Submitted by the Mayor)")


def test_a_vote_of_role_unknown_is_unlinked_and_the_other_votes_of_its_unit_take_the_units_item():
    text = "REGULAR MEETING\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED) + CUT_OFF + SAID
    from docket.analysis.vote_passage import read_passages

    assert [(p.role, p.unit) for p in read_passages(text)] == [
        ("unanimous_consent", 0), ("unknown", 0), ("adoption", 0)]
    consent, cut_off, adopted = _propose(text, [*AGENDA, ZONING])
    assert _shape(cut_off) == ("unlinked", None, (), "role_unknown")
    assert cut_off.unit == 0
    # The case number stands in the floor motion's words alone: they are no part of the unit's text.
    assert _shape(consent) == ("link", "text", (11,), None)
    assert _shape(adopted) == ("link", "text", (11,), None)


def test_the_words_of_an_opening_vote_of_role_unknown_stay_in_its_units_text():
    # The floor motion is the first vote after the introduction, so the document is in its passage.
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to cut off debate", "the motion adopted") + SAID)
    from docket.analysis.vote_passage import read_passages

    assert [(p.role, p.unit, p.opens_document) for p in read_passages(text)] == [
        ("unknown", 0, True), ("adoption", 0, False)]
    cut_off, adopted = _propose(text, AGENDA)
    assert _shape(cut_off) == ("unlinked", None, (), "role_unknown")
    assert _shape(adopted) == ("link", "text", (11,), None)


def test_a_unit_of_one_vote_of_role_unknown_is_not_matched():
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to cut off debate", "the motion adopted"))
    (cut_off,) = _propose(text, AGENDA)
    assert _shape(cut_off) == ("unlinked", None, (), "role_unknown")


# --- The consent agenda ----------------------------------------------------------------------

BLOCK_INTRODUCED = ("The following resolutions and ordinances designated as Consent Agenda items were introduced by "
                    "Councilmember Abbott:\n")
BLOCK_MOVED = ("The resolutions and ordinances were read by the City Clerk, all public hearings having been announced, "
               "and unanimous consent having been previously granted, Councilmember Abbott made a motion to adopt the "
               "resolutions and ordinances" + ROLL)
CONSENT_AGENDA = [
    item(21, 1, "A Resolution fixing a special assessment of $411.07 against 12 Elm Street.", consent=True),
    item(22, 2, "A Resolution approving payment to Vulcan Signs in the amount of $7,250.40 for street signs.",
         consent=True),
    item(23, 3, "A Resolution accepting the bid of Magic City Mowers for mowing equipment.", consent=True),
    item(24, 4, "A Resolution appointing Harriet Quimby to the Library Board for a term of four years."),
]


def _block(*bodies: str) -> str:
    printed = "".join(f"RESOLUTION NO. {200 + n}-16\n{body}\n" for n, body in enumerate(bodies))
    return BLOCK_INTRODUCED + printed + BLOCK_MOVED + tally("said resolutions and ordinances adopted")


def test_the_consent_agendas_vote_takes_every_consent_item_and_no_other():
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment of $411.07 be fixed.")
            + document("300-16", LIBRARY))
    block, library = _propose(text, CONSENT_AGENDA)
    assert _shape(block) == ("link", "consent_section", (21, 22, 23), None)
    assert block.evidence == "3 consent items"
    assert _shape(library) == ("link", "text", (24,), None)


def test_the_consent_agendas_vote_does_not_take_an_item_another_unit_took():
    # Item 2 was pulled from the consent agenda and voted on by itself.
    pulled = "BE IT RESOLVED that payment to Vulcan Signs in the amount of $7,250.40 for street signs be approved."
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.") + document("300-16", pulled)
    block, signs = _propose(text, CONSENT_AGENDA)
    assert _shape(signs) == ("link", "amount", (22,), None)
    assert _shape(block) == ("link", "consent_section", (21, 23), None)
    assert block.evidence == "2 consent items"


def test_an_item_is_a_consent_item_by_its_marker_or_by_its_flag():
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
    by_marker = item(31, 1, "A Resolution fixing an assessment.", marker="CONSENT ITEM 1.")
    by_flag = {**item(32, 2, "A Resolution, made part of the consent, approving an account."), "is_consent": True}
    neither = item(33, 3, "A Resolution appointing a member.")
    (block,) = _propose(text, [by_marker, by_flag, neither])
    assert block.item_ids == (31, 32)
    assert by_marker["is_consent"] is False and "CONSENT" not in by_flag["marker"]


def test_a_consent_vote_with_no_consent_item_is_unlinked():
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
    (block,) = _propose(text, AGENDA)
    assert _shape(block) == ("unlinked", None, (), "no_consent_items")


def test_a_vote_that_names_the_consent_agendas_vote_as_its_unit_is_unlinked():
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
            + motion("that the resolutions be reconsidered", "the motion to reconsider adopted"))
    from docket.analysis.vote_passage import read_passages

    assert [(p.role, p.unit) for p in read_passages(text)] == [("consent_block", 0), ("reconsider", 0)]
    block, again = _propose(text, CONSENT_AGENDA)
    assert _shape(block) == ("link", "consent_section", (21, 22, 23), None)
    assert _shape(again) == ("unlinked", None, (), "consent_unit")


# --- The four methods ------------------------------------------------------------------------

# Bodies that share no telling word with any item, so that only a token can name one.
PLAIN = "BE IT RESOLVED that the same be and hereby is approved as presented"
OTHERS = [
    item(41, 1, "A Resolution regarding sidewalks. (Submitted by the Mayor)"),
    item(42, 2, "A Resolution regarding drainage. (Submitted by the Mayor)"),
    item(43, 3, "A Resolution regarding lighting. (Submitted by the Mayor)"),
]


def _one(body: str, items: list[dict], **more):
    (proposal,) = _propose("REGULAR MEETING\n" + document("100-16", body, **more), items)
    return proposal


@pytest.mark.parametrize("printed, in_item", [
    ("$12,345.67", "$12,345.67"),
    ("$ 12,345.67", "$12,345.67"),          # the clerk's tables print a space after the sign
    ("$12,345.67.", "in the amount of $12,345.67, payable"),
])
def test_an_amount_that_stands_in_one_item_names_it(printed, in_item):
    items = [*OTHERS, item(44, 4, f"A Resolution approving payment of {in_item} to a vendor.")]
    proposal = _one(f"{PLAIN} in the amount of {printed}", items)
    assert _shape(proposal) == ("link", "amount", (44,), None)
    assert proposal.evidence == "12345.67"


# An item whose words the unit holds better than any other's, and under the floor: what names it is a token or nothing.
FEW = "alfa bravo charlie delta echo foxtrot golf hotel india juliet kilo lima"


def _few(token: str) -> list[dict]:
    return [item(44, 1, f"{FEW} {token}"), item(45, 2, "zulu")]


@pytest.mark.parametrize("printed", ["$12,345", "$12,345.6", "$12,345.678", "12,345.67"])
def test_what_is_no_amount_with_cents(printed):
    assert _shape(_one(f"alfa {printed}", _few(printed))) == ("unlinked", None, (), "no_candidate")
    # The same words with an amount: the item is named.
    assert _shape(_one("alfa $12,345.67", _few("$12,345.67"))) == ("link", "amount", (44,), None)


@pytest.mark.parametrize("printed", ["Case No. ABC2016-00012", "Case No. ZAC2016-0001", "Case No. ZAC16-00012"])
def test_what_is_no_case_number(printed):
    assert _shape(_one(f"alfa {printed}", _few(printed))) == ("unlinked", None, (), "no_candidate")
    assert _shape(_one("alfa Case No. ZAC2016-00012", _few("Case No. ZAC2016-00012"))) == (
        "link", "case_number", (44,), None)


@pytest.mark.parametrize("printed", ["Permit No. 54-09", "No. 54-09", "Resolution 54-09"])
def test_what_is_no_cited_number(printed):
    assert _shape(_one(f"alfa {printed}", _few(printed))) == ("unlinked", None, (), "no_candidate")
    assert _shape(_one("alfa Resolution No. 54-09", _few("Resolution No. 54-09"))) == (
        "link", "cited_number", (44,), None)


def test_an_amount_that_stands_in_two_items_names_neither():
    items = [*OTHERS, item(44, 4, "A Resolution approving payment of $12,345.67 to a vendor."),
             item(45, 5, "A Resolution approving a refund of $12,345.67 to a taxpayer.")]
    assert _shape(_one(f"{PLAIN} in the amount of $12,345.67", items)) == ("unlinked", None, (), "no_candidate")


def test_the_amounts_of_a_unit_are_named_together_as_its_evidence():
    items = [*OTHERS, item(44, 4, "A Resolution approving payments of $12,345.67 and $89.10 to a vendor.")]
    proposal = _one(f"{PLAIN} in the amounts of $89.10 and $12,345.67", items)
    assert (proposal.method, proposal.item_ids, proposal.evidence) == ("amount", (44,), "12345.67 89.10")


def test_an_amount_names_no_item_that_another_items_words_beat():
    # A round amount stands in one item of the agenda and in a document that is another item's.
    items = [*AGENDA, item(44, 4, "A Resolution approving the purchase of a lot on Lacey Road for $5,000.00.")]
    proposal = _one(PAVING + " The cost shall not exceed $5,000.00.", items)
    assert _shape(proposal) == ("link", "text", (11,), None)


def test_an_amount_names_the_item_whose_words_are_also_the_best_held():
    items = [*AGENDA[1:], item(44, 4, "A Resolution authorizing a paving agreement with Dunn Construction for "
                                      "Montclair Road at a cost of $5,000.00.")]
    proposal = _one(PAVING + " The cost shall not exceed $5,000.00.", items)
    assert _shape(proposal) == ("link", "amount", (44,), None)


@pytest.mark.parametrize("printed, in_item", [
    ("Case No. ZAC2016-00012", "(Case No. ZAC2016-00012)"),
    ("Case No. SUB 2016-00012", "Case No. SUB2016-00012."),
    ("Case No. ZAC2016- 00012", "Case No.ZAC2016-00012"),
])
def test_a_case_number_that_stands_in_one_item_names_it(printed, in_item):
    items = [*OTHERS, item(44, 4, f"An Ordinance to amend the zoning map {in_item} filed by the owner.")]
    proposal = _one(f"{printed}\n{PLAIN}", items)
    assert _shape(proposal) == ("link", "case_number", (44,), None)
    assert proposal.evidence == ("SUB201600012" if "SUB" in printed else "ZAC201600012")


def test_a_case_number_names_its_item_whatever_the_words_say():
    # The notice of a vacation shares few words with the agenda's line for it.
    items = [*AGENDA, item(44, 4, "A Resolution setting a public hearing to consider a vacation, Case No. SUB2016-00024.")]
    proposal = _one(f"Case No. SUB 2016-00024\n{PAVING}", items)
    assert _shape(proposal) == ("link", "case_number", (44,), None)


def test_a_case_number_that_stands_in_two_items_names_neither():
    items = [*OTHERS, item(44, 4, "An Ordinance to amend the zoning map (Case No. ZAC2016-00012)."),
             item(45, 5, "A Resolution setting a hearing on Case No. ZAC2016-00012.")]
    assert _shape(_one(f"Case No. ZAC2016-00012\n{PLAIN}", items)) == ("unlinked", None, (), "no_candidate")


@pytest.mark.parametrize("cited, in_item", [
    ("Resolution No. 54-09", "Resolution No. 54-09,"),
    ("Ordinance No. 1887-G", "Ordinance No. 1887-G"),
    ("Resolution No. 54-09", "Resolution No.54-09"),
    ("resolution No 54-09", "Resolution No. 54-09"),
    ("Ordinance No. 1887-g", "Ordinance No. 1887-G"),
])
def test_a_number_the_unit_cites_that_one_item_cites_names_it(cited, in_item):
    items = [*OTHERS, item(44, 4, f"A Resolution rescinding {in_item} adopted by the Council.")]
    proposal = _one(f"{PLAIN}, and that {cited}, be rescinded", items)
    assert _shape(proposal) == ("link", "cited_number", (44,), None)
    assert proposal.evidence == cited.split()[-1].upper()


def test_a_cited_number_that_two_items_cite_names_neither():
    items = [*OTHERS, item(44, 4, "A Resolution rescinding Resolution No. 54-09."),
             item(45, 5, "A Resolution amending Resolution No. 54-09.")]
    # The words then leave the two as well: neither leads the other.
    assert _shape(_one(f"{PLAIN}, and that Resolution No. 54-09 be rescinded", items)) == (
        "unlinked", None, (), "two_or_more")


def test_the_units_own_number_names_nothing():
    # The agenda prints no item's own number; an item that cites the number of this unit is another matter.
    later = "An Ordinance repealing in part Resolution No. %s and funding drainage maintenance on Oporto Avenue."
    proposal = _one(f"{PLAIN}, this Resolution No. 100-16 to take effect at once", [*OTHERS, item(44, 4, later % "100-16")])
    assert _shape(proposal) == ("unlinked", None, (), "no_candidate")
    # Any other number the same words cite does name it.
    cites = _one(f"{PLAIN}, this Resolution No. 101-16 to take effect at once", [*OTHERS, item(44, 4, later % "101-16")])
    assert _shape(cites) == ("link", "cited_number", (44,), None)


def test_the_item_whose_words_the_unit_holds_is_named_by_text():
    proposal = _one(LIBRARY, AGENDA)
    assert _shape(proposal) == ("link", "text", (12,), None)
    assert proposal.evidence == "0.855 over 0.194"


def test_the_one_item_of_an_agenda_has_no_second_to_lead():
    proposal = _one(LIBRARY, AGENDA[1:2])
    assert _shape(proposal) == ("link", "text", (12,), None)
    assert proposal.evidence.endswith(" over 0.000")


def test_a_number_printed_at_a_later_vote_of_the_unit_is_the_units_own_too():
    # The resolution as amended is printed again under another number, which an item of the agenda cites.
    later = "An Ordinance repealing in part Resolution No. 101-16 and funding drainage maintenance on Oporto Avenue."
    text = ("REGULAR MEETING\n"
            + document("100-16", PLAIN, moved="made a motion to amend the resolution by striking Section 2",
                       declared="the motion to amend adopted")
            + "Councilmember Abbott made a motion that the resolution be adopted as amended as follows:\n"
              "RESOLUTION NO. 101-16\n" + PLAIN + "\n" + ROLL.lstrip(", ").capitalize() + tally("the resolution adopted"))
    from docket.analysis.vote_passage import read_passages

    amend, adoption = read_passages(text)
    assert (amend.heading_numbers, adoption.unit, adoption.heading_numbers) == (("100-16",), 0, ("101-16",))
    proposals = _propose(text, [*OTHERS, item(44, 4, later)])
    assert [_shape(p) for p in proposals] == [("unlinked", None, (), "no_candidate")] * 2


def test_a_word_weighs_one_over_the_items_that_hold_it():
    # `resolution` stands in both items and weighs a half; each other word weighs one.
    items = [item(51, 1, "Resolution alpha beta gamma"), item(52, 2, "Resolution delta")]
    proposal = _one("alpha beta", items, moved="moved the same")
    # Item 1 holds resolution (0.5) and two of its three other words: 2.5 of 3.5. Item 2: 0.5 of 1.5.
    assert (proposal.method, proposal.item_ids, proposal.evidence) == ("text", (51,), "0.714 over 0.333")


def test_text_names_no_item_under_the_floor():
    from docket.analysis import vote_item_match

    assert vote_item_match.TEXT_FLOOR == 0.5
    # Two of five weights: 0.4.
    items = [item(51, 1, "alpha beta gamma delta epsilon"), item(52, 2, "zeta")]
    assert _shape(_one("alpha beta", items, moved="moved the same")) == ("unlinked", None, (), "no_candidate")
    # Four of eight: 0.5, the floor itself. (Until M3 of plan `birmingham-vote-linking-fixes` this was three
    # words of six; a link at the floor that shares two pairs of its item's words is now `thin_text`, and
    # four words side by side share three.)
    at_floor = [item(51, 1, "alpha beta gamma delta epsilon zeta eta theta"), item(52, 2, "iota")]
    assert _one("alpha beta gamma delta", at_floor, moved="moved the same").evidence == "0.500 over 0.000"


def test_text_names_no_item_that_does_not_lead_the_second():
    from docket.analysis import vote_item_match

    assert vote_item_match.TEXT_LEAD == 0.15
    # 1.0 and 0.9: both over the floor, a tenth apart.
    close = [item(51, 1, "alpha beta"), item(52, 2, "gamma delta epsilon zeta eta theta iota kappa lambda mu")]
    body = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda"
    assert _shape(_one(body, close, moved="moved the same")) == ("unlinked", None, (), "two_or_more")
    # 1.0 and 0.8: a lead of a fifth.
    apart = [item(51, 1, "alpha beta"), item(52, 2, "gamma delta epsilon zeta eta")]
    proposal = _one("alpha beta gamma delta epsilon zeta", apart, moved="moved the same")
    assert (proposal.method, proposal.item_ids, proposal.evidence) == ("text", (51,), "1.000 over 0.800")


def test_the_methods_are_tried_in_their_order():
    # The unit holds an amount of item 4, a case number of item 5, a cited number of item 6 and the words of item 1.
    items = [*AGENDA, item(44, 4, "A Resolution approving payment of $12,345.67."),
             item(45, 5, "An Ordinance, Case No. ZAC2016-00012."), item(46, 6, "A Resolution amending Resolution No. 54-09.")]
    body = f"{PAVING} Case No. ZAC2016-00012. Resolution No. 54-09 is amended."
    assert _one(body, items).method == "case_number"
    assert _one(body, items[:3] + items[5:]).method == "cited_number"
    assert _one(body, items[:3]).method == "text"
    # The amount comes first where its item's words are the best held.
    paid = [*AGENDA[1:], item(44, 4, "A Resolution authorizing a paving agreement with Dunn Construction for Montclair "
                                     "Road, $12,345.67."), *items[4:]]
    assert _one(body + " $12,345.67", paid).method == "amount"


def test_every_method_named_is_one_of_the_methods():
    from docket.analysis import vote_item_match

    assert vote_item_match.METHODS == (
        "consent_section", "amount", "case_number", "cited_number", "text",
        "amount+order", "case_number+order", "cited_number+order", "text+order", "text+series")
    for clip in FIXTURES:
        for proposal in _propose(*_fixture(clip)):
            if proposal.kind == "link":
                assert proposal.method in vote_item_match.METHODS and proposal.reason is None
            else:
                assert proposal.method is None and proposal.reason in vote_item_match.REASONS
                assert proposal.item_ids == () and proposal.other_rows == ()


# --- Agenda order ----------------------------------------------------------------------------

# Three budgets whose lines differ in one word of many: text leaves two or three of them.
def _budget(fund: str) -> str:
    return (f"BE IT ORDAINED that the {fund} Fund Budget for the fiscal year ending June 30, 2011, as presented by "
            "the Mayor on May 18, 2010, attached hereto and made a part hereof, be and the same is hereby adopted")


def _budget_item(item_id: int, number: int, fund: str) -> dict:
    return item(item_id, number, f"An Ordinance to adopt the {fund} Fund Budget for the fiscal year ending June 30, "
                                 "2011, as presented by the Mayor on May 18, 2010.")


BUDGETS = [AGENDA[0], _budget_item(61, 2, "Capital"), AGENDA[1], _budget_item(62, 4, "Grants"), AGENDA[2],
           _budget_item(63, 6, "Debt")]
BUDGETS = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(BUDGETS, start=1)]
SAME_BUDGET = _budget("Reserve")       # names none of the three funds: the three items score alike


def _meeting(*documents: str) -> str:
    return "REGULAR MEETING\n" + "".join(document(f"{n}-16", body) for n, body in enumerate(documents, start=1))


def test_order_takes_the_one_item_that_stands_between_the_neighbours_items():
    # Between the paving item (place 1) and the library item (place 3) stands the Capital budget alone.
    paving, budget, library = _propose(_meeting(PAVING, SAME_BUDGET, LIBRARY), BUDGETS)
    assert (_shape(paving), _shape(library)) == (("link", "text", (11,), None), ("link", "text", (12,), None))
    assert _shape(budget) == ("link", "text+order", (61,), None)


def test_order_takes_nothing_where_two_of_the_items_stand_between_the_neighbours():
    # Between the paving item (place 1) and the kennel item (place 5): the Capital and the Grants budgets.
    paving, budget, kennel = _propose(_meeting(PAVING, SAME_BUDGET, KENNEL), BUDGETS)
    assert _shape(budget) == ("unlinked", None, (), "two_or_more")
    assert (paving.method, kennel.method) == ("text", "text")


def test_order_takes_nothing_where_none_of_the_items_stands_between_the_neighbours():
    library, budget, kennel = _propose(_meeting(LIBRARY, SAME_BUDGET, KENNEL), BUDGETS[:3] + BUDGETS[4:])
    assert (library.method, kennel.method) == ("text", "text")
    assert _shape(budget) == ("unlinked", None, (), "two_or_more")


def test_order_reads_the_neighbours_in_either_order_of_the_agenda():
    # The minutes take the library item before the paving item.
    library, budget, paving = _propose(_meeting(LIBRARY, SAME_BUDGET, PAVING), BUDGETS)
    assert (library.item_ids, paving.item_ids) == ((12,), (11,))
    assert _shape(budget) == ("link", "text+order", (61,), None)


def test_order_reads_the_nearest_of_two_units_before_and_of_two_after():
    # Before the budget: the kennel item (place 5) and then the paving item (place 1). After it: the library item (place 3).
    proposals = _propose(_meeting(KENNEL, PAVING, SAME_BUDGET, LIBRARY), BUDGETS)
    assert _shape(proposals[2]) == ("link", "text+order", (61,), None)
    # After the budget: the library item (place 3) and then the kennel item (place 5).
    proposals = _propose(_meeting(PAVING, SAME_BUDGET, LIBRARY, KENNEL), BUDGETS)
    assert _shape(proposals[1]) == ("link", "text+order", (61,), None)


NATO = "alfa bravo charlie delta echo foxtrot golf hotel india"
RADIO = "juliet kilo lima mike november oscar papa quebec romeo"


def _placed(*between_and_after: dict) -> list[dict]:
    """The paving item, an item or two, the library item, and what follows, numbered as they stand."""
    rows = [AGENDA[0], *between_and_after[:-1], AGENDA[1], between_and_after[-1]]
    return [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(rows, start=1)]


def test_order_chooses_among_the_items_within_the_lead_of_the_first_and_no_other():
    # Two items the unit holds whole stand after the library item; one it holds by half stands between.
    items = _placed(item(71, 0, "alfa bravo charlie delta"), item(72, 0, "juliet kilo"))
    items.append({**item(73, 5, "lima mike"), "position": 5})
    proposals = _propose(_meeting(PAVING, "alfa bravo juliet kilo lima mike", LIBRARY), items)
    assert _shape(proposals[1]) == ("unlinked", None, (), "two_or_more")
    assert proposals[1].evidence is None


def test_order_chooses_among_the_items_over_the_floor_and_no_other():
    # Five of nine words of one item and four of nine of the next: the second is under the floor, and
    # only keeps the first from its lead. Both stand between the neighbours' items.
    items = _placed(item(71, 0, NATO), item(72, 0, RADIO), item(73, 0, "zulu"))
    proposals = _propose(_meeting(PAVING, "alfa bravo charlie delta echo juliet kilo lima mike", LIBRARY), items)
    assert _shape(proposals[1]) == ("link", "text+order", (71,), None)
    assert proposals[1].evidence == "0.556 over 0.444"


def test_order_takes_no_item_that_a_neighbour_took():
    # The words hold the paving item, which the unit before took, and the item after it, alike.
    items = _placed(item(71, 0, NATO), item(73, 0, "zulu"))
    paving_item_words = ("A Resolution authorizing the Mayor to execute a paving agreement with Dunn Construction for "
                         "Montclair Road. Submitted by the Mayor")
    proposals = _propose(_meeting(PAVING, f"{paving_item_words} {NATO}", LIBRARY), items)
    assert _shape(proposals[0]) == ("link", "text", (11,), None)
    assert _shape(proposals[1]) == ("link", "text+order", (71,), None)
    assert proposals[1].evidence == "1.000 over 1.000"


def test_order_leaves_a_unit_that_a_later_method_gave_an_item():
    # Two case numbers of two items, one of them between the neighbours' items; and a cited number of one item.
    items = _placed(item(71, 0, "An Ordinance to amend the zoning map, Case No. ZAC2016-00011."),
                    item(72, 0, "An Ordinance to amend the zoning map, Case No. ZAC2016-00022."))
    items.append({**item(73, 5, "A Resolution rescinding Resolution No. 54-09."), "position": 5})
    body = "Case No. ZAC2016-00011 and Case No. ZAC2016-00022, and that Resolution No. 54-09 be rescinded"
    proposals = _propose(_meeting(PAVING, body, LIBRARY), items)
    assert _shape(proposals[1]) == ("link", "cited_number", (73,), None)


def test_order_needs_a_neighbour_on_either_side():
    assert _shape(_propose(_meeting(PAVING, SAME_BUDGET), BUDGETS)[1]) == ("unlinked", None, (), "two_or_more")
    assert _shape(_propose(_meeting(SAME_BUDGET, LIBRARY), BUDGETS)[0]) == ("unlinked", None, (), "two_or_more")


def test_order_reads_the_nearest_unit_on_either_side_that_has_an_item():
    # A resolution of no item of the agenda stands between: the neighbour is the unit beyond it.
    floor = "BE IT RESOLVED that condolences be expressed to the family of Ezekiel Thorne"
    proposals = _propose(_meeting(PAVING, floor, SAME_BUDGET, floor, LIBRARY), BUDGETS)
    assert [_shape(p) for p in proposals] == [
        ("link", "text", (11,), None), ("unlinked", None, (), "no_candidate"),
        ("link", "text+order", (61,), None), ("unlinked", None, (), "no_candidate"), ("link", "text", (12,), None)]


def test_a_unit_that_order_placed_is_no_neighbour_of_another():
    # Two budgets side by side: neither has an item until order, and order reads the first pass only.
    proposals = _propose(_meeting(PAVING, SAME_BUDGET, SAME_BUDGET, KENNEL), BUDGETS[:2] + BUDGETS[4:])
    assert [_shape(p) for p in proposals][1:3] == [("link", "text+order", (61,), None)] * 2


def test_order_chooses_among_the_items_a_token_names_too():
    # Two case numbers of two items; the one between the neighbours is taken. (Until M6 this case was of
    # two amounts and `amount+order`; of two items that amounts name, the one named last is now taken.)
    items = [AGENDA[0], item(71, 2, "A Resolution setting a hearing on a rezoning (Case No. ZAC2016-00012)."),
             AGENDA[1], item(72, 4, "A Resolution setting a hearing on a rezoning (Case No. ZAC2016-00034)."), AGENDA[2]]
    items = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(items, start=1)]
    body = "BE IT RESOLVED that hearings be set on Case No. ZAC2016-00012 and on Case No. ZAC2016-00034"
    proposals = _propose(_meeting(PAVING, body, LIBRARY), items)
    assert _shape(proposals[1]) == ("link", "case_number+order", (71,), None)
    assert proposals[1].evidence == "ZAC201600012 ZAC201600034"
    # The same of two amounts: the amount named last, with no help of order.
    fuel = [AGENDA[0], item(71, 2, "A Resolution approving payment of $12,345.67 to a vendor of fuel."),
            AGENDA[1], item(72, 4, "A Resolution approving payment of $76,543.21 to a vendor of fuel."), AGENDA[2]]
    fuel = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(fuel, start=1)]
    body = "BE IT RESOLVED that payment of $12,345.67 and of $76,543.21 to a vendor of fuel be approved"
    proposals = _propose(_meeting(PAVING, body, LIBRARY), fuel)
    assert _shape(proposals[1]) == ("link", "amount", (72,), None)
    assert proposals[1].evidence == "76543.21"


# --- The item side ---------------------------------------------------------------------------

def test_the_rows_of_one_printed_number_are_one_item_named_by_its_first_row():
    rows = [
        {**item(82, 2, "A Resolution appointing Harriet Quimby to the Library Board."), "position": 3},
        {**item(81, 2, "ADDENDUM The term is four years."), "position": 2},
        item(83, 1, "A Resolution regarding drainage."),
    ]
    proposal = _one(LIBRARY, rows)
    # Neither row alone holds the item's words; together they are one item, its first row by agenda place.
    assert (proposal.kind, proposal.item_ids, proposal.other_rows) == ("link", (81,), (82,))
    assert proposal.evidence == "0.769 over 0.333"


def test_a_consent_vote_names_each_merge_group_once():
    # Of the two rows of the first item the second alone is marked: the item is a consent item.
    rows = [item(91, 1, "A Resolution fixing an assessment."),
            {**item(92, 1, "The assessment is of 12 Elm Street.", consent=True), "position": 2},
            {**item(93, 2, "A Resolution accepting a bid.", consent=True), "position": 3}]
    (block,) = _propose("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed."), rows)
    assert (block.item_ids, block.other_rows) == ((91, 93), (92,))


def test_rows_with_no_printed_number_are_each_their_own_item():
    rows = [{**item(101, 1, "A Resolution appointing Harriet Quimby to the Library Board."), "printed_number": None},
            {**item(102, 2, "A Resolution regarding drainage."), "printed_number": None}]
    proposal = _one(LIBRARY, rows)
    assert (proposal.item_ids, proposal.other_rows) == ((101,), ())


def test_a_heading_is_never_proposed():
    # A row with no leading marker and no description is a heading, whatever its title says.
    heading = {"item_id": 111, "printed_number": "9", "marker": None, "is_consent": True, "position": 1,
               "title": "A Resolution appointing Harriet Quimby to the Library Board for a term of four years.",
               "description": None}
    assert _shape(_one(LIBRARY, [heading, *OTHERS])) == ("unlinked", None, (), "no_candidate")
    assert _shape(_one(LIBRARY, [heading])) == ("unlinked", None, (), "no_items")
    (block,) = _propose("REGULAR MEETING\n" + _block("BE IT RESOLVED that an assessment be fixed."), [heading, *OTHERS])
    assert _shape(block) == ("unlinked", None, (), "no_consent_items")


def test_an_items_text_is_its_description_and_its_title_when_it_has_none():
    by_title = {**item(121, 1, ""), "title": "ITEM 1.\nA Resolution appointing Harriet Quimby to the Library Board.",
                "description": "  "}
    assert _one(LIBRARY, [by_title, *OTHERS[1:]]).item_ids == (121,)
    # A title's first line is not the item: the description decides.
    by_description = {**item(122, 1, "A Resolution regarding drainage."), "title": "ITEM 1.\n" + LIBRARY}
    assert _shape(_one(LIBRARY, [by_description, *OTHERS[1:]])) == ("unlinked", None, (), "no_candidate")


def test_a_meeting_with_no_item_leaves_every_vote_unlinked():
    text = ("REGULAR MEETING\n" + document("100-16", PAVING)
            + motion("to go into Executive Session", "the motion to go into Executive Session adopted"))
    adopted, session = _propose(text, [])
    assert _shape(adopted) == ("unlinked", None, (), "no_items")
    assert _shape(session) == ("no_item", None, (), "procedural")


def test_a_vote_with_no_unit_that_is_not_procedural_is_unlinked():
    # The first vote of the minutes moves `said resolution`: there is no matter before it.
    (said,) = _propose("REGULAR MEETING\n" + SAID, AGENDA)
    assert (said.unit, _shape(said)) == (-1, ("unlinked", None, (), "no_unit"))


# --- The unit's text --------------------------------------------------------------------------

def test_the_caption_is_never_what_is_read():
    # The token stands after the 400th character of the document.
    long_body = PLAIN + ", " + "and the terms thereof are confirmed, " * 15 + "in Case No. ZAC2016-00012"
    assert long_body.index("ZAC2016") > 400
    items = [*OTHERS, item(44, 4, "An Ordinance to amend the zoning map (Case No. ZAC2016-00012).")]
    text = "REGULAR MEETING\n" + document("100-16", long_body)
    from docket.analysis.vote_passage import read_passages

    (passage,) = read_passages(text)
    assert "ZAC2016" not in passage.caption
    assert _shape(_propose(text, items)[0]) == ("link", "case_number", (44,), None)


def test_the_words_before_the_introduction_line_are_not_the_units():
    # A matter disposed of with no roll call stands between the declaration before and the introduction.
    tabled = ("Councilmember Hoyt made a motion which was seconded by Councilmember Austin and adopted, that “A "
              "Resolution approving payment of $39,565.00 to the Housing Authority, Case No. ZAC2016-00012” be laid "
              "on the table.\n")
    items = [*AGENDA, item(44, 4, "A Resolution approving payment of $39,565.00 to the Housing Authority, Case No. "
                                  "ZAC2016-00012.")]
    text = "REGULAR MEETING\n" + document("100-16", KENNEL) + tabled + document("101-16", LIBRARY)
    kennel, library = _propose(text, items)
    assert _shape(library) == ("link", "text", (12,), None)
    assert _shape(kennel) == ("link", "text", (13,), None)


def test_the_words_before_a_later_vote_of_the_unit_are_the_units():
    # What is said between the first vote of a unit and its second is the unit's.
    between = "The Clerk noted that the matter is Case No. ZAC2016-00012.\n"
    items = [*OTHERS, item(44, 4, "An Ordinance to amend the zoning map (Case No. ZAC2016-00012).")]
    text = "REGULAR MEETING\n" + document("100-16", PLAIN, moved=UC, declared=UC_DECLARED) + between + SAID
    first, second = _propose(text, items)
    assert _shape(first) == _shape(second) == ("link", "case_number", (44,), None)


def test_the_declaration_is_part_of_the_units_text():
    items = [*OTHERS, item(44, 4, "An Ordinance to amend the zoning map (Case No. ZAC2016-00012).")]
    text = "REGULAR MEETING\n" + document("100-16", PLAIN, declared="the resolution in Case No. ZAC2016-00012 adopted")
    assert _shape(_propose(text, items)[0]) == ("link", "case_number", (44,), None)


def test_unit_text_joins_the_stretches_of_the_units_votes():
    from docket.analysis.vote_item_match import unit_text
    from docket.analysis.vote_passage import read_passages

    text = ("REGULAR MEETING\nA communication was read.\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED)
            + CUT_OFF + document("101-16", LIBRARY) + SAID)
    passages = read_passages(text)
    assert [(p.role, p.unit) for p in passages] == [
        ("unanimous_consent", 0), ("unknown", 0), ("adoption", 2), ("adoption", 2)]
    first = unit_text(passages, text, 0)
    assert first.startswith("The following resolution was introduced") and first.endswith(UC_DECLARED + ".")
    assert "communication" not in first and "cut off debate" not in first and "Library" not in first
    second = unit_text(passages, text, 2)
    assert second.startswith("The following resolution was introduced")
    assert second.count("declared") == 2 and second.endswith("said resolution adopted.")
    assert "Library" in second and "paving" not in second


# --- The fixtures ------------------------------------------------------------------------------

def test_the_proposals_of_clip_1602():
    text, items = _fixture("1602")
    number = {row["item_id"]: row["printed_number"] for row in items}
    proposals = _propose(text, items)
    assert [(p.kind, p.method or p.reason, [number[i] for i in p.item_ids] if p.method != "consent_section" else None)
            for p in proposals] == [
        # A resolution of congratulation from the floor, by unanimous consent: no item of the agenda.
        ("unlinked", "no_candidate", []), ("unlinked", "no_candidate", []),
        ("link", "consent_section", None),
        ("link", "case_number", ["1"]),        # ZAC2022-00005
        ("link", "case_number", ["2"]),        # ZAC2022-00009
        ("link", "text", ["4"]),               # the agreement with the State Bureau of Investigation
        ("link", "amount", ["5"]),             # $892,182.00
        ("link", "amount", ["6"]),             # $30,730.91
        ("link", "cited_number", ["7"]), ("link", "cited_number", ["7"]),      # rescinding Ordinance No. 21-114
        ("unlinked", "no_candidate", []), ("unlinked", "no_candidate", []),
        ("link", "amount", ["33"]),            # $8,000.00
        ("link", "amount", ["24"]),            # $251,858.00: a consent item, picked up from the table
    ]
    block = proposals[2]
    consent = [row for row in items if row["is_consent"]]
    # The consent agenda's vote takes the consent items less item 24, which the last vote took.
    assert len(block.item_ids) == 22 and block.evidence == "22 consent items"
    assert proposals[13].item_ids[0] not in block.item_ids
    assert {number[i] for i in block.item_ids} == {row["printed_number"] for row in consent} - {"24"}


# --- Nothing in the daily path reads the pilot's modules ----------------------------------------

def _imports(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names |= {f"{node.module}.{alias.name}" for alias in node.names}
    return names


def _importers(module: str) -> set[str]:
    files = [*sorted((ROOT / "src" / "docket").rglob("*.py")), *sorted((ROOT / "scripts").rglob("*.py")),
             *sorted((ROOT / "transcriber").rglob("*.py"))]
    return {str(path.relative_to(ROOT)) for path in files
            if "tests" not in path.parts and module in _imports(path)}


def test_only_the_pilots_service_imports_the_matcher_and_the_passage_reader():
    assert _importers("docket.analysis.vote_item_match") == {"src/docket/services/vote_pilot.py"}
    # The matcher reads the reader's `VotePassage`; nothing else does.
    assert _importers("docket.analysis.vote_passage") == {
        "src/docket/services/vote_pilot.py", "src/docket/analysis/vote_item_match.py"}


def test_only_the_pilots_script_imports_the_pilots_service():
    assert _importers("docket.services.vote_pilot") == {"scripts/vote_pilot.py"}


def test_the_matcher_imports_nothing_of_the_matcher_the_database_or_the_web():
    imports = _imports(ROOT / "src" / "docket" / "analysis" / "vote_item_match.py")
    assert {name for name in imports if name.startswith("docket")} == {
        "docket.analysis.agenda_match", "docket.analysis.agenda_match.is_heading",
        "docket.analysis.vote_passage", "docket.analysis.vote_passage.VotePassage"}


def test_what_the_minutes_print_after_a_declaration_is_not_the_units():
    # Between the first document's declaration and the next introduction the clerk records another item.
    gap = "The following matter was laid on the table: a Resolution approving payment of $12,345.67 to a vendor.\n"
    items = [*AGENDA, item(44, 4, "A Resolution approving payment of $12,345.67 to a vendor.")]
    text = "REGULAR MEETING\n" + document("100-16", PLAIN) + gap + document("101-16", PAVING)
    first, second = _propose(text, items)
    assert _shape(first) == ("unlinked", None, (), "no_candidate")
    assert _shape(second) == ("link", "text", (11,), None)


# --- M6: what the reading of the tuning sample mended ----------------------------------------

def _withdrawn(row: dict, where: str = "title") -> dict:
    """The row as the agenda prints an item it withdrew: the word in capitals beside the marker."""
    if where == "title":
        return {**row, "title": row["marker"] + " WITHDRAWN\n" + row["description"][:60]}
    return {**row, "title": row["marker"] + " WITHDRAWN", "description": ""}


def test_the_consent_agendas_vote_does_not_take_an_item_the_agenda_prints_withdrawn():
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
    first, second, third, fourth = CONSENT_AGENDA
    (block,) = _propose(text, [first, _withdrawn(second), third, fourth])
    assert _shape(block) == ("link", "consent_section", (21, 23), None)
    assert block.evidence == "2 consent items"
    # An item that is its marker and the word alone, with no description.
    (block,) = _propose(text, [first, second, _withdrawn(third, "bare"), fourth])
    assert block.item_ids == (21, 22)
    # The word in the text alone, where the row's text repeats its marker.
    in_text = {**second, "description": "CONSENT ITEM 2. WITHDRAWN " + second["description"]}
    (block,) = _propose(text, [first, in_text, third, fourth])
    assert block.item_ids == (21, 23)
    # Any row of a merge group that says so withdraws the item.
    again = {**_withdrawn(second), "item_id": 29, "position": 9}
    (block,) = _propose(text, [first, second, third, fourth, again])
    assert block.item_ids == (21, 23) and block.other_rows == ()


def test_the_word_withdrawn_in_small_letters_withdraws_no_item():
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
    first, second, third, fourth = CONSENT_AGENDA
    said = {**second, "description": second["description"] + " The earlier bid was withdrawn by the bidder."}
    (block,) = _propose(text, [first, said, third, fourth])
    assert block.item_ids == (21, 22, 23)


def test_an_item_the_agenda_prints_withdrawn_names_nothing_by_its_words():
    library = AGENDA[1]
    assert _shape(_one(LIBRARY, AGENDA)) == ("link", "text", (12,), None)
    gone = [AGENDA[0], _withdrawn(library), AGENDA[2]]
    assert _shape(_one(LIBRARY, gone)) == ("unlinked", None, (), "no_candidate")
    # Nor is it among the items order may choose from, nor the second another item must lead.
    twin = item(14, 4, library["description"])
    assert _shape(_one(LIBRARY, [*AGENDA, twin])) == ("unlinked", None, (), "two_or_more")
    assert _shape(_one(LIBRARY, [*AGENDA, _withdrawn(twin)])) == ("link", "text", (12,), None)


def test_an_amount_still_names_an_item_the_agenda_prints_withdrawn():
    # Withdrawn from the consent agenda and adopted by itself later in the meeting.
    signs = "BE IT RESOLVED that payment to Vulcan Signs in the amount of $7,250.40 for street signs be approved."
    first, second, third, fourth = CONSENT_AGENDA
    text = "REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.") + document("300-16", signs)
    block, own = _propose(text, [first, _withdrawn(second), third, fourth])
    assert _shape(own) == ("link", "amount", (22,), None)
    assert block.item_ids == (21, 23)


def test_the_withdrawn_items_of_clip_451_are_no_vote_s():
    # `CONSENT ITEM 21. WITHDRAWN` and `CONSENT ITEM 27. WITHDRAWN` are the whole of two rows. Four
    # resolutions of recognition from the floor (Nos. 245-10 and 248-10, each a motion for unanimous
    # consent and its adoption) are on no agenda, and the consent agenda's vote adopted neither row.
    text, items = _fixture("451")
    proposals = _propose(text, items)
    assert [_shape(proposals[index]) for index in (0, 1, 6, 7)] == [("unlinked", None, (), "no_candidate")] * 4
    number = {row["item_id"]: row["printed_number"] for row in items}
    (block,) = [p for p in proposals if p.method == "consent_section"]
    took = {number[item_id] for item_id in block.item_ids}
    assert not took & {"21", "27"} and {"22", "23", "26"} <= took


NOTICE = "Receiving the notice of the Purchasing Agent of an emergency repair of the roadway of Tuscaloosa Avenue."
REPAIR = ("A Resolution authorizing the Purchasing Agent to execute an emergency contract with Dunn Grading of "
          "Bessemer, in the amount of $50,000.00, for the repair of the roadway of Tuscaloosa Avenue, under the "
          "provisions of the competitive bid law. (Submitted by the Mayor) (Recommended by the Purchasing Agent)")


def test_an_amount_names_an_item_over_the_floor_that_another_items_words_beat():
    # The notice of an emergency and the contract it leads to: the notice is the shorter and the unit
    # holds every word of it, so it is first by words; the amount stands in the contract alone.
    items = [*OTHERS, item(44, 4, NOTICE), item(45, 5, REPAIR)]
    body = ("WHEREAS, the Purchasing Agent gave notice of an emergency repair of the roadway of Tuscaloosa Avenue; "
            "BE IT RESOLVED that the Purchasing Agent execute an emergency contract with Dunn Grading in the amount "
            "of $50,000.00 for the repair.")
    proposal = _one(body, items)
    assert _shape(proposal) == ("link", "amount", (45,), None)
    assert proposal.evidence == "50000.00"
    from docket.analysis import vote_item_match

    assert vote_item_match.TEXT_FLOOR == 0.5
    # Under the floor and not the first by words, an amount names nothing: the round amount of another document.
    lot = [*AGENDA, item(44, 4, "A Resolution approving the purchase of a lot on Lacey Road for $5,000.00.")]
    assert _shape(_one(PAVING + " The cost shall not exceed $5,000.00.", lot)) == ("link", "text", (11,), None)
    # Under the floor and the first by words, it still names its item.
    assert _shape(_one("alfa $12,345.67", _few("$12,345.67"))) == ("link", "amount", (44,), None)


REFERRED = [
    item(61, 1, "An Ordinance to further amend the General Fund Budget by transferring $78,933.00 from Southwestern "
                "Athletic Conference to the Committee for Economic Opportunity."),
    item(62, 2, "An Ordinance to further amend the General Fund Budget by transferring $186,046.67 from Interest "
                "Paid to Principal Paid by Warrant Issue."),
    item(63, 3, "A Resolution approving the appointment of the Oral History Committee, in an amount not to exceed "
                "$40,000.00, to present workshops and publish a newsletter."),
]


def _referrals(*matters: str) -> str:
    """Matters referred with no roll call, and the last of them by a roll call: one vote's passage."""
    quiet = "".join(f"Councilmember Abbott made a motion which was seconded by Councilmember Austin, and adopted "
                    f"“{matter}” be referred to the Budget and Finance Committee.\n" for matter in matters[:-1])
    return ("REGULAR MEETING\nTHE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:\n" + quiet
            + f"Councilmember Abbott made a motion that “{matters[-1]}” be referred to the Budget and Finance "
              f"Committee{ROLL}" + tally("the motion to refer adopted"))


def test_of_the_items_a_units_amounts_name_the_one_named_last_is_taken():
    first, second, third = (row["description"] for row in REFERRED)
    (proposal,) = _propose(_referrals(first, second, third), REFERRED)
    assert _shape(proposal) == ("link", "amount", (63,), None)
    assert proposal.evidence == "40000.00"
    # The roll call is on the last matter, whichever it is.
    (proposal,) = _propose(_referrals(third, second, first), REFERRED)
    assert (proposal.item_ids, proposal.evidence) == ((61,), "78933.00")
    (proposal,) = _propose(_referrals(first, third, second), REFERRED)
    assert (proposal.item_ids, proposal.evidence) == ((62,), "186046.67")


def test_an_amount_named_last_under_the_floor_gives_way_to_the_one_before():
    # The last amount stands in an item whose words the unit does not hold: it names nothing, and
    # the amount before it, whose item the unit holds, does.
    stray = item(64, 4, "A Resolution approving the purchase of a lot on Lacey Road from Quentin Xavier Zimmer, "
                        "trustee, and his heirs and assigns for $5,000.00.")
    first, second, _third = (row["description"] for row in REFERRED)
    text = _referrals(first, second + " The cost of printing shall not exceed $5,000.00.")
    (proposal,) = _propose(text, [*REFERRED, stray])
    assert (proposal.method, proposal.item_ids, proposal.evidence) == ("amount", (62,), "186046.67")


def test_the_matters_referred_in_clip_468_take_the_item_of_the_roll_call():
    # `THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:` Three were referred with no roll call
    # (items 12, 13 and 53) and the fourth, the Civil Rights Activist Committee's appointment at
    # $40,000.00, by the roll call of index 18: item 43. Index 19 likewise: item 54 with none, item 55 by it.
    text, items = _fixture("468")
    proposals = _propose(text, items)
    number = {row["item_id"]: row["printed_number"] for row in items}
    took = [(p.index, p.method, number[p.item_ids[0]], p.evidence) for p in proposals if p.index in (18, 19)]
    assert took == [(18, "amount", "43", "40000.00"), (19, "amount", "55", "234000.00")]


# --- Like items of one series (plan `birmingham-vote-linking-fixes`, M2) ----------------------
#
# Where `text` leaves two or more items, the words in which those items differ may tell which the
# unit is: `text+series`. Each test of a link shows beside it what the matcher gave before the
# rule, `two_or_more`, by switching the rule off: no share of telling words is over one.

def _series_off(monkeypatch) -> None:
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "SERIES_SHARE", 2.0)


def _took(clip: str, indexes) -> list[tuple]:
    """Of the votes at `indexes` of a fixture meeting: index, unit, method or reason, the item's printed number, evidence."""
    text, items = _fixture(clip)
    number = {row["item_id"]: row["printed_number"] for row in items}
    proposals = _propose(text, items)
    return [(p.index, p.unit, p.method or p.reason, number[p.item_ids[0]] if p.item_ids else None, p.evidence)
            for p in proposals if p.index in indexes]


SERIES_AGENDA = [AGENDA[0], _budget_item(61, 2, "Capital"), _budget_item(62, 3, "Grants"), AGENDA[1],
                 _budget_item(63, 5, "Debt")]
SERIES_AGENDA = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(SERIES_AGENDA, start=1)]
TWO_OR_MORE = ("unlinked", None, (), "two_or_more")


def test_the_series_rule_has_its_own_method_and_its_two_thresholds():
    from docket.analysis import vote_item_match

    assert (vote_item_match.SERIES, vote_item_match.SERIES_SHARE, vote_item_match.SERIES_LEAD) == ("+series", 0.6, 0.3)
    assert vote_item_match.TEXT + vote_item_match.SERIES == "text+series" in vote_item_match.METHODS


def test_three_items_alike_but_for_one_word_are_told_apart_by_that_word(monkeypatch):
    # Three budgets whose items differ in the fund's name alone, taken in the minutes out of the
    # agenda's order and with no neighbour on either side, so order has nothing to say.
    text = _meeting(_budget("Debt"), _budget("Capital"), _budget("Grants"))
    proposals = _propose(text, SERIES_AGENDA)
    assert [_shape(p) for p in proposals] == [
        ("link", "text+series", (63,), None), ("link", "text+series", (61,), None), ("link", "text+series", (62,), None)]
    # The item's one telling word is held, and neither of the other two items' is.
    assert [p.evidence for p in proposals] == ["1.000 over 0.000"] * 3
    _series_off(monkeypatch)
    assert [_shape(p) for p in _propose(text, SERIES_AGENDA)] == [TWO_OR_MORE] * 3


def test_every_vote_of_a_unit_takes_the_item_the_series_rule_names():
    text = "REGULAR MEETING\n" + document("100-16", _budget("Grants"), moved=UC, declared=UC_DECLARED) + SAID
    first, second = _propose(text, SERIES_AGENDA)
    assert _shape(first) == _shape(second) == ("link", "text+series", (62,), None)
    assert first.evidence == second.evidence == "1.000 over 0.000"


def test_two_items_of_one_text_cannot_be_told_apart():
    # The same budget on the agenda twice: neither has a word the other lacks.
    twice = [_budget_item(61, 1, "Capital"), _budget_item(62, 2, "Capital")]
    assert _shape(_one(_budget("Capital"), twice)) == TWO_OR_MORE
    # With a third item beside them that the unit's words do name, the two of one text still stop the rule.
    assert _shape(_one(_budget("Capital"), [*twice, _budget_item(63, 3, "Debt")])) == TWO_OR_MORE


def test_an_item_whose_every_word_another_holds_cannot_be_told_from_it():
    # `Capital` and `Capital Improvement`: the first has no word the second lacks. The second's
    # telling word is held whole and the rule still takes nothing.
    nested = [_budget_item(61, 1, "Capital"), _budget_item(62, 2, "Capital Improvement")]
    assert _shape(_one(_budget("Capital Improvement"), nested)) == TWO_OR_MORE
    assert _shape(_one(_budget("Capital"), nested)) == TWO_OR_MORE


def test_a_document_that_names_every_member_of_the_series_is_given_none():
    # A capital budget that lists the other funds: each item's telling word is held, and none leads.
    body = _budget("Capital") + " with transfers to the Grants Fund and the Debt Fund"
    assert _shape(_one(body, SERIES_AGENDA)) == TWO_OR_MORE


def test_a_document_that_names_no_member_of_the_series_is_given_none():
    assert _shape(_one(SAME_BUDGET, SERIES_AGENDA)) == TWO_OR_MORE


# Two items of one long text that differ in the words given: the telling words of each are those words.
LIKE = ("An Ordinance authorizing the Mayor, upon receipt of payment, to execute a Quit Deed to the Salvation Army "
        "for the sale of property legally described as Lots 1 thru 12, Block 290, according to the Survey of North "
        "Birmingham, recorded in Map Book 1, Page 111, which was acquired by the City upon foreclosure of municipal "
        "improvement liens, in accordance with Section 3-1-4 of the General Code")
TEN_A = NATO + " sierra"
TEN_B = RADIO + " tango"


def _like(own_a: str, own_b: str) -> list[dict]:
    return [item(81, 1, f"{LIKE}, {own_a}."), item(82, 2, f"{LIKE}, {own_b}.")]


def _held(*words: str) -> str:
    return "BE IT ORDAINED as follows: " + LIKE + ", " + " ".join(words)


def test_the_share_is_of_the_telling_words_and_must_reach_the_threshold():
    items = _like("alfa bravo charlie delta echo", "juliet kilo lima mike november")
    # Three of the five telling words of the first item, none of the second's: 0.6, the threshold itself.
    proposal = _one(_held("alfa bravo charlie"), items)
    assert (_shape(proposal), proposal.evidence) == (("link", "text+series", (81,), None), "0.600 over 0.000")
    # Two of the five: 0.4, which leads by more than the lead asks and is still too little.
    assert _shape(_one(_held("alfa bravo"), items)) == TWO_OR_MORE
    # One of two: a half, which is still too little.
    assert _shape(_one(_held("alfa"), _like("alfa bravo", "juliet kilo"))) == TWO_OR_MORE


def test_the_share_must_lead_every_other_near_items_by_the_lead():
    items = _like(TEN_A, TEN_B)
    seven = TEN_A.split()[:7]
    # Seven of ten against four of ten: a lead of three tenths, the lead itself.
    proposal = _one(_held(*seven, *TEN_B.split()[:4]), items)
    assert (_shape(proposal), proposal.evidence) == (("link", "text+series", (81,), None), "0.700 over 0.400")
    # Seven of ten against five of ten.
    assert _shape(_one(_held(*seven, *TEN_B.split()[:5]), items)) == TWO_OR_MORE
    # Four of four against three of four: a lead of a quarter.
    quarter = _like("alfa bravo charlie delta", "juliet kilo lima mike")
    assert _shape(_one(_held("alfa bravo charlie delta juliet kilo lima"), quarter)) == TWO_OR_MORE
    # The lead is over the second highest share, wherever its item stands: a third item held whole
    # in its telling words beside one held whole stops the rule, though the first leads the second by all.
    three = [*_like("alfa bravo", "juliet kilo"), item(83, 3, f"{LIKE}, oscar papa.")]
    assert _shape(_one(_held("alfa bravo oscar papa"), three)) == TWO_OR_MORE
    assert _shape(_one(_held("oscar papa"), three)) == ("link", "text+series", (83,), None)


def test_the_telling_words_are_read_in_the_units_whole_text_and_not_in_its_caption():
    from docket.analysis.vote_passage import read_passages

    # The fund is named only after more than the caption's 400 characters of the document.
    preamble = ("WHEREAS, the Mayor presented the proposed operating budgets of the several funds of the City to the "
                "Council on May 18, 2010, and the Council has held the public hearings that the law requires; and "
                "WHEREAS, the Budget and Finance Committee has reviewed each of the said proposed budgets with the "
                "Director of Finance and has recommended to the Council that each of them be adopted as presented, "
                "subject to the availability of funds in each of the several funds of the City; NOW, THEREFORE, ")
    text = "REGULAR MEETING\n" + document("100-16", preamble + _budget("Grants"))
    (passage,) = read_passages(text)
    assert "Grants" not in passage.caption and "Fund Budget" not in passage.caption
    (proposal,) = _propose(text, SERIES_AGENDA)
    assert (_shape(proposal), proposal.evidence) == (("link", "text+series", (62,), None), "1.000 over 0.000")


def test_the_common_words_are_those_of_the_near_items_and_not_of_the_whole_agenda():
    # The paving and library items of the same agenda share few words with the budgets. Were the
    # common words those every item of the meeting holds, nearly every word of a budget would be
    # telling, each budget would be held almost whole, and none would lead.
    proposal = _one(_budget("Capital"), SERIES_AGENDA)
    assert (_shape(proposal), proposal.evidence) == (("link", "text+series", (61,), None), "1.000 over 0.000")


def test_a_token_names_the_item_before_the_series_rule_is_asked():
    # The Grants budget's document cites a case number that stands in the Capital budget's item alone.
    cited = [{**row, "description": row["description"] + " (Case No. ZAC2016-00012)"} if row["item_id"] == 61 else row
             for row in SERIES_AGENDA]
    proposal = _one(_budget("Grants") + " Case No. ZAC2016-00012", cited)
    assert _shape(proposal) == ("link", "case_number", (61,), None)


def test_the_series_rule_is_asked_before_agenda_order(monkeypatch):
    # Between the paving item (place 1) and the library item (place 4) stand the Capital and Grants
    # budgets; with the Grants budget's item taken out of between them, order would take Capital.
    agenda = [SERIES_AGENDA[0], SERIES_AGENDA[1], SERIES_AGENDA[3], SERIES_AGENDA[2], SERIES_AGENDA[4]]
    agenda = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(agenda, start=1)]
    text = _meeting(PAVING, _budget("Grants"), LIBRARY)
    paving, budget, library = _propose(text, agenda)
    assert (_shape(paving), _shape(library)) == (("link", "text", (11,), None), ("link", "text", (12,), None))
    assert _shape(budget) == ("link", "text+series", (62,), None)
    _series_off(monkeypatch)
    assert _shape(_propose(text, agenda)[1]) == ("link", "text+order", (61,), None)


def test_a_unit_the_series_rule_placed_is_no_neighbour_of_another():
    # Paving (place 1), Capital (2), Grants (3), library (4), Debt (5). The second document is the
    # Capital budget and the third names no fund. Order reads the paving and library items as the
    # third's neighbours and finds two budgets between them; were the Capital budget's unit a
    # neighbour, the Grants budget alone would stand between and be taken.
    proposals = _propose(_meeting(PAVING, _budget("Capital"), SAME_BUDGET, LIBRARY), SERIES_AGENDA)
    assert [_shape(p) for p in proposals] == [
        ("link", "text", (11,), None), ("link", "text+series", (61,), None), TWO_OR_MORE, ("link", "text", (12,), None)]


def test_the_consent_agendas_vote_does_not_take_an_item_the_series_rule_gave_another_unit():
    # Two like consent items; one is pulled and adopted by a roll call of its own.
    agenda = [{**_budget_item(61, 1, "Capital"), "is_consent": True}, {**_budget_item(62, 2, "Grants"), "is_consent": True},
              CONSENT_AGENDA[2]]
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that the bid of Magic City Mowers be accepted.")
            + document("300-16", _budget("Grants"), kind="ordinance"))
    block, pulled = _propose(text, agenda)
    assert _shape(pulled) == ("link", "text+series", (62,), None)
    assert (_shape(block), block.evidence) == (("link", "consent_section", (61, 23), None), "2 consent items")


def test_an_item_the_agenda_prints_withdrawn_is_no_member_of_a_series():
    # The Capital budget withdrawn: the Grants budget's document then has one near item less, and
    # the Capital budget's own document is given nothing by its words.
    agenda = [_withdrawn(row) if row["item_id"] == 61 else row for row in SERIES_AGENDA]
    assert _shape(_one(_budget("Grants"), agenda)) == ("link", "text+series", (62,), None)
    assert _one(_budget("Capital"), agenda).item_ids != (61,)


# The worked cases of the plan, on the minutes of two tuning meetings of 2010.

def test_the_license_of_clip_468_is_told_from_the_dance_permit_beside_it(monkeypatch):
    # Index 1 (stored vote 9559). `text` scores items 2 and 1 at 0.641 and 0.632. Item 2 (a dance
    # permit) has eight telling words of which the unit holds two; item 1 (a special retail liquor
    # license) six, of which it holds four. The pilot's first tuning sample read item 1 (row 49).
    assert _took("468", {1}) == [(1, 1, "text+series", "1", "0.667 over 0.250")]
    _series_off(monkeypatch)
    assert _took("468", {1}) == [(1, 1, "two_or_more", None, None)]


def test_the_corrections_fund_budget_of_clip_470_is_told_from_the_capital_improvement_funds(monkeypatch):
    # Index 15 (stored vote 9554): `AN ORDINANCE TO ADOPT THE CORRECTIONS FUND BUDGET ... with
    # amendments`. `text` scores items 8 and 9 at 0.966 and 0.821. Item 8's three telling words
    # (`amendments`, `corrections`, `with`) are all held; item 9's two (`capital`, `improvement`) are not.
    assert _took("470", {15}) == [(15, 15, "text+series", "8", "1.000 over 0.000")]
    _series_off(monkeypatch)
    assert _took("470", {15}) == [(15, 15, "two_or_more", None, None)]


def test_the_capital_budget_of_clip_470_names_every_fund_and_is_given_none(monkeypatch):
    # Indexes 10 and 11 (stored votes 9549 and 9550): the ordinance names the other funds, so the
    # telling words of all three near items (6, 8 and 9) are held whole. The blind reading says item
    # 6 (the pilot's first tuning sample, row 101); the rule cannot say so and the unit stays in the queue.
    assert _took("470", {10, 11}) == [(10, 10, "two_or_more", None, None), (11, 10, "two_or_more", None, None)]
    _series_off(monkeypatch)
    assert _took("470", {10, 11}) == [(10, 10, "two_or_more", None, None), (11, 10, "two_or_more", None, None)]
    # What agenda order gave the meeting's other budgets is what it gave before the rule.
    assert _took("470", {12, 13, 14, 17}) == [
        (12, 12, "text+order", "9", "0.898 over 0.876"), (13, 12, "text+order", "9", "0.898 over 0.876"),
        (14, 14, "text+order", "7", "0.918 over 0.898"), (17, 17, "text+order", "11", "0.898 over 0.876")]


# The twelve rows of the pilot's final sample that were like items of one series left `two_or_more`
# (clips 945, 993 and 1578, held_out meetings read by that sample). The item beside each row is the
# printed number its blind reading gave (`final-sample-blind.tsv`); the operator's column of
# `final-sample.tsv` holds `should link` on all twelve.

def test_the_quit_deeds_of_clip_945_are_told_apart_by_the_city_account(monkeypatch):
    # Nine ordinances, Nos. 16-37 to 16-45, each a quit deed to the Salvation Army for one City
    # Account, 5783 to 5791: items 8 to 16. The first is named by its amount; items 9 to 16 differ
    # by the account number alone, each ordinance prints one account, and each is voted on twice.
    # Rows 55 and 70 (indexes 5 and 6, item 9), 60 and 75 (13 and 14, item 13), 52 (15, item 14).
    series = "1.000 over 0.000"
    assert _took("945", {5, 6, 13, 14, 15}) == [
        (5, 5, "text+series", "9", series), (6, 5, "text+series", "9", series),
        (13, 13, "text+series", "13", series), (14, 13, "text+series", "13", series),
        (15, 15, "text+series", "14", series)]
    # The votes of the series the sample did not draw, each read against the minutes for this test.
    assert [(index, number) for index, _unit, method, number, _evidence in _took("945", set(range(3, 21)))
            if method == "text+series"] == [
        (5, "9"), (6, "9"), (7, "10"), (8, "10"), (9, "11"), (10, "11"), (11, "12"), (12, "12"),
        (13, "13"), (14, "13"), (15, "14"), (16, "14"), (17, "15"), (18, "15"), (19, "16"), (20, "16")]
    assert _took("945", {3, 4}) == [(3, 3, "amount", "8", "2248.34"), (4, 3, "amount", "8", "2248.34")]
    _series_off(monkeypatch)
    assert [took[2] for took in _took("945", set(range(5, 21)))] == ["two_or_more"] * 16


def test_the_birmingham_fund_budget_of_clip_993_is_told_from_the_general_funds(monkeypatch):
    # Row 16 (index 13, item 23): `AN ORDINANCE TO ADOPT THE BIRMINGHAM FUND BUDGET`. Its near items
    # are 23 and 11 (the General Fund budget, with amendments), of whose three telling words
    # (`amendments`, `general`, `with`) the unit holds one.
    assert _took("993", {13}) == [(13, 13, "text+series", "23", "1.000 over 0.333")]
    _series_off(monkeypatch)
    assert _took("993", {13}) == [(13, 13, "two_or_more", None, None)]


def test_the_other_fund_budgets_of_clip_993_stay_in_the_queue():
    # Rows 67, 103, 78 and 56 (indexes 5, 8, 10 and 15; items 15, 18, 20 and 25 by the blind
    # reading). Beside each fund's own item stands item 23, the Birmingham Fund budget, whose one
    # telling word is the city's name, which every ordinance holds: both shares are 1.0 and none
    # leads. The rule cannot link these rows and they stay `two_or_more`.
    assert _took("993", {5, 8, 10, 15}) == [(index, index, "two_or_more", None, None) for index in (5, 8, 10, 15)]
    # So do the rest of the meeting's budgets: of indexes 2 to 16 and 19 the rule settles index 13 alone.
    assert [took[2] for took in _took("993", {*range(2, 17), 19})] == ["two_or_more"] * 11 + ["text+series"] + \
        ["two_or_more"] * 4


def test_the_urban_renewal_plans_of_clip_1578_stay_in_the_queue():
    # Rows 59 and 165 (indexes 1 and 2; items 1 and 2 by the blind reading). `text` scores each
    # resolution's own item over the floor (0.536, 0.559) and the other plan's item under it (0.441,
    # 0.460), within the lead: one near item, not two, and the rule is for two or more.
    assert _took("1578", {1, 2}) == [(1, 1, "two_or_more", None, None), (2, 2, "two_or_more", None, None)]


# --- The three refusals of a link by words alone (plan `birmingham-vote-linking-fixes`, M3) ----
#
# A link `text`, `text+order` or `text+series` would make is not proposed when it is thin
# (`thin_text`), when it joins a resolution to an ordinance (`kind_differs`), or when the two sides
# print series designations and share none (`series_differs`). The unit is left `unlinked` with
# that reason. `REFUSALS` names the refusals in force; each test of a refusal shows the link the
# matcher gave before it by taking the refusal out of `REFUSALS`.

EVERY_REFUSAL = ("thin_text", "kind_differs", "series_differs")


def _refusals(monkeypatch, *names: str) -> None:
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "REFUSALS", names)


def _why(proposal) -> tuple:
    return (proposal.kind, proposal.method or proposal.reason, proposal.item_ids, proposal.evidence)


def test_the_three_refusals_have_their_reasons_their_thresholds_and_their_switch():
    from docket.analysis import vote_item_match

    assert (vote_item_match.THIN_TEXT, vote_item_match.KIND_DIFFERS, vote_item_match.SERIES_DIFFERS) == EVERY_REFUSAL
    assert vote_item_match.REASONS[-3:] == EVERY_REFUSAL
    assert (vote_item_match.THIN_SCORE, vote_item_match.THIN_PAIRS) == (0.60, 3)
    # `kind_differs` is built and is not in force: on the old years it took one right link (final-sample
    # row 150) and no link not right that `thin_text` had left (the plan's Decision Log, M3).
    assert vote_item_match.REFUSALS == ("thin_text", "series_differs")


# Eight words of an item's own: seven own pairs. A unit that holds four of the words scores a half.
EIGHT = "alpha beta gamma delta epsilon zeta eta theta"
THIN_AGENDA = [item(51, 1, EIGHT), item(52, 2, "iota")]


def test_a_link_by_words_under_the_thin_score_that_shares_fewer_than_three_own_pairs_is_refused(monkeypatch):
    # Four of the eight words, which stand side by side in the item nowhere but in two pairs.
    thin = _one("alpha beta gamma epsilon", THIN_AGENDA, moved="moved the same")
    assert _why(thin) == ("unlinked", "thin_text", (), "item 51 at 0.500, 2 of its 7 own pairs")
    assert thin.other_rows == ()
    # A link of the same shape that shares three: the same score, the words as the item has them.
    held = _one("alpha beta gamma delta", THIN_AGENDA, moved="moved the same")
    assert _why(held) == ("link", "text", (51,), "0.500 over 0.000")
    # None at all, and the link the matcher gave before the refusal.
    assert _why(_one("alpha gamma epsilon eta", THIN_AGENDA, moved="moved the same"))[1:] == (
        "thin_text", (), "item 51 at 0.500, 0 of its 7 own pairs")
    _refusals(monkeypatch, "series_differs")
    assert _why(_one("alpha beta gamma epsilon", THIN_AGENDA, moved="moved the same")) == (
        "link", "text", (51,), "0.500 over 0.000")


def test_a_link_at_the_thin_score_or_over_it_stands_whatever_pairs_it_shares(monkeypatch):
    from docket.analysis import vote_item_match

    # Three of five words, 0.6, and no two of them side by side in the item.
    items = [item(51, 1, "alpha beta gamma delta epsilon"), item(52, 2, "iota")]
    proposal = _one("alpha gamma epsilon", items, moved="moved the same")
    assert _why(proposal) == ("link", "text", (51,), "0.600 over 0.000")
    # Raise the score the rule asks and the same link goes; lower it and the thin link of the test above stands.
    monkeypatch.setattr(vote_item_match, "THIN_SCORE", 0.61)
    assert _one("alpha gamma epsilon", items, moved="moved the same").reason == "thin_text"
    monkeypatch.setattr(vote_item_match, "THIN_SCORE", 0.50)
    assert _one("alpha beta gamma epsilon", THIN_AGENDA, moved="moved the same").method == "text"


def test_the_count_of_own_pairs_the_rule_asks_is_three(monkeypatch):
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "THIN_PAIRS", 2)
    assert _one("alpha beta gamma epsilon", THIN_AGENDA, moved="moved the same").method == "text"
    monkeypatch.setattr(vote_item_match, "THIN_PAIRS", 4)
    assert _one("alpha beta gamma delta", THIN_AGENDA, moved="moved the same").reason == "thin_text"
    # At nought no link is thin.
    monkeypatch.setattr(vote_item_match, "THIN_PAIRS", 0)
    assert _one("alpha gamma epsilon eta", THIN_AGENDA, moved="moved the same").method == "text"


def test_a_pair_that_stands_in_another_item_of_the_meeting_is_not_the_items_own():
    # The unit holds `alpha beta gamma delta` and `zeta`: 4 of the 7 its item weighs, three pairs.
    # Where another item prints `gamma delta` side by side, that pair is not the first item's own.
    apart = [item(51, 1, EIGHT), item(52, 2, "gamma iota delta kappa lambda mu nu xi omicron pi")]
    beside = [item(51, 1, EIGHT), item(52, 2, "gamma delta iota kappa lambda mu nu xi omicron pi")]
    body = "alpha beta gamma delta zeta"
    assert _why(_one(body, apart, moved="moved the same")) == ("link", "text", (51,), "0.571 over 0.111")
    assert _why(_one(body, beside, moved="moved the same")) == (
        "unlinked", "thin_text", (), "item 51 at 0.571, 2 of its 6 own pairs")
    # A pair is two words side by side in the unit's text too, in that order.
    assert _one("beta alpha delta gamma zeta", apart, moved="moved the same").reason == "thin_text"


def test_an_item_printed_withdrawn_still_holds_its_pairs():
    # `gamma delta` stands in an item the agenda prints withdrawn: it is still no pair of the first item's own.
    beside = [item(51, 1, EIGHT), _withdrawn(item(52, 2, "gamma delta iota kappa lambda mu nu xi omicron pi"))]
    assert _one("alpha beta gamma delta zeta", beside, moved="moved the same").reason == "thin_text"


# The paving item as an ordinance, and as a notice that shows no kind.
ORDAINED = [item(11, 1, AGENDA[0]["description"].replace("A Resolution", "An Ordinance")), *AGENDA[1:]]
NOTICED = [item(11, 1, AGENDA[0]["description"].replace("A Resolution authorizing", "Notice authorizing")), *AGENDA[1:]]


def test_a_resolution_is_not_linked_to_an_ordinance_where_the_kind_rule_is_in_force(monkeypatch):
    # As built the rule is not in force, and the links stand.
    assert _why(_one(PAVING, ORDAINED))[:3] == ("link", "text", (11,))
    assert _why(_one(PAVING, AGENDA, kind="ordinance"))[:3] == ("link", "text", (11,))
    _refusals(monkeypatch, "kind_differs")
    # `RESOLUTION NO.` in the minutes, `An Ordinance` on the agenda; and the other way about.
    assert _why(_one(PAVING, ORDAINED)) == (
        "unlinked", "kind_differs", (), "item 11: RESOLUTION NO. against An Ordinance")
    assert _why(_one(PAVING, AGENDA, kind="ordinance")) == (
        "unlinked", "kind_differs", (), "item 11: ORDINANCE NO. against A Resolution")
    # Links of the same shape whose two sides agree.
    assert _one(PAVING, AGENDA).method == "text"
    assert _one(PAVING, ORDAINED, kind="ordinance").method == "text"


def test_the_kind_rule_says_nothing_where_a_side_shows_no_kind(monkeypatch):
    _refusals(monkeypatch, "kind_differs")
    # The item opens with neither `A Resolution` nor `An Ordinance`.
    assert _one(PAVING, NOTICED, kind="ordinance").method == "text"
    # The item names its kind after its first 200 characters.
    sentence = "Recommended by the Budget and Finance Committee and by the Director of Finance. "
    far = [item(11, 1, sentence * 3 + AGENDA[0]["description"]), *AGENDA[1:]]
    assert len(sentence * 3) > 200 and _one(PAVING + " " + sentence, far, kind="ordinance").method == "text"
    near = [item(11, 1, sentence * 2 + AGENDA[0]["description"]), *AGENDA[1:]]
    assert len(sentence * 2) < 190 and _one(PAVING + " " + sentence, near, kind="ordinance").reason == "kind_differs"
    # The unit prints no heading within its first 400 characters: a long preamble stands before it.
    preamble = "WHEREAS the Council has considered the matter at length in committee and in open session; and\n" * 5
    text = ("REGULAR MEETING\nThe following ordinance was introduced by Councilmember Abbott:\n" + preamble
            + "ORDINANCE NO. 100-16\n" + PAVING + "\nThe ordinance was read by the City Clerk, whereupon Councilmember "
            "Abbott moved its adoption" + ROLL + tally("the ordinance adopted"))
    (proposal,) = _propose(text, AGENDA)
    assert len(preamble) > 400 and proposal.method == "text"
    # With the heading within them, the same document is refused.
    short = text.replace(preamble, preamble[:94])
    (proposal,) = _propose(short, AGENDA)
    assert proposal.reason == "kind_differs"


def test_the_kind_is_read_from_the_first_heading_of_the_unit(monkeypatch):
    _refusals(monkeypatch, "kind_differs")
    # A resolution that cites an ordinance by its number lower down is a resolution.
    body = PAVING + "\nORDINANCE NO. 15-9 is not affected."
    assert _one(body, AGENDA).method == "text"
    assert _one(body, ORDAINED).reason == "kind_differs"


BONDED = [item(11, 1, AGENDA[0]["description"] + " General Obligation Warrants, Series 2016A"), *AGENDA[1:]]


def test_a_link_whose_series_designations_differ_is_refused(monkeypatch):
    # `Series 2016-B` in the minutes, `Series 2016A` on the agenda.
    other = _one(PAVING + " General Obligation Warrants, Series 2016-B", BONDED)
    assert _why(other) == ("unlinked", "series_differs", (), "item 11: 2016B against 2016A")
    # Links of the same shape: the same series, printed with a hyphen, with a space, in capitals, across a line.
    for printed in ("Series 2016-A", "Series 2016 A", "SERIES 2016A", "Series\n2016- A"):
        same = _one(PAVING + f" General Obligation Warrants, {printed}", BONDED)
        assert (same.method, same.item_ids) == ("text", (11,)), printed
    # And another series printed each of those ways is read as another.
    for printed in ("Series 2016 B", "SERIES 2016-B", "Series 2016 - B", "Series\n2016- B"):
        other = _one(PAVING + f" General Obligation Warrants, {printed}", BONDED)
        assert _why(other)[1:] == ("series_differs", (), "item 11: 2016B against 2016A"), printed
    _refusals(monkeypatch, "thin_text")
    assert _why(_one(PAVING + " General Obligation Warrants, Series 2016-B", BONDED)) == (
        "link", "text", (11,), "0.833 over 0.188")


def test_the_series_rule_of_refusal_asks_one_designation_shared_and_one_on_each_side():
    # The unit prints two (the bonds refunded and the bonds issued) and the item one of them.
    both = _one(PAVING + " General Obligation Warrants, Series 2016-A, refunding the Series 2007-A Warrants", BONDED)
    assert both.method == "text"
    # Neither of the unit's two is the item's.
    neither = _one(PAVING + " General Obligation Warrants, Series 2016-B, refunding the Series 2007-A Warrants", BONDED)
    assert _why(neither) == ("unlinked", "series_differs", (), "item 11: 2007A 2016B against 2016A")
    # One side prints none: the rule says nothing.
    assert _one(PAVING + " General Obligation Warrants", BONDED).method == "text"
    assert _one(PAVING + " General Obligation Warrants, Series 2016-B", AGENDA).method == "text"
    # A year with no letter, and a letter in small type, are no designation.
    assert _one(PAVING + " General Obligation Warrants, Series 2016 and Series 2016 b", BONDED).method == "text"


def test_the_refusals_are_asked_in_their_order_and_each_is_switched_off_apart(monkeypatch):
    # A thin link of a resolution to an ordinance whose designations differ: all three would refuse it.
    items = [item(51, 1, "An Ordinance " + EIGHT + " Series 2016A"), item(52, 2, "iota")]
    body = "alpha beta gamma epsilon ordinance Series 2016-B"
    for names, reason in ((EVERY_REFUSAL, "thin_text"), (("kind_differs", "series_differs"), "kind_differs"),
                          (("series_differs",), "series_differs"), (("series_differs", "thin_text"), "thin_text"),
                          (("kind_differs",), "kind_differs"), (("thin_text",), "thin_text")):
        _refusals(monkeypatch, *names)
        assert _one(body, items, moved="moved the same").reason == reason, names
    _refusals(monkeypatch)
    proposal = _one(body, items, moved="moved the same")
    assert (proposal.kind, proposal.method, proposal.item_ids) == ("link", "text", (51,))


def test_a_token_still_names_an_item_whose_words_are_thin():
    # An amount that stands in one item names it at a score under the thin score with no own pair shared:
    # the refusals are of links by words alone.
    items = [item(51, 1, EIGHT + " $12,345.67"), item(52, 2, "iota")]
    proposal = _one("alpha gamma epsilon eta $12,345.67", items, moved="moved the same")
    assert _why(proposal) == ("link", "amount", (51,), "12345.67")
    assert _one("alpha gamma epsilon eta beta zeta", items, moved="moved the same").reason == "thin_text"


def test_a_link_by_agenda_order_is_refused_as_a_link_by_text_is(monkeypatch):
    # The case of `test_order_chooses_among_the_items_over_the_floor_and_no_other`, with the five words the
    # unit holds of the item in an order that makes no pair of the item's.
    items = _placed(item(71, 0, NATO), item(72, 0, RADIO), item(73, 0, "zulu"))
    text = _meeting(PAVING, "alfa charlie echo bravo delta juliet kilo lima mike", LIBRARY)
    proposals = _propose(text, items)
    assert _why(proposals[1]) == ("unlinked", "thin_text", (), "item 71 at 0.556, 0 of its 8 own pairs")
    _refusals(monkeypatch)
    assert _why(_propose(text, items)[1]) == ("link", "text+order", (71,), "0.556 over 0.444")


def test_the_score_of_a_link_by_order_is_the_score_of_the_item_order_took(monkeypatch):
    # Between the neighbours stands the item the unit holds less well: 5 of 9 words, where the first by
    # words, which stands after the library item, has 6 of 9. The thin score is asked of the item order
    # took (0.556), not of the first by words (0.667, which is over it).
    items = _placed(item(71, 0, NATO), item(72, 0, "zulu"))
    items.append({**item(73, 5, RADIO), "position": 5})
    most = " juliet kilo lima mike november oscar"
    held = _meeting(PAVING, "alfa bravo charlie delta echo" + most, LIBRARY)
    assert _why(_propose(held, items)[1]) == ("link", "text+order", (71,), "0.667 over 0.556")
    thin = _meeting(PAVING, "alfa charlie echo bravo delta" + most, LIBRARY)
    assert _why(_propose(thin, items)[1]) == ("unlinked", "thin_text", (), "item 71 at 0.556, 0 of its 8 own pairs")


def test_a_link_by_the_series_rule_is_refused_as_a_link_by_text_is(monkeypatch):
    # The Grants budget's item names a series of warrants and the document another.
    agenda = [{**row, "description": row["description"] + " Series 2016A"} if row["item_id"] == 62 else row
              for row in SERIES_AGENDA]
    proposal = _one(_budget("Grants") + " Series 2016-B", agenda)
    assert _why(proposal) == ("unlinked", "series_differs", (), "item 62: 2016B against 2016A")
    assert _why(_one(_budget("Grants") + " Series 2016-A", agenda)) == (
        "link", "text+series", (62,), "0.667 over 0.000")
    _refusals(monkeypatch)
    assert _why(_one(_budget("Grants") + " Series 2016-B", agenda)) == (
        "link", "text+series", (62,), "0.667 over 0.000")


def test_agenda_order_does_not_place_a_unit_the_series_rule_named_an_item_for_and_a_refusal_took(monkeypatch):
    # Paving (place 1), Capital (2), library (3), Grants (4), Debt (5). The second document is the Grants
    # budget, which the series rule names and `series_differs` refuses; between its neighbours' items
    # stands the Capital budget alone, and order is not asked: the refusal is the unit's answer.
    agenda = [SERIES_AGENDA[0], SERIES_AGENDA[1], SERIES_AGENDA[3],
              {**SERIES_AGENDA[2], "description": SERIES_AGENDA[2]["description"] + " Series 2016A"}, SERIES_AGENDA[4]]
    agenda = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(agenda, start=1)]
    text = _meeting(PAVING, _budget("Grants") + " Series 2016-B", LIBRARY)
    assert _why(_propose(text, agenda)[1]) == ("unlinked", "series_differs", (), "item 62: 2016B against 2016A")
    _refusals(monkeypatch)
    assert _propose(text, agenda)[1].method == "text+series"


def test_a_unit_whose_link_was_refused_is_no_neighbour_of_agenda_order(monkeypatch):
    # The budget that names no fund stands between the paving document and the library's. The library's
    # link is refused, so the budget has no neighbour after it and order gives it nothing.
    bonded = [{**row, "description": row["description"] + " Series 2016A"} if row["item_id"] == 12 else row
              for row in BUDGETS]
    text = _meeting(PAVING, SAME_BUDGET, LIBRARY + " Series 2016-B")
    proposals = _propose(text, bonded)
    assert [_why(p)[:3] for p in proposals] == [
        ("link", "text", (11,)), ("unlinked", "two_or_more", ()), ("unlinked", "series_differs", ())]
    _refusals(monkeypatch)
    assert [_why(p)[:3] for p in _propose(text, bonded)] == [
        ("link", "text", (11,)), ("link", "text+order", (61,)), ("link", "text", (12,))]


def test_the_consent_agendas_vote_takes_a_consent_item_whose_own_link_was_refused(monkeypatch):
    # A resolution from the floor shares stock words with a consent item and no pair of the item's own.
    stock = item(25, 5, "A Resolution " + EIGHT, consent=True)
    agenda = [*CONSENT_AGENDA[:3], stock]
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
            + document("300-16", "alpha gamma epsilon eta", moved="moved the same"))
    block, floor = _propose(text, agenda)
    assert _why(floor) == ("unlinked", "thin_text", (), "item 25 at 0.500, 0 of its 8 own pairs")
    assert (_shape(block), block.evidence) == (("link", "consent_section", (21, 22, 23, 25), None), "4 consent items")
    _refusals(monkeypatch)
    block, floor = _propose(text, agenda)
    assert (floor.method, floor.item_ids, block.item_ids) == ("text", (25,), (21, 22, 23))


def test_every_vote_of_a_unit_whose_link_was_refused_is_unlinked_with_the_reason():
    text = ("REGULAR MEETING\n"
            + document("100-16", "alpha beta gamma epsilon", moved=UC.replace("made", "then made"), declared=UC_DECLARED)
            + SAID)
    first, second = _propose(text, THIN_AGENDA)
    assert (first.unit, second.unit) == (0, 0)
    assert _why(first)[:3] == _why(second)[:3] == ("unlinked", "thin_text", ())
    assert first.evidence == second.evidence


# The links that must go, on the minutes of the meetings they were made in. Each test shows the link
# the matcher gave before the refusal by taking the refusal out of force.

def test_the_recognition_of_clip_992_is_not_linked_to_the_notice_of_a_veto(monkeypatch):
    # Indexes 0 and 1 (stored votes 5426 and 5427; row 74 of the pilot's first tuning sample, `wrong` in
    # the operator's column). Resolution No. 1592-16 congratulates a Paralympian; `text` gave it item 107,
    # `Notice from the City Clerk of the Mayor's Veto of Resolution No. 1515-16`, at 0.520. Of the item's
    # fifteen own pairs the unit holds `city clerk` and `resolution no`.
    thin = "item 30968 at 0.520, 2 of its 15 own pairs"
    assert _took("992", {0, 1}) == [(0, 0, "thin_text", None, thin), (1, 0, "thin_text", None, thin)]
    _refusals(monkeypatch, "series_differs")
    assert _took("992", {0, 1}) == [(0, 0, "text", "107", "0.520 over 0.178"), (1, 0, "text", "107", "0.520 over 0.178")]


def test_the_condolence_of_clip_980_is_not_linked_to_the_ordinance_that_rescinds_another(monkeypatch):
    from docket.analysis import vote_item_match

    # Indexes 19 and 20 (stored votes 5533 and 5534; in no sample, read against the minutes). Resolution
    # No. 1110-16 expresses condolences `adopted by reference`; `text` gave it item 12, `An Ordinance
    # rescinding Ordinance No. 15-9, adopted by the Council January 27, 2015`, at 0.540. The one own pair
    # shared is `adopted by`.
    thin = "item 31642 at 0.540, 1 of its 15 own pairs"
    assert _took("980", {19, 20}) == [(19, 19, "thin_text", None, thin), (20, 19, "thin_text", None, thin)]
    # With no link thin and the kind rule in force, the kind rule alone takes it: a resolution, an ordinance.
    monkeypatch.setattr(vote_item_match, "THIN_PAIRS", 0)
    assert [took[2:] for took in _took("980", {19, 20})] == [("text", "12", "0.540 over 0.153")] * 2
    _refusals(monkeypatch, *EVERY_REFUSAL)
    kind = "item 31642: RESOLUTION NO. against An Ordinance"
    assert _took("980", {19, 20}) == [(19, 19, "kind_differs", None, kind), (20, 19, "kind_differs", None, kind)]


def test_the_floor_resolution_of_clip_1003_is_not_linked_to_a_demolition(monkeypatch):
    # Indexes 0 and 1 (stored votes 5282 and 5283; row 84 of the pilot's final sample, `wrong` in the
    # operator's column). Resolution No. 2433-16 opposes statewide Amendment 14; `text` gave it item 23,
    # a resolution finding the structure at 14 Center Place S.W. unsafe, at 0.510 over 0.351. The item
    # has two own pairs in all (the address) and the unit holds neither: `thin_text` takes it.
    thin = "item 29828 at 0.510, 0 of its 2 own pairs"
    assert _took("1003", {0, 1}) == [(0, 0, "thin_text", None, thin), (1, 0, "thin_text", None, thin)]
    # Item 23 is a consent item, and the consent agenda's vote (index 2) takes it again.
    text, items = _fixture("1003")
    assert 29828 in _propose(text, items)[2].item_ids
    _refusals(monkeypatch, "series_differs")
    assert [took[2:] for took in _took("1003", {0, 1})] == [("text", "23", "0.510 over 0.351")] * 2
    assert 29828 not in _propose(text, items)[2].item_ids


def test_the_bond_ordinance_of_clip_949_is_not_linked_to_the_bonds_of_another_series(monkeypatch):
    # Indexes 7 and 8 (stored votes 5737 and 5738; rows 73 and 40 of the pilot's final sample, `cannot
    # tell` in the operator's column). Ordinance No. 16-61 issues `$42,735,000 GENERAL OBLIGATION REFUNDING
    # BONDS, SERIES 2016-B` and refunds the `Series 2007-A` warrants; item 57 is `$23,990,000.00 General
    # Obligation Refunding Bonds, Series 2016A`. At 0.845 with eleven own pairs shared it is not thin.
    differs = "item 32421: 2007A 2016B against 2016A"
    assert _took("949", {7, 8}) == [(7, 7, "series_differs", None, differs), (8, 7, "series_differs", None, differs)]
    _refusals(monkeypatch, "thin_text")
    assert [took[2:] for took in _took("949", {7, 8})] == [("text", "57", "0.845 over 0.574")] * 2


# The links that must stay, each read right by a blind reading of the pilot or against the minutes.

def test_the_links_by_words_that_are_right_at_a_low_score_stay():
    # Clip 943, indexes 4 and 5 (stored votes 5809 and 5810): two appointments to the Birmingham Library
    # Board, item 14, at 0.508; five own pairs shared (`library board`, `december 31`, `31 2020`).
    assert _took("943", {4, 5}) == [(4, 4, "text", "14", "0.508 over 0.173"), (5, 5, "text", "14", "0.508 over 0.173")]
    # Clip 937, indexes 8 to 10 (5875 to 5877): three members of the Civil Rights Institute's board, item 34.
    assert _took("937", {8, 9, 10}) == [(index, index, "text", "34", "0.519 over 0.208") for index in (8, 9, 10)]
    # Clip 468, indexes 4 and 5 (9562 and 9563; read item 14 in both tuning samples): the ordinance to
    # dedicate George Ward Park, by agenda order at 0.528, three own pairs shared, the fewest that pass.
    assert _took("468", {4, 5}) == [(4, 4, "text+order", "14", "0.528 over 0.394"),
                                    (5, 4, "text+order", "14", "0.528 over 0.394")]
    # Clip 477, index 7 (9495; read item 25 in both tuning samples): directors of the Medical Clinic
    # Board, at 0.583, three own pairs shared (`june 7`, `7 2014`, `7 2016`).
    assert _took("477", {7}) == [(7, 7, "text", "25", "0.583 over 0.181")]
    # Clip 451, index 22 (9681): the intent to support the Genesis Corporation, item 40, at 0.543, four shared.
    assert _took("451", {22}) == [(22, 22, "text", "40", "0.543 over 0.215")]


def test_a_link_with_no_own_pair_shared_stays_over_the_thin_score(monkeypatch):
    from docket.analysis import vote_item_match

    # Clip 971, index 1 (stored vote 5565): a resolution recognising the Principal of Inglenook K-8 School,
    # on the agenda in other words (item 37, `supporting the Principal and Staff of Inglenook Elementary
    # School`), at 0.657. It shares no own pair with its item and stays because its score is over 0.60.
    assert _took("971", {1}) == [(1, 1, "text", "37", "0.657 over 0.263")]
    monkeypatch.setattr(vote_item_match, "THIN_SCORE", 0.66)
    assert _took("971", {1}) == [(1, 1, "thin_text", None, "item 31855 at 0.657, 0 of its 11 own pairs")]


def test_the_warrants_of_clip_944_print_the_same_two_series_on_both_sides():
    # Indexes 11 and 12 (stored votes 5794 and 5795): the minutes and item 20 both print `Series 2007-A`
    # and `Series 2016-B`.
    assert _took("944", {11, 12}) == [(11, 11, "text", "20", "0.990 over 0.811"), (12, 11, "text", "20", "0.990 over 0.811")]


def test_the_ordinance_of_clip_1541_that_the_agenda_calls_a_resolution_keeps_its_item(monkeypatch):
    # Index 5 (stored vote 2578; row 150 of the pilot's final sample, read item 25). The agenda prints item
    # 25 as `A Resolution approving and authorizing the Mayor to execute a Redevelopment Agreement ... Black
    # & White Photography`, and the minutes adopt it as ORDINANCE NO. 22-48, at 0.990 with 100 of the
    # item's 102 own pairs. As built the link stands. With the kind rule in force it would go: this is
    # the right link the rule cost on the old years, and why the rule is not in force.
    assert _took("1541", {5}) == [(5, 5, "text", "25", "0.990 over 0.291")]
    _refusals(monkeypatch, *EVERY_REFUSAL)
    assert _took("1541", {5}) == [(5, 5, "kind_differs", None, "item 52800: ORDINANCE NO. against A Resolution")]
