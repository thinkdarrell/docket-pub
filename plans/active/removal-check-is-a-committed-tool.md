# The removal check is a committed tool: tools/removal-check

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

A milestone session in this repository writes tests and code. `skills/plan-execute/SKILL.md` tells it that a new test which passes on the first run of the code has not yet shown that it tests the code, and asks for a check this plan calls the removal check: take each rule the milestone states out of the code, one rule at a time, run the new tests against each altered copy, and look for the removals that no test fails on. A removal no test fails on is a rule no test pins. The check is worth a great deal: across eleven plans it found well over a hundred rules that no test held.

Today nothing is committed that performs it. Every session writes its own throwaway pytest plugin in its scratchpad (a session's private temporary directory), uses it, and discards it. Row `D131` of `docs/DEBT.md` records what that cost: over 3,000 removals made by plugins nobody can read again, and at least nine first passes in which the plugin, not the tests, gave a false or missing reading. The text to remove was misspelt and so removed nothing. The text stood in two places. The altered copy did not compile. The module had been imported before it was altered, or Python loaded a cached bytecode file, so the code that ran was the old code and every removal "survived". A plugin error was printed as a surviving removal. One removal never ended and the process died with no summary. And decision `0137` rests on the sum "242 of 253 removals did", which no committed file can reproduce.

After this plan a session no longer writes its own plugin. It writes the removals into a JSON file, commits it under `tests/removals/<plan-slug>/`, and runs one committed command:

    tools/removal-check tests/removals/<plan-slug>/<name>.json

The tool applies each removal alone to a temporary copy of the tree, never to the working tree; runs the named tests in a fresh Python process for each; prints exactly one verdict line per removal and one summary line; and refuses loudly, with its own exit status and a line naming the removal, every case that gave a false reading before, instead of counting it as a result. Its output holds no time and no temporary path, so the same command at the same commit prints the same bytes: a plan cites the file, the commit and the two lines, and a reviewer reproduces them from git.

How to see it working, when the plan is done. `./tools/verify` prints a seventh summary line, `verify: removal-check-fixtures ... ok`, and ends `verify: all 7 checks passed`; the self-test behind that line builds small fixture repositories and proves, case by case, that a pinned rule's removal is reported `failed`, that a genuinely unpinned rule's removal is reported `survived` with a nonzero exit, and that each refusal fires. Running the tool on the committed file `tests/removals/removal-check-is-a-committed-tool/real-tree.json` prints three `failed` lines and one accepted `survived` line for four rules of this repository's real code and exits 0, and `git status --porcelain` prints the same before and after. `grep -c '^| D131 ' docs/DEBT.md` prints `0`.

## Progress

- [ ] M1: `tools/removal-check <removals-file>` exists: it applies each removal of a JSON file alone to a temporary copy of the tree, runs the named pytest tests in a fresh process for each, prints one verdict line per removal and a summary, refuses a defective file or a failing baseline with exit 2 before any verdict, and leaves `git status --porcelain` unchanged; its self-test `tools/fixtures/removal-check/run` is the seventh check of `./tools/verify`, which exits zero; the card `docs/capabilities/removal-check.md` is listed `specced`; and the tool has been run on its own source with a committed removals file.
- [ ] M2: the tool shows that the altered file is what the tests read, or refuses: a removal whose file no named test reads is refused as `not-read` with exit 2, and the self-test proves the cases earlier scratchpad plugins misread (a conftest that imports the code first, a stale bytecode file, captured output streams, a file read from disk that is not Python, a script run in a child process); the tool has been run on its own source again; and `./tools/verify` exits zero.
- [ ] M3: a removal whose tests never end is reported `timed-out` with the summary still printed, an interrupted run leaves nothing behind, each test run gets a private throwaway database built by the copy's own `tools/test-db`, and the committed file `tests/removals/removal-check-is-a-committed-tool/real-tree.json` run on this repository prints three `failed` lines and one accepted `survived` line and exits 0, twice with identical output; and `./tools/verify` exits zero.
- [ ] M4: the closing documents: the card is `built` in `docs/capabilities/index.md` after both of its failing cases were observed, `skills/plan-execute/SKILL.md`, `AGENTS.md`, `docs/specs/operations.md`, `docs/specs/index.md` and `docs/MATURITY.md` name the tool, one decision record under `docs/decisions/` holds the design and its reasons, the `D131` row is gone from `docs/DEBT.md` and rows `D93`, `D201` and `D70` say this plan re-deferred them, and `./tools/verify` exits zero.

## Surprises & Discoveries

As authored on 2026-11-24 (UTC), nothing has been executed, so no milestone has a discovery to record. What the authoring read and ran is written here because a later session would otherwise meet it as a surprise. Every figure below was observed in this worktree at commit `0fadc41` (the commit this branch was cut from) unless it says otherwise.

- Observation (authoring, 2026-11-24): `./tools/verify` took 358 seconds, not the "about 150 seconds" `AGENTS.md` states (row `D93`). A milestone session runs it at its start and at its end, so budget about twelve minutes for the two runs, and run it under a command timeout longer than 300 seconds.
  Evidence: `verify: test-db ... ok (0s)`, `verify: unit+web+services ... ok (214s)`, `verify: integration ... ok (133s)`, `verify: judge-fixtures ... ok (1s)`, `verify: workflows ... ok (0s)`, `verify: transcriber ... ok (10s)`, `verify: plans ... ok (0s)`, `verify: all 6 checks passed in 358s.`; the tiers printed `3954 passed, 5 skipped, 4 xfailed`, `1178 passed` and `147 passed`.
- Observation (authoring, 2026-11-24): a Python audit hook sees every read of a file, which is how the tool can show positively that altered code was what ran. With no cached bytecode, importing a module raises the audit event `open` for its `.py` file; with a cached `.pyc` present, importing it raises no `open` for the source at all, so a stale cache is visible as a missing event. The hook also sees a script run as the main program, a script run by a child of a child process (when the hook is installed from a `sitecustomize` module on `PYTHONPATH`, which every Python process imports at start), a Jinja template, and a CSS file.
  Evidence: `PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX=/dev/null/x venv/bin/python -c "import sys; sys.addaudithook(...); import docket.enrichment.hearings"` printed `AUDIT open ('.../src/docket/enrichment/hearings.py', 'r', 524288)`; the same without `PYTHONPYCACHEPREFIX` printed nothing. A scratch `sitecustomize.py` logged `open` for a main script and for the same script run through `subprocess.run` from another Python process. In a scratch copy of the tree, `tests/services/test_errors_queue.py` logged 1 open of `src/docket/services/errors_queue.py`, `tests/web/test_coming_up_page.py` logged 1 open of `src/docket/web/templates/coming_up.html` and 11 of `src/docket/web/static/css/coming_up.css`, and `tests/unit/test_hearing_reader.py` logged 0 opens of `src/docket/blog/__init__.py`, a module it never imports. The event's path can be relative (`open src/docket/web/templates/base.html`), so the hook resolves it against the current directory. `venv/bin/python -c "import sitecustomize"` printed `ModuleNotFoundError`, so the venv has no `sitecustomize` of its own to shadow.
- Observation (authoring, 2026-11-24): a copy of the tree put first on `PYTHONPATH` wins over the editable install. The venv's `__editable__.docket-0.1.0.pth` adds this worktree's `src` to the path, and `PYTHONPATH` entries come before it.
  Evidence: with `PYTHONPATH=<copy>/src`, `venv/bin/python -c "import docket; print(docket.__file__)"` printed the copy's `src/docket/__init__.py`; `sys.path[:2]` printed `['', '/nonexistent/src']` for `PYTHONPATH=/nonexistent/src`.
- Observation (authoring, 2026-11-24): `tools/test-db` run from a copy of the tree builds a database of its own, because it names the database from the absolute path of the checkout that holds the script. The copy needs a `venv` entry for it: without one, the script's `venv/bin/python -c 'from docket.config import DATABASE_URL; ...'` fails, the script falls back to `postgresql://docket@localhost:5432/docket_db` with no password, and `psql` then waits for a password on the terminal for ever. The first prototype hung for over five minutes this way.
  Evidence: in a copy holding a symlink `venv` to this worktree's `venv`, `tools/test-db` printed a URL ending `docket_test_6fe5f4d1` (this worktree's own is `docket_test_edf71460`) in 0.30 s, and `tools/test-db --drop` followed by `tools/test-db` took 0.42 s. In the copy without the symlink, `ps` showed `psql postgresql://docket@localhost:5432/postgres ... DROP DATABASE IF EXISTS "docket_test_6fe5f4d1"` five minutes old and the output held `tools/test-db: 55: venv/bin/python: not found` and `Password for user docket:`. The worktree has no `.env`; `docket.config` finds the main checkout's by walking up from the current directory, which a copy under the system's temporary directory cannot do. So the tool resolves the server itself, in the checkout, and hands it to the copy's `tools/test-db` (Interfaces says how), gives that script no terminal, and bounds it by time.
- Observation (authoring, 2026-11-24): the tree holds one tracked symbolic link, `.claude/skills`, which points at `../skills`. A copy made with `cp --parents` stopped on it (`cp: -r not specified; omitting directory '.claude/skills'`). The tool copies a symbolic link as a link.
  Evidence: `git ls-files -s | awk '$1=="120000"'` printed one line, `.claude/skills`. `git ls-files -co --exclude-standard` listed 1,172 paths, 28 MB in all; a Python loop copied them in well under a second.
- Observation (authoring, 2026-11-24): what one test run costs. A fresh, empty bytecode cache adds about 1.3 s to a run, and the tests themselves dominate.
  Evidence: `tests/web/test_coming_up_page.py` (70 tests) took 14.7 s of wall time with an empty `PYTHONPYCACHEPREFIX` directory and 13.5 s with it filled; pytest reported 12.5 s and 12.3 s for the tests. `tests/services/test_errors_queue.py` (9 tests) took 1.1 s cold, `tests/unit/test_hearing_reader.py` (62 tests) 0.6 s cold. Building the database adds 0.3 to 0.4 s. So a removal costs about two seconds more than its tests, and a pass of 156 removals (the largest `D131` records) costs about five minutes plus the tests, which is why a removal may name its own narrower tests.
- Observation (authoring, 2026-11-24): four removals from this repository's real code, tried by hand in a scratch copy (a throwaway script under the ignored `venv/` directory, since deleted, that copied the tree, built a private database with the copy's `tools/test-db`, wrote one altered file, and ran pytest in a fresh process with the audit hook), gave the verdicts M3's acceptance states. They are the content of `real-tree.json` in Artifacts and Notes.
  Evidence: the script printed `'retry: attempts reset': pytest exit 1, opens 1 ... 1 failed, 8 passed` (failing `test_retry_item_returns_the_prior_status_and_resets_the_five_columns`); `'escalate: who escalated': pytest exit 1, opens 1 ... 2 failed, 7 passed` (first `test_escalate_item_keeps_the_keys_already_there_and_adds_the_two`); `'stage costs: ORDER BY stage': pytest exit 0, opens 1 ... 14 passed`; `'num stat: the sub line': pytest exit 1, opens 1 ... 1 failed, 41 passed` (`test_num_stat_renders_sub_when_provided`); and the three test files with nothing removed, `65 passed`. Each text to find occurs exactly once in its file (`grep -c` printed `1` for each of the three one-line texts, and the script asserted a count of one for all four). After this plan was written, the JSON block in Artifacts and Notes was parsed out of the plan file with `json.loads` and each `find` counted in its file: `1` four times, with 23, 12, 0 and 4 leading spaces.
- Observation (authoring, 2026-11-24): no pull request is open, and the highest numbers spent on `origin/main` are decision `0137` and debt row `D215`.
  Evidence: `gh pr list --state open --json number,title,headRefName` printed `[]` and exited 0; `ls docs/decisions | tail` ended at `0137-...`; the highest `^| D<n> ` in `docs/DEBT.md` is 215.
- Observation (authoring, 2026-11-24): the development machine's shell is zsh, its `grep` is ugrep, and its `tail` is uutils. An unquoted `--include=*.py` is refused by the shell (`no matches found`); quote it. Recursive `grep` prints paths without a leading `./`. `tail -1` before two files is refused; write `tail -n 1`. The system `python3` is 3.15.0 and the venv's is 3.10.22, which is why the tool is started through the venv (Interfaces).
  Evidence: the unquoted form printed `(eval):1: no matches found: --include=*.py`; `python3 --version` and `venv/bin/python --version` printed the two versions.

## Decision Log

- Decision: every test run is a fresh Python process against a temporary copy of the tree, with the altered text written to disk in the copy. The tool does not substitute altered source in memory.
  Rationale: `D131`'s trigger asked for a runner with three ways of substituting altered source (re-executing a service module, swapping a route function's code, handing Jinja an altered template). Each of those is a mechanism that can itself misread, and three of the recorded misreadings came from exactly that: `create_app` rebound after `tests/web/conftest.py` had imported it, `scheduler.py` loaded from a cached `.pyc`, and a mark written to a stream the tests capture. A fresh process reading an altered file from disk has none of them by construction, and it also reaches what substitution in memory could not: a test that reads the file on disk, a template, a CSS file, a script run in a child process. One mechanism replaces three. The cost was measured (about two seconds a removal beyond its tests) and is bounded by letting a removal name narrower tests. The alternative of a detached `git worktree` as the copy was not taken: it registers itself in the repository's `.git`, so a killed run leaves an entry behind, and it holds only committed content, where a session needs to check code it has not committed yet.
  Date/Author: 2026-11-24, plan author.
- Decision: the tool still asserts positively that the altered file was read, with an audit hook installed from a `sitecustomize` module in every Python process of the run, and refuses a removal as `not-read` when no process opened the file.
  Rationale: "by construction" is an argument, and `D131` is a list of arguments that failed. The hook turns the argument into an observation: no `open` event for the altered file means the tests named do not exercise it (or something loaded other code), and that is a refusal, never a `survived`. The hook writes to a file opened by descriptor, not to a stream, because one plugin lost 35 readings to a captured stream. A pytest plugin loaded with `-p` was the alternative; it does not reach a script the tests run in a child process.
  Date/Author: 2026-11-24, plan author.
- Decision: each test run gets its own throwaway database, built by running the copy's own `tools/test-db` and dropped after the run.
  Rationale: the tests need a database named `docket_test_*` (`tests/conftest.py` refuses any other). `tools/test-db` names the database from the path of the checkout that holds it, so the copy's script yields a name no other process uses: the tool cannot collide with a `./tools/verify` running in the same checkout (the hazard of `D201` and `D82`), and two removal checks cannot collide with each other. A database per run, not per pass, because altered code may write rows that make a later removal's tests fail for the wrong reason, which would count an unpinned rule as pinned; the build costs 0.3 to 0.4 s. Editing `tools/test-db` to take a name was the alternative; it would trip `D82`'s trigger and change a script three other things depend on.
  Date/Author: 2026-11-24, plan author.
- Decision: the removals, the tests and the time limit live in one JSON file that the session commits under `tests/removals/<plan-slug>/`, and the tool takes that file as its only argument. The tool's standard output holds no duration and no temporary path.
  Rationale: a record a reviewer can reproduce needs every input in git and an output that is the same twice. Tests on the command line would be a second input outside the file. JSON because Python 3.10's standard library reads it and its string escapes state exact text without a rule of the tool's own; TOML needs Python 3.11 or a dependency, and a hand-made format needs its own parser and its own rules about trailing newlines, which is the kind of homemade part this plan exists to retire. Under `tests/` and not under `plans/`, because `plans/PLANS.md` rules out per-milestone files beside a plan, and because the file stays where it is when the plan moves to `plans/completed/`.
  Date/Author: 2026-11-24, plan author.
- Decision: a removal may carry a `survives` key whose value is the reason nothing can tell the rule from its absence. Such a removal is expected to survive; the tool exits 0 only when every removal's verdict is the one the file expects.
  Rationale: the skill already allows a surviving removal when a Surprises entry says why no test can see it, and every plan `D131` describes has a few. Without the key a finished, honest record could never exit 0, and the reason would live only in the plan's prose. With it the committed file is the whole account, the summary still counts accepted survivors apart, and an expectation that goes stale (the removal now fails a test) is itself reported.
  Date/Author: 2026-11-24, plan author.
- Decision: the self-test is a pytest file behind the shell entry `tools/fixtures/removal-check/run`, not a shell script of cases like `tools/fixtures/judge/run`, and each code milestone runs the tool on the tool's own source against that file.
  Rationale: the tool judges pytest tests. With its own cases written in pytest, the tool can check itself: each rule of `tools/removal_check.py` is taken out and the cases are run. That is the skill's own requirement applied to this plan's new tests, met with the committed tool and not with one more scratchpad plugin, and it is the first real use of the nested case (a tool run inside a tool run). The scope brief asked for a self-test "shaped like `tools/fixtures/judge/run`"; the entry point, the temporary fixture repositories, one line per case and the wiring into verify keep that shape.
  Date/Author: 2026-11-24, plan author.
- Decision: `D93` is re-deferred. This plan adds a seventh check to `tools/verify`, which is that row's trigger, and does not settle the budget or make verify compare its time with one.
  Rationale: which side moves (a budget per environment, a faster run, a verify that fails past its budget) is the operator's choice by the row's own words, and re-measuring continuous integration is outside a goal stated as the removal check. The new check adds time to a command already at 358 s; M1 and M3 record how much, and M4 adds the readings to the row.
  Date/Author: 2026-11-24, plan author.
- Decision: `D201` is re-deferred. This plan changes `tools/verify` by one `check` line, which is that row's trigger, and adds no lock.
  Rationale: a lock that makes a second `./tools/verify` refuse changes what `cycle-run`'s three parallel reviewers see (`D82`) and needs its own acceptance; it is a change to the harness the operator did not ask for here. The new tool does not meet the hazard, because it never uses the checkout's shared database.
  Date/Author: 2026-11-24, plan author.
- Decision: `D70` is re-deferred. Its trigger names the next capability-build pass over `docs/`; this pass builds a tool, not the `doc-integrity` check, and adds no uniqueness check to verify.
  Rationale: the uniqueness check belongs to the `doc-integrity` card. This plan spends one decision number in M4 under the rule in Interfaces; the author read the open pull requests on 2026-11-24 (none), and the retro reads them again.
  Date/Author: 2026-11-24, plan author.
- Decision: the branch was moved onto `origin/main` at `59a487b` before any milestone ran, and `59a487b` is the commit of the passing baseline run, in place of `0fadc41`.
  Rationale: pull request #205 (plan `admin-profile-and-coverage-after-login`) merged after this plan was authored and added four integration tests, so the totals authoring read at `0fadc41` no longer describe the tree a session starts from. The one plan commit was rebased (`git rebase origin/main`, no conflict; the branch had not been pushed) and `./tools/verify` was run in this worktree at the rebased commit, whose tree differs from `59a487b` by this plan file alone: `3954 passed, 5 skipped, 4 xfailed`, `1182 passed`, `judge fixtures: 12 of 12 passed`, `147 passed`, `verify: all 6 checks passed in 356s.` Wherever this plan gives the integration tier as 1178, read 1182; every other figure observed at `0fadc41` stands unchecked against `59a487b`, and of the files #205 changed this plan cites only `docs/DEBT.md`, `docs/specs/index.md` and `src/docket/services/query.py`, whose change (the docstring and signature of `get_admin_profile`) is not near the `ORDER BY stage` rule of `real-tree.json`. #205 also added a paragraph to `skills/plan-author/SKILL.md` asking that the debt rows a plan's edited files pass by be found by grep; this plan was authored before it and that grep was not run again here.
  Date/Author: 2026-11-24, a Claude Code session at the operator's request ("can we catch up"), outside any milestone.

## Outcomes & Retrospective

As authored on 2026-11-24 (UTC), nothing has been executed and there is no outcome to report. The closing retrospective is written by the retro stage, not by a milestone of this plan.

## Context and Orientation

docket.pub is a Python 3.10 application (Flask, PostgreSQL) whose code is under `src/docket/` and whose tests are under `tests/` (tiers `unit`, `web`, `services`, `integration`) and `transcriber/tests/`. Work of any size runs under a plan in `plans/active/`, one milestone per fresh session, and the harness that runs those sessions lives in `tools/`, `skills/` and `.claude/workflows/`. This plan changes the harness only: nothing under `src/` or `tests/` (apart from new files under `tests/removals/`) is edited, and no page a reader sees changes.

The terms this plan uses. A rule is one clause of code a milestone states and a test is meant to hold: a `WHERE` condition, a guard, a line of a template. A removal is one alteration that takes a rule out: a file, an exact piece of its text, and what to put in its place (nothing, by default). A removal is pinned when at least one test fails with it applied, and survives when every test still passes. The baseline is a run of the tests with nothing removed. The copy is a temporary directory holding every file `git ls-files -co --exclude-standard` lists (tracked files and untracked files that are not ignored, with their working-tree content), which is where alterations are written; the working tree is the checkout itself and is never written. The probe is the audit hook described in the Decision Log: a few lines of Python, installed in every Python process of a test run, that append one line to a log file each time a watched file is opened. A refusal is the tool declining to give a verdict, with a line that says why and exit status 2.

The files that matter, and what each one is today.

`skills/plan-execute/SKILL.md` is the procedure a milestone session follows. Its paragraph at lines 91 to 105 states the check and tells the session to make it with "a scratch script or pytest plugin in the session scratchpad that compiles the altered source". M4 replaces that paragraph. `.claude/skills` is a symbolic link to `skills`, so there is one file to edit.

`docs/DEBT.md` is the register of deliberate deferrals, one table row per item with a stable id. Row `D131` (line 98) is the one this plan pays; closed rows are deleted. The id `D131` occurs twice in the file: the row itself, and one mention inside row `D70` (line 59), which lists numbers earlier plans spent ("the highest ids on `main` and `origin/main` were `0094` and `D131`"). That mention is history and stays, so after M4 `grep -c 'D131' docs/DEBT.md` prints `1` and `grep -c '^| D131 ' docs/DEBT.md` prints `0`. Outside that file and outside `plans/completed/` (history, never edited), `grep -rn 'D131'` over the repository prints nothing today; the decision record M4 writes will cite the row as what it paid, which is right for a dated record.

`tools/verify` is the one check command (`./tools/verify`). It builds a throwaway database with `tools/test-db`, exports its URL as `DATABASE_URL`, runs six checks through a shell function `check <name> <command...>`, prints one `verify: <name> ... ok (Ns)` or `FAILED` line per check and a last line `verify: all 6 checks passed in Ns.`, and drops the database. The sixth check is `check "plans" tools/check-plans`; four documents call it "the sixth check" (`AGENTS.md`, `docs/specs/operations.md`, `docs/capabilities/index.md`, `docs/capabilities/evidence-check.md`), so the new check goes after it, as the seventh, and those statements stay true. `.claude/workflows/cycle-run.js` reads verify's exit status and last line and does not parse the count, so it needs no edit, and this plan makes none (an edit there would trip `D45` and `D82`). `.github/workflows/verify.yml` runs `./tools/verify` by name and needs no edit either.

`tools/test-db` builds the throwaway database: it changes to the checkout that holds the script, names the database `docket_test_` plus the first eight hex characters of the SHA-1 of that checkout's absolute path, resolves the server from `DATABASE_URL` in the environment or else from `docket.config`, applies every migration with `venv/bin/python -m docket.migrations.runner`, and prints the URL alone on standard output; `tools/test-db --drop` drops it. This plan does not edit it.

`tools/fixtures/judge/run` is the model for a self-test: it builds throwaway git repositories under a temporary directory, with the machine's git configuration switched off (`GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, fixed author and committer names), runs the tool under test on each, and asserts the exit status and the first word of the output.

`tests/conftest.py` refuses, with exit status 2 before any test is collected, a `DATABASE_URL` whose database is not named `docket_test_*`. `tests/web/conftest.py` imports `create_app` at the top of the module, which is why a plugin that rebound `docket.web.create_app` afterwards changed nothing. `pyproject.toml` sets `testpaths = ["tests"]` and `addopts = "-m 'not live'"`; a pytest run given explicit paths ignores `testpaths`.

`docs/capabilities/` holds one card per mechanical check, in the five sections `docs/capabilities/CARD_FORMAT.md` defines (Invariant, Enforcement point, Acceptance, Remediation message, optional Per-stack hints), and `docs/capabilities/index.md` is the one place a card's status is written: `specced` (the card exists), `built` (the check exists and was seen to fail on a real violation), `enforced` (it runs where it cannot be skipped). `docs/capabilities/judge-milestone.md` is the nearest example: a tool run by sessions, with a fixture self-test inside verify, listed `built`. `skills/capability-build/SKILL.md` is the procedure for building a card's check; M4's promotion follows its steps 6 to 10.

`docs/specs/operations.md` is the present-tense description of how the system is run; its Tests section lists verify's checks in order. `docs/specs/index.md` has one row per spec, and the row for `operations.md` lists the same checks. `docs/MATURITY.md` line 5 counts the cards past `specced` ("Three cards ... One is `built`"). `AGENTS.md` (51 lines) has a Map line for `tools/` and a Commands line for verify that lists its checks.

Decision `0137` (`docs/decisions/0137-...md`) states "242 of 253 removals did". Decision records are append-only and this plan does not edit it; the scratchpad plugins behind that figure are gone, so it cannot be reproduced, and the tool makes later figures reproducible.

What the brief for this plan settled, folded in here. The outcome is the five observable points in Purpose and in each milestone's acceptance. The debt this plan pays is `D131`. The debt whose triggers it trips is `D93` and `D201` (both name "the next change to `tools/verify`") and, at the margin, `D70` (the next capability-build pass); the Decision Log re-defers each by name and M4 writes that into the rows. `D82` (trigger: the next change to `cycle-run.js` or `tools/test-db`) and `D45` (the next edit to a workflow script) are not tripped, because neither file is edited. The one spec altered is `docs/specs/operations.md`.

No other plan is in flight: `plans/active/` held no file when this one was authored.

## Plan of Work

The work is four milestones. Each is one session. Every session starts and ends with `./tools/verify`, and every commit of a session changes this plan file (decision `0037`); the text of a Progress line is never reworded, only ticked.

### M1: the tool, its refusals before any test runs, and its self-test in verify

At the end of M1 a person can write a removals file, run the tool, and read one honest line per removal; the working tree is untouched; and verify runs the tool's self-test.

Write, in this order, committing at each step. First the card `docs/capabilities/removal-check.md`, with the text given in Artifacts and Notes, and its row in `docs/capabilities/index.md` with status `specced` and `—` under "Enforced at". Second the self-test: `tools/fixtures/removal-check/test_removal_check_cases.py` with the M1 cases listed in Validation and Acceptance, and the entry script `tools/fixtures/removal-check/run`; run it and see every case fail because `tools/removal-check` does not exist, and commit that state, so the cases are in git failing before the code that passes them. Third the tool: the launcher `tools/removal-check` and the program `tools/removal_check.py`, to the contract in Interfaces and Dependencies, as far as M1's part of it (the file format and its defects, the copy, the baseline, one fresh process per removal with a fresh empty bytecode cache, the verdicts `failed` and `survived`, the `survives` expectation, classification by pytest's exit status, the header and summary lines, the internal-error line, and the child environment). Fourth the wiring: one line in `tools/verify` after the `plans` check,

    check "removal-check-fixtures" tools/fixtures/removal-check/run

and the header comment of `tools/verify` names the new check after `tools/check-plans`. Fifth the tool on itself: write `tests/removals/removal-check-is-a-committed-tool/m1.json`, whose removals take out, one at a time, each rule of `tools/removal_check.py` that M1 wrote (each refusal, each branch of the verdict, the restore of the copy, the expectation logic), each naming in its own `tests` the case or cases meant to pin it; commit it; run the tool on it from a clean tree; give every survivor an assertion in a named case, or a `survives` reason and a Surprises entry; and record the first and last lines of the final run.

M1 does not build the probe, the time limit, interrupt handling or the database; a removals file that needs them is M2's and M3's. Until M3 the tool passes `DATABASE_URL` through unchanged, so in M1 and M2 it is run only on the fixture repositories and on its own source, neither of which touches a database.

### M2: the altered file is what the tests read, or the tool refuses

At the end of M2 the tool no longer rests on the argument that a fresh process must read the altered file: it observes the read, and refuses when it did not happen.

Add the probe to `tools/removal_check.py` as Interfaces describes: the hook's source held in the program as a string, written at the start of a run to `sitecustomize.py` in a directory of the tool's temporary area, that directory first on the child's `PYTHONPATH`. In the baseline of each test set the probe watches every file a removal of that set alters, and a file no process opened is a refusal before any removal runs. In each removal's run it watches the altered file, and a run in which no process opened it gives `refused not-read`. After each run and before restoring, the tool reads the altered file in the copy and requires it to hold the altered text still (a test that rewrote it is `refused altered-file-changed`), and after restoring requires the original text.

Add the M2 cases to the self-test (listed in Validation and Acceptance): each builds a fixture that an in-memory plugin misread, and asserts the committed tool reads it right. As in M1, commit the cases failing first, where they can fail (the `not-read` case fails before the probe exists; the cases that already pass because a fresh process handles them are committed with a note in the plan saying they passed on first run, and their pinning is shown by the removals file below). Then write `tests/removals/removal-check-is-a-committed-tool/m2.json` for the rules M2 added, run it, and record it as in M1. Re-run `m1.json` too and record that its verdicts are unchanged or say which changed and why.

### M3: bounded, clean, with its own database, and shown on the real tree

At the end of M3 the tool can be run on this repository's real tests, a removal that never ends cannot kill the run, and an interrupted run leaves nothing.

Add the time limit: each pytest process is started in its own process group and killed as a group when it runs past `timeout_seconds`; a removal whose run was killed is `timed-out`, the run goes on to the next removal, and the summary is printed. A baseline that times out is a refusal. Add interrupt handling: on SIGINT or SIGTERM the tool kills the running child's group, drops the database it built, deletes its temporary area, prints the `interrupted` line and exits 130. Add the database: when the copy holds an executable `tools/test-db`, each test run (baseline and removal alike) is preceded by building a database with the copy's script and followed by dropping it, as Interfaces describes, including the resolution of the server in the checkout and the refusal when the build fails or does not end.

Add the M3 cases to the self-test, failing first. Then commit `tests/removals/removal-check-is-a-committed-tool/real-tree.json` with the content given in Artifacts and Notes, run the tool on it twice from a clean tree, and compare the two outputs. Record the wall time of that run and of the `removal-check-fixtures` check. Write `m3.json` for the rules M3 added, run it and record it, and re-run `m1.json` and `m2.json` (from M3 on, a run on this repository builds and drops a database for every test run because the copy holds `tools/test-db`; the fixture cases do not use it, and it costs under half a second a run).

### M4: the closing documents

At the end of M4 every document a session reads points at the tool, the card is promoted on observed failures, and the debt row is gone. This milestone moves no plan file and writes no retrospective; the retro stage does both.

Promote the card: perform the card's two failing cases exactly as it instructs (Validation and Acceptance repeats them), record the violating change, the command and the failure text in this plan, revert, and change the row in `docs/capabilities/index.md` to `built` with the enforcement text given in Artifacts and Notes. If a string the card quotes differs from what the tool prints after M2 and M3, the card is corrected to the tool and the Decision Log says which string.

Write the decision record under `docs/decisions/`, in the four fields of `docs/decisions/DECISION_FORMAT.md`, numbered by the rule in Interfaces. Its Decision states the rules that bind future work: the removal check is made with `tools/removal-check` and a committed file under `tests/removals/`, never with a session's own plugin; the tool alters a copy and runs a fresh process, and does not substitute source in memory; whatever is not an observed verdict is a refusal. Its Rationale gives the reasons in this plan's Decision Log, names row `D131` as what it paid and decision `0137`'s figure as the record it could not have reproduced.

Replace lines 91 to 105 of `skills/plan-execute/SKILL.md` (from "New tests that pass on the first run" to "none of which the failing-first commit could show.") with the paragraph in Artifacts and Notes. Edit `AGENTS.md` as Artifacts and Notes gives: the `tools/` line of the Map, a Map line for `tests/removals/`, the Verify line of Commands, and a new Commands line. Edit `docs/specs/operations.md`, Tests: the sentence listing verify's checks gains the seventh, and one new paragraph after the paragraph on the milestone judge says, in the present tense, what the tool is, how it is run, what it does to the working tree (nothing), what database it uses, its exit statuses, and that the removals files live under `tests/removals/`, linking to the card for the contract and not restating it. Edit the `operations.md` row of `docs/specs/index.md` to list "the removal check's self-test as its seventh". Edit line 5 of `docs/MATURITY.md`: four cards are past `specced`, two are `built` (`judge-milestone`, and `removal-check`, which is `tools/removal-check` with its self-test inside verify, run by milestone sessions), and all four were seen to fail before promotion.

Edit `docs/DEBT.md`: delete the `D131` row. Append to row `D93` one sentence with this plan's readings (the 358 s at authoring, each session's verify times, the time of the new check) and that the plan added a seventh check and re-deferred the row in its Decision Log on 2026-11-24. Append to row `D201` one sentence saying this plan added one check line to `tools/verify`, re-deferred the row, and that `tools/removal-check` builds a database of its own and so does not share the checkout's. Append to row `D70` one sentence with this plan's numbering: what the author read on 2026-11-24, what M4 read, and the number taken. Add a new row, numbered by the rule in Interfaces, for anything this plan learned and left: at the least, that the tool judges pytest tests only and that a first pass "against the tests as first committed" is still made by checking that commit out, with its trigger; and any row a milestone's Surprises call for. There is no operator step after the merge: nothing is deployed, and no production command is involved.

## Concrete Steps

Every command is run from the worktree root, `.claude/worktrees/removal-check-is-a-committed-tool` under the repository, with that worktree's own `venv/`. Run `./tools/verify` under a command timeout of at least 600 seconds.

At the start and end of every milestone:

    ./tools/verify

Expected last line at the start of M1 (observed at authoring: `verify: all 6 checks passed in 358s.`), and from the end of M1 onward a line of the form

    verify: removal-check-fixtures ... ok (Ns)
    verify: all 7 checks passed in Ns.

The self-test alone, from M1 onward (expected, not yet observed: one `PASSED` line per case and a pytest summary with no failure):

    tools/fixtures/removal-check/run

The tool on a file (expected from M1 onward; the lines are specified in Interfaces; `<scratch>` is the session scratchpad, not `/tmp`):

    git status --porcelain > <scratch>/before.txt
    tools/removal-check tests/removals/removal-check-is-a-committed-tool/m1.json; echo "exit=$?"
    git status --porcelain | cmp - <scratch>/before.txt && echo "tree unchanged"

M3's run on the real tree, twice:

    tools/removal-check tests/removals/removal-check-is-a-committed-tool/real-tree.json > <scratch>/a.txt; echo "exit=$?"
    tools/removal-check tests/removals/removal-check-is-a-committed-tool/real-tree.json > <scratch>/b.txt; echo "exit=$?"
    cmp <scratch>/a.txt <scratch>/b.txt && echo identical
    cat <scratch>/a.txt

M4's checks:

    grep -c '^| D131 ' docs/DEBT.md
    grep -c 'D131' docs/DEBT.md
    grep -n 'scratch script or pytest plugin' skills/plan-execute/SKILL.md
    grep -n 'removal-check' AGENTS.md skills/plan-execute/SKILL.md docs/specs/operations.md docs/specs/index.md docs/MATURITY.md docs/capabilities/index.md
    wc -l AGENTS.md

None of these command lines could be run to a result at authoring, because the tool does not exist; what was run in their place is in Surprises & Discoveries (verify to its end, the audit hook, the copy, `tools/test-db` from a copy, the four real removals by hand). The greps were run on today's tree: the first printed `1`, the second `2`, the third printed line 94, and `wc -l AGENTS.md` printed `51`.

## Validation and Acceptance

A milestone is accepted when every check below it was run in this worktree and printed what is stated. Counts of self-test cases are not stated as numbers, because a parametrized case collects one test per parameter; each milestone's check is that pytest reports no failure and that each named case appears with `PASSED`.

### M1

1. `tools/fixtures/removal-check/run` exits 0, prints a `PASSED` line for each of these cases, and no `FAILED` or `ERROR` line. Each case builds a small git repository in a temporary directory (a package of two or three functions, a test file, one commit, git's global configuration switched off as `tools/fixtures/judge/run` does), writes a removals file, runs `tools/removal-check` on it with that repository as the current directory, and asserts the exit status and the lines named.
   `pinned_rule`: one removal a test pins; exit 0; a line beginning `removal-check: 001 failed:`; the last line ends `As the file expects.`
   `unpinned_rule`: one removal of a rule no test holds (the fixture's function has a clause its tests never exercise); exit 1; a line beginning `removal-check: 001 survived:` and containing `UNPINNED`; the last line contains `NOT as the file expects: 001`. This is the case that proves the tool fails on a real unpinned rule.
   `accepted_survivor`: the same removal with a `survives` reason; exit 0; the line contains `accepted:` and the reason.
   `stale_expectation`: a pinned removal carrying `survives`; exit 1; the line begins `removal-check: 001 failed:` and contains `UNEXPECTED`.
   `each_removal_alone`: two removals in one file, each pinned by a different test; each `failed` line reports `1 of` and names its own test as the first failing, which it could not if both alterations were applied at once.
   `text_not_found`, `text_not_unique`, `no_change`, `no_such_file`, `does_not_compile`: each exit 2, each a line beginning `removal-check: 001 refused <that word>:`, each a last line beginning `removal-check: refused:` and containing `no test was run`, and no line containing `baseline`.
   `malformed_file` (parametrized: not JSON; no `removals`; an unknown key; a `file` that is absolute; a `file` containing `..`; two removals with one label; a `tests` entry beginning with `-`): each exit 2 with a line beginning `removal-check: refused file:`.
   `baseline_fails`: a fixture whose test fails with nothing removed; exit 2; a line beginning `removal-check: refused baseline 1:`; no line beginning `removal-check: 001`.
   `collection_error`: a removal that leaves the module compilable but unimportable (it takes out a name the module uses when imported); exit 2; a line beginning `removal-check: 001 refused test-run-error:`; the last line contains `REFUSED`.
   `no_tests_collected`: a `tests` entry naming a file with no test; exit 2; a line beginning `removal-check: refused baseline 1:`.
   `internal_error`: with `REMOVAL_CHECK_SELFTEST_FAULT=1` in the environment, exit 70, a last line beginning `removal-check: internal error:` and containing `no verdict was reached`, and no line beginning `removal-check: 001 survived`.
   `working_tree_untouched`: before and after the runs of `pinned_rule` and `unpinned_rule`, `git status --porcelain` prints the same, the SHA-256 of every file in the fixture repository is the same, and the repository holds no `__pycache__` and no `.pytest_cache` directory that was not there before.
   `same_output_twice`: two runs of one file print byte-identical standard output.
   `nested_environment`: the tool run with `PYTHONPATH`, `PYTHONPYCACHEPREFIX` and `REMOVAL_CHECK_PROBE_LOG` set to values that would mislead a child (a `PYTHONPATH` naming a directory that holds an unaltered copy of the fixture package) still reports the pinned removal `failed`.
2. `./tools/verify` exits 0, prints `verify: removal-check-fixtures ... ok` as its seventh summary line, and ends `verify: all 7 checks passed`. The tiers print `3954 passed, 5 skipped, 4 xfailed`, `1182 passed` and `147 passed`, as observed on 2026-11-24 after the branch was moved onto `59a487b` (the Decision Log's last entry; authoring read `1178 passed` at `0fadc41`), since this plan adds no test under `tests/` or `transcriber/tests/`.
3. `git log` shows the self-test file committed before `tools/removal_check.py`, and the plan records what `tools/fixtures/removal-check/run` printed at that commit (every case failing).
4. `tools/removal-check tests/removals/removal-check-is-a-committed-tool/m1.json`, run from a clean tree, exits 0; its first line contains `tree clean`; `git status --porcelain` prints nothing before and after. The plan records the first line, the last line, how many removals were tried, how many failed a case, each accepted survivor with its reason, and which assertions were added after the commit that holds the cases failing.
5. `grep -c 'removal-check' docs/capabilities/index.md` prints `1` and that row's status is `specced`.

### M2

1. `tools/fixtures/removal-check/run` exits 0 with a `PASSED` line for every M1 case and for each of these.
   `not_read`: a removal in a file the named tests never import; exit 2; a line beginning `removal-check: refused baseline 1 not-read:` naming the file; no line beginning `removal-check: 001`.
   `conftest_imports_first`: the fixture's `conftest.py` imports a function from the package at the top of the module, and the removal is inside that function; the line begins `removal-check: 001 failed:`.
   `stale_bytecode`: the fixture repository holds, in an ignored `__pycache__` beside the source, a bytecode file compiled from the original source with `py_compile.compile(..., invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)`, which Python loads without looking at the source. The case first shows the hazard: with the removal applied by hand to a second copy of the fixture that keeps that bytecode file, `python -m pytest` there passes (run with `PYTHONPYCACHEPREFIX` taken out of its environment, since a tool run that is checking this case sets it). Then the tool on the fixture reports `removal-check: 001 failed:`.
   `captured_streams`: the fixture's tests use `capsys` and `capfd`, and one replaces `sys.stdout` and `sys.stderr` with closed in-memory streams for its duration; the pinned removal is still `failed` and an unpinned one is still `survived`, not `not-read`.
   `file_that_is_not_python`: the fixture's code reads a text template and a CSS file from disk, and one removal is in each; both lines begin with the number and `failed:`.
   `script_in_child_process`: the fixture's test runs a script with `subprocess.run([sys.executable, "scripts/report.py"])`, and the removal is in the script; `failed`, not `not-read`.
   `test_rewrites_the_file`: a fixture test overwrites the altered file; exit 2; a line beginning `removal-check: 001 refused altered-file-changed:`.
2. `./tools/verify` exits 0 and ends `verify: all 7 checks passed`, the tiers as in M1.
3. `tools/removal-check tests/removals/removal-check-is-a-committed-tool/m2.json`, from a clean tree, exits 0 with `tree clean` on its first line, recorded as in M1; and `m1.json` is run again with its result recorded beside M1's.

### M3

1. `tools/fixtures/removal-check/run` exits 0 with a `PASSED` line for every earlier case and for each of these.
   `timed_out`: `timeout_seconds` is 3 and the removal takes the step out of a loop so the test never ends; exit 1; a line beginning `removal-check: 001 timed-out:`; a second, pinned removal in the same file is still reported `002 failed:`; the last line is the summary and contains `1 timed out`; the tool returns within 30 seconds; and no process of the fixture's test is alive afterwards.
   `baseline_times_out`: a fixture test that sleeps past the limit with nothing removed; exit 2; `removal-check: refused baseline 1:`.
   `interrupted`: the fixture's test sleeps 60 seconds; the case starts the tool, waits for the line on standard error that says the first removal is running, sends SIGINT; exit 130; the last line of standard output begins `removal-check: interrupted after 0 of`; the directory given as `TMPDIR` is empty afterwards; `git status --porcelain` is unchanged. The same with SIGTERM.
   `database_per_run`: the fixture repository holds an executable stub `tools/test-db` that appends `build <its own directory>` or `drop <its own directory>` to the file named by `FIXTURE_DB_LOG` and prints `postgresql://fixture/docket_test_stub`, and a fixture test asserts that `DATABASE_URL` is that URL. With `DATABASE_URL=postgresql://fixture/base` exported and two removals, the log holds three `build` lines and three `drop` lines (the baseline and two removals), alternating, none naming the fixture repository's own directory.
   `database_build_fails`: the stub exits 1; exit 2; a line beginning `removal-check: refused database:`.
   `database_dropped_on_interrupt`: the `interrupted` case with the stub; the log ends with a `drop` line.
2. `./tools/verify` exits 0 and ends `verify: all 7 checks passed`, the tiers as in M1. The plan records the seconds on the `removal-check-fixtures` line. The design aim is under 60 seconds on the development machine; a longer time is not a failure of this milestone, and is written as a Surprises entry and into M4's sentence on row `D93`.
3. The two runs of `real-tree.json` each print `exit=0`, `cmp` prints nothing and `identical` follows, and the output is these nine lines (the header, three baselines, four verdicts and the summary), where `<sha>` is the first twelve characters of `git rev-parse HEAD` and `<hash>` the first twelve of the file's SHA-256 (the line formats are Interfaces'; the counts and test names were observed by hand at authoring, at `0fadc41`):

        removal-check: commit <sha> tree clean | removals tests/removals/removal-check-is-a-committed-tool/real-tree.json sha256 <hash> | 4 removals | 3 test sets | timeout 300s
        removal-check: baseline 1 ok: 9 passed (tests/services/test_errors_queue.py)
        removal-check: baseline 2 ok: 14 passed (tests/services/test_query_ai_summaries.py)
        removal-check: baseline 3 ok: 42 passed (tests/web/test_partials_visual_refactor.py)
        removal-check: 001 failed: retry: attempts reset [src/docket/services/errors_queue.py] 1 of 9 tests, first tests/services/test_errors_queue.py::test_retry_item_returns_the_prior_status_and_resets_the_five_columns
        removal-check: 002 failed: escalate: who escalated [src/docket/services/errors_queue.py] 2 of 9 tests, first tests/services/test_errors_queue.py::test_escalate_item_keeps_the_keys_already_there_and_adds_the_two
        removal-check: 003 survived: stage costs: ORDER BY stage [src/docket/services/query.py] 14 tests passed; accepted: the planner groups by sorting on stage, so the rows come in stage order without it (plan admin-routes-call-services, M3)
        removal-check: 004 failed: num stat: the sub line [src/docket/web/templates/partials/num_stat.html] 1 of 42 tests, first tests/web/test_partials_visual_refactor.py::test_num_stat_renders_sub_when_provided
        removal-check: 4 tried: 3 failed a test, 1 survived (1 accepted), 0 timed out, 0 refused. As the file expects.

   If a count or a test name differs because the suite changed since `0fadc41`, the session records the difference with the commit that caused it; a different verdict word on any of the four is a failure of this clause.
4. `git status --porcelain` prints nothing before and after those runs, and after them `psql` lists no database named `docket_test_*` other than any the session itself holds (the command is in Idempotence and Recovery).
5. `m3.json` run from a clean tree exits 0, recorded as in M1, and `m1.json` and `m2.json` are run again with their results recorded.

### M4

1. The card's failing case for the self-test, performed and reverted: in `tools/fixtures/removal-check/test_removal_check_cases.py`, in the case `unpinned_rule`, change the expected exit status from `1` to `0`, and run `./tools/verify`. Observe a `FAILED` line naming that case, `verify: removal-check-fixtures ... FAILED`, and a nonzero exit. Revert, and observe `tools/fixtures/removal-check/run` pass again. The plan records the change, the command and the failure lines.
2. The card's failing case for the tool, performed in the session scratchpad on a copy of `real-tree.json` with the `survives` key of its third removal taken out, placed for the run at `tests/removals/removal-check-is-a-committed-tool/unpinned-demo.json` and deleted afterwards without being committed: the tool exits 1, prints `removal-check: 003 survived:` with `UNPINNED` and the remediation text, and its last line contains `NOT as the file expects: 003`. The plan records the lines.
3. `docs/capabilities/index.md` lists `removal-check` as `built` with the enforcement text; `grep -c '^| D131 ' docs/DEBT.md` prints `0`; `grep -c 'D131' docs/DEBT.md` prints `1`; `grep -n 'scratch script or pytest plugin' skills/plan-execute/SKILL.md` prints nothing; the `grep -n 'removal-check'` line of Concrete Steps prints at least one line from each of the six files; `wc -l AGENTS.md` prints a number under 100.
4. `ls docs/decisions` shows one new record whose number is the lowest above every number on the refs the session has, and the plan says which refs it read and that the open pull requests were read by the author on 2026-11-24 (`[]`) and are read again by the retro.
5. `./tools/verify` exits 0 and ends `verify: all 7 checks passed`.

The operator has no step in this plan. Nothing here is visible in a browser and nothing is deployed.

## Idempotence and Recovery

Every step can be repeated. The tool writes only inside a directory it creates with `tempfile.mkdtemp` and deletes on every exit path it controls; it never writes the working tree, so a run that dies cannot leave an altered file in the checkout. Two things can outlive a run that is killed with SIGKILL, which no program can catch: the temporary directory (named `removal-check-*` under the system's temporary directory; delete it), and one throwaway database named from that directory's path. To list such databases, with the server's URL as `docket.config` resolves it:

    psql "$(venv/bin/python -c 'from docket.config import DATABASE_URL as u; print(u.rsplit("/", 1)[0] + "/postgres")')" -Atc "select datname from pg_database where datname like 'docket_test_%'"

This worktree's own database, the one `./tools/verify` builds and drops, is `docket_test_edf71460`; any other name left after no run is in progress may be dropped with `DROP DATABASE "<name>"` on that connection. Never drop a database not named `docket_test_*`.

A removals file is a record of the commit it was committed at. When the code it names changes later, its texts stop matching and the tool refuses with `text-not-found`; that is the designed behaviour, and the file is not updated to follow the code.

If a milestone's self-test cases will not all fit in one session, split the milestone in place in Progress as `plans/PLANS.md` requires, log the split, commit, and stop; the cases already passing stay wired into verify.

Never use `git stash` (its stack is shared by every worktree on the machine). To see a before state, use a temporary commit or a patch file in the session scratchpad.

## Artifacts and Notes

### The card, `docs/capabilities/removal-check.md` (M1 commits this text)

    # removal-check

    ## Invariant

    `tools/removal-check <removals-file>` reports, for each removal in the
    file, exactly one line, and the line is a verdict only when the tool
    observed it: `failed` when at least one named test failed in a fresh
    process that read the altered file, `survived` when every named test
    passed in such a process, `timed-out` when the tests did not end within
    the file's time limit. Everything else is a refusal with exit status 2
    and is never counted as `survived` or `failed`: text to find that occurs
    zero times or more than once in its file; a replacement that changes
    nothing; a file that does not exist; a Python file that no longer
    compiles; tests that do not pass with nothing removed; a test run that
    ends in an error of collection or of pytest itself; an altered file that
    no test process opened, or that a test rewrote; a database that could
    not be built. An error of the tool's own is exit status 70 and no
    verdict. The working tree is never written: `git status --porcelain`
    prints the same before and after any run, an interrupted one included.
    Standard output holds no duration and no temporary path, so the same
    file at the same commit prints the same lines.

    `skills/plan-execute/SKILL.md` owns when a session makes the check and
    what it does with a survivor. This card owns only what the tool may
    report. Whether a `survives` reason in a removals file is a good reason
    is a judgement and out of scope.

    ## Enforcement point

    Two places. The tool's self-test, `tools/fixtures/removal-check/run`,
    runs as one check inside `./tools/verify`, the cheap verification
    command named in `AGENTS.md`; a wrong verdict or a missing refusal on any
    of its cases fails `./tools/verify`. The tool itself is run by a
    milestone session, as `skills/plan-execute/SKILL.md` says, on a removals
    file the session commits under `tests/removals/<plan-slug>/`. Exit 0
    means every removal's verdict is the one the file expects; exit 1 means
    at least one is not (a survivor with no `survives` reason, a time-out, a
    failure where the file says the removal survives); exit 2 means the run
    is refused and its figures are not a result. Nothing blocks a merge on
    the tool's own exit status.

    ## Acceptance

    Passing case: from the repository root, `tools/fixtures/removal-check/run`
    prints one `PASSED` line per case and no `FAILED` line, and exits 0;
    `./tools/verify` includes a `verify: removal-check-fixtures ... ok`
    line; and `tools/removal-check` on a committed removals file whose
    removals are all pinned or carry a `survives` reason prints one line per
    removal, ends `As the file expects.`, and exits 0.

    Failing case, for the self-test: in
    `tools/fixtures/removal-check/test_removal_check_cases.py`, in the case
    `unpinned_rule`, change the expected exit status from `1` to `0` and
    run `./tools/verify`. Observe a `FAILED` line naming the case, `verify:
    removal-check-fixtures ... FAILED`, and a nonzero exit. Revert the
    change.

    Failing case, for the tool: take the `survives` key out of one removal
    of a committed removals file whose removal survives, and run the tool on
    the result. Observe exit 1, the `survived` line below with `UNPINNED`,
    and a last line naming the removal's number. Both halves must be
    demonstrated before the card is `built`; the first shows the self-test
    can fail, the second shows the tool can.

    ## Remediation message

    Each line names the removal by number and label and the file it alters,
    and says what to do next.

        removal-check: 003 survived: stage costs: ORDER BY stage [src/docket/services/query.py] 14 tests passed; UNPINNED: add an assertion that fails without this rule, or give the removal a "survives" reason.
        removal-check: 004 failed: the guard [src/pkg/rules.py] 2 of 9 tests, first tests/test_rules.py::test_guard; UNEXPECTED: the file says this removal survives; take the "survives" key out.
        removal-check: 005 timed-out: the page limit [src/pkg/pager.py] the tests did not end within 300 s; write the removal so a test fails instead of waiting, or raise "timeout_seconds".
        removal-check: 4 tried: 2 failed a test, 2 survived (1 accepted), 0 timed out, 0 refused. NOT as the file expects: 003.

    A refusal names its kind after the word `refused`:

        removal-check: 002 refused text-not-found: the active filter [src/pkg/rules.py] the text to find occurs 0 times; copy it from the file exactly, whitespace included.
        removal-check: 002 refused text-not-unique: the active filter [src/pkg/rules.py] the text to find occurs 3 times; lengthen it until it occurs once.
        removal-check: 002 refused no-change: ... the replacement leaves the file as it is; change the replacement.
        removal-check: 002 refused no-such-file: ... the file is not in the tree; give its path from the repository root.
        removal-check: 002 refused does-not-compile: ... line 41: invalid syntax; write the replacement so the file still compiles.
        removal-check: 002 refused test-run-error: ... pytest exited 2 (an error collecting or running the tests, not a failing test); write the removal so the code still imports.
        removal-check: 002 refused not-read: ... no test process opened the altered file; name tests that exercise it.
        removal-check: 002 refused altered-file-changed: ... a test rewrote the altered file; run tests that do not write it.
        removal-check: refused file: tests/removals/x/m1.json: removal 2 has no "find" key.
        removal-check: refused baseline 1: pytest exited 1 with nothing removed (2 of 9 tests failed, first tests/test_rules.py::test_guard); make the tests pass before removing anything.
        removal-check: refused baseline 1 not-read: [src/pkg/other.py] is opened by no test of tests/test_rules.py; name tests that exercise it.
        removal-check: refused database: tools/test-db exited 1; run it by hand to see why.
        removal-check: refused: 2 of 9 removals are defective (002, 005); no test was run.
        removal-check: 9 tried: 7 failed a test, 1 survived (1 accepted), 0 timed out, 1 refused. REFUSED: 006 gave no verdict; the figures above are not a result.

    An error of the tool's own, and an interrupted run:

        removal-check: internal error: RuntimeError: ...; no verdict was reached.
        removal-check: interrupted after 3 of 9 removals; no summary.

    The self-test reports a wrong verdict as pytest does, by case name.

### The index rows, `docs/capabilities/index.md`

M1 adds, as the last row of the register:

    | `removal-check` | specced | — |

M4 changes it to:

    | `removal-check` | built | `./tools/verify` (the fixture self-test, seventh check); a milestone session (the tool itself, on a removals file under `tests/removals/`, as `skills/plan-execute/SKILL.md` says) |

### The demonstration file, `tests/removals/removal-check-is-a-committed-tool/real-tree.json` (M3 commits this content)

    {
      "tests": ["tests/services/test_errors_queue.py"],
      "removals": [
        {
          "label": "retry: attempts reset",
          "file": "src/docket/services/errors_queue.py",
          "find": "                       processing_attempts = 0,\n"
        },
        {
          "label": "escalate: who escalated",
          "file": "src/docket/services/errors_queue.py",
          "find": "            merged[\"admin_escalated_by\"] = actor\n"
        },
        {
          "label": "stage costs: ORDER BY stage",
          "file": "src/docket/services/query.py",
          "find": "GROUP BY stage ORDER BY stage",
          "replace": "GROUP BY stage",
          "tests": ["tests/services/test_query_ai_summaries.py"],
          "survives": "the planner groups by sorting on stage, so the rows come in stage order without it (plan admin-routes-call-services, M3)"
        },
        {
          "label": "num stat: the sub line",
          "file": "src/docket/web/templates/partials/num_stat.html",
          "find": "    <div class=\"num-stat-sub t-meta\">{{ sub }}</div>\n",
          "tests": ["tests/web/test_partials_visual_refactor.py"]
        }
      ]
    }

The first `find` begins with 23 spaces and the second with 12; the fourth begins with 4. The third is the survivor decision `0137`'s plan named among its eleven; here it is reproducible.

### The skill's paragraph, `skills/plan-execute/SKILL.md` (M4; replaces lines 91 to 105, wrapped at the file's width; `NNNN` is the decision number M4 took)

    New tests that pass on the first run of the code have not yet shown that
    they test it. Before recording them as acceptance, take each rule the
    milestone states out of the code, one rule at a time, with
    `tools/removal-check` (`docs/capabilities/removal-check.md` is its
    contract): write the removals (the file, the exact text, what replaces
    it) and the tests to run in a JSON file under
    `tests/removals/<plan-slug>/`, commit it, and run the tool on it. Do not
    write a script or a pytest plugin of your own for this; eleven plans
    did, in their scratchpads, and the plugins misread often enough that
    decision `NNNN` retired them. A removal the tool reports `survived` gets
    an assertion inside a test the plan names, or a `survives` reason in the
    file and a Surprises entry saying why nothing can tell the clause from
    its absence. A `refused` line is a fault of the removal or of the tests
    named, never a result: mend it and run again. Record in the plan the
    command, the tool's first line (the commit, `tree clean`, the file's
    hash) and its last line, from a run on a clean tree, and which
    assertions were added after the commit that holds the tests failing.
    One plan's seven code milestones each made this check, and it found two
    of eight rules of a candidate query unpinned, a rule whose fixture gave
    the rule and its fallback the same value, and four clauses of a
    correction pass that the test committed as failing left free, none of
    which the failing-first commit could show.

### The lines of `AGENTS.md` (M4)

In the Map, the `tools/` line gains, before `hooks/pre-commit`: `removal-check` (takes each rule in a removals file out of a copy of the tree, one at a time, and says which removals no named test fails on; `removal_check.py` is its code), `fixtures/removal-check/run` (its self-test). A new Map line after `content/coming-up/`:

    - `tests/removals/`: the removals files milestone sessions commit, one directory per plan slug; each is the reproducible record of a removal check at the commit that added it.

In Commands, the Verify line's list of checks gains, after "then, sixth, the active-plan check (`tools/check-plans`)": ", then, seventh, the removal check's self-test (`tools/fixtures/removal-check/run`)". Its statement of the time and budget is left as it is (`D93`). A new Commands line after "Milestone judge":

    - Removal check: `tools/removal-check tests/removals/<plan-slug>/<file>.json` applies each removal alone to a temporary copy, runs the file's tests on a private throwaway database, and never writes the working tree; exit 0 as the file expects, 1 a survivor or time-out, 2 refused; the contract is `docs/capabilities/removal-check.md`.

## Interfaces and Dependencies

No new dependency. The tool uses the Python 3.10 standard library only (`json`, `subprocess`, `tempfile`, `shutil`, `hashlib`, `signal`, `xml.etree.ElementTree`, `os`, `sys`), `git` and the venv's `pytest`.

### Files that exist at the end

`tools/removal-check`, executable, a POSIX shell launcher of a few lines: it finds the checkout that holds it (`dirname "$0"`/..), refuses with one line on standard error and exit 2 when `venv/bin/python` there is missing (`removal-check: no venv/bin/python in <checkout>; each worktree needs its own venv (docs/specs/operations.md)`), and otherwise runs `exec <checkout>/venv/bin/python -B <checkout>/tools/removal_check.py "$@"`. The venv's interpreter, because the system `python3` on the development machine is 3.15 and the tool must behave as it does in continuous integration; `-B` so that running the tool writes no `__pycache__` beside it.

`tools/removal_check.py`, the program. One argument, the removals file; `-h` prints usage; anything else is exit 2 with usage on standard error.

`tools/fixtures/removal-check/test_removal_check_cases.py`, the cases, and `tools/fixtures/removal-check/run`, executable:

    #!/bin/sh
    # tools/fixtures/removal-check/run: the removal check's self-test.
    cd "$(dirname "$0")/../../.." && exec venv/bin/python -B -m pytest tools/fixtures/removal-check -v -p no:cacheprovider

The cases find the tool as the `tools/removal-check` of the checkout that holds the test file (`Path(__file__).resolve().parents[2] / "removal-check"`), so that when the tool checks itself the copy's tool is the one run. Each case sets `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1` and fixed author and committer names for its fixture repository, and gives the tool a `TMPDIR` inside pytest's `tmp_path`. A case's function is named `test_<case>` with the case names of Validation and Acceptance.

`docs/capabilities/removal-check.md`; and under `tests/removals/removal-check-is-a-committed-tool/`: `m1.json`, `m2.json`, `m3.json`, `real-tree.json`.

### The removals file

A JSON object. Unknown keys, at either level, are a defect of the file.

Top level: `tests`, required, a non-empty list of strings, each a path or pytest node id relative to the repository root, none beginning with `-`; `removals`, required, a non-empty list; `timeout_seconds`, optional, a positive integer, default 300, the limit for each pytest process.

Each removal: `label`, required, a non-empty string, unique in the file, on one line; `file`, required, a path relative to the repository root with `/` separators, not absolute, with no `..` part, naming a regular file that is in the copy; `find`, required, a non-empty string; `replace`, optional, a string, default the empty string; `tests`, optional, a non-empty list that takes the place of the top-level `tests` for this removal; `survives`, optional, a non-empty string on one line.

A test set is one distinct list of tests. Sets are numbered from 1 in the order they first appear among the removals.

### What a run does, in order

1. Find the root: `git rev-parse --show-toplevel` from the current directory. The removals file's path is printed relative to the root. Read `git rev-parse HEAD` (the word `none` when there is no commit) and `git status --porcelain` (`tree clean` when it prints nothing, else `tree dirty (N paths)`).
2. Read and check the file's shape. A defect is `removal-check: refused file: <path>: <what>` and exit 2.
3. Check every removal against the working tree's file, read as UTF-8 with newlines untranslated (`newline=""`): the file exists and is listed by `git ls-files -co --exclude-standard`; `find` occurs exactly once, counted with `str.count`; the altered text differs from the original; and when the path ends `.py` or the file's first line begins `#!` and contains `python`, the altered text compiles with `compile(text, path, "exec")`. Print one `refused` line for each defective removal, all of them, then `removal-check: refused: K of N removals are defective (numbers); no test was run.` and exit 2. No test runs and no copy is made while any removal is defective.
4. Print the header line.
5. Make the temporary area with `tempfile.mkdtemp(prefix="removal-check-")`: in it, `root/` holding every path `git ls-files -co --exclude-standard -z` lists, a symbolic link copied as a link, a file with `shutil.copy2`; a symbolic link `root/venv` to the root's `venv` when the root has one; and, from M2, `probe/sitecustomize.py`.
6. For each test set, run the baseline; for each removal, in file order, write the altered text to the copy, run its test set, check and restore the copy, print the removal's line. Standard output is flushed after every line. Progress goes to standard error only: a line beginning `removal-check: running baseline <set>` or `removal-check: running <NNN>` when each run starts, and how long it took when it ends.
7. Print the summary line, delete the temporary area, exit.

### A test run

The command is `[sys.executable, "-m", "pytest", *tests, "-q", "-rfE", "-p", "no:cacheprovider", "--junitxml", <a file in the temporary area>]`, with the copy's `root/` as the current directory, standard input from `/dev/null`, standard output and error captured to files in the temporary area, in a new process group (`start_new_session=True`).

Its environment is the tool's own, with these changes, which hold however the tool was started (so a tool run inside a tool run cannot inherit the outer run's settings): `PYTHONPATH` is replaced by the probe directory (from M2), then `root/src` when the copy has a `src` directory, and nothing else; `PYTHONPYCACHEPREFIX` is a new, empty directory for this run alone; `PYTHONDONTWRITEBYTECODE` is removed; every variable whose name begins `REMOVAL_CHECK_` is removed and the probe's two are set (from M2); `DATABASE_URL` is this run's database (from M3, when the copy has `tools/test-db`).

The result is read from pytest's exit status and the JUnit file: 0 with every test passed is a pass; 1 with at least one failure or error in the file is a failure: the counts come from the file's `testsuite` attributes (`tests`, `failures`, `errors`, `skipped`; "k of n tests" is failures plus errors, of tests less skipped), and the first failing test's id is read from pytest's captured output, the first line after `short test summary info` that begins `FAILED ` or `ERROR `, cut at the first ` - ` (`?` when there is no such line); any other status (2, 3, 4, 5), a missing or unreadable JUnit file, or a status of 1 with no failing test in the file is `test-run-error`. Skipped tests are not counted as passed or failed; the baseline line says `N passed`.

A baseline that is not a pass is `removal-check: refused baseline <set>: ...` and exit 2 before any removal runs.

### The probe (M2)

`sitecustomize.py` reads `REMOVAL_CHECK_PROBE_LOG` (a file to append to) and `REMOVAL_CHECK_PROBE_TARGETS` (a file listing absolute real paths, one per line). When both are set it installs `sys.addaudithook` with a hook that, for the events `open` and `cpython.run_file` whose first argument is a string, resolves the path against the current directory with `os.path.realpath`, and when it is one of the targets appends that path and a newline to the log with `os.open(..., O_WRONLY | O_APPEND | O_CREAT)`, `os.write`, `os.close`. It never writes to `sys.stdout` or `sys.stderr`, never raises (every failure inside the hook is swallowed), and does nothing when either variable is unset. The tool reads the log after the run: a target with no line was opened by no process.

### The database (M3)

When `root/tools/test-db` in the copy is an executable file, the tool first resolves the server once: the value of `DATABASE_URL` in its own environment when set, otherwise the output of `<root>/venv/bin/python -c "from docket.config import DATABASE_URL; print(DATABASE_URL)"` run in the checkout root (the same line `tools/test-db` uses; it is run in the checkout because a copy under the temporary directory has no `.env` above it). If neither gives a URL the run is `removal-check: refused database: ...` and exit 2; the tool never lets `tools/test-db` fall back to its built-in URL. Before each test run it runs the copy's `tools/test-db` with that URL as `DATABASE_URL`, standard input from `/dev/null`, in a new session (so `psql` has no terminal to ask for a password on), with a limit of 120 seconds; the URL it prints is the run's `DATABASE_URL`. After the run it runs the copy's `tools/test-db --drop` the same way. A build that exits nonzero, prints no URL or passes the limit is `refused database` and exit 2. When the copy has no such script, `DATABASE_URL` is passed through unchanged and nothing is built.

### The lines

Every line on standard output begins `removal-check: `. The header:

    removal-check: commit <12 hex or none> <tree clean|tree dirty (N paths)> | removals <path> sha256 <12 hex> | <N> removals | <S> test sets | timeout <T>s

One line per test set, `removal-check: baseline <set> ok: <N> passed (<the tests, space-separated>)`. One line per removal, `removal-check: <NNN> <verdict>: <label> [<file>] <detail>`, where `<NNN>` is the removal's position from 001 and the verdict and detail are as the card's Remediation message shows: `failed` with `<k> of <n> tests, first <id>`; `survived` with `<n> tests passed; accepted: <reason>` or `<n> tests passed; UNPINNED: ...`; `timed-out`; or `refused <kind>` in place of the verdict. The summary:

    removal-check: <N> tried: <a> failed a test, <b> survived (<c> accepted), <d> timed out, <e> refused. <As the file expects.|NOT as the file expects: <numbers>.|REFUSED: <numbers> gave no verdict; the figures above are not a result.>

Exit status: 0 when every removal is `failed` without a `survives` key or `survived` with one; 1 when there is no refusal and at least one removal is otherwise (survived with no reason, failed where the file says survives, timed out); 2 for any refusal, the run-time ones (`test-run-error`, `not-read`, `altered-file-changed`) included, in which case the run still goes through every removal and prints the summary with `REFUSED`; 70 for an uncaught error of the tool, which a top-level handler prints as the `internal error` line after deleting the temporary area; 130 when interrupted.

`REMOVAL_CHECK_SELFTEST_FAULT`, when set to a number in the tool's own environment, makes the tool raise `RuntimeError` just before it would print that removal's line. It exists for the `internal_error` case alone, is read once at start, and is not passed to children.

### Numbering rule for M4

A decision number and a debt id are taken at the moment of use: the lowest number above every one spent on `origin/main` and on any other ref the session has, read with `git branch -r` and `ls docs/decisions`, `grep -o '^| D[0-9]* ' docs/DEBT.md`. A milestone session is told that nothing outside the repository is available to it, so it reads the refs as last fetched and says so; the open pull requests were read by the author on 2026-11-24 (none open, `0137` and `D215` the highest on `origin/main`) and are read again by the retro (`D70`).

---

Revision note (2026-11-24, authoring, revised the same day). The plan is as first written except for one revision made before any milestone ran: the branch was moved onto `59a487b` and the expected integration total became 1182 (the Decision Log's last entry). What it deliberately leaves out, by the scope brief and by the author's choices: decision `0137` is not rewritten and the 253 removals of plan `admin-routes-call-services` are not run again (the scratchpad plugins are gone; one of its eleven survivors is reproduced in `real-tree.json`). No file under `plans/completed/` is edited. Neither `cycle-run` nor `tools/judge-milestone` requires or checks a removal-check record, and `.claude/workflows/cycle-run.js` is not edited, so the card ends `built`, not `enforced`. Verify gains only the fixture self-test; the removal check is not run over the existing suite as a standing check. Removals are not generated: the session still chooses the rules. `tools/test-db` is not edited, and `D82` and `D201` are not mended beyond the tool using a database of its own; `D93`'s budget is not settled; each is re-deferred by name. `D121`, `D212` to `D215` and the other rows the last plan left are untouched. The skill change is not sent upstream to the factory-loop blueprint. No open issue concerns the removal check. The author also left out three things the tool could have had: a mode that judges by a command other than pytest, an option to overlay the test files of an earlier commit (a first pass against the tests as first committed is made by checking those files out), and running removals in parallel (each run has its own database, so it is possible, but the output order and the time limit would need rules of their own); M4 records the first two as a debt row.
