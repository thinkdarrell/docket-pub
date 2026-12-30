# Birmingham item text, 2008 to 2023: every archived agenda item holds the agenda PDF's text, behind a matcher pause, an agenda-file check, a guard on number-only matches, a record and an undo

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows each Birmingham City Council agenda item with a title and a description. For meetings of 2008 to 2023 the stored title is the label on the city's video player, cut at about 255 characters, and there is no description; about 23,000 such titles end mid-sentence (`D239` of `docs/DEBT.md`). The agenda PDF the city publishes for the same meeting prints the whole item. For 2024 to 2026 the operator has already written the PDF's text onto the stored rows with `scripts/match_agenda_text.py`. This plan does the same for 2008 to 2023. It is step 2 of the Birmingham vote-linking effort: the vote matcher that step 4 will run links a vote to an item by the item's words, its case numbers and its consent mark, and was measured on items that hold agenda text.

The content of this plan was decided before it was written. The operator approved `docs/research/2026-12-30-item-text-2008-2023/operator-approved-outline.md` (revision 3) on 2026-12-30 with the words "this all looks good". This file turns that outline into milestones and changes none of its decisions, defaults, thresholds, milestone order or open questions. Where the outline lacks a detail a session needs, the detail is in the Decision Log as the author's.

After this plan, these exist that do not exist now. The daily vote matcher no longer asks its resolution-number rule about a Birmingham meeting held before 2024, so that full text arriving on old items cannot make new links by a method the operator ruled stays off. The agenda-text command checks that a cached agenda file is an agenda, reports for each year how much of what failed to match is explained (addendum items, clerk's notes) and how much is not, withholds number-only matches in a meeting whose worded rows show the stored rows and the PDF are of different versions, keeps a record from which every written row can be put back, and has an `undo` and a `check`. And on production, once the operator has run the runbook this plan writes, every Birmingham agenda item of a Granicus-indexed council meeting of 2008 to 2023 that the match could place holds the agenda PDF's text.

How someone sees it working. A reader opens an item page of a 2012 meeting and reads the whole item instead of a sentence cut mid-word. The operator runs `venv/bin/python scripts/match_agenda_text.py check --city birmingham --since 2008-01-01 --until 2023-12-31` and reads, per year, the rows with a marker, the rows holding agenda text and the rows left by each code. `docs/research/2026-12-30-item-text-2008-2023/README.md` holds the sixteen-year scorecard, and `docs/runbooks/birmingham-item-text-2008-2023.md` the record of each year's apply.

The milestones, stated up front. Nine, M0 to M8, in the outline's order:

1. M0: a read-only audit (no code).
2. M1: the matcher pause, written so that it can be its own pull request, merged and deployed before anything else.
3. M2: the agenda-file check and the explained share.
4. M3: the number-only guard.
5. M4: the record, `undo` and `check`.
6. M5: the sixteen-year dry run, read-only against production, run by the directing session or the operator; the milestone session works from the saved outputs.
7. M6: the operator's gate; a session then writes the runbook from the rulings and rehearses it on a throwaway database.
8. M7: the apply, by the operator, newest year first; a session then writes the record from the operator's saved outputs.
9. M8: the close.

M0 to M4 are session milestones on code, local copies and throwaway test databases. Nothing writes to production before M7, and only the operator writes then.

## Progress

Nine milestones, each one fresh session. A completed entry is written as `- [x] (YYYY-MM-DD HH:MMZ) <text>` with the time the work was observed, never an estimate, and an entry's text is never reworded once written (decision `0037`; the judge in `docs/capabilities/judge-milestone.md` identifies entries by their text). Between milestones stand steps of the operator and of the directing session (the session that starts each milestone session); they are not entries here, and each is recorded in the Decision Log when it happens. The entries of M5, M6 and M7 name only what a session does; the production dry runs, the operator's rulings and the operator's apply are preconditions, stated in the Plan of Work. As authored on 2026-12-30 (UTC), nothing has been executed.

- [x] (2026-12-30 20:55Z) M0: the read-only audit: what reads `agenda_items` of a Birmingham meeting before 2024 and what new text does to each reader, the readers of an item with no video time, what the agenda parser yields as a section on the local copies, 2023's meetings by source and the cost of re-running the stale AI rows from the directing session's saved read-only outputs, that a hearing dated in the past cannot surface, and the count of waiting consent-agenda votes the daily matcher would link; written to the research README with a figures file; no code under `src`, `scripts` or `tests`.
- [ ] M1: the vote matcher does not ask its resolution-number tier about a Birmingham meeting held before 2024-01-01; tests first; every listing that foretells the matcher says what the matcher now does; a decision record that names the lift, the spec and a debt row; the change touches only files that are the same on `origin/main`, so it can be its own pull request.
- [ ] M2: `dry-run` and `apply` of `scripts/match_agenda_text.py` check that a cached agenda file is an agenda (`same_as_minutes` skips, three other flags report), sort every unmatched row into `addendum`, `clerk_note`, `gap` or `differs`, print the raw and the unexplained share per year and per meeting, and write the lists the operator reads; tests first; figures on the eight local-copy years.
- [ ] M3: a meeting of a window that ends before 2024-01-01 with two or more shifted rows is `version_mismatch` and its number-only matches are not written; tests first, among them that a 2024 window's plan is byte for byte what it was; the before and after on the eight local-copy years, and the count of read rows the number-only measurement can use.
- [ ] M4: `apply --record FILE` writes a `pending` line before each meeting's transaction and a `committed` line after it, `undo --record FILE` puts back every row that still holds what the apply wrote, and `check` prints per year what holds agenda text and what was left; tests first, the drill and the interrupted apply among them, and the tests that run the runbook's lines.
- [ ] M5: from the saved outputs of the directing session's read-only production dry runs of 2008 to 2023, one scorecard line per year in the research README, each year over the stop line diagnosed from agenda PDFs and stored titles, and the number-only error measured on 2010 from the existing blind readings.
- [ ] M6: `docs/runbooks/birmingham-item-text-2008-2023.md` is written from the operator's rulings as the Decision Log records them, and every line of it that has no production or network part is run on a throwaway database with what it printed recorded.
- [ ] M7: the record of each year's apply is written into the runbook from the operator's saved outputs and set against the approved scorecard line, with the two canary pauses and the sizes; no production connection is opened by the session.
- [ ] M8: the close: the specs, the decisions, and `docs/DEBT.md` (`D239`, `D246` part (a), `D272`, `D278`, `D287`, `D288` cleared or rewritten to what is left; `D289` rewritten if any year's minutes were read; a dated line on every other row this plan passes).

## Surprises & Discoveries

As authored on 2026-12-30 (UTC), nothing has been executed. The entries below are the author's, from reading the code the outline rests on and from counts made by program over the saved dry-run plans (counts only; no stored title, PDF text or minutes line of any year was printed). The author's counting script is not committed; each milestone that needs a figure computes it again by a committed script.

- Observation (author): the outline says the resolution-number rule "is the one rule still running for meetings before 2024" and that after the pause "no vote of a meeting before 2024 is linked by the daily run at all". The code says otherwise for two paths. The consent path and the video rule do not read the meeting's date.
  Evidence: `src/docket/analysis/vote_matcher.py`, module docstring lines 49 to 50 ("The consent paths and the timestamp rule do not read the date"); `_match_consent_block` (lines 418 to 519) links every consent-agenda vote that has no active link to every row of its meeting with `is_consent = TRUE` that is not a heading; `match_votes_for_meeting` (line 936) calls the timestamp rule, the substantive path and the consent path for every meeting `match_all_unmatched` visits. The apply of this plan flips `is_consent` where the PDF says otherwise (`_APPLY_SQL` in `src/docket/services/agenda_text.py`). So a consent-agenda vote of a meeting before 2024 that waits today because its meeting holds no consent row could be linked by the next daily run after the apply, by the methods `consent_block_named` and `consent_block_default`, which decision `0175` does not name. How many such votes there are is not known. M0 counts them on the local copies, M5 on production (statement P3 of Concrete Steps), and the directing session puts M0's count to the operator before M1 is merged. M1's scope is the outline's: the resolution-number tier only.

- Observation (author): the outline says that because the gate sits in the matcher "every caller is covered: the daily run, a minutes re-read, the number recovery and ingest". Three callers reach the resolution-number tier without passing through the owner of the tier order, and none of them writes a link.
  Evidence: `_try_resolution_match` is imported and called directly at `src/docket/services/vote_numbers.py` line 181 (`still_found`: would the tier make a standing link again) and at `src/docket/services/vote_number_recovery.py` lines 554 and 557 (`would_link`: the forecast `scripts/recover_vote_numbers.py` prints as "unlinked votes the number tier would newly link") and line 810 (`found_again`). `first_tier_match` is called by `_match_substantive` (the daily run), `src/docket/services/heading_links.py` line 218 and `_next_match` of `vote_number_recovery.py` (line 662), which `src/docket/services/minutes_reread.py` also calls (lines 788 and 808). `src/docket/services/ingest.py` does not import the matcher; `match_votes_for_meeting` is called from `src/docket/services/minutes_adoption.py` (line 304) and `src/docket/services/maintenance.py` (line 147), and `match_all_unmatched` from `src/docket/worker/tasks.py` (line 195) and `scripts/run_vote_matching.py`. M1's Plan of Work says what each does after the pause.

- Observation (author): `first_tier_match` is given the meeting's date and whether it is a clip, not its city, and `TEXT_TIERS_FROM` applies to every city. The outline's pause is for a Birmingham meeting.
  Evidence: the signature at `src/docket/analysis/vote_matcher.py` line 144; decision `0167` ("For a meeting held before 2024-01-01"). M1 gives the owner of the tier order the city's slug.

- Observation (author): the outline's section 3 names milestones by an earlier numbering in several places ("M2 reports", "the operator's ruling at M3", "Nothing writes to production before M4"). Its section 4 is the milestone list this plan follows: the reports on the local copies are M2's and M3's, the sixteen-year reports M5's, the operator's rulings M6's, and the first production write M7's.
  Evidence: sections 3.2, 3.3, 3.4, 3.5 and 3.7 of the outline against its section 4.

- Observation (author): the outline's figures of section 2 are counted over the meetings each saved dry-run plan marks `planned`, the meetings planned whole by `--insert-empty` left out; the command's own totals line counts every meeting compared, the ones skipped for a share above 25% included. That is why the outline gives 1,981 number-only rows for 2009 where `D272` gives 1,991.
  Evidence: counted by program over `/home/thinkdarrell/docket-pub-runs/vote-fixes/out/agenda-plan-2009.jsonl` on 2026-12-30: the totals line and the sum over planned meetings give the two figures; the outline's `not_in_pdf` figures for 2009 and 2014 are met the same way. The outline's count of worded rows of eight words or fewer after the marker was met for 2010 and not exactly for 2009 by the author's rougher reading of the marker; M2 computes it with `leading_marker`.

- Observation (author): there is no stored minutes text to compare an agenda file with. The outline's `same_as_minutes` reads "the meeting's cached or stored minutes text".
  Evidence: no migration under `src/docket/migrations/` adds a minutes text column to `meetings`; the minutes text exists only as `minutes-<clip>.txt` files in a cache directory (`src/docket/services/minutes_reread.py`, module docstring). So the check takes a minutes cache directory as an argument, and a meeting whose minutes are not cached is not asked that one question.

- Observation (author): `fetch --seed DIR` copies `DIR/agenda-<clip>.pdf`, and the two run directories hold `<clip>.pdf` and `<clip>.txt`. Seeding M5's cache from them is a copy of those files, not `--seed`.
  Evidence: `fetch_agendas` in `src/docket/services/agenda_text.py` (the seed path at line 161; a cached `<clip>.txt` is `cached` at line 150).

- Observation (author): six of the eight local-copy years have been applied on their copy, so a dry run there no longer shows a number-only row or a consent flip. Only 2009 and 2014 on the second copy stand as exported.
  Evidence: `D269` ("The copy holds the agenda's text for 2013, 2018 and 2021 ... and 2009 and 2014 as exported"); the old copy's three years were applied by the pilot (`D239`). M2 and M3 therefore compute the six applied years from the saved plans made before each apply and the cached agenda texts, and run the command itself on 2009 and 2014.

- Observation (M0): on the eight local-copy years the consent path links no waiting vote after the agenda text is written, and twelve after `--insert-empty`. The author's worry (the first entry above) is real in the code and empty in the eight years' data for the text-only apply this plan makes: the path needs the vote's own text to hold a consent-block phrase and the meeting to hold a row with `is_consent` true that is not a heading, and of 2,738 waiting votes only 14 hold such a phrase, none of them in a meeting where the text apply makes such a row.
  Evidence: `docs/research/2026-12-30-item-text-2008-2023/m0-scripts/consent_votes.py`, run read-only on both copies on 2026-12-30; the figures are in `m0-figures.txt` beside it. Waiting consent-block votes per year: 2009 2, 2010 1, 2013 0, 2014 1, 2016 3, 2018 0, 2021 6, 2022 1. Votes the path would link: before any apply 0 in every year; after the text apply 0 in every year; with the items `--insert-empty` gives a meeting, 2009 2 (clips 319, 338; 81 links), 2014 1 (clip 795; 33 links), 2016 3 (clips 954, 985; 151 links), 2021 5 (clips 1410, 1418, 1419, 1424; 126 links), 2022 1 (clip 1541; 51 links), 442 links in all. The two that link under neither: vote 9541 (2010, clip 470), whose meeting's two `is_consent` rows are headings and whose two links are hidden (one with the reason `heading`), and vote 3056 (2021, clip 1434), whose 61 inserted rows hold no `is_consent` row (the agenda file that is the minutes, `D287`). Twelve of the fourteen wait today because their meeting holds no agenda item at all, which is why the daily run, which visits them every day, links nothing. The count rests on a simulation of `_match_consent_block` with the matcher's own helpers, on the copies' votes (whose waiting counts per year equal statement P3's for the same eight years: 580, 331, 318, 455, 364, 292, 183, 215), on the six applied years' rows as the copy holds them and on 2009 and 2014's saved plans. It cannot show the other eight years (2008, 2011, 2012, 2015, 2017, 2019, 2020, 2023), nor a production row that differs from the copy's.

- Observation (M0): a meeting the daily matcher visits gets, after new provisional consent links, a re-parse that asks the city for the minutes PDF.
  Evidence: `match_votes_for_meeting` (`src/docket/analysis/vote_matcher.py` lines 955 to 963) calls `strict_reparse_meeting` when `minutes_adopted_at` is set and the meeting holds a provisional link; lines 787 to 788 download `minutes_url` and sleep one second. Of the ten meetings `--insert-empty` would make the consent path link in, seven have `minutes_adopted_at` set and a minutes link on the copies (`m0-figures.txt`, section 2). It bears on the follow-on pass of open question 2, not on the text apply.

- Observation (M0): the outline's "2,846 of 49,639 Birmingham items before 2024 have AI lines" does not agree with the copies, and the price of open question 3 is several times what that figure gives.
  Evidence: `m0-figures.txt`, sections 4 and 5 A. On the two copies the eight years hold 16,220 rows with a `headline`, 16,452 rows with `processing_status` `completed`, and 424 with `ai_generated_at`. The eight saved plans change 19,900 rows, 15,552 of them `completed` and 4,181 `data_quality_skipped`; `requeue` queues both kinds (`requeue`, `src/docket/services/agenda_text.py` line 678), 19,733 rows. At statement P2's 0.0095 dollars an item that is 147.74 dollars for the `completed` rows of eight years and 187.46 for all a requeue would queue, against 27.04 for 2,846 rows. What 2,846 counted on production is not established; the session has no production access. The directing session can settle it with one read-only statement (rows before 2024 by year with `headline IS NOT NULL`, with `processing_status = 'completed'`, with `ai_generated_at IS NOT NULL`). The default of open question 3 (no requeue until after step 4) does not depend on the figure.

- Observation (M0): `is_consent` is read by the video links, so a row the apply flips gets another link.
  Evidence: the meeting's consent block is built from rows with `is_consent` and a video time (`src/docket/services/video_links.py` lines 506 to 516) and a consent item inside it is linked to the block's start (`item_moment`, lines 309 to 326). The eight saved plans flip 81 rows (23 to true, 58 to false, 40 of them in 2021; `m0-figures.txt`, section 4). M2 already reports consent flips per year; the runbook's canary can open one flipped item's page.

- Observation (M0): the adoption sweep reads the title of every agenda item of every Birmingham meeting that has a passed vote, on every ingest run, with no date limit, and acts on a title that opens with an approval of minutes.
  Evidence: `sweep_adoptions`, `src/docket/services/minutes_adoption.py` lines 197 to 213, called from stage 5 of `ingest_municipality` (`src/docket/services/ingest.py` line 296); a meeting it newly marks adopted is sent through `match_votes_for_meeting` (line 307 of `minutes_adoption.py`; the plan's Surprises above say 304). The pattern is anchored at the start of the title (`src/docket/analysis/minutes_approval.py` lines 22 to 28) and a matched row keeps its marker in front. Counted over the eight saved plans: 0 changed rows whose title reads as approving minutes, before or after, and 0 of the 679 items the plans would give whole meetings. So nothing on eight years; M5 can count the same on the sixteen (the function is `is_adoption_title`; `m0-scripts/plan_figures.py` does it).

- Observation (M0): the new titles make the hearing reader read 272 more rows of the eight years as setting a hearing, and none of them can surface.
  Evidence: the `hearings` totals of the eight saved plans (`m0-figures.txt`, section 4): `newly_read` 272, `date_newly_found` 0, `date_differs` 0, `no_longer_read` 0. The daily step reads meetings of the last 120 days only (`src/docket/services/hearings.py` lines 46, 80 and 334) and the listing takes `h.hearing_date >= %s` with today's date (line 357; `src/docket/services/coming_up.py` line 407). They would be stored only by `scripts/backfill_hearings.py --since` with an old date, which the runbook must not run, and even stored would not be listed.

- Observation (M0): an item inserted with no video time makes ingest request its meeting's player page on every run from then on.
  Evidence: the precheck of `_backfill_video_timestamps` (`src/docket/services/ingest.py` lines 556 to 567) counts numbered rows with no video time; `--insert-empty` rows are such rows (`_INSERT_SQL`, `src/docket/services/agenda_text.py` line 473). `D288` and `D102` already say so; M0 counts it: 14 meetings on the copies and 6 in the plans of 2009 and 2014, so 40 requests a day for eight years' worth, Birmingham being ingested twice a day. Also for the follow-on pass: the rows are `pending` and the item pipeline spends on them (1,033 rows, about 9.81 dollars at P2's rate), and the consent path links 12 waiting votes with 442 links (the entry above).

- Observation (M0): what `item_sections` yields passes the outline's 95% test in every local-copy year, so open question 5 is to be asked again.
  Evidence: `m0-figures.txt`, section 1: 20,938 of 21,059 items get a section (99.43%); per year 99.92% to 99.97% except 2021 at 95.53% (112 items in two files where no item gets a section). The label is one of two headings for 20,766 of the 20,938 and says nothing of the consent agenda, which is not a section of these agendas; the README says so for the operator.

## Decision Log

As authored on 2026-12-30 (UTC), nothing has been executed. The first entry is the operator's; the rest are the author's, each a detail the approved outline lacks.

- Decision (the operator): the outline `docs/research/2026-12-30-item-text-2008-2023/operator-approved-outline.md`, revision 3, is approved: "this all looks good".
  Rationale: the outline was reviewed twice and its six open points settled against the code and the saved dry runs (its section 9). Its section 8 says of the open questions "Each has a default that stands if nothing is said"; the approval accepted those defaults unless a later word of the operator changes them. They are restated under "Open questions for the operator".
  Date/Author: 2026-12-30, the operator, recorded by the author.

- Decision (author): the operator asked that the authoring review cycle be skipped. The plan was written once and checked by its author against `plans/PLANS.md`; no review round was run.
  Rationale: the operator's word to the directing session. What a review would have tested is listed in the Revision notes so that the first milestone session knows the plan's claims rest on one reading.
  Date/Author: 2026-12-30, the author.

- Decision (author): decision numbers and debt row ids are not fixed in this plan. A milestone that writes a decision record or a new debt row (M1, M8, and any other that must) takes, for each, the lowest number above every one spent on `origin/main`, on this branch, and on every open pull request at that moment, and says in its Decision Log entry which it took and what it observed.
  Rationale: row `D70` of `docs/DEBT.md`, and the rule the plan `birmingham-vote-linking-fixes` states and followed. As observed by the author on 2026-12-30 after `git fetch origin`, this branch's last decision is `0176` and its last debt row `D289`, and five pull requests are open (#235, #237, #240, #241, #243); the figures will be stale by M1 and are not to be used. How to observe: `git fetch origin`, `gh pr list --state open --json number,headRefName`, and for each branch `git ls-tree --name-only origin/<branch> docs/decisions/` and `git show origin/<branch>:docs/DEBT.md | grep -o '^| D[0-9]*' | sort -t D -k2 -n | tail -1`. A milestone session may run those reads; if `gh` is refused it asks the directing session for the listing.
  Date/Author: 2026-12-30, the author.

- Decision (author): the pause is two constants beside `TEXT_TIERS_FROM` and one new keyword of `first_tier_match`, `city_slug`, with no default. The tier is not asked when the slug is in `NUMBER_TIER_PAUSED_CITIES` (`birmingham`) and the meeting's date is known and before `NUMBER_TIER_PAUSED_BEFORE` (2024-01-01). A meeting with no date is asked, as decision `0167` has it for the text tiers.
  Rationale: the outline puts the gate "in the matcher, beside `TEXT_TIERS_FROM`" and scopes it to Birmingham; the owner of the tier order does not know the city today. A keyword with no default makes every caller say the city, as `meeting_date` already does, so no caller is covered by accident. The names are the author's.
  Date/Author: 2026-12-30, the author.

- Decision (author): of the three direct callers of `_try_resolution_match`, the forecast (`would_link` of `plan_recovery`) follows the pause and the two questions about a standing link (`still_found`, `found_again`) do not.
  Rationale: decision `0167` drew the same line for the text tiers: "The cut is on what the matcher files ... Only what a listing foretells of the daily matching is asked with the date." A forecast that counted links the daily run will not make would be false; a question whether a standing link's number still names its item is not a forecast. The outline's test "`heading_links`' forecast line and the two services that describe the tiers still say what the matcher does" is met this way.
  Date/Author: 2026-12-30, the author.

- Decision (author): the new rules of M2 and M3 are pure functions in a new module, `src/docket/analysis/agenda_checks.py`, and `match_rows` and `new_values` of `src/docket/analysis/agenda_match.py` are not changed. If M3 needs the text comparison in public form it may add one function to `agenda_match.py` that wraps `_compare`, and nothing else there.
  Rationale: the daily Granicus adapter calls `match_rows` and `new_values` for every archived clip it reads (`docs/specs/item-text.md`, "Stored text that was decoded wrongly"); a rule added there would change ingest. The outline's scope is the agenda-text command.
  Date/Author: 2026-12-30, the author.

- Decision (author): the mechanisms by which the operator's rulings reach the command are flags, each off unless given, so that without them `apply` refuses as it does today. `--allow-explained` lets a year over 5% raw be applied, and only when its unexplained share is at or under 5%. `--skip-agenda-flag KIND` (repeatable) turns one of the three report-only agenda-file checks into a skip. `--allow-withheld` lets a year be applied whose guard withholds more than 5% of its rows with a marker. `--hold-clips FILE` leaves the meetings a ruling names out of the plan with the reason `held by ruling`. `--minutes-cache DIR` names the minutes texts `same_as_minutes` compares with. `--lists DIR` writes the per-year lists.
  Rationale: the outline says a year "may be applied only by the operator's ruling", that a check "becomes a skip only if its list reads right", that a year the guard withholds too much of "is not applied on the default", and that the operator rules "apply, apply with exceptions, or hold"; it does not say how the command is told. A flag the runbook prints is the smallest way, and its absence is the default. The names are the author's.
  Date/Author: 2026-12-30, the author.

- Decision (author): the shares. The raw share is today's: rows with outcome `not_in_pdf`, `addendum_bare`, `text_differs` or `tail_differs` over rows with a leading marker, over every meeting compared. The unexplained share is the rows coded `gap` or `differs` over the same rows with a marker. The share the guard withholds is the number-only rows of `version_mismatch` meetings over the same rows with a marker.
  Rationale: the outline gives the codes and the 5% lines and names the denominators as "rows with a marker"; this writes the three fractions down once.
  Date/Author: 2026-12-30, the author.

- Decision (author): words, for the `clerk_note` rule, are runs of letters and digits, compared in lower case; "the PDF item" is the title and the body of the parsed item of the row's number. "Drawn by hash", for the operator's 20 rows of an explained code, is the first 20 rows of that code and year ordered by the md5 of `<year>:<code>:<row id>`. A date for `date_differs` is a month's name, a day and a four-digit year on one line; a text in whose first 25 lines no such date stands is not flagged.
  Rationale: each is a reading the outline's rule needs before a program can apply it, and each is the plainest one.
  Date/Author: 2026-12-30, the author.

- Decision (author): on the six applied years M2 and M3 compute their figures from the saved plans made before the apply and the cached agenda texts, by the same pure functions the command calls, and on 2009 and 2014 from the command itself on the second copy, read-only. The committed script's figures for 2009 and 2014 must equal the command's.
  Rationale: the Surprises entry on the applied copies. The agreement on the two unapplied years is what shows the script and the command apply one rule.
  Date/Author: 2026-12-30, the author.

- Decision (author): "nothing of 2009 or 2014's run files is printed or read by eye" is kept as: a program may count over those files and write counts, clip ids and row ids; no stored title, PDF text, item text, passage or minutes line of 2009 or 2014 is printed to a terminal, written into the repository or opened by a session. Lists of those years that hold titles are written under the run directory and not opened.
  Rationale: the outline's own section 2 gives counts for 2009 and 2014 from those files, and M3 must show which meetings and rows the guard withholds there; `D289` keeps their held meetings unread for a later measurement.
  Date/Author: 2026-12-30, the author.

- Decision (author): M3 also reports how many read rows the number-only measurement can use (votes of the existing samples whose true item is a number-only row, per year), though the measurement itself is M5's as the outline's milestone list has it.
  Rationale: the outline draws a new two-reader sample of 60 rows "if fewer than 30 such rows exist for 2010". A new reading does not fit beside the scorecard in one session, so the directing session needs the count before M5 starts; if it is under 30, M5 is split in place in Progress (the scorecard done; the reading remaining), as `plans/PLANS.md` allows.
  Date/Author: 2026-12-30, the author.

- Decision (author): the number-only measurement is made in two steps. A program sets, for each usable row, the agenda text the apply gave it beside the vote's passage of the minutes and reports the signs they share (a dollar amount with cents, a case number, words of five letters or more). A row that shares an amount or a case number is `same item`. Every other row is read by the session against the passage and proposed `same item`, `another item` or `cannot tell`. The rate is `another item` over the rows; `cannot tell` is reported apart. The verdicts are proposals until the operator rules at M6.
  Rationale: the outline names the three signs and the comparison by program and gives no rule for a row that shares none. Minutes of 2010 may be read by eye. Decision `0176` holds that verdicts are proposals until the operator rules.
  Date/Author: 2026-12-30, the author.

- Decision (author): M5's cache and outputs, and M7's, live in one run directory outside the repository, `/home/thinkdarrell/docket-pub-runs/item-text` (`$RUN`), made by the directing session, with `agendas/`, `minutes/` and `out/`. The runbook gives `--cache "$RUN/agendas"` so the city is asked for each agenda once.
  Rationale: the outline says the record files and the export are "kept outside git" and that the cache is seeded from the two run directories; it names no place.
  Date/Author: 2026-12-30, the author.

- Decision (author): M7's record and M8 are written after the code pull request has merged, on whatever branch the directing session gives them; this file stays in `plans/active/` until the directing session moves it.
  Rationale: the outline has the code pull request merge at M6 and the apply follow. No session pushes, opens a pull request or merges, so the branch is the directing session's to arrange.
  Date/Author: 2026-12-30, the author.

- Decision (author): for the canary's "`ingest` run read-only on three applied meetings would change no row", M0 names the command by which ingest can be run on one meeting without writing, from the code. If there is none, the runbook uses instead a read of the three meetings' item rows (id, and an md5 over the six columns) before the apply's next morning and after the worker's run, compared.
  Rationale: the outline calls it "a named ingest check" and does not name the command; the author did not find one and did not search every script. Ingest stores a meeting's items `ON CONFLICT (meeting_id, external_id) DO NOTHING` and never rewrites their text (`docs/specs/item-text.md`, "Where an item's text comes from"), so the comparison observes the same thing after the fact.
  Date/Author: 2026-12-30, the author.
- Decision (operator, recorded by the directing session): the outline is approved with the defaults of its seven open questions.
  Rationale: the directing session gave the operator revision 3 of the outline (`docs/research/2026-12-30-item-text-2008-2023/operator-approved-outline.md`) and named as decisions to check: the pause of the remaining matching rule before 2024, the 3% bar for number-only rows, a year held for the operator's ruling when the guard withholds more than 5% of its rows or it stays over the stop line with unexplained misses, and that adding items to meetings with none, filling `section` and re-running the stale AI rows are not in this plan by default. The operator's answer, whole: "this all looks good". The directing session then wrote that the approval was recorded as accepting the defaults and asked to be told if any should change; the operator's answer, whole: "perfect". So each default stands until a later word changes it. The author's finding that the pause does not stop the consent paths (Surprises) was made after that approval and has not been put to the operator; it is put with M0's count, before M1 merges.
  Date/Author: 2026-12-30 (UTC), the operator in words; the directing session.
- Decision (directing session): the read-only production statements P1, P2 and P3 were run before M0 and saved.
  Rationale: run on 2026-12-30 with `PGOPTIONS='-c default_transaction_read_only=on'` from the main checkout, each into `/home/thinkdarrell/docket-pub-runs/item-text/out/`: `p1-2023-meetings-by-source.txt` (clip council 27 meetings, 24 with an agenda link; youtube council 24, none with one; youtube committee 107, none), `p2-requeue-cost-per-item.txt` (cost 54.4135 over 5,708 items, 0.0095 an item), `p3-waiting-votes-by-year.txt` (sixteen lines, 2008 to 2023, from 62 in 2023 to 580 in 2009). P3 was run now and not with M5's dry runs so that M0 has the count the consent question needs; the second file P3 speaks of (ids and consent phrases) waits on the script M0 commits. Both copies' run directories are present.
  Date/Author: 2026-12-30 (UTC), the directing session.
- Decision (M0): the starting `./tools/verify` was run, not read from the plan, and one file was written before it finished.
  Rationale: the plan names no commit with a passing run. Run at `d4b40680` on 2026-12-30 (UTC) with a clean tree: `verify: all 7 checks passed in 111s.` The slip: `docs/research/2026-12-30-item-text-2008-2023/m0-scripts/consent_votes.py` was created while the run was in its transcriber check, before the exit line; no check of `./tools/verify` collects a file under `docs/research/`, and the test tiers had already finished, so the run measured the starting tree's code and tests. No file under `src`, `scripts`, `tests` or `plans` was touched before the exit line.
  Date/Author: 2026-12-30 (UTC), the M0 session.

- Decision (M0): the script the directing session runs on production is `docs/research/2026-12-30-item-text-2008-2023/m0-scripts/waiting_votes_listing.py`, and it prints more than the three things statement P3's paragraph names.
  Rationale: Concrete Steps asks for "the ids, meeting ids and whether each vote's text holds one of `CONSENT_BLOCK_PHRASES`". M0 found that what decides whether the consent path links is the meeting's rows (no item at all; an `is_consent` row that is not a heading) and the vote's hidden links, so the listing adds, per vote, the clip, the date, the count of hidden links by reason, the meeting's count of items, of `is_consent` rows and of those that are not headings, and whether the minutes are adopted; and one summary line per year. It prints no text. It only SELECTs, calls `set_session(readonly=True)`, issues `SET TRANSACTION READ ONLY` first, prints the server's `transaction_read_only` and stops unless it is `on`. Run by this session on both copies: 910 and 1,828 lines, the per-year waiting counts equal P3's. Its place is `m0-scripts/`, as M0's scope has it (no file under `scripts/`).
  Date/Author: 2026-12-30 (UTC), the M0 session.

- Decision (M0): the consent count is given for three states of a meeting's rows, not the one the Plan of Work names.
  Rationale: the Plan of Work says "on the six applied years, as the copy stands". The copies as they stand also hold 693 rows that `--insert-empty` inserted (354 on the old copy, 339 on the second; the ids under `inserted` in the copies' `--applied` files), and every vote the path would link on a copy as it stands is in a meeting given its items that way. Read as written the figure would have been 9 votes for the six applied years and would have been taken for an effect of the text apply. So the script reports: before any apply (the plan's `old` values laid back, inserted rows left out), after the text apply only (inserted rows left out), and with the inserted rows (for 2009 and 2014, the saved plan's `inserts`).
  Date/Author: 2026-12-30 (UTC), the M0 session.
- Decision (M0): M0 proposes no change to M1's scope, and names three things for the directing session to put to the operator.
  Rationale: the consent path, the reason M1's scope was in question, links nothing after the text apply on the eight local-copy years, and the resolution-number tier remains the one path by which new text makes links there; so M1 stays the outline's. To put to the operator: (1) the consent count with its limits (eight years only; the production listing by `waiting_votes_listing.py` and M5's plans settle the other eight), and that `--insert-empty` is what would make the consent path link (12 votes, 442 links on eight years), which belongs with open question 2's follow-on pass; (2) that the rows whose AI lines go stale are on the order of 15,000 to 20,000 for eight years and not 2,846 in all, with the production statement that settles it, before open question 3 is priced; (3) open question 5 again, since the parser's section passes the 95% test, with what the label does and does not say. The session changed no milestone's text.
  Date/Author: 2026-12-30 (UTC), the M0 session.

- Decision (M0): there is no command that runs ingest on one meeting without writing, so the canary uses the fallback of the entry above (the md5 comparison of the three meetings' rows).
  Rationale: `ingest_municipality` has no dry run and no script calls it; `scripts/correct_agenda_chapter_ids.py --dry-run` writes nothing but chooses its own meetings and asks the city for each. The README's section 7 has the detail, and what the comparison must show: ingest can change only `video_timestamp_seconds` and `external_id` of a stored row.
  Date/Author: 2026-12-30 (UTC), the M0 session.

- Decision (M0): three programs beyond what the Plan of Work names were committed under `m0-scripts/`: `plan_figures.py`, `copy_counts.sql` and `run.sh`.
  Rationale: the Plan of Work asks for figures "from programs it commits under `m0-scripts/`". The saved plans' totals answer three of its questions (what a requeue would queue, the hearing reader's forecast, the adoption sweep), the copies' columns answer the AI-row question, and `run.sh` writes `m0-figures.txt` whole so that a second run can be compared; it was run twice and gave the same md5.
  Date/Author: 2026-12-30 (UTC), the M0 session.
- Decision (directing session): after M0, two read-only production runs, and M1's scope stays as written.
  Rationale: run on 2026-12-30 with `PGOPTIONS='-c default_transaction_read_only=on'`, saved in `/home/thinkdarrell/docket-pub-runs/item-text/out/`. (1) `p4-ai-rows-before-2024.txt`: of 49,639 Birmingham items of meetings before 2024, 32,574 hold a `headline`, 33,057 are `completed`, 8,377 `data_quality_skipped`, and 2,847 hold `ai_generated_at`. The outline's "2,846 rows have AI lines" was the directing session's own count of `ai_generated_at` and is wrong as a count of rows with AI lines; the stale rows after the apply are of the order of 32,574, and at P2's 0.0095 an item a re-queue of the completed and skipped rows of all sixteen years is of the order of 390 dollars, not 27. Open question 3's default (no re-queue until after step 4) is unchanged; its price is what changed, and the operator is told. (2) `p3-waiting-votes-listing.tsv`, M0's `waiting_votes_listing.py` (it printed `# transaction_read_only=on`): 5,415 waiting votes of 2008 to 2023, 37 of them consent-agenda votes; 28 of the 37 are in a meeting that holds no item; none of the 37 is in a meeting that holds an `is_consent` row that is not a heading. So today the consent path links none, a text apply can make it link at most the 9 whose meeting holds items, and only where the apply flips a row of that meeting to consent; M0 found none on the eight local years (of the 9, by this listing: 2010 one, 2011 two, 2012 four, 2015 one, 2020 one; only 2010's is in a year the copies hold). M5's dry runs give the flips for every year, and M5 states for each of the 9 whether its meeting gains a consent row. M1 therefore pauses the resolution-number tier only, as written; the consent path is a question for `--insert-empty` (open question 2), where M0 counts 442 links on the eight years.
  Date/Author: 2026-12-30 (UTC), the directing session.
- Decision (M1): the starting `./tools/verify` was not run; it is read from the plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names a commit with a passing run and nothing but the plan differs. The plan names `4cc96e35` (M0's closing run, `verify: all 7 checks passed in 111s.`). At `f0532c2c`, before any edit, `git status --short` printed nothing and `git diff --stat 4cc96e35 HEAD -- . ':(exclude)plans'` printed nothing. The milestone's closing run is made.
  Date/Author: 2026-12-30 (UTC), the M1 session.

- Decision (M1): what differs from `origin/main` in the files M1 touches, observed before any edit, and so which of M1's commits can be taken to a branch cut from `origin/main`.
  Rationale: the directing session wants M1 as a pull request of its own against `main`, ahead of this branch, which is stacked on two unmerged ones. After `git fetch origin` (`origin/main` at `e0313584`, merge base `c0a2772c`), `git diff --stat origin/main HEAD -- <file>` printed nothing for `src/docket/analysis/vote_matcher.py`, `src/docket/services/heading_links.py`, `src/docket/services/vote_number_recovery.py`, `src/docket/services/minutes_reread.py`, `src/docket/services/vote_numbers.py` and the four test files of M1's scope. It printed a difference for two files, not the one the plan's author found: `docs/specs/votes.md` (50 insertions, 1 deletion, in three hunks: line 3, the two sections this branch adds after the paragraph that ends "Headings, hidden links and votes with no item", and two paragraphs added at the end of "Tests that pin this") and `docs/DEBT.md` (36 insertions, 23 deletions; `origin/main`'s table ends at `D286`, this branch's at `D289`). `tests/removals/birmingham-item-text-2008-2023/` and the decision record are new files. So the session keeps the tests, the code and the removals file in commits that touch no file differing from `origin/main` but this plan; edits `docs/specs/votes.md` only on lines that are the same on both sides (the two paragraphs on the tiers, the one sentence of the runbook paragraph that names the number tier, and the one tests paragraph of that section); and puts the debt row, which must stand at the end of a table whose last rows differ, in a commit of its own.
  Date/Author: 2026-12-30 (UTC), the M1 session.

- Decision (M1): the tests of M1 that are under a city of the test file's own give the matcher's set of paused cities that city's slug, and one test of each rule that must not change is kept beside the failing ones.
  Rationale: the pause names `birmingham`, and the three service test files seed their rows under a city of their own (`test_heading_links`, `test_vote_number_recovery`, `test_minutes_reread`), so that no row of theirs meets another file's. Each such test first asserts that `birmingham` is in `NUMBER_TIER_PAUSED_CITIES` as the module ships it and then replaces the set with its own slug by `monkeypatch.setattr`, which fails while the attribute does not exist; that the set holds `birmingham` and nothing else, and that a Birmingham meeting seeded on the suite's database is not filed, is pinned in `tests/unit/test_vote_matcher.py`, whose `_seed_meeting` seeds under Birmingham. Fourteen tests were added in the commit that holds this entry, the plan's nine among them; run there by the plan's command (suffix `m1`), the four files printed `13 failed, 358 passed`. The thirteen fail for want of the two constants or the keyword (four `AttributeError` on `NUMBER_TIER_PAUSED_CITIES`, two `ImportError`, five `TypeError` on `city_slug`, two `DID NOT RAISE TypeError`). The one new test that passes there, `test_would_link_counts_a_vote_of_a_meeting_before_2024_of_a_city_not_paused`, pins behaviour the pause must not change and is held by a removal.
  Date/Author: 2026-12-30 (UTC), the M1 session.

## Outcomes & Retrospective

As authored on 2026-12-30 (UTC), nothing has been executed and there is no outcome to record. Each milestone adds a dated paragraph here when it lands. The closing retrospective is written by the directing session, not by M8.

M0, 2026-12-30 (UTC). The audit is written (`docs/research/2026-12-30-item-text-2008-2023/README.md`, `m0-figures.txt`, `m0-scripts/`), with no change under `src`, `scripts` or `tests`. What it settled: the consent path, which the author feared would link old consent votes once the apply flips `is_consent`, links none of the 14 waiting consent-agenda votes of the eight local-copy years after the text apply, because twelve of them sit in meetings with no agenda item and the other two in meetings with no consent row that is not a heading; it would link 12 of them (442 links) only if `--insert-empty` ran, which is not in this plan by default. A hearing dated in the past cannot surface (two predicates quoted). There is no read-only single-meeting ingest command; the canary uses the row comparison. The parser's section passes the 95% test in every year, so open question 5 returns to the operator. What it unsettled: the outline's 2,846 AI rows; on the copies the eight years' plans change 15,552 `completed` rows, so a re-run costs on the order of 150 to 190 dollars for eight years at 0.0095 dollars an item, not 27 dollars in all, and what production's 2,846 counted is not established. What remains unknown: the consent count for 2008, 2011, 2012, 2015, 2017, 2019, 2020 and 2023, which the committed listing script (for the directing session, read-only on production) and M5's dry-run plans answer. M1's scope is unchanged. Next: M1.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python 3.10 service (Flask, PostgreSQL, deployed on Railway) that collects city council meetings, their agenda items and their votes and shows them on a website. For Birmingham, Alabama, a meeting comes from Granicus, the city's video archive; an archived meeting is a "clip" and its `meetings.external_id` is all digits. Agenda items are rows of `agenda_items`; votes come from the clerk's minutes and are rows of `votes`; a link between the two is a row of `vote_agenda_items`. A cron worker (`src/docket/worker/tasks.py`) runs the daily work: ingest, the item AI pipeline, and the vote matcher (`src/docket/analysis/vote_matcher.py`).

### The terms this plan uses

A clip: a meeting, named by its Granicus id.

A marker: the clerk's label at the start of a stored title, such as `CONSENT ITEM 13.` (`leading_marker` in `src/docket/analysis/agenda_match.py`). A player row is a stored row whose title begins with a marker; before its text is matched it has no description. A bare marker is a title that is only a marker. A heading is a row with no marker and no description (`ROLL CALL`; `is_heading`).

An outcome: what `match_rows(stored_rows, parsed_items)` in `src/docket/analysis/agenda_match.py` gives each stored row of one meeting against the items `parse_agenda` finds in the agenda PDF's text. There are eight: `pdf_row`, `not_an_item` (a heading), `matched_text` (the stored words agree with the PDF item of the marker's number), `matched_number_only` (a bare marker, matched by its number and nothing else), and the four unmatched ones, `not_in_pdf` (the PDF prints no item of that number), `addendum_bare` (a bare marker that says ADDENDUM), `text_differs` and `tail_differs` (the stored words do not agree with the PDF item of that number). `MATCHED` and `UNMATCHED` in that module name the two groups.

The stop line: `UNMATCHED_STOP_SHARE`, 0.05, in `src/docket/services/agenda_text.py`. When the unmatched rows are more than 5% of the rows with a marker over a window, the plan's `stop` is true, `dry-run` prints `STOP: unmatched share <x>% is above 5%` and exits 4, and `apply` writes nothing. A single meeting above 25% (`MEETING_SKIP_SHARE`) is skipped and listed.

The six columns: `title`, `description`, `is_consent`, `sponsor`, `dollars_amount`, `topic` (`_COLUMNS`), which the apply sets in one statement per meeting.

A shifted row, a clerk's note, the codes `addendum`, `clerk_note`, `gap`, `differs`, and `version_mismatch`: defined in the Plan of Work of M2 and M3, where they are built.

A twin: one of the meetings that share their minutes with a meeting of another day (`D263`); in the years whose minutes have been read they are clips 453, 454, 952 and 953 (`TWIN_CLIPS` in `src/docket/services/vote_pilot.py`).

The old copy: the local PostgreSQL database `docket_pilot_votes`, Birmingham's meetings of 2010, 2016 and 2022, with its run directory `/home/thinkdarrell/docket-pub-runs/vote-pilot` (`$OLD`). The second copy: `docket_pilot_fixes`, 2009, 2013, 2014, 2018 and 2021, with `/home/thinkdarrell/docket-pub-runs/vote-fixes` (`$NEW`). `D269` describes both. The eight local-copy years are those eight.

The directing session: the session that starts each milestone session, runs `tools/judge-milestone` before and after it, talks to the operator, records the operator's rulings in this plan's Decision Log, and alone reads production. A milestone session does none of that. The operator: the person who owns production and rules.

Read by eye: a session saw the words. A program that prints counts has not read.

### The standing rules, restated

Production writes, deploys and vacuums are the operator's, from the operator's machine. A milestone session opens no production connection, read-only or otherwise; where a milestone needs a figure of production, the directing session or the operator runs the read with `PGOPTIONS='-c default_transaction_read_only=on'`, saves the output under `$RUN/out/`, and the milestone works from the saved file.

The developer's local database `docket_db`, which the worktree's `.env` names, is never written, and the `postgres` maintenance database is never queried. Tests run only on `docket_test_*` databases made by `tools/test-db`; `tests/conftest.py` refuses any other.

Minutes may be read by eye only for 2010, 2016 and 2022 and for the tuning meetings of 2013, 2018 and 2021, the twins (clips 453, 454, 952, 953) excluded. For every other year: commands, agenda PDFs and stored titles only. Nothing of 2009 or 2014's run files is printed or read by eye (the Decision Log says what a program may do with them). A tuning meeting is one whose class is `tuning` by `meeting_class` in `src/docket/services/pilot_snapshot.py`.

Git hooks are never bypassed. Every commit of a milestone changes this plan file (decision `0037`). No session pushes, opens a pull request, merges, or runs `tools/judge-milestone`. The closing retrospective and the move of this file to `plans/completed/` are the directing session's.

Commits are made as Darrell Nance <hello@docket.pub> (`git -c user.name="Darrell Nance" -c user.email=hello@docket.pub commit`), each message ending with the attribution line the session's own instructions give.

### What the code says

`scripts/match_agenda_text.py` is the command line, with four sub-commands today: `fetch`, `dry-run`, `apply`, `requeue`. Its docstring gives every line each prints. `fetch`, `dry-run` and `apply` take `--city`, `--since`, `--until` and `--cache DIR` (default `data/archived_agendas/text-backfill`); `fetch` takes `--seed DIR`, `--delay` (never under 2.0 seconds) and `--retry-skipped`; `dry-run` takes `--out FILE` and `--insert-empty`; `apply` takes `--applied FILE` (required), `--yes` and `--insert-empty`. `dry-run` exits 0, or 4 after the `STOP:` line; `apply` exits 0, 4 after the `STOP:` line with nothing written, 1 when the size refused or stopped it or a meeting faulted; both exit 2 for an unknown city. `requeue` queues changed rows for the item AI pipeline and leaves meetings before `AI_RERUN_SINCE` (2025-01-01) alone unless `--since` says otherwise. `_plan(args)` calls the service exactly as it did before `--insert-empty` existed when the flag is absent; M2 to M4 keep that property for their own flags.

`src/docket/services/agenda_text.py` owns the reads and the write. `_window` takes the city's council meetings whose `external_id` is all digits. `plan_window(slug, since, until, cache_dir, insert_empty=False)` reads the stored rows in a transaction it declares read-only, and for each meeting: reads the cached text (`_cached`); skips for `no agenda`, `fetch failed`, `not fetched`, `no stored items` (unless `insert_empty`), `no marker found in the text` (the parser found no item; a nearly empty file falls here today), `number twice in PDF`, or `unmatched share above 25%`; else plans its `changes` (one per row whose six columns would differ, with `old` and `new`), its `unmatched` rows (with the stored title, the PDF title and where they first differ), its `inserts` and its `merge_groups`. The totals count rows by outcome and the unmatched share over every meeting compared, the ones skipped for their share included, and everything else over planned meetings. `apply_window(plan, applied_path, report)` refuses when `stop` is true or the database is above 800 MB (`MAX_DATABASE_BYTES_TO_START`), reads the size again before every meeting, and for each planned meeting calls `_apply_meeting`: one `UPDATE` (`_APPLY_SQL`) guarded so that a row is written only while its title and description are still the ones the plan read, then one insert per missing item. A meeting with at least one PDF row and no marker row gets, as inserts, the PDF items no stored row holds, with or without `--insert-empty` (`matched.missing_items`). After `_apply_meeting` returns, and outside the `try`, `_append` writes the meeting's line to the `--applied` file: `{"slug", "meeting_id", "clip", "date", "updated", "inserted", "refused"}`, ids only. If the append fails the text is written and the record does not name the meeting; that is `D246` part (a). There is no undo. `agenda_items` has no `updated_at`; `agenda_items.section` exists and nothing writes it (`docs/specs/item-text.md`, "The section an item stands under").

`src/docket/analysis/agenda_match.py` holds the match, with no database and no network. `_compare(title, marker, parsed_title)` is the text comparison: the stored text after the marker and the PDF title are reduced to lower-case letters and digits, the first 40 such characters of the PDF title must be found in the stored text, and the two must agree from there to the end of the shorter. `mend_misdecoded` reads stored text that was decoded wrongly before comparing. `new_values` gives what a matched row would hold: for a bare marker, the stored title, a line break, and the PDF's title. A bare marker has no word, so nothing on the row confirms its number (`D272`).

`src/docket/analysis/vote_matcher.py` is the daily matcher. `first_tier_match(vote, items, *, council_surnames, archived, meeting_date)` is the one owner of the order of its four text tiers: the resolution number (`_try_resolution_match`: the vote's own number and each number its passage cites, searched in each item's title and description, the first number exactly one item holds), the item number (not asked for a clip), shared facts, and title similarity. For a meeting held before `TEXT_TIERS_FROM` (2024-01-01, decision `0167`) the last two are not asked. So for a Birmingham meeting before 2024, which is always a clip, the resolution-number tier is the only one of the four still asked. `_match_substantive` writes what `first_tier_match` answers. `_match_consent_block` and the timestamp rule do not read the date (Surprises). The callers are listed in Surprises.

`docs/specs/item-text.md` states the match, the dry run's two thresholds, what the apply writes and never writes, and the known limits, among them that a year over 5% is not applied at all (2009 at 8.56% and 2014 at 5.21% on a local copy) and that `--insert-empty` does not ask whether the cached file is an agenda (clip 1434). `docs/specs/votes.md`, "Headings, hidden links and votes with no item", states the tiers, the cut before 2024 and which listing asks with the date; M1 edits that section. "The passage-to-item matcher" there states the matcher step 4 will run and its measurement; this plan does not touch it.

`docs/runbooks/birmingham-fix-the-record.md` is the operator's runbook for 2024 to 2026 and the model for M6's: where every command is run (the Legion, a WSL terminal, the main checkout `/home/thinkdarrell/docket-pub` on a clean `main`, `DATABASE_URL` set from `railway variables --service docket-web --kv`), the stop conditions of each step, "What a session ran", and a Record. Its merge step (step 6) is not run for 2008 to 2023: the dry run reports merge groups and nothing is merged.

Decision `0167`: the two text tiers are off before 2024, by a date and not a test of the items' text, so that restoring the text does not turn them back on; the resolution-number tier was left on for every year. M1's pause is its companion. Decision `0175`: in step 4 only links by `consent_section`, `case_number` and `text` of the measured matcher are written without a ruling; a proposal by `cited_number` (a number the vote cites, which is what the daily resolution-number tier links by) goes to the hand-rulings queue as a suggestion. That is why the pause is needed. Decision `0176`: how a measurement is read: rules fixed at a named commit, two independent blind readers a row and a third where they differ, one conventions file committed with its hash before any row is drawn, readings committed before any comparison, verdicts proposals until the operator rules. A new reading in M5 follows it.

### The local data

The figures of the outline's section 2 came from the dry-run plans the two earlier plans saved before each apply. On the old copy: `$OLD/out/agenda-plan-2010.jsonl`, `$OLD/out/agenda-plan-2016-with-the-mend.jsonl` and `$OLD/out/agenda-plan-2022.jsonl` (the files `$OLD/out3/agenda-plan-<year>.jsonl` were made after the apply and show no row to change). On the second copy: `$NEW/out/agenda-plan-<year>.jsonl` for 2009, 2013, 2014, 2018 and 2021, made with `--insert-empty`, so a meeting entry that carries `"whole_agenda": true` is a meeting with no stored item and is left out of every figure of this plan that is not about such meetings. A plan file's first line holds the totals; each line after it is one meeting with `status`, `rows_by_outcome`, `changes`, `unmatched`, `inserts` and `merge_groups`. The cached agendas are `$OLD/agendas/<clip>.pdf` and `<clip>.txt` and the same under `$NEW/agendas/`; the cached minutes are `$OLD/minutes/minutes-<clip>.txt` and the same under `$NEW/minutes/`.

What those plans show, from the outline's section 2 (local copies, computed on 2026-12-30 over planned meetings). Number-only matches: 1,981 in 2009 and 1,819 in 2010, against 46 (2013), 98 (2014), 42 (2016), 6 (2018), 57 (2021) and 133 (2022); 2008, 2011 and 2012 are unknown. Of the worded rows that differ from the PDF item of their number, 41 of 50 in 2009 and 41 of 59 in 2010 hold eight words or fewer after the marker; a guard that counted raw disagreements would withhold 712 of 1,981 and 760 of 1,819 of those years' number-only rows. `not_in_pdf` rows: 129 in 2009 across 38 meetings and 112 in 2014 across 33, no meeting with more than 12. On the local copies `items to insert` was 0 for every year without `--insert-empty`. The other eight years (2008, 2011, 2012, 2015, 2017, 2019, 2020, 2023) have not been dry-run by anyone.

The existing blind readings, for the number-only measurement: the pilot's samples under `docs/research/2026-12-28-vote-linking-pilot/part-two/` (`tuning-sample.tsv`, `tuning-sample-2.tsv`, `reserve-sample.tsv`, `final-sample.tsv`, each with a blind table beside it) for 2010, 2016 and 2022, and the rehearsal sample `docs/research/2026-12-29-vote-linking-fixes/rehearsal-sample.tsv` for the tuning meetings of 2013, 2018 and 2021. The final sample of that second directory is of held meetings and is not used.

Figures of production the outline gives, each read-only on 2026-12-30 by the directing session: the database is 440 MB and `agenda_items` 178 MB; 2,846 of 49,639 Birmingham items before 2024 have AI lines; 5,443 votes wait for an item; on 2026-12-29 the resolution-number rule filed one vote of a meeting before 2024. Three years added 22 MB unvacuumed on a copy (`D239`), so the outline puts sixteen years on the order of 120 MB.

### Debt rows this work passes

Found by `grep` in `docs/DEBT.md` for each file the Plan of Work edits and by reading the rows the outline names. M8 gives each a dated line.

`D239` (titles before 2024 stay cut): this plan is its payment; cleared or rewritten to what is left. `D246`: part (a), the order of the write and the record in `apply_window`, was re-deferred to this plan and is paid by M4; part (b) is already paid. `D272` (text given on the number alone): M3's guard and M5's measurement are its payment; the quarantined meetings per year are what is left. `D278` (the item side): its item on a year over the stop line is answered by the explained share; `--insert-empty` on production is deferred by default (open question 2); the row is rewritten to what is left. `D287` (an agenda file that is the minutes): paid by M2's check. `D288` (the readers of inserted rows): the trace is M0's; the row is cleared or rewritten. `D289` (which years are spent): rewritten if any year's minutes were read; a new two-reader sample of 2010 in M5 spends nothing new, since 2010 is spent. `D263` (the twins): not tripped; the five twin pairs share minutes and votes, not agenda items, and step 2 treats them as any meeting and lists their ids. `D269` (the two copies and run directories): this plan wants both kept until it closes, which the row asks a plan to say before any drop; the directing session tells the operator before M0. `D275` (the text tiers off before 2024): not paid; M1 adds its companion and a row of its own.

### Work in flight, and sequencing

This branch, `plan/birmingham-item-text-2008-2023`, is cut from `plan/birmingham-vote-linking-fixes`, which holds the code of pull requests #237 and #241; the decoding mend (`mend_misdecoded`) and `--insert-empty` live there. The outline's first precondition is that #237 and #241 are merged or the branch is cut from #241's branch; the second is met. Its second precondition is that the pause of M1 is deployed before the first production apply. The files M1 edits under `src` and `tests` are the same on this branch and on `origin/main` (the author ran `git diff --stat origin/main HEAD` over them on 2026-12-30; only `docs/specs/votes.md` differs, by sections M1 does not edit), so the directing session can build M1's pull request on `origin/main` from those paths.

### What follows this plan

Step 3 of the effort (each vote's own passage on production) and step 4 (the rematch), the twins' cleanup (`D263`), and, by the default of open question 2, a follow-on pass that runs `--insert-empty` on production once the text is in and M0's trace is read. The count of quarantined meetings per year is carried to step 4 as meetings whose items still lack agenda text.

## Plan of Work

### Before M0, the directing session

It confirms both copies and both run directories are there (the guard lines of Concrete Steps print `docket_pilot_votes` and `docket_pilot_fixes`), tells the operator this plan wants them kept (`D269`), makes `$RUN` with its three directories, and runs the read-only production statements P1 and P2 of Concrete Steps into `$RUN/out/`. It records in the Decision Log that the operator's approval accepted the defaults of the open questions, or any later word that changes one. It runs `tools/judge-milestone snapshot` on this plan before each milestone session and `judge` after.

### M0. The read-only audit

Scope: the research directory `docs/research/2026-12-30-item-text-2008-2023/` (a `README.md`, `m0-figures.txt`, `m0-scripts/`) and this plan. No file under `src`, `scripts` or `tests` changes. The copies are read with `PGOPTIONS` read-only; nothing is written to them.

The session writes, in the README, a section for each of these, from the code and from programs it commits under `m0-scripts/`:

The worker's task list (`src/docket/worker/tasks.py`): each task that reads `agenda_items` of a meeting before 2024, and what new text on such a row does to it, with the function and file for each. The search trigger and the hearing reader (`src/docket/enrichment/hearings.py`, `src/docket/services/hearings.py`, `scripts/backfill_hearings.py`) are among them.

The readers of an item with no video time (`D288`): the meeting and item pages (`src/docket/web/public.py`, `src/docket/services/query.py`), search, the item AI pipeline (`src/docket/ai/worker.py`) and what it would spend on rows new to it, daily ingest run again on such a meeting (`src/docket/services/ingest.py`, the Granicus adapter), and the hearing reader. For each: what it does with a row of an archived meeting whose `external_id` is `agenda-<clip>-<number>` and whose video time is NULL, read from its code.

What the agenda parser yields as a section: for each of the eight local-copy years, by `item_sections` of `src/docket/analysis/agenda_parser.py` over the cached agenda texts, the share of parsed items that get a section, the share whose section is one of the headings the agenda prints, and how often it is empty or a page artefact. The outline's test: if at least 95% of items get a section label that is a heading the agenda prints, filling `section` is put to the operator (open question 5); otherwise it stays with step 6 of the effort. The session reports the figure per year and overall and says which side of 95% it is.

2023's meetings by source, and the cost of re-running the 2,846 AI rows: from the directing session's saved outputs of P1 and P2, named by path. The session does not open production.

That a hearing dated in the past cannot surface: from the code of `/al/<slug>/coming-up/`, its `.ics` and the hearings feed (`upcoming_hearings_rss` in `src/docket/web/public.py`, and what `docs/specs/coming-up.md` names), the predicate that keeps a past date out, quoted with file and line; or, if there is a path by which one can surface, that path, as a Surprises entry for the operator.

The waiting consent-agenda votes (the first Surprises entry): for each of the eight years, the votes with `source = 'minutes_text'`, no `minutes_reader`, no `no_item_reason` and no active link that `_classify_vote` calls `consent_block`, and of those the ones whose meeting holds, after the planned apply, at least one row with `is_consent` true that is not a heading (on the six applied years, as the copy stands; on 2009 and 2014, by the saved plan's new values). Counts and clip ids only.

The ingest check for the canary: the command by which ingest can be run on one meeting without writing, or that there is none (the Decision Log's fallback).

The twin clips' ids, listed for M5's report.

### M1. The matcher pause

Scope: `src/docket/analysis/vote_matcher.py`; the callers `src/docket/services/heading_links.py`, `src/docket/services/vote_number_recovery.py`, `src/docket/services/minutes_reread.py` (only where it passes arguments through `_next_match`); their tests `tests/unit/test_vote_matcher.py`, `tests/services/test_heading_links.py`, `tests/services/test_vote_number_recovery.py`, `tests/services/test_minutes_reread.py`; `docs/specs/votes.md` ("Headings, hidden links and votes with no item"); one decision record; one row of `docs/DEBT.md`; the removals file `tests/removals/birmingham-item-text-2008-2023/m1.json` (created by this milestone); this plan. Nothing else, and nothing of the agenda-text command, so that the change stands alone.

Tests first, committed failing in a commit of their own. In `tests/unit/test_vote_matcher.py`: (1) `first_tier_match` for a vote whose cited number exactly one item holds, with `city_slug="birmingham"` and a day of 2012, answers None; (2) the same vote and items with a day of 2024 answers that item by `resolution_number`; (3) with `city_slug="birmingham"` and `meeting_date=None` it answers the item; (4) with another city's slug and a day of 2012 it answers the item; (5) on the suite's throwaway database, `_match_substantive` over a seeded Birmingham meeting of 2012 with such a vote writes no link, and over the same seeded in 2024 writes one. In `tests/services/test_heading_links.py`: (6) the listing's `next_match` for a vote of a Birmingham meeting before 2024 that only the number tier names is None. In `tests/services/test_vote_number_recovery.py`: (7) `plan_recovery`'s `would_link` does not count a vote of a Birmingham meeting before 2024, and counts the same vote in a meeting of 2024; (8) `found_again` for a standing link of a meeting before 2024 is still true when the number names its item. In `tests/services/test_minutes_reread.py`: (9) the link rule, asked without the date, still keeps a link the number tier names in a meeting before 2024, and the `next_match` it prints for a vote left with no link there is None.

Then the code. Beside `TEXT_TIERS_FROM`: `NUMBER_TIER_PAUSED_BEFORE = date(2024, 1, 1)` and `NUMBER_TIER_PAUSED_CITIES = frozenset({"birmingham"})`, with a docstring that names the decision and the lift. `first_tier_match` gains the keyword `city_slug: str | None`, with no default, and does not call `_try_resolution_match` when the slug is in the set and `meeting_date` is not None and before the date. `_match_substantive` reads the municipality's slug with the meeting's `external_id` and date and passes it. `heading_links.py` and `_next_match` pass the slug of the vote's city. `plan_recovery`'s `would_link` is not counted for a vote the pause covers. `still_found` in `src/docket/services/vote_numbers.py` and `found_again` are left as they are, and that file is not edited. The module docstring of the matcher, the docstring of `first_tier_match`, and the passages of `heading_links.py`, `vote_number_recovery.py` and `minutes_reread.py` that describe the tiers are brought up to what the matcher now does: before writing, the session greps `src`, `scripts` and `docs/specs` for the words the old rule is stated with (`resolution-number tier`, `the number tier`, `by the resolution number in a meeting of any year`, `TEXT_TIERS_FROM`) and lists each hit in its Decision Log entry as an edit or a leave-alone.

The record. A decision in `docs/decisions/` (numbered by the rule of the Decision Log): for a Birmingham meeting held before 2024-01-01 the daily matcher does not ask the resolution-number tier; why (full agenda text brings cited numbers into the items, and decision `0175` keeps links by a cited number off); the cost, stated plainly as the outline has it, corrected by what the code shows: from the deploy until step 4 the daily run links no substantive minutes vote of a Birmingham meeting before 2024, and the consent path and the video rule are not paused; and the lift: the pause ends when step 4's rematch has run for those years. `docs/specs/votes.md` says the same in the present tense. `docs/DEBT.md` gains one row whose trigger is that lift.

### M2. The agenda-file check and the explained share

Scope: a new module `src/docket/analysis/agenda_checks.py` and its tests `tests/unit/test_agenda_checks.py` (both created by this milestone); `src/docket/services/agenda_text.py`; `scripts/match_agenda_text.py`; `tests/services/test_agenda_text.py`; the removals file `tests/removals/birmingham-item-text-2008-2023/m2.json` (created); the research directory; this plan. Not `match_rows` or `new_values`, not the Granicus adapter, not the vote matcher.

The rules, as the outline's sections 3.2 and 3.5 have them.

The agenda-file check, one function run on each cached text before a meeting is planned, returning the flags that fit. `same_as_minutes`: the agenda text is byte for byte the meeting's cached minutes text (`<minutes cache>/minutes-<clip>.txt`); the one case known is clip 1434. `reads_as_minutes`: the text holds a roll-call tally (`Ayes:` with `Nays:`) or `upon the roll being called`, or a `RESOLUTION NO.` heading followed by an adoption line. `little_text`: fewer than 200 characters that are not white space; today such a file is skipped as `no marker found in the text`, and this counts it apart. `date_differs`: the date printed in the first 25 lines is more than one day from the meeting's date. `same_as_minutes` skips the meeting from the start, with a skip reason of its own. The other three are report-only: the plan lists every meeting each flags, and a flag becomes a skip only when the command is given `--skip-agenda-flag` with its name. Under `--insert-empty`, any flag blocks the insert for that meeting.

The codes, one for each unmatched row. `addendum` (explained): `addendum_bare`, or `not_in_pdf` where the row's number is above the highest number the PDF prints. `clerk_note` (explained): `text_differs` or `tail_differs` where the stored text after the marker is eight words or fewer and none of its words of five letters or more is in the PDF item. `gap` (unexplained): `not_in_pdf` where the number is at or below the PDF's highest. `differs` (unexplained): every other `text_differs` or `tail_differs`. A `gap` or `differs` row is never forced onto another item; it keeps its stored text and is listed. A clerk-note row and an addendum row keep all six columns as stored and are listed per year. A heading is never given item text.

Tests first, committed failing. In `tests/unit/test_agenda_checks.py`, each rule on small texts and rows the test builds: each of the four flags fires on its case and not on an ordinary agenda; a text with no date in its first 25 lines is not `date_differs`; a date one day off is not flagged and two days off is; each of the four codes on its case, with the two boundaries (a `not_in_pdf` row whose number equals the PDF's highest is `gap`; a worded row of eight words none of which is in the item is `clerk_note`, of nine words `differs`, and of eight words one of which, of five letters, is in the item `differs`). In `tests/services/test_agenda_text.py`, on the suite's throwaway database: a meeting whose cached agenda is its cached minutes is skipped with the new reason when `minutes_cache` is given and planned as before when it is not; a flagged meeting is planned without `--skip-agenda-flag` and skipped with it; under `insert_empty` a flagged meeting with no stored item is given no item; a window over 5% raw whose unexplained share is at or under 5% has `stop` true and is refused by `apply` without `--allow-explained` and written with it; a window whose unexplained share is over 5% is refused with or without it; the totals and each meeting entry hold the counts by code and the two shares; `--lists DIR` writes the files below; and the script without any new flag calls the service with the arguments it always passed.

Then the code. `plan_window` gains keyword arguments, each with a default that changes nothing (`minutes_cache_dir=None`, `skip_agenda_flags=()`, `allow_explained=False`), and its totals and entries gain the new keys. `dry-run` and `apply` gain `--minutes-cache DIR`, `--skip-agenda-flag KIND`, `--allow-explained` and `--lists DIR`, and print, after the lines they print today and without changing any of them: the raw share and the unexplained share per year; rows by code per year; one line per meeting whose raw share is above 0 with its two shares; the agenda-file flags by kind with the clips each names; and, as today, `STOP:` and exit 4 when the raw share is over 5%. With `--lists DIR` the dry run writes, per year of the window, `consent-flips-YYYY.tsv` (row id, stored value, new value, the marker's word, as the outline's section 3.7 asks), `explained-YYYY.tsv` (every unmatched row with its code, stored title and the PDF title), `explained-sample-YYYY.tsv` (the 20 rows of each explained code drawn by hash, stored title and PDF text only), and `agenda-flags-YYYY.tsv`. The script's docstring states every new line.

Then the figures, by `m2-scripts/` under the research directory, written to `m2-figures.txt`: for each of the eight local-copy years the rows by code, the raw and the unexplained share, the flags by kind with the count of meetings, and the consent flips. The six applied years from the saved plans and cached texts by the module's own functions; 2009 and 2014 by the command on the second copy, read-only, with `--minutes-cache "$NEW/minutes"` and `--lists` to a directory under `$NEW/out/` that the session does not open; and the script's figures for 2009 and 2014 set beside the command's. The session reads by eye, for the years it may, a sample of each code's rows (stored title and PDF title) and says in the README what it found; for 2009 and 2014 it reports counts only. Clip 1434 must come out `same_as_minutes`.

### M3. The number-only guard

Scope: `src/docket/analysis/agenda_checks.py`, `tests/unit/test_agenda_checks.py`; at most one added function in `src/docket/analysis/agenda_match.py` (a public form of `_compare`); `src/docket/services/agenda_text.py`; `scripts/match_agenda_text.py`; `tests/services/test_agenda_text.py`; `tests/removals/birmingham-item-text-2008-2023/m3.json` (created); the research directory; this plan.

The rule, as the outline's section 3.3 has it. A bare-marker row has no words, so the guard works on the meeting. A worded row is shifted when it differs from the PDF item of its own number (`text_differs` or `tail_differs`) and its words agree with a different item of the same PDF, by the existing text comparison applied to the other items. A clerk's note is not shifted; it agrees with nothing. A meeting with two or more shifted rows is `version_mismatch`: its number-only matches are not written, its text matches are, and it is listed with the shifted rows and the offset between the two numbers of each. One shifted row in a meeting is reported and not acted on. Report-only signals, printed per meeting for the operator's reading and never blocking: stored numbers the PDF lacks at or below its highest (`gap`), PDF numbers no stored row carries, and the count of each side. The guard applies to windows that end before 2024-01-01. If the guard withholds more than 5% of a year's rows with a marker, the dry run prints a `HOLD:` line and `apply` writes nothing for that window unless given `--allow-withheld`. A quarantined meeting keeps its stored text.

Tests first, committed failing. Unit: a row whose words fit another item of the PDF is shifted and the offset is the difference of the two numbers; a clerk's note is not; a row that fits its own item is not. Service, on the throwaway database: a meeting of 2012 with two shifted rows and three bare markers is planned with its text matches as changes, its three number-only rows listed as withheld and no change for them, and `apply` leaves those three rows as stored; the same meeting with one shifted row is planned whole and the row is reported; the same meeting dated 2024, in a window that ends in 2024, is planned as it was before this milestone, and the saved plan (`write_plan`) of a 2024 window is byte for byte the file the same rows gave at the commit before the code (the test holds the expected file as a fixture made at the tests' commit); a window whose withheld share is over 5% prints `HOLD:` and is refused without `--allow-withheld`.

Then the code, and the figures in `m3-figures.txt` by `m3-scripts/`: for each of the eight local-copy years, before and after the guard, the meetings that are `version_mismatch` (clip ids), the number-only rows withheld and their share of the year's rows with a marker, the meetings with exactly one shifted row, and the distribution of offsets; the six applied years from the saved plans and cached texts, 2009 and 2014 from the command, the two set side by side for those two years. For the years it may read, the session reads every `version_mismatch` meeting's shifted rows against the PDF and says whether each is a renumbering; for 2009 and 2014, counts and ids only. And the count the measurement needs: of the votes of the existing samples (the Local data paragraph) whose blind reading names a true item, how many name a row that was `matched_number_only` in the saved plan, per year, twins excluded.

### M4. The record, `undo` and `check`

Scope: `src/docket/services/agenda_text.py`, `scripts/match_agenda_text.py`, `tests/services/test_agenda_text.py`, `tests/removals/birmingham-item-text-2008-2023/m4.json` (created), this plan. The outline sizes this at two to three days of work, not half a day; if it will not fit one session it is split in place in Progress (the record and `undo` done; `check` and the runbook's tests remaining).

The rule, as the outline's section 3.8 has it. `apply` gains `--record FILE` (JSON lines). Before a meeting's transaction: one line `pending` with the run id, the meeting and, for each row, the six columns before and after; flushed and synced to disk. After the commit: one line `committed` with the row ids actually updated and those the guard left alone; flushed and synced. `--applied` keeps its format, written from the same step, so `requeue` reads it unchanged. `undo --record FILE [--meeting-id N]` is a dry run by default and writes with `--yes`, one transaction per meeting. A row is restored only when its six columns still equal the "after" values; otherwise it is left and listed. A `pending` line with no `committed` line is resolved by reading the row: equal to "after" means the commit happened, equal to "before" means it did not. `check --city --since --until` prints, per year: rows with a marker, rows holding agenda text, rows left by each code, and, with `--record FILE`, whether every `committed` row in the record still holds its "after" values. `apply` also gains `--hold-clips FILE` (one clip a line; such a meeting is skipped with the reason `held by ruling`).

Tests first, committed failing, on the throwaway database. The drill: apply; apply again (0 rows); undo; all six columns of every row equal the snapshot taken before; undo again (0 rows). The interrupted apply: a fault raised between the commit and the `committed` line leaves a `pending` line alone, and `undo` restores the meeting; a fault raised before the commit leaves a `pending` line and rows equal to "before", and `undo` changes nothing. A row another hand changed after the apply is left by `undo` and listed. `undo --meeting-id` touches one meeting. A failing append to `--applied` no longer loses the meeting: the record names it (`D246` part (a)). `check` on seeded rows prints the per-year figures, once before an apply and once after, and reports a row that no longer holds its "after" values. `requeue --list` reads an `--applied` file written beside a record exactly as before. And the runbook's lines: a test seeds a small Birmingham year, runs each line the runbook will print for one year in order with the runbook's flags (`dry-run`, `apply --record` without `--yes`, `apply --record --yes`, `check --record`), and asserts what the runbook will tell the operator to expect, once for a first run and once for a run resumed after a stop part way (an `apply` stopped after its first meeting and run again writes the rest, the record holds one `committed` line a meeting, and `check` is whole).

If open question 5 were ruled yes, `section` would be a seventh column of the apply, the record and the undo; by the default it is not built.

### M5. The sixteen-year dry run

Before the session, the directing session or the operator, from the operator's machine, with `DATABASE_URL` naming production and `PGOPTIONS='-c default_transaction_read_only=on'` (the lines are in Concrete Steps): seeds `$RUN/agendas` from the two run directories by copying their `.pdf` and `.txt` files, fetches the rest politely, copies the cached minutes texts into `$RUN/minutes`, dry-runs each year from 2023 down to 2008 with `--out`, `--lists` and `--minutes-cache`, and runs statement P3. Every output is saved under `$RUN/out/`. A year's exit status of 4 is expected where the raw share is over 5% and is recorded, not retried.

The session then works from the saved outputs and never from a production connection. Scope: the research directory (`m5-figures.txt`, `m5-scripts/`, the README) and this plan; code only if a parser fault is found, with a test, in the files M2 and M3 name.

One scorecard line per year, by a committed script over the saved plans and outputs: meetings, planned, skipped by reason, rows with a marker, matched by text, matched by number only, raw unmatched share, unexplained share, rows by code, meetings and rows withheld by the guard, agenda-file flags by kind, `is_consent` flips, items to insert, merge groups, hearings newly read, and the meetings with no stored items and the items they would be given. Without `--insert-empty`, `items to insert` must be 0 for every year; a year where it is not goes to the operator with the items listed. The twin clips' ids are listed. P3's count of waiting consent-agenda votes is reported per year.

Any year over the stop line is diagnosed from agenda PDFs and stored titles only. A parser fault goes back to M2's or M3's code with a test, and the directing session runs that year again.

The number-only error measurement, on 2010, by the two steps of the Decision Log, from the existing readings, with and without the guard: of the usable rows, how many carry another item's text. The outline's proposed bar is at most 3% of sampled number-only rows carrying another item's text (open question 6). If M3 counted fewer than 30 usable rows for 2010, a new reading is drawn from 2010's meetings only: 60 number-only rows whose item was voted on, each read against the minutes by two readers as decision `0176` requires (a conventions file committed with its hash before the draw, the readings committed before any comparison, a third reader where two differ), twins excluded; and M5 is split in place so that the reading is a session of its own.

The lists the operator will read at M6 (the samples of explained codes, the consent flips, the agenda-file lists) stay under `$RUN/out/`; the session names each by path in the README and does not copy text of a year it may not read into the repository.

### M6. The operator's gate, and the runbook

The gate is the operator's. The directing session brings the scorecard, the samples of explained codes for doubtful years, the consent flips, the agenda-file lists and the number-only measurement. For a year over 5% raw the operator reads 20 rows of each explained code for that year, drawn by hash, from the stored title and the PDF text only; if more than 2 of 20 are not what the code says, the code's rule is mended (back to M2, with a test) and the year is run again. The operator rules on the open questions and on each year: apply, apply with exceptions, or hold. The directing session records each ruling in the Decision Log in the operator's words.

Then a session writes `docs/runbooks/birmingham-item-text-2008-2023.md` (created by this milestone) from those rulings, on the model of `docs/runbooks/birmingham-fix-the-record.md`: where every command is run; the preconditions (the pause of M1 is live; the code is merged and deployed); the one-time export; for each year, newest first, the exact lines with the flags its ruling gives and the approved scorecard line to compare with; the two canary pauses; the stop conditions; the undo; an empty Record. It then runs every line that has no production or network part on a throwaway database, with the same program and flags, and writes what each printed under "What a session ran". Scope: the runbook, `docs/specs/operations.md` (the runbook's index line), this plan.

The code pull request merges and the operator deploys; both are the operator's and the directing session's, and neither is part of the session's entry.

### M7. The apply, by the operator

The operator's run, from the operator's machine, by the runbook, newest year first.

Once, before 2023: export `id`, `meeting_id` and the six columns (and `section`) of every Birmingham item of 2008 to 2023 to a file on the operator's machine; log the database and table sizes; confirm the matcher pause is live.

Per year: the dry run, compared with the approved scorecard line; `apply --record` as a dry run, then with `--yes`; `check`; read 10 items against the PDF; log the size. Plain `VACUUM ANALYZE agenda_items` after every fourth year; never `VACUUM FULL`. `apply`'s 800 MB stop is unchanged; 750 MB is where the operator pauses and asks before the next year.

Two canary pauses: after 2023, and again after the first year that is mostly bare markers. At each the operator waits for the next morning's worker run and confirms no new vote link in a meeting before 2024, no new upcoming hearing, and that ingest on three applied meetings would change no row.

Stop conditions are the runbook's: a count that differs from the scorecard, a guard count above zero that the operator cannot explain, a fault line, the size checkpoint.

Then a session, from the operator's saved outputs under `$RUN/out/` and the record files, writes the Record of each year into the runbook and sets each beside its scorecard line, by a committed script where a figure is computed. It opens no production connection.

### M8. The close

From the records, with every figure's source named. `docs/specs/item-text.md` (the checks, the codes and the two shares, the guard, the record, `undo` and `check`, and the known limits rewritten for 2008 to 2023); `docs/specs/votes.md` if M1's text needs a line on what the apply showed; `docs/specs/operations.md`. Decisions, numbered by the rule, for what is durable: at least the explained share and the operator's ruling on years over the stop line, and the guard. `docs/DEBT.md`: `D239`, `D246` part (a), `D272`, `D278`, `D287` and `D288` cleared or rewritten to what is left; `D289` rewritten if any year's minutes were read; a dated line on every other row of "Debt rows this work passes"; new rows for what this plan leaves owed, among them the quarantined meetings per year, the follow-on `--insert-empty` pass and the stale AI rows. The record of each year stays in the runbook; the record files and the export are kept outside git. The session does not drop a copy, remove a run directory, move this file, or write the closing retrospective.

### If a gate holds

A year the operator holds is not applied and is listed in the runbook's Record as held, with the ruling. If the number-only bar is not met, the early years are held and the question returns to the operator with the figures (the default of open question 6). M8 runs whatever was applied and says what was not.

## Concrete Steps

All commands run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot`, with the worktree's own `venv/bin/python`. The worktree's `.env` names the developer's database `docket_db`; no command of this plan may write to it and none needs it.

The guard lines. Every line of a milestone session that reads a copy is run in a shell or from a script file that has first run these, with `RUN` and `NAME` set for the copy:

    export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
    export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
    RUN="$NEW"; NAME=docket_pilot_fixes
    unset DATABASE_URL
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
    case "$DATABASE_URL" in */"$NAME") export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "select current_database()"

The last prints the copy's name. The author ran `venv/bin/python scripts/pilot_snapshot.py url --help` on 2026-12-30 and it lists `--run DIR`; the lines themselves were run by the plan `birmingham-vote-linking-fixes`, not by the author. `PGOPTIONS` stays set for every line of this plan that reads a copy; no milestone of this plan writes to a copy.

A milestone's tests, never bare `pytest`, with the whole output kept and read:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_vote_matcher.py tests/services/test_heading_links.py tests/services/test_vote_number_recovery.py tests/services/test_minutes_reread.py -q -p no:cacheprovider -rfE > /tmp/item-text-m1-tests.txt 2>&1; echo "exit=$?"
    tools/test-db --drop --suffix m1

with the milestone's own suffix and files (`tests/unit/test_agenda_checks.py` and `tests/services/test_agenda_text.py` for M2, M3 and M4).

M2 and M3, on the second copy, after the guard lines (expected; the new flags do not exist at authoring; the author ran `dry-run --help` on 2026-12-30 and it lists `--city`, `--since`, `--until`, `--cache`, `--insert-empty` and `--out`); `$R` is `docs/research/2026-12-30-item-text-2008-2023`:

    mkdir -p "$NEW/out/item-text-m2"
    for y in 2009 2014; do venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$NEW/agendas" --minutes-cache "$NEW/minutes" --lists "$NEW/out/item-text-m2" --out "$NEW/out/item-text-m2/agenda-plan-$y.jsonl" > "$NEW/out/item-text-m2/dry-run-$y.txt" 2>&1; echo "exit=$?"; done

The dry-run output of 2009 and 2014 names clips and prints no title; the session reads its totals by program and does not open the `--lists` files of those years.

The directing session's read-only production statements, each run as `PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -c "<statement>" > "$RUN/out/<name>.txt"` with `DATABASE_URL` set as `docs/runbooks/birmingham-fix-the-record.md` sets it (expected; none was run by the author):

    -- P1 (before M0): 2023's Birmingham meetings by source and type
    SELECT CASE WHEN m.external_id ~ '^[0-9]+$' THEN 'clip' WHEN m.external_id LIKE 'event-%' THEN 'event' WHEN m.external_id LIKE 'yt-%' THEN 'youtube' ELSE 'other' END AS source, m.meeting_type, count(*) AS meetings, count(*) FILTER (WHERE m.agenda_url IS NOT NULL) AS with_agenda FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date >= DATE '2023-01-01' AND m.meeting_date < DATE '2024-01-01' GROUP BY 1, 2 ORDER BY 1, 2;
    -- P2 (before M0): the cost per item of the item AI runs, for the cost of re-running the stale rows
    SELECT SUM(cost_usd) AS cost, SUM(rows_processed) AS items, ROUND((SUM(cost_usd) / NULLIF(SUM(rows_processed), 0))::numeric, 4) AS per_item FROM ai_runs WHERE stage = 'items' AND notes = 'agenda_text_requeue';
    -- P3 (with M5's dry runs): waiting first-writer minutes votes of Birmingham meetings before 2024, by year; the session classifies them from a second saved file
    SELECT extract(year FROM m.meeting_date)::int AS year, count(*) AS waiting FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01' AND v.source = 'minutes_text' AND v.minutes_reader IS NULL AND v.no_item_reason IS NULL AND NOT EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active) GROUP BY 1 ORDER BY 1;

P2's filter on `notes` takes the runs the re-queue of 2024 to 2026 marked `agenda_text_requeue`: `requeue_and_run` passes that note to the worker (`src/docket/services/agenda_text.py`) and `_open_run` in `src/docket/ai/worker.py` stores it in `ai_runs.notes`. Those rows had whole descriptions, which is what the stale rows will have. For P3 the consent-agenda votes are told apart by `_classify_vote`, which reads `raw_text`; the directing session saves, beside the count, the ids, meeting ids and whether each vote's text holds one of `CONSENT_BLOCK_PHRASES`, by a script M0 commits for the purpose.

M5, the directing session or the operator, from the main checkout on the operator's machine (expected; none was run by the author; the flags are M2's and M3's):

    export RUN=/home/thinkdarrell/docket-pub-runs/item-text
    mkdir -p "$RUN/agendas" "$RUN/minutes" "$RUN/out"
    cp --update=none /home/thinkdarrell/docket-pub-runs/vote-pilot/agendas/*.pdf /home/thinkdarrell/docket-pub-runs/vote-pilot/agendas/*.txt "$RUN/agendas/"
    cp --update=none /home/thinkdarrell/docket-pub-runs/vote-fixes/agendas/*.pdf /home/thinkdarrell/docket-pub-runs/vote-fixes/agendas/*.txt "$RUN/agendas/"
    cp --update=none /home/thinkdarrell/docket-pub-runs/vote-pilot/minutes/minutes-*.txt /home/thinkdarrell/docket-pub-runs/vote-fixes/minutes/minutes-*.txt /home/thinkdarrell/docket-pub/data/minutes_cache/vote-numbers/minutes-*.txt "$RUN/minutes/"
    export PGOPTIONS='-c default_transaction_read_only=on'
    for y in $(seq 2023 -1 2008); do venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --delay 2.0 | tee "$RUN/out/agenda-fetch-$y.txt"; done
    for y in $(seq 2023 -1 2008); do venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --lists "$RUN/out/lists" --out "$RUN/out/agenda-plan-$y.jsonl" > "$RUN/out/agenda-dry-run-$y.txt" 2>&1; echo "exit=$?" >> "$RUN/out/agenda-dry-run-$y.txt"; done

The `.skip` files of the two run directories are not copied, so a meeting skipped there is asked for once more. A meeting skipped for a failed fetch is asked for again with `--retry-skipped`. The fetch makes one request at a time with at least two seconds after each; it is the only thing in this plan that asks anything of the city, and it is never a milestone session's.

The removal check, on a clean tree, per code milestone (M1, M2, M3, M4):

    tools/removal-check tests/removals/birmingham-item-text-2008-2023/m1.json

`docs/capabilities/removal-check.md` is its contract; `tests/removals/birmingham-vote-linking-fixes/m1.json` shows the file's shape.

Every milestone ends:

    ./tools/verify
    tools/check-plans
    git status --porcelain

The first prints `verify: all 7 checks passed`; the second prints `ok` for this plan; the third prints nothing after the commit. No git hook is bypassed.

## Validation and Acceptance

Each milestone's acceptance is what a judge can check from the repository and the files named. Beneath each, the session adds an "Observed by the M<n> session" paragraph with the exact commands and what they printed. Common to every code milestone (M1 to M4) and not repeated below: its new tests are committed failing in a commit of their own before the code; `tools/removal-check` on its removals file ends with every removal failing a test, or each survivor explained in the Decision Log; `./tools/verify` prints `verify: all 7 checks passed`; `tools/check-plans` prints `ok` for this plan. Common to M2, M3 and M4: `git diff --stat <the milestone's first commit>^ HEAD -- src/docket/analysis/vote_matcher.py src/docket/adapters src/docket/worker` prints nothing, and the diff of `src/docket/analysis/agenda_match.py` shows no changed or removed line.

### M0

The README of the research directory holds the eight sections the Plan of Work lists, each with the file and function it read or the script and figures file behind its figure. `m0-figures.txt` holds, per local-copy year, the section figures with the 95% test stated either way, and the waiting consent-agenda votes. The section on past-dated hearings quotes a predicate with file and line, or names a path as a Surprises entry. The two production figures name the saved file each came from. `git diff --stat <the milestone's first commit>^ HEAD -- src scripts tests` prints nothing. `./tools/verify` and `tools/check-plans` pass.

Observed by the M0 session (2026-12-30, UTC), commits `1a8d3fa3` and `4cc96e35` and the commit that holds this paragraph. Starting state: `./tools/verify` at `d4b40680` printed `verify: all 7 checks passed in 111s.` The guard lines printed `docket_pilot_votes` and `docket_pilot_fixes`, each with `default_transaction_read_only` `on`. `docs/research/2026-12-30-item-text-2008-2023/m0-scripts/run.sh`, run twice from the worktree root, printed both times `wrote docs/research/2026-12-30-item-text-2008-2023/m0-figures.txt: 298 lines, md5 08ea2802c7d67da7ca2f5ee380698523`. The README holds sections 1 to 8 under "M0: the read-only audit", each naming the file and line or the script and figures section it rests on. `m0-figures.txt` section 1 holds the section figures per year, each with the line `the 95% test (at least 95% of items get a section label): met` (2009 99.96%, 2010 99.95%, 2013 99.92%, 2014 99.96%, 2016 99.94%, 2018 99.97%, 2021 95.53%, 2022 99.96%; 20,938 of 21,059 overall, 99.43%); section 2 the waiting consent-agenda votes (14 of 2,738 waiting votes; linked before any apply 0, after the text apply 0, with `--insert-empty` items 12 with 442 links). The README's section 5 quotes `AND mt.meeting_date >= %(since)s` (`src/docket/services/hearings.py` line 80) and `AND h.hearing_date >= %s` (line 357); no path by which a past-dated hearing surfaces was found. Section 4 names `/home/thinkdarrell/docket-pub-runs/item-text/out/p1-2023-meetings-by-source.txt` and `p2-requeue-cost-per-item.txt`, and section 6 `p3-waiting-votes-by-year.txt`. `waiting_votes_listing.py` was run on both copies by the line the README gives the directing session: first line `# transaction_read_only=on`, 910 and 1,828 vote lines, exit 0; run once more with `PGOPTIONS` unset and the URL as `--database-url`, its first line was again `# transaction_read_only=on`. `git diff --stat 1a8d3fa3^ HEAD -- src scripts tests` printed nothing. Closing `./tools/verify` at `4cc96e35`: `verify: all 7 checks passed in 111s.`; `tools/check-plans` printed `ok` for this plan and `plans: 5 of 5 ok` (corrected in the commit after: this paragraph first gave the pre-commit hook's line, `plans: 1 of 1 ok`, as the command's). The session opened no production connection, wrote to no database but the throwaway ones `./tools/verify` makes, and printed or opened no text of 2009 or 2014. Divergences from the acceptance as written: the figures file holds vote ids and meeting ids beside clip ids (the listing's consent lines), where the Plan of Work says "counts and clip ids only"; the consent count is given for three states of the rows where the Plan of Work names one (Decision Log); the starting-run slip (Decision Log). The one agenda read by eye was clip 470 of 2010, its headings and markers in order and no body.

### M1

The nine tests of the Plan of Work exist by name in the four test files, and pass at the milestone's end; each either failed at the commit that added it (a test that passes `city_slug` fails there, the keyword not yet existing) or, where it pins behaviour the pause must not change and so passes on both sides, is held by a removal in the removals file, and the "Observed" paragraph says which is which. `git diff --stat <first commit>^ HEAD` names only the files of M1's scope. `git diff origin/main HEAD -- src/docket/analysis/vote_matcher.py` shows the two constants, the keyword and the condition, and no other change of behaviour. The Decision Log entry lists every hit of the grep for the old rule's words as an edit or a leave-alone. The decision record exists under the number the entry says it took and states the cost and the lift; `docs/specs/votes.md` says in the present tense which tiers a Birmingham meeting before 2024 is asked; `docs/DEBT.md` holds the new row.

### M2

The tests of the Plan of Work exist and pass. Run on a seeded throwaway database by the tests, a window over 5% raw and at or under 5% unexplained is refused without `--allow-explained` and written with it. `m2-figures.txt` holds, for each of the eight years, rows by code, the two shares, flags by kind and consent flips; for 2009 and 2014 the script's figures equal the command's, shown side by side; clip 1434 is `same_as_minutes`. The script without a new flag calls `plan_window` with the arguments it passed before this milestone (a test pins it), and the saved plan of a window with no new flag differs from the same window's saved plan at the milestone's first commit's parent only by added keys (a test pins which).

### M3

The tests exist and pass, the 2024 fixture test among them. `m3-figures.txt` holds, per year, before and after: the `version_mismatch` meetings by clip, the rows withheld and their share, the one-shifted-row meetings; the script's figures for 2009 and 2014 equal the command's; and the count of usable read rows per year for the measurement. For each `version_mismatch` meeting of a year the session may read, the README says whether its shifted rows are a renumbering.

### M4

The drill and the two interrupted-apply tests exist by name and pass; so do the two tests that run the runbook's lines, once for a first run and once for a resumed one, and the README or this section names them for M6. `venv/bin/python scripts/match_agenda_text.py undo --help` and `check --help` print their arguments. `requeue --list` on an `--applied` file written beside a record prints what it printed before (a test pins it). The Decision Log says `D246` part (a) is paid and by which test.

### M5

Precondition, named by path: `$RUN/out/agenda-dry-run-<year>.txt` and `$RUN/out/agenda-plan-<year>.jsonl` for each of 2008 to 2023, each dry-run file ending in an `exit=` line. The README holds sixteen scorecard lines with the columns the Plan of Work lists, written by a committed script whose second run gives the same bytes; for each of the eight local-copy years the line is set beside M2's and M3's figures and each difference is explained or listed as unexplained. Each year over the stop line has a paragraph of diagnosis that cites agenda PDFs and stored titles and no minutes. The number-only measurement gives the count of rows used, the rate with and without the guard, the rows read by eye, and `cannot tell` apart; or, if fewer than 30 rows were usable, the entry is split and the draw of the 60-row sample is recorded with the conventions file's hash. `git log` for the session shows no command against production; the "Observed" paragraph says so.

### M6

Precondition: the operator's rulings on each year and each open question are entries of the Decision Log, in the operator's words. The runbook exists; each year's block names the ruling it follows and the scorecard line it compares with; every line that has no production or network part appears under "What a session ran" with what it printed on a throwaway database; the lines not run by any session are listed. The tests M4 named for the runbook's lines pass at this commit.

### M7

Precondition, named by path: the operator's saved outputs of each year under `$RUN/out/` and the record files. The runbook's Record holds, per year applied: the dry run's figures beside the approved scorecard line, the apply's totals, `check`'s line, the size after, and the ruling for a year held. Each canary's three observations are recorded with the date. The session's "Observed" paragraph says it opened no production connection.

### M8

The specs, the decisions and the debt rows exist as the Plan of Work lists them; every figure in them is one a figures file, an "Observed" paragraph, a Surprises entry, the runbook's Record or an operator's entry of this plan holds, with the source named beside it. `git diff --stat <the milestone's first commit>^ HEAD -- src scripts tests` prints nothing.

### The effort's acceptance, from the outline's section 5

Checked by M8 from the records, and by the operator: (1) for every year, the raw unmatched share is at or under 5%, or the operator's ruling on it is recorded with its unexplained share; (2) no row id changed, no row was deleted or merged, `items to insert` was 0 or ruled, every changed row is in a record with a `committed` line, and the undo drill passes; (3) the share of rows with a marker that hold agenda text is recorded per year, with the rows withheld by each code and by the guard; (4) after each canary, no vote link made by the daily run in a meeting before 2024, no hearing surfaced, ingest unchanged on applied meetings; (5) final sizes recorded after the last vacuum, under 800 MB; (6) no minutes were read by eye outside 2010, 2016, 2022 and the tuning meetings of 2013, 2018 and 2021, twins excluded; (7) the debt rows are cleared or rewritten.

### The operator and the directing session

The production reads before M0 and at M5; the gate of M6; the merge and the deploys; the whole of M7's run; the closing retrospective and the move of this file; any drop of a copy. Each is recorded in the Decision Log when it happens, with the operator's words where the operator spoke.

## Idempotence and Recovery

No milestone session writes to a copy or to production. Every file a session writes is under the research directory, under a directory of its own beneath `$OLD/out/` or `$NEW/out/`, or in the repository; a second run of a figures script with the same inputs writes the same bytes. No file the two earlier plans left under the run directories is written over.

The apply on production is guarded three ways: each `UPDATE` reaches a row only while it still holds the title and description the plan read; a second apply changes nothing; and from M4 on the record holds the six columns of every row before and after, written and synced before the transaction, so `undo --record FILE` puts back every row that still holds what the apply wrote, one meeting a transaction, and leaves and lists any row another hand has changed since. The one-time export of M7 is a second, independent copy of the old values. The fetch never asks twice for a file it has.

If a session's tests leave a throwaway database behind, `tools/test-db --drop --suffix <suffix>` removes it. A milestone that will not fit splits its entry in place in Progress (completed and remaining), records the split in the Decision Log, and exits. No session works through a compaction.

## Artifacts and Notes

The outcomes and what the stop line counts, from `src/docket/analysis/agenda_match.py`:

    OUTCOMES   pdf_row not_an_item not_in_pdf addendum_bare matched_number_only matched_text text_differs tail_differs
    MATCHED    matched_text matched_number_only
    UNMATCHED  not_in_pdf addendum_bare text_differs tail_differs

The codes of M2, from the outline's section 3.2:

    addendum    explained    addendum_bare; not_in_pdf with a number above the PDF's highest
    clerk_note  explained    text_differs or tail_differs, eight words or fewer after the marker, no word of five letters or more in the PDF item
    gap         unexplained  not_in_pdf with a number at or below the PDF's highest
    differs     unexplained  every other text_differs or tail_differs
    bad_pdf     per meeting  counted by the agenda-file check, not per row

The line the record replaces nothing of, `--applied`, one per meeting, as `apply_window` writes it today:

    {"slug": ..., "meeting_id": ..., "clip": ..., "date": ..., "updated": [ids], "inserted": [ids], "refused": [ids]}

Number-only matches per year on the local copies, from the outline's section 2 (planned meetings of the saved plans):

    2009  1,981     2010  1,819     2013  46     2014  98
    2016  42        2018  6         2021  57     2022  133

## Interfaces and Dependencies

No new library. Python 3.10, the standard library, `psycopg2` as the services already use it.

In `src/docket/analysis/vote_matcher.py`, at the end of M1:

    NUMBER_TIER_PAUSED_BEFORE = date(2024, 1, 1)
    NUMBER_TIER_PAUSED_CITIES = frozenset({"birmingham"})
    def first_tier_match(vote, items, *, council_surnames: set[str], archived: bool, meeting_date: date | None, city_slug: str | None) -> tuple[int, float, str] | None

In `src/docket/analysis/agenda_checks.py`, at the end of M3 (the names are the author's; a session may choose others and says so):

    AGENDA_FLAGS = ("same_as_minutes", "reads_as_minutes", "little_text", "date_differs")
    CODES = ("addendum", "clerk_note", "gap", "differs")
    def agenda_file_flags(agenda_text: str, minutes_text: str | None, meeting_date: date) -> list[str]
    def row_code(match: RowMatch, parsed_items: Sequence) -> str | None
    def shifted_rows(matches: Sequence[RowMatch], parsed_items: Sequence) -> list[dict]

In `src/docket/services/agenda_text.py`, at the end of M4: `plan_window` keeps its five arguments and gains keyword arguments whose defaults change nothing; `apply_window(plan, applied_path, report=print, record_path=None)`; `undo_record(record_path, meeting_id=None, write=False) -> dict`; `check_window(slug, since, until, cache_dir, record_path=None) -> dict`.

In `scripts/match_agenda_text.py`, at the end of M4: `dry-run` and `apply` take `--minutes-cache DIR`, `--skip-agenda-flag KIND`, `--allow-explained`, `--allow-withheld`, `--hold-clips FILE` and `--lists DIR`; `apply` takes `--record FILE`; `undo --record FILE [--meeting-id N] [--yes]`; `check --city --since --until [--cache DIR] [--record FILE]`. The exit statuses of `dry-run` and `apply` are unchanged; the `HOLD:` line exits 4 as the `STOP:` line does.

Files this plan creates: `docs/research/2026-12-30-item-text-2008-2023/README.md`, `m<N>-figures.txt` and `m<N>-scripts/` beside it; `tests/removals/birmingham-item-text-2008-2023/m<N>.json`; `src/docket/analysis/agenda_checks.py`; `tests/unit/test_agenda_checks.py`; `docs/runbooks/birmingham-item-text-2008-2023.md`; the decision records and debt rows of M1 and M8. Outside the repository, by the directing session: `/home/thinkdarrell/docket-pub-runs/item-text`.

## Open questions for the operator

As the outline's section 8 has them. Each has a default that stands if nothing is said. The operator's approval of the outline on 2026-12-30 accepted these defaults unless a later word of the operator changes one; the directing session records which stood.

1. Pause the resolution-number rule for Birmingham meetings before 2024 until step 4? Default: yes.
2. Run `--insert-empty` on production in this plan? Default: no; a follow-on pass after the text is in and M0's trace is read.
3. Re-queue the 2,846 stale AI rows? Default: not until after step 4.
4. A year over 5% raw after the fixes: apply with the unmatched rows left as they are, or hold the year? Default: apply, only when the unexplained share is at or under 5% and the samples of explained codes read right.
5. Fill `section`? Default: no, unless M0 shows the parser's value is usable; then it is asked again.
6. The bar for number-only rows in the early years: at most 3% of sampled rows carrying another item's text, measured on 2010. Default: 3%; above it, the early years are held and the question returns with the figures.
7. A year where the guard withholds more than 5% of rows: apply the rest and list the quarantined meetings, or hold the year? Default: hold until the operator has read the list.

## Revision notes

As authored on 2026-12-30 (UTC): the plan as first written, from the operator-approved outline, revision 3. Nothing has been executed. No authoring review was run, at the operator's word. What rests on the author's one reading and no second: the list of the matcher's callers and what each does after the pause; that the files M1 edits are the same on `origin/main`; the three production statements, which were not run; every flag and function name this plan adds; and the command lines of Concrete Steps that use flags not yet built.
