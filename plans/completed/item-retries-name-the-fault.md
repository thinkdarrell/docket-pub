# The one retry of an item summary names the fault: how far over a line is, and which score is missing

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows, for each agenda item, a headline and a "why it matters" line that a language model writes from the item's title and description. Code checks the model's answer; an answer that fails a check is sent back once with the problems stated, and if the second answer fails too the row either shows the city's own title (the fallback) or, when the answer has no scores to store, fails outright and the item drops out of the lists.

On 2026-12-19 and 2026-12-20 about 7,400 items of Birmingham and Mobile were rewritten on production under the current prompts. Two things went wrong more often than they should, and both come from what the one retry says:

- A headline over 80 characters is sent back with "Write a shorter headline", and the model writes one that is still over: 26 of the 36 fallback rows on production have that reason. The lines are long because a party's name is long ("Jefferson County Soil and Water Conservation Foundation").
- On an item with almost no text, the model writes a headline but answers null for a score, with a rationale such as "significance cannot be assessed from the text alone". The retry then says only that "the answer's fields contradict each other", the model does the same again, and the row fails. Six items failed this way; one (Mobile item 68788) still has no line. When the same answer also has a headline that is too long, the missing score is not reported at all, and the row fails later with an error that names no field.

After this plan the retry says how many characters over a line is and gives a target fifteen under the cap, names the score that is null and says a thin item is still scored, and reports a missing score even when a line is also too long. No prompt changes and no prompt version is raised. A reader sees the difference as fewer items showing the city's raw title in place of a headline, and no item missing from a list because its answer lacked a score.

How to see it working: the new unit tests named under Validation and Acceptance fail before the change and pass after it, and `./tools/verify` passes. The author measured the new wording against the real model before writing the plan (Surprises & Discoveries): on the 30 items that failed or fell back for length, three runs each, the outcome went from 69 of 90 runs with a headline to 84 of 90, and from 4 failed runs to none. On production the difference is seen by the operator's steps after the merge, which this plan lists and no session takes.

## Progress

- [x] (2026-12-20 16:10Z) M1: the retry's line for an over-long headline or why_it_matters gives the overage and a target fifteen under the cap; a substantive answer with a null score is told which score is null and that a thin item is still scored, also when a line of the same answer is too long; the tests of the old wording are restated; `docs/specs/item-summaries.md` says what the retry says, one decision record says why no prompt changed, and `docs/DEBT.md` loses row `D235`, has row `D229` cut down to what is still open, and gains this plan's operator steps; `./tools/verify` passes.

## Surprises & Discoveries

As authored on 2026-12-20, no milestone has been executed. What follows is what the author observed while authoring.

- Observation: the "fields contradict each other" failures are a substantive answer with a null score, on items with little text, and the model says why in its rationale.
  Evidence: the author ran the five items that had failed on production (68788, 2574, 3596, 3826, 68556) through both stages as the code stood on `origin/main` at `a657674`, three runs each, with the real model and each item read read-only from production, printing every raw Stage 2 answer. Of 24 answers, 12 had `is_substantive` true with `significance_score` null (10 of them with `consent_placement_score` null as well); every one had `stop_reason` `tool_use`, between 285 and 363 output tokens (so none was cut by `max_tokens=1024`), all nine keys present, `confidence` `low`. Two rationales of item 68788, whose whole text is the title "Frank Coleman - Abuse and neglect concerning ordinances pertaining to un-housed and disabled individuals in Mobile.": "Without knowing whether this is a first reading, a hearing, a report, or a vote, the significance cannot be assessed from the text alone." and "Without substantive detail, significance cannot be reliably scored." Four of the five items have no description; the fifth has 42 characters.

- Observation: a missing score is hidden when a line of the same answer is too long, and the row then fails at the fallback with an error that names nothing.
  Evidence: item 2574 on production, 2026-12-20 00:48Z: `stage2 text fallback failed validation after one retry for item 2574: 1 validation error for ItemRewrite  Assertion failed,  [type=assertion_error, ...]`. In the author's runs the same item gave a first answer with an 86-character headline and scores 2 and 8, then a retry answer with an 84-character headline and `significance_score` null. `ItemRewrite` validates field lengths first and runs its cross-field validator only when every field passed, so `_examine` reported the length alone; the fallback payload (headline and why_it_matters set to null) then met the validator's `assert self.significance_score is not None`, which has no message.

- Observation: an over-long headline is over by a few characters because of a long name, and the retry often returns the same length.
  Evidence: item 2574: "City to execute agreement with Jefferson County Soil and Water Conservation Foundation" (86), then "Mayor to sign agreement with Jefferson County Soil and Water Conservation Foundation" (84); in another run the retry returned the same 84-character line it was sent back for. Production, 2026-12-20, rows stored under rewrite versions 5 and 101 with a fallback reason, by city: Birmingham 14 `headline over 80 characters after one retry`, 4 a dollar figure; Mobile 12 `headline over 80 characters after one retry`, 6 a dollar figure. Of the 26 length rows, 14 have no description (nine Birmingham titles cut at 256 characters by the old adapter, five Mobile demolition titles of 100 to 108 characters).

- Observation: changing only what the retry says mends most of both, measured on the real model.
  Evidence: the script under Artifacts and Notes, run by the author on 2026-12-20 against `origin/main` at `a657674` with the real model, on 30 items (the five that had failed, of which item 2574 is also a length-fallback row, and the other 25 length-fallback rows; the ids are under Artifacts and Notes), three runs each, two arms run side by side. Arm `base` is the code as it stood; arm `new` wraps `_examine` to replace the length sentence and to add or replace the null-score sentence with the texts under Interfaces and Dependencies, and changes nothing else.

      ARM base {'failed': 4, 'retries': 58, 'fallback_headline': 16, 'ok': 69, 'fallback_dollar': 1} calls 148
      ARM new  {'ok': 84, 'retries': 65, 'fallback_headline': 3, 'fallback_dollar': 2, 'fallback_why_it_matters': 1} calls 155

  Each arm is 90 runs. `ok` is a stored headline; `calls` counts Stage 2 calls only. In arm `base` 13 of the 30 items had at least one run that failed or fell back; in arm `new`, 5. Item 68788 failed three of three in `base` and was stored three of three in `new`; item 2574 went from two fallbacks and one failure to three stored headlines.

- Observation: a shorter headline can lose a word that mattered. Not measured.
  Evidence: in arm `new`, item 68705 ("Declare the structure at 855 S. Washington Avenue a public nuisance and order it demolished.") once came back as "Structure at 855 S. Washington demolished", which states as done what the text orders; its other two runs kept "ordered demolished" and "demolition ordered". Item 2574 once came back as "Mayor to sign agreement with Soil and Water group". The author did not read all 84 headlines of either arm against their items, and no grader did. The same hazard exists in the `base` arm's retries; whether the lower target makes it more frequent is not known.

- Observation (M1): a sentence of the spec outside the section the plan lists cited `D235`, and one test's docstring described the failure path the change removes.
  Evidence: `grep -rn "D235" docs/specs` printed `docs/specs/item-summaries.md:74`, the count check's "What it does not do"; the docstring is that of `TestOverLengthIsSentBackNeverCut::test_overlong_second_answer_with_null_scores_fails_the_row`. Both are mended and each has a Decision Log entry. The plan's Context was built from a grep for the old wording, which finds neither.

- Observation (M1): the throwaway-database command of Concrete Steps works for the two files as written.
  Evidence: it was run four times in this session (the failing run, the passing run twice, the removal check); `tools/test-db --suffix retry` printed the URL `postgresql://docket:docket_dev@localhost:5432/docket_test_3b0e71c8_retry` as its last line and `--drop --suffix retry` removed it. The session wrote the output to its scratchpad and not to `/tmp/retry-tests.txt`.

## Decision Log

- Decision: change what the retry says, not the prompts.
  Rationale: a prompt change raises `ITEM_REWRITE_PROMPT_VERSION` and its upcoming twin, which marks the roughly 7,400 rows rewritten on 2026-12-19 and 2026-12-20 as written under an older prompt for one sentence about scores; the retry wording is code, changes no stored version, and was measured to work. The cost is one extra model call on an item whose first answer has a null score.
  Date/Author: 2026-12-20, the plan's author.

- Decision: a second answer that still has a null score fails the row, as it does today.
  Rationale: `ItemRewrite` requires both scores of a substantive row, the fallback row keeps the model's scores, and nothing downstream can rank a row with none. Code does not invent a score. What changes is that the failure's message names the score.
  Date/Author: 2026-12-20, the plan's author.

- Decision: the target the retry gives is the cap minus 15 characters for both lines (65 for a headline, 265 for why_it_matters), held in one constant.
  Rationale: that is the wording that was measured. The model does not count characters exactly, and a target at the cap returned lines of 84 for a cap of 80. A different margin would be a wording no one has run.
  Date/Author: 2026-12-20, the plan's author.

- Decision: the strict dollar check is left alone.
  Rationale: 10 of the 36 fallback rows are a dollar figure the text does not hold as written (most of Mobile's are a rounded form of a figure the title gives). Whether the check tolerates rounding is the open question of `docs/specs/item-summaries.md`, What is not built, and wants its own measurement; `src/docket/ai/rewrite_guard.py` is not edited by this plan.
  Date/Author: 2026-12-20, the plan's author.

- Decision: this plan has one milestone and its closing work is inside it; the plan is run outside `cycle-run`, as plan `item-counts-come-from-the-text` was.
  Rationale: the change is one function and its tests and documents. `cycle-run`'s preflight needs a worktree named for the plan; the operator asked for speed and the branch lives in an existing worktree.
  Date/Author: 2026-12-20, the plan's author.

- Decision: the M1 session made the opening run of `./tools/verify` instead of reading it from the plan.
  Rationale: the plan's own run was made one documents-only commit behind `origin/main`, so the plan names no commit whose tree differs from this one by the plan file alone (`skills/plan-execute/SKILL.md`, Execute). The run on `3362f97` printed `verify: all 6 checks passed in 80s.`
  Date/Author: 2026-12-20, the M1 session.

- Decision: `TestTheRetryNamesTheFault` has eight test methods for the plan's seven tests; the plan's test 3 is two methods, one for a single null score and one for both.
  Rationale: test 3 states two first answers, and each needs its own run of `rewrite_item`; two methods let a failure name which. The new assertions match the whole feedback line (from its `  - ` to the newline), so a sentence that merely begins correctly does not pass.
  Date/Author: 2026-12-20, the M1 session.

- Decision: the docstring of one existing test, `TestOverLengthIsSentBackNeverCut::test_overlong_second_answer_with_null_scores_fails_the_row`, is reworded in the commit that changes the code; its body is untouched.
  Rationale: it said the row fails because "the fallback payload is validated again", which the change makes false: the null scores are now read from the payload and the row fails with the sentence that names them. The plan's list of prose stating the old behaviour did not hold this docstring. The test still passes as written (it asserts only that `AIPermanentRowError` is raised).
  Date/Author: 2026-12-20, the M1 session.

- Decision: an answer that breaks an assertion with a message and also has a null score gets both problems, the message's and the null score's.
  Rationale: the Plan of Work says to keep today's problem for an assertion with a message and, after the loop, to add the null-score problem whenever `_null_scores` is not empty; the two do not exclude each other. The case arises only for a substantive answer whose headline is under 10 characters and whose score is null; no test states it and the author's measurement did not meet it.
  Date/Author: 2026-12-20, the M1 session.

- Decision: one sentence of `docs/specs/item-summaries.md` outside the section the plan names is edited: the last sentence of "What it does not do" under the count check, which said that `D235` of `docs/DEBT.md` holds the operator's steps.
  Rationale: M1 deletes `D235`, and the sentence would then cite a row that does not exist. It now says the 18 stored rows the check refused were listed, re-queued and rewritten on production on 2026-12-19, which is this plan's Artifacts and Notes. The plan's Context did not list this reference.
  Date/Author: 2026-12-20, the M1 session.

- Decision: the new debt row `D236` takes the place in the table that `D235` had, and `D229` keeps its place; `D229`'s trigger column now reads "Open now", since its old trigger (the merge of pull request 210) has passed.
  Rationale: the register is in id order and `D236` is the highest id. The two open steps of `D229` wait on nothing but the operator.
  Date/Author: 2026-12-20, the M1 session.

## Outcomes & Retrospective

As authored on 2026-12-20, nothing has been executed and there is no outcome to record.

M1, 2026-12-20 (the M1 session). Achieved: in `src/docket/ai/rewrite.py`, `LENGTH_RETRY_MARGIN`, `_null_scores` and `_null_score_problem` exist as Interfaces and Dependencies gives them, and `_examine` builds the length sentence and the null-score sentence in the two measured texts, character for character; a substantive answer with a null score is reported whether or not a line is over its cap, and a second such answer fails the row with `stage2 validation failed after one retry ... <score> is null` in place of the fallback's message that named no field. The six old assertions are restated and `TestTheRetryNamesTheFault` holds the seven tests in eight methods: 11 failed and 123 passed before the code, 134 passed after, and each of twelve removals of a rule failed a test. The spec, decision `0152` and the three debt rows are as the Plan of Work says. `./tools/verify` passed before the first edit (80s) and after the last (79s). Every acceptance clause a session can run was run and met; none is carved out.

What remains: nothing a session can do. Every test stubs the model; the wording's effect on a real model is the author's measurement in Surprises & Discoveries, not this session's, and the session called no model. The operator's four steps are `D236`. The hazard of the last authoring observation stands unmeasured: a shortened headline can lose a word that mattered.

Not done by design: this file is not moved to `plans/completed/`, nothing is pushed and no pull request is opened; those are the author's.

Next: the plan has no further milestone.

Closing note (2026-12-20, the plan's author, after M1). The plan was run outside `cycle-run`: one fresh agent executed M1 under `skills/plan-execute/SKILL.md`, and the author read its diff of `src/docket/ai/rewrite.py` against Interfaces and Dependencies and found the two texts and the three definitions as specified. The author's `./tools/verify` on the commit that carries this note is recorded in the pull request. No review panel and no retro pass were run; the operator chose speed, and the measurement in Surprises & Discoveries is the evidence the change rests on. The milestone session called no model. What stays open is the operator's four steps on debt row `D236`, and with them the two things the measurement did not settle: the share of re-queued rows that still take the fallback on production, and whether a shortened headline drops a word that mattered. The file moves to `plans/completed/` with this note.

The operator's steps, taken (2026-12-20, the plan's author, with the operator's go-ahead; debt row `D236` is deleted with this note). Pull request 213 merged as `8044b65` and the worker was deployed at that commit. The step 2 query listed 26 rows (ids 279, 289, 635, 1760, 2543, 2574, 2844, 3126, 3595, 59139, 60598, 61575, 61789, 68170, 68291, 68624, 68705, 68868, 68869, 69395, 69430, 69457, 69634, 69765, 69936, 70439); they and item 68788 were re-queued and rewritten in one run of `python -m docket.ai.cli --items --limit 27`: 27 processed, 0 failed, $0.27, 19 retries logged. 26 of the 27 now hold a headline, item 68788 among them; item 279 took the fallback again (`headline over 80 characters after one retry`). The author read the 26 headlines against their titles, and the full text of eight of them. One misstates its item: item 68705, "Structure at 855 S. Washington demolished", where the title declares the structure a public nuisance and orders it demolished; this is the fault the measurement saw once and did not count. Three other demolition items of the same form came back as "declared public nuisance", which is true and leaves the order out. Item 68788 reads "Ordinance on abuse and neglect affecting unhoused and disabled residents" for a title that names a speaker on that subject. No grader read these lines.

## Context and Orientation

The item pipeline. Each `agenda_items` row is summarised by two model calls: Stage 1 (`src/docket/ai/extraction.py`) extracts facts, Stage 2 (`src/docket/ai/rewrite.py`) writes a headline (at most 80 characters) and a "why it matters" line (at most 280), two scores from 0 to 10 (`significance_score`, `consent_placement_score`), badge suggestions and a confidence. `docs/specs/item-summaries.md` is the present-tense description; read its section "A line is never cut: one retry, then the city's title" before editing.

Where an answer is checked. In `src/docket/ai/rewrite.py`, `settle_rewrite` is the one function both paths use (the daily worker through `rewrite_item`, the batch path through `src/docket/ai/batch_ingest.py`). It calls `_examine(payload, item, log_prefix)`, which validates the model's answer against `ItemRewrite` (`src/docket/ai/rewrite_schema.py`) and returns `(payload, rewrite, problems)`. A problem is `_Problem(kind, sentence, reason)`: `sentence` is the line of feedback the retry gives the model (`_feedback_text` joins them), `reason` the fragment stored when the row takes the fallback. Kinds `length`, `figure`, `bracket` and `count` can take the fallback (`_FALLBACK_KINDS`); kind `assertion`, a broken cross-field rule of `ItemRewrite`, cannot, and a second answer with one raises `AIPermanentRowError` (status `failed_permanent`).

How `_examine` reads a validation error today. When `ItemRewrite.model_validate` raises, each error is read: `string_too_long` on `headline` or `why_it_matters` becomes a `length` problem whose sentence is `"{field} is {n} characters; the limit is {cap}. Write a shorter {field}; it will not be cut for you."`; `assertion_error` becomes an `assertion` problem whose sentence is the assertion's message followed by `_ASSERTION_RULE`, or, when the assertion has no message, `"the answer's fields contradict each other"` followed by `_ASSERTION_RULE`; anything else raises at once. The two asserts that a substantive answer has each score (`rewrite_schema.py`, the last two lines of the validator's substantive branch and the two of its `text_fallback` branch) have no message. Pydantic runs the `model_validator(mode='after')` only when every field validated, so an answer with a line over its cap is never tested for its scores.

What this plan changes is two sentences and one added test in `_examine`. `ItemRewrite`, the tool schema `STAGE2_TOOL`, the prompts, the prompt versions, `rewrite_guard.py`, `_FALLBACK_KINDS`, the fallback reasons and every stored value stay as they are. No column gains a value and no status transition changes: a row that failed for a null score fails as before, with a clearer `last_error_message`; a row whose retry now succeeds is stored `completed` like any other. The batch path's retry at ingest goes through `settle_rewrite` and so gets the same sentences with no edit to `batch_ingest.py`.

Prose and tests that state the old wording (`grep -rn "the limit is\|for its length alone\|will not be cut for you" tests src docs/specs` on `origin/main` at `5b44dec`). Each is an edit in M1 unless marked:

- `tests/unit/test_rewrite.py` lines 455, 456, 488, 1144, 1290 and `tests/unit/test_batch_ingest.py` line 196: assertions on `'<field> is <n> characters; the limit is <cap>.'` and on `'it will not be cut for you'` (lower case). Restated to the new sentence in the commit that adds the failing tests.
- `docs/specs/item-summaries.md`: the `assertion` bullet of the list of checks; the paragraph "The figure, bracket and count checks run only on an answer that validated, so an answer that is too long is sent back for its length alone"; the retry paragraph's "(the field, its length and the cap; ...)"; the paragraph "If the second answer still has a problem".
- `src/docket/ai/rewrite.py`: the docstring of `_examine`.
- `docs/research/` and `plans/completed/`: history, left alone.

Debt rows that name the file M1 edits (`grep -n "rewrite\.py\|rewrite_schema\.py" docs/DEBT.md` on `origin/main` at `5b44dec` printed `D49` and `D234`). `D49` (trigger "the next change to the rewrite tool schema"): not tripped, `STAGE2_TOOL` and `ItemRewrite` are not changed. `D234` (trigger "The next plan that touches one of the named files mends the faults in that file"): the faults it names in `rewrite.py` and `rewrite_schema.py` are (a) and (b), both already mended and kept on the row only so the letters stand; (c) names `rewrite_guard.py` and (d) to (f) other files, none of which M1 edits. Nothing is owed on it.

Two rows M1 rewrites because the operator's steps they list have been taken; the facts are under Artifacts and Notes, What was run on production. `D235` (the operator's steps of plan `item-counts-come-from-the-text`): all four steps were taken on 2026-12-19; its own closing condition is met and M1 deletes it. `D229` (the operator's steps of plan `item-summaries-say-only-the-text`): steps 4, 5, 7 and 8 were taken, and of step 6 the fallback count was read and the lines were read by a paired grading; what is still open is the look at one fallback card in a browser at about 375 pixels wide, and the read-only count of descriptions at exactly 300 characters (`D231`). M1 replaces the row's text with those two open steps and one sentence of what was done, with a pointer to `docs/research/2026-12-19-summary-recheck/` and to this plan's Artifacts.

Identifiers. A new decision record takes the lowest number above every one spent on `origin/main` and on any open pull request when M1 writes it (`ls docs/decisions | tail`, `gh pr list`; `0151` was the highest on `origin/main` at `5b44dec`, with no open pull request). A new debt row takes the lowest `D` number above every one in `docs/DEBT.md` on `origin/main` and open pull requests at that moment (`D235` was the highest; numbers are never reused, so the deleted `D235` is not available either).

## Plan of Work

M1 is the whole plan. It is one session: the tests, the change to `_examine`, and the documents.

Tests first, committed failing. In `tests/unit/test_rewrite.py` add a class `TestTheRetryNamesTheFault` using the file's `_run_rewrite` and `_user_msg` helpers, with the seven tests listed under Validation and Acceptance, and in the same commit restate the six existing assertions on the old length sentence (listed in Context) to the new one. Run the two files and record the failing totals.

Then the code, all in `src/docket/ai/rewrite.py`. Add the constant `LENGTH_RETRY_MARGIN = 15` beside `_CAPPED_FIELDS`. Add the helper `_null_scores(payload)` and the sentence builder `_null_score_problem(missing)` given under Interfaces and Dependencies. In `_examine`'s handler of the second `ValidationError`: build the `length` problem's sentence in the new form; for an `assertion_error` with a message keep today's problem; for one with no message, do not add a problem inside the loop but remember that one was seen; after the loop, if `_null_scores(payload)` is not empty append `_null_score_problem(...)`, otherwise, if a message-less assertion was seen, append today's generic problem. Update the docstring of `_examine` to say that a substantive answer with a null score is reported whether or not a line is also over its cap. Nothing else in the file changes; in particular the `except ValidationError` around the fallback payload in `_settle` stays, for whatever else a length error may still hide.

Then the documents. `docs/specs/item-summaries.md`: in the retry paragraph replace "the field, its length and the cap" with what the line now says (the field, its length, how far over the cap it is, and a target 15 characters under the cap); in the `assertion` bullet and the "If the second answer still has a problem" paragraph say that a null score is named in the retry and in the failure's message; replace "so an answer that is too long is sent back for its length alone" with a sentence that says such an answer is sent back for its length and, when it is substantive with a null score, for the score as well, and that the figure, bracket and count checks still run only on an answer that validated. One decision record under `docs/decisions/`, in the format of `docs/decisions/DECISION_FORMAT.md`, graduating the first three entries of this plan's Decision Log: the retry names the fault and no prompt changed, a second null score still fails the row, the target is the cap minus 15; it cites the measurement in this plan. `docs/DEBT.md`: delete `D235`; rewrite `D229` as Context describes; add one row for this plan's operator steps, worded from Validation and Acceptance, The operator's steps, with "The pull request merges" as its trigger.

Finally run `./tools/verify`, tick the Progress entry with a timestamp, and write the observed evidence into Artifacts and Notes and an entry under Outcomes & Retrospective. M1 does not move this file to `plans/completed/`.

## Concrete Steps

All commands run from the worktree root with that checkout's `venv/`.

    ./tools/verify

Expected last line, before any edit and again at the end: `verify: all 6 checks passed in <n>s.` The author ran it in this worktree on 2026-12-20 on a branch one documents-only commit behind `origin/main` at `5b44dec` and it printed `verify: all 6 checks passed in 81s.`

To run the two unit files alone while working, build a throwaway database first (a bare pytest against any other database is refused by `tests/conftest.py`), keep the whole output in a file, and read the totals from it:

    URL=$(tools/test-db --suffix retry | tail -1)
    DATABASE_URL="$URL" venv/bin/python -m pytest -rfE tests/unit/test_rewrite.py tests/unit/test_batch_ingest.py -p no:cacheprovider > /tmp/retry-tests.txt 2>&1; echo "exit $?"; tail -3 /tmp/retry-tests.txt
    tools/test-db --drop --suffix retry

The author ran this shape on 2026-12-19 for other files in this worktree and it reached the tests; it has not been run for these two files on this branch.

## Validation and Acceptance

M1 is accepted when all of these hold.

At the commit that adds the tests, before the code change, every test of `TestTheRetryNamesTheFault` except the sixth and seventh fails, and the restated assertions fail; the session records the failing run's totals. After the change the two files pass.

The seven tests of `TestTheRetryNamesTheFault`, each through `_run_rewrite` with stubbed answers built from the file's `VALID_SUBSTANTIVE_RESPONSE`:

1. A first answer with the file's 96-character `OVERLONG_HEADLINE`: the retry's user message holds exactly `headline is 96 characters, 16 over the limit of 80. Write it again in 65 characters or fewer: use a shorter form of a long name, or leave a detail out. It will not be cut for you.`
2. A first answer with the file's 339-character `OVERLONG_WHY`, on an item that is not title-only: the retry's message holds `why_it_matters is 339 characters, 59 over the limit of 280. Write it again in 265 characters or fewer: use a shorter form of a long name, or leave a detail out. It will not be cut for you.`
3. A first answer with `significance_score` null and `consent_placement_score` 5: the retry's message holds `significance_score is null. A substantive item always has both scores as numbers from 0 to 10. When the text is thin, score from what the title states and keep confidence low; never answer null.` followed by a space and the text of `_ASSERTION_RULE`, and does not hold `contradict each other`. With both scores null (the file's `ASSERTION_FAILING_PAYLOAD`) the sentence begins `significance_score and consent_placement_score are null.`
4. A first answer with the 96-character headline and `consent_placement_score` null, then a valid second answer: one retry is made, its message holds both the length sentence of test 1 and `consent_placement_score is null.`, and the second answer is stored.
5. The answer of test 4 given twice: `rewrite_item` raises `AIPermanentRowError` whose text holds `stage2 validation failed after one retry` and `consent_placement_score is null`, and does not hold `text fallback failed validation`.
6. A non-substantive first answer with a headline set (an assertion that has a message): the retry's message holds `procedural items must have null headline` followed by the text of `_ASSERTION_RULE`, as today.
7. A non-substantive first answer with `significance_score` 3 and everything else as a procedural answer has it (a message-less assertion that is not a null score): the retry's message holds `the answer's fields contradict each other`, as today.

`./tools/verify` prints `verify: all 6 checks passed` as its last line.

`grep -rn "the limit is" src/docket/ai/rewrite.py tests/unit/test_rewrite.py tests/unit/test_batch_ingest.py` prints nothing, and `grep -c "for its length alone" docs/specs/item-summaries.md` prints 0.

`grep -c "^| D235 " docs/DEBT.md` prints 0; `grep -c "^| D229 " docs/DEBT.md` prints 1 and that row names the 375-pixel look as open; one new row names this plan and its trigger is the merge.

A new file under `docs/decisions/` carries the next free number and cites this plan.

The operator's steps, after the merge. None is a session's, and each is worded for the new debt row:

1. Merge the pull request and deploy the worker from a clean `main`; the web service does not change.
2. List, read-only, the rows to rewrite: fallback rows whose reason is a length, and the one row that failed for a null score. `SELECT id FROM agenda_items WHERE processing_status = 'completed' AND ai_rewrite_version IN (5, 101) AND (score_overrides->>'text_fallback' LIKE '%over 80 characters%' OR score_overrides->>'text_fallback' LIKE '%over 280 characters%');` The same predicate, counted by city, returned 26 rows on 2026-12-20 (14 Birmingham, 12 Mobile). Item 68788 (Mobile, 2024-11-26) is `failed_permanent` with no stored versions.
3. Re-queue exactly those rows and at once run the worker's CLI with the count: for the fallback rows `UPDATE agenda_items SET processing_status = 'pending'::processing_status_enum, ai_rewrite_version = NULL WHERE id = ANY('{<the ids>}'::int[]) AND processing_status = 'completed'::processing_status_enum;` (a row at the current versions is claimed only when its stored rewrite version is cleared; `tests/unit/test_requeue_current_version_rows.py`), for item 68788 `UPDATE agenda_items SET processing_status = 'pending'::processing_status_enum WHERE id = 68788 AND processing_status = 'failed_permanent'::processing_status_enum;`, then `python -m docket.ai.cli --items --limit <n>`.
4. Read the result: `SELECT id, processing_status, headline, score_overrides->>'text_fallback' FROM agenda_items WHERE id = ANY('{<the ids>}'::int[]);`. The author's measurement gives roughly nine in ten a headline; read the new headlines against their titles for a word lost in the shortening (Surprises & Discoveries, last entry). A share of fallbacks well above that, or a shortened line that misstates its item, becomes a decision or a row of its own.

## Idempotence and Recovery

Every step of M1 is an edit to files under git and can be redone. `./tools/verify` builds and drops its own database; a second run in the same checkout while one is running is refused with exit 3. If a throwaway database built with `tools/test-db --suffix retry` is left behind, `tools/test-db --drop --suffix retry` removes it. The operator's re-queue is safe to repeat: its `WHERE` names `completed` rows by id, and a row already rewritten with a headline is no longer listed by step 2.

## Artifacts and Notes

Nothing has been run by a milestone session yet; M1 records its failing run, its passing run and its `./tools/verify` line here.

M1's runs, by the M1 session on 2026-12-20, all from the worktree root.

- Before any edit, `./tools/verify` on `3362f97` with a clean tree: `verify: all 6 checks passed in 80s.`
- The failing run, on the tree of the commit that adds the tests and before any change to `src/`. Command: `URL=$(tools/test-db --suffix retry | tail -1)` then `DATABASE_URL="$URL" venv/bin/python -m pytest -rfE tests/unit/test_rewrite.py tests/unit/test_batch_ingest.py -p no:cacheprovider`. Last line: `11 failed, 123 passed, 1 warning in 1.72s`. The eleven: the five tests that hold the six restated assertions (`TestOverLengthIsSentBackNeverCut::test_overlong_headline_is_sent_back_once_and_never_cut`, which holds two of them, and `::test_overlong_why_it_matters_is_sent_back_once`; `TestWhiteSpaceAroundALineDoesNotCount::test_an_overlong_line_is_measured_without_its_white_space`; `TestTitleOnlyWhyIsNotMeasured::test_an_overlong_headline_is_still_sent_back`; `test_batch_ingest.py::test_validate_stage2_payload_sends_overlong_headline_back_once`) and six of the eight methods of `TestTheRetryNamesTheFault`. The two of that class that passed are the plan's tests 6 and 7 (`test_an_assertion_with_a_message_is_stated_as_before`, `test_a_messageless_assertion_that_is_no_null_score_is_stated_as_before`), as the acceptance says.
- The passing run, the same command on the tree of the commit that changes `src/docket/ai/rewrite.py`: `134 passed, 1 warning in 1.28s`, exit 0. Run again after the one docstring edit named in the Decision Log, it printed `134 passed, 1 warning in 1.35s`, exit 0. `tools/test-db --drop --suffix retry` then removed the throwaway database, and `grep -rn "the limit is" src/docket/ai/rewrite.py tests/unit/test_rewrite.py tests/unit/test_batch_ingest.py` printed nothing (exit 1).
- The removal check of `skills/plan-execute/SKILL.md`: twelve copies of `src/docket/ai/rewrite.py` compiled in memory by a pytest plugin in the session scratchpad, each with one rule taken out, and `TestTheRetryNamesTheFault` run against each (`-k TestTheRetryNamesTheFault`, 8 selected). Twelve removals tried, twelve failed at least one test, no assertion added after the commit that holds the tests failing. The removals and the number of the eight that failed: the old length sentence (3); the margin 10 in place of 15 (3); `_null_scores` without its test of `is_substantive` (1); a null score reported only when a message-less assertion was seen, so not beside a long line (2); the general sentence said as well as the null-score sentence (2); no general sentence (1); an assertion with a message dropped (1); "is" for two scores (1); the two scores in the other order (1); the sentence about thin text left out (3); the null-score problem given a fallback kind (1); no `_ASSERTION_RULE` after the null-score sentence (2).
- The documents. Identifiers: `ls docs/decisions | tail` showed `0151` as the highest and `gh pr list --state open` printed nothing, so the decision record is `0152` (`docs/decisions/0152-the-one-retry-of-an-item-summary-names-the-fault-and-no-prompt-changes-for-it.md`); the highest row of `docs/DEBT.md` was `D235`, so the new row is `D236`. After the edits: `grep -c "^| D235 " docs/DEBT.md` printed 0, `grep -c "^| D229 " docs/DEBT.md` printed 1, `grep -c "^| D236 " docs/DEBT.md` printed 1, and `grep -c "for its length alone" docs/specs/item-summaries.md` printed 0. `grep -rn "D235" docs AGENTS.md ARCHITECTURE.md GOALS.md src tests skills` printed nothing.
- The closing run: `./tools/verify` on the tree of commit `a12271b` (the documents; the three commits before the tick are `cb43e4b` tests, `4c51640` code, `a12271b` documents), exit 0, last two lines `verify: 79s of the 360 s budget (AGENTS.md Commands).` and `verify: all 6 checks passed in 79s.` The commit that ticks M1 changes this file alone; the session ran `./tools/verify` once more on it and reports that line in its handoff, since writing it here would make another commit.

What was run on production, by the plan's author with the operator's go-ahead for each write, through `python -m docket.ai.cli --items` on the worker. These are the facts `D229` and `D235` are rewritten from.

- 2026-12-19, worker and web at `6450cb2` (pull request 210): the ten graded Birmingham meetings reprocessed, 723 items, no failures, 3 fallbacks; then the rest of Birmingham 2026, 2,078 items in 41 meetings, no failures, 7 fallbacks. The old and new lines of the ten meetings were graded as a pair against the city's documents (`docs/research/2026-12-19-summary-recheck/`).
- 2026-12-19 (2026-12-20 UTC), worker at `a657674` (pull request 211, the count check): the 18 stored lines the count check refuses were listed, re-queued and rewritten; 16 came back without the count, 2 took the fallback for a headline over 80 characters, none failed. That is `D235`, steps 1 to 4.
- The same evening: Birmingham 2025 from 2025-03-18, 2,172 items, 3 failures (items 3596, 3826, 2574; re-queued and stored, 2574 as a length fallback), 7 fallbacks; Mobile's 1,939 items that were already pending, 2 failures (68556, re-queued and stored; 68788, failed again); Birmingham's remaining 393 items of January to early March 2025 and 127 items stored in the upcoming voice under version 100, no failures.
- No fallback row's reason ends "the retry could not be made" (the reasons on 2026-12-20 are the two kinds listed in Surprises & Discoveries), so step 7 of `D229` had nothing to re-queue.
- Not done: the look at a fallback card in a browser at about 375 pixels wide (`D229`, step 6), and the count of descriptions at exactly 300 characters (`D231`). Meeting executive summaries were not rebuilt. Mobile's completed items of 2025 and 2026 written under older prompts (4,659 on 2026-12-20), Vestavia Hills' 17, and Birmingham before 2025 have not been reprocessed.

The measurement script, as run (it reads items read-only from production and calls the real model, so a factory session cannot run it; it is here so the figures have their printer). Arguments: the arm, the runs per item, the item ids. Environment: `PROD_URL` (the production public URL), `ANTHROPIC_API_KEY`, `PYTHONPATH=src`, and `DATABASE_URL` set to any name, since nothing opens it. The ids: `68788 2574 3596 3826 68556 279 289 635 1760 2543 2844 3126 3595 59139 60598 61575 61789 70439 68170 68291 68624 68705 68868 68869 69395 69430 69457 69634 69765 69936`.

    """Measure the retry wording: arm 'base' is the code as it stands, arm 'new' changes only what the one retry says."""
    import json, os, sys, psycopg2, psycopg2.extras
    from collections import Counter
    from docket.services.golden_summaries import item_view
    from docket.ai import rewrite as rw
    from docket.ai.extraction import extract_facts_for_item
    from docket.ai.exceptions import AIPermanentRowError
    arm, runs, ids = sys.argv[1], int(sys.argv[2]), [int(x) for x in sys.argv[3:]]
    c = psycopg2.connect(os.environ["PROD_URL"], options="-c default_transaction_read_only=on")
    cur = c.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""SELECT ai.id, m.meeting_date, mu.name AS city_name, ai.title, ai.description, ai.sponsor, ai.dollars_amount, ai.topic, ai.is_consent
                     FROM agenda_items ai JOIN meetings m ON m.id=ai.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE ai.id = ANY(%s)""", (ids,))
    rows = {r["id"]: r for r in cur.fetchall()}; c.close()
    calls = [0]; orig_create = rw.anthropic_client.messages.create
    def create(**kw): calls[0] += 1; return orig_create(**kw)
    rw.anthropic_client.messages.create = create
    if arm == "new":
        orig_examine = rw._examine
        def examine(payload, item, log_prefix):
            payload, rewrite, problems = orig_examine(payload, item, log_prefix)
            out = []
            for p in problems:
                if p.kind == "length":
                    field = p.reason.split()[0]; cap = int(p.reason.split()[2]); n = len(payload[field])
                    p = rw._Problem(kind="length", reason=p.reason, sentence=(
                        f"{field} is {n} characters, {n - cap} over the limit of {cap}. Write it again in {cap - 15} characters or fewer: "
                        f"use a shorter form of a long name, or leave a detail out. It will not be cut for you."))
                out.append(p)
            missing = [f for f in ("significance_score", "consent_placement_score") if payload.get(f) is None]
            if payload.get("is_substantive") and missing:
                said = (f"{' and '.join(missing)} {'is' if len(missing) == 1 else 'are'} null. A substantive item always has both scores as numbers "
                        f"from 0 to 10. When the text is thin, score from what the title states and keep confidence low; never answer null")
                out = [p for p in out if p.kind != "assertion"]
                out.append(rw._Problem(kind="assertion", sentence=f"{said}. {rw._ASSERTION_RULE}"))
            return payload, (rewrite if not out else rewrite), out
        rw._examine = examine
    tot = Counter(); per = {}
    for i in ids:
        r = rows[i]
        view = item_view({"item_id": i, "meeting_date": r["meeting_date"].isoformat(), "city_name": r["city_name"], "title": r["title"], "description": r["description"],
                "sponsor": r["sponsor"], "dollars_amount": str(r["dollars_amount"]) if r["dollars_amount"] is not None else None, "topic": r["topic"], "is_consent": r["is_consent"]})
        per[i] = []
        for n in range(runs):
            before = calls[0]
            try:
                facts, _ = extract_facts_for_item(view, use_cache=False)
                res, _ = rw.rewrite_item(view, facts, [], use_cache=False)
                end = ("fallback_" + res.text_fallback.split()[0]) if res.text_fallback else ("ok" if res.is_substantive else "procedural")
                line = res.headline
            except AIPermanentRowError as e:
                end, line = "failed", str(e)[:80]
            k = calls[0] - before; tot[end] += 1; tot["retries"] += k - 1; per[i].append((end, k, line))
        print(i, per[i], flush=True)
    print("ARM", arm, dict(tot), "calls", calls[0])

## Interfaces and Dependencies

In `src/docket/ai/rewrite.py`, at the end of M1:

    LENGTH_RETRY_MARGIN = 15

    def _null_scores(payload: dict) -> list[str]:
        """The score fields a substantive answer left null, in schema order."""
        if payload.get("is_substantive") is not True:
            return []
        return [f for f in ("significance_score", "consent_placement_score")
                if payload.get(f) is None]

    def _null_score_problem(missing: list[str]) -> _Problem:
        said = (
            f"{' and '.join(missing)} {'is' if len(missing) == 1 else 'are'} null. "
            "A substantive item always has both scores as numbers from 0 to 10. "
            "When the text is thin, score from what the title states and keep "
            "confidence low; never answer null"
        )
        return _Problem(kind="assertion", sentence=f"{said}. {_ASSERTION_RULE}")

The length problem's sentence, with `n = len(payload[field])` and `cap` the field's `max_length`:

    f"{field} is {n} characters, {n - cap} over the limit of {cap}. "
    f"Write it again in {cap - LENGTH_RETRY_MARGIN} characters or fewer: "
    f"use a shorter form of a long name, or leave a detail out. "
    f"It will not be cut for you."

Its `reason` stays `f"{field} over {cap} characters"`, so the stored fallback reasons and the spec's fallback query are unchanged.

These two texts are the ones the author's measurement ran, character for character; a session that finds a reason to word either differently records it in the Decision Log and says that the new wording was not measured.

`_null_scores` reads the payload as `_examine` holds it after enum coercion. A score that is present but out of range or of a wrong type is a field error, not a null score, and raises at once as it does today. No new dependency is added.
