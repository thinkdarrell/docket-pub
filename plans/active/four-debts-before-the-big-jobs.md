# Four debts before the big jobs: a batch's cost counts against the daily budget, a batch request lists the city's policy badges, a meeting with no date cannot break the city page, and an ingest that read nothing pings failure

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub is about to run larger jobs: batches of language-model work over old agenda items, and more cities. Four known faults, each written down as a row of `docs/DEBT.md` (the register of deliberate deferrals; a row has an id such as `D232` and a trigger that says when it must be paid), would bite whichever of those jobs runs next. This plan pays the four, one per milestone, and nothing else. The operator asked for it as "step 0 before the larger jobs".

After the work, four things that are false today are true, and each is shown by a test that fails without the fix.

First (`D232`): the money a batch spends counts against the daily budget. Today the function that reads "what has been spent today" sums one table and a batch writes its cost to another, so a batch, and the full-price retries its ingest makes, never count, and the daily tasks keep spending after a batch has used the day's budget. Afterwards the day's spend includes every batch ingested that day, so every budget gate refuses once the budget is spent, and `python -m docket.ai.cli` prints the true figure on its `Today's spend:` line.

Second (`D230`): a batch request tells the model which policy badges the city has enabled, as the daily worker's request does. Today every batch request says `Available policy badge slugs: (none)`.

Third (`D61`): a meeting row with no date cannot make a city's front page, `/al/<slug>/`, answer with a server error. Today such a meeting is sorted first by three queries behind the page, its missing date is handed to a function that raises, and the whole page fails. Afterwards the three places pass over a meeting with no date, and the page shows the newest dated meeting in each, or leaves the section out when there is none.

Fourth (`D177`): the two ingest tasks tell the monitoring service the truth. Today `ingest_all` and `ingest_afternoon` report success even when they read nothing from any city. Afterwards each reports failure when no city was ingested, and this plan states what a partial failure reports (success, with one warning line that names the cities missed; Decision Log).

How to see it working: in this checkout, `./tools/verify` passes; the named tests of each milestone fail on the commit that adds them and pass on the commit that adds the fix; `tools/removal-check` exits 0 on each of the four files under `tests/removals/four-debts-before-the-big-jobs/`; and the four rows are gone from `docs/DEBT.md`. Nothing in this plan is run on production. The operator's read-only checks after the merge are named in Validation and Acceptance and are no session's to run.

## Progress

- [x] (2026-12-29 05:57Z) M1 (`D232`): the day's spend that the budget gates read is the day's `ai_runs.cost_usd` plus the `ai_batches.cost_usd` of every batch ingested that day (`_today_spend` in `src/docket/ai/worker.py`); the tests in `tests/unit/test_today_spend.py` fail before the change and pass after, `tools/removal-check` exits 0 on `tests/removals/four-debts-before-the-big-jobs/m1.json`, the documents that state the rule say the new one, a decision record holds it, and row `D232` is deleted from `docs/DEBT.md`.
- [x] (2026-12-29 06:18Z) M2 (`D230`): a Stage 2 batch request lists the enabled policy badge slugs of the item's city (`submit_batch` in `src/docket/ai/batches.py`, with `city_id` on every item `iterate_pending_items` yields), and reads `(none)` only for a city with none; the new tests in `tests/unit/test_batches.py` fail before the change and pass after, `tools/removal-check` exits 0 on `tests/removals/four-debts-before-the-big-jobs/m2.json`, `docs/specs/item-summaries.md` says so, and row `D230` is deleted from `docs/DEBT.md`.
- [x] (2026-12-29 06:42Z) M3 (`D61`): a visible meeting with no date that carries a policy-badge item, a public transcript, or a split vote does not break `/al/<slug>/`: `_PRIORITY_LATEST_SQL`, `_SAID_MEETING_SQL` and the splits of `_SPLIT_VOTES_SQL` in `src/docket/services/briefing.py` pass over it; the new tests in `tests/web/test_city_briefing.py` and `tests/services/test_briefing_facts.py` fail before the change and pass after, `tools/removal-check` exits 0 on `tests/removals/four-debts-before-the-big-jobs/m3.json`, `docs/specs/city-page.md` says so, and row `D61` is deleted from `docs/DEBT.md`.
- [x] (2026-12-29 07:04Z) M4 (`D177`): `ingest_all` and `ingest_afternoon` ping failure when no city was ingested and ping success, with one warning line naming the cities missed, when some were (`_do_ingest_all` and `_do_ingest_afternoon` in `src/docket/worker/tasks.py`); an empty `AFTERNOON_INGEST_SLUGS` still turns the afternoon task off and pings success; the new tests in `tests/unit/test_worker_tasks.py` fail before the change and pass after, `tools/removal-check` exits 0 on `tests/removals/four-debts-before-the-big-jobs/m4.json`, the runbook and the spec say so, a decision record holds the rule, row `D177` is deleted from `docs/DEBT.md`, and `docs/DEBT.md` carries a row listing the operator's read-only checks after the merge.

- [x] (2026-12-29 15:15Z) M5 (`D177`, the review's severe finding): a Homewood listing of which no archive page could be read is a failed listing and not an empty one, so a city whose site is unreachable counts as not ingested and a total outage pings failure (`GenericCMSAdapter.list_meetings` in `src/docket/adapters/generic_cms.py`); the new tests in `tests/unit/test_generic_cms.py` and `tests/integration/test_ingest_unreadable_listing.py` fail before the change and pass after, `tools/removal-check` exits 0 on `tests/removals/four-debts-before-the-big-jobs/m5.json`, the runbook says so, and the partial-failure debt row says what a listing with some archive pages unread does.
- [x] (2026-12-29 15:21Z) M6 (the review's two important findings): the debt row this plan numbered `D283` carries a number no other branch holds, in the register and in every document that cites it, and the Budget bullet of `docs/birmingham/04-ai-summaries.md` says what `/admin/ai` shows and does not show; the operator's debt row names the `briefing_facts` run that follows the deploy.

## Surprises & Discoveries

As authored on 2026-12-29 UTC (2026-12-28 in Birmingham), no milestone has been executed. The entries below are what the authoring itself found; milestone sessions write beneath them.

- Observation (authoring): a third query can break the city page on a meeting with no date, beside the two `D61` names. The scope brief said the split-vote query "selects no date into `_as_date`, so it cannot raise". It can: `_SPLIT_VOTES_SQL` orders its splits by `meeting_date DESC`, which puts a meeting with no date first, the stored payload then carries the text `None` as that split's date, and the door's `_disagreement_line` hands it to `_as_date`.
  Evidence: a scratch test, written at authoring, run on a throwaway database built by `tools/test-db --suffix author`, and deleted afterwards (its whole text is in Artifacts and Notes). It seeded Birmingham with the full test seed and one extra visible meeting with no date, then asked for `/al/birmingham/`. It printed:

        TRIAL none: status 200
        TRIAL badge: raised ValueError: Invalid isoformat string: 'None' via ['public.py:171:_city_overview_render', 'briefing.py:1144:topics_door', 'briefing.py:1103:_example', 'briefing.py:469:_as_date']
        TRIAL transcript: raised ValueError: Invalid isoformat string: 'None' via ['public.py:146:city_overview', 'public.py:182:_city_overview_render', 'briefing.py:1360:said_at_the_meeting', 'briefing.py:469:_as_date']
        TRIAL split: recompute ok
        TRIAL split: raised ValueError: Invalid isoformat string: 'None' via ['briefing.py:974:disagreement', 'briefing.py:974:<listcomp>', 'briefing.py:916:_disagreement_line', 'briefing.py:469:_as_date']
        TRIAL plain: status 200
        5 passed, 1 warning in 1.88s

  `none` is the seed alone; `plain` is the undated meeting with one item that has an amount and nothing else; `badge`, `transcript` and `split` add an applied policy badge, a public transcript, and a split vote (after `briefing.recompute_city_facts`). So three roads fail and M3 guards all three (Decision Log).

- Observation (authoring): `ingest_municipality` does not raise when a city's site cannot be read. It returns a result with `meetings_found` 0 and one error (`Failed to scrape meetings: ...`), and the same for a slug with no row and for a bad `adapter_config` (`src/docket/services/ingest.py`, the three early `return IngestResult(slug, 0, 0, 0, 0, 0, [...])` lines). A fix that pinged failure only when a city raised would stay green in the commonest total failure, a city site that is down. M4 therefore counts such a result as a city not ingested (Decision Log).
  Evidence: read from the code at `c0a2772`; not run.

- Observation (authoring): the day boundary `_today_spend` uses is not UTC midnight under every session time zone. The expression `date_trunc('day', NOW() AT TIME ZONE 'UTC')` is a timestamp without a zone, and comparing it to the `TIMESTAMPTZ` column reads it in the session's zone.
  Evidence: on the local development server, `show timezone` printed `America/Chicago` and `select (date_trunc('day', now() at time zone 'UTC'))::timestamptz at time zone 'UTC'` printed `2026-12-29 06:00:00`; after `set timezone='UTC'` it printed `2026-12-29 00:00:00`. Production's session zone was not read. M1 does not change the boundary; it uses the same expression for the new term so both tables share one boundary, and writes the finding into the new debt row it adds.

- Observation (authoring): the local development database told the research little. It holds 2,238 meetings, none with a NULL `meeting_date`, and its `ai_batches` table has no `ingested_at` column (it is behind the migrations), so no real batch row was read. Birmingham is the only city with enabled policy badges there (four).
  Evidence: three read-only `psql` statements against the database `docket.config.DATABASE_URL` names, on 2026-12-29 UTC.

- Observation (M1): `README.md`, **Cost telemetry**, says the daily budget cap is "enforced before any API call". A batch submit makes no budget check (the second part of `D283`), so the sentence is wider than the code. It was so before M1, the plan names no edit to it, and it was left.
  Evidence: read at `README.md` line 489; `submit_batch` in `src/docket/ai/batches.py` calls no `_today_spend`.

- Observation (M1): the first closing `./tools/verify`, at 2be89e1, failed one check of seven, integration: `test_ai_pipeline_e2e.py::test_end_to_end` raised `column "ingested_at" does not exist` inside `_today_spend`. `test_013_up_down_up_cycle` rolls migration 013 back and re-applies only what `schema_migrations` lacks; 018 stayed recorded, so `ai_batches` came back without its column for every later test on that database. Nothing read the column there before M1. The same holds outside tests: on a database without migration 018, every budget gate now raises instead of answering, and Surprises above records that the authoring machine's development database is such a one (`python -m docket.migrations.runner` there).
  Evidence: verify printed `1 failed, 1232 passed` for the integration tier. The two tests run alone, in that order, on a fresh throwaway database: `1 failed, 1 passed` before the mend, `2 passed` after it.

- Observation (M3): the disagreed door writes `#vote-<id>` only for a split with no linked item; a split with one links the item. The assertion Plan of Work names (no `#vote-<vote_id>` of the undated vote) would therefore hold even if the split were listed. The test keeps it and also asserts that the undated item is not linked, that the seed's split is, and that the door holds one line.
  Evidence: read in `_disagreement_line` (`clause_href`) and `partials/briefing/door_disagreed.html`.

- Observation (M4): row id `D283`, which M1 took, is also spent on `origin/plan/birmingham-neighborhood-dates-in-2027` (at `0a25f32`), for another subject. M1 did not see that ref in this checkout; this session saw it after running `git fetch -q`. One of the two rows has to be renumbered before the second of the two branches merges. M4 did not renumber M1's row: it is not this milestone's work.
  Evidence: `git show origin/plan/birmingham-neighborhood-dates-in-2027:docs/DEBT.md` holds a row `| D283 |` about plan `birmingham-vote-links-stop-the-damage` still under `plans/active/`; its commit is dated 2026-12-28 23:21 -0600.

- Observation (M5): the condition Plan of Work gives for the raise, the failed list "as long as `self.archive_urls`", is also true of an adapter configured with no archive page at all (0 of 0), which today returns no meeting. Written as given it would raise there, and a message that names the last error would fail on an empty list. The guard is `if failed and len(failed) == len(self.archive_urls)`.
  Evidence: read from the code; the removal that drops `failed and` fails `test_list_meetings_with_no_archive_page_configured_returns_no_meeting` (removal 004 of `m5.json`). No seeded city has an empty `archive_urls`; that was not looked for in any database.

- Observation (M5): the first failed page's error object must be kept in the list, not read from the `except` clause's name after the loop: Python unbinds `e` when an `except ... as e` block ends. The list holds `(page, error)` pairs and the message reads the last.
  Evidence: the language rule; the code was written this way from the start and no failing run shows it.

## Decision Log

- Decision: the day's spend counts a batch by `ai_batches.ingested_at`, inside the one function `_today_spend`, with no new `ai_runs` row and no migration.
  Rationale: `ingest_batch` writes `cost_usd` and `ingested_at` in one statement, so `ingested_at` is the moment the cost becomes known; before it the cost is NULL. Every gate already calls `_today_spend`, so one function changes and every gate follows. Writing an `ai_runs` row from `ingest_batch` would also work but touches `ingest_batch`, puts one cost in two tables, and needs a rule for which one is read. The cost of the choice: a batch counts on the day it is ingested, which can be the day after Anthropic ran it, and it counts after it is spent, not before.
  Date/Author: 2026-12-29 UTC, plan author (Claude, under `cycle-plan`), from the scope brief's default.

- Decision: no budget check is added before a batch is submitted, nor before the live retry inside `ingest_batch`; and the seven-day figure on `/admin/ai` (`query.ai_pipeline_summary`) is left summing `ai_runs` only. M1 writes one new debt row that holds these two and the time-zone finding above.
  Rationale: `D232`'s reach is the spend the gates read. A submit-time gate needs a cost estimate that does not exist, and the dashboard is a different row's worth of work; the operator's goal limits this plan to four rows.
  Date/Author: 2026-12-29 UTC, plan author.

- Decision: `submit_batch` looks the slugs up itself, through `docket.services.badges.get_enabled_policy_slugs(item.city_id)` imported inside the function, and `iterate_pending_items` puts `city_id` on each item. A Stage 2 item with no `city_id` (the attribute missing or None) is refused with `ValueError` before anything is sent.
  Rationale: `get_enabled_policy_slugs` is the one owner of "which policy badges has this city enabled" (`docs/PRINCIPLES.md`, One owner per fact) and is what the daily worker (`src/docket/ai/pipeline.py`) and the ingest retry (`src/docket/ai/batch_ingest.py`) call, so the three messages cannot drift. It is cached per city, so a wave of ten thousand items costs one read per city. The alternative, joining the badge tables in `iterate_pending_items`, would write the lookup a second time. `ARCHITECTURE.md` forbids `src/docket/ai/` importing `src/docket/services/` and records the existing breach as a known rough edge (`D8`, three sites); this adds a fourth site of the same import and M2 writes it on the `D8` row. Moving the lookup is `D8`'s payment and a restructure the operator's goal excludes. The refusal exists because a silent `(none)` is the debt itself: an item built without its city must not quietly bring it back.
  Date/Author: 2026-12-29 UTC, plan author.

- Decision: `D61` is paid with `meeting_date IS NOT NULL` in the WHERE clause of each query, with no `NULLS LAST` and no change to `_as_date`; and a third guard, on the splits of `_SPLIT_VOTES_SQL`, is in scope.
  Rationale: the row's own words are "the fix is the guard on both queries", and `_LAST_MEETING_SQL` and `_NEXT_MEETING_SQL` in the same file already guard this way. Once undated rows are excluded the order never meets a NULL, so `NULLS LAST` would be dead text. `_as_date` stays strict: a default date for a missing one would break "source or silence" (`docs/PRINCIPLES.md`: a value the source does not supply is shown as missing, not filled in). The third guard is in scope because the operator's stated reach is "a meeting with no date cannot break `/al/<slug>/`" and the authoring trial showed the split-vote road breaks it (Surprises).
  Date/Author: 2026-12-29 UTC, plan author.

- Decision: a city counts as ingested when `ingest_municipality` returned without raising and its result either found at least one meeting or reported no error (`result.meetings_found > 0 or not result.errors`). A task raises after its loop when it ingested no city: every city raised, read nothing, or (afternoon) was skipped as not active, and `ingest_all` also when no municipality is active. An empty `AFTERNOON_INGEST_SLUGS` is the documented off switch and stays a clean return.
  Rationale: `D177`'s trigger text gives the rule for a raise and a skip; the read-nothing clause is added because of the second Surprise. A clean visit that finds no meeting (no error) is a city with nothing posted, not a failure. A result with meetings and some errors is a partial read of one city, which the task's log line already reports and which stays green, as the runbook note says today.
  Date/Author: 2026-12-29 UTC, plan author.

- Decision: a partial failure (at least one city ingested, at least one not) pings success, and the task logs one WARNING line, `<task>: <k> of <n> cities not ingested: <slugs>`. M4 writes a new debt row for what this leaves unseen.
  Rationale: the operator asked the plan to decide and state this. Every city sits under one Healthchecks check per task (decision `0115`, `docs/runbooks/cron-worker.md`), and a check has two states. If one failed city failed the task, a city whose site is broken for a week would hold the check red for a week and hide a total failure behind it; the runbook already treats the per-city log line as the record of a partial failure. The cost: one city, Birmingham included, can fail for days under a green check, visible only in the log. That is the new debt row, with per-city checks as its payment.
  Date/Author: 2026-12-29 UTC, plan author. The operator may overrule this before `/cycle-run`; it changes two tests and one branch of M4.

- Decision: seven other debt rows whose triggers these edits fire are re-deferred, each with a dated sentence written on the row by the milestone that touches its file: `D8` and `D234` (d) and (e) by M2, `D59`, `D60` and `D62` by M3, `D34` and `D46` by M4.
  Rationale: the operator's goal says "out of scope: every other debt row" and "keep it small: about four milestones, one row each". Context and Orientation gives each row's trigger and why it fires.
  Date/Author: 2026-12-29 UTC, plan author.

- Decision: each milestone writes its own documents, its own debt edits and, for M1 and M4, its own decision record; there is no separate closing milestone, and no milestone moves this file to `plans/completed/` or writes the closing retrospective.
  Rationale: four rows that share no code; a fifth milestone would hold only paperwork. The move and the retrospective are the retro stage's, after the last milestone.
  Date/Author: 2026-12-29 UTC, plan author.

- Decision (M1 session): the decision record is `0172` and the new debt row is `D283`.
  Rationale: the readings of this session, by `git ls-tree` and `git show <branch>:docs/DEBT.md` over every ref `git branch -a` lists: `origin/main` holds decisions to `0167` and debt ids to `D275`; `origin/plan/birmingham-vote-linking-pilot` holds `0170` and `D279`; no other ref is higher. The branch `plan/birmingham-neighborhood-dates-in-2027`, which Context records as holding `0171` and `D282`, is not among the refs of this checkout. The rule read over visible refs alone gives `0171` and `D280`, both of which that record says are or may be spent, so the numbers above its reading were taken. A gap in the numbering costs nothing; a number used twice does.
  Date/Author: 2026-12-29 UTC, M1 session (Claude).

- Decision (M1 session): `test_013_up_down_up_cycle` also rolls back migration 18, a test file the plan does not name; row `D38`, which is about that cycle, carries a dated sentence.
  Rationale: M1's own change made the cycle's leftover schema fail a test, so M1's closing verify cannot pass without it. The alternative, `_today_spend` tolerating a missing column, would bend production code to a test's leftover and could read a batch's cost as zero without saying so. Rolling 033 back as well, `D38`'s fix, is not this milestone's.
  Date/Author: 2026-12-29 UTC, M1 session (Claude).

- Decision (M2 session): the refusal test is parametrized over the two cases the authoring decision on `submit_batch` names, an item with no `city_id` attribute and one whose `city_id` is None; and the removals file holds two removals beyond the three Plan of Work lists, one for each of those readings (`item.city_id` in place of the `getattr`, and `not city_id` in place of `is None`, which would refuse the tests' city 0).
  Rationale: one case alone would leave either the `getattr` default or the None test free.
  Date/Author: 2026-12-29 UTC, M2 session (Claude).

- Decision (M4 session): the decision record is `0173` and the new debt rows are `D284` (partial failure) and `D285` (the operator's checks).
  Rationale: the highest numbers over every ref `git branch -a` lists, read after a `git fetch -q`: decision `0172` (this branch; `0171` on `origin/plan/birmingham-neighborhood-dates-in-2027`) and debt id `D283` (this branch and that one). No list of open pull requests was made.
  Date/Author: 2026-12-29 UTC, M4 session (Claude).

- Decision (M4 session): the removals file holds ten removals, three beyond those Plan of Work lists: the clean-visit half of `_city_was_ingested`, and the append for a city that read nothing in each of the two tasks.
  Rationale: each is a rule of the milestone that no listed removal takes out alone.
  Date/Author: 2026-12-29 UTC, M4 session (Claude).

- Decision: review record. After m4 d177 ingest all and ingest afternoon ping failure when no city was ingested and ping success with one warning line naming the cities missed when some were do ingest all and do ingest afternoon in src docket worker tasks py an empty afternoon ingest slugs still turns the afternoon task off and pings success the new tests in tests unit test worker tasks py fail before the change and pass after tools removal check exits 0 on tests removals four debts before the big jobs m4 json the runbook and the spec say so a decision record holds the rule row d177 is deleted from docs debt md and docs debt md carries a row listing the operator s read only checks after the merge, three fresh reviewers (correctness, scope against the plan, data honesty) read the range c0a2772cb486ca74bd686523a094457fcc57e277..21b95fadcb0edbc9c2be9c2933d50cd63e67ecee, each told to refute. Counts: 1 severe, 2 important, 1 minor.
  severe: A total outage still pings success: the Homewood adapter swallows fetch failures, so an unreachable city counts as ingested [lenses: correctness, data honesty] (src/docket/worker/tasks.py:75): `_city_was_ingested` treats `meetings_found == 0` with no errors as a clean visit. `GenericCMSAdapter.list_meetings` (src/docket/adapters/generic_cms.py:71-72) catches every `requests.RequestException`, logs a warning and returns [], so `ingest_municipality` reports 0 meetings and no errors for a Homewood site it could not read. Homewood is seeded active and `ingest_all` visits it. With every city's site unreachable, `ingest_all` therefore pings success, warns `3 of 4 cities not ingested`, and leaves Homewood out of that line. This contradicts the plan's `D177` outcome (failure when no city was ingested), and D284's statement that a failed city shows in the `not ingested` line is not true for Homewood. M4's tests mock `ingest_municipality`, so none of them exercises it. The plan records `D177` as paid and deletes the row.; evidence: On a database built by `tools/test-db --suffix correctness`, a scratch script patched `requests.sessions.Session.request` to raise ConnectionError('network down') and `health.ping` to record, then ran `tasks.TASKS['ingest_all']()`. It listed four active cities (birmingham, homewood, mobile, vestavia_hills), logged `Failed to fetch https://www.cityofhomewood.com/...: network down` for all 11 archives, then `WARNING ingest_all: 3 of 4 cities not ingested: birmingham, mobile, vestavia_hills` and `PINGS [('ingest_all', 'start'), ('ingest_all', 'success')]`.
  important: Debt id D283 is taken twice and the renumbering the plan calls for before merge is not done [lens: scope] (docs/DEBT.md (row `| D283 |`); plans/active/four-debts-before-the-big-jobs.md (Surprises, the M4 observation on D283; Outcomes, M4); docs/specs/item-summaries.md:82): At HEAD the branch's D283 (what the budget does not see of a batch) shares its id with a different D283 on origin/plan/birmingham-neighborhood-dates-in-2027. The plan says one of them must be renumbered before the second branch merges. All milestones are done, no milestone owns that step, and docs/specs/item-summaries.md cites `D283`. If both merge as they are, a reader of that citation cannot tell which row is meant.; evidence: `git show origin/plan/birmingham-neighborhood-dates-in-2027:docs/DEBT.md | grep -E '^\| D28'` printed D280, D281, D282 and `| D283 | Plan `birmingham-vote-links-stop-the-damage` is finished and merged and is still under `plans/active/`...`. The same grep over refs showed this branch holding D283, D284 and D285.
  important: The edited Budget bullet says /admin/ai shows the day, but the page has no day figure and omits batch cost [lenses: scope, data honesty] (docs/birmingham/04-ai-summaries.md:41): M1 rewrote the bullet to say the day's cost is `ai_runs` plus ingested batches, and kept '`/admin/ai` shows the day.' right after the gate sentence. An operator would read the page as showing that combined figure. It shows a 7-day total and the last 20 runs, both from `ai_runs` only, so on a day a batch exhausts the budget the gates skip while the page shows no such spend.; evidence: `git diff c0a2772..21b95fa -- docs/birmingham` shows the new bullet ending 'When that cost reaches `AI_DAILY_BUDGET_USD`, the gate raises and the task logs a skip. `/admin/ai` shows the day.' `sed -n 1,75p src/docket/web/templates/admin/ai_panel.html` shows the KPIs '7-day cost' and 'Daily budget' and no day total. `ai_pipeline_summary` in src/docket/services/query.py selects SUM(cost_usd) FROM ai_runs over 7 days.
  minor: A split_votes payload stored before the fix can still break the city page until briefing_facts next runs [lens: data honesty] (src/docket/services/briefing.py:976): The D61 guard for splits is only in the recompute query. The page reads the stored `city_briefing_facts` payload, and a payload written by the old code for an undated split carries `meeting_date: "None"`, which `_disagreement_line` still passes to `_as_date`. After a deploy, such a city's front page keeps failing until the next `briefing_facts` run, and neither the plan nor the D285 operator checks mention running it.; evidence: Calling `briefing.disagreement` at head with a payload split whose meeting_date is "None" printed `ValueError Invalid isoformat string: 'None'`. grep of the plan for 'stored payload|stale|recompute' shows only the authoring trial and the test description, no deploy step.
  Declined: A `split_votes` payload stored before the deploy could still hold the text `None` and break the page until `briefing_facts` recomputes it: declined because it needs a split vote on an undated meeting already in production, which was not observed, and the next recompute clears it; A reader city with zero listed meetings and a failing Minutes file would count as not ingested: declined as a contrived combination that was not observed and that follows the plan's stated rule of no meeting plus an error; The `D283` row id is also used on another plan branch: declined because the plan's Surprises and M4 outcome already record that it must be renumbered before merge; `_today_spend`'s day boundary depends on the session time zone, so the new batch tests might fail outside UTC: declined because tests/conftest.py sets `PGTZ=UTC` and the production side is recorded in D283; The new and neighbouring tests might fail or be unable to fail: the six touched and related test files gave `179 passed` with rc=0 on a `correctness` database, and the assertions read concrete values, pings and messages (the removal files were not re-run by this review); Other queries behind the city page might still raise on an undated meeting: the ones read either filter `meeting_date` with `IS NOT NULL` or `>=`, or check for None before `_as_date`; The edit to tests/integration/test_migration_013.py is outside Plan of Work, but the plan records it as an M1 Decision Log entry with its reason and a dated sentence on D38; The removals beyond those listed (two in M2, three in M4) and the two extra assertions in the disagreed-door test are recorded in the Decision Log or Surprises; The M4 claim 'No assertion was added after ce10c89' could be read as contradicted by f0c7204 adding a second expected WARNING line to an existing test, but Plan of Work says that restatement goes in the code commit; README.md still says the budget is enforced before any API call, but the plan records it as an M1 Surprise left on purpose and D283 (2) holds the gap; The extra test-support sentence about add_undated_meeting in docs/specs/city-page.md was not asked for, but it is a one-line accurate note on the helper the plan asked for; Evidence figures that can be checked from the commits held: the four removals files' sha256 prefixes and removal counts match the plan, the cited commit ids exist, verify durations fit the commit timestamps, every commit changes the plan file, Progress texts are unchanged since authoring, and tools/check-plans passed; The six test files of the four milestones passed at HEAD on a private database (179 passed), so no acceptance on the final state was found unmet; I did not rerun tools/removal-check or ./tools/verify, and did not reproduce the failing-before runs; The city page passes over undated meetings without logging them: it is the recorded D61 decision, matches the existing guards in _LAST_MEETING_SQL and _NEXT_MEETING_SQL, and city-page.md states it; The 'Every recorded vote since ... was unanimous' line could ignore a split on an undated meeting: an undated split cannot be placed in the window, the exclusion is the recorded D61 decision, and no real undated row was observed; A batch's cost counts only when ingested, is unchecked before submit and is missing from the /admin/ai total: the plan's Decision Log records this and row D283 carries it; A Granicus or CivicClerk listing that is readable but empty counts as ingested: the plan's Decision Log deliberately treats a visit with no meeting and no error as ingested (the swallowed-fetch case is kept as a separate finding); ingest_all discards a partially successful city's errors without a summary line: ingest_municipality logs the agenda, vote, meeting-type and hearing errors itself, and the diff does not change that path; The new Stage 2 ValueError for a missing city_id could drop items silently: it raises before anything is sent and the only production item builder now sets city_id.
  Rationale: the design's closing sequence writes the panel's findings into the plan so they are read with it, and halts before the pull request when a finding is severe.
  Date/Author: 2026-12-29, review panel (cycle-run), from the three panel reports.

- Decision (operator, 2026-12-29): the review record's one severe and two important findings are answered on this branch, as two more milestones (M5, M6), run locally with `/cycle-run`, before the pull request (#239, a draft) is merged.
  Rationale: the review halted `cycle-run` at its gate with `D177` recorded as paid while a total outage could still ping success. The operator's words, in the session that revised this plan: "lets add to the plan and run locally".
  Date/Author: 2026-12-29, Darrell Nance (operator), recorded by Claude under `skills/plan-author/SKILL.md`.

- Decision (revision, M5's design): the listing raises only when no archive page at all could be read; when some pages were read and some were not, it returns what it read and warns, as today.
  Rationale: Homewood's listing is eleven archive pages, one per body. One page down is the same case decision `0173` already settled for one city of several: it must not turn the check red and hide a total failure. A listing with every page unread is the case the review found, and it is the only one that makes the city "ingested" with nothing read. The alternative, raising when any page failed, would drop the ten bodies that were read. The cost, that one body's page can fail for days under a green check, goes on the partial-failure debt row (the row M4 added).
  Date/Author: 2026-12-29, plan author (Claude), revision.

- Decision (revision, M5's design): a page that answers 200 and holds no PDF link is a page that was read, and a listing made only of such pages returns no meeting and does not raise.
  Rationale: the same line M4 drew for every adapter (a clean visit that found no meeting counts as ingested), which the review record lists as deliberate. Telling a redesigned page from an empty one is not this plan's work.
  Date/Author: 2026-12-29, plan author (Claude), revision.

- Decision (revision): the review's minor finding (a `split_votes` payload stored before the deploy) stays declined as the review record declined it, and M6 adds one clause to the operator's debt row naming the `briefing_facts` run that rewrites stored payloads.
  Rationale: no such row was observed, the next run clears it, and the operator should know which run that is.
  Date/Author: 2026-12-29, plan author (Claude), revision.

- Decision (M5 session): the starting `./tools/verify` was made, though the plan holds a passing run at `0ceaca9` and `git status --short` and `git diff --stat 0ceaca9 HEAD -- . ':(exclude)plans'` both printed nothing.
  Rationale: that run was made on another machine (a four-core cloud session); this session is on the development machine, whose PostgreSQL is a different server. A run here costs 111 seconds and makes the closing run comparable with it.
  Date/Author: 2026-12-29 UTC, M5 session (Claude).

- Decision (M5 session): a listing with no archive page configured keeps returning no meeting; one test beyond the five Plan of Work names pins it, and the removals file holds six removals, three beyond the three listed (the empty-configuration guard, the last error in the message, and the `Failed to fetch` warning staying).
  Rationale: the first Surprise of M5. Leaving the guard out would change what an empty configuration does, by accident and with an `IndexError` as its message; a guard no test fails without is a rule nothing holds. The other two removals are clauses the plan states (the message "with the last error", the warning "which stays") that none of the three listed removals takes out alone.
  Date/Author: 2026-12-29 UTC, M5 session (Claude).

- Decision (M5 session): the integration test also asserts that eleven pages were asked for.
  Rationale: it shows the test met Homewood's seeded configuration and not an adapter with one page; the revision's own observation was 11 calls.
  Date/Author: 2026-12-29 UTC, M5 session (Claude).

- Decision (M6 session): the starting `./tools/verify` was not made; the plan's passing run at `b5291c9` (M5's closing run, made on this machine) is read in its place.
  Rationale: `skills/plan-execute/SKILL.md` allows it when nothing but the plan differs from the tree that run measured. At `2d908e5`, `git status --short` printed nothing and `git diff --stat b5291c9 HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-29 UTC, M6 session (Claude).

- Decision (M6 session): the debt row this plan numbered `D283` is now `D286`. Every earlier entry of this file that says `D283` of this branch (the M1 decision and evidence, the M1 and M4 outcomes, the M4 Surprise, the review record, the revision's Context) means the row that is now `D286`; `D283` is left to the row of `origin/plan/birmingham-neighborhood-dates-in-2027`. The row was also moved below `D285` so the register stays in number order.
  Rationale: the rule of Plan of Work M6, one above the highest number printed. After `git fetch -q origin` (exit 0), `gh pr list --state open --json headRefName,number` named five branches: `docs/heading-links-record` (#240), `plan/four-debts-before-the-big-jobs` (#239), `plan/birmingham-neighborhood-dates-in-2027` (#238), `plan/birmingham-vote-linking-pilot` (#237), `docs/reread-runbook-record` (#235). The highest row number per ref, by the command Plan of Work gives: `origin/main` (`c0a2772`) 275; `origin/docs/heading-links-record` (`4ced344`) 275; `origin/docs/reread-runbook-record` (`b41e087`) 265; `origin/plan/birmingham-neighborhood-dates-in-2027` (`0a25f32`) 283; `origin/plan/birmingham-vote-linking-pilot` (`195ec2e`) 279; this branch (`2d908e5`) 285, and `origin/plan/four-debts-before-the-big-jobs` (`268c93a`, behind the local branch) 285. The same command over every other local and `origin` branch printed nothing above 279. The highest is 285, this branch's own, so the number is 286. `git grep -n D286` printed nothing before the edit.
  Date/Author: 2026-12-29 UTC, M6 session (Claude).

## Outcomes & Retrospective

As authored on 2026-12-29 UTC, nothing has been executed and there is no outcome to report. The closing entry compares the result with Purpose above and says, for each of the four rows, which test shows it paid; it also says plainly that `D234` (d) and (e), which concern a Stage 2 batch, still stand.

M1, 2026-12-29 05:57Z: `D232` is paid. `tests/unit/test_today_spend.py` shows it (its batch test and its `run_once` test failed before the change). What the budget still does not see of a batch is row `D283`. Three rows remain. Nothing was run on production.

M2, 2026-12-29 06:18Z: `D230` is paid. `TestStage2BadgeList` in `tests/unit/test_batches.py` shows it (all but its `(none)` test failed before the change). What the missing list did to the badges of rows batches already wrote was not measured. `D234` (d) and (e) still stand before the next Stage 2 batch. Two rows remain, `D61` and `D177`. No batch was submitted and nothing was run on production.

M3, 2026-12-29 06:42Z: `D61` is paid, the split-vote road included. The five tests named in Plan of Work M3 show it (all failed before the change). `D59`, `D60` and `D62` stand. One row remains, `D177`. Nothing was run on production.

M4, 2026-12-29 07:04Z: `D177` is paid. The new tests of both tasks in `tests/unit/test_worker_tasks.py` show it (nine of the ten failed before the change). A city that fails beside others that are ingested stays under a green check (`D284`); the operator's checks are `D285`. All four rows of Purpose are now paid; the closing retrospective and the move to `plans/completed/` are the retro stage's. Before the pull request merges, the `D283` collision in Surprises needs a renumbering. No ingest was run against a city's site and nothing was run on production.

Correction, 2026-12-29 (revision, after the review record): the M4 line above says `D177` is paid. The closing review showed it was paid for every adapter but Homewood's: `GenericCMSAdapter.list_meetings` returns an empty list when no archive page can be read, so that city counted as ingested and `ingest_all` pinged success with every city's site down. As revised on 2026-12-29, M5 and M6 are open and nothing of them has been executed.

M5, 2026-12-29: the gap the correction above names is closed. With every archive page of Homewood unread, `ingest_municipality("homewood")` now returns no meeting and the error `Failed to scrape meetings: no archive page could be read (...)`, and `_city_was_ingested` is False for it; `tests/integration/test_ingest_unreadable_listing.py` shows it, and it and the two raising tests of `TestListMeetingsUnreadArchives` failed before the change. Not observed: `ingest_all` itself run with every city's site down, the review's own scenario; M5's tests stop at `_city_was_ingested`, and M4's tests show what `ingest_all` does with a city that fails it. One archive page of eleven unread stays green (`D284`). M6 remains. No request was made to a city's site and nothing was run on production.

M6, 2026-12-29 15:21Z: the review's two important findings are answered. The row about what the budget does not see of a batch is `D286`, a number no ref read held, in the register and in the two documents that cite it; the Budget bullet of `docs/birmingham/04-ai-summaries.md` says `/admin/ai` shows seven days and the budget from `ai_runs` only, with no day figure and no batch cost; the operator's row `D285` names the `briefing_facts` run. Not observed: the page itself was not rendered (the two labels, `7-day cost` and `Daily budget`, were read in `src/docket/web/templates/admin/ai_panel.html`); and the numbers are free only as of this session's fetch, so a branch pushed later can take `D286` again. No milestone is open. What remains is the closing sequence of `cycle-run` (a second review record), then the retro stage's closing entry and the move to `plans/completed/`. Nothing was run on production.

## Context and Orientation

The repository is a Python 3.10 application: a Flask website, a scheduled worker, and command-line tools over one PostgreSQL database. Work is done in this git worktree with its own `venv/`. `AGENTS.md` is the map; read it first.

Terms used below. A "batch" is a set of language-model requests sent together through Anthropic's Batches API at half price and collected later; `python -m docket.ai.cli --wave N --stage S` submits one and the worker's half-hourly `process_batches` task collects ("ingests") it. "Stage 2" is the step that writes an agenda item's headline and "why it matters" line. A "policy badge" is a label a city has chosen to track (Birmingham has four, such as `housing_stability`); the rows of `priority_badges_config` say which are enabled for which city. A "slug" is a short machine name (`birmingham`, `housing_stability`). The "daily budget" is the setting `AI_DAILY_BUDGET_USD` (default 10, `src/docket/config.py`). A "gate" is a place that reads the day's spend and refuses to start model work when it has reached the budget. "Healthchecks" is the outside monitoring service: each worker task sends it a `start` ping, then `success` or `fail`, and a failure or a missed ping pages the operator. A "door" is one section of a city's front page. The "throwaway database" is a database `tools/test-db` builds from the migrations for tests and drops afterwards; no test may run against any other.

All four rows were re-read against `origin/main` at `c0a2772` while authoring and are true as stated here.

### D232, the day's spend

`_today_spend(conn)` in `src/docket/ai/worker.py` (line 384) is:

        SELECT COALESCE(SUM(cost_usd), 0) FROM ai_runs
         WHERE started_at >= date_trunc('day', NOW() AT TIME ZONE 'UTC')

`ai_runs` (migration 012) holds one row per run of the worker's own paths, with `started_at TIMESTAMPTZ NOT NULL` and `cost_usd NUMERIC(10,4) NOT NULL DEFAULT 0`. `ai_batches` (migrations 013 and 018) holds one row per batch, with `cost_usd NUMERIC(10,4)` and `ingested_at TIMESTAMPTZ`, both NULL until `ingest_batch` in `src/docket/ai/batch_ingest.py` (line 452) runs `UPDATE ai_batches SET ingested_at = NOW(), cost_usd = %s WHERE id = %s`. That cost is the batch's own results plus the full-price live retry ingest makes for an answer that failed a check. The batch path writes no `ai_runs` row (the only writers are `_open_run` in `worker.py` and its callers in `src/docket/ai/transcripts/pipeline.py`, `cards.py`, `ab.py` and `scripts/backfill_ai_since.py`), so adding the batch table counts nothing twice.

Every reader of `_today_spend`, and what each does with a larger figure: `run_once` in `worker.py` (line 425) raises `BudgetExceededError`, which the `ai_items` and `ai_meetings` tasks log as a skip; `src/docket/ai/transcripts/pipeline.py` (line 303) and `src/docket/ai/transcripts/cards.py` (line 672) stop their loops; `src/docket/services/agenda_text.py` (line 836) prints it and stops its re-run; `src/docket/ai/cli.py` (line 79) prints the `Today's spend:` line. None needs a change. The consequence to know: on a day a costly batch is ingested, the daily model tasks skip until the next day. That is the budget working.

Tests that replace `_today_spend` with a stub (`tests/integration/test_worker_v3_dispatch.py`, `tests/integration/test_cards_stage.py`, `tests/unit/test_transcript_fitness.py`, `tests/services/test_agenda_text.py`) are untouched by a change to its body.

Prose that states the old rule, each an edit for M1: the comment at `src/docket/ai/rewrite.py` lines 697 to 699 ("which the daily budget does not read (D232)"); `docs/birmingham/04-ai-summaries.md`, the Budget bullet under "The fences" ("Every call records an `ai_runs` row ..."); `docs/specs/item-summaries.md`, the batch-path paragraphs (which gain the sentence) and the sentence "No batch is submitted on this path (`D230`, `D232`)" (which loses `D232`). Leave alone: `GOALS.md` ("every batch respects it" becomes true), `docs/runbooks/transcripts.md` and `docs/runbooks/transcripts-pipeline-map.md` (they say the budget is shared, which stays true), completed plans (history).

### D230, the batch request's badge list

`submit_batch(items, stage, wave)` in `src/docket/ai/batches.py` (line 213) builds each Stage 2 request with `build_stage2_request(item, facts)`. That function takes `enabled_policy_badges: list[str] | None = None` and passes `enabled_policy_badges or []` to `build_user_message` in `src/docket/ai/rewrite.py`, whose second line is `Available policy badge slugs: <slugs joined by ", ">`, or `(none)` for an empty list. The only caller of `submit_batch` is `run_wave` in `src/docket/ai/backfill_driver.py`, which gets its items from `iterate_pending_items` in the same file; that function's SELECT joins `meetings m` and yields `SimpleNamespace` objects with `id`, `title`, `description`, `sponsor`, `dollars_amount`, `topic`, `is_consent`, `meeting_date`, `city_name`, and no city id. The live path calls `list(get_enabled_policy_slugs(item.city_id))` (`src/docket/ai/pipeline.py`, line 292) and so does the ingest retry (`src/docket/ai/batch_ingest.py`, line 290). `get_enabled_policy_slugs(city_id)` in `src/docket/services/badges.py` returns a tuple of slugs in slug order and is wrapped in `lru_cache`; a test that changes `priority_badges_config` must call `docket.services.badges.cache_clear_for_city(city_id)` before and after.

In the throwaway database migration 013 enables four policy badges for Birmingham and none for any other city, and seeds the policy templates (`housing_stability` among them), so a test can enable one for its own city with `INSERT INTO priority_badges_config (city_id, template_slug, enabled) VALUES (<id>, 'housing_stability', TRUE)`.

`tests/unit/test_batches.py` has the helpers `make_item`, `make_facts` and `_insert_meeting_and_item` (which creates the city `test_batches_muni`), and three existing Stage 2 submit tests that build items with `make_item` (`test_submit_batch_items_have_correct_custom_ids`, `test_stage2_skips_items_without_facts_and_records_only_submitted_count`, `test_submit_batch_raises_when_all_items_skipped`). `make_item` gains the default `'city_id': 0`, a city no row has, so those tests keep passing with a message that reads `(none)`.

### D61, a meeting with no date on the city page

`meetings.meeting_date` is nullable. `src/docket/services/briefing.py` builds the doors of `/al/<slug>/`. `_as_date(value)` (line 464) returns a date for a date, a datetime or an ISO string and raises `ValueError` for None. Three queries can hand it one, because PostgreSQL sorts NULL first under `ORDER BY ... DESC`:

`_PRIORITY_LATEST_SQL` (line 1049), the newest item carrying a policy badge, used by `topics_door` through `_example`. `_SAID_MEETING_SQL` (line 1305), the newest visible meeting with a public transcript, used by `said_at_the_meeting`. And `_SPLIT_VOTES_SQL` (line 202), whose `splits` subquery (`FROM chosen c WHERE c.nays > 0 OR c.abstentions > 0 ORDER BY c.meeting_date DESC, c.id DESC LIMIT %s`) feeds `recompute_city_facts`, the function the worker's `briefing_facts` task calls to store a payload in `city_briefing_facts`; that function turns each date into text with `str()`, an undated split becomes the text `None`, sorts as inside the window, and `disagreement` later hands it to `_as_date` through `_disagreement_line` (line 916).

Queries in the file that need no change, each checked: `_LAST_MEETING_SQL` and `_NEXT_MEETING_SQL` already carry `mt.meeting_date IS NOT NULL`; `_BUSIEST_TOPICS_SQL` and `_MONEY_ITEMS_SQL` compare `meeting_date >=` a bound, which a NULL fails; `_BRIEFING_MEETINGS_SQL` orders `NULLS LAST` and `list_briefing_meetings` prints an empty date; `_MEETING_SPLITS_SQL` reads the votes of the meeting `_LAST_MEETING_SQL` chose, which has a date; `_NEWEST_SOURCE_URL_SQL` selects no date; `_MEMBER_COUNTS_SQL` and the `votes_in_window` count compare `meeting_date >=`. The authoring trial's `plain` case (an undated meeting with one item that has an amount) answered 200.

The tests: `tests/web/test_city_briefing.py` renders `/al/birmingham/` through the Flask test client after `tests/support/briefing_seed.py` seeds Birmingham (`seed(conn, **options)` returns ids such as `municipality_id`, `past_meeting_id`, `items`; `cleanup(conn)` deletes every meeting whose title begins `BRIEFING_TEST_`; `clear_caches()` empties the page's caches). The fixture `seeded` seeds and cleans up; `facts` also runs `recompute_city_facts`. The seed's private helpers `_insert_meeting`, `_insert_item`, `_insert_badge`, `_insert_transcript`, `_insert_vote`, `_roster` and `_cur` take a cursor and are what the new helper uses. Seeded item A carries `blight_accountability`; no seeded item in the default seed carries `housing_stability`. `tests/services/test_briefing_facts.py` tests `recompute_city_facts` on the same seed.

The app under test has `TESTING` on, so a failing page raises the `ValueError` into the test instead of answering 500; that is how the new tests fail before the fix.

### D177, the ingest pings

`src/docket/worker/tasks.py`: `_safe_run(task_name, fn)` pings `start`, runs `fn`, pings `success`, or on any exception logs it and pings `fail` with the traceback; it never re-raises. `_do_ingest_all` (line 68) loops `active_slugs()` and calls `ingest_municipality(slug)`, logging `ingest failed for <slug>` on an exception. `_do_ingest_afternoon` (line 80) returns at once with an INFO line when `config.AFTERNOON_INGEST_SLUGS` is empty; otherwise, for each configured slug, it logs a WARNING `ingest_afternoon: <slug> is not an active municipality; skipped` for a name that is not active, logs `ingest failed for <slug>` on an exception, and otherwise logs `ingest_afternoon <slug>: found=... errors=<n>` at INFO. Both then return normally, so `_safe_run` pings success whatever happened. `ingest_municipality` (`src/docket/services/ingest.py`) returns an `IngestResult` with `meetings_found`, the insert and update counts, and `errors: list[str]`; see the second Surprise for when it returns instead of raising.

`tests/unit/test_worker_tasks.py` holds the tests of both tasks and the helper `_ingest_result(**counts)` (a `MagicMock` with `meetings_found=7` and `errors=[]` by default). Three existing tests change, and Plan of Work says how.

Prose that states today's behaviour, each an edit for M4: `docs/runbooks/cron-worker.md`, the **Note** under "When a Healthchecks alert fires" and the two table rows for `ingest_all` and `ingest_afternoon` ("per-city failure isolation"); `docs/specs/operations.md`, the afternoon-pass paragraph (after "The task's Healthchecks variable is `HEALTHCHECK_INGEST_AFTERNOON_UUID`"). Leave alone: `docs/decisions/0115-...md` (a dated record; the new record cites it), `docs/birmingham/07-operations.md` (its sentence that the wrapper pings at start, success and failure stays true), the docstring reference in `src/docket/services/city_calendar.py`.

### Debt rows these edits pass by

For every file the plan edits the register was searched for the file's path and bare name. Paid: `D232`, `D230`, `D61`, `D177`. Tripped and re-deferred with a dated sentence on the row (Decision Log): `D8` (its Where column lists the three sites where `ai/` imports `docket.services.badges`; M2 adds a fourth, and its trigger, "next change to badge policy", is not this); `D234` (trigger: "the next plan that touches one of the named files mends the faults in that file"; M2 touches `src/docket/ai/batches.py`, which carries faults (d), a batch built across Chicago midnight can store the wrong voice, and (e), the prompt version sent is recorded nowhere on the batch; both need a stored value per batch, a design of their own; in `src/docket/ai/rewrite.py`, which M1 touches in a comment, the row's faults (a) and (b) are already mended); `D59` (trigger: "when the topic or category queries next change, apply the predicate in all of them at once"; M3 changes `_PRIORITY_LATEST_SQL`, but adds a date guard, not the cancelled-meeting predicate); `D60` and `D62` (overdue rows that fire on any touch of `briefing.py`: five sentences of copy and two small defects); `D34` and `D46` (overdue rows that fire on any touch of `src/docket/worker/tasks.py`: `os.environ` reads and the duplicated calibration queries).

Not tripped, with the words of each trigger: `D65` ("the next plan touching each task moves its SQL into a service function": neither ingest task holds a statement since `active_slugs()` moved to the service, and M4 adds none); `D83` (touching `is_cancelled_title`); `D49` (a change to the rewrite tool schema); `D75` (a touch of `door_disagreed.html`); `D218`, `D259`, `D121`, `D111`, `D36`, `D41`, `D9`, `D73` (each names one of these files as a place, with a trigger about something else). `D18`, `D48` and `D64` are Railway variables and Healthchecks steps for the operator and are out of scope by the operator's word.

Identifiers. A decision number or a debt id is taken by the session that writes it, by this rule: the lowest number above every one spent on `origin/main` and on every other branch the session can see (`git branch -a`), with the readings recorded in the plan. Observed at authoring on 2026-12-29 UTC, and stale by the time a session reads this: `origin/main` held decisions to `0167` and debt ids to `D275`; the open pull request #237 (`origin/plan/birmingham-vote-linking-pilot`) held `0170` and `D279`; the local branch `plan/birmingham-neighborhood-dates-in-2027`, another run still closing on this machine, held `0171` and `D282`. A milestone session does not touch that other worktree and does not reach outside the repository; the retro stage reads the open pull requests.

Work in flight. `plans/active/birmingham-vote-links-stop-the-damage.md` is on `main` with every milestone done; it and the two branches above change none of the files this plan edits (`git diff --stat origin/main...<branch> -- <the files>` printed nothing for each at authoring).

### The review's findings (M5, M6)

This subsection was added by the revision of 2026-12-29 and is all a session needs for M5 and M6 beyond the files it names.

`GenericCMSAdapter` (`src/docket/adapters/generic_cms.py`) is the adapter of Homewood, the one city that publishes PDFs on plain archive pages. Its `adapter_config` lists eleven archive pages (`archive_urls`, seeded by migration `004_expand_meeting_types.py`), and `list_meetings` fetches each with `requests.get(...)`, calls `raise_for_status()`, and collects the page's PDF links. The `try` around one page's fetch ends in `except requests.RequestException as e: logger.warning("Failed to fetch %s: %s", archive_url, e)`, after which the loop goes on; between pages it sleeps `self.delay` when there is more than one. Nothing counts the pages that failed, so with every page unread the method returns `[]`.

`ingest_municipality` (`src/docket/services/ingest.py`) wraps `adapter.list_meetings(since=since)` in `try/except Exception as e` and returns `IngestResult(slug, 0, 0, 0, 0, 0, [f"Failed to scrape meetings: {e}"])`. `_city_was_ingested(result)` in `src/docket/worker/tasks.py` (M4) is `result.meetings_found > 0 or not result.errors`. So a listing that raises is a city not ingested, and a listing that returns `[]` is a clean visit. The other adapters' listings (`granicus.py`, `civicclerk.py`) let a failed request rise; every `except` in `src/docket/adapters/` was read at this revision and Homewood's is the only listing that swallows one.

Observed at this revision, on a database built by `tools/test-db --suffix author` and dropped afterwards, with a scratch test that was deleted: under `patch("docket.adapters.generic_cms.requests.get", side_effect=requests.ConnectionError("network down"))` and `patch("docket.adapters.generic_cms.time.sleep")`, `ingest_municipality("homewood")` made 11 calls and returned `meetings_found 0`, `errors []`, and `tasks._city_was_ingested(result)` was `True`. The migrations seed Homewood, so an integration test needs no row of its own.

`tests/unit/test_generic_cms.py` holds one class of filename-date tests and no test of `list_meetings`. `grep -n "generic_cms" docs/DEBT.md` printed nothing at this revision: no debt row names the adapter's file.

Debt and decision numbers. On 2026-12-29 the highest debt row on `origin/main` was `D275` and the highest decision `0167`; `origin/plan/birmingham-neighborhood-dates-in-2027` (pull request #238) held rows up to `D283` and decisions up to `0171`; `origin/plan/birmingham-vote-linking-pilot` (#237) up to `D279` and `0170`; this branch holds `D283`, `D284`, `D285`, `0172` and `0173`. So this branch's `D283` is also #238's. The rule for a new number is the lowest above every one spent on `origin/main` and on any open pull request's branch at that moment, read after `git fetch -q origin`; the figure is never taken from this paragraph. This branch's `D283` is cited in `docs/DEBT.md` (its own row, and the operator's row `D285`) and in `docs/specs/item-summaries.md` (line 82 at this revision); `git grep -n D283 -- docs src README.md` printed those three lines and no other.

The Budget bullet of `docs/birmingham/04-ai-summaries.md` (line 41 at this revision) ends "`/admin/ai` shows the day." The page (`src/docket/web/templates/admin/ai_panel.html`, fed by `ai_pipeline_summary` in `src/docket/services/query.py`) shows a seven-day cost and the daily budget, both from `ai_runs` only, and no figure for the day; the debt row M1 added says so in its first clause.

## Plan of Work

Every milestone has the same shape: run `./tools/verify`; write the tests and commit them failing; make the change and commit it; write the removals file, commit it, run `tools/removal-check` on a clean tree; edit the documents and `docs/DEBT.md`; run `./tools/verify`; record what was observed in this file; tick the Progress line. Every commit also changes this plan file (decision `0037`: the judge refuses a commit that does not), so each commit carries at least a line of evidence here.

### M1, the day's spend (D232)

Create `tests/unit/test_today_spend.py`. Each of the first four tests works on one connection from `docket.db.db()` that it never commits and rolls back at the end, reads `_today_spend(conn)` before and after its inserts, and asserts on the difference, so rows other tests left in the database do not matter. `test_a_batch_ingested_today_is_in_the_days_spend` inserts an `ai_batches` row (`anthropic_batch_id` unique to the test, `stage` `'stage2'`, `wave` `'test'`, `item_count` 1, `status` `'ended'`, `cost_usd` 1.2345, `ingested_at` `NOW()`) and expects the spend to rise by 1.2345. `test_a_run_today_is_still_in_the_days_spend` inserts an `ai_runs` row (`started_at` `NOW()`, `stage` `'items'`, `model` `'test'`, `cost_usd` 0.5) and expects a rise of 0.5. `test_a_batch_ingested_on_an_earlier_day_is_not_in_the_days_spend` uses `ingested_at` `NOW() - INTERVAL '2 days'` (two days, to stay clear of the boundary whatever the session's time zone) and expects no rise. `test_a_batch_without_a_cost_adds_nothing` inserts one row with `ingested_at` NULL and `cost_usd` NULL and one with `ingested_at` `NOW()` and `cost_usd` NULL, and expects no rise and a `float`. The fifth, `test_run_once_refuses_when_a_batch_spent_the_budget`, commits an `ai_batches` row ingested now whose cost is `docket.ai.worker.AI_DAILY_BUDGET_USD + 1`, expects `run_once(stage="items", limit=1)` to raise `BudgetExceededError`, and deletes its row in a `finally`. Before the change the first and fifth fail and the others pass.

In `src/docket/ai/worker.py`, change the statement of `_today_spend` to the sum of two subselects with the same day boundary, each with its own `COALESCE(SUM(cost_usd), 0)`: the `ai_runs` one as it is, and `ai_batches` by `ingested_at`. Give the function a docstring that says what the day's spend is. Change nothing else in the file.

The removals file `tests/removals/four-debts-before-the-big-jobs/m1.json` names `tests/unit/test_today_spend.py` and removes, one at a time, at least: the `ai_batches` term; the day bound of the `ai_batches` term; the `ai_runs` term; the `COALESCE` of the `ai_batches` term.

Documents. Rewrite the comment in `src/docket/ai/rewrite.py` to say that batch ingest adds the retry to `ai_batches.cost_usd`, which the day's spend reads once the batch is ingested. In `docs/birmingham/04-ai-summaries.md` rewrite the Budget bullet: a call on the worker's paths records an `ai_runs` row; a batch's cost, its live retries included, is written to `ai_batches` when the batch is ingested; the day's cost is both; a batch therefore counts on the day it is ingested and after it is spent. In `docs/specs/item-summaries.md` add that sentence to the batch-path paragraph and drop `D232` from the sentence that cites it. Write a decision record under `docs/decisions/` (format: `docs/decisions/DECISION_FORMAT.md`) for the first decision of the Decision Log. In `docs/DEBT.md` delete the `D232` row and add one new row, with the next free id, whose Item holds three things: `/admin/ai`'s seven-day total (`query.ai_pipeline_summary` in `src/docket/services/query.py`) sums `ai_runs` only, so a batch's cost is missing from the page `GOALS.md` says shows the spend; nothing checks the budget before a batch is submitted or before a live retry inside `ingest_batch`, so a batch counts after it is spent; and the day boundary is UTC midnight only when the session's time zone is UTC (the evidence in Surprises). Its trigger: before the operator submits a batch whose expected cost is near the day's budget, or the next plan that touches `_today_spend` or `ai_pipeline_summary`.

### M2, the batch request's badge list (D230)

Tests, in `tests/unit/test_batches.py`. `test_a_yielded_stage2_item_carries_its_city_id`: seed with `_insert_meeting_and_item`, set the item `extracted`, and assert the item `iterate_pending_items(..., stage='stage2')` yields has `city_id` equal to the id of `test_batches_muni`. `test_stage2_batch_request_lists_the_citys_enabled_policy_badges`: the same seed with `extracted_facts` set (copy the facts dictionary the existing custom-id test uses) and one `priority_badges_config` row enabling `housing_stability` for the test city, `cache_clear_for_city` called after the insert; take the item from `iterate_pending_items`, call `submit_batch([item], 'stage2', 'wave2')` with `docket.ai.batches.anthropic.Anthropic` and `docket.config.ANTHROPIC_API_KEY` patched as the existing tests do, and assert that the one request passed to `messages.batches.create` has, in `params['messages'][0]['content']`, the line `Available policy badge slugs: housing_stability`, and that this is what `", ".join(get_enabled_policy_slugs(item.city_id))` gives. `test_stage2_batch_request_for_a_city_with_no_enabled_badge_reads_none`: the same with no config row; the line is `Available policy badge slugs: (none)`. `test_stage2_submit_refuses_an_item_with_no_city_id`: an item with facts and no `city_id` attribute raises `ValueError` and `messages.batches.create` is not called. Each test deletes its config row, its `ai_batches` row, its item, meeting and city, and clears the cache, in a `finally`. Before the change the first, second and fourth fail. Add `'city_id': 0` to `make_item`'s defaults.

Code. In `src/docket/ai/backfill_driver.py`, `iterate_pending_items`: add `m.municipality_id AS city_id` as the last column of the SELECT (after `muni.name AS city_name`), `city_id=r[9]` to the `SimpleNamespace`, and `.city_id` to the docstring's list of attributes. In `src/docket/ai/batches.py`, `submit_batch`, Stage 2 branch, after the facts are found: read `city_id = getattr(item, 'city_id', None)`; raise `ValueError(f"submit_batch: item {item.id} has no city_id; a Stage 2 request lists its city's policy badges")` when it is None; otherwise call `build_stage2_request(item, facts, list(get_enabled_policy_slugs(city_id)))`, importing `get_enabled_policy_slugs` from `docket.services.badges` inside the function as `_ingest_stage2_message` in `src/docket/ai/batch_ingest.py` does. Say in `submit_batch`'s docstring that a Stage 2 item must carry `city_id`. `build_stage2_request` itself does not change.

The removals file `m2.json` names `tests/unit/test_batches.py` and removes at least: the list passed to `build_stage2_request`; the refusal; `city_id` from the yielded item.

Documents. In `docs/specs/item-summaries.md`: the batch-path paragraph says the request names the city and lists its enabled policy badge slugs, as the worker's does; the bullet "The batch path's badge list ..." under "What is not built" is deleted; the parenthesis citing `D230` in "No batch is submitted on this path" goes. In `docs/DEBT.md`: delete `D230`; append to `D8` a dated sentence that this plan added a fourth site, `src/docket/ai/batches.py` (`submit_batch`), and re-deferred the row; append to `D234` a dated sentence that this plan touched `batches.py`, mended neither (d) nor (e), and re-deferred them, and that both still stand before the next Stage 2 batch.

### M3, a meeting with no date (D61)

Read `docs/PRINCIPLES.md` first; the rule that binds here is "source or silence".

Add one helper to `tests/support/briefing_seed.py`: `add_undated_meeting(conn, ids, *, badge: str | None = None, transcript: bool = False, split: bool = False) -> dict`. It inserts, for `ids["municipality_id"]`, a visible meeting with `meeting_date=None` whose title begins with `PREFIX`, one item on it (title beginning with `PREFIX`, a description and `dollars_amount` of 2,000,000 that pass the dollar check, `significance_score` 5), and then, as asked, an applied policy badge with that slug at confidence 0.9, a public transcript (`_insert_transcript(..., resolved_speaker=True)`), and a split vote of 8 to 1 linked to the item with `MEMBER_NAY` voting nay; it commits and returns `{"meeting_id", "item_id", "vote_id"}` (`vote_id` None without `split`). The authoring trial in Artifacts and Notes is this, inline.

Tests in `tests/web/test_city_briefing.py`, each using the `seeded` fixture, calling the helper, then `briefing_seed.clear_caches()`, then `_page(client)` (which asserts status 200). `test_topics_door_passes_over_a_badged_item_on_a_meeting_with_no_date`: `badge="housing_stability"`; the page answers and the topics door holds no link to `/al/birmingham/housing_stability/` (the priority's only item is undated, so it has no line) while the `blight_accountability` line still reads `1 item`. `test_said_door_quotes_the_newest_dated_meeting_past_an_undated_transcript`: `transcript=True` on the default seed; the door links to `/meetings/<past_meeting_id>/transcript/#t-1` and holds no link to the undated meeting. `test_said_door_is_absent_when_the_only_transcript_is_on_a_meeting_with_no_date`: `seeded` parametrized with `{"transcript": False}`, then `transcript=True` on the undated meeting; the page answers and has no `brf-door-said` section. `test_disagreed_door_passes_over_a_split_vote_on_a_meeting_with_no_date`: `split=True`, then `briefing.recompute_city_facts(seeded["municipality_id"])`; the page answers and holds no `#vote-<vote_id>` of the undated vote, while the seed's own split is still listed. In `tests/services/test_briefing_facts.py`, `test_split_votes_payload_leaves_out_a_vote_on_a_meeting_with_no_date`: after the helper with `split=True`, the payload's `splits` and `last_split` hold no entry whose `vote_id` is the undated vote's and no entry whose `meeting_date` is the text `None`. Before the change all five fail (four with `ValueError: Invalid isoformat string: 'None'`).

Code, in `src/docket/services/briefing.py`: add `AND mt.meeting_date IS NOT NULL` to the WHERE of `_PRIORITY_LATEST_SQL`; add `AND m.meeting_date IS NOT NULL` to the WHERE of `_SAID_MEETING_SQL`; in `_SPLIT_VOTES_SQL` make the `splits` filter `WHERE (c.nays > 0 OR c.abstentions > 0) AND c.meeting_date IS NOT NULL`. A one-line comment at each says a meeting with no date is passed over. Change nothing else: not the ORDER BY, not `_as_date`, not `_MEETING_SPLITS_SQL` (it shares `_SPLIT_ROW_COLUMNS` but has its own `splits` text).

The removals file `m3.json` names the five tests and removes each of the three guards alone.

Documents. In `docs/specs/city-page.md` add, to the paragraphs on the tracked priorities ("What they keep dealing with"), on "Said at the meeting", and on the `split_votes` payload of `briefing_facts`, that a meeting with no date is passed over. In `docs/DEBT.md`: delete `D61`; append to each of `D59`, `D60` and `D62` a dated sentence that this plan changed `briefing.py` (three date guards), took none of the row, and re-deferred it at the operator's word that the plan pays four rows only.

### M4, the ingest pings (D177)

Tests in `tests/unit/test_worker_tasks.py`, all with `active_slugs`, `ingest_municipality` and (for the afternoon) `config.AFTERNOON_INGEST_SLUGS` patched as the existing tests patch them. For `ingest_all`: `test_ingest_all_raises_when_every_city_raised` (two active cities, both raise; `_do_ingest_all()` raises `RuntimeError` whose message is `ingest_all: no city was ingested (2 of 2 not ingested: birmingham, mobile)`, and both were visited); `test_ingest_all_counts_a_city_that_read_nothing_as_not_ingested` (one city, result `meetings_found=0, errors=["Failed to scrape meetings: boom"]`; it raises, and an ERROR line reads `ingest read nothing for birmingham: Failed to scrape meetings: boom`); `test_ingest_all_counts_a_clean_visit_that_found_no_meeting` (`meetings_found=0, errors=[]`; no raise); `test_ingest_all_raises_when_no_city_is_active` (message `ingest_all: no city was ingested (no active municipality)`); `test_ingest_all_pings_fail_when_no_city_was_ingested` (through `tasks.TASKS["ingest_all"]()` with `health.ping` patched: the pings are `start` then `fail`, and the fail body holds `no city was ingested`); `test_ingest_all_pings_success_and_warns_when_one_city_of_several_failed` (Birmingham raises, Mobile returns `_ingest_result()`: pings `start` then `success`, and one WARNING line reads `ingest_all: 1 of 2 cities not ingested: birmingham`). For `ingest_afternoon`: `test_ingest_afternoon_raises_when_the_only_city_raised`; `test_ingest_afternoon_raises_when_every_configured_name_was_skipped` (the setting `("Birmingham",)`, the misspelling the retro of 2026-11-19 tried; message `ingest_afternoon: no city was ingested (1 of 1 not ingested: Birmingham)`); `test_ingest_afternoon_pings_fail_when_no_city_was_ingested`; `test_ingest_afternoon_warns_when_one_city_of_several_failed` (WARNING `ingest_afternoon: 1 of 2 cities not ingested: birmingham`, no raise). Before the change every one of these fails except `test_ingest_all_counts_a_clean_visit_that_found_no_meeting`.

Three existing tests are restated in the same commit as the code, because the new code reads the result and adds a line: `test_ingest_all_loops_active_municipalities` patches `ingest_municipality` with `return_value=_ingest_result()`; `test_ingest_all_continues_on_per_city_failure` has `maybe_fail` return `_ingest_result()` for Mobile; and `test_ingest_afternoon_skips_a_configured_city_that_is_not_active` expects two WARNING lines, the skip and then `ingest_afternoon: 1 of 2 cities not ingested: hoover`. `test_ingest_afternoon_continues_on_per_city_failure` asserts the ERROR and INFO lines only and passes unchanged beside the new WARNING. `test_ingest_afternoon_does_nothing_when_no_city_is_configured` and `test_ingest_afternoon_is_registered_and_safe_run_wrapped` pass unchanged: the empty setting is the off switch.

Code, in `src/docket/worker/tasks.py`. Add two small private helpers above `_do_ingest_all`. `_city_was_ingested(result) -> bool` returns `result.meetings_found > 0 or not result.errors`. `_close_ingest(task_name: str, visited: list[str], missed: list[str]) -> None` raises `RuntimeError(f"{task_name}: no city was ingested ({len(missed)} of {len(visited)} not ingested: {', '.join(missed)})")` when `missed` is as long as `visited`, and otherwise, when `missed` is not empty, logs `log.warning("%s: %d of %d cities not ingested: %s", task_name, len(missed), len(visited), ", ".join(missed))`. `_do_ingest_all` raises `RuntimeError("ingest_all: no city was ingested (no active municipality)")` when `active_slugs()` is empty; otherwise it keeps a `missed` list: a city that raised is logged as today and appended; a city whose result fails `_city_was_ingested` is logged with `log.error("ingest read nothing for %s: %s", slug, "; ".join(result.errors))` and appended; after the loop it calls `_close_ingest("ingest_all", slugs, missed)`. `_do_ingest_afternoon` keeps its early return for the empty setting; a skipped name, a city that raised, and a city that read nothing (the same ERROR line, after its existing INFO line) are each appended to `missed`; after the loop it calls `_close_ingest("ingest_afternoon", list(slugs), missed)`. Update both docstrings. No statement, no `os.environ` read and no other task changes.

The removals file `m4.json` names `tests/unit/test_worker_tasks.py` and removes at least: the raise in `_close_ingest`; the warning in `_close_ingest`; the read-nothing clause of `_city_was_ingested`; the append for a city that raised in each task; the append for a skipped name; the no-active-municipality raise.

Documents. In `docs/runbooks/cron-worker.md` rewrite the **Note** under "When a Healthchecks alert fires" to the new rule (red when no city was ingested, with the message in the alert body; green with a `not ingested` WARNING line when some were; green when a city returned meetings with an `errors=` count; the empty afternoon setting green by design) and drop its citation of `D177`; in the table rows of `ingest_all` and `ingest_afternoon` say the same in a clause. In `docs/specs/operations.md`, the afternoon-pass paragraph, add one sentence with the rule and a pointer to the runbook. Write a decision record for the two ping decisions of the Decision Log, citing `0115`. In `docs/DEBT.md`: delete `D177`; append to `D34` and `D46` a dated sentence that this plan changed `tasks.py` (the two ingest bodies), took neither, and re-deferred them; add a new row for the partial failure (a city can fail for days under a green check; trigger: a `not ingested` line naming the same city on two days running, or the operator wanting a check per city); and add a new row, trigger "the pull request of plan `four-debts-before-the-big-jobs` merges", that lists the operator's read-only checks of Validation and Acceptance in order and says none was run by a session.

### M5, an unread Homewood listing is a failed listing (D177, the review's severe finding)

Tests first, committed failing. In `tests/unit/test_generic_cms.py` add a class `TestListMeetingsUnreadArchives`. Every test patches `docket.adapters.generic_cms.requests.get` and `docket.adapters.generic_cms.time.sleep`, and builds the adapter as `GenericCMSAdapter("homewood", {"archive_urls": [...]})` with addresses under `https://example.invalid/`. `test_list_meetings_raises_when_no_archive_page_could_be_read`: two pages, `requests.get` raises `requests.ConnectionError("network down")` for both; `list_meetings()` raises `requests.RequestException` whose message begins `no archive page could be read (2 of 2 failed`, and both pages were asked for. `test_list_meetings_raises_when_the_only_page_answers_an_error_status`: one page whose response's `raise_for_status()` raises `requests.HTTPError("500 Server Error")`; it raises, with `(1 of 1 failed`. `test_list_meetings_returns_what_it_read_when_one_page_of_two_failed`: the first page raises `ConnectionError`, the second returns a response whose `text` is `<a href="/files/042726+Council+Agenda.pdf">AGENDA</a>`; no raise, one `RawMeeting` dated 2026-04-27, and one WARNING line beginning `Failed to fetch https://example.invalid/`. `test_list_meetings_returns_no_meeting_for_a_page_with_no_pdf_link`: one page, status fine, `text` `<p>nothing posted</p>`; it returns `[]` and does not raise. In a new file `tests/integration/test_ingest_unreadable_listing.py`, `test_an_unreachable_homewood_is_not_ingested`: under the same two patches with `ConnectionError("network down")`, `result = ingest_municipality("homewood")` has `meetings_found == 0`, `result.errors[0]` begins `Failed to scrape meetings: no archive page could be read (`, and `tasks._city_was_ingested(result)` is `False`. On the commit that adds them the two raising tests and the integration test fail, and the one-of-two and the no-link tests pass (they state behaviour that already holds and that the change must keep).

Code, in `GenericCMSAdapter.list_meetings` only. Keep a list of the pages that failed, appended to in the existing `except requests.RequestException` beside the warning, which stays. After the loop and before the links are grouped, when that list is as long as `self.archive_urls`, raise `requests.RequestException(f"no archive page could be read ({k} of {n} failed; last: {e})")` with the last error. Say in the method's docstring that a listing with no page read raises, that one with some pages read returns what was read, and why (decision `0173`'s rule for a city). No other method, adapter, or file under `src/` changes; `ingest_municipality` and `tasks.py` already do the right thing with a listing that raises.

The removals file `tests/removals/four-debts-before-the-big-jobs/m5.json` names both test files and removes at least: the raise (its condition made `False`); the append in the `except` (so no page is ever counted as failed); and the comparison made "any page failed" (`if failed:`), which the one-of-two test fails.

Documents. In `docs/runbooks/cron-worker.md`, in the **Note** under "When a Healthchecks alert fires", add that Homewood's listing counts as not read when none of its archive pages could be read, and that some pages unread is a `Failed to fetch` WARNING under a green check. In `docs/DEBT.md`, append to the partial-failure row M4 added (`D284`) a dated sentence that the same holds inside Homewood's listing, one archive page of eleven, with `src/docket/adapters/generic_cms.py` named. Decision `0173` is not edited: its rule for a city is unchanged, and this milestone makes Homewood's adapter meet it. In this plan's Outcomes, write beneath the correction of 2026-12-29 what M5 observed.

### M6, the review's two important findings

The debt number. Run `git fetch -q origin`, then read the highest row number over `origin/main` and every open pull request's branch (`gh pr list --state open --json headRefName` names them) and this branch, with, per ref, `git show <ref>:docs/DEBT.md | grep -o '^| D[0-9]* ' | grep -o '[0-9]*' | sort -n | tail -1`. The new number is one above the highest printed. Record each ref and what it printed. Change this branch's `D283` to that number at every place `git grep -n D283 -- docs src README.md` prints (at this revision: its own row and the operator's row `D285` in `docs/DEBT.md`, and `docs/specs/item-summaries.md`). In this plan file, earlier entries are not reworded: add one Decision Log entry giving the old and the new number, so a reader of an earlier entry that says `D283` is told what it became.

The Budget bullet. In `docs/birmingham/04-ai-summaries.md` replace the sentence "`/admin/ai` shows the day." with one that says what the page shows: the last seven days' cost and the daily budget, from `ai_runs` only, with no figure for the day and no batch cost, citing the renumbered row.

The operator's row. Append to `D285` one clause: after the deploy, the next `briefing_facts` run rewrites each city's stored payload, and until it has run a payload written by the old code is what the city page reads.

No file under `src/` or `tests/` changes in M6, so it has no removals file.

## Concrete Steps

All commands run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/four-debts-before-the-big-jobs`, with its own `venv/`. Never run bare `pytest`: `tests/conftest.py` refuses any database not named `docket_test_*`.

Start and end of every milestone:

        ./tools/verify

Expected, on the last two lines (the seconds vary; about 106 on this machine, budget 480):

        verify: <N>s of the 480 s budget (AGENTS.md Commands).
        verify: all 7 checks passed in <N>s.

A second run started while one is running in this checkout is refused with exit 3; wait for the first. Not run whole at authoring: an accidental start was cut off during the database build, and the database it left was dropped with `tools/test-db --drop`.

The new tests by hand, on a database of their own (replace `m1` and the paths per milestone):

        DATABASE_URL=$(tools/test-db --suffix m1 2>/dev/null) venv/bin/python -m pytest tests/unit/test_today_spend.py -q -p no:cacheprovider -rfE > "${TMPDIR:-/tmp}/four-debts-m1.txt" 2>&1; rc=$?; tools/test-db --drop --suffix m1; echo "pytest exit $rc"; tail -5 "${TMPDIR:-/tmp}/four-debts-m1.txt"

Record the exit status and the summary line, once on the commit that holds the tests failing and once after the change. This form was run at authoring with `--suffix author` on the scratch test (its output went through `grep` to the terminal, not to a file); it built the database, ran, dropped it, and exited 0.

The paths per milestone: M1 `tests/unit/test_today_spend.py`; M2 `tests/unit/test_batches.py`; M3 `tests/web/test_city_briefing.py tests/services/test_briefing_facts.py`; M4 `tests/unit/test_worker_tasks.py`. M5 `tests/unit/test_generic_cms.py tests/integration/test_ingest_unreadable_listing.py`; M6 has no tests of its own. The by-hand form was run again at the revision of 2026-12-29 with `--suffix author` on a scratch integration test (output to a file, exit status printed): it built the database, ran, printed `pytest exit 1` for the scratch test's deliberate failure, and dropped the database.

The removal check, after the removals file is committed and the tree is clean:

        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m1.json; echo "exit $?"

Expected: a first line beginning `removal-check: commit <sha> tree clean | removals tests/removals/four-debts-before-the-big-jobs/m1.json sha256 ...`, one line per removal, and a last line of the shape `removal-check: <n> tried: <n> failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, then `exit 0`. Run at authoring before the file existed, the command printed `removal-check: refused file: tests/removals/four-debts-before-the-big-jobs/m1.json: cannot be read (No such file or directory).` and exited 2. The file is one JSON object with `tests` (a list of paths or test ids) and `removals` (a list of objects with `label`, `file`, `find`, `replace`); `docs/specs/operations.md`, Tests ("The removals file and the lines"), has every key, and `tests/removals/birmingham-vote-links-stop-the-damage/m1.json` is an example. A removal reported `survived` gets an assertion in a named test, or a `survives` reason in the file and a Surprises entry.

The debt rows, after each milestone's edit (each counts lines of `docs/DEBT.md` that begin with the row, and prints 0):

        grep -c '^| D232 |' docs/DEBT.md
        grep -c '^| D230 |' docs/DEBT.md
        grep -c '^| D61 |' docs/DEBT.md
        grep -c '^| D177 |' docs/DEBT.md

Each printed 1 at authoring. The plan check, which `./tools/verify` also runs:

        tools/check-plans

## Validation and Acceptance

A milestone is accepted when all of these were run in this worktree and observed, and are recorded in this file with the command and what it printed.

M1. `./tools/verify` passes at the start and at the end. On the commit that adds `tests/unit/test_today_spend.py` the by-hand run fails `test_a_batch_ingested_today_is_in_the_days_spend` and `test_run_once_refuses_when_a_batch_spent_the_budget` and passes the other three; after the change all five pass. `tools/removal-check tests/removals/four-debts-before-the-big-jobs/m1.json` exits 0 with every removal failed or accepted. `grep -c '^| D232 |' docs/DEBT.md` prints 0, and the new row and the decision record exist with the numbers taken by the rule in Context.

M2. The same two verify runs. On the commit that adds the tests, `test_a_yielded_stage2_item_carries_its_city_id`, `test_stage2_batch_request_lists_the_citys_enabled_policy_badges` and `test_stage2_submit_refuses_an_item_with_no_city_id` fail; after the change every test in `tests/unit/test_batches.py` passes, the `(none)` test included. `tools/removal-check` exits 0 on `m2.json`. `grep -c '^| D230 |' docs/DEBT.md` prints 0, and `D8` and `D234` each carry the dated sentence.

M3. The same two verify runs. On the commit that adds the tests the five named tests fail; after the change they pass with every other test of the two files. `tools/removal-check` exits 0 on `m3.json`, whose three removals are the three guards. `grep -c '^| D61 |' docs/DEBT.md` prints 0, and `D59`, `D60` and `D62` each carry the dated sentence.

M4. The same two verify runs. On the commit that adds the tests every new test but `test_ingest_all_counts_a_clean_visit_that_found_no_meeting` fails; after the change every test in `tests/unit/test_worker_tasks.py` passes. `tools/removal-check` exits 0 on `m4.json`. `grep -c '^| D177 |' docs/DEBT.md` prints 0; `D34` and `D46` carry the dated sentence; the partial-failure row and the operator's row exist.

M5. The same two verify runs. On the commit that adds the tests, `test_list_meetings_raises_when_no_archive_page_could_be_read`, `test_list_meetings_raises_when_the_only_page_answers_an_error_status` and `test_an_unreachable_homewood_is_not_ingested` fail and the other two new tests pass; after the change every test of both files passes. `tools/removal-check` exits 0 on `m5.json`. The runbook's Note and the partial-failure row carry the new sentences.

M6. The same two verify runs. `git grep -n D283 -- docs src README.md` prints nothing; `grep -c '^| D<new> |' docs/DEBT.md` prints 1 for the number the rule gave, and the refs read and what each printed are recorded. `grep -c 'shows the day' docs/birmingham/04-ai-summaries.md` prints 0 (it printed 1 at this revision). `grep -c 'briefing_facts' docs/DEBT.md` is one higher than before the edit, both figures recorded.

The operator's read-only checks, after the pull request merges. No session runs these (a session's read of production is refused, and the operator's goal keeps production out of this plan); M4 copies them into the operator's debt row. None can change the design, since each fix is right for any count; each says whether the fault was live. They are run on the Legion, in the WSL terminal, in the main checkout of docket-pub, against production with the read-only connection the operator uses.

1. Batches and the spend: `SELECT id, stage, wave, status, item_count, cost_usd, submitted_at, ingested_at FROM ai_batches ORDER BY id DESC LIMIT 10;` and `SELECT count(*) AS batches, count(*) FILTER (WHERE ingested_at IS NOT NULL AND cost_usd IS NULL) AS ingested_without_cost FROM ai_batches;`. The design assumes nothing about the counts; a row ingested with no cost adds nothing to the spend.
2. The session's time zone: `SHOW timezone;`. `UTC` means the day turns at UTC midnight; anything else moves the turn by that zone's offset (the new debt row of M1).
3. Meetings with no date: `SELECT count(*) FILTER (WHERE meeting_date IS NULL) AS undated, count(*) FILTER (WHERE meeting_date IS NULL AND NOT is_hidden) AS undated_visible FROM meetings;`. A visible count above zero means a city page could have failed the day such a meeting got a badged item, a transcript or a split vote.
4. Enabled policy badges by city: `SELECT m.slug, count(*) FROM priority_badges_config c JOIN priority_badge_templates t ON t.slug = c.template_slug JOIN municipalities m ON m.id = c.city_id WHERE c.enabled AND t.kind = 'policy' GROUP BY m.slug ORDER BY m.slug;`. These are the cities whose batch requests change.
5. The worker's log, after the deploy the operator makes when convenient: `railway logs --service worker` searched for `ingest failed for`, `ingest read nothing for` and `not ingested`.

## Idempotence and Recovery

Every step can be repeated. The tests clean up the rows they insert, and the by-hand command drops its database whether pytest passed or not. `tools/removal-check` works on a temporary copy and never writes the working tree. There is no migration, no production statement and no deploy in this plan. If a session stops part way, the next reads Progress and the Decision Log, splits the open line in place if it must ("completed: X; remaining: Y", with a Decision Log entry), and goes on; a commit that holds failing tests is a normal intermediate state inside a milestone and is never the state a milestone ends in. If a leftover database blocks a run, `tools/test-db --drop` (and `--drop --suffix <s>`) removes this checkout's. Git hooks are never bypassed.

No milestone needs production, Railway, or a real `ANTHROPIC_API_KEY`. What a machine needs to run the plan: a PostgreSQL server that `DATABASE_URL` reaches with a role allowed to create databases, this checkout's `venv/`, and `tesseract` for the OCR tests inside `./tools/verify`. Whether a cloud environment has those was not checked at authoring.

## Artifacts and Notes

The authoring trial, kept so a session can reproduce the before state of M3. It was the file `tests/web/test_zz_authoring_trial.py`, deleted after the run; its output is in Surprises.

        import traceback
        import pytest
        from docket.db import db
        from docket.services import briefing
        from docket.web import create_app
        from tests.support import briefing_seed

        ITEM = {"item_number": "9", "title": briefing_seed.PREFIX + "Undated item",
                "description": "Agreement in the amount of $2,000,000.", "headline": "$2 million agreement",
                "dollars_amount": 2_000_000, "is_consent": False, "topic": "contracts", "significance_score": 5}

        def _try(label):
            app = create_app(); app.config["TESTING"] = True
            briefing_seed.clear_caches()
            with app.test_client() as c:
                try:
                    r = c.get("/al/birmingham/")
                    print(f"TRIAL {label}: status {r.status_code}")
                except Exception as e:
                    tb = traceback.extract_tb(e.__traceback__)
                    frames = [f"{f.filename.split('/')[-1]}:{f.lineno}:{f.name}" for f in tb if "docket" in f.filename][-4:]
                    print(f"TRIAL {label}: raised {type(e).__name__}: {e} via {frames}")

        @pytest.mark.parametrize("case", ["none", "badge", "transcript", "split", "plain"])
        def test_trial(case):
            with db() as conn:
                ids = briefing_seed.seed(conn)
                with briefing_seed._cur(conn) as cur:
                    mid = ids["municipality_id"]
                    if case != "none":
                        m = briefing_seed._insert_meeting(cur, mid, external_id="undated",
                                                          title=briefing_seed.PREFIX + "Undated", meeting_date=None)
                        item = briefing_seed._insert_item(cur, m, ITEM)
                        if case == "badge":
                            briefing_seed._insert_badge(cur, item, mid, "housing_stability", "policy", "llm", 0.9)
                        if case == "transcript":
                            briefing_seed._insert_transcript(cur, m, item, briefing_seed._roster(cur, mid), resolved_speaker=True)
                        if case == "split":
                            briefing_seed._insert_vote(cur, m, result="passed", yeas=8, nays=1, item_ids=[item],
                                                       roster=briefing_seed._roster(cur, mid),
                                                       positions={briefing_seed.MEMBER_NAY: "nay"})
                conn.commit()
            try:
                if case == "split":
                    briefing.recompute_city_facts(ids["municipality_id"])
                    print("TRIAL split: recompute ok")
                _try(case)
            finally:
                with db() as conn:
                    briefing_seed.cleanup(conn)
                briefing_seed.clear_caches()

It was run as `DATABASE_URL=$(tools/test-db --suffix author 2>/dev/null) venv/bin/python -m pytest tests/web/test_zz_authoring_trial.py -q -p no:cacheprovider -s`, followed by `tools/test-db --drop --suffix author`.

M1 evidence (milestone session of 2026-12-29 UTC, in `/home/user/docket-pub/.claude/worktrees/four-debts-before-the-big-jobs`, a four-core machine; the path in Concrete Steps is the authoring machine's).

        Start, at 5395534, before any edit: ./tools/verify
          verify: 371s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 371s.
        Failing test, the by-hand run of Concrete Steps with tests/unit/test_today_spend.py (output to the session scratchpad):
          FAILED tests/unit/test_today_spend.py::test_a_batch_ingested_today_is_in_the_days_spend
          FAILED tests/unit/test_today_spend.py::test_run_once_refuses_when_a_batch_spent_the_budget
          2 failed, 3 passed, 1 warning in 1.18s   (pytest exit 1)
        After the change to _today_spend, the same run:
          5 passed, 1 warning in 1.04s   (pytest exit 0)
        The removals file tests/removals/four-debts-before-the-big-jobs/m1.json (four removals) is committed; its run follows.
        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m1.json, first and last lines (exit 0):
          removal-check: commit ecfbb999d497 tree clean | removals tests/removals/four-debts-before-the-big-jobs/m1.json sha256 85ea4634226d | 4 removals | 1 test sets | timeout 300s
          removal-check: 4 tried: 4 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
        No assertion was added after the commit that holds the tests failing (0a53bc6).
        Documents: the comment in src/docket/ai/rewrite.py, the Budget bullet of docs/birmingham/04-ai-summaries.md, docs/specs/item-summaries.md, decision 0172, and docs/DEBT.md (D232 deleted, D283 added).
          grep -c '^| D232 |' docs/DEBT.md    printed 0
          grep -c '^| D283 |' docs/DEBT.md    printed 1
        First closing ./tools/verify, at 2be89e1: 1 of 7 checks failed in 276s (integration; see Surprises).
        The two tests alone, on a fresh database: 1 failed, 1 passed before the mend; 2 passed after it.
        Closing ./tools/verify, at 0548288:
          verify: 352s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 352s.
        For later milestones: the numbers spent here are decision 0172 and debt row D283.

M2 evidence (milestone session of 2026-12-29 UTC, same worktree and machine).

        Start, at efdd936, tree clean, before any edit: ./tools/verify
          verify: 327s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 327s.
        Failing tests, the by-hand run of Concrete Steps with tests/unit/test_batches.py, before any change under src/:
          FAILED ...::test_a_yielded_stage2_item_carries_its_city_id
          FAILED ...::test_stage2_batch_request_lists_the_citys_enabled_policy_badges
          FAILED ...::test_stage2_submit_refuses_an_item_with_no_city_id[missing]
          FAILED ...::test_stage2_submit_refuses_an_item_with_no_city_id[none]
          4 failed, 27 passed, 1 warning in 2.14s   (pytest exit 1)
        After the change to backfill_driver.py and batches.py, the same run:
          31 passed, 1 warning in 1.91s   (pytest exit 0)
        With tests/unit/test_backfill_driver.py beside it: 46 passed (pytest exit 0).
        The removals file tests/removals/four-debts-before-the-big-jobs/m2.json (five removals) is committed; its run follows.
        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m2.json, first and last lines (exit 0):
          removal-check: commit 728d482192aa tree clean | removals tests/removals/four-debts-before-the-big-jobs/m2.json sha256 12c26b7d3843 | 5 removals | 1 test sets | timeout 300s
          removal-check: 5 tried: 5 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
        No assertion was added after the commit that holds the tests failing (36f1ba0).
        Documents: docs/specs/item-summaries.md, and docs/DEBT.md (D230 deleted; a dated sentence on D8 and on D234).
          grep -c '^| D230 |' docs/DEBT.md    printed 0
          grep -c '^| D8 |' docs/DEBT.md      printed 1
          grep -c '^| D234 |' docs/DEBT.md    printed 1
        Closing ./tools/verify, at 33000e9, tree clean:
          verify: 346s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 346s.

M3 evidence (milestone session of 2026-12-29 UTC, same worktree and machine).

        Start, at 54edfcb, tree clean, before any edit: ./tools/verify
          verify: 427s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 427s.
        Failing tests, the by-hand run of Concrete Steps with tests/web/test_city_briefing.py and tests/services/test_briefing_facts.py, before any change under src/:
          FAILED tests/web/test_city_briefing.py::test_topics_door_passes_over_a_badged_item_on_a_meeting_with_no_date
          FAILED tests/web/test_city_briefing.py::test_said_door_quotes_the_newest_dated_meeting_past_an_undated_transcript
          FAILED tests/web/test_city_briefing.py::test_said_door_is_absent_when_the_only_transcript_is_on_a_meeting_with_no_date[seeded0]
          FAILED tests/web/test_city_briefing.py::test_disagreed_door_passes_over_a_split_vote_on_a_meeting_with_no_date
          FAILED tests/services/test_briefing_facts.py::test_split_votes_payload_leaves_out_a_vote_on_a_meeting_with_no_date
          5 failed, 83 passed, 1 warning in 30.11s   (pytest exit 1)
        The four web tests failed with ValueError: Invalid isoformat string: 'None'.
        After the three guards in src/docket/services/briefing.py, the same run:
          88 passed, 1 warning in 29.38s   (pytest exit 0)
        The removals file tests/removals/four-debts-before-the-big-jobs/m3.json (three removals) is committed; its run follows.
        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m3.json, first and last lines (exit 0):
          removal-check: commit 01e0b91561b1 tree clean | removals tests/removals/four-debts-before-the-big-jobs/m3.json sha256 22e725539b3b | 3 removals | 1 test sets | timeout 300s
          removal-check: 3 tried: 3 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
        No assertion was added after the commit that holds the tests failing (c93ee60); one test comment lost its citation of the closed row.
        Documents: docs/specs/city-page.md, and docs/DEBT.md (D61 deleted; a dated sentence on D59, D60 and D62).
          grep -c '^| D61 |' docs/DEBT.md    printed 0
        Closing ./tools/verify, at a0d10ef, tree clean:
          verify: 412s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 412s.

M4 evidence (milestone session of 2026-12-29 UTC, same worktree and machine).

        Start, at 5da08f2, tree clean, before any edit: ./tools/verify
          verify: 378s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 378s.
        Failing tests, the by-hand run of Concrete Steps with tests/unit/test_worker_tasks.py, before any change under src/:
          9 failed, 31 passed, 1 warning in 1.61s   (pytest exit 1)
        The nine are the new tests but test_ingest_all_counts_a_clean_visit_that_found_no_meeting, which passed.
        After the change to src/docket/worker/tasks.py, the three existing tests restated as Plan of Work says, the same run:
          40 passed, 1 warning in 1.51s   (pytest exit 0)
        The removals file tests/removals/four-debts-before-the-big-jobs/m4.json (ten removals) is committed; its run follows.
        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m4.json, first and last lines (exit 0):
          removal-check: commit 3ba544ea7bf2 tree clean | removals tests/removals/four-debts-before-the-big-jobs/m4.json sha256 e821cc9bf040 | 10 removals | 1 test sets | timeout 300s
          removal-check: 10 tried: 10 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
        No assertion was added after the commit that holds the tests failing (ce10c89).
        Documents: docs/runbooks/cron-worker.md, docs/specs/operations.md, decision 0173, and docs/DEBT.md (D177 deleted; a dated sentence on D34 and D46; D284 and D285 added).
          grep -c '^| D177 |' docs/DEBT.md    printed 0
          grep -c on the rows D34, D46, D284, D285    printed 1 each
        Closing ./tools/verify, at 0ceaca9, tree clean:
          verify: 327s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 327s.

M5 evidence (milestone session of 2026-12-29 UTC, in `/home/thinkdarrell/docket-pub/.claude/worktrees/four-debts-before-the-big-jobs`, the eight-core development machine).

        Start, at f693fa9, tree clean, before any edit: ./tools/verify
          verify: 111s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 111s.
        Failing tests, the by-hand run of Concrete Steps with --suffix m5 and tests/unit/test_generic_cms.py tests/integration/test_ingest_unreadable_listing.py, before any change under src/ (output to the session scratchpad):
          FAILED tests/unit/test_generic_cms.py::TestListMeetingsUnreadArchives::test_list_meetings_raises_when_no_archive_page_could_be_read
          FAILED tests/unit/test_generic_cms.py::TestListMeetingsUnreadArchives::test_list_meetings_raises_when_the_only_page_answers_an_error_status
          FAILED tests/integration/test_ingest_unreadable_listing.py::test_an_unreachable_homewood_is_not_ingested
          3 failed, 17 passed, 1 warning in 0.89s   (pytest exit 1)
        The one-of-two test and the no-link test are among the 17 that passed.
        After the change to GenericCMSAdapter.list_meetings, with one test added beside it (test_list_meetings_with_no_archive_page_configured_returns_no_meeting; Decision Log), the same run:
          21 passed, 1 warning in 0.80s   (pytest exit 0)
        Before that test and its guard were added, the change alone gave: 20 passed, 1 warning in 0.74s (pytest exit 0).
        The removals file tests/removals/four-debts-before-the-big-jobs/m5.json (six removals) is committed; its run follows.
        tools/removal-check tests/removals/four-debts-before-the-big-jobs/m5.json, first and last lines (exit 0):
          removal-check: commit cbd2e7c616de tree clean | removals tests/removals/four-debts-before-the-big-jobs/m5.json sha256 f30bc2f08a65 | 6 removals | 1 test sets | timeout 300s
          removal-check: 6 tried: 6 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
        Added after the commit that holds the tests failing (ccc2c37): one test, test_list_meetings_with_no_archive_page_configured_returns_no_meeting, in the code commit 3b9561c. No assertion of the five tests of ccc2c37 was changed.
        Documents: the Note of docs/runbooks/cron-worker.md and row D284 of docs/DEBT.md.
          grep -c 'no archive page could be read' docs/runbooks/cron-worker.md    printed 1
          grep -c 'generic_cms.py' docs/DEBT.md                                   printed 1 (0 at the revision)
        Closing ./tools/verify, at b5291c9, tree clean:
          verify: 118s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 118s.

M6 evidence (milestone session of 2026-12-29 UTC, same worktree and machine as M5).

        Start, at 2d908e5: ./tools/verify not made; M5's closing run at b5291c9 read in its place (Decision Log).
          git status --short                                        printed nothing
          git diff --stat b5291c9 HEAD -- . ':(exclude)plans'       printed nothing
        Before the edits:
          git grep -n D283 -- docs src README.md    printed three lines: docs/DEBT.md 192 and 194, docs/specs/item-summaries.md 82
          grep -c 'shows the day' docs/birmingham/04-ai-summaries.md    printed 1
          grep -c 'briefing_facts' docs/DEBT.md                         printed 5
        The refs read and what each printed are in the Decision Log; the number given is D286.
        After the edits, at ca7dd47, tree clean:
          git grep -n D283 -- docs src README.md    printed nothing (exit 1)
          grep -c '^| D286 |' docs/DEBT.md                              printed 1
          grep -c 'shows the day' docs/birmingham/04-ai-summaries.md    printed 0
          grep -c 'briefing_facts' docs/DEBT.md                         printed 6
        The edit changed three files, 4 lines in and 4 out: docs/DEBT.md (the row renumbered and moved below D285; D285's citation and its new clause), docs/specs/item-summaries.md, docs/birmingham/04-ai-summaries.md. No file under src/ or tests/ changed, and there is no removals file.
        Closing ./tools/verify, at ca7dd47, tree clean:
          verify: 112s of the 480 s budget (AGENTS.md Commands).
          verify: all 7 checks passed in 112s.

## Interfaces and Dependencies

No new library, table, column, setting or migration. Signatures at the end of each milestone:

In `src/docket/ai/worker.py`, unchanged in shape: `_today_spend(conn) -> float`, now the sum over `ai_runs` (by `started_at`) and `ai_batches` (by `ingested_at`) since the day boundary.

In `src/docket/ai/backfill_driver.py`: `iterate_pending_items(date_range, stage, batch_size=10_000)` yields lists of items that also carry `city_id: int`. In `src/docket/ai/batches.py`: `submit_batch(items, stage, wave) -> str`, which for `stage == 'stage2'` raises `ValueError` for an item without a `city_id` and builds each request with `build_stage2_request(item, facts, list(get_enabled_policy_slugs(city_id)))`; `build_stage2_request(item, facts, enabled_policy_badges=None, *, model=...)` unchanged. The lookup is `docket.services.badges.get_enabled_policy_slugs(city_id: int) -> tuple[str, ...]`, unchanged.

In `src/docket/services/briefing.py`: no signature changes; three SQL constants gain a guard. In `tests/support/briefing_seed.py`: `add_undated_meeting(conn, ids, *, badge=None, transcript=False, split=False) -> dict`.

In `src/docket/worker/tasks.py`: `_city_was_ingested(result) -> bool`; `_close_ingest(task_name: str, visited: list[str], missed: list[str]) -> None`; `_do_ingest_all() -> None` and `_do_ingest_afternoon() -> None`, each of which may now raise `RuntimeError`; `_safe_run` unchanged.

In `src/docket/adapters/generic_cms.py` (M5): `GenericCMSAdapter.list_meetings(since=None) -> list[RawMeeting]`, unchanged in shape, which now raises `requests.RequestException("no archive page could be read (<k> of <n> failed; last: <error>)")` when at least one page was asked for and none could be read. New files of M5: `tests/integration/test_ingest_unreadable_listing.py` and `tests/removals/four-debts-before-the-big-jobs/m5.json`.

New files: `tests/unit/test_today_spend.py`; `tests/removals/four-debts-before-the-big-jobs/m1.json` to `m4.json`; two decision records under `docs/decisions/`.

## Revision notes

2026-12-29 UTC, authored by the plan author (Claude, under `cycle-plan`) from the operator's goal and a read-only scope brief, in a worktree cut from `origin/main` at `c0a2772`. The brief is folded into Purpose and Context as prose and is not committed as a file.

Left out on purpose, as the brief's out-of-scope list and the operator's goal say: every other debt row (seven are tripped by these edits and re-deferred in writing, Decision Log); the Healthchecks rows `D18`, `D48` and `D64`, which are Railway variables and operator steps; any restructure of `worker.py`, `batches.py`, `briefing.py` or `tasks.py`; the production deploy and every production query (named for the operator in Validation and run by no session); the `/admin/ai` seven-day figure, a budget check before a batch is submitted, and the day boundary's time zone (one new debt row, M1); measuring what the missing badge list did to rows batches already wrote (it needs production data); per-city Healthchecks checks (a new debt row, M4); an ingest that returned meetings with an `errors=` count, which stays green; issue #219 (flaky setup errors in `tests/web/test_source_health_briefing.py`), which is beside the `D61` tests and not caused by them; and the other worktree on this machine, which no session touches.

Where the plan differs from the brief, and why: the brief said the split-vote query could not raise on a meeting with no date, and the authoring trial showed it does, so M3 guards three queries where the brief named two; and the brief left "a city's ingest returned errors without raising" out unless it came for free, where reading `ingest_municipality` showed that a city whose site is down returns and does not raise, so M4 counts a result with no meeting and an error as a city not ingested. Both are in the Decision Log.

2026-12-29 05:57Z, M1 session: added the M1 evidence block in Artifacts and Notes, two Surprises, two Decision Log entries, the M1 outcome and the tick. Reason: the living sections of `plans/PLANS.md`. The one departure from Plan of Work is `tests/integration/test_migration_013.py` (Decision Log).

2026-12-29 06:18Z, M2 session: added the M2 evidence block in Artifacts and Notes, one Decision Log entry, the M2 outcome and the tick. Reason: the living sections of `plans/PLANS.md`. No departure from Plan of Work beyond the added test case and removals (Decision Log).

2026-12-29 06:42Z, M3 session: added the M3 evidence block in Artifacts and Notes, one Surprise, the M3 outcome and the tick. Reason: the living sections of `plans/PLANS.md`. No departure from Plan of Work beyond two more assertions in the disagreed-door test (Surprises).

2026-12-29 07:04Z, M4 session: added the M4 evidence block in Artifacts and Notes, one Surprise, two Decision Log entries, the M4 outcome and the tick. Reason: the living sections of `plans/PLANS.md`. No departure from Plan of Work beyond three more removals (Decision Log).

2026-12-29, revision by the plan author (Claude, under `skills/plan-author/SKILL.md`, at the operator's request in an interactive session; the operator's decision is the first of the four Decision Log entries this revision adds). `cycle-run` in a cloud session executed M1 to M4 and halted at its review gate: 1 severe, 2 important, 1 minor (the review record in the Decision Log). This revision adds M5 for the severe finding and M6 for the two important ones: two Progress entries, four Decision Log entries, a dated correction in Outcomes beside the M4 line it corrects (which is not reworded), a Context subsection, two Plan of Work subsections, the M5 paths in Concrete Steps, and the M5 and M6 clauses in Validation and Acceptance. Validation clauses re-read against the change: M4's stands as written (its tests patch `ingest_municipality` and do not meet the adapter); the operator's check 5 stands, and M5 adds no new line to search for beyond `ingest read nothing for`, which a Homewood outage now prints. Left out on purpose: any change to the other adapters, to `ingest_municipality` or to `tasks.py`; a check per city or per archive page (the partial-failure row); telling a redesigned archive page from an empty one; the minor finding beyond one clause for the operator. After M6 the closing sequence of `cycle-run` runs again and appends a second review record, as `docs/specs/operations.md` says a rerun does.

2026-12-29 15:15Z, M5 session: added the M5 evidence block in Artifacts and Notes, two Surprises, three Decision Log entries, the M5 outcome beneath the correction, the M5 signature in Interfaces and Dependencies, and the tick. Reason: the living sections of `plans/PLANS.md`. The departures from Plan of Work are one more test and three more removals (Decision Log); no file under `src/` but `src/docket/adapters/generic_cms.py` changed.

2026-12-29 15:21Z, M6 session: added the M6 evidence block in Artifacts and Notes, two Decision Log entries (the starting run read from the plan; `D283` became `D286`), the M6 outcome and the tick. Reason: the living sections of `plans/PLANS.md`. The one step beyond Plan of Work is that the renumbered row was moved below `D285` to keep the register in number order.
