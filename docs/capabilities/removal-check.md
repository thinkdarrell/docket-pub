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
