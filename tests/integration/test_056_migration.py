"""Verify migration 056: `agenda_items.no_vote_reason` with its vocabulary, and `rematch_undo` among the reasons
a link may be hidden for (`vote_agenda_items.deactivated_reason`).

Pattern: tests/integration/test_055_migration.py. Plan `birmingham-vote-rematch`, M6. The migration module and the
runner's list are read inside the test functions, so the file collects before the migration exists. The
fixture takes the migration down and puts it up again before every test, so each test reads what the module's
own statements make.
"""
import importlib
import re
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

MODULE = "docket.migrations.056_no_vote_reason"
VERSION = 56
SLUG = "test_056_migration"
ITEM_CHECK = "agenda_items_no_vote_reason_check"
LINK_CHECK = "vote_agenda_items_deactivated_reason_check"
REASONS = ["withdrawn", "deferred", "referred", "communication", "presentation", "hearing", "tabled", "held_over",
           "preliminary", "nomination", "no_action"]
OLD_LINK_REASONS = ["heading", "consent_pulled", "near_cue_rematch", "number_ruling", "reread", "ruling", "ruling_undo"]


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)", (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def seeded():
    """One city, meeting, item and vote, and one hidden link of that vote, on a schema whose 056 was just put up."""
    _delete_city()
    with db() as conn:
        runner.apply_migrations(conn)
        runner.rollback_migration(conn, VERSION)
        runner.apply_migrations(conn)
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
               VALUES (%s, %s, 'explicit', 'passage_text', 0.98, FALSE) RETURNING id""", (cur.fetchone()["id"], item))
        link = cur.fetchone()["id"]
    yield {"item": item, "link": link}
    with db() as conn:
        runner.apply_migrations(conn)
    _delete_city()


def _constraint(name: str) -> str | None:
    with db_cursor() as cur:
        cur.execute("SELECT pg_get_constraintdef(oid) AS def FROM pg_constraint WHERE conname = %s", (name,))
        rows = cur.fetchall()
    assert len(rows) <= 1
    return rows[0]["def"] if rows else None


def _values(name: str) -> list[str]:
    return re.findall(r"'([^']*)'", _constraint(name) or "")


def _columns(table: str) -> dict[str, tuple]:
    with db_cursor() as cur:
        cur.execute("""SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns
                        WHERE table_schema = current_schema() AND table_name = %s""", (table,))
        return {row["column_name"]: (row["data_type"], row["is_nullable"], row["column_default"]) for row in cur.fetchall()}


def _set(table: str, column: str, row_id: int, value) -> None:
    with db_cursor() as cur:
        cur.execute(f"UPDATE {table} SET {column} = %s WHERE id = %s", (value, row_id))
        assert cur.rowcount == 1


def _get(table: str, column: str, row_id: int):
    with db_cursor() as cur:
        cur.execute(f"SELECT {column} AS v FROM {table} WHERE id = %s", (row_id,))
        return cur.fetchone()["v"]


def test_the_column_is_empty_and_its_check_admits_the_vocabulary_alone(seeded):
    from docket.models.no_vote import NO_VOTE_REASONS

    importlib.import_module(MODULE)
    versions = [int(m.rsplit(".", 1)[-1].split("_")[0]) for m in runner.MIGRATIONS]
    assert MODULE in runner.MIGRATIONS and versions == sorted(versions)
    with db() as conn:
        assert VERSION in runner.applied_versions(conn)
    assert _columns("agenda_items")["no_vote_reason"] == ("text", "YES", None)
    assert _get("agenda_items", "no_vote_reason", seeded["item"]) is None
    # The migration's words, the model's and this test's are one list.
    assert _values(ITEM_CHECK) == REASONS == list(NO_VOTE_REASONS)
    for value in REASONS:
        _set("agenda_items", "no_vote_reason", seeded["item"], value)
        assert _get("agenda_items", "no_vote_reason", seeded["item"]) == value
    for refused in ("no_vote_found", "", "WITHDRAWN", "withdrawn ", "carried_over", "went_over"):
        with pytest.raises(psycopg2.errors.CheckViolation) as raised:
            _set("agenda_items", "no_vote_reason", seeded["item"], refused)
        assert raised.value.diag.constraint_name == ITEM_CHECK
    _set("agenda_items", "no_vote_reason", seeded["item"], None)


def test_the_links_check_admits_rematch_undo_beside_the_seven(seeded):
    assert _values(LINK_CHECK) == [*OLD_LINK_REASONS, "rematch_undo"]
    for value in [*OLD_LINK_REASONS, "rematch_undo"]:
        _set("vote_agenda_items", "deactivated_reason", seeded["link"], value)
    for refused in ("nonsense", "rematch", "REMATCH_UNDO"):
        with pytest.raises(psycopg2.errors.CheckViolation) as raised:
            _set("vote_agenda_items", "deactivated_reason", seeded["link"], refused)
        assert raised.value.diag.constraint_name == LINK_CHECK


def test_the_up_run_twice_keeps_the_values_and_one_constraint_each(seeded):
    module = importlib.import_module(MODULE)
    _set("agenda_items", "no_vote_reason", seeded["item"], "held_over")
    _set("vote_agenda_items", "deactivated_reason", seeded["link"], "rematch_undo")
    with db_cursor() as cur:
        cur.execute(module.SQL_UP)
    assert _get("agenda_items", "no_vote_reason", seeded["item"]) == "held_over"
    assert _get("vote_agenda_items", "deactivated_reason", seeded["link"]) == "rematch_undo"
    assert _values(ITEM_CHECK) == REASONS and _values(LINK_CHECK) == [*OLD_LINK_REASONS, "rematch_undo"]


def test_the_down_drops_the_column_clears_rematch_undo_and_keeps_the_link_hidden(seeded):
    module = importlib.import_module(MODULE)
    _set("agenda_items", "no_vote_reason", seeded["item"], "withdrawn")
    _set("vote_agenda_items", "deactivated_reason", seeded["link"], "rematch_undo")
    others = {name: kind for name, kind in _columns("agenda_items").items() if name != "no_vote_reason"}
    try:
        with db() as conn:
            runner.rollback_migration(conn, VERSION)
        with db() as conn:
            assert VERSION not in runner.applied_versions(conn)
        assert _columns("agenda_items") == others and _constraint(ITEM_CHECK) is None
        # The link lost only its reason and stays hidden, and the CHECK is 055's again.
        assert _get("vote_agenda_items", "deactivated_reason", seeded["link"]) is None
        assert _get("vote_agenda_items", "is_active", seeded["link"]) is False
        assert _values(LINK_CHECK) == OLD_LINK_REASONS
        with pytest.raises(psycopg2.errors.CheckViolation):
            _set("vote_agenda_items", "deactivated_reason", seeded["link"], "rematch_undo")
        # The down is harmless to repeat and keeps the older reasons; the up writes no value.
        _set("vote_agenda_items", "deactivated_reason", seeded["link"], "ruling")
        with db_cursor() as cur:
            cur.execute(module.SQL_DOWN)
        assert _get("vote_agenda_items", "deactivated_reason", seeded["link"]) == "ruling"
        with db() as conn:
            runner.apply_migrations(conn)
        assert _get("agenda_items", "no_vote_reason", seeded["item"]) is None
        assert _get("vote_agenda_items", "deactivated_reason", seeded["link"]) == "ruling"
        assert _values(ITEM_CHECK) == REASONS and _values(LINK_CHECK) == [*OLD_LINK_REASONS, "rematch_undo"]
        # Where 053's column is gone the down leaves the links' table alone and still drops its own.
        with db() as conn:
            conn.cursor().execute("ALTER TABLE vote_agenda_items RENAME COLUMN deactivated_reason TO set_aside")
            conn.cursor().execute(module.SQL_DOWN)
            conn.rollback()
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
