# 2. How a meeting enters the database

The daily ingest turns what chapter 1's sources publish into rows in `meetings`, `agenda_items`, `votes`, and `member_votes`, and, from the stored item titles, the scheduled public hearings ("Scheduled hearings", below); the committees' own documents take a separate, smaller path into two tables of their own ("The committee documents path", below). One service owns the whole transaction: `ingest_municipality("birmingham")` in `src/docket/services/ingest.py`, called by the worker task `ingest_all` (`src/docket/worker/tasks.py`) and runnable by hand. This chapter follows one meeting through it.

## The order of the morning

The worker (`src/docket/worker/scheduler.py` owns the times; this page does not repeat them) runs the ingest-side tasks each morning, Chicago time, in this order: `city_calendar` (refresh the council's calendar events), then `ingest_all` (Granicus), then `youtube_ingest` (the channel), then `non_meetings` (hide the clips that are not meetings), then `committee_documents` (the committees' agendas and minutes). In the afternoon a second, shorter pass runs for Birmingham alone, `ingest_afternoon`, then `youtube_ingest` and `non_meetings` again, so that a recording posted during the day has its row before the Legion's scheduled transcriber run (chapter 7). Once a week, before them, `repair_empty_agendas` clears the "scraped" flag on recent meetings that have an agenda link but zero items, so they are tried again. Every task pings its Healthchecks.io check at start, success, and failure (`src/docket/worker/health.py`; `docs/runbooks/cron-worker.md` lists the checks).

## Step 1: the meeting row

For each meeting the Granicus publisher page lists, ingest looks for a row by `(municipality_id, external_id)`.

- **Found.** The row is updated: title, date, agenda, minutes, video, and source URLs are always rewritten from the feed; `start_time` and `duration_s` keep a stored value if the feed has none. The five classification columns are rewritten from the title only while the row is still title-classified and not locked by an admin (`_CLASSIFICATION_GATE`), so a body name the calendar, a YouTube title, or an admin placed survives the daily refresh.
- **Not found, and the id is a clip id.** Before inserting, ingest tries to **upgrade an `event-` row in place**: the upcoming-meeting row created weeks earlier is renamed to the clip id, keeping its agenda items, if exactly one `event-` row on that date matches by title, or failing that, if exactly one exists that day. When that is ambiguous, a new row is inserted instead; a duplicate meeting is recoverable, a wrong merge is not.
- **Not found otherwise.** A new row is inserted, classified from its title, `type_source = 'title'`.

A `processing_status` row per meeting carries two gates, `agenda_items_scraped` and `votes_scanned`, so each later step runs once per meeting and a re-run of ingest is cheap.

## Step 2: agenda items

For a meeting not yet scraped:

- A **clip** meeting that was never an upcoming row takes its items from the agenda PDF and their times from the player page's index points. A point whose marker and text match an agenda item becomes a row with the agenda's title and whole body, the printed number as `item_number`, the chapter id as `external_id` and the point's time; a point the agenda does not match (an item added on the floor, a clerk's reworded item) stays a row with the player's label as its title, its position as `item_number` and no description; an agenda item no point names is stored with no time. With no readable agenda the items are the index points alone. `docs/specs/item-text.md` owns the rule.
- An **event** meeting's items come from the agenda PDF, text-extracted and parsed. Their ids are `event-<id>-<item_number>`. When any items were found, one extra un-numbered item, `event-<id>-minutes-approval`, is added so that the adoption sweep (step 4) has something to find.

Inserts use `ON CONFLICT DO NOTHING` on `(meeting_id, external_id)`, so items are never duplicated. An empty scrape still marks the meeting scraped; the weekly repair task is what gives it another chance.

Every new item is **enriched inline** (`src/docket/services/enrichment.py`): the dollar amount and its display tier, the sponsor, a cleaned title, a keyword topic, and the two AI scores set to their not-yet-processed state. Chapter 3 describes these columns.

For a clip meeting that was already scraped (because it began life as an `event-` row from the PDF), ingest instead **backfills video timestamps**: it reads the player's index points (`fetch_index_points`), matches them to the PDF-born items by the `ITEM N` number in the points' titles, fills `video_timestamp_seconds` where NULL, and rewrites `external_id` to the chapter id. This is what lets a meeting whose agenda was read before the video existed still open its video at the right moment. The supervised repair of older rows is `scripts/correct_agenda_chapter_ids.py` (`docs/specs/video-links.md`, "Where a cue point comes from").

## Step 3: what kind of meeting this is

After the rows are written, `meeting_types.resolve_and_store` runs over every meeting the feed listed, and every other visible meeting of those dates, and climbs the **evidence ladder** for each one that an admin has not locked: a specific title wins outright ("Special Called Finance Committee"); for a generic title, an attached YouTube recording's cleaned title wins; then the day's calendar events (read with the day's other recordings: on a day with several committee events a recording of ten minutes or more takes the one committee the already-named recordings leave over, when exactly one is left and nothing else competes for it, and a stream test of a few minutes does not take a name from the full recording beside it; `0088`); then the schedule rule (a generic clip on a day other than the council's Tuesday, with no minutes and not cancelled, is a committee recording); and otherwise the generic council reading stands. The winning rung is recorded in `type_source`, and the five columns are written in one statement. `docs/specs/meeting-types.md` owns every rule and the reader-facing label; the key point for the content flow is that **a reader never sees the clip's raw name as the meeting's name**, and a row moves back down the ladder on its own when it gains minutes or a cancelled title.

A clip that is not a meeting leaves the site. The clerk's streaming equipment leaves recordings of a few minutes in the archive on days when nothing was scheduled, under the same generic title as a real clip. The task `non_meetings` hides a generic-titled clip with no agenda, minutes, items, or YouTube recording, on a day the stored calendar shows no council or committee event, when it runs under ten minutes or its transcript is `low_speech`, once it is four days old (`0089`). It hides nothing unless the sitemap's event pages were all read within the last 36 hours (`0090`), holds back a clip whose transcript has speech, and never again hides a row an admin has unhidden; `/admin/meetings/hidden` shows each hidden row with its reason and the clips held back. `docs/specs/meeting-types.md`, "Clips that are not meetings", owns the rule.

A cancelled meeting is detected from its title alone (`query.is_cancelled_title`); there is no flag column. It stays an ordinary row, labelled "(cancelled)", and the city-page prose about actions skips it (`0058`).

## Step 4: votes and the adoption sweep

For a clip meeting with a minutes link whose `votes_scanned` gate is open, the adapter fetches the minutes PDF and parses it into votes with each member's position; ingest writes `votes` and `member_votes`, resolving each stored member name to a `council_members` row at insert (chapter 3). `event-` rows are skipped; they have no minutes yet.

Then the **minutes adoption sweep** (`src/docket/services/minutes_adoption.py`): when a later meeting carries an agenda item whose title approves the minutes of an earlier date or date range, and that item has a passed vote, the earlier meeting's `minutes_adopted_at` is set. Adoption is the moment a meeting's minutes become official, and chapter 3 explains why it matters: a vote-to-item link made from unadopted minutes is provisional, and adoption promotes it. Dates are parsed from the item's title, never guessed (`0010`); when several rows share the adopted date, only those with minutes are flipped, and when none has minutes the sweep warns and skips.

## Scheduled hearings

Between steps 3 and 4, for a city whose metadata carries `coming_up` (chapter 1), ingest reads the titles of the agenda items of recent meetings for a resolution that sets a public hearing, by fixed rules and with no language model, and keeps `public_hearings` and `public_hearing_items` in step with what it reads; a title that gives no date stores nothing (`0108`), and a failure here is logged and stops nothing. It is a step of ingest and not a worker task of its own (`0111`). The coming-up page (chapter 6) lists the hearings. `docs/specs/coming-up.md`, "Scheduled hearings", owns the reader's rules, the two tables, and the refresh.

## The committee documents path

The committees' agendas and minutes (chapter 1, section 5) do not pass through `ingest_municipality`. The worker task `committee_documents` calls `refresh_all` in `src/docket/services/committee_documents.py`, which runs four steps for the city, each of which can be run again without harm:

1. **List.** Each of the eight committee pages is fetched and every PDF it links becomes a `committee_documents` row, once per address. A page that fails is skipped; the task fails only when every page did.
2. **Read.** Up to 25 documents not yet read are fetched. The text is stored, with what the document's own first lines say it is (committee, date, agenda or minutes); minutes are read into `committee_items`, one row per thing the committee took up, with the action's own words, its category, and the mover and seconder when the minutes name them. A scanned image is kept as a link with no text; a document that fails to arrive is tried on three runs and then left.
3. **Read again.** Stored text is re-read, with no fetch, when a reading rule has changed (`PARSER_VERSION`).
4. **Attach.** Each document is given the committee meeting it records: the visible committee row of that date whose body is that committee. When minutes have no such row, one is created with external id `cdoc-<committee>-<date>`, classified from its title like any other row, because minutes prove the meeting was held; an agenda with no row waits, since a posted agenda does not prove a meeting. A document once attached is not moved (`0100`).

This path writes no `agenda_items`, `votes`, or `member_votes` row and leaves `meetings.agenda_url` and `meetings.minutes_url` alone (`0095`), so nothing in chapters 3 to 5 sees a committee item: no AI summary, no search result, no dollar total. What a reader sees is on the meeting's page (chapter 6 describes that page; `docs/specs/committee-documents.md`, "What the meeting page shows", owns this part of it). The first fill of production is the operator's script `scripts/backfill_committee_documents.py`.

## What ingest does not store

- **No PDFs.** Agenda and minutes PDFs are downloaded, parsed in memory, and discarded; the meeting row keeps the URLs. The minutes text is cached later, by the transcript pipeline, in `minutes_texts` (chapter 5). A committee document's extracted text is kept in `committee_documents`, with the PDF's address and hash; the PDF is not.
- **No cancellations flag, no attendance table** of its own: attendance comes from the minutes parser (chapter 3).
- **No merges on doubt.** Every place ingest could merge two records (event-to-clip upgrade, YouTube-to-clip pairing) inserts or creates a new row when the match is not certain.

## Where to look

| Question | Owner |
| --- | --- |
| Exactly which URLs the adapter fetches and what each returns | `src/docket/adapters/granicus.py` |
| The upsert, the gates, the upgrade-in-place, the timestamp backfill | `src/docket/services/ingest.py` |
| The ladder, the label, the calendar, the YouTube pass, the hiding of clips that are not meetings | `docs/specs/meeting-types.md` |
| The committee documents: listing, reading, attaching, creating a `cdoc-` row | `docs/specs/committee-documents.md`; `src/docket/services/committee_documents.py` |
| The adoption sweep | `src/docket/services/minutes_adoption.py`, decisions `0007`, `0010` |
| The scheduled hearings: the reader, the two tables, the refresh | `docs/specs/coming-up.md`; `src/docket/enrichment/hearings.py`, `src/docket/services/hearings.py` |
| Task order and times | `src/docket/worker/scheduler.py`; `docs/runbooks/cron-worker.md` for operating it |

Next: [3. Votes, members, and the facts on an item](03-votes-and-facts.md).
