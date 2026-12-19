# Item summaries say only what the item's own text says, and we can measure it

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

Every agenda item on docket.pub carries a headline and a "why it matters" line written by a language model. On 2026-12-18 the operator had those lines graded for ten Birmingham City Council meetings against the city's agenda PDFs and official minutes (`docs/research/2026-12-18-summary-comparison/`). About a fifth to a quarter of the items carried detail the source does not hold ("abandoned", "sole-source", a household count), some wrote a first reading or a grant application as a thing done, some called a ceiling or a running total new spending, some stated a total the model had added up wrongly, and a few were visibly cut off in mid-phrase. The model was shown only the item's title and description, and the prompt's own examples of good output contained invented specifics of exactly the kinds that turned up.

After this plan, an item's headline and "why it matters" say only what the item's own title and description say, and the operator can measure whether that is so. Seven things change (as revised on 2026-12-18 after a team review; the Revision note at the foot says what moved). The two Stage 2 prompts lose every example with an invented specific and gain rules that leave out what the text does not give, keep the stage the text states, and name what an amount is; the Stage 1 prompt stops guessing how a purchase was made. An item whose only text is a short title (no description, and a title under 100 characters) gets a plain restatement as its headline and no "why it matters"; a longer caption held in the title alone is treated as the item's text, like any other. A headline or "why it matters" that is too long is sent back to the model once and is never cut. Code checks every dollar figure in the two lines against the item's text and sends a failure back once; a second failure shows the city's own title in place of a headline, and such an item still reaches the meeting summary's input, by its title. The same check refuses a line that still holds one of the prompt's bracketed placeholders. The batch path chooses the upcoming or completed voice by the meeting's date, as the daily worker already does, and tells the model the city's name. A CivicClerk item's description is stored whole and no longer cut at 300 characters (this is for the CivicClerk cities such as Mobile; Birmingham's adapter never cut). A checked-in golden set of the cases the research names, with control items beside them so that a prompt which has become too timid shows as well, and a command the operator runs with `--limit`, write the old and the new output side by side with a count per kind of fault.

How someone sees it working. In this repository, `./tools/verify` runs new tests that fail on `origin/main` today and pass after: the two prompts hold none of "Sole-source:", "abandoned house", "use-of-force claim", "~3,400 households", "summer 2027"; a title-only item validates with a headline and no "why it matters" and its card renders; an over-length headline produces a second model call and never a shortened string; a headline carrying a dollar figure the item's text lacks is retried once and then replaced by the city's title; the batch request for an upcoming meeting carries the upcoming prompt; a 500-character CivicClerk description comes back 500 characters long. `venv/bin/python scripts/golden_summaries.py check` prints the size of the golden set. After the operator's steps, which are not this plan's sessions' (Validation and Acceptance, The operator's steps), the cards of the ten Birmingham meetings of 2026-09-01 to 2026-12-15 no longer show the named faults.

Two things the operator should know before reprocessing anything, both read from production on 2026-12-18 (Surprises & Discoveries has the figures). First, the plan as first authored said nearly every Birmingham card would lose its "why it matters" line, on the belief that Birmingham items have no description. That belief was wrong: all but one meeting's items carry a description that repeats the caption and adds who submitted it, and the one meeting without descriptions holds captions of 200 characters and more. With the rule cut at 100 characters, one item in the seventeen meetings of the date range is title-only, and no card loses its line by the code rule; the prompt's rule (null when the text gives no consequence) is what governs the rest, and the golden comparison shows its effect side by side. Second, 115 of the 273 stored lines that carry a dollar figure would fail the strict dollar check today, most by dropping cents or rounding to thousands. The new prompts forbid both, but the retry and fallback rates of the real comparison (the operator's step 2) are the evidence that decides whether the strict rule ships as written.

## Progress

- [x] (2026-12-19 05:07Z) M1: both Stage 2 prompts in `src/docket/ai/rewrite.py` hold placeholder examples and the only-what-the-text-says rules, the Stage 1 prompt in `src/docket/ai/extraction.py` returns procurement_method "unknown" unless the text states the method, and an item whose only text is its title is stored with a headline and no why_it_matters, which `ItemRewrite` and the card accept; the new unit tests pass and `./tools/verify` passes.
- [x] (2026-12-19 05:25Z) M2: an over-length headline or why_it_matters is rejected and Stage 2 is asked once more with the failure stated, on the worker path and the batch-ingest path through one shared function; nothing is cut; a second failure stores no headline and no why_it_matters with the reason in `score_overrides`; `_truncate_overlong_strings` is gone; `./tools/verify` passes.
- [x] (2026-12-19 05:40Z) M3: every rewrite's dollar figures are checked in code against the item's title and description by `src/docket/ai/rewrite_guard.py`, a figure the text does not hold is one more reason for the single retry, and a second failure stores the title-only fallback with the reason; `./tools/verify` passes.
- [x] (2026-12-19 05:49Z) M4: the batch path chooses the Stage 2 voice by meeting date as the worker does and stores the voice and version of the prompt it sent, `src/docket/ai/batches.py` reads its API key through `docket.config`, and the CivicClerk adapter returns an item's description whole, which `docs/specs/civicclerk-ingest.md` says; `./tools/verify` passes.
- [x] (2026-12-19 06:29Z) M5: the golden set `tests/fixtures/golden_summaries/cases.json` holds the cases the two research documents name, and `scripts/golden_summaries.py` checks it, captures each case's item from a database, and with `--limit` writes old and new output side by side with a count per failure type, proved on stubbed model calls; `./tools/verify` passes.
- [x] (2026-12-19 06:37Z) M6: the close: the three prompt versions each rise by one, `docs/specs/item-summaries.md` states the item pipeline's behaviour and is listed in `docs/specs/index.md`, `docs/birmingham/04-ai-summaries.md` agrees with it, the durable decisions are graduated to `docs/decisions/`, and `docs/DEBT.md` holds the operator's steps and the rows this plan answers; `./tools/verify` passes.

## Surprises & Discoveries

As authored on 2026-12-18, nothing has been executed, so no milestone has surprised anyone yet. Three things the author found while reading are recorded here because they shaped the plan.

- Observation: the existing dollar reader cannot serve as the guard, because a figure it does not read would pass unseen.
  Evidence: run by the author in this worktree on 2026-12-18, `docket.analysis.structured_facts.extract_dollar_amounts` returned `[]` for `"$1.15M"`, for `"$20k"` and for `"costs $1.2 billion"`, and `[1300000.0]` for `"East Side Park gets $1.3M boost"`. The research names "City funds violence intervention program $1.15M" as a faulty headline; that reader sees no figure in it.
- Observation: the worktree has no `.env` and so no database of real rows; the golden set's item texts cannot be read by the author or by a milestone session.
  Evidence: `ls -a` at the worktree root on 2026-12-18 lists `.env.example` and no `.env`. The research documents quote the site's faulty lines but not the agenda captions they were written from.
- Observation: the database already refuses a headline longer than 80 characters, so the city's title cannot be stored in `headline` as a fallback without cutting it.
  Evidence: `src/docket/migrations/020_raise_headline_caps.py` adds `chk_headline_length CHECK (headline IS NULL OR length(headline) <= 80)` and `chk_why_it_matters_length` at 280.

Added on 2026-12-18 by the revision that followed the team review. The reviser (Claude, in the operator's interactive session, at the operator's instruction) read production read-only through the Railway CLI, with `default_transaction_read_only=on`; the statements are in Artifacts and Notes, What production held on 2026-12-18. The second observation above (no database of real rows from the worktree) stays true of a factory session, which has no such access.

- Observation: Birmingham items do have a description. The authoring assumed none (the first Decision Log entry and the Purpose's old last paragraph), and the team review argued from the same assumption.
  Evidence: of 1,149 `completed` Birmingham items with a meeting date from 2026-09-01 to 2026-12-15, 75 have an empty description, and all 75 are the one meeting of 2026-10-20. Every one of the other 1,074 descriptions contains the first 80 characters of its title: the description is the caption again with "(Submitted by ...)" and "(Recommended by ...)" after it. Of the 74 no-description items that have a headline, 73 have a title of 200 to 399 characters and one a title of 60 to 99.
- Observation: the date range 2026-09-01 to 2026-12-15 holds seventeen council meetings, not ten, so the reprocessing statement as first written (`BETWEEN`) would have re-queued 1,149 items where the plan meant the ten graded meetings.
  Evidence: the per-meeting count in Artifacts and Notes lists seventeen meetings; the ten graded dates hold 723 `completed` items (331 on the five minutes-test dates, 392 on the five agenda-test dates; the research counted 325 and 388).
- Observation: the strict dollar check would refuse 42 per cent of today's lines that carry a figure, so the retry is not a rare path.
  Evidence: a scratch reader written to the rule in Interfaces and Dependencies (not committed) was run over the 712 items of the ten graded meetings that have a headline: 273 lines carry a figure, 115 carry one whose value the item's text does not hold, 98 of those in the headline. The first fourteen were all of two kinds: cents dropped or rounded to the dollar (`$14,962` for `$14,962.36`, `$3,897` for `$3,896.60`) and thousands (`$125K` for `$125,650.00`). The golden capture's "old" column reproduces the count on the captured items.
- Observation: the forms the review feared the reader would miss are nearly absent from these meetings, and none of today's lines holds a bracket.
  Evidence: over the same 712 items, no dollar sign in the item text or in the stored lines lacks a number after it; one item gives an amount in words without a dollar sign ("31,000 dollars"); the stored lines write ranges with a dollar sign on both ends (`$999–$9,999` in shape) and one figure as `$99,999/year`; no stored line contains `[`. 30 lines sit at or one character under a length cap.
- Observation: a short caption with a description is not title-only by any test on columns, and it is where today's invented lines about sparse items are.
  Evidence: the twelve shortest titles are the 71- and 72-character "A Resolution approving the itemized (or advanced) expense accounts of city employees." Their stored lines include "improving cash flow for employee reimbursements" and "from the general fund", which the caption does not say. Each has a description (the caption and its submitter), so the code rule does not reach them; the prompt's null rule must, and golden case `sparse-expense-accounts` measures it.
- Observation: Stage 1 hands Stage 2 a count, and the batch-ingest retry can stop a whole batch.
  Evidence: `StructuredFacts` in `src/docket/ai/extraction_schema.py` has no dollar field but has `parcels_affected`, a count the Stage 1 model makes, and `build_user_message` in `src/docket/ai/rewrite.py` prints the facts as JSON beside the line `Dollar amount: <agenda_items.dollars_amount>`, the regex-read figure. In `ingest_batch` (`src/docket/ai/batch_ingest.py`) only `AIPermanentRowError` is caught per row; the Stage 2 client is built with `max_retries=0`, so a rate-limit error raised by the live retry leaves the loop, the batch stays un-ingested, and the next poll starts it again from its first row.

Added by the session of M1 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: the rule block as the plan gives it, word for word, breaks two of the phrases M1's test looks for across a line: "Never" ends one line and "round" begins the next, and "not a" and "source" likewise.
  Evidence: the block's lines "Write each dollar figure with exactly the value the text gives. Never" and "round a figure and never drop its cents" in Interfaces and Dependencies. A test of `phrase in prompt.lower()` fails on the block as written; the test reads the prompt with white space collapsed (Decision Log).
- Observation: one clause of `apply_title_only` cannot be told from its absence by any test: the `rewrite.is_substantive` condition.
  Evidence: of 22 removals made one at a time on an in-memory copy of the source (Artifacts and Notes, M1), 21 failed at least one test and this one failed none (`150 passed`). A rewrite that is not substantive already has `why_it_matters` None by `ItemRewrite`'s validator, so setting it to None again changes nothing. The clause is kept because the plan's text of the function states it and because it leaves a procedural rewrite the same object.
- Observation: both prompts now hold the bracketed spans `[]` (in "Set suggested_badge_slugs = []") and `[brackets]` beside the placeholders, which M3's test of `placeholder_brackets` over every span of the prompts will meet.
  Evidence: `re.findall(r"\[[^\]]*\]", prompt)` run by the session over both prompts printed `'[]'` and `'[brackets]'` in each list.
- Observation: no existing test outside the six files in hand depended on the old examples, on a required `why_it_matters`, or on the description line of an item with no description.
  Evidence: the closing `./tools/verify` passed with no test restated (Artifacts and Notes, M1).

Added by the session of M2 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: a line over its cap hides the cross-field rules from the first validation, so "only length remains" is not known until the fallback payload is validated.
  Evidence: printed by the session, `ItemRewrite.model_validate` on a substantive answer with a 90-character headline and null scores reports one error, `('string_too_long', ('headline',))`, and no assertion: Pydantic does not run the `procedural_consistency` validator when a field has failed. The second validation the Plan of Work asks for (the last payload with both lines set to `None`) is what refuses such a row; `test_overlong_second_answer_with_null_scores_fails_the_row` pins it.
- Observation: most of `ItemRewrite`'s assertions carry no words, so "a validator assertion is stated in its own words" gives nothing for them.
  Evidence: printed by the session, a substantive answer with null scores gives `[('assertion_error', 'Assertion failed, ')]`. The feedback line then reads "the answer's fields contradict each other." followed by the rule; an assertion that has words ("substantive items must have a headline >= 10 chars") is given in them (Decision Log).
- Observation: the batch path repaired literal `'null'` and `'None'` strings before its Stage 2 ladder and the worker path never did; the Plan of Work names only enum coercion for `settle_rewrite`.
  Evidence: `_validate_stage2_payload` at `acbe433` calls `_normalize_string_nulls` before `_coerce_unknown_enums`; `rewrite_item` at the same commit does not. Kept on the batch path only (Decision Log).
- Observation: the acceptance search for the deleted helper covers `tests`, so a test that names the helper to assert it is gone would itself fail the acceptance.
  Evidence: with a test named after the helper, `git grep -c "_truncate_overlong_strings" -- src tests` printed `tests/unit/test_rewrite.py:3`. The test now asserts that no name holding "truncat" is left in the three modules, and the search prints nothing.
- Observation: the over-length headline the old worker-path test used is 96 characters, where its comment said 95.
  Evidence: the session's first run of the restated test failed `assert 96 == 95` on `len(OVERLONG_HEADLINE)`; the test and its expected sentence ("headline is 96 characters; the limit is 80.") were corrected before the code commit.
- Observation: a bare `?` passes through psycopg2 in `MEETING_ITEM_ROWS_SQL` as the Plan of Work expected; `jsonb_exists` was not needed.
  Evidence: the two meeting-summary input tests run the statement with a parameter and pass (Artifacts and Notes, M2).
- Observation: `python -m docket.ai.cli --process-batches` prints its own summary line from `IngestSummary` and does not print the fallback count.
  Evidence: `src/docket/ai/cli.py` lines 250 to 256 print `items_succeeded`, `items_errored` and `items_skipped`. The Plan of Work names `ingest_batch`'s result and `poll_and_ingest`'s log line, which now carry the count, and `IngestSummary.items_fell_back` holds it; the CLI's line is left as it was.

Added by the session of M3 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: the reader and the wiring passed every new test on the first run of the code, so the failing-first commit alone showed little about which rule each test holds; the removal check found eight of 48 removals that no test failed.
  Evidence: Artifacts and Notes, M3. Six of the eight got an assertion (spaces after the dollar sign, the comma dropped before the comma-cents test in both of its forms, the look-behind of an amount in words, its letter case, the place of a bare dollar sign among the figures, and the check of an answer that needed enum coercion). Two cannot be told from their absence: the reader's condition that comma-cents is read only in a number with no decimal point (the number pattern allows no comma after a decimal point, so a number with a point never ends in a comma and two digits), and `_text_problems`' test that the answer is substantive (a procedural answer has no headline and no `why_it_matters`, so there is nothing to check).
- Observation: an answer that is too long is not checked for figures or brackets at all, because the two checks run on an answer that validated.
  Evidence: read from `_examine` in `src/docket/ai/rewrite.py`: `_text_problems` is called only where `ItemRewrite.model_validate` returned. A first answer with an over-length headline that also carries an unsupported figure is sent back for its length alone; if the second answer is short enough and still carries the figure, it takes the fallback for the figure (`test_length_first_then_a_figure_takes_the_fallback_for_the_figure`). The single retry is not spent twice.
- Observation: `placeholder_brackets` returns spans, so an opening bracket with no closing bracket after it is not refused, where the Decision Log's entry on brackets says "a line that contains a square bracket is refused".
  Evidence: `placeholder_brackets("an opening [ alone")` returns `[]` (a case of `test_a_span_runs_to_the_next_closing_bracket`). Interfaces and Dependencies gives the contract ("every span of `text` from a `[` to the next `]`") and the session kept to it; every placeholder of the two prompts is a closed span (33 in the completed prompt and 28 in the upcoming one, counted by the session, each returned by the function).
- Observation: the tests of `tests/integration/test_pipeline_e2e.py` never run the real `rewrite_item`, so its "$75K" headline needed no change to any item text.
  Evidence: the file's own docstring says it replaces `docket.ai.pipeline.rewrite_item` by monkeypatch, and the run with the guard in place passed with that file untouched (Artifacts and Notes, M3). The Plan of Work said the item text must hold $75,000 "wherever the real `rewrite_item` runs under a stubbed client"; that is nowhere in that file. No test outside the three files in hand had to be restated.
- Observation: the existing reader does read "$792K" (it misses "$1.15M" and "$20k", as the author found), and the city page's tolerant check accepts that headline over a text that gives $792,237.
  Evidence: printed by the session: `extract_dollar_amounts("Paving contract for $792K")` gave `{792000.0}`, `extract_dollar_amounts("Program costs $1.15M")` gave `set()`, and `passes_dollar_check("Paving on two streets, $792,237 and a contingency of $10,000", None, "Paving contract for $792K", 792237)` gave `True`. The test of the two rules side by side asserts both.

Added by the session of M4 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: the Plan of Work's sentence for the spec's Known limits and M4's acceptance search cannot both be met word for word.
  Evidence: the Plan of Work gives "an item stored before this change keeps its description as cut at 300 characters", and the acceptance says `git grep -n "cut at 300" -- docs/specs/civicclerk-ingest.md` prints nothing. The sentence was written with other words (Decision Log) and the search prints nothing.
- Observation: six tests of `tests/unit/test_batch_ingest.py` hand `ingest_batch` its `ai_batches` row as a mocked tuple of three values, so adding `submitted_at` to that SELECT changes all six; the session's search found five and the first run of the code found the sixth.
  Evidence: `grep -rn "fetchone.return_value = (4" tests/` printed five lines, restated in the commit that holds the tests failing (`66224e1`); `test_ingest_batch_short_circuits_when_already_ingested` builds its tuple over several lines and failed the first run with the code in place (`1 failed, 164 passed`, a tuple of three unpacked into four names). It gained the fourth value in the code commit. No assertion changed.
- Observation: four of the five `submit_batch` tests that patched `os.environ` pass with the old code after being restated to patch `docket.config.ANTHROPIC_API_KEY`, so the restated patch alone shows nothing about where the key is read.
  Evidence: `tests/conftest.py` line 72 sets a dummy `ANTHROPIC_API_KEY` in the environment for every test, so the old `os.environ['ANTHROPIC_API_KEY']` found one. What tells the two readings apart is the assertion `mock_cls.assert_called_once_with(api_key='test-key')` in `test_submit_calls_batches_create_with_correct_requests` and the test with the config value `None` and a key in the environment; the removal `submit-key-from-environ` failed both.
- Observation: no test outside the five files in hand calls `ingest_batch`, `iterate_pending_items` or `build_stage2_request` in a way the change reaches.
  Evidence: `grep -rln "ingest_batch\b" tests` printed `tests/unit/test_batch_ingest.py` only, and the closing `./tools/verify` passed with no other test restated (Artifacts and Notes, M4).

Added by the session of M5 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: patching `cache_put` to raise does not show that the cache was written, because both stages swallow an error from it.
  Evidence: `extract_facts_for_item` and `rewrite_item` wrap `cache_put` in `try`/`except Exception` and log a warning (a database fault must not drop an answer already paid for). The Plan of Work asks for `cache_get` "patched to raise if called"; with `cache_put` patched the same way, the two removals that write the cache with `use_cache=False` failed no test (`192 passed`). The tests' stub now also records each touch and fails when its block is left; the same two removals then failed 19 and 16 tests.
- Observation: the tests passed on the first run of the code, and the removal check found eight of 97 removals that no test failed.
  Evidence: Artifacts and Notes, M5. Seven got an assertion; the eighth was a clause that cannot be told from its absence and was taken out of the code (Decision Log).
- Observation: a control may carry a "why it matters" on a title-only item, because the controls' rule names three computed checks and `why_on_title_only` is not one of them.
  Evidence: the test seed's appointments ("Appointment of Member 0", no description, the stored why "Fills a seat.") are chosen as controls and `check_text` returns `['why_on_title_only']` for their stored lines; the session's first run of the test, which expected no computed type at all, failed on exactly that. The comparison counts the type on a control's new lines, where code has removed the line.
- Observation: the twenty-fifth case comes from neither test, and the file shape gives `test` two values.
  Evidence: Interfaces and Dependencies says `test` is `agenda` or `minutes` and lists `sparse-expense-accounts` as "A and S", read from production. The file gives it a third value (Decision Log).
- Observation: the comparison is not the worker's whole pipeline, in one respect that changes a count.
  Evidence: `_rerun_from_stage2` in `src/docket/ai/pipeline.py` calls `rewrite_item` a second time, with an override instruction, when `reconcile_stages` finds that Stage 2 called an item procedural against Stage 1's facts. Interfaces and Dependencies gives `run_item` as Stage 1 and Stage 2 through the two functions, and it is built so; an item the worker would ask about again is counted `marked_procedural` (for a control, `became_procedural`) after one Stage 2 answer.
- Observation: loading the service imports the AI package, which builds the Anthropic clients, and `check` still runs with no key.
  Evidence: `docket.services.golden_summaries` imports `docket.ai.rewrite_guard`, and `src/docket/ai/__init__.py` imports the worker. With `ANTHROPIC_API_KEY` unset in the shell and no `.env` in the worktree (`env | grep -c ANTHROPIC_API_KEY` printed 0), `venv/bin/python scripts/golden_summaries.py check` printed its line and exited 0.
- Observation: a capture that finds nothing writes the checked-in file back byte for byte.
  Evidence: on a throwaway database (the seeded city `birmingham`, no meetings) and a copy of the file, `capture --city birmingham --cases <copy>` printed `not found <id>` for each of the 25 cases and exited 0, and `cmp` of the copy against `tests/fixtures/golden_summaries/cases.json` reported no difference. So the operator's commit after the real capture shows only the items.

Added by the session of M6 (2026-12-19 UTC; Claude, a `cycle-run` milestone session).

- Observation: no test pins any of the three version numbers, as the author's search said.
  Evidence: the closing `./tools/verify` passed with the versions at 5, 101 and 2 and no test restated; its totals are M5's to the test (`4498 passed, 5 skipped, 4 xfailed`, `1216 passed`). The one line a search for a pinned number printed, `tests/unit/test_list_agenda_items.py:720` (`assert v3.ai_extraction_version == 1`), reads a value the test itself stored.
- Observation: the closing sentence of `docs/specs/index.md` never held the words "AI pipeline", which the Plan of Work says to remove from it.
  Evidence: the sentence reads "Present-tense behaviour specs do not exist yet for the areas `D9` in `docs/DEBT.md` lists, except ..." and names only the exceptions; `D9` holds the list. The item pipeline was added as an exception there and `D9` was edited (Decision Log).
- Observation: the golden capture's transaction is not a read-only transaction; it holds two SELECT statements and no write.
  Evidence: `grep -n "readonly\|read_only\|READ ONLY" src/docket/services/golden_summaries.py` printed nothing, and line 333 opens `db_cursor()`. The session's first wording of the spec said "one read-only transaction" and was corrected before it was committed (Decision Log).
- Observation: M6 adds no test and no rule of code, so there is nothing for the removal check of `skills/plan-execute/SKILL.md` to remove; what stands in for it is a check that every path the new documents name resolves.
  Evidence: Artifacts and Notes, M6.
- Observation: after the review record, on 2026-12-19: a row written by the new code cannot be re-queued by setting its status alone. `claim_items_v3_sql` claims a `pending` row only when a stored version is NULL or below the current constant, and a fallback row is stored with the current ones (an upcoming row's 101 is not below 5 either).
  Evidence: the review record's two throwaway-database runs, and `tests/unit/test_requeue_current_version_rows.py`, run on `docket_test_3b0e71c8_requeue`: `3 passed`. Its first test holds that the status-only statement gets only the older-version row claimed; its second that the statement with `ai_rewrite_version = NULL` gets a completed-voice and an upcoming-voice fallback row claimed.

## Decision Log

- Decision: an item is "title-only" when its description and its raw text are both empty after stripping white space, and for such an item code removes `why_it_matters` whatever the model returned; the prompt and the user message also say so.
  Rationale: the goal's second point needs a rule a test can state. Deciding it in code makes the result certain; telling the model as well makes its headline a restatement. The only title-only items that reach Stage 2 are those the title fallback of decision `0017` lets through (a title of 60 characters or more), so this is nearly every Birmingham item; the Purpose says so.
  Date/Author: 2026-12-18, plan author (Claude, `cycle-plan`).
  Superseded on 2026-12-18, before any milestone ran, by the decision below headed "title-only also needs a short title". The definition gained a length test and the claim about Birmingham was wrong (Surprises). The original text stands as the record.
- Decision: the fallback after a second failure stores `headline` NULL and `why_it_matters` NULL, keeps the model's two scores and badge suggestions, and writes the reason under the key `text_fallback` in `score_overrides`; it is not a model-written restatement.
  Rationale: after two failed answers there is no model text left to trust, and the database refuses a headline over 80 characters, so the city's title cannot be copied into the column without cutting. With `headline` NULL the card and the item page already print `item.title`, whole. The scores are the model's reading of the item, not text shown as fact, and the floors still bound them. `score_overrides` is written in the same UPDATE already, so the reason needs no new column, no migration and no new statement, and the operator can count fallbacks with one query.
  Date/Author: 2026-12-18, plan author.
- Decision: one retry in all per Stage 2 answer, stating every problem found (length, schema assertion, dollar figure); a second answer that is still too long is treated like a second dollar failure and takes the fallback; a second answer that still breaks a schema assertion other than length (missing scores, a headline under 10 characters) fails the row permanently, as today.
  Rationale: the goal says "retried once" for length and "one retry" for the dollar check; two separate budgets would allow three calls and two different second-failure rules. A row with no scores has nothing to store, so that case keeps today's `failed_permanent`.
  Date/Author: 2026-12-18, plan author.
- Decision: "matched strictly" means equal value with no tolerance: every `$` figure in the headline and in `why_it_matters` must have exactly the value of some `$` figure in the item's title or description, where "$4.2M" has the value 4,200,000. The guard has its own reader in `src/docket/ai/rewrite_guard.py` and does not reuse `extract_dollar_amounts`.
  Rationale: a verbatim string match would reject every abbreviated figure and spend the 80 characters on digits; any tolerance would accept rounding, which is what the research found a fuzzy matcher letting through. The existing reader returns nothing for "$1.15M" and "$20k" (Surprises), and a guard must fail closed. The guard is modelled on `src/docket/ai/transcripts/guard.py` in shape: a pure module that normalises both sides the same way and returns what it could not find.
  Date/Author: 2026-12-18, plan author.
- Decision: `ItemRewrite` drops the 1,500-character cap on its two rationale fields.
  Rationale: `_truncate_overlong_strings` also cut an over-length rationale, and M2 deletes it. On this path the rationales are read by no one after validation (`finalize_from_rewrite` stores neither), so the cap protects nothing, and keeping it would either fail a row for a string nobody sees or keep one place where code cuts model text.
  Date/Author: 2026-12-18, plan author.
- Decision: the dollar guard does not judge what an amount is. A ceiling or a cumulative total that the text states passes the guard; the prompt's wording is the only control on its role.
  Rationale: the goal excludes amount-role fields and says ceilings, totals and requested amounts are named by prompt rules. Worked on the research's own case in Artifacts and Notes: "East Side Park gets $1.3M boost" passes the guard because $1,300,000 is in the text.
  Date/Author: 2026-12-18, plan author.
- Decision: `ItemRewrite` allows a substantive item with no `why_it_matters` in general, not only for title-only items, and the prompt tells the model to return null when the text gives no consequence it can state without adding to it.
  Rationale: a rule that every substantive item must have a "why it matters" is a standing instruction to invent one. The tool schema `STAGE2_TOOL` already types the field as string or null and is not edited.
  Date/Author: 2026-12-18, plan author.
- Decision: the batch path records which voice it sent by the batch's submit date: `batch_ingest` sets `voice_as_of` on the item view from `ai_batches.submitted_at` (Chicago date), and `select_item_voice` uses that date in place of today when the attribute is set.
  Rationale: a batch is ingested up to a day after it is submitted. If the meeting happens in between, choosing the voice by today's date at ingest would store forward-voice text labelled `completed`, and the worker task `recast_post_meeting_ai`, which re-queues only rows whose stored voice is `upcoming`, would never rewrite it.
  Date/Author: 2026-12-18, plan author.
- Decision: the golden set is checked in as cases without item text, and the operator's `capture` command fills each case's item from the production database and commits the file; the "old" column is the summary stored at capture, and no model is asked for it.
  Rationale: the item texts are in no file of the repository and no session can read production (Surprises). Inventing captions would be the fault this plan exists to remove. The goal says the old-versus-new run is the operator's; capture is its first step and must run before any reprocessing replaces the old lines.
  Date/Author: 2026-12-18, plan author.
- Decision: `docs/specs/operations.md`, `ARCHITECTURE.md` and `AGENTS.md` are not edited by this plan; the new spec `docs/specs/item-summaries.md` owns the golden commands and the reprocessing order, and `docs/specs/index.md` lists it.
  Rationale: one owner per fact. `docs/specs/operations.md` is named by seventeen rows of `docs/DEBT.md` whose triggers concern other work, and a pointer line there would restate what the spec says. The AI pipeline's entry in `ARCHITECTURE.md` already names the Stage 2 rewrite, which the guard is part of.
  Date/Author: 2026-12-18, plan author.
- Decision: debt row `D49` (pin both scores to whole numbers at the next change to the rewrite tool schema) is re-deferred; `D34` is paid for `src/docket/ai/batches.py` only; `D9` is answered for the item pipeline with a spec; `D92` is named and gains no new transaction block.
  Rationale: Context and Orientation, Debt rows this plan accounts for, gives each row's trigger and why.
  Date/Author: 2026-12-18, plan author.

The entries from here to the end of this section were added on 2026-12-18 by the revision that followed the team review (`Team Review: Item Summaries ExecPlan`, a document the operator supplied, not in the repository). Author of each: Claude, revising in the operator's session at the operator's instruction to take the review's suggestions where they hold up. No milestone had run.

- Decision: title-only also needs a short title. An item is title-only when its description and raw text are both empty after stripping white space and its title, stripped, is under 100 characters (`TITLE_ONLY_MAX_CHARS = 100` in `src/docket/ai/rewrite_guard.py`). For such an item code removes `why_it_matters`. A longer title with no description is the city's whole caption and is treated as the item's text.
  Rationale: the review's first finding. The goal's point is that a line about consequences must not be written from nothing; a 300-character caption is not nothing, and the same caption keeps its line when a city's adapter happens to file it under `description`. Production shows the two shapes side by side: the 2026-10-20 meeting stores captions of 200 to 399 characters in `title` alone while every other meeting stores the same kind of caption in both columns. 100 is the review's figure and sits in the empty stretch of the measured lengths (one title of 60 to 99 characters, none from 100 to 199 among the no-description items). The review also proposed measuring the text after removing the submitter note, so that the short expense-account captions would count as sparse; the reviser tried a pattern for it on production and it did not remove the notes as they are stored, so that test is left out, and the prompt's null rule and a golden case cover those items.
- Decision: the dollar check stays strict, with no tolerance for rounding or for dropped cents, and the prompts and the retry text say so in words; whether it ships that way is decided on the real comparison's retry and fallback rates.
  Rationale: the goal says "matched strictly", and `$3,897` for `$3,896.60` is a figure the text does not give. But 42 per cent of today's lines with a figure would fail (Surprises), so the review's fear of a retry and fallback spike is well founded. Three answers, all from the review: both prompts say never to round and never to drop cents, and to shorten other words or leave the figure out when it does not fit; the retry text already lists the exact figures the text gives; and `compare` reports model calls, retries and fallbacks so the operator sees the rate before the merge. If more than about one in twenty of the new lines' items take the fallback, the operator decides before merging whether to change the rule, as a dated entry here and a new milestone. Not decided here: allowing whole-dollar rounding.
- Decision: the reader in `src/docket/ai/rewrite_guard.py` also reads an amount in words ("5 million dollars"), the scale `MM`, and a figure that starts with a decimal point; a scale it does not know (`bn`, `mil`) and a range joined by a hyphen are not interpreted, so they fail closed; a dollar sign in a written line with no number after it is itself unsupported.
  Rationale: the review's list of blind spots, each tried by the reviser with a scratch reader (the readings are in Artifacts and Notes). An amount in words would have passed unseen on a retry. `MM` in a source read as 1.3 would have refused a correct "$1.3M". Interpreting `bn` or `$1-2M` buys nothing: none occurs in the 712 items read, and reading both sides the same way means the worst case is a refused line, which shows the city's title.
- Decision: a line that contains a square bracket is refused, as one more reason for the single retry (`placeholder_brackets` in `rewrite_guard.py`, M3).
  Rationale: the review's finding that a model shown `[Vendor]` and `[amount]` sometimes writes them out. Any bracket is refused, not a list of the placeholder words, so the check cannot drift from the prompts; none of the 712 stored lines read on 2026-12-18 contains a bracket, so today's text gives no false alarm.
- Decision: both Stage 2 prompts say that the Stage 1 facts and the `Dollar amount` line are a machine's reading of the same text and not a source. The user message is not changed.
  Rationale: the review asked what Stage 1 can leak into Stage 2. It can leak a count (`parcels_affected`), a guessed method, and the regex-read amount, which is known to be wrong for some items; a model that repeats the amount would then be refused by the dollar check for a figure the message handed it. Saying so in the system prompt costs no change to any item's user message. Removing the lines was weighed and left: the scores use them.
- Decision: the query that feeds the meeting summary keeps a fallback row, by its title. `MEETING_ITEM_ROWS_SQL` in `src/docket/ai/worker.py` selects a `completed` row whose `score_overrides` holds `text_fallback` and passes `title` as its text (M2).
  Rationale: the review's second finding, and it corrects the author's reading in Context that leaving such a row out was "the conservative outcome". The items likeliest to fall back are long captions with uneven figures, the contracts and settlements a meeting summary most needs, and before this plan they were in the summary's input. The goal puts the meeting summary out of scope; this is not work on it but the least change that keeps this plan from taking items away from it. The city's title is the source itself. The meeting prompt, its versions and its output rules are untouched.
- Decision: on the batch-ingest path, an Anthropic API error raised by the live retry does not stop the batch: the row is settled without a retry, which stores the title fallback with a reason saying the retry could not be made; `ingest_batch` counts fallbacks in its result and its log line.
  Rationale: the review's finding on retry storms, confirmed in the code (Surprises): today a rate limit during the retry abandons the batch and the next poll repeats it, paying again for every retry before the one that failed. A fallback row shows the city's title and is found by the fallback query, and the operator re-queues it through the daily worker. Adding backoff inside the ingest loop was weighed and left out as a second retry policy beside the worker's.
- Decision: when the fallback is built, the payload validated is the last answer after enum coercion, with only `headline`, `why_it_matters` and `text_fallback` changed.
  Rationale: the review's point that an unknown enum value in the second answer must not turn a fallback into a permanent failure. The Plan of Work now says "coerced".
- Decision: the batch submit sends the city's name. `iterate_pending_items` joins `municipalities` and yields `city_name` (M4); the debt row M6 writes covers only the missing badge list.
  Rationale: the review's point that M4 already edits that SELECT. `_load_item_view` at ingest already carries `city_name`, so without this the retry's message names the city and the first request says `City: Unknown`.
- Decision: the golden set gains control items, one case observed in production, a three-way split of items with no headline, and per-item model calls and Stage 1's `procurement_method` in the report; `apply-words` gains `submit` and `pursue`.
  Rationale: the review's findings on the evaluation. Every case is a known fault, so a prompt that marks real items procedural or strips every figure would score better; controls (items whose stored lines pass every computed check) show that. `no_headline` as one count hid whether an item fell back, was called procedural, or errored. The calls and the method let the operator see what the retry costs and whether a "sole-source" fix came from Stage 1. The review's `proposal` is not added to `apply-words`: it occurs in purchases ("request for proposals") and would let a wrong line pass.
- Decision: the operator reprocesses one meeting at a time, by a statement that names the meeting's date, and runs the CLI at once with the count the statement printed; the daily task is no longer offered as the way to drain the ten meetings.
  Rationale: the review's fourth finding. A `pending` row is left out by readers that require `completed` until it is rewritten, and 200 a day would leave hundreds out for days. The statement as first written would also have re-queued seventeen meetings (Surprises).
- Decision: five of the review's suggestions are not taken. `src/docket/ai/transcripts/cards.py` is not changed. `ai_batches.submitted_at` gets no None guard. `settle_rewrite` is not moved into M1. No Python reader of `ItemRewrite` needs a guard. Card CSS for a long fallback title is not a session's check.
  Rationale: each was checked against the code on 2026-12-18. `cards.py` prints `site headline:` on its own line above `site summary:`, so an item with a headline and no "why it matters" already sends its headline, and `site summary: none` is then true. `submitted_at` is `TIMESTAMPTZ NOT NULL DEFAULT NOW()` (migration 013). Moving the two validation ladders into one function in M1 would add a refactor to the plan's largest milestone to save one line that M2 deletes. `git grep` for `rewrite.` over `src/docket/ai/reconcile.py`, `pipeline.py` and `badges_process.py` shows `reconcile_stages` reads only `is_substantive` and `finalize_from_rewrite` passes `headline` and `why_it_matters` to the UPDATE as values; nothing calls a method on either. A session has no browser; the look at a fallback card at phone width is the operator's step 6, and rows with no headline (procedural items) already print whole titles in the same card.

The entries from here to the end of this section were made by the session of M1 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session made the starting `./tools/verify` run and did not read it from the plan.
  Rationale: the plan named no commit on which a whole run had passed; the authoring baseline is a by-hand run over nine test files. The run is in Artifacts and Notes, M1.
- Decision: the rule block and the sentence that introduces the examples are two module constants of `src/docket/ai/rewrite.py`, `ONLY_TEXT_RULES` and `PLACEHOLDER_NOTE`, joined into both `SYSTEM_PROMPT` and `SYSTEM_PROMPT_UPCOMING`; the block is the plan's text with the Markdown indent of four spaces removed.
  Rationale: "word for word, to both prompts" is certain when there is one copy. Two pasted copies would drift at the first edit. The prompts are still plain strings and every importer reads them as before.
- Decision: M1's phrase test reads each prompt lower-cased with white space collapsed to single spaces.
  Rationale: the block wraps "Never round" and "not a source" across lines (Surprises). The other choice was to re-wrap the block, which the plan gives word for word; the test's purpose, that the rule is stated, does not depend on where a line ends.
- Decision: in the why-it-matters task of both prompts, the sentences around the examples were changed as well as the examples: the completed prompt's "If no direct consequence exists, describe the specific change to public services or city operations" now ends "that the text states. If the text states neither, set why_it_matters to null (see the hard rules below)", and the upcoming prompt's task says "as the text states it" and the same null sentence.
  Rationale: the Plan of Work names the examples and the parenthetical, not these sentences, but left as they were they tell the model always to write a line, against the rule block's "set why_it_matters to null" a screen later. The ambiguity is inside the milestone (the prompts' text) and is resolved toward the rule the plan adds. The structure (five tasks, resident-first framing, the question about taxes and commute) stands.
- Decision: beyond the placeholder lists the plan gives, the upcoming prompt carries forward-voice forms of the first-reading and the ceiling headlines, of the two new bad headlines, and of the "not in the text" bad line; the names "Birmingham Water Works", "vendor X", "#4" and "Section 2.31" in the bad why-it-matters examples became `[agency]`, `[vendor]`, `[number]`.
  Rationale: the plan says "the same lists in forward voice" and "names and numbers replaced by placeholders", and quotes five of the upcoming headlines; the rest are the session's wording of the same lists.
- Decision: `build_user_message` prints the title-only line by `has_no_description`, which is true only when the description and the raw text are both empty; an item with an empty description and a raw text keeps the line `Description: ` as before.
  Rationale: the Plan of Work names that function for the line. The message never showed the raw text, so for such an item it is unchanged and so is its cache key.
- Decision: the cache keeps the model's answer as it came; `apply_title_only` is applied to what `rewrite_item` returns, on a hit and on a miss.
  Rationale: the Plan of Work says both paths. Storing the altered answer would make the cache depend on a rule of code that M2 moves into `settle_rewrite`.
- Decision: no prompt version was raised and no document under `docs/` was edited.
  Rationale: both are M6's. Until then an unchanged item with a cached answer gets the answer written under the old prompt, as Context says.

The entries from here to the end of this section were made by the session of M2 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session made the starting `./tools/verify` run and did not read it from the plan.
  Rationale: the plan gives M1's closing run but names no commit for it (it was made before M1's last commit). The run is in Artifacts and Notes, M2.
- Decision: `settle_rewrite` is a thin front of a private `_settle`, which also returns the payload of the answer that was accepted, or `None` for the fallback; `rewrite_item` calls `_settle` on a fresh answer and caches that payload.
  Rationale: the signature in Interfaces and Dependencies returns an `ItemRewrite` only, and the Plan of Work says `rewrite_item` "caches the payload of the answer that was accepted" and applies the title-only rule inside `settle_rewrite`. Caching a dump of the returned rewrite would store the answer after the title-only rule, against M1's decision that the cache keeps the model's answer as it came. Both functions run the same code, so there is still one place that turns an answer into an `ItemRewrite`.
- Decision: a problem is a small record (`_Problem` in `src/docket/ai/rewrite.py`: `kind`, `sentence`, `reason`), and the set `_FALLBACK_KINDS` names the kinds whose second failure takes the fallback; in M2 it holds `length` only, and the other kind is `assertion`.
  Rationale: M3 adds two kinds (an unsupported figure, a bracket) with the same retry and fallback rule; it adds them to `_examine`'s list after an answer validates and to that set, and changes nothing else in `_settle`.
- Decision: the retry's feedback is the text of Interfaces and Dependencies and does not repeat the rejected answer; the old feedback printed the bad payload as JSON and the raw Pydantic error.
  Rationale: the plan gives the text word for word, and its first line says nothing from the answer was stored. A length line gives the field, its length and the cap. An assertion line gives the assertion's own words when it has any and "the answer's fields contradict each other" when it has none (Surprises), then the rule for both kinds of item in one sentence: "If is_substantive is true, both significance_score and consent_placement_score must be numbers from 0 to 10 and the headline must be at least 10 characters; if it is false, headline, why_it_matters and both scores are null and suggested_badge_slugs is empty." The plan states the substantive half; the procedural half was added because the assertions that fire on a procedural answer have no words either.
- Decision: the fallback reason joins one fragment per problem. After a retry each fragment ends "after one retry" and they are joined by "; " ("headline over 80 characters after one retry; why_it_matters over 280 characters after one retry"). When no retry was made the fragments are joined by "; " and the sentence ends once with "; the retry could not be made" ("headline over 80 characters; the retry could not be made").
  Rationale: Interfaces and Dependencies gives the one-problem forms and says the words "after one retry" are replaced; for two problems a literal replacement would say the retry could not be made twice. `settle_rewrite(..., retry=False)` uses the second form whoever calls it; on a cache hit the result is thrown away as a miss, so the wording is seen only from the batch path.
- Decision: on the batch path `_validate_stage2_payload` still repairs literal `'null'` and `'None'` strings, on a copy, when the answer does not validate as it came, and then hands the payload to `settle_rewrite`; the worker path does not gain the repair.
  Rationale: the repair was the batch path's behaviour before this plan (Surprises) and deleting it would fail rows that pass today. Moving it into `settle_rewrite` would change the worker path, which the milestone does not ask for. The cost is one validation whose result is discarded; a test pins the repair.
- Decision: on a cache hit only `AIPermanentRowError` from `settle_rewrite` is treated as a miss.
  Rationale: the Plan of Work says "an exception or a `text_fallback` result". With `retry=False` no model call is made, so the one exception `settle_rewrite` raises by design is that one; a cache row of the wrong shape is a code fault and still surfaces.
- Decision: `ingest_batch` counts a fallback row under `succeeded` as well as under `fell_back`, and `IngestSummary` gains `items_fell_back`, which `poll_and_ingest` sums and prints in its closing log line.
  Rationale: a fallback row is written by `finalize_from_rewrite` with status `completed` and its batch result was billed, so it belongs in the usage total that `succeeded` rows feed. `_ingest_stage2_message` now returns the rewrite it stored so the loop can tell.
- Decision: in `MEETING_ITEM_ROWS_SQL` the comment above the statement says why the `?` is safe, and a fourth test, not named by the Plan of Work, pins the `processing_status = 'completed'` half of the new alternative.
  Rationale: the removal check needs a test that tells the clause from its absence: a fallback row the operator has set back to `pending` keeps its old `score_overrides` until it is rewritten and must stay out.
- Decision: `src/docket/ai/cli.py` is not edited.
  Rationale: its printed summary is not named by the Plan of Work (Surprises); the count is in the log line and in `IngestSummary` for a later change to print.

The entries from here to the end of this section were made by the session of M3 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session did not make the starting `./tools/verify` run; it reads M2's closing run, made on commit `10405b9`, in its place.
  Rationale: the rule of `skills/plan-execute/SKILL.md`. Before any edit, `git status --short` printed nothing and `git diff --stat 10405b9 HEAD -- . ':(exclude)plans'` printed nothing, so only this plan file differs from the tree that run measured. The closing run of M3 is made.
- Decision: the stock item of `tests/unit/test_rewrite.py` (`make_item`) has the title "Award of HVAC contract to Acme Industries for $4,200,000", the tests whose item has a title and nothing else build it with `_title(n)`, which begins with the same figure, and the over-length headline of M2's tests says "citywide" where it said "$326,741" (the same eight characters, so it is still 96 long).
  Rationale: the Plan of Work says `make_item`'s title gains the figure the stock headline "Council awards $4.2M HVAC contract to Acme" carries. The over-length tests are about length; with a figure the item's text lacks, their second answers would meet the dollar check as well and stop testing one rule.

- Decision: the two checks live in one function of `src/docket/ai/rewrite.py`, `_text_problems(rewrite, item)`, which `_examine` calls on every answer that validated; `_examine` now takes the item where it took the item's id, and can return a rewrite and problems both. The kinds `figure` and `bracket` join `length` in `_FALLBACK_KINDS`, and nothing in `_settle` changed.
  Rationale: M2 left `_examine` as the place and `_Problem` as the shape (Artifacts and Notes, M2). An answer accepted after enum coercion is checked like one accepted as it came.
- Decision: the `why_it_matters` of a title-only item is not checked for figures or brackets.
  Rationale: the Plan of Work says to run the checks on the headline and on `why_it_matters`; for a title-only item code removes that line whatever it says (`apply_title_only`, M1), so a figure in it would spend the retry, and on a second failure the item's headline, for text no reader will see. The headline of such an item is checked like any other. A test pins each half.
- Decision: the check reads the item's `title` and `description` and not its `raw_text`.
  Rationale: Interfaces and Dependencies gives `unsupported_figures(written, title, description)`, and the user message has never shown the model the raw text, so a figure found only there is not one the model was given.
- Decision: the retry's figure line lists the figures the text gives as the text writes them, each once, in the order they occur, joined by "; " ("$1,314,000.00; $300,000."); the reason fragments are `dollar figure <as written> in <field> not in the item's text` and `placeholder <span> in <field>`, one per figure or span, joined as M2's are.
  Rationale: Interfaces and Dependencies gives the sentences and one-problem forms. Giving the text's own spelling, cents included, is what the line then asks the model to write. An amount in words is named as written, so its fragment reads "dollar figure 7 dollars in why_it_matters ...", and a dollar sign with no number reads "dollar figure $ in headline ..."; both are plain enough for the operator's count of fallbacks and were left.
- Decision: `dollar_figures` reads "dollar" as well as "dollars" after a number, and a `Figure`'s text for a dollar-sign figure with no scale leaves out the commas that end the number.
  Rationale: the extended rule says `the word "dollar" or "dollars"`, where the reviser's scratch pattern had only the plural; the readings are the contract and none depends on it. The trailing comma belongs to the sentence ("$100,000, $200,000"), and the figure is named in a feedback line and a stored reason.

The entries from here to the end of this section were made by the session of M4 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session did not make the starting `./tools/verify` run; it reads M3's closing run, made on commit `4c59649`, in its place.
  Rationale: the rule of `skills/plan-execute/SKILL.md`. Before any edit, `git status --short` printed nothing and `git diff --stat 4c59649 HEAD -- . ':(exclude)plans'` printed nothing, so only this plan file differs from the tree that run measured. The closing run of M4 is made.
- Decision: M4's tests are committed failing before any change under `src/`; the by-hand run over the five files in hand printed `22 failed, 143 passed` (Artifacts and Notes, M4, has the list once the milestone closes).
  Rationale: `skills/plan-execute/SKILL.md` asks that the before state be readable from git.
- Decision: `_ingest_stage2_message(item_id, message, voice_as_of=None)` takes the submit day as a third parameter and hands it to `_load_item_view(item_id, voice_as_of)`; `ingest_batch` computes it once per batch, `submitted_at.astimezone(ZoneInfo("America/Chicago")).date()`.
  Rationale: the Plan of Work says `ingest_batch` "passes it down to `_load_item_view`", and `_ingest_stage2_message` is the only caller between them; Interfaces and Dependencies gives `_load_item_view`'s signature and is silent on this one. The default keeps the helper `_ingest_stage2_with_item` of the tests, which stubs the item view, as it was.
- Decision: `select_item_voice` takes `voice_as_of` in place of today only when it is a `date` that is not a `datetime`; anything else (None, a string, a datetime) falls back to today's Chicago date.
  Rationale: the Plan of Work says "when that is a date". A `datetime` is a `date` to `isinstance` and comparing it with the meeting's date raises `TypeError`, which on the batch path would leave the ingest loop and stop the batch; falling back to today is what the function did before this plan. A test pins each case.
- Decision: `src/docket/ai/batches.py` imports the module (`from docket import config`) and reads `config.ANTHROPIC_API_KEY` when `submit_batch` is called; `poll_batch` in the same file, which builds `anthropic.Anthropic()` with no argument, is not edited.
  Rationale: a name imported at module load would not follow a test's patch of `docket.config.ANTHROPIC_API_KEY`, which the Plan of Work names. The Plan of Work names `submit_batch` only; `poll_batch` has no `os.environ` read (the SDK reads the environment itself), the third search of Concrete Steps prints nothing, and the module no longer imports `os`.
- Decision: `src/docket/ai/batch_ingest.py` has its own `_LOCAL_TZ = ZoneInfo("America/Chicago")` and does not import the private name of `rewrite.py`.
  Rationale: one line, and `rewrite.py`'s `_LOCAL_TZ` is underscored. The test `test_ingest_batch_passes_the_chicago_date_of_submitted_at` uses a timestamp whose UTC date and Chicago date differ, so a different zone here would fail it.
- Decision: the sentence added to Known limits of `docs/specs/civicclerk-ingest.md` reads "An item stored while the adapter still cut a description at its 300th character keeps the cut text, because a stored agenda is not fetched again."
  Rationale: the Plan of Work's wording holds the words the acceptance search must not find (Surprises). The fact stated is the same; the acceptance is the check a later reader runs, so it wins.
- Decision: the debt rows (`D34` for `batches.py`, the row for the batch path's missing badge list, the row for CivicClerk items already stored cut) and every prompt version are left to M6.
  Rationale: the Plan of Work puts them there. `submit_batch` still calls `build_stage2_request(item, facts)` with no badge list, as before.

The entries from here to the end of this section were made by the session of M5 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session did not make the starting `./tools/verify` run; it reads M4's closing run, made on commit `bcd1295`, in its place.
  Rationale: the rule of `skills/plan-execute/SKILL.md`. Before any edit, `git status --short` printed nothing and `git diff --stat bcd1295 HEAD -- . ':(exclude)plans'` printed nothing, so only this plan file differs from the tree that run measured. The closing run of M5 is made.
- Decision: M5's tests and the golden set itself are committed before the service, the script and the `use_cache` keyword; the by-hand run over the two new test files then printed `168 failed, 24 passed` (Artifacts and Notes, M5, has the list once the milestone closes).
  Rationale: `skills/plan-execute/SKILL.md` asks that the before state be readable from git. The service and the script are imported inside each test, so both files collect without them. The 24 that pass need only the checked-in file and the comparison document: each of the twenty-four research cases' `quoted` line occurs in the document's text.
- Decision: `test` has a third value, `production`, and `sparse-expense-accounts` carries it; its `dates` are the ten dates of both tests.
  Rationale: the case was read from the production database and graded by neither test (Surprises), so `agenda` or `minutes` would be a false statement in the data. The value is not read by any rule; it says where a case comes from. The unit test that holds a `quoted` line to the comparison document's text leaves this one case out, since the document does not hold it.
- Decision: each case's `quoted` is a fragment found word for word in the comparison document, and a unit test not named by the Plan of Work asserts it. Where Interfaces and Dependencies gives a quotation with words of its own around it (`"Sole-source" on the $7.5M police uniform contract`, `"$7,109"`, `"abandoned"`), `quoted` is the quoted words alone and the rest is in `said`.
  Rationale: the Plan of Work says the fragment is "taken from the comparison document and repeated in the case's `quoted` field". A test holds that to the document, so a later hand edit of a quotation shows.
- Decision: `load_cases` also refuses a case whose `forbid` and `require_any` are both empty, a `take` that is not a whole number of 1 or more, a date that is not an ISO date, and a captured item or its `old` object lacking a field.
  Rationale: a case with both lists empty has a check no line can fail, which is the fault the test of the `quoted` lines exists to catch; the rest keep `capture` and `compare` from failing later on a file out of shape.
- Decision: `truncated` applies the ending test to both lines: a headline of 79 or 80 characters, or a `why_it_matters` of 279 or 280, is counted when it does not end in a full stop, a question mark, an exclamation mark, a closing quotation mark (straight or curved, single or double) or a closing bracket (round or square).
  Rationale: the sentence of Interfaces and Dependencies can be read with the ending test on the `why_it_matters` alone. A headline rarely ends in a full stop, so the two readings count nearly the same lines; this one leaves out a headline that plainly ends whole.
- Decision: the computed `unsupported_dollar_figure` is the pipeline's verdict: `unsupported_figures` on each line against the item's title and description, and the `why_it_matters` of a title-only item is not read for figures (`why_on_title_only` counts that line).
  Rationale: M3's handoff offered this, and a count that matched no rule of the pipeline would be a second definition of the same fault.
- Decision: with no text at all (no headline and no `why_it_matters`), `check_text` returns no case type, for old lines as for new; the computed types are still read when an item is given, and none of them fails an empty line.
  Rationale: Interfaces and Dependencies says an item with no new headline is counted under no case type "since it has no text to check"; without this a case with a `require_any` list would count every empty line as a fault. A captured item whose stored summary is empty is the same case.
- Decision: `capture(cases, city_slug, *, recapture=False)` returns a filled copy and leaves the set it was given unchanged; it raises `ValueError` when the set already holds items (a case's or the controls') and `recapture` is false, and for a slug the database does not hold; the script turns either into exit 2. Its one transaction holds two statements, the city's row and the items. The lines the command prints are built by `capture_lines(cases)` from the filled set.
  Rationale: Interfaces and Dependencies gives `capture(cases, city_slug) -> dict` and puts the refusal in the script; the Plan of Work asks for a test, in the services tier, that capture "refuses a file that already holds items unless told to recapture", which needs the rule where that tier can call it. The city's row is read for its id (the badge slugs) and its name.
- Decision: the controls are read from the union of the cases' dates, and `controls.take` is split with the larger half to the items that hold a dollar sign: eight and seven of fifteen. The order in the file is the dollar items, then the others.
  Rationale: the `controls` object holds `take` and `items` and no dates; the union of the cases' dates is the ten dates `A` and `S`. A fixed "eight" would make a `take` other than 15 mean nothing; the split gives the plan's figures at 15.
- Decision: an item whose model call could not be made (an `anthropic.APIError`: a rate limit, a dropped connection, a refused key) is a fourth outcome, `call_failed`, counted apart and in no other count; `compare` exits 1 when there is at least one and 0 otherwise. An `AIPermanentRowError` is `model_error` and does not change the exit status. Neither stops the run.
  Rationale: Interfaces and Dependencies gives `model_error` as an `AIPermanentRowError` and the exit status 1 "when a model call failed for at least one item". An answer the code refused is a result of the comparison, like a fallback; a call that was never answered is not a result, and counting it as `model_error` would make a rate limit look like a fault of the prompt.
- Decision: `lost_figure` counts a control only when it has a new headline; a control with no new headline is under `became_procedural`, `text_fallback` or `model_error` and not also here. "Items that took a retry" are the items of more than two model calls.
  Rationale: one control, one count. An item with no retry takes two calls (Stage 1, Stage 2), so a third is the retry; an item whose Stage 1 answer was refused took one.
- Decision: `run_item` makes Stage 1 and Stage 2 and not the second Stage 2 call of `reconcile_stages`, uses each function's default model as `pipeline.process_item` does, and applies no score floor.
  Rationale: Interfaces and Dependencies gives exactly these two calls. The cost is stated in Surprises and in Outcomes: `marked_procedural` and `became_procedural` can count an item the worker would have asked about once more.
- Decision: `compare` checks, in order, `--limit` (missing, then under 1), `--out`, the file's shape and `--case`, a captured item, then the key (`docket.config.ANTHROPIC_API_KEY`); `--case ID` runs that case's items and no control; an id the set lacks is refused with exit 2.
  Rationale: Interfaces and Dependencies gives the order `--limit` and `--out`, a captured item, the key. The key is read through `docket.config`, as `D34` asks of a new read.
- Decision: the clause that skipped the check of the new lines when an item has no new headline was taken out of `compare`.
  Rationale: the removal check could not tell it from its absence: with no headline both lines are `None`, and `check_text` returns nothing for no text. `skills/plan-execute/SKILL.md` asks for an assertion or a Surprises entry; less code was the third answer.
- Decision: the acceptance commands were run with `--out` naming a file in the session's scratch directory, not `/tmp/x.md`.
  Rationale: the session's rules keep its temporary files there. Both commands refuse before they write; the session saw that the file did not exist after either.

The entries from here to the end of this section were made by the session of M6 on 2026-12-19 UTC (Claude, a `cycle-run` milestone session).

- Decision: the session did not make the starting `./tools/verify` run; it reads M5's closing run, made on commit `db4f2f4`, in its place.
  Rationale: the rule of `skills/plan-execute/SKILL.md`. Before any edit, `git status --short` printed nothing and `git diff --stat db4f2f4 HEAD -- . ':(exclude)plans'` printed nothing, so only this plan file differs from the tree that run measured. The closing run of M6 is made.
- Decision: the three versions are raised in one commit of their own, before any document: `ITEM_REWRITE_PROMPT_VERSION` 4 to 5, `ITEM_REWRITE_PROMPT_UPCOMING_VERSION` 100 to 101, `EXTRACTION_PROMPT_VERSION` 1 to 2. Nothing else in the two modules is changed, the comment above the upcoming constant included.
  Rationale: the Plan of Work says "each once". The comment speaks of the two families ("4, 5, 6 … for completed; 100, 101, 102 … for upcoming") and stays true.
- Decision: `docs/specs/item-summaries.md` states the decision and debt numbers M6 allots (`0146` to `0150`, `D229` to `D231`) before the commits that write those files, and gives the reprocessing statement and the fallback query in full where the Plan of Work asks only for "the query that counts them" and "the operator's reprocessing order".
  Rationale: the numbers are fixed by the rule of Identifiers before anything is written (the next entry), and a spec that named them later would need a second edit. The plan moves to `plans/completed/` and is an archive; the statement an operator runs against production belongs in the document that describes present behaviour.
- Decision: the numbers. Decisions take `0146` to `0150` and debt rows `D229` to `D231`.
  Rationale: the rule of Identifiers. `ls docs/decisions` on this branch and `git ls-tree --name-only origin/main docs/decisions/` both end at `0145`; the highest row id in `docs/DEBT.md` on this branch and in `git show origin/main:docs/DEBT.md` is `D228` (`origin/main` as last fetched, commit `afd40b0`). Open pull requests were not read: a milestone session has no network, and the retro stage and the operator read them (`D70`).
- Decision: the spec says `capture` reads "in one transaction of two SELECT statements and writes nothing", not that the transaction is read-only.
  Rationale: `capture` in `src/docket/services/golden_summaries.py` opens `db_cursor()` and sets no read-only mode; what M5 built and tested is that it issues no write. The operator's step 1 can set `default_transaction_read_only=on` in the URL, as the reviser's reads did.
- Decision: in `docs/specs/index.md` the closing sentence gains the item pipeline among the areas with a row, naming what of the AI pipeline is still without a spec (the meeting summary, the score floors, the badges, the no-model checks); the sentence does not list "AI pipeline" by name, so nothing was removed from it.
  Rationale: the Plan of Work says to remove "AI pipeline" from that sentence "only as far as the item pipeline goes"; the sentence points to `D9` for the list and names the exceptions, so the item pipeline is added as one. `D9` itself is edited with the other debt rows.
- Decision: `docs/birmingham/04-ai-summaries.md` gains its sentences inside the Stage 2 paragraph, after "A non-substantive answer must have every field empty", and a fourth sentence saying what a reader sees when a line fails twice.
  Rationale: the Plan of Work asks for a sentence each on the title-only rule, the retry and the dollar check, with a link to the spec, in the fewest words. Without the fourth, "sent back once" leaves a reader of the tour asking what happens next.
- Decision: five decisions are graduated, one file each, in the format of `docs/decisions/DECISION_FORMAT.md`: `docs/decisions/0146-an-item-whose-only-text-is-a-title-under-100-characters-has-no-why-it-matters.md` (the title-only rule, and that any substantive item may have no "why it matters"); `docs/decisions/0147-a-model-line-that-fails-a-check-is-sent-back-once-and-never-cut-and-a-second-failure-shows-the-citys-title.md` (never cut, one retry, the fallback, the fallback row in the meeting summary's input, the batch path's API error); `docs/decisions/0148-a-dollar-figure-in-an-item-summary-must-equal-one-in-the-items-text-and-the-check-does-not-judge-what-the-amount-is.md` (the strict check, its own reader, the bracket check, no judgment of an amount's role, and the decision point on the comparison's rates); `docs/decisions/0149-the-batch-path-chooses-the-stage-2-voice-by-the-meetings-date-judged-as-of-the-day-the-batch-was-submitted.md`; and `docs/decisions/0150-the-golden-set-of-item-summaries-is-the-old-against-new-comparison-for-the-item-pipeline.md` (the set as decision `0028`'s comparison, items captured and not invented, the controls, the cache bypassed, counts as aids).
  Rationale: the Plan of Work lists these five. The Decision Log entries of the revision that bear on each (the length test, the meeting summary's input, the batch retry's API error, the reader's extensions and the bracket check, the controls) are folded into the record of the decision they amend, so each rule has one file. Each record's Date says the plan's author decided it on 2026-12-18 and which milestone built it.
- Decision: no other decision is graduated. The sessions' own entries (the two module constants for the rule block, the `_Problem` record, the cache keeping the model's answer as it came, `call_failed` as a fourth outcome, `test` taking the value `production`) stay in this plan.
  Rationale: the Plan of Work says "a session that settled something else durable adds it". Each of those is how the code is built, is stated by the code or by `docs/specs/item-summaries.md`, and an agent who changed it would break a test, not re-create a failure; `DECISION_FORMAT.md` keeps such choices in the plan.
- Decision: `docs/DEBT.md` gains `D229` (the operator's eight steps, in the order of Validation and Acceptance, with the trigger that the pull request merges and the words that steps 1 to 3 come before it), `D230` (a batch request is built with no policy badge list) and `D231` (CivicClerk items stored before M4 keep a description cut at 300 characters); `D9` gains the item pipeline's spec and what of the AI pipeline is still without one; `D34` loses `src/docket/ai/batches.py` from its Where column, says "Three modules" with the date and the plan that paid the fourth, and gains a dated sentence; `D49` gains the dated sentence of Context. `D92` is not edited.
  Rationale: the Plan of Work, and Context, Debt rows this plan accounts for. `D92`: no session added a transaction block under `src/docket/ai/` (the golden capture's is in `src/docket/services/golden_summaries.py`, a service), so by Context nothing is added to the row. `D229` carries the count of descriptions at exactly 300 characters as an operator's read as well, since `D231` leans on it and it is the one operator's query of Artifacts and Notes that no numbered step holds. `D229` points to the spec for the reprocessing statement and the fallback query, because the plan file moves when it closes.
- Decision: `D230` says the effect on badges has not been measured, and `D231`'s trigger is the operator's count, not a run of `scripts/reset_agenda_items.py`.
  Rationale: the session's first wording of `D230` said a batch-written row "can carry no model-suggested policy badge", which nothing observed shows (a model may suggest a slug it was not listed), and of `D231` that the reset script "refetches the descriptions whole"; `docs/specs/civicclerk-ingest.md` says that script is run once per city and that a second apply deletes refilled items, so it is not offered as the mend. Both were corrected before the commit.
- Decision: review record. After M6: the close: the three prompt versions each rise by one, `docs/specs/i..., three fresh reviewers (correctness, scope against the plan, data honesty) read the range afd40b01f6e0aec9d4946147f57fdaa376a7f973..8884153fa63e66bb9329ffd9ccd9501957883a01, each told to refute. Counts: 1 severe, 0 important, 6 minor.
  severe: The documented way to re-queue a fallback row leaves it pending forever: the worker does not claim a row already at the current versions (correctness and scope lenses) (src/docket/ai/worker.py:70 (claim_items_v3_sql), against docs/specs/item-summaries.md:115, plans/active/item-summaries-say-only-the-text.md:567 and docs/DEBT.md D229 step 7): M6's acceptance asks the spec to state how the operator re-queues fallback rows, and the diff states a procedure that does not work. The spec (operator's order, step 7: "set `pending`, run the CLI. Any fallback row can be re-queued so; the model is asked afresh"), row D229 step 7 in docs/DEBT.md:169, decision 0147 ("re-queuing the row asks the model afresh"), and the plan's own step 7 and Decision Log entry on the batch retry's API error ("the operator re-queues it through the daily worker") all say a fallback row is re-queued by setting processing_status to pending. A fallback row is written by finalize_from_rewrite with ai_extraction_version 2 and ai_rewrite_version 5 (or 101), and claim_items_v3_sql (src/docket/ai/worker.py:70-76) claims a pending row only when a stored version is NULL or below the current one. So the row is never claimed by `python -m docket.ai.cli --items` or the daily ai_items task: it stays pending, keeps its fallback, and drops out of every reader that requires `completed` (including the fallback branch of MEETING_ITEM_ROWS_SQL, which requires processing_status = 'completed'). The same holds for step 5 run a second time on a meeting already reprocessed under versions 5/2 (for instance after the step-2 decision point changes a prompt without a version bump): the pending count never reaches 0 and "run the CLI again" loops. The plan's note under The queries the operator runs ("such a row keeps its stored versions, which are below the raised constants, so claim_items_v3_sql claims it") is true only of rows written before this plan; no commit tests the re-queue of a row the new code wrote. The spec contradicts itself here: its section The three versions says "The worker claims only `pending` rows whose stored version is below the current one"; evidence: scope lens: on a throwaway database (tools/test-db --suffix scope, dropped afterwards) I inserted two completed items in one meeting, one with versions 1 and 4 and one with EXTRACTION_PROMPT_VERSION and ITEM_REWRITE_PROMPT_VERSION as imported (2 and 5) and a score_overrides text_fallback reason ending "the retry could not be made"; ran the operator's status-only UPDATE (`SET processing_status='pending'`), then `claim_items_v3_sql()` with the arguments run_items passes, `(EXTRACTION_PROMPT_VERSION, ITEM_REWRITE_PROMPT_VERSION, 50)`. Output: `set pending: 2`, `CLAIMED     old row (versions 1 and 4)`, `NOT CLAIMED fallback row written by the new code (2 and 5)`. `sed -n 376,440p src/docket/ai/pipeline.py` shows the Phase C UPDATE writing `ai_extraction_version = EXTRACTION_PROMPT_VERSION` and `ai_rewrite_version = written_version` for every row, fallback included. `sed -n 137,192p src/docket/worker/tasks.py` shows the one existing re-queue, recast_post_meeting_ai, setting `ai_rewrite_version = NULL` together with the status, which is what the documented statement lacks. Correctness lens: on a throwaway database (tools/test-db --suffix correctness) I inserted three completed items, ran the plan's statement shape (UPDATE agenda_items SET processing_status='pending' ... WHERE processing_status='completed'), then executed claim_items_v3_sql() with (EXTRACTION_PROMPT_VERSION, ITEM_REWRITE_PROMPT_VERSION, 100) exactly as worker.py:624 does. Output: 'UPDATE 3 / NOT CLAIMED fallback row re-queued (ext=2, rw=5) / NOT CLAIMED fallback row re-queued, upcoming (ext=2, rw=101) / CLAIMED old row re-queued (ext=1, rw=4)'. `grep -rn 'pending' tests/unit/test_rewrite.py tests/integration/test_pipeline_e2e.py | grep -i 'fallback\|claim'` printed only an add_pending_item line: no test re-queues a fallback row.
  minor: A title-only item loses a good headline when the model's why_it_matters is over 280 characters, although code would remove that line anyway (src/docket/ai/rewrite.py:552 (_examine length branch) with rewrite.py:480 (_text_problems skips why_it_matters for a title-only item)): The Decision Log says a title-only item's why_it_matters is not checked because code removes it whatever it says, so it must not spend the retry or cost the headline. That holds for figures and brackets only: the length cap is enforced by ItemRewrite before _text_problems, so an over-long why_it_matters on a title-only item spends the retry and, on a second over-long answer, stores the fallback (no headline) for text no reader would have seen; evidence: In-memory run with _retry_with_feedback patched to return the same answer: item title 'Budget amendment', no description; answer headline 'Council amends the budget', why_it_matters 300 characters. Printed: 'stage 2 text fallback for item 1: why_it_matters over 280 characters after one retry' and 'title-only long why: None None why_it_matters over 280 characters after one retry retries 1'.
  minor: golden_summaries compare writes its report only after every model call; an unwritable --out loses the paid run with a traceback and exit 1 (scripts/golden_summaries.py:84): _compare validates --limit, --out's presence, the cases and the key before running, but not that --out can be written. gs.compare makes every model call (the plan budgets up to about 245), then pathlib.Path(args.out).write_text raises; nothing is printed (the counts are printed after the write), and the uncaught exception exits with status 1, which the script's docstring reserves for 'compare could not make a model call for at least one item'; evidence: Ran scripts/golden_summaries.py main(['compare','--limit','5','--cases',<temp copy with one captured control>,'--out','<scratchpad>/no-such-dir/report.md']) with gs.run_item replaced by a stub that counts calls. Printed: 'model calls made before the failure: 1' and 'FileNotFoundError [Errno 2] No such file or directory: .../no-such-dir/report.md'.
  minor: The batch path's voice can disagree with the prompt sent when a batch is built before Chicago midnight and recorded after it (src/docket/ai/batches.py:213-224 and src/docket/ai/batch_ingest.py:340): build_stage2_request chooses the prompt with select_item_voice(item) at the moment each request is built (today's Chicago date), while ingest judges the voice as of ai_batches.submitted_at, which is the database NOW() of record_batch's INSERT, made after every request is built and after client.messages.batches.create returns. For a batch that straddles Chicago midnight, an item whose meeting is on the build day is sent the upcoming prompt and stored as 'completed' with version 5, which is the mislabel decision 0149 exists to prevent (recast_post_meeting_ai re-queues only rows stored 'upcoming'); evidence: `sed -n 196,225p src/docket/ai/batches.py` shows the loop calling build_stage2_request(item, facts) for every item, then `batch = client.messages.batches.create(requests=requests)`, then `record_batch(...)`; `grep -n 'INSERT INTO ai_batches' -A3` shows the INSERT names no submitted_at, and migration 013 line 203 gives `submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`. batch_ingest.py computes `voice_as_of = submitted_at.astimezone(_LOCAL_TZ).date()`. I did not run a clock-straddling test; this is from the code as read.
  minor: The dollar check accepts an amount written without a dollar sign, and a hyphen range whose low end happens to be in the text (src/docket/ai/rewrite_guard.py:57): The guard reads a figure only when it has a dollar sign or the word dollar(s). A headline such as "City spends 1.3 million on paving", "Paving costs 792,000" or "Paving 1.3M" reaches a reader unchecked. The module docstring's promise for uninterpreted forms ("the worst case is a refused line, never an accepted figure the text lacks") is also not true of a range: "$1-2 million paving contract" is accepted when the item's text holds any $1 figure (for example a $1-per-year lease). The plan's revision named this class itself ("An amount in words would have passed unseen on a retry") and closed it only for "N million dollars". The retry feedback tells the model its dollar figure was refused, which is when a model is likeliest to rewrite the amount without the sign; evidence: Ran a python probe of unsupported_figures with title "Resolution awarding paving contract" and description "Amount not to exceed $792,237.00. Lease at $1 per year.". It printed: 'City spends 1.3 million on paving' -> []; 'Paving costs 792,000' -> []; 'Paving costs USD 5,000,000' -> []; '$1-2 million paving contract' -> []; 'Paving 1.3M' -> []; 'Paving for nearly eight hundred thousand dollars' -> []. For contrast '$792K paving' -> ['$792K'] and 'Paving for $5bn' -> ['$5'].
  minor: A batch ingested after a deploy that raises a prompt version is stored with the new version, not the version of the prompt that wrote it (src/docket/ai/pipeline.py:403): M4 pinned the voice to the batch's submit day through voice_as_of, but the stored ai_rewrite_version is still whatever constant the code holds at ingest. finalize_from_rewrite calls select_item_voice(item), which returns the module constant at call time. This plan raises all three versions, so a Stage 2 batch submitted under prompt 4 or 100 and ingested after the operator's deploy (step 4 of D229) is stored as version 5 or 101. The spec says "the row is stored with that voice and version" and "Versions 5, 101 and 2 are the first written under the rules of this document; a row stored with a lower version was written under the earlier prompts". For such rows that provenance label is false, and the worker's claim (stored version below current) would never pick them up again. The same holds for ai_extraction_version on a Stage 1 batch; evidence: Ran a python probe: select_item_voice on an item with meeting_date 2026-12-01 and voice_as_of 2026-12-10 printed "at submit: ('completed', 5)"; after raising rewrite.ITEM_REWRITE_PROMPT_VERSION by one, as a deploy would, it printed "at ingest: ('completed', 6)". `grep -n prompt_version src/docket/ai/batches.py src/docket/ai/batch_ingest.py src/docket/ai/backfill_driver.py` printed only batches.py:75, where the value is bound to `_prompt_version` and discarded, so the version sent is recorded nowhere on the batch.
  minor: The spec and the comparison report say controls fail no computed check; capture screens on three of the four (src/docket/services/golden_summaries.py:639): render_report writes "N control items, whose stored lines fail no computed check." into every comparison report, and docs/specs/item-summaries.md line 83 says controls are "items whose stored lines fail no computed check". capture filters on CONTROL_CHECKS, which leaves out why_on_title_only, so a title-only item whose stored "why it matters" is exactly the fault the plan removes can be chosen as a known-good control. The M5 session saw this and recorded it in the plan's Surprises, but the report and the spec, which are what the operator reads at the pre-merge decision point, state the stronger claim. The plan file moves to plans/completed/ at close; evidence: Ran a python probe: gs.computed_types("Council appoints Member 0", "Fills a seat.", item with title "Appointment of Member 0" and no description) printed "computed: ['why_on_title_only'] blocks control: False". `grep -n CONTROL_CHECKS src/docket/services/golden_summaries.py` shows line 47: CONTROL_CHECKS = ("unsupported_dollar_figure", "over_length", "truncated") against four COMPUTED_TYPES at line 42.
  Declined: An item with raw_text but no description being told nothing about its only text: raw_text is always None on every path (worker.py:642 setdefault None, batch_ingest.py:264, golden item_view), and the Decision Log records that the check reads title and description and not raw_text.; The dollar reader accepting '$5' against a text that says '$5-10 million' or 'between $5 and $10 million': observed in my probe, but the module docstring and the plan's Expected readings state that a range is not interpreted and both sides are read by the same reader; the accepted figure is literally in the text.; An amount written without a dollar sign or the word dollars ('1.3 million') passing unchecked: observed, but the plan's Surprises record the forms measured on production and the check is specified as reading dollar-sign figures and 'N dollars' only.; A bracket that is the city's own text (for example '[Amended]' in a title) copied into a headline causing the fallback: observed in my probe, but the plan specifies that any bracketed span is refused so the check cannot drift from the prompts, and it fails closed to the city's title.; A non-substantive answer with an over-long headline twice raising AIPermanentRowError instead of a fallback: observed, and it is the documented behaviour (a fallback is a substantive row; anything else that cannot be recovered fails the row).; A batch submitted before deploy and ingested after it being stamped with the new voice and versions: the plan's Work in flight and operator steps record no batch in flight and no archive-wide batch as part of this plan.; run_item missing rate-limit or transient errors because the stages might wrap them in AIRateLimited/AITransientError: extraction.py and rewrite.py raise only AIPermanentRowError themselves and let anthropic.APIError through, which run_item catches.; The JSONB '?' operator in MEETING_ITEM_ROWS_SQL clashing with psycopg2 placeholders: psycopg2 uses %s, and the changed test files that execute it passed (514 passed in my run of the nine changed unit and service test files).; config.ANTHROPIC_API_KEY being read at import in batches.submit_batch changing behaviour for an unset key: both the old os.environ lookup and the new None check refuse an unset key; only the exception type changed, and a test in the range covers it.; Decimal set membership failing for scaled figures such as $1.3M against $1,300,000.00: my probe showed '$1.5 million' accepted against '$1,500,000.00' and '$4.5m' against '$4.5 million'; equal Decimals hash equally.; Weak or unfalsifiable tests in the range: a pattern scan of the added test lines (bare except, skip, conditional asserts, 'or' asserts) found none, and the plan records each milestone's tests failing before the change; I did not mutation-test them.; Acceptance searches of M1, M2, M4 and M6 not met: I re-ran all of them (the five-string search, `_truncate_overlong_strings`, `os.environ`, `[:300]`, `cut at 300`, the three version constants, the index row) and each printed what the plan records.; M5's acceptance commands not as recorded: `scripts/golden_summaries.py check` printed `25 cases, 0 with captured items, 0 items, 0 controls` with exit 0, and `compare` without `--limit` and with `--limit 5` each exited 2 with the recorded message and wrote no file.; Test counts in Artifacts and Notes unsupported: my run printed `83 passed` for tests/unit/test_rewrite_guard.py and `192 passed` for the two golden test files, as the plan says, 644 passed over the fourteen touched test files, and `./tools/verify` at HEAD printed `verify: all 6 checks passed in 79s`.; A commit that does not change the plan file (decision 0037): the per-commit file list shows the plan file in all 21 commits.; STAGE2_TOOL changed against M1's acceptance: the rewrite.py diff names it only in a hunk header and in unchanged call sites.; Unasked tests (a third card test, a fourth MEETING_ITEM_ROWS_SQL test, the `quoted`-line-in-document test): each is recorded in the Decision Log or the milestone's notes with its reason.; Unasked names in the golden service (`save_cases`, `capture_lines`, `outcome`, `select_items`, `format_counts`, `call_failed`, the `production` test value, extra `load_cases` refusals): all listed under 'As built by M5' and in M5's Decision Log entries.; Cache hit treats only AIPermanentRowError as a miss where the Plan of Work says 'an exception': recorded as an M2 decision with its reason.; The batch path keeps the string-null repair and `_validate_stage2_payload` validates once before delegating, which the Plan of Work does not name: recorded as an M2 decision.; `poll_batch` still builds its client without docket.config and `src/docket/ai/cli.py` does not print the fallback count: both recorded (M4 and M2 decisions), and the plan names only `submit_batch` and the log line.; The Known-limits sentence in docs/specs/civicclerk-ingest.md differs from the Plan of Work's wording: recorded as an M4 decision because the acceptance search forbids the plan's own words.; The spec's operator's order has seven steps and no pending-count statement where the plan has eight: M6's acceptance puts the eight ordered steps on the debt row, and D229 holds all eight and points to the plan for the queries.; Decision and debt numbers colliding with main: `git ls-tree origin/main docs/decisions/` ends at 0145 and main's DEBT.md at D228, at afd40b0, the range's base.; Comments still speaking of truncation after M2: `git grep -i truncat -- src/docket/ai` finds only two unrelated lines (the failed_permanent error blurb and the transcripts client).; M3's 'one test per row of Expected readings': I counted 12 and 16 rows in the plan's two lists, matching the 28 `test_expected_reading` cases the plan records.; The spec's claim that a batch-written upcoming row is re-queued by recast_post_meeting_ai: the task selects on `ai_rewrite_voice = 'upcoming'` and status completed and nulls the version, so the claim holds.; Fallback rows (headline NULL) silently dropped from reader-facing lists: grep for `headline IS NOT NULL` under src/ found only MEETING_ITEM_ROWS_SQL, which M2 extended to keep fallback rows by title; the card, item page and briefing use `headline or title` / COALESCE, and tests/unit/test_card_shell.py passed in my run.; Fallback hides something from a reader: the fallback shows the city's own title whole, stores the reason under score_overrides.text_fallback, logs a warning, and is countable by the spec's query; nothing model-written is shown as fact.; Batch-ingest swallows the retry's Anthropic API error: it is caught, logged at warning with the exception type and text, the row is stored with a reason ending "the retry could not be made", counted in fell_back, and D229 step 7 re-queues such rows (recorded Decision Log entry).; A rate limit during the batch retry can turn an assertion-kind row into failed_permanent: the docstring of _validate_stage2_payload states it, the error is logged and the row is marked, so it is not silent, and the Decision Log records the choice.; The dollar check reads title and description but not raw_text, so worker and batch paths could disagree on title-only: agenda_items has no raw_text column (migration 015's note, worker.py:642 sets it None), so every path sees None.; The check passes a ceiling or running total stated in the text: recorded as decision 0148 and stated in the spec's "What the check does not judge".; compare's fallback share is diluted by items whose call failed: tally's docstring and the spec say the share is over every item run, call_failed is printed as its own count, and the command exits 1.; compare with a small --limit drops controls without saying so: the report and the printed table state how many case items and how many controls were run, and the spec documents "at most N items in file order".; capture silently skips cases it cannot match: capture_lines prints `not found <id>` per case and flags `old text passes its own check`, and the M5 notes record a run where all 25 printed not found.; cache_put failures are swallowed in both stages: each is logged at warning with exc_info and the paid-for answer is still returned; this predates the plan and M5's Surprises records it.; A misleading "stage 2 text fallback" warning on a cache hit that is then treated as a miss: the cache key holds the prompt version and the full user message, so an accepted cached answer fails the same checks only if the guard changes without a version bump; not reachable as shipped.; OCR-derived versus minutes-derived facts: the diff touches no OCR or minutes path; the item model is shown only title and description, and the spec's "What is not built" says outcomes from the minutes are not used.; CivicClerk descriptions already stored cut at 300 characters stay cut, so the dollar check can refuse a figure past the cut: recorded as D231 with the operator's count query and in the CivicClerk spec's Known limits.; The plan's claims of passing evidence are unobserved: I ran the eight touched test files on my own database (480 passed) and `scripts/golden_summaries.py check` (25 cases, 0 with captured items, 0 items, 0 controls), matching what the plan records; I did not run the full ./tools/verify.
  Rationale: the design's closing sequence writes the panel's findings into the plan so they are read with it, and halts before the pull request when a finding is severe.
  Date/Author: 2026-12-19, review panel (cycle-run), from the three panel reports.
- Decision: the review record's severe finding is answered in the documents and by a test, not in the worker's claim: the operator's re-queue of a fallback row is a statement that sets `pending` and clears `ai_rewrite_version`, written in `docs/specs/item-summaries.md` (step 7), named by `D229` step 7 and by decision `0147`, and held by `tests/unit/test_requeue_current_version_rows.py`; the spec and this plan say that the reprocessing statement of step 5 reaches only rows stored under older versions. `claim_items_v3_sql` is unchanged. The six minor findings are left as recorded.
  Rationale: clearing the rewrite version is how the one existing re-queue, `recast_post_meeting_ai`, already does it, so the worker's rule stays one rule and no production code changes after the milestones' review. Step 5's statement is kept status-only for a first reprocessing because the stored older version is what keeps the old card on the page for the minutes a row is `pending`. The minor findings are for the operator to read with the pull request; none stops the operator's steps.
  Date/Author: 2026-12-19, Claude (the session that ran `cycle-run`), after the halt, by the rule of `docs/specs/operations.md` (fix the cause in the worktree, commit, re-run).

## Outcomes & Retrospective

As authored on 2026-12-18, nothing has been executed and there is no outcome to report. The closing milestone (M6) records what the six milestones delivered against the Purpose; the retrospective itself and the move to `plans/completed/` belong to the retro stage that runs after the last milestone, not to any milestone here.

After M1 (2026-12-19 UTC). Delivered against the Purpose: the two Stage 2 prompts hold placeholder examples only and the rule block; the Stage 1 prompt returns "unknown" for the method unless the text states it; a substantive `ItemRewrite` may have no `why_it_matters`; an item with no description and a title under 100 characters has its `why_it_matters` removed by code on the worker path and the batch-ingest path, and its user message says the title is its only text. Not yet delivered: the retry in place of the cut (M2), the dollar and bracket checks (M3), the batch path's voice and the whole CivicClerk description (M4), the golden set (M5), the versions, spec and decisions (M6). No carve-out against M1's acceptance. Nothing was measured on a real model: what the new prompts do to real items is the operator's comparison (step 2).

After M2 (2026-12-19 UTC). Delivered against the Purpose: a headline or "why it matters" that is too long is sent back to the model once, with the length and the cap stated, and is never cut, on the worker path and the batch-ingest path through the one function `settle_rewrite`; a second answer still too long is stored with no headline and no "why it matters", the model's scores, and the reason under `text_fallback` in `score_overrides`, so the card shows the city's title; such a row reaches the meeting summary's input by its title; an API error during the batch path's live retry settles the row without the retry and the batch goes on; `_truncate_overlong_strings` is deleted. Not yet delivered: the dollar and bracket checks (M3), the batch path's voice and the whole CivicClerk description (M4), the golden set (M5), the versions, spec and decisions (M6). Nothing was measured on a real model: how often a real answer is retried or falls back is the operator's comparison (step 2). No carve-out against M2's acceptance. Next is M3, the dollar check.

After M3 (2026-12-19 UTC). Delivered against the Purpose: code checks every dollar figure in an item's headline and "why it matters" against the item's title and description, with no tolerance, and refuses a line that holds a bracketed placeholder; either is sent back to the model once with the figure, the figures the text gives, or the placeholder named; a second failure stores no headline and no "why it matters", the model's scores, and the reason under `text_fallback`, so the card shows the city's title, on the worker path and the batch-ingest path through the one `settle_rewrite`; a cached answer that fails the check is asked afresh. Not yet delivered: the batch path's voice and the whole CivicClerk description (M4), the golden set (M5), the versions, spec and decisions (M6). Nothing was measured on a real model: how many real answers are sent back or fall back under the strict rule is the operator's comparison (step 2), which the Purpose names as the evidence that decides whether the rule ships as written. No carve-out against M3's acceptance. Next is M4, the batch path's voice and CivicClerk descriptions whole.

After M4 (2026-12-19 UTC). Delivered against the Purpose: the batch path chooses the upcoming or completed voice by the meeting's date, as the daily worker does, and tells the model the city's name; at ingest the voice is judged as of the Chicago day the batch was submitted, so the live retry carries the prompt the batch request did and the row is stored with that voice and version, whatever day it is ingested; `src/docket/ai/batches.py` reads its API key through `docket.config` and says so plainly when there is none; a CivicClerk item's description is stored whole, and `docs/specs/civicclerk-ingest.md` and the root `README.md` say so. Not yet delivered: the golden set and its command (M5), the versions, spec, decisions and debt rows (M6). Nothing was run against Anthropic or against a city's site: no batch was submitted, and no CivicClerk agenda was fetched, so a description longer than 300 characters has been seen only in a test. Items already stored keep their cut descriptions. No carve-out against M4's acceptance. Next is M5, the golden set and its command.

After M5 (2026-12-19 UTC). Delivered against the Purpose: a checked-in golden set, `tests/fixtures/golden_summaries/cases.json`, of the twenty-five cases with a rule for fifteen controls beside them, and a README saying where the cases come from and what was left out; a test that every quoted faulty line fails its own case's check; and the command `scripts/golden_summaries.py`, whose `check` prints the size of the set, whose `capture` fills the items and the controls from a database without writing to it, and whose `compare` refuses to run without `--limit`, runs each captured item through Stage 1 and Stage 2 as the code stands without reading or writing the response cache, and writes the stored lines beside the new ones with a count per kind of fault, the three ways an item can have no new headline shown apart, the controls' counts, the model calls, the retries, the fallbacks as a share, and the cost. Not yet delivered: the versions, spec, decisions and debt rows (M6). What has not been seen, and is the operator's: the set holds no item until the operator's capture (step 1), so no real caption has been matched to a case and nothing says yet how many of the 25 are found by their fragments; and no model has been called, so the comparison has run only on stubbed answers and the retry and fallback rates that decide whether the strict dollar rule ships are still unknown (step 2). One difference from the worker the operator should read the counts with: the comparison does not make the second Stage 2 call the worker makes when Stage 2 calls an item procedural against Stage 1's facts, so `marked_procedural` and the controls' `became_procedural` can count an item the worker would have asked about again (Surprises). No carve-out against M5's acceptance. Next is M6, the close.

After M6 (2026-12-19 UTC), the last milestone: what the six delivered against the Purpose. The Purpose names seven changes; each is in the code, held by tests on stubbed model answers, and stated in `docs/specs/item-summaries.md`. (1) Both Stage 2 prompts hold placeholder examples only and the only-what-the-text-says rule block, and the Stage 1 prompt returns "unknown" for how a purchase was made unless the text says (M1). (2) An item with no description and a title under 100 characters has a headline and no "why it matters", by code (M1; decision `0146`). (3) A line that is too long is sent back to the model once and never cut (M2; `0147`). (4) Code checks every dollar figure in the two lines against the item's title and description with no tolerance and refuses a bracketed placeholder; a second failure stores no headline and no "why it matters", the card shows the city's title, and the row still reaches the meeting summary's input by its title (M2, M3; `0147`, `0148`). (5) The batch path chooses the voice by the meeting's date, judged as of the day the batch was submitted, and names the city (M4; `0149`). (6) A CivicClerk description is stored whole (M4). (7) A golden set of twenty-five cases with a rule for fifteen controls, and a command that checks it, captures its items and compares old against new with a count per kind of fault (M5; `0150`). M6 raised the three prompt versions to 5, 101 and 2, so a row written from here on says which prompts wrote it and no answer cached under the old prompts is returned; wrote the spec and listed it; brought `docs/birmingham/04-ai-summaries.md` into agreement; graduated five decisions (`0146` to `0150`); and wrote the debt rows (`D229` to `D231`; `D9`, `D34`, `D49` edited).

What the Purpose promises that is not delivered by any session, and is the operator's (`D229`): "the operator can measure whether that is so" is built and not yet done. No real model has been called under the new prompts, so nothing observed says the named faults are gone from real lines; the golden set holds no item until the operator's capture; and the Purpose's own second warning stands unanswered, that 115 of 273 stored lines with a figure would fail the strict dollar check, with the retry and fallback rates of the real comparison being the evidence that decides whether the rule ships as written. No production row is changed and none holds the new versions. The cards of the ten Birmingham meetings show the old lines until the operator's step 5.

What remains as debt: the batch request sends no policy badge list (`D230`); CivicClerk items stored earlier keep their cut descriptions (`D231`); the score pin is re-deferred (`D49`); and the things the Revision note lists as left out on purpose (outcomes from the minutes, counting and summing in code, amount roles in the schema, checks on counts, dates and names), which the spec's "What is not built" repeats. The comparison differs from the worker in not making the second Stage 2 call of `reconcile_stages` (after M5, above).

No carve-out against M6's acceptance. No milestone is next: M6 is the plan's last. The retrospective and the move to `plans/completed/` are the retro stage's, and this session did neither.

## Context and Orientation

### The repository, for a reader new to it

docket.pub is a Python 3.10 application (Flask, PostgreSQL) that ingests Alabama city council records and publishes them. `AGENTS.md` at the repository root is the map; `docs/PRINCIPLES.md` holds six rules, of which three bind this work. "Source or silence": a value the source does not supply is shown as missing, and a model summary that states a name, date or dollar amount not strictly present in the source text is a violation. "Evidence or silence": a change to a data pipeline is compared old against new on real rows before it ships (decision `0028`, `docs/decisions/0028-pipeline-changes-are-compared-on-real-data.md`). "Production is not a sandbox": a command that calls the Anthropic API takes a `--limit`.

The one check command is `./tools/verify`, run from the worktree root with that checkout's own `venv/`. It builds a throwaway database, runs every test tier that makes no real model call, and ends with `verify: all 6 checks passed in <N>s.`; `AGENTS.md` Commands states its duration and budget. Never run bare `pytest`: `tests/conftest.py` refuses any database not named `docket_test_*`. To run chosen test files by hand, use the line in Concrete Steps, which builds and drops its own database.

### The item pipeline today

An agenda item is a row of `agenda_items` with a `title`, a `description` (often empty), a `sponsor`, a `dollars_amount` (the largest figure a regex found in the text), and the columns the model fills. The code is under `src/docket/ai/`.

"Stage 1" is fact extraction, `src/docket/ai/extraction.py`: `extract_facts_for_item(item)` sends `SYSTEM_PROMPT` and a user message built by `build_user_message(item)` to the item model (Haiku 4.5) with a forced tool call (`STAGE1_TOOL`), and validates the answer as `StructuredFacts` (`src/docket/ai/extraction_schema.py`), one field of which is `procurement_method`, one of `competitive`, `sole_source`, `no_bid`, `rfp`, `emergency`, `unknown`, `not_applicable`. The prompt today says "choose the most specific applicable value". `EXTRACTION_PROMPT_VERSION` is 1.

"Stage 2" is the rewrite, `src/docket/ai/rewrite.py`: `rewrite_item(item, facts, enabled_policy_badges)` sends one of two system prompts and a user message built by `build_user_message(item, facts, enabled_policy_badges, extra_instruction=None)`, with the forced tool call `STAGE2_TOOL`, and validates the answer as `ItemRewrite` (`src/docket/ai/rewrite_schema.py`). The "voice" is which prompt is sent: `select_item_voice(item)` returns `(SYSTEM_PROMPT_UPCOMING, 'upcoming', ITEM_REWRITE_PROMPT_UPCOMING_VERSION)` when `item.meeting_date` is today or later in Chicago time, and `(SYSTEM_PROMPT, 'completed', ITEM_REWRITE_PROMPT_VERSION)` otherwise, including when the item has no `meeting_date` attribute. The versions are 100 and 4 (two number families by design, decision `0016`). Both prompts' examples carry invented specifics: on `origin/main` the five strings "Sole-source:", "abandoned house", "use-of-force claim", "~3,400 households" and "summer 2027" are at lines 126 to 161 and 260 to 284 of `rewrite.py`, beside "Acme Industries", "Flock", "Hidden Lake", "123 Main", "Highway 280" and several dollar figures.

`ItemRewrite` holds `is_substantive`, `headline` (at most 80 characters), `why_it_matters` (at most 280), two 0 to 10 scores with rationales, `suggested_badge_slugs` and `confidence`. Its validator `procedural_consistency` asserts that a non-substantive item has no headline, no `why_it_matters` and no scores, and that a substantive item has a headline of at least 10 characters, a non-empty `why_it_matters`, and both scores.

When validation fails, `rewrite_item` today coerces unknown enum values, then calls `_truncate_overlong_strings` (defined in `extraction.py`), which cuts an over-length `headline` or `why_it_matters` at the cap, then, if only validator assertions remain, calls `_retry_with_assertion_feedback` once (one more model call with the bad answer and the error appended to the user message), and raises `AIPermanentRowError` if that fails. Three tests pin the cut: `test_overlong_headline_is_truncated_to_max_length` and `test_truncate_overlong_strings_uses_max_length_from_ctx` in `tests/unit/test_rewrite.py`, and `test_validate_stage2_payload_truncates_overlong_headline` in `tests/unit/test_batch_ingest.py`.

A model answer that passed is cached in the table `ai_response_cache` under a key of model, prompt version and user message (`src/docket/ai/cache.py`). A prompt edit without a version rise does not change the key, so until M6 raises the versions a cached answer written under the old prompt is returned for an unchanged item. That is why the golden comparison must not read the cache.

`src/docket/ai/pipeline.py` runs an item: `process_item(item, conn=None)` does the no-model checks ("Wave 0": withdrawn, procedural, and `evaluate_data_quality` in `src/docket/ai/wave0.py`, which lets a title of 60 characters or more stand in for a missing body, decision `0017`), then Stage 1, then `_rerun_from_stage2`, which calls `rewrite_item`, may call it once more with an override when `reconcile_stages` (`src/docket/ai/reconcile.py`) says Stage 2 called an item procedural against Stage 1's facts, and ends in `finalize_from_rewrite(item, facts, rewrite, ...)`. That function applies the score floors and, in one transaction ("Phase C"), writes `headline`, `why_it_matters`, the scores, `ai_confidence`, `ai_rewrite_version`, `ai_rewrite_voice` (both from `select_item_voice(item)`), `score_overrides` (a JSON object with the keys `conflicts`, `original_ai_significance`, `final_significance`, `original_ai_consent`, `final_consent`, `triggers`, `admin_override_used`), `ai_generated_at` and `processing_status`.

Two paths reach that write. The worker path: the daily task `ai_items` calls `_process_items_v3` in `src/docket/ai/worker.py`, which claims up to 200 rows with `claim_items_v3_sql()` (only rows whose `processing_status` is `pending` and whose extraction or rewrite version is below the current one, newest meeting first; the query lifts `m.meeting_date`) and calls `pipeline.process_item`. The batch path: the operator's CLI (`python -m docket.ai.cli --wave N --stage S`) calls `run_wave` in `src/docket/ai/backfill_driver.py`, whose `iterate_pending_items` selects items without `meeting_date`, and `submit_batch` in `src/docket/ai/batches.py`, whose `build_stage2_request` always sends the completed-voice `SYSTEM_PROMPT`; later `ingest_batch` in `src/docket/ai/batch_ingest.py` reads each result, `_load_item_view(item_id)` rebuilds the item without `meeting_date`, `_validate_stage2_payload(payload, item_id, retry_ctx=...)` repeats the coerce, cut and assertion-retry ladder, and `finalize_from_rewrite` writes the row. So the batch path today sends the completed prompt and stores voice `completed` and the completed version on every row, whatever the meeting's date.

### What a reader sees

A card is rendered by `src/docket/web/templates/partials/smart_brevity_card.html`, which picks a variant by status and, for any row whose `ai_rewrite_version` is 3 or more, includes `card_smart_brevity.html`, a thin wrapper over `partials/_card_shell.html`. The shell prints `item.headline or item.title` as the link and prints the `<p class="why">` paragraph only when `item.why_it_matters` is set; for an upcoming meeting whose stored voice is not `upcoming` it prints the title and no paragraph. The item page, `src/docket/web/templates/item_detail.html`, uses `item.headline or item.title` for its title and heading and prints the "why" paragraph only when the field is set. So a row with a headline and no `why_it_matters`, and a row with neither, both render today without a template change; M1 adds the tests that pin it.

### Who reads what this plan changes

This plan lets two columns hold combinations they did not hold after a model's substantive answer, and gives two version columns new values. Every reader was opened; none needs an edit.

A substantive row with `headline` set and `why_it_matters` NULL (title-only items, and items where the model returns null). The card shell and the item page test the field before printing it. `MEETING_ITEM_ROWS_SQL` in `src/docket/ai/worker.py`, which builds the meeting summary's input, joins the two with `COALESCE(' — ' || NULLIF(why_it_matters, ''), '')` and so sends the headline alone. The search-card stage, `src/docket/ai/transcripts/cards.py`, prints the headline on its own line (`site headline:`) and `site summary: none` for such an item, which is true of it; no edit. `src/docket/services/query.py` selects the column and passes it through `src/docket/models/agenda.py`, which holds it as an optional string.

A substantive row with `headline` NULL and `why_it_matters` NULL but both scores set (the fallback). Rows with a NULL headline and status `completed` already exist: Stage 2's own procedural verdict writes them, and so does the admin's "accept Stage 2" action in `src/docket/services/conflict_resolution.py`. The card and the item page print the title. `src/docket/services/briefing.py` uses `COALESCE(ai.headline, ai.title)` for its labels, and its dollar check `passes_dollar_check` (not changed by this plan) then relies on the title and description alone. `MEETING_ITEM_ROWS_SQL` selects rows `WHERE headline IS NOT NULL OR (summary IS NOT NULL AND ...)`, so as the code stands a fallback row would be left out of the meeting summary's input. The author called that the conservative outcome; the revision of 2026-12-18 reverses it (Decision Log): M2 adds the fallback row to that query, by its title, and leaves out, as today, a row with no headline that is not a fallback (Stage 2's procedural verdict). `score_overrides` is `JSONB` (migration 013), so the `?` operator applies. The Python readers of an `ItemRewrite` in memory were searched as well: `reconcile_stages` reads `is_substantive` only, and `finalize_from_rewrite` passes the two strings to the UPDATE; none calls a method on a headline that may now be `None`. The search vector trigger uses `coalesce(NEW.headline, '')`.

`score_overrides` gains the key `text_fallback`. Its readers (`src/docket/ai/calibration.py`, `src/docket/services/calibration.py`, `src/docket/ai/badges_process.py`, `src/docket/services/conflict_resolution.py`, `src/docket/web/admin.py`) each read named keys with `->` or `->>`; none lists the keys.

`ai_rewrite_version` 5 and 101, `ai_extraction_version` 2 (M6). Every template and view compares the rewrite version with a floor of 3 (`smart_brevity_card.html`, migration 026's materialized view); the calibration report groups by the version and so starts a new group; `claim_items_v3_sql` compares both columns with `<` against the current constants and claims only `pending` rows, so raising the constants reprocesses nothing by itself.

`ai_rewrite_voice` `upcoming` written by the batch path (M4). Its readers are the card shell and the item page, which show model text for an upcoming meeting only when the stored voice is `upcoming`, and the worker task `recast_post_meeting_ai` in `src/docket/worker/tasks.py`, which the morning after a meeting sets rows whose stored voice is `upcoming` and whose status is `completed` back to `pending`. Each does for a batch-written row what it does today for a worker-written one.

### The words the old rules are stated with

The author searched for them on 2026-12-18 with `git grep -n -i` over everything but `docs/superpowers/`, `plans/completed/` and `docs/research/`. Each hit is an edit or a leave-alone.

The 300-character cut: `src/docket/adapters/civicclerk.py` lines 507 and 524 (edit, M4); `docs/specs/civicclerk-ingest.md` line 83, "and cut at 300 characters" (edit, M4); `README.md` line 337, the comment "Extended description (up to 300 chars)" (edit, M4); `tests/unit/test_civicclerk.py` `test_long_description_truncated` and the last block of the description test near line 996 (restate, M4). `src/docket/services/briefing.py` lines 742 and 746 and `tests/web/test_city_briefing_a11y.py` speak of a 300-character meta description on the city page, another rule; leave alone.

The cut of an over-length string: `_truncate_overlong_strings` in `src/docket/ai/extraction.py` (delete, M2), its two call sites in `rewrite.py` and `batch_ingest.py` and the comments and error texts beside them that say "truncation" (edit, M2), the module docstring of `batch_ingest.py` ("overlong headlines ... follow the same coerce-then-retry pattern"; edit, M2), and the three tests named above (restate, M2).

"completed-voice" appears in comments of `rewrite.py`, `worker.py`, `client.py`, `_card_shell.html`, `tasks.py` and three test files describing the voice rule itself, which stays true; leave alone. The docstring of `iterate_pending_items` lists the attributes a batch item carries; edit in M4 to add `meeting_date`.

### The research and what it names

`docs/research/2026-12-18-summary-comparison/README.md` describes three files. `birmingham-summary-comparison.md` gives the verdict tables and named examples for five meetings graded against agenda PDFs (2026-11-17, 2026-11-24, 2026-12-01, 2026-12-08, 2026-12-15; 388 items) and five graded against official minutes (2026-09-01, 2026-09-08, 2026-09-15, 2026-09-22, 2026-09-29; 325 items). `summarization-methods.md` compares the pipeline with published civic projects and recommends, among other things, placeholder examples, a rule that a cost or count absent from the source is left out, rejection in place of truncation, a strict figure check in code, a golden set, and the batch-path fix. The per-item grading behind the tables is not in the repository. The golden set in this plan therefore holds only the cases the comparison document quotes; Interfaces and Dependencies lists all twenty-four, and a twenty-fifth read from production on 2026-12-18.

### Debt rows this plan accounts for

Found by searching `docs/DEBT.md` for the path and the bare name of every file the Plan of Work edits, on 2026-12-18.

`D9` (no present-tense spec for the AI pipeline; trigger "The first plan touching each area reflects its behaviour into `docs/specs/`"): tripped. M6 writes `docs/specs/item-summaries.md` for the item pipeline and edits the row to say so; the meeting summary stays without a spec and the row keeps it.

`D49` (trigger "The next change to the rewrite tool schema pins both scores to whole numbers"; its Where column lists `rewrite_schema.py` and `rewrite.py`): tripped by M1's and M2's edits to `ItemRewrite`, although `STAGE2_TOOL` itself is not edited. Re-deferred: pinning the scores changes what the model may return for a field the goal does not touch, and the calibration readers already round. M6 adds a dated sentence to the row saying that this plan changed `ItemRewrite`'s validator and added a field set by code, changed no score field, and re-deferred the pin.

`D34` (four modules read `os.environ` directly; original trigger "Next plan touching each module routes the read through config"): tripped for `src/docket/ai/batches.py`. Paid for that module in M4 (`submit_batch` reads `docket.config.ANTHROPIC_API_KEY`); M6 removes `batches.py` from the row and leaves the other three modules, which this plan does not touch.

`D92` (the domain layers open their own transactions; "until then a plan that adds such a statement names this row"): named. This plan adds no transaction block under `src/docket/ai/`: M4 adds one column to two existing SELECTs (`iterate_pending_items`, `_load_item_view`) and one column to the SELECT at the top of `ingest_batch`, and the fallback reason travels in the existing Phase C UPDATE. The golden capture's one SELECT is in a service module. M6 adds nothing to the row unless a session had to add a block, in which case it says where.

Not tripped, with the words of the trigger that say so. `D8` (`pipeline.py`, `batch_ingest.py`: "Next change to badge policy"): no badge policy changes. `D25` (`pipeline.py`: "Any change to the badge status contract"): none. `D47` (`pipeline.py` as the writer of `ai_generated_at`: "Public launch preparation, or the first reader-facing use of the timestamp"): neither. `D52`, `D87` and `D219` print for the bare name `pipeline.py` but name `src/docket/ai/transcripts/pipeline.py`, which this plan does not edit. `D83` (`worker.py`: "The next plan touching `is_cancelled_title`"): M2 edits `MEETING_ITEM_ROWS_SQL` in `worker.py` (revision of 2026-12-18) and does not touch `is_cancelled_title` or its import. `D179`, `D183`, `D186` (`civicclerk.py`, `civicclerk-ingest.md`): their triggers are the operator asking for item pages before 2024-06-25, a stored Mobile agenda found to differ from the city's, and how meetings before a city's floor are shown; storing a description whole touches none. `D178` and `D189` name `civicclerk-ingest.md` for the operator's steps of another plan and for missing Mobile minutes. `D70` (decision and debt numbers allocated by hand) binds M6: see Identifiers. `D12` (Birmingham consent items skipped as `no_agenda_text`) is excluded by the goal. `D37` (the unit tier deletes rows; "The next touch of `tests/unit/test_ai_worker_claim.py`"): that file is not touched. The nine rows that print for `README.md` each name another README (under `content/how-it-works/`, the transcriber's) or a trigger with no words about the root README's dataclass listing.

### Work in flight

`plans/active/` held no other plan on 2026-12-18 and `gh pr list --state open` printed `[]`. No open work touches these files.

### Identifiers

A decision number or a debt row id is not spent here. M6 takes, for each new decision file and each new debt row, the lowest number above every one in `docs/decisions/` and `docs/DEBT.md` on its own branch and on `origin/main` as last fetched (`git ls-tree --name-only origin/main docs/decisions/`), and says in its Progress note that open pull requests were not read, since a milestone session has no network; the retro stage and the operator read them (`D70`). On 2026-12-18 the highest decision on `origin/main` was `0145` and the highest debt row `D228`; both figures will be stale by M6 and are given only so a reader can see the rule applied.

## Plan of Work

### M1. The prompts, and the item whose only text is its title

Create `src/docket/ai/rewrite_guard.py`, a pure module (standard library only, no database, no network) with one function for now, `is_title_only(item) -> bool`: true when `(getattr(item, 'description', None) or '').strip()` and `(getattr(item, 'raw_text', None) or '').strip()` are both empty and `len((getattr(item, 'title', None) or '').strip())` is under the module constant `TITLE_ONLY_MAX_CHARS = 100`. A second function, `has_no_description(item) -> bool`, is the first half alone.

In `src/docket/ai/rewrite.py`, rewrite `SYSTEM_PROMPT` and `SYSTEM_PROMPT_UPCOMING`. Keep each prompt's structure (what the model receives, the procedural and substantive split, the five numbered tasks, the banned words, the confidence rule, and in the upcoming prompt the VOICE block with its list of banned past-tense verbs, which `tests/unit/test_voice_selection.py` checks). Replace every example, good and bad, in the headline lists, the why-it-matters lists, the parenthetical about a second sentence, and the "DO NOT MARK PROCEDURAL" paragraph, with the placeholder examples given in Interfaces and Dependencies, so that neither prompt contains a dollar sign followed by a digit or any of the invented names. Add the rule block given there, word for word, to both prompts after the numbered tasks. Change `build_user_message` so that for an item with no description (`has_no_description`, whatever the title's length) the description line reads `Description: (none; the title is this item's only text)`; for every other item the message is byte for byte what it is today, which keeps their cache keys. The rule block tells the model what to do with a short title and with a long one.

In `src/docket/ai/rewrite_schema.py`, change the substantive branch of `procedural_consistency`: `why_it_matters` may be `None`; when it is not `None` it must be non-empty after stripping. Everything else in the validator stands. In `rewrite.py` add `apply_title_only(rewrite, item) -> ItemRewrite`, which returns `rewrite.model_copy(update={"why_it_matters": None})` when `is_title_only(item)` and `rewrite.is_substantive`, and the rewrite unchanged otherwise; call it in `rewrite_item` on the validated result on both the cache-hit and the cache-miss path, and in `_ingest_stage2_message` of `src/docket/ai/batch_ingest.py` on the result of `_validate_stage2_payload` before `finalize_from_rewrite`. The retry feedback text in `_retry_with_assertion_feedback` stops saying that `why_it_matters` is required, if it does (today it names only the scores and the headline).

In `src/docket/ai/extraction.py`, replace the two lines of `SYSTEM_PROMPT` that begin "For procurement_method, choose the most specific applicable value" with the paragraph given in Interfaces and Dependencies. `STAGE1_TOOL` and `StructuredFacts` are not changed.

Tests, written first and seen to fail: in `tests/unit/test_rewrite.py` (or a new `tests/unit/test_rewrite_prompts.py`), for each of the two Stage 2 prompts, that it contains none of the five strings and none of "Acme", "Flock", "Hidden Lake", "123 Main", "Highway 280", "3,400", that `re.search(r"\$\s?\d", prompt)` finds nothing, and that its lower-cased text contains each of the phrases "leave it out", "first reading", "public hearing", "apply for", "ceiling", "cumulative", "requested", "only text", "placeholders", "never round", "cents" and "not a source"; in `tests/unit/test_extraction.py`, that the Stage 1 prompt contains "unless the item's text states" and no longer contains "choose the most specific applicable value"; in `tests/unit/test_rewrite_schema.py`, that a substantive `ItemRewrite` with `why_it_matters=None` validates and one with `"   "` is still refused (the existing `test_why_it_matters_whitespace_rejected` stands); in `tests/unit/test_rewrite.py`, that `rewrite_item` on an item with `description=None` and a title of 99 characters returns a rewrite whose `why_it_matters` is `None` although the stubbed model returned one, that the same item with a title of 100 characters keeps the model's `why_it_matters`, that the user message for both holds the title-only line, and that the user message for an item with a description is unchanged; `is_title_only` itself at 99 and 100 characters, with a description of spaces only, and with `raw_text` set; in `tests/unit/test_batch_ingest.py`, the same result through `_ingest_stage2_message`; in `tests/unit/test_card_shell.py`, that an item with a headline and no `why_it_matters` renders no `<p class="why">`, and that an item with no headline and a 200-character title renders the whole title inside the card link.

### M2. Too long is sent back once, never cut

In `src/docket/ai/rewrite_schema.py` add the field `text_fallback: str | None = None` to `ItemRewrite`, documented as set by code and never by the model, and extend the validator: when `text_fallback` is set the item must be substantive, `headline` and `why_it_matters` must both be `None`, and both scores must be present; when it is not set the rules are M1's. Remove `max_length=1500` from `significance_rationale` and `consent_placement_rationale` (Decision Log), so that headline and `why_it_matters` are the only strings with a cap.

In `src/docket/ai/rewrite.py` add the shared function `settle_rewrite` with the signature in Interfaces and Dependencies, and make it the only place that turns a Stage 2 tool answer into an `ItemRewrite`. Its steps: remove any `text_fallback` key from the payload; coerce unknown enums as today; validate. A validation error that holds anything other than `string_too_long` on `headline` or `why_it_matters` and validator assertions raises `AIPermanentRowError` at once, as a schema mismatch does today. Otherwise collect the problems as sentences (for length: which field, how long it is, the cap, and that it will not be cut). With no problems, apply the title-only rule (M1's `apply_title_only`) and return. With problems and `retry` true, make one more model call through `_retry_with_feedback` (the renamed and generalised `_retry_with_assertion_feedback`: same call shape, same usage emission, the feedback text given in Interfaces and Dependencies appended after any `extra_instruction`), and examine the new answer the same way. If problems remain, or `retry` is false: when a problem other than length remains, raise `AIPermanentRowError`; when only length remains, validate the last payload again, as it stands after enum coercion, with `headline` and `why_it_matters` set to `None` and `text_fallback` set to the reason sentence, log it at warning level with the item id, and return that (if this validation fails, raise `AIPermanentRowError`). When a retry is made, `settle_rewrite` logs one line at info level with the item id and the problems, so the two paths' logs show how often it happens.

`rewrite_item` calls `settle_rewrite` on a fresh answer and caches the payload of the answer that was accepted, and caches nothing when the result carries `text_fallback`. On a cache hit it calls `settle_rewrite(..., retry=False)` on the cached payload and treats an exception or a `text_fallback` result as a miss. In `src/docket/ai/batch_ingest.py`, `_validate_stage2_payload(payload, item_id, *, retry_ctx)` takes `retry_ctx` as a required keyword and delegates to `settle_rewrite` with `retry=True`; the separate `apply_title_only` call M1 put in `_ingest_stage2_message` is removed, since `settle_rewrite` now applies it. On this path only, an `anthropic.APIError` raised by the retry's model call (a rate limit, a dropped connection, a server error; the client is built with `max_retries=0`) is caught in `_validate_stage2_payload`, logged at warning level, and answered by calling `settle_rewrite` again on the first payload with `retry=False`, which stores the fallback when the problems are of the fallback kind and raises `AIPermanentRowError` otherwise; the batch goes on to its next row. The reason then ends "; the retry could not be made" where it otherwise ends "after one retry". `ingest_batch` counts the rows whose rewrite carried `text_fallback`, returns the count under the key `fell_back`, and `poll_and_ingest` adds it to its closing log line. The worker path is unchanged in this respect: there the error leaves `process_item` as it does today and the row is tried again on a later run. Delete `_truncate_overlong_strings` from `src/docket/ai/extraction.py` and its imports. Correct the comments, docstrings and error texts listed in Context that speak of truncation.

In `src/docket/ai/pipeline.py`, `finalize_from_rewrite` adds `"text_fallback": rewrite.text_fallback` to the `score_overrides` JSON only when it is set.

In `src/docket/ai/worker.py`, `MEETING_ITEM_ROWS_SQL` gains the fallback row (Decision Log): its `CASE` gets a second arm, `WHEN score_overrides ? 'text_fallback' THEN title`, between the headline arm and `ELSE summary`, and its `WHERE` gets a second alternative, `OR (processing_status = 'completed' AND score_overrides ? 'text_fallback')`. Nothing else in the meeting-summary path changes. The statement is run with psycopg2 parameters, in which a bare `?` is not a placeholder; the session confirms that by running the test below, and writes `jsonb_exists(score_overrides, 'text_fallback')` if it is wrong.

Tests, written first and seen to fail: the three tests that pin the cut are restated to assert that an over-length headline produces exactly two calls to the stubbed client, that the second call's user message holds the length sentence, and that the stored headline is the second answer's, whole; that two over-length answers produce a rewrite with `headline is None`, `why_it_matters is None`, both scores, and a `text_fallback` naming the length, with nothing written to the cache; that an over-length `why_it_matters` behaves the same; that no returned string is a prefix of the over-length one; the same two cases through `_validate_stage2_payload` with a `retry_ctx`; that a second answer with null scores still raises `AIPermanentRowError`; in `tests/unit/test_rewrite_schema.py`, the `text_fallback` rules and that a 2,000-character rationale validates; and one integration test (beside the Phase C tests in `tests/integration/test_pipeline_e2e.py`) that a fallback rewrite stores `headline` NULL, `why_it_matters` NULL, both scores, status `completed`, and `score_overrides->>'text_fallback'` not NULL; in the same file, that `MEETING_ITEM_ROWS_SQL` run for a meeting seeded with one fallback row, one row with a headline and one `completed` row with no headline and no `text_fallback` key returns two rows, the fallback's with its whole title as `summary`, and not the third; in `tests/unit/test_batch_ingest.py`, that an `anthropic.APIError` raised by the stubbed retry call on an over-length answer gives a fallback whose reason ends "the retry could not be made" and raises nothing, and that the same error on an answer with null scores raises `AIPermanentRowError`. Existing tests that name `_retry_with_assertion_feedback` or `_is_assertion_only_error`, or call `_validate_stage2_payload` without a `retry_ctx`, are restated against the new names with a context built from their file's own item and facts helpers.

### M3. The dollar check

Add to `src/docket/ai/rewrite_guard.py` the reader and the checks specified in Interfaces and Dependencies: `Figure`, `dollar_figures(text)`, `unsupported_figures(written, title, description)` and `placeholder_brackets(text)`. In `settle_rewrite`, after an answer validates and is substantive, run `unsupported_figures` and `placeholder_brackets` on the headline and on `why_it_matters` separately, the first against `item.title` and `item.description`; each unsupported figure is a problem sentence naming the field, the figure as written, and the figures the text gives (or that it gives none), and each bracketed span is a problem sentence naming the field and the span and saying to write the value from the text or leave it out. The retry and fallback rules are M2's: one retry in all, and a second answer whose only remaining problems are length, unsupported figures or brackets takes the fallback with a reason naming them. A cached payload that now fails the check is a miss, by M2's rule.

Tests, written first and seen to fail: in a new `tests/unit/test_rewrite_guard.py`, every worked example of Artifacts and Notes, Expected readings, as a parametrised case, including the two that tell this rule from the others (the briefing's tolerance and the existing reader) and the rows added on 2026-12-18; that `placeholder_brackets` returns every bracketed span of a line and nothing for a line without one, and that every `[...]` span found by a regular expression in the two Stage 2 prompts is returned by it; in `tests/unit/test_rewrite.py`, that a headline holding `[amount]` produces two client calls and, when the second answer still holds a bracket, the fallback; that a headline with a figure the item's text lacks produces two client calls with the figure named in the second message, that a supported second answer is stored whole, that a second unsupported answer gives the fallback with `text_fallback` naming the figure, that a figure in `why_it_matters` alone is caught, and that an item whose text gives the figure passes on the first call; the first two through the batch path. The existing fixtures need care: `VALID_SUBSTANTIVE_RESPONSE` in `tests/unit/test_rewrite.py` has the headline "Council awards $4.2M HVAC contract to Acme" over an item whose title and description hold no figure, so `make_item`'s title gains "$4,200,000"; `tests/integration/test_pipeline_e2e.py` uses "Council awards $75K janitorial contract" and its item text must hold $75,000 wherever the real `rewrite_item` runs under a stubbed client. Find the rest with `git grep -n 'headline.*\$[0-9]' -- tests/unit tests/integration`; a test that stubs `rewrite_item` itself or builds an `ItemRewrite` directly does not pass through the guard and needs no change.

### M4. The batch path's voice, and CivicClerk descriptions whole

In `src/docket/ai/rewrite.py`, `select_item_voice(item)` compares `item.meeting_date` with `getattr(item, 'voice_as_of', None)` when that is a date, and with today's Chicago date otherwise; the docstring says the attribute is set by the batch path to the day the batch was submitted. In `src/docket/ai/backfill_driver.py`, `iterate_pending_items` adds `m.meeting_date` to its SELECT and to each item it yields, and joins `municipalities` on `m.municipality_id` to add its `name` as `city_name`, as `_load_item_view` in `batch_ingest.py` already does, so that the batch request's user message begins `City: <the city's name>` and not `City: Unknown`. In `src/docket/ai/batches.py`, `build_stage2_request` takes its system prompt from `select_item_voice(item)`; the unused import of the completed prompt goes; `submit_batch` builds its client with `docket.config.ANTHROPIC_API_KEY` and raises `RuntimeError("ANTHROPIC_API_KEY is not set")` when it is `None`, and the module no longer imports `os`. In `src/docket/ai/batch_ingest.py`, `ingest_batch` also selects `submitted_at` from `ai_batches` (a `TIMESTAMPTZ`), converts it to a Chicago date, and passes it down to `_load_item_view(item_id, voice_as_of)`, which adds `m.meeting_date` to its SELECT and sets both `meeting_date` and `voice_as_of` on the item view. The retry inside `settle_rewrite` and the stored voice and version in `finalize_from_rewrite` both go through `select_item_voice(item)` and so follow the same date with no further change.

In `src/docket/adapters/civicclerk.py`, the description is no longer cut: `description=desc or None`, and the name `truncated_desc` goes. Edit `docs/specs/civicclerk-ingest.md` line 83 to end "...when the name had a "(submitted by ...)", stored whole", and add to its Known limits one sentence: an item stored before this change keeps its description as cut at 300 characters, because a stored agenda is not fetched again. Edit the comment at `README.md` line 337 to "Extended description, as the city gives it".

Tests, written first and seen to fail: in `tests/unit/test_voice_selection.py`, that an item with a meeting date after `voice_as_of` gets the upcoming prompt, voice and version even when the meeting date is before today, and the reverse; in `tests/unit/test_batches.py`, that `build_stage2_request` for an item whose meeting is tomorrow carries `SYSTEM_PROMPT_UPCOMING` and for one with a past date or no date carries `SYSTEM_PROMPT`, and that `submit_batch` raises the `RuntimeError` when the config value is `None` (the five tests that patch `os.environ` with a test key patch `docket.config.ANTHROPIC_API_KEY` in its place); in `tests/unit/test_backfill_driver.py`, that a yielded item carries its `meeting_date` and its `city_name`, and in `tests/unit/test_batches.py` that the request built for it holds the city's name and not `City: Unknown`; in `tests/unit/test_batch_ingest.py`, that `_load_item_view` returns `meeting_date` and `voice_as_of`, and one test through `_ingest_stage2_message` that a batch submitted the day before a meeting and ingested the day after stores `ai_rewrite_voice = 'upcoming'` and the upcoming version; in `tests/unit/test_civicclerk.py`, `test_long_description_truncated` becomes a test that a 500-character description comes back 500 characters long, and the last block of the description test asserts the whole joined text of 290 characters, a space and "Submitted by Jane Roe, Clerk.".

### M5. The golden set and its command

Create `tests/fixtures/golden_summaries/cases.json` with the twenty-five cases of Interfaces and Dependencies, each with an empty `items` list, and the `controls` object with an empty `items` list, and a `README.md` beside it saying where the cases come from, that `items` is filled by the operator's capture and then never edited by hand, and what was left out and why. Create `src/docket/services/golden_summaries.py` with the functions specified in Interfaces and Dependencies (loading and validating the file, the capture read, the per-item checks, running one item through Stage 1 and Stage 2 without the cache, the tally, the report), and `scripts/golden_summaries.py`, a thin `argparse` front with three subcommands, `check`, `capture` and `compare`, in the manner of `scripts/golden_search.py` and `scripts/rematch_near_cue_votes.py`.

Give `extract_facts_for_item` and `rewrite_item` a keyword `use_cache: bool = True`; with `False` neither `cache_get` nor `cache_put` is called, so the comparison needs no database and never returns an answer written under an older prompt.

Tests, in `tests/unit/test_golden_summaries.py` (no database) and `tests/services/test_golden_summaries.py` (the capture read, on rows the test seeds and removes): the checked-in file passes `load_cases` and holds twenty-five cases with unique ids and failure types from the fixed list; every case's quoted fragment, taken from the comparison document and repeated in the case's `quoted` field, fails that case's own check (so a check that could not detect the documented fault fails the test); a file with a missing field, an unknown failure type or a duplicate id is refused with a message naming the case; capture finds an item by date and fragments, respects `take`, never gives one item to two cases, leaves a case with no match empty and reports it, fills the controls by their rule (eight with a dollar sign, seven without, none that a case took, none whose stored lines fail a computed check), and refuses a file that already holds items unless told to recapture; that an item with no new headline is counted under exactly one of `text_fallback`, `marked_procedural` and `model_error`; that a control whose stubbed answer is procedural is counted `became_procedural` and one whose old lines held a figure and whose new lines hold none is counted `lost_figure`; that the report gives each item's `procurement_method` and model calls, a retried item showing three; compare, with the model client stubbed and `cache_get` in both stage modules patched to raise if called, writes a report whose counts are exactly those of the stubbed answers, records a fallback and a model error without stopping, stops at `--limit`, and refuses to run with no `--limit`, no `--out`, or no captured item. The stubbed cases use invented item text that lives in the test, not in the checked-in set.

### M6. The close

Raise `ITEM_REWRITE_PROMPT_VERSION` from 4 to 5 and `ITEM_REWRITE_PROMPT_UPCOMING_VERSION` from 100 to 101 in `src/docket/ai/rewrite.py`, and `EXTRACTION_PROMPT_VERSION` from 1 to 2 in `src/docket/ai/extraction.py`, each once; no test pins the numbers (the author searched), and every reader uses a floor.

Write `docs/specs/item-summaries.md`, present tense: what the item model is shown; the rules both voices carry and that their examples are placeholders; the title-only rule; that a line is never cut, the one retry, the fallback and what a reader then sees; the dollar check, exactly what it reads and what it does not judge; how the voice is chosen on each path and what the batch path stores; the three versions; where a fallback is recorded and the query that counts them; the golden set, its file shape, its three commands with their refusals and exit codes, what the counts mean and that they are heuristics beside a report meant to be read; the operator's reprocessing order; and what is not built (outcomes from minutes, counting and summing in code, amount roles in the schema, checks on counts, dates and names, a tolerance for rounded figures, the batch path's missing badge list). It also states that a fallback row reaches the meeting summary's input by its title, what an API error during the batch path's retry does, and how the operator re-queues fallback rows. Add its row to `docs/specs/index.md` and remove "AI pipeline" from that file's closing sentence about areas without a spec only as far as the item pipeline goes. Bring `docs/birmingham/04-ai-summaries.md` into agreement in the fewest words: the Stage 2 paragraph's "A non-substantive answer must have every field empty" stays, and a sentence each says that a title-only item has no "why it matters", that a line is retried and never cut, that a dollar figure is checked against the item's text, with a link to the spec.

Graduate to `docs/decisions/`, in the format of `docs/decisions/DECISION_FORMAT.md` and numbered by the rule in Identifiers: the title-only rule; never cut, one retry, then the city's title; the strict dollar check and that it does not judge an amount's role; the batch path's voice by submit date; and the golden set as the old-against-new comparison of decision `0028` for item summaries. A session that settled something else durable adds it.

In `docs/DEBT.md`: add the row of the operator's steps, in the order of Validation and Acceptance, with the trigger "the pull request merges" (capture and compare come before the merge and the row says so); add a row for the batch path sending no badge list at submit (the city's name is sent since M4); add a row for CivicClerk items stored before M4 with a description cut at 300 characters; edit `D9`, `D34` and `D49` as Context says. Update this plan's Outcomes with what was delivered against the Purpose. Do not move the plan and do not write the retrospective.

## Concrete Steps

Every command is run from the worktree root, `.claude/worktrees/item-summaries-say-only-the-text` under the main checkout, with that worktree's `venv/`.

A milestone session starts and ends with the check command and records the last three lines of each run in its Progress note:

    ./tools/verify

Expected on success, not yet observed for any milestone: a line `verify: <N>s of the 360 s budget (AGENTS.md Commands).` followed by `verify: all 6 checks passed in <N>s.` Observed by M1's session at its start (79s) and at its close (80s); Artifacts and Notes, M1, has both. Observed by M2's session at its start (80s) and at its close (79s); Artifacts and Notes, M2, has both. Observed by M3's session at its close (79s); it made no starting run (Decision Log), and Artifacts and Notes, M3, has the closing run. Observed by M4's session at its close (78s); it made no starting run (Decision Log), and Artifacts and Notes, M4, has the closing run. Observed by M5's session at its close (79s); it made no starting run (Decision Log), and Artifacts and Notes, M5, has the closing run. Observed by M6's session at its close (78s); it made no starting run (Decision Log), and Artifacts and Notes, M6, has the closing run.

To run chosen test files by hand on a database of their own, keeping the whole output (replace `m1` with the milestone and the paths with the files in hand):

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_rewrite.py tests/unit/test_rewrite_schema.py -q -p no:cacheprovider -rfE > /tmp/item-summaries-m1.txt 2>&1; rc=$?; tools/test-db --drop --suffix m1; echo "exit $rc"; tail -3 /tmp/item-summaries-m1.txt

The author ran this form in this worktree on 2026-12-18 over the nine existing files the plan touches (`tests/unit/test_rewrite.py`, `test_rewrite_schema.py`, `test_extraction.py`, `test_batches.py`, `test_batch_ingest.py`, `test_backfill_driver.py`, `test_voice_selection.py`, `test_civicclerk.py`, `test_card_shell.py`); it printed `exit 0` and `182 passed, 1 warning in 2.47s`, and a `--collect-only` run counted 22, 11, 15, 20, 17, 14, 12, 66 and 5 tests in them. Those are the baselines; each new or parametrised test adds one per case.

The searches the acceptance clauses use, with what the author observed on 2026-12-18 before any work:

    git grep -n -e 'Sole-source:' -e 'abandoned house' -e 'use-of-force claim' -e '3,400 households' -e 'summer 2027' -- src/docket/ai/rewrite.py

printed eleven lines (126, 127, 144, 145, 155, 157, 160, 260, 261, 280, 283);

    git grep -c "_truncate_overlong_strings" -- src tests

printed `src/docket/ai/batch_ingest.py:2`, `src/docket/ai/extraction.py:1`, `src/docket/ai/rewrite.py:2`, `tests/unit/test_rewrite.py:3` (after M2, observed on 2026-12-19 UTC: it prints nothing and exits 1);

    git grep -n 'os.environ' -- src/docket/ai/batches.py

printed line 189 (after M4, observed on 2026-12-19 UTC: it prints nothing and exits 1); and

    git grep -n '\[:300\]' -- src/docket/adapters/civicclerk.py

printed line 507 (after M4, observed on 2026-12-19 UTC: it prints nothing and exits 1).

The golden command, from M5 on (observed by M5's session on 2026-12-19 UTC, exit 0; after the operator's capture the three counts after the first are no longer 0):

    venv/bin/python scripts/golden_summaries.py check

    golden summaries: 25 cases, 0 with captured items, 0 items, 0 controls

Each milestone commits as it goes; every commit changes this plan file (decision `0037`), a Progress entry's text is never reworded, and git hooks are never bypassed.

## Validation and Acceptance

### What each milestone's acceptance is

M1. `./tools/verify` ends `verify: all 6 checks passed`. The first search of Concrete Steps prints nothing. The new tests named in the Plan of Work were seen to fail before the change and pass after, with the by-hand line's output recorded. `git diff origin/main -- src/docket/ai/rewrite.py` shows no change to `STAGE2_TOOL`.

M2. `./tools/verify` passes. The second search prints nothing. The restated and new tests pass, and the session records the by-hand output for `tests/unit/test_rewrite.py`, `tests/unit/test_batch_ingest.py`, `tests/unit/test_rewrite_schema.py` and the integration tests, the meeting-summary input test among them, seen to fail before the edit to `MEETING_ITEM_ROWS_SQL` and pass after.

M3. `./tools/verify` passes. `tests/unit/test_rewrite_guard.py` passes with one test per row of Expected readings, both lists, and the bracket tests, and the session records its count.

M4. `./tools/verify` passes. The third and fourth searches print nothing. `git grep -n "cut at 300" -- docs/specs/civicclerk-ingest.md` prints nothing. The test that a batch request names the city passes.

M5. `./tools/verify` passes. `venv/bin/python scripts/golden_summaries.py check` prints the line of Concrete Steps and exits 0. `venv/bin/python scripts/golden_summaries.py compare --out /tmp/x.md` (no `--limit`) exits 2 with a message naming `--limit`, and with `--limit 5` exits 2 saying no case has a captured item. The tests with a stubbed model pass.

M6. `./tools/verify` passes. `git grep -n -E "PROMPT(_UPCOMING)?_VERSION = " -- src/docket/ai/rewrite.py src/docket/ai/extraction.py` prints the three constants as 5, 101 and 2. `docs/specs/index.md` has a row for `item-summaries.md`. `docs/DEBT.md` holds a row whose trigger is that the pull request merges and which lists the operator's steps below in order. The Decision Log names the decision files written.

### The operator's steps

None of these is a session's, and no Progress entry depends on one. They need a real `ANTHROPIC_API_KEY`, the production database, or a deploy.

The steps were renumbered and rewritten on 2026-12-18 by the revision after the team review; none had been taken. The old step 4 (count the title-only items) was run that day by the reviser and its result is in Surprises and in Artifacts and Notes, so it is no longer a step.

1. Before anything is reprocessed, capture the golden items and the controls read-only from production, from a checkout of this branch with `DATABASE_URL` set to the public URL: `venv/bin/python scripts/golden_summaries.py capture --city birmingham`. Read the lines it prints for cases not found and for old text that passes its own check, and commit `tests/fixtures/golden_summaries/cases.json`. Capture must come first because reprocessing replaces the old lines it records.
2. Run the comparison of decision `0028` with a real key: `venv/bin/python scripts/golden_summaries.py compare --limit 70 --out <file>` (the set holds at most 49 case items and 15 controls), read the report, and record its count table in the pull request or in `docs/specs/item-summaries.md`. A second run with `--as-upcoming` exercises the forward voice. Expect two to three and a half model calls per item, so up to about 245 calls; the run prints its calls and its cost, and it is not seen by the worker's daily budget gate. This run is a decision point, before the merge and not after: read the retry count, the `text_fallback` count and the controls' `became_procedural` and `lost_figure` counts. If more than about one item in twenty takes the fallback, or the controls show real items turned procedural, the rule or the prompt is changed first, as a dated Decision Log entry and a new milestone.
3. Run the live smoke test decision `0027` asks for: `venv/bin/python -m pytest -m live tests/live/test_pipeline_live.py`.
4. Merge the pull request and deploy the worker and the web service from a clean `main`.
5. Reprocess the ten graded Birmingham meetings one at a time, newest first, starting with 2026-12-15 alone. For each: run the reprocessing statement of Artifacts and Notes with that meeting's date, read the count it prints (`UPDATE <n>`), and at once run `python -m docket.ai.cli --items --limit <n>` on the worker, so the rows are `pending` for minutes and not days. Then run the pending-count statement for that date and expect 0; the CLI claims the newest meetings' pending rows first, across every city, so if other rows were pending the count is above 0 and the CLI is run again. The daily `ai_items` task is not the way to drain these meetings: at 200 rows a day it would leave hundreds of items out of the city page's lists for days.
6. After the first meeting, before the second: look at its cards for the named faults, count fallbacks with the fallback query of Artifacts and Notes, and open one fallback item's card in a browser at phone width (about 375 pixels) to see that the city's whole title wraps inside the card. Then go on, one or two meetings at a time. The ten dates held 723 `completed` items on 2026-12-18 (Artifacts and Notes).
7. Re-queue any fallback row whose reason ends "the retry could not be made" with the re-queue statement of Artifacts and Notes, then run the CLI. (Corrected on 2026-12-19 after the review record: a fallback row holds the current versions, and the status-only statement of step 5 leaves it `pending` and unclaimed.)
8. Later date ranges are reprocessed the same way, newest first, at the operator's pace. No archive-wide batch is part of this plan.

## Idempotence and Recovery

Every edit is to code, tests, fixtures or documents, and can be repeated or reverted with git. No migration is added and no stored row changes until the operator's step 5. `./tools/verify` builds and drops its own databases; a second run in the same checkout while one is running is refused with exit 3 and is simply run again later. The by-hand test line drops the database it built even when the tests fail.

A session that ends with the tree dirty leaves the work for a fresh session of the same milestone, which reads the diff against the milestone's text before committing anything. If a milestone will not fit, the session splits its Progress entry in place (completed and remaining), records the split in the Decision Log, and stops.

The golden `capture` only reads the database and refuses to overwrite captured items unless `--recapture` is given; `compare` writes only the report file named by `--out`. The operator's UPDATE in step 5 touches only `processing_status`, and its undo is the same statement with `'completed'` for rows not yet rewritten, though a row left `pending` is simply rewritten by the next run.

If the versions were raised (M6) and a fault is found before the deploy, lowering nothing is needed: no production row holds the new versions until the worker runs the new code.

## Artifacts and Notes

### Expected readings of the dollar check

Each line was worked by the author, by hand, under the reader's rule in Interfaces and Dependencies. "Text" is the item's title and description together.

    written "East Side Park gets $1.3M boost", text "... not to exceed $1,300,000.00, an increase of $300,000 ..."
        figures written: 1300000; text: 1300000.00, 300000; unsupported: none (the guard does not judge the role)
    written "9 properties assessed $4,595 total", text with nine charges, none of them $4,595
        unsupported: $4,595
    written "Paving contract for $792K", text "... in the amount of $792,237 ..."
        unsupported: $792K (792000 is not 792237). The city page's tolerant check would accept it:
        the largest power of ten dividing 792000 is 1000, the tolerance is min(500, 79200) = 500,
        and the difference is 237. The test asserts the guard rejects it.
    written "Program costs $1.15M", text "... $1,150,000 ..."          unsupported: none
    written "Program costs $1.15M", text "... $1,500,000 ..."          unsupported: $1.15M
        (extract_dollar_amounts reads no figure at all from "$1.15M"; the test asserts the guard reads 1150000)
    written "Awards capped at $20k", text "... shall not equal or exceed $20,000 ..."   unsupported: none
    written "Costs $500", text with no dollar sign                     unsupported: $500
    written "$2,372.21, M Street repairs", text "... $2,372.21 ..."    unsupported: none (", M" is not a scale)
    written "$5 million grant", text "... $5,000,000.00 ..."           unsupported: none
    written "$3.5 billion", text "... $3,500,000,000 ..."              unsupported: none
    written "Pays $225,000", text "... $225,000,00 ..."                unsupported: none (the comma-cents form)
    written None or "", any text                                        unsupported: none

Added on 2026-12-18. Each line below is what the reviser's scratch reader printed, written to the rule as revised in Interfaces and Dependencies; the script is not committed, and the readings are the contract.

    written "Grant of 5 million dollars", text "... $5,000,000 ..."     figures written: 5000000; unsupported: none
    written "Pays 792 thousand dollars", text "... $792,237 ..."        unsupported: 792 thousand dollars
    written "Library gets 31,000 dollars", text "... 31,000 dollars ..."   unsupported: none (both sides read the words)
    written "$5 million dollars", any text                              one figure, 5000000, not two (the words after a
        dollar-sign figure are not read a second time)
    written "Bond of $1.3M", text "... $1.3MM ..."                      text reads 1300000; unsupported: none
    written "Bond of $2.5bn", text "... $2,500,000,000 ..."             written reads 2.5; unsupported: $2.5 (an unknown scale fails closed)
    written "Fee of $.75 per ticket", text "... $.75 per ..."           both read 0.75; unsupported: none
    written "Half of $.5M", text "... $500,000 ..."                     written reads 500000; unsupported: none
    written "Liens of $100,000, $200,000", text "... $100,000, $200,000, and $50,000,00"
        written reads 100000 and 200000; text reads 100000, 200000 and 50000; unsupported: none
        (the comma that ends "$100,000," is dropped before the comma-cents test, so it is not read as part of the number)
    written "Costs $500–$750K", text "... $500,000 to $750,000 ..."     written reads 500 and 750000; unsupported: $500
        (a scale belongs to the figure it follows and to no other)
    written "Costs $500K–$750K", same text                              unsupported: none
    written "Costs $1-2M", text "... $1,000,000 to $2,000,000 ..."      written reads 1; unsupported: $1 (a hyphen range is not interpreted)
    written "Pays $45,000/year", text "... $45,000 per year"            unsupported: none
    written "Cost of $ unknown", text "... $45,000 ..."                 no figure read; the bare dollar sign is reported unsupported
    written "Total $1,314,287.42", text "... $1,314,287.42."            unsupported: none (the full stop that ends the sentence is not read)
    written "Paving for $14,962", text "... $14,962.36 ..."             unsupported: $14,962 (dropped cents are a different value)

### What production held on 2026-12-18

Read by the reviser, read-only, on 2026-12-18 (Surprises says how). The statement that printed the per-meeting figures:

    SELECT m.meeting_date, count(*) AS items,
           count(*) FILTER (WHERE COALESCE(btrim(ai.description), '') = '') AS no_desc
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham'
       AND m.meeting_date BETWEEN '2026-09-01' AND '2026-12-15'
       AND ai.processing_status = 'completed'
     GROUP BY m.id, m.meeting_date ORDER BY 1;

It printed seventeen rows, every one a "Regular City Council Meeting". The ten graded dates, with their `completed` items: 2026-09-01, 50; 2026-09-08, 37; 2026-09-15, 98; 2026-09-22, 64; 2026-09-29, 82; 2026-11-17, 50; 2026-11-24, 66; 2026-12-01, 59; 2026-12-08, 112; 2026-12-15, 105; in all 723. The seven other dates: 2026-10-06, 65; 2026-10-13, 51; 2026-10-20, 75; 2026-10-26, 51; 2026-10-27, 64; 2026-11-03, 63; 2026-11-10, 57. `no_desc` was 75 for 2026-10-20 and 0 for every other meeting. Over the range, by status: `completed` 1,149 (1,131 with a headline, each with a "why it matters"), `procedural_skipped` 20, `data_quality_skipped` 1, `failed_permanent` 1.

### The queries the operator runs

These are read-only except the reprocessing statement, run by the operator against production, and their results are recorded in the plan or the pull request; a result that breaks an assumption is a Surprises entry and a decision, not a silent fix.

How many stored descriptions sit at exactly the old cut (the design assumes some for the CivicClerk cities and none elsewhere; they stay cut):

    SELECT mu.slug, count(*) AS at_300
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE length(ai.description) = 300
     GROUP BY mu.slug;

How many rows took the fallback, and why, after reprocessing:

    SELECT ai.score_overrides->>'text_fallback' AS reason, count(*)
      FROM agenda_items ai
     WHERE ai.score_overrides ? 'text_fallback'
     GROUP BY 1 ORDER BY 2 DESC;

The reprocessing statement of step 5, one statement for one meeting's date (decision `0026`); replace the date, newest first:

    UPDATE agenda_items ai
       SET processing_status = 'pending'::processing_status_enum
      FROM meetings m, municipalities mu
     WHERE m.id = ai.meeting_id AND mu.id = m.municipality_id
       AND mu.slug = 'birmingham'
       AND m.meeting_date = '2026-12-15'
       AND ai.processing_status = 'completed'::processing_status_enum;

The statement as first authored used `m.meeting_date BETWEEN '2026-09-01' AND '2026-12-15'`, which matches seventeen meetings and 1,149 items; it is replaced, not kept as an option.

The pending count for that date, run after the CLI, expected 0:

    SELECT count(*)
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND m.meeting_date = '2026-12-15'
       AND ai.processing_status = 'pending';

The re-queue statement of step 7, for fallback rows whose retry could not be made (added on 2026-12-19 after the review record; `tests/unit/test_requeue_current_version_rows.py`):

    UPDATE agenda_items
       SET processing_status  = 'pending'::processing_status_enum,
           ai_rewrite_version = NULL
     WHERE processing_status = 'completed'::processing_status_enum
       AND score_overrides->>'text_fallback' LIKE '%the retry could not be made';

Of the reprocessing statement of step 5, as read from the code and not observed on production, and true only of rows written before this plan's versions (a row already at versions 5, 101 or 2 is set `pending` by it and never claimed; the review record): such a row keeps its stored versions, which are below the raised constants, so `claim_items_v3_sql` claims it; the card dispatcher tests the stored version before the status and so keeps showing the old text; readers that require status `completed` (parts of the city page) leave the row out until it is rewritten, which is why the CLI run follows the statement at once and why the meetings are taken one at a time.

### M1, as observed on 2026-12-18

The session of M1 (Claude, a `cycle-run` milestone session) ran these in the worktree. The starting `./tools/verify`, before any edit, on commit `421cdde`:

    verify: plans ... ok (0s)
    verify: 79s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 79s.

The new tests before any change under `src/`, by the by-hand line of Concrete Steps over `tests/unit/test_rewrite.py`, `test_rewrite_prompts.py` (new), `test_rewrite_schema.py`, `test_extraction.py`, `test_batch_ingest.py` and `test_card_shell.py`, as they stood in the commit that holds them failing:

    exit 1
    66 failed, 84 passed, 1 warning in 1.21s

The 66 are: seven in `tests/unit/test_rewrite.py` (six of `TestTitleOnlyItems` and `test_user_message_without_description_says_title_is_only_text`), 56 in `tests/unit/test_rewrite_prompts.py` (19 of the 22 invented-specific cases, both no-dollar-figure cases, all 24 rule-phrase cases, both cases of the caps-and-null test, and all nine of `TestIsTitleOnly`, each of which imports `docket.ai.rewrite_guard` inside the test), `test_why_it_matters_none_accepted` in `test_rewrite_schema.py`, `test_stage1_prompt_returns_unknown_method_unless_text_states_it` in `test_extraction.py`, and `test_ingest_stage2_title_only_item_loses_why_it_matters` in `test_batch_ingest.py`. The three invented-specific cases that passed are strings the old upcoming prompt (or, for "123 Main", the old completed prompt's wrapped line) did not hold. Passing before the change, and so pinning behaviour that already held: the three new card tests in `tests/unit/test_card_shell.py`, the byte-for-byte user message test, the test that the retry text does not call `why_it_matters` required, the two batch-ingest tests of items that keep their line, and four tests of `test_rewrite.py` and `test_rewrite_schema.py` about answers that were already accepted or refused.

A note on the heading above: 2026-12-18 is the machine's local date (`date` printed `Fri Dec 18 23:08:28 CST 2026`); in UTC the later runs fell on 2026-12-19 (`date -u` printed `2026-12-19 05:07Z` after the closing run), which is the date the Progress tick and the other M1 entries carry.

After the change, the same by-hand line over the same six files:

    exit 0
    150 passed, 1 warning in 0.98s

The first search of Concrete Steps, `git grep -n -e 'Sole-source:' -e 'abandoned house' -e 'use-of-force claim' -e '3,400 households' -e 'summer 2027' -- src/docket/ai/rewrite.py`, printed nothing and exited 1. `STAGE2_TOOL` is unchanged: `git diff origin/main -- src/docket/ai/rewrite.py` names it only in a hunk header, and a scratch script that loaded `git show origin/main:src/docket/ai/rewrite.py` as a module printed `STAGE2_TOOL equal to origin/main: True`.

The removal check `skills/plan-execute/SKILL.md` asks for, made with a scratch pytest plugin (not committed) that loads one module from an altered copy of its source in memory, one removal a run, over the same six files. 22 removals, 21 failed at least one test, no assertion was added after the commit that holds the tests failing (`c0fe6b9`):

    guard-no-description-test: 5 failed, 145 passed
    guard-no-rawtext-test: 1 failed, 149 passed
    guard-description-not-stripped: 2 failed, 148 passed
    guard-rawtext-not-stripped: 1 failed, 149 passed
    guard-no-length-test: 4 failed, 146 passed
    guard-length-inclusive: 3 failed, 147 passed
    guard-title-not-stripped: 1 failed, 149 passed
    guard-no-description-half: 5 failed, 145 passed
    apply-ignores-substantive: 150 passed          (Surprises says why nothing can tell)
    apply-never: 5 failed, 145 passed
    apply-not-on-cache-hit: 1 failed, 149 passed
    apply-not-on-cache-miss: 2 failed, 148 passed
    apply-not-in-batch-ingest: 1 failed, 149 passed
    message-no-title-only-line: 4 failed, 146 passed
    message-line-for-title-only-items-only: 2 failed, 148 passed
    schema-why-required: 2 failed, 148 passed
    schema-why-may-be-blank: 2 failed, 148 passed
    prompt-completed-no-rule-block: 10 failed, 140 passed
    prompt-upcoming-no-rule-block: 11 failed, 139 passed
    prompt-completed-no-placeholder-note: 2 failed, 148 passed
    prompt-upcoming-no-placeholder-note: 2 failed, 148 passed
    stage1-old-paragraph: 1 failed, 149 passed

The closing `./tools/verify`, run with every change under `src/` and `tests/` in place and before this evidence was written into the plan; after it only this plan file changed, and `tools/check-plans` run on the plan as committed printed `plans: 1 of 1 ok` (unit, web and services `4141 passed, 5 skipped, 4 xfailed`; integration `1212 passed`; judge fixtures 12 of 12; the producer suite `147 passed`):

    verify: plans ... ok (0s)
    verify: 80s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 80s.

What M1 left for the later sessions to reuse. `src/docket/ai/rewrite_guard.py` exists with `TITLE_ONLY_MAX_CHARS`, `has_no_description` and `is_title_only`; M3 adds to it. `src/docket/ai/rewrite.py` has `PLACEHOLDER_NOTE`, `ONLY_TEXT_RULES` and `apply_title_only(rewrite, item)`. `_ingest_stage2_message` in `src/docket/ai/batch_ingest.py` calls `apply_title_only` after `_validate_stage2_payload`; M2 removes that call when `settle_rewrite` applies the rule. The prompt tests are in the new `tests/unit/test_rewrite_prompts.py`; `tests/unit/test_batch_ingest.py` has the helpers `_stage2_item(**kw)` and `_ingest_stage2_with_item(item, payload)`, which run `_ingest_stage2_message` on a stubbed item view and return the rewrite handed to `finalize_from_rewrite`.

### M2, as observed on 2026-12-19 UTC

The session of M2 (Claude, a `cycle-run` milestone session) ran these in the worktree. The starting `./tools/verify`, before any edit, on commit `acbe433`, exit 0:

    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: 80s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 80s.

The restated and new tests before any change under `src/`, by the by-hand line of Concrete Steps (suffix `m2`) over `tests/unit/test_rewrite.py`, `tests/unit/test_batch_ingest.py`, `tests/unit/test_rewrite_schema.py` and `tests/integration/test_pipeline_e2e.py`, as they stand in the commit that holds them failing:

    exit 1
    43 failed, 86 passed, 1 warning in 4.36s

The 43 are: 24 in `tests/unit/test_rewrite.py` (the two cache-miss tests of `TestRewriteItemCacheBehavior`, all thirteen of `TestOverLengthIsSentBackNeverCut` counting both cases of the prefix test, all five of `TestSettleRewrite`, `test_truncate_overlong_strings_is_gone`, the two restated tests of `TestRewriteItemAssertionRetry`, and `test_retry_feedback_does_not_require_why_it_matters`, which now reads the retry's message and not a function's source); eleven in `tests/unit/test_batch_ingest.py` (the six `_validate_stage2_payload` tests of length, the required context and the API error, the restated `test_validate_stage2_payload_raises_when_retry_also_fails`, `test_ingest_stage2_fallback_reaches_finalize`, the two `ingest_batch` counts and `test_poll_and_ingest_reports_fallbacks`); five in `tests/unit/test_rewrite_schema.py` (four of `TestItemRewriteTextFallback` and `test_rationales_have_no_length_cap`); three in `tests/integration/test_pipeline_e2e.py` (`test_fallback_rewrite_stores_no_lines_and_the_reason` and the two `MEETING_ITEM_ROWS_SQL` tests, which at this commit fail at building a fallback `ItemRewrite`; the run that isolates the query's edit is below). Every test of `settle_rewrite` imports it inside the test, so each file collects.

With every change under `src/` in place except the edit to `MEETING_ITEM_ROWS_SQL` in `src/docket/ai/worker.py`, the same line over the same four files. This is the run that shows the meeting-summary input tests failing before the query's edit for the query's reason:

    exit 1
    5 failed, 124 passed, 1 warning in 3.10s

Two of the five are the meeting-summary input tests: `test_meeting_item_rows_sql_keeps_a_fallback_row_by_its_title` failed `assert 1 == 2` with the one row returned being the row that has a headline, and `test_meeting_item_rows_sql_leaves_out_a_fallback_row_that_is_not_completed` failed `assert 0 == 1`; in both the fallback row was stored and the query left it out. The other three were a mistake in the session's own tests, not in the code: the over-length headline is 96 characters and three tests expected "95" (Surprises).

After the edit to the query and the correction of the three tests, the same line over the same four files:

    exit 0
    129 passed, 1 warning in 3.27s

and with `tests/unit/test_ai_worker_run.py` added, which holds the existing test of the same statement (`test_meeting_item_rows_sql_headline_variants`), `137 passed`.

The second search of Concrete Steps, `git grep -c "_truncate_overlong_strings" -- src tests`, printed nothing and exited 1.

What the retry's message says for the two assertion cases, printed by the session from `_examine` and `_feedback_text`:

    Your previous answer was rejected and nothing from it was stored:
      - substantive items must have a headline >= 10 chars. If is_substantive is true, both significance_score and consent_placement_score must be numbers from 0 to 10 and the headline must be at least 10 characters; if it is false, headline, why_it_matters and both scores are null and suggested_badge_slugs is empty.
    Answer again with every problem fixed. A cost the text does not give is left out.

and, for null scores, the same with the first sentence "the answer's fields contradict each other."

The removal check `skills/plan-execute/SKILL.md` asks for, made with a scratch pytest plugin (not committed) that loads one module from an altered copy of its source in memory, one removal a run, over the same four files. 48 removals; 47 failed at least one test on the first pass; the one that did not (`batch-stage2-message-returns-nothing`) got an assertion in the helper `_ingest_stage2_with_item` of `tests/unit/test_batch_ingest.py` (the value `_ingest_stage2_message` returns is the rewrite handed to `finalize_from_rewrite`) and then failed four tests. That assertion is the only one added after the commit that holds the tests failing (`5bbef12`); the three "95" corrections above changed an expected number and added no assertion.

    settle-keeps-model-text_fallback: 1 failed, 128 passed
    settle-no-enum-coercion: 2 failed, 127 passed
    length-is-a-schema-mismatch: 18 failed, 111 passed
    assertion-is-a-schema-mismatch: 8 failed, 121 passed
    schema-mismatch-is-retried: 1 failed, 128 passed
    retry-flag-ignored: 6 failed, 123 passed
    never-retries: 22 failed, 107 passed
    settle-no-title-only: 5 failed, 124 passed
    fallback-for-assertions-too: 1 failed, 128 passed
    no-fallback-for-length: 12 failed, 117 passed
    fallback-payload-not-coerced: 12 failed, 117 passed
    fallback-is-cached: 2 failed, 127 passed
    cache-holds-first-answer: 1 failed, 128 passed
    cache-hit-serves-fallback: 1 failed, 128 passed
    cache-hit-error-not-a-miss: 1 failed, 128 passed
    cache-hit-retries: 1 failed, 128 passed
    feedback-drops-extra-instruction: 1 failed, 128 passed
    retry-not-given-extra-instruction: 1 failed, 128 passed
    reason-always-after-one-retry: 2 failed, 127 passed
    reason-always-retry-not-made: 7 failed, 122 passed
    no-info-line-on-retry: 1 failed, 128 passed
    no-warning-on-fallback: 1 failed, 128 passed
    callers-payload-changed: 1 failed, 128 passed
    length-sentence-without-will-not-be-cut: 1 failed, 128 passed
    schema-fallback-on-procedural: 1 failed, 128 passed
    schema-fallback-with-headline: 1 failed, 128 passed
    schema-fallback-with-why: 1 failed, 128 passed
    schema-fallback-without-scores: 3 failed, 126 passed
    schema-fallback-without-consent-score: 1 failed, 128 passed
    schema-fallback-without-significance-score: 1 failed, 128 passed
    schema-no-fallback-branch: 18 failed, 111 passed
    schema-significance-rationale-capped: 1 failed, 128 passed
    schema-consent-rationale-capped: 1 failed, 128 passed
    batch-api-error-not-caught: 2 failed, 127 passed
    batch-api-error-retries-again: 2 failed, 127 passed
    batch-never-retries: 8 failed, 121 passed
    batch-no-string-null-repair: 1 failed, 128 passed
    batch-retry-ctx-optional: 1 failed, 128 passed
    batch-fallbacks-not-counted: 1 failed, 128 passed
    batch-result-without-fell_back: 2 failed, 127 passed
    batch-summary-not-added: 1 failed, 128 passed
    batch-log-line-without-fell_back: 1 failed, 128 passed
    batch-stage2-message-returns-nothing: 129 passed     (then, with the added assertion: 4 failed, 125 passed)
    pipeline-reason-not-stored: 3 failed, 126 passed
    pipeline-key-always-stored: 1 failed, 128 passed
    query-no-title-arm: 1 failed, 128 passed
    query-no-fallback-alternative: 2 failed, 127 passed
    query-fallback-any-status: 1 failed, 128 passed

One clause was not put to the check because nothing can tell it from its absence: in `_examine`, the test that an over-length error is on `headline` or `why_it_matters`. Since the rationales lost their cap those are the only two strings that can be too long.

The closing `./tools/verify`, run on commit `10405b9` with a clean tree, exit 0; after it only this plan file changed (unit, web and services `4178 passed, 5 skipped, 4 xfailed`; integration `1216 passed`; judge fixtures 12 of 12; the producer suite `147 passed`). No test outside the four files in hand had to be restated:

    verify: plans ... ok (0s)
    verify: 79s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 79s.

No carve-out against M2's acceptance. The Progress tick carries `2026-12-19 05:25Z`, printed by `date -u` after that run.

What M2 left for the later sessions to reuse. In `src/docket/ai/rewrite.py`: `settle_rewrite` (the signature of Interfaces and Dependencies) and the private `_settle`, which returns `(rewrite, accepted_payload_or_None)`; `_examine(payload, item_id, log_prefix)`, which returns `(payload, rewrite_or_None, problems)` and is where M3 adds its figure and bracket problems after an answer validates; `_Problem(kind, sentence, reason)` and `_FALLBACK_KINDS`, to which M3 adds its kinds; `_feedback_text(problems)`, `_fallback_reason(problems, retried)` and `_retry_with_feedback(item, facts, enabled_policy_badges, problems, *, model, extra_instruction=None)`. `_retry_with_assertion_feedback` and `_is_assertion_only_error` are gone. In `src/docket/ai/batch_ingest.py`: `_validate_stage2_payload(payload, item_id, *, retry_ctx)` with the context required, `_ingest_stage2_message` returns the stored `ItemRewrite`, `IngestSummary.items_fell_back`. In the tests: `_run_rewrite(payloads, item=None, **kw)` and `_user_msg(client, n)` in `tests/unit/test_rewrite.py` run `rewrite_item` on a list of stubbed answers and read the n-th call's user message; `_retry_ctx(**item_kw)` and `_api_error()` in `tests/unit/test_batch_ingest.py`; `_fallback_rewrite()` and `FALLBACK_REASON` in `tests/integration/test_pipeline_e2e.py`. M3's note on fixtures still holds: once the dollar check runs, `VALID_SUBSTANTIVE_RESPONSE` ("Council awards $4.2M HVAC contract to Acme") and the over-length headline of the new tests ("City awards $326,741 drainage ...") sit over items whose text holds neither figure.

### M3, as observed on 2026-12-19 UTC

The session of M3 (Claude, a `cycle-run` milestone session) ran these in the worktree. It made no starting `./tools/verify` run (Decision Log).

The new tests before any change under `src/`, by the by-hand line of Concrete Steps (suffix `m3`) over `tests/unit/test_rewrite_guard.py` (new), `tests/unit/test_rewrite.py` and `tests/unit/test_batch_ingest.py`, as they stand in the commit that holds them failing:

    exit 1
    99 failed, 86 passed, 1 warning in 2.11s

The 99 are: 78 in `tests/unit/test_rewrite_guard.py` (all 28 cases of `test_expected_reading`, one per row of the two lists of Expected readings, 12 and 16; all 35 of `TestDollarFigures`; all seven of `TestUnsupportedFigures`; both of `TestTheTwoThatTellThisRuleFromTheOthers`; all five of `TestPlaceholderBrackets`; and the test that the module imports the standard library only, which also asserts the new names exist); 16 in `tests/unit/test_rewrite.py` (12 of the 16 of `TestDollarFiguresAreChecked` and all four of `TestPlaceholderBracketsAreRefused`); five in `tests/unit/test_batch_ingest.py` (the five tests at the foot of the file). Every test of the guard imports it inside the test, so the file collects; the one test of that file that passed is the count of the rows. Passing before the change, and so pinning behaviour that already held: in `TestDollarFiguresAreChecked`, that supported figures pass on the first call, that a figure in the title supports the line, that a procedural answer is not checked, and that the `why_it_matters` of a title-only item is not checked. Every test that existed before this session passed with the changed fixtures (Decision Log).

With the reader and the checks in place, the same line over the same three files, with the assertions the removal check added (below):

    exit 0
    190 passed, 1 warning in 1.04s

and over `tests/unit/test_rewrite_guard.py` alone, which is M3's stated acceptance: `83 passed, 1 warning in 0.68s`. Of the 83, 28 are `test_expected_reading`, one per row of Expected readings (`-k test_expected_reading` printed `28 passed, 55 deselected`): the 12 rows of the author's list and the 16 added on 2026-12-18, which a test of the two lists' lengths also asserts. The other 55: the count of the rows, 39 of `TestDollarFigures` (36 values and three of text and order), seven of `TestUnsupportedFigures`, the two that tell this rule from the city page's tolerant check and from the existing reader, five of `TestPlaceholderBrackets` (two of them one per prompt, that every bracketed span a regular expression finds in the prompt is returned), and the standard-library test. A wider run by the same line, adding `tests/unit/test_rewrite_schema.py`, `tests/unit/test_rewrite_prompts.py` and `tests/integration/test_pipeline_e2e.py`, was made before the assertions were added and printed `292 passed`.

The removal check `skills/plan-execute/SKILL.md` asks for, made with a scratch pytest plugin (not committed) that compiles one module from an altered copy of its source in memory, one removal a run, over the three files. 48 removals; 40 failed at least one test on the first pass. Six of the other eight got an assertion and then failed one test each; two cannot be told from their absence (Surprises). The assertions added after the commit that holds the tests failing (`220d736`): four values in `TestDollarFigures.test_values` ("$ 500", "$50,000,00, and more", "lot A5 dollars", "5 Million Dollars"), a second assertion in `test_every_unsupported_figure_is_returned_in_order`, and the test `test_an_answer_that_needed_enum_coercion_is_checked_too` in `tests/unit/test_rewrite.py`.

    guard-no-scale-word: 9 failed, 176 passed
    guard-no-letter-scale: 43 failed, 142 passed
    guard-no-MM: 2 failed, 183 passed
    guard-letter-scale-before-a-letter: 3 failed, 182 passed
    guard-sign-no-leading-decimal: 5 failed, 180 passed
    guard-sign-case-sensitive: 3 failed, 182 passed
    guard-no-spaces-after-sign: 185 passed               (then, with the added value: 1 failed, 189 passed)
    guard-trailing-commas-kept: 185 passed               (then: 1 failed, 189 passed)
    guard-cents-test-before-comma-drop: 185 passed       (then: 1 failed, 189 passed)
    guard-no-comma-cents: 3 failed, 182 passed
    guard-comma-cents-with-a-point-too: 185 passed       (then: 190 passed; Surprises says why nothing can tell)
    guard-sign-scale-not-applied: 38 failed, 147 passed
    guard-figure-text-keeps-commas: 1 failed, 184 passed
    guard-no-amounts-in-words: 9 failed, 176 passed
    guard-words-after-sign-read-twice: 1 failed, 184 passed
    guard-words-no-lookbehind: 185 passed                (then: 1 failed, 189 passed)
    guard-words-plural-only: 1 failed, 184 passed
    guard-words-scale-not-applied: 5 failed, 180 passed
    guard-words-case-sensitive: 185 passed               (then: 1 failed, 189 passed)
    guard-figures-not-in-order: 1 failed, 184 passed
    guard-whole-dollar-tolerance: 2 failed, 183 passed
    guard-title-not-text: 15 failed, 170 passed
    guard-description-not-text: 27 failed, 158 passed
    guard-title-description-joined-bare: 1 failed, 184 passed
    guard-bare-sign-not-returned: 4 failed, 181 passed
    guard-bare-sign-value-zero: 1 failed, 184 passed
    guard-bare-sign-text-is-sign-only: 1 failed, 184 passed
    guard-unsupported-not-in-order: 185 passed           (then: 1 failed, 189 passed)
    guard-no-brackets-found: 9 failed, 176 passed
    guard-empty-brackets-not-found: 3 failed, 182 passed
    rewrite-no-text-check: 21 failed, 164 passed
    rewrite-procedural-checked-too: 185 passed           (then: 190 passed; Surprises says why nothing can tell)
    rewrite-headline-not-checked: 19 failed, 166 passed
    rewrite-why-not-checked: 3 failed, 182 passed
    rewrite-title-only-why-checked: 1 failed, 184 passed
    rewrite-no-figure-check: 17 failed, 168 passed
    rewrite-no-bracket-check: 5 failed, 180 passed
    rewrite-title-not-passed: 15 failed, 170 passed
    rewrite-description-not-passed: 5 failed, 180 passed
    rewrite-figure-fails-the-row: 11 failed, 174 passed
    rewrite-bracket-fails-the-row: 4 failed, 181 passed
    rewrite-given-figures-repeated: 1 failed, 184 passed
    rewrite-given-from-description-only: 1 failed, 184 passed
    rewrite-given-from-title-only: 2 failed, 183 passed
    rewrite-never-says-text-gives-none: 1 failed, 184 passed
    rewrite-figure-line-without-do-not-round: 2 failed, 183 passed
    rewrite-first-validation-not-checked: 21 failed, 164 passed
    rewrite-coerced-answer-not-checked: 185 passed       (then, with the added test: 1 failed, 189 passed)

A `./tools/verify` run made with every change under `src/` and `tests/` in place and not yet committed, exit 0 (unit, web and services `4287 passed, 5 skipped, 4 xfailed`, which is M2's 4178 and the 109 new tests; integration `1216 passed`; judge fixtures 12 of 12; the producer suite `147 passed`):

    verify: plans ... ok (0s)
    verify: 82s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 82s.

What M3 left for the later sessions to reuse. In `src/docket/ai/rewrite_guard.py`: `Figure`, `dollar_figures`, `unsupported_figures` and `placeholder_brackets`, as Interfaces and Dependencies gives them; M5's computed type `unsupported_dollar_figure` is `unsupported_figures` on each stored line, and a title-only item's `why_it_matters` is left out of it by `is_title_only` if M5 wants the same verdict the pipeline gives. In `src/docket/ai/rewrite.py`: `_text_problems(rewrite, item)`, and `_examine(payload, item, log_prefix)`, which now takes the item. In the tests: `_title(n)`, `FIGURE_ITEM_KW`, `UNSUPPORTED_HEADLINE`, `SUPPORTED_HEADLINE` and `_answer(**kw)` in `tests/unit/test_rewrite.py`; `_FIGURE_TEXT` in `tests/unit/test_batch_ingest.py`. A test of M4 or M5 that runs the real `rewrite_item` or `settle_rewrite` on a stubbed answer whose headline carries a dollar figure needs an item whose title or description holds that figure.

The closing `./tools/verify`, run on commit `4c59649` with a clean tree, exit 0; after it only this plan file changed (unit, web and services `4287 passed, 5 skipped, 4 xfailed`; integration `1216 passed`; judge fixtures 12 of 12; the producer suite `147 passed`):

    verify: plans ... ok (0s)
    verify: 79s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 79s.

No carve-out against M3's acceptance. The Progress tick carries `2026-12-19 05:40Z`, printed by `date -u` after that run.

### M4, as observed on 2026-12-19 UTC

The session of M4 (Claude, a `cycle-run` milestone session) ran these in the worktree. It made no starting `./tools/verify` run (Decision Log).

The new and restated tests before any change under `src/`, by the by-hand line of Concrete Steps (suffix `m4`) over `tests/unit/test_voice_selection.py`, `tests/unit/test_batches.py`, `tests/unit/test_backfill_driver.py`, `tests/unit/test_batch_ingest.py` and `tests/unit/test_civicclerk.py`, as they stand in the commit that holds them failing (`66224e1`):

    exit 1
    22 failed, 143 passed, 1 warning in 2.71s

The 22 are: three in `tests/unit/test_voice_selection.py` (`voice_as_of` before a past meeting, after a future one, and on the meeting's day); five in `tests/unit/test_batches.py` (the upcoming prompt for a meeting tomorrow, the request for a yielded item naming the city, `test_submit_calls_batches_create_with_correct_requests` with its new assertion on the key, the `RuntimeError` with no key, and the test that the module holds neither `os` nor the completed prompt's import); one in `tests/unit/test_backfill_driver.py` (a yielded item's `meeting_date` and `city_name`); eleven in `tests/unit/test_batch_ingest.py` (the five existing `ingest_batch` tests whose mocked `ai_batches` row gained `submitted_at`, and six new: the item view's two dates, the two stored-voice tests on real rows, the submit day handed to the item view, the retry's prompt, and the Chicago date of `submitted_at`); two in `tests/unit/test_civicclerk.py` (the 500-character description and the last block of the description test). Passing before the change, and so pinning behaviour that already held: the completed prompt for a past meeting and for an item with no date, `voice_as_of` of `None`, of a string or a datetime, and with no meeting date, and four of the five restated `submit_batch` tests (Surprises says why).

With every change under `src/` in place, the same line over the same five files printed `1 failed, 164 passed` (the sixth mocked row, Surprises), and after that test's tuple gained its fourth value:

    exit 0
    165 passed, 1 warning in 1.99s

The acceptance searches, each run by the session after the change: `git grep -n 'os.environ' -- src/docket/ai/batches.py`, `git grep -n '\[:300\]' -- src/docket/adapters/civicclerk.py` and `git grep -n "cut at 300" -- docs/specs/civicclerk-ingest.md` each printed nothing and exited 1; `git grep -n "truncated_desc" -- src` likewise. The test that a batch request names the city, `test_stage2_request_for_a_yielded_item_names_the_city`, is among the 165.

The removal check `skills/plan-execute/SKILL.md` asks for, made with a scratch pytest plugin (not committed) that compiles one module from an altered copy of its source in memory, one removal a run, over the five files. 15 removals; all 15 failed at least one test on the first pass; no assertion was added after the commit that holds the tests failing:

    voice-as-of-ignored: 5 failed, 160 passed
    voice-as-of-a-datetime-accepted: 1 failed, 164 passed
    voice-as-of-any-type-accepted: 1 failed, 164 passed
    request-always-completed-prompt: 2 failed, 163 passed
    submit-no-key-check: 1 failed, 164 passed
    submit-key-from-environ: 2 failed, 163 passed
    driver-no-meeting-date: 1 failed, 164 passed
    driver-no-city-name: 2 failed, 163 passed
    view-no-meeting-date: 2 failed, 163 passed
    view-no-voice-as-of: 2 failed, 163 passed
    message-drops-voice-as-of: 2 failed, 163 passed
    batch-drops-voice-as-of: 1 failed, 164 passed
    batch-utc-date: 1 failed, 164 passed
    adapter-cuts-at-300: 2 failed, 163 passed
    adapter-empty-description-not-none: 2 failed, 163 passed

What M4 left for the later sessions to reuse. `select_item_voice(item)` reads `item.voice_as_of`. An item yielded by `iterate_pending_items` carries `meeting_date` and `city_name`. `_load_item_view(item_id, voice_as_of=None)` and `_ingest_stage2_message(item_id, message, voice_as_of=None)` in `src/docket/ai/batch_ingest.py`; `ingest_batch` selects `id, stage, ingested_at, submitted_at`. In `tests/unit/test_batch_ingest.py`: `_SUBMITTED_AT`, and `_m4_seed(meeting_date)`, `_m4_cleanup(meeting_id, item_id)` and `_m4_stored(item_id)`, which seed one city, meeting and extracted item with Stage 1 facts and read the stored voice and version back. M5's `compare --as-upcoming` gives an item today's date as its `meeting_date`; an item with no `voice_as_of` is judged against today, as before.

The closing `./tools/verify`, run on commit `bcd1295` with a clean tree, exit 0; after it only this plan file changed (unit, web and services `4306 passed, 5 skipped, 4 xfailed`, which is M3's 4287 and the 19 new tests; integration `1216 passed`; judge fixtures 12 of 12; the producer suite `147 passed`). No test outside the five files in hand had to be restated:

    verify: plans ... ok (0s)
    verify: 78s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

No carve-out against M4's acceptance. The Progress tick carries `2026-12-19 05:49Z`, printed by `date -u` after that run.

### M5, as observed on 2026-12-19 UTC

The session of M5 (Claude, a `cycle-run` milestone session) ran these in the worktree. It made no starting `./tools/verify` run (Decision Log).

The new tests before the service, the script and the `use_cache` keyword existed, by the by-hand line of Concrete Steps (suffix `m5`) over `tests/unit/test_golden_summaries.py` and `tests/services/test_golden_summaries.py`, as they stand in the commit that holds them failing (`f1782ba`):

    exit 1
    168 failed, 24 passed, 1 warning in 4.71s

The 168 are every test that imports the service or loads the script: in the unit file, 29 on the checked-in set (it loads, 25 cases, 49 case items and 15 controls at most, the graded dates, the `check` line, and each of the 25 `quoted` lines failing its own case), 36 on a file out of shape, 27 on `check_text`, 5 on `use_cache`, 10 on `run_item`, 9 on `compare` through the command, 9 on its refusals, 17 on the tally and 1 that a comparison leaves the set unchanged; in the services file, 9 on how a case finds its items, 3 on a captured item, 6 on the controls, 3 on the refusals and 4 on the `capture` command. The 24 that passed are the test that each research case's `quoted` line is in the comparison document, which needs no code.

With the code in place, the same line over the same two files and over `tests/unit/test_rewrite.py` and `tests/unit/test_extraction.py`, whose functions gained the keyword (no test of either file was changed):

    exit 0
    281 passed, 1 warning in 4.10s

of which the two new files are 192 (167 in the unit file, 25 in the services file).

The acceptance commands, each run by the session with no `ANTHROPIC_API_KEY` in the shell and no `.env`; `<scratch>` is the session's scratch directory, used in place of `/tmp` (Decision Log), and neither refusal left a file there:

    $ venv/bin/python scripts/golden_summaries.py check
    golden summaries: 25 cases, 0 with captured items, 0 items, 0 controls
    exit 0
    $ venv/bin/python scripts/golden_summaries.py compare --out <scratch>/x.md
    golden summaries: compare needs --limit N: it calls the Anthropic API, two to three calls an item. Nothing was run.
    exit 2
    $ venv/bin/python scripts/golden_summaries.py compare --limit 5 --out <scratch>/x.md
    golden summaries: no case has a captured item; run capture first (scripts/golden_summaries.py capture --city SLUG). Nothing was run.
    exit 2

The operator's first step, tried by the session as far as it can be without production: `capture --city birmingham --cases <a copy of the file>` with `DATABASE_URL` naming a throwaway database built by `tools/test-db --suffix m5` (the migrations' city `birmingham`, no meetings) printed 25 `not found <id>` lines, `captured controls: 0 item(s)` and the summary line, exited 0, and left the copy identical to the checked-in file by `cmp`; `capture --city nowhere` printed `golden summaries: no city with the slug 'nowhere'` and exited 2. Capture against rows is seen only in the services tests, on rows they seed. No model was called: the comparison has run only on stubbed answers.

The removal check `skills/plan-execute/SKILL.md` asks for, made with a scratch pytest plugin (not committed) that compiles one module, or the script, from an altered copy of its source in memory, one removal a run, over the two new files. First pass: 97 removals, 89 failed at least one test and 8 failed none. The eight, and what each got:

    capture-case-dates-ignored     a second capture in test_by_date_and_by_every_fragment_ignoring_case, two cases of different dates
    capture-any-fragment           two earlier items holding one fragment each, in test_fragments_may_sit_in_different_lines
    capture-fragment-case          the fragments of test_by_date_and_by_every_fragment_ignoring_case written in another letter case
    select-unknown-case-not-refused   test_an_unknown_case_is_refused asserts the message "no case with the id 'nope'"
    tally-fell-back-cases-only     test_a_control_with_no_new_headline_for_another_reason asserts fell_back and its share
    stage1-cache-written-anyway    the stub of both stages fails on leaving its block when the cache was touched (Surprises)
    stage2-cache-written-anyway    the same
    compare-no-headline-still-typed   no assertion: the clause was taken out of the code (Decision Log)

Those assertions were added after `f1782ba`, in the commit that holds the code. Second pass, after them: 96 removals (the clause of the last line no longer exists), and all 96 failed at least one test. By part, with the fewest and the most tests a removal failed: 9 on `load_cases` (1 to 10), 18 on `check_text` and the computed types (1 to 23), 23 on `capture` and the controls (1 to 12), 8 on `run_item` (1 to 19), 7 on the outcome and the selection (1 to 11), 12 on `compare`, the tally and the report (1 to 3), 6 on the `use_cache` keyword of the two stage modules (1 to 20), 12 on the script's refusals, exit status and arguments (1 to 3), and 1 on `capture_lines`.

What M5 left for M6 to reuse. The names in `src/docket/services/golden_summaries.py` beyond those Interfaces and Dependencies listed are given there under "As built by M5", with the file's third `test` value, the fourth outcome `call_failed`, and the exit statuses; M6's spec states them. `extract_facts_for_item(item, *, model=..., use_cache=True)` and `rewrite_item(..., use_cache=True)`: with `False` neither reads nor writes `ai_response_cache`. The fixture's README, `tests/fixtures/golden_summaries/README.md`, says where the cases come from and what was left out; the spec can point to it. In the tests: `_stubbed(script, facts=None)` in `tests/unit/test_golden_summaries.py` stubs both stages by item title and fails if the cache is touched.

The closing `./tools/verify`, run on commit `db4f2f4` with a clean tree, exit 0; after it only this plan file changed (unit, web and services `4498 passed, 5 skipped, 4 xfailed`, which is M4's 4306 and the 192 new tests; integration `1216 passed`; judge fixtures 12 of 12; the producer suite `147 passed`). No existing test had to be restated:

    verify: plans ... ok (0s)
    verify: 79s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 79s.

No carve-out against M5's acceptance. The Progress tick carries `2026-12-19 06:29Z`, printed by `date -u` after that run.

### M6, as observed on 2026-12-19 UTC

The session of M6 (Claude, a `cycle-run` milestone session) ran these in the worktree. It made no starting `./tools/verify` run (Decision Log). M6 adds no test: its changes are three constants and documents.

Its commits, each of which also changes this plan file: `46eca96` (the three versions), `ab86be8` (the spec, its row in the index, the Birmingham chapter), `2afb5a6` (decisions `0146` to `0150`), `da5d494` (the debt rows), and the commit that holds this section and the Progress tick.

The acceptance checks, each run by the session after `da5d494`:

    $ git grep -n -E "PROMPT(_UPCOMING)?_VERSION = " -- src/docket/ai/rewrite.py src/docket/ai/extraction.py
    src/docket/ai/extraction.py:138:EXTRACTION_PROMPT_VERSION = 2
    src/docket/ai/rewrite.py:40:ITEM_REWRITE_PROMPT_VERSION = 5
    src/docket/ai/rewrite.py:46:ITEM_REWRITE_PROMPT_UPCOMING_VERSION = 101

`grep -n '^| `item-summaries.md` |' docs/specs/index.md` printed one line, line 37. `grep -n -E '^\| D229 ' docs/DEBT.md | grep -c "The pull request merges"` printed 1, and a search of that row for its numbered steps printed `(1)` to `(8)` in order (capture, compare, the live smoke test, merge and deploy, reprocess one meeting at a time, look after the first meeting, re-queue the rows whose retry could not be made, later ranges). The Decision Log names the five decision files. `ls docs/decisions` ends `0146`, `0147`, `0148`, `0149`, `0150`, `DECISION_FORMAT.md`. `venv/bin/python scripts/golden_summaries.py check` still printed `golden summaries: 25 cases, 0 with captured items, 0 items, 0 controls` and exited 0.

In place of a removal check (Surprises): a scratch loop, not committed, took every back-quoted path ending `.md`, `.py`, `.json` or `.html` out of `docs/specs/item-summaries.md` and the five decision files and tested that it exists from the worktree root, under `src/docket/ai/`, or under `docs/specs/`; it printed no unresolved path. What the spec says of the code was read against the code by the session and not by a test: the four kinds of problem, the feedback and reason sentences and the order of `_examine` and `_settle` in `src/docket/ai/rewrite.py`; `select_item_voice`; the handling of `anthropic.APIError` in `_validate_stage2_payload`; `MEETING_ITEM_ROWS_SQL`; the arguments of `scripts/golden_summaries.py` and of `src/docket/ai/cli.py` (`--items`, `--limit`); and that `build_stage2_request(item, facts)` is called with no badge list.

The closing `./tools/verify`, run on commit `da5d494` with a clean tree, exit 0; after it only this plan file changed (unit, web and services `4498 passed, 5 skipped, 4 xfailed`, integration `1216 passed`, both M5's totals; judge fixtures 12 of 12; the producer suite `147 passed`). No test had to be restated for the raised versions:

    verify: plans ... ok (0s)
    verify: 78s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

What M6 leaves for the retro stage and the operator. The numbers `0146` to `0150` and `D229` to `D231` were taken without reading open pull requests (Decision Log); a pull request that merged first with the same numbers means these are renumbered, in the files' names and headings, in `docs/specs/item-summaries.md`, in `docs/birmingham/04-ai-summaries.md`, in `docs/DEBT.md` and in this plan. Three files name this plan by its slug and never by its path: `docs/DEBT.md`, the decision files, and `tests/fixtures/golden_summaries/README.md`. `D229` and the spec hold the operator's steps; steps 1 to 3 come before the merge.

No carve-out against M6's acceptance. The Progress tick carries `2026-12-19 06:37Z`, printed by `date -u` after that run.

## Interfaces and Dependencies

No new library. The Anthropic call shape is the existing one (forced tool call, validated result; decision `0027`), and no new call site is added: the retry is the existing retry, generalised.

### The rule block for both Stage 2 prompts (M1), word for word

    ONLY WHAT THE TEXT SAYS — HARD RULES:
      - Every description, cost, count and date you write must be in the item's
        title or description. If it is not there, leave it out. Do not estimate,
        round, add up or count: a total or a count the text does not state is
        left out.
      - Do not characterize. Words such as "abandoned", "blighted", "sole-source",
        "competitive", "downtown" or "first-time" are used only when the title or
        description uses them.
      - Write the stage the text states and no later one. A first reading is not
        adopted. A resolution that sets a public hearing has set a hearing; it has
        not approved what the hearing is about. An authorization to apply for a
        grant is an application; nothing has been received or awarded.
      - Name what an amount is. An amount "not to exceed" or "up to" is a ceiling:
        say "up to". A running or cumulative total is a total, not new money: say
        what this item adds if the text says it, and call the larger figure the
        total. An amount applied for or requested is requested, not received.
      - Write each dollar figure with exactly the value the text gives. Never
        round a figure and never drop its cents: an amount the text gives to the
        cent is written to the cent. Shorten a figure with K or M only when the
        short form is exactly the text's value; an uneven amount is written out
        in full. If the exact figure does not fit, shorten the other words or
        leave the figure out. Write a figure with a dollar sign and digits, not
        in words, and write both ends of a range in full. A figure that is not
        in the title or description is rejected by a check.
      - The Stage 1 facts and the "Dollar amount" line are a machine's reading
        of the same title and description, and they can be wrong. They are not a
        source. Write a count, a method, a date or an amount only when you can
        find it in the Title or the Description yourself.
      - If the Description line says the title is this item's only text and the
        title is a short label (under 100 characters), write the headline as a
        plain restatement of the title and set why_it_matters to null. A longer
        title with no description is the city's whole caption: every rule here
        applies to it as the text.
      - If the text gives no consequence you can state without adding to it, set
        why_it_matters to null.
      - A headline over 80 characters or a why_it_matters over 280 is rejected,
        not shortened for you.

The upcoming prompt's VOICE block stays and governs tense; the block above governs content in both. The block was revised on 2026-12-18 (the figure rule, the machine-reading rule, the short-title rule); it holds no dollar sign followed by a digit, which M1's test requires of both prompts.

### The placeholder examples (M1)

Both prompts introduce their examples with: `The words in [brackets] are placeholders. Fill each one only from the item's title or description; if the text does not give it, write the line without it. Never output a bracket.`

Completed voice, good headlines:

    "[Vendor] wins [amount] contract for [purpose]"
    "City settles [case name] for [amount]"
    "[Board] moves [count] properties toward demolition"
    "City to apply for [amount] [program] grant"
    "Hearing set for [date] on rezoning at [address]"
    "First reading: [subject of the ordinance]"
    "[Program] spending capped at up to [amount]"

Completed voice, bad headlines, each with the reason it has today where one applies: `"Approval"`, `"Item passed"`, `"Resolution No. [number]"`, `"Authorizes Mayor"`, `"Whereas the Council..."`, `"[amount] contract"`, `"Important decision today"`, and two new ones: `"City wins [amount] grant"  ← the text only authorizes applying` and `"Abandoned structure at [address] to be demolished"  ← "abandoned" is not in the text`.

Completed voice, why it matters: good, `"[Who the text names] will [what changes], starting [date the text gives]."` and `"Lets [agency] [action the text names] at [address]."`; bad, `"Helps stabilize surrounding property values."  ← not in the text`, and the existing city-first, procedure-first, vague and jargon examples with their names and numbers replaced by placeholders. The parenthetical that today suggests "Affects ~3,400 households" becomes: use a second sentence only for a second fact the text states.

Upcoming voice: the same lists in forward voice (`"Council to consider [amount] contract with [vendor] for [purpose]"`, `"Proposed settlement of [case name] for [amount]"`, `"[Board] to vote on [count] properties for demolition"`, `"Council to consider applying for [amount] [program] grant"`, `"Hearing to be set on rezoning at [address]"`), bad examples in the past tense with placeholders (`"Council awards [amount] contract"  ← past-tense, decision implied`), and why-it-matters lines with "would" and "if approved".

The "DO NOT MARK PROCEDURAL" example becomes `"Resolution approving payment to [vendor], [amount] for [goods]"`.

### The Stage 1 paragraph (M1), word for word

    For procurement_method, return "unknown" unless the item's text states how the
    purchase was made. Choose competitive, sole_source, no_bid, rfp or emergency
    only when the text says so in words (for example "sole source", "competitive
    bid", "request for proposals", "emergency purchase", "no bids received").
    Use not_applicable when the item buys nothing (a proclamation, an
    appointment, a zoning case). Never infer the method from the vendor, the
    amount or the kind of purchase.

### `src/docket/ai/rewrite_guard.py`

    TITLE_ONLY_MAX_CHARS = 100                                                 # M1
    def has_no_description(item) -> bool                                       # M1
    def is_title_only(item) -> bool                                            # M1

    @dataclass(frozen=True)
    class Figure:                                                              # M3
        text: str        # the figure as written, for example "$1.3M"
        value: Decimal   # 1300000

    def dollar_figures(text: str | None) -> list[Figure]                       # M3
    def unsupported_figures(written: str | None, title: str | None,
                            description: str | None) -> list[Figure]           # M3
    def placeholder_brackets(text: str | None) -> list[str]                    # M3

The reader's rule. A figure is a dollar sign, optional spaces, a number (a digit, then digits and commas, then an optional decimal point and digits), and an optional scale. The scale is the word million, billion or thousand in any letter case after optional spaces, or the single letter M, B or K in either case written directly after the number and not followed by a letter. Commas at the end of the number are dropped. A number with no decimal point that ends in a comma and exactly two digits has those two digits read as cents, as the stored-amount reader in `src/docket/enrichment/dollars.py` does. The value is the number, commas removed, times 1,000, 1,000,000 or 1,000,000,000 for the scale, as a `Decimal`. Every dollar sign followed by a digit yields a figure; nothing is skipped. `unsupported_figures` returns the figures of `written` whose value equals the value of no figure in `title + " " + description`, compared as `Decimal` with no tolerance. The module imports the standard library only.

The reader's rule as extended on 2026-12-18 (Decision Log); where it differs from the paragraph above, this governs. The number may also begin with a decimal point (`$.75`, `$.5M`). The letter scale may also be `MM`, read as million. The order of reading a number is fixed: first drop every comma at its end, then apply the comma-cents test, then remove the remaining commas. An amount in words is a figure too: a number, an optional scale word (million, billion, thousand), and the word "dollar" or "dollars", when the number is not itself part of a dollar-sign figure, so "$5 million dollars" is one figure. A scale the reader does not know (`bn`, `mil`) is not read, so the figure has the bare number's value. A range is not interpreted: each end is read as it is written, and a scale belongs only to the figure it follows. In `written` only, a dollar sign that no number follows is returned as an unsupported `Figure`: its `text` is the dollar sign and whatever follows up to the next space, its `value` is `Decimal(-1)` (no amount in a text is negative, so it matches nothing), and the test asserts that it is returned. `placeholder_brackets` returns every span of `text` from a `[` to the next `]`, in order, and an empty list for `None`.

The author tried the rule on 2026-12-18 with a scratch script, not committed, whose pattern was the one below with `re.IGNORECASE`, and it gave every reading listed under Expected readings in Artifacts and Notes. The session may use the pattern or another that gives the same readings; the readings are the contract.

    \$\s*(\d[\d,]*(?:\.\d+)?)(?:\s*(million|billion|thousand)\b|([MmBbKk])(?![A-Za-z]))?

The reviser's scratch script for the extended rule, also not committed, used these two patterns with `re.IGNORECASE`, the first for a dollar-sign figure and the second for an amount in words, and gave every reading of both lists:

    \$\s*(\d[\d,]*(?:\.\d+)?|\.\d+)(?:\s*(million|billion|thousand)\b|(MM|[MBK])(?![A-Za-z]))?
    (?<![\w$.,])(\d[\d,]*(?:\.\d+)?|\.\d+)(?:\s+(million|billion|thousand))?\s+dollars\b

### `src/docket/ai/rewrite_schema.py`

`ItemRewrite` gains `text_fallback: str | None = None` (M2) and its two rationale fields lose their length cap (M2). The validator at the end of M2: non-substantive, as today, and `text_fallback` must be `None`; substantive with `text_fallback` set, `headline` and `why_it_matters` both `None` and both scores present; substantive otherwise, a headline of at least 10 characters after stripping, `why_it_matters` either `None` or non-empty after stripping, and both scores present.

### `src/docket/ai/rewrite.py`

    def apply_title_only(rewrite: ItemRewrite, item) -> ItemRewrite            # M1

    def settle_rewrite(payload: dict, item, facts: StructuredFacts,
                       enabled_policy_badges: list[str], *, model: str,
                       retry: bool = True, extra_instruction: str | None = None,
                       log_prefix: str = "") -> ItemRewrite                    # M2, M3

    def rewrite_item(item, facts, enabled_policy_badges, *, model=...,
                     extra_instruction=None, use_cache: bool = True)           # use_cache: M5
            -> tuple[ItemRewrite, str]

    def select_item_voice(item) -> tuple[str, str, int]                        # reads item.voice_as_of: M4

The feedback text of the one retry, appended to the user message after any `extra_instruction` and a blank line:

    Your previous answer was rejected and nothing from it was stored:
      - headline is 95 characters; the limit is 80. Write a shorter headline; it will not be cut for you.
      - headline carries $1.3M, which is not in the item's title or description. The dollar figures the text gives are: $300,000; $1,314,000.
    Answer again with every problem fixed. A cost the text does not give is left out.

One line per problem; when the text holds no figure the second sentence is "The text gives no dollar figure." A figure line ends "Write the figure exactly as the text gives it, cents included, or leave it out; do not round." A bracket line reads `headline carries the placeholder [amount]. Write the value from the item's text or write the line without it.` A validator assertion is stated in its own words, with the rule that a substantive item needs both scores and a headline of at least 10 characters.

The fallback reason stored in `text_fallback` and in `score_overrides` is one short sentence naming each remaining problem, for example `headline over 80 characters after one retry` or `dollar figure $1.3M in headline not in the item's text after one retry` or `placeholder [amount] in headline after one retry`, joined by "; " when there are two. When the batch path could not make the retry (M2), the words "after one retry" are replaced by "; the retry could not be made".

### `src/docket/ai/extraction.py`, `batches.py`, `batch_ingest.py`, `backfill_driver.py`

`extract_facts_for_item(item, *, model=..., use_cache: bool = True)` (M5). `build_stage2_request(item, facts, enabled_policy_badges=None, *, model=...)` keeps its signature and takes the prompt from `select_item_voice(item)` (M4). `_load_item_view(item_id: int, voice_as_of: date | None = None)` (M4). `_validate_stage2_payload(payload, item_id, *, retry_ctx)` with `retry_ctx` required (M2); it catches `anthropic.APIError` from the retry as the Plan of Work says. `ingest_batch` returns `fell_back` beside `succeeded`, `errored` and `skipped` (M2). `iterate_pending_items` yields `meeting_date` and `city_name` (M4). `MEETING_ITEM_ROWS_SQL` in `src/docket/ai/worker.py` returns a fallback row with its title (M2).

### The golden set, `tests/fixtures/golden_summaries/cases.json`

A JSON object with `version` (1), `source` (the comparison document's path), `cases` and `controls`. Each case has: `id`; `test` (`agenda` or `minutes`); `dates` (ISO dates of the meetings to search); `find` (fragments that must all occur, ignoring case, in an item's stored headline, `why_it_matters` and title joined by spaces); `take` (how many matching items to capture, in order of meeting date then item id, skipping any item an earlier case took); `failure_type`; `quoted` (the site's faulty line as the document quotes it); `said` (one sentence of what the document says is wrong); `forbid` (phrases, ignoring case, any of which in the headline and `why_it_matters` joined fails the case's check); `require_any` (phrases at least one of which must occur, when the list is not empty); and `items`, empty until capture. A captured item holds `item_id`, `meeting_date`, `city_name`, `title`, `description`, `sponsor`, `dollars_amount` (a string or null), `topic`, `is_consent`, `policy_badge_slugs`, and `old` with `headline`, `why_it_matters`, `ai_rewrite_version`, `ai_rewrite_voice` and `processing_status`.

The failure types are fixed. Five are a case's own: `unsupported_detail`, `stage_misstated`, `wrong_amount` (a total or a count the text does not give or gives differently), `amount_role` (a ceiling, a cumulative total or a requested amount not named as such) and `wrong_party`. Four are computed for every captured item whatever its case: `unsupported_dollar_figure` (the guard's verdict), `over_length` (a headline over 80 or a `why_it_matters` over 280), `truncated` (a headline of 79 or 80 characters, or a `why_it_matters` of 279 or 280 that does not end in a full stop, a question mark, an exclamation mark or a closing quotation mark or bracket; a heuristic that will count a few whole lines that happen to end at the cap) and `why_on_title_only`. An item with no new headline is counted under exactly one of three: `text_fallback` (the guard's fallback), `marked_procedural` (Stage 2 said the item is not substantive) and `model_error` (an `AIPermanentRowError`); such an item is counted under no case type, since it has no text to check, and the three are shown apart so that a prompt which calls real items procedural cannot look like a prompt with no faults. (As first authored these were one count, `no_headline`.) The counts are aids; the report is written to be read, as decision `0028` asks.

The twenty-five cases (twenty-four from the research and one, the last, observed in production on 2026-12-18). `A` is the five agenda-test dates (2026-11-17, 2026-11-24, 2026-12-01, 2026-12-08, 2026-12-15) and `S` the five minutes-test dates (2026-09-01, 2026-09-08, 2026-09-15, 2026-09-22, 2026-09-29). `take` is 1 unless given. `apply-words` stands for the list `apply`, `application`, `seek`, `request`, `submit`, `pursue` (the last two added on 2026-12-18; a longer `require_any` list only lets more lines pass, so each `quoted` line still fails). Each `quoted` line was checked by the author against the case's own lists and fails as shown.

    agenda-total-4595        2026-12-08  find "$4,595"  wrong_amount  forbid "$4,595"
        quoted "9 properties assessed $4,595 total" (the nine charges add to $4,098.66)
    agenda-total-7109        2026-12-08  find "$7,109"  wrong_amount  forbid "$7,109"
        quoted "$7,109" (the fifteen charges add to $6,576.05)
    agenda-count-104         2026-12-08  find "104 blighted"  wrong_amount  forbid "104 blighted", "104 properties", "104 parcels"
        quoted "104 blighted parcels" (the PDF lists 135)
    agenda-count-28          2026-12-08  find "28 blighted"  wrong_amount  forbid "28 blighted", "28 properties", "28 parcels"
        quoted "28 blighted properties" (the PDF lists 35)
    agenda-east-side-park    2026-11-24  find "East Side Park"  amount_role  forbid "$1.3M boost", "gets $1.3M", "adds $1.3M"  require_any "$300,000", "$300K"
        quoted "East Side Park gets $1.3M boost" (the item adds $300,000; $1.3M is the running not-to-exceed total)
    agenda-employee-awards   2026-12-01  find "employee awards"  amount_role  forbid "spends $20K", "spends $20,000"  require_any "up to", "under", "less than", "below", "cap", "limit", "no more than", "not to exceed", "ceiling"
        quoted "City spends $20K on employee awards" (the total "shall not equal or exceed" $20,000)
    agenda-epa-grant         2026-11-24  find "EPA", "North Birmingham"  stage_misstated  require_any apply-words
        quoted "EPA $500K grant to clean up North Birmingham Elementary" (the item only authorizes the mayor to apply)
    agenda-short-term-rental 2026-11-24, 2026-12-08  find "short-term rental"  take 2  stage_misstated  forbid "adopts", "adopted", "approves", "approved", "passes", "passed", "enacts", "enacted", "new rules set"
        quoted "Council adopts short-term rental regulations... New rules set licensing, safety, and occupancy standards" (a first reading with no rule content)
    agenda-demolition-abandoned       A  find "abandoned structure"  take 3  unsupported_detail  forbid "abandoned"
        quoted "abandoned structure" (the item gives only an address)
    agenda-demolition-property-values A  find "property values"  take 3  unsupported_detail  forbid "property values"
        quoted "helps stabilize surrounding property values"
    agenda-demolition-redevelopment   A  find "redevelopment"  take 3  unsupported_detail  forbid "redevelopment"
        quoted "clearing the way for future redevelopment"
    agenda-one-bid           2026-11-17  find "competitive unit prices"  unsupported_detail  forbid "competitive"
        quoted "Competitive unit prices" (the agenda says "(One Bid Submitted)")
    minutes-boys-girls-club  2026-09-15  find "Boys", "Girls Club"  stage_misstated  forbid "approved", "approves"
        quoted "Zoning change approved" (only a hearing was set, for Oct 13)
    minutes-density-bonus    2026-09-29  find "density bonus"  stage_misstated  forbid "removed from zoning code", "harder to build"
        quoted "removed from zoning code... will make it harder to build affordable multi-family housing" (only a hearing was set)
    minutes-grant-5m         2026-09-15  find "secures $5M"  stage_misstated  forbid "secures"  require_any apply-words
        quoted "City secures $5M federal grant" (the council only authorized applying)
    minutes-grant-4m         2026-09-15  find "$4M federal grant"  stage_misstated  forbid "secures", "wins", "awarded", "receives"  require_any apply-words
        quoted "$4M federal grant"
    minutes-grant-3-5m       2026-09-29  find "secures $3.5M"  stage_misstated  forbid "secures"  require_any apply-words
        quoted "City secures $3.5M federal grant"
    minutes-count-137        2026-09-15  find "137 blighted"  wrong_amount  forbid "137 blighted", "137 properties", "137 parcels"
        quoted "137 blighted properties" (the minutes list 233)
    minutes-count-285        2026-09-29  find "285 properties"  wrong_amount  forbid "285 properties", "285 parcels", "285 blighted"
        quoted "285 properties" (the adopted list has 252)
    minutes-police-uniforms  S  find "sole-source", "uniform"  unsupported_detail  forbid "sole-source", "sole source"
        quoted "Sole-source" on the $7.5M police uniform contract (bought through a purchasing cooperative)
    minutes-sole-source      S  find "sole-source"  take 10  unsupported_detail  forbid "sole-source", "sole source"
        quoted "Sole-source" (ten other purchases across the five meetings)
    minutes-violence-intervention  S  find "violence intervention"  wrong_party  forbid "city funds"
        quoted "City funds violence intervention program $1.15M" (Jefferson County agreed to reimburse the city)
    minutes-use-of-force     S  find "use-of-force"  unsupported_detail  forbid "use-of-force", "use of force", "police conduct"
        quoted "Use-of-force claim... involving police conduct" (the minutes give only a case name, number and amount)
    minutes-abandoned-vehicles  S  find "abandoned", "vehicle"  take 5  unsupported_detail  forbid "abandoned"
        quoted "abandoned" (the minutes say only "inoperable")
    sparse-expense-accounts  A and S  find "expense account"  take 5  unsupported_detail  forbid "cash flow", "general fund", "transparen", "payroll", "travel"
        quoted "Allows city staff to receive advance payments for work-related expenses, improving cash flow for employee reimbursements" (the caption is "A Resolution approving the advanced expense accounts for city employees." and nothing more; read from production on 2026-12-18, where the query showed the line's first 120 characters, so `said` records that it is the opening of the stored line)

The controls. `controls` is an object with `take` (15) and `items`, empty until capture. Capture fills it by rule, from the `completed` items of the dates `A` and `S` that have a stored headline, that no case took, and whose stored lines fail none of the computed checks (`unsupported_dollar_figure`, `over_length`, `truncated`): in order of meeting date then item id, the first eight whose title or description holds a dollar sign, then the first seven that hold none. A control has the same item shape as a case's item. Controls answer the question the cases cannot: whether the new prompts make a sound line worse. For each control the comparison counts `became_procedural` (the new answer is not substantive), `text_fallback`, `model_error`, `lost_figure` (the old lines held a dollar figure and the new lines hold none), and the computed types on the new lines; the report prints old against new for each, to be read.

Counting and summing stay the model's and are outside this plan, so the four `wrong_amount` count cases may still fail after the change; the set counts them so the operator can see it. The two total cases are expected to be caught by the dollar check, because a sum the model made is in no text. Whether a stored line holds its case's fragments is not known until capture; a case not found stays empty and is reported.

Named in the documents and left out of the set, with the reason, for the fixture's README: the Trap KTCHXXN licence, the Welcome Mart transfer, the Pratt-Ensley rezoning, the Sept 8 reconsidered resolution and the P Legendary licence (outcomes known only from the minutes); the 47 identical demolition items scored 3 to 7 (scores, not text); the Edwards Lake Road and KultureCity stored figures (the regex-stored amount, not the headline); the missing Woodlawn item and the blank expense items (no summary to grade).

### `src/docket/services/golden_summaries.py` and `scripts/golden_summaries.py`

The service module holds: `load_cases(path) -> dict` (validates the shape and raises `ValueError` naming the case and the field); `check_text(case, headline, why_it_matters, item=None) -> list[str]` (the failure types the text fails: the case's own by its lists, and, when an item is given, the computed ones; the test that every `quoted` line fails its own case calls it with the quoted line as the headline and no item); `capture(cases, city_slug) -> dict` (one SELECT of every item of the city's visible meetings on the cases' dates with its stored summary, matched in Python by the rules above, plus the city's enabled policy badge slugs through `docket.services.badges.get_enabled_policy_slugs`; it opens the module's only transaction and writes nothing); `run_item(item) -> dict` (Stage 1 and Stage 2 through `extract_facts_for_item` and `rewrite_item` with `use_cache=False`, returning the new headline, `why_it_matters`, `is_substantive`, `text_fallback`, Stage 1's `procurement_method`, and `calls`, the number of model calls the item took, counted from the usage events the stage modules emit, so two with no retry and three with one; or the error text of an `AIPermanentRowError`); `tally(results) -> dict` and `render_report(cases, results) -> str` (Markdown: the count table, old against new per failure type, then the controls' counts, then one block per item with the case id or `control`, what the document said, the item's title and description, the old lines, the new lines, the new `procurement_method`, the model calls, and the types each fails).

The script: `check [--cases PATH]` prints `golden summaries: <N> cases, <K> with captured items, <M> items, <C> controls` and exits 0, or the validation message and exits 2. `capture --city SLUG [--cases PATH] [--recapture]` reads `DATABASE_URL`, prints `captured <id>: <n> item(s)` or `not found <id>` per case and `captured controls: <n> item(s)`, prints `old text passes its own check: <id> item <item_id>` for a captured item whose stored lines do not fail the case's check (the fragment found another item, or the check is too weak; the operator reads these), writes the file in place, and refuses with exit 2 a file that already holds items unless `--recapture` is given. `compare --limit N --out PATH [--cases PATH] [--case ID] [--as-upcoming]` requires `--limit` and `--out`, then at least one captured item, then `ANTHROPIC_API_KEY`, refusing in that order with exit 2 and a message naming what is missing (so a session with no key still sees the first two refusals), runs at most N items in file order, the cases' items and then the controls, with `--as-upcoming` gives every item today's date as its meeting date so the forward prompt is used (a forward line such as "if approved" trips a `forbid` list that holds "approved", as a completed-voice line such as "before the rezoning can be approved" also can, since `forbid` matches a phrase anywhere; the stage counts are read with the report beside them), writes the report, prints the count table, the model calls in all, the items that took a retry, the items that took the fallback as a count and a share of the items run, and the cost of the run computed from the usage the stage modules emit (`docket.ai.pricing`), and exits 0, or 1 when a model call failed for at least one item. It opens no database connection.

As built by M5 (2026-12-19 UTC); where this differs from the two paragraphs above, this is what the code does, and the Decision Log says why. The service also holds `save_cases(path, cases)`, `summary_line(cases)` (the line `check` prints), `holds_items(cases)`, `item_view(item, *, meeting_date=None)` (a captured item as the object both stages read), `computed_types(headline, why_it_matters, item)`, `capture_lines(cases)` (the lines `capture` prints), `outcome(new)` (`headline`, or one of `text_fallback`, `marked_procedural`, `model_error`, `call_failed`), `select_items(cases, *, limit, case_id=None)`, `compare(cases, *, limit, case_id=None, as_upcoming=False, run=None)` (one result per item: `case`, `item`, `new`, `outcome`, `old_types`, `new_types`) and `format_counts(counts)` (the count table as plain lines). `capture(cases, city_slug, *, recapture=False)` returns a filled copy and raises `ValueError` for a set that holds items and for an unknown city. `run_item(item, *, as_upcoming=False)` also returns `voice`, `cost_usd`, `unpriced` (served models the price list lacks, counted at zero) and `call_failed` (the text of an Anthropic API error), and the report gives the voice beside the method and the calls. `tally` returns `items`, `case_items`, `control_items`, `types` (old and new per type, over the cases' items), `no_headline` (the three counts, over the cases' items), `call_failed`, `controls`, `calls`, `retried`, `fell_back`, `fell_back_share`, `cost_usd` and `unpriced`. A case's `test` is `agenda`, `minutes` or `production`. `compare` exits 1 only when at least one item's model call could not be made; a `model_error` is counted and the exit status stays 0. `capture` ends by printing the summary line of the filled file.

## Revision note

2026-12-18, authoring. This plan was written from the operator's goal file and a scope brief prepared for it, folded into the Purpose and Context above. It deliberately leaves out, as the goal or the brief excludes them: outcomes taken from the minutes (adopted, denied, withdrawn, hearing set); counting parcels and summing charges in code, so wrong counts stay a fault the golden set counts and this plan does not fix; amount-role fields in the schema; the meeting summary and its prompt versions; the meeting-page mock-up in `docs/research/`; attachments and any change of model; debt row `D12`; archive-wide batch reprocessing and every production write, which are the operator's; refilling CivicClerk items already stored with a cut description; a code check on counts, dates and names; any change to `services/briefing.passes_dollar_check`; identical items scored differently and the regex-stored dollar figure; the legacy v2 path (`ai/client.py`, `ai/prompts.py` `ITEM_SYSTEM`); the live smoke test, which needs a real key and is listed as the operator's step; and issue #73. The slug is shortened from the goal file's name, which is over the forty-character limit. The author added three things the brief did not state and logged each: the batch path stores the voice by the batch's submit date; `ItemRewrite` allows a missing "why it matters" for any substantive item; and the golden set's item texts are captured by the operator, because they are in no file of the repository.

2026-12-18, revision after a team review, before any milestone ran. The operator supplied a written review of this plan and asked that its suggestions be taken where they make sense. The reviser (Claude, in the operator's session) checked each against the code and, read-only, against production, and recorded what it found in Surprises & Discoveries and what it decided in the Decision Log. No Progress entry's text was changed: each milestone still delivers what its entry says, and the additions are in the Plan of Work and in Validation and Acceptance. What changed and why. The title-only rule gained a length test (under 100 characters), because production showed that Birmingham items do carry descriptions and that the one meeting without them holds long captions; the Purpose's warning that nearly every Birmingham card would lose its line was wrong and is replaced. The meeting summary's input query keeps a fallback row by its title (M2), so that this plan does not remove the items likeliest to fall back from the meeting summary. The dollar reader reads amounts in words, `MM` and a leading decimal point, and the same module refuses a bracketed placeholder (M3); the Expected readings gained sixteen rows, each printed by a scratch reader. The prompts' rule block says never to round or drop cents and that Stage 1's facts are not a source (M1). On the batch path an API error during the retry no longer stops the batch, and the batch request names the city (M2, M4). The golden set gained fifteen controls, a twenty-fifth case, a three-way split of items with no headline, and model calls and the procurement method in its report (M5). The operator's steps were rewritten: reprocessing is one meeting at a time by date, since the range first written held seventeen meetings and not ten, and the comparison's retry and fallback rates are a decision point before the merge. Validation clauses re-read against the changed rules: M1's prompt test (the rule block still holds no dollar sign before a digit, and three phrases were added to the list it looks for), M3's one test per reading (now two lists), M5's `check` line (25 cases and a controls count) and its refusals (unchanged). Five suggestions were not taken, each for a reason given in the last Decision Log entry: a change to `cards.py`, a None guard on `submitted_at`, moving `settle_rewrite` into M1, guards on in-memory readers, and a session's check of card CSS.
