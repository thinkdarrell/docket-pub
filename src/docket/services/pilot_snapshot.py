"""The pilot's local copy: a city's rows for named years, exported from any database in one
read-only transaction to files, and loaded into a database of this machine whose name
begins `docket_pilot_` and into no other.

The vote-linking pilot (plan `birmingham-vote-linking-pilot`) writes nothing to production.
It reads the three years' rows from production once, read-only, and does every write on a
copy. This module is the whole of that boundary, and each of its five functions refuses
what would cross it:

- `create_copy` makes the copy's database on the server `DATABASE_URL` names and builds
  its schema with the migration runner. It refuses a server that is not this machine
  before it connects, a name that does not begin `docket_pilot_`, and a database that
  exists unless told to replace it. `_drop_database` is the one place a database is
  dropped, and it drops no database whose name does not begin `docket_pilot_`.
- `export_snapshot` reads the database `DATABASE_URL` names in one transaction declared
  `ISOLATION LEVEL REPEATABLE READ, READ ONLY`: every statement is a SELECT, a SET LOCAL
  of an output format, or a COPY of a SELECT to the client, so it runs in a session that
  may not write, and the eight files are of one snapshot. It never puts the address it
  read, or any part of it, in the manifest, in a file or in an error: the manifest holds
  the database's own name as the server gives it and nothing of where it is.
- `load_snapshot` loads the files into the database `<run>/database-url` names. It refuses
  a name that does not begin `docket_pilot_` and a server that is not this machine before
  it connects, files that are not the manifest's before it connects, and a database that
  is not empty; the load is one transaction.
- `copy_url` gives the copy's address only for a database of that name that holds one row
  of `pilot_snapshot`, the table the load makes and production never has.
- `list_meetings` lists the copy's meetings with their class.

The connections here are opened with `_connect` and not with `docket.db.db`, which binds
the one address `docket.config` read at import: this module reaches three databases (the
source, the server's `postgres` database, the copy), two of them named by a file.

The files. `<table>.copy` is PostgreSQL's COPY text format, one line per row in id order,
every column that is not generated, written with fixed output settings (`_FORMATS`) so
that a date or a time reads the same whatever the source's settings. `manifest.json`
holds `exported_at`, `source_database`, `server_version`, `highest_migration`, `slug`,
`years`, `links_left_out` and, under `tables`, for each table in the order of `TABLES`
its `columns`, `rows` and `sha256`.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import psycopg2
import psycopg2.extensions
import psycopg2.extras

from docket import config

COPY_PREFIX = "docket_pilot_"
COPY_NAME = "docket_pilot_votes"
# In the order the foreign keys need: each table after the tables it points at.
TABLES = ("municipalities", "council_members", "meetings", "agenda_items", "votes", "member_votes",
          "vote_agenda_items", "minutes_texts")

_CLASSES = ("held_out", "reserve", "tuning", "tuning")
_COPY_NAME_RE = re.compile(r"docket_pilot_[a-z0-9_]+\Z")
_URL_RE = re.compile(r"(?P<server>[a-z]+://[^/?#]*)/(?P<name>[^/?#]+)(?P<query>\?[^#]*)?\Z")
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
_LOCAL_ADDRESSES = ("127.0.0.1", "::1")
# The same on the way out and on the way in, so that the text of a value does not depend
# on a setting of the source's role or database or of the shell (PGCLIENTENCODING,
# PGOPTIONS). Each is a SET LOCAL, which a read-only transaction allows. The eight tables
# hold no interval and no bytea column, whose text other settings shape, and psycopg2
# itself sets the date style to ISO on every connection it opens.
_FORMATS = (
    "SET LOCAL client_encoding = 'UTF8'",
    "SET LOCAL timezone = 'UTC'",
    "SET LOCAL extra_float_digits = 1",
)


class Refused(Exception):
    """The command would have crossed the copy's boundary, or met a state it does not write over."""


class NotTheCopy(Refused):
    """The database a run directory names is not a loaded copy."""


def meeting_class(external_id: str) -> str:
    """A meeting's class, `held_out`, `reserve` or `tuning`, by the arithmetic of its clip id.

    `int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 is `held_out`, 1 is `reserve`, 2
    and 3 are `tuning`. Fixed before any row is read, so that nobody chooses which
    meetings the bar is measured on.
    """
    return _CLASSES[int(hashlib.md5(external_id.encode()).hexdigest()[:8], 16) % 4]


# --- addresses ------------------------------------------------------------------


def _connect(dsn: str):
    return psycopg2.connect(dsn)


def _source_address() -> str:
    """The address `DATABASE_URL` gives, refused when it is empty: libpq would then choose a
    database of its own."""
    address = (config.DATABASE_URL or "").strip()
    if not address:
        raise Refused("DATABASE_URL is empty; the command reads the address of its database from it")
    return address


def _split(url: str) -> tuple[str, str, str]:
    """`(<scheme>://<server>, <database>, <?query or ''>)` of an address. The address is not
    in the refusal."""
    match = _URL_RE.match(url.strip())
    if match is None:
        raise Refused("the address is not written <scheme>://<server>/<database>")
    return match["server"], match["name"], match["query"] or ""


def _is_local(dsn: str) -> bool:
    """Whether every host the address can reach is this machine: `localhost`, `127.0.0.1`,
    `::1` or a socket path. With no host in the address the host is the one libpq would
    take from `PGHOST`, and with none there the local socket. An address that names a
    service file's entry is not read further and is not local."""
    try:
        parts = psycopg2.extensions.parse_dsn(dsn)
    except psycopg2.Error:
        return False
    if parts.get("service") or os.environ.get("PGSERVICE"):
        return False
    hosts = parts.get("host") or os.environ.get("PGHOST") or ""
    addresses = parts.get("hostaddr") or os.environ.get("PGHOSTADDR") or ""
    for host in hosts.split(","):
        if host and host not in _LOCAL_HOSTS and not host.startswith("/"):
            return False
    for address in addresses.split(","):
        if address and address not in _LOCAL_ADDRESSES:
            return False
    return True


def _require_copy_name(name: str) -> None:
    if _COPY_NAME_RE.match(name) is None:
        raise Refused(f"the name {name!r} does not begin {COPY_PREFIX} followed by lower-case letters, digits or _")


def _copy_address(run_dir: Path) -> tuple[str, str]:
    """The address in `<run>/database-url` and the database it names, refused unless the name
    begins `docket_pilot_` and the server is this machine. Nothing is connected to."""
    path = Path(run_dir) / "database-url"
    try:
        url = path.read_text().strip()
    except OSError:
        raise NotTheCopy(f"{path} cannot be read; `create` writes it") from None
    try:
        _, name, _ = _split(url)
    except Refused:
        raise NotTheCopy(f"{path} does not hold an address written <scheme>://<server>/<database>") from None
    if not name.startswith(COPY_PREFIX):
        raise NotTheCopy(f"the database {path} names, {name}, does not begin {COPY_PREFIX}")
    if not _is_local(url):
        raise NotTheCopy(f"the server {path} names is not this machine")
    return url, name


# --- create ---------------------------------------------------------------------


def _drop_database(maintenance_dsn: str, name: str) -> None:
    """Drop the database `name`, which must be a copy's. The one DROP DATABASE of this module.

    FORCE ends the sessions a command left connected; the server refuses it while an
    autovacuum worker is in the database and the role is not a superuser, where a plain
    DROP stops the worker and is refused while a session is connected. So: FORCE, then
    plain, then FORCE once more, whose error is the one raised (`tools/test-db`).
    """
    _require_copy_name(name)
    conn = _connect(maintenance_dsn)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            for statement in (f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)', f'DROP DATABASE IF EXISTS "{name}"'):
                try:
                    cur.execute(statement)
                    return
                except psycopg2.Error:
                    pass
            cur.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    finally:
        conn.close()


def create_copy(run_dir: Path, *, replace: bool = False, name: str = COPY_NAME) -> str:
    """Make the database `name` on the server `DATABASE_URL` names, build its schema, and
    write its address to `<run_dir>/database-url`. Returns the name.

    Refused (`Refused`), in this order and each before any connection: a name that does
    not begin `docket_pilot_`; a server that is not this machine (`_is_local`). Then,
    connected to the server's `postgres` database: a database of that name that exists,
    unless `replace`, which drops it first. The schema is built by the migration runner
    in a process of its own with `DATABASE_URL` set to the new database (`docket.config`
    reads the variable once, at import); when the runner fails the half-built database is
    dropped and `RuntimeError` is raised. The address file is readable by its owner
    alone: it holds this machine's database password.
    """
    _require_copy_name(name)
    source = _source_address()
    if not _is_local(source):
        raise Refused("the server DATABASE_URL names is not this machine; the copy is made on this machine only")
    server, _, query = _split(source)
    maintenance = f"{server}/postgres{query}"
    address = f"{server}/{name}{query}"

    conn = _connect(maintenance)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,))
            exists = cur.fetchone() is not None
            if exists and not replace:
                raise Refused(f"the database {name} exists; --replace drops it and builds it again")
            if exists:
                _drop_database(maintenance, name)
            cur.execute(f'CREATE DATABASE "{name}"')
    finally:
        conn.close()

    runner = subprocess.run(
        [sys.executable, "-m", "docket.migrations.runner"],
        env={**os.environ, "DATABASE_URL": address}, capture_output=True, text=True, check=False,
    )
    if runner.returncode != 0:
        _drop_database(maintenance, name)
        raise RuntimeError(f"the migration runner exited {runner.returncode}; the database {name} was dropped")

    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)
    path = run_dir / "database-url"
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(handle, "w") as out:
        os.fchmod(out.fileno(), 0o600)
        out.write(address + "\n")
    return name


# --- export ---------------------------------------------------------------------


def _columns(cur, table: str) -> list[str]:
    """The table's columns that are not generated, in the table's order."""
    cur.execute(
        """SELECT a.attname FROM pg_attribute a
            WHERE a.attrelid = %s::regclass AND a.attnum > 0 AND NOT a.attisdropped AND a.attgenerated = ''
            ORDER BY a.attnum""",
        (table,),
    )
    return [row[0] for row in cur.fetchall()]


def _column_list(columns: Sequence[str]) -> str:
    return ", ".join('"' + column.replace('"', '""') + '"' for column in columns)


def _copy_out(cur, table: str, columns: Sequence[str], where: str, path: Path) -> tuple[int, str]:
    """Write the table's rows that `where` takes to `path`, in id order. Returns the row
    count and the file's sha256."""
    with open(path, "wb") as out:
        cur.copy_expert(f"COPY (SELECT {_column_list(columns)} FROM {table} WHERE {where} ORDER BY id) TO STDOUT", out)
    rows = cur.rowcount
    data = path.read_bytes()
    lines = data.count(b"\n")
    if lines != rows:
        raise RuntimeError(f"{path.name} holds {lines} lines where the server sent {rows} rows")
    return rows, hashlib.sha256(data).hexdigest()


def export_snapshot(slug: str, years: Sequence[int], out_dir: Path) -> dict:
    """Write the city's rows for the named years to `out_dir`, and return the manifest.

    The rows: the city's row of `municipalities`, its `council_members`, its `meetings`
    whose `meeting_date` falls in a named year, those meetings' `agenda_items`, `votes`
    and `minutes_texts`, and those votes' `member_votes` and `vote_agenda_items`. A link
    whose item is not among those items is left out and counted (`links_left_out`).

    One transaction, declared `ISOLATION LEVEL REPEATABLE READ, READ ONLY` before its
    first statement, and rolled back at the end: nothing is written to the database, and
    the eight files are of one snapshot. Raises `Refused` for a directory that already
    holds a manifest and for an empty `DATABASE_URL` (nothing is read), and `ValueError`
    for an unknown slug or no year (no file is written). The manifest is written last, so a directory with no manifest
    is not an export.
    """
    years = sorted({int(year) for year in years})
    if not years:
        raise ValueError("no year was named")
    out_dir = Path(out_dir)
    if (out_dir / "manifest.json").exists():
        raise Refused(f"{out_dir} already holds a manifest; a new export goes to a new directory")

    conn = _connect(_source_address())
    try:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            for statement in _FORMATS:
                cur.execute(statement)
            cur.execute("SELECT id FROM municipalities WHERE slug = %s", (slug,))
            row = cur.fetchone()
            if row is None:
                raise ValueError(f"no municipality with slug {slug!r}")
            city_id = row[0]
            cur.execute(
                """SELECT to_char(now() AT TIME ZONE 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS"Z"'), current_database(),
                          current_setting('server_version'), (SELECT max(version) FROM schema_migrations)"""
            )
            exported_at, database, server_version, highest_migration = cur.fetchone()

            meetings = cur.mogrify(
                "municipality_id = %s AND extract(year FROM meeting_date)::int = ANY(%s)", (city_id, years)).decode()
            of_meetings = f"meeting_id IN (SELECT id FROM meetings WHERE {meetings})"
            of_votes = f"vote_id IN (SELECT id FROM votes WHERE {of_meetings})"
            of_items = f"agenda_item_id IN (SELECT id FROM agenda_items WHERE {of_meetings})"
            where = {
                "municipalities": cur.mogrify("id = %s", (city_id,)).decode(),
                "council_members": cur.mogrify("municipality_id = %s", (city_id,)).decode(),
                "meetings": meetings,
                "agenda_items": of_meetings,
                "votes": of_meetings,
                "member_votes": of_votes,
                "vote_agenda_items": f"{of_votes} AND {of_items}",
                "minutes_texts": of_meetings,
            }

            out_dir.mkdir(parents=True, exist_ok=True)
            tables: dict = {}
            for table in TABLES:
                columns = _columns(cur, table)
                rows, sha256 = _copy_out(cur, table, columns, where[table], out_dir / f"{table}.copy")
                tables[table] = {"columns": columns, "rows": rows, "sha256": sha256}
            cur.execute(f"SELECT count(*) FROM vote_agenda_items WHERE {of_votes} AND NOT ({of_items})")
            links_left_out = cur.fetchone()[0]
    finally:
        conn.rollback()
        conn.close()

    manifest = {
        "exported_at": exported_at,
        "source_database": database,
        "server_version": server_version,
        "highest_migration": highest_migration,
        "slug": slug,
        "years": years,
        "links_left_out": links_left_out,
        "tables": tables,
    }
    partial = out_dir / "manifest.json.partial"
    partial.write_text(json.dumps(manifest, indent=1) + "\n")
    partial.replace(out_dir / "manifest.json")
    return manifest


# --- load -----------------------------------------------------------------------


def _read_manifest(from_dir: Path) -> dict:
    """The manifest of an export, refused unless it names exactly the tables of `TABLES` and
    each table's file has the manifest's sha256 and row count."""
    from_dir = Path(from_dir)
    try:
        manifest = json.loads((from_dir / "manifest.json").read_text())
        tables = dict(manifest["tables"])
    except (OSError, ValueError, KeyError, TypeError):
        raise Refused(f"{from_dir} holds no manifest.json that can be read; `export` writes it last") from None
    for table in TABLES:
        if table not in tables:
            raise Refused(f"the manifest names no table {table}")
    for table in tables:
        if table not in TABLES:
            raise Refused(f"the manifest names a table this command does not load: {table}")
    for table in TABLES:
        path = from_dir / f"{table}.copy"
        try:
            data = path.read_bytes()
        except OSError:
            raise Refused(f"{path.name} cannot be read") from None
        if hashlib.sha256(data).hexdigest() != tables[table]["sha256"]:
            raise Refused(f"{path.name} is not the file the manifest names: its sha256 differs")
        lines = data.count(b"\n")
        if lines != tables[table]["rows"]:
            raise Refused(f"{path.name} holds {lines} rows where the manifest says {tables[table]['rows']}")
    return manifest


def _snapshot_rows(cur) -> int | None:
    """The rows of `pilot_snapshot`, or None when the database has no such table."""
    cur.execute("SELECT to_regclass('public.pilot_snapshot')")
    if cur.fetchone()[0] is None:
        return None
    cur.execute("SELECT count(*) FROM pilot_snapshot")
    return cur.fetchone()[0]


def _row_counts(cur) -> dict[str, int]:
    """The row count of every table of the public schema."""
    cur.execute(
        """SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE c.relkind = 'r' AND n.nspname = 'public' ORDER BY c.relname""")
    counts = {}
    for (table,) in cur.fetchall():
        cur.execute(f"SELECT count(*) FROM {_column_list([table])}")
        counts[table] = cur.fetchone()[0]
    return counts


def _foreign_keys(cur) -> list[tuple[str, str, str, str, bool]]:
    """`(table, column, target table, target column, not null)` for every one-column foreign
    key of the tables of `TABLES`."""
    cur.execute(
        """SELECT c.conrelid::regclass::text, a.attname, c.confrelid::regclass::text, fa.attname, a.attnotnull
             FROM pg_constraint c
             JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = c.conkey[1]
             JOIN pg_attribute fa ON fa.attrelid = c.confrelid AND fa.attnum = c.confkey[1]
            WHERE c.contype = 'f' AND array_length(c.conkey, 1) = 1 AND c.conrelid = ANY(%s::regclass[])
            ORDER BY 1, 2""",
        (list(TABLES),),
    )
    return [tuple(row) for row in cur.fetchall()]


def load_snapshot(run_dir: Path, from_dir: Path) -> dict:
    """Load the export in `from_dir` into the database `<run_dir>/database-url` names.

    Refused (`Refused`), in this order: before any connection, a database whose name does
    not begin `docket_pilot_` or whose server is not this machine (`_copy_address`), and
    files that are not the manifest's (`_read_manifest`); then, connected, a database that
    is not empty (its `meetings` table holds a row, or it has a `pilot_snapshot` table),
    a column of the files that the copy's table lacks, named, and a column that must be
    set NULL and may not be.

    Then, in the same transaction: the eight tables are emptied, with every table that
    points at them (TRUNCATE ... CASCADE), of the rows the migrations seeded, and
    `cleared` names each table that lost rows, in the order of their names; each table's file is
    read into a temporary table, and from there into the table, in the order of `TABLES`.
    On the way, a foreign-key column that points at a table the export does not carry is
    set NULL on every row, and one that may be NULL and points at a row the export does
    not hold is set NULL on that row (`nulled`). The tables' own triggers are off while
    their rows go in, so that every exported column holds the exported value
    (`meetings.updated_at`, both `search_vector`s). A column of the copy that the files lack
    takes its default, which for the three of migration 053 is NULL. Each table's id
    sequence is set to its highest id, and the manifest is recorded as the one row of
    `pilot_snapshot`, the table that makes this database the copy. Any error rolls the
    whole load back.

    Returns `{"database", "source_database", "exported_at", "cleared": [(table, rows)],
    "tables": [(table, rows)], "nulled": [(table, column, target table, rows)]}`;
    `nulled` holds every column that points outside the export, and a column that points
    inside it only when a row was changed.
    """
    url, name = _copy_address(run_dir)
    manifest = _read_manifest(from_dir)
    from_dir = Path(from_dir)

    conn = _connect(url)
    try:
        with conn.cursor() as cur:
            for statement in _FORMATS:
                cur.execute(statement)
            cur.execute("SELECT EXISTS (SELECT 1 FROM meetings)")
            if cur.fetchone()[0] or _snapshot_rows(cur) is not None:
                raise Refused(f"the database {name} is not empty: it holds meetings or a snapshot; "
                              "`create --replace` builds it again")

            columns: dict[str, list[str]] = {}
            for table in TABLES:
                columns[table] = list(manifest["tables"][table]["columns"])
                has = set(_columns(cur, table))
                for column in columns[table]:
                    if column not in has:
                        raise Refused(f"the files hold {table}.{column}, which the copy's table lacks")
            to_null: dict[str, list[tuple[str, str, str]]] = {table: [] for table in TABLES}
            for table, column, target, target_column, not_null in _foreign_keys(cur):
                if column not in columns[table]:
                    continue
                if target not in TABLES and not_null:
                    raise Refused(f"{table}.{column} points at {target}, which the export does not carry, "
                                  "and may not be NULL")
                if not not_null:
                    to_null[table].append((column, target, target_column))

            before = _row_counts(cur)
            cur.execute("TRUNCATE " + ", ".join(TABLES) + " CASCADE")
            after = _row_counts(cur)
            cleared = [(table, before[table]) for table in sorted(before) if after[table] != before[table]]

            loaded = []
            nulled = []
            for table in TABLES:
                stage = f"pilot_stage_{table}"
                listed = _column_list(columns[table])
                cur.execute(f"CREATE TEMP TABLE {stage} (LIKE {table} INCLUDING DEFAULTS) ON COMMIT DROP")
                with open(from_dir / f"{table}.copy", "rb") as source:
                    cur.copy_expert(f"COPY {stage} ({listed}) FROM STDIN", source)
                for column, target, target_column in to_null[table]:
                    quoted = _column_list([column])
                    if target in TABLES:
                        cur.execute(
                            f"UPDATE {stage} s SET {quoted} = NULL WHERE s.{quoted} IS NOT NULL AND NOT EXISTS "
                            f"(SELECT 1 FROM {target} t WHERE t.{_column_list([target_column])} = s.{quoted})")
                        if cur.rowcount:
                            nulled.append((table, column, target, cur.rowcount))
                    else:
                        cur.execute(f"UPDATE {stage} SET {quoted} = NULL WHERE {quoted} IS NOT NULL")
                        nulled.append((table, column, target, cur.rowcount))
                # The two search triggers would write over what was exported: `meetings.updated_at`
                # with the time of the load, and an item's `search_vector` with one computed
                # without its search card, which the export does not carry.
                cur.execute(f"ALTER TABLE {table} DISABLE TRIGGER USER")
                cur.execute(f"INSERT INTO {table} ({listed}) SELECT {listed} FROM {stage} ORDER BY id")
                rows = cur.rowcount
                cur.execute(f"ALTER TABLE {table} ENABLE TRIGGER USER")
                if rows != manifest["tables"][table]["rows"]:
                    raise RuntimeError(f"{table}: {rows} rows loaded where the manifest says "
                                       f"{manifest['tables'][table]['rows']}")
                loaded.append((table, rows))
                cur.execute(
                    f"SELECT setval(pg_get_serial_sequence(%s, 'id'), max(id)) FROM {table} HAVING max(id) IS NOT NULL",
                    (table,))

            cur.execute(
                """CREATE TABLE pilot_snapshot (
                       id        integer PRIMARY KEY,
                       loaded_at timestamptz NOT NULL DEFAULT now(),
                       manifest  jsonb NOT NULL)""")
            cur.execute("INSERT INTO pilot_snapshot (id, manifest) VALUES (1, %s)",
                        (psycopg2.extras.Json(manifest),))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()
    return {
        "database": name,
        "source_database": manifest.get("source_database"),
        "exported_at": manifest.get("exported_at"),
        "cleared": cleared,
        "tables": loaded,
        "nulled": nulled,
    }


# --- url and meetings -----------------------------------------------------------


def copy_url(run_dir: Path) -> str:
    """The address in `<run_dir>/database-url`, given only when it is a loaded copy's.

    Raises `NotTheCopy` unless the database's name begins `docket_pilot_`, its server is
    this machine, it can be reached, and it holds exactly one row of `pilot_snapshot`.
    Every later command of the pilot takes its `DATABASE_URL` from here, so that none
    falls back to another database. Its two statements are SELECTs.
    """
    url, name = _copy_address(run_dir)
    try:
        conn = _connect(url)
    except psycopg2.Error:
        raise NotTheCopy(f"the database {name} cannot be reached; `create` makes it") from None
    try:
        with conn.cursor() as cur:
            rows = _snapshot_rows(cur)
    finally:
        conn.rollback()
        conn.close()
    if rows is None:
        raise NotTheCopy(f"the database {name} holds no pilot_snapshot table: it is not loaded; `load` fills it")
    if rows != 1:
        raise NotTheCopy(f"the database {name} holds {rows} rows of pilot_snapshot where a loaded copy holds one")
    return url


_MEETINGS_SQL = """
SELECT m.meeting_date, m.external_id, m.meeting_type,
       m.agenda_url IS NOT NULL AS agenda_link, m.minutes_url IS NOT NULL AS minutes_link,
       (SELECT count(*) FROM agenda_items ai WHERE ai.meeting_id = m.id) AS items,
       (SELECT count(*) FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text') AS minutes_votes,
       (SELECT count(*) FROM votes v WHERE v.meeting_id = m.id AND v.source = 'video_ocr') AS video_votes,
       (SELECT count(*) FROM votes v WHERE v.meeting_id = m.id) AS votes
  FROM meetings m
 ORDER BY m.meeting_date NULLS LAST, m.id"""


def list_meetings(run_dir: Path) -> dict:
    """Every meeting of the copy in date order, with its class, and each year's totals.

    Returns `{"meetings": [...], "years": [...]}`. A meeting is `{"date", "clip", "type",
    "class", "items", "minutes_votes", "video_votes", "agenda_link", "minutes_link"}`;
    `clip` is the meeting's `external_id`, and `class` is `meeting_class` of it, or None
    for a meeting that has none. A year is `{"year", "meetings", "held_out", "reserve",
    "tuning", "no_clip", "votes"}`, where `votes` counts votes of every source and
    `no_clip` the meetings with no class; the year is the year of the meeting's date.
    Raises `NotTheCopy` as `copy_url` does. One SELECT.
    """
    url = copy_url(run_dir)
    conn = _connect(url)
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(_MEETINGS_SQL)
            rows = cur.fetchall()
    finally:
        conn.rollback()
        conn.close()

    meetings = []
    years: dict = {}
    for row in rows:
        clip = row["external_id"]
        held = meeting_class(clip) if clip is not None else None
        meetings.append({
            "date": row["meeting_date"], "clip": clip, "type": row["meeting_type"], "class": held,
            "items": row["items"], "minutes_votes": row["minutes_votes"], "video_votes": row["video_votes"],
            "agenda_link": row["agenda_link"], "minutes_link": row["minutes_link"],
        })
        year = row["meeting_date"].year if row["meeting_date"] is not None else None
        totals = years.setdefault(year, {"year": year, "meetings": 0, "held_out": 0, "reserve": 0, "tuning": 0,
                                         "no_clip": 0, "votes": 0})
        totals["meetings"] += 1
        totals[held or "no_clip"] += 1
        totals["votes"] += row["votes"]
    return {"meetings": meetings, "years": list(years.values())}
