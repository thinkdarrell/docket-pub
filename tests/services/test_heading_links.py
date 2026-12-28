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
    matcher's tiers give each once that link is hidden."""
    s = dict(city)
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9131", date(2012, 5, 1))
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
            _member(cur, city["city_id"], "Cal Crane", start=date(2012, 6, 1))
            _member(cur, city["city_id"], "Dee Drake", end=date(2012, 4, 30))
            _member(cur, city["city_id"], "Eve Ellis", start=date(2012, 5, 15), end=date(2012, 5, 15))
            _member(cur, city["other_city_id"], "Finn Foster")
            m = _meeting(cur, city["city_id"], "9133", date(2012, 5, 15))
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
    of another kind)."""
    s = dict(city)
    minutes_text = "Councilmember Smith moved that the minutes of the previous meeting be approved." + TALLY
    with db_cursor() as cur:
        m = s["meeting_id"] = _meeting(cur, s["city_id"], "9141", date(2012, 9, 4))
        n = s["later_meeting_id"] = _meeting(cur, s["city_id"], "9142", date(2012, 9, 11))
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
        "| votes=6 meetings=2 | 2012-09-04..2012-09-11 | procedural?",
        "2 OLD AND NEW BUSINESS | one-to-one=2 (text_similarity=2) consent=0 video=0 "
        "| votes=2 meetings=1 | 2012-09-04..2012-09-04",
        "1 ADDENDUM #. | one-to-one=0 consent=0 video=0 other=1 | votes=1 meetings=1 | 2012-09-11..2012-09-11",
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
    assert [obj["meeting_date"] for obj in objects] == ["2012-09-04"] * 7 + ["2012-09-11"] * 2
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
    # The vote whose text names the lien item is filed under it by the daily matching.
    new = [row for i, row in rows.items() if i not in after]
    assert [(row["vote_id"], row["agenda_item_id"], row["match_method"], row["is_active"]) for row in new] == [
        (s["text"], s["lien"], "text_similarity", True)]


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
        m = _meeting(cur, city["city_id"], "9171", date(2012, 12, 4))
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
    # The kept vote is one the matcher will not take up.
    assert plain[-2] == ("after the hide, the daily matching would file: none=2, resolution_number=0, "
                         "item_number=0, structured_fact=0, text_similarity=1, consent block=0, "
                         "has another active link=0")
    assert with_keep[-3] == plain[-2].replace("none=2", "none=1").replace(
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
