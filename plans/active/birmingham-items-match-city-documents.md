# Birmingham's stored agenda items and vote numbers say what the city's documents say

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub publishes Birmingham's council record with every fact linked to the city's own document. For most council meetings archived in 2024, 2025 and 2026 the stored agenda item is not what the city's agenda says: its title stops at about 255 characters and it has no description, because the text was taken from the labels on the city's video player and not from the agenda PDF the city publishes for the same meeting. A read-only count on production on 2026-12-21 (`docs/research/2026-12-20-item-lineage/production/counts.txt`, statement P1) found 1,480 such titles in 2024, 1,917 in 2025 and 667 in 2026. A reader sees a sentence that ends in the middle of a word; the hearing reader cannot find a hearing date that lies past the cut; and a test of linking one matter across meetings, run on 2026-12-20, was refused a go because the text it had to work on was cut.

After this plan's code is merged and deployed and the operator has run the steps the plan writes out, the stored record for those three years agrees with the city's agenda and minutes, and each claim can be checked:

An item page and a search result show the whole agenda text. The same count statement prints, for 2024 to 2026, only the rows the operator's dry run listed as unmatched or skipped, and that number is stated. A clip that is archived without ever having been an upcoming meeting row takes its item text from the agenda PDF and its video time from the player page.

Nothing is renumbered and nothing is lost. The text is written onto the existing rows: no `agenda_items.id` changes, and no row loses its video timestamp, its chapter id, its vote links, its transcript segments, or anything else that points at it.

The agenda reader takes every marker the clerk writes (`P ITEM 6.`, `(ph) ITEM 2.`, `P(ph) ITEM 1.`, `CONSENT (ph) ITEM 2.`, `ADDENDUM ITEM 76.`, and `CONSENT ITEM 52 .` with a space before the full stop), so no item holds the next item's text, no item ends with the next section's heading, and the agenda's closing note (`NOTE: The following matters were withdrawn...`) is no longer stored on the last item.

One agenda item that is stored as two, three or four rows in one meeting is one row. The address of each retired row, `/al/birmingham/items/<id>/`, answers 301 (a permanent redirect) to the surviving row, so a link someone saved still works.

A vote read from the minutes carries its own resolution number. Vote 1378 is `RESOLUTION NO. 1970-25`; it is stored as `970-25`, the number of the resolution it amends, because the parser takes the last number cited before the tally.

The operator holds a count of the meetings in clips 1793 to 1962 whose minutes are a web page and hold no stored vote (at most 4 of 77), to decide later whether a reader for them is worth building.

The plan also says, for each thing that changed text sets off (the search index, public hearings, sponsors, topics, and the AI headline and summary written from the cut text), what happens and what it costs, and it leaves the one step that spends money, re-running the AI lines for the changed items of 2025 and 2026, to the operator, who reads the count and the cost first.

How to see it working after the operator's steps: open `https://docket.pub/al/birmingham/items/254/`, which today shows a title that is nothing but `(ph) ITEM 2.`, and read the item's text; open `https://docket.pub/al/birmingham/items/361/` and be taken to the page of item 360 or the reverse, whichever survived; run the count statement and compare.

## Progress

Each line below is one milestone, done in one session. A session ticks its line by changing `- [ ]` to `- [x] (YYYY-MM-DD HH:MMZ)` and changes nothing else on that line.

- [ ] M1. The agenda reader takes every marker the clerk writes and ends an item at the next marker, section heading or closing note.
- [ ] M2. A minutes vote's resolution number is the vote's own, the matcher's number tier follows it, and a correction of stored votes exists with a dry run.
- [ ] M3. The stored rows of an archived meeting are matched to the items of its agenda PDF, and a dry run prints what would change and writes nothing.
- [ ] M4. The matched text is written onto the existing rows, one statement per meeting, and the changed rows can be queued for the item pipeline.
- [ ] M5. A clip archived without ever being an upcoming row takes its items from the agenda PDF and their times from the player page.
- [ ] M6. Rows that are one agenda item are merged to one row, and a retired item address answers 301 to the survivor.
- [ ] M7. The specs, three decision records, the operator's runbook and the debt register say what is now true.

## Surprises & Discoveries

As authored on 2026-12-21 by the plan's author (a planning session of `/cycle-plan`), nothing has been executed, so there is nothing from execution to record. What the author measured while writing the plan is in Artifacts and Notes, labelled as the author's.

## Decision Log

- Decision: The text of an archived item is written onto the row that exists. A row that came from the video player keeps its `id`, `external_id` (the chapter id), `item_number` (its position in the player's list), and `video_timestamp_seconds`; its title becomes the stored marker and clerk's note, unchanged, followed by the agenda PDF's title, and its description becomes the PDF item's whole body.
  Rationale: The goal requires that no id changes and nothing hanging off a row is lost. Deleting and re-ingesting (what `scripts/reset_agenda_items.py` does) would change every id. The marker and note are kept at the start of the title because `src/docket/ai/wave0.py` reads a withdrawal from the start of the title (`CONSENT ITEM 22. WITHDRAWN ...`), and the note is the clerk's, not the agenda's.
  Date/Author: 2026-12-21, plan author.

- Decision: `item_number` is not changed on rows that came from the player, so it goes on meaning "position in the player's list" there and "the printed number" on rows that came from a PDF. Debt row `D91` (the identifier check that confuses the two) is re-deferred by this plan and not paid.
  Rationale: `item_number` orders the meeting page (`src/docket/services/query.py`, natural sort) and is used by `vote_matcher`'s item-number tier; changing it on about 4,000 rows changes page order and can change vote matching, which is a plan of its own. The brief names the D91 check out of scope.
  Date/Author: 2026-12-21, plan author.

- Decision: A stored row is matched to a PDF item by the number in the row's own leading marker, and then confirmed by text: the stored text after the marker, reduced to lower-case letters and digits, must contain the first 40 such characters of the PDF item's title and agree with it from there to the end of the shorter. A row that is only a marker is matched by number alone, except a marker that says ADDENDUM. A row with no marker (`ROLL CALL`, `ADJOURNMENT`) is left alone and not counted.
  Rationale: On the 84 agenda PDFs the author had, this matched 4,193 of 4,255 marker rows and left 62 (1.46%) unmatched, 49 of them addendum items the PDF does not hold. Number alone would write the wrong text onto a row when the clerk renumbers; text alone cannot place a bare marker.
  Date/Author: 2026-12-21, plan author.

- Decision: The dry run and the apply both stop, writing nothing, when unmatched rows exceed 5% of the rows that carry an item marker over the whole window, and both skip (and list) any single meeting where the share exceeds 25%.
  Rationale: The author's observed share is 1.46% overall and 14.5% in the worst meeting (clip 1854, 9 of 62). 5% is more than three times the observed share, so it does not trip on the known addendum items, and a wrong or replaced PDF for one meeting shows as a share far above 25%.
  Date/Author: 2026-12-21, plan author.

- Decision: The parser ends an item's body at a fixed list of headings and at the closing note, not at "any line in capitals".
  Rationale: Weed-lot and vehicle lists inside an item end in lines of capitals (`ID Number 012900173028005000`, street names), so a rule on capitals would cut real text. The fixed list removed every heading from every body in the 84 agendas.
  Date/Author: 2026-12-21, plan author.

- Decision: A vote's own number is the last heading line (`RESOLUTION NO. N` or `ORDINANCE NO. N` alone on its line) between the previous tally and the vote's own tally. A number cited in running text is not the vote's number. When no heading is in that stretch the number is NULL.
  Rationale: On 384 numbered votes of 2025 and 2026 the rule keeps 287, corrects 26 (vote 1378 among them), and sets 70 to NULL; of those 70, 47 held the previous vote's number and 23 held a number the vote's text only cites. A wrong number is worse than none, because the number is what a later linking test will join on.
  Date/Author: 2026-12-21, plan author.

- Decision: The matcher's first tier (`_try_resolution_match` in `src/docket/analysis/vote_matcher.py`) tries the vote's own number and then the numbers cited in the vote's own passage, newest first, and keeps its method label `resolution_number`. Stored vote links are not rematched by this plan.
  Rationale: An agenda item never prints the number the clerk gives a resolution after the meeting; it prints the number of the resolution it amends. All 27 active links made by this tier in 2025 and 2026 were made through a number that is not the vote's own; 22 of them are found again through a number cited in the vote's own passage and 5 were made through the previous vote's number. Rematching wholesale is out of scope; the correction's dry run counts the links that would not be made again and the operator reads them.
  Date/Author: 2026-12-21, plan author.

- Decision: Rows are merged only after the text is written, by a rule on stored data: same archived council meeting, same number in the leading marker, and either both descriptions present and equal or both absent with the same text after the marker. The survivor is the row whose `processing_status` is `withdrawn` when exactly one row of the group is withdrawn; otherwise the row with the earliest video timestamp; otherwise the lowest id.
  Rationale: After the text backfill, two chapter rows for one item hold the identical PDF body, which is the strongest evidence they are one item. The withdrawn row survives because withdrawal is the item's outcome and the page hides withdrawn items; otherwise the earliest time survives because the item's video link should open where the council first takes the item up. The retired row's time, chapter id and every value that could not be moved are saved in the redirect record, so nothing is lost.
  Date/Author: 2026-12-21, plan author.

- Decision: Every operator step is after the pull request merges and both services are deployed, and none is a milestone. The milestones build and test against text and rows the tests make; the dry runs on real data are the first operator steps.
  Rationale: A milestone session cannot reach production or the network, and `/cycle-run` runs the milestones one after another without waiting for the operator. The goal asks that old and new be compared on real data before any production write, not before the merge; the redirect route and migration must be live before any row is retired. The operator may run the two read-only dry runs from the branch before merging; the runbook says how.
  Date/Author: 2026-12-21, plan author.

- Decision: Neither decision `0107` nor decision `0108` is amended. No reader code changes for hearings.
  Rationale: `0107` says how two hearings are told apart (date, kind, opening of the subject); `0108` says a hearing whose date the stored title does not hold is not stored. Both stay true: the reader still reads the title alone, the title becomes whole for matched rows of 2024 to 2026, and titles before 2024 and unmatched rows stay cut. What changes is the paragraph of `docs/specs/coming-up.md` that says how many titles are cut.
  Date/Author: 2026-12-21, plan author.

- Decision: The AI re-run is an operator step through the counted item path (`python -m docket.ai.cli --items --limit <n>`), one meeting at a time, for rows the apply changed in meetings dated 2025-01-01 or later. 2024's headlines and summaries stay and are recorded as debt with the dry run's count. No batch is submitted.
  Rationale: The operator's answer of 2026-12-21. The counted path avoids debt rows `D230` and `D232`, which concern batches.
  Date/Author: 2026-12-21, plan author.

- Decision: Debt row `D131` (a committed runner for the "take each rule out" check) is re-deferred, not paid, though this plan has six code milestones.
  Rationale: The operator's goal is a reader's outcome; the runner is a tool with its own acceptance and belongs to a plan made for it through `skills/capability-build/SKILL.md`. Each session makes the check as `skills/plan-execute/SKILL.md` describes and records its counts.
  Date/Author: 2026-12-21, plan author.

## Outcomes & Retrospective

As authored on 2026-12-21 by the plan's author, nothing has been executed, so there is no outcome to compare with the purpose. The closing retrospective is written after the pull request merges, not by a milestone of this plan.

## Context and Orientation

### The repository in one paragraph

docket.pub is Python 3.10, Flask, and PostgreSQL. Code is under `src/docket/`. `adapters/` fetch from a city's site; `analysis/` and `enrichment/` are pure readers of text; `services/` own every database transaction; `web/` holds routes, which call services and execute no SQL; `scripts/` are command lines that call services. A cron worker on Railway runs ingest twice a day. Read `AGENTS.md` and `docs/PRINCIPLES.md` before editing. The one check command is `./tools/verify`, run from this worktree's root with its own `venv/`; it takes about 86 seconds on the development machine (observed by the author on 2026-12-21: `verify: all 6 checks passed in 86s`) against a budget of 360 seconds. Bare `pytest` is refused unless `DATABASE_URL` names a database called `docket_test_*`; the form for a single file is given in Concrete Steps.

### Where Birmingham's item text comes from today

Birmingham publishes meetings through Granicus, a hosted video and agenda service (`bhamal.granicus.com`). `src/docket/adapters/granicus.py` knows two kinds of meeting. An upcoming meeting has the external id `event-<n>`; `fetch_agenda_items` sends it to `_fetch_agenda_items_from_pdf`, which downloads the agenda PDF named by `meetings.agenda_url`, turns it to text with `extract_text_from_pdf` (in `src/docket/analysis/minutes_parser.py`; it uses the library pdfplumber, page by page), and parses it with `parse_agenda` in `src/docket/analysis/agenda_parser.py`. Each item gets the printed number as `item_number`, a title (the body up to the first `(Submitted by` or `(Recommended by`), the whole body as `description`, and the external id `event-<n>-<number>`. An archived meeting, called a clip, has an all-digit external id; `fetch_agenda_items` reads the clip's player page, whose index points are the clerk's markers on the video. Each index point becomes an item whose title is the marker's label (Granicus cuts it at about 255 characters), with no description, `item_number` equal to the point's position in the list, `external_id` equal to the chapter id, and the video time.

`src/docket/services/ingest.py` stores items in `_ingest_agenda_items`: it calls `enrich_agenda_item(title, description, is_consent)` from `src/docket/services/enrichment.py` (which returns `clean_title`, `sponsor`, `dollars_amount`, `topic` and two scores), and inserts with `ON CONFLICT (meeting_id, external_id) DO NOTHING`. Once a meeting's items are stored, ingest never rewrites their text. When an upcoming row later becomes a clip (`_try_upgrade_event_row`), `_backfill_video_timestamps` reads the player page and, for each stored item with no time, takes the first index point whose label names the item's number (`\bITEM\s+(\d+)\b`) and writes its time and chapter id in one `UPDATE ... FROM (VALUES ...)` per meeting. That statement is the house pattern this plan follows for bulk writes (decision `0026`, `docs/decisions/0026-bulk-changes-are-one-targeted-statement.md`: a bulk change is one targeted statement that names what it changes, not a loop of reads and writes).

So there are two shapes of stored row in archived council meetings. A "player row" has a title that begins with a marker (`CONSENT ITEM 13.` then a line break then the text), no description, and a position as `item_number`. A "PDF row" has a title with no marker, a description, and the printed number as `item_number`; meetings that were stored as upcoming rows first (most since about May 2026) have PDF rows. In the export the author read (Birmingham, 2025 and 2026, 101 archived council meetings, 6,531 rows), 4,636 rows had no description and 1,895 rows in 30 meetings had one.

### What is wrong, with the evidence

The measure spike of 2026-12-20 is recorded in `docs/research/2026-12-20-item-lineage/` (`results.md`, whose section "Stop condition met" lists what this plan must hold; `grades/spot-check.md`; `production/counts.txt`) and in `plans/completed/birmingham-matter-linking-measured.md`. Its pull request, #217, is merged: this branch was cut from the merge commit `c429d85`, and those files are present in this worktree. If a session finds `docs/research/2026-12-20-item-lineage/results.md` absent, it is on the wrong base: it stops, ticks nothing, and writes a note to the operator in Surprises & Discoveries.

Cut titles. Statement P1 of `scripts/spikes/lineage/sql/production_counts.sql` counts Birmingham titles of 254 to 256 characters. On 2026-12-21: 2024 had 1,480 of 2,602 items, all with no description; 2025 had 1,917 of 3,270; 2026 had 671 of 3,395, 667 with no description. The years 2008 to 2023 hold 23,102 more; those are out of scope and are recorded as debt with that figure. Statement P2: archived council meetings in 2024, 2025 and 2026 number 50, 52 and 67; 49, 49 and 66 of them (164) have an `agenda_url`; 143 have items. The agenda of clip 1972 answered 404.

Markers the parser does not know. The parser's marker is `((?:CONSENT(?:\([a-z]+\))?\s+)?)ITEM\s+(\d+)\.`, not anchored to a line. It finds `ITEM 6.` inside `P ITEM 6.`, so the item is found, but the `P` is left on the end of the item before; `CONSENT (ph) ITEM 2.` (with a space) leaves `CONSENT (ph)` on the item before and stores the item as not on the consent agenda; a marker with a space before the stop (`CONSENT ITEM 52 .`) or with no stop is not found at all, so the item before swallows it (item 60597, whose description is 40,660 characters and holds its neighbour). On the player side, 302 rows are a bare marker with no text (item 254 is `(ph)`, two tabs, `ITEM 2.`).

Text that belongs to no item. The last item of a section ends with the next section's heading (GitHub issue #216, open: `INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS` stored at the end of the description of items such as 59180, 61574, 61906, 63223, 61224; 30 items). The last item of an agenda ends with `OLD AND NEW BUSINESS PRESENTATIONS REQUEST FROM THE PUBLIC ADJOURNMENT` and, on 15 agendas, with the clerk's closing note that begins `NOTE: The following matters were withdrawn`.

One item, several rows. The clerk sometimes places two or more markers for one item (the item is opened, set aside, taken up again). Each marker became a row. The six pairs the spike named (360/361, 721/731, 50/52, 1669/1671, 3673/3674, 1436/1438) are all of this kind, and so is 58820/58821 (meeting 2224, clip 1978, `P(ph) ITEM 1.`), whose second row carries `WITHDRAWN` on the marker line and the status `withdrawn`. The author counted 70 such groups holding 161 rows in the 2025 and 2026 export (54 pairs, 11 threes, 5 fours). Items 62832 and 62881 are not this: they repeat a council agenda on a leftover `event-` row typed as a committee (debt `D137`, issue #62), which is two meetings and not one item twice in one meeting; the merge looks only at archived council meetings (all-digit external id, type `council`), which leaves them out.

Vote numbers. `_build_vote` in `src/docket/analysis/minutes_parser.py` takes `res_matches[-1]`, the last `RESOLUTION` or `ORDINANCE` number in the 1,500 characters before the tally, and falls back to `extract_resolution_number(raw_text)` in `src/docket/analysis/vote_resolution_extractor.py`, which takes the rightmost number before any tally. A vote's stored `raw_text` is a window on the minutes (from 1,500 characters before the vote to 200 after), not the motion's own passage, so it often holds the end of the previous motion. Birmingham's number is not printed on any page (the template prints a number only for votes read by a minutes reader, which are Mobile's); it is used by the matcher's first tier and by the linking test to come.

### What hangs off an agenda item

A throwaway database built from the migrations (latest `051`) shows these references to `agenda_items(id)`: `vote_agenda_items` (the link between a vote and an item; cascade on delete; unique on `(vote_id, agenda_item_id)`; carries `is_manual` and `is_active`), `agenda_item_badges` (cascade; unique on `(agenda_item_id, badge_slug)`), `agenda_item_badges_audit` (set null), `ai_batch_items` (cascade; primary key `(batch_id, agenda_item_id)`), `processing_status_audit` (no cascade: a delete fails while a row here points at the item), `transcript_segments` (set null), `minutes_discrepancies` (set null), `agenda_item_search_cards` (primary key is the item; cascade), and `public_hearing_items` (primary key is the item; cascade; `src/docket/services/hearings.py` owns every statement on the hearing tables). Two places hold an item id with no foreign key: `coverage_subject_links` (`subject_type = 'agenda_item'`, `subject_id`) and `meeting_events.agenda_item_refs` (an integer array). `agenda_items` is unique on `(meeting_id, external_id)`.

`agenda_items` has the trigger `agenda_items_search_trigger`, `BEFORE INSERT OR UPDATE ... FOR EACH ROW`, which recomputes `search_vector` from the title, headline, description, the AI fields and the item's search card. It is a row trigger with no column list, so it fires for every row of a bulk `UPDATE ... FROM (VALUES ...)`; the search index therefore follows the new text with no separate step. M4 pins this with a test.

The item page is the route `item_detail` in `src/docket/web/public.py` (`/al/<slug>/items/<int:item_id>/`); it answers 404 when `query.get_agenda_item` finds nothing. The sitemap lists item addresses from `list_items` in `src/docket/services/sitemap.py` (every item of a visible meeting, cached for a day), so a deleted row leaves the sitemap by itself within a day.

### What changed text sets off

The search vector: recomputed by the trigger, at no cost beyond the write.

Sponsor, dollar amount and topic: `enrich_agenda_item` computes them from the title and description; the apply writes the values the live ingest would have stored for the same PDF item, and the dry run counts how many of each change. `extract_recommended_by` in `src/docket/enrichment/sponsors.py` has no caller and is not given one.

Public hearings: `read_hearing(title)` in `src/docket/enrichment/hearings.py` reads the title alone. `refresh_hearings` in `src/docket/services/hearings.py` lengthens a stored hearing's key in place when `same_hearing` accepts the new reading and otherwise stores a new hearing and deletes one left with no item. Ingest's stage 3c re-reads the last 120 days on every run, so recent meetings follow by themselves; the rest is `scripts/backfill_hearings.py --city birmingham --since 2024-01-01`, an operator step with a `--dry-run`. One cost is real: a hearing that is replaced, not lengthened, gets a new id, and the calendar feed's event id is `hearing-<id>@docket.pub`, so a subscriber's calendar may show that hearing as a new event. Debt row `D158` lists what the hearing reader misses because titles are cut; parts (a), hearings with no date in the stored title, and (b), weed-lot resolutions whose words "public hearing" lie past the cut, are paid for matched rows of 2024 to 2026 once the operator's steps have run, part (f) shrinks, and (c), (d), (e) and (g) are untouched, so the row is rewritten, not deleted.

AI headlines and summaries: each item's headline, summary and facts were written by the item pipeline (`src/docket/ai/`) from the title and description it had. Every Birmingham item of 2025 and 2026 was reprocessed at the current prompt versions on 2026-12-19 and 2026-12-20 (`plans/completed/item-retries-name-the-fault.md`). The pipeline claims a row only when its status is `pending` and a stored version is NULL or below the current one, so a row is re-queued by setting `processing_status = 'pending'` and `ai_rewrite_version = NULL` together (the test `tests/unit/test_requeue_current_version_rows.py` shows the status alone is not enough); a claimed row runs the whole pipeline again, extraction included (`process_item` in `src/docket/ai/pipeline.py`). While a row is `pending` the pages that require `completed` leave it out, so rows are queued one meeting at a time and processed at once. The author's estimate from the sample is about 3,600 to 3,900 changed rows in 2025 and 2026; the exact count is the dry run's. No per-item cost is recorded anywhere in the repository; the runbook gives the read-only statement that reads the observed cost per item of the 2026-12-19 runs from `ai_runs`, and nothing is re-queued until the operator has read count times cost. `AI_DAILY_BUDGET_USD` defaults to 10 and a run stops above it. The 311 rows of 2025 and 2026 that are `data_quality_skipped` (most are bare markers) gain text and are queued with the rest. Debt row `D12` (about 7,500 consent items with the state `no_agenda_text`) is not otherwise touched: only rows the apply wrote are queued.

Search cards (`agenda_item_search_cards`, built from transcripts) are not rebuilt; a merged row's card is moved or saved.

### Production limits

The production volume is 1 GB; the database stood at 437,958,335 bytes (418 MB) on 2026-12-21, of which `agenda_items` is 163 MB. The author measured 4,517,352 bytes of item body in 84 agendas (4,640 items; mean 973, median 497, largest 58,699), so about 9 MB of description for 164 meetings; with the old row versions an update leaves behind and the larger search vectors, the author's estimate is under 60 MB of growth for the text backfill and as much again for the AI re-run. The apply prints the database size before and after and refuses to start above 800 MB. Nothing in this plan runs on the worker: every production command is run from the operator's laptop against `DATABASE_PUBLIC_URL`, because a second heavy Python process on the worker runs it out of memory. Fetches of the city's PDFs are at least two seconds apart (`GOALS.md`, polite scraping). Deploy is the operator's.

### Debt rows this plan touches

`docs/DEBT.md` holds deliberate deferrals with ids `Dn`. For every file this plan edits the author searched the register for the file's path and name. Paid in part: `D158` (above); `D237`, whose part (a) "fix the record" is this plan and whose part (c) asks for the HTML-minutes count that the runbook's step takes (the appendix-line count of (c), the issues of (b) and the deletion of `data/lineage/` in (d) stay, so the row is trimmed); `D87`, whose part (a) waits on this plan and gets a dated note. Tripped and answered here: `D91` (re-deferred, Decision Log); `D105` and `D106` (wrong or fallback chapter ids on rows given times by number: the match in this plan uses the number in the row's own title and never a chapter id, and writes no chapter id on an existing row, so neither is made worse and both are re-deferred with a dated note); `D12` (not touched, above); `D230` and `D232` (avoided by the counted path); `D137` (excluded from the merge); `D9` (no present-tense spec for ingest: this plan writes `docs/specs/item-text.md` for the behaviour it adds and notes it on the row); `D131` (re-deferred, Decision Log); `D102` (a numbered item that never gets a cue point makes its player page fetched on every run: the apply can insert a swallowed item with no time, which adds its meeting to that case until a point names it; the count is printed and noted on the row). Read and not tripped: `D111` (its trigger is a change to `vote_matcher.py` other than a rule change; this is a rule change), `D92` (the new module under `analysis/` opens no transaction), `D7` (the new route calls a service), `D165`, `D155`, `D24`, `D183`, `D186`, and the rows that name `query.py`, `public.py` and `operations.md` for other functions.

## Plan of Work

The work is seven milestones. Each session starts with `./tools/verify`, does one milestone, ends with `./tools/verify`, updates the living sections with what it observed, and stops. Every commit in a milestone session changes this plan file (decision `0037`); a Progress line's text is never reworded; git hooks are never bypassed. New tests are committed failing first, with the failure recorded, and then the code; for tests that pass on first run, the session takes each rule out of a copy of the code and records which test fails, as `skills/plan-execute/SKILL.md` describes. When a session needs a new decision number or debt id, it takes the lowest number above every one already spent on `origin/main` and in open pull requests at that moment (`git fetch origin` first, then read `docs/decisions/` and `docs/DEBT.md` on `origin/main`, and `gh pr list` for open ones); this plan never states one as a figure.

### M1. The agenda reader

Scope: `src/docket/analysis/agenda_parser.py` and `tests/unit/test_agenda_parser.py` only. At the end, `parse_agenda` returns the right items for every marker form, and no body holds a prefix, heading or note that belongs elsewhere.

The marker. Replace `_ITEM_MARKER_RE` with one that takes, before the word ITEM, an optional prefix word and an optional `(ph)`: the prefix word is `P` (only when the character before it is not a letter or digit), `CONSENT`, or `ADDENDUM` (the clerk also writes `ADDENUM`), followed by any white space; `(ph)` may have spaces inside the brackets and after it; then `ITEM`, spaces or tabs, the number, and then either a full stop after any spaces or tabs, or, with no stop, the end of the line. Case is ignored. The whole prefix is part of the match, so it is no longer left on the previous body. The form the author tested:

    PFX  = r'(?:(?:(?<![A-Za-z0-9])P|CONSENT|ADDEND?UM)\s*)?(?:\(\s*ph\s*\)\s*)?'
    MARK = re.compile(r'(?P<prefix>' + PFX + r')\bITEM[ \t]+(?P<num>\d+)(?:[ \t]*\.|(?=[ \t]*(?:\n|$)))', re.I)

`is_consent` is true when the prefix holds the word CONSENT. The no-stop form is allowed only at the end of a line so that a sentence such as "as amended by Item 4 of the budget" is not a marker.

The body. In `_clean_body` (or a helper it calls), after page-header lines are removed and before white space is collapsed, work on stripped lines: stop at the first line that is exactly one of the closing headings `OLD AND NEW BUSINESS`, `PRESENTATIONS`, `REQUEST FROM THE PUBLIC`, `ADJOURNMENT`, `REGULAR MEETING OF THE COUNCIL`, or that begins `NOTE: The following matters were withdrawn`; then drop trailing lines that are empty or exactly one of the section headings `INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS`, `CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE`, `CONSIDERATION OF CONSENT AGENDA`, `COMMUNICATIONS FROM THE CITY CLERK`, `ADDENDUM`. `REGULAR MEETING OF THE COUNCIL` is in the first list because some agendas append an addendum page after the closing note (clip 1792: `ADDENDUM`, `REGULAR MEETING OF THE COUNCIL`, then items 76 to 78), and those items must still be found: the cut applies inside one item's body, and the markers after it are found as before. Keep the two lists as module constants with a comment saying they are the clerk's fixed headings. `parse_minutes_approval` is not changed. Update the module's docstring and the comment above the marker to list every form.

Tests, in `tests/unit/test_agenda_parser.py`, written in the shape pdfplumber gives (each marker alone on its line, headings alone on their lines, a page header such as `Agenda – December 2, 2025 8` alone on its line). At least: `P ITEM 6.`, `(ph) ITEM 2.`, `P(ph) ITEM 1.`, `P (ph) ITEM 1.` and `CONSENT (ph) ITEM 2.` each leave nothing on the body before, and the last gives `is_consent` true; `ADDENDUM ITEM 76.` and `ADDENUM ITEM 77.` are found and the word is not left behind; `CONSENT ITEM 52 .` after item 51 yields two items; `CONSENT ITEM 28` with no stop, alone on its line, yields an item, and the same words inside a sentence do not; a section heading followed by a page header between two items is on neither; the closing headings and the closing note are not on the last item; items on an addendum page after the note are found; a body that ends with a line of capitals that is not a heading keeps it. Add one whole-document test on a copy of the committed text `docs/research/2026-12-20-item-lineage/sources/agenda-1994.txt` placed at `tests/fixtures/agendas/agenda-1994-layout.txt`: the author's candidate found 65 items in it where the present parser finds 64 (the lost one is `CONSENT ITEM 28`), and 60 consent items where the present parser finds 59. That file is a `pdftotext -layout` text, not pdfplumber's, which is why only counts are asserted on it.

Known residue, not fixed: two markers in the 84 agendas carry scanning damage in front (`ONSENT ITEM`, and a run of punctuation before `CONSENT`), which leaves a few characters on the body before. Record the count in Surprises & Discoveries if seen; do not write a rule for it.

### M2. The vote's own number

Scope: `src/docket/analysis/vote_resolution_extractor.py`, `src/docket/analysis/minutes_parser.py`, `src/docket/analysis/vote_matcher.py`, a new `src/docket/services/vote_numbers.py`, a new `scripts/correct_vote_resolution_numbers.py`, the deletion of `scripts/backfill_vote_resolution_numbers.py`, and tests.

In `vote_resolution_extractor.py` add two pure functions. `own_passage(text)` returns the stretch of a vote's text that is its own: find every tally (a line beginning `Ayes:`; reuse the module's tally pattern, `_truncate_at_tally` knows it); the vote's own tally is the last one in the text when the text is a stored `raw_text`; the passage runs from the end of the tally before it (the end of that tally's `Nays:` line when it has one), or from the start when there is none, to the start of the own tally. `own_number(text)` returns the number on the last line in that passage that is a heading and nothing else, `RESOLUTION NO. <n>` or `ORDINANCE NO. <n>` (case ignored, white space around allowed, the number being digits and hyphens that begin with a digit and do not end with a hyphen), or None. `cited_numbers(text)` returns every other `RESOLUTION` or `ORDINANCE` number in the own passage, last first, without duplicates. Keep `extract_resolution_number` for `scripts/spikes/lineage/link.py`, which imports it, and say in its docstring that it is the old rule and that nothing in ingest calls it.

In `minutes_parser.py`, `_build_vote` has the whole minutes text and the position of the vote; give it the passage from the end of the previous tally to this vote's tally, not the 1,500-character window, so a heading further back than the window is still found, and set `resolution_number = own_number(...)`. Remove the `res_matches[-1]` line and the fallback call. The stored `raw_text` window is not changed.

In `vote_matcher.py`, `_try_resolution_match` tries `vote["resolution_number"]` and then each of `cited_numbers(vote["raw_text"])` in order, and returns at the first number found in an item's title and description; confidence and the method label are unchanged. Check that the vote SELECTs that feed `_match_substantive` carry `raw_text`; add the column where they do not.

`src/docket/services/vote_numbers.py` holds `plan_corrections(slug)` and `apply_corrections(slug, plan)`. The plan reads every vote of the city with `source = 'minutes_text'` and `minutes_reader IS NULL`, computes `own_number(raw_text)`, and returns, for each vote whose number would change, the id, old and new value; with them it returns counts: unchanged, changed from one number to another, set to NULL, set from NULL, votes with no tally in `raw_text` (left alone), and, read from `vote_agenda_items`, the active links with `match_method = 'resolution_number'` whose vote's number changes, split into those the new tier would still find for the same item and those it would not (listed by vote id and item id). Apply is one statement, `UPDATE votes v SET resolution_number = x.new FROM (VALUES ...) AS x(id, old, new) WHERE v.id = x.id AND v.resolution_number IS NOT DISTINCT FROM x.old`, in one transaction; it prints the row count. No link is changed. The script `scripts/correct_vote_resolution_numbers.py --city birmingham` prints the plan and writes nothing; `--apply` applies it; `--out <file>` saves the listing. Delete `scripts/backfill_vote_resolution_numbers.py`: it fills NULL numbers by the old rule and would undo the correction.

Tests. In `tests/unit/test_minutes_parser.py`: a passage shaped like vote 1378's, built by the session from this description (a previous motion ending in `Ayes:` and `Nays:` lines; then a line `RESOLUTION NO. 1970-25` alone; then text that says the resolution amends `Resolution No. 970-25`; then the tally) returns `1970-25` where the present parser returns `970-25`; a vote with no heading in its own passage and a number in the previous motion returns None; a heading more than 1,500 characters before the tally is found. In `tests/unit/test_vote_resolution_extractor.py`: the three functions on those shapes; restate `test_minutes_parser_populates_resolution_number_from_raw_text`, which pins the old fallback with a synthetic `RESOLUTION R-2024-0419`, so that it pins the new rule (say in the commit what it pinned before). In the matcher's tests (`tests/unit/test_vote_matcher_v2.py`): a vote whose own number is in no item and whose cited number is in one links to that item by method `resolution_number`. In `tests/services/` or `tests/integration/` (follow where service tests that write rows live; `tests/integration/test_ingest_backfill_timestamps.py` is a model for seeding): the plan's counts on seeded votes, the apply's one statement, a second apply changing nothing, and the guard leaving a row whose number was changed by another hand since the plan was made.

### M3. The match and its dry run

Scope: a new pure module `src/docket/analysis/agenda_match.py`, a new service `src/docket/services/agenda_text.py`, a new script `scripts/match_agenda_text.py` with the sub-commands `fetch` and `dry-run`, and tests. Nothing writes to `agenda_items` in this milestone.

`agenda_match.py` holds the rules, with no database and no network. `leading_marker(title)` returns the item number, the marker text and whether it says ADDENDUM, from the start of a stored title: the marker is found within the title's first line, after at most 40 characters of anything (the clerk writes `AFTER TABLE P  ITEM 29.` and `ADDENDUM      P` tab tab `ITEM 46.`), with the full stop optional; or None. `match_rows(stored_rows, parsed_items)` takes one meeting's stored rows and the items `parse_agenda` returned and gives each row one outcome. A row with a description is a PDF row: it is matched to the parsed item whose `item_number` equals the row's, outcome `pdf_row`. A row with no description and no leading marker is `not_an_item` and is left alone. A row with a marker whose number no parsed item has is `not_in_pdf`. A row that is only a marker is `matched_number_only`, unless the marker says ADDENDUM, when it is `addendum_bare` and unmatched. Otherwise normalise (lower case, letters and digits only) the stored text after the marker and the parsed title; let `head` be the first 40 characters of the normalised parsed title (all of it when shorter); when `head` is not in the stored text the outcome is `text_differs`; when it is, the stored text from there and the parsed title must agree to the end of the shorter, else `tail_differs`; when they agree the outcome is `matched_text`, and any stored text before the point of agreement is the clerk's note (`WITHDRAWN`, `AFTER TABLE`, `[REVISED ...]`, `CORRECTION: ...`). When a parsed number occurs twice in one PDF the meeting is skipped with the reason `number twice in PDF` (the author saw none). `new_values(row, parsed, outcome)` returns what the row would hold. For a matched player row: the title is the stored title up to the point of agreement, exactly as stored (marker, line break, note), followed by the parsed title after the same cleaning ingest applies (`enrich_agenda_item(...)["clean_title"]`, falling back to the parsed title); for a bare marker, the stored marker, a line break, and that title; the description is the parsed body; `is_consent`, `sponsor` (enriched sponsor, else the parsed item's), `dollars_amount` and `topic` are what `_ingest_agenda_items` would store for the parsed item; `item_number`, `external_id`, the video time and every AI column are not in the result. For a PDF row: title, description, `is_consent`, sponsor, dollars and topic as ingest would store them for the parsed item, and nothing else. Because `analysis/` may not import `services/`, `new_values` takes the enrich function as an argument and the service passes `enrich_agenda_item`. A parsed item that no stored PDF row has, in a meeting whose rows are PDF rows, is `missing_item` (the swallowed item 52 of clip 1993): the plan lists it for insertion.

`agenda_text.py` owns the reads. `list_window(slug, since, until)` returns the archived council meetings (all-digit `external_id`, `meeting_type = 'council'`) in the window with their `agenda_url`. `fetch_agendas(meetings, cache_dir, seed_dir, delay)` downloads each agenda not already in the cache, one request at a time with `delay` seconds after every request (default and minimum 2.0), saves `<clip>.pdf`, extracts the text with `extract_text_from_pdf` and saves `<clip>.txt`; a missing `agenda_url`, an error status, or a body that does not begin `%PDF-` is recorded as `<clip>.skip` holding the reason and is not retried unless `--retry-skipped` is given; with a seed directory, a file named `agenda-<clip>.pdf` there is copied in place of a download (the spike left 84 such files in `data/lineage/agendas/` of the worktree `birmingham-matter-linking-measured`, which is why the runbook tells the operator not to delete `data/lineage/` before this step). `plan_window(slug, since, until, cache_dir)` reads the stored rows of each meeting, parses the cached text, runs `match_rows` and `new_values`, and returns the plan: per meeting, the rows that would change with old and new values, the rows unmatched with their outcome, the items to insert, and the meeting's status (planned, skipped with reason: no agenda, fetch failed, no marker found in the text, unmatched share above 25%, number twice in PDF). It returns the totals: meetings planned and skipped by reason; rows by outcome; rows that would change by year; rows whose `sponsor`, `dollars_amount`, `topic` or `is_consent` would change; the hearing reading of old title against new title for every changed row (`read_hearing`): newly read, date newly found, no longer read, same; groups of player rows matched to the same PDF item in one meeting and the rows a merge would retire; rows changed in meetings dated 2025-01-01 or later (the AI re-run's count) and before (2024's debt count), with their present `processing_status`; the bytes of description to be added; and the unmatched share, which is `not_in_pdf + addendum_bare + text_differs + tail_differs` over all rows with a leading marker and no description. When that share is above 5% the plan's `stop` is true.

`scripts/match_agenda_text.py` has `fetch --city birmingham --since 2024-01-01 --until 2026-12-31 [--cache data/archived_agendas/text-backfill] [--seed DIR] [--delay 2.0] [--retry-skipped]`, which prints one line per meeting and a total of fetched, seeded, cached and skipped, and `dry-run` with the same window and cache and `--out FILE`, which prints the totals, writes the whole plan (every old and new value, every unmatched row with its stored title and the PDF title it was compared with) to the file as JSON lines, and exits 0, or 4 with the line `STOP: unmatched share <x>% is above 5%` when the stop is true. `data/archived_agendas/` is already ignored by `.gitignore`. The script opens no transaction that writes; pin that with a test that runs the dry run and compares a checksum of `agenda_items` before and after.

Tests: unit tests of `agenda_match.py` for every outcome, with rows and items the test builds in the stored shapes described in Context (a marker line, a line break, then text cut at 255 characters; a bare `(ph)` tab tab `ITEM 2.`; a note on the marker line; `AFTER TABLE P  ITEM 29.`; an addendum bare marker; a PDF row; a swallowed item); the title of a matched row begins with exactly the stored bytes up to the point of agreement; `is_withdrawn_or_deferred` from `src/docket/ai/wave0.py` gives the same answer on the new title as on the old for a row with a `WITHDRAWN` note. Service tests on a seeded database with cache files the test writes: the totals, the 25% skip, the 5% stop and exit code 4, the fetch's skip file and its pause (patch `time.sleep` and `requests.get`; no real request), and the seed copy.

### M4. The write

Scope: `apply` and `requeue` in `src/docket/services/agenda_text.py` and `scripts/match_agenda_text.py`, and tests.

`apply_window(plan, applied_path)` refuses when the plan's `stop` is true and when `pg_database_size(current_database())` is above 800 MB, printing the size in both cases. It then works meeting by meeting, newest first, one transaction per meeting. For a meeting it runs one statement, `UPDATE agenda_items a SET title = x.title, description = x.description, is_consent = x.is_consent, sponsor = x.sponsor, dollars_amount = x.dollars_amount, topic = x.topic FROM (VALUES ...) AS x(id, old_title, title, description, ...) WHERE a.id = x.id AND a.meeting_id = %s AND a.title = x.old_title AND a.description IS NOT DISTINCT FROM x.old_description`: the last two conditions are the guard, so a row another hand changed since the plan was read is left alone and counted, and a second apply of the same plan changes nothing. It then inserts each `missing_item` with `external_id` `agenda-<clip>-<number>`, the printed number as `item_number`, no video time, and the same columns ingest writes, `ON CONFLICT (meeting_id, external_id) DO NOTHING`; such a row is new, so the item pipeline takes it as it takes any new item, and `_backfill_video_timestamps` gives it a time on the next ingest run if a point names its number. The service does not touch `processing_status`, the AI columns, `item_number`, `external_id` or the video time of any existing row. After each meeting it appends one line to `applied_path` (JSON: meeting id, date, the ids updated, the ids inserted, the rows the guard refused) and prints one line; at the end it prints the totals and the database size before and after. A fault in one meeting rolls that meeting back, is printed, and the run goes on to the next; the exit status is 1 when any meeting faulted.

`requeue(applied_path, since, meeting_date)` runs, for the one meeting dated `meeting_date` (which must be on or after `since`, default 2025-01-01), one statement: `UPDATE agenda_items SET processing_status = 'pending', ai_rewrite_version = NULL WHERE id = ANY(%s) AND meeting_id = %s AND processing_status <> 'pending'`, with the ids the applied file lists as updated for that meeting, and prints the count. `requeue --list` prints, newest first, each applied meeting on or after `since` with its count and whether its rows are already re-run (a row counts as re-run when `ai_rewrite_version IS NOT NULL` and `updated_at` or the AI timestamp the table carries is later than the applied line; the session reads the table for the right column and records its choice), and the total. Rows before `since` are never queued by this command; `--list --before-since` prints their count, which is 2024's debt figure.

The script gains `apply --city birmingham --since 2024-01-01 --until 2026-12-31 --cache ... --applied FILE` (it recomputes the plan from the cache and the database, so it applies what the database holds now, and prints the same totals as the dry run before writing) and `requeue --applied FILE (--list | --meeting-date YYYY-MM-DD) [--since 2025-01-01]`. Both require `--yes` to write; without it they print what they would do.

Tests on a seeded database: after apply, ids, `external_id`, `item_number`, video time, `processing_status`, headline and summary of every row are as before and title and description are the planned ones; a seeded vote link, transcript segment and hearing link on a changed row are still there; `search_vector @@ plainto_tsquery('english', <a word only the new description holds>)` is true for a changed row, which pins that the trigger fires on the bulk statement; the guard leaves a changed row alone and counts it; a second apply updates 0 rows; a swallowed item is inserted once; a fault in one meeting leaves the others applied; the 800 MB refusal (patch the size read); `requeue` sets both columns on the listed rows of one meeting only, refuses a date before `since`, and the claim statement of `src/docket/ai/worker.py` (`claim_items_v3_sql`) then takes them.

### M5. A clip that was never an upcoming row

Scope: `src/docket/adapters/granicus.py`, `src/docket/services/ingest.py` only if the adapter's contract needs it, and `tests/unit/test_granicus_adapter.py`.

In `fetch_agenda_items`, for a clip (all-digit external id), read the player page's index points as today; then, when the meeting has an `agenda_url`, download and parse the agenda PDF by the code `_fetch_agenda_items_from_pdf` uses (factor the download and parse into one helper so the pause after the request, the `%PDF-` check and the logging are the same for both callers). When the PDF gives at least one item, return the PDF's items: each with the printed number, title, body and consent flag from the parser, and, from the first index point whose label names its number (`leading_marker` from `agenda_match.py`, the same reading the backfill uses), the video time and the chapter id as `external_id`; when that point's label carries a clerk's note between the marker and the text, or is a marker with a note, the item's title is the marker and note followed by a line break and the PDF title, so a withdrawal the clerk marked on the video is still read by Wave 0; an item no point names gets `external_id` `agenda-<clip>-<number>` and no time. Index points that name no item number (`ROLL CALL`, `ADJOURNMENT`) are not returned for such a meeting, as they are not for a meeting that came through the upcoming path. When there is no `agenda_url`, the fetch fails, the body is not a PDF, or the parser finds no item, return the player rows exactly as today and log which reason applied. A second point for a number already taken is ignored, so this path makes no duplicate rows. The adapter makes one more request per newly archived clip that was never an upcoming row, followed by the adapter's delay.

Tests in `tests/unit/test_granicus_adapter.py`, with the HTTP calls patched as the file's existing tests patch them: a clip with a player page and a PDF yields PDF text with the points' times and chapter ids; a point with `WITHDRAWN` keeps the note at the start of the title; an item no point names has no time and the `agenda-` id; two points for one number yield one item with the first point's time; each fallback returns today's rows; an `event-` meeting behaves as before; the pause follows the PDF request whatever came back. The existing 43 tests of the file still pass; where one pins that a clip's items are the player's labels for a meeting with an `agenda_url`, restate it and say so in the commit.

### M6. One row for one item, and the redirect

Scope: a new migration `src/docket/migrations/052_agenda_item_redirects.py` (take the next free number on `origin/main` if 052 is spent) with its test in the shape of `tests/integration/test_051_migration.py`; a new service `src/docket/services/item_merge.py`; one function in `src/docket/services/hearings.py`; the route in `src/docket/web/public.py`; a new script `scripts/merge_duplicate_items.py`; tests.

The migration creates `agenda_item_redirects` with `retired_id INTEGER PRIMARY KEY` (no foreign key: the row it names is gone), `survivor_id INTEGER NOT NULL REFERENCES agenda_items(id) ON DELETE CASCADE`, `retired_row JSONB NOT NULL` (the whole retired row as it was, without `search_vector`), `kept_back JSONB NOT NULL` (every dependent row that could not be moved because the survivor already had its like), and `created_at`. Additive; the down drops the table.

`find_groups(slug, since, until)` is the stated query: among items of archived council meetings of the city in the window, group by meeting and by the number in the title's leading marker (`leading_marker`), keep groups of two or more, and within a group put together the rows whose descriptions are both present and equal, or both absent with the same normalised text after the marker and note; rows of one number that do not agree are reported as `same number, different text` and never merged. It returns each group with its survivor by the rule of the Decision Log (the only withdrawn row; else the earliest video time; else the lowest id).

`merge_group(survivor_id, retired_ids)` is one transaction. For each retired row, in this order: save the row; move `vote_agenda_items` to the survivor, except where the survivor already has a link to the same vote, when the link kept on the survivor is the manual one, else the active one, else the one with the higher confidence, and the other is saved in `kept_back`; move `agenda_item_badges` whose slug the survivor lacks and save the rest; repoint `agenda_item_badges_audit`, `processing_status_audit`, `transcript_segments` and `minutes_discrepancies`; move `ai_batch_items` unless the survivor is in the same batch; move the search card when the survivor has none, else save it; move the hearing link when the survivor has none, else save it, and delete a hearing left with no item, through a new function in `services/hearings.py`, which owns those tables; repoint `coverage_subject_links` rows of type `agenda_item` (delete and save one that would collide with the survivor's) and replace the id in `meeting_events.agenda_item_refs`; repoint any earlier redirect that named the retired row as its survivor; insert the redirect; delete the retired row; and touch the survivor (`UPDATE agenda_items SET title = title WHERE id = %s`) so its search vector takes a moved card. The survivor's own title, text, status, AI lines, video time and chapter id are not changed. Each statement names its ids.

`get_redirect(item_id)` returns the survivor id or None. In `item_detail`, when no item is found, ask `item_merge.get_redirect(item_id)`; when it returns a survivor whose meeting belongs to the city of the slug and is not hidden, answer `redirect(url_for("public.item_detail", slug=slug, item_id=survivor_id), code=301)`; otherwise 404 as today. The sitemap needs no change: it lists rows that exist.

`scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31` prints each group (meeting date, clip, item number, the ids, the survivor and why), the rows of one number that differ, and the totals of groups and rows to retire, and writes nothing; `--apply --yes` merges group by group and prints each; `--out FILE` saves the listing.

Tests: the migration test; `find_groups` on seeded rows (a pair with equal descriptions; a three; a withdrawn row surviving; bare markers; same number with different text not merged; a committee-typed `event-` row repeating a council item not found); `merge_group` moving one of each dependent, the collision rules, the redirect row's saved values holding the retired row's `external_id` and video time, a second merge of the same group being a no-op, and a chain (A into B, then B into C leaves A pointing at C); the route answering 301 with the survivor's address for a retired id, 404 for an unknown id, and 404 when the survivor is in another city; `list_items` of `services/sitemap.py` not returning the retired id.

### M7. The record of what is now true

Scope: documents only. Nothing in this milestone runs against production, moves this plan to `plans/completed/`, or writes the closing retrospective.

Write `docs/specs/item-text.md` (present tense, indexed in `docs/specs/index.md`): where an item's title and description come from for an upcoming meeting, for a clip that was an upcoming row, and for a clip that never was; the marker forms; where a body ends; the two shapes of stored row and what `item_number` means in each; the match rule, its outcomes and the two thresholds; what the apply writes and never writes; the merge rule, the survivor rule, the redirect table and the route; the tests that pin each. Edit `docs/specs/votes.md`: the sentence of its section "Two sources" that begins "The parser's `resolution_number` is the last `RESOLUTION` or `ORDINANCE` number" becomes the own-number rule, the matcher tier, and the note that a stored vote corrected from its window holds NULL where its heading lay outside it. Edit `docs/specs/video-links.md`, section "Where a cue point and a chapter id come from": the third way an item gets its time (M5), the `agenda-<clip>-<number>` id, and a retired row's time being kept in the redirect record. Edit `docs/specs/coming-up.md`, "What the reader does not read": cut titles are those before 2024 and the rows the backfill could not match, with the figures, and a replaced hearing changing its calendar event id. Edit `docs/specs/item-summaries.md`: the re-queue statement for changed rows and that 2024's lines are not refilled. Edit `docs/specs/crawlers.md`: a retired item address answers 301 and is not in the sitemap. Edit `docs/specs/operations.md`: one paragraph naming the three scripts and the runbook. `docs/specs/search.md` is edited only if a session changed what a search card or vector holds beyond the move in M6; say in the Decision Log that it was read and why it was or was not changed. Edit `docs/birmingham/02-ingest.md` where it says a clip's items are the player's index points. Remove the stale reference to the deleted script in `src/docket/analysis/vote_resolution_extractor.py`'s docstring if M2 left it.

Write three decision records under `docs/decisions/` in the form of `docs/decisions/DECISION_FORMAT.md`, numbered by the rule above: an archived item's text is the agenda PDF's, written onto the existing row, never by deleting and re-ingesting; rows that are one agenda item are merged, the survivor chosen by the stated rule, and a retired address redirects for good; a minutes vote's number is its own heading's and a cited number is not. Decisions `0107` and `0108` are not edited.

Write `docs/runbooks/birmingham-fix-the-record.md`, the operator's steps in order with their exact commands, as Validation and Acceptance gives them below, each with what it prints and what makes the operator stop; index it from `docs/specs/operations.md`.

Edit `docs/DEBT.md`. Add one row, with the trigger "the pull request of plan `birmingham-items-match-city-documents` merges", that names the runbook and says the row is deleted when its last step is recorded. Add a row for cut titles before 2024 (23,102 titles in 2008 to 2023, statement P1 on 2026-12-21). Add a row for 2024's AI lines written from cut text, whose count is the dry run's and is filled in by the operator's step. Add a row for the rows the backfill cannot match (addendum items the PDF lacks, clerk's amended wording, meetings with no agenda or a failed fetch such as clip 1972), whose count is the dry run's. Add a row for stored votes whose number is NULL because the heading lay outside the stored window, and for the vote links the correction's dry run lists as not found again. Rewrite `D158` and trim `D237` as Context describes, saying that the payment lands when the runbook's steps have run. Add dated notes to `D87`, `D91`, `D105`, `D106`, `D102`, `D9`, `D12` and `D131`. Close nothing the operator's steps have not yet made true. New ids follow the rule above.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-items-match-city-documents`, with that checkout's `venv/`.

At the start and end of every session:

    ./tools/verify

It prints one line per check and ends with a line of the form (observed by the author on the unchanged tree, 2026-12-21):

    verify: 86s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 86s.

To run chosen test files on a disposable database, keeping the whole output and the exit status:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_agenda_parser.py -q -p no:cacheprovider -rfE > /tmp/m1.txt 2>&1; rc=$?; tools/test-db --drop --suffix m1; echo "rc=$rc"; tail -3 /tmp/m1.txt

Use a suffix of the session's own (`m1` to `m7`) so a `./tools/verify` in the same checkout does not rebuild the database under it. On the unchanged tree the author ran that form over `tests/unit/test_agenda_parser.py`, `tests/unit/test_minutes_parser.py`, `tests/unit/test_vote_resolution_extractor.py`, `tests/unit/test_granicus_adapter.py`, `tests/unit/test_vote_matcher.py`, `tests/unit/test_vote_matcher_v2.py` and `tests/web/test_crawlers.py` together and observed `rc=0` and `157 passed, 1 warning in 29.20s`; the files hold 30, 5, 13, 43, 34, 11 and 13 test functions.

To see what a session changed against the base, compare with `origin/main` after `git fetch origin`, never with a local `main`:

    git fetch origin && git diff --stat origin/main...HEAD

To see the scripts' help without a database write (M2, M3, M4, M6):

    DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since 2024-01-01 --until 2026-12-31 --cache /tmp/empty-cache --out /tmp/plan.jsonl; rc=$?; tools/test-db --drop --suffix m3; echo "rc=$rc"

A database built from the migrations holds no meeting, so the expected output is a total of 0 meetings and `rc=0`.

## Validation and Acceptance

### Per milestone, by the session, in this worktree

M1. The test command above on `tests/unit/test_agenda_parser.py` prints `rc=0`, with more than 30 tests passed; the new tests named in M1 failed on the commit that added them, before the parser changed, and the session records that run's failing count; `./tools/verify` ends with `all 6 checks passed`.

M2. The test command on `tests/unit/test_minutes_parser.py`, `tests/unit/test_vote_resolution_extractor.py`, `tests/unit/test_vote_matcher.py`, `tests/unit/test_vote_matcher_v2.py` and the new service test file prints `rc=0`; the vote-1378 test returned `970-25` before the change (recorded) and `1970-25` after; `ls scripts/backfill_vote_resolution_numbers.py` prints that there is no such file; `venv/bin/python scripts/correct_vote_resolution_numbers.py --help` exits 0 and names `--apply`; `./tools/verify` passes.

M3. The test command on the new unit and service test files prints `rc=0`; the dry-run command of Concrete Steps prints a total of 0 meetings and `rc=0` on an empty database; the test that seeds a meeting above the threshold observes exit status 4 and the `STOP:` line; the checksum test shows `agenda_items` unchanged by a dry run; `./tools/verify` passes.

M4. The test command on the service test file prints `rc=0`, including the tests that ids and dependents are unchanged, that the search vector finds a word of the new description, that a second apply updates 0 rows, and that `requeue` makes rows the claim statement takes; `venv/bin/python scripts/match_agenda_text.py apply --help` exits 0 and names `--yes`; `./tools/verify` passes.

M5. The test command on `tests/unit/test_granicus_adapter.py` prints `rc=0` with more than 43 tests passed; the new tests failed before the adapter changed (recorded); `tests/integration/test_ingest_backfill_timestamps.py` still passes; `./tools/verify` passes.

M6. The test command on the migration test, the merge service tests and the route tests prints `rc=0`; the route test shows status 301 and a `Location` ending `/al/<slug>/items/<survivor>/` for a retired id, where the same request answered 404 before (recorded); `venv/bin/python -m docket.migrations.runner --status` against a disposable database lists the new migration as applied; `./tools/verify` passes.

M7. `ls docs/specs/item-text.md docs/runbooks/birmingham-fix-the-record.md` prints both paths; `grep -c "item-text.md" docs/specs/index.md` prints at least 1; `grep -c "is the last \`RESOLUTION\` or \`ORDINANCE\` number" docs/specs/votes.md` prints 0 (it prints 1 on the unchanged tree, observed by the author on 2026-12-21); `git diff --stat origin/main...HEAD -- docs/decisions` lists three new files and no change to the files of `0107` and `0108`; `grep -c "birmingham-fix-the-record" docs/DEBT.md` prints at least 1; `./tools/verify` passes, its sixth check included.

### After the merge, by the operator

These steps are the operator's. None is a milestone, none is run by a session, and none is evidence until the operator has run it and recorded what it printed in the runbook. They are in `docs/runbooks/birmingham-fix-the-record.md` after M7 and in the debt row whose trigger is the merge. Every command is run on the operator's laptop from a clean checkout of `main`, never on the worker, with

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)

Step 1, deploy. From a clean `main`: `scripts/deploy.sh --service docket-web` (the web service applies the new migration when it starts) and `scripts/deploy.sh --service worker`. Check `venv/bin/python -m docket.migrations.runner --status` lists the redirect migration as applied. No row is retired before this.

Step 2, counts before, read-only. Run statement P1 of `scripts/spikes/lineage/sql/production_counts.sql` and keep its output. Run `venv/bin/python scripts/backfill_hearings.py --city birmingham --since 2024-01-01 --dry-run > hearings-before.txt`. For scope item 6, run

    SELECT m.id, m.external_id, m.meeting_date, m.minutes_url
      FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND m.external_id ~ '^[0-9]+$'
       AND m.external_id::int BETWEEN 1793 AND 1962
       AND m.minutes_url IS NOT NULL
       AND NOT EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text')
     ORDER BY m.meeting_date;

and, for each row it prints (the count on 2026-12-21 says at most 4 of 77), `curl -sI "<minutes_url>" | grep -i content-type`, two seconds apart. The count of rows whose type is `text/html` is the figure; record it in the runbook and on debt row `D237`. Nothing is built.

Step 3, fetch the agendas, politely. Do not delete `data/lineage/` of the worktree `birmingham-matter-linking-measured` first; it holds 84 of the PDFs.

    venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since 2024-01-01 --until 2026-12-31 --seed /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-matter-linking-measured/data/lineage/agendas --delay 2.0

This makes at most about 164 requests to `bhamal.granicus.com`, one every two seconds or slower, about 80 of them when the seed is used. It writes only to `data/archived_agendas/text-backfill/`.

Step 4, the dry run, read-only, and the operator reads the diff.

    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since 2024-01-01 --until 2026-12-31 --out agenda-text-plan.jsonl

Read the totals: meetings planned and skipped with reasons, rows that would change by year, rows unmatched by outcome, the unmatched share, the groups a merge would retire, the hearing readings old against new, the rows of 2025 and 2026 that would change (the AI re-run's count) and of 2024 (the debt figure), and the bytes to be added. Read a sample of old and new values in the file, and every unmatched row. Stop if the command exits 4, or if the unmatched rows are not what the plan expects (addendum items, a clerk's amended wording). The author's expectation from 84 of the agendas is in Artifacts and Notes. Steps 3 and 4 write nothing to production and may be run from the branch before the merge.

Step 5, apply the text.

    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since 2024-01-01 --until 2026-12-31 --applied agenda-text-applied.jsonl --yes

It prints the same totals, one line per meeting, and the database size before and after. Keep `agenda-text-applied.jsonl`: step 9 reads it. Run statement P1 again: for 2024 to 2026 it should print the dry run's unmatched and skipped rows and no more. Open `/al/birmingham/items/254/`.

Step 6, merge. `venv/bin/python scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31 --out merge-plan.txt`, read it (the six named pairs and 58820/58821 should each be a group; rows of one number with different text are listed and left), then the same with `--apply --yes`. Check `curl -sI https://docket.pub/al/birmingham/items/<a retired id>/` prints `301` and the survivor's address.

Step 7, vote numbers. `venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --out vote-numbers.txt`, read the counts and the links listed as not found again, then `--apply`. `SELECT resolution_number FROM votes WHERE id = 1378` prints `1970-25`.

Step 8, hearings. `venv/bin/python scripts/backfill_hearings.py --city birmingham --since 2024-01-01 --dry-run > hearings-after.txt`, compare with step 2's file (hearings newly dated, newly found, replaced), then the same without `--dry-run`.

Step 9, the AI lines of 2025 and 2026, only after the operator has read the figure. Read the count: `venv/bin/python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --list`. Read the observed cost per item of the last full run:

    SELECT SUM(cost_usd) AS cost, SUM(rows_processed) AS items,
           ROUND((SUM(cost_usd) / NULLIF(SUM(rows_processed), 0))::numeric, 4) AS per_item
      FROM ai_runs WHERE stage = 'items' AND started_at >= '2026-12-19' AND started_at < '2026-12-21';

Count times `per_item` is the estimate; full descriptions are longer than cut titles, so expect more. If the operator authorises it, then for each meeting the list prints, newest first: `venv/bin/python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --meeting-date <date> --yes`, and at once `venv/bin/python -m docket.ai.cli --items --limit <the count it printed>` (the limit is capped at 200 a run; `AI_DAILY_BUDGET_USD` stops a run above the day's budget). Record in the runbook the count for 2024 printed by `--list --before-since`; it goes on the debt row for 2024's lines.

Step 10, record. Write every figure into the runbook, fill the counts on the debt rows M7 added, rewrite `D158` and `D237` to what is now paid, and delete the row whose trigger was the merge.

## Idempotence and Recovery

Every script writes nothing unless told to (`--apply`, `--yes`), and every write is guarded so a second run changes nothing: the text apply compares the stored title and description with the ones the plan read; the vote correction compares the stored number; the merge finds no group once it has merged it; the migration is additive and `CREATE TABLE IF NOT EXISTS`. The fetch keeps what it has fetched and does not ask the city twice for one file.

The text apply can be undone from its own record: the dry run's file holds every old title and description, sponsor, amount, topic and consent flag beside the new ones, so the old values can be written back with the same statement and the columns swapped; keep `agenda-text-plan.jsonl` and `agenda-text-applied.jsonl` until the work is accepted. The vote correction's listing holds old and new numbers. A merge is not undone by a command, but the redirect row holds the whole retired row and every dependent that was not moved, so a row can be restored by hand; that is why the merge prints its plan first and the operator reads it. A row left `pending` by a re-queue whose AI run did not happen is taken by the worker's own AI run or by running the CLI line again.

A session that cannot finish its milestone splits it in place in Progress by adding a new unticked line for the remainder, without rewording any existing line, records the split in the Decision Log, and stops. A session's disposable databases are dropped with `tools/test-db --drop --suffix <its suffix>`.

## Artifacts and Notes

Everything in this section was observed by the plan's author on 2026-12-21 with scratch scripts that are not committed, on files that are not in this worktree: the spike's export of Birmingham's 2025 and 2026 rows and 84 agenda PDFs under `data/lineage/` of the worktree `birmingham-matter-linking-measured`, with the PDFs turned to text by `extract_text_from_pdf` (173 seconds for 84 files). They are the author's figures for the sample, not production's; the operator's dry run reproduces them on all of it.

Marker forms on 4,640 marker lines of the 84 agendas: `CONSENT` 3,428; `CONSENT(ph)` 781; `P` 144; `CONSENT (ph)` 105; no prefix 89; `(ph)` 43; `P(ph)` 33; `P (ph)` 14; two with scanning damage; one marker with no full stop (`CONSENT ITEM 28`, clip 1994). Every marker was alone on its line. No marker with a space before the stop and none with ADDENDUM occurs in these 84; the stored rows show both (`ADDENDUM` on 40 stored titles), so M1's tests for them are built from the forms, not from a file.

Present parser against the candidate of M1 on the 84 texts: 4,639 items against 4,640; 448 bodies change and every change is the loss of a tail: a prefix `P` 121, `CONSENT (ph)` 104, `(ph)` 26, `P (ph)` 12, `P(ph)` 12, a section heading 87, the closing headings 54, the closing note 31, the swallowed item once; 105 items become consent items; 172 present bodies hold a heading or closing phrase and 0 candidate bodies do. On the 31 committed layout texts under `docs/research/2026-12-20-item-lineage/sources/`: 1,891 items against 1,892, consent 1,708 against 1,769; for `agenda-1994.txt`, 64 against 65 and consent 59 against 60.

The text shape, from clip 1931 (line breaks shown as they are):

    Committee) (Recommended by the Z.A.C. and the Planning and Zoning
    Committee)**
    CONSENT (ph) ITEM 2.
    A Resolution authorizing the abatement and removal of the following

    ID Number 012900173028005000
    INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS
    Agenda – December 2, 2025 8
    CONSENT ITEM 19.
    An Ordinance “TO FURTHER AMEND THE NEIGHBORHOOD

    (Submitted by the Mayor) (Recommended by the Director of Finance)**
    OLD AND NEW BUSINESS
    PRESENTATIONS
    REQUEST FROM THE PUBLIC
    ADJOURNMENT

Stored titles of archived council rows with no description (4,636 rows): 3,723 begin with a marker in the strict form (3,350 a marker line, a line break, then text; 305 a bare marker; 54 with a clerk's note on the marker line; 14 with text on the marker line), 3 more begin with words before the marker (`AFTER TABLE P  ITEM 29.`, `ADDENDUM      P` tab tab `ITEM 46.`, `After Reconsideration Item 19`), and the rest have no marker.

The match of M3 on the stored rows of the 84 meetings: 4,255 marker rows; matched on text 3,830; matched with a clerk's note before the text 56; matched by number only 307 (this count was taken before the rule that leaves a bare ADDENDUM marker unmatched, so the dry run's figure will be a little lower); number not in the PDF 49; text differs 6; tail differs 7; unmatched 62, which is 1.46%. By year of the sample: 2024, 10 meetings, 543 marker rows, 530 matched; 2025, 49 meetings, 2,609 marker rows, 2,566 matched; 2026, 25 meetings, 1,103 marker rows, 1,097 matched, and 437 rows that already had a description. The worst meeting was clip 1854 with 9 of 62. 1,024 rows had no marker. Among matched rows, 69 groups of 157 rows were matched to one PDF item in one meeting (52 groups in 2025, 13 in 2026, 4 in the 2024 sample), so a merge would retire 88 rows of the sample. Present status of the marker rows of 2025 and 2026 in the export: `completed` 3,395, `data_quality_skipped` 311, `withdrawn` 14, `cross_stage_conflict` 6.

The own-number rule of M2 on the 722 minutes votes of the export, 384 of them numbered: 287 keep their number; 26 change (1378 from `970-25` to `1970-25`; 1339 from `19-9` to `2353-25`; 1520 from `285-` to `1155-25`); 70 become NULL (47 held a number from before the previous tally, 23 a number cited in their own passage); 1 has no tally in its text; none gains a number. Tallies per stored text: two in 340, one in 339, three in 31, none in 12. Active links by method in the export: `consent_block_named` 2,088; `consent_enumerated` 1,754; `consent_block_default` 1,478; `structured_fact` 243; `text_similarity` 142; `resolution_number` 27; `item_number` 10. Of the 27, the tier of M2 finds the same item for 22 and no item for 5.

## Interfaces and Dependencies

No new library. pdfplumber (through `extract_text_from_pdf`), `requests`, psycopg2 and Flask are already in use.

At the end of M1, in `src/docket/analysis/agenda_parser.py`: `parse_agenda(text: str) -> list[ParsedAgendaItem]` with its present fields (`item_number`, `title`, `body`, `sponsor`, `is_consent`) and the behaviour of M1.

At the end of M2, in `src/docket/analysis/vote_resolution_extractor.py`: `own_passage(text: str | None) -> str`, `own_number(text: str | None) -> str | None`, `cited_numbers(text: str | None) -> list[str]`, and `extract_resolution_number` unchanged. In `src/docket/services/vote_numbers.py`: `plan_corrections(slug: str) -> dict` and `apply_corrections(slug: str, plan: dict) -> int`.

At the end of M3, in `src/docket/analysis/agenda_match.py`: `leading_marker(title: str | None)` returning None or an object with `number: str`, `marker: str`, `is_addendum: bool`, `end: int` (the offset in the title where the marker ends); `match_rows(stored_rows, parsed_items)` returning one outcome per stored row and the missing items; `new_values(row, parsed, outcome, enrich)` returning a dict of the columns to write. Outcomes are the strings `pdf_row`, `not_an_item`, `not_in_pdf`, `addendum_bare`, `matched_number_only`, `matched_text`, `text_differs`, `tail_differs`. In `src/docket/services/agenda_text.py`: `list_window`, `fetch_agendas`, `plan_window`; the constants `UNMATCHED_STOP_SHARE = 0.05` and `MEETING_SKIP_SHARE = 0.25`.

At the end of M4, in `src/docket/services/agenda_text.py`: `apply_window(plan, applied_path)` and `requeue(applied_path, since, meeting_date)`, and `MAX_DATABASE_BYTES_TO_START = 800 * 1024 * 1024`.

At the end of M5, `GranicusAdapter.fetch_agenda_items(meeting)` returns PDF-text items with player times for a clip with a readable agenda PDF and today's rows otherwise; the `RawAgendaItem` type is unchanged.

At the end of M6: table `agenda_item_redirects`; in `src/docket/services/item_merge.py`, `find_groups(slug, since, until)`, `merge_group(survivor_id: int, retired_ids: list[int])`, `get_redirect(item_id: int) -> int | None`; the route `public.item_detail` answering 301 for a retired id.

Layer rules that bind these: `analysis/` imports nothing from `services/`; `web/` executes no SQL; services own transactions; scripts call services.

---

Revision note, 2026-12-21, plan author: first version, authored by `/cycle-plan` from the operator's goal, the operator's three answers of 2026-12-21, and a scope brief. The brief's out-of-scope items are what this plan deliberately leaves out: linking items across meetings and any matters table or timeline; the `held_over` vote result; a reader for HTML minutes (only the count is taken) and a reader of the minutes appendix; cut titles before 2024 (23,102, recorded as debt); 2024's AI headlines and summaries (recorded as debt with the dry run's count); addendum items the agenda PDF does not hold and meetings with no agenda or a failed fetch (they stay cut and are counted); video markers that are not agenda items (left as stored); reading withdrawn-family markers beyond keeping the clerk's note at the start of the title (`D13`); committee documents and the committee-typed leftover rows of `D137`; any other city; the `D91` identifier check and a rebuild of search cards; a manual vote-link correction screen (`D26`) and a wholesale rematch of votes; filing the issues `D237` asks for and deleting `data/lineage/`. The plan also leaves out, by the author's own decision recorded in the Decision Log, a change to `item_number` on player rows and the committed check runner of `D131`.
