# Every entry on the coming-up page shows its own date

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

The page at `/al/<slug>/coming-up/` (only Birmingham has one) lists what a city has ahead of it in the next 60 days: meetings, scheduled public hearings, and neighborhood association meetings, grouped under one heading per day. Today the day is printed once, in that heading, and each entry under it prints only its clock time. On production on 2026-12-29 the Birmingham neighborhood view (`?kind=neighborhood`) held 193 entries over 34 days, 14 of them under one heading on the busiest day. The operator, reading it on a phone, said it is hard to know the date with so many on one day: a reader who has scrolled past a day's heading no longer knows which day the entry in front of him is on, and has to scroll back and hope not to miss the heading.

After this work every entry says its own day. The line at the head of each entry, which today holds the label and the time, holds a short date beside the time: "Tue, Jan 5 · 6:00 p.m.", or "Tue, Nov 17 · 9:30 a.m. to 12:00 p.m." when the source gives an end. An entry with no start time (every hearing, a neighborhood meeting whose schedule row gives no time, a meeting whose stored row has no start time), which today prints nothing there at all, prints its date alone: "Tue, Nov 24". This holds for all three kinds of entry, for a cancelled one, inside and outside a day's folded block of neighborhood meetings, and under each of the page's filters. The day headings stay exactly as they are, and so do which entries are listed, their order, and the calendar feed.

How to see it working: the tests in `tests/web/test_coming_up_page.py` that read each entry's `<time>` element fail before the change and pass after it, and a removal check (defined under Context) shows that each rule of the new line is held by a test. After the operator deploys, `curl -s 'https://docket.pub/al/birmingham/coming-up/?kind=neighborhood'` shows in every `<article class="cu-entry">` a `<time>` whose text begins with the entry's short date, and the operator sees it on a phone.

## Progress

- [x] (2026-12-30 19:23Z) M1: on `/al/<slug>/coming-up/` the head line of every entry holds one `<time>` element whose text begins with the entry's short date ("Tue, Nov 17"), followed for an entry with a start time by " · " and the clock time it prints today, with `datetime` the start for a timed entry and the date for an untimed one; tests in `tests/web/test_coming_up_page.py` fail without it and a removal check holds each rule; `docs/specs/coming-up.md` and the template's own comment say so; the decision is recorded under `docs/decisions/`; and `docs/DEBT.md` gains the row that lists the operator's steps after the merge.

## Surprises & Discoveries

As authored on 2026-12-30, nothing has been executed, so no milestone has a discovery to record. Two observations from the authoring itself are kept here because a session would otherwise meet them unprepared.

- Observation (authoring, 2026-12-30): the worktree has no `.env`, and `tools/test-db` still builds its throwaway database, so the by-hand test lines under Concrete Steps work as written.
  Evidence: `ls .env` printed "No such file or directory"; the by-hand line under Concrete Steps, run on the unchanged tree, printed `exit 0` and `116 passed, 1 warning in 24.66s`.

- Observation (authoring, 2026-12-30): rendered through Flask's test client on a throwaway database holding no seeded row, on the real day, the neighborhood view held 193 articles and 193 `<time>` elements, each a clock time with no date, which is the state the operator described.
  Evidence: the render line under Concrete Steps printed `193 time elements in 193 articles` and, first, `<time class="cu-time t-mono" datetime="2027-01-01T16:00:00-06:00">4:00 p.m.</time>`.

- Observation (M1, 2026-12-30): nothing in the milestone went other than the plan expected. Each line Concrete Steps marks "expected, not yet observed" was then observed as written (`11 failed, 109 passed`; `120 passed`; the removal check's header, `77 passed` baseline, fifteen `failed` lines and `As the file expects.`), and no removal survived, so no assertion was added after the failing commit.
  Evidence: the four "M1," entries under Artifacts and Notes.

- Observation (M1, 2026-12-30): the pass totals of the closing `./tools/verify` were not read, so the plan's expectation that the fast tiers print 5449 passed is neither confirmed nor refuted by this session.
  Evidence: the session kept the last eleven lines of the run, which hold each check's `ok` line and no pytest total for the fast tiers.

## Decision Log

- Decision: the clock keeps the page's existing wording, "6:00 p.m.", and the goal's "6:00 PM" is read as the shape of the line and not its letters. The line reads "Tue, Jan 5 · 6:00 p.m.".
  Rationale: the `clock` macro in `src/docket/web/templates/coming_up.html` prints "a.m." and "p.m.", five existing assertions and `docs/specs/coming-up.md` pin that form, and the neighborhood schedule the city prints uses it too. Restyling the clock is a separate choice nobody asked for.
  Date/Author: 2026-12-30, Claude (authoring), from the scope brief.

- Decision: the short date is the abbreviated weekday, a comma, the abbreviated month and the day of the month with no leading zero, and no year: Python's `strftime('%a, %b %-d')`, "Tue, Jan 5".
  Rationale: the window is 60 days, so a month and a day name one day in it, and the day heading above carries the year. A year on each of 193 lines would lengthen a line that has to fit a phone.
  Date/Author: 2026-12-30, Claude (authoring), from the scope brief.

- Decision: one `<time>` element per entry, in the place the time has today (after the labels, before the title), holding the date and then the time as text. For a timed entry its `datetime` attribute stays the start's ISO datetime; for an untimed entry it is the date, `YYYY-MM-DD`. No second element, and no inner element around the date.
  Rationale: the goal allows "the same `<time>` element or one beside it"; one element keeps the existing order test (`span`, `time`, `h3`, `ul`) true and gives the untimed entry a machine-readable date it lacks today. HTML accepts both a date and a datetime in the attribute. An inner `<span>` would exist only to be styled, and this plan styles nothing (next entry).
  Date/Author: 2026-12-30, Claude (authoring).

- Decision: `src/docket/web/static/css/coming_up.css` is not changed.
  Rationale: `.cu-time` (13 pixels, monospaced by the `t-mono` class) already styles the element, and `.cu-entry-head` is a wrapping flex row, so a longer `<time>` wraps under the label when it does not fit beside it. The longest line a neighborhood entry can print, "Wed, Jan 27 · 12:00 p.m.", is 24 characters; the longest any entry prints is the timed range, about 37. A milestone session has no browser, so a rule added for the look would be a rule nobody observed and no test holds. The look on a phone is the operator's step after the deploy; if a line wraps badly there, that is a new, small change with something observed behind it.
  Date/Author: 2026-12-30, Claude (authoring).

- Decision: the date is printed from `entry.on`, the field the service already computes, for timed and untimed entries alike. Nothing under `src/docket/services/` changes.
  Rationale: the day heading is built from `entry.on`, so the line and the heading cannot disagree. For every entry the service makes, `entry.on` is the Chicago date of `entry.starts_at` when there is a start (`_meeting_entry`, `_neighborhood_entry` and `_calendar_events` in `src/docket/services/coming_up.py` each derive one from the other), so no test can tell `entry.on` from `entry.starts_at.date()` on a timed entry, and no removal is written for that difference.
  Date/Author: 2026-12-30, Claude (authoring).

- Decision (operator's, carried in the goal): the calendar feeds do not change, and the day heading is not made sticky.
  Rationale: the operator chose the date on each entry over a heading that stays on screen, on 2026-12-30 ("yes, i think 1 is the better option"). A calendar program shows an event's date itself.
  Date/Author: 2026-12-30, Darrell Nance (operator), recorded by Claude.

- Decision: one milestone.
  Rationale: one template macro, one test file, one spec bullet, one decision record, one debt row and one removals file fit a session, and no part is verifiable without the others: the template change turns six existing tests red until they are restated.
  Date/Author: 2026-12-30, Claude (authoring).

- Decision: the milestone writes a decision record, and takes its number and the debt row's id by rule at the time, not from this plan.
  Rationale: without a record a later agent could take the date on each entry for a repeat of the heading and remove it, or "correct" the clock to AM and PM. Numbers go stale while a plan waits (`D70` in `docs/DEBT.md`), so Plan of Work gives the commands that find the next free ones and no figure.
  Date/Author: 2026-12-30, Claude (authoring).

- Decision: the M1 session made the starting `./tools/verify` run and did not read it from the plan.
  Rationale: `skills/plan-execute/SKILL.md` allows the starting run to be read from the plan only when the plan names the commit a passing run was made on; the authoring baseline under Artifacts and Notes names no commit. Run on `a70b17ae` with `git status --short` printing nothing, before any edit, it ended `verify: 113s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 113s.`, exit 0 (fast tiers 50 s, integration 29 s).
  Date/Author: 2026-12-30, Claude (M1 session).

- Decision: the decision record is `0177` and the debt row is `D290`.
  Rationale: taken by the two commands of Plan of Work on 2026-12-30 after `git fetch origin` (exit 0), over 25 refs: the first printed `0176`, the highest decision number on any ref, and the second `289`, the highest `Dn` mentioned in `docs/DEBT.md` on any ref. This branch's own highest were `0174` and `D286`; the numbers between are spent on other refs and are passed over (`D70`).
  Date/Author: 2026-12-30, Claude (M1 session).

- Decision: the new parametrized test checks "more than 100 articles" on the unfiltered page and the neighborhood page only, and "at least one inside a `<details>` and one outside" on the unfiltered page only, as Plan of Work words it; the `?kind=meeting` and `?kind=hearing` cases assert at least one article.
  Rationale: the seeded day gives the meeting and hearing views a handful of articles each, and a filtered view holds one side of the fold alone.
  Date/Author: 2026-12-30, Claude (M1 session).

- Decision: review record. After M1: on `/al/<slug>/coming-up/` the head line of every entry holds one `<..., three fresh reviewers (correctness, scope against the plan, data honesty) read the range e0313584041d48e7efc3c37058b15b4cd3ffea5c..13c1f0eddf1311dd45ea507c22acbae9f77772dd, each told to refute. Counts: 0 severe, 1 important, 0 minor.
  important: D290 step 2 (the two grep counts equal) cannot fail: it printed the same before the change (correctness lens; also the data-honesty lens, as minor, "D290 step (2), the operator's post-deploy count check, passes on the undeployed page too") (docs/DEBT.md:196): The post-deploy check the debt row hands the operator, `curl .../coming-up/?kind=neighborhood | grep -c '<time class="cu-time'` against `grep -c '<article class="cu-entry"'`, 'the two counts equal', is meant to show the deploy took. It does not distinguish the new template from the old one. The old template already printed `<time class="cu-time t-mono" ...>` for every entry with a start, and every association in the checked-in Birmingham schedule has a time, so every neighborhood entry was timed and the counts were already equal (193 and 193) before this plan. An undeployed or failed deploy passes step 2. The plan's own recorded evidence for the row (Artifacts and Notes, line 338: both greps printed 193 on a local render) has the same weakness: it would have printed 193 and 193 on the commit before the template change; evidence: Ran `PYTHONPATH=src venv/bin/python -c` calling `neighborhood_schedule.get_schedule('birmingham')` and `occurrences(s, t, t+60d)`: printed `2026-12-29 193 0`, `2026-12-30 193 0`, `2027-01-15 202 0` (occurrences, of them with association.time None) and `0 99` (associations with no time, of all). Ran `git show e0313584:src/docket/web/templates/coming_up.html | grep -c '<time class="cu-time'`: printed `1`, the old line being `{%- if entry.starts_at %} <time class="cu-time t-mono" ...` per the diff, so the grep pattern matched the old markup for every timed entry.
  Declined: Locale trap in `strftime('%a, %b %-d')`: grep for setlocale/LC_ALL/LC_TIME under src/ found nothing, so the process stays in the C locale, and the day heading already uses the same `%-d` on the same Linux deployment (plan line 356).; The entry's short date (from `entry.on`) could disagree with its `datetime` attribute (from `starts_at`): in src/docket/services/coming_up.py every constructor derives one from the other (`on = starts_at.date()` in Chicago time for calendar events, `datetime.combine(on, ...)` for rows and neighborhood entries), and the new test asserts `when['datetime'].startswith(entry.on.isoformat())` for every article.; The new parametrized test could pass vacuously on an empty page: it asserts `read >= 1` on every path, `read > 100` on the full and neighborhood views and folded/unfolded both present on the full page, and I ran the file on my own database: `77 passed`.; The test's own `clock` helper could diverge from the template macro at noon or midnight: `hour % 12 or 12` with `a.m.` below 12 matches `%-I` and the macro's `hour < 12`, and the seeded '9:30 a.m. to 12:00 p.m.' literal test pins the noon case independently.; The test re-derives the expected text with the same strftime as the template and so could not fail: `_short` builds the day with `day.day`, not `%-d`, and seven tests pin literal strings ('Tue, Nov 17 · 9:30 a.m. to 12:00 p.m.', 'Tue, Dec 8', 'Wed, Mar 3 · 5:30 p.m.'); the removals file's weekday, leading-zero, month and year removals each failed tests per the plan's recorded run (not rerun by me).; An event ending after midnight would print an end clock under the start's date with no day: this is the pre-existing behaviour of the `to` clause, unchanged by the range, and the date printed is the start's, which is correct.; Jinja whitespace control could glue the `<time>` to the Cancelled badge or drop it: the tests assert exactly one `<time>` whose parent is `p.cu-entry-head` for every article including cancelled ones, and they pass.; Other consumers of the old 'no <time> for an untimed entry' shape: grep for `cu-time` across src, tests and docs/specs found only the template, the stylesheet, the removals file and the spec, and the feed is built by the route, not from this markup.; Work the plan did not ask for: declined, because `git diff --stat` over the range lists seven files (the template, the page's test file, the spec, decision 0177, DEBT.md, the removals file, the plan) and each is named in Plan of Work; the template diff is the one prescribed `<time>` line plus the one prescribed comment sentence.; Service, route, feed, stylesheet or seed touched: declined, because `git diff --stat origin/main -- src/docket/web/ics.py src/docket/services/coming_up.py src/docket/web/public.py src/docket/web/static/css/coming_up.css tests/web/test_coming_up_feed.py tests/unit/test_ics.py tests/support/coming_up_seed.py` printed nothing at HEAD (merge-base with origin/main is the range's base, e0313584).; The plan's `120 passed` is unsupported: declined, because I ran the page's and the feed's test files at HEAD on my own database (`--suffix scope`) and the last line was `120 passed, 1 warning in 22.54s`.; The tests-first claim (eleven failing at 7f27fe93, before the template) is unsupported: declined on structural evidence only, since I did not check out that commit: `git diff e0313584 7f27fe93 --stat -- src` printed nothing and the template at 7f27fe93 has 0 occurrences of `entry.on.strftime`, while `git diff 7f27fe93 13c1f0ed --stat -- tests/web/test_coming_up_page.py` printed nothing, so the test file that passes at HEAD is the one committed against the old template, and 7f27fe93 precedes 2f459bd7 in the log.; The removal-check record is unsupported: declined in part, because the recorded header's `sha256 757db53cb6ce` and `commit 5dcc437d9258` match `sha256sum` of the committed m1.json and `git rev-parse 5dcc437d`, the file holds fifteen removals in the order Plan of Work lists the rules, and `git diff 5dcc437d HEAD --stat -- tests/removals src tests` printed nothing; I did not rerun `tools/removal-check` itself (it builds a temporary tree and database beyond the one database I was allowed to create), so the `15 failed, 0 survived` line and the per-removal failure counts are not reproduced by me.; The four acceptance greps are unsupported at the committed tree (the plan observed them on a working tree): declined, because at HEAD they printed 0, 1, 1, 1 as the plan requires.; Decision 0177 and debt id D290 taken wrongly: declined, because the plan's two loops over 25 refs, excluding this branch, printed `0176` and `289`, as the Decision Log records; D290 is the last row of the register (line 196, followed by `## Details`).; Decision record off format: declined, because 0177 has exactly the four fields of docs/decisions/DECISION_FORMAT.md (Decision, Rationale, Date, Status accepted) and the content Plan of Work lists (operator's observation, sticky heading declined, no year, clock wording).; Restated tests short of the plan: declined, because the diff shows all seven restated with the literal texts and `datetime` values of Plan of Work, the rename to `test_an_entry_with_no_time_prints_its_date_alone`, `_short`, the four-case parametrized test with its heading, parent, text, datetime and count assertions, and the docstring naming the plan by slug.; The M1 session's narrowing of `more than 100` and folded/unfolded assertions is a scope cut: declined, because Plan of Work words those assertions for exactly those pages and the Decision Log records the reading.; Progress entry reworded or a commit without the plan file: declined, because the diff of the plan between a70b17ae and 13c1f0ed changes the Progress line only from `- [ ]` to `- [x] (2026-12-30 19:23Z)`, and `git show --stat` of each of the six commits lists the plan file.; The closing verify's pass totals (5449 expected) are not evidenced: declined, because the plan requires only the final `all 7 checks passed` line and exit 0 for acceptance and a Surprises entry already states the totals were not read; I did not rerun `./tools/verify`, so its recorded 113 s result is not reproduced by me.; The spec writes `<time class="cu-time">` while the template's class is `cu-time t-mono`: declined, because Plan of Work dictates that exact spec text.; Another document still states the old rule: declined, because a grep for 'nothing in its place', 'the time when there is one' and the old test's name across docs/specs, docs/birmingham, docs/runbooks, docs/decisions, src, tests (outside tests/removals), content, AGENTS.md and ARCHITECTURE.md printed nothing.; The new date could disagree with the day heading or the source: refuted, the template prints `entry.on`, the same field the heading is built from, and `_meeting_entry`, `_hearing_entry` and `_neighborhood_entry` in src/docket/services/coming_up.py each derive `starts_at` from `on` (or `on` from the Chicago date of `starts_at`); the new parametrized test asserts the heading, the short date and the `datetime` prefix all agree for every article under all four filters, and my run printed `120 passed`.; An untimed entry might now print an invented time: refuted, the clock is still inside `{% if entry.starts_at %}`, the test asserts no '·', 'a.m.' or 'p.m.' for the three seeded untimed entries, and removals 011, 012 and 014 each failed tests in my rerun of the removal check.; A hearing's date, which docket.pub reads from resolution text, is now printed per entry without saying it is derived: declined, the same date was already the day heading, the source link and the `cu-nosource` sentence are untouched by the diff, and the page's 'Where these dates come from' paragraph still states how hearing dates are read; no new fact is shown, only the existing day repeated.; A carried 2027 neighborhood date now prints a date with no year and might hide that it is computed from the 2026 schedule: declined, the 2027 test still asserts the CARRIED detail line on that article beside the new `Wed, Mar 3 · 5:30 p.m.`, and the heading carries the year (decision recorded in the plan's Decision Log and 0177).; Rows could be dropped by the template change: refuted, the diff removes a conditional and adds none; my render printed equal counts (193 `<time>` in 193 articles on both the unfiltered and neighborhood views, 0 with a malformed `datetime`), and no service, route or feed file differs from origin/main (the plan's `git diff --stat origin/main -- ...` line printed nothing when I ran it).; The plan's recorded removal-check evidence might be overstated: refuted, I reran `tools/removal-check tests/removals/coming-up-entries-show-their-date/m1.json` on the clean tree at 13c1f0ed; it printed sha256 757db53cb6ce, `baseline 1 ok: 77 passed`, fifteen `failed` lines with counts 11, 7, 3, 4, 4, 11, 8, 11, 11, 9, 4, 4, 5, 9, 3 (the plan's figures exactly), and `15 tried: 15 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0.; The plan's claims that the ticking commit changes only the plan file and that the test file is unchanged since the failing commit: refuted as a concern, `git diff --stat af6eff5f 13c1f0ed` listed the plan file alone and `git diff --stat 7f27fe93 13c1f0ed -- tests/web/test_coming_up_page.py` printed nothing.; The plan reports verify totals it did not read: refuted, the Surprises entry says outright that the fast tiers' pass total was not read and the 5449 expectation is neither confirmed nor refuted; I did not rerun `./tools/verify` myself and state no result for it.; Decision number 0177 and debt id D290 might collide with numbers spent on other refs: not supported by what I could observe, the plan's two loops over local and remote refs now print 0177 and 290 (this branch's own), with one `0177` file and one `D290` row; I did not run `git fetch`, being read-only, so refs newer than the last fetch are unchecked.; The spec writes `<time class="cu-time">` while the template prints `class="cu-time t-mono"`: declined as not a data-honesty matter, the spec names the identifying class as it does for the badge spans and the plan's Interfaces section gives the full attribute.
  Rationale: the design's closing sequence writes the panel's findings into the plan so they are read with it, and halts before the pull request when a finding is severe.
  Date/Author: 2026-12-30, review panel (cycle-run), from the three panel reports.

## Outcomes & Retrospective

As authored on 2026-12-30, nothing has been executed and there is no outcome to report. The milestone session writes its entry beneath this sentence.

M1, 2026-12-30 (Claude, M1 session). Done and observed in the worktree: `entry_article` in `src/docket/web/templates/coming_up.html` prints one `<time class="cu-time t-mono">` for every entry, the short date and then, for a timed entry, " · " and the time, with `datetime` the start or the date; `tests/web/test_coming_up_page.py` states it in 77 tests (eleven of them failing on the commit before the template's, `7f27fe93`, and all passing after, `2f459bd7`); the removal check on `tests/removals/coming-up-entries-show-their-date/m1.json` ended `15 tried: 15 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`; `docs/specs/coming-up.md`, the template's comment, decision `0177` and debt row `D290` say so (`af6eff5f`). The closing `./tools/verify`, run on `af6eff5f` with a clean tree, printed `verify: 113s of the 480 s budget (AGENTS.md Commands).` and `verify: all 7 checks passed in 113s.`, exit 0; the commit that ticks M1 differs from that tree in this plan file alone. Every clause of Validation and Acceptance for M1 was run and is recorded under Artifacts and Notes; there is no carve-out. Not done, and no session's to do: the deploy of `docket-web` and the look on a phone, which are the operator's steps in `D290`. The service, the route, the feeds and the stylesheet are unchanged. This is the plan's only milestone; what remains is the closing stage (review, retrospective, the move to `plans/completed/`), which this session does not start.

Closing retrospective, 2026-12-30 (Claude, retro session, after the review record `75d7c83f`; the procedure is `skills/retro/SKILL.md`).

Purpose against outcome. The purpose was that every entry on `/al/<slug>/coming-up/` says its own day, in the head line, beside its time or alone, for every kind, cancelled or not, folded or not, under every filter, with the headings, the listing, the order and the feeds as they were. In the tree that is what M1 built and what the record shows: one template line, 77 tests of the page (eleven failing on `7f27fe93`, before the template's commit), fifteen removals each failing a test, and the feed's 43 tests, the service, the route and the stylesheet untouched. The plan was one milestone, executed in one session, with no split, no carve-out, no superseded decision and no second attempt; every "expected, not yet observed" line was then observed as written. Against `GOALS.md` the work is inside scope (a reader surface of Birmingham, nothing produced or stored, "Source or silence" kept: an untimed entry still prints no time).

Not achieved, and open. Nobody has seen the line on production or on a phone: the deploy of `docket-web` and the look are the operator's, in `docs/DEBT.md` row `D290`, whose trigger is the merge of this plan's pull request. The stylesheet was deliberately not changed, so a head line that wraps badly on a phone, if it does, is found there and is a new change.

Lifecycle steps (`plans/PLANS.md`, Lifecycle), as this pass found them. The durable behaviour is already in `docs/specs/coming-up.md` (section "The page", fifth bullet, and "Checking"), written by M1 in `af6eff5f`, and `docs/specs/index.md` lists that file; nothing more was to be reflected. The plan's durable decisions (the date on each entry and not a sticky heading, no year, the clock's wording, one element, printed from `on`, the feeds left alone) are already graduated as decision `0177`, by the same commit; the Decision Log's other entries are about this plan's own execution (one milestone, where the test's counts apply, the starting verify) and graduate nowhere. On 2026-12-30, after `git fetch origin` (exit 0), the two loops of Plan of Work run over every ref but this branch printed `0176` and `289`, so `0177` and `D290` were still this branch's alone.

Differences found, and where each went.

1. The review's important finding: step (2) of `D290`, the check meant to show the operator that the deploy took, could not fail. This pass reproduced it: the neighborhood view rendered through Flask's test client with the template of `e0313584` (the base) put in place of the tree's printed 193 for `grep -c '<article class="cu-entry"'` and 193 for `grep -c '<time class="cu-time'`, the same as the tree's own template. The authoring session had the fact in hand (its Surprises entry records `193 time elements in 193 articles` on the unchanged tree) and wrote the check anyway. Routed, as a correction to the row itself, to `docs/DEBT.md` `D290`, the one owner of the operator's steps: step (2) now counts the entries whose `<time>` begins with a short date (`grep -c '<time class="cu-time[^>]*>[A-Z][a-z][a-z], [A-Z][a-z][a-z] [0-9]'`), which printed 0 on the old template's render and 193 on the new, for both the neighborhood view and the unfiltered page, against 193 articles. The plan's own Artifacts entry that records 193 and 193 for the old step is left as written; it is true and proves less than it was meant to.

2. The rule behind difference 1 (an author runs an operator's after-the-deploy check on the unchanged tree and writes down what it prints there, so the check is known to tell before from after). No change; question 1 failed (will it recur?). A search of every plan under `plans/completed/` and `plans/active/` for a review finding of this kind about an operator's step found none but this one, and `skills/plan-author/SKILL.md` already asks that a case given to tell one rule from another be worked under both. If a second plan's review finds an operator check that passes before the change, that is the recurrence, and the owner would be the paragraph of `skills/plan-author/SKILL.md` on operator steps that follow the merge.

3. The closing `./tools/verify`'s pass totals were not read, so the plan's expectation of 5449 passed in the fast tiers is unconfirmed (M1's second Surprises entry). No change; question 2 failed (does it cost more than its fix?). Acceptance asks for the last line and exit 0, which were observed, and the four new tests are shown collected and passing by the by-hand line (`120 passed`) and the removal check's baseline (`77 passed`); a rule that every session read every tier's total would be carried by every later plan to settle a figure nothing depends on.

4. The review's declined notes (the spec writes `cu-time` where the class attribute is `cu-time t-mono`; an end after midnight prints under the start's date, as before this plan; the reviewers did not rerun `./tools/verify`). No change; each was declined in the review record with its reason, none is a difference between what the plan intended and what it did, and question 1 fails for each.

5. The two authoring observations (no `.env` in the worktree and `tools/test-db` works anyway; the page held 193 clock times and no dates) and the numbering by rule (`0177`, `D290`, passing over numbers spent on other refs). No change: each went as the plan and `D70` expected, so there is no difference to learn from.

Nothing was left undecided. This pass did not run `./tools/verify`; it changed one row of `docs/DEBT.md` and this file. What it ran is named above: the two renders, the three `grep -c` counts on each, `git fetch origin`, and the two numbering loops.

## Context and Orientation

docket.pub is a Flask site over PostgreSQL. Routes live in `src/docket/web/`, call functions in `src/docket/services/`, and render Jinja templates from `src/docket/web/templates/`. This work is in one template and its tests and documents.

The page. `public.coming_up_page` in `src/docket/web/public.py` answers `/al/<slug>/coming-up/`. It calls `coming_up.list_entries(municipality)` in `src/docket/services/coming_up.py`, narrows the result by `?kind=meeting`, `?kind=hearing` or `?kind=neighborhood` when the address carries one (these are the page's filters; a fourth link, "All", is the page with no parameter), groups the entries by day, and renders `src/docket/web/templates/coming_up.html`. The same list, unfiltered or narrowed, feeds the calendar file at `/al/<slug>/coming-up.ics`, written by `src/docket/web/ics.py`, and the hearings feed at `/al/<slug>/upcoming-hearings.rss`. Neither feed is touched here.

An entry is a `coming_up.Entry`, a frozen dataclass. The fields that matter here: `kind` (`meeting`, `hearing` or `neighborhood`); `uid`; `on`, a `datetime.date`, the entry's day, always present; `starts_at` and `ends_at`, datetimes in America/Chicago or `None`; `cancelled`. A hearing never has a `starts_at`. A neighborhood meeting has one unless its schedule row gives no time. A meeting has one unless it comes from a stored row whose `start_time` is NULL.

The template. `coming_up.html` holds two macros and the page. `clock(moment)` prints a time as "9:30 a.m." or "3:30 p.m.". `entry_article(entry)` prints one entry as an `<article class="cu-entry">`; the page calls it in two places, once for a day's meetings and hearings and once inside `<details class="cu-neighborhood">` for the day's neighborhood meetings, so one edit to the macro reaches every entry under every filter. Each day is a `<section class="cu-day">` headed by `<h2 class="cu-day-h">` holding `day.on.strftime('%A, %B %-d, %Y')`, "Tuesday, November 17, 2026". The head line of an entry is, as the tree stands:

    <p class="cu-entry-head">
        <span class="cu-badge cu-badge--{{ entry.badge }}">{{ entry.badge_label }}</span>
        {%- if entry.cancelled %}
        <span class="cu-badge cu-badge--cancelled">Cancelled</span>
        {%- endif %}
        {%- if entry.starts_at %}
        <time class="cu-time t-mono" datetime="{{ entry.starts_at.isoformat() }}">{{ clock(entry.starts_at) }}{% if entry.ends_at %} to {{ clock(entry.ends_at) }}{% endif %}</time>
        {%- endif %}
    </p>

So a timed entry prints its clock time and an untimed entry prints no `<time>` at all. No other template uses the macro or the classes `cu-time` and `cu-entry-head` (searched across `src`, `docs`, `tests`, `content`, `skills` and `tools` on 2026-12-30: the only hits are this template and two rules of `src/docket/web/static/css/coming_up.css`). The removals files of an earlier plan, under `tests/removals/birmingham-neighborhood-dates-in-2027/`, quote other lines of this template; a removals file is a record of the commit that added it and is not updated to follow the code, so they are left alone.

The tests. `tests/web/test_coming_up_page.py` holds 73 tests of the page's markup, read with BeautifulSoup. An autouse fixture sets the service's day to 2026-11-16 (`seed.TODAY`), and the `seeded` fixture stores, through `tests/support/coming_up_seed.py`: a council meeting on Tuesday 2026-11-17 that both sources list, 9:30 a.m. to 12:00 p.m. (`seeded.council`); one on Tuesday 2026-12-01 the calendar calls cancelled, 9:30 a.m. with no end (`seeded.off`); a meeting row on Tuesday 2026-12-08 with no start time (`seeded.untimed`); a zoning hearing set for Tuesday 2026-11-24 (`seeded.zoning`); and a weed-lot hearing set for Tuesday 2026-11-17 (`seeded.weeds`). Beside them the page holds more than a hundred neighborhood meetings computed from the checked-in schedule under `content/coming-up/birmingham/`, among them Acipco-Finley on Wednesday 2026-12-02 at 5:30 p.m. The helper `_text(node)` returns a node's text with every run of whitespace made one space, `_article(page, uid)` returns the one article with that uid, and `_listed()` returns the service's entries for the fixed day. `tests/web/test_coming_up_feed.py` (43 tests) holds the feed's tests and is not edited; it is run to show the feed is as it was.

Seven existing tests in the page's file assert today's `<time>` and are restated, not left, because the change makes six of them fail and makes the seventh worth a new assertion. Five assert the element's text exactly: `test_a_timed_meeting_prints_its_time_its_title_and_its_links_in_order` ("9:30 a.m. to 12:00 p.m."), `test_a_meeting_with_a_start_and_no_end_prints_the_start_alone` ("9:30 a.m."), `test_an_afternoon_time_reads_p_m` ("3:30 p.m.", a committee event on Monday 2026-11-23), `test_a_meeting_the_calendar_calls_cancelled_is_one_article_marked_cancelled_with_the_source_named` ("9:30 a.m."), and `test_a_neighborhood_article_carries_the_schedule_pdf_and_the_association_name` ("5:30 p.m."). One, `test_an_entry_with_no_time_has_no_time_element`, asserts that an untimed entry has no `<time>`. The seventh, `test_a_2027_day_lists_neighborhood_meetings_and_says_which_schedule_they_come_from`, sets the day to 2027-03-01 and reads Acipco-Finley's meeting of Wednesday 2027-03-03; it does not read the `<time>` today and gains one assertion, so that a date in a second year is shown to print with no year. `test_the_label_comes_first_in_the_article_then_the_time_then_the_title` asserts the order `span`, `time`, `h3`, `ul` on the council meeting and stays true unchanged.

Terms. A removal check is this repository's way of showing that a test holds a rule: `tools/removal-check <file>` reads a JSON file that names tests and lists removals, each an exact piece of a file's text and what replaces it, applies each removal alone to a temporary copy of the tree, runs the tests, and reports for each whether a test `failed` (the rule is held) or every test passed (`survived`: nothing holds it). It never writes the working tree. Its contract is `docs/capabilities/removal-check.md` and the file's keys are in `docs/specs/operations.md` under "The removals file and the lines". The throwaway database is the disposable PostgreSQL database `tools/test-db` builds from the migrations; bare `pytest` is refused by `tests/conftest.py` on any database not named `docket_test_*`, so a test file is run by hand only through the line under Concrete Steps. The operator is the one person who runs this project; he alone deploys.

Principles that bear on this (`docs/PRINCIPLES.md`). "Source or silence": a value the source does not give is absent and never filled in. The date printed here is `entry.on`, which every entry has from its source; an untimed entry still prints no time, and nothing is invented. "One owner per fact": `docs/specs/coming-up.md` owns what the page shows, so the spec is edited and nothing else restates it.

Documents that state the old rule. `docs/specs/coming-up.md`, section "The page", fifth bullet: "the time when there is one ("9:30 a.m.", or "9:30 a.m. to 12:00 p.m." with an end; nothing in its place when there is none)". This is the only prose statement of the rule (the words "the time when there is one" and "nothing in its place" were searched for across `docs/specs`, `docs/birmingham`, `docs/runbooks`, `docs/decisions`, `src`, `tests`, `content`, `AGENTS.md` and `ARCHITECTURE.md` on 2026-12-30). It is an edit. Two other sentences of the spec are true before and after and are left alone: "There is no time." of a hearing entry, and "The time is the date and `time`." of a neighborhood entry; both describe the entry's fields, which do not change. The comment at the top of `coming_up.html` says the page prints "a time ... the source does not give" as absent; it stays true, and one sentence is added to it. `docs/birmingham/06-reader-surfaces.md` describes the page in one table row that names no time or date on an entry; it is left alone.

Debt rows passed by (`docs/DEBT.md`; each file this plan edits was searched for there by path and by bare name on 2026-12-30). For `coming_up.html`: `D156` (no holiday note on a neighborhood entry), not tripped, its trigger being "A city-published holiday list is found, or a reader reports a listed meeting that was not held on a holiday"; `D165` (the feeds do not say the hearing list can be short), not tripped, "The next change to either feed's channel text ... or to stage 3c's log line, or a reader or the operator reports a hearing the page lacks"; `D167` (an unknown calendar status is labelled Cancelled), not tripped, "A calendar event with a status other than `active`, `cancelled` or `canceled` is stored, or `D159`'s trigger". For `docs/specs/coming-up.md`: `D158`, "A reader or the operator reports a missing, stale, or doubled hearing"; `D168`, "The next change to that template or to `ics._description`" (the template is the hearings feed's, not this page's); `D280`, a new schedule, a stale `no_later_schedule_on`, or a reader's report; `D282`, a schedule with a sparse row or "the next change to `scripts/coming_up_reading_sheet.py`"; none tripped. No row names `tests/web/test_coming_up_page.py` or `coming_up.css`. This plan pays no row and trips none. `D70` governs how the new row's id and the decision's number are taken (Plan of Work).

Work in flight. `plans/active/` holds one other file, `birmingham-vote-links-stop-the-damage.md`, a finished plan awaiting its closing retrospective (`D283`); it touches none of these files. Four pull requests were open on 2026-12-30 (#235, #237, #240, #241), all on vote linking or runbook records.

## Plan of Work

The milestone is M1, and it is the whole plan. Its scope: the head line of every entry on the coming-up page carries the entry's short date. At its end the template prints one `<time>` per entry as described below, the page's tests state it, a committed removals file shows each rule held, the spec and the template's comment say what the line holds, a decision record says why, and the debt register lists what the operator does after the merge. The work is in this order, and every commit also changes this plan file (decision `0037`: the milestone judge refuses a session with a commit that does not).

First the tests, committed failing. In `tests/web/test_coming_up_page.py`:

Add one helper beside `_norm`, `_short(day)`, returning `f"{day:%a}, {day:%b} {day.day}"` (the short date, built without the platform's `%-d`).

Add one test function, parametrized over the four addresses of the page (`PAGE`, `PAGE + "?kind=meeting"`, `PAGE + "?kind=hearing"`, `PAGE + "?kind=neighborhood"`), named `test_every_article_prints_the_short_date_of_its_own_day_and_then_its_time`, using the `seeded` fixture. For each `section.cu-day` of the page and each `article[data-entry-uid]` in it, with `entry` the service's entry of that uid (`_listed()`): the article holds exactly one `<time>`, and it is inside the article's `p.cu-entry-head`; the section's `<h2>` text is the long date of `entry.on` (so the short date is checked against the day the article sits under); the element's text, through `_text`, is `_short(entry.on)` alone when `entry.starts_at` is `None`, and otherwise `_short(entry.on)`, then " · ", then the clock of the start, then " to " and the clock of the end when there is one, the clock computed in the test as the hour without a leading zero, a colon, two digits of minutes, a space, and "a.m." before noon or "p.m." from noon; its `datetime` attribute is `entry.starts_at.isoformat()` when there is a start and `entry.on.isoformat()` when there is none, and in both cases begins with `entry.on.isoformat()`. The function also asserts that the page held at least one article, that the unfiltered page and the neighborhood page each held more than 100, and that on the unfiltered page at least one article read was inside a `<details>` and at least one outside. The four cases are four collected tests.

Restate the seven tests named in Context with the literal texts below, each worked by hand from the seeded day (weekdays checked with Python at authoring: 2026-11-17, 2026-11-24, 2026-12-01 and 2026-12-08 are Tuesdays, 2026-11-23 a Monday, 2026-12-02 and 2027-03-03 Wednesdays):

- the timed council meeting: text "Tue, Nov 17 · 9:30 a.m. to 12:00 p.m.", `datetime` "2026-11-17T09:30:00-06:00" (the attribute assertion is there already);
- the meeting with a start and no end: "Tue, Dec 1 · 9:30 a.m.";
- the afternoon committee event: "Mon, Nov 23 · 3:30 p.m.";
- the cancelled meeting: "Tue, Dec 1 · 9:30 a.m.";
- the Acipco-Finley article of 2026-12-02: "Wed, Dec 2 · 5:30 p.m.";
- `test_an_entry_with_no_time_has_no_time_element` is renamed `test_an_entry_with_no_time_prints_its_date_alone` and asserts, for `seeded.untimed`, `seeded.zoning` and `seeded.weeds` in turn, exactly one `<time>` whose text is "Tue, Dec 8", "Tue, Nov 24" and "Tue, Nov 17" and whose `datetime` is "2026-12-08", "2026-11-24" and "2026-11-17"; that none of the three texts contains "·", "a.m." or "p.m."; and, in place of its last loop, that every article of the page has exactly one `<time>`;
- the 2027 test gains, for the article `na-acipco-finley-20270303@docket.pub`: text "Wed, Mar 3 · 5:30 p.m." and `datetime` "2027-03-03T17:30:00-06:00".

Update the module docstring's last paragraph to name this plan by its slug (plan `coming-up-entries-show-their-date`, M1), never by a path. Run the page's file by the line under Concrete Steps and record the result in this plan: expected, eleven tests fail (the four new cases and the seven restated) and 66 pass. Commit the test file and the plan together.

Then the template. In `src/docket/web/templates/coming_up.html`, in the macro `entry_article`, replace the three lines from `{%- if entry.starts_at %}` through the `{%- endif %}` that follows the `<time>` line with this one line, at the same indentation:

    <time class="cu-time t-mono" datetime="{{ entry.starts_at.isoformat() if entry.starts_at else entry.on.isoformat() }}">{{ entry.on.strftime('%a, %b %-d') }}{% if entry.starts_at %} · {{ clock(entry.starts_at) }}{% if entry.ends_at %} to {{ clock(entry.ends_at) }}{% endif %}{% endif %}</time>

The separator is a space, a middle dot (U+00B7, the character the template's subscribe block already uses), and a space. In the comment at the top of the file, after the sentence that ends "(docs/PRINCIPLES.md, source or silence).", add: "Each entry's head line prints the entry's own day in short form before its time, and the day alone when it has no time, so a reader who has scrolled past the day's heading still knows the day (plan coming-up-entries-show-their-date)." Run the page's file and the feed's file; expected, 120 pass. Commit with the plan.

Then the removal check. Write `tests/removals/coming-up-entries-show-their-date/m1.json` with `"tests": ["tests/web/test_coming_up_page.py"]` and one removal for each rule below, every one in `src/docket/web/templates/coming_up.html`, each `find` copied from the file exactly and occurring once in it (several removals may share one `find`; each is applied alone). The rules: the date is dropped from the line (the `{{ entry.on.strftime(...) }}` expression replaced by nothing); the date is dropped for one kind, three removals, the expression wrapped in `{% if entry.kind != 'meeting' %}`, then `'hearing'`, then `'neighborhood'`; the date is dropped for a cancelled entry (wrapped in `{% if not entry.cancelled %}`); the weekday is dropped (`'%b %-d'`); the day gains a leading zero (`'%a, %b %d'`); the month is spelled out (`'%a, %B %-d'`); a year is added (`'%a, %b %-d, %Y'`); the separator is dropped (the " · " after `{% if entry.starts_at %}` made one space); an untimed entry loses its element (the whole `<time ...>...</time>` wrapped in `{% if entry.starts_at %}` and `{% endif %}`); an untimed entry's `datetime` is emptied (`else entry.on.isoformat()` made `else ''`); a timed entry's `datetime` is the date alone (the whole conditional made `entry.on.isoformat()`); the start's clock is dropped; the end is dropped. Commit the file with the plan, then run the tool on the clean tree. A removal that `survived` gets an assertion in one of the tests this plan names, in a later commit, and the tool is run again; a `refused` line is a fault of the removal's text, mended the same way. Record in this plan the command, the tool's first line and its last line, and which assertions were added after the failing commit.

Then the documents.

In `docs/specs/coming-up.md`, section "The page", fifth bullet, replace

    the time when there is one ("9:30 a.m.", or "9:30 a.m. to 12:00 p.m." with an end; nothing in its place when there is none)

with

    one `<time class="cu-time">` holding the entry's day in short form and then its time ("Tue, Nov 17 · 9:30 a.m.", or "Tue, Nov 17 · 9:30 a.m. to 12:00 p.m." with an end; the day alone for an entry with no start, "Tue, Nov 24")

so that the list goes on, as it does today, with "the title, the detail lines, the "How to attend" block, and the links." Then add, at the end of the same bullet, after the sentence about a cancelled entry's second label:

    The `<time>`'s `datetime` attribute is the start for a timed entry and the date (`YYYY-MM-DD`) for an untimed one. The short form is the abbreviated weekday and month and the day with no leading zero, without a year, printed from the entry's `on`; every entry of every kind carries it, cancelled or not, under every filter, so a reader who has scrolled past the day's heading still knows the day. The calendar feed is not changed by it (decision `<number>`).

Put the decision's number where `<number>` stands. In the same file's "Checking" section, after "(the page, with a test that its count of articles is the service's count of entries", add "and one that every article prints the short date of the day it sits under" inside the parenthesis.

Write the decision record `docs/decisions/<number>-every-coming-up-entry-prints-its-own-date.md` in the form `docs/decisions/DECISION_FORMAT.md` gives (read that file first; `0171-...` is a recent example): the decision (every entry prints its own short date beside its time, in one `<time>`; the headings stay; the feeds do not change; the clock keeps "a.m." and "p.m."; no year), the rationale (the operator's observation of 2026-12-29 on a phone, 193 entries over 34 days and 14 under one heading; the sticky heading considered and declined by the operator on 2026-12-30; why no year and why the existing clock wording, from this plan's Decision Log), the date and who decided (the operator, 2026-12-30, built by plan `coming-up-entries-show-their-date`), status accepted. The number is the lowest above every number spent on any ref this checkout knows, found at that moment by:

    git fetch origin
    for r in $(git for-each-ref --format='%(refname)' refs/heads refs/remotes); do git ls-tree --name-only "$r" docs/decisions/ 2>/dev/null; done | grep -o '/[0-9]\{4\}' | tr -d / | sort -n | tail -1

The command prints the highest number spent; the record takes the next. If `git fetch` is refused in the session, run the loop on the refs as they are and say so in the Decision Log. (At authoring the loop ran over 25 refs and printed a number; the figure is deliberately not written here, because it goes stale.)

Add one row to `docs/DEBT.md`, at the end of the register, for the operator's steps after the merge, with "the pull request of plan `coming-up-entries-show-their-date` merges" as its trigger. The row's Item lists the steps in order: (1) from a clean `main` in the WSL checkout, `scripts/deploy.sh --service docket-web`; (2) `curl -s 'https://docket.pub/al/birmingham/coming-up/?kind=neighborhood' | grep -c '<time class="cu-time'` and the same with `'<article class="cu-entry"'`, the two counts equal; (3) on a phone, open `https://docket.pub/al/birmingham/coming-up/?kind=neighborhood`, scroll into a day with many entries, and confirm each entry shows its date beside its time and the head line does not wrap badly; then open the page with no filter and confirm a hearing shows its date alone; (4) delete the row, or, if a line wraps badly, say so on the row with the phone's width. Where: `src/docket/web/templates/coming_up.html`, `src/docket/web/static/css/coming_up.css`. Why deferred: a factory session cannot deploy and has no browser. The row's id is the lowest above every `Dn` written anywhere in `docs/DEBT.md` on any ref this checkout knows (closed rows are deleted and their numbers never reused, so the search is of every mention, not only of row starts):

    for r in $(git for-each-ref --format='%(refname)' refs/heads refs/remotes); do git show "$r:docs/DEBT.md" 2>/dev/null | grep -o 'D[0-9]\{1,3\}\b'; done | tr -d D | sort -n | tail -1

Commit the documents with the plan. Then run `./tools/verify`, write the evidence into this plan's living sections (Surprises, Decision Log, Outcomes), tick the Progress line by changing `- [ ]` to `- [x] (YYYY-MM-DD HH:MMZ)` and nothing else on it, commit, and stop. Do not move this file to `plans/completed/` and do not write the closing retrospective; the stage after the last milestone does both.

## Concrete Steps

Every command is run from the worktree's root, `.claude/worktrees/coming-up-entries-show-their-date` under the repository, with that checkout's own `venv/`. The session starts and ends with `./tools/verify` (about 106 seconds on the eight-core development machine, budget 480 seconds; a second run in the same checkout while one is running is refused with exit 3).

    ./tools/verify

A passing run prints one `verify: <name> ... ok (Ns)` line per check, seven checks, then the budget line, then last `verify: all 7 checks passed in <S>s.` The baseline observed at authoring, on the unchanged tree with this plan file present, is recorded under Artifacts and Notes.

To run the page's and the feed's tests by hand on a throwaway database of their own (the form `docs/specs/operations.md` gives; the suffix keeps it apart from verify's database):

    OUT="${TMPDIR:-/tmp}/cu-date-tests.txt"
    DATABASE_URL=$(tools/test-db --suffix cudate) venv/bin/python -m pytest tests/web/test_coming_up_page.py tests/web/test_coming_up_feed.py -q -rfE -p no:cacheprovider > "$OUT" 2>&1; rc=$?; tools/test-db --drop --suffix cudate; echo "exit $rc"; tail -1 "$OUT"

The whole output stays in `$OUT`; when a test fails, read the file for which. Run at authoring on the unchanged tree, this printed:

    exit 0
    116 passed, 1 warning in 24.66s

(73 tests in the page's file and 43 in the feed's, counted with `--collect-only`.) Expected after the failing-tests commit, not yet observed: `exit 1` and `11 failed, 109 passed`. Expected after the template commit, not yet observed: `exit 0` and `120 passed`.

The removal check:

    tools/removal-check tests/removals/coming-up-entries-show-their-date/m1.json; echo "exit $?"

Run at authoring, before the file exists, it reached the tool's first refusal: `removal-check: refused file: tests/removals/coming-up-entries-show-their-date/m1.json: cannot be read (No such file or directory).` and `exit 2`. Expected once the file is committed and the tree is clean, not yet observed: a first line beginning `removal-check: commit <12 hex> tree clean | removals tests/removals/coming-up-entries-show-their-date/m1.json sha256 <12 hex> | 15 removals | 1 test sets`, one `baseline 1 ok: 77 passed` line, one `failed` line per removal, a last line ending `As the file expects.`, and `exit 0`.

To see the page's own output without a browser, render it through Flask's test client on a throwaway database (the migrations seed Birmingham and its flag; with no seeded row the page holds the schedule's neighborhood meetings for the real day, so the count changes from day to day):

    DATABASE_URL=$(tools/test-db --suffix cudate 2>/dev/null) venv/bin/python -c "
    import re
    from docket.web import create_app
    body = create_app().test_client().get('/al/birmingham/coming-up/?kind=neighborhood').get_data(as_text=True)
    times = re.findall(r'<time[^>]*>[^<]*</time>', body)
    print(len(times), 'time elements in', body.count('<article'), 'articles')
    print(*times[:3], sep='\n')
    " 2>&1 | tail -6; tools/test-db --drop --suffix cudate

Run at authoring on the unchanged tree, on 2026-12-30, this printed:

    193 time elements in 193 articles
    <time class="cu-time t-mono" datetime="2027-01-01T16:00:00-06:00">4:00 p.m.</time>
    <time class="cu-time t-mono" datetime="2027-01-04T15:00:00-06:00">3:00 p.m.</time>
    <time class="cu-time t-mono" datetime="2027-01-04T17:30:00-06:00">5:30 p.m.</time>

Expected after the template commit, not yet observed: the two counts equal, and each element's text beginning with its date, the first of them `Fri, Jan 1 · 4:00 p.m.` if run while 2027-01-01 is still the first day listed.

That the feed's code and tests, the service and the route are untouched:

    git diff --stat origin/main -- src/docket/web/ics.py src/docket/services/coming_up.py src/docket/web/public.py src/docket/web/static/css/coming_up.css tests/web/test_coming_up_feed.py tests/unit/test_ics.py tests/support/coming_up_seed.py

Expected: no output.

## Validation and Acceptance

M1 is accepted when all of the following have been run in this worktree and their output recorded in this plan.

The by-hand test line under Concrete Steps prints `exit 0` and `120 passed`: the page's file holds 77 tests (the 73 of the base, and the four cases of the new parametrized function; the renamed test replaces one of the same count) and the feed's 43 pass unchanged. The same line at the commit that holds the tests without the template change printed `exit 1` with the eleven named tests failing, and that commit is in the branch's history before the template's.

`tools/removal-check tests/removals/coming-up-entries-show-their-date/m1.json`, on a clean tree, exits 0 with a last line ending `As the file expects.`, every removal `failed` and none carrying a `survives` reason, unless a Surprises entry says why nothing can tell that rule from its absence.

The render line under Concrete Steps prints equal counts of `<time>` elements and articles, and each printed element's text begins with a short date.

The `git diff --stat origin/main -- ...` line under Concrete Steps prints nothing, so the calendar feed, the service, the route and the stylesheet are as they were.

`grep -c 'nothing in its place when there is none' docs/specs/coming-up.md` prints `0`, and `grep -c 'the day alone for an entry with no start' docs/specs/coming-up.md` prints `1`.

`ls docs/decisions/ | grep -c 'every-coming-up-entry-prints-its-own-date'` prints `1`, and `grep -c 'coming-up-entries-show-their-date. merges' docs/DEBT.md` prints `1` (the new row, by its trigger; the `.` stands for the backtick after the slug).

`./tools/verify` ends `verify: all 7 checks passed in <S>s.` and exits 0.

After the merge, the operator's steps, in order, which no session takes and no Progress line claims: deploy `docket-web` from a clean `main` (`scripts/deploy.sh --service docket-web`, in the WSL checkout); compare the two `curl` counts the debt row gives; and look at `https://docket.pub/al/birmingham/coming-up/?kind=neighborhood` on a phone, scrolled into a day with many entries, to confirm each entry shows its date beside its time without the head line wrapping badly, and at the unfiltered page to confirm a hearing shows its date alone. The debt row M1 writes lists them and is deleted when they are done.

## Idempotence and Recovery

Every step is an edit to a tracked file or a read-only command, and each can be repeated. The by-hand test line builds and drops its own database; if it is interrupted, `tools/test-db --drop --suffix cudate` drops what it left. The removal check never writes the working tree; a run killed outright can leave a `removal-check-*` directory under the system's temporary directory and one `docket_test_` database named from it. If the session ends with the template edited and uncommitted, the next session reads the diff against this plan, runs the test line, and commits it; nothing here needs `git stash`, whose stack every worktree shares. If the before state was not committed first, recover it as `skills/plan-execute/SKILL.md` says: save `git diff -- src` to a patch outside the tree, revert `src/`, run the tests, apply the patch back. To undo the whole change, revert the branch's commits; no database, migration or stored value is involved.

## Artifacts and Notes

The line this plan produces, for the seeded council meeting, as the template will print it (expected, not yet observed):

    <time class="cu-time t-mono" datetime="2026-11-17T09:30:00-06:00">Tue, Nov 17 · 9:30 a.m. to 12:00 p.m.</time>

and for the seeded zoning hearing, which prints no `<time>` today:

    <time class="cu-time t-mono" datetime="2026-11-24">Tue, Nov 24</time>

The short dates the restated tests use, as Python printed them at authoring with `strftime('%a, %b %-d')`:

    2026-11-17 Tue, Nov 17
    2026-12-01 Tue, Dec 1
    2026-11-23 Mon, Nov 23
    2026-12-02 Wed, Dec 2
    2026-12-08 Tue, Dec 8
    2026-11-24 Tue, Nov 24
    2027-03-03 Wed, Mar 3

Baseline `./tools/verify`, observed at authoring on the unchanged tree with this plan file present:

    verify: unit+web+services ... ok (60s)
    verify: integration ... ok (31s)
    verify: judge-fixtures ... ok (1s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (12s)
    verify: plans ... ok (0s)
    verify: removal-check-fixtures ... ok (20s)
    verify: 125s of the 480 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 125s.

In that run the fast tiers (unit, web, services) printed `5445 passed, 5 skipped, 4 xfailed`, the integration tier `1234 passed`, and the producer suite `147 passed`. Expected after M1, not yet observed, if nothing else has merged into the branch: the fast tiers at 5449 passed, the four more being the cases of the new parametrized test, and the other two totals unchanged.

M1, the tests before the template change (observed 2026-12-30, on the commit that holds the test file restated and the template as it was). The by-hand line under Concrete Steps, with `OUT` in the session's scratchpad, printed:

    exit 1
    11 failed, 109 passed, 1 warning in 24.58s

The eleven `FAILED` lines named the four cases of `test_every_article_prints_the_short_date_of_its_own_day_and_then_its_time` (the page, `?kind=meeting`, `?kind=hearing`, `?kind=neighborhood`), `test_a_2027_day_lists_neighborhood_meetings_and_says_which_schedule_they_come_from`, `test_a_timed_meeting_prints_its_time_its_title_and_its_links_in_order`, `test_a_meeting_with_a_start_and_no_end_prints_the_start_alone`, `test_an_afternoon_time_reads_p_m`, `test_an_entry_with_no_time_prints_its_date_alone`, `test_a_meeting_the_calendar_calls_cancelled_is_one_article_marked_cancelled_with_the_source_named` and `test_a_neighborhood_article_carries_the_schedule_pdf_and_the_association_name`: the eleven the plan names, and every one in the page's file.

M1, after the template change (observed 2026-12-30, on the working tree that became the template's commit). The by-hand line printed:

    exit 0
    120 passed, 1 warning in 25.44s

The render line under Concrete Steps, with one more `print` counting the elements whose text begins with a weekday, a comma, a month and a day, printed:

    193 time elements in 193 articles
    <time class="cu-time t-mono" datetime="2027-01-01T16:00:00-06:00">Fri, Jan 1 · 4:00 p.m.</time>
    <time class="cu-time t-mono" datetime="2027-01-04T15:00:00-06:00">Mon, Jan 4 · 3:00 p.m.</time>
    <time class="cu-time t-mono" datetime="2027-01-04T17:30:00-06:00">Mon, Jan 4 · 5:30 p.m.</time>
    193 begin with a short date

The added line was `print(sum(1 for t in times if re.search(r'>(Mon|Tue|Wed|Thu|Fri|Sat|Sun), [A-Z][a-z]{2} [1-9][0-9]?( |<)', t)), 'begin with a short date')`.

M1, the removals file. `tests/removals/coming-up-entries-show-their-date/m1.json` holds fifteen removals, every one in `src/docket/web/templates/coming_up.html` and run against `tests/web/test_coming_up_page.py`, in the order Plan of Work lists the rules. It is committed before the tool is run on it; the run is recorded in the entry after this one.

M1, the removal check (observed 2026-12-30, on a clean tree at the commit that added the file). The command was `tools/removal-check tests/removals/coming-up-entries-show-their-date/m1.json; echo "exit $?"`. Its first line, the baseline, its last line, and the exit:

    removal-check: commit 5dcc437d9258 tree clean | removals tests/removals/coming-up-entries-show-their-date/m1.json sha256 757db53cb6ce | 15 removals | 1 test sets | timeout 300s
    removal-check: baseline 1 ok: 77 passed (tests/web/test_coming_up_page.py)
    removal-check: 15 tried: 15 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.
    exit 0

Each of the fifteen removals printed `failed`, and for each the first failing test named was a case of `test_every_article_prints_the_short_date_of_its_own_day_and_then_its_time`. The counts of failing tests, of 77, in the file's order: 11, 7, 3, 4, 4, 11, 8, 11, 11, 9, 4, 4, 5, 9, 3. No removal carries a `survives` reason, and no assertion was added after the commit that holds the tests failing (`7f27fe93`): the test file is the same in that commit and in this one.

M1, the documents (observed 2026-12-30, on the working tree that became the documents' commit):

    $ grep -c 'nothing in its place when there is none' docs/specs/coming-up.md
    0
    $ grep -c 'the day alone for an entry with no start' docs/specs/coming-up.md
    1
    $ ls docs/decisions/ | grep -c 'every-coming-up-entry-prints-its-own-date'
    1
    $ grep -c 'coming-up-entries-show-their-date. merges' docs/DEBT.md
    1

`git diff --stat origin/main -- src/docket/web/ics.py src/docket/services/coming_up.py src/docket/web/public.py src/docket/web/static/css/coming_up.css tests/web/test_coming_up_feed.py tests/unit/test_ics.py tests/support/coming_up_seed.py` printed nothing.

The two `grep -c` counts row `D290` gives the operator were run by the session on the page rendered through Flask's test client into a file in its scratchpad (the neighborhood view, on a throwaway database, on the real day), in place of the `curl` of production, which is the operator's after the deploy: `grep -c '<time class="cu-time'` printed `193` and `grep -c '<article class="cu-entry"'` printed `193`.

M1, the closing `./tools/verify` (observed 2026-12-30, on `af6eff5f`, `git status --short` printing nothing):

    verify: unit+web+services ... ok (51s)
    verify: integration ... ok (29s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (0s)
    verify: transcriber ... ok (13s)
    verify: plans ... ok (0s)
    verify: removal-check-fixtures ... ok (20s)
    verify: 113s of the 480 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 113s.

The command's exit was 0.

## Interfaces and Dependencies

No new library, module, function or field. The work uses what exists: Jinja's call of `date.strftime` in the template (as the day heading already does, with the same `%-d`), the `clock` macro, `coming_up.Entry.on`, `.starts_at` and `.ends_at`, BeautifulSoup in the tests, and `tools/removal-check`.

At the end of M1 these hold. In `src/docket/web/templates/coming_up.html`, the macro `entry_article(entry)` prints exactly one `<time class="cu-time t-mono">` inside `<p class="cu-entry-head">` for every entry, after the label spans; its text is `entry.on` as `%a, %b %-d`, then, when `entry.starts_at` is set, " · " and `clock(entry.starts_at)`, then, when `entry.ends_at` is set, " to " and `clock(entry.ends_at)`; its `datetime` is `entry.starts_at.isoformat()` when set and `entry.on.isoformat()` otherwise. `src/docket/services/coming_up.py`, `src/docket/web/public.py`, `src/docket/web/ics.py` and `src/docket/web/static/css/coming_up.css` are unchanged. `tests/web/test_coming_up_page.py` holds `_short`, `test_every_article_prints_the_short_date_of_its_own_day_and_then_its_time` and `test_an_entry_with_no_time_prints_its_date_alone`, and no test named `test_an_entry_with_no_time_has_no_time_element`. `tests/removals/coming-up-entries-show-their-date/m1.json` exists.

## Revision notes

2026-12-30, authored (Claude, from the operator's goal and a scope brief written by a read-only agent). Deliberately left out of this plan, each for the reason given: the calendar feed (`/al/<slug>/coming-up.ics`, `src/docket/web/ics.py`) and the upcoming-hearings RSS feed, by the operator's decision that the feeds do not change, with `tests/web/test_coming_up_feed.py` run only to show it stays green; a sticky day heading, which the operator decided against; any change to `src/docket/services/coming_up.py`, so which entries are listed, how dates and order are computed, and the `Entry` dataclass stay as they are; the clock's wording, which stays "a.m." and "p.m." and is not changed to the "AM/PM" of the goal's example; any stylesheet change, the `css-tokens` capability being only specced and the look being something no session can observe; the production deploy of `docket-web` and the look on a phone, which are the operator's steps after the merge and are named in Validation and in the debt row M1 writes; debt rows `D156`, `D162` and `D167`, which cite the template or the page and concern other behaviour, and `D283`, unrelated housekeeping on another plan; every other page that lists dated entries, and every other city; and the open GitHub issues, none of which names this page (#72 and #73 concern the upcoming-meeting notice on item pages). The existing tests that pin today's markup are in scope as a consequence and are named in Context and Plan of Work.

2026-12-30, M1 executed (Claude, M1 session). The living sections gained the session's entries: three Decision Log entries (the starting verify was run; the numbers `0177` and `D290`; where the new test's counts apply), two Surprises entries, the Outcomes entry, and five "M1," entries of observed output under Artifacts and Notes. Nothing of the plan's design, scope or acceptance was changed, and the "expected, not yet observed" lines under Concrete Steps are left as authored, with what was observed recorded beside them under Artifacts and Notes.

2026-12-30, closed (Claude, retro session). The closing retrospective was appended under Outcomes & Retrospective, beneath M1's entry, and nothing above it was reworded. One routed edit was made outside this file, in its own commit: `docs/DEBT.md` row `D290`, step (2), after the review's important finding. The file then moves to `plans/completed/`, the lifecycle's last step.
