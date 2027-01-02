"""Tests for docket.services.heading_links and scripts/hide_heading_links.py: the read-only
listing of every active link from a vote to an agenda heading.

A heading is a stored row with no leading marker and no description (`is_heading` in
docket.analysis.agenda_match). The rows are seeded under a city of the test's own, which has
no council member, so the matcher's structured-fact tier is given no surname. Plan
`birmingham-vote-links-stop-the-damage`, M5.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import psycopg2.errors
import psycopg2.extras
import pytest

from docket.db import db, db_cursor

SLUG = "test_heading_links"
OTHER_SLUG = "test_heading_links_other"

LINK_KEYS = {
    "link_id", "vote_id", "item_id", "meeting_id", "clip", "meeting_date", "kind", "association_type",
    "match_method", "match_confidence", "item_title", "heading", "other_active_links", "heading_sign",
    "text_sign", "proposed", "tail", "next_match",
}
GROUP_KEYS = {"heading", "links", "by_kind", "by_method", "votes", "meetings", "first", "last", "heading_sign"}

TALLY = " Ayes: smith, jones Nays: None"
ONLY_THE_HEADING = (
    "the roll call showed nine members present. the following resolution was introduced by "
    "councilmember smith, who moved its adoption, which motion was seconded by councilmember jones." + TALLY
)
THE_LIEN = (
    "the roll call showed nine members present. the following resolution fixing a lien for weed "
    "abatement costs was introduced by councilmember smith, who moved its adoption." + TALLY
)
ITEM_SEVEN = "Item 7 was called. councilmember smith moved that the matter be approved. Ayes: smith Nays: None"
CONSENT_VOTE = (
    "the resolutions and ordinances introduced as consent agenda matters were read by the City Clerk, "
    "all public hearings having been announced, and unanimous consent having been previously granted." + TALLY
)


# --- rows ---------------------------------------------------------------------


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE)
           ON CONFLICT (slug) DO UPDATE SET active = FALSE RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, clip: str | None, on: date) -> int:
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
        (city_id, clip, on),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id: int, title: str | None, *, description=None, number=None, consent=False,
          cue=None) -> int:
    cur.execute(
        """INSERT INTO agenda_items (meeting_id, title, description, item_number, is_consent,
                                     video_timestamp_seconds)
           VALUES (%s, %s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, title, description, number, consent, cue),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id: int, raw_text: str | None = "a motion." + TALLY, *, source="minutes_text",
          number=None, reader=None, context=None, at=None) -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, confidence, needs_review,
                              resolution_number, raw_text, minutes_reader, video_timestamp, match_context)
           VALUES (%s, %s, 'passed', 2, 0, 0, 'high', FALSE, %s, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, source, number, raw_text, reader, at, context),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int, *, kind="explicit", method="text_similarity", confidence=0.75,
          manual=False, active=True) -> int:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_manual, is_active)
           VALUES (%s, %s, %s, %s, %s, FALSE, %s, %s) RETURNING id""",
        (vote_id, item_id, kind, method, confidence, manual, active),
    )
    return cur.fetchone()["id"]


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug IN (%s, %s))",
            (SLUG, OTHER_SLUG),
        )
        cur.execute("DELETE FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))


def _checksums() -> tuple:
    """The row count, the latest `updated_at` (the link table alone has the column) and a hash
    of every row, whole, for the three tables the listing reads."""
    sums = []
    with db_cursor() as cur:
        for table, stamp in (("votes", "NULL"), ("vote_agenda_items", "max(t.updated_at)"),
                             ("agenda_items", "NULL")):
            cur.execute(
                f"SELECT count(*) AS n, {stamp} AS stamp, "
                f"md5(COALESCE(string_agg(t::text, '|' ORDER BY t.id), '')) AS h FROM {table} t"
            )
            sums.append(tuple(cur.fetchone().values()))
    return tuple(sums)


@pytest.fixture
def city():
    """An empty city of the test's own and a second one; both deleted afterwards."""
    _delete_cities()
    with db_cursor() as cur:
        ids = {"city_id": _city(cur, SLUG), "other_city_id": _city(cur, OTHER_SLUG)}
    yield ids
    _delete_cities()


def _listing(**kwargs) -> dict:
    from docket.services.heading_links import list_heading_links

    return list_heading_links(SLUG, **kwargs)


def _script_main():
    from scripts.hide_heading_links import main

    return main


def _by_vote(listing: dict) -> dict:
    by_vote: dict = {}
    for link in listing["links"]:
        assert link["vote_id"] not in by_vote
        by_vote[link["vote_id"]] = link
    return by_vote


# --- which links are listed -----------------------------------------------------


@pytest.fixture
def kinds(city):
    """One meeting with a link of each kind to a heading, and each link that is not listed."""
    s = dict(city)
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9101", date(2012, 3, 6))
        s["roll"] = _item(cur, m, "ROLL CALL")
        s["old"] = _item(cur, m, "OLD AND NEW BUSINESS", description="", cue=200.0)
        s["clerk"] = _item(cur, m, "COMMUNICATIONS FROM THE CITY CLERK", description="  \n", consent=True)
        s["nominations"] = _item(cur, m, "NOMINATIONS TO BOARDS AND AGENCIES")
        s["pledge"] = _item(cur, m, "PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT")
        s["invocation"] = _item(cur, m, "INVOCATION")
        s["consent_item"] = _item(cur, m, "CONSENT ITEM 2.\nA Resolution accepting a bid", number="2",
                                  consent=True)
        s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["pdf"] = _item(cur, m, "A Resolution authorizing the Mayor to execute", number="12",
                         description="A Resolution authorizing the Mayor to execute an agreement.")
        # Listed, one of each kind.
        s["one"] = _vote(cur, m, ONLY_THE_HEADING)
        s["one_link"] = _link(cur, s["one"], s["roll"])
        s["consent"] = _vote(cur, m, CONSENT_VOTE)
        s["consent_link"] = _link(cur, s["consent"], s["clerk"], kind="consent_named",
                                  method="consent_block_named", confidence=1.0)
        _link(cur, s["consent"], s["consent_item"], kind="consent_implicit", method="consent_block_default",
              confidence=0.8)
        s["video"] = _vote(cur, m, None, source="video_ocr", at=250.0)
        s["video_link"] = _link(cur, s["video"], s["old"], method="timestamp", confidence=1.0)
        s["positional"] = _vote(cur, m)
        s["positional_link"] = _link(cur, s["positional"], s["nominations"], kind="positional", method=None,
                                     confidence=0.5)
        s["api"] = _vote(cur, m, source="api")
        s["api_link"] = _link(cur, s["api"], s["nominations"], method=None)
        # Not listed: a row with a marker, a row with a description, a manual link, a hidden link.
        s["to_marker"] = _vote(cur, m)
        _link(cur, s["to_marker"], s["lien"])
        s["to_pdf"] = _vote(cur, m)
        _link(cur, s["to_pdf"], s["pdf"])
        s["manual"] = _vote(cur, m)
        _link(cur, s["manual"], s["pledge"], manual=True)
        s["hidden"] = _vote(cur, m)
        _link(cur, s["hidden"], s["invocation"], active=False)
        # Another city's link to a heading.
        other = _meeting(cur, s["other_city_id"], "9102", date(2012, 3, 6))
        _link(cur, _vote(cur, other), _item(cur, other, "ROLL CALL"))
    return s


def test_lists_each_kind_of_link_to_a_heading(kinds):
    s = kinds
    listing = _listing()

    assert set(listing) == {"slug", "links", "groups"} and listing["slug"] == SLUG
    assert {(x["link_id"], x["vote_id"], x["item_id"], x["kind"]) for x in listing["links"]} == {
        (s["one_link"], s["one"], s["roll"], "one-to-one"),
        (s["consent_link"], s["consent"], s["clerk"], "consent"),
        (s["video_link"], s["video"], s["old"], "video"),
        (s["positional_link"], s["positional"], s["nominations"], "other"),
        (s["api_link"], s["api"], s["nominations"], "other"),
    }
    assert len(listing["links"]) == 5
    assert all(set(x) == LINK_KEYS for x in listing["links"])
    by_vote = _by_vote(listing)
    one = by_vote[s["one"]]
    assert {key: one[key] for key in ("meeting_id", "clip", "meeting_date", "association_type", "match_method",
                                      "item_title", "heading", "other_active_links")} == {
        "meeting_id": s["meeting_id"], "clip": "9101", "meeting_date": date(2012, 3, 6),
        "association_type": "explicit", "match_method": "text_similarity", "item_title": "ROLL CALL",
        "heading": "ROLL CALL", "other_active_links": 0,
    }
    assert one["match_confidence"] == pytest.approx(0.75)
    # The consent vote's link to a real consent item is not listed and outlives the hide.
    assert by_vote[s["consent"]]["other_active_links"] == 1
    assert by_vote[s["consent"]]["association_type"] == "consent_named"


def test_no_description_is_what_is_heading_calls_none(city):
    """A description of characters that `str.strip` takes off and PostgreSQL's `\\S` does not
    call white space (a no-break space, a file separator, a next-line) is no description to
    `is_heading`, and the listing's SQL reads it the same way; a description of one letter
    among them is a description."""
    from docket.analysis.agenda_match import is_heading
    from docket.services.heading_links import WHITE_SPACE

    odd = "\xa0\x1c\x85 \u2003\n"
    assert all(ch in WHITE_SPACE for ch in odd) and WHITE_SPACE.strip() == "" and len(WHITE_SPACE) > 20
    assert is_heading({"title": "ROLL CALL", "description": odd})
    assert not is_heading({"title": "ROLL CALL", "description": odd + "x" + odd})
    with db_cursor() as cur:
        cur.execute("SELECT %s !~ '\\S' AS sql_calls_it_blank", (odd,))
        assert cur.fetchone()["sql_calls_it_blank"] is False
        m = _meeting(cur, city["city_id"], "9104", date(2012, 3, 20))
        blank = _item(cur, m, "ROLL CALL", description=odd)
        described = _item(cur, m, "ROLL CALL", description=odd + "x" + odd)
        _link(cur, _vote(cur, m), blank)
        _link(cur, _vote(cur, m), described)

    assert [x["item_id"] for x in _listing()["links"]] == [blank]


def test_the_kind_of_a_link():
    from docket.services.heading_links import KINDS, kind_of

    assert KINDS == ("one-to-one", "consent", "video", "other")
    assert kind_of("explicit", "minutes_text") == "one-to-one"
    assert kind_of("explicit", "video_ocr") == "video"
    assert kind_of("consent_named", "minutes_text") == "consent"
    assert kind_of("consent_implicit", "minutes_text") == "consent"
    assert kind_of("consent_implicit", "video_ocr") == "consent"
    assert kind_of("explicit", "api") == "other"
    assert kind_of("positional", "minutes_text") == "other"
    assert kind_of("positional", "video_ocr") == "other"


def test_a_vote_with_two_listed_links_has_no_other_active_link(city):
    """`other_active_links` counts the links the hide leaves: a second link that is itself listed
    is not one, a manual link to a heading is."""
    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9103", date(2012, 3, 13))
        roll, old, pledge = (_item(cur, m, title) for title in ("ROLL CALL", "OLD AND NEW BUSINESS",
                                                                "PLEDGE OF ALLEGIANCE"))
        two = _vote(cur, m, ONLY_THE_HEADING)
        _link(cur, two, roll)
        _link(cur, two, old, kind="consent_implicit", method="consent_block_default")
        kept = _vote(cur, m, ONLY_THE_HEADING)
        _link(cur, kept, roll)
        _link(cur, kept, pledge, manual=True)
        _link(cur, kept, old, active=False)
        # A hidden link to a row that is an item is not an active link either.
        _link(cur, two, _item(cur, m, "ITEM 5.\nA Resolution fixing a lien"), active=False)

    links = _listing()["links"]

    assert sorted((x["vote_id"], x["item_id"], x["other_active_links"]) for x in links) == sorted([
        (two, roll, 0), (two, old, 0), (kept, roll, 1),
    ])


# --- the groups -----------------------------------------------------------------


@pytest.mark.parametrize("title, key", [
    ("ROLL CALL", "ROLL CALL"),
    ("PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT", "PLEDGE OF ALLEGIANCE"),
    ("PLEDGE OF ALLEGIANCE: COUNCILOR JA", "PLEDGE OF ALLEGIANCE"),
    ("ADDENDUM 54.\nA Resolution: fixing 12 liens", "ADDENDUM #."),
    ("ADDENDUM 61.", "ADDENDUM #."),
    ("Approval of   Minutes from\tNovember 4, 2025", "APPROVAL OF MINUTES FROM NOVEMBER #, #"),
    ("  request from the public ", "REQUEST FROM THE PUBLIC"),
    ("A" * 30 + " " + "B" * 40, "A" * 30 + " " + "B" * 29),
    ("x" * 59 + " tail", "X" * 59),
    ("", ""),
    (None, ""),
])
def test_the_heading_key(title, key):
    from docket.services.heading_links import heading_key

    assert heading_key(title) == key


def test_groups_by_the_heading_key(city):
    with db_cursor() as cur:
        first = _meeting(cur, city["city_id"], "9111", date(2011, 5, 3))
        second = _meeting(cur, city["city_id"], "9112", date(2012, 6, 5))
        third = _meeting(cur, city["city_id"], "9113", date(2013, 7, 2))
        pledges = [_item(cur, first, "PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT", cue=10.0),
                   _item(cur, second, "PLEDGE OF ALLEGIANCE: COUNCILOR JA", consent=True),
                   _item(cur, third, "PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT")]
        addenda = [_item(cur, second, "ADDENDUM 54.\nA Resolution"), _item(cur, second, "ADDENDUM 61.\nAn Ordinance")]
        roll = _item(cur, third, "ROLL CALL")
        welcome = _item(cur, first, "WELCOME")
        # Welcome: two links, in the earliest meeting, so first in the listing's order.
        _link(cur, _vote(cur, first), welcome)
        _link(cur, _vote(cur, first), welcome)
        # Pledge: two text links and a number link of three votes, a consent link of a vote
        # that also holds one of them, and a video link; three meetings.
        a = _vote(cur, first)
        _link(cur, a, pledges[0])
        b = _vote(cur, second)
        _link(cur, b, pledges[1], method="structured_fact")
        c = _vote(cur, third)
        _link(cur, c, pledges[2])
        _link(cur, _vote(cur, first, None, source="video_ocr", at=20.0), pledges[0], method="timestamp")
        d = _vote(cur, second, CONSENT_VOTE)
        _link(cur, d, pledges[1], kind="consent_named", method="consent_block_named")
        # Addenda: one vote linked to both rows.
        e = _vote(cur, second)
        _link(cur, e, addenda[0])
        _link(cur, e, addenda[1], kind="positional", method=None)
        # Roll call: two links.
        _link(cur, _vote(cur, third), roll)
        _link(cur, _vote(cur, third), roll)

    groups = _listing()["groups"]

    assert all(set(group) == GROUP_KEYS for group in groups)
    assert groups == [
        {"heading": "PLEDGE OF ALLEGIANCE", "links": 5,
         "by_kind": {"one-to-one": 3, "consent": 1, "video": 1, "other": 0},
         "by_method": {"text_similarity": 2, "structured_fact": 1},
         "votes": 5, "meetings": 3, "first": date(2011, 5, 3), "last": date(2013, 7, 2), "heading_sign": False},
        # Two links each: the tie is broken by the heading.
        {"heading": "ADDENDUM #.", "links": 2,
         "by_kind": {"one-to-one": 1, "consent": 0, "video": 0, "other": 1},
         "by_method": {"text_similarity": 1},
         "votes": 1, "meetings": 1, "first": date(2012, 6, 5), "last": date(2012, 6, 5), "heading_sign": False},
        {"heading": "ROLL CALL", "links": 2,
         "by_kind": {"one-to-one": 2, "consent": 0, "video": 0, "other": 0},
         "by_method": {"text_similarity": 2},
         "votes": 2, "meetings": 1, "first": date(2013, 7, 2), "last": date(2013, 7, 2), "heading_sign": True},
        {"heading": "WELCOME", "links": 2,
         "by_kind": {"one-to-one": 2, "consent": 0, "video": 0, "other": 0},
         "by_method": {"text_similarity": 2},
         "votes": 2, "meetings": 1, "first": date(2011, 5, 3), "last": date(2011, 5, 3), "heading_sign": False},
    ]
    # by_method is in the order the script prints: most links first, then by name.
    assert list(groups[0]["by_method"]) == ["text_similarity", "structured_fact"]


# --- the two signs --------------------------------------------------------------


@pytest.mark.parametrize("key, sign", [
    ("ROLL CALL", True),
    ("ROLL CALL OF THE COUNCIL", True),
    ("ADJOURNMENT", True),
    ("ADJOURN", True),
    ("MINUTES", True),
    ("MINUTES NOT READY", True),
    ("APPROVAL OF MINUTES FROM PREVIOUS MEETINGS", True),
    ("APPROVAL OF THE MINUTES", True),
    ("APPROVAL OF PREVIOUS MINUTES", True),
    ("APPROVAL OF THE PREVIOUS MINUTES", True),
    ("ADOPTION OF MINUTES", True),
    ("ADOPTION OF THE PREVIOUS MINUTES", True),
    ("OLD AND NEW BUSINESS", False),
    ("THE ROLL CALL", False),
    ("READING OF THE MINUTES", False),
    ("APPROVAL OF CONSENT AGENDA", False),
    ("APPROVAL OF THE BILLS AND MINUTES", False),
    ("", False),
])
def test_the_heading_sign(key, sign):
    from docket.services.heading_links import has_heading_sign

    assert has_heading_sign(key) is sign


@pytest.mark.parametrize("word", ["minutes", "adjourn", "recess", "suspend", "executive session", "agenda be"])
def test_the_text_sign_is_one_of_six_words_in_the_tail(word):
    from docket.services.heading_links import vote_tail, has_text_sign

    tail = vote_tail(f"Councilmember Smith moved that the {word.upper()} matter\n\n  carry." + TALLY, None)
    assert tail == f"councilmember smith moved that the {word} matter carry."
    assert has_text_sign(tail) is True
    assert has_text_sign("councilmember smith moved that said resolution be adopted.") is False
    assert has_text_sign("the agenda was read.") is False
    assert has_text_sign("") is False


def test_the_tail_is_the_600_characters_before_the_votes_own_tally():
    from docket.services.heading_links import TAIL_LENGTH, vote_tail

    assert TAIL_LENGTH == 600
    # Cut at 600 characters of the stored text, then lower-cased and collapsed.
    long = "The MINUTES were read. " + "x" * 600 + TALLY
    assert vote_tail(long, None) == "x" * 599
    # The own tally is the last `Ayes:` of the vote's own text, whatever its case.
    two = "a first motion. AYES: a Nays: None the motion to adjourn. ayes: b Nays: None"
    assert vote_tail(two, None) == "a first motion. ayes: a nays: none the motion to adjourn."
    # The text that follows the own tally belongs to the next vote: by the context stored
    # with the vote, its own text ends where the next tally starts.
    context = "the context stored with the vote. "
    stored = context + "moved that said resolution be adopted. Ayes: a Nays: None then a motion to adjourn. Ayes: b"
    assert vote_tail(stored, context) == "the context stored with the vote. moved that said resolution be adopted."
    assert vote_tail(stored, None) == (
        "the context stored with the vote. moved that said resolution be adopted. "
        "ayes: a nays: none then a motion to adjourn.")
    # No tally label: the last 600 characters of the text.
    assert vote_tail("A motion to recess, with no tally stored. " + "y" * 600, None) == "y" * 600
    assert vote_tail("A motion to recess", None) == "a motion to recess"
    assert vote_tail(None, None) == ""


def test_a_vote_is_proposed_only_on_both_signs(city):
    minutes_text = "Councilmember Smith moved that the minutes of the previous meeting be approved." + TALLY
    adopted = "Councilmember Smith moved that said resolution be adopted." + TALLY
    adjourned = "Councilmember Smith moved that the Council adjourn." + TALLY
    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9121", date(2012, 4, 3))
        roll = _item(cur, m, "ROLL CALL")
        old = _item(cur, m, "OLD AND NEW BUSINESS")
        both = _vote(cur, m, minutes_text)
        _link(cur, both, roll)
        heading_only = _vote(cur, m, adopted)
        _link(cur, heading_only, roll)
        text_only = _vote(cur, m, adjourned)
        _link(cur, text_only, old)
        # The signs are a one-to-one link's: a consent link and a video link carry neither.
        consent = _vote(cur, m, minutes_text)
        _link(cur, consent, roll, kind="consent_implicit", method="consent_block_default")
        video = _vote(cur, m, minutes_text, source="video_ocr", at=5.0)
        _link(cur, video, roll, method="timestamp")
        # A vote with a link of each kind: its consent link carries neither, its one-to-one both.
        mixed = _vote(cur, m, minutes_text)
        mixed_consent = _link(cur, mixed, roll, kind="consent_named", method="consent_block_named")
        mixed_one = _link(cur, mixed, old)

    listing = _listing()
    by_link = {x["link_id"]: x for x in listing["links"]}
    assert [by_link[mixed_consent][key] for key in ("heading_sign", "text_sign", "proposed", "tail")] == [
        False, False, False, None]
    assert [by_link[mixed_one][key] for key in ("heading_sign", "text_sign", "proposed")] == [False, True, False]
    listing["links"] = [x for x in listing["links"] if x["vote_id"] != mixed]
    by_vote = _by_vote(listing)

    def signs(vote_id):
        return tuple(by_vote[vote_id][key] for key in ("heading_sign", "text_sign", "proposed"))

    assert signs(both) == (True, True, True)
    assert by_vote[both]["tail"] == "councilmember smith moved that the minutes of the previous meeting be approved."
    assert signs(heading_only) == (True, False, False)
    assert by_vote[heading_only]["tail"] == "councilmember smith moved that said resolution be adopted."
    assert signs(text_only) == (False, True, False)
    assert signs(consent) == (False, False, False) and by_vote[consent]["tail"] is None
    assert signs(video) == (False, False, False) and by_vote[video]["tail"] is None


# --- what the daily matching would do next ----------------------------------------


@pytest.fixture
def next_matches(city):
    """A clip whose votes are each linked one-to-one to the `ROLL CALL` row, and what the
    matcher's tiers give each once that link is hidden. The clip is of 2024, where every
    tier is asked: the shared-facts and title's-words tiers are off for a meeting held
    before 2024-01-01 (M9, at the end of this file)."""
    s = dict(city)
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9131", date(2024, 5, 7))
        s["roll"] = _item(cur, m, "ROLL CALL", number="1")
        # A heading whose title holds a resolution number: the number tier, asked over every
        # row, would name it; the matcher links nothing to it.
        s["numbered_heading"] = _item(cur, m, "RESOLUTION NO. 1854-12 AS AMENDED")
        s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["pharmacy"] = _item(cur, m, "ITEM 6.\nAn Ordinance rezoning certain property for a pharmacy",
                              number="8")
        s["amended"] = _item(cur, m, "ITEM 9.\nA Resolution amending Resolution No. 1777-12", number="9")
        s["consent_item"] = _item(cur, m, "CONSENT ITEM 2.\nA Resolution accepting a bid", number="2",
                                  consent=True)
        s["none"] = _vote(cur, m, ONLY_THE_HEADING)
        s["text"] = _vote(cur, m, THE_LIEN)
        s["number"] = _vote(cur, m, ONLY_THE_HEADING, number="1777-12")
        s["heading_number"] = _vote(cur, m, ONLY_THE_HEADING, number="1854-12")
        s["item_number"] = _vote(cur, m, ITEM_SEVEN)
        s["consent"] = _vote(cur, m, CONSENT_VOTE)
        s["other_link"] = _vote(cur, m, THE_LIEN)
        s["reader"] = _vote(cur, m, THE_LIEN, reader="some_reader")
        for key in ("none", "text", "number", "heading_number", "item_number", "consent", "other_link",
                    "reader"):
            s[f"{key}_link"] = _link(cur, s[key], s["roll"])
        _link(cur, s["other_link"], s["pharmacy"], method="structured_fact")
        # The same vote texts in a meeting that is not a clip: the item-number tier answers.
        e = s["event_meeting_id"] = _meeting(cur, s["city_id"], "event-77", date(2025, 5, 6))
        s["event_roll"] = _item(cur, e, "ROLL CALL", number="1")
        s["event_lien"] = _item(cur, e, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["event_item_number"] = _vote(cur, e, ITEM_SEVEN)
        s["event_item_number_link"] = _link(cur, s["event_item_number"], s["event_roll"])
    return s


def _expected_next(s: dict) -> dict:
    lien = "ITEM 5.\nA Resolution fixing a lien for weed abatement costs"
    return {
        s["none"]: None,
        s["text"]: {"item_id": s["lien"], "item_number": "7", "title": lien, "method": "text_similarity"},
        s["number"]: {"item_id": s["amended"], "item_number": "9",
                      "title": "ITEM 9.\nA Resolution amending Resolution No. 1777-12", "method": "resolution_number"},
        s["heading_number"]: None,
        s["item_number"]: None,
        s["consent"]: "consent block",
        s["other_link"]: None,
        s["reader"]: None,
        s["event_item_number"]: {"item_id": s["event_lien"], "item_number": "7", "title": lien,
                                 "method": "item_number"},
    }


def test_next_match_says_what_the_tiers_give_once_the_link_is_hidden(next_matches):
    s = next_matches
    by_vote = _by_vote(_listing())

    assert {vote_id: link["next_match"] for vote_id, link in by_vote.items()} == _expected_next(s)
    assert by_vote[s["other_link"]]["other_active_links"] == 1
    assert by_vote[s["reader"]]["other_active_links"] == 0


def _member(cur, city_id: int, name: str, *, active=True, start=None, end=None) -> None:
    cur.execute(
        "INSERT INTO council_members (municipality_id, name, active, term_start, term_end) "
        "VALUES (%s, %s, %s, %s, %s)",
        (city_id, name, active, start, end),
    )


def test_next_match_is_asked_with_the_council_seated_on_the_meetings_day(city):
    """The structured-fact tier leaves out a phrase that holds a council member's surname, and
    the council is the city's active members whose term holds the meeting's date, as the
    matcher reads it. Six votes each name one person, and one item names each: for the two
    whose surname is a seated member's that tier does not answer and the title's words do,
    and for the four others it answers."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    people = ["Marlon Abbott", "Nadia Brock", "Oscar Crane", "Petra Drake", "Quinn Ellis", "Rosa Foster"]
    votes, items = {}, {}
    try:
        with db_cursor() as cur:
            _member(cur, city["city_id"], "Ann Abbott")
            _member(cur, city["city_id"], "Ben Brock", active=False)
            _member(cur, city["city_id"], "Cal Crane", start=date(2024, 6, 1))
            _member(cur, city["city_id"], "Dee Drake", end=date(2024, 4, 30))
            _member(cur, city["city_id"], "Eve Ellis", start=date(2024, 5, 15), end=date(2024, 5, 15))
            _member(cur, city["other_city_id"], "Finn Foster")
            m = _meeting(cur, city["city_id"], "9133", date(2024, 5, 15))
            roll = _item(cur, m, "ROLL CALL")
            for n, person in enumerate(people, 3):
                items[person] = _item(cur, m, f"ITEM {n}.\nA Resolution commending {person} upon retirement",
                                      number=str(n))
                votes[person] = _vote(cur, m, f"the chair recognized {person} and the matter carried." + TALLY)
                _link(cur, votes[person], roll)

        by_vote = _by_vote(_listing())

        seated = ("Marlon Abbott", "Quinn Ellis")
        assert {person: by_vote[votes[person]]["next_match"] for person in people} == {
            person: {
                "item_id": items[person], "item_number": str(n),
                "title": f"ITEM {n}.\nA Resolution commending {person} upon retirement",
                "method": "text_similarity" if person in seated else "structured_fact"}
            for n, person in enumerate(people, 3)
        }
        # And the matcher, the links hidden, does the same.
        with db_cursor() as cur:
            cur.execute("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id = ANY(%s)", (list(votes.values()),))
        match_votes_for_meeting(m)
        with db_cursor() as cur:
            cur.execute("SELECT vote_id, agenda_item_id, match_method FROM vote_agenda_items "
                        "WHERE vote_id = ANY(%s) AND is_active", (list(votes.values()),))
            assert {row["vote_id"]: (row["agenda_item_id"], row["match_method"]) for row in cur.fetchall()} == {
                votes[person]: (items[person], "text_similarity" if person in seated else "structured_fact")
                for person in people}
    finally:
        with db_cursor() as cur:
            cur.execute("DELETE FROM council_members WHERE municipality_id = ANY(%s)",
                        ([city["city_id"], city["other_city_id"]],))


def test_next_match_is_asked_of_one_to_one_links_only(city):
    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9132", date(2012, 5, 8))
        roll = _item(cur, m, "ROLL CALL", cue=100.0)
        _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7", cue=10.0)
        consent = _vote(cur, m, THE_LIEN)
        _link(cur, consent, roll, kind="consent_named", method="consent_block_named")
        video = _vote(cur, m, THE_LIEN, source="video_ocr", at=150.0)
        _link(cur, video, roll, method="timestamp")
        other = _vote(cur, m, THE_LIEN, source="api")
        _link(cur, other, roll)

    assert {x["kind"]: x["next_match"] for x in _listing()["links"]} == {
        "consent": None, "video": None, "other": None}


def test_next_match_is_what_the_matcher_then_does(next_matches):
    """Each listed one-to-one link is hidden by hand and the matcher run: the vote's active
    link, or its absence, is what `next_match` said."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = next_matches
    by_vote = _by_vote(_listing())
    assert set(by_vote) == set(_expected_next(s))
    with db_cursor() as cur:
        cur.execute(
            "UPDATE vote_agenda_items SET is_active = FALSE, deactivated_reason = 'heading' WHERE id = ANY(%s)",
            ([link["link_id"] for link in by_vote.values()],),
        )

    match_votes_for_meeting(s["meeting_id"])
    match_votes_for_meeting(s["event_meeting_id"])

    with db_cursor() as cur:
        cur.execute(
            """SELECT vai.vote_id, vai.agenda_item_id, vai.association_type, vai.match_method
                 FROM vote_agenda_items vai WHERE vai.vote_id = ANY(%s) AND vai.is_active
                ORDER BY vai.agenda_item_id""",
            (list(by_vote),),
        )
        active: dict = {}
        for row in cur.fetchall():
            active.setdefault(row["vote_id"], []).append(
                (row["agenda_item_id"], row["association_type"], row["match_method"]))
    for vote_id, link in by_vote.items():
        said = link["next_match"]
        if vote_id == s["other_link"]:
            assert said is None and active[vote_id] == [(s["pharmacy"], "explicit", "structured_fact")]
        elif said is None:
            assert vote_id not in active, vote_id
        elif said == "consent block":
            # Not predicted further: the consent matcher took it up, and filed it under the
            # consent item and no heading.
            assert active[vote_id] == [(s["consent_item"], "consent_implicit", "consent_block_default")]
        else:
            assert active[vote_id] == [(said["item_id"], "explicit", said["method"])]
    # And no vote was filed under a heading again.
    assert _listing()["links"] == []


# --- nothing is written ---------------------------------------------------------


def _recording(monkeypatch, write_at: int | None = None) -> list[str]:
    """Record every statement the listing's cursor runs; with `write_at`, run an UPDATE of
    our own on that cursor just before its statement number `write_at` (counted from 0)."""
    from docket.services import heading_links

    made: list[str] = []

    class Recording(psycopg2.extras.RealDictCursor):
        def execute(self, query, vars=None):
            if write_at is not None and len(made) == write_at:
                super().execute("UPDATE votes SET yeas = yeas")
            made.append(" ".join((query if isinstance(query, str) else query.decode()).split()))
            return super().execute(query, vars)

    monkeypatch.setattr(heading_links.psycopg2.extras, "RealDictCursor", Recording)
    return made


def test_the_listing_reads_in_a_transaction_it_declares_read_only(next_matches, monkeypatch):
    made = _recording(monkeypatch)

    assert len(_listing()["links"]) == 9

    assert made[0] == "SET TRANSACTION READ ONLY"
    assert len(made) > 4 and all(statement.startswith("SELECT ") for statement in made[1:])
    assert not any("TEMP" in statement.upper() or " INTO " in statement.upper() for statement in made)
    # No column of migration 053 is read, so the listing runs on a database that has not had it.
    assert not any(column in statement for statement in made
                   for column in ("deactivated_reason", "no_item_reason", "vote_role"))


def test_the_listing_writes_nothing(next_matches, kinds):
    before = _checksums()
    assert len(_listing()["links"]) == 14
    assert _checksums() == before


@pytest.mark.parametrize("write_at", [1, 2, 4])
def test_a_statement_that_writes_fails_inside_the_listings_transaction(next_matches, monkeypatch, write_at):
    before = _checksums()
    made = _recording(monkeypatch, write_at=write_at)

    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        _listing()

    assert len(made) == write_at
    assert _checksums() == before


def test_without_read_only_the_transaction_is_not_declared_so(next_matches, monkeypatch):
    """`read_only=False` is for the caller that writes in the same transaction (the apply of a
    later milestone): the same reads, and no `SET TRANSACTION`."""
    made = _recording(monkeypatch)
    declared = _listing()
    reads = made[1:]
    del made[:]

    assert _listing(read_only=False) == declared
    assert made == reads


def test_the_script_runs_in_a_session_that_is_read_only_by_default(next_matches, monkeypatch, tmp_path, capsys):
    """The operator's guard: `PGOPTIONS='-c default_transaction_read_only=on'`. The listing and
    its two files are made, and a write in such a session is refused."""
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        with db_cursor() as cur:
            cur.execute("UPDATE votes SET yeas = yeas")
    before_out = tmp_path / "links.jsonl"

    assert _script_main()(["list", "--city", SLUG, "--out", str(before_out),
                           "--propose", str(tmp_path / "proposed.md")]) == 0

    out = capsys.readouterr().out.splitlines()
    assert out[0].startswith(f"city={SLUG} links to a heading=9 ") and out[-1] == "nothing written"
    assert len(before_out.read_text().splitlines()) == 9


def test_unknown_city_raises(city, capsys, tmp_path):
    from docket.services.heading_links import list_heading_links

    with pytest.raises(ValueError, match="no_such_city"):
        list_heading_links("no_such_city")
    out_path = tmp_path / "links.jsonl"
    assert _script_main()(["list", "--city", "no_such_city", "--out", str(out_path)]) == 1
    captured = capsys.readouterr()
    assert "no_such_city" in captured.err and captured.out == ""
    assert not out_path.exists()


# --- the script -----------------------------------------------------------------


@pytest.fixture
def printed(city):
    """Three headings over two meetings: `ROLL CALL` (four one-to-one links, a consent link and
    a video link), `OLD AND NEW BUSINESS` (two one-to-one links) and `ADDENDUM #.` (one link
    of another kind). The meetings are of 2024, where the title's-words tier is asked (M9)."""
    s = dict(city)
    minutes_text = "Councilmember Smith moved that the minutes of the previous meeting be approved." + TALLY
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9141", date(2024, 9, 3))
        n = s["later_meeting_id"] = _meeting(cur, s["city_id"], "9142", date(2024, 9, 10))
        s["roll"] = _item(cur, m, "ROLL CALL", cue=100.0)
        s["later_roll"] = _item(cur, n, "ROLL CALL")
        s["old"] = _item(cur, m, "OLD AND NEW BUSINESS: none")
        s["addendum"] = _item(cur, n, "ADDENDUM 54.\nA Resolution")
        s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["consent_item"] = _item(cur, m, "CONSENT ITEM 2.\nA Resolution accepting a bid", number="2",
                                  consent=True)
        # ROLL CALL: proposed (both signs); heading sign only, next match the lien item;
        # heading sign only, a consent-block vote; heading sign only in the later meeting,
        # with another active link.
        s["proposed"] = _vote(cur, m, minutes_text)
        _link(cur, s["proposed"], s["roll"])
        s["lien_vote"] = _vote(cur, m, THE_LIEN)
        _link(cur, s["lien_vote"], s["roll"], method="structured_fact", confidence=0.85)
        s["consent_block"] = _vote(cur, m, CONSENT_VOTE)
        _link(cur, s["consent_block"], s["roll"])
        s["later"] = _vote(cur, n, "Councilmember Smith moved to adjourn." + TALLY)
        _link(cur, s["later"], s["later_roll"])
        _link(cur, s["later"], s["addendum"], manual=True)
        s["consent"] = _vote(cur, m, CONSENT_VOTE)
        _link(cur, s["consent"], s["roll"], kind="consent_named", method="consent_block_named", confidence=1.0)
        s["video"] = _vote(cur, m, None, source="video_ocr", at=150.0)
        _link(cur, s["video"], s["roll"], method="timestamp", confidence=1.0)
        # OLD AND NEW BUSINESS: the text sign alone; neither sign.
        s["adjourn"] = _vote(cur, m, "Councilmember Smith moved that the Council adjourn." + TALLY)
        _link(cur, s["adjourn"], s["old"])
        s["plain"] = _vote(cur, m, ONLY_THE_HEADING)
        _link(cur, s["plain"], s["old"])
        # ADDENDUM #.: a positional link.
        s["positional"] = _vote(cur, n)
        _link(cur, s["positional"], s["addendum"], kind="positional", method=None, confidence=0.5)
    return s


def _printed_lines(s: dict) -> list[str]:
    return [
        f"city={SLUG} links to a heading=9 (one-to-one=6, consent=1, video=1, other=1) votes=9 headings=3 meetings=2",
        "6 ROLL CALL | one-to-one=4 (text_similarity=3, structured_fact=1) consent=1 video=1 "
        "| votes=6 meetings=2 | 2024-09-03..2024-09-10 | procedural?",
        "2 OLD AND NEW BUSINESS | one-to-one=2 (text_similarity=2) consent=0 video=0 "
        "| votes=2 meetings=1 | 2024-09-03..2024-09-03",
        "1 ADDENDUM #. | one-to-one=0 consent=0 video=0 other=1 | votes=1 meetings=1 | 2024-09-10..2024-09-10",
        "likely procedural: heading sign=4 votes, both signs=2 (proposed), heading sign only=2",
        "after the hide, the daily matching would file: none=3, resolution_number=0, item_number=0, "
        "structured_fact=0, text_similarity=1, consent block=1, has another active link=1",
        "nothing written",
    ]


def test_the_script_prints_the_header_the_groups_and_the_totals(printed, tmp_path, capsys):
    s = printed
    # A second proposed vote, which also holds a link the hide leaves.
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET raw_text = %s WHERE id = %s",
                    ("Councilmember Smith moved to adjourn, the MINUTES   having been read." + TALLY, s["later"]))
    before = _checksums()
    out_path, propose_path = tmp_path / "links.jsonl", tmp_path / "proposed.md"

    assert _script_main()(["list", "--city", SLUG, "--out", str(out_path), "--propose", str(propose_path)]) == 0

    assert capsys.readouterr().out.splitlines() == _printed_lines(s)
    assert _checksums() == before
    objects = [json.loads(line) for line in out_path.read_text().splitlines()]
    assert len(objects) == 9 and all(set(obj) == LINK_KEYS for obj in objects)
    assert [obj["meeting_date"] for obj in objects] == ["2024-09-03"] * 7 + ["2024-09-10"] * 2
    # In the listing's order: by meeting date, then vote, then link.
    assert [obj["vote_id"] for obj in objects] == [
        s["proposed"], s["lien_vote"], s["consent_block"], s["consent"], s["video"], s["adjourn"], s["plain"],
        s["later"], s["positional"]]
    lien = objects[1]
    assert lien["next_match"] == {
        "item_id": s["lien"], "item_number": "7",
        "title": "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", "method": "text_similarity"}
    assert (lien["kind"], lien["heading"], lien["match_method"], lien["clip"]) == (
        "one-to-one", "ROLL CALL", "structured_fact", "9141")
    assert objects[5]["heading"] == "OLD AND NEW BUSINESS" and objects[5]["item_title"] == "OLD AND NEW BUSINESS: none"
    assert propose_path.read_text().splitlines() == [
        "Proposed rulings, written by `scripts/hide_heading_links.py list` and not by a person: each line "
        "is a vote whose hidden link pointed at a heading for the roll call, the minutes or the adjournment "
        "and whose own text names such a motion. Read each; strike a line or keep it.",
        "",
        f'- vote {s["proposed"]} | procedural | heading ROLL CALL; text: '
        '"councilmember smith moved that the minutes of the previous meeting be approved."',
        f'- vote {s["later"]} | procedural | heading ROLL CALL; text: '
        '"councilmember smith moved to adjourn, the minutes having been read."',
    ]


def test_the_proposed_line_quotes_the_last_160_characters_of_the_tail(printed, tmp_path, capsys):
    s = printed
    text = "Councilmember Smith moved that the minutes be approved, " + "z" * 200 + " and so on."
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET raw_text = %s WHERE id = %s", (text + TALLY, s["proposed"]))
    propose_path = tmp_path / "proposed.md"

    assert _script_main()(["list", "--city", SLUG, "--propose", str(propose_path)]) == 0

    capsys.readouterr()
    assert propose_path.read_text().splitlines()[2:] == [
        f'- vote {s["proposed"]} | procedural | heading ROLL CALL; text: "{"z" * 149} and so on."',
        f'- vote {s["later"]} | procedural | heading ROLL CALL; text: "councilmember smith moved to adjourn."',
    ]


def test_the_script_writes_no_file_it_was_not_asked_for(printed, tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert _script_main()(["list", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == _printed_lines(printed)
    assert list(tmp_path.iterdir()) == []


def test_top_prints_the_first_groups_and_counts_the_rest(printed, capsys):
    lines = _printed_lines(printed)

    assert _script_main()(["list", "--city", SLUG, "--top", "1"]) == 0
    assert capsys.readouterr().out.splitlines() == lines[:2] + [
        "and 2 more headings with 3 links between them; --out has every link"] + lines[4:]

    assert _script_main()(["list", "--city", SLUG, "--top", "3"]) == 0
    assert capsys.readouterr().out.splitlines() == lines


def test_a_city_with_no_link_to_a_heading(city, tmp_path, capsys):
    out_path, propose_path = tmp_path / "links.jsonl", tmp_path / "proposed.md"

    assert _script_main()(["list", "--city", SLUG, "--out", str(out_path), "--propose", str(propose_path)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"city={SLUG} links to a heading=0 (one-to-one=0, consent=0, video=0, other=0) votes=0 headings=0 meetings=0",
        "likely procedural: heading sign=0 votes, both signs=0 (proposed), heading sign only=0",
        "after the hide, the daily matching would file: none=0, resolution_number=0, item_number=0, "
        "structured_fact=0, text_similarity=0, consent block=0, has another active link=0",
        "nothing written",
    ]
    assert out_path.read_text() == ""
    # The sentence and the blank line under it, and no ruling.
    assert len(propose_path.read_text().splitlines()) == 2 and "- vote" not in propose_path.read_text()


def test_the_header_counts_a_vote_with_two_listed_links_once(city, capsys):
    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9152", date(2012, 10, 9))
        vote = _vote(cur, m, CONSENT_VOTE)
        _link(cur, vote, _item(cur, m, "ROLL CALL"))
        _link(cur, vote, _item(cur, m, "OLD AND NEW BUSINESS"), kind="consent_implicit", method="consent_block_default")

    assert _script_main()(["list", "--city", SLUG]) == 0

    assert capsys.readouterr().out.splitlines()[0] == (
        f"city={SLUG} links to a heading=2 (one-to-one=1, consent=1, video=0, other=0) votes=1 headings=2 meetings=1")


def test_a_heading_with_no_title_is_printed_as_such(city, capsys):
    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9151", date(2012, 10, 2))
        _link(cur, _vote(cur, m), _item(cur, m, ""))

    assert _script_main()(["list", "--city", SLUG]) == 0

    assert capsys.readouterr().out.splitlines()[1] == (
        "1 (no title) | one-to-one=1 (text_similarity=1) consent=0 video=0 | votes=1 meetings=1 "
        "| 2012-10-02..2012-10-02")


# --- the apply (plan `birmingham-vote-links-stop-the-damage`, M6) -----------------
#
# `apply_hide` is the one function of the module that writes. Each test below holds it to
# one property: it deletes no row; it writes only the links its own transaction listed, and
# only while each is still active, not manual and on the vote and item listed; it is held to
# the two counts it is given; it saves the rows first, to a file it never writes over; a dry
# run and a second run write nothing; and a database without migration 053 is refused.

KEPT_TEXT = "Councilmember Smith moved that the nominations to the Library Board be confirmed." + TALLY

HIDE_SQL = (
    "UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'heading', updated_at = NOW() "
    "FROM unnest(%s::int[], %s::int[], %s::int[]) AS listed(id, vote_id, item_id) "
    "WHERE vai.id = listed.id AND vai.vote_id = listed.vote_id AND vai.agenda_item_id = listed.item_id "
    "AND vai.is_active AND vai.is_manual = FALSE"
)
KEEP_SQL = (
    "UPDATE vote_agenda_items vai SET is_manual = TRUE, updated_at = NOW() "
    "FROM unnest(%s::int[], %s::int[], %s::int[]) AS listed(id, vote_id, item_id) "
    "WHERE vai.id = listed.id AND vai.vote_id = listed.vote_id AND vai.agenda_item_id = listed.item_id "
    "AND vai.is_active AND vai.is_manual = FALSE"
)
SAVE_SQL = "SELECT * FROM vote_agenda_items WHERE id = ANY(%s) ORDER BY id FOR UPDATE"


@pytest.fixture
def hideable(city):
    """What a meeting on production holds: six listed links (two one-to-one, a consent link, a
    video link, a link of another kind, and a one-to-one link a ruling keeps) and beside them
    every link the apply must not touch."""
    s = dict(city)
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9161", date(2012, 11, 6))
        s["roll"] = _item(cur, m, "ROLL CALL", number="1")
        s["old"] = _item(cur, m, "OLD AND NEW BUSINESS", description="", cue=200.0)
        s["clerk"] = _item(cur, m, "COMMUNICATIONS FROM THE CITY CLERK", consent=True)
        s["nominations"] = _item(cur, m, "NOMINATIONS TO BOARDS AND AGENCIES")
        s["pledge"] = _item(cur, m, "PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT")
        s["invocation"] = _item(cur, m, "INVOCATION")
        s["consent_item"] = _item(cur, m, "CONSENT ITEM 2.\nA Resolution accepting a bid", number="2",
                                  consent=True)
        s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["pharmacy"] = _item(cur, m, "ITEM 6.\nAn Ordinance rezoning certain property for a pharmacy",
                              number="8")
        # Listed.
        s["none"] = _vote(cur, m, ONLY_THE_HEADING)
        s["none_link"] = _link(cur, s["none"], s["roll"])
        s["text"] = _vote(cur, m, THE_LIEN)
        s["text_link"] = _link(cur, s["text"], s["roll"], method="structured_fact", confidence=0.85)
        s["consent"] = _vote(cur, m, CONSENT_VOTE)
        s["consent_link"] = _link(cur, s["consent"], s["clerk"], kind="consent_named",
                                  method="consent_block_named", confidence=1.0)
        s["consent_real_link"] = _link(cur, s["consent"], s["consent_item"], kind="consent_implicit",
                                       method="consent_block_default", confidence=0.8)
        s["video"] = _vote(cur, m, None, source="video_ocr", at=250.0)
        s["video_link"] = _link(cur, s["video"], s["old"], method="timestamp", confidence=1.0)
        s["positional"] = _vote(cur, m)
        s["positional_link"] = _link(cur, s["positional"], s["nominations"], kind="positional", method=None,
                                     confidence=0.5)
        s["kept"] = _vote(cur, m, KEPT_TEXT)
        s["kept_link"] = _link(cur, s["kept"], s["nominations"])
        # Not listed: a link to a row with a marker, a manual link and a hidden link to a
        # heading, and another city's link to a heading.
        s["to_marker"] = _vote(cur, m)
        s["to_marker_link"] = _link(cur, s["to_marker"], s["pharmacy"])
        s["manual"] = _vote(cur, m)
        s["manual_link"] = _link(cur, s["manual"], s["pledge"], manual=True)
        s["hidden"] = _vote(cur, m)
        s["hidden_link"] = _link(cur, s["hidden"], s["invocation"], active=False)
        other = _meeting(cur, s["other_city_id"], "9162", date(2012, 11, 6))
        s["other_city_link"] = _link(cur, _vote(cur, other), _item(cur, other, "ROLL CALL"))
    s["hide"] = sorted(s[key] for key in ("none_link", "text_link", "consent_link", "video_link",
                                          "positional_link"))
    s["keep"] = [(s["kept"], s["nominations"])]
    return s


def _rows() -> dict:
    """Every row of the link table, whole, by id."""
    with db_cursor() as cur:
        cur.execute("SELECT * FROM vote_agenda_items ORDER BY id")
        return {row["id"]: dict(row) for row in cur.fetchall()}


def _as_json(row: dict) -> dict:
    return json.loads(json.dumps(row, default=str))


def _apply_hide(s: dict, save_path, **kwargs):
    from docket.services.heading_links import apply_hide

    args = {"expect_hide": 5, "expect_keep": 1, "keep": s["keep"], "save_path": save_path, **kwargs}
    return apply_hide(SLUG, **args)


def _elsewhere(statement, params=None) -> None:
    """Run one statement, or several, on a connection of its own and commit, as another writer
    would."""
    from docket.config import DATABASE_URL

    conn = psycopg2.connect(DATABASE_URL)
    try:
        with conn.cursor() as cur:
            cur.execute("SET lock_timeout = '300ms'")
            for one in ([statement] if isinstance(statement, str) else statement):
                cur.execute(one, params)
        conn.commit()
    finally:
        conn.close()


class _Made(list):
    """The statements recorded, and the server process of each connection that ran one."""

    def __init__(self):
        super().__init__()
        self.backends: set[int] = set()


def _recording_apply(monkeypatch, before=None) -> _Made:
    """Record every statement the apply's cursor runs; `before(statement)` is called ahead of
    each, and may write through `_elsewhere`, which this cursor class does not see."""
    from docket.services import heading_links

    made = _Made()

    class Recording(psycopg2.extras.RealDictCursor):
        def execute(self, query, vars=None):
            statement = " ".join((query if isinstance(query, str) else query.decode()).split())
            if before is not None:
                before(statement)
            made.append(statement)
            made.backends.add(self.connection.info.backend_pid)
            return super().execute(query, vars)

    monkeypatch.setattr(heading_links.psycopg2.extras, "RealDictCursor", Recording)
    return made


def _keep_file(tmp_path, s: dict, *more: str):
    path = tmp_path / "kept.md"
    path.write_text("\n".join([
        "# Links to a heading that are kept", "",
        f"- vote {s['kept']} item {s['nominations']} | keep | the vote confirmed the nominations",
        *more, ""]))
    return path


def _apply_args(s: dict, keep_path, save_path, *more: str, hide=5, keep=1) -> list[str]:
    return ["apply", "--city", SLUG, "--keep", str(keep_path), "--expect-hide", str(hide),
            "--expect-keep", str(keep), "--save", str(save_path), *more]


def test_apply_hides_the_listed_links_with_the_reason_and_deletes_nothing(hideable, tmp_path):
    s = hideable
    before, sums = _rows(), _checksums()
    save_path = tmp_path / "saved.json"

    result = _apply_hide(s, save_path, write=True)

    assert result == {"slug": SLUG, "outcome": "written", "to_hide": 5, "to_keep": 1, "not_listed": [],
                      "hidden": 5, "kept": 1, "save_path": save_path}
    after = _rows()
    # No row deleted and none added.
    assert sorted(after) == sorted(before)
    for link_id in s["hide"]:
        was, now = before[link_id], after[link_id]
        assert was["is_active"] is True and was["deactivated_reason"] is None
        assert now == {**was, "is_active": False, "deactivated_reason": "heading", "updated_at": now["updated_at"]}
        assert now["updated_at"] > was["updated_at"]
    was, now = before[s["kept_link"]], after[s["kept_link"]]
    assert now == {**was, "is_manual": True, "updated_at": now["updated_at"]}
    assert now["updated_at"] > was["updated_at"] and now["is_active"] is True and now["deactivated_reason"] is None
    # Every other link, of this city and of any other, is as it was, column for column.
    written = {*s["hide"], s["kept_link"]}
    assert {i: row for i, row in after.items() if i not in written} == {
        i: row for i, row in before.items() if i not in written}
    for key in ("consent_real_link", "to_marker_link", "manual_link", "hidden_link", "other_city_link"):
        assert after[s[key]] == before[s[key]]
    # And no vote and no agenda row was written.
    now_sums = _checksums()
    assert (now_sums[0], now_sums[2]) == (sums[0], sums[2])
    assert now_sums[1][0] == sums[1][0]


def test_apply_is_one_statement_for_the_hide_and_one_for_the_kept(hideable, tmp_path, monkeypatch):
    """Decision `0026`: one targeted statement, never a statement per row. And no statement
    of the apply deletes or inserts."""
    s = hideable
    made = _recording_apply(monkeypatch)

    _apply_hide(s, tmp_path / "saved.json", write=True)
    backends, made = set(made.backends), list(made)

    # One connection, so one transaction: what is written is what that transaction listed.
    assert len(backends) == 1
    assert made[0].startswith("SELECT 1 FROM information_schema.columns ")
    assert made[-3:] == [SAVE_SQL, HIDE_SQL, KEEP_SQL]
    assert all(statement.startswith("SELECT ") for statement in made[:-2])
    assert not any(word in statement.upper() for statement in made
                   for word in ("DELETE", "INSERT", "TRUNCATE", "DROP ", "ALTER "))
    assert "FOR UPDATE" not in " ".join(made[:-3])


def test_apply_runs_no_statement_for_a_half_that_is_empty(hideable, tmp_path, monkeypatch):
    s = hideable
    made = _recording_apply(monkeypatch)

    # No link kept: the hide alone.
    result = _apply_hide(s, tmp_path / "saved.json", keep=[], expect_hide=6, expect_keep=0, write=True)
    assert (result["hidden"], result["kept"]) == (6, 0)
    assert [x for x in made if x.startswith("UPDATE")] == [HIDE_SQL]
    document = json.loads((tmp_path / "saved.json").read_text())
    assert len(document["hidden"]) == 6 and document["kept_as_manual"] == []


def test_apply_with_every_listed_link_kept_hides_none(hideable, tmp_path, monkeypatch):
    s = hideable
    made = _recording_apply(monkeypatch)
    before = _rows()
    with db_cursor() as cur:
        cur.execute("SELECT vote_id, agenda_item_id FROM vote_agenda_items WHERE id = ANY(%s) ORDER BY id",
                    ([*s["hide"], s["kept_link"]],))
        every = [(row["vote_id"], row["agenda_item_id"]) for row in cur.fetchall()]
    del made[:]

    result = _apply_hide(s, tmp_path / "saved.json", keep=every, expect_hide=0, expect_keep=6, write=True)

    assert (result["outcome"], result["hidden"], result["kept"]) == ("written", 0, 6)
    assert [x for x in made if x.startswith("UPDATE")] == [KEEP_SQL]
    after = _rows()
    assert all(after[i]["is_active"] and after[i]["is_manual"] and after[i]["deactivated_reason"] is None
               for i in [*s["hide"], s["kept_link"]])
    assert sorted(after) == sorted(before)


@pytest.mark.parametrize("write", [True, False])
@pytest.mark.parametrize("expect_hide, expect_keep", [(4, 1), (6, 1), (5, 0), (5, 2), (1, 5)])
def test_apply_refuses_when_the_count_is_not_the_one_expected(hideable, tmp_path, write, expect_hide, expect_keep):
    s = hideable
    before = _rows()
    save_path = tmp_path / "saved.json"

    result = _apply_hide(s, save_path, expect_hide=expect_hide, expect_keep=expect_keep, write=write)

    assert result == {"slug": SLUG, "outcome": "not as expected", "to_hide": 5, "to_keep": 1, "not_listed": [],
                      "hidden": 0, "kept": 0, "save_path": None}
    assert _rows() == before
    assert not save_path.exists()


def test_the_script_refuses_a_count_it_was_not_told_to_expect(hideable, tmp_path, capsys):
    s = hideable
    before = _rows()
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"

    assert _script_main()(_apply_args(s, keep_path, save_path, "--yes", hide=4)) == 3

    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["to hide=5 expected=4", "to keep=1 expected=1"]
    assert captured.err.splitlines() == ["refused: the listing is not the one expected; nothing written"]
    assert _rows() == before and not save_path.exists()

    assert _script_main()(_apply_args(s, keep_path, save_path, keep=0)) == 3
    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["to hide=5 expected=5", "to keep=1 expected=0"]
    assert captured.err.splitlines() == ["refused: the listing is not the one expected; nothing written"]
    assert _rows() == before and not save_path.exists()


CHANGES = {
    "made manual": "UPDATE vote_agenda_items SET is_manual = TRUE WHERE id = %(link)s",
    "hidden": "UPDATE vote_agenda_items SET is_active = FALSE WHERE id = %(link)s",
    "moved to another item": "UPDATE vote_agenda_items SET agenda_item_id = %(item)s WHERE id = %(link)s",
    "moved to another vote": "UPDATE vote_agenda_items SET vote_id = %(vote)s WHERE id = %(link)s",
    "deleted": "DELETE FROM vote_agenda_items WHERE id = %(link)s",
    # Another link of the same vote and item, under another id: not the link that was listed.
    "replaced by a new link of its pair": (
        "DELETE FROM vote_agenda_items WHERE id = %(link)s",
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional)
           VALUES (%(old_vote)s, %(old_item)s, 'explicit', 'text_similarity', 0.75, FALSE)""",
    ),
}


@pytest.mark.parametrize("change", sorted(CHANGES))
@pytest.mark.parametrize("target", ["none_link", "kept_link"])
def test_apply_rolls_back_when_a_row_changed_under_it(hideable, tmp_path, monkeypatch, change, target):
    """A link changed by a second connection between the listing and the statement: the
    statement does not reach it, its row count is short, and the whole apply is rolled back."""
    from docket.services.heading_links import Refused

    s = hideable
    save_path = tmp_path / "saved.json"
    changed: list[dict] = []
    listed = _rows()[s[target]]

    def before(statement):
        if statement == SAVE_SQL:
            _elsewhere(CHANGES[change], {"link": s[target], "item": s["pharmacy"], "vote": s["hidden"],
                                         "old_vote": listed["vote_id"], "old_item": listed["agenda_item_id"]})
            changed.append(_rows())

    made = _recording_apply(monkeypatch, before)

    with pytest.raises(Refused) as refused:
        _apply_hide(s, save_path, write=True)
    made = list(made)

    assert str(refused.value) == (
        "refused: 4 rows would change where 5 were listed; rolled back" if target == "none_link"
        else "refused: 0 rows would change where 1 were listed; rolled back")
    # The hide is tried first, and the kept link's statement only after it held.
    assert [x for x in made if x.startswith("UPDATE")] == ([HIDE_SQL] if target == "none_link"
                                                           else [HIDE_SQL, KEEP_SQL])
    # Nothing of the apply is left: every row is as the other writer left it.
    assert len(changed) == 1 and _rows() == changed[0]
    assert not save_path.exists() and list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
@pytest.mark.parametrize("at", ["hide", "keep"])
def test_an_error_after_the_save_file_was_made_takes_it_away(hideable, tmp_path, monkeypatch, error, at):
    """A statement that fails, or the operator's Ctrl-C, once the file is on disk: nothing is
    written and no file is left to describe a write that was not made."""
    s = hideable
    before_rows = _rows()
    save_path = tmp_path / "saved.json"
    seen: list[bool] = []

    def before(statement):
        if statement == (HIDE_SQL if at == "hide" else KEEP_SQL):
            seen.append(save_path.exists())
            raise error("stopped")

    _recording_apply(monkeypatch, before)

    with pytest.raises(error):
        _apply_hide(s, save_path, write=True)

    assert seen == [True]
    assert _rows() == before_rows and list(tmp_path.iterdir()) == []


def test_the_script_says_rolled_back_and_exits_3(hideable, tmp_path, monkeypatch, capsys):
    s = hideable
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    changed: list[dict] = []

    def before(statement):
        if statement == SAVE_SQL:
            _elsewhere(CHANGES["made manual"], {"link": s["video_link"]})
            changed.append(_rows())

    _recording_apply(monkeypatch, before)

    assert _script_main()(_apply_args(s, keep_path, save_path, "--yes")) == 3

    captured = capsys.readouterr()
    assert captured.err.splitlines() == ["refused: 4 rows would change where 5 were listed; rolled back"]
    assert captured.out == ""
    assert _rows() == changed[0] and not save_path.exists()


def test_the_rows_are_locked_from_the_save_to_the_end(hideable, tmp_path, monkeypatch):
    """Between the read that is saved and the statements no other writer can change a listed
    row, so the file holds what the statements wrote over."""
    s = hideable
    before_rows = _rows()
    save_path = tmp_path / "saved.json"
    tried: list[str] = []

    def before(statement):
        if statement in (HIDE_SQL, KEEP_SQL):
            for link in (s["text_link"], s["kept_link"]):
                try:
                    _elsewhere("UPDATE vote_agenda_items SET match_confidence = 0.01 WHERE id = %s", (link,))
                    tried.append("written")
                except psycopg2.errors.LockNotAvailable:
                    tried.append("locked")
            # A link that is not listed is not locked.
            _elsewhere("UPDATE vote_agenda_items SET match_confidence = match_confidence WHERE id = %s",
                       (s["to_marker_link"],))

    _recording_apply(monkeypatch, before)

    assert _apply_hide(s, save_path, write=True)["outcome"] == "written"

    assert tried == ["locked"] * 4
    document = json.loads(save_path.read_text())
    assert document["hidden"] == [_as_json(before_rows[i]) for i in s["hide"]]
    assert document["kept_as_manual"] == [_as_json(before_rows[s["kept_link"]])]


def test_apply_saves_the_rows_first_and_refuses_a_save_file_that_exists(hideable, tmp_path, monkeypatch, capsys):
    s = hideable
    before_rows = _rows()
    save_path = tmp_path / "saved.json"
    expected = {
        "slug": SLUG,
        "hidden": [_as_json(before_rows[i]) for i in s["hide"]],
        "kept_as_manual": [_as_json(before_rows[s["kept_link"]])],
    }
    seen: list = []

    def before(statement):
        if statement.startswith("UPDATE"):
            # The file is whole on disk before the first row is written, and the rows are
            # then still as they were.
            seen.append((json.loads(save_path.read_text()), _rows() == before_rows))

    _recording_apply(monkeypatch, before)

    assert _apply_hide(s, save_path, write=True)["save_path"] == save_path

    assert seen == [(expected, True), (expected, True)]
    assert json.loads(save_path.read_text()) == expected
    # Whole rows: every column of the table, the reason's included.
    assert set(expected["hidden"][0]) == set(before_rows[s["none_link"]]) and "deactivated_reason" in expected["hidden"][0]
    assert all(row["is_active"] is True and row["is_manual"] is False and row["deactivated_reason"] is None
               for row in expected["hidden"] + expected["kept_as_manual"])
    monkeypatch.undo()

    # A file that exists is never written over, whatever it holds, and nothing is written.
    with db_cursor() as cur:
        cur.execute(
            """UPDATE vote_agenda_items SET is_active = TRUE, is_manual = FALSE, deactivated_reason = NULL
                WHERE id = ANY(%s)""", ([*s["hide"], s["kept_link"]],))
    again = _rows()
    mine = tmp_path / "mine.json"
    mine.write_text("mine")
    with pytest.raises(FileExistsError, match="exists and is not written over"):
        _apply_hide(s, mine, write=True)
    assert mine.read_text() == "mine" and _rows() == again
    with pytest.raises(FileExistsError):
        _apply_hide(s, save_path, write=True)
    assert json.loads(save_path.read_text()) == expected and _rows() == again

    capsys.readouterr()
    assert _script_main()(_apply_args(s, _keep_file(tmp_path, s), mine, "--yes")) == 2
    captured = capsys.readouterr()
    assert captured.err.splitlines() == [f"{mine} exists and is not written over; name a save file that does not exist"]
    assert captured.out == "" and mine.read_text() == "mine" and _rows() == again


def test_the_save_file_undoes_the_apply(hideable, tmp_path):
    """The undo statements of the plan's Idempotence and Recovery, with the ids the save file
    holds: every row is again what it was, `updated_at` aside."""
    s = hideable
    before = _rows()
    save_path = tmp_path / "saved.json"
    _apply_hide(s, save_path, write=True)
    document = json.loads(save_path.read_text())

    with db_cursor() as cur:
        cur.execute(
            """UPDATE vote_agenda_items SET is_active = TRUE, deactivated_reason = NULL, updated_at = NOW()
                WHERE id = ANY(%s) AND NOT is_active AND deactivated_reason = 'heading'""",
            ([row["id"] for row in document["hidden"]],))
        assert cur.rowcount == 5
        cur.execute(
            "UPDATE vote_agenda_items SET is_manual = FALSE, updated_at = NOW() WHERE id = ANY(%s) AND is_manual",
            ([row["id"] for row in document["kept_as_manual"]],))
        assert cur.rowcount == 1

    after = _rows()
    assert {i: {**row, "updated_at": None} for i, row in after.items()} == {
        i: {**row, "updated_at": None} for i, row in before.items()}
    assert len(_listing()["links"]) == 6


def test_a_dry_run_writes_nothing(hideable, tmp_path, monkeypatch, capsys):
    s = hideable
    before = _rows()
    save_path = tmp_path / "saved.json"
    made = _recording_apply(monkeypatch)

    # Without `write`, which is the default.
    result = _apply_hide(s, save_path)
    made = list(made)

    assert result == {"slug": SLUG, "outcome": "dry run", "to_hide": 5, "to_keep": 1, "not_listed": [],
                      "hidden": 0, "kept": 0, "save_path": None}
    assert made[0] == "SET TRANSACTION READ ONLY"
    assert made[1].startswith("SELECT 1 FROM information_schema.columns ")
    assert all(statement.startswith("SELECT ") for statement in made[1:])
    assert not any("FOR UPDATE" in statement for statement in made)
    assert _rows() == before and list(tmp_path.iterdir()) == []
    monkeypatch.undo()

    # The script without --yes, and in a session that may not write.
    keep_path = _keep_file(tmp_path, s)
    capsys.readouterr()
    assert _script_main()(_apply_args(s, keep_path, save_path)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "to hide=5 expected=5", "to keep=1 expected=1", "nothing written; --yes writes"]
    assert _rows() == before and not save_path.exists()
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    assert _script_main()(_apply_args(s, keep_path, save_path)) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing written; --yes writes"
    # There the writing form is refused by the database, before the save file is made.
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        _script_main()(_apply_args(s, keep_path, save_path, "--yes"))
    monkeypatch.delenv("PGOPTIONS")
    assert _rows() == before and not save_path.exists()


def test_a_kept_link_is_made_manual_and_stays_active(hideable, tmp_path, capsys):
    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = hideable
    # A line ruled `deactivate` is allowed and changes nothing: its link is hidden as listed.
    keep_path = _keep_file(tmp_path, s, f"- vote {s['none']} item {s['roll']} | deactivate | a roll call")
    save_path = tmp_path / "saved.json"

    assert _script_main()(_apply_args(s, keep_path, save_path, "--yes")) == 0

    assert capsys.readouterr().out.splitlines() == [
        "to hide=5 expected=5", "to keep=1 expected=1", f"hidden=5 kept as manual=1 saved={save_path}"]
    rows = _rows()
    kept = rows[s["kept_link"]]
    assert (kept["is_active"], kept["is_manual"], kept["deactivated_reason"]) == (True, True, None)
    assert (kept["vote_id"], kept["agenda_item_id"], kept["association_type"], kept["match_method"]) == (
        s["kept"], s["nominations"], "explicit", "text_similarity")
    assert (rows[s["none_link"]]["is_active"], rows[s["none_link"]]["is_manual"]) == (False, False)
    # The other link to the same heading was not kept with it.
    assert (rows[s["positional_link"]]["is_active"], rows[s["positional_link"]]["is_manual"]) == (False, False)
    # It is no longer listed, and the matcher leaves it and its vote alone.
    assert _listing()["links"] == []
    match_votes_for_meeting(s["meeting_id"])
    assert _rows()[s["kept_link"]] == kept
    with db_cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM vote_agenda_items WHERE vote_id = %s", (s["kept"],))
        assert cur.fetchone()["n"] == 1


def test_a_ruling_for_a_link_not_listed_changes_nothing(hideable, tmp_path, capsys):
    s = hideable
    before = _rows()
    not_listed = [(s["to_marker"], s["pharmacy"]), (s["manual"], s["pledge"]), (s["hidden"], s["invocation"]),
                  (s["none"], s["pharmacy"]), (987654321, 987654322)]
    save_path = tmp_path / "saved.json"

    result = _apply_hide(s, save_path, keep=[not_listed[0], *s["keep"], *not_listed[1:]], write=True)

    assert result["not_listed"] == not_listed
    assert (result["outcome"], result["to_hide"], result["to_keep"], result["hidden"], result["kept"]) == (
        "written", 5, 1, 5, 1)
    after = _rows()
    for key in ("to_marker_link", "manual_link", "hidden_link"):
        assert after[s[key]] == before[s[key]]
    assert after[s["to_marker_link"]]["is_manual"] is False
    assert sorted(i for i in after if after[i] != before[i]) == sorted([*s["hide"], s["kept_link"]])
    document = json.loads(save_path.read_text())
    assert [row["id"] for row in document["kept_as_manual"]] == [s["kept_link"]]

    # The script prints each, in the file's order, before the figures.
    with db_cursor() as cur:
        cur.execute(
            """UPDATE vote_agenda_items SET is_active = TRUE, is_manual = FALSE, deactivated_reason = NULL
                WHERE id = ANY(%s)""", ([*s["hide"], s["kept_link"]],))
    keep_path = _keep_file(
        tmp_path, s, f"- vote {s['to_marker']} item {s['pharmacy']} | keep | a real item",
        "- vote 987654321 item 987654322 | keep | no such link",
        f"- vote {s['manual']} item {s['pledge']} | deactivate | not printed: not a keep")
    assert _script_main()(_apply_args(s, keep_path, tmp_path / "second.json")) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"ruling for a link not listed: vote {s['to_marker']} item {s['pharmacy']}",
        "ruling for a link not listed: vote 987654321 item 987654322",
        "to hide=5 expected=5", "to keep=1 expected=1", "nothing written; --yes writes"]


def test_a_second_apply_has_nothing_to_do(hideable, tmp_path, monkeypatch, capsys):
    s = hideable
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    assert _script_main()(_apply_args(s, keep_path, save_path, "--yes")) == 0
    capsys.readouterr()
    after, saved = _rows(), save_path.read_text()
    made = _recording_apply(monkeypatch)

    # The same line again: the save file it names now exists, and is not looked at.
    assert _script_main()(_apply_args(s, keep_path, save_path, "--yes")) == 0
    made = list(made)

    assert capsys.readouterr().out.splitlines() == [
        f"ruling for a link not listed: vote {s['kept']} item {s['nominations']}", "nothing to do"]
    assert all(statement.startswith("SELECT ") for statement in made)
    assert not any("FOR UPDATE" in statement for statement in made)
    assert _rows() == after and save_path.read_text() == saved
    monkeypatch.undo()

    # With another save file, with other figures, and without --yes: the same, and no file.
    second = tmp_path / "second.json"
    for more in (["--yes"], []):
        assert _script_main()(_apply_args(s, keep_path, second, *more, hide=77, keep=3)) == 0
        assert capsys.readouterr().out.splitlines()[-1] == "nothing to do"
    assert _apply_hide(s, second, write=True) == {
        "slug": SLUG, "outcome": "nothing to do", "to_hide": 0, "to_keep": 0, "not_listed": s["keep"],
        "hidden": 0, "kept": 0, "save_path": None}
    assert _rows() == after and not second.exists()
    assert sorted(path.name for path in tmp_path.iterdir()) == ["kept.md", "saved.json"]


def test_the_matcher_run_after_the_apply_links_no_vote_to_a_heading(hideable, tmp_path):
    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = hideable
    _apply_hide(s, tmp_path / "saved.json", write=True)
    after = _rows()

    match_votes_for_meeting(s["meeting_id"])

    assert _listing()["links"] == []
    rows = _rows()
    # Every link the apply wrote is as the apply left it: hidden with its reason, or kept.
    for link_id in [*s["hide"], s["kept_link"]]:
        assert rows[link_id] == after[link_id]
    headings = [s[key] for key in ("roll", "old", "clerk", "nominations", "pledge", "invocation")]
    assert {(row["vote_id"], row["agenda_item_id"]) for row in rows.values()
            if row["is_active"] and row["agenda_item_id"] in headings} == {
        (s["kept"], s["nominations"]), (s["manual"], s["pledge"])}
    # The meeting is of 2012, and the daily matching asks the title's-words tier of no meeting
    # before 2024 (M9): the vote whose text names the lien item is not filed under it, and
    # the matcher writes no link at all.
    assert [i for i in rows if i not in after] == []


def test_apply_refuses_a_database_without_the_reason_column(hideable, tmp_path, capsys):
    """Migration 053 adds `deactivated_reason`; without it the apply says so and writes
    nothing, the save file included, where the hide statement would otherwise fail on the
    column with the file already written."""
    from docket.migrations import runner
    from docket.services.heading_links import Refused

    s = hideable
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    message = ("refused: this database has no column vote_agenda_items.deactivated_reason "
               "(migration 053_vote_link_reasons is not applied); nothing written")
    with db() as conn:
        runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
        runner.rollback_migration(conn, 55)
        runner.rollback_migration(conn, 53)
    try:
        before = _rows()
        assert "deactivated_reason" not in before[s["none_link"]]
        # The listing itself still reads such a database.
        assert len(_listing()["links"]) == 6

        for write in (True, False):
            with pytest.raises(Refused) as refused:
                _apply_hide(s, save_path, write=write)
            assert str(refused.value) == message
        capsys.readouterr()
        assert _script_main()(_apply_args(s, keep_path, save_path, "--yes")) == 3
        captured = capsys.readouterr()
        assert captured.err.splitlines() == [message] and captured.out == ""
        assert _rows() == before and not save_path.exists()
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
    capsys.readouterr()
    assert _apply_hide(s, save_path)["outcome"] == "dry run"


def test_apply_of_an_unknown_city_or_a_rulings_file_that_does_not_parse(hideable, tmp_path, monkeypatch, capsys):
    from docket.services import heading_links

    s = hideable
    before = _rows()
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"

    with pytest.raises(ValueError, match="no_such_city"):
        heading_links.apply_hide("no_such_city", expect_hide=0, expect_keep=0, keep=[], save_path=save_path,
                                 write=True)
    args = _apply_args(s, keep_path, save_path, "--yes")
    args[2] = "no_such_city"
    assert _script_main()(args) == 1
    captured = capsys.readouterr()
    assert captured.err.splitlines() == ["no municipality with slug 'no_such_city'"] and captured.out == ""

    # A rulings file that does not parse, or is not there, stops the script before the
    # database is read.
    def unread(*args, **kwargs):
        raise AssertionError("the database was read")

    monkeypatch.setattr(heading_links, "apply_hide", unread)
    monkeypatch.setattr(heading_links, "list_heading_links", unread)
    bad = tmp_path / "bad.md"
    bad.write_text(f"- vote {s['kept']} item {s['nominations']} | kept | a word that is no ruling\n")
    twice = tmp_path / "twice.md"
    twice.write_text("- vote 1 item 2 | keep | once\n- vote 1 item 2 | keep | twice\n")
    for path, says in ((bad, "line 1 is not a ruling"), (twice, "line 2 rules again on vote 1 item 2"),
                       (tmp_path / "absent.md", "absent.md")):
        for command in (_apply_args(s, path, save_path, "--yes"), _apply_args(s, path, save_path),
                        ["list", "--city", SLUG, "--keep", str(path)]):
            assert _script_main()(command) == 2
            captured = capsys.readouterr()
            assert says in captured.err and captured.out == ""
    assert _rows() == before and not save_path.exists()


def test_split_listing_says_what_the_hide_leaves_a_vote_with_a_kept_link(city):
    """A kept link stays active, so the matcher does not take its vote up: the vote's other
    listed link has no next match and counts the kept one."""
    from docket.services.heading_links import split_listing

    with db_cursor() as cur:
        m = _meeting(cur, city["city_id"], "9171", date(2024, 12, 3))
        roll, old = _item(cur, m, "ROLL CALL"), _item(cur, m, "OLD AND NEW BUSINESS")
        lien = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        two = _vote(cur, m, THE_LIEN)
        to_roll, to_old = _link(cur, two, roll), _link(cur, two, old)
        one = _vote(cur, m, THE_LIEN)
        one_link = _link(cur, one, roll)
    listing = _listing()
    assert [(x["link_id"], x["other_active_links"], x["next_match"] and x["next_match"]["item_id"])
            for x in listing["links"]] == [(to_roll, 0, lien), (to_old, 0, lien), (one_link, 0, lien)]

    split = split_listing(listing, [(two, old), (5, 6)])

    assert set(split) == {"links", "hide", "keep", "not_listed"}
    assert [(x["link_id"], x["kept"], x["other_active_links"], x["next_match"] and x["next_match"]["item_id"])
            for x in split["links"]] == [(to_roll, False, 1, None), (to_old, True, 0, None), (one_link, False, 0, lien)]
    assert [x["link_id"] for x in split["hide"]] == [to_roll, one_link]
    assert [x["link_id"] for x in split["keep"]] == [to_old]
    assert split["not_listed"] == [(5, 6)]
    assert all(set(x) == LINK_KEYS | {"kept"} for x in split["links"])
    # The listing given is not changed.
    assert listing == _listing()
    # With no ruling, every link is to hide and is as listed.
    none = split_listing(listing, [])
    assert none["keep"] == [] and none["not_listed"] == []
    assert none["hide"] == [{**x, "kept": False} for x in listing["links"]]


def test_list_with_keep_prints_the_two_figures_the_apply_is_held_to(hideable, tmp_path, capsys):
    s = hideable
    before = _rows()
    keep_path = _keep_file(tmp_path, s, "- vote 987654321 item 987654322 | keep | no such link")
    out_path = tmp_path / "links.jsonl"

    assert _script_main()(["list", "--city", SLUG]) == 0
    plain = capsys.readouterr().out.splitlines()
    assert _script_main()(["list", "--city", SLUG, "--keep", str(keep_path), "--out", str(out_path)]) == 0
    with_keep = capsys.readouterr().out.splitlines()

    header = (f"city={SLUG} links to a heading=6 (one-to-one=3, consent=1, video=1, other=1) votes=6 "
              "headings=4 meetings=1")
    assert plain[0] == header and plain[-1] == "nothing written"
    assert with_keep[0] == header + " to hide=5 to keep=1"
    # The kept vote is one the matcher will not take up. The meeting is of 2012, so the vote
    # whose text names the lien item is under `none`: the title's-words tier is off (M9).
    assert plain[-2] == ("after the hide, the daily matching would file: none=3, resolution_number=0, "
                         "item_number=0, structured_fact=0, text_similarity=0, consent block=0, "
                         "has another active link=0")
    assert with_keep[-3] == plain[-2].replace("none=3", "none=2").replace(
        "has another active link=0", "has another active link=1")
    assert with_keep[1:-3] == plain[1:-2]
    assert with_keep[-2:] == ["ruling for a link not listed: vote 987654321 item 987654322", "nothing written"]
    objects = [json.loads(line) for line in out_path.read_text().splitlines()]
    assert all(set(obj) == LINK_KEYS | {"kept"} for obj in objects)
    assert [obj["link_id"] for obj in objects if obj["kept"]] == [s["kept_link"]]
    assert _rows() == before


def test_the_runbooks_lines_first_run_second_run(hideable, tmp_path, capsys):
    """The operator's order on what a production meeting holds: `list --keep`, the two figures
    it prints, `apply` without and then with `--yes`, `apply` again, `list --keep` again."""
    import re

    s = hideable
    main = _script_main()
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    before = _rows()

    assert main(["list", "--city", SLUG, "--keep", str(keep_path), "--top", "40"]) == 0
    listed = capsys.readouterr().out.splitlines()
    figures = re.search(r" to hide=(\d+) to keep=(\d+)$", listed[0])
    assert figures is not None and figures.groups() == ("5", "1") and listed[-1] == "nothing written"
    line = ["apply", "--city", SLUG, "--keep", str(keep_path), "--expect-hide", figures.group(1),
            "--expect-keep", figures.group(2), "--save", str(save_path)]

    assert main(line) == 0
    assert capsys.readouterr().out.splitlines() == [
        "to hide=5 expected=5", "to keep=1 expected=1", "nothing written; --yes writes"]
    assert _rows() == before and not save_path.exists()

    assert main([*line, "--yes"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "to hide=5 expected=5", "to keep=1 expected=1", f"hidden=5 kept as manual=1 saved={save_path}"]
    after = _rows()
    assert sorted(i for i in after if not after[i]["is_active"] and after[i]["deactivated_reason"] == "heading") \
        == s["hide"]
    saved = save_path.read_text()

    assert main([*line, "--yes"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"ruling for a link not listed: vote {s['kept']} item {s['nominations']}", "nothing to do"]
    assert _rows() == after and save_path.read_text() == saved

    assert main(["list", "--city", SLUG, "--keep", str(keep_path), "--top", "40"]) == 0
    again = capsys.readouterr().out.splitlines()
    assert again[0] == (f"city={SLUG} links to a heading=0 (one-to-one=0, consent=0, video=0, other=0) votes=0 "
                        "headings=0 meetings=0 to hide=0 to keep=0")
    assert again[-2:] == [f"ruling for a link not listed: vote {s['kept']} item {s['nominations']}",
                          "nothing written"]
    # The ids the runbook's undo takes from the save file.
    document = json.loads(saved)
    assert [row["id"] for row in document["hidden"]] == s["hide"]
    assert [row["id"] for row in document["kept_as_manual"]] == [s["kept_link"]]


# --- the no-item rulings ----------------------------------------------------------
#
# `mark_no_item` writes one column, `votes.no_item_reason`, and each test below holds it to
# one property of the apply's: only that column, only on the votes the rulings name; never a
# vote that has an active link or already carries a mark; guarded on the old values; held to
# the count it is given; the rows saved first, to a file never written over; a dry run and a
# second run write nothing; and a database without migration 053 is refused. Plan
# `birmingham-vote-links-stop-the-damage`, M7.

MINUTES_TEXT = "Councilmember Smith moved that the minutes of the previous meeting be approved." + TALLY

RULED_SQL = (
    "SELECT ruled.vote_id, v.id AS found, v.no_item_reason, "
    "(m.municipality_id = %s AND v.minutes_reader IS NULL) AS the_citys, "
    "EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active) AS linked "
    "FROM unnest(%s::int[]) AS ruled(vote_id) LEFT JOIN votes v ON v.id = ruled.vote_id "
    "LEFT JOIN meetings m ON m.id = v.meeting_id"
)
SAVE_VOTES_SQL = "SELECT * FROM votes WHERE id = ANY(%s) ORDER BY id FOR UPDATE"
MARK_SQL = (
    "UPDATE votes v SET no_item_reason = ruled.reason "
    "FROM unnest(%s::int[], %s::text[]) AS ruled(vote_id, reason) "
    "WHERE v.id = ruled.vote_id AND v.no_item_reason IS NULL AND v.minutes_reader IS NULL "
    "AND EXISTS (SELECT 1 FROM meetings m WHERE m.id = v.meeting_id AND m.municipality_id = %s) "
    "AND NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active)"
)
NO_ITEM_COLUMN = ("refused: this database has no column votes.no_item_reason "
                  "(migration 053_vote_link_reasons is not applied); nothing written")
NO_SUCH_VOTE = 987654321


@pytest.fixture
def markable(city):
    """Ten ruled votes, one in each way a ruled vote can stand (four of them to mark), and
    beside them votes no ruling names."""
    s = dict(city)
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9181", date(2013, 2, 5))
        s["roll"] = _item(cur, m, "ROLL CALL", number="1")
        s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        # To mark: three votes with no link at all, and one whose only link is hidden.
        s["minutes"] = _vote(cur, m, MINUTES_TEXT)
        s["adjourn"] = _vote(cur, m, "Councilmember Smith moved that the Council adjourn." + TALLY)
        s["walk_on"] = _vote(cur, m, "Councilmember Smith moved to send a letter of condolence." + TALLY)
        s["hidden_only"] = _vote(cur, m, MINUTES_TEXT)
        s["hidden_link"] = _link(cur, s["hidden_only"], s["roll"], active=False)
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'heading' WHERE id = %s",
                    (s["hidden_link"],))
        # Left alone, each for its own reason.
        s["linked"] = _vote(cur, m, THE_LIEN)
        s["linked_link"] = _link(cur, s["linked"], s["lien"])
        s["marked"] = _vote(cur, m, MINUTES_TEXT)
        s["marked_other"] = _vote(cur, m, MINUTES_TEXT)
        cur.execute("UPDATE votes SET no_item_reason = 'procedural' WHERE id = %s", (s["marked"],))
        cur.execute("UPDATE votes SET no_item_reason = 'off_agenda' WHERE id = %s", (s["marked_other"],))
        s["reader"] = _vote(cur, m, MINUTES_TEXT, reader="some_reader")
        s["other_meeting_id"] = _meeting(cur, s["other_city_id"], "9182", date(2013, 2, 5))
        s["other_city"] = _vote(cur, s["other_meeting_id"], MINUTES_TEXT)
        # Named by no ruling.
        s["unruled"] = _vote(cur, m, MINUTES_TEXT)
        s["unruled_video"] = _vote(cur, m, None, source="video_ocr", at=250.0)
    s["to_mark"] = {s["minutes"]: "procedural", s["adjourn"]: "procedural", s["walk_on"]: "off_agenda",
                    s["hidden_only"]: "procedural"}
    s["rulings"] = [
        {"vote_id": s["minutes"], "ruling": "procedural", "reason": "the minutes"},
        {"vote_id": s["linked"], "ruling": "procedural", "reason": "has a link"},
        {"vote_id": s["walk_on"], "ruling": "off_agenda", "reason": "a letter; never on the agenda"},
        {"vote_id": s["marked"], "ruling": "procedural", "reason": "marked before"},
        {"vote_id": s["marked_other"], "ruling": "procedural", "reason": "marked otherwise before"},
        {"vote_id": s["reader"], "ruling": "off_agenda", "reason": "a reader's vote"},
        {"vote_id": s["other_city"], "ruling": "procedural", "reason": "another city's"},
        {"vote_id": NO_SUCH_VOTE, "ruling": "procedural", "reason": "no such vote"},
        {"vote_id": s["adjourn"], "ruling": "procedural", "reason": "the adjournment"},
        {"vote_id": s["hidden_only"], "ruling": "procedural", "reason": "the minutes; its link is hidden"},
    ]
    s["states"] = [
        f"vote {s['minutes']}: would mark procedural",
        f"vote {s['linked']}: has an active link, left alone",
        f"vote {s['walk_on']}: would mark off_agenda",
        f"vote {s['marked']}: already marked procedural",
        f"vote {s['marked_other']}: already marked off_agenda, ruled procedural; left alone",
        f"vote {s['reader']}: not a vote of {SLUG} without a minutes reader, left alone",
        f"vote {s['other_city']}: not a vote of {SLUG} without a minutes reader, left alone",
        f"vote {NO_SUCH_VOTE}: no such vote",
        f"vote {s['adjourn']}: would mark procedural",
        f"vote {s['hidden_only']}: would mark procedural",
    ]
    return s


def _vote_rows() -> dict:
    """Every row of `votes`, whole, by id."""
    with db_cursor() as cur:
        cur.execute("SELECT * FROM votes ORDER BY id")
        return {row["id"]: dict(row) for row in cur.fetchall()}


def _everything() -> tuple:
    return _vote_rows(), _rows(), _checksums()[2]


def _mark(s: dict, **kwargs):
    from docket.services.heading_links import mark_no_item

    return mark_no_item(SLUG, s["rulings"], **kwargs)


def _rulings_file(tmp_path, s: dict, *more: str):
    path = tmp_path / "no-item.md"
    path.write_text("\n".join([
        "# Votes ruled to have no agenda item", "", "- a list line that is not a ruling", "",
        *(f"- vote {r['vote_id']} | {r['ruling']} | {r['reason']}" for r in s["rulings"]), *more, ""]))
    return path


def _no_item_args(rulings_path, *more: str, city=SLUG) -> list[str]:
    return ["no-item", "--city", city, "--rulings", str(rulings_path), *more]


def test_read_no_item_rulings_reads_the_list_lines_that_begin_with_a_vote(markable, tmp_path):
    from docket.services.heading_links import read_no_item_rulings

    s = markable
    assert read_no_item_rulings(_rulings_file(tmp_path, s)) == s["rulings"]
    spaced = tmp_path / "spaced.md"
    spaced.write_text("prose\n- vote 7 | off_agenda | a reason, with | a bar   \n  - vote 8 | procedural | indented: prose\n")
    assert read_no_item_rulings(spaced) == [{"vote_id": 7, "ruling": "off_agenda", "reason": "a reason, with | a bar"}]


def test_the_proposed_rulings_the_listing_writes_read_as_no_item_rulings(printed, tmp_path, capsys):
    from docket.services.heading_links import read_no_item_rulings

    s = printed
    propose_path = tmp_path / "proposed.md"
    assert _script_main()(["list", "--city", SLUG, "--propose", str(propose_path)]) == 0

    rulings = read_no_item_rulings(propose_path)
    assert [(r["vote_id"], r["ruling"]) for r in rulings] == [(s["proposed"], "procedural"), (s["later"], "procedural")]
    assert rulings[0]["reason"].startswith("heading ROLL CALL; text: ")


def test_no_item_states(markable, tmp_path, capsys):
    """Each way a ruled vote can stand, as the function returns it and as the dry run prints it."""
    s = markable
    before = _everything()

    result = _mark(s)

    assert result == {
        "slug": SLUG, "outcome": "dry run", "rulings": 10, "by_reason": {"procedural": 8, "off_agenda": 2},
        "states": [{"vote_id": r["vote_id"], "ruling": r["ruling"], "state": line.split(": ", 1)[1]}
                   for r, line in zip(s["rulings"], s["states"])],
        "would_mark": 4, "marked": 0, "save_path": None}
    assert _script_main()(_no_item_args(_rulings_file(tmp_path, s))) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        "rulings=10 procedural=8 off_agenda=2", *s["states"], "would mark=4", "nothing written; --yes writes"]
    assert captured.err == "" and _everything() == before


def test_no_item_marks_only_a_vote_with_no_active_link(markable, tmp_path):
    """It writes `no_item_reason` and no other column, on the four votes to mark and no other
    row of any table: not the linked vote, not a vote that carries a mark, not a reader's or
    another city's, and not a vote no ruling names."""
    s = markable
    votes, links, items = _everything()
    save_path = tmp_path / "marked.json"

    result = _mark(s, write=True, expect=4, save_path=save_path)

    assert (result["outcome"], result["would_mark"], result["marked"], result["save_path"]) == (
        "written", 4, 4, save_path)
    # The states are as they were before the write.
    assert [x["state"] for x in result["states"]] == [line.split(": ", 1)[1] for line in s["states"]]
    after, links_after, items_after = _everything()
    assert sorted(after) == sorted(votes)
    for vote_id, reason in s["to_mark"].items():
        assert votes[vote_id]["no_item_reason"] is None
        assert after[vote_id] == {**votes[vote_id], "no_item_reason": reason}
    assert {i: row for i, row in after.items() if i not in s["to_mark"]} == {
        i: row for i, row in votes.items() if i not in s["to_mark"]}
    assert after[s["linked"]]["no_item_reason"] is None
    assert (after[s["marked"]]["no_item_reason"], after[s["marked_other"]]["no_item_reason"]) == (
        "procedural", "off_agenda")
    for key in ("reader", "other_city", "unruled", "unruled_video"):
        assert after[s[key]]["no_item_reason"] is None
    # No link and no agenda row was written: the hidden link of a marked vote stays hidden.
    assert (links_after, items_after) == (links, items)


def test_no_item_is_one_statement(markable, tmp_path, monkeypatch):
    """Decision `0026`: one targeted statement, whatever the number of votes, in the
    transaction that read how each vote stands."""
    s = markable
    made = _recording_apply(monkeypatch)

    _mark(s, write=True, expect=4, save_path=tmp_path / "marked.json")
    backends, made = set(made.backends), list(made)

    assert len(backends) == 1
    assert made[0].startswith("SELECT 1 FROM information_schema.columns ")
    assert made[-3:] == [RULED_SQL, SAVE_VOTES_SQL, MARK_SQL]
    assert all(statement.startswith("SELECT ") for statement in made[:-1])
    assert not any(word in statement.upper() for statement in made
                   for word in ("DELETE", "INSERT", "TRUNCATE", "DROP ", "ALTER "))
    assert "FOR UPDATE" not in " ".join(made[:-2])


@pytest.mark.parametrize("write", [True, False])
@pytest.mark.parametrize("expect", [3, 5, 0, 10])
def test_no_item_refuses_on_a_count_it_did_not_expect(markable, tmp_path, write, expect):
    s = markable
    before = _everything()
    save_path = tmp_path / "marked.json"

    result = _mark(s, write=write, expect=expect, save_path=save_path)

    assert (result["outcome"], result["would_mark"], result["marked"], result["save_path"]) == (
        "not as expected", 4, 0, None)
    assert _everything() == before and list(tmp_path.iterdir()) == []


def test_the_script_refuses_a_number_of_votes_it_was_not_told_to_expect(markable, tmp_path, capsys):
    s = markable
    before = _everything()
    rulings_path, save_path = _rulings_file(tmp_path, s), tmp_path / "marked.json"

    for more in (["--yes"], []):
        assert _script_main()(_no_item_args(rulings_path, "--expect", "5", "--save", str(save_path), *more)) == 3
        captured = capsys.readouterr()
        assert captured.out.splitlines() == [
            "rulings=10 procedural=8 off_agenda=2", *s["states"], "would mark=4 expected=5"]
        assert captured.err.splitlines() == ["refused: the count is not the one expected; nothing written"]
    assert _everything() == before and not save_path.exists()


VOTE_CHANGES = {
    "given an active link": (
        "minutes", """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                                     match_confidence, provisional)
                      VALUES (%(vote)s, %(item)s, 'explicit', 'text_similarity', 0.75, FALSE)"""),
    "its hidden link brought back": (
        "hidden_only", "UPDATE vote_agenda_items SET is_active = TRUE WHERE vote_id = %(vote)s"),
    "marked with the same reason": ("adjourn", "UPDATE votes SET no_item_reason = 'procedural' WHERE id = %(vote)s"),
    "marked with another reason": ("adjourn", "UPDATE votes SET no_item_reason = 'off_agenda' WHERE id = %(vote)s"),
    "given a minutes reader": ("walk_on", "UPDATE votes SET minutes_reader = 'some_reader' WHERE id = %(vote)s"),
    "moved to another city": ("walk_on", "UPDATE votes SET meeting_id = %(elsewhere)s WHERE id = %(vote)s"),
    "deleted": ("minutes", "DELETE FROM votes WHERE id = %(vote)s"),
}


@pytest.mark.parametrize("change", sorted(VOTE_CHANGES))
def test_no_item_rolls_back_when_a_vote_changed_under_it(markable, tmp_path, monkeypatch, change):
    """A vote changed by a second connection between the read of how it stands and the
    statement: the statement does not reach it, its row count is short, and nothing is kept."""
    from docket.services.heading_links import Refused

    s = markable
    save_path = tmp_path / "marked.json"
    target, statement = VOTE_CHANGES[change]
    changed: list = []

    def before(made):
        if made == SAVE_VOTES_SQL:
            _elsewhere(statement, {"vote": s[target], "item": s["lien"], "elsewhere": s["other_meeting_id"]})
            changed.append(_everything())

    _recording_apply(monkeypatch, before)

    with pytest.raises(Refused) as refused:
        _mark(s, write=True, expect=4, save_path=save_path)

    assert str(refused.value) == "refused: 3 rows would change where 4 were to be marked; rolled back"
    # Nothing of the run is left: every row is as the other writer left it.
    assert len(changed) == 1 and _everything() == changed[0]
    assert list(tmp_path.iterdir()) == []


def test_the_script_says_the_marks_were_rolled_back_and_exits_3(markable, tmp_path, monkeypatch, capsys):
    s = markable
    rulings_path, save_path = _rulings_file(tmp_path, s), tmp_path / "marked.json"
    changed: list = []

    def before(made):
        if made == SAVE_VOTES_SQL:
            _elsewhere(VOTE_CHANGES["given an active link"][1], {"vote": s["minutes"], "item": s["lien"]})
            changed.append(_everything())

    _recording_apply(monkeypatch, before)

    assert _script_main()(_no_item_args(rulings_path, "--expect", "4", "--save", str(save_path), "--yes")) == 3

    captured = capsys.readouterr()
    assert captured.err.splitlines() == ["refused: 3 rows would change where 4 were to be marked; rolled back"]
    assert captured.out == ""
    assert _everything() == changed[0] and not save_path.exists()


def test_the_votes_are_locked_from_the_save_to_the_end(markable, tmp_path, monkeypatch):
    """Between the read that is saved and the statement no other writer can change a vote to
    mark, and none can link it: a new link's reference to its vote waits on the lock."""
    s = markable
    before_rows = _vote_rows()
    save_path = tmp_path / "marked.json"
    tried: list[str] = []
    link = """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                             match_confidence, provisional)
              VALUES (%s, %s, 'explicit', 'text_similarity', 0.75, FALSE)"""

    def before(made):
        if made == MARK_SQL:
            for statement, params in (("UPDATE votes SET yeas = yeas WHERE id = %s", (s["minutes"],)),
                                      (link, (s["adjourn"], s["lien"]))):
                try:
                    _elsewhere(statement, params)
                    tried.append("written")
                except psycopg2.errors.LockNotAvailable:
                    tried.append("locked")
            # A vote that is not to be marked is not locked.
            _elsewhere("UPDATE votes SET yeas = yeas WHERE id = %s", (s["unruled"],))
            _elsewhere("UPDATE votes SET yeas = yeas WHERE id = %s", (s["linked"],))

    _recording_apply(monkeypatch, before)

    assert _mark(s, write=True, expect=4, save_path=save_path)["outcome"] == "written"

    assert tried == ["locked", "locked"]
    assert json.loads(save_path.read_text())["marked"] == [_as_json(before_rows[i]) for i in sorted(s["to_mark"])]


def test_no_item_saves_the_rows_first_and_refuses_a_save_file_that_exists(markable, tmp_path, monkeypatch, capsys):
    s = markable
    before_rows = _vote_rows()
    save_path = tmp_path / "marked.json"
    expected = {"slug": SLUG, "marked": [_as_json(before_rows[i]) for i in sorted(s["to_mark"])]}
    seen: list = []

    def before(statement):
        if statement.startswith("UPDATE"):
            # The file is whole on disk before a row is written, and the rows are then
            # still as they were.
            seen.append((json.loads(save_path.read_text()), _vote_rows() == before_rows))

    _recording_apply(monkeypatch, before)

    assert _mark(s, write=True, expect=4, save_path=save_path)["save_path"] == save_path

    assert seen == [(expected, True)]
    assert json.loads(save_path.read_text()) == expected
    # Whole rows, every column of the table, each still unmarked.
    assert set(expected["marked"][0]) == set(before_rows[s["minutes"]])
    assert all(row["no_item_reason"] is None for row in expected["marked"])
    monkeypatch.undo()

    # A file that exists is never written over, whatever it holds, and nothing is written.
    with db_cursor() as cur:
        cur.execute("UPDATE votes SET no_item_reason = NULL WHERE id = ANY(%s)", (sorted(s["to_mark"]),))
    again = _everything()
    assert again[0] == before_rows
    mine = tmp_path / "mine.json"
    mine.write_text("mine")
    with pytest.raises(FileExistsError, match="exists and is not written over"):
        _mark(s, write=True, expect=4, save_path=mine)
    assert mine.read_text() == "mine" and _everything() == again
    with pytest.raises(FileExistsError):
        _mark(s, write=True, expect=4, save_path=save_path)
    assert json.loads(save_path.read_text()) == expected and _everything() == again

    capsys.readouterr()
    rulings_path = _rulings_file(tmp_path, s)
    assert _script_main()(_no_item_args(rulings_path, "--expect", "4", "--save", str(mine), "--yes")) == 2
    captured = capsys.readouterr()
    assert captured.err.splitlines() == [f"{mine} exists and is not written over; name a save file that does not exist"]
    assert captured.out == "" and mine.read_text() == "mine" and _everything() == again


def test_the_no_item_save_file_undoes_the_marks(markable, tmp_path):
    """The undo statement of the plan's Idempotence and Recovery, with the ids the save file
    holds: every vote is again what it was."""
    s = markable
    before = _everything()
    save_path = tmp_path / "marked.json"
    _mark(s, write=True, expect=4, save_path=save_path)
    document = json.loads(save_path.read_text())
    assert [row["id"] for row in document["marked"]] == sorted(s["to_mark"])

    with db_cursor() as cur:
        cur.execute("UPDATE votes SET no_item_reason = NULL WHERE id = ANY(%s)",
                    ([row["id"] for row in document["marked"]],))
        assert cur.rowcount == 4

    assert _everything() == before


def test_a_no_item_dry_run_writes_nothing(markable, tmp_path, monkeypatch, capsys):
    s = markable
    before = _everything()
    save_path = tmp_path / "marked.json"
    made = _recording_apply(monkeypatch)

    # Without `write`, which is the default, whatever else is given.
    result = _mark(s, expect=4, save_path=save_path)
    made = list(made)

    assert (result["outcome"], result["would_mark"], result["marked"], result["save_path"]) == ("dry run", 4, 0, None)
    assert made[0] == "SET TRANSACTION READ ONLY"
    assert made[1].startswith("SELECT 1 FROM information_schema.columns ")
    assert made[-1] == RULED_SQL and all(statement.startswith("SELECT ") for statement in made[1:])
    assert not any("FOR UPDATE" in statement for statement in made)
    assert _everything() == before and list(tmp_path.iterdir()) == []
    monkeypatch.undo()

    # The script without --yes, with the figure and the save file, and in a session that may
    # not write.
    rulings_path = _rulings_file(tmp_path, s)
    line = _no_item_args(rulings_path, "--expect", "4", "--save", str(save_path))
    capsys.readouterr()
    assert _script_main()(line) == 0
    assert capsys.readouterr().out.splitlines() == [
        "rulings=10 procedural=8 off_agenda=2", *s["states"], "would mark=4 expected=4",
        "nothing written; --yes writes"]
    assert _everything() == before and not save_path.exists()
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    assert _script_main()(line) == 0
    assert capsys.readouterr().out.splitlines()[-1] == "nothing written; --yes writes"
    # There the writing form is refused by the database, before the save file is made.
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        _script_main()([*line, "--yes"])
    monkeypatch.delenv("PGOPTIONS")
    assert _everything() == before and not save_path.exists()


@pytest.mark.parametrize("error", [RuntimeError, KeyboardInterrupt])
def test_an_error_after_the_no_item_save_file_was_made_takes_it_away(markable, tmp_path, monkeypatch, error):
    s = markable
    before_rows = _everything()
    save_path = tmp_path / "marked.json"
    seen: list[bool] = []

    def before(statement):
        if statement == MARK_SQL:
            seen.append(save_path.exists())
            raise error("stopped")

    _recording_apply(monkeypatch, before)

    with pytest.raises(error):
        _mark(s, write=True, expect=4, save_path=save_path)

    assert seen == [True]
    assert _everything() == before_rows and list(tmp_path.iterdir()) == []


def test_a_second_no_item_run_has_nothing_to_do(markable, tmp_path, monkeypatch, capsys):
    s = markable
    rulings_path, save_path = _rulings_file(tmp_path, s), tmp_path / "marked.json"
    line = _no_item_args(rulings_path, "--expect", "4", "--save", str(save_path), "--yes")
    assert _script_main()(line) == 0
    assert capsys.readouterr().out.splitlines() == [
        "rulings=10 procedural=8 off_agenda=2", *s["states"], "would mark=4 expected=4",
        f"marked=4 saved={save_path}"]
    after, saved = _everything(), save_path.read_text()
    made = _recording_apply(monkeypatch)

    # The same line again: the save file it names now exists, and is not looked at.
    assert _script_main()(line) == 0
    made = list(made)

    second = [state.replace("would mark", "already marked") for state in s["states"]]
    assert sum(1 for a, b in zip(second, s["states"]) if a != b) == 4
    assert capsys.readouterr().out.splitlines() == ["rulings=10 procedural=8 off_agenda=2", *second, "nothing to do"]
    assert all(statement.startswith("SELECT ") for statement in made)
    assert not any("FOR UPDATE" in statement for statement in made)
    assert _everything() == after and save_path.read_text() == saved
    monkeypatch.undo()

    # With another save file, with another figure, and without --yes: the same, and no file.
    other = tmp_path / "second.json"
    for more in (["--yes"], []):
        assert _script_main()(_no_item_args(rulings_path, "--expect", "77", "--save", str(other), *more)) == 0
        assert capsys.readouterr().out.splitlines()[-1] == "nothing to do"
    result = _mark(s, write=True, expect=4, save_path=other)
    assert (result["outcome"], result["would_mark"], result["marked"], result["save_path"]) == (
        "nothing to do", 0, 0, None)
    assert _everything() == after
    assert sorted(path.name for path in tmp_path.iterdir()) == ["marked.json", "no-item.md"]


def test_no_item_refuses_a_database_without_the_reason_column(markable, tmp_path, capsys):
    """Migration 053 adds `votes.no_item_reason`; without it the command says so, in a dry run
    too, and writes nothing, the save file included."""
    from docket.migrations import runner
    from docket.services.heading_links import Refused

    s = markable
    rulings_path, save_path = _rulings_file(tmp_path, s), tmp_path / "marked.json"
    with db() as conn:
        runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
        runner.rollback_migration(conn, 55)
        runner.rollback_migration(conn, 53)
    try:
        # A column of that name in another table is not the column asked for.
        with db_cursor() as cur:
            cur.execute("CREATE TABLE m7_another_table (no_item_reason TEXT)")
        before = _everything()
        assert "no_item_reason" not in before[0][s["minutes"]]
        for write in (True, False):
            with pytest.raises(Refused) as refused:
                _mark(s, write=write, expect=4, save_path=save_path)
            assert str(refused.value) == NO_ITEM_COLUMN
        capsys.readouterr()
        for more in (["--yes"], []):
            assert _script_main()(_no_item_args(rulings_path, "--expect", "4", "--save", str(save_path), *more)) == 3
            captured = capsys.readouterr()
            assert captured.err.splitlines() == [NO_ITEM_COLUMN] and captured.out == ""
        assert _everything() == before and not save_path.exists()
    finally:
        with db_cursor() as cur:
            cur.execute("DROP TABLE IF EXISTS m7_another_table")
        with db() as conn:
            runner.apply_migrations(conn)
    # The migration back, no vote is marked, and six of the ten would be.
    assert _mark(s)["would_mark"] == 6


def test_rulings_that_do_not_parse_are_refused(markable, tmp_path, monkeypatch, capsys):
    from docket.services import heading_links

    s = markable
    before = _everything()
    rulings_path, save_path = _rulings_file(tmp_path, s), tmp_path / "marked.json"

    with pytest.raises(ValueError, match="no_such_city"):
        heading_links.mark_no_item("no_such_city", s["rulings"])
    assert _script_main()(_no_item_args(rulings_path, city="no_such_city")) == 1
    captured = capsys.readouterr()
    assert captured.err.splitlines() == ["no municipality with slug 'no_such_city'"] and captured.out == ""
    # A writing run is given its count and its save file.
    for missing in ({"expect": 4}, {"save_path": save_path}, {}):
        with pytest.raises(ValueError, match="a writing run needs"):
            _mark(s, write=True, **missing)

    # A rulings file that does not parse, or is not there, and a writing run without its
    # count or its save file, stop the script before the database is read.
    def unread(*args, **kwargs):
        raise AssertionError("the database was read")

    monkeypatch.setattr(heading_links, "mark_no_item", unread)
    files = {
        "word.md": ("- vote 5 | procedura | not one of the two reasons\n", "line 1 is not a ruling"),
        "keep.md": ("prose\n- vote 5 item 6 | keep | a ruling of the other file\n", "line 2 is not a ruling"),
        "bare.md": ("- vote 5 | procedural | \n", "line 1 is not a ruling"),
        "letters.md": ("- vote five | procedural | not a number\n", "line 1 is not a ruling"),
        "twice.md": ("- vote 5 | procedural | once\n\n- vote 5 | off_agenda | twice\n",
                     "line 3 rules again on vote 5, ruled on at line 1"),
    }
    for name, (text, says) in files.items():
        path = tmp_path / name
        path.write_text(text)
        with pytest.raises(ValueError, match=says):
            heading_links.read_no_item_rulings(path)
        for more in ([], ["--expect", "1", "--save", str(save_path), "--yes"]):
            assert _script_main()(_no_item_args(path, *more)) == 2
            captured = capsys.readouterr()
            assert says in captured.err and str(path) in captured.err and captured.out == ""
    assert _script_main()(_no_item_args(tmp_path / "absent.md")) == 2
    captured = capsys.readouterr()
    assert "absent.md" in captured.err and captured.out == ""
    for more in (["--yes"], ["--yes", "--expect", "4"], ["--yes", "--save", str(save_path)]):
        assert _script_main()(_no_item_args(rulings_path, *more)) == 2
        captured = capsys.readouterr()
        assert captured.err.splitlines() == ["no-item --yes needs --expect N and --save FILE"]
        assert captured.out == ""
    assert _everything() == before and not save_path.exists()


# --- the check ----------------------------------------------------------------------
#
# `check_vote_links` writes nothing and puts every vote of the city in exactly one state.

CHECK_KEYS = {"slug", "migrated", "votes", "linked", "no_item", "no_item_by_reason", "source_missing",
              "waiting", "to_heading", "linked_and_no_item", "active_with_reason", "ok", "by_year"}
SNAPSHOT_SQL = "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
NOT_MIGRATED_LINE = ("migration 053_vote_link_reasons is not applied: "
                     "no vote can be marked and no link can carry a reason")


def _check(**kwargs) -> dict:
    from docket.services.heading_links import check_vote_links

    return check_vote_links(SLUG, **kwargs)


def _reason(cur, vote_id: int, reason: str) -> None:
    cur.execute("UPDATE votes SET no_item_reason = %s WHERE id = %s", (reason, vote_id))


@pytest.fixture
def stated(city):
    """Votes in each of the four states over three meetings (2012, 2013 and one with no
    date), with no fault among them, beside another city's votes."""
    s = dict(city)
    with db_cursor() as cur:
        a = s["a"] = _meeting(cur, s["city_id"], "9191", date(2012, 4, 3))
        b = s["b"] = _meeting(cur, s["city_id"], "9192", date(2013, 4, 2))
        c = s["c"] = _meeting(cur, s["city_id"], None, None)
        s["roll"] = _item(cur, a, "ROLL CALL")
        s["lien"] = _item(cur, a, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
        s["later_lien"] = _item(cur, c, "ITEM 6.\nAn Ordinance rezoning certain property", number="8")
        # Meeting a, which has agenda rows. Linked: by one link; by two; by a manual link to a
        # heading (no fault); a video vote; a reader's vote.
        s["one"] = _vote(cur, a)
        s["one_link"] = _link(cur, s["one"], s["lien"])
        two = _vote(cur, a)
        _link(cur, two, s["lien"], kind="consent_named", method="consent_block_named")
        _link(cur, two, s["roll"], manual=True)
        _link(cur, _vote(cur, a, None, source="video_ocr", at=10.0), s["lien"], method="timestamp")
        _link(cur, _vote(cur, a, reader="some_reader"), s["lien"])
        # No item: one of each reason, the second with a link hidden as a heading (no fault).
        _reason(cur, _vote(cur, a), "procedural")
        s["off"] = _vote(cur, a)
        _reason(cur, s["off"], "off_agenda")
        s["hidden_link"] = _link(cur, s["off"], s["roll"], active=False)
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'heading' WHERE id = %s",
                    (s["hidden_link"],))
        # Waiting: no link; only a hidden link; a video vote.
        s["waiting"] = _vote(cur, a)
        _link(cur, _vote(cur, a), s["lien"], active=False)
        _vote(cur, a, None, source="video_ocr", at=20.0)
        # Meeting b, which has no agenda row. Source missing: two votes. No item: a marked
        # vote, since the mark is asked first. Linked: a vote linked to a row of meeting a.
        _vote(cur, b)
        _vote(cur, b, None, source="video_ocr", at=30.0)
        _reason(cur, _vote(cur, b), "procedural")
        _link(cur, _vote(cur, b), s["lien"])
        # Meeting c, with no date and one agenda row: two waiting votes.
        _vote(cur, c)
        _vote(cur, c, None, source="video_ocr", at=40.0)
        # Another city: a vote of each state and each of the three faults, none of them counted.
        other = _meeting(cur, s["other_city_id"], "9193", date(2012, 4, 3))
        faulty = _vote(cur, other)
        _reason(cur, faulty, "off_agenda")
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = 'reread' WHERE id = %s",
                    (_link(cur, faulty, _item(cur, other, "ROLL CALL")),))
        _reason(cur, _vote(cur, other), "procedural")
        _vote(cur, other)
        _vote(cur, _meeting(cur, s["other_city_id"], "9194", date(2014, 1, 7)))
    s["result"] = {
        "slug": SLUG, "migrated": True, "votes": 15, "linked": 5, "no_item": 3,
        "no_item_by_reason": {"procedural": 2, "off_agenda": 1}, "source_missing": 2, "waiting": 5,
        "to_heading": 0, "linked_and_no_item": 0, "active_with_reason": 0, "ok": True, "by_year": None}
    s["lines"] = [
        f"city={SLUG} votes=15", "linked=5 (33.3%)", "no item=3 (procedural=2, off_agenda=1)", "source missing=2",
        "waiting=5", "an active link to a heading=0", "an active link and a no-item reason=0",
        "an active link that carries a reason=0", "check: ok"]
    s["years"] = [
        {"year": 2012, "votes": 9, "linked": 4, "no_item": 2, "source_missing": 0, "waiting": 3},
        {"year": 2013, "votes": 4, "linked": 1, "no_item": 1, "source_missing": 2, "waiting": 0},
        {"year": None, "votes": 2, "linked": 0, "no_item": 0, "source_missing": 0, "waiting": 2},
    ]
    return s


def test_every_vote_is_in_one_state(stated, capsys):
    """A linked vote, a marked vote, a vote in a meeting with no agenda row, a waiting vote, and
    a marked vote in a meeting with no agenda row, which is `no item`: each vote of the city
    is in the first state that fits and the four add up to the votes."""
    s = stated
    with db_cursor() as cur:
        _vote(cur, s["c"])
    s["result"]["votes"] += 1
    s["result"]["waiting"] += 1
    before = _checksums()

    result = _check()

    assert set(result) == CHECK_KEYS and result == s["result"]
    assert result["linked"] + result["no_item"] + result["source_missing"] + result["waiting"] == result["votes"] == 16
    assert _script_main()(["check", "--city", SLUG]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        f"city={SLUG} votes=16", "linked=5 (31.2%)", *s["lines"][2:4], "waiting=6", *s["lines"][5:]]
    assert captured.err == "" and _checksums() == before


def test_check_by_year_adds_a_line_for_each_year_of_a_meeting(stated, capsys):
    s = stated

    result = _check(by_year=True)

    assert result == {**s["result"], "by_year": s["years"]}
    for key in ("votes", "linked", "no_item", "source_missing", "waiting"):
        assert sum(year[key] for year in result["by_year"]) == result[key]
    assert _script_main()(["check", "--city", SLUG, "--by-year"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        *s["lines"][:5],
        "2012: votes=9 linked=4 no item=2 source missing=0 waiting=3",
        "2013: votes=4 linked=1 no item=1 source missing=2 waiting=0",
        "(no date): votes=2 linked=0 no item=0 source missing=0 waiting=2",
        *s["lines"][5:]]


def test_check_of_a_city_with_no_vote_and_of_an_unknown_city(city, capsys):
    assert _script_main()(["check", "--city", SLUG, "--by-year"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        f"city={SLUG} votes=0", "linked=0 (0.0%)", "no item=0 (procedural=0, off_agenda=0)", "source missing=0",
        "waiting=0", "an active link to a heading=0", "an active link and a no-item reason=0",
        "an active link that carries a reason=0", "check: ok"]

    from docket.services.heading_links import check_vote_links

    with pytest.raises(ValueError, match="no_such_city"):
        check_vote_links("no_such_city")
    assert _script_main()(["check", "--city", "no_such_city"]) == 1
    captured = capsys.readouterr()
    assert captured.err.splitlines() == ["no municipality with slug 'no_such_city'"] and captured.out == ""


def _a_link_to_a_heading(cur, s: dict) -> None:
    _link(cur, s["waiting"], s["roll"])


def _a_marked_vote_with_an_active_link(cur, s: dict) -> None:
    _reason(cur, s["one"], "off_agenda")


def _an_active_link_that_carries_a_reason(cur, s: dict) -> None:
    # As the undo sentence of docs/runbooks/birmingham-vote-numbers.md, step 6, leaves a link
    # that was hidden after this plan: active again by one statement, its reason still on it.
    cur.execute("UPDATE vote_agenda_items SET is_active = FALSE, deactivated_reason = 'number_ruling' WHERE id = %s",
                (s["one_link"],))
    cur.execute("UPDATE vote_agenda_items SET is_active = TRUE WHERE id = %s", (s["one_link"],))


FAULTS = {
    "to_heading": (_a_link_to_a_heading, 5, {"linked": 6, "waiting": 4}),
    "linked_and_no_item": (_a_marked_vote_with_an_active_link, 6, {}),
    "active_with_reason": (_an_active_link_that_carries_a_reason, 7, {}),
}


@pytest.mark.parametrize("fault", sorted(FAULTS))
def test_check_fails_on_each_fault(stated, capsys, fault):
    """Each fault alone makes the last line `check: FAILED` and the exit status 4. A manual
    link to a heading, a hidden link that carries its reason and a hidden link of a marked
    vote, all of which the fixture holds, are no fault."""
    s = stated
    assert _script_main()(["check", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == s["lines"]
    seed, line, moved = FAULTS[fault]
    with db_cursor() as cur:
        seed(cur, s)

    result = _check()

    assert result == {**s["result"], **moved, fault: 1, "ok": False}
    assert _script_main()(["check", "--city", SLUG]) == 4
    captured = capsys.readouterr()
    expected = list(s["lines"])
    if moved:
        expected[1], expected[4] = "linked=6 (40.0%)", "waiting=4"
    expected[line] = expected[line][:-1] + "1"
    expected[-1] = "check: FAILED"
    assert captured.out.splitlines() == expected and captured.err == ""


def test_check_counts_the_links_the_listing_names(hideable, tmp_path):
    """The first fault is the listing's links, neither more nor fewer: not the manual link to
    a heading, the hidden one, another city's, or a link to a row with a marker."""
    s = hideable
    assert len(_listing()["links"]) == 6

    result = _check()

    assert (result["to_heading"], result["ok"]) == (6, False)
    _apply_hide(s, tmp_path / "saved.json", write=True)
    assert _listing()["links"] == []
    after = _check()
    assert (after["to_heading"], after["linked_and_no_item"], after["active_with_reason"], after["ok"]) == (
        0, 0, 0, True)


def test_check_reads_in_one_transaction_declared_read_only(stated, monkeypatch, capsys):
    s = stated
    before = _checksums()
    made = _recording_apply(monkeypatch)

    assert _check(by_year=True)["by_year"] == s["years"]
    backends, made = set(made.backends), list(made)

    assert len(backends) == 1
    assert made[0] == SNAPSHOT_SQL
    assert len(made) > 5 and all(statement.startswith("SELECT ") for statement in made[1:])
    assert not any("TEMP" in statement.upper() or " INTO " in statement.upper() or "FOR UPDATE" in statement
                   for statement in made)
    assert _checksums() == before
    monkeypatch.undo()

    # A statement that writes is refused inside its transaction.
    for write_at in (1, 3, 5):
        made = _recording(monkeypatch, write_at=write_at)
        with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
            _check()
        assert len(made) == write_at
        monkeypatch.undo()
    assert _checksums() == before

    # And the script runs in a session that is read-only by default, where a write is refused.
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        with db_cursor() as cur:
            cur.execute("UPDATE votes SET yeas = yeas")
    capsys.readouterr()
    assert _script_main()(["check", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == s["lines"]


def test_check_reads_one_snapshot(stated, monkeypatch):
    """A vote another session commits while the check runs is in every figure or in none: the
    states still add up to the votes, where two statements at two moments would not."""
    s = stated
    added: list[str] = []

    def before(statement):
        if statement.startswith("SELECT s.year"):
            _elsewhere(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, confidence, needs_review)
                   VALUES (%s, 'minutes_text', 'passed', 2, 0, 0, 'high', FALSE)""", (s["a"],))
            added.append(statement)

    _recording_apply(monkeypatch, before)

    assert _check() == s["result"]

    assert len(added) == 1
    monkeypatch.undo()
    assert _check() == {**s["result"], "votes": 16, "waiting": 6}


def test_check_on_a_database_without_migration_053(stated, monkeypatch, capsys):
    """Before the deploy: no vote can be marked and no link can carry a reason, so the check
    says those figures are not available, reads neither column, and goes by the links to a
    heading alone."""
    from docket.migrations import runner

    s = stated
    with db_cursor() as cur:
        _a_link_to_a_heading(cur, s)
    with db() as conn:
        runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
        runner.rollback_migration(conn, 55)
        runner.rollback_migration(conn, 53)
    try:
        made = _recording_apply(monkeypatch)
        result = _check(by_year=True)
        made = list(made)
        monkeypatch.undo()

        # The three marked votes are, without the column, a waiting vote, a waiting vote with
        # a hidden link, and a vote of a meeting with no agenda row.
        assert result == {
            "slug": SLUG, "migrated": False, "votes": 15, "linked": 6, "no_item": None, "no_item_by_reason": None,
            "source_missing": 3, "waiting": 6, "to_heading": 1, "linked_and_no_item": None,
            "active_with_reason": None, "ok": False,
            "by_year": [
                {"year": 2012, "votes": 9, "linked": 5, "no_item": None, "source_missing": 0, "waiting": 4},
                {"year": 2013, "votes": 4, "linked": 1, "no_item": None, "source_missing": 3, "waiting": 0},
                {"year": None, "votes": 2, "linked": 0, "no_item": None, "source_missing": 0, "waiting": 2},
            ]}
        assert made[0] == SNAPSHOT_SQL
        assert not any(column in statement for statement in made[3:]
                       for column in ("deactivated_reason", "no_item_reason", "vote_role"))
        capsys.readouterr()
        assert _script_main()(["check", "--city", SLUG, "--by-year"]) == 4
        captured = capsys.readouterr()
        assert captured.out.splitlines() == [
            f"city={SLUG} votes=15", "linked=6 (40.0%)", "no item=not available", "source missing=3", "waiting=6",
            "2012: votes=9 linked=5 no item=not available source missing=0 waiting=4",
            "2013: votes=4 linked=1 no item=not available source missing=3 waiting=0",
            "(no date): votes=2 linked=0 no item=not available source missing=0 waiting=2",
            "an active link to a heading=1", "an active link and a no-item reason=not available",
            "an active link that carries a reason=not available", NOT_MIGRATED_LINE, "check: FAILED"]
        assert captured.err == ""

        # With no link to a heading the check is ok, and still says what it could not read.
        with db_cursor() as cur:
            cur.execute("UPDATE vote_agenda_items SET is_active = FALSE WHERE vote_id = %s", (s["waiting"],))
        assert _script_main()(["check", "--city", SLUG]) == 0
        assert capsys.readouterr().out.splitlines() == [
            f"city={SLUG} votes=15", "linked=5 (33.3%)", "no item=not available", "source missing=3", "waiting=7",
            "an active link to a heading=0", "an active link and a no-item reason=not available",
            "an active link that carries a reason=not available", NOT_MIGRATED_LINE, "check: ok"]
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
    assert _check()["migrated"] is True


@pytest.mark.parametrize("table, column", [("votes", "no_item_reason"), ("vote_agenda_items", "deactivated_reason")])
def test_check_reads_neither_column_when_one_of_the_two_is_missing(stated, table, column):
    """The two columns come from one migration; a database with one and not the other is read
    as one without it."""
    from docket.migrations import runner

    s = stated
    with db_cursor() as cur:
        cur.execute(f"ALTER TABLE {table} DROP COLUMN {column}")
    try:
        result = _check()
        assert (result["migrated"], result["votes"], result["no_item"], result["active_with_reason"]) == (
            False, 15, None, None)
        assert result["linked"] + result["source_missing"] + result["waiting"] == 15
    finally:
        with db() as conn:
            runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
            runner.rollback_migration(conn, 55)
            runner.rollback_migration(conn, 53)
        with db() as conn:
            runner.apply_migrations(conn)
    assert _check()["migrated"] is True and s["result"]["migrated"] is True


# --- the runbook's order ------------------------------------------------------------


def _hideable_rulings(tmp_path, s: dict):
    """The no-item rulings on the fixture `hideable`: the vote whose text names only the roll
    call, and the vote the daily matching would otherwise file under the lien item."""
    path = tmp_path / "no-item.md"
    path.write_text(f"- vote {s['none']} | procedural | the roll call\n"
                    f"- vote {s['text']} | off_agenda | ruled so for the test\n")
    return path


def _check_lines(*, linked: int, pct: str, no_item: str, waiting: int, to_heading: int, last: str) -> list[str]:
    return [f"city={SLUG} votes=9", f"linked={linked} ({pct}%)", f"no item={no_item}", "source missing=0",
            f"waiting={waiting}", f"an active link to a heading={to_heading}",
            "an active link and a no-item reason=0", "an active link that carries a reason=0", f"check: {last}"]


def test_check_is_ok_after_the_apply_and_the_matcher(hideable, tmp_path, capsys):
    """The runbook's order on what a production meeting holds: check, list, apply, no-item, the
    matcher, check."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = hideable
    main = _script_main()
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    rulings_path, marked_path = _hideable_rulings(tmp_path, s), tmp_path / "marked.json"

    # The state before: nine votes, every one with an active link but the one whose link is
    # hidden, and the six listed links a fault.
    assert main(["check", "--city", SLUG]) == 4
    assert capsys.readouterr().out.splitlines() == _check_lines(
        linked=8, pct="88.9", no_item="0 (procedural=0, off_agenda=0)", waiting=1, to_heading=6, last="FAILED")

    assert main(["list", "--city", SLUG, "--keep", str(keep_path)]) == 0
    assert capsys.readouterr().out.splitlines()[0].endswith(" to hide=5 to keep=1")
    assert main(_apply_args(s, keep_path, save_path, "--yes")) == 0
    capsys.readouterr()
    # A vote that still has an active link cannot be marked; after the hide these two have none.
    assert main(_no_item_args(rulings_path)) == 0
    assert capsys.readouterr().out.splitlines() == [
        "rulings=2 procedural=1 off_agenda=1", f"vote {s['none']}: would mark procedural",
        f"vote {s['text']}: would mark off_agenda", "would mark=2", "nothing written; --yes writes"]
    assert main(_no_item_args(rulings_path, "--expect", "2", "--save", str(marked_path), "--yes")) == 0
    assert capsys.readouterr().out.splitlines()[-1] == f"marked=2 saved={marked_path}"
    after = _rows()

    match_votes_for_meeting(s["meeting_id"])

    # The matcher links neither marked vote: not the one it would file under the lien item.
    assert _rows() == after
    assert main(["check", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == _check_lines(
        linked=4, pct="44.4", no_item="2 (procedural=1, off_agenda=1)", waiting=3, to_heading=0, last="ok")


def test_a_vote_with_a_link_to_a_heading_is_not_marked_before_the_hide(hideable, tmp_path, capsys):
    """The order matters: before the apply the two votes still hold their links to the heading,
    and a vote cannot be both linked and marked."""
    s = hideable
    before = _everything()

    assert _script_main()(_no_item_args(_hideable_rulings(tmp_path, s), "--expect", "2",
                                        "--save", str(tmp_path / "marked.json"), "--yes")) == 0

    assert capsys.readouterr().out.splitlines() == [
        "rulings=2 procedural=1 off_agenda=1", f"vote {s['none']}: has an active link, left alone",
        f"vote {s['text']}: has an active link, left alone", "nothing to do"]
    assert _everything() == before and not (tmp_path / "marked.json").exists()


def test_the_runbooks_lines_resumed(hideable, tmp_path, capsys):
    """The same order, stopped after the apply and taken up again from the listing: `list
    --keep` names no link, `apply` has nothing to do, and the remaining steps print their
    lines; then each write command typed once more has nothing to do."""
    import re

    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = hideable
    main = _script_main()
    keep_path, save_path = _keep_file(tmp_path, s), tmp_path / "saved.json"
    rulings_path, marked_path = _hideable_rulings(tmp_path, s), tmp_path / "marked.json"
    apply_line = _apply_args(s, keep_path, save_path, "--yes")
    assert main(["list", "--city", SLUG, "--keep", str(keep_path), "--top", "40"]) == 0
    assert main(apply_line) == 0
    capsys.readouterr()
    hidden, saved = _everything(), save_path.read_text()
    not_listed = f"ruling for a link not listed: vote {s['kept']} item {s['nominations']}"

    # Taken up again.
    assert main(["list", "--city", SLUG, "--keep", str(keep_path), "--top", "40"]) == 0
    listed = capsys.readouterr().out.splitlines()
    assert listed[0].endswith(" links to a heading=0 (one-to-one=0, consent=0, video=0, other=0) votes=0 "
                              "headings=0 meetings=0 to hide=0 to keep=0")
    assert listed[-2:] == [not_listed, "nothing written"]
    assert main(apply_line) == 0
    assert capsys.readouterr().out.splitlines() == [not_listed, "nothing to do"]
    assert _everything() == hidden and save_path.read_text() == saved

    assert main(_no_item_args(rulings_path)) == 0
    dry = capsys.readouterr().out.splitlines()
    figure = re.fullmatch(r"would mark=(\d+)", dry[-2])
    assert figure is not None and figure.group(1) == "2" and dry[-1] == "nothing written; --yes writes"
    no_item_line = _no_item_args(rulings_path, "--expect", figure.group(1), "--save", str(marked_path))
    assert main(no_item_line) == 0
    assert capsys.readouterr().out.splitlines()[-2:] == ["would mark=2 expected=2", "nothing written; --yes writes"]
    assert _everything() == hidden and not marked_path.exists()
    assert main([*no_item_line, "--yes"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "rulings=2 procedural=1 off_agenda=1", f"vote {s['none']}: would mark procedural",
        f"vote {s['text']}: would mark off_agenda", "would mark=2 expected=2", f"marked=2 saved={marked_path}"]
    marked = _everything()
    # The id list the runbook's undo takes from the save file.
    assert [row["id"] for row in json.loads(marked_path.read_text())["marked"]] == sorted([s["none"], s["text"]])

    assert main([*no_item_line, "--yes"]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "rulings=2 procedural=1 off_agenda=1", f"vote {s['none']}: already marked procedural",
        f"vote {s['text']}: already marked off_agenda", "nothing to do"]
    assert main(apply_line) == 0
    assert capsys.readouterr().out.splitlines() == [not_listed, "nothing to do"]
    assert _everything() == marked

    assert main(["check", "--city", SLUG]) == 0
    checked = capsys.readouterr().out.splitlines()
    match_votes_for_meeting(s["meeting_id"])
    assert _everything() == marked
    assert main(["check", "--city", SLUG]) == 0
    assert capsys.readouterr().out.splitlines() == checked == _check_lines(
        linked=4, pct="44.4", no_item="2 (procedural=1, off_agenda=1)", waiting=3, to_heading=0, last="ok")


# --- the runbook's own lines, and the committed rulings files ---------------------------
#
# `docs/runbooks/birmingham-heading-links.md` is what the operator types from. The test below
# takes every line of it that runs the script, from the file, and runs each in the runbook's
# order with the runbook's flags, so a line the runbook gains or changes is a line a test
# runs or a test that fails. Plan `birmingham-vote-links-stop-the-damage`, M8.

REPO = Path(__file__).resolve().parents[2]
RUNBOOK = REPO / "docs/runbooks/birmingham-heading-links.md"
KEPT_FILE = "docs/runbooks/birmingham-heading-links-kept.md"
NO_ITEM_FILE = "docs/runbooks/birmingham-votes-no-item.md"
RUNBOOK_COMMAND = "    venv/bin/python scripts/hide_heading_links.py "
READ_ONLY = "-c default_transaction_read_only=on"

CHECK_LINE = ["check", "--city", "birmingham", "--by-year"]
APPLY_LINE = ["apply", "--city", "birmingham", "--keep", KEPT_FILE, "--expect-hide", "<N>", "--expect-keep", "<K>",
              "--save", "$RUN/heading-links-saved.json"]
NO_ITEM_LINE = ["no-item", "--city", "birmingham", "--rulings", NO_ITEM_FILE]
NO_ITEM_HELD = [*NO_ITEM_LINE, "--expect", "<M>", "--save", "$RUN/votes-no-item-saved.json"]
RUNBOOK_LINES = [
    CHECK_LINE,                                    # step 1, before the deploy
    CHECK_LINE,                                    # step 2, after it
    ["list", "--city", "birmingham", "--keep", KEPT_FILE, "--top", "40", "--out", "$RUN/heading-links.jsonl",
     "--propose", "$RUN/heading-links-proposed.md"],          # step 3
    APPLY_LINE, [*APPLY_LINE, "--yes"],            # step 4
    NO_ITEM_LINE, NO_ITEM_HELD, [*NO_ITEM_HELD, "--yes"],     # step 5
    CHECK_LINE,                                    # step 6
    CHECK_LINE,                                    # step 7
]


def _runbook_lines() -> list[list[str]]:
    """Every line of the runbook that runs the script, in the file's order, split as a shell splits it."""
    import shlex

    return [shlex.split(line[len(RUNBOOK_COMMAND):]) for line in RUNBOOK.read_text().splitlines()
            if line.startswith(RUNBOOK_COMMAND)]


def test_the_committed_rulings_files_read_as_rulings():
    """The two files the runbook's lines name are read by the script's own readers, and every
    list line of theirs that begins with a vote is a ruling."""
    from docket.services.heading_links import read_no_item_rulings
    from docket.services.vote_number_recovery import read_rulings

    for name, read, words in ((KEPT_FILE, read_rulings, {"keep", "deactivate"}),
                              (NO_ITEM_FILE, read_no_item_rulings, {"procedural", "off_agenda"})):
        text = (REPO / name).read_text()
        rulings = read(REPO / name)
        assert len(rulings) == sum(1 for line in text.splitlines() if line.startswith("- vote ")), name
        assert {ruling["ruling"] for ruling in rulings} <= words, name
        assert all(ruling["reason"] for ruling in rulings), name


def test_the_runbooks_command_lines_run_as_written(hideable, tmp_path, capsys, monkeypatch):
    """The runbook's lines, read from the runbook: in a session that may not write for every
    line but the two that end `--yes`, each prints what the runbook tells the operator to
    expect, and each writing line typed a second time has nothing to do."""
    import re

    from docket.analysis.vote_matcher import match_votes_for_meeting

    s = hideable
    main = _script_main()
    lines = _runbook_lines()
    assert lines == RUNBOOK_LINES
    keep_path, rulings_path = _keep_file(tmp_path, s), _hideable_rulings(tmp_path, s)
    figures: dict[str, str] = {}

    def argv(tokens: list[str]) -> list[str]:
        """A line of the runbook with the test's city, files, directory and figures in place of its own."""
        swaps = {"birmingham": SLUG, KEPT_FILE: str(keep_path), NO_ITEM_FILE: str(rulings_path), **figures}
        swapped = [swaps.get(token, token.replace("$RUN", str(tmp_path))) for token in tokens]
        assert not any("<" in token or "$" in token for token in swapped), swapped
        return swapped

    def run(tokens: list[str]) -> tuple[int, list[str]]:
        """One line in the session the runbook gives it: `PGOPTIONS` unset for a line that ends `--yes`."""
        if tokens[-1] == "--yes":
            monkeypatch.delenv("PGOPTIONS")
        status = main(argv(tokens))
        monkeypatch.setenv("PGOPTIONS", READ_ONLY)
        return status, capsys.readouterr().out.splitlines()

    monkeypatch.setenv("PGOPTIONS", READ_ONLY)
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        with db_cursor() as cur:
            cur.execute("UPDATE votes SET yeas = yeas")
    before = _everything()
    start, after_deploy, listing, apply_dry, apply_yes, no_item_dry, no_item_held, no_item_yes, check, next_day = lines

    # Steps 1 and 2: the check fails on the six listed links, by year as well.
    for line in (start, after_deploy):
        status, out = run(line)
        assert status == 4 and out[0] == f"city={SLUG} votes=9" and out[-1] == "check: FAILED"
        assert out[5] == "2012: votes=9 linked=8 no item=0 source missing=0 waiting=1"
        assert out[6] == "an active link to a heading=6"

    # Step 3: the two figures, the file of every link and the file of proposals.
    status, out = run(listing)
    found = re.search(r" to hide=(\d+) to keep=(\d+)$", out[0])
    assert status == 0 and found is not None and found.groups() == ("5", "1") and out[-1] == "nothing written"
    assert any(line.startswith("after the hide, the daily matching would file: ") for line in out)
    saved_links = [json.loads(line) for line in (tmp_path / "heading-links.jsonl").read_text().splitlines()]
    assert len(saved_links) == 6 and sum(1 for link in saved_links if link["kept"]) == 1
    assert (tmp_path / "heading-links-proposed.md").exists()
    figures.update({"<N>": found.group(1), "<K>": found.group(2)})

    # Step 4: the dry run, the writing run, and the writing run again.
    save_path = tmp_path / "heading-links-saved.json"
    assert run(apply_dry) == (0, ["to hide=5 expected=5", "to keep=1 expected=1", "nothing written; --yes writes"])
    assert _everything() == before and not save_path.exists()
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):      # the writing line with PGOPTIONS still set
        main(argv(apply_yes))
    capsys.readouterr()
    assert _everything() == before and not save_path.exists()
    assert run(apply_yes) == (0, ["to hide=5 expected=5", "to keep=1 expected=1",
                                  f"hidden=5 kept as manual=1 saved={save_path}"])
    hidden, saved = _everything(), save_path.read_text()
    not_listed = f"ruling for a link not listed: vote {s['kept']} item {s['nominations']}"
    assert run(apply_yes) == (0, [not_listed, "nothing to do"])
    assert _everything() == hidden and save_path.read_text() == saved

    # Step 5: the dry run that gives the figure, the dry run held to it, the writing run, and again.
    marked_path = tmp_path / "votes-no-item-saved.json"
    status, out = run(no_item_dry)
    figure = re.fullmatch(r"would mark=(\d+)", out[-2])
    assert status == 0 and figure is not None and figure.group(1) == "2" and out[-1] == "nothing written; --yes writes"
    figures["<M>"] = figure.group(1)
    status, out = run(no_item_held)
    assert status == 0 and out[-2:] == ["would mark=2 expected=2", "nothing written; --yes writes"]
    assert _everything() == hidden and not marked_path.exists()
    with pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
        main(argv(no_item_yes))
    capsys.readouterr()
    assert _everything() == hidden and not marked_path.exists()
    status, out = run(no_item_yes)
    assert status == 0 and out[-2:] == ["would mark=2 expected=2", f"marked=2 saved={marked_path}"]
    marked = _everything()
    status, out = run(no_item_yes)
    assert status == 0 and out[1:] == [f"vote {s['none']}: already marked procedural",
                                       f"vote {s['text']}: already marked off_agenda", "nothing to do"]
    assert _everything() == marked

    # Steps 6 and 7: the check is ok, and still ok after the matcher's next run.
    status, checked = run(check)
    assert status == 0 and checked[-4:] == [
        "an active link to a heading=0", "an active link and a no-item reason=0",
        "an active link that carries a reason=0", "check: ok"]
    assert checked[1:3] == ["linked=4 (44.4%)", "no item=2 (procedural=1, off_agenda=1)"]
    monkeypatch.delenv("PGOPTIONS")
    match_votes_for_meeting(s["meeting_id"])
    assert run(next_day) == (0, checked)


# --- the text tiers are off for a meeting before 2024 (plan birmingham-vote-links-stop-the-damage, M9) ---

THE_HOSPITAL = (
    "the chair recognized the staff of Zebulon Quartermaine Hospital and the matter carried." + TALLY
)
WOULD_FILE = "after the hide, the daily matching would file: "


def _text_tier_meeting(cur, city_id: int, clip: str, on: date) -> dict:
    """A clip held on `on` with three votes, each linked one-to-one to `ROLL CALL`: one whose
    words are the lien item's title, one that shares a name with the hospital item, and one
    whose number the amending item cites."""
    s = {"meeting_id": _meeting(cur, city_id, clip, on)}
    m = s["meeting_id"]
    s["roll"] = _item(cur, m, "ROLL CALL", number="1")
    s["lien"] = _item(cur, m, "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", number="7")
    s["hospital"] = _item(cur, m, "ITEM 6.\nA Resolution honoring Zebulon Quartermaine Hospital", number="8")
    s["amended"] = _item(cur, m, "ITEM 9.\nA Resolution amending Resolution No. 1777-12", number="9")
    s["words"] = _vote(cur, m, THE_LIEN)
    s["facts"] = _vote(cur, m, THE_HOSPITAL)
    s["number"] = _vote(cur, m, ONLY_THE_HEADING, number="1777-12")
    for key in ("words", "facts", "number"):
        _link(cur, s[key], s["roll"])
    return s


def _methods(s: dict) -> dict:
    by_vote = _by_vote(_listing())
    return {key: (by_vote[s[key]]["next_match"] or {}).get("method") for key in ("words", "facts", "number")}


def _filed_after_the_hide(s: dict) -> dict:
    """The links to the heading hidden by hand and the matcher run: each vote's active links."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    votes = [s[key] for key in ("words", "facts", "number")]
    with db_cursor() as cur:
        cur.execute(
            "UPDATE vote_agenda_items SET is_active = FALSE, deactivated_reason = 'heading' "
            "WHERE vote_id = ANY(%s)", (votes,))
    match_votes_for_meeting(s["meeting_id"])
    with db_cursor() as cur:
        cur.execute("SELECT vote_id, match_method FROM vote_agenda_items WHERE vote_id = ANY(%s) AND is_active",
                    (votes,))
        filed = {row["vote_id"]: row["match_method"] for row in cur.fetchall()}
    return {key: filed.get(s[key]) for key in ("words", "facts", "number")}


def test_the_listing_says_the_text_tiers_file_no_vote_of_a_meeting_before_2024(city, capsys):
    """For a meeting held before 2024-01-01 the daily matching asks the number tier and nothing
    after it, and the listing's line says so: the votes the shared facts and the title's words
    would have filed are counted under `none`. The matcher, the links hidden, does what the
    listing said."""
    with db_cursor() as cur:
        s = _text_tier_meeting(cur, city["city_id"], "9195", date(2023, 12, 31))

    assert _methods(s) == {"words": None, "facts": None, "number": "resolution_number"}
    assert _script_main()(["list", "--city", SLUG]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line for line in out if line.startswith(WOULD_FILE)] == [
        WOULD_FILE + "none=2, resolution_number=1, item_number=0, structured_fact=0, text_similarity=0, "
        "consent block=0, has another active link=0"]
    assert _filed_after_the_hide(s) == {"words": None, "facts": None, "number": "resolution_number"}


def test_the_listing_says_the_text_tiers_file_a_vote_of_a_meeting_of_2024(city, capsys):
    """The same votes and rows in a meeting of 2024-01-01 are foretold, and filed, as before."""
    with db_cursor() as cur:
        s = _text_tier_meeting(cur, city["city_id"], "9196", date(2024, 1, 1))

    as_before = {"words": "text_similarity", "facts": "structured_fact", "number": "resolution_number"}
    assert _methods(s) == as_before
    assert _script_main()(["list", "--city", SLUG]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line for line in out if line.startswith(WOULD_FILE)] == [
        WOULD_FILE + "none=0, resolution_number=1, item_number=0, structured_fact=1, text_similarity=1, "
        "consent block=0, has another active link=0"]
    assert _filed_after_the_hide(s) == as_before


# --- the number tier is paused for a city before 2024 (plan birmingham-item-text-2008-2023, M1) ---


def _pause_this_city(monkeypatch) -> None:
    """The pause names Birmingham; these rows are under a city of the test's own, so the set
    the matcher reads is given that city's slug. The attribute must exist to be replaced."""
    from docket.analysis import vote_matcher

    assert "birmingham" in vote_matcher.NUMBER_TIER_PAUSED_CITIES
    monkeypatch.setattr(vote_matcher, "NUMBER_TIER_PAUSED_CITIES", frozenset({SLUG}))


def test_the_listing_says_the_number_tier_files_no_vote_of_a_paused_citys_meeting_before_2024(
        city, capsys, monkeypatch):
    """For a meeting before 2024-01-01 of a city the pause names, the daily matching does not ask
    the number tier, and the listing, which gives the matcher's one owner of the tier order the
    city's slug, says so: the `next_match` of a vote only the number names is None. The
    matcher, the links hidden, does what the listing said."""
    _pause_this_city(monkeypatch)
    with db_cursor() as cur:
        s = _text_tier_meeting(cur, city["city_id"], "9197", date(2023, 12, 31))

    assert _by_vote(_listing())[s["number"]]["next_match"] is None
    assert _methods(s) == {"words": None, "facts": None, "number": None}
    assert _script_main()(["list", "--city", SLUG]) == 0
    out = capsys.readouterr().out.splitlines()
    assert [line for line in out if line.startswith(WOULD_FILE)] == [
        WOULD_FILE + "none=3, resolution_number=0, item_number=0, structured_fact=0, text_similarity=0, "
        "consent block=0, has another active link=0"]
    assert _filed_after_the_hide(s) == {"words": None, "facts": None, "number": None}


def test_the_listing_says_the_number_tier_files_a_vote_of_a_paused_citys_meeting_of_2024(
        city, capsys, monkeypatch):
    """The same votes and rows in a meeting of 2024-01-01 of the paused city are foretold, and
    filed, as before; and so is the meeting before 2024 of a city the pause does not name."""
    _pause_this_city(monkeypatch)
    with db_cursor() as cur:
        s = _text_tier_meeting(cur, city["city_id"], "9198", date(2024, 1, 1))
        other = _text_tier_meeting(cur, city["other_city_id"], "9199", date(2023, 12, 31))

    as_before = {"words": "text_similarity", "facts": "structured_fact", "number": "resolution_number"}
    assert _methods(s) == as_before
    assert _filed_after_the_hide(s) == as_before
    assert _filed_after_the_hide(other) == {"words": None, "facts": None, "number": "resolution_number"}
