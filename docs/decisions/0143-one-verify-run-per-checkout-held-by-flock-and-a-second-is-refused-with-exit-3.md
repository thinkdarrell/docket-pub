# 0143 — One `./tools/verify` runs per checkout: the run holds venv/verify.lock with flock, and a second is refused with exit 3 having built and dropped nothing

## Decision

Before it builds a database, `tools/verify` takes the lock `venv/verify.lock` with `flock -n` on a descriptor that everything it starts inherits. A second run in the same checkout while the lock is held prints one line naming the holder's process id and the lock, and exits 3 before the exit trap that drops the databases is set. The file is left in place and holds the last holder's pid only so the refusal can name it; no run judges a lock stale, takes one over, or removes one. A test run that must happen beside a verify in the same checkout uses a database of its own, `tools/test-db --suffix <s>`.

## Rationale

`tools/test-db` names the database from the checkout's path (decision `0036`), which keeps two checkouts apart and makes two runs in one checkout share it: each dropped and rebuilt the database under the other and both failed for a reason neither printed, and `cycle-run`'s three closing reviewers work in one worktree at once (debt rows `D201` and `D82`, paid by this decision and deleted from `docs/DEBT.md` on 2026-12-02). With the worker databases of decision `0141` a run now owns nine databases, not one.

The plan as authored held the lock as a directory with a pid file, which a second run inspected and took over when the pid was gone or the file was missing. Between the first run's `mkdir` and its write of the pid, a second run sees exactly a missing file, removes the lock, and both run. `flock` takes the lock in one step, and the kernel releases it when the holder and its children are gone, so there is no stale lock to judge and no takeover rule to get wrong; a killed verify whose pytest is still running keeps the checkout held until that pytest ends, which is the case the lock exists for.

The lock sits under `venv/` because that directory is per checkout, ignored by git, and required for verify to run at all. `${TMPDIR:-/tmp}` was rejected: an agent session can be given a private `TMPDIR`, and two sessions must see the same lock. Exit 3 is distinct from 1 (a check failed) and 2 (the guard in `tests/conftest.py`, or a usage error), so a caller can tell "wait and run again" from a failure. A refused run exits before the trap is set because a run that was refused must never drop the holder's databases. Where `flock` is not on `PATH` verify says so and runs unlocked rather than refusing to run; that arm, and the skipped lock when `venv/` is missing, were not exercised when this was written.

## Date

2026-12-01, the plan author (Claude, for the operator) and the operator's session revising the plan after the principal engineer's review, in the Decision Log of plan `verify-inside-its-budget`; built in its M2 and graduated in its M4 on 2026-12-02.

## Status

accepted
