# 0157 — The budget of `./tools/verify` is 480 seconds, with a seventh check that runs on workers

## Decision

The number on the Verify line of `AGENTS.md` Commands is `budget 480 s`. The removal check's self-test, the seventh check, runs its cases on pytest-xdist workers (`tools/fixtures/removal-check/run` gives pytest `-n "${VERIFY_WORKERS:-auto}"`). It is still one number for both places the command runs, printed against and never failed on (decision `0142`).

## Rationale

Decision `0145` set 360 seconds on four readings of six checks, 236 to 323. Plan `removal-check-is-a-committed-tool` added a seventh, which ran serially, and the six runs of its pull request #223 on 2026-12-23 took 428, 497, 408, 328, 513 and 531 seconds on the runner's 4 cores, the seventh check taking 140, 164, 140, 112, 174 and 183 of them; five printed `OVER BUDGET`.

Both halves of the mend debt row `D250` named were taken. The command's contents changed first: on workers the seventh check took 57 and 77 seconds in the two runs of pull request #224 (runs 51481452610, the pull request, and 51481445145, the push, both of one commit), and 20 where it had taken 78 on the eight-core development machine. That was not enough: those two runs took 311 and 418 seconds, and the second printed `verify: OVER BUDGET: 418s against the 360 s budget`. The six earlier checks alone took 253 and 340 seconds in them, where they had taken 236 to 323 on 2026-12-02, so the runner's spread is over 100 seconds and its slow end already sat near 360 before the seventh check was counted.

480 clears the slowest reading of the command as it now is by 62 seconds. 420 was rejected because it clears 418 by 2. Keeping 360 was rejected for `0145`'s own reason: it would print `OVER BUDGET` on about every second run of the runner, a line that then stops being read. `0145` rejected a larger number because it widens the drift that prints inside the budget on the development machine, where the run now takes about 106 seconds; that cost is accepted here, the runner being where the number binds. One run past 480 is noise; a run of them is drift and comes back here.

The number stays over the 300 seconds an agent's command is given by default and under the 600000 milliseconds the factory's three prompts give the call (`VERIFY_TIMEOUT_MS`), which the slowest serial reading, 531 seconds, came near.

## Date

2026-12-23, the operator ("use recommended budget"), on the six runs of pull request #223 and the two of #224; written by the operator's session (Claude).

## Status

accepted
