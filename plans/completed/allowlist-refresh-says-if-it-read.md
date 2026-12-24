# The allowlist refresh reads the database in the request and says whether the read succeeded

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub prints a link to a city's own document only when the link's host is on a closed list, the source-link allowlist: six fixed domains (Granicus, CivicClerk, CivicPlus, YouTube, youtu.be, Vimeo) and the host of every active city's stored `base_url`. The web process keeps that list in memory and reads it again from the database every ten minutes. An admin who has just added a city can ask for the list to be read sooner with `POST /admin/source-security/refresh`.

Today that request only clears the list in memory. It always answers 200 with the text "Allowlist cache invalidated. Next request will refresh from DB.", and the database is not asked until some later page is rendered. The admin learns nothing about whether the read worked: if the database is down or slow, the answer is the same 200.

After this work the same request asks the database for the list inside the request and its answer says which happened. When the read succeeded the answer is 200 and says the list was read and how many hosts it now holds. When the read failed, or was ended by one of the web process's two database limits (a connection attempt gives up after 10 seconds, a statement is ended after 30), the answer is 503, names the error, and says what is being served in the list's place: the last list the database gave, or, when none has loaded in the process, only the six fixed domains. No page has a button for this route (a search of `src/docket/web/templates` for `source-security` printed nothing on 2026-11-24 and again on 2026-12-23; the admin reaches the route with a hand-made POST), so the plain-text body is the whole of what the admin is told, and this plan adds no page.

How to see it working: the tests named in Validation and Acceptance, eleven of which fail on today's code and pass afterwards; and, after the merge and a deploy, the operator's one request on production, which Validation and Acceptance gives under the operator's name.

This takes one of four proposals that row `D209` of `docs/DEBT.md` records as not taken, and removes that proposal from the row. The row's other three proposals (logging set up for the web process, a health check address for Railway, one shared helper for the keep-and-ask-again rule) and the rest of the row stay as they are, under their own triggers. The operator chose this on 2026-11-24, asked whether to take the refresh-route proposal or defer it again: "i say we take it". The row was read again on 2026-12-23 at `e589ce3` and is word for word what it was at authoring, the four proposals included.

## Progress

- [x] (2026-12-24 01:26Z) M1: an authenticated `POST /admin/source-security/refresh` reads the allowlist from the database inside the request, through the new `refresh_allowlist` in `src/docket/web/source_security.py`, and answers in plain text with what happened (200 and the number of hosts when the read succeeded; 503, the error and what is still being served when it did not); the twelve new tests of `tests/unit/test_source_security.py` were committed before the code with eleven of them failing, `test_post_invalidates_cache` is gone, and `./tools/verify` exits zero.
- [x] (2026-12-24 01:34Z) M2: the documents say what the route now does: `docs/specs/operations.md` states the refresh and its answers and `docs/specs/index.md` names it, a new record under `docs/decisions/` holds the rule and its reasons, row `D209` of `docs/DEBT.md` no longer carries the refresh-route proposal while its other three proposals keep their triggers, a new row lists the operator's look after the merge, rows `D211`, `D34` and `D14` each gain one dated sentence, and `./tools/verify` exits zero.

## Surprises & Discoveries

As authored on 2026-11-24, nothing has been executed, so no milestone has a surprise to record. What the author met while researching is in Context and Orientation and in the Decision Log.

- Observation (revision, 2026-12-23, before any milestone): the plan sat unexecuted for a month while 248 commits landed on `origin/main` (`59a487b` to `e589ce3`), and none of them touched the code this plan changes, so the premise holds as written. The route still only clears the list and answers the fixed text with 200, and nothing has built `refresh_allowlist`.
  Evidence: `git log --oneline 59a487b..e589ce3 -- src/docket/web/admin.py src/docket/web/source_security.py tests/unit/test_source_security.py src/docket/web/__init__.py src/docket/services/query.py tests/unit/test_admin_module_has_no_sql.py tests/services/test_query_source_hosts.py` printed nothing; `git diff --stat 59a487b e589ce3` over `src/docket/db.py`, `docs/decisions/DECISION_FORMAT.md` and the records `0135` and `0136` printed nothing; `src/docket/web/admin.py` lines 334 to 338 are the five lines Artifacts and Notes quotes; `grep -rn 'refresh_allowlist\|RefreshResult\|_ask_and_store' src tests` printed nothing.

- Observation (revision, 2026-12-23): what did change under the plan is the harness around the code, and the debt register. `./tools/verify` has a seventh check, runs its two pytest checks on one worker per core, prints its time against a 360-second budget and took 176 seconds here where authoring read 354; a second run in one checkout is refused with exit 3; `tools/test-db` builds a second, named database with `--suffix`; the removal check is a committed tool, `tools/removal-check`, run on a committed file (decision `0156`); and rows `D93`, `D82` and `D84`, which this plan named, are paid and deleted. The Decision Log entries of 2026-12-23 say what each changed in this plan.
  Evidence: the run in Artifacts and Notes; `grep -c '^| D93 \|^| D82 \|^| D84 ' docs/DEBT.md` printed `0`; `git log -S'| D93 |' 59a487b..e589ce3 -- docs/DEBT.md` names commit `9791086` (plan `verify-inside-its-budget` M4, "the register loses D93, D201, D82 and D45"), and `-S'| D84 |'` names `a3d3d9d` (plan `mobile-recordings-from-youtube` M5).

- Observation (revision, 2026-12-23): `docs/DEBT.md` already names this plan once. Row `D70` records that plan `removal-check-is-a-committed-tool` read this plan's remote branch when it took its numbers, so the count of lines naming the plan starts at 1 and not 0. The expected count after M2 is 5 either way: authoring counted the new row and four rows given a sentence, and the revision counts the new row, three rows given a sentence, and `D70`.
  Evidence: `grep -c 'allowlist-refresh-says-if-it-read' docs/DEBT.md` printed `1`, and the one line begins `| D70 `.

- Observation (M1, 2026-12-24): the removal check found nothing unpinned, so no assertion was added after commit `a95d8d4`, the one that holds the twelve tests with eleven failing; the tests are as that commit wrote them. No `refused` line was printed and no `D249` case was met (every rule is held by a pytest test that imports the two modules), so M2 writes nothing on `D249`.
  Evidence: the tool's lines in Artifacts and Notes, `11 tried: 11 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`; `git diff --stat a95d8d4 HEAD -- tests/unit` printed nothing when read at the removals-file commit `7f5006a`.

- Observation (M1, 2026-12-24): `./tools/verify` prints pytest's quiet totals and not test names, so the clause "`tests/unit/test_admin_module_has_no_sql.py` passes inside that run" cannot be read from the run's output by name (`grep -c test_admin_module_has_no_sql` on the saved output printed `0`). What was observed instead: the fast tier, which collects `tests/unit`, printed `4997 passed` with no failure, and the file was run by name beside the single test file on the code as committed and printed `109 passed` (the 97 and that file's 12).
  Evidence: the two runs in Artifacts and Notes.

- Correction (M1, 2026-12-24): the Artifacts and Notes entry "M1, after the code" gives its time as `01:3xZ`. The clock read `01:20Z` when the tests were committed and `01:26Z` after the closing run, so that entry was written between the two, not after half past.

## Decision Log

- Decision: the refresh is a new function, `refresh_allowlist`, beside `get_allowlist` in `src/docket/web/source_security.py`, and the two share one private function that asks the database and stores the outcome. The route calls `refresh_allowlist` and no longer calls `invalidate_cache`.
  Rationale: `get_allowlist` never raises and returns a list whether or not the read worked, so a route that cleared the list and then called it could not tell a list just read from a list kept after a failure. One shared function for "ask, store, log" keeps a failed refresh the same event as any other failed read (the same `source allowlist:` line, the same kept list, the same 30-second wait before a page asks again), so decision `0136` holds without a second copy of its rules. Asking inside the route itself, with its own `try`, would have written a second handler for the errors decision `0136` already has one for.
  Date/Author: 2026-11-24, plan author.

- Decision: a refresh always asks the database, even when the list in memory is not yet due and even inside the 30 seconds after a failed read.
  Rationale: the admin asked for a read now, and an answer of "not yet" would be the old behaviour under a new text. Decision `0136` sized the 30 seconds so that at most one of the four threads is asking for at most half the time; a refresh is one extra read per hand-made request by a signed-in admin, which that sizing can bear. The alternative, a refresh that obeys the 30 seconds, would answer a second press with the result of the first.
  Date/Author: 2026-11-24, plan author.

- Decision: a refresh waits for a read another thread has in flight and then makes its own read.
  Rationale: a read that began before the admin's request may have begun before the city was added, so its answer is not the one asked for. The cost is time: under a database that does not answer, the request can last as long as two reads, each up to a 10-second connection attempt and a 30-second statement. The start line gives gunicorn's threaded worker no limit on one request (`docs/specs/operations.md`, Railway specifics). Whether Railway's proxy ends a request that long has not been observed and goes in the operator's row that M2 writes.
  Date/Author: 2026-11-24, plan author.

- Decision: a failed read answers 503, with no `Retry-After` header; the body is `text/plain`.
  Rationale: 503 is the status for "the service this request needed did not answer", and a hand-made request or a script can tell it from success without reading the text. The brief the operator's goal was scoped from settled 503. The body repeats the error's text as the log line carries it; plain text means nothing in that text is read as markup. The error can name the database's host and port; the reader is a signed-in admin and the same text is already in the log.
  Date/Author: 2026-11-24, plan author.

- Decision: `invalidate_cache` stays in the module, with its docstring saying that the refresh route no longer calls it.
  Rationale: six existing tests state the rules of decision `0136` through it (what is kept after it, what a failed re-read then serves, that the recovery line is not hidden), and decision `0136` names it. Removing it would rewrite those tests for no change a reader of the site or an admin could see.
  Date/Author: 2026-11-24, plan author.

- Decision: no new log line is written, and `load_municipality_hosts` and `src/docket/web/__init__.py` are not edited.
  Rationale: each of the three would fire a debt trigger this plan was not asked to answer. A new web log line fires the web-logging clause of `D209` ("the next plan that adds a web log line"), which the operator's goal keeps deferred. A change to `load_municipality_hosts` fires `D211`. Any change to `src/docket/web/__init__.py` fires `D34` (its two `os.environ` reads), and the only edit this plan would make there is to a three-line comment; M2 writes on the `D34` row that the comment is now out of date.
  Date/Author: 2026-11-24, plan author.

- Decision: the work is two milestones, the code with its tests and then the documents. (Corrected on 2026-12-23, without changing the cut: a run of `./tools/verify` took 176 seconds on that day, not 354, and the removal check is now made with `tools/removal-check`; the entries of that date below.)
  Rationale: each session runs `./tools/verify` at its start and end, about 354 seconds a run on the authoring machine, and writes its evidence back; the code milestone also runs the removal check `skills/plan-execute/SKILL.md` asks of new rules. The documents milestone writes present-tense text about behaviour M1 has by then shown in tests. Between the two, `D209` still lists the proposal as not taken while the code holds it; both land in one pull request.
  Date/Author: 2026-11-24, plan author.

- Decision: the branch was moved onto `origin/main` at `e589ce3` before any milestone ran, `e589ce3` is the commit of the passing baseline run in place of `59a487b`, and the plan was revised the same day so that every section describes the tree at that commit.
  Rationale: the plan sat unexecuted from 2026-11-24 while 248 commits landed on `main`, among them plan `verify-inside-its-budget`, which rebuilt the check command and deleted `D93` and `D82`, and plan `removal-check-is-a-committed-tool` (pull request #223, the merge commit `e589ce3`), which replaced the by-hand removal check this plan pointed at. The one plan commit was rebased (`git rebase origin/main`, no conflict) to `f50e9bd`, whose tree differs from `e589ce3` by this plan file alone, and `./tools/verify` was run in this worktree at `f50e9bd`: `4986 passed, 5 skipped, 4 xfailed`, `1227 passed`, `judge fixtures: 12 of 12 passed`, `147 passed`, `plans: 1 of 1 ok`, `101 passed` (the removal check's self-test), `verify: 176s of the 360 s budget (AGENTS.md Commands).`, `verify: all 7 checks passed in 176s.`, exit 0. The totals in Validation and Acceptance are now these. None of the files this plan edits under `src/` or `tests/` changed between the two commits (the first Surprises entry of this date), so the design, the twelve tests, the three texts and the cut into two milestones stand as authored. What was read again: every path, function name, quoted line, grep and count this plan cites, each against the tree at `e589ce3`; the debt rows by the grep of Context. What was not: the open pull requests (this revision was told to use no network beyond `git fetch origin`), production, and the timings of the thread and socket tests M1 will write, which do not exist yet. The remote holds this branch as it was before the rebase (`git status -sb` printed `[ahead 249, behind 1]`), so its next push needs `--force-with-lease` and is the operator's.
  Date/Author: 2026-12-23, a Claude Code session at the operator's request, outside any milestone.

- Decision: M2's Progress entry no longer names row `D93`, and M2 writes no sentence about the time `./tools/verify` takes on any debt row. The entry's text was changed in place.
  Rationale: `D93` held the history of verify running over a 180-second budget. Plan `verify-inside-its-budget` paid and deleted it on 2026-12-01 (commit `9791086`); the budget is 360 seconds (decision `0145`), verify prints its time against it and never fails on it (decision `0142`), and the run of this date took 176. A closed row's number is never reused, so there is no row to write on, and no open row asks each plan for its readings: `D250` is the operator's reading of continuous integration for another plan. Each session's readings stay in this plan's Progress evidence, and a budget line that reads `OVER BUDGET` is a Surprises entry, not a failure. The judge identifies a Progress entry by its text, so an entry is never reworded once a milestone session has a snapshot of it; no milestone has run, no snapshot exists, and an entry that tells a session to write on a row that is not in the register could not be ticked truthfully. M1's entry is unchanged.
  Date/Author: 2026-12-23, a Claude Code session at the operator's request, outside any milestone.

- Decision: M1 makes its removal check with `tools/removal-check` on a committed file, `tests/removals/allowlist-refresh-says-if-it-read/m1.json`, and its acceptance includes the tool's first and last lines.
  Rationale: at authoring `skills/plan-execute/SKILL.md` described a check each session made by hand, with a script of its own in the scratchpad, and this plan only pointed at the skill. Decision `0156` retired those scripts: the skill now names the tool, a removals file under `tests/removals/<plan-slug>/`, and what a session records. A plan that says "the removal check the skill describes" still reads correctly, but the file's path and the rules it must cover are contracts a fresh session should not have to invent, so Plan of Work now gives them. The file is new, under `tests/`, and is committed in M1, so M2's clause that nothing under `src` or `tests` changes still holds.
  Date/Author: 2026-12-23, a Claude Code session at the operator's request, outside any milestone.

- Decision: the single-file test command builds a database of its own with `tools/test-db --suffix refresh` and keeps the run's whole output in a file.
  Rationale: the authored command used the checkout's one throwaway database, which `./tools/verify` rebuilds and drops, so the plan had to forbid running the two together. `--suffix` (plan `verify-inside-its-budget`) names a second database that neither verify nor the removal check touches. The output goes to a file with `-rfE` and the exit status is printed because `skills/plan-author/SKILL.md` now asks that of any command whose result is a test run's totals: a last line alone does not say which test failed. The revised lines were run on 2026-12-23 and printed what Concrete Steps records.
  Date/Author: 2026-12-23, a Claude Code session at the operator's request, outside any milestone.

- Decision: the M1 session did not make the starting run of `./tools/verify`; it read the passing run this plan already holds, made at `f50e9bd`.
  Rationale: `skills/plan-execute/SKILL.md` allows the run to be read from the plan when the plan names the commit of a passing run, `git status --short` prints nothing, and `git diff --stat <that commit> HEAD -- . ':(exclude)plans'` prints nothing. The session started at `1eb8ab3`; `git status --short` printed nothing and `git diff --stat f50e9bd HEAD -- . ':(exclude)plans'` printed nothing, so the tree differed from the one the run of 2026-12-23 measured by this plan file alone. The closing run of the milestone is made.
  Date/Author: 2026-12-23, M1 session.

- Decision: the tests share two new module-level helpers in `tests/unit/test_source_security.py`, `_counting_fn(urls)` (returns the function and the one-item list that counts its calls) and `_must_not_be_called` (raises `AssertionError`), and the two thread tests read `source_security.refresh_allowlist` in the test's own thread before starting a thread on it.
  Rationale: the plan asks for "a counting function" in six tests and "a function that must not be called" in three, and does not say where they live; one helper each is less text than nine closures. Reading the attribute in the test's thread makes a tree with no `refresh_allowlist` fail the test with `AttributeError`; had the lookup been inside the started thread, the thread would have died and `test_a_caller_with_a_list_does_not_wait_for_a_refresh_in_flight` would have failed only on its `asking.wait(3)` after three seconds, which is the same verdict by a slower and less readable road.
  Date/Author: 2026-12-23, M1 session.

- Decision: `refresh_allowlist` takes the lock with `with _CACHE_LOCK:` and computes `last_loaded_kept` inside it, as `error is not None and _LAST_LOADED is not None`; the route builds the sentence "The next page that needs the list ... POST again to ask now." once and appends it to the second and third texts.
  Rationale: `_LAST_LOADED` is read while the lock is held so that another thread's read cannot change it between the attempt and the answer. A failed read never writes `_LAST_LOADED`, so after a failure "a list had loaded" and "`served` is that list" are the same fact. The shared sentence is the same characters in both texts of Plan of Work; the three texts as returned are the three the plan gives, each followed by one line break.
  Date/Author: 2026-12-24, M1 session.

- Decision: M1's removals file holds eleven removals where Plan of Work lists nine rules: `last_loaded_kept` gets two (one drops "the read failed", one drops "a list had loaded") and the 503 gets two (one for each failing text).
  Rationale: each of those rules is a conjunction or sits on two branches, and one removal would leave the other half free. The plan asks for at least one per rule.
  Date/Author: 2026-12-24, M1 session.

- Decision: the M2 session did not make the starting run of `./tools/verify`; it read the passing run this plan already holds, M1's closing run at `7f5006a`.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs from that tree. The session started at `40f834a`; `git status --short` printed nothing and `git diff --stat 7f5006a HEAD -- . ':(exclude)plans'` printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-24, M2 session.

- Decision: the decision record is `0157` and the new debt row is `D253`, taken from the refs this checkout holds, with neither a `git fetch origin` nor a list of the open pull requests.
  Rationale: the session was told that nothing outside the repository is available to it, so it applied the refs half of the numbering rule only, as Plan of Work and `D70` allow, and it did not fetch although Plan of Work words the rule "after a `git fetch origin`". What was read: all eleven refs under `refs/heads` and `refs/remotes` (`main`, `origin/main` and `origin/HEAD` at `e589ce3`; `feat/removal-check-follow-ups` and its remote at `4432910`; `plan/birmingham-matter-linking-retested` at `e9bda22`; `plan/birmingham-votes-carry-printed-numbers` at `eff0315`; `plan/removal-check-is-a-committed-tool` and its remote at `f789e7d`; this branch; and this branch's remote, which is the branch before its rebase, at `0137` and `D216`). The highest on every one of them but the last is `0156` and `D252`. The half not applied, a pull request opened or a commit landed on the remote since the refs were fetched, is step (1) of the new row `D253`, the operator's, before the merge; plan `mobile-recordings-from-youtube` handed the same half to the operator the same way (`D70`, the tenth sighting).
  Date/Author: 2026-12-24, M2 session.

- Decision: row `D253` holds one step Plan of Work did not list, the read of the open pull requests for a second `0157` or `D253`, ahead of the deploy and the console line; its Where cell names this plan by its slug, not by its path; and the three dated sentences are dated `2026-12-24 (UTC)`.
  Rationale: the first is the decision above. A path under `plans/active/` stops resolving when the plan closes, and the closing passes would have to find and rewrite it; the slug is what Concrete Steps counts either way. The machine's local clock read 2026-12-23 19:30 CST when the session began, which is 2026-12-24 01:30Z; M1's entries met the same difference and settled on UTC.
  Date/Author: 2026-12-24, M2 session.

- Decision: the sentence on `D34` cites decision `0157`, and the record cites rows `D211`, `D14` and `D253`; nothing else in the documents was changed, and the inserted paragraph of `docs/specs/operations.md` and the clause of `docs/specs/index.md` are Plan of Work's drafts character for character.
  Rationale: Plan of Work says the inserted sentences follow what M1 recorded where M1 changed a text or a rule. M1's Outcomes entry says it changed none, and its three texts as committed in `src/docket/web/admin.py` are the three the draft quotes. M1 met no `D249` case, so nothing is written on that row and the count of register lines naming this plan is five, not six.
  Date/Author: 2026-12-24, M2 session.

- Decision: review record. After M2: the documents say what the route now does: `docs/specs/operations.md..., three fresh reviewers (correctness, scope against the plan, data honesty) read the range e589ce3ca588d72e389fb94c47377eeff4e65f65..cdb4416554dc984994ee698afce0a4ac041b9b47, each told to refute. Counts: 0 severe, 1 important, 2 minor.
  important: Decision number 0157 is also spent on open pull request #224, and the plan's statement that no ref is above 0156 is no longer true (scope) (docs/decisions/0157-the-allowlist-refresh-asks-the-database-in-the-request-and-says-what-the-read-gave.md:1 (commit 46f9302)): M2 took decision number 0157 from the local refs only (Decision Log, 2026-12-24: 'The highest on every one of them but the last is 0156 and D252'). Six seconds after M2's commit, branch feat/removal-check-follow-ups gained its own decision 0157 on a different subject, and that branch is the head of an open pull request. Whichever of the two merges second puts two records numbered 0157 on main, and the citations of `0157` this plan wrote (rows D34 and D253 of docs/DEBT.md) become ambiguous. The only place the plan asks anyone to look for this is step (1) of row D253, worded 'before the merge', in a row whose trigger fires only after the merge and the next deploy, so the register does not prompt the check in time. Debt id D253 does not collide: that branch's highest is D252.; evidence: `git ls-tree --name-only refs/heads/feat/removal-check-follow-ups docs/decisions/ | grep 0157` printed `docs/decisions/0157-the-budget-of-tools-verify-is-480-seconds-with-a-seventh-check-on-workers.md` (same for refs/remotes/origin/feat/removal-check-follow-ups, both at 1286d22). `git log -1 --format=%cI` on that ref printed 2026-12-23T19:32:01-06:00; this plan's 46f9302 is 2026-12-23T19:31:55-06:00. `gh pr list --state open --json number,title,headRefName` printed `[{"headRefName":"feat/removal-check-follow-ups","number":224,"title":"removal-check follow-ups: self-test on workers, an interrupt that says its database was left"}]`. `git show refs/heads/feat/removal-check-follow-ups:docs/DEBT.md | grep -oE '^\| D25[0-9]'` printed only `| D252`.
  minor: operations.md says an unchanged host count "means" the base_url was not read as an address; three other causes give the same 200 answer (correctness, data honesty; the correctness report titled it: The count in the 200 answer is of distinct hosts, so the documented reading of a count that does not rise is wrong for a city that shares a host) (docs/specs/operations.md:110): The paragraph M2 added ends: "A count that does not rise after a city is added means its `base_url` was not read as an address (`D211` in `docs/DEBT.md`)." The route's 200 text counts distinct hosts (`n - f` at src/docket/web/admin.py:357), so the count also stays the same when the new city's base_url host is already on the list, when it equals one of the six fixed domains, and when the city was stored with no `base_url` key or inactive (the service query returns no row for it). The answer in all of these is the same `200 Allowlist read from the database: 7 hosts allowed, the 6 fixed domains and 1 more ...`, so an operator following the spec is pointed at a malformed address (D211) when the cause may be a missing key or a shared host. Decision 0157 and the D211 sentence word it more carefully ("the one sign an admin gets"); only the spec says "means".; evidence: Ran `venv/bin/python` calling `source_security.refresh_allowlist(lambda: urls)` after `forget_allowlist()` for five inputs and printed the route's count arithmetic. All five printed `error None | 7 hosts allowed, the 6 fixed domains and 1 more`: one city (`https://bhamal.granicus.com`); a second city on the same host; a second city whose base_url is `https://youtube.com/@city`; a second city stored without a scheme (the D211 case); and a second city with no base_url key (query returns one row). `grep '^| D209 ' docs/DEBT.md` prints that on 2026-11-23 production had "four cities, all active, one stores a `base_url`", so a city with no base_url key is the common shape, not an edge.
  minor: No test reads the second half of either 503 text, the trailing line break, or the absence of Retry-After (correctness) (tests/unit/test_source_security.py:450): The plan fixes three texts character for character, each followed by one line break, and a 503 with no Retry-After header. The route tests assert fragments only: the error string, 'last list the database gave (7 hosts)' and 'only the 6 fixed domains'. The shared sentence 'The next page that needs the list at least 30 seconds from now asks again; POST again to ask now.', the interpolated _RETRY_SECONDS, the final newline and the missing header can each be changed or dropped with every test still passing, and the removals file has no removal over them. The code as committed does produce the three texts; this is a gap in what the tests hold, not a wrong answer.; evidence: `grep -rn 'Retry-After\|POST again\|asks again\|endswith("\\n")' tests/unit/test_source_security.py` printed nothing. Reading tests/removals/allowlist-refresh-says-if-it-read/m1.json, its five admin.py removals cover the two 503 statuses, the choice by last_loaded_kept, n, and the mimetype; none touches `again` or `text + "\n"`. My own run of tests/unit/test_source_security.py with tests/unit/test_admin_module_has_no_sql.py on the `correctness` database printed `109 passed, 1 warning in 6.59s`.
  Declined: A refresh could clear the served list while its read is in flight and make page renders wait: refuted by reading refresh_allowlist, which never writes _CACHE before _ask_and_store, and test_a_caller_with_a_list_does_not_wait_for_a_refresh_in_flight would take 3 seconds and fail on such a tree.; last_loaded_kept could be computed against a _LAST_LOADED another thread changed: refuted, it is read inside `with _CACHE_LOCK`, and a failed read never writes _LAST_LOADED.; Moving the body into _ask_and_store could have changed get_allowlist's behaviour or log lines: refuted by reading the diff (the moved block is unchanged but for the two return values) and by the existing TestAllowlistWhenTheQueryFails tests passing in my run (109 passed).; gunicorn's default 30-second timeout could kill a refresh that lasts two reads: refuted, the start line uses --threads 4 (gthread), where the timeout watches the worker's main loop and not one request, as operations.md already states; Railway's proxy limit is recorded as unobserved in D253.; The socket test's 'timeout expired' assertion could fail under a non-English locale: not kept, this machine has only C, C.utf8 and POSIX locales so it could not be shown, and the pre-existing test at line 815 makes the same assertion.; The 503 body could leak the database password from the connection string: not kept, the body is the driver's error text, the socket test's URL carries a password and the test passes on 'OperationalError' and 'timeout expired' only; the plan's Decision Log already accepts host and port being shown to a signed-in admin.; A refresh could wait for more than one read (two refreshes queued behind a page's read): true only for concurrent hand-made refreshes, which the 'two reads' wording does not cover, but it needs two admins posting at once under a dead database and was not demonstrated.; The removals' find texts could be ambiguous (removal 1's find is a prefix of removal 2's, removals 3 and 4 share one): refuted, each removal is applied alone to its own copy and each text occurs once in the file as committed.; test_unauthed_post_does_not_ask_the_database cannot fail on the old code: true and recorded by the plan itself as the twelfth test that passes before and after, kept to hold the order of sign-in and read.; The stale comment in src/docket/web/__init__.py line 122 ('invalidates the cache'): recorded as a deliberate deferral on D34 by the plan's Decision Log.; The 0.2-second timing assertions in the two thread tests could flake under eight xdist workers: not shown; both closing verify runs and my own run passed, and the same bound is used by the existing decision-0136 thread tests.; M1 acceptance 'git diff --stat origin/main -- src/docket/web/__init__.py src/docket/services/query.py prints nothing': I ran it (origin/main is e589ce3) and it printed nothing.; M1 acceptance '97 passed' and the admin-module-has-no-SQL clause: I ran tests/unit/test_source_security.py with tests/unit/test_admin_module_has_no_sql.py on a private database and read `109 passed`, the figure the plan records; the plan's Surprises entry already says the clause was observed by that road and not from verify's output.; M1 and M2 acceptance './tools/verify exits 0 with all 7 checks passed': I ran it at cdb4416 and read `verify: all 7 checks passed in 204s.`, exit 0, with `plans` ok and `101 passed` for the removal check's self-test (I did not capture the fast-tier total, so I do not confirm 4997 by my own run).; M2 acceptance, the eight greps: I ran all eight and read 0, 1, 1, 1, 1, 1, 1, 5, with the five lines beginning D14, D34, D70, D211, D253, as the plan records.; M2 acceptance 'no file under src or tests changes': `git diff --stat 40f834a cdb4416 -- src tests` printed nothing.; Tests committed before the code and not altered afterwards: commit a95d8d4 touches only the test file and the plan, and `git diff --stat a95d8d4 cdb4416 -- tests/unit` printed nothing.; Removal-check evidence: the file's sha256 begins af9874b1deaa as the plan's recorded first line says, the file holds eleven removals over the nine rules, and src and tests are unchanged since 7f5006a; I did not re-run the tool itself.; Every commit changes the plan file and Progress text is never reworded once a milestone ran: all eight commits list the plan file, M1's entry text is identical in every commit, and M2's entry changed only in 1eb8ab3 before any milestone, which the Decision Log records.; D209 'four edits and no other change to the row': a cell-by-cell comparison shows only the Item, Where, Why deferred and Trigger cells changed, with the changes the plan lists; no other row but D14, D34, D211 and the new D253 changed, and each sentence landed in the cell the plan names.; operations.md and index.md text: the inserted paragraph is the plan's draft character for character, directly after the sentence ending 'says when it is over.', and the index clause follows the phrase the plan names.; Eleven removals where the plan lists nine rules, the test helpers _counting_fn, _must_not_be_called and _post, the extra mimetype assertion in the 503 test, and the removed `global` line in get_allowlist: each is either recorded in the Decision Log or a necessary consequence of the move the plan specifies.; D253 carrying a step and a Where entry (operations.md) the Plan of Work did not list, naming the plan by slug, and decision 0157 citing D211, D14 and D253: the first two are recorded in the Decision Log and the Where addition is a pointer with no effect.; The comment in src/docket/web/__init__.py still saying the route 'invalidates the cache': left on purpose by a Decision Log entry and recorded on row D34; my grep for old-rule prose found no other place outside the plan's list.; The opening lines of Surprises and of Outcomes still read 'As authored on 2026-11-24, nothing has been executed': each is dated to authoring and followed by the dated milestone entries, so a reader is not misled.; The statement-timeout path (30 seconds) named in the Purpose is not exercised by a test, only the connection timeout: Validation and Acceptance asks for the socket test alone, and both arrive through the same except clause.; Commit times are close together (tests to code in 67 seconds): the intervals that contain the recorded verify runs are each longer than the run's recorded length, so the timestamps do not contradict the evidence.; The diff touches no reader-facing data: `git diff --stat` shows only an admin-only plain-text route (src/docket/web/admin.py), the allowlist module, tests, a removals file and documents; no template, adapter, analysis or ingest file changed, so source links and the OCR/minutes distinction are not in play, and the properties were checked on the route's answer, the log lines and the records written into documents instead.; A failed refresh swallowing the exception without a log line: declined, because `_ask_and_store` is the moved body of `get_allowlist` with the same `logger.warning`/`logger.error` calls character for character (read in the diff), and the refresh returns the same error string in the 503 body; nothing new is caught.; The 200 answer says 'read from the database' for a read in which a base_url was skipped silently: declined as a finding because the plan records it (Context, row D211) and M2 wrote a dated sentence on D211 and in decision 0157 saying so; `load_municipality_hosts` was deliberately not changed.; `last_loaded_kept` could misreport if another thread changed `_LAST_LOADED` between the read and the answer: declined, it is computed inside `with _CACHE_LOCK:` and a failed read never writes `_LAST_LOADED`, and removals 003 and 004 in m1.json pin both halves.; The 503 body could expose database credentials: declined, the plan's Decision Log and decision 0157 record that the error text can name the host and port, the body is text/plain behind the admin sign-in check (the unauthenticated test asserts the database is not asked), and the same text was already in the log.; The stale comment in src/docket/web/__init__.py saying the route 'invalidates the cache' hides the new behaviour: declined, it is recorded on row D34 with the reason the file was left alone.; D253's expected '7 hosts' rests on a production reading of 2026-11-23 that may be stale: declined, the row itself says where the seven comes from, dates the reading, and says another count is written down and not treated as a failure.; Progress timestamps or evidence fabricated: declined, `git log --format='%h %cI'` shows the M1 tick commit 40f834a at 01:26:34Z and the M2 tick commit cdb4416 at 01:35:01Z, consistent with the entries' 01:26Z and 01:34Z, and the plan's own Correction entry fixes the '01:3xZ' label; the gaps between commits (281 s and 186 s) fit a 161-second verify run.; The claim '97 passed' and the '109 passed' with the no-SQL test: confirmed rather than refuted, my own run of `tests/unit/test_source_security.py tests/unit/test_admin_module_has_no_sql.py` on a private database printed `109 passed, 1 warning in 6.60s`; I did not re-run the '11 failed before the code' state, `tools/removal-check`, or `./tools/verify`, so those recorded results are unverified by me and not contradicted.; Decision 0157's 'six tests state the rules of 0136 through invalidate_cache': not pursued as a finding, `grep -n invalidate_cache tests/unit/test_source_security.py` shows six call sites in test bodies plus one comment, which does not contradict it.
  Rationale: the design's closing sequence writes the panel's findings into the plan so they are read with it, and halts before the pull request when a finding is severe.
  Date/Author: 2026-12-24, review panel (cycle-run), from the three panel reports.

## Outcomes & Retrospective

As authored on 2026-11-24, nothing has been executed and there is no outcome to compare with the purpose.

M1 (2026-12-24). The behaviour of the Purpose exists in the code and is shown by tests: an authenticated `POST /admin/source-security/refresh` asks the database inside the request and answers 200 with the host count, or 503 with the error and what is still served, in plain text; a test runs the route against a socket that never answers and reads `OperationalError` and `timeout expired` in a 503. Every acceptance clause of M1 was observed (Artifacts and Notes), with one clause observed by another road than the one it words (the second Surprises entry of this date). What remains: M2, the documents (`docs/specs/operations.md` and `index.md`, the decision record, `D209` and the other rows), and after the merge the operator's look on production. Nothing M1 recorded changes a text or a rule M2's draft sentences state. Out of date until M2 and after: the comment above `is_source_url_safe` in `src/docket/web/__init__.py`, left alone as the Decision Log says, which M2 records on `D34`.

M2 (2026-12-24). The documents state what M1 built: `docs/specs/operations.md` holds the refresh and its answers and `docs/specs/index.md` names it, decision `0157` holds the rule and what each part of it was chosen over, row `D209` of `docs/DEBT.md` carries three proposals where it carried four, row `D253` holds the operator's look, and rows `D211`, `D34` and `D14` each have their sentence. Every clause of M2's acceptance was observed (Artifacts and Notes), with no carve-out. Both milestones are ticked, so the purpose is met as far as a session can show it: the route asks in the request and says what the read gave, in tests and in the documents, and has not been asked on production. What remains is not a milestone: the closing of the plan (its move to `plans/completed/` and whatever the closing sequence adds), and the operator's three steps of `D253`, the first of which is the read of the open pull requests that this session, told nothing outside the repository was available, did not make before taking `0157` and `D253`. A lesson for whoever revises `D70`: Plan of Work worded the numbering rule "after a `git fetch origin`" and the session's instructions forbade the fetch, so the plan and the instructions disagreed and the session followed the narrower one and said so.

Closing retrospective (2026-12-24 UTC, retro session, after both milestones and the review record `b58b65e`; the pass `skills/retro/SKILL.md` describes).

Purpose against outcome. The Purpose asked that an admin's `POST /admin/source-security/refresh` read the allowlist inside the request and say which happened: 200 with the host count, or 503 with the error and what is served in the list's place. That is what the code does, as far as a session can show it: twelve tests committed before the code with eleven failing, one of them against a socket that never answers; eleven removals, each of which failed a test; two closing runs of `./tools/verify` at exit 0 and a third by a closing reviewer. The documents state it (`docs/specs/operations.md`, `docs/specs/index.md`, a decision record, row `D209` less one proposal). The scope held: no log line, no edit to `load_municipality_hosts` or `src/docket/web/__init__.py`, no page, no file outside the plan's list. The design, the three texts, the twelve tests and the cut into two milestones are as authored; no milestone split, no acceptance clause went unmet, and no decision was reversed under implementation.

What was not achieved and stays open. The route has not been asked on production; that and the unobserved limit of Railway's proxy on a long request are the operator's, on row `D253`. The other three proposals of `D209`, and rows `D211`, `D14` and `D34`, stand under their own triggers.

Differences between what was intended and what happened, each with where it went.

(1) The decision number collided. M2 took `0157` from local refs, as its instructions required, and the open pull request #224 took the same number six seconds later; the one prompt to look was a "before the merge" step in a row whose trigger fires after the merge (the review record's important finding). Observed by this pass: `git fetch origin` left `origin/main` at `e589ce3`; `gh pr list --state open --json number,title,headRefName` printed #224 alone; `gh pr diff 224 --name-only` names `docs/decisions/0157-the-budget-of-tools-verify-is-480-seconds-with-a-seventh-check-on-workers.md`; that branch's highest debt row is `D252`. Two dispositions. The defect itself is mended as part of the lifecycle's graduation step: this plan's record is now `docs/decisions/0158-the-allowlist-refresh-asks-the-database-in-the-request-and-says-what-the-read-gave.md`, rows `D34` and `D253` cite `0158`, and step (1) of `D253` says what is left of it (commit `dde65ef`). Every `0157` in this file above this entry is that record under its first number and is left as written. The lesson (which stage reads the open pull requests; a session told not to fetch handed a rule worded "after a `git fetch origin`"; a pre-merge step parked in a post-merge row) is routed to its one owner, row `D70` of `docs/DEBT.md`, as a dated sighting, the first with a collision (commit `dc0a0de`). M2's Outcomes entry asked for this. The retro does not pay the row: the uniqueness check and the wording of the skills are whoever takes `D70`.

(2) The spec said more than the route can know. The paragraph M2 put in `docs/specs/operations.md`, this plan's own draft character for character, said a count that does not rise "means" the `base_url` was not read as an address (the review record's first minor finding). Observed by this pass, calling `refresh_allowlist` after `forget_allowlist()` with Birmingham's host and a second value: a second city on the same host, one whose host is a fixed domain, one stored without a scheme, and one that gives no row each printed `7 hosts, 6 fixed and 1 more`; a second city on a host of its own printed `8 hosts, 6 fixed and 2 more`. Routed to `docs/specs/operations.md`, which owns the statement of behaviour: the sentence now says the count is of distinct hosts and names the four causes (commit `56d748a`). The decision record and row `D211` already word it as "the one sign", which is true, and are unchanged.

(3) No test reads the second half of either 503 text, the trailing line break or the absence of `Retry-After` (the second minor finding). No change; the second question fails. The code produces the three texts, the reader is one signed-in admin reading a plain-text body, and a debt row or a card would cost every later reader of the register more than a reworded sentence in that body costs.

(4) One clause of M1's acceptance could not be read the way it was worded: `./tools/verify` prints totals, not test names, so "`tests/unit/test_admin_module_has_no_sql.py` passes inside that run" was observed by naming the file in a separate run (M1's second Surprises entry). No change; the first question fails as far as the record shows. A search of `plans/completed/` for the same observation printed nothing, and the cost was one extra six-second run that the session made and recorded.

(5) The plan sat unexecuted for a month and 248 commits, and was revised against the new tree before any milestone. No change; the second question fails. The revision found the code untouched and the harness changed, mended every stale path, row and total, and both milestones then ran with no surprise traceable to the wait. Nothing failed that a rule would have prevented.

(6) Local clock against UTC: M1 dated entries by the machine's clock, corrected one label (`01:3xZ`) by an appended Correction, and both sessions settled on UTC and said so. No change; the second question fails. The Correction is the convention working, and no reader was misled.

(7) Eleven removals where Plan of Work lists nine rules, two test helpers the plan did not name, and the two starting verify runs read from the plan and not made. No change; none is a difference in outcome. Each is recorded in the Decision Log with its reason, and `skills/plan-execute/SKILL.md` allows the third.

(8) M2's Progress entry was reworded in place by the revision of 2026-12-23, before any milestone had a snapshot of it. No change; the first question fails. The Decision Log gives the condition that allowed it, and that condition cannot hold once a milestone has run.

Nothing was routed to `GOALS.md`, `docs/PRINCIPLES.md`, `plans/PLANS.md`, a skill or a capability card. Read for this pass and found to need nothing: `GOALS.md` (the work is inside scope, an admin route of the web service, and touches no reader-facing page), `docs/PRINCIPLES.md` (no template, adapter or analysis file changed), and `docs/capabilities/index.md` (the `doc-integrity` card, the nearest home of a uniqueness check, is `specced` and unbuilt, which `D70` already says). Lifecycle: the durable behaviour is in `docs/specs/operations.md`, the durable decision is record `0158`, and this file moves to `plans/completed/` in the commit after this one. Not decided by this pass, and the operator's: whether pull request #224 or this plan's merges first no longer matters to the numbers, but a pull request opened after the read above could still spend `0158` or `D253`, which is what is left of step (1) of `D253`.

## Context and Orientation

The repository is a Python 3.10 Flask application. The web process is one gunicorn worker with four threads (decision `0135`, `docs/decisions/0135-the-web-service-is-one-gunicorn-worker-with-four-threads.md`), started with two database limits: `PGCONNECT_TIMEOUT=10` and `PGOPTIONS=-c statement_timeout=30000`. The rule in `ARCHITECTURE.md` is that nothing under `src/docket/web/` executes SQL; it calls functions under `src/docket/services/`.

The allowlist lives in `src/docket/web/source_security.py`. `STATIC_ALLOWED_DOMAINS` is the six fixed domains. `load_municipality_hosts(urls_fn)` turns stored `base_url` values into hosts, `build_allowlist(urls_fn)` unions them with the fixed six, and `get_allowlist(urls_fn=None)` is what every caller uses: it returns the list in memory, and reads it again when it is due. `urls_fn` is a function that takes nothing and returns the stored values; when it is `None`, `get_allowlist` imports `docket.services.query.list_active_base_urls` at the moment of the call (the import is inside the function), and that service function owns the one SQL statement. Tests pass a plain function instead.

The module keeps three pieces of state. `_CACHE` is a pair, the time the list is next due (by `time.monotonic()`) and the list being served, or `None`. `_LAST_LOADED` is the last list a read that succeeded gave, or `None` when none has in this process. `_LAST_ATTEMPT_FAILED` is true from a failed read until the next that succeeds. `_CACHE_LOCK` is a `threading.Lock`; only the thread holding it asks the database.

Decision `0136` (`docs/decisions/0136-a-web-read-the-database-does-not-answer-is-logged-served-from-what-last-loaded-and-asked-again.md`) is the rule for a failed read, and this plan keeps all of it. A read that raises anything is logged in one line that begins `source allowlist: query failed` and names the error's type and text (a warning when a list had loaded, an error when none had); what is served is `_LAST_LOADED`, never a wider list, or the fixed six alone when `_LAST_LOADED` is `None`; the list is due again 30 seconds (`_RETRY_SECONDS`) after the failed attempt ended; the first read that succeeds afterwards logs `source allowlist: the database answered again`; and a thread that has a list to serve never waits for another thread's read. A list that was read successfully is due again after ten minutes (`_CACHE_TTL_SECONDS`).

`invalidate_cache()` sets `_CACHE` to `None` and keeps the other two. `forget_allowlist()` clears all three and is for tests.

The route is `refresh_source_security` in `src/docket/web/admin.py` (the function under the comment `Source-anchor domain allowlist refresh`). It is registered on the admin blueprint as `POST /admin/source-security/refresh`. Today its body is a call of `source_security.invalidate_cache()` and a return of the fixed text with 200. The blueprint's `require_login` hook redirects any request with no `admin_user` in the session to `/admin/login`; a GET answers 405 because the route lists POST alone. Neither changes.

The tests are in `tests/unit/test_source_security.py` (86 tests on 2026-11-24 and on 2026-12-23; the file has not changed between the two). The class `TestRefreshSourceSecurityRoute` builds the real application with `create_app()` and holds three tests: `test_post_invalidates_cache` (which asserts `source_security._CACHE is None` after the POST, the old behaviour, and is removed by M1), `test_get_returns_405` and `test_unauthed_post_redirects_to_login` (both stay unchanged). The class `TestAllowlistWhenTheQueryFails` holds the tests of decision `0136`, among them one that points the real service function at a local socket that accepts a connection and never answers (`test_a_database_that_never_answers_is_logged_and_the_loaded_list_is_kept`); M1's socket test is modelled on it. The module-level helpers `_make_urls_fn(urls)`, `_failing_fn` (raises `RuntimeError("DB down")`), `_expire()` (makes the list in memory due), `_records(caplog)`, `_LOGGER`, `_A` (`https://newcity.example.gov`) and `_B` (`https://othercity.example.org`) already exist there.

`tests/unit/test_admin_module_has_no_sql.py` reads `src/docket/web/admin.py` and fails if the module imports `docket.db` or `psycopg2` or calls anything named `db`, `db_cursor` or `execute`. The route after this work calls `source_security.refresh_allowlist()` and nothing else, so that test stays green and is not edited. `tests/services/test_query_source_hosts.py` tests `list_active_base_urls`; neither it nor `src/docket/services/query.py` is edited.

Where the old rule is stated in prose, and what becomes of each place. The search was `grep -rn -i 'invalidate_cache\|invalidat\|Next request will refresh\|refresh endpoint\|admin refresh\|source-security'` over `src`, `docs/specs`, `docs/birmingham`, `docs/runbooks`, `docs/decisions`, `ARCHITECTURE.md`, `AGENTS.md`, `GOALS.md` and `transcriber`, run on 2026-11-24 at `59a487b` and again on 2026-12-23 at `e589ce3`, when it printed the same places and no new one (the second run also searched `skills`, `docs/capabilities`, `content` and `tools`, which hold none).

- `src/docket/web/source_security.py`, module docstring ("forces the next call to read by calling :func:`invalidate_cache`"): M1 rewrites the sentence.
- `src/docket/web/source_security.py`, `invalidate_cache` docstring ("Used by the admin refresh endpoint") and `forget_allowlist` docstring ("the operator's refresh is :func:`invalidate_cache`"): M1 rewrites both.
- `src/docket/web/source_security.py`, `get_allowlist` docstring ("or after :func:`invalidate_cache` the last one that loaded"): left alone, still true of that function.
- `src/docket/web/admin.py`, the route's docstring and its returned text: M1 rewrites both.
- `src/docket/web/__init__.py`, the comment above the Jinja global `is_source_url_safe` ("The admin endpoint ``POST /admin/source-security/refresh`` invalidates the cache for instant onboarding"): left alone, because any change to that file fires `D34`; M2 records it on that row.
- `tests/unit/test_source_security.py`, the comment heading "Allowlist TTL cache + admin refresh endpoint" and the docstring of `TestRefreshSourceSecurityRoute` ("the admin endpoint that invalidates the cache"): M1 rewords the docstring; the heading is left alone.
- `docs/decisions/0136-...md` ("`invalidate_cache()` forces the next call to ask and keeps the last list"): left alone. A decision record is written once; M2's new record says what the route does now.
- `docs/specs/operations.md`, the Railway specifics paragraph that begins "The web service is started by the `Dockerfile`'s line": it states what the allowlist does when the database does not answer and does not mention the route; M2 adds the route. No other file under `docs/specs/` names the route.
- `docs/DEBT.md` row `D209`: M2 edits it as Plan of Work says.
- `docs/birmingham/06-reader-surfaces.md` (its Security line describes the allowlist and not the refresh) and `src/docket/web/templates/partials/source_anchor_button.html` (a comment that says the city hosts are "loaded at app init", which was already out of date before this plan and is not about the refresh): left alone.
- `plans/completed/` and `docs/superpowers/` are history and are not edited.

The debt rows this work passes by. For every file the Plan of Work edits, `docs/DEBT.md` was searched on 2026-11-24 for the file's path and its bare name, and the trigger column of each row that printed was read. The search was made again on 2026-12-23 at `e589ce3` and the list below is that day's: the rows `D209`, `D211`, `D7`, `D14`, `D215` and `D162` are word for word what they were, and the trigger of every other row named here is either unchanged from authoring or was read again.

- `D209`: paid in one clause only. The row stays open. M2 removes the refresh-route proposal from the Item, from the Where column and from the trigger, and leaves the unread request path, the production `base_url` reading and the three other proposals. The clause's reason, "a module `D7` still names", was already out of date: `D7` records `admin.py` as paid.
- `D209`, the web-logging clause ("the next plan that adds a web log line"): not tripped, because this plan adds no log line (Decision Log).
- `D211` (`load_municipality_hosts` drops a `base_url` it cannot read with no log line; trigger "the next plan that changes `load_municipality_hosts`"): not tripped, the function is not changed. It limits what "the read succeeded" means, since a skipped value still counts as a success; the count in the answer is what lets an admin notice, and M2 says so on the row.
- `D93`, which authoring listed here as the row each plan adds its `./tools/verify` readings to, is paid and deleted (plan `verify-inside-its-budget`, 2026-12-01), and no row takes its place. M2 writes nothing about verify's time in the register (Decision Log, 2026-12-23).
- `D7` (four web modules with SQL): not tripped. It no longer names `admin.py`, and none of its four modules is edited.
- `D14` (no CSRF token on the admin POST routes, issue #83; trigger "Before any second admin user or public launch"): not tripped. The route has no token today, like every other POST in `admin.py`, and gets none here. What changes is what a forged POST could cause, a database read where it was a cleared variable; the session cookie is `SameSite=Lax` outside development. M2 adds one sentence to the row.
- `D34`, `D162` and `D10` (each names `src/docket/web/__init__.py`): not tripped, the file is not edited. `D34` now counts three modules, not four (`src/docket/ai/batches.py` was paid on 2026-12-19), and still names this one; its dated sentences stand in its Why deferred cell.
- `D26`, `D119`, `D213`, `D214`, `D216` (each names `admin.py` for another route: the vote review pages, the calendar readers, the coverage list, the rescan route, the profile pages): not tripped; their triggers name those routes or an operator's look, not the module.
- `D215` (`tests/unit/test_admin_module_has_no_sql.py`; trigger "the next edit to the test"): not tripped, the test is not edited.
- `D192`, `D200`, `D203` (each names `source_security.py` for `is_url_safe` or `is_viewer_url`): not tripped; their triggers are a change to a template partial, a second city whose votes carry a page, and a change to `pdf_page.py`.
- Rows that name `docs/specs/operations.md` (`D4`, `D41`, `D43`, `D73`, `D105`, `D149`, `D174`, `D176`, `D178`, `D183`, `D189`, `D205`, `D206`, `D217`, `D222`, `D225`, `D227`, `D250`, as the search printed on 2026-12-23; `D82` and `D84`, which authoring listed, are paid and deleted): none has a trigger worded on an edit to the file; each waits on an event of its own (a merge or a deploy, a change to verify's check list, a change to another route, to `cycle-run.js` or to another test file).
- `D73` also names `docs/specs/index.md`, where M2 adds a clause to the `operations.md` row: not tripped. Its trigger is "the next change to verify's check list", and this plan does not change it.
- `D249` and `D252` (what `tools/removal-check` does not do, and six smaller faults of it): not tripped by running the tool. `D252`'s trigger is "the next change to `tools/removal_check.py` or `tools/removal-check`", and this plan changes neither. `D249`'s is the first milestone whose removal check needs something the tool lacks (a rule only a check that is not pytest holds, a `refused not-read` on a file a test reads through another program); M1's rules are held by pytest tests that import the two modules, so none is expected, and if M1 meets one it records it as a Surprises entry and M2 writes a dated sentence on the row. No row names `tests/removals`.

No other plan is in this tree: on 2026-12-23 at `e589ce3`, `plans/active/` holds this plan alone. Two other plans are authored and not run, each on a local branch of its own (`plan/birmingham-votes-carry-printed-numbers` and `plan/birmingham-matter-linking-retested`); neither is in this tree, and what they mean for this plan is only that each takes decision numbers and debt ids when it runs, which the numbering rule in Plan of Work already allows for. The highest numbers spent on `origin/main` at `e589ce3` are decision `0156` and debt row `D252`; this plan names no figure for its own. `gh pr list --state open` printed an empty list on 2026-11-24 and was not run again on 2026-12-23, when the revision was told to use no network beyond `git fetch origin`.

The branch `plan/allowlist-refresh-says-if-it-read` was cut from `origin/main` at `59a487b` and moved onto `origin/main` at `e589ce3` on 2026-12-23, before any milestone ran (Decision Log). `e589ce3` is the base. Any comparison with the base names `origin/main`, never the local `main`.

## Plan of Work

### M1: the route reads and answers

The goal is the behaviour. At the end, `refresh_allowlist` exists, the route calls it, and the tests below pass.

Tests first. In `tests/unit/test_source_security.py`, add a class `TestRefreshAllowlist` after `TestAllowlistWhenTheQueryFails` with `setup_method` and `teardown_method` calling `source_security.forget_allowlist()`, and these seven tests. Each calls `source_security.refresh_allowlist` as an attribute at the time of the call, so the file still collects before the function exists.

`test_a_refresh_reads_at_once_and_reports_the_list_it_read`: with nothing loaded, `refresh_allowlist(_make_urls_fn([_A]))` returns a result whose `error` is `None`, whose `served` holds `newcity.example.gov` and the six fixed domains (seven hosts), and whose `last_loaded_kept` is false; afterwards `source_security._CACHE` is not `None` and `get_allowlist` given a function that must not be called returns the same list.

`test_a_refresh_replaces_a_list_that_is_not_yet_due`: after `get_allowlist(_make_urls_fn([_A]))`, `refresh_allowlist` given a counting function that returns `[_B]` calls it once, and the list served holds `othercity.example.org` and no longer `newcity.example.gov`.

`test_a_refresh_that_fails_reports_the_error_and_keeps_the_last_list`: after `get_allowlist(_make_urls_fn([_A]))`, `refresh_allowlist(_failing_fn)` returns `error == "RuntimeError: DB down"`, `last_loaded_kept` true and a `served` that holds `newcity.example.gov`; one warning record on the logger `docket.web.source_security` begins `source allowlist: query failed`; and `source_security._CACHE[0] - time.monotonic()` is above 0 and at most `_RETRY_SECONDS`.

`test_a_refresh_that_fails_with_no_list_loaded_reports_the_fixed_domains`: with nothing loaded, `refresh_allowlist(_failing_fn)` returns `error == "RuntimeError: DB down"`, `last_loaded_kept` false and `served == STATIC_ALLOWED_DOMAINS`, and the one record is at error level.

`test_a_refresh_asks_inside_the_retry_interval_and_logs_the_recovery`: after `get_allowlist(_make_urls_fn([_A]))`, `_expire()` and `get_allowlist(_failing_fn)`, a `refresh_allowlist` given a counting function that returns `[_A]` calls it once and returns `error` `None`, and one record says `the database answered again`. This is the case that tells "a refresh always asks" from "a refresh obeys the 30 seconds": under the second rule the function would be called zero times and the kept list returned.

`test_a_caller_with_a_list_does_not_wait_for_a_refresh_in_flight`: after `get_allowlist(_make_urls_fn([_A]))` and `_expire()`, a thread runs `refresh_allowlist` with a function that sets an event and then blocks on a second event; once the first event is set, `get_allowlist` given a function that must not be called returns within 0.2 seconds a list holding `newcity.example.gov`; then the second event is set and the thread joined.

`test_a_refresh_waits_for_a_read_in_flight_and_then_reads`: after `get_allowlist(_make_urls_fn([_A]))` and `_expire()`, one thread runs `get_allowlist` with a blocking function as above; a second thread runs `refresh_allowlist` with a counting function that returns `[_B]`; 0.2 seconds later the second thread is still alive and the count is 0; when the first is released both join, the count is 1 and the refresh's result holds `othercity.example.org`. Under the other rule, a refresh that returns what is in hand, the second thread would finish at once with a count of 0.

In `TestRefreshSourceSecurityRoute`, delete `test_post_invalidates_cache`, reword the class docstring to say the endpoint reads the list in the request, and add five tests. Each signs in as the existing tests do (`sess["admin_user"] = "tester"`), and each replaces the service function with `monkeypatch.setattr("docket.services.query.list_active_base_urls", fn)`, which works because the module imports that name at the moment of the call.

`test_post_reads_the_database_and_says_how_many_hosts`: with a counting function that returns `[_A]`, the POST answers 200, `resp.mimetype == "text/plain"`, the body contains `read from the database: 7 hosts allowed` and `1 more`, the function was called once by the time the response returned, `source_security._CACHE` is not `None`, and `is_url_safe("https://newcity.example.gov/page")` is true.

`test_post_with_a_failing_read_answers_503_names_the_error_and_keeps_the_list`: after `source_security.get_allowlist(_make_urls_fn([_A]))`, with the service function replaced by `_failing_fn`, the POST answers 503, the body contains `RuntimeError: DB down` and `last list the database gave (7 hosts)`, and `is_url_safe("https://newcity.example.gov/page")` is still true.

`test_post_with_a_failing_read_and_no_list_loaded_says_only_the_fixed_domains`: with nothing loaded and `_failing_fn`, the POST answers 503 and the body contains `RuntimeError: DB down` and `only the 6 fixed domains`.

`test_a_database_that_never_answers_gives_503_and_names_the_timeout`: build the application first; then, as the existing socket test does, bind a socket on `127.0.0.1` port 0, `listen(8)` and never accept, set `docket.db.DATABASE_URL` to `postgresql://u:p@127.0.0.1:<port>/x` and `PGCONNECT_TIMEOUT` to `2` with `monkeypatch`, and POST with the real service function. The answer is 503, the body contains `OperationalError` and `timeout expired`, and the request took more than 1 and less than 8 seconds. This is the one test that runs the route against a database that does not answer, not a fake of one.

`test_unauthed_post_does_not_ask_the_database`: with a counting function in place and no session, the POST redirects to `/admin/login` and the count is 0. This one passes on today's code, which also asks nothing; it is there so the read cannot move ahead of the sign-in check.

Run the file on a throwaway database (Concrete Steps) and record what it prints: expected 11 failed and 86 passed (the file's 86, less the one deleted, plus twelve, eleven of them failing). Commit the tests, with the plan file in the same commit carrying that observation.

Then the code. In `src/docket/web/source_security.py`:

Move the body of `get_allowlist` that asks and stores (from the lazy import of `list_active_base_urls` through the final `return allowlist`, which is the `try`/`except` around `build_allowlist`, both log calls, and the writes to `_LAST_LOADED`, `_CACHE` and `_LAST_ATTEMPT_FAILED`) into a private function `_ask_and_store(urls_fn)` that the caller runs while holding `_CACHE_LOCK`. It returns a pair: the list now being served, and the error string (the same `"TypeName: text"` string the log line carries) or `None` when the read succeeded. The log lines' texts, levels and arguments do not change by a character. `get_allowlist` keeps everything before that point (the first look without the lock, the choice between waiting and returning the list in hand, the re-check inside the lock) and returns the first element of the pair.

Add `RefreshResult`, a `typing.NamedTuple` with `served: frozenset[str]`, `error: str | None` and `last_loaded_kept: bool`, and `refresh_allowlist(urls_fn=None) -> RefreshResult`, which takes `_CACHE_LOCK` with a blocking acquire, calls `_ask_and_store(urls_fn)` with no look at `_CACHE` first, and returns the pair with `last_loaded_kept` set to whether the read failed and `_LAST_LOADED` is not `None`. It never raises on a failed read. It does not call `invalidate_cache`: `_CACHE` keeps its list while the read is in flight, so a thread whose list is not due returns it without the lock, and a thread whose list is due finds the lock taken and returns the list in hand, both as decision `0136` requires.

Rewrite the three docstring sentences Context lists (the module's, `invalidate_cache`'s, `forget_allowlist`'s) and give `refresh_allowlist` a docstring that states the three rules of the Decision Log: it always asks, it waits for a read in flight and then asks, and a failure is the same event as any failed read.

In `src/docket/web/admin.py`, `refresh_source_security` becomes: call `source_security.refresh_allowlist()`; build the text; return a `flask.Response` with `mimetype="text/plain"` and the status. With `n = len(result.served)`, `f = len(source_security.STATIC_ALLOWED_DOMAINS)` and `r = source_security._RETRY_SECONDS`, the three texts are, each followed by one line break:

    Allowlist read from the database: {n} hosts allowed, the {f} fixed domains and {n - f} more from the active cities' base_url values.

    Allowlist not read from the database ({error}). Still serving the last list the database gave ({n} hosts). The next page that needs the list at least {r} seconds from now asks again; POST again to ask now.

    Allowlist not read from the database ({error}). No list has loaded in this process, so only the {f} fixed domains are allowed. The next page that needs the list at least {r} seconds from now asks again; POST again to ask now.

The first goes with 200 when `result.error` is `None`; the second with 503 when `result.last_loaded_kept`; the third with 503 otherwise. Rewrite the route's docstring to say this. `Response` is imported from `flask` beside the names the module already imports. The module gains no SQL and no import of `docket.db`.

Run the file again (expected 97 passed) and commit the code with the plan file.

Then the removal check, which shows that the new tests fail when a rule is taken out of the code and so test it. `skills/plan-execute/SKILL.md` owns the procedure and `docs/capabilities/removal-check.md` the tool's contract; in short, a removals file is one JSON object with a `tests` list (pytest paths or test ids) and a `removals` list, each removal an object with a `label` (one line, unique in the file), a `file` (a path from the repository root), a `find` (text that occurs exactly once in that file, copied from it exactly) and an optional `replace` (what stands in its place, nothing when absent), and optionally a `tests` list of its own or a `survives` reason. The tool applies each removal alone to a temporary copy of the tree, runs the tests in a fresh process on a database of its own, never writes the working tree, and may run beside `./tools/verify`. Write `tests/removals/allowlist-refresh-says-if-it-read/m1.json` with `tests` naming `tests/unit/test_source_security.py::TestRefreshAllowlist` and `tests/unit/test_source_security.py::TestRefreshSourceSecurityRoute`, and at least one removal for each of these rules, the `find` text taken from the code as the session wrote it. Where a rule is that something is not done (no look at `_CACHE` before asking), the removal's `replace` puts the other rule in.

In `src/docket/web/source_security.py`: a refresh asks even when the list in memory is not due (the other rule: return the list in memory when it is not due; `test_a_refresh_replaces_a_list_that_is_not_yet_due` and `test_a_refresh_asks_inside_the_retry_interval_and_logs_the_recovery` fail on it); a refresh waits for the lock (the other rule: a non-blocking acquire that returns the list in hand; `test_a_refresh_waits_for_a_read_in_flight_and_then_reads`); `last_loaded_kept` is true only when the read failed and a list had loaded; a failed refresh stores the kept list as due again after `_RETRY_SECONDS`; and the error string is returned, not `None`, when the read failed. In `src/docket/web/admin.py`: the status is 503 when `result.error` is not `None`; the choice between the second and third texts follows `result.last_loaded_kept`; the count in the first text is `len(result.served)`; and the response's type is `text/plain`.

Commit the file with the plan, then run `tools/removal-check tests/removals/allowlist-refresh-says-if-it-read/m1.json` on a clean tree, and record in this plan the command, the tool's first line (it names the commit, `tree clean` and the file's hash) and its last line. A removal the tool reports `survived` gets an assertion in one of the twelve tests, or a `survives` reason in the file and a Surprises entry; a `refused` line is a fault of the removal, to be mended and run again, never a result. The run is accepted when the tool exits 0 and its last line ends `As the file expects.` The command line was run on 2026-12-23 as far as its first refusal: with the file not yet written it printed `removal-check: refused file: tests/removals/allowlist-refresh-says-if-it-read/m1.json: cannot be read (No such file or directory).` and exited 2.

Last, `./tools/verify`. Commit with the plan file.

### M2: the documents

The goal is that every document that owns a fact this plan changed states it. No file under `src/` or `tests/` changes in M2.

`docs/specs/operations.md`: in the Railway specifics paragraph that begins "The web service is started by the `Dockerfile`'s line", directly after the sentence that ends "and the line `source allowlist: the database answered again` says when it is over.", insert:

    An admin can ask at once: `POST /admin/source-security/refresh` (`refresh_source_security` in `src/docket/web/admin.py`, through `refresh_allowlist`) reads the list in that request, whatever the ten minutes or the 30 seconds have left to run, and answers in plain text with what happened: 200 and `Allowlist read from the database: N hosts allowed, the 6 fixed domains and M more from the active cities' base_url values.` when the read succeeded, and 503 with `Allowlist not read from the database (<the error>).` and what is being served in the list's place when it did not (the last list the database gave, with its count, or only the six fixed domains when none has loaded in the process). A failed refresh is one more failed read: the same line is logged, the same list is kept, and the next page asks again 30 seconds later. The request waits for a read another thread has in flight and then makes its own, so under a database that does not answer it can last as long as two reads. No page has a button for it: signed in under `/admin/`, the admin runs `fetch('/admin/source-security/refresh', {method: 'POST'}).then(r => r.text().then(t => console.log(r.status, t)))` in the browser's console. A count that does not rise after a city is added means its `base_url` was not read as an address (`D211` in `docs/DEBT.md`).

If M1's Decision Log or Surprises changed a text or a rule, the inserted sentences follow what M1 recorded, not this draft.

`docs/specs/index.md`: in the `operations.md` row, after "what the source-link allowlist and the blog's posts do when the database does not answer and the log lines that say so", add ", what the admin's refresh of that allowlist answers".

A new decision record under `docs/decisions/`, in the form `docs/decisions/DECISION_FORMAT.md` gives (the sections of `0136` are Decision, Rationale, Date, Status). Its number is the lowest above every number spent on `origin/main` after a `git fetch origin` and on any open pull request at that moment; a milestone session can apply the refs half only, and says so in its Decision Log (`D70`). The plan does not name the figure. Its file name ends `-the-allowlist-refresh-asks-the-database-in-the-request-and-says-what-the-read-gave.md`. It records, from this plan's Decision Log and whatever M1 added: that the refresh asks in the request and answers 200 or 503 in plain text; that it always asks, whatever is due; that it waits for a read in flight and then reads; that a failed refresh is the same event as any failed read under `0136`, which it does not replace; that `invalidate_cache` is kept and no longer called by the application; and the alternatives each of those was chosen over.

`docs/DEBT.md`, row `D209`, four edits and no other change to the row. In the Item: "Four things an outside review of that plan proposed were not taken." becomes "Three things an outside review of that plan proposed were not taken."; the sentence that begins "`POST /admin/source-security/refresh` reading the database in the request" and the whole parenthesis after it, from "(2026-11-24: `D7` stopped naming `admin.py`" to "this row is overdue, not deferred.)", are deleted. In the Where column, ", `src/docket/web/admin.py` (`refresh_source_security`)" is deleted. In the Why deferred column, "each of the four proposals" becomes "each of the three proposals". In the trigger, the sentence "The refresh route: the next plan that touches `admin.py` (`D7`), or the first refresh pressed while a `source allowlist: query failed` line is in the log." is deleted.

`docs/DEBT.md`, a new row whose id is the lowest above every id spent on `origin/main` and on any open pull request (the same rule and the same limit as the decision number). Item: the operator's look at the refresh on production, which no factory session can make. Its steps, in order: after the pull request of this plan merges and `docket-web` is deployed from a clean `main` (`scripts/deploy.sh --service docket-web`), on the Legion, in the Windows browser, sign in at `https://docket.pub/admin/login`, open the browser's console on any `/admin/` page and run the `fetch` line given above; expected `200 Allowlist read from the database: 7 hosts allowed, the 6 fixed domains and 1 more from the active cities' base_url values.` (seven is the six and Birmingham's `bhamal.granicus.com`, production's one stored `base_url` as `D209` read it on 2026-11-23; another count is written down, not treated as a failure). Also unobserved and recorded in the row: whether Railway's proxy ends a request that lasts as long as two reads. Where: production; this plan (Validation and Acceptance). Trigger: the pull request of plan `allowlist-refresh-says-if-it-read` merges and `docket-web` is next deployed; the row is deleted when the answer has been seen and written into the row's deleting commit.

`docs/DEBT.md`, one dated sentence appended to each of three rows, each naming plan `allowlist-refresh-says-if-it-read`: to the Item of `D211` and of `D14`, and for `D34` to its Why deferred cell, where that row's earlier dated sentences stand. (Authoring named a fourth row, `D93`, for the `./tools/verify` readings; the row is paid and deleted, and no sentence about verify's time is written anywhere in the register.) `D211`: the refresh route now answers "read from the database" with a count for a read in which a `base_url` was skipped, so the count not rising is the one sign an admin gets. `D34`: the comment above `is_source_url_safe` in `src/docket/web/__init__.py` still says the refresh "invalidates the cache"; this plan left it because any change to the file fires this row, and whoever next changes the file rewords it. `D14`: `POST /admin/source-security/refresh` now makes a database read per request where it cleared a variable, which is what a forged request could cause.

## Concrete Steps

Every command is run from the root of the worktree, `.claude/worktrees/allowlist-refresh-says-if-it-read`, with that checkout's `venv/`.

The whole check, at the start and the end of each milestone session:

    ./tools/verify

It was run on 2026-12-23 at `f50e9bd` (the tree of `e589ce3` and this plan file) and exited 0 in 176 seconds; its lines are in Artifacts and Notes. It builds and drops its own databases. One run at a time in a checkout: a second `./tools/verify` started while the first runs is refused with exit 3 and touches nothing, so wait for the first and run again. The single-file command below uses a database of its own and may run beside it.

One test file on a throwaway database:

    DATABASE_URL=$(tools/test-db --suffix refresh 2>/dev/null) venv/bin/python -m pytest tests/unit/test_source_security.py -q -p no:cacheprovider -rfE > "$OUT" 2>&1; echo "exit $?"; tail -1 "$OUT"
    tools/test-db --drop --suffix refresh

`$OUT` is a file in the session's scratchpad, not in the repository; it keeps the whole output, and with `-rfE` it names each test that failed or errored. `--suffix refresh` builds a second throwaway database for this checkout, `docket_test_<hash>_refresh`, which `./tools/verify` neither rebuilds nor drops. Both lines were run on 2026-12-23 at `f50e9bd`: the first printed `exit 0` and `86 passed, 1 warning in 4.18s`, and the second printed nothing and exited 0. With `-k TestRefreshSourceSecurityRoute` added the first printed `exit 0` and `3 passed, 83 deselected, 1 warning in 1.24s`. (Authoring ran the same file on the unnamed database on 2026-11-24 at `59a487b` and read `86 passed` and `3 passed, 83 deselected`.) A bare `pytest` without the `DATABASE_URL=$(tools/test-db ...)` prefix is refused by `tests/conftest.py` before collection in a worktree whose `.env` names `docket_db`: run that way on 2026-12-23 it exited 2 with `tests: refusing to run against database 'docket_db'`. Never run it against any other database.

Expected after M1's tests are committed and before its code (not observed; the session records what it sees): `exit 1` and `11 failed, 86 passed`. Expected after M1's code: `exit 0` and `97 passed`, and with `-k TestRefreshSourceSecurityRoute`, `7 passed, 90 deselected`.

M1's removal check, after the code and the removals file are committed and the tree is clean:

    tools/removal-check tests/removals/allowlist-refresh-says-if-it-read/m1.json; echo "exit $?"

Expected (not observed, the file does not exist yet): a first line beginning `removal-check: commit ` that says `tree clean`, one `baseline 1 ok: 14 passed` line (the seven tests of `TestRefreshAllowlist` and the seven `TestRefreshSourceSecurityRoute` holds after M1, two kept and five new), one line per removal, a last line ending `As the file expects.`, and `exit 0`. Progress and timings go to standard error.

M2's checks, each given with what it printed on 2026-11-24 at `59a487b` and again on 2026-12-23 at `e589ce3` (the same value on both days but for the last, as said there) and what it is expected to print after M2:

    grep '^| D209 ' docs/DEBT.md | grep -c -e 'source-security' -e 'refresh_source_security' -e 'The refresh route' -e 'Four things'

printed `1`; expected `0`. `grep -c` counts lines, and the row is one line.

    grep '^| D209 ' docs/DEBT.md | grep -c -F 'Three things an outside review of that plan proposed were not taken'

printed `0`; expected `1`.

    grep '^| D209 ' docs/DEBT.md | grep -c -F 'Web logging: the first time'
    grep '^| D209 ' docs/DEBT.md | grep -c -F 'The health check: the first deploy'
    grep '^| D209 ' docs/DEBT.md | grep -c -F 'The shared helper: a third module'

each printed `1`; each expected `1`.

    grep -c 'source-security/refresh' docs/specs/operations.md

printed `0`; expected `1` (the paragraph is one line).

    ls docs/decisions | grep -c 'allowlist-refresh'

printed `0`; expected `1`.

    grep -c 'allowlist-refresh-says-if-it-read' docs/DEBT.md

printed `0` on 2026-11-24 and `1` on 2026-12-23 (row `D70` has named this plan's branch since plan `removal-check-is-a-committed-tool` took its numbers); expected `5`, one line each for the new row and rows `D211`, `D34`, `D14` and `D70`. Row `D209` does not name the plan. A sixth line means M1 met a `D249` case and M2 wrote on that row, which the session says beside the count.

Every commit of a milestone session changes this plan file (decision `0037`), a Progress entry's text is never reworded, and git hooks are never bypassed.

## Validation and Acceptance

M1 is accepted when all of these hold, each observed by the session and recorded with what was printed.

The single-file command prints `97 passed`. Before the code was written, with the tests committed, it printed 11 failed: the seven of `TestRefreshAllowlist` and four of the five new route tests; `test_unauthed_post_does_not_ask_the_database` passes before and after.

The removal check exits 0 on a clean tree with a last line ending `As the file expects.`, and the plan records the command, the tool's first line and its last.

`./tools/verify` prints `verify: all 7 checks passed` and exits 0. Its fast-tier total is expected to be `4997 passed` (the run of 2026-12-23 at `f50e9bd` printed `4986 passed, 5 skipped, 4 xfailed`; twelve tests added and one removed, none parametrized); the integration total, `1227 passed`, the producer suite's, `147 passed`, and the removal check's self-test, `101 passed`, are expected unchanged, since the removals file adds no test. The line before the last is the budget line, `verify: <N>s of the 360 s budget (AGENTS.md Commands).`; the session records its seconds, and one that reads `OVER BUDGET` does not fail this clause, because it does not change verify's exit status, and is written as a Surprises entry. (Authoring, at `59a487b`, expected `3965 passed` from `3954`, with `1182 passed` and six checks.)

`tests/unit/test_admin_module_has_no_sql.py` passes inside that run, which shows the route still executes no SQL.

`git diff --stat origin/main -- src/docket/web/__init__.py src/docket/services/query.py` prints nothing.

M2 is accepted when the eight greps of Concrete Steps print their expected values, `git diff --stat <the commit the M2 session started from> -- src tests` prints nothing, and `./tools/verify` exits 0 with `plans: 1 of 1 ok` and `verify: all 7 checks passed`.

The operator's step, after the merge, is not part of either milestone and no session takes it. On the Legion, in the WSL terminal, in the main checkout of docket-pub on a clean `main`: `scripts/deploy.sh --service docket-web`. Then in the Windows browser, signed in at `https://docket.pub/admin/login`, in the console of any `/admin/` page:

    fetch('/admin/source-security/refresh', {method: 'POST'}).then(r => r.text().then(t => console.log(r.status, t)))

Expected: `200 Allowlist read from the database: 7 hosts allowed, the 6 fixed domains and 1 more from the active cities' base_url values.` Neither the deploy nor the console line was run by the author. The row M2 writes in `docs/DEBT.md` carries these steps until the operator has made them.

## Idempotence and Recovery

Every edit is to a tracked file and is undone by `git checkout` of that file or a revert of its commit. The tests keep their state in module variables that `forget_allowlist()` clears in each class's setup and teardown, so the file can be run any number of times. `tools/test-db --suffix refresh` rebuilds that one database from the migrations on each call and `tools/test-db --drop --suffix refresh` removes it; if a single-file run is interrupted, run the drop once before the next. `./tools/verify` drops its own databases on every exit path, and a second run started while one is going is refused with exit 3 and changes nothing. `tools/removal-check` works on a temporary copy and a database named from the copy's path, and leaves the working tree as `git status --porcelain` found it.

If a session ends inside M1 after the failing tests are committed, the next session finds the tests in place, reads this plan's Progress and Surprises for what was recorded, and writes the code. If it ends with the code uncommitted in the tree, the next session reads the changed files against Plan of Work, runs the checks on them, and commits them or mends them.

A thread test that hangs means a blocking function was not released: each such test sets its release event in a `finally` and joins its threads with a timeout.

Nothing in this plan touches production, the migrations, or a database row.

## Artifacts and Notes

The `./tools/verify` run of 2026-12-23 at `f50e9bd` (the tree of `e589ce3` and this plan file), exit 0. This is the baseline:

    verify: pytest tiers run with -n auto on 8 cores.
    4986 passed, 5 skipped, 4 xfailed, 10 warnings in 48.43s
    1227 passed, 17 warnings in 30.37s
    judge fixtures: 12 of 12 passed
    workflows: 2 of 2 ok
    workflows-stub: 5 of 5 ok
    147 passed, 1 warning in 11.56s
    plans: 1 of 1 ok
    101 passed, 1 warning in 81.66s (0:01:21)
    verify: test-db ... ok (0s)
    verify: unit+web+services ... ok (51s)
    verify: integration ... ok (31s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (12s)
    verify: plans ... ok (0s)
    verify: removal-check-fixtures ... ok (81s)
    verify: 176s of the 360 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 176s.

(The `test-db` line also prints the database's URL, left out here.) `AGENTS.md` Commands states the budget, 360 seconds, and about 170 seconds for a run on this machine.

Kept as history and no longer the baseline, the author's `./tools/verify` run on 2026-11-24, begun at `59a487b` with no plan file in the tree, exit 0:

    3954 passed, 5 skipped, 4 xfailed, 2 warnings in 205.54s (0:03:25)
    1182 passed, 2 warnings in 134.51s (0:02:14)
    147 passed, 1 warning in 10.65s
    plans: no active plans
    verify: test-db ... ok (1s)
    verify: unit+web+services ... ok (207s)
    verify: integration ... ok (135s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: all 6 checks passed in 354s.

On that day the run was about twice the 180-second budget `AGENTS.md` then stated, and row `D93` held the history of that difference. Plan `verify-inside-its-budget` has since put the pytest checks on one worker per core, set the budget at 360 seconds, and deleted the row; this plan writes its readings in its own Progress evidence and nowhere else.

The route today, for comparison (`src/docket/web/admin.py`, lines 334 to 338 at `e589ce3`, unchanged since authoring):

    source_security.invalidate_cache()
    return (
        "Allowlist cache invalidated. Next request will refresh from DB.",
        200,
    )

M1, the tests before the code (2026-12-23, M1 session, the tree of `1eb8ab3` with `tests/unit/test_source_security.py` edited and nothing under `src/` changed). The single-file command of Concrete Steps printed `exit 1` and `11 failed, 86 passed, 1 warning in 4.73s`, and its `-rfE` lines name the eleven: in `TestRefreshSourceSecurityRoute`, `test_post_reads_the_database_and_says_how_many_hosts`, `test_post_with_a_failing_read_answers_503_names_the_error_and_keeps_the_list`, `test_post_with_a_failing_read_and_no_list_loaded_says_only_the_fixed_domains` and `test_a_database_that_never_answers_gives_503_and_names_the_timeout`; and all seven of `TestRefreshAllowlist`. `test_unauthed_post_does_not_ask_the_database` passed. The drop line printed nothing.

M1, after the code (M1 session, 2026-12-24 01:3xZ; the session's earlier entries are dated 2026-12-23 by the machine's local clock, and by UTC every one of them is 2026-12-24). With `src/docket/web/source_security.py` and `src/docket/web/admin.py` edited as Plan of Work says, the single-file command printed `exit 0` and `97 passed, 1 warning in 6.53s`; with `-k TestRefreshSourceSecurityRoute` added, `exit 0` and `7 passed, 90 deselected, 1 warning in 3.43s`; and with `tests/unit/test_admin_module_has_no_sql.py` named beside the file, `exit 0` and `109 passed, 1 warning in 6.62s`. The drop line printed nothing.

M1, the removals file (M1 session, 2026-12-24). `tests/removals/allowlist-refresh-says-if-it-read/m1.json` names the two test classes and holds eleven removals, at least one for each rule Plan of Work lists: six in `src/docket/web/source_security.py` (asks when not due; waits for the lock; `last_loaded_kept` only when the read failed, and only when a list had loaded, one removal each; the kept list due after `_RETRY_SECONDS`; the error string returned) and five in `src/docket/web/admin.py` (503 with the kept list, and 503 with none loaded, one removal each; the choice of text by `last_loaded_kept`; the count; `text/plain`). The file is committed before the tool is run on it; what the tool printed is the next entry.

M1, the removal check (M1 session, 2026-12-24, on a clean tree at `7f5006a`; `git status --short` printed nothing before it). The command was `tools/removal-check tests/removals/allowlist-refresh-says-if-it-read/m1.json; echo "exit $?"`. Its first line, its baseline line, its last line and the status:

    removal-check: commit 7f5006a04807 tree clean | removals tests/removals/allowlist-refresh-says-if-it-read/m1.json sha256 af9874b1deaa | 11 removals | 1 test sets | timeout 300s
    removal-check: baseline 1 ok: 14 passed (tests/unit/test_source_security.py::TestRefreshAllowlist tests/unit/test_source_security.py::TestRefreshSourceSecurityRoute)
    removal-check: 11 tried: 11 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
    exit 0

Each of the eleven lines between read `failed`. The first test each named: 001 `test_a_refresh_replaces_a_list_that_is_not_yet_due` (5 of 14 failed), 002 `test_a_refresh_waits_for_a_read_in_flight_and_then_reads` (1), 003 `test_a_refresh_reads_at_once_and_reports_the_list_it_read` (1), 004 `test_a_refresh_that_fails_with_no_list_loaded_reports_the_fixed_domains` (2), 005 and 006 `test_a_refresh_that_fails_reports_the_error_and_keeps_the_last_list` (1 and 5), 007 and 009 `test_post_with_a_failing_read_answers_503_names_the_error_and_keeps_the_list` (1 and 2), 008 `test_post_with_a_failing_read_and_no_list_loaded_says_only_the_fixed_domains` (2), 010 and 011 `test_post_reads_the_database_and_says_how_many_hosts` (2 and 2). No assertion was added after the commit that holds the tests failing.

M1, the closing `./tools/verify` (M1 session, 2026-12-24, at `7f5006a`, tree clean), exit 0:

    4997 passed, 5 skipped, 4 xfailed, 10 warnings in 42.04s
    1227 passed, 17 warnings in 27.74s
    judge fixtures: 12 of 12 passed
    workflows: 2 of 2 ok
    workflows-stub: 5 of 5 ok
    147 passed, 1 warning in 10.56s
    plans: 1 of 1 ok
    101 passed, 1 warning in 77.03s (0:01:17)
    verify: unit+web+services ... ok (44s)
    verify: integration ... ok (29s)
    verify: transcriber ... ok (11s)
    verify: removal-check-fixtures ... ok (77s)
    verify: 161s of the 360 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 161s.

The four totals are the four Validation and Acceptance expects. After it, `git diff --stat origin/main -- src/docket/web/__init__.py src/docket/services/query.py` printed nothing (`origin/main` is `e589ce3`; no fetch was made by this session). The commit that ticks M1 changes this plan file alone, so `7f5006a` is the commit of a passing run for the M2 session's starting check.

M2, the documents (M2 session, 2026-12-24, on the tree of `40f834a` with `docs/specs/operations.md`, `docs/specs/index.md` and `docs/DEBT.md` edited and `docs/decisions/0157-the-allowlist-refresh-asks-the-database-in-the-request-and-says-what-the-read-gave.md` added). The eight greps of Concrete Steps, in their order, printed `0`, `1`, `1`, `1`, `1`, `1`, `1` and `5`; the five lines of `docs/DEBT.md` that name the plan begin `| D14 `, `| D34 `, `| D70 `, `| D211 ` and `| D253 `. `git diff --stat 40f834a -- src tests` printed nothing. Each of the rows `D14`, `D34`, `D209`, `D211` and `D253` still splits into five cells on ` | `. The edits were made by a script that refused to write unless each text it replaced occurred exactly once.

M2, the closing `./tools/verify` (M2 session, 2026-12-24, at `46f9302`, tree clean before and after), exit 0:

    4997 passed, 5 skipped, 4 xfailed, 10 warnings in 40.97s
    1227 passed, 17 warnings in 27.71s
    judge fixtures: 12 of 12 passed
    workflows: 2 of 2 ok
    workflows-stub: 5 of 5 ok
    147 passed, 1 warning in 10.53s
    plans: 1 of 1 ok
    101 passed, 1 warning in 77.15s (0:01:17)
    verify: unit+web+services ... ok (43s)
    verify: integration ... ok (28s)
    verify: transcriber ... ok (11s)
    verify: removal-check-fixtures ... ok (77s)
    verify: 161s of the 360 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 161s.

The commit that ticks M2 changes this plan file alone.

## Interfaces and Dependencies

No new library. At the end of M1, `src/docket/web/source_security.py` defines, beside what it defines today:

    class RefreshResult(NamedTuple):
        served: frozenset[str]      # the list being served when the refresh returned
        error: str | None           # None when the read succeeded, else "TypeName: text"
        last_loaded_kept: bool      # the read failed and served is the last list the database gave

    def refresh_allowlist(
        urls_fn: Callable[[], Iterable[str | None]] | None = None,
    ) -> RefreshResult: ...

    def _ask_and_store(
        urls_fn: Callable[[], Iterable[str | None]] | None,
    ) -> tuple[frozenset[str], str | None]: ...   # caller holds _CACHE_LOCK

`get_allowlist`, `invalidate_cache`, `forget_allowlist`, `build_allowlist`, `load_municipality_hosts`, `is_url_safe` and `is_viewer_url` keep their signatures and behaviour. `urls_fn` of `None` means `docket.services.query.list_active_base_urls`, imported at the moment of the call, which is the one edge from the web layer to the services this work uses and one `ARCHITECTURE.md` allows.

`refresh_source_security` in `src/docket/web/admin.py` keeps its name, its path and its method, and returns a `flask.Response` of type `text/plain` with status 200 or 503 and one of the three texts Plan of Work gives.

## Revision note

2026-11-24, authoring. This is the first version of the plan, written from the operator's goal and a scoping brief that is not committed as a file; its content is in Purpose and Context above. What the plan deliberately leaves out, from that brief and from the author's own research: the other three proposals of `D209` (logging for the web process, a Railway health check address, a shared keep-and-ask-again helper), which the goal says stay deferred under their own triggers; `D209`'s main subject, the reading of the request path for other handlers that answer with a default, and its re-read of production's `base_url` rows; a CSRF token on this route (`D14`, issue #83), which is a change to every admin POST; `D211`, the `base_url` that is skipped with no log line, which limits what "read" means and keeps its own trigger; a button or page for the refresh, since the goal is what the route does and says; the four web modules `D7` still names; any rewriting of decision `0136`, which is kept whole and joined by a new record; any edit to `src/docket/web/__init__.py`, whose one out-of-date comment is recorded on `D34` instead; the removal of `invalidate_cache`; a `Retry-After` header; and the deploy, which is the operator's, from a clean `main` after the merge. Three observations of the brief are not work for this plan: the local `main` ref was behind `origin/main` when the brief was written (the plan's checks name `origin/main`), the slug was free, and the GitHub MCP server did not connect in the scoping session or in the authoring session, where `gh` was used instead.

2026-12-23, revision before any milestone, by a Claude Code session at the operator's request. The branch was moved onto `origin/main` at `e589ce3` (248 commits after the `59a487b` it was cut from) and every section was read against that tree. The goal, the scope, the design, the twelve tests, the three texts and the two milestones are unchanged, because none of the files the plan edits under `src/` or `tests/` changed in between. What changed, and why. (1) Debt rows that no longer exist: `D93`, `D82` and `D84` are paid and deleted, so M2 no longer writes a sentence on `D93` (its Progress entry was reworded in place, which the Decision Log records and which is allowed only because no milestone has run), Context's lists were made again by the grep, and six rows the grep now prints were added to them with `D10`, `D249` and `D252`. (2) The check command: `./tools/verify` has seven checks, runs in about 176 seconds against a 360-second budget and refuses a second run with exit 3, so the baseline in Artifacts and Notes is the run of this date and the expected totals are `4997`, `1227`, `147` and `101`. (3) The single-file command takes `--suffix refresh`, keeps its output in a file and prints its exit status. (4) The removal check is made with `tools/removal-check` on `tests/removals/allowlist-refresh-says-if-it-read/m1.json` (decision `0156`), and Plan of Work names the rules the file covers. (5) The count of `docs/DEBT.md` lines naming this plan starts at 1, because `D70` names it, and still ends at 5. The Validation clauses re-read against the changed rules: M1's verify clause (seven checks, the new totals, the budget line), M1's new removal-check clause, M2's count of five, and M2's verify clause; the single-file totals (`11 failed, 86 passed`, then `97 passed`) depend on nothing that changed. Not done by this revision: no code, test or document other than this file was changed; the open pull requests and production were not read; the operator's expected `7 hosts` still rests on `D209`'s reading of production on 2026-11-23.
