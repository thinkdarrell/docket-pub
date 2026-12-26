# Birmingham minutes votes end at their own tally, and the stored merged votes are re-read from the city's minutes

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows, for every Birmingham City Council meeting, how each member voted on each motion, read from the city's minutes PDF. The reader of those minutes (`src/docket/analysis/minutes_parser.py`) has a fault, recorded as row `D254` of `docs/DEBT.md`: when the clerk does not print a tally as an `Ayes:` line followed by a `Nays:` line, the reader's pattern runs on until it meets the `Nays:` line of a later vote, and stores two or more votes as one. The stored vote then holds a tally that is no vote's, with words of the minutes (`RESOLUTION`, `The`, `President`) stored as members who voted yes. The operator's read-only checks on production of 2026-12-25 (reported in the goal, not seen by the author) give vote 8573 with `yeas = 3063`, vote 7580 with 17 yes rows where the minutes print no ayes and nine nays, and four such rows that are consent-agenda votes linked to 53, 72, 57 and 28 agenda items.

A second fault of the same reader was measured when this plan was revised on 2026-12-25, after the operator's review of it, and is paid here too. Where the clerk prints a `Nays:` label alone on its line, the reader skips the line end and takes the next line for the nays, so the clerk's sentence "The vote was then announced by the City Clerk, whereupon the Presiding Officer declared" is stored as five no votes (`The`, `City`, `Clerk`, `Presiding`, `Officer`), and a vote of seven ayes and no nays is stored and shown as 7 to 5. In the 157 saved minutes 24 of 2,345 stored votes are of this kind; on production 86 votes in 61 meetings hold more nays in their count than they hold nay rows while their yeas agree, 8 of them with as many nays as ayes or more and 3 stored as `failed` (Context, "Figures and who saw them").

After this work three things can be observed.

First, a check that fails today and passes afterwards. `parse_minutes` on minutes text where a tally is printed in one of the faulty forms gives one vote for each printed tally, each ending at its own tally, and no stored name is a word that stands between two tallies. The author ran today's reader on texts in each form and it gave, for a vote of nine ayes, 36 ayes and the number of the next vote (the transcript is in Artifacts and Notes); the same texts are M1's tests.

Second, an operator command, `scripts/reread_minutes_votes.py`, that is a dry run unless given its apply word. It finds the Birmingham meetings whose stored votes are not what their own stored text prints, asks the city for those meetings' minutes through the adapter (one request at a time, at least two seconds apart, kept in a cache, never on the worker), and prints for each meeting every stored vote against the votes the minutes print: unchanged, tally corrected, count corrected, text corrected, left alone, or new, with what becomes of each vote's number and each link to an agenda item. With `apply` it writes each meeting in at most five statements, and a second run prints `nothing to do`. A stored vote that is still a vote of the minutes keeps its row id.

Third, the runbook and the debt register say the order: the re-read runs before the unrun operator steps of row `D242` (the correction and recovery of vote numbers), whose expected figures are then read afresh by the operator.

The plan also covers two cases the goal names. A roll call that is not ayes and nays (vote 4195: an appointment decided by members naming one of three candidates) stores no vote and no tally, and the motion printed beside it is read as its own vote. The meeting of 2019-10-22 (Granicus clip 1219), whose minutes link serves the minutes of 2019-01-22, is refused by the re-read, listed, and its wrong-day votes can be removed by a separate dry-run-first step.

## Progress

- [x] (2026-12-26 03:48Z) M1. The minutes reader gives one vote for each printed tally, in the order the minutes print them: a tally never runs past another `Ayes:` label, and the reading as it was is kept as a function for finding stored rows.
- [x] (2026-12-26 04:03Z) M2. A command lists the stored Birmingham minutes votes whose tally is not the one their own stored text prints, and compares the old reading with the new on saved minutes texts without a database; neither writes.
- [x] (2026-12-26 04:40Z) M3. The command fetches the minutes of the named or detected meetings into the cache and its dry run prints each stored vote against the votes the minutes print, with each vote's number; nothing is written.
- [x] (2026-12-26 05:49Z) M4. The dry run says which links of a corrected vote are kept and which are hidden, and `apply` writes a meeting in at most five statements, keeps every stored vote's id, and prints `nothing to do` on a second run.
- [ ] M5. A meeting whose stored votes are word for word another meeting's is refused until the operator names which one holds the wrong minutes, that meeting's votes can be removed by a dry-run-first step, and the correction of stored numbers honours the written rulings that hold a vote's number back.
- [ ] M6. The operator's read-only run is read: its totals are recorded, every vote the dry run would change or add is read against its passage, and each vote whose number must be held back has a written ruling.
- [ ] M7. The votes spec, the operations spec, a decision record, the runbooks, the architecture map and the debt register say what is now true, and the operator's steps after the merge are one debt row in order.

## Surprises & Discoveries

As authored on 2026-12-25, nothing has been executed. The author's own observations while researching are recorded here because later sessions lean on them.

- Observation (authoring, 2026-12-25): today's reader merges votes in each of the three printed forms, and in a fourth where the `Ayes:` line has no `Nays:` of its own.
  Evidence: the transcript under "What today's reader gives" in Artifacts and Notes, run in this worktree with `venv/bin/python` and no database.

- Observation (authoring, 2026-12-25): the rule this plan prescribes was written out as a prototype and run on the same texts; it gave one vote for each tally with the tallies the texts print. With the prototype standing in for `_parse_votes`, the five test files `tests/unit/test_minutes_parser.py`, `tests/unit/test_vote_resolution_extractor.py`, `tests/unit/test_vote_matcher.py`, `tests/services/test_vote_number_recovery.py` and `tests/services/test_vote_numbers.py` printed `1 failed, 216 passed, 1 warning` (without it, `217 passed, 1 warning`), the one failure being `test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally`, which asserts the merged reading. The whole `tests` tree, run serially on one database with the prototype, printed `8 failed, 6313 passed, 3 skipped, 13 deselected, 4 xfailed`; the seven other failures are in `tests/services/test_golden_summaries.py`, `tests/services/test_item_merge.py` and `tests/web/test_city_briefing.py`, and those three files run alone printed `152 passed` both with and without the prototype, so they are an effect of the author's serial run on one database and not of the rule.
  Evidence: run on a database built by `tools/test-db --suffix author`, since dropped. The prototype lived in the ignored directory `data/minutes_cache/proto/` and was deleted; its text is in Artifacts and Notes.

- Observation (authoring, 2026-12-25): a vote the old reader stored through its second, bare pattern because an earlier merged block had swallowed its preamble gets a different stored window under the new rule: its tally and names are the same, and its `raw_text` and `match_context` begin about 25 characters earlier (at the preamble phrase and not at `Ayes:`). The plan calls such a row `text corrected`.
  Evidence: the mapping run in Artifacts and Notes, where the second vote of forms A, B and C reads `9-0 -> 9-0` with a different text.

- Observation (authoring, 2026-12-25): the saved minutes texts the scope brief measured on are not in this worktree (`ls data` printed `No such file or directory`), and the author was told to open no other directory. The brief's figures on them are reported, not reproduced: see Context, "Figures and who saw them".

The observations below are the reviser's (Claude, in an interactive session at the operator's word, 2026-12-25), made while researching the operator's review of this plan. Each was run from the worktree of the last plan, `.claude/worktrees/birmingham-votes-carry-printed-numbers`, whose ignored directory `data/minutes_cache/vote-numbers/` holds the 157 saved minutes, and those that read production ran with `PGOPTIONS='-c default_transaction_read_only=on'` (`show transaction_read_only` printed `on`). The scripts are committed with this revision under `scripts/spikes/minutes_reread/`. Nothing was written to production and no request went to the city.

- Observation (revision, 2026-12-25): the reader takes the line after an empty `Nays:` line for the nays. `nays_lines.py` over the 157 saved minutes, with the prototype as first authored: `votes=2348`, `nays label blank on its line=27`, of which `next line None=3` and `next line OTHER=24`; of the 24, 21 read the clerk's sentence as five or six nays (`The`, `City`, `Clerk`, `Presiding`, `Officer`, with `Deputy` in two), one read a page header (`SEP 3 2019 46`, nays `SEP`), and one read `Abstained: Abbott` as the nay `Abbott` (clip 598). Today's reader does the same, since its `Nays?:\s*` also crosses the line end: clip 1142 line 2158 is `Nays:` alone, followed by the clerk's sentence.
  Evidence: `scripts/spikes/minutes_reread/nays_lines.py data/minutes_cache/vote-numbers`. No vote had its nays wrapped onto a second line (`nays line ends with comma=4`, each followed by the clerk's sentence; `line after nays line is only names=1`, and that line is `Abstained Abbott`, printed without its colon). No text ends with a line end (`ends_with_newline=0`), and none ends on a `Nays:` line.

- Observation (revision, 2026-12-25): the revised tally rule (Interfaces and Dependencies), compared with today's reading over the same 157 texts by `compare_readings.py`, printed `first reading=2345`, `fixed rule=2348`, `names same=2315`, `names differ=30`, of which `merged (several tallies)=6` and `of one tally, names differ=24`, all 24 `its Nays label stood alone and the next line was prose`; `added=3`; no `no longer read` and no `OTHER`. So the revised rule changes the six merged blocks and the 24 votes of an empty `Nays:` line, and nothing else, in these texts. Examples it printed: clip 1142 `7-5-0 -> 7-0-0`, clip 383 `6-6-0 -> 6-0-0`, clip 598 `8-1-0 -> 8-0-1`.
  Evidence: `scripts/spikes/minutes_reread/compare_readings.py data/minutes_cache/vote-numbers`. It compares names, not stored texts.

- Observation (revision, 2026-12-25): production's stored text is today's reading of the saved minutes, and production's member rows are not. `stored_against_reading.py` over the 157 meetings printed `stored votes=2345`, no `NOT FOUND by text`, no `counts differ`, `member rows equal (all positions)=1706`, `differ only in absent rows=551`, `stored voting rows are a subset (parse has extra names)=88`. The 551 are votes for which today's reader gives an absent member named `None` (the roll call's `Absent: None`) that production does not hold; the 88 are votes whose count includes a word production holds no row for (`City` 25, `Clerk` 25, `Officer` 21, `Presiding` 21, `The` 21, `William` 12, `MAR` 9, `SEP` 7 and others). On production, `member_votes` of Birmingham's first-writer minutes votes hold 72,765 `yea`, 3,737 `nay`, 933 `abstain` and 3,314 `absent` rows, of which 50, 5, 0 and 12 have no `council_member_id`; the 9,934 votes created on 2026-05-01 hold no such row at all, and the votes created since hold 67.
  Evidence: `scripts/spikes/minutes_reread/stored_against_reading.py data/minutes_cache/vote-numbers`, and two statements over `member_votes` grouped by `position` and by `votes.created_at::date`. A comparison of member rows would call 639 of these 2,345 votes changed.

- Observation (revision, 2026-12-25): a vote's stored context stands twice in its stored text for 197 of 10,246 votes, and in every one of the 197 the vote's own tally follows the later occurrence, which ends at character 1,498 or 1,499; the earlier one (for example at 596) is the same sentence of an earlier vote inside the 1,500-character window. No vote has an occurrence that ends past character 1,505, no `raw_text` or `match_context` is NULL or empty, and every `external_id` has the form `<clip>-vote-<n>`. `votes` has no unique constraint on `external_id`, and no column `updated_at` or `is_likely_consent`.
  Evidence: `scripts/spikes/minutes_reread/stored_context_and_twins.py`, and `pg_constraint` and `pg_indexes` for `votes`.

- Observation (revision, 2026-12-25): nine pairs of Birmingham meetings hold votes that are word for word each other's, not one. With each clip's date and number of votes, and the votes shared: 953 (2016-04-19, 21) and 952 (2016-04-12, 21), 21; 454 (2010-03-30, 18) and 453 (2010-03-23, 18), 18; 1329 (2020-07-21, 15) and 1253 (2020-01-21, 15), 14; 794 and 795 (both 2014-09-23, 12 each), 12; 605 (2012-09-11, 10) and 600 (2012-08-14, 10), 10; 1219 (2019-10-22, 5) and 1152 (2019-01-22, 5), 5; 1231 and 1233 (both 2019-11-19, 5 each), 5; 1286 and 1287 (both 2020-04-07, 4 each), 4; 576 (2012-03-20, 3) and 511 (2011-03-22, 3), 3. The shortest shared text is 1,763 characters, and no pair shares fewer than 3 votes. Three pairs are two clips of one day; six are meetings of different days, of which this plan names only clip 1219.
  Evidence: the same script.

- Observation (revision, 2026-12-25): the statements of Concrete Steps, run read-only on production, printed `10246|147|3063` for the first; for the second `3688|1219|2019-10-22|182|0|0|passed|223-109|1`, `4055|1152|2019-01-22|182|0|0|passed|223-109|1`, `4195|1133|2018-10-09|110|0|0|passed|2236-18|1`, `7580|688|2013-10-08|71|0|3|passed|1954-13|1` and `8573|575|2012-03-13|3063|0|0|passed|12-33|1`; and for the third `86|61|8|3`. Of the 4,120 `split_vote` and `contested` badges on production, 164 `split_vote` (147 items) and 17 `contested` (14 items) are on items with an active link to a vote whose count of yeas or nays is not its number of such rows.
  Evidence: the statements as Concrete Steps gives them, and the fourth statement there.

- Observation (revision, 2026-12-25): the matcher links a consent vote to every item of the meeting with `is_consent = TRUE`, whatever the vote's text names (`_match_consent_block` in `src/docket/analysis/vote_matcher.py`, lines 296 to 392); the text decides only whether a link is labelled `consent_named` or `consent_implicit`.
  Evidence: read from the code.

- Observation (revision, 2026-12-25): the revised rule and today's reader on the built texts, old and new, are under "What the revised rule gives" in Artifacts and Notes.
  Evidence: `scripts/spikes/minutes_reread/forms.py`, run with no argument.

The observations below are the M1 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC), each from a command the session ran in this worktree.

- Observation (M1, 2026-12-26): the starting state. `./tools/verify`, run at commit `7874507` before any edit, exited 0 and ended `verify: 107s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 107s.`
  Evidence: the run's own last two lines.

- Observation (M1, 2026-12-26): the before state, with the twenty new tests and the restated recovery test written and `src/` untouched. The first command of Concrete Steps (with `--suffix m1` and the session's scratch directory) printed `rc=1` and `18 failed, 93 passed, 1 warning in 7.47s`. The eighteen are seventeen of the twenty new functions of `tests/unit/test_minutes_parser.py` and `test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally` of `tests/services/test_vote_number_recovery.py`; the three new functions that passed are the three pins Validation names. This is the state of the commit that holds the tests failing.
  Evidence: the `FAILED` lines of that run, eighteen of them, none an `ERROR`.

- Observation (M1, 2026-12-26): the after state, with `_parse_votes` rewritten to the tally rule and `votes_as_first_read` added. The same command printed `rc=0` and `111 passed, 1 warning in 5.79s`. `tests/unit/test_minutes_parser.py` collects 29 (`29 tests collected`). The five files the author's prototype run named (`tests/unit/test_minutes_parser.py`, `tests/unit/test_vote_resolution_extractor.py`, `tests/unit/test_vote_matcher.py`, `tests/services/test_vote_number_recovery.py`, `tests/services/test_vote_numbers.py`) printed `rc=0` and `237 passed, 1 warning in 9.65s`, which is the author's 217 and the twenty new functions; that run was made after the assertions named in the next entry were added. No test outside the restated one had to change.
  Evidence: the last line of each run, on a database built by `tools/test-db --suffix m1` and dropped after.

- Observation (M1, 2026-12-26): the module reads every built text as the revised prototype does. `PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/forms.py`, whose `old` line is `parse_minutes` (now the tally rule) and whose `new` line is the prototype it carries, printed the same reading on both lines for each of its 16 forms (the session piped it through a comparison of the two lines: `16 forms; 16 read the same by the module and the prototype`). The saved minutes of the last plan are in another worktree, which a milestone session may not open, so the module was not run over the 157 texts; the operator's `texts` run before M6 is where that is seen.
  Evidence: the comparison's one line.

- Observation (M1, 2026-12-26): two of the committed research scripts read the parser as it stood at commit `7874507`. `scripts/spikes/minutes_reread/compare_readings.py` names `mp._VOTE_BLOCK_RE` and `mp._AYES_NAYS_RE` (line 52), which M1 renames as the plan says, so it no longer runs as committed; `forms.py` and `nays_lines.py` call `parse_minutes` for their "today's reader" line, which is now the tally rule. They are dated research and were not edited; to run one as the reviser did, check out `7874507`. M2's `texts` subcommand is the kept form of `compare_readings.py`.
  Evidence: `grep -n "_VOTE_BLOCK_RE\|_AYES_NAYS_RE" -r scripts src tests` printed that one line of the spike and nothing else outside the parser's renamed patterns.

- Observation (M1, 2026-12-26): the removal check, on a clean tree. `tools/removal-check tests/removals/birmingham-votes-end-at-their-own-tally/m1.json` exited 0. Its first line: `removal-check: commit 4ec2a996ad7a tree clean | removals tests/removals/birmingham-votes-end-at-their-own-tally/m1.json sha256 cde9c009a980 | 23 removals | 1 test sets | timeout 300s`. Its baseline: `removal-check: baseline 1 ok: 29 passed (tests/unit/test_minutes_parser.py)`. Its last line: `removal-check: 23 tried: 23 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.` The 23 are twenty clauses of the tally rule (no tally past another `Ayes:` label; the repeated label and its three conditions; a label inside a tally already read; the nays on the label's own line; the next line looked at only after an empty `Nays:` line, and taken only when `None` or names, each alone; the `Abstain` line on its own line; each of the three lines allowed to end the text; no vote without an aye or a nay; `failed` by count; the block's start at the preamble, and only a preamble directly before the label; the number cut at the vote's own label) and three of the first reading (its number cut at the match's end, the bare pattern's skip, `read_by`). No removal survived, so the file holds no `survives` reason. Removals 008 (`the next line is looked at only when the Nays line is empty`) and 014 and 015 (the line after an empty `Nays:` line, and an `Abstain` line, may end the text) fail only on the assertions added after the commit that holds the tests failing (Decision Log); the other twenty fail on assertions that commit, `17ba24f`, already held.
  Evidence: the tool's output, one `failed` line for each of 001 to 023, each naming a function of `tests/unit/test_minutes_parser.py`.

- Observation (M1, 2026-12-26): the closing state. `./tools/verify`, run at commit `4ec2a99` on a clean tree (`git status --short` printed nothing), exited 0 and ended `verify: 108s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 108s.` The commits after `4ec2a99` in this milestone change the plan file only, so `4ec2a99` is the commit a passing run was made on, for the rule of `skills/plan-execute/SKILL.md` that lets the next session read its starting run from the plan.
  Evidence: the run's last two lines.

The observations below are the M2 session's (Claude, a `cycle-run` milestone session, 2026-12-25 UTC by the session's clock), each from a command the session ran in this worktree.

- Observation (M2, 2026-12-25): the before state, with the eight tests of `tests/services/test_minutes_reread.py` written and neither `src/docket/services/minutes_reread.py` nor `scripts/reread_minutes_votes.py` in the tree. `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE` printed `rc=1` and `8 failed, 1 warning in 0.40s`: eight `FAILED` lines, no `ERROR`, seven for `No module named 'docket.services.minutes_reread'` (one of them as `cannot import name 'minutes_reread'`) and one for `No module named 'scripts.reread_minutes_votes'`. This is the state of the commit that holds the tests failing.
  Evidence: the run's `FAILED` lines and its last line.

- Observation (M2, 2026-12-26): the three M2 entries written with the commit that holds the tests failing (`371c68a`) are dated 2026-12-25; `date -u` printed `2026-12-26 03:55Z` when that commit was made. The date in them is the session's mistake, left as written.
  Evidence: the command's line.

- Observation (M2, 2026-12-26): the after state, with `src/docket/services/minutes_reread.py` (`detect`, `compare_texts`) and `scripts/reread_minutes_votes.py` (`detect`, `texts`) written. The same command printed `rc=0` and `8 passed, 1 warning in 1.09s` on the first run of the code, with the tests as `371c68a` holds them; after the assertions named in the Decision Log were added it printed `rc=0` and `8 passed, 1 warning in 1.19s`. The totals Validation gives for a cache of forms A, D, G and H are what the service gave: `texts=4 first reading=8 tally rule=9`, `same=3 tally differs=3 text only=2 no longer read=0 added=1`, and the three lines after them `=1`, `=0` and `=0`; the test asserts them as `compare_texts` returns them and as the script prints them. `venv/bin/python scripts/reread_minutes_votes.py detect` printed `reread_minutes_votes.py detect: error: the following arguments are required: --city` and exited 2.
  Evidence: the last line of each run, on a database built by `tools/test-db --suffix m2` and dropped after; the script's own line and `exit=2`.

- Observation (M2, 2026-12-26): the check line of `texts` counts more than the reviser measured. `other block-pattern votes of one tally read differently` is, as the Plan of Work words it, every vote of one tally the block pattern read that is not `same` and not of the empty-`Nays:` kind, so it counts a vote whose names are equal and whose stored text alone differs. The reviser's `compare_readings.py` compared names and not texts (its entry above says so), and found none whose names differ otherwise in the 157 saved texts; whether any differs in text only was not measured. Two printed forms would do it, both built in the test file: an empty `Abstained:` line before a line `None` (the first reading's block ends after `None`, the rule's at the `Abstained:` line; form Q, `text only` and counted by the check line), and by the same reasoning, not built, an empty `Nays:` line before a line that holds no name-shaped word (a page number, a line in small letters). A check line above 0 in the operator's `texts.txt` may therefore be a vote whose counts are right and whose text moved, which M3 calls `text corrected`; M6's paragraph stops on any figure above 0, and the session that reads the run should look at which kind the counted votes are before it calls the rule's promise broken. The session changed nothing in M6's wording.
  Evidence: `test_texts_counts_each_kind_and_the_check_line`, the rows of clips `6` (form Q) and `9` (form T), each `other_block` 1.

- Observation (M2, 2026-12-26): the removal check, on a clean tree. `tools/removal-check tests/removals/birmingham-votes-end-at-their-own-tally/m2.json` exited 0. Its first line: `removal-check: commit 76d34aa5e2b2 tree clean | removals tests/removals/birmingham-votes-end-at-their-own-tally/m2.json sha256 f5cc0e5b3181 | 46 removals | 1 test sets | timeout 300s`. Its baseline: `removal-check: baseline 1 ok: 8 passed (tests/services/test_minutes_reread.py)`. Its last line: `removal-check: 46 tried: 45 failed a test, 1 survived (1 accepted), 0 timed out, 0 refused. As the file expects.` The 46 are 21 clauses of `detect` (which votes it reads, the order, the three ways a vote is `cannot tell`, the anchor's four clauses, the own label and the vote at it, the two ways no vote is read there, each of the three counts compared alone, the two totals), 20 of `compare_texts` (the four fields of `same`, `no longer read`, the four clauses of the empty-`Nays:` count, the four of the check line, `added`, the two of the last totals line, the order of the clips, a clip that is no number, which files are read, a cache that is no directory) and 5 of the script (which texts have a line, `--out`, exit 2, the words of a vote with no `Nays:` line of its own). Removals 014 (a text with no label after its context), 025 (`same`: the text is equal), 027 (the empty-`Nays:` count takes only a vote of one tally), 028 (only a vote whose names differ), 029 (its ayes are the rule's) and 039 (a clip that is no number) fail only on the assertions added after `371c68a` (Decision Log); the others fail on assertions that commit already held.
  Evidence: the tool's output, one line for each of 001 to 046, each `failed` line naming a function of `tests/services/test_minutes_reread.py`.

- Observation (M2, 2026-12-26): one removal survives and is accepted in the file with its reason: 012, `CONTEXT_END_LIMIT = PRE_VOTE_WINDOW + 5` read as `PRE_VOTE_WINDOW`. Nothing can tell the five characters from their absence in a row stored as ingest stores it: the stored text is the window stripped of white space and the context is the window's first part stripped, so stripping can only bring the context's end forward and the vote's own context ends at or before character 1,500 (the reviser saw 1,498 or 1,499 on production). The five are the plan's allowance and are kept as the plan words them; removal 011 (the limit 300 characters short) fails, so the limit itself is pinned.
  Evidence: the tool's line `removal-check: 012 survived: the five characters past the window's length [src/docket/services/minutes_reread.py] 8 tests passed; accepted: ...`.

- Observation (M2, 2026-12-26): the closing state. `./tools/verify`, run at commit `76d34aa` on a clean tree (`git status --short` printed nothing), exited 0 and ended `verify: 107s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 107s.` The commit after `76d34aa` in this milestone changes the plan file only, so `76d34aa` is the commit a passing run was made on, for the rule of `skills/plan-execute/SKILL.md` that lets the next session read its starting run from the plan.
  Evidence: the run's last two lines.

- Observation (M2, 2026-12-26): which removals the tests of `371c68a` left free was run, after the entry above named them from reading. With `tests/services/test_minutes_reread.py` as `371c68a` holds it written over the working file (and restored after with `git checkout`; `git status --short` then printed nothing), the same `tools/removal-check` line exited 1 and ended `removal-check: 46 tried: 39 failed a test, 7 survived (1 accepted), 0 timed out, 0 refused. NOT as the file expects: 014, 025, 027, 028, 029, 039.` Those six are the ones the entry above names, and the seventh is 012.
  Evidence: the tool's last line; its first line read `commit b37352bb2cbc tree dirty (1 paths)`, the one path being the test file.

The observations below are the M3 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC), each from a command the session ran in this worktree.

- Observation (M3, 2026-12-26): the before state, with the fifteen new tests of `tests/services/test_minutes_reread.py` written and nothing under `src/` or `scripts/` changed. `DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python -m pytest tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE` printed `rc=1` and `15 failed, 8 passed, 1 warning in 2.00s`: fifteen `FAILED` lines, the fifteen new functions, and no `ERROR`; the eight of M2 pass. This is the state of the commit that holds the tests failing.
  Evidence: the run's `FAILED` lines and its last line.

- Observation (M3, 2026-12-26): the first run of the code, with the tests as the failing commit `c272de3` holds them: `rc=1` and `3 failed, 20 passed, 1 warning in 2.78s`. All three were faults of the tests and none of the code. Two asserted as their own premise that the second vote of form A has one stored text under the first reading and another under the rule (`test_plan_calls_a_row_whose_window_moved_text_corrected`, `test_plan_leaves_alone_a_row_not_found_and_a_row_with_no_nays_of_its_own`); in a built text shorter than a window the two are the same text, because both windows begin at the start of the text, and only the context differs. The third expected `not_stored` 0 for a meeting the test itself had seeded with one of its minutes' two votes. The two were given form A after 1,700 characters of other text (`LONG_A`), as minutes are, and the third the count 1; `test_plan_calls_a_swallowed_tally_stored_nowhere_a_new_vote` was moved to form G after the same text (`LONG_G`), so that one test of a merged block reads a meeting in which no two votes share a stored text.
  Evidence: the three `AssertionError` lines of the run: two on the premise `first.raw_text != new.raw_text`, one `{'not_stored': 1} != {'not_stored': 0}`.

- Observation (M3, 2026-12-26): what the short built texts show about the pairing. In a text shorter than 1,500 characters before a vote's block, a merged row, the row the bare pattern stored and the rule's last vote all hold one stored text (the whole text), so the first step pairs none of them (two rows, one vote of the rule) and the second step pairs both with the first reading's votes in order; the kinds come out as in a long text. A stored row whose text is the rule's vote's and whose context alone differs (a vote within the first 1,500 characters of its minutes, read by the bare pattern) is `unchanged` by the first step and its context is not rewritten. Minutes begin with more than 1,500 characters of heading and roll call, so no stored vote is expected to be so; nothing was changed for it.
  Evidence: the premise assertions above, and `test_plan_pairs_a_merged_row_with_its_first_tally_and_keeps_its_id`, which passes on the short form.

- Observation (M3, 2026-12-26): the after state, with `fetch_meeting_texts` moved out of `fetch_minutes`, `raw_votes_from_parse` moved out of `fetch_votes`, `fetch`, `plan_reread` and `planned_writes` added to `src/docket/services/minutes_reread.py`, and `fetch` and `dry-run` added to the script. `tests/services/test_minutes_reread.py` alone printed `23 passed, 1 warning in 2.64s`; `tests/services/test_vote_number_recovery.py` alone printed `82 passed, 1 warning in 5.90s`; those two with `tests/unit/test_granicus_adapter.py`, `tests/unit/test_minutes_parser.py`, `tests/integration/test_ingest_minutes_stage.py` and `tests/integration/test_member_vote_resolution.py` (the files that call `fetch_votes`) printed `rc=0` and `261 passed, 1 warning in 37.00s`. No test outside the re-read's file was changed. `venv/bin/python scripts/reread_minutes_votes.py dry-run --city x` printed `error: the following arguments are required: --cache` and exited 2.
  Evidence: the last line of each run, on a database built by `tools/test-db --suffix m3` and dropped after.

- Observation (M3, 2026-12-26): the removal check, on a clean tree. `tools/removal-check tests/removals/birmingham-votes-end-at-their-own-tally/m3.json` exited 0. Its first line: `removal-check: commit e0d0a8d40ae6 tree clean | removals tests/removals/birmingham-votes-end-at-their-own-tally/m3.json sha256 cfe2407b7218 | 80 removals | 1 test sets | timeout 300s`. Its baseline: `removal-check: baseline 1 ok: 23 passed (tests/services/test_minutes_reread.py)`. Its last line: `removal-check: 80 tried: 80 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.` The 80 are 58 clauses of the service and 22 of the script: which meetings are read (a named clip is the city's, an unknown clip refused, date order named and detected, only the detected with none named, the delay and `retry_skipped` passed on); which stored rows (minutes votes, first-writer, the order of their numbers); the pairing (white space collapsed, as many rows as votes, the three counts each alone, a count-corrected row of the first step written, a vote another row holds, the two bounds of `more than one label`, count corrected before text corrected, a row not found last and its meeting not written, the order of the minutes); `new` and `not stored` (the two ends of the stored block, only a tally-corrected row's block, the stored vote before); what is written (the text, the context, no member rows for a text-corrected vote, no number for a count-corrected or text-corrected one, a new vote's number); the number (the cut at the vote's own label, withheld, one distinct heading, none told from several, the five totals); member rows (only a resolved name, on the meeting's day, an absent member kept apart, a name once); the states and counts; `planned_writes`; and the script's lines and flags. No removal survived, so the file holds no `survives` reason. The moved code (`fetch_meeting_texts`, `raw_votes_from_parse`) is not in the file: it is the recovery's and the adapter's, moved and not changed, and their own tests (82 and the adapter's) pass on it.
  Evidence: the tool's output, one `failed` line for each of 001 to 080, each naming a function of `tests/services/test_minutes_reread.py`.

- Observation (M3, 2026-12-26): which removals the tests left free before the session added to them was run, not read. With `tests/services/test_minutes_reread.py` as commit `a1aed98` holds it (the fifteen tests as first passing: those of `c272de3` with the three corrected premises and `LONG_G`) written over the working file, and restored after with `git checkout` (`git status --short` then printed nothing), the same line exited 1 and ended `removal-check: 80 tried: 68 failed a test, 12 survived (0 accepted), 0 timed out, 0 refused. NOT as the file expects: 003, 004, 009, 010, 011, 015, 037, 048, 049, 057, 079, 080.` Those twelve are: date order of the named and of the detected meetings; only minutes votes and only first-writer votes among the stored rows; the stored rows' order; the ayes compared; the passage cut at the vote's own label; an absent member kept apart; a name named once; a vote left alone not among the writes; no passage for a vote outside any stored block; and a passage for a vote left alone. Each fails on an assertion commit `e0d0a8d` added (Decision Log); the other 68 fail on assertions `a1aed98` already held.
  Evidence: the tool's last line; its first line read `commit e0d0a8d40ae6 tree dirty (1 paths)`, the one path being the test file.

- Observation (M3, 2026-12-26): form M (a repeated `Ayes:` label alone on its line before `Nays: None`) stored by the first reading reads `unchanged`, not `tally corrected`: the first reading and the rule end its block at the same line, so the stored text is the rule's vote's text and the first step pairs it, counts equal. Its stored number, which the first reading gave as NULL (Artifacts and Notes, form M: `old: 9-0-0 passed None`), is therefore not read again by the re-read, although the rule reads `1953-13` for it. This follows the pairing as Interfaces words it (a row whose text is a vote's of the rule is that vote, and only a `tally corrected` vote's number is written). How many stored votes are so was not measured; the correction of row `D242` reads each stored vote's number from its stored text and is where such a number would be set. The session changed nothing for it; M7's debt row for the operator's steps is the place to say it.
  Evidence: the session's first try at pinning the cut at the vote's own label with form M, worked from the two readings (`votes_as_first_read(FORM_M)[0]` and `parse_minutes(FORM_M).votes[0]` have one `block_end`); form C, where the first reading's block runs on, was used in its place and reads `tally corrected` (`test_plan_number_is_the_one_heading_and_null_for_several`).

- Observation (M3, 2026-12-26): the entry above was written from reasoning about the two readings of form M, and was then run, after the commit that ticks M3. With form M built from the plan's constants, the two readings printed `block_end 396 396 text equal True numbers None 1953-13 counts 9 9`: one block end, one stored text, the first reading's number NULL and the rule's `1953-13`, nine ayes each. The entry stands as written.
  Evidence: the line a `venv/bin/python` run of `votes_as_first_read(FORM_M)[0]` and `parse_minutes(FORM_M).votes[0]` printed, with no database.

- Observation (M3, 2026-12-26): the closing state. `./tools/verify`, run at commit `e0d0a8d` on a clean tree (`git status --short` printed nothing before and after), exited 0 and ended `verify: 107s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 107s.` The commit after `e0d0a8d` in this milestone changes the plan file only, so `e0d0a8d` is the commit a passing run was made on, for the rule of `skills/plan-execute/SKILL.md` that lets the next session read its starting run from the plan.
  Evidence: the run's last two lines.

The observations below are the M4 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC), each from a command the session ran in this worktree.

- Observation (M4, 2026-12-26): the before state, with the thirteen new tests of `tests/services/test_minutes_reread.py` written and nothing under `src/` or `scripts/` changed. `DATABASE_URL=$(tools/test-db --suffix m4) venv/bin/python -m pytest tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE` printed `rc=1` and `13 failed, 23 passed, 1 warning in 4.47s`: thirteen `FAILED` lines, the thirteen new functions, and no `ERROR`; the 23 of M2 and M3 pass. This is the state of the commit that holds the tests failing.
  Evidence: the run's `FAILED` lines and its last line.

- Observation (M4, 2026-12-26): the first run of the code, with the thirteen tests as the failing commit `8eedf24` holds them and the four link totals added to the M3 tests' `_counts` helper: `rc=1` and `8 failed, 28 passed, 1 warning in 5.65s`. Twelve of the thirteen new tests passed. The one that did not, `test_apply_writes_at_most_five_statements_a_meeting`, was a fault of the test: it cut each recorded statement at its first ` (` to compare its head, which cuts the UPDATE after `FROM` and leaves the DELETE whole; the five statements were the five expected, and the assertion now compares each statement's beginning. The other seven are M3's tests whose premise is M3's listing, which this milestone lengthens as the plan says it would: `test_plan_pairs_a_merged_row_with_its_first_tally_and_keeps_its_id`, `test_plan_leaves_an_ordinary_meeting_unchanged`, `test_plan_leaves_alone_a_row_not_found_and_a_row_with_no_nays_of_its_own`, `test_plan_number_is_the_one_heading_and_null_for_several`, `test_plan_holds_back_a_withheld_vote`, `test_plan_lists_a_vote_outside_any_stored_block_and_does_not_plan_it` and `test_dry_run_prints_the_listing_and_writes_nothing`. Each failed on the listing alone: the head is one line longer (`links of tally-corrected votes: ...`), the line of a tally-corrected vote ends `; links kept 0, to deactivate 0; next match none` in a meeting with no agenda item, the line of a new vote ends `; next match none`, and a passage holds `links` and `next_match`. Their expectations were restated to that and nothing else in them was changed.
  Evidence: the eight `FAILED` lines and the `AssertionError` of each, for example `At index 0 diff: 'links of tally-corrected votes: kept=0 to deactivate=0 manual=0 inactive=0' != '2013-10-08 clip 7201: minutes read'`.

- Observation (M4, 2026-12-26): the after state, with the links and `apply_reread` in `src/docket/services/minutes_reread.py` and `apply` in the script. `tests/services/test_minutes_reread.py` alone printed `rc=0` and `36 passed, 1 warning in 5.61s`; `tests/services/test_vote_number_recovery.py`, `tests/services/test_vote_numbers.py`, `tests/unit/test_minutes_parser.py` and `tests/unit/test_vote_matcher.py` together printed `168 passed, 1 warning in 9.12s`. `venv/bin/python scripts/reread_minutes_votes.py apply --city x --cache y` printed `error: the following arguments are required: --save` and exited 2. Nothing under `src/docket/analysis/` was edited: the service asks the matcher's tiers through `_next_match` of the recovery.
  Evidence: the last line of each run, on a database built by `tools/test-db --suffix m4`.

- Observation (M4, 2026-12-26): the removal check, on a clean tree. `tools/removal-check tests/removals/birmingham-votes-end-at-their-own-tally/m4.json` exited 0. Its first line: `removal-check: commit 62aaf91d4252 tree clean | removals tests/removals/birmingham-votes-end-at-their-own-tally/m4.json sha256 730b6d48ec52 | 108 removals | 1 test sets | timeout 300s`. Its baseline: `removal-check: baseline 1 ok: 36 passed (tests/services/test_minutes_reread.py)`. Its last line: `removal-check: 108 tried: 108 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.` The 108 are 83 clauses of the service and 25 of the script. Of the service: which votes' links are looked at, the order of a vote's links, what the tiers are asked with (the meeting's own items, the council's surnames and each of the three conditions on them, the number and the text the vote will hold), each verdict (manual, manual whether active or not, inactive, the consent links and each of their two kinds, the item the tiers name and only it), when a next match is given (no active link left, an active manual link counted, a link to deactivate and an inactive link not counted) and what it is (none, consent block, stays hidden and only for the item itself), the four link totals; the save (never written over, each of the three tables, saved at all, saved before the first write, no file with nothing to write); which meetings and votes are written (the plan's city, a meeting with a vote not found, a vote left alone, a meeting with nothing to write); the first statement (the text the plan read, the meeting, the source, the first writer, which columns each kind takes, each column, what `corrected` counts); the member rows (deleted, only a recounted row's, a count-corrected row's, not those of a row the first statement left); the new votes (only when the swallowing row was changed, numbered above the highest, of any source, of the meeting, of ids that begin with the clip, in the order of the minutes, the source, the number, the count, the row reported); the member rows written, each with its member; the links hidden (only those to deactivate, not those of a row left, only while active, only while not manual, `updated_at`, the count); and the totals of the write. Of the script: the links line of the head, the links of a vote's line and each part of it, the next match and its place before the names not on the roster, the two keys of a passage, and `apply` (the rulings, the clips, the listing, `rows saved to` and once, each inserted vote, each meeting's line, `nothing to do`, the totals, exit 1 and the file named, `--out`, `--save` required). No removal survived, so the file holds no `survives` reason.
  Evidence: the tool's output, one `failed` line for each of 001 to 108, each naming a function of `tests/services/test_minutes_reread.py`.

- Observation (M4, 2026-12-26): which removals the tests left free before the session added to them was run, not read. With `tests/services/test_minutes_reread.py` as commit `54aaa84` holds it (the thirteen tests as first passing, with the seven restated M3 listings) written over the working file, and restored after with `git checkout` (`git status --short` then printed nothing), the same line exited 1 and ended `removal-check: 108 tried: 89 failed a test, 19 survived (0 accepted), 0 timed out, 0 refused. NOT as the file expects: 004, 005, 006, 007, 039, 040, 043, 044, 045, 046, 064, 065, 077, 078, 080, 081, 087, 096, 099.` Those nineteen are: the council's surnames and the three conditions on them; a meeting with a stored vote not found not written, and a vote left alone not written; the first statement's meeting, source and first-writer conditions, and a text-corrected row's counts not written; the highest number taken from the meeting's votes and from ids that begin with the clip; a link hidden only while active and only while not manual, and the count of links hidden; a meeting in which no row was changed not counted as written; a link made by no method; `apply` reading the rulings; and `rows saved to` printed once. Each fails on an assertion commit `62aaf91` added (Decision Log); the other 89 fail on assertions `54aaa84` already held. Two of the nineteen were writes the first tests would have let through on production rows: with removal 039 `apply` writes a meeting the dry run lists as not written, and with 040 it writes a vote the dry run leaves alone.
  Evidence: the tool's last line; its first line read `commit 62aaf91d4252 tree dirty (1 paths)`, the one path being the test file.

- Observation (M4, 2026-12-26): what the built meetings show of the matcher, for the reader of the operator's run. In a meeting whose one item is titled `Remarks of Councilmember Tyson`, a corrected vote whose text names Councilmember Tyson has the next match `text_similarity` while Tyson is on the council that day and `structured_fact` when he is not: a member's name is no proper noun to the structured-fact tier, and the title's words answer in its place. A next match by `text_similarity` on a title of a few common words is therefore to be expected in the dry run and is the matcher's own behaviour, which this plan does not change (row `D26` is where a wrong one goes). The session saw this on built texts only.
  Evidence: `test_plan_links_of_a_corrected_substantive_vote`, the four states of the council member.

- Observation (M4, 2026-12-26): the closing state. `./tools/verify`, run at commit `62aaf91` on a clean tree (`git status --short` printed nothing before and after), exited 0 and ended `verify: 107s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 107s.` The commit after `62aaf91` in this milestone changes the plan file only, so `62aaf91` is the commit a passing run was made on, for the rule of `skills/plan-execute/SKILL.md` that lets the next session read its starting run from the plan.
  Evidence: the run's last two lines.

- Observation (M4, 2026-12-26): a correction to the entry above on the nineteen removals, written after the commit that ticks M4. Its last sentence says that with removal 040 `apply` "writes a vote the dry run leaves alone". The session did not see that, and the code says otherwise: removal 040 puts a vote left alone among the corrected rows, whose counts as read are None, and the write would then stop on an error before its first statement for that meeting, not write the row. What the run shows is only that no test of `54aaa84` applied a plan holding a vote left alone in a meeting to be written. The sentence about removal 039 (a meeting the dry run lists as not written would be written) stands as the removal is worded; that too was read from the code and not seen as a write.
  Evidence: `_write_meeting` in `src/docket/services/minutes_reread.py` unpacks `vote["read"]` for every corrected row; the tool's `survived` lines for 039 and 040.

The observations below are the M5 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC), each from a command the session ran in this worktree.

- Observation (M5, 2026-12-26): the before state, with the ten new tests of `tests/services/test_minutes_reread.py` and the three of `tests/services/test_vote_numbers.py` written and nothing under `src/` or `scripts/` changed. `DATABASE_URL=$(tools/test-db --suffix m5) venv/bin/python -m pytest tests/services/test_minutes_reread.py tests/services/test_vote_numbers.py -q -p no:cacheprovider -rfE` printed `rc=1` and `13 failed, 59 passed, 1 warning in 9.27s`: thirteen `FAILED` lines, the thirteen new functions, and no `ERROR`; the 36 of M2 to M4 and the 23 of the correction pass. This is the state of the commit that holds the tests failing.
  Evidence: the run's `FAILED` lines and its last line.

- Observation (M5, 2026-12-26): the first run of the code, with the thirteen tests as the failing commit `6cd25e4` holds them and the two new totals added to the M3 tests' `_counts` helper: `rc=1` and `11 failed, 61 passed, 1 warning in 13.14s`. Eleven of the thirteen new tests passed. The two that did not were faults of the tests: `test_a_meeting_that_shares_its_minutes_is_refused_until_one_is_named` and `test_remove_refuses_a_meeting_whose_votes_are_not_all_another_meetings` each stored two votes of one meeting as read from a video, which the unique index `idx_votes_ocr_unique` (meeting, video timestamp, source) refuses (`duplicate key value violates unique constraint "idx_votes_ocr_unique"`); each now stores one. The other nine are tests of M3 and M4 whose premise this milestone changes, as it says it would. Seven seeded two or more meetings of different days from one built text: `test_plan_number_is_the_one_heading_and_null_for_several`, `test_plan_holds_back_a_withheld_vote`, `test_minutes_not_fetched_and_skipped_are_listed`, `test_plan_links_of_a_corrected_substantive_vote`, `test_plan_links_of_a_corrected_consent_vote_keep_consent_links`, `test_plan_keeps_manual_and_inactive_links` and `test_apply_leaves_a_row_changed_since_the_plan_was_read`. Such meetings hold each other's votes word for word, and the plan now reads neither (the run showed, for one, `'shares its minutes with clip 7272 (2013-10-02), 2 of 2 votes word for word and clip 7273 ...' != 'no minutes link'`, and for the others `StopIteration` looking for a vote of a meeting that was not read). `test_dry_run_prints_the_listing_and_writes_nothing` did both that and asserted the listing's second line, and `test_apply_saves_the_rows_first_refuses_a_save_file_that_exists_and_prints_each_inserted_id` asserted that line alone, which is now `minutes read=... no minutes link=<n> shares its minutes=<n> named as not its minutes=<n>`. Each seeded meeting but the first of a text was given a last line of its own (`_own(text, clip)`, which appends `Minute book entry <clip>.`), the second line was restated, and nothing else in the nine was changed.
  Evidence: the eleven `FAILED` lines and the `E` lines of the run.

- Observation (M5, 2026-12-26): the after state, with the shared-minutes refusal, `not_its_minutes`, `plan_removal` and `apply_removal` in `src/docket/services/minutes_reread.py`, `--not-its-minutes` and `remove` in the script, and `withheld` in `plan_corrections` with `--withhold` on `scripts/correct_vote_resolution_numbers.py`. `tests/services/test_minutes_reread.py` and `tests/services/test_vote_numbers.py` together printed `rc=0` and `72 passed, 1 warning in 10.93s` (46 and 26); those two with `tests/services/test_vote_number_recovery.py`, `tests/unit/test_minutes_parser.py` and `tests/unit/test_vote_matcher.py` printed `rc=0` and `217 passed, 1 warning in 18.70s`. `venv/bin/python scripts/reread_minutes_votes.py remove --city x --clip 1 --apply` printed `error: remove --apply wants --save FILE` and exited 2. No test of the correction that existed before this milestone was changed: the 23 pass as they were.
  Evidence: the last line of each run, on a database built by `tools/test-db --suffix m5`.

- Observation (M5, 2026-12-26): a rulings file that does not exist is not an exit 2. `venv/bin/python scripts/correct_vote_resolution_numbers.py --city x --withhold /nonexistent-file` ended in a traceback, `FileNotFoundError: [Errno 2] No such file or directory: '/nonexistent-file'`, before the database was read; the re-read's `dry-run --withhold` and the recovery's script do the same, since each catches the `ValueError` of a file that does not parse and nothing else. The plan asks exit 2 for a file that does not parse, which is tested; the session left the missing file as the other two commands have it.
  Evidence: the command's last line.

## Decision Log

- Decision: the tally rule. A tally begins at an `Ayes:` label and its ayes run to the next `Nays:` label; an `Ayes:` label with another `Ayes:` label before its `Nays:` yields no vote, except that one repeated label standing directly before the `Nays:` label on its line, after text that is only names, belongs to the same tally. The nays are read as before (white space skipped, then to the end of that line), and so is an `Abstain` line. Votes are returned in the order of the text.
  Rationale: every faulty form the brief found and the one D254 names is a match that ran past a later vote's `Ayes:`; forbidding that is the smallest rule that ends each vote at its own tally, and it leaves a vote the old block pattern read with one tally in its block exactly as it was (names, text, number), so the re-read's changes are the merged rows and the votes they swallowed and nothing else. Reading only names into the ayes, or guarding a prose line after an empty `Nays:`, would change votes outside D254 that nobody has counted.
  Date/Author: 2026-12-25, the author (Claude), from the operator's goal.
  Superseded in part on 2026-12-25 by "the tally rule, revised" below: the nays and the `Abstain` line are no longer read with white space skipped across a line end, and the votes that changes have been counted.

- Decision: the reading as it was before this plan stays in the code as `votes_as_first_read` in `src/docket/analysis/minutes_parser.py`, called by nothing in ingest.
  Rationale: a stored merged row can be found in the minutes only by the words the old reading stored for it, and the proven way to find a stored row is to compare its `raw_text` with a parse of the minutes (the recovery found 178 of 178 that way on 2026-12-25). It also lets a test seed a row as production holds it, and gives the database-free comparison of M2.
  Date/Author: 2026-12-25, the author.

- Decision: a stored vote that is still a vote of the minutes keeps its row id and is corrected in place; it is found by its words (its stored text equals a parsed vote's) and then by where its own tally stands in the minutes, never by the position its `external_id` names alone. Only votes the old reader never stored are inserted.
  Rationale: the two committed rulings files (`docs/runbooks/birmingham-vote-numbers-withheld.md`, `docs/runbooks/birmingham-vote-number-links.md`) and the runbook of `D242` name votes by id. Place cannot be used: the old reader listed votes read by its block pattern before votes read by its bare pattern, so `<clip>-vote-<n>` is not document order, and the positions move once the rule changes (decision `0132` records the same reasoning for Mobile).
  Date/Author: 2026-12-25, the author, the scope brief's default.
  Superseded in part on 2026-12-25 by "what is inserted, and the guard" below: only a vote swallowed inside a stored merged block is inserted.

- Decision: the re-read writes a vote's number only on a vote whose tally it corrects or that it inserts, and by the rule of decision `0159`: the one distinct heading number of the vote's own passage in the minutes, NULL where the passage holds none or several, and NULL for a vote a written ruling holds back. `own_number` is not edited.
  Rationale: a merged row holds the number of the last vote in its block, so its number must be read again; the operator decided on 2026-12-25 that the last of several headings is not known to be a vote's own. Writing numbers only on changed rows keeps a second run at `nothing to do` whatever the correction (`scripts/correct_vote_resolution_numbers.py`) does afterwards. Row `D255` (ingest's `own_number` gives the last of several headings) is not tripped: its trigger is an edit to `own_number` or a number shown on a page, and the re-read settles no number for a vote with several headings.
  Date/Author: 2026-12-25, the author.

- Decision: of the links of a vote whose tally is corrected, a manual link and an inactive link are left as they are; an active link the matcher would make again from the corrected vote is kept; every other active link is set inactive, never deleted; no link is written. `src/docket/analysis/vote_matcher.py` is not edited: the service imports its tier functions, as `src/docket/services/vote_number_recovery.py` already does.
  Rationale: a merged row's links were made from a text that spans several votes (a consent phrase anywhere in it linked the row to every consent item of the meeting). The worker's daily matching takes up any vote with no active link, so a corrected or new vote is filed from its own text the next day; a link wrongly kept would stop that. Leaving the module alone keeps row `D111` untripped. Links the daily matching then files wrongly are for row `D26`.
  Date/Author: 2026-12-25, the author, the scope brief's default.
  Narrowed on 2026-12-25 by "three kinds of corrected vote" below: this holds for a vote whose stored block spanned several tallies, and a vote of one tally keeps every link.

- Decision: a meeting that holds another meeting's minutes is recognised by its stored votes being word for word another meeting's, not by a date printed in the minutes; the operator names which of the two is wrong with `--not-its-minutes <clip>`.
  Rationale: the brief's default was to compare the date the minutes print with the meeting's date. The author has seen no Birmingham minutes heading, the brief's agent did not see clip 1219's minutes, and the one heading the operator quoted for them is misprinted (`JAN 22 2109`), so a date rule written here would be a guess a session cannot test. Two meetings never share a 1,700-character excerpt by chance, the check needs no request to the city, and the operator already knows which meeting is wrong.
  Date/Author: 2026-12-25, the author; differs from the scope brief, for the reason given.
  Amended on 2026-12-25 by "meetings that share minutes" below: two clips of one day are both read, and the count of shared votes is printed.

- Decision: a stored vote whose `Ayes:` line has no `Nays:` of its own under the rule (so the minutes print no vote the rule reads there) is listed and left alone; it is not deleted and not flagged.
  Rationale: deleting or flagging is a new row state whose readers this plan has not traced. The brief found no such row in the saved minutes; if the operator's run shows one, M6 records it and M7's debt row carries it.
  Date/Author: 2026-12-25, the author.

- Decision: the re-read runs before the operator's steps of row `D242`, and those steps then start from a fresh read-only listing.
  Rationale: (a) step 2 of `D242` would renumber merged rows from a stored text that is no vote's; (b) the recovery of its steps 3 and 4 finds a stored vote by comparing its `raw_text` with the reader's output (`_find_vote`), so once the reader is fixed a merged row reads `vote not found in the text` until the re-read has corrected its text. The figures `D242` and its runbook quote from the run of 2026-12-25 no longer hold either way.
  Date/Author: 2026-12-25, the author, the scope brief's default.

- Decision: affected meetings are detected from the database alone, by comparing each stored vote's counts with the tally its own stored text prints under the new rule; a member stored twice is not the test.
  Rationale: the goal's figure of 147 votes holding a member more than once overstates the merged set: the brief found that 16 of the 22 parsed votes repeating a name in the saved minutes are single tallies where the clerk printed a member twice, which must stay as printed. The stored text always holds the vote's own tally (the window runs 200 characters past the block), so the comparison needs no request to the city.
  Date/Author: 2026-12-25, the author.

- Decision: `scripts/correct_vote_resolution_numbers.py` gains `--withhold FILE`, and without the flag prints exactly what it prints today.
  Rationale: once vote 4195's text is corrected, its own heading is in its stored window, and the correction would give it that number although its motion is to close nominations; the correction has no way today to leave a vote out (the runbook says so).
  Date/Author: 2026-12-25, the author.
  Amended on 2026-12-25 by "a withheld vote's number is NULL in both commands" below.

- Decision: an operator's read-only run stands between M5 and M6, and `cycle-run` is launched with a limit of five milestones first and again after that run.
  Rationale: a factory session may not read production or ask the city for a file, and Evidence or silence (`docs/PRINCIPLES.md`) wants a pipeline change compared old against new on real rows before it ships. M6 reads every vote the write would touch, not a sample, because the last plan's sample of ten found nothing where the wrong rows were elsewhere.
  Date/Author: 2026-12-25, the author.

- Decision: the new fetch names row `D247` and does not trip it.
  Rationale: the re-read's fetch makes no request of its own; it calls the adapter's `fetch_minutes_text`, as the recovery's `fetch_minutes` does, which `D247` already records as not a trip.
  Date/Author: 2026-12-25, the author.

The decisions below were made in the revision of 2026-12-25, from the operator's review of this plan ("Plan Review & Feedback: Birmingham Minutes Votes Re-Read (D254)", a file the operator gave the reviser and that is not committed; its findings are named here S1 to S6 and G1 to G6) and the research recorded under Surprises & Discoveries. Author of each: the reviser (Claude), at the operator's word to research the review and make the changes that hold up.

- Decision: the tally rule, revised (the review's S1). The nays are what follows the `Nays:` label on its own line. Only when nothing but spaces and tabs follows it there is the next line looked at, and that line is the nays only when it is `None` or only names; otherwise the vote has no nays and ends at the `Nays:` line. An `Abstain` line is read the same way, on its own line. A line may end at the end of the text. A repeated `Ayes:` label belongs to the tally before it when only white space, a line end included, stands between it and the `Nays:` label.
  Rationale: measured, not supposed: 24 of 2,345 stored votes in the saved minutes hold the clerk's sentence, a page header or an abstention as nays, production shows 86 such votes in 61 meetings with 3 stored `failed`, and the revised rule changes those 24 and the six merged blocks and no other vote of the 157 texts. Crossing to a line of `None` or of names is kept because form A (`Nays:` then `None` on the next line, three votes in the saved minutes) is printed that way. The end-of-text form costs nothing and removes the line end `detect` would otherwise have to add. The repeated label with a line end before `Nays:` is read by today's reader as one vote, and the rule as first written would have dropped it.
  Not adopted from S1: nays continued onto a second line. No vote of 2,348 prints them so, and the one line of only names that follows a nays line is `Abstained Abbott`, which such a rule would store as two no votes. A trailing `and` before the last name is not handled either; none was looked for.
  Date/Author: 2026-12-25, the reviser.

- Decision: three kinds of corrected vote. `tally corrected` is a stored row whose block, as first read, held more than one `Ayes:` label: its counts, result, text, context, number and member rows are written and its links are looked at. `count corrected` is a stored row of one tally whose counts differ from the minutes' (the empty `Nays:` line): its counts, result, text, context and member rows are written, and its number and its links are left as they are. `text corrected` is as before.
  Rationale: a vote of one tally keeps its own passage, so its number and the links made from its text were made from the right vote; re-reading them would set numbers to NULL under the one-heading rule and hide links on about 86 votes that are otherwise right. `detect` finds both kinds by the same test, stored counts against the stored text's own tally.
  Date/Author: 2026-12-25, the reviser.

- Decision: a stored row is `unchanged` by its three counts, and member rows are not compared (the review's S4).
  Rationale: production's member rows are not what `raw_votes_from_parse` gives for the same minutes in 639 of 2,345 votes: 551 lack the absent member `None` today's reader gives, and 88 lack a row for a word that is no member. Comparing member rows would rewrite a quarter of the ordinary votes of every meeting read, with their numbers and links.
  Date/Author: 2026-12-25, the reviser.

- Decision: `apply` writes a member row only for a name the roster resolves on the meeting's day, and the dry run names every name it read and did not resolve. The review's suggestion to insert an unresolved name with no `council_member_id`, as ingest does today, is not adopted.
  Rationale: the 9,934 votes ingested on 2026-05-01, which are nearly every vote the re-read touches, hold no member row without a `council_member_id`; a re-read that wrote them as today's ingest would add `None` as an absent member and words such as `William` or `MAR` as voters to rows that hold neither today. The count columns still count every name read, as they do on the rows beside them; a word counted as an aye is debt for M7.
  Date/Author: 2026-12-25, the reviser.

- Decision: what is inserted, and the guard (the review's S3). A vote of the minutes no stored row claims is inserted only when its `Ayes:` label lies inside the stored block of a `tally corrected` row of the meeting; any other is listed `not stored, outside any stored block` and never written. A meeting with any stored row `not found in the minutes` is listed whole and not written.
  Rationale: the stored texts are today's reading of the minutes for every one of 2,345 votes in 157 meetings, so drift in the extracted text was not observed; but if a meeting's file was replaced or its text extracts differently, every stored row would be `not found` and every vote of the minutes `new`, and `apply` would store the meeting twice. The three votes the revised rule adds in the saved minutes are all inside merged blocks, so the narrower insert loses nothing seen.
  Date/Author: 2026-12-25, the reviser.

- Decision: every statement of `apply` after the first is limited to the rows the first statement changed, a statement with nothing to write is not issued, `apply` saves the rows it will change before it writes, and it prints the id of every vote it inserts (the review's S5 and G1, and the backup of G6).
  Rationale: as first written, a row another hand changed between the plan and the write was skipped by the UPDATE and by the DELETE but still received new member rows and lost its links. The saved rows and the printed ids are what the undo in Idempotence and Recovery relies on, and the first writing did not provide them.
  Date/Author: 2026-12-25, the reviser.

- Decision: `detect` finds a vote's own tally after the last occurrence of its context that ends within the first 1,505 characters of its text, and after the first occurrence when none ends there; a vote with no text or no context is `cannot tell` (the review's S6).
  Rationale: the review feared the last occurrence could lie inside a merged block. On production it never does: the 197 repeated contexts all have the vote's own as the later one, at the end of the window, so the review's first proposal (the first occurrence) would be wrong 197 times, and its second (the occurrence nearest the window's end) is this rule. `own_text` in `vote_resolution_extractor.py` uses the last occurrence and is right for every stored vote today; it is not edited.
  Date/Author: 2026-12-25, the reviser.

- Decision: the wrong-day votes of clip 1219 are removed before the re-read is applied, not after (the review's S2).
  Rationale: `remove` refuses unless every vote of the meeting is word for word a vote of one other meeting. Vote 4055 of that other meeting (clip 1152) is a merged row, so `apply` would change its text and the removal would then refuse.
  Date/Author: 2026-12-25, the reviser.

- Decision: meetings that share minutes (the review's G5 and G2). The dry run prints how many votes are shared. Two clips of one day that share votes are both read. No threshold on the number of shared votes is added. `fetch` leaves out a clip named with `--not-its-minutes` and, with no `--clip`, takes the twin of each named clip.
  Rationale: nine pairs share votes on production, three of them two clips of one day, whose minutes are that day's for both. A pair wrongly taken for sharing is refused, which writes nothing, and `remove` already wants every vote of the meeting shared; the shortest shared text is 1,763 characters and no pair shares fewer than three votes, so the false match the review describes was not found. The five pairs of different days this plan does not name are listed by the operator's run and go to M7's debt row.
  Date/Author: 2026-12-25, the reviser.

- Decision: a withheld vote's number is NULL in both commands (the review's G3). `plan_corrections` plans `old -> NULL` for a withheld vote that holds a number and nothing for one that holds NULL.
  Rationale: as first written the correction skipped a withheld vote whose new number was not NULL, which would leave a wrong number standing on a vote a written ruling says has none.
  Date/Author: 2026-12-25, the reviser.

- Decision: the consent links of a corrected consent vote are kept as first written; the review's G4 (recompute them) is not adopted.
  Rationale: the matcher links a consent vote to every consent item of the meeting whatever its text names, so the links it would make again are the ones the vote holds. The text decides only the label `consent_named` or `consent_implicit`, which may be stale on a corrected vote and changes no page this plan has traced; M7 says so in the spec.
  Date/Author: 2026-12-25, the reviser.

- Decision: M6 reads every `tally corrected`, `count corrected`, `new` and `left alone` vote, not `text corrected` ones, and may stop at a meeting's end and split its Progress entry (the review's G6).
  Rationale: a `text corrected` vote keeps its counts, members, number and links, which the command itself checks, and with the empty `Nays:` votes the listing is expected to hold some 86 more votes than first thought.
  Date/Author: 2026-12-25, the reviser.

The decisions below are the M1 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC).

- Decision: the module's test of a repeated `Ayes:` label leaves out the prototype's `len(between) == 1`.
  Rationale: the prototype tests the first label that stands between the vote's label and the `Nays:` label, and requires that only white space follow it up to `Nays:`. A second label between them would itself be text after the first, so that requirement already holds only when there is exactly one; the count is a clause no input can tell from its absence, and `tools/removal-check` would have reported it as a survivor. The rule as Interfaces and Dependencies words it ("exactly one such label") is unchanged, and the module reads the 16 built texts as the prototype does.
  Date/Author: 2026-12-26, the M1 session.

- Decision: the windows, the result and the consent flag of a vote are computed in one helper, `_vote_at`, that both readings call; `_build_vote` is gone, and the tie rule is `_result`.
  Rationale: the plan wants a one-tally vote of the first reading to equal the new reading's vote in context and `raw_text`; one function computing both from a block's start and end makes that so by construction, and `test_a_one_tally_block_of_the_first_reading_is_read_the_same` pins it. Nothing outside the module named `_build_vote` (the session's grep over `src`, `tests` and `scripts`).
  Date/Author: 2026-12-26, the M1 session.

- Decision: the session added assertions beyond what the Plan of Work lists for the twenty functions, inside those functions, and no new function. Before the commit that holds the tests failing: the offsets (`block_end`, `tally_start`, `block_start`) in the tests of forms A, C, H, K and of the first reading; `none` in small letters followed by an `Abstained` line (form A's test); a tally of `Ayes:` and `Nays: None` with no name (form B's test); two `Ayes:` lines of names in a row, and names then words then an empty label (form F's test); a repeated label before `Nays: Scales` (form M's test). After that commit, with the code written: an abstention printed without its colon after `Nays: None` (form J's test), and a text that ends on the line after an empty `Nays:` line or on an `Abstained` line (form K's test).
  Rationale: each is a clause of the tally rule the built texts alone leave free; the removal check is what shows which clause each pins (Surprises & Discoveries has its lines). The two added after the failing commit pass on the first run of the code, and their removals are among those the tool reports `failed`.
  Date/Author: 2026-12-26, the M1 session.

The decisions below are the M2 session's (Claude, a `cycle-run` milestone session, 2026-12-25 UTC by the session's clock).

- Decision: the session did not make the starting run of `./tools/verify` and reads it from the plan, by the rule of `skills/plan-execute/SKILL.md`.
  Rationale: the plan names `4ec2a99` as the commit M1's closing run passed on (`verify: all 7 checks passed in 108s.`). At the session's start `git status --short` printed nothing and `git diff --stat 4ec2a99 HEAD -- . ':(exclude)plans'` printed nothing, so nothing but the plan file differs from the tree that run measured. The closing run of this milestone is made.
  Date/Author: 2026-12-25, the M2 session.

- Decision: what `detect` and `compare_texts` return, for M3 to build on. `detect(slug)` returns `{"slug", "counts", "votes"}`: `counts` holds `votes_read`, `suspect`, `no_nays_of_its_own` (part of `suspect`), `cannot_tell` and `meetings` (the meetings that hold a suspect); `votes` holds one `{"id", "meeting_id", "meeting_date", "clip", "stored", "read"}` per suspect in the order `meeting_date, meetings.id, votes.id`, `stored` and `read` being `(ayes, nays, abstentions)` and `read` None when the rule reads no vote at the vote's own label. `compare_texts(cache_dir)` returns `{"texts", "counts"}`: one row per text with `clip`, `first`, `new`, `same`, `tally_differs`, `text_only`, `no_longer_read`, `added`, `empty_nays` and `other_block`, in the order of the clips' numbers (a clip that is no number after them), and the totals of the same keys with `texts` and `added_and_no_tally_differs`. A cache that is no directory raises `ValueError` (the script exits 2). The service imports `_city` of `docket.services.vote_number_recovery` for the unknown-city refusal and `_AYES_LABEL_RE`, `_NAYS_LABEL_RE` and `PRE_VOTE_WINDOW` of the parser; the script's listings are `detect_listing` and `texts_listing`.
  Rationale: the plan gives the printed lines and not the shapes; a later session would otherwise have to read the code for them.
  Date/Author: 2026-12-26, the M2 session.

- Decision: a stored vote whose text holds its context and no `Ayes:` label after it is suspect, counted and printed with those whose own `Ayes:` line has no `Nays:` line of its own.
  Rationale: the Plan of Work says a vote is suspect "when no parsed vote stands at that label" and is `cannot tell` only for a missing text or context or a context the text does not hold; a text with no label after its context holds no tally the rule reads, which is the first case, and listing it is the way it is seen. No stored vote is expected to be so (every stored text holds its block after its context).
  Date/Author: 2026-12-26, the M2 session.

- Decision: in `texts`, a vote is `text only` when its names are equal and its text, its context or its number is not; `same` does not compare the result apart.
  Rationale: the Plan of Work words `text only` as "names equal, text differs" and `same` as every field of M1's last test equal, which leaves a vote equal in names and text and not in number (the repeated label of form M, where the first reading gave no number) in neither; it is put with `text only`, since its tally is the same. The result is computed from the names by one function for both readings, so comparing it is a clause no input can tell from its absence.
  Date/Author: 2026-12-26, the M2 session.

- Decision: `detect`'s anchor is implemented as the plan words it, and its limit is not narrowed: the last occurrence of the context that ends within the first 1,505 characters. In a stored text shorter than that, a merged block's context standing again before a tally the block swallowed would be taken for the vote's own.
  Rationale: the reviser measured on production that no context ends past character 1,505 except the vote's own at the window's end, so the case was not seen; the session records it because the rule's words do not say it, and a vote so read is still suspect (its stored counts are the merged block's), only its `its own tally reads` figures would be the swallowed tally's.
  Date/Author: 2026-12-26, the M2 session.

- Decision: the session added assertions and built texts beyond what the Plan of Work lists, inside the eight functions, after the commit that holds the tests failing (`371c68a`) and with the code written: in `test_detect_names_a_vote_whose_ayes_line_has_no_nays_of_its_own`, a stored text with no `Ayes:` label after its context; in `test_texts_counts_each_kind_and_the_check_line`, forms Q, R, S and T (built in the test file, each for one clause of the comparison: a text that alone differs, a block of two labels with the clerk's sentence as nays, an empty `Nays:` line both readings read the same, and a first reading whose ayes are not the rule's) and a clip that is no number. The second cache of that test (forms F, J, K, I and M, for the kinds forms A, D, G and H do not show) was in `371c68a` already.
  Rationale: each is a clause of the milestone's rules the plan's four forms leave free; they pass on the first run of the code, and the removal check is what shows which clause each pins.
  Date/Author: 2026-12-26, the M2 session.

The decisions below are the M3 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC).

- Decision: the session did not make the starting run of `./tools/verify` and reads it from the plan, by the rule of `skills/plan-execute/SKILL.md`.
  Rationale: the plan names `76d34aa` as the commit M2's closing run passed on (`verify: all 7 checks passed in 107s.`). At the session's start `git status --short` printed nothing and `git diff --stat 76d34aa HEAD -- . ':(exclude)plans'` printed nothing, so nothing but the plan file differs from the tree that run measured. The closing run of this milestone is made.
  Date/Author: 2026-12-26, the M3 session.

- Decision: what `plan_reread` returns, for M4 to build on. `{"slug", "meetings", "counts"}`. A meeting is `{"meeting_id", "clip", "meeting_date", "state", "write", "stored_votes", "votes"}`: the state is `minutes read`, `not written, a stored vote was not found`, `minutes not fetched`, `minutes not read` or `no minutes link`; `write` is true only for a meeting read with every stored row found. A vote is `{"id", "after_id", "meeting_id", "clip", "meeting_date", "kind", "reason", "stored", "read", "ayes", "nays", "abstentions", "stored_text", "raw_text", "match_context", "number_old", "number_new", "number_change", "number_note", "headings", "members", "unresolved", "absent_unresolved", "tally_text", "motion", "spanned"}`. `kind` is `unchanged`, `tally corrected`, `count corrected`, `text corrected`, `left alone`, `new` or `not stored, outside any stored block` (the module's constants); `stored` and `read` are `(ayes, nays, abstentions, result)`; `stored_text` is the `raw_text` the plan read, for the condition of `apply`'s first statement; `raw_text` and `match_context` are what to write and None when nothing is; `number_change` is `kept`, `changed`, `set to NULL`, `set from NULL` or `withheld`, and None for a vote whose number is not looked at (a new vote's `number_new` is what to insert); `members` is the rows to write (`member_name`, `position`, `council_member_id`) and None for a vote whose member rows are not written. `planned_writes(plan)` gives the corrected and new votes of the meetings with `write` true, in the plan's order: it is what `apply` writes. The votes of a meeting are in the order of the minutes, a row not found last. The script's listings are `fetch_listing`, `reread_listing` and `reread_passages`.
  Rationale: the plan gives the printed lines and not the shapes; M4 adds the links and the write to this plan and would otherwise have to read the code for it.
  Date/Author: 2026-12-26, the M3 session.

- Decision: a clip named with `--clip` that the city holds no meeting for is refused (`ValueError`, exit 2) by `fetch` and by `plan_reread`, before anything is asked of the city.
  Rationale: the plan does not say. A mistyped clip that read as no meeting would print a listing one meeting short with nothing to show for it, and the operator's later steps name meetings by clip to leave them out.
  Date/Author: 2026-12-26, the M3 session.

- Decision: the totals of the dry run count the votes of every meeting read, a meeting `not written, a stored vote was not found` included; which votes a write would touch is `planned_writes`, and the line `meetings not written, a stored vote was not found=<n>` says how many meetings the totals overstate by.
  Rationale: the plan says such a meeting's "lines are printed and `apply` writes none of them". Counting what is printed keeps `stored votes` equal to the sum of the kinds beside it and the totals equal to the lines under them; leaving the meeting's votes out would make the listing disagree with its own head.
  Date/Author: 2026-12-26, the M3 session.

- Decision: the number of a `tally corrected` vote is counted in exactly one of `kept`, `changed`, `set to NULL`, `set from NULL` and `withheld by a written ruling`: a vote a ruling names is `withheld` whatever it holds, a vote that holds NULL and reads NULL is `kept`, and a new vote's number is in none of them. The line prints `number <old> -> <new>` for every tally-corrected vote, a kept number included, with `NULL (<n> headings in its passage)`, `NULL (no heading in its passage)` or `NULL, withheld by a written ruling` for the reason; a new vote prints `number <new>`.
  Rationale: the plan gives the five totals and three example lines and not what a kept number or a passage with no heading prints. One form for every vote is the one a person can scan, and exclusive totals add up to `tally corrected`.
  Date/Author: 2026-12-26, the M3 session.

- Decision: `not on the roster` names the names read among the ayes, nays and abstentions that the roster does not resolve on the day. An absent member of the roll call that it does not resolve (the `None` of `Absent: None`) is kept apart in `absent_unresolved`, saved in the passages file and not printed on the line.
  Rationale: today's reader gives the absent member `None` for 551 of 2,345 votes (Surprises, the reviser's); printed, it would stand on nearly every corrected line and bury the words that were counted as votes, which is what the operator reads the line for.
  Date/Author: 2026-12-26, the M3 session.

- Decision: `--passages` saves no object for a vote `not stored, outside any stored block`, and, in M3, no `links` or `next_match` key (M4 adds both with the links). It adds `reason`, `number_note` and `absent_unresolved` to the fields the plan lists; `stored` and `read` are objects of `ayes`, `nays`, `abstentions` and `result`. `--out` saves the listing without the last line `nothing written`, as `scripts/recover_vote_numbers.py` does.
  Rationale: Interfaces says "each vote printed but the `text corrected` ones" and M6 says one object "per vote the dry run would correct in its tally or its counts, add, or leave alone", whose count M6's acceptance sets equal to the reading file's lines `- vote ` and `- new vote `; a vote outside any stored block has no id and is never written, has no form of line in that file, and M6 records each such line under Surprises from `dry-run.txt`. The narrower reading is the one M6's acceptance can be met with.
  Date/Author: 2026-12-26, the M3 session.

- Decision: a `new` vote's `spanned` is that of the stored block that swallowed it, and its `after_id` that block's row; a vote `not stored` has for `after_id` the stored row of the nearest vote before it in the minutes that a stored row holds, and prints `before every stored vote` when there is none.
  Rationale: the plan's example lines are `new vote after vote 7580` and `after vote 99` and say no more.
  Date/Author: 2026-12-26, the M3 session.

- Decision: the session changed tests after the commit that holds them failing (`c272de3`): the three corrections recorded under Surprises & Discoveries (two premises that hold only in a text longer than a window, one count), and form G after 1,700 characters of text in the test of a new vote.
  Rationale: each was a fault of the test's own premise, seen on the first run of the code; none loosens an assertion on the code.
  Date/Author: 2026-12-26, the M3 session.

- Decision: the session added assertions and built texts beyond what the Plan of Work lists, inside the fifteen functions and with no new function. In the failing commit `c272de3` already: a roll call with one member absent (`ROLL_A`, `ROLL_D`), a word that is no member among the ayes (`WITH_A_WORD`), a member whose term had ended, passages with two headings, with none and with one number on two heading lines (`SEVERAL`, `NO_HEADING`, `SAME_TWICE`, `SWALLOWED_SEVERAL`), a vote stored twice (for `already stored as vote <id>`), forms I and J among the count-corrected, a merged block with an unstored vote before it and after it, and the script's `fetch`. After that commit, with the code written and before the removal check was run: meetings stored out of the order of their dates (both fetch tests); the same text stored from a video and by another reader, and two rows that share a stored text stored out of the order of their numbers (`REPEATED`, in `test_plan_leaves_an_ordinary_meeting_unchanged`); a row miscounted in its ayes alone (7-0-0 where the test first had 7-5-0); form C among the numbers (a repeated label, for the cut at the vote's own label); the word printed twice and a roll call with nobody absent (`ROLL_NONE_A`); `planned_writes` and the passages of the votes left alone; and no passage for a vote outside any stored block.
  Rationale: each is a clause of the milestone's rules, or of a decision above, that the plan's listed cases leave free; those added after the failing commit pass on the first run and the removal check is what shows which clause each pins. `_counts_differ` was made one function of the two places that compare a row's counts, so that each count's comparison is one clause to take out.
  Date/Author: 2026-12-26, the M3 session.

The decisions below are the M4 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC).

- Decision: the session did not make the starting run of `./tools/verify` and reads it from the plan, by the rule of `skills/plan-execute/SKILL.md`.
  Rationale: the plan names `e0d0a8d` as the commit M3's closing run passed on (`verify: all 7 checks passed in 107s.`). At the session's start `git status --short` printed nothing and `git diff --stat e0d0a8d HEAD -- . ':(exclude)plans'` printed nothing, so nothing but the plan file differs from the tree that run measured. The closing run of this milestone is made.
  Date/Author: 2026-12-26, the M4 session.

- Decision: what the plan and the write return, for M5 to build on. A vote of `plan_reread` gains `links`, `next_match` and `confidence`. `links` is None for every vote but a `tally corrected` one, which has one `{"item_id", "item_number", "title", "match_method", "association_type", "is_active", "is_manual", "verdict"}` per link it holds, in the order of the items' ids, the verdict `kept`, `to deactivate`, `manual` or `inactive` (the module's `KEPT`, `TO_DEACTIVATE`, `MANUAL`, `INACTIVE`). `next_match` is None when the vote is not asked about (any kind but `tally corrected` and `new`) or keeps an active link; otherwise the string `none`, the string `consent block`, or `{"item_id", "item_number", "title", "method", "stays_hidden"}`. `confidence` is what ingest would store, for the insert. `counts` gains `links_kept`, `links_to_deactivate`, `links_manual` and `links_inactive`. `apply_reread(slug, plan, save_path, *, report=None)` returns `{"slug", "nothing_to_do", "save_path", "meetings", "counts"}`: one `{"meeting_id", "clip", "corrected", "added", "links_deactivated", "inserted"}` per meeting it wrote to, `inserted` holding `{"id", "after_id", "external_id"}` per vote added, and the totals `meetings_written`, `corrected`, `added`, `links_deactivated`. The save file is `{"slug", "meetings": [{"meeting_id", "clip", "meeting_date", "votes", "member_votes", "vote_agenda_items"}]}`, every row with all its columns, dates and times as text. A save file that exists raises `FileExistsError`, which the script turns into exit 1.
  Rationale: the plan gives the printed lines and not the shapes; M5 adds the shared-minutes refusal to this plan and the removal beside this write.
  Date/Author: 2026-12-26, the M4 session.

- Decision: `apply_reread` takes an optional `report`, called with each meeting's result as soon as its transaction is committed, and the script prints the meeting's lines from it; `--out` is written whatever happens, in a `finally`.
  Rationale: Interfaces gives `apply_reread(slug, plan, save_path) -> dict`, which would let the script print the inserted ids only after the last meeting. The undo of an insert is the ids `apply` prints (Idempotence and Recovery), and a run that stops at one meeting's error has by then committed the meetings before it; printing each as it lands is what keeps their ids. The parameter is keyword-only and the three-argument call the plan gives works as written.
  Date/Author: 2026-12-26, the M4 session.

- Decision: with nothing to write, `apply` says `nothing to do` whether or not the save file exists; a save file that exists is refused (exit 1) only when there is a row to change.
  Rationale: Interfaces says both "exit 1 naming the file when it exists" and that with nothing to correct "it writes nothing, no save file included, and its last line is `nothing to do`", and does not say which comes first. An operator who repeats the same line after a finished run should read `nothing to do`, not a refusal; and a refusal is what protects the first run's rows, which matters only when a second write would follow.
  Date/Author: 2026-12-26, the M4 session.

- Decision: `apply` prints one `clip <clip>: corrected=<n> added=<n> links deactivated=<n>` line for each meeting it issued a statement for, a meeting in which the first statement changed no row included (`corrected=0`), and `meetings written` counts only the meetings in which it changed one.
  Rationale: the plan says "for each meeting written". A meeting whose every row another hand changed since the plan was read is the one the operator most needs to see, and a line that says 0 shows it; counting it as written would not be true.
  Date/Author: 2026-12-26, the M4 session.

- Decision: the line of a tally-corrected vote always holds `links kept <n>, to deactivate <n>`, adds `, manual <n>` and `, inactive <n>` only when there are any, and names each link to deactivate as `item <agenda item id> by <match_method>`. `next match` is printed for every tally-corrected vote left with no active link (an active manual link counts as one) and for every new vote: `next match none`, `next match consent block`, `next match item <id> by <method>`, and `, a link that stays hidden` after it when the vote already holds a link to that item.
  Rationale: the plan's example lines show `links kept 0, to deactivate 1 (item 123 by resolution_number); next match none` and one line with no next match, and say no more. The matcher's upsert never sets `is_active` (Context), so an item it names again through a hidden link is not a link a reader will see, and the daily matching will take the vote up every day; the dry run says so where it can.
  Date/Author: 2026-12-26, the M4 session.

- Decision: the next match and the kept link are asked with one call of `_next_match` (the recovery's) on the vote as it will be stored, with no item and no other link given: it says `consent block` for a vote `_classify_vote` calls a consent vote, and otherwise the item the first answering tier names. The items are read `ORDER BY id`, as the recovery reads them.
  Rationale: the plan lets the service import `_next_match`; one question answers both which active link is kept and what the matching does next, so the two cannot disagree. `_match_substantive` reads the items with no ORDER BY; the order only matters where two items tie in a tier, and the recovery's order is the one already recorded for this prediction.
  Date/Author: 2026-12-26, the M4 session.

- Decision: the session changed seven tests of M3 and one of its own after the commit that holds the thirteen failing (`8eedf24`): the seven for the listing M4 lengthens, and the reading of the recorded statements in `test_apply_writes_at_most_five_statements_a_meeting` (Surprises & Discoveries has both).
  Rationale: the seven assert M3's listing line for line, and the plan says the links line and the links of a vote's line arrive in M4; the eighth was a fault of the test's own string cutting. None loosens an assertion on the code.
  Date/Author: 2026-12-26, the M4 session.

- Decision: the session added assertions and built texts beyond what the Plan of Work lists, inside the thirteen functions and with no new function. In the failing commit `8eedf24` already: a block that ran on into the consent vote (`CONSENT_LATER`, whose stored row holds the consent phrase and whose corrected vote does not), a corrected consent vote with no link, a hidden manual link, a link that stays hidden, votes of another source that hold a `<clip>-vote-<n>`, a vote of no ayes that fails by the count, the columns `apply` does not write, a merged block that swallowed two votes (`FIVE`), a meeting that takes three statements, and a passage whose two headings stand before its stored window (`HEADINGS_BEFORE_THE_WINDOW`, for the recovery's line). After the code commit `54aaa84`, before the removal check was run: in `test_plan_links_of_a_corrected_substantive_vote`, the council's surnames on the meeting's day (a member made inactive, one whose term had ended and one whose term had not begun, each of which turns the next match from `text_similarity` to `structured_fact`); in `test_plan_links_of_a_corrected_consent_vote_keep_consent_links`, a link made by no method; in `test_apply_corrects_in_place_adds_new_votes_and_keeps_ids`, an id of another clip's prefix and a vote of another city's meeting of the same clip; in `test_apply_deactivates_and_never_deletes_a_link`, a link made manual and a link hidden by another hand after the plan was read; in `test_apply_leaves_a_row_changed_since_the_plan_was_read`, a row given another reader, another source and another meeting since the plan was read, a text-corrected row whose count another hand changed, a meeting whose every row was changed (listed with `corrected=0` and not counted as written), a meeting not to be written, and a vote left alone in a meeting that is written; in `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed`, a written ruling and a resumed run that writes two meetings.
  Rationale: each is a clause of the milestone's rules, or of a decision above, that the plan's listed cases leave free; those added after the code commit pass on the first run, and the removal check is what shows which clause each pins.
  Date/Author: 2026-12-26, the M4 session.

- Decision: the first statement of `apply` also wants the row to be, still, a first-writer minutes vote of the meeting the plan read it in (`meeting_id`, `source`, `minutes_reader`), beside holding the text the plan read.
  Rationale: the plan words only the text. A row another reader has since taken over, or that an item merge has moved to another meeting, is not the row the plan described even when its text is the same, and the recovery's `apply_recovery` carries the same conditions. Each is pinned by its own removal.
  Date/Author: 2026-12-26, the M4 session.

- Decision: two clauses of the code as first committed (`54aaa84`) were taken out before the removal check, because no input can tell them from their absence: a test of `save_path.exists()` before the save file is opened for exclusive creation (the open refuses an existing file itself), and a test that a vote is `tally corrected` before its links are hidden (no other vote holds links in the plan).
  Rationale: the tool would have reported each as a survivor with nothing to pin it by.
  Date/Author: 2026-12-26, the M4 session.

The decisions below are the M5 session's (Claude, a `cycle-run` milestone session, 2026-12-26 UTC).

- Decision: the session did not make the starting run of `./tools/verify` and reads it from the plan, by the rule of `skills/plan-execute/SKILL.md`.
  Rationale: the plan names `62aaf91` as the commit M4's closing run passed on (`verify: all 7 checks passed in 107s.`). At the session's start `git status --short` printed nothing and `git diff --stat 62aaf91 HEAD -- . ':(exclude)plans'` printed nothing, so nothing but the plan file differs from the tree that run measured. The closing run of this milestone is made.
  Date/Author: 2026-12-26, the M5 session.

- Decision: what the plan of the re-read and the removal return, for M6 and M7 to read. A meeting of `plan_reread` gains `twins`: one `{"clip", "meeting_date", "shared", "of", "same_day"}` for each other meeting of the city that holds one of its first-writer minutes votes word for word (the stored texts equal), in the order of their dates, `shared` being how many of the meeting's own votes the other holds and `of` how many the meeting has. Its `state` is `named as not its minutes` for a clip of `not_its_minutes`, and `shares its minutes with clip <c> (<date>), <n> of <m> votes word for word` for a meeting with a twin of another day that is not named; neither is read, each has `write` false, no vote and `stored_votes` 0. `counts` gains `shares_its_minutes` and `named_as_not_its_minutes`. `plan_removal(slug, clip)` returns `{"slug", "clip", "meeting_id", "meeting_date", "votes", "twin", "refused"}`: a vote is `{"id", "twin", "member_rows", "links", "links_active", "links_manual"}`, its `twin` `{"id", "clip", "meeting_date"}` or None; the plan's `twin` is the one other meeting (`clip`, `meeting_date`) when every vote is word for word a vote of it, else None; `refused` is a list of reasons, empty when the removal may be made. `apply_removal` raises `RemovalRefused` (the module's own exception) when the plan refuses, `FileExistsError` for a save file that exists, and returns the number of votes deleted. The save file has the form `apply_reread` saves, with one meeting. `plan_corrections` returns `withheld` beside its four keys: one `{"id", "old", "heading"}` per vote read that a ruling names, in id order.
  Rationale: the plan gives the printed lines and not the shapes.
  Date/Author: 2026-12-26, the M5 session.

- Decision: the twins of the meetings read are found by one SELECT for all of them, and with no clip named a second one first, for the twins of the named clips; not one SELECT a meeting.
  Rationale: the Plan of Work says "before a meeting is read, one SELECT finds the other meetings". One statement a meeting is some 150 statements for the operator's run where two do; the statement joins `votes` to itself on equal `raw_text` for the votes of the meetings read, first-writer minutes votes on both sides, within the city.
  Date/Author: 2026-12-26, the M5 session.

- Decision: a meeting that shares votes with several meetings of other days names each, joined by ` and ` (`shares its minutes with clip A (...), 1 of 2 votes word for word and clip B (...), 1 of 2 votes word for word`), and naming one of them with `--not-its-minutes` does not free it from the others. The line of a meeting with a twin of the same day adds `, same day as clip <c>, <n> of <m> votes word for word` after its state, whatever the state is, and the state itself stays one of the fixed ones.
  Rationale: the plan words one twin. The reviser's nine pairs are pairs, so no meeting on production is expected to share with two; the form is there so that one that does is listed in full and not by its first twin. The same-day note carries the count because the Decision Log ("meetings that share minutes") says the dry run prints how many votes are shared, and it stands after the state so that the state a later reader matches on is not a new string for every pair.
  Date/Author: 2026-12-26, the M5 session.

- Decision: a clip named with `--not-its-minutes` that the city holds no meeting for is refused (`ValueError`, exit 2), as one named with `--clip` is, by `fetch` and by `plan_reread`. With `--clip`, only the clips so named are read: a clip named both ways is listed `named as not its minutes` (and left out by `fetch`), and no twin is added.
  Rationale: the plan says only what is read without `--clip`. A mistyped clip that named nothing would leave the pair refused with nothing to say why.
  Date/Author: 2026-12-26, the M5 session.

- Decision: `fetch` still asks the city for a detected meeting that shares its minutes with another and that the operator has not named.
  Rationale: the plan gives `fetch` one rule, that nothing is asked for a named clip. A meeting of one of the five other pairs is fetched once if `detect` names it, and its text is then in the cache when the operator names its twin; the dry run does not read it meanwhile.
  Date/Author: 2026-12-26, the M5 session.

- Decision: what `remove` prints when refused, and when there is nothing to remove. Refused, it prints the votes' lines, `votes=<n>` (or `votes=<n> all word for word those of clip <c>` when only a manual link refuses it), one line `refused: <reason>` for each reason, and last `nothing written`, all on standard output, and exits 1; with `--apply` the same. The reasons are `not word for word a vote of another meeting: vote <id>, ...`, `word for word votes of more than one other meeting: clip <c>, ...` and `a manual link: vote <id>, ...`. A vote no other meeting holds prints `vote <id>: no vote of another meeting holds its text; member rows ...`. A meeting with no first-writer minutes vote is not refused: it prints `votes=0, no first-writer minutes vote to remove` and then `nothing written` or `removed=0`, writes no save file, and exits 0. With `--apply` and votes to remove, `rows saved to <file>` stands before `removed=<n>`. A manual link refuses whether it is active or not.
  Rationale: the plan gives the lines of a removal that may be made and says of a refusal only that the script "prints why and exits 1". The operator's line before M6 sends standard output to `remove-1219.txt` and keeps it either way, so the reasons go there and not to standard error. "When any link is manual" is read as any, because a hidden link a person made is still a person's ruling, which the cascade would delete.
  Date/Author: 2026-12-26, the M5 session.

- Decision: `apply_removal` deletes by id and meeting, as the plan words it, and does not repeat the conditions of source and reader in the DELETE.
  Rationale: the ids are those of first-writer minutes votes read a moment before in the same call. M4's first statement repeats those conditions because it writes from a plan that may be minutes old; this one reads and deletes in one call. The meeting condition is pinned by a test that moves a vote between the save and the delete.
  Date/Author: 2026-12-26, the M5 session.

- Decision: in the correction, a vote a ruling names is counted in `votes read` and in no other total, whatever the rule would have said of it (a vote with no tally in its stored text included), and `withheld` is its own key of the plan, not a key of `counts`. The line `withheld by a written ruling=<n>` stands after `set from NULL=`; the lines `withheld: vote <id> holds <old>, its own heading <new>` stand after the vote lines and before the `link not found again` lines. An active `resolution_number` link of a withheld vote that held a number is counted and listed with those of the other changed votes.
  Rationale: the plan says "counted and listed apart" and places both lines "after the line `set from NULL=`". The count is put there; the votes' lines are put with the other per-vote lines so that the totals stay one block a person reads at a glance, and `read_old_numbers` of the recovery, which reads a saved listing line by line, takes neither for a vote line (the test asserts it). Keeping `counts` as it was leaves `test_plan_counts`, which asserts the whole dictionary, unchanged, and the output without the flag line for line what it was.
  Date/Author: 2026-12-26, the M5 session.

- Decision: the session changed tests after the commit that holds the thirteen failing (`6cd25e4`): nine tests of M3 and M4, for the premise this milestone changes, and two of its own, for a fault of their seeding (Surprises & Discoveries has each).
  Rationale: the nine seeded several meetings of different days from one text or asserted the listing's second line; each meeting now has a text of its own and the line is restated. None loosens an assertion on the code.
  Date/Author: 2026-12-26, the M5 session.

- Decision: the session added assertions and built cases beyond what the Plan of Work lists, inside the thirteen functions and with no new function. In the failing commit `6cd25e4` already: meetings that hold the shared texts in another city, as a video's vote and as another reader's votes (not twins); a meeting that shares one vote of two, with two meetings, and a text another meeting holds twice; a pair `detect` does not name (for the named clip and its twin taken with no `--clip`); a named meeting whose cache holds a text, none, and a skip file; a meeting of another day beside two clips of one day; a hidden manual link and a manual link of the other meeting's vote; `--save` without `--apply`; a vote moved to another meeting between the save and the delete; and, for the correction, a ruling on a vote that is not the correction's, a withheld vote with no tally in its stored text, a second plan after the write, and a rulings file that holds no ruling. After the code commit `4ce3996`, before the removal check was first run: in `test_a_meeting_that_shares_its_minutes_is_refused_until_one_is_named`, the meetings that hold the texts only as a video's vote or another reader's read on their own (they share none); in `test_remove_refuses_a_meeting_whose_votes_are_not_all_another_meetings`, a third meeting that holds one of the votes on a later day (a vote is listed with the earlier meeting's); in `test_remove_refuses_a_manual_link`, a refusal the write makes for itself after the listing was read; in `test_the_correction_sets_a_withheld_votes_number_to_null_whatever_its_heading`, a withheld vote whose old number an item of the meeting holds (the number tier is asked with no number). After the first run of the removal check, which reported one survivor (`071 survived: remove: removed=<n> is the number removed`): in `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing`, the vote moved between the save and the delete is now removed through the script, whose last line is `removed=1` under a listing of two votes.
  Rationale: each is a clause of the milestone's rules, or of a decision above, that the plan's listed cases leave free; the removal check is what shows which clause each pins.
  Date/Author: 2026-12-26, the M5 session.

- Decision: three clauses of the code as first committed (`4ce3996`) were taken out before the removal check, because no input can tell them from their absence: the conditions of source and reader on the removal's own votes in the statement that finds their twins (it now names the votes by id, which the statement before it read with those conditions); `if tallies else None` on the heading listed with a withheld vote (`own_number` gives None for a text with no tally); and a second `if withhold:` before the `withheld:` lines of the correction's listing (no vote is withheld without the flag). The order of a vote's twins was shortened from date, meeting id, vote id to date, vote id.
  Rationale: the tool would have reported each as a survivor with nothing to pin it by.
  Date/Author: 2026-12-26, the M5 session.

## Outcomes & Retrospective

As authored on 2026-12-25, nothing has been executed and there is no outcome to report.

M1, 2026-12-26. Met as Validation states it: the two files print `rc=0` and `111 passed` (29 and 82), the commit `17ba24f` holds the tests with seventeen of the twenty new functions and the restated recovery test failing and the three pins passing, and `./tools/verify` exits 0 before and after. No carve-out. What exists now: `parse_minutes` gives one vote for each printed tally in the order of the text, each `ParsedVote` carries `block_start`, `tally_start`, `tally_end`, `block_end` and `read_by`, and `votes_as_first_read(text)` gives the reading as it was, which nothing in ingest calls. What it does not show: the rule on real minutes. The session could open neither the saved minutes nor production; the reviser's figures for the 157 texts were made with the prototype, which the module matches on the 16 built texts, and the operator's `texts` run before M6 is the first reading of real minutes by the module itself. Until the worker is deployed from a `main` that holds this, production's ingest still reads with the old patterns. Next: M2.

M2, 2026-12-26. Met as Validation states it: `tests/services/test_minutes_reread.py` collects 8 and passes, the cache of forms A, D, G and H gives the five totals lines Validation prints, `venv/bin/python scripts/reread_minutes_votes.py detect` exits 2 naming `--city`, the commit `371c68a` holds the eight tests failing, and `./tools/verify` exits 0 at the close (the starting run was read from the plan, as the Decision Log says). No carve-out. What exists now: `detect(slug)` and `compare_texts(cache_dir)` in `src/docket/services/minutes_reread.py`, and `scripts/reread_minutes_votes.py` with `detect` (and `--out`) and `texts`; neither writes to the database or asks the city for anything, and `texts` opens no database. What it does not show: either command on real rows or real minutes. The session could open neither production nor the saved minutes, so the reviser's figures (86 votes in 61 meetings with more nays counted than nay rows; 6 merged blocks, 24 empty-`Nays:` votes and 3 added in the 157 texts) are still to be seen from these commands, in the operator's run before M6. One thing for that run's reader: the check line counts a vote of one tally whose text alone moved, which the reviser's names-only comparison did not measure (Surprises & Discoveries), so a figure above 0 there is to be read vote by vote before it is called the rule's promise broken. Next: M3.

M3, 2026-12-26. Met as Validation states it: `tests/services/test_minutes_reread.py` collects 23 and passes, `tests/services/test_vote_number_recovery.py` still prints `82 passed`, `test_dry_run_prints_the_listing_and_writes_nothing` shows the script's last line `nothing written` and the rows of `votes`, `member_votes` and `vote_agenda_items` (and of `meetings` and `council_members`) the same after as before, the commit `c272de3` holds the fifteen tests failing, and `./tools/verify` exits 0 at the close (the starting run was read from the plan, as the Decision Log says). No carve-out. What exists now: `fetch_meeting_texts` in the recovery and `raw_votes_from_parse` in the Granicus adapter, each moved out of the function that held it; `fetch`, `plan_reread` and `planned_writes` in `src/docket/services/minutes_reread.py`; and the script's `fetch` (`--clip`, `--delay`, `--retry-skipped`) and `dry-run` (`--clip`, `--withhold`, `--out`, `--passages`). Nothing writes to the database. What it does not show: any of it on real rows or real minutes. No request went to the city (the adapter is replaced in every test) and production was not read, so the kinds and counts a real meeting gives are first seen in the operator's run before M6. Not yet there, by the plan's own order: the links of a corrected vote and `apply` (M4), and `--not-its-minutes`, which the operator's `fetch` and `dry-run` lines before M6 pass (M5). Three things for later readers, each under Surprises & Discoveries or the Decision Log: a stored vote of form M reads `unchanged` and its NULL number is not read again; the totals count the votes of a meeting that is not written; and the passages file holds no object for a vote outside any stored block. Next: M4.

M4, 2026-12-26. Met as Validation states it: `tests/services/test_minutes_reread.py` collects 36 and passes; `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` shows, in order, `nothing written`, one meeting written (`meetings written=1 votes corrected=2 votes added=0 links deactivated=0`), the others written by a run with no clip named, `nothing to do` with no save file, `stored tally is not its own text's=0`, and the recovery's dry run reading the corrected vote `more than one heading in the passage` where before the write it read `vote not found in the text`; `test_apply_writes_at_most_five_statements_a_meeting` shows five statements for a meeting of three corrected and two new votes and three for a meeting of one count-corrected vote; the commit `8eedf24` holds the thirteen tests failing; and `./tools/verify` exits 0 at the close (the starting run was read from the plan, as the Decision Log says). One difference from the Plan of Work's wording of that test, which is no shortfall of the acceptance: the resumed run writes two meetings and not one (a third meeting was added so that `rows saved to` is seen printed once for a run of several meetings). No carve-out. What exists now: `plan_reread` gives each tally-corrected vote its links with a verdict and gives a next match to each tally-corrected vote left with no active link and to each new vote; `apply_reread` saves the rows and writes; the script has `apply` (`--clip`, `--withhold`, `--save`, `--out`), and the dry run's listing and passages hold the links. `src/docket/analysis/vote_matcher.py` is not edited. What it does not show: any of it on real rows. No request went to the city and production was not read or written; every row the tests wrote was under a city of the test file's own on a throwaway database. The statement sizes on a real meeting (one UPDATE carrying the full text of every corrected vote of the meeting) were not measured. Not yet there, by the plan's own order: `--not-its-minutes`, the shared-minutes refusal and `remove` (M5). Four things for later readers, each in the Decision Log: with nothing to write `apply` says `nothing to do` even when the save file exists; `apply_reread` takes a `report` the plan's signature does not show; a meeting in which the first statement changed no row prints `corrected=0` and is not counted in `meetings written`; and the first statement also wants the row to be a first-writer minutes vote of its meeting still. Next: M5.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python 3.10 application on PostgreSQL. A daily worker ingests each city's meetings through an adapter (`src/docket/adapters/`); for Birmingham the adapter is `GranicusAdapter` in `src/docket/adapters/granicus.py`. The service layer (`src/docket/services/`) owns every database transaction; the analysis layer (`src/docket/analysis/`) turns documents into facts and may not import services. Scripts under `scripts/` are operator tools and call services. The check command is `./tools/verify` (about 106 seconds here, budget 480 seconds; `AGENTS.md` Commands), and every milestone session runs it at its start and its end. Read `docs/PRINCIPLES.md` before editing anything under `src/docket/adapters/` or `src/docket/analysis/`: Source or silence (a value the source does not supply is shown as missing), Evidence or silence (only observed output is evidence), and Production is not a sandbox (bounded statements, decision `0026`) bind this plan.

### How a Birmingham minutes vote is read and stored today

`GranicusAdapter.fetch_votes` downloads a meeting's minutes PDF, extracts its text with `extract_text_from_pdf`, and calls `parse_minutes(text)` in `src/docket/analysis/minutes_parser.py`. `_parse_votes` runs two patterns. The block pattern `_VOTE_BLOCK_RE` wants a preamble ("the vote was as follows" or "upon the roll being called"), then `Ayes:`, then any text, line ends included, up to a line that begins `Nays:`, then that line, then an optional `Abstain` line. The bare pattern `_AYES_NAYS_RE` wants `Ayes:` and `Nays:` on consecutive lines with no preamble, and is tried only for matches that do not start within 50 characters of a block match. Votes read by the block pattern are listed first, then those read by the bare pattern, so the list is not in document order. `_build_vote` splits the ayes and nays text on commas and white space and keeps every token that looks like a name (a capital letter followed by letters, apostrophes or hyphens); `None` alone is no names; a vote with no names at all is dropped. More ayes than nays, or as many, is `passed`; more nays is `failed`. Each vote keeps `context` (the 1,500 characters before its block, `PRE_VOTE_WINDOW`), `raw_text` (that window, the block, and 200 characters after it, `POST_VOTE_WINDOW`) and `resolution_number`, read by `own_number` in `src/docket/analysis/vote_resolution_extractor.py` from the minutes cut at the end of the block: the number on the last heading line (`RESOLUTION NO. 1970-25` alone on its line) between the tally before and the vote's own tally. A "tally" in that module is an `Ayes:` label (`_TALLY_RE`), and a vote's "own passage" is the text from the end of the tally before it to its own `Ayes:` label (`own_passage`).

The adapter turns each parsed vote into a `RawVote` (`src/docket/models/protocol.py`) with `external_id` `<clip>-vote-<n>` (n is the vote's place in the parser's list, from 1), `source` `minutes_text`, the three counts, `match_context` (the last 200 characters of `context`), `raw_text`, and one member entry per name with `yea`, `nay` or `abstain`, plus `absent` for each member the meeting's last roll call lists as absent and the vote does not name. `_ingest_votes` in `src/docket/services/ingest.py` inserts one `votes` row and its `member_votes` rows once per meeting, then sets `processing_status.votes_scanned`, after which the meeting's minutes are never read again by ingest. A "first-writer minutes vote" in this plan is a `votes` row with `source = 'minutes_text'` and `minutes_reader IS NULL`, which is every Birmingham minutes vote (Mobile's are written by another reader and carry `minutes_reader`).

`votes` has no foreign key pointing at it except from `member_votes` and `vote_agenda_items`, both `ON DELETE CASCADE` (migrations `001` and `009`; the author grepped the migrations for `vote_id`). `vote_agenda_items` joins a vote to an agenda item, with `is_active`, `is_manual`, `match_method`, `association_type` and `provisional`, and is unique on `(vote_id, agenda_item_id)`.

### The fault, in its printed forms

The scope brief's agent ran today's reader over 157 minutes texts saved by the last plan and found the fault in three printed forms, not the one `D254` names. Form A: `Ayes: <names> Nays:` with `None` on the next line (clip 1152); the form `D254` names, `Nays: None` on the `Ayes:` line, behaves the same. Form B: an empty `Ayes:` line followed by `Nays: <names>`, a vote with no ayes, the shape of vote 7580 (clips 383 and 924). Form C: `Ayes: <names>` followed by a line `Ayes: Nays: None` (clip 625). In each the block pattern finds no line beginning `Nays:` where it wants one and runs on to the next vote's. A fourth shape follows from the same cause: an `Ayes:` line with no `Nays:` at all before the next vote.

The stored row for such a match holds the first vote's context, a block that spans two or more tallies, every name-shaped word in between as a yes vote, and the number of the last vote in the block. The votes swallowed inside the block are stored as their own row only when the bare pattern could read them, and otherwise nowhere.

The second fault (revision of 2026-12-25). Both patterns read the nays as `Nays?:\s*(.+?)\n`, and `\s*` crosses a line end. Where the clerk prints `Nays:` alone on its line the nays are therefore the next line: `None` in form A, and otherwise whatever stands there, most often the clerk's sentence, of which the name-shaped words `The`, `City`, `Clerk`, `Presiding` and `Officer` are counted as five nays. The `Abstain` pattern has the same `:\s*`. Such a vote is one tally, its ayes are right, and its number and its place are right; its nays, and with them sometimes its result, are not.

### Figures and who saw them

Seen by the author, in this worktree: the behaviour of today's reader and of the prescribed rule on built texts (Artifacts and Notes), the test baselines (below), and the code.

Reported by the scope brief's agent from the saved minutes of the last plan (`data/minutes_cache/vote-numbers/` in the worktree `.claude/worktrees/birmingham-votes-carry-printed-numbers`, not committed, not opened by the author): 6 of 2,197 matches of the block pattern span 2 or 3 tallies, in clips 1152, 383, 625 and 924, the longest 10,084 characters; of the tallies swallowed inside those six, 4 are also stored as their own vote by the bare pattern and 4 are stored nowhere; 22 parsed votes repeat a name, 16 of them single tallies where the clerk printed a member twice (for example `Ayes: ... Hoyt ...` and `Nays: Hoyt`). Row `D254` gives 6 of 4,493 for the same texts; the two totals count different things and neither was reproduced.

Reported by the operator from read-only checks on production of 2026-12-25, with no statement recorded: 147 of 10,246 Birmingham minutes votes hold the same member more than once; vote 8573 stores `yeas = 3063`; vote 7580 stores 17 yes rows where the minutes print 0 ayes and 9 nays; four merged rows are consent votes linked to 53, 72, 57 and 28 items; `D242`'s step 2 would renumber 24 merged rows. The operator also reported that vote 4195 (2018-10-09) is a motion "to close the nominations" printed beside a roll call in which members named one of three candidates, and that vote 3688 of the meeting of 2019-10-22 (clip 1219) is word for word vote 4055 of 2019-01-22.

Which meetings and how many rows production holds is read by the operator's run before M6 with the commands this plan builds; the statements for the counts above are in Concrete Steps, were run by the author only on an empty throwaway database (where the first printed `0|0|` and the second no row), and their results on production are the operator's to record.

Seen by the reviser on 2026-12-25, with the scripts under `scripts/spikes/minutes_reread/` (Surprises & Discoveries has each line as printed): the two faults over the 157 saved minutes (6 merged blocks, 24 votes of an empty `Nays:` line, 3 votes added, nothing else changed); production's stored texts against today's reading (2,345 of 2,345 found, counts equal, member rows not equal for 639); the repeated contexts (197, the later one always the vote's own); the nine pairs of meetings that share votes; and the count statements of Concrete Steps on production (`10246|147|3063`, the five named votes, and `86|61|8|3`). These were read-only runs of an interactive session at the operator's word; the operator's run before M6 repeats them with the commands this plan builds.

Production's member rows hold almost no name without a `council_member_id` (67 of some 80,700 rows, none on the votes created on 2026-05-01), although `_ingest_votes` today inserts every name the reader gives. How the older rows came to lack them was not traced; the re-read follows what the rows hold (Decision Log).

### Who reads what this plan changes

The values a corrected row takes are values the columns already hold: counts, `passed` or `failed`, a number or NULL, member rows with `yea`, `nay`, `abstain`, `absent`. Vote 7580 becomes 0 ayes and 9 nays and so `failed` by the count rule, while the clerk's sentence declares the resolution (a denial) adopted; reading the declaration is out of scope and M7 records it as debt.

An inserted row is an ordinary first-writer minutes vote. Two readers tell such rows apart by `external_id`: `_find_vote` in `src/docket/services/vote_number_recovery.py` tries the position the id names and falls back to the words, so an id that is not a position is safe; `scripts/backfill_vote_context.py` matches by position alone and is called by nothing (the author's grep for its name across `*.py`, `*.md`, `*.yml` and `*.toml` printed only its own file), so it is left as it is. An inserted vote takes `<clip>-vote-<n>` with n one above the highest n stored for the meeting, so no id is reused.

What is computed from the corrected rows, as read from the code by the author and not traced further: the member pages and the city page count through `chosen_source_cte` (`src/docket/services/briefing.py`) at request time or through `city_briefing_facts`, which the worker's `briefing_facts` task rebuilds; process badges (`split_vote`, `contested`) are inserted by `src/docket/ai/badges_process.py` with `ON CONFLICT DO NOTHING`, so a badge a corrected vote now earns is added by the next run and a badge a merged row earned wrongly is not taken away; search cards have their own bookkeeping (`src/docket/ai/transcripts/cards.py`). M7 says in the spec which of these recompute by themselves and records the rest as debt; none is rebuilt by this plan.

Measured in the revision: 164 `split_vote` and 17 `contested` badges stand on items linked to a vote whose counts are not its rows, so the badges a wrong count earned are not few; they stay debt, and M7's row gives the figure.

The matcher (`src/docket/analysis/vote_matcher.py`): `match_all_unmatched`, run daily by the worker task `vote_matching`, takes up every meeting with a first-writer vote that has no active link. `_classify_vote` calls a vote `consent_block` when its `raw_text` or `match_context` holds one of four consent phrases, else `substantive`. A substantive vote goes through four tiers in order (`_try_resolution_match`, `_try_item_number_match`, `_try_structured_fact_match`, `_try_keyword_match`) and gets at most one `explicit` link; a consent vote is linked to every consent item of the meeting (`consent_named` or `consent_implicit`, provisional). `_upsert_link` never sets `is_active`, so a link set inactive stays inactive.

### The recovery and the correction, which this work must not break

`scripts/correct_vote_resolution_numbers.py` (service `src/docket/services/vote_numbers.py`) recomputes each stored vote's number from its stored text. `scripts/recover_vote_numbers.py` (service `src/docket/services/vote_number_recovery.py`) reads the city's minutes for votes that hold no number: `fetch_minutes` keeps each meeting's text in a cache directory as `minutes-<clip>.txt`, or `minutes-<clip>.skip` holding why there is none; `plan_recovery` finds each stored vote in the parsed minutes by comparing texts with white space collapsed (`_find_vote`, `_norm`), and `read_withheld` reads the written rulings `- vote <id> | withhold | <reason>` of `docs/runbooks/birmingham-vote-numbers-withheld.md`. None of their steps has been run on production; `docs/runbooks/birmingham-vote-numbers.md` gives them and row `D242` lists them. The re-read reuses the cache layout, `_norm`, `read_withheld` and the fetch loop.

### Statements of the old rule, and what becomes of each

`_VOTE_BLOCK_RE` and `_AYES_NAYS_RE` are named in `src/docket/analysis/minutes_parser.py` (rewritten by M1) and in row `D254` (rewritten by M7). The parser's module docstring says vote records appear as `Ayes: Name1, Name2 / Nays: None` blocks (M1 restates it). `docs/specs/votes.md`, Two sources, describes the window "from 1,500 characters before the vote block" and the own passage; both stay true, and M7 adds the tally rule and the re-read there. `docs/birmingham/03-votes-and-facts.md` line 19 says the parser finds "every vote block"; M7 restates it. Decision `0159` describes the block that ran on; it is a dated record and is left alone. `tests/services/test_vote_number_recovery.py` holds the text `SPANNED` and the test `test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally`, which asserts the merged reading; M1 restates it.

### Debt rows this work passes

Found by grepping `docs/DEBT.md` for each file the Plan of Work edits. `D254`: paid; M7 deletes it or rewrites it to the operator's unrun steps. `D242`: not paid, rewritten by M7 (its order and its expected figures). `D255`: not tripped, by the words of its trigger ("the next plan that edits `own_number`, or one that shows a Birmingham vote's number on a page"); M7 adds a dated sentence that the re-read follows the one-heading rule. `D9` (no present-tense spec for ingest and vote matching): the reader's tally rule and the re-read go into `docs/specs/votes.md` by M7. `D111` (`vote_matcher.py` opens its own transactions): not tripped, the module is not edited. `D26` (no screen to correct a vote link by hand): M7 adds the votes the daily matching is expected to file wrongly, if the operator's run shows any. `D247` (a service asks a city's site for a file): named and not tripped, see the Decision Log. `D24`, `D105` and `D237` name `granicus.py` or `minutes_parser.py`; their triggers ("next ghost card", a chapter-id correction, "the operator reads the spike's results") are not this work.

### Work in flight

`plans/active/` holds no other plan (`ls plans/active/` printed nothing at authoring).

### Baselines

On a database built by `tools/test-db --suffix author`: `--collect-only` printed `9 tests collected` for `tests/unit/test_minutes_parser.py`, `82` for `tests/services/test_vote_number_recovery.py` and `23` for `tests/services/test_vote_numbers.py`; the three together printed `114 passed, 1 warning`. `tests/services/test_minutes_reread.py` does not exist.

## Plan of Work

### M1. The reader ends each vote at its own tally

Edit `src/docket/analysis/minutes_parser.py`. `ParsedVote` gains five fields with defaults, all offsets into the text that was parsed: `block_start` (the start of the preamble phrase when one stands directly before the label, else the label), `tally_start` and `tally_end` (the start and end of the vote's `Ayes:` label), `block_end` (the end of its `Nays:` line, or of its `Abstain` line), each `-1` by default, and `read_by` (a string, empty by default).

`_parse_votes` is rewritten to the rule in Interfaces and Dependencies, "The tally rule"; the prototype in Artifacts and Notes is a working statement of it and may be used as written. The prototype there is the revised one of 2026-12-25 (the nays and the `Abstain` line read on their own line, a line allowed to end the text); `scripts/spikes/minutes_reread/forms.py` holds it in runnable form with the built texts. The number is read with `own_number(text[:tally_end])`, the minutes cut at the end of the vote's own label, so that a repeated label of form C is not taken for the vote's own tally; for a vote with one label this is the number the old cut gave.

The old reading is kept: the two patterns are renamed `_FIRST_BLOCK_RE` and `_FIRST_AYES_NAYS_RE`, and a public function `votes_as_first_read(text)` returns what `_parse_votes` returns today, in today's order, with today's numbers (`own_number(text[:match.end()])`), each vote also carrying `block_start`, `block_end`, `tally_start` and `tally_end` (the first `Ayes:` label at or after the match's start) and `read_by` `"block"` or `"bare"`. Its docstring says it is the reading before plan `birmingham-votes-end-at-their-own-tally`, kept so a stored row can be found by the words that reading stored, and that ingest does not call it. The module docstring's line about `Ayes: Name1, Name2 / Nays: None` blocks is restated to the rule.

Tests, written first and committed failing, in `tests/unit/test_minutes_parser.py`, on the texts under "The built texts" in Artifacts and Notes (copy them into the test file as constants): twenty new functions, none parametrized: the twelve first written and eight added in the revision. `test_nays_label_on_the_ayes_line_with_none_on_the_next_line_ends_the_vote` (form A: two votes, 9 ayes and no nays each, numbers `1953-13` and `1954-13`); `test_nays_none_on_the_ayes_line_ends_the_vote` (form A1, the same); `test_an_empty_ayes_line_is_a_vote_of_no_ayes` (form B: the first vote 0 ayes, 9 nays, `failed`, `1953-13`); `test_a_repeated_empty_ayes_label_belongs_to_the_tally_before_it` (form C: two votes of 9 and 0); `test_three_tallies_in_a_row_are_three_votes` (form G: 9-0 `1953-13`, 2-1 `1952-13`, 9-0 `1954-13`); `test_an_ayes_line_with_no_nays_of_its_own_is_no_vote` (form F: one vote, 9-0, `1954-13`); `test_names_wrapped_over_two_lines_and_an_abstention_are_read_as_before` (form E: 6 ayes, 1 nay, 1 abstention; this one passes before the change and is a pin); `test_no_name_is_a_word_between_two_tallies` (for forms A, B, C and G every name of every vote is one of the nine members, and none is `None`, `The`, `President`, `RESOLUTION` or `NO`); `test_a_roll_call_by_candidate_name_is_no_vote_and_the_motion_beside_it_is_its_own` (form N: two votes, 8-0 and 9-0, no vote names `Miller`, `Russell` or `Kincaid`, none holds more than nine names); `test_votes_are_in_the_order_the_minutes_print_them` (a bare tally printed before a tally with a preamble comes first); `test_the_first_reading_is_kept_and_reads_as_before` (`votes_as_first_read` on form A gives 36 ayes with number `1954-13` and `read_by` `block`, then 9 ayes read `bare`); and `test_a_one_tally_block_of_the_first_reading_is_read_the_same` (for forms D and E each vote of the first reading equals the vote of the new reading at the same `tally_start` in ayes, nays, abstentions, result, number, context and `raw_text`). The eight of the revision: `test_an_empty_nays_line_before_the_clerks_sentence_is_no_nays` (form H: 9 ayes, no nays, and no vote names `The` or `President`); `test_an_empty_nays_line_before_an_abstained_line_reads_the_abstention` (form I: 8 ayes, no nays, one abstention, `Scales`); `test_an_empty_abstained_line_is_no_abstention` (form J: 9-0 and no abstention); `test_an_empty_nays_line_before_a_page_header_is_no_nays` (form P: 9-0, no vote names `OCT`); `test_the_last_vote_of_a_text_that_ends_on_its_nays_line_is_read` (form K: one vote, 9-0, `1954-13`); `test_a_member_printed_among_the_ayes_and_the_nays_is_kept_in_both` (form L: 8 ayes, the nay `Hoyt`, and `Hoyt` among the ayes; a pin, it passes before the change); `test_a_repeated_ayes_label_on_its_own_line_belongs_to_the_tally_before_it` (form M: the first vote 9-0 with number `1953-13`; today's reader gives it no number); and `test_the_vote_after_a_repeated_label_and_after_a_roll_call_by_name_keeps_its_own_number` (the last vote of forms C and N reads `1954-13`; a pin). Import `votes_as_first_read` inside the tests that use it, so the file collects before the function exists.

Restate one existing test, `test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally` in `tests/services/test_vote_number_recovery.py`: it now asserts that `votes_as_first_read(SPANNED)[0]` holds number `223-109` and two tallies in its `raw_text`, that `parse_minutes(SPANNED).votes[0]` holds number `222-19`, and that a row stored with the first reading's text (seed it from `votes_as_first_read`, with a small helper beside `_stored`) reads `vote not found in the text` from `plan_recovery`: this is the reason the re-read runs before the recovery. The file still collects 82. If any other test fails after the change, record its name and why under Surprises & Discoveries before changing it, and change it only where its premise is the old reading.

Commit a removals file `tests/removals/birmingham-votes-end-at-their-own-tally/m1.json` and run `tools/removal-check` on it, as `skills/plan-execute/SKILL.md` says; the same holds for M2 to M5 (`m2.json` and so on).

### M2. Detect, and compare readings without a database

Create `src/docket/services/minutes_reread.py` with the two functions of this milestone and `scripts/reread_minutes_votes.py` with two subcommands; Interfaces and Dependencies gives the signatures and the printed lines.

`detect(slug)` reads every first-writer minutes vote of the city (id, counts, `raw_text`, `match_context`, meeting date and clip) in one SELECT and writes nothing. For each vote it parses the vote's own stored `raw_text` with `parse_minutes` (no line end is added: the revised rule reads a `Nays:` line that ends the text) and takes the parsed vote whose `tally_start` is the first `Ayes:` label at or after the end of the vote's context in the text. The context's place is the last occurrence of `match_context` that ends within the first `PRE_VOTE_WINDOW + 5` characters of the text, and the first occurrence when none ends there (on production the context stands twice in 197 texts and the vote's own is always the later one, at the end of the window; a merged block must never move the anchor to a tally it swallowed). `detect` computes this itself and does not call `_tallies_after_context`, which takes the last occurrence anywhere and is not edited. A vote whose `raw_text` or `match_context` is NULL or empty, or whose text does not hold its context, is counted `cannot tell` and not listed as suspect. The vote is suspect when no parsed vote stands at that label (`its own Ayes line has no Nays line of its own`) or when that vote's numbers of ayes, nays and abstentions are not the stored `yeas`, `nays` and `abstentions`. A member the clerk printed twice is read twice by both and is not suspect.

`compare_texts(cache_dir)` needs no database. For each `minutes-<clip>.txt` in the directory it reads both readings and pairs each vote of the first reading with the vote of the new reading at the same `tally_start`: `same` (every field of M1's last test equal), `tally differs` (names differ), `text only` (names equal, text differs), `no longer read` (no vote at that label); votes of the new reading paired with none are `added`. Of the first-reading votes with one `Ayes:` label inside `[block_start, block_end)` that are `tally differs`, it counts apart those whose `Nays:` label is followed on its own line by nothing but spaces and tabs and whose ayes are the new vote's ayes (the empty `Nays:` line), and it counts the first-reading votes with `read_by` `block` and one `Ayes:` label that are neither `same` nor of that kind: the rule's promise is that this last count is 0. It also counts the texts that hold an `added` vote and no `tally differs` vote, which says how many meetings hold a vote the old reader never stored and that `detect` cannot name.

Tests in the new file `tests/services/test_minutes_reread.py`, eight functions, none parametrized, rows stored under a city of the file's own as `tests/services/test_vote_number_recovery.py` does (read its fixtures `seeded`, `_city`, `_stored` first and follow them): `test_detect_names_a_vote_whose_stored_tally_is_not_its_own_texts`, `test_detect_names_a_vote_whose_ayes_line_has_no_nays_of_its_own`, `test_detect_leaves_a_member_printed_twice`, `test_detect_reads_only_first_writer_minutes_votes_of_the_city`, `test_detect_finds_the_own_tally_after_the_context_at_the_windows_end` (a stored merged row whose 200-character context also stands before a tally swallowed later in its text, and an ordinary row whose context also stands earlier in its window: each is read at its own tally), `test_detect_cannot_tell_a_vote_with_no_text_or_no_context`, `test_texts_counts_each_kind_and_the_check_line` (a cache of forms A, D, G and H gives the totals in Validation), and `test_the_script_prints_detect_and_texts_and_writes_nothing`.

### M3. Fetch, and the dry run of votes and numbers

Edit `src/docket/services/vote_number_recovery.py`: move the loop of `fetch_minutes` that follows its database read into a function `fetch_meeting_texts(slug, city, meetings, cache_dir, *, delay, retry_skipped)` returning the same rows, and have `fetch_minutes` call it; its behaviour and its 82 tests do not change.

Edit `src/docket/adapters/granicus.py`: move the body of `fetch_votes` that turns a parse result into `RawVote` objects into a module-level function `raw_votes_from_parse(result, meeting_external_id)`, in the order of `result.votes`, and have `fetch_votes` call it. This is the one owner of what ingest stores for a parsed vote, absent members included.

In `src/docket/services/minutes_reread.py` add `fetch(slug, cache_dir, clips, *, delay, retry_skipped)` (the meetings are the named clips, or the detected ones when none is named; it calls `fetch_meeting_texts`) and `plan_reread(slug, cache_dir, clips, withheld)`, which writes nothing. For each meeting, in date order: a skip file gives `minutes not read` or `no minutes link`, no text gives `minutes not fetched`, as in the recovery. Otherwise the text is read both ways and the stored rows are paired by the rules under "Pairing a stored vote" in Interfaces and Dependencies, giving each stored row one of `unchanged`, `tally corrected`, `count corrected`, `text corrected`, or `left alone` with its reason, and each unclaimed vote of the new reading `new` or `not stored, outside any stored block`. For a `tally corrected` or `new` vote the number is the one distinct heading number of `own_passage(text[:tally_end])`, else NULL, and NULL for a stored vote `withheld` names; for every other vote, a `count corrected` one included, the number is not looked at. For a `tally corrected`, `count corrected` or `new` vote the plan also holds the member rows to write: one for each name read that `load_roster_index(...).resolve(name, meeting_date)` resolves, and one `absent` row for each member of the meeting's last roll call it resolves and the vote does not name; a name it does not resolve is kept in a list `unresolved` and gets no row. A meeting with any stored row `left alone, not found in the minutes` has the state `not written, a stored vote was not found`. Links are M4's.

The script gains `fetch` and `dry-run` (with `--clip`, `--withhold`, `--out`, `--passages`). Fifteen new test functions: `test_fetch_asks_only_for_meetings_not_cached` (the adapter replaced by an object that records calls, as the recovery's tests do), `test_fetch_of_named_clips_only`, `test_plan_pairs_a_merged_row_with_its_first_tally_and_keeps_its_id`, `test_plan_calls_a_swallowed_tally_stored_nowhere_a_new_vote`, `test_plan_calls_a_row_whose_window_moved_text_corrected`, `test_plan_leaves_an_ordinary_meeting_unchanged`, `test_plan_leaves_alone_a_row_not_found_and_a_row_with_no_nays_of_its_own`, `test_plan_number_is_the_one_heading_and_null_for_several`, `test_plan_holds_back_a_withheld_vote`, `test_minutes_not_fetched_and_skipped_are_listed`, `test_plan_calls_a_one_tally_row_with_the_clerks_sentence_as_nays_count_corrected` (a row seeded from the first reading of form H: `count corrected 9-2-0 -> 9-0-0`, its number not looked at), `test_plan_compares_counts_and_not_member_rows` (an ordinary row stored without its absent rows and without a row for one name is `unchanged`), `test_plan_lists_a_vote_outside_any_stored_block_and_does_not_plan_it` (a meeting whose stored rows are all `unchanged` and whose minutes print one vote more: `not stored, outside any stored block`, `new votes=0`), `test_plan_does_not_write_a_meeting_with_a_stored_vote_not_found` (the state, and no vote of the meeting among the writes), and `test_dry_run_prints_the_listing_and_writes_nothing` (the script's `main` with `--out` and `--passages`; every table's row count is the same after, and `passages.jsonl` holds no `text corrected` vote). Seed a merged row from `votes_as_first_read` through `raw_votes_from_parse`, so the row is what production holds.

### M4. Links, and the write

`plan_reread` gains the links of each `tally corrected` vote, by the rule under "Links" in Interfaces and Dependencies, and for a `tally corrected` vote left with no active link and for a new vote the next match the daily matching would make (`_next_match` of `vote_number_recovery.py`, which may be imported). A `count corrected` vote's links are not looked at.

`apply_reread(slug, plan, save_path)` first writes to `save_path`, as JSON, every row it is about to change: for each meeting it will write, the `votes` rows of its corrected votes with all their columns, their `member_votes` rows and their `vote_agenda_items` rows. It refuses when `save_path` exists. It then writes one meeting per transaction in at most five writing statements, whatever the number of votes, and issues no statement that has nothing to write:

1. One UPDATE of `votes` from a VALUES list for the corrected rows, each only while it still holds the `raw_text` the plan read, `RETURNING id`. A `tally corrected` row gets `yeas`, `nays`, `abstentions`, `result`, `raw_text`, `match_context` and `resolution_number`; a `count corrected` row the same but `resolution_number`; a `text corrected` row `raw_text` and `match_context` only. `votes` has no `updated_at` and no other column of the reading.
2. One DELETE of the `member_votes` of the `tally corrected` and `count corrected` rows among the ids statement 1 returned.
3. One INSERT of the new `votes` rows, `RETURNING id, external_id`, issued only when statement 1 returned the `tally corrected` row whose block swallowed the vote. Each takes `<clip>-vote-<n>`, n one above the highest n among every `votes` row of the meeting, of any source, whose `external_id` is `<clip>-vote-` and digits and nothing else.
4. One INSERT of member rows: those the plan holds for the corrected rows among the ids statement 1 returned, and those of the votes statement 3 inserted. Every row carries a `council_member_id`; an unresolved name has no row.
5. One UPDATE setting `is_active = FALSE, updated_at = NOW()` on the links to hide of the `tally corrected` rows among the ids statement 1 returned, only while active and not manual.

A row statement 1 did not return (another hand changed its text since the plan was read) keeps its member rows and its links. No link is inserted and no row is deleted from `votes` or `vote_agenda_items`. The script gains `apply`, which wants `--save FILE` (without it, exit 2) and takes `--out FILE`.

Thirteen new test functions: `test_plan_links_of_a_corrected_substantive_vote`, `test_plan_links_of_a_corrected_consent_vote_keep_consent_links`, `test_plan_keeps_manual_and_inactive_links`, `test_apply_corrects_in_place_adds_new_votes_and_keeps_ids`, `test_apply_replaces_member_votes_and_resolves_members`, `test_apply_deactivates_and_never_deletes_a_link`, `test_apply_writes_at_most_five_statements_a_meeting` (count the INSERT, UPDATE and DELETE statements the service executes for a meeting of three corrected and two new votes), `test_apply_leaves_a_row_changed_since_the_plan_was_read` (the row keeps its counts, its member rows and its active links, and a vote its block swallowed is not inserted), `test_apply_saves_the_rows_first_refuses_a_save_file_that_exists_and_prints_each_inserted_id`, `test_apply_writes_a_member_row_only_for_a_name_on_the_roster` (a vote read with one name the roster does not hold: no row for it, the name on the dry run's line), `test_a_count_corrected_vote_keeps_its_number_and_every_link`, `test_the_real_matcher_takes_up_a_new_and_a_corrected_vote_after_apply` (run `match_votes_for_meeting` after the apply: the new vote and the corrected vote with no active link are linked from their own text, and a hidden link stays hidden), and `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed`. That last test runs the script's `main` with the flags the runbook will print, on two seeded meetings: `dry-run` (last line `nothing written`), `apply --clip <first> --save <file>` (one meeting written), `apply --save <another file>` with no clip (only the second written), `apply` again (last line `nothing to do`, and no save file written), then `detect` (`stored tally is not its own text's=0`), then `scripts/recover_vote_numbers.py dry-run` on the same cache, where the corrected vote no longer reads `vote not found in the text`.

### M5. Another meeting's minutes, their removal, and the correction's rulings

`plan_reread` gains `not_its_minutes` (a set of clips). Before a meeting is read, one SELECT finds the other meetings of the city holding a first-writer minutes vote whose `raw_text` is exactly that of one of this meeting's. A meeting with such a twin on another day is `shares its minutes with clip <c> (<date>), <n> of <m> votes word for word` and nothing is planned for it or for the twin, unless one of the pair is named in `not_its_minutes`: the named one is `named as not its minutes` and is never read, and the other is read as any meeting. A twin of the same meeting date is two clips of one meeting: the line says `same day as clip <c>` and both are read as any meeting. Without `--clip`, the meetings read are the detected ones, each named clip, and each twin of a named clip. `fetch` follows the same rule: it asks nothing for a clip named in `not_its_minutes`, and without `--clip` it takes the twin of each named clip beside the detected meetings.

`plan_removal(slug, clip)` and `apply_removal(slug, clip, save_path)` serve a new subcommand `remove`. The plan lists each first-writer minutes vote of the meeting with the vote of another meeting it is word for word, its member rows and its links. It refuses (the script exits 1 and writes nothing) unless every such vote has a twin and all twins are in one other meeting, and when any link is manual. `apply_removal` first writes the rows (votes, member votes, links) as JSON to `save_path`, then deletes the votes in one statement by id and meeting, which takes their member rows and links by cascade. `processing_status.votes_scanned` is left true, so ingest does not read the wrong file again; votes of other sources are untouched. A second run reports no vote to remove.

`plan_corrections` in `src/docket/services/vote_numbers.py` gains `withheld: dict[int, str] | None = None`: the number of a vote it names is NULL, as in `plan_reread`. A withheld vote that holds a number is put among the changes as `<old> -> NULL`, whatever its own heading reads; one that holds NULL is not changed. Both are counted and listed apart. `scripts/correct_vote_resolution_numbers.py` gains `--withhold FILE` (read with `read_withheld`; a file that does not parse exits 2 before the database is read). With the flag it prints, after the line `set from NULL=`, a line `withheld by a written ruling=<n>` and, for each such vote, a line `withheld: vote <id> holds <old>, its own heading <new>`, a form the saved-listing reader `_VOTE_LINE_RE` does not take for a vote line; a withheld vote set to NULL also has its ordinary vote line `vote <id>  <old> -> NULL`. Without the flag its output is what it is today, line for line.

Ten new functions in `tests/services/test_minutes_reread.py`: `test_a_meeting_that_shares_its_minutes_is_refused_until_one_is_named`, `test_the_named_meeting_is_listed_and_not_written_and_its_twin_is_reread`, `test_remove_lists_and_writes_nothing_without_apply`, `test_remove_refuses_a_meeting_whose_votes_are_not_all_another_meetings`, `test_remove_refuses_a_manual_link`, `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing`, `test_remove_leaves_votes_scanned_true_and_other_sources_votes`, `test_two_clips_of_one_day_that_share_votes_are_both_read`, `test_fetch_leaves_out_a_named_clip_and_takes_its_twin`, and `test_the_wrong_meeting_is_removed_first_and_its_twin_is_then_reread` (the order the runbook gives: `remove --clip <wrong> --apply --save`, then `dry-run` and `apply` on the twin, which holds a merged row; and the other order, `apply` then `remove`, is refused, which is why the runbook removes first). Three in `tests/services/test_vote_numbers.py`: `test_the_correction_gives_no_number_to_a_withheld_vote`, `test_the_correction_sets_a_withheld_votes_number_to_null_whatever_its_heading` (a withheld vote holding a number whose stored text prints another single heading: `old -> NULL`), `test_the_correction_without_withhold_prints_as_before`.

### The operator's read-only run, between M5 and M6

Not a milestone and not a session's. After M5 is committed, the operator (or an interactive session at the operator's word) runs the lines under "Operator, before M6" in Concrete Steps from this worktree. They copy the saved minutes from the last plan's worktree, read production with the session set read-only, ask the city only for minutes the cache does not hold, compare the two readings on every text then in the cache, and write nothing to production. Everything lands in `data/minutes_cache/reread/` of this worktree, which `.gitignore` covers. `cycle-run` is therefore launched with a limit of five milestones first, and again after this run.

### M6. Read the run

Precondition: `data/minutes_cache/reread/` holds `texts.txt`, `counts.txt`, `detect.txt`, `fetch.txt`, `dry-run.txt`, `passages.jsonl` and `remove-1219.txt`. If any is missing the session does not tick M6, makes no request to production or the city, writes under Surprises & Discoveries which file is missing, commits the plan, and stops.

The session records under Surprises & Discoveries: the totals lines of `texts.txt`, `detect.txt` and `dry-run.txt` as printed; the results of `counts.txt` beside the operator's and the reviser's figures in Context; whether the check line of `texts.txt` (`other block-pattern votes of one tally read differently=`) reads 0; its line `texts with an added vote and no tally that differs=`; the meetings the dry run lists as sharing minutes; and every `not stored, outside any stored block` line and every meeting `not written, a stored vote was not found`. A check line above 0 is the rule's promise broken: the session records the votes, does not tick M6, and stops. It then reads every object of `passages.jsonl` (one per vote the dry run would correct in its tally or its counts, add, or leave alone; a `text corrected` vote has no object, because its counts, members, number and links do not change and the command itself checks that): the tally as the minutes print it against the counts the dry run gives, the names not on the roster, the motion against the number, and each link against its verdict. For a `count corrected` vote the reading is whether the minutes' `Nays:` line is empty and the words dropped are the clerk's. For the vote that follows a roll call by candidate name (vote 4195's neighbour) it records whether its own passage holds two headings and so reads NULL. If the session cannot read every object, it stops at the end of a meeting, splits its Progress entry in place as Idempotence and Recovery says, and records the clip the next session starts at; the acceptance count is then of the objects up to that clip. For every vote it writes one line in a new committed file `docs/runbooks/birmingham-votes-reread-reading.md`, `- vote <id> | reads right | <a clause>` or `- vote <id> | stop | <why>` (for a new vote, `- new vote after <id> clip <clip> | ...`), and for a vote whose number must not be given (a motion that is not on the instrument its one heading prints, by the rule already written in `docs/runbooks/birmingham-vote-numbers-withheld.md`; vote 4195 if its passage shows the motion to close the nominations) one `withhold` line, `- vote <id> | withhold | <reason>`, added to `docs/runbooks/birmingham-vote-numbers-withheld.md` and not to the reading file. The lines of votes 4195, 7580 and 8573, of the four consent rows, and of clip 1219 in `dry-run.txt` and `remove-1219.txt` are quoted under Surprises & Discoveries. Nothing under `src/` changes in M6; a fault the reading shows in the code is a Surprises entry and a `stop`, for the operator to decide.

### M7. The documents

`docs/specs/votes.md`, Two sources: the tally rule in place of "every vote block" wording, the order of the parser's list, `votes_as_first_read`, the re-read (what it pairs by, what it writes, what it leaves alone, the number rule, the link rule, the shared-minutes refusal and the removal), which computed values follow by themselves and which do not, and the tests that pin each under "Tests that pin this". `docs/specs/operations.md`, Runbooks: one line for each new runbook file. A new runbook `docs/runbooks/birmingham-votes-reread.md`: where every command is run (as `docs/runbooks/birmingham-vote-numbers.md` says it: the Legion, a WSL terminal, the main checkout on a clean `main` that holds the merge, never on the worker), the steps in order with each command, what it prints, what makes the operator stop, the undo, and a Record section holding the read-only run's figures and "not yet run" for each step; its lines that tell whether a step worked are the ones `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` and the `remove` tests run, and the runbook names those tests. `docs/runbooks/birmingham-vote-numbers.md`: a paragraph at the top that the re-read's runbook is run first, `--withhold` on step 2's commands, and the figures quoted from the run of 2026-12-25 marked as superseded and to be read afresh, not replaced by figures nobody observed. A decision record under `docs/decisions/` for the tally rule, the in-place correction, the number rule and the link rule, numbered by the rule of `D70`: the lowest number above every one spent on `origin/main` and on any open pull request at that moment. `ARCHITECTURE.md`, Services: `minutes_reread.py`. `docs/birmingham/03-votes-and-facts.md`: the sentence about vote blocks. `docs/DEBT.md`: `D254` deleted or rewritten to what the operator's run left; `D242` rewritten (the re-read first, the fresh listing, `--withhold` on the correction); a dated sentence on `D255` and, where the run showed any, on `D26`; and new rows, ids by the same rule as the decision number, for: the operator's steps after the merge in order, with "the pull request merges" as trigger; Birmingham's `result` read by count where the clerk declares otherwise (vote 7580); badges, city-page counts and search cards computed from merged rows and not rebuilt; votes the old reader never stored in meetings the detection does not name; a roll call by candidate name stored as no vote; the meeting of 2019-10-22 left with a minutes link to another day's minutes; the other pairs of meetings of different days that share votes (952 and 953, 453 and 454, 1253 and 1329, 600 and 605, 511 and 576 as measured on 2026-12-25, restated from the operator's run), which this plan refuses and does not settle; a word that is no member's name counted among the ayes (a page header's month, a first name: 88 of 2,345 votes in the saved minutes hold a count above their rows, 24 of them the empty `Nays:` line this plan pays); and an abstention printed without its colon (`Abstained Abbott`, clip 877), which is not read. The badges row gives the figure of 2026-12-25: 164 `split_vote` and 17 `contested`. The runbook's steps are in the order of "Operator, after the merge" below, with the deploy of the worker first, a shell in which `PGOPTIONS` is not set before any writing step, and `--save` on `apply`. The session runs every line of the new runbook but the `export`, the `railway` line and the deploy against a throwaway database, with a cache directory it fills from the built texts so that every seeded meeting is already cached: `fetch` must print `fetched=0`, and the session makes no request to the city. It records what each line printed.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-votes-end-at-their-own-tally`, with that checkout's `venv/`.

Each milestone session starts and ends with:

    ./tools/verify

Expected: the line before the last reads `verify: <N>s of the 480 s budget (AGENTS.md Commands).` and the last `verify: all <M> checks passed in <N>s.` (the form `tools/verify` prints; the author did not run verify whole).

One or more test files on a throwaway database, the whole output kept:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_minutes_parser.py tests/services/test_vote_number_recovery.py -q -p no:cacheprovider -rfE > /tmp/m1.txt 2>&1; echo "rc=$?"; tools/test-db --drop --suffix m1; tail -1 /tmp/m1.txt

Use the session's scratch directory in place of `/tmp`. The author ran this shape of line with `--suffix author`: `tools/test-db` prints its migration log on standard error and one line, the URL, on standard output.

The script, as far as its argument parsing (M2 on):

    venv/bin/python scripts/reread_minutes_votes.py detect

Expected: exit 2 and `error: the following arguments are required: --city`. At authoring the file does not exist and the line printed `can't open file`.

Operator, before M6 (not a session's). One machine, the Legion; a WSL terminal; this worktree:

    cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-votes-end-at-their-own-tally
    mkdir -p data/minutes_cache/reread
    cp -r --update=none /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-votes-carry-printed-numbers/data/minutes_cache/vote-numbers data/minutes_cache/
    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "show transaction_read_only" > data/minutes_cache/reread/counts.txt
    psql "$DATABASE_URL" -At -c "SELECT count(*) AS votes, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM member_votes mv WHERE mv.vote_id = v.id GROUP BY mv.member_name HAVING count(*) > 1)) AS with_a_member_repeated, max(v.yeas) AS highest_yeas FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL;" >> data/minutes_cache/reread/counts.txt
    psql "$DATABASE_URL" -At -c "SELECT v.id, m.external_id AS clip, m.meeting_date, v.yeas, v.nays, v.abstentions, v.result, v.resolution_number, (SELECT count(*) FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active) AS active_links FROM votes v JOIN meetings m ON m.id = v.meeting_id WHERE v.id IN (3688, 4055, 4195, 7580, 8573) ORDER BY v.id;" >> data/minutes_cache/reread/counts.txt
    psql "$DATABASE_URL" -At -c "SELECT count(*) FILTER (WHERE v.nays > s.n AND v.yeas = s.y), count(DISTINCT v.meeting_id) FILTER (WHERE v.nays > s.n AND v.yeas = s.y), count(*) FILTER (WHERE v.nays > s.n AND v.yeas = s.y AND v.nays >= v.yeas), count(*) FILTER (WHERE v.nays > s.n AND v.yeas = s.y AND v.result = 'failed') FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id JOIN LATERAL (SELECT count(*) FILTER (WHERE mv.position = 'yea') AS y, count(*) FILTER (WHERE mv.position = 'nay') AS n FROM member_votes mv WHERE mv.vote_id = v.id) s ON TRUE WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL;" >> data/minutes_cache/reread/counts.txt
    psql "$DATABASE_URL" -At -c "WITH s AS (SELECT v.id FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id LEFT JOIN member_votes mv ON mv.vote_id = v.id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL GROUP BY v.id HAVING v.yeas <> count(mv.id) FILTER (WHERE mv.position = 'yea') OR v.nays <> count(mv.id) FILTER (WHERE mv.position = 'nay')) SELECT b.badge_slug, count(*), count(DISTINCT b.agenda_item_id) FROM agenda_item_badges b JOIN vote_agenda_items vai ON vai.agenda_item_id = b.agenda_item_id AND vai.is_active JOIN s ON s.id = vai.vote_id WHERE b.badge_slug IN ('split_vote', 'contested') GROUP BY 1 ORDER BY 1;" >> data/minutes_cache/reread/counts.txt
    venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham --out data/minutes_cache/reread/detect.txt
    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --delay 2.0 | tee data/minutes_cache/reread/fetch.txt
    venv/bin/python scripts/reread_minutes_votes.py texts --cache data/minutes_cache/vote-numbers > data/minutes_cache/reread/texts.txt
    venv/bin/python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219 > data/minutes_cache/reread/remove-1219.txt
    venv/bin/python scripts/reread_minutes_votes.py dry-run --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/reread/dry-run.txt --passages data/minutes_cache/reread/passages.jsonl

The `cp` source is where the runbook `docs/runbooks/birmingham-vote-numbers.md` says the last plan's cache is; the author did not open it. If it is gone, the fetch asks the city for every detected meeting, two seconds apart. The `railway` line and the `PGOPTIONS` line are the ones the last plan's read-only runs used; the author ran neither.

As revised on 2026-12-25: `texts` now runs after `fetch`, so it reads every text the cache then holds, the newly fetched included; the `remove` dry run stands before the `dry-run`, the order the runbook will have; and `counts.txt` begins with the session's read-only setting, which must read `on`. The reviser ran the four count statements read-only on production on 2026-12-25 from the last plan's worktree: the first printed `10246|147|3063`, the second the five lines quoted under Surprises & Discoveries, the third `86|61|8|3` and the fourth `contested|17|14` and `split_vote|164|147`. The reviser's reading of the saved minutes (Surprises & Discoveries) gives what `texts` should print for the 157 saved texts alone: 6 merged first-reading votes, 24 votes of an empty `Nays:` line, 3 added, and the check line 0; with the fetched texts the figures are larger. With the empty `Nays:` votes `detect` is expected to name some 60 meetings more than the merged ones, each fetched once, two seconds apart. The `remove` line exits 1 when the meeting cannot be removed by the rule; its output is kept either way. `PGOPTIONS` stays set for this whole run; the runbook's writing steps, after the merge, are run in a shell where it is not set.

## Validation and Acceptance

### M1

The first command of Concrete Steps, on `tests/unit/test_minutes_parser.py` and `tests/services/test_vote_number_recovery.py`, prints `rc=0` and `111 passed` (29 in the first file: its 9 and the 20 new functions; 82 in the second). Before the code change, with the tests committed, the same line prints `rc=1` with seventeen of the twenty new tests failing and the restated recovery test failing; three pass before and after and are pins (`test_names_wrapped_over_two_lines_and_an_abstention_are_read_as_before`, `test_a_member_printed_among_the_ayes_and_the_nays_is_kept_in_both` and `test_the_vote_after_a_repeated_label_and_after_a_roll_call_by_name_keeps_its_own_number`). The reviser ran today's reader and the revised rule on every built text (Artifacts and Notes, "What the revised rule gives"); the tests themselves were not written or run. `./tools/verify` exits 0.

### M2

`tests/services/test_minutes_reread.py` collects 8 and passes. In `test_texts_counts_each_kind_and_the_check_line`, a cache holding forms A, D, G and H as four files prints the totals `texts=4 first reading=8 tally rule=9`, `same=3 tally differs=3 text only=2 no longer read=0 added=1`, `votes of one tally whose empty Nays line was followed by words=1`, `other block-pattern votes of one tally read differently=0` and `texts with an added vote and no tally that differs=0` (worked from the mapping run in Artifacts and Notes: A gives one `tally differs` and one `text only`; D two `same`; G one `tally differs`, one `added` and one `text only`; and, worked by the reviser from the two readings of form H, H gives one `tally differs`, which is the vote of the empty `Nays:` line, and one `same`. If the session's run prints other figures for A, D and G than the author's, it records them under Surprises & Discoveries and asserts what the rule gives, as worked there). `venv/bin/python scripts/reread_minutes_votes.py detect` exits 2 naming `--city`. `./tools/verify` exits 0.

### M3

`tests/services/test_minutes_reread.py` collects 23 and passes; `tests/services/test_vote_number_recovery.py` still prints `82 passed`. The dry-run test shows the script's last line `nothing written` and unchanged row counts in `votes`, `member_votes` and `vote_agenda_items`. `./tools/verify` exits 0.

### M4

`tests/services/test_minutes_reread.py` collects 36 and passes. `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` shows, in order: `nothing written`; one meeting written; the other written; `nothing to do`; `stored tally is not its own text's=0`; and the recovery's dry run finding the corrected vote. `test_apply_writes_at_most_five_statements_a_meeting` shows five or fewer. `./tools/verify` exits 0.

### M5

`tests/services/test_minutes_reread.py` collects 46 and passes, and `test_the_wrong_meeting_is_removed_first_and_its_twin_is_then_reread` shows the removal refused after an apply and done before one; `tests/services/test_vote_numbers.py` collects 26 and passes, and `test_the_correction_without_withhold_prints_as_before` shows the eight totals lines of today's output unchanged. `./tools/verify` exits 0.

### M6

`docs/runbooks/birmingham-votes-reread-reading.md` exists, and the number of its lines beginning `- vote ` or `- new vote ` equals the number of lines `wc -l` prints for `data/minutes_cache/reread/passages.jsonl` (or, when the session split the entry, the number of its objects before the clip it recorded); `venv/bin/python -c "from pathlib import Path; from docket.services.vote_number_recovery import read_withheld; print(len(read_withheld(Path('docs/runbooks/birmingham-vote-numbers-withheld.md'))))"` prints 2 plus the number of `withhold` lines the session added (2 at authoring: the author ran it and it printed `2`). Surprises & Discoveries holds the totals as printed, the check line, the meetings that share minutes, the votes outside any stored block and the meetings not written, the comparison with the operator's and the reviser's figures, and the quoted lines of votes 4195, 7580 and 8573, the four consent rows and clip 1219. `./tools/verify` exits 0.

### M7

`ls docs/runbooks/birmingham-votes-reread.md` prints the path; `grep -c 'minutes_reread' ARCHITECTURE.md docs/specs/votes.md` prints a line count of at least 1 for each file; `grep -n '^| D254 ' docs/DEBT.md` prints nothing or a row that names the operator's steps and no longer says the parser reads two votes as one; the row for the operator's steps lists them in order with "the pull request merges" as its trigger; the new runbook names `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` and `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing`, and both pass. The plan is not moved to `plans/completed/` and no closing retrospective is written: those are the retro's. `./tools/verify` exits 0.

### Operator, after the merge

None of these is a session's, and none belongs to a milestone's acceptance; M7 writes them into the new runbook and one debt row. The order below is the revision's of 2026-12-25; the order first written ran `apply` before `remove --clip 1219`, which the removal's own rule would then refuse (Decision Log).

From the main checkout on a clean `main` that holds the merge, on the Legion in a WSL terminal, never on the worker:

1. Deploy the worker with `scripts/deploy.sh --service worker`, so that a meeting ingested from now on is read by the corrected reader and no new merged vote is stored while the steps run.
2. Open a shell in which `PGOPTIONS` is not set (`unset PGOPTIONS`, and `echo "${PGOPTIONS:-not set}"` prints `not set`); the read-only run set it, and a writing step fails under it.
3. Copy the cache from this worktree; `detect`; `fetch`; `dry-run` with `--withhold` and `--not-its-minutes 1219`, compared with the read-only run's `dry-run.txt` by `diff`.
4. Read `docs/runbooks/birmingham-votes-reread-reading.md` for any `stop` line and leave that meeting out of every later step with `--clip`.
5. `remove --clip 1219` as a dry run, compared with the read-only run's `remove-1219.txt`; then with `--apply --save <file>`. This comes before any `apply`: the removal wants the votes of clip 1219 word for word those of clip 1152, and the re-read changes the text of clip 1152's merged vote.
6. `dry-run` again (clip 1152 now has no twin; its lines for clip 1219 differ from step 3's and nothing else does); then `apply --save <file> --out <file>`, which saves the rows it will change before it writes and prints the id of every vote it inserts; then `apply` again, expecting `nothing to do`.
7. `detect` again, expecting no suspect outside the meetings left out.
8. Look at the meeting page of 2019-10-22, which now holds no minutes vote, and write down what it shows.
9. The next day, after the worker's `vote_matching` task, read the links of the `tally corrected` and new votes against the dry run's `next match`.
10. The steps of `D242`, with a fresh listing and `--withhold` on the correction.

The re-read runs from the checkout and needs no deploy of its own; step 1 is for the meetings the worker reads next.

## Idempotence and Recovery

`detect`, `texts`, `fetch`, `dry-run` and `remove` without `--apply` write nothing to the database and can be run any number of times; `fetch` asks the city only for meetings the cache holds neither a text nor a skip file for. `apply` writes one meeting per transaction, so a run stopped part way leaves whole meetings written, and running it again writes the rest: a corrected row then reads `unchanged`, and a row another hand changed since the plan was read is left alone by the statement's own condition. The undo of an `apply` is from the file `--save` names, which `apply` writes before its first statement and which holds every changed vote's row, member rows and links as they were; a merged vote's old member rows are words of the minutes and are not worth restoring, and the runbook says so. The inserted votes are undone by deleting them by the ids `apply` prints (`inserted vote <id> ...`, kept by `--out`). `apply` refuses a save file that exists, so a second run never overwrites the first run's rows. `remove --apply` writes the rows it deletes to its `--save` file first; restoring them is by hand from that file.

A milestone session that cannot finish splits its Progress entry in place (completed and remaining), records the split in the Decision Log, and stops; it never rewords an entry's text. M6 may split at the end of a meeting, as its paragraph says. Test databases are built with `tools/test-db --suffix <s>` and dropped with `--drop --suffix <s>`; nothing is left in the tree but committed files and the ignored `data/minutes_cache/`.

## Artifacts and Notes

### The built texts

The constants the author's runs used. `NINE` is nine surnames; `PRE` ends with a preamble and expects a tally after it; `NEXT` is an ordinary vote.

    NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"
    PRE = (
        "RESOLUTION NO. 1953-13\n"
        "BE IT RESOLVED that the application for a liquor license be and is NOT approved.\n"
        "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
        "adoption, which motion was seconded by Councilmember Tyson, and upon the roll being\n"
        "called the vote was as follows:\n"
    )
    NEXT = (
        "RESOLUTION NO. 1954-13\n"
        "BE IT RESOLVED by the Council of the City of Birmingham that the claim be paid.\n"
        "The resolution was read by the City Clerk, whereupon Councilmember Scales moved its\n"
        "adoption, which motion was seconded by Councilmember Abbott, and upon the roll being\n"
        "called the vote was as follows:\n"
        f"Ayes: {NINE}\n"
        "Nays: None\n"
        "The President of the Council announced that the ayes had it.\n"
    )
    DECL = "The President declared the resolution adopted.\n"
    FORM_A  = PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
    FORM_A1 = PRE + f"Ayes: {NINE} Nays: None\n" + DECL + NEXT
    FORM_B  = PRE + f"Ayes:\nNays: {NINE}\n" + DECL + NEXT
    FORM_C  = PRE + f"Ayes: {NINE}\nAyes: Nays: None\n" + DECL + NEXT
    FORM_D  = PRE + f"Ayes: {NINE}\nNays: None\n" + DECL + NEXT
    FORM_E  = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy,\nParker, Rafferty\nNays: Tyson\nAbstained: Scales\n" + DECL + NEXT
    FORM_F  = PRE + f"Ayes: {NINE}\n" + DECL + NEXT
    FORM_G  = (PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL
               + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT)
    FORM_N  = (
        "Councilmember Hoyt made a motion to close the nominations, which motion was seconded, "
        "and upon the roll being called the vote was as follows:\n"
        "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales Nays: None\n"
        "The roll was called on the appointment and the vote was as follows:\n"
        "Carly Miller: Abbott, Austin, Hoyt, Lundy, Parker\nDavid Russell: Rafferty, Roberson\n"
        "Bernard Kincaid: Scales\n"
        "The President declared Carly Miller appointed.\n"
    ) + NEXT

Form N is the author's guess at how a roll call by candidate name is printed, built from the operator's description of vote 4195; nobody the author can cite has seen that passage. It pins that lines of `<candidate>: <names>` are no tally. What the real passage does is read in M6.

Added in the revision of 2026-12-25, with `EIGHT` the nine names without `Scales`. Forms H, I and P are what the saved minutes print (clip 1142 line 2158, clip 598 line 1964, clip 1190 line 1698); J, K, L and M are built.

    EIGHT = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Tyson"
    FORM_H  = PRE + f"Ayes: {NINE}\nNays:\n" + DECL + NEXT
    FORM_I  = PRE + f"Ayes: {EIGHT}\nNays:\nAbstained: Scales\n" + DECL + NEXT
    FORM_J  = PRE + f"Ayes: {NINE}\nNays: None\nAbstained:\n" + DECL + NEXT
    FORM_K  = NEXT.rstrip("\n").rsplit("\n", 1)[0]      # ends "Nays: None" with no line end
    FORM_L  = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales\nNays: Hoyt\n" + DECL + NEXT
    FORM_M  = PRE + f"Ayes: {NINE}\nAyes:\nNays: None\n" + DECL + NEXT
    FORM_P  = PRE + f"Ayes: {NINE}\nNays:\nOCT 8 2013 65\n" + DECL + NEXT

### What today's reader gives

Observed by the author on 2026-12-25 in this worktree (`old` is today's `_parse_votes`, `new` the prototype below; `tallies in block` counts `Ayes:` labels between the block's start and end):

    == A
      old: ayes=36 nays=0 abst=0 passed number=1954-13 tallies in block=2
      old: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1953-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
    == A1 (Nays: None on the Ayes line)
      old: ayes=36 nays=0 ...  new: 9-0 1953-13, 9-0 1954-13
    == B
      old: ayes=35 nays=0 abst=0 passed number=1954-13 tallies in block=2
      old: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
      new: ayes=0 nays=9 abst=0 failed number=1953-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
    == C
      old: ayes=36 nays=0 abst=0 passed number=1954-13 tallies in block=3
      old: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1953-13 tallies in block=2
      new: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
    == D ordinary
      old and new: 9-0 1953-13, 9-0 1954-13
    == E wrapped names
      old and new: ayes=6 nays=1 abst=1 passed number=1953-13, then 9-0 1954-13
    == F no Nays of its own
      old: ayes=35 nays=0 abst=0 passed number=1954-13 tallies in block=2
      old: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
    == G three in a row
      old: ayes=54 nays=0 abst=0 passed number=1954-13 tallies in block=3
      old: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1953-13 tallies in block=1
      new: ayes=2 nays=1 abst=0 passed number=1952-13 tallies in block=1
      new: ayes=9 nays=0 abst=0 passed number=1954-13 tallies in block=1

The lines for A1 and D are abbreviated here; the run printed them in the same shape as the others. The mapping run, pairing each old vote with the new vote at the same `tally_start`, printed for A, B and C `mended` for both old votes (the second with equal names and a different text), for D and E `same, same`, for F `old->none` then `mended`, and for N two votes of the new reading, 8-0 and 9-0, where the old gave 47-0 and 9-0. That run built `NEXT` from `PRE` by replacing the number, which gave 34 and 33 where the texts above give 36 and 35; the tests use the texts above and the figures of the transcript above.

### What the revised rule gives

Observed by the reviser on 2026-12-25 with `PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/forms.py` (`old` is today's `parse_minutes`, `new` the revised prototype below; each vote is ayes-nays-abstentions, result, number). Forms A to G read as the transcript above has them, and form N as `old: 49-0-0 passed 1954-13; 9-0-0 passed 1954-13` and `new: 8-0-0 passed None; 9-0-0 passed 1954-13` (the author's mapping run gave 47 for the old reading of N from a slightly different text; the tests assert the new reading).

    == H
      old: 9-2-0 passed 1953-13 nays=['The', 'President']; 9-0-0 passed 1954-13
      new: 9-0-0 passed 1953-13; 9-0-0 passed 1954-13
    == I
      old: 8-1-0 passed 1953-13 nays=['Scales']; 9-0-0 passed 1954-13
      new: 8-0-1 passed 1953-13 abst=['Scales']; 9-0-0 passed 1954-13
    == J
      old: 9-0-2 passed 1953-13 abst=['The', 'President']; 9-0-0 passed 1954-13
      new: 9-0-0 passed 1953-13; 9-0-0 passed 1954-13
    == K
      old: (no vote)
      new: 9-0-0 passed 1954-13
    == L
      old: 8-1-0 passed 1953-13 nays=['Hoyt']; 9-0-0 passed 1954-13
      new: 8-1-0 passed 1953-13 nays=['Hoyt']; 9-0-0 passed 1954-13
    == M
      old: 9-0-0 passed None; 9-0-0 passed 1954-13
      new: 9-0-0 passed 1953-13; 9-0-0 passed 1954-13
    == P
      old: 9-1-0 passed 1953-13 nays=['OCT']; 9-0-0 passed 1954-13
      new: 9-0-0 passed 1953-13; 9-0-0 passed 1954-13

Over the 157 saved minutes the same file, given the cache directory, printed `votes over the saved minutes: 2348`.

### The prototype of the tally rule

As revised on 2026-12-25 and run by the reviser; `scripts/spikes/minutes_reread/forms.py` holds it in runnable form. The prototype as the author first ran it differed in three places, and is kept in commit `0137047` and, runnable, in `scripts/spikes/minutes_reread/nays_lines.py`: it had `LINE = re.compile(r"\s*([^\n]+)\n")` for the nays and `ABSTAIN = re.compile(r"\s*Abstain(?:ing|ed)?:\s*([^\n]+)\n", re.I)`, both of which skip white space across a line end and want a line end after the line, and it tested the text between a repeated label and the `Nays:` label with `.strip(" \t")`. `mp` is `docket.analysis.minutes_parser`.

    AYES = re.compile(r"\bAyes?:", re.I)
    NAYS = re.compile(r"\bNays?:", re.I)
    PREAMBLE = re.compile(r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)[:\s]*\Z", re.I)
    REST = re.compile(r"[ \t]*([^\n]*)(?:\n|\Z)")            # what follows a label on its own line
    NEXT_LINE = re.compile(r"[ \t]*([^\n]+)(?:\n|\Z)")       # one following line
    ABSTAIN = re.compile(r"[ \t]*Abstain(?:ing|ed)?:[ \t]*([^\n]*)(?:\n|\Z)", re.I)
    NAME = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")

    def only_names(s):
        toks = [t.rstrip(",.") for t in re.split(r"[,\s]+", s.strip()) if t]
        return bool(toks) and all(NAME.match(t) for t in toks)

    def is_none(s):
        return s.strip().rstrip(".").lower() == "none"

    def new_votes(text):
        votes, consumed = [], 0
        labels = list(AYES.finditer(text))
        for i, label in enumerate(labels):
            if label.start() < consumed:
                continue
            nays = NAYS.search(text, label.end())
            if nays is None:
                continue
            ayes_end = nays.start()
            between = [l for l in labels[i + 1:] if l.start() < nays.start()]
            if between:
                r = between[0]
                if (len(between) == 1 and not text[r.end():nays.start()].strip()
                        and only_names(text[label.end():r.start()])):
                    ayes_end = r.start()
                else:
                    continue
            rest = REST.match(text, nays.end())
            nays_text, end = rest.group(1), rest.end()
            if not nays_text.strip():
                nxt = NEXT_LINE.match(text, end)
                if nxt and (is_none(nxt.group(1)) or only_names(nxt.group(1))):
                    nays_text, end = nxt.group(1), nxt.end()
            abstain = ABSTAIN.match(text, end)
            if abstain:
                end = abstain.end()
            pre = PREAMBLE.search(text, max(0, label.start() - 300), label.start())
            start = pre.start() if pre else label.start()
            ayes = mp._parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
            nays_names = mp._parse_vote_names(nays_text.strip().rstrip(","))
            abst = mp._parse_vote_names((abstain.group(1) if abstain else "").strip().rstrip(","))
            if not ayes and not nays_names:
                continue
            result = "failed" if len(nays_names) > len(ayes) else "passed"
            pre_start = max(0, start - mp.PRE_VOTE_WINDOW)
            post_end = min(len(text), end + mp.POST_VOTE_WINDOW)
            raw = text[pre_start:post_end].strip()
            # ParsedVote(ayes, nays_names, abst, result,
            #            resolution_number=own_number(text[:label.end()]),
            #            context=text[pre_start:start].strip(), raw_text=raw,
            #            is_likely_consent=mp._contains_consent_phrase(raw))
            # with block_start=start, tally_start=label.start(), tally_end=label.end(), block_end=end
            consumed = end
        return votes

## Interfaces and Dependencies

No new library. `pdfplumber`, `requests` and `psycopg2` are used as they are today.

### The tally rule

In `src/docket/analysis/minutes_parser.py`, `_parse_votes(text) -> list[ParsedVote]` reads the `Ayes:` labels of the text (the word `Aye` or `Ayes` and a colon, any case) in order. For a label that does not lie inside a tally already read: the next `Nays:` label after it ends its ayes; with no `Nays:` label after it there is no vote. If another `Ayes:` label stands between the two, there is no vote from this label, unless there is exactly one such label, only white space (a line end included) stands between it and the `Nays:` label, and the text between the two `Ayes:` labels is only names (every token split on commas and white space is name-shaped); then the ayes end at the repeated label. As revised on 2026-12-25: the nays are what follows the `Nays:` label on its own line, after spaces and tabs, up to the line end or the end of the text. When nothing but spaces and tabs follows the label on its line, the next line is looked at: if it is `None` (any case, a full stop allowed) or only names, it is the nays and the vote runs to its end; otherwise the vote has no nays and its `Nays:` line is its last. A line `Abstain:`, `Abstaining:` or `Abstained:` directly after the last nays line is read on its own line in the same way, and an empty one gives no abstention. No line is required to end in a line end. Names are read from each text by `_parse_vote_names`, unchanged. A tally with no aye and no nay is no vote. `block_start` is the start of a preamble phrase ("the vote was as follows" or "upon the roll being called", any white space between the words) when only colons and white space stand between it and the label, else the label's start; `block_end` is the end of the last line read. `context`, `raw_text`, `is_likely_consent` and `result` are computed from `block_start` and `block_end` as `_build_vote` computes them today from the match's start and end; `resolution_number` is `own_number(text[:tally_end])`.

    @dataclass
    class ParsedVote:
        ...  # the fields of today
        block_start: int = -1
        tally_start: int = -1
        tally_end: int = -1
        block_end: int = -1
        read_by: str = ""

    def votes_as_first_read(text: str) -> list[ParsedVote]: ...

### The adapter

In `src/docket/adapters/granicus.py`:

    def raw_votes_from_parse(result: MinutesParseResult, meeting_external_id: str) -> list[RawVote]: ...

### The recovery's fetch

In `src/docket/services/vote_number_recovery.py`:

    def fetch_meeting_texts(slug: str, city: dict, meetings: list[dict], cache_dir: Path, *,
                            delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]: ...

`meetings` are rows with `external_id`, `title`, `meeting_date`, `meeting_type`, `agenda_url`, `minutes_url`, `video_url` and `source_url`; the rows returned are the ones `fetch_minutes` returns today.

### The re-read service

In `src/docket/services/minutes_reread.py`, every function opening its own short transactions with `docket.db.db`, none held open across a request to the city:

    def detect(slug: str) -> dict: ...
    def compare_texts(cache_dir: Path) -> dict: ...
    def fetch(slug: str, cache_dir: Path, clips: list[str] | None = None, *,
              not_its_minutes: set[str] | None = None,
              delay: float = MIN_DELAY, retry_skipped: bool = False) -> list[dict]: ...
    def plan_reread(slug: str, cache_dir: Path, clips: list[str] | None = None,
                    withheld: dict[int, str] | None = None,
                    not_its_minutes: set[str] | None = None) -> dict: ...
    def apply_reread(slug: str, plan: dict, save_path: Path) -> dict: ...
    def plan_removal(slug: str, clip: str) -> dict: ...
    def apply_removal(slug: str, clip: str, save_path: Path) -> int: ...

`not_its_minutes` arrives in M5; before that the parameter does not exist. An unknown city raises `ValueError`, which the script turns into exit 2, as the recovery's script does.

Pairing a stored vote (as revised on 2026-12-25). Within one meeting, with `new` the votes of `parse_minutes(text)` and `first` those of `votes_as_first_read(text)`, texts compared with white space collapsed (`_norm` of the recovery). Step one: stored rows and `new` votes that share a text are paired, in order (stored rows by the number at the end of `external_id`, then id; parsed votes in list order), when there are as many of one as of the other; a stored row so paired is `unchanged` when its stored `yeas`, `nays` and `abstentions` are the numbers of ayes, nays and abstentions read, and `count corrected` when they are not. Member rows are not compared. Step two: the stored rows left are paired the same way with `first` votes; such a row becomes the `new` vote at the same `tally_start`. It is `tally corrected` when the `first` vote's block held more than one `Ayes:` label; otherwise `count corrected` when any of the three counts read differs from the stored one, and `text corrected` when only the text does. It is `left alone, no Nays line of its own` when no `new` vote stands at that label, and `left alone, already stored as vote <id>` when that `new` vote was claimed by another stored row. Step three: stored rows still unpaired are `left alone, not found in the minutes`, and a meeting with any such row is `not written, a stored vote was not found`: its lines are printed and `apply` writes none of them. A vote of `new` claimed by no stored row is `new` when its `tally_start` lies inside `[block_start, block_end)` of the `first` vote of a `tally corrected` row of the meeting, in document order; any other is `not stored, outside any stored block`, listed and never written.

Member rows to write, for a `tally corrected`, `count corrected` or `new` vote: from `raw_votes_from_parse` for that vote, one row for each entry whose name `load_roster_index(municipality_id).resolve(name, meeting_date)` resolves, with that `council_member_id`; the names it does not resolve are the vote's `unresolved` list and get no row.

Links. For a `tally corrected` vote, with the vote as it will be stored (its new `raw_text`, `match_context` and number): a link with `is_manual` is `manual`; a link not `is_active` is `inactive`; neither is touched. Of the active links that are not manual: when `_classify_vote` calls the vote `consent_block`, those with `association_type` `consent_named` or `consent_implicit` are kept and the others are to deactivate; when it calls the vote `substantive`, the link to the item the first answering tier names (the four tier functions, in the order `_match_substantive` tries them, with the surnames of the council on the meeting's day as `list_links` in the recovery reads them) is kept and the others are to deactivate. `count corrected`, `text corrected` and `unchanged` votes keep every link. A consent vote is linked by the matcher to every consent item of the meeting whatever its text names, so the consent links kept are the ones it would make again; only their label (`consent_named` or `consent_implicit`) may be stale.

### The script

`scripts/reread_minutes_votes.py`, with subcommands `texts`, `detect`, `fetch`, `dry-run`, `apply` and `remove`, its docstring giving every printed line as `scripts/recover_vote_numbers.py` does. `--city` is required by all but `texts`; `--cache DIR` by `texts`, `fetch`, `dry-run` and `apply`; `--clip N` may be repeated; `--not-its-minutes N` may be repeated (M5).

`texts` prints one line for each text where not every vote is `same`, then three totals lines:

    clip 1152: first reading=41 tally rule=43 same=38 tally differs=1 text only=1 no longer read=0 added=3
    texts=<n> first reading=<n> tally rule=<n>
    same=<n> tally differs=<n> text only=<n> no longer read=<n> added=<n>
    votes of one tally whose empty Nays line was followed by words=<n>
    other block-pattern votes of one tally read differently=<n>
    texts with an added vote and no tally that differs=<n>

(the first line's figures are an example of the form, not a reading; the last three totals lines are the revision's, the middle one being the check line).

`detect` prints:

    city=<slug> votes read=<n>
    stored tally is not its own text's=<n> (no Nays line of its own=<n>)
    cannot tell, no context in the stored text=<n>
    meetings=<n>
    vote 7580 2013-10-08 clip <clip>: stored 17-0-0, its own tally reads 0-9-0
    vote <id> <date> clip <clip>: stored 35-0-0, its own Ayes line has no Nays line of its own

and `--out FILE` also saves it.

`dry-run` prints:

    city=<slug> meetings=<n>
    minutes read=<n> not fetched=<n> not read=<n> no minutes link=<n> shares its minutes=<n> named as not its minutes=<n>
    stored votes=<n> unchanged=<n> tally corrected=<n> count corrected=<n> text corrected=<n> new votes=<n>
    left alone=<n> (no Nays line of its own=<n>, already stored as another vote=<n>, not found in the minutes=<n>)
    not stored, outside any stored block=<n>
    meetings not written, a stored vote was not found=<n>
    numbers of tally-corrected votes: kept=<n> changed=<n> set to NULL=<n> set from NULL=<n> withheld by a written ruling=<n>
    links of tally-corrected votes: kept=<n> to deactivate=<n> manual=<n> inactive=<n>

(the last line arrives in M4, and the two `shares` figures in M5, where before they are absent), then for each meeting `<date> clip <clip>: <state>` (in M5 a meeting that shares votes has `shares its minutes with clip <c> (<date>), <n> of <m> votes word for word` or `same day as clip <c>` in its state) and under it one line for each vote that is not `unchanged`:

    vote 7580: tally corrected 17-0-0 passed -> 0-9-0 failed; number 1954-13 -> 1953-13; links kept 0, to deactivate 1 (item 123 by resolution_number); next match none
    vote 4055: text corrected
    new vote after vote 7580: 9-0-0 passed; number 1954-13; next match item 77 by resolution_number
    vote 99: left alone, not found in the minutes
    vote 4195: tally corrected 47-0-0 passed -> 8-0-0 passed; number 2236-18 -> NULL, withheld by a written ruling; links kept 0, to deactivate 0
    vote 4641: count corrected 7-5-0 passed -> 7-0-0 passed
    vote 4748: count corrected 8-5-0 passed -> 8-0-0 passed; not on the roster: William
    not stored, outside any stored block: after vote 99, 9-0-0 passed

and last `nothing written`. A number with several headings prints `-> NULL (53 headings in its passage)`. (The ids in these examples are forms, not readings.) `--passages FILE` saves one JSON object per line for each vote printed but the `text corrected` ones, with `unresolved` (the names read and not on the roster) beside the fields first written: `id` (null for a new vote), `after_id`, `clip`, `meeting_date`, `kind`, `stored` and `read` (the three counts and the result), `ayes`, `nays`, `abstentions` (the names read), `tally_text` (the minutes from `tally_start` to `block_end`), `motion` (the last 400 characters of the vote's own passage), `headings`, `number_old`, `number_new`, `spanned` (how many `Ayes:` labels the stored block held), `links` (each with `item_id`, `item_number`, `title`, `match_method`, `association_type`, `is_active`, `is_manual` and `verdict`) and `next_match`.

`apply` wants `--save FILE` (exit 2 without it, and exit 1 naming the file when it exists) and takes `--out FILE`. It prints the same listing and then, in place of `nothing written`, `rows saved to <file>`, then for each meeting written one line `inserted vote <id> after vote <after_id> clip <clip> external_id <ext>` for each vote it inserted and one line `clip <clip>: corrected=<n> added=<n> links deactivated=<n>`, and last `meetings written=<n> votes corrected=<n> votes added=<n> links deactivated=<n>`; `corrected` counts the rows the first statement changed. When the listing holds no corrected vote, no new vote and no link to deactivate, it writes nothing, no save file included, and its last line is `nothing to do`.

`remove --clip N` prints one line for each vote, `vote 3688 = vote 4055 of clip <c> (2019-01-22); member rows <n>; links <n> (active <n>, manual <n>)`, then `votes=<n> all word for word those of clip <c>` and `nothing written`; refused, it prints why and exits 1. With `--apply --save FILE` its last line is `removed=<n>`; `--apply` without `--save` exits 2.

## Revision note

2026-12-25, authored by Claude through `cycle-plan` from the operator's goal (pay debt row `D254`) and a scope brief written by a read-only agent; the brief is folded into Purpose and Context and is not committed as a file. Deliberately left out, as the brief's out-of-scope list has it: running any step of `D242`, any production read or write, or any request to the city from a session; storing or showing a roll call by candidate name as a vote; reading the clerk's declaration for Birmingham's `result` (vote 7580 becomes `failed` by count); flagging or changing a member the clerk printed twice; finding the right minutes for the meeting of 2019-10-22; `D255`'s rule for several headings and widening the heading forms; showing `motion_text` or `declared_text` on Birmingham item pages; rebuilding badges, city-page counts and search cards; and repairing `scripts/backfill_vote_context.py`. Also left out by the author: re-reading meetings the detection does not name (votes the old reader never stored there stay unstored), and a date read from the minutes' own heading. One default of the brief was changed, with the reason in the Decision Log: another meeting's minutes are recognised by word-for-word stored votes and the operator's naming, not by a printed date.

2026-12-25, revised by Claude in an interactive session at the operator's word, after the operator's review of this plan ("Plan Review & Feedback: Birmingham Minutes Votes Re-Read (D254)", not committed), with each finding researched first against the 157 saved minutes and, read-only, against production; the scripts are committed under `scripts/spikes/minutes_reread/` and what each printed is under Surprises & Discoveries. Changed: the tally rule reads the nays and the `Abstain` line on their own line, so an empty `Nays:` line no longer makes nays of the clerk's sentence, and the re-read gains a kind, `count corrected`, for those votes (86 on production by a count of rows), which keep their number and links; a stored row is `unchanged` by its counts and not its member rows; member rows are written only for names on the roster; only a vote swallowed in a stored merged block is inserted, and a meeting with a stored vote not found is not written; `apply` saves the rows first, limits every statement to the rows its first statement changed, and prints inserted ids; `detect` anchors a vote's context at the end of its window; the wrong-day votes of clip 1219 are removed before the re-read is applied; two clips of one day are both read and the shared count is printed; a withheld vote's number is NULL in the correction as in the re-read; the operator's order after the merge begins with the worker's deploy and a shell without `PGOPTIONS`; `texts` runs after `fetch`; M6 does not read `text corrected` votes and may split; M7's runbook run asks the city for nothing. Test counts restated: M1 20 new (file 29, `111 passed` with the recovery's 82), the re-read's file 8, 23, 36 and 46 after M2 to M5. Not adopted, each with its reason in the Decision Log: nays continued on a second line, a trailing `and`, inserting unresolved names with no member id, recomputing consent links, and a threshold of shared votes for twins. The Validation clauses were re-read against the revised rule: M1's expected readings were run on every built text; M2's totals for forms A, D and G are the author's and form H's was worked by the reviser, and the clause says what a session does if they differ. Progress entries are not reworded. Newly recorded and left to M7's debt rows: a word that is no member counted among the ayes, the five other pairs of meetings of different days that share votes, the badge figures, and an abstention printed without its colon.
