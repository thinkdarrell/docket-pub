"""The item page does not print a v2 `summary` on a row the current
pipeline wrote.

A title-only item and a text fallback are stored with no `why_it_matters`
on purpose (docs/specs/item-summaries.md). Such a row can still hold the
`summary` an earlier pipeline wrote; that is old model text checked by
nothing and must not appear in the paragraph's place. A row no current
prompt has written (no rewrite version) still shows its summary.
"""
from __future__ import annotations

import pytest

from docket.ai.rewrite import ITEM_REWRITE_PROMPT_VERSION
from docket.db import db
from docket.web import create_app

OLD_SUMMARY = "Legacy v2 summary sentence nobody checked."


@pytest.fixture
def app():
    a = create_app()
    a.config['TESTING'] = True
    return a


@pytest.fixture
def seed():
    made: list[int] = []
    with db() as conn, conn.cursor() as cur:
        cur.execute("SELECT id, slug FROM municipalities ORDER BY id LIMIT 1")
        muni_id, slug = cur.fetchone()
        cur.execute(
            "INSERT INTO meetings (municipality_id, external_id, title, meeting_date) "
            "VALUES (%s, 'legacy-summary-mtg', 'Legacy Summary Meeting', CURRENT_DATE - 30) "
            "RETURNING id", (muni_id,))
        mtg_id = cur.fetchone()[0]
        conn.commit()

    def add_item(*, rewrite_version, why=None):
        with db() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO agenda_items (meeting_id, title, summary, why_it_matters, "
                "ai_rewrite_version, ai_rewrite_voice, processing_status) "
                "VALUES (%s, 'Budget amendment', %s, %s, %s, %s, "
                "'completed'::processing_status_enum) RETURNING id",
                (mtg_id, OLD_SUMMARY, why, rewrite_version,
                 'completed' if rewrite_version else None))
            iid = cur.fetchone()[0]
            conn.commit()
        made.append(iid)
        return f"/al/{slug}/items/{iid}/"

    yield add_item
    with db() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = ANY(%s)", (made,))
        cur.execute("DELETE FROM meetings WHERE id = %s", (mtg_id,))
        conn.commit()


def _page(app, url) -> str:
    with app.test_client() as c:
        resp = c.get(url)
        assert resp.status_code == 200
        return resp.data.decode()


def test_current_row_without_why_does_not_show_the_v2_summary(app, seed):
    page = _page(app, seed(rewrite_version=ITEM_REWRITE_PROMPT_VERSION))
    assert OLD_SUMMARY not in page
    assert 'item-body-why' not in page


def test_current_row_with_why_shows_the_why(app, seed):
    page = _page(app, seed(rewrite_version=ITEM_REWRITE_PROMPT_VERSION,
                           why="The checked line."))
    assert "The checked line." in page
    assert OLD_SUMMARY not in page


def test_row_no_current_prompt_wrote_still_shows_its_summary(app, seed):
    page = _page(app, seed(rewrite_version=None))
    assert OLD_SUMMARY in page
