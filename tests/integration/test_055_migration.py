"""Verify migration 055: `ruling` and `ruling_undo` join the reasons a link may be hidden for
(`vote_agenda_items.deactivated_reason`).

Pattern: tests/integration/test_053_migration.py. Plan `birmingham-vote-rulings`, M3. The migration
module and the runner's list are read inside the test functions, so the file collects before the
migration exists. The fixture takes the migration down and puts it up again before every test, so each
test reads what the module's own statements make.
"""
import importlib
from datetime import date

import psycopg2
import pytest
from docket.config import DATABASE_URL
from docket.db import db, db_cursor
from docket.migrations import runner

pytestmark = pytest.mark.skipif(
    any(h in DATABASE_URL for h in ("railway.internal", "railway.app", "rlwy.net")),
    reason="Migration test must not run against Railway prod.",
)

MODULE = "docket.migrations.055_ruling_reasons"
VERSION = 55
SLUG = "test_055_migration"
CONSTRAINT = "vote_agenda_items_deactivated_reason_check"
OLD_VALUES = ["heading", "consent_pulled", "near_cue_rematch", "number_ruling", "reread"]
NEW_VALUES = ["ruling", "ruling_undo"]


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)", (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def fresh_055():
    """Every migration applied, 055 taken down and put up again; the teardown applies every migration."""
    _delete_city()
    with db() as conn:
        runner.apply_migrations(conn)
        runner.rollback_migration(conn, 56)   # 056 replaced 055's CHECK: down first, back with it
        runner.rollback_migration(conn, VERSION)
        runner.apply_migrations(conn)
    yield
    with db() as conn:
        # A test that runs 055's own statements leaves its CHECK; 056 taken down and up puts the whole one back.
        runner.apply_migrations(conn)
        runner.rollback_migration(conn, 56)
        runner.apply_migrations(conn)
    _delete_city()


@pytest.fixture
def link(fresh_055) -> int:
    """One city, meeting, item and vote, and one hidden link of that vote."""
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE) RETURNING id""", (SLUG, SLUG))
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
               VALUES (%s, '1931', 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
            (cur.fetchone()["id"], date(2012, 3, 6)))
        meeting = cur.fetchone()["id"]
        cur.execute("INSERT INTO agenda_items (meeting_id, external_id, title) VALUES (%s, 'chapter-2', 'ITEM 1.') RETURNING id",
                    (meeting,))
        item = cur.fetchone()["id"]
        cur.execute(
            """INSERT INTO votes (meeting_id, source, result, yeas, nays, raw_text)
               VALUES (%s, 'minutes_text', 'passed', 9, 0, 'Ayes: nine Nays: None') RETURNING id""", (meeting,))
        cur.execute(
            """INSERT INTO vote_agenda_items
                   (vote_id, agenda_item_id, association_type, match_method, match_confidence, is_active)
               VALUES (%s, %s, 'explicit', 'text_similarity', 0.75, FALSE) RETURNING id""", (cur.fetchone()["id"], item))
        return cur.fetchone()["id"]


def _constraint() -> str | None:
    with db_cursor() as cur:
        cur.execute("SELECT pg_get_constraintdef(oid) AS def FROM pg_constraint WHERE conname = %s", (CONSTRAINT,))
        rows = cur.fetchall()
    assert len(rows) <= 1
    return rows[0]["def"] if rows else None


def _reason(link_id: int):
    with db_cursor() as cur:
        cur.execute("SELECT deactivated_reason, is_active FROM vote_agenda_items WHERE id = %s", (link_id,))
        return dict(cur.fetchone())


def _set(link_id: int, value) -> None:
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET deactivated_reason = %s WHERE id = %s", (value, link_id))
        assert cur.rowcount == 1


def test_the_constraint_admits_the_seven_values_and_refuses_the_rest(link):
    importlib.import_module(MODULE)
    versions = [int(m.rsplit(".", 1)[-1].split("_")[0]) for m in runner.MIGRATIONS]
    assert MODULE in runner.MIGRATIONS and versions == sorted(versions)
    with db() as conn:
        assert VERSION in runner.applied_versions(conn)
    definition = _constraint()
    for value in OLD_VALUES + NEW_VALUES:
        assert f"'{value}'" in definition
        _set(link, value)
        assert _reason(link)["deactivated_reason"] == value
    for refused in ("nonsense", "", "RULING", "ruling ", "rulings"):
        with pytest.raises(psycopg2.errors.CheckViolation) as raised:
            _set(link, refused)
        assert raised.value.diag.constraint_name == CONSTRAINT
    _set(link, None)
    assert _reason(link)["deactivated_reason"] is None


def test_the_up_run_twice_keeps_the_value_and_one_constraint(link):
    module = importlib.import_module(MODULE)
    _set(link, "ruling")
    with db_cursor() as cur:
        cur.execute(module.SQL_UP)
    assert _reason(link)["deactivated_reason"] == "ruling"
    assert "'ruling_undo'" in _constraint()
    with pytest.raises(psycopg2.errors.CheckViolation):
        _set(link, "nonsense")


def test_the_down_clears_the_two_reasons_restores_the_five_and_keeps_the_link_hidden(link):
    module = importlib.import_module(MODULE)
    _set(link, "ruling_undo")
    try:
        with db() as conn:
            runner.rollback_migration(conn, 56)
            runner.rollback_migration(conn, VERSION)
        with db() as conn:
            assert VERSION not in runner.applied_versions(conn)
        definition = _constraint()
        assert all(f"'{value}'" in definition for value in OLD_VALUES)
        assert all(f"'{value}'" not in definition for value in NEW_VALUES)
        # The row lost only its reason and stays hidden.
        assert _reason(link) == {"deactivated_reason": None, "is_active": False}
        with pytest.raises(psycopg2.errors.CheckViolation):
            _set(link, "ruling")
        _set(link, "heading")
        # The down is harmless to repeat, and the up puts the two values back.
        with db_cursor() as cur:
            cur.execute(module.SQL_DOWN)
        assert _reason(link)["deactivated_reason"] == "heading"
        with db() as conn:
            runner.apply_migrations(conn)
        assert "'ruling'" in _constraint() and _reason(link)["deactivated_reason"] == "heading"
        _set(link, "ruling")
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
