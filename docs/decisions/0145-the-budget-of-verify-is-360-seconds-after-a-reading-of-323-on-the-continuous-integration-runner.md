# 0145 — The budget of `./tools/verify` is 360 seconds, after a reading of 323 on the continuous-integration runner

## Decision

The number on the Verify line of `AGENTS.md` Commands is `budget 360 s`. It is one number for both places the command runs, printed against and never failed on (decision `0142`).

## Rationale

Decision `0144` set 300 seconds on two readings, 236 and 267, and said a reading over it would bring the number back to the operator. The next two runs, both of commit `f91124d` on 2026-12-02 and both on 4 cores, took 323 seconds (run 46910692105, the push), which printed `verify: OVER BUDGET: 323s against the 300 s budget`, and 239 seconds (run 46910716350, the pull request). The four readings span 236 to 323 seconds; the first pair is of one commit and the second differs from it only in documents, so the spread is the runner's and not the command's.

360 clears the slowest reading by 37 seconds. 420 was the alternative and was rejected because the number has to mean something on the development machine too, where the run takes about 80 seconds: each step up widens the drift that prints inside the budget there. Keeping 300 was rejected because it would print `OVER BUDGET` on about one run of the runner in four, a line that then stops being read. On a runner that varies by nearly 90 seconds 360 may still be passed now and then; one such run is noise, and a run of them is drift and comes back here.

As `0144` said of 300, the number is over the 300 seconds an agent's command is given by default, so it bounds the runner, not a session's own call; the factory's three prompts give the call `VERIFY_TIMEOUT_MS`, 600000 milliseconds.

## Date

2026-12-02, the operator, on reading the two runs of commit `f91124d` on pull request #207; written by the operator's session (Claude).

## Status

superseded by 0157
