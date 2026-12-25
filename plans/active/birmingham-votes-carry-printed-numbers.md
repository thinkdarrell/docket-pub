# Birmingham minutes votes carry the number their minutes print, and every doubtful number link has a written ruling

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub stores one row for every motion the Birmingham City Council votes on, read from the city's minutes PDF. Each row may carry the number the clerk prints above the motion (`RESOLUTION NO. 1970-25`, `ORDINANCE NO. 2091-G`), and that number is one of the ways a vote is filed under the agenda item it decided. On 2026-12-22 the operator corrected every stored number to a stricter rule (the number must be the vote's own heading, never a number its text merely cites). That correction could only look at the excerpt of the minutes stored with each vote, which begins 1,500 characters before the vote. When a resolution is long, its heading lies before the excerpt, so the correction could not see it and wrote NULL: 178 votes lost a number the city's minutes may well print. The same run listed 68 links from a vote to an agenda item that had been made through a number the vote no longer holds; nobody has read them, so some may file a vote under an item it did not decide.

After this work three things can be observed. First, a new command reads the city's minutes themselves for each of those 178 votes, finds the vote in them, and prints one line per vote: the number its own heading prints, or why none is stored (no heading in the vote's passage, the city no longer serves the minutes, the vote could not be found in the text). Beside each it prints the number the vote held before 2026-12-22. It writes nothing unless told to, and then writes only where the vote still holds NULL. Second, running the older correction again after the recovery reports the recovered votes as left alone; today it would set every recovered number straight back to NULL, because it still judges from the excerpt. Third, each of the 68 links has a written ruling in the repository, `keep` with the reason or `deactivate`, and the deactivations are one targeted statement the operator runs from a runbook.

No page prints a Birmingham vote's number today (`src/docket/web/templates/meeting_detail.html` prints a number only for a vote read by Mobile's minutes reader), and this plan adds none. What a reader can notice is which agenda item a vote is filed under: a link ruled wrong disappears from the item's page, and a vote with a recovered number may be filed by the worker's daily matching under the one item that prints that number.

A session cannot see production or the city's site. So the proof inside the repository is tests: a vote whose heading lies more than 1,500 characters before its tally gets its number from the whole minutes text, a vote with no heading stays NULL, and the older correction leaves a recovered number alone (that last test fails today). The proof on real rows is the operator's read-only run from this branch between milestones M2 and M3, whose saved output M3 and M4 read, and the operator's writes after the pull request merges.

This plan pays debt row `D242` of `docs/DEBT.md`. Its closing milestone rewrites the row into the operator's ordered steps; the operator deletes it, or rewrites it to what is left, once the steps are recorded.

## Progress

- [ ] M1. A command reads the minutes of each Birmingham vote that holds no number and whose stored text shows only its own tally, prints the number the vote's heading prints or why none is stored, writes only with its apply flag, and the stored-vote correction no longer sets such a number back to NULL.
- [ ] M2. The links the number tier would not make again can be listed beside their votes' passages and their items, and deactivated from a file of written rulings by one statement.
- [ ] M3. The operator's read-only run is read: the recovery's totals and ten recovered votes are recorded, and the first 34 links of the listing each have a written ruling.
- [ ] M4. Every remaining link of the listing has a written ruling, and the rulings file parses into one deactivation statement.
- [ ] M5. The votes spec, the operations spec, a decision record, the operator's runbook and the debt register say what is now true.

## Surprises & Discoveries

As authored on 2026-12-23, nothing has been executed, so no milestone has an observation yet. What the author found while reading the code, which shaped the plan, is recorded here because a later session would otherwise meet it mid-milestone.

- Observation: a deactivated link is not the end of the story for its vote. The worker's daily task `match_all_unmatched` in `src/docket/analysis/vote_matcher.py` selects every meeting holding a vote with no active link and runs the matcher on it again. A vote whose number link is deactivated is such a vote the next morning. The matcher's lower tiers (item number, shared facts, title similarity) may then choose an item for it.
  Evidence: `match_all_unmatched` selects `FROM votes v LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id AND vai.is_active WHERE vai.id IS NULL AND v.minutes_reader IS NULL`; `src/docket/worker/tasks.py` calls it. Read by the author, not run.

- Observation: when the matcher chooses, for such a vote, the very item whose link was deactivated, the link stays hidden. `_upsert_link` in the same module updates the existing row's method and confidence on conflict and never sets `is_active`, so the row stays inactive and the vote stays unfiled. When it chooses a different item, a new active link is inserted.
  Evidence: the `ON CONFLICT (vote_id, agenda_item_id) DO UPDATE SET association_type, match_method, match_confidence, excerpt_context, updated_at` clause of `_upsert_link` names no `is_active`. The only statements that set `is_active = TRUE` on this table are in `src/docket/services/vote_rematch.py` (timestamp links of video votes) and `reactivate_consent_links` in `src/docket/services/maintenance.py` (association types `consent_named` and `consent_implicit` only); a number link has association type `explicit`. Read by the author, not run. M2's test `test_the_matchers_next_run_after_a_deactivation` observes it.

- Observation: the correction script as it stands on `origin/main` would undo this plan's recovery, and already threatens votes ingested since 2026-12-22. The parser now reads a new vote's number from the whole passage, so a newly ingested vote with a long resolution holds a number while its stored excerpt shows no heading; `plan_corrections` computes NULL for it from the excerpt and lists it as `set to NULL ... own tally only`.
  Evidence: `_build_vote` in `src/docket/analysis/minutes_parser.py` calls `own_number(text[:match.end()])` on the whole minutes; `plan_corrections` in `src/docket/services/vote_numbers.py` calls `own_number(vote["raw_text"])` on the stored excerpt. Read by the author, not run on such a row; M1's test `test_a_recovered_number_is_left_alone_by_the_correction` fails before M1's change and passes after.

- Observation: the baseline of the two test files this plan restates or leans on. On a database built by `tools/test-db --suffix author`, `venv/bin/python -m pytest tests/services/test_vote_numbers.py tests/unit/test_vote_resolution_extractor.py -q -p no:cacheprovider -rfE` printed `rc=0` and `79 passed, 1 warning in 1.08s`; `--collect-only` on `tests/services/test_vote_numbers.py` printed `15 tests collected`. On the same database `venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham` exited 0 and printed zeros and `nothing written` (the throwaway database holds Birmingham and no vote).
  Evidence: run by the author on 2026-12-23 at about 16:00Z in this worktree at `origin/main` commit `50fbe1a`; the database was dropped afterwards.

- Observation (M1, the before state): with the tests written and no line of `src/` or `scripts/` changed, the by-hand test command printed `rc=1` and `44 failed, 7 passed, 1 warning in 2.38s`. All 35 tests of the new file `tests/services/test_vote_number_recovery.py` failed (`--collect-only` printed `35 tests collected`), none errored, and nine of `tests/services/test_vote_numbers.py` failed, `test_a_recovered_number_is_left_alone_by_the_correction` among them; the seven that passed are tests of that file the new rule does not touch.
  Evidence: run by the M1 session on 2026-12-25 at about 02:40Z on a database built by `tools/test-db --suffix m1`, the output kept in the session scratchpad. The commit that holds the tests failing is the one this entry is committed in.

- Observation (M1, after the code): the by-hand test command printed `rc=0` and `51 passed, 1 warning in 4.34s`. `--collect-only` printed `35 tests collected` for `tests/services/test_vote_number_recovery.py` and `16 tests collected` for `tests/services/test_vote_numbers.py`. On the throwaway database (Birmingham and no vote) the three script lines of Concrete Steps each printed `rc=0`: the dry run `city=birmingham candidates=0`, `meetings=0`, the seven totals as zeros and `nothing written`; the fetch `meetings=0 fetched=0 cached=0 skipped=0`, with the cache directory still empty afterwards; the correction `set to NULL=0 (whole passage read)` and `own tally only and no heading in the stored text, left alone=0 (holding NULL=0, holding a number=0)`. Also run there: `apply` ended `updated=0`, and `dry-run --city nowhere` printed `no municipality with slug 'nowhere'` and `rc=2`. `grep -rn "set_null_window_only" src scripts tests` printed nothing.
  Evidence: run by the M1 session on 2026-12-25 at about 02:55Z, database `tools/test-db --suffix m1`, cache directory in the session scratchpad (the session's `/tmp` paths are under its scratchpad).

## Decision Log

- Decision: the recovery reads the city's minutes PDF through the Granicus adapter and does not read the `minutes_texts` table.
  Rationale: a stored vote is found in the minutes by comparing its stored excerpt with the excerpt the parser cuts from the full text, so the full text must be extracted the way ingest extracted it. Ingest uses `extract_text_from_pdf` in `src/docket/analysis/minutes_parser.py` (pages joined, empty pages dropped), which `GranicusAdapter.fetch_minutes_text` in `src/docket/adapters/granicus.py` calls. `minutes_texts.text` is written by `extract_pages` in `src/docket/ai/transcripts/minutes.py`, which keeps empty pages, so its text differs wherever a page is empty, and it exists only for meetings the transcript comparison has reached. Two sources would mean two answers for one vote. The cost is one polite request per meeting, at most 246 if every one of the 178 votes and 68 links were in a different meeting. Going through the adapter also keeps the request out of the service layer, which debt row `D247` asks of any new fetch.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: a stored vote is matched to a parsed vote by its excerpt, compared with runs of whitespace collapsed, first at the position its `external_id` names and otherwise where exactly one parsed vote has that excerpt; anything else is `vote not found in the text` and stores nothing.
  Rationale: Birmingham's vote ids are `<clip>-vote-<n>` with n counted in the parser's order, which is not the document's order (votes with a preamble come first, bare tallies after), so the position alone could name a different vote if the city replaced the PDF. The excerpt is 1,700 characters of the minutes and identifies the vote. A wrong match would store another vote's number; no match stores nothing (`docs/PRINCIPLES.md`, "Source or silence"). Whether the excerpts still match after years (the PDF library may have changed how it spaces text) is not known; the operator's run measures it, and M3 states what share of `vote not found in the text` makes a looser match a decision for a new milestone.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the correction (`plan_corrections`) leaves a vote alone when its stored text holds exactly one tally and no heading line, whatever number it holds, and counts it apart. It no longer sets such a vote to NULL.
  Rationale: with one tally in the excerpt, the excerpt begins inside the vote's own passage, so it cannot show that the passage has no heading. Before 2026-12-22 setting such a vote to NULL removed numbers the old rule had taken from running text, and that was wanted; production has now been corrected, new votes are read from the whole passage, and the only numbered votes of this shape from now on are ones whose number came from the whole minutes (new ingest, or this plan's recovery). Two alternatives were weighed. A column recording where a number came from would be a migration for 178 rows. Having the correction consult the cached minutes when a directory on the operator's disk happens to hold them would make its answer depend on that disk. The cost of the choice: on a database restored from before 2026-12-22 the correction no longer removes the cited numbers of such votes; the recovery command does not either, since it writes only over NULL. That is recorded in the decision record M5 writes.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the recovery covers the votes the saved listing `vote-numbers.txt` names as set to NULL, not every NULL vote with one tally in its excerpt.
  Rationale: the operator's goal names the 178. Votes that were NULL before 2026-12-22 and have one tally in their excerpt may also have a heading before the excerpt; their count is not known (M1's correction prints it as `holding NULL`), and reading them means a request for the minutes of most meetings of 2008 to 2026. The command can do it (without `--old-numbers` it takes every such vote), and the count goes on the debt row for the operator to decide.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the heading forms of decision `0155` are not widened. For a vote whose passage has no heading the dry run prints the line of the passage that holds the old number, so a form the rule does not read can be seen and recorded, and nothing more is done with it.
  Rationale: the operator's brief settles it; a number is stored only where the city's heading prints it in a form the rule already reads.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the matcher module `src/docket/analysis/vote_matcher.py` is not edited. The link listing imports its private tier functions to say what the next daily run would do with a vote whose link is deactivated.
  Rationale: debt row `D111` fires on any edit to that module other than a rule change and would oblige this plan to move its seven transaction-opening functions into services. `src/docket/services/vote_numbers.py` already imports `_try_resolution_match` from it. The order of the tiers is thereby written twice, in `_match_substantive` and in the listing; M2's test runs the real matcher after a deactivation and asserts it did what the listing said.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: a ruling is `keep` or `deactivate` and nothing else. A link is kept only when the text supports it; a link the text does not support is deactivated; a link that cannot be judged because the minutes are not served and the excerpt does not show the subject is kept and counted on the debt row.
  Rationale: `D242` names leave-or-deactivate. Finding the right item for a vote by hand is the unbuilt screen of `D26`. The exact rule is in Plan of Work, M3.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the rulings are cut across two milestones at line 34 of the listing.
  Rationale: each ruling needs up to 2,600 characters of the vote's passage and the item's text read; 68 of them, with the plan and the recovery's totals, do not fit one session with room to write the evidence back.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: production reads, every request to the city, and every production write are the operator's, or a session's only at the operator's word outside the factory. No milestone's Progress line or acceptance contains one.
  Rationale: a factory session is refused a production read and told not to reach outside the repository (`skills/plan-author/SKILL.md`, step 8). M3 and M4 work from the files the operator's run saves under a git-ignored directory of this worktree.
  Date/Author: 2026-12-23, the authoring session (Claude).

- Decision: the branch was moved onto `origin/main` at `e589ce3` before any milestone ran, and `e589ce3` is the commit of the passing baseline run. Where a milestone removes a rule to show its tests pin it, it uses `tools/removal-check` with a removals file under `tests/removals/birmingham-votes-carry-printed-numbers/`, as `skills/plan-execute/SKILL.md` now says.
  Rationale: plan `removal-check-is-a-committed-tool` merged on 2026-12-23 (pull request 223) after this plan was authored at `50fbe1a`. It added `tools/removal-check`, made its self-test the seventh check of `./tools/verify`, and took decision `0156` and debt rows `D249` to `D252`. Under `src/`, `tests/` and `scripts/` it added five removals files in `tests/removals/removal-check-is-a-committed-tool/` and changed nothing else (`git diff --stat 50fbe1a e589ce3 -- src tests scripts`), so the figures in Surprises & Discoveries and in Artifacts and Notes observed at `50fbe1a` still describe the code; this plan names no decision or debt number above `0155` and `D248` and takes its new decision's number by the rule when M5 runs. After the move `./tools/verify` in this worktree ended `verify: 196s of the 360 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 196s.`
  Date/Author: 2026-12-23, an operator-directed session (Claude), outside the factory.

- Decision: the branch was moved again, onto `origin/main` at `54716a7`, still before any milestone, and `54716a7` is the commit of the passing baseline run in place of `e589ce3`.
  Rationale: pull requests 224 (removal-check follow-ups) and 225 (plan `allowlist-refresh-says-if-it-read`) merged on 2026-12-24 UTC. Between `e589ce3` and `54716a7` the only files changed under `src/`, `scripts/` and `tests/` are `src/docket/web/admin.py`, `src/docket/web/source_security.py`, `tests/unit/test_source_security.py` and removals files under `tests/removals/`, none of which this plan reads or edits. The budget of `./tools/verify` is now 480 s (decision `0157`), and the highest numbers spent on `origin/main` are decision `0158` and debt row `D253`. After the move `./tools/verify` in this worktree ended `verify: 106s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 106s.`
  Date/Author: 2026-12-24, an operator-directed session (Claude), outside the factory.
- Decision: the branch was moved a third time, onto `origin/main` at `1e20315`, still before any milestone, and `1e20315` is the commit of the passing baseline run in place of `54716a7`.
  Rationale: pull requests 226 (the runbook `birmingham-fix-the-record`, step 3), 227 (the debt register after 2026-12-24) and 230 (row `D43`) merged on 2026-12-24. All three are documents: between `54716a7` and `1e20315` only `docs/DEBT.md`, `docs/runbooks/birmingham-fix-the-record.md` and `docs/specs/item-summaries.md` changed, and nothing under `src/`, `scripts/` or `tests/`. Row `D248`, which this plan names among what it leaves out, was paid and deleted by pull request 227 (item 2029 completed); the plan never read or edited it, so nothing in a milestone changes. The highest numbers spent on `origin/main` are still decision `0158` and debt row `D253`. After the move `./tools/verify` in this worktree ended `verify: 104s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 104s.`
  Date/Author: 2026-12-24, an operator-directed session (Claude), outside the factory.
- Decision: the branch was moved a fourth time, onto `origin/main` at `05d779e`, still before any milestone, and `05d779e` is the commit of the passing baseline run in place of `1e20315`.
  Rationale: pull request 231 merged on 2026-12-24 and deleted debt row `D253` from `docs/DEBT.md`, after the operator deployed `docket-web` and saw the allowlist refresh answer 200 on production; no other file changed between `1e20315` and `05d779e`. The highest decision on `origin/main` is still `0158`. The last row of the register is now `D252`, and `D253` is a number already spent once and deleted, which a session that takes a new row id should know before it reads the last row as the highest id spent. After the move `./tools/verify` in this worktree ended `verify: 104s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 104s.`
  Date/Author: 2026-12-24, an operator-directed session (Claude), outside the factory.
- Decision: the M1 session did not make the starting run of `./tools/verify`; it read the passing run from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs from that tree. The entry above names `05d779e`; `git status --short` printed nothing, and `git diff --stat 05d779e HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-25, the M1 session (Claude).

- Decision: in `test_the_runbooks_lines_first_run_and_second_run` the first vote of the seeded minutes is given its number `1969-25` before the sequence runs; every other test stores all three votes with NULL as Plan of Work says.
  Rationale: Plan of Work asks both that each seeded vote be stored NULL and that the correction, run after the apply, print `set from NULL=0`. The first vote's stored text shows its own heading, so the correction would set it from NULL and print 1. On production the correction of 2026-12-22 already wrote such numbers (its second listing read `unchanged=10246`), so the runbook's sequence starts from a vote that holds its heading's number, and the test seeds that.
  Date/Author: 2026-12-25, the M1 session (Claude).


## Outcomes & Retrospective

As authored on 2026-12-23, nothing has been executed and there is no outcome to compare with the purpose. The closing milestone (M5) writes here what was built, what the operator's read-only run showed, and what remains the operator's. The closing retrospective and the move of this file to `plans/completed/` belong to the retro stage that follows the last milestone, not to any milestone.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python 3.10 application (Flask, PostgreSQL) that ingests Alabama municipal meeting records. Code that fetches from a city's site lives in `src/docket/adapters/`; code that parses and matches lives in `src/docket/analysis/`; code that opens database transactions lives in `src/docket/services/`; scripts an operator runs by hand live in `scripts/` and call services. Production is a PostgreSQL database on Railway with a 1 GB volume. `./tools/verify` is the one check command: it builds a throwaway database from the migrations, runs every test tier against it, and exits zero only when everything passed (about 80 seconds on the development machine; budget 360 seconds). A bare `pytest` is refused unless `DATABASE_URL` names a database called `docket_test_*`; `tools/test-db --suffix <s>` builds one and prints its URL, and `tools/test-db --drop --suffix <s>` removes it.

### Terms

A minutes vote is a row of the table `votes` with `source = 'minutes_text'`. A first-writer vote is one with `minutes_reader IS NULL`: it was written by Birmingham's ingest path, as opposed to Mobile's minutes reader (`minutes_reader = 'mobile'`), which this plan does not touch.

A tally is the line `Ayes: <names>` in the minutes, followed by `Nays: <names>`. The parser `src/docket/analysis/minutes_parser.py` makes one vote per tally.

The stored window, or excerpt, is `votes.raw_text`: the minutes text from 1,500 characters before the tally block to 200 characters after it (`PRE_VOTE_WINDOW` and `POST_VOTE_WINDOW` in the parser), stripped of surrounding whitespace.

A vote's own passage is the stretch of the minutes from the end of the tally before it (the end of that tally's `Nays:` line) to the vote's own `Ayes:` line, or from the start of the minutes when no tally comes before. `own_passage` in `src/docket/analysis/vote_resolution_extractor.py` computes it from a text whose last tally is the vote's own.

A heading line is `RESOLUTION NO. <n>` or `ORDINANCE NO. <n>` alone on its line. The vote's own number is the number on the last heading line of its own passage; a passage with no heading line gives NULL. `own_number` in the same module computes it. This is decision `0155` (`docs/decisions/0155-a-minutes-votes-number-is-its-own-headings-and-a-number-its-text-cites-is-not.md`), and this plan does not change the rule or the forms a heading may take.

A link is a row of `vote_agenda_items` (migration `src/docket/migrations/009_vote_agenda_items.py`): `vote_id`, `agenda_item_id`, `association_type`, `match_method`, `is_manual`, `is_active`, unique on the pair. Pages show only links with `is_active` true. The number tier is `_try_resolution_match` in `src/docket/analysis/vote_matcher.py`: it tries the vote's own number, then each number the vote's own passage cites, and links at the first number that exactly one agenda item of the meeting holds in its title or description, with `match_method = 'resolution_number'` and association type `explicit`.

A clip is Birmingham's Granicus recording id, stored as `meetings.external_id` (digits). A Birmingham minutes vote's `external_id` is `<clip>-vote-<n>`, n counting from 1 in the order the parser produced the votes: `_parse_votes` first collects every tally with a preamble ("the vote was as follows", "upon the roll being called") and then the bare tallies, so n is not the order of the document.

### What happened on 2026-12-22

`scripts/correct_vote_resolution_numbers.py --city birmingham --apply` (service `src/docket/services/vote_numbers.py`, functions `plan_corrections` and `apply_corrections`) read every first-writer minutes vote of Birmingham, 2008 to 2026, computed `own_number` from each stored window, and wrote the result. The record is `docs/runbooks/birmingham-fix-the-record.md`, Record, step 7: of 10,246 votes, 9,101 unchanged, 280 took another number, 13 a number from NULL, and 852 became NULL, of which 674 had a tally before their own in the window (the whole passage was read, so NULL stands) and 178 had only their own tally (`own tally only`: the heading may lie before the window). Of 172 active `resolution_number` links of changed votes, 104 would be made again by the tier and 68 would not (23 of them in 2015, 9 in 2024 to 2026). A second listing read `unchanged=10246`. The listing with every old number, and the 68 lines `link not found again: vote <id> item <id>`, was saved as `vote-numbers.txt` in the main checkout, `/home/thinkdarrell/docket-pub/data/archived_agendas/kept-run-files/vote-numbers.txt`, which git ignores. Its line forms, from the script's code, are `vote <id>  <old> -> <new>` (two spaces after the id; NULL is printed `NULL`) and `link not found again: vote <id> item <id>`. The file does not say which of its 852 `-> NULL` votes are the 178; that is recomputed from the database (one tally in the stored text).

The author did not read that file or production: the authoring session was confined to this worktree. So unread at authoring are: how many meetings the 178 votes and the 68 links span, how many of those minutes the city still serves as a PDF, how many NULL votes with one tally there are beyond the 178, and whether the 68 links are all still active. The operator's run between M2 and M3 measures each, and the commands print them.

### Who reads what this plan changes

The column `votes.resolution_number` changes from NULL to a number on recovered votes. Its readers, found by `grep -rn resolution_number src scripts`: `src/docket/web/templates/meeting_detail.html` prints it only inside `{% if vote.minutes_reader and ... %}`, so never for a Birmingham vote; `src/docket/services/query.py` carries it into the vote model for that template; `_match_substantive` in `src/docket/analysis/vote_matcher.py` hands it to the number tier for votes with no active link, so a recovered number on an unlinked vote is tried at the worker's next daily matching, and the dry run prints which votes that would newly link; `_match_consent_block` selects the column and does not use it; `plan_corrections` reads it (M1 changes what it does with it); `scripts/backfill_vote_context.py` writes only rows whose `raw_text` is NULL; `src/docket/services/minutes_votes.py` writes only Mobile's rows; `scripts/spikes/lineage/` reads an export, not production.

The column `vote_agenda_items.is_active` changes from true to false on links ruled `deactivate`. That state already exists (the matcher's strict re-parse and `src/docket/services/vote_rematch.py` produce it) and every page query filters on `is_active`. What becomes of such a vote afterwards is in Surprises & Discoveries: the daily matcher takes it up again, may file it under another item through a lower tier, and cannot make the deactivated link active again. No code sets a deactivated `explicit` link active again.

### Statements of the old rule, and what becomes of each

`grep -rn "own tally only\|set_null_window_only\|D242"` over the tree (plans/completed aside) printed these, each an edit or a leave-alone. `src/docket/services/vote_numbers.py` (the count key and the docstring) and `scripts/correct_vote_resolution_numbers.py` (docstring and listing): edited by M1. `tests/services/test_vote_numbers.py` (the count key at the `test_plan_counts` assertion, and `own tally only=1` in `test_script_prints_the_plan_and_writes_nothing`): restated by M1. `docs/specs/votes.md`, the paragraph "Two sources": edited by M5. `docs/DEBT.md` row `D242`: rewritten by M5. `docs/decisions/0155-...md`, the sentence "A stored vote corrected from its `raw_text` holds NULL where the heading lies before the stored window": left as written, because a decision record is dated history; M5's new record says it supersedes that sentence, and adds to 0155 only what `docs/decisions/DECISION_FORMAT.md` prescribes for a record partly superseded. `docs/runbooks/birmingham-fix-the-record.md` (step 7's description of the lines the script prints, the instruction to write on `D242`, and the Record): the Record and the steps as run are left alone; M5 appends one dated sentence to step 7 saying the script's `set to NULL` line changed with this plan and naming the new runbook. `plans/completed/birmingham-items-match-city-documents.md`: an archive, left alone. Because `D242` stays cited by that runbook, by decision `0155` and by that completed plan, no acceptance clause of this plan says the id prints nowhere.

### Debt rows this work passes

Found by grepping `docs/DEBT.md` for each file the Plan of Work edits or calls. `D242` is paid, as above; its own trigger is met (step 7 is recorded and 178 is more than a handful). `D26` (no screen to correct a vote link by hand) is not tripped: its trigger is "a video vote the near-cue rule still files wrongly ... or a reader's report", and this plan deactivates by one statement; M5 adds a dated sentence to it only if a ruling records a vote the matcher will refile wrongly. `D111` (`vote_matcher.py` opens its own transactions) is not tripped: its trigger is "the next plan that touches the module", and this plan does not edit the module (Decision Log). `D92` is not tripped: its trigger is a plan that "adds a module under `src/docket/ai/` or `src/docket/analysis/` that opens a transaction", and the new module is under `src/docket/services/`. `D247` (two services request files from a city themselves) is not tripped: its trigger is a plan that "adds a request to a city's site under `src/docket/services/`", and the new fetch calls `GranicusAdapter.fetch_minutes_text`, an adapter's method, so the request is the adapter's; M5 says so in a dated sentence on the row. `D237` names `minutes_parser.py` and `granicus.py`; its trigger is the operator reading a spike's results, and neither file is edited. `D9` (specs missing by area): M5 reflects the behaviour into `docs/specs/votes.md`, which is what its trigger asks. `D179` and `D200` name `docs/specs/votes.md` for Mobile's sections, which this plan does not touch. The many rows that name `docs/specs/operations.md` do so for their own paragraphs; this plan adds one sentence and one index line to that file and changes none of theirs.

### Work in flight

`plans/active/` held no other plan when this one was authored.

## Plan of Work

### M1. The recovery command, and a correction that agrees with it

Goal: a recovered number can be found, printed, written, and survives the older correction. At the end there is a new service module, a new script with three subcommands, a changed rule in the correction, and tests.

Create `src/docket/services/vote_number_recovery.py`. Its module docstring says what it is for in the words of Purpose above. It holds the following, with the signatures in Interfaces and Dependencies.

Reading the saved listing. `read_old_numbers(path)` reads a file in the form `scripts/correct_vote_resolution_numbers.py` printed on 2026-12-22. A line matching `^vote (\d+)\s+(\S+) -> (\S+)$` whose third group is `NULL` gives an entry in `numbers` (vote id to old number). A line matching `^link not found again: vote (\d+) item (\d+)$` gives a pair in `links`, in file order. Every other line is ignored.

Choosing the votes. A candidate is a first-writer minutes vote of the city (`source = 'minutes_text'`, `minutes_reader IS NULL`, the meeting's municipality has the slug) whose `resolution_number IS NULL` and whose `raw_text` holds exactly one tally (`tally_count(raw_text) == 1`, from `docket.analysis.vote_resolution_extractor`) and no heading (`own_number(raw_text) is None`). When old numbers are given, the candidates are those whose id is in `numbers`; the rest are counted as `not in the old-numbers file`. Each candidate carries its id, `external_id`, `raw_text`, its meeting's id, date, clip (`meetings.external_id`) and `minutes_url`.

Fetching the minutes. `fetch_minutes` takes the meetings of the candidates, and when old numbers are given also the meetings of the votes named in `links`, one row per meeting in date order. For each, with cache directory D and clip C: if `D/minutes-C.txt` exists the meeting is `cached`; if `D/minutes-C.skip` exists and `retry_skipped` is false it is `skipped` with the reason the file holds; if the meeting has no `minutes_url` it writes the skip file with `no minutes link`; otherwise it asks the city's adapter. The adapter is built once with `docket.adapters.get_adapter(adapter_class, slug, config)` from the city's `municipalities` row, with the config's `delay` replaced by the larger of the caller's `delay` and `MIN_DELAY` (2.0 seconds), and must have a method `fetch_minutes_text`; a city whose adapter has none is refused with `ValueError`. The call is `adapter.fetch_minutes_text(raw_meeting)` with a `docket.models.protocol.RawMeeting` built from the meeting row (the method reads only `minutes_url`). `GranicusAdapter.fetch_minutes_text` downloads the PDF, sleeps the adapter's delay after the request whatever came back, and returns the text `extract_text_from_pdf` gives, or None for anything that is not a PDF with text. A text is written to `D/minutes-C.txt` as UTF-8 and the meeting is `fetched`; None writes the skip file with `no PDF text from the city`. One request at a time; the service adds no request of its own. A run stopped part way is resumed by running it again: cached and skipped meetings are not asked for twice.

Planning. `plan_recovery` gives each candidate one outcome, by these steps in order. If neither `D/minutes-C.txt` nor a skip file exists the outcome is `minutes not fetched`. If the skip file exists the outcome is its reason, shown as `no minutes link` or `minutes not served`. Otherwise the text is read and parsed with `parse_minutes` from `docket.analysis.minutes_parser`; write norm(s) for s with every run of whitespace replaced by one space and the ends stripped. Let n be the number after `-vote-` in the candidate's `external_id`. If the parse produced at least n votes and norm of the n-th parsed vote's `raw_text` equals norm of the stored `raw_text`, that parsed vote is the hit. Otherwise, if exactly one parsed vote's normalised `raw_text` equals the stored one, it is the hit. Otherwise the outcome is `vote not found in the text`. With a hit: if its `resolution_number` is not None the outcome is `recovered` with that number (the parser computed it with `own_number` over the minutes cut at the end of the vote's block, which is decision `0155`'s rule on the whole passage); otherwise `no heading in the passage`. For a hit the plan also keeps the passage for a person to read: the position p of the hit's `raw_text` in the text (`text.find`), and `own_passage(text[:p + len(raw_text)])`; its first 800 and last 800 characters are the passage's head and tail (the whole passage when it is shorter than 1,600). For `no heading in the passage` with an old number, the last line of that passage containing the old number, stripped and cut at 160 characters, is kept as the old number's line, or None. For `recovered` votes with no active link, the plan asks the number tier what it would do: `_try_resolution_match` from `docket.analysis.vote_matcher` on the vote with the recovered number and the meeting's items (`id`, `item_number`, `title`, `COALESCE(description, '')`), and keeps the item id when it returns one and the same call with the number None returns nothing or another item. The plan writes nothing to the database.

Applying. `apply_recovery` writes the `recovered` numbers in one statement shaped like `apply_corrections` in `src/docket/services/vote_numbers.py`: `UPDATE votes v SET resolution_number = x.new FROM (VALUES ...) AS x(id, new) WHERE v.id = x.id AND v.resolution_number IS NULL AND v.source = 'minutes_text' AND v.minutes_reader IS NULL AND v.meeting_id IN (meetings of the slug)`, and returns the row count. It refuses a plan made for another slug. A second apply of the same plan returns 0. No link is written.

Create `scripts/recover_vote_numbers.py`, modelled on `scripts/correct_vote_resolution_numbers.py` (argparse, a `main(argv)` returning the exit status, a docstring that shows every line it prints). Subcommands `fetch`, `dry-run` and `apply`, each with `--city` (required), `--cache DIR` (required) and `--old-numbers FILE` (optional). `fetch` adds `--delay SECONDS` (default 2.0) and `--retry-skipped`; it prints one line per meeting, `<date> clip <clip> <cached|fetched|skipped: reason>`, and a last line `meetings=<n> fetched=<n> cached=<n> skipped=<n>`. `dry-run` adds `--out FILE` (the listing is also saved there) and `--passages FILE` (one JSON object per recovered or no-heading vote: `id`, `outcome`, `number`, `old`, `clip`, `meeting_date`, `passage_head`, `passage_tail`). It prints, in this order: `city=<slug> candidates=<n>` followed, when old numbers were given, by ` not in the old-numbers file=<n>` on the same line; `meetings=<n>`; `recovered=<n> (same as the old number=<n>, differs from the old number=<n>, no old number=<n>)`; `no heading in the passage=<n>`; `vote not found in the text=<n>`; `minutes not served=<n>`; `no minutes link=<n>`; `minutes not fetched=<n>`; `unlinked votes the number tier would newly link=<n>`; then one line per candidate in id order, `vote <id> <date> clip <clip>: <outcome>` with ` <number> (old <old>)` after `recovered`, ` (old <old>; its line: <line>)` or ` (old <old>; not in the passage)` after `no heading in the passage`, and ` (old <old>)` after the others, the old part left out when there is no old number, and ` -> would link item <id>` appended where the tier would newly link; and last `nothing written`. `apply` prints the same totals and lines and then `updated=<n>` in place of `nothing written`. An unknown city exits 2 with the service's message on stderr.

Change `plan_corrections` in `src/docket/services/vote_numbers.py`. The order of checks for each vote becomes: no tally in the stored text, counted `no_tally` and skipped, as now; then `new = own_number(raw_text)`; if the text holds exactly one tally and `new` is None, the vote is left alone and counted `window_cannot_tell_null` when it holds NULL and `window_cannot_tell_numbered` when it holds a number; otherwise as now (`unchanged`, `set_from_null`, `set_null_whole_passage`, `changed`). The count key `set_null_window_only` is removed. Rewrite the module's docstring paragraph about the window to say this. In `scripts/correct_vote_resolution_numbers.py` the fourth line of the listing becomes `set to NULL=<n> (whole passage read)` and a new line follows `no tally=<n>`: `own tally only and no heading in the stored text, left alone=<n> (holding NULL=<n>, holding a number=<n>)`; the docstring is brought into line.

Restate `tests/services/test_vote_numbers.py` for that rule. Its fixture seeds a vote `null_window` holding `970-25` whose text is a citation and one tally. Under the new rule, worked by hand from the fixture: `plan["changes"]` no longer lists `null_window` and holds four entries (`changed`, `changed_other`, `null_whole`, `from_null`); the counts are `votes_read` 9, `unchanged` 2, `changed` 2, `set_null_whole_passage` 1, `set_from_null` 1, `no_tally` 2, `window_cannot_tell_null` 0, `window_cannot_tell_numbered` 1, and the two link counts as before (1 and 2); the script prints `set to NULL=1 (whole passage read)` and `left alone=1 (holding NULL=0, holding a number=1)`. Read every other test of the file for an assertion that `null_window` becomes NULL after an apply, and restate it to assert the vote keeps `970-25`. Add `test_a_recovered_number_is_left_alone_by_the_correction`: a vote holding `1970-25` whose stored text is one tally with no heading is not in `changes`, and after `apply_corrections` it still holds `1970-25`.

Create `tests/services/test_vote_number_recovery.py` in the style of `tests/services/test_vote_numbers.py` (a city of the file's own, rows deleted afterwards, service names imported inside each test so the file collects before the module exists). The minutes texts are built in the test and written to a temporary cache directory; no test makes a network request. Build one minutes text T for clip `9001` from these pieces, in order: a first vote (`RESOLUTION NO. 1969-25`, a sentence, `Ayes: Alexander, Tate, Woods`, `Nays: None`); then `RESOLUTION NO. 1970-25` on its own line, a body of at least 1,700 characters of ordinary sentences on lines of ordinary length that includes `that Resolution No. 970-25, adopted by the Council on June 17, 2025, be amended`, and a tally with different names; then a body of at least 1,700 characters with no heading line and a third tally. The stored `raw_text` of each seeded vote is taken from `parse_minutes(T).votes[i].raw_text`, and the stored `external_id` is `9001-vote-<i+1>`, so the seed is what ingest would have stored; each is stored with `resolution_number` NULL. Before using them the fixture asserts its own premises: the second and third parsed votes' `raw_text` each hold one tally and give `own_number(...) is None`, and `parse_minutes(T).votes[1].resolution_number == "1970-25"` and `votes[2].resolution_number is None`. The tests, by name:

`test_a_heading_before_the_stored_window_is_recovered_from_the_minutes` (the second vote's outcome is `recovered`, number `1970-25`); `test_a_passage_with_no_heading_stays_null` (the third vote's outcome is `no heading in the passage`, and after an apply it holds NULL); `test_the_first_vote_is_not_a_candidate_when_its_window_shows_its_heading` (the first vote, stored NULL, has its heading in its window, so it is the correction's and not listed); `test_a_vote_is_found_by_its_excerpt_when_its_position_names_another` (store the second vote with `external_id` `9001-vote-3`; still `recovered 1970-25`); `test_an_excerpt_that_differs_only_in_whitespace_is_found` (stored text with a doubled space and `\r\n`); `test_a_vote_whose_excerpt_is_not_in_the_minutes_is_not_found` (stored text altered by one word; `vote not found in the text`, nothing written by apply); `test_minutes_not_fetched_skipped_and_without_a_link_are_told_apart` (three more meetings: no cache file, a skip file with `no PDF text from the city`, a skip file with `no minutes link`); `test_the_old_numbers_file_limits_the_candidates_and_supplies_the_old_number` (a listing file naming the second vote as `970-25 -> NULL` and not the third: one candidate, `not in the old-numbers file=1`, `differs from the old number=1`); `test_the_old_numbers_line_is_printed_for_a_vote_with_no_heading` (the third vote's body cites `Resolution No. 55-25` and the file gives `55-25` as its old number; the line holding it is printed); `test_plan_writes_nothing` (a checksum of `votes` before and after); `test_apply_is_one_statement_guarded_on_null` (count the statements as `test_apply_is_one_statement` in `tests/services/test_vote_numbers.py` does; a vote given a number by another hand after the plan was made keeps it); `test_second_apply_changes_nothing`; `test_apply_refuses_a_plan_made_for_another_city`; `test_a_reader_vote_and_a_video_vote_are_never_candidates`; `test_fetch_asks_only_for_what_is_missing` (the adapter is replaced through `monkeypatch` of `get_adapter` as the service module names it, by an object recording its calls; a cached clip and a skipped clip are not asked for, a missing one is, `--retry-skipped` asks the skipped one again, and the config the fake was built with has `delay >= 2.0` even when `--delay 0` is given); `test_fetch_resumed_part_way_asks_for_the_rest` (a first run whose fake raises on the second meeting leaves the first cached; the second run asks only for the second); `test_a_city_whose_adapter_reads_no_minutes_is_refused`; `test_the_number_tier_would_newly_link_is_printed` (an item of the meeting whose title holds `1970-25`, no link on the second vote: the line ends ` -> would link item <id>` and the count is 1); and the runbook's sequence as one test, `test_the_runbooks_lines_first_run_and_second_run`: with the rows seeded as above, `main(["dry-run", "--city", SLUG, "--cache", D, "--old-numbers", F, "--out", O, "--passages", P])` prints `recovered=1` and ends `nothing written`; `main(["apply", "--city", SLUG, "--cache", D, "--old-numbers", F])` ends `updated=1`; `scripts/correct_vote_resolution_numbers.py --city SLUG` then prints `changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0` and a `left alone=` line whose `holding a number=` is 1; and the apply again ends `updated=0`.

The fetch states no deadline and no size limit of its own; it inherits what `download_minutes_pdf` does, runs on the operator's laptop, and can be interrupted and resumed. So no socket-server test is called for; the delay floor is the only bound stated and `test_fetch_asks_only_for_what_is_missing` asserts it.

### M2. The link listing and the deactivation

Goal: the 68 links can be exported with everything a ruling needs, and a file of rulings can be turned into one statement. At the end `src/docket/services/vote_number_recovery.py` has two more functions, the script two more subcommands, and the test file more tests.

`list_links(slug, pairs, cache_dir, old_numbers)` returns, for each `(vote_id, item_id)` pair in the order given, a record with: the pair; the meeting's date and clip; whether a `vote_agenda_items` row exists for the pair and its `is_active`, `match_method`, `is_manual` and `association_type`; the old number (from the saved listing's `vote <id>  <old> -> <new>` line, which for this purpose is read for every vote and not only those set to NULL, so `read_old_numbers` also returns `all_numbers`, vote id to `(old, new)`); the number the vote holds now; the number `plan_recovery` would recover for it, when the vote is one of its candidates and the outcome is `recovered`; `found_again`, whether `_try_resolution_match` on the vote with the recovered number (or, with none, the number it holds) returns this item; `next_match`, what the worker's next daily matching would do with the vote if the link were inactive; the passage and where it came from; the item's `item_number`, `title` and the first 1,000 characters of its description; the ids of the vote's other active links' items; and the ids of the other minutes votes with an active link to this item.

`next_match` is computed as `_match_substantive` in `src/docket/analysis/vote_matcher.py` computes it, with that module's private functions imported: if `_classify_vote(vote)` is not `substantive` the value is the string `consent block` (the consent matcher links such a vote to every consent item and is not predicted here); otherwise the first result of `_try_resolution_match`, `_try_item_number_match`, `_try_structured_fact_match(vote, items, council_surnames=...)` and `_try_keyword_match`, in that order, on the vote as stored now (`id`, `resolution_number`, `match_context`, `raw_text`) and the meeting's items, with the council surnames read by the same statement `_match_substantive` uses (active members of the meeting's city seated on the meeting's date, last word of each name). The value is None, or the item's id, number and title with the method the tier returned, and a flag `same_item` when it is the link's own item.

The passage is, when the meeting's minutes are cached and the vote is found in them by M1's matching rule, the passage M1's plan keeps (source `minutes`), cut to its first 800 and last 800 characters; otherwise `own_passage(raw_text)` of the stored text, cut the same way, or the stored text's last 1,600 characters when that passage is empty (source `stored window`).

`deactivate_links(slug, pairs, apply=False)` takes pairs to deactivate. For each it reports one state: `no such link`; `not a first-writer minutes vote of <slug>, left alone`; `manual, left alone` (`is_manual` true); `not a resolution_number link, left alone`; `already inactive`; or `would deactivate`. With `apply` it runs one statement, `UPDATE vote_agenda_items vai SET is_active = FALSE, updated_at = NOW() FROM (VALUES ...) AS x(vote_id, item_id) WHERE vai.vote_id = x.vote_id AND vai.agenda_item_id = x.item_id AND vai.is_active AND vai.is_manual = FALSE AND vai.match_method = 'resolution_number' AND vai.vote_id IN (first-writer minutes votes of the slug's meetings)`, and returns the row count with the states. No row is deleted and no other column is written. With no pair it runs no statement.

The rulings file is Markdown with one list line per link, `- vote <id> item <id> | keep | <reason>` or `- vote <id> item <id> | deactivate | <reason>`. `read_rulings(path)` takes every line that begins `- vote `; such a line must match `^- vote (\d+) item (\d+) \| (keep|deactivate) \| (\S.*)$`, and a line that does not, or a pair given twice, raises `ValueError` naming the line number. Other lines are prose and ignored.

The script gains `links` and `deactivate`. `links --city --cache DIR --old-numbers FILE --out FILE` (all required) prints `links in the old-numbers file=<n>`, `still active=<n> inactive=<n> no such link=<n>`, `found again with the number held or recovered=<n>`, `next match: same item=<n> another item=<n> none=<n> consent block=<n>`, `passage from the minutes=<n> from the stored window=<n>`, then one numbered line per link in file order, `<k>. vote <id> item <id> <date> clip <clip>: old <old> now <now>[ recovered <n>]; <active|inactive|no such link>; found again <yes|no>; next match <none|consent block|item <id> by <method>[ (same item)]>`, and writes one JSON object per link to `--out` in the same order, each carrying its number `k` and every field of the record. It writes nothing to the database. `deactivate --city --rulings FILE` with optional `--expect FILE` (an old-numbers file) and `--apply` prints `rulings=<n> keep=<n> deactivate=<n>`; with `--expect`, `links in the old-numbers file with no ruling=<n>` and `rulings for a link the file does not name=<n>`; one line per deactivate ruling, `vote <id> item <id>: <state>`; `would deactivate=<n>`; and `nothing written`, or with `--apply` the statement runs and the last line is `deactivated=<n>`. A rulings file that does not parse exits 2 with the message on stderr and nothing is read from the database.

Tests added to `tests/services/test_vote_number_recovery.py`, on a second seeded meeting (clip `9002`, three agenda items: item A numbered `3` whose title cites `Resolution No. 1969-25`; item B numbered `7`, "A Resolution about paving Elm Street"; item C numbered `9`, "A Resolution about a sewer easement"). Vote X is stored with number NULL and `raw_text` `ITEM 7\na motion about paving Elm Street\nAyes: Alexander, Tate, Woods\nNays: None`, with an active `resolution_number` link to item A. Vote Y is stored with NULL and `raw_text` `ITEM 9\na motion about a sewer easement\nAyes: Alexander, Tate, Woods\nNays: None`, with an active `resolution_number` link to item C. Worked by hand from the matcher's code: for X the number tier returns nothing (no number held, none cited), the item-number tier reads `ITEM 7` and returns item B with method `item_number`; for Y it returns item C by `item_number`, the link's own item. Neither text holds a consent phrase (the session checks `CONSENT_BLOCK_PHRASES` in `src/docket/analysis/minutes_parser.py` and changes the wording if one does). The tests: `test_the_listing_says_what_the_next_match_would_be` (X: item B by `item_number`, not the same item; Y: item C, same item); `test_the_listing_reads_the_passage_from_the_minutes_when_cached_and_the_window_otherwise`; `test_a_link_found_again_with_the_recovered_number_is_marked` (a link from M1's second vote to an item whose title holds `1970-25`: `found again yes`); `test_the_listing_writes_nothing`; `test_rulings_that_do_not_parse_are_refused` (a malformed line, a duplicate pair); `test_deactivate_dry_run_reports_each_state_and_writes_nothing` (one link of each of the six states); `test_deactivate_is_one_statement_and_touches_only_the_ruled_links` (a checksum of every other `vote_agenda_items` row is unchanged; the statement count is 1); `test_deactivate_leaves_a_manual_link_and_another_methods_link`; `test_deactivate_does_not_reach_another_citys_link`; `test_the_matchers_next_run_after_a_deactivation` (deactivate X to A and Y to C with `--apply`, then call `docket.analysis.vote_matcher.match_votes_for_meeting(meeting_id)`, which is what the worker's daily task runs for the meeting: X now has an active link to item B with method `item_number` and its link to A is inactive; Y has no active link and its row for item C is still inactive; both are what the listing's `next match` said); `test_expect_counts_links_without_a_ruling`; and the runbook's sequence, `test_the_runbooks_deactivation_first_run_and_second_run`: `deactivate --city SLUG --rulings R --expect F` prints `links in the old-numbers file with no ruling=0`, `would deactivate=2` and `nothing written`; with `--apply` it ends `deactivated=2`; run again with `--apply` it prints `already inactive` for both and ends `deactivated=0`.

### The operator's read-only run, between M2 and M3

Not a milestone and not a session's inside the factory. After M2 is committed, the operator (or an interactive session at the operator's word) runs the lines under "Operator, before M3" in Concrete Steps from this worktree: they copy `vote-numbers.txt` from the main checkout, fetch the minutes from the city two seconds apart, and run the recovery's dry run and the link listing against production with the session set read-only. Everything they write lands in `data/minutes_cache/vote-numbers/` of this worktree, which `.gitignore` covers (`data/minutes_cache/`). `cycle-run` is therefore launched with a limit of two milestones first, and again after this run.

### M3. Read the run; rule on the first half

Precondition: these files exist in this worktree: `data/minutes_cache/vote-numbers/recovery-dry-run.txt`, `data/minutes_cache/vote-numbers/recovery-passages.jsonl`, `data/minutes_cache/vote-numbers/links.txt` and `data/minutes_cache/vote-numbers/links.jsonl`. If any is missing the session does not tick M3, makes no request to production or the city, writes under Surprises & Discoveries which file is missing, commits the plan, and stops.

Read `recovery-dry-run.txt`. Record in Surprises & Discoveries its totals lines exactly as printed, and beside them what the design assumed: 178 candidates; `not in the old-numbers file` any figure (it is the count of NULL one-tally votes outside the 178, wanted for the debt row); `minutes not fetched` 0. A candidate count other than 178 is recorded with the difference and is not a stop: votes ingested or changed since 2026-12-22 can move it.

Judge the matching rule on the votes that could have failed it. Let f be the candidates whose minutes were fetched (candidates less `minutes not served`, `no minutes link` and `minutes not fetched`). If `vote not found in the text` is more than a quarter of f, the excerpt comparison is not finding stored votes in today's extraction; the session records the share, adds a new unticked line to Progress after M5's for a looser match to be designed with the operator, records the split in the Decision Log, and goes on with the rulings. It does not loosen the rule itself.

Read ten recovered votes: the first ten objects of `recovery-passages.jsonl` whose outcome is `recovered`, in file order (fewer if there are fewer). They are not chosen by the rule for passing. For each, read the passage's head and tail and say whether a heading line carrying the stored number stands in the passage and whether the tail ends at a motion that such a resolution or ordinance would be put to. Record the ten ids and how many read right. One that reads wrong is a Surprise with the passage quoted, and the Decision Log says what the operator should not apply.

Rule on links 1 to 34 of `links.txt` (all of them if it holds fewer). For each, read its object in `links.jsonl`. The ruling, in this order. If `found again` is yes, `keep`, reason "the number tier makes it again with <number>". Otherwise read the passage against the item. `keep` when the passage is the motion on that item: it names the same parties, place, amount or subject as the item's title or description, or carries the item's own number (`ITEM <n>`), and say which words. `deactivate` when the passage is about a different matter from the item; say in a clause what the passage is about, and when the old number is the heading of the motion before, say so. When the passage came from the stored window, does not show its subject, and the minutes were not served, `keep` with the reason beginning `cannot tell:`. When the ruling is `deactivate`, the reason ends with what the next daily matching will do, from the record's `next match`: `; next match none`, `; next match the same item, stays hidden`, `; next match item <id> by <method>`, or `; next match consent block`. Where the next match is another item, read that item's title in the record and add `(reads right)` or `(reads wrong)`.

Create `docs/runbooks/birmingham-vote-number-links.md`: a paragraph saying what the file is (the rulings on the links the number tier would not make again after the correction of 2026-12-22, read from a read-only export of production of the date in the operator's record, by the rule above, which it restates in two sentences), then the list, one line per link in the form M2's `read_rulings` reads, in the listing's order. The passages themselves are not committed.

### M4. Rule on the rest; the file parses

Precondition as M3's. Rule on links 35 to the end of `links.txt` by the same rule and append them to `docs/runbooks/birmingham-vote-number-links.md`. If `links.txt` held 34 lines or fewer, there is nothing to append and the session says so. Then add to the file, above the list, the counts: rulings, kept, deactivated, kept as `cannot tell:`, deactivations whose next match is another item and how many of those read wrong. Run the deactivation's dry run on a throwaway database with the saved listing as `--expect` (Concrete Steps); on a database with none of the links every deactivate line reads `no such link`, which shows the file parses and covers every link, not that production agrees.

### M5. The documents

Precondition: M1 to M4 are ticked. Nothing here states as done a step the operator has not taken; the operator's steps after the merge are written as steps.

`docs/specs/votes.md`, section "Two sources", the paragraph that begins "`minutes_text` rows come from": replace the sentences from "Votes stored before this rule are corrected by the operator" through "what it left is `D242`" with present-tense statements of: what the correction does now (leaves alone a vote whose stored text holds one tally and no heading, and counts it apart; otherwise as before); the recovery (which votes, read from which document through which adapter method, how a stored vote is found in the minutes, the outcomes, the guard on NULL, that no link is written); what a recovered number does at the next daily matching; the link listing and the deactivation, and what the matcher does with a vote whose link is deactivated (the two observations in Surprises); and where the rulings are. Add the new test file to "Tests that pin this".

`docs/specs/operations.md`: in the paragraph that begins "Bringing Birmingham's stored record of 2024 to 2026 into agreement", add one sentence naming `scripts/recover_vote_numbers.py` and the new runbook; in the runbook index at the end, one line for `docs/runbooks/birmingham-vote-numbers.md` and one for `docs/runbooks/birmingham-vote-number-links.md`.

`docs/runbooks/birmingham-vote-numbers.md`, new: where every command is run (one machine, the WSL terminal, the main checkout on a clean `main` holding the merge, never on the worker), the `export DATABASE_URL=...` line of `docs/runbooks/birmingham-fix-the-record.md`, then the steps of "Operator, after the merge" in Validation and Acceptance, each with what it prints and what to stop on, a section "What a session ran" listing which lines were run against a throwaway database and what they printed, and a section "Record" holding the operator's read-only run before M3 (date, the totals M3 recorded) and empty places for the steps after the merge. Each line the runbook gives for telling whether a step worked is one that `test_the_runbooks_lines_first_run_and_second_run` or `test_the_runbooks_deactivation_first_run_and_second_run` runs with the same flags; the session checks each against those tests and names in the runbook's "What a session ran" any line no test runs.

`docs/runbooks/birmingham-fix-the-record.md`: append to step 7 one dated sentence (the script's `set to NULL` line and its new `left alone` line, and the new runbook). Change nothing under Record.

A decision record under `docs/decisions/`, in the form `docs/decisions/DECISION_FORMAT.md` gives, numbered with the lowest number above every one spent on `origin/main` and on any open pull request at that moment (`git fetch origin` and `gh pr list` first; debt row `D70` is why). It records the three rules of this plan's Decision Log that outlive it: the correction leaves alone what its window cannot rule on (superseding the one sentence of `0155` quoted in Context), a number is recovered only from the city's minutes and only where the vote is found by its excerpt, and a number link the tier would not make again is kept or deactivated by a written ruling. It states the cost named in the Decision Log.

`docs/DEBT.md`: rewrite row `D242` in place (same id) as the operator's steps after the merge, in order, with "the pull request of plan `birmingham-votes-carry-printed-numbers` merges" as its trigger, and what will be left afterwards as far as the read-only run showed: the counts of `no heading in the passage`, `vote not found in the text` and `minutes not served`, the lines that hold an old number in a form the heading rule does not read (how many, with two examples), the count of NULL one-tally votes outside the 178, and the rulings' counts. Add the dated sentence to `D247` named in Context. Add a dated sentence to `D26` only if M3 or M4 recorded a deactivation whose next match reads wrong, naming the votes.

Write Outcomes & Retrospective for the milestones. Do not move this file and do not write the closing retrospective.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-votes-carry-printed-numbers`, with that checkout's `venv/`.

Every milestone session starts and ends with:

    ./tools/verify

and expects exit status 0 and one summary line per check, each passing. A second run in the same checkout while one is running is refused with exit 3; wait and run again.

A by-hand run of test files (the form was run by the author on the two existing files; see Surprises & Discoveries). `<s>` is `m1` in M1 and `m2` in M2:

    URL=$(tools/test-db --suffix <s>)
    DATABASE_URL=$URL venv/bin/python -m pytest tests/services/test_vote_number_recovery.py tests/services/test_vote_numbers.py -q -p no:cacheprovider -rfE > /tmp/claude-votes-<s>.txt 2>&1; echo rc=$?
    tail -3 /tmp/claude-votes-<s>.txt
    tools/test-db --drop --suffix <s>

The whole output is kept in the file so that a failure's name can be read; the totals are its last line. If `/tmp` is not writable in the session, any scratch path outside the repository serves.

M1 and M2, the scripts against the throwaway database (which holds Birmingham and no vote), `URL` as above. These were composed at authoring and not run, because `scripts/recover_vote_numbers.py` does not exist yet (running it printed `can't open file` and exit 2):

    mkdir -p /tmp/claude-votes-cache
    DATABASE_URL=$URL venv/bin/python scripts/recover_vote_numbers.py dry-run --city birmingham --cache /tmp/claude-votes-cache; echo rc=$?
    DATABASE_URL=$URL venv/bin/python scripts/recover_vote_numbers.py fetch --city birmingham --cache /tmp/claude-votes-cache; echo rc=$?
    DATABASE_URL=$URL venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham; echo rc=$?

Expected: the first prints `city=birmingham candidates=0`, the totals as zeros, `nothing written` and `rc=0`; the second `meetings=0 fetched=0 cached=0 skipped=0` and `rc=0`, having made no request; the third, which the author ran on `origin/main` and saw print the old fourth line, now prints `set to NULL=0 (whole passage read)` and `own tally only and no heading in the stored text, left alone=0 (holding NULL=0, holding a number=0)`.

Operator, before M3 (after M2 is committed; read-only on production, polite to the city; composed at authoring and not run). The `railway variables` line is the one `docs/runbooks/birmingham-fix-the-record.md` gives and was used on 2026-12-22:

    cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-votes-carry-printed-numbers
    mkdir -p data/minutes_cache/vote-numbers
    cp /home/thinkdarrell/docket-pub/data/archived_agendas/kept-run-files/vote-numbers.txt data/minutes_cache/vote-numbers/
    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export PGOPTIONS='-c default_transaction_read_only=on'
    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --out data/minutes_cache/vote-numbers/correction-now.txt
    venv/bin/python scripts/recover_vote_numbers.py fetch --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --delay 2.0
    venv/bin/python scripts/recover_vote_numbers.py dry-run --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --out data/minutes_cache/vote-numbers/recovery-dry-run.txt --passages data/minutes_cache/vote-numbers/recovery-passages.jsonl
    venv/bin/python scripts/recover_vote_numbers.py links --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --out data/minutes_cache/vote-numbers/links.jsonl > data/minutes_cache/vote-numbers/links.txt

The fetch makes at most one request per meeting, two seconds apart, at most 246 requests if every vote and link were in its own meeting; how many meetings there are is not known until it runs, and its last line says. Two cross-checks in SQL, whose syntax the author ran on a throwaway database (both returned zeros there). The first should give, as `one_tally`, the correction's `holding NULL` figure in `correction-now.txt`; the second shows how the city's minutes-vote links stand by method:

    psql "$DATABASE_URL" -c "SELECT count(*) AS null_numbered, count(*) FILTER (WHERE (SELECT count(*) FROM regexp_matches(v.raw_text, '\mAyes?:', 'gi')) = 1) AS one_tally, count(DISTINCT v.meeting_id) FILTER (WHERE (SELECT count(*) FROM regexp_matches(v.raw_text, '\mAyes?:', 'gi')) = 1) AS meetings_of_one_tally FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL AND v.resolution_number IS NULL;"
    psql "$DATABASE_URL" -c "SELECT vai.match_method, vai.is_active, vai.is_manual, count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;"

`one_tally` counts NULL votes with one tally whether or not their window shows a heading, so it can exceed the correction's figure by the votes the correction would set from NULL (0 on 2026-12-22's second listing). The design assumes `one_tally` is at least 178. The operator pastes what each of the seven commands printed last (the totals) into the pull request or hands them to the session that records them; M3 reads the files.

M4, the rulings file against a throwaway database:

    URL=$(tools/test-db --suffix m4)
    DATABASE_URL=$URL venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt; echo rc=$?
    tools/test-db --drop --suffix m4

## Validation and Acceptance

### M1

Run before the service exists and after the tests are written, the by-hand test command prints `rc=1`, with every test of `tests/services/test_vote_number_recovery.py` failing or erroring and `test_a_recovered_number_is_left_alone_by_the_correction` among the failures of `tests/services/test_vote_numbers.py`; the session records the totals line. Run after the code, it prints `rc=0` and no failure; the session records the totals line and the `--collect-only` count of each file (the existing file collected 15 at authoring; it collects at least 16 afterwards, and the new file at least the 19 tests M1 names). The three script lines of Concrete Steps print what is stated there. `grep -rn "set_null_window_only" src scripts tests` prints nothing. `./tools/verify` exits 0.

### M2

The by-hand test command prints `rc=0`; the new file collects at least 12 more tests than M1 left it, and `test_the_matchers_next_run_after_a_deactivation` is among those passing. On the throwaway database, `scripts/recover_vote_numbers.py links --city birmingham --cache <dir> --old-numbers <a file holding one link line for ids that do not exist> --out <file>` exits 0 and prints `links in the old-numbers file=1` and `no such link=1`. `git diff --stat origin/main -- src/docket/analysis/vote_matcher.py` prints nothing. `./tools/verify` exits 0.

### M3

`docs/runbooks/birmingham-vote-number-links.md` exists and holds one ruling line for each of the first 34 lines of `links.txt` (or all, if fewer), in order; `venv/bin/python -c "from pathlib import Path; from docket.services.vote_number_recovery import read_rulings; print(len(read_rulings(Path('docs/runbooks/birmingham-vote-number-links.md'))))"` prints that count. Surprises & Discoveries holds the dry run's totals lines as printed, the share of `vote not found in the text` over the fetched candidates with the verdict on the one-quarter rule, and the ten ids read with how many read right. `./tools/verify` exits 0.

### M4

The M4 command of Concrete Steps prints `rc=0`, `rulings=<N>` with N the first number of `links.txt`'s line `links in the old-numbers file=<N>`, `links in the old-numbers file with no ruling=0`, `rulings for a link the file does not name=0`, and `nothing written`. The counts paragraph of the rulings file agrees with `keep=` and `deactivate=` on that output. `./tools/verify` exits 0.

### M5

`ls docs/runbooks/birmingham-vote-numbers.md` prints the path; the decision record exists under the number the rule gives and `ls docs/decisions | sort | uniq -d` prints nothing; `grep -n "recover_vote_numbers" docs/specs/votes.md docs/specs/operations.md` prints a line from each; the row `D242` of `docs/DEBT.md` names "merges" in its trigger and lists the operator's steps in the order below; the runbook's "What a session ran" names the two runbook-sequence tests of M1 and M2 as what stands behind its check lines; Outcomes & Retrospective is written. `./tools/verify` exits 0.

### Operator, after the merge

None of these is a session's inside the factory, and none is in a Progress line. From the main checkout on a clean `main` holding the merge, in the WSL terminal, with `DATABASE_URL` set as in `docs/runbooks/birmingham-fix-the-record.md`, never on the worker. No deploy is needed for them: the worker runs none of the changed code.

1. Copy the cache from the worktree so the city is not asked twice (`cp -r --update=none .claude/worktrees/birmingham-votes-carry-printed-numbers/data/minutes_cache/vote-numbers data/minutes_cache/`), then the `fetch` line again; expect every meeting `cached`.
2. The recovery's `dry-run` line again, now with a connection that may write but without `apply`; compare its totals with the read-only run's. Read the `-> would link item` lines: each is a vote the worker will file under that item at its next daily matching once the number is stored.
3. `venv/bin/python scripts/recover_vote_numbers.py apply --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers`; its last line is `updated=<n>`, n the `recovered` figure. A second run ends `updated=0`.
4. `venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham`; expect `changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0`, and on the `left alone` line `holding a number=` at least n. This is the check that the correction and the recovery agree on production.
5. `venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt`; read every line; stop if a line reads `no such link` or `manual, left alone` and find out why. Then the same with `--apply`; its last line is `deactivated=<n>`. A second run ends `deactivated=0`.
6. The next day, after the worker's daily matching: the `links` line again into a new file; for each deactivated link, `inactive`, and whether the vote took the next match the ruling named.
7. Record what each step printed under Record in `docs/runbooks/birmingham-vote-numbers.md`, and delete row `D242` or rewrite it to what is left.

## Idempotence and Recovery

Every command without its writing flag writes nothing to the database, and tests assert it by checksum. `fetch` writes only under the cache directory and can be stopped and run again; it never asks twice for a meeting it has cached or recorded as skipped unless `--retry-skipped` is given. `apply` writes only votes that still hold NULL, so a second run changes nothing and a vote another hand numbered in between is left alone; its undo is one statement setting `resolution_number = NULL` for the ids on the `recovered` lines of the saved dry run. `deactivate --apply` writes only links that are still active, not manual and still made by the number method; its undo is one statement setting `is_active = TRUE` for the pairs it listed as `would deactivate`, valid until the matcher has given such a vote another link. Both writes are one statement over at most a few hundred rows (decision `0026`: bulk changes on the 1 GB production volume are one targeted statement, never a loop of per-row writes).

Tests own their rows: each seeds under a city of its own slug and deletes it afterwards. Databases built with `tools/test-db --suffix <s>` are dropped by the session that built them. The directory `data/minutes_cache/vote-numbers/` is git-ignored and is never committed; `git status --short` prints nothing about it.

If a milestone will not fit its session, the session splits it in place in Progress (completed and remaining), records the split in the Decision Log, and stops, as `plans/PLANS.md` requires.

## Artifacts and Notes

The correction's listing today, from the throwaway database, as the author ran it at `origin/main` commit `50fbe1a`:

    city=birmingham votes read=0
    unchanged=0
    changed=0
    set to NULL=0 (whole passage read=0, own tally only=0)
    set from NULL=0
    no tally=0
    active resolution_number links of a changed vote=0 (found again=0, not found again=0)
    nothing written

and after M1, for the same database:

    city=birmingham votes read=0
    unchanged=0
    changed=0
    set to NULL=0 (whole passage read)
    set from NULL=0
    no tally=0
    own tally only and no heading in the stored text, left alone=0 (holding NULL=0, holding a number=0)
    active resolution_number links of a changed vote=0 (found again=0, not found again=0)
    nothing written

Production's step 7 on 2026-12-22, from `docs/runbooks/birmingham-fix-the-record.md` (reported there, not observed by the author): `votes read=10246 unchanged=9101 changed=280`, set to NULL 852 (whole passage 674, own tally only 178), set from NULL 13, 172 links of changed votes, 104 found again and 68 not; applied `updated=1145`; second listing `unchanged=10246`.

A rulings line, as M3 and M4 write them (the ids are invented):

    - vote 4321 item 9876 | deactivate | the passage is a motion to approve the minutes of March 3; the old number 512-15 is the heading of the motion before; next match none
    - vote 4400 item 9901 | keep | the passage authorizes the agreement with the same contractor and amount as the item

## Interfaces and Dependencies

No new library. `pdfplumber` and `requests` are reached only through existing code (`GranicusAdapter.fetch_minutes_text`, `extract_text_from_pdf`).

In `src/docket/services/vote_number_recovery.py`, at the end of M1:

    MIN_DELAY = 2.0

    def read_old_numbers(path: Path) -> dict:
        """{"numbers": {vote_id: old} for lines whose new number is NULL,
            "all_numbers": {vote_id: (old, new)} for every vote line (None for NULL),
            "links": [(vote_id, item_id), ...] in file order}"""

    def fetch_minutes(slug: str, cache_dir: Path, old: dict | None = None, *,
                      delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]:
        """One {"clip", "meeting_date", "status": "cached"|"fetched"|"skipped", "reason"} per meeting."""

    def plan_recovery(slug: str, cache_dir: Path, old: dict | None = None) -> dict:
        """{"slug", "votes": [{"id", "meeting_date", "clip", "outcome", "number", "old",
            "old_line", "would_link_item", "passage_head", "passage_tail"}, ...] in id order,
            "counts": {...}}; writes nothing."""

    def apply_recovery(slug: str, plan: dict) -> int:
        """One UPDATE guarded on NULL; the row count."""

and at the end of M2:

    def list_links(slug: str, pairs: list[tuple[int, int]], cache_dir: Path, old: dict) -> list[dict]

    def read_rulings(path: Path) -> list[dict]:
        """[{"vote_id", "item_id", "ruling": "keep"|"deactivate", "reason"}, ...]; ValueError on a bad line."""

    def deactivate_links(slug: str, pairs: list[tuple[int, int]], *, apply: bool = False) -> dict:
        """{"states": [{"vote_id", "item_id", "state"}, ...], "deactivated": int}"""

The outcome strings are exactly `recovered`, `no heading in the passage`, `vote not found in the text`, `minutes not served`, `no minutes link` and `minutes not fetched`. The cache holds `minutes-<clip>.txt` (the text as the adapter returned it, UTF-8) and `minutes-<clip>.skip` (one line: `no minutes link` or `no PDF text from the city`).

Imports the new module makes: `docket.adapters.get_adapter`; `docket.models.protocol.RawMeeting`; `docket.analysis.minutes_parser.parse_minutes`; `docket.analysis.vote_resolution_extractor` (`own_number`, `own_passage`, `tally_count`); `docket.analysis.vote_matcher` (`_classify_vote`, `_try_resolution_match`, `_try_item_number_match`, `_try_structured_fact_match`, `_try_keyword_match`); `docket.db` (`db`). Services may import adapters and analysis; nothing under those may import the service (`ARCHITECTURE.md`, dependency rules).

`scripts/recover_vote_numbers.py` exposes `main(argv: list[str] | None = None) -> int` and the subcommands `fetch`, `dry-run`, `apply`, `links` and `deactivate` with the flags and printed lines Plan of Work gives; the runbook quotes those lines, so they are a contract.

Identifiers this plan does not spend: the decision record's number and any new debt id are taken by the rule in M5 at the moment of writing, never from a figure in this file.

## Revision note

2026-12-23, authored by the `cycle-plan` authoring session (Claude) from the operator's goal and a scope brief. Deliberately left out, as the brief settled: the 674 votes set to NULL with their whole passage read (the rule already saw their passage); any widening of decision `0155`'s heading forms, or keeping a cited number; rematching stored votes wholesale or finding a new item for a vote whose link is deactivated (the matcher's later runs are described, not changed); a manual link-correction screen (`D26`); widening the stored `raw_text` window or re-ingesting minutes votes of 2008 to 2026; showing a Birmingham vote's number on any page; Mobile's and other cities' votes; meetings whose minutes are HTML or Word (clips 1844, 1855, 1859, 1883) and the untaken `Appendix to the Minutes of` count (`D237` (c)), which hold no stored minutes vote; `D241`, `D239`, `D248` and issue #216 (item text); issue #162 and `D28` (votes counted twice across sources). Also left out by the author: reading `minutes_texts`, a provenance column for a vote's number, any edit to `src/docket/analysis/vote_matcher.py`, and the NULL one-tally votes outside the 178, which are counted for the debt row and not read. Not read at authoring, and measured by the operator's run before M3: production, the city's site, and `vote-numbers.txt` in the main checkout.

2026-12-23, later the same day, before any milestone: the branch was moved onto `origin/main` at `e589ce3`, because plan `removal-check-is-a-committed-tool` had merged since authoring. One Decision Log entry was added saying so, naming `tools/removal-check` as the way a milestone shows its tests pin a rule, and recording the baseline run (`all 7 checks passed in 196s`). No milestone, acceptance clause or Progress entry was changed.

2026-12-24, before any milestone: the branch was moved onto `origin/main` at `54716a7` after pull requests 224 and 225 merged. A Decision Log entry records the move, the new baseline run (`all 7 checks passed in 106s`) and verify's budget of 480 s. No milestone, acceptance clause or Progress entry was changed.

2026-12-24, later the same day and before any milestone: the branch was moved onto `origin/main` at `1e20315` after pull requests 226, 227 and 230 (documents only) merged. A Decision Log entry records the move and the new baseline run (`all 7 checks passed in 104s`). No milestone, acceptance clause or Progress entry was changed.

2026-12-24, later again and before any milestone: the branch was moved onto `origin/main` at `05d779e` after pull request 231 (row `D253` deleted) merged. A Decision Log entry records the move and the new baseline run (`all 7 checks passed in 104s`). No milestone, acceptance clause or Progress entry was changed.
