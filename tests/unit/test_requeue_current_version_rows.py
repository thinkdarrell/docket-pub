"""Re-queuing a row the current prompts wrote.

``claim_items_v3_sql`` claims a ``pending`` row only when a stored version
is NULL or below the current constant. A text-fallback row is stored with
the current versions, so setting its status alone leaves it ``pending``
and never claimed. The re-queue statement of
``docs/specs/item-summaries.md`` (The operator's order, step 7) therefore
clears ``ai_rewrite_version`` as well, as ``recast_post_meeting_ai`` does.
These tests hold both halves: the status-only statement does not work on
such a row, and the documented one does.
"""

from __future__ import annotations

import pytest

from docket.ai.extraction import EXTRACTION_PROMPT_VERSION
from docket.ai.rewrite import (
    ITEM_REWRITE_PROMPT_UPCOMING_VERSION,
    ITEM_REWRITE_PROMPT_VERSION,
)
from docket.ai.worker import claim_items_v3_sql
from docket.db import db

RETRY_NOT_MADE = "headline over 80 characters; the retry could not be made"

# The statement of docs/specs/item-summaries.md, The operator's order, step 7.
REQUEUE_FALLBACK_SQL = """
    UPDATE agenda_items
       SET processing_status  = 'pending'::processing_status_enum,
           ai_rewrite_version = NULL
     WHERE processing_status = 'completed'::processing_status_enum
       AND score_overrides->>'text_fallback' LIKE '%%the retry could not be made'
       AND id = ANY(%s)
"""

STATUS_ONLY_SQL = """
    UPDATE agenda_items
       SET processing_status = 'pending'::processing_status_enum
     WHERE processing_status = 'completed'::processing_status_enum
       AND id = ANY(%s)
"""


@pytest.fixture
def seed():
    items: list[int] = []
    with db() as conn, conn.cursor() as cur:
        cur.execute("""
            INSERT INTO municipalities (slug, name, state, adapter_class, active)
            VALUES ('test_requeue', 'Test', 'AL', 'granicus', TRUE)
            ON CONFLICT (slug) DO UPDATE SET active = TRUE RETURNING id
        """)
        muni = cur.fetchone()[0]
        cur.execute("""
            INSERT INTO meetings (municipality_id, meeting_type, meeting_date, source_url, title)
            VALUES (%s, 'council', CURRENT_DATE + 3650, 'x', 'requeue test')
            RETURNING id
        """, (muni,))
        mid = cur.fetchone()[0]
        conn.commit()

    def add_item(*, extraction, rewrite, fallback=RETRY_NOT_MADE):
        overrides = None if fallback is None else '{"text_fallback": "%s"}' % fallback
        with db() as conn, conn.cursor() as cur:
            cur.execute("""
                INSERT INTO agenda_items (meeting_id, title, is_consent, processing_status,
                                          ai_extraction_version, ai_rewrite_version,
                                          score_overrides)
                VALUES (%s, 'item', FALSE, 'completed'::processing_status_enum,
                        %s, %s, %s::jsonb)
                RETURNING id
            """, (mid, extraction, rewrite, overrides))
            iid = cur.fetchone()[0]
            conn.commit()
        items.append(iid)
        return iid

    yield add_item
    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = ANY(%s)", (items,))
        cur.execute("DELETE FROM meetings WHERE id = %s", (mid,))
        cur.execute("DELETE FROM municipalities WHERE slug = 'test_requeue'")
        conn.commit()


def _run(sql: str, ids: list[int]) -> None:
    with db() as conn, conn.cursor() as cur:
        cur.execute(sql, (ids,))
        conn.commit()


def _claimed(ids: list[int]) -> set[int]:
    """Ids among ``ids`` that the worker's claim returns, with its arguments."""
    with db() as conn, conn.cursor() as cur:
        cur.execute(
            claim_items_v3_sql(),
            (EXTRACTION_PROMPT_VERSION, ITEM_REWRITE_PROMPT_VERSION, 100_000),
        )
        got = {row[0] for row in cur.fetchall()}
        conn.rollback()
    return got & set(ids)


def test_status_only_requeue_does_not_reach_a_row_at_the_current_versions(seed):
    completed = seed(extraction=EXTRACTION_PROMPT_VERSION,
                     rewrite=ITEM_REWRITE_PROMPT_VERSION)
    upcoming = seed(extraction=EXTRACTION_PROMPT_VERSION,
                    rewrite=ITEM_REWRITE_PROMPT_UPCOMING_VERSION)
    older = seed(extraction=EXTRACTION_PROMPT_VERSION - 1,
                 rewrite=ITEM_REWRITE_PROMPT_VERSION - 1, fallback=None)

    _run(STATUS_ONLY_SQL, [completed, upcoming, older])

    assert _claimed([completed, upcoming, older]) == {older}


def test_the_documented_requeue_statement_gets_a_fallback_row_claimed(seed):
    completed = seed(extraction=EXTRACTION_PROMPT_VERSION,
                     rewrite=ITEM_REWRITE_PROMPT_VERSION)
    upcoming = seed(extraction=EXTRACTION_PROMPT_VERSION,
                    rewrite=ITEM_REWRITE_PROMPT_UPCOMING_VERSION)

    _run(REQUEUE_FALLBACK_SQL, [completed, upcoming])

    assert _claimed([completed, upcoming]) == {completed, upcoming}


def test_the_documented_requeue_statement_leaves_other_rows_alone(seed):
    other_reason = seed(extraction=EXTRACTION_PROMPT_VERSION,
                        rewrite=ITEM_REWRITE_PROMPT_VERSION,
                        fallback="headline over 80 characters after one retry")
    no_fallback = seed(extraction=EXTRACTION_PROMPT_VERSION,
                       rewrite=ITEM_REWRITE_PROMPT_VERSION, fallback=None)

    _run(REQUEUE_FALLBACK_SQL, [other_reason, no_fallback])

    assert _claimed([other_reason, no_fallback]) == set()
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM agenda_items WHERE id = ANY(%s) "
                    "AND processing_status = 'completed'::processing_status_enum "
                    "AND ai_rewrite_version = %s",
                    ([other_reason, no_fallback], ITEM_REWRITE_PROMPT_VERSION))
        assert cur.fetchone()[0] == 2


# The statement of plan `item-counts-come-from-the-text` (the operator's
# step 3): rows named by id, whatever they hold under `text_fallback`.
REQUEUE_BY_ID_SQL = """
    UPDATE agenda_items
       SET processing_status  = 'pending'::processing_status_enum,
           ai_rewrite_version = NULL
     WHERE id = ANY(%s::int[])
       AND processing_status = 'completed'::processing_status_enum
"""


def test_the_id_list_requeue_statement_gets_a_current_version_row_claimed(seed):
    completed = seed(extraction=EXTRACTION_PROMPT_VERSION,
                     rewrite=ITEM_REWRITE_PROMPT_VERSION, fallback=None)
    upcoming = seed(extraction=EXTRACTION_PROMPT_VERSION,
                    rewrite=ITEM_REWRITE_PROMPT_UPCOMING_VERSION, fallback=None)
    not_named = seed(extraction=EXTRACTION_PROMPT_VERSION,
                     rewrite=ITEM_REWRITE_PROMPT_VERSION, fallback=None)

    _run(REQUEUE_BY_ID_SQL, [completed, upcoming])

    assert _claimed([completed, upcoming, not_named]) == {completed, upcoming}
