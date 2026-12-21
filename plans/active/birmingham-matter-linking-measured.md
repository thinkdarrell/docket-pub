# Measure whether Birmingham agenda items can be linked across meetings into one matter, and freeze the rules or say why not

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub shows each Birmingham City Council agenda item on the page of the meeting it was heard at. The council often handles one piece of business at several meetings: an ordinance is introduced, held over a week, heard, passed, and sometimes recalled; a rezoning has a hearing set at one meeting and held at another. Nothing on the site joins those appearances. A "matter" in this plan means exactly that: the set of agenda items, at different meetings, that are one piece of business. Debt row `D87` item (a) in `docs/DEBT.md` says that joining items into matters "needs its own spike". This plan is that spike.

A spike is a measurement, not a feature. This one is read-only: it changes nothing a reader of the site or the worker would run. It adds no migration, no template, and no file under `src/`. It reads production with SELECT-only statements, copies the 2025 and 2026 Birmingham rows into a throwaway local database, runs a prototype linker kept under `scripts/spikes/`, and has the proposed links graded by hand against the city's own text.

After the plan closes, a reader of the repository can open `docs/research/2026-12-20-item-lineage/` and find: `README.md`, saying what the commissioned research is and which of its claims were checked; `lineage-analysis.md`, the research itself; `results.md`, holding every production figure listed under Milestone 1, the right and wrong counts of the hand-graded links for each tier, what the prototype missed, the largest matter read member by member, the outcome of five benchmark chains, and how many links a week would have needed a person to look; a `grades/` directory with one verdict and its quoted evidence for every graded pair, which the operator spot-checks; and either a frozen rule set with a go or no-go for each of two later build plans, or a statement of the stop condition that was met. The two later plans are called here "fix the record" (recover the agenda text that is stored cut off, and whatever else the measurements show linking needs first) and "link and show" (store matters and show a timeline). `docs/DEBT.md` rows `D87` (a), `D91` and `D158` say what was measured, and a decision record states the difference between "same matter" and "related".

How to see it working: from the worktree, the commands under "Re-running the prototype" in Concrete Steps rebuild the throwaway database from the export and print the same counts `results.md` records; `venv/bin/python -m scripts.spikes.lineage.check_grades` prints one tally line per grades file and finds every quoted piece of evidence in the text it cites; `git diff --name-only origin/main...HEAD` lists no path under `src/` and no template; and `./tools/verify` passes as it does on `origin/main` (observed at authoring: `verify: all 6 checks passed in 87s`).

## Progress

- [x] (2026-12-21 05:14Z) M1: the commissioned research is saved under `docs/research/2026-12-20-item-lineage/` with a README that says what was and was not checked, and `results.md` there holds the production figures of Milestone 1, each beside the statement or the fetch that printed it.
- [x] (2026-12-21 05:34Z) M2: the prototype under `scripts/spikes/lineage/` runs against the throwaway database loaded from the export and prints its counts; the proposed links of tiers 1 to 3, the unlinked same-subject pairs, the largest matter and the five benchmark chains are graded in `docs/research/2026-12-20-item-lineage/grades/`, one verdict with quoted evidence per pair, and `check_grades` finds every quote.
- [ ] M3: `results.md` states every figure and every graded count, and either the frozen rules with a go or no-go for each later plan and the decision record on same matter against related, or the stop condition that was met and what stays unfrozen; `docs/DEBT.md` rows `D87` (a), `D91` and `D158` say what was measured.

Two steps belong to the operator and are not Progress entries, because no session can tick a line that says an operator acted (they are written out under Validation and Acceptance): O1, the production reads, the export and the fetches from the city's site, before M1; and O2, the spot-check of the grades, before M3.

## Surprises & Discoveries

As authored on 2026-12-21 UTC (2026-12-20 Central), no milestone has been executed. What follows is what the author observed while authoring; none of it is a result of the spike.

- Observation: a session on the development machine can reach production read-only by the procedure of `docs/specs/operations.md`.
  Evidence: `PGOPTIONS='-c default_transaction_read_only=on' psql "$(railway variables --service docket-web --kv | grep '^DATABASE_PUBLIC_URL=' | cut -d= -f2-)" -At -c "SHOW default_transaction_read_only" -c "SHOW server_version"` printed `on` and `18.7 (Debian 18.7-1.pgdg13+5)`. The author ran no other statement against production. Whether a `cycle-run` milestone session is allowed the same command was not tested; earlier factory sessions were refused it (`skills/plan-author/SKILL.md` step 8 records `Reason: [Unauthorized Access]`). `GOALS.md` Constraints says Railway runs 18.3; the banner says 18.7. Correcting that sentence is not this plan's work.

- Observation: every statement of operator step O1 parses and runs.
  Evidence: the author built `tools/test-db --suffix lineage` (it printed a URL ending `/docket_test_58e6bbc1_lineage` after `Applied migration 51`), ran the three production files given under Artifacts and Notes against that empty database with `default_transaction_read_only=on` (every query returned, with `(0 rows)` or `COPY 0`, and no `ERROR`), ran the load file (five tables, each `0`), and dropped the database with `tools/test-db --drop --suffix lineage`. This proves the syntax and the column names against migration 51, not the figures.

- Observation: an archived Birmingham clip's stored `item_number` is the position of a chapter marker in the video player, not the agenda's item number.
  Evidence: `src/docket/adapters/granicus.py` `fetch_agenda_items`, the branch for a numeric clip id, builds each item with `item_number=str(i + 1)`, `title=description` (the marker's text) and `description=None`. So "the PDF parses to the stored item numbers" cannot be tested by comparing numbers for those meetings; Milestone 1 compares text instead and says how.

- Observation: the draft fingerprint rules of this plan, applied to the five agenda texts saved under `docs/research/2026-12-19-summary-recheck/sources/`, found 744 case identifiers, 45 mentions of an ordinance or resolution number (2 read as same-matter, 43 as cites-only), 12 `Section N-N-N` mentions (all cites-only, among them "in accordance with Section 3-1-7 of the Birmingham City Code" on unrelated purchasing items), and 1 held-over note.
  Evidence: a throwaway script the author ran and did not commit; the rules it applied are the ones written under Interfaces and Dependencies, and Milestone 2 writes them again as `scripts/spikes/lineage/fingerprints.py`. The counts are an authoring check that the rules fit real text, not a measurement to cite.

- Observation: the short-term rental ordinance appears in three of those saved agendas, and the fourth related item amends a different instrument.
  Evidence: `agenda-2041.txt` (2026-11-24) and `agenda-2045.txt` (2026-12-08) print "An Ordinance to amend Title 12, “Licensing and Regulation”, of the General Code of the city of Birmingham to adopt a new Chapter 23, “Short-Term Rentals”" marked `[First Reading]`; `agenda-2043.txt` (2026-12-01) prints it marked `[Second Reading]` with "(Did Not Receive Unanimous Consent; Held over from 11/24/2026 to 12/01/2026)"; `agenda-2046.txt` (2026-12-15) prints "An Ordinance to amend Ordinance No. 97-183, Article 1, “Schedule of Business Licenses”, as amended, to amend NAICS 531", which names neither Chapter 23 nor any 2026 ordinance number.

- Observation: debt row `D178` does contain "800 MB".
  Evidence: `docs/DEBT.md`, row `D178`, step 7: "if it passes 800 MB both caps are set to 0", about two CivicClerk fetch caps during Mobile's refill. The operator's review said `D178` does not hold the research's "800 MB ceiling"; what the row shows is that the figure is there but is not a general ceiling for the volume. The README of Milestone 1 words it that way.

- Observation: one pull request is open and it is documentation only.
  Evidence: `gh pr list --state open --json number,title,headRefName` printed pull request 215, `docs/item-summaries-spec-after-the-operators-steps`, on 2026-12-21 UTC. The highest decision file on `origin/main` is `0152`; the scoping agent read `D236` as the highest debt id.

- Observation: operator step O1 was run on 2026-12-21 UTC (2026-12-20 Central) by the operator session, once, as written.
  Evidence: `data/lineage/production_counts.txt` begins with `on` (server 18.7, read at 2026-12-21 04:55 UTC) and holds no `ERROR` line. `production_lists.sql` printed `COPY 85` (agenda list), `COPY 10` (minutes list), `COPY 2549` (2024 items), `COPY 50` (D91 sample) and `COPY 2227` (D91 segments). `production_export.sql` printed `COPY 319` (meetings), `COPY 6665` (agenda items), `COPY 991` (votes), `COPY 6184` (vote links) and `COPY 858` (search cards). All 85 listed agendas were requested, not only the sample of 30: `data/lineage/agendas/fetch.log` holds 84 lines of `200 application/pdf` and one `404 text/html`. `data/lineage/minutes-check/fetch.log` holds ten lines of `200`, nine `application/pdf` and one `text/html` (clip 1844, whose file begins `<scri`). Both listings were saved (`view2.html` 1,492,038 bytes, `view6.html` 2,718,595 bytes).
  Date/Author: 2026-12-21 UTC, operator session.

What follows was observed by the Milestone 1 session on 2026-12-21 UTC. The figures themselves are in `docs/research/2026-12-20-item-lineage/results.md`; these entries are what a later session needs to know that the plan did not say.

- Observation: the tree was sound before Milestone 1 edited anything, and O1's files were all there.
  Evidence: `git status --short` printed nothing at `d5121dd`; `./tools/verify`, started at 2026-12-21 05:02 UTC before any edit, ended `verify: all 6 checks passed in 81s.`; the `ls` of Concrete Steps listed all thirteen files; `sha256sum docs/research/2026-12-20-item-lineage/lineage-analysis.md` printed `8680076a7aa55e6aa3e3ef26a61a3d630933990cc62abe5ea4762d63cade164e`; `diff -r data/lineage/sql scripts/spikes/lineage/sql` printed nothing, the committed four files having been cut from this plan's own text.

- Observation: the stored titles of archived clips begin with more marker forms than the three the plan told `m1_measure.py` to remove, and the stop condition's count depends on which are removed.
  Evidence: in the 30 sampled meetings the stored titles begin `CONSENT ITEM N.` (1,059), `CONSENT(ph) ITEM N.` (204), `CONSENT (ph) ITEM N.` (60), `P ITEM N.` (38), `ITEM N.` (23), `(ph) ITEM N.` (16), `P(ph)` or `P (ph) ITEM N.` (18), `ADDENDUM ITEM N.` (8), `ADDENDUM (ph) ITEM N.` (1), `ADDENUM ITEM N.` (1) and `CONSENT(ph) ITEM N .` with a space before the full stop (1), with tabs and runs of spaces between the words. With every form removed, 1,611 of 1,680 counted rows are found and 27 of 30 files are clean; with the plan's three forms, 1,540 and 16 of 30. Neither is below 15, so the second stop condition is not met either way.

- Observation: no sampled agenda PDF failed for want of a text layer or of a marker the parser accepts; the rows not found are the video player's, not the PDF's.
  Evidence: of 69 counted rows not found, 45 are chapter markers that are not agenda items (invocation, pledge, statement of conduct), 19 are items whose marker carries a clerk's note before the item's text ("WITHDRAWN PER P.E.P.", "[AMEND ...]", "CORRECTION: ..."), 4 are addendum items the agenda PDF does not hold, and 1 is a stored marker written `ITEM 13 .`. Of 1,856 marker-like lines in the 30 texts, `_ITEM_MARKER_RE` rejects one (`CONSENT ITEM 28` without a full stop, clip 1994). The three files below 0.9 are clips 1863 (23 of 26), 1895 (29 of 41) and 1945 (18 of 21).

- Observation: some archived clips store an item as its marker and nothing else, which the cut-title count of P1 does not see.
  Evidence: in the export, 79 rows of 2025 and 223 of 2026 have a title that is only a marker such as `CONSENT ITEM 20.`, in 13 meetings; clip 1945 (2026-01-27) has 137 of its 172 rows so, clip 1929 (2025-11-18) 69 of 126. They are why clip 1945's fraction rests on 21 rows and clip 1758's on 1. For Milestone 2 this means an item can hold no text at all, cut or uncut, and only the agenda PDF says what it is.

- Observation: a vote's `raw_text` is a window of about 1,800 characters around the tally, not the vote's own passage, so none of P7's three patterns counts holdover declarations.
  Evidence: vote 12206's `raw_text` opens with the declaration of the vote before it ("*The item was held over to the meeting of June 2, 2026 for a second reading.") and ends inside its own ("therefore needing unanimous c"); vote 12205, which was held over, matches no `over` pattern because its window ends at the same words; vote 12207 matches `both` and is an unrelated ordinance that passed. The export holds seven `over` matches, not the ten the plan asked the session to read, so all seven were read. Milestone 2's `enacted_number` method reads `raw_text` "cut at the tally" and takes the last match, which is the right half of the window; the holdover wording lies after the tally and is the half that is cut off.

- Observation: the one HTML set of minutes in the sample is classed `other` by the plan's rule, and has no stored votes.
  Evidence: `data/lineage/minutes-check/minutes-1844.bin` (clip 1844, 2025-03-25, served `text/html`) begins `<script async src="https://www.googletagmanager.com/gtag/js` and has neither `<html` nor `<!doctype` in its first 200 bytes; it holds the minutes as text with roll-call votes. `m1_measure` prints `9 PDF, 0 HTML, 1 other`. The export holds 0 votes for meeting 65, whose minutes were adopted 2025-07-08.

- Observation: the appendix is marked by a line of its own, and P6's heading count cannot stand in for it.
  Evidence: the five minutes texts under `docs/research/2026-12-19-summary-recheck/sources/` each hold one line `Appendix to the Minutes of <date>`, followed in four by 31 to 93 standalone heading lines and in `minutes-2008.txt` by nothing; the nine minutes PDFs fetched by O1 (2024-09-10 to 2026-02-17) hold 22 to 128 standalone headings and no such line. How many of production's 44 stored texts hold the line was not measured: P6 counted headings and `minutes_texts` was not exported.

- Observation: three of the 50 card identifiers read for `D91` are in neither the agenda nor the transcript, and all three are chapter-marker positions.
  Evidence: `d91-identifiers.jsonl`: `Item 1` on item 101 (INVOCATION) and `Item 3` on item 103 (ROLL CALL), both clip 1973, and `Item 3` on item 59096 (the public hearing chapter of the budget hearing, clip 1986). Each equals the stored `item_number`. No resolution, ordinance or case number was found in neither. `m1_measure` printed `d91: 50 identifiers read: 7 agenda, 0 transcript, 40 both, 3 neither`.

- Observation: the `view_id=6` listing is the same archive as `view_id=2`.
  Evidence: `m1_measure` printed `listing: view 2 lists 1047 clips, view 6 lists 1047; in view 6 only: none; in view 2 only: none`; the view 6 page is titled "iframe View".

- Observation: two facts in Context and Orientation read differently in the stored rows, for Milestone 2's benchmarks.
  Evidence: P10 in `docs/research/2026-12-20-item-lineage/production/counts.txt`. Items 63109 and 63166 are stored at the council meetings of 2026-11-03 and 2026-11-10 (the dates the plan gives, 2026-12-08 and 2026-12-15, are not their meeting dates). Meeting 2613, which holds the copy 62832, is `event-2713`, typed `committee`, dated 2026-10-26, thirteen days after the meeting it copies; the linking rules link only council meetings, so that copy is left out by its type before the `duplicate_copy` rule sees it, and it also holds 62881, a copy of 62830.

- Observation: Milestone 1's acceptance was run at commit `762bf83`, which holds all of the milestone's files; the commit after it changes this plan only.
  Evidence: `./tools/verify` ended `verify: all 6 checks passed in 82s.` with exit 0; `sha256sum docs/research/2026-12-20-item-lineage/lineage-analysis.md` printed the hash beginning `8680076a7aa55e6a`; `m1_measure` printed the four lines under Artifacts and Notes, and each number on them is in `results.md` (30, 30, 30, 27; 10, 9, 0, 1; 1047 and 1047; 50, 7, 0, 40, 3); `results.md` has the eight numbered headings, each naming its statement (P1 to P9) or fetch log, with P5 and P10 under a ninth; `d91-identifiers.jsonl` has 50 lines, 40 `both`, 7 `agenda`, 3 `neither`, and no verdict but `neither` lacks a quote; `git status --porcelain` printed nothing; `git diff --name-only origin/main...HEAD` printed no path under `src/` and none containing `templates/`. No acceptance clause is carved out. Two things were done otherwise than the plan's prose said and are in the Decision Log or above: the marker forms removed before comparing (both counts reported), and seven holdover passages read where the plan said ten, because the export holds seven. Two figures are reported as not measured, with the reason, which the acceptance allows: minutes with the appendix by year, and the count of holdover declarations.

What follows was observed by the Milestone 2 session on 2026-12-21 UTC. The counts are those of `docs/research/2026-12-20-item-lineage/prototype-report.txt`; the verdicts are in `grades/`.

- Observation: the last item of an agenda ingested from the PDF is stored with the agenda's closing note after its own text, and the note lists weed-lot cases of an earlier batch.
  Evidence: 15 council items of 2026-05-26 to 2026-12-08 hold "OLD AND NEW BUSINESS PRESENTATIONS REQUEST FROM THE PUBLIC ADJOURNMENT NOTE: The following matters were withdrawn: Those properties declared by Resolution No. ..., to be noxious and dangerous, whereon said weeds have been abated: EEN..." in `description`. Item 63220, "A Resolution approving the advanced expense accounts for city employees.", carried 46 EEN cases that way and sat in the largest tier 1 matter (9 items) with weed-lot batches; item 61883, the Huffman Road hearing resolution of benchmark 3, carried 70. Before the note was cut the prototype read 7,979 case identifiers and proposed 90 `case_id` links, 25 of them touching one of the 15 items; after, 7,165 and 77, and the largest tier 1 matter has 6 items. This is a relative of GitHub issue 216 that does hold fingerprints, which the plan said a stored heading would not.

- Observation: a vote's stored `resolution_number` is sometimes the number its passage cites and not the vote's own.
  Evidence: vote 1378 (2025-11-04) prints "RESOLUTION NO. 1970-25 BE IT RESOLVED ... that Resolution No. 970-25, adopted by the Council on June 17, 2025 ... be and hereby is amended" and its `resolution_number` is `970-25`. Two of the six `enacted_number` links rest on it and were graded `different`. Before the year rule of the Decision Log, eight more links rested on votes whose column held `97-183` or `15-133`, the instrument being amended.

- Observation: the held-over note, the plan's third tier 1 pointer, is read from 3 items in two years, because archived clips store titles cut at about 255 characters and the note is printed at the end of an item.
  Evidence: `report` prints `held_over 3`; all three made a link (`held_over_code_section 3`, `held_over_same_text 0`, ambiguous 0, unresolved 0). Item 1624's agenda PDF prints "(Deferred from 10/21/2025 to 11/11/2025) (Held Over from 11/11/2025 to 11/18/2025)" and its stored title ends before them.

- Observation: of 140 instrument mentions with a same-matter verb, 6 became links; 90 name a 2025 or 2026 number and resolve to no item.
  Evidence: `report`: `enacted_number 6`, `enacted_number_unresolved_in_window 90`, `enacted_number_outside_window 44`. The last council meeting with minutes votes in the export is 2026-09-29 (83 of 121 council meetings have any).

- Observation: benchmark 1's sibling chain has a third member the plan did not name, and benchmark 4's 2026-12-08 agenda holds a companion resolution.
  Evidence: item 58989 (2026-05-26) is the Section 8 ordinance between 58894 and 59025; item 70121 (2026-12-08, item 52) is "A Resolution of intent and desire to hold a public hearing to consider an amendment to the City’s Zoning Ordinance to provide zoning regulations for Short-Term Rentals", a different instrument from the Chapter 23 ordinance (70120, item 51). `grades/benchmarks.md` has the text read.

- Observation: the search cards propose few links: 89 of 858 cards have a `refers_to` sentence, 74 of those on council items name no date the rule reads, and 6 became links, 2 of them wrong.
  Evidence: `report`: `card_refers_to 6`, `refers_to_no_date 74`, `refers_to_no_candidate 8`; `grades/tier3.jsonl`. One wrong link matched the card variant `CAB` inside a word of a weed-lot list; the other matched a public speaker's name at two unrelated zoning hearings.

- Observation: an item can be stored with the whole of the next item after it, when the next item's marker is written in a form the agenda parser does not take.
  Evidence: item 60597 (2026-06-30) is "A Resolution approving the advanced expense accounts of city employees. ... (Recommended by the Director of Finance)** CONSENT ITEM 52 . A Resolution finding that the following four hundred four (404) properties ..."; the marker has a space before the full stop, the form Milestone 1 found `_ITEM_MARKER_RE` rejects. The expense-accounts item therefore carries 385 EEN cases and is linked by `case_id` to the abatement resolution 60980 (301 shared): a link between the right batch and the wrong row. The pair is not in the tier 1 sample; six pairs of `grades/unlinked.jsonl` meet item 60597 and their notes say so.

- Observation: of the 60 tier 1 pairs graded, 45 are the same matter, 2 are wrong, and 13 are `partial`; both wrong links are `enacted_number` links made only by the resolver this session added.
  Evidence: `check_grades` printed `grades: tier1 60 graded: 45 same_matter, 0 related, 2 different, 13 partial, 0 unreadable; quotes 120 of 120 found`. By method: `case_id` 51 (38 same matter, 13 partial, 0 wrong), `enacted_number` 6 (4 same matter, 2 different), `held_over_code_section` 3 (3 same matter). The two wrong pairs, (1173, 1673) and (404, 1673), rest on vote 1378. Of the six `enacted_number` links one was found by the plan's own rule (652, 61040) and is right. The 13 `partial` are 10 `subset` (a declaration and the abatement resolution of its own batch) and 3 `overlap` (two batches sharing one property).

- Observation: single shared properties chain separate weed-lot batches into one matter.
  Evidence: tier 1 matter 6 holds 61608 and 62782 (the batch declared 2026-09-08 and its abatement), 63166 (declared 2026-11-10) and 66528 (declared 2026-12-01); 66528 shares case EEN2026-04536 with the first two and EEN2026-05805 with 63166. Of the 16 `case_id` links on EEN cases, 3 share exactly one case. Benchmark 5's two items stay apart.

- Observation: the prototype misses about one same-subject pair in five, and the misses are of two kinds.
  Evidence: `grades: unlinked 60 graded: 12 same_matter (missed), 0 related, 48 different, 0 partial, 0 unreadable; quotes 120 of 120 found`, drawn from 123 candidate pairs. Six misses are an item that amends or rescinds a numbered resolution whose enacting item is in the export and whose number resolved to no vote (R:873-26, R:2193-26, R:1861-26, R:1536-26, R:1299-26, R:987-26); six are the same item printed again weeks later with no pointer the four fingerprints read (one is marked WITHDRAWN at its first appearance, five are the grader's inference). 27 of the 48 `different` pairs are two weed-lot lists that share street or subdivision names.

- Observation: the largest tier 1 matter is one rezoning case stored as six rows at three meetings, and two of the six rows are second rows of one agenda item.
  Evidence: `link matter 1` lists 360, 361, 58820, 58821, 58829, 59099, all `ZAC2026-00002`; 360 and 361 are both `P ITEM 96.` of 2026-03-31, and 58820 and 58821 both `P(ph) ITEM 1.` of 2026-05-05 (the second marked WITHDRAWN). `grades/largest-matter.jsonl` has the six readings, all `same_matter`. No matter has more than ten items.

- Observation: the nine worked examples do not pin the citing-phrase clause of the role rule.
  Evidence: a scratch script compiled `fingerprints.py` eight times with one rule taken out each time and ran the nine examples: seven removals failed at least one example; removing "a citing phrase after the last verb makes the role `cites`" failed none (example 2, "declared by", has no verb at all). In the export the clause changes the role of 3 mentions (items 46, 2691, 3591). No tenth example was added, because the acceptance is `selfcheck: 9 of 9 ok`.

- Observation: `link.py`'s grader's aid can show the wrong passage of an agenda PDF.
  Evidence: `agenda_passage` looks for the first 60, 40 or 25 characters of the stored title in the PDF's text, and many items open with the same words ("A Resolution setting a public hearing ..."); for item 1155 it printed the passage of another hearing-setting item. No grade quotes a passage found that way without the session having read it: the one `file:` quote (item 254, `sources/agenda-1971.txt`) was located by its item number.

- Observation: Milestone 2's acceptance was run at commit `04db194`, which holds all of the milestone's files; the commit after it changes this plan only.
  Evidence: `./tools/verify` exited 0 and ended `verify: all 6 checks passed in 80s.` (a run just before it, whose exit status was not captured apart from its pipe, ended `verify: all 6 checks passed in 82s.`). The five "Re-running the prototype" commands ran without error from a rebuilt database: `load.sql` exited 0, `selfcheck` printed `selfcheck: 9 of 9 ok`, `link run` printed `run: 7759 fingerprints, 98 links, 2 related, 506 not linked, 51 copies`, and `link report`'s output was identical to the saved `prototype-report.txt` (`diff` printed nothing). `link benchmarks` printed 15 outcome lines, five chains in each of three groupings. `check_grades` exited 0 with the five lines under Artifacts and Notes, every quote found (276 of 276). `grades/largest-matter.jsonl` has 6 lines, one per member of the largest tier 1 matter. `git status --porcelain` printed nothing; `git diff --name-only origin/main...HEAD` printed 56 paths, none beginning `src/` and none containing `templates/`. No acceptance clause is carved out. Read against the acceptance, for a later reader: tiers 2 and 3 are accepted under the clause for a tier that proposed fewer than 50 links (6 each, all graded, the first line of each file saying so); `report` prints the plan's lines and five more (the closing-note count, two lines of cases not linked beyond the plan's list, the tier 1 matter sizes, and the links by resolver); the benchmark texts were read after the prototype's first run and not before it; and no pair was graded `unreadable`, so none of the ten spare pairs of a draw was needed.

- Observation: operator step O2 was taken on 2026-12-21 (Central) and `docs/research/2026-12-20-item-lineage/grades/spot-check.md` is committed.
  Evidence: the file gives the pairs read in each grades file, a verdict for each of tier 1's 13 `partial` pairs (10 same matter, 3 different), one corrected note (items 60894 and 60972), the confirmed grading rule with its refinement for weed-lot lists, and the operator's direction that the stop condition is met and no linking rule is frozen.
  Date/Author: 2026-12-21 UTC, operator session.

What follows was observed by the Milestone 3 session on 2026-12-21 UTC. The write-up is `docs/research/2026-12-20-item-lineage/results.md`, sections 9 to 14 and "Stop condition met".

- Observation: the tree was sound before Milestone 3 edited anything, and the opening run of `./tools/verify` was made, not read from the plan.
  Evidence: at `dc1dc2b`, `git status --short` printed nothing and `git diff --stat 04db194 HEAD -- . ':(exclude)plans'` printed one file, `grades/spot-check.md` (43 insertions), so the tree was not the one Milestone 2's closing run measured. `./tools/verify`, started at 2026-12-21 19:57 UTC before any edit, exited 0 and ended `verify: all 6 checks passed in 82s.`

- Observation: the four opening commands of Milestone 3 all ran, and the network was not refused.
  Evidence: `ls docs/research/2026-12-20-item-lineage/grades/spot-check.md` printed the path; `git fetch origin` exited 0 (`origin/main` at `0b44234`); `ls docs/decisions | tail -3` printed `0151-...`, `0152-...` and `DECISION_FORMAT.md`, the same as `git ls-tree origin/main docs/decisions/`; `gh pr list --state open --json number,title,headRefName` exited 0 and printed pull request 215, `docs/item-summaries-spec-after-the-operators-steps`, and `gh pr diff 215 --name-only` printed one path, `docs/specs/item-summaries.md`.

- Observation: the highest row in the debt register is not the highest id spent.
  Evidence: the last rows of `docs/DEBT.md`, here and on `origin/main`, are `D232` and `D234`; `D235` is named in `plans/completed/item-counts-come-from-the-text.md` and `plans/completed/item-retries-name-the-fault.md`, and `D236` in this plan and in the branch name of merged pull request 214 (`docs/d236-operator-steps-taken`). Closed rows are deleted and numbers never reused, so both are spent. A search of every Markdown file of the worktree for `D237` to `D249` printed nothing, and pull request 215 touches no debt row.

- Observation: the plan's stop condition speaks of tier 1's 50 graded links and the tier 1 file holds 60.
  Evidence: `check_grades` printed `grades: tier1 60 graded`. The draw took 60 so that pairs graded `unreadable` could be replaced, and none was. By the operator's verdicts 5 of the 60 are wrong; by the grader's own, 2 wrong and 13 `partial`. Either is more than 1 in 50, and so is 3 of the 55 that remain when the five graded links only the stored-column resolver made are set aside (the evidence field of each `enacted_number` line of `grades/tier1.jsonl` names its resolver: five `["stored_column"]`, one both).

- Observation: all six tier 2 links are pairs of two benchmark chains.
  Evidence: the six lines of `grades/tier2.jsonl` carry `CODE:8-3-10` (items 58893, 58990, 59026), `CODE:8-3-8` (58894, 58989, 59025) and `CODE:12-23` (63224, 66470, 70120). So "6 of 6 right" measures the rule on the chains it was adjusted on and on nothing else.

## Decision Log

- Decision: the production reads, the export and every request to the city's site are one operator step, O1, taken before Milestone 1, and Milestone 1 opens by checking that O1's files exist. A milestone session makes no request to production or to the city.
  Rationale: the operator's instruction is that a session reads production by the procedure of `docs/specs/operations.md` and that, where a session cannot, the plan writes the queries out for the operator. Earlier factory sessions were refused both a read-only `psql` to Railway and any use of the network, and `cycle-run` tells each session that nothing outside the repository is available. A Progress entry may not be reworded and is ticked only when what it says is done, so an entry that depends on a command the session may be refused would halt the run. Writing the statements out in full here lets the operator's session run them once, and each milestone then works only on files. If O1 has not been taken when Milestone 1 starts, the session records that under Surprises, commits, and exits without ticking, which halts the run by design.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: O1 fetches the agenda PDF of every archived 2025 and 2026 council meeting that holds a cut title with no description, as well as the sample of 30 the outline names.
  Rationale: grading is done by reading the city's own text for each pair, and the stored text of most of the export window is cut at 254 to 256 characters with no description (the figure is Milestone 1's to measure). Without the PDF a grader cannot read what a cut item says. It is one request per meeting, at least two seconds apart, each file fetched once and kept. The outline asked for 30; this is more requests than that, so the operator may fetch only the rows marked `in_sample` in the list, and then a pair that cannot be read is graded `unreadable`.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: a matter is a connected group of items joined only by tier 1 links whose method says same matter. A link that only cites is stored as `related` and never joins a group. Tier 2 and tier 3 links are proposed and graded but are reported as groups separately (tier 1 alone; tiers 1 and 2; tiers 1 to 3).
  Rationale: the research builds matters as the connected components of every edge, so an item that merely cites a resolution is merged into it (fault (a) of the operator's review). The operator decided that a recall, rescission, amendment or repeal is the same matter as the ordinance it changes and that an item which only cites another is related. Reporting the three groupings separately shows what each tier would add or merge before any rule is frozen.
  Date/Author: 2026-12-21 UTC, plan author, from the operator's decisions.

- Decision: two items that both change the same numbered instrument are not linked to each other. Each is linked only to the item that was enacted under that number, and only when that item is in the export.
  Rationale: "An Ordinance to amend Ordinance No. 97-183" (the business licence schedule) and amendments of Ordinance No. 15-133 (the zoning ordinance) recur on unrelated items. Linking co-citers would build one matter out of every licence or zoning amendment. Both instruments were enacted long before 2025, so the prototype cannot show that merge; it counts, for every number cited with a same-matter verb by three or more items, how many items cite it, so Milestone 3 can decide what a later plan does when the enacting item is present.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: no link carries a number for confidence. Each proposed link carries a tier (1, 2 or 3) and a method name, with the evidence that produced it.
  Rationale: the operator's decision. The research's confidence bands and thresholds were never measured (fault (b)).
  Date/Author: 2026-12-21 UTC, plan author, from the operator's decisions.

- Decision: the held-over pointer chooses among the items of the earlier meeting by a shared amended code section first, and otherwise by identical text, named as a separate method, `held_over_same_text`. Where more than one earlier item qualifies, or none, no link is made and the case is counted.
  Rationale: "Held Over from 5/26/2026 to 6/2/2026" names a date, not an item, and the research's own example has two sibling ordinances carrying the same note. The research chooses by token overlap of titles, which is title-similarity matching and is out of scope. Identity of the first 150 normalised characters, after bracketed and parenthetical notes are removed, is an exact comparison and not a score, but it sits close to the excluded thing, so it has its own method name and its own graded count, and Milestone 3 can drop it without touching the other methods.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: when grading, two items that share a case identifier are the same matter (the same case at a later stage), and an item that reaches another only through "as declared by Resolution No." or a like phrase is related. A pair of weed-lot batch items that share some but not all of their EEN cases is graded `partial`, counted apart from right and wrong.
  Rationale: the operator's rule about citing verbs and the outline's tier 1 (exact case ID, EEN included) meet on weed lots, where a lien resolution both shares EEN cases with the declaration and cites it with "declared by". A rezoning's hearing-setting resolution and its hearing share one ZAC case and are one matter in the journey already published at `content/how-it-works/birmingham/journeys/2-rezoning-huffman-road.yaml`, so a shared case is treated the same way for every kind. The operator confirms or overturns this at O2, before anything is frozen; it is the one grading rule not already decided by the operator.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: once a tier's sample has been drawn for grading, a change to any rule of that tier means a fresh draw with a new salt and a fresh grading of that tier. Rules may be adjusted freely before the draw, on the benchmark chains and on pairs outside the sample.
  Rationale: a rule tuned on the pairs it is graded on reports a precision it will not have on new meetings.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: an agenda PDF "parses cleanly" when it has a text layer, the parser returns items, and at least 90 percent of the meeting's stored rows are found in the parsed items; the fraction for every sampled PDF is recorded, not only the verdict.
  Rationale: the outline's test, "parse to the same item numbers as the stored rows", cannot be applied to an archived clip, whose stored numbers are positions in the video player. The 90 percent line is the author's and is unmeasured, so `results.md` carries the 30 fractions and the reason each row below the line fell short, and the stop condition can be re-read against them.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: the plan keeps the outline's three milestones, with the seam for a split of Milestone 2 stated in advance.
  Rationale: the operator approved three milestones, one session each. Milestone 2 writes the prototype and grades more than 200 pairs, which may not fit one session. `plans/PLANS.md` lets a session split an entry in place; the plan names where (after the prototype, the benchmarks and the largest matter; before the sampled grading), so a session that runs short does not choose its own seam.
  Date/Author: 2026-12-21 UTC, plan author.

- Decision: `m1_measure.py` removes every leading marker form the sampled rows carry, not only the plan's three, and reports the count under the plan's three beside it.
  Rationale: under the three forms a row stored as `P ITEM 14. An Ordinance ...` keeps `pitem14` at the head of its normalised title and cannot be found in any parsed item, whatever the PDF holds, so the fraction would measure the comparison and not the PDF. The parser itself searches for `ITEM N.` anywhere and so reads past those prefixes. Reporting only the wider rule would hide that the plan's own wording gives 16 of 30, one above the stop line; `results.md` and the report file carry both. The pattern is `_ANY_MARKER_RE` in `scripts/spikes/lineage/m1_measure.py`, and Milestone 2 should use it wherever it strips a stored title.
  Date/Author: 2026-12-21 UTC, Milestone 1 session.

- Decision: `m1_measure.py` reads the session's verdicts from `docs/research/2026-12-20-item-lineage/d91-identifiers.jsonl` for its fourth line, imports `parse_agenda`, and writes `data/lineage/agenda_sample_notfound.tsv` beside the report file.
  Rationale: the plan says the script "reads only files under `data/lineage/`" and also that it prints the D91 reading, which is the session's judgement and is committed under `docs/research/`. Reading the committed file keeps the printed line and the evidence the same thing. The second file lists each counted row not found, which the plan requires the session to read for every file that is not clean.
  Date/Author: 2026-12-21 UTC, Milestone 1 session.

- Decision: for the D91 reading, "the agenda text" is the item's stored title and description, the agenda PDF's extracted text where it is on disk, and, for a row ingested from the PDF whose agenda was not fetched, the stored `item_number` column. Each line of `d91-identifiers.jsonl` names which (`agenda_source`), and transcript quotes cite `segment:<transcript_id>:<seq>` of `data/lineage/d91_segments.csv`.
  Rationale: 36 of the 50 sampled identifiers are agenda numbers ("Item 9"). A row ingested from the PDF stores the number in `item_number` and not in its title, and O1 fetched only agendas of meetings with a cut title, so for 16 of them the column is the only trace of the agenda's marker on disk. Counting the column would be circular if a verdict rested on it alone; none does (all 16 are also said aloud). The alternative, calling them `transcript`, would say the agenda does not number its items. For an archived clip the column is the chapter position and was not accepted as agenda text, which is what the three `neither` verdicts are.
  Date/Author: 2026-12-21 UTC, Milestone 1 session.

- Decision: the minutes file of clip 1844 is reported in `results.md` as HTML, while the script keeps the plan's rule and prints it as `other`.
  Rationale: the rule (the first 200 bytes hold `<html` or `<!doctype`) is the plan's and the file fails it only because the page opens with a script tag; changing the rule after seeing the file would be tuning it on the sample. Both the printed line and the reading are recorded.
  Date/Author: 2026-12-21 UTC, Milestone 1 session.

- Decision: the appendix marker was read in three of the five minutes texts the earlier research saved, and counted in those five and in the nine fetched PDFs; no by-year figure for production is given.
  Rationale: the plan allowed "stored or saved texts"; the stored ones were not exported and a milestone session makes no request to production. A by-year count under the marker needs one more read-only statement against `minutes_texts`, which is the operator's to run if Milestone 3 finds it needs the figure.
  Date/Author: 2026-12-21 UTC, Milestone 1 session.

- Decision: the Milestone 2 session did not make the opening run of `./tools/verify` and read it from the plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit a passing run was made on and nothing but the plan differs. The plan names `762bf83` (Milestone 1's closing run, `verify: all 6 checks passed in 82s.`). At HEAD `04e4a9e`, before any edit, `git status --short` printed nothing and `git diff --stat 762bf83 HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: `link.py` resolves an enacted number by two resolvers and records which in each link's evidence: `raw_text_rule`, the plan's (the last match of `_VOTE_RES_RE` before the first tally marker of `raw_text`), and `stored_column`, the vote's own `resolution_number` with its kind taken from the word before that number in `raw_text`. Made before any sample was drawn.
  Rationale: the plan's rule finds a number in 135 of the export's 722 minutes votes and the stored column holds one for 384; the two agree on 108 and differ on 27 (observed with a scratch script). `raw_text` is a window that often opens inside the vote before, so the first tally marker is the earlier vote's and the cut removes this vote's own heading: vote 12236 prints `ORDINANCE NO. 26-50` after the earlier vote's "upon the roll being called". Under the plan's rule alone the Kelvyn Felder benchmark is not joined at tier 1 (2 enacted-number links in all); with the column it is. `report` prints the links by resolver so Milestone 3 can read either.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: an item counts as enacted under a number only when its meeting's year is the year the number carries (an ordinance is written year-serial, `26-50`; a resolution serial-year, `1362-26`). A vote that fails this is counted `enacted_number_year_mismatch` and makes no link. Made before any sample was drawn.
  Rationale: with the stored column and no such rule the prototype proposed 14 enacted-number links, and 8 of them joined an item to a 2026 item whose vote passage only names the old instrument it amends (`O:97-183`, the licence schedule; `O:15-133`, the zoning ordinance), which is the merge the Decision Log's entry on co-citers was written to prevent. The rule removed those 8 links and 11 `related` rows (19 mismatches) and left 6 links and 2 `related` rows. It is a fact about the number, not a tuning on graded pairs: no pair had been drawn or graded.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: an item's text ends where the agenda's closing note begins ("NOTE: The following matters were withdrawn"); `link.py` cuts it before any fingerprint is read and `report` prints how many items were cut. Made before any sample was drawn.
  Rationale: the note is the agenda's, not the item's, and it lists weed-lot cases, so the last item of 15 agendas shared cases with batches it has nothing to do with (Surprises has the counts before and after). The plan said the prototype need not correct a stored trailing heading because a heading holds no fingerprint; this trailing text does. Leaving it in would have graded the stored record's fault as the case rule's. The counts before the cut are kept in Surprises so Milestone 3 can say what "fix the record" must trim.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: the benchmark texts were read after the prototype's first run, not before it, and `grades/benchmarks.md` says so.
  Rationale: the session ran `link benchmarks` with the plan's own groupings as the expectation before reading the items. On reading, chain 1's sibling gained item 58989 and chain 4's companion resolution 70121 was set apart; `BENCHMARKS` in `link.py` was corrected to the grouping read. No linking rule was changed for a benchmark's outcome; the three rule changes made before the draw each have their own entry and reason here.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: every `partial` verdict's note opens with `subset:` or `overlap:`, and a missed pair's note with `missed, enacted number unresolved:` or `missed, re-presented:`.
  Rationale: the plan's `partial` covers two things the grading found to be different: a declaration and the abatement resolution for the properties still on its list (every case of the later item is in the earlier one), and two separate batches that share one property declared twice. Milestone 3 and the operator's spot-check need to count them apart without re-reading the pairs. The verdict itself stays the plan's.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: an unlinked pair whose two texts are the same item word for word, or the same agreement with one figure changed, weeks apart, was graded `same_matter` with "Inferred by the grader: neither text refers to the other." in its note (pairs 7, 24, 31, 34 and 35 of `grades/unlinked.jsonl`, counting from 0).
  Rationale: the grade's definition is "one piece of business at two stops", and a consent resolution printed twice a week apart is that on its face; but the city's text does not say so, and the plan's evidence rule is the city's own text. Marking the inference lets the operator overturn those five at O2 without touching the seven misses that rest on a printed number or a WITHDRAWN mark.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: `link.py` has a sixth subcommand, `show <ids>`, and `sample` takes `--salt` and `--only <file>`; `check_grades.py` also tallies `largest-matter.jsonl` and reads `item:`, `vote:` and `card:` sources from `data/lineage/export/`, not from the database.
  Rationale: `show` prints an item's stored text beside the agenda PDF's passage, which is what a grader reads; it changes no table. `--only` lets one tier be redrawn as the Decision Log's redraw rule requires. Reading the export's CSV files lets the tally run without the throwaway database, so `check_grades` works after `tools/test-db --drop --suffix lineage`; it does need `data/lineage/export/`, which is untracked, so after that directory is deleted only `file:` quotes can be checked.
  Date/Author: 2026-12-21 UTC, Milestone 2 session.

- Decision: Milestone 3 writes "Stop condition met" and, inside it, a go for "fix the record" and a no-go for "link and show", where the plan's Plan of Work says that under a stop "both later plans wait on a rethink".
  Rationale: the operator's spot-check, which the plan tells Milestone 3 to count, gives the direction in its last section: strict stop, no linking rule frozen, "the per-method results are still written up, the go or no-go for 'fix the record' is still given on its own evidence, and linking is tested again after that work lands." The operator's later word on the operator's own stop condition governs the plan's earlier sentence. The acceptance is unchanged by it: it asks for a section "Stop condition met" naming the condition, which is written, and for no decision record, and none is written. What the session did not do is freeze any linking rule or call any method fit to link without review; the list of methods under "What is not frozen" reports grades only.
  Date/Author: 2026-12-21 UTC, Milestone 3 session.

- Decision: the graded counts in `results.md` are given twice where the two differ, the grader's as `check_grades` prints them and the operator's from `grades/spot-check.md`, and the grades files are not edited.
  Rationale: the plan says a disagreement is not corrected silently and that Milestone 3 counts the operator's verdict and says so. Rewriting the 13 `partial` lines of `grades/tier1.jsonl` would make `check_grades` print the operator's count and lose the grader's; leaving the file and stating both keeps the tally reproducible and the correction visible. The stop condition is applied to the operator's count.
  Date/Author: 2026-12-21 UTC, Milestone 3 session.

- Decision: whether "fix the record" must include a reader of HTML minutes, and a reader of the minutes' appendix, is answered "not shown", and correcting which number a vote is stored under is answered yes.
  Rationale: the plan asks for each to be tied to the figure that supports it. One HTML file in ten, with at most 4 of 77 meetings of that range lacking stored minutes votes, supports a count and not a reader. The appendix count by year was never taken (Milestone 1's Decision Log). The stored `resolution_number` is behind both wrong `enacted_number` links and six of twelve misses, and the spot-check found the cause in `src/docket/analysis/minutes_parser.py`. Saying yes to all three would have gone past the measurements.
  Date/Author: 2026-12-21 UTC, Milestone 3 session.

## Outcomes & Retrospective

As authored on 2026-12-21 UTC, nothing has been executed and there is no outcome to report. The closing milestone writes here what was measured and decided, compared against the Purpose above; the retrospective itself and the move of this file to `plans/completed/` belong to the retro stage that follows the last milestone, not to a milestone.

Milestone 1, 2026-12-21 UTC. The research is saved and the production figures are written, each beside its statement, in `docs/research/2026-12-20-item-lineage/results.md`. Against the Purpose: the eight measurements exist; two of them are partly unmeasured and say so (the count of minutes with the appendix by year, and the count of holdover declarations, which the stored `raw_text` cannot give). The second stop condition is not met: 27 of 30 sampled agenda PDFs parse cleanly (16 of 30 under the plan's narrower marker rule). What the figures say for the later milestones, without deciding anything: the agenda PDF holds the uncut text for every sampled meeting; the gaps are addendum items and the notes a clerk types into the player's markers; one of ten sampled minutes is HTML and has no stored votes; `D91`'s trigger fired on three agenda numbers that are chapter positions, and on no enacted or case number.

Milestone 2, 2026-12-21 UTC. The prototype exists under `scripts/spikes/lineage/` and its counts and grades are in the research directory. Against the Purpose: the linker proposes 98 links over 6,607 council items of 121 meetings, 86 at tier 1, 6 at tier 2 and 6 at tier 3. Graded by hand: tier 1, 45 of 60 the same matter, 2 wrong, 13 `partial`; tier 2, 6 of 6 the same matter; tier 3, 4 of 6, 2 wrong; 12 of 60 unlinked same-subject pairs are the same matter and were missed. No benchmark chain merged siblings in any grouping; tier 1 alone misses the first appearance in chains 1 and 4, which tier 2 joins. What the figures say for Milestone 3, without deciding anything: the two wrong tier 1 links both come from reading a vote's stored `resolution_number`, a resolver this session added, and under the plan's own resolver the tier 1 sample holds no wrong link and benchmark 2 is not joined at tier 1, so the first stop condition turns on which resolver is counted; the case identifier is right every time it is a zoning, subdivision or vehicle case and needs a rule for weed-lot lists (subset against overlap); the held-over note and the enacted number, the two pointers the city itself writes, reach 3 and 6 links because titles are cut and minutes are late or unread (90 in-window numbers resolve to nothing); and three faults of the stored record (the closing note on the last item, an item swallowed by its neighbour, second rows of one item) each made or would have made a link that is about the record and not the matter. The operator's spot-check, O2, is next and is not a session's step.

## Context and Orientation

The repository is docket.pub, which ingests the public meeting records of Alabama cities and publishes them with every fact linked to the city's document. Birmingham's meetings come from the city's Granicus archive at `https://bhamal.granicus.com`. The tables this plan reads are `meetings` (one row per meeting; `external_id` is a number, the Granicus clip id, for a recorded meeting, and `event-<id>` for a meeting ingested before its recording existed), `agenda_items` (one row per item, with `title`, `description`, `item_number`), `votes` (one row per vote; `source` is `minutes_text` for a vote read from the official minutes and `video_ocr` for one read from the video; `raw_text` is the passage of the minutes; `resolution_number` is the ordinance or resolution number that passage printed), `vote_agenda_items` (which item a vote belongs to; `is_active` marks the link in force), and `agenda_item_search_cards` (one JSON `card` per item discussed aloud, written by a language model from the transcript; its fields `identifiers`, `names` and `refers_to` are described in `docs/specs/search.md`, and `refers_to` is one sentence saying that speakers tied the item to an earlier or later action).

Where the goal came from. The operator commissioned outside research on tracking Birmingham legislation end to end. It is at `/home/thinkdarrell/.claude/plans/a7b302db-9b78-412f-ab87-12491e4ac1fc-drafts/lineage-analysis.md` on the development machine (71,809 bytes, images already stripped, SHA-256 `8680076a7aa55e6aa3e3ef26a61a3d630933990cc62abe5ea4762d63cade164e`), outside the repository, and Milestone 1 saves it. It is unverified input, not fact. The operator's review of 2026-12-20 confirmed four of its claims about the code, and the author re-read each: an archived clip's items come from the video player's chapter markers and the agenda PDF is not read, though `agenda_url` is stored for it (`src/docket/adapters/granicus.py`, `fetch_agenda_items` and `_parse_archive_row`); the agenda parser's item marker accepts only an optional `CONSENT` or `CONSENT(<letters>)` before `ITEM N.` (`_ITEM_MARKER_RE`, `src/docket/analysis/agenda_parser.py` line 32); the adapter reads minutes only as PDF (`fetch_votes` calls `_download_minutes_pdf`, and no branch reads HTML). The fourth, that vote results are `passed`, `failed` or `tabled` only, does not agree with `docs/specs/votes.md`, which says `result` is `passed`, `failed` or `unknown`, so statement P5 of O1 counts what production holds. The review also found five faults the spike must test or avoid: (a) the research builds matters as connected components of every edge, so a citing item is merged into what it cites; (b) its confidence bands and thresholds are unmeasured; (c) no step builds the reader of enacted numbers that its strongest tier depends on, and the minutes that print those numbers arrive about ten weeks after a meeting; (d) it cites `D178` for an "800 MB ceiling", which `D178` holds only as the point at which two fetch caps are switched off during one refill; (e) its production counts and its third-party and legal citations were not checked.

What the operator decided. A recall, rescission, amendment or repeal is the same matter as the ordinance it changes. An item that only cites another ("as declared by", "as defined in", "pursuant to") is related and never builds a matter. No numeric confidence: a link carries a tier and a method name only. Fingerprints, meaning the identifiers read from an item's text that links are built from, are limited to four: a case ID (the city's ZAC, SUB, EEN and NOP numbers, for zoning, subdivision, weed-lot and inoperable-vehicle cases), an enacted number with its verb (an ordinance or resolution number together with the word that says what the item does to it), a code section, and a held-over date. Committee links, PEP documents (the city's planning and permits records), parcels, contracts and matching by title similarity are out of scope, as are any schema and any template. The research's tiers 4 and 5, its confidence bands, its review queue and its table design are not built or tested.

Terms. A "tier" is a class of evidence: tier 1 is an exact case ID, an enacted number with a same-matter verb, or a held-over pointer; tier 2 is a shared amended code section within 90 days; tier 3 is a search card's `refers_to` sentence resolved to a date and matched by names. A "method" is the named rule inside a tier that produced a link. A "benchmark chain" is one of five real sequences the research names, used to see whether the prototype joins what should be joined and keeps apart what should not. A "sibling" is an item that looks like another and is a different piece of business, such as two ordinances amending neighbouring sections on the same day. A "ghost row" is an item on a leftover `event-` meeting row that copies an item of the recorded meeting (GitHub issue 62, debt row `D137`).

The five benchmark chains, as the research states them and as far as the author could read them without production. The item ids come from the research and from `content/how-it-works/birmingham/journeys/`; statement P10 of O1 prints the rows as stored, and Milestone 2 reads each item's text and writes down the true grouping before running the prototype on it.

1. Parking fines and its sibling. Section 10 of Title 8, Chapter 3: items 58893 (2026-05-19, withdrawn), 58990 (2026-05-26) and 59026 (2026-06-02, "Held Over from 5/26/2026 to 6/2/2026"). The sibling, Section 8: items 58894 and 59025, the second carrying the same held-over note. Expected: two groups; a Section 10 item in a group with a Section 8 item is a merged sibling.
2. The Kelvyn Felder ordinance. Item 58824 (2026-05-05, passed) and item 58874 (2026-05-12, its recall). Expected: one group. `D87` (a) names this pair as its test, because item 58874's own text holds neither "late" nor "night".
3. Huffman Road rezoning, case ZAC2026-08007. Items 61883 (2026-09-15) and 62781 (2026-10-13). Item 62832, on leftover meeting row 2613, copies 62781. Expected: one group of the two real items, with 62832 flagged as a copy and not counted as a third appearance.
4. Short-term rentals. The Title 12, Chapter 23 ordinance on the agendas of 2026-11-24, 2026-12-01 and 2026-12-08 (clips 2041, 2043, 2045; ids to be read from the export). The research ties the 2026-12-15 licence-schedule item (clip 2046) to it through "Ord. 26-153", a number that reaches `votes.resolution_number` only when the minutes arrive. Expected: the three Chapter 23 appearances in one group; the licence-schedule item outside it under the decided rules, recorded as related or as a miss according to what its text says.
5. Weed lots. Items 63109 (hearing of 2026-12-08, 136 properties) and 63166 (hearing of 2026-12-15, 136 properties) are two different batches. Expected: no link between them.

What exists today. `scripts/spikes/` and `docs/research/2026-12-20-item-lineage/` do not exist. `docs/research/` holds two dated directories; `docs/research/2026-12-19-summary-recheck/` is the model for this one: a README, a results file, a `grades/` directory, a `sources/` directory of text extracted with `pdftotext -layout`, and a tally script that checks every quoted passage against the sources; its PDFs were not committed. `plans/active/` is otherwise empty, so no work in flight touches these files. On the development machine `psql` and `pg_dump` are 18.7, `pdftotext` is at `/usr/bin/pdftotext`, the `railway` command is logged in, and `tools/test-db --suffix lineage` builds (observed). The local database `docket_db` is a May 2026 copy without migration 041 onward and is never evidence in this plan.

Debt rows. `D87` (a) is updated with what was measured and stays open; (b) to (i) are untouched. `D91` is tripped: its trigger is reading stored card identifiers against the agenda text and the transcript, and Milestone 1 reads 50; one value found in neither fires the row's fix, which stays a later plan's, and the row records the count. `D158` (a) and (b), cut titles and weed-lot titles cut before "public hearing", are measured by the count of titles at 254 to 256 characters and by the agenda sample; the row gains the figures and is not paid. `D70` is tripped by the decision record: decision numbers are allocated by hand, so the rule under Interfaces and Dependencies applies. A grep of `docs/DEBT.md` for `docs/research`, `scripts/spikes` and `.gitignore` printed one row, `D229`, which names the earlier research directory and is not tripped. No file under `docs/specs/` is changed: the spike alters no behaviour.

Constraints that bind every step (`GOALS.md` Constraints, `docs/PRINCIPLES.md`). Production is read only with SELECT statements, every session opened with `default_transaction_read_only=on`. Requests to the city's site are at least one second apart; this plan uses two. Only observed results are recorded. The production volume is 1 GB and the spike writes nothing to it.

## Plan of Work

Operator step O1 comes first and is described under Validation and Acceptance; it leaves its files under `data/lineage/`, which is not tracked by git.

Milestone 1 saves the research and turns O1's files into figures. The session creates `docs/research/2026-12-20-item-lineage/`, copies the research into it as `lineage-analysis.md` after checking its SHA-256, and writes `README.md` on the model of `docs/research/2026-12-19-summary-recheck/README.md`: what the document is, who commissioned it, that it is input and not current behaviour, the four code claims and how each was checked, faults (a) to (e) with (d) worded as in Context above, and that its third-party and legal citations were not checked. It adds the line `data/lineage/` to `.gitignore`. It creates `scripts/spikes/__init__.py` and `scripts/spikes/lineage/__init__.py` (both empty), saves the four SQL files of Artifacts and Notes verbatim under `scripts/spikes/lineage/sql/` (and checks with `diff -r data/lineage/sql scripts/spikes/lineage/sql` that they are the text the operator ran), and writes `scripts/spikes/lineage/m1_measure.py`, which reads only files under `data/lineage/` and prints four lines: the agenda sample, the minutes check, the listing comparison, and the D91 reading. It copies O1's `production_counts.txt` to `docs/research/2026-12-20-item-lineage/production/counts.txt`, extracts the text of the 30 sampled agenda PDFs into `docs/research/2026-12-20-item-lineage/sources/agenda-<clip>.txt`, reads the 50 sampled card identifiers against the agenda text and the transcript segments and records one verdict each in `docs/research/2026-12-20-item-lineage/d91-identifiers.jsonl`, and writes the Milestone 1 half of `results.md`. The wording of a holdover declaration in the minutes was not read at authoring, and P7 counts three patterns for that reason; the session reads ten `raw_text` values that match in the export (`data/lineage/export/votes.csv`) and says in `results.md` which pattern, if any, is the declaration, with one of them quoted. If fewer than 15 of the 30 sampled PDFs parse cleanly, the session says so at the top of `results.md` and under Surprises: that is the second stop condition, and Milestone 3 then re-scopes "fix the record" before any linking is planned.

Milestone 2 writes the prototype and grades it. `scripts/spikes/lineage/fingerprints.py` holds the rules of Interfaces and Dependencies as pure functions; `scripts/spikes/lineage/selfcheck.py` runs the nine worked examples given there. `scripts/spikes/lineage/link.py` loads nothing itself: it reads the `lineage` schema of the throwaway database, writes its own tables there (`lineage.fingerprints`, `lineage.links`, `lineage.matters`), and has the subcommands `run`, `report`, `benchmarks`, `matter <n>` and `sample`. `scripts/spikes/lineage/check_grades.py` tallies the grades files and checks every quote. The session first reads the text of each benchmark item and writes the true grouping to `docs/research/2026-12-20-item-lineage/grades/benchmarks.md`, then runs the prototype and records what it did with each chain. It reads the largest matter member by member into `grades/largest-matter.jsonl`; any matter of more than ten items is read the same way. It then freezes the rules for the draw, draws the samples with `link.py sample` (at least 50 proposed links for each tier, and 50 unlinked same-subject pairs), and grades each pair by reading the city's text: the stored title and description, the vote's `raw_text`, the card's `refers_to` sentence, and the agenda text extracted from O1's PDFs. Each verdict goes to `grades/tier1.jsonl`, `grades/tier2.jsonl`, `grades/tier3.jsonl` or `grades/unlinked.jsonl` with the evidence quoted. Agenda text that a grade quotes is committed under `sources/`. If the session runs short, it splits the Progress entry in place after the prototype, the benchmarks and the largest matter, with the sampled grading as the remainder, records the split in the Decision Log, and exits.

Operator step O2, the spot-check, follows Milestone 2 and is described under Validation and Acceptance.

Milestone 3 writes up and decides. It opens by checking that `docs/research/2026-12-20-item-lineage/grades/spot-check.md` exists; without it the session records that under Surprises, commits, and exits without ticking. With it, the session completes `results.md` (the graded counts for each tier and method, the misses, the benchmark outcomes, the largest matter, the weekly counts, how many enacted-number citations could not be resolved and how late the resolvable ones arrived), and applies the stop conditions. If tier 1 is wrong on more than 1 of its 50, or any benchmark chain merged siblings, no rule is frozen: `results.md` says which condition was met, what the wrong links had in common, and that both later plans wait on a rethink; no decision record is written. Otherwise the session writes the frozen rules (for each tier and method: linked without review, shown with a label, or dropped), the go or no-go for "fix the record" and for "link and show", and whether "fix the record" must include a reader of HTML minutes and a reader of enacted numbers, each tied to the figure that supports it; and it writes the decision record on same matter against related under `docs/decisions/`, numbered by the rule under Interfaces and Dependencies. In both cases it adds a dated sentence of what was measured to rows `D87` (a), `D91` and `D158` of `docs/DEBT.md`, records in `D91` whether its trigger fired, adds a debt row for anything the operator must still do, and finishes the README's file list.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-matter-linking-measured`, with that checkout's `venv/`. Each milestone session starts and ends with:

    ./tools/verify

which takes about 90 seconds on the development machine against a budget of 360 (`AGENTS.md` Commands) and ends, when all is well, with a line like the one observed at authoring:

    verify: all 6 checks passed in 87s.

Milestone 1, after the opening verify. Check O1's files:

    ls data/lineage/sql/load.sql data/lineage/lineage-analysis.md data/lineage/production_counts.txt data/lineage/agenda_list.csv data/lineage/minutes_list.csv data/lineage/d91_sample.csv data/lineage/d91_segments.csv data/lineage/items_2024.csv data/lineage/export/agenda_items.csv data/lineage/agendas/fetch.log data/lineage/minutes-check/fetch.log data/lineage/listing/view2.html data/lineage/listing/view6.html

If any is missing, stop as the Decision Log says. Then save the research and check it:

    mkdir -p docs/research/2026-12-20-item-lineage/production docs/research/2026-12-20-item-lineage/sources
    cp data/lineage/lineage-analysis.md docs/research/2026-12-20-item-lineage/lineage-analysis.md
    sha256sum docs/research/2026-12-20-item-lineage/lineage-analysis.md

Expected: the hash begins `8680076a7aa55e6a`. Extract the sampled agendas' text, the way the earlier research did:

    for f in data/lineage/agendas/agenda-*.pdf; do pdftotext -layout "$f" "data/lineage/agendas/$(basename "$f" .pdf).txt"; done

and copy the 30 whose clip is marked `in_sample` in `data/lineage/agenda_list.csv` into `docs/research/2026-12-20-item-lineage/sources/`. Then:

    venv/bin/python -m scripts.spikes.lineage.m1_measure

Expected shape (the numbers are what the run prints; none is known at authoring):

    agenda sample: 30 listed, <n> fetched as PDF, <n> with a text layer, <n> clean (found/stored per clip in data/lineage/agenda_sample_report.tsv)
    minutes check: 10 listed, <n> PDF, <n> HTML, <n> other
    listing: view 2 lists <n> clips, view 6 lists <n>; in view 6 only: <ids>; in view 2 only: <ids>
    d91: 50 identifiers read: <n> agenda, <n> transcript, <n> both, <n> neither

Milestone 2, after the opening verify. Build, load, check the rules, run:

    export LINEAGE_DATABASE_URL=$(tools/test-db --suffix lineage)
    psql "$LINEAGE_DATABASE_URL" -f scripts/spikes/lineage/sql/load.sql
    venv/bin/python -m scripts.spikes.lineage.selfcheck
    venv/bin/python -m scripts.spikes.lineage.link run
    venv/bin/python -m scripts.spikes.lineage.link report

Those five lines are "Re-running the prototype". `tools/test-db --suffix lineage` drops and rebuilds the database each time, so the load is always repeated with it. Expected from `selfcheck`: `selfcheck: 9 of 9 ok`. Expected shape from `report`:

    items: <n> in <n> meetings; <n> flagged duplicate_copy
    fingerprints: case_id <n>, enacted_number same_matter <n> cites <n>, code_section same_matter <n> cites <n>, held_over <n>
    tier 1: case_id <n>, enacted_number <n>, held_over_code_section <n>, held_over_same_text <n>
    tier 2: code_section_90d <n>
    tier 3: card_refers_to <n>
    related: <n>
    not linked: held_over_ambiguous <n>, held_over_unresolved <n>, refers_to_ambiguous <n>, refers_to_no_date <n>, enacted_number_unresolved_in_window <n>, enacted_number_outside_window <n>
    matters: tier 1 <n> (largest <n>); tiers 1-2 <n> (largest <n>); tiers 1-3 <n> (largest <n>)
    hubs: <number> cited by <n> items (one line per number cited with a same-matter verb by three or more items)
    late: of <n> enacted_number links, <n> had minutes adopted after the citing meeting, median <n> days
    weekly: tier 1 median <n> max <n>; tier 2 median <n> max <n>; tier 3 median <n> max <n>; not linked median <n> max <n>

Then the benchmarks, the largest matter, the draw, and the tally:

    venv/bin/python -m scripts.spikes.lineage.link benchmarks
    venv/bin/python -m scripts.spikes.lineage.link matter 1
    venv/bin/python -m scripts.spikes.lineage.link sample
    venv/bin/python -m scripts.spikes.lineage.check_grades

`benchmarks` prints, for each of the five chains, the items, the group each landed in, and `joined as expected`, `missed` or `MERGED SIBLINGS`. `sample` writes the drawn pairs, with no verdict yet, to the four grades files and refuses to overwrite a file that already holds a verdict. Expected shape from `check_grades` once grading is done:

    grades: tier1 <n> graded: <n> same_matter, <n> related, <n> different, <n> partial, <n> unreadable; quotes <n> of <n> found
    grades: tier2 ...
    grades: tier3 ...
    grades: unlinked <n> graded: <n> same_matter (missed), <n> related, <n> different, <n> unreadable; quotes <n> of <n> found

Milestone 3, after the opening verify:

    ls docs/research/2026-12-20-item-lineage/grades/spot-check.md
    git fetch origin
    ls docs/decisions | tail -3
    gh pr list --state open --json number,title,headRefName

The last two feed the numbering rule; a `gh` command that fails prints an error and no rows, which is not an empty list, and a session refused the network says so and leaves the reading of open pull requests to the operator in the debt row it writes.

## Validation and Acceptance

Operator step O1, before Milestone 1. It is run by the operator's session in this worktree, once, and its commands are complete as written. Nothing in it writes to production: every `psql` session is opened with `default_transaction_read_only=on`, and the first line each file prints must be `on`. First keep the working files out of git's sight and make the directories:

    echo 'data/lineage/' >> "$(git rev-parse --git-path info/exclude)"
    mkdir -p data/lineage/sql data/lineage/export data/lineage/agendas data/lineage/minutes-check data/lineage/listing
    cp /home/thinkdarrell/.claude/plans/a7b302db-9b78-412f-ab87-12491e4ac1fc-drafts/lineage-analysis.md data/lineage/lineage-analysis.md

Save the four SQL files of Artifacts and Notes, verbatim, as `data/lineage/sql/production_counts.sql`, `production_lists.sql`, `production_export.sql` and `load.sql`. That directory is not tracked, so the tree stays clean for `cycle-run`; Milestone 1 commits the same text under `scripts/spikes/lineage/sql/`. Then:

    export PGOPTIONS='-c default_transaction_read_only=on'
    PROD=$(railway variables --service docket-web --kv | grep '^DATABASE_PUBLIC_URL=' | cut -d= -f2-)
    psql "$PROD" -f data/lineage/sql/production_counts.sql > data/lineage/production_counts.txt 2>&1
    psql "$PROD" -f data/lineage/sql/production_lists.sql
    psql "$PROD" -f data/lineage/sql/production_export.sql
    unset PGOPTIONS PROD

The connection line was run at authoring as far as `SHOW default_transaction_read_only`, which printed `on`; the three files were run only against an empty local database. Read `data/lineage/production_counts.txt`: it must begin with a row whose first column is `on` and hold no line with `ERROR`. Then the fetches from the city, each file once, two seconds apart (about 30 to 100 requests for agendas, 10 for minutes, 2 for listings):

    tail -n +2 data/lineage/agenda_list.csv | while IFS=, read -r mid clip d insample hascut url; do out=data/lineage/agendas/agenda-$clip.pdf; [ -s "$out" ] || { curl -sSL --max-time 180 -A 'docket-research/1.0' -o "$out" -w "$clip %{http_code} %{content_type} %{size_download}\n" "$url" >> data/lineage/agendas/fetch.log; sleep 2; }; done
    tail -n +2 data/lineage/minutes_list.csv | while IFS=, read -r mid clip d url; do out=data/lineage/minutes-check/minutes-$clip.bin; [ -s "$out" ] || { curl -sSL --max-time 180 -A 'docket-research/1.0' -o "$out" -w "$clip %{http_code} %{content_type} %{size_download}\n" "$url" >> data/lineage/minutes-check/fetch.log; sleep 2; }; done
    curl -sSL --max-time 180 -A 'docket-research/1.0' -o data/lineage/listing/view2.html 'https://bhamal.granicus.com/ViewPublisher.php?view_id=2'; sleep 2
    curl -sSL --max-time 180 -A 'docket-research/1.0' -o data/lineage/listing/view6.html 'https://bhamal.granicus.com/ViewPublisher.php?view_id=6'

None of the four fetch lines was run at authoring. The agenda and minutes address forms are the ones `docs/research/2026-12-19-summary-recheck/README.md` records as fetched on 2026-12-19; the `view_id=6` address is the research's claim and is untested, and a failure there is a finding to record, not a reason to stop. To fetch only the sample of 30, filter the first loop to rows whose fourth column is `1`. O1 is done when the files listed at the top of Milestone 1's Concrete Steps exist; the operator adds a dated line under Surprises & Discoveries saying when it was run and the row counts the three `psql` runs printed.

Milestone 1 is accepted when, in this worktree: `./tools/verify` exits 0 with its `all 6 checks passed` line; `sha256sum docs/research/2026-12-20-item-lineage/lineage-analysis.md` prints the hash given above; `venv/bin/python -m scripts.spikes.lineage.m1_measure` prints its four lines and each number on them appears in `docs/research/2026-12-20-item-lineage/results.md`; `results.md` has a heading for each of the eight measurements of the outline (cut titles by year with NULL descriptions; archived council meetings with an `agenda_url` and the agenda sample; minutes of clips 1793 to 1962 as HTML or PDF; minutes votes with `resolution_number` by year and minutes with the appendix; holdover declarations linked and unlinked; search cards with `refers_to` and with identifiers and the 50 read; the `view_id=2` and `view_id=6` listings; the database size against 1 GB), each with its figure and the statement label (P1 to P10) or fetch log it came from, and a figure that could not be measured says so and why; `docs/research/2026-12-20-item-lineage/d91-identifiers.jsonl` has 50 lines, each with a verdict of `agenda`, `transcript`, `both` or `neither` and a quoted passage for every verdict but `neither`; `git status --porcelain` prints nothing; and `git diff --name-only origin/main...HEAD` prints no line beginning `src/` and no line containing `templates/`.

Milestone 2 is accepted when: `./tools/verify` exits 0; the "Re-running the prototype" commands run without error, `selfcheck` prints `selfcheck: 9 of 9 ok`, and `report` prints the lines shown above; `link benchmarks` prints an outcome for each of the five chains and `grades/benchmarks.md` holds the true grouping the session read for each with the text it read; `check_grades` prints one line per grades file with at least 50 graded pairs in each (or, for a tier that proposed fewer than 50 links, every link it proposed, with the file's first line saying how many there were), `unreadable` verdicts not counted toward the 50, and every quote found; `grades/largest-matter.jsonl` holds one line per member of the largest tier 1 matter; the report's output is saved as `docs/research/2026-12-20-item-lineage/prototype-report.txt`; and the two `git` checks of Milestone 1 print the same.

Operator step O2, before Milestone 3. The operator opens the four grades files and `grades/benchmarks.md`, reads at least ten pairs of their own choosing from each file against the quoted evidence, and writes `docs/research/2026-12-20-item-lineage/grades/spot-check.md`: the date, how many pairs were read in each file, each pair where the operator's verdict differs with the operator's verdict and reason, and one sentence confirming or overturning the grading rule for shared case identifiers recorded in the Decision Log. The operator commits that file. A disagreement is not corrected silently: Milestone 3 counts the operator's verdict for those pairs and says so in `results.md`.

Milestone 3 is accepted when: `./tools/verify` exits 0; `results.md` has, beyond Milestone 1's headings, a section for each of the graded counts by tier and method, the misses, the five benchmark outcomes, the largest matter, the weekly counts, and the enacted-number figures, and then either a section "Frozen rules" with a line for every method of every tier and a go or no-go for each later plan, or a section "Stop condition met" naming the condition; `check_grades` still finds every quote; `/usr/bin/grep -c 'docs/research/2026-12-20-item-lineage/results.md' docs/DEBT.md` prints 3 or more (it counts lines, and each debt row is one line), and the rows that name it include `D87`, `D91` and `D158`; when rules were frozen, exactly one new file exists under `docs/decisions/` in the four-field form of `docs/decisions/DECISION_FORMAT.md`; and the two `git` checks print the same. The plan file stays under `plans/active/`.

Stop conditions, from the operator's outline. If tier 1 is wrong on more than 1 of its 50 graded links, or any benchmark chain merges siblings, the rules are not frozen and no build plan follows until they are rethought. If fewer than half of the 30 sampled agenda PDFs parse cleanly, "fix the record" is re-scoped before linking is planned. Neither condition stops a milestone from being recorded: each is a result, written down where the acceptance above says.

## Idempotence and Recovery

Every production statement is a SELECT, run in a session that refuses writes; running O1 twice overwrites its own output files and changes nothing else. The fetch loops skip any file already on disk, so a second run makes no request for it; a partial download is removed by hand before retrying, and the log line for the failed attempt stays. The throwaway database is rebuilt from the export by the first two "Re-running the prototype" commands at any time, and `tools/test-db --drop --suffix lineage` removes it; nothing else on the machine depends on it. `link.py sample` refuses to overwrite a grades file that holds a verdict, so a re-run cannot lose grading; to redraw a tier, the session moves the old file aside under a dated name, which stays in the repository, and passes a new salt. Nothing under `data/lineage/` is committed, and the directory can be deleted once the plan's pull request has merged. The plan makes no change that needs rolling back on production.

## Artifacts and Notes

The four SQL files, to be saved verbatim. In the first three, each statement is one line, because `psql`'s `\copy` must be.

`scripts/spikes/lineage/sql/production_counts.sql`:

    \set ON_ERROR_STOP on
    \pset pager off
    \echo == P0 read-only, server, time
    SELECT current_setting('default_transaction_read_only') AS read_only, current_setting('server_version') AS server, now() AS read_at;
    \echo == P1 Birmingham titles stored at 254 to 256 characters, by year
    SELECT extract(year FROM m.meeting_date)::int AS yr, count(*) AS items, count(*) FILTER (WHERE length(a.title) BETWEEN 254 AND 256) AS cut, count(*) FILTER (WHERE length(a.title) BETWEEN 254 AND 256 AND a.description IS NULL) AS cut_null_description, count(*) FILTER (WHERE a.description IS NULL) AS null_description FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' GROUP BY 1 ORDER BY 1;
    \echo == P2 archived council meetings 2024 to 2026 (numeric clip id), by year
    SELECT extract(year FROM m.meeting_date)::int AS yr, count(*) AS meetings, count(*) FILTER (WHERE m.agenda_url IS NOT NULL) AS with_agenda_url, count(*) FILTER (WHERE m.minutes_url IS NOT NULL) AS with_minutes_url, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id)) AS with_items, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id AND length(a.title) BETWEEN 254 AND 256 AND a.description IS NULL)) AS with_cut_items FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$' AND m.meeting_date BETWEEN DATE '2024-01-01' AND DATE '2026-12-31' GROUP BY 1 ORDER BY 1;
    \echo == P3 meetings with clip id 1793 to 1962: minutes link and stored minutes votes
    SELECT count(*) AS meetings, count(*) FILTER (WHERE m.minutes_url IS NOT NULL) AS with_minutes_url, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text')) AS with_minutes_votes, min(m.meeting_date) AS oldest, max(m.meeting_date) AS newest FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.external_id ~ '^[0-9]+$' AND m.external_id::int BETWEEN 1793 AND 1962;
    \echo == P4 Birmingham votes by year and source: resolution_number and active item link
    SELECT extract(year FROM m.meeting_date)::int AS yr, v.source, count(*) AS votes, count(*) FILTER (WHERE v.resolution_number IS NOT NULL) AS with_resolution_number, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS linked, count(*) FILTER (WHERE v.resolution_number IS NOT NULL AND EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS numbered_and_linked FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date >= DATE '2020-01-01' GROUP BY 1, 2 ORDER BY 1, 2;
    \echo == P5 Birmingham votes by source and result
    SELECT v.source, v.result, count(*) AS votes FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' GROUP BY 1, 2 ORDER BY 1, 2;
    \echo == P6 stored minutes texts by city and year, with standalone RESOLUTION NO. or ORDINANCE NO. heading lines
    SELECT mu.slug, extract(year FROM m.meeting_date)::int AS yr, count(*) AS texts, count(*) FILTER (WHERE h.n >= 20) AS with_20_or_more_headings, min(h.n) AS fewest, max(h.n) AS most FROM minutes_texts t JOIN meetings m ON m.id = t.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id CROSS JOIN LATERAL (SELECT count(*) AS n FROM regexp_matches(t.text, '(?:^|\n)[ \t]*(?:RESOLUTION|ORDINANCE) NO\. ?[0-9]+-[0-9]+[ \t]*(?=\n)', 'g')) h GROUP BY 1, 2 ORDER BY 1, 2;
    \echo == P7 minutes votes whose raw_text speaks of unanimous consent or of holding over, linked and unlinked
    SELECT p.pattern, count(*) AS votes, count(*) FILTER (WHERE EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS linked, count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS unlinked FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id CROSS JOIN (VALUES ('unanimous consent', 'unanimous consent'), ('over', '(held|hold|holding|laid|lay|lie|go|goes|carried) over'), ('both', 'unanimous consent.*(held|hold|holding|laid|lay|lie|go|goes|carried) over|(held|hold|holding|laid|lay|lie|go|goes|carried) over.*unanimous consent')) AS p(pattern, re) WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' AND v.raw_text ~* p.re GROUP BY 1 ORDER BY 1;
    \echo == P8 search cards: refers_to and identifiers
    SELECT count(*) AS cards, count(*) FILTER (WHERE c.card->'refers_to'->>'text' IS NOT NULL) AS with_refers_to, count(*) FILTER (WHERE jsonb_array_length(coalesce(c.card->'identifiers', '[]'::jsonb)) > 0) AS with_identifiers, sum(jsonb_array_length(coalesce(c.card->'identifiers', '[]'::jsonb))) AS identifiers, min(m.meeting_date) AS oldest, max(m.meeting_date) AS newest FROM agenda_item_search_cards c JOIN agenda_items a ON a.id = c.agenda_item_id JOIN meetings m ON m.id = a.meeting_id;
    \echo == P9 database size against the 1 GB volume, and the ten largest relations
    SELECT pg_database_size(current_database()) AS bytes, pg_size_pretty(pg_database_size(current_database())) AS pretty, round(100.0 * pg_database_size(current_database()) / (1024.0 * 1024 * 1024), 1) AS percent_of_1_gb;
    SELECT c.relname, pg_size_pretty(pg_total_relation_size(c.oid)) AS total FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'r' ORDER BY pg_total_relation_size(c.oid) DESC LIMIT 10;
    \echo == P10 the benchmark rows as stored
    SELECT a.id, a.meeting_id, m.meeting_date, m.external_id, m.meeting_type, a.item_number, length(a.title) AS title_len, a.description IS NULL AS no_description, left(a.title, 160) AS title_start FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id WHERE a.id IN (58893, 58894, 58990, 59025, 59026, 58824, 58874, 61883, 62781, 62832, 62830, 62881, 63108, 63109, 63166) ORDER BY m.meeting_date, a.id;

P6 counts heading lines and does not decide what an appendix is. In the five minutes texts saved under `docs/research/2026-12-19-summary-recheck/sources/`, lines holding `RESOLUTION NO.` or `ORDINANCE NO.` number 50, 69, 192, 112 and 161 (observed with `grep -c`), and the earlier research said four of those five carry the appendix, so the count alone does not separate them. Milestone 1 reads three stored or saved texts, says what marks the appendix, and reports the count under that marker; if `minutes_texts` holds no Birmingham row, it reports the five saved texts and the ten fetched files and says that the by-year figure could not be measured.

`scripts/spikes/lineage/sql/production_lists.sql`:

    \set ON_ERROR_STOP on
    SELECT current_setting('default_transaction_read_only') AS read_only;
    \copy (WITH c AS (SELECT m.id AS meeting_id, m.external_id AS clip, m.meeting_date, m.agenda_url, extract(year FROM m.meeting_date)::int AS yr, row_number() OVER (PARTITION BY extract(year FROM m.meeting_date) ORDER BY md5(m.external_id)) AS rn, EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id AND length(a.title) BETWEEN 254 AND 256 AND a.description IS NULL) AS has_cut FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$' AND m.agenda_url IS NOT NULL AND m.meeting_date BETWEEN DATE '2024-01-01' AND DATE '2026-12-31' AND EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id)) SELECT meeting_id, clip, meeting_date, CASE WHEN rn <= 10 THEN 1 ELSE 0 END AS in_sample, CASE WHEN has_cut THEN 1 ELSE 0 END AS has_cut, agenda_url FROM c WHERE rn <= 10 OR (has_cut AND yr >= 2025) ORDER BY in_sample DESC, meeting_date) TO 'data/lineage/agenda_list.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT m.id AS meeting_id, m.external_id AS clip, m.meeting_date, m.minutes_url FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.external_id ~ '^[0-9]+$' AND m.external_id::int BETWEEN 1793 AND 1962 AND m.minutes_url IS NOT NULL ORDER BY md5(m.external_id) LIMIT 10) TO 'data/lineage/minutes_list.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT a.id AS agenda_item_id, a.meeting_id, a.item_number, a.title, a.description FROM agenda_items a WHERE a.meeting_id IN (SELECT m.id FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$' AND m.agenda_url IS NOT NULL AND m.meeting_date BETWEEN DATE '2024-01-01' AND DATE '2024-12-31') ORDER BY a.meeting_id, a.id) TO 'data/lineage/items_2024.csv' WITH (FORMAT csv, HEADER)
    \copy (WITH ids AS (SELECT c.agenda_item_id, c.transcript_id, c.start_seq, c.end_seq, i.ord, i.ident->>'kind' AS kind, i.ident->>'value' AS value, (i.ident->>'seq')::int AS seq FROM agenda_item_search_cards c CROSS JOIN LATERAL jsonb_array_elements(coalesce(c.card->'identifiers', '[]'::jsonb)) WITH ORDINALITY AS i(ident, ord)) SELECT ids.agenda_item_id, ids.ord, ids.kind, ids.value, ids.seq, ids.transcript_id, ids.start_seq, ids.end_seq, m.meeting_date, a.title, a.description, (position(lower(ids.value) IN lower(coalesce(a.title, '') || ' ' || coalesce(a.description, ''))) > 0) AS literal_in_agenda, EXISTS (SELECT 1 FROM transcript_segments s WHERE s.transcript_id = ids.transcript_id AND position(lower(ids.value) IN lower(s.text)) > 0) AS literal_in_transcript FROM ids JOIN agenda_items a ON a.id = ids.agenda_item_id JOIN meetings m ON m.id = a.meeting_id ORDER BY md5(ids.agenda_item_id::text || '-' || ids.ord::text) LIMIT 50) TO 'data/lineage/d91_sample.csv' WITH (FORMAT csv, HEADER)
    \copy (WITH ids AS (SELECT c.agenda_item_id, c.transcript_id, c.start_seq, c.end_seq, i.ord, (i.ident->>'seq')::int AS seq FROM agenda_item_search_cards c CROSS JOIN LATERAL jsonb_array_elements(coalesce(c.card->'identifiers', '[]'::jsonb)) WITH ORDINALITY AS i(ident, ord)), pick AS (SELECT * FROM ids ORDER BY md5(agenda_item_id::text || '-' || ord::text) LIMIT 50) SELECT DISTINCT s.transcript_id, s.seq, s.agenda_item_id AS filed_under, s.text FROM pick p JOIN transcript_segments s ON s.transcript_id = p.transcript_id WHERE NOT s.is_silence AND ((p.start_seq IS NOT NULL AND s.seq BETWEEN p.start_seq AND p.end_seq) OR s.agenda_item_id = p.agenda_item_id OR (p.seq IS NOT NULL AND s.seq BETWEEN p.seq - 3 AND p.seq + 3)) ORDER BY 1, 2) TO 'data/lineage/d91_segments.csv' WITH (FORMAT csv, HEADER)

The agenda list holds, for each of 2024, 2025 and 2026, the ten archived council meetings first in the order of the MD5 of their clip id among those with an `agenda_url` and at least one item (`in_sample` 1), and every other 2025 or 2026 such meeting holding a cut title with no description. The two literal-match columns of the D91 sample are an aid: a number said aloud ("twenty six dash fifty") does not match as text, so the verdict is the session's reading of `d91_segments.csv`, not those columns.

`scripts/spikes/lineage/sql/production_export.sql`:

    \set ON_ERROR_STOP on
    SELECT current_setting('default_transaction_read_only') AS read_only;
    \copy (SELECT m.id, m.external_id, m.title, m.meeting_date, m.meeting_type, m.session_kind, m.body_name, m.type_source, m.agenda_url, m.minutes_url, m.minutes_adopted_at, m.is_hidden FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date BETWEEN DATE '2025-01-01' AND DATE '2026-12-31' ORDER BY m.id) TO 'data/lineage/export/meetings.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT a.id, a.meeting_id, a.external_id, a.item_number, a.title, a.description, a.section, a.is_consent, a.sponsor, a.processing_status::text AS processing_status FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date BETWEEN DATE '2025-01-01' AND DATE '2026-12-31' ORDER BY a.id) TO 'data/lineage/export/agenda_items.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT v.id, v.meeting_id, v.external_id, v.result, v.source, v.header_result, v.raw_text, v.resolution_number, v.caption, v.motion_text, v.declared_text, v.source_page FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date BETWEEN DATE '2025-01-01' AND DATE '2026-12-31' ORDER BY v.id) TO 'data/lineage/export/votes.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT l.id, l.vote_id, l.agenda_item_id, l.association_type, l.match_method, l.provisional, l.is_manual, l.is_active FROM vote_agenda_items l JOIN votes v ON v.id = l.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date BETWEEN DATE '2025-01-01' AND DATE '2026-12-31' ORDER BY l.id) TO 'data/lineage/export/vote_agenda_items.csv' WITH (FORMAT csv, HEADER)
    \copy (SELECT c.agenda_item_id, c.transcript_id, c.prompt_version, c.discussed, c.start_seq, c.end_seq, c.card FROM agenda_item_search_cards c JOIN agenda_items a ON a.id = c.agenda_item_id JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date BETWEEN DATE '2025-01-01' AND DATE '2026-12-31' ORDER BY c.agenda_item_id) TO 'data/lineage/export/search_cards.csv' WITH (FORMAT csv, HEADER)

`scripts/spikes/lineage/sql/load.sql`, run only against the throwaway database:

    \set ON_ERROR_STOP on
    DROP SCHEMA IF EXISTS lineage CASCADE;
    CREATE SCHEMA lineage;
    CREATE TABLE lineage.meetings (id int PRIMARY KEY, external_id text, title text, meeting_date date, meeting_type text, session_kind text, body_name text, type_source text, agenda_url text, minutes_url text, minutes_adopted_at timestamptz, is_hidden boolean);
    CREATE TABLE lineage.agenda_items (id int PRIMARY KEY, meeting_id int, external_id text, item_number text, title text, description text, section text, is_consent boolean, sponsor text, processing_status text);
    CREATE TABLE lineage.votes (id int PRIMARY KEY, meeting_id int, external_id text, result text, source text, header_result text, raw_text text, resolution_number text, caption text, motion_text text, declared_text text, source_page int);
    CREATE TABLE lineage.vote_agenda_items (id int PRIMARY KEY, vote_id int, agenda_item_id int, association_type text, match_method text, provisional boolean, is_manual boolean, is_active boolean);
    CREATE TABLE lineage.search_cards (agenda_item_id int PRIMARY KEY, transcript_id int, prompt_version int, discussed boolean, start_seq int, end_seq int, card jsonb);
    \copy lineage.meetings FROM 'data/lineage/export/meetings.csv' WITH (FORMAT csv, HEADER)
    \copy lineage.agenda_items FROM 'data/lineage/export/agenda_items.csv' WITH (FORMAT csv, HEADER)
    \copy lineage.votes FROM 'data/lineage/export/votes.csv' WITH (FORMAT csv, HEADER)
    \copy lineage.vote_agenda_items FROM 'data/lineage/export/vote_agenda_items.csv' WITH (FORMAT csv, HEADER)
    \copy lineage.search_cards FROM 'data/lineage/export/search_cards.csv' WITH (FORMAT csv, HEADER)
    SELECT 'meetings' AS t, count(*) FROM lineage.meetings UNION ALL SELECT 'agenda_items', count(*) FROM lineage.agenda_items UNION ALL SELECT 'votes', count(*) FROM lineage.votes UNION ALL SELECT 'vote_agenda_items', count(*) FROM lineage.vote_agenda_items UNION ALL SELECT 'search_cards', count(*) FROM lineage.search_cards ORDER BY 1;

The export is kept in a schema of its own, `lineage`, with no foreign keys, inside the database `tools/test-db --suffix lineage` builds, so the prototype never reads the application's own (empty) tables there and a row whose parent lies outside the window still loads. The paths in every `\copy` are relative, which is why every command is run from the worktree root.

Milestone 1 as run, 2026-12-21 UTC, from the worktree root:

    $ venv/bin/python -m scripts.spikes.lineage.m1_measure
    agenda sample: 30 listed, 30 fetched as PDF, 30 with a text layer, 27 clean (found/stored per clip in data/lineage/agenda_sample_report.tsv)
    minutes check: 10 listed, 9 PDF, 0 HTML, 1 other
    listing: view 2 lists 1047 clips, view 6 lists 1047; in view 6 only: none; in view 2 only: none
    d91: 50 identifiers read: 7 agenda, 0 transcript, 40 both, 3 neither

The `pdftotext` loop of Concrete Steps was run over all 85 fetched files, not only the 30; it wrote 84 text files (the 404 page saved as `agenda-1972.pdf` gives none) under `data/lineage/agendas/`, where Milestone 2's graders will find them. The nine minutes PDFs were extracted the same way to `data/lineage/minutes-check/minutes-<clip>.txt`.

Milestone 2 as run, 2026-12-21 UTC, from the worktree root, after `tools/test-db --suffix lineage` rebuilt the database and `load.sql` printed 6665 agenda items, 319 meetings, 858 search cards, 6184 vote links and 991 votes. `selfcheck` printed `selfcheck: 9 of 9 ok`; `link run` printed `run: 7759 fingerprints, 98 links, 2 related, 506 not linked, 51 copies`. The whole of `link report` is `docs/research/2026-12-20-item-lineage/prototype-report.txt`; its link lines:

    tier 1: case_id 77, enacted_number 6, held_over_code_section 3, held_over_same_text 0
    tier 2: code_section_90d 6
    tier 3: card_refers_to 6
    related: 2
    not linked: held_over_ambiguous 0, held_over_unresolved 0, refers_to_ambiguous 0, refers_to_no_date 74, enacted_number_unresolved_in_window 90, enacted_number_outside_window 44
    matters: tier 1 48 (largest 6); tiers 1-2 48 (largest 6); tiers 1-3 51 (largest 7)
    late: of 6 enacted_number links, 4 had minutes adopted after the citing meeting, median 48.0 days
    weekly: tier 1 median 0 max 9; tier 2 median 0 max 2; tier 3 median 0 max 1; not linked median 0 max 0 (over the 102 ISO weeks that hold a council meeting)

`link benchmarks`, tier 1 alone: chain 1 `missed`, 2 `joined as expected`, 3 `joined as expected`, 4 `missed`, 5 `joined as expected`; tiers 1 and 2, and tiers 1 to 3: all five `joined as expected`. `MERGED SIBLINGS` was printed for no chain in any grouping.

`link sample` (salt `2026-12-20`) drew 60 tier 1 pairs (case_id 51, enacted_number 6, held_over_code_section 3), all 6 tier 2 links, all 6 tier 3 links, and 60 of 123 unlinked candidates; run again after grading it printed, for each file, `holds a verdict; not overwritten`, and exited 1.

    $ venv/bin/python -m scripts.spikes.lineage.check_grades
    grades: tier1 60 graded: 45 same_matter, 0 related, 2 different, 13 partial, 0 unreadable; quotes 120 of 120 found
    grades: tier2 6 graded: 6 same_matter, 0 related, 0 different, 0 partial, 0 unreadable; quotes 12 of 12 found
    grades: tier3 6 graded: 4 same_matter, 0 related, 2 different, 0 partial, 0 unreadable; quotes 12 of 12 found
    grades: unlinked 60 graded: 12 same_matter (missed), 0 related, 48 different, 0 partial, 0 unreadable; quotes 120 of 120 found
    grades: largest-matter 6 graded: 6 same_matter, 0 related, 0 different, 0 partial, 0 unreadable; quotes 12 of 12 found

Tiers 2 and 3 each proposed 6 links, fewer than 50, so each file holds every link the tier proposed and its first line says so.

## Interfaces and Dependencies

No new dependency. The prototype uses the standard library, `psycopg2` as the application already does, and may import from `docket.analysis.agenda_parser` (`parse_agenda`) and `docket.analysis.vote_resolution_extractor` (`_truncate_at_tally`, `_VOTE_RES_RE`) to measure the production parsers as they are. It changes neither. Every script that opens a database reads `LINEAGE_DATABASE_URL` and exits with status 2 unless the database name matches `docket_test_[0-9a-f]{8}_lineage`; none reads `DATABASE_URL`, so none can reach `docket_db` or production.

Files at the end of Milestone 1: `scripts/spikes/__init__.py`, `scripts/spikes/lineage/__init__.py`, the four files under `scripts/spikes/lineage/sql/`, `scripts/spikes/lineage/m1_measure.py`, and under `docs/research/2026-12-20-item-lineage/`: `README.md`, `lineage-analysis.md`, `results.md`, `production/counts.txt`, `sources/agenda-<clip>.txt` for the 30 sampled clips, `d91-identifiers.jsonl`. At the end of Milestone 2: `fingerprints.py`, `selfcheck.py`, `link.py`, `check_grades.py` under `scripts/spikes/lineage/`, and `prototype-report.txt` and `grades/` (`benchmarks.md`, `largest-matter.jsonl`, `tier1.jsonl`, `tier2.jsonl`, `tier3.jsonl`, `unlinked.jsonl`) in the research directory. At the end of Milestone 3: the completed `results.md`, the edited `docs/DEBT.md`, and, when rules were frozen, one decision file.

The agenda sample (`m1_measure.py`). For each clip marked `in_sample`: the file is a PDF when its first four bytes are `%PDF`; it has a text layer when `pdftotext -layout` gives at least 2,000 characters that are not white space; the parsed items are `parse_agenda(text)`. Normalising a string means lower-casing it and keeping only letters and digits. A stored row of that meeting (from `data/lineage/export/agenda_items.csv`, or `data/lineage/items_2024.csv` for 2024) is counted when its title, after a leading `ITEM N.`, `CONSENT ITEM N.` or `CONSENT(ph) ITEM N.` is removed, normalises to at least 60 characters; it is found when the first 60 of those characters occur in the normalised title and description of some parsed item. The file is clean when it has a text layer, at least one parsed item, and found divided by counted is at least 0.9. The report file `data/lineage/agenda_sample_report.tsv` has one row per clip: the date, PDF or not, the character count, the number parsed, counted and found, and, where the stored rows carry descriptions (meetings ingested from the PDF), whether the stored and parsed item numbers are the same set. For every clip that is not clean the session reads the rows not found and records in `results.md` whether each is a chapter marker that is not an agenda item, a marker form `_ITEM_MARKER_RE` does not accept, or something else.

The minutes check: a fetched file is PDF when it begins `%PDF`, HTML when its first 200 bytes, lower-cased, hold `<html` or `<!doctype`, and other otherwise. The listing comparison: the clip ids are every `clip_id=<digits>` in each saved page.

The fingerprint rules (`fingerprints.py`). An item's text is its title, a space, and its description, with every run of white space made one space. GitHub issue 216 says the next section's heading is sometimes stored at the end of an item's description; the prototype does not correct it and `report` need not count it, since a heading holds none of the four fingerprints, but a grader who meets one notes it.

- Case ID: the pattern `\b(ZAC|SUB|EEN|NOP)\s?(\d{4})\s?-\s?(\d{1,6})\b`, written as the kind, the year, a hyphen, and the number padded to five digits.
- Instrument mention: the pattern `\b(Ordinance|Resolution)\s+(?:No\.?|Number)\s*(\d{1,5}-\d{2,4})\b`, case ignored, giving a kind (`O` or `R`) and a number.
- Code section: `\bSection\s+(\d{1,2})-(\d{1,3})-(\d{1,3})\b` gives `CODE:t-c-s`; `\bTitle\s+(\d{1,2})\b[^.;]{0,160}?\bChapter\s+(\d{1,3})\b(?:[^.;]{0,80}?\bSection\s+(\d{1,3})\b)?` gives `CODE:t-c` or `CODE:t-c-s`; both case ignored.
- Role of an instrument mention or a code section: look at the 80 characters before it. If the mention is followed at once by `, as amended`, the role is `cites`. Otherwise, if those 80 characters hold a same-matter verb (`recall`, `rescind`, `rescission`, `repeal`, `amend`, with any ending) and no citing phrase after the last such verb (`declared by`, `defined in`, `pursuant to`, `in accordance with`, `adopted by`, `authorized by`, `under`), the role is `same_matter`. In every other case it is `cites`.
- Held-over note: `held\s+over\s+from\s+(\d{1,2})/(\d{1,2})/(\d{4})\s+to\s+(\d{1,2})/(\d{1,2})/(\d{4})`, case ignored, giving a from date and a to date.

The nine worked examples for `selfcheck.py`, with the result the author obtained by running these rules on each (the first three begin with wording found in the saved agenda texts and the sixth and eighth are wording found there or in `content/how-it-works/birmingham/journeys/1-parking-fines.yaml`; the rest, and the tails of the first two, were composed for the rule they test):

1. "A Resolution amending Resolution No. 1362-26, adopted June 30, 2026, to change the amount" gives instrument `R` `1362-26`, role `same_matter`.
2. "Those properties declared by Resolution No. 2242-26, on October 13, 2026, to be a public nuisance" gives `R` `2242-26`, role `cites`.
3. "An Ordinance to amend Ordinance No. 97-183, Article 1, "Schedule of Business Licenses", as amended" gives `O` `97-183`, role `same_matter` (the `, as amended` does not follow the number at once).
4. "An Ordinance to repeal Title 2 and Title 3 of the City's Zoning Ordinance, Ordinance No. 15-133, as amended (Case No. ZAC2026-08010)" gives case ID `ZAC2026-08010` and `O` `15-133`, role `cites`.
5. "A Resolution to recall Ordinance No. 26-50, adopted May 5, 2026" gives `O` `26-50`, role `same_matter`.
6. "An Ordinance to amend Title 12, “Licensing and Regulation”, of the General Code of the city of Birmingham to adopt a new Chapter 23, “Short-Term Rentals”, to provide" gives `CODE:12-23`, role `same_matter`.
7. "purchase of supplies in accordance with Section 3-1-7 of the Birmingham City Code" gives `CODE:3-1-7`, role `cites`.
8. "(Did Not Receive Unanimous Consent, Held Over from 5/26/2026 to 6/2/2026)" gives a held-over note from 2026-05-26 to 2026-06-02.
9. "vacation of right-of-way, Case No. SUB2026-70" gives case ID `SUB2026-00070`.

Example 6 was run with a gap of 160 characters between Title and Chapter; with the 80 first tried it found nothing, which is why the pattern says 160. Example 3 is the framework case of the Decision Log: the rule reads it as same matter, and the hub count is what reports it.

The linking rules (`link.py run`). Only items of council meetings in the export are linked, and only across different meetings.

Before linking, a copy is set aside: an item on a meeting row whose `external_id` begins `event-` and whose date is before the newest recorded meeting in the export is flagged `duplicate_copy` when an item of a meeting with a numeric `external_id`, dated within 21 days of it, has the same first 200 normalised characters of title. A flagged item takes part in no link. The 21 days and the 200 characters are the prototype's own and are reported with the count.

Tier 1, method `case_id`: two items share at least one case ID. The evidence lists the shared ids and, for each item, how many ids of that kind it carries, so the report can separate pairs whose EEN lists are identical from pairs that share only some.

Tier 1, method `enacted_number`: item A carries an instrument mention with role `same_matter`, and item B, at an earlier meeting, was enacted under that kind and number. B is found through the votes: a vote with `source = 'minutes_text'` whose `raw_text`, cut at the tally by `_truncate_at_tally`, has that kind and number as its last match of `_VOTE_RES_RE` (the kind is the word matched, `RESOLUTION` or `ORDINANCE`), and which has an active row in `vote_agenda_items` pointing at B. A mention whose number's year is 2025 or 2026 and that finds no such vote or no linked item is counted `enacted_number_unresolved_in_window`; one whose year is earlier is counted `enacted_number_outside_window`. For each link made, the report notes whether B's meeting had `minutes_adopted_at` later than A's meeting date, which is the measure of fault (c): a link that could not have been made on the day A was heard. A mention with role `cites` that resolves the same way becomes a `related` row, never a link.

Tier 1, methods `held_over_code_section` and `held_over_same_text`: item A carries a held-over note; the candidates are the items of council meetings dated the note's from date. If exactly one candidate shares a code section of role `same_matter` with A, that is the link, by the first method. Otherwise, if exactly one candidate has the same first 150 normalised characters of title as A once every bracketed `[...]` and parenthetical `(...)` group is removed from both, that is the link, by the second. More than one candidate under the rule reached is `held_over_ambiguous`; none is `held_over_unresolved`.

Tier 2, method `code_section_90d`: two items at meetings no more than 90 days apart share a code section whose role is `same_matter` in both, and no tier 1 link already joins them.

Tier 3, method `card_refers_to`: item A has a search card whose `refers_to` text names a time. "last week", "the previous week" and "a week ago" mean A's meeting date less 7 days; "two weeks ago" means less 14; a month and day ("April 28") means that date in the year that puts it most recently before A's meeting. A sentence with none of these is `refers_to_no_date`. The candidates are the items of the council meeting on exactly that date. A candidate qualifies when one of the names in A's card, or one of that name's variants, compared without regard to case, is a name or variant in the candidate's card or occurs in the candidate's text. Exactly one qualifying candidate is the link; more than one is `refers_to_ambiguous`.

Matters: connected groups over tier 1 links, then over tiers 1 and 2, then over tiers 1 to 3, each numbered from the largest, so `link.py matter 1` prints the members of the largest tier 1 group with their dates and titles.

The weekly figure: for each ISO week of the later item's meeting, the count of tier 1 links, tier 2 links, tier 3 links, and the cases counted as not linked that name a pointer the city wrote (`held_over_ambiguous`, `held_over_unresolved`, `refers_to_ambiguous`). The report gives the median and the largest week for each, so the number a person would have had to look at can be read off under whichever rules Milestone 3 freezes.

The draw (`link.py sample`). Pairs are ordered by the MD5 of `<salt>:<lower id>-<higher id>`, with the salt `2026-12-20` unless another is passed. Tier 1 takes the first 20 pairs of each method in that order and then fills to 60 from the rest in that order; tiers 2 and 3 take the first 60 (ten more than the 50 required, to replace pairs graded `unreadable`). The unlinked sample is a sampling device and not a linking rule: a rare word is a run of five or more letters or digits that occurs in the text of at most five items of the export; the candidates are pairs of items at different council meetings no more than 90 days apart, with no link of any tier and no `related` row, neither flagged as a copy, that share at least three rare words; the first 60 in the MD5 order are drawn.

The grades files. One JSON object per line with the keys `a` and `b` (item ids, lower first), `tier`, `method`, `evidence` (what the prototype matched on), then, written by the grader, `verdict`, `quote_a`, `source_a`, `quote_b`, `source_b` and `note`. A verdict is `same_matter` (the two items are one piece of business at two stops, or one recalls, rescinds, amends or repeals the instrument the other enacted, or they share a case), `related` (one only cites the other), `different` (neither; siblings are different), `partial` (weed-lot batches sharing some cases and not all), or `unreadable` (the text needed is cut and no agenda text is on disk). A source is `item:<id>` (the stored title and description), `vote:<id>` (the vote's `raw_text`), `card:<id>` (the card's JSON), or `file:sources/agenda-<clip>.txt`. A quote is copied from its source, long enough to carry the fact, and `check_grades.py` finds it there after making every run of white space one space. For a proposed link, right is `same_matter` and wrong is `related` or `different`; `partial` and `unreadable` are reported beside them. For an unlinked pair, `same_matter` is a miss. `largest-matter.jsonl` uses the same keys with `a` the matter's earliest item and `b` the member being read.

The decision record. Written only when rules are frozen, in the four fields of `docs/decisions/DECISION_FORMAT.md`: the decision that a recall, rescission, amendment or repeal is the same matter as the instrument it changes and that an item which only cites another is related and never joins a matter, with whatever the grading showed about items sharing a case; the rationale naming the alternative (connected components of every link) and what the measurements showed it would merge. Its number is not fixed here. The session takes the lowest number above every one spent on `origin/main` after a fetch and on any open pull request at that moment (`D70`); at authoring the highest on `origin/main` was `0152` and pull request 215 was open. The same rule governs any new debt row id.

Revision note, 2026-12-21 UTC: first version, authored from the operator's approved outline and a scoping brief. Deliberately left out, so that a later reader does not take the silence for an oversight: committee links, PEP documents, parcels, contracts, matching by title similarity, any schema and any template (the operator's outline excludes them); tiers 4 and 5 of the research with its confidence bands, review queue and table design (the operator decided on a tier and a method name only, tiers 1 to 3 only); building a reader of enacted numbers or of HTML minutes under `src/` (the spike decides only whether "fix the record" must include them); reading the agenda PDF for archived clips in ingest, and widening `_ITEM_MARKER_RE` (both are "fix the record"; the spike measures); GitHub issue 216, the next section's heading stored at the end of a description (noted when met, not fixed); GitHub issue 62 and debt row `D137`, the leftover `event-` meeting rows (benchmark 3 touches one; it is recorded, not retired); items (b) to (i) of `D87` and the fix `D91` calls for (measurement only); the research's third-party and legal citations (not checked unless a frozen rule depends on one, and the README says so); the stale local `docket_db` (never evidence); committing fetched PDFs or the export (extracted text and grades are committed, PDFs and production rows are not); the macOS paths `docs/specs/operations.md` gives for the PostgreSQL 18 binaries and the Railway version in `GOALS.md` (doc-garden work); and any change to `docs/specs/`, since no behaviour changes.
