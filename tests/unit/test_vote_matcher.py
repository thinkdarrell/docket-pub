"""Tests for the new vote matcher pipeline."""

import datetime

import pytest
import psycopg2.extras

from docket.db import db
from docket.analysis.vote_matcher import _classify_vote, _upsert_link


@pytest.fixture
def sample_vote_and_item():
    """Create a vote and agenda item, yield their IDs, clean up after.

    The item has a description: a row with no leading marker and no description
    is a heading, which the matcher links nothing to.

    Performs an idempotent sweep of TEST_FIXTURE rows on entry so a previously
    failed run cannot leave stale data in the dev DB. ON DELETE CASCADE on the
    meetings → votes/agenda_items chain handles transitive cleanup.
    """
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM meetings WHERE title = 'TEST_FIXTURE' AND meeting_date = '2099-01-01'"
            )
        conn.commit()

    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO meetings (municipality_id, title, meeting_date, meeting_type)
                   SELECT id, 'TEST_FIXTURE', '2099-01-01', 'council'
                   FROM municipalities ORDER BY id LIMIT 1
                   RETURNING id""",
            )
            mid = cur.fetchone()["id"]
            cur.execute(
                """INSERT INTO agenda_items (meeting_id, title, description, item_number, is_consent)
                   VALUES (%s, 'Test Resolution', 'A test resolution.', '1', FALSE) RETURNING id""",
                (mid,),
            )
            aid = cur.fetchone()["id"]
            cur.execute(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                       confidence, needs_review)
                   VALUES (%s, 'minutes_text', 'passed', 5, 0, 0, 'high', FALSE)
                   RETURNING id""",
                (mid,),
            )
            vid = cur.fetchone()["id"]
        conn.commit()

    yield {"vote_id": vid, "agenda_item_id": aid, "meeting_id": mid}

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM vote_agenda_items WHERE vote_id = %s", (vid,))
            cur.execute("DELETE FROM member_votes WHERE vote_id = %s", (vid,))
            cur.execute("DELETE FROM votes WHERE id = %s", (vid,))
            cur.execute("DELETE FROM agenda_items WHERE id = %s", (aid,))
            cur.execute("DELETE FROM meetings WHERE id = %s", (mid,))
        conn.commit()


def test_upsert_link_inserts_when_absent(sample_vote_and_item):
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _upsert_link(
                cur,
                vote_id=sample_vote_and_item["vote_id"],
                agenda_item_id=sample_vote_and_item["agenda_item_id"],
                association_type="explicit",
                match_method="resolution_number",
                match_confidence=0.9,
                excerpt_context="snippet",
                provisional=False,
            )
            cur.execute(
                "SELECT * FROM vote_agenda_items WHERE vote_id = %s",
                (sample_vote_and_item["vote_id"],),
            )
            row = cur.fetchone()
        conn.commit()
    assert row["association_type"] == "explicit"
    assert row["match_method"] == "resolution_number"
    assert row["match_confidence"] == pytest.approx(0.9)
    assert row["provisional"] is False


def test_upsert_link_updates_on_conflict(sample_vote_and_item):
    """Re-running with different values updates the existing row, doesn't insert a duplicate."""
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            _upsert_link(cur, vote_id=sample_vote_and_item["vote_id"],
                         agenda_item_id=sample_vote_and_item["agenda_item_id"],
                         association_type="explicit", match_method="resolution_number",
                         match_confidence=0.9, excerpt_context="A", provisional=False)
            _upsert_link(cur, vote_id=sample_vote_and_item["vote_id"],
                         agenda_item_id=sample_vote_and_item["agenda_item_id"],
                         association_type="explicit", match_method="text_similarity",
                         match_confidence=0.6, excerpt_context="B", provisional=False)
            cur.execute(
                "SELECT match_method, match_confidence, excerpt_context FROM vote_agenda_items WHERE vote_id = %s",
                (sample_vote_and_item["vote_id"],),
            )
            row = cur.fetchone()
            cur.execute(
                "SELECT COUNT(*) AS c FROM vote_agenda_items WHERE vote_id = %s",
                (sample_vote_and_item["vote_id"],),
            )
            count = cur.fetchone()["c"]
        conn.commit()
    assert count == 1
    assert row["match_method"] == "text_similarity"
    assert row["match_confidence"] == pytest.approx(0.6)


def test_upsert_link_respects_manual_shield(sample_vote_and_item):
    """If is_manual=True, the upsert must not modify the row."""
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO vote_agenda_items
                    (vote_id, agenda_item_id, association_type, match_method,
                     match_confidence, provisional, is_manual, is_active)
                   VALUES (%s, %s, 'explicit', 'manual_correction', 1.0, FALSE, TRUE, TRUE)""",
                (sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]),
            )
            _upsert_link(cur, vote_id=sample_vote_and_item["vote_id"],
                         agenda_item_id=sample_vote_and_item["agenda_item_id"],
                         association_type="consent_implicit", match_method="consent_block_default",
                         match_confidence=0.8, excerpt_context=None, provisional=True)
            cur.execute(
                "SELECT match_method, match_confidence, is_manual FROM vote_agenda_items WHERE vote_id = %s",
                (sample_vote_and_item["vote_id"],),
            )
            row = cur.fetchone()
        conn.commit()
    assert row["is_manual"] is True
    assert row["match_method"] == "manual_correction"
    assert row["match_confidence"] == pytest.approx(1.0)


def test_upsert_link_db_shield_blocks_update_when_app_check_bypassed(sample_vote_and_item):
    """Belt-and-suspenders: if the app pre-check is ever skipped (race, refactor,
    direct caller), the DB-level WHERE on the UPDATE branch must still protect
    is_manual rows. Exercises the SQL directly to prove the WHERE clause works
    even without _upsert_link's pre-check.
    """
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO vote_agenda_items
                    (vote_id, agenda_item_id, association_type, match_method,
                     match_confidence, provisional, is_manual, is_active)
                   VALUES (%s, %s, 'explicit', 'manual_correction', 1.0, FALSE, TRUE, TRUE)""",
                (sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]),
            )
            cur.execute(
                """INSERT INTO vote_agenda_items
                    (vote_id, agenda_item_id, association_type, match_method,
                     match_confidence, excerpt_context, provisional)
                   VALUES (%s, %s, 'consent_implicit', 'consent_block_default',
                           0.8, NULL, TRUE)
                   ON CONFLICT (vote_id, agenda_item_id) DO UPDATE
                     SET association_type = EXCLUDED.association_type,
                         match_method = EXCLUDED.match_method,
                         match_confidence = EXCLUDED.match_confidence,
                         excerpt_context = EXCLUDED.excerpt_context,
                         updated_at = NOW()
                     WHERE vote_agenda_items.is_manual = FALSE""",
                (sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]),
            )
            cur.execute(
                "SELECT match_method, match_confidence FROM vote_agenda_items WHERE vote_id = %s",
                (sample_vote_and_item["vote_id"],),
            )
            row = cur.fetchone()
        conn.commit()
    assert row["match_method"] == "manual_correction"
    assert row["match_confidence"] == pytest.approx(1.0)


def test_classify_vote_substantive_when_no_phrase():
    vote = {"raw_text": "A standalone resolution. The resolution was read by the City Clerk.",
            "match_context": "A standalone resolution."}
    assert _classify_vote(vote) == "substantive"


def test_classify_vote_consent_when_phrase_in_raw_text():
    vote = {
        "raw_text": "...the resolutions and ordinances introduced as consent agenda matters were read by the City Clerk...",
        "match_context": "trailing only",
    }
    assert _classify_vote(vote) == "consent_block"


def test_classify_vote_consent_when_phrase_only_in_match_context():
    """Falls back to match_context for legacy votes with empty raw_text."""
    vote = {
        "raw_text": None,
        "match_context": "items on consent agenda matters were read by the City Clerk",
    }
    assert _classify_vote(vote) == "consent_block"


def test_classify_vote_substantive_when_both_empty():
    vote = {"raw_text": None, "match_context": None}
    assert _classify_vote(vote) == "substantive"


def test_match_substantive_inserts_explicit_link_with_resolution_match(sample_vote_and_item):
    """A substantive vote with a resolution number that appears in the agenda title
    should produce an 'explicit' link with method='resolution_number' and confidence=0.9."""
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            # Set up: agenda item title contains resolution 1854-25, vote has that resolution number
            cur.execute(
                "UPDATE agenda_items SET title = 'Resolution 1854-25 Test' WHERE id = %s",
                (sample_vote_and_item["agenda_item_id"],),
            )
            cur.execute(
                "UPDATE votes SET resolution_number = '1854-25', match_context = 'context' WHERE id = %s",
                (sample_vote_and_item["vote_id"],),
            )
        conn.commit()

    from docket.analysis.vote_matcher import match_votes_for_meeting
    match_votes_for_meeting(sample_vote_and_item["meeting_id"])

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM vote_agenda_items WHERE vote_id = %s",
            (sample_vote_and_item["vote_id"],),
        )
        row = cur.fetchone()

    assert row is not None
    assert row["association_type"] == "explicit"
    assert row["match_method"] == "resolution_number"
    assert row["match_confidence"] == pytest.approx(0.9)
    assert row["provisional"] is False


def test_match_votes_for_meeting_is_idempotent(sample_vote_and_item):
    """Re-running match_votes_for_meeting must not duplicate links or re-match
    rows that already have an active link. The LEFT JOIN ON vai.is_active in
    both substantive and timestamp matchers is the skip predicate."""
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "UPDATE agenda_items SET title = 'Resolution 1854-25 Test' WHERE id = %s",
                (sample_vote_and_item["agenda_item_id"],),
            )
            cur.execute(
                "UPDATE votes SET resolution_number = '1854-25', match_context = 'context' WHERE id = %s",
                (sample_vote_and_item["vote_id"],),
            )
        conn.commit()

    from docket.analysis.vote_matcher import match_votes_for_meeting
    first = match_votes_for_meeting(sample_vote_and_item["meeting_id"])
    second = match_votes_for_meeting(sample_vote_and_item["meeting_id"])

    assert first["substantive_matched"] == 1
    assert second["substantive_matched"] == 0  # nothing to do; vote already has an active link

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM vote_agenda_items WHERE vote_id = %s",
            (sample_vote_and_item["vote_id"],),
        )
        count = cur.fetchone()["c"]
    assert count == 1, "Re-run must not insert a duplicate link"


def test_match_votes_by_timestamp_writes_explicit_link(sample_vote_and_item):
    """Video OCR votes with a timestamp matched to an agenda item with a
    video_timestamp_seconds value should land in vote_agenda_items as
    association_type='explicit', match_method='timestamp', provisional=False."""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE agenda_items SET video_timestamp_seconds = 100.0 WHERE id = %s",
                (sample_vote_and_item["agenda_item_id"],),
            )
            cur.execute(
                """UPDATE votes SET source = 'video_ocr', video_timestamp = 130.0
                   WHERE id = %s""",
                (sample_vote_and_item["vote_id"],),
            )
        conn.commit()

    from docket.analysis.vote_matcher import match_votes_for_meeting
    result = match_votes_for_meeting(sample_vote_and_item["meeting_id"])
    assert result["timestamp_matched"] == 1

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT association_type, match_method, provisional FROM vote_agenda_items WHERE vote_id = %s",
            (sample_vote_and_item["vote_id"],),
        )
        row = cur.fetchone()
    assert row["association_type"] == "explicit"
    assert row["match_method"] == "timestamp"
    assert row["provisional"] is False


def test_match_substantive_skips_consent_block_votes(sample_vote_and_item):
    """A vote whose raw_text contains a consent-block phrase must NOT be linked
    by _match_substantive — it's left for the consent-block matcher (Task 2.6)."""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE agenda_items SET title = 'Resolution 1854-25 Test' WHERE id = %s",
                (sample_vote_and_item["agenda_item_id"],),
            )
            cur.execute(
                """UPDATE votes
                   SET resolution_number = '1854-25',
                       match_context = 'context',
                       raw_text = 'the resolutions and ordinances introduced as consent agenda matters were read by the City Clerk'
                   WHERE id = %s""",
                (sample_vote_and_item["vote_id"],),
            )
        conn.commit()

    from docket.analysis.vote_matcher import match_votes_for_meeting
    result = match_votes_for_meeting(sample_vote_and_item["meeting_id"])

    # Substantive matcher correctly skipped this; consent stub returns 0 (Task 2.6 will handle)
    assert result["substantive_matched"] == 0

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS c FROM vote_agenda_items WHERE vote_id = %s",
            (sample_vote_and_item["vote_id"],),
        )
        count = cur.fetchone()["c"]
    assert count == 0, "Consent-classified vote must not be linked by substantive matcher"


def test_match_votes_for_meeting_ignores_inactive_ghost_links(sample_vote_and_item):
    """A pair whose link exists and is hidden (an is_active=FALSE 'ghost') is skipped and not
    counted (plan `birmingham-vote-links-stop-the-damage`, M3).

    The vote has no active link, so the matcher takes it up (the LEFT JOIN ... AND
    vai.is_active skip predicate excludes ghost rows by design), and the number tier names
    the item of the hidden link. `_upsert_link` writes nothing to that pair: the row keeps
    the association type, method and confidence it was seeded with, stays hidden, and the
    run reports no match. Before M3 the row was rewritten in place by the ON CONFLICT DO
    UPDATE (still hidden) and the run counted it."""
    # First, create an inactive ghost link
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO vote_agenda_items
                    (vote_id, agenda_item_id, association_type, match_method,
                     match_confidence, provisional, is_manual, is_active)
                   VALUES (%s, %s, 'consent_implicit', 'consent_block_default',
                           0.8, FALSE, FALSE, FALSE)""",
                (sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]),
            )
            cur.execute(
                "UPDATE agenda_items SET title = 'Resolution 1854-25 Test' WHERE id = %s",
                (sample_vote_and_item["agenda_item_id"],),
            )
            cur.execute(
                "UPDATE votes SET resolution_number = '1854-25', match_context = 'context' WHERE id = %s",
                (sample_vote_and_item["vote_id"],),
            )
        conn.commit()

    from docket.analysis.vote_matcher import match_votes_for_meeting
    result = match_votes_for_meeting(sample_vote_and_item["meeting_id"])

    # The hidden pair is skipped and not counted
    assert result["substantive_matched"] == 0

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT association_type, match_method, match_confidence, is_active "
            "FROM vote_agenda_items WHERE vote_id = %s",
            (sample_vote_and_item["vote_id"],),
        )
        rows = cur.fetchall()
    # One row, the hidden one, with the columns it was seeded with
    assert len(rows) == 1
    row = rows[0]
    assert row["association_type"] == "consent_implicit"
    assert row["match_method"] == "consent_block_default"
    assert row["match_confidence"] == pytest.approx(0.8)
    assert row["is_active"] is False


@pytest.fixture
def consent_block_meeting():
    """Create a meeting with one consent-block vote and three is_consent agenda items,
    each a PDF row (no marker in the title, the title again as its description).

    Idempotent setup with TEST_CONSENT title; ON DELETE CASCADE handles teardown.
    """
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM meetings WHERE title = 'TEST_CONSENT' AND meeting_date = '2099-01-02'"
            )
        conn.commit()

    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO meetings (municipality_id, title, meeting_date, meeting_type)
                   SELECT id, 'TEST_CONSENT', '2099-01-02', 'council'
                   FROM municipalities ORDER BY id LIMIT 1
                   RETURNING id""",
            )
            mid = cur.fetchone()["id"]
            ai_ids = []
            for item_num, title in [
                ("12", "A Resolution authorizing HCL Contracting paving services 9th Avenue"),
                ("13", "A Resolution authorizing OLB Enterprises liquor license"),
                ("14", "A Resolution authorizing East Side Lounge license"),
            ]:
                cur.execute(
                    """INSERT INTO agenda_items (meeting_id, title, description, item_number, is_consent)
                       VALUES (%s, %s, %s, %s, TRUE) RETURNING id""",
                    (mid, title, title, item_num),
                )
                ai_ids.append(cur.fetchone()["id"])
            cur.execute(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                       confidence, needs_review, raw_text, match_context)
                   VALUES (%s, 'minutes_text', 'passed', 5, 0, 0, 'high', FALSE, %s, %s)
                   RETURNING id""",
                (
                    mid,
                    "Some preamble mentioning HCL Contracting paving 9th Avenue. The resolutions "
                    "and ordinances introduced as consent agenda matters were read by the City Clerk.",
                    "consent agenda matters",
                ),
            )
            vid = cur.fetchone()["id"]
        conn.commit()
    yield {"meeting_id": mid, "vote_id": vid, "agenda_item_ids": ai_ids}
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM meetings WHERE id = %s", (mid,))
        conn.commit()


def test_consent_block_links_named_item_with_confidence_1(consent_block_meeting):
    """Items whose title keywords appear in the vote's raw_text get consent_named, conf=1.0."""
    from docket.analysis.vote_matcher import match_votes_for_meeting
    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT agenda_item_id, association_type, match_confidence FROM vote_agenda_items "
            "WHERE vote_id = %s ORDER BY agenda_item_id",
            (consent_block_meeting["vote_id"],),
        )
        rows = cur.fetchall()

    by_item = {r["agenda_item_id"]: r for r in rows}
    hcl_id = consent_block_meeting["agenda_item_ids"][0]
    olb_id = consent_block_meeting["agenda_item_ids"][1]

    assert by_item[hcl_id]["association_type"] == "consent_named"
    assert by_item[hcl_id]["match_confidence"] == pytest.approx(1.0)
    assert by_item[olb_id]["association_type"] == "consent_implicit"
    assert by_item[olb_id]["match_confidence"] == pytest.approx(0.8)


def test_consent_block_links_default_fill_provisional(consent_block_meeting):
    """All consent-block links start provisional=True."""
    from docket.analysis.vote_matcher import match_votes_for_meeting
    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT provisional FROM vote_agenda_items WHERE vote_id = %s",
            (consent_block_meeting["vote_id"],),
        )
        rows = cur.fetchall()

    assert len(rows) == 3
    assert all(r["provisional"] for r in rows)


def test_strict_reparse_promotes_provisional_to_official(consent_block_meeting):
    """A provisional consent_implicit link, after strict re-parse with the item in the
    enumerated list, becomes provisional=False, confidence=1.0, method=consent_enumerated."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    enumerated_text = """
    RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue
    RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license
    RESOLUTION 1856-25 A Resolution authorizing East Side Lounge license
    The resolutions and ordinances introduced as consent agenda matters were read by the
    City Clerk... Ayes: Alexander, Smitherman, Williams, O'Quinn / Nays: None
    """
    strict_reparse_meeting(consent_block_meeting["meeting_id"], minutes_text=enumerated_text)

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT provisional, match_method, match_confidence, is_active "
            "FROM vote_agenda_items WHERE vote_id = %s ORDER BY agenda_item_id",
            (consent_block_meeting["vote_id"],),
        )
        rows = cur.fetchall()
    assert all(not r["provisional"] for r in rows)
    assert all(r["match_method"] == "consent_enumerated" for r in rows)
    assert all(r["match_confidence"] == pytest.approx(1.0) for r in rows)
    assert all(r["is_active"] for r in rows)


def _add_separate_vote_for(meeting_id: int, agenda_item_id: int, source: str = "minutes_text") -> int:
    """Give an item its own substantive vote + explicit link — what the minutes
    produce when an item is pulled off the consent agenda and voted on alone."""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                       confidence, needs_review, raw_text)
                   VALUES (%s, %s, 'passed', 4, 1, 0, 'high', FALSE,
                           'The following resolution was introduced by Councilmember Williams')
                   RETURNING id""",
                (meeting_id, source),
            )
            vote_id = cur.fetchone()[0]
            cur.execute(
                """INSERT INTO vote_agenda_items
                    (vote_id, agenda_item_id, association_type, match_method,
                     match_confidence, provisional)
                   VALUES (%s, %s, 'explicit', 'manual_test', 1.0, FALSE)""",
                (vote_id, agenda_item_id),
            )
        conn.commit()
    return vote_id


def test_strict_reparse_deactivates_pulled_from_consent(consent_block_meeting):
    """An item missing from the enumerated list AND voted on separately was pulled
    from consent: its consent-block link becomes is_active=False."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])
    _add_separate_vote_for(
        consent_block_meeting["meeting_id"], consent_block_meeting["agenda_item_ids"][2]
    )

    # Enumerated list mentions only HCL and OLB. East Side Lounge is "pulled".
    enumerated_text = """
    RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue
    RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license
    The resolutions and ordinances introduced as consent agenda matters were read by the
    City Clerk... Ayes: Alexander, Smitherman, Williams / Nays: None
    """
    strict_reparse_meeting(consent_block_meeting["meeting_id"], minutes_text=enumerated_text)

    east_side_id = consent_block_meeting["agenda_item_ids"][2]
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (consent_block_meeting["vote_id"], east_side_id),
        )
        row = cur.fetchone()
    assert row["is_active"] is False


def test_strict_reparse_keeps_unresolved_item_without_separate_vote(consent_block_meeting):
    """Failing to match an item to the minutes' resolution list is not evidence it was
    pulled. With no separate vote on it, the consent link stays visible and — the
    minutes now being adopted — stops being provisional. (On the real 2/17/2026
    meeting the resolver matched 9 of 17 consent items; the other 8 had passed in
    the consent block and were being hidden.)"""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    # Enumerated list mentions only HCL and OLB; East Side Lounge goes unmatched.
    enumerated_text = """
    RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue
    RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license
    The resolutions and ordinances introduced as consent agenda matters were read by the
    City Clerk... Ayes: Alexander, Smitherman, Williams / Nays: None
    """
    result = strict_reparse_meeting(
        consent_block_meeting["meeting_id"], minutes_text=enumerated_text
    )

    east_side_id = consent_block_meeting["agenda_item_ids"][2]
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active, provisional, match_method, match_confidence "
            "FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (consent_block_meeting["vote_id"], east_side_id),
        )
        row = cur.fetchone()
    assert row["is_active"] is True
    assert row["provisional"] is False
    # Not upgraded to the enumerated-match confidence it didn't earn.
    assert row["match_method"] != "consent_enumerated"
    assert row["match_confidence"] == pytest.approx(0.8)
    assert result["deactivated"] == 0


def test_strict_reparse_ignores_video_ocr_vote_as_pull_evidence(consent_block_meeting):
    """Video OCR links a captured roll call to the nearest agenda item, so the
    consent roll call itself often lands on a consent item as an 'explicit' link.
    Only a separate vote recorded in the minutes shows an item was pulled."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])
    east_side_id = consent_block_meeting["agenda_item_ids"][2]
    _add_separate_vote_for(consent_block_meeting["meeting_id"], east_side_id, source="video_ocr")

    enumerated_text = """
    RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue
    RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license
    """
    strict_reparse_meeting(consent_block_meeting["meeting_id"], minutes_text=enumerated_text)

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (consent_block_meeting["vote_id"], east_side_id),
        )
        row = cur.fetchone()
    assert row["is_active"] is True


def test_strict_reparse_respects_is_manual(consent_block_meeting):
    """is_manual=True links must NOT be deactivated even if pulled from consent."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    east_side_id = consent_block_meeting["agenda_item_ids"][2]
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE vote_agenda_items SET is_manual = TRUE "
                "WHERE vote_id = %s AND agenda_item_id = %s",
                (consent_block_meeting["vote_id"], east_side_id),
            )
        conn.commit()

    enumerated_text = "RESOLUTION 1854-25 HCL Contracting"  # East Side missing — would normally deactivate
    strict_reparse_meeting(consent_block_meeting["meeting_id"], minutes_text=enumerated_text)

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active, is_manual FROM vote_agenda_items "
            "WHERE vote_id = %s AND agenda_item_id = %s",
            (consent_block_meeting["vote_id"], east_side_id),
        )
        row = cur.fetchone()
    assert row["is_manual"] is True
    assert row["is_active"] is True  # protected by manual shield


def test_strict_reparse_with_no_resolved_items_promotes_without_deactivating(consent_block_meeting):
    """If the enumerated text has resolutions but none resolve to is_consent agenda items
    (resolution numbers absent from titles, descriptions too short for keyword fallback),
    nothing may be deactivated — an unmatched item is not evidence of a pull. The minutes
    are adopted all the same, so the links stop being provisional but keep their original
    method and confidence."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    # Enumerated parses 1 resolution, but the number doesn't appear in any agenda title
    # and "X" is too short for the keyword fallback's ≥3-word threshold.
    # _resolve_enumerated_to_agenda_items returns an empty set.
    enumerated_text = "RESOLUTION 9999-99 X"
    result = strict_reparse_meeting(
        consent_block_meeting["meeting_id"], minutes_text=enumerated_text
    )
    assert result == {"promoted": 3, "deactivated": 0}

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active, provisional, match_method FROM vote_agenda_items WHERE vote_id = %s",
            (consent_block_meeting["vote_id"],),
        )
        rows = cur.fetchall()
    assert len(rows) == 3
    assert all(r["is_active"] for r in rows), "Empty target set must NOT mass-deactivate active links"
    assert all(not r["provisional"] for r in rows)
    assert all(r["match_method"] != "consent_enumerated" for r in rows)


def _mark_adopted(meeting_id: int) -> None:
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE meetings SET minutes_adopted_at = NOW() WHERE id = %s", (meeting_id,))
        conn.commit()


def test_match_votes_reparses_adopted_meeting_with_provisional_links(consent_block_meeting, monkeypatch):
    """Dual-trigger contract: matching an already-adopted meeting promotes its links."""
    from docket.analysis import vote_matcher as vm

    mid = consent_block_meeting["meeting_id"]
    vm.match_votes_for_meeting(mid)  # creates provisional consent links
    _mark_adopted(mid)
    calls = []
    monkeypatch.setattr(vm, "strict_reparse_meeting", lambda m: calls.append(m) or {"promoted": 0, "deactivated": 0})

    vm.match_votes_for_meeting(mid)

    assert calls == [mid]


def test_match_votes_skips_reparse_when_adopted_meeting_has_nothing_provisional(
    consent_block_meeting, monkeypatch
):
    """The matching cron revisits every meeting that has any unlinked vote, daily.
    Once an adopted meeting's links are promoted there is nothing left for a
    re-parse to do, so it must not re-download and re-parse the minutes PDF."""
    from docket.analysis import vote_matcher as vm

    mid = consent_block_meeting["meeting_id"]
    vm.match_votes_for_meeting(mid)
    _mark_adopted(mid)
    vm.strict_reparse_meeting(mid, minutes_text="RESOLUTION 9999-99 X")  # promotes all three
    calls = []
    monkeypatch.setattr(vm, "strict_reparse_meeting", lambda m: calls.append(m) or {"promoted": 0, "deactivated": 0})

    vm.match_votes_for_meeting(mid)

    assert calls == []


def test_strict_reparse_inserts_missing_enumerated_link(consent_block_meeting):
    """An enumerated item that has no existing link must be created by strict re-parse
    as consent_named/consent_enumerated/provisional=FALSE. Exercises the per-row
    insert-missing branch."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    match_votes_for_meeting(consent_block_meeting["meeting_id"])

    # Delete the OLB link so strict_reparse must re-insert it
    olb_id = consent_block_meeting["agenda_item_ids"][1]
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
                (consent_block_meeting["vote_id"], olb_id),
            )
        conn.commit()

    # OLB title has 4 significant words ("resolution authorizing OLB Enterprises liquor license"
    # → significant words 4+ chars excluding stop words = {resolution, authorizing, enterprises,
    # liquor, license}). The enumerated description must overlap on ≥3 of those for the
    # description-keyword fallback in _resolve_enumerated_to_agenda_items to find OLB.
    enumerated_text = """
    RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue
    RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license
    RESOLUTION 1856-25 A Resolution authorizing East Side Lounge license
    """
    strict_reparse_meeting(consent_block_meeting["meeting_id"], minutes_text=enumerated_text)

    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT association_type, match_method, match_confidence, provisional, is_active "
            "FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (consent_block_meeting["vote_id"], olb_id),
        )
        row = cur.fetchone()
    assert row is not None, "OLB link must have been re-inserted by strict_reparse"
    assert row["association_type"] == "consent_named"
    assert row["match_method"] == "consent_enumerated"
    assert row["match_confidence"] == pytest.approx(1.0)
    assert row["provisional"] is False
    assert row["is_active"] is True


# --- Near-cue rule (plan video-votes-land-on-the-item-voted, M2) ---------------


@pytest.fixture
def cued_meeting():
    """Insert a meeting with four cued items (63 at 2085, 3 at 2145, 64 and 65
    both at 2256), each a PDF row (no marker in the title, the title again as
    its description), under the municipality with slug 'birmingham'; yield the
    ids; delete the meeting on teardown (the cascade removes items, votes,
    and links). Sweeps any earlier TEST_CUED meeting on entry."""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM meetings WHERE title = 'TEST_CUED' AND meeting_date = '2099-01-04'"
            )
        conn.commit()

    items: dict[str, int] = {}
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO meetings (municipality_id, title, meeting_date, meeting_type)
                   SELECT id, 'TEST_CUED', '2099-01-04', 'council'
                   FROM municipalities WHERE slug = 'birmingham'
                   RETURNING id""",
            )
            mid = cur.fetchone()["id"]
            for number, cue, title in (
                ("63", 2085.0, "A Resolution authorizing the Mayor to execute a consent item"),
                ("3", 2145.0, "An Ordinance approving an interlocal agreement with Adamsville"),
                ("64", 2256.0, "A Resolution setting a public hearing November 24, 2026"),
                ("65", 2256.0, "A Resolution setting a public hearing December 1, 2026"),
            ):
                cur.execute(
                    """INSERT INTO agenda_items (meeting_id, title, description, item_number,
                                                 is_consent, video_timestamp_seconds)
                       VALUES (%s, %s, %s, %s, FALSE, %s) RETURNING id""",
                    (mid, title, title, number, cue),
                )
                items[number] = cur.fetchone()["id"]
        conn.commit()

    yield {"meeting_id": mid, "items": items, "cue_of": {v: k for k, v in items.items()}}

    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM meetings WHERE id = %s", (mid,))
        conn.commit()


def _insert_video_vote(meeting_id: int, at: float) -> int:
    """Insert a 9-0 passed video_ocr vote at second `at`; return its id."""
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                      confidence, needs_review, video_timestamp)
                   VALUES (%s, 'video_ocr', 'passed', 9, 0, 0, 'high', FALSE, %s)
                   RETURNING id""",
                (meeting_id, at),
            )
            vid = cur.fetchone()["id"]
        conn.commit()
    return vid


def _active_links(vote_id: int) -> list[dict]:
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            """SELECT vai.agenda_item_id, vai.match_method, vai.match_confidence,
                      vai.is_manual, a.video_timestamp_seconds AS cue
                 FROM vote_agenda_items vai
                 JOIN agenda_items a ON a.id = vai.agenda_item_id
                WHERE vai.vote_id = %s AND vai.is_active
                ORDER BY vai.id""",
            (vote_id,),
        )
        return [dict(r) for r in cur.fetchall()]


def _match_video_vote(meeting_id: int, at: float) -> tuple[int, dict, dict | None]:
    """Insert a video_ocr vote at `at`, run match_votes_for_meeting, and return
    (vote id, the matcher's result, the vote's one active link or None)."""
    from docket.analysis.vote_matcher import match_votes_for_meeting
    vid = _insert_video_vote(meeting_id, at)
    result = match_votes_for_meeting(meeting_id)
    links = _active_links(vid)
    assert len(links) <= 1
    return vid, result, (links[0] if links else None)


def test_video_vote_at_the_next_items_cue_second_attaches_to_the_earlier_item(cued_meeting):
    """Vote 12396 of meeting 3184: the display read at item 64's cue second
    closes item 3's roll call (issue #142)."""
    items = cued_meeting["items"]
    _vid, result, link = _match_video_vote(cued_meeting["meeting_id"], 2256.0)

    assert result["timestamp_matched"] == 1
    assert link is not None
    assert link["agenda_item_id"] == items["3"]
    assert link["match_method"] == "timestamp"
    assert link["match_confidence"] == pytest.approx(1.0)


def test_video_vote_a_few_seconds_after_a_cue_attaches_to_the_earlier_item(cued_meeting):
    from docket.analysis.vote_matcher import NEAR_CUE_S, compute_confidence
    items = cued_meeting["items"]
    _vid, _result, link = _match_video_vote(cued_meeting["meeting_id"], 2256.0 + NEAR_CUE_S / 2)

    assert link is not None
    assert link["agenda_item_id"] == items["3"]

    # The confidence is scored from the gap to item 3 (cue 2145), the item
    # the vote is attached to, not from the few seconds to the cue stepped
    # past; at NEAR_CUE_S of 15 this vote's gap to item 3 is 123 s, so 0.8.
    at = 2256.0 + NEAR_CUE_S * 0.8
    _vid2, _result2, link2 = _match_video_vote(cued_meeting["meeting_id"], at)
    assert link2 is not None
    assert link2["agenda_item_id"] == items["3"]
    assert link2["match_confidence"] == pytest.approx(compute_confidence(at - 2145.0))


def test_video_vote_well_after_a_cue_stays_with_that_cues_item(cued_meeting):
    _vid, _result, link = _match_video_vote(cued_meeting["meeting_id"], 2300.0)

    assert link is not None
    assert link["cue"] == pytest.approx(2256.0)
    assert link["agenda_item_id"] in (cued_meeting["items"]["64"], cued_meeting["items"]["65"])
    assert link["match_confidence"] == pytest.approx(1.0)


def test_video_vote_just_past_the_threshold_stays_with_that_cues_item(cued_meeting):
    from docket.analysis.vote_matcher import NEAR_CUE_S
    _vid, _result, link = _match_video_vote(cued_meeting["meeting_id"], 2256.0 + NEAR_CUE_S + 0.5)

    assert link is not None
    assert link["cue"] == pytest.approx(2256.0)


def test_first_cued_item_keeps_a_vote_at_its_own_cue(cued_meeting):
    items = cued_meeting["items"]
    before_first_cue = _insert_video_vote(cued_meeting["meeting_id"], 2084.0)
    _vid, result, link = _match_video_vote(cued_meeting["meeting_id"], 2085.0)

    assert link is not None
    assert link["agenda_item_id"] == items["63"]
    # The vote one second before the first cue is skipped, not counted.
    assert result["timestamp_matched"] == 1
    assert _active_links(before_first_cue) == []


def test_items_sharing_a_cue_second_are_skipped_together(cued_meeting):
    """Items 64 and 65 share the second 2256 (one click); the step back from a
    vote at 2257 goes past both to item 3."""
    items = cued_meeting["items"]
    _vid, _result, link = _match_video_vote(cued_meeting["meeting_id"], 2257.0)

    assert link is not None
    assert link["agenda_item_id"] == items["3"]


def test_near_cue_rule_leaves_a_manual_link_alone(cued_meeting):
    from docket.analysis.vote_matcher import match_votes_for_meeting
    items = cued_meeting["items"]
    vid = _insert_video_vote(cued_meeting["meeting_id"], 2256.0)
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO vote_agenda_items
                       (vote_id, agenda_item_id, association_type, match_method,
                        match_confidence, provisional, is_manual, is_active)
                   VALUES (%s, %s, 'explicit', 'timestamp', 1.0, FALSE, TRUE, TRUE)""",
                (vid, items["64"]),
            )
        conn.commit()

    result = match_votes_for_meeting(cued_meeting["meeting_id"])

    assert result["timestamp_matched"] == 0
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT agenda_item_id, is_manual, is_active FROM vote_agenda_items WHERE vote_id = %s",
            (vid,),
        )
        rows = cur.fetchall()
    assert len(rows) == 1
    assert rows[0]["agenda_item_id"] == items["64"]
    assert rows[0]["is_manual"] is True
    assert rows[0]["is_active"] is True


def test_item_index_for_vote_table():
    """Pure: the index the rule picks over [2085, 2145, 2256, 2256]; every
    case holds at NEAR_CUE_S of 10 and of 30."""
    from docket.analysis.vote_matcher import NEAR_CUE_S, item_index_for_vote
    ts = [2085.0, 2145.0, 2256.0, 2256.0]

    assert item_index_for_vote(ts, 2084.0) is None
    assert item_index_for_vote(ts, 2085.0) == 0
    assert item_index_for_vote(ts, 2256.0) == 1
    assert item_index_for_vote(ts, 2257.0) == 1
    assert item_index_for_vote(ts, 2256.0 + NEAR_CUE_S) == 1  # at the threshold, still near
    assert item_index_for_vote(ts, 2256.0 + NEAR_CUE_S + 0.5) == 3
    assert item_index_for_vote(ts, 2300.0) == 3
    assert item_index_for_vote(ts, 2085.0 + NEAR_CUE_S / 2) == 0


def _links(vote_id: int) -> list[tuple]:
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT association_type, match_method FROM vote_agenda_items WHERE vote_id = %s "
            "ORDER BY agenda_item_id", (vote_id,))
        return [(r["association_type"], r["match_method"]) for r in cur.fetchall()]


def _set_reader(vote_id: int, reader: str | None) -> None:
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE votes SET minutes_reader = %s WHERE id = %s", (reader, vote_id))
        conn.commit()


def test_text_rules_pass_over_a_minutes_reader_vote(sample_vote_and_item, consent_block_meeting):
    """A vote a minutes reader wrote (`minutes_reader` set) is not the text rules' to attach.

    Plan `mobile-votes-from-minutes`, M2. The rules were written for Birmingham's minutes; a reader
    attaches its own votes by the code the minutes print. The same two votes, with the marker
    cleared, are attached as before: one by its resolution number, one as a consent block.
    """
    from docket.analysis.vote_matcher import match_votes_for_meeting

    substantive, consent = sample_vote_and_item, consent_block_meeting
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE agenda_items SET title = 'Resolution 1854-25 Test' WHERE id = %s",
                        (substantive["agenda_item_id"],))
            cur.execute("UPDATE votes SET resolution_number = '1854-25', match_context = 'context' WHERE id = %s",
                        (substantive["vote_id"],))
        conn.commit()
    _set_reader(substantive["vote_id"], "mobile")
    _set_reader(consent["vote_id"], "mobile")

    first = match_votes_for_meeting(substantive["meeting_id"])
    second = match_votes_for_meeting(consent["meeting_id"])

    assert first["substantive_matched"] == 0 and first["consent_matched"] == 0
    assert second["substantive_matched"] == 0 and second["consent_matched"] == 0
    assert _links(substantive["vote_id"]) == [] and _links(consent["vote_id"]) == []

    _set_reader(substantive["vote_id"], None)
    _set_reader(consent["vote_id"], None)

    assert match_votes_for_meeting(substantive["meeting_id"])["substantive_matched"] == 1
    assert match_votes_for_meeting(consent["meeting_id"])["consent_matched"] == 3
    assert _links(substantive["vote_id"]) == [("explicit", "resolution_number")]
    assert _links(consent["vote_id"]) == [
        ("consent_named", "consent_block_named"),
        ("consent_implicit", "consent_block_default"),
        ("consent_implicit", "consent_block_default"),
    ]


def test_match_all_unmatched_does_not_list_a_meeting_whose_only_unlinked_votes_are_reader_votes(
    sample_vote_and_item, consent_block_meeting, monkeypatch,
):
    """The daily task visits a meeting for its unlinked votes, and a reader's votes are not among them."""
    from docket.analysis import vote_matcher

    visited: list[int] = []

    def record(meeting_id: int) -> dict:
        visited.append(meeting_id)
        return {"timestamp_matched": 0, "substantive_matched": 0, "consent_matched": 0}

    monkeypatch.setattr(vote_matcher, "match_votes_for_meeting", record)
    reader_only, other = sample_vote_and_item["meeting_id"], consent_block_meeting["meeting_id"]
    _set_reader(sample_vote_and_item["vote_id"], "mobile")

    result = vote_matcher.match_all_unmatched()

    assert reader_only not in visited
    # A meeting with an unlinked vote no reader wrote is still listed, once.
    assert visited.count(other) == 1
    assert result["meetings"] == len(visited)

    # The same meeting is listed again once its vote is no reader's.
    _set_reader(sample_vote_and_item["vote_id"], None)
    visited.clear()
    vote_matcher.match_all_unmatched()
    assert visited.count(reader_only) == 1 and visited.count(other) == 1


# --- A heading is never a candidate (plan birmingham-vote-links-stop-the-damage, M2) ---
#
# A heading is a stored row with no leading marker and no description
# (`is_heading` in docket.analysis.agenda_match): `ROLL CALL` is the type case.
# The rows below are in the shape a video player's list holds: a heading with
# nothing but its words, and items whose titles begin with the clerk's marker.

HEADING_ROWS = (
    ("H", "ROLL CALL", "1"),
    ("I", "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", "7"),
    ("J", "ITEM 6.\nAn Ordinance rezoning certain property for a pharmacy", "8"),
)


def _seed_meeting(title: str, day: str, rows, *, external_id: str | None = None) -> tuple[int, dict]:
    """Insert a Birmingham meeting and its rows, each (key, title, item_number,
    is_consent, cue second), none with a description; return the meeting id and
    the row ids by key. Sweeps an earlier meeting of the same title and day.
    `external_id` is the meeting's: all digits for a Granicus clip."""
    ids: dict[str, int] = {}
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("DELETE FROM meetings WHERE title = %s AND meeting_date = %s", (title, day))
            cur.execute(
                """INSERT INTO meetings (municipality_id, title, meeting_date, meeting_type, external_id)
                   SELECT id, %s, %s, 'council', %s FROM municipalities WHERE slug = 'birmingham'
                   RETURNING id""",
                (title, day, external_id),
            )
            mid = cur.fetchone()["id"]
            for key, row_title, number, is_consent, cue in rows:
                cur.execute(
                    """INSERT INTO agenda_items (meeting_id, title, item_number, is_consent,
                                                 video_timestamp_seconds)
                       VALUES (%s, %s, %s, %s, %s) RETURNING id""",
                    (mid, row_title, number, is_consent, cue),
                )
                ids[key] = cur.fetchone()["id"]
        conn.commit()
    return mid, ids


def _delete_meeting(meeting_id: int) -> None:
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM meetings WHERE id = %s", (meeting_id,))
        conn.commit()


def _insert_minutes_vote(meeting_id: int, raw_text: str) -> int:
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                      confidence, needs_review, raw_text)
                   VALUES (%s, 'minutes_text', 'passed', 2, 0, 0, 'high', FALSE, %s)
                   RETURNING id""",
                (meeting_id, raw_text),
            )
            vid = cur.fetchone()["id"]
        conn.commit()
    return vid


def _all_links(vote_id: int) -> list[tuple]:
    """Every link row of the vote, active or not: (item id, association type, method, active)."""
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT agenda_item_id, association_type, match_method, is_active FROM vote_agenda_items "
            "WHERE vote_id = %s ORDER BY agenda_item_id", (vote_id,))
        return [(r["agenda_item_id"], r["association_type"], r["match_method"], r["is_active"])
                for r in cur.fetchall()]


@pytest.fixture
def heading_meeting():
    """A meeting of three rows with no description: the heading H (`ROLL CALL`)
    and the items I and J, whose titles begin with a marker."""
    mid, ids = _seed_meeting(
        "TEST_HEADING", "2099-01-05",
        [(key, title, number, False, None) for key, title, number in HEADING_ROWS],
    )
    yield {"meeting_id": mid, "rows": ids}
    _delete_meeting(mid)


def test_a_vote_whose_text_names_only_the_heading_gets_no_link(heading_meeting):
    """The words `roll call` stand in the boilerplate near a meeting's first votes. Before the
    rule the keyword tier filed this vote under the row `ROLL CALL` (`text_similarity`, 0.75);
    with the heading out of the candidates no tier answers, and nothing is written or counted."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    vid = _insert_minutes_vote(
        heading_meeting["meeting_id"],
        "the roll call showed nine members present. the following resolution was introduced by "
        "councilmember smith, who moved its adoption, which motion was seconded by councilmember "
        "jones. Ayes: smith, jones Nays: None",
    )

    result = match_votes_for_meeting(heading_meeting["meeting_id"])

    assert _all_links(vid) == []
    assert result["substantive_matched"] == 0


def test_a_heading_no_longer_ties_with_the_item_voted(heading_meeting):
    """The half of the rule that adds a right link. This vote names the lien item, and before
    the rule it got no link at all: `ROLL CALL` and the item both scored 1.0 in the keyword
    tier and neither had the margin. With the heading gone the item stands alone."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    vid = _insert_minutes_vote(
        heading_meeting["meeting_id"],
        "the roll call showed nine members present. the following resolution fixing a lien for "
        "weed abatement costs was introduced by councilmember smith, who moved its adoption. "
        "Ayes: smith, jones Nays: None",
    )

    result = match_votes_for_meeting(heading_meeting["meeting_id"])

    assert _all_links(vid) == [(heading_meeting["rows"]["I"], "explicit", "text_similarity", True)]
    assert result["substantive_matched"] == 1
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute("SELECT match_confidence FROM vote_agenda_items WHERE vote_id = %s", (vid,))
        assert cur.fetchone()["match_confidence"] == pytest.approx(0.75)


CONSENT_VOTE_TEXT = (
    "the resolutions and ordinances introduced as consent agenda matters were read by the City "
    "Clerk, all public hearings having been announced, and the communications from the city clerk "
    "were received. Ayes: smith, jones Nays: None"
)


def test_a_consent_vote_is_not_linked_to_a_heading_flagged_consent():
    """The player's list flags headings as consent too. Before the rule the one vote on the
    consent agenda was linked to `COMMUNICATIONS FROM THE CITY CLERK` as `consent_named` (its
    three significant words are all in the vote's text); after, only to the consent item."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, rows = _seed_meeting("TEST_HEADING_CONSENT", "2099-01-06", [
        ("item", "CONSENT ITEM 2.\nA Resolution authorizing a paving contract with Acme Paving Company",
         "4", True, None),
        ("heading", "COMMUNICATIONS FROM THE CITY CLERK", "3", True, None),
    ])
    try:
        vid = _insert_minutes_vote(mid, CONSENT_VOTE_TEXT)

        result = match_votes_for_meeting(mid)

        assert _all_links(vid) == [(rows["item"], "consent_implicit", "consent_block_default", True)]
        assert result["consent_matched"] == 1
    finally:
        _delete_meeting(mid)


def test_a_consent_vote_in_a_meeting_whose_only_consent_rows_are_headings_gets_no_link():
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, _rows = _seed_meeting("TEST_HEADING_CONSENT", "2099-01-07", [
        ("heading", "COMMUNICATIONS FROM THE CITY CLERK", "3", True, None),
        ("other", "CONSIDERATION OF CONSENT AGENDA", "2", True, None),
    ])
    try:
        vid = _insert_minutes_vote(mid, CONSENT_VOTE_TEXT)

        result = match_votes_for_meeting(mid)

        assert result["consent_matched"] == 0
        assert _all_links(vid) == []
    finally:
        _delete_meeting(mid)


def test_strict_reparse_does_not_add_a_link_to_a_heading():
    """The adopted minutes enumerate what passed in the consent block, and each entry is
    resolved to a consent row by a number or by three shared words. An entry that shares three
    words with a heading flagged consent resolves to nothing; the entry beside it still
    resolves to its item."""
    from docket.analysis.vote_matcher import (
        _resolve_enumerated_to_agenda_items, match_votes_for_meeting, strict_reparse_meeting,
    )

    mid, rows = _seed_meeting("TEST_HEADING_CONSENT", "2099-01-08", [
        ("item", "CONSENT ITEM 2.\nA Resolution authorizing a paving contract with Acme Paving Company",
         "4", True, None),
        ("heading", "COMMUNICATIONS FROM THE CITY CLERK", "3", True, None),
        ("numbered", "RESOLUTION NO. 1900-25 RECEIVED", "5", True, None),
    ])
    try:
        vid = _insert_minutes_vote(mid, CONSENT_VOTE_TEXT)
        to_the_heading = [("1857-25", "Communications from the City Clerk were received and filed")]
        by_its_number = [("1900-25", "A Resolution of no words in common")]
        to_the_item = [("1858-25", "A Resolution authorizing a paving contract with Acme Paving Company")]
        with db() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                assert _resolve_enumerated_to_agenda_items(cur, mid, to_the_heading) == set()
                assert _resolve_enumerated_to_agenda_items(cur, mid, by_its_number) == set()
                assert _resolve_enumerated_to_agenda_items(cur, mid, to_the_item) == {rows["item"]}

        match_votes_for_meeting(mid)
        strict_reparse_meeting(mid, minutes_text=(
            "RESOLUTION 1857-25 Communications from the City Clerk were received and filed\n"
            "RESOLUTION 1900-25 A Resolution of no words in common\n"
            "RESOLUTION 1858-25 A Resolution authorizing a paving contract with Acme Paving Company\n"
        ))

        assert _all_links(vid) == [(rows["item"], "consent_named", "consent_enumerated", True)]
    finally:
        _delete_meeting(mid)


def test_a_video_vote_whose_cue_is_a_heading_gets_no_link(caplog):
    """The timestamp rule is computed over every cued row, headings included, and writes
    nothing when the row it names is a heading: a vote read under `OLD AND NEW BUSINESS` is
    not handed to the item before that heading. Rows cued at 100 (an item), 200 (the heading)
    and 300 (an item): the vote at 250 is under the heading, the vote at 305 is within the
    near-cue window of the third row and so steps back to the heading, and the vote at 400
    goes to the third row as before."""
    from docket.analysis.vote_matcher import item_index_for_vote, match_votes_for_meeting

    assert [item_index_for_vote([100.0, 200.0, 300.0], t) for t in (250.0, 305.0, 400.0)] == [1, 1, 2]
    mid, rows = _seed_meeting("TEST_HEADING_CUED", "2099-01-09", [
        ("first", "ITEM 1.\nA Resolution fixing a lien for weed abatement costs", "1", False, 100.0),
        ("heading", "OLD AND NEW BUSINESS", "2", False, 200.0),
        ("third", "ITEM 2.\nAn Ordinance rezoning certain property for a pharmacy", "3", False, 300.0),
    ])
    try:
        under_the_heading = _insert_video_vote(mid, 250.0)
        stepped_back = _insert_video_vote(mid, 305.0)
        under_the_third = _insert_video_vote(mid, 400.0)

        with caplog.at_level("INFO", logger="docket.analysis.vote_matcher"):
            result = match_votes_for_meeting(mid)

        assert _all_links(under_the_heading) == []
        assert _all_links(stepped_back) == []
        assert _all_links(under_the_third) == [(rows["third"], "explicit", "timestamp", True)]
        assert _active_links(under_the_third)[0]["match_confidence"] == pytest.approx(1.0)
        assert result["timestamp_matched"] == 1
        said = [r.getMessage() for r in caplog.records]
        for vote_id in (under_the_heading, stepped_back):
            assert (f"vote {vote_id}: the cue at or before it is a heading "
                    f"(item {rows['heading']}); no link written") in said
    finally:
        _delete_meeting(mid)


def test_candidate_items_are_the_rows_that_are_not_headings_in_order():
    from docket.analysis.vote_matcher import candidate_items

    rows = [
        {"id": 1, "title": "ROLL CALL", "description": ""},
        {"id": 2, "title": "ITEM 5.\nA Resolution fixing a lien", "description": ""},
        {"id": 3, "title": "OLD AND NEW BUSINESS", "description": None},
        {"id": 4, "title": "A Resolution authorizing the Mayor", "description": "A Resolution authorizing the Mayor"},
    ]
    assert [r["id"] for r in candidate_items(rows)] == [2, 4]
    assert candidate_items([]) == []


# --- The item-number tier, the hidden pair, the marked vote (plan birmingham-vote-links-stop-the-damage, M3) ---
#
# An archived meeting is one whose `external_id` is all digits, a Granicus clip. There a
# player row's `item_number` is its place in the video player's list and not the number the
# agenda prints, so the item-number tier is not asked. A pair whose link exists and is hidden
# (`is_active` false) is skipped: nothing is written and nothing is counted. A vote ruled to
# have no agenda item (`votes.no_item_reason`) is passed over by every path.

ITEM_ROWS = [(key, title, number, False, None) for key, title, number in HEADING_ROWS[1:]]
ITEM_SEVEN_TEXT = (
    "Item 7 was called. councilmember smith moved that the matter be approved. "
    "Ayes: smith Nays: None"
)
LIEN_TEXT = (
    "the following resolution fixing a lien for weed abatement costs was introduced by "
    "councilmember smith, who moved its adoption. Ayes: smith, jones Nays: None"
)


def _link_row(vote_id: int, item_id: int) -> dict | None:
    """The whole link row of the pair, `updated_at` included, or None."""
    from docket.db import db_cursor
    with db_cursor() as cur:
        cur.execute(
            "SELECT * FROM vote_agenda_items WHERE vote_id = %s AND agenda_item_id = %s",
            (vote_id, item_id),
        )
        row = cur.fetchone()
    return dict(row) if row else None


def _seed_link(vote_id: int, item_id: int, association: str, method: str, confidence: float, *,
               active: bool, manual: bool = False, provisional: bool = False,
               excerpt: str | None = "as seeded") -> dict:
    """Insert one link in a transaction of its own and return the row as stored."""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO vote_agenda_items
                       (vote_id, agenda_item_id, association_type, match_method, match_confidence,
                        excerpt_context, provisional, is_manual, is_active)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (vote_id, item_id, association, method, confidence, excerpt, provisional, manual, active),
            )
        conn.commit()
    return _link_row(vote_id, item_id)


def _set_no_item(vote_id: int, reason: str | None) -> None:
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("UPDATE votes SET no_item_reason = %s WHERE id = %s", (reason, vote_id))
        conn.commit()


def test_is_archived_meeting_is_an_external_id_of_digits_only():
    """The definition `docket.services.agenda_text` and `item_merge` state in SQL as
    `external_id ~ '^[0-9]+$'`: a Granicus clip id."""
    from docket.analysis.vote_matcher import is_archived_meeting

    assert is_archived_meeting("1931") is True
    for not_a_clip in (None, "", "event-77", "1931-2", "19 31", " 1931", "1931\n", "١٩٣١"):
        assert is_archived_meeting(not_a_clip) is False, not_a_clip


FIRST_TIER_ROWS = [
    {"id": 1, "item_number": "7", "title": "ROLL CALL", "description": ""},
    {"id": 2, "item_number": "8", "title": "ITEM 5.\nA Resolution amending Resolution No. 1969-25",
     "description": ""},
    {"id": 3, "item_number": "9", "title": "ITEM 6.\nA Resolution honoring Carol Woods Hospital",
     "description": ""},
    {"id": 4, "item_number": "10", "title": "ITEM 7.\nA Resolution about drainage culverts along the creek",
     "description": ""},
]


def _asked(text: str, number: str | None = None) -> dict:
    return {"id": 99, "resolution_number": number, "raw_text": text, "match_context": None}


# A day on which every tier is asked: the shared-facts and title's-words tiers are off for a
# meeting held before 2024-01-01 (M9, below).
A_DAY_OF_EVERY_TIER = datetime.date(2025, 12, 9)
# A city the pause of the resolution-number tier does not name (plan
# `birmingham-item-text-2008-2023`, M1, at the end of this file): the tests of the tier order
# and of the cut on the two text tiers are of every city, and ask as this one.
A_CITY_NOT_PAUSED = "test_city"


def test_first_tier_match_asks_the_tiers_in_their_order():
    """The one owner of the tier order: the number, then the item number, then the shared
    facts, then the title's words; the first to answer names the item."""
    from docket.analysis.vote_matcher import first_tier_match

    def ask(vote, archived=False):
        return first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(), archived=archived,
                                meeting_date=A_DAY_OF_EVERY_TIER, city_slug=A_CITY_NOT_PAUSED)

    # Its number is cited by row 2 and it reads `Item 9`, row 3's: the number comes first.
    assert ask(_asked("Item 9 was called and the matter was approved.", "1969-25")) == (
        2, 0.9, "resolution_number")
    # It reads `Item 10`, row 4's, and names the hospital of row 3: the item number comes first.
    assert ask(_asked("Item 10 was called. a motion honoring Carol Woods Hospital and its staff")) == (
        4, 0.7, "item_number")
    # The hospital's name is a shared fact and its words are the title's: the facts come first.
    assert ask(_asked("a motion honoring Carol Woods Hospital and its staff")) == (3, 0.8, "structured_fact")
    # No fact shared: the words of the title.
    assert ask(_asked("a motion to fund drainage culverts along the creek")) == (4, 0.75, "text_similarity")
    assert ask(_asked("a motion to suspend the rules")) is None


def test_first_tier_match_does_not_ask_the_item_number_tier_of_an_archived_meeting():
    from docket.analysis.vote_matcher import first_tier_match

    vote = _asked("Item 10 was called. a motion honoring Carol Woods Hospital and its staff")
    asked = {"meeting_date": A_DAY_OF_EVERY_TIER, "city_slug": A_CITY_NOT_PAUSED}
    assert first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(), archived=False, **asked) == (
        4, 0.7, "item_number")
    # The other tiers are asked as before: the shared fact names row 3.
    assert first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(), archived=True, **asked) == (
        3, 0.8, "structured_fact")
    # And the surnames given are the structured-fact tier's: a member named Woods is no fact.
    assert first_tier_match(vote, FIRST_TIER_ROWS, council_surnames={"Woods"}, archived=True,
                            **asked) == (3, 0.75, "text_similarity")


def test_first_tier_match_leaves_out_headings():
    """`ROLL CALL` holds the number 7 in the player's list. A vote that reads `Item 7` is not
    filed under it, in a meeting that is not a clip either."""
    from docket.analysis.vote_matcher import _try_item_number_match, first_tier_match

    vote = _asked("Item 7 was called. councilmember smith moved that the matter be approved.")
    assert _try_item_number_match(vote, FIRST_TIER_ROWS) == (1, 0.7, "item_number")
    assert first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(), archived=False,
                            meeting_date=A_DAY_OF_EVERY_TIER, city_slug=A_CITY_NOT_PAUSED) is None


def test_match_substantive_asks_first_tier_match(monkeypatch):
    """The text tiers have one owner. `_match_substantive` hands it the vote, the meeting's rows,
    the council's surnames, whether the meeting is archived, the day it was held and its city's
    slug, and writes what it answers."""
    from docket.analysis import vote_matcher

    mid, rows = _seed_meeting(
        "TEST_ITEM_NUMBER", "2099-01-10",
        [(key, title, number, False, None) for key, title, number in HEADING_ROWS],
        external_id="1931",
    )
    asked: list[tuple] = []

    def answer(vote, items, *, council_surnames, archived, meeting_date, city_slug):
        asked.append((vote["id"], sorted(item["id"] for item in items), archived, meeting_date, city_slug))
        return (rows["J"], 0.5, "text_similarity")

    monkeypatch.setattr(vote_matcher, "first_tier_match", answer, raising=False)
    try:
        vid = _insert_minutes_vote(mid, ITEM_SEVEN_TEXT)

        result = vote_matcher.match_votes_for_meeting(mid)

        assert asked == [(vid, sorted(rows.values()), True, datetime.date(2099, 1, 10), "birmingham")]
        assert _all_links(vid) == [(rows["J"], "explicit", "text_similarity", True)]
        assert result["substantive_matched"] == 1
    finally:
        _delete_meeting(mid)


def test_the_item_number_tier_is_off_for_an_archived_meeting():
    """Row I is the seventh of the player's list and the agenda prints it as item 5. Before the
    rule a vote that reads `Item 7` was filed under it (`item_number`, 0.7); in a clip the tier
    is not asked, no other tier answers, and nothing is written or counted."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, _rows = _seed_meeting("TEST_ITEM_NUMBER", "2099-01-10", ITEM_ROWS, external_id="1931")
    try:
        vid = _insert_minutes_vote(mid, ITEM_SEVEN_TEXT)

        result = match_votes_for_meeting(mid)

        assert _all_links(vid) == []
        assert result["substantive_matched"] == 0
    finally:
        _delete_meeting(mid)


@pytest.mark.parametrize("external_id", ["event-77", None])
def test_the_item_number_tier_still_runs_for_a_meeting_that_is_not_a_clip(external_id):
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, rows = _seed_meeting("TEST_ITEM_NUMBER", "2099-01-11", ITEM_ROWS, external_id=external_id)
    try:
        vid = _insert_minutes_vote(mid, ITEM_SEVEN_TEXT)

        result = match_votes_for_meeting(mid)

        assert _all_links(vid) == [(rows["I"], "explicit", "item_number", True)]
        assert result["substantive_matched"] == 1
    finally:
        _delete_meeting(mid)


def _upsert(vote_id: int, item_id: int, **values):
    """Call `_upsert_link` in a transaction of its own and return what it returned."""
    written = {"association_type": "explicit", "match_method": "resolution_number",
               "match_confidence": 0.9, "excerpt_context": "new", "provisional": False, **values}
    with db() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            returned = _upsert_link(cur, vote_id=vote_id, agenda_item_id=item_id, **written)
        conn.commit()
    return returned


def test_upsert_link_returns_false_and_writes_nothing_for_a_hidden_pair(sample_vote_and_item):
    vid, aid = sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]
    hidden = _seed_link(vid, aid, "consent_implicit", "consent_block_default", 0.8,
                        active=False, provisional=True)

    assert _upsert(vid, aid) is False
    # Not a column of the hidden row is written, `updated_at` included.
    assert _link_row(vid, aid) == hidden

    # A manual pair, as before, and now it says so.
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE vote_agenda_items SET is_manual = TRUE, is_active = TRUE "
                "WHERE vote_id = %s AND agenda_item_id = %s", (vid, aid))
        conn.commit()
    manual = _link_row(vid, aid)
    assert _upsert(vid, aid) is False
    assert _link_row(vid, aid) == manual


def test_upsert_link_returns_true_when_it_writes(sample_vote_and_item):
    vid, aid = sample_vote_and_item["vote_id"], sample_vote_and_item["agenda_item_id"]

    assert _upsert(vid, aid) is True
    inserted = _link_row(vid, aid)
    assert (inserted["match_method"], inserted["is_active"]) == ("resolution_number", True)

    # An active pair that is not manual is rewritten, as before.
    assert _upsert(vid, aid, match_method="text_similarity", match_confidence=0.6) is True
    rewritten = _link_row(vid, aid)
    assert (rewritten["match_method"], rewritten["match_confidence"]) == ("text_similarity", pytest.approx(0.6))
    assert rewritten["id"] == inserted["id"]


HIDDEN_CONSENT_TEXT = (
    "the resolutions and ordinances introduced as consent agenda matters were read by the City "
    "Clerk, item 4 and the paving contract with acme paving company among them. "
    "Ayes: smith, jones Nays: None"
)


def test_a_hidden_consent_link_is_not_rewritten_or_counted():
    """One vote on the consent agenda, four consent items. The vote's links to three of them
    were hidden: the item its text names by number, the item it names by its words, and one it
    does not name. Before the rule each hidden row was rewritten (the first two as
    `consent_named`) and all four were counted; now the three are left as they are and only the
    link written, to the fourth, is counted."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, rows = _seed_meeting("TEST_HIDDEN_CONSENT", "2099-01-12", [
        ("by_number", "CONSENT ITEM 2.\nA Resolution fixing a lien for weed abatement costs", "4", True, None),
        ("by_words", "CONSENT ITEM 3.\nA Resolution authorizing a paving contract with Acme Paving Company",
         "5", True, None),
        ("unnamed", "CONSENT ITEM 4.\nAn Ordinance rezoning certain property for a pharmacy", "6", True, None),
        ("fresh", "CONSENT ITEM 5.\nA Resolution accepting a bid for mowing equipment", "7", True, None),
    ])
    try:
        vid = _insert_minutes_vote(mid, HIDDEN_CONSENT_TEXT)
        hidden = {
            key: _seed_link(vid, rows[key], "consent_implicit", "consent_block_default", 0.8,
                            active=False, excerpt=None)
            for key in ("by_number", "by_words", "unnamed")
        }

        result = match_votes_for_meeting(mid)

        assert result["consent_matched"] == 1
        for key, row in hidden.items():
            assert _link_row(vid, rows[key]) == row, key
        fresh = _link_row(vid, rows["fresh"])
        assert (fresh["association_type"], fresh["match_method"], fresh["is_active"]) == (
            "consent_implicit", "consent_block_default", True)
    finally:
        _delete_meeting(mid)


def test_a_hidden_timestamp_link_is_not_rewritten_or_counted():
    """A video vote whose link to the row cued before it was hidden: the timestamp rule names
    that row again, writes nothing and counts nothing."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, rows = _seed_meeting("TEST_HIDDEN_CUED", "2099-01-13", [
        ("first", "ITEM 1.\nA Resolution fixing a lien for weed abatement costs", "1", False, 100.0),
    ])
    try:
        hidden_vote = _insert_video_vote(mid, 400.0)
        other_vote = _insert_video_vote(mid, 500.0)
        hidden = _seed_link(hidden_vote, rows["first"], "explicit", "timestamp", 0.3, active=False, excerpt=None)

        result = match_votes_for_meeting(mid)

        assert result["timestamp_matched"] == 1
        assert _link_row(hidden_vote, rows["first"]) == hidden
        assert _all_links(other_vote) == [(rows["first"], "explicit", "timestamp", True)]
    finally:
        _delete_meeting(mid)


def test_a_vote_ruled_to_have_no_item_is_passed_over_by_every_path(monkeypatch):
    """A substantive vote, a consent-block vote and a video vote, each marked with a
    `no_item_reason` in a meeting where it would be linked unmarked: the three paths write
    nothing, the adopted minutes' enumerated list adds nothing, and the daily task does not
    list the meeting. With the marks cleared each is linked."""
    from docket.analysis import vote_matcher

    enumerated = "RESOLUTION 1858-25 A Resolution authorizing a paving contract with Acme Paving Company\n"
    mid, rows = _seed_meeting("TEST_NO_ITEM", "2099-01-14", [
        ("lien", "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", "7", False, 100.0),
        ("pharmacy", "ITEM 6.\nAn Ordinance rezoning certain property for a pharmacy", "8", False, None),
        ("consent", "CONSENT ITEM 2.\nA Resolution authorizing a paving contract with Acme Paving Company",
         "4", True, None),
    ])
    try:
        substantive = _insert_minutes_vote(mid, LIEN_TEXT)
        consent = _insert_minutes_vote(mid, CONSENT_VOTE_TEXT)
        video = _insert_video_vote(mid, 400.0)
        _set_no_item(substantive, "procedural")
        _set_no_item(consent, "off_agenda")
        _set_no_item(video, "procedural")

        result = vote_matcher.match_votes_for_meeting(mid)
        vote_matcher.strict_reparse_meeting(mid, minutes_text=enumerated)

        assert (result["timestamp_matched"], result["substantive_matched"], result["consent_matched"]) == (0, 0, 0)
        assert [_all_links(v) for v in (substantive, consent, video)] == [[], [], []]

        # The daily task visits a meeting for its unlinked votes, and a marked vote is not among them.
        visited: list[int] = []

        def record(meeting_id: int) -> dict:
            visited.append(meeting_id)
            return {"timestamp_matched": 0, "substantive_matched": 0, "consent_matched": 0}

        with monkeypatch.context() as patched:
            patched.setattr(vote_matcher, "match_votes_for_meeting", record)
            vote_matcher.match_all_unmatched()
            assert mid not in visited
            _set_no_item(video, None)
            vote_matcher.match_all_unmatched()
            assert visited.count(mid) == 1
            _set_no_item(video, "procedural")

        # The enumerated list alone, with only the consent vote unmarked, adds its link.
        _set_no_item(consent, None)
        vote_matcher.strict_reparse_meeting(mid, minutes_text=enumerated)
        assert _all_links(consent) == [(rows["consent"], "consent_named", "consent_enumerated", True)]
        assert [_all_links(v) for v in (substantive, video)] == [[], []]
        with db() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM vote_agenda_items WHERE vote_id = %s", (consent,))
            conn.commit()

        # Unmarked, each is linked by its own path.
        _set_no_item(substantive, None)
        _set_no_item(video, None)
        result = vote_matcher.match_votes_for_meeting(mid)

        assert (result["timestamp_matched"], result["substantive_matched"], result["consent_matched"]) == (1, 1, 1)
        assert _all_links(substantive) == [(rows["lien"], "explicit", "text_similarity", True)]
        assert _all_links(consent) == [(rows["consent"], "consent_implicit", "consent_block_default", True)]
        assert _all_links(video) == [(rows["lien"], "explicit", "timestamp", True)]
    finally:
        _delete_meeting(mid)


# ---------------------------------------------------------------------------
# Plan `birmingham-vote-links-stop-the-damage`, M4: the re-parse of adopted
# minutes writes why it hides a link, and no statement of it rewrites a link
# that is already hidden.
# ---------------------------------------------------------------------------

def test_strict_reparse_writes_consent_pulled_on_the_link_it_hides(consent_block_meeting):
    """The link of an item pulled from the consent agenda (absent from the enumerated list,
    voted on separately) is hidden with the reason `consent_pulled`; the links the re-parse
    keeps carry no reason."""
    from docket.analysis.vote_matcher import match_votes_for_meeting, strict_reparse_meeting

    mid, vid = consent_block_meeting["meeting_id"], consent_block_meeting["vote_id"]
    hcl, olb, east_side = consent_block_meeting["agenda_item_ids"]
    match_votes_for_meeting(mid)
    _add_separate_vote_for(mid, east_side)

    result = strict_reparse_meeting(mid, minutes_text=(
        "RESOLUTION 1854-25 A Resolution authorizing HCL Contracting paving services 9th Avenue\n"
        "RESOLUTION 1855-25 A Resolution authorizing OLB Enterprises liquor license\n"
    ))

    assert result["deactivated"] == 1
    pulled = _link_row(vid, east_side)
    assert (pulled["is_active"], pulled["deactivated_reason"]) == (False, "consent_pulled")
    for kept in (hcl, olb):
        row = _link_row(vid, kept)
        assert (row["is_active"], row["deactivated_reason"]) == (True, None), kept


def test_strict_reparse_does_not_rewrite_a_hidden_link():
    """Two statements of the re-parse were guarded on `is_manual` and not on `is_active`: the
    promotion of the links of enumerated items, and the pass that makes an explicit link
    official. A hidden link either reaches is left as it is, `updated_at` and its reason
    included, and is not counted as promoted; the active link beside it is written as before."""
    from docket.analysis.vote_matcher import strict_reparse_meeting

    mid, rows = _seed_meeting("TEST_REPARSE_HIDDEN", "2099-01-15", [
        ("hidden", "CONSENT ITEM 2.\nA Resolution authorizing a paving contract with Acme Paving Company",
         "4", True, None),
        ("active", "CONSENT ITEM 3.\nA Resolution accepting a bid for mowing equipment", "5", True, None),
        ("lien", "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", "7", False, None),
    ])
    try:
        consent = _insert_minutes_vote(mid, CONSENT_VOTE_TEXT)
        substantive = _insert_minutes_vote(mid, LIEN_TEXT)
        other = _insert_minutes_vote(mid, LIEN_TEXT + " again")
        hidden_consent = _seed_link(consent, rows["hidden"], "consent_implicit", "consent_block_default", 0.8,
                                    active=False, provisional=True, excerpt=None)
        _seed_link(consent, rows["active"], "consent_implicit", "consent_block_default", 0.8,
                   active=True, provisional=True, excerpt=None)
        hidden_explicit = _seed_link(substantive, rows["lien"], "explicit", "text_similarity", 0.75,
                                     active=False, provisional=True)
        _seed_link(other, rows["lien"], "explicit", "text_similarity", 0.75, active=True, provisional=True)
        with db() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE vote_agenda_items SET deactivated_reason = 'number_ruling' "
                    "WHERE vote_id = %s AND agenda_item_id = %s", (substantive, rows["lien"]))
            conn.commit()
        hidden_explicit = _link_row(substantive, rows["lien"])

        result = strict_reparse_meeting(mid, minutes_text=(
            "RESOLUTION 1858-25 A Resolution authorizing a paving contract with Acme Paving Company\n"
            "RESOLUTION 1859-25 A Resolution accepting a bid for mowing equipment\n"
        ))

        assert _link_row(consent, rows["hidden"]) == hidden_consent
        assert _link_row(substantive, rows["lien"]) == hidden_explicit
        # Only the active consent link is promoted and counted.
        assert result == {"promoted": 1, "deactivated": 0}
        promoted = _link_row(consent, rows["active"])
        assert (promoted["match_method"], promoted["association_type"], promoted["provisional"],
                promoted["is_active"]) == ("consent_enumerated", "consent_named", False, True)
        assert promoted["match_confidence"] == pytest.approx(1.0)
        # The active explicit link still marked provisional is made official, as before.
        official = _link_row(other, rows["lien"])
        assert (official["provisional"], official["is_active"], official["match_method"]) == (
            False, True, "text_similarity")
    finally:
        _delete_meeting(mid)


# --- The text tiers are off for a meeting before 2024 (plan birmingham-vote-links-stop-the-damage, M9) ---
#
# For a meeting held before 2024-01-01 `first_tier_match` asks the resolution-number tier
# (and, where the meeting is not a clip, the item-number tier, as before) and then nothing:
# not the shared-facts tier and not the title's-words tier. A meeting of 2024-01-01 or
# later, and a meeting with no date, is matched as before.

HOSPITAL_TEXT = "a motion honoring Carol Woods Hospital and its staff"
CULVERTS_TEXT = "a motion to fund drainage culverts along the creek"
OLD_ROWS = [
    ("lien", "ITEM 5.\nA Resolution fixing a lien for weed abatement costs", "7", False, None),
    ("amending", "ITEM 6.\nA Resolution amending Resolution No. 1969-10", "8", False, None),
    ("hospital", "ITEM 7.\nA Resolution honoring Zebulon Quartermaine Hospital", "9", False, None),
]
QUARTERMAINE_TEXT = (
    "the chair recognized the staff of Zebulon Quartermaine Hospital and the matter carried. "
    "Ayes: smith, jones Nays: None"
)


def _ask_on(day, vote, *, archived=True, surnames=frozenset()):
    from docket.analysis.vote_matcher import first_tier_match

    return first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(surnames), archived=archived,
                            meeting_date=day, city_slug=A_CITY_NOT_PAUSED)


def test_the_first_day_of_the_text_tiers_is_2024_01_01():
    from datetime import date

    from docket.analysis.vote_matcher import TEXT_TIERS_FROM

    assert TEXT_TIERS_FROM == date(2024, 1, 1)


def test_first_tier_match_asks_neither_text_tier_of_a_meeting_before_2024():
    from datetime import date

    facts, words = _asked(HOSPITAL_TEXT), _asked(CULVERTS_TEXT)
    # The last day before the cut, and years before it: neither tier is asked.
    for day in (date(2023, 12, 31), date(2015, 6, 2), date(2008, 1, 8)):
        assert _ask_on(day, facts) is None, day
        assert _ask_on(day, words) is None, day
    # A vote the shared-facts tier would not file but the title's-words tier would (a member
    # named Woods is no fact) is not handed to the title's words either.
    assert _ask_on(date(2023, 12, 31), facts, surnames={"Woods"}) is None
    # The first day of the cut and after: both are asked, in their order, as before.
    for day in (date(2024, 1, 1), date(2024, 1, 2), date(2026, 12, 1)):
        assert _ask_on(day, facts) == (3, 0.8, "structured_fact"), day
        assert _ask_on(day, words) == (4, 0.75, "text_similarity"), day
    assert _ask_on(date(2024, 1, 1), facts, surnames={"Woods"}) == (3, 0.75, "text_similarity")


def test_first_tier_match_asks_the_number_tier_of_a_meeting_of_any_year_in_a_city_not_paused():
    """Decision `0167` left the number tier on for every year. It still is, for a city the
    pause of that tier does not name; Birmingham before 2024 is at the end of this file."""
    from datetime import date

    cited = _asked("Item 9 was called and the matter was approved.", "1969-25")
    for day in (date(2010, 3, 2), date(2023, 12, 31), date(2024, 1, 1)):
        assert _ask_on(day, cited) == (2, 0.9, "resolution_number"), day
    # The number tier comes first and its answer is given, whatever the tiers after it would say.
    both = _asked(HOSPITAL_TEXT, "1969-25")
    assert _ask_on(date(2010, 3, 2), both) == (2, 0.9, "resolution_number")


def test_first_tier_match_asks_the_item_number_tier_of_an_old_meeting_that_is_not_a_clip():
    """The cut is on the two text tiers alone. The item-number tier is off for a clip, of any
    year, and asked of a meeting that is not one, of any year."""
    from datetime import date

    vote = _asked("Item 10 was called. a motion honoring Carol Woods Hospital and its staff")
    assert _ask_on(date(2015, 6, 2), vote, archived=False) == (4, 0.7, "item_number")
    assert _ask_on(date(2015, 6, 2), vote, archived=True) is None
    assert _ask_on(date(2024, 1, 1), vote, archived=True) == (3, 0.8, "structured_fact")


def test_first_tier_match_asks_every_tier_of_a_meeting_with_no_date():
    """A meeting whose date is not stored is not known to be before 2024, and is matched as
    it was before the cut."""
    assert _ask_on(None, _asked(HOSPITAL_TEXT)) == (3, 0.8, "structured_fact")
    assert _ask_on(None, _asked(CULVERTS_TEXT)) == (4, 0.75, "text_similarity")


def test_first_tier_match_must_be_given_the_meetings_date():
    from docket.analysis.vote_matcher import first_tier_match

    with pytest.raises(TypeError):
        first_tier_match(_asked(CULVERTS_TEXT), FIRST_TIER_ROWS, council_surnames=set(), archived=True,
                         city_slug=A_CITY_NOT_PAUSED)


def _matched_on(day: str, text: str, *, number: str | None = None, external_id: str | None = "1931"):
    """A meeting of `OLD_ROWS` held on `day` with one minutes vote of `text`: what the matcher
    counts and the vote's links, and the row ids by key."""
    from docket.analysis.vote_matcher import match_votes_for_meeting

    mid, rows = _seed_meeting("TEST_TEXT_TIERS", day, OLD_ROWS, external_id=external_id)
    try:
        vid = _insert_minutes_vote(mid, text)
        if number is not None:
            with db() as conn:
                with conn.cursor() as cur:
                    cur.execute("UPDATE votes SET resolution_number = %s WHERE id = %s", (number, vid))
                conn.commit()
        result = match_votes_for_meeting(mid)
        return result["substantive_matched"], _all_links(vid), rows
    finally:
        _delete_meeting(mid)


def test_a_vote_the_titles_words_would_file_is_not_filed_in_a_meeting_of_2023_12_31():
    """The same vote and the same rows on the two sides of the cut. On 2023-12-31 no tier
    answers: nothing is written and the vote is not counted as matched, so it stays a vote
    with no active link. On 2024-01-01 the title's-words tier files it as before."""
    counted, links, _rows = _matched_on("2023-12-31", LIEN_TEXT)
    assert (counted, links) == (0, [])

    counted, links, rows = _matched_on("2024-01-01", LIEN_TEXT)
    assert (counted, links) == (1, [(rows["lien"], "explicit", "text_similarity", True)])


def test_a_vote_the_shared_facts_would_file_is_not_filed_in_a_meeting_of_2015():
    counted, links, rows = _matched_on("2024-06-04", QUARTERMAINE_TEXT)
    assert (counted, links) == (1, [(rows["hospital"], "explicit", "structured_fact", True)])

    counted, links, _rows = _matched_on("2015-06-02", QUARTERMAINE_TEXT)
    assert (counted, links) == (0, [])


def test_a_vote_whose_number_an_item_carries_is_filed_by_the_number_in_a_meeting_of_2010_where_not_paused(
        monkeypatch):
    """The cut on the two text tiers leaves the number tier on in a meeting of 2010. The rows
    are seeded under Birmingham, which the pause of the number tier names, so the set of
    paused cities is emptied here; with the set as it ships the same vote is not filed
    (`test_a_vote_whose_number_an_item_carries_is_not_filed_in_a_birmingham_meeting_of_2012`)."""
    from docket.analysis import vote_matcher

    monkeypatch.setattr(vote_matcher, "NUMBER_TIER_PAUSED_CITIES", frozenset())
    counted, links, rows = _matched_on("2010-03-02", LIEN_TEXT, number="1969-10")
    assert (counted, links) == (1, [(rows["amending"], "explicit", "resolution_number", True)])


def test_match_substantive_gives_first_tier_match_the_meetings_date(monkeypatch):
    """`_match_substantive` hands the owner of the tier order the day the meeting was held, as
    the database stores it, and None for a meeting with no date."""
    from datetime import date

    from docket.analysis import vote_matcher

    told: list = []

    def answer(vote, items, *, council_surnames, archived, meeting_date, city_slug):
        told.append(meeting_date)
        return None

    monkeypatch.setattr(vote_matcher, "first_tier_match", answer)
    for day in ("2015-06-02", None):
        mid, _rows = _seed_meeting("TEST_TEXT_TIERS", day, OLD_ROWS, external_id="1931")
        try:
            _insert_minutes_vote(mid, LIEN_TEXT)
            vote_matcher.match_votes_for_meeting(mid)
        finally:
            _delete_meeting(mid)

    assert told == [date(2015, 6, 2), None]


# --- The number tier is paused for Birmingham before 2024 (plan birmingham-item-text-2008-2023, M1) ---
#
# For a Birmingham meeting held before 2024-01-01 `first_tier_match` does not ask the
# resolution-number tier either, so no text tier is asked of such a meeting that is a clip.
# A meeting of 2024-01-01 or later, a meeting with no date and a meeting of another city are
# asked the tier as before. The item rows of this section come first in the file as
# `FIRST_TIER_ROWS` (in memory) and `OLD_ROWS` (seeded under Birmingham by `_seed_meeting`).

HOLDS_THE_NUMBER = ("Item 9 was called and the matter was approved.", "1969-25")
CITES_THE_NUMBER = (
    "a motion that Resolution No. 1969-25, adopted by the Council on June 17, 2025, be amended. "
    "Ayes: smith, jones Nays: None"
)
BY_THE_NUMBER = (2, 0.9, "resolution_number")


def _ask_city(city_slug, day, vote, *, archived=True):
    from docket.analysis.vote_matcher import first_tier_match

    return first_tier_match(vote, FIRST_TIER_ROWS, council_surnames=set(), archived=archived,
                            meeting_date=day, city_slug=city_slug)


def _number_votes() -> list[dict]:
    """A vote that holds the number row 2 cites, and a vote whose own passage cites it."""
    return [_asked(*HOLDS_THE_NUMBER), _asked(CITES_THE_NUMBER)]


def test_the_number_tier_pause_is_birmingham_before_2024_01_01():
    from datetime import date

    from docket.analysis.vote_matcher import NUMBER_TIER_PAUSED_BEFORE, NUMBER_TIER_PAUSED_CITIES

    assert NUMBER_TIER_PAUSED_BEFORE == date(2024, 1, 1)
    assert NUMBER_TIER_PAUSED_CITIES == frozenset({"birmingham"})


def test_first_tier_match_does_not_ask_the_number_tier_of_a_birmingham_meeting_before_2024():
    from datetime import date

    for day in (date(2023, 12, 31), date(2012, 6, 5), date(2008, 1, 8)):
        for vote in _number_votes():
            assert _ask_city("birmingham", day, vote) is None, day
    # The pause is on the number tier alone: the item-number tier of a meeting that is not a
    # clip is asked as before, and answers.
    reads_item_ten = _asked("Item 10 was called. the matter was approved.", "1969-25")
    assert _ask_city("birmingham", date(2012, 6, 5), reads_item_ten, archived=False) == (4, 0.7, "item_number")


def test_first_tier_match_asks_the_number_tier_of_a_birmingham_meeting_of_2024():
    from datetime import date

    for day in (date(2024, 1, 1), date(2024, 1, 2), date(2026, 12, 1)):
        for vote in _number_votes():
            assert _ask_city("birmingham", day, vote) == BY_THE_NUMBER, day


def test_first_tier_match_asks_the_number_tier_of_a_birmingham_meeting_with_no_date():
    """A meeting whose date is not stored is not known to be before 2024 and is asked the
    tier, as decision `0167` has it for the two text tiers."""
    for vote in _number_votes():
        assert _ask_city("birmingham", None, vote) == BY_THE_NUMBER


def test_first_tier_match_asks_the_number_tier_of_another_citys_meeting_before_2024():
    from datetime import date

    for slug in ("mobile", "test_city", "Birmingham", None):
        for vote in _number_votes():
            assert _ask_city(slug, date(2012, 6, 5), vote) == BY_THE_NUMBER, slug


def test_first_tier_match_must_be_given_the_city():
    """The city is a keyword with no default, as the meeting's date is, so that no caller is
    left asking the paused tier by leaving it out."""
    from datetime import date

    from docket.analysis.vote_matcher import first_tier_match

    with pytest.raises(TypeError):
        first_tier_match(_asked(*HOLDS_THE_NUMBER), FIRST_TIER_ROWS, council_surnames=set(), archived=True,
                         meeting_date=date(2025, 12, 9))
    assert _ask_city("mobile", date(2025, 12, 9), _asked(*HOLDS_THE_NUMBER)) == BY_THE_NUMBER


def test_a_vote_whose_number_an_item_carries_is_not_filed_in_a_birmingham_meeting_of_2012():
    """On seeded rows, through `_match_substantive`: the same vote and the same rows on the two
    sides of the pause. In a Birmingham meeting of 2012 nothing is written and the vote is not
    counted as matched; in one of 2024 the number tier files it as before."""
    from docket.analysis.vote_matcher import NUMBER_TIER_PAUSED_CITIES

    assert "birmingham" in NUMBER_TIER_PAUSED_CITIES
    for day in ("2012-06-05", "2023-12-31"):
        counted, links, _rows = _matched_on(day, LIEN_TEXT, number="1969-10")
        assert (counted, links) == (0, []), day

    for day in ("2024-01-01", "2024-06-04"):
        counted, links, rows = _matched_on(day, LIEN_TEXT, number="1969-10")
        # The number comes first: the lien item's words would have named another row.
        assert (counted, links) == (1, [(rows["amending"], "explicit", "resolution_number", True)]), day


def test_match_substantive_gives_first_tier_match_the_meetings_city(monkeypatch):
    """`_match_substantive` hands the owner of the tier order the slug of the meeting's city."""
    from docket.analysis import vote_matcher

    told: list = []

    def answer(vote, items, *, council_surnames, archived, meeting_date, city_slug):
        told.append(city_slug)
        return None

    monkeypatch.setattr(vote_matcher, "first_tier_match", answer)
    mid, _rows = _seed_meeting("TEST_NUMBER_PAUSE", "2012-06-05", OLD_ROWS, external_id="1931")
    try:
        _insert_minutes_vote(mid, LIEN_TEXT)
        vote_matcher.match_votes_for_meeting(mid)
    finally:
        _delete_meeting(mid)

    assert told == ["birmingham"]
