# 0144 — The budget of `./tools/verify` is 300 seconds, set from the first two parallel readings on the continuous-integration runner

## Decision

The number on the Verify line of `AGENTS.md` Commands is `budget 300 s`. It is one number for both places the command runs, and it is still printed against and never failed on (decision `0142`, which stands in every other respect).

## Rationale

Decision `0142` set 240 seconds on an estimate, 135 to 175 seconds for a runner of four cores, because the runner had not been read. The first two parallel runs on it, both of commit `3ca0ba1` on 2026-12-02 and both on 4 cores, took 236 seconds (run 46810144452, the push) and 267 seconds (run 46810159229, the pull request), and the second printed `verify: OVER BUDGET: 267s against the 240 s budget`. The estimate was wrong, not the command: nothing in the run had changed between the development machine's 80 seconds and the runner's figures but the cores, so the remedy `docs/capabilities/fast-verify.md` offers that fits is a change of budget, recorded here and not a number quietly raised.

Keeping 240 was rejected because a line that reads `OVER BUDGET` on about every other run of the runner stops being read, which is the drift `0142` was written to end. A budget for each machine was rejected because `0142` keeps the number to one owner and one line, and `tools/verify` reads one. Cutting what the command runs on the runner was rejected for now: it is a plan's work, and the two readings are inside the job's `timeout-minutes: 20` many times over.

What 300 costs. It is 33 seconds over the slower of two readings, which is little room: a third reading over it means this record is revisited, not that the number moves again without one. On the development machine, where the run takes about 80 seconds, a drift to 250 would print inside the budget; the summary lines still carry each check's seconds. And 300 is no longer under the 300 seconds an agent's command is given by default, which `0142` counted in 240's favour: a milestone session's own verify on a slow machine could now be cut off at its default before the budget is reached. The factory's three prompts are not affected, since they give the call `VERIFY_TIMEOUT_MS`, 600000 milliseconds.

## Date

2026-12-02, the operator, on reading the two runs of pull request #207 (debt row `D224`, step 1); written by the operator's session (Claude).

## Status

superseded by 0145
