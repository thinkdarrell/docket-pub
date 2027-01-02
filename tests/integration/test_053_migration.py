"""Verify migration 053: why a link is hidden, why a vote has no item, and what part a vote played.

Pattern: tests/integration/test_052_migration.py. Plan `birmingham-vote-links-stop-the-damage`, M1.
The migration module and the runner's list are read inside the test functions, so the file
collects before the migration exists.

The migration adds three nullable TEXT columns, each with a CHECK on its values:
`vote_agenda_items.deactivated_reason`, `votes.no_item_reason` and `votes.vote_role`. It writes
no row: a link hidden before it keeps a NULL reason. The fixture takes the migration down and
puts it up again before every test, so each test reads what the module's own statements make.
Each test reads the module first, so before the migration exists each fails on that import.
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

MODULE = "docket.migrations.053_vote_link_reasons"
VERSION = 53
SLUG = "test_053_migration"

# table, column, constraint, the values the constraint lets in.
COLUMNS = [
    ("vote_agenda_items", "deactivated_reason", "vote_agenda_items_deactivated_reason_check",
     ["heading", "consent_pulled", "near_cue_rematch", "number_ruling", "reread"]),
    ("votes", "no_item_reason", "votes_no_item_reason_check",
     ["procedural", "off_agenda"]),
    ("votes", "vote_role", "votes_vote_role_check",
     ["adoption", "unanimous_consent", "amend", "substitute", "defer", "reconsider", "consent_block",
      "procedural", "unknown"]),
]


def _delete_city() -> None:
    with db_cursor() as cur:
        cur.execute(
            "DELETE FROM meetings WHERE municipality_id IN (SELECT id FROM municipalities WHERE slug = %s)", (SLUG,))
        cur.execute("DELETE FROM municipalities WHERE slug = %s", (SLUG,))


@pytest.fixture
def fresh_053():
    """Every migration applied, 053 taken down and put up again; the teardown applies every migration."""
    _delete_city()
    with db() as conn:
        runner.apply_migrations(conn)
        runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
        runner.rollback_migration(conn, 55)
        runner.rollback_migration(conn, VERSION)
        runner.apply_migrations(conn)
    yield
    with db() as conn:
        # A test that runs 053's own statements leaves its CHECK; the later two taken down and up put theirs back.
        runner.apply_migrations(conn)
        runner.rollback_migration(conn, 56)
        runner.rollback_migration(conn, 55)
        runner.apply_migrations(conn)
    _delete_city()


@pytest.fixture
def seeded(fresh_053) -> dict:
    """One city, meeting and item, a vote, and two links of that vote: one active, one hidden."""
    with db_cursor() as cur:
        cur.execute(
            """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
               VALUES (%s, %s, 'AL', 'GranicusAdapter', '{}'::jsonb, FALSE) RETURNING id""", (SLUG, SLUG))
        cur.execute(
            """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url)
               VALUES (%s, '1931', 'Regular City Council Meeting', %s, 'council', 'http://x') RETURNING id""",
            (cur.fetchone()["id"], date(2012, 3, 6)))
        meeting = cur.fetchone()["id"]
        items = []
        for external_id, title in (("chapter-1", "ROLL CALL"), ("chapter-2", "ITEM 1.")):
            cur.execute(
                "INSERT INTO agenda_items (meeting_id, external_id, title) VALUES (%s, %s, %s) RETURNING id",
                (meeting, external_id, title))
            items.append(cur.fetchone()["id"])
        cur.execute(
            """INSERT INTO votes (meeting_id, source, result, yeas, nays, raw_text)
               VALUES (%s, 'minutes_text', 'passed', 9, 0, 'Ayes: nine Nays: None') RETURNING id""", (meeting,))
        vote = cur.fetchone()["id"]
        links = []
        for item, active in ((items[0], False), (items[1], True)):
            cur.execute(
                """INSERT INTO vote_agenda_items
                       (vote_id, agenda_item_id, association_type, match_method, match_confidence, is_active)
                   VALUES (%s, %s, 'explicit', 'text_similarity', 0.75, %s) RETURNING id""", (vote, item, active))
            links.append(cur.fetchone()["id"])
    return {"vote": vote, "hidden_link": links[0], "active_link": links[1]}


def _columns(table: str) -> dict[str, tuple[str, str, str | None]]:
    """column -> (type, nullable, default) for one table."""
    with db_cursor() as cur:
        cur.execute(
            "SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns "
            "WHERE table_schema = current_schema() AND table_name = %s", (table,))
        return {r["column_name"]: (r["data_type"], r["is_nullable"], r["column_default"]) for r in cur.fetchall()}


def _constraints() -> dict[str, int]:
    """How many constraints of each of the three names the database holds."""
    with db_cursor() as cur:
        cur.execute(
            "SELECT conname, count(*) AS n FROM pg_constraint WHERE conname = ANY(%s) GROUP BY conname",
            ([name for _, _, name, _ in COLUMNS],))
        return {r["conname"]: r["n"] for r in cur.fetchall()}


def _row_id(table: str, rows: dict) -> int:
    return rows["vote"] if table == "votes" else rows["active_link"]


def _value(table: str, column: str, row_id: int):
    with db_cursor() as cur:
        cur.execute(f"SELECT {column} AS value FROM {table} WHERE id = %s", (row_id,))
        return cur.fetchone()["value"]


def _set(table: str, column: str, row_id: int, value) -> None:
    with db_cursor() as cur:
        cur.execute(f"UPDATE {table} SET {column} = %s WHERE id = %s", (value, row_id))
        assert cur.rowcount == 1


def _hidden_link(rows: dict) -> dict:
    with db_cursor() as cur:
        cur.execute(
            "SELECT is_active, is_manual, association_type, match_method, match_confidence "
            "FROM vote_agenda_items WHERE id = %s", (rows["hidden_link"],))
        return dict(cur.fetchone())


def test_the_three_columns_are_there_nullable_and_unset(seeded):
    importlib.import_module(MODULE)
    versions = [int(m.rsplit(".", 1)[-1].split("_")[0]) for m in runner.MIGRATIONS]
    assert MODULE in runner.MIGRATIONS and versions == sorted(versions)
    with db() as conn:
        assert VERSION in runner.applied_versions(conn)
    for table, column, _, _ in COLUMNS:
        assert _columns(table)[column] == ("text", "YES", None), (table, column)
    assert _constraints() == {name: 1 for _, _, name, _ in COLUMNS}
    # No row is given a value: a vote and its links, the hidden one too, hold NULL in each.
    assert _value("votes", "no_item_reason", seeded["vote"]) is None
    assert _value("votes", "vote_role", seeded["vote"]) is None
    assert _value("vote_agenda_items", "deactivated_reason", seeded["active_link"]) is None
    assert _value("vote_agenda_items", "deactivated_reason", seeded["hidden_link"]) is None


def test_each_column_refuses_a_value_outside_its_list(seeded):
    importlib.import_module(MODULE)
    for table, column, constraint, values in COLUMNS:
        row_id = _row_id(table, seeded)
        for refused in ("nonsense", "", values[0].upper(), values[0] + " "):
            with pytest.raises(psycopg2.errors.CheckViolation) as raised:
                _set(table, column, row_id, refused)
            assert raised.value.diag.constraint_name == constraint, (column, refused)
            assert _value(table, column, row_id) is None
        for value in values:
            _set(table, column, row_id, value)
            assert _value(table, column, row_id) == value
        _set(table, column, row_id, None)
        assert _value(table, column, row_id) is None
    # A value of one column's list is not thereby a value of another's.
    with pytest.raises(psycopg2.errors.CheckViolation):
        _set("votes", "no_item_reason", seeded["vote"], "heading")
    with pytest.raises(psycopg2.errors.CheckViolation):
        _set("vote_agenda_items", "deactivated_reason", seeded["active_link"], "off_agenda")
    with pytest.raises(psycopg2.errors.CheckViolation):
        _set("votes", "vote_role", seeded["vote"], "off_agenda")


def test_no_constraint_ties_the_reason_to_is_active(seeded):
    # The undo by hand of docs/runbooks/birmingham-vote-numbers.md, step 6, must not fail on a
    # link that carries a reason; the check command, not the schema, counts that state as a fault.
    importlib.import_module(MODULE)
    _set("vote_agenda_items", "deactivated_reason", seeded["hidden_link"], "number_ruling")
    with db_cursor() as cur:
        cur.execute("UPDATE vote_agenda_items SET is_active = TRUE WHERE id = %s", (seeded["hidden_link"],))
        assert cur.rowcount == 1
    assert _hidden_link(seeded)["is_active"] is True
    assert _value("vote_agenda_items", "deactivated_reason", seeded["hidden_link"]) == "number_ruling"
    _set("vote_agenda_items", "deactivated_reason", seeded["active_link"], "heading")


def test_the_up_run_twice_keeps_the_values_and_one_constraint_each(seeded):
    module = importlib.import_module(MODULE)
    _set("vote_agenda_items", "deactivated_reason", seeded["hidden_link"], "heading")
    _set("votes", "no_item_reason", seeded["vote"], "procedural")
    _set("votes", "vote_role", seeded["vote"], "adoption")
    with db_cursor() as cur:
        cur.execute(module.SQL_UP)
    assert _value("vote_agenda_items", "deactivated_reason", seeded["hidden_link"]) == "heading"
    assert _value("votes", "no_item_reason", seeded["vote"]) == "procedural"
    assert _value("votes", "vote_role", seeded["vote"]) == "adoption"
    assert _constraints() == {name: 1 for _, _, name, _ in COLUMNS}
    with pytest.raises(psycopg2.errors.CheckViolation):
        _set("votes", "vote_role", seeded["vote"], "nonsense")


def test_the_down_drops_the_columns_and_the_up_puts_them_back(seeded):
    module = importlib.import_module(MODULE)
    _set("vote_agenda_items", "deactivated_reason", seeded["hidden_link"], "heading")
    _set("votes", "no_item_reason", seeded["vote"], "procedural")
    _set("votes", "vote_role", seeded["vote"], "adoption")
    hidden_before = _hidden_link(seeded)
    assert hidden_before["is_active"] is False
    others_before = {
        table: {name: kind for name, kind in _columns(table).items() if name not in [c for _, c, _, _ in COLUMNS]}
        for table in ("votes", "vote_agenda_items")}
    try:
        with db() as conn:
            runner.rollback_migration(conn, 56)   # 056 and 055 replaced 053's CHECK: down first, back with it
            runner.rollback_migration(conn, 55)
            runner.rollback_migration(conn, VERSION)
        with db() as conn:
            assert VERSION not in runner.applied_versions(conn)
        for table, column, _, _ in COLUMNS:
            assert column not in _columns(table), (table, column)
        assert _constraints() == {}
        # The down loses only the reasons and the marks: no other column goes, and a hidden link stays hidden.
        assert {table: _columns(table) for table in others_before} == others_before
        assert _hidden_link(seeded) == hidden_before
        with db_cursor() as cur:
            cur.execute("SELECT count(*) AS n FROM vote_agenda_items WHERE vote_id = %s", (seeded["vote"],))
            assert cur.fetchone()["n"] == 2
        # The down is harmless to repeat.
        with db_cursor() as cur:
            cur.execute(module.SQL_DOWN)
        for table, column, _, _ in COLUMNS:
            assert column not in _columns(table), (table, column)

        with db() as conn:
            runner.apply_migrations(conn)
        with db() as conn:
            assert VERSION in runner.applied_versions(conn)
        for table, column, _, _ in COLUMNS:
            assert _columns(table)[column] == ("text", "YES", None), (table, column)
        assert _constraints() == {name: 1 for _, _, name, _ in COLUMNS}
        # Back and NULL: the up writes no row.
        assert _value("vote_agenda_items", "deactivated_reason", seeded["hidden_link"]) is None
        assert _value("vote_agenda_items", "deactivated_reason", seeded["active_link"]) is None
        assert _value("votes", "no_item_reason", seeded["vote"]) is None
        assert _value("votes", "vote_role", seeded["vote"]) is None
        assert _hidden_link(seeded) == hidden_before
        with pytest.raises(psycopg2.errors.CheckViolation):
            _set("votes", "no_item_reason", seeded["vote"], "nonsense")
    finally:
        with db() as conn:
            runner.apply_migrations(conn)
