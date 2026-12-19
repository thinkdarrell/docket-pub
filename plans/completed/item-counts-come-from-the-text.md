# An item summary states a count of properties only when the item's text states that number

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows, for each agenda item, a headline and a "why it matters" line that a language model writes from the item's title and description. Many Birmingham items are lists: a resolution that abates nuisances on a long list of parcels, or fixes weed assessments against a list of properties. The model counts the list itself and writes the count into the headline, and the count is wrong. On 2026-12-19 a paired grading of 723 items of ten Birmingham council meetings against the city's agenda PDFs and official minutes found every such self-made count of a long list wrong: 104 where the list holds 165, 97 for 135, 134 for 233, 154 for 252, 129 for 196. Where the city's own text states the number ("291 properties"), the line was right every time.

After this plan, code refuses a line that gives a count of ten or more properties, parcels, lots, vehicles, structures, buildings, addresses, homes, houses or sites when that number is not stated in the item's title or description. The refused answer is sent back to the model once, with the count named, exactly as a wrong dollar figure is today; if the second answer still carries such a count, the row is stored with no headline and no "why it matters" and the reader sees the city's own title. A reader therefore no longer sees "97 properties face nuisance abatement" above a list of 135.

How to see it working: the new unit tests named under Validation and Acceptance fail before the change and pass after it, and `./tools/verify` passes. On production the difference is seen by the operator's steps after the merge, which this plan lists and no session takes.

The plan also mends one small fault a debt row obliges it to mend because it edits the same file (row `D234`, part (a), explained in Context): an item whose only text is a short title loses its headline when the model's "why it matters" is too long twice running, although code would have removed that line anyway.

## Progress

- [x] (2026-12-19 16:27Z) M1: a count of ten or more properties (or the other nouns the plan lists) in a headline or why_it_matters that the item's title and description do not state is refused by `src/docket/ai/rewrite_guard.py`, is one more reason for the single retry and for the title-only fallback, on the worker path and the batch path through `settle_rewrite`; a title-only item's why_it_matters is removed before the length check; `docs/specs/item-summaries.md` states the count check, one decision record says why, and `docs/DEBT.md` holds the operator's steps and what became of `D234` (a) and (c); `./tools/verify` passes.

## Surprises & Discoveries

As authored on 2026-12-19, nothing has been executed. What the authoring found, with its evidence:

- Observation: two other checks were proposed with this one (refusing the words "abandoned", "vacant", "sole-source" and "competitive" unless the text has them, and refusing "approved"/"adopted" wording on an item whose text says First Reading) and are left out because they do not pay on the lines the current prompts write.
  Evidence: a prototype of all three was run by the author, read-only, on the 977 headline-bearing rows production held under rewrite versions 5 and 101 on 2026-12-19. The word check fired on 4 items, 3 of which the blind graders had rated accurate ("abandoned inoperable vehicle", "fills vacant seat"); the stage check fired on 4, 3 of them rated accurate ("approved at second reading"), and caught none of the 6 lines graders marked for stage or outcome; neither caught any of the 33 lines graders marked as unsupported detail.
- Observation: the count check as specified here refuses about one line in a hundred.
  Evidence: the author's prototype of the rule in Interfaces and Dependencies, run read-only on the 1,011 such rows production held a little later that day, refused 12 items: seven nuisance lists with a self-made count (162, 129, 134, 154, 115 twice, 104, 97), three weed-assessment items whose count of 15 or 30 a grader had found correct, and one "35–40 homes" whose text writes the range another way. It caught five of the six wrong parcel counts the graders found on the new lines.
- Observation: one wrong count cannot be caught by this rule.
  Evidence: item 70101's headline says 28 properties where the list holds 35; its description holds a standalone "28" (the agenda's running number printed before "Parcel ID:"), so the text does state the number.
- Observation: a more permissive reading of the text's numbers (any run of digits anywhere) was measured first and missed "129 properties", because 129 occurs inside a parcel identifier ("13-26-3-00-129.000"). The rule here does not read a number that touches a hyphen, a slash, a letter or a decimal part.
  Evidence: the same prototype run, permissive variant: 8 refused of 1,002, four of the six wrong parcel counts caught.

M1, 2026-12-19, observed by the milestone session:

- Observation: the new tests passed on the first run of the code, so each rule was taken out of a copy of the source held in memory, one at a time (a scratch pytest plugin that compiles the altered module; no committed file was edited), and the two test files were run against each copy. Seventeen removals were tried; twelve failed a test at once, four failed none until a case was added, and one cannot be told from its absence.
  Evidence: the four that failed nothing against the plan's seventeen Expected readings were the look-behind of `_STATED_NUMBER` alone (the look-ahead already refuses "129.000"), its look-ahead alone, the look-behind of `_COUNT`, and the comma alternative of `_COUNT` (each printed `186 passed`). Four cases were added to `test_count_reading` after the commit that holds the tests failing ("14 lots" against "Parcel ID: 22-15-1-14; LOT 3", "27 lots" against the list's "1736 27TH ST", "$1,250 homes repair grants", and an unsupported "1,291 properties"), and each of the four removals then printed `1 failed, 189 passed` naming its case. All four cases give the reading the plan's patterns give; no pattern was changed.
- Observation: the clause of `_text_problems` that leaves a title-only item's `why_it_matters` out of the text checks can no longer be told from its absence through `settle_rewrite`.
  Evidence: with `if not is_title_only(item):` replaced by `if True:` every test passed (`186 passed`), because `_examine` now sets that line to None before `_text_problems` reads it. The clause was left as it stands: it is not this milestone's, and it still says what the function does when called by itself.
- Observation: the answer that is cached for a title-only item now holds `why_it_matters` null, where it held the model's line before.
  Evidence: `_examine` returns the payload it examined and `rewrite_item` caches that payload. No reader is affected: a cached answer is examined again on the way out and `apply_title_only` removed the line there as well.
- Observation: the authoring's breakdown of the prototype's 12 refusals does not add up as worded: "seven nuisance lists with a self-made count (162, 129, 134, 154, 115 twice, 104, 97)" names eight numbers, and seven, three and one make eleven.
  Evidence: the second authoring entry above, read by the M1 session, which has no production database and could not recount. Decision record `0151` gives the eight numbers, the three weed items and the one range, which make twelve, and does not say "seven".
- Observation: identifiers taken. The decision record is `0151` and the debt row is `D235`.
  Evidence: on 2026-12-19 `git ls-tree --name-only origin/main docs/decisions/` ended at `0150`, the highest row of `origin/main`'s `docs/DEBT.md` was `D234`, and `gh pr list` printed nothing with exit 0.
- Observation: a correction to the second entry above, appended and not rewritten. It says "seven nuisance lists" and then names eight numbers; eight is right (162, 129, 134, 154, 115 twice, 104, 97), with three weed-assessment items and one range, twelve in all. The milestone session saw the miscount and decision `0151` gives the eight.
  Evidence: the author's prototype output of 2026-12-19, re-read. After M1, the shipped `unsupported_counts` was run by the author read-only on production on 2026-12-19 over the 1,289 headline-bearing rows then stored under versions 5 and 101: it listed 13 ids (63175, 62782, 60980, 62037, 70089, 70073, 70093, 70086, 62047, 61789, 61353, 62983, 61221), the twelve of the prototype and one more from the meetings rewritten since.

## Decision Log

- Decision: only the count check is built; the word list and the stage check are not.
  Rationale: Surprises, first entry. A check that mostly refuses acceptable lines costs retries and headlines for nothing.
  Date/Author: 2026-12-19, the plan's author (Claude), with the operator's instruction to fold in the quick improvements that pay.
- Decision: the rule is "the number is stated in the text", with a floor of ten, not "the count is correct". Code does not count the list.
  Rationale: counting a list in code is listed in `docs/specs/item-summaries.md` under What is not built, and list formats differ by item and by city. The model's counts of long lists were wrong every time and its counts under ten were not seen wrong. The floor is ten rather than higher because one wrong count seen was 28. The cost is that a correct self-made count of ten or more is refused too (three of the twelve refusals measured); the line then says what the item does without the number, which is within the rule both prompts already state ("every description, cost, count and date written must be in the item's title or description").
  Date/Author: 2026-12-19, the plan's author.
- Decision: a second failure takes the same title-only fallback as a dollar figure, by adding the kind `count` to `_FALLBACK_KINDS`.
  Rationale: decision `0147` (a line that fails a check is sent back once and never cut; a second failure shows the city's title). Code cannot remove a count from a sentence without cutting it.
  Date/Author: 2026-12-19, the plan's author.
- Decision: no prompt changes and no prompt version is raised.
  Rationale: the rule block already tells the model to leave out a count the text does not state, so the prompts say nothing new. Raising `ITEM_REWRITE_PROMPT_VERSION` would mark every row written under version 5 as old; about 1,400 Birmingham rows were rewritten under it on 2026-12-19 and more are being rewritten as this is authored. The response cache is keyed by the prompt version and the user message, so a cached answer that carries an unsupported count is found by the new check on the way out and asked afresh, which `rewrite_item` already does for any cached answer that fails a check.
  Date/Author: 2026-12-19, the plan's author.
- Decision: `D234` part (a) is mended in this plan and part (c) is re-deferred.
  Rationale: `D234`'s trigger is "the next plan that touches one of the named files mends the faults in that file", and this plan edits `src/docket/ai/rewrite.py` (part (a)) and `src/docket/ai/rewrite_guard.py` (part (c)). Part (a) is four lines. Part (c) is that the dollar check does not read an amount written without a dollar sign ("1.3 million", "792,000") and accepts "$1-2 million" when the text holds any $1 figure; no such line was seen among the 723 graded items, reading bare numbers as money would collide with the counts, years and addresses this plan has to tell apart, and it wants its own measurement. M1 writes a dated sentence on the row saying so.
  Date/Author: 2026-12-19, the plan's author.
- Decision: the golden-set command (`scripts/golden_summaries.py`, `src/docket/services/golden_summaries.py`) is not given a computed `unsupported_count` type.
  Rationale: velocity; the operator's check after the merge is the listing snippet under Validation and Acceptance, which uses the new function itself. `src/docket/services/golden_summaries.py` is not edited.
  Date/Author: 2026-12-19, the plan's author.
- Decision: M1 made the starting run of `./tools/verify` instead of reading it from the plan.
  Rationale: the plan names no commit on which a passing run was made, so the rule of `skills/plan-execute/SKILL.md` that lets a session skip the run does not apply. The run printed `verify: all 6 checks passed in 78s.` on `0640967` before any edit.
  Date/Author: 2026-12-19, the M1 session (Claude).
- Decision: M1 added tests the plan does not list: `test_count_constants`, a settle without a retry (the batch path when its live retry cannot be made), a count in a title-only item's `why_it_matters`, an over-long headline on a title-only item still sent back for itself alone, a procedural answer that sets `why_it_matters` on a title-only item still refused, and four cases of `test_count_reading`.
  Rationale: the plan's acceptance names the batch path and the condition `payload.get("is_substantive")`, and the rule-removal check of `skills/plan-execute/SKILL.md` wants each clause held by a test. None changes a value or a pattern the plan gives.
  Date/Author: 2026-12-19, the M1 session (Claude).
- Decision: `docs/birmingham/04-ai-summaries.md` is not edited.
  Rationale: Context says to add a sentence only if its section "Where prose meets numbers: the dollar check" lists the item checks. Read on 2026-12-19, the section is one paragraph about the city page's `passes_dollar_check` and names no item check.
  Date/Author: 2026-12-19, the M1 session (Claude).
- Decision: in `docs/specs/item-summaries.md` the list of checks points to the new section as "the section after the dollar check", not by its name.
  Rationale: the acceptance wants `grep -n "The count check" docs/specs/item-summaries.md` to print one heading line; with the name in the list it printed two lines.
  Date/Author: 2026-12-19, the M1 session (Claude).

## Outcomes & Retrospective

As authored on 2026-12-19, nothing has been executed and there is no outcome to report. The retrospective and the move to `plans/completed/` belong to the retro stage that runs after the milestone, not to the milestone.

M1, 2026-12-19 (the M1 session). Achieved: `unsupported_counts` exists in `src/docket/ai/rewrite_guard.py` with the constants and patterns of Interfaces and Dependencies, unchanged; `_text_problems` reports each unsupported count as a `count` problem, which is a reason for the one retry and, through `_FALLBACK_KINDS`, for the title-only fallback, on the worker path and the batch path, since both come through `settle_rewrite`; a title-only item's `why_it_matters` is removed before the length check (`D234` (a)); the spec, decision `0151`, and rows `D234` and `D235` of `docs/DEBT.md` are written. Every acceptance clause of Validation and Acceptance was run and is recorded under Artifacts and Notes: 24 failed before the code, 194 pass after it, and `./tools/verify` printed `verify: all 6 checks passed in 78s.` No acceptance clause is unmet and nothing was carved out.

What remains: nothing a session can do. Every test stubs the model, so how often a real model, told once not to count, still writes the count (the share of refused lines that end as the fallback) is not known; the operator's four steps (`D235`) are where it is seen. The known miss stands: a wrong count whose number stands alone in the text passes.

Lessons: the plan's seventeen readings, each obtained by running the patterns, still left four clauses of the three patterns that no reading told from their absence; the rule-removal check found them in seventeen runs of under a second each. And a mend placed earlier in a function (`_examine`) can make a later guard (`_text_problems`' title-only skip) untestable through the public path, which is worth knowing before someone removes the guard as dead.

Next: the plan has no further milestone; the retro stage and the move to `plans/completed/` are not this session's.

Closing note (2026-12-19, the plan's author, after M1). The plan was run outside `cycle-run`, whose preflight needs a worktree named for the plan: one fresh agent executed M1 under `skills/plan-execute/SKILL.md`, the author read its diff against Interfaces and Dependencies and found it as specified, and ran the shipped check on production's lines (Surprises, last entry). No review panel and no retro pass were run; the operator chose speed, and the paired comparison of 2026-12-19 is the evidence the change rests on. What stays open is the operator's four steps on debt row `D235` and, unmeasured until then, how many refused lines end as the fallback. The file moves to `plans/completed/` with this note.

## Context and Orientation

The item pipeline. Each `agenda_items` row is summarised by two model calls: Stage 1 (`src/docket/ai/extraction.py`) extracts facts, Stage 2 (`src/docket/ai/rewrite.py`) writes a headline (at most 80 characters) and a "why it matters" line (at most 280). `docs/specs/item-summaries.md` is the present-tense description; read its sections "A line is never cut: one retry, then the city's title" and "The dollar check" before editing.

Where a written line is checked. In `src/docket/ai/rewrite.py`, `settle_rewrite` is the one function both paths use (the daily worker through `rewrite_item`, the batch path through `src/docket/ai/batch_ingest.py`). It calls `_examine(payload, item, log_prefix)`, which validates the model's answer against the `ItemRewrite` schema (`src/docket/ai/rewrite_schema.py`) and then calls `_text_problems(rewrite, item)`. `_text_problems` returns a list of `_Problem(kind, sentence, reason)`: `kind` is `'figure'` for a dollar figure the item's text lacks or `'bracket'` for a bracketed placeholder; `sentence` is the line of feedback the retry gives the model; `reason` is the fragment stored if the retry also fails. Over-length lines become `kind='length'` problems inside `_examine`. With any problem the model is asked once more (`_retry_with_feedback`). If problems remain and all are of a kind in `_FALLBACK_KINDS = frozenset({"length", "figure", "bracket"})`, the row is stored with `headline` and `why_it_matters` NULL and the joined reasons under `text_fallback` (this is "the fallback"; a reader sees the city's own title). The checks themselves live in `src/docket/ai/rewrite_guard.py`, a pure module (standard library only): `unsupported_figures(written, title, description)` and `placeholder_brackets(text)`.

A title-only item is one with no description and a title under 100 characters (`is_title_only` in `rewrite_guard.py`). Code removes its `why_it_matters` after settling (`apply_title_only` in `rewrite.py`), and `_text_problems` already skips that line. But the length cap is enforced earlier, by `ItemRewrite` inside `_examine`, so an over-long `why_it_matters` on a title-only item spends the retry and, if repeated, costs the headline. That is `D234` (a).

The readers of what this plan changes. The only stored value that changes is the free text under `agenda_items.score_overrides->>'text_fallback'`, which gains one more possible fragment ("count ... not in the item's text after one retry"). Its readers test the key's presence, never its text: `MEETING_ITEM_ROWS_SQL` (keeps a fallback row in the meeting summary's input by its title), the card and item templates (print `item.headline or item.title`), and the spec's fallback count query (groups by the text). No column gains a new value and no status transition changes.

Prose that states the list of checks, each an edit in M1: the module docstring of `src/docket/ai/rewrite_guard.py`; in `src/docket/ai/rewrite.py` the docstrings of `_Problem`, `_text_problems` and the two places that say "length, figures and brackets" (near lines 782 and 817 on `origin/main` at `6450cb2`); the module docstring of `src/docket/ai/batch_ingest.py` near line 20 (a comment edit only); and in `docs/specs/item-summaries.md` the list of checks, the retry paragraph, the fallback paragraph, the reason examples, "The dollar check" (its last paragraph says the check "does not check counts"), and "What is not built" (the line "A code check on counts, dates and names"). `docs/birmingham/04-ai-summaries.md` has a section "Where prose meets numbers: the dollar check"; M1 reads it and adds one sentence on the count check if the section lists the item checks, and leaves it alone if it is only about the city page's dollar check. Leave alone: `src/docket/services/briefing.py` and `docs/specs/city-page.md`, whose "dollar check" is a different rule (`passes_dollar_check`).

Debt rows that name the files M1 edits (`grep -n "rewrite_guard\|rewrite\.py\|item-summaries.md" docs/DEBT.md` on `origin/main` at `6450cb2` printed `D9`, `D49`, `D229`, `D234`). `D9` (no specs for some areas): not tripped, the item pipeline already has its spec and M1 keeps it current. `D49` (trigger "the next change to the rewrite tool schema"): not tripped, `STAGE2_TOOL` and `ItemRewrite` are not changed. `D229` (the operator's steps of the earlier plan): not this plan's; left as it stands. `D234`: tripped; part (a) paid and part (c) re-deferred (Decision Log), parts (d) to (f) name files this plan does not edit.

Identifiers. A new decision record takes the lowest number above every one spent on `origin/main` and on any open pull request when M1 writes it (`ls docs/decisions | tail`, `gh pr list` if available; `0150` was the highest on `origin/main` at `6450cb2`, with no open pull request). A new debt row takes the lowest `D` number above every one in `docs/DEBT.md` on `origin/main` and open pull requests at that moment (`D234` was the highest; numbers are never reused, so `D233`, which was paid and deleted, is not available).

## Plan of Work

M1 is the whole plan. It is one session: the guard function, its wiring, the title-only mend, the tests, and the documents.

Tests first, committed failing. In `tests/unit/test_rewrite_guard.py` add one parametrised test, `test_count_reading`, with one case per row of Expected readings under Interfaces and Dependencies, importing `unsupported_counts` inside the test as the file's other tests do. In `tests/unit/test_rewrite.py` add a class `TestCountsComeFromTheText` using the file's `_run_rewrite` helper: an unsupported count in the headline is sent back once and the retry message holds the feedback sentence; a second answer with the count still there takes the fallback with the reason `count 97 properties in headline not in the item's text after one retry`; a count the title states passes on the first call; a count in `why_it_matters` alone is caught; a count under ten passes. Add `TestTitleOnlyWhyIsNotMeasured`: for an item with a short title and no description, an answer whose `why_it_matters` is 300 characters is accepted on the first call, stored with its headline and no `why_it_matters`, with one model call. In `tests/unit/test_requeue_current_version_rows.py` add one test: a row stored at the current versions is re-queued by the id-list statement of Validation and Acceptance and is then returned by `claim_items_v3_sql()`.

Then the code. In `src/docket/ai/rewrite_guard.py` add `COUNT_FLOOR`, `COUNT_NOUNS`, the three patterns and `unsupported_counts` exactly as Interfaces and Dependencies gives them, and extend the module docstring. In `src/docket/ai/rewrite.py`: import `unsupported_counts`; in `_text_problems`, after the bracket loop and inside the same loop over fields, append one `_Problem(kind="count", ...)` per returned count with the sentence and reason given below; add `"count"` to `_FALLBACK_KINDS`; in `_examine`, after white space is stripped from the capped fields and before the first validation, set `payload["why_it_matters"] = None` when `is_title_only(item)` and `payload.get("is_substantive")` is true; update the docstrings named in Context. In `src/docket/ai/batch_ingest.py` update only the module docstring's list of reasons.

Then the documents. `docs/specs/item-summaries.md`: add a section "The count check" after "The dollar check" stating the rule, what it reads as a stated number, the floor, and what it does not do (it does not count a list; a number that happens to stand alone in the text supports the same count; a count written in words is not read); add `count` to the list of checks, to the retry and fallback paragraphs and to the reason examples; change "It does not check counts, dates or names" in the dollar section to "dates or names"; in "What is not built" change "A code check on counts, dates and names" to "A code check on dates and names, and on a count under ten or one written in words" and leave "Counting and summing in code" as it is; say in the title-only section that the line is removed before it is measured. Write one decision record in `docs/decisions/` following `docs/decisions/DECISION_FORMAT.md`, titled so that it says a count of properties in an item summary must be a number the item's text states and code does not count the list, holding the first three decisions of this plan's Decision Log and the measured figures of Surprises. `docs/DEBT.md`: on `D234`, mark (a) as mended in the way (b) is already marked, and add to (c) the dated sentence of the Decision Log; add one new row for the operator's steps of Validation and Acceptance, in order, with the trigger "The pull request merges".

Finally run `./tools/verify`, tick the Progress entry with a timestamp, and write the observed evidence into Artifacts and Notes and an entry under Outcomes & Retrospective.

## Concrete Steps

All commands run from the worktree root with that checkout's `venv/`.

    ./tools/verify

Expected last line, before any edit and again at the end: `verify: all 6 checks passed in <n>s.`

To run the new unit tests alone while working, build a throwaway database first (a bare pytest against any other database is refused by `tests/conftest.py`), keep the whole output in a file, and read the totals from it:

    URL=$(tools/test-db --suffix counts | tail -1)
    DATABASE_URL="$URL" venv/bin/python -m pytest -rfE tests/unit/test_rewrite_guard.py tests/unit/test_rewrite.py tests/unit/test_requeue_current_version_rows.py -p no:cacheprovider > /tmp/counts-tests.txt 2>&1; echo "exit $?"; tail -3 /tmp/counts-tests.txt
    tools/test-db --drop --suffix counts

The author ran this shape on 2026-12-19 for other files in this worktree and it reached the tests; `tools/test-db --suffix <s>` takes one to 32 lower-case letters or digits.

## Validation and Acceptance

M1 is accepted when all of these hold.

Before the code change, at the commit that adds the tests, `test_count_reading`, `TestCountsComeFromTheText`, and `TestTitleOnlyWhyIsNotMeasured` fail (the first with an import error for `unsupported_counts`), and the session records the failing run's totals. After the change they pass.

`./tools/verify` prints `verify: all 6 checks passed` as its last line.

`grep -n '"count"' src/docket/ai/rewrite.py` prints a line holding `_FALLBACK_KINDS`.

`grep -n "The count check" docs/specs/item-summaries.md` prints one heading line, and `grep -c "A code check on counts, dates and names" docs/specs/item-summaries.md` prints 0.

`ls docs/decisions | tail -2` shows one new record above `0150`, and `docs/DEBT.md` holds one new row whose trigger cell reads "The pull request merges" and whose item lists the operator's steps below in order.

The operator's steps, none of which is a session's (a session has no production database and may not deploy). They are written here and on the new debt row.

1. Merge the pull request and deploy the worker from a clean `main`. The web service does not change.
2. List the rows the new check refuses, read-only, from a checkout of `main` with `DATABASE_URL` set to the production public URL:

        venv/bin/python - <<'PY'
        import os, psycopg2
        from docket.ai.rewrite_guard import unsupported_counts
        conn = psycopg2.connect(os.environ["DATABASE_URL"], options="-c default_transaction_read_only=on")
        cur = conn.cursor()
        cur.execute("SELECT id, title, description, headline, why_it_matters FROM agenda_items "
                    "WHERE processing_status = 'completed' AND ai_rewrite_version IN (5, 101) AND headline IS NOT NULL")
        ids = [r[0] for r in cur.fetchall()
               if unsupported_counts(r[3], r[1], r[2]) or unsupported_counts(r[4], r[1], r[2])]
        print(len(ids), ids)
        PY

   The author's prototype printed 12 ids on 2026-12-19 from 1,011 rows; more rows will have been rewritten by then, so expect about one row in a hundred.
3. Re-queue exactly those rows and run the worker's CLI at once with the count the statement prints. A row at the current versions is claimed only when its stored rewrite version is cleared, which is why the statement clears it:

        UPDATE agenda_items
           SET processing_status  = 'pending'::processing_status_enum,
               ai_rewrite_version = NULL
         WHERE id = ANY('{<the ids>}'::int[])
           AND processing_status = 'completed'::processing_status_enum;

        python -m docket.ai.cli --items --limit <n>

4. Read the rewritten lines of those rows: none carries a count of ten or more that the text does not state; count how many took the fallback with `SELECT id, score_overrides->>'text_fallback' FROM agenda_items WHERE id = ANY('{<the ids>}'::int[])`.

## Idempotence and Recovery

Every step of M1 is an edit to files under git and can be redone. `./tools/verify` builds and drops its own database; a second run in the same checkout while one is running is refused with exit 3. If a throwaway database built with `tools/test-db --suffix counts` is left behind, `tools/test-db --drop --suffix counts` removes it. The operator's re-queue is safe to repeat: its `WHERE` names `completed` rows only, and a row already rewritten without the count is no longer listed by step 2.

## Artifacts and Notes

The author's measurements are in Surprises & Discoveries. Nothing has been run by a milestone session yet; M1 records its failing run, its passing run and its `./tools/verify` line here.

M1, 2026-12-19, observed by the milestone session. The starting state, on the tree at `0640967` before any edit:

    $ ./tools/verify
    verify: 78s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

The failing run, with the new tests in place and no change under `src/` (the commit that adds the tests), by the command of Concrete Steps with its output kept in the session scratchpad:

    exit 1
    ================== 24 failed, 166 passed, 1 warning in 1.54s ===================

The 24 are: the 17 cases of `test_count_reading` (`ImportError: cannot import name 'unsupported_counts'`) and `test_count_constants` in `tests/unit/test_rewrite_guard.py`; four of the seven tests of `TestCountsComeFromTheText` (the count in the headline sent back, the fallback after two, the count in `why_it_matters` alone, the settle without a retry); and two of the three of `TestTitleOnlyWhyIsNotMeasured` (the 300-character line accepted on the first call, and an over-long headline sent back for itself alone). The new tests that pass before the change are the ones that say what must stay as it is: a count the title states, a count under ten, a count in a title-only item's `why_it_matters`, a procedural answer that sets `why_it_matters` still refused, and the id-list re-queue statement of `tests/unit/test_requeue_current_version_rows.py`, which tests a statement and not code this plan changes.

The passing run, same command, with `unsupported_counts` in `src/docket/ai/rewrite_guard.py` and its wiring and the title-only mend in `src/docket/ai/rewrite.py`:

    exit 0
    ======================== 190 passed, 1 warning in 1.26s ========================

    $ grep -n '"count"' src/docket/ai/rewrite.py
    454:_FALLBACK_KINDS = frozenset({"length", "figure", "bracket", "count"})
    520:                kind="count",

With the four cases the rule-removal check added (Surprises), the same command printed `194 passed, 1 warning in 1.28s`.

The documents, after they were written:

    $ grep -n "The count check" docs/specs/item-summaries.md
    66:## The count check
    $ grep -c "A code check on counts, dates and names" docs/specs/item-summaries.md
    0
    $ ls docs/decisions | tail -2
    0151-a-count-of-properties-in-an-item-summary-must-be-a-number-the-items-text-states-and-code-does-not-count-the-list.md
    DECISION_FORMAT.md
    $ grep -c "^| D235 .*| The pull request merges" docs/DEBT.md
    1

`D234` now reads "Six small faults, four still open", with (a) marked mended as (b) is and the dated sentence on (c). The throwaway database was removed with `tools/test-db --drop --suffix counts`.

The closing run, on the tree at `cce6f95` (every file but this plan as committed there), started 2026-12-19 16:26Z:

    $ ./tools/verify
    verify: unit+web+services ... ok (39s)
    verify: integration ... ok (27s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: 78s of the 360 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

## Interfaces and Dependencies

No new dependency. In `src/docket/ai/rewrite_guard.py`, at the end of M1, these exist with exactly these values:

    COUNT_FLOOR = 10

    COUNT_NOUNS = ("properties", "parcels", "lots", "vehicles", "structures",
                   "buildings", "addresses", "homes", "houses", "sites")

    # A whole number, then one to four words of which the last is a counted noun.
    _COUNT = re.compile(
        r"(?<![\w$.,/#-])(\d{1,3}(?:,\d{3})+|\d+)\s+(?:[A-Za-z][A-Za-z'-]*\s+){0,3}?(?:"
        + "|".join(COUNT_NOUNS) + r")\b",
        re.IGNORECASE,
    )

    # A number the text states by itself: not part of an identifier, a
    # street ordinal, a dollar amount, a decimal or a time.
    _STATED_NUMBER = re.compile(r"(?<![\w$.,/#-])(\d{1,3}(?:,\d{3})+|\d+)(?![\w/-]|[.,:]\d)")

    # A range of two whole numbers states both ends.
    _STATED_RANGE = re.compile(r"(?<![\w$.,/#-])(\d+)\s*[-–]\s*(\d+)(?![\w/-]|[.,]\d)")

    def unsupported_counts(written: str | None, title: str | None, description: str | None) -> list[str]:
        """The counts of ``written`` (each as written, "97 properties") whose
        number is COUNT_FLOOR or more and is not a number the item's title
        and description state, in the order written."""

The stated numbers are read from `f"{title or ''} {description or ''}"`: every `_STATED_NUMBER` match's group 1 and both groups of every `_STATED_RANGE` match, commas removed, as integers. A match of `_COUNT` in `written` is returned (its whole matched text) when its number, commas removed, is at least `COUNT_FLOOR` and is not among them. `written` empty or None returns `[]`.

Expected readings. Each was obtained by the author by running the patterns above on the example on 2026-12-19, not sketched. `LIST` stands for the description "A Resolution authorizing the abatement of the nuisances existing on the following properties: EEN2026-05471 29-30-1-02-11.000 R; 3028 33RD ST SW; LOT 28 BLK 56 EEN2026-05472 13-26-3-00-129.000 RR; 1736 27TH ST"; the title is a short label in every case and holds no number.

    written                                                        description                                                       returns
    "97 properties face nuisance abatement"                        LIST                                                              ["97 properties"]
    "City abates nuisances on 129 blighted parcels"                LIST                                                              ["129 blighted parcels"]
    "Nuisances abated at 3028 33rd St SW and 1736 27th St"         LIST                                                              []
    "Weed abatement hearing set for 291 properties"                "declaring the weeds growing upon 291 properties to be a public nuisance"   []
    "Weed abatement hearing set for 1,291 properties"              "upon one thousand two hundred ninety-one (1,291) properties"     []
    "Weed liens set on 9 properties"                               "fixing a special assessment against the following properties"    []
    "Weed liens set on 15 properties"                              "fixing a special assessment against the following properties"    ["15 properties"]
    "Greenlining to develop 35–40 homes in Druid Hills"            "to develop 35-40 single family homes"                            []
    "Greenlining to develop 40 homes in Druid Hills"               "to develop thirty-five to forty homes"                           ["40 homes"]
    "City spends $40,000 on 12 vehicles"                           "purchase of police vehicles in the amount of $40,000.00"         ["12 vehicles"]
    "City buys 12 vehicles for police"                             "purchase of twelve (12) police vehicles"                         []
    "Demolition ordered at 5201 Messer-Airport Highway buildings"  "the structure located at 5201 Messer-Airport Highway (Building A)"  []
    "Costs range from $278.16 to $917.56 across 28 lots"           "(Recommended by the Director) 28 Parcel ID: 22-15-1-14-09.000-RR; Cost: $278.16"  []
    "Costs across 28 lots"                                         "Parcel ID: 22-15-1-28-09.000-RR; LOT 3"                          ["28 lots"]
    "Program serves 24 participants at 3 sites"                    "to launch microenterprises"                                      []
    "Fills 12 seats"                                               "appointing members"                                              []
    None                                                           "y"                                                               []

Two of these tell the rule from its neighbours. "129 blighted parcels" against `LIST` is refused under this rule and would be accepted under a rule that reads any run of digits as stated (129 is inside "13-26-3-00-129.000"); the test's comment says so. "Costs range ... across 28 lots" against a text with a standalone 28 is accepted under this rule and is the known limit recorded in Surprises (item 70101).

In `src/docket/ai/rewrite.py`, the problem `_text_problems` appends for each returned count `c` in field `field`:

    _Problem(
        kind="count",
        sentence=(
            f'{field} says "{c}", a count the item\'s title and description do not '
            f"state. Do not count a list yourself: write a count only when the text "
            f"states that number, or write the line without a count."
        ),
        reason=f"count {c} in {field} not in the item's text",
    )

and `_FALLBACK_KINDS = frozenset({"length", "figure", "bracket", "count"})`. The stored reason for one such problem after the retry is therefore `count 97 properties in headline not in the item's text after one retry`.
