# Item summaries

How an agenda item's headline and "why it matters" line are written, what code checks before either is stored, what a reader sees when a line fails its check, and how the result is measured. Present tense. The code is under `src/docket/ai/`; `docs/birmingham/04-ai-summaries.md` gives the whole item pipeline (the no-model checks, the score floors, the badges) and is not repeated here. The meeting summary has no spec. Decisions `0146` to `0151` say why each rule is as it is.

## What the model is shown

Two model calls are made for an item, both to the item model, both as a forced tool call whose answer is validated.

Stage 1 (`extraction.py`, `extract_facts_for_item`) is shown the item's title, description, sponsor, stored dollar amount, topic and consent mark, and returns structured facts (`StructuredFacts`). Its prompt returns `procurement_method` "unknown" unless the item's text states in words how the purchase was made, and `not_applicable` when the item buys nothing; it does not infer the method from the vendor, the amount or the kind of purchase.

Stage 2 (`rewrite.py`, `rewrite_item`) is shown the city's name, the city's enabled policy badge slugs, the same six lines of the item, and Stage 1's facts as JSON, and returns an `ItemRewrite`: whether the item is substantive, a headline of at most 80 characters, a "why it matters" of at most 280, two scores with rationales, suggested badge slugs and a confidence. For an item with no description and no raw text, whatever its title's length, the description line reads `Description: (none; the title is this item's only text)`.

Neither stage is shown the agenda PDF, the minutes, an attachment, or any other item. A substantive answer may have no "why it matters": `ItemRewrite` accepts `None` there and refuses a string of white space.

## The rules both voices carry

Stage 2 has two system prompts, one per voice (below). Both hold the same rule block (`ONLY_TEXT_RULES` in `rewrite.py`), one copy joined into each. It says: every description, cost, count and date written must be in the item's title or description, and what is not there is left out, with no estimating, rounding, adding up or counting; no characterising word ("abandoned", "sole-source", "competitive") the text does not use; the stage the text states and no later one (a first reading is not adopted, a resolution that sets a hearing has set a hearing, an authorisation to apply for a grant is an application); what an amount is (a "not to exceed" amount is a ceiling, a running total is a total and not new money, a requested amount is requested); each dollar figure with exactly the text's value, never rounded and never without its cents, shortened with K or M only when the short form is exact; the Stage 1 facts and the `Dollar amount` line are a machine's reading of the same text and not a source; a short title that is the item's only text gets a plain restatement and no "why it matters"; when the text gives no consequence that can be stated without adding to it, "why it matters" is null; a line over its cap is rejected, not shortened.

Every example in both prompts is written with bracketed placeholders (`"[Vendor] wins [amount] contract for [purpose]"`), introduced by a sentence that says to fill each only from the item's text and never to output a bracket (`PLACEHOLDER_NOTE`). Neither prompt holds a dollar sign followed by a digit or a named vendor, place or count; `tests/unit/test_rewrite_prompts.py` holds them to that.

## The title-only rule

An item is title-only when its description and its raw text are both empty after stripping white space and its title, stripped, is under 100 characters (`is_title_only` and `TITLE_ONLY_MAX_CHARS` in `rewrite_guard.py`). For such an item code removes "why it matters" whatever the model returned (`apply_title_only`), on the worker path and the batch path alike. The line of a substantive answer is removed before it is measured (`_examine`), so one over 280 characters is not a length problem: it does not spend the retry and cannot cost the headline. A longer title with no description is the city's whole caption and is treated as the item's text. An item with a description, however short its title, is not title-only; for it the prompt's null rule is the only control.

## A line is never cut: one retry, then the city's title

Every Stage 2 answer, from the daily worker or from a batch, is turned into an `ItemRewrite` by one function, `settle_rewrite` in `rewrite.py`. It finds five kinds of problem:

- length: a headline over 80 characters or a "why it matters" over 280;
- figure: a dollar figure in either line that the item's text does not hold (next section);
- bracket: a span from `[` to the next `]` in either line (`placeholder_brackets`); an opening bracket with no closing one is not a span;
- count: a count of ten or more properties, or another of the nouns listed below, in either line, whose number the item's text does not state (the section after the dollar check);
- assertion: a broken cross-field rule of `ItemRewrite` (a substantive answer with a null score or a headline under 10 characters, a non-substantive answer with a field set). A null score of a substantive answer is named, in the retry's line and in the message of a row that fails for it.

An answer that is too long is sent back for its length and, when it is substantive with a null score, for the score as well: `ItemRewrite` tests its cross-field rules only when every field validated, so `_examine` reads the two scores from the answer itself (`_null_scores`). The figure, bracket and count checks still run only on an answer that validated, so a line that is too long is not also checked for them. The "why it matters" of a title-only item is neither measured nor checked, since code removes it.

With any problem the model is asked once more: the same system prompt and user message, with a text appended that says the previous answer was rejected and nothing from it was stored, one line per problem (for a line that is too long, the field, its length, how far over the cap it is, and a target 15 characters under the cap, `LENGTH_RETRY_MARGIN`: 65 for a headline, 265 for a "why it matters", with "use a shorter form of a long name, or leave a detail out"; for a substantive answer with a null score, which score is null, that a substantive item always has both, and "When the text is thin, score from what the title states and keep confidence low; never answer null."; the figure and the figures the text gives, as the text writes them; the placeholder; the count as written, with "Do not count a list yourself: write a count only when the text states that number, or write the line without a count."), and "Answer again with every problem fixed." There is one retry in all, not one per kind. Nothing is ever cut. The retry's wording is code and no prompt: changing it raises no prompt version (decision `0152`).

If the second answer still has a problem: an assertion fails the row (`AIPermanentRowError`, status `failed_permanent`), because an answer with no scores has nothing to store; code does not make up a score. The error's message, stored as the row's `last_error_message`, is the sentence the retry would have said, so a row that failed for a null score names the score, whether or not a line of the same answer was too long. Length, figures, brackets and counts alone take the fallback: the row is stored `completed` with `headline` NULL, `why_it_matters` NULL, the model's two scores (floored as usual) and badge suggestions, and the reason. A schema mismatch (a wrong type, a missing field) fails the row at once with no retry. An unknown enum value is coerced to a safe default before any of this, and the fallback is built from the answer as coerced.

What a reader sees for a fallback row: the card and the item page print `item.headline or item.title`, so they show the city's own title, whole, and the card shows no "why it matters" paragraph. The same is true of a title-only item's missing paragraph. The item page keeps to that for a row that still holds a legacy v2 `summary`: its template prints a `summary` only for a row whose rewrite version is empty or below 3, so a row the current prompts wrote never shows one in the paragraph's place (`tests/integration/test_item_detail_legacy_summary.py`). White space around either line is removed before the line is measured or stored.

The reason is stored under the key `text_fallback` in `agenda_items.score_overrides`, beside the score keys, in the same UPDATE. It is one fragment per remaining problem joined by "; ", each ending "after one retry": `headline over 80 characters after one retry`, `dollar figure $1.3M in headline not in the item's text after one retry`, `placeholder [amount] in headline after one retry`, `count 97 properties in headline not in the item's text after one retry`. The key is set by code; a model that writes it has it removed. The count of fallbacks and their reasons:

    SELECT ai.score_overrides->>'text_fallback' AS reason, count(*)
      FROM agenda_items ai
     WHERE ai.score_overrides ? 'text_fallback'
     GROUP BY 1 ORDER BY 2 DESC;

The count has no test of status, and a row keeps the key until it is rewritten: neither the re-queue statement of step 7 below nor `_mark_failed_permanent` in `batch_ingest.py` clears it. So a fallback row that was re-queued and is still `pending`, or that the batch path then marked failed, is counted with its old reason although its card is no longer the fallback's.

A fallback row reaches the meeting summary's input by its title: `MEETING_ITEM_ROWS_SQL` in `worker.py` selects a `completed` row whose `score_overrides` holds `text_fallback` and passes `title` as its text. A `completed` row with no headline and no such key (Stage 2's procedural verdict) stays out, as before.

The response cache (`ai_response_cache`) holds the model's answer as it came, and only an answer that was accepted; a fallback is not cached, so the item is asked afresh the next time it is processed. A cached answer is examined like a fresh one, with no model call, and one that no longer passes is a miss. So a row whose stored line passed the checks gets the same line back when it is re-queued, at no cost and with no model call, for as long as its text and the prompt version stand; deleting that answer's row of `ai_response_cache` first is what makes the next processing ask the model (done by hand on 2026-12-20 for five items, four of Birmingham and one of Mobile, whose headlines said a building was demolished where the item orders it demolished).

## The dollar check

`unsupported_figures(written, title, description)` in `rewrite_guard.py` returns the figures of a written line whose value equals the value of no figure in the item's title and description, compared as `Decimal` with no tolerance. It is run on the headline and on "why it matters" separately. It reads the title and the description, not the raw text, which the model is never shown.

What the reader (`dollar_figures`) reads as a figure, on both sides alike: a dollar sign, optional spaces, a number (digits and commas with an optional decimal part, or a number that begins with a decimal point), and an optional scale, which is the word million, billion or thousand, or the letter M, MM, B or K written directly after the number and not followed by a letter. Commas at the number's end are dropped; then a number with no decimal point that ends in a comma and exactly two digits has those digits read as cents (`$225,000,00`); then the remaining commas are removed. An amount in words is a figure too: a number, an optional scale word, and "dollar" or "dollars", unless the number is already part of a dollar-sign figure. "$1.3M" has the value 1,300,000 and matches "$1,300,000.00".

What fails closed: a scale the reader does not know (`bn`, `mil`) is not read, so the figure has the bare number's value; a range is not interpreted, so each end is read as written and `$1-2M` reads as 1; in a written line a dollar sign with no number after it is itself unsupported. Rounding and dropped cents are different values: `$792K` against `$792,237` is refused, and so is `$14,962` against `$14,962.36`.

What the check does not judge: what an amount is. A ceiling or a running total that the text states passes ("East Side Park gets $1.3M boost" passes when the text holds $1,300,000 as a not-to-exceed total); the prompt's wording is the only control on an amount's role. It does not check dates or names, and it does not add up. It is a different rule from the city page's `passes_dollar_check` (`docs/specs/city-page.md`; decision `0060`), which has a tolerance and is not changed.

## The count check

`unsupported_counts(written, title, description)` in `rewrite_guard.py` returns the counts of a written line, each as written ("97 properties", "129 blighted parcels"), whose number is ten or more (`COUNT_FLOOR`) and is not a number the item's title and description state. It is run on the headline and on "why it matters" separately, after the dollar and bracket checks.

What it reads as a count in a written line: a whole number, with or without commas, followed by one to four words of which the last is one of `COUNT_NOUNS`: properties, parcels, lots, vehicles, structures, buildings, addresses, homes, houses, sites. A number that follows a dollar sign, a comma, a full stop, a slash, a hash, a hyphen or a letter is not read, so "$40,000" before such a noun is not a count.

What it reads as a number the text states: a whole number that stands by itself, that is, one that does not follow a letter, a digit, a dollar sign, a full stop, a comma, a slash, a hash or a hyphen, and is not followed by a letter, a digit, a slash, a hyphen, or a full stop, comma or colon and a digit. A number inside a parcel identifier ("13-26-3-00-129.000"), a street ordinal ("27TH"), a dollar amount, a decimal and a time are therefore not stated; a street number ("3028 33RD ST SW" states 3028) and a number in brackets ("twelve (12)") are. A range of two whole numbers joined by a hyphen or an en dash states both ends ("35-40 single family homes" states 35 and 40).

What it does not do. It does not count a list: a description that lists 135 parcels states no 135, so a correct count the model made itself is refused like a wrong one, and the line is then written without the number. A number that happens to stand alone in the text supports the same count: a list whose description holds a running "28" before "Parcel ID:" supports "28 lots" over a list of 35. A count written in words ("forty homes") is not read on either side, so a written "40 homes" over a text that says "forty" is refused and a written "forty homes" is not checked. A count under ten, and a count of anything outside the ten nouns ("24 participants", "12 seats"), is not checked. Decision `0151` says why the rule is this one. The 18 stored rows it refused were listed, re-queued and rewritten on production on 2026-12-19.

## The voice, on each path

The voice is which Stage 2 prompt is sent: `upcoming` (forward voice, "Council to consider") when the item's meeting date is today or later in Chicago time, `completed` otherwise, including for an item with no meeting date (`select_item_voice`). The stored row carries `ai_rewrite_voice` and, in `ai_rewrite_version`, the version of the prompt that was sent.

The worker path (the daily `ai_items` task and `python -m docket.ai.cli --items`) judges the date against today.

The batch path (`python -m docket.ai.cli --wave N --stage S`, collected by the half-hourly `process_batches`) chooses the prompt by the meeting's date when the batch is submitted, and its request names the city and lists the city's enabled policy badge slugs, as the worker's does (`(none)` only for a city with none; an item that carries no city id is refused before anything is sent). At ingest the voice is judged as of the Chicago day the batch was submitted (`ai_batches.submitted_at`, set on the item as `voice_as_of`), not the day of ingest, so the retry carries the prompt the batch request did and the row is stored with that voice and version. A row stored `upcoming` this way is re-queued the morning after its meeting by `recast_post_meeting_ai`, like a worker-written one. A batch's cost, the live retries of its ingest included, is in the day's spend that the daily budget gates read from the moment the batch is ingested (`ai_batches.cost_usd` by `ingested_at`, `0172`); nothing checks the budget before a batch is submitted (`D283`).

On the batch path the retry is a live model call made from inside the ingest loop. An Anthropic API error it raises (a rate limit, a dropped connection, a server error) does not stop the batch: the first answer is settled without a retry, which stores the fallback when its problems are of the fallback kind, with a reason that ends "; the retry could not be made" in place of "after one retry", and fails the row otherwise. `ingest_batch` returns the number of fallback rows as `fell_back` and `poll_and_ingest` logs it. On the worker path such an error leaves the item for a later run.

`src/docket/ai/batches.py` reads its API key through `docket.config` and raises `RuntimeError("ANTHROPIC_API_KEY is not set")` when there is none.

## The three versions

`ITEM_REWRITE_PROMPT_VERSION` is 5 (the completed voice), `ITEM_REWRITE_PROMPT_UPCOMING_VERSION` is 101 (the upcoming voice; two number families, decision `0016`), and `EXTRACTION_PROMPT_VERSION` is 2. Versions 5, 101 and 2 are the first written under the rules of this document; a row stored with a lower version was written under the earlier prompts. Every template and view compares the rewrite version with a floor (decision `0014`). The worker claims only `pending` rows with a stored version that is empty or below the current one (`claim_items_v3_sql`), so raising a version reprocesses nothing by itself, and a row already at the current versions is not claimed by being set `pending` alone (the operator's order, steps 5 and 7); the response cache is keyed by the version, so a raised version is never answered from an older prompt's cache.

## The golden set

`tests/fixtures/golden_summaries/cases.json` is the old-against-new comparison of decision `0028` for item summaries; its `README.md` says where each case comes from and what was left out. `src/docket/services/golden_summaries.py` holds the rules and `scripts/golden_summaries.py` is the command.

The file is a JSON object with `version` (1), `source`, `cases` and `controls`. A case has `id`, `test` (`agenda`, `minutes` or `production`), `dates`, `find` (fragments that must all occur, ignoring case, in an item's stored headline, "why it matters" and title), `take`, `failure_type`, `quoted` (the faulty line as the comparison document quotes it), `said`, `forbid`, `require_any` and `items`. A line fails its case when any `forbid` phrase occurs in the headline and "why it matters" joined, or when `require_any` is not empty and none of its phrases occurs. There are twenty-five cases. `controls` has `take` (15) and `items`: items whose stored lines fail none of three computed checks (`unsupported_dollar_figure`, `over_length`, `truncated`; `why_on_title_only` is not one of them, so a title-only item with a stored "why it matters" can be a control, and the report's line "fail no computed check" says more than capture tests), eight whose text holds a dollar sign and seven that hold none, so that a prompt which calls real items procedural or strips every figure shows. As checked in, every `items` list is empty; the operator's capture fills them, and they are not edited by hand afterwards.

The three commands:

- `venv/bin/python scripts/golden_summaries.py check [--cases PATH]` prints `golden summaries: <N> cases, <K> with captured items, <M> items, <C> controls` and exits 0, or prints what is wrong with the file, naming the case, and exits 2. It needs no database and no key.
- `capture --city SLUG [--cases PATH] [--recapture]` reads the database named by `DATABASE_URL` in one transaction of two SELECT statements and writes nothing to it. It prints `captured <id>: <n> item(s)` or `not found <id>` for each case, `captured controls: <n> item(s)`, and `old text passes its own check: <id> item <item_id>` for a captured item whose stored lines do not fail the case's check, writes the file in place, and ends with the `check` line. It exits 2 for a file that already holds items unless `--recapture` is given, and for a slug the database does not hold.
- `compare --limit N --out PATH [--cases PATH] [--case ID] [--as-upcoming]` runs at most N items in file order, the cases' items and then the controls (`--case ID` runs that case's items and no control), each through Stage 1 and Stage 2 as the code stands, without reading or writing the response cache and without opening a database. It refuses, in this order and each with exit 2: no `--limit` (or one under 1), no `--out`, a file out of shape or an unknown `--case`, no captured item, no `ANTHROPIC_API_KEY`. It writes a Markdown report to `--out` and prints the count table, the model calls, the items that took a retry, the items that took the fallback as a count and a share, and the cost. It exits 1 when at least one item's model call could not be made, and 0 otherwise. `--as-upcoming` gives every item today's date as its meeting date, so the forward prompt is used.

What the counts mean. Five failure types are a case's own, counted by its two lists: `unsupported_detail`, `stage_misstated`, `wrong_amount`, `amount_role`, `wrong_party`. Four are computed for every item: `unsupported_dollar_figure` (the pipeline's own verdict, `unsupported_figures`), `over_length`, `truncated` (a headline of 79 or 80 characters, or a "why it matters" of 279 or 280, that does not end in a full stop, a question mark, an exclamation mark, a closing quotation mark or a closing bracket) and `why_on_title_only`. Each is counted on the old lines (the summary stored at capture; no model is asked for it) and on the new. An item with no new headline is counted under exactly one of `text_fallback`, `marked_procedural` and `model_error` (an answer the code refused), and under no case type; an item whose call could not be made is `call_failed` and in no other count. For the controls the report counts `became_procedural`, `text_fallback`, `model_error` and `lost_figure` (the old lines held a figure and the new lines hold none). An item of more than two model calls took a retry.

The counts are heuristics. `forbid` matches a phrase anywhere, so a sound line can trip one ("before the rezoning can be approved" holds "approved", and so does a forward-voice "if approved"); `truncated` counts a few whole lines that happen to end at the cap. The report prints, for every item, the case, what the comparison document said, the item's title and description, the old lines, the new lines, the voice, Stage 1's `procurement_method`, the model calls and the types each fails, and it is written to be read. The comparison is not the worker's whole pipeline in one respect: it does not make the second Stage 2 call the worker makes when Stage 2 calls an item procedural against Stage 1's facts, so `marked_procedural` and `became_procedural` can count an item the worker would have asked about again; it applies no score floor.

## The operator's order

None of this is run by a session. The steps were taken on 2026-12-19 to 2026-12-21 for Birmingham and Mobile meetings from 2025 on; the two looks that were left (a fallback card at 375 pixels, whose whole title wraps inside the card, and the count of descriptions at exactly 300 characters, none for a CivicClerk city) were taken on 2026-12-22 and 2026-12-23.

1. Before anything is reprocessed, `capture --city birmingham` against production, read-only, and commit the file. Reprocessing replaces the old lines capture records.
2. `compare --limit 70 --out <file>` with a real key, and a second run with `--as-upcoming`. This is a decision point before the merge: the retry count, the fallback share, and the controls' `became_procedural` and `lost_figure`.
3. The live smoke test of decision `0027`: `venv/bin/python -m pytest -m live tests/live/test_pipeline_live.py`.
4. Merge, and deploy the worker and the web service from a clean `main`.
5. Reprocess one meeting at a time, newest first, by one statement that names the meeting's date (decision `0026`), then at once `python -m docket.ai.cli --items --limit <n>` with the count the statement printed, so rows are `pending` for minutes and not days: a `pending` row is left out by readers that require `completed`.

        UPDATE agenda_items ai
           SET processing_status = 'pending'::processing_status_enum
          FROM meetings m, municipalities mu
         WHERE m.id = ai.meeting_id AND mu.id = m.municipality_id
           AND mu.slug = 'birmingham'
           AND m.meeting_date = '2026-12-15'
           AND ai.processing_status = 'completed'::processing_status_enum;

   The daily `ai_items` task is not the way to drain a reprocessed meeting: at 200 rows a day it leaves items out of the city page's lists for days.

   This statement reaches only rows stored under versions below the current ones, which is every row of a meeting not yet reprocessed. A row already at the current versions is set `pending` by it and never claimed, so a meeting is not reprocessed a second time with this statement: for that, the `SET` also names `ai_rewrite_version = NULL`, as in step 7, and for the minutes such a row waits, here and after step 7, its card is the pending card (the city's title in italics and "summary updating"), or the v2 card when the row still holds a legacy `summary`: the card dispatcher shows the current card only for a stored rewrite version of 3 or more.
6. After the first meeting, read its cards, run the fallback query above, and open one fallback card at phone width.
7. A fallback row whose reason ends "the retry could not be made" is re-queued by the statement below, then the CLI. A fallback row holds the current versions, so setting `pending` alone leaves it unclaimed and out of every reader that requires `completed`; the statement clears the stored rewrite version as well, as `recast_post_meeting_ai` does, and `tests/unit/test_requeue_current_version_rows.py` holds both halves. Any fallback row can be re-queued so, by its reason; the model is asked afresh because a fallback is never cached.

        UPDATE agenda_items
           SET processing_status  = 'pending'::processing_status_enum,
               ai_rewrite_version = NULL
         WHERE processing_status = 'completed'::processing_status_enum
           AND score_overrides->>'text_fallback' LIKE '%the retry could not be made';

## Rows whose text the agenda backfill changed

When the operator writes the agenda PDF's text onto Birmingham's stored rows (`scripts/match_agenda_text.py apply`; `docs/specs/item-text.md`), a changed row keeps the headline and "why it matters" written from its old, cut title until it is processed again; the apply touches no status and no AI column. `scripts/match_agenda_text.py requeue` re-queues the rows the apply changed, from the file the apply wrote, one meeting at a time, by one statement (decision `0026`):

        UPDATE agenda_items
           SET processing_status = 'pending'::processing_status_enum,
               ai_rewrite_version = NULL
         WHERE id = ANY(<the ids the apply updated in the meeting>)
           AND meeting_id = <the meeting>
           AND processing_status::text = ANY('{completed,data_quality_skipped}')
        RETURNING id

Both columns are set because a row at the current versions that is only set `pending` is never claimed. A `withdrawn`, `cross_stage_conflict`, `procedural_skipped` or failed row is not queued: a withdrawn row has no lines to rewrite and a conflict waits for an admin. A row that was `data_quality_skipped` because its title was a bare marker now has text and is queued with the rest. Each statement's ids are appended to the command's own record (`--queued`), and a meeting counts as re-run when that record names it and none of the rows it names is still `pending`; one that ended `withdrawn` counts as run.

`requeue --list` prints, newest first, each applied meeting dated on or after `--since` (default 2025-01-01) with the rows the statement would queue now, the rows left alone by status, and the queued rows still `pending`. `requeue --meeting-date <date> --yes` queues the meetings of one date, to be followed at once by `python -m docket.ai.cli --items --limit <the count it printed>`. `requeue --run --max-meetings N --yes` does both for up to N meetings not yet re-run, newest first: it queues one meeting, runs the counted item path on it (`run_once(stage="items", ...)`, the path the CLI calls, so the daily budget `AI_DAILY_BUDGET_USD` holds), prints the meeting, the count and the day's spend, and stops, queuing nothing further, at the first meeting whose run raises or leaves a row `pending`. Before it queues anything it counts the city's rows already `pending` that its own record does not name and refuses when there are any, unless `--allow-other-pending` is given: an item the apply inserted is new and `pending`, and the worker's claim takes the newest `pending` rows of any city, so the command waits until those have been processed. Run again, it resumes at the meeting it stopped on. Without `--yes` each form prints what it would queue and writes nothing.

A meeting dated before `--since` is never queued by this command. `requeue --list --before-since` prints the count of changed rows before it. Birmingham's rows of 2024 were queued on 2026-12-23 with `--since 2024-01-01`, at the operator's word (`docs/runbooks/birmingham-fix-the-record.md`, Record); of the eight rows of 2024 to 2026 that run left failed, seven completed on a second try the same day and the last, item 2029, on a try of 2026-12-24. No batch is submitted on this path.

None of this is run by a session: the steps, with the count and the cost per item the operator reads first, are in `docs/runbooks/birmingham-fix-the-record.md` (step 9).

## What is not built

- Outcomes from the minutes (adopted, denied, withdrawn, hearing set): the item model is not shown the minutes.
- Counting and summing in code: a count of parcels or a total of charges is the model's, the prompt tells it to leave out one the text does not state, and the golden set's four count cases show whether it does.
- Amount roles in the schema: a ceiling, a total and a requested amount are named by the prompt's wording only.
- A code check on dates and names, and on a count under ten or one written in words.
- A tolerance for rounded figures in the dollar check. It is strict, and no decision has changed it. On 2026-12-21 it was the reason for 17 of the 23 fallback rows among 11,986 completed rows on the current prompts (4 of 5 in Birmingham, 13 of 18 in Mobile), most of them a rounded figure such as "$1.75M" written for an amount the text gives in full.
- A refill of CivicClerk descriptions stored cut at 300 characters before the adapter stored them whole (`D231`; `docs/specs/civicclerk-ingest.md`, Known limits).
- A spec of the meeting summary, the score floors, the badges or the no-model checks; `docs/birmingham/04-ai-summaries.md` describes them and `D9` keeps the gap.

## Known limits

Not seen on a real model: every test stubs the model's answer, the golden set holds no item until the operator's capture, and no comparison has been run, so the retry rate and the fallback rate under the strict dollar check are unknown. On 2026-12-18, 115 of the 273 stored lines of ten Birmingham meetings that carry a dollar figure would have failed the check, most by dropped cents or rounding to thousands. No production row holds versions 5, 101 or 2 until the worker runs this code.
