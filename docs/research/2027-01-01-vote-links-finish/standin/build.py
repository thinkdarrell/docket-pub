"""Build the stand-in database `docket_standin` from the city's own documents.

The rehearsal database of plan `birmingham-vote-passages` (its Decision Log) until the operator's
read-only export of production arrives: meetings from the saved Granicus listing, agenda items from
the cached agenda texts through the agenda parser, votes and member votes from the cached minutes
texts through the ingest's own `raw_votes_from_parse`, on production's schema (the migration runner
builds it). Its ids are its own; no figure from it is a score.

    venv/bin/python docs/research/2027-01-01-vote-links-finish/standin/build.py [--url URL] create
    venv/bin/python docs/research/2027-01-01-vote-links-finish/standin/build.py [--url URL] load [--year Y ...] [-v]
    venv/bin/python docs/research/2027-01-01-vote-links-finish/standin/build.py [--url URL] counts

The database address is `--url` or `DATABASE_URL`, and every command refuses, before it connects to
anything, an address whose database is not named `docket_standin` or whose server is not this machine
(the shape of `_is_local` in `docket.services.pilot_snapshot`). Nothing here points at production.

`create` makes the database when it is missing (CREATE DATABASE from the server's `postgres`
database with the same credentials), runs `docket.migrations.runner` against it as `tools/test-db`
does, checks that migration 001 seeded `birmingham`, and makes the bookkeeping table `standin_load`
(one row per loaded clip: `meeting_id`, `loaded_at`, `minutes_loaded`, `agenda_loaded`, `votes`,
`items`, `agenda_note`). Running it again changes nothing.

`load` takes every digit-only clip of the listing (all years, or the years given) that has a cached
minutes text (`<cache>/minutes/minutes-<clip>.txt`) or a cached agenda text (`<cache>/agendas/
<clip>.txt`) not yet loaded, and in one transaction per meeting: inserts the meeting row as
`docket.services.ingest._upsert_meetings` inserts a new archive row (meeting_type `council`, the
title's `session_kind`, the listing's title, date and links, `source_url` the adapter's player
address, no video); inserts the agenda items as the agenda-text service does for a meeting that has
none (`plan_window` with `insert_empty`: the file flagged by `agenda_checks`, printing no marker or
printing a number twice gives no item and a note; otherwise every parsed item through
`_insert_entry` and `_INSERT_SQL`); inserts the votes as `docket.services.ingest._ingest_votes` does
(`raw_votes_from_parse(parse_minutes(text), clip)`, the same INSERT, then the member rows with
`council_member_id` from the roster index, NULL when the roster does not hold the name for that
date); writes `processing_status` as ingest marks it; and records the clip in `standin_load`. A
clip already recorded with both texts is skipped; one recorded with one text whose other text has
since arrived gets that text. A clip with no cached text is not loaded at all. A second run over
the same cache loads nothing. The fetch that fills the cache can be running; re-run `load` as files
arrive.

Nothing here writes `vote_agenda_items` or the passage columns of `votes`; the plans' rehearsals do.

`counts` prints, per year of `meeting_date` and in total: meetings, meetings with votes, votes, items,
consent items, meetings with no items, and the `standin_load` tallies; then the rows of
`vote_agenda_items` and the votes with `minutes_reader` set, both 0 on a fresh stand-in.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from pathlib import Path

import psycopg2
import psycopg2.extensions
import psycopg2.extras

NAME = "docket_standin"
SLUG = "birmingham"
HERE = Path(__file__).resolve().parent
RESEARCH_DIR = HERE.parent
REPO = RESEARCH_DIR.parents[1]
DEFAULT_LISTING = RESEARCH_DIR / "granicus-listing-2027-01-01.json"
DEFAULT_CACHE = Path("/home/user/docket-pub-runs/vote-links/cache")

# The shape of `_URL_RE`, `_LOCAL_HOSTS`, `_LOCAL_ADDRESSES` and `_is_local` in
# docket.services.pilot_snapshot, copied so that the guard runs before any docket module (and so
# docket.config, which reads DATABASE_URL on import) is loaded.
_URL_RE = re.compile(r"(?P<server>[a-z]+://[^/?#]*)/(?P<name>[^/?#]+)(?P<query>\?[^#]*)?\Z")
_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1")
_LOCAL_ADDRESSES = ("127.0.0.1", "::1")

NO_MARKER = "no marker found in the text"
IS_THE_MINUTES = "agenda file is the minutes"
AGENDA_FLAGGED = "agenda file flagged"

STANDIN_LOAD_SQL = """
CREATE TABLE IF NOT EXISTS standin_load (
    clip           TEXT PRIMARY KEY,
    meeting_id     INTEGER NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    minutes_loaded BOOLEAN NOT NULL DEFAULT FALSE,
    agenda_loaded  BOOLEAN NOT NULL DEFAULT FALSE,
    votes          INTEGER NOT NULL DEFAULT 0,
    items          INTEGER NOT NULL DEFAULT 0,
    agenda_note    TEXT
)
"""

# The ingest's INSERT for a new archive row (`_upsert_meetings`), with the body fixed to `council`
# and no start time, duration or video, which the listing does not give.
MEETING_SQL = """
INSERT INTO meetings (
    municipality_id, external_id, title, meeting_date,
    meeting_type, session_kind, body_name, type_source,
    agenda_url, minutes_url, video_url,
    source_url, start_time, duration_s
) VALUES (%s, %s, %s, %s, 'council', %s, %s, 'title', %s, %s, NULL, %s, NULL, NULL)
RETURNING id
"""

# The ingest's INSERT for a vote (`_ingest_votes`) and for its member rows.
VOTE_SQL = """
INSERT INTO votes (
    meeting_id, external_id, result,
    yeas, nays, abstentions,
    source, confidence,
    resolution_number, match_context, raw_text
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING id
"""
MEMBER_VOTE_SQL = """
INSERT INTO member_votes (vote_id, council_member_id, member_name, position)
VALUES (%s, %s, %s, %s)
"""

PROCESSING_SQL = """
INSERT INTO processing_status (meeting_id, agenda_items_scraped, votes_scanned, last_processed)
VALUES (%s, %s, %s, now())
ON CONFLICT (meeting_id) DO UPDATE
   SET agenda_items_scraped = processing_status.agenda_items_scraped OR EXCLUDED.agenda_items_scraped,
       votes_scanned = processing_status.votes_scanned OR EXCLUDED.votes_scanned,
       last_processed = now()
"""

RECORD_SQL = """
INSERT INTO standin_load (clip, meeting_id, minutes_loaded, agenda_loaded, votes, items, agenda_note)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (clip) DO UPDATE
   SET loaded_at = now(),
       minutes_loaded = standin_load.minutes_loaded OR EXCLUDED.minutes_loaded,
       agenda_loaded = standin_load.agenda_loaded OR EXCLUDED.agenda_loaded,
       votes = standin_load.votes + EXCLUDED.votes,
       items = standin_load.items + EXCLUDED.items,
       agenda_note = COALESCE(EXCLUDED.agenda_note, standin_load.agenda_note)
"""

COUNTS_SQL = """
SELECT extract(year FROM m.meeting_date)::int AS year,
       count(*) AS meetings,
       count(*) FILTER (WHERE coalesce(v.n, 0) > 0) AS with_votes,
       coalesce(sum(v.n), 0) AS votes,
       coalesce(sum(a.n), 0) AS items,
       coalesce(sum(a.consent), 0) AS consent_items,
       count(*) FILTER (WHERE coalesce(a.n, 0) = 0) AS no_items,
       count(*) FILTER (WHERE l.minutes_loaded) AS minutes_loaded,
       count(*) FILTER (WHERE l.agenda_loaded) AS agenda_loaded
  FROM meetings m
  JOIN municipalities mu ON mu.id = m.municipality_id AND mu.slug = %s
  LEFT JOIN (SELECT meeting_id, count(*) AS n FROM votes GROUP BY meeting_id) v ON v.meeting_id = m.id
  LEFT JOIN (SELECT meeting_id, count(*) AS n, count(*) FILTER (WHERE is_consent) AS consent
               FROM agenda_items GROUP BY meeting_id) a ON a.meeting_id = m.id
  LEFT JOIN standin_load l ON l.meeting_id = m.id
 GROUP BY 1
 ORDER BY 1
"""


class Refused(Exception):
    """The command would have touched a database that is not the stand-in, or could not reach it."""


def _connect(url: str):
    """A connection to the stand-in, refused in one line when the server or database is not there."""
    try:
        return psycopg2.connect(url)
    except psycopg2.OperationalError as exc:
        raise Refused(f"cannot connect to {NAME}: {str(exc).strip().splitlines()[-1]}; `create` makes it") from None


# --- the guard ------------------------------------------------------------------------


def _is_local(dsn: str) -> bool:
    """Whether every host the address can reach is this machine (`pilot_snapshot._is_local`)."""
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


def resolve_url(given: str | None) -> tuple[str, str, str]:
    """`(url, <scheme>://<server>, <?query or ''>)` of the stand-in's address, refused unless the
    database is named `docket_standin` on this machine. Nothing is connected to."""
    url = (given or os.environ.get("DATABASE_URL") or "").strip()
    if not url:
        raise Refused("no address: give --url or set DATABASE_URL to the stand-in's address")
    match = _URL_RE.match(url)
    if match is None:
        raise Refused("the address is not written <scheme>://<server>/<database>")
    if match["name"] != NAME:
        raise Refused(f"the database the address names is not {NAME}; this builder touches no other")
    if not _is_local(url):
        raise Refused("the server the address names is not this machine")
    return url, match["server"], match["query"] or ""


# --- create ---------------------------------------------------------------------------


def create(url: str, server: str, query: str) -> None:
    maintenance = psycopg2.connect(f"{server}/postgres{query}")
    try:
        maintenance.autocommit = True
        with maintenance.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (NAME,))
            if cur.fetchone() is None:
                cur.execute(f'CREATE DATABASE "{NAME}"')
                print(f"created database {NAME}")
            else:
                print(f"database {NAME} exists")
    finally:
        maintenance.close()

    # The runner as tools/test-db runs it: a subprocess whose DATABASE_URL is the new database.
    print("running docket.migrations.runner ...")
    subprocess.run([sys.executable, "-m", "docket.migrations.runner"],
                   env={**os.environ, "DATABASE_URL": url}, cwd=REPO, check=True)

    conn = _connect(url)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT count(*), max(version) FROM schema_migrations")
            applied, highest = cur.fetchone()
            cur.execute("SELECT id, adapter_config FROM municipalities WHERE slug = %s", (SLUG,))
            row = cur.fetchone()
            if row is None:
                raise Refused(f"migration 001 did not seed {SLUG}; the schema is not production's")
            cur.execute("SELECT count(*) FROM council_members WHERE municipality_id = %s", (row[0],))
            members = cur.fetchone()[0]
            cur.execute(STANDIN_LOAD_SQL)
        print(f"migrations applied: {applied}, highest {highest}")
        print(f"{SLUG}: municipality id {row[0]}, adapter_config {json.dumps(row[1])}, {members} council members seeded")
        print("table standin_load ready")
    finally:
        conn.close()


# --- load -----------------------------------------------------------------------------


def _listing_clips(listing: Path, years: list[int] | None) -> list[dict]:
    rows = [r for r in json.loads(listing.read_text()) if str(r["external_id"]).isdigit()]
    if years:
        rows = [r for r in rows if int(r["date"][:4]) in years]
    rows.sort(key=lambda r: (r["date"], int(r["external_id"])))
    return rows


def _read(path: Path) -> str:
    return path.read_bytes().decode("utf-8")


def load(url: str, listing: Path, cache: Path, years: list[int] | None, verbose: bool) -> int:
    # After the guard: docket.config reads DATABASE_URL on import, and the roster index reads
    # through docket.db, so the stand-in must be the address before any docket module loads.
    os.environ["DATABASE_URL"] = url
    from docket.adapters._helpers import classify_title
    from docket.adapters.granicus import raw_votes_from_parse
    from docket.analysis import agenda_checks, agenda_match
    from docket.analysis.agenda_parser import parse_agenda
    from docket.analysis.minutes_parser import parse_minutes
    from docket.services.agenda_text import _INSERT_SQL, _insert_entry
    from docket.services.member_votes import load_roster_index

    started = time.monotonic()
    rows = _listing_clips(listing, years)
    minutes_dir, agendas_dir = cache / "minutes", cache / "agendas"

    conn = _connect(url)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(STANDIN_LOAD_SQL)
            cur.execute("SELECT id, adapter_config FROM municipalities WHERE slug = %s", (SLUG,))
            municipality_id, adapter_config = cur.fetchone()
            cur.execute("SELECT clip, meeting_id, minutes_loaded, agenda_loaded FROM standin_load")
            state = {clip: (meeting_id, m, a) for clip, meeting_id, m, a in cur.fetchall()}
        base_url, view_id = adapter_config.get("base_url"), adapter_config.get("view_id")
        index = load_roster_index(municipality_id)

        per_year: dict[int, Counter] = defaultdict(Counter)
        notes: Counter = Counter()
        failures: list[tuple[str, str]] = []
        for r in rows:
            clip, year = r["external_id"], int(r["date"][:4])
            minutes_path = minutes_dir / f"minutes-{clip}.txt"
            agenda_path = agendas_dir / f"{clip}.txt"
            have_minutes, have_agenda = minutes_path.exists(), agenda_path.exists()
            known = state.get(clip)
            need_minutes = have_minutes and not (known and known[1])
            need_agenda = have_agenda and not (known and known[2])
            if not need_minutes and not need_agenda:
                per_year[year]["already" if known else "no_text"] += 1
                continue

            meeting_date = date.fromisoformat(r["date"])
            try:
                with conn, conn.cursor() as cur:
                    if known:
                        meeting_id = known[0]
                    else:
                        cur.execute("SELECT id FROM meetings WHERE municipality_id = %s AND external_id = %s",
                                    (municipality_id, clip))
                        found = cur.fetchone()
                        if found:
                            meeting_id = found[0]
                        else:
                            cls = classify_title(r["title"])
                            source_url = (f"{base_url}/player/clip/{clip}?view_id={view_id}"
                                          if base_url and view_id is not None else None)
                            cur.execute(MEETING_SQL, (
                                municipality_id, clip, r["title"], meeting_date,
                                cls.session_kind, cls.body_name,
                                r["agenda_url"], r["minutes_url"], source_url,
                            ))
                            meeting_id = cur.fetchone()[0]
                            per_year[year]["meetings"] += 1

                    items, note = 0, None
                    if need_agenda:
                        text = _read(agenda_path)
                        minutes_text = _read(minutes_path) if have_minutes else None
                        flags = agenda_checks.agenda_file_flags(text, minutes_text, meeting_date)
                        if agenda_checks.SAME_AS_MINUTES in flags:
                            note = IS_THE_MINUTES
                        elif flags:
                            note = f"{AGENDA_FLAGGED}: {', '.join(flags)}"
                        else:
                            parsed = parse_agenda(text)
                            if not parsed:
                                note = NO_MARKER
                            else:
                                matched = agenda_match.match_rows([], parsed)
                                if matched.skip_reason:
                                    note = matched.skip_reason
                        if note is None:
                            cur.execute("SELECT count(*) FROM agenda_items WHERE meeting_id = %s", (meeting_id,))
                            if cur.fetchone()[0]:
                                raise Refused("the meeting already holds agenda items that standin_load did not record")
                            for p in parsed:
                                entry = _insert_entry(clip, p)
                                cur.execute(_INSERT_SQL, (
                                    meeting_id, entry["external_id"], entry["item_number"], entry["title"],
                                    entry["description"], entry["is_consent"], entry["sponsor"],
                                    entry["dollars_amount"], entry["topic"], entry["significance_score"],
                                    entry["consent_placement_score"],
                                ))
                                if cur.fetchone() is not None:
                                    items += 1
                        else:
                            notes[note] += 1

                    votes = 0
                    if need_minutes:
                        cur.execute("SELECT count(*) FROM votes WHERE meeting_id = %s", (meeting_id,))
                        if cur.fetchone()[0]:
                            raise Refused("the meeting already holds votes that standin_load did not record")
                        result = parse_minutes(_read(minutes_path))
                        for rv in raw_votes_from_parse(result, clip):
                            cur.execute(VOTE_SQL, (
                                meeting_id, rv.external_id, rv.result,
                                rv.yeas, rv.nays, rv.abstentions,
                                rv.source, rv.confidence,
                                rv.resolution_number, rv.match_context, rv.raw_text,
                            ))
                            vote_id = cur.fetchone()[0]
                            for mv in rv.member_votes:
                                cur.execute(MEMBER_VOTE_SQL, (
                                    vote_id, index.resolve(mv["member"], meeting_date), mv["member"], mv["vote"],
                                ))
                            votes += 1

                    cur.execute(PROCESSING_SQL, (meeting_id, need_agenda, need_minutes))
                    cur.execute(RECORD_SQL, (clip, meeting_id, need_minutes, need_agenda, votes, items, note))
            except (psycopg2.Error, OSError, ValueError, Refused) as exc:
                # The transaction rolled back; the next meeting is tried and the clip is listed.
                failures.append((clip, f"{type(exc).__name__}: {exc}"))
                per_year[year]["failed"] += 1
                continue

            state[clip] = (meeting_id, bool(known and known[1]) or need_minutes, bool(known and known[2]) or need_agenda)
            tally = per_year[year]
            tally["loaded"] += 1
            tally["minutes"] += need_minutes
            tally["agendas"] += need_agenda
            tally["votes"] += votes
            tally["items"] += items
            if verbose:
                parts = [f"clip={clip}", f"date={r['date']}"]
                if need_minutes:
                    parts.append(f"votes={votes}")
                if need_agenda:
                    parts.append(f"items={items}" + (f" ({note})" if note else ""))
                print("  " + " ".join(parts))
    finally:
        conn.close()

    total: Counter = Counter()
    for year in sorted(per_year):
        t = per_year[year]
        total.update(t)
        print(f"year={year} loaded={t['loaded']} new_meetings={t['meetings']} minutes={t['minutes']} "
              f"agendas={t['agendas']} votes={t['votes']} items={t['items']} "
              f"already={t['already']} no_text={t['no_text']} failed={t['failed']}")
    print(f"total loaded={total['loaded']} new_meetings={total['meetings']} minutes={total['minutes']} "
          f"agendas={total['agendas']} votes={total['votes']} items={total['items']} "
          f"already={total['already']} no_text={total['no_text']} failed={total['failed']} "
          f"in {time.monotonic() - started:.1f}s")
    for note, n in sorted(notes.items()):
        print(f"agenda texts given no items: {note}: {n}")
    for clip, why in failures:
        print(f"FAILED clip={clip}: {why}")
    return 1 if failures else 0


# --- counts ---------------------------------------------------------------------------


def counts(url: str) -> None:
    conn = _connect(url)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass('public.standin_load')")
            if cur.fetchone()[0] is None:
                raise Refused("no standin_load table: run `create` first")
            cur.execute(COUNTS_SQL, (SLUG,))
            rows = cur.fetchall()
            cur.execute("SELECT count(*) FROM vote_agenda_items")
            links = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM votes WHERE minutes_reader IS NOT NULL")
            read = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM member_votes WHERE council_member_id IS NOT NULL")
            resolved = cur.fetchone()[0]
            cur.execute("SELECT count(*) FROM member_votes")
            members = cur.fetchone()[0]
    finally:
        conn.close()
    header = ("year", "meetings", "with_votes", "votes", "items", "consent_items", "no_items",
              "minutes_loaded", "agenda_loaded")
    widths = [max(len(h), 6) for h in header]
    print("  ".join(h.rjust(w) for h, w in zip(header, widths)))
    totals = [0] * (len(header) - 1)
    for row in rows:
        print("  ".join(str(v).rjust(w) for v, w in zip(row, widths)))
        for i, v in enumerate(row[1:]):
            totals[i] += int(v)
    print("  ".join(str(v).rjust(w) for v, w in zip(["total", *totals], widths)))
    print(f"vote_agenda_items rows: {links}; votes with minutes_reader set: {read}; "
          f"member_votes with a council_member_id: {resolved} of {members}")
    print(f"stand-in {NAME} as of {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}; "
          "its ids are its own and no figure from it is a score")


# --- command line ---------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", help=f"the stand-in's address (default: DATABASE_URL); must name {NAME} on this machine")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("create", help="create the database if missing, run the migrations, make standin_load")
    p_load = sub.add_parser("load", help="load the cached texts of the listing's clips not yet loaded")
    p_load.add_argument("--year", type=int, nargs="+", action="extend", default=None,
                        help="only these years of the listing (repeatable)")
    p_load.add_argument("--listing", type=Path, default=DEFAULT_LISTING)
    p_load.add_argument("--cache", type=Path, default=DEFAULT_CACHE,
                        help="the cache with minutes/minutes-<clip>.txt and agendas/<clip>.txt")
    p_load.add_argument("-v", "--verbose", action="store_true", help="one line per meeting loaded")
    sub.add_parser("counts", help="per-year counts of the stand-in")
    args = parser.parse_args(argv)

    try:
        url, server, query = resolve_url(args.url)
        if args.command == "create":
            create(url, server, query)
        elif args.command == "load":
            return load(url, args.listing, args.cache, args.year, args.verbose)
        else:
            counts(url)
    except Refused as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
