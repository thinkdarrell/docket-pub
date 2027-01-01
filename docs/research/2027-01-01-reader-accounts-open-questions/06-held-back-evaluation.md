# Open question 6: who builds and checks the held-back labels, and how the work is cut

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.
## Answer

The operator owns the bar, the rulings and a small sample; blind reader sessions build the labels under decisions `0164`, `0165` and `0176`; a committed script computes the score; no session that writes matching code opens the held file (Part C). Row counts and minutes in Part C are estimates, not measurements.



Written 2027-01-01, read-only on `the repository`. What I read in full: decisions 0150, 0164, 0165, 0176; the decision paragraphs of 0170 and 0175; `docs/specs/reader-accounts-and-watch-lists.md`; `docs/specs/calibration.md`; `plans/PLANS.md`; `tools/check-plans`; `docs/capabilities/judge-milestone.md` (invariant and enforcement); `docs/specs/operations.md` "Running the factory"; `GOALS.md` known unknown on run length; `skills/plan-author/SKILL.md` lines 425-595 (operator steps, Never, Stop). What I only grepped: `plans/active/birmingham-vote-linking-fixes.md` (its Progress, Decision Log and retrospective lines on blind reading and gates), the five named completed plans (retro lines only), `skills/plan-execute/SKILL.md`, `cycle-run.js`, `removal-check.md`, `docs/MATURITY.md`, `docs/capabilities/index.md`. Not read: `cycle-plan.js` itself (I rely on the operations spec's description of it), the two vote-linking research READMEs, `plans/active/birmingham-vote-linking-pilot.md` (I used its successor plan and the decisions it graduated), `synthesis.md`. Minute estimates and row counts in Part C are my estimates, not measurements.

## Part A — how this repo already measures on held-out data

The conventions exist and are written as decisions. A new plan can cite them by number.

1. Real rows, never production writes (0164). The operator exports production once, in one read-only transaction. Every write goes to a database on the operator's own machine named `docket_pilot_[a-z0-9_]+`, or to files in a run directory outside the repository (the pilot's was `/home/thinkdarrell/docket-pub-runs/vote-pilot/`). `src/docket/services/pilot_snapshot.py` enforces the name; commands take the address from `scripts/pilot_snapshot.py url` and never read `DATABASE_URL`. A milestone session may not reach production but may run real commands on the copy.

2. Hold-out by arithmetic, fixed before anything is read (0165). `meeting_class = int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 `held_out`, 1 `reserve`, 2 and 3 `tuning`. Whole meetings are held, not rows. No session reads a held or reserve row "by eye or into its context"; commands may count over them; their rows go to files of their own (`items-held.jsonl`, `passages-held.jsonl`) that no session opens; any listing that names single rows names tuning meetings only. A class is spent once its rows are read. `reserve` exists for a second measurement after a miss.

3. The reading protocol (0176).
   - Rules under test are fixed at a named commit before the draw.
   - One conventions file, committed with its hash before any row is drawn or read.
   - Two independent readers per row who see nothing of what the program proposed and nothing of each other; a third reads rows where they differ.
   - Readings are committed before the keyed file is opened or any comparison runs; the commit hash is the proof of order.
   - A method needs 20 read rows to show 95%. A figure on rows a rule was adjusted on is reported as "adjusted on", never as a score. A row that cannot be settled is not right.
   - Verdicts are proposals until the operator rules.

4. How it was actually run (plan `birmingham-vote-linking-fixes`, M6 to M10).
   - Readers were fresh subagents, one per batch of about 35 rows, each with its own output file and scratch directory, started together by the measuring session.
   - Readers used committed aids (`view.py`, `mins.py`, `items.py`, `put.py`) that refuse a meeting of the wrong class, and a per-reader `--log`.
   - Readers were told to report counts only, because the rehearsal's reports had leaked answers to the measuring session before the commit.
   - A rehearsal on tuning meetings came first (155 rows), then one final sample (357 rows). Reading took about 9 seconds per row reading.
   - Commands: `sample-links`, `merge-readings`, `compare-links` in `scripts/vote_pilot.py`.

5. What the operator did by hand: the production export, and three gates. Gate 1 had a written default, which the directing session took when the operator did not answer. Gates 2 and 3 were rulings given in a few words ("all of your recs make sense"); the directing session then filled the `operator` column. The operator did not read rows.

6. The recorded weakness (0176): the two readers agreed on all 357 final rows, and "agreement of two readings by sessions of one kind under one conventions file does not show a slip both make alike". No human read any row. This is the gap a new protocol should close with a small operator sample.

7. Golden set (0150): cases are checked in empty of real text; the operator's `capture` fills them from production read-only; controls sit beside known-fault cases; counts are aids, not a gate.

8. Maturity: the project is at L0, human-gated. `judge-milestone` and `removal-check` are built; `fast-verify` and `evidence-check` are enforced.

One difference to note. The vote pilot kept held rows outside the repo only until they were spent, then committed the blind table, the readings and the keyed file under `docs/research/`. The reader-accounts spec asks for labels that stay private, so the held file stays in the run directory until the release score is taken, and is committed afterwards as the record.

## Part B — how plans are made and run, and what makes one easy

### The mechanics

- `/cycle-plan <goal in a sentence or two>`: guard agent, scope agent, then author. If the brief holds questions only the operator can answer, the run stops with `status: 'questions'`; the operator reruns with answers appended to the goal. Setup is not idempotent: a second run with the same slug fails at `git worktree add`. About 17 minutes to author a plan.
- `/cycle-run plans/active/<slug>.md [limit]`: from a session started in `.claude/worktrees/<slug>`. Preflight runs `./tools/verify`. Each milestone is three agents: snapshot, milestone session, judge plus verify. Hard cap of 20 milestones a run. Closing: three reviewers, review record, retro (moves the plan to `plans/completed/`), doc-garden, final verify, push, pull request.
- What stops a run: a failed preflight check; a dirty tree; a judge failure; `./tools/verify` failing; any agent returning no result; one or more severe review findings; a failed fetch, push or `gh pr create`. Resume is "fix, commit, rerun the same command". After the retro stage a rerun is refused and the operator finishes by hand (`D43`).
- `AGENTS.md`: "One run at a time."

### What `tools/check-plans` requires

It delegates to `tools/judge-milestone snapshot`. A file in `plans/active/` passes when:
1. `Progress`, `Surprises & Discoveries`, `Decision Log` and `Outcomes & Retrospective` all exist.
2. None of the four is empty.
3. Every completed Progress entry (`- [x]`) carries a date; the required form is `- [x] (YYYY-MM-DD HH:MMZ) <entry>`.

It runs in `./tools/verify` (sixth check) and in the pre-commit hook on staged plans.

### What every milestone session must do (judge, plan-execute, 0037)

- Land at least one commit; every commit changes the plan file by more than whitespace.
- Tick exactly one entry that was open at the start, with a date. Never reword an entry's text: the judge identifies entries by text.
- Leave no entry reopened or removed, and a clean `git status`.
- Commit new tests failing before the code that passes them.
- Write a removals file under `tests/removals/<plan-slug>/`, commit it, and run `tools/removal-check` on it.
- Run `./tools/verify` at the start and the close, and record only what was observed.

### Sizes observed

- 49 completed plans, 39 to 1,897 lines; the middle of the range is about 650 lines. Plans of 6 to 10 milestones run 950 to 1,770 lines.
- Most plans have 4 to 7 milestones (my count of milestone lines per file; approximate). The largest smooth one, `search-finds-what-was-said`, had 8.
- A milestone session takes roughly 10 to 20 minutes. About 630 seconds of an early 900-second milestone was four verify runs. Verify is about 106 s locally against a 480 s budget.
- Longest run measured: eight milestones back to back in about 2 h 50 min (`search-finds-what-was-said`). Anything longer is unmeasured (`GOALS.md`).

### What caused re-cuts and halts

| Plan | What happened | Cause |
| --- | --- | --- |
| `birmingham-coming-up` | M3 ticked with two differences unexplained; debt row `D154` | A production dry run sat inside a milestone's acceptance; the session was refused the read |
| `mobile-votes-from-minutes` | M2 cut off mid-milestone; resumed from a draft commit | Usage limit, not run length. Also: author's figures came from an uncommitted script, so no session could reproduce them |
| `minutes-open-at-the-vote-page` | Grew from 4 to 6 milestones; a second M2b session picked up an uncommitted tree; verify failed in preflight | Two outside reviews arrived, one mid-run; a second verify ran against the same test database; a bound reasoned from constants was wrong twice |
| `four-debts-before-the-big-jobs` | Halted at the review gate: 1 severe, 2 important; M5 and M6 added | A debt recorded as paid while the fault was still possible; a doc fix checked by a grep of one chapter only |
| `meeting-types-name-the-body`, `youtube-council-channel` | Sessions ticked entries that said an operator step was taken | Post-merge operator steps written into Progress text |
| `mobile-agendas-flow-again` | Migration shipped a fallback date (`D181`) | A milestone was told to search the city's site; sessions may not |

`search-finds-what-was-said` went smoothly for a visible reason: M1 built the golden check and measured the before number on production first, and each milestone left "lessons for the sessions after this one".

### What plans do about operator-only steps (plan-author, step 8)

- A command a factory session is forbidden to run is given to the operator at authoring. That includes writes to remote services, Railway variables, deploys, reads of production, and requests to a city's site.
- A comparison on real rows that needs the plan's own script is two milestones with the operator's run between: the first ends with the script and the exact lines, the second opens with the operator's saved output, named by path.
- A fact from a city's system is read by the author and written into the plan with the request that printed it. A figure read by script needs the script committed, or a whole source document saved as a fixture.
- A step that can only follow the merge is never in a milestone's acceptance or Progress text. It goes in Validation under the operator's name, and the closing milestone writes a `docs/DEBT.md` row listing the steps in order, triggered by "the pull request merges".

## Part C — recommendation

### 1. Who builds and checks the hidden labels and the 30 live watches

Answer to the open question: the operator owns the bar, the rulings and a small tie-break sample. Blind reader sessions build the labels under decision 0176. A committed script computes the score. No session that writes matching code ever opens the held file. This is 0164, 0165 and 0176 reused, plus one addition: the operator reads a sample, which the vote pilot never had.

Stage 1 protocol (replay labels):

1. Operator exports 12 months of Birmingham to a local copy `docket_pilot_watches` with `scripts/pilot_snapshot.py` (about 10 minutes).
2. Meetings get the class of 0165 unchanged. The replay runs all meetings in publication order; only `held_out` meetings are scored. `tuning` meetings are for building. `reserve` is kept for one re-measurement.
3. The watch set is fixed first: about 60 watches across the six types, half visible (`tuning`, committed) and half hidden (in the run directory). The author draws them from tuning meetings and from city sources, never from held meetings.
4. Conventions file (what counts as a "mention" per watch type) committed with its hash before any held row is read.
5. Labelling runs item by item, not alert by alert, so recall does not depend on the matcher: two fresh reader subagents per batch read each held item and record which watches it mentions; a third reads the differences. Readings are written to the run directory and hashed; the hash is committed.
6. For false alarms, every alert the matcher raises that the labels lack is judged in a mixed table of alerts, known positives and random negatives, so readers cannot tell which rows the program proposed.
7. Operator sample: all rows the third reader could not settle, plus 40 random agreed rows. About 30 to 45 minutes, once.
8. Score: `scripts/watch_replay.py score --labels <private path>` prints recall and false-alarm rate overall and per watch type, with the 20-row minimum per type. Rules are fixed at a named commit first; no retuning after.

Operator total for Stage 1: about one hour plus two rulings.

Stage 3 protocol (30 live watches):

- The 30 watches need not be secret: future meetings cannot be tuned on. Commit the list. Include watches expected to fire and watches expected to stay silent.
- The expected-mention ledger is the independent part. Weekly, the operator runs one export line (about 5 minutes); blind readers label it against the 30 watches; a committed script compares the ledger with the send log.
- Only the operator can do the inbox work: create the three mailboxes, check placement and rendering, click unsubscribe once per provider. About 15 minutes a week.
- One problem with the spec as written: a minutes-against-OCR disagreement may not occur in 2 to 4 weeks. Measure correction triggering in the Stage 1 replay on historical disagreements, and have Stage 3 check only that agreeing minutes send no duplicate.

Both measurements must run on the operator's machine. A cloud session has no run directory.

### 2. The sequence of plans

"Parallel" below means order-independent. `AGENTS.md` allows one factory run at a time, so the real overlap is between factory runs and the operator's waiting periods.

| # | Slug | Delivers | Needs | Milestones |
| --- | --- | --- | --- | --- |
| 1 | `public-forms-are-safe-to-open` | Rate limits, CSRF, start refusal on placeholder secret, security headers | nothing | 4-5 |
| 2 | `watch-replay-is-scored-blind` | Local copy, classes, conventions, scoring script, tuning labels, hidden labels | nothing; operator export | 5-6 |
| 3 | `an-address-shows-its-district` | Address to district page; Stage 2 on 300 addresses | GIS files fetched at authoring | 4-5 |
| 4 | `docket-sends-each-email-once` | Provider adapter, send log, unsubscribe, bounce suppression, footer | provider decision | 4-5 |
| 5 | `a-reader-signs-in-by-email-link` | Sign-up, magic link, double opt-in, expiry, privacy and terms pages; behind a flag | 1, 4 | 5-6 |
| 6 | `a-watch-on-a-member-or-topic-finds-its-items` | Two matchers with tuning scores | 2 | 4-5 |
| 7 | `a-watch-on-a-street-or-neighborhood-finds-its-items` | Two matchers with tuning scores | 2 | 4-5 |
| 8 | `a-watch-on-a-payee-finds-its-items` | Bounded payee matching, payee page | 2; the riskiest, so last | 5-6 |
| 9 | `a-watched-item-sends-one-alert` | Morning alert, weekly digest, vote correction rule | 4, 5, 6 | 5-6 |
| 10 | `watch-replay-meets-the-bar` | Rules fixed, one held score, operator ruling | 6-9 | 2-3 |
| 11 | `thirty-watches-run-on-production` | Stage 3 scripts, weekly ledger, final report | 10, deploy | 3 |

Plans 1, 2, 3 and 4 depend on nothing and can go in any order. Plans 6, 7 and 8 are independent of each other. Plan 2 comes before any matcher, which settles "before Milestone 2 begins".

Operator steps are gathered into one runbook, `docs/runbooks/reader-accounts-operator-steps.md`, with three sittings:
- Sitting A, day one, because of lead times: email provider account and DNS records, Turnstile keys, PO Box, three test mailboxes, volume to 5 GB, the production export.
- Sitting B, after plan 9 merges: Railway variables, Cloudflare cache rule, deploy with the flag off, then on for operator addresses only.
- Sitting C, weekly during Stage 3: the export line and the inbox checks.

### 3. Rules for these plans, from what went wrong before

1. Settle the six open to-dos as decisions before `/cycle-plan`, and append the answers to the goal. Otherwise the run stops with questions.
2. Keep each plan to 6 milestones or fewer. Eight back to back is the longest run measured.
3. No milestone's acceptance or Progress text contains a production read, a deploy, a DNS or provider step, or a secret.
4. Where real rows are needed, cut two milestones with the operator's run between, and name the saved output by path.
5. The author fetches every outside fact (GIS files, provider documentation, city pages) at authoring and commits the script or the whole source file. No milestone goes looking.
6. Build the measurement first, and record the before number, as `search-finds-what-was-said` did.
7. Keep the 12-month replay out of `./tools/verify`. State verify's time before and after in each plan.
8. Everything ships behind a flag that is off in production, so a merge never opens sign-up.
9. Every operator gate has a written default, so a run does not wait.
10. Do not bring an outside review while a run is in flight; revise between runs.
11. One verify at a time per checkout, and merge plans one at a time: `docs/DEBT.md` conflicts when `main` moves.
12. Do not record a debt as paid, or a fault as fixed, on a check narrower than the claim.

