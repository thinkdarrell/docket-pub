# Item text, 2008 to 2023: research for plan `birmingham-item-text-2008-2023`

Research saved as plan input. Not current behaviour; the specs under `docs/specs/` own that.

What is here:

- `operator-approved-outline.md`: the outline the operator approved on 2026-12-30 (revision 3), from which the plan was written.
- `m0-figures.txt`: the figures of the read-only audit below, written by `m0-scripts/run.sh`. Counts, clip ids and row ids only.
- `m2-figures.txt`: the codes, the two shares, the agenda-file flags and the consent flips of the eight local-copy years, written by `m2-scripts/run.sh`. Counts and clip ids only.
- `m2-scripts/`: `run.sh` runs the command itself on 2009 and 2014 (the second copy, read-only) and `figures.py` over the plan saved before each year's apply and the cached texts; a second run writes the same bytes.
- `m3-figures.txt`: the number-only guard on the eight local-copy years, before and after (the `version_mismatch` meetings, the rows withheld and their share, the meetings with one shifted row, the offsets), and the count of read rows the number-only measurement can use, written by `m3-scripts/run.sh`. Counts, dates, clip ids, row ids and item numbers only.
- `m3-scripts/`: `run.sh` runs the command itself on 2009 and 2014 (the second copy, read-only), `figures.py` over the plan saved before each year's apply and the cached texts, and `usable_rows.py` over the existing blind readings; a second run writes the same bytes.
- `m3b-figures.txt`: the guard on the eight local-copy years once it counts different stored numbers and not rows, beside what M3's rule gave, written by `m3b-scripts/run.sh`. Counts, dates, clip ids, row ids and item numbers only.
- `m3b-scripts/`: `run.sh` runs the command itself on 2009 and 2014 (the second copy, read-only) and `figures.py`, M3's script with the count of numbers, over the plan saved before each year's apply and the cached texts; a second run writes the same bytes. `m3-scripts/figures.py` names a constant M3b renamed and runs as it did only at M3's commits.
- `m0-scripts/`: the programs behind the figures. `run.sh` runs them all from the worktree root and writes `m0-figures.txt`; a second run writes the same bytes. `consent_votes.py`, `section_figures.py`, `plan_figures.py` and `copy_counts.sql` read the two local copies and their run directories. `waiting_votes_listing.py` is for the directing session to run read-only on production (section 6).
- `m7-figures.txt` and `m7-scripts/record_figures.py`: the figures of the operator's apply of 2026-12-31, read from the saved outputs under `/home/thinkdarrell/docket-pub-runs/item-text/out/apply` and held to the table of `docs/runbooks/birmingham-item-text-2008-2023.md`; the script opens no database and writes no file, and a second run prints the same bytes while those outputs stand. Counts, years, clips, times and sizes only. The runbook's Record is written from it.

## M0: the read-only audit (2026-12-30)

Made by the M0 session from the code at commit `d4b40680`, from the two local copies (`docket_pilot_votes`: 2010, 2016, 2022; `docket_pilot_fixes`: 2009, 2013, 2014, 2018, 2021), read with `default_transaction_read_only=on`, and from three outputs the directing session saved from production. The session opened no production connection. Nothing of 2009 or 2014 was printed or read by eye; their figures are counts made by program.

Two findings change what the plan and the outline say, and are stated first.

**The consent path links nothing after the text apply.** On the eight local-copy years, of 2,738 waiting votes 14 are consent-agenda votes, and the text apply gives none of their meetings a row the consent path can link to. Twelve of the fourteen wait because their meeting holds no agenda item at all. They would be linked (442 links) only if `--insert-empty` gave those meetings items, which this plan does not do by default. Section 6.

**The count of AI rows that go stale is not 2,846.** On the copies the eight years alone hold 16,220 rows with a `headline`, and the saved plans change 15,552 rows whose status is `completed`. The outline's "2,846 of 49,639" cannot be the rows with AI lines; what it counted is not established. The cost per item stands; the total does not. Section 4.

### 1. The worker's tasks that read `agenda_items` of a meeting before 2024

The registry is `TASKS` in `src/docket/worker/tasks.py` (line 605). "The apply" below is the text apply of this plan: one `UPDATE` per meeting of `title`, `description`, `is_consent`, `sponsor`, `dollars_amount`, `topic` (`_APPLY_SQL`, `src/docket/services/agenda_text.py` line 454), and no insert by default.

| Task | What it reads of an old item | What new text does to it |
|---|---|---|
| `vote_matching` (`_do_vote_matching`, line 194, `match_all_unmatched`) | Visits every meeting with a waiting vote, of any year. `_match_substantive` reads `title` and `description` (the resolution-number tier, `_try_resolution_match`, `src/docket/analysis/vote_matcher.py` line 522); `_match_consent_block` reads `is_consent`, `title`, `item_number` (line 418); the timestamp rule reads the video time and whether the row is a heading (line 265). | The resolution-number tier finds numbers in the new descriptions: this is what M1 pauses. The consent path: section 6, nothing on eight years. The timestamp rule: unchanged; the apply never gives a heading a description (`new_values` writes only matched and PDF rows, `src/docket/analysis/agenda_match.py` line 389), and the copies hold no video vote before 2024 (`m0-figures.txt`, section 5 D). The re-parse (`strict_reparse_meeting`) runs only for a meeting with minutes adopted and a provisional link: none on the eight years (section 5 C). |
| `ingest_all`, `ingest_afternoon` (`_do_ingest_all`, line 68; `ingest_municipality`, `src/docket/services/ingest.py` line 100) | Stage 3: a stored meeting's items are not fetched again; `_backfill_video_timestamps` counts rows with no video time (line 556) and reads `item_number`, `external_id`, the video time. Stage 3c: the hearing reader, meetings of the last 120 days only (`RECENT_DAYS`, `src/docket/services/hearings.py` lines 46 and 334). Stage 5: `sweep_adoptions` reads the `title` of every item of every meeting of the city that has a passed vote, every year (`src/docket/services/minutes_adoption.py` lines 197 to 213). | Items: nothing; ingest inserts `ON CONFLICT (meeting_id, external_id) DO NOTHING` (line 1000) and writes no text on a stored row. Hearings: an old item is never read by the daily step (section 5). The adoption sweep: a title that newly opens with "Approval of ... minutes" would set `minutes_adopted_at` on the meetings it names and send them through the matcher (the end of `sweep_adoptions`, `minutes_adoption.py` line 307). The pattern is anchored at the start of the title (`src/docket/analysis/minutes_approval.py` lines 22 to 28) and a matched row keeps its marker in front; the eight saved plans hold 0 changed rows whose title is read that way before or after (`m0-figures.txt`, section 4). |
| `ai_items` (`_do_ai_items`, line 122) | Claims rows with `processing_status = 'pending'`, newest meeting first, 200 a run (`claim_items_v3_sql`, `src/docket/ai/worker.py` line 70). | Nothing. The apply does not touch `processing_status`, so no changed row is claimed and its AI lines stay as they were, written from the cut title, until `requeue` (section 4). |
| `ai_meetings` (`_do_ai_meetings`, line 130) | Claims a meeting that has items, none in flight, and no current summary marker (`meetings_pending_v3_where`, `src/docket/ai/worker.py` line 124); reads its items' text when it runs. | Nothing: no column of the claim changes. A meeting that is claimed for another reason is summarised from the new text. |
| `process_badges` (`_do_process_badges`, line 222) | Items whose `ai_generated_at` is within 36 hours. | Nothing until a row is re-run by the item pipeline. |
| `recast_post_meeting_ai` (line 137) | Rows with `ai_rewrite_voice = 'upcoming'`. | Nothing; the apply does not write that column. |
| `briefing_facts` (line 481) | The label of items linked to split votes of the last 180 days (`SPLIT_WINDOW_DAYS`, `src/docket/services/briefing.py` line 42). | Nothing before 2024. |
| `transcript_pipeline` (line 464) | Rows with a video time, to assign transcript segments (`src/docket/ai/transcripts/pipeline.py` line 112); item text when a transcript of the meeting is processed. | Nothing unless a transcript of an old meeting is processed, which then reads the new text. |
| `repair_empty_agendas` (line 218) | Whether a meeting of the last 18 months has any item (`src/docket/services/maintenance.py` line 37). | Nothing before 2024. |
| `non_meetings`, `youtube_ingest` | Whether a meeting has any item (`src/docket/services/non_meetings.py` line 101, `src/docket/services/youtube_meetings.py` lines 345 and 380). | Nothing: the apply inserts no item. |

Not tasks, and they act on every row the apply writes:

- The search trigger. `agenda_items_search_trigger` is `BEFORE INSERT OR UPDATE ... FOR EACH ROW` (`src/docket/migrations/013_impact_first_refactor.py` lines 93 to 96) and its function rebuilds `search_vector` from `title` (weight A) and `description` (weight B) among others (`src/docket/migrations/041_search_cards.py` lines 84 to 109). Every updated row is re-indexed in the apply's own statement; the old items become findable by the agenda's words. That is part of the size the apply adds.
- The video link of an item. `is_consent` decides it: the meeting's consent block is built from the rows with `is_consent` and a video time (`src/docket/services/video_links.py` lines 506 to 516), and a consent item inside the block is linked to the block's start (`item_moment`, lines 309 to 326). A row whose `is_consent` flips gets another link, and the block's ends can move. The eight saved plans flip 81 rows: 23 to true, 58 to false, 40 of them in 2021 (`m0-figures.txt`, section 4).
- The hearing reader by hand. `scripts/backfill_hearings.py --since` reads every title from a date on; the eight saved plans hold 272 rows whose new title newly reads as setting a hearing, none whose date changes (`m0-figures.txt`, section 4, `hearings`). Section 5 says why none can surface.

### 2. The readers of an item with no video time (`D288`)

The row in question is what `--insert-empty` inserts: an item of an archived meeting with `external_id` `agenda-<clip>-<number>`, `video_timestamp_seconds` NULL, the agenda's own item number, and no `processing_status` given (`_insert_entry` and `_INSERT_SQL`, `src/docket/services/agenda_text.py` lines 239 and 473), so the column's default, `pending` (`src/docket/migrations/013_impact_first_refactor.py` line 47). The copies hold 693 such rows in 14 meetings, all `pending`; the saved plans of 2009 and 2014 would add 340 in 6 meetings (`m0-figures.txt`, sections 4 and 5 B). This plan does not insert them by default (open question 2); this section is the trace the follow-on pass needs.

- The meeting page (`meeting_detail`, `src/docket/web/public.py` line 239). `query.list_agenda_items` (`src/docket/services/query.py` line 206) orders by the leading integer of `item_number`, then `item_number` (lines 344 to 351); the row shows in agenda order. `video_links.item_links` (`src/docket/services/video_links.py` line 550) gives every item of a meeting with a video a link; an item with no moment gets the plain link to the recording, not timed. A meeting given all its rows this way has no consent block, since the block needs rows with a video time.
- The item page (`item_detail`, `src/docket/web/public.py` line 426): the same link rule. The row is a new public page, and a new address in the sitemap (`src/docket/services/sitemap.py` lines 36 and 92: every item of a meeting that is not hidden).
- Search: the trigger indexes the row on insert (section 1); search filters on the city being active and the meeting not hidden and on nothing of the item (`src/docket/services/query.py` lines 1363 to 1369).
- The item AI pipeline (`src/docket/ai/worker.py`). The row is `pending`, so `ai_items` claims it, newest meeting first, at most 200 a run at 07:00, under the daily budget of 10 dollars (`AI_DAILY_BUDGET_USD`, `src/docket/config.py` line 46). At the measured 0.0095 dollars an item (section 4) the 1,033 rows of the eight years would cost about 9.81 dollars. A meeting with no item is never claimed for a summary (`worker.py` line 135); once it has items and none is in flight, `ai_meetings` claims it once. The cost of a meeting summary was not measured.
- Daily ingest (`_ingest_agenda_items`, `src/docket/services/ingest.py` line 925). The meeting is marked scraped, so its items are not fetched again and no stored text is rewritten. But `_backfill_video_timestamps` asks first whether any numbered row lacks a video time (lines 556 to 567), which is now true for good, so the meeting's Granicus player page is requested on every ingest run, twice a day for Birmingham (`D102`). If a point of that page names `ITEM N` for the row's number, the row's video time is filled and its `external_id` may become the chapter id (the one `UPDATE`, lines 683 to 686). The copies hold such rows in 14 meetings and the plans of 2009 and 2014 would add 6, so the eight years would add 20 meetings and 40 requests a day, for as long as no point names the rows.
- The hearing reader: the daily step reads meetings of the last 120 days only; an inserted row before 2024 is never read by it.
- The vote matcher: the inserted rows are candidates of every path. The consent path would link 12 waiting votes with 442 links on the eight years (section 6). The resolution-number tier reads their titles and descriptions unless M1's pause is in place. In an adopted meeting the new provisional links bring the re-parse, which downloads the minutes PDF from the city (`src/docket/analysis/vote_matcher.py` lines 955 to 963 and 787 to 788): 7 of the 10 meetings.
- The adoption sweep reads the inserted titles; of the 679 items the second copy's plans would give whole meetings, 0 read as approving minutes.
- The transcript pipeline assigns segments by video time and passes a row with none (`src/docket/ai/transcripts/pipeline.py` line 112).

### 3. What the agenda parser yields as a section

`item_sections` (`src/docket/analysis/agenda_parser.py` line 179) gives an item the last line before its marker that is exactly one of five fixed headings (`_SECTION_HEADINGS`, line 89), or none. It cannot give a page artefact: only a whole line equal to a listed heading counts. Figures by `m0-scripts/section_figures.py` over the cached agenda texts (`m0-figures.txt`, section 1):

| Year | Items | With a section | Share | With none |
|---|---|---|---|---|
| 2009 | 2,273 | 2,272 | 99.96% | 1 |
| 2010 | 2,103 | 2,102 | 99.95% | 1 |
| 2013 | 2,640 | 2,638 | 99.92% | 2 |
| 2014 | 2,805 | 2,804 | 99.96% | 1 |
| 2016 | 3,363 | 3,361 | 99.94% | 2 |
| 2018 | 3,039 | 3,038 | 99.97% | 1 |
| 2021 | 2,507 | 2,395 | 95.53% | 112 |
| 2022 | 2,329 | 2,328 | 99.96% | 1 |
| All | 21,059 | 20,938 | 99.43% | 121 |

The outline's test (at least 95% of items get a section label that is a heading the agenda prints) is met in every year and overall. So by the outline, filling `section` is put to the operator (open question 5).

What the operator should know before ruling. The label is almost always one of two: `INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS` (15,454 items) or `CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE` (5,312); `COMMUNICATIONS FROM THE CITY CLERK` labels 112, and `CONSIDERATION OF CONSENT AGENDA` labels 60, those 60 all in 2013. The consent agenda is not a section: its heading stands in the order of business before the first item, and consent items are spread under both main headings (in 2010, 1,145 of 1,597 first-reading items and 341 of 503 final-passage items carry a CONSENT marker). One agenda of 2010 (clip 470) was checked by printing its headings and markers in order, and the labels follow the agenda's own order. 2021's 112 items with none are in two files where no item gets a section. A heading the parser does not list (`COMMUNICATIONS FROM THE MAYOR`, `COMMUNICATIONS FROM THE DEPUTY CITY CLERK`, a misspelt `COMMUNICATION FROM THE CITY CLERK`) leaves the items under it with the heading before; the check for such lines found at most 7 items a year (0.30%), most of them lot names inside an item's body and not headings.

### 4. 2023 by source, and the cost of re-running the AI rows

From the directing session's saved outputs; the session ran nothing on production.

2023, from `/home/thinkdarrell/docket-pub-runs/item-text/out/p1-2023-meetings-by-source.txt`: 27 council meetings that are Granicus clips, 24 of them with an agenda link; 24 council meetings from YouTube (`yt-` rows) and 107 committee meetings from YouTube, none with an agenda link. The agenda-text command takes council meetings whose id is all digits (`_window`), so 2023 is 27 meetings for this plan, 24 of which have an agenda to fetch; the 24 YouTube council meetings are outside it.

The cost per item, from `/home/thinkdarrell/docket-pub-runs/item-text/out/p2-requeue-cost-per-item.txt`: 54.4135 dollars over 5,708 items of the runs marked `agenda_text_requeue`, 0.0095 dollars an item. For 2,846 rows that is 27.04 dollars.

The count the cost is multiplied by is in doubt. `requeue` sets changed rows whose status is `completed` or `data_quality_skipped` to `pending` (`requeue`, `src/docket/services/agenda_text.py` line 678), and leaves meetings before 2025-01-01 alone unless `--since` says otherwise (`AI_RERUN_SINCE`, line 62). On the copies (`m0-figures.txt`, sections 4 and 5 A):

- The eight years hold 16,220 rows with a `headline` and 16,452 `completed` rows; 424 rows have `ai_generated_at`.
- The eight saved plans change 19,900 rows; 15,552 of them are `completed` and 4,181 `data_quality_skipped` (3,799 of those in 2009 and 2010, the bare markers). A `requeue --since` over them would queue 19,733 rows.
- At 0.0095 dollars: 147.74 dollars for the `completed` rows of eight years, 187.46 for all a requeue would queue. Sixteen years would be about twice that.

So the outline's 2,846 is not the number of rows whose AI lines the apply makes stale, unless the copies differ from production in these columns, which the export gives no reason to think. What 2,846 counted is not established; the directing session can settle it with one read-only statement on production (rows before 2024 by year with `headline IS NOT NULL`, with `processing_status = 'completed'`, with `ai_generated_at IS NOT NULL`). The default of open question 3 (no requeue until after step 4) is not touched by this; its price is.

### 5. A hearing dated in the past cannot surface

Two predicates, either of which is enough.

The daily reader does not read old items. `refresh_recent` calls `refresh_hearings(municipality_id, _today() - timedelta(days=RECENT_DAYS))` (`src/docket/services/hearings.py` line 334, `RECENT_DAYS = 120` at line 46), and the items read are those with

    AND mt.meeting_date >= %(since)s

(`_FIND_SQL`, line 80). An item of a meeting before 2024 is read only by `scripts/backfill_hearings.py --since <a date before it>`, which nothing schedules.

A stored hearing dated in the past is not listed. The page `/al/<slug>/coming-up/`, its `.ics` and the hearings feed are each built from `coming_up.list_entries(municipality)` (`src/docket/web/public.py` lines 1380, 1419 and 926), which sets `start = today if today is not None else _today()` (`src/docket/services/coming_up.py` line 407) and takes hearings from `hearings.list_upcoming(city_id, start, end)`, whose statement holds

    AND h.hearing_date >= %s
    AND h.hearing_date <= %s

(`src/docket/services/hearings.py` lines 357 and 358). No caller passes another `today`. The reader takes a date only with a four-digit year (`docs/specs/coming-up.md`, "Scheduled hearings"), so a title of 2012 gives a date of 2012. No other module reads `public_hearings` (`item_merge` moves a link). For a city without the page, `query.list_upcoming_hearings` requires `m_row.meeting_date >= CURRENT_DATE` (`src/docket/services/query.py` line 3498); Birmingham has the page.

No path was found by which one can surface.

### 6. The waiting consent-agenda votes

When the consent path links, from `_match_consent_block` (`src/docket/analysis/vote_matcher.py` lines 418 to 519). It needs all of:

1. the vote is one the daily matcher reads: source `minutes_text`, no `minutes_reader`, no `no_item_reason`, no active link (lines 441 to 449);
2. the vote's `raw_text` and `match_context` together hold one of the four `CONSENT_BLOCK_PHRASES` (`_classify_vote`, line 104; the phrases, `src/docket/analysis/minutes_parser.py` line 31);
3. the vote's meeting holds at least one row with `is_consent` true that is not a heading, a heading being a row with no leading marker and no description (lines 432 to 439; `is_heading`, `src/docket/analysis/agenda_match.py` line 298).

Then the vote is linked to every such row of the meeting: `consent_block_named` where the vote's text names the row's item number or shares enough words with its title, `consent_block_default` for the rest, all provisional. A pair whose link is hidden or manual is left (`_upsert_link`, line 242). Nothing reads the meeting's date or the city. `match_all_unmatched` visits every meeting with a waiting vote every day (line 974).

Why it matters less than feared: a player row is already `is_consent` when its label holds the word "consent" (`is_consent_item`, `src/docket/adapters/_helpers.py` line 173; `fetch_index_points`, `src/docket/adapters/granicus.py` line 340), so the consent votes of a meeting whose labels say `CONSENT ITEM` were linked long ago. What waits is what is left.

The count, by `m0-scripts/consent_votes.py`, which runs the path's rule in memory with the matcher's own helpers (`m0-figures.txt`, section 2):

| Year | Waiting votes | Consent-agenda votes among them | Linked today | Linked after the text apply | Linked if `--insert-empty` also ran |
|---|---|---|---|---|---|
| 2009 | 580 | 2 | 0 | 0 | 2 (clips 319, 338; 81 links) |
| 2010 | 331 | 1 | 0 | 0 | 0 |
| 2013 | 318 | 0 | 0 | 0 | 0 |
| 2014 | 455 | 1 | 0 | 0 | 1 (clip 795; 33 links) |
| 2016 | 364 | 3 | 0 | 0 | 3 (clips 954, 985; 151 links) |
| 2018 | 292 | 0 | 0 | 0 | 0 |
| 2021 | 183 | 6 | 0 | 0 | 5 (clips 1410, 1418, 1419, 1424; 126 links) |
| 2022 | 215 | 1 | 0 | 0 | 1 (clip 1541; 51 links) |
| All | 2,738 | 14 | 0 | 0 | 12 (10 meetings; 442 links) |

Why the fourteen are not linked today, as the copies show it:

- Twelve are in meetings that hold no agenda item on production (the copies hold items for them only because `--insert-empty` was run there, or would by the saved plan). With no row there is nothing to link, every day.
- Vote 9541 (2010, clip 470): its meeting's only two `is_consent` rows are headings. Its two links, made in May 2026 to those rows, are hidden, one with the reason `heading`; this is what the hide of heading links left. The text apply flips no row of that meeting to consent.
- Vote 3056 (2021, clip 1434): the meeting's 61 rows were inserted from the file that is the minutes (`D287`) and none is `is_consent`.

What the count rests on, and what it cannot show:

- It is a simulation, not a run of the matcher. It uses `_classify_vote`, `candidate_items`, `_significant_words` and `_named_callout_threshold` themselves and restates the loop.
- The copies' votes. Their waiting counts per year equal production's of 2026-12-30 for the same eight years (`/home/thinkdarrell/docket-pub-runs/item-text/out/p3-waiting-votes-by-year.txt`: 580, 331, 318, 455, 364, 292, 183, 215), which is the only check made that the copies' votes are production's.
- "After the text apply" is, for the six applied years, the copy as it stands less the rows its applies inserted, and for 2009 and 2014 the saved plan's `new` values. Those two years are over the stop line and their plans leave out the meetings skipped for their share; and M3's guard, not yet built, would withhold some number-only rows. Both could only lower a count that is already 0.
- It says nothing of 2008, 2011, 2012, 2015, 2017, 2019, 2020 and 2023, which hold 2,677 of production's 5,415 waiting votes before 2024. Whether a waiting consent vote there sits in a meeting where the apply flips a row to consent is not known. The plans flip few rows to consent at all: 23 in eight years.
- It cannot show a production row that differs from the copy's.

For production: `m0-scripts/waiting_votes_listing.py` lists every waiting vote before 2024 with its id, meeting id, clip, date, class, whether its text holds a consent phrase, its hidden links by reason, the meeting's count of items, of `is_consent` rows and of those that are not headings, and whether the minutes are adopted; then one line per year. It prints no text, only SELECTs, makes its session read-only itself and stops unless the server answers `transaction_read_only = on`. A vote it lists as `consent_block` with `consent_rows_not_heading` above 0 and no hidden link would be linked by tonight's run; one with `meeting_items` 0 waits for items; one with `consent_rows_not_heading` 0 in a meeting with items is the kind the text apply could reach, and M5's dry-run plan for its year says whether it does.

    PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python docs/research/2026-12-30-item-text-2008-2023/m0-scripts/waiting_votes_listing.py > "$RUN/out/p3-waiting-votes-listing.tsv"

Run by the M0 session on both copies with exactly that line (and `DATABASE_URL` the copy's): 910 and 1,828 vote lines, the year lines as in `m0-figures.txt`, section 3.

### 7. The ingest check for the canary

There is no command that runs ingest on one meeting without writing. `ingest_municipality(slug, since)` has no dry run and is reached only by the worker's tasks (`python -m docket.worker.scheduler --run-once ingest_all`, which writes). `scripts/correct_agenda_chapter_ids.py --city birmingham --dry-run` runs `_backfill_video_timestamps` with `force` and writes nothing, but it takes up to `--limit` meetings of its own choosing, not a named one, and makes a request to the city for each. So the fallback of the plan's Decision Log stands: read the three meetings' item rows (id, and an md5 over the six columns) before the worker's next run and after it, and compare. What that comparison must show follows from the code: ingest inserts with `ON CONFLICT (meeting_id, external_id) DO NOTHING` and updates only `video_timestamp_seconds` and `external_id` (`src/docket/services/ingest.py` lines 1000 and 683 to 686), so the six columns cannot change by ingest.

### 8. The twin clips

`TWIN_CLIPS` in `src/docket/services/vote_pilot.py` (line 696) names the four in the years whose minutes have been read: 453, 454 (2010), 952, 953 (2016). `D263` names five pairs: 454 and 453 (2010-03-30, 2010-03-23), 953 and 952 (2016-04-19, 2016-04-12), 1329 and 1253 (2020-07-21, 2020-01-21), 605 and 600 (2012-09-11, 2012-08-14), 576 and 511 (2012-03-20, 2011-03-22). They share minutes and votes, not agenda items; the text apply treats them as any meeting, and M5 lists these ten ids.

## M2: the agenda-file check and the explained share on the eight local-copy years (2026-12-30)

Made by the M2 session from the code at commit `62f341c7`. The rules are `docket.analysis.agenda_checks`'s; `docs/specs/item-text.md` states them. Six of the eight years are already applied on their copy, so their figures are worked out by `m2-scripts/figures.py` from the plan saved before the apply and the cached agenda and minutes texts, with the functions the command calls (`row_code`, `agenda_file_flags`). 2009 and 2014 stand unapplied on the second copy and were run through the command itself, read-only; the script's figures for those two years equal the command's on all 15 lines compared (`m2-figures.txt`). For 2009 and 2014 the session printed and opened no title, PDF text or minutes line; their lists (which hold titles) are under `/home/thinkdarrell/docket-pub-runs/vote-fixes/out/item-text-m2/` and were not opened.

| Year | Rows with a marker | Unmatched (raw share) | addendum | clerk_note | gap | differs | Unexplained (share) | `is_consent` flips |
|---|---|---|---|---|---|---|---|---|
| 2009 | 2,219 | 190 (8.56%) | 139 | 39 | 0 | 12 | 12 (0.54%) | 9 |
| 2010 | 2,103 | 85 (4.04%) | 26 | 37 | 0 | 22 | 22 (1.05%) | 6 |
| 2013 | 2,724 | 82 (3.01%) | 63 | 6 | 0 | 13 | 13 (0.48%) | 3 |
| 2014 | 2,589 | 135 (5.21%) | 125 | 4 | 0 | 6 | 6 (0.23%) | 4 |
| 2016 | 3,310 | 141 (4.26%) | 125 | 0 | 0 | 16 | 16 (0.48%) | 5 |
| 2018 | 3,062 | 50 (1.63%) | 40 | 1 | 3 | 6 | 9 (0.29%) | 2 |
| 2021 | 2,357 | 112 (4.75%) | 96 | 1 | 1 | 14 | 15 (0.64%) | 40 |
| 2022 | 2,418 | 58 (2.40%) | 51 | 0 | 0 | 7 | 7 (0.29%) | 12 |

Rows are counted over every meeting compared with its agenda, the ones skipped above 25% included, as the command's own share is; a meeting given its items whole by `--insert-empty` in a saved plan has no stored row and is in no count. The two years over the stop line, 2009 and 2014, are each under 5% unexplained (0.54% and 0.23%): by the default of open question 4 they could be applied with `--allow-explained` once the operator has read the samples. The 81 flips are the 81 M0 counted.

The agenda-file flags, by year (meetings; clips):

| Year | `same_as_minutes` | `reads_as_minutes` | `little_text` | `date_differs` |
|---|---|---|---|---|
| 2021 | 1 (1434) | 2 (1434, 1422) | 1 (1456) | 0 |
| 2022 | 0 | 0 | 2 (1557, 1551) | 0 |
| 2009, 2010, 2013, 2014, 2016, 2018 | 0 | 0 | 0 | 0 |

- Clip 1434 comes out `same_as_minutes`, as `D287` has it, and is skipped.
- Clip 1422 (2021-03-09) is new: its cached agenda file holds a roll call (`upon the roll being called`, an `Ayes:` line and a `Nays:` line, read by eye in the cached agenda text) and is not, byte for byte, the cached minutes. The flag is report-only, so the meeting is planned, and it was applied on the second copy from that file. It goes on the operator's list for `--skip-agenda-flag reads_as_minutes`.
- `date_differs` flags nothing: of the 417 cached agenda texts of the eight years, 415 print a date equal to the meeting's, one (2010) a date one day off, and one (2021, clip 1456, an empty file) none. The check is unproven on these years; it has never fired on a real file.
- `little_text` names 3 of the 9 files that are skipped as `no marker found in the text`. The other six hold between 262 and 1,005 characters that are not white space (clips 309, 465, 667, 739, 972) and, in one case, 75,707 (clip 782, 2014): none is under 200, so the flag does not count them apart. They are skipped as they always were. Whether the threshold should be higher is the operator's to say at M6; the rule is kept as the outline has it.

What the session read by eye, for the years it may (stored titles and PDF titles only; no minutes): every `clerk_note` row of 2010 (37), 2013 (6), 2018 (1) and 2021 (1); every `differs` row of 2010 (22) and 2022 (7); the four `gap` rows of 2018 and 2021; and eight `addendum` rows of 2010.

- `clerk_note`, 45 rows read. 40 are what the code says: `WITHDRAWN`, `WITH 21 & 46`, `1 WEEK DELAY`, `LAID ON THE TABLE`, `AFTER RECONSIDERATION`. Five are not, all in 2013 (clips 703, 685, 684 twice, 674): they are the short labels of another body's business (`Item 1 Budget`, `Consideration of E911 2013 - 2014 Budget`) standing on a council meeting's player. They agree with nothing in the agenda, so keeping their stored text is right, but they are not a clerk's note on the item of their number: the rule misnames 5 of 6 in 2013, 5 of 45 over the years read. None of the 45 is a parser miss (a row whose own item the PDF holds under that number). The rule is kept as written.
- `differs`, 29 rows read. Most are the clerk's longer notes that quote the item (`SHOULD READ ...`, `PROPOSED AMENDMENT: ...`, `ITEMS 10 AND 11 TAKEN AT THE SAME TIME` at nine words) or a title the clerk retyped with a word changed; three of 2010 are a case number alone (`P ITEM 49- ZAC2010-00064`), which the item holds, so the rule calls them `differs` and not a note; one (2010, clip 469, item 1) holds another item's text, which is M3's subject. The rule errs toward unexplained, which is the safe side.
- `gap`, 4 rows: each is a full item text under a number the PDF does not print though it prints higher ones.
- `addendum`: the rows read say ADDENDUM or carry a number above the PDF's last.

## M3: the number-only guard on the eight local-copy years (2026-12-30)

Made by the M3 session from the code at commit `71483f88`. The rule is `docket.analysis.agenda_checks`'s (`shifted_rows`, `is_version_mismatch`): a worded row is shifted when it differs from the PDF item of its own number and the match's own text comparison, asked of every other item of the same PDF, says its words are that item's; a meeting with two or more shifted rows is `version_mismatch` and its number-only rows are withheld. Six of the eight years are applied on their copy, so their figures are worked out by `m3-scripts/figures.py` from the plan saved before the apply and the cached agenda texts, with the functions the command calls. 2009 and 2014 were run through the command itself on the second copy, read-only; the script's figures for those two years equal the command's on all 11 lines compared, and every line M2's run of the same window printed is printed again unchanged (`m3-figures.txt`, section 1). For 2009 and 2014 the session printed and opened no title, PDF text or minutes line; the plans and lists of those years are under `/home/thinkdarrell/docket-pub-runs/vote-fixes/out/item-text-m3/` and were not opened. No minutes of any year were opened.

| Year | Rows with a marker | Number-only rows planned, before | Meetings `version_mismatch` | Number-only rows withheld (share of rows with a marker) | Over the 5% limit | Number-only rows planned, after | Meetings with exactly one shifted row |
|---|---|---|---|---|---|---|---|
| 2009 | 2,219 | 1,981 | 0 | 0 (0.00%) | no | 1,981 | 0 |
| 2010 | 2,103 | 1,819 | 1 (clip 488) | 41 (1.95%) | no | 1,778 | 1 (clip 495) |
| 2013 | 2,724 | 46 | 0 | 0 (0.00%) | no | 46 | 2 (clips 669, 645) |
| 2014 | 2,589 | 98 | 0 | 0 (0.00%) | no | 98 | 0 |
| 2016 | 3,310 | 42 | 0 | 0 (0.00%) | no | 42 | 2 (clips 994, 944) |
| 2018 | 3,062 | 6 | 0 | 0 (0.00%) | no | 6 | 0 |
| 2021 | 2,357 | 57 | 0 | 0 (0.00%) | no | 57 | 0 |
| 2022 | 2,418 | 133 | 0 | 0 (0.00%) | no | 133 | 2 (clips 1616, 1569) |

No year is over the outline's limit of 5% of its rows with a marker, so no local year would print `HOLD:`. 2009's 1,981 are the number-only rows of its planned meetings; the command's line counts 1,991 over every meeting compared, the one skipped above 25% included.

The one `version_mismatch` meeting, and the offsets of every shifted row found (the PDF's number less the stored one):

| Year | Clip, date | Kind | Shifted rows | Number-only rows of the meeting |
|---|---|---|---|---|
| 2010 | 488, 2010-11-02 | `version_mismatch` | rows 50136 and 50137: item 36 reads as item 37 (+1), twice | 41, all withheld |
| 2010 | 495, 2010-12-14 | one shifted row | row 49790: item 7 reads as item 6 (-1) | 1 |
| 2013 | 669, 2013-06-11 | one shifted row | row 42047: item 18 reads as item 17 (-1) | 0 |
| 2013 | 645, 2013-03-05 | one shifted row | row 43077: item 42 reads as item 43 (+1) | 0 |
| 2016 | 994, 2016-09-06 | one shifted row | row 30741: item 75 reads as item 77 (+2) | 0 |
| 2016 | 944, 2016-02-23 | one shifted row | row 32652: item 22 reads as item 17 (-5) | 0 |
| 2022 | 1616, 2022-12-13 | one shifted row | row 8151: item 6 reads as item 5 (-1) | 0 |
| 2022 | 1569, 2022-07-19 | one shifted row | row 9347: item 59 reads as item 58 (-1) | 0 |

Nine shifted rows in eight years, none in 2009, 2014, 2018 or 2021, and none that fits more than one other item.

What the session read by eye (stored titles and the cached agenda text only; no minutes), for the years it may:

- Clip 488 (2010), the one `version_mismatch` meeting: **not a renumbering.** Its two shifted rows are one chapter of the video stored twice, with the same title: `ITEM 36 AFTER RECONSIDERATION` followed by the words of the agenda's item 37 (the $10,000,000.00 budget ordinance; item 36 is the $918,000.00 one). Another row of the meeting reads `CONSENT ITEM 36. ALONG WITH 37`: the two items were taken together and the clerk labelled the reconsideration with the first number and the second's text. The numberings agree everywhere else that can be checked: the stored rows carry 1 to 42 and the PDF prints 1 to 42, and the meeting's two rows matched by text are items 1 and 41, on both sides of 36. So the guard withholds 41 number-only rows whose numbers there is no reason to doubt.
- Clip 495 (2010), one shifted row: the row labelled item 7 holds the words of item 6 (two newspaper agreements, one after the other); the 33 other worded rows match their own numbers. A clerk's slip on one row.
- Clips 669 and 645 (2013), 1616 and 1569 (2022): each is one row holding the words of the item next to it, in a meeting whose other 32 to 79 worded rows match their own numbers. A slip on one row.
- Clip 944 (2016): the title is a clerk's line naming two items (`ITEM 22 APPROVED PRIOR TO ITEM 17 ...` and then `P ITEM 17.` with item 17's words); the marker read is 22. Not a renumbering.
- Clip 994 (2016): boilerplate. The PDF's item 77 is the one line `A Resolution approving the following Expense Accounts:` and the stored row 75 opens with the same words; the PDF's own item 75 is `... the following Advanced Expense Accounts:`. Cannot be told from the titles which item the row is.

So on the six years that may be read the guard finds no renumbering at all, and its one firing is a false positive. 2009 and 2014 have no shifted row to read.

What the figures say about the threshold, for the operator's reading (the rule is built as the outline has it and none of this changes it):

- **Two shifted rows are counted by row, not by item.** Clip 488 trips the guard because one chapter is stored twice. Counted by different stored numbers, or by different PDF items, it would be one shifted row and the guard would withhold nothing in any local year.
- **In the two years that matter the guard has almost nothing to read.** A shifted row has to be a worded row, and 2009 and 2010 are the years of bare markers. Of the 48 meetings of 2009 that hold a number-only row, 12 hold no worded row at all (425 number-only rows) and 30 hold one to four (1,231 rows); of 2010's 49, 15 hold none (546 rows) and 22 hold one to four (911 rows). In those meetings 2009 has 38 worded rows that match their own item and 51 that differ (none shifted; M2 coded 39 of the year's differing rows as clerk's notes), and 2010 has 170 that match and 59 that differ (3 shifted). The guard therefore cannot be what makes the number-only rows of 2009 and 2010 safe: it says nothing about 971 number-only rows that stand in meetings with no worded row, and its silence elsewhere rests on a handful of rows a meeting. What can speak to those rows is the measurement of section 3.3 (below) and, weakly, the worded rows that do match: where a meeting of 2009 or 2010 has a worded row, it agrees with the item of its own number far more often than it is shifted (38 against 0, and 170 against 3).
- **The comparison, asked of other items, is fooled by boilerplate.** It needs only the first 40 letters and digits of the PDF title, and all of the title when it is shorter, and then agreement to the end of the shorter text. A PDF item whose whole title is one stock line (`A Resolution approving the advanced expense accounts of city employees.`) fits any row that opens with that line. That is clip 994's shifted row, and it is every one of the rows read whose number the PDF does not print and whose words fit another item (2010, clip 449, two rows; 2016, clips 1009, 998, 996 and 936, read by eye: expense-account resolutions added on the floor, each fitting one to three stock items). Those rows are not asked by the rule (they do not differ from an item of their own number; they have none) and are counted in `m3-figures.txt` per year: 7, 2, 2, 15, 17, 5, 4 and 1. A rule that counted them as shifted would mostly count boilerplate.
- **The report-only parity lines are where a renumbering would show, if anywhere.** In 2009 the PDF prints a number no stored row carries in 17 meetings (119 numbers) and 139 stored rows are numbered above the PDF's highest (M2's `addendum` rows); in 2014, 8 meetings (177 numbers) and 125 rows. Whether a stored run that ends above the PDF's last number is items added on the floor or an agenda one version on cannot be told from numbers alone; that is the operator's reading at M6, from the dry run's `parity` lines.

The read rows the number-only measurement can use (`m3-scripts/usable_rows.py`; a count only, the measurement is M5's). A blind reading names a true item either as a printed number (the row asked which item the vote acted on) or as `yes` to "did the consent agenda's vote adopt item N"; it counts when the sample row carries the operator's ruling other than `cannot tell`, the meeting is not a twin, and the saved plan shows a row of that meeting and number that was matched by number alone. `reserve-sample.tsv` is a sample of how votes were read and names no item.

| Year | Blind rows | Name a true item, ruled, counted once | True item is a number-only row | of them "which item" | of them consent "yes" |
|---|---|---|---|---|---|
| 2010 | 79 | 47 | 39 | 26 | 13 |
| 2013 | 45 | 35 | 0 | 0 | 0 |
| 2016 | 143 | 119 | 2 | 0 | 2 |
| 2018 | 55 | 41 | 0 | 0 | 0 |
| 2021 | 55 | 36 | 0 | 0 | 0 |
| 2022 | 108 | 85 | 4 | 2 | 2 |

2010 has 39 usable readings, naming 38 different number-only items in 20 meetings; none is in clip 488, so the rate M5 measures will be the same with and without the guard. The outline asks for a new two-reader sample "if fewer than 30 such rows exist for 2010": 39 is over 30. Of the 39, 13 are consent readings, where the vote is the consent agenda's and its passage may hold no amount, case number or party of the one item; if M5 finds those cannot be compared by the program's three signs, the rows it can use are the 26 "which item" readings, which is under 30. The directing session should settle which count governs before M5 starts.

## M3b: the guard counts different stored numbers, on the eight local-copy years (2026-12-30)

Made by the M3b session from the code at commit `f7c2f9bf`. The rule M3 built called a meeting `version_mismatch` when two or more of its worded rows were shifted; M3b's calls it so when its shifted rows carry two or more different stored numbers (`docket.analysis.agenda_checks.shifted_numbers`, `is_version_mismatch`), so one video chapter stored twice counts once. Nothing else of the guard changed. `m3b-figures.txt` is written by `m3b-scripts/run.sh` (run from the worktree root; a second run wrote the same bytes, 232 lines, md5 `8fadade31297d201eb1a8b6903e0ce33`); `m3b-scripts/figures.py` is M3's script with the count of numbers, a line for the meetings with one number shifted on two rows or more, and two lines that count what M3's rule gave. It prints counts, dates, clip ids, row ids and item numbers only. The read rows of M3's third section do not depend on the guard and were not counted again. No title and no text of 2009 or 2014 was printed or opened; the command's own output for those two years is under `$NEW/out/item-text-m3b` and was read by `grep` and `wc` only.

| Year | Rows with a marker | Number-only rows planned | `version_mismatch` meetings, M3's rule | `version_mismatch` meetings, M3b's rule | Number-only rows withheld (share) | Meetings with exactly one shifted row | Meetings with one number shifted on two rows or more |
|---|---|---|---|---|---|---|---|
| 2009 | 2,219 | 1,981 | 0 | 0 | 0 (0.00%) | 0 | 0 |
| 2010 | 2,103 | 1,819 | 1 (clip 488), 41 rows withheld (1.95%) | 0 | 0 (0.00%) | 1 (clip 495) | 1 (clip 488) |
| 2013 | 2,724 | 46 | 0 | 0 | 0 (0.00%) | 2 (clips 669, 645) | 0 |
| 2014 | 2,589 | 98 | 0 | 0 | 0 (0.00%) | 0 | 0 |
| 2016 | 3,310 | 42 | 0 | 0 | 0 (0.00%) | 2 (clips 994, 944) | 0 |
| 2018 | 3,062 | 6 | 0 | 0 | 0 (0.00%) | 0 | 0 |
| 2021 | 2,357 | 57 | 0 | 0 | 0 (0.00%) | 0 | 0 |
| 2022 | 2,418 | 133 | 0 | 0 | 0 (0.00%) | 2 (clips 1616, 1569) | 0 |

What was observed:

- No local year has a `version_mismatch` meeting under M3b's rule, and the guard withholds no row in any of the eight years. No year is held.
- Clip 488 (2010-11-02) is the one meeting the change moves: its two shifted rows (rows 50136 and 50137) both carry stored number 36 and both read as item 37, one shifted number. Its 41 number-only rows are planned again (1,819 planned in 2010 after the guard, where M3's rule left 1,778).
- The seven meetings with exactly one shifted row are the seven M3 listed, unchanged.
- For 2009 and 2014 the command itself was run again, read-only, on the second copy (`docket_pilot_fixes`, `default_transaction_read_only on`): both exit 4 on the stop line of the unmatched share as before (8.56% and 5.21%), both print `version_mismatch meetings=0 number-only rows withheld=0 ... meetings with one shifted row=0`, neither prints `HOLD:` or a `one shifted number` line, and every line M3's run printed is printed as it was (0 lines differ, 0 lines added, the line that names the lists' directory apart). The script's 14 figures equal the command's for each of the two years.
- What the command prints for a meeting of clip 488's shape, from the tests (no local copy can be run for 2010, which stands applied): `one shifted number <date> clip <clip> <status>: shifted rows=<n>: item <a> reads as item <b> (<b - a>), ...; nothing withheld`. It is in neither count of the totals line.

What this does not change: M3's finding that in 2009 and 2010 most meetings with number-only rows hold too few worded rows for the guard to read anything. With clip 488 no longer guarded, the guard is silent in all eight local years, and that silence vouches for nothing in those two; the number-only measurement of M5 is what speaks to them.

## M5: the sixteen-year scorecard (2026-12-31)

What this is. One scorecard line a year for 2008 to 2023, from the saved outputs of the directing session's read-only production dry runs of 2026-12-31 (made from this worktree at `e645e53b` with `PGOPTIONS='-c default_transaction_read_only=on'`). The M5 session opened no production connection, queried no database and asked nothing of the city: it read the files under `/home/thinkdarrell/docket-pub-runs/item-text/` (`$RUN`): `out/agenda-dry-run-<year>.txt`, `out/agenda-plan-<year>.jsonl`, `out/lists/`, `out/p3-waiting-votes-by-year.txt`, `out/p3-waiting-votes-listing.tsv`, the cached agenda texts under `agendas/`, and, for the number-only measurement alone, cached minutes of 2010 under `minutes/`. Every figure below is in `m5-figures.txt`, written by `m5-scripts/run.sh` from `scorecard.py`, `sheets.py`, `differs_signs.py` and `number_only.py`; a second run wrote the same bytes (656 lines, md5 `20ba4290b77d5de9f165b29a520e8483`). No file under `src`, `scripts` or `tests` was changed: where the command or the parser is at fault, the fault is described here and not mended.

Everything read by eye for the diagnosis is a stored title or agenda PDF text. No minutes were read for it. The verdicts on samples and the number-only verdicts are the session's proposals for the operator, not rulings.

### 1. The scorecard

Rows are counted over the meetings compared (planned, and skipped above 25%). `number-only` is the rows matched by number alone; in brackets, those in planned meetings, which are the ones an apply would give text. `explained` is `addendum` + `clerk_note`; `unexplained` is `gap` + `differs`.

| year | meetings | planned | skipped | rows with a marker | matched by text | number-only | unmatched | raw | addendum / clerk_note / gap / differs | unexplained | `is_consent` flips | guard: meetings / rows withheld | exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2008 | 47 | 36 | 11 | 1,625 | 74 | 1,347 (1,287) | 204 | 12.55% | 113 / 32 / 19 / 40 | 59 (3.63%) | 35 | 0 / 0 | 4 |
| 2009 | 54 | 48 | 6 | 2,219 | 38 | 1,991 (1,981) | 190 | 8.56% | 139 / 39 / 0 / 12 | 12 (0.54%) | 9 | 0 / 0 | 4 |
| 2010 | 52 | 50 | 2 | 2,103 | 199 | 1,819 (1,819) | 85 | 4.04% | 26 / 37 / 0 / 22 | 22 (1.05%) | 6 | 0 / 0 | 0 |
| 2011 | 56 | 47 | 9 | 2,077 | 1,602 | 302 (279) | 173 | 8.33% | 90 / 10 / 0 / 73 | 73 (3.51%) | 0 | 1 / 0 | 4 |
| 2012 | 56 | 51 | 5 | 2,454 | 2,393 | 6 (6) | 55 | 2.24% | 31 / 3 / 0 / 21 | 21 (0.86%) | 1 | 0 / 0 | 0 |
| 2013 | 54 | 50 | 4 | 2,724 | 2,596 | 46 (46) | 82 | 3.01% | 63 / 6 / 0 / 13 | 13 (0.48%) | 3 | 0 / 0 | 0 |
| 2014 | 55 | 47 | 8 | 2,589 | 2,356 | 98 (98) | 135 | 5.21% | 125 / 4 / 0 / 6 | 6 (0.23%) | 4 | 0 / 0 | 4 |
| 2015 | 55 | 48 | 7 | 2,354 | 2,165 | 29 (29) | 160 | 6.80% | 138 / 3 / 0 / 19 | 19 (0.81%) | 6 | 0 / 0 | 4 |
| 2016 | 53 | 49 | 4 | 3,310 | 3,127 | 42 (42) | 141 | 4.26% | 125 / 0 / 0 / 16 | 16 (0.48%) | 5 | 0 / 0 | 0 |
| 2017 | 56 | 48 | 8 | 3,331 | 3,035 | 169 (169) | 127 | 3.81% | 95 / 1 / 1 / 30 | 31 (0.93%) | 14 | 0 / 0 | 0 |
| 2018 | 52 | 49 | 3 | 3,062 | 3,006 | 6 (6) | 50 | 1.63% | 40 / 1 / 3 / 6 | 9 (0.29%) | 2 | 0 / 0 | 0 |
| 2019 | 54 | 50 | 4 | 3,214 | 3,139 | 38 (38) | 37 | 1.15% | 32 / 2 / 1 / 2 | 3 (0.09%) | 2 | 0 / 0 | 0 |
| 2020 | 59 | 52 | 7 | 2,812 | 2,582 | 68 (67) | 162 | 5.76% | 153 / 0 / 2 / 7 | 9 (0.32%) | 1 | 0 / 0 | 4 |
| 2021 | 52 | 43 | 9 | 2,357 | 2,188 | 57 (57) | 112 | 4.75% | 96 / 1 / 1 / 14 | 15 (0.64%) | 40 | 0 / 0 | 0 |
| 2022 | 53 | 48 | 5 | 2,418 | 2,227 | 133 (133) | 58 | 2.40% | 51 / 0 / 0 / 7 | 7 (0.29%) | 12 | 0 / 0 | 0 |
| 2023 | 27 | 16 | 11 | 866 | 857 | 0 (0) | 9 | 1.04% | 6 / 0 / 0 / 3 | 3 (0.35%) | 0 | 0 / 0 | 0 |
| all | 835 | 732 | 103 | 39,515 | 31,584 | 6,151 (6,057) | 1,780 | 4.50% | | 318 (0.80%) | 140 | 1 / 0 | |

Rows that would change, all years: 37,449. Items to insert: 0 in every year (no run used `--insert-empty`). Merge groups: 771.

Against the command's own print. For each year the script builds, from the plan's meeting lines, the lines the command prints (14 to 18 a year: the totals, the rows by outcome, the shares, the codes, the guard, the flags, the flips, the hearings, the STOP line where one is due) and looks for each in `agenda-dry-run-<year>.txt`, with the exit status. 16 of 16 years agree on every line and on the exit status; the plan file's own totals line holds the same eight figures in 16 of 16.

Against M2 and M3b. For each of the eight local-copy years (2009, 2010, 2013, 2014, 2016, 2018, 2021, 2022) ten figures of the production plan (meetings, planned, rows with a marker, unmatched, the four codes, mismatch meetings, rows withheld) are set beside the figures M2 and M3b recorded from the copies: all ten are equal in each of the eight years. There is no difference to explain.

Per year, the other columns the plan lists (the skips by reason are in `m5-figures.txt`, section A.5):

| year | flips to true / to false | merge groups / rows retired | hearings newly read | meetings with no stored items / items the parser finds in their agendas |
|---|---|---|---|---|
| 2008 | 28 / 7 | 39 / 47 | 58 | 4 / 143 |
| 2009 | 9 / 0 | 44 / 50 | 72 | 2 / 130 |
| 2010 | 4 / 2 | 48 / 51 | 57 | 1 / 64 |
| 2011 | 0 / 0 | 32 / 38 | 31 | 1 / 23 |
| 2012 | 1 / 0 | 32 / 35 | 24 | 0 / 0 |
| 2013 | 1 / 2 | 50 / 55 | 23 | 1 / 37 |
| 2014 | 4 / 0 | 37 / 40 | 24 | 4 / 210 |
| 2015 | 1 / 5 | 41 / 41 | 21 | 3 / 106 |
| 2016 | 1 / 4 | 40 / 46 | 25 | 3 / 233 |
| 2017 | 5 / 9 | 86 / 94 | 23 | 5 / 296 |
| 2018 | 0 / 2 | 42 / 50 | 24 | 1 / 64 |
| 2019 | 1 / 1 | 43 / 49 | 27 | 1 / 80 |
| 2020 | 1 / 0 | 63 / 68 | 28 | 2 / 67 |
| 2021 | 3 / 37 | 47 / 52 | 21 | 6 / 177 |
| 2022 | 1 / 11 | 113 / 134 | 26 | 1 / 57 |
| 2023 | 0 / 0 | 14 / 15 | 9 | 8 / 391 |
| all | 60 / 80 | 771 / 865 | 493 | 43 / 2,078 |

The hearing lines other than `newly read` (a date newly found, no longer read, a date that differs) are 0 in every year. The twins: clips 454 and 453 (2010) are planned, 44 and 30 rows to change; clips 953 and 952 (2016) are planned, 58 and 56. A meeting with no stored items is skipped and would be given nothing; the count of items is what the parser finds in its cached agenda, for the follow-on the plan leaves owed.

### 2. The six years over the stop line

2008, 2009, 2011, 2014, 2015 and 2020. In four of them (2009, 2014, 2015, 2020) the unmatched rows are addendum rows spread over the year; in 2008 and 2011 a few skipped meetings hold most of what is unexplained. No year's excess comes from a fault of the parser; the two limits of the code found on the way are in section 3.

2008 (12.55% raw, 3.63% unexplained). 113 of the 204 unmatched rows are `addendum`, every one but one numbered above the highest item its PDF prints, spread over 30 meetings. Four meetings skipped above 25% (clips 262, 216, 115, 104) hold 69 of the 204 and 41 of the 59 unexplained; the planned meetings alone stand at 135 of 1,485 (9.09%), unexplained 18 (1.21%). The 19 `gap` rows are all of clip 262 (2008-12-30): the city's PDF for that day prints its markers without numbers (`ITEM .`), and numbers only items 21, 22 and 33, so the stored numbers have nothing to meet; that is what the PDF says. Of the 40 `differs`, 21 are of clip 115 (2008-03-25, skipped): the stored titles there are the resolutions' formal text (`Resolution No.____ BE IT RESOLVED ...`), the same matters by subject as the PDF's items but in other words; 7 are of clips 256 and 243, whose agenda file is another meeting's (section 4); the rest are long clerk's notes (`Remove Item Number ...`, `SEVERAL WITHDRAWALS`, `SUBSTITUTE RESOLUTION`, `DATE SHOULD BE ...`, `WITHDRAWN BY THE MAYOR'S OFFICE`), a label retyped by hand, items reworded, one missing leading article and one misprint in the PDF.

2009 (8.56%, 0.54%). 139 `addendum` rows over 39 meetings, none with more than 12 (clip 315); all 139 are numbered above their PDF's highest item, and only 9 say ADDENDUM, because in 2009 most stored rows are bare markers. The planned meetings alone stand at 8.15%, unexplained 0.50%. The 12 `differs` are clerk's notes and reworded items.

2011 (8.33%, 3.51%). Three meetings skipped above 25% hold 119 of the 173 unmatched and 57 of the 73 unexplained: clip 543 (2011-09-27), 79 rows with a marker, all unmatched, whose agenda file is the next week's agenda (flag `date_differs`, section 4); clip 525 (2011-06-21), 41 rows with a marker and 23 unmatched, 22 of them `addendum`: the stored list numbers to 40 and the PDF prints 18 items; clip 547 (2011-10-11), 17 unmatched rows, the renumbered meeting (section 5). The planned meetings alone stand at 54 of 1,918 (2.82%), unexplained 16 (0.83%). With clip 543 left out, the year is 94 of 1,998 (4.70%), under the line. The 17 `differs` outside clips 543 and 547: clerk's `SHOULD READ ...` and `CORRECTION ...` notes set before the item's text, seven rows whose stored title lacks the PDF's leading `A` or `An`, two expense-account rows whose stored title is the payee line of the item's body, two reworded, one shifted (clip 509).

2014 (5.21%, 0.23%). 125 `addendum` rows, 108 of which say ADDENDUM; clip 746 (skipped) holds 13 and clip 726 holds 11. The planned meetings alone stand at 4.76%.

2015 (6.80%, 0.81%). 138 `addendum` rows, 105 of which say ADDENDUM; the largest meeting is clip 854 (12: 5 addendum, 7 differs). The planned meetings alone stand at 6.44%.

2020 (5.76%, 0.32%). 153 `addendum` rows, 131 of which say ADDENDUM; clips 1378 (29) and 1298 (15) are skipped above 25%, clip 1324 holds 11. The planned meetings alone stand at 4.28%. The 2 `gap` rows are of clip 1373, where the PDF prints `CONSENT ITEM 303.` for item 30, a misprint that leaves stored items 30 and 46 without a number to meet.

Is an addendum row an item the PDF prints and the parser misses? A program asked, of every `addendum` row of the six years, whether the first 120 letters and digits of its stored words stand anywhere in the cached agenda text: 26 of 758 do (2008 0, 2009 3, 2011 1, 2014 7, 2015 11, 2020 4), and those read by eye are stock one-line items (`A Resolution approving the advanced expense accounts of city employees.`) or the shared opening of another item. No sign that a PDF prints addendum items the parser passes over.

The samples for the operator's gate. For each of the six years, 20 rows of each explained code, drawn by the plan's hash rule (`md5('<year>:<code>:<row id>')`, lowest first); the rows drawn are the same rows, in the same order, as the command's own `lists/explained-sample-<year>.tsv` for all six years (40, 40, 30, 24, 23 and 20 rows). The sheets set the stored title beside the PDF's items of the neighbouring numbers. The session's proposals, how many of the rows are what the code says:

| year | `addendum` | `clerk_note` | what the others are |
|---|---|---|---|
| 2008 | 20 of 20 | 20 of 20 | |
| 2009 | 20 of 20 | 19 of 20 | one `clerk_note` row is a marker with one stray letter, doubtful |
| 2011 | 10 of 20 | 10 of 10 | ten `addendum` rows are of clip 543: numbered above the highest only because the file is another meeting's agenda; the meeting is skipped either way |
| 2014 | 20 of 20 | 0 of 4 | all four are labels of an E911 board meeting on a council player (clips 778, 788): kept as stored, which is right, but not a clerk's note on an item |
| 2015 | 20 of 20 | 0 of 3 | all three are E911 labels (clip 925), as in 2014 |
| 2020 | 20 of 20 | none in the year | |

By the gate's rule (more than 2 of 20 not what the code says), 2011's `addendum` sample fails on clip 543 alone, which a ruling on the `date_differs` flag removes; 2014's and 2015's `clerk_note` rows are 4 and 3 in the whole year, every one a row the apply leaves as stored.

### 3. Two limits of the code, described and not mended

The marker pattern does not read `ITEM. 1.`. Clip 782 (2014-07-15) is skipped as `no marker found in the text`, yet its cached agenda holds 75,707 characters and 45 marker lines, printed with a full stop after the word (`(ph) ITEM. 1.`, `CONSENT (ph) ITEM. 4`). One meeting in sixteen years; its stored rows keep what they hold. The other ten files with no marker are short agendas of special meetings with no item (clips 309, 465, 589, 667, 739, 972, 1365, 1456, 1557, 1551).

The comparison asks for the first 40 letters and digits of the PDF title in the stored text, so a stored title that lacks the PDF's leading article is `differs`. `differs_signs.py` sorts the 291 `differs` rows of the sixteen years by signs a program can count: 47 in a meeting whose agenda file is another meeting's; 22 shifted; 30 where the stored title and the PDF's differ by a leading `A`, `An` or `The` alone (27 in planned meetings; by year 2008 1, 2009 1, 2011 7, 2012 4, 2013 5, 2015 2, 2016 1, 2017 1, 2018 1, 2019 1, 2020 2, 2021 2, 2022 2); 4 where the stored title is a line of the item's body (the payee of an expense account: clips 554 and 516 of 2011, 568 of 2012, 1105 of 2018); 51 where the item's text follows a clerk's note in the stored title; 137 other. The 30 and the 4 are the same items by eye. The strictness errs toward leaving a row as stored: the cost is 34 rows over sixteen years counted unexplained that are not, and no row given wrong text.

Two PDFs print one number twice and are skipped for it: clip 165 (2008) prints ITEM 61 twice, clip 1508 (2021) prints `CONSENT ITEM 24.` twice. Both are the city's misprints.

### 4. The agenda-file flags, sixteen years

Nine flags on eight meetings. Each was read against the cached agenda text; for `reads_as_minutes` and `same_as_minutes` the agenda text alone was opened.

| flag | meeting | plan | does the flag read right |
|---|---|---|---|
| `same_as_minutes`, `reads_as_minutes` | clip 1434 (2021-03-30) | skipped, the file is the minutes | yes: the file is headed as a summary of the meeting and holds roll calls |
| `reads_as_minutes` | clip 1422 (2021-03-09) | planned, 51 rows with a marker, 8 unmatched, 43 rows to change | yes: headed as a summary of the meeting of March 9, 2021, with ten `Ayes:` lines and 50 ITEM lines. No minutes file for clip 1422 is cached, so `same_as_minutes` was never asked of it |
| `little_text` | clip 1456 (2021-06-01) | skipped, no marker | yes: the cached text is empty |
| `little_text` | clips 1557 (2022-06-16) and 1551 (2022-06-06) | skipped, no marker | yes: seven-line agendas of adjourned budget hearings, no item |
| `date_differs` | clips 256 (2008-12-02) and 243 (2008-11-12) | planned, 36 and 15 rows to change, every one matched by number alone | yes: both files are the agenda of November 4, 2008, byte for byte the text cached for clip 241 |
| `date_differs` | clip 543 (2011-09-27) | skipped above 25% | yes: the file is the agenda of October 4, 2011, the same text as clip 544 |

What follows from two of them. Clips 256 and 243 are planned: an apply as the plan stands would give 51 bare rows of two meetings the text of the November 4 agenda's items of the same numbers. The guard cannot see it, because those meetings hold no worded row to compare; the flag is the only sign. Clip 1422 is planned from a file that is the meeting's minutes, in a tuning year. Were the three flagged, planned meetings skipped (arithmetic on the plan's lines; the command was not run again): 2008 stands at 196 of 1,566 (12.52%), 51 rows fewer to change; 2011 without clip 543 at 4.70%; 2021 without clip 1422 at 104 of 2,306 (4.51%), 43 rows fewer to change.

One agenda text is cached under more than one clip in 13 groups. Ten are two or three clips of one day, of which one or more has no stored items or is skipped. Three cross days: 241, 243 and 256 (above); 543 and 544 (above); 460 (2010-05-10, no stored items, skipped) and 461 (2010-05-11, planned), where the file prints May 11, 2010 and belongs to 461.

### 5. The guard, and every meeting with a shifted row

One meeting in sixteen years is `version_mismatch`; no row is withheld in any year, because that meeting is skipped above 25% before the guard would withhold. Twelve meetings hold 22 shifted rows; each row was read against the PDF's items (`shifted-rows.md`).

| meeting | what the command says | what it is |
|---|---|---|
| clip 547 (2011-10-11) | `version_mismatch`, skipped above 25%, 22 number-only rows, 11 shifted rows | a real renumbering: stored items 2 to 15 hold the PDF's items 1 to 14, and stored item 1 holds the PDF's item 35, which the stored list has first. Its 22 number-only rows would be wrong by one; the skip keeps them |
| clip 488 (2010-11-02) | one shifted number, planned, 41 number-only rows | not a renumbering: one chapter stored twice (`ITEM 36 AFTER RECONSIDERATION`) holding item 37's words, as M3b read it |
| clip 495 (2010-12-14) | one shifted row, planned | not a renumbering: one row, as M3 read it |
| clip 509 (2011-03-08) | one shifted row, planned, 46 number-only rows | one slip: stored item 30 holds item 29's words; items 25 to 27, 29, 32 and 36 around it match by text under their own numbers |
| clips 669 and 645 (2013) | one shifted row each, planned | stock expense-account lines of neighbouring items |
| clip 854 (2015-03-17) | one shifted row, planned | one slip: stored item 62 holds item 61's words; items 57 to 61 and 63 to 67 match by text |
| clips 994 and 944 (2016) | one shifted row each, planned | a stock expense line, and a clerk's line that names two items |
| clip 1275 (2020-03-24) | one shifted row, planned | items 32 and 33 are two agreements with one vendor in nearly the same words; items 29 to 32 and 34 to 36 match by text |
| clips 1616 and 1569 (2022) | one shifted row each, planned | not a renumbering, as M3 read them |

So the guard's one catch in sixteen years is right, and none of the eleven single-number meetings is a renumbering.

### 6. The waiting consent-agenda votes

Statement P3's count per year equals the listing's in all sixteen years (560, 580, 331, 420, 375, 318, 455, 421, 364, 306, 292, 253, 280, 183, 215, 62; 5,415 in all). 37 of them are consent-agenda votes; 9 stand in a meeting that holds items. For each, the meeting's plan was asked whether any row flips to `is_consent` true or a consent row that is not a heading stands after the apply:

| vote | meeting | plan | a consent row that is not a heading after the apply |
|---|---|---|---|
| 9541 | clip 470 (2010-07-06) | planned, 11 rows to change, 0 flips to true; its 2 consent rows are a heading and a row with no number | no |
| 8922, 8901 | clips 538, 541 (2011) | skipped, no agenda | no |
| 8619 | clip 567 (2012-01-24) | skipped, no agenda | no |
| 8198, 8199 | clip 611 (2012-10-02) | skipped, no agenda | no |
| 8104 | clip 624 (2012-12-04) | planned, 3 rows to change, 0 flips | no |
| 6596 | clip 833 (2015-02-24) | planned, 6 rows to change, 0 flips | no |
| 3466 | clip 1286 (2020-04-07) | planned, no row with a marker | no |

The daily consent path would link 0 of the 9 after the text apply.

### 7. The number-only measurement, on 2010

The question of the outline's section 3.3: when a bare row is given the text of the PDF's item of its number, how often is that another item's text? Measured from the readings that exist, with no new reading drawn. The usable rows are the 39 M3 counted for 2010: a blind reading of the pilot (`tuning-sample`, `tuning-sample-2`, `final-sample`) that names a true item, ruled by the operator other than `cannot tell`, not of a twin meeting, whose item is a row the production plan matches by number alone. 26 are "which item" readings and 13 are consent readings ("did the consent agenda's vote adopt item N"), in 20 meetings, every one dated 2010 and none a twin (the program prints each clip's date and class and stops otherwise before it opens a minutes file).

Step one, by program: the agenda text the plan gives the row, beside the vote's passage of the minutes (for a "which item" reading the vote's unit text and own stretch; for a consent reading the stretch of the minutes around the reader's quote, heading to heading). A dollar amount with cents or a case number shared is `right item's text`: 19 of 39 (11 which-item, 8 consent). Step two, by eye, the other 20 against the passage (`m5-number-only-by-eye.tsv` holds each verdict and its reason; the sheet with both texts is outside the repository).

| readings | rows | right item's text | another item's text | cannot tell |
|---|---|---|---|---|
| which item | 26 | 26 (11 by program, 15 by eye) | 0 | 0 |
| consent | 13 | 11 (8 by program, 3 by eye) | 0 | 2 |
| all | 39 | 37 | 0 | 2 |

37 of 39 are settled, more than the 30 the plan asks for. The rate of another item's text is 0 of 37 settled (0 of 39 of all), against the outline's proposed bar of at most 3%. No reading stands in a meeting the guard withholds (2010 has none), so the rate is the same with and without the guard. The two `cannot tell` are stock expense-account items: the agenda's text for item 35 of clip 437 and item 75 of clip 466 is the one line every expense-account item of the day carries, so the text cannot tell one from its neighbours; whichever it is, the row would hold the words its neighbours hold.

What the measurement does not cover. It is 39 rows of one year, all in meetings whose agenda file is their own. It says nothing about a meeting whose file is another meeting's (clips 256 and 243 of 2008, section 4), where every number-only row would be wrong and only the `date_differs` flag shows it; and with 0 of 37 the true rate could still be several percent (0 of 37 does not exclude a rate near 8% at the usual 95% bound).

### 8. Where the operator's sheets are

All outside the repository, because they hold stored titles and agenda text (and, the last, minutes text of 2010):

- `$RUN/out/m5-sheets/explained-sample-2008.md`, `-2009.md`, `-2011.md`, `-2014.md`, `-2015.md`, `-2020.md`: the samples for the gate, stored title beside the PDF text, 20 rows a code.
- `$RUN/out/m5-sheets/unexplained-2008.md` and the same five other years: every `gap` and `differs` row of the year beside the PDF's item.
- `$RUN/out/m5-sheets/shifted-rows.md`: the 22 shifted rows beside both PDF items.
- `$RUN/out/m5-sheets/number-only-2010.md`: the 39 readings, agenda text beside the minutes.
- `$RUN/out/lists/agenda-flags-<year>.tsv`, `consent-flips-<year>.tsv`, `explained-<year>.tsv`, `explained-sample-<year>.tsv`: the command's own lists, four a year.
