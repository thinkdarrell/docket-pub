"""Tests for docket.services.pilot_snapshot and scripts/pilot_snapshot.py: the local copy of
a city's rows for named years.

The source is the test's own database (`docket_test_*`), seeded with a city of the test's
own, meetings in two years that are asked for and one that is not, items, votes, member
rows, links (one to an item of the year not asked for) and a second city. The target is a
database the tests create and drop, named `docket_pilot_t_` followed by the test database's
own name, so that parallel workers do not share one. The service is imported inside each
test, so that the file collects before the service exists. Plan
`birmingham-vote-linking-pilot`, M1.
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import psycopg2
import psycopg2.errors
import psycopg2.extras
import pytest

from docket.db import db_cursor

SLUG = "test_pilot_snapshot"
OTHER_SLUG = "test_pilot_snapshot_other"
YEARS = [2010, 2016]

TABLES = ("municipalities", "council_members", "meetings", "agenda_items", "votes", "member_votes",
          "vote_agenda_items", "minutes_texts")
MIGRATION_053 = {"votes": ("no_item_reason", "vote_role"), "vote_agenda_items": ("deactivated_reason",)}

_STATE: dict = {}


def _ps():
    from docket.services import pilot_snapshot

    return pilot_snapshot


def _script_main():
    from scripts.pilot_snapshot import main

    return main


# --- the two databases ----------------------------------------------------------


def _test_url() -> str:
    from docket.config import DATABASE_URL

    name = urlsplit(DATABASE_URL).path.lstrip("/")
    assert name.startswith("docket_test_"), name
    return DATABASE_URL


def _with_database(url: str, name: str) -> str:
    parts = urlsplit(url)
    return urlunsplit(parts._replace(path="/" + name))


def _database_of(url: str) -> str:
    return urlsplit(url).path.lstrip("/")


def _copy_name() -> str:
    return "docket_pilot_t_" + _database_of(_test_url())


def _maintenance(sql: str, params=None) -> list:
    conn = psycopg2.connect(_with_database(_test_url(), "postgres"))
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall() if cur.description else []
    finally:
        conn.close()


def _database_exists(name: str) -> bool:
    return bool(_maintenance("SELECT 1 FROM pg_database WHERE datname = %s", (name,)))


def _copy_run(tmp_path_factory) -> Path:
    """The run directory of the tests' copy, made once for the module; the copy is created
    on first use and emptied by `_empty_copy`."""
    if "run" not in _STATE:
        run = tmp_path_factory.mktemp("run")
        created = _ps().create_copy(run, replace=True, name=_copy_name())
        assert created == _copy_name()
        _STATE["run"] = run
    return _STATE["run"]


def _copy_sql(run: Path, sql: str, params=None) -> list:
    url = (run / "database-url").read_text().strip()
    assert _database_of(url).startswith("docket_pilot_t_"), url
    conn = psycopg2.connect(url)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            rows = cur.fetchall() if cur.description else []
        conn.commit()
        return rows
    finally:
        conn.close()


def _empty_copy(tmp_path_factory) -> Path:
    run = _copy_run(tmp_path_factory)
    _copy_sql(run, "DROP TABLE IF EXISTS pilot_snapshot")
    _copy_sql(run, "TRUNCATE " + ", ".join(TABLES) + " CASCADE")
    return run


@pytest.fixture(scope="module", autouse=True)
def _clean_up():
    yield
    _STATE.clear()
    _maintenance(f'DROP DATABASE IF EXISTS "{_copy_name()}" WITH (FORCE)')
    _delete_cities()


# --- rows of the source ---------------------------------------------------------


def _delete_cities() -> None:
    with db_cursor() as cur:
        cur.execute("SELECT id FROM municipalities WHERE slug IN (%s, %s)", (SLUG, OTHER_SLUG))
        ids = [row["id"] for row in cur.fetchall()]
        cur.execute("DELETE FROM meetings WHERE municipality_id = ANY(%s)", (ids,))
        cur.execute("DELETE FROM council_members WHERE municipality_id = ANY(%s)", (ids,))
        cur.execute("DELETE FROM districts WHERE municipality_id = ANY(%s)", (ids,))
        cur.execute("DELETE FROM municipalities WHERE id = ANY(%s)", (ids,))


def _city(cur, slug: str) -> int:
    cur.execute(
        """INSERT INTO municipalities (slug, name, state, adapter_class, adapter_config, active)
           VALUES (%s, %s, 'AL', 'GranicusAdapter', '{"view_id": 2}'::jsonb, FALSE) RETURNING id""",
        (slug, slug),
    )
    return cur.fetchone()["id"]


def _member(cur, city_id: int, name: str, district_id=None) -> int:
    cur.execute(
        """INSERT INTO council_members (municipality_id, district_id, name, aliases)
           VALUES (%s, %s, %s, %s) RETURNING id""",
        (city_id, district_id, name, [name.split()[-1].lower()]),
    )
    return cur.fetchone()["id"]


def _meeting(cur, city_id: int, clip: str | None, on: date, *, kind="council", links=True) -> int:
    agenda = f"https://example.org/AgendaViewer.php?view_id=2&clip_id={clip}" if links else None
    minutes = f"https://example.org/MinutesViewer.php?view_id=2&clip_id={clip}" if links else None
    cur.execute(
        """INSERT INTO meetings (municipality_id, external_id, title, meeting_date, meeting_type, source_url,
                                 agenda_url, minutes_url, start_time, ai_metadata)
           VALUES (%s, %s, 'Regular City Council Meeting', %s, %s, 'http://x', %s, %s, '09:30',
                   '{"k": "a\\tb"}'::jsonb) RETURNING id""",
        (city_id, clip, on, kind, agenda, minutes),
    )
    return cur.fetchone()["id"]


def _item(cur, meeting_id: int, title: str, description: str | None = None) -> int:
    cur.execute(
        "INSERT INTO agenda_items (meeting_id, title, description, item_number) VALUES (%s, %s, %s, '1') "
        "RETURNING id",
        (meeting_id, title, description),
    )
    return cur.fetchone()["id"]


def _vote(cur, meeting_id: int, *, source="minutes_text", raw_text="a motion.\n\tAyes: smith Nays: None",
          at=None, role=None, no_item=None) -> int:
    cur.execute(
        """INSERT INTO votes (meeting_id, source, result, yeas, nays, abstentions, raw_text, video_timestamp,
                              vote_role, no_item_reason)
           VALUES (%s, %s, 'passed', 2, 0, 0, %s, %s, %s, %s) RETURNING id""",
        (meeting_id, source, raw_text, at, role, no_item),
    )
    return cur.fetchone()["id"]


def _member_vote(cur, vote_id: int, member_id: int | None, name: str) -> int:
    cur.execute(
        "INSERT INTO member_votes (vote_id, council_member_id, member_name, position) "
        "VALUES (%s, %s, %s, 'yes') RETURNING id",
        (vote_id, member_id, name),
    )
    return cur.fetchone()["id"]


def _link(cur, vote_id: int, item_id: int, *, active=True, reason=None) -> int:
    cur.execute(
        """INSERT INTO vote_agenda_items (vote_id, agenda_item_id, association_type, match_method,
                                          match_confidence, provisional, is_active, deactivated_reason)
           VALUES (%s, %s, 'explicit', 'text_similarity', 0.75, FALSE, %s, %s) RETURNING id""",
        (vote_id, item_id, active, reason),
    )
    return cur.fetchone()["id"]


def _minutes(cur, meeting_id: int, text: str) -> int:
    cur.execute("INSERT INTO minutes_texts (meeting_id, text) VALUES (%s, %s) RETURNING id", (meeting_id, text))
    return cur.fetchone()["id"]


def _seed() -> dict:
    """The source rows, seeded once for the module. `expect` holds, for each table, the ids
    an export of 2010 and 2016 must carry."""
    if "seed" in _STATE:
        return _STATE["seed"]
    _delete_cities()
    s: dict = {}
    with db_cursor() as cur:
        city = _city(cur, SLUG)
        other = _city(cur, OTHER_SLUG)
        cur.execute("INSERT INTO districts (municipality_id, name, number) VALUES (%s, 'District 1', 1) RETURNING id",
                    (city,))
        district = cur.fetchone()["id"]
        smith = _member(cur, city, "Ann Smith", district)
        jones = _member(cur, city, "Bo Jones")
        stranger = _member(cur, other, "Cy Stranger")

        m478 = _meeting(cur, city, "478", date(2010, 8, 24))
        m453 = _meeting(cur, city, "453", date(2010, 3, 23), links=False)
        m952 = _meeting(cur, city, "952", date(2016, 4, 12))
        m953 = _meeting(cur, city, "953", date(2016, 4, 19), kind="other")
        m_no_clip = _meeting(cur, city, None, date(2016, 5, 2), kind="committee", links=False)
        m_2015 = _meeting(cur, city, "900", date(2015, 6, 2))
        m_other = _meeting(cur, other, "478", date(2010, 8, 24))

        i1 = _item(cur, m478, "ITEM 1.\nA Resolution\\ with a backslash", "the whole text\nof item one")
        i2 = _item(cur, m478, "ROLL CALL \u2014 Caf\u00e9")
        i3 = _item(cur, m952, "CONSENT ITEM 3. An Ordinance")
        i_2015 = _item(cur, m_2015, "ITEM 9. Of another year")
        i_other = _item(cur, m_other, "ITEM 1. Of another city")
        # A search vector the item's own trigger would not give it: on production it holds
        # the words of the item's search card, a row of a table the export does not carry.
        cur.execute("ALTER TABLE agenda_items DISABLE TRIGGER USER")
        cur.execute("UPDATE agenda_items SET search_vector = to_tsvector('simple', 'words of its card') "
                    "WHERE id = %s", (i1,))
        cur.execute("ALTER TABLE agenda_items ENABLE TRIGGER USER")

        v1 = _vote(cur, m478, role="adoption")
        v2 = _vote(cur, m478, source="video_ocr", raw_text=None, at=123.456789)
        v3 = _vote(cur, m952, no_item="procedural")
        v4 = _vote(cur, m952)
        v_2015 = _vote(cur, m_2015)
        v_other = _vote(cur, m_other)

        mv1 = _member_vote(cur, v1, smith, "Smith")
        mv2 = _member_vote(cur, v1, jones, "Jones")
        mv3 = _member_vote(cur, v4, None, "Nobody")
        mv_stranger = _member_vote(cur, v4, stranger, "Stranger")
        _member_vote(cur, v_2015, smith, "Smith")
        _member_vote(cur, v_other, stranger, "Stranger")

        l1 = _link(cur, v1, i1)
        l2 = _link(cur, v4, i3, active=False, reason="heading")
        l_outside = _link(cur, v4, i_2015)
        _link(cur, v_2015, i_2015)
        _link(cur, v_2015, i3)  # from a vote of the year not asked for to an item that is exported
        _link(cur, v_other, i_other)

        t1 = _minutes(cur, m478, "MINUTES\n\nAyes: smith\tjones\nNays: None\n")
        _minutes(cur, m_2015, "minutes of another year")
        _minutes(cur, m_other, "minutes of another city")

    s.update(city=city, other=other, district=district, smith=smith, stranger=stranger, i_2015=i_2015,
             l_outside=l_outside, mv_stranger=mv_stranger, m478=m478, m952=m952, v4=v4)
    s["expect"] = {
        "municipalities": [city],
        "council_members": [smith, jones],
        "meetings": [m478, m453, m952, m953, m_no_clip],
        "agenda_items": [i1, i2, i3],
        "votes": [v1, v2, v3, v4],
        "member_votes": [mv1, mv2, mv3, mv_stranger],
        "vote_agenda_items": [l1, l2],
        "minutes_texts": [t1],
    }
    _STATE["seed"] = s
    return s


def _source_sums() -> dict:
    """Every relation of the source database, and for each of the tables the export reads
    its row count and a hash of every row, whole."""
    sums: dict = {}
    with db_cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM pg_class")
        sums["relations"] = cur.fetchone()["n"]
        for table in (*TABLES, "districts", "schema_migrations"):
            order = "version" if table == "schema_migrations" else "id"
            cur.execute(f"SELECT count(*) AS n, md5(string_agg(t::text, '|' ORDER BY t.{order})) AS h FROM {table} t")
            row = cur.fetchone()
            sums[table] = (row["n"], row["h"])
    return sums


# --- the files of an export -----------------------------------------------------


def _file_rows(directory: Path, table: str) -> list[list[str]]:
    text = (directory / f"{table}.copy").read_text()
    return [line.split("\t") for line in text.split("\n")[:-1]]


def _file_ids(directory: Path, table: str) -> list[int]:
    manifest = json.loads((directory / "manifest.json").read_text())
    at = manifest["tables"][table]["columns"].index("id")
    return [int(row[at]) for row in _file_rows(directory, table)]


def _rewrite(directory: Path, table: str, columns: list[str], rows: list[list[str]]) -> None:
    """Write a table's file with other columns or rows, and make the manifest agree with it."""
    data = "".join("\t".join(row) + "\n" for row in rows).encode()
    (directory / f"{table}.copy").write_bytes(data)
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["tables"][table] = {"columns": columns, "rows": len(rows), "sha256": hashlib.sha256(data).hexdigest()}
    manifest_path.write_text(json.dumps(manifest))


def _without_columns(directory: Path, table: str, drop: tuple[str, ...]) -> None:
    manifest = json.loads((directory / "manifest.json").read_text())
    columns = manifest["tables"][table]["columns"]
    keep = [i for i, name in enumerate(columns) if name not in drop]
    assert len(keep) == len(columns) - len(drop)
    rows = [[row[i] for i in keep] for row in _file_rows(directory, table)]
    _rewrite(directory, table, [columns[i] for i in keep], rows)


def _export(tmp_path: Path, name: str = "snapshot") -> tuple[Path, dict]:
    _seed()
    out = tmp_path / name
    out.mkdir()
    return out, _ps().export_snapshot(SLUG, YEARS, out)


# --- the class ------------------------------------------------------------------


def test_meeting_class_is_the_arithmetic_of_the_clip_id():
    meeting_class = _ps().meeting_class
    assert {clip: meeting_class(clip) for clip in ("478", "482", "985", "1602", "453", "454")} == {
        "478": "tuning", "482": "tuning", "985": "tuning", "1602": "tuning", "453": "tuning", "454": "tuning"}
    assert meeting_class("952") == "held_out"
    assert meeting_class("1572") == "held_out"
    assert meeting_class("953") == "reserve"
    # Both halves of `tuning`: 478 is 2 and 482 is 3 of the four.
    assert int(hashlib.md5(b"478").hexdigest()[:8], 16) % 4 == 2
    assert int(hashlib.md5(b"482").hexdigest()[:8], 16) % 4 == 3


# --- the export -----------------------------------------------------------------


def test_export_holds_the_rows_of_the_named_years_and_no_other(tmp_path):
    s = _seed()
    out, manifest = _export(tmp_path)

    assert sorted(path.name for path in out.iterdir()) == sorted(
        [f"{table}.copy" for table in TABLES] + ["manifest.json"])
    assert json.loads((out / "manifest.json").read_text()) == manifest
    assert list(manifest["tables"]) == list(TABLES)
    for table in TABLES:
        assert _file_ids(out, table) == sorted(s["expect"][table]), table
        entry = manifest["tables"][table]
        assert entry["rows"] == len(s["expect"][table]), table
        assert entry["sha256"] == hashlib.sha256((out / f"{table}.copy").read_bytes()).hexdigest(), table
        assert entry["columns"][0] == "id"
    # The link to an item of the year not asked for is left out and counted.
    assert s["l_outside"] not in _file_ids(out, "vote_agenda_items")
    assert manifest["links_left_out"] == 1
    assert manifest["slug"] == SLUG
    assert manifest["years"] == YEARS
    assert manifest["source_database"] == _database_of(_test_url())
    assert manifest["server_version"]
    assert manifest["exported_at"].endswith("Z")
    with db_cursor() as cur:
        cur.execute("SELECT max(version) AS v FROM schema_migrations")
        assert manifest["highest_migration"] == cur.fetchone()["v"]
        cur.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'votes' "
                    "ORDER BY ordinal_position")
        assert manifest["tables"]["votes"]["columns"] == [row["column_name"] for row in cur.fetchall()]


def test_export_takes_the_years_in_any_order_and_one_year_alone(tmp_path):
    s = _seed()
    out = tmp_path / "one"
    out.mkdir()
    manifest = _ps().export_snapshot(SLUG, [2016, 2016], out)
    assert manifest["years"] == [2016]
    assert _file_ids(out, "meetings") == sorted(s["expect"]["meetings"][2:])
    assert _file_ids(out, "minutes_texts") == []
    assert (out / "minutes_texts.copy").read_bytes() == b""


def test_export_writes_the_same_bytes_whatever_the_settings_of_the_session(tmp_path, monkeypatch):
    """A time zone, a float precision and a client encoding of the shell's change no byte of
    the files. (A date style is not tried: psycopg2 sets ISO on every connection.)"""
    out, manifest = _export(tmp_path)
    assert b"123.45679\t" in (out / "votes.copy").read_bytes()
    assert "Caf\u00e9".encode() in (out / "agenda_items.copy").read_bytes()
    assert b"2010-08-24\t" in (out / "meetings.copy").read_bytes()
    assert b"+00\t" in (out / "meetings.copy").read_bytes()

    monkeypatch.setenv("PGOPTIONS", "-c extra_float_digits=0")
    monkeypatch.setenv("PGTZ", "Asia/Tokyo")  # tests/conftest.py sets PGTZ, which a PGOPTIONS time zone loses to
    monkeypatch.setenv("PGCLIENTENCODING", "LATIN9")
    conn = psycopg2.connect(_test_url())
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT right(TIMESTAMPTZ '2010-08-24 12:00+00'::text, 11), 123.456789::real::text, "
                        "current_setting('client_encoding')")
            assert cur.fetchone() == ("21:00:00+09", "123.457", "LATIN9")
    finally:
        conn.close()
    other, other_manifest = _export(tmp_path, "other")

    for table in TABLES:
        assert (other / f"{table}.copy").read_bytes() == (out / f"{table}.copy").read_bytes(), table
        assert other_manifest["tables"][table]["sha256"] == manifest["tables"][table]["sha256"]


def test_load_reads_the_files_as_utf8_whatever_the_client_encoding_of_the_shell(tmp_path, tmp_path_factory,
                                                                                monkeypatch):
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    monkeypatch.setenv("PGCLIENTENCODING", "LATIN1")
    _ps().load_snapshot(run, out)
    monkeypatch.delenv("PGCLIENTENCODING")
    assert [row["title"] for row in _copy_sql(run, "SELECT title FROM agenda_items ORDER BY id")][1] == (
        "ROLL CALL \u2014 Caf\u00e9")


def test_export_and_create_refuse_an_empty_database_url(tmp_path, monkeypatch, capsys):
    ps = _ps()
    name = _copy_name()

    def no_connection(*args, **kwargs):
        raise AssertionError("a connection was made")

    monkeypatch.setattr(ps, "_connect", no_connection)
    for empty in ("", "  \n"):
        monkeypatch.setattr("docket.config.DATABASE_URL", empty)
        with pytest.raises(ps.Refused, match="DATABASE_URL is empty"):
            ps.export_snapshot(SLUG, YEARS, tmp_path)
        with pytest.raises(ps.Refused, match="DATABASE_URL is empty"):
            ps.create_copy(tmp_path, name=name)
    assert _script_main()(["export", "--city", SLUG, "--year", "2010", "--out", str(tmp_path)]) == 3
    assert capsys.readouterr().err.startswith("refused: ")
    assert list(tmp_path.iterdir()) == []


def test_export_refuses_a_directory_that_holds_a_manifest(tmp_path):
    out, _ = _export(tmp_path)
    before = {path.name: path.read_bytes() for path in out.iterdir()}
    with pytest.raises(_ps().Refused, match="manifest"):
        _ps().export_snapshot(SLUG, [2010], out)
    assert {path.name: path.read_bytes() for path in out.iterdir()} == before


def test_export_of_an_unknown_city_writes_no_file(tmp_path):
    _seed()
    with pytest.raises(ValueError, match="no_such_city"):
        _ps().export_snapshot("no_such_city", YEARS, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_export_runs_in_a_session_that_may_not_write_and_writes_nothing(tmp_path, monkeypatch):
    s = _seed()
    before = _source_sums()
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    # The setting is in force for a connection made now: a write is refused.
    conn = psycopg2.connect(_test_url())
    try:
        with conn.cursor() as cur, pytest.raises(psycopg2.errors.ReadOnlySqlTransaction):
            cur.execute("UPDATE municipalities SET name = name WHERE id = %s", (s["city"],))
    finally:
        conn.close()

    _, manifest = _export(tmp_path)

    monkeypatch.delenv("PGOPTIONS")
    assert manifest["tables"]["meetings"]["rows"] == 5
    assert _source_sums() == before


def test_export_reads_every_table_in_one_read_only_transaction_at_one_snapshot(tmp_path, monkeypatch):
    """Between the export's tables another session commits a meeting of a named year with an
    item, and the export's own cursor tries to write. The export holds neither the meeting
    nor the item (one snapshot), and the write is refused by the transaction itself: no
    PGOPTIONS is set here, so the refusal is the export's own declaration."""
    s = _seed()
    ps = _ps()
    monkeypatch.delenv("PGOPTIONS", raising=False)
    real_copy_out = ps._copy_out
    seen: dict = {"tables": [], "refused": 0, "pids": set()}

    def copy_out(cur, table, *args, **kwargs):
        seen["tables"].append(table)
        cur.execute("SELECT pg_backend_pid(), txid_current_snapshot()::text")
        seen["pids"].add(cur.fetchone()[:2])
        cur.execute("SAVEPOINT pilot_test")
        try:
            cur.execute("UPDATE municipalities SET name = name WHERE id = %s", (s["city"],))
        except psycopg2.errors.ReadOnlySqlTransaction:
            seen["refused"] += 1
        cur.execute("ROLLBACK TO SAVEPOINT pilot_test")
        if len(seen["tables"]) == 1:
            with db_cursor() as other:
                late = _meeting(other, s["city"], "479", date(2010, 8, 31))
                _item(other, late, "ITEM 1. Committed while the export ran")
                seen["late"] = late
        return real_copy_out(cur, table, *args, **kwargs)

    monkeypatch.setattr(ps, "_copy_out", copy_out)
    try:
        out, manifest = _export(tmp_path)
    finally:
        if "late" in seen:
            with db_cursor() as cur:
                cur.execute("DELETE FROM meetings WHERE id = %s", (seen["late"],))

    assert seen["tables"] == list(TABLES)
    assert seen["refused"] == len(TABLES)
    assert len(seen["pids"]) == 1  # one session and one snapshot for all eight tables
    assert seen["late"] not in _file_ids(out, "meetings")
    assert manifest["tables"]["meetings"]["rows"] == 5
    assert manifest["tables"]["agenda_items"]["rows"] == 3


def _other_address(url: str) -> tuple[str, str]:
    """The same server by its other local name, so that the host is a string no row holds."""
    parts = urlsplit(url)
    host = {"localhost": "127.0.0.1", "127.0.0.1": "localhost"}.get(parts.hostname or "")
    if host is None:
        pytest.skip("the test database is not reached by localhost or 127.0.0.1")
    return urlunsplit(parts._replace(netloc=parts.netloc.replace(parts.hostname, host))), host


def test_export_never_gives_the_address_of_the_database_it_reads(tmp_path, monkeypatch, capsys, caplog):
    _seed()
    url, host = _other_address(_test_url())
    parts = urlsplit(url)
    monkeypatch.setattr("docket.config.DATABASE_URL", url)
    out = tmp_path / "snapshot"
    out.mkdir()
    caplog.set_level(logging.DEBUG)

    assert _script_main()(["export", "--city", SLUG, "--year", "2010", "--year", "2016", "--out", str(out)]) == 0

    captured = capsys.readouterr()
    manifest = (out / "manifest.json").read_text()
    written = "".join(path.read_text() for path in out.iterdir())
    secrets = [url, host, parts.netloc, f":{parts.port}"]
    if parts.password:
        secrets.append(parts.password)
    for text in (captured.out, captured.err, caplog.text, manifest, written):
        for secret in secrets:
            assert secret not in text, secret
    # No address of any kind where no row is: the rows hold the city's own links.
    for text in (captured.out, captured.err, caplog.text, manifest):
        assert "://" not in text
    assert "https://example.org/" in written
    assert captured.out.splitlines()[0] == "municipalities rows=1"
    assert captured.out.splitlines()[7] == "minutes_texts rows=1"
    assert captured.out.splitlines()[8] == "links left out, their item not in the export=1"
    assert captured.out.splitlines()[9].startswith(
        f"exported: 8 tables from {_database_of(_test_url())} as of ")
    assert captured.out.splitlines()[9].endswith(f" to {out}")
    assert len(captured.out.splitlines()) == 10


@pytest.mark.parametrize("server", ["nothing listens", "the test server"])
def test_export_that_cannot_connect_does_not_print_the_address(server, tmp_path, monkeypatch, capsys, caplog):
    parts = urlsplit(_test_url())
    where = "127.0.0.1:9" if server == "nothing listens" else f"{parts.hostname}:{parts.port or 5432}"
    url = f"postgresql://pilot_leak_user:pilot_leak_secret@{where}/pilot_leak_db?connect_timeout=5"
    monkeypatch.setattr("docket.config.DATABASE_URL", url)
    caplog.set_level(logging.DEBUG)

    assert _script_main()(["export", "--city", SLUG, "--year", "2010", "--out", str(tmp_path)]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("export failed: ")
    for text in (captured.err, caplog.text):
        for secret in ("pilot_leak", where, where.split(":")[0], "://", "connect_timeout"):
            assert secret not in text, secret
    assert list(tmp_path.iterdir()) == []


def test_export_script_exits_2_for_an_unknown_city_and_3_for_a_refusal(tmp_path, capsys):
    out, _ = _export(tmp_path)
    assert _script_main()(["export", "--city", "no_such_city", "--year", "2010", "--out", str(tmp_path / "x")]) == 2
    assert "no_such_city" in capsys.readouterr().err
    assert _script_main()(["export", "--city", SLUG, "--year", "2010", "--out", str(out)]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("refused: ")


# --- create ---------------------------------------------------------------------


@pytest.mark.parametrize("address", [
    "postgresql://pilot_leak_user:pilot_leak_secret@db.pilot-leak.example:5432/railway",
    "postgresql://pilot_leak_user:pilot_leak_secret@10.99.99.99:5432/railway",
    "postgresql://pilot_leak_user:pilot_leak_secret@localhost,db.pilot-leak.example/railway",
    "postgresql://pilot_leak_user:pilot_leak_secret@localhost/railway?hostaddr=10.99.99.99",
])
def test_create_refuses_a_server_that_is_not_this_machine_before_it_connects(address, tmp_path, monkeypatch,
                                                                             capsys):
    ps = _ps()
    name = _copy_name()
    monkeypatch.setattr("docket.config.DATABASE_URL", address)

    def no_connection(*args, **kwargs):
        raise AssertionError("a connection was made")

    monkeypatch.setattr(ps, "_connect", no_connection)
    with pytest.raises(ps.Refused, match="not this machine"):
        ps.create_copy(tmp_path, name=name)
    with pytest.raises(ps.Refused, match="not this machine"):
        ps.create_copy(tmp_path, replace=True, name=name)
    assert list(tmp_path.iterdir()) == []

    assert _script_main()(["create", "--run", str(tmp_path), "--name", name]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("refused: ")
    for secret in ("pilot_leak", "pilot-leak", "10.99.99.99", "://"):
        assert secret not in captured.err


def test_create_takes_a_socket_path_and_the_three_local_names_for_this_machine():
    is_local = _ps()._is_local
    assert is_local("postgresql://u:p@localhost:5432/d")
    assert is_local("postgresql://u:p@127.0.0.1/d")
    assert is_local("postgresql://u:p@[::1]:5432/d")
    assert is_local("postgresql://u@/d?host=/var/run/postgresql")
    assert not is_local("postgresql://u:p@localhost.example.com/d")
    assert not is_local("postgresql://u:p@128.0.0.1/d")
    assert not is_local("postgresql://u:p@localhost,10.99.99.99/d")
    assert not is_local("postgresql://localhost/d?service=production")
    assert not is_local("host=localhost dbname")


def test_create_with_no_host_in_the_address_reads_the_host_libpq_would(monkeypatch):
    is_local = _ps()._is_local
    for variable in ("PGHOST", "PGHOSTADDR", "PGSERVICE"):
        monkeypatch.delenv(variable, raising=False)
    assert is_local("postgresql:///d")
    monkeypatch.setenv("PGHOST", "db.pilot-leak.example")
    assert not is_local("postgresql:///d")
    assert is_local("postgresql://localhost/d")
    monkeypatch.delenv("PGHOST")
    monkeypatch.setenv("PGHOSTADDR", "10.99.99.99")
    assert not is_local("postgresql://localhost/d")
    monkeypatch.delenv("PGHOSTADDR")
    assert is_local("postgresql://localhost/d")
    monkeypatch.setenv("PGSERVICE", "production")
    assert not is_local("postgresql://localhost/d")


def test_create_refuses_a_name_that_does_not_begin_docket_pilot(tmp_path, monkeypatch):
    ps = _ps()

    def no_connection(*args, **kwargs):
        raise AssertionError("a connection was made")

    monkeypatch.setattr(ps, "_connect", no_connection)
    for name in (_database_of(_test_url()), "docket_db", "postgres", "docket_pilot_", 'docket_pilot_x"; --'):
        with pytest.raises(ps.Refused, match="docket_pilot_"):
            ps.create_copy(tmp_path, replace=True, name=name)
    assert list(tmp_path.iterdir()) == []


def test_drop_never_takes_a_database_whose_name_does_not_begin_docket_pilot():
    """The one function that drops a database is given the name of a database made for
    this test, which is not a copy's name, and leaves it."""
    ps = _ps()
    victim = _database_of(_test_url()) + "_pv"
    _maintenance(f'DROP DATABASE IF EXISTS "{victim}"')
    _maintenance(f'CREATE DATABASE "{victim}"')
    try:
        with pytest.raises(ps.Refused, match="docket_pilot_"):
            ps._drop_database(_with_database(_test_url(), "postgres"), victim)
        assert _database_exists(victim)
    finally:
        _maintenance(f'DROP DATABASE IF EXISTS "{victim}"')


def test_create_drops_the_database_when_the_migration_runner_fails(tmp_path, monkeypatch):
    ps = _ps()
    name = _copy_name() + "_half"
    seen: dict = {}

    def failing_runner(command, *, env, **kwargs):
        seen["database"] = _database_of(env["DATABASE_URL"])
        seen["existed"] = _database_exists(name)
        return ps.subprocess.CompletedProcess(command, 1, "", "the runner failed")

    monkeypatch.setattr(ps.subprocess, "run", failing_runner)
    try:
        with pytest.raises(RuntimeError, match="migration runner"):
            ps.create_copy(tmp_path, name=name)
        assert seen == {"database": name, "existed": True}
        assert not _database_exists(name)
        assert list(tmp_path.iterdir()) == []
    finally:
        _maintenance(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def test_create_builds_the_schema_and_writes_the_address_for_the_owner_alone(tmp_path_factory):
    run = _empty_copy(tmp_path_factory)
    address = run / "database-url"
    assert address.read_text() == _with_database(_test_url(), _copy_name()) + "\n"
    assert address.stat().st_mode & 0o777 == 0o600
    with db_cursor() as cur:
        cur.execute("SELECT max(version) AS v FROM schema_migrations")
        highest = cur.fetchone()["v"]
    assert _copy_sql(run, "SELECT max(version) AS v FROM schema_migrations")[0]["v"] == highest
    assert _copy_sql(run, "SELECT to_regclass('pilot_snapshot') AS t")[0]["t"] is None


def test_create_refuses_a_copy_that_exists_and_replace_rebuilds_it(tmp_path, tmp_path_factory, capsys):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    ps.load_snapshot(run, out)
    other_run = tmp_path / "run"

    with pytest.raises(ps.Refused, match="exists"):
        ps.create_copy(other_run, name=_copy_name())
    assert not (other_run / "database-url").exists()
    assert _script_main()(["create", "--run", str(other_run), "--name", _copy_name()]) == 3
    assert capsys.readouterr().err.startswith("refused: ")
    assert _copy_sql(run, "SELECT count(*) AS n FROM meetings")[0]["n"] == 5

    assert _script_main()(["create", "--run", str(other_run), "--name", _copy_name(), "--replace"]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines()[0].startswith(f"created: {_copy_name()} ")
    assert captured.out.splitlines()[1] == f"wrote: {other_run / 'database-url'}"
    assert "://" not in captured.out + captured.err
    assert (other_run / "database-url").read_text() == (run / "database-url").read_text()
    assert _copy_sql(run, "SELECT count(*) AS n FROM meetings")[0]["n"] == 0
    assert _copy_sql(run, "SELECT to_regclass('pilot_snapshot') AS t")[0]["t"] is None
    # A database the migrations built: it holds the cities they seed.
    assert _copy_sql(run, "SELECT count(*) AS n FROM municipalities")[0]["n"] > 0


# --- the load -------------------------------------------------------------------


def _rows(sql_rows: list) -> list[dict]:
    return [dict(row) for row in sql_rows]


def test_load_gives_the_same_rows_value_for_value(tmp_path, tmp_path_factory):
    s = _seed()
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    # What a database the migrations built holds: a city, and rows of tables that point at it.
    _copy_sql(run, "INSERT INTO municipalities (id, slug, name, adapter_class) VALUES (1, 'seeded', 'Seeded', 'X')")
    _copy_sql(run, "INSERT INTO districts (municipality_id, name) VALUES (1, 'District 1'), (1, 'District 2')")
    _copy_sql(run, "INSERT INTO council_members (municipality_id, name) VALUES (1, 'A Member')")
    out, manifest = _export(tmp_path)

    loaded = ps.load_snapshot(run, out)

    assert loaded["database"] == _copy_name()
    assert loaded["source_database"] == _database_of(_test_url())
    assert loaded["exported_at"] == manifest["exported_at"]
    assert loaded["tables"] == [(table, len(s["expect"][table])) for table in TABLES]
    # Every table that lost rows is named, the two the truncate reached by its cascade too.
    assert loaded["cleared"] == [("council_members", 1), ("districts", 2), ("municipalities", 1)]
    assert [row["slug"] for row in _copy_sql(run, "SELECT slug FROM municipalities")] == [SLUG]
    # Four columns point at tables the export does not carry; one member row names a
    # council member of another city, who is not in the export.
    assert loaded["nulled"] == [
        ("council_members", "district_id", "districts", 1),
        ("meetings", "calendar_event_id", "city_calendar_events", 0),
        ("meetings", "hidden_by", "admin_users", 0),
        ("meetings", "type_locked_by", "admin_users", 0),
        ("member_votes", "council_member_id", "council_members", 1),
    ]
    for table in TABLES:
        with db_cursor() as cur:
            cur.execute(f"SELECT * FROM {table} WHERE id = ANY(%s) ORDER BY id", (s["expect"][table],))
            expected = _rows(cur.fetchall())
        if table == "council_members":
            assert [row["district_id"] for row in expected] == [s["district"], None]
            for row in expected:
                row["district_id"] = None
        if table == "member_votes":
            for row in expected:
                if row["id"] == s["mv_stranger"]:
                    assert row["council_member_id"] == s["stranger"]
                    row["council_member_id"] = None
        assert _rows(_copy_sql(run, f"SELECT * FROM {table} ORDER BY id")) == expected, table
    # The columns of migration 053 came with the rows, since this source has them.
    assert [row["vote_role"] for row in _copy_sql(run, "SELECT vote_role FROM votes ORDER BY id")] == [
        "adoption", None, None, None]
    # What the copy's own triggers would have written over is as it was exported.
    assert _copy_sql(run, "SELECT search_vector::text AS v FROM agenda_items ORDER BY id LIMIT 1")[0]["v"] == (
        "'card':4 'its':3 'of':2 'words':1")
    assert _copy_sql(run, "SELECT count(*) AS n FROM meetings WHERE updated_at >= now() - interval '1 second' "
                          "AND updated_at > created_at")[0]["n"] == 0
    assert _copy_sql(run, "SELECT count(*) AS n FROM pg_trigger WHERE NOT tgisinternal AND tgenabled <> 'O'"
                     )[0]["n"] == 0
    assert _copy_sql(run, "SELECT count(*) AS n FROM districts")[0]["n"] == 0

    # Each id sequence stands above the highest id loaded.
    for table in TABLES:
        highest = max(s["expect"][table])
        last = _copy_sql(run, f"SELECT last_value, is_called FROM {table}_id_seq")[0]
        assert (last["last_value"], last["is_called"]) == (highest, True), table
    new_id = _copy_sql(
        run, "INSERT INTO agenda_items (meeting_id, title) VALUES (%s, 'a new row') RETURNING id", (s["m478"],))
    assert new_id[0]["id"] == max(s["expect"]["agenda_items"]) + 1

    snapshot = _copy_sql(run, "SELECT * FROM pilot_snapshot")
    assert len(snapshot) == 1
    assert snapshot[0]["manifest"] == manifest


def test_load_leaves_null_the_columns_of_migration_053_when_the_source_has_not_applied_it(tmp_path,
                                                                                         tmp_path_factory):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    for table, columns in MIGRATION_053.items():
        _without_columns(out, table, columns)

    loaded = ps.load_snapshot(run, out)

    assert dict(loaded["tables"])["votes"] == 4
    assert _rows(_copy_sql(run, "SELECT no_item_reason, vote_role FROM votes ORDER BY id")) == [
        {"no_item_reason": None, "vote_role": None}] * 4
    assert _rows(_copy_sql(run, "SELECT is_active, deactivated_reason FROM vote_agenda_items ORDER BY id")) == [
        {"is_active": True, "deactivated_reason": None}, {"is_active": False, "deactivated_reason": None}]
    # The source rows did hold values in those columns.
    with db_cursor() as cur:
        cur.execute("SELECT count(*) AS n FROM votes v JOIN meetings m ON m.id = v.meeting_id "
                    "JOIN municipalities mu ON mu.id = m.municipality_id "
                    "WHERE mu.slug = %s AND (v.vote_role IS NOT NULL OR v.no_item_reason IS NOT NULL)", (SLUG,))
        assert cur.fetchone()["n"] == 2


def _assert_copy_untouched(run: Path) -> None:
    assert _copy_sql(run, "SELECT to_regclass('pilot_snapshot') AS t")[0]["t"] is None
    for table in TABLES:
        assert _copy_sql(run, f"SELECT count(*) AS n FROM {table}")[0]["n"] == 0, table


def test_load_refuses_by_name_a_column_the_copy_lacks(tmp_path, tmp_path_factory):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, manifest = _export(tmp_path)
    columns = manifest["tables"]["votes"]["columns"] + ["a_later_column"]
    _rewrite(out, "votes", columns, [row + ["x"] for row in _file_rows(out, "votes")])

    with pytest.raises(ps.Refused, match=r"votes\.a_later_column"):
        ps.load_snapshot(run, out)
    _assert_copy_untouched(run)


def _run_naming(tmp_path: Path, url: str) -> Path:
    run = tmp_path / "other-run"
    run.mkdir()
    (run / "database-url").write_text(url + "\n")
    return run


def test_load_refuses_a_database_of_another_name_before_it_connects(tmp_path, monkeypatch, capsys):
    ps = _ps()
    out, _ = _export(tmp_path)
    run = _run_naming(tmp_path, _test_url())
    before = _source_sums()

    def no_connection(*args, **kwargs):
        raise AssertionError("a connection was made")

    monkeypatch.setattr(ps, "_connect", no_connection)
    with pytest.raises(ps.Refused, match="docket_pilot_"):
        ps.load_snapshot(run, out)
    assert _script_main()(["load", "--run", str(run), "--from", str(out)]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("refused: ")
    assert "://" not in captured.err
    assert _source_sums() == before


def test_load_into_the_test_database_is_refused_and_its_rows_are_what_they_were(tmp_path, capsys):
    """The plan's acceptance, with the real connection in place."""
    out, _ = _export(tmp_path)
    run = _run_naming(tmp_path, _test_url())
    before = _source_sums()
    assert _script_main()(["load", "--run", str(run), "--from", str(out)]) == 3
    assert capsys.readouterr().err.startswith("refused: ")
    assert _source_sums() == before


def test_load_refuses_a_copy_on_another_machine_before_it_connects(tmp_path, monkeypatch):
    ps = _ps()
    out, _ = _export(tmp_path)
    run = _run_naming(tmp_path, "postgresql://pilot_leak_user:pilot_leak_secret@db.pilot-leak.example/docket_pilot_x")

    def no_connection(*args, **kwargs):
        raise AssertionError("a connection was made")

    monkeypatch.setattr(ps, "_connect", no_connection)
    with pytest.raises(ps.Refused, match="not this machine") as refusal:
        ps.load_snapshot(run, out)
    assert "pilot" not in str(refusal.value).replace("docket_pilot_", "")


def test_a_second_load_is_refused_and_changes_nothing(tmp_path, tmp_path_factory):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    ps.load_snapshot(run, out)
    counts = {table: _copy_sql(run, f"SELECT count(*) AS n FROM {table}")[0]["n"] for table in TABLES}

    with pytest.raises(ps.Refused, match="not empty"):
        ps.load_snapshot(run, out)
    assert {table: _copy_sql(run, f"SELECT count(*) AS n FROM {table}")[0]["n"] for table in TABLES} == counts
    assert _copy_sql(run, "SELECT count(*) AS n FROM pilot_snapshot")[0]["n"] == 1


def test_a_second_load_is_refused_though_the_first_brought_no_meeting(tmp_path, tmp_path_factory):
    _seed()
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out = tmp_path / "no-meeting"
    out.mkdir()
    assert ps.export_snapshot(SLUG, [1999], out)["tables"]["meetings"]["rows"] == 0
    loaded = ps.load_snapshot(run, out)
    assert dict(loaded["tables"]) == {**{table: 0 for table in TABLES}, "municipalities": 1, "council_members": 2}
    # A column that points inside the export is listed only when a row of it was changed.
    assert loaded["nulled"] == [
        ("council_members", "district_id", "districts", 1),
        ("meetings", "calendar_event_id", "city_calendar_events", 0),
        ("meetings", "hidden_by", "admin_users", 0),
        ("meetings", "type_locked_by", "admin_users", 0),
    ]
    snapshot = _rows(_copy_sql(run, "SELECT id, loaded_at FROM pilot_snapshot"))

    with pytest.raises(ps.Refused, match="not empty"):
        ps.load_snapshot(run, out)
    assert _rows(_copy_sql(run, "SELECT id, loaded_at FROM pilot_snapshot")) == snapshot


def test_load_refuses_by_name_a_column_that_must_be_set_null_and_may_not_be(tmp_path, tmp_path_factory):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    _copy_sql(run, "ALTER TABLE meetings ALTER COLUMN hidden_by SET NOT NULL")
    try:
        with pytest.raises(ps.Refused, match=r"meetings\.hidden_by points at admin_users"):
            ps.load_snapshot(run, out)
        _assert_copy_untouched(run)
    finally:
        _copy_sql(run, "ALTER TABLE meetings ALTER COLUMN hidden_by DROP NOT NULL")


def test_load_refuses_a_copy_whose_meetings_table_holds_a_row(tmp_path, tmp_path_factory):
    s = _seed()
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    _copy_sql(run, "INSERT INTO municipalities (id, slug, name, adapter_class) VALUES (%s, 'here', 'Here', 'X')",
              (s["city"],))
    _copy_sql(run, "INSERT INTO meetings (municipality_id, title) VALUES (%s, 'already here')", (s["city"],))

    with pytest.raises(ps.Refused, match="not empty"):
        ps.load_snapshot(run, out)
    assert _rows(_copy_sql(run, "SELECT title FROM meetings")) == [{"title": "already here"}]
    assert _copy_sql(run, "SELECT to_regclass('pilot_snapshot') AS t")[0]["t"] is None


@pytest.mark.parametrize("change", ["a byte of a file", "a row count", "a file is missing", "a table is missing",
                                    "a table more", "no manifest"])
def test_load_refuses_files_that_are_not_the_manifests(change, tmp_path, tmp_path_factory):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, manifest = _export(tmp_path)
    path = out / "votes.copy"
    if change == "a byte of a file":
        data = path.read_bytes()
        assert b"passed" in data
        path.write_bytes(data.replace(b"passed", b"failed", 1))
    elif change == "a row count":
        manifest["tables"]["votes"]["rows"] += 1
        (out / "manifest.json").write_text(json.dumps(manifest))
    elif change == "a file is missing":
        path.unlink()
    elif change == "a table is missing":
        del manifest["tables"]["minutes_texts"]
        (out / "manifest.json").write_text(json.dumps(manifest))
    elif change == "a table more":
        manifest["tables"]["districts"] = {"columns": ["id"], "rows": 0, "sha256": hashlib.sha256(b"").hexdigest()}
        (out / "districts.copy").write_bytes(b"")
        (out / "manifest.json").write_text(json.dumps(manifest))
    else:
        (out / "manifest.json").unlink()

    names = {"a table is missing": "minutes_texts", "a table more": "districts", "no manifest": r"manifest\.json"}
    with pytest.raises(ps.Refused, match=names.get(change, r"votes\.copy")):
        ps.load_snapshot(run, out)
    _assert_copy_untouched(run)


def test_load_is_one_transaction(tmp_path, tmp_path_factory):
    """A link to an item the files do not hold fails the seventh table; the six before it
    are not left behind."""
    s = _seed()
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, manifest = _export(tmp_path)
    columns = manifest["tables"]["vote_agenda_items"]["columns"]
    rows = _file_rows(out, "vote_agenda_items")
    stray = list(rows[0])
    stray[columns.index("id")] = str(s["l_outside"])
    stray[columns.index("vote_id")] = str(s["v4"])
    stray[columns.index("agenda_item_id")] = str(s["i_2015"])
    _rewrite(out, "vote_agenda_items", columns, rows + [stray])

    with pytest.raises(psycopg2.errors.ForeignKeyViolation):
        ps.load_snapshot(run, out)
    _assert_copy_untouched(run)


def test_load_that_fails_after_its_last_table_leaves_nothing(tmp_path, tmp_path_factory, monkeypatch):
    """An error that is not the database's, raised when every table is in and the snapshot
    row is about to be written: the transaction is still good, and it is rolled back."""
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)

    def failing(value):
        raise RuntimeError("after the last table")

    monkeypatch.setattr(ps.psycopg2.extras, "Json", failing)
    with pytest.raises(RuntimeError, match="after the last table"):
        ps.load_snapshot(run, out)
    monkeypatch.undo()
    _assert_copy_untouched(run)


def test_load_script_prints_a_line_for_each_table(tmp_path, tmp_path_factory, capsys):
    run = _empty_copy(tmp_path_factory)
    _copy_sql(run, "INSERT INTO municipalities (slug, name, adapter_class) VALUES ('seeded', 'Seeded', 'X')")
    out, manifest = _export(tmp_path)

    assert _script_main()(["load", "--run", str(run), "--from", str(out)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        "cleared: municipalities rows=1 (rows the migrations seeded)",
        "municipalities rows=1",
        "council_members rows=2",
        "meetings rows=5",
        "agenda_items rows=3",
        "votes rows=4",
        "member_votes rows=4",
        "vote_agenda_items rows=2",
        "minutes_texts rows=1",
        "set NULL: council_members.district_id rows=1 (districts is not in the export)",
        "set NULL: meetings.calendar_event_id rows=0 (city_calendar_events is not in the export)",
        "set NULL: meetings.hidden_by rows=0 (admin_users is not in the export)",
        "set NULL: meetings.type_locked_by rows=0 (admin_users is not in the export)",
        "set NULL: member_votes.council_member_id rows=1 (their council_members row is not in the export)",
        f"loaded: 8 tables from {_database_of(_test_url())} as of {manifest['exported_at']}",
    ]


# --- url ------------------------------------------------------------------------


def test_url_gives_the_address_of_a_loaded_copy_alone(tmp_path, tmp_path_factory, capsys):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    address = (run / "database-url").read_text().strip()

    # Created and not loaded: no pilot_snapshot table.
    with pytest.raises(ps.NotTheCopy, match="holds no pilot_snapshot table"):
        ps.copy_url(run)
    assert _script_main()(["url", "--run", str(run)]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("refused: ")
    assert "://" not in captured.err

    out, _ = _export(tmp_path)
    ps.load_snapshot(run, out)
    assert ps.copy_url(run) == address
    assert _script_main()(["url", "--run", str(run)]) == 0
    captured = capsys.readouterr()
    assert captured.out == address + "\n"
    assert captured.err == ""

    # The table is there and holds no row, or two: not a loaded copy.
    _copy_sql(run, "DELETE FROM pilot_snapshot")
    with pytest.raises(ps.NotTheCopy, match="holds 0 rows of pilot_snapshot"):
        ps.copy_url(run)
    _copy_sql(run, "INSERT INTO pilot_snapshot (id, manifest) VALUES (1, '{}'), (2, '{}')")
    with pytest.raises(ps.NotTheCopy, match="holds 2 rows of pilot_snapshot"):
        ps.copy_url(run)
    assert _script_main()(["url", "--run", str(run)]) == 3
    assert capsys.readouterr().out == ""


def test_url_is_refused_for_a_database_of_another_name_though_it_holds_the_table(tmp_path, capsys):
    """The test database is given a `pilot_snapshot` table with one row, so that the name
    is the one thing that tells it from a copy."""
    ps = _ps()
    run = _run_naming(tmp_path, _test_url())
    with db_cursor() as cur:
        cur.execute("CREATE TABLE pilot_snapshot (id integer PRIMARY KEY, manifest jsonb NOT NULL)")
        cur.execute("INSERT INTO pilot_snapshot VALUES (1, '{}')")
    try:
        with pytest.raises(ps.NotTheCopy, match="docket_pilot_"):
            ps.copy_url(run)
        assert _script_main()(["url", "--run", str(run)]) == 3
        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err.startswith("refused: ")
        with pytest.raises(ps.NotTheCopy, match="docket_pilot_"):
            ps.list_meetings(run)
    finally:
        with db_cursor() as cur:
            cur.execute("DROP TABLE pilot_snapshot")


def test_url_is_refused_with_no_address_file_and_with_one_that_is_no_address(tmp_path, capsys):
    ps = _ps()
    with pytest.raises(ps.NotTheCopy, match="database-url"):
        ps.copy_url(tmp_path)
    assert _script_main()(["url", "--run", str(tmp_path)]) == 3
    assert capsys.readouterr().out == ""
    (tmp_path / "database-url").write_text("\n")
    with pytest.raises(ps.NotTheCopy):
        ps.copy_url(tmp_path)
    (tmp_path / "database-url").write_text("dbname=docket_pilot_x host=localhost\n")
    with pytest.raises(ps.NotTheCopy):
        ps.copy_url(tmp_path)


def test_url_is_refused_when_the_copy_does_not_exist(tmp_path, capsys):
    ps = _ps()
    run = _run_naming(tmp_path, _with_database(_test_url(), "docket_pilot_t_no_such_database"))
    with pytest.raises(ps.NotTheCopy) as refusal:
        ps.copy_url(run)
    # What the server said of the failed connection (its host, its port) is not the reason.
    assert str(refusal.value) == (
        "the database docket_pilot_t_no_such_database cannot be reached; `create` makes it")
    assert _script_main()(["url", "--run", str(run)]) == 3
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == f"refused: {refusal.value}\n"


# --- meetings -------------------------------------------------------------------


def test_meetings_lists_each_meeting_with_its_class_and_each_year(tmp_path, tmp_path_factory, capsys):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)

    # Not for a copy that is not loaded.
    with pytest.raises(ps.NotTheCopy):
        ps.list_meetings(run)
    assert _script_main()(["meetings", "--run", str(run)]) == 3
    assert capsys.readouterr().out == ""

    out, _ = _export(tmp_path)
    ps.load_snapshot(run, out)
    assert _script_main()(["meetings", "--run", str(run)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        "2010-03-23 clip 453 council tuning items=0 minutes votes=0 video votes=0 agenda link=no minutes link=no",
        "2010-08-24 clip 478 council tuning items=2 minutes votes=1 video votes=1 agenda link=yes minutes link=yes",
        ("2016-04-12 clip 952 council held_out items=1 minutes votes=2 video votes=0 agenda link=yes "
         "minutes link=yes"),
        "2016-04-19 clip 953 other reserve items=0 minutes votes=0 video votes=0 agenda link=yes minutes link=yes",
        "2016-05-02 clip - committee - items=0 minutes votes=0 video votes=0 agenda link=no minutes link=no",
        "2010: meetings=2 held_out=0 reserve=0 tuning=2 votes=2",
        "2016: meetings=3 held_out=1 reserve=1 tuning=0 votes=2 no clip id=1",
    ]


def test_url_and_meetings_run_in_a_session_that_may_not_write(tmp_path, tmp_path_factory, monkeypatch):
    ps = _ps()
    run = _empty_copy(tmp_path_factory)
    out, _ = _export(tmp_path)
    ps.load_snapshot(run, out)
    before = {table: _copy_sql(run, f"SELECT md5(string_agg(t::text, '|' ORDER BY t.id)) AS h FROM {table} t")
              for table in TABLES}
    monkeypatch.setenv("PGOPTIONS", "-c default_transaction_read_only=on")
    listing = ps.list_meetings(run)
    assert ps.copy_url(run)
    monkeypatch.delenv("PGOPTIONS")
    assert len(listing["meetings"]) == 5
    assert before == {table: _copy_sql(run, f"SELECT md5(string_agg(t::text, '|' ORDER BY t.id)) AS h FROM {table} t")
                      for table in TABLES}
