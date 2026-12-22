"""Verify migration 052: the table that says where a retired agenda item's address now leads.

Pattern: tests/integration/test_051_migration.py. Plan `birmingham-items-match-city-documents`, M6.
The migration module and the runner's list are read inside the test functions, so the file
collects before the migration exists.

`agenda_item_redirects` holds one row per retired item: the id that is gone, the row that
survived, the whole retired row and what could not be moved. The retired id names no row,
so it has no foreign key; the survivor has one, and a redirect goes with its survivor.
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

MODULE = "docket.migrations.052_agenda_item_redirects"
VERSION = 52
TABLE = "agenda_item_redirects"
SLUG = "test_052_migration"


def _table_exists() -> bool:
    with db_cursor() as cur:
        cur.execute("SELECT to_regclass(%s) IS NOT NULL AS there", (TABLE,))
        return cur.fetchone()["there"]


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)", (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def applied_052():
    """Every migration applied before the test and again after it; the file's city deleted both times."""
    with db() as conn:
        runner.apply_migrations(conn)
    _delete_city()
    yield
    with db() as conn:
        runner.apply_migrations(conn)
    _delete_city()


@pytest.fixture
def survivor(applied_052) -> int:
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE) RETURNING id""", (SLUG, SLUG))
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
               VALUES (%s, '1931', 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
            (cur.fetchone()["id"], date(2025, 12, 2)))
        cur.execute(
            "INSERT INTO agenda_items (meeting_id, external_id, title) VALUES (%s, 'chapter-1', 'ITEM 1.') RETURNING id",
            (cur.fetchone()["id"],))
        return cur.fetchone()["id"]


def _insert(retired: int, survivor_id: int) -> None:
    with db_cursor() as cur:
        cur.execute(
            f"INSERT INTO {TABLE} (retired_id, survivor_id, retired_row, kept_back) VALUES (%s, %s, '{{}}', '{{}}')",
            (retired, survivor_id))


def test_052_the_table_is_there_with_its_columns(applied_052):
    versions = [int(m.rsplit(".", 1)[-1].split("_")[0]) for m in runner.MIGRATIONS]
    assert MODULE in runner.MIGRATIONS and versions == sorted(versions)
    with db() as conn:
        assert VERSION in runner.applied_versions(conn)
    with db_cursor() as cur:
        cur.execute(
            """SELECT column_name, data_type, is_nullable FROM information_schema.columns
                WHERE table_name = %s ORDER BY ordinal_position""", (TABLE,))
        columns = [(r["column_name"], r["data_type"], r["is_nullable"]) for r in cur.fetchall()]
    assert columns == [
        ("retired_id", "integer", "NO"),
        ("survivor_id", "integer", "NO"),
        ("retired_row", "jsonb", "NO"),
        ("kept_back", "jsonb", "NO"),
        ("created_at", "timestamp with time zone", "NO"),
    ]


def test_052_a_retired_id_names_no_row_and_is_stored_once(survivor):
    gone = survivor + 1_000_000  # an id no row has: the retired id carries no foreign key
    _insert(gone, survivor)
    with db_cursor() as cur:
        cur.execute(f"SELECT survivor_id, created_at IS NOT NULL AS dated FROM {TABLE} WHERE retired_id = %s", (gone,))
        assert dict(cur.fetchone()) == {"survivor_id": survivor, "dated": True}
    with pytest.raises(psycopg2.errors.UniqueViolation):
        _insert(gone, survivor)


def test_052_a_row_is_not_redirected_to_itself(survivor):
    with pytest.raises(psycopg2.errors.CheckViolation):
        _insert(survivor, survivor)


def test_052_the_survivor_must_be_a_row_and_takes_its_redirects_with_it(survivor):
    with pytest.raises(psycopg2.errors.ForeignKeyViolation):
        _insert(survivor + 1_000_000, survivor + 2_000_000)
    _insert(survivor + 1_000_000, survivor)
    with db_cursor() as cur:
        cur.execute("DELETE FROM agenda_items WHERE id = %s", (survivor,))
        cur.execute(f"SELECT count(*) AS n FROM {TABLE} WHERE retired_id = %s", (survivor + 1_000_000,))
        assert cur.fetchone()["n"] == 0


def test_052_the_up_run_twice_keeps_the_rows(survivor):
    _insert(survivor + 1_000_000, survivor)
    with db_cursor() as cur:
        cur.execute(importlib.import_module(MODULE).SQL_UP)
        cur.execute(f"SELECT count(*) AS n FROM {TABLE} WHERE survivor_id = %s", (survivor,))
        assert cur.fetchone()["n"] == 1


def test_052_down_drops_the_table_and_up_brings_it_back(applied_052):
    assert MODULE in runner.MIGRATIONS
    try:
        with db() as conn:
            runner.rollback_migration(conn, VERSION)
        with db() as conn:
            assert VERSION not in runner.applied_versions(conn)
        assert not _table_exists()
        # The down is harmless to repeat.
        with db_cursor() as cur:
            cur.execute(importlib.import_module(MODULE).SQL_DOWN)
        assert not _table_exists()
        with db() as conn:
            runner.apply_migrations(conn)
        assert _table_exists()
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
