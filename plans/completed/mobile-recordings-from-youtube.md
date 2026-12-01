# Mobile's council and pre-council recordings come from the city's YouTube channel

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub holds, for the City of Mobile, only what the city's CivicClerk portal publishes: agendas with their items, and minutes, from which every Mobile vote is read. It holds no recording of any Mobile meeting, so a reader of a Mobile meeting page cannot watch the meeting, and nothing that is built on recordings (transcripts, search over what was said, the city page's "Said at the meeting") can exist for Mobile.

The city records its meetings. Its website's livestream page (`https://www.cityofmobile.gov/government/city-council/livestream/`, read by the author on 2026-11-30) links one YouTube channel, "City of Mobile, AL", channel id `UCdLrEwf3ewSNmCNm21fVfNg`, and that channel carries a recording of every council meeting and of every pre-council session (the council's conference-room session held before the meeting on the same day), posted the day after, beside committees, the Planning Commission and the Board of Adjustment.

After this work, a Mobile council meeting on docket.pub carries its recording: its page shows a "Watch on YouTube" link marked "city channel". Each pre-council session becomes a meeting of its own, labelled "Council work session", whose page links its recording and says the city's YouTube channel titles it. Committee, planning and board recordings are deliberately not brought in for Mobile yet. Birmingham, which already reads its council's YouTube channel, behaves as it does today.

Three things existing code does would go wrong the moment a second row appears on a Mobile meeting date, and this plan mends each before it turns the channel on. The minutes reader pairs a minutes file to a meeting only when the city has exactly one meeting row on the file's date, so a pre-council row on the same Tuesday would stop every new minutes file from pairing and Mobile's votes would stop arriving. The matcher that attaches a recording would attach a pre-council recording to the council meeting itself, because it reads both titles as the council's regular meeting. And the title reader accepts only numeric dates such as `11.24.26`, while Mobile writes "November 24, 2026", so today it reads four of the channel's 1,724 titles.

How to see it working: the tests named in Validation and Acceptance, most of which fail on today's code; and, after the merge and a deploy, the operator's dry run and write of `scripts/backfill_youtube_meetings.py --city mobile --since 2021-11-01`, whose expected counts this plan states from a saved listing of the channel, followed by the operator's look at two pages.

This is the first of three pieces of work the operator asked for on 2026-11-30 so that Mobile's city page can come to resemble Birmingham's: "let's get the meetings first, then work on the display stuff". Its successors, neither written yet, are a plan that has the transcriber serve Mobile and a plan for Mobile's city page.

## Progress

- [x] (2026-11-30 19:50Z) M1: a Mobile minutes file pairs to the one meeting the city's own system has on its date, whatever `yt-` rows share that date, and a date whose only row is a `yt-` row is `no_meeting`; a test in `tests/integration/test_youtube_sync.py` states what the YouTube pass does today with a meeting made from a committee's minutes; the new tests of `tests/integration/test_minutes_votes.py` were committed before the code with three of them failing, and `./tools/verify` exits zero.
- [x] (2026-11-30 20:08Z) M2: a channel title is read when its date is written out ("November 24, 2026", "January 7th, 2020") or separated by spaces ("1 14 25") as well as dotted or slashed, and a title that names a pre-council session classifies as the council's work session while a regular meeting's title that mentions one stays regular; the tests read the two saved channel listings under `tests/fixtures/youtube_channels/` and print the counts this plan states, and `./tools/verify` exits zero.
- [x] (2026-11-30 20:28Z) M3: the YouTube pass keeps a pre-council recording apart from the council meeting (it attaches to a work-session row of the day or becomes a `yt-` row of its own, is never chosen for a regular council recording, and is never absorbed), a city whose metadata lists `work_session` in `youtube_create_at_once` gets that row on the first run with no three-day wait, and a city whose metadata lists `youtube_meeting_types` has recordings of every other body reported `left_out` and not stored; the new tests of `tests/integration/test_youtube_sync.py` were committed before the code, and `./tools/verify` exits zero.
- [x] (2026-11-30 20:57Z) M4: migration `051_mobile_youtube_channel` gives Mobile its channel id, `youtube_meeting_types` of `council` alone, `youtube_create_at_once` of `work_session` alone and `youtube_channel_owner` `city`; the meeting page names the channel by its owner ("city channel" for Mobile, "council channel" for Birmingham as today); the public list of meetings with video and no transcript lists only cities the transcriber serves; and `./tools/verify` exits zero.
- [x] (2026-11-30 21:17Z) M5: the documents say what now runs: `docs/specs/meeting-types.md`, `docs/specs/civicclerk-ingest.md`, `docs/specs/operations.md` and `docs/runbooks/cron-worker.md` state the new rules, records under `docs/decisions/` hold the durable ones, `docs/DEBT.md` loses row `D84`, restates row `D136`, gains one dated sentence on rows `D101` and `D93`, and gains the operator's row and the rows for what this plan left out, and `./tools/verify` exits zero.

## Surprises & Discoveries

As authored on 2026-11-30, nothing has been executed, so no milestone has a surprise to record. What the author met while researching is in Context and Orientation and in the Decision Log.

- Observation (M1): what the YouTube pass does with a meeting made from a committee's minutes is what the author read from the code. The `cdoc-` row and the recording of the same committee and day stay two rows: the first run reports one `create` and no `attach`, the `cdoc-` row holds no recording, a `yt-` row holds it, and a second run reports one `skip_seen` and no `absorb`. M5 restates debt row `D136` from this.
  Evidence: `test_a_recording_gets_its_own_row_beside_a_meeting_made_from_the_committees_minutes` in `tests/integration/test_youtube_sync.py` passes on the code as it stands, and fails with `['attach'] == ['create']` when the `calendar` condition of `_named_rows` is taken out of a copy.

- Observation (M1): the session's first attempt at the removal "the whole `yt-` condition" was malformed and its result is discarded. It deleted the condition's source line together with the comma that ended the statement's string, so the statement and its parameters became one expression; 50 tests of `tests/integration/test_minutes_votes.py` failed with status `error`, which measured the broken copy and not the rule. The removal was made again by replacing the condition with `TRUE`, and that run is the one in Artifacts and Notes.
  Evidence: first attempt `50 failed, 49 passed`; second `3 failed, 96 passed`, the three being the tests committed failing.

- Observation (M2): the pre-council pattern as the plan gives it asks for no separator after "pre", so a title that writes the phrase as one word ("City Council Premeeting", "Mobile City Precouncil Meeting") is a work session too. No line of either saved listing is read differently for it (the counts over both listings are the plan's), and the session kept the pattern as given and pinned the reading in `test_the_phrase_may_be_written_as_one_word`.
  Evidence: the session's first version of `test_a_word_that_only_begins_with_pre_is_not_a_pre_council` asserted "Council Premeeting Notes" is regular and failed on the new code with `'work_session' == 'regular'`.

- Observation (M2): two assertions of the tests committed failing in `b604b89` were the session's mistakes about the code and not the rules, and both are corrected in the commit that holds the code. "City Council Preliminary Budget Meeting" was asserted regular and is a budget hearing on any code (it holds "budget meeting"); the title is now "City Council Preliminary Meeting". "Council Premeeting Notes" is the entry above. So `b604b89`'s `41 failed` holds one failure (`test_a_word_that_only_begins_with_pre_is_not_a_pre_council`) that is not a before state of M2's rules; the other 40 are.
  Evidence: at `b604b89` that test failed on `classify_title("City Council Preliminary Budget Meeting").session_kind == "regular"`; a first run of the same file, before the commit, printed `42 failed` with `label_for` called without its `title` and `cancelled` arguments, also the session's slip, mended before the commit.

- Observation (M2): three clauses of the pre-council rule were free under the tests as first written, and the removal check found them: the rule's place before the budget and special tests, and the word boundary at each end of `_PRE_COUNCIL`. Each now has an assertion (`test_a_pre_council_title_is_a_work_session_before_it_is_special_or_a_budget_meeting`, `test_the_phrase_is_whole_words`), added after `b604b89`.
  Evidence: Artifacts and Notes, the removal check of M2.

- Observation (M3): two clauses of the matching were free under the tests committed failing in `dc5723f`, and each got a test after that commit: the `blocked` value a pre-council recording with no row is given (`test_a_pre_council_recording_with_no_row_is_blocked_like_any_council_recording`), and the rule that a work-session row a pre-council recording has taken is no longer a candidate of the committee rules (`test_a_work_session_row_a_pre_council_recording_took_is_no_committees_candidate`). The session wrote both tests before it ran the removal check, then ran those two removals with the two tests deselected to see that nothing else held them.
  Evidence: with the two tests deselected, each removal printed `51 passed, 2 deselected`; with them, `1 failed, 52 passed` each (Artifacts and Notes, the removal check of M3).

- Observation (M3): one of the session's 23 removals was malformed and measures nothing. "An empty list leaves everything out" replaced `if brought_in:` with `if brought_in is not None:`, but `_listed` gives an empty set for an absent key as for an empty list, so the altered copy left every recording of every city out and 39 tests failed, Birmingham's among them. The code has no clause that tells an empty list from no list (both are the empty set), so there is no such removal to make; `test_a_city_with_no_list_of_bodies_brings_in_every_one` states both cases.
  Evidence: `39 failed, 14 passed` for that copy, against one to eight failures for each of the other 22.

- Observation (M4): a Mobile council row whose label differs from its stored title only by a capital letter ("City Council meeting" beside "City Council Meeting") prints the provenance sentence "The city's archive lists this recording as “City Council Meeting”." whether or not it holds a recording. The row's title is the CivicClerk portal's name for the event, not a recording's. This is what the page did before this milestone (the sentence is printed for any row whose source is not on YouTube and whose label is not its title) and M4 does not change it; it is a thing for M5's row of known misreadings or for the successor plan for Mobile's pages.
  Evidence: the failing run of `test_a_mobile_row_a_recording_named_says_the_citys_recording_names_it` at the tests-first commit printed the paragraph `The city's archive lists this recording as “City Council Meeting”. The council's YouTube recording names it.`

- Observation (M4): one case of the tests committed failing in `f9d5ac4` was the session's mistake and is corrected in the commit that holds the code. `test_an_owner_that_is_not_city_reads_as_the_council[None]` built its "no key" metadata from the city's metadata as the fixture found it, which holds no owner before the migration and holds `city` after it, so on the new code the case ran with the key present and failed. The case now takes the key out. It passed at `f9d5ac4` only because no migration had yet given Mobile the key.
  Evidence: on the new code, before the correction, `1 failed, 43 passed`, the assertion being the rail's `council channel` line absent.

- Observation (M4): the first pass of the removal check contaminated its own database, and seven of its results are discarded. The removals were run in a loop on one throwaway database; "the up for every city" and "the down for every city" write to Birmingham's metadata, and the tests put back Mobile's alone, so every later run in the loop began with Birmingham holding Mobile's channel id and owner and failed five of the file's existing Birmingham tests for that reason (`6 failed, 38 passed` for each of the four "the down keeps a key" removals, with `'UCdLrEwf3ewSNmCNm21fVfNg' == 'UCxKV8MgjDbqw9PMGTsF_NUw'` among the lines). Those seven were run again with `tools/test-db` rebuilding the database before each, and a run with nothing removed on a fresh database then printed `44 passed`.
  Evidence: second pass, `1 failed, 43 passed` for each of the four, the one being `test_051_down_removes_the_four_keys_and_leaves_the_rest`.

- Observation (M4): the session's first draft of the migration's up wrapped the metadata in `COALESCE(metadata, '{}'::jsonb)`; the column is `NOT NULL` (migration 029), so the wrapper could never act and no test could hold it. It was taken out before the commit, and the statement has the form of migration 040's.
  Evidence: `src/docket/migrations/029_municipalities_metadata.py`, `ADD COLUMN IF NOT EXISTS metadata JSONB NOT NULL DEFAULT '{}'::jsonb`.

- Observation (M4): the first closing `./tools/verify`, at `7519f56`, exited 1 on one test outside the files the plan names. `tests/integration/test_040_migration.py::test_040_up_adds_table_column_constraint_and_metadata` rolls back migration 040 alone, applies it again and then counted the cities whose metadata holds `youtube_channel_id`, asserting one, "only Birmingham carries a channel". With migration 051 applied Mobile holds the key throughout, so the count is two. The plan's search for prose and tests that state a rule it changes did not find this assertion. It now lists the two cities by slug (Decision Log); the other five checks of that run passed.
  Evidence: `FAILED tests/integration/test_040_migration.py::test_040_up_adds_table_column_constraint_and_metadata`, `tests/integration/test_040_migration.py:88: AssertionError`, `1 failed, 1211 passed`, `verify: 1 of 6 checks failed in 345s.`

- Observation (M5): the plan's search for prose that states a rule it changes missed four things, each found by a search this session made before or while editing. Two documents cite the retitled section of `docs/specs/meeting-types.md` by its old title (`docs/birmingham/01-sources.md`, `docs/specs/video-links.md`); `docs/specs/committee-documents.md` repeated row `D136`'s "is not tested"; and Birmingham's undo in `docs/specs/operations.md` deleted every YouTube row of `meeting_videos` whatever its city. Each is mended by one sentence (Decision Log).
  Evidence: `grep -rn "council's YouTube channel\"" docs src skills AGENTS.md ARCHITECTURE.md GOALS.md` printed three lines (the two above and the paragraph of `docs/specs/operations.md` the plan names); `grep -n 'D136\|D101' -r docs/specs docs/runbooks docs/birmingham ARCHITECTURE.md src` printed `docs/specs/committee-documents.md:71` beside the lines of `docs/specs/meeting-types.md` and `docs/specs/video-links.md`.

## Decision Log

- Decision: for Mobile the pass brings in council recordings and pre-council recordings only; committees, the Planning Commission, the Board of Adjustment and every other body on the channel are left out.
  Rationale: the operator's choice on 2026-11-30, asked which recordings to bring in: "Council + pre-council (Recommended)". docket.pub has no Mobile rows for those bodies, so each of their recordings would become a meeting with no agenda, no minutes and no votes; the council's are the ones the rest of the site is about.
  Date/Author: 2026-11-30, the operator, recorded by the plan author.

- Decision: this plan ends at recordings linked on Mobile's meeting pages. Transcripts for Mobile are a successor plan.
  Rationale: the operator's choice on 2026-11-30: "Recordings first, transcripts next (Recommended)". The transcriber is written for one city in six places (`mu.slug = 'birmingham'` in four statements of `transcriber/transcriber/db.py`, the prompt lead `Birmingham City Council.` and its vocabulary in `transcriber/transcriber/prompt.py`), and the worker's transcript stages claim Birmingham alone (`src/docket/ai/transcripts/pipeline.py`, `cards.py`). None of that is touched here.
  Date/Author: 2026-11-30, the operator, recorded by the plan author.

- Decision: a minutes file pairs to the one meeting on its date whose `external_id` does not begin `yt-`. Rows the YouTube pass created are not counted and are never paired to.
  Rationale: a `yt-` row is a recording with no documents; minutes are the city's record of the meeting its own system lists. Counting only rows that are not `yt-` keeps the rule "exactly one meeting, or `no_meeting`" for the rows it was written about. The alternative, excluding work-session rows, would also exclude a work session the city itself lists and publishes minutes for. A file is read once (a later run reads only files never read, files read under an older `READER_VERSION`, and `error` rows with attempts left), so a file that met a second row would stay `no_meeting` for good, and a raised `READER_VERSION` would unpair every paired file on such a date and delete its votes; the fix has to precede the first `yt-` row, which is why it is M1.
  Date/Author: 2026-11-30, plan author.

- Decision: the pre-council reading lives in the shared title classifier (`_session_kind` in `src/docket/adapters/_helpers.py`), and it is narrow: a title is a work session when it holds a pre-council phrase and, with every such phrase taken out, no longer holds the words "council meeting".
  Rationale: the type ladder (`resolve_and_store` in `src/docket/services/meeting_types.py`) classifies every row from its stored title after each pass, so a rule held only in the YouTube module would be undone on the row's next resolve. A loose rule ("the title mentions pre-council") is wrong for Birmingham: the development database holds three regular council meetings titled like "Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W.", which a loose rule would relabel work sessions and so drop from every count of council meetings. Under the narrow rule those three stay regular, none of the 129 distinct titles in the development database changes, none of the 1,050 readable titles of Birmingham's channel changes, and 334 of Mobile's readable titles become work sessions (the author's script, Artifacts and Notes). One Mobile title is read wrongly by it and is accepted: "City Council Meeting Pre-Council Meeting April 27, 2022" (video `EqHn77En6k4`, the only such line of the listing) stays regular. docket.pub has no Mobile meeting on 2022-04-27, so the backfill makes it a `yt-` row labelled "City Council meeting"; the operator's steps set that row to a work session by hand.
  Date/Author: 2026-11-30, plan author.

- Decision: a pre-council session is stored as `meeting_type` `council`, `session_kind` `work_session`. No value is added to either vocabulary.
  Rationale: the operator chose "each pre-council session becomes a video-only work-session row". `work_session` is already a session kind with a label ("Council work session"), and the opener of the city page already leaves work sessions out of "the council met". A new kind would need a migration of two CHECK constraints and an answer from every reader of the column for no difference a reader of the site would see.
  Date/Author: 2026-11-30, plan author.

- Decision: which bodies a city's pass brings in is a list in the city's metadata, `youtube_meeting_types`, holding values of `meetings.meeting_type`. A city without the key brings in every body, as today.
  Rationale: Birmingham must not change, and the pass already reads the city's metadata for its channel id. A recording left out by the list is reported (`left_out`), never dropped in silence, so the daily count line and the backfill's output show what the choice costs.
  Date/Author: 2026-11-30, plan author.

- Decision: both of the date shapes debt row `D84` names are taken (the date written out, and the date separated by spaces), though Mobile needs only the first.
  Rationale: `D84`'s trigger is "the next change to `parse_title`", and this plan changes it. On the saved listing of Birmingham's channel the two shapes make 69 more titles readable (59 written out, 10 spaced), none of them published in the last 30 days, so the daily task reads nothing new; they reach production only when the operator re-runs Birmingham's backfill, which is a step of the operator's row.
  Date/Author: 2026-11-30, plan author.

- Decision: debt row `D136` is answered by a test that states what happens today between a meeting made from a committee's minutes (external id `cdoc-…`) and the YouTube pass, and the behaviour is not changed. Debt row `D101` (a video removed from YouTube keeps its links) is deferred again.
  Rationale: `D136`'s trigger is "the next plan touching `youtube_meetings.py`, which adds the test first". Reading the code, such a row is neither a named row (its `type_source` is `title`, not `calendar`) nor a candidate row (it has a body name), so a recording of the same committee and day gets a `yt-` row of its own and the committee is listed twice that day; the test pins that, and the row is restated with what was observed. `D101` asks the pass to notice a stored video the channel no longer lists; that needs a second read of the channel per stored video or a full listing every run, which is its own design, and no dead link has been reported. M5 writes the dated sentence on the row.
  Date/Author: 2026-11-30, plan author.

- Decision: a review of this plan on 2026-11-30 (the operator's, before any milestone ran) changed four rules and two of the operator's steps. `_find_date` passes over an impossible date and keeps looking. A pre-council recording that meets several work-session rows is reported `ambiguous` and stored nowhere. `_pair`'s condition counts a row with no `external_id`. The undo statement for `meeting_videos` names its provider. The operator sets two rows by hand after the backfill, and the steps state what the runs cost in API quota.
  Rationale: each was checked before it was taken. Falling through reads every title of the two saved listings as stopping does (0 of 1,724 and 0 of 2,057 differ), so it costs nothing and protects a title that carries a dotted number before its date. A third row on a date is worse than a line in the report, and `ambiguous` is the action the pass already has for a day it cannot pair. `meetings.external_id` is nullable (migration 001). The review also found that the Artifacts table quoted the misread title with a date no line of the listing has; it now quotes the real line, of 2022-04-27, a date with no meeting on docket.pub.
  Date/Author: 2026-11-30, plan author.

- Decision: three things the same review raised are left as they were. `TRANSCRIBED_SLUGS` stays a tuple in code, not a metadata flag. `youtube_channel_owner` stays one known value, `city`, with everything else read as `council`. A date written with hyphens ("8-31-21") stays unread.
  Rationale: The transcriber's own filter is a literal in its code, so a flag in metadata would let the public list claim a city the transcriber does not serve; the successor plan changes both together. The owner's word is printed inside sentences, so a value read straight from metadata would put unreviewed text on a public page; a second owner is one line when a city needs it. Hyphens separate ranges and document numbers as well as dates, one line of Mobile's listing uses them, and it is a committee's, left out for Mobile anyway.
  Date/Author: 2026-11-30, plan author.

- Decision: a Mobile pre-council recording becomes its row on the first run that reads it, with no three-day wait. The rule is a list in the city's metadata, `youtube_create_at_once`, holding values of `session_kind`; a council group whose kind is in the list skips the wait in `create_or_defer`. Mobile's list is `work_session`. A city without the key waits as today.
  Rationale: the operator's choice on 2026-11-30, after the review raised the lag: "yes, skip the three-day wait for pre-council recordings". The wait exists so that a row from the city's own system can arrive before a `yt-` row is made; Mobile's CivicClerk portal lists no pre-council session, so for those recordings it buys nothing and would show each one three days after the same day's council recording. It is a per-city list and not a rule for every work session because Birmingham must not change: its Granicus source can list a work session, and M3 keeps work-session rows out of absorption, so a `yt-` row made at once there could stand beside the city's own row for good. A recording that finds a work-session row still attaches to it; only the creation is hastened.
  Date/Author: 2026-11-30, the operator, recorded by the plan author.

- Decision: the backfill for Mobile reads uploads published since 2021-11-01.
  Rationale: that is Mobile's `backlog_floor`, the date the present council was seated and the earliest date the minutes reader pairs. Earlier Mobile rows are known to be poor (debt row `D186`: at least one stores another meeting's items), and before 2017-11-21 there are none, so earlier recordings would mostly become `yt-` rows with nothing beside them. The script can be run again with an earlier date.
  Date/Author: 2026-11-30, plan author.

- Decision: `src/docket/worker/tasks.py`, `src/docket/web/public.py` and `src/docket/services/briefing.py` are not edited.
  Rationale: the task already runs for every active city whose metadata names `youtube_channel_id` and prints every count the report holds, so it needs no change; its docstring's "Birmingham only at first" stays true as history. Debt rows `D34`, `D36`, `D46`, `D65`, `D111`, `D121` and `D177` name `tasks.py`, and the city page's list of recent meetings (`briefing.py`) is the successor plan's subject.
  Date/Author: 2026-11-30, plan author.

- Decision: the work is five milestones: what a second row on a date would break, the title reading, the matching, the switch-on with its reader surfaces, and the documents.
  Rationale: each leaves the repository coherent. M1 to M3 change rules while no Mobile recording can yet be read (the city's metadata has no channel id until M4's migration), so each is shown by tests alone; M4 turns the channel on only after all three hold. Each session runs `./tools/verify` at its start and its end and runs the removal check `skills/plan-execute/SKILL.md` asks of new rules.
  Date/Author: 2026-11-30, plan author.

- Decision (M1): the `cdoc-` row of the `D136` test is built with the file's helper `_row` and its `video_url` then set to NULL.
  Rationale: `_row` gives every row a Granicus clip address, and a meeting made from a committee's minutes has no clip. The plan gives the row's ids, title, type, body name, source and "no length" and is silent on `video_url`; the row is made as such a row is. Neither `_named_rows` nor `_committee_candidates` reads the column, so the outcome does not turn on it.
  Date/Author: 2026-11-30, M1's session.

- Decision (M1): the opening `./tools/verify` was run and not read from the plan.
  Rationale: `git diff --stat 59a487b HEAD -- . ':(exclude)plans'` printed the four fixture files under `tests/fixtures/youtube_channels/` (4,388 insertions), so the tree was not the one the author's baseline measured. The run exited 0; its totals are in Artifacts and Notes.
  Date/Author: 2026-11-30, M1's session.

- Decision (M2): the opening `./tools/verify` was not made; it is read from the plan.
  Rationale: the plan names `748b199` as the commit M1's closing run passed on. Before any edit, `git status --short` printed nothing and `git diff --stat 748b199 HEAD -- . ':(exclude)plans'` printed nothing, so only the plan file differs from the tree that run measured (`skills/plan-execute/SKILL.md`, Execute). The closing run of M2 is made.
  Date/Author: 2026-11-30, M2's session.

- Decision (M2): the tests go beyond the examples the plan lists, with rules the plan states and titles the session wrote: an impossible date passed over within a pattern and from one pattern to the next, the order of the three patterns shown by a title that holds two shapes, the weekday taken only before a date written out, and a spaced date not cut from a longer number.
  Rationale: on the two saved listings stopping at an impossible date and passing over it read every title alike, and no listed title holds two shapes, so the listings alone cannot tell those rules from their absence; the removal check needs a title that can. Each such title is marked in the test as written for the purpose.
  Date/Author: 2026-11-30, M2's session.

- Decision (M2): a committee's title that holds a pre-council phrase keeps its body and takes the kind (`Finance Committee Pre-Meeting` reads `committee`, `work_session`), as "Parks and Recreation Work Session" reads `board`, `work_session` today.
  Rationale: the plan puts the rule in `_session_kind` and leaves `_meeting_type` unchanged, so this follows from it; the test `test_a_committees_pre_meeting_keeps_its_body` states it so a later change is seen. No line of either listing is such a title (Mobile's groups hold no `committee/work_session`).
  Date/Author: 2026-11-30, M2's session.

- Decision (M3): the opening `./tools/verify` was not made; it is read from the plan.
  Rationale: the plan names `d7b9042` as the commit M2's closing run passed on. Before any edit, `git status --short` printed nothing and `git diff --stat d7b9042 HEAD -- . ':(exclude)plans'` printed nothing, so only the plan file differs from the tree that run measured (`skills/plan-execute/SKILL.md`, Execute). The closing run of M3 is made.
  Date/Author: 2026-11-30, M3's session.

- Decision (M3): the tests go beyond the cases the plan lists, with rules the plan states: the `youtube_create_at_once` list holds any session kind and hastens a council recording only (`test_the_list_is_of_session_kinds_and_only_a_council_recording_is_hastened`); a work-session row that holds a recording is not offered another; a work-session row taken in this run is not taken twice; a work-session row that arrived later absorbs no regular council recording (the second half of the absorption rule, where the plan's case shows the first); an empty `youtube_meeting_types` list is no list; a council recording is still brought in beside the two left out; and `ACTIONS` ends with `left_out`.
  Rationale: each is a clause of Plan of Work, M3, that the listed cases leave free, and the removal check would find each unpinned. Each such test's docstring says the session wrote it.
  Date/Author: 2026-11-30, M3's session.

- Decision (M3): the Mobile fixture of `tests/integration/test_youtube_sync.py` takes every `youtube_` key out of the city's metadata before it sets `youtube_channel_id` `UCfake`, and puts the whole metadata back afterwards.
  Rationale: M4's migration gives Mobile `youtube_meeting_types` and `youtube_create_at_once`. A fixture that only added the channel id would, from M4 on, run the wait test and the no-list test under Mobile's real lists and fail them.
  Date/Author: 2026-11-30, M3's session.

- Decision (M3): a work-session row that a pre-council recording may attach to is any visible work-session row of the day with no YouTube recording and not claimed in this run, whether or not `_committee_candidates` also lists it; and once the pre-council recordings are placed, a row one of them took is dropped from the committee rules' candidates for the rest of the day.
  Rationale: Plan of Work gives the rows a pre-council recording looks at and does not say what happens when one of them is also a committee candidate (a council-typed row with no agenda items and no minutes link beside a council row with items, which a work session the city lists can be). The plan's words are taken as written, so the recording joins the row whose kind says it is the work session; the alternative, leaving candidates out as `council_rows` does, would send the recording to `create_or_defer`, and on a Mobile day (no stored lengths) report it `no_duration` for good. Without the second half the same row could take a committee recording too in the same run, because the candidates are listed before the council recordings are placed. For a city with no pre-council recording nothing changes: the filter only removes rows this run claimed, and before this milestone no council recording could claim a candidate.
  Date/Author: 2026-11-30, M3's session.

- Decision (M3): the `ambiguous` line of a pre-council recording reads `<_describe(group)>: several work-session rows: <external ids, comma separated>`, the warning logged is `youtube <date>: ambiguous pre-council recording <video id>; work-session rows: <ids>`, and the date is added to `ambiguous_days` once. In `_Run.day` the regular council groups are placed first and the pre-council groups after them, each set in the listing's order, so a day's report lines are in that order.
  Rationale: the plan gives the line's two parts and not the words between them, and gives no order between the two sets. Placing the regular recordings first keeps their lines where they are today.
  Date/Author: 2026-11-30, M3's session.

- Decision (M3): `_Run.__init__` takes the city's `youtube_create_at_once` as a sixth argument, a set of session kinds defaulting to empty, and two module helpers are added: `_is_work_session(row)` and `_listed(metadata, key)`, which reads a metadata list as a set and gives the empty set for an absent key, an empty list, or a value that is not a list.
  Rationale: the plan says the list is "read once in `sync_city`" and passed to no named place; `_Run` already carries what a run needs. A value that is not a list is read as no list, so a mistyped key brings in everything and hastens nothing, which is the city's behaviour before the key.
  Date/Author: 2026-11-30, M3's session.

- Decision (M4): the opening `./tools/verify` was not made; it is read from the plan.
  Rationale: the plan names `b92593f` as the commit M3's closing run passed on. Before any edit, `git status --short` printed nothing and `git diff --stat b92593f HEAD -- . ':(exclude)plans'` printed nothing, so only the plan file differs from the tree that run measured (`skills/plan-execute/SKILL.md`, Execute). The closing run of M4 is made.
  Date/Author: 2026-11-30, M4's session.

- Decision (M4): the migration keeps the number 051.
  Rationale: after `git fetch origin main`, `git ls-tree --name-only origin/main src/docket/migrations/` ends at `050_minutes_votes.py`, so 051 is free there, as Plan of Work, M4, asks the session to check.
  Date/Author: 2026-11-30, M4's session.

- Decision (M4): the Mobile rows of `tests/web/test_meeting_recordings.py` are built by a fixture that sets `youtube_channel_owner` `city` in Mobile's metadata itself and puts the metadata back, and the tests go beyond the two pages the plan lists: a Mobile council row the `video` rung named prints " The city's YouTube recording names it." (the plan gives the string and no test of it), and five values under the key that are not the string `city` (no key, `council`, `mayor`, `City`, a list holding `city`) each print every string as "council". `tests/integration/test_transcript_pipeline.py` gains a third test, that `TRANSCRIBED_SLUGS` is `("birmingham",)` and the transcriber's two claim statements hold the literal `mu.slug = 'birmingham'`. The file's helper `_meeting` gains a `session_kind` argument defaulting to `regular`; no existing assertion is edited.
  Rationale: with the fixture the page's wording is tested apart from the migration, whose own test states what Mobile's metadata holds. The plan's decision is that one owner is known and everything else reads as the council's, a clause the two listed pages leave free; the removal check would find it unpinned. The constant's comment says what it must agree with, and the third test fails when either side changes alone.
  Date/Author: 2026-11-30, M4's session.

- Decision (M4): the template's variable is set once, above the provenance paragraph, from a second variable `_city_metadata`; the owner is `city` only when the stored value is the string `city`, compared exactly. `list_transcript_debt` passes `list(TRANSCRIBED_SLUGS)` as the statement's second parameter and gains a docstring.
  Rationale: the plan names `_channel_owner` and where it is set; the source links further down the same block read it. An exact comparison keeps the decision that one value is known: `City`, or a list holding `city`, reads as the council's (the owner test's cases). psycopg2 adapts a tuple as a row and a list as an array, and `= ANY(%s)` wants the array.
  Date/Author: 2026-11-30, M4's session.

- Decision (M4): one assertion of `tests/integration/test_040_migration.py` is changed: where it counted one city holding `youtube_channel_id` after 040's up, it now asserts the cities holding the key are `birmingham` and `mobile`.
  Rationale: the assertion stated what every migration together left, which migration 051 changes; no test file of the plan's list could be right while it stood. Naming the two slugs is stricter than a count of two, and still fails if 040's up reaches a third city. The alternative, having the fixture roll back 051 as well, would make a test of 040 depend on the order of a later migration's down. `tests/integration/test_049_migration.py` was amended the same way when migration 050 corrected a row 049 wrote. The single-file command on `test_040_migration.py` and `test_051_migration.py` together then printed `9 passed`.
  Date/Author: 2026-11-30, M4's session.

- Decision (M5): the opening `./tools/verify` was not made; it is read from the plan.
  Rationale: the plan names `f05fd25` as the commit M4's second closing run passed on. Before any edit, `git status --short` printed nothing and `git diff --stat f05fd25 HEAD -- . ':(exclude)plans'` printed nothing, so only the plan file differs from the tree that run measured (`skills/plan-execute/SKILL.md`, Execute). The closing run of M5 is made.
  Date/Author: 2026-11-30, M5's session.

- Decision (M5): three documents the plan does not list are edited, by one sentence each, and one statement of `docs/specs/operations.md` the plan does not name is narrowed. `docs/birmingham/01-sources.md` and `docs/specs/video-links.md` each cite the section of `docs/specs/meeting-types.md` by its title, "The council's YouTube channel", which this milestone retitles "The YouTube channels"; only the quoted title is changed in each. `docs/specs/committee-documents.md` said that what the YouTube pass does with a `cdoc-` row "is not tested"; it now says what M1's test observed. Birmingham's undo in `docs/specs/operations.md` ended `DELETE FROM meeting_videos WHERE provider = 'youtube'`, which from migration 051 on would also delete Mobile's recordings; it now names Birmingham's meetings.
  Rationale: Context and Orientation says to leave `docs/birmingham/` and `docs/specs/video-links.md` alone because every statement there is about Birmingham's channel and stays true; a citation of a section title that no longer exists is not such a statement, and a retitle that left two references unresolvable would be this milestone's defect. The sentence of `docs/specs/committee-documents.md` is the same claim as row `D136`, which the plan has this milestone restate, and would contradict the row the day it is rewritten. The undo statement is in the paragraph the plan has this milestone rewrite to name both cities, and an operator who ran it as written to undo Birmingham would take Mobile's recordings with it. Nothing else in the three files is touched.
  Date/Author: 2026-11-30, M5's session.

- Decision (M5): the three records are `0138`, `0139` and `0140`, and the five new debt rows are `D217` to `D221`. The numbers are taken from the refs this checkout holds; no open pull request was read.
  Rationale: the plan asks for the lowest number above every one spent on `origin/main` and on any open pull request (`D70`). This session is told that nothing outside the repository is available to it, so it made no fetch and ran no `gh`. It read every remote-tracking ref of the checkout (18 branches under `origin/`; M4's session fetched `origin/main` earlier today, at `59a487b`): the highest record on any of them is `0137` and the highest debt row `D216`, both on `origin/main`, and this branch holds the same. The half of the rule a session cannot apply, the open pull requests, falls to the retro or the operator before the merge, as row `D70` records of four earlier closing milestones; a collision found there is a renumbering of these eight ids, which appear in the three records' file names and titles, in `docs/DEBT.md`, in `docs/specs/meeting-types.md`, `docs/specs/civicclerk-ingest.md` and `docs/specs/operations.md`, and in this plan.
  Date/Author: 2026-11-30, M5's session.

- Decision (M5): the three records are one each for the three rules Plan of Work names, and the per-city wait (`youtube_create_at_once`) and the channel's owner (`youtube_channel_owner`) are told inside `0139` and `0140`, not in records of their own.
  Rationale: Plan of Work, M5, names three records and Validation and Acceptance has the directory rise by 3. The wait is a clause of how a pre-council recording is kept apart, and the owner is another key of the same shape as the list of bodies; each record says so, so a reader looking for why Mobile's pre-council rows do not wait, or why only one owner is known, finds it.
  Date/Author: 2026-11-30, M5's session.

- Decision (M5): row `D217`, the operator's row, opens with a step the plan's list does not hold (see that no open pull request spends the eight ids this session took), cites the plan for the five statements and does not copy them, and says the row is deleted when its last step is done. Row `D221` carries a fifth thing beside the four the plan lists: the provenance sentence M4 saw on a Mobile council row.
  Rationale: the first step is the half of the numbering rule this session could not apply, and the operator's row is where a thing only the operator can do is written. The register is a table whose cells are divided by bars, and the second statement's pattern holds bars, so it cannot be written in a cell; rows `D178` and `D216` cite their plans the same way. M4's Outcomes entry names the sentence as "a thing for M5's row of known misreadings", and Plan of Work's list was written before M4 found it.
  Date/Author: 2026-11-30, M5's session.

- Decision: review record. After M5: the documents say what now runs: `docs/specs/meeting-types.md`, `doc..., three fresh reviewers (correctness, scope against the plan, data honesty) read the range 59a487b123cb68313f095761bda1c30efdfa1f47..6b5cb100f817c6b0464dd7791a94d87c1cff9801, each told to refute. Counts: 0 severe, 1 important, 5 minor.
  important: A pre-council recording is never stored on a Mobile date that holds two council rows, one of them without agenda items (src/docket/services/youtube_meetings.py:623): On a Mobile date with two CivicClerk council rows where one has agenda items and the other has none and no minutes link, `_committee_candidates` takes the empty row for a mistitled committee clip. Mobile rows never have `duration_s`, so `blocked` is true and the pre-council group goes to `create_or_defer(g, blocked, ...)`, which reports `no_duration` on every run and creates nothing. After 30 days the upload leaves the daily window and is never stored. The report line says "a candidate clip that day has no stored duration", though Mobile has no clips, and `docs/specs/operations.md` tells the operator a nonzero `no_duration` means `ingest_all` has not yet stored durations, which never becomes true for Mobile. The plan's Q4 and debt row D217 describe a two-row Mobile date only as "a day a council recording chooses a row by agenda items" and expect no `no_duration`. The saved list of docket.pub's Mobile meetings already holds two such upcoming dates; evidence: `cut -d'|' -f1 tests/fixtures/youtube_channels/mobile_meeting_dates_2026-11-30.txt | sort | uniq -d` printed `2021-09-28`, `2026-12-22`, `2027-01-05`; the fixture lines are `2026-12-22|1064`, `2026-12-22|3269`, `2027-01-05|1062`, `2027-01-05|3268`. A scratch script ran the real `group_videos` and `_Run.day` in dry-run with `_day_rows` replaced by two Mobile-shaped council rows (no duration, no minutes link, item counts 0 and 40) and `create_at_once={'work_session'}`. It printed `attach | AAA 'City of Mobile City Council Meeting' 3742s -> meeting 2 (3269, Nones)` and `no_duration | BBB 'Mobile City Pre-Council Meeting' 3319s: a candidate clip that day has no stored duration`. With both rows at 40 items, or with a single row, it printed `create | yt-BBB council/work_session None 3319s`.
  minor: A part number written before a space-separated date is read as the date's month, giving a wrong meeting date and a wrong part (src/docket/services/youtube_meetings.py:55): `_SPACED_DATE` (`(?<![\d./])(\d{1,2}) (\d{1,2}) (\d{4}|\d{2})(?!\d)`) has no guard against a preceding number token, and `_find_date` takes a pattern's matches left to right. In a title such as "Council Meeting Part 2 3 17 20" the first match is "2 3 17" (a real date, 2017-02-03), so `parse_title` returns the wrong date, and the leftover "20" is then read as the part number. Such a recording would be matched to, or create a `yt-` row on, a date three years off, silently (it is not reported `unparsed`). The dotted pattern cannot do this because it needs separators; the shape is new in M2; evidence: Ran a scratch script calling the checkout's `ym.parse_title(t, today=date(2026,11,30))`: `'Council Meeting Part 2 3 17 20' -> ParsedTitle(meeting_date=datetime.date(2017, 2, 3), clean_title='Council Meeting', part=20)` and `'City Council Meeting Pt. 2 1 14 25' -> ParsedTitle(meeting_date=datetime.date(2014, 2, 1), clean_title='City Council Meeting', part=25)`.
  minor: `blocked` is not recomputed after a pre-council recording takes the day's only length-less candidate row, so a committee recording of that day is reported `no_duration` for a reason that no longer holds (src/docket/services/youtube_meetings.py:579): In `_Run.day`, `blocked` is computed from the committee candidates before the council recordings are placed. M3 added the line that drops a row a pre-council recording just took from `candidates` (line 632), but `blocked` keeps its earlier value. When the taken work-session row was the only candidate with no stored duration, the committee groups still go to `create_or_defer(g, True)` and are reported `no_duration` with the text "a candidate clip that day has no stored duration", though no candidate remains; with the stale value removed they would be created. It heals on a later run (the row then holds a YouTube recording and is no candidate), so a one-shot backfill needs a second write run and its first report is false; evidence: Ran a scratch script driving the real `_Run.day` in dry-run mode with a fake cursor returning two rows (a council row with 3 items; a work-session council row with 0 items and no minutes link) and two groups from `group_videos` (a pre-council and a Finance Committee recording). With the work-session row's `duration_s` 2000 it printed `[('attach', "PRE 'Mobile City Pre-Council Meeting' 3319s -> meeting 2 (ws, 2000s)"), ('create', "yt-FIN committee/regular 'Finance Committee' 2000s")]`; with `duration_s` None it printed `[('attach', ... (ws, Nones)"), ('no_duration', "FIN 'Finance Committee Meeting' 2000s: a candidate clip that day has no stored duration")]`.
  minor: The meeting-types spec says Mobile's channel "was first matched", a backfill no session ran and the operator has not yet run (docs/specs/meeting-types.md:93): M5 added a sentence to a present-tense spec that states the Mobile backfill since 2021-11-01 as a thing done ("Mobile's channel was first matched from the uploads published since 2021-11-01"). The plan's own Outcomes (M5) says "until the operator's steps of D217 are run, nothing this plan built has been seen on production", and D217 says "until they are run production holds no Mobile recording". Plan of Work M5 asked the section to state "Mobile's channel, its two bodies and its floor date", not that the match happened. Between the merge and the operator's step 6 the spec states an event that has not occurred; if the operator chooses another date it is wrong for good; evidence: `grep -n "was first matched" docs/specs/*.md` printed `docs/specs/meeting-types.md:93:Mobile's channel was first matched from the uploads published since 2021-11-01, the city's `backlog_floor`: ...`. `git diff -U0 59a487b..6b5cb10 -- docs/specs/meeting-types.md | grep '^+'` shows the line is added by this range (commit 3cf2710). The plan's line 228 reads "until the operator's steps of `D217` are run, nothing this plan built has been seen on production".
  minor: D221(c) says nobody has read what the second recording is on three days, but the committed script prints their titles, and they are different meetings (docs/DEBT.md:166): Row D221(c) says of 2022-05-10, 2023-04-18 and 2023-05-23 that both council-typed groups attach to the day's one council row "and no session has read what the second recording is". The plan's own committed script prints the titles: a Unified Development Code meeting, a joint meeting with the Human Relations Commission, and a joint meeting with the Airport Authority. The plan's Artifacts quote of that script's output omits these lines. After the backfill, the regular council meeting's page will link each one under "Other recordings of this meeting: another recording" (`meeting_detail.html` lines 518-520). The link goes to the source, but the label says it is a recording of this meeting. D217 only asks the operator to "read the lines" for those days, with no hand correction as there is for 2023-01-17; evidence: `venv/bin/python tests/fixtures/youtube_channels/author_reading.py mobile tests/fixtures/youtube_channels/mobile_2026-11-30.txt --rows tests/fixtures/youtube_channels/mobile_meeting_dates_2026-11-30.txt` printed `two-group day 2022-05-10 ['Mobile City Council Unified Development Code (UDC) Meeting May 10, 2022']`, `two-group day 2023-04-18 ['Mobile City Council & Human Relations Commission Meeting - April 18, 2023']` and `two-group day 2023-05-23 ['Mobile City Council & Airport Authority - May 23, 2023']`. `grep -n "two-group day" plans/active/mobile-recordings-from-youtube.md docs/DEBT.md` printed nothing. `git log -- tests/fixtures/youtube_channels/author_reading.py` shows the script last changed at cef34e2, before M1.
  minor: The spec says Mobile's channel carries a recording of every council meeting and every pre-council session; the saved listing does not show that (docs/specs/meeting-types.md:73): The present-tense spec (and the plan's Purpose) says the channel "carries a recording of every council meeting and of every pre-council session". Read with the shipped rules, the saved listing has no council recording for six of docket.pub's 260 Mobile meeting dates between 2021-11-01 and 2026-11-25, and no pre-council recording on 16 of the days that do have a council recording. A reader of the spec, or an operator checking the backfill, would expect full coverage; evidence: A scratch script ran the real `group_videos` over `tests/fixtures/youtube_channels/mobile_2026-11-30.txt` against the dates in `mobile_meeting_dates_2026-11-30.txt`. It printed `docket meeting dates in range: 260`, `without a council recording: ['2021-12-21', '2023-07-05', '2024-10-15', '2024-12-24', '2025-01-21', '2025-12-16']` and `council-recording days without a pre-council recording: 16`.
  Declined: A dotted token that is a real but out-of-range date ("City Council Meeting 12.31.99 November 24, 2026" returned None in my probe) hides the later written date: declined because the plan's rule and the Decision Log pass over only impossible dates, the upload is still reported `unparsed` by `group_videos`, and my scan of both listings printed `out of range 0`; A Mobile day with a length-less committee candidate makes a pre-council recording `no_duration` for good: declined because M3's Decision Log states this consequence and the operator's Q4 and the dry run's expected `no no_duration` are the recorded check; A regular-council `yt-` row for Mobile can never be absorbed by a CivicClerk row that arrives later, because absorption waits on a stored length Mobile rows never have: declined as behaviour that predates the range and that the plan's Context states ("absorption waits"), with the portal listing meetings months ahead; The pre-council rule now reads other cities' and other bodies' titles as work sessions ("Planning Commission Pre-Meeting" gave planning/work_session, "Special Called Pre-Council Meeting" gave work_session in my probe): declined because the Decision Log (M2, a committee's pre-meeting keeps its body; the rule's place before special) records both and the operator's Q2 lists every stored title it could touch before the merge; `list_transcript_debt` passing a tuple to `= ANY(%s)` would be adapted as a row: declined, the code passes `list(TRANSCRIBED_SLUGS)` and the Decision Log says why; The Mobile transcript-debt test could pass vacuously: declined, it asserts an empty list for a city that holds a qualifying `yt-` row and the plan records it failing on the code before (the row listed), with the Birmingham twin showing the row qualifies; The migration tests leave the shared test database altered (down of 051, metadata rewritten): declined, each restores in a `finally` and the `applied_051` fixture re-applies every migration after the test; the M4 contamination the plan records was in the removal check's own loop, not in the committed tests; The 040 migration test's new assertion depends on 051: declined, the Decision Log (M4) records the choice and the assertion (the two slugs by name) is stricter than the count it replaced; `_WORD_DATE` misreading ordinary words or a month-year ("March 2023", "Mayor"): declined, my probes and a scan of both listings found no title with two differing readable dates (`multi 0` for each) and the pattern needs a 1-2 digit day and a 4-digit year; The template reading `municipality.metadata` could raise or mis-compare: declined, the column is JSONB NOT NULL, the comparison is exact against the string `city`, and the five-value owner test covers the other values; The author's fixture script might not run as Concrete Steps says: declined, I ran the Mobile line and it exited 0 printing the figures the plan quotes for after M2 (1396 readable, 1345 groups, 0 class changes); M2 acceptance figures unsupported: refuted, I recomputed them from the two saved listings with the real parse_title and group_videos (Mobile 1,396 readings as 1,392 spelled and 4 dotted, 1,345 groups, 323 council/work_session, 13 no readable date; Birmingham 1,050 as 981/59/10, 944 groups, 19 dropped) and the four 'stays regular' titles, 'Pre-Council Work Session' and the 'Resolution 13.45.22' title read as Validation and Acceptance states; M3 acceptance 'git diff origin/main -- src/docket/worker/tasks.py scripts/backfill_youtube_meetings.py prints nothing': refuted, I ran it and it printed 0 lines; both callers print report.counts.items(), so left_out appears without an edit; M4 acceptance on the template: refuted, `git grep -c "council channel" -- src/docket/web/templates/meeting_detail.html` printed nothing and exited 1, and migration 051 is in the runner's list with the four keys the plan names; M5 acceptance commands: refuted as a gap, I ran them and saw D84 count 0, 8 lines naming the plan in docs/DEBT.md, 141 files in docs/decisions against 138 at 59a487b, youtube_meeting_types count 1 in the spec, and `tools/check-plans` printing `plans: 1 of 1 ok`; Record and debt numbers 0138-0140 and D217-D221 may collide with an open pull request (the M5 carve-out): `gh pr list --state open` printed `[]` when I ran it, so no open pull request spends them today; the check remains step 1 of D217; Existing tests edited against the plan's 'not edited' promises: the removed lines in the six test files are only the two cleanup statements, a module docstring, and the `_meeting` helper's new session_kind argument, each of which the plan or its Decision Log (M4) records; no existing assertion was removed; Edit to tests/integration/test_040_migration.py is outside the plan's file list: recorded as a Decision (M4) with the failing verify run in Surprises, and the commit f05fd25 changes only that assertion; Three documents edited beyond M5's list (docs/birmingham/01-sources.md, docs/specs/video-links.md, docs/specs/committee-documents.md) and Birmingham's undo statement narrowed: recorded as a Decision (M5) with reasons, and the word-diff shows one phrase changed in each; Tests beyond the plan's listed cases (the third TRANSCRIBED_SLUGS test, five owner values, extra M2 and M3 rule tests, a D221 fifth item, a D217 first step): each is recorded in a Decision Log entry of its milestone; Tests-before-code claims may not be supported because the code commits follow the test commits by only 2 to 8 minutes while recording up to 26 removal runs: commit times bound when things were committed, not when they were run, every tests-first commit touches no file under src/, and the gaps between each code commit and its tick (362 to 386 s) fit the recorded 345 to 353 s verify runs; I could not rerun the old commits without creating a checkout or using the shared throwaway database, so I have no observed evidence of a false claim; D93's figures (seven runs of 345 to 350 s, 69 and 30 tests added, four of five sessions reading their opening run from the plan) checked against Artifacts and Notes and the Decision Log and agree; D217 omits or reorders operator steps: compared with Validation and Acceptance, the eleven steps follow the plan's order, with the extra first step recorded as a Decision (M5); The stale docstring 'Birmingham only at first' in src/docket/worker/tasks.py: the Decision Log says tasks.py is not edited and why; The Mobile council page's sentence "The city's archive lists this recording as 'City Council Meeting'" misnames the title's source, but it predates this plan and is recorded as D221(e) with a trigger; A `youtube_meeting_types` value that is not a list silently brings in every body with no log line, but that is a recorded M3 decision and `docs/specs/meeting-types.md` states it; The worker logs `left_out` only as a count, not one line per recording, but the count line iterates every action in `report.counts` (`src/docket/worker/tasks.py:548`), the backfill prints each line, and the spec claims exactly that; Limiting `list_transcript_debt` to `TRANSCRIBED_SLUGS` does not hide anything false from a reader: `data_debt.html` prints the transcript section only when the list is non-empty and makes no claim that transcripts exist, and D219 records that Mobile has none; The `_channel_owner` wording does reach Mobile pages in production: `query.get_municipality` selects `*` including `metadata`, the route passes that dict to the template, and the comparison is exact; The new date shapes do not misread any saved title: over both listings no parsed title holds more than one date match, all ten spaced readings in Birmingham's listing are plain dates, and no Mobile cleaned title keeps a year or month word; The pre-council rule does not label another body's recording as the council's in the saved listings: all 34 distinct Mobile work-session titles are council pre-council spellings and Birmingham has none; stored titles of other cities are covered by the operator's Q2 before the merge; The one misread title (`EqHn77En6k4`, 2022-04-27) and the 2023-01-17 special recording that renames its council row are recorded in the Decision Log and D221(a)/(b), with hand corrections in D217 step 8; The minutes pairing change keeps minutes-derived votes distinguished and drops nothing silently: a file with no city-listed meeting is stored with status `no_meeting`, a `yt-` row is never paired to, and vote `source` and `minutes_reader` are untouched; the diff touches no OCR-derived data; The ambiguous pre-council path is not silent: it logs a warning, adds the date to `ambiguous_days` and adds an `ambiguous` report line; hidden rows passed over are logged by `_day_rows`; The plan's stated figures for the operator's dry run reproduce: the author's script printed 721 groups since 2021-11-01 (262 regular, 1 special, 243 work session, 85 planning, 68 committee, 60 board, 2 other) and the five dates without a meeting, as written in D217; I did not run `./tools/verify` or any database test (a read-only review should not build a database), so I make no claim about the test results the plan records.
  Rationale: the design's closing sequence writes the panel's findings into the plan so they are read with it, and halts before the pull request when a finding is severe.
  Date/Author: 2026-11-30, review panel (cycle-run), from the three panel reports.

## Outcomes & Retrospective

As authored on 2026-11-30, nothing has been executed and there is no outcome to compare with the purpose.

M1, 2026-11-30: done with no carve-out against its acceptance. `_pair` counts and pairs to only the rows whose `external_id` is NULL or does not begin `yt-`; the three tests committed failing in `47c2d6a` pass at `748b199`, the fourth and the `D136` test passed before and after, `test_a_date_with_no_meeting_or_two_is_no_meeting` passes unedited, and the closing `./tools/verify` exited 0. Nothing of Mobile's channel can be read yet (the city's metadata has no channel id until M4), so no `yt-` row exists for the rule to meet outside the tests. Next is M2, the title reading.

M2, 2026-11-30: done with no carve-out against its acceptance. `_find_date` tries `_DATE_TOKEN`, `_WORD_DATE` and `_SPACED_DATE` in that order and passes over an impossible date; `clean_title` takes a weekday with a date written out; `_session_kind` reads a pre-council title as a work session unless the title still says "council meeting" without the phrase. Over the two saved listings the real `parse_title` and `group_videos` gave every figure Validation and Acceptance states (Mobile 1,396 readings, 1,345 groups, 13 with no readable date; Birmingham 1,050 readings, 944 groups, 19), where the code before gave 4 and 4, and 981 and 907. The tests were committed failing in `b604b89` and pass at `d7b9042`; no existing test of either file was edited; the closing `./tools/verify` exited 0. Two assertions of `b604b89` were the session's mistakes and were corrected with the code, and the removal check added two tests after it (Surprises & Discoveries). Nothing reads Mobile's channel yet. Next is M3, the matching.

M3, 2026-11-30: done with no carve-out against its acceptance. In `sync_city` a city whose metadata lists `youtube_meeting_types` has the groups of every other body reported `left_out` and not offered to the matcher; in `_Run.day` a pre-council group attaches to the day's one work-session row that holds no recording, becomes a `yt-` row of its own when there is none (at once when the city's `youtube_create_at_once` lists its kind, after the three-day wait otherwise) and is reported `ambiguous` and stored nowhere when there are several, and a regular council recording is never offered a work-session row; in `_Run.absorb_all` a work-session row is neither absorbed nor absorbs. The 17 tests committed in `dc5723f` (13 failing as Plan of Work states for today's rule, 4 stating what does not change) and the two added after it pass at `b92593f`; none of the file's 34 earlier tests was edited, so Birmingham's behaviour is shown unchanged by them; the acceptance `git diff` printed nothing; the closing `./tools/verify` exited 0. One thing the plan did not settle was settled in the Decision Log: a work-session row that is also a committee candidate still takes the pre-council recording and is then no committee's candidate. Nothing reads Mobile's channel yet (no channel id until M4's migration). Next is M4, the switch-on and the reader surfaces.

M4, 2026-11-30: done with no carve-out against its acceptance. Migration `051_mobile_youtube_channel` (the number the plan gave; `origin/main` ends at 050) merges the four keys into Mobile's metadata and its down removes them; `--status` on the throwaway database lists it applied. The meeting page composes its five strings from `_channel_owner`, which is `city` only when the city's metadata says exactly that, so `git grep -c "council channel"` on the template prints nothing and exits 1, and the file's 15 earlier Birmingham tests pass unedited. `list_transcript_debt` lists only cities in `TRANSCRIBED_SLUGS`, which is Birmingham. The 14 new tests were committed in `f9d5ac4` with 8 failing and pass at `7519f56`; one case among them was the session's mistake and was corrected with the code. The closing `./tools/verify` failed once, on an assertion of `tests/integration/test_040_migration.py` that counted the cities holding a channel, a test the plan did not name; the assertion was restated and the second run, at `f05fd25`, exited 0. From the next deploy and migration run on, the worker's `youtube_ingest` task reads Mobile's channel twice a day for uploads of the last 30 days; the backfill since 2021-11-01, the two rows set by hand and the look at two pages are the operator's steps, which M5 writes as a debt row. Two things for M5: a Mobile council row prints "The city's archive lists this recording as “City Council Meeting”." as it did before this plan (Surprises & Discoveries), and `docs/specs/transcripts.md` is to say the list is limited by `TRANSCRIBED_SLUGS`. Next is M5, the documents.

M5, 2026-11-30: done with one carve-out against its acceptance, which is of the numbering and not of the documents. The records `0138` to `0140` and the rows `D217` to `D221` were numbered from the refs this checkout holds; the plan's rule also asks that every open pull request be read, and this session, told that nothing outside the repository is available, read none. The check is the first step of the operator's row `D217`. Everything else is met as stated: `docs/specs/meeting-types.md` states the pre-council reading, the channel named by its owner, the three date shapes and the weekday, the two city lists with `left_out`, the pre-council matching and Mobile's channel, under the retitled section "The YouTube channels"; `docs/specs/civicclerk-ingest.md` says which rows the pairing counts; `docs/specs/operations.md` names both cities, gives Mobile's backfill line and its undo, and narrows Birmingham's undo to Birmingham's rows; `docs/specs/transcripts.md` states the limit of `TRANSCRIBED_SLUGS`; `docs/runbooks/cron-worker.md` says which cities the task reads and names `left_out`. `docs/DEBT.md` has no row `D84`, rows `D136`, `D101` and `D93` say what this plan saw, and five rows hold the operator's steps and what was left out. The five acceptance commands printed what Validation and Acceptance expects and the closing `./tools/verify` exited 0 (Artifacts and Notes). Three files the plan does not list were edited by one sentence each, for references and a claim the milestone's own edits made stale (Decision Log). No request was made to YouTube, to the city's site or to production, and no code or test changed.

M5 is the last milestone. The plan file stays under `plans/active/` and the closing retrospective is not written here; the retro does both. For whoever closes it: until the operator's steps of `D217` are run, nothing this plan built has been seen on production, and every count the plan states for Mobile's channel is from a listing saved on 2026-11-30 and from tests; comments and docstrings in `src/` and `tests/` cite this plan by its slug, not its path; and `D93` does not yet hold M5's closing run of 353 s, which is in Artifacts and Notes.

Closing retrospective, 2026-11-30 (the retro, `skills/retro/SKILL.md`, after the review record `3f464ab`).

Purpose against outcome. The purpose was that a Mobile council meeting carries its recording, that each pre-council session is a meeting of its own labelled "Council work session", that the other bodies on the channel are left out, and that Birmingham behaves as before. In the repository all of it is built and tested: the minutes pairing passes over `yt-` rows (M1), the title reader takes dates written out or spaced and reads a pre-council title as the council's work session (M2), the matcher keeps a pre-council recording apart, creates it at once for Mobile and reports other bodies `left_out` (M3), migration 051 turns the channel on and the page names it "city channel" (M4), and the specs, three records and the debt register say so (M5). The five milestones ran as authored, in the order authored, in one day; none was split or re-cut, no decision was reversed under implementation, and the one carve-out is M5's numbering check. Birmingham's unchanged behaviour rests on its existing tests passing unedited, with one exception recorded in M4: an assertion of `tests/integration/test_040_migration.py` was restated.

What was not achieved and remains open. Nothing of this has been seen on production: no session deployed, ran migration 051 there, or made a request to YouTube, so no Mobile page shows a recording yet, and every count stated for Mobile's channel is from a listing saved on 2026-11-30. The operator's eleven steps are row `D217`. The closing review found one important thing the plan did not foresee: on a Mobile date with two council rows, one of them without agenda items, a pre-council recording is reported `no_duration` on every run and never stored; the saved list of meetings holds two dates ahead with two rows, 2026-12-22 and 2027-01-05. It is row `D222`, not mended here. Transcripts for Mobile (`D219`), the city page's list (`D218`) and the other bodies' recordings (`D220`) were out of scope from the start.

Differences between the plan and the record, and where each went. Routed, each to one owner and each in a commit of its own:

- The spec said the channel carries a recording of every council meeting and every pre-council session; the saved listing does not (the review's minor finding). `docs/specs/meeting-types.md`, "The YouTube channels", commit `3cca5d8`, with figures the retro took by running the real `group_videos` over the saved listing: six of the 260 meeting dates from 2021-11-01 to 2026-11-25 have no council recording, and 21 of the 259 days with a council recording have no pre-council recording. The reviewer's own script printed 16 for the second figure; the retro's count is of days with a council-typed recording that is not a work session, and the difference between the two definitions was not run down.
- The same spec said Mobile's channel "was first matched", a backfill nobody has run (minor finding). The same file, commit `dd9b562`.
- `D221`(c) said no session had read the second recording of three days; the plan's own script prints them, and each is another meeting (minor finding). `docs/DEBT.md`, row `D221`, commit `f45538c`.
- A pre-council recording that is `no_duration` for good on a two-row Mobile date (the important finding), the `blocked` value left stale after a pre-council recording takes a row (minor finding), and absorption that waits on a length Mobile never has (the review's declined list): one thing, three rules that wait on a stored length a Mobile row never holds. `docs/DEBT.md`, new row `D222`, commit `6ffe93d`; `D217`'s Q4 cites it.
- A part number before a spaced date read as the date's month (minor finding; the retro ran `parse_title` on the reviewer's two titles and saw 2017-02-03 with part 20 and 2014-02-01 with part 25). `docs/DEBT.md`, new row `D223`, commit `813137d`.
- The removal check gave a reading that came from its runner in each of the four code milestones (M1's malformed removal, M2's two, M3's one, M4's seven results on a database its own loop had altered). Already row `D131`, which this plan neither paid nor re-deferred nor named; the sighting is added there, commit `92f5f8e`. No sentence is added to `skills/plan-execute/SKILL.md`: the row's trigger already says what the committed runner must refuse.
- M5 numbered three records and five rows from fetched refs and could not read the open pull requests. Already row `D70`; the tenth sighting and the retro's own reading are added there, commit `a3fd7a6`.
- M4's closing verify failed on a test the plan did not name, an assertion of an earlier migration's test that counted what migration 051 adds to. The structure repeats (the restated assertion names two cities, so the next city given a channel meets it), a failed run costs about 345 seconds and a session's attention, and the rule is a grep. `skills/plan-author/SKILL.md`, step 2, commit `30b45f5`.
- `./tools/verify` at 345 to 353 s against the 150 and 180 of `AGENTS.md`: already row `D93`; M5's closing run and the retro's are added, commit `da1efbc`.

No change, with the question of the materiality test that failed:

- Tests committed failing held three of the sessions' own mistakes (two assertions in M2, one case in M4): question 2. Each was found when the code was run, corrected in the code's commit and recorded where it happened; a rule to prevent it would cost every later session more than the sentence each cost here.
- The three other things M5 found that the plan's search had missed (two citations of a section by its old title, the claim of `D136` repeated in `docs/specs/committee-documents.md`, Birmingham's undo statement that would have deleted Mobile's recordings): question 1 for the undo statement, a single case found by the session rewriting that paragraph; for the other two no new owner, since a reference that no longer resolves is what `skills/doc-garden/SKILL.md` sweeps for and what the `doc-integrity` card, specced and unbuilt, would decide, and `skills/plan-author/SKILL.md` already has the author grep a debt row's id.
- The pre-council pattern reads the phrase written as one word (M2): question 1. No title of either listing is such a title, and a test pins the reading.
- The case Plan of Work left open, a work-session row that is also a committee candidate (M3): question 1. Settled in the session, recorded in the Decision Log and stated in the spec's paragraph on the pre-council recording.
- The `COALESCE` that could never act (M4), taken out before its commit: question 1.
- Four of five sessions read their opening verify from the plan: no difference; `skills/plan-execute/SKILL.md` allows it under the condition each recorded.
- The review record's entry shortens M5's Progress text to "`doc...,": question 2. Nothing reads it.
- The rest of the review's declined list: read, and nothing else in it is taken up; each entry gives its own reason.
- `GOALS.md`, Scope, still says of Mobile only that it has votes from its minutes: no change now. The sentence about Mobile's votes was written once they were on production; recordings are not there until `D217` is run.

Lifecycle. The durable behaviour is in `docs/specs/meeting-types.md`, `docs/specs/civicclerk-ingest.md`, `docs/specs/operations.md`, `docs/specs/transcripts.md` and `docs/runbooks/cron-worker.md`, written by M5 and corrected in two sentences above. The durable decisions are `0138` to `0140`, graduated by M5; the retro read the rest of this log and graduated none: the choices a later session might undo for looking wrong (the transcribed cities as a tuple in code, one known channel owner, a hyphened date left unread) are told with their reasons in `0140`, in row `D219` and in row `D221`. The retro spent debt ids `D222` and `D223` after `git ls-remote origin refs/heads/main` printed `59a487b123cb68313f095761bda1c30efdfa1f47`, which is this checkout's `origin/main` (`0137` and `D216` its highest), and `gh pr list --state open --json number,title,headRefName` printed `[]` and exited 0; so step 1 of `D217` was true at that moment, and it stays the operator's to look again at the merge. `./tools/verify`, run at `30b45f5` on a clean tree with nothing edited while it ran, exited 0 and printed `4023 passed, 5 skipped, 4 xfailed`, `1212 passed`, `judge fixtures: 12 of 12 passed`, `147 passed`, `plans: 1 of 1 ok` and `verify: all 6 checks passed in 348s.`; the commits after that run change `docs/DEBT.md` and this file alone. This file moves to `plans/completed/` in the commit after this one.

Not decided by this pass, the operator's to settle: whether `D222`(a) is mended before the merge, before the backfill or before 2026-12-22, the first date ahead that could meet it (Q4 of `D217` on production shows whether any pair has a row without agenda items); whether the three joint-meeting recordings of `D221`(c) are left attached to the council meeting or given hand corrections beside the two `D217` already lists; and when `GOALS.md`'s Scope gains its sentence on Mobile's recordings.

## Context and Orientation

docket.pub is a Python 3.10 Flask application over PostgreSQL. A city is a row of `municipalities` with a `slug` (`mobile`, `birmingham`), a JSONB `metadata` and a JSONB `adapter_config`. A meeting is a row of `meetings` with an `external_id` unique within its city, a `title`, a `meeting_date`, and three columns that say what it is: `meeting_type` (`council`, `committee`, `planning`, `board`, `other`), `session_kind` (`regular`, `special`, `work_session`, `budget_hearing`) and `body_name`. `type_source` says which rule gave them. The label a reader sees is built from those columns by `label_for` in `src/docket/adapters/_helpers.py`: a `council` row reads "City Council meeting", "Special called council meeting", "Council work session" or "Budget hearing" by its session kind.

Mobile's rows come from the city's CivicClerk portal. Each has a numeric `external_id` (the portal's event id), the title "City Council Meeting", `meeting_type` `council`, `session_kind` `regular`, `type_source` `title`, no `video_url` and no `duration_s` (the author's read of the development database, 75 Mobile rows, 74 of that shape and one "One Time Event"). The public list at `https://docket.pub/al/mobile/meetings/` showed 385 Mobile meetings on 2026-11-30, dated 2017-11-21 to 2027-08-31 (the city creates its calendar months ahead); their dates and ids are saved in `tests/fixtures/youtube_channels/mobile_meeting_dates_2026-11-30.txt`. Mobile's metadata in the development database is `{"county": "Mobile County", "population": 187041, "council_type": "Mayor-council", "population_year": 2020}`: no `council_schedule`, no `calendar_url`, so the calendar and schedule rungs of the type ladder never apply to Mobile.

Birmingham's rows come from Granicus (numeric clip ids) and, since plan `youtube-council-channel`, from its council's YouTube channel. That work is what this plan extends, and four of its parts matter here.

The channel reader is `src/docket/adapters/youtube.py`: `YouTubeClient` reads a channel's uploads through the YouTube Data API v3 with the key in `YOUTUBE_API_KEY`, and gives `YouTubeVideo` values (`video_id`, `title`, `published_at`, `duration_s`, `started_at`, `broadcast`).

The matcher is `src/docket/services/youtube_meetings.py`. `parse_title(title, today=)` reads a meeting date, a cleaned title (the title without its date and its `Pt. N`) and a part number from a channel title, and returns None for a title with no date token, a date before 2008 or after tomorrow, no meeting word (`meeting`, `committee`, `council`, `hearing`) or a reject word (`highlights`, `recap`, `tease`, `test`, `edition`). The date token today is `_DATE_TOKEN`, numeric with `.` or `/` separators. `group_videos` folds finished videos of at least 300 seconds into one `Candidate` per date and body, each classified by `classify_title` on its cleaned title. `sync_city(slug, client=, since=, today=, dry_run=)` then matches each group to the city's rows of its date inside the class `_Run`, and returns a `SyncReport` whose `counts` has one number per action in `ACTIONS` (`attach`, `create`, `defer`, `no_duration`, `skip_seen`, `absorb`, `ambiguous`, `unparsed`). In `_Run.day`: every group whose class is `council` attaches to the day's council row (with one council row, that row; with several, the one whose stored length pairs with the recording's, else the one with the most agenda items); a group with no row to attach to goes to `create_or_defer`, which creates a meeting with `external_id` `yt-<video id>`, the cleaned title as its title and `type_source` `title`, once the recording was published at least three days ago, and reports `defer` until then. `_Run.absorb_all` then looks at `yt-` rows of the last 30 days that have no agenda items and moves each one's recordings into a row of its kind that was created after it, deleting the `yt-` row; with one such `yt-` row and one such later row it does so without comparing lengths. Every attached or created recording is a row of `meeting_videos` (`provider` `youtube`). The helper `_is_granicus(row)` is true of every row whose `external_id` does not begin `yt-`, so a CivicClerk row counts as one.

The type ladder is `src/docket/services/meeting_types.py`. After each pass `resolve_and_store` recomputes the three columns of every row the pass touched, and of every other visible row on those dates. A row whose own title classifies as anything but the generic council reading (`council`, `regular`, no body name) keeps that reading (`type_source` `title`). A row with a generic title takes the reading of the first of its YouTube recordings' cleaned titles that is not generic (`type_source` `video`). So a recording attached to a council row can rename that row.

The worker task `youtube_ingest` (`_do_youtube_ingest` in `src/docket/worker/tasks.py`) runs twice a day, calls `sync_city` with `since=None` (uploads of the last 30 days) for every active city whose metadata has the key `youtube_channel_id`, and logs the report's counts. `scripts/backfill_youtube_meetings.py --city <slug> [--since YYYY-MM-DD] [--dry-run]` runs the same function over everything published since the date and prints one line per decision and a `counts:` line. Migration `src/docket/migrations/040_youtube_recordings.py` gave Birmingham `youtube_channel` and `youtube_channel_id`; no other city has them.

Mobile's votes come from its minutes. `src/docket/services/minutes_votes.py` reads each Minutes file the portal lists and records it as one row of `minutes_files` with a status. `_pair` dates the file by its own heading and selects `FROM meetings WHERE municipality_id = %s AND meeting_date = %s`; with exactly one row it pairs (`paired`, or `superseded` when another file holds the meeting), and with none or more than one the file is `no_meeting` and stores no vote. `_store` deletes the votes and the minutes link a file gave a meeting it no longer pairs to.

What the author read of the channel. On 2026-11-30 the author listed the channel's Live and Videos tabs with `yt-dlp --flat-playlist --print "%(id)s|%(duration)s|%(title)s"` and saved the 1,724 lines, Live tab first, as `tests/fixtures/youtube_channels/mobile_2026-11-30.txt` (a line is the video id, the length in seconds or `NA`, and the title). Birmingham's channel `UCxKV8MgjDbqw9PMGTsF_NUw`, listed the same way, is `tests/fixtures/youtube_channels/birmingham_2026-11-30.txt`, 2,057 lines. The listings carry no publication date. The author's script `tests/fixtures/youtube_channels/author_reading.py` applies the rules of this plan to a listing and prints the figures quoted below; Artifacts and Notes gives its output and Concrete Steps the lines that run it.

Mobile's titles write the date out: 849 as "November 24, 2026", 489 as "November 3, 2026", and a few dozen without the comma, with a space before it, with an abbreviated month ("Oct 27, 2026", "Dec15, 2020", "Sept 28, 2021"), with a stray comma or full stop ("January, 23, 2024", "May 3. 2022"). Titles of 2017 to 2020 put a weekday before the date ("City of Mobile, AL City Council Meeting  - Tuesday, April 14, 2020"). Today's `parse_title` reads 4 of the 1,724. The council meeting is titled "City of Mobile City Council Meeting" (and older, "Mobile City Council Meeting"); the pre-council session is titled "Mobile City Pre-Council Meeting", "Mobile Pre-City Council Meeting", "City of Mobile City Council Pre Meeting", "City of Mobile City Council Pre-Meeting", "Mobile City Council Pre-Council Meeting", "The Mobile City Council Pre- Conference Meeting" and a dozen rarer spellings. Today's `classify_title` reads every one of them as `council`, `regular`, no body name, the same as the council meeting.

What a Mobile recording does to each reader, with the channel on and no other change. Each is read from the code named.

The minutes reader (`_pair`, above): a `yt-` row on a meeting's date makes two rows, so every minutes file dated to that day read afterwards is `no_meeting`. M1 mends it.

The matcher (`_Run.day`): the council recording and the pre-council recording of one Tuesday are two `council` groups and the day has one council row, so both attach to it; the pre-council recording would be listed as a second recording of the council meeting. M2 and M3 mend it. `_Run.absorb_all`: a `yt-` pre-council row would be absorbed into any Mobile council row created after it on the same date that has a stored length; Mobile's rows have none today, so the pass would log "absorption waits" for 30 days per row and absorb nothing. M3 excludes work-session rows from absorption so that neither happens.

The type ladder: a council recording's cleaned title is generic, so the council row keeps its reading. A recording titled "Mobile City Council Special Meeting" (one in the listing since 2021-11-01, 2023-01-17, 487 seconds, on a day that also has the regular meeting's recording) attaches to the day's council row and, being the first recording whose title is not generic, renames the row "Special called council meeting". That is today's rule for Birmingham too; it is left as it is and goes in the operator's row, since an admin override exists (`docs/specs/meeting-types.md`, The admin override).

The meeting page (`src/docket/web/templates/meeting_detail.html`): the provenance paragraph prints "The council's YouTube channel titles this recording “<title>”." for a `yt-` row and " The council's YouTube recording names it." for a row the `video` rung named, and the source rail prints "YouTube (council channel)" twice and "council channel" once. Mobile's channel is the city's, not the council's. M4 mends the five strings. A council row with a recording and no `video_url` prints "Watch on YouTube" and no "Watch video", from the macros as they stand.

The list of meetings with video and no transcript (`list_transcript_debt` in `src/docket/services/transcripts.py`, printed by the public page `/al/<slug>/data-debt` through `data_debt` in `src/docket/web/public.py`): it lists a city's visible meetings with a `video_url` and an `external_id` that is numeric or begins `yt-`, dated on or after `TRANSCRIPT_BACKFILL_SINCE` (`2025-10-28` in `src/docket/config.py`) and more than 14 days ago, that have no transcript. Every Mobile `yt-` row in that window would be listed, up to 50, under "Meetings with video but no usable transcript", though nothing transcribes Mobile. M4 limits the list to the cities the transcriber serves.

Readers that need no change. The transcriber and the worker's transcript stages select `mu.slug = 'birmingham'`. The stalled-producer alert (`src/docket/ai/transcripts/alerts.py`) does too. `src/docket/services/video_ocr.py` reads numeric ids only and Mobile's rows have no `video_url`. `src/docket/services/non_meetings.py` runs only for a city whose metadata has `calendar_complete_from`. `src/docket/services/minutes_adoption.py`, with several rows on a date, takes those that have a minutes document, which a `yt-` row never has. `_try_upgrade_event_row` in `src/docket/services/ingest.py` looks only at `event-…` rows. `src/docket/services/committee_documents.py` and `src/docket/services/archived_meetings.py` are Birmingham's. `briefing.city_provenance` lists every host of a city's recent `source_url`s, so Mobile's sources paragraph and footer gain `www.youtube.com` beside the CivicClerk host once `yt-` rows exist, which is true. The city page's opener leaves work sessions and meetings without agenda items out of "the council met" (`_LAST_MEETING_SQL` in `src/docket/services/briefing.py`), and Mobile's metadata carries no `briefing` flag in the development database, so its city page writes no opener.

Two things a reader will see that this plan does not mend, each a row M5 writes. The city page's "Recent meetings" (`briefing.list_briefing_meetings`) lists the six newest meetings that have an agenda item or a document link, and counts a `video_url` as one, so each week's pre-council row takes a place in it; and its document words say "video" only from the row's own `video_url`, so a council row whose recording is in `meeting_videos` does not say "video". Both belong to the successor plan for Mobile's city page.

Debt rows the edited files pass, found by grepping `docs/DEBT.md` for each file's path and bare name. `src/docket/services/youtube_meetings.py`: `D84` is tripped and paid in code by M2, its remaining step going to the operator's row; `D136` is tripped and answered by M1's test, the row restated by M5; `D101` is tripped (its trigger fires on any change to the file) and deferred again, M5 writing the sentence; `D76` is not tripped (its trigger is the operator's ask or the first `yt-` transcripts confusing a reader); `D119` is not tripped (its trigger names the calendar rung, the hiding rule and the calendar readers, none of which is touched). `src/docket/adapters/_helpers.py`: `D83` is not tripped (its trigger is a plan touching `is_cancelled_title` or `CANCELLED_PREDICATE_SQL`); `D160` is not tripped (a calendar event's title). `src/docket/services/minutes_votes.py`: `D196` is not tripped (a measurement of Mobile's coded votes, due since 2026-11-22 whatever is edited). `src/docket/web/templates/meeting_detail.html`: `D140` and `D199` are not tripped (each waits for the operator's ask or a reader). `src/docket/services/transcripts.py`: `D77`, `D87` and `D92` are not tripped (YouTube captions; follow-ups to search; a new module under `src/docket/ai/` or `src/docket/analysis/`). Row `D93` (how long `./tools/verify` takes) takes each plan's readings; M5 adds this plan's.

Prose that states a rule this plan changes, found by grepping the specs, the runbooks and the code for the old rule's words. Edits: the module docstring of `src/docket/services/minutes_votes.py` ("the one meeting the city has on that date"; "no meeting, or more than one, on that date") in M1; the comment above `_DATE_TOKEN` and the docstring of `parse_title` in M2; the docstring of `_do_youtube_ingest` is left alone (decision above); `docs/specs/civicclerk-ingest.md` line 62 ("With exactly one meeting M of the city on that date"), `docs/specs/meeting-types.md` (the sections "The vocabularies", "Provenance" and "The council's YouTube channel", which state the date shapes `M.D.YY`, the "council channel" wording and the matching rules), `docs/specs/operations.md` (the paragraph beginning "Birmingham's YouTube recordings come from"), `docs/specs/transcripts.md` (the sentence listing who applies the id filter gains the city limit of `list_transcript_debt`) and `docs/runbooks/cron-worker.md` (the `youtube_ingest` row) in M5. Leave alone: `docs/birmingham/` (the guided tour of Birmingham; every statement there is about Birmingham's channel and stays true), `docs/specs/video-links.md`, `docs/specs/city-page.md` and `docs/specs/index.md` (each names "the council's YouTube channel" of Birmingham), and the docstrings of `transcriber/transcriber/audio.py`, `align.py` and `src/docket/services/archived_meetings.py`.

Terms used below. A "pre-council group" is a `Candidate` whose classification is `council` and `work_session`. A "work-session row" is a meeting row with `meeting_type` `council` and `session_kind` `work_session`. The "removal check" is the check `skills/plan-execute/SKILL.md` asks of new tests that pass on their first run.

## Plan of Work

### M1: what a second row on a date would break

In `src/docket/services/minutes_votes.py`, `_pair`'s statement gains one condition, `AND (external_id IS NULL OR external_id NOT LIKE 'yt-%%')` (the doubled percent sign because the statement takes parameters; the `IS NULL` arm because `meetings.external_id` is a nullable column, `external_id TEXT` in migration 001, and `NULL NOT LIKE …` is not true, so the bare condition would stop counting a row without an id), so that the rows it counts and may pair to are the ones the YouTube pass did not create. Nothing else in the function changes. The module docstring's two sentences on `paired` and `no_meeting` are rewritten to say "the one meeting on that date that the city's own system lists (a row the YouTube pass created, external id `yt-…`, is not counted)".

In `tests/integration/test_minutes_votes.py` the helper `_delete_test_rows` also deletes meetings whose `external_id` begins `yt-mv-test-`, and three tests are added, written and committed before the code. First, a date holding one meeting built by `_meeting` and one row with external id `yt-mv-test-a`, title "Mobile City Pre-Council Meeting", `meeting_type` `council` and `session_kind` `work_session`: a file whose heading dates it to that day is `paired` to the first meeting, its votes are stored on that meeting, the meeting's `minutes_url` is the file's address, and the `yt-` row has no vote and no `minutes_url`. On today's code the file is `no_meeting`. Second, a date whose only row is such a `yt-` row: the file is `no_meeting` with no meeting id and the row has no vote. On today's code the file pairs to the `yt-` row. Third, a file paired to a meeting, then a `yt-` row inserted on that date, then the file read again under a raised `READER_VERSION` (the existing test `test_a_paired_file_read_again_under_a_newer_version_pairs_again_and_replaces_its_votes` shows how the version is raised with `monkeypatch`): the file is `paired` again and the meeting keeps its votes and its link. On today's code the second read is `no_meeting` and the votes and the link are deleted. A fourth test is added with them: a date whose one meeting has a NULL `external_id` (the test deletes it by its id), and a file dated to that day is `paired` to it. It passes on today's code; the session runs the removal check on it by taking out, in a copy, the `external_id IS NULL OR` arm, under which the file is `no_meeting`.

In `tests/integration/test_youtube_sync.py` the cleanup also deletes meetings whose `external_id` begins `cdoc-m4t-`, and one test is added that states today's behaviour for debt row `D136`: a row with external id `cdoc-m4t-budget-and-finance-2019-06-11`, title "Budget and Finance Committee Meeting", `meeting_type` `committee`, `body_name` "Budget and Finance Committee", `type_source` `title` and no length, dated 2019-06-11; one video titled "Budget and Finance Committee Meeting 6.11.19" of 2,000 seconds published ten days before `TODAY`. After `sync_city` the report holds one `create` and no `attach`, the `cdoc-` row has no row in `meeting_videos`, and a meeting `yt-M4T…` exists on that date; after a second `sync_city` with the same videos both rows still exist and the report holds one `skip_seen` and no `absorb`. This test passes on today's code; the session runs the removal check on it by taking out, in a copy, the `r["type_source"] == "calendar"` condition of `_named_rows`, under which the recording attaches to the `cdoc-` row and the test fails.

### M2: the title reading

In `src/docket/services/youtube_meetings.py`, two patterns are added beside `_DATE_TOKEN` and `_find_date` tries the three in a fixed order, returning the first match that is a real date: within a pattern its matches are taken left to right, and a match that is an impossible date (month 13, day 31 of a 30-day month) is passed over for the pattern's next match and then for the next pattern, so a stray dotted number never hides a date written out later in the title. Today's `_find_date` returns None at the first impossible match; on the two saved listings the two rules read every title alike (the author's comparison, Artifacts and Notes). The order is `_DATE_TOKEN` (unchanged), then `_WORD_DATE`, then `_SPACED_DATE`. Interfaces and Dependencies gives both patterns. `clean_title` removes the matched token as today and, when the token came from `_WORD_DATE`, also removes a weekday name that ends the text before it (`_WEEKDAY_TAIL`), so that "City of Mobile, AL City Council Meeting  - Tuesday, April 14, 2020" cleans to "City of Mobile, AL City Council Meeting". `parse_title`, `part_number` and `group_videos` call `_find_date` and need no other change. The comment above `_DATE_TOKEN` and `parse_title`'s docstring are rewritten to name the three shapes.

In `src/docket/adapters/_helpers.py`, `_session_kind(t)` gains one rule after the `work session` test and before the budget test: when `_PRE_COUNCIL` matches in `t` and `_COUNCIL_MEETING` does not match in `t` with every `_PRE_COUNCIL` match replaced by `|`, the kind is `work_session`. `_meeting_type` is unchanged: a title holding "council", or whose kind is not regular, is the council's unless it names a committee, a planning body or a board.

Tests, in `tests/unit/test_youtube_titles.py` and `tests/unit/test_helpers.py`, read the saved listings. A small helper in the test file turns a listing line into a `YouTubeVideo` (`published_at` a fixed time, `duration_s` None for `NA`, `started_at` None, `broadcast` `"none"`), and every count is taken with `today=date(2026, 11, 30)`. The counts are in Validation and Acceptance; each is a figure the author's script or the real `group_videos` printed. One test per example line of the two tables in Artifacts and Notes asserts the date, the cleaned title and the classification; the examples include each date shape, the weekday, a title with no date, the three Birmingham titles that mention a pre-council time, and the one Mobile title the rule reads wrongly.

### M3: the matching

In `src/docket/services/youtube_meetings.py`:

`ACTIONS` gains `left_out` as its last member. In `sync_city`, after `group_videos`, a group whose `classification.meeting_type` is not in the city's `metadata["youtube_meeting_types"]` (when that key holds a non-empty list) is not offered to `_Run.day`: the report gains `left_out` with the group's date and the text `_describe(group)` followed by `: <meeting_type> is not brought in for this city`. A city without the key, or with an empty list, is unchanged.

`_DAY_ROWS_SQL` and `_YOUNG_YT_ROWS_SQL` also select `m.session_kind`.

In `_Run.day`, the council groups are split into pre-council groups and the rest. The rows the rest may attach to (`council_rows`) no longer include work-session rows; everything else about them is as today. Each pre-council group, in the listing's order, looks at the day's visible work-session rows that hold no YouTube recording and have not been claimed in this run: with exactly one, it attaches to it; with none, it goes to `create_or_defer` with the same `blocked` value the other council groups are given; with several, nothing is attached and nothing is created: the report gains `ambiguous` with the date and the text `_describe(group)` followed by the rows' external ids, the date joins `ambiguous_days`, and a warning is logged, as the committee branch does for a day it cannot pair. The recording is offered again on each later run while it is in the run's window, so it lands once the rows are down to one. A pre-council group is never offered a row that is not a work-session row.

`create_or_defer` gains a keyword argument `at_once: bool = False`; when it is true the test of `CREATE_AFTER_DAYS` is not made, and everything else (the `blocked` test, the insert, the report line) is as today. `_Run.day` passes `at_once=True` for a council group whose `session_kind` is in the city's `metadata["youtube_create_at_once"]` (a list of `session_kind` values, read once in `sync_city` beside `youtube_meeting_types`), and for no other group. A city without the key, or with an empty list, never passes it.

In `_Run.absorb_all`, a `yt-` row whose `session_kind` is `work_session` is left out of the council branch's `yt-` rows, and a work-session row is left out of its candidate rows, so a pre-council row is never absorbed and never absorbs.

Tests, added to `tests/integration/test_youtube_sync.py` before the code. The file's rows are Birmingham's; these tests build Mobile's, so a fixture gives Mobile's metadata `youtube_channel_id` `UCfake` (and, where the test says so, `youtube_meeting_types` `["council"]`) and puts the metadata back afterwards, and the cleanup deletes by the same prefixes for both cities. Rows shaped like Mobile's have numeric-looking external ids under the existing `m4t-` prefix, the title "City Council Meeting", no length and three agenda items. The cases, each worked under today's rule and the new one:

A council row on 2019-06-04 and two videos ten days old, "City of Mobile City Council Meeting June 4, 2019" (3,742 seconds) and "Mobile City Pre-Council Meeting, June 4, 2019" (3,319 seconds). New rule: one `attach` (the council recording to the council row), one `create` (a `yt-` row titled "Mobile City Pre-Council Meeting", `council`, `work_session`, no body name, length 3,319), the council row holds one recording and is still `regular` after the resolve, and `label_for` of the new row is "Council work session". Today's rule (with M2 in place): two `attach`, both to the council row, and no `create`.

The same day with the pre-council video published yesterday and no `youtube_create_at_once` in the city's metadata: one `attach` and one `defer`; no `yt-` row. Today's rule: two `attach`.

The same again with `youtube_create_at_once` `["work_session"]`: one `attach` and one `create`, the `yt-` work-session row exists, and the report holds no `defer`. With the same key, a video "City of Mobile City Council Meeting June 11, 2019" published yesterday on a date with no row is still `defer`: the list names work sessions, and a regular council recording waits for the city's own row as before.

A council row and an existing `yt-` work-session row of 3,319 seconds on one day, and a council recording of 3,742 seconds arriving in a later run: it attaches to the council row. Today's rule: the day has two council rows, the recording's length pairs with the `yt-` row's (they differ by 423 seconds, within a quarter of the longer, 935) and with no other, so it attaches to the `yt-` row.

A day with a work-session row the city's own system listed (external id `m4t-ws`, title "Pre-Council Work Session", `council`, `work_session`, no recording, no length, and a `minutes_url`, which keeps it from being taken for a mistitled committee clip by `_committee_candidates`) beside the council row, and the same two videos: the council recording attaches to the council row, the pre-council recording attaches to `m4t-ws`, and nothing is created. Today's rule: the day has two council rows and neither has a stored length, so each recording chooses the row with the most agenda items, and both attach to the council row.

A day with the council row and two work-session rows the city's own system listed (`m4t-ws1` and `m4t-ws2`, each with a `minutes_url` and no recording), and the same two videos: the council recording attaches to the council row, the report holds one `ambiguous` and no `create`, the date is in `ambiguous_days`, neither work-session row holds a recording, and no `yt-` row exists. Today's rule: both attach to the council row.

A `yt-` work-session row five days old that holds its recording in `meeting_videos`, and a council row with a stored length of 3,400 seconds created after it on the same date, with no new video: after the pass both rows exist and the report holds no `absorb`. Today's rule: one `yt-` row and one later candidate, so the `yt-` row is absorbed and deleted.

With `youtube_meeting_types` `["council"]`: a video "City of Mobile Planning Commission Meeting June 6, 2019" and a video "Finance Committee Meeting, June 4, 2019", ten days old, give two `left_out`, no `create`, and no row in `meeting_videos`. With the key removed from the same city, the same two videos give two `create`. For Birmingham (no key) the file's existing tests are the proof that nothing changed; they are not edited.

A second pass over the first case's videos writes nothing: two `skip_seen`.

### M4: the switch-on and the reader surfaces

A new migration `src/docket/migrations/051_mobile_youtube_channel.py`, in the form of `040_youtube_recordings.py` (a module docstring, `SQL_UP` and `SQL_DOWN`), and its entry in the runner's list in `src/docket/migrations/runner.py`. The up merges `{"youtube_channel_id": "UCdLrEwf3ewSNmCNm21fVfNg", "youtube_meeting_types": ["council"], "youtube_create_at_once": ["work_session"], "youtube_channel_owner": "city"}` into Mobile's metadata; the down removes the four keys. If `origin/main` holds a migration numbered 051 when the milestone begins, the file takes the next free number and the session records it in the Decision Log.

In `src/docket/web/templates/meeting_detail.html`, one variable set near the provenance paragraph, `_channel_owner`, is the city's `metadata.youtube_channel_owner` when that is `city`, and `council` otherwise (read as `partials/city_lead.html` reads the metadata: `municipality.metadata` may be undefined or empty). The five strings use it: "The <owner>'s YouTube channel titles this recording “…”.", " The <owner>'s YouTube recording names it.", "YouTube (<owner> channel)" in the two rail links, and "<owner> channel" under "Watch on YouTube". For a city without the key every string is what it is today.

In `src/docket/services/transcripts.py`, a module constant `TRANSCRIBED_SLUGS = ("birmingham",)` with a comment naming the transcriber's own filter (`transcriber/transcriber/db.py`, `mu.slug = 'birmingham'`) as what it must agree with, and `list_transcript_debt` joins `municipalities` and adds `mu.slug = ANY(%s)`. A city outside the tuple gets an empty list.

Tests. `tests/integration/test_051_migration.py`, after the pattern of `tests/integration/test_049_migration.py`: after the migrations Mobile's metadata holds the four keys with those values and Birmingham's `youtube_channel_id` is unchanged; the down removes them and leaves the metadata's other keys; the up run twice leaves one value of each. `tests/web/test_meeting_recordings.py` gains Mobile rows beside its Birmingham ones: a council row with a recording in `meeting_videos` and no `video_url` prints "Watch on YouTube" with "city channel" and prints no "Watch video"; a `yt-` work-session row titled "Mobile City Pre-Council Meeting" prints the label "Council work session", "The city's YouTube channel titles this recording “Mobile City Pre-Council Meeting”." and "YouTube (city channel)", and prints "council channel" nowhere; the file's existing Birmingham assertions on "council channel" are not edited and still pass. `tests/integration/test_transcript_pipeline.py` gains two tests of `list_transcript_debt`: a Mobile `yt-` row dated 30 days ago with a `video_url` and no transcript is not listed, and the same row built for Birmingham is; on today's code the Mobile row is listed.

### M5: the closing documents

`docs/specs/meeting-types.md`: "The vocabularies" says a title naming a pre-council session is the council's work session and gives the rule and the regular-meeting exception; "Provenance" says the channel is named by its owner; "The council's YouTube channel" is retitled "The YouTube channels", states the three date shapes and the weekday, the city list `youtube_meeting_types` and `left_out`, the pre-council rules of M3, and Mobile's channel, its two bodies and its floor date. It states the three-day wait and the city list `youtube_create_at_once` that lifts it: CivicClerk lists no pre-council session, so Mobile's list names `work_session` and a pre-council recording becomes its row on the first run, beside the same day's council recording; a `defer` line for Mobile is then a council recording on a date the portal has no meeting for, waiting as Birmingham's do. `docs/specs/civicclerk-ingest.md`, Pairing: the one meeting is the one the city's own system lists; a `yt-` row is not counted. `docs/specs/operations.md`: the YouTube paragraph names both cities and gives Mobile's backfill line and the statement that undoes it (the same `DELETE … external_id LIKE 'yt-%'` as Birmingham's with Mobile's id, and the `DELETE FROM meeting_videos WHERE provider = 'youtube' AND …` for its attached recordings, held to that provider so that it stays right if Mobile later gains another). `docs/specs/transcripts.md`: `list_transcript_debt` lists only the cities in `TRANSCRIBED_SLUGS`. `docs/runbooks/cron-worker.md`: the `youtube_ingest` row says which cities it reads and names the `left_out` count.

Records under `docs/decisions/`, in `docs/decisions/DECISION_FORMAT.md`'s form, one each for: the minutes pairing counts only rows the YouTube pass did not create; a pre-council session is the council's work session, read by the narrow rule, kept apart by the matcher; a city's metadata lists the bodies its channel brings in. Each takes the lowest number above every one spent on `origin/main` and on any open pull request at the moment it is written (debt row `D70`); this plan names no figure.

`docs/DEBT.md`, ids taken by the same rule. Row `D84` is deleted: both shapes are read, and its last step (re-run Birmingham's backfill) moves to the operator's row. Row `D136` is rewritten from what M1's test observed: the two rows stay two, the committee is listed twice on such a day, and the trigger keeps its first two clauses. Row `D101` gains "Fired and re-deferred on <date> by plan `mobile-recordings-from-youtube`", with the reason from the Decision Log. Row `D93` gains this plan's readings of `./tools/verify`. New rows: the operator's steps after the merge, in the order Validation and Acceptance gives them, with "the pull request merges" as its trigger; what the city page's Recent meetings does with Mobile's recordings (Context, above), with the successor plan as its trigger; the transcriber and the worker's transcript stages serve Birmingham alone and `TRANSCRIBED_SLUGS` must change with them, with the successor plan as its trigger; Mobile's committee, planning and board recordings are left out by `youtube_meeting_types`, with the operator's ask as its trigger; and the known misreadings of Mobile's channel (the title "City Council Meeting Pre-Council Meeting", the special meeting of 2023-01-17 that renames its council row, the three days with two council-typed recordings, and the uploads with no date in the title, among them the one that writes its date with hyphens), with a reader's report as its trigger.

This milestone does not move the plan to `plans/completed/` and does not write the closing retrospective; the retro does both.

## Concrete Steps

Every command is run from the root of the worktree, `.claude/worktrees/mobile-recordings-from-youtube`, with that checkout's `venv/`.

The whole check, at the start and the end of each milestone session:

    ./tools/verify

The author ran it on 2026-11-30 at `59a487b`; what it printed is in Artifacts and Notes. It builds and drops its own database. Do not run a single-file command while it is running: both use the one throwaway database this checkout's path names.

Test files on a throwaway database:

    DATABASE_URL=$(tools/test-db 2>/dev/null) venv/bin/python -m pytest <files> -q -p no:cacheprovider
    tools/test-db --drop

A bare `pytest` without the `DATABASE_URL=$(tools/test-db)` prefix is refused by `tests/conftest.py` before collection in a worktree whose `.env` names `docket_db`. Artifacts and Notes gives what the first line printed at `59a487b` for the six files this plan edits.

The author's reading of the saved listings (it writes nothing and needs no database):

    venv/bin/python tests/fixtures/youtube_channels/author_reading.py mobile tests/fixtures/youtube_channels/mobile_2026-11-30.txt --rows tests/fixtures/youtube_channels/mobile_meeting_dates_2026-11-30.txt
    venv/bin/python tests/fixtures/youtube_channels/author_reading.py birmingham tests/fixtures/youtube_channels/birmingham_2026-11-30.txt

The author ran both on 2026-11-30 at `59a487b`; their output is in Artifacts and Notes. The script compares against the `parse_title` and `classify_title` of the checkout it runs in, so after M2 its "readable today" figures equal its "readable under the plan" figures; that is expected.

Every commit of a milestone session changes this plan file (decision `0037`), a Progress entry's text is never reworded, and git hooks are never bypassed. No milestone session makes a request to YouTube, to the city's site or to production.

## Validation and Acceptance

Each milestone ends with `./tools/verify` exiting zero. The unit, web and integration totals rise by the tests the added functions collect (a parametrized function collects one per case); each session records the totals it saw beside the baseline in Artifacts and Notes.

### M1

After the tests are committed and before the code, the single-file command on `tests/integration/test_minutes_votes.py` prints three failures, the first three new tests, and the baseline's passes with the fourth new test among them; after the code, no failure. The single-file command on `tests/integration/test_youtube_sync.py` passes before and after, with one more test than the baseline. The existing test `test_a_date_with_no_meeting_or_two_is_no_meeting` still passes unedited: two rows of the city's own on one date are still `no_meeting`.

### M2

With `today=date(2026, 11, 30)`, over `tests/fixtures/youtube_channels/mobile_2026-11-30.txt` (1,724 lines): `parse_title` returns a reading for 1,396 titles, 1,392 from `_WORD_DATE` and 4 from `_DATE_TOKEN`; `group_videos` returns 1,345 groups, by class 559 `council`/`regular`, 323 `council`/`work_session`, 5 `council`/`special`, 210 `planning`, 142 `board`, 98 `committee` and 8 `other`, with 13 uploads dropped as "no readable date". Over `tests/fixtures/youtube_channels/birmingham_2026-11-30.txt` (2,057 lines): `parse_title` returns a reading for 1,050 titles (981 `_DATE_TOKEN`, 59 `_WORD_DATE`, 10 `_SPACED_DATE`); on every line where `_DATE_TOKEN` matches a real date, `_find_date` returns that pattern's first such match, so the 981 titles today's code reads keep their date and cleaned title; `group_videos` returns 944 groups, 396 `council`/`regular`, 3 `council`/`special`, 2 `council`/`budget_hearing`, 472 `committee`/`regular`, 58 `committee`/`special` and 13 `other`, none a work session, with 19 dropped as "no readable date". Before the code the same tests fail: today's figures are 4 readings and 4 groups for Mobile, and 981 readings and 907 groups for Birmingham.

`classify_title` gives `council`, `work_session`, None for each pre-council example of the Mobile table in Artifacts and Notes, and `council`, `regular`, None for "Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W.", "Regular City Council Meeting- Night Meeting 5:00 Pre- Council", "Regular City Council Meeting-Regions Field (Pre-Council 5:30 p.m.- No video) 1401 1st Ave. S." and "City Council Meeting Pre-Council Meeting". "Pre-Council Work Session" classifies after the change exactly as before it. `parse_title` reads "Resolution 13.45.22 City Council Meeting November 24, 2026" as 2026-11-24 with the cleaned title "Resolution 13.45.22 City Council Meeting"; on today's code, and under a rule that stops at the first impossible match, it returns None. The existing tests of both files pass unedited.

### M3

After the tests are committed and before the code, the single-file command on `tests/integration/test_youtube_sync.py` fails the new tests in the way Plan of Work states for today's rule; after the code, no failure, and no existing test of the file is edited. `git diff origin/main -- src/docket/worker/tasks.py scripts/backfill_youtube_meetings.py` prints nothing.

### M4

`venv/bin/python -m docket.migrations.runner --status`, run against the throwaway database inside the migration test or by hand with the `DATABASE_URL=$(tools/test-db)` prefix, lists `051_mobile_youtube_channel` as applied. The three test files named in Plan of Work pass, with the Mobile assertions failing before the code. `git grep -c "council channel" -- src/docket/web/templates/meeting_detail.html` printed `3` on 2026-11-30 at `59a487b` (the three rail strings) and is expected to print nothing and exit 1, since each string is then composed from the variable.

### M5

`grep -c '^| D84 ' docs/DEBT.md` printed `1` on 2026-11-30 at `59a487b` and is expected to print `0`. `grep -c 'mobile-recordings-from-youtube' docs/DEBT.md` printed `0` and is expected to print at least `7` (rows `D136`, `D101`, `D93` and the five new rows are one line each; `grep -c` counts lines). `ls docs/decisions | wc -l` rises by 3. `grep -c 'youtube_meeting_types' docs/specs/meeting-types.md` printed `0` and is expected to print at least `1`. `tools/check-plans` prints `plans: 1 of 1 ok`.

### The operator's steps (not a milestone's)

None of these is a session's; a factory session's read of production is refused and so is a deploy. M5's row lists them in this order.

Before the merge, read-only against production, the output pasted on the pull request. Q1, Mobile's settings: `SELECT metadata, adapter_config->>'backlog_floor' FROM municipalities WHERE slug = 'mobile';` The plan assumes no `youtube_` key and a floor of `2021-11-01`. Q2, stored titles the pre-council rule could touch: `SELECT mu.slug, m.meeting_type, m.session_kind, m.title, count(*) FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE m.title ~* '\mpre[\s-]*(city\s+)?(council|conference|meeting)\M' GROUP BY 1, 2, 3, 4 ORDER BY 1, 5 DESC;` The plan assumes every title listed either holds "work session" or holds "council meeting" outside the phrase (as Birmingham's three do in the development database), so that none changes its reading; a title that would change is a Surprises entry and a decision before the merge. Q3, work-session council rows today: `SELECT mu.slug, count(*) FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE m.meeting_type = 'council' AND m.session_kind = 'work_session' GROUP BY 1;` A Birmingham count above zero means M3's rule (a regular council recording no longer attaches to a work-session row) can change which row a Birmingham recording joins; the plan holds that this is the right row and the count is recorded. Q4, Mobile dates with more than one row: `SELECT meeting_date, count(*), array_agg(external_id) FROM meetings WHERE municipality_id = (SELECT id FROM municipalities WHERE slug = 'mobile') GROUP BY 1 HAVING count(*) > 1;` The plan assumes none or few; each is a day a council recording chooses a row by agenda items. Q5, the minutes files as they stand: `SELECT status, count(*) FROM minutes_files WHERE municipality_id = (SELECT id FROM municipalities WHERE slug = 'mobile') GROUP BY 1;` kept for comparison with the same statement after the backfill. The author ran all five against the development database on 2026-11-30 to see that they parse; Artifacts and Notes gives what they printed there.

After the merge, in one sitting: deploy `docket-web` and `worker` from a clean `main`; run the migrations in the web container and read `--status` for `051_mobile_youtube_channel`; then from a laptop with `DATABASE_URL` set to `DATABASE_PUBLIC_URL` and the key in `YOUTUBE_API_KEY`, `venv/bin/python scripts/backfill_youtube_meetings.py --city mobile --since 2021-11-01 --dry-run`, its output kept. From the saved listing, counting by the date in each title (the listing has no publication dates, so these are near figures, not exact ones): 506 groups in scope, of which 262 regular council, 1 special and 243 pre-council; about 258 `attach` and about 248 `create` (the 243 pre-council rows, and regular council recordings on the five dates that have no meeting on docket.pub: 2021-11-01, 2022-01-31, 2022-04-27, 2025-11-03 and 2025-12-26); 215 `left_out` (85 planning, 68 committee, 60 board, 2 other); no `absorb`, no `ambiguous`, no `no_duration`. A run costs one unit of the YouTube Data API's quota per 50 uploads listed and one per 50 given their details (`list_uploads` and `fill_details` in `src/docket/adapters/youtube.py`): at most about 70 units for Mobile's 1,724 uploads and about 85 for Birmingham's 2,057, so the five runs of this sitting spend under 400 of the default 10,000 a day and can follow one another. Read the lines for 2023-01-17 (the special meeting) and for 2022-05-10, 2023-04-18 and 2023-05-23 (two council-typed recordings each). Then the same line without `--dry-run`, then the dry run again, which prints no `attach` and no `create`. Then Q5 again: the counts of `paired` and `no_meeting` are what they were. Then two rows set by hand with the admin form on the meeting page (`docs/specs/meeting-types.md`, The admin override), not left for a reader to report: the council meeting of 2023-01-17 (CivicClerk event 1095), which the 487-second "Mobile City Council Special Meeting" recording renamed "Special called council meeting" though the row holds the regular meeting's agenda and votes, is set back to `council`, `regular`; and the `yt-EqHn77En6k4` row of 2022-04-27, made from the one misread pre-council title, is set to `council`, `work_session`. Then two pages: a recent council meeting of Mobile shows "Watch on YouTube" with "city channel"; a pre-council row of the same day is headed "Council work session" and says the city's YouTube channel titles its recording. After the next morning's ingest, the worker's `Minutes files:` line for Mobile shows no `no_meeting` it did not show before. Last, for debt row `D84`: `scripts/backfill_youtube_meetings.py --city birmingham --dry-run`, reading what the 69 newly readable uploads of 2019 to 2022 would do, and the write if the operator wants them.

## Idempotence and Recovery

Every edit is to a tracked file and is undone by reverting its commit. The tests delete what they build before and after each test, by external id and video id prefixes, and put Mobile's metadata back. `tools/test-db` rebuilds its database from the migrations each time.

The migration's up is a JSONB merge and can run twice; its down removes four keys. `sync_city` skips every video it already holds and never updates an existing `yt-` row, so the daily task and the backfill can be repeated; a dry run rolls back. Turning Mobile's channel off is the migration's down, or by hand `UPDATE municipalities SET metadata = metadata - 'youtube_channel_id' WHERE slug = 'mobile'`, after which the task reads nothing for Mobile. Undoing what a backfill wrote for Mobile is two statements the operator runs, given in `docs/specs/operations.md` by M5: `DELETE FROM meetings WHERE municipality_id = <mobile> AND external_id LIKE 'yt-%'` (their recordings go by cascade) and `DELETE FROM meeting_videos WHERE provider = 'youtube' AND meeting_id IN (SELECT id FROM meetings WHERE municipality_id = <mobile>)`, followed by `venv/bin/python scripts/reclassify_meetings.py --city mobile` (it takes `--dry-run`) if the special meeting renamed a row; no vote, item or minutes link is touched by either, because M1 keeps `yt-` rows out of the minutes pairing.

If M1's rule were absent when a `yt-` row appeared, a minutes file read on that date would be `no_meeting` and would not be read again; the recovery is to delete that file's `minutes_files` row so the next run reads it. With M1 in place this state does not arise.

## Artifacts and Notes

The baseline, `./tools/verify` at `59a487b` on 2026-11-30 (the author's run):

    verify: unit+web+services ... ok (207s)
    verify: integration ... ok (132s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: all 6 checks passed in 350s.

The author kept only the run's last fifteen lines, which hold the transcriber tier's `147 passed, 1 warning in 10.43s` and not the totals of the unit, web, services and integration tiers; the plan file and the fixtures did not exist yet, so the sixth check printed `plans: no active plans`. Each session records the totals of its own opening run. With the plan file in place `tools/check-plans` printed `plans: 1 of 1 ok`.

The six test files this plan edits, at `59a487b`, with the single-file command:

    tests/integration/test_minutes_votes.py: 61 passed, 1 warning in 8.15s
    tests/integration/test_youtube_sync.py: 33 passed, 1 warning in 3.11s
    tests/unit/test_youtube_titles.py: 44 passed, 1 warning in 0.39s
    tests/unit/test_helpers.py: 82 passed, 1 warning in 0.40s
    tests/web/test_meeting_recordings.py: 15 passed, 1 warning in 2.01s
    tests/integration/test_transcript_pipeline.py: 15 passed, 1 warning in 1.73s

All six in one command printed `250 passed, 1 warning in 14.14s`, and `tools/test-db --drop` printed nothing and exited 0.

The author's reading of Mobile's channel (the first command of Concrete Steps):

    mobile: 1724 lines; readable today: 4; readable under the plan: 1396; by shape: {'spelled': 1392, 'dotted': 4}; of today's readable: none differ
     titles whose class changes: 334 {'regular->work_session': 334}
     groups (300 s or longer): 1345 {'board/regular': 142, 'committee/regular': 98, 'council/regular': 559, 'council/special': 5, 'council/work_session': 323, 'other/regular': 8, 'planning/regular': 210}
     groups dated on or after 2021-11-01: 721 {'board/regular': 60, 'committee/regular': 68, 'council/regular': 262, 'council/special': 1, 'council/work_session': 243, 'other/regular': 2, 'planning/regular': 85}
       ('council', 'regular') days: 259 ; days with two groups: ['2022-05-10', '2023-04-18', '2023-05-23']
       ('council', 'work_session') days: 243 ; days with two groups: []
       ('council', 'special') days: 1 ; days with two groups: []
       ('council', 'regular') days without a meeting on docket.pub: ['2021-11-01', '2022-01-31', '2022-04-27', '2025-11-03', '2025-12-26']
       ('council', 'work_session') days without a meeting on docket.pub: ['2022-06-27', '2025-07-07']
       ('council', 'special') days without a meeting on docket.pub: []
     titles holding 'pre' still read regular: ['City Council Meeting Pre-Council Meeting']

The script's grouping is a plain count by date, body and special; the figures of M2's acceptance were also printed by the real `group_videos` with the three rules patched in (1,345 groups and 13 dropped for Mobile; 944 groups and 19 dropped for Birmingham, against 907 and 58 today, 905 of today's 907 groups unchanged and two gaining a part).

Mobile examples, as the script printed them (title, then date, cleaned title, and classification as type/kind/body name):

    'City of Mobile City Council Meeting November 24, 2026' -> 2026-11-24 | 'City of Mobile City Council Meeting' | council/regular/None
    'Mobile City Pre-Council Meeting, November 24, 2026' -> 2026-11-24 | 'Mobile City Pre-Council Meeting' | council/work_session/None
    'City of Mobile Planning Commission Meeting Nov 19 , 2026' -> 2026-11-19 | 'City of Mobile Planning Commission Meeting' | planning/regular/'City of Mobile Planning Commission'
    'City of Mobile City Council Meeting Oct 27, 2026' -> 2026-10-27 | 'City of Mobile City Council Meeting' | council/regular/None
    'Mobile Pre-City Council Meeting December 16, 2025' -> 2025-12-16 | 'Mobile Pre-City Council Meeting' | council/work_session/None
    'City of Mobile City Council Pre Meeting Feb 22, 2022' -> 2022-02-22 | 'City of Mobile City Council Pre Meeting' | council/work_session/None
    'City of Mobile, AL City Council Meeting  - Tuesday, April 14, 2020' -> 2020-04-14 | 'City of Mobile, AL City Council Meeting' | council/regular/None
    'Mobile City Pre-Council Meeting, January, 23, 2024' -> 2024-01-23 | 'Mobile City Pre-Council Meeting' | council/work_session/None
    'City Council Pre-Council meeting May 3. 2022' -> 2022-05-03 | 'City Council Pre-Council meeting' | council/work_session/None
    'City of Mobile City Council Pre-Meeting Dec15, 2020' -> 2020-12-15 | 'City of Mobile City Council Pre-Meeting' | council/work_session/None
    'City of Mobile, AL City Council Meeting Dec 30, 2025 Live Stream' -> 2025-12-30 | 'City of Mobile, AL City Council Meeting Live Stream' | council/regular/None
    'The Mobile City Council Pre- Conference Meeting, November 8, 2022' -> 2022-11-08 | 'The Mobile City Council Pre- Conference Meeting' | council/work_session/None
    'Mobile City Council meeting 1/5/2021' -> 2021-01-05 | 'Mobile City Council meeting' | council/regular/None
    'City of Mobile City Council Meeting Part 2 March 8, 2022' -> 2022-03-08 | 'City of Mobile City Council Meeting' | council/regular/None
    'Finance Committee Meeting, November 17, 2026' -> 2026-11-17 | 'Finance Committee Meeting' | committee/regular/'Finance Committee'
    'Gulf Coast Aerospace and Defense Summit 2027' -> no date; classify_title: other/regular/None
    'Mobile City Council Public Safety Committee Meeting' -> no date; classify_title: committee/regular/'Mobile City Council Public Safety Committee'
    'City of Mobile Finance Committee Meeting 8-31-21' -> no date; classify_title: committee/regular/'City of Mobile Finance Committee Meeting 8-31-21'
    'City Council Meeting Pre-Council Meeting April 27, 2022' -> 2022-04-27 | 'City Council Meeting Pre-Council Meeting' | council/regular/None
    'Resolution 13.45.22 City Council Meeting November 24, 2026' -> 2026-11-24 | 'Resolution 13.45.22 City Council Meeting' | council/regular/None

The last line is not a title of the channel; the author wrote it to show a dotted number that is no date standing before a date written out. Every other line is a line of the saved listing.

The author's reading of Birmingham's channel (the second command):

    birmingham: 2057 lines; readable today: 981; readable under the plan: 1050; by shape: {'dotted': 981, 'spaced': 10, 'spelled': 59}; of today's readable: none differ
     titles whose class changes: 0 {}
     groups (300 s or longer): 944 {'committee/regular': 472, 'committee/special': 58, 'council/budget_hearing': 2, 'council/regular': 396, 'council/special': 3, 'other/regular': 13}
     newly readable: 69 {'spaced': 10, 'spelled': 59} ; dated on or after 2026-10-31: []

Birmingham examples:

    'Birmingham City Council Meeting 11.24.26' -> 2026-11-24 | 'Birmingham City Council Meeting' | council/regular/None
    'January 7th, 2020 City Council Meeting' -> 2020-01-07 | 'City Council Meeting' | council/regular/None
    'July 28th 2020 City Council Meeting' -> 2020-07-28 | 'City Council Meeting' | council/regular/None
    'City Council Meeting August 27th, 2019' -> 2019-08-27 | 'City Council Meeting' | council/regular/None
    'Committee of the Whole, January 19, 2022' -> 2022-01-19 | 'Committee of the Whole' | committee/regular/'Committee of the Whole'
    'Birmingham City Council Meeting 1 14 25' -> 2025-01-14 | 'Birmingham City Council Meeting' | council/regular/None
    '3 17 20 Council Meeting Part 1' -> 2020-03-17 | 'Council Meeting' | council/regular/None
    'Birmingham City Council Meeting: 09 01 20' -> 2020-09-01 | 'Birmingham City Council Meeting' | council/regular/None
    'City Council Meeting Highlights 2 5 19' -> no date; classify_title: council/regular/None
    'D4 Patton Park Cleanup 04 12 25' -> no date; classify_title: other/regular/None
    '12 14 18Week Ahead Preview' -> no date; classify_title: other/regular/None
    'Budget and Finance Committee 01 13 25' -> 2025-01-13 | 'Budget and Finance Committee' | committee/regular/'Budget and Finance Committee'
    'Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W.' -> no date; classify_title: council/regular/None
    'Regular City Council Meeting- Night Meeting 5:00 Pre- Council' -> no date; classify_title: council/regular/None

The author's comparison of the two ways `_find_date` can treat an impossible date, run on 2026-11-30 over both listings: stopping at it and passing over it give the same reading for every title (`mobile_2026-11-30.txt 1724 titles; 0 differ`, `birmingham_2026-11-30.txt 2057 titles; 0 differ`). `author_reading.py` passes over, as M2's code does, and printed the figures above unchanged after that edit.

In the two tables "no date" means `parse_title` returns None, for want of a date or because of a reject word ("Highlights") or no meeting word ("Cleanup", "Preview"); the classification printed beside it is of the whole title.

The operator's five statements against the development database on 2026-11-30 (it is not production; these show the statements parse and what the plan's assumptions look like there):

    Q1: {"county": "Mobile County", "population": 187041, "council_type": "Mayor-council", "population_year": 2020} | (no backlog_floor: the development database predates it)
    Q2: birmingham | council | regular | Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W. | 1
        birmingham | council | regular | Regular City Council Meeting- Night Meeting 5:00 Pre- Council | 1
        birmingham | council | regular | Regular City Council Meeting-Regions Field (Pre-Council 5:30 p.m.- No video) 1401 1st Ave. S. | 1
        homewood | other | regular | Pre-Council Work Session | 14
    Q3: no rows
    Q4: no rows
    Q5: ERROR:  relation "minutes_files" does not exist (the development database predates migration 050; the statement's form is the one `docs/specs/civicclerk-ingest.md` uses for the table)

Of Q2's four titles, the three of Birmingham read `council`, `regular` before and after M2, and Homewood's reads `council`, `work_session` before and after (its stored `other` is an old row of the development database, not something this plan changes).

M1's session, 2026-11-30. The opening `./tools/verify` at `2f60981`, before any edit, exited 0:

    3954 passed, 5 skipped, 4 xfailed, 2 warnings in 205.23s (0:03:25)   (unit+web+services)
    1182 passed, 2 warnings in 131.54s (0:02:11)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.11s                                       (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 350s.

With the five new tests written and `src/` untouched (the commit that holds them failing), the single-file command on each file:

    tests/integration/test_minutes_votes.py:
    FAILED ...::test_a_yt_row_on_the_date_is_not_counted_and_the_file_pairs_to_the_citys_own_meeting
    FAILED ...::test_a_date_whose_only_row_is_a_yt_row_is_no_meeting
    FAILED ...::test_a_paired_file_read_again_after_a_yt_row_arrived_pairs_again_and_keeps_votes_and_link
    3 failed, 62 passed, 1 warning in 8.31s
    tests/integration/test_youtube_sync.py: 34 passed, 1 warning in 3.02s

The third failure's assertion line read `assert [('211', 'no_meeting', 0)] == [('211', 'paired', 2)]`, the state the plan says today's code gives. The fourth new test, `test_a_meeting_with_no_external_id_is_counted_and_paired_to`, is among the 62 passes.

With `_pair`'s condition in place (the single-file command on each file):

    tests/integration/test_minutes_votes.py: 65 passed, 1 warning in 8.63s
    tests/integration/test_youtube_sync.py: 34 passed, 1 warning in 2.99s

The removal check, M1: three removals tried, each on a copy of the module's source compiled into the live module by a pytest plugin in the session scratchpad (no committed file edited), both files run against each copy; three of three failed a test, and no assertion was added after commit `47c2d6a`, which holds the tests failing.

    `external_id IS NULL OR` taken out of `_pair`: 1 failed, 98 passed
        FAILED ...::test_a_meeting_with_no_external_id_is_counted_and_paired_to   ([('f1', 'no_meeting', 0)] == [('f1', 'paired', 1)])
    the whole `yt-` condition replaced by TRUE: 3 failed, 96 passed (the three tests commit `47c2d6a` holds failing)
    `r["type_source"] == "calendar"` taken out of `_named_rows`: 2 failed, 97 passed
        FAILED ...::test_only_a_visible_granicus_committee_row_the_calendar_named_and_no_recording_holds
        FAILED ...::test_a_recording_gets_its_own_row_beside_a_meeting_made_from_the_committees_minutes   (['attach'] == ['create'])

M1's closing `./tools/verify` at `748b199`, exit 0 (integration rose by the five new tests, 1,182 to 1,187; the other tiers are as the opening run):

    3954 passed, 5 skipped, 4 xfailed, 2 warnings in 202.91s (0:03:22)   (unit+web+services)
    1187 passed, 2 warnings in 133.51s (0:02:13)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.56s                                       (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 350s.

M2's session, 2026-11-30. With the new tests written and `src/` untouched (the commit that holds them failing), the single-file command on the two unit files together, 58 tests more than the baseline's 126:

    tests/unit/test_youtube_titles.py tests/unit/test_helpers.py: 41 failed, 143 passed, 1 warning in 0.74s

The 41 are the five counts over the saved listings (`TestSavedListings`, all but `test_a_birmingham_title_with_a_dotted_date_keeps_it`), 24 of the 26 read examples (the two that pass are the dotted "Birmingham City Council Meeting 11.24.26" and the slashed "Mobile City Council meeting 1/5/2021"), four tests of the date rules, the seven pre-council titles, and `test_a_committees_pre_meeting_keeps_its_body`. A scratch script that calls today's `parse_title` and `group_videos` on the two listings with `today=date(2026, 11, 30)` printed today's figures, the ones Validation and Acceptance states:

    mobile_2026-11-30.txt readings 4 groups 4 {'council/regular': 4} no readable date 1374
    birmingham_2026-11-30.txt readings 981 groups 907 {'council/regular': 364, 'committee/regular': 467, 'council/special': 3, 'committee/special': 58, 'other/regular': 13, 'council/budget_hearing': 2} no readable date 58

With the two patterns, the weekday and the pre-council rule in place (and the two corrected assertions and the three added tests), the same command:

    tests/unit/test_youtube_titles.py tests/unit/test_helpers.py: 187 passed, 1 warning in 0.61s

which is 61 above the baseline's 126: `tests/unit/test_youtube_titles.py` alone printed `88 passed` (44 more than its 44), which leaves 99 for `tests/unit/test_helpers.py` (17 more than its 82). The scratch script on the new code printed the figures Validation and Acceptance states:

    mobile_2026-11-30.txt readings 1396 groups 1345 {'council/regular': 559, 'other/regular': 8, 'planning/regular': 210, 'board/regular': 142, 'council/work_session': 323, 'council/special': 5, 'committee/regular': 98} no readable date 13
    birmingham_2026-11-30.txt readings 1050 groups 944 {'council/regular': 396, 'committee/regular': 472, 'council/special': 3, 'committee/special': 58, 'other/regular': 13, 'council/budget_hearing': 2} no readable date 19

The author's script, run after the code with the two lines of Concrete Steps, printed `readable today: 1396; readable under the plan: 1396 ... none differ` and `titles whose class changes: 0 {}` for Mobile, and `readable today: 1050; readable under the plan: 1050 ... none differ`, `titles whose class changes: 0 {}` and `newly readable: 0 {}` for Birmingham, as Concrete Steps says it would once the checkout holds the rules; its group lines are the ones above.

The removal check, M2: 26 removals, each made in a copy of the module's source compiled into the live module by a pytest plugin in the session scratchpad (no committed file edited), the two unit files run against each copy. On the tests as they stood when the code was written, 21 failed a test, 3 failed none, and 2 were malformed (the plugin's search text doubled the pattern's backslashes, was not found, and the run ended in an internal error that measured nothing). The 3 got assertions and the 2 were made again; those five then each failed a test. The other 21 were not run again after the two tests were added. The count each printed, failed then passed:

    in `_find_date`: `_WORD_DATE` left out of the patterns 28/157; `_SPACED_DATE` left out 8/177; `_WORD_DATE` tried first 1/184; `_SPACED_DATE` tried before `_WORD_DATE` 1/184; an impossible date ends the search 2/183; an impossible date ends its pattern 1/184
    in `clean_title`: the weekday not removed 2/183; the weekday removed before any date shape 1/184
    in `_WORD_DATE`: no ordinal ending 5/180; no full stop or comma after the month 4/183 (made again); one comma at most after the day 4/183 (made again); months in full only 8/177
    in `_SPACED_DATE`: no look-behind 1/184; no look-ahead 1/184; a two-digit year only 1/184
    in `_session_kind`: the pre-council rule left out 18/167; the rule without its "council meeting" exception 7/178; the phrase replaced by a space 7/178; "council meeting" sought in the whole title 10/175; the rule placed after the budget and special tests 0/185, then 1/186 with the added test
    in `_PRE_COUNCIL`: no "city" 4/181; no "conference" 4/181; no "meeting" 8/177; a hyphen required 7/178; no leading word boundary 0/185, then 1/186; no trailing word boundary 0/185, then 1/186

M2's closing `./tools/verify` at `d7b9042`, exit 0 (the unit tier rose by the 61 new tests, 3,954 to 4,015; the other tiers are as M1's closing run):

    4015 passed, 5 skipped, 4 xfailed, 2 warnings in 202.13s (0:03:22)   (unit+web+services)
    1187 passed, 2 warnings in 131.54s (0:02:11)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.34s                                       (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 347s.

M3's session, 2026-11-30. With the new tests written and `src/` untouched (the commit that holds them failing), the single-file command on `tests/integration/test_youtube_sync.py`, 17 tests more than the 34 M1 left:

    13 failed, 38 passed, 1 warning in 4.73s

Each of the 13 fails in the way Plan of Work states for today's rule; the assertion lines, in the file's order:

    ..._becomes_a_work_session_row_beside_the_council_meeting       ['attach', 'attach'] == ['attach', 'create']
    ..._published_yesterday_waits_in_a_city_with_no_list            ['attach', 'attach'] == ['attach', 'defer']
    ..._lists_work_sessions_gets_the_pre_council_row_at_once        ['attach', 'attach'] == ['attach', 'create']
    ..._list_is_of_session_kinds_and_only_a_council_recording_is_hastened   ['defer', 'defer'] == ['create', 'defer']
    ..._council_recording_passes_over_a_pre_council_row_of_its_length       [] == [('M4Tmcc', True)]   (the council row holds nothing: the recording went to the `yt-` row)
    ..._joins_the_work_session_the_city_listed                      [('M4Tmcc', True), ('M4Tmpc', False)] == [('M4Tmcc', True)]   (both on the council row)
    ..._meets_two_work_session_rows_is_stored_nowhere               ['attach', 'attach'] == ['ambiguous', 'attach']
    ..._work_session_row_that_holds_a_recording_is_not_offered_another      ['attach'] == ['create']
    ..._work_session_row_taken_in_this_run_is_not_taken_twice       ['attach', 'attach'] == ['attach', 'create']
    ..._pre_council_row_is_not_absorbed_by_a_council_row_that_arrived_later 'absorb' not in ['absorb']
    ..._work_session_row_that_arrived_later_absorbs_no_council_recording    'absorb' not in ['absorb']
    ..._lists_its_bodies_leaves_the_others_out_and_says_so          ['attach', 'create', 'create'] == ['attach', 'left_out', 'left_out']
    test_left_out_is_the_last_action_a_report_counts                'unparsed' == 'left_out'

Four of the 17 pass on today's code, as they state what does not change: the second pass (two `skip_seen`), a regular council recording published yesterday still `defer`, and a city with no list or an empty one bringing in every body (two cases).

With the matching in place (the single-file command; 53 is the 51 above and the two tests added after `dc5723f`):

    tests/integration/test_youtube_sync.py: 53 passed, 1 warning in 4.95s

No existing test of the file was edited: the 34 tests M1 left are unchanged and pass. `git diff origin/main -- src/docket/worker/tasks.py scripts/backfill_youtube_meetings.py` printed nothing and exited 0.

The removal check, M3: 23 removals, each made in a copy of `src/docket/services/youtube_meetings.py` compiled into the live module by a pytest plugin in the session scratchpad (no committed file edited), `tests/integration/test_youtube_sync.py` run against each copy. 22 failed at least one test; one was malformed (Surprises & Discoveries). Two of the 22 fail only a test added after `dc5723f`. The count each printed, failed then passed:

    the city's list of bodies: the filter never applied 1/52; left-out groups still matched 1/52; membership by session kind in place of body 1/52; `ACTIONS` without `left_out` 1/52; an empty list read as a list that leaves all out 39/14 (malformed)
    the split: pre-council groups not split from the council groups 8/45; `council_rows` include work-session rows 1/52
    the rows a pre-council group looks at: any council row 3/50; a row that holds a recording 1/52; a row claimed in this run 1/52
    several work-session rows: attach to the first 1/52; create a row 1/52; the day not added to `ambiguous_days` 1/52
    no work-session row: `blocked` not passed 1/52 (0/51 without the added test); `at_once` not passed 1/52
    the wait: `at_once` never lifts it 2/51; no group is passed it 2/51; every council group is passed it 2/51; a regular council group is not passed it 1/52; a committee group of a listed kind is hastened 1/52
    absorption: a work-session row may absorb 1/52; a pre-council `yt-` row may be absorbed 1/52
    a row a pre-council recording took stays a committee candidate 1/52 (0/51 without the added test)

M3's closing `./tools/verify` at `b92593f`, exit 0 (integration rose by the 19 new tests, 1,187 to 1,206; the other tiers are as M2's closing run):

    4015 passed, 5 skipped, 4 xfailed, 2 warnings in 203.15s (0:03:23)   (unit+web+services)
    1206 passed, 2 warnings in 132.39s (0:02:12)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.34s                                       (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 350s.

M4's session, 2026-11-30. With the new tests written and `src/` untouched (the commit that holds them failing), the single-file command on the three files together, 14 tests more than the baseline's 30 (15 and 15) with no file for the migration:

    tests/integration/test_051_migration.py tests/web/test_meeting_recordings.py tests/integration/test_transcript_pipeline.py: 8 failed, 36 passed, 1 warning in 4.98s

The eight, with what each printed: the three of `test_051_migration.py` (`'docket.migrations.051_mobile_youtube_channel' in [...]` false for two, `ModuleNotFoundError` for the third); the three Mobile pages of `test_meeting_recordings.py` (the rail holds no `city channel`; the provenance reads `The council's YouTube channel titles this recording “Mobile City Pre-Council Meeting”.`; and `The council's YouTube recording names it.`); `test_transcript_debt_does_not_list_a_city_the_transcriber_does_not_serve` (the Mobile row is listed: `Left contains one more item: {'meeting_id': 98, 'meeting_title': 'Debt city test', ...}`); and `test_the_cities_listed_are_the_one_the_transcriber_serves` (`module 'docket.services.transcripts' has no attribute 'TRANSCRIBED_SLUGS'`). Six of the 14 pass on today's code, as they state what does not change: the five values of an owner that is not `city`, and the Birmingham row that is listed.

With the migration, the template's owner variable and the city limit in place (the single-file command on the three files together, then each alone):

    all three: 44 passed, 1 warning in 4.90s
    tests/integration/test_051_migration.py: 3 passed, 1 warning in 0.22s
    tests/web/test_meeting_recordings.py: 23 passed, 1 warning in 3.68s
    tests/integration/test_transcript_pipeline.py: 18 passed, 1 warning in 1.67s

44 is the 30 of the baseline and 14 new: 3 in the migration's file, 8 in the web file (three pages and five owner values) and 3 in the pipeline file. No existing assertion of the web file or the pipeline file was edited; the web file's helper `_meeting` gained a `session_kind` argument. `venv/bin/python -m docket.migrations.runner --status`, by hand with the `DATABASE_URL=$(tools/test-db)` prefix, ended:

    [applied] 50: docket.migrations.050_minutes_votes
    [applied] 51: docket.migrations.051_mobile_youtube_channel

`git grep -c "council channel" -- src/docket/web/templates/meeting_detail.html` printed nothing and exited 1.

The removal check, M4: 21 removals, each made in a copy held in memory by a pytest plugin in the session scratchpad (no committed file edited): the template's source altered as Jinja's loader hands it over, `src/docket/services/transcripts.py` compiled altered into the live module, the migration's `SQL_UP` or `SQL_DOWN` altered on the imported module, and the runner's list altered. The three files were run against each copy; 21 of 21 failed a test. The seven removals from `up for every city` onward were run a second time, each on a database built fresh, because the first pass ran them one after another on one database and the two that write to every city left Birmingham with Mobile's keys (Surprises & Discoveries); the figures below for those seven are the second pass's. One assertion was changed after `f9d5ac4`, the no-key case of the owner test (Surprises & Discoveries); none was added. The count each printed, failed then passed:

    the owner: always `council` 3/41; always `city` 9/35; read straight from the metadata 3/41
    the five strings, each put back to the council's: the channel titles 1/43; the recording names it 1/43; the row's own video 1/43; Watch on YouTube 2/42; the original source 1/43
    the transcript list: no city limit 1/43; Mobile in `TRANSCRIBED_SLUGS` 2/42
    the up: no channel id 1/43; no `youtube_meeting_types` 2/42; no `youtube_create_at_once` 1/43; no owner 1/43; for every city 5/39
    the down: keeps the channel id 1/43; keeps `youtube_meeting_types` 1/43; keeps `youtube_create_at_once` 1/43; keeps the owner 1/43; for every city 1/43
    the migration left out of the runner's list 2/42

Two clauses have no removal that a test can tell from the code: the template reads the metadata as `partials/city_lead.html` does (`municipality.metadata if municipality.metadata is defined else {}`, then `or {}`), and `municipalities.metadata` is `JSONB NOT NULL DEFAULT '{}'` (migration 029) and `query.get_municipality` selects every column, so the page never meets a city without the value.

M4's closing `./tools/verify`. The first, at `7519f56`, exited 1: `1 failed, 1211 passed` in the integration tier, the one being the assertion of `tests/integration/test_040_migration.py` that Surprises & Discoveries describes, with the other five checks passing. The second, at `f05fd25`, exit 0 (unit, web and services rose by the 8 new web tests, 4,015 to 4,023; integration by the 6 new tests, 1,206 to 1,212):

    4023 passed, 5 skipped, 4 xfailed, 2 warnings in 200.62s (0:03:20)   (unit+web+services)
    1212 passed, 2 warnings in 133.17s (0:02:13)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.00s                                       (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 347s.

M5's session, 2026-11-30. The acceptance commands, run at `a3d3d9d` after the three commits of documents:

    grep -c '^| D84 ' docs/DEBT.md                           0   (exit 1)
    grep -c 'mobile-recordings-from-youtube' docs/DEBT.md    8   (rows D93, D101, D136 and D217 to D221, one line each)
    ls docs/decisions | wc -l                                141 (138 before: records 0138, 0139, 0140)
    grep -c 'youtube_meeting_types' docs/specs/meeting-types.md   1   (the count is of lines; the key is named once, in "The YouTube channels")
    tools/check-plans                                        plans: 1 of 1 ok

`grep -o '^| D[0-9]* ' docs/DEBT.md | sort | uniq -d` printed nothing: no row id occurs twice in the register. The ids on the refs this checkout holds, read before any was taken: of the 18 branches under `origin/`, the highest decision record is `0137` and the highest debt row `D216`, both on `origin/main` (`59a487b`).

M5's closing `./tools/verify` at `a3d3d9d`, exit 0 (every total is as M4's second closing run; this milestone changed documents only):

    4023 passed, 5 skipped, 4 xfailed, 2 warnings in 205.02s (0:03:25)   (unit+web+services)
    1212 passed, 2 warnings in 134.66s (0:02:14)                          (integration)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 9.92s                                        (transcriber)
    plans: 1 of 1 ok
    verify: all 6 checks passed in 353s.

## Interfaces and Dependencies

No new dependency. Nothing here is imported by the transcriber.

In `src/docket/services/youtube_meetings.py`, beside `_DATE_TOKEN` (unchanged):

    _WORD_DATE = re.compile(
        r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?"
        r"|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s*,?\s*(\d{1,2})(?:st|nd|rd|th)?\s*[,.]*\s*(\d{4})\b",
        re.IGNORECASE,
    )
    _SPACED_DATE = re.compile(r"(?<![\d./])(\d{1,2}) (\d{1,2}) (\d{4}|\d{2})(?!\d)")
    _WEEKDAY_TAIL = re.compile(r"\b(?:mon|tues|wednes|thurs|fri|satur|sun)day\s*,?\s*$", re.IGNORECASE)

`_WORD_DATE`'s month is its first three letters, lower-cased, looked up in January to December; its year is always four digits. `_SPACED_DATE` reads month, day, year, a two-digit year being 2000 plus it, as `_DATE_TOKEN` does. `_find_date(title) -> tuple[re.Match, date] | None` keeps its shape and walks `finditer` of each pattern in turn, passing over a match `date()` refuses; `clean_title` tells a `_WORD_DATE` match by `match.re is _WORD_DATE`. `ACTIONS` ends with `"left_out"`. `_Run.create_or_defer(group, blocked, *, at_once=False)`. `sync_city` keeps its signature.

In `src/docket/adapters/_helpers.py`:

    _PRE_COUNCIL = re.compile(r"\bpre[\s-]*(?:city\s+)?(?:council|conference|meeting)\b", re.IGNORECASE)
    _COUNCIL_MEETING = re.compile(r"\bcouncil\s+meeting\b", re.IGNORECASE)

and in `_session_kind(t)`, after the `work session` test:

    if _PRE_COUNCIL.search(t) and not _COUNCIL_MEETING.search(_PRE_COUNCIL.sub("|", t)):
        return "work_session"

Worked on "mobile city council pre-council meeting": the phrase "pre-council" is replaced, giving "mobile city council | meeting", which does not hold "council meeting", so the kind is `work_session`. Worked on "regular city council meeting (5:30 p.m. pre-council) - loveman village": replaced, "regular city council meeting (5:30 p.m. |) - loveman village" still holds "council meeting", so the rule does not fire and the kind is `regular`. Replacing with a space instead of `|` would join "council" and "meeting" across the removed phrase in the first example and misread it; the bar is what keeps them apart.

In `src/docket/services/minutes_votes.py`, `_pair`'s statement reads:

    SELECT id, external_id, meeting_date FROM meetings
     WHERE municipality_id = %s AND meeting_date = %s
       AND (external_id IS NULL OR external_id NOT LIKE 'yt-%%')

In `src/docket/services/transcripts.py`: `TRANSCRIBED_SLUGS: tuple[str, ...] = ("birmingham",)`, and `list_transcript_debt(municipality_id, limit=50)` keeps its signature and its row shape.

City metadata keys, all optional: `youtube_channel_id` (exists; the channel), `youtube_meeting_types` (new; a list of `meeting_type` values, absent or empty meaning all), `youtube_create_at_once` (new; a list of `session_kind` values whose council recordings are created without the three-day wait, absent or empty meaning none), `youtube_channel_owner` (new; `city`, anything else or absent meaning `council`).

Successor plans, not yet written: one that has the transcriber and the worker's transcript stages serve Mobile (and widens `TRANSCRIBED_SLUGS`), and one for Mobile's city page.
