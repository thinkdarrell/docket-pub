# Run `./tools/verify` in parallel so it fits its budget, and make every statement of its duration true

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

`./tools/verify` is the one command that says a change is safe. Every milestone session runs it at its start and its end, the factory's preflight and judge run it again, and the GitHub job that gates `main` runs nothing else. `AGENTS.md` says it takes "about 150 seconds; budget 180 s". On the eight-core development machine it took 367 seconds on the day this plan was written, and in continuous integration 448 to 590 seconds. The factory's own prompts tell agents to give the call "a timeout of at least 300000 milliseconds; it takes about 150 seconds", and a timeout of 300 seconds is now shorter than the run.

After this plan, `./tools/verify` runs the same tests, with the same meaning of pass and fail, in about 80 seconds on the development machine, because the two pytest checks run on every core, each worker process on a throwaway database of its own. `AGENTS.md` states the duration that was observed and one budget, 240 seconds, that the development machine and the slower continuous-integration runner both fit. Verify prints its time against that budget on every run, so the next drift is seen on the day it starts and not eleven plans later. The factory's prompts give a timeout that exceeds the budget, from one constant per script. A second `./tools/verify` in the same checkout is refused with one line that names the cause, where today the two runs silently rebuild the database under each other and both fail.

How to see it working: in this worktree, run `./tools/verify`. The summary lines name the same six checks as today, the pytest totals equal those of a serial run of the same tree (`VERIFY_WORKERS=0 ./tools/verify`), the line before the last reads `verify: <N>s of the 240 s budget (AGENTS.md Commands).`, and the last line reads `verify: all 6 checks passed in <N>s.` with N at or under 120.

## Progress

- [x] (2026-12-02 03:17Z) M1: the test tiers run in parallel by hand: `tools/test-db --suffix` builds a named database, `tests/conftest.py` gives each pytest-xdist worker a database of its own and keeps the migration files on one worker in collection order, and `-n auto --dist loadfile` reports the totals the serial run reports
- [x] (2026-12-02 03:46Z) M2: `./tools/verify` runs the two pytest tiers in parallel, refuses to start while another run holds the checkout, prints its time against the budget `AGENTS.md` Commands states, and finishes inside that budget on the development machine with the serial run's totals
- [x] (2026-12-02 03:55Z) M3: the workflow scripts tell their agents a timeout that exceeds the budget from one constant per script, the reviewers are told to test on a database of their own, and a committed stub runtime under `tools/fixtures/workflows/` runs both scripts' control flow
- [x] (2026-12-02 04:04Z) M4: the closing documents: `docs/specs/operations.md` describes the parallel run, the two skills' figures point at `AGENTS.md`, the decisions are graduated, and `docs/DEBT.md` loses the rows paid and dates the rows re-deferred

## Surprises & Discoveries

As authored on 2026-12-01, nothing has been executed. What the author's own measurements turned up while writing the plan is recorded here because two of the findings shape the milestones.

- Observation (authoring, 2026-12-01): eight tests of the integration tier pass in a serial run only because an earlier test left a meeting row behind. `tests/integration/test_search_vector_v3.py` takes "any meeting" from the database and skips when there is none.
  Evidence: on fresh per-worker databases, `pytest tests/integration -n 8 --dist loadfile -rs` printed `SKIPPED [8] tests/integration/test_search_vector_v3.py:36: No meetings in DB — run migrations and seed data first` and `1204 passed, 8 skipped`, three runs out of three, where the serial tier prints `1212 passed`. M1 mends the file so the eight run on an empty database.

- Observation (authoring, 2026-12-01): the integration tier cannot be run twice on the same databases, in parallel or serially.
  Evidence: a second `-n 8` run on the worker databases the first had used printed `2 failed, 1202 passed, 8 skipped`: `test_033_up_refreshes_mv_with_filter` (the materialised view left at migration 022's definition, which is debt row `D38`) and `test_discrepancy_requires_one_event` (`duplicate key ... (1, test-035-check) already exists`, a row an earlier run left). So every pytest run that uses workers must start them on databases built for that run; the design below builds them at the start of each pytest invocation.

- Observation (M1, 2026-12-02): `tools/test-db --drop` can be refused by the server while an autovacuum worker is in the database, and before this milestone the script had no answer to that. `DROP DATABASE ... WITH (FORCE)` checks that the caller may terminate every process in the database; the local `docket` role is not a superuser, and an autovacuum worker has no role it could hold. One database made the race rare; nine per run (the base and eight workers') met it on the session's first by-hand run of both tiers.
  Evidence: after the two parallel tier runs, `tools/test-db --drop` printed `ERROR:  permission denied to terminate process` and `DETAIL:  Only roles with privileges of the role whose process is being terminated or with privileges of the "pg_signal_backend" role may terminate this process.`, and the listing still showed `docket_test_a045a44c_gw3` to `_gw7`; a second `--drop` seconds later removed them. Four more two-tier runs did not meet it. Induced on a scratch database (`tools/test-db --suffix avtest`, a 3,000,000-row table written twice, then polling `pg_stat_activity` until a process with no role shown appeared in it, which took under three seconds): `DROP DATABASE IF EXISTS "docket_test_a045a44c_avtest" WITH (FORCE)` printed the same error and exit 1, and the plain `DROP DATABASE IF EXISTS` that followed exited 0 and the database was gone. `pg_stat_activity` shows this role neither the role nor the `backend_type` of that process (both null), so "autovacuum worker" is inferred from when it appears and from the plain drop stopping it, not read. After the mend (Decision Log), the same induced state with a `psql` session also held open on the database (`select pg_sleep(60)`): `tools/test-db --drop --suffix avtest` exited 0 and the listing was empty. PostgreSQL here is 18.6; `autovacuum_naptime` is `1min`.

- Observation (M1, 2026-12-02): nothing committed tests the three additions to `tests/conftest.py` or `build_worker_databases`; a unit test cannot start workers or reach a server it may build on. They are held by the by-hand runs recorded in Artifacts and Notes (the totals, the pin, the guard, the three refusals, and three scratch tests that each wrote the database its worker was connected to), and from M2 on by every `./tools/verify`, whose two tier checks fail or lose their totals if a hook stops working. The drop's fallback is likewise held only by the induced run above.
  Evidence: the removal check (Artifacts and Notes) covers `tests/support/parallel.py`'s pure pieces and `tools/test-db`'s refusals, 23 removals, each failing a test; it has no removal for the hooks.

- Observation (M1, 2026-12-02): one parallel run of the fast tiers, of 27 made in the session, printed `4059 passed, 5 skipped, 4 xfailed, 10 warnings, 2 errors in 36.69s`. Which two tests, and what the errors said, is not known: the line was run as Concrete Steps writes it, through `tail -1`, which kept the totals and threw the rest away. This is the carve-out against M1's acceptance, and it is unexplained.
  Evidence: the run was the first after commit `16a1907`, on that tree. The 26 other runs printed `4061 passed, 5 skipped, 4 xfailed`: one before the drop was mended, four in the sampling runs of the first observation above, and 21 after the errored run on the same tree, 19 of them one after another with `-rfE` and the whole output kept in the session scratchpad, to catch it, which they did not. Two errors and two fewer passes means two tests whose setup or teardown raised, not two failed assertions. What was ruled out by looking: the fast tiers hold no test that creates or drops a database (`grep -rlE "CREATE DATABASE|DROP DATABASE|pg_terminate_backend" tests` names only `tests/integration/test_analytics_views.py`); the server was not out of connections (a run sampled every quarter second peaked at 7 sessions against `max_connections` 100). Not ruled out: an autovacuum worker in a worker's database at the wrong moment, which is the one thing this session saw the server do to these databases unasked; a fixture that waits on a subprocess with a time limit while eight workers load eight cores. The session did not find the tests, so it mended nothing, and excluded nothing. The next session that sees an `error` in a parallel tier has the output if it does not pipe the run through `tail -1`; from M2 on `./tools/verify` prints each check's whole output above its summary line, so it will be kept there. Concrete Steps now says so for the by-hand lines.

- Observation (M1, 2026-12-02): the integration tier under workers printed `1212 passed` and no skip on every one of its ten runs in the session (27 to 31 s), so the eight tests of `tests/integration/test_search_vector_v3.py` run on a fresh database and nothing else in the tier leaned on a leftover.
  Evidence: Artifacts and Notes, M1.

- Correction (M1, 2026-12-02, appended after the closing commit `8b59090`): the session miscounted its own runs in the two entries above and in Outcomes. Recounted from the session's commands: the fast tiers were run under workers 25 times, not 27: one first run, three in the sampling rounds, the errored run, then 20 (the 19 kept with `-rfE` and one more while the server's sessions were sampled). So the errored run is one in 25, and 24 printed `4061 passed, 5 skipped, 4 xfailed`: four before it and 20 after. The integration tier was run under workers seven times, not ten, each `1212 passed`. Nothing else in those entries changes.
  Evidence: the counts are of the commands the session ran; the 19 kept logs are `fast-rep-1.log` to `fast-rep-19.log` in the session scratchpad, which does not outlive the session.

- Observation (M2, 2026-12-02): with pytest-xdist's import blocked, all three pytest checks fail, not the two tier checks the Plan of Work expected, and the run takes one second. pytest loads the plugin through its entry point whether or not `-n` is given, so the producer suite, which has no `-n`, stops on the same `ImportError`. The clause Concrete Steps set (the line naming the fix is printed and the run fails) holds.
  Evidence: the line of Concrete Steps with the scratchpad in place of `${TMPDIR:-/tmp}` printed `verify: pytest-xdist is not installed in this checkout's venv; run: venv/bin/pip install -e ".[dev]"`, then `unit+web+services ... FAILED (0s)`, `integration ... FAILED (0s)`, `transcriber ... FAILED (0s)`, the other three `ok`, `verify: 3 of 6 checks failed in 1s.` and exit 1, each failing check's output ending `E   ImportError: blocked for the demonstration`. This is a blocked import, not an absent package: a venv that truly lacks pytest-xdist was not built in this session, and there pytest would be expected to refuse `-n` in the two tier checks only, which is not observed.

- Observation (M2, 2026-12-02): a Verify line with no budget fails verify, through the unit test M1 wrote, as well as printing the third form of the budget line. So of the budget line's three forms, the third never appears beside a passing run of this tree.
  Evidence: with `budget 240 s` changed to `budget unstated` in an uncommitted `AGENTS.md`: `FAILED tests/unit/test_parallel_support.py::test_budget_pattern_reads_a_positive_integer_from_agents_md`, `1 failed, 4060 passed, 5 skipped, 4 xfailed`, `verify: no budget found on the Verify line of AGENTS.md Commands (expected "budget <N> s").` on the line after `verify: plans ... ok (0s)`, `verify: 1 of 6 checks failed in 78s.`, exit 1; `git checkout AGENTS.md` afterwards.

- Observation (M2, 2026-12-02): no committed test holds what M2 added to `tools/verify` (the lock, the three forms of the budget line, the kept exit status of the re-run line, the cores line). Each is held by the by-hand runs in Artifacts and Notes and by nothing that runs again. Two arms were not exercised at all: `verify: flock not found; running without the checkout lock.` (taking `flock` off `PATH` takes `psql` with it here, both being in `/usr/bin`) and the skipped lock when `venv/` is missing. The Plan of Work asked for no such test; a test of verify that runs verify would cost a run of verify.
  Evidence: `grep -rln "verify.lock\|OVER BUDGET" tests tools/fixtures` was not run to show this; it is read from the session's own edits, which touched `tools/verify`, `AGENTS.md` and this file only (`git diff --stat 2714aca HEAD`).

- Observation (M2, 2026-12-02): the eight verify runs of this session that used workers (six passing in full, one with the broken test, one with the budget removed) each printed `4061` tests accounted for in the fast tiers and `1212 passed` in the integration tier, and none printed an `error`. The unexplained two errors of M1 did not recur; with M1's 25 by-hand runs that is one fast-tier run in 33 and still unexplained.
  Evidence: the totals lines in Artifacts and Notes, M2; `grep -c " error" ` over the eight logs was not made as one command, the count is from reading each run's totals line as it was printed.

- Correction (M2, 2026-12-02, appended after commit `3e744b8`): two Evidence lines above said a command was not run; both have now been run, after the closing run. `grep -rln "verify.lock\|OVER BUDGET" tests tools/fixtures` printed nothing and exited 1, so no test or fixture names the lock or the budget line. Over the eight logs of runs that used workers (the first run, the lock's first run, the leftover-pid run, the side-by-side parallel run, the over-budget run, the broken-test run, the no-budget run, and the closing run, which is the sixth passing one and was made after that entry was written), a count of totals lines holding `error` printed `0` for each. The entry's "eight runs, six passing" is therefore true only with the closing run counted.
  Evidence: the two commands, run at `3e744b8` on a clean tree; the logs are `verify-*.log` in the session scratchpad, which does not outlive the session.

- Observation (M3, 2026-12-02): one rule of the stub runtime is held by no committed scenario, and nothing committed shows the stub failing at all. With "an agent whose label matches no key fails the scenario" taken out of a copy of `tools/fixtures/workflows/run` (the agent is answered with nothing instead), all five scenarios still pass, because both scripts as they stand never start an agent the scenarios do not list. The rule earns its keep only when a script is wrong: with the preflight's halt taken out of a copy of `cycle-run.js`, `cycle-run.preflight-fail.json` fails with `agent label "snapshot 1" matches no key of the scenario's `agents``, and with the severe halt taken out, `cycle-run.review-severe-halt.json` fails naming `retro`. The stub's own failing paths (a wrong status, a missing log line, a misspelt expectation, a scenario that is not JSON, a script that never finishes) were each seen by hand on scratch scenarios and are in Artifacts and Notes; a committed self-test of the stub, scenarios that must fail, was not asked for by the Plan of Work and was not written.
  Evidence: the removal check in Artifacts and Notes, M3: 18 removals, 17 failed the stub; the one that did not is this rule.

- Observation (M3, 2026-12-02): `tools/check-workflows` now ends with the stub's total, so its last line on a passing run is `workflows-stub: 5 of 5 ok` and no longer `workflows: 2 of 2 ok`, which is now six lines above it. Nothing in the repository reads that last line: `grep -rln "check-workflows" --exclude-dir=venv --exclude-dir=.git --exclude-dir=completed .` named `AGENTS.md`, this plan, `docs/specs/operations.md`, `docs/DEBT.md`, `tools/check-workflows` and `tools/verify`, and verify uses the exit status only. `docs/specs/operations.md` still describes the check without the stub; M4 rewrites that file.
  Evidence: the command and its six names, run before the edit; the `tools/check-workflows` transcript in Artifacts and Notes, M3.

- Observation (M3, 2026-12-02): before either script was edited, the five scenarios failed only on the text of prompts; every expected status and logged line already held. So the scenarios' canned returns drive both scripts down the five paths the Plan of Work names, and the prompt edits changed no path.
  Evidence: `workflows-stub: 5 of 5 failed` on commit `74d0394`, each reason beginning `the prompt of agent`; `5 of 5 ok` on commit `ee9c57d`, which changes the two scripts and this file only.

- Observation (M4, 2026-12-02): the third command of M4's Concrete Steps cannot print the "at least 7" it expects, and prints `6`. This is the carve-out against M4's acceptance. The expectation counts "five dated rows and two new ones"; the second new row was the one about the stub being run by nothing, which the revision of 2026-12-01 withdrew ("M4 no longer adds a debt row about the stub being run by nothing") without changing the count. The Plan of Work for M4 names six rows to carry this plan's name, and six do.
  Evidence: `grep -c "verify-inside-its-budget" docs/DEBT.md` printed `6`, and `grep -n` of the same named the rows `D38`, `D43`, `D44`, `D122`, `D131` and `D224`. No row was added or worded to reach seven.

- Observation (M4, 2026-12-02): deleting the four paid rows leaves one citation this session may not repair. `GOALS.md` Known unknowns cites "`D201` in `docs/DEBT.md`", a row that no longer exists; the Decision Log of 2026-12-01 leaves `GOALS.md` unedited because an edit to it needs the operator at this rung. Nothing else outside `plans/` and the register cited a deleted id before this session; the session's own records `0142` and `0143` name `D93`, `D201` and `D82` as rows paid and deleted, with the date.
  Evidence: `grep -rnE '\bD(93|201|82|45)\b' tools tests src .claude/workflows docs/specs docs/capabilities docs/MATURITY.md skills ARCHITECTURE.md AGENTS.md docs/runbooks docs/decisions` printed only lines of `0142` and `0143`; the same pattern over `GOALS.md` matched once, `D201`. In the register, `D43` and `D131` each cite `D45` once and now carry the parenthesis.

- Observation (M4, 2026-12-02): rows `D43` and `D44` cite `cycle-run.js` by line number, and M3's edit moved the lines. The rows are dated and say so; the numbers were not re-read, because both rows belong to the plan that follows this one.
  Evidence: `git diff --numstat ea0fc16 75bd8c4 -- .claude/workflows/` printed `21	5	.claude/workflows/cycle-run.js` and `2	2	.claude/workflows/cycle-plan.js`, so the file is 16 lines longer.

## Decision Log

- Decision: the tiers are parallelised with pytest-xdist, file by file (`--dist loadfile`), with one throwaway database per worker process, and the two pytest checks stay two checks run one after the other.
  Rationale: measured at authoring on this tree (commit `944eebd`): the fast tiers took 215 s serially and 36 s on eight workers with the same totals; the integration tier took 138 s serially and 27 s on eight workers. File-level distribution keeps every module-scoped fixture and every order inside a file as it is today. Running the two checks at once as well would save perhaps 25 s more and would interleave their output, which the failing case of the `fast-verify` card needs readable. A split into more jobs in continuous integration was ruled out by the goal: the required check is the single context `verify` (decision `0052`).
  Date/Author: 2026-12-01, plan author (Claude, for the operator).

- Decision: the worker databases are built by `tools/test-db --suffix <s>`, called from `tests/conftest.py` in the controlling pytest process at session start, once per worker, at the same time; each worker is handed its URL in an environment variable and puts it in `DATABASE_URL` before any `docket` module is imported.
  Rationale: `docket.config` reads `DATABASE_URL` once, at import, so the variable must be right before the first import in each worker. Building from the conftest, and not from `tools/verify`, means a tier run by hand with `-n` works with no extra step, the re-run line verify prints for a failing check stays one line, and every run starts on fresh databases (see Surprises). The names still begin `docket_test_`, so the guard in `tests/conftest.py` (decision `0055`) and `tools/test-db --drop` keep working; the name is still derived from the checkout path (decision `0036`), with the suffix after it, so a later process can recompute it and drop it. Observed at authoring: an environment variable set in the controller's `pytest_sessionstart` is present in each worker when its plugins are imported, `session.config.option.numprocesses` is 8 under `-n auto` on the development machine and 0 under `-n 0`, and nine databases were built at once in one second.
  Date/Author: 2026-12-01, plan author.

- Decision: the orders the suite leans on are kept by pinning, not mended. Every migration test file of the integration tier (`test_<number>_migration.py` and `test_migration_<number>.py`) is one unit of work that runs on one worker in collection order; every other file is its own unit. Rows `D38` and `D122` of `docs/DEBT.md` stay open with a dated sentence.
  Rationale: `test_033_migration.py` must run before `test_migration_013.py` in the same database (`D38`), and `test_038_migration.py` and `test_043_migration.py` must run before any test that leaves a city with a calendar key (`D122`). Pinned as one unit, the migration files are the first unit in collection order and so the first thing run in their worker's fresh database: observed at authoring, all 102 tests of the 21 files ran on `gw0`, in the files' collection order, with `test_029_migration.py` the first test that worker reported, and took under nine seconds together, so the pin costs nothing. Mending the two order dependences outright would change tests whose meaning the goal says to keep, for no gain in time. Without the pin the 21 files spread over three workers in the same experiment, and whether 033 precedes 013 in one database is then luck.
  Date/Author: 2026-12-01, plan author.

- Decision: one budget, 240 seconds, written in `AGENTS.md` Commands and nowhere else; `tools/verify` reads the number from that line and prints its time against it on the line before its last, and never fails on it. This settles the choice row `D93` left open.
  Rationale: the operator's goal asks for the same pass and fail meaning and excludes new checks, and a run that fails on time is both. The budget has to hold in both places the command runs. On the development machine the expected run is about 80 s (36 + 27 + 11 for the producer suite, plus the builds). In continuous integration the three most recent serial runs took 448, 561 and 590 s, 1.2 to 1.6 times this machine's 367 s; four workers on this machine took 57 s and 39 s for the two tiers, so the estimate for the runner is 135 to 175 s if it has four cores, which was not read. 180 s, the old figure, leaves no room over that estimate; 240 s does, and is still under the 300-second default timeout of an agent's command. The number lives in `AGENTS.md` because `docs/capabilities/fast-verify.md` and `docs/MATURITY.md` already name that line as its home; verify reading it there is what keeps it to one owner.
  Date/Author: 2026-12-01, plan author.

- Decision: `tools/verify` takes a lock for the checkout (the directory `venv/verify.lock`) and a second run exits 3 with one line while the first holds it. (How the lock is held is superseded by the entry of 2026-12-01 on `flock`, below; the lock, exit 3, and the rows paid stand.) Row `D201` is paid by this; row `D82` is paid by this together with `tools/test-db --suffix` and one sentence in the reviewers' prompt.
  Rationale: `D201`'s trigger is the next change to `tools/verify`, and the mend it weighs is this lock. The lock sits under `venv/` because that directory is per checkout, ignored by git, and required for verify to run at all; `${TMPDIR:-/tmp}` was rejected because an agent session can be given a private `TMPDIR`, and two sessions must see the same lock. A stale lock (its process gone) is taken over, so a killed run does not block the next. Exit 3 is distinct from 1 (a check failed) and 2 (the guard, or a usage error).
  Date/Author: 2026-12-01, plan author.

- Decision: row `D45` is paid in M3: the stub runtime is committed under `tools/fixtures/workflows/` with three scenarios, and is run by hand, not by `./tools/verify`. (Superseded in part by the entry of 2026-12-01 on the stub, below: five scenarios, run by `tools/check-workflows`.)
  Rationale: `D45`'s trigger is the next edit to a workflow script, and M3 is one. The operator's goal excludes adding checks to verify, so the stub is not wired in; whether `tools/check-workflows` should run it is left to the plan that follows this one, which re-models `cycle-run`'s closing sequence and will lean on the stub. M4 writes a debt row saying so.
  Date/Author: 2026-12-01, plan author.

- Decision: rows `D43` and `D44` are re-deferred by name, and so is `D131`.
  Rationale: `D43` (a halt inside the closing sequence cannot be resumed) and `D44` (four defects in `cycle-run.js`'s closing stages) are both about the closing sequence, which the operator put out of scope here because a second plan follows for it; M3 edits prompt strings and one prompt sentence and no control flow. `D131` (the removal check rebuilt in every session) is the whole subject of plan `removal-check-is-a-committed-tool`, authored on 2026-11-24 on the local branch `plan/removal-check-is-a-committed-tool` and not yet executed. M4 writes a dated sentence on each of the three rows.
  Date/Author: 2026-12-01, plan author.

- Decision: `.github/workflows/verify.yml`, `GOALS.md`, `docs/MATURITY.md`, `docs/capabilities/fast-verify.md` and `docs/capabilities/index.md` are not edited.
  Rationale: the job installs `.[dev]` and runs `./tools/verify` by name, so it picks up pytest-xdist and the parallel run with no change, and its `timeout-minutes: 20` stays. `docs/MATURITY.md` already says the wall time and budget are stated once in `AGENTS.md` Commands, which stays true. The card holds no number of this project's (it says the number is in `AGENTS.md`), and its status stays `enforced`. `GOALS.md` Known unknowns records what past runs cost (about 630 seconds of verify per milestone, and one mention of `D201`); that is history of dated runs, not a statement of today's duration, and an edit to `GOALS.md` needs the operator at this rung.
  Date/Author: 2026-12-01, plan author.

- Decision: the lock is held with `flock` on the file `venv/verify.lock`, not with a directory and a pid file that a second run inspects. The file holds the holder's process id only so the refusal can name it.
  Rationale: the plan as authored took over a lock whose `pid` file was missing. Between the first run's `mkdir` and its write of the pid, a second run sees exactly that, removes the lock, and both run; the plan's own acceptance line, which spins until the directory exists and then starts the second run, aims at that window. `flock` takes the lock in one step and the kernel releases it when the holder and its children are gone, so there is no stale lock to judge and no takeover rule. `flock` is at `/usr/bin/flock` on the development machine and is part of util-linux on the `ubuntu-latest` runner. Exit 3 and the refusal's wording stand. Processes verify started inherit the lock, so a killed verify whose pytest is still running keeps the checkout held until that pytest ends, which is the case the lock exists for.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: the controller's database build in `pytest_sessionstart` is marked `@pytest.hookimpl(tryfirst=True)`.
  Rationale: the review held that pytest-xdist could start its workers before `tests/conftest.py` had built their databases. In pytest-xdist 3.8.0 it cannot: `DSession.pytest_sessionstart`, which starts the workers, is declared `@pytest.hookimpl(trylast=True)` (`xdist/dsession.py`, line 82, read from the 3.8.0 wheel on 2026-12-01), so every other plugin's hook runs before it. The mark is taken anyway because it costs one line and states the order this plan depends on in the file that depends on it; the version range in `pyproject.toml` remains the guard. M1's acceptance already fails loudly if the order is ever wrong: a worker with no handed-over URL stops with exit 2.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: a unit test pins that the migration files are the first unit of the integration tier: the first `test_*.py` under `tests/integration/` in sorted order is in `MIGRATION_SCOPE`.
  Rationale: the migration unit runs first in its worker's fresh database only because `test_029_migration.py` sorts before every other file of the tier, and pytest-xdist hands out units in collection order (`LoadScopeScheduling._assign_work_unit` takes `self.workqueue.popitem(last=False)`). A file added later with an earlier name (`test_001_...py`) would end that silently and bring back the failures of `D122` on some runs. The review proposed moving the unit to the front inside the scheduler subclass; a test was preferred because it overrides nothing more of pytest-xdist's internals, and it fails on the commit that adds the file, with a message that says to rename the file or mend `D122`.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: every line this plan writes that runs pytest and then drops the database keeps pytest's exit status: `DATABASE_URL=$(tools/test-db ...) <pytest ...>; rc=$?; tools/test-db --drop ...; (exit $rc)`. This covers the reviewers' prompt in `cycle-run.js` and the re-run line `tools/verify` prints for a failing check.
  Rationale: with `; tools/test-db --drop` last, the line's status is the drop's, so a failing test run exits 0 and an agent that reads the status reads it as passing. The by-hand lines of Concrete Steps that send output to a log and are read from the log are left as they are.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: `tools/test-db --suffix` accepts `^[a-z0-9]{1,32}$` as authored, and `worker_suffix` refuses, with `ValueError` naming the limit, a base suffix longer than 24 characters.
  Rationale: a worker's suffix is the base suffix followed by `gw<N>`, so a base suffix of 29 or more characters made a worker suffix `tools/test-db` refuses, seen only as a failed worker build. Twenty-four leaves room for `gw` and up to six digits; the longest suffix this plan uses is `datahonesty`. The review's other point here, `DROP DATABASE ... WITH (FORCE)`, is already what `tools/test-db` runs (its line 83).
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: the stub runtime is run by `tools/check-workflows`, after its own two files pass, and M3 writes five scenarios, two of them halts: a failing preflight check and a severe finding at the review record. Verify's six checks keep their names, order and count, so `D73` is still not tripped, and M4 no longer adds a debt row about the stub being run by nothing.
  Rationale: the goal excluded adding checks to verify, and this adds none; it makes an existing check stronger at a cost the authoring prototype measured in tenths of a second. The plan that follows this one rewrites the closing sequence and its halts, and would otherwise start from a stub that covers no halt and that nothing runs. The operator may strike this entry before the run; the plan then stands as authored on this point.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: verify reads the budget with a pattern that allows any spacing between `budget`, the number and `s`, and a unit test reads the real `AGENTS.md` with the same pattern and requires a positive integer.
  Rationale: the authored pattern required exactly `budget <N> s`; a later edit writing `240s` would have turned the budget line into `no budget found` with nothing failing.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision: not taken from the review: building worker databases with `CREATE DATABASE ... TEMPLATE`. The line "or 'accepted' it's not always that" is settled and is not this plan's.
  Rationale: eight worker databases built at once from the migrations took about one second at authoring, so cloning saves nothing measurable today; M2's reading of the time on GitHub's runner, an operator step, is where it would show if that changes. The quoted line was the operator's follow-up to a question in the session that launched `/cycle-plan`, about whether fixes they had been told were made had been made; it was answered there and the workflow relayed it to the planning agents by accident.
  Date/Author: 2026-12-01, operator session, from the principal engineer's review of this plan before any milestone ran; each finding was checked against this tree or the source of pytest-xdist 3.8.0 before it was taken.

- Decision (M1 session): the opening `./tools/verify` was not made; the authoring baseline in Artifacts and Notes is read in its place.
  Rationale: the rule in `skills/plan-execute/SKILL.md` and this plan's Concrete Steps allow it when nothing but the plan differs from a tree a passing run measured. The plan names commit `944eebd` as the tree of the passing authoring baseline. Observed at the start of the session, before any edit, at `006e57f`: `git status --short` printed nothing, and `git diff --stat 944eebd HEAD -- . ':(exclude)plans'` printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-02, M1 session (Claude).

- Decision (M1 session): `tools/test-db`'s drop tries `DROP DATABASE ... WITH (FORCE)`, then, if that is refused, a plain `DROP DATABASE`, then `WITH (FORCE)` once more, showing only the last attempt's error. This is a change to the script the Plan of Work did not ask for ("Nothing else about the script changes").
  Rationale: the refusal in Surprises leaves worker databases behind and, on a build, fails the build (a build drops what it replaces), which under workers stops the pytest run with exit 2; with nine databases per run it was met on the first try. It is inside this milestone's boundary: the acceptance says the listing is empty after `--drop`, and the script is the one this milestone edits. A plain drop stops an autovacuum worker itself but is refused while a session is connected; `FORCE` ends sessions but is refused while the worker is there; the plain attempt stops the worker even when it is then refused for the session, so the third attempt covers both at once (observed, see Surprises). Granting the role `pg_signal_backend` or superuser was rejected: it is a change to the operator's server, and continuous integration, where the role is a superuser, never meets the refusal. Retrying `FORCE` alone after a sleep was rejected because it waits on the worker instead of stopping it.
  Date/Author: 2026-12-02, M1 session (Claude).

- Decision (M1 session): ambiguities resolved inside the milestone. (1) `tools/test-db` refuses an option given twice (`--drop --drop`, `--suffix a --suffix b`) with the usage text; the plan said only "any other argument". (2) The suffix's characters are tested against a written-out list, not the range `a-z`, which in some locales takes in upper-case letters. (3) The controller treats `ValueError` from `worker_suffix` (a base suffix over 24 characters) as it treats `RuntimeError`: `tests: could not build the worker databases:` and exit 2; the plan named only `RuntimeError`, and a traceback from a session-start hook says less. (4) The budget pattern is the constant `BUDGET_PATTERN` in `tests/support/parallel.py`, a compiled pattern matched against one line, with the number in group 1; its comment names `tools/verify`, which M2 gives the same pattern for `sed` and a comment naming this constant. The cap is `MAX_BASE_SUFFIX = 24` in the same module. (5) `scope_for` requires `tests/integration/` to begin the path or follow a `/`, so the two shapes under another directory are that file's own unit. (6) In `tests/integration/test_search_vector_v3.py` the inserted meeting is dated 2024-01-02 and titled `Search vector v3 test meeting`; the module-scoped fixture is `remove_own_meeting`.
  Rationale: each is the narrowest reading that the plan's own tests and acceptance still pass under; none widens what the milestone touches.
  Date/Author: 2026-12-02, M1 session (Claude).

- Decision (M2 session): the opening `./tools/verify` was not made; M1's closing run in Artifacts and Notes is read in its place.
  Rationale: the rule in `skills/plan-execute/SKILL.md` and this plan's Concrete Steps. The plan names commit `16a1907` as the tree of M1's passing closing run. Observed at the start of the session, before any edit, at `2714aca`: `git status --short` printed nothing, and `git diff --stat 16a1907 HEAD -- . ':(exclude)plans'` printed nothing. The listing command printed nothing and `venv/verify.lock` did not exist. The closing run of the milestone is made.
  Date/Author: 2026-12-02, M2 session (Claude).

- Decision (M2 session): ambiguities in `tools/verify` resolved inside the milestone. (1) The refusal names the pid read from the first line of `venv/verify.lock`, and `pid unknown` when the file is empty; between a holder's `flock` and its write of its pid the file can still hold the pid of the run before, and the refusal then names that one. The lock itself has no such window. (2) When `venv/` does not exist the lock is not attempted (the redirection would end the shell with its own error); the run goes on and fails at the database build as it did before. (3) The cores count is `unknown` when `getconf _NPROCESSORS_ONLN` fails. (4) The budget line is printed after the summary lines and the final line follows it directly, with the re-run lines after that as before.
  Rationale: each is the narrowest reading under which the texts the Plan of Work fixes are printed unchanged.
  Date/Author: 2026-12-02, M2 session (Claude).

- Decision (M3 session): the opening `./tools/verify` was not made; M2's closing run in Artifacts and Notes is read in its place.
  Rationale: the rule in `skills/plan-execute/SKILL.md` and this plan's Concrete Steps. The plan names commit `3e744b8` as the tree of M2's passing closing run. Observed at the start of the session, before any edit, at `ea0fc16`: `git status --short` printed nothing, and `git diff --stat 3e744b8 HEAD -- . ':(exclude)plans'` printed nothing. The listing command printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-02, M3 session (Claude).

- Decision (M3 session): the stub runtime and its five scenarios are committed before the edits to the two workflow scripts, so the scenarios' failing state is a commit and not only this sentence; `tools/check-workflows` is given the stub in a later commit, once it passes.
  Rationale: `skills/plan-execute/SKILL.md` asks for the failing test before the code that makes it pass. Observed on the tree of that commit, `tools/fixtures/workflows/run`: `workflows-stub: 5 of 5 failed`, exit 1, and every reason printed is about a prompt's text (a prompt holding `300000` or `about 150 seconds`, or lacking `600000 milliseconds`, `AGENTS.md Commands` or `tools/test-db --suffix`); no scenario failed on its status or on a logged line, so the control flow of both scripts already runs under the stub as the scenarios expect.
  Date/Author: 2026-12-02, M3 session (Claude).

- Decision (M3 session): ambiguities in the two workflow scripts resolved inside the milestone. (1) Each of the three prompts that run verify joins `VERIFY_TIMEOUT_MS` into its own string (`... a timeout of ' + VERIFY_TIMEOUT_MS + ' milliseconds; the run finishes inside the budget AGENTS.md Commands states.`), and no shared sentence constant is made, so the count Concrete Steps asks for (the definition and three prompts) is what the file holds. (2) The reviewers' paragraph also tells a reviewer that runs `./tools/verify` to give that call the same timeout, a fifth use of the constant: the milestone's goal is that every prompt that runs verify gives a timeout above the budget, and with this paragraph the reviewers' prompt is one. (3) The paragraph says that building and dropping that database is the one thing a reviewer may create, because the prompt's second sentence forbids a reviewer to create anything. (4) The suffix is computed by a function `lensSuffix(lens)` from the lens's name (`correctness`, `scope`, `datahonesty`), not written as a fourth field of each lens, so a lens added later has a suffix `tools/test-db` accepts without an edit.
  Rationale: each is the narrowest reading under which the texts the Plan of Work fixes appear in the prompts; the alternatives were a shared sentence (fails the stated count), silence about the timeout in a prompt that now names verify, and a contradiction inside one prompt.
  Date/Author: 2026-12-02, M3 session (Claude).

- Decision (M3 session): ambiguities in the stub runtime resolved inside the milestone. (1) `prompts_contain` for a key that answered several agents requires the strings in every one of those prompts; a key that answered no agent fails the scenario, and so does a key that is not in `agents`. (2) A key of the scenario or of `expect` that the format does not name fails the scenario, and `expect.status` is required: a misspelt expectation (`prompt_contains`) would otherwise pass by being ignored. (3) The canned value is handed to the script as a copy; `null` is a legal canned value and is how a scenario would say an agent returned nothing. (4) A scenario's path is printed relative to the checkout when it is inside it, and as given otherwise. (5) A script left waiting on something no stub resolves prints `workflows-stub: a scenario never finished (...)` and exits 1, where node would otherwise end quietly with status 0; a script that starts more than 500 agents fails its scenario. (6) The meta declaration is replaced by blank lines, not cut, so a line number in an error is a line number of the file. (7) `tools/check-workflows` runs the stub only when both files passed its own checks, and its exit status is then the stub's. (8) The scenarios expect more than the Plan of Work lists: `AGENTS.md Commands` beside `600000 milliseconds` in the three verify prompts; in the closing scenario each reviewer's own suffix, the `(exit $rc)` ending, and `exit 3`; and one logged line in each scenario that passes. (9) `cycle-run.closing.json` lists the three reviewers by their whole labels; `cycle-run.review-severe-halt.json` answers them with the one key `review:`, and also holds a shorter key `review` that answers nobody, there to hold the rule that the longest matching key wins (the removal check found that rule held by nothing without it).
  Rationale: each makes a scenario harder to pass by accident and none changes the format or the output lines the Plan of Work fixes. The scenario files were first written by a scratch script; the committed JSON is their only source now.
  Date/Author: 2026-12-02, M3 session (Claude).

- Decision (M4 session): the opening `./tools/verify` was not made; M3's closing run in Artifacts and Notes is read in its place.
  Rationale: the rule in `skills/plan-execute/SKILL.md` and this plan's Concrete Steps. The plan names commit `23943e4` as the tree of M3's passing closing run. Observed at the start of the session, before any edit, at `75bd8c4`: `git status --short` printed nothing, and `git diff --stat 23943e4 HEAD -- . ':(exclude)plans'` printed nothing. The listing command printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-02, M4 session (Claude).

- Decision (M4 session): the numbers this milestone spends are decision records `0141`, `0142` and `0143` and debt row `D224`.
  Rationale: the rule in Interfaces and Dependencies. Read at the start of the session after `git fetch origin`: the highest decision record on `origin/main` is `0140` and the highest row of `origin/main`'s `docs/DEBT.md` is `D223`, the same as in this worktree, and `gh pr list --state open --json number,headRefName,title` printed `[]`. `0141` is the parallel tiers and the per-worker databases, `0142` the one budget that verify prints and does not enforce, `0143` the lock; `D224` is the row of the operator's steps.
  Date/Author: 2026-12-02, M4 session (Claude).

- Decision (M4 session): ambiguities in `docs/specs/operations.md` resolved inside the milestone. (1) The Tests paragraph that described the run in one block is now four (the lock, the databases, the checks, the budget line), because the block would otherwise have held all four subjects in one paragraph; every sentence of the old block that is still true is kept in its words. (2) The sentence about `tools/check-workflows` in the same section said the check "prints `workflows: N of N ok` and exits 0"; since M3 it goes on to run the stub and exits with the stub's status, so that sentence is rewritten too, though the Plan of Work names the stub only under Running the factory. (3) The by-hand line is written with `; rc=$?; tools/test-db --drop; (exit $rc)`, the form the Decision Log of 2026-12-01 requires of every line that runs pytest and then drops. (4) The spec says what `tools/test-db`'s drop does when `WITH (FORCE)` is refused, which M1 built and the Plan of Work for M4 does not list, because the spec's account of the script would otherwise stop short of what it does. (5) The three continuous-integration readings are written as "three serial runs of 2026-11-30 and 2026-12-01", the Plan of Work's words; Context gives each run's id and times and the day they were read, and not which run was made on which of the two days, so the spec does not say either.
  Rationale: each keeps the spec to what the code does today; none adds a statement of duration, and the three strings the Plan of Work forbids in the new text do not occur in the file.
  Date/Author: 2026-12-02, M4 session (Claude).

- Decision (M4 session): the three graduated records are `docs/decisions/0141-the-pytest-tiers-run-on-workers-each-on-a-throwaway-database-of-its-own-and-the-migration-files-stay-on-one.md`, `docs/decisions/0142-verify-has-one-budget-written-in-agents-md-which-it-prints-its-time-against-and-never-fails-on.md` and `docs/decisions/0143-one-verify-run-per-checkout-held-by-flock-and-a-second-is-refused-with-exit-3.md`. Each folds in the entries of this log that bear on it, the revisions of 2026-12-01 included (`0141`: the worker databases, the pin, the `tryfirst` mark, the unit test of the first unit, the template not taken; `0142`: the budget, its pattern and test, the prompts' one timeout constant; `0143`: the lock and `flock`). Not graduated: the stub runtime and its scenarios, the exit status kept by lines that run pytest and then drop, the cap on a base suffix, and the drop's fallback, which `docs/specs/operations.md` and the tools' own header comments now describe as present behaviour.
  Rationale: the Plan of Work names three records. A record says why; the four left out are how a tool behaves, which the spec owns, and `docs/decisions/DECISION_FORMAT.md` keeps current-state description out of the directory. Every figure in the three records is one this plan already holds as observed; no command was run to write them. The two skill sentences took the parenthesis the Plan of Work gives, and nothing else in either skill changed (`git diff --stat` printed 3 changed lines in each file, the sentence re-wrapped).
  Date/Author: 2026-12-02, M4 session (Claude).

## Outcomes & Retrospective

As authored on 2026-12-01, nothing has been executed, so there is no outcome to compare with the purpose yet. Each milestone session adds its entry below this sentence.

M1 (2026-12-02). Achieved: either pytest tier can be run by hand with `-n auto --dist loadfile`, each worker on a database of its own built at the start of the run, and the totals are the serial run's: fast tiers `4061 passed, 5 skipped, 4 xfailed` in about 37 s against 212 s serial; integration `1212 passed`, no skips, in about 27 s against 136 s serial. The 21 migration files run on one worker, in collection order, first. `tools/test-db` has its four forms. `./tools/verify`, still serial, passed on commit `16a1907` in 358 s with the fast tiers at 4,061 (4,023 and the 38 tests of `tests/unit/test_parallel_support.py`). Gaps, both in Surprises: one parallel run of the fast tiers in 27 printed two errors that were not captured and did not recur, so "the same totals" is observed 26 times in 27 and not explained for the one; and no committed test holds the conftest's hooks or the drop's fallback. Not planned and done: `tools/test-db`'s drop now survives an autovacuum worker in the database (Decision Log). Lesson: a by-hand line that ends in `tail -1` is a line that cannot be investigated afterwards; with nine databases a run, a race in the server that one database met rarely is met in an afternoon.

M2 (2026-12-02). Achieved: `./tools/verify` runs its two pytest tiers on eight workers and finished in 78 or 79 seconds on each of six passing runs on the development machine, against 363 seconds for `VERIFY_WORKERS=0` on the same tree, with the same totals both ways (`4061 passed, 5 skipped, 4 xfailed`; `1212 passed`; `147 passed`). The line before the last states the time against the 240-second budget read from `AGENTS.md`, which now says `about 80 seconds on the eight-core development machine; budget 240 s`. A second run in the checkout is refused with exit 3 and drops nothing; a failing check's re-run line reproduces the failure and exits with pytest's status. Against the purpose: the 80-second figure and the 120-second ceiling are both met here. Gaps: the continuous-integration time is not observed (the operator's step 1); nothing committed tests the additions to `tools/verify`, and two of its arms were never run (Surprises); `.claude/workflows/` still tells agents "about 150 seconds" and `docs/specs/operations.md` still describes the serial run, which are M3 and M4. Lesson: the estimate made at authoring (36 + 27 + 11 plus builds, about 80) was the run to the second, so measuring the pieces with a prototype before writing a budget was worth its cost.

M3 (2026-12-02). Achieved: no prompt of either workflow script states how long verify takes; the three prompts of `cycle-run.js` that run it give a timeout of 600000 milliseconds from the one constant `VERIFY_TIMEOUT_MS`, and the plan author's prompt in `cycle-plan.js` points at `AGENTS.md` Commands. Each reviewer is told to test on a database of its own (`tools/test-db --suffix correctness`, `scope`, `datahonesty`) with a line whose exit status is pytest's, and that a refused verify (exit 3) is waited out. The three comments that cited the moved plan path are repointed. A stub runtime, `tools/fixtures/workflows/run`, runs both scripts' bodies against five scenarios (one milestone advanced, the closing sequence to a pull request, a plan authored, and two halts) and `tools/check-workflows` runs it, so `./tools/verify` does: the closing run passed in 79 s with `workflows-stub: 5 of 5 ok` inside its fourth check and the same pytest totals as M2. No carve-out against M3's acceptance: the four commands printed what Concrete Steps expects (the count of `VERIFY_TIMEOUT_MS` is 5, at least 4 being asked) and the altered scenario failed naming the string. Gaps, both in Surprises: one rule of the stub (an unlisted agent fails the scenario) is held by no committed scenario while the scripts are right, and nothing committed shows the stub failing; `docs/specs/operations.md` does not yet mention the stub, which is M4. Not observed, and not observable from a session: the edited scripts under the real Workflow runtime. The run of `cycle-run` that executes this plan loaded its script before these edits, so the first run that uses the new prompts is the next one launched. Lesson: the scenarios failed first on prompt text alone, which showed that the canned returns already drove every path before any prompt was changed; writing the scenarios before the edit is what made that visible.
M4 (2026-12-02). Achieved: the documents say what the tree does. `docs/specs/operations.md` describes the lock, the base and per-worker databases, the pin and why, the budget line's three forms, `tools/test-db`'s four forms, the by-hand lines, the stub runtime, and the three serial readings in continuous integration as the state before this plan; the two skills' past run lengths point at `AGENTS.md` Commands; decisions `0141` (parallel tiers and per-worker databases), `0142` (the one budget, printed and not enforced) and `0143` (the lock) are written; the register has lost `D93`, `D201`, `D82` and `D45`, dates `D43`, `D44`, `D131`, `D38` and `D122`, and holds `D224`, the operator's three steps. The closing run passed in 78 s with the totals of M2 and M3. Carve-out against M4's acceptance: the third command of Concrete Steps printed `6` where "at least 7" is written, because the expectation still counts a second new debt row that the revision of 2026-12-01 withdrew (Surprises); the other four commands printed what is expected and the three records exist. Gaps: `GOALS.md` still cites the deleted row `D201` and is the operator's to edit; `D43` and `D44` cite `cycle-run.js` by line numbers M3 moved; the spec's continuous-integration paragraph says no parallel reading exists, which stays true until the operator's step 1.

Against the purpose, all four milestones done: `./tools/verify` runs the same tests with the same totals in 78 or 79 seconds on the development machine where it took 367, prints its time against the one budget `AGENTS.md` states, and refuses a second run in the checkout; no prompt or document outside dated records states a duration of its own. What remains is not a session's: the time on the continuous-integration runner (the budget of 240 s rests on an estimate for a runner whose cores were not read), the reinstall in every other checkout, and the first factory run under the edited prompts (`D224`). Unexplained and still open: one parallel fast-tier run in 33 by hand, in M1, printed two errors that were not captured and have not recurred in any verify run since. Not held by any committed test: the conftest's hooks, the drop's fallback, the additions to `tools/verify`, and the stub's own failing paths (Surprises, M1 to M3). Lessons for the retro to route: an acceptance count written before a revision has to be recounted by the revision that changes what it counts; and deleting a debt row is a search for its citations in every file, including the ones a session may not edit.

## Context and Orientation

The repository is docket.pub: Python 3.10, Flask, PostgreSQL. This plan changes none of the application. It changes the test harness and the documents and prompts that describe it. Work happens in the git worktree `/home/thinkdarrell/docket-pub/.claude/worktrees/verify-inside-its-budget` on branch `plan/verify-inside-its-budget`, cut from `origin/main` at commit `944eebd`, with its own `venv/`. Every command in this plan is run from that directory.

### What verify does today

`tools/verify` is an 80-line POSIX shell script. It changes to the checkout root, calls `tools/test-db` to build a throwaway PostgreSQL database, exports that database's URL as `DATABASE_URL`, sets a trap that runs `tools/test-db --drop` on exit, and then runs six checks through a shell function `check <name> <command...>`, each even if an earlier one failed: `unit+web+services` (`venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider`), `integration` (`... pytest tests/integration -q -p no:cacheprovider`), `judge-fixtures` (`tools/fixtures/judge/run`), `workflows` (`tools/check-workflows`), `transcriber` (`... pytest transcriber/tests -q -p no:cacheprovider`) and `plans` (`tools/check-plans`). It prints each check's own output, then one line per check (`verify: <name> ... ok (Ns)` or `... FAILED (Ns)`; the database build has its own line, `verify: test-db ... ok (Ns) <url>`, and is not counted among the six), then `verify: all 6 checks passed in Ns.` and exits 0, or `verify: K of 6 checks failed in Ns. Each failing check's output is above its summary line; re-run one with:` followed by one indented line per failing check of the form `DATABASE_URL=$(tools/test-db) <the check's command>; tools/test-db --drop`, and exits 1. The factory's agents read the last line with `tail -1`, so the last line's two forms must not change.

`tools/test-db` (99 lines of shell) names the database `docket_test_<hash>`, the hash being the first eight hex characters of the SHA-1 of the checkout's absolute path (decision `0036`); for this worktree the name is `docket_test_a045a44c`. It resolves the server from `DATABASE_URL` in the shell or, when that is unset, from `docket.config` (which reads the `.env` above the worktree; here `postgresql://docket:docket_dev@localhost:5432/docket_db`), drops any database of that name, creates it, applies every migration with `venv/bin/python -m docket.migrations.runner`, and prints the URL alone on stdout. `tools/test-db --drop` drops it. Any other argument is refused with exit 2 and a usage line on stderr.

`tests/conftest.py` (80 lines) is the root conftest of the four tiers under `tests/`. Its `pytest_sessionstart` hook refuses, with `pytest.exit(..., returncode=2)` before anything is collected, a `DATABASE_URL` whose database name does not begin `docket_test_`, unless the marker expression is exactly `live` (decision `0055`). The refusal exists because the unit-tier fixture `fresh_db` in `tests/unit/test_ai_worker_claim.py` deletes whole tables from whatever database it is given (debt row `D37`). `transcriber/tests` has no conftest and is not covered by it. `docket.config` reads `DATABASE_URL` from the environment once, at import (`src/docket/config.py` line 11), and `src/docket/db.py` connects with that value; many test files also read `os.environ["DATABASE_URL"]` themselves (120 files under `tests/` name the variable).

`pyproject.toml` has a `dev` extra holding `pytest>=7.0` and `ruff>=0.4`; runtime dependencies come from `requirements.lock`, which is the production tree and is not touched. The venv holds pytest 9.2.0 and no pytest-xdist. `.github/workflows/verify.yml` runs one job, `verify`, on `ubuntu-latest` with a `postgres:16` service: it installs `tesseract-ocr`, runs `python -m venv venv && venv/bin/pip install -e ".[dev]"`, then `./tools/verify`, under `timeout-minutes: 20`. That job is the required status check on `main` (decision `0052`). The repository is public (`gh repo view --json visibility` printed `PUBLIC` on 2026-12-01).

### Terms

pytest-xdist is a pytest plugin that runs tests in several worker processes. `-n 8` starts eight workers, `-n auto` one per core, `-n 0` none (the tests run in the one process, as without the plugin). The process the command starts is the controller: it collects nothing itself, starts the workers, and hands them work. Each worker is a fresh Python process named `gw0`, `gw1`, and so on, and has `PYTEST_XDIST_WORKER` set to its name in its environment before it loads any conftest. `--dist loadfile` hands out work a file at a time, so all tests of one file run on one worker in their usual order. A scheduler is the object in the controller that decides which worker gets which unit; a conftest can replace it through the hook `pytest_xdist_make_scheduler`. A throwaway database is one built for a test run and dropped after it.

### What was measured while authoring

All on the development machine (the Legion, WSL, `nproc` prints 8), in this worktree, at commit `944eebd`, on 2026-12-01. The serial baseline is `./tools/verify` as it stands; its transcript is in Artifacts and Notes: 4,023 passed, 5 skipped and 4 xfailed in the fast tiers in 215 s; 1,212 passed in the integration tier in 138 s; 147 passed in the producer suite in 10 s; `verify: all 6 checks passed in 367s.`

The parallel figures come from a prototype that changed no file of the repository. pytest-xdist 3.8.0 and execnet 2.1.2 were installed into a scratch directory outside the checkout and put on `PYTHONPATH`; a scratch plugin, loaded with `-p`, did what M1 puts in `tests/conftest.py` (in a worker, append `_<worker>` to the database name in `DATABASE_URL`; replace the scheduler so the migration files are one unit); and the worker databases were built by hand with `psql` and the migration runner, since `tools/test-db --suffix` does not exist yet. So what is observed is the behaviour of the suite under workers and of the scheduler rule, not the code M1 will write. Results: fast tiers on eight workers, `4023 passed, 5 skipped, 4 xfailed` in 36 s (57 s on four); integration tier on eight workers on fresh databases, `1204 passed, 8 skipped` in 27 s (39 s on four), the eight skips being the file named in Surprises; a deliberately failing test under `-n 2` printed pytest's own `FAILED tests/unit/...::test_broken - AssertionError` line and exited 1; a `DATABASE_URL` naming a database that is not `docket_test_*` under `-n 2` printed the guard's refusal and exited 2 with no worker started; nine databases were built at once in one second; the migration files all ran on one worker in collection order (the command is in Concrete Steps).

Continuous integration, read with `gh run view <id> --log` on 2026-12-01: run 46566886662 (push to `main`) ended `verify: all 6 checks passed in 561s.` (fast tiers 340 s, integration 206 s, producer suite 13 s); run 46521602822 (pull request) `448s` (273, 163, 11); run 46521572989 (push) `590s` (357, 217, 13). The runner's core count was not read.

### Debt rows this plan meets

Found by searching `docs/DEBT.md` for the path and the bare name of every file the Plan of Work edits. A debt row is a line of the register table in that file with a stable id; a paid row is deleted and its id never reused.

Paid by this plan and deleted in M4: `D93` (verify runs past its stated budget and nothing measures it; this plan is its trigger and its subject), `D201` (two verify runs in one checkout share the database; the lock), `D82` (the factory's three parallel reviewers share one database; the lock, `--suffix`, and the prompt sentence), `D45` (the stub runtime for workflow scripts was never committed, and three comments cite a plan path that moved).

Tripped and re-deferred, each with a dated sentence M4 writes on the row: `D43` and `D44` (its trigger, or its subject, is an edit to `cycle-run.js`; the closing sequence is the follow-on plan's), `D131` (the removal check; plan `removal-check-is-a-committed-tool`). Kept open with a dated sentence about the new shape: `D38` and `D122` (the orders are now held by the pin described in the Decision Log).

Not tripped, with the words that say so: `D73` (fires on "the next change to verify's check list"; the six checks keep their names, order and count); `D37` ("the next touch of that file", `tests/unit/test_ai_worker_claim.py`, which is not edited; per-worker databases tolerate its whole-table deletes because no two workers share a database); `D40` ("a stray appears"; the analytics tests still build `docket_test_umami_<pid>_<hex>` databases of their own, which is safe under workers; if a killed run leaves one, drop it by hand as the row says); `D203` ("a decision to add `ruff` to `tools/verify`", which the goal excludes); `D4` (no change of server); `D41` and `D30` (test files not edited); `D70` (numbers are allocated by the rule in Interfaces and Dependencies); `D115`, `D162`, `D215` and the rows of operator's steps that name `AGENTS.md` or `docs/specs/operations.md` (`D151`, `D176`, `D178`, `D206`, `D216`, `D217`) and the others that name the spec (`D105`, `D149`, `D174`, `D183`, `D189`, `D205`, `D222`) have triggers about production, the transcriber, or other code, none of which this plan touches.

### Where the stale statements are

Searching for the words the old figures are stated with (`about 150 seconds`, `300000`, `budget 180`) across the repository on 2026-12-01 gave these hits, each an edit or a leave-alone. Edits: `AGENTS.md` Commands, the Verify line (M2); `.claude/workflows/cycle-run.js` lines 141, 236 and 545, three prompts that each say "a timeout of at least 300000 milliseconds; it takes about 150 seconds" (M3); `.claude/workflows/cycle-plan.js` line 258, which tells the plan author that verify takes "about 150 seconds" (M3); the `D93` row of `docs/DEBT.md` (deleted in M4). Leave-alone: `docs/decisions/0039-cycle-run-resumes-by-rerun-and-halts-name-the-stage.md` line 9 ("about 150 seconds of `./tools/verify`"), a dated record of the reasoning of 2026-10, which is written once and left; and the files under `plans/completed/`, which are archives.

Two more sentences give a past run's length without those words: `skills/plan-author/SKILL.md` line 154 ("failed on it after 345 seconds") and `skills/plan-execute/SKILL.md` line 61 ("each skipped a run of about 340 seconds"). Both are true history of named plans; M4 adds a parenthesis to each pointing at `AGENTS.md` Commands for today's figure, because the operator's goal names the skills. `docs/specs/operations.md` states no duration of its own (its Tests section says "Its wall time and budget are stated once, in `AGENTS.md` Commands") but describes the serial run, the one database, and "the integration tier keeps pytest's default file order"; M4 rewrites those sentences.

### Work in flight

`plans/active/` is empty on this branch. Two plans were authored on 2026-11-24 on local branches that are not merged or pushed and have not been executed: `plan/removal-check-is-a-committed-tool` (its plan names `tools/test-db`, `tools/verify`, `AGENTS.md`, `docs/specs/operations.md` and `skills/plan-execute/SKILL.md` among the files it will edit, and gives each of its test runs a private throwaway database) and `plan/allowlist-refresh-says-if-it-read` (names `AGENTS.md` and `docs/specs/operations.md`). Both are 36 commits behind `origin/main`. Whichever of the three merges later rebases on the others; the removal-check plan can use `tools/test-db --suffix` for its private databases once this plan lands. `gh pr list --state open` printed `[]` on 2026-12-01.

## Plan of Work

### M1: the tiers run in parallel by hand

Goal: a person can run either pytest tier with `-n auto --dist loadfile` and get the serial run's totals, each worker on its own database. `tools/verify` is not changed in this milestone and still runs serially, so the milestone's closing verify takes about six minutes.

In `pyproject.toml`, add `"pytest-xdist>=3.6,<4"` to the `dev` list of `[project.optional-dependencies]`. Then run `venv/bin/pip install -e ".[dev]"` in this worktree; it is the command the factory's setup agent ran to build this venv. `requirements.lock` is not touched.

In `tools/test-db`, add an optional `--suffix <s>`, accepted before or after `--drop`. `<s>` must match `^[a-z0-9]{1,32}$`; anything else, a `--suffix` with no value, and any other argument are refused with exit 2 and the usage text on stderr before anything touches the server, as unknown arguments are today. With a suffix the database is named `docket_test_<hash>_<s>`. `tools/test-db --drop` drops `docket_test_<hash>` and every database on the server whose name matches `^docket_test_<hash>_gw[0-9]+$` (the names the workers of an unsuffixed run use). `tools/test-db --drop --suffix <s>` drops `docket_test_<hash>_<s>` and every `docket_test_<hash>_<s>gw[0-9]+`. The list of names to drop is read with one `psql -Atc` query of `pg_database` on the maintenance URL the script already computes. Update the header comment and the usage text to say all of this. Nothing else about the script changes: stdout still carries the URL alone on a build and nothing on a drop.

Create `tests/support/parallel.py` (the package `tests/support/` exists and its `__init__.py` is empty; this module must import nothing from `docket`). It holds the three pure pieces, so they can be tested without workers. `scope_for(nodeid)` returns the unit of work a test belongs to: the constant `MIGRATION_SCOPE = "tests/integration::migrations"` when the file part of the node id (the text before the first `::`) ends with `tests/integration/test_<digits>_migration.py` or `tests/integration/test_migration_<digits>.py`, and the file part otherwise. `worker_suffix(base_url, worker)` returns the suffix to build for a worker: when the database name in `base_url` (the path after the last `/`, without any query string) matches `^docket_test_[0-9a-f]{8}_([a-z0-9]+)$` it is that group followed by the worker's name, and otherwise the worker's name alone; so a run on `docket_test_a045a44c` builds `gw0` and a run on `docket_test_a045a44c_scope` builds `scopegw0`; a base suffix longer than 24 characters raises `ValueError` saying the limit, because the worker's suffix must still pass `tools/test-db`'s 32. `build_worker_databases(base_url, count)` starts `tools/test-db --suffix <worker_suffix(base_url, "gw<i>")>` for i from 0 to count minus 1, all at once, each with `DATABASE_URL` set to `base_url` in its environment and the path to the script taken from this file's own location, waits for all, and returns a dict from worker name to the URL each printed; if any exits nonzero it raises `RuntimeError` carrying that build's stderr. `WORKER_URL_ENV_PREFIX = "DOCKET_TEST_WORKER_URL_"` names the variables the URLs are handed over in (`DOCKET_TEST_WORKER_URL_GW0` and so on, the worker's name upper-cased).

In `tests/conftest.py`, three additions, and the module docstring gains a paragraph describing them. First, at module level, after the existing `os.environ.setdefault` lines and before any import of `docket`: if `PYTEST_XDIST_WORKER` is set and the variable `DOCKET_TEST_WORKER_URL_<NAME>` is set, copy it into `os.environ["DATABASE_URL"]`. Second, in `pytest_sessionstart`, which is marked `@pytest.hookimpl(tryfirst=True)` so that it runs before pytest-xdist starts its workers whatever order the plugins were registered in, after the existing refusal has passed (so never under `-m live`, and never for a database not named `docket_test_*`): when this process is not a worker and `session.config.option` has a `numprocesses` that is a positive integer, call `build_worker_databases` with the URL the guard just checked and set each returned URL in `os.environ` under its variable; on `RuntimeError`, stop the session with `pytest.exit` and return code 2, the message beginning `tests: could not build the worker databases:` and carrying the error. When this process is a worker, the marker expression is not `live`, and no handed-over URL was found, stop with `pytest.exit` and return code 2 saying the worker was given no database of its own; a worker must never fall back to the shared one. Third, a hook marked `@pytest.hookimpl(optionalhook=True)` so that pytest accepts it when pytest-xdist is not installed: `pytest_xdist_make_scheduler(config, log)` returns `None` unless `config.getoption("dist")` is `"loadfile"`, and otherwise returns an instance of a subclass of `xdist.scheduler.loadscope.LoadScopeScheduling` whose `_split_scope(self, nodeid)` returns `scope_for(nodeid)`. That method is the one pytest-xdist's own file scheduler overrides; the version range in `pyproject.toml` is the guard against it moving.

In `tests/integration/test_search_vector_v3.py`, replace the skip in `_get_any_meeting_id`: when the database holds no meeting, insert one under Birmingham (the city migration 002 seeds; columns `municipality_id`, `title`, `meeting_date`, `external_id`, with `external_id` `'test-search-vector-v3'`) and return its id, and add a module-scoped fixture that deletes any meeting with that `external_id` when the module's tests are done. The eight tests then run on an empty database and the file leaves no meeting behind. No assertion in the file changes.

Add `tests/unit/test_parallel_support.py` with tests of the pure pieces: `scope_for` gives `MIGRATION_SCOPE` for every file that `glob("tests/integration/test_*migration*.py")` finds whose name has one of the two shapes (so a migration test added later is pinned without an edit) and for both example shapes, and gives the file path for `tests/integration/test_city_calendar_refresh.py::test_x`, for a unit-tier node id, and for `tests/integration/test_committee_documents_dry_run_before_045.py::test_x` (a name with a number that is not a migration test file); `worker_suffix` gives `gw3` for a plain base name, `scopegw3` for a suffixed one, and `gw3` for a name of another shape, and raises `ValueError` for a base suffix of 25 characters; the first name in `sorted(glob("tests/integration/test_*.py"))` has `MIGRATION_SCOPE` as its scope, the assertion's message saying that the migration files must be the first unit of the tier (`D122`) and that a new file must not sort before `test_029_migration.py`; the budget pattern verify uses (kept as a constant in `tests/support/parallel.py` and repeated in `tools/verify`, each naming the other in a comment) finds a positive integer on the Verify line of the real `AGENTS.md`; and `tools/test-db` run as a subprocess with `--suffix 'A b'`, with `--suffix` alone, and with `--bogus` exits 2 with a line on stderr and prints nothing on stdout (these refusals happen before the server is touched, so the test needs no database of its own).

### M2: verify runs in parallel, takes a lock, and prints its time against the budget

Goal: `./tools/verify` is the fast command, and the line in `AGENTS.md` beside it is true.

In `tools/verify`: set `WORKERS=${VERIFY_WORKERS:-auto}` and add `-n $WORKERS --dist loadfile` to the two pytest checks under `tests/` (the `unit+web+services` and `integration` checks). The `transcriber` check is unchanged: it takes about 11 seconds, has no conftest to hand its workers databases, and runs on the base database as today. `VERIFY_WORKERS=0` gives the serial run. Before the checks, print one line, `verify: pytest tiers run with -n $WORKERS on <cores> cores.`, the count from `getconf _NPROCESSORS_ONLN` (which printed `8` here at authoring), so a log read later says what the run had. If `venv/bin/python -c 'import xdist'` fails, print `verify: pytest-xdist is not installed in this checkout's venv; run: venv/bin/pip install -e ".[dev]"` and go on; the two tier checks then fail on pytest's own complaint about `-n`, which is the right result for a venv that cannot run them.

The lock. Before the database is built, open `venv/verify.lock` for appending on a spare descriptor (`exec 9>>venv/verify.lock`, which does not empty the file) and try `flock -n 9`. On failure read the file: print `verify: another ./tools/verify is running in this checkout (pid <pid>, lock venv/verify.lock); two runs would rebuild the test databases under each other. Wait for it to finish and run again.` and exit 3 without building or dropping anything. On success write the shell's process id into the file, replacing what it held, and only then set the exit trap that runs `tools/test-db --drop`; a run refused this way must never drop the other run's databases. The file is left in place when the run ends: the kernel releases the lock when the run and everything it started are gone, a file with an old pid in it and no holder blocks nothing, and no run ever judges a lock stale or removes one. If `flock` is not on `PATH`, print `verify: flock not found; running without the checkout lock.` and go on.

The budget line. Read the number with `sed -n 's/^- Verify .*budget[[:space:]]*\([0-9][0-9]*\)[[:space:]]*s.*/\1/p' AGENTS.md | head -1`. After the summary lines and before the final line, print exactly one of: `verify: <elapsed>s of the <budget> s budget (AGENTS.md Commands).` when the elapsed time is at or under the budget; `verify: OVER BUDGET: <elapsed>s against the <budget> s budget (AGENTS.md Commands); docs/capabilities/fast-verify.md says the budget or the command's contents must change.` when it is over; `verify: no budget found on the Verify line of AGENTS.md Commands (expected "budget <N> s").` when the number cannot be read. The line is printed whether the checks passed or failed and never changes the exit status. The final line keeps its two forms, and when checks failed the re-run lines still follow it. Each re-run line becomes `DATABASE_URL=$(tools/test-db) <command>; rc=$?; tools/test-db --drop; (exit $rc)`, so the line's exit status is the command's and not the drop's.

Update the script's header comment (the parallel tiers, `VERIFY_WORKERS`, the lock and exit 3, the budget line) and the comment above the checks, which today says to keep pytest's default collection order: the order that matters is now kept by `tests/conftest.py`, which pins the migration files to one worker.

In `AGENTS.md`, rewrite the Verify line of Commands. It must begin `- Verify (cheap, after any edit): ` followed by `./tools/verify` in backticks, state the observed duration on the development machine as this session observed it (written `about <N> seconds on the eight-core development machine`, N being the slower of this milestone's two passing parallel runs rounded up to the next ten), state `budget 240 s` in exactly those words, say that the two pytest checks run on every core with one throwaway database per worker, that the line before the last compares the run with the budget, that `VERIFY_WORKERS=0` runs them serially, that a second run in the same checkout is refused with exit 3, and that `docs/specs/operations.md` Tests has the detail. Keep what the line says today about the six checks, the refusal of bare `pytest`, and `D37`. Do not write the continuous-integration duration here; it has not been observed (see Validation and Acceptance, the operator's steps). In the Map, the `tools/` entry gains the words that `test-db` also builds a named database with `--suffix`.

### M3: the workflow scripts

Goal: no prompt states a duration, every prompt that runs verify gives a timeout above the budget, and the scripts' control flow can be exercised without a factory run.

A saved workflow is a JavaScript file under `.claude/workflows/` that the Workflow tool runs in a runtime with no shell, filesystem, or clock. Its first statement is `export const meta = { ... }`; the rest is a body that uses five names the runtime supplies: `args` (what the command was given), `agent(prompt, options)` (starts one agent and resolves to the object it returns, or a falsy value), `parallel(functions)` (runs several and resolves to their results in order), `log(line)`, and `phase(title)`. The body may `return` at top level. `tools/check-workflows`, verify's fourth check, parses each file and does not run it. The Workflow tool reads a script when a run is launched, so editing these files during a run of `cycle-run` does not change that run.

In `.claude/workflows/cycle-run.js`: add, in the Helpers block, `const VERIFY_TIMEOUT_MS = 600000` with a comment saying that `./tools/verify` finishes inside the budget `AGENTS.md` Commands states, that an agent's command is cut off at 300 seconds by default, and that 600000 is the longest timeout one command may be given. In the three prompts that run verify (the preflight's check 9, the judge's step 2, the final verify's step 1), replace the words about `300000 milliseconds` and `it takes about 150 seconds` with words built from the constant that say: give this one Bash call a timeout of `${VERIFY_TIMEOUT_MS}` milliseconds; the run finishes inside the budget `AGENTS.md` Commands states. No number of seconds appears in any prompt. In `reviewPrompt`, add one paragraph: a reviewer that runs tests does so on a database of its own, `DATABASE_URL=$(tools/test-db --suffix <lens>) venv/bin/python -m pytest <paths> -q -p no:cacheprovider; rc=$?; tools/test-db --drop --suffix <lens>; (exit $rc)` (so the line's exit status is pytest's, not the drop's), the suffix being the lens's name with everything but lower-case letters and digits removed (`correctness`, `scope`, `datahonesty`); and `./tools/verify` refuses to start while another run holds the worktree (exit 3, one line naming the holder), in which case the reviewer waits and runs it again. Repoint the two comments that cite `plans/active/factory-workflows.md` (lines 9 and 316) to `plans/completed/factory-workflows.md`.

In `.claude/workflows/cycle-plan.js`: in the author prompt (line 258), replace `(about 150 seconds)` with `(its duration and budget are stated in AGENTS.md Commands)`; repoint the comment at line 9 the same way. The setup prompt's `600000 milliseconds` for the venv build is about `pip`, not verify, and stays.

Create the stub runtime. `tools/fixtures/workflows/run` is an executable Node script with no dependencies (`node` is already required by `tools/check-workflows`). With no argument it runs every scenario file `tools/fixtures/workflows/scenarios/*.json` in name order; with paths, those. A scenario is a JSON object: `workflow` (the basename, `cycle-run` or `cycle-plan`), `args` (passed as `args`), `agents` (an object from label to the canned object that agent returns; an agent whose `options.label` is not a key is answered by the longest key its label begins with, and one that matches no key makes the scenario fail naming the label), and `expect` (`status`, the `status` of the object the body returns; `prompts_contain`, an object from label key to an array of strings each of which must occur in the prompt that agent was given; `prompts_never_contain`, an array of strings none of which may occur in any prompt of the run; `log_contains`, an array of strings each of which must occur in some logged line). The runner reads `.claude/workflows/<workflow>.js`, removes the meta declaration (from the line beginning `export const meta = {` to its matching closing brace, the rule `tools/check-workflows` states in its header), wraps the rest as the body of an async function of `args`, `agent`, `parallel`, `log`, `phase`, runs it with stubs that record every prompt by label, and checks `expect`. It prints `workflows-stub: <scenario file> ... ok` or `workflows-stub: <scenario file> ... FAILED: <reason>` per scenario and `workflows-stub: N of N ok` (exit 0) or `workflows-stub: K of N failed` (exit 1); zero scenarios is a failure. `tools/check-workflows` runs it with no argument after its own checks of the two files pass, prints its lines, and fails when it fails; its header comment says so.

Write five scenarios, reading each agent's schema in the script for the fields its canned return needs. `cycle-run.one-milestone.json`: args `["plans/active/example.md", 1]`, a passing preflight, a snapshot with one open entry, a milestone report, a judge with `judge_exit` 0 and `verify_exit` 0; expect status `advanced`, the `preflight` and `judge` prompts each containing `600000 milliseconds`. `cycle-run.closing.json`: a passing preflight and a first snapshot with no open entry, then the closing agents through to publish; expect the script's completed status, the `final verify` prompt containing `600000 milliseconds`, and each `review:` prompt containing `tools/test-db --suffix`. `cycle-plan.authored.json`: a goal and the five agents' returns to the end; expect the script's authored status and the `plan-author` prompt containing `AGENTS.md Commands`. `cycle-run.preflight-fail.json`: a preflight whose `verify` check is not ok; expect status `halt` and a logged line containing `preflight check verify failed`, and no agent after the preflight (an agent label the scenario does not list fails it, which is the check). `cycle-run.review-severe-halt.json`: as the closing scenario through the three reviewers, then a review record with `severe` 1; expect status `halt`, a logged line containing `review found 1 severe finding(s)`, and no retro agent. All five list `300000` and `about 150 seconds` under `prompts_never_contain`.

In `AGENTS.md`, the Map's `tools/` entry gains `fixtures/workflows/run` (the workflow scripts' stub runtime and its scenarios, run by `tools/check-workflows` and so by `./tools/verify`).

### M4: the closing documents

Goal: every document says what is now true, and the register is square.

`docs/specs/operations.md`. In Local environment, after the install commands, say that a venv built before this plan lacks pytest-xdist, that verify names the fix when it is missing, and that `venv/bin/pip install -e ".[dev]"` is run again in each existing checkout and worktree. In Tests, rewrite the description of the run to the present behaviour: the base database and, per pytest check, one database per worker named `docket_test_<hash>_gw<i>`, built by `tools/test-db --suffix` from `tests/conftest.py` at the start of each pytest run and so fresh for each; `-n auto --dist loadfile` and `VERIFY_WORKERS`; the migration files pinned to one worker in collection order and why (`D38`, `D122`), replacing the sentence that the integration tier keeps pytest's default file order; the lock, its line and exit 3; the budget line's three forms; `tools/test-db`'s four forms and what each drops; the by-hand line with `-n auto --dist loadfile` and with `--suffix` for a private database. Keep the sentence that the wall time and budget are stated once in `AGENTS.md` Commands. In the continuous-integration paragraph, add the three serial readings of 2026-11-30 and 2026-12-01 given in Context as the state before this plan, and say that the first parallel reading is recorded there by the operator when the pull request's job has run. In Running the factory, where it says one run happens at a time, add that a second `./tools/verify` in one worktree is now refused, and name `tools/fixtures/workflows/run` as how a script's control flow is exercised after an edit. The new text must not contain the strings `about 150 seconds`, `300000` or `budget 180`.

`skills/plan-author/SKILL.md` line 154 and `skills/plan-execute/SKILL.md` line 61: after each figure add `(the length of a run then; AGENTS.md Commands states today's)`, with the file name in backticks. Nothing else in either skill changes.

`docs/decisions/`: graduate three records in the format of `docs/decisions/DECISION_FORMAT.md`, numbered by the rule in Interfaces and Dependencies: the parallel tiers and per-worker databases (naming how it extends decision `0036` and keeps `0055`); the one budget that verify prints and does not enforce; the lock. Each cites this plan's Decision Log.

`docs/DEBT.md`. Delete rows `D93`, `D201`, `D82` and `D45`. Rows that cite a deleted id keep the citation with `(paid and deleted on <date> by plan verify-inside-its-budget)` after it: `D43` and `D131` cite `D45`. Add a dated sentence, naming this plan, to: `D43` and `D44` (re-deferred to the plan that follows this one for the closing sequence; this plan edited prompt text only); `D131` (re-deferred; plan `removal-check-is-a-committed-tool`); `D38` and `D122` (under workers the migration files are one unit on one worker, first in collection order and so first in that worker's fresh database, by `scope_for` in `tests/support/parallel.py`; the row stays open because the order is still what makes the tests pass). Add one row, numbered by the same rule: it lists the operator's steps of Validation and Acceptance in order, with "the pull request of plan `verify-inside-its-budget` is opened" as its trigger.

## Concrete Steps

Every command is run from `/home/thinkdarrell/docket-pub/.claude/worktrees/verify-inside-its-budget`. Give every `./tools/verify` call, and every whole-tier pytest call, a timeout of 600000 milliseconds. The transcripts below are expected output unless marked observed; where a line was run at authoring, the note says how far it got.

A session may skip its opening `./tools/verify` under the rule in `skills/plan-execute/SKILL.md` when nothing but the plan file differs from a tree a passing run measured. The authoring baseline passed at `944eebd` (Artifacts and Notes), and the authoring commit adds only this file.

To list this checkout's test databases (used by several checks below; observed at authoring to print nothing when none exists):

    psql postgresql://docket:docket_dev@localhost:5432/postgres -Atc "select datname from pg_database where datname like 'docket_test_a045a44c%' order by 1"

M1, after the edits:

    venv/bin/pip install -e ".[dev]"
    venv/bin/python -c "import xdist; print(xdist.__version__)"

Expected: a version 3.6 or later (3.8.0 was the newest on 2026-12-01). Not run at authoring in this venv. If `pip` cannot reach the package index, stop and record it; do not work around it.

    tools/test-db --suffix gw0 | sed 's#//[^@]*@#//***@#'
    tools/test-db --suffix 'A b'; echo "exit=$?"
    tools/test-db --drop; <the listing command>

Expected: `postgresql://***@localhost:5432/docket_test_a045a44c_gw0`; a usage line and `exit=2`; the listing prints nothing.

    DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider -n auto --dist loadfile | tail -1
    DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest tests/integration -q -p no:cacheprovider -n auto --dist loadfile | tail -1
    tools/test-db --drop

Expected: `<4023 plus the tests tests/unit/test_parallel_support.py collects> passed, 5 skipped, 4 xfailed, ... in <about 40>s` and `1212 passed, ... in <about 30>s` with no `skipped`. Observed at authoring with the prototype: `4023 passed, 5 skipped, 4 xfailed` in 36 s and `1204 passed, 8 skipped` in 27 s, the eight being the file M1 mends. Observed in M1 with the committed code: `4061 passed, 5 skipped, 4 xfailed, 10 warnings in 36.52s` and `1212 passed, 17 warnings in 27.02s`. (M1 session: send each of these runs to a log with `-rfE`, `> "${TMPDIR:-/tmp}/tier.log" 2>&1; echo "exit=$?"; tail -1 "${TMPDIR:-/tmp}/tier.log"`, and not through `| tail -1` alone; one run in M1 printed `2 errors` and the pipe had thrown away which.)

The pin (observed at authoring with the prototype on eight workers: the first command printed `102 [gw0]`, the second the 21 file names from `test_029_migration.py` to `test_051_migration.py` and then `test_migration_013.py`, the third a line for `tests/integration/test_029_migration.py::test_029_metadata_column_exists_and_is_jsonb`):

    DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest tests/integration -n auto --dist loadfile -v -p no:cacheprovider > "${TMPDIR:-/tmp}/pin.log" 2>&1; tools/test-db --drop
    grep -E '^\[gw[0-9]+\]' "${TMPDIR:-/tmp}/pin.log" | grep -E 'test_[0-9]+_migration\.py|test_migration_[0-9]+\.py' | grep -oE '^\[gw[0-9]+\]' | sort | uniq -c
    W=$(grep -E '^\[gw[0-9]+\]' "${TMPDIR:-/tmp}/pin.log" | grep -m1 'test_029_migration\.py' | grep -oE '^\[gw[0-9]+\]'); grep -F "$W" "${TMPDIR:-/tmp}/pin.log" | sed -E 's/.*tests\/integration\/(test_[a-z0-9_]+\.py).*/\1/' | uniq | head -21 | tr '\n' ' '
    grep -F -m1 "$W" "${TMPDIR:-/tmp}/pin.log"

The guard (observed at authoring with the prototype: the refusal text and `exit=2`):

    DATABASE_URL=postgresql://docket:docket_dev@localhost:5432/nonexistent_guardcheck venv/bin/python -m pytest tests/unit/test_dollar_tier.py -q -p no:cacheprovider -n 2 --dist loadfile > "${TMPDIR:-/tmp}/guard.log" 2>&1; echo "exit=$?"; tail -1 "${TMPDIR:-/tmp}/guard.log" | cut -c1-90

Expected: `exit=2` and a line beginning `! _pytest.outcomes.Exit: tests: refusing to run against database 'nonexistent_guardcheck'`, and the listing command prints nothing, because the controller refused before building. (The same line without `-n 2 --dist loadfile` was run at authoring on the unchanged tree and printed exactly that.) The database named does not exist, so nothing can be deleted if the guard were broken.

M2, after the edits:

    ./tools/verify > "${TMPDIR:-/tmp}/verify-parallel.log" 2>&1; echo "exit=$?"; grep -E "^verify:|passed" "${TMPDIR:-/tmp}/verify-parallel.log"
    VERIFY_WORKERS=0 ./tools/verify > "${TMPDIR:-/tmp}/verify-serial.log" 2>&1; echo "exit=$?"; grep -E "^verify:|passed" "${TMPDIR:-/tmp}/verify-serial.log"

Expected of the first: `exit=0`, the cores line, three pytest total lines, the seven summary lines, `verify: <N>s of the 240 s budget (AGENTS.md Commands).`, `verify: all 6 checks passed in <N>s.` with N at or under 120. Expected of the second: the same three total lines up to their times, and a last line of about 370 s preceded by `verify: OVER BUDGET: ...`, which is correct for a serial run and does not change `exit=0`. Observed in M2: 78 s and 363 s, both `exit=0`, the transcripts side by side in Artifacts and Notes. (M2 session: the `grep` also prints six `verify: running ...` lines, one per check, which the expectation above does not list.)

The failing case of the `fast-verify` card:

    printf 'def test_broken():\n    assert 1 == 2, "deliberately broken"\n' > tests/unit/test_zz_deliberately_broken.py
    ./tools/verify > "${TMPDIR:-/tmp}/verify-broken.log" 2>&1; echo "exit=$?"; grep -nE "^FAILED|^verify:|DATABASE_URL=" "${TMPDIR:-/tmp}/verify-broken.log"
    rm tests/unit/test_zz_deliberately_broken.py; git status --short

Expected: `exit=1`; a `FAILED tests/unit/test_zz_deliberately_broken.py::test_broken - AssertionError...` line at a lower line number than `verify: unit+web+services ... FAILED (..s)`; the budget line; `verify: 1 of 6 checks failed in ..s. ...`; one indented re-run line holding `-n auto --dist loadfile`. Run that re-run line before removing the file and see the same `FAILED` line. `git status --short` then shows only what the session has not yet committed.

The lock:

    ./tools/verify > "${TMPDIR:-/tmp}/verify-first.log" 2>&1 & sleep 3; ./tools/verify; echo "exit=$?"; wait; tail -1 "${TMPDIR:-/tmp}/verify-first.log"
    echo 999999 > venv/verify.lock; ./tools/verify | grep -E "another ./tools/verify|^verify: all"

Expected of the first: the refusal line naming the first run's pid and `exit=3`, then the first run's `verify: all 6 checks passed in ..s.` (the first run takes the lock before it builds a database, well inside the three seconds). Expected of the second: the passing last line alone; a lock file that holds a pid and that no process holds blocks nothing. Observed in M2 as expected, both. (M2 session: `tail -1` of the first run's log shows the last line only; `tail -2` shows the budget line too. To see that the refusal names the right pid, write `& FIRST=$!` and `echo $FIRST`.)

The budget line's other arms, each on an uncommitted edit that is reverted:

    sed -i 's/budget 240 s/budget 1 s/' AGENTS.md && ./tools/verify > "${TMPDIR:-/tmp}/verify-over.log" 2>&1; echo "exit=$?"; tail -2 "${TMPDIR:-/tmp}/verify-over.log"; git checkout AGENTS.md

Run this after the `AGENTS.md` edit is committed, so the checkout restores it. Expected: `exit=0`, then `verify: OVER BUDGET: <N>s against the 1 s budget ...` and the passing last line. Observed in M2 as expected, N 79. (The `sed` expression that reads the budget was run at authoring on today's `AGENTS.md` and printed `180`.)

    mkdir -p "${TMPDIR:-/tmp}/noxdist/xdist" && echo 'raise ImportError("blocked for the demonstration")' > "${TMPDIR:-/tmp}/noxdist/xdist/__init__.py" && PYTHONPATH="${TMPDIR:-/tmp}/noxdist" ./tools/verify 2>&1 | grep -E "^verify:"

Expected: the `pytest-xdist is not installed` line, the two tier checks `FAILED`, exit 1. Observed in M2: the line, and all three pytest checks `FAILED` (Surprises). Not run at authoring; if pytest's own behaviour with the blocked import differs (for instance it fails every pytest check), record what was printed: the clause is that the line naming the fix is printed and the run fails.

M3, after the edits:

    tools/check-workflows
    tools/fixtures/workflows/run
    grep -c "300000\|about 150 seconds\|plans/active/factory-workflows" .claude/workflows/cycle-run.js .claude/workflows/cycle-plan.js
    grep -c "VERIFY_TIMEOUT_MS" .claude/workflows/cycle-run.js

Expected: `workflows: 2 of 2 ok` followed by the stub's lines, since `tools/check-workflows` now runs it; five `workflows-stub: ... ok` lines and `workflows-stub: 5 of 5 ok` from each of the two commands; `.claude/workflows/cycle-run.js:0` and `.claude/workflows/cycle-plan.js:0` (today 5 and 2, counted as lines); a count of at least 4 lines (the definition and three prompts). Then show the stub can fail: in a scratch copy of one scenario, add `600000 milliseconds` to `prompts_never_contain`, run `tools/fixtures/workflows/run <that copy>`, and see `FAILED` naming the string and exit 1. Observed in M3 as expected, all of it, the count being 5 (the reviewers' paragraph uses the constant too); the transcripts are in Artifacts and Notes.

M4, after the edits:

    grep -rn "about 150 seconds\|300000\|budget 180" AGENTS.md .claude/workflows docs/specs docs/MATURITY.md docs/capabilities skills
    grep -cE '^\| (D93|D201|D82|D45) \|' docs/DEBT.md
    grep -c "verify-inside-its-budget" docs/DEBT.md
    git diff --stat origin/main -- .github GOALS.md docs/MATURITY.md docs/capabilities requirements.lock
    ./tools/verify | tail -2

(M4 session, observed: nothing; `0`; `6`, not 7, see Surprises, the count of new rows being one since the revision of 2026-12-01; nothing; the budget line and the passing last line at 78 s. The last command was run as `./tools/verify > <log> 2>&1; echo "exit=$?"; tail -2 <log>` so the totals were kept.) Expected: nothing (today the same command prints five lines, from `AGENTS.md` and the two workflow scripts; the search leaves out `docs/decisions/`, `docs/DEBT.md`, `plans/` and `tools/`, where the strings rightly remain in a dated record, in the history other rows quote, in archives, and in the stub's scenarios); `0`; at least 7 (five dated rows and two new ones, counted as lines); nothing; the budget line and the passing last line.

## Validation and Acceptance

M1 is accepted when, in this worktree: both by-hand parallel lines of Concrete Steps print totals equal to a serial run of the same tier on the same tree (run the same two lines without `-n auto --dist loadfile` and compare passed, skipped and xfailed; the integration tier prints `1212 passed` and no skips both ways); the pin commands show one worker for every migration test file, the 21 files in collection order, and a `test_029_migration.py` test as that worker's first; the guard line prints the refusal and `exit=2` and builds nothing; `tools/test-db` behaves as its three lines say and the listing is empty after `--drop`; and the closing `./tools/verify`, still serial, passes with the fast tiers at 4,023 plus the tests the new unit file collects.

M2 is accepted when: `./tools/verify` exits 0 with its last line's N at or under 120 and the budget line before it; the three pytest total lines of the parallel run and of `VERIFY_WORKERS=0 ./tools/verify` on the same tree agree in passed, skipped and xfailed, both transcripts recorded side by side in Artifacts and Notes; the deliberately broken test gives exit 1 with pytest's `FAILED` line above the summary and a re-run line that reproduces it; a second run started while the first holds the lock prints the refusal and exits 3 while the first still passes, and a lock file left with a pid in it and no holder does not block a run; the over-budget arm prints its line and exits 0; and `AGENTS.md` Commands states the duration this session observed and `budget 240 s`. If N is over 120, the milestone is not accepted: record the per-check times and stop; the estimate behind the budget would be wrong and the author's reasoning has to be redone before any document states a figure.

M3 is accepted when the four commands of Concrete Steps print what is expected there, and the altered scenario copy fails.

M4 is accepted when the five commands of Concrete Steps print what is expected there, and `docs/decisions/` holds the three new records.

What "the same tests" can and cannot show. Equal totals show that no test was lost, skipped, or newly failing under workers. They cannot show a test that passes for a different reason on a fresh database; the one such dependence found at authoring announced itself by skipping. A session that meets a test that fails only under workers records it in Surprises and mends the test's dependence on leftovers; it does not exclude the test or run its file serially without a Decision Log entry.

The operator's steps, which no session takes (a session cannot push or read the job's log, and cannot enter other checkouts). They are listed in order in the debt row M4 writes.

1. On the Legion, in the WSL terminal, after the factory opens the pull request: read the `verify` job's summary lines.

        gh run list --workflow verify --branch plan/verify-inside-its-budget --limit 2
        gh run view <the run's id> --log | grep -E "Z verify: "

   Expected: the cores line, seven summary lines, the budget line, and `verify: all 6 checks passed in <N>s.` with N under 240. Write the run id, the cores line and the last two lines into the continuous-integration paragraph of `docs/specs/operations.md`. If the budget line reads `OVER BUDGET`, the job is still green (verify does not fail on time) and the budget is wrong for the runner: that is a decision for the operator under `docs/capabilities/fast-verify.md`, recorded as a decision, not a number quietly raised.
2. On the Legion, in the WSL terminal, in `/home/thinkdarrell/docket-pub` (the main checkout) after the merge and `git pull`, and in each other worktree under `.claude/worktrees/` once it holds the merge: `venv/bin/pip install -e ".[dev]"`. Until then `./tools/verify` in that checkout prints the line naming this command and fails its two tier checks.
3. In any new Claude Code session after the merge, the edited workflow scripts are the ones `/cycle-plan` and `/cycle-run` load; a session open since before the merge runs `/reload-skills` first.

## Idempotence and Recovery

Every database this plan builds is recomputable from the checkout path and a suffix, and every build drops what it replaces, so any step can be run again. `tools/test-db --drop` after an interrupted run removes the base and the worker databases; the next run would replace them anyway. A killed `./tools/verify` leaves the file `venv/verify.lock` behind and holds nothing: the kernel released the lock when its processes ended, and the next run takes it. If a session leaves a lock while its verify is still running in the background, the lock is right and the session waits.

The deliberately broken test file and the altered `AGENTS.md` budget are never committed; each step ends by removing or restoring them, and `git status --short` is read afterwards. If a session ends in the middle of M1 with `tests/conftest.py` edited and `tools/test-db` not, the by-hand `-n` lines fail at the worker build with the usage text, and a serial run still works, so the tree is safe to pick up.

To back the whole change out, revert the commits: `tools/verify` returns to the serial run, and pytest-xdist left in a venv is inert without `-n`.

## Artifacts and Notes

The serial baseline, observed in this worktree at `944eebd` on 2026-12-01 (`./tools/verify`, exit 0):

    4023 passed, 5 skipped, 4 xfailed, 2 warnings in 215.16s (0:03:35)
    1212 passed, 2 warnings in 137.95s (0:02:17)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.45s
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (217s)
    verify: integration ... ok (139s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: all 6 checks passed in 367s.

The prototype's parallel totals, observed the same day on the same tree with the scratch plugin described in Context (not the code M1 writes):

    fast tiers, -n 8:   4023 passed, 5 skipped, 4 xfailed, 10 warnings in 36.10s
    fast tiers, -n 4:   4023 passed, 5 skipped, 4 xfailed, 6 warnings in 56.20s
    integration, -n 8:  1204 passed, 8 skipped, 17 warnings in 27.67s
    integration, -n 4:  1204 passed, 8 skipped, 9 warnings in 38.81s
    SKIPPED [8] tests/integration/test_search_vector_v3.py:36: No meetings in DB — run migrations and seed data first

Under `-q` pytest-xdist prints `bringing up nodes...` and no worker count, which is why verify prints the cores line itself.

M1, observed 2026-12-02 in this worktree. Before the code: `tests/unit/test_parallel_support.py` alone, committed with nothing it tests (its imports of `tests.support.parallel` are inside the test functions, so the file collects; `tools/test-db` still at its two forms), run with `DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest tests/unit/test_parallel_support.py -q -p no:cacheprovider`:

    38 failed, 1 warning in 0.11s

`venv/bin/pip install -e ".[dev]"` then `venv/bin/python -c "import xdist; print(xdist.__version__)"` printed `3.8.0`.

After `tools/test-db`, `tests/support/parallel.py` and the additions to `tests/conftest.py`, the same line printed `38 passed, 1 warning in 0.04s`.

`tools/test-db`, observed (the listing command printed nothing before the first line):

    $ tools/test-db --suffix gw0 2>/dev/null | sed 's#//[^@]*@#//***@#'
    postgresql://***@localhost:5432/docket_test_a045a44c_gw0
    $ tools/test-db --suffix 'A b'; echo "exit=$?"
    usage: tools/test-db                      build the disposable database; prints its URL
           tools/test-db --suffix <s>         build a second one, docket_test_<hash>_<s>; prints its URL
           tools/test-db --drop               drop it and its workers' (_gw<N>); prints nothing
           tools/test-db --drop --suffix <s>  drop that one and its workers' (_<s>gw<N>); prints nothing
           <s> is 1 to 32 characters, each a lower-case letter or a digit
    exit=2
    $ tools/test-db --drop; <the listing command>
    (nothing)

What each drop takes, observed: with the six databases `docket_test_a045a44c`, `..._gw1`, `..._scope`, `..._scopegw0`, `..._scopegw12` and `..._scopex` built, `tools/test-db --suffix scope --drop` (the options in the other order) left the base, `_gw1` and `_scopex`; `tools/test-db --drop` then left `_scopex` alone; `tools/test-db --drop --suffix scopex` left nothing.

The tiers by hand on the committed code (`16a1907`), each line as Concrete Steps gives it, parallel and then without `-n auto --dist loadfile`:

    fast tiers, -n auto:   4061 passed, 5 skipped, 4 xfailed, 10 warnings in 36.52s
    fast tiers, serial:    4061 passed, 5 skipped, 4 xfailed, 2 warnings in 212.44s (0:03:32)
    integration, -n auto:  1212 passed, 17 warnings in 27.02s
    integration, serial:   1212 passed, 2 warnings in 135.76s (0:02:15)

The serial integration run was made with `-rs` and its log holds no `SKIPPED` line. The parallel fast-tier line is the first of the 19 kept runs; the run made just before it on the same tree is the one that printed `4059 passed, 5 skipped, 4 xfailed, 10 warnings, 2 errors in 36.69s` (Surprises). After the fast tiers under `-n auto` the listing command printed the base database and `docket_test_a045a44c_gw0` to `_gw7`; after `tools/test-db --drop`, nothing. The five skips of the fast tiers are the same five both ways (`tests/web/test_p5_translation.py` lines 38, 64, 123 and 212, `tests/web/test_city_overview_render.py` line 158).

The pin, the three commands of Concrete Steps on an eight-worker run that ended `1212 passed, 17 warnings in 30.71s`:

    102 [gw0]
    test_029_migration.py test_033_migration.py test_034_migration.py test_035_migration.py test_036_migration.py test_037_migration.py test_038_migration.py test_039_migration.py test_040_migration.py test_041_migration.py test_042_migration.py test_043_migration.py test_044_migration.py test_045_migration.py test_046_migration.py test_047_migration.py test_048_migration.py test_049_migration.py test_050_migration.py test_051_migration.py test_migration_013.py
    [gw0] [  0%] PASSED tests/integration/test_029_migration.py::test_029_metadata_column_exists_and_is_jsonb

The guard, the line of Concrete Steps: `exit=2`, `! _pytest.outcomes.Exit: tests: refusing to run against database 'nonexistent_guardcheck':`, the listing empty before and after, and no `gw` anywhere in the log.

The conftest's other refusals, each run by hand on `tests/unit/test_dollar_tier.py`: with `PYTEST_XDIST_WORKER=gw0` set and no handed-over URL, `! _pytest.outcomes.Exit: tests: worker gw0 was given no database of its own (DOCKET_TEST_WORKER_URL_GW0 is not set); ...` and exit 2; with `-n 2 --dist loadfile` and a `DATABASE_URL` naming `docket_test_x` on a port nothing listens on, `Exit: tests: could not build the worker databases: tools/test-db --suffix gw0 exited 2:` and exit 2; with `-n 2 --dist loadfile` and a base suffix of 25 characters, `tests: could not build the worker databases: the database suffix 'aaaaaaaaaaaaaaaaaaaaaaaaa' is 25 characters; a run on workers takes a suffix of at most 24, ...` and exit 2; with `-n 0`, `83 passed` and only the base database in the listing. Three scratch tests (not committed) run with `-n 3 --dist loadfile` each wrote what its worker saw: `gw0 env=docket_test_a045a44c_gw0 config=docket_test_a045a44c_gw0 connected=docket_test_a045a44c_gw0`, and the same for `gw1` and `gw2` with their own names, `config` being `docket.config.DATABASE_URL` and `connected` being `select current_database()` through `docket.db.db`.

`tests/integration/test_search_vector_v3.py` alone on a freshly built database: `8 passed, 1 warning in 0.18s`, and `select count(*) from meetings` on that database afterwards printed `0`.

The removal check. 16 rules taken one at a time out of a copy of `tests/support/parallel.py` held in memory (a scratch pytest plugin that compiles the altered source as `tests.support.parallel`), `tests/unit/test_parallel_support.py` run against each: every one failed at least one test (the migration rule 6; `tests/integration/` in the pattern 1; each of the two file shapes 4 and 3; the first `::` 2; the base suffix carried into the worker's 3; the query string cut off 1; the cap removed 1, raised to 25 1, lowered to 23 2; the eight-hex shape of the name 1; the spacing before the budget's number 2 and after it 2; the `- Verify` anchor 2; the variable prefix 1; the scope's value 4), and with nothing removed `38 passed`. Seven rules taken one at a time out of a scratch copy of `tools/test-db` and the test's nine argument lists run against each copy on a port nothing listens on: every one let at least one list through (the character list 2, the empty suffix 1, the length 1, `--suffix` twice 1, `--drop` twice 1, the missing value 2, the unknown argument 1), and the unaltered copy none. 23 removals tried, 23 failed a test; no assertion was added after the commit that holds the tests failing (`f41e90a`).

The closing run, `./tools/verify` on commit `16a1907` with a clean tree, exit 0, the listing empty afterwards:

    4061 passed, 5 skipped, 4 xfailed, 2 warnings in 206.72s (0:03:26)
    1212 passed, 2 warnings in 136.68s (0:02:16)
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.79s
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (209s)
    verify: integration ... ok (137s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (12s)
    verify: plans ... ok (0s)
    verify: all 6 checks passed in 358s.

The commit after `16a1907` changes this file only, so M2's session may read this run as its opening run under the rule in Concrete Steps.

M2, observed 2026-12-02 in this worktree. The first run of the edited `tools/verify` (the tree of commit `30cc7d2`, `AGENTS.md` still saying `budget 180 s`), exit 0, the listing empty afterwards and `venv/verify.lock` holding the run's pid:

    verify: pytest tiers run with -n auto on 8 cores.
    4061 passed, 5 skipped, 4 xfailed, 10 warnings in 37.02s
    1212 passed, 17 warnings in 27.42s
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.20s
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (39s)
    verify: integration ... ok (28s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (10s)
    verify: plans ... ok (0s)
    verify: 78s of the 180 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

The lock, on commit `30cc7d2`. The first line of Concrete Steps, with the background run's pid kept (`& FIRST=$!`) and the listing read straight after the refusal:

    verify: another ./tools/verify is running in this checkout (pid 1365107, lock venv/verify.lock); two runs would rebuild the test databases under each other. Wait for it to finish and run again.
    exit=3
    first pid=1365107
    (the listing: the base database and _gw0 to _gw7, the first run's, all still there)
    verify: 78s of the 180 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

The first run's totals were `4061 passed, 5 skipped, 4 xfailed` and `1212 passed`. The second line, `echo 999999 > venv/verify.lock` and then a run: exit 0, no refusal line, `verify: all 6 checks passed in 78s.`, the same totals, the file then holding that run's pid (`1394206`), the listing empty.

The parallel and the serial run side by side, both on commit `1e8e1fd` with a clean tree, both exit 0 (`./tools/verify`, then `VERIFY_WORKERS=0 ./tools/verify`, as Concrete Steps writes them, the logs in the session scratchpad):

    verify: pytest tiers run with -n auto on 8 cores.               verify: pytest tiers run with -n 0 on 8 cores.
    4061 passed, 5 skipped, 4 xfailed, 10 warnings in 37.12s        4061 passed, 5 skipped, 4 xfailed, 2 warnings in 209.65s (0:03:29)
    1212 passed, 17 warnings in 26.65s                              1212 passed, 2 warnings in 140.02s (0:02:20)
    judge fixtures: 12 of 12 passed                                 judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.09s                                 147 passed, 1 warning in 10.22s
    verify: test-db ... ok (1s) <url>                               verify: test-db ... ok (0s) <url>
    verify: unit+web+services ... ok (38s)                          verify: unit+web+services ... ok (211s)
    verify: integration ... ok (28s)                                verify: integration ... ok (141s)
    verify: judge-fixtures ... ok (0s)                              verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)                                   verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)                                verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)                                       verify: plans ... ok (0s)
    verify: 78s of the 240 s budget (AGENTS.md Commands).           verify: OVER BUDGET: 363s against the 240 s budget (AGENTS.md Commands); docs/capabilities/fast-verify.md says the budget or the command's contents must change.
    verify: all 6 checks passed in 78s.                             verify: all 6 checks passed in 363s.

`<url>` is `postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c` in both. The figure in `AGENTS.md`, 80, is the slower of the two passing parallel runs made before that line was written (78 s and 78 s, the first run and the lock's first run) rounded up to the next ten.

The failing case of the `fast-verify` card, the three lines of Concrete Steps on commit `1e8e1fd` (numbers are line numbers of the log):

    exit=1
    197:FAILED tests/unit/test_zz_deliberately_broken.py::test_broken - AssertionErro...
    198:1 failed, 4061 passed, 5 skipped, 4 xfailed, 10 warnings in 36.88s
    286:verify: unit+web+services ... FAILED (38s)
    287:verify: integration ... ok (28s)
    292:verify: 78s of the 240 s budget (AGENTS.md Commands).
    293:verify: 1 of 6 checks failed in 78s. Each failing check's output is above its summary line; re-run one with:
    294:    DATABASE_URL=$(tools/test-db) venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider -n auto --dist loadfile; rc=$?; tools/test-db --drop; (exit $rc)

Line 294 run as printed, through `sh -c`, before the file was removed: exit 1, `FAILED tests/unit/test_zz_deliberately_broken.py::test_broken - AssertionErro...`, `1 failed, 4061 passed, 5 skipped, 4 xfailed, 10 warnings in 37.16s`, and the listing empty afterwards. After `rm`, `git status --short` printed nothing.

The over-budget arm, the line of Concrete Steps on commit `1e8e1fd`: `exit=0`, `verify: OVER BUDGET: 79s against the 1 s budget (AGENTS.md Commands); docs/capabilities/fast-verify.md says the budget or the command's contents must change.`, `verify: all 6 checks passed in 79s.`; `git checkout AGENTS.md` printed `Updated 1 path from the index`. The no-budget arm and the blocked import are in Surprises.

The closing run, `./tools/verify` on commit `3e744b8` with a clean tree, exit 0, the listing empty and `git status --short` printing nothing afterwards:

    verify: pytest tiers run with -n auto on 8 cores.
    4061 passed, 5 skipped, 4 xfailed, 10 warnings in 37.16s
    1212 passed, 17 warnings in 27.05s
    judge fixtures: 12 of 12 passed
    147 passed, 1 warning in 10.19s
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (38s)
    verify: integration ... ok (28s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (10s)
    verify: plans ... ok (0s)
    verify: 78s of the 240 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

The commit after `3e744b8` changes this file only, so M3's session may read this run as its opening run under the rule in Concrete Steps.

M3, observed 2026-12-02 in this worktree. Before the scripts were edited (commit `74d0394`: the stub and its five scenarios, the scripts untouched), `tools/fixtures/workflows/run`, exit 1, the reasons cut here to the first of each scenario:

    workflows-stub: tools/fixtures/workflows/scenarios/cycle-plan.authored.json ... FAILED: the prompt of agent "plan-author" does not contain "AGENTS.md Commands"; the prompt of agent "plan-author" contains "about 150 seconds"
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.closing.json ... FAILED: the prompt of agent "final verify" does not contain "600000 milliseconds"; ...
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.one-milestone.json ... FAILED: the prompt of agent "preflight" does not contain "600000 milliseconds"; ...
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.preflight-fail.json ... FAILED: the prompt of agent "preflight" contains "300000"; the prompt of agent "preflight" contains "about 150 seconds"
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.review-severe-halt.json ... FAILED: the prompt of agent "review: correctness" does not contain "tools/test-db --suffix"; ...
    workflows-stub: 5 of 5 failed

After the edits, the four commands of Concrete Steps. `tools/check-workflows`, exit 0 (run from the worktree root; run once from another directory by its absolute path, it ended with the same last line):

    workflows: .claude/workflows/cycle-plan.js ... ok
    workflows: .claude/workflows/cycle-run.js ... ok
    workflows: 2 of 2 ok
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-plan.authored.json ... ok
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.closing.json ... ok
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.one-milestone.json ... ok
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.preflight-fail.json ... ok
    workflows-stub: tools/fixtures/workflows/scenarios/cycle-run.review-severe-halt.json ... ok
    workflows-stub: 5 of 5 ok

`tools/fixtures/workflows/run`, exit 0: the same five `ok` lines and `workflows-stub: 5 of 5 ok`. `grep -c "300000\|about 150 seconds\|plans/active/factory-workflows" .claude/workflows/cycle-run.js .claude/workflows/cycle-plan.js` printed `.claude/workflows/cycle-run.js:0` and `.claude/workflows/cycle-plan.js:0` (before the edits `grep -n` of the same pattern named lines 9, 141, 236, 316 and 545 of the first and 9 and 258 of the second). `grep -c "VERIFY_TIMEOUT_MS" .claude/workflows/cycle-run.js` printed `5`: the definition, the three verify prompts, and the reviewers' paragraph.

The stub can fail. A scratch copy of `cycle-run.one-milestone.json` with `600000 milliseconds` added to `prompts_never_contain`, given to the stub by path, exit 1:

    workflows-stub: sc/a-never-600000.json ... FAILED: the prompt of agent "preflight" contains "600000 milliseconds"; the prompt of agent "judge 1" contains "600000 milliseconds"
    workflows-stub: 1 of 1 failed

Seven more scratch copies, one alteration each, run together (`8 of 8 failed`, exit 1): the expected status changed, `status is "advanced", expected "complete"`; a log line nothing logs, `no logged line contains "a line nothing logs"`; the closing scenario without its `publish` return, `agent label "publish" matches no key of the scenario's `agents``; `prompts_contain` misspelt, `unknown expect key "prompt_contains"`; a key that answers no agent, `no agent was answered by "snapshot", so its prompt cannot contain anything`; a workflow that does not exist, `cannot read .claude/workflows/no-such-script.js: ENOENT ...`; a file holding `{`, `cannot read the scenario: Expected property name or '}' in JSON ...`. In a scratch copy of the tree, `await new Promise(() => {})` put at the head of `cycle-plan.js`'s body printed `workflows-stub: a scenario never finished (its script is waiting on something no stub resolves)` and exit 1.

The removal check. A scratch script copied the stub, the scenarios, the two scripts and `tools/check-workflows` into a scratch tree of the same layout, took one rule out of the copy, and ran the copy's stub; with nothing removed, `5 of 5 ok`. Of the scripts' rules, 14 removals, each failing at least one scenario: the timeout sentence out of the preflight prompt (1 scenario), the judge's (1), the final verify's (1); the constant set to 300000 (4); the words about the budget out of all three (2); the reviewers' paragraph (2); the suffix left as the lens's name, `data-honesty` (1); one suffix for every lens (1); `(exit $rc)` dropped (1); the words `exit 3` (1); the author prompt saying `(about 150 seconds)` again (1); that parenthesis removed (1); the halt on a failing preflight check made unreachable (1, naming `snapshot 1`); the halt on a severe finding made unreachable (1, naming `retro`). Of the stub's rules, 4 removals: no prefix match (3 scenarios failed); zero scenarios (`workflows-stub: no scenarios under tools/fixtures/workflows/scenarios/`, exit 1); the first matching key taken instead of the longest, which failed nothing on the first run and fails `cycle-run.review-severe-halt.json` since the key `review` was added to it (Decision Log); and an unlisted label answered with nothing instead of failing, which fails nothing (Surprises). 18 tried, 17 failed. One assertion was added after the commit that holds the scenarios failing (`74d0394`): that key.

`tools/check-workflows` in the scratch tree: with the author prompt's duration put back, its two `ok` lines, `workflows: 2 of 2 ok`, the stub's lines with `cycle-plan.authored.json ... FAILED`, `workflows-stub: 1 of 5 failed`, exit 1; with a syntax error put into `cycle-plan.js`, `workflows: .claude/workflows/cycle-plan.js ... FAILED: node --check: ...`, `workflows: 1 of 2 failed`, exit 1, and no `workflows-stub:` line.

The reviewers' line, run by hand as the prompt writes it, through `sh -c`: with `--suffix correctness` and `tests/unit/test_parallel_support.py`, `38 passed, 1 warning in 0.04s` and exit 0; with `--suffix datahonesty` and a path that does not exist, pytest's exit 4 was the line's exit status; the listing command printed nothing after each.

The closing run, `./tools/verify` on commit `23943e4` with a clean tree, exit 0, the listing empty and `git status --short` printing nothing afterwards:

    verify: pytest tiers run with -n auto on 8 cores.
    4061 passed, 5 skipped, 4 xfailed, 10 warnings in 36.68s
    1212 passed, 17 warnings in 27.61s
    judge fixtures: 12 of 12 passed
    workflows: 2 of 2 ok
    workflows-stub: 5 of 5 ok
    147 passed, 1 warning in 10.43s
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (39s)
    verify: integration ... ok (28s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: 79s of the 240 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 79s.

The commit after `23943e4` changes this file only, so M4's session may read this run as its opening run under the rule in Concrete Steps.
M4, observed 2026-12-02 in this worktree. The five commands of Concrete Steps on commit `9791086` with a clean tree:

    $ grep -rn "about 150 seconds\|300000\|budget 180" AGENTS.md .claude/workflows docs/specs docs/MATURITY.md docs/capabilities skills
    (nothing, exit 1)
    $ grep -cE '^\| (D93|D201|D82|D45) \|' docs/DEBT.md
    0
    $ grep -c "verify-inside-its-budget" docs/DEBT.md
    6
    $ git diff --stat origin/main -- .github GOALS.md docs/MATURITY.md docs/capabilities requirements.lock
    (nothing, exit 0)
    $ ls docs/decisions | grep -E '^014[123]'
    0141-the-pytest-tiers-run-on-workers-each-on-a-throwaway-database-of-its-own-and-the-migration-files-stay-on-one.md
    0142-verify-has-one-budget-written-in-agents-md-which-it-prints-its-time-against-and-never-fails-on.md
    0143-one-verify-run-per-checkout-held-by-flock-and-a-second-is-refused-with-exit-3.md

The first command was also run at the start of the session, before any edit, and printed nothing then too: M2 and M3 had already removed the five lines the Concrete Steps say it printed at authoring, so its silence shows that M4's new text added none of the three strings, not that M4 removed any. The register's diff is 15 changed row lines: four deleted, five changed (one line out, one in, each), one added; a count of the cells of every row printed 5 for all 159 rows, so no row gained or lost a column.

The by-hand lines `docs/specs/operations.md` now writes, each run through `sh -c` as written, on commit `9791086`: the private database line with `--suffix mine` and `tests/unit/test_parallel_support.py`, `38 passed, 1 warning in 0.03s`, exit 0; the tier line with `-n auto --dist loadfile` on `tests/integration`, `1212 passed, 17 warnings in 27.65s`, exit 0; the listing command printed nothing after each. The private line under `-n 2 --dist loadfile` on `tests/unit/test_dollar_tier.py`, with the listing read before its drop: `83 passed`, and the listing named `docket_test_a045a44c_mine`, `_minegw0` and `_minegw1`, then nothing after the drop. The `gh` lines of row `D224` were not run: there is no pull request yet and a session does not push.

The closing run, `./tools/verify` on commit `9791086` with a clean tree, exit 0, the listing empty and `git status --short` printing nothing afterwards, and a count of the log's lines holding ` error` printing `0`:

    verify: pytest tiers run with -n auto on 8 cores.
    4061 passed, 5 skipped, 4 xfailed, 10 warnings in 36.86s
    1212 passed, 17 warnings in 27.00s
    judge fixtures: 12 of 12 passed
    workflows: 2 of 2 ok
    workflows-stub: 5 of 5 ok
    147 passed, 1 warning in 10.24s
    plans: 1 of 1 ok
    verify: test-db ... ok (0s) postgresql://docket:docket_dev@localhost:5432/docket_test_a045a44c
    verify: unit+web+services ... ok (39s)
    verify: integration ... ok (28s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (11s)
    verify: plans ... ok (0s)
    verify: 78s of the 240 s budget (AGENTS.md Commands).
    verify: all 6 checks passed in 78s.

The commit after `9791086` changes this file only.

## Interfaces and Dependencies

pytest-xdist, `>=3.6,<4`, in the `dev` extra of `pyproject.toml` only. It brings execnet. The upper bound is there because the scheduler rule subclasses `xdist.scheduler.loadscope.LoadScopeScheduling` and overrides `_split_scope`, a method name that a major version may change.

`tools/test-db`: the four forms given in the Plan of Work (bare; `--suffix <s>`; `--drop`; `--drop --suffix <s>`), `<s>` matching `^[a-z0-9]{1,32}$`, exit 2 for anything else. As built in M1: an option given twice is refused too, and a drop tries `WITH (FORCE)`, then a plain drop, then `WITH (FORCE)` again (Decision Log, M1 session).

`tests/support/parallel.py`: `MIGRATION_SCOPE`, `WORKER_URL_ENV_PREFIX`, `scope_for(nodeid: str) -> str`, `worker_suffix(base_url: str, worker: str) -> str`, `build_worker_databases(base_url: str, count: int) -> dict[str, str]`. As built in M1 it also holds `BUDGET_PATTERN`, the compiled pattern `^- Verify .*budget\s*([0-9]+)\s*s` matched against one line of `AGENTS.md` with the number in group 1 (M2 writes the same pattern for `sed` in `tools/verify` and a comment there naming this constant; the constant's comment already names `tools/verify`), and `MAX_BASE_SUFFIX = 24`.

`tools/verify`: the environment variable `VERIFY_WORKERS` (default `auto`; `0` is serial); the lock file `venv/verify.lock`, held with `flock` and holding the holder's pid; exit 0, 1, or 3; the cores line, the budget line in its three forms, and the unchanged final line, with the exact texts given in the Plan of Work. As built in M2: the lock is taken on descriptor 9, which every process the run starts inherits; the refusal says `pid unknown` when the file is empty; the cores line is the first `verify:` line of a run and the budget line is the one directly before the final line; a failing check's re-run line ends `; rc=$?; tools/test-db --drop; (exit $rc)`.

`.claude/workflows/cycle-run.js`: the constant `VERIFY_TIMEOUT_MS`. As built in M3: `VERIFY_TIMEOUT_MS = 600000`, joined into the preflight's check 9, the judge's step 2, the final verify's step 1 and the reviewers' paragraph; `lensSuffix(lens)` gives the suffix a reviewer's database takes (`correctness`, `scope`, `datahonesty`).

`tools/fixtures/workflows/run` and `tools/fixtures/workflows/scenarios/*.json`, with the scenario format and output lines given in the Plan of Work. As built in M3: the format is restated in the header comment of `tools/fixtures/workflows/run`; beyond the Plan of Work, a key the format does not name fails the scenario, `expect.status` is required, a `prompts_contain` key must be a key of `agents` and must have answered an agent, and a script that never finishes prints `workflows-stub: a scenario never finished (...)` and exits 1. `tools/check-workflows` runs the stub after `workflows: N of N ok` and exits with its status.

Numbers this plan does not spend in advance. A decision record or a debt row added in M4 takes the lowest number above every one spent on `origin/main` and on any open pull request at that moment. On 2026-12-01 the highest on `origin/main` were decision `0140` and row `D223`, and no pull request was open; those figures are a reading, not an allocation, and the session reads them again. Spent in M4, after reading them again (Decision Log): decision records `0141`, `0142`, `0143` and debt row `D224`.

Revision note, 2026-12-01 (authoring). This is the first version. It was written from the operator's goal and a scope brief, whose content is folded into Purpose and Context. Deliberately left out, at the operator's word or the brief's: the review-fix loop in `cycle-run`'s closing sequence and making closing resumable (`D43`), which a second plan takes; merging or re-modelling the factory's mechanical agents; adding `ruff` or any other check to verify (`D203`); GitHub issue #153 (`cycle-run` refuses the string form of its arguments); speeding up or deleting individual tests; `D41` and `D30`; the measurements of past runs in `GOALS.md`; any change to the continuous-integration runner or a split of its one job. The relayed line "or 'accepted' it's not always that" arrived with the goal and could not be related to it; nothing here acts on it, and the operator restates it if it was meant for this plan.

Revision note, 2026-12-01 (operator session, before any milestone ran). Revised against the principal engineer's review of this plan; the eight Decision Log entries dated 2026-12-01 and attributed to the operator session say what was taken, what was not, and why. Changed: the lock is held with `flock` on a file and nothing judges a lock stale; the session-start hook is marked `tryfirst`; a unit test pins the migration files as the first unit of the integration tier; lines that run pytest and then drop the database keep pytest's exit status; a base suffix is capped at 24 characters; the stub runtime has five scenarios, two of them halts, and `tools/check-workflows` runs it, so the debt row about it is not added; the budget pattern allows any spacing and is tested against `AGENTS.md`. Not taken: building worker databases from a template. The first revision note's last sentence, about a relayed line, is settled by the last of those entries.

Revision note, 2026-12-02 (M1 session). M1 executed and ticked. Added: three Surprises (the drop refused while an autovacuum worker is in the database; nothing committed tests the conftest's hooks; one parallel fast-tier run in 27 with two uncaptured errors, the carve-out), three Decision Log entries (the opening run read from the baseline; the drop's fallback, which the Plan of Work did not ask for; six ambiguities resolved), the M1 entry of Outcomes, the M1 transcripts in Artifacts and Notes, the observed totals and a warning against `| tail -1` in Concrete Steps, and in Interfaces the two constants and the drop's behaviour as built. No milestone's scope or acceptance was changed.

Revision note, 2026-12-02 (M2 session). M2 executed. Added: four Surprises (a blocked pytest-xdist import fails all three pytest checks; a Verify line with no budget also fails a unit test; nothing committed tests the additions to `tools/verify` and two arms were not run; M1's two errors did not recur in eight runs), two Decision Log entries (the opening run read from M1's closing run; four ambiguities resolved), the M2 entry of Outcomes, the M2 transcripts in Artifacts and Notes, observed notes in Concrete Steps, and in Interfaces `tools/verify` as built. No milestone's scope or acceptance was changed.

Revision note, 2026-12-02 (M3 session). M3 executed. Added: three Surprises (one rule of the stub is held by no committed scenario and nothing committed shows the stub failing; `tools/check-workflows` now ends with the stub's total; the scenarios failed first on prompt text only), four Decision Log entries (the opening run read from M2's closing run; the stub committed failing before the script edits; four ambiguities in the scripts resolved, among them a fifth use of the constant in the reviewers' paragraph; nine in the stub), the M3 entry of Outcomes, the M3 transcripts and the removal check in Artifacts and Notes, an observed note in Concrete Steps, and in Interfaces the constant and the stub as built. No milestone's scope or acceptance was changed.

Revision note, 2026-12-02 (M4 session). M4 executed. Added: three Surprises (the third acceptance command prints 6 where 7 is written, the carve-out; `GOALS.md` cites the deleted row `D201`; `D43` and `D44` cite line numbers M3 moved), four Decision Log entries (the opening run read from M3's closing run; the numbers spent; five ambiguities in the spec resolved; which entries graduated and which did not), the M4 entry of Outcomes with the plan's result against its purpose, the M4 transcripts in Artifacts and Notes, an observed note in Concrete Steps, and in Interfaces the numbers spent. No milestone's scope or acceptance was changed; the expectation of 7 is left as written with the observation beside it.
