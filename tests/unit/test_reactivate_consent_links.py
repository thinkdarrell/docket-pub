"""Tests for maintenance.reactivate_consent_links_without_pull_evidence.

Before PR #95 the strict re-parse hid every consent link whose item it could
not find in the minutes' enumerated list. The current rule hides a link only
when the minutes also record a separate vote on the item. This repair brings
back the links the old rule hid without that evidence.
"""

from __future__ import annotations

import pytest

from docket.db import db
from docket.services.maintenance import reactivate_consent_links_without_pull_evidence


_TITLE = object()  # the seeded item's description is its title unless a test says otherwise


@pytest.fixture
def seed():
    created = {"meetings": [], "items": [], "votes": []}

    def meeting(*, adopted=True):
        with db() as conn, conn.cursor() as cur:
            cur.execute("""
                INSERT INTO municipalities (slug, name, state, adapter_class, active)
                VALUES ('test_react', 'Test', 'AL', 'granicus', TRUE)
                ON CONFLICT (slug) DO UPDATE SET active = TRUE RETURNING id
            """)
            muni = cur.fetchone()[0]
            cur.execute("""
                INSERT INTO meetings (municipality_id, meeting_type, meeting_date, source_url, title,
                                      minutes_adopted_at)
                VALUES (%s, 'council', DATE '2024-03-05', 'x', 'react test',
                        CASE WHEN %s THEN NOW() ELSE NULL END)
                RETURNING id
            """, (muni, adopted))
            mid = cur.fetchone()[0]
            conn.commit()
        created["meetings"].append(mid)
        return muni, mid

    def item(mid, title="consent item", status="completed", description=_TITLE):
        # A PDF row by default: no marker in the title, the title again as its description.
        with db() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO agenda_items (meeting_id, title, description, is_consent, processing_status) "
                        "VALUES (%s, %s, %s, TRUE, %s::processing_status_enum) RETURNING id",
                        (mid, title, title if description is _TITLE else description, status))
            iid = cur.fetchone()[0]
            conn.commit()
        created["items"].append(iid)
        return iid

    def vote(mid, source="minutes_text"):
        with db() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions,
                                              confidence, needs_review)
                           VALUES (%s, %s, 'passed', 5, 0, 0, 'high', FALSE) RETURNING id""",
                        (mid, source))
            vid = cur.fetchone()[0]
            conn.commit()
        created["votes"].append(vid)
        return vid

    def link(vid, iid, *, association="consent_named", active=False, provisional=True,
             manual=False):
        with db() as conn, conn.cursor() as cur:
            cur.execute("""INSERT INTO vote_agenda_items
                               (vote_id, agenda_item_id, association_type, match_method,
                                match_confidence, provisional, is_manual, is_active)
                           VALUES (%s, %s, %s, 'consent_block_named', 0.8, %s, %s, %s)
                           RETURNING id""",
                        (vid, iid, association, provisional, manual, active))
            lid = cur.fetchone()[0]
            conn.commit()
        return lid

    def reason(lid, value=_TITLE):
        """The link's `deactivated_reason`; with a value, set it first."""
        with db() as conn, conn.cursor() as cur:
            if value is not _TITLE:
                cur.execute("UPDATE vote_agenda_items SET deactivated_reason = %s WHERE id = %s", (value, lid))
                conn.commit()
            cur.execute("SELECT deactivated_reason FROM vote_agenda_items WHERE id = %s", (lid,))
            return cur.fetchone()[0]

    def no_item(vid, value):
        with db() as conn, conn.cursor() as cur:
            cur.execute("UPDATE votes SET no_item_reason = %s WHERE id = %s", (value, vid))
            conn.commit()

    def state(lid):
        with db() as conn, conn.cursor() as cur:
            cur.execute("SELECT is_active, provisional FROM vote_agenda_items WHERE id = %s", (lid,))
            return cur.fetchone()

    def method(lid):
        with db() as conn, conn.cursor() as cur:
            cur.execute("SELECT match_method, match_confidence FROM vote_agenda_items WHERE id = %s",
                        (lid,))
            return cur.fetchone()

    yield type("Seed", (), {k: staticmethod(v) for k, v in
                            dict(meeting=meeting, item=item, vote=vote, link=link, state=state,
                                 method=method, reason=reason, no_item=no_item).items()})
    with db() as conn, conn.cursor() as cur:
        if created["votes"]:
            cur.execute("DELETE FROM vote_agenda_items WHERE vote_id = ANY(%s)", (created["votes"],))
            cur.execute("DELETE FROM votes WHERE id = ANY(%s)", (created["votes"],))
        if created["items"]:
            cur.execute("DELETE FROM agenda_items WHERE id = ANY(%s)", (created["items"],))
        if created["meetings"]:
            cur.execute("DELETE FROM meetings WHERE id = ANY(%s)", (created["meetings"],))
        cur.execute("DELETE FROM municipalities WHERE slug = 'test_react'")
        conn.commit()


def test_reactivates_hidden_consent_link_without_separate_vote(seed):
    muni, mid = seed.meeting()
    iid = seed.item(mid)
    lid = seed.link(seed.vote(mid), iid)

    result = reactivate_consent_links_without_pull_evidence(muni)

    assert seed.state(lid) == (True, False)   # back, and official (minutes adopted)
    assert result == [(mid, 1)]


def test_keeps_link_hidden_when_minutes_record_a_separate_vote(seed):
    muni, mid = seed.meeting()
    iid = seed.item(mid)
    lid = seed.link(seed.vote(mid), iid)
    seed.link(seed.vote(mid), iid, association="explicit", active=True, provisional=False)

    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid) == (False, True)


def test_ocr_vote_is_not_pull_evidence(seed):
    muni, mid = seed.meeting()
    iid = seed.item(mid)
    lid = seed.link(seed.vote(mid), iid)
    seed.link(seed.vote(mid, source="video_ocr"), iid, association="explicit",
              active=True, provisional=False)

    reactivate_consent_links_without_pull_evidence(muni)

    assert seed.state(lid) == (True, False)


def test_skips_manual_links(seed):
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid), manual=True)

    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid)[0] is False


def test_skips_meetings_whose_minutes_are_not_adopted(seed):
    muni, mid = seed.meeting(adopted=False)
    lid = seed.link(seed.vote(mid), seed.item(mid))

    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid)[0] is False


def test_dry_run_reports_without_writing(seed):
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid))

    assert reactivate_consent_links_without_pull_evidence(muni, dry_run=True) == [(mid, 1)]
    assert seed.state(lid) == (False, True)


def test_is_idempotent(seed):
    muni, mid = seed.meeting()
    seed.link(seed.vote(mid), seed.item(mid))

    assert reactivate_consent_links_without_pull_evidence(muni) == [(mid, 1)]
    assert reactivate_consent_links_without_pull_evidence(muni) == []


def test_keeps_original_match_method_and_confidence(seed):
    """Restored links were never confirmed from the enumerated list, so they
    don't get the consent_enumerated upgrade."""
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid))

    reactivate_consent_links_without_pull_evidence(muni)

    assert seed.method(lid) == ("consent_block_named", pytest.approx(0.8))


def test_inactive_explicit_link_is_not_evidence(seed):
    muni, mid = seed.meeting()
    iid = seed.item(mid)
    lid = seed.link(seed.vote(mid), iid)
    seed.link(seed.vote(mid), iid, association="explicit", active=False, provisional=False)

    reactivate_consent_links_without_pull_evidence(muni)

    assert seed.state(lid)[0] is True


def test_other_municipality_untouched(seed):
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid))

    assert reactivate_consent_links_without_pull_evidence(-1) == []
    assert seed.state(lid)[0] is False


@pytest.mark.parametrize("title, status", [
    ("CONSENT ITEM 48. WITHDRAWN A Resolution approving payment", "completed"),
    ("WITHDRAWN CONSENT ITEM 7. An Ordinance", "completed"),
    ("CONSENT(ph) ITEM 15.WITHDRAWN A Resolution authorizing the abatement", "completed"),
    ("CONSENT ITEM 22. WITHDRAWNA Resolution authorizing the Mayor", "completed"),
    ("CONSENT ITEM 56. [WITHDRAWN PER P.E.P.] A Resolution determining", "completed"),
    ("A Resolution approving payment", "withdrawn"),
])
def test_withdrawn_items_stay_hidden(seed, title, status):
    """The consent-block matcher links every consent item, withdrawn ones
    included; the old rule hid those by accident and that is the one thing it
    got right. Restoring them would show "passed on consent" on item pages."""
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid, title=title, status=status))

    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid)[0] is False


@pytest.mark.parametrize("title", [
    # one property pulled from a list resolution that still passed
    "CONSENT ITEM 42. [WITHDRAW PROPERTY #38 PER PUBLIC WORKS] A Resolution finding that",
    # 'withdrawing' in the body is the resolution's subject, not a marking
    "CONSENT ITEM 54. A Resolution amending Resolution No. 30-12, withdrawing the property at",
])
def test_withdraw_elsewhere_in_title_is_restored(seed, title):
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid, title=title))

    assert reactivate_consent_links_without_pull_evidence(muni) == [(mid, 1)]
    assert seed.state(lid)[0] is True


# Plan `birmingham-vote-links-stop-the-damage`, M4: what the repair brings back
# and what it leaves hidden once a hidden link says why.

@pytest.mark.parametrize("reason", ["heading", "near_cue_rematch", "number_ruling", "reread"])
def test_a_link_hidden_as_a_heading_is_not_brought_back(seed, reason):
    """The repair is for links the re-parse hid: one with no reason (hidden before the column
    existed) or `consent_pulled`. A link hidden as a heading, or by any other writer, stays
    hidden with its reason."""
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid))
    seed.reason(lid, reason)

    assert reactivate_consent_links_without_pull_evidence(muni, dry_run=True) == []
    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid) == (False, True)
    assert seed.reason(lid) == reason


@pytest.mark.parametrize("description", [None, "", "  \n "])
def test_a_hidden_link_to_a_heading_with_no_reason_is_not_brought_back(seed, description):
    """A consent link to a heading hidden before the column existed carries no reason; the row
    itself says it is a heading (no marker, no description) and the link stays hidden."""
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid, title="COMMUNICATIONS FROM THE CITY CLERK",
                                              description=description))
    with_marker = seed.link(seed.vote(mid), seed.item(mid, title="CONSENT ITEM 4. A Resolution", description=description))

    assert reactivate_consent_links_without_pull_evidence(muni) == [(mid, 1)]
    assert seed.state(lid) == (False, True)
    # A row with a marker is an item with or without a description.
    assert seed.state(with_marker) == (True, False)


def test_a_link_of_a_vote_ruled_to_have_no_item_is_not_brought_back(seed):
    muni, mid = seed.meeting()
    vid = seed.vote(mid)
    lid = seed.link(vid, seed.item(mid))
    seed.no_item(vid, "procedural")

    assert reactivate_consent_links_without_pull_evidence(muni) == []
    assert seed.state(lid) == (False, True)

    seed.no_item(vid, None)
    assert reactivate_consent_links_without_pull_evidence(muni) == [(mid, 1)]
    assert seed.state(lid) == (True, False)


@pytest.mark.parametrize("reason", [None, "consent_pulled"])
def test_a_link_brought_back_has_no_reason(seed, reason):
    muni, mid = seed.meeting()
    lid = seed.link(seed.vote(mid), seed.item(mid))
    seed.reason(lid, reason)

    assert reactivate_consent_links_without_pull_evidence(muni) == [(mid, 1)]
    assert seed.state(lid) == (True, False)
    assert seed.reason(lid) is None
