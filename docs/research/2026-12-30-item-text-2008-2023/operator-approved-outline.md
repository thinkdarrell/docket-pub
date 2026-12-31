# Birmingham Step 2 Plan: Full Agenda Text for Historical Items (2008–2023)

**Project:** docket.pub (Birmingham, AL, vote-linking effort, step 2)
**Status:** Revision 3, 2026-12-30. Revision 2 by the team, with the second review's six points settled against the code and the saved dry runs.
**Tooling:** `scripts/match_agenda_text.py` (`fetch`, `dry-run`, `apply`, `requeue`; `undo` and `check` are new in M1)
**Related:** `docs/DEBT.md`, `docs/runbooks/birmingham-fix-the-record.md`, the research READMEs of pull requests #237 and #241

What changed from revision 2 is listed in section 9. Figures marked "local copies" were computed on 2026-12-30 from the dry-run plans saved by the pilot and the fixes plan for 2009, 2010, 2013, 2014, 2016, 2018, 2021 and 2022. The other eight years have not been dry-run by anyone.

## 1. Purpose and preconditions

Every Birmingham council agenda item in Granicus-indexed meetings from 2008 to 2023 holds the full text the agenda PDF prints, in place of an index-point title cut at about 255 characters. 2024 to 2026 are done.

- **Needed for step 4.** The vote matcher links by item words, case numbers and the consent mark, and was measured on items holding agenda text.
- **Reader value (`D239`).** About 23,000 cut titles become whole.

**How the command behaves today (verified on #241):**

- `apply` sets six columns in one statement per meeting: `title`, `description`, `is_consent`, `sponsor`, `dollars_amount`, `topic`. It flips `is_consent` where the PDF says otherwise, and `dry-run` counts the flips.
- The window is `--since` and `--until`. The cache is `data/archived_agendas/text-backfill`. `fetch` waits at least 2 seconds per request and takes `--seed DIR`.
- Each update is guarded: a row whose title or description changed since the plan was read is left alone and counted.
- `apply` refuses to start above 800 MB and stops between meetings past it.
- `requeue` leaves meetings before 2025 alone unless told otherwise.
- `agenda_items.section` exists and is empty. `agenda_items` has no `updated_at`.
- Each stored row already gets one outcome: `matched_text`, `matched_number_only`, `text_differs`, `tail_differs`, `not_in_pdf`, `addendum_bare`, `not_an_item`, `pdf_row`. The last four of the unmatched kinds are what the 5% stop line counts.
- `apply` also inserts any item the PDF holds and no stored PDF row does, even without `--insert-empty`. On the local copies that was 0 for every year.
- `dry-run` reports merge groups. **The runbook's merge step is not run for 2008–2023.**

**Preconditions:**

1. #237 and #241 are merged, or the step 2 branch is cut from #241's branch. The decoding mend (`mend_misdecoded`) and `--insert-empty` live there.
2. The matcher pause of section 3.1 is deployed before the first production apply.

## 2. What the saved dry runs already show (local copies)

Three facts shape the design, so they are stated before it.

- **Bare-marker rows are an early-years problem.** Number-only matches: 1,981 in 2009 and 1,819 in 2010, against 46 (2013), 98 (2014), 42 (2016), 6 (2018), 57 (2021) and 133 (2022). 2008, 2011 and 2012 are unknown and likely sit between.
- **Most "disagreeing" worded rows are clerk notes, not renumbering.** Of the worded rows that differ from the PDF item of their number, 41 of 50 in 2009 and 41 of 59 in 2010 hold eight words or fewer after the marker, such as "Amended prior to consent vote". A guard that counted raw disagreements would withhold about 40% of those years' number-only rows (712 of 1,981; 760 of 1,819) on a signal that mostly isn't renumbering.
- **The years over the stop line are over it because of items the PDF lacks, spread thinly.** `not_in_pdf` rows: 129 in 2009 across 38 meetings, 112 in 2014 across 33; no meeting has more than 12. That is the pattern of a few floor or addendum items per meeting, not of a few broken agendas.

## 3. Design decisions

### 3.1 Pause the daily matcher's resolution-number rule before 2024

- **Why.** That rule searches each item's title and description for a number the vote cites, and it is the one rule still running for meetings before 2024. Full text brings cited numbers into the items, so the next daily run would link some of the 5,443 waiting votes by the method the operator ruled stays off (decision `0175`).
- **How.** In `src/docket/analysis/vote_matcher.py`, beside `TEXT_TIERS_FROM` (decision `0167`): the resolution-number tier is not asked for a Birmingham meeting held before 2024-01-01. Because the gate sits in the matcher, every caller is covered: the daily run, a minutes re-read, the number recovery and ingest.
- **Tests first:** a vote of a 2012 meeting whose cited number one item holds is left waiting; the same vote in a 2024 meeting is linked; `heading_links`' forecast line and the two services that describe the tiers still say what the matcher does.
- **Record.** A decision that names the lift: the pause ends when step 4's rematch has run for those years.
- **Cost, stated plainly:** from the deploy until step 4, no vote of a meeting before 2024 is linked by the daily run at all. On 2026-12-29 that rule filed one such vote.

### 3.2 The 5% stop line and "explained" rows

The stop line stays at 5% of rows with a marker. Alongside it the dry run reports an explained share, by a rule a program applies:

- **`addendum`** (explained): `addendum_bare`, or `not_in_pdf` where the row's number is above the highest number the PDF prints.
- **`clerk_note`** (explained): `text_differs` or `tail_differs` where the stored text after the marker is eight words or fewer and none of its words of five letters or more is in the PDF item.
- **`gap`** (unexplained): `not_in_pdf` where the number is at or below the PDF's highest. The PDF should hold it and does not.
- **`differs`** (unexplained): every other `text_differs` or `tail_differs`.
- **`bad_pdf`**: counted per meeting by section 3.5, not per row.

Rules:

- The dry run prints both shares per year and per meeting, and exits 4 as today when the raw share is over 5%.
- A year over 5% raw may be applied only by the operator's ruling at M3, and only when its unexplained share is at or under 5%.
- Before that ruling the operator reads 20 rows of each explained code for that year, drawn by hash, from the stored title and the PDF text only. If more than 2 of 20 are not what the code says, the code's rule is mended and the year is run again.
- A `gap` or `differs` row is never forced onto another item. It keeps its stored text and is listed.

### 3.3 Number-only matches (`D272`)

A bare-marker row has no words, so nothing on the row can confirm its number. The guard therefore works on the meeting.

- **The signal: a shifted row.** A worded row is shifted when it differs from the PDF item of its own number and its words agree with a different item of the same PDF (the existing text comparison, applied to the other items). A clerk note is not shifted; it agrees with nothing.
- **The guard.** A meeting with two or more shifted rows is `version_mismatch`: its number-only matches are not written, its text matches are, and it is listed with the shifted rows and the offset between the two numbers.
- **One shifted row** in a meeting is reported and not acted on.
- **Report-only signals**, printed per meeting and used for the operator's reading, not for blocking: stored numbers the PDF lacks at or below its highest (`gap`), PDF numbers no stored row carries, and the count of each side. Most meetings have a few stored items the PDF lacks, so parity alone cannot block.
- **Scope.** The guard applies to windows that end before 2024-01-01. A test pins that a 2024 meeting's plan is byte for byte what it was.
- **A limit on what it withholds.** M2 reports, per year, the number-only rows withheld. If the guard withholds more than 5% of a year's rows with a marker, that year goes to the operator at M3 with the list of meetings; it is not applied on the default.
- **A quarantined meeting** keeps its stored text. The count per year is carried to step 4 as meetings whose items still lack agenda text, and into `D272` as what is left.

**Measuring the error that remains, without new reading where possible:**

- The pilot's and the fixes plan's samples hold blind, operator-ruled readings naming the true item for votes of 2010, 2016 and 2022 and of the tuning meetings of 2013, 2018 and 2021. For each such vote whose true item is a number-only row, a program compares the agenda text the apply gave that row with the vote's passage in the minutes (shared amount, case number, party or address words).
- 2010 is the year that matters: it is the only spent year that is mostly bare markers.
- If fewer than 30 such rows exist for 2010, a new reading is drawn from 2010's meetings only: 60 number-only rows whose item was voted on, each read against the minutes by two readers as decision `0176` requires.
- M2 reports the rate with and without the guard. The operator rules at M3 whether the early years are applied on it. My proposed bar: at most 3% of sampled number-only rows carry another item's text.
- Twin meetings of spent years (clips 453, 454, 952, 953) are excluded; their minutes were never read.

### 3.4 Meetings with no stored items, and inserts

- **Default: `--insert-empty` is not run on production in this plan.** It is deferred to a follow-on pass (open question 2).
- **Either way, M0 traces what reads `agenda_items`** for a row with no video time (`D288`): the meeting and item pages, search, the AI item pipeline and what it would spend on rows new to it, daily ingest run again on such a meeting, and the hearing reader.
- **M2 counts** the meetings with no stored items and the items they would be given, per year, read-only.
- **Without the flag, `items to insert` must be 0 for every year.** A year where it is not goes to the operator with the items listed.
- **Merge groups** are reported per year and never merged.

### 3.5 A check that the agenda file is an agenda (`D287`)

One function, run on each cached text before a meeting is planned:

- **`same_as_minutes`:** the agenda text is byte for byte the meeting's cached or stored minutes text. This is the one case known (clip 1434).
- **`reads_as_minutes`:** the text holds a roll-call tally (`Ayes:` with `Nays:`) or `upon the roll being called`, or a `RESOLUTION NO.` heading followed by an adoption line.
- **`little_text`:** fewer than 200 characters that are not white space. Today such a file is skipped as "no marker found"; this counts it apart.
- **`date_differs`:** the date printed in the first 25 lines is more than one day from the meeting's date.

How they act:

- `same_as_minutes` skips the meeting from the start, with its own skip reason.
- The other three are **report-only in M2**: the dry run lists every meeting each would flag across the sixteen years. At M3 the operator sees the lists, and each check becomes a skip only if its list reads right. A recessed or special meeting may fairly trip the date check.
- Under `--insert-empty`, any flag blocks the insert for that meeting.

### 3.6 Stubs, headings and addendum items

- A heading row (`not_an_item`) is never given item text.
- A clerk-note row and an addendum row keep all six columns as stored and are listed per year.
- Addendum wording exists only in the minutes; that is step 3's.

### 3.7 The consent flag and the `section` column

- **`is_consent` keeps flipping as it does today.** That is how 2024 to 2026 were applied and how the matcher's copies were made. M2 writes every flip to `consent-flips-YYYY.tsv` (row, stored value, new value, the marker's word) for the operator to read before a year is approved.
- **`section` is not filled by this plan unless M0 shows a usable value.** The pilot found the parsed section never says consent and that a stored section could not replace the consent mark (`D278`, part 3). M0 reports, on the local copies, what the agenda parser yields as a section for each item and how often it is empty or a page artefact. If at least 95% of items get a section label that is a heading the agenda prints, filling it is put to the operator (open question 5) and adds a seventh column to the apply, the record and the undo. Otherwise it stays with step 6.

### 3.8 The record, and a new `undo`

Today the meeting's line is appended to `--applied` after the commit and outside the `try`, and holds only row ids (`D246` part a). There is no undo.

- **The record.** A new `--record FILE` (JSON lines). Before a meeting's transaction: one line `pending` with the run id, the meeting and, for each row, the six columns before and after; flushed and synced. After the commit: one line `committed` with the row ids actually updated and those the guard left alone; flushed and synced.
- **`--applied` keeps its format**, written from the same step, so `requeue` reads it unchanged.
- **`undo --record FILE [--meeting-id N]`**, dry run by default, `--yes` to write. One transaction per meeting. A row is restored only when its six columns still equal the "after" values; otherwise it is left and listed. A `pending` line with no `committed` line is resolved by reading the row: equal to "after" means the commit happened, equal to "before" means it did not.
- **The drill**, as a test on a throwaway database: apply; apply again (0 rows); undo; all six columns of every row equal the snapshot taken before; undo again (0 rows). A second test interrupts between the commit and the `committed` line.
- **Sizing.** With the crash cases and the drill this is two to three days, not half a day.

### 3.9 Hearings, search and AI lines

- **Search:** the trigger fires on every updated row; one transaction per meeting keeps it short.
- **Hearings:** the dry run already reports hearings newly read from fuller text. M0 confirms from the code that a hearing dated in the past cannot reach `/coming-up/`, its `.ics` or the hearings feed; M2 reports the newly read count per year.
- **AI lines:** 2,846 of 49,639 Birmingham items before 2024 have them (production, read-only, 2026-12-30). They will be stale after the apply. Default: not re-queued until after step 4 (open question 3).

### 3.10 Size

- Production is 440 MB, `agenda_items` 178 MB (2026-12-30). Three years added 22 MB unvacuumed on a copy, so sixteen years is on the order of 120 MB.
- The operator logs the database and table size before the first year and after each.
- Plain `VACUUM ANALYZE agenda_items` after every fourth year. Never `VACUUM FULL`.
- `apply`'s 800 MB stop is unchanged. 750 MB is where the operator pauses and asks before the next year.

### 3.11 Twins and 2023

- The five twin pairs share minutes and votes, not agenda items. Step 2 treats them as any meeting and lists their ids in the M2 report.
- The window takes council meetings whose id is a Granicus clip. M0 counts 2023's meetings by source so the year's coverage is stated.

## 4. Milestones

Each milestone ends with `./tools/verify` passing and the plan's record updated. Tests come before code. Nothing writes to production before M4, and only the operator writes then.

**M0. Read-only audit.**

- The worker's task list: each task that reads `agenda_items` of a meeting before 2024, and what new text does to it.
- The readers of an item with no video time (`D288`).
- What the agenda parser yields as a section, on the local copies.
- 2023's meetings by source; the token cost of re-running the 2,846 AI rows.
- That a past-dated hearing cannot surface.

**M1. The matcher pause.** Section 3.1. Shipped as its own pull request so it can be merged and deployed first.

**M2. The agenda-file check and the explained share.** Sections 3.2 and 3.5, with the per-meeting and per-year report lines.

**M3. The number-only guard.** Section 3.3, with the before-and-after dry runs on the eight local-copy years showing which meetings and rows it withholds, and nothing changed in a 2024 window.

**M4. The record, `undo` and `check`.** Section 3.8. `check --since --until` prints, per year: rows with a marker, rows holding agenda text, rows left by each code, and whether every `committed` row in a record still holds its "after" values.

**M5. The sixteen-year dry run (read-only, production).**

- Seed the cache from the two pilot run directories; fetch the rest.
- Dry-run each year. One scorecard line per year: meetings, planned, skipped by reason, rows with a marker, matched by text, matched by number only, raw unmatched share, unexplained share, rows by code, meetings and rows withheld by the guard, agenda-file flags by kind, `is_consent` flips, items to insert, merge groups, hearings newly read, meetings with no stored items and the items they would be given.
- The number-only error measurement of section 3.3.
- Any year over the stop line is diagnosed from PDFs and stored titles. A parser fault goes back to M2 or M3 with a test, and the year is run again.

**M6. The operator's gate.** The operator reads the scorecard, the samples of explained codes for doubtful years, the consent flips, the agenda-file lists and the number-only measurement, and rules on the open questions and on each year: apply, apply with exceptions, or hold. The runbook for M7 is written from those rulings. The code pull request merges; the operator deploys.

**M7. The apply, by the operator, newest year first.**

- Once, before 2023: export `id`, `meeting_id` and the six columns (and `section`) of every Birmingham item of 2008 to 2023 to a file on the operator's machine; log sizes; confirm the matcher pause is live.
- Per year: dry run and compare with the approved scorecard line; `apply --record` as a dry run, then with `--yes`; `check`; read 10 items against the PDF; log size.
- **Two canary pauses.** After 2023, and again after the first year that is mostly bare markers: wait for the next morning's worker run and confirm no new vote link in a meeting before 2024, no new upcoming hearing, and that `ingest` run read-only on three applied meetings would change no row.
- Stop conditions are the runbook's: a count that differs from the scorecard, a guard count above zero that the operator cannot explain, a fault line, the size checkpoint.

**M8. Close.** The record of each year in the runbook; `D239`, `D246` (a), `D272`, `D278`, `D287`, `D288` cleared or rewritten to what is left; `D289` rewritten if any year's minutes were read; the specs updated; the record files and the export kept outside git.

## 5. Acceptance

1. For every year, the raw unmatched share is at or under 5%, or the operator's ruling on it is recorded with its unexplained share.
2. No row id changed; no row deleted or merged; `items to insert` was 0 or ruled; every changed row is in a record with a `committed` line; the undo drill passes.
3. The share of rows with a marker that hold agenda text is recorded per year, with the rows withheld by each code and by the guard.
4. After each canary: no vote link made by the daily run in a meeting before 2024, no hearing surfaced, ingest unchanged on applied meetings.
5. Final sizes recorded after the last vacuum, under 800 MB.
6. No minutes were read by eye outside 2010, 2016, 2022 and the tuning meetings of 2013, 2018 and 2021, twins excluded.
7. The debt rows are cleared or rewritten.

## 6. Out of scope

- Each vote's own passage on production (step 3) and the rematch (step 4).
- The twin cleanup (`D263`).
- The merge step for these years.
- Any change to the vote matcher other than the pause, or to the passage reader.
- Other cities.

## 7. Constraints

- Production writes, deploys and vacuums are the operator's, from the operator's machine. Sessions have read-only access at most.
- Minutes may be read by eye only for 2010, 2016, 2022 and the tuning meetings of 2013, 2018 and 2021, twins excluded. For every other year: commands, agenda PDFs and stored titles only. The spot-check tooling refuses anything else.
- The developer's local database is never written. Tests run on throwaway test databases.

## 8. Open questions for the operator

Each has a default that stands if nothing is said.

1. **Pause the resolution-number rule for Birmingham meetings before 2024 until step 4?** Default: yes.
2. **Run `--insert-empty` on production in this plan?** Default: no; a follow-on pass after the text is in and M0's trace is read.
3. **Re-queue the 2,846 stale AI rows?** Default: not until after step 4.
4. **A year over 5% raw after the fixes:** apply with the unmatched rows left as they are, or hold the year? Default: apply, only when the unexplained share is at or under 5% and the samples of explained codes read right.
5. **Fill `section`?** Default: no, unless M0 shows the parser's value is usable; then it is asked again.
6. **The bar for number-only rows in the early years:** at most 3% of sampled rows carrying another item's text, measured on 2010. Default: 3%; above it, the early years are held and the question returns with the figures.
7. **A year where the guard withholds more than 5% of rows:** apply the rest and list the quarantined meetings, or hold the year? Default: hold until the operator has read the list.

## 9. What changed from revision 2

- **Number-only guard rebuilt on shifted rows.** Revision 2 counted any worded row that disagreed. The saved dry runs show about four in five of those in 2009 and 2010 are clerk notes, and that such a guard would withhold about 40% of those years' number-only rows. The guard now counts only rows whose words fit a different item, is scoped to before 2024, has a limit on what it may withhold, and says what happens to a quarantined meeting. Count-and-number parity is report-only.
- **"Explained" rows defined by program**, on the outcomes the match already assigns, with an operator sample before a doubtful year counts as explained.
- **`section` no longer a default.** It is filled only if M0 shows a usable value.
- **Agenda-file checks report first**, and the byte-for-byte minutes test is added and acts from the start.
- **The matcher pause sits in the matcher**, beside the existing one, and ships as its own milestone and pull request.
- **Number-only error measured from existing readings** on 2010, with a new two-reader sample only if those are too few, and a proposed 3% bar.
- **Smaller:** acceptance renumbered; `--applied` keeps its format so `requeue` works; a second canary at the first bare-marker year; a named ingest check; the undo sized at two to three days; twins excluded from the years whose minutes may be read; two new open questions (6 and 7).
