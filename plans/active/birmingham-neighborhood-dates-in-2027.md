# Birmingham neighborhood dates in 2027: carry the city's latest schedule forward, say so on the page, and save the revision of 2/18/2026

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

`/al/birmingham/coming-up/` lists what Birmingham has ahead of it in the next 60 days, and one of its three kinds of entry is the monthly meeting of each of the city's 99 neighborhood associations. Those dates are computed from the rule the city prints for each association in one PDF, its "Neighborhood Association Meeting Schedule" for 2026 ("First Wednesday of each month @ 5:30 p.m."). Today the code computes dates for the schedule's own year and no other, so from 2027-01-01 the page, the calendar feed `/al/birmingham/coming-up.ics`, and each association's own feed list no neighborhood meeting at all, and already today the 60-day window is missing every January and February meeting. The city has published no 2027 schedule.

The operator decided on 2026-12-28 to relax the rule that causes this. In his words: "we can change that rule, the purpose of that rule was to prevent using some third party site, not be super strict around birmingham city produced items". So after this plan, when the city has published no schedule for the year a date falls in, the date is computed from the rules of the most recent schedule the city did publish, and the page says plainly which year's schedule the dates come from and that the city had not published a newer one when docket.pub last looked. Nothing else about the rule changes: the city's own printed rule is still the only source, no third-party site is read, an association the schedule gives no usable rule stays undated, and no date is moved for a holiday.

The plan also replaces the saved copy of the schedule. The repository holds the revision printed "Revised February 3, 2026"; the city's page now links a later one, printed "Revised 2/18/2026", in which five rows differ (four associations meet on a different day, one of them also at a different time and church and another at a different place under a respelled name, and one misspelling is mended).

How to see it working. In the repository: a test sets the page's day to one in 2027 and the page lists neighborhood meetings, each saying it is computed from the 2026 schedule, where today the same test asserts "Nothing is listed for the next 60 days."; `./tools/verify` passes with its cross-check of every transcribed row running against the later PDF. On production, after the operator deploys `docket-web` from `main` (the time-sensitive step, and not one any session of this plan can take): `https://docket.pub/al/birmingham/coming-up/` lists January and February 2027 neighborhood meetings and carries the sentence that the city had published no schedule for a later year, and `https://docket.pub/al/birmingham/coming-up.ics?kind=neighborhood` holds events.

## Progress

- [ ] M1: a neighborhood date after the schedule's year is computed from the same printed rules; each such entry, on the page and in the calendar feed, and the page's "Where these dates come from" say which year's schedule the date comes from and the day the city was last seen to have published no later one; the reading sheet lists dates past the year's end.
- [ ] M2: the saved source is the city's revision printed "Revised 2/18/2026", every row of the transcription is read again against it, the cross-check folds that file's split table rows into one row per association, and the reading sheet is regenerated.
- [ ] M3: the superseding decision is recorded and `0110` is marked superseded, `docs/specs/coming-up.md` and the Birmingham tour state the new rule and the new revision, the `D161` row is deleted from `docs/DEBT.md`, and the debt rows this plan leaves (the hand-kept date and the unwatched city page, and the operator's steps after the merge) are written.

## Surprises & Discoveries

As authored on 2026-12-28, nothing has been executed. What the author found while reading the city's later PDF and trying the change is in Context and Orientation ("What the author read on 2026-12-28"), because a milestone session cannot repeat a request to the city.

## Decision Log

- Decision: Carrying forward has no year limit and no switch. `occurrences` computes dates for the schedule's year and every later year the asked range reaches, and for no earlier year.
  Rationale: The operator's rule is "the most recent city-published schedule's rules". A limit of one year would empty the page again on 2028-01-01 for the same reason it would have emptied on 2027-01-01. What keeps a long carry honest is that every carried entry and the page name the schedule's year and the day the city was last checked, and a debt row (M3) whose trigger is that day growing old. Dates before the schedule's year are not produced, because a later schedule says nothing about what an association did before it.
  Date/Author: 2026-12-28, plan author (Claude), a default of the scope brief accepted.

- Decision: "The city has published no schedule for the current year" is known to the code only as "the date being computed is in a later year than the saved schedule's". The sentence shown to readers is therefore dated: the schedule file's `source` block gains `no_later_schedule_on`, the day a person last looked at the city's page and found no schedule for a later year, and `page`, that page's address, which the sentence links. Both keys are required.
  Rationale: `docs/PRINCIPLES.md`, "Source or silence": "the city has not published a 2027 schedule" is a claim, and an undated one goes stale silently. A date and a link to the city's own page let a reader check it. The value written by M1 is 2026-12-28, the day the author's request to that page printed nine PDF links, one of them the 2026 schedule and none a schedule for another year (Context).
  Date/Author: 2026-12-28, plan author (Claude).

- Decision: A carried entry says so itself, as the last line of its `detail`: `Date computed from the city's 2026 schedule; the city had published no later one as of December 28, 2026.` (the year and the date from the file). An entry in the schedule's own year carries no such line.
  Rationale: The calendar feed carries none of the page's prose, and a subscriber to one association's feed never sees the page. `detail` is printed by the page's article and by `ics._description`, so one line in the service reaches both without editing `src/docket/web/ics.py`. It is the last line so that the schedule's own words (the meeting type) still come first.
  Date/Author: 2026-12-28, plan author (Claude), a default of the scope brief accepted.

- Decision: The page's paragraph says dates are carried whenever the 60-day window reaches past the schedule's year (today plus 60 days is in a later year), not only when today is.
  Rationale: The scope brief asked that "a day inside the schedule's own year does not carry it". Worked on a calendar that is wrong for most of November and December: from 2026-11-02 the window ends on 2027-01-01 or later and so can list a carried date (Jones Valley, first Friday, falls on 2027-01-01). The sentence must be on the page exactly when a carried entry can be. A window that ends on or before December 31 of the schedule's year (today 2026-11-01, window to 2026-12-31) does not print it.
  Date/Author: 2026-12-28, plan author (Claude).

- Decision: Unchanged on purpose: an association's `months` (Overton) carry forward as printed; Glen Iris and Bridlewood stay undated (the later revision prints the same two rows, Context); UIDs stay `na-<slug>-<YYYYMMDD>@docket.pub`; the subscribe block's "One neighborhood association (<year> schedule)" keeps the schedule's year; `Entry` keeps its sixteen fields.
  Rationale: Each is the printed rule or an address a subscriber already holds. A new field on `Entry` would touch every constructor and `ics.py` for what one detail line says.
  Date/Author: 2026-12-28, plan author (Claude), defaults of the scope brief accepted.

- Decision: The association the city now prints as "Riley Travellick" is transcribed under that name, so its slug becomes `riley-travellick`, its UIDs change, and `/al/birmingham/coming-up.ics?association=riley-travelick` answers 404 after the deploy.
  Rationale: `name` is the city's cell as printed and the cross-check compares it with the PDF. Keeping an alias for the old spelling would be a second name the city does not print. The site is not announced (`GOALS.md`), and the feed for that one association has existed since 2026-11-17; the cost is at most a subscriber to it seeing an error in a calendar program. M3 states the 404 in the spec.
  Date/Author: 2026-12-28, plan author (Claude).

- Decision: The carry-forward (M1) comes before the later revision (M2), and the city's PDF reaches the worktree by the operator's hand before M2.
  Rationale: `cycle-run` tells every milestone session that nothing outside the repository is available to it, so no session fetches the PDF; the authoring commit may hold the plan file alone, so the author could not commit the copy he read. With M1 first, the time-sensitive change does not wait on that step, M1's tests are written on rows the revision does not change, and the reading sheet M2 regenerates lists real next dates (generated near the year's end under today's code, 89 of 99 rows would read "none left in 2026").
  Date/Author: 2026-12-28, plan author (Claude).

- Decision: The older PDF is removed from `content/coming-up/birmingham/sources/` when the later one is referenced; the two older `checked` entries stay in the YAML and a new one is appended.
  Rationale: The loader checks one file's digest; a second, unreferenced PDF beside it is a copy nobody checks, and git keeps the old one. A `checked` entry is the record of a reading that happened, and 94 rows are unchanged since those readings.
  Date/Author: 2026-12-28, plan author (Claude).

- Decision: Decision numbers and debt ids are not fixed here. The session that needs one takes the lowest number above every one spent on `origin/main` and on any open pull request at that moment (`D70` in `docs/DEBT.md`), after `git fetch origin` and `gh pr list --state open`. As read on 2026-12-28: `origin/main` ends at decision `0167` and debt row `D275`, and open pull request #237 (`plan/birmingham-vote-linking-pilot`) adds decisions `0164` to `0166` and `0168` to `0170` and edits `docs/DEBT.md`; pull request #235 edits `docs/DEBT.md`.
  Rationale: A figure written at authoring goes stale while other plans merge.
  Date/Author: 2026-12-28, plan author (Claude).

## Outcomes & Retrospective

As authored on 2026-12-28, nothing has been executed and there is no outcome to report.

## Context and Orientation

### The system in one paragraph

docket.pub is a Flask site over PostgreSQL that publishes Alabama municipal meeting records, every fact linked to the city's own document. Routes live in `src/docket/web/` and call functions in `src/docket/services/`. The coming-up page is one of the few features that reads checked-in content and not the database: `content/coming-up/birmingham/neighborhood-schedule.yaml` is a hand transcription of the city's schedule PDF, and the PDF itself is saved beside it under `content/coming-up/birmingham/sources/`. `docs/specs/coming-up.md` is the present-tense description of the whole feature; read its sections "Neighborhood association meetings", "The page" and "The calendar feed" before M1. `docs/PRINCIPLES.md` binds this work, above all "Source or silence": a value the source does not give is absent, never filled in.

### Terms

The schedule is the city's PDF and its transcription. An association is one row of it. A rule is what a person read out of a row's printed text: an `ordinal` (`first` to `fourth`), a `weekday`, a `time`, and optionally `months`. An occurrence is one date a rule gives. An undated association is one whose printed row states no recurring day (Glen Iris, Bridlewood); it has no `ordinal` and says why in `undated_reason`. An entry is one thing on the page; a neighborhood entry is one occurrence. The window is today through today plus 60 days in America/Chicago. A carried date is an occurrence in a year later than the schedule's `year`. The reading sheet is `docs/runbooks/coming-up-reading-birmingham.md`, a generated list of every row beside what was read from it, for a person to tick against the PDF. The cross-check is the test in `tests/unit/test_neighborhood_schedule.py` that reads the saved PDF's table with `pdfplumber` on every run and fails when any transcribed row disagrees with it. A removals file is a JSON list of rules to take out of the code one at a time, which `tools/removal-check` runs to show that a named test fails without each rule (`skills/plan-execute/SKILL.md` says when a session writes one).

### How a neighborhood date is produced today

`src/docket/services/neighborhood_schedule.py` reads files only. `load_schedule(city_dir)` parses the YAML strictly (an unknown or missing key at any level is refused with a `ScheduleError`) into a frozen `Schedule` (`title`, `revised`, `url`, `file`, `sha256`, `read`, `year`, `checked`, `associations`) and refuses the file when the saved PDF's SHA-256 is not `source.sha256`. `get_schedule(slug)` loads on first use and caches for the life of the process. `occurrences(schedule, start, end)` loops over each dated association's months and calls `_ordinal_weekday(schedule.year, month, ordinal, weekday)`, keeping the dates inside the range: the year is `schedule.year` and nothing else, which is the whole of the defect. `undated(schedule)` lists the associations with no ordinal.

`src/docket/services/coming_up.py` builds the page's list. `list_entries(municipality, *, today=None)` computes `start` (the module function `_today()` unless given) and `end = start + 60 days`, and for the neighborhood kind calls `neighborhood_schedule.occurrences(schedule, start, end)` and `_neighborhood_entry(schedule, occurrence)` for each. `_neighborhood_entry` builds the `detail` tuple (the printed meeting type; "Call-in details are not in the schedule" when the type says phone or video and no details are printed; "The schedule gives no time" when there is none), the one link "City schedule (PDF)", and the UID `na-<slug>-<YYYYMMDD>@docket.pub`. `schedule_source(slug)` returns the dict the template's last paragraph prints: `title`, `url`, `revised`, `year`. `_long_date(day)` in the same module formats a date as "December 28, 2026".

`src/docket/web/public.py` holds the routes `coming_up_page` and `coming_up_ics`; both call `coming_up.list_entries(municipality)` and neither takes a date. The page passes `schedule=coming_up.schedule_source(slug)` to `src/docket/web/templates/coming_up.html`, whose `section.cu-sources` prints: "Neighborhood dates are computed by docket.pub from the monthly rule in the city's schedule, <the title, linked to the PDF> (revised February 3, 2026), which covers 2026 only. A meeting moved for a holiday is not reflected." `src/docket/web/ics.py` writes the calendar; its `_description` prints an entry's `detail` lines first.

### Who calls what this plan changes

`occurrences` has two callers: `coming_up.list_entries`, and `scripts/coming_up_reading_sheet.py` (`sheet`, which asks for today through December 31 of the schedule's year and prints "none left in 2026 from <day>" when that is empty). An entry's `detail` is printed in three places: `coming_up.html` (one `<p class="cu-detail">` per line), `ics._description` (the feed's `DESCRIPTION`), and `rss/scheduled_hearings.xml.j2`, which is given hearing entries only and so never prints a neighborhood line. `schedule_source` has one caller, `public.coming_up_page`. Neither `src/docket/web/public.py` nor `src/docket/web/ics.py` needs an edit for this plan, and M1 leaves `ics._description` alone (debt row `D168` fires on its next change).

### What the tests pin today

`tests/unit/test_neighborhood_schedule.py` holds `PDF_NAME` and `PDF_SHA256`, asserts the `source` block (revised 2026-02-03, read 2026-11-17, year 2026), the first `checked` entry, 99 associations, 1,158 dates in 2026 (96 associations times 12, and Overton's 6), dates worked by hand, the misspellings kept as printed (Zion City "Teleconfernce" among them), and `test_nothing_is_produced_for_another_year`. Its `cross_check(city_dir)` matches each association to exactly one table row by name, rule text and type text, compared as lower-cased letters and digits only; `TABLE_MISREADS` lists Highland Park, whose fourth cell the table reading returns empty, and holds that row to the page's text. `tests/support/coming_up_seed.py` holds `TODAY = date(2026, 11, 16)`, the PDF's address as `PDF`, and `use_schedule(monkeypatch, *associations)`, which makes the service see a schedule of just the given associations. `tests/services/test_coming_up.py`, `tests/web/test_coming_up_page.py` and `tests/web/test_coming_up_feed.py` run on that fixed day; `tests/unit/test_coming_up_reading_sheet.py` pins the sheet.

### What the author read on 2026-12-28

A milestone session cannot make a request to the city, so these readings are the author's, each with the request that printed it. The author's scripts and the fetched files were not committed (the authoring commit holds this file alone); the fold rule the comparison used is given in full under Interfaces and Dependencies so that M2 runs it again on the committed PDF.

One GET of `https://www.birminghamal.gov/government/city-departments/community-resource-services-division/neighborhood-meetings` returned 200. The page holds nine distinct links ending `.pdf`; one, labelled "Neighborhood Association Meeting Schedule", is `https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-02/NA_Meeting_Schedule_2026_rev._0.pdf`; none is a schedule for another year, and the string `2027` does not occur in the page.

One GET of that PDF returned 200, 198,600 bytes, `application/pdf`, SHA-256 `d4095019285c1ed619d7787d389591ea3b407ad6ef9c3cafaf821e5713f8ef9a`. It has five pages (the saved revision has three). Its text prints the same title and "Revised 2/18/2026".

`pdfplumber`'s `extract_tables()` reads the later PDF's table as 184 rows of four cells, against 101 for the saved one, because 37 associations are split over three rows: the rule, type and information in a row whose first cell is empty, the name alone in the next row, and an empty row after it; two names are also split over two rows ("Forest Park/South" then "Avondale"; "Roebuck Springs/South" then "Roebuck"), and the header is spread over eight rows. The cross-check as written would therefore fail on about forty rows that have not changed. Folded by the rule under Interfaces and Dependencies, the 184 rows become 99 records, none without a name, in the YAML's order, with Highland Park's fourth cell empty as before (the page's text still prints "Visit highland-park.org for in-person meeting location / MI: 819 7094 5731"); the same rule folds the saved PDF's 101 rows into the same 99 names.

Compared cell by cell with the checked-in YAML, with whitespace collapsed and otherwise exactly, five rows differ and 94 do not:

- North Eastlake: the rule is now "Third Thursday of each month @ 6:00 p.m." (was "Second Tuesday of each month @ 6:00 p.m."). Type and information unchanged.
- Norwood: the rule is now "Fourth Tuesday of each month @ 6:00 p.m." (was "Fourth Wednesday of each month @ 6:00 p.m.").
- The row transcribed as "Riley Travelick" is now printed "Riley Travellick", with the rule "Third Monday of each month @ 6:00 p.m." (was "Second Tuesday of each month @ 6:00 p.m.") and the information "Riley Center 3617 Hickory Avenue SW, Birmingham, AL 35221" (was "Nobel Chapel CME 3700 Maple Avenue SW, Birmingham, AL 35221"). Type "In-Person" unchanged.
- Sherman Heights: the rule is now "First Monday of each month @ 5:30 p.m." (was "Second Monday of each month @ 6:00 p.m."), and the information "Morning Star Baptist Church 100 40th Avenue North, 35207/ Dial: 952-206-4918 / Access Code: 223418" (the place was "Morning Star Christian Church 100 40th Avenue North, 35207"; the call-in part is unchanged). Type "Conference call/ In Person" unchanged.
- Zion City: the type is now "Teleconference" (was "Teleconfernce"). Mason City still prints "Teleconfernce".

Glen Iris ("First Monday of this month @ 6:30 pm") and Bridlewood ("No Meetings") are printed as before, so both stay undated. Green Acres, Roebuck, Wahouma and South East Lake, which the goal named as possible changes from a rough text comparison, are unchanged; what looked like a change was the split rows. This comparison is a machine's, by the same library the cross-check uses; M2 still reads every row against the PDF's pages.

Trying the change. With the loop in `occurrences` alone changed to run over every year from the schedule's to the range's end, the seven coming-up test files (the list under Concrete Steps) collected 447 tests and 19 failed, 428 passed. Thirteen of the 19 failed with "too many values to unpack (expected 1)": on the fixed day 2026-11-16 the window ends 2027-01-15, so a test that unpacks the one entry of an association now gets a January 2027 one as well. The 19, by file: `tests/unit/test_neighborhood_schedule.py::test_nothing_is_produced_for_another_year`; in `tests/services/test_coming_up.py`, `test_neighborhood_meetings_are_listed_from_today_through_sixty_days_ahead`, `test_in_2027_there_is_no_neighborhood_entry`, `test_a_neighborhood_entry_carries_the_schedule_and_what_it_gives`, `test_gate_city_says_call_in_details_are_not_in_the_schedule`, `test_attend_holds_where_then_call_in_when_the_schedule_gives_both`, `test_an_association_with_call_in_details_alone_has_no_place`, `test_an_association_with_neither_place_nor_call_in_has_an_empty_attend`, `test_a_call_or_video_meeting_with_no_details_says_so` (three cases), `test_an_association_with_no_time_says_so_and_has_no_start`, `test_filter_entries_by_kind_by_association_by_both_and_by_neither`; in `tests/web/test_coming_up_page.py`, `test_a_day_with_one_neighborhood_meeting_says_meeting_and_a_day_with_none_has_no_summary`, `test_a_window_with_nothing_in_it_says_so`, `test_the_attend_block_follows_the_detail_lines_and_holds_each_pair_as_label_then_text`, `test_an_association_with_neither_place_nor_call_in_has_no_attend_block`, `test_gate_city_has_where_alone_and_says_call_in_details_are_not_in_the_schedule`; and `tests/web/test_coming_up_feed.py::test_a_neighborhood_meeting_carries_where_and_how_to_call_in`. `tests/unit/test_coming_up_reading_sheet.py` did not fail, because the sheet asks only up to the schedule's December 31. The file was restored and the throwaway database dropped.

Not observed by the author: `./tools/verify` on this branch (the last commit on `origin/main` reports all seven checks passing at `e945f33`), and how many of the 13 unpacking tests need more than selecting the entry by its date.

### Statements of the old rule, and what becomes of each

Found by grepping `covers 2026`, `schedule's year`, `another year`, `after 2026-12-31`, `D161` and `0110` across the code and the documents on 2026-12-28.

Edited by M1: the module docstring of `src/docket/services/neighborhood_schedule.py` ("no date is produced for a year the schedule was not published for") and the docstring of `occurrences` ("Dates are computed for `schedule.year` alone"); `coming_up.html`'s "which covers {{ schedule.year }} only" and the header comment's description of `schedule`; the module docstrings of `tests/services/test_coming_up.py`, `tests/web/test_coming_up_page.py` and `tests/web/test_coming_up_feed.py` ("the checked-in schedule gives no neighborhood meeting after 2026-12-31"); the comment "Dates: each rule expanded over the schedule's year" and the module docstring line "the dates each rule gives over the schedule's year" in `tests/unit/test_neighborhood_schedule.py`; the sheet's sentence "the next 3 the rule gives in 2026" in `scripts/coming_up_reading_sheet.py`.

Edited by M3: `docs/specs/coming-up.md` (its first paragraph's "why a neighborhood date comes from the printed rule alone, `0110`"; "The schedule file"; "The loader", whose `occurrences` paragraph says "Nothing is produced for another year"; "What a neighborhood entry shows"; "Saving a later revision or the next year's schedule" and the paragraph after it, which cites `D161`; "The page", whose last bullet says "which covers its year only"; "The calendar feed", "so that a reader subscribing late in the year knows why the feed runs out"; "Checking", "because the checked-in schedule gives no date after 2026-12-31"; "Not built", "a schedule for 2027 (`D161`)"); `docs/birmingham/01-sources.md` (the table row "a three-page PDF ... revised February 3, 2026 ... for 2026 ... `0110`" and section 6's "gives no date (`0110`). The schedule covers 2026 only."); `docs/DEBT.md` rows `D161` (deleted) and `D156` (a dated clause; below); the Status line of decision `0110`.

Left alone: the Decision and Rationale of `docs/decisions/0110-a-neighborhood-meetings-date-is-computed-from-the-rule-the-citys-schedule-prints-and-from-nothing-else.md` (records are append-only; only its Status changes); `plans/completed/birmingham-coming-up.md`, which cites `D161` and `0110` as history; `docs/birmingham/06-reader-surfaces.md` and `docs/specs/city-page.md`, which link the page and state no year limit; `source.year`'s error message in the loader, which is still true.

### Debt rows this work passes

Found by grepping `docs/DEBT.md` for each file the Plan of Work edits. `D161` is paid: its trigger "the city publishes a 2027 schedule, or 2027-01-01" is what this plan answers; the half that stays live (a later schedule is published) moves to a new row in M3, and the row is deleted. `D156` (no note on a meeting whose date is a city holiday; `_neighborhood_entry` and `coming_up.html`) is not tripped, its trigger being "a city-published holiday list is found, or a reader reports a listed meeting that was not held on a holiday"; but it cites decision `0110`, and carried dates make it more likely to bite (Jones Valley's first Friday is 2027-01-01), so M3 adds a dated clause to the row saying both and naming the new decision. `D162` (`get_schedule` loads on first use) is not tripped: its trigger is `D34`'s payment for `src/docket/web/__init__.py`, which this plan does not edit, and M1 does not change `get_schedule` or its cache. `D159` and `D160` and `D167` name `coming_up.py` for the calendar and cancellation code; their triggers (the next plan that touches the calendar rung of `meeting_types.py`; such an event is seen on the city's calendar; a calendar event with another status is stored) are not this work. `D165` names `coming_up.html`'s `section.cu-sources`; its trigger is "the next change to either feed's channel text or to stage 3c's log line, or a reader or the operator reports a hearing the page lacks", and this plan changes the neighborhood paragraph only. `D168` and `D163` name `src/docket/web/ics.py`, which this plan does not edit. `D7`, `D87`, `D155` and `D205` name `src/docket/web/public.py`, which this plan does not edit. `D157` and `D158` name the feature for other bodies and the hearing reader. `D70` (numbers allocated by hand) governs M3's numbering, as the Decision Log says.

### Work in flight

`plans/active/birmingham-vote-links-stop-the-damage.md` is on `origin/main` with every milestone ticked and touches no file of this plan. Open pull request #237 (`plan/birmingham-vote-linking-pilot`) touches `docs/DEBT.md` and `docs/decisions/` and none of the coming-up files; #235 touches `docs/DEBT.md`. M3's edits to `docs/DEBT.md` are one deleted row, one row extended and new rows appended, so a merge conflict there, if one comes, is resolved by keeping both sides.

## Plan of Work

### M1. Dates past the schedule's year

In `content/coming-up/birmingham/neighborhood-schedule.yaml`, add two keys to the `source` block, after `year`: `page: "https://www.birminghamal.gov/government/city-departments/community-resource-services-division/neighborhood-meetings"` and `no_later_schedule_on: 2026-12-28`. Touch no association row in this milestone.

In `src/docket/services/neighborhood_schedule.py`: add `page` and `no_later_schedule_on` to `_SOURCE_KEYS` and to `Schedule` (after `year`); `load_schedule` requires `page` to be text and `no_later_schedule_on` to be a date, with the messages the neighbouring keys use. Change `occurrences` to compute, for each dated association, each year from the later of `schedule.year` and `start.year` through `end.year`, each of its months, keeping the dates inside the range; the order of the result is unchanged. Add `carried(schedule, on)`, true when `on.year` is later than `schedule.year`. Rewrite the two docstrings listed in Context.

In `src/docket/services/coming_up.py`: `_neighborhood_entry` appends, as the last line of `detail` and only when `neighborhood_schedule.carried(schedule, on)`, the line `Date computed from the city's <year> schedule; the city had published no later one as of <date>.`, with `schedule.year` and `_long_date(schedule.no_later_schedule_on)`. `schedule_source(slug, *, today=None)` returns three more keys: `page`, `no_later_schedule_on`, and `carries`, true when `(today + WINDOW_DAYS days).year` is later than the schedule's year, `today` defaulting to `_today()` as in `list_entries`. Update the module docstring's sentence on the neighborhood kind.

In `src/docket/web/templates/coming_up.html`, replace the neighborhood paragraph of `section.cu-sources`. When `schedule.carries` is false it reads: "Neighborhood dates are computed by docket.pub from the monthly rule in the city's 2026 schedule, <the title, linked to `schedule.url`> (revised February 3, 2026). A meeting moved for a holiday is not reflected." When it is true, one sentence stands between those two: "The city had published no schedule for a later year when docket.pub last checked <a link to `schedule.page` with the words "its neighborhood meetings page">, on December 28, 2026, so the dates listed after 2026 are computed from the 2026 schedule's rules and may change when the city publishes a new schedule." Every year and date in both is printed from `schedule`, none typed into the template. The subscribe block's summary is not changed.

In `scripts/coming_up_reading_sheet.py`: `sheet` asks `occurrences` for `today` through `today + 366 days`, so every dated row prints three next dates whatever the day; the "none left in <year>" branch, which nothing can reach any longer, and its test are removed; the header gains two lines after the year's, `- City page that lists the schedule: <page>` and `- No later schedule published as of: <date>`; the paragraph's "the next 3 the rule gives in 2026, counted from the day this sheet was generated" becomes "the next 3 the rule gives, counted from the day this sheet was generated; a date after 2026 is carried forward from the 2026 schedule's rule". Regenerate `docs/runbooks/coming-up-reading-birmingham.md` with the command under Concrete Steps.

Tests, written first and seen to fail (a test of a name that does not exist yet imports it inside the test function). In `tests/unit/test_neighborhood_schedule.py`: `test_nothing_is_produced_for_another_year` is replaced by `test_a_later_year_is_computed_from_the_same_rules` (the whole of 2027 is 1,158 occurrences, all dated 2027; Acipco-Finley's first three are 2027-01-06, 2027-02-03 and 2027-03-03; Jones Valley's first is 2027-01-01; Overton's months in 2027 are 2, 4, 6, 8, 10, 12 and its first date is 2027-02-02; 2027-01-01 through 2028-12-31 is 2,316), `test_nothing_is_produced_before_the_schedules_year` (2025 is empty), and `test_a_range_across_the_years_end_holds_both_years` (2026-12-20 through 2027-02-28 holds dates of 2026 and of 2027, and Huffman's are 2026-12-28, 2027-01-25 and 2027-02-22). `test_the_year_is_the_schedules_own` stays as it is and must still pass: with the year replaced by 2027, a range from 2026-01-01 gives Acipco-Finley twelve dates, the first 2027-01-06. `carried` is true for 2027-01-01 and false for 2026-12-31 and for a 2025 date. The `source` assertions gain the two keys; `_doc()` gains them; `REFUSALS` gains a missing `page`, a missing `no_later_schedule_on`, a `page` that is not text, and a `no_later_schedule_on` written as text. In `tests/services/test_coming_up.py`: `test_in_2027_there_is_no_neighborhood_entry` is replaced by `test_in_2027_neighborhood_entries_are_carried_from_the_2026_schedule` (on 2027-01-05 Acipco-Finley's entries are dated 2027-01-06, 2027-02-03 and 2027-03-03, the first has the UID `na-acipco-finley-20270106@docket.pub`, and the last line of each one's `detail` is `Date computed from the city's 2026 schedule; the city had published no later one as of December 28, 2026.`); `test_an_entry_of_the_schedules_own_year_has_no_carried_line` (on the fixed day, the entry dated 2026-12-02 has no line beginning "Date computed from", and the one dated 2027-01-06 has it last); `test_schedule_source_says_whether_the_window_reaches_past_the_year` (`carries` is false for today 2026-11-01, whose window ends 2026-12-31, and true for 2026-11-02, for the fixed day and for 2027-03-01; the dict holds `page` and `no_later_schedule_on`); `test_neighborhood_meetings_are_listed_from_today_through_sixty_days_ahead` gains the January date where the window reaches it (the fixed day gives 2026-12-02 and 2027-01-06; 2026-11-04 and 2026-11-05 are unchanged, their windows ending 2027-01-03 and 2027-01-04; 2026-10-03 and 2026-10-02 are unchanged). In `tests/web/test_coming_up_page.py`: `test_a_window_with_nothing_in_it_says_so` keeps its name and its assertion and gets its emptiness from `seed.use_schedule(monkeypatch)` with no association in place of the 2027 day; `test_a_2027_day_lists_neighborhood_meetings_and_says_which_schedule_they_come_from` (today 2027-03-01, no seeded row: the page has an article `na-acipco-finley-20270303`, that article has a `p.cu-detail` with the carried line, "Nothing is listed" is absent, and `section.cu-sources` holds "had published no schedule for a later year", "on December 28, 2026", "the dates listed after 2026 are computed from the 2026 schedule's rules", and one link whose `href` is the city page's address); `test_a_window_inside_the_schedules_year_does_not_say_dates_are_carried` (today 2026-10-01, whose window ends 2026-11-30: `section.cu-sources` holds "from the monthly rule in the city's 2026 schedule" and not "for a later year", and no article holds "Date computed from"); in `test_where_these_dates_come_from_names_each_source_and_what_is_not_reflected`, "covers 2026 only" is replaced by "from the monthly rule in the city's 2026 schedule" and "had published no schedule for a later year", since the fixed day's window reaches January. In `tests/web/test_coming_up_feed.py`: `test_a_carried_meeting_says_which_schedule_it_comes_from_in_its_description` (on the fixed day the feed, unfolded, holds an event with UID `na-acipco-finley-20270106@docket.pub` whose `DESCRIPTION` has the carried line among its lines, and the event `na-acipco-finley-20261202@docket.pub` has no such line). In `tests/unit/test_coming_up_reading_sheet.py`: `test_the_next_dates_run_past_the_schedules_year` (generated for 2026-12-03, Acipco-Finley's last line is "  - Next dates: Wednesday, January 6, 2027; Wednesday, February 3, 2027; Wednesday, March 3, 2027"; for 2027-03-01, Huffman's is "  - Next dates: Monday, March 22, 2027; Monday, April 26, 2027; Monday, May 24, 2027"), `test_an_association_with_no_date_left_says_so` is removed, the header test gains the two new lines, and the two blocks pinned for the test's day 2026-11-17 now end with three dates: Acipco-Finley's "  - Next dates: Wednesday, December 2, 2026; Wednesday, January 6, 2027; Wednesday, February 3, 2027" and Overton's "  - Next dates: Tuesday, December 1, 2026; Tuesday, February 2, 2027; Tuesday, April 6, 2027".

Then the 13 tests that unpack one entry (named in Context) are mended, each by selecting the entry it means by its 2026 date or UID, without weakening what it asserts; where a test's subject is the single neighborhood meeting of a day, it keeps that day.

Then the removals file `tests/removals/birmingham-neighborhood-dates-in-2027/m1.json`, with at least these removals, each failing a named test: the year loop put back to `schedule.year` alone; the lower bound `schedule.year` dropped so that an earlier year is produced; the carried line appended always; the carried line never appended; `carries` always false; `carries` computed from today's year and not the window's end; the template's carried sentence taken out of its condition; each new key no longer required by the loader; the sheet's range put back to December 31 of the schedule's year.

### M2. The revision of 2/18/2026

Precondition, checked before anything else: the file `content/coming-up/birmingham/sources/NA_Meeting_Schedule_2026_rev._0.pdf` is in the worktree and committed (the operator's step under Validation and Acceptance, "Operator, before M2"). If it is not, the session records that in Surprises & Discoveries, ticks nothing, changes nothing else, and stops; it does not fetch the file. If it is there with a SHA-256 other than the one in Context, the city has replaced the file since the author read it: the session records the digest it observes, runs the comparison again by the fold rule, and transcribes what the saved file prints, noting each difference from the author's five rows in Surprises & Discoveries.

Follow `docs/specs/coming-up.md`, "Saving a later revision or the next year's schedule", from its step 2 (step 1, the fetch, is the operator's). In `content/coming-up/birmingham/sources/README.md`, replace the table's row and the first sentence's fetch date: the file, 'printed "Revised 2/18/2026"', five pages, one table of 99 associations, the public address, the read date, the digest. The read date is the day the operator fetched it, read from `git log -1 --format=%cs -- content/coming-up/birmingham/sources/NA_Meeting_Schedule_2026_rev._0.pdf`. Remove the older PDF with `git rm`.

In `neighborhood-schedule.yaml`: the `source` block's `revised: 2026-02-18`, `url` (the address in Context), `file: "sources/NA_Meeting_Schedule_2026_rev._0.pdf"`, `sha256`, `read`; `title`, `year`, `page` and `no_later_schedule_on` unchanged; the header comment names this plan beside the first. Then read every one of the 99 rows against the PDF: its five pages as images (the Read tool shows a PDF's pages) and its table as folded. The author's comparison expects exactly five rows to change, as Context lists them, and for those the transcription is: North Eastlake `ordinal: third`, `weekday: thursday`; Norwood `ordinal: fourth`, `weekday: tuesday`; the name `"Riley Travellick"` with `ordinal: third`, `weekday: monday`, `time: "18:00"` and `place: "Riley Center 3617 Hickory Avenue SW, Birmingham, AL 35221"`; Sherman Heights `ordinal: first`, `weekday: monday`, `time: "17:30"`, `place: "Morning Star Baptist Church 100 40th Avenue North, 35207"` and `remote` unchanged; Zion City `type_text: "Teleconference"`; each with `rule_text` as printed. A difference the reading finds beyond those five is transcribed as printed and recorded in Surprises & Discoveries; no rule is invented for Glen Iris or Bridlewood. Append a `checked` entry: `by: "Claude, plan birmingham-neighborhood-dates-in-2027 M2"`, `on:` the session's date, `how: "every row compared with the saved PDF's pages and with its table as the cross-check folds it"`.

In `tests/unit/test_neighborhood_schedule.py`: `PDF_NAME` and `PDF_SHA256`; the `source` assertions (revised 2026-02-18, the read date); a test that the last `checked` entry is this session's, the first staying as it is; the fold (`_fold`, under Interfaces and Dependencies) applied inside `cross_check` and wherever a test reads the table's rows, with `_is_header` replaced by it; `test_the_saved_pdfs_table_has_two_header_rows_and_99_associations` restated as 184 raw rows folding to 99 records, none without a name; `test_highland_park_is_the_one_row_the_table_reading_gets_wrong` on the folded records; a new `test_a_split_row_is_folded_into_one_record` on made-up rows (a rule row with an empty first cell, then its name, then an empty row, gives one record; a name split over two rows is joined with one space; a row of a shape the rule does not know raises); `test_misspellings_stay_as_the_city_printed_them` gives Zion City "Teleconference" and adds Mason City "Teleconfernce"; a test that the four changed rules are transcribed as above and that no association is named "Riley Travelick"; hand-worked dates for the changed rows (North Eastlake 2026-11-19 and 2027-01-21; Norwood 2026-11-24 and 2027-01-26; Riley Travellick 2026-11-16 and 2027-01-18; Sherman Heights 2026-11-02 and 2027-01-04). The counts 99, 1,158 and 97 dated associations do not change. In `tests/support/coming_up_seed.py`, `PDF` becomes the new address. In `tests/services/test_coming_up.py` and `tests/web/test_coming_up_page.py`, `date(2026, 2, 3)` and "revised February 3, 2026" become the new revision date; in `tests/unit/test_coming_up_reading_sheet.py`, "- Revised: 2026-02-03" likewise. Any other test the new rows fail is mended to the printed row and named in Surprises & Discoveries.

Regenerate the reading sheet and read its five changed blocks against the PDF. Then the removals file `tests/removals/birmingham-neighborhood-dates-in-2027/m2.json`: each of the five changed rows put back to its old value in the YAML (the cross-check fails on each); the digest changed by a digit; and, in the test file's own fold, the joining of a name-only row removed (the cross-check then fails), if the removal check's contract (`docs/capabilities/removal-check.md`) allows a removal in a test file, and otherwise that one is covered by `test_a_split_row_is_folded_into_one_record` and said so in the Decision Log.

### M3. The record

Write the decision record under `docs/decisions/` by `docs/decisions/DECISION_FORMAT.md`, with the number the Decision Log's rule gives. Its title: "A neighborhood meeting's date is computed from the rule printed in the most recent schedule the city has published, in that schedule's year and after it, and the page says so". Its Decision states: the city's own published schedule is the only source of a neighborhood meeting's date and no third-party site is read; the rule printed for an association gives its dates in the schedule's year and in every later year until a later schedule is saved, never an earlier one; every carried date says which year's schedule it comes from and the day docket.pub last found no later one on the city's page, on the entry and under the list; a row that states no recurring day is given no dates; no date is moved or annotated for a holiday. Its Rationale names `0110` as the record it supersedes and says what `0110` keeps and what changes; quotes the operator's sentence of 2026-12-28 (Purpose); says what stopping at the year cost (an empty neighborhood section from January 1 with the city's rules unchanged and unpublished for the new year, `D161`); names the alternative of waiting for the city's 2027 schedule and what it would cost; and says why the carried sentence is dated and linked ("Source or silence": the claim that the city has published nothing newer is docket.pub's, so it names the day and the page). Date: 2026-12-28, Darrell Nance (operator), on the question put by Claude; built by this plan. Status: accepted. Then change the Status of `0110` to `superseded by <the number>` and nothing else in that file. Graduate from this plan's Decision Log only what binds future work; the Riley Travellick naming and the fold belong in the spec, not in a record.

Rewrite the sentences of `docs/specs/coming-up.md` and `docs/birmingham/01-sources.md` listed in Context so that each states what the code now does: the two new `source` keys and what they mean; `occurrences` over the schedule's year and later ones; the carried detail line and where it shows; the page's two forms of the paragraph and the condition between them; the later revision (five pages, revised February 18, 2026, 99 associations); the fold in the cross-check and why (37 rows split over three); the save procedure gaining a step, "look at the city's page for a schedule of a later year and set `source.no_later_schedule_on` to that day", and its fetch step saying that a factory session cannot fetch and the operator does; the tests' particulars paragraph without `D161`; the old association address answering 404 after a renamed row; "Checking" saying the fixed day's window reaches into January 2027 and holds carried dates; "Not built" naming the new rows.

In `docs/DEBT.md`: delete the `D161` row. Extend `D156` with a clause dated the session's day: the decision it cites is superseded by the new one, which keeps the holiday clause; carried dates have no holiday handling either (Jones Valley's first Friday is 2027-01-01). Add, with ids by the Decision Log's rule: a row for the hand-kept date and the unwatched page (the carried dates rest on `source.no_later_schedule_on`, which a person sets after looking at the city's page; nothing fetches that page or the PDF, and the revision of 2/18/2026 went unnoticed from February to December 2026; where: `content/coming-up/birmingham/neighborhood-schedule.yaml`, `src/docket/services/neighborhood_schedule.py`, `docs/specs/coming-up.md`; why deferred: a scheduled fetch of a city page is a new worker task and a polite-scraping question, outside a time-sensitive fix; trigger: the city publishes a schedule for 2027 or a later revision of this one, in which case it is saved by the spec's procedure and the tests fixed on November 2026 are restated, or `no_later_schedule_on` is more than 31 days old while dates are being carried, in which case the page is looked at again and the date moved, or a reader reports a carried date wrong); and a row for the operator's steps after the merge, in order, with "the pull request merges" as its trigger (the steps under Validation and Acceptance, "Operator, after the merge").

## Concrete Steps

Every command runs from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-neighborhood-dates-in-2027`, with its own `venv/`.

Each milestone session starts and ends with the one check command (about 106 seconds on the development machine; budget 480):

    ./tools/verify

Its last lines are one summary line per check and the time against the budget, and it exits 0 only when all seven checks passed. A second run in the same checkout while one is running is refused with exit 3.

The coming-up tests by hand, on a throwaway database of their own (never bare `pytest`: `tests/conftest.py` refuses any database not named `docket_test_*`). This form was run at authoring with the suffix `author`: the database built, 447 tests were collected, and the drop exited 0.

    export DATABASE_URL=$(tools/test-db --suffix m1 2>/dev/null)
    venv/bin/python -m pytest -p no:cacheprovider -q -rfE tests/unit/test_neighborhood_schedule.py tests/unit/test_coming_up_reading_sheet.py tests/unit/test_ics.py tests/services/test_coming_up.py tests/web/test_coming_up_page.py tests/web/test_coming_up_feed.py tests/web/test_hearings_rss_flagged.py > "${TMPDIR:-/tmp}/cu-m1.txt" 2>&1; echo "exit=$?"
    grep -E "^(FAILED|ERROR)| passed| failed" "${TMPDIR:-/tmp}/cu-m1.txt"
    tools/test-db --drop --suffix m1

The reading sheet (run at authoring to a scratch file: exit 0, 99 box lines):

    venv/bin/python scripts/coming_up_reading_sheet.py birmingham > docs/runbooks/coming-up-reading-birmingham.md

What the loader makes of the changed rows (run at authoring on the unchanged tree, where it printed `2026-02-03 sources/2026_NA_Meeting_Schedule_rev._2-3-2026.pdf 99` and the four old rules under the old spelling):

    venv/bin/python -c "
    from pathlib import Path
    from docket.services.neighborhood_schedule import load_schedule
    s = load_schedule(Path('content/coming-up/birmingham'))
    print(s.revised, s.file, len(s.associations))
    for a in s.associations:
        if a.name in ('North Eastlake', 'Norwood', 'Riley Travelick', 'Riley Travellick', 'Sherman Heights', 'Zion City'):
            print(a.name, '|', a.ordinal, a.weekday, a.time, '|', a.type_text, '|', a.place)
    "

The removal check, after its file is committed and the tree is clean:

    tools/removal-check tests/removals/birmingham-neighborhood-dates-in-2027/m1.json

It exits 0 when every removal failed a named test; the session records its first and last lines.

## Validation and Acceptance

### M1

The new tests named in the Plan of Work fail before the code changes and the session records that run's summary line. Afterwards: `./tools/verify` exits 0 with all seven checks ok. The by-hand run above prints `exit=0` and no line beginning `FAILED` or `ERROR`. The same command with `-k "test_a_later_year_is_computed_from_the_same_rules or test_in_2027_neighborhood_entries_are_carried_from_the_2026_schedule or test_a_2027_day_lists_neighborhood_meetings_and_says_which_schedule_they_come_from or test_a_window_inside_the_schedules_year_does_not_say_dates_are_carried or test_a_carried_meeting_says_which_schedule_it_comes_from_in_its_description or test_the_next_dates_run_past_the_schedules_year"` added reports 6 passed (one test per function, none parametrized) and the rest deselected; that `-k` form was not run at authoring, the tests not existing yet. `tools/removal-check tests/removals/birmingham-neighborhood-dates-in-2027/m1.json` exits 0. `grep -c "Next dates: none left" docs/runbooks/coming-up-reading-birmingham.md` prints 0, and `grep -c "^- \[ \]" docs/runbooks/coming-up-reading-birmingham.md` prints 99. `grep -c "covers" src/docket/web/templates/coming_up.html` prints 0 (it prints 1 on the tree as authored, the line "which covers {{ schedule.year }} only").

### M2

`git ls-files content/coming-up/birmingham/sources/` prints exactly `README.md` and `NA_Meeting_Schedule_2026_rev._0.pdf` under that directory, and `sha256sum` of the PDF prints the digest the README, the YAML and `PDF_SHA256` hold. `./tools/verify` exits 0 with all seven checks ok, which includes `test_every_association_is_one_row_of_the_saved_pdfs_table` running against the later file. The loader command above prints `2026-02-18 sources/NA_Meeting_Schedule_2026_rev._0.pdf 99`, then `North Eastlake | third thursday 18:00`, `Norwood | fourth tuesday 18:00`, `Riley Travellick | third monday 18:00` with the Riley Center, `Sherman Heights | first monday 17:30` with Morning Star Baptist Church, and `Zion City | first monday 18:30 | Teleconference`, each line continuing with the cells as transcribed, and no line for "Riley Travelick". `head -12 docs/runbooks/coming-up-reading-birmingham.md` shows "- Revised: 2026-02-18" and the new digest. `tools/removal-check tests/removals/birmingham-neighborhood-dates-in-2027/m2.json` exits 0. The plan's Surprises & Discoveries says how many rows the session's reading changed and names any beyond the author's five.

### M3

`ls docs/decisions/` shows the new record, and its number occurs once in that directory and in no open pull request's `docs/decisions/` (the session records the `gh pr list` output it read). `git diff origin/main -- docs/decisions/0110-a-neighborhood-meetings-date-is-computed-from-the-rule-the-citys-schedule-prints-and-from-nothing-else.md` shows one line removed and one added, the Status. `grep -c "^| D161 |" docs/DEBT.md` prints 0; `grep -c "D161" docs/specs/coming-up.md docs/birmingham/01-sources.md` prints 0 for each; the two new rows are in `docs/DEBT.md`, the second with "the pull request merges" as its trigger; the `D156` row names the new decision. `grep -c "covers 2026 only\|covers its year only\|Nothing is produced for another year\|no date after 2026-12-31\|February 3, 2026" docs/specs/coming-up.md docs/birmingham/01-sources.md` prints 0 for each. `./tools/verify` exits 0 with all seven checks ok. This milestone does not move the plan to `plans/completed/` and does not write the closing retrospective; the retro stage does both.

### Operator, before M2

No session can make this request. In the WSL window on the Legion, before `/cycle-run` is launched (or at the latest before its second milestone):

    cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-neighborhood-dates-in-2027
    curl -sS -o content/coming-up/birmingham/sources/NA_Meeting_Schedule_2026_rev._0.pdf 'https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-02/NA_Meeting_Schedule_2026_rev._0.pdf'
    sha256sum content/coming-up/birmingham/sources/NA_Meeting_Schedule_2026_rev._0.pdf
    git add content/coming-up/birmingham/sources/NA_Meeting_Schedule_2026_rev._0.pdf
    git commit -m "content: the city's neighborhood schedule printed Revised 2/18/2026, as fetched"

The digest should be `d4095019285c1ed619d7787d389591ea3b407ad6ef9c3cafaf821e5713f8ef9a`, as the author's fetch of 2026-12-28 printed; a different one means the city has replaced the file, and M2 says what the session does then. The `curl` line was run at authoring with a scratch output path and printed HTTP 200 and 198,600 bytes; the `git` lines were not run.

### Operator, after the merge

In order, from a clean `main` in the WSL checkout on the Legion; none is a clause of any milestone. (1) `scripts/deploy.sh --service docket-web`. This is the time-sensitive step: until it runs, production lists no neighborhood meeting from 2027-01-01. The worker needs no deploy for this plan. (2) Check:

    curl -s 'https://docket.pub/al/birmingham/coming-up.ics?kind=neighborhood' | grep -c BEGIN:VEVENT
    curl -s https://docket.pub/al/birmingham/coming-up/ | grep -c "had published no schedule for a later year"
    curl -s -o /dev/null -w '%{http_code}\n' 'https://docket.pub/al/birmingham/coming-up.ics?association=riley-travellick'
    curl -s -o /dev/null -w '%{http_code}\n' 'https://docket.pub/al/birmingham/coming-up.ics?association=riley-travelick'

The first prints a number well above zero (some two hundred in a 60-day window), the second 1, the third 200, the fourth 404. (3) A look in a browser at `https://docket.pub/al/birmingham/coming-up/?kind=neighborhood`: a January entry shows its "Date computed from the city's 2026 schedule" line, and "Where these dates come from" links the city's page. No session has a browser, so how the line sits in the article is seen here first. (4) Optionally, read the five changed blocks of `docs/runbooks/coming-up-reading-birmingham.md` against the city's PDF and add a `checked` entry under his own name. (5) From then on, the trigger of the new debt row: look at the city's page for a 2027 schedule.

## Idempotence and Recovery

Every step edits checked-in files and can be repeated; nothing writes a database beyond the throwaway ones, which `tools/test-db --drop --suffix <s>` removes and `./tools/verify` drops itself. Regenerating the reading sheet overwrites it. If the loader refuses the YAML after M2's edit, its message names the file and the association or the digest; the YAML and the README are corrected together. A session that ends part way commits what is coherent, splits its Progress entry in place (completed: X; remaining: Y), and records the split in the Decision Log. To take the whole change back after a deploy, revert the merge and deploy `docket-web` again; no data is migrated.

## Artifacts and Notes

The observable difference, as the author's trial of the loop printed it for the day 2027-01-05 (one of the 19 failures above): the service returned 209 neighborhood entries where the test expected none, the first `na-oakwood-place-20270105@docket.pub`. That count is from the February 3 rows and will differ slightly after M2; no acceptance clause depends on it.

Dates worked by the rule on a calendar, used by the tests above. First Wednesday (Acipco-Finley): 2027-01-06, 2027-02-03, 2027-03-03, 2027-04-07. First Friday (Jones Valley): 2027-01-01. Fourth Monday (Huffman): 2026-12-28, 2027-01-25, 2027-02-22, 2027-03-22, 2027-04-26, 2027-05-24. First Tuesday in Overton's months: 2026-12-01, 2027-02-02, 2027-04-06. Third Thursday (North Eastlake after M2): 2026-11-19, 2027-01-21. Fourth Tuesday (Norwood after M2): 2026-11-24, 2027-01-26. Third Monday (Riley Travellick after M2): 2026-11-16, 2027-01-18. First Monday (Sherman Heights after M2): 2026-11-02, 2027-01-04. Windows: 2026-11-01 plus 60 days is 2026-12-31; 2026-11-02 plus 60 is 2027-01-01; 2026-11-16 plus 60 is 2027-01-15; 2026-10-01 plus 60 is 2026-11-30; 2027-01-05 plus 60 is 2027-03-06; 2027-03-01 plus 60 is 2027-04-30. Each was printed by applying `_ordinal_weekday`'s arithmetic to the rule at authoring.

## Interfaces and Dependencies

No new library. `pdfplumber` and `PyYAML` are already in the venv.

In `src/docket/services/neighborhood_schedule.py`, at the end of M1: `Schedule` has the fields `title`, `revised`, `url`, `file`, `sha256`, `read`, `year`, `page: str`, `no_later_schedule_on: date`, `checked`, `associations`; `occurrences(schedule: Schedule, start: date, end: date) -> list[Occurrence]` is unchanged in signature and order; and

    def carried(schedule: Schedule, on: date) -> bool:
        """True when `on` is in a later year than the schedule was published for."""

In `src/docket/services/coming_up.py`, at the end of M1:

    def schedule_source(slug: str, *, today: date | None = None) -> dict | None:
        """title, url, revised, year, page, no_later_schedule_on, and carries (bool); None for a city with no schedule."""

The fold, for `tests/unit/test_neighborhood_schedule.py` in M2. This is the rule the author ran on both PDFs on 2026-12-28 (184 rows to 99 records on the later one, 101 to 99 on the saved one); `_norm` is the test file's existing function, lower-cased letters and digits only:

    HEADER_CELLS = {"neighborhood", "association", "neighborhoodassociation",
                    "meetingdateandtime", "meetingtype", "meetinginformation"}

    def _is_header_cell(cell):
        n = _norm(cell)
        return n in HEADER_CELLS or n.startswith("revised")

    def _fold(rows):
        records = []
        for row in rows:
            cells = [" ".join((c or "").split()) for c in row]
            filled = [c for c in cells if c]
            if all(_is_header_cell(c) for c in filled):
                continue                      # a header fragment, or a row with nothing in it
            if cells[1]:
                records.append(cells)         # a rule: a new association, named here or just below
            elif cells[0] and not any(cells[1:]) and records:
                records[-1][0] = (records[-1][0] + " " + cells[0]).strip()   # a name, or the rest of one
            else:
                raise AssertionError(f"a table row of no known shape: {row!r}")
        return records

A record is a list of four strings: name, rule, type, information. The cross-check's comparisons are unchanged; they run on records in place of raw rows, and its message for an untranscribed row keeps its words ("table row 'Zion City' is transcribed by no association").

## Revision notes

2026-12-28, authored. Deliberately left out of this plan, each from the scope brief: fetching the city's PDF or page on a schedule, or detecting a new revision automatically (a new debt row in M3 records it); holiday notes or moved dates (`D156`, which needs a city-published holiday list); any rule for Glen Iris or Bridlewood, which the later revision prints as before; a 2027 schedule itself, which the city has not published (when it does, the spec's save procedure applies and the carried sentence stops on its own once the window lies inside the new schedule's year); other cities' schedules and the city's other hearing bodies (`D157`); moving the schedule's loading to application start (`D162`); the deploy to production, which is the operator's after the merge; and any change to `docs/specs/city-page.md` or `docs/birmingham/06-reader-surfaces.md`, which state no year limit. One thing the brief left to a milestone was moved to the author and the operator: the brief had the session that saves the file fetch it "with one request", and a factory session may make no request, so the author read the PDF and the city's page while authoring (Context) and the operator saves the file before M2.
