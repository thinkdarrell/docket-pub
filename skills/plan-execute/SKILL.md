---
name: plan-execute
description: Execute exactly one milestone of an existing ExecPlan in a fresh session — read the plan and only what it names, do that milestone's work, record observed evidence in the plan's living sections, and stop.
---

# plan-execute

Take one plan under `plans/active/`, execute its next unfinished milestone,
write back what you observed, and stop. `plans/PLANS.md` is the governing
convention; this file is the procedure for one session under it, not a second
copy of its rules.

## Assume only the file and the worktree

There is no conversation history behind you and none ahead. What the
repository does not say did not happen, and what you learn during this session
exists only once it is written into the plan. If the plan is not self-contained
enough to act on — a path that does not resolve, an interface it never names,
acceptance nobody can run — that is a defect in the plan, and the repair is to
fix the plan under `skills/plan-author/SKILL.md`, not to guess and proceed.

## Read, in this order

1. `AGENTS.md` — the map, the commands available, and the working rules.
2. `plans/PLANS.md` — the convention the plan and your evidence are judged
   against.
3. The named plan, whole: its progress record first, so you learn what is
   actually done; then the milestone you will execute; then the contract and
   decision sections bearing on it, which is where earlier sessions left the
   names, formats, and spent identifiers you are required to reuse.
4. Only what the plan names, plus what those files point you to. Reading
   broadly for background spends the context the milestone itself needs, and a
   plan that requires unnamed background reading has a hole worth recording.

Execute the first unfinished milestone unless the plan designates another. If
the progress record and the repository disagree about what is done, the
repository is the fact and the record is the bug: correct the record, in a way
that shows it was corrected, before starting work.

## Execute

Observe the starting state before editing: run the cheap verification command
from `AGENTS.md` first, and make no edit until it has printed its exit line.
A run whose test tier collects a file edited after it started measures
neither the starting state nor the finished one, and the session then owes a
Decision Log entry explaining a result it cannot stand behind. A failure that
was already there is a finding to record, and it is not this milestone's job
to quietly absorb it.
The run may be read from the plan in place of being made when the plan
already holds a passing run of the command on this tree: the plan names the
commit a passing run was made on (the closing run of the milestone before,
or the authoring baseline), `git status --short` prints nothing, and
`git diff --stat <that commit> HEAD -- . ':(exclude)plans'` prints nothing,
so nothing but the plan file differs from the tree that run measured. The
session writes in the Decision Log that it did not make the run and what
the two commands printed; when either prints anything, or the plan names no
such commit, it makes the run. The closing run of the milestone is always
made. Plan `admin-routes-call-services` gave its five sessions this rule
in a Decision Log entry (its test of the tree was that no merge had landed
since the base, which the diff above replaces), each skipped a run of about
340 seconds (the length of a run then; `AGENTS.md` Commands states
today's), and each milestone's closing run passed.

Do this milestone's work and nothing adjacent to it. Improvements you notice
in passing go to `docs/DEBT.md`, or into the plan as a later milestone, or
nowhere — never into this commit, where they arrive unacceptanced and
unreviewed.

Resolve ambiguity inside the milestone's boundary instead of stopping to ask,
and record both the ambiguity and the resolution. Ambiguity about the
milestone's boundary is the exception: widening scope is not a resolution
available to this session.

Commit at each coherent step rather than once at the end — `plans/PLANS.md`
asks for frequent commits — so a session that dies leaves landed work rather
than a dirty tree. When the acceptance says a test fails before the change
and passes after, commit the test failing before the code that makes it
pass, so the before state is readable from git and not only from the plan's
prose: one plan landed four new tests and the reader they pin in one commit,
and its closing review had to rebuild the old module on a scratch path to
check the claim. When that order was missed, recover the before state by
saving `git diff -- src` to a patch in the session scratchpad, reverting
`src/`, running the test, and applying the patch back, never with
`git stash`, whose stack every worktree on the machine shares.
A test of a symbol that does not exist yet imports it inside the test
function, not at the top of the module, so the file still collects and
the before state reads as that test failing beside the rest passing, not
as one collection error that hides every test in the file: one plan's
test of a new filter did so and its before state read `12 failed, 71
deselected`, where the module-level import the plan's own wording
suggested would have failed collection of the file's 71 existing tests.
New tests that pass on the first run of the code have not yet shown that
they test it. Before recording them as acceptance, take each rule the
milestone states out of the code, one rule at a time, with
`tools/removal-check` (`docs/capabilities/removal-check.md` is its
contract): write the removals (the file, the exact text, what replaces
it) and the tests to run in a JSON file under
`tests/removals/<plan-slug>/`, commit it, and run the tool on it. Do not
write a script or a pytest plugin of your own for this; more than a
dozen plans did, in their scratchpads, and the plugins misread often
enough that decision `0156` retired them. A removal the tool reports
`survived` gets an assertion inside a test the plan names, or a
`survives` reason in the file and a Surprises entry saying why nothing
can tell the clause from its absence. A `refused` line is a fault of the
removal or of the tests named, never a result: mend it and run again.
Record in the plan the command, the tool's first line (the commit,
`tree clean`, the file's hash) and its last line, from a run on a clean
tree, and which assertions were added after the commit that holds the
tests failing. One plan's seven code milestones each made this check,
and it found two of eight rules of a candidate query unpinned, a rule
whose fixture gave the rule and its fallback the same value, and four
clauses of a correction pass that the test committed as failing left
free, none of which the failing-first commit could show.

A comment or docstring that cites the plan names it by its slug (plan
`search-finds-what-was-said`, M3), never by its `plans/active/` path: the
file moves when the plan closes, and every such path is then a reference
the closing passes must find and rewrite. Two consecutive plans left 21 and
11 of them in code and test docstrings, and the second plan's handoff to its
closing session named none of the 11.

Prove acceptance by running it. Every acceptance check the milestone states
gets executed, and what it printed is what you record. An acceptance check you
could not run is an unmet acceptance, and the milestone is complete only with
that gap named. A command the permission system refused is such a check:
record the refusal verbatim, name the operator as its executor, and do not
re-spell the command (`bash scripts/deploy.sh` for a denied
`scripts/deploy.sh`, a copy under another name) to get past the denial. The
denial is a rule the repository or the harness set, and an observation
obtained around it records the bypass, not the behaviour. A line the
session writes for the operator to run by hand in its place is run by the
session first, in every part the refusal does not cover: the same program
and flags, on files of the worktree. One plan's session, refused a
production dry run, wrote the operator three lines, and the third,
`tail -1 <file> <file>`, is refused by the `tail` of the development
machine (uutils coreutils 0.10.0 takes `-1` before one file and wants
`-n 1` before two); the next session saw that in one run on two files of
the checkout, after the operator's terminal had shown it.
An exit status that is evidence is read from a command run with no pipe
after it: write the output to a file (`> FILE 2>&1; echo "exit=$?"`) and
read the file. The development machine's shell is zsh, which does not set
bash's `PIPESTATUS`, and `$?` after a pipe is the last command's. Two
plans' sessions piped the check and asked `PIPESTATUS`: one recorded a
closing verify with no exit status, the other ran an eighteen-removal
check a second time to get one.

## Write the evidence back

Write as you observe, not in a final push. Evidence recorded incrementally
survives a session that ends early; evidence deferred to the end is lost
exactly when it would have mattered most.

What the plan must hold before you stop: a timestamped progress entry naming
the milestone and any carve-out against its stated acceptance; the commands
you ran with concise, real results, linked rather than pasted when the output
is large; the decisions you made and why the alternatives lost; and the
contracts a later session would otherwise have to invent.

State divergence against the acceptance it diverges from, in the same session
that caused it. A completion claim with an unnamed deviation cannot be audited
by anyone later, which makes every other claim in the plan worth less.

## When the milestone will not fit

Split it in place, in the shape `plans/PLANS.md` requires: the progress record
shows what was completed and what remains, the split is logged as the decision
it is, the work so far is committed, and the session ends. Do not push on with
a context that has been summarized out from under you — evidence written from
a summary of observations is a recollection, and the next session cannot tell
which is which.

## Never

The first two restate rules `plans/PLANS.md` owns; they are here because a
session reads this file at the moment it is tempted to break them.

- Never start a second milestone. Finishing early is not permission; the
  cadence that advances milestones is not operated from inside a session.
- Never record evidence for a command you did not run, and never convert an
  expectation into a result. "Should pass" is not an observation.
- Never call a milestone complete while its acceptance is unmet. Either meet
  it, or name the shortfall against the specific acceptance clause and leave
  the entry honest.
- Never tidy the plan's history. Failed attempts and corrected mistakes stay
  visible, because they are the only record of what has already been tried.
- Never widen scope, refactor opportunistically, or fix unrelated breakage
  inside this milestone's commits.
- Never leave the tree in a state the next session cannot read: no
  half-applied edits without a progress entry describing them, no uncommitted
  work, no evidence held only in your own context.

## Stop condition

Stop when the milestone's work is committed, its acceptance is met or its
shortfall is named, and the plan's living sections carry the evidence. Report
the milestone executed, what you observed, any carve-out, and which milestone
is next. Naming the next one is a handoff, not a licence to begin it.
