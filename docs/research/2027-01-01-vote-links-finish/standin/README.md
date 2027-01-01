# The stand-in database `docket_standin`

`build.py` builds a local database named `docket_standin` from the city's own documents, so that the code of plans `birmingham-vote-passages`, `birmingham-vote-rematch` and `birmingham-vote-rulings` can be rehearsed on rows of production's shape before the operator's read-only export arrives (the Decision Log of `plans/active/birmingham-vote-passages.md`). It is a rehearsal database and nothing more:

- **Its ids are its own.** A `meetings.id`, `votes.id` or `agenda_items.id` here names nothing in production. The clip (`meetings.external_id`) and a vote's `external_id` (`<clip>-vote-<n>`) are the city's and ingest's and do carry over.
- **No figure from it is a score.** Its votes are what today's `parse_minutes` reads from the cached texts, not production's rows (which the re-read of 2026-12-26 and 27 rewrote); its items all come from the agenda PDF's text, where production's recent items came from the daily ingest's player-and-PDF path. Every figure recorded from it says `stand-in`.

## What it holds

Everything comes from three inputs: the saved Granicus listing (`../granicus-listing-2027-01-01.json`), the cached minutes texts (`<cache>/minutes/minutes-<clip>.txt`) and the cached agenda texts (`<cache>/agendas/<clip>.txt`), the cache being `/home/user/docket-pub-runs/vote-links/cache/` (written by `../fetch_city_documents.py`, which was still running when this was written).

- Schema: production's, from `docket.migrations.runner` (migrations 001 to 053; 001 seeds `birmingham` as municipality 1 with its Granicus `adapter_config`, 005 and 007 its council roster).
- `meetings`: one row per digit-only clip of the listing that has at least one cached text, inserted as `docket.services.ingest._upsert_meetings` inserts a new archive row: `meeting_type` `council`, `session_kind` from `classify_title` (189 `regular`, 1 `budget_hearing` at the first load), `type_source` `title`, the listing's title, date, `agenda_url` and `minutes_url`, `source_url` the adapter's player address; `video_url`, `start_time` and `duration_s` NULL (the listing does not carry them). A clip with no cached text (no minutes link, a minutes file that is not a PDF, or not fetched yet) has no row.
- `agenda_items`: from the cached agenda text through `parse_agenda`, the same mapping the agenda-text service uses for a meeting that has no items (`plan_window` with `insert_empty`): a file `agenda_checks` flags, one that prints no marker, or one that prints a number twice gives no item and a note in `standin_load.agenda_note`; otherwise every parsed item goes through `agenda_text._insert_entry` (title, description, `is_consent`, sponsor, dollars, topic, scores) and `agenda_text._INSERT_SQL` (`section` NULL, no video time).
- `votes` and `member_votes`: `raw_votes_from_parse(parse_minutes(text), clip)` from `docket.adapters.granicus`, inserted with ingest's own statements; `council_member_id` from the roster index (`load_roster_index`), so it is set only for a name the seeded roster holds on the meeting's date (7,260 of 15,694 member rows at the first load) and NULL otherwise, as in production.
- `processing_status`: `votes_scanned` and `agenda_items_scraped` as ingest marks them.
- `standin_load`: the builder's own table, not production's: `clip`, `meeting_id`, `loaded_at`, `minutes_loaded`, `agenda_loaded`, `votes`, `items`, `agenda_note`.
- Untouched: `vote_agenda_items`, the passage and reader columns of `votes` (`minutes_reader`, `caption`, `motion_text`, `declared_text`, `source_page`, `no_item_reason`, `vote_role`), `minutes_texts`, `minutes_files`. The plans' rehearsals write those; `counts` prints the first two so that a fresh stand-in shows `0`.

## Commands

From the repository root with its `venv/`. The address is `--url` or `DATABASE_URL`; every command refuses, before connecting, an address whose database is not named `docket_standin` or whose server is not this machine, and `load` and `counts` refuse in one line when the database is not there.

    STANDIN_URL=postgresql://docket:<password>@localhost:5432/docket_standin   # the local server of .env, database renamed
    B=docs/research/2027-01-01-vote-links-finish/standin/build.py
    DATABASE_URL=$STANDIN_URL venv/bin/python $B create
    DATABASE_URL=$STANDIN_URL venv/bin/python $B load            # all years; -v for one line per meeting
    DATABASE_URL=$STANDIN_URL venv/bin/python $B load --year 2024 2025
    DATABASE_URL=$STANDIN_URL venv/bin/python $B counts

The plans' commands then run with `DATABASE_URL=$STANDIN_URL` (never production), for example the `passages` dry run of plan `birmingham-vote-passages` M3 with `--cache /home/user/docket-pub-runs/vote-links/cache/minutes`.

**Re-running as the fetch adds files.** `load` is idempotent: a clip recorded in `standin_load` with both texts is skipped, one recorded with one text whose other text has since arrived gets that text on the existing meeting row, and a clip whose first text arrived since gets a new row. Run `load` again whenever the fetch has added files (it fetches every minutes file first, newest first, then every agenda; `<cache>/fetch-log.txt` says where it is). Each meeting is one transaction, so an interrupted run leaves whole meetings and a re-run finishes the rest. A year is never unloaded; to start over, drop the database.

**Dropping it.** From the server's `postgres` database with the same credentials:

    psql postgresql://docket:<password>@localhost:5432/postgres -c 'DROP DATABASE docket_standin'

(`WITH (FORCE)` if a session is still connected.) The builder never drops anything.

## Observed on 2027-01-01 (UTC)

The session: the cloud container of the research README's Environment, Python 3.13, PostgreSQL 16.16, the local `docket` role (a superuser there, so `CREATE DATABASE` needed no grant). The fetch had cached 205 minutes texts and no agenda text by 17:47 UTC; the first `load` at 17:44 found 190 of them.

`create`, 17:44 UTC (its first lines list the 50 migrations as the runner applies them):

    created database docket_standin
    running docket.migrations.runner ...
    Applying migration 1: docket.migrations.001_initial
      ...
    All migrations applied.
    migrations applied: 50, highest 53
    birmingham: municipality id 1, adapter_config {"view_id": 2, "base_url": "https://bhamal.granicus.com"}, 12 council members seeded
    table standin_load ready

`load -v`, 17:44:40 UTC, 7.1 s for the loading itself (8.2 s wall with the interpreter's start; the 190 per-meeting lines left out here):

    year=2008 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=0 no_text=47 failed=0
    ... (2009 to 2020 the same shape, no_text 52 to 60 each: nothing of those years cached yet)
    year=2021 loaded=7 new_meetings=7 minutes=7 agendas=0 votes=52 items=0 already=0 no_text=47 failed=0
    year=2022 loaded=44 new_meetings=44 minutes=44 agendas=0 votes=440 items=0 already=0 no_text=9 failed=0
    year=2023 loaded=10 new_meetings=10 minutes=10 agendas=0 votes=104 items=0 already=0 no_text=17 failed=0
    year=2024 loaded=46 new_meetings=46 minutes=46 agendas=0 votes=440 items=0 already=0 no_text=24 failed=0
    year=2025 loaded=46 new_meetings=46 minutes=46 agendas=0 votes=410 items=0 already=0 no_text=6 failed=0
    year=2026 loaded=37 new_meetings=37 minutes=37 agendas=0 votes=306 items=0 already=0 no_text=17 failed=0
    total loaded=190 new_meetings=190 minutes=190 agendas=0 votes=1752 items=0 already=0 no_text=842 failed=0 in 7.1s

`counts`, 17:45 UTC:

      year  meetings  with_votes   votes   items  consent_items  no_items  minutes_loaded  agenda_loaded
      2021         7           7      52       0              0         7               7              0
      2022        44          44     440       0              0        44              44              0
      2023        10          10     104       0              0        10              10              0
      2024        46          45     440       0              0        46              46              0
      2025        46          46     410       0              0        46              46              0
      2026        37          36     306       0              0        37              37              0
     total       190         188    1752       0              0       190             190              0
    vote_agenda_items rows: 0; votes with minutes_reader set: 0; member_votes with a council_member_id: 7179 of 15321
    stand-in docket_standin as of 2027-01-01 17:45 UTC; its ids are its own and no figure from it is a score

The two meetings with a minutes text and no vote: clip 1685 (2024-01-16, a 967-character text with no `Ayes:` line) and clip 1986 (2026-06-03, the budget hearing, 3,182 characters, no `Ayes:` line).

`load --year 2022 2023 2024 2025 2026` right after, 17:45 UTC (the years the fetch had finished), loading nothing:

    year=2022 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=44 no_text=9 failed=0
    year=2023 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=10 no_text=17 failed=0
    year=2024 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=46 no_text=24 failed=0
    year=2025 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=46 no_text=6 failed=0
    year=2026 loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=37 no_text=17 failed=0
    total loaded=0 new_meetings=0 minutes=0 agendas=0 votes=0 items=0 already=183 no_text=73 failed=0 in 0.0s

A full `load` at 17:45:53 UTC took only what the fetch had added in the minute between (five 2021 meetings, 41 votes, 0.2 s), and `counts` after it read 195 meetings, 193 with votes, 1,793 votes, 7,260 of 15,694 member rows resolved, `vote_agenda_items` 0, `minutes_reader` set on 0.

Spot check, one 2024 meeting: clip 1681 (2024-01-02, 28,151 characters). The text prints 4 `Ayes:` lines; `parse_minutes(text).votes` has 4; the stand-in holds 4 rows, `1681-vote-1` to `1681-vote-4`; the first three agree in result, counts and number with the parse (`passed` 10-0 `15-24`, `failed` 4-5 no number, `passed` 9-0 `2074-G`).

Rehearsal of the agenda path (no agenda text was cached yet): a throwaway cache directory holding the repository's fixture `tests/fixtures/agendas/pilot/agenda-1602.txt` as `agendas/1602.txt` (clip 1602, 2022-10-25, already loaded with 14 votes) and as `agendas/1563.txt` (clip 1563, 2022-07-12, cancelled, no minutes link). `load --cache <that> --year 2022 -v` printed `clip=1563 date=2022-07-12 items=0 (agenda file flagged: date_differs)` and `clip=1602 date=2022-10-25 items=33`; the 33 items (23 consent) carried `agenda-1602-<n>` ids, titles, sponsors, a dollars amount and topics as the service's insert gives them; `standin_load` showed 1602 with both texts and 1563 with the note; a second run over the same directory loaded nothing. The rows were then removed by hand (the 33 items, the 1602 flags, the 1563 meeting), `counts` read 195 meetings and 0 items again, and the stand-in holds nothing from the fixture.

## Caveats

- Production's votes for 2008 to 2023 are the re-read's rows (`docs/runbooks/birmingham-votes-reread.md`), and production's meetings include the clips whose minutes link is missing or not a PDF, the 2023 meetings Granicus never recorded (non-digit ids, decision `0033`) and `event-*` rows; the stand-in has none of those. Meeting counts, vote counts and shares from the stand-in are the stand-in's.
- `council_member_id` is resolved against the migrations' roster only, so the share of member rows with an id is lower than production's for years the seeded terms do not cover.
- The builder imports two private names of `docket.services.agenda_text` (`_insert_entry`, `_INSERT_SQL`) because the whole-agenda insert is not factored out of `plan_window`/`apply_window`; the `_is_local` guard is copied from `docket.services.pilot_snapshot` rather than imported so that it runs before `docket.config` reads `DATABASE_URL`.
