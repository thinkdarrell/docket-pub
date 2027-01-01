---
name: plan-author
description: Author or revise an ExecPlan for work spanning more than one file or one session, cutting it into milestones whose acceptance is observable, and stopping before any of the work is implemented.
---

# plan-author

Turn intended work into a plan file under `plans/active/` that a later agent,
holding nothing but that file and a checkout of the repository, can execute one
milestone at a time. This skill ends when the file exists. It never starts the
work the file describes.

## When to invoke

Work that touches several files, or that cannot finish inside one session,
gets a plan before it starts. So does work whose plan already exists but whose
milestones turned out to be the wrong shape — because a milestone nobody can
finish in a session is re-cut, not powered through — and a plan in flight that
has to be checked against a convention which changed under it.

A change one session finishes inside one file needs no plan. Authoring is not
free: the file is read in full by every session that touches the work, so a
plan for a small change costs more than the change.

## Read before writing

`plans/PLANS.md` is the contract this skill serves. Read it in full first,
every time; its requirements are not reproduced here, and a plan is judged
against it rather than against this file. Then read, for what each one
constrains:

- `GOALS.md` — scope and non-goals. Work outside them is not a milestone; it
  is a scope change, and it has to be agreed and written as one before a plan
  can contain it.
- `ARCHITECTURE.md` — components and which dependency directions are allowed.
  Work needing an edge the layer map forbids is a design question to settle
  while authoring, never a surprise to hand to an executing session.
- `docs/PRINCIPLES.md` — the rules that outrank local convenience, including
  in the plan you are about to write.
- `docs/capabilities/index.md` — which invariants are mechanically enforced
  here. An enforced check is acceptance you can borrow by naming it; an
  unenforced one is acceptance you have to state, and observe, by hand.
- `docs/DEBT.md` — whether this work trips a deferred item or pays one down.
- `docs/specs/` — the behavior that exists today and that your change alters.
- `plans/active/` — work in flight that touches the same files.
- The files the work will actually change. A plan authored without opening
  them names paths that do not exist and invents interfaces that do not fit,
  and both failures surface mid-milestone in someone else's session.

## Procedure

1. State the purpose as a difference an outside reader notices: what someone
   can do after the work that they cannot do now, and how they would see it.
   If the only honest answer is internal, say which observation stands in for
   it — a check that fails today and passes afterwards, for instance.
2. Research until every unknown is either settled in the plan or named as
   unknown. Where feasibility itself is in doubt, the first milestone is a
   prototype whose acceptance is a measurement, and the plan says what result
   promotes it and what result abandons it. When the work changes what a
   query reads or which rows it selects, the research reads the rows it will
   run on: for every column the new predicate or cast touches, a count of
   the real distribution, taken read-only from production when the local
   database holds no rows of that shape, recorded in the plan. A row the
   plan seeds by hand proves the seed, not the writer; a fix verified only
   on such rows can pass every test while production reports nothing.
   When no production connection is reachable from the authoring checkout
   (a factory worktree has none), the plan records the exact read-only
   query, the result the design assumes, and who runs it before merge; a
   result that breaks the assumption is a Surprises entry and a decision,
   not a silent fix.
   When a rule takes one of several things a text may hold (the last
   heading of a passage, the last tally of a stored excerpt), the rows
   that hold more than one are counted by the same road, and the plan
   says what the rule does with them. Plan
   `birmingham-votes-carry-printed-numbers` took the last heading and
   the last tally uncounted: 14 of the 152 passages it would have
   numbered held 2 to 83 headings, and 38 stored texts held a tally
   after the vote's own. The closing review found the first after five
   milestones, and the revision's read-only count of each agreed with
   the operator's next run to the vote.
   A figure the plan grades on a sample is stated over the members that
   could have failed. For each sample the plan names the members that
   pass by construction (a row the code under test itself wrote, a case
   the rule was adjusted on), and its acceptance counts the rest; a
   sample with none left is reported as not measured, not as N of N.
   Plan `birmingham-matter-linking-measured` reported 27 of 30 agenda
   PDFs parsing cleanly where six of the 30 held rows the parser itself
   had stored (21 of 24 over the rest, and 10 of 24 under the plan's own
   marker rule, which is under the half its stop condition named), and 6
   of 6 tier 2 links right where all six lay inside the two benchmark
   chains the rule had been adjusted on. The closing review found the
   first after the figure was in a debt row, and the closing milestone
   the second.
   A reading that stands between a script's output and a production
   write is not graded on a sample at all. Where a session reads rows
   the operator will then apply, the milestone reads every row the write
   would touch; its acceptance holds the count read against the count
   the dry run would write; the export shows the reader the lines the
   rule turns on, not only the ends of a long passage; and the write
   reads a committed file of the rows held back. Plan
   `birmingham-votes-carry-printed-numbers` had a session read the first
   ten of 152 recovered numbers in file order, all of two recent years
   with one heading each, record ten of ten and name nothing to hold
   back, with nothing but a sentence to keep a doubted row out of the
   apply. The revision read all 138 that remained and held back two.
   Where the write deletes rows and writes them again from a new reading
   (a vote's member rows, a meeting's votes), the count that matters is
   of the stored rows the write would not put back. The author measures
   it on real rows before deciding what the write puts back, and the
   plan has the dry run print those rows, each one, under the parent row
   that loses it; a list of what the new reading could not place is not
   that list, and a kind of row kept off the line is a kind nobody
   reads. Plan `birmingham-votes-end-at-their-own-tally` decided that its
   re-read writes a member row only for a name the roster resolves, from
   a count of stored rows with no member (almost none) and from the
   words the reader takes for names; nobody counted the stored rows
   whose name the roster does not resolve on the meeting's day. The
   operator's dry run found them on 102 of the 122 votes to write, five
   council members' rows, so the runbook writes 17 of 78 meetings and the
   rest wait for another plan (debt row `D257`); and because the dry run
   printed unresolved voters and kept unresolved absentees off the line,
   the reading of all 134 passages passed three votes that the closing
   review then found would lose an absent member's row.
   When the work changes the values a column may hold, or the transitions
   a status column makes, the research lists every reader of that column
   (a search for its name across the services, routes, templates, and any
   out-of-tree producer) and states in Context what each one does with the
   new value or the new transition. Two consecutive plans shipped a row
   state its readers were written to exclude, and both times the closing
   review, not the plan, found it. The transition is traced from every
   value the column can hold before it, the values the readers hide
   included: a third plan in a row shipped a row state its readers were
   written to exclude, a worker `low_speech` row that a re-claim moved to
   `claimed` and so made public for the run, because the research reasoned
   about that value only as an end state.
   The same trace is made for a status column the plan itself adds, when
   its rows are processed again (a re-read, a retry, a newer version): for
   every pair of the status a row can hold, none included, and the
   outcome the next processing can give, the plan says what becomes of
   the rows that hang on it (the votes it stored, the link it set), and
   each pair has a test. Plan `mobile-votes-from-minutes` added
   `minutes_files` with five statuses and gave the rules for a file read
   once; M3 met the pairs a second read makes and settled some in its
   Decision Log (decision `0130`, and a debt row since paid), and the closing
   review's three important findings were each a pair no rule covered: a
   first read that pairs a file to a meeting other than its event's, an
   `error` row whose next read no longer pairs, and a second read that
   replaces votes whose link someone had removed (decisions `0131` and `0132` record the rules written afterwards).
   When the work inserts a new kind of row into a table other code already
   reads (a meeting with a new `external_id` prefix, a meeting with no
   recording), the same list is made for the row as a whole: every reader
   and writer of that table that tells one kind of row from another, above
   all by what a row lacks (`not external_id.startswith("yt-")`, a
   `source_url` with no `youtube.com` in it), is opened, and Context says
   what each does with the new row, from its code and not from what a row
   of a neighbouring kind does today. One plan weighed every reader of
   the table it chose not to write to and said of its new `meetings` rows
   only that they reach each list the way a YouTube-created row does;
   three readers took a meeting made from minutes for a Granicus
   recording: the meeting page told the reader the city's archive lists
   the recording (the closing review halted on it), the YouTube pass (a
   milestone found it by reading, after a debt row had been worded from
   the plan's guess), and the type resolver's elimination rule (the second
   review).
   When the work changes a predicate over a table that a documented
   statement writes by hand (an off switch, a hand pass, a delete an
   operator pastes from a runbook or a spec), the research greps the
   runbooks and the specs for statements that write that table, and each
   row state such a statement leaves is a case the plan works the new
   predicate on and a row one of its tests seeds. A count of production
   does not show these states, because the statement may never have been
   run. A sentence that the statement "still works" is an acceptance
   clause with that test behind it, never an aside. One plan gave every
   row that is not `passed` a higher version floor than a `passed` one and
   wrote, in Idempotence and in the spec, that the owner's off switch
   still worked; the switch sets `passed` rows to `rejected` at the
   version they hold, which the new floor made candidates for re-measuring
   and the plan's own migration deleted, no test seeded such a row, and
   the closing review halted on it as severe; the answer was a fifth
   milestone.
   The same holds the other way round, when the plan itself hands the
   operator a statement that writes a table an existing predicate reads (a
   re-queue, a reprocessing UPDATE): the rows the plan's own code will
   have written are a state too, and a test seeds one, runs the statement,
   and then runs the code the operator's next step runs. "As read from the
   code and not observed" beneath such a statement marks the missing test.
   Plan `item-summaries-say-only-the-text` gave the operator a status-only
   UPDATE to re-queue a fallback row; the worker claims a `pending` row
   only when a stored version is below the current one, a row the new code
   wrote holds the current ones, no test re-queued such a row, and the
   closing review halted on it as severe.
   A line a runbook gives the operator for telling whether a step worked
   (a count to read after it, a listing to run "until every meeting is
   re-run", a command to run again after a stop) is such a statement
   too, and a database with no rows cannot show it wrong: every form
   exits 0 and prints zeros. The milestone that builds the command has a
   test that seeds the rows the step before leaves, runs the line with
   the flags the runbook will print, and asserts what the runbook tells
   the operator to expect, once for a first run and once for a run
   resumed part way; the documents milestone's acceptance names those
   tests and not only the runbook's path. Plan
   `birmingham-items-match-city-documents` accepted its runbook by `ls`,
   its last session ran every line against a database that held no
   meeting, and the closing review found three lines an operator could
   not have followed: a listing without the `--queued` file, which can
   never call a meeting re-run; a check on a count column that does not
   fall as the step says; and a resume that queues a meeting's finished
   rows again (mended on the branch before the merge).
   When the work changes a rule that prose states, the research greps the
   words the old rule is stated with (`stays public`, `is never cleared`)
   across code and documents alike, docstrings and comments included, and
   Context lists each hit as an edit or a leave-alone. Two consecutive
   plans left a sentence of the old rule standing, four prose sites in one
   and a producer docstring in the next, and each was found after the
   milestones closed, by the retro and by the closing review. The same
   grep is run for an identifier the work retires, a debt row id or a
   decision number, and Context lists each hit the same way, before any
   acceptance clause says the id will print nowhere: a paid row stays
   cited by the record that paid it and by any row that names it as
   history, so such a clause is written from the hits that remain. One
   plan's clause that `D58` print nothing from four files met the `D70`
   row, which lists the rows a pull request spent, and its own decision
   `0066` kept citing the `D68` row the plan deleted; each became a
   carve-out the session recorded in place of a check the author had run.
   When the work adds a migration that writes a key, a column or a row an
   earlier migration also wrote, the research greps the earlier
   migrations' tests (`tests/integration/test_0*_migration.py`) for that
   name, and the Plan of Work lists each assertion that counts or names
   who holds it as a test to restate: such a test rolls its own migration
   back and forward and then reads what every migration together left, so
   it states the old count in none of the words the rule's grep looks for.
   One plan's migration 051 gave a second city the key
   `test_040_migration.py` asserted one city held, the plan named no such
   test, and the milestone's closing `./tools/verify` failed on it after
   345 seconds (the length of a run then; `AGENTS.md` Commands states
   today's); the assertion now names the two cities, so the next city
   given a channel meets it again. An earlier plan's author had found the
   like case, a row migration 050 corrected under `test_049_migration.py`,
   and restated that test in the commit that held the new tests failing.
   The debt rows the work passes by are found by grep, not by reading the
   register: for every file the Plan of Work edits, the research greps
   `docs/DEBT.md` for the file's path and for its bare name in backticks,
   reads the trigger column of each row that prints, and Context lists
   every one as paid, as tripped (taken by a milestone, or re-deferred in
   the Decision Log with a dated sentence on the row for the closing
   milestone to write), or as not tripped with the words of the trigger
   that say so. A trigger worded "the next plan that touches" a file fires
   on any edit to it, whatever function the edit is in. Two consecutive
   plans edited a file such a trigger names without naming the row:
   `admin-routes-call-services` and `D121` (`non_meetings.py`), then
   `admin-profile-and-coverage-after-login` and `D209` (`admin.py`), whose
   Context listed five of the nine rows that grep prints for the module;
   each was found after the milestones closed, by the gardening pass and
   by the closing review, which rated it important.
   When the work has a page write a sentence about a row (the council
   met, an item passed, a vote failed, this was the largest), the research
   lists the states of that row's table that would make the sentence
   false, and the plan says for each whether the row is excluded or what
   the sentence prints instead: every value an enumerated column can
   hold, read from its CHECK constraint or, without one, from its writers
   (`votes.result` holds `tabled` beside `passed` and `failed`); every
   status a classifier assigns (`processing_status = 'withdrawn'`); every
   marker a producer leaves in free text (a cancelled Birmingham meeting
   is an ordinary row whose title says so); the clock (a posted
   agenda is a row before its meeting); and every value of the route's
   own parameters, since one template serves them all (one plan's note
   under the member page's stat strip, that a flagged vote is listed
   below but not counted, rendered on the dated view, whose history
   excludes flagged votes, and on the sponsored view, which lists no
   votes; the closing review rated it important). A design's table of
   empty, partial, and full states does not name these. One plan's three
   closing reviews each halted or found an important defect in such a
   state, an upcoming agenda's item written "passed on the consent
   agenda", a cancelled meeting written "the council met", a tabled vote
   written "failed", a withdrawn item written "the largest", and the
   fixes cost four milestones after the six the plan was cut into.
   When the work adds to a value several pages print something every
   printing must say (a flag on a link, a qualifier on a status), the
   research greps the callers of the function that builds the value, not
   the templates that print one of its fields, and Context lists each
   caller's template as an edit or a leave-alone, with the field it
   prints. One plan put `no_sound` on `VideoLink`, edited the vote macro,
   and listed the three templates that print `phrase` as needing no edit;
   a fifth caller of `link_for`, the how-it-works journey, prints `label`,
   so its pill opened a silent stretch unlabelled while the plan's Purpose
   and the spec it wrote said every such link says so (all three closing
   reviewers found it; debt row `D173`).
   When the work has code tell a call that failed from a call that found
   nothing, by what the callee hands back (an error in a result, an
   exception, an empty list), the research opens every implementation
   beneath that callee, each adapter's method and not only the service
   function that wraps them, for an `except` that logs a failure and
   returns the empty answer, and Context says of each what a failed
   request becomes. The acceptance then has one test that runs the real
   callee with the network failing, for each implementation that catches;
   a test that patches the callee shows what the new code does with the
   result the test chose. Plan `four-debts-before-the-big-jobs` counted a
   city as ingested when its result held no meeting and no error, from a
   reading of `ingest_municipality` alone, and every M4 test patched that
   function; Homewood's listing caught each failed fetch and returned no
   meeting, so with every city's site down the task still pinged success.
   The closing review halted on it as severe after the debt row was
   recorded paid and deleted, and the answer was a fifth milestone.
3. Write each candidate milestone's acceptance before its narrative.
   Acceptance is a small number of checks a different person can run or read
   and agree on: a command together with the output it prints, or a named
   artifact with a property that is true or false on inspection. A check that
   counts says what it counts: `grep -c` counts lines, not occurrences; a
   pytest total is the baseline plus the tests the added functions collect,
   not the tests touched, and a parametrized function collects one test per
   case (one plan's three clauses said a tier would rise "by its test
   functions" and it rose by 58, 59, and 49 from files of 51, 47, and 34
   functions, so each session recorded a reading where the clause should
   have been a count); no check greps the plan file itself, since the plan's own
   later sections quote the phrase the check looks for; a check that greps
   a directory the plan's own prescribed texts will land in is run against
   those texts, not only against the tree as it stood at authoring (one
   plan's clause that a paid debt id appear nowhere under `docs/` was
   failed by the decision record the same plan gave verbatim, which cited
   the id as its provenance; a dated record cites the row it paid, so the
   clause was wrong, not the record); and a check that
   compares against the branch's base names `origin/main` or the base
   commit, never bare `main`, because a factory worktree is cut from
   `origin/main` and nothing moves the local `main` ref (one plan's
   `git diff --stat main` clause reported nineteen new lines where the base
   held one changed).
   A command the plan writes whose result is a test run's totals keeps the
   run's whole output: it sends the output to a file (pytest with `-rfE`),
   prints the exit status, and reads the totals from the file. It does not
   end in `| tail -1`, which keeps the totals and throws away which test
   failed or errored (`verify-inside-its-budget` wrote its two by-hand tier
   lines through `| tail -1`; one run in 25 printed `2 errors`, the pipe had
   thrown away which, the 20 runs after it did not meet it again, and it is still
   unexplained in decision `0141`).
   A behaviour only a browser shows (a layout at a width, a swap without a
   page load, where focus lands, what Back restores) is not written in a
   Progress line or the Plan of Work as something a session will see. A
   factory session has no browser, so the plan states what a session can
   observe in its place (the markup, the answer to the request the browser
   would make) and names the look itself in Validation as the operator's step,
   with the widths and the clicks. `how-it-works-explainer` asked for a path
   that stacks under 720 pixels and ticked a Progress line saying the journey
   swaps without reloading the page; three sessions each looked for a browser,
   found none, and recorded the layout and the swap as unobserved, and the
   operator's look was first written down by the closing milestone (debt row `D125`, paid and deleted on 2026-11-16).
   A bound the plan states on what code does with a slow or oversized
   answer from a network (a deadline, a wait, a cap on bytes) has one test
   that runs the code against what the bound is about: a socket server on
   the local machine that misbehaves the way the bound is meant to stop,
   with the time or size that run printed asserted. A faked library call
   proves the fake, which hands over the pieces the test chose at the
   moments the test chose. `minutes-open-at-the-vote-page` reasoned its
   fetch's worst case from its constants twice: the first figure, 20
   seconds, was wrong by its own rule and a revision made it 12, and the
   closing review showed 12 wrong as well, because the library hands back
   nothing until a whole chunk of a body of declared length has arrived, so
   the deadline was not looked at when the plan said it was (16 seconds on
   a local server; debt row `D204`, paid and deleted on 2026-11-23, before
   the merge, by reading the body as it arrives). By then the figure was in the spec, a
   docstring, a debt row and the sizing of a second constant.
   Take the acceptance-first order seriously — it is the
   only reliable sizing test, and writing the story first produces
   milestones whose acceptance is invented afterwards to fit.
4. Size each milestone to one session, counting the whole session: reading the
   plan and the files, editing, running the checks, and writing the evidence
   back. Half a session of work with no room left to record it is an oversized
   milestone.
5. Order milestones so each one leaves the repository coherent. A milestone
   whose output only makes sense once the next one lands cannot be verified on
   its own, so it is either one milestone with the next or cut on a different
   seam.
   In a plan `cycle-run` will execute, no milestone moves the plan to
   `plans/completed/` or writes the closing retrospective: the judge and the review record read
   the `plans/active/` path after the last milestone, and the retro stage
   makes the move itself. The closing milestone graduates decisions,
   reflects specs, and records debt; the lifecycle's last two steps are
   the retro's. `calibration-float-scores` M2 and `youtube-council-channel`
   M7 each named the move and each carved it out.
6. Write down the contracts later sessions cannot rediscover: names and file
   layouts to be created, formats to conform to, identifiers already spent,
   and the reasoning behind each one. A fresh session re-derives none of this
   and will invent a second convention beside yours.
   A decision number or a debt id is not an identifier a plan spends: the
   plan states the rule the graduating session applies (the lowest number
   above every one spent on `origin/main` and on any open pull request at
   that moment, `D70`), never the figure. `meeting-types-name-the-body`
   named `0067` to `0069` for its closing milestone and `0067` and `D76` as
   the next free numbers in Context, then sat open while four other plans
   merged; the figure went stale three times, each a Decision Log correction
   by a doc-garden pass, and the closing session graduated under `0084` to
   `0086`.
   When a milestone copies content out of a design into a file shape the plan
   defines (required fields, a quotation checked against a saved source), the
   author tries the design's content against that shape while authoring: each
   quotation is searched for in the saved copy it will cite, under the
   comparison the plan states, and each required field is looked for in the
   design's table for every entry; the plan says where the two disagree and
   what the milestone writes instead. `how-it-works-explainer` told M1 to use
   the design's wording and M4 to write three journeys from the design's
   tables. Four of the design's rule statements were not in the saved sources
   as quoted (a capital letter, a damaged text layer, a notice period the
   cited section does not hold, a section that was the wrong one), two of
   three committee quotations had no saved copy, and the tables held no title
   for two journeys and no text for seven stops; each session settled in a
   Decision Log entry what a search at authoring would have.
7. Initialize the living sections to the true current state. Nothing has been
   executed, so nothing is checked off and no evidence exists; the authoring
   decisions themselves, however, are decisions, and they belong in the log
   now while their alternatives are still in mind.
   A sentence in a living section that says nothing has run is dated and
   attributed to the authoring ("As authored on 2026-11-04, nothing has been
   executed"): later sessions write beneath it and may not tidy it, so an
   undated one stands above every milestone's entries when the plan closes,
   and `cycle-run` copies the Outcomes section, that sentence first, into
   the pull request's description. Four plans carried an undated one above
   their milestones' entries, and each one's closing review spent a finding
   on it.
8. Reread the file in the position of the agent who will execute it, holding
   only this file and a checkout: every path repository-relative and real,
   every term of art defined where it is first used, every choice already
   made. Anything you would have to ask about is a hole to fill now.
   An expected command line is run before it is written down, as far as the
   first refusal the environment can produce without doing the work —
   argument parsing, authentication, a version banner — and the point it
   reached is recorded beside it. A line composed from individually correct
   flags is not a line anyone has run. A file the line names need not exist
   yet for the run to teach something: the database guard in
   `tests/conftest.py` fires before collection, so a bare `pytest` line for
   a unit file not yet written is refused in a worktree whose `.env` names
   `docket_db`, and one plan's three such lines were each refused by the
   session that ran them, in every milestone that had one; the same plan's
   `grep -rn ... . | grep -v '^./venv'` filter removed nothing, because the
   development machine's `grep` (ugrep) prints recursive paths without the
   `./` prefix, which one run at authoring would have shown.
   A command the executing session will be forbidden to run is given to
   the operator at authoring, not discovered mid-milestone: a write to a
   remote service (`gh api --method PUT`, a Railway variable) is refused by
   the harness's permission system in a factory session, where an
   interactive session would merely be asked, and a command the plan itself
   adds to `.claude/settings.json` is refused by the very session that
   writes the rule (decision `0053`). The clause names the operator as its
   executor and where the observation is recorded, and a milestone whose
   documents describe the state that command produces is ordered after the
   operator's step, so a present-tense spec is written about a state
   someone has observed. One plan carved out three clauses across two
   milestones this way, two deploy probes under its own deny rule and one
   branch-protection write, each found by the session that could not run
   it, and its specs stated a protection as fact for an hour before the
   operator set it, which the closing review halted on as severe.
   A read of production is such a command, not only a write: a factory
   session's read-only `psql` against the Railway database is refused by
   the harness's auto-mode classifier (`Reason: [Unauthorized Access]`).
   So a comparison on real rows that needs code the plan itself writes (the
   dry run of a new script) is cut as two milestones with the operator's
   run between them: the first ends with the script and the lines the
   operator runs, and the second opens with the operator's saved output,
   named by path, as its precondition. A figure the comparison is held
   against is written at authoring with the statement that printed it
   and, where the comparison is row by row, the ids it returned; a count
   alone can be met by different rows. Plan `birmingham-coming-up` put the
   production dry run inside M3's acceptance: its first session was
   refused and left the entry open, its second was refused the one
   statement that would have listed the author's 78 ids, and the plan
   carried an operator's count of 71 whose query was written nowhere, so
   M3 was ticked with both differences unexplained and the check of ids
   went to the operator's steps (debt row `D154`, step 4, since run and
   deleted: the ids were the same).
   The saved output is only what the operator's lines write to a file. Where
   a later session fills a runbook's record from it, the acceptance of the
   milestone that writes the runbook asks, for every line of the empty
   record, the file the line will be read from and the step that writes
   that file, with the command's exit status in it; a print the record
   needs that goes to the terminal alone is an unmet clause there, and a
   thing only a person can attest (a page opened, an item read against a
   PDF) gets a line the operator appends to a named file. Plan
   `birmingham-item-text-2008-2023` rehearsed every line of its runbook
   and saved most of them with `tee`; six things its record asked for
   had no file (the first step's prints, the export's count, a `diff`,
   the `VACUUM` print, a 36-hour statement, the ten pages read each
   year), so the session that wrote the record from the operator's
   sixteen applies could state none of them, and they stand in the
   record as not recorded.
   A request to a city's site is such a command too. `cycle-run` tells
   every milestone session that nothing outside the repository is
   available to it and that it must not go looking, so a fact the work
   needs from a city's own system or documents is read by the author,
   while authoring, and written into the plan with the request that
   printed it; a milestone is never given a search of the city's site to
   make, with or without a fallback for a session that cannot make it.
   A fact the author could not find is written as open, with the value
   the code takes meanwhile, and goes to the closing milestone's debt
   row. Plan `mobile-agendas-flow-again` gave M5 up to 25 requests for the
   last roll call that lists a departed member and a fallback date "if
   the session has no network"; the session had a network and an
   instruction not to use it, took the fallback, could meet neither arm
   of the acceptance clause as written, and the migration shipped the
   fallback date (debt row `D181`, paid and deleted by plan
   `mobile-votes-from-minutes` on 2026-11-22 UTC).
   A figure the author read from a city's files with a script, and not
   with one statement, can be checked only while its printer exists. The
   script is committed with the plan, or the plan saves the whole text of
   at least one source document as a fixture beside the reading the
   script gave of it, so that the milestone which writes the code runs it
   on a whole document and compares; excerpts prove the rules on the
   lines the author chose. Plan `mobile-votes-from-minutes` took 8,354
   votes in 254 Minutes files, and a vote count for each of 225 meetings,
   from a script it did not commit, kept no copy of the files, and saved
   thirteen fixture files of excerpts and invented text; five of its six
   milestone sessions and its closing review each recorded that the
   reader had run on no whole file and that the figures were the
   author's, reproduced by no one, and the first comparison is the
   operator's dry run against the city after the merge and the deploy
   (run on 2026-11-22, when every figure matched), where a difference
   is a finding for a new session.
   An operator step that can only follow the merge (an API key created, a
   variable set on Railway, a deploy, a production backfill, a rebuilt
   image on the Legion) is never a clause of a milestone's acceptance or
   of its Progress entry's text. `cycle-run` hands every open Progress
   entry to an agent as a milestone, the judge counts a milestone only
   when its entry is ticked, and the entry's text may not be reworded
   (decision `0037`), so a session that cannot take the step must tick a
   line that says it was taken. Such steps go in Validation and
   Acceptance under the operator's name, and the closing milestone's
   acceptance includes the `docs/DEBT.md` row that lists them in order
   with "the pull request merges" as its trigger. Two consecutive plans
   ticked entries this way, `meeting-types-name-the-body` M4 and
   `youtube-council-channel` M5 and M6, and the second's closing review
   rated the ticked text important.
9. Commit the plan by itself, and report: its path, the milestone count, what
   the first milestone is, and what you deliberately left out of the plan.

## Revising a plan

Revisions keep the file's history legible: a correction is added alongside
what it corrects, and a superseded decision keeps its original text plus the
reason it was superseded. Rewriting the record to look as though the mistake
never happened destroys the only evidence that the alternative was tried.

When milestones are re-cut mid-flight, the state of partially finished work
stays visible in the plan rather than being absorbed into a new milestone
boundary, and the re-cut is itself a logged decision.

A Validation clause is run in the author's head before it is written and
again after any revision that changes a rule it depends on: the numbers it
states (timings, spacings, word counts, lengths) are computed, not sketched,
and a revision note that changes a rule names the Validation tests it re-read
against the new rule. One plan left four test clauses that no session could
satisfy as written, two because a review changed the rule after the test was
specified and two because the stated geometry did not add up; each cost the
executing session a divergence it had to log instead of a check it could run.
An expected output the plan gives for a rule it states in prose (a
classifier's triple for a title, a name matcher's verdict for a pair of
spellings, a resolver's answer for a seeded day) is obtained by applying the
stated rule to the example, step by step, before it is written; where the two
disagree the rule is mended in the plan, because the executing session treats
both as fixed text and can only log a decision choosing between them.
`meeting-types-name-the-body` stated its classifier's rules and its table of
expected triples separately, and four of the table's titles came out `other`
under the rules as written; the same plan's letters-only committee match,
applied to the eight names it listed, fails two of them (`and` against `&`),
and its calendar rung's single-event rule returned the committee where the
acceptance's minutes-arrive step expected the council. Each cost the
executing session a Decision Log entry in place of a check, after
`youtube-council-channel` M4 had made four such readings the month before.
A case a plan gives to tell one rule from another is worked under both before
it is written: the plan states what the other rule returns for it, and the
test asserts that half as well. Two consecutive plans gave a case that did
not test what it named, `youtube-council-channel`'s two-part recording (300 s
and 1,800 s against 2,100 s) and `search-finds-what-was-said` M5's line
holding two of the query's words against a line repeating one of them three
times, which `ts_rank` alone already orders the way the new term was meant
to; each was caught by the executing session, the second only because that
session wrote a precondition the plan had not asked for.

When a plan is audited against a convention that changed under it, record the
audit's outcome in the plan even if nothing needed to change — an audit that
leaves no trace has to be redone by the next person who wonders. What triggers
such an audit is not this skill's to declare.

## Never

- Never begin implementing. Authoring ends at a committed plan file, however
  small the first milestone looks; execution is separately authorized and runs
  under `skills/plan-execute/SKILL.md`.
- Never accept a milestone whose acceptance cannot be stated as a few
  observable checks. That milestone is too big, too vague, or not yet
  understood, and each of those is fixed by re-cutting rather than by more
  prose.
- Never phrase acceptance as an internal attribute — a type added, a file
  created, a function renamed. Those are steps; acceptance is what someone can
  now observe.
- Never write a command's output you did not obtain. At authoring time an
  expected transcript is labelled as expected, and no plan section may read as
  though work already happened.
- Never answer "this is too big for one file" with structure: not a child
  plan, not one file per milestone, not a per-phase hierarchy.
  `plans/PLANS.md` states the one composition that is allowed; use it instead
  of inventing a tree here.
- Never leave a decision to the executing session that your research could
  settle. Ambiguity costs a mid-milestone stall in a session that cannot see
  what you knew.
- Never write a placeholder milestone — "polish", "cleanup", "misc". A
  milestone with no acceptance is a wish with a checkbox.

## Stop condition

Stop when the plan file is written, self-contained, and committed, with every
milestone carrying acceptance and the living sections initialized. Report the
path and the first milestone, and stop there. Do not execute it, and do not
ask whether to.
