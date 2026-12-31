"""Make the vote-linking pilot's local copy: export a city's rows for named years from any
database, read-only, and load them into a database of this machine named `docket_pilot_*`.

The pilot (plan `birmingham-vote-linking-pilot`) writes nothing to production. Five
commands over `docket.services.pilot_snapshot`, which owns every transaction and every
refusal; this file parses arguments and prints.

    python scripts/pilot_snapshot.py create --run DIR [--replace]

Makes the database `docket_pilot_votes` on the server `DATABASE_URL` names, builds its
schema with the migration runner, and writes its address to `DIR/database-url` (readable
by its owner alone). Refused when that server is not this machine (its host is not
`localhost`, `127.0.0.1`, `::1` or a socket path) and when the database exists, unless
`--replace`, which drops it first. No database whose name does not begin `docket_pilot_`
is ever dropped. `--name` gives the copy another name of that form; the tests use it. It
prints

    created: <name> on this machine, its schema built by the migration runner
    wrote: DIR/database-url

    python scripts/pilot_snapshot.py export --city SLUG --year Y [--year Y ...] --out DIR

Reads the database `DATABASE_URL` names in one transaction declared read-only at one
snapshot, so it runs under `PGOPTIONS='-c default_transaction_read_only=on'`, and writes
`DIR/<table>.copy` for eight tables and `DIR/manifest.json`. It writes nothing to the
database. Refused for a directory that already holds a manifest. It prints

    <table> rows=<n>                                      (eight lines)
    links left out, their item not in the export=<n>
    exported: 8 tables from <the database's own name> as of <time> to DIR

The address of the database read is never printed, and is in no file: when the export
fails for any reason but a refusal or an unknown city, the one line on standard error is
`export failed: <the error's class>` and what the error said is withheld, because the
message of a failed connection holds the host.

    python scripts/pilot_snapshot.py load --run DIR --from DIR2

Loads the export in DIR2 into the database `DIR/database-url` names, in one transaction.
Refused for a database whose name does not begin `docket_pilot_`, one that is not on this
machine, one that is not empty, and files that are not the manifest's. It prints

    cleared: <table> rows=<n> (rows the migrations seeded)   (each table emptied, those the
                                                              eight tables' truncate cascades to too)
    <table> rows=<n>                                      (eight lines)
    set NULL: <table>.<column> rows=<n> (<why>)
    loaded: 8 tables from <the source database's name> as of <time>

    python scripts/pilot_snapshot.py url --run DIR

Prints the copy's address and exits 0 only when the database `DIR/database-url` names
begins `docket_pilot_` and holds one row of `pilot_snapshot`; otherwise nothing on
standard output, the reason on standard error, exit 3. Every later command of the pilot
takes its `DATABASE_URL` from this one:

    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1

    python scripts/pilot_snapshot.py meetings --run DIR

Prints, for a loaded copy, one line per meeting in date order and one per year:

    <date> clip <clip> <type> <class> items=<n> minutes votes=<n> video votes=<n> agenda link=<yes|no> minutes link=<yes|no>
    <year>: meetings=<n> held_out=<n> reserve=<n> tuning=<n> votes=<n>

A meeting with no clip id has no class: its clip and class are printed `-`, and its year's
line ends ` no clip id=<n>`.

Exit status: 0; 1 a failed export; 2 an unknown city or a usage error; 3 a refusal, whose
line on standard error begins `refused: `.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from docket.services import pilot_snapshot


def _create(args) -> int:
    name = pilot_snapshot.create_copy(args.run, replace=args.replace, name=args.name)
    print(f"created: {name} on this machine, its schema built by the migration runner")
    print(f"wrote: {args.run / 'database-url'}")
    return 0


def _export(args) -> int:
    try:
        manifest = pilot_snapshot.export_snapshot(args.city, args.year, args.out)
    except (pilot_snapshot.Refused, ValueError):
        raise
    except Exception as exc:  # noqa: BLE001 (any error at all: none may print the address)
        # Never what the error said: a failed connection's message holds the host.
        print(f"export failed: {type(exc).__name__}; what the error said is withheld, "
              "so that the address of the database read is never printed", file=sys.stderr)
        return 1
    for table, entry in manifest["tables"].items():
        print(f"{table} rows={entry['rows']}")
    print(f"links left out, their item not in the export={manifest['links_left_out']}")
    print(f"exported: {len(manifest['tables'])} tables from {manifest['source_database']} "
          f"as of {manifest['exported_at']} to {args.out}")
    return 0


def _load(args) -> int:
    loaded = pilot_snapshot.load_snapshot(args.run, args.source)
    for table, rows in loaded["cleared"]:
        print(f"cleared: {table} rows={rows} (rows the migrations seeded)")
    for table, rows in loaded["tables"]:
        print(f"{table} rows={rows}")
    for table, column, target, rows in loaded["nulled"]:
        why = (f"their {target} row is not in the export" if target in pilot_snapshot.TABLES
               else f"{target} is not in the export")
        print(f"set NULL: {table}.{column} rows={rows} ({why})")
    print(f"loaded: {len(loaded['tables'])} tables from {loaded['source_database']} as of {loaded['exported_at']}")
    return 0


def _url(args) -> int:
    print(pilot_snapshot.copy_url(args.run))
    return 0


def _yes(value: bool) -> str:
    return "yes" if value else "no"


def meeting_lines(listing: dict) -> list[str]:
    lines = [
        f"{m['date']} clip {m['clip'] or '-'} {m['type'] or '-'} {m['class'] or '-'} items={m['items']} "
        f"minutes votes={m['minutes_votes']} video votes={m['video_votes']} "
        f"agenda link={_yes(m['agenda_link'])} minutes link={_yes(m['minutes_link'])}"
        for m in listing["meetings"]
    ]
    for year in listing["years"]:
        line = (f"{year['year'] or 'no date'}: meetings={year['meetings']} held_out={year['held_out']} "
                f"reserve={year['reserve']} tuning={year['tuning']} votes={year['votes']}")
        if year["no_clip"]:
            line += f" no clip id={year['no_clip']}"
        lines.append(line)
    return lines


def _meetings(args) -> int:
    for line in meeting_lines(pilot_snapshot.list_meetings(args.run)):
        print(line)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("create", help="make the copy's database on this machine and build its schema")
    create.add_argument("--run", required=True, type=Path, metavar="DIR", help="the run directory")
    create.add_argument("--replace", action="store_true", help="drop the copy first if it exists")
    create.add_argument("--name", default=pilot_snapshot.COPY_NAME,
                        help=f"the copy's name, which must begin {pilot_snapshot.COPY_PREFIX} "
                             f"(default {pilot_snapshot.COPY_NAME})")
    export = commands.add_parser("export", help="write a city's rows for named years to files; writes no row")
    export.add_argument("--city", required=True, help="municipality slug")
    export.add_argument("--year", required=True, type=int, action="append", metavar="Y",
                        help="a year of meeting dates; may be given more than once")
    export.add_argument("--out", required=True, type=Path, metavar="DIR",
                        help="where the files are written; refused if it holds a manifest")
    load = commands.add_parser("load", help="load an export into the copy and into no other database")
    load.add_argument("--run", required=True, type=Path, metavar="DIR", help="the run directory")
    load.add_argument("--from", required=True, type=Path, metavar="DIR2", dest="source",
                      help="the directory an export wrote")
    url = commands.add_parser("url", help="print the copy's address, only when it is a loaded copy")
    url.add_argument("--run", required=True, type=Path, metavar="DIR", help="the run directory")
    meetings = commands.add_parser("meetings", help="list the copy's meetings with their class")
    meetings.add_argument("--run", required=True, type=Path, metavar="DIR", help="the run directory")
    args = parser.parse_args(argv)

    handler = {"create": _create, "export": _export, "load": _load, "url": _url, "meetings": _meetings}[args.command]
    try:
        return handler(args)
    except pilot_snapshot.Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 3
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
