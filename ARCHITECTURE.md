# Architecture

## Shape

docket.pub is a Python application with three runtime processes sharing one PostgreSQL database: a Flask web app that serves citizens and an authenticated admin, an APScheduler worker that ingests, analyses, and summarises on a daily schedule, and command-line entry points an operator runs by hand. A fourth process, the transcriber, runs on a separate desktop machine and writes through a restricted database role; the Transcriber component below names the tables that role may write. Every city's meeting platform is reached through an adapter that implements one protocol, so the rest of the system never knows which vendor a city uses. The organising idea is that the service layer owns every transaction: web routes, worker tasks, and CLIs call services, and services call adapters, analysis, enrichment, and the AI pipeline.

## Components

### Adapters

- Lives in: `src/docket/adapters/`
- Owns: fetching meetings, agenda items, and document links from one vendor platform (Granicus, CivicClerk, CivicPlus, generic HTML archive) and returning them as the raw dataclasses in `src/docket/models/protocol.py`; and four read-only clients outside that protocol that return their own records for a service to interpret: the city's calendar on its own website (the council page, the events search, and the sitemap's event pages; `city_calendar.py`, read by `services/city_calendar.py`; decision `0087`), a city's YouTube channel (Birmingham's council channel, the City of Mobile's) through the YouTube Data API (`youtube.py`, read by `services/youtube_meetings.py`; decision `0070`), and the council committees' pages on the city's website, with the agenda and minutes PDFs they list (`committee_documents.py`, which also reads a document's header and a minutes' items by fixed rules, read by `services/committee_documents.py`; `docs/specs/committee-documents.md`), and one bounded fetch of a city's PDF from a stored `https` address, in one attempt that follows no redirect (`source_file.py`, city-neutral, read by `services/minutes_viewer.py` when a reader opens a page of the minutes; decision `0134`).
- Does not: write to the database or decide what a meeting means; `services/ingest.py` does both.

### Models

- Lives in: `src/docket/models/`
- Owns: the dataclasses for meetings, agenda items, votes, member votes, and vote-to-item links, and the `MunicipalSourceAdapter` protocol.
- Does not: touch the database or import any other layer.

### Services

- Lives in: `src/docket/services/`
- Owns: every transaction. Ingest (scrape, enrich, upsert, then sweep minutes adoptions), query (all reads for the web layer), enrichment, maintenance, minutes adoption, video OCR orchestration, badges, coverage, transcripts, the city briefing (`briefing.py`: the opener and doors of `/al/<slug>/` for a city whose metadata carries `briefing: true`, and the `city_briefing_facts` rebuild the worker's `briefing_facts` task calls; `docs/specs/city-page.md`), the "How it works" explainer (`how_it_works.py`: reading and validating the checked-in content under `content/how-it-works/` once at application start, and resolving a journey's links through the query, video-link, and transcript services, with no statement of its own; `docs/specs/how-it-works.md`), the archived-meeting backfill (`archived_meetings.py`, which creates the 2023 Boutwell-era Birmingham meetings Granicus never recorded; decision `0033`), the minutes-reader service (`minutes_votes.py`: for a city whose `adapter_config` names a minutes reader, every statement on `minutes_files`, the pairing of a listed Minutes file to the meeting its heading dates, the stored votes and minutes link, and the join of a coded vote to its agenda item, called by ingest's stage 4b and `scripts/read_minutes_votes.py`; `docs/specs/civicclerk-ingest.md`), the minutes page viewer's service (`minutes_viewer.py`: a page of a meeting's stored minutes address handed to the route from an in-memory cache of the city's files, with one fetch for callers of one file, a gap between requests to one host and a memory of failures, with no statement of its own and nothing stored; `docs/specs/votes.md`), and the three services behind `/al/<slug>/coming-up/` (`docs/specs/coming-up.md`): the hearings store (`hearings.py`: every statement on `public_hearings` and `public_hearing_items`, the grouping of readings into hearings, and the refresh that ingest's stage 3c and `scripts/backfill_hearings.py` call), the neighborhood schedule loader (`neighborhood_schedule.py`: reading and validating the checked-in schedule under `content/coming-up/` on first use and computing each rule's dates, with no statement of its own), and the coming-up entries (`coming_up.py`: the one list of meetings, scheduled hearings and neighborhood meetings the page, the calendar feed and a flagged city's upcoming-hearings feed are built from, with two SELECTs of its own, on `meetings` and `city_calendar_events`), and the three services that bring a city's stored record into agreement with its own documents, each called by an operator's script and none by the worker (`docs/runbooks/birmingham-fix-the-record.md`): the agenda-text service (`agenda_text.py`: the fetch of each archived meeting's agenda PDF into a cache directory, the plan of what would change, the apply that writes the PDF's text onto the `agenda_items` rows that exist, one transaction per meeting, and the re-queue of the changed rows for the item pipeline, called by `scripts/match_agenda_text.py`; `docs/specs/item-text.md`, decision `0153`), the item merge (`item_merge.py`: finding the rows that are one agenda item, moving what hangs off the others onto the survivor, and every statement on `agenda_item_redirects`, called by `scripts/merge_duplicate_items.py` and, for the redirect of a retired item address, by the item route; decision `0154`), and the vote-number correction (`vote_numbers.py`: the plan and the one-statement correction of `votes.resolution_number` from each vote's stored text, called by `scripts/correct_vote_resolution_numbers.py`; `docs/specs/votes.md`, decision `0155`), and, beside those three and under a runbook of its own (`docs/runbooks/birmingham-vote-numbers.md`), the vote-number recovery (`vote_number_recovery.py`: the fetch of the minutes of the votes that hold no number, through the city's adapter and into a cache directory, the plan of what would be stored, the one-statement write of the number each vote's own heading prints where its passage in the minutes holds one heading, the listing of the vote links the number tier would not make again, and the one-statement deactivation of the links a written ruling names, called by `scripts/recover_vote_numbers.py`; `docs/specs/votes.md`, decision `0159`), and, before it in the operator's order and under its own runbook (`docs/runbooks/birmingham-votes-reread.md`), the re-read of stored minutes votes (`minutes_reread.py`: the detection, from the database alone, of the stored votes whose counts are not the tally their own stored text prints; the comparison of the reading as it was with the tally rule on cached minutes texts; the fetch of those meetings' minutes into the recovery's cache; the plan that pairs each stored vote with the votes the minutes print; the write of a meeting in one transaction of at most five statements, which keeps every stored vote's id and saves the rows first; the listing and one-statement removal of the votes of a meeting that holds another meeting's minutes; and the backfill of each stored minutes vote's own passage, caption, motion, declaration, role and unit from the cached minutes (`plan_passages`, read-only, and `apply_passages`, one UPDATE a meeting behind a count and a save file, through the same `passage_columns` of `docket.analysis.vote_passage` that ingest stores for a new meeting; `docs/runbooks/birmingham-vote-passages.md`, decision `0182`), all called by `scripts/reread_minutes_votes.py`; `docs/specs/votes.md`, decision `0160`), and, after it in the operator's order and under its own runbook (`docs/runbooks/birmingham-vote-rematch.md`), the rematch of each stored minutes vote against its meeting's agenda items (`vote_passage_rematch.py`: the read-only plan that sets each vote's passage, re-read from the cached minutes at the offsets the row stores, against the meeting's items through the passage-to-item matcher and puts every vote in one of nine states; the queue file per year of the votes left for plan `birmingham-vote-rulings`; and the guarded apply that inserts only the new links of the three methods switched on, one meeting per transaction behind a count and a save file, and never changes an existing link; called by `scripts/rematch_vote_passages.py`; `docs/specs/votes.md`, "The rematch", decision `0183`), the reason an agenda item has no vote where the city's own documents say it (`no_vote_items.py`: the read-only list over one year's unlinked items, by the pure rules of `analysis/no_vote_reason.py`, the guarded write of `agenda_items.no_vote_reason` from that list, and the check; called by `scripts/mark_no_vote_items.py`; `docs/specs/votes.md`, "Why an item has no vote", decision `0184`), and three writers behind the admin pages (decision `0137`), two of them for tables no other service wrote: `council_members_writer.py` (the insert, the update and the deactivation of a `council_members` row), `admin_users.py` (an admin's `display_name`), and `errors_queue.py` (the errors queue's retry and escalate: the update of the agenda item and its `processing_status_audit` row, in one transaction; `conflict_resolution.py` writes both of those tables too, and its `_audit` is the other writer of the audit table).
- Does not: render HTML, schedule itself, or talk to a vendor site directly.

### Analysis

- Lives in: `src/docket/analysis/`
- Owns: turning documents into facts: the Birmingham minutes PDF parser (attendance and votes), the Mobile minutes reader (`mobile_minutes.py`: the page texts of one minutes file into the date its heading prints and one record per vote with its page, opening no transaction; `docs/specs/votes.md`), the drawing of one page of a PDF as a picture in memory (`pdf_page.py`, with `pypdfium2` and `pillow`, both imported inside its functions; `docs/specs/votes.md`, The minutes page viewer), the approval-title date parser, the N:M vote-to-agenda matcher with its provisional-to-official promotion, and the video OCR subpackage (`ocr/`: classifier, header, layout, sequence, pipeline, rosters).
- Does not: decide when to run; services and the worker call it.

### Enrichment

- Lives in: `src/docket/enrichment/`
- Owns: deterministic extraction from item text: dollar amounts and their display tiers (green under $50K, yellow to $250K, orange to $1M, red above), sponsors, keyword topics, and the hearing reader (`hearings.py`: the date, kind and subject of a public hearing a resolution's title sets, read by fixed rules from the title alone, and the test of whether two titles set one hearing; it imports the standard library only; `docs/specs/coming-up.md`).
- Does not: call a language model.

### AI pipeline

- Lives in: `src/docket/ai/`
- Owns: the Anthropic client with its tool-use pattern and retries, prompt versions, Wave 0 non-LLM classification, Stage 1 extraction, Stage 2 Smart Brevity rewrite, Stage 2.5 reconcile, badge policy, batch submission and ingest, cost telemetry, the operator CLI, the daily budget gate, and the two 0 to 10 scores on every item (significance and consent placement), which stay NULL until the pipeline has processed the item. Its `transcripts/` subpackage holds the transcript stages the worker advances one at a time (speaker resolution, event extraction on both the transcript and the minutes side, the citation guard, the deterministic aligner, the comparison judge, alerts), the search-card stage that runs after them in the same tick and keeps its own bookkeeping table (`cards.py`; `docs/specs/search.md`), and the Haiku-versus-Sonnet A/B harness; `docs/runbooks/transcripts.md` is its runbook.
- Does not: serve pages or own the cron schedule.

### Worker

- Lives in: `src/docket/worker/`
- Owns: the APScheduler process on the Railway `worker` service, the task wrappers that call services, and Healthchecks.io pings. The schedule is the code in `scheduler.py`, not any prose.
- Does not: contain business logic.

### Web

- Lives in: `src/docket/web/`
- Owns: the Flask app factory, public routes and HTMX partials, admin routes, session auth, Jinja templates and the design-system CSS.
- Does not: by rule, execute SQL; see Known rough edges.

### Blog

- Lives in: `src/docket/blog/`
- Owns: loading markdown posts with frontmatter from `content/blog/` and rendering them under each city.
- Does not: touch meeting data.

### Migrations

- Lives in: `src/docket/migrations/`
- Owns: numbered schema migrations and the runner that applies, rolls back, and reports them.
- Does not: seed data outside a numbered migration.

### Scripts

- Lives in: `scripts/`
- Owns: one-off backfills and operator tools, including `deploy.sh`.
- Does not: get scheduled; anything recurring moves into the worker.

### Transcriber

- Lives in: `transcriber/`
- Owns: the desktop producer that transcribes council video and uploads through the `transcriber` database role, which can write only the transcript tables, its heartbeat, `meeting_video_alignments` (where an attached YouTube recording sits on its Granicus clip's clock, one row per confirmed stretch; select, insert, update, and delete), and `granicus_clip_sound` (where a meeting's Granicus clip is silent, one row per meeting; select, insert, and update).
- Does not: write any other table; it reads `meetings`, `municipalities`, `council_members`, `agenda_items`, and `meeting_videos` to find work, and `scripts/sql/create_transcriber_role.sql` holds the grants.

## Layer map and dependency rules

From outermost to innermost: entry points (`web/`, `worker/`, `ai/cli.py`, `enrichment/cli.py`, `migrations/runner.py`, `scripts/`), then `services/`, then the domain layers (`adapters/`, `analysis/`, `enrichment/`, `ai/`, `blog/`), then `models/`, `db.py`, and `config.py`. Dependencies point inward only.

- Nothing under `src/docket/services/` may import from `src/docket/web/` or `src/docket/worker/`.
- Nothing under `src/docket/adapters/`, `src/docket/analysis/`, `src/docket/enrichment/`, or `src/docket/blog/` may import from `src/docket/services/`, `src/docket/web/`, or `src/docket/worker/`. Exception: `enrichment/cli.py` is an entry point and may import services.
- Nothing under `src/docket/models/` may import from any other `docket` package.
- Nothing under `src/docket/web/` may call `db()` or `db_cursor()` or execute SQL; it calls services.
- `src/docket/ai/` may not import from `src/docket/services/`. This rule is currently violated; see Known rough edges.

## Cross-cutting invariants

- Services own transactions; a transaction opened anywhere else is a defect.
- Every row produced from a source document stores a link to that document and the source kind (`minutes_text`, `video_ocr`, `api`).
- Configuration reaches code only through `src/docket/config.py`, which reads environment variables; no module reads `os.environ` directly for a setting that config already exposes.
- Anything that writes a shared queue row claims it with `FOR UPDATE SKIP LOCKED` so a second worker instance is safe.
- Prompt and schema versions are compared with a floor (`>=`), never equality.

## Known rough edges

- Some web modules still execute SQL directly, contrary to the web rule above. `D7` in `docs/DEBT.md` lists them.
- `src/docket/ai/` imports from `src/docket/services/`, an inward layer reaching outward: the badge-slug lookup (`D8` in `docs/DEBT.md`) and the cancelled-title check (`D83`); those rows list the sites.
- `src/docket/rosters/` is an empty leftover from an early layout; council rosters are stored by migration and resolved in `src/docket/analysis/ocr/rosters.py`. Deleting it is `D33` in `docs/DEBT.md`.
- A few modules read `os.environ` for settings that belong in `src/docket/config.py`, contrary to the configuration invariant above. `D34` in `docs/DEBT.md` lists them.
- `src/docket/worker/tasks.py` opens its own transactions in some task bodies, contrary to the services invariant above and the Worker rule. `D65` in `docs/DEBT.md` lists them and counts them.
- `src/docket/ai/`, `src/docket/analysis/`, `src/docket/blog/`, and the entry point `src/docket/enrichment/cli.py` open their own transactions, contrary to the services invariant above. `D92` in `docs/DEBT.md` counts them by layer.
- `src/docket/analysis/vote_matcher.py` opens its own transactions in seven functions, contrary to the services invariant above. `D111` in `docs/DEBT.md` names them and their callers.
- `src/docket/services/agenda_text.py` and `src/docket/services/archived_meetings.py` each request a file from a city's site themselves, contrary to the Services component's line that the layer does not talk to a vendor site directly. `D247` in `docs/DEBT.md` names the functions and their callers.
