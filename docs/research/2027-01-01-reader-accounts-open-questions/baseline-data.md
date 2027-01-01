# Baseline: the data a watch can be matched on

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.


Read 2027-01-01 from `the repository` (read-only) plus 14 polite requests to docket.pub.
Time-boxed to about 12 minutes. Each claim is marked **[observed]** (I read the file or the page),
**[inferred]** (deduced, not read end to end) or **[not verified]** (ran out of time; a plan author must check).

## 1. Schema (migrations in `src/docket/migrations/`, latest is `053_vote_link_reasons.py`; 52 files, numbers 014, 017, 019 absent)

All [observed] unless marked.

- **`municipalities`** (001:5): `id, slug, name, state, county, adapter_class, adapter_config JSONB, council_type, timezone, active, created_at, updated_at`; + `master_calendar_url` (013:68), `metadata JSONB` (029:14; holds `coming_up: true` for Birmingham, 047).
- **`districts`** (001:21): `id, municipality_id, name, number`, `UNIQUE(municipality_id, name)`. No geometry, no PostGIS anywhere. Synthesis claim confirmed.
- **`council_members`** (001:30): `id, municipality_id, district_id, name, term_start, term_end, email, photo_url, active, created_at`; + `aliases TEXT[]` (050:81).
- **`meetings`** (001:44): `id, municipality_id, external_id, title, meeting_date, meeting_type, agenda_url, minutes_url, video_url, source_url, search_vector, created_at, updated_at` (trigger sets `updated_at` on every UPDATE); + `minutes_adopted_at` (009:26), `executive_summary/ai_*` (012), `start_time` (032), `is_hidden, hidden_at, hidden_by` (033), `session_kind, body_name, type_source, calendar_event_id` (038), `hidden_reason, keep_visible_at` (044).
- **`agenda_items`** (001:79): `id, meeting_id, external_id, item_number, title, description, section, is_consent, sponsor TEXT (free text, not an FK), dollars_amount NUMERIC(15,2), significance_score, consent_placement_score, search_vector, created_at`; + `topic TEXT` single value (003), `video_timestamp_seconds` (008), `summary, ai_metadata, ai_prompt_version, ai_generated_at` (012), `extracted_facts JSONB, headline, why_it_matters, source_anchor JSONB, data_quality, data_debt_priority, processing_status, ai_extraction_version, ai_rewrite_version, ai_confidence, backfill_session_id` (013:40-55). **No `updated_at` and no "first published" column on items.**
- **Extracted facts**: one JSONB document per item in `agenda_items.extracted_facts`, shape = `StructuredFacts` in `src/docket/ai/extraction_schema.py`: `funding_source` (enum), `counterparty: str|None` (**one string**), `procurement_method` (enum), `location: {ward_or_district, neighborhood, address, parcel_id}|None` (**one of each**), `action_type` (enum incl. `public_hearing_set`, `zoning`, `demolition`, `weed_abatement`), `next_steps {committee_referral, public_hearing_date (free text), public_hearing_time, comment_period_end, implementation_date}`, `parcels_affected int`, `acres_affected`. `extra='forbid'`. So an item **cannot** hold several counterparties or several addresses; a weed-abatement item listing dozens of lots gets at most one address string plus `parcels_affected`. Dollar amount is the separate column `dollars_amount`.
- **Indexes for matching**: `pg_trgm` installed (013:19). `idx_agenda_items_counterparty_trgm` GIN on `(extracted_facts->>'counterparty') gin_trgm_ops` (013:272). `idx_agenda_items_sponsor_trgm` (030:18). `agenda_items.search_vector` trigger (015:45-62): title A, headline A, description B, why_it_matters B, counterparty B, location address/neighborhood/ward/parcel C, summary D; 'english' config (stems "paving", drops stop words). No trigram index on address or neighborhood.
- **`agenda_item_search_cards`** (041:50): per item, from the transcript: `discussed, start_s, end_s, card JSONB, search_b, search_c, generated_at`.
- **`votes`** (001:115): `id, meeting_id, agenda_item_id (legacy), external_id, result, yeas, nays, abstentions, source ('video_ocr'|'minutes_text'|'api'|'manual'), confidence, header_result, needs_review, review_reason, video_timestamp, raw_text, created_at`; + `resolution_number, match_*` (008), `minutes_reader, source_page, caption, motion_text, declared_text` (050:76-80), `no_item_reason ('procedural'|'off_agenda'), vote_role` (053; `vote_role` has values `adoption, unanimous_consent, amend, substitute, defer, reconsider, consent_block, procedural, unknown` but **nothing writes or reads it yet**, per the 053 docstring). Unique OCR index `(meeting_id, video_timestamp, source) WHERE source='video_ocr'` (034:23).
- **`member_votes`** (001:138): `vote_id, council_member_id (nullable), member_name, position`. No `created_at`.
- **`vote_agenda_items`** (009:4): `vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context, provisional BOOL default true, is_manual, is_active, created_at, updated_at`, `UNIQUE(vote_id, agenda_item_id)`; + `deactivated_reason` (053). Readers filter `is_active`.
- **Transcript side** (035): `transcripts, transcript_speakers, transcript_segments, minutes_texts (+last_checked_at 036), meeting_events (source 'transcript'|'minutes', event_type incl. 'vote', agenda_item_refs INT[], start_s, page, created_at)`, `minutes_discrepancies (category incl. 'vote_outcome', severity 'material'|'minor', review_state proposed/approved/rejected/dismissed_by_model/stale, transcript_start_s, minutes_page, created_at)`.
- **Hearings** (047:30): `public_hearings (municipality_id, hearing_date, kind zoning|weed_lots|vacation|budget|other, subject, subject_key, property_count, rule_version, created_at, updated_at)`, `public_hearing_items (agenda_item_id PK, hearing_id)`.
- Others: `processing_status` per meeting (001:163 + 034), `minutes_files` (050:83), `committee_documents/committee_items` (045), `meeting_videos` (040), `city_calendar_events` (038), `coverage_entries/outlets/coverage_subject_links` (027), `agenda_item_redirects (retired_id -> survivor_id)` (052; item ids can be merged away, so a send log keyed on item id must follow redirects), `admin_users` (006). **No reader, subscriber, watch, email or send-log table exists.** Confirmed.
- **"New since last run" timestamps available**: `meetings.created_at/updated_at`, `agenda_items.created_at`, `agenda_items.ai_generated_at`, `votes.created_at`, `vote_agenda_items.created_at/updated_at`, `public_hearings.created_at`, `meeting_events.created_at`, `minutes_discrepancies.created_at`, `agenda_item_search_cards.generated_at`. Caveat [inferred]: backfills and re-reads (minutes re-read, item merge, repair_empty_agendas) insert old meetings' rows with fresh `created_at`, so "created since last run" alone will alert on history; the matcher needs a meeting-date window too.

## 2. Topics (`src/docket/enrichment/topics.py`) [observed]

11 labels in order: zoning, public_safety, public_works, budget, grants, contracts, legal, parks_culture, licensing, appointments, routine. `classify_topic` (first match wins, substring test on lowercased title+description) is what `src/docket/services/enrichment.py:50` stores in `agenda_items.topic`. **`classify_topics` (all matching labels) already exists in the same file and has no caller.** Substring keywords are crude ("park" matches "parking", "street"/"road"/"water" match most property items; "emergency" puts emergency procurement in Public Safety). Live evidence of the noise: an $2.3M affordable-housing item is labelled "Public Works" (item 63239).

## 3. Search (`docs/specs/search.md`, `src/docket/services/search_query.py`, `query.search_agenda_items`) [partly observed]

Query is parsed into units: a word goes to `plainto_tsquery`, a quoted phrase or identifier to `phraseto_tsquery`; units are OR-ed and ranked by coverage (plan `search-finds-what-was-said`), not every-word AND. There is no payee-specific path: a payee query is an ordinary ranked full-text query over `search_vector` (counterparty is weight B). The trigram counterparty index exists but I did not find search using it [not verified]. No facets (D22). This explains the "Massey" result below: unquoted words OR-rank, "paving" stems match everywhere.

## 4. Votes (`docs/specs/votes.md`) [observed from spec, code not read]

- Sources distinguished by `votes.source`: `minutes_text` (Birmingham `_ingest_votes` in `services/ingest.py`; Mobile reader with `minutes_reader='mobile'`, `source_page`), `video_ocr` (`services/video_ocr.persist_detected_votes`, carries `video_timestamp`; `result` may be `unknown` with `needs_review`), `api`, `manual`. Transcript "votes" are **not** rows in `votes`; they are `meeting_events` rows with `source='transcript', event_type='vote'`.
- Per meeting the chosen source is `minutes_text` if any unflagged minutes vote exists, else manual, api, video_ocr; `needs_review` votes are never counted. Pages use the words "official minutes" and "video OCR".
- Linking: GOALS.md Known unknowns: 6,534 of 10,520 Birmingham votes (62.1%) had an active link on 2026-12-27, but about a third pointed at headings; true baseline with heading links hidden 4,685 (44.5%) on 2026-12-28, 4,749 (45.1%) on 2026-12-29; 5,507 waiting. **More than half of Birmingham votes cannot be tied to an item, so "newly detected vote on a watched item" will miss most votes unless matching is also done on the vote's own text (`caption`, `motion_text`, `raw_text`).**
- `minutes_vs_video`: public route `minutes_vs_video_index` at `src/docket/web/public.py:414`, template `minutes_vs_video.html`, data in `minutes_discrepancies` written by the 10:00 `transcript_pipeline` task (speakers, events, comparison). Off because `MINUTES_VS_VIDEO_UI` is unset on `docket-web` until the transcript ship gate on `/admin/ai` reads "met" (decision 0032; `docs/specs/operations.md:126`). So the comparison may be running in the worker while only the public page is off [inferred; confirm in `src/docket/ai/transcripts/`]. D50 notes the models' `vote_outcome` category is remapped to `wording`; the deterministic vote check is separate. The comparison is **transcript vs minutes**, not OCR vs minutes.
- "Minutes arrive roughly 10 weeks later": [not verified] in the repo.

## 5. Hearings, feeds, coming-up [observed unless marked]

- `src/docket/services/hearings.py`: candidate items selected by SQL `title ~* 'public\s+(show\s+cause\s+)?hearing'` (line 82), then `docket.enrichment.hearings.read_hearing(title)` decides and yields date, kind, subject; stored once per hearing in `public_hearings` with links in `public_hearing_items`; `refresh_recent` is rerunnable (upserts). Rule-based on the title, not on `extracted_facts.action_type`.
- `/al/<city>/upcoming-hearings.rss` (`public.py:897`, 60-minute in-process cache): for `coming_up` cities (Birmingham) lists stored hearings by hearing date; for other cities falls back to any upcoming meeting whose title or item titles contain "hearing" (D155, a known weak test). `/coverage.rss` (`public.py:1542`) is editorial coverage. `/al/<slug>/coming-up.ics` at `public.py:1391`. There is also `/al/<city>/data-debt.rss`.
- Neighborhood schedule: `content/coming-up/birmingham/neighborhood-schedule.yaml` + `sources/`, Birmingham only; service `neighborhood_schedule.py`. **`D161` does not appear in `docs/DEBT.md`** (two greps); the neighborhood-schedule row there is `D162` (loaded on first use, not at start). The "2026 only" claim was [not verified]; the citation in the synthesis needs correcting.

## 6. Worker (`src/docket/worker/scheduler.py`, `tasks.py`, `health.py`) [observed]

APScheduler `CronTrigger` jobs, `max_instances=1`, America/Chicago. Daily order: 04:30 refresh_backfill_ratio_mv, 04:45 recast_post_meeting_ai, 05:30 city_calendar, **06:00 ingest_all**, 06:30 video_ocr, 06:45 youtube_ingest, 06:55 non_meetings, **07:00 ai_items**, 07:15 committee_documents, 08:00 ai_meetings, 08:45 resolve_member_votes, **09:00 vote_matching**, 09:30 process_badges, 09:45 briefing_facts, 10:00 transcript_pipeline, 11:00 calibration_report; every :00/:30 process_batches (Anthropic batch results, 1 to 4 h typical); 16:30/16:45/16:55 Birmingham afternoon ingest pass; Monday 05:00 repair_empty_agendas.
Pattern per task: `_do_x()` body, `task_x()` = `_safe_run("x", _do_x)` (`tasks.py:44`), registered in a name-to-function map (about line 650) which also gives `--run-once <task>`; `health.ping(task, status)` (`health.py:100`) against `HEALTHCHECK_<TASK>_UUID`, and `unmonitored_tasks()` warns at start. Advisory lock precedent: `pg_try_advisory_lock(hashtext(key))` in `_do_process_badges` (`tasks.py:278-310`). D65: seven task bodies open their own transactions; a new task must call a service. Memory: worker idles near 954 MB, OCR adds about 750 MB (GOALS.md Constraints), so a matcher must be SQL-side and streaming, not a loaded corpus.
Implication: extracted facts (counterparty, address) are written by AI stages, some through batches that land hours later. An item ingested at 06:00 may have no `extracted_facts` until a later `process_batches` tick. A matcher keyed only on `agenda_items.created_at` at, say, 10:30 will see some items without facts; it must either match on raw title/description too, or re-scan items whose `ai_generated_at` is newer than their last match pass.

## 7. Permalinks and source links

- Permalinks [observed]: `/al/<slug>/items/<id>/` (`public.py:425`), `/al/<slug>/meetings/<id>/`, transcript moment `/al/<slug>/meetings/<id>/transcript/#t-<n>`, member `/al/<slug>/council/<n>/`. Retired item ids redirect through `agenda_item_redirects`.
- Source link [observed in templates, not traced]: built from `agenda_items.source_anchor` JSONB by `templates/partials/source_anchor_button.html` (url validated against an allowlist, `web/source_security.py`); falls back toward meeting-level `agenda_url` / `minutes_url` / `video_url`. Which items lack a source link, and how many: [not verified].

## 8. DEBT rows that bear on this (`docs/DEBT.md`) [observed, first 230 to 700 chars of each]

D7 web modules running SQL (auth.py among them); D12 about 7,500 Birmingham consent items skipped as `no_agenda_text` (no facts to match); D14 no CSRF on admin POST routes outside admin_transcripts; D22 search has no facets; D26 no manual vote-link UI; D50 `vote_outcome` discrepancy category remapped; D59 items on cancelled meetings counted twice (they reappear on the next agenda, so a naive alert fires twice); D64 briefing_facts has no Healthchecks check; D65 worker tasks opening transactions; D66/D67 unresolved member votes and roster term gaps (council-member watches by id miss rows with NULL `council_member_id`); D87 search follow-ups unbuilt (cross-meeting matter linking, spelling variants); D155 two notions of upcoming hearing; D162 neighborhood schedule loading; D197 no limit on minutes-viewer request rate (narrower than "zero rate limiting", though nothing else limits either, [inferred]); D256 wrong vote links named and unwritten. No row mentions payee or counterparty normalisation [observed by grep].

## 9. Counts recorded in the repo

- Votes: 10,520 Birmingham votes; link counts above (GOALS.md Known unknowns).
- 359 attached recordings on 2026-11-05 (D97). About 7,500 skipped consent items (D12). 76% of minutes member votes unresolved before the resolver (D64).
- DB size 440 to 460 MB of a 1 GB volume: the synthesis says so; GOALS.md confirms only the 1 GB cap. Item and meeting totals, and the share of items with counterparty or address extracted: **[not verified], I found no recorded figure in the time available.** This share is the single most important unknown for the matcher and needs one production query.

## 10. Live site (14 requests, all 200, 2027-01-01)

- `/`, `/al/birmingham/`, `/al/birmingham/meetings/3873/`, items 70432, 70121, 70431, 63241, 63239, 63224, 62974, two searches, two RSS feeds.
- Item pages render a fact strip: "Counterparty", "Funding source", "Action type", "Location", "Public hearing", amount with tier, one topic label, and a "From the video" transcript excerpt with timestamp. Of 7 item pages: counterparty shown on 3 (62974 BJCTA, 63239 Woodlawn Foundation, Inc., 63241 Woodlawn High School Alumni, Inc.); location shown on 2, and both are neighborhood names ("South Woodlawn", "Woodlawn") in the Location slot, not street addresses; funding source "Unknown" on 2 of 7. Procurement method not seen on any.
- Inconsistency seen: item 70121 shows extracted "Public hearing: 2027-04-06" while its own transcript excerpt says "we've set that hearing for January 12th". An alert quoting the extracted date would have been wrong. Hearing dates in search cards appear both as `2020-08-18` and as "November 17, 2020" (free text, as the schema says).
- Every item page fetched contains the same Granicus link `AgendaViewer.php?view_id=2&event_id=2725` although the items are from meetings of Oct 20, Nov 24, Dec 8 and Dec 22. I did not work out whether that is page chrome or a wrong per-item source link. **[needs checking before any email carries a source link]**
- Search "Massey Asphalt Paving" (unquoted, all cities): 20 results; first is the true match (2026-03-03, item #20, "Massey Asphalt Paving, LLC", $834,613.12); the following are Norris Paving & Asphalt, Mid-South Paving, Dunn Construction, Veterans Landscaping. Synthesis claim confirmed. Counterparty strings carry legal suffixes and city tails ("Dunn Construction Company, Inc., Birmingham"); one is truncated garbage ("5th").
- Search "3rd Avenue South": 20 results, mostly 14th/18th Street South vacations that mention 3rd Avenue as a cross street, one true address ("4918 3rd Avenue, South", note the comma), and a 2nd Avenue South event. Location strings are free prose ("18th Street South (between 3rd Avenue South and 4th Avenue South), 3rd Avenue South (between 17th Street South)").

## What a matcher can rely on today

- Stable integer ids and permalinks for cities, meetings, items, members; `agenda_items.created_at`, `votes.created_at`, `public_hearings.created_at` as change markers [observed].
- `agenda_items.search_vector` (GIN) covering title, description, counterparty and location; `pg_trgm` installed with a trigram index on counterparty [observed]. Phrase matching (`phraseto_tsquery`) is already available and is the cheap fix for the "paving" noise.
- A deterministic, rerunnable hearing store (`public_hearings`, `public_hearing_items`) for Birmingham [observed].
- `votes.source` cleanly separates official minutes from video OCR; `needs_review` marks doubtful rows; `member_votes.council_member_id` for resolved names [observed].
- `classify_topics` already returns every matching topic; only storage is single-valued [observed].
- Worker task pattern with Healthchecks ping, `--run-once`, and an advisory-lock precedent [observed].

## What is missing

- Any reader, watch, email, send-log or suppression table; any email library or provider [observed absent].
- Normalised payee entity; counterparty is one free-text string per item with suffix and spelling variants [observed].
- Structured addresses: one free-prose `location.address` per item, neighborhoods sometimes in the same slot, no street/number split, no multi-property lists [observed].
- District geometry and any geocoding [observed absent].
- Multi-topic storage [observed].
- Item-level `updated_at` or "facts arrived at" marker other than `ai_generated_at` [observed]; a guard against backfilled rows with fresh `created_at` [inferred].
- Vote-to-item links for about 55% of Birmingham votes; `vote_role` (procedural vs adoption) column exists but is unwritten [observed from GOALS.md and 053].
- An OCR-vs-minutes vote comparison: the existing comparison is transcript-vs-minutes and its public page is off [observed/inferred].
- Measured coverage of extracted facts (share of items with counterparty/address) [not verified].
- Hearings outside Birmingham (D155); neighborhood schedule outside Birmingham [observed].

## Cheapest hook points

1. A new worker task `match_watches` registered in `scheduler.py` after `briefing_facts` (09:45), e.g. 10:30, calling one function in a new `src/docket/services/` module; wrap with `_safe_run`, add `HEALTHCHECK_MATCH_WATCHES_UUID`, copy the `pg_try_advisory_lock` block from `_do_process_badges`. A second pass after the 16:30 afternoon ingest is optional.
2. Matching in SQL against `agenda_items.search_vector` with `phraseto_tsquery` for company and street watches, plus `similarity()` on `extracted_facts->>'counterparty'` using the existing trigram index; no new index needed for a first version.
3. Candidate window: items with `created_at` or `ai_generated_at` after the watch's last-matched mark AND `meetings.meeting_date` within a recent window, joined through `agenda_item_redirects`; idempotency by a unique `(watch_id, agenda_item_id, kind)` row in a send log.
4. Hearing alerts: read `public_hearings` rows with `created_at` after the mark (already deduplicated per hearing).
5. Vote alerts: `votes.created_at` after the mark, `needs_review = false`, via active `vote_agenda_items`; label from `votes.source`. Correction alerts: compare a later `minutes_text` vote on the same item with the earlier `video_ocr` row directly (result, tally, member positions) rather than waiting on `minutes_discrepancies`.
6. Topic watches: store `classify_topics` output (new array column or side table) in `services/enrichment.py:50`.
7. Council-member watches: `member_votes.council_member_id` and `agenda_items.sponsor` (free text, trigram-indexed).

