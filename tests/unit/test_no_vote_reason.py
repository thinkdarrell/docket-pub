"""Why an agenda item has no vote, read from the city's own words: the agenda's marks and the item page's sentence
(`docket.models.no_vote`), and the rules over one meeting's agenda and minutes (`docket.analysis.no_vote_reason`).

The meeting is made up (`tests/support/no_vote_meeting.py`): an item for each rule and for each way an item has
no reason. The modules are imported inside each test, so the file collects before they exist. Plan
`birmingham-vote-rematch`, M6.
"""

from __future__ import annotations

import pytest

from docket.analysis.agenda_match import is_heading, leading_marker
from tests.support import no_vote_meeting as meeting

KEY_OF = {row["id"]: row["key"] for row in meeting.stored_rows()}


def _items() -> list[dict]:
    """The meeting's rows that are no heading, in the shape the service's `items_of` gives them."""
    items = []
    for row in meeting.stored_rows():
        if not is_heading(row):
            marker = leading_marker(row["title"])
            items.append({"item_id": row["id"], "printed_number": marker.number, "marker": marker.marker,
                          "is_consent": row["is_consent"], "title": row["title"], "description": row["description"]})
    items.sort(key=lambda item: (int(item["printed_number"]), item["item_id"]))
    return [{**item, "position": place} for place, item in enumerate(items, start=1)]


def _read(**texts) -> dict:
    """What the documents say of every item, by the item's key."""
    from docket.analysis.no_vote_reason import headings_above, read_meeting

    items = _items()
    texts = {"agenda_text": meeting.AGENDA, "minutes_text": meeting.MINUTES, **texts}
    readings = read_meeting(items, wanted={item["item_id"] for item in items},
                            above=headings_above(meeting.stored_rows()), **texts)
    return {KEY_OF[item_id]: reading for item_id, reading in readings.items()}


# --- the agenda's marks ---------------------------------------------------------------------------


@pytest.mark.parametrize(("title", "description", "value"), [
    ("ITEM 8. WITHDRAWN", "A Resolution approving a lease", "withdrawn"),
    ("WITHDRAWN CONSENT ITEM 27.", "A Resolution approving a lease", "withdrawn"),
    ("ITEM 15. withdrawn", "A Resolution electing three members", "withdrawn"),
    ("ITEM 19. WITHDRAW", "An Ordinance TO ADOPT A BUDGET", "withdrawn"),
    ("ITEM 7. REQUESTED TO BE WITHDRAWN BY THE LAW DEPARTMENT", None, "withdrawn"),
    ("ITEM 7. A Resolution approving a lease WITHDRAWN PER CITY ATTORNEY", None, "withdrawn"),
    ("ITEM 7.", "A Resolution approving a lease.** WITHDRAWN", "withdrawn"),
    ("TABLED ITEM 33.", "A Resolution accepting a bid", "tabled"),
    ("(ph) ITEM 3. TABLED", "A Resolution relative to a permit", "tabled"),
    ("(ph) ITEM 2. REQUESTED TO BE DEFERRED INDEFINITELY", "A Resolution relative to a permit", "deferred"),
    ("ITEM 4. CARRIED OVER", "A Resolution relative to a permit", "deferred"),
    ("ITEM 4. NO ACTION", "A Resolution relative to a permit", "no_action"),
    # No mark: the item's history, an item taken up again, and the same words in the item's own text.
    ("ITEM 4. (Deferred from April 3 to April 10)", "A Resolution relative to a permit", None),
    ("ITEM 4. DEFERRED FROM APRIL 3", "A Resolution relative to a permit", None),
    ("ITEM 4. TAKEN UP AFTER BEING TABLED", "A Resolution relative to a permit", None),
    ("ITEM 4. A Resolution approving a Deferred Maintenance contract", None, None),
    ("ITEM 4. An Ordinance on petitions tabled by the board", None, None),
    ("ITEM 4.", "A Resolution relative to an application since withdrawn by its maker", None),
    ("ITEM 4. A Resolution finding that no action is owed", None, None),
    (None, None, None),
])
def test_a_mark_is_the_clerks_word_on_the_item_and_not_the_items_own(title, description, value):
    from docket.models.no_vote import agenda_mark

    mark = agenda_mark(title, description)
    assert mark == (None if value is None else (value, title if title != "ITEM 7." else description))


def test_a_mark_at_the_foot_of_a_long_text_is_quoted_with_what_stands_around_it():
    from docket.models.no_vote import agenda_mark

    foot = "x" * 300 + " by the Mayor.** WITHDRAWN PER THE MAYOR " + "y" * 300
    value, words = agenda_mark("ITEM 7.", foot)
    assert value == "withdrawn" and "WITHDRAWN PER THE MAYOR" in words and len(words) == 169 and words in foot


# --- the item page's sentence -----------------------------------------------------------------------


@pytest.mark.parametrize(("reason", "title", "sentence", "source"), [
    ("withdrawn", "ITEM 8. WITHDRAWN", "No vote was taken: the agenda marks this item withdrawn.", "agenda"),
    ("withdrawn", "ITEM 9.", "No vote was taken: the minutes list this item among the matters withdrawn.", "minutes"),
    ("deferred", "ITEM 9. CARRIED OVER", "No roll call is recorded on this item: the agenda marks it deferred.", "agenda"),
    ("deferred", "ITEM 9.", "No roll call is recorded on this item: the minutes list it among the matters deferred.",
     "minutes"),
    # The agenda's mark is another one: the value is the minutes'.
    ("deferred", "ITEM 9. TABLED",
     "No roll call is recorded on this item: the minutes list it among the matters deferred.", "minutes"),
    ("referred", "ITEM 9. WITHDRAWN",
     "No roll call is recorded on this item: the minutes list it among the matters referred.", "minutes"),
    ("held_over", "ITEM 9.", "No roll call is recorded on this item: the minutes list it among the matters held over.",
     "minutes"),
    ("tabled", "ITEM 9. TABLED", "No roll call is recorded on this item: the agenda marks it tabled.", "agenda"),
    ("no_action", "ITEM 9. NO ACTION", "No vote was taken: the agenda marks this item no action.", "agenda"),
    ("communication", "ITEM 9.", "No vote is recorded on this item: the agenda lists it as a communication to the council.",
     "agenda"),
    ("presentation", "ITEM 9.",
     "No vote is recorded on this item: the agenda lists it among the presentations and requests from the public.", "agenda"),
    ("hearing", "ITEM 9.", "No vote is recorded on this item: the agenda lists it as a public hearing.", "agenda"),
    ("nomination", "ITEM 9.",
     "No vote is recorded on this item: the agenda lists it among the nominations to boards and agencies.", "agenda"),
    ("preliminary", "ITEM 9.",
     "No vote is recorded on this item: the agenda lists it among the meeting's opening business.", "agenda"),
])
def test_the_sentence_names_the_document_that_says_it(reason, title, sentence, source):
    from docket.models.no_vote import no_vote_line

    assert no_vote_line(reason, title, "A Resolution") == (sentence, source)


def test_every_value_has_a_sentence_and_no_value_has_none():
    from docket.models.no_vote import NO_VOTE_REASONS, no_vote_line

    assert len(set(NO_VOTE_REASONS)) == 11
    assert all(no_vote_line(reason, "ITEM 1.", None) for reason in NO_VOTE_REASONS)
    assert no_vote_line(None, "ITEM 8. WITHDRAWN", None) is None
    assert no_vote_line("no vote found", "ITEM 8.", None) is None


# --- the rules over a meeting ----------------------------------------------------------------------


@pytest.mark.parametrize("key", list(meeting.EXPECTED))
def test_each_item_gets_what_the_documents_say_of_it(key):
    reading = _read()[key]
    assert (reading.reason, reading.source, reading.basis, reading.withheld) == meeting.EXPECTED[key]


def test_a_value_carries_the_documents_own_words_and_no_value_carries_none():
    readings = _read()
    assert {key: reading.words for key, reading in readings.items() if reading.reason is not None} == {
        "conduct": f"under ROLL CALL: {meeting.CONDUCT}",
        "debaters": f"under PRESENTATIONS: {meeting.DEBATERS}",
        "board": f"under NOMINATIONS TO BOARDS AND AGENCIES: {meeting.BOARD}",
        "hearing": meeting.HEARING,
        "hearing deferred": f"THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | {meeting.HEARING_DEFERRED}",
        "boiler": meeting.BOILER,
        "withdrawn by agenda": "ITEM 8. WITHDRAWN PER CITY ATTORNEY",
        "withdrawn by minutes": f"NOTE: The following matters were withdrawn: | {meeting.WITHDRAWN_BY_MINUTES}.",
        "deferred": f"THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | {meeting.DEFERRED}",
        "referred": f"THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | {meeting.REFERRED}",
        "held over": f"THE FOLLOWING MATTER(S) WERE HELD OVER: | {meeting.HELD_OVER}.",
        "tabled": "ITEM 13. TABLED",
        "no action": "ITEM 18. NO ACTION",
        "carried over": "ITEM 19. CARRIED OVER",
        "telescope": f"THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | {meeting.TELESCOPE}",
        "pump": f"under COMMUNICATIONS FROM THE CITY CLERK: {meeting.PUMP}",
    }
    assert all(reading.words == "" for reading in readings.values() if reading.reason is None)


def test_without_the_minutes_only_the_agendas_mark_on_the_item_is_read():
    readings = _read(minutes_text=None)
    assert {key: reading.reason for key, reading in readings.items() if reading.reason is not None} == {
        "withdrawn by agenda": "withdrawn", "no action": "no_action", "carried over": "deferred"}
    assert {reading.basis for key, reading in readings.items() if reading.reason is None} == {"no_minutes", "no_text"}
    # TABLED waits for the minutes, which may show the item picked up again.
    assert readings["tabled"].basis == "no_minutes"


def test_the_agendas_printed_heading_outranks_the_stored_row_above_the_item():
    # The stored list puts the pump under FINAL PASSAGE; the agenda prints COMMUNICATIONS over it.
    readings = _read()
    assert (readings["pump"].reason, readings["pump"].basis) == ("communication", "agenda_section")
    # Without the agenda's text the notice is still one by its own words, and the section says nothing.
    alone = _read(agenda_text=None)["pump"]
    assert (alone.reason, alone.basis, alone.words) == ("communication", "agenda_form", meeting.PUMP)
    # And an item the stored list puts under PRESENTATIONS is not one where the agenda prints it elsewhere.
    placed = _read(agenda_text=meeting.AGENDA.replace("ITEM 4.\n", "ITEM 51.\n" + meeting.DEBATERS + "\nITEM 4.\n"))
    assert placed["debaters"].reason is None


def test_the_row_above_is_the_nearest_heading_unless_the_row_has_a_section():
    from docket.analysis.no_vote_reason import headings_above

    rows = meeting.stored_rows()
    above = headings_above(rows)
    by_key = {row["key"]: row["id"] for row in rows}
    assert by_key["presentations"] not in above
    assert (above[by_key["conduct"]], above[by_key["budget"]], above[by_key["pump"]]) == (
        "ROLL CALL", "PRESENTATIONS", "CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE")
    rows[by_key["budget"] - 1]["section"] = "SPEAKERS"
    assert headings_above(rows)[by_key["budget"]] == "SPEAKERS"
    assert headings_above(rows[1:2]) == {by_key["conduct"]: None}


@pytest.mark.parametrize(("heading", "value"), [
    ("COMMUNICATIONS FROM THE MAYOR", "communication"), ("PRESENTATIONS", "presentation"),
    ("PROCLAMATION", "presentation"), ("REQUESTS FROM THE PUBLIC", "presentation"), ("SPEAKERS", "presentation"),
    ("ANNOUNCEMENT OF BOARDS AND AGENCIES EXPIRATIONS - June 2018", "nomination"),
    ("MINUTES NOT READY: February 25", "preliminary"), ("PLEDGE OF ALLEGIANCE: Councilor Hoyt", "preliminary"),
    ("APPROVAL OF CONSENT AGENDA", None), ("OLD AND NEW BUSINESS", None), ("EXECUTIVE SESSION", None), ("ADDENDUM", None),
])
def test_an_item_that_is_no_matter_to_adopt_takes_the_value_of_its_heading(heading, value):
    from docket.analysis.no_vote_reason import headings_above, read_meeting

    rows = meeting.stored_rows()
    for row in rows:
        if row["key"] == "presentations":
            row["title"] = heading
    items = _items()
    readings = {KEY_OF[item_id]: reading for item_id, reading in read_meeting(
        items, wanted={item["item_id"] for item in items}, above=headings_above(rows),
        agenda_text=meeting.AGENDA, minutes_text=meeting.MINUTES).items()}
    assert readings["debaters"].reason == value
    # The ordinance that adopts a budget stands under the same row and is a matter to adopt whatever the row says.
    assert (readings["budget"].reason, readings["budget"].withheld) == (None, None)


def _with(key: str, **values) -> list[dict]:
    """The items with one of them changed."""
    return [{**item, **values} if KEY_OF[item["item_id"]] == key else item for item in _items()]


def _one(key: str, items: list[dict], minutes: str = meeting.MINUTES):
    from docket.analysis.no_vote_reason import read_meeting

    item_id = next(item["item_id"] for item in items if KEY_OF[item["item_id"]] == key)
    return read_meeting(items, wanted={item_id}, above={}, agenda_text=None, minutes_text=minutes)[item_id]


@pytest.mark.parametrize(("text", "value"), [
    ("Emergency repair NOTICE of the Purchasing Agent for the boiler at Gaslight Auditorium", "communication"),
    ("Repairs of the boiler at Gaslight Auditorium, without notice, by the Purchasing Agent", None),
    ("Ratification of the boiler at Gaslight Auditorium " + "x" * 120 + " NOTICE", None),
    ("A Resolution ratifying the emergency NOTICE of the boiler at Gaslight Auditorium", None),
    ("An Ordinance receiving the boiler at Gaslight Auditorium", None),
])
def test_a_notice_is_one_by_its_first_words_and_never_a_resolution_on_one(text, value):
    assert _one("boiler", _with("boiler", description=text)).reason == value


def _before_the_referrals(stretch: str) -> str:
    heading = "THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:\n"
    assert meeting.MINUTES.count(heading) == 1
    return meeting.MINUTES.replace(heading, stretch + heading)


def test_a_procedural_vote_is_no_vote_on_the_items_it_names():
    minutes = _before_the_referrals(
        "Councilmember Hoyt made a motion to go into executive session to hear a report on the following:\n"
        + meeting.REFERRED + "\nwhich motion was seconded by Councilmember Abbott, " + meeting.AYES
        + "the motion to go into executive session adopted.\n")
    assert _one("referred", _items(), minutes).reason == "referred"


def test_a_heading_of_disposition_ends_at_the_next_heading():
    """What stands after ALL OTHER MATTERS WENT OVER is not among the matters held over before it."""
    line = "ALL OTHER MATTERS WENT OVER\n"
    assert meeting.MINUTES.count(line) == 1
    reading = _one("budget", _items(), meeting.MINUTES.replace(line, line + "The Clerk noted " + meeting.BUDGET + ".\n"))
    assert (reading.reason, reading.basis) == (None, "elsewhere")


def test_the_votes_of_one_document_are_read_together():
    """An item whose words the minutes split between the motion for unanimous consent and the adoption after it stands
    in that document's roll calls, though neither alone holds half of them."""
    ferry = ("An Ordinance chartering the Snapdragon Ferry between Nightingale Wharf and Porcupine Bluff subject to tide tables")
    minutes = _before_the_referrals(
        "The following ordinance was introduced by Councilmember Hoyt:\nORDINANCE NO. 19-44\n"
        "An Ordinance chartering the Snapdragon Ferry between points.\n"
        "The ordinance was read by the City Clerk, whereupon Councilmember Hoyt made a motion that unanimous consent\n"
        "be granted, which motion was seconded by Councilmember Abbott, " + meeting.AYES
        + "the motion to give unanimous consent for adoption of said ordinance adopted.\n"
        "Whereupon Councilmember Hoyt made a motion that said ordinance, Nightingale Wharf and Porcupine Bluff, be\n"
        "adopted, which motion was seconded by Councilmember Abbott, " + meeting.AYES + "said ordinance adopted.\n")
    assert _one("carnival", _with("carnival", description=ferry), minutes).basis == "roll_call"


def test_only_the_items_asked_about_are_read_and_all_are_weighed():
    from docket.analysis.no_vote_reason import read_meeting

    items = _items()
    asked = next(item["item_id"] for item in items if KEY_OF[item["item_id"]] == "deferred")
    readings = read_meeting(items, wanted={asked}, above={}, agenda_text=None, minutes_text=meeting.MINUTES)
    assert set(readings) == {asked} and readings[asked].reason == "deferred"
    assert read_meeting(items, wanted=set(), above={}, agenda_text=None, minutes_text=meeting.MINUTES) == {}
