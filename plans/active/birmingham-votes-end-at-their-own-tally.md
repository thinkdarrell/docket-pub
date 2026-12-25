# Birmingham minutes votes end at their own tally, and the stored merged votes are re-read from the city's minutes

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows, for every Birmingham City Council meeting, how each member voted on each motion, read from the city's minutes PDF. The reader of those minutes (`src/docket/analysis/minutes_parser.py`) has a fault, recorded as row `D254` of `docs/DEBT.md`: when the clerk does not print a tally as an `Ayes:` line followed by a `Nays:` line, the reader's pattern runs on until it meets the `Nays:` line of a later vote, and stores two or more votes as one. The stored vote then holds a tally that is no vote's, with words of the minutes (`RESOLUTION`, `The`, `President`) stored as members who voted yes. The operator's read-only checks on production of 2026-12-25 (reported in the goal, not seen by the author) give vote 8573 with `yeas = 3063`, vote 7580 with 17 yes rows where the minutes print no ayes and nine nays, and four such rows that are consent-agenda votes linked to 53, 72, 57 and 28 agenda items.

After this work three things can be observed.

First, a check that fails today and passes afterwards. `parse_minutes` on minutes text where a tally is printed in one of the faulty forms gives one vote for each printed tally, each ending at its own tally, and no stored name is a word that stands between two tallies. The author ran today's reader on texts in each form and it gave, for a vote of nine ayes, 36 ayes and the number of the next vote (the transcript is in Artifacts and Notes); the same texts are M1's tests.

Second, an operator command, `scripts/reread_minutes_votes.py`, that is a dry run unless given its apply word. It finds the Birmingham meetings whose stored votes are not what their own stored text prints, asks the city for those meetings' minutes through the adapter (one request at a time, at least two seconds apart, kept in a cache, never on the worker), and prints for each meeting every stored vote against the votes the minutes print: unchanged, tally corrected, text corrected, left alone, or new, with what becomes of each vote's number and each link to an agenda item. With `apply` it writes each meeting in at most five statements, and a second run prints `nothing to do`. A stored vote that is still a vote of the minutes keeps its row id.

Third, the runbook and the debt register say the order: the re-read runs before the unrun operator steps of row `D242` (the correction and recovery of vote numbers), whose expected figures are then read afresh by the operator.

The plan also covers two cases the goal names. A roll call that is not ayes and nays (vote 4195: an appointment decided by members naming one of three candidates) stores no vote and no tally, and the motion printed beside it is read as its own vote. The meeting of 2019-10-22 (Granicus clip 1219), whose minutes link serves the minutes of 2019-01-22, is refused by the re-read, listed, and its wrong-day votes can be removed by a separate dry-run-first step.

## Progress

- [ ] M1. The minutes reader gives one vote for each printed tally, in the order the minutes print them: a tally never runs past another `Ayes:` label, and the reading as it was is kept as a function for finding stored rows.
- [ ] M2. A command lists the stored Birmingham minutes votes whose tally is not the one their own stored text prints, and compares the old reading with the new on saved minutes texts without a database; neither writes.
- [ ] M3. The command fetches the minutes of the named or detected meetings into the cache and its dry run prints each stored vote against the votes the minutes print, with each vote's number; nothing is written.
- [ ] M4. The dry run says which links of a corrected vote are kept and which are hidden, and `apply` writes a meeting in at most five statements, keeps every stored vote's id, and prints `nothing to do` on a second run.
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

## Decision Log

- Decision: the tally rule. A tally begins at an `Ayes:` label and its ayes run to the next `Nays:` label; an `Ayes:` label with another `Ayes:` label before its `Nays:` yields no vote, except that one repeated label standing directly before the `Nays:` label on its line, after text that is only names, belongs to the same tally. The nays are read as before (white space skipped, then to the end of that line), and so is an `Abstain` line. Votes are returned in the order of the text.
  Rationale: every faulty form the brief found and the one D254 names is a match that ran past a later vote's `Ayes:`; forbidding that is the smallest rule that ends each vote at its own tally, and it leaves a vote the old block pattern read with one tally in its block exactly as it was (names, text, number), so the re-read's changes are the merged rows and the votes they swallowed and nothing else. Reading only names into the ayes, or guarding a prose line after an empty `Nays:`, would change votes outside D254 that nobody has counted.
  Date/Author: 2026-12-25, the author (Claude), from the operator's goal.

- Decision: the reading as it was before this plan stays in the code as `votes_as_first_read` in `src/docket/analysis/minutes_parser.py`, called by nothing in ingest.
  Rationale: a stored merged row can be found in the minutes only by the words the old reading stored for it, and the proven way to find a stored row is to compare its `raw_text` with a parse of the minutes (the recovery found 178 of 178 that way on 2026-12-25). It also lets a test seed a row as production holds it, and gives the database-free comparison of M2.
  Date/Author: 2026-12-25, the author.

- Decision: a stored vote that is still a vote of the minutes keeps its row id and is corrected in place; it is found by its words (its stored text equals a parsed vote's) and then by where its own tally stands in the minutes, never by the position its `external_id` names alone. Only votes the old reader never stored are inserted.
  Rationale: the two committed rulings files (`docs/runbooks/birmingham-vote-numbers-withheld.md`, `docs/runbooks/birmingham-vote-number-links.md`) and the runbook of `D242` name votes by id. Place cannot be used: the old reader listed votes read by its block pattern before votes read by its bare pattern, so `<clip>-vote-<n>` is not document order, and the positions move once the rule changes (decision `0132` records the same reasoning for Mobile).
  Date/Author: 2026-12-25, the author, the scope brief's default.

- Decision: the re-read writes a vote's number only on a vote whose tally it corrects or that it inserts, and by the rule of decision `0159`: the one distinct heading number of the vote's own passage in the minutes, NULL where the passage holds none or several, and NULL for a vote a written ruling holds back. `own_number` is not edited.
  Rationale: a merged row holds the number of the last vote in its block, so its number must be read again; the operator decided on 2026-12-25 that the last of several headings is not known to be a vote's own. Writing numbers only on changed rows keeps a second run at `nothing to do` whatever the correction (`scripts/correct_vote_resolution_numbers.py`) does afterwards. Row `D255` (ingest's `own_number` gives the last of several headings) is not tripped: its trigger is an edit to `own_number` or a number shown on a page, and the re-read settles no number for a vote with several headings.
  Date/Author: 2026-12-25, the author.

- Decision: of the links of a vote whose tally is corrected, a manual link and an inactive link are left as they are; an active link the matcher would make again from the corrected vote is kept; every other active link is set inactive, never deleted; no link is written. `src/docket/analysis/vote_matcher.py` is not edited: the service imports its tier functions, as `src/docket/services/vote_number_recovery.py` already does.
  Rationale: a merged row's links were made from a text that spans several votes (a consent phrase anywhere in it linked the row to every consent item of the meeting). The worker's daily matching takes up any vote with no active link, so a corrected or new vote is filed from its own text the next day; a link wrongly kept would stop that. Leaving the module alone keeps row `D111` untripped. Links the daily matching then files wrongly are for row `D26`.
  Date/Author: 2026-12-25, the author, the scope brief's default.

- Decision: a meeting that holds another meeting's minutes is recognised by its stored votes being word for word another meeting's, not by a date printed in the minutes; the operator names which of the two is wrong with `--not-its-minutes <clip>`.
  Rationale: the brief's default was to compare the date the minutes print with the meeting's date. The author has seen no Birmingham minutes heading, the brief's agent did not see clip 1219's minutes, and the one heading the operator quoted for them is misprinted (`JAN 22 2109`), so a date rule written here would be a guess a session cannot test. Two meetings never share a 1,700-character excerpt by chance, the check needs no request to the city, and the operator already knows which meeting is wrong.
  Date/Author: 2026-12-25, the author; differs from the scope brief, for the reason given.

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

- Decision: an operator's read-only run stands between M5 and M6, and `cycle-run` is launched with a limit of five milestones first and again after that run.
  Rationale: a factory session may not read production or ask the city for a file, and Evidence or silence (`docs/PRINCIPLES.md`) wants a pipeline change compared old against new on real rows before it ships. M6 reads every vote the write would touch, not a sample, because the last plan's sample of ten found nothing where the wrong rows were elsewhere.
  Date/Author: 2026-12-25, the author.

- Decision: the new fetch names row `D247` and does not trip it.
  Rationale: the re-read's fetch makes no request of its own; it calls the adapter's `fetch_minutes_text`, as the recovery's `fetch_minutes` does, which `D247` already records as not a trip.
  Date/Author: 2026-12-25, the author.

## Outcomes & Retrospective

As authored on 2026-12-25, nothing has been executed and there is no outcome to report.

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

### Figures and who saw them

Seen by the author, in this worktree: the behaviour of today's reader and of the prescribed rule on built texts (Artifacts and Notes), the test baselines (below), and the code.

Reported by the scope brief's agent from the saved minutes of the last plan (`data/minutes_cache/vote-numbers/` in the worktree `.claude/worktrees/birmingham-votes-carry-printed-numbers`, not committed, not opened by the author): 6 of 2,197 matches of the block pattern span 2 or 3 tallies, in clips 1152, 383, 625 and 924, the longest 10,084 characters; of the tallies swallowed inside those six, 4 are also stored as their own vote by the bare pattern and 4 are stored nowhere; 22 parsed votes repeat a name, 16 of them single tallies where the clerk printed a member twice (for example `Ayes: ... Hoyt ...` and `Nays: Hoyt`). Row `D254` gives 6 of 4,493 for the same texts; the two totals count different things and neither was reproduced.

Reported by the operator from read-only checks on production of 2026-12-25, with no statement recorded: 147 of 10,246 Birmingham minutes votes hold the same member more than once; vote 8573 stores `yeas = 3063`; vote 7580 stores 17 yes rows where the minutes print 0 ayes and 9 nays; four merged rows are consent votes linked to 53, 72, 57 and 28 items; `D242`'s step 2 would renumber 24 merged rows. The operator also reported that vote 4195 (2018-10-09) is a motion "to close the nominations" printed beside a roll call in which members named one of three candidates, and that vote 3688 of the meeting of 2019-10-22 (clip 1219) is word for word vote 4055 of 2019-01-22.

Which meetings and how many rows production holds is read by the operator's run before M6 with the commands this plan builds; the statements for the counts above are in Concrete Steps, were run by the author only on an empty throwaway database (where the first printed `0|0|` and the second no row), and their results on production are the operator's to record.

### Who reads what this plan changes

The values a corrected row takes are values the columns already hold: counts, `passed` or `failed`, a number or NULL, member rows with `yea`, `nay`, `abstain`, `absent`. Vote 7580 becomes 0 ayes and 9 nays and so `failed` by the count rule, while the clerk's sentence declares the resolution (a denial) adopted; reading the declaration is out of scope and M7 records it as debt.

An inserted row is an ordinary first-writer minutes vote. Two readers tell such rows apart by `external_id`: `_find_vote` in `src/docket/services/vote_number_recovery.py` tries the position the id names and falls back to the words, so an id that is not a position is safe; `scripts/backfill_vote_context.py` matches by position alone and is called by nothing (the author's grep for its name across `*.py`, `*.md`, `*.yml` and `*.toml` printed only its own file), so it is left as it is. An inserted vote takes `<clip>-vote-<n>` with n one above the highest n stored for the meeting, so no id is reused.

What is computed from the corrected rows, as read from the code by the author and not traced further: the member pages and the city page count through `chosen_source_cte` (`src/docket/services/briefing.py`) at request time or through `city_briefing_facts`, which the worker's `briefing_facts` task rebuilds; process badges (`split_vote`, `contested`) are inserted by `src/docket/ai/badges_process.py` with `ON CONFLICT DO NOTHING`, so a badge a corrected vote now earns is added by the next run and a badge a merged row earned wrongly is not taken away; search cards have their own bookkeeping (`src/docket/ai/transcripts/cards.py`). M7 says in the spec which of these recompute by themselves and records the rest as debt; none is rebuilt by this plan.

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

`_parse_votes` is rewritten to the rule in Interfaces and Dependencies, "The tally rule"; the prototype in Artifacts and Notes is a working statement of it and may be used as written. The number is read with `own_number(text[:tally_end])`, the minutes cut at the end of the vote's own label, so that a repeated label of form C is not taken for the vote's own tally; for a vote with one label this is the number the old cut gave.

The old reading is kept: the two patterns are renamed `_FIRST_BLOCK_RE` and `_FIRST_AYES_NAYS_RE`, and a public function `votes_as_first_read(text)` returns what `_parse_votes` returns today, in today's order, with today's numbers (`own_number(text[:match.end()])`), each vote also carrying `block_start`, `block_end`, `tally_start` and `tally_end` (the first `Ayes:` label at or after the match's start) and `read_by` `"block"` or `"bare"`. Its docstring says it is the reading before plan `birmingham-votes-end-at-their-own-tally`, kept so a stored row can be found by the words that reading stored, and that ingest does not call it. The module docstring's line about `Ayes: Name1, Name2 / Nays: None` blocks is restated to the rule.

Tests, written first and committed failing, in `tests/unit/test_minutes_parser.py`, on the texts under "The built texts" in Artifacts and Notes (copy them into the test file as constants): twelve new functions, none parametrized. `test_nays_label_on_the_ayes_line_with_none_on_the_next_line_ends_the_vote` (form A: two votes, 9 ayes and no nays each, numbers `1953-13` and `1954-13`); `test_nays_none_on_the_ayes_line_ends_the_vote` (form A1, the same); `test_an_empty_ayes_line_is_a_vote_of_no_ayes` (form B: the first vote 0 ayes, 9 nays, `failed`, `1953-13`); `test_a_repeated_empty_ayes_label_belongs_to_the_tally_before_it` (form C: two votes of 9 and 0); `test_three_tallies_in_a_row_are_three_votes` (form G: 9-0 `1953-13`, 2-1 `1952-13`, 9-0 `1954-13`); `test_an_ayes_line_with_no_nays_of_its_own_is_no_vote` (form F: one vote, 9-0, `1954-13`); `test_names_wrapped_over_two_lines_and_an_abstention_are_read_as_before` (form E: 6 ayes, 1 nay, 1 abstention; this one passes before the change and is a pin); `test_no_name_is_a_word_between_two_tallies` (for forms A, B, C and G every name of every vote is one of the nine members, and none is `None`, `The`, `President`, `RESOLUTION` or `NO`); `test_a_roll_call_by_candidate_name_is_no_vote_and_the_motion_beside_it_is_its_own` (form N: two votes, 8-0 and 9-0, no vote names `Miller`, `Russell` or `Kincaid`, none holds more than nine names); `test_votes_are_in_the_order_the_minutes_print_them` (a bare tally printed before a tally with a preamble comes first); `test_the_first_reading_is_kept_and_reads_as_before` (`votes_as_first_read` on form A gives 36 ayes with number `1954-13` and `read_by` `block`, then 9 ayes read `bare`); and `test_a_one_tally_block_of_the_first_reading_is_read_the_same` (for forms D and E each vote of the first reading equals the vote of the new reading at the same `tally_start` in ayes, nays, abstentions, result, number, context and `raw_text`). Import `votes_as_first_read` inside the tests that use it, so the file collects before the function exists.

Restate one existing test, `test_a_block_the_parser_reads_across_two_tallies_is_read_at_its_first_tally` in `tests/services/test_vote_number_recovery.py`: it now asserts that `votes_as_first_read(SPANNED)[0]` holds number `223-109` and two tallies in its `raw_text`, that `parse_minutes(SPANNED).votes[0]` holds number `222-19`, and that a row stored with the first reading's text (seed it from `votes_as_first_read`, with a small helper beside `_stored`) reads `vote not found in the text` from `plan_recovery`: this is the reason the re-read runs before the recovery. The file still collects 82. If any other test fails after the change, record its name and why under Surprises & Discoveries before changing it, and change it only where its premise is the old reading.

Commit a removals file `tests/removals/birmingham-votes-end-at-their-own-tally/m1.json` and run `tools/removal-check` on it, as `skills/plan-execute/SKILL.md` says; the same holds for M2 to M5 (`m2.json` and so on).

### M2. Detect, and compare readings without a database

Create `src/docket/services/minutes_reread.py` with the two functions of this milestone and `scripts/reread_minutes_votes.py` with two subcommands; Interfaces and Dependencies gives the signatures and the printed lines.

`detect(slug)` reads every first-writer minutes vote of the city (id, counts, `raw_text`, `match_context`, meeting date and clip) in one SELECT and writes nothing. For each vote it parses the vote's own stored `raw_text`, with one line end added (the stored text is stripped, and the rule wants a line end after the `Nays:` line, which a vote at the very end of the minutes would otherwise lack), with `parse_minutes` and takes the parsed vote whose `tally_start` is the first `Ayes:` label at or after the end of the last occurrence of `match_context` in the text (the vote's own tally, as `_tallies_after_context` in `vote_resolution_extractor.py` finds it; a vote with no context or one its text does not hold is counted `cannot tell` and not listed as suspect). The vote is suspect when no parsed vote stands at that label (`its own Ayes line has no Nays line of its own`) or when that vote's numbers of ayes, nays and abstentions are not the stored `yeas`, `nays` and `abstentions`. A member the clerk printed twice is read twice by both and is not suspect.

`compare_texts(cache_dir)` needs no database. For each `minutes-<clip>.txt` in the directory it reads both readings and pairs each vote of the first reading with the vote of the new reading at the same `tally_start`: `same` (every field of M1's last test equal), `tally differs` (names differ), `text only` (names equal, text differs), `no longer read` (no vote at that label); votes of the new reading paired with none are `added`. It also counts the first-reading votes with `read_by` `block` and one `Ayes:` label inside `[block_start, block_end)` that are not `same`: the rule's promise is that this is 0.

Tests in the new file `tests/services/test_minutes_reread.py`, six functions, none parametrized, rows stored under a city of the file's own as `tests/services/test_vote_number_recovery.py` does (read its fixtures `seeded`, `_city`, `_stored` first and follow them): `test_detect_names_a_vote_whose_stored_tally_is_not_its_own_texts`, `test_detect_names_a_vote_whose_ayes_line_has_no_nays_of_its_own`, `test_detect_leaves_a_member_printed_twice`, `test_detect_reads_only_first_writer_minutes_votes_of_the_city`, `test_texts_counts_each_kind_and_the_check_line` (a cache of forms A, D and G gives the totals in Validation), and `test_the_script_prints_detect_and_texts_and_writes_nothing`.

### M3. Fetch, and the dry run of votes and numbers

Edit `src/docket/services/vote_number_recovery.py`: move the loop of `fetch_minutes` that follows its database read into a function `fetch_meeting_texts(slug, city, meetings, cache_dir, *, delay, retry_skipped)` returning the same rows, and have `fetch_minutes` call it; its behaviour and its 82 tests do not change.

Edit `src/docket/adapters/granicus.py`: move the body of `fetch_votes` that turns a parse result into `RawVote` objects into a module-level function `raw_votes_from_parse(result, meeting_external_id)`, in the order of `result.votes`, and have `fetch_votes` call it. This is the one owner of what ingest stores for a parsed vote, absent members included.

In `src/docket/services/minutes_reread.py` add `fetch(slug, cache_dir, clips, *, delay, retry_skipped)` (the meetings are the named clips, or the detected ones when none is named; it calls `fetch_meeting_texts`) and `plan_reread(slug, cache_dir, clips, withheld)`, which writes nothing. For each meeting, in date order: a skip file gives `minutes not read` or `no minutes link`, no text gives `minutes not fetched`, as in the recovery. Otherwise the text is read both ways and the stored rows are paired by the rules under "Pairing a stored vote" in Interfaces and Dependencies, giving each stored row one of `unchanged`, `tally corrected`, `text corrected`, or `left alone` with its reason, and each unclaimed vote of the new reading `new`. For a `tally corrected` or `new` vote the number is the one distinct heading number of `own_passage(text[:tally_end])`, else NULL, and NULL for a stored vote `withheld` names; for every other vote the number is not looked at. Links are M4's.

The script gains `fetch` and `dry-run` (with `--clip`, `--withhold`, `--out`, `--passages`). Eleven new test functions: `test_fetch_asks_only_for_meetings_not_cached` (the adapter replaced by an object that records calls, as the recovery's tests do), `test_fetch_of_named_clips_only`, `test_plan_pairs_a_merged_row_with_its_first_tally_and_keeps_its_id`, `test_plan_calls_a_swallowed_tally_stored_nowhere_a_new_vote`, `test_plan_calls_a_row_whose_window_moved_text_corrected`, `test_plan_leaves_an_ordinary_meeting_unchanged`, `test_plan_leaves_alone_a_row_not_found_and_a_row_with_no_nays_of_its_own`, `test_plan_number_is_the_one_heading_and_null_for_several`, `test_plan_holds_back_a_withheld_vote`, `test_minutes_not_fetched_and_skipped_are_listed`, and `test_dry_run_prints_the_listing_and_writes_nothing` (the script's `main` with `--out` and `--passages`; every table's row count is the same after). Seed a merged row from `votes_as_first_read` through `raw_votes_from_parse`, so the row is what production holds.

### M4. Links, and the write

`plan_reread` gains the links of each `tally corrected` vote, by the rule under "Links" in Interfaces and Dependencies, and for a corrected vote left with no active link and for a new vote the next match the daily matching would make (`_next_match` of `vote_number_recovery.py`, which may be imported). `apply_reread(slug, plan)` writes one meeting per transaction in at most five writing statements, whatever the number of votes: one UPDATE of `votes` from a VALUES list for the corrected rows, each only while it still holds the `raw_text` the plan read; one DELETE of the `member_votes` of the tally-corrected rows that UPDATE changed; one INSERT of the new `votes` rows; one INSERT of the member rows of both, each resolved to its council member with `load_roster_index(...).resolve(name, meeting_date)` as ingest does; and one UPDATE setting `is_active = FALSE, updated_at = NOW()` on the links to hide, only while active and not manual. A `text corrected` row gets its `raw_text` and `match_context` and nothing else. No link is inserted and no row is deleted from `votes` or `vote_agenda_items`. The script gains `apply`.

Ten new test functions: `test_plan_links_of_a_corrected_substantive_vote`, `test_plan_links_of_a_corrected_consent_vote_keep_consent_links`, `test_plan_keeps_manual_and_inactive_links`, `test_apply_corrects_in_place_adds_new_votes_and_keeps_ids`, `test_apply_replaces_member_votes_and_resolves_members`, `test_apply_deactivates_and_never_deletes_a_link`, `test_apply_writes_at_most_five_statements_a_meeting` (count the INSERT, UPDATE and DELETE statements the service executes for a meeting of three corrected and two new votes), `test_apply_leaves_a_row_changed_since_the_plan_was_read`, `test_the_real_matcher_takes_up_a_new_and_a_corrected_vote_after_apply` (run `match_votes_for_meeting` after the apply: the new vote and the corrected vote with no active link are linked from their own text, and a hidden link stays hidden), and `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed`. That last test runs the script's `main` with the flags the runbook will print, on two seeded meetings: `dry-run` (last line `nothing written`), `apply --clip <first>` (one meeting written), `apply` with no clip (only the second written), `apply` again (last line `nothing to do`), then `detect` (`stored tally is not its own text's=0`), then `scripts/recover_vote_numbers.py dry-run` on the same cache, where the corrected vote no longer reads `vote not found in the text`.

### M5. Another meeting's minutes, their removal, and the correction's rulings

`plan_reread` gains `not_its_minutes` (a set of clips). Before a meeting is read, one SELECT finds the other meetings of the city holding a first-writer minutes vote whose `raw_text` is exactly that of one of this meeting's. A meeting with such a twin is `shares its minutes with clip <c> (<date>)` and nothing is planned for it or for the twin, unless one of the pair is named in `not_its_minutes`: the named one is `named as not its minutes` and is never read, and the other is read as any meeting. Without `--clip`, the meetings read are the detected ones, each named clip, and each twin of a named clip.

`plan_removal(slug, clip)` and `apply_removal(slug, clip, save_path)` serve a new subcommand `remove`. The plan lists each first-writer minutes vote of the meeting with the vote of another meeting it is word for word, its member rows and its links. It refuses (the script exits 1 and writes nothing) unless every such vote has a twin and all twins are in one other meeting, and when any link is manual. `apply_removal` first writes the rows (votes, member votes, links) as JSON to `save_path`, then deletes the votes in one statement by id and meeting, which takes their member rows and links by cascade. `processing_status.votes_scanned` is left true, so ingest does not read the wrong file again; votes of other sources are untouched. A second run reports no vote to remove.

`plan_corrections` in `src/docket/services/vote_numbers.py` gains `withheld: dict[int, str] | None = None`: a vote it names whose new number would not be NULL is not put among the changes, and is counted and listed apart; a change to NULL still stands. `scripts/correct_vote_resolution_numbers.py` gains `--withhold FILE` (read with `read_withheld`; a file that does not parse exits 2 before the database is read). With the flag it prints, after the line `set from NULL=`, a line `withheld by a written ruling=<n>` and, among the vote lines, `withheld: vote <id> holds <old>, its own heading <new>`, a form the saved-listing reader `_VOTE_LINE_RE` does not take for a vote line. Without the flag its output is what it is today, line for line.

Seven new functions in `tests/services/test_minutes_reread.py`: `test_a_meeting_that_shares_its_minutes_is_refused_until_one_is_named`, `test_the_named_meeting_is_listed_and_not_written_and_its_twin_is_reread`, `test_remove_lists_and_writes_nothing_without_apply`, `test_remove_refuses_a_meeting_whose_votes_are_not_all_another_meetings`, `test_remove_refuses_a_manual_link`, `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing`, `test_remove_leaves_votes_scanned_true_and_other_sources_votes`. Three in `tests/services/test_vote_numbers.py`: `test_the_correction_gives_no_number_to_a_withheld_vote`, `test_the_correction_still_sets_a_withheld_votes_wrong_number_to_null`, `test_the_correction_without_withhold_prints_as_before`.

### The operator's read-only run, between M5 and M6

Not a milestone and not a session's. After M5 is committed, the operator (or an interactive session at the operator's word) runs the lines under "Operator, before M6" in Concrete Steps from this worktree. They copy the saved minutes from the last plan's worktree, compare the two readings on them, read production with the session set read-only, ask the city only for minutes the cache does not hold, and write nothing to production. Everything lands in `data/minutes_cache/reread/` of this worktree, which `.gitignore` covers. `cycle-run` is therefore launched with a limit of five milestones first, and again after this run.

### M6. Read the run

Precondition: `data/minutes_cache/reread/` holds `texts.txt`, `counts.txt`, `detect.txt`, `fetch.txt`, `dry-run.txt`, `passages.jsonl` and `remove-1219.txt`. If any is missing the session does not tick M6, makes no request to production or the city, writes under Surprises & Discoveries which file is missing, commits the plan, and stops.

The session records under Surprises & Discoveries: the totals lines of `texts.txt`, `detect.txt` and `dry-run.txt` as printed; the two results of `counts.txt` beside the operator's figures in Context; and whether the check line of `texts.txt` reads 0. A check line above 0 is the rule's promise broken: the session records the votes, does not tick M6, and stops. It then reads every object of `passages.jsonl` (one per vote the dry run would correct, add or leave alone): the tally as the minutes print it against the counts the dry run gives, the motion against the number, and each link against its verdict. For every vote it writes one line in a new committed file `docs/runbooks/birmingham-votes-reread-reading.md`, `- vote <id> | reads right | <a clause>` or `- vote <id> | stop | <why>` (for a new vote, `- new vote after <id> clip <clip> | ...`), and for a vote whose number must not be given (a motion that is not on the instrument its one heading prints, by the rule already written in `docs/runbooks/birmingham-vote-numbers-withheld.md`; vote 4195 if its passage shows the motion to close the nominations) one `withhold` line, `- vote <id> | withhold | <reason>`, added to `docs/runbooks/birmingham-vote-numbers-withheld.md` and not to the reading file. The lines of votes 4195, 7580 and 8573, of the four consent rows, and of clip 1219 in `dry-run.txt` and `remove-1219.txt` are quoted under Surprises & Discoveries. Nothing under `src/` changes in M6; a fault the reading shows in the code is a Surprises entry and a `stop`, for the operator to decide.

### M7. The documents

`docs/specs/votes.md`, Two sources: the tally rule in place of "every vote block" wording, the order of the parser's list, `votes_as_first_read`, the re-read (what it pairs by, what it writes, what it leaves alone, the number rule, the link rule, the shared-minutes refusal and the removal), which computed values follow by themselves and which do not, and the tests that pin each under "Tests that pin this". `docs/specs/operations.md`, Runbooks: one line for each new runbook file. A new runbook `docs/runbooks/birmingham-votes-reread.md`: where every command is run (as `docs/runbooks/birmingham-vote-numbers.md` says it: the Legion, a WSL terminal, the main checkout on a clean `main` that holds the merge, never on the worker), the steps in order with each command, what it prints, what makes the operator stop, the undo, and a Record section holding the read-only run's figures and "not yet run" for each step; its lines that tell whether a step worked are the ones `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` and the `remove` tests run, and the runbook names those tests. `docs/runbooks/birmingham-vote-numbers.md`: a paragraph at the top that the re-read's runbook is run first, `--withhold` on step 2's commands, and the figures quoted from the run of 2026-12-25 marked as superseded and to be read afresh, not replaced by figures nobody observed. A decision record under `docs/decisions/` for the tally rule, the in-place correction, the number rule and the link rule, numbered by the rule of `D70`: the lowest number above every one spent on `origin/main` and on any open pull request at that moment. `ARCHITECTURE.md`, Services: `minutes_reread.py`. `docs/birmingham/03-votes-and-facts.md`: the sentence about vote blocks. `docs/DEBT.md`: `D254` deleted or rewritten to what the operator's run left; `D242` rewritten (the re-read first, the fresh listing, `--withhold` on the correction); a dated sentence on `D255` and, where the run showed any, on `D26`; and new rows, ids by the same rule as the decision number, for: the operator's steps after the merge in order, with "the pull request merges" as trigger; Birmingham's `result` read by count where the clerk declares otherwise (vote 7580); badges, city-page counts and search cards computed from merged rows and not rebuilt; votes the old reader never stored in meetings the detection does not name; a roll call by candidate name stored as no vote; and the meeting of 2019-10-22 left with a minutes link to another day's minutes. The session runs every line of the new runbook but the `export` against a throwaway database and records what each printed.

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
    venv/bin/python scripts/reread_minutes_votes.py texts --cache data/minutes_cache/vote-numbers > data/minutes_cache/reread/texts.txt
    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "SELECT count(*) AS votes, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM member_votes mv WHERE mv.vote_id = v.id GROUP BY mv.member_name HAVING count(*) > 1)) AS with_a_member_repeated, max(v.yeas) AS highest_yeas FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL;" > data/minutes_cache/reread/counts.txt
    psql "$DATABASE_URL" -At -c "SELECT v.id, m.external_id AS clip, m.meeting_date, v.yeas, v.nays, v.abstentions, v.result, v.resolution_number, (SELECT count(*) FROM vote_agenda_items vai WHERE vai.vote_id = v.id AND vai.is_active) AS active_links FROM votes v JOIN meetings m ON m.id = v.meeting_id WHERE v.id IN (3688, 4055, 4195, 7580, 8573) ORDER BY v.id;" >> data/minutes_cache/reread/counts.txt
    venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham --out data/minutes_cache/reread/detect.txt
    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --delay 2.0 | tee data/minutes_cache/reread/fetch.txt
    venv/bin/python scripts/reread_minutes_votes.py dry-run --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/reread/dry-run.txt --passages data/minutes_cache/reread/passages.jsonl
    venv/bin/python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219 > data/minutes_cache/reread/remove-1219.txt

The `cp` source is where the runbook `docs/runbooks/birmingham-vote-numbers.md` says the last plan's cache is; the author did not open it. If it is gone, the `texts` line has nothing to read and the fetch asks the city for every detected meeting, two seconds apart. The `railway` line and the `PGOPTIONS` line are the ones the last plan's read-only runs used; the author ran neither. The first `psql` statement is expected to print `10246|147|3063` if production is as the operator read it on 2026-12-25. The `remove` line exits 1 when the meeting cannot be removed by the rule; its output is kept either way.

## Validation and Acceptance

### M1

The first command of Concrete Steps, on `tests/unit/test_minutes_parser.py` and `tests/services/test_vote_number_recovery.py`, prints `rc=0` and `103 passed` (21 in the first file: its 9 and the 12 new functions; 82 in the second). Before the code change, with the tests committed, the same line prints `rc=1` with eleven of the twelve new tests failing (`test_names_wrapped_over_two_lines_and_an_abstention_are_read_as_before` passes before and after) and the restated recovery test failing. `./tools/verify` exits 0.

### M2

`tests/services/test_minutes_reread.py` collects 6 and passes. In `test_texts_counts_each_kind_and_the_check_line`, a cache holding forms A, D and G as three files prints the totals `texts=3 first reading=6 tally rule=7`, `same=2 tally differs=2 text only=2 no longer read=0 added=1` and `block-pattern votes of one tally read differently=0` (worked from the mapping run in Artifacts and Notes: A gives one `tally differs` and one `text only`; D two `same`; G one `tally differs`, one `added` and one `text only`). `venv/bin/python scripts/reread_minutes_votes.py detect` exits 2 naming `--city`. `./tools/verify` exits 0.

### M3

`tests/services/test_minutes_reread.py` collects 17 and passes; `tests/services/test_vote_number_recovery.py` still prints `82 passed`. The dry-run test shows the script's last line `nothing written` and unchanged row counts in `votes`, `member_votes` and `vote_agenda_items`. `./tools/verify` exits 0.

### M4

`tests/services/test_minutes_reread.py` collects 27 and passes. `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` shows, in order: `nothing written`; one meeting written; the other written; `nothing to do`; `stored tally is not its own text's=0`; and the recovery's dry run finding the corrected vote. `test_apply_writes_at_most_five_statements_a_meeting` shows five or fewer. `./tools/verify` exits 0.

### M5

`tests/services/test_minutes_reread.py` collects 34 and passes; `tests/services/test_vote_numbers.py` collects 26 and passes, and `test_the_correction_without_withhold_prints_as_before` shows the eight totals lines of today's output unchanged. `./tools/verify` exits 0.

### M6

`docs/runbooks/birmingham-votes-reread-reading.md` exists, and the number of its lines beginning `- vote ` or `- new vote ` equals the number of lines `wc -l` prints for `data/minutes_cache/reread/passages.jsonl`; `venv/bin/python -c "from pathlib import Path; from docket.services.vote_number_recovery import read_withheld; print(len(read_withheld(Path('docs/runbooks/birmingham-vote-numbers-withheld.md'))))"` prints 2 plus the number of `withhold` lines the session added (2 at authoring: the author ran it and it printed `2`). Surprises & Discoveries holds the totals as printed, the check line, the comparison with the operator's figures, and the quoted lines of votes 4195, 7580 and 8573, the four consent rows and clip 1219. `./tools/verify` exits 0.

### M7

`ls docs/runbooks/birmingham-votes-reread.md` prints the path; `grep -c 'minutes_reread' ARCHITECTURE.md docs/specs/votes.md` prints a line count of at least 1 for each file; `grep -n '^| D254 ' docs/DEBT.md` prints nothing or a row that names the operator's steps and no longer says the parser reads two votes as one; the row for the operator's steps lists them in order with "the pull request merges" as its trigger; the new runbook names `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` and `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing`, and both pass. The plan is not moved to `plans/completed/` and no closing retrospective is written: those are the retro's. `./tools/verify` exits 0.

### Operator, after the merge

None of these is a session's, and none belongs to a milestone's acceptance; M7 writes them into the new runbook and one debt row. In order, from the main checkout on a clean `main` that holds the merge, never on the worker: copy the cache from this worktree; `detect`; `fetch`; `dry-run` with `--withhold` and `--not-its-minutes 1219`, compared with the read-only run's `dry-run.txt` by `diff`; read `docs/runbooks/birmingham-votes-reread-reading.md` for any `stop` line and leave that meeting out with `--clip`; `apply`, then `apply` again expecting `nothing to do`; `detect` again expecting no suspect outside the meetings left out; `remove --clip 1219` as a dry run, then with `--apply --save <file>`; the next day, after the worker's `vote_matching` task, the links of the corrected and new votes read against the dry run's `next match`; then the steps of `D242` with a fresh listing and `--withhold` on the correction. A deploy of the worker is needed for new meetings to be read by the fixed reader and is the operator's, by `scripts/deploy.sh`; the re-read itself runs from the checkout and needs none.

## Idempotence and Recovery

`detect`, `texts`, `fetch`, `dry-run` and `remove` without `--apply` write nothing to the database and can be run any number of times; `fetch` asks the city only for meetings the cache holds neither a text nor a skip file for. `apply` writes one meeting per transaction, so a run stopped part way leaves whole meetings written, and running it again writes the rest: a corrected row then reads `unchanged`, and a row another hand changed since the plan was read is left alone by the statement's own condition. The undo of an `apply` is by the saved dry-run listing, which holds each corrected vote's old counts, old number and hidden links; the old member rows of a merged vote are words of the minutes and are not worth restoring, and the runbook says so. The inserted votes are undone by deleting them by id from the saved apply output. `remove --apply` writes the rows it deletes to its `--save` file first; restoring them is by hand from that file.

A milestone session that cannot finish splits its Progress entry in place (completed and remaining), records the split in the Decision Log, and stops; it never rewords an entry's text. Test databases are built with `tools/test-db --suffix <s>` and dropped with `--drop --suffix <s>`; nothing is left in the tree but committed files and the ignored `data/minutes_cache/`.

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

### The prototype of the tally rule

As the author ran it. `mp` is `docket.analysis.minutes_parser`.

    AYES = re.compile(r"\bAyes?:", re.I)
    NAYS = re.compile(r"\bNays?:", re.I)
    PREAMBLE = re.compile(r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)[:\s]*\Z", re.I)
    LINE = re.compile(r"\s*([^\n]+)\n")
    ABSTAIN = re.compile(r"\s*Abstain(?:ing|ed)?:\s*([^\n]+)\n", re.I)
    NAME = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")

    def only_names(s):
        toks = [t.rstrip(",.") for t in re.split(r"[,\s]+", s.strip()) if t]
        return bool(toks) and all(NAME.match(t) for t in toks)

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
                if (len(between) == 1 and not text[r.end():nays.start()].strip(" \t")
                        and only_names(text[label.end():r.start()])):
                    ayes_end = r.start()
                else:
                    continue
            line = LINE.match(text, nays.end())
            if line is None:
                continue
            end = line.end()
            abstain = ABSTAIN.match(text, end)
            if abstain:
                end = abstain.end()
            pre = PREAMBLE.search(text, max(0, label.start() - 300), label.start())
            start = pre.start() if pre else label.start()
            ayes = mp._parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
            nays_names = mp._parse_vote_names(line.group(1).strip().rstrip(","))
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

In `src/docket/analysis/minutes_parser.py`, `_parse_votes(text) -> list[ParsedVote]` reads the `Ayes:` labels of the text (the word `Aye` or `Ayes` and a colon, any case) in order. For a label that does not lie inside a tally already read: the next `Nays:` label after it ends its ayes; with no `Nays:` label after it there is no vote. If another `Ayes:` label stands between the two, there is no vote from this label, unless there is exactly one such label, only spaces or tabs stand between it and the `Nays:` label, and the text between the two `Ayes:` labels is only names (every token split on commas and white space is name-shaped); then the ayes end at the repeated label. The nays are the text after the `Nays:` label with leading white space skipped, line ends included, up to the end of that line, which must end in a line end; an `Abstain:`, `Abstaining:` or `Abstained:` line directly after is read the same way. Names are read from each text by `_parse_vote_names`, unchanged. A tally with no aye and no nay is no vote. `block_start` is the start of a preamble phrase ("the vote was as follows" or "upon the roll being called", any white space between the words) when only colons and white space stand between it and the label, else the label's start; `block_end` is the end of the last line read. `context`, `raw_text`, `is_likely_consent` and `result` are computed from `block_start` and `block_end` as `_build_vote` computes them today from the match's start and end; `resolution_number` is `own_number(text[:tally_end])`.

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
    def apply_reread(slug: str, plan: dict) -> dict: ...
    def plan_removal(slug: str, clip: str) -> dict: ...
    def apply_removal(slug: str, clip: str, save_path: Path) -> int: ...

`not_its_minutes` arrives in M5; before that the parameter does not exist. An unknown city raises `ValueError`, which the script turns into exit 2, as the recovery's script does.

Pairing a stored vote. Within one meeting, with `new` the votes of `parse_minutes(text)` and `first` those of `votes_as_first_read(text)`, texts compared with white space collapsed (`_norm` of the recovery). Step one: stored rows and `new` votes that share a text are paired, in order (stored rows by the number at the end of `external_id`, then id; parsed votes in list order), when there are as many of one as of the other; a stored row so paired is `unchanged` when its three counts and its member rows (the multiset of name and position) are what `raw_votes_from_parse` gives for that vote, and `tally corrected` when they are not. Step two: the stored rows left are paired the same way with `first` votes; such a row becomes the `new` vote at the same `tally_start`: `tally corrected` when counts or member rows differ, `text corrected` when only the text does; `left alone, no Nays line of its own` when no `new` vote stands at that label; `left alone, already stored as vote <id>` when that `new` vote was claimed by another stored row. Step three: stored rows still unpaired are `left alone, not found in the minutes`. Votes of `new` claimed by no stored row are `new`, in document order.

Links. For a `tally corrected` vote, with the vote as it will be stored (its new `raw_text`, `match_context` and number): a link with `is_manual` is `manual`; a link not `is_active` is `inactive`; neither is touched. Of the active links that are not manual: when `_classify_vote` calls the vote `consent_block`, those with `association_type` `consent_named` or `consent_implicit` are kept and the others are to deactivate; when it calls the vote `substantive`, the link to the item the first answering tier names (the four tier functions, in the order `_match_substantive` tries them, with the surnames of the council on the meeting's day as `list_links` in the recovery reads them) is kept and the others are to deactivate. `text corrected` and `unchanged` votes keep every link.

### The script

`scripts/reread_minutes_votes.py`, with subcommands `texts`, `detect`, `fetch`, `dry-run`, `apply` and `remove`, its docstring giving every printed line as `scripts/recover_vote_numbers.py` does. `--city` is required by all but `texts`; `--cache DIR` by `texts`, `fetch`, `dry-run` and `apply`; `--clip N` may be repeated; `--not-its-minutes N` may be repeated (M5).

`texts` prints one line for each text where not every vote is `same`, then three totals lines:

    clip 1152: first reading=41 tally rule=43 same=38 tally differs=1 text only=1 no longer read=0 added=3
    texts=<n> first reading=<n> tally rule=<n>
    same=<n> tally differs=<n> text only=<n> no longer read=<n> added=<n>
    block-pattern votes of one tally read differently=<n>

(the first line's figures are an example of the form, not a reading).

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
    stored votes=<n> unchanged=<n> tally corrected=<n> text corrected=<n> new votes=<n>
    left alone=<n> (no Nays line of its own=<n>, already stored as another vote=<n>, not found in the minutes=<n>)
    numbers of corrected votes: kept=<n> changed=<n> set to NULL=<n> set from NULL=<n> withheld by a written ruling=<n>
    links of corrected votes: kept=<n> to deactivate=<n> manual=<n> inactive=<n>

(the last line arrives in M4, and the two `shares` figures in M5, where before they are absent), then for each meeting `<date> clip <clip>: <state>` and under it one line for each vote that is not `unchanged`:

    vote 7580: tally corrected 17-0-0 passed -> 0-9-0 failed; number 1954-13 -> 1953-13; links kept 0, to deactivate 1 (item 123 by resolution_number); next match none
    vote 4055: text corrected
    new vote after vote 7580: 9-0-0 passed; number 1954-13; next match item 77 by resolution_number
    vote 99: left alone, not found in the minutes
    vote 4195: tally corrected 47-0-0 passed -> 8-0-0 passed; number 2236-18 -> NULL, withheld by a written ruling; links kept 0, to deactivate 0

and last `nothing written`. A number with several headings prints `-> NULL (53 headings in its passage)`. `--passages FILE` saves one JSON object per line for each vote printed: `id` (null for a new vote), `after_id`, `clip`, `meeting_date`, `kind`, `stored` and `read` (the three counts and the result), `ayes`, `nays`, `abstentions` (the names read), `tally_text` (the minutes from `tally_start` to `block_end`), `motion` (the last 400 characters of the vote's own passage), `headings`, `number_old`, `number_new`, `spanned` (how many `Ayes:` labels the stored block held), `links` (each with `item_id`, `item_number`, `title`, `match_method`, `association_type`, `is_active`, `is_manual` and `verdict`) and `next_match`.

`apply` prints the same listing and then, in place of `nothing written`, one line `clip <clip>: corrected=<n> added=<n> links deactivated=<n>` for each meeting written and last `meetings written=<n> votes corrected=<n> votes added=<n> links deactivated=<n>`; when the listing holds no corrected vote, no new vote and no link to deactivate, it writes nothing and its last line is `nothing to do`.

`remove --clip N` prints one line for each vote, `vote 3688 = vote 4055 of clip <c> (2019-01-22); member rows <n>; links <n> (active <n>, manual <n>)`, then `votes=<n> all word for word those of clip <c>` and `nothing written`; refused, it prints why and exits 1. With `--apply --save FILE` its last line is `removed=<n>`; `--apply` without `--save` exits 2.

## Revision note

2026-12-25, authored by Claude through `cycle-plan` from the operator's goal (pay debt row `D254`) and a scope brief written by a read-only agent; the brief is folded into Purpose and Context and is not committed as a file. Deliberately left out, as the brief's out-of-scope list has it: running any step of `D242`, any production read or write, or any request to the city from a session; storing or showing a roll call by candidate name as a vote; reading the clerk's declaration for Birmingham's `result` (vote 7580 becomes `failed` by count); flagging or changing a member the clerk printed twice; finding the right minutes for the meeting of 2019-10-22; `D255`'s rule for several headings and widening the heading forms; showing `motion_text` or `declared_text` on Birmingham item pages; rebuilding badges, city-page counts and search cards; and repairing `scripts/backfill_vote_context.py`. Also left out by the author: re-reading meetings the detection does not name (votes the old reader never stored there stay unstored), and a date read from the minutes' own heading. One default of the brief was changed, with the reason in the Decision Log: another meeting's minutes are recognised by word-for-word stored votes and the operator's naming, not by a printed date.
