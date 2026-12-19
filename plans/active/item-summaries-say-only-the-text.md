# Item summaries say only what the item's own text says, and we can measure it

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

Every agenda item on docket.pub carries a headline and a "why it matters" line written by a language model. On 2026-12-18 the operator had those lines graded for ten Birmingham City Council meetings against the city's agenda PDFs and official minutes (`docs/research/2026-12-18-summary-comparison/`). About a fifth to a quarter of the items carried detail the source does not hold ("abandoned", "sole-source", a household count), some wrote a first reading or a grant application as a thing done, some called a ceiling or a running total new spending, some stated a total the model had added up wrongly, and a few were visibly cut off in mid-phrase. The model was shown only the item's title and description, and the prompt's own examples of good output contained invented specifics of exactly the kinds that turned up.

After this plan, an item's headline and "why it matters" say only what the item's own title and description say, and the operator can measure whether that is so. Seven things change. The two Stage 2 prompts lose every example with an invented specific and gain rules that leave out what the text does not give, keep the stage the text states, and name what an amount is; the Stage 1 prompt stops guessing how a purchase was made. An item whose only text is its title gets a plain restatement as its headline and no "why it matters". A headline or "why it matters" that is too long is sent back to the model once and is never cut. Code checks every dollar figure in the two lines against the item's text and sends a failure back once; a second failure shows the city's own title in place of a headline. The batch path chooses the upcoming or completed voice by the meeting's date, as the daily worker already does. A CivicClerk item's description is stored whole and no longer cut at 300 characters. A checked-in golden set of the cases the research names, and a command the operator runs with `--limit`, write the old and the new output side by side with a count per kind of fault.

How someone sees it working. In this repository, `./tools/verify` runs new tests that fail on `origin/main` today and pass after: the two prompts hold none of "Sole-source:", "abandoned house", "use-of-force claim", "~3,400 households", "summer 2027"; a title-only item validates with a headline and no "why it matters" and its card renders; an over-length headline produces a second model call and never a shortened string; a headline carrying a dollar figure the item's text lacks is retried once and then replaced by the city's title; the batch request for an upcoming meeting carries the upcoming prompt; a 500-character CivicClerk description comes back 500 characters long. `venv/bin/python scripts/golden_summaries.py check` prints the size of the golden set. After the operator's steps, which are not this plan's sessions' (Validation and Acceptance, The operator's steps), the cards of the ten Birmingham meetings of 2026-09-01 to 2026-12-15 no longer show the named faults.

One consequence the operator should know before reprocessing anything. Birmingham's adapter stores an item's whole agenda caption in `title` and leaves `description` empty (decision `0017`), so under the title-only rule nearly every Birmingham card will show a restated headline and no "why it matters" line. That is what the goal asks for and what the research recommends until an item has real body text; the golden comparison shows it side by side before any production row changes.

## Progress

- [ ] M1: both Stage 2 prompts in `src/docket/ai/rewrite.py` hold placeholder examples and the only-what-the-text-says rules, the Stage 1 prompt in `src/docket/ai/extraction.py` returns procurement_method "unknown" unless the text states the method, and an item whose only text is its title is stored with a headline and no why_it_matters, which `ItemRewrite` and the card accept; the new unit tests pass and `./tools/verify` passes.
- [ ] M2: an over-length headline or why_it_matters is rejected and Stage 2 is asked once more with the failure stated, on the worker path and the batch-ingest path through one shared function; nothing is cut; a second failure stores no headline and no why_it_matters with the reason in `score_overrides`; `_truncate_overlong_strings` is gone; `./tools/verify` passes.
- [ ] M3: every rewrite's dollar figures are checked in code against the item's title and description by `src/docket/ai/rewrite_guard.py`, a figure the text does not hold is one more reason for the single retry, and a second failure stores the title-only fallback with the reason; `./tools/verify` passes.
- [ ] M4: the batch path chooses the Stage 2 voice by meeting date as the worker does and stores the voice and version of the prompt it sent, `src/docket/ai/batches.py` reads its API key through `docket.config`, and the CivicClerk adapter returns an item's description whole, which `docs/specs/civicclerk-ingest.md` says; `./tools/verify` passes.
- [ ] M5: the golden set `tests/fixtures/golden_summaries/cases.json` holds the cases the two research documents name, and `scripts/golden_summaries.py` checks it, captures each case's item from a database, and with `--limit` writes old and new output side by side with a count per failure type, proved on stubbed model calls; `./tools/verify` passes.
- [ ] M6: the close: the three prompt versions each rise by one, `docs/specs/item-summaries.md` states the item pipeline's behaviour and is listed in `docs/specs/index.md`, `docs/birmingham/04-ai-summaries.md` agrees with it, the durable decisions are graduated to `docs/decisions/`, and `docs/DEBT.md` holds the operator's steps and the rows this plan answers; `./tools/verify` passes.

## Surprises & Discoveries

As authored on 2026-12-18, nothing has been executed, so no milestone has surprised anyone yet. Three things the author found while reading are recorded here because they shaped the plan.

- Observation: the existing dollar reader cannot serve as the guard, because a figure it does not read would pass unseen.
  Evidence: run by the author in this worktree on 2026-12-18, `docket.analysis.structured_facts.extract_dollar_amounts` returned `[]` for `"$1.15M"`, for `"$20k"` and for `"costs $1.2 billion"`, and `[1300000.0]` for `"East Side Park gets $1.3M boost"`. The research names "City funds violence intervention program $1.15M" as a faulty headline; that reader sees no figure in it.
- Observation: the worktree has no `.env` and so no database of real rows; the golden set's item texts cannot be read by the author or by a milestone session.
  Evidence: `ls -a` at the worktree root on 2026-12-18 lists `.env.example` and no `.env`. The research documents quote the site's faulty lines but not the agenda captions they were written from.
- Observation: the database already refuses a headline longer than 80 characters, so the city's title cannot be stored in `headline` as a fallback without cutting it.
  Evidence: `src/docket/migrations/020_raise_headline_caps.py` adds `chk_headline_length CHECK (headline IS NULL OR length(headline) <= 80)` and `chk_why_it_matters_length` at 280.

## Decision Log

- Decision: an item is "title-only" when its description and its raw text are both empty after stripping white space, and for such an item code removes `why_it_matters` whatever the model returned; the prompt and the user message also say so.
  Rationale: the goal's second point needs a rule a test can state. Deciding it in code makes the result certain; telling the model as well makes its headline a restatement. The only title-only items that reach Stage 2 are those the title fallback of decision `0017` lets through (a title of 60 characters or more), so this is nearly every Birmingham item; the Purpose says so.
  Date/Author: 2026-12-18, plan author (Claude, `cycle-plan`).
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

## Outcomes & Retrospective

As authored on 2026-12-18, nothing has been executed and there is no outcome to report. The closing milestone (M6) records what the six milestones delivered against the Purpose; the retrospective itself and the move to `plans/completed/` belong to the retro stage that runs after the last milestone, not to any milestone here.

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

A substantive row with `headline` set and `why_it_matters` NULL (title-only items, and items where the model returns null). The card shell and the item page test the field before printing it. `MEETING_ITEM_ROWS_SQL` in `src/docket/ai/worker.py`, which builds the meeting summary's input, joins the two with `COALESCE(' — ' || NULLIF(why_it_matters, ''), '')` and so sends the headline alone. The search-card stage, `src/docket/ai/transcripts/cards.py`, prints `site summary: none` for such an item. `src/docket/services/query.py` selects the column and passes it through `src/docket/models/agenda.py`, which holds it as an optional string.

A substantive row with `headline` NULL and `why_it_matters` NULL but both scores set (the fallback). Rows with a NULL headline and status `completed` already exist: Stage 2's own procedural verdict writes them, and so does the admin's "accept Stage 2" action in `src/docket/services/conflict_resolution.py`. The card and the item page print the title. `src/docket/services/briefing.py` uses `COALESCE(ai.headline, ai.title)` for its labels, and its dollar check `passes_dollar_check` (not changed by this plan) then relies on the title and description alone. `MEETING_ITEM_ROWS_SQL` selects rows `WHERE headline IS NOT NULL OR (summary IS NOT NULL AND ...)`, so a fallback row is left out of the meeting summary's input; that is the conservative outcome for an item whose text failed a check, and the meeting summary is outside this plan. The search vector trigger uses `coalesce(NEW.headline, '')`.

`score_overrides` gains the key `text_fallback`. Its readers (`src/docket/ai/calibration.py`, `src/docket/services/calibration.py`, `src/docket/ai/badges_process.py`, `src/docket/services/conflict_resolution.py`, `src/docket/web/admin.py`) each read named keys with `->` or `->>`; none lists the keys.

`ai_rewrite_version` 5 and 101, `ai_extraction_version` 2 (M6). Every template and view compares the rewrite version with a floor of 3 (`smart_brevity_card.html`, migration 026's materialized view); the calibration report groups by the version and so starts a new group; `claim_items_v3_sql` compares both columns with `<` against the current constants and claims only `pending` rows, so raising the constants reprocesses nothing by itself.

`ai_rewrite_voice` `upcoming` written by the batch path (M4). Its readers are the card shell and the item page, which show model text for an upcoming meeting only when the stored voice is `upcoming`, and the worker task `recast_post_meeting_ai` in `src/docket/worker/tasks.py`, which the morning after a meeting sets rows whose stored voice is `upcoming` and whose status is `completed` back to `pending`. Each does for a batch-written row what it does today for a worker-written one.

### The words the old rules are stated with

The author searched for them on 2026-12-18 with `git grep -n -i` over everything but `docs/superpowers/`, `plans/completed/` and `docs/research/`. Each hit is an edit or a leave-alone.

The 300-character cut: `src/docket/adapters/civicclerk.py` lines 507 and 524 (edit, M4); `docs/specs/civicclerk-ingest.md` line 83, "and cut at 300 characters" (edit, M4); `README.md` line 337, the comment "Extended description (up to 300 chars)" (edit, M4); `tests/unit/test_civicclerk.py` `test_long_description_truncated` and the last block of the description test near line 996 (restate, M4). `src/docket/services/briefing.py` lines 742 and 746 and `tests/web/test_city_briefing_a11y.py` speak of a 300-character meta description on the city page, another rule; leave alone.

The cut of an over-length string: `_truncate_overlong_strings` in `src/docket/ai/extraction.py` (delete, M2), its two call sites in `rewrite.py` and `batch_ingest.py` and the comments and error texts beside them that say "truncation" (edit, M2), the module docstring of `batch_ingest.py` ("overlong headlines ... follow the same coerce-then-retry pattern"; edit, M2), and the three tests named above (restate, M2).

"completed-voice" appears in comments of `rewrite.py`, `worker.py`, `client.py`, `_card_shell.html`, `tasks.py` and three test files describing the voice rule itself, which stays true; leave alone. The docstring of `iterate_pending_items` lists the attributes a batch item carries; edit in M4 to add `meeting_date`.

### The research and what it names

`docs/research/2026-12-18-summary-comparison/README.md` describes three files. `birmingham-summary-comparison.md` gives the verdict tables and named examples for five meetings graded against agenda PDFs (2026-11-17, 2026-11-24, 2026-12-01, 2026-12-08, 2026-12-15; 388 items) and five graded against official minutes (2026-09-01, 2026-09-08, 2026-09-15, 2026-09-22, 2026-09-29; 325 items). `summarization-methods.md` compares the pipeline with published civic projects and recommends, among other things, placeholder examples, a rule that a cost or count absent from the source is left out, rejection in place of truncation, a strict figure check in code, a golden set, and the batch-path fix. The per-item grading behind the tables is not in the repository. The golden set in this plan therefore holds only the cases the comparison document quotes; Interfaces and Dependencies lists all twenty-four.

### Debt rows this plan accounts for

Found by searching `docs/DEBT.md` for the path and the bare name of every file the Plan of Work edits, on 2026-12-18.

`D9` (no present-tense spec for the AI pipeline; trigger "The first plan touching each area reflects its behaviour into `docs/specs/`"): tripped. M6 writes `docs/specs/item-summaries.md` for the item pipeline and edits the row to say so; the meeting summary stays without a spec and the row keeps it.

`D49` (trigger "The next change to the rewrite tool schema pins both scores to whole numbers"; its Where column lists `rewrite_schema.py` and `rewrite.py`): tripped by M1's and M2's edits to `ItemRewrite`, although `STAGE2_TOOL` itself is not edited. Re-deferred: pinning the scores changes what the model may return for a field the goal does not touch, and the calibration readers already round. M6 adds a dated sentence to the row saying that this plan changed `ItemRewrite`'s validator and added a field set by code, changed no score field, and re-deferred the pin.

`D34` (four modules read `os.environ` directly; original trigger "Next plan touching each module routes the read through config"): tripped for `src/docket/ai/batches.py`. Paid for that module in M4 (`submit_batch` reads `docket.config.ANTHROPIC_API_KEY`); M6 removes `batches.py` from the row and leaves the other three modules, which this plan does not touch.

`D92` (the domain layers open their own transactions; "until then a plan that adds such a statement names this row"): named. This plan adds no transaction block under `src/docket/ai/`: M4 adds one column to two existing SELECTs (`iterate_pending_items`, `_load_item_view`) and one column to the SELECT at the top of `ingest_batch`, and the fallback reason travels in the existing Phase C UPDATE. The golden capture's one SELECT is in a service module. M6 adds nothing to the row unless a session had to add a block, in which case it says where.

Not tripped, with the words of the trigger that say so. `D8` (`pipeline.py`, `batch_ingest.py`: "Next change to badge policy"): no badge policy changes. `D25` (`pipeline.py`: "Any change to the badge status contract"): none. `D47` (`pipeline.py` as the writer of `ai_generated_at`: "Public launch preparation, or the first reader-facing use of the timestamp"): neither. `D52`, `D87` and `D219` print for the bare name `pipeline.py` but name `src/docket/ai/transcripts/pipeline.py`, which this plan does not edit. `D83` (`worker.py`: "The next plan touching `is_cancelled_title`"): `worker.py` is read, not edited. `D179`, `D183`, `D186` (`civicclerk.py`, `civicclerk-ingest.md`): their triggers are the operator asking for item pages before 2024-06-25, a stored Mobile agenda found to differ from the city's, and how meetings before a city's floor are shown; storing a description whole touches none. `D178` and `D189` name `civicclerk-ingest.md` for the operator's steps of another plan and for missing Mobile minutes. `D70` (decision and debt numbers allocated by hand) binds M6: see Identifiers. `D12` (Birmingham consent items skipped as `no_agenda_text`) is excluded by the goal. `D37` (the unit tier deletes rows; "The next touch of `tests/unit/test_ai_worker_claim.py`"): that file is not touched. The nine rows that print for `README.md` each name another README (under `content/how-it-works/`, the transcriber's) or a trigger with no words about the root README's dataclass listing.

### Work in flight

`plans/active/` held no other plan on 2026-12-18 and `gh pr list --state open` printed `[]`. No open work touches these files.

### Identifiers

A decision number or a debt row id is not spent here. M6 takes, for each new decision file and each new debt row, the lowest number above every one in `docs/decisions/` and `docs/DEBT.md` on its own branch and on `origin/main` as last fetched (`git ls-tree --name-only origin/main docs/decisions/`), and says in its Progress note that open pull requests were not read, since a milestone session has no network; the retro stage and the operator read them (`D70`). On 2026-12-18 the highest decision on `origin/main` was `0145` and the highest debt row `D228`; both figures will be stale by M6 and are given only so a reader can see the rule applied.

## Plan of Work

### M1. The prompts, and the item whose only text is its title

Create `src/docket/ai/rewrite_guard.py`, a pure module (standard library only, no database, no network) with one function for now, `is_title_only(item) -> bool`: true when `(getattr(item, 'description', None) or '').strip()` and `(getattr(item, 'raw_text', None) or '').strip()` are both empty.

In `src/docket/ai/rewrite.py`, rewrite `SYSTEM_PROMPT` and `SYSTEM_PROMPT_UPCOMING`. Keep each prompt's structure (what the model receives, the procedural and substantive split, the five numbered tasks, the banned words, the confidence rule, and in the upcoming prompt the VOICE block with its list of banned past-tense verbs, which `tests/unit/test_voice_selection.py` checks). Replace every example, good and bad, in the headline lists, the why-it-matters lists, the parenthetical about a second sentence, and the "DO NOT MARK PROCEDURAL" paragraph, with the placeholder examples given in Interfaces and Dependencies, so that neither prompt contains a dollar sign followed by a digit or any of the invented names. Add the rule block given there, word for word, to both prompts after the numbered tasks. Change `build_user_message` so that for a title-only item the description line reads `Description: (none; the title is this item's only text)`; for every other item the message is byte for byte what it is today, which keeps their cache keys.

In `src/docket/ai/rewrite_schema.py`, change the substantive branch of `procedural_consistency`: `why_it_matters` may be `None`; when it is not `None` it must be non-empty after stripping. Everything else in the validator stands. In `rewrite.py` add `apply_title_only(rewrite, item) -> ItemRewrite`, which returns `rewrite.model_copy(update={"why_it_matters": None})` when `is_title_only(item)` and `rewrite.is_substantive`, and the rewrite unchanged otherwise; call it in `rewrite_item` on the validated result on both the cache-hit and the cache-miss path, and in `_ingest_stage2_message` of `src/docket/ai/batch_ingest.py` on the result of `_validate_stage2_payload` before `finalize_from_rewrite`. The retry feedback text in `_retry_with_assertion_feedback` stops saying that `why_it_matters` is required, if it does (today it names only the scores and the headline).

In `src/docket/ai/extraction.py`, replace the two lines of `SYSTEM_PROMPT` that begin "For procurement_method, choose the most specific applicable value" with the paragraph given in Interfaces and Dependencies. `STAGE1_TOOL` and `StructuredFacts` are not changed.

Tests, written first and seen to fail: in `tests/unit/test_rewrite.py` (or a new `tests/unit/test_rewrite_prompts.py`), for each of the two Stage 2 prompts, that it contains none of the five strings and none of "Acme", "Flock", "Hidden Lake", "123 Main", "Highway 280", "3,400", that `re.search(r"\$\s?\d", prompt)` finds nothing, and that its lower-cased text contains each of the phrases "leave it out", "first reading", "public hearing", "apply for", "ceiling", "cumulative", "requested", "only text" and "placeholders"; in `tests/unit/test_extraction.py`, that the Stage 1 prompt contains "unless the item's text states" and no longer contains "choose the most specific applicable value"; in `tests/unit/test_rewrite_schema.py`, that a substantive `ItemRewrite` with `why_it_matters=None` validates and one with `"   "` is still refused (the existing `test_why_it_matters_whitespace_rejected` stands); in `tests/unit/test_rewrite.py`, that `rewrite_item` on an item with `description=None` returns a rewrite whose `why_it_matters` is `None` although the stubbed model returned one, that the user message for that item holds the title-only line, and that the user message for an item with a description is unchanged; in `tests/unit/test_batch_ingest.py`, the same result through `_ingest_stage2_message`; in `tests/unit/test_card_shell.py`, that an item with a headline and no `why_it_matters` renders no `<p class="why">`, and that an item with no headline and a 200-character title renders the whole title inside the card link.

### M2. Too long is sent back once, never cut

In `src/docket/ai/rewrite_schema.py` add the field `text_fallback: str | None = None` to `ItemRewrite`, documented as set by code and never by the model, and extend the validator: when `text_fallback` is set the item must be substantive, `headline` and `why_it_matters` must both be `None`, and both scores must be present; when it is not set the rules are M1's. Remove `max_length=1500` from `significance_rationale` and `consent_placement_rationale` (Decision Log), so that headline and `why_it_matters` are the only strings with a cap.

In `src/docket/ai/rewrite.py` add the shared function `settle_rewrite` with the signature in Interfaces and Dependencies, and make it the only place that turns a Stage 2 tool answer into an `ItemRewrite`. Its steps: remove any `text_fallback` key from the payload; coerce unknown enums as today; validate. A validation error that holds anything other than `string_too_long` on `headline` or `why_it_matters` and validator assertions raises `AIPermanentRowError` at once, as a schema mismatch does today. Otherwise collect the problems as sentences (for length: which field, how long it is, the cap, and that it will not be cut). With no problems, apply the title-only rule (M1's `apply_title_only`) and return. With problems and `retry` true, make one more model call through `_retry_with_feedback` (the renamed and generalised `_retry_with_assertion_feedback`: same call shape, same usage emission, the feedback text given in Interfaces and Dependencies appended after any `extra_instruction`), and examine the new answer the same way. If problems remain, or `retry` is false: when a problem other than length remains, raise `AIPermanentRowError`; when only length remains, validate the last payload again with `headline` and `why_it_matters` set to `None` and `text_fallback` set to the reason sentence, log it at warning level with the item id, and return that (if this validation fails, raise `AIPermanentRowError`).

`rewrite_item` calls `settle_rewrite` on a fresh answer and caches the payload of the answer that was accepted, and caches nothing when the result carries `text_fallback`. On a cache hit it calls `settle_rewrite(..., retry=False)` on the cached payload and treats an exception or a `text_fallback` result as a miss. In `src/docket/ai/batch_ingest.py`, `_validate_stage2_payload(payload, item_id, *, retry_ctx)` takes `retry_ctx` as a required keyword and delegates to `settle_rewrite` with `retry=True`; the separate `apply_title_only` call M1 put in `_ingest_stage2_message` is removed, since `settle_rewrite` now applies it. Delete `_truncate_overlong_strings` from `src/docket/ai/extraction.py` and its imports. Correct the comments, docstrings and error texts listed in Context that speak of truncation.

In `src/docket/ai/pipeline.py`, `finalize_from_rewrite` adds `"text_fallback": rewrite.text_fallback` to the `score_overrides` JSON only when it is set.

Tests, written first and seen to fail: the three tests that pin the cut are restated to assert that an over-length headline produces exactly two calls to the stubbed client, that the second call's user message holds the length sentence, and that the stored headline is the second answer's, whole; that two over-length answers produce a rewrite with `headline is None`, `why_it_matters is None`, both scores, and a `text_fallback` naming the length, with nothing written to the cache; that an over-length `why_it_matters` behaves the same; that no returned string is a prefix of the over-length one; the same two cases through `_validate_stage2_payload` with a `retry_ctx`; that a second answer with null scores still raises `AIPermanentRowError`; in `tests/unit/test_rewrite_schema.py`, the `text_fallback` rules and that a 2,000-character rationale validates; and one integration test (beside the Phase C tests in `tests/integration/test_pipeline_e2e.py`) that a fallback rewrite stores `headline` NULL, `why_it_matters` NULL, both scores, status `completed`, and `score_overrides->>'text_fallback'` not NULL. Existing tests that name `_retry_with_assertion_feedback` or `_is_assertion_only_error`, or call `_validate_stage2_payload` without a `retry_ctx`, are restated against the new names with a context built from their file's own item and facts helpers.

### M3. The dollar check

Add to `src/docket/ai/rewrite_guard.py` the reader and the check specified in Interfaces and Dependencies: `Figure`, `dollar_figures(text)`, `unsupported_figures(written, title, description)`. In `settle_rewrite`, after an answer validates and is substantive, run `unsupported_figures` on the headline and on `why_it_matters` separately against `item.title` and `item.description`; each unsupported figure is a problem sentence naming the field, the figure as written, and the figures the text gives (or that it gives none). The retry and fallback rules are M2's: one retry in all, and a second answer whose only remaining problems are length or unsupported figures takes the fallback with a reason naming them. A cached payload that now fails the check is a miss, by M2's rule.

Tests, written first and seen to fail: in a new `tests/unit/test_rewrite_guard.py`, every worked example of Artifacts and Notes, Expected readings, as a parametrised case, including the two that tell this rule from the others (the briefing's tolerance and the existing reader); in `tests/unit/test_rewrite.py`, that a headline with a figure the item's text lacks produces two client calls with the figure named in the second message, that a supported second answer is stored whole, that a second unsupported answer gives the fallback with `text_fallback` naming the figure, that a figure in `why_it_matters` alone is caught, and that an item whose text gives the figure passes on the first call; the first two through the batch path. The existing fixtures need care: `VALID_SUBSTANTIVE_RESPONSE` in `tests/unit/test_rewrite.py` has the headline "Council awards $4.2M HVAC contract to Acme" over an item whose title and description hold no figure, so `make_item`'s title gains "$4,200,000"; `tests/integration/test_pipeline_e2e.py` uses "Council awards $75K janitorial contract" and its item text must hold $75,000 wherever the real `rewrite_item` runs under a stubbed client. Find the rest with `git grep -n 'headline.*\$[0-9]' -- tests/unit tests/integration`; a test that stubs `rewrite_item` itself or builds an `ItemRewrite` directly does not pass through the guard and needs no change.

### M4. The batch path's voice, and CivicClerk descriptions whole

In `src/docket/ai/rewrite.py`, `select_item_voice(item)` compares `item.meeting_date` with `getattr(item, 'voice_as_of', None)` when that is a date, and with today's Chicago date otherwise; the docstring says the attribute is set by the batch path to the day the batch was submitted. In `src/docket/ai/backfill_driver.py`, `iterate_pending_items` adds `m.meeting_date` to its SELECT and to each item it yields. In `src/docket/ai/batches.py`, `build_stage2_request` takes its system prompt from `select_item_voice(item)`; the unused import of the completed prompt goes; `submit_batch` builds its client with `docket.config.ANTHROPIC_API_KEY` and raises `RuntimeError("ANTHROPIC_API_KEY is not set")` when it is `None`, and the module no longer imports `os`. In `src/docket/ai/batch_ingest.py`, `ingest_batch` also selects `submitted_at` from `ai_batches` (a `TIMESTAMPTZ`), converts it to a Chicago date, and passes it down to `_load_item_view(item_id, voice_as_of)`, which adds `m.meeting_date` to its SELECT and sets both `meeting_date` and `voice_as_of` on the item view. The retry inside `settle_rewrite` and the stored voice and version in `finalize_from_rewrite` both go through `select_item_voice(item)` and so follow the same date with no further change.

In `src/docket/adapters/civicclerk.py`, the description is no longer cut: `description=desc or None`, and the name `truncated_desc` goes. Edit `docs/specs/civicclerk-ingest.md` line 83 to end "...when the name had a "(submitted by ...)", stored whole", and add to its Known limits one sentence: an item stored before this change keeps its description as cut at 300 characters, because a stored agenda is not fetched again. Edit the comment at `README.md` line 337 to "Extended description, as the city gives it".

Tests, written first and seen to fail: in `tests/unit/test_voice_selection.py`, that an item with a meeting date after `voice_as_of` gets the upcoming prompt, voice and version even when the meeting date is before today, and the reverse; in `tests/unit/test_batches.py`, that `build_stage2_request` for an item whose meeting is tomorrow carries `SYSTEM_PROMPT_UPCOMING` and for one with a past date or no date carries `SYSTEM_PROMPT`, and that `submit_batch` raises the `RuntimeError` when the config value is `None` (the five tests that patch `os.environ` with a test key patch `docket.config.ANTHROPIC_API_KEY` in its place); in `tests/unit/test_backfill_driver.py`, that a yielded item carries its `meeting_date`; in `tests/unit/test_batch_ingest.py`, that `_load_item_view` returns `meeting_date` and `voice_as_of`, and one test through `_ingest_stage2_message` that a batch submitted the day before a meeting and ingested the day after stores `ai_rewrite_voice = 'upcoming'` and the upcoming version; in `tests/unit/test_civicclerk.py`, `test_long_description_truncated` becomes a test that a 500-character description comes back 500 characters long, and the last block of the description test asserts the whole joined text of 290 characters, a space and "Submitted by Jane Roe, Clerk.".

### M5. The golden set and its command

Create `tests/fixtures/golden_summaries/cases.json` with the twenty-four cases of Interfaces and Dependencies, each with an empty `items` list, and a `README.md` beside it saying where the cases come from, that `items` is filled by the operator's capture and then never edited by hand, and what was left out and why. Create `src/docket/services/golden_summaries.py` with the functions specified in Interfaces and Dependencies (loading and validating the file, the capture read, the per-item checks, running one item through Stage 1 and Stage 2 without the cache, the tally, the report), and `scripts/golden_summaries.py`, a thin `argparse` front with three subcommands, `check`, `capture` and `compare`, in the manner of `scripts/golden_search.py` and `scripts/rematch_near_cue_votes.py`.

Give `extract_facts_for_item` and `rewrite_item` a keyword `use_cache: bool = True`; with `False` neither `cache_get` nor `cache_put` is called, so the comparison needs no database and never returns an answer written under an older prompt.

Tests, in `tests/unit/test_golden_summaries.py` (no database) and `tests/services/test_golden_summaries.py` (the capture read, on rows the test seeds and removes): the checked-in file passes `load_cases` and holds twenty-four cases with unique ids and failure types from the fixed list; every case's quoted fragment, taken from the comparison document and repeated in the case's `quoted` field, fails that case's own check (so a check that could not detect the documented fault fails the test); a file with a missing field, an unknown failure type or a duplicate id is refused with a message naming the case; capture finds an item by date and fragments, respects `take`, never gives one item to two cases, leaves a case with no match empty and reports it, and refuses a file that already holds items unless told to recapture; compare, with the model client stubbed and `cache_get` in both stage modules patched to raise if called, writes a report whose counts are exactly those of the stubbed answers, records a fallback and a model error without stopping, stops at `--limit`, and refuses to run with no `--limit`, no `--out`, or no captured item. The stubbed cases use invented item text that lives in the test, not in the checked-in set.

### M6. The close

Raise `ITEM_REWRITE_PROMPT_VERSION` from 4 to 5 and `ITEM_REWRITE_PROMPT_UPCOMING_VERSION` from 100 to 101 in `src/docket/ai/rewrite.py`, and `EXTRACTION_PROMPT_VERSION` from 1 to 2 in `src/docket/ai/extraction.py`, each once; no test pins the numbers (the author searched), and every reader uses a floor.

Write `docs/specs/item-summaries.md`, present tense: what the item model is shown; the rules both voices carry and that their examples are placeholders; the title-only rule; that a line is never cut, the one retry, the fallback and what a reader then sees; the dollar check, exactly what it reads and what it does not judge; how the voice is chosen on each path and what the batch path stores; the three versions; where a fallback is recorded and the query that counts them; the golden set, its file shape, its three commands with their refusals and exit codes, what the counts mean and that they are heuristics beside a report meant to be read; the operator's reprocessing order; and what is not built (outcomes from minutes, counting and summing in code, amount roles in the schema, checks on counts, dates and names, the batch path's missing city name and badge list). Add its row to `docs/specs/index.md` and remove "AI pipeline" from that file's closing sentence about areas without a spec only as far as the item pipeline goes. Bring `docs/birmingham/04-ai-summaries.md` into agreement in the fewest words: the Stage 2 paragraph's "A non-substantive answer must have every field empty" stays, and a sentence each says that a title-only item has no "why it matters", that a line is retried and never cut, that a dollar figure is checked against the item's text, with a link to the spec.

Graduate to `docs/decisions/`, in the format of `docs/decisions/DECISION_FORMAT.md` and numbered by the rule in Identifiers: the title-only rule; never cut, one retry, then the city's title; the strict dollar check and that it does not judge an amount's role; the batch path's voice by submit date; and the golden set as the old-against-new comparison of decision `0028` for item summaries. A session that settled something else durable adds it.

In `docs/DEBT.md`: add the row of the operator's steps, in the order of Validation and Acceptance, with the trigger "the pull request merges" (capture and compare come before the merge and the row says so); add a row for the batch path sending `City: Unknown` and no badge list at submit; add a row for CivicClerk items stored before M4 with a description cut at 300 characters; edit `D9`, `D34` and `D49` as Context says. Update this plan's Outcomes with what was delivered against the Purpose. Do not move the plan and do not write the retrospective.

## Concrete Steps

Every command is run from the worktree root, `.claude/worktrees/item-summaries-say-only-the-text` under the main checkout, with that worktree's `venv/`.

A milestone session starts and ends with the check command and records the last three lines of each run in its Progress note:

    ./tools/verify

Expected on success, not yet observed for any milestone: a line `verify: <N>s of the 360 s budget (AGENTS.md Commands).` followed by `verify: all 6 checks passed in <N>s.`

To run chosen test files by hand on a database of their own, keeping the whole output (replace `m1` with the milestone and the paths with the files in hand):

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_rewrite.py tests/unit/test_rewrite_schema.py -q -p no:cacheprovider -rfE > /tmp/item-summaries-m1.txt 2>&1; rc=$?; tools/test-db --drop --suffix m1; echo "exit $rc"; tail -3 /tmp/item-summaries-m1.txt

The author ran this form in this worktree on 2026-12-18 over the nine existing files the plan touches (`tests/unit/test_rewrite.py`, `test_rewrite_schema.py`, `test_extraction.py`, `test_batches.py`, `test_batch_ingest.py`, `test_backfill_driver.py`, `test_voice_selection.py`, `test_civicclerk.py`, `test_card_shell.py`); it printed `exit 0` and `182 passed, 1 warning in 2.47s`, and a `--collect-only` run counted 22, 11, 15, 20, 17, 14, 12, 66 and 5 tests in them. Those are the baselines; each new or parametrised test adds one per case.

The searches the acceptance clauses use, with what the author observed on 2026-12-18 before any work:

    git grep -n -e 'Sole-source:' -e 'abandoned house' -e 'use-of-force claim' -e '3,400 households' -e 'summer 2027' -- src/docket/ai/rewrite.py

printed eleven lines (126, 127, 144, 145, 155, 157, 160, 260, 261, 280, 283);

    git grep -c "_truncate_overlong_strings" -- src tests

printed `src/docket/ai/batch_ingest.py:2`, `src/docket/ai/extraction.py:1`, `src/docket/ai/rewrite.py:2`, `tests/unit/test_rewrite.py:3`;

    git grep -n 'os.environ' -- src/docket/ai/batches.py

printed line 189; and

    git grep -n '\[:300\]' -- src/docket/adapters/civicclerk.py

printed line 507.

The golden command, from M5 on (expected, not yet observed, since the script does not exist):

    venv/bin/python scripts/golden_summaries.py check

    golden summaries: 24 cases, 0 with captured items, 0 items

Each milestone commits as it goes; every commit changes this plan file (decision `0037`), a Progress entry's text is never reworded, and git hooks are never bypassed.

## Validation and Acceptance

### What each milestone's acceptance is

M1. `./tools/verify` ends `verify: all 6 checks passed`. The first search of Concrete Steps prints nothing. The new tests named in the Plan of Work were seen to fail before the change and pass after, with the by-hand line's output recorded. `git diff origin/main -- src/docket/ai/rewrite.py` shows no change to `STAGE2_TOOL`.

M2. `./tools/verify` passes. The second search prints nothing. The restated and new tests pass, and the session records the by-hand output for `tests/unit/test_rewrite.py`, `tests/unit/test_batch_ingest.py`, `tests/unit/test_rewrite_schema.py` and the integration test.

M3. `./tools/verify` passes. `tests/unit/test_rewrite_guard.py` passes with one test per row of Expected readings, and the session records its count.

M4. `./tools/verify` passes. The third and fourth searches print nothing. `git grep -n "cut at 300" -- docs/specs/civicclerk-ingest.md` prints nothing.

M5. `./tools/verify` passes. `venv/bin/python scripts/golden_summaries.py check` prints the line of Concrete Steps and exits 0. `venv/bin/python scripts/golden_summaries.py compare --out /tmp/x.md` (no `--limit`) exits 2 with a message naming `--limit`, and with `--limit 5` exits 2 saying no case has a captured item. The tests with a stubbed model pass.

M6. `./tools/verify` passes. `git grep -n -E "PROMPT(_UPCOMING)?_VERSION = " -- src/docket/ai/rewrite.py src/docket/ai/extraction.py` prints the three constants as 5, 101 and 2. `docs/specs/index.md` has a row for `item-summaries.md`. `docs/DEBT.md` holds a row whose trigger is that the pull request merges and which lists the operator's steps below in order. The Decision Log names the decision files written.

### The operator's steps

None of these is a session's, and no Progress entry depends on one. They need a real `ANTHROPIC_API_KEY`, the production database, or a deploy.

1. Before anything is reprocessed, capture the golden items read-only from production, from a checkout of this branch with `DATABASE_URL` set to the public URL: `venv/bin/python scripts/golden_summaries.py capture --city birmingham`. Read the lines it prints for cases not found and for old text that passes its own check, and commit `tests/fixtures/golden_summaries/cases.json`. Capture must come first because reprocessing replaces the old lines it records.
2. Run the comparison of decision `0028` with a real key: `venv/bin/python scripts/golden_summaries.py compare --limit 60 --out <file>`, read the report, and record its count table in the pull request or in `docs/specs/item-summaries.md`. A second run with `--as-upcoming` exercises the forward voice. The run makes about two model calls per item and is not seen by the worker's daily budget gate.
3. Run the live smoke test decision `0027` asks for: `venv/bin/python -m pytest -m live tests/live/test_pipeline_live.py`.
4. Read how many items of the ten meetings are title-only, with the first query of Artifacts and Notes. The design assumes nearly all; if the operator does not want those cards to lose their "why it matters" line, that is a decision to make before step 6, not after.
5. Merge the pull request and deploy the worker and the web service from a clean `main`.
6. Reprocess the ten Birmingham meetings of 2026-09-01 to 2026-12-15: one UPDATE with a WHERE clause that sets `processing_status = 'pending'` on those meetings' `completed` items (the statement is in Artifacts and Notes), then `python -m docket.ai.cli --items --limit <N>` or the daily `ai_items` task, which claims 200 a day, newest meeting first. A row keeps its old text on the page until it is rewritten.
7. Look at the cards of those meetings for the named faults, and count fallbacks with the third query of Artifacts and Notes.
8. Later date ranges are reprocessed the same way, newest first, at the operator's pace. No archive-wide batch is part of this plan.

## Idempotence and Recovery

Every edit is to code, tests, fixtures or documents, and can be repeated or reverted with git. No migration is added and no stored row changes until the operator's step 6. `./tools/verify` builds and drops its own databases; a second run in the same checkout while one is running is refused with exit 3 and is simply run again later. The by-hand test line drops the database it built even when the tests fail.

A session that ends with the tree dirty leaves the work for a fresh session of the same milestone, which reads the diff against the milestone's text before committing anything. If a milestone will not fit, the session splits its Progress entry in place (completed and remaining), records the split in the Decision Log, and stops.

The golden `capture` only reads the database and refuses to overwrite captured items unless `--recapture` is given; `compare` writes only the report file named by `--out`. The operator's UPDATE in step 6 touches only `processing_status`, and its undo is the same statement with `'completed'` for rows not yet rewritten, though a row left `pending` is simply rewritten by the next run.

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

### The queries the operator runs

The author could reach no database of real rows from this worktree. These are read-only, run by the operator against production before step 6, and their results are recorded in the plan or the pull request; a result that breaks an assumption below is a Surprises entry and a decision, not a silent fix.

How many items of the ten meetings are title-only (the design assumes nearly all, from decision `0017`):

    SELECT count(*) FILTER (WHERE COALESCE(btrim(ai.description), '') = '') AS title_only,
           count(*) AS items
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham'
       AND m.meeting_date BETWEEN '2026-09-01' AND '2026-12-15'
       AND ai.processing_status = 'completed';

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

The reprocessing statement of step 6, one statement with a narrow WHERE (decision `0026`):

    UPDATE agenda_items ai
       SET processing_status = 'pending'::processing_status_enum
      FROM meetings m, municipalities mu
     WHERE m.id = ai.meeting_id AND mu.id = m.municipality_id
       AND mu.slug = 'birmingham'
       AND m.meeting_date BETWEEN '2026-09-01' AND '2026-12-15'
       AND ai.processing_status = 'completed'::processing_status_enum;

As read from the code and not observed on production: such a row keeps its stored versions, which are below the raised constants, so `claim_items_v3_sql` claims it; the card dispatcher tests the stored version before the status and so keeps showing the old text; readers that require status `completed` (parts of the city page) leave the row out until it is rewritten, which is why the CLI run follows the statement at once.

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
      - Write each dollar figure with exactly the value the text gives. An
        abbreviated figure is allowed only when it is exactly the text's value. A
        figure that is not in the title or description is rejected by a check.
      - If the item has no description and the title is its only text, write the
        headline as a plain restatement of the title and set why_it_matters to
        null.
      - If the text gives no consequence you can state without adding to it, set
        why_it_matters to null.
      - A headline over 80 characters or a why_it_matters over 280 is rejected,
        not shortened for you.

The upcoming prompt's VOICE block stays and governs tense; the block above governs content in both.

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

    def is_title_only(item) -> bool                                            # M1

    @dataclass(frozen=True)
    class Figure:                                                              # M3
        text: str        # the figure as written, for example "$1.3M"
        value: Decimal   # 1300000

    def dollar_figures(text: str | None) -> list[Figure]                       # M3
    def unsupported_figures(written: str | None, title: str | None,
                            description: str | None) -> list[Figure]           # M3

The reader's rule. A figure is a dollar sign, optional spaces, a number (a digit, then digits and commas, then an optional decimal point and digits), and an optional scale. The scale is the word million, billion or thousand in any letter case after optional spaces, or the single letter M, B or K in either case written directly after the number and not followed by a letter. Commas at the end of the number are dropped. A number with no decimal point that ends in a comma and exactly two digits has those two digits read as cents, as the stored-amount reader in `src/docket/enrichment/dollars.py` does. The value is the number, commas removed, times 1,000, 1,000,000 or 1,000,000,000 for the scale, as a `Decimal`. Every dollar sign followed by a digit yields a figure; nothing is skipped. `unsupported_figures` returns the figures of `written` whose value equals the value of no figure in `title + " " + description`, compared as `Decimal` with no tolerance. The module imports the standard library only.

The author tried the rule on 2026-12-18 with a scratch script, not committed, whose pattern was the one below with `re.IGNORECASE`, and it gave every reading listed under Expected readings in Artifacts and Notes. The session may use the pattern or another that gives the same readings; the readings are the contract.

    \$\s*(\d[\d,]*(?:\.\d+)?)(?:\s*(million|billion|thousand)\b|([MmBbKk])(?![A-Za-z]))?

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

One line per problem; when the text holds no figure the second sentence is "The text gives no dollar figure." A validator assertion is stated in its own words, with the rule that a substantive item needs both scores and a headline of at least 10 characters.

The fallback reason stored in `text_fallback` and in `score_overrides` is one short sentence naming each remaining problem, for example `headline over 80 characters after one retry` or `dollar figure $1.3M in headline not in the item's text after one retry`, joined by "; " when there are two.

### `src/docket/ai/extraction.py`, `batches.py`, `batch_ingest.py`, `backfill_driver.py`

`extract_facts_for_item(item, *, model=..., use_cache: bool = True)` (M5). `build_stage2_request(item, facts, enabled_policy_badges=None, *, model=...)` keeps its signature and takes the prompt from `select_item_voice(item)` (M4). `_load_item_view(item_id: int, voice_as_of: date | None = None)` (M4). `_validate_stage2_payload(payload, item_id, *, retry_ctx)` with `retry_ctx` required (M2).

### The golden set, `tests/fixtures/golden_summaries/cases.json`

A JSON object with `version` (1), `source` (the comparison document's path) and `cases`. Each case has: `id`; `test` (`agenda` or `minutes`); `dates` (ISO dates of the meetings to search); `find` (fragments that must all occur, ignoring case, in an item's stored headline, `why_it_matters` and title joined by spaces); `take` (how many matching items to capture, in order of meeting date then item id, skipping any item an earlier case took); `failure_type`; `quoted` (the site's faulty line as the document quotes it); `said` (one sentence of what the document says is wrong); `forbid` (phrases, ignoring case, any of which in the headline and `why_it_matters` joined fails the case's check); `require_any` (phrases at least one of which must occur, when the list is not empty); and `items`, empty until capture. A captured item holds `item_id`, `meeting_date`, `city_name`, `title`, `description`, `sponsor`, `dollars_amount` (a string or null), `topic`, `is_consent`, `policy_badge_slugs`, and `old` with `headline`, `why_it_matters`, `ai_rewrite_version`, `ai_rewrite_voice` and `processing_status`.

The failure types are fixed. Five are a case's own: `unsupported_detail`, `stage_misstated`, `wrong_amount` (a total or a count the text does not give or gives differently), `amount_role` (a ceiling, a cumulative total or a requested amount not named as such) and `wrong_party`. Four are computed for every captured item whatever its case: `unsupported_dollar_figure` (the guard's verdict), `over_length` (a headline over 80 or a `why_it_matters` over 280), `truncated` (a headline of 79 or 80 characters, or a `why_it_matters` of 279 or 280 that does not end in a full stop, a question mark, an exclamation mark or a closing quotation mark or bracket; a heuristic that will count a few whole lines that happen to end at the cap) and `why_on_title_only`. `no_headline` counts items with no headline (a fallback, or a blank), and such an item is counted under no case type, since it has no text to check. The counts are aids; the report is written to be read, as decision `0028` asks.

The twenty-four cases. `A` is the five agenda-test dates (2026-11-17, 2026-11-24, 2026-12-01, 2026-12-08, 2026-12-15) and `S` the five minutes-test dates (2026-09-01, 2026-09-08, 2026-09-15, 2026-09-22, 2026-09-29). `take` is 1 unless given. `apply-words` stands for the list `apply`, `application`, `seek`, `request`. Each `quoted` line was checked by the author against the case's own lists and fails as shown.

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

Counting and summing stay the model's and are outside this plan, so the four `wrong_amount` count cases may still fail after the change; the set counts them so the operator can see it. The two total cases are expected to be caught by the dollar check, because a sum the model made is in no text. Whether a stored line holds its case's fragments is not known until capture; a case not found stays empty and is reported.

Named in the documents and left out of the set, with the reason, for the fixture's README: the Trap KTCHXXN licence, the Welcome Mart transfer, the Pratt-Ensley rezoning, the Sept 8 reconsidered resolution and the P Legendary licence (outcomes known only from the minutes); the 47 identical demolition items scored 3 to 7 (scores, not text); the Edwards Lake Road and KultureCity stored figures (the regex-stored amount, not the headline); the missing Woodlawn item and the blank expense items (no summary to grade).

### `src/docket/services/golden_summaries.py` and `scripts/golden_summaries.py`

The service module holds: `load_cases(path) -> dict` (validates the shape and raises `ValueError` naming the case and the field); `check_text(case, headline, why_it_matters, item=None) -> list[str]` (the failure types the text fails: the case's own by its lists, and, when an item is given, the computed ones; the test that every `quoted` line fails its own case calls it with the quoted line as the headline and no item); `capture(cases, city_slug) -> dict` (one SELECT of every item of the city's visible meetings on the cases' dates with its stored summary, matched in Python by the rules above, plus the city's enabled policy badge slugs through `docket.services.badges.get_enabled_policy_slugs`; it opens the module's only transaction and writes nothing); `run_item(item) -> dict` (Stage 1 and Stage 2 through `extract_facts_for_item` and `rewrite_item` with `use_cache=False`, returning the new headline, `why_it_matters`, `text_fallback`, or the error text of an `AIPermanentRowError`); `tally(results) -> dict` and `render_report(cases, results) -> str` (Markdown: the count table, old against new per failure type, then one block per item with the case id, what the document said, the item's title and description, the old lines, the new lines, and the types each fails).

The script: `check [--cases PATH]` prints `golden summaries: <N> cases, <K> with captured items, <M> items` and exits 0, or the validation message and exits 2. `capture --city SLUG [--cases PATH] [--recapture]` reads `DATABASE_URL`, prints `captured <id>: <n> item(s)` or `not found <id>` per case, prints `old text passes its own check: <id> item <item_id>` for a captured item whose stored lines do not fail the case's check (the fragment found another item, or the check is too weak; the operator reads these), writes the file in place, and refuses with exit 2 a file that already holds items unless `--recapture` is given. `compare --limit N --out PATH [--cases PATH] [--case ID] [--as-upcoming]` requires `--limit` and `--out`, then at least one captured item, then `ANTHROPIC_API_KEY`, refusing in that order with exit 2 and a message naming what is missing (so a session with no key still sees the first two refusals), runs at most N items in file order, with `--as-upcoming` gives every item today's date as its meeting date so the forward prompt is used (a forward line such as "if approved" trips a `forbid` list that holds "approved", so that run's stage counts are read with the report beside them), writes the report, prints the count table and the cost of the run computed from the usage the stage modules emit (`docket.ai.pricing`), and exits 0, or 1 when a model call failed for at least one item. It opens no database connection.

## Revision note

2026-12-18, authoring. This plan was written from the operator's goal file and a scope brief prepared for it, folded into the Purpose and Context above. It deliberately leaves out, as the goal or the brief excludes them: outcomes taken from the minutes (adopted, denied, withdrawn, hearing set); counting parcels and summing charges in code, so wrong counts stay a fault the golden set counts and this plan does not fix; amount-role fields in the schema; the meeting summary and its prompt versions; the meeting-page mock-up in `docs/research/`; attachments and any change of model; debt row `D12`; archive-wide batch reprocessing and every production write, which are the operator's; refilling CivicClerk items already stored with a cut description; a code check on counts, dates and names; any change to `services/briefing.passes_dollar_check`; identical items scored differently and the regex-stored dollar figure; the legacy v2 path (`ai/client.py`, `ai/prompts.py` `ITEM_SYSTEM`); the live smoke test, which needs a real key and is listed as the operator's step; and issue #73. The slug is shortened from the goal file's name, which is over the forty-character limit. The author added three things the brief did not state and logged each: the batch path stores the voice by the batch's submit date; `ItemRewrite` allows a missing "why it matters" for any substantive item; and the golden set's item texts are captured by the operator, because they are in no file of the repository.
