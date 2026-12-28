# Birmingham vote links, stop the damage: no vote is linked to an agenda heading, a hidden link stays hidden and says why, and every vote is in one counted state

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub files each Birmingham City Council vote under the agenda item it was on, so that an item's page can say "9–0, passed" and a meeting's page can say what each roll call was about. A reading of production on 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/README.md`) found that a large share of those filings point at rows that are not items at all. The video player's list for a meeting holds headings such as `ROLL CALL`, `REQUEST FROM THE PUBLIC` and `OLD AND NEW BUSINESS` beside the real items, each heading is stored as an `agenda_items` row, and the matcher treats every row of the meeting as a candidate. Counted by title on production that day, 1,708 of the 5,377 active one-to-one links from minutes votes (31.8%) name a heading, as do 1,579 consent links and 17 video links, and in a sample of 100 links 49 read wrong. So the published figure of 62.1% of Birmingham votes linked (6,534 of 10,520, `docs/research/2026-12-26-vote-link-baseline/`) overstates what is rightly linked, and a reader who opens the `ROLL CALL` row of a meeting is shown a vote on a liquor licence.

This plan is the first of six agreed steps (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5, agreed by the operator on 2026-12-27). It makes no link better; it stops the making of bad ones, takes the known bad ones off the pages, and gives the later steps a count they can trust. After it, five things are true. The matcher never files a vote under a heading, by any of its paths. A link that was hidden is never brought back or rewritten by the matcher, and the matcher no longer reports it as a match. Every hidden link from then on records why it was hidden, and a vote the operator has ruled to have no agenda item (a motion to approve the minutes, a motion to adjourn) is marked so and left alone by the matcher. The operator has a script that lists every active link to a heading, hides them in one guarded write that deletes nothing and saves what it changed, and prints `nothing to do` when run again. And one check command puts every Birmingham vote in exactly one of four states (linked, no item, source missing, waiting) and fails when a link points at a heading.

How to see it working. In the repository, the tests named under Validation and Acceptance fail before each milestone's change and pass after, and `./tools/verify` passes at the end of every milestone. On production, after the operator's steps in `docs/runbooks/birmingham-heading-links.md` (written by this plan's last milestone, run by the operator after the merge): `scripts/hide_heading_links.py check --city birmingham` prints `an active link to a heading=0` and `check: ok`; the item page of a `ROLL CALL` row shows no vote; and the linked rate that command prints is the true baseline the later steps are measured against. It will be lower than 62.1%, by something near the 1,700 votes whose only link was to a heading, and that drop is the point.

## Progress

Eight milestones, each one session. A completed entry is written as `- [x] (YYYY-MM-DD HH:MMZ) <text>` with the time the work was observed, never an estimate, and an entry's text is never reworded once written (decision `0037`; the judge in `docs/capabilities/judge-milestone.md` identifies entries by their text). As authored on 2026-12-28 (UTC; 2026-12-27 Central), nothing has been executed.

- [x] (2026-12-28 05:57Z) M1: a migration adds `vote_agenda_items.deactivated_reason`, `votes.no_item_reason` and `votes.vote_role`, each nullable with a CHECK on its values, with a down path; `tests/integration/test_053_migration.py` (or the number the session takes) fails before the migration exists and passes after.
- [x] (2026-12-28 06:15Z) M2: a heading row is never a candidate of the matcher: `is_heading` in `src/docket/analysis/agenda_match.py` states the rule once, and the one-to-one text tiers, the consent paths and the video timestamp rule of `src/docket/analysis/vote_matcher.py` pass over such a row; the new tests fail before the change and pass after, and the existing fixtures that seeded an item with no marker and no description are restated.
- [ ] M3: the item-number tier is off for an archived meeting, a pair whose link exists and is inactive is skipped and not counted, and a vote with a `no_item_reason` is passed over by every path of the matcher; the tier order has one owner that the recovery's `next match` also calls; the new tests fail before and pass after.
- [ ] M4: every existing path that hides a link writes its reason (`consent_pulled`, `near_cue_rematch`, `number_ruling`, `reread`), every path that brings a link back clears the reason and leaves alone a link hidden as `heading`, and a link carried across a replacement of Mobile's reader votes keeps its reason; one test per path fails before and passes after.
- [ ] M5: `src/docket/services/heading_links.py` and `scripts/hide_heading_links.py list` print, read-only, every active link to a heading grouped by heading and kind, mark the votes whose heading was the minutes, the roll call or the adjournment as likely `procedural`, say what the daily matching would do with each vote once its link is hidden, and save the rows and the proposed rulings to files; proved on seeded rows.
- [ ] M6: `scripts/hide_heading_links.py apply` hides the listed links in one guarded statement that sets `is_active` false and `deactivated_reason` `heading`, locks as manual the links a written ruling keeps, refuses and rolls back when the row count is not the one expected, saves the rows first, deletes nothing, and prints `nothing to do` on a second run; proved on seeded rows, the runbook's lines included.
- [ ] M7: `scripts/hide_heading_links.py no-item` marks the votes a written ruling names as `procedural` or `off_agenda`, guarded and saved the same way, and `scripts/hide_heading_links.py check` puts every vote of the city in one state and fails on an active link to a heading, on a vote with both an active link and a no-item reason, and on an active link that carries a reason; proved on seeded rows, the runbook's lines included.
- [ ] M8: the close: `docs/runbooks/birmingham-heading-links.md` holds the operator's steps and the two rulings files exist; `docs/specs/votes.md`, `docs/specs/operations.md`, `docs/specs/index.md`, `docs/birmingham/03-votes-and-facts.md` and `GOALS.md` state what is now true; the durable decisions are in `docs/decisions/`; `docs/DEBT.md` carries the operator's after-merge steps and the rows this plan re-deferred.

## Surprises & Discoveries

As authored on 2026-12-28 (UTC), nothing has been executed. What the author found while reading the code that the outline did not say is under "What the code says that the outline did not" in Context and Orientation; a milestone session appends here what it did not expect, with the command and what it printed.

- Observation: the four counts the operator runs before the merge (Q1 to Q4 under "Counts the operator runs before the merge") were run on production on 2026-12-28 05:46 UTC by the operator's session, read-only, and every assumption held. The full output is `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-counts-q1-q4.txt`.
  Evidence: Q1, 3,577 active non-manual links to a row under the rule: 1,848 one-to-one from minutes votes (1,535 `text_similarity`, 222 `structured_fact`, 87 `item_number`, 4 `resolution_number`), under the 2,200 the design set as its alarm; 1,710 consent (1,628 `consent_block_named` on 809 votes, 77 `consent_block_default`, 5 `consent_enumerated`), a little over the 1,580 assumed; 19 video. Q2, every group of 50 links or more is a heading a reader would call one (`CONSIDERATION OF CONSENT AGENDA` 856, `ROLL CALL` 658, `APPROVAL OF CONSENT AGENDA` 617, `APPROVAL OF THE CONSENT AGENDA` 278, `REQUEST FROM THE PUBLIC` 225, `OLD AND NEW BUSINESS` 216, `COMMUNICATIONS FROM THE CITY CLERK` 160, `PLEDGE OF ALLEGIANCE` 129, `INVOCATION` 93, `STATEMENT OF CONDUCT OF BUSINESS` 78); the groups that read as business (`UC REQUEST`, `NOMINATIONS TO BOARDS AND AGENCIES`, a mistyped marker such as `IITEM 5.` or `CONSENT TEM 7.`, a resolution stored with no marker) hold 8 links or fewer each. Q3, all 201 `item_number` links are in archived meetings. Q4, two rows, both Birmingham: 10,241 `minutes_text` votes and 279 `video_ocr`.

The observations below are the M1 session's (Claude, a milestone session started by the operator's session, 2026-12-28 UTC), each from a command the session ran in this worktree.

- Observation (M1, 2026-12-28): the starting state. `./tools/verify`, run at commit `56ed33d` with `git status --short` printing nothing and before any edit, exited 0 and ended `verify: 115s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 115s.` Its two pytest tiers printed `5161 passed, 5 skipped, 4 xfailed, 10 warnings in 49.46s` (unit, web and services) and `1227 passed, 17 warnings in 29.11s` (integration). The session had been told that five tests of `tests/integration/test_035_migration.py`, `test_036_migration.py` and `test_transcriber_role.py` fail on this machine for want of a role privilege; none failed in this run.
  Evidence: the run's output, kept in the session's scratch directory and not in the repository; the lines quoted are its last two and the two pytest summaries.

- Observation (M1, 2026-12-28): the before state, with `tests/integration/test_053_migration.py` written and no migration 053 in the tree. `DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/integration/test_053_migration.py tests/integration/test_050_migration.py -q -p no:cacheprovider -rfE` printed `exit=1` and `5 failed, 6 passed, 1 warning in 1.45s`. The five are the five functions of the new file, and each fails on the line that reads the module, `ModuleNotFoundError: No module named 'docket.migrations.053_vote_link_reasons'` (the text occurs five times in the output); the six that pass are `test_050_migration.py`. This is the state of the commit that holds the tests failing.
  Evidence: the command above; `grep -c "ModuleNotFoundError: No module named 'docket.migrations.053_vote_link_reasons'"` over its saved output printed `5`.

- Observation (M1, 2026-12-28): the after state, with `src/docket/migrations/053_vote_link_reasons.py` written and appended to `MIGRATIONS` in `src/docket/migrations/runner.py`. The same command printed `exit=0` and `11 passed, 1 warning in 2.25s`: the five new functions and the six of `test_050_migration.py`, which takes migration 050 down and up on a database that holds 053 and whose comparison of the columns of `votes` before and after is unchanged by three more columns, as the Plan of Work read it. The grep the Plan of Work asks for before writing the test (`vote_agenda_items`, `no_item`, `deactivated` over `tests/integration/test_0*_migration.py`) printed nothing, so no other migration test names the link table or the new columns.
  Evidence: the command of the entry above, run again; and `DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m docket.migrations.runner --status | tail -2`, the M1 line of Concrete Steps, which printed

        [applied] 52: docket.migrations.052_agenda_item_redirects
        [applied] 53: docket.migrations.053_vote_link_reasons

- Observation (M1, 2026-12-28): one clause of the migration cannot be told from its absence. The down's three `DROP CONSTRAINT IF EXISTS` statements can be taken out with every test passing, because PostgreSQL drops a CHECK constraint that names one column together with that column, and the down drops the columns next. `tests/removals/birmingham-vote-links-stop-the-damage/m1.json` holds that removal (the last of its 29) with a `survives` reason. The statements stay: the Plan of Work asks for them ("The down drops the three constraints and the three columns"), and they say what the down undoes, as the down of `044_hidden_reason` does.
  Evidence: the removal check's line for it, in the run recorded below: `029 survived: the down drops the three constraints by name [src/docket/migrations/053_vote_link_reasons.py] 5 tests passed; accepted: ...`.

- Observation (M1, 2026-12-28): the removal check. `tools/removal-check tests/removals/birmingham-vote-links-stop-the-damage/m1.json`, run at commit `2e18673` on a clean tree, exited 0. Its first line: `removal-check: commit 2e18673d9981 tree clean | removals tests/removals/birmingham-vote-links-stop-the-damage/m1.json sha256 ca388405c10d | 29 removals | 1 test sets | timeout 300s`. Its last: `removal-check: 29 tried: 28 failed a test, 1 survived (1 accepted), 0 timed out, 0 refused. As the file expects.` The 28 are: the module's line in the runner's list; each of the three CHECK constraints taken out whole; a value taken out of each list and a value of another column's list let into each; the values matched after trimming and lower-casing; each column made not nullable or given a default; a statement that writes a reason on links already hidden; a constraint that ties the reason to `is_active`; each `IF NOT EXISTS` and each `DROP CONSTRAINT IF EXISTS` of the up; each column drop of the down and each of its `IF EXISTS`. No assertion was added after the commit that holds the tests failing (`3a4f1a9`): the test file is as that commit has it.
  Evidence: the command above; `git diff --stat 3a4f1a9 HEAD -- tests/integration/test_053_migration.py` prints nothing.

- Observation (M1, 2026-12-28): the closing run. `./tools/verify` at commit `2e18673` on a clean tree exited 0 and ended `verify: 105s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 105s.` Its integration tier printed `1232 passed, 17 warnings in 26.78s`, five more than the starting run's 1227, which is the five functions of the new file; the unit, web and services tier printed `5161 passed, 5 skipped, 4 xfailed, 10 warnings in 43.27s`, the starting run's counts. `git status --short` printed nothing after it.
  Evidence: the run's seven summary lines, each `... ok`: `test-db`, `unit+web+services` (44s), `integration` (28s), `judge-fixtures`, `workflows`, `transcriber` (11s), `plans`, `removal-check-fixtures` (20s).

The observations below are the M2 session's (Claude, a milestone session started by the operator's session, 2026-12-28 UTC), each from a command the session ran in this worktree.

- Observation (M2, 2026-12-28): the before state, with the nine new tests written and no change under `src/`. `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit/test_agenda_match.py tests/unit/test_vote_matcher.py -q -p no:cacheprovider -rfE` printed `exit=1` and `9 failed, 107 passed, 1 warning in 3.48s`. The nine are the new functions, and each fails as Validation said it would on the roster the test database holds for Birmingham (the meeting is seeded under the city with slug `birmingham`, whose roster migration 005 seeds; no Smith or Jones is needed, the vote texts are lower-case and the structured-fact tier finds no proper noun in them): `test_is_heading_is_no_marker_and_no_description` and `test_candidate_items_are_the_rows_that_are_not_headings_in_order` on the import of a name that does not exist; `test_match_rows_calls_a_heading_not_an_item` on `has no attribute 'is_heading'`; `test_a_vote_whose_text_names_only_the_heading_gets_no_link` with one `text_similarity` link to the `ROLL CALL` row where none is expected; `test_a_heading_no_longer_ties_with_the_item_voted` with no link where one to row I is expected; `test_a_consent_vote_is_not_linked_to_a_heading_flagged_consent` with a `consent_block_named` link to the heading beside the item's; `test_a_consent_vote_in_a_meeting_whose_only_consent_rows_are_headings_gets_no_link` with `assert 2 == 0`; `test_strict_reparse_does_not_add_a_link_to_a_heading` with the heading's id resolved where the empty set is expected; `test_a_video_vote_whose_cue_is_a_heading_gets_no_link` with a `timestamp` link to the heading. This is the state of the commit that holds the tests failing.
  Evidence: the command above; its `FAILED` lines name the nine and no other test.

- Observation (M2, 2026-12-28): how many existing tests the rule breaks, measured with the rule in (`is_heading`, `candidate_items` and the four applications of the Plan of Work written) and no seed mended. The fast tiers, `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider -n auto --dist loadfile -rfE`, printed `23 failed, 5147 passed, 5 skipped, 4 xfailed, 10 warnings in 43.00s`; the integration tier, the same line over `tests/integration`, printed `1232 passed, 17 warnings in 27.93s`. The 23 are in two files: 20 in `tests/unit/test_vote_matcher.py` (every test of the fixtures `sample_vote_and_item`, `consent_block_meeting` and `cued_meeting` that expects a link) and 3 in `tests/services/test_vote_number_recovery.py` (`test_the_next_match_follows_the_matchers_tiers_in_their_order`, `test_the_matchers_next_run_after_a_deactivation`, `test_the_matchers_run_after_the_apply_and_the_deactivation_is_what_the_listing_said`, each at the line that runs the matcher itself after the listing). None is in `tests/unit/test_vote_matcher_v2.py`, `tests/services/test_minutes_reread.py`, `tests/unit/test_minutes_adoption.py` or `tests/unit/test_worker_tasks.py`, which the plan named as files that seed items and call the matcher. 23 tests in two files is under the split rule of the Plan of Work (about forty tests in more than four files), so the milestone was not split.
  Evidence: the two commands above; `grep -E "^FAILED"` over the saved output, counted by file, printed `3 FAILED tests/services/test_vote_number_recovery.py` and `20 FAILED tests/unit/test_vote_matcher.py`.

- Observation (M2, 2026-12-28): a failing test is not the whole measure. Six more existing tests seeded a row the rule drops and passed all the same, because what they assert is that no link is written or because the item they expect has a marker. The session found them by a line added for the measurement and taken out again (never committed): `candidate_items` and the timestamp rule's skip appended the running test's id, from `PYTEST_CURRENT_TEST`, to a file whenever a heading was passed over. Over both tiers that named 29 existing tests in four files: the 23 above; four more of `tests/unit/test_vote_matcher.py` (`test_match_substantive_skips_consent_block_votes`, `test_match_votes_skips_reparse_when_adopted_meeting_has_nothing_provisional`, `test_near_cue_rule_leaves_a_manual_link_alone`, `test_strict_reparse_promotes_provisional_to_official`); `tests/integration/test_minutes_votes.py::test_the_adoption_sweep_attaches_nothing_to_a_reader_vote` (its three items were headings, so it would have passed with the reader's exclusion gone); and `tests/integration/test_vote_matcher_v2_integration.py::test_match_votes_links_vote_1342_to_quitclaim_item` (its two distractor rows were headings, so the vote was matched against one row and not three). Left as they were, those six would have gone on passing while proving less than they say. After the seeds were mended the same measurement named only the session's own seven tests that seed a heading on purpose.
  Evidence: the instrumented runs printed `23 failed, 5147 passed, ...` and `1232 passed, ...` before the mends (36 distinct test ids in the file, 29 of them existing tests) and `5170 passed, 5 skipped, 4 xfailed, 10 warnings in 42.91s` and `1232 passed, 17 warnings in 27.22s` after (7 ids, all new tests); `grep -c _note_dropped src/docket/analysis/vote_matcher.py` then printed `0`.

- Observation (M2, 2026-12-28): the smallest mend the Plan of Work names, a description in the seed helper, could not be used in `tests/services/test_vote_number_recovery.py`. With `_item` writing the title as the description, `test_the_listing_says_what_the_next_match_would_be` failed on `assert x["item"] == {"item_number": "3", "title": "A Resolution amending Resolution No. 1969-25", "description": ""}`: the listing's record carries the stored description, and that test pins it as empty for an item of the same fixture (`linked`) whose rows another test needs the matcher to link. The helper was put back as it was and the three tests that run the matcher restate their own meeting's rows first (Decision Log). No assertion of any existing test was changed.
  Evidence: the run with the helper changed printed `1 failed, 5169 passed, 5 skipped, 4 xfailed, 10 warnings in 43.65s`, the one being that test with `{'description': 'A Resolution amending Resolution No. 1969-25'} != {'description': ''}`; `git diff a0d4134 -- tests | grep -E "^[-+]" | grep -vE "^(\+\+\+|---)" | grep -n assert` printed nothing.

- Observation (M2, 2026-12-28): the after state. The command of the before state printed `116 passed, 1 warning in 3.37s`: the nine new tests and the 107 that passed before.
  Evidence: `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit/test_agenda_match.py tests/unit/test_vote_matcher.py -q -p no:cacheprovider -rfE`, run with the rule in and the seeds mended.

- Observation (M2, 2026-12-28), for M3: between this milestone and the next the listings and the matcher disagree about a heading. `_next_match` in `src/docket/services/vote_number_recovery.py` still calls the four tiers over every row, so a `next match` can name a heading that the matcher will not link; M3 closes that by sending both through `first_tier_match`. When it does, the rows of the fixtures `linked` and `_vote_that_will_hold_a_number` in `tests/services/test_vote_number_recovery.py` (seeded by `_item` with no marker and no description, so headings) drop out of every `next match` the listing tests assert, and those tests will need their rows restated; `_as_pdf_rows(meeting_id)`, added to that file by this milestone, does it for a test that does not also assert an empty stored description, and `test_the_listing_says_what_the_next_match_would_be` does assert one. Both fixtures' meetings are clips (`LINK_CLIP`, `WILL_HOLD_CLIP`), so the item-number expectations of those tests are the ones the Plan of Work for M3 already says are restated.
  Evidence: `grep -n "_try_" src/docket/services/vote_number_recovery.py` shows the chain of four tiers in `_next_match`, unchanged by this milestone (lines 657 to 660); the test named above, read in the file.

- Observation (M2, 2026-12-28): the removal check. `tools/removal-check tests/removals/birmingham-vote-links-stop-the-damage/m2.json`, run at commit `0347e39` on a clean tree, exited 0. Its first line: `removal-check: commit 0347e3951e5f tree clean | removals tests/removals/birmingham-vote-links-stop-the-damage/m2.json sha256 705f6cba9a41 | 16 removals | 1 test sets | timeout 300s`. Its last: `removal-check: 16 tried: 16 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.` The 16, over the two test files of the milestone (116 tests): each half of `is_heading` taken out (the marker, the description); a description of white space read as a description; `match_rows` testing the description itself in place of asking `is_heading`; `candidate_items` returning every row, and returning them in reverse; the filter taken out of the text tiers, of the consent paths and of the enumerated resolver, one at a time; the consent SELECT without the description; the timestamp rule's skip taken out; headings taken out of the cue points (the Decision Log's "Headings are not taken out of the list of cue points": the vote at 250 seconds is then linked to the first row); the timestamp SELECT without the description and without the title; the log line at DEBUG; the log line naming the vote in place of the item. No assertion was added after the commit that holds the tests failing (`a0d4134`): `tests/unit/test_agenda_match.py` is as that commit has it, and `tests/unit/test_vote_matcher.py` differs from it only in the three fixtures' seeds and docstrings.
  Evidence: the command above; `git diff --stat a0d4134 HEAD -- tests/unit/test_agenda_match.py` prints nothing, and the hunks of `git diff a0d4134 HEAD -- tests/unit/test_vote_matcher.py` are six (`grep -c "^@@"` printed `6`), a docstring and an INSERT in each of `sample_vote_and_item`, `consent_block_meeting` and `cued_meeting`.

- Observation (M2, 2026-12-28): the closing run. `./tools/verify` at commit `0347e39` on a clean tree exited 0 and ended `verify: 104s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 104s.` Its unit, web and services tier printed `5170 passed, 5 skipped, 4 xfailed, 10 warnings in 42.56s`, nine more than the 5161 of the M1 session's closing run, which is the nine new tests; its integration tier printed `1232 passed, 17 warnings in 27.09s`, that run's count. `git status --short` printed nothing after it.
  Evidence: the run's summary lines, each `... ok`: `test-db`, `unit+web+services` (44s), `integration` (28s), `judge-fixtures`, `workflows`, `transcriber` (10s), `plans`, `removal-check-fixtures` (21s).

The observations below are the M3 session's (Claude, a milestone session started by the operator's session, 2026-12-28 UTC), each from a command the session ran in this worktree.

- Observation (M3, 2026-12-28): the before state, with the new tests written and no change under `src/`. `DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python -m pytest tests/unit/test_vote_matcher.py tests/services/test_vote_number_recovery.py tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE` printed `exit=1` and `13 failed, 171 passed, 1 warning in 19.03s`. The thirteen are new functions and no existing test: in `tests/unit/test_vote_matcher.py`, `test_is_archived_meeting_is_an_external_id_of_digits_only` and the three `test_first_tier_match_...` on the import of a name that does not exist; `test_match_substantive_asks_first_tier_match` with the stand-in never asked (`assert [] == [(44, [95, 96, 97], True)]`); `test_the_item_number_tier_is_off_for_an_archived_meeting` with one `item_number` link where none is expected; the two `test_upsert_link_returns_...` with `assert None is False` and `assert None is True`; `test_a_hidden_consent_link_is_not_rewritten_or_counted` with `assert 4 == 1`; `test_a_hidden_timestamp_link_is_not_rewritten_or_counted` with `assert 2 == 1`; `test_a_vote_ruled_to_have_no_item_is_passed_over_by_every_path` with `assert (1, 1, 1) == (0, 0, 0)`; in `tests/services/test_vote_number_recovery.py`, `test_the_next_match_leaves_out_headings_and_the_item_number_tier_of_a_clip` with a heading named by the item-number tier where None is expected; in `tests/services/test_minutes_reread.py`, `test_plan_links_asks_the_tiers_as_the_matcher_does_of_a_clip_and_of_another_meeting` with `KeyError: 'archived'`. The two cases of `test_the_item_number_tier_still_runs_for_a_meeting_that_is_not_a_clip` pass, as Validation says they do before and after. This is the state of the commit that holds the tests failing; the restated `test_match_votes_for_meeting_ignores_inactive_ghost_links` and the restated item-number expectations are in the commit that holds the change, since each is an existing test that passes until then.
  Evidence: the command above; its `FAILED` lines name the thirteen and no other test.

- Observation (M3, 2026-12-28): how many existing tests the rules break, measured with the rules in (`first_tier_match`, `is_archived_meeting`, the bool of `_upsert_link`, the `no_item_reason` clauses, `_next_match` and its two callers) and no existing test touched. The fast tiers, `DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider -n auto --dist loadfile -rfE`, printed `8 failed, 5177 passed, 5 skipped, 4 xfailed, 10 warnings in 42.99s`; the integration tier, the same line over `tests/integration`, printed `1232 passed, 17 warnings in 27.59s`. The eight, in three files: `tests/unit/test_vote_matcher.py::test_match_votes_for_meeting_ignores_inactive_ghost_links` (`assert 0 == 1`, the expectation the Plan of Work restates); six of `tests/services/test_vote_number_recovery.py` (`test_the_listing_says_what_the_next_match_would_be`, `test_the_next_match_follows_the_matchers_tiers_in_their_order`, `test_a_link_found_again_with_the_recovered_number_is_marked`, `test_the_listing_says_how_each_link_stands`, `test_the_matchers_next_run_after_a_deactivation`, `test_the_next_match_is_asked_with_the_number_the_vote_will_hold`), each on a `next match` that was a heading of the fixture or the item-number tier's answer in a clip, as the M2 session's note said they would; and `tests/services/test_minutes_reread.py::test_plan_links_of_a_corrected_substantive_vote`, whose row `Remarks of Councilmember Tyson` has no description and so is a heading (`TypeError: string indices must be integers` where the `next match` was `none`). The M2 session had measured no test of `test_minutes_reread.py` as touched, because until this milestone the re-read's `next match` did not pass through `candidate_items`. Eight tests in three files is under the split rule, and the milestone was not split.
  Evidence: the two commands above; the `FAILED` lines of the first name the eight.

- Observation (M3, 2026-12-28): the tests that pass on rows the rules drop, found as the M2 session found its six: a line added to `first_tier_match` for the measurement and taken out again (never committed) wrote the running test's id to a file whenever a heading was left out of the rows it was given, or the item-number tier would have answered in an archived meeting. Over both tiers it named sixteen existing tests: the eight above; the two tests of the M2 session that seed a heading on purpose; `test_the_matchers_run_after_the_apply_and_the_deactivation_is_what_the_listing_said` (the item-number tier would have answered second; the number tier answers first, before and after, so nothing in it changes); and five that pass and assert nothing a `next match` or a tier's answer bears on (`test_a_shared_excerpt_is_read_at_the_hits_own_place`, `test_the_link_listing_holds_back_a_withheld_vote`, `test_the_listing_reads_the_passage_from_the_minutes_when_cached_and_the_window_otherwise` and `test_the_listing_writes_nothing` in the recovery's file, which assert the passage, the recovered number and that nothing is written; `test_apply_deactivates_and_never_deletes_a_link` and `test_plan_keeps_manual_and_inactive_links` in the re-read's, where the heading rows are the items of manual and hidden links, whose verdicts come from the link's own flags, and the tier answers with the vote's own item, which has a description). Those were left as they are (Decision Log).
  Evidence: the instrumented runs printed `8 failed, 5177 passed, 5 skipped, 4 xfailed, 10 warnings in 44.03s` and `1232 passed, 17 warnings in 27.46s`; the file's lines, counted by test id, are the sixteen and the session's own new tests; `grep -c "_os\|m3-note" src/docket/analysis/vote_matcher.py` then printed `0`.

- Observation (M3, 2026-12-28): the after state. With the rules in, the seeds mended and the expectations the Plan of Work names restated, the command of the before state printed `184 passed, 1 warning in 19.38s` (the thirteen that failed, the 171 that passed), and the fast tiers printed `5185 passed, 5 skipped, 4 xfailed, 10 warnings in 45.03s`, fifteen more than the 5170 of the M2 session's closing run: the thirteen and the two cases of `test_the_item_number_tier_still_runs_for_a_meeting_that_is_not_a_clip`.
  Evidence: `DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python -m pytest tests/unit/test_vote_matcher.py tests/services/test_vote_number_recovery.py tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE`, and the fast-tier command of the entry above.

- Observation (M3, 2026-12-28), for M5 and the later steps: the number tier is still asked over every row, headings included, in three places that are not `_next_match`, and this milestone left them, since the Plan of Work names only `_next_match`. `found_again` in `list_links` (`src/docket/services/vote_number_recovery.py`, the `again = _try_resolution_match(...)` over `items`), the `would_link_item` of `plan_recovery` in the same module (two calls of `_try_resolution_match`), and the correction of stored numbers in `src/docket/services/vote_numbers.py` each call `_try_resolution_match` with the meeting's rows unfiltered. So a listing can say a link is `found again`, or that the number tier `would newly link` a vote, for a row that is a heading whose title holds a resolution number, which the matcher will not link. Q2 of the operator's counts found such rows rare (`a resolution stored with no marker`, 8 links or fewer a group). Nothing is written by any of the three.
  Evidence: `grep -n "_try_resolution_match\|candidate_items" src/docket/services/*.py` printed five lines, the import and lines 553, 556 and 806 of `vote_number_recovery.py` and the import and line 181 of `vote_numbers.py`, and no `candidate_items`.

- Observation (M3, 2026-12-28), a correction of two entries above and of one Decision Log entry: the instrumented measurement named sixteen existing tests, and they are seven of the eight that failed (the ghost-link test fails on the count and the rewritten row, not on a row left out, and was not named), the two tests of the M2 session, `test_the_matchers_run_after_the_apply_and_the_deactivation_is_what_the_listing_said`, and six that pass and were left as they are, not five: the four of the recovery's file and the two of the re-read's that the entry lists by name. "The eight above" in that entry should read seven of them, and "the five passing tests" in the Decision Log entry on the seeds should read six.
  Evidence: the session's count of the file's lines by test id, read again: three ids of `tests/services/test_minutes_reread.py` that are existing tests, eleven of `tests/services/test_vote_number_recovery.py`, two of `tests/unit/test_vote_matcher.py`.

## Decision Log

Every entry below is the author's, made on 2026-12-28 (UTC) while writing the plan, unless it names a session. A session appends its own beneath them.

- Decision: The heading rule is the one `match_rows` in `src/docket/analysis/agenda_match.py` already applies for its outcome `not_an_item`: a row whose title has no leading item marker (`leading_marker(title)` is None) and whose description is absent or only white space. It is given a name, `is_heading(row)`, in that module, `match_rows` calls it, and nothing else restates it. No title list or title pattern is added.
  Rationale: The outline asks for this rule and not a title pattern. A pattern has to list every heading the clerk ever typed (the research's own two patterns disagree by 40 links), and the rule already has an owner, tests and a spec (`docs/specs/item-text.md`). Its cost is known and stated in Context: it also catches a few kinds of row that are real business (the agenda's minutes-approval line, an `ADDENDUM 54.` row with no word ITEM, labels such as `UC REQUEST ...` and `NOMINATIONS TO BOARDS AND AGENCIES`). The next two decisions say what is done about those.
  Date/Author: 2026-12-28, plan author.

- Decision: A link to a row the rule calls a heading that the operator, having read the listing, rules is right is kept by a written ruling (`- vote <id> item <id> | keep | <reason>` in `docs/runbooks/birmingham-heading-links-kept.md`), and the apply sets `is_manual` true on it. The check counts as a fault only an active link to a heading that is not manual.
  Rationale: Without a lever the operator's only choices would be to hide a link they have read as right or to leave the check failing for ever. The matcher never touches a manual link and never revisits a vote that has an active one, so a kept link is stable with no change to the matcher and no new column (the outline declined an `is_heading` column). The outline's step 5 already applies rulings as manual links. The item page then prints its existing chip `manually linked` beside such a vote (`src/docket/web/templates/partials/_vote_result_block.html`), which is true. The alternative, an allow-list of titles in code, is the title pattern the outline declined. This is put to the operator as open question 1; the default if they do not answer is as decided here.
  Date/Author: 2026-12-28, plan author.

- Decision: A vote whose link to a real but marker-less row is hidden (not kept) is not given any special treatment by this plan: it has no active link, the matcher will not file it under that row again, and it waits for the later steps (the rematch and the rulings), which can link it by hand.
  Rationale: The research counted about two dozen such links among the 25 commonest titles (`UC REQUEST COUNCILLOR AUSTIN RESOL`, 8; `MAYOR BELL RECOGNIZED COUNCILMEMBE`, 8; `NOMINATIONS TO BOARDS AND AGENCIES`, 7), and nobody has read whether they are right. Hiding a couple of dozen links that may be right, with their rows saved and a one-statement undo, is a smaller harm than leaving 1,700 wrong ones while a finer rule is argued.
  Date/Author: 2026-12-28, plan author.

- Decision: The video timestamp rule is computed over every cued row as today, and when the row it names is a heading no link is written. Headings are not taken out of the list of cue points.
  Rationale: The rule (`item_index_for_vote`, decision `0083`) reads a vote as closing the roll call of the row cued before it. Taking headings out of the list would hand a vote read under `OLD AND NEW BUSINESS` to whatever item came before that heading, which is a new wrong link in place of the old one; writing nothing is "a heading is never a candidate" without a guess. The worked case is under Validation (cues at 100, 200 and 300 seconds with the heading at 200: a vote at 250 and a vote at 305 both get no link; a vote at 400 goes to the third row as before).
  Date/Author: 2026-12-28, plan author.

- Decision: "Archived meeting", for the item-number tier, is a meeting whose `external_id` is all digits (a Granicus clip), the definition `src/docket/services/agenda_text.py` and `src/docket/services/item_merge.py` use. For such a meeting `_try_item_number_match` is not called. For any other meeting the tier runs as today.
  Rationale: The outline says the tier is off for archived meetings, where `item_number` on a player row is its position in the video player's list (`docs/specs/item-text.md`, "The two shapes of stored row"). The author considered a finer rule (compare with the number in a row's leading marker, which is the printed number) and left it out: the outline's step 4 makes the printed number an anchor only together with its section, the sample found none of 13 item-number links right, and a finer rule here would be a new matching rule in a plan whose purpose is to stop bad links. Every Birmingham meeting with minutes is a clip, so in practice the tier stops running for Birmingham's minutes votes; that is intended.
  Date/Author: 2026-12-28, plan author.

- Decision: When the matcher's choice for a vote is a pair whose link exists and is inactive, nothing is written and nothing is counted, and the matcher does not fall through to a lower tier or a second-best item for that vote.
  Rationale: The outline: "The pair is skipped and not counted." Falling through would file the vote under an item a weaker rule prefers, which is the damage this plan stops. Today the pair is not reactivated either (`_upsert_link` never sets `is_active`) but its method, confidence and excerpt are overwritten and the run reports it as matched; both stop.
  Date/Author: 2026-12-28, plan author.

- Decision: The three new columns each carry a CHECK constraint on their values, and no existing row is given a value: `vote_agenda_items.deactivated_reason` in (`heading`, `consent_pulled`, `near_cue_rematch`, `number_ruling`, `reread`); `votes.no_item_reason` in (`procedural`, `off_agenda`); `votes.vote_role` in (`adoption`, `unanimous_consent`, `amend`, `substitute`, `defer`, `reconsider`, `consent_block`, `procedural`, `unknown`). The 827 links that were inactive on 2026-12-27 keep a NULL reason.
  Rationale: The repository's convention for a small fixed vocabulary is a TEXT column with a CHECK (`meetings.hidden_reason`, migration `044_hidden_reason`; `minutes_files.status`, migration 050; `vote_agenda_items.association_type`, migration 009), and migration 044 is the direct precedent for not backfilling: "a hidden row with a NULL reason predates the column". A backfill by one statement was weighed and declined. The research attributes the 827 by kind (748 consent links, 77 `timestamp`, 2 `text_similarity`), but a consent link can also have been hidden by the re-read of 2026-12-26, so a reason written from the kind would be a plausible default and not a recorded fact, which `docs/PRINCIPLES.md` ("Source or silence") forbids. A later step that needs another reason adds it by a migration that replaces the constraint, as migration `021_badge_status_column` does.
  Date/Author: 2026-12-28, plan author.

- Decision: No constraint ties `deactivated_reason` to `is_active`. The code paths that bring a link back clear the reason, and the check command counts an active link that still carries one as a fault.
  Rationale: `docs/runbooks/birmingham-vote-numbers.md`, step 6, gives the operator an undo by hand, "one statement setting `is_active = TRUE`". Under a cross-column constraint that statement would fail on any link hidden after this plan ships, in the middle of an undo. A check that fails afterwards, with the one statement that mends it in the runbook, is the safer way to keep the two columns honest. M8 rewrites that runbook sentence to clear the reason too.
  Date/Author: 2026-12-28, plan author.

- Decision: `votes.vote_role` is added by this plan's migration and nothing in this plan writes or reads it.
  Rationale: The outline puts the three columns in one migration in step 1, and the step that fills the column (each vote's own passage) is a later plan. A migration costs a deploy; one is cheaper than two.
  Date/Author: 2026-12-28, plan author.

- Decision: This plan writes `votes.no_item_reason`, by a written ruling and a guarded command, and the matcher passes over a marked vote. The listing proposes `procedural` only for a vote that has both signs: its hidden link pointed at a heading for the minutes, the roll call or the adjournment, and the 600 characters before its own tally name minutes, adjournment, a recess, the rules, an executive session or the agenda.
  Rationale: The outline lists such votes "as likely procedural for your ruling" and its check has a `no item` state, so the ruling has to land somewhere. If it were only listed, the daily matching would take up every such vote the day after its heading link is hidden and file a motion to approve the minutes under whatever item the old text rule prefers. The heading alone is a weak sign (613 links point at `ROLL CALL` because its two words stand in the boilerplate near the first votes of a meeting, not because each vote is procedural), so the proposal wants the vote's own words as well, by the pattern the research used for its bucket of 45 such unlinked votes (`reasons.sql`). Votes with one sign are counted and left for the rulings step; the operator said on 2026-12-27 that more rulings there are fine.
  Date/Author: 2026-12-28, plan author.

- Decision: The check is a command over a service function (`scripts/hide_heading_links.py check`, `check_vote_links` in `src/docket/services/heading_links.py`), not a `.sql` file beside `docs/research/2026-12-26-vote-link-baseline/counts.sql`.
  Rationale: The heading rule is Python (`leading_marker` is a regular expression with a look-behind and a 40-character limit), and a second copy of it in SQL would be a second owner that drifts. A command can be pinned by tests on seeded rows, which a file under `docs/research/` (a dated record, "not current behaviour" by `AGENTS.md`) cannot. Its `linked` figure counts what `counts.sql` counts (a vote of any source with at least one active link, over every vote of the city), so the two are comparable, and the operator may run both.
  Date/Author: 2026-12-28, plan author.

- Decision: The old text rules are otherwise left running. After the hide, the daily matching will take up each vote left with no active link and may file it under a real item by `structured_fact` or `text_similarity`. The listing prints how many it would, by method, before anything is written.
  Rationale: Turning off or rewriting those tiers is the outline's step 4, with its own dry run and hand check. But the operator should see the size of it before the apply, because the "true baseline" moves the next morning: of 32 sampled `text_similarity` links 4 read right. This is put to the operator as open question 2.
  Date/Author: 2026-12-28, plan author.

- Decision: `D113` and `D114` (both triggered by any touch of `src/docket/services/vote_rematch.py`) are re-deferred. This plan's edit there is two column writes in two statements; the report defect (`D113`) and the meaning of `is_latest_cue` (`D114`) are untouched and stay as described. M8 writes a dated sentence on each row saying so. `D111` is not tripped (its trigger excepts a rule change, and every edit to `vote_matcher.py` here changes which rows or votes the rules apply to). `D92` is named, as its trigger asks of a plan that adds a statement under `src/docket/analysis/`: M3 adds one read of `meetings.external_id` to `_match_substantive`.
  Rationale: Each of the two taken on would add a behaviour change and its tests to a milestone that already edits five modules. The re-match has been run once (2026-11-08) and a second run prints zero moves.
  Date/Author: 2026-12-28, plan author.

- Decision: Decision numbers, debt ids and the migration number are not fixed here. The session that needs one takes the lowest number above every one spent on `origin/main` and on any open pull request at that moment (`D70`). As read from the local refs on 2026-12-28 without a fetch, the highest migration is `052_agenda_item_redirects`, the highest decision `0160` and the highest debt row `D265`, and no branch holds a migration 053.
  Rationale: `skills/plan-author/SKILL.md`, step 6: a figure written at authoring goes stale while other plans merge.
  Date/Author: 2026-12-28, plan author.

The entries below are the M1 session's (Claude, 2026-12-28 UTC).

- Decision (M1): the migration is `053_vote_link_reasons`. The session ran `git fetch origin` (exit 0; `origin/main` at `bcfdeae`, an ancestor of this branch) and read the highest migration on every local and remote ref, thirteen refs in all: `052_agenda_item_redirects` on each. `gh pr list --state open --json number,title,headRefName` printed one pull request, #235 from `docs/reread-runbook-record`, whose branch is among the refs read and holds no migration above 052.
  Rationale: the rule of the entry above (`D70`): the lowest number above every one spent on `origin/main` and on any open pull request at that moment. The session was told not to push, open a pull request or reach production; a fetch and a list of open pull requests are reads, and both halves of the rule could be applied, so both were.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1): the test file holds five functions, the three Validation names and two more: `test_no_constraint_ties_the_reason_to_is_active` (a hidden link that carries a reason can be set active by one statement, and an active link can be given a reason) and `test_the_up_run_twice_keeps_the_values_and_one_constraint_each`. Its fixture takes migration 053 down and puts it up again before every test.
  Rationale: Validation says "at least". The first of the two pins the Decision Log's "No constraint ties `deactivated_reason` to `is_active`", which a later session could otherwise break by adding a cross-column CHECK with every other test still passing, and the runbook's undo by hand would then fail. The second pins "every statement harmless to repeat" of the Plan of Work. The fixture's down and up are there because a test database is built from the migrations once: without them a test reads whatever an earlier build left, and `tools/removal-check`, which alters the migration in a copy of the tree, would have every removal survive.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1): the before state of the new tests is five functions that fail, not errors of a fixture. Each test function reads the module in its first statement, and the fixture reads only the runner (whose rollback of a version that is not applied prints one line and returns).
  Rationale: Validation: "Before the migration file exists each fails on the import of the module." An import in the fixture would have reported five errors beside no failure, and `skills/plan-execute/SKILL.md` asks that the before state read as the tests failing.
  Date/Author: 2026-12-28, M1 session.

The entries below are the M2 session's (Claude, 2026-12-28 UTC).

- Decision (M2): the session did not make the starting run of `./tools/verify`; it read it from this plan. The M1 session's closing run passed at commit `2e18673` (Surprises & Discoveries, "the closing run"). At HEAD `826220a`, before any edit, `git status --short` printed nothing and `git diff --stat 2e18673 HEAD -- . ':(exclude)plans'` printed nothing, so nothing but this file differs from the tree that run measured.
  Rationale: the rule of `skills/plan-execute/SKILL.md`, "The run may be read from the plan in place of being made". The closing run of the milestone is made.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2): the tests are the six Validation names of `tests/unit/test_vote_matcher.py`, the two of `tests/unit/test_agenda_match.py`, and one more, `test_candidate_items_are_the_rows_that_are_not_headings_in_order`. `test_match_rows_calls_a_heading_not_an_item` asserts the outcome and then replaces `is_heading` in the module with a function that says no and asserts the same row is read as a PDF row. `test_strict_reparse_does_not_add_a_link_to_a_heading` asks the resolver directly as well as through `strict_reparse_meeting`, and holds a third row, a heading whose title holds a resolution number, beside the one that shares three words. `test_a_video_vote_whose_cue_is_a_heading_gets_no_link` asserts the INFO line the Plan of Work words. The seeded meeting is Birmingham's and no council member is seeded.
  Rationale: Validation asks that `match_rows` "still gives `not_an_item`", which is true before and after and so proves nothing of the Decision Log's "`match_rows` calls it, and nothing else restates it"; the replaced function does. The resolver has two ways to name a row (a number in its title, three shared words) and the Validation case exercises one. The log line is the only trace a skipped video vote leaves, and the listing of M5 does not print it. The vote texts are lower-case, so the structured-fact tier finds no proper noun whatever the roster, and the before states came out as the author's run with Smith and Jones did.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2): the seeds restated, in five files, and how. `tests/unit/test_vote_matcher.py`: the three fixtures write a description (`sample_vote_and_item` the Plan of Work's `'A test resolution.'`; `consent_block_meeting` and `cued_meeting` each row's title again). `tests/fixtures/vote_matcher_v2.py`: the two distractor rows carry their title as their description. `tests/integration/test_minutes_votes.py`: `_item` writes the title as the description. `tests/services/test_vote_number_recovery.py`: `_item` is unchanged, a helper `_as_pdf_rows(meeting_id)` sets `description = title` on a meeting's rows, and the three tests that run the matcher call it before they read the listing.
  Rationale: a description that repeats the title makes the row a PDF row (no marker, a description) without giving any tier a word it did not have: the resolution and structured-fact tiers read the title and the description together, and the keyword and consent rules read the title alone. In the recovery file the helper could not change (Surprises: one test pins the stored description as empty), and making the rows player rows would have changed the titles that file's tests assert. The two integration seeds were mended although their tests passed, because a seed the rule drops leaves the test proving less than its name says.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2): the three paths keep their own SELECTs and each passes its rows through `candidate_items`; `_match_substantive` filters before its `if not items: return 0`, so a meeting whose every row is a heading reads no vote. The timestamp rule tests `is_heading` on the row `item_index_for_vote` names, before the confidence is computed, and logs the line the Plan of Work words at INFO. Nothing in `_upsert_link` or in the tier functions tests for a heading.
  Rationale: the Plan of Work names the four places, and M3 moves the substantive one into `first_tier_match`. A test inside `_upsert_link` would be a fifth place and would make the kept links of M6 (manual links to a heading) depend on the order of two checks; a test inside each tier would be four more. The tiers stay functions of the rows they are given, which is what `tests/unit/test_vote_matcher_v2.py` and the listing call them with.
  Date/Author: 2026-12-28, M2 session.

The entries below are the M3 session's (Claude, 2026-12-28 UTC).

- Decision (M3): the session did not make the starting run of `./tools/verify`; it read it from this plan. The M2 session's closing run passed at commit `0347e39` (Surprises & Discoveries, "the closing run"). At HEAD `bd61377`, before any edit, `git status --short` printed nothing and `git diff --stat 0347e39 HEAD -- . ':(exclude)plans'` printed nothing, so nothing but this file differs from the tree that run measured.
  Rationale: the rule of `skills/plan-execute/SKILL.md`, "The run may be read from the plan in place of being made". The closing run of the milestone is made.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): the tests are the seven Validation names of `tests/unit/test_vote_matcher.py` (the restated ghost test among them) and the one of `tests/services/test_vote_number_recovery.py`, and seven more. In `tests/unit/test_vote_matcher.py`: `test_is_archived_meeting_is_an_external_id_of_digits_only`; `test_first_tier_match_asks_the_tiers_in_their_order`, `test_first_tier_match_does_not_ask_the_item_number_tier_of_an_archived_meeting` and `test_first_tier_match_leaves_out_headings`, which call the owner of the tier order with rows and no database; `test_match_substantive_asks_first_tier_match`, which replaces the owner with a stand-in and asserts `_match_substantive` hands it every row of the meeting and `archived`, and writes what it answers; `test_a_hidden_timestamp_link_is_not_rewritten_or_counted`. In `tests/services/test_minutes_reread.py`: `test_plan_links_asks_the_tiers_as_the_matcher_does_of_a_clip_and_of_another_meeting`. `test_the_item_number_tier_still_runs_for_a_meeting_that_is_not_a_clip` has two cases, an `external_id` of `event-77` and none at all. `test_a_hidden_consent_link_is_not_rewritten_or_counted` hides three links, one for each place the consent path writes (an item named by its number, an item named by its words, an item not named), beside the one item not yet linked. `test_a_vote_ruled_to_have_no_item_is_passed_over_by_every_path` also calls `strict_reparse_meeting` with an enumerated list on the marked consent vote, and clears each mark at the end to show the vote is then linked.
  Rationale: Validation's names leave four clauses of the Plan of Work with nothing that fails without them: the tier order ("in the order ..."), "one owner" (a chain written out again in `_match_substantive` would pass every behaviour test), the count of the timestamp path, and the caller in `minutes_reread.py`. The consent path adds to its count in three places and Validation's case exercises one. A meeting with no `external_id` is what most of this file's fixtures seed, and the Plan of Work says "a non-empty string of digits".
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): "archived" has one Python owner, `is_archived_meeting(external_id)` in `src/docket/analysis/vote_matcher.py`: true for a non-empty string of the digits 0 to 9 and nothing else (a regular expression's `fullmatch` of `[0-9]+`, not `str.isdigit`, which also accepts digits of other scripts that the SQL form `~ '^[0-9]+$'` does not). `_match_substantive` and the two callers of `_next_match` ask it; the listing callers pass the `clip` their rows already hold (`m.external_id AS clip` in `list_links`; the meeting's `clip` in the re-read's plan), so no SELECT gained a column. A meeting with no `external_id` is not archived.
  Rationale: the Plan of Work words the test three times ("a non-empty string of digits", "whether the vote's meeting is a clip, from the meeting's `external_id`"), and three copies of it would be three owners (`docs/PRINCIPLES.md`, One owner per fact). It sits under `analysis/` beside `first_tier_match`, which takes its answer, so the services import it and the layer rule holds. The two SQL statements of `agenda_text.py` and `item_merge.py` keep their own form; this plan does not touch them.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): `_match_substantive` hands `first_tier_match` every row of the meeting and no longer filters them itself; its early return is on a meeting with no row at all. `first_tier_match` is the only place the text tiers' rows are filtered.
  Rationale: the Plan of Work for M2 says the filter "moves into the one owner of the tier order" in M3. A second filter in the caller would be a clause no test can tell from its absence. A meeting whose every row is a heading now reads its votes and asks the owner, which answers None for each: the same result, `test_a_vote_whose_text_names_only_the_heading_gets_no_link` and its neighbours pass unchanged.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): the insert of `strict_reparse_meeting` (a link for an enumerated item the consent vote did not yet hold) calls `_upsert_link` and counts nothing, as before; the function's result has no count of links added, and none is introduced. The Plan of Work's "adds to its count only on True" is met there by there being no count. Its vote SELECT gains `AND v.no_item_reason IS NULL`, as the Plan of Work says.
  Rationale: `promoted` and `deactivated` are row counts of the UPDATEs, and a third figure would be a change to what callers and `docs/specs/votes.md` read, outside the milestone. The loop's SELECT already takes only votes with no row at all for the pair, so `_upsert_link` is never asked there about a hidden pair.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): the item-number expectations restated, as the Plan of Work asks ("each such expectation is restated to what the remaining tiers give and listed in the Decision Log"). Every one is in `tests/services/test_vote_number_recovery.py`, on the fixture `linked` (clip `9002`) or `_vote_that_will_hold_a_number` (clip `9031`); `tests/services/test_minutes_reread.py` holds none. (1) `test_the_listing_says_what_the_next_match_would_be`: the `next_match` of vote X and of vote Y, `"method": "item_number"` to `"method": "text_similarity"` (the same items, B and C), and the two printed lines `next match item <B> by item_number` and `next match item <C> by item_number (same item)` to `by text_similarity`. (2) `test_the_next_match_follows_the_matchers_tiers_in_their_order`: the first two of the seven expected answers, `(B, "item_number", False)` and `(C, "item_number", True)`, to `text_similarity`, and the matcher's own link for X after the deactivation, `[(B, "item_number")]` to `[(B, "text_similarity")]`. (3) `test_the_matchers_next_run_after_a_deactivation`: X's `next_match` method and X's active link, `item_number` to `text_similarity`. (4) `test_the_next_match_is_asked_with_the_number_the_vote_will_hold`: the withheld vote's printed line, `next match item <B> by item_number` to `next match none` (with no number and no item-number tier, no tier answers on that vote's stored text). The ruling lines of two tests that read `next match item ... by item_number (reads right)` are a ruling's free-text reason and were left. And, as the Plan of Work words it, `test_match_votes_for_meeting_ignores_inactive_ghost_links` in `tests/unit/test_vote_matcher.py`: `substantive_matched == 1` to `0`, and the hidden row's `association_type` and `match_method` from the rewritten `explicit` and `resolution_number` to the seeded `consent_implicit` and `consent_block_default`, with `match_confidence` 0.8 and one row asserted; its name is kept and its docstring rewritten.
  Rationale: the Plan of Work. What each test shows is kept: the listing still says what the matcher then does (the tests that run the matcher after the listing pass), and the order of the item-number tier among the tiers, which these tests no longer exercise in a clip, is pinned by `test_first_tier_match_asks_the_tiers_in_their_order` and, for a meeting that is not a clip, by `test_the_next_match_leaves_out_headings_and_the_item_number_tier_of_a_clip`.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): the seeds mended, with no assertion changed by a mend. `tests/services/test_vote_number_recovery.py`: `_as_pdf_rows` gains `but=`, the rows to leave as they are; `test_the_listing_says_what_the_next_match_would_be` calls it for every row but item A (whose stored description that test pins as empty, the case the M2 session's note named); `test_a_link_found_again_with_the_recovered_number_is_marked`, `test_the_listing_says_how_each_link_stands` and `test_the_next_match_is_asked_with_the_number_the_vote_will_hold` call it for their meeting before they read a listing. `tests/services/test_minutes_reread.py`: a helper `_as_pdf_rows(s, clip)` gives each row of a meeting that has no description its title as one, and `test_plan_links_of_a_corrected_substantive_vote` calls it for clip `7405` (the Tyson row, which the test failed on) and for clip `7404` (the two consent rows, over which the test asserts the tiers answer `none` for a corrected vote: with headings that would hold whatever the vote said). `tests/unit/test_vote_matcher.py`: `_seed_meeting` gains `external_id=`. The five passing tests of the Surprises entry were not mended.
  Rationale: a description that repeats the title makes the row a PDF row without giving any tier a word it did not have (the M2 session's reason). The five left alone assert nothing that a row's being a heading bears on, and a changed seed there would be a diff with nothing to show for it.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3): after the commit that holds the change, one statement of `_match_substantive` was made simpler while the removals were written: the read of the meeting's `external_id` is `is_archived_meeting(cur.fetchone()["external_id"])`, with no guard for a meeting that has no row.
  Rationale: the function has already returned when the meeting has no item, and an item references its meeting, so the row is there; a guard for its absence is a clause no test can reach, and the removal check would have reported it as one that survives.
  Date/Author: 2026-12-28, M3 session.

## Outcomes & Retrospective

As authored on 2026-12-28 (UTC), nothing has been executed and there is no outcome to report. The closing milestone writes here what was achieved against the Purpose; the operator's production steps follow the merge and are recorded in the runbook, not here.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python 3.10, Flask and PostgreSQL application (`AGENTS.md`). A worker ingests Birmingham's meetings from Granicus every day and then runs the task `vote_matching` (`src/docket/worker/tasks.py`), which calls `match_all_unmatched` in `src/docket/analysis/vote_matcher.py`. An operator runs one-off scripts under `scripts/` from a laptop against production; each script is a thin command line over a function in `src/docket/services/`, which owns the transaction. Nothing shown to a reader may lose its link to the city's source document, and a value the source does not give is shown as missing (`docs/PRINCIPLES.md`).

### The terms this plan uses

A vote is a row of `votes`: one motion of one meeting. A minutes vote has `source = 'minutes_text'`; a first-writer minutes vote is one with `minutes_reader` NULL, which for now means every Birmingham minutes vote (Mobile's are written by a minutes reader and no rule in this plan touches them). A video vote has `source = 'video_ocr'` and a `video_timestamp`.

An item is a row of `agenda_items`. A link is a row of `vote_agenda_items` joining one vote to one item, unique on the pair. A link is active when `is_active` is true and hidden (the code says inactive, older prose says ghost) when it is false; every page reads only active links. A manual link has `is_manual` true and no automatic writer changes it. A one-to-one link has `association_type = 'explicit'` and a `match_method` naming the rule that made it (`resolution_number`, `item_number`, `structured_fact`, `text_similarity`, or `timestamp` for a video vote). A consent link has `association_type` `consent_named` or `consent_implicit`: one vote on the whole consent agenda is linked to every consent item.

A consent-block vote is a minutes vote whose stored text holds one of the phrases in `CONSENT_BLOCK_PHRASES` (`_classify_vote` in the matcher); any other minutes vote is substantive.

A leading marker is the clerk's item label at the start of a stored title, such as `CONSENT ITEM 13.` or `Addendum Item #41`; `leading_marker(title)` in `src/docket/analysis/agenda_match.py` finds it in the first line of the title, at most 40 characters in. A player row is an item that came from the video player's list: its title begins with a marker and its `item_number` is its position in that list, not the printed number. A PDF row came from the agenda PDF: no marker in the title, a description, and the printed number as `item_number`.

A heading, in this plan, is a row with no leading marker and no description (absent, empty or only white space). `ROLL CALL` is the type case. An archived meeting is one whose `external_id` is all digits, a Granicus clip.

### How a vote is linked today

`match_all_unmatched` lists every meeting that holds a vote with no active link and no minutes reader, and calls `match_votes_for_meeting` on each, which runs three paths, each in its own transaction.

`match_votes_by_timestamp` takes each video vote with no active link, finds by `item_index_for_vote` the row whose cue second (`agenda_items.video_timestamp_seconds`) is the latest at or before the vote, steps back one row when the vote is within `NEAR_CUE_S` (15) seconds of that cue, and writes a `timestamp` link. Every cued row of the meeting is in the list, headings included.

`_match_substantive` takes each substantive first-writer minutes vote with no active link and tries four tiers in order against every row of the meeting: `_try_resolution_match` (a resolution number the vote holds or cites, held by exactly one row), `_try_item_number_match` (an `Item N` or `#N` anywhere in the vote's stored text against a row's `item_number`), `_try_structured_fact_match` (proper nouns and dollar amounts shared with a row's title and description) and `_try_keyword_match` (the share of a row's title words found in the vote's text, with a margin over the second best). The first tier to answer names the item and the link is written.

`_match_consent_block` takes each consent-block first-writer minutes vote with no active link and links it to every row of the meeting with `is_consent` true. When the meeting's minutes have been adopted, `strict_reparse_meeting` then promotes those links, hides a consent link whose item also has a separate active one-to-one minutes link (the item was pulled from the consent agenda), and adds links for items the minutes enumerate.

All three write through `_upsert_link`, which reads whether the pair's link is manual (and returns if so) and then runs an `INSERT ... ON CONFLICT (vote_id, agenda_item_id) DO UPDATE` that rewrites the association type, method, confidence and excerpt where the row is not manual. It never sets `is_active`, so a hidden link is not brought back, but its other columns are overwritten and each caller adds one to its count of matches.

### What the code says that the outline did not

Read from the code on 2026-12-28; each is settled in the Decision Log or in the Plan of Work.

The matcher already never reactivates a hidden link. What the outline's "never brought back" changes in practice is the overwrite and the count (`docs/specs/votes.md` says the same: "`_upsert_link` rewrites the existing row's method and confidence and never sets `is_active`").

Two other writers do set `is_active` true, and neither is the matcher. `reactivate_consent_links_without_pull_evidence` in `src/docket/services/maintenance.py` (the operator's `scripts/reactivate_consent_links.py`) brings back every hidden, non-manual consent link on an adopted meeting whose item has no separate one-to-one minutes link; run after this plan's apply as it stands, it would bring back the consent links hidden as headings. `rematch_near_cue_links` in `src/docket/services/vote_rematch.py` (the operator's `scripts/rematch_near_cue_votes.py`) revives a hidden link for the same vote and target. M4 guards both.

The heading rule catches rows that are real business. Applied to titles with the repository's own function on 2026-12-28 (`leading_marker` from `src/docket/analysis/agenda_match.py`, each with no description): `ROLL CALL`, `REQUEST FROM THE PUBLIC`, `OLD AND NEW BUSINESS` and `PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT` are headings, as intended; so are `UC REQUEST COUNCILLOR AUSTIN RESOLUTION`, `NOMINATIONS TO BOARDS AND AGENCIES`, `APPROVAL OF MINUTES FROM PREVIOUS MEETINGS`, `Approval of Minutes from November 4, 2025` and `ADDENDUM 54.` followed by its text. `CONSENT ITEM 34.`, `AFTER TABLE P  ITEM 29.` and `Addendum Item #41` have a marker and are not; a PDF row with a description is not. The fourth of the real ones matters most: for every meeting whose items came from the agenda PDF the adapter stores the agenda's minutes-approval line as an item with no number and no description (`_pdf_items` in `src/docket/adapters/granicus.py`, external id ending `-minutes-approval`), and `docs/specs/item-text.md` says an `ADDENDUM 54.` row is kept as a player row that the rule reads as `not_an_item`. The adoption sweep (`sweep_adoptions` in `src/docket/services/minutes_adoption.py`) reads the minutes-approval row by its title and by whether the meeting has any passed vote; it does not read links, so hiding a link to that row does not change which meetings count as adopted.

A PDF row is not expected to fall under the rule: the adapter stores the whole body as the description, and a PDF item with an empty title is withheld (`docs/specs/item-text.md`). The author did not read `parse_agenda` to prove a body is never empty when a title is not; the operator's count Q2 below would show such rows.

Only Birmingham is reached. `fetch_votes` returns votes only in `GranicusAdapter`; the CivicClerk, CivicPlus and generic adapters return none, and Mobile's reader votes are excluded by `minutes_reader IS NULL`. The rule is nonetheless applied to any meeting the matcher visits, with no test of the city, because it describes a kind of row and not a city. The operator's count Q4 confirms no other city holds a vote the three paths visit.

The tests' own fixtures are headings under the rule. `tests/unit/test_vote_matcher.py` seeds its item as `'Test Resolution'` with no description, and its number test retitles it `'Resolution 1854-25 Test'`; both come out as headings. The files that seed items and call the matcher or its tiers are `tests/unit/test_vote_matcher.py` (34 test functions), `tests/unit/test_vote_matcher_v2.py` (21), `tests/integration/test_vote_matcher_v2_integration.py`, `tests/services/test_vote_number_recovery.py` (69), `tests/services/test_minutes_reread.py` (46), `tests/unit/test_minutes_adoption.py` (26) and `tests/unit/test_worker_tasks.py`. How many of those tests fail once the rule is in was not measured at authoring, because measuring it means writing the change. M2 measures it first and restates the seeds (Plan of Work).

A venv exists in this worktree (`venv/bin/python` ran the function above), which the author was told it did not; `./tools/verify` was not run at authoring, as instructed.

### Figures, and who saw them

Every figure here was read on production by the operator's session on 2026-12-28 between 05:06 and 05:27 UTC, with the session read-only, and is in the named file under `docs/research/2026-12-27-unlinked-votes-diagnosis/`. None was observed by this plan's author, who has no production access.

Birmingham holds 10,520 votes and 58,791 items; 6,534 votes had an active link on 2026-12-27 04:32 UTC (`docs/research/2026-12-26-vote-link-baseline/counts.txt`) and 3,983 had none on 2026-12-28 (`reasons.txt`; three more than the difference, from a day's ingest and matching). `vote_agenda_items` held 44,385 Birmingham rows, 827 of them inactive and none manual (`checks.txt`): 512 `consent_block_named`, 220 `consent_block_default`, 16 `consent_enumerated`, 77 `timestamp` and 2 `text_similarity` (`checks2.txt`).

Links to headings, counted by a title pattern and not by this plan's rule: of 5,377 active one-to-one links from minutes votes, 1,708 by the pattern in `headings.sql` (1,457 of 2,027 `text_similarity`, 171 of 2,974 `structured_fact`, 80 of 201 `item_number`, none of 175 `resolution_number`; 80 of the 1,708 in meetings of 2024 to 2026) and 1,748 by the slightly different pattern in `context.sql`; 1,514 of 26,011 `consent_named` links and 65 of 11,891 `consent_implicit`; 17 of 279 video links (`headings.txt`, `context.txt`). The commonest heading titles among the one-to-one links before 2024 are `ROLL CALL` (613), `REQUEST FROM THE PUBLIC` (222), `OLD AND NEW BUSINESS` (203) and `COMMUNICATIONS FROM THE CITY CLERK` (159) (`headings.txt`). 1,661 heading rows are flagged `is_consent` (`context.txt`).

Rows by this plan's rule, approximately: 11,209 of the 58,791 items have no description and no `item <number>` anywhere in the title (`checks2.txt`, "section and data_quality on items"), against 10,182 rows a heading title pattern finds (`context.txt`: 4,607, 4,260 and 1,315 by era). So about a thousand rows fall under the rule that the patterns did not call headings. What they are, and how many active links point at them, is not in the research; counts Q1 and Q2 below are for that.

### Counts the operator runs before the merge

The author could reach no production database. Each statement below is read-only; the operator runs it with `PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL"` and pastes what it prints under Surprises & Discoveries. A result that breaks the stated assumption is a Surprises entry and a decision before the merge, not a silent fix. The SQL approximates `leading_marker` (it looks for the word ITEM and a number in the first 60 characters of the title's first line); the listing of M5, which uses the real function, is the count the apply is held to.

Q1, active non-manual links to a row under the rule, by kind. The design assumes about 3,300 in all: 1,700 to 2,000 one-to-one from minutes votes, about 1,580 consent, about 17 video. A one-to-one figure above 2,200 means a kind of real item is in the class.

    SELECT vai.association_type, v.source, vai.match_method, count(*) AS links, count(DISTINCT vai.vote_id) AS votes
      FROM vote_agenda_items vai
      JOIN votes v ON v.id = vai.vote_id
      JOIN agenda_items ai ON ai.id = vai.agenda_item_id
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND vai.is_active AND NOT vai.is_manual
       AND (ai.description IS NULL OR ai.description !~ '\S')
       AND left(split_part(ai.title, E'\n', 1), 60) !~* '\mITEM[ \t]+#?[ \t]*[0-9]'
     GROUP BY 1, 2, 3 ORDER BY 4 DESC;

Q2, the same links by the start of the heading's title, the first 60 groups. The design assumes every group of 50 links or more is a heading a reader would call one (roll call, public comment, pledge, invocation, communications, consent agenda heading, presentations), and that the groups that read as business (`UC REQUEST`, `NOMINATIONS`, `ADDENDUM <n>.`, minutes approval) hold a few dozen links between them.

    SELECT upper(regexp_replace(regexp_replace(split_part(split_part(ai.title, E'\n', 1), ':', 1), '[0-9]+', '#', 'g'), '\s+', ' ', 'g')) AS heading,
           count(*) AS links, count(*) FILTER (WHERE vai.association_type = 'explicit') AS one_to_one,
           min(m.meeting_date) AS first, max(m.meeting_date) AS last
      FROM vote_agenda_items vai
      JOIN votes v ON v.id = vai.vote_id
      JOIN agenda_items ai ON ai.id = vai.agenda_item_id
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND vai.is_active AND NOT vai.is_manual
       AND (ai.description IS NULL OR ai.description !~ '\S')
       AND left(split_part(ai.title, E'\n', 1), 60) !~* '\mITEM[ \t]+#?[ \t]*[0-9]'
     GROUP BY 1 ORDER BY 2 DESC LIMIT 60;

Q3, the item-number links by kind of meeting. The design assumes all 201 are in archived meetings (`archived` true), so that turning the tier off there stops it for Birmingham.

    SELECT (m.external_id ~ '^[0-9]+$') AS archived, count(*)
      FROM vote_agenda_items vai
      JOIN votes v ON v.id = vai.vote_id
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND vai.is_active AND vai.match_method = 'item_number'
     GROUP BY 1;

Q4, votes the matcher's three paths can visit, by city. The design assumes one row, Birmingham.

    SELECT mu.slug, v.source, count(*)
      FROM votes v
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE (v.source = 'minutes_text' AND v.minutes_reader IS NULL) OR v.source = 'video_ocr'
     GROUP BY 1, 2 ORDER BY 1, 2;

### Who reads and writes what this plan changes

`vote_agenda_items.is_active` and the new `deactivated_reason`. Readers: every query in `src/docket/services/query.py` and `src/docket/services/briefing.py` filters on `is_active` and selects named columns, so a new column changes nothing they return. Writers that hide a link: `strict_reparse_meeting` (matcher), `rematch_near_cue_links`, `deactivate_links` in `src/docket/services/vote_number_recovery.py`, the link rule of `apply_reread` in `src/docket/services/minutes_reread.py`, and this plan's apply. Writers that bring one back: `reactivate_consent_links_without_pull_evidence` and the upsert of `rematch_near_cue_links`. Movers: `merge_group` in `src/docket/services/item_merge.py` repoints a link by `UPDATE ... SET agenda_item_id`, which keeps every other column, and both rows it merges have a marker, so neither is a heading; `_replace_votes` in `src/docket/services/minutes_votes.py` copies the manual and inactive links of Mobile's reader votes by a list of column names (`_LINK_COLUMNS`), which must gain the new column or a carried link loses its reason. `_save_rows` in `minutes_reread.py` saves links with `SELECT *` and so saves the new column with no edit.

The states a link can be in after this plan, and what each event does to it. An active link with no reason: hidden by any of the five hiding writers, which writes that writer's reason; locked as manual by a keep ruling. A hidden link with a NULL reason (hidden before this plan): chosen again by the matcher, skipped; brought back by the consent reactivation or the re-match as today. A hidden link with reason `consent_pulled`: brought back by the consent reactivation when its item no longer has a separate one-to-one link, reason cleared. A hidden link with reason `heading`: never brought back by any code path; the runbook's undo statement is the only way. A hidden link with any other reason: skipped by the matcher; brought back only by the re-match when it is the re-match's own target, reason cleared. M4 has a test for each.

`votes`. The one reader that selects every column is the `SELECT v.*` of `list_votes` in `query.py`, which builds a `Vote` from named keys and ignores the rest. No page prints the new columns in this plan. `no_item_reason` is written only by this plan's `no-item` command, on a vote of the named city with `minutes_reader` NULL and no active link. Once a vote is marked: the matcher's three paths and `match_all_unmatched` pass over it (M3); the consent reactivation does not bring back a link of it (M4); the re-match lists only votes with an active `timestamp` link and so never sees it; the minutes re-read keeps the mark on a vote it corrects in place, including one whose tally it corrects, where the mark may then be stale (named in Idempotence and Recovery); the re-read's `remove` deletes the vote and the mark with it.

Statements written by hand in a runbook or a spec that write these tables: one, the undo sentence of `docs/runbooks/birmingham-vote-numbers.md`, step 6 (found by `grep -rn "is_active = TRUE" docs/runbooks docs/specs`). M8 rewrites it; the test of M7 seeds the state it leaves when run in its old form.

### Statements of the old rule, and what becomes of each

Found by `grep -rn` for `never sets .is_active`, `ghost`, `89 percent` and `item-number tier` over `docs/`, `src/`, `scripts/`, `GOALS.md` and `ARCHITECTURE.md`.

`docs/specs/votes.md`, "Two sources" ("`_upsert_link` rewrites the existing row's method and confidence and never sets `is_active`") and "How a video vote is attached to an agenda item" ("never sets `is_active`, so a deactivated row for the same vote and item stays a ghost"; "`test_match_votes_for_meeting_ignores_inactive_ghost_links` pins that the matcher never revives a ghost row"): edited by M8 to the new rule and the new test names. The docstring of `_next_match` in `src/docket/services/vote_number_recovery.py` ("the matcher never sets `is_active`"): still true, edited by M3 only where it describes the tiers. The docstring of `Vote` in `src/docket/models/vote.py` and the comment at `query.py` line 4179 ("ghost links from pulled-from-consent items"): left alone, still true. `docs/specs/item-text.md`, "the item-number tier of the vote matcher reads the same column": edited by M8 to say the tier is off for an archived meeting. `GOALS.md`, Known unknowns, "the 89 percent of minutes votes with no linked agenda item": edited by M8 (it has been stale since the baseline of 2026-12-26). `docs/birmingham/03-votes-and-facts.md`, the paragraph on the matcher: read by M8 and edited where it says every row is a candidate or lists the item-number tier without the exception. `docs/runbooks/birmingham-vote-numbers.md`, step 7, which expects 13 votes to be filed under `OLD AND NEW BUSINESS` and `ROLL CALL` by the daily matching: gains a dated sentence in M8 (see Sequencing).

### Debt rows this work passes

Found by grepping `docs/DEBT.md` for each file the Plan of Work edits. `D111` (`vote_matcher.py` opens its own transactions): not tripped, "for any reason other than a rule change". `D92`: named (Decision Log). `D113` and `D114` (`vote_rematch.py`): tripped by "the next touch" and re-deferred (Decision Log). `D26` (no manual link correction; lists votes the daily matching is expected to file under headings): partly paid, the heading filings stop; M8 rewrites the row to what is left. `D242` (`vote_number_recovery.py`, `recover_vote_numbers.py`), `D256`, `D257`, `D260`, `D263` (`minutes_reread.py`), `D262`: operator's steps and their residue, not tripped by an edit; see Sequencing. `D247` (`maintenance.py`, `vote_number_recovery.py`: a service asks a city's site for a file): not tripped, no request is added. `D241` (`agenda_match.py`): not tripped, its triggers are a reader's report or a city's agenda. `D196`, `D209` (`minutes_votes.py`): not tripped, their triggers are a Mobile sample and a slow database. `D239` (titles before 2024 stay cut): not tripped; it is the outline's step 2. `D9` (no spec for vote matching): M8 reflects this plan's behaviour into `docs/specs/votes.md`, as its trigger asks of each plan.

### Work in flight, and sequencing

`plans/active/` is empty on this branch. Branch `plan/birmingham-matter-linking-retested` holds one unexecuted plan and changes no file but its own (`git diff --stat main...plan/birmingham-matter-linking-retested`).

Two operator runbooks are part run. `docs/runbooks/birmingham-votes-reread.md`: steps 1 to 9 were run on production on 2026-12-26 and 2026-12-27 (commit `b41e087` on branch `docs/reread-runbook-record`, not yet on `main` when this was written), 61 meetings are held back until `D257` is settled, and step 10 hands over to the second runbook. `docs/runbooks/birmingham-vote-numbers.md`: none of its steps has been run (`D242`).

The outline's rule is that both runbooks finish before the passage step (each vote's own passage, a later plan) starts, because they rewrite vote rows. That rule does not bind this plan: it rewrites no vote's text, counts, number or member rows. It does touch the two runbooks in three places, and the operator should know them before choosing an order.

First, the listings those runbooks compare by `diff` call the matcher's tiers (`_next_match`). Once M2 and M3 are merged, a `next match` that named a heading or was made by the item-number tier prints differently, so a `diff` against a listing saved before the merge will show those lines. `docs/runbooks/birmingham-vote-numbers.md` already says its listings are made afresh.

Second, step 7 of the vote-numbers runbook expects, the day after its links are hidden, 13 votes filed under headings (votes 6448 to 6470 under `OLD AND NEW BUSINESS`, 9955 and 9956 under `ROLL CALL`, 4055 under `OLD AND NEW BUSINESS`). If the worker is deployed with this plan's matcher before that day, they will not be; they will have no link or another item's. That is the better outcome, and the operator writes down what happened.

Third, if this plan's apply runs before the re-read's dry run is repeated for the 61 held meetings, a link that listing printed as kept (vote 5440's link to `PLEDGE OF ALLEGIANCE`, row `D26`) will already be hidden.

None of the three damages data in either order. The author's recommendation, which the operator may overrule: run the vote-numbers runbook's writing steps first if they are ready, then merge and deploy this plan; otherwise merge this plan and read those listings afresh.

Successor plans, named and not authored here, in the outline's order: the three-year pilot (2022, 2016, 2010) taken through the next three steps before any other year; full item text for 2008 to 2023 from the agenda PDFs, with each item's section (`D239`); each vote's own passage by the minutes re-read, with `vote_role`, the caption, the motion and the declaration (this is the step the two runbooks must finish before); the rematch of every vote, linked or not, with the item page showing each vote's role; the rulings for what is left, in year batches; and the item-side "no vote" marker. Not in this plan either: hiding the item-number links that do not point at a heading (121 on 2026-12-27, none of 13 sampled right), and correcting the 22 unanimous-consent motions stored as passed with a nay.

## Plan of Work

### M1. The migration

Add `src/docket/migrations/<NNN>_vote_link_reasons.py`, NNN by the rule in the Decision Log (053 as things stood at authoring), on the pattern of `src/docket/migrations/044_hidden_reason.py`: a docstring that says what each column means and who writes it, `SQL_UP` and `SQL_DOWN`, every statement harmless to repeat. The up adds the three nullable TEXT columns with `ADD COLUMN IF NOT EXISTS`, then for each drops its constraint if it exists and adds it: `vote_agenda_items_deactivated_reason_check`, `votes_no_item_reason_check`, `votes_vote_role_check`, with the values in the Decision Log. No row is written. The down drops the three constraints and the three columns. Append the module to `MIGRATIONS` in `src/docket/migrations/runner.py`.

Write `tests/integration/test_<NNN>_migration.py` first, on the pattern of `tests/integration/test_052_migration.py` (the module and the runner's list read inside the test functions, so the file collects before the migration exists). Before writing it, grep `tests/integration/test_0*_migration.py` for `vote_agenda_items`, `no_item`, `deactivated` and for assertions that list the columns of `votes`; at authoring `test_050_migration.py` compares named columns of `votes` before and after its own down and up and was read as unaffected by three more columns, which the session confirms by running it.

### M2. A heading is never a candidate

In `src/docket/analysis/agenda_match.py` add `is_heading(row)`: true when `leading_marker(row.get("title"))` is None and the row has no description by `_has_description`. Make `match_rows` call it where it now tests the two conditions inline. In `src/docket/analysis/vote_matcher.py` import it and add `candidate_items(items)`, which returns the rows that are not headings, in order.

Apply it in four places. `_match_substantive` passes its rows through `candidate_items` before the tiers see them (in M3 this moves into the one owner of the tier order). `_match_consent_block` selects `COALESCE(description, '') AS description` beside the columns it reads and drops headings from `consent_items`; a meeting left with none returns 0. `_resolve_enumerated_to_agenda_items` (used by `strict_reparse_meeting`) drops headings from the rows it resolves against. `match_votes_by_timestamp` selects `title` and `COALESCE(description, '') AS description` with each cued row, computes `item_index_for_vote` over all of them as today, and when the row named is a heading writes nothing for that vote and logs at INFO `vote <id>: the cue at or before it is a heading (item <id>); no link written`.

Tests first, in `tests/unit/test_agenda_match.py` and `tests/unit/test_vote_matcher.py`, named under Validation. Then the fixtures. Before changing the matcher, run the fast tiers and the integration tier once with the rule in place and record under Surprises & Discoveries how many existing tests fail and in which files. Mend each by giving the seeded row that stands for an item a description (the smallest change: in `tests/unit/test_vote_matcher.py` the fixture `sample_vote_and_item` inserts `description` `'A test resolution.'`; the other files' seed helpers likewise), never by changing what a test asserts. An existing test that can only pass by changing its assertion is a Surprises entry and a Decision Log entry, not a quiet edit. If more than about forty tests in more than four files need a changed seed, split the milestone in Progress (the rule and its new tests done; the remaining fixture files named) and stop, as `plans/PLANS.md` House Rules say.

### M3. The item-number tier, the hidden pair, the marked vote

In `vote_matcher.py` add `first_tier_match(vote, items, *, council_surnames, archived)`: it passes `items` through `candidate_items` and returns what the first answering tier returns, in the order `_try_resolution_match`, then `_try_item_number_match` unless `archived`, then `_try_structured_fact_match`, then `_try_keyword_match`. `_match_substantive` reads the meeting's `external_id` once (`SELECT external_id FROM meetings WHERE id = %s`), takes `archived` as true when it is a non-empty string of digits, and calls `first_tier_match`. `_next_match` in `src/docket/services/vote_number_recovery.py` gains an `archived` parameter and calls `first_tier_match` in place of its own chain; its two callers (`list_links` in the same module, and the link rule in `src/docket/services/minutes_reread.py` near line 774) pass whether the vote's meeting is a clip, from the meeting's `external_id`, adding that column to their SELECT if the row does not already hold it. So the listings that predict the matcher keep predicting it.

`_upsert_link` returns a bool. Its first statement selects `is_manual, is_active` for the pair; when a row exists and is manual or is not active it returns False having written nothing; otherwise it runs the upsert as today and returns True. Each of its callers (`match_votes_by_timestamp`, `_match_substantive`, both passes of `_match_consent_block`, and the insert of `strict_reparse_meeting`) adds to its count only on True.

Every SELECT of votes in the three paths, the meeting SELECT of `match_all_unmatched`, and the vote SELECT of `strict_reparse_meeting`'s "insert any enumerated items" loop gain `AND v.no_item_reason IS NULL`.

Restate `test_match_votes_for_meeting_ignores_inactive_ghost_links` in `tests/unit/test_vote_matcher.py`: it asserts today that a vote whose only link is a hidden one is counted (`substantive_matched == 1`) and its row rewritten. Under the new rule it asserts 0 and that the hidden row's `association_type`, `match_method` and `match_confidence` are what was seeded. It keeps its name, because `docs/specs/votes.md` and the completed plans cite it. Read `tests/services/test_vote_number_recovery.py` and `tests/services/test_minutes_reread.py` for tests whose `next match` came from the item-number tier on a meeting seeded with a numeric clip id; each such expectation is restated to what the remaining tiers give and listed in the Decision Log.

### M4. Every hidden link says why

`strict_reparse_meeting`: its deactivating UPDATE also sets `deactivated_reason = 'consent_pulled'`. `rematch_near_cue_links`: `_DEACTIVATE_SQL` sets `'near_cue_rematch'`; `_UPSERT_SQL`'s conflict branch sets `deactivated_reason = NULL` and its WHERE gains `AND vote_agenda_items.deactivated_reason IS DISTINCT FROM 'heading'`. `deactivate_links` in `vote_number_recovery.py`: sets `'number_ruling'`. The link rule of `apply_reread` in `minutes_reread.py` (the UPDATE near line 1094): sets `'reread'`. `reactivate_consent_links_without_pull_evidence` in `maintenance.py`: its SELECT also reads `ai.description` and gains `AND (vai.deactivated_reason IS NULL OR vai.deactivated_reason = 'consent_pulled') AND v.no_item_reason IS NULL`; its Python filter drops a row whose item is a heading by `is_heading`; its UPDATE sets `deactivated_reason = NULL`. `_LINK_COLUMNS` in `minutes_votes.py` gains `deactivated_reason`. Each docstring that lists what its statement writes is brought up to date in the same commit.

One test per path, written first, in the file that already tests the path (names under Validation).

### M5. The listing

Create `src/docket/services/heading_links.py`, on the pattern of `src/docket/services/vote_number_recovery.py` (a module docstring that states the rules, functions that return plain dicts and lists, the script printing what they return). `list_heading_links(slug)` opens one transaction, sets it read-only (`SET TRANSACTION READ ONLY`, as `src/docket/services/agenda_text.py` does), and raises `ValueError` for an unknown slug. It reads the distinct items of the city that have at least one active, non-manual link and no description (`description IS NULL OR description !~ '\S'`), keeps those `is_heading` calls headings, and reads every active non-manual link to them with its vote and meeting. Signatures and the record's keys are under Interfaces and Dependencies.

Each link gets a `kind`: `one-to-one` (association type `explicit`, vote source `minutes_text`), `consent` (`consent_named` or `consent_implicit`), `video` (`explicit`, source `video_ocr`), or `other`. Each gets a `heading` key for grouping: the first line of the title, cut at its first colon, every run of digits replaced by `#`, white space collapsed, upper-cased, at most 60 characters. So `PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT` and `PLEDGE OF ALLEGIANCE: COUNCILOR JA` are one group `PLEDGE OF ALLEGIANCE`, and `ADDENDUM 54.` and `ADDENDUM 61.` are one group `ADDENDUM #.`.

A one-to-one link's vote is marked for a likely `procedural` ruling on two signs, kept apart. `heading_sign`: the heading key matches `^(ROLL CALL|ADJOURN|MINUTES|(APPROVAL|ADOPTION) OF (THE )?(PREVIOUS )?MINUTES)`. `text_sign`: the vote's own tail matches `(minutes|adjourn|recess|suspend|executive session|agenda be)`, the tail being the last 600 characters before the vote's own tally, lower-cased with white space collapsed; the own tally is the last `Ayes:` label (any case) in `own_text(raw_text, match_context)` from `src/docket/analysis/vote_resolution_extractor.py`, and when that text holds no such label the tail is the last 600 characters of it. A vote with both signs is `proposed`.

For each one-to-one link whose vote has no other active link the record carries `next_match`: what `first_tier_match` returns for the vote against its meeting's rows (headings already gone, the item-number tier off for a clip), or `consent block` when `_classify_vote` says so, or None. It is what the daily matching would do the day after the hide, were the vote not marked.

`scripts/hide_heading_links.py list --city <slug> [--out FILE] [--propose FILE]` prints, in this order: `city=<slug> links to a heading=<n> (one-to-one=<a>, consent=<b>, video=<c>, other=<d>) votes=<v> headings=<h> meetings=<m>`; one line per group, most links first, `<links> <heading> | one-to-one=<a> (<method>=<n>, ...) consent=<b> video=<c> | votes=<v> meetings=<m> | <first date>..<last date>` with ` | procedural?` appended when the key has the heading sign; `likely procedural: heading sign=<n> votes, both signs=<n> (proposed), heading sign only=<n>`; `after the hide, the daily matching would file: none=<n>, resolution_number=<n>, structured_fact=<n>, text_similarity=<n>, consent block=<n>, has another active link=<n>`; and `nothing written`. `--out` saves one JSON object per link. `--propose` saves a Markdown file of one line per proposed vote, `- vote <id> | procedural | heading <key>; text: "<the last 160 characters of the tail>"`, under a sentence saying the lines are proposals for the operator to read, strike or keep. Exit 0; an unknown city prints the error and exits 1.

### M6. The apply

`apply_hide(slug, *, expect_hide, expect_keep, keep, save_path)` in `heading_links.py`, and `scripts/hide_heading_links.py apply --city <slug> --expect-hide N --expect-keep K --keep FILE --save FILE`. `keep` is the list of pairs ruled `keep`, read from the file by `read_rulings` of `vote_number_recovery.py` (lines `- vote <id> item <id> | keep | <reason>`; a line ruled `deactivate` is allowed and changes nothing; a file that does not parse stops the script with exit 2 before the database is read).

In one transaction: compute the listing again with the same reads (not read-only this time); split it into links to hide and links kept; when there is nothing of either, print `nothing to do`, write no file and return. When the count to hide is not `expect_hide` or the count kept is not `expect_keep`, print both pairs of figures and `refused: the listing is not the one expected; nothing written`, write nothing and exit 3. Otherwise open `save_path` for exclusive creation (a file that exists is refused, `... exists and is not written over`, exit 2) and write to it, as JSON, every `vote_agenda_items` row about to change, whole, as it stands. Then one statement hides:

    UPDATE vote_agenda_items
       SET is_active = FALSE, deactivated_reason = 'heading', updated_at = NOW()
     WHERE id = ANY(%s) AND is_active AND is_manual = FALSE

and one locks the kept:

    UPDATE vote_agenda_items
       SET is_manual = TRUE, updated_at = NOW()
     WHERE id = ANY(%s) AND is_active AND is_manual = FALSE

If either row count is not the expected figure, roll back, delete the save file just written, print `refused: <n> rows would change where <m> were listed; rolled back` and exit 3. Otherwise commit and print `hidden=<n> kept as manual=<k> saved=<path>`. No row is deleted and no other column is written. A ruling that names a pair not in the listing is printed as `ruling for a link not listed: vote <id> item <id>` and changes nothing.

The dry form is `list` with `--keep FILE`, which M6 adds to `list`: it prints the same lines, the header's figures followed by ` to hide=<n> to keep=<k>`, so the operator reads the two numbers the apply will be held to.

### M7. The no-item rulings and the check

`mark_no_item(slug, rulings, *, apply, expect, save_path)` and `scripts/hide_heading_links.py no-item --city <slug> --rulings FILE [--apply --expect N --save FILE]`. A ruling is a line `- vote <id> | procedural | <reason>` or `- vote <id> | off_agenda | <reason>`; every line beginning `- vote ` must be one and a vote is ruled on once, else exit 2 naming the line. Without `--apply` it prints `rulings=<n> procedural=<a> off_agenda=<b>`, one line `vote <id>: <state>` for each ruling, `would mark=<n>` and `nothing written`. The states: `no such vote`; `not a vote of <slug> without a minutes reader, left alone`; `already marked <reason>`; `has an active link, left alone`; `would mark <reason>`. With `--apply`: `--expect` must equal the `would mark` count or it refuses as the hide does; the `votes` rows to change are saved first; one statement sets `no_item_reason` from a `VALUES` list where the vote is the city's, has no minutes reader, holds NULL and has no active link; a row count that is not the expected figure rolls back. It prints `marked=<n> saved=<path>`. A second run prints every line as `already marked ...` and `nothing to do`.

`check_vote_links(slug)` and `scripts/hide_heading_links.py check --city <slug> [--by-year]`, read-only. Every vote of the city, of any source, gets one state by the first rule that fits: `linked`, it has at least one active link; `no item`, `no_item_reason` is set; `source missing`, its meeting holds no `agenda_items` row; `waiting`, anything else. Three faults are counted: an active, non-manual link to a heading (the M5 reads); a vote with an active link and a `no_item_reason`; an active link whose `deactivated_reason` is not NULL. It prints:

    city=<slug> votes=<n>
    linked=<n> (<pct>%)
    no item=<n> (procedural=<a>, off_agenda=<b>)
    source missing=<n>
    waiting=<n>
    an active link to a heading=<n>
    an active link and a no-item reason=<n>
    an active link that carries a reason=<n>
    check: ok

or `check: FAILED` as the last line, and exits 0 or 1. The four states add up to `votes`; the function asserts it. `--by-year` adds one line per year of the meeting with the four states. `linked` over `votes` is the figure `docs/research/2026-12-26-vote-link-baseline/counts.sql` prints as `votes_linked_to_item`.

### M8. The close

Write `docs/runbooks/birmingham-heading-links.md` on the pattern of `docs/runbooks/birmingham-vote-numbers.md`: what it is for, "Where every command is run" (the main checkout on a clean `main` that holds the merge, a WSL terminal on the Legion, never on the worker; `unset PGOPTIONS`; `DATABASE_URL` from `DATABASE_PUBLIC_URL` by the line in `docs/specs/operations.md`, "Railway specifics"), the steps under "Operator, after the merge" below with each command, what it prints and what makes the operator stop, the undo statements from Idempotence and Recovery, "What a session ran" (the commands this session ran on a throwaway database, each with what it printed), and an empty "Record". Create `docs/runbooks/birmingham-heading-links-kept.md` and `docs/runbooks/birmingham-votes-no-item.md`, each a paragraph giving the line form and saying that it holds no ruling yet.

Reflect into `docs/specs/votes.md`: a section "Headings, hidden links and votes with no item" stating the heading rule and its owner, the three paths' treatment of a heading, the item-number tier's exception, the skip of a hidden pair, the three columns and their values and writers, the commands, and the tests that pin each; and the edits listed under "Statements of the old rule". Add the runbook and the two rulings files to the list in `docs/specs/operations.md` and a sentence to its "Railway specifics"; bring the votes row of `docs/specs/index.md` up to date; edit `docs/specs/item-text.md`, `docs/birmingham/03-votes-and-facts.md` and the two runbook sentences as that list says. In `GOALS.md`, Known unknowns, replace the 89 percent line with what is observed and dated: 62.1% of Birmingham's votes had an active link on 2026-12-26; the diagnosis of 2026-12-27 found about a third of the one-to-one links pointing at an agenda heading; whether every vote can be linked or ruled to have no item, with 97% of links right, without a language-model fallback is the open question; the true baseline is in the runbook's Record once the operator has taken it.

Graduate to `docs/decisions/` (numbers by the rule in the Decision Log, format `docs/decisions/DECISION_FORMAT.md`): that a heading is never a candidate and what a heading is; that a hidden link is never rewritten or counted by the matcher and records its reason; that a vote can be ruled to have no item and what the four states are. Add the debt row for the operator's steps, in order, with "the pull request merges" as its trigger; write the dated re-deferral sentence on `D113` and `D114`; rewrite `D26` to what is left; add a row for the marker-less real rows the rule hides (the minutes-approval line, `ADDENDUM <n>.` rows, `UC REQUEST` and the like), with the rulings step as its trigger. This milestone does not move the plan to `plans/completed/` and does not write the closing retrospective.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-unlinked-votes` (or the checkout the plan is executed in), with that checkout's own `venv/`. A session follows `skills/plan-execute/SKILL.md`, including its removal check on the rules a milestone adds, with the removals file under `tests/removals/birmingham-vote-links-stop-the-damage/`.

At the start and the end of every milestone:

    ./tools/verify

Expected last line, the count being whatever the start-of-milestone run printed (seven by `AGENTS.md` at authoring): `verify: all <n> checks passed in <s>s.` Not run at authoring. Run by the M1 session at its start (commit `56ed33d`) and its end (commit `2e18673`): `verify: all 7 checks passed in 115s.` and `verify: all 7 checks passed in 105s.` The next session may read the starting run from the plan in place of making it, by the rule of `skills/plan-execute/SKILL.md`, if the two commands that rule names print nothing against `2e18673`. The M2 session did so (Decision Log) and made the closing run at commit `0347e39`: `verify: all 7 checks passed in 104s.` The session after it may read its starting run from the plan by the same rule, against `0347e39`.

To run named tests by hand on a throwaway database that a `./tools/verify` in the same checkout will not rebuild, keeping the whole output (the form is from `docs/specs/operations.md`, Tests; `<m>` is the milestone, `<paths>` the test files or ids):

    DATABASE_URL=$(tools/test-db --suffix <m>) venv/bin/python -m pytest <paths> -q -p no:cacheprovider -rfE > /tmp/<m>-tests.txt 2>&1; echo "exit=$?"; tools/test-db --drop --suffix <m>
    tail -3 /tmp/<m>-tests.txt

Not run at authoring. A bare `pytest` is refused by `tests/conftest.py` when `DATABASE_URL` names a database not called `docket_test_*`.

Run at authoring, to the point shown: `venv/bin/python scripts/recover_vote_numbers.py --help` printed `usage: recover_vote_numbers.py [-h] {fetch,dry-run,apply,links,deactivate} ...`, so the form `venv/bin/python scripts/<name>.py <command>` works in this worktree. The lines for `scripts/hide_heading_links.py` could not be run; the file does not exist until M5.

M1, after the migration, against a throwaway database:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m docket.migrations.runner --status | tail -2; tools/test-db --drop --suffix m1

Expected: the last line names the new migration as `applied`.

Run by the M1 session on 2026-12-28 (UTC): it printed `[applied] 52: docket.migrations.052_agenda_item_redirects` and `[applied] 53: docket.migrations.053_vote_link_reasons`. The number taken is 053, the file `src/docket/migrations/053_vote_link_reasons.py` and the test `tests/integration/test_053_migration.py`.

M2, the removal check on the rules the milestone adds (the file is committed by the M2 session; what the run printed is under Surprises & Discoveries):

    tools/removal-check tests/removals/birmingham-vote-links-stop-the-damage/m2.json

Expected: the last line ends `As the file expects.` and the exit status is 0.

Run by the M2 session on 2026-12-28 (UTC) at commit `0347e39`: `removal-check: 16 tried: 16 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0.

M3, the removal check on the rules the milestone adds (the file is committed by the M3 session; what the run printed is under Surprises & Discoveries):

    tools/removal-check tests/removals/birmingham-vote-links-stop-the-damage/m3.json

Expected: the last line ends `As the file expects.` and the exit status is 0.

M5 to M7, each command once against a throwaway database after seeding nothing (expected lines as given in the Plan of Work with every count 0, `nothing written` or `nothing to do` or `check: ok`, exit 0) and once with `--city nowhere` (expected: the error on stderr, exit 1):

    DATABASE_URL=$(tools/test-db --suffix m5) venv/bin/python scripts/hide_heading_links.py list --city birmingham; echo "exit=$?"; tools/test-db --drop --suffix m5

An empty database proves only that the command starts. The acceptance is the tests on seeded rows.

## Validation and Acceptance

Each milestone's acceptance is the named tests failing before its change (recorded from a run at the commit that adds them) and passing after, and `./tools/verify` passing at its end. The removal check of `skills/plan-execute/SKILL.md` is run on each rule a milestone adds.

### M1

`tests/integration/test_<NNN>_migration.py` holds, at least: `test_the_three_columns_are_there_nullable_and_unset` (after every migration, the three columns exist, are nullable TEXT, and an inserted vote and link hold NULL in each); `test_each_column_refuses_a_value_outside_its_list` (an UPDATE to `'nonsense'` raises a check violation on each of the three, and each listed value is accepted); `test_the_down_drops_the_columns_and_the_up_puts_them_back` (after `--down`, none of the three is a column and a seeded hidden link is still hidden; after the up, they are back and NULL). Before the migration file exists each fails on the import of the module; after, all pass. The `--status` line above names the migration applied.

### M2

`tests/unit/test_agenda_match.py`: `test_is_heading_is_no_marker_and_no_description`, one function over this table, each row a title, a description and the answer, obtained at authoring by running the existing functions: `ROLL CALL`, None, heading; `OLD AND NEW BUSINESS`, empty string, heading; `PLEDGE OF ALLEGIANCE: COUNCIL PRESIDENT`, three spaces, heading; `UC REQUEST COUNCILLOR AUSTIN RESOLUTION`, None, heading; `ADDENDUM 54.` then a line break and `A Resolution`, None, heading; `Approval of Minutes from November 4, 2025`, None, heading; `CONSENT ITEM 34.`, None, not; `AFTER TABLE P  ITEM 29.`, None, not; `Addendum Item #41`, None, not; `A Resolution authorizing the Mayor to execute`, with a description, not. And `test_match_rows_calls_a_heading_not_an_item`, that `match_rows` still gives `not_an_item` for the first row.

`tests/unit/test_vote_matcher.py`, on seeded rows. The meeting holds three rows, none with a description: row H, `ROLL CALL`, `item_number` `1`; row I, `ITEM 5.` then a line break and `A Resolution fixing a lien for weed abatement costs`, `item_number` `7`; row J, `ITEM 6.` then a line break and `An Ordinance rezoning certain property for a pharmacy`, `item_number` `8`. The council surnames are Smith and Jones. Each expected result below was obtained at authoring by calling today's tier functions with and without row H, with those two surnames; the roster the seeded meeting's city holds may differ, so the session confirms each before state by running the test at the commit that adds it, and a before state that differs is a Surprises entry.

`test_a_vote_whose_text_names_only_the_heading_gets_no_link`: the vote's text is `the roll call showed nine members present. the following resolution was introduced by councilmember smith, who moved its adoption, which motion was seconded by councilmember jones. Ayes: smith, jones Nays: None`. Today the keyword tier links it to H (`text_similarity`, 0.75); with H gone no tier answers. The test asserts no link row and `substantive_matched == 0`.

`test_a_heading_no_longer_ties_with_the_item_voted`: the text is `the roll call showed nine members present. the following resolution fixing a lien for weed abatement costs was introduced by councilmember smith, who moved its adoption. Ayes: smith, jones Nays: None`. Today no link is written, because H and I both score 1.0 and neither has the margin; with H gone the keyword tier links I at 0.75. The test asserts one active link, to I, `text_similarity`. This is the half of the rule that adds a right link, and the test says so.

`test_a_consent_vote_is_not_linked_to_a_heading_flagged_consent`: a meeting with a consent item `CONSENT ITEM 2.` and its text, and a row `COMMUNICATIONS FROM THE CITY CLERK` with `is_consent` true and no description; a consent-block vote whose text is `the resolutions and ordinances introduced as consent agenda matters were read by the City Clerk ... communications from the city clerk ...` (`_classify_vote` gave `consent_block` for it at authoring). Today the heading is linked as `consent_named` (three of its three significant words are in the text, and the threshold for three is two); after, the vote has one link, to the consent item, and none to the heading.

`test_a_consent_vote_in_a_meeting_whose_only_consent_rows_are_headings_gets_no_link`: `consent_matched == 0` and no row.

`test_strict_reparse_does_not_add_a_link_to_a_heading`: an enumerated entry whose description shares three significant words with a heading row flagged consent resolves to nothing.

`test_a_video_vote_whose_cue_is_a_heading_gets_no_link`: rows cued at 100 (an item), 200 (a heading) and 300 (an item); votes at 250, 305 and 400 seconds. `item_index_for_vote([100, 200, 300], t)` gives index 1, 1 and 2 (run at authoring). After the change the votes at 250 and 305 have no link and the vote at 400 is linked to the third row with confidence 1.0; before it, the first two are linked to the heading. `test_item_index_for_vote_table` passes unchanged, before and after.

The session records how many existing tests failed with the rule in and before the seeds were mended, by file.

### M3

`tests/unit/test_vote_matcher.py`. `test_the_item_number_tier_is_off_for_an_archived_meeting`: rows I and J as above in a meeting whose `external_id` is `1931`; the vote's text is `Item 7 was called. councilmember smith moved that the matter be approved. Ayes: smith Nays: None`. Today the item-number tier links it to I (position 7, confidence 0.7) and no other tier answers (run at authoring); after, the vote has no link. `test_the_item_number_tier_still_runs_for_a_meeting_that_is_not_a_clip`: the same rows and vote in a meeting whose `external_id` is `event-77`; one link to I, `item_number`, before and after.

`test_upsert_link_returns_false_and_writes_nothing_for_a_hidden_pair` and `test_upsert_link_returns_true_when_it_writes`. The restated `test_match_votes_for_meeting_ignores_inactive_ghost_links` (0 counted, the hidden row's columns as seeded). `test_a_hidden_consent_link_is_not_rewritten_or_counted`: a consent-block vote with one hidden link and one consent item not yet linked gives `consent_matched == 1` and the hidden row unchanged. `test_a_vote_ruled_to_have_no_item_is_passed_over_by_every_path`: a marked substantive vote, a marked consent-block vote and a marked video vote, each in a meeting where it would be linked unmarked; no link is written, and `match_all_unmatched` does not list a meeting whose only unlinked votes are marked.

`tests/services/test_vote_number_recovery.py`: `test_the_next_match_leaves_out_headings_and_the_item_number_tier_of_a_clip`, and the existing `test_the_matchers_next_run_after_a_deactivation` and `test_the_matchers_run_after_the_apply_and_the_deactivation_is_what_the_listing_said` pass, which is the proof that the listing still predicts the matcher.

### M4

One test for each path, each seeding the state and asserting the column. `tests/unit/test_vote_matcher.py`: `test_strict_reparse_writes_consent_pulled_on_the_link_it_hides`. `tests/unit/test_vote_rematch.py`: `test_rematch_writes_its_reason_on_the_link_it_hides`, `test_rematch_clears_the_reason_on_a_link_it_revives`, `test_rematch_does_not_revive_a_link_hidden_as_a_heading`. `tests/services/test_vote_number_recovery.py`: `test_a_deactivation_by_ruling_writes_its_reason`. `tests/services/test_minutes_reread.py`: `test_apply_writes_reread_on_a_link_it_hides`. `tests/unit/test_reactivate_consent_links.py`: `test_a_link_hidden_as_a_heading_is_not_brought_back`, `test_a_hidden_link_to_a_heading_with_no_reason_is_not_brought_back`, `test_a_link_of_a_vote_ruled_to_have_no_item_is_not_brought_back`, `test_a_link_brought_back_has_no_reason`. `tests/integration/test_minutes_votes.py`: `test_a_carried_hidden_link_keeps_its_reason`. Each fails before the change (the column is NULL, or the link comes back) and passes after.

### M5

`tests/services/test_heading_links.py`, on rows seeded under a city of the test's own. `test_lists_each_kind_of_link_to_a_heading` (a one-to-one, a consent and a video link to headings are listed with their kinds; a link to a row with a marker, a link to a row with a description, a manual link and a hidden link are not). `test_groups_by_the_heading_key` (the two pledge titles are one group; the two addendum titles are one group `ADDENDUM #.`). `test_a_vote_is_proposed_only_on_both_signs` (heading `ROLL CALL` with a tail naming the minutes: proposed; heading `ROLL CALL` with a tail `moved that said resolution be adopted`: heading sign only; heading `OLD AND NEW BUSINESS` with a tail naming an adjournment: neither listed as proposed). `test_next_match_is_what_the_matcher_then_does`: for each listed one-to-one link the test hides the link by hand, runs `match_votes_for_meeting`, and asserts the vote's active link, or its absence, is what `next_match` said. `test_the_listing_writes_nothing` (row counts and `updated_at` of the three tables unchanged, and a statement that writes fails inside the function's transaction). `test_the_script_prints_the_header_the_groups_and_the_totals` (the lines of the Plan of Work on the seeded rows, `--out` one object per link, `--propose` one line per proposed vote). `test_unknown_city_raises`.

### M6

`tests/services/test_heading_links.py`: `test_apply_hides_the_listed_links_with_the_reason_and_deletes_nothing`; `test_apply_refuses_when_the_count_is_not_the_one_expected` (nothing changed, no save file); `test_apply_rolls_back_when_a_row_changed_under_it` (a link made manual between the listing and the statement, by a second connection: rolled back, save file removed, exit 3); `test_apply_saves_the_rows_first_and_refuses_a_save_file_that_exists`; `test_a_kept_link_is_made_manual_and_stays_active`; `test_a_ruling_for_a_link_not_listed_changes_nothing`; `test_a_second_apply_has_nothing_to_do` (prints `nothing to do`, writes no file); `test_the_matcher_run_after_the_apply_links_no_vote_to_a_heading` (after the apply, `match_votes_for_meeting` is run on each seeded meeting and `list_heading_links` then returns no link). `test_the_runbooks_lines_first_run_second_run`: seeds what a production meeting holds (headings with one-to-one, consent and video links, one kept by a ruling), runs `list --keep`, reads the two figures it prints, runs `apply` with them, runs `apply` again, and asserts each line the runbook will tell the operator to expect.

### M7

`tests/services/test_heading_links.py`: `test_no_item_states` (each of the five states on a seeded vote); `test_no_item_marks_only_a_vote_with_no_active_link`; `test_no_item_refuses_on_a_count_it_did_not_expect`; `test_a_second_no_item_run_has_nothing_to_do`; `test_rulings_that_do_not_parse_are_refused`; `test_every_vote_is_in_one_state` (a linked vote, a marked vote, a vote in a meeting with no items, a waiting vote, and a marked vote in a meeting with no items, which is `no item`: the four figures add up to the votes); `test_check_fails_on_each_fault` (an active link to a heading; a marked vote with an active link; an active link carrying a reason, seeded as the old undo sentence of `docs/runbooks/birmingham-vote-numbers.md` would leave it, by `UPDATE vote_agenda_items SET is_active = TRUE` on a link hidden with a reason: each makes the last line `check: FAILED` and the exit 1, and a manual link to a heading does not); `test_check_is_ok_after_the_apply_and_the_matcher` (the runbook's order on seeded rows: list, apply, no-item, the matcher, check). `test_the_runbooks_lines_resumed`: the same order stopped after the apply and taken up again from `list`, asserting `nothing to do` and then the remaining steps' lines.

### M8

`docs/runbooks/birmingham-heading-links.md` exists and every command line in it is one that `test_the_runbooks_lines_first_run_second_run`, `test_the_runbooks_lines_resumed` or `test_check_is_ok_after_the_apply_and_the_matcher` runs with the same flags; the session lists each line beside its test under "What a session ran". `grep -n "89 percent" GOALS.md` prints nothing. `grep -c "deactivated_reason" docs/specs/votes.md` prints at least 1. `tools/check-plans` prints `ok` for this plan, and `./tools/verify` passes.

### Operator, before the merge

The four read-only counts under "Counts the operator runs before the merge", pasted into Surprises & Discoveries with the time. The two open questions answered or left to their defaults (Decision Log).

### Operator, after the merge

None of these is a session's, and none is a clause of a milestone. They are written out in the runbook by M8 and listed in order on the debt row M8 adds. In brief: deploy `docket-web` (its start line runs the migration), then the worker (`scripts/deploy.sh --service worker`), so the daily matching runs the new rules before anything is hidden; in a shell that can write, run `check` and keep what it prints as the state before; run `list` with `--out`, `--propose` and `--keep`, read every group, and write a `keep` ruling for each link that reads right; run `apply` with the two figures the listing printed and a save file, then `apply` again and see `nothing to do`; read the proposed rulings, commit those kept to `docs/runbooks/birmingham-votes-no-item.md`, and run `no-item` without and then with `--apply`; run `check` and see `an active link to a heading=0` and `check: ok`, and write its `linked` line into the runbook's Record as the true baseline, with the time, before the worker's next `vote_matching`; the next day run `check` again and write beside it how the `linked` figure moved and compare with the listing's "would file" line; replace the provisional sentence in `GOALS.md` with the figure; delete the debt row. The hide and the no-item rulings are best done in one sitting: a vote the daily matching has filed in between reads `has an active link, left alone`.

## Idempotence and Recovery

The migration's statements can be repeated; its down drops the three columns and loses only the reasons and marks, leaving every link as active or hidden as it was. Every script is read-only unless given `apply` or `--apply`. Each write is one transaction of at most two statements, each guarded on the old value (`is_active AND is_manual = FALSE`; `no_item_reason IS NULL` and no active link), held to an expected row count, and rolled back whole on a mismatch; each saves the rows it will change to a file it refuses to overwrite; a second run finds nothing to do and writes no file. Nothing is deleted.

Undo of the hide, good until the matcher has given a vote another link, with the ids from the save file (`jq -r '.[] | select(.is_manual == false) | .id' <save file>`):

    UPDATE vote_agenda_items SET is_active = TRUE, deactivated_reason = NULL, updated_at = NOW()
     WHERE id = ANY('{<ids>}') AND NOT is_active AND deactivated_reason = 'heading';

Undo of a keep: `UPDATE vote_agenda_items SET is_manual = FALSE, updated_at = NOW() WHERE id = ANY('{<ids>}') AND is_manual;`. Undo of a no-item mark: `UPDATE votes SET no_item_reason = NULL WHERE id = ANY('{<ids>}');`. The shape of the save file's JSON is the session's to fix in M6 and the `jq` line in the runbook is written against it and run on a file the tests produce.

Known and accepted: a vote marked `procedural` whose tally the minutes re-read later corrects keeps its mark, and the mark was ruled on the text stored at the time; the re-read's listing prints the vote, and the operator reads the mark again then. Mobile's reader votes are never marked (the command refuses a vote with a minutes reader), so the replacement of reader votes, which does not carry the two new `votes` columns, loses nothing.

If the worker's daily matching runs while the operator is between the listing and the apply, the expected count no longer holds and the apply refuses; the operator lists again.

## Artifacts and Notes

The rule applied to example titles, run at authoring with `PYTHONPATH=src venv/bin/python` over `leading_marker` (description None unless shown):

    'ROLL CALL'                                     marker=None  heading=True
    'OLD AND NEW BUSINESS'            desc=''       marker=None  heading=True
    'CONSENT ITEM 34.'                              marker=34    heading=False
    'UC REQUEST COUNCILLOR AUSTIN RESOLUTION'       marker=None  heading=True
    'NOMINATIONS TO BOARDS AND AGENCIES'            marker=None  heading=True
    'ADDENDUM 54.\nA Resolution'                    marker=None  heading=True
    'Approval of Minutes from November 4, 2025'     marker=None  heading=True
    'A Resolution authorizing the Mayor ...' desc=set marker=None heading=False
    'AFTER TABLE P  ITEM 29.'                       marker=29    heading=False
    'Addendum Item #41'                             marker=41    heading=False
    'Test Resolution'                               marker=None  heading=True

The test cases of M2 and M3 under today's tier functions, run at authoring (each tuple is the resolution, item-number, structured-fact and keyword tier's answer; H is row 1, I row 2):

    names only the heading, all rows : (None, None, None, (1, 0.75, 'text_similarity'))
    names only the heading, H gone   : (None, None, None, None)
    names the lien item, all rows    : (None, None, None, None)
    names the lien item, H gone      : (None, None, None, (2, 0.75, 'text_similarity'))
    'Item 7 was called', I and J     : (None, (2, 0.7, 'item_number'), None, None)
    item_index_for_vote([100, 200, 300], 250 / 305 / 400) : 1 / 1 / 2

## Interfaces and Dependencies

No new library. Everything is `psycopg2` through `docket.db` (`db`, `db_cursor`), as the neighbouring services use it.

In `src/docket/analysis/agenda_match.py`:

    def is_heading(row: Mapping) -> bool:
        """True for a stored row with no leading marker and no description."""

In `src/docket/analysis/vote_matcher.py`:

    def candidate_items(items: Sequence[Mapping]) -> list:
        """The rows a vote may be linked to: every row that is not a heading."""

    def first_tier_match(vote, items, *, council_surnames: set[str], archived: bool) -> tuple[int, float, str] | None:
        """The first answering tier's (item id, confidence, method) over candidate_items(items); the item-number tier is not asked when archived."""

    def _upsert_link(cur, *, vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context, provisional) -> bool:
        """True when a row was written; False, with nothing written, for a manual or a hidden pair."""

In `src/docket/services/vote_number_recovery.py`, `_next_match(vote, items, surnames, item_id, other_items, *, archived)`.

In `src/docket/services/heading_links.py`:

    HEADING = "heading"
    KINDS = ("one-to-one", "consent", "video", "other")

    def heading_key(title: str | None) -> str
    def list_heading_links(slug: str, *, read_only: bool = True) -> dict
    def apply_hide(slug: str, *, expect_hide: int, expect_keep: int, keep: list[tuple[int, int]], save_path: Path) -> dict
    def read_no_item_rulings(path: Path) -> list[dict]
    def mark_no_item(slug: str, rulings: list[dict], *, apply: bool = False, expect: int | None = None, save_path: Path | None = None) -> dict
    def check_vote_links(slug: str, *, by_year: bool = False) -> dict

`list_heading_links` returns `{"slug", "links", "groups"}`. Each link is a dict with `link_id`, `vote_id`, `item_id`, `meeting_id`, `clip`, `meeting_date`, `kind`, `association_type`, `match_method`, `match_confidence`, `item_title`, `heading`, `other_active_links`, `heading_sign`, `text_sign`, `proposed`, `tail` and `next_match`. Each group is a dict with `heading`, `links`, `by_kind`, `by_method`, `votes`, `meetings`, `first`, `last` and `heading_sign`. `check_vote_links` returns `{"slug", "votes", "linked", "no_item", "no_item_by_reason", "source_missing", "waiting", "to_heading", "linked_and_no_item", "active_with_reason", "ok", "by_year"}`.

`scripts/hide_heading_links.py` has four commands, `list`, `apply`, `no-item` and `check`, each taking `--city`, with a `main(argv)` that returns the exit status as `scripts/recover_vote_numbers.py` does: 0 done, 1 an unknown city or a failed check, 2 a file that does not parse or a save file that exists, 3 a refused write.

The layer rule holds: `agenda_match.py` and `vote_matcher.py` are under `analysis/` and import no service; `heading_links.py` is a service and imports from `analysis/` and from the service `vote_number_recovery` (`read_rulings`), a sideways import the services already make (`minutes_reread.py` imports from it).

## Revision notes

2026-12-28 (UTC), authored. Nothing revised.
