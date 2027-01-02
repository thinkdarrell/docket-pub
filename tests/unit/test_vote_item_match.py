"""docket.analysis.vote_item_match: a vote's own passage set against its meeting's items.

Plan `birmingham-vote-linking-pilot-rematch`, M5. The two fixtures are tuning meetings of
the pilot: the minutes of clips 944 (2016-02-23) and 1602 (2022-10-25), which
`tests/unit/test_vote_passage.py` reads vote by vote, and beside each the lines the pilot's
item file holds for the meeting (`tests/fixtures/items/pilot/`). The expected items were
checked against the words of each passage and of each item. Everything else is a
constructed text, built from the sentences the clerk writes, with items built beside it.
The matcher is imported inside each test, so the file collects before the module exists.

The rules of an item's matter, which are asked after these (plan `birmingham-vote-rulings`, the rules
milestone), are switched off for every test here: `tests/unit/test_vote_item_matter.py` tests them, and that
with them on nothing these rules propose changes.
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
    # Plan `birmingham-vote-linking-fixes`, M4: the meetings whose consent agenda's vote was given an item
    # the clerk prints under a heading of disposition (with clips 451, 937, 949, 1003, 1541 and 1602 above,
    # the 29 meetings of the candidates the M4 session read), and clip 1532, whose consent miss the rule
    # does not reach. Clips 448, 483, 485, 950, 997, 1009 and 1532 are tuning meetings; 450, 474, 479, 487,
    # 987, 1536, 1542, 1605 and 1609 held_out; 449, 456, 976, 995, 1521, 1581, 1597 and 1599 reserve. The
    # minutes are the pilot's cached texts and the item lines are cut whole from the item files M1 wrote.
    "448": ("17cc5710c5169fc1bdabcfab69581988516ac0e6187fb84ef07365d4c3fe6b76",
            "9cc97709b4f67e652bb631ddee077d82c8a9b49f96c6d9f36253c53326590594"),
    "449": ("61021bb86386448ccb61376e52f632a8501bb3a87b9eff4b4eb93dc0446e513c",
            "7c8c810eef68c16d0f8684c925d94985500942ce2baf880d1ef77b7db0f6a858"),
    "450": ("451b9ad2f3257d350b8168a8e0646f1fa70912d6abf73f8d547367e26b3f711b",
            "1e7bff3ae2c513a462df52c610ce9a179495d15eabb110348b5c39c065be5568"),
    "456": ("54828acead09fc9f89a74b7e8de795dc3c60446ab832ed47537c32016ae2d153",
            "96fea473b9aec75a1c13034a2b83b0f68afc386cc14c74c05de6b0532165b4f0"),
    "474": ("e1fe3242797354a87a21cfbb42d95f1385026200d41b850a69037b4a38c20fea",
            "72f19ea1504a3863d56e4e645787838913d746973eed7286f38c38dd8ecf3a15"),
    "479": ("21b1631d1691585c17635720c249ee8538730aebfee8b3c4df53c5a6cfa41957",
            "2e10ef2f0d18796182a3fc32221eecc46fe42c61bd5fa86829a42a64abac77b8"),
    "483": ("67ede8c3f1df810bb7bb6a47fc7015d22fab95ec4e5351d4040ffd9aa5fe9d46",
            "12a5c4ea715766ad7a509a6d0f5d011612087babf529fba335783f01332d45b2"),
    "485": ("6983b0c8ec41c27deeaa08aa559a7673c5858aa88da87f23c60806907df471d7",
            "d99bbc83c975059436220d88c6d86511346fdb96d9585dcd616b5e9e9771f00b"),
    "487": ("ce1a142e3e3ce1bb2caee10da530d6978196839cfc7809ede354964e380d91cb",
            "ed066b2c0dd97a7df063c4d207f0a123500901f5deb343f07eaeedf5fb364a78"),
    "950": ("f7d519aa32527fdad7ff6619c4226ed30116be8441732e9281ab344378277b8c",
            "96171692086cc279e4f7898aabb65f14bd0153b1c2df405ac9520f6db70f7d9d"),
    "976": ("c403f811a77e8b25a49e45f09613bdb33cd92ef83f89486deed2537130360013",
            "e0b6e873de63c5ba107b9d722728eeec5ddc7b028de5d7e1a38c2aa04f46193a"),
    "987": ("9e28791a7fde057d11efe491abf38ccefbca4e85573e4a5ef5fa086b8ae9625f",
            "ec7b1c88a8282d0bb5a8bdbf84411027ee139a78b714d2b291b815f9e52d2e2f"),
    "995": ("d07c00ba829dfd30c9ad203293e78859998dffed1e0ca3e6e9fe9222f0a43d14",
            "f9143997d3e87a35294be67bea453fb23ad0e1132af3ae1b3f4ad71616b8d68f"),
    "997": ("4d467a266365fa9d205e6cf339e5d24adf87e966dd37dd8a86e5430f29ac2873",
            "390474742489fa5c55c0498c5c36c29afa193bc22a6d66824c17da5e6a3f92ac"),
    "1009": ("7852a135211306a7d9055eab1d92e01c554cc4396269030aacd4d4c300068211",
             "199732eab754edd1dfc33a16d48840e392d350e5c6c008fea332ae45ee012079"),
    "1521": ("715777d45656880d67aca09e7830d1ee2e2020794d01fedd4dbd97e4cc0b31bf",
             "0355b7feaab33ebab5b281b026591d2c9a865263650ac858b913b1cd19026086"),
    "1532": ("fafcf8f89aa80f50b960fbe357a6798c5cc8d1873928a1baafb369605a77381c",
             "0ed1bd39e1f7a8a593870b9c0e6ebfb9530b9fbc865f66ad3b1832fe64f866ce"),
    "1536": ("b491611022180a8cf9b9f427a6d84a9edc8ec104c70e2abcdf3b5a33742aba80",
             "d7387cd6643ef9cb7a8ceedf86cb4e5ec5cec7af72d0662c8bc4cff8cd4aa4a4"),
    "1542": ("4a5dbe00cfde03da28a8c401ca8a4ddc9f3c0d9468bec764914a98eb97f3c39f",
             "ebe719bce3280a145e44e7b90f526c9abf124a2cfa6ca02bfc00fbcc678b59aa"),
    "1581": ("90dcbffc22827fbee7ed17947a3ba3a678ed5084a158b51d48993a8cfa1b7d42",
             "3dce1e9866897df37e4ec6e4ca109763e0e750f8e227f12d435fb8adaf001d4f"),
    "1597": ("4e5302ffb2a124ea1289579e0be2191256361e32a984b947231dcaeba3798cf1",
             "8be84474dab39b85c0f4225a87546c269e3084553974a62e9f4e424dee0d1ab3"),
    "1599": ("0a4209d2a5a2d3041ea5eeffc226616fd825873a551f453751d85f9c1c87f326",
             "9b48a4495dacabc82d4027aa1832e33a84902c6df7c9077421a9f35e5e044195"),
    "1605": ("062fb9fd0a1f6049fcc2b07f06b72289330b3422e0a84bde3a3ede9d901bb14e",
             "193552cdd672df39fde1615ac45b4232636c013cb950b32ebaa3b5f84bcaa0ec"),
    "1609": ("0e54dc76bcb3765f0a59f33034716d93b124e65e6d54283f4c49ee26db7242f9",
             "648f2d8d1debb4434b772fb5c4e1cf6668794b7847c83ca44357e6a0cb88d597"),
    # Plan `birmingham-vote-linking-fixes`, M8: two tuning meetings of the fresh years whose units the
    # reader of passages joined two documents into (rows 120 and 144 of that plan's rehearsal sample):
    # clip 1440 (2021-04-27) and clip 714 (2013-12-10). The minutes are the cached texts of that plan's
    # second run directory and the item lines are cut whole from its `items-tuning.jsonl`.
    "1440": ("a28677519be94d81e5edbfe00067af2db1b246c800c10bc8d1fa0c71270959ba",
             "e51c5b6ee2f86ceb6edf138bee417e3464ffeb1944ca903074fb589bfed19816"),
    "714": ("fa3f83a030567aa8bb2c60caf331a3bd49c9ded17f6a555f817d33984a7c3309",
            "0cef7ffbcc51d5fcecf19f9ce2c1716f618533100596dc77991ecf624aea8d44"),
}
# Of the fixtures M2 of plan `birmingham-vote-linking-fixes` added: the bytes of the minutes and of the item lines.
BYTES = {"470": (120326, 10822), "945": (103151, 61873), "993": (246277, 114431), "1578": (43101, 31433),
         # M3 of the same plan.
         "980": (224367, 123655), "992": (250135, 143100), "1003": (137781, 68159), "949": (167027, 66766),
         "943": (75299, 55792), "937": (102978, 64606), "477": (95869, 55279), "971": (122206, 82123),
         "1541": (121539, 76832),
         # M4 of the same plan.
         "448": (152903, 94480), "449": (99575, 86599), "450": (67822, 34885), "456": (64494, 36633),
         "474": (150777, 110321), "479": (157666, 82600), "483": (170451, 97689), "485": (90336, 67215),
         "487": (132698, 78417), "950": (80795, 45477), "976": (90829, 54905), "987": (180638, 116237),
         "995": (130260, 84213), "997": (203776, 120784), "1009": (108070, 80498), "1521": (103304, 73167),
         "1532": (191975, 124336), "1536": (153801, 163636), "1542": (79738, 88603), "1581": (161912, 114640),
         "1597": (64155, 57205), "1599": (114143, 80540), "1605": (163332, 69099), "1609": (132869, 83104),
         # M8 of the same plan.
         "1440": (102879, 74459), "714": (180209, 84348)}


@pytest.fixture(autouse=True)
def _without_the_rules_of_an_items_matter(monkeypatch) -> None:
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "MATTER_RULES", (), raising=False)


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
# document under debate (rows 103 and 104 of the reader's second sample, `to cut off debate`, which plan
# `birmingham-vote-passages`, M1, made procedural; the words here are ones the reader still has no kind for).
HEARING = motion("to hear from the applicant on Case No. ZAC2016-00009", "the motion adopted")
ZONING = item(14, 4, "An Ordinance to change zone district boundaries, Case No. ZAC2016-00009. (Submitted by the Mayor)")


def test_a_vote_of_role_unknown_is_unlinked_and_the_other_votes_of_its_unit_take_the_units_item():
    text = "REGULAR MEETING\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED) + HEARING + SAID
    from docket.analysis.vote_passage import read_passages

    assert [(p.role, p.unit) for p in read_passages(text)] == [
        ("unanimous_consent", 0), ("unknown", 0), ("adoption", 0)]
    consent, hearing, adopted = _propose(text, [*AGENDA, ZONING])
    assert _shape(hearing) == ("unlinked", None, (), "role_unknown")
    assert hearing.unit == 0
    # The case number stands in the floor motion's words alone: they are no part of the unit's text.
    assert _shape(consent) == ("link", "text", (11,), None)
    assert _shape(adopted) == ("link", "text", (11,), None)


def test_the_words_of_an_opening_vote_of_role_unknown_stay_in_its_units_text():
    # The floor motion is the first vote after the introduction, so the document is in its passage.
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to hear from the applicant", "the motion adopted") + SAID)
    from docket.analysis.vote_passage import read_passages

    assert [(p.role, p.unit, p.opens_document) for p in read_passages(text)] == [
        ("unknown", 0, True), ("adoption", 0, False)]
    hearing, adopted = _propose(text, AGENDA)
    assert _shape(hearing) == ("unlinked", None, (), "role_unknown")
    assert _shape(adopted) == ("link", "text", (11,), None)


def test_a_unit_of_one_vote_of_role_unknown_is_not_matched():
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to hear from the applicant", "the motion adopted"))
    (hearing,) = _propose(text, AGENDA)
    assert _shape(hearing) == ("unlinked", None, (), "role_unknown")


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
        "consent_section", "consent_stretch", "amount", "case_number", "cited_number", "text",
        "amount+order", "case_number+order", "cited_number+order", "text+order", "text+series",
        "text+motion", "amount+fund", "text+account", "text+body", "text+fact")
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
            + HEARING + document("101-16", LIBRARY) + SAID)
    passages = read_passages(text)
    assert [(p.role, p.unit) for p in passages] == [
        ("unanimous_consent", 0), ("unknown", 0), ("adoption", 2), ("adoption", 2)]
    first = unit_text(passages, text, 0)
    assert first.startswith("The following resolution was introduced") and first.endswith(UC_DECLARED + ".")
    assert "communication" not in first and "hear from the applicant" not in first and "Library" not in first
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
    # The consent agenda's vote takes the consent items less item 24, which the last vote took, and (plan
    # `birmingham-vote-linking-fixes`, M4) less item 12, which the minutes print at their foot under THE
    # FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED.
    assert len(block.item_ids) == 21 and block.evidence == "21 consent items; disposed: 8528"
    assert proposals[13].item_ids[0] not in block.item_ids
    assert {number[i] for i in block.item_ids} == {row["printed_number"] for row in consent} - {"24", "12"}


# --- Nothing in the daily path reads the matcher; the daily adapter reads the passage reader ------
# The two operator's commands that may read the matcher: the pilot's service, and the rematch service
# of plan `birmingham-vote-rematch` (M2), which sets each vote's passage against its meeting's items
# with the matcher and the reader and reads the pilot's item order (`_place`) rather than copy it.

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


REMATCH = "src/docket/services/vote_passage_rematch.py"
RULINGS = "src/docket/services/vote_rulings.py"
REREAD = "src/docket/services/minutes_reread.py"
NO_VOTE = "src/docket/analysis/no_vote_reason.py"


def test_only_the_named_modules_import_the_matcher_and_the_passage_reader():
    # The rules of why an item has no vote weigh an item's words against the minutes by the matcher's own scores, and
    # cut the minutes at the passages it reads (plan `birmingham-vote-rematch`, M6); they propose no link.
    assert _importers("docket.analysis.vote_item_match") == {"src/docket/services/vote_pilot.py", REMATCH, NO_VOTE}
    # The matcher reads the reader's `VotePassage`; the Granicus adapter asks `passage_columns` once
    # a meeting so that each new vote is stored with its own passage, caption, motion, declaration,
    # role and the vote that opened its document (plan `birmingham-vote-passages`, M2), and the
    # re-read's backfill asks it for the stored votes (M3); the rematch service reads both (plan
    # `birmingham-vote-rematch`, M2); and the rulings service reads the passages for its blind
    # sheets, which print each vote's unit (plan `birmingham-vote-rulings`, M3). Nothing the worker
    # or a route calls does, the adapter apart.
    assert _importers("docket.analysis.vote_passage") == {
        "src/docket/services/vote_pilot.py", "src/docket/analysis/vote_item_match.py",
        "src/docket/adapters/granicus.py", REREAD, REMATCH, RULINGS, NO_VOTE}


def test_only_the_pilots_script_imports_the_pilots_service():
    # The rematch and the rulings services reuse the pilot's pairing of stored votes with the minutes
    # (`_pair`) and its order of items (`_place`) rather than copying them.
    assert _importers("docket.services.vote_pilot") == {"scripts/vote_pilot.py", REMATCH, RULINGS}


def test_the_matcher_imports_nothing_of_the_matcher_the_database_or_the_web():
    imports = _imports(ROOT / "src" / "docket" / "analysis" / "vote_item_match.py")
    assert {name for name in imports if name.startswith("docket")} == {
        "docket.analysis.agenda_match", "docket.analysis.agenda_match.is_heading",
        # The words many of the city's items share, a module of data that a script writes.
        "docket.analysis.item_words", "docket.analysis.item_words.COMMON_AMOUNTS", "docket.analysis.item_words.COMMON_WORDS",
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
    assert vote_item_match.REASONS[-6:-3] == EVERY_REFUSAL
    assert (vote_item_match.THIN_SCORE, vote_item_match.THIN_PAIRS) == (0.60, 3)
    # `kind_differs` is built and is not in force: on the old years it took one right link (final-sample
    # row 150) and no link not right that `thin_text` had left (the plan's Decision Log, M3).
    assert vote_item_match.REFUSALS[-2:] == ("thin_text", "series_differs")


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


# --- The consent items the minutes dispose of otherwise (plan `birmingham-vote-linking-fixes`, M4) ----
#
# The clerk closes the minutes with what was done with no roll call: under a heading in capitals, each
# matter that was deferred or referred, in the words of its agenda item; then ALL OTHER MATTERS WENT OVER
# and the signatures; then, in mixed case, `NOTE: The following matters were withdrawn:`. A consent item
# printed there and not among the consent agenda's resolutions was not adopted by the consent agenda's
# vote. Every heading below is the clerk's own line, with a meeting of 2010, 2016 or 2022 that prints it.

SIGNS = "A Resolution approving payment to Vulcan Signs in the amount of $7,250.40 for street signs"
MOWERS = "A Resolution accepting the bid of Magic City Mowers for mowing equipment"
ASSESSED = "BE IT RESOLVED that a special assessment of $411.07 be fixed against 12 Elm Street."
BOUGHT = "BE IT RESOLVED that the bid of Magic City Mowers for mowing equipment be accepted."
WENT_OVER = ("ALL OTHER MATTERS WENT OVER\nUpon motion by the Presiding Officer, the Council adjourned at 11:17 o’clock "
             "a.m.\nApproved: July 5, 2016\nPRESIDENT OF THE COUNCIL\nPrinted Name\nCITY CLERK\nPrinted Name\n"
             "APPROVED AS TO FORM:\nCITY ATTORNEY\nPrinted Name\n")


def _deferred(words: str) -> str:
    """A matter disposed of with no roll call, as the clerk prints it under a heading at the foot."""
    return ("Councilmember Austin made a motion which motion was seconded by Councilmember Roberson and adopted, "
            f"that “{words},” be deferred to the regular\nmeeting on Tuesday, April 12, 2016 at 9:30 o’clock a.m.\n")


def _foot(*parts: str) -> str:
    """A meeting whose consent agenda prints items 1 and 3 of CONSENT_AGENDA, and the foot of its minutes."""
    return "REGULAR MEETING\n" + _block(ASSESSED, BOUGHT) + "".join(parts)


ALL_THREE = ("link", "consent_section", (21, 22, 23), None)
LESS_SIGNS = ("link", "consent_section", (21, 23), None)

# The clerk's headings of disposition, and a meeting whose minutes print each.
DISPOSITION_LINES = [
    "THE FOLLOWING MATTERS WERE DEFERRED:",                                  # clips 451, 474, 483
    "THE FOLLOWING MATTER(S) WERE DEFERRED:",                                # clips 950, 949, 995
    "THE FOLLOWING MATTER WAS DEFERRED:",                                    # clips 449, 456, 1609
    "THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:",                       # clips 450, 987, 1542
    "THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:",                   # clips 937, 1003
    "THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:",                     # clip 451
    "THE FOLLOWING MATTERS WERE REFERRED TO THE COMMITTEE:",                 # clip 438
    "THE FOLLOWING ITEMS WERE REFERRED TO COMMITTEE:",                       # clip 448
    "THE FOLLOWING MATTER WAS REFERRED TO PUBLIC SAFTEY COMMITTEE:",         # clip 485
    "THE FOLLOWING MATTER WAS REFERRED TO THE TRANSPORTATION AND\nCOMMUNICATION COMMITTEE",    # clip 479
    "THE FOLLOWING MATTER WAS REFERRED TO THE PUBLIC SAFETY\nCOMMITTEE:",                      # clip 1605
    "THE FOLLOWING MATTER(S) WERE REFERRED:",                                # clip 1008
    "THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED:",              # clips 1602, 1536
    "THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED:",          # clips 487, 976, 1581
    "THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND DEFERRED:",            # clip 483
    "THE FOLLOWING MATTER WAS INTRODUCED, READ AND DEFERRED:",               # clip 450
    "THE FOLLOWING MATTERS WERE INTRODUCED READ AND DEFERRED:",              # clip 1599
    "THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND REFERRED:",          # clip 737's form, of 2012
    "THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND REFERRED TO\nTHE BUDGET AND FINANCE COMMITTEE:",   # clip 480
    "NOTE: The following matters were withdrawn:",                           # clips 448, 451, 997 and most others
    "NOTE: The following matter was withdrawn:",                             # clips 450, 479
    "NOTE: The following matters was withdrawn:",                            # clip 466
    "The following matters were withdrawn:",                                 # clip 446
]


@pytest.mark.parametrize("heading", DISPOSITION_LINES)
def test_a_consent_item_under_a_heading_of_disposition_is_left_out_of_the_consent_vote(heading):
    (block,) = _propose(_foot(heading + "\n", _deferred(SIGNS), WENT_OVER), CONSENT_AGENDA)
    assert _shape(block) == LESS_SIGNS
    assert block.evidence == "2 consent items; disposed: 22"
    # With the same words under no heading the vote takes the item: it is the heading that disposes.
    (block,) = _propose(_foot(_deferred(SIGNS), WENT_OVER), CONSENT_AGENDA)
    assert _shape(block) == ALL_THREE and block.evidence == "3 consent items"


def test_the_headings_of_disposition_are_four_kinds():
    from docket.analysis import vote_item_match

    assert len(vote_item_match.DISPOSITION_HEADINGS) == 4
    assert vote_item_match.TEXT_FLOOR == 0.5


@pytest.mark.parametrize("heading", [
    "ALL OTHER MATTERS WENT OVER",                                           # every meeting
    "ALL OTHER MATTERS WENT OVER.",                                          # clip 451
    "THE FOLLOWING MATTER WAS INTRODUCED, READ, AND HELD OVER:",             # clip 1009: a first reading, no disposal
    "THE FOLLOWING MATTER(S) WERE HELD OVER:",
    "THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND HELD\nOVER:",        # clip 1008
    "The following was read by the City Clerk:",                             # clip 1532
    "The following items were tabled:",                                      # clip 1579
    "NOTE: The signature on this assignment must correspond with the name of the registered owner",   # a bond form
    "The following matters were deferred:",                                  # not the clerk's line: hers is in capitals
    "the following matters were withdrawn:",
    "THE FOLLOWING MATTERS WERE ADOPTED:",
    "PRESIDENT OF THE COUNCIL",
])
def test_a_line_that_is_no_heading_of_disposition_disposes_of_nothing(heading):
    (block,) = _propose(_foot(heading + "\n", _deferred(SIGNS), WENT_OVER), CONSENT_AGENDA)
    assert _shape(block) == ALL_THREE and block.evidence == "3 consent items"


def test_a_heading_of_disposition_is_a_whole_line():
    # The words of a heading inside a sentence, or with more on the line, are no heading.
    for line in ("The clerk announced THE FOLLOWING MATTERS WERE DEFERRED:",
                 "THE FOLLOWING MATTERS WERE DEFERRED: as the President ruled",
                 "NOTE: The following matters were withdrawn: none"):
        (block,) = _propose(_foot(line + "\n", _deferred(SIGNS), WENT_OVER), CONSENT_AGENDA)
        assert _shape(block) == ALL_THREE, line
    # White space about it is not more on the line.
    (block,) = _propose(_foot("  THE FOLLOWING MATTERS WERE DEFERRED: \t\n", _deferred(SIGNS), WENT_OVER), CONSENT_AGENDA)
    assert _shape(block) == LESS_SIGNS
    (block,) = _propose(_foot("The following matters were withdrawn: \t\n", SIGNS + ".\n"), CONSENT_AGENDA)
    assert _shape(block) == LESS_SIGNS


@pytest.mark.parametrize("closing", [
    "ALL OTHER MATTERS WENT OVER\n",
    "ALL OTHER MATTERS WENT OVER.\n",
    "THE FOLLOWING MATTER WAS INTRODUCED, READ, AND HELD OVER:\n",
    "NOTE: The following items were deleted from the list:\n",
])
def test_a_disposing_stretch_ends_at_the_next_heading_of_another_kind(closing):
    # The kennel's revocation is deferred; the signs' payment is printed after a heading of another kind.
    kennel = _deferred("A Resolution revoking the kennel license of Barkley Boarding on Oporto Avenue")
    (block,) = _propose(_foot("THE FOLLOWING MATTERS WERE DEFERRED:\n", kennel, closing, _deferred(SIGNS)), CONSENT_AGENDA)
    assert _shape(block) == ALL_THREE and block.evidence == "3 consent items"
    # Nothing of the foot's own ends it: a page stamp, a line of a legal description in capitals, a signature
    # line; nor a sentence that opens with a heading's words and is not in capitals.
    between = ("MAR 29 2016 38\nLOT 8 BLK 1 NORTH BHAM LD COS\nPRESIDENT OF THE COUNCIL\n"
               "THE FOLLOWING is a true copy of the motion:\nALL OTHER MATTERS of the day were continued\n")
    (block,) = _propose(_foot("THE FOLLOWING MATTERS WERE DEFERRED:\n", kennel, between, _deferred(SIGNS)), CONSENT_AGENDA)
    assert _shape(block) == LESS_SIGNS


def test_each_heading_of_disposition_opens_a_disposing_stretch_of_its_own():
    # As clip 451 prints them: the deferred, the referred, ALL OTHER MATTERS WENT OVER, and the withdrawn.
    foot = ("THE FOLLOWING MATTERS WERE DEFERRED:\n" + _deferred(SIGNS)
            + "THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:\n"
            + _deferred("A Resolution revoking the kennel license of Barkley Boarding on Oporto Avenue")
            + WENT_OVER + "NOTE: The following matters were withdrawn:\n" + MOWERS + ".\n")
    (block,) = _propose(_foot(foot), CONSENT_AGENDA)
    # The mowers' bid stands under `withdrawn` and in the consent agenda's stretch, and is kept.
    assert _shape(block) == LESS_SIGNS
    text = "REGULAR MEETING\n" + _block(ASSESSED) + foot
    (block,) = _propose(text, CONSENT_AGENDA)
    assert _shape(block) == ("link", "consent_section", (21,), None)
    assert block.evidence == "1 consent items; disposed: 22 23"


def test_an_item_whose_words_stand_in_the_consent_stretch_and_under_a_heading_is_kept():
    # The clerk lists under `withdrawn` the parcels struck from a resolution the consent agenda adopted.
    withdrawn = "NOTE: The following matters were withdrawn:\nA Resolution fixing a special assessment of $411.07 against 12 Elm Street.\n"
    (block,) = _propose(_foot(WENT_OVER, withdrawn), CONSENT_AGENDA)
    assert _shape(block) == ALL_THREE and block.evidence == "3 consent items"


FOUR_WORDS = [item(41, 1, "alfa bravo charlie delta", consent=True), item(42, 2, "echo foxtrot golf hotel", consent=True)]


@pytest.mark.parametrize("in_block,under_heading,taken", [
    ("echo", "alfa bravo charlie delta", (42,)),          # none of four in the block, four of four under the heading
    ("echo", "alfa bravo zulu", (42,)),                   # two of four under the heading: at the floor, disposed
    ("echo", "alfa zulu", (41, 42)),                      # one of four: under the floor, not disposed
    ("echo alfa", "alfa bravo charlie delta", (42,)),     # one of four in the block: under the floor, disposed
    ("echo alfa bravo", "alfa bravo charlie delta", (41, 42)),     # two of four in the block: at the floor, kept
])
def test_the_floor_is_asked_under_the_heading_and_in_the_consent_stretch(in_block, under_heading, taken):
    text = ("REGULAR MEETING\n" + _block(f"BE IT RESOLVED that {in_block} be approved.")
            + f"THE FOLLOWING MATTER WAS DEFERRED:\n{under_heading}\n" + WENT_OVER)
    (block,) = _propose(text, FOUR_WORDS)
    assert block.item_ids == taken


def test_a_words_weight_is_the_meetings_under_a_heading_as_in_text():
    # `golf` and `hotel` stand in both items and weigh a half each: item 1's two own words are two thirds of it.
    agenda = [item(41, 1, "alfa bravo golf hotel", consent=True), item(42, 2, "echo foxtrot golf hotel", consent=True)]
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that echo foxtrot be approved.")
            + "THE FOLLOWING MATTER WAS DEFERRED:\ngolf hotel\n" + WENT_OVER)
    (block,) = _propose(text, agenda)
    assert block.item_ids == (41, 42)          # a third of each item: under the floor
    text = text.replace("golf hotel\n", "alfa golf\n")
    (block,) = _propose(text, agenda)
    assert block.item_ids == (42,)             # a third and a sixth of item 1: at the floor
    # And in the consent stretch: `golf hotel` there is a third of item 1, under the floor, so it is disposed.
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that golf hotel be approved.")
            + "THE FOLLOWING MATTER WAS DEFERRED:\nalfa bravo\n" + WENT_OVER)
    (block,) = _propose(text, agenda)
    assert block.item_ids == (42,)


def test_only_a_stretch_that_is_no_votes_disposes():
    from docket.analysis.vote_passage import read_passages

    # The heading and the signs' payment stand inside the passage of a vote that follows (a motion with no
    # document introduced starts where the vote before stopped): that is a vote's own stretch.
    text = _foot("THE FOLLOWING MATTERS WERE DEFERRED:\n", _deferred(SIGNS),
                 motion("to suspend the rules to allow additional time to speak", "the motion adopted"))
    passages = read_passages(text)
    assert passages[1].start == passages[0].declared_end and "DEFERRED:" in text[passages[1].start:passages[1].end]
    block = _propose(text, CONSENT_AGENDA)[0]
    assert _shape(block) == ALL_THREE
    # Between two votes, before the line that introduces the next document, it is no vote's and disposes.
    text = _foot("THE FOLLOWING MATTERS WERE DEFERRED:\n", _deferred(SIGNS), document("300-16", LIBRARY))
    passages = read_passages(text)
    assert "DEFERRED:" in text[passages[0].declared_end:passages[1].start]
    block, library = _propose(text, CONSENT_AGENDA)
    assert _shape(block) == LESS_SIGNS and block.evidence == "2 consent items; disposed: 22"
    assert _shape(library) == ("link", "text", (24,), None)
    # What the minutes print before the first vote is no stretch between votes.
    text = ("REGULAR MEETING\nTHE FOLLOWING MATTERS WERE DEFERRED:\n" + _deferred(SIGNS) + _block(ASSESSED, BOUGHT))
    assert _shape(_propose(text, CONSENT_AGENDA)[0]) == ALL_THREE


def test_disposing_stretches_are_what_follows_each_heading_of_disposition():
    from docket.analysis.vote_item_match import disposing_stretches
    from docket.analysis.vote_passage import read_passages

    text = _foot("Councilmember Abbott absented herself.\nTHE FOLLOWING MATTERS WERE DEFERRED:\n", "one\n",
                 document("300-16", LIBRARY), "THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:\ntwo\n", WENT_OVER,
                 "NOTE: The following matters were withdrawn:\nthree\n")
    assert disposing_stretches(read_passages(text), text) == ["\none\n", "\ntwo\n", "\nthree\n"]
    assert disposing_stretches([], text) == []


def test_only_a_consent_item_the_vote_would_take_is_disposed():
    # The library appointment is no consent item; the signs' payment was pulled and voted on by itself.
    pulled = "BE IT RESOLVED that payment to Vulcan Signs in the amount of $7,250.40 for street signs be approved."
    foot = ("THE FOLLOWING MATTERS WERE DEFERRED:\n" + _deferred(SIGNS)
            + _deferred("A Resolution appointing Harriet Quimby to the Library Board for a term of four years"))
    block, signs = _propose(_foot(document("300-16", pulled), foot, WENT_OVER), CONSENT_AGENDA)
    assert _shape(signs) == ("link", "amount", (22,), None)
    assert _shape(block) == LESS_SIGNS and block.evidence == "2 consent items"


def test_a_consent_vote_whose_every_item_is_disposed_is_unlinked_and_says_why():
    one = [CONSENT_AGENDA[1], CONSENT_AGENDA[3]]
    (block,) = _propose(_foot("THE FOLLOWING MATTER WAS DEFERRED:\n", _deferred(SIGNS), WENT_OVER), one)
    assert _shape(block) == ("unlinked", None, (), "no_consent_items") and block.evidence == "disposed: 22"
    (block,) = _propose(_foot(WENT_OVER), [CONSENT_AGENDA[3]])
    assert _shape(block) == ("unlinked", None, (), "no_consent_items") and block.evidence is None


def test_the_other_rows_of_a_disposed_item_are_not_the_consent_votes():
    twice = [*CONSENT_AGENDA, {**item(25, 2, SIGNS + ". (Submitted by the Mayor)", consent=True), "position": 5}]
    (block,) = _propose(_foot("THE FOLLOWING MATTER WAS DEFERRED:\n", _deferred(SIGNS), WENT_OVER), twice)
    assert (block.item_ids, block.other_rows, block.evidence) == ((21, 23), (), "2 consent items; disposed: 22")
    (block,) = _propose(_foot(WENT_OVER), twice)
    assert (block.item_ids, block.other_rows) == ((21, 22, 23), (25,))


def _consent_vote(clip: str):
    """Of a fixture meeting: the consent agenda's vote, and its items' printed numbers by id."""
    text, items = _fixture(clip)
    number = {row["item_id"]: row["printed_number"] for row in items}
    (block,) = [p for p in _propose(text, items) if p.method == "consent_section"]
    return block, number


# The candidates the M4 session read (docs/research/2026-12-29-vote-linking-fixes/m4-candidates.txt):
# of each meeting, the consent items whose document the clerk prints under a heading of disposition and not
# among the consent agenda's resolutions, with the heading, and the evidence of the consent agenda's vote.
# None of the 37 was adopted by the consent agenda's vote, by the session's reading of the minutes.
DISPOSED = [
    # tuning
    ("448", {"12": "withdrawn"}, "24 consent items; disposed: 52212"),
    ("451", {"32": "withdrawn"}, "29 consent items; disposed: 52018"),
    ("483", {"3": "DEFERRED"}, "53 consent items; disposed: 50419"),
    ("485", {"35": "REFERRED TO PUBLIC SAFTEY COMMITTEE"}, "36 consent items; disposed: 50309"),
    ("937", {"24": "REFERRED TO COMMITTEE"}, "38 consent items; disposed: 32945"),
    ("950", {"10": "DEFERRED", "17": "DEFERRED"}, "31 consent items; disposed: 32342 32344"),
    ("997", {"34": "withdrawn", "88": "withdrawn"}, "92 consent items; disposed: 30457 30461"),
    ("1009", {"4": "DEFERRED"}, "54 consent items; disposed: 29358"),
    ("1602", {"12": "INTRODUCED, READ, AND DEFERRED"}, "21 consent items; disposed: 8528"),
    # held_out
    ("450", {"4": "REFERRED TO COMMITTEE"}, "20 consent items; disposed: 52099"),
    ("474", {"4": "DEFERRED"}, "37 consent items; disposed: 50821"),
    ("479", {"32": "REFERRED TO THE TRANSPORTATION AND COMMUNICATION COMMITTEE"}, "26 consent items; disposed: 50637"),
    ("487", {"7": "withdrawn", "48": "INTRODUCED, READ, AND DEFERRED"}, "46 consent items; disposed: 50200 50205"),
    ("949", {"8": "DEFERRED"}, "32 consent items; disposed: 32411"),
    ("987", {"8": "withdrawn"}, "49 consent items; disposed: 31410"),
    ("1003", {"59": "REFERRED TO COMMITTEE"}, "56 consent items; disposed: 29878"),
    ("1541", {"24": "withdrawn"}, "49 consent items; disposed: 52799"),
    ("1542", {"12": "REFERRED TO COMMITTEE"}, "34 consent items; disposed: 10071"),
    ("1605", {"4": "REFERRED TO THE PUBLIC SAFETY COMMITTEE"}, "43 consent items; disposed: 8484"),
    ("1609", {"6": "DEFERRED"}, "59 consent items; disposed: 8387"),
    # reserve
    ("449", {"10": "withdrawn"}, "26 consent items; disposed: 52123"),
    ("456", {"4": "DEFERRED"}, "20 consent items; disposed: 51839"),
    ("976", {"36": "INTRODUCED, READ, AND DEFERRED"}, "32 consent items; disposed: 31704"),
    ("995", {"8": "DEFERRED", "9": "withdrawn", "13": "DEFERRED", "14": "DEFERRED"},
     "44 consent items; disposed: 30636 30637 30638 30639"),
    ("1521", {"1": "DEFERRED", "2": "DEFERRED"}, "39 consent items; disposed: 10908 10909"),
    ("1581", {"39": "INTRODUCED, READ, AND DEFERRED"}, "55 consent items; disposed: 9054"),
    ("1597", {"7": "withdrawn"}, "32 consent items; disposed: 8721"),
    ("1599", {"15": "INTRODUCED READ AND DEFERRED", "18": "INTRODUCED READ AND DEFERRED", "36": "withdrawn"},
     "43 consent items; disposed: 8661 8663 8666"),
]


@pytest.mark.parametrize("clip,gone,evidence", DISPOSED, ids=[row[0] for row in DISPOSED])
def test_the_consent_vote_does_not_take_the_items_the_minutes_print_as_deferred_referred_or_withdrawn(clip, gone, evidence):
    block, number = _consent_vote(clip)
    taken = {number[item_id] for item_id in block.item_ids}
    assert not taken & set(gone)
    assert block.evidence == evidence
    assert [number[int(item_id)] for item_id in evidence.split("disposed: ")[1].split()] == list(gone)
    assert len(block.item_ids) == int(evidence.split()[0])


def test_the_candidates_read_are_37_items_of_28_meetings():
    assert (sum(len(gone) for _clip, gone, _evidence in DISPOSED), len(DISPOSED)) == (37, 28)


def test_the_avia_revocation_of_clip_474_is_deferred_by_its_own_motion_and_is_not_the_consent_votes():
    # Row 5 of the pilot's final sample (stored vote 9503; `wrong` in the operator's column): the consent
    # agenda's vote was given item 4, `A Resolution revoking the Certificates of Public Necessity and
    # Convenience issued to Avia Valet and Parking Services`, which the minutes print after the last tally
    # under THE FOLLOWING MATTERS WERE DEFERRED: `Councilmember Hoyt made a motion ... be deferred to the
    # regular meeting on Tuesday, August 10, 2010`.
    text, items = _fixture("474")
    block, number = _consent_vote("474")
    taken = {number[item_id] for item_id in block.item_ids}
    assert "4" not in taken and block.evidence == "37 consent items; disposed: 50821"
    deferred = text[text.index("THE FOLLOWING MATTERS WERE DEFERRED:"):text.index("ALL OTHER MATTERS WENT OVER.")]
    assert "issued to Avia Valet and Parking Services" in " ".join(deferred.split())
    # Item 5, the like revocation of the Hill Cab Company's certificates, shares the deferred resolution's
    # stock words and is among the consent agenda's resolutions (No. 1160-10): it stays.
    assert "5" in taken
    assert "RESOLUTION NO. 1160-10" in text and "d/b/a Hill Cab Company" in text
    # Two consent items of the meeting that the minutes print in the consent stretch stay: item 6, the
    # abatement of nuisances, and item 7, the special assessment for weeds declared by Resolution No. 1088-08.
    assert {"6", "7"} <= taken
    assert "WHEREAS, on Tuesday, September 9, 2008, by Resolution No. 1088-08 by the Council" in text


def test_what_the_rule_does_not_reach_in_clip_474_stays_with_the_consent_vote():
    block, number = _consent_vote("474")
    taken = {number[item_id] for item_id in block.item_ids}
    # Item 46 is a stub row (`CONSENT ITEM 46. WITH 1 & 21`) whose matter the minutes adopt apart, as
    # Resolution No. 1193-10; its own vote cannot be linked to a stub, and no heading names it. Not right.
    assert "46" in taken
    # Item 49, the expense accounts, is laid on the table by a motion printed between two votes, under no
    # heading (`that "A Resolution approving the itemized expense accounts of city employees." be laid on
    # the table`). Not right, and not reached.
    assert "49" in taken


def test_the_judgment_of_clip_1532_that_was_only_read_stays_with_the_consent_vote():
    # Row 8 of the pilot's second tuning sample: item 27, the judgment in favor of Sharon Alexander, which
    # the minutes print only later, with no vote, under `The following was read by the City Clerk:`. That
    # line says the matter was read, not what was done with it, and is no heading of disposition. A known
    # consent miss the rule does not reach.
    text, _items = _fixture("1532")
    assert "The following was read by the City Clerk:\nPursuant to the provisions of §2-3-27" in text
    block, number = _consent_vote("1532")
    assert "27" in {number[item_id] for item_id in block.item_ids}
    assert "disposed" not in block.evidence


def test_in_clip_1536_the_rule_takes_a_like_item_and_leaves_the_one_deferred():
    # What the rule costs, kept in sight. The minutes defer, under THE FOLLOWING MATTER WAS INTRODUCED,
    # READ, AND DEFERRED, the ordinance `transferring $6,525.00 from City Council, Professional
    # Fees-Consulting and appropriating $6,252.00 to Parks and Recreation for Camp at Legion Field`, which
    # is item 81. Item 80 is a like ordinance of the same series (`transferring $6,000.00 from City
    # Council, Professional Fees-Consulting`), which the consent agenda adopts as Ordinance No. 22-44 in a
    # table whose figures the text prints letter by letter (`$ ( 6 ,0 0 0 .0`). Item 80 holds the deferred
    # ordinance's words at 0.525 and the consent stretch's at 0.427 and is left out: a right link lost.
    # Item 81 holds the consent stretch's words at 0.538 and stays: a link not right, not reached.
    text, _items = _fixture("1536")
    assert "appropriating $6,252.00 to Parks and Recreation for Camp at\nLegion Field.,” be deferred" in text
    block, number = _consent_vote("1536")
    taken = {number[item_id] for item_id in block.item_ids}
    assert block.evidence == "74 consent items; disposed: 10188"
    assert "80" not in taken and "81" in taken


def test_two_consent_items_the_minutes_print_among_the_consent_agendas_resolutions_stay():
    # Clip 483: item 4, the revocation of Rare Transportation's certificates, is Resolution No. 1423-10 of
    # the consent agenda, and shares the stock words of the Avia revocation deferred at the foot (item 3).
    text, _items = _fixture("483")
    assert "RESOLUTION NO. 1423-10\nWHEREAS, three (3) Certificates of Public Necessity and Convenience" in text
    block, number = _consent_vote("483")
    taken = {number[item_id] for item_id in block.item_ids}
    assert "4" in taken and "3" not in taken
    # Clip 1541: item 3, the special assessment for weeds, of which the clerk lists one parcel under
    # `withdrawn`; the consent agenda adopts the assessment for the others.
    block, number = _consent_vote("1541")
    taken = {number[item_id] for item_id in block.item_ids}
    assert "3" in taken and "24" not in taken


# --- A vote declared before the token that named its unit's item ---------------------------------

# Plan `birmingham-vote-linking-fixes`, M8. The reader of passages can join two documents in one unit: a
# second document printed with no line of introduction, or one opened by `to pick up the following
# ordinance from the table:`. A number of the second document then named the second's item for the
# votes on the first, which were taken before that number stood in the minutes; both wrong links of
# that plan's rehearsal sample were such votes. A link a token made is not proposed for a vote of
# the unit that came before the stretch in which a naming token first stands, when that stretch
# prints a document's heading of its own: `token_after_vote`. Each test shows the link the matcher
# gave before by taking the refusal out of `ANCHOR_REFUSALS`.

SECOND_MOVED = ("\nThe resolution was read by the City Clerk, whereupon Councilmember Abbott moved its adoption" + ROLL
                + tally("the resolution adopted"))
RESCINDS = item(44, 4, "A Resolution rescinding Resolution No. 54-09 adopted by the Council.")
REZONES = item(44, 4, "An Ordinance to amend the zoning map (Case No. ZAC2016-00012) filed by the owner.")
PAYS = item(44, 4, "A Resolution approving payment to Vulcan Signs in the amount of $7,250.40 for street signs.")
SIGNS_PAID = "BE IT RESOLVED that payment to Vulcan Signs in the amount of $7,250.40 for street signs be approved."


def _anchor_refusals(monkeypatch, *names: str) -> None:
    from docket.analysis import vote_item_match

    monkeypatch.setattr(vote_item_match, "ANCHOR_REFUSALS", names)


# A second document printed in the unit with no line of introduction, as clip 1440 prints one: a motion to pick
# it up from the table, then its heading. The reader keeps it in the unit before because the motion's words
# stand before the heading; a document printed bare, straight after the declaration before, opens its own unit
# since plan `birmingham-vote-passages`, M1 (the shape of clip 714), so these texts no longer use that shape.
PICKED_UP = ("Councilmember Abbott made a motion which was seconded by Councilmember Austin, and adopted, to pick up "
             "the following resolution from the table:\n")


def _joined(second: str, *more: str) -> str:
    """The Library Board's resolution adopted, then a second resolution picked up from the table in the same unit."""
    return ("REGULAR MEETING\n" + document("100-16", LIBRARY) + PICKED_UP + "RESOLUTION NO. 101-16\n" + second
            + SECOND_MOVED + "".join(more))


def test_the_refusal_of_a_token_after_the_vote_has_its_reason_and_its_switch():
    from docket.analysis import vote_item_match

    assert vote_item_match.TOKEN_AFTER_VOTE == "token_after_vote"
    assert vote_item_match.REASONS[-3] == "token_after_vote"
    assert vote_item_match.ANCHOR_REFUSALS == ("token_after_vote",)
    assert "token_after_vote" not in vote_item_match.REFUSALS


@pytest.mark.parametrize("second, printed, named, method, evidence", [
    (f"{PLAIN}, and that Resolution No. 54-09 be rescinded", "54-09", RESCINDS, "cited_number", "54-09"),
    (f"Case No. ZAC2016-00012\n{PLAIN}", "ZAC2016-00012", REZONES, "case_number", "ZAC201600012"),
    (SIGNS_PAID, "$7,250.40", PAYS, "amount", "7250.40"),
], ids=["cited_number", "case_number", "amount"])
def test_a_vote_before_a_second_document_whose_token_names_the_units_item_is_not_given_the_item(
        monkeypatch, second, printed, named, method, evidence):
    from docket.analysis.vote_passage import read_passages

    text = _joined(second)
    first, later = read_passages(text)
    # The reader joins the two: the second vote names the first as its unit, and the first vote's own
    # stretch ends at its declaration, before the second document.
    assert (first.unit, later.unit) == (0, 0)
    assert printed not in text[first.start:first.declared_end] and printed in text[later.start:later.declared_end]
    library, signs = _propose(text, [*AGENDA, named])
    assert _why(library) == ("unlinked", "token_after_vote", (), f"item 44 by {method}: {evidence}")
    assert _why(signs) == ("link", method, (44,), evidence)
    # Before the refusal every vote of the unit took the item the token names.
    _anchor_refusals(monkeypatch)
    assert [_why(p) for p in _propose(text, [*AGENDA, named])] == [("link", method, (44,), evidence)] * 2


def test_the_votes_of_a_unit_from_the_token_on_keep_the_item():
    # A third vote of the unit, with no number in its own stretch: the number stood before it.
    text = _joined(f"{PLAIN}, and that Resolution No. 54-09 be rescinded", SAID)
    first, second, third = _propose(text, [*AGENDA, RESCINDS])
    assert (first.unit, second.unit, third.unit) == (0, 0, 0)
    assert _why(first)[:2] == ("unlinked", "token_after_vote")
    assert _why(second) == _why(third) == ("link", "cited_number", (44,), "54-09")


def test_a_token_in_the_document_before_the_first_vote_names_the_item_for_every_vote():
    # One document, a motion for unanimous consent and the adoption: the number stands before both votes.
    text = ("REGULAR MEETING\n"
            + document("100-16", f"{PLAIN}, and that Resolution No. 54-09 be rescinded", moved=UC.replace("made", "then made"),
                       declared=UC_DECLARED) + SAID)
    first, second = _propose(text, [*OTHERS, RESCINDS])
    assert (first.unit, second.unit) == (0, 0)
    assert _why(first) == _why(second) == ("link", "cited_number", (44,), "54-09")


def test_a_token_that_first_stands_in_a_votes_own_stretch_names_the_item_for_that_vote():
    # The second vote's own stretch prints a heading and the token: it is no vote before the token's stretch.
    text = _joined(f"{PLAIN}, and that Resolution No. 54-09 be rescinded")
    _first, second = _propose(text, [*AGENDA, RESCINDS])
    assert _why(second) == ("link", "cited_number", (44,), "54-09")
    # A stretch runs to the end of its vote's declaration, as the unit's text does: a number only there is the vote's.
    (proposal,) = _propose("REGULAR MEETING\n" + document(
        "100-16", PLAIN, declared="the resolution rescinding Resolution No. 54-09 adopted"), [*OTHERS, RESCINDS])
    assert _why(proposal) == ("link", "cited_number", (44,), "54-09")
    # And a number that stands only in the second document's declaration is in the second's stretch.
    declared = ("REGULAR MEETING\n" + document("100-16", LIBRARY) + PICKED_UP + "RESOLUTION NO. 101-16\n" + PLAIN
                + SECOND_MOVED.replace("the resolution adopted", "the resolution rescinding Resolution No. 54-09 adopted"))
    first, second = _propose(declared, [*AGENDA, RESCINDS])
    assert (first.unit, second.unit) == (0, 0)
    assert _why(first) == ("unlinked", "token_after_vote", (), "item 44 by cited_number: 54-09")
    assert _why(second) == ("link", "cited_number", (44,), "54-09")


def test_a_token_between_two_votes_under_no_heading_names_the_item_for_both(monkeypatch):
    # The clerk's note of a case number between the motion for unanimous consent and the adoption: no second
    # document, so the first vote keeps the item (`test_the_words_before_a_later_vote_of_the_unit_are_the_units`).
    between = "The Clerk noted that the matter is Case No. ZAC2016-00012.\n"
    text = "REGULAR MEETING\n" + document("100-16", PLAIN, moved=UC, declared=UC_DECLARED) + between + SAID
    first, second = _propose(text, [*OTHERS, REZONES])
    assert _why(first) == _why(second) == ("link", "case_number", (44,), "ZAC201600012")
    # A heading in small letters is no document's heading.
    lower = text.replace(between, "The Clerk noted that Resolution No. 7-16 is of Case No. ZAC2016-00012.\n")
    assert [_why(p) for p in _propose(lower, [*OTHERS, REZONES])] == [("link", "case_number", (44,), "ZAC201600012")] * 2
    # The same note under a document's heading is read as a second document.
    headed = text.replace(between, PICKED_UP.replace("resolution", "ordinance") + "ORDINANCE NO. 2046-G\n" + between)
    first, second = _propose(headed, [*OTHERS, REZONES])
    assert (first.unit, second.unit) == (0, 0)
    assert _why(first) == ("unlinked", "token_after_vote", (), "item 44 by case_number: ZAC201600012")
    assert _why(second) == ("link", "case_number", (44,), "ZAC201600012")


def test_a_document_printed_again_as_amended_is_read_as_a_second_document():
    # What the rule cannot tell from two documents: the amendment is voted, then the resolution is printed
    # again as amended under its own number, and only there stands the amount that names the item.
    text = ("REGULAR MEETING\n"
            + document("100-16", PLAIN, moved="made a motion to amend the resolution by striking Section 2",
                       declared="the motion to amend adopted")
            + "Councilmember Abbott made a motion that the resolution be adopted as amended as follows:\n"
              "RESOLUTION NO. 101-16\n" + SIGNS_PAID + "\n" + ROLL.lstrip(", ").capitalize() + tally("the resolution adopted"))
    amend, adoption = _propose(text, [*OTHERS, PAYS])
    assert (amend.unit, adoption.unit) == (0, 0)
    assert _why(amend) == ("unlinked", "token_after_vote", (), "item 44 by amount: 7250.40")
    assert _why(adoption) == ("link", "amount", (44,), "7250.40")


def test_one_of_the_tokens_that_named_the_item_is_enough():
    # Two amounts name the item; the first vote had one of them before it.
    pays = item(44, 4, "A Resolution approving payments of $7,250.40 and $411.07 to Vulcan Signs for street signs.")
    text = ("REGULAR MEETING\n" + document("100-16", "BE IT RESOLVED that payment to Vulcan Signs of $7,250.40 for street signs "
                                                     "be approved.")
            + PICKED_UP + "RESOLUTION NO. 101-16\nBE IT RESOLVED that a further payment of $411.07 be approved." + SECOND_MOVED)
    first, second = _propose(text, [*OTHERS, pays])
    assert (first.unit, second.unit) == (0, 0)
    assert _why(first) == _why(second) == ("link", "amount", (44,), "411.07 7250.40")


def test_a_token_of_another_method_before_the_vote_does_not_stand_for_the_one_that_named_the_item():
    # The first document prints an amount that names nothing; the case number of the second names the item.
    text = ("REGULAR MEETING\n" + document("100-16", f"{PLAIN} in the amount of $7,250.40")
            + PICKED_UP + f"RESOLUTION NO. 101-16\nCase No. ZAC2016-00012\n{PLAIN}" + SECOND_MOVED)
    first, second = _propose(text, [*OTHERS, REZONES])
    assert _why(first) == ("unlinked", "token_after_vote", (), "item 44 by case_number: ZAC201600012")
    assert _why(second) == ("link", "case_number", (44,), "ZAC201600012")


def test_the_item_a_token_named_stays_out_of_the_consent_agendas_vote_though_a_vote_of_the_unit_is_refused():
    # The unit keeps its item: item 2 of the consent agenda was voted on by itself, in the second document.
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment be fixed.")
            + document("300-16", LIBRARY) + PICKED_UP + "RESOLUTION NO. 301-16\n" + SIGNS_PAID + SECOND_MOVED)
    block, library, signs = _propose(text, CONSENT_AGENDA)
    assert _why(library) == ("unlinked", "token_after_vote", (), "item 22 by amount: 7250.40")
    assert _shape(signs) == ("link", "amount", (22,), None)
    assert _shape(block) == ("link", "consent_section", (21, 23), None)


def test_a_unit_with_a_refused_vote_is_still_a_neighbour_that_agenda_order_reads():
    # The joined unit keeps item 1 by its cited number; the budget after it stands between that item and the
    # library item, where the Capital budget alone stands.
    agenda = [{**row, "printed_number": str(n), "position": n} for n, row in enumerate(
        [RESCINDS, _budget_item(61, 2, "Capital"), AGENDA[1], _budget_item(62, 4, "Grants")], start=1)]
    text = ("REGULAR MEETING\n" + document("100-16", PLAIN) + PICKED_UP + "RESOLUTION NO. 101-16\n"
            + f"{PLAIN}, and that Resolution No. 54-09 be rescinded" + SECOND_MOVED
            + document("102-16", SAME_BUDGET) + document("103-16", LIBRARY))
    first, second, budget, library = _propose(text, agenda)
    assert (_why(first)[:2], _why(second)[:3]) == (("unlinked", "token_after_vote"), ("link", "cited_number", (44,)))
    assert _shape(library) == ("link", "text", (12,), None)
    assert _shape(budget) == ("link", "text+order", (61,), None)


def test_a_token_no_stretch_of_the_unit_holds_refuses_nothing():
    # The unit's tokens are read in its stretches joined; one that stood across two of them would be in none.
    from docket.analysis import vote_item_match
    from docket.analysis.vote_passage import read_passages

    text = _joined(SIGNS_PAID)
    passages = read_passages(text)
    assert vote_item_match._token_after(passages, text, 0, passages[0], "amount", {"7250.40"}) is True
    assert vote_item_match._token_after(passages, text, 0, passages[0], "amount", {"99.99"}) is False


def test_a_link_by_words_alone_is_not_asked_where_its_words_stand():
    # The second document's words name the paving item for both votes: the refusal is of a token's link alone.
    text = _joined(PAVING)
    first, second = _propose(text, AGENDA)
    assert (first.unit, second.unit) == (0, 0)
    assert _shape(first) == _shape(second) and first.method in (None, "text") and first.reason != "token_after_vote"


def test_the_interlocal_agreement_of_clip_1440_is_not_given_the_rezoning_picked_up_after_it(monkeypatch):
    # Indexes 16 to 19 (stored votes 3040 to 3043; vote 3040 is row 120 of the rehearsal sample, read item 43
    # by both readers). Ordinance No. 21-40, the interlocal agreement with the Jefferson County Department of
    # Health, is granted unanimous consent and adopted; then a motion `to pick up the following ordinance from
    # the table: Case No. ZAC2020-00026 ORDINANCE NO. 2046-G` is amended and adopted. The reader puts the four
    # votes in one unit, and the case number named item 1 for all four.
    text, _items = _fixture("1440")
    assert "to pick up the following ordinance from the table: Case No. ZAC2020-00026 ORDINANCE NO. 2046-G" in " ".join(text.split())
    late = "item 13519 by case_number: ZAC202000026"
    assert _took("1440", {16, 17, 18, 19}) == [
        (16, 16, "token_after_vote", None, late), (17, 16, "token_after_vote", None, late),
        (18, 16, "case_number", "1", "ZAC202000026"), (19, 16, "case_number", "1", "ZAC202000026")]
    _anchor_refusals(monkeypatch)
    assert _took("1440", {16, 17, 18, 19}) == [(index, 16, "case_number", "1", "ZAC202000026") for index in (16, 17, 18, 19)]


def test_the_announce_party_of_clip_714_is_not_given_the_resolution_printed_after_it(monkeypatch):
    # Indexes 14 and 15 (stored votes 7482 and 7483; rows 144 and 155 of the rehearsal sample, read items 52
    # and 53). Resolution No. 2342-13, the NCAA Championships Announce Party, is adopted; RESOLUTION NO. 2343-13,
    # `amending Resolution No. 718-13`, follows with no line of introduction and is adopted by the next vote.
    # Until plan `birmingham-vote-passages`, M1, the reader kept the second document in the first vote's unit
    # and the first vote was saved from item 53 by `token_after_vote` alone; the mended reader opens the
    # second document, and each vote takes its own item, with the refusals on or off.
    text, _items = _fixture("714")
    assert "RESOLUTION NO. 2343-13" in text and "RESOLUTION NO. 2342-13" in text
    assert _took("714", {14, 15}) == [(14, 14, "text", "52", "0.866 over 0.416"), (15, 15, "cited_number", "53", "718-13")]
    _anchor_refusals(monkeypatch)
    assert _took("714", {14, 15}) == [(14, 14, "text", "52", "0.866 over 0.416"), (15, 15, "cited_number", "53", "718-13")]


def test_the_license_of_clip_1440_a_hair_under_the_floor_stays_in_the_queue():
    # Index 6 (stored vote 3045; row 79 of the rehearsal sample, read item 6). Resolution No. 575-21 on the Club
    # Liquor License of Bosses Private Lounge holds 0.4987 of item 6's words by weight. No lower floor was
    # kept (the plan's Decision Log, M8): the first link known wrong a lower floor makes stands at 0.495.
    assert _took("1440", {6}) == [(6, 6, "no_candidate", None, None)]


# --- The candidates beside the decision (plan `birmingham-vote-rematch`, M1) --------------------
# `propose_links` reports on each proposal the unit's five best-scoring items by the text rule, each with its
# score and its lead over the next, and `candidates_for` gives the same for any unit. The decision is the one
# decision `0175` pinned: that plan's M1 recorded the comparison, before and after, on the tuning meetings at hand.

MORE = [
    item(14, 4, "A Resolution accepting a deed to a lot on Montclair Road from Dunn Construction. (Submitted by the "
                "Mayor)"),
    item(15, 5, "A Resolution approving the minutes of the meeting of February 16. (Submitted by the City Clerk)"),
    item(16, 6, "An Ordinance amending the zoning map for a parcel on Oporto Avenue. (Submitted by the Mayor)"),
]


def test_a_proposal_carries_the_units_five_best_scoring_items_and_candidates_for_gives_the_same():
    from docket.analysis.vote_item_match import Candidate, candidates_for
    from docket.analysis.vote_passage import read_passages

    text = "REGULAR MEETING\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED) + SAID
    passages = read_passages(text)
    first, second = _propose(text, AGENDA + MORE)
    assert _shape(first) == ("link", "text", (11,), None)
    candidates = first.candidates
    assert len(candidates) == 5 and all(isinstance(found, Candidate) for found in candidates)
    assert (candidates[0].item_id, candidates[0].printed_number) == (11, "1")
    scores = [found.score for found in candidates]
    assert scores == sorted(scores, reverse=True) and scores[0] >= 0.5
    # Each one's lead is its score less the next one's.
    assert [found.lead for found in candidates[:-1]] == pytest.approx([a - b for a, b in zip(scores, scores[1:])])
    assert first.evidence == f"{scores[0]:.3f} over {scores[1]:.3f}"
    # Every vote of the unit carries the unit's candidates, and `candidates_for` gives the same.
    assert second.candidates == candidates
    assert candidates_for(passages, text, AGENDA + MORE, 0) == candidates
    # With three items there are three candidates, and the last one's lead is its score: nothing stands under it.
    first, _second = _propose(text, AGENDA)
    assert len(first.candidates) == 3 and first.candidates[0].item_id == 11
    assert first.candidates[-1].lead == first.candidates[-1].score
    # Nothing with no item, and nothing for a unit no passage opens.
    assert candidates_for(passages, text, [], 0) == () and candidates_for(passages, text, AGENDA, 99) == ()


def test_a_procedural_vote_the_consent_agendas_vote_and_an_unscored_unit_carry_no_candidates():
    text = ("REGULAR MEETING\n" + _block("BE IT RESOLVED that a special assessment of $411.07 be fixed.")
            + document("300-16", LIBRARY)
            + motion("to go into Executive Session", "the motion to go into Executive Session adopted"))
    block, library, session = _propose(text, CONSENT_AGENDA)
    assert _shape(block) == ("link", "consent_section", (21, 22, 23), None) and block.candidates == ()
    assert _shape(session) == ("no_item", None, (), "procedural") and session.candidates == ()
    assert _shape(library) == ("link", "text", (24,), None)
    assert len(library.candidates) == 4 and library.candidates[0].item_id == 24
    # A vote of role `unknown` carries its unit's candidates when the unit was scored, and none when it was not.
    text = "REGULAR MEETING\n" + document("100-16", PAVING, moved=UC, declared=UC_DECLARED) + HEARING + SAID
    consent, hearing, adopted = _propose(text, [*AGENDA, ZONING])
    assert _shape(hearing) == ("unlinked", None, (), "role_unknown")
    assert hearing.candidates == consent.candidates == adopted.candidates and consent.candidates[0].item_id == 11
    text = ("REGULAR MEETING\n"
            "The following resolution was introduced by Councilmember Abbott:\nRESOLUTION NO. 100-16\n" + PAVING + "\n"
            + motion("to hear from the applicant", "the motion adopted"))
    (hearing,) = _propose(text, AGENDA)
    assert _shape(hearing) == ("unlinked", None, (), "role_unknown") and hearing.candidates == ()


def test_the_candidates_of_clip_944_name_the_linked_item_first():
    text, items = _fixture("944")
    proposals = _propose(text, items)
    for index in (6, 7, 8):
        proposal = proposals[index]
        assert (proposal.method, proposal.candidates[0].item_id) == ("text", proposal.item_ids[0])
        assert proposal.candidates[0].printed_number == "16" and len(proposal.candidates) == 5
        assert proposal.evidence == f"{proposal.candidates[0].score:.3f} over {proposal.candidates[1].score:.3f}"
    assert proposals[6].candidates == proposals[7].candidates == proposals[8].candidates
