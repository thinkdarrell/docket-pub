# 0142 — `./tools/verify` has one budget, written on the Verify line of AGENTS.md Commands and nowhere else, which it prints its time against on every run and never fails on

## Decision

The budget of `./tools/verify` is the number on the Verify line of `AGENTS.md` Commands, written `budget <N> s`; today it is 240 seconds. `tools/verify` reads it from that line and prints, on the line directly before its last, its elapsed time against it in one of three forms (inside the budget, `OVER BUDGET`, no budget found). The line never changes the exit status. No other document, prompt, or script states the budget or how long the run takes: they point at that line.

## Rationale

The line used to say "about 150 seconds; budget 180 s" while the run took 367 seconds on the development machine and up to 590 in continuous integration, and the factory's prompts told agents to give the call a timeout of 300 seconds, shorter than the run. Nothing measured the drift, so it was found eleven plans late (debt row `D93`, which this decision settles and which was deleted from `docs/DEBT.md` on 2026-12-02). A figure that the command prints against itself on every run is seen on the day it starts to drift.

Failing the run when it is over budget is the obvious alternative and was rejected: the goal of the plan asked for the same meaning of pass and fail and no new check, and a run that fails on time is both; it would also make the required check on `main` (decision `0052`) red on a slow runner for a change that broke nothing. `docs/capabilities/fast-verify.md` says what follows an overrun: the budget or the command's contents change, by a decision, not by a number quietly raised.

One number, because it has to hold in both places the command runs. On the development machine the parallel run takes about 80 seconds. For the continuous-integration runner the estimate at authoring was 135 to 175 seconds if it has four cores, which was not read; 180 leaves no room over that and 240 does, and 240 is still under the 300 seconds an agent's command is given by default. The number lives in `AGENTS.md` because `docs/capabilities/fast-verify.md` and `docs/MATURITY.md` already name that line as its home, and verify reading it there is what keeps it to one owner. The pattern allows any spacing between `budget`, the number and `s`, and a unit test reads the real `AGENTS.md` with the same pattern (`BUDGET_PATTERN` in `tests/support/parallel.py`), so an edit that makes the number unreadable fails verify instead of turning the line into "no budget found" beside a passing run.

The factory's prompts give the verify call a timeout of 600000 milliseconds from the one constant `VERIFY_TIMEOUT_MS` in `.claude/workflows/cycle-run.js`, the longest one command may be given, and state no duration. The time on the continuous-integration runner had not been observed when this was written; the operator records the first reading in `docs/specs/operations.md` (`D224`).

## Date

2026-12-01, the plan author (Claude, for the operator) and the operator's session revising the plan after the principal engineer's review, in the Decision Log of plan `verify-inside-its-budget`; built in its M2 and M3 and graduated in its M4 on 2026-12-02.

## Status

accepted
