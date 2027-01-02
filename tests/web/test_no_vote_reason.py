"""The item page's sentence for an item with no vote whose own documents say why (`agenda_items.no_vote_reason`;
plan `birmingham-vote-rematch`, M6).

The sentence is printed in the Vote Result block, with a link to the document that says it: the meeting's agenda
or its minutes. An item with a vote prints the vote and no sentence; where the meeting has no safe address for the
document, nothing is claimed and the older branches print; a meeting that has not happened yet says so first.
The meeting is seeded under an external id that begins `m6-no-vote-test-` and removed after.
"""

from __future__ import annotations

import re

import psycopg2.extras
import pytest

from docket.db import db, db_cursor

PREFIX = "m6-no-vote-test-"
AGENDA_URL = "https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=900102"
MINUTES_URL = "https://bhamal.granicus.com/MinutesViewer.php?view_id=2&clip_id=900102"
NO_ROLL_CALL, NO_VOTE = "No roll call is recorded on this item: ", "No vote is recorded on this item: "

# The item's key, its title, its value, and what the page says: the sentence and the document it links.
ITEMS = {
    "withdrawn": ("ITEM 1. WITHDRAWN", "withdrawn", "No vote was taken: the agenda marks this item withdrawn.", AGENDA_URL),
    "withdrawn by minutes": ("ITEM 2.", "withdrawn",
                             "No vote was taken: the minutes list this item among the matters withdrawn.", MINUTES_URL),
    "deferred": ("ITEM 3.", "deferred", NO_ROLL_CALL + "the minutes list it among the matters deferred.", MINUTES_URL),
    "referred": ("ITEM 4.", "referred", NO_ROLL_CALL + "the minutes list it among the matters referred.", MINUTES_URL),
    "held over": ("ITEM 5.", "held_over", NO_ROLL_CALL + "the minutes list it among the matters held over.", MINUTES_URL),
    "tabled": ("ITEM 6. TABLED", "tabled", NO_ROLL_CALL + "the agenda marks it tabled.", AGENDA_URL),
    "communication": ("ITEM 7.", "communication", NO_VOTE + "the agenda lists it as a communication to the council.", AGENDA_URL),
    "presentation": ("ITEM 8.", "presentation",
                     NO_VOTE + "the agenda lists it among the presentations and requests from the public.", AGENDA_URL),
    "hearing": ("(ph) ITEM 9.", "hearing", NO_VOTE + "the agenda lists it as a public hearing.", AGENDA_URL),
    "nomination": ("ITEM 10.", "nomination",
                   NO_VOTE + "the agenda lists it among the nominations to boards and agencies.", AGENDA_URL),
    "preliminary": ("ITEM 11.", "preliminary", NO_VOTE + "the agenda lists it among the meeting's opening business.", AGENDA_URL),
    "no action": ("ITEM 12. NO ACTION", "no_action", "No vote was taken: the agenda marks this item no action.", AGENDA_URL),
    "nothing said": ("ITEM 13.", None, None, None),
}


def _cleanup() -> None:
    with db_cursor() as cur:
        cur.execute("DELETE FROM meetings WHERE external_id LIKE %s", (PREFIX + "%",))


@pytest.fixture
def seeded():
    """One Birmingham meeting with an item for each value and one with none; yields the ids by key."""
    _cleanup()
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, agenda_url, minutes_url)
                   SELECT id, %s, 'M6 NO VOTE TEST', '2019-04-16', 'council', %s, %s FROM municipalities
                    WHERE slug = 'birmingham' RETURNING id""", (PREFIX + "1", AGENDA_URL, MINUTES_URL))
            ids = {"meeting": cur.fetchone()["id"]}
            for key, (title, reason, _sentence, _url) in ITEMS.items():
                cur.execute(
                    """INSERT INTO agenda_items (meeting_id, title, description, processing_status, no_vote_reason)
                       VALUES (%s, %s, 'A Resolution approving a lease', 'completed', %s) RETURNING id""",
                    (ids["meeting"], title, reason))
                ids[key] = cur.fetchone()["id"]
        conn.commit()
    yield ids
    _cleanup()


def _vote_result(client, item_id: int) -> str:
    response = client.get(f"/al/birmingham/items/{item_id}/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    start = html.index('<section class="item-vote-result">')
    return html[start: html.index("</section>", start)]


def _text(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#39;", "'").strip()


def _link_vote(ids: dict, key: str, *, active: bool) -> None:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, confidence, needs_review, vote_role)
               VALUES (%s, 'minutes_text', 'passed', 8, 0, 0, 'high', FALSE, 'adoption') RETURNING id""", (ids["meeting"],))
        cur.execute(
            """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method, match_confidence,
                                              provisional, is_manual, is_active)
               VALUES (%s, %s, 'explicit', 'passage_text', 0.98, FALSE, FALSE, %s)""",
            (cur.fetchone()["id"], ids[key], active))


@pytest.mark.parametrize("key", [key for key, (_t, reason, _s, _u) in ITEMS.items() if reason])
def test_a_marked_item_prints_its_sentence_and_links_the_document_that_says_it(client, seeded, key):
    _title, _reason, sentence, url = ITEMS[key]
    section = _vote_result(client, seeded[key])
    words = {AGENDA_URL: "View the agenda ↗", MINUTES_URL: "Read minutes ↗"}[url]
    assert _text(section) == f"{sentence} {words}"
    assert re.findall(r'<a class="link" href="([^"]*)"', section) == [url.replace("&", "&amp;")]


def test_an_item_with_no_value_prints_what_it_printed_before(client, seeded):
    section = _vote_result(client, seeded["nothing said"])
    assert "no-vote-reason" not in section
    assert _text(section).startswith("We couldn't match a specific vote to this item in the minutes.")


def test_a_linked_vote_is_printed_and_the_value_is_not(client, seeded):
    _link_vote(seeded, "referred", active=False)
    assert "the minutes list it among the matters referred." in _vote_result(client, seeded["referred"])
    _link_vote(seeded, "referred", active=True)
    section = _vote_result(client, seeded["referred"])
    assert "vote-block-result" in section and "no-vote-reason" not in section and "referred" not in _text(section)


@pytest.mark.parametrize("address", [None, "https://example.test/minutes.pdf"])
def test_without_a_safe_address_for_the_document_nothing_is_claimed(client, seeded, address):
    with db_cursor() as cur:
        cur.execute("UPDATE meetings SET minutes_url = %s WHERE id = %s", (address, seeded["meeting"]))
    section = _vote_result(client, seeded["deferred"])
    assert "no-vote-reason" not in section and "deferred" not in _text(section)
    assert "We couldn't match a specific vote" in _text(section)
    # The agenda still speaks for itself.
    assert "the agenda marks this item withdrawn." in _vote_result(client, seeded["withdrawn"])


def test_the_documents_reason_comes_after_a_meeting_to_come_and_before_the_processing_status(client, seeded):
    with db_cursor() as cur:
        cur.execute("UPDATE agenda_items SET processing_status = 'withdrawn' WHERE id = %s", (seeded["withdrawn"],))
    assert "the agenda marks this item withdrawn." in _vote_result(client, seeded["withdrawn"])
    with db_cursor() as cur:
        cur.execute("UPDATE meetings SET meeting_date = CURRENT_DATE + 30 WHERE id = %s", (seeded["meeting"],))
    section = _vote_result(client, seeded["withdrawn"])
    assert "This meeting hasn't happened yet." in _text(section) and "no-vote-reason" not in section


def test_an_administrator_reads_the_same_sentence(seeded):
    from docket.services.query import get_agenda_item, get_agenda_item_for_admin

    for read in (get_agenda_item, get_agenda_item_for_admin):
        assert read(seeded["held over"]).no_vote_reason == "held_over"
        assert read(seeded["nothing said"]).no_vote_reason is None


def test_the_line_is_a_template_global():
    from docket.models.no_vote import no_vote_line
    from docket.web import create_app

    assert create_app().jinja_env.globals["no_vote_line"] is no_vote_line
