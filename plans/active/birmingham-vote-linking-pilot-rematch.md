# Birmingham vote linking, the pilot, part two: the passage reader mended and measured again, then each vote's own passage matched to the agenda's items on the local copy and measured against the operator's bar

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub files each Birmingham City Council vote under the agenda item it was on. A reading of production on 2026-12-27 found 3,983 of 10,520 votes with no item and about half of a sample of the existing links wrong, and the operator agreed an outline of six steps to mend it (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5). The expensive steps are 2 to 4: give every agenda item its full text, read every vote's own passage of the minutes, and match the two again. Before spending them on sixteen years, a pilot tries them on three years (2010, 2016, 2022) on a local copy. Part one of the pilot (`plans/active/birmingham-vote-linking-pilot.md`, seven milestones, all done) built the copy, gave the three years' items their text, and built a reader of a vote's own passage. The operator then checked 120 of the reader's readings by hand: 83 of the 90 in the by-year sample were right, the threshold was 86, and the operator ruled, in `docs/research/2026-12-28-vote-linking-pilot/operator-rulings-2026-12-28.md`: "Let the Section 7 proposals stand, mend the six failure modes in the minutes reader, and re-measure on a fresh sample drawn from the reserve quarter before running the rematch."

This plan is part two, and it does that, in that order. After it, these exist that do not exist now. The reader mended, with the kinds of miss the operator saw each pinned by a test on minutes the pilot is allowed to read. A second measurement of the reader, on votes of meetings no one has read, with the operator's ruling on it. If the reader passes: a matcher that compares each vote's own passage with the full text of its meeting's agenda items and writes proposed links to a file, each naming the method that found it, and nothing to any stored link; that matcher tuned on the meetings the pilot may read; and one final measurement on meetings never read by eye, against the operator's bar. And the close: what the pilot found, what steps 2, 3 and 4 inherit, and the debt row that hands it over rewritten.

The bar, set by the operator on 2026-12-27 and repeated in the rulings file ("97% overall, 95% per automated method"): of the proposed links at least 97% right overall and at least 95% for each automated method, and of 100 votes left unlinked or marked as having no item at most 5 that should have had a link.

Nothing in this plan writes to production, reads production, or changes what the daily matcher does. Everything is done on the local copy, in files under a run directory outside the repository, and in code that nothing in the daily path calls. What someone can see when it is done: `docs/research/2026-12-28-vote-linking-pilot/README.md` gains "What the pilot found, part two", with the reader's second score, the rematch's figures per method on the final sample, and the count of votes left for hand rulings; and `venv/bin/python scripts/vote_pilot.py rematch` prints those counts again from the same files.

## Progress

Nine milestones, each one fresh session. A completed entry is written as `- [x] (YYYY-MM-DD HH:MMZ) <text>` with the time the work was observed, never an estimate, and an entry's text is never reworded once written. Between milestones stand steps of the operator and of the directing session (the session that starts the milestone sessions); they are not entries here, and each is recorded in the Decision Log when it happens. As authored on 2026-12-28 (UTC), nothing has been executed.

- [x] (2026-12-28 18:40Z) M1: the mend, the two kinds that state something false. `read_passages` in `src/docket/analysis/vote_passage.py` no longer ties a floor motion or a motion on a named matter to the nearest earlier, different document, and no longer takes a vote's role from the declaration when the motion was something else; tests first, on tuning meetings only.
- [x] (2026-12-28 18:57Z) M2: the mend, the other kinds. A role the motion states is read where the declaration gives none; a motion to reconsider (and one to override a veto) is not read as procedural; a `The following Resolution was introduced` line and an item picked up from the table are seen; a heading number with a trailing underscore is read; a number printed after `as amended as follows:` is taken. The passages of the copy's votes are written again to new files, and the 17 rows the operator ruled wrong are shown by program to read as the minutes say.
- [ ] M3: `scripts/vote_pilot.py sample-held` draws the reader's second sample from the reserve class only, as a blind sheet that holds none of the reader's values and a keyed file that does, and `compare-sample` sets a reading against the keyed file; the sample is drawn, and the session prints counts and opens no row.
- [ ] M4: the second reading. A session that has not seen the reader's values reads every row of the reserve sample against the minutes, commits its own readings, and only then compares; `reserve-sample.tsv` holds a proposed verdict and a quotation for every row.
- [ ] M5: `propose_links` in a new module `src/docket/analysis/vote_item_match.py`, and `scripts/vote_pilot.py rematch`, `sample-links` and `compare-links`: each vote's unit, by the full text of its documents, is set against the full text of its meeting's non-heading items, and proposed links are written to a file with the method of each; run over the tuning meetings, with figures per method and per year, and a tuning sample drawn.
- [ ] M6: the tuning reading. The tuning sample of proposed links and of votes left without one is read blind, compared, and the rules are mended, tests first, until the session has no further mend to make; the sample's score before and after is recorded with a proposed verdict for every row.
- [ ] M7: the rules are fixed at a named commit; the rematch is run over all three years; the final sample is drawn from the held_out class only, by program, and the session prints counts and opens no row.
- [ ] M8: the final reading. A session that has seen no proposed link reads every row of the final sample against the minutes and the agenda, commits its own readings, and only then compares; `final-sample.tsv` holds a proposed verdict for every row and the README holds the figures the bar is measured by.
- [ ] M9: the close. The README's "What the pilot found, part two"; what steps 2, 3 and 4 inherit; `docs/specs/votes.md` and `docs/specs/item-text.md`; the decisions; debt row `D269` rewritten or cleared and the rows this work passes each given a dated line.

## Surprises & Discoveries

As authored on 2026-12-28 (UTC), nothing has been executed. The entries below are the author's, made while writing the plan; every figure in them was produced by scripts the author did not commit (they are under the author's scratch directory and are not evidence a later session can open), over the files of `$RUN` and nothing else. Each is labelled, and each is reproduced by a milestone with committed code before anything rests on it.

- Observation (author): a trial of the mended rules of Interfaces and Dependencies, run over the 60 tuning minutes, changes 41 of the 741 readings of `$RUN/out/passages-tuning.jsonl` in the five judged fields (role 16, opens a document 16, unit 21, number 18; by year 15 of 2010, 23 of 2016, 3 of 2022). All 17 rows the operator ruled wrong come to read as the M6 session of part one read them (`passage-sample-own-readings.tsv`); none of the 103 rows ruled right changes; no reading of the three fixtures 478, 985 and 1602 changes.
  Evidence: the author's trial. Role totals, old to new: adoption 481 to 481, unanimous_consent 168 to 169, consent_block 60 to 60, amend 9 to 13, defer 8 to 11, procedural 6 to 5, unknown 9 to 0, reconsider 0 to 2; opens a document 532 to 548; with a number 446 to 464; no unit 6 to 5. M2 reproduces this count with the committed reader and says where it differs.
- Observation (author): the tuning minutes hold two forms the README's six kinds do not name. A number can be printed only after the motion, as `to adopt the resolution as amended as follows:` and then the heading (the README and `D269` name this one as a further mend; the trial finds seven such votes in tuning: numbers 177-10, 70-16, 304-16, 305-16, 1474-10, 1475-10, 1476-10). And a document can be introduced by `The following item was picked up from the table:` and then its heading (three lines in tuning, clips 1579 twice and 1601 once), which the reader does not see as an introduction.
  Evidence: a count of every line beginning `The following` in the 60 tuning minutes: `resolution was` 334, `ordinance was` 105, `resolutions and` 60, `ordinance which` 24, `resolution which` 22, `Resolution was` 6, `item was` 3, `items were` 3 (two `read by the City Clerk` in clip 1532, one `tabled` in clip 1579). Both forms are in M2.
- Observation (author): the second kind of miss (a role taken from the declaration when the motion was something else) has more instances in tuning than the sample's two. Setting the declaration's role beside the kind of the motion over the 741 tuning votes: the declaration says adoption where the motion was to amend 3 times, to defer once, and to go into executive session once. Votes 5209 and 5215 of clip 1010 are two of them and were not in the sample.
  Evidence: the author's cross-table (declaration, motion): (adoption, adoption) 462; (unanimous_consent, unanimous_consent) 168; (consent_block, adoption) 60; (adoption, none read) 16; (defer, defer) 8; (amend, amend) 7; (unknown, adoption) 5; (procedural, procedural) 4; (adoption, amend) 3; (unknown, defer) 2; (amend, none) 2; (procedural, reconsider) 2; (unknown, amend) 1; (adoption, procedural) 1; (unknown, unanimous_consent) 1; (adoption, defer) 1.
- Observation (author): the vocabulary of `votes.vote_role` (migration 053) has no value for a motion to override a veto. Row 117 of part one's sample (vote 5434, clip 992) is such a vote; it was ruled wrong for its number, its opening and its unit, not its role, and the M6 session called `procedural` "the nearest". The mend reads it `reconsider` (Open questions, 2).
- Observation (author): by count only, over `$RUN/out/passages-held.jsonl`, with no line of it opened by eye. The reserve class holds 333 paired votes in 31 meetings: 47, 155, 131 for 2010, 2016, 2022, in 5, 12, 14 meetings (the five of 2010 hold 2, 7, 10, 12 and 16). By the sample's rule of what is rare, with the reader as it stands, 18 are rare (3, 10, 5); with the trial's mended rules, 17 (3, 9, 5). The held_out class holds 396 paired votes in 31 meetings: 93, 195, 108 in 8, 11, 12 meetings; rare 25 by either reader (11, 14, 0 as it stands). The trial changes 6 of the 333 reserve readings and 14 of the 396 held_out readings; the author saw those two counts and their split by field, and no reading.
- Observation (author): drawing 30 votes a year from reserve by the lowest md5 of `passage-sample-2:<vote id>` touches 4 of 5, 11 of 12 and 11 of 14 meetings; adding every rare vote leaves 1 meeting with 2 paired votes (2010), none (2016) and 3 meetings with 18 paired votes (2022) with no sampled row. Drawing whole meetings instead (in md5 order of `passage-sample-2-meeting:<clip>` until a year has 30 votes) uses 3, 3 and 5 meetings holding 38, 35 and 40 votes, of which 1, 1 and 0 are rare, and leaves 2, 9 and 9 meetings with 9, 120 and 91 paired votes unread. These figures use the rare rule over the reader as it stands; M3 prints them for the mended reader.
- Observation (author): the vote side's own number is never in the meeting's items. Of 442 non-consent units of the tuning meetings whose opening vote has a number, the number stands in the text of no item of its meeting in all 442. The agenda does not print the number a resolution is given at adoption, as part one found; the rematch cannot use a vote's own number as an anchor within its meeting.
- Observation (author): anchors exist for about four units in ten. Of 467 non-consent units of the 59 tuning meetings that have both paired votes and items, a token of the unit's opening passage that stands in exactly one item of the meeting names one item for 193 (34 of 140 in 2010, 98 of 195 in 2016, 61 of 132 in 2022), two or more items for 2, and none for 272. By token, of the 193: a dollar amount with cents 129, a planning case number 55, an earlier resolution or ordinance number the item cites 7, an amount and a cited number together 2. Where such a unit has an active stored link, the anchor names the linked item for 76 units and another item for 19; the author read none of the 19 and does not say which side is right.
  Evidence: the author's script, over `passages-tuning.jsonl` (the `text` of each unit's opening vote, which is cut for consent agendas only) and `items-tuning.jsonl` (title and description, rows of one printed number joined). The token patterns were the author's first guess and not tuned.
- Observation (author): the words agree with the anchors. Scoring each item of the meeting by the share of its words, weighted by rarity within the meeting's items, that the unit's passage holds: for the 193 anchored units the top item is the anchored item for 183; asking a score of at least 0.5 and a lead of at least 0.15 over the second item, 153 name the anchored item and 1 names another. Of the 274 units with no single anchor, 116 pass that score and lead (43, 39, 34 by year). An anchor is not the truth; this says only that two signals agree, and that a text method could propose a link for a further quarter of the units. Whether those are right is what M6 measures.
- Observation (author): one tuning meeting with paired votes (clip 985, 8 votes) has no line in `items-tuning.jsonl`; 14 tuning meetings with items have no paired vote. On the copy the three years hold 1,551 stored votes, every one of source `minutes_text` (405, 706, 440), of which 639 have an active link (74, 340, 225) and 2 a `no_item_reason`; 1,470 are paired with a passage (741 tuning, 396 held_out, 333 reserve), and the 81 that are not are the 78 votes of the four twin meetings and 3 not found in their minutes.
  Evidence: the author's read-only count on `docket_pilot_votes` under `default_transaction_read_only=on`, and part one's M5 figures.
- Observation (author): `sample_passages` in `src/docket/services/vote_pilot.py` raises on any line that is not of a tuning meeting, so the reserve sample needs a command of its own; and its sheet carries the reader's values beside the passage, so it cannot serve a reading that must not see them.
- Observation (M1 session, 2026-12-28): after M1 alone the reader changes 17 of the 741 tuning readings in the five judged fields: unit 14, opens a document 9, role 5, number 0, declared result 0; by year 6 of 2010, 9 of 2016, 2 of 2022; by clip 447 one, 448 one, 451 one, 467 one, 468 two, 944 four, 984 two, 1010 three, 1579 two. The author's 41 is for both mends and is M2's to reproduce. Roles over the 741 lines, part one's file to now: adoption 481 to 476, amend 9 to 12, defer 8 to 9, procedural 6 to 7, unknown 9 to 9, unanimous_consent 168 and consent_block 60 unchanged. Of part one's 120 sample rows, the 103 the operator ruled right are unchanged (103 of 103) and 7 of the 17 ruled wrong changed (rows 16, 19, 51, 60, 93, 96, 115); the other ten wait on M2.
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/part-two/m1-figures.txt`, the output of the three scripts of `part-two/m1-scripts/` (`01-read-tuning.sh`, `02-changed-readings.py --each`, `03-sample-rows.py`). The session read each of the 17 changed readings against its passage; the notes below say which are not yet what the minutes give.
- Observation (M1 session): `read` over the 60 tuning clips, the line of Concrete Steps, before the mend and after (`texts=60 votes=743` both times: the parser reads 743 votes in the 60 texts, of which 741 are paired with a stored vote). Opens a document 532 to 541; with a number 446 to 446; motion 724 to 727 (the three `called for the vote on` votes); takes an earlier vote's unit 205 to 195; no unit 6 to 7; units 532 to 541, with more than one vote 187 to 186; roles adoption 483 to 478, amend 9 to 12, defer 8 to 9, procedural 6 to 7, the others unchanged (consent_block 60, unanimous_consent 168, unknown 9, reconsider 0, substitute 0). Declared 742, declared result 740, caption 472 and the passage lengths are the same before and after.
  Evidence: `m1-figures.txt` holds the run after; the run before was made with `src/` as at `139b624` and is recorded here only.
- Observation (M1 session): one reading the plan expects after M1 waits on M2. Clip 944 index 20 (the motion `to reconsider Item No. 39`, declared `the motion to be reconsider adopted`) is `procedural` by its declaration, so after M1 it has unit -1, not 15; M2's rule (the motion's kind where the declaration is `procedural`) makes it `reconsider`, and the named title then reaches unit 15. Indices 18, 19 and 21 are unit 15 after M1 and index 18 is `amend`, as the plan says. Every other reading the Plan of Work states for M1 was observed as stated (clips 467, 468, 470, 944, 1010) and is asserted in `MEND_READINGS` of `tests/unit/test_vote_passage.py`; the roles of clip 468 indices 18 and 19 are `defer` after M1, from their declarations.
- Observation (M1 session): three votes whose introduction line the reader does not see until M2 already open their own matter after M1, by the title named before the motion. Clip 984 indices 9 and 10 (`The following Resolution was introduced`, capital R) and clip 1579 index 13 (`The following item was picked up from the table:`): each span holds `a resolution` or `an ordinance` and words after it that no earlier vote's passage holds, so each opens its own matter and is its own unit, which is what the minutes give; their numbers (1204-16, 1205-16, 22-122) are still not read. Clip 984 index 8 (Resolution 1203-16, the same capital R) names no such title and still takes unit 4, and clip 1579 index 14 (Resolution 1455-22, picked up from the table) goes from unit 11 to unit 13: both were wrong before M1 and are wrong after it, and both are M2's introduction-line mend. Clip 448 index 12, which was in no sample, is a floor motion to refer a named resolution and now opens its own matter.
  Evidence: the `--each` lines of `m1-figures.txt` and the passages of those votes in the tuning minutes.
- Observation (M1 session): the author's cross-table of declaration and motion sums to 743, the votes the parser reads, not the 741 paired lines. Over the 741 lines the committed reader gives: (adoption, adoption) 462; (unanimous_consent, unanimous_consent) 168; (consent_block, adoption) 59; (adoption, none) 14; (defer, defer) 8; (amend, amend) 7; (unknown, adoption) 5; (procedural, procedural) 4; (adoption, amend) 3; (amend, none) 2; (procedural, reconsider) 2; (unknown, defer) 2; (adoption, defer) 1; (adoption, procedural) 1; (consent_block, none) 1; (unknown, amend) 1; (unknown, unanimous_consent) 1. The cells that M1 acts on are the author's: (adoption, amend) 3, (adoption, defer) 1, (adoption, procedural) 1, five roles changed. The one cell that differs in kind is (consent_block, none) 1 where the author has (consent_block, adoption) 60: in clip 466 the consent agenda's passage prints `the following resolution:` inside a document, 69,236 characters in and before any motion, so by the rule as Interfaces states it (the limit is the first such words of the passage) there is no clause. The role of a consent vote is the declaration's, so no reading depends on it; it is the only one of the 14 tuning passages with such words where motion words stand only after them. M2 should know that a non-consent vote of that shape would have no kind.
  Evidence: the last line of `02-changed-readings.py` in `m1-figures.txt`; the count of 14 and the clip were printed by a scratch script of the session and are not committed.
- Observation (M1 session): in the tuning minutes the `application` clause of the role rule never decides anything. Six declarations hold the word (the denial form); in each the motion is `to approve the application`, which has no kind, so the declaration's role would stand without the clause. The clause is pinned by constructed cases only (a substitute motion to refer the application, a motion to table it).
- Observation (M1 session): four removals survived the first run of the removal check and were pinned by assertions added after the commit that holds the tests failing (`0dc41b3`): that the limit is the first such words of the passage (the document in `test_the_words_before_a_printed_document_hold_the_motion_or_there_is_none` now says `moved` between two such words); that `unanimous consent` counts only before `be` (a case `made a motion, unanimous consent having been previously granted, to adopt the resolution`); that a title ends at `and upon the roll` (the opening vote of `test_where_a_title_ends` no longer prints those words after its own title, which had let the key keep `and`); and that digits are part of a key (`test_the_digits_of_a_title_are_part_of_its_key`). Also added after `0dc41b3`, before the first run, to pin rules the 107 cases left free: `test_a_title_of_fewer_than_20_letters_and_digits_is_none` (19 and 20), `test_of_two_earlier_votes_that_hold_a_title_the_nearer_is_taken`, a second title in the motion of `test_a_motion_that_names_a_matter_an_earlier_vote_holds_is_of_that_votes_unit`, and a quoted title with an inner quotation and a line end in `test_the_kind_of_a_motion`. The two files hold 249 cases, 111 of them new.
- Observation (M2 session, 2026-12-28): with both mends the reader changes 41 of the 741 tuning readings in the five judged fields against part one's file: unit 21, number 18, opens a document 16, role 16; by year 15 of 2010, 23 of 2016, 3 of 2022; by clip 437 one, 447 one, 448 two, 451 one, 467 one, 468 three, 470 three, 483 three, 936 one, 944 ten, 984 six, 992 one, 1005 two, 1010 three, 1579 two, 1601 one. Every one of these counts is the author's (41; role 16, opens 16, unit 21, number 18; 15, 23, 3; and the per-clip list of Artifacts and Notes). Roles over the 741 lines, part one's file to now: adoption 481 to 481, unanimous_consent 168 to 169, consent_block 60 to 60, amend 9 to 13, defer 8 to 11, procedural 6 to 5, unknown 9 to 0, reconsider 0 to 2; opens a document 548; with a number 464; no unit 5: the author's again. `read` over the 60 tuning texts prints `texts=60 votes=743`, `opens a document=548 with a number=464 motion=727 caption=481`, `takes an earlier vote's unit=190 no unit=5`, roles `adoption=483 amend=13 consent_block=60 defer=11 procedural=5 reconsider=2 substitute=0 unanimous_consent=169 unknown=0`, `units=548 with more than one vote=183`.
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/part-two/m2-figures.txt`, the output of the five scripts of `part-two/m2-scripts/`. The session read each of the 41 `--each` lines against its passage (the 24 that M1 had not changed, and M1's 17 again where M2 changed them further) and judges every one what the minutes give; it mended nothing beyond the rules the plan states. The seven numbers after `as amended as follows:` are the author's seven (177-10, 70-16, 304-16, 305-16, 1474-10, 1475-10, 1476-10; clips 448, 936, 944 twice, 483 three times).
- Observation (M2 session): of the 17 rows the operator ruled wrong, 16 read as the M6 session's own readings in all five fields, not the 17 the plan expects; all 17 do in every field the row was ruled wrong for; and the 103 rows ruled right are unchanged (103 of 103). The one row is 117 (vote 5434, clip 992 index 3), in its role alone: the own reading is `procedural` and the reader gives `reconsider`. The minutes print `Councilmember Austin made a motion which was seconded by Councilmember Lundy and adopted to override the Mayor’s Veto of Resolution No. 1515-16.` and declare `the motion to override the Veto or Resolution No. 1515-16 adopted`. The own reading's note is "a vote to override the veto of Resolution No. 1515-16; no value of the role says so, procedural is the nearest"; the operator ruled the row wrong for its number, its opening and its unit, not its role; and this plan reads such a motion `reconsider` (M2 under Plan of Work, Open question 2, and the expected reading `clip 992 index 3 opens, 1515-16, reconsider`). So the author's sentence that all 17 "come to read as the M6 session of part one read them" and the plan's own rule for a veto cannot both hold for row 117; the reader follows the rule, and the program prints the count as it is.
  Evidence: `m2-figures.txt`, the lines of `03-sample-rows.py` (the reader over the minutes) and of `05-out2-figures.py` (the lines of `$RUN/out2/passages-tuning.jsonl`): `16 of 17 equal the own readings in five fields`, `17 of 17 equal the own readings in every field the row was ruled wrong for`, `103 of 103 unchanged`, both times.
- Observation (M2 session): the held file, by count only, with no line of it opened by eye. `$RUN/out2/passages-held.jsonl` has 729 lines, 396 of class held_out (93, 195, 108 for 2010, 2016, 2022, in 8, 11, 12 meetings) and 333 of class reserve (47, 155, 131 in 5, 12, 14 meetings), the same vote ids and the same paired index on every line as part one's file. Changed readings against part one's file: held_out 17 (unit 7, number 6, opens a document 6, role 6; by year 5, 12, 0); reserve 6 (unit 3, number 2, opens a document 2, role 2; by year 1, 5, 0). The author's trial gave 14 for held_out and 6 for reserve: reserve agrees and held_out differs by three. Roles, part one's file to now: held_out adoption 275 to 273, unanimous_consent 72, consent_block 31, amend 7 to 11, defer 7, procedural 3 to 2, unknown 1 to 0; reserve adoption 222 to 223, unanimous_consent 70, consent_block 31, unknown 4 to 2, procedural 3 to 4, amend 2, defer 1. Rare by part one's rule: reserve 18 (3, 10, 5) to 17 (3, 9, 5), the author's figures; held_out 25 (11, 14, 0) to 27 (10, 17, 0), where the author has 25 by either reader.
  Which is right for held_out cannot be said from the tuning minutes: in tuning the committed reader and the author's trial agree in every count, so tuning holds no vote on which they differ, and the session opened no held line and ran no other form of a rule over a held file to find the three, because a rule chosen from a count of held meetings would no longer be measured blind on them. What is known is where the committed rules are written otherwise than the trial's: the four of M1's Decision Log entry, and M2's (Decision Log). One form the session can name from a constructed text and not from any minutes: where a document is printed after the motion with none of the clause's limit words before it, its heading line stands in the motion clause, and M1's pattern for a named number, which ignores case, reads `RESOLUTION NO. 304-16` there as a number the motion names; the vote then opens its own matter (M1) and since M2 has that number. No tuning vote is read so: of the 741, the only one that opens a document with a number and no introduction line is clip 992 index 3. Whether a held meeting holds such a vote is not known.
  Evidence: `m2-figures.txt`, the lines of `05-out2-figures.py` and the printed lines of the `passages` run (`all: roles: adoption=977 amend=26 consent_block=122 defer=19 procedural=11 reconsider=2 substitute=0 unanimous_consent=311 unknown=2`).
- Observation (M2 session): the mend reaches votes beyond the 17 rows and beyond the forms the plan names by clip. `The following Resolution was introduced`, with a capital R, stands six times in clip 984 (indices 5 to 10, Resolutions 1200-16 to 1205-16), not twice: before M1 all six were tied to Ordinance 16-129. `The following item was picked up from the table:` stands once in clip 1601 (index 5, Resolution 1838-22) besides the two of clip 1579. Clip 1005 index 4 (Ordinance 16-218) is a motion for unanimous consent after which no declaration is printed at all; its role was `unknown` and is now `unanimous_consent`, with no declared result. Clip 437 index 3, declared `the motion NOT adopted due to a tie vote`, is `amend` by its motion `moved to amend the agreement`.
- Observation (M2 session): the first of the three old fixtures prints an underscored heading. In clip 478 the consent agenda's passage holds `RESOLUTION NO. 1273-10_`, so the consent vote's heading numbers are 23 where 22 were read; it has no number of its own, and no judged field of any vote of clips 478, 985 or 1602 changes (`PILOT_MINUTES` and its test are unedited and pass). The author's "no reading of the three fixtures 478, 985 and 1602 changes" holds for the five fields; the old assertion of 22 headings was edited.
- Observation (M2 session): the five rows of the copy's state that part one's `m5-scripts/01-passages.sh` compares before and after come from a `UNION ALL` with no order, and PostgreSQL gave them in two orders in two runs of this session: a first run of `04-passages.sh` printed `the copy is as it was` and a second printed `differ: byte 91, line 3` with the same five counts and hashes in another order. `04-passages.sh` now sorts the rows; the run recorded in `m2-figures.txt` prints `the copy is as it was`. Nothing was written to the copy: the session's commands ran under `default_transaction_read_only=on`. One line of the first draft of that script, removed before the recorded run, asked the copy for a temporary table to show the refusal, and was refused (`ERROR:  cannot execute CREATE TABLE in a read-only transaction`).
- Observation (M2 session): the tests committed failing (`f67649a`) and the mend. Before: `44 failed, 255 passed`; after, the same line: `299 passed`. The 299 are the 249 of M1 and 50 added.

## Decision Log

As authored on 2026-12-28 (UTC), nothing has been executed. The entries below are the author's.

- Decision (author): the mend is two milestones, the two kinds that state something false first.
  Rationale: the operator's ruling: "Among the six failure modes, the 5 'wrong document' errors and 2 'motion taken from declaration' errors actively produce false records. Ensure the mend specifically tightens how floor motions and Executive Session motions are prevented from attaching to the nearest prior resolution." A milestone of its own makes that a thing the directing session can verify before the rest is built.
- Decision (author): the second measurement of the reader draws from the reserve class only, 30 votes a year by the lowest md5 of `passage-sample-2:<vote id>` and every rare vote reserve holds, and the reserve class is then spent: no later sample is drawn from it.
  Rationale: the operator's ruling: "the re-measurement sample must come strictly from the untouched reserve quarter (not the tuning half or previously seen held-out quarter) so the 86/90 verification remains genuinely blind." Thirty a year is part one's stratum and the threshold's denominator. Reserve has 17 or 18 rare votes, not part one's 30, so the rare stratum is all there are. The author's count is that this leaves about 4 meetings and 20 votes without a sampled row, too few to measure anything, so the plan calls the class spent and does not pretend to a remainder. The other design, whole meetings, would leave 20 meetings unread but only 9 votes of 2010 and puts the 90 rows in 11 meetings; it is Open question 1.
- Decision (author): the rematch's final measurement draws from the held_out class only, and nothing before M8 reads a row of a held_out meeting.
  Rationale: decision `0165` holds the class out for this. Part one's records say what has been read of it: no session read a row of any held_out or reserve meeting; part one's sample was drawn from tuning meetings; the one exception is that part one's author read, of the agendas of clips 952 and 1572 (both held_out), the item count, the headings found and the first item's title. Clip 952 is one of the four twin meetings and is in no file; clip 1572 is left out of the final sample's meetings for that reason (M7). The rulings file speaks of a "previously seen held-out quarter"; the records do not bear that out, and Open question 3 asks the operator to confirm the class.
- Decision (author): the threshold of the second measurement is part one's: at least 86 of the 90 rows of the year stratum right by the operator's column, a row right when the role, the declared result, the number or its absence, whether the vote opens a document, and the unit are each what the minutes say. The rare stratum is reported and does not gate.
- Decision (author): a session that reads a sample reads it blind and commits its own readings before it runs the comparison. The blind sheet holds no value of the program under test and no stratum; the keyed file is not opened until the readings are committed, and the commit's hash is the proof of the order.
  Rationale: the brief of this plan asks for "a session that has not seen the reader's values". Part one's M6 did this by a view of its own making; here it is a command, so that the order can be checked from the history.
- Decision (author): the rematch reads the minutes through `read_passages` and takes each unit's whole text, and reads the items from the item files; it never reads the 400-character caption and never the cut text the passages file keeps for consent agendas.
  Rationale: the operator's ruling on the caption: "Fine for display, provided the Step 4 rematch compares against the full document text rather than the 400-character caption so trailing case numbers are not truncated."
- Decision (author): the rematch needs no database. Its inputs are the minutes cache, the item files and the passages files (which pair each stored vote with the vote its minutes print and carry its stored active links); its output is a file. It therefore cannot write a stored link.
- Decision (author): the new module is `src/docket/analysis/vote_item_match.py`, not a name with `rematch` in it.
  Rationale: `src/docket/services/vote_rematch.py` exists and is the near-cue rematch of video votes, a part of production's tooling; a second `rematch` module would be read as that one.
- Decision (author): decision numbers and debt row ids are not fixed in this plan. M9 takes, for each, the lowest number above every one spent on `origin/main` and on every open pull request at the time (row `D70` in `docs/DEBT.md` is why), and says which it took.
- Decision (author): no milestone moves this plan to `plans/completed/` or writes the closing retrospective; that is the directing session's, after the operator's last word.
- Decision (M1 session): the starting run of `./tools/verify` was not made; the baseline is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs from that tree. Work in flight names `bee53ea` (`5604 passed, 5 skipped, 4 xfailed` and `1233 passed`, all 7 checks). At `139b624`, before any edit, `git status --short` printed nothing and `git diff --stat bee53ea HEAD -- . ':(exclude)plans'` printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M1 session): a vote that opens its own matter (a motion naming a matter no earlier vote holds) has `opens_document` true and its own index as unit, and no introduction, heading numbers, number or caption; its passage begins where its span does. The number a motion names (`Resolution No. 1515-16`) is used in M1 only to find the unit and is not yet the vote's `number`.
  Rationale: M1's scope is `vote_passage.py` alone, and `src/docket/services/vote_pilot.py` reads `passage.heading_numbers[-1]` whenever `passage.number` is set (in `read_texts` and in `_count_reading`), so a number with no heading would raise there. The plan's M1 readings ask for no number on such a vote (clip 468 indices 18 and 19); the one reading that needs it, clip 992 index 3 (`opens, 1515-16`), is M2's, whose scope includes that file. M2 must mend those two lines of the service, or give such a vote its named number as a heading number, when it gives it the number.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M1 session): `VotePassage.motion_kind` is added in M1, and `called for the vote on` is added to the one pattern of motion words, so `motion_text` reads those sentences too.
  Rationale: Interfaces dates the field `after M2`, but M1's role rule needs the kind and its tests assert it. The plan lists `called for the vote on` as motion words without saying for which reading; one pattern keeps `motion_text` and the motion clause on the same sentence. The count of votes with a motion over the 60 tuning texts goes from 724 to 727 and no existing test changed.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M1 session): four rules are written otherwise than Interfaces has them, with the same readings on every tuning vote the session compared. (1) The title pattern has no optional opening quotation mark before `a resolution`: the key is taken from the words after the title, so the mark changed nothing. (2) The title's end at `which motion` and at `and upon the roll` has no optional comma: punctuation is no part of a key. (3) The role rule is `the declaration reads as an adoption, the motion has a kind, and the declaration does not say application`; with an adoption motion that gives `adoption`, which is the same reading as the author's `m is not adoption`. (4) The named number is `Resolution No.` or `Ordinance No.`, in either case, then digits, a hyphen, and digits or capitals, as the headings print them (`1515-16`, `2065-G`).
  Rationale: each removed clause was one no test could tell from its absence, and the removal check asks that every clause be pinned or explained.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M1 session): where Interfaces leaves the named matter open, it is read so. The key is the first title of the motion clause that has at least 20 letters and digits; failing any, the last such title of the span before the clause. A vote with no motion words names nothing and is of the current matter. In the search for the earlier vote, the consent agenda's vote is passed over, a vote with no unit that opened no document is passed over, a procedural vote that opened a document stands for its own index, and otherwise the unit taken is the found vote's unit, not its index. A vote whose span holds an introduction line is the current matter from then on, a procedural one included, as the reader had it before.
  Rationale: clip 944 index 18 moves `to amend the item changing it from a resolution to an ordinance`, where the words after `a resolution` are too few to be a title and the item is named in the sentence before; clip 1010 index 6 names a title that indices 4 and 5 both hold, and its unit is 4, theirs. The existing test of a document opened in a procedural vote's passage requires the last clause.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M1 session): the scripts that produced M1's counts are committed under `docs/research/2026-12-28-vote-linking-pilot/part-two/m1-scripts/` with their output as `part-two/m1-figures.txt`, the shape the plan gives M2.
  Rationale: the plan asks M1 to record the totals and the count of changed readings by program, and says of the author's own figures that scripts not committed are not evidence a later session can open.
  Date/Author: 2026-12-28, the M1 session.
- Decision (M2 session): the starting run of `./tools/verify` was not made; the baseline is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs from that tree. M1's last Observed paragraph names `1de1899` (second run, `verify: all 7 checks passed in 110s.`, `5715 passed, 5 skipped, 4 xfailed` and `1233 passed`). At `9192e26`, before any edit, `git status --short` printed nothing and `git diff --stat 1de1899 HEAD -- . ':(exclude)plans'` printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-28, the M2 session.
- Decision (M2 session): ten cases the two test files held before M2 are edited, in the commit that holds the new tests failing, because M2's rules change what they assert; none is deleted.
  Rationale: in `tests/unit/test_vote_passage.py`: six rows of `test_the_role_and_the_result_are_the_declarations` (the two `procedural` declarations and the four `unknown` ones) asserted the declaration's role on a vote moved `its adoption`, which M2 reads as an adoption, so they move unchanged to a new test of a vote with no motion printed, where the declaration's role still stands; `test_a_declaration_of_more_than_300_characters_is_not_read`, `test_a_tally_with_no_declaration_before_the_next_tally` and `test_a_declaration_is_looked_for_in_the_400_characters_after_the_tally` asserted `unknown` where nothing was declared and a motion was printed, and now assert the motion's role; `test_a_named_number_is_of_the_vote_whose_headings_hold_it` asserted that a vote opening its own matter by a named number has no number (its comment said M2 gives it); `test_the_numbers_of_clip_478` asserted 22 headings in the consent agenda's passage, which prints `RESOLUTION NO. 1273-10_`, now the 23rd read. In `tests/services/test_vote_pilot.py`: the role counts and printed role lines of five cases whose constructed minutes hold a vote with a motion and no declaration (`BUILT`, `ROLES_2016`, the reserve vote of the constructed clip 953, and the two scripts' printed lines, with `unknown 11.1%` and `6.2% of the paired` becoming `0.0%`). No judged field of a vote of the three first fixtures (478, 985, 1602) changes: `PILOT_MINUTES` and its test are not edited.
  Date/Author: 2026-12-28, the M2 session.
- Decision (M2 session): a vote that has a number holds it among its heading numbers, and `src/docket/services/vote_pilot.py` is not changed. The vote that opens its own matter by a number its motion names (`Resolution No. 1515-16`) has that number as its `number` and as its one heading number; the vote whose number is printed after `as amended as follows:` has the headings after those words as its heading numbers and the first of them as its `number`.
  Rationale: M1's entry handed M2 the choice: mend the two lines of the service that read `heading_numbers[-1]` whenever a number is set, or give such a vote its number as a heading number. The second needs no change outside `vote_passage.py`, keeps the service's count of first and last headings meaningful, and lets a later motion that names the number reach the vote by the rule M1 wrote (`a later motion to reconsider Resolution No. 55-15` in `test_a_motion_to_override_a_veto_opens_the_matter_whose_number_it_names`). `test_a_vote_with_a_number_holds_it_among_its_heading_numbers` and the service's `test_read_texts_counts_a_number_no_introduced_document_gives` pin it. `git diff --stat 9192e26 -- src scripts` names `vote_passage.py` alone.
  Date/Author: 2026-12-28, the M2 session.
- Decision (M2 session): the rules as written, where Interfaces leaves room. (1) The role: where the motion has a kind, the role is the motion's when the declaration's role is `unknown` or `procedural`, or is `adoption` and the declaration does not say `application`; one condition, M1's and M2's together. (2) The number after the motion is read after the first `as amended as follows:` of the passage only, not after `the following resolution:`, as the plan states it; it is read only for a vote that opens nothing, after the unit is settled. (3) The underscore is taken out of what is passed to `heading_numbers` only: the passage, the caption and every offset keep the minutes' own words. (4) The introduction line is the plan's pattern as given: the noun in either case, `item was` and `items were` in small letters only.
  Rationale: each is the smallest reading that gives the plan's expected readings, and each clause is pinned by the removal check or left as the plan gives it.
  Date/Author: 2026-12-28, the M2 session.
- Decision (M2 session): row 117 is left `reconsider`, and the difference of three in held_out's changed readings is recorded and not pursued.
  Rationale: for row 117 the plan's rule for a veto (Open question 2's default) and its expectation of the own readings contradict each other in one field; the rule is the later and the explicit statement, the operator did not rule the role, and the acceptance allows a Surprises entry that quotes the minutes. For held_out, finding the three votes would need either a held line opened by eye or rules compared by their counts over held meetings; decision `0165` forbids the first and the second would make the final measurement less than blind. The directing session is told of both.
  Date/Author: 2026-12-28, the M2 session.
- Decision (M3 session): the starting run of `./tools/verify` was not made; the baseline is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs from that tree. M2's last Observed paragraph names `b00f575` (`verify: all 7 checks passed in 111s.`, `5765 passed, 5 skipped, 4 xfailed` and `1233 passed`). At `7529f9e`, before any edit, `git status --short` printed nothing and `git diff --stat b00f575 HEAD -- . ':(exclude)plans'` printed nothing. The closing run of the milestone is made.
  Date/Author: 2026-12-28, the M3 session.

## Outcomes & Retrospective

As authored on 2026-12-28 (UTC), nothing has been executed and there is no outcome to record. Each milestone adds a dated paragraph here when it lands. The closing entry is written by the directing session, not by M9.

M1, 2026-12-28. `read_passages` no longer states the two false things the operator named. A vote takes its role from its motion where the declaration says only that a document was adopted or not: in clip 1010 the failed motion to amend reads `amend`, `failed`, and the motion to go into Executive Session in clip 467 reads `procedural` with no unit. A vote with no document introduced before it is tied to the matter its motion names, to its own when no earlier vote holds that matter, and to the current matter when it names none, in place of the nearest earlier document. Over the 741 tuning votes 17 readings changed, none of them a row the operator ruled right; 7 of the 17 rows ruled wrong changed and ten wait on M2, as do clip 944 index 20 and the number of a vote that opens its own matter. What M2 inherits beyond its own list: the two lines of `src/docket/services/vote_pilot.py` that read `heading_numbers[-1]` whenever a number is set, and the shape of clip 466's consent passage, where the clause's limit stands before any motion. Lesson: the first run of the suite's teardown of the pilot-copy test can fail on a `DROP DATABASE ... WITH (FORCE)` it has no privilege to force; a second run passed with nothing changed.

M2, 2026-12-28. The reader's other kinds of miss are mended. A vote takes its role from its motion where the declaration names no kind (`the motion adopted`, `the original motion to approve the ordinance adopted`, a declaration that breaks off): no tuning vote is left `unknown`, where nine were. A motion to reconsider, and one to override a veto, is `reconsider` and is tied to the matter it names. `The following Resolution was introduced` and `The following item was picked up from the table:` open a document; a heading printed `ORDINANCE NO. 10-93_` gives its number; an adoption `as amended as follows:` takes the number printed after those words. With both mends 41 of the 741 tuning readings differ from part one's file, the author's figure in every split; the 103 sample rows ruled right are unchanged; the 17 ruled wrong now read as the M6 session's own readings in every field they were ruled wrong for, and 16 of the 17 in all five fields: row 117, the veto, is `reconsider` by this plan's rule where the own reading says `procedural`. The passages of the copy's 1,470 paired votes are written again to `$RUN/out2/` (741 tuning, 729 held), the same votes as part one's files. What M3 inherits: `$RUN/out2/passages-held.jsonl`, unopened; that the reader's changed readings over held_out are 17 by count where the author's trial had 14, unexplained and not pursued, while reserve's 6 and its rare count of 17 (3, 9, 5) are the author's; and the one form named under Surprises (a heading printed after a motion with no limit words is read as a number the motion names) that no tuning vote shows. Open question 2 now bears on a sample row: if the operator rules a veto `procedural`, row 117's role is wrong again and the reader's rule changes.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python service that collects city council meetings, their agenda items and their votes into PostgreSQL and shows them on a website. For Birmingham, Alabama, votes come from the clerk's minutes (a PDF turned to text; `src/docket/analysis/minutes_parser.py` finds each tally) and are stored in `votes`; agenda items are in `agenda_items`; a link between the two is a row of `vote_agenda_items`, active when `is_active` is true. The daily matcher (`src/docket/analysis/vote_matcher.py`, `match_all_unmatched`) writes those links. This plan does not touch it.

### The terms this plan uses

The copy: a PostgreSQL database on the operator's machine named `docket_pilot_votes`, holding Birmingham's meetings, items, votes and links of 2010, 2016 and 2022 as production had them on 2026-12-28, with part one's changes (step 1's heading links hidden, item text restored). `scripts/pilot_snapshot.py` made it and is the boundary: decision `0164`.

`$RUN`: the run directory, `/home/thinkdarrell/docket-pub-runs/vote-pilot`, outside the repository. It holds `minutes/` (one `minutes-<clip>.txt` per meeting), `agendas/`, `snapshot/`, `database-url`, and `out/` with part one's files: `items-tuning.jsonl` (3,641 lines) and `items-held.jsonl` (4,190: 2,025 held_out, 2,165 reserve), one line per agenda row with its text and section; `passages-tuning.jsonl` (741) and `passages-held.jsonl` (729), one line per stored vote paired with the vote its minutes print; `meetings.txt`; and three dumps of the copy, `copy-before-m2.dump`, `copy-after-hide.dump`, `copy-before-m3.dump`. This plan keeps all of it and writes its own files under `$RUN/out2/`.

A clip: a meeting, named by its Granicus id, which is `meetings.external_id`.

A class: every meeting is in one of three, by `int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 is `held_out`, 1 is `reserve`, 2 and 3 are `tuning` (`meeting_class` in `src/docket/services/pilot_snapshot.py`). Decision `0165`: a session may read the minutes, agenda and rows of tuning meetings freely; it reads a held_out or reserve meeting only as a named sample, and a class is spent once read. "Read by eye" means a session saw the words; a program that prints counts has not read.

A twin: one of four meetings (clips 453 and 454, both tuning; 952, held_out; 953, reserve) that share their minutes with another, debt row `D263`. Their 78 votes are in no passages file and in no sample.

A passage: the stretch of the minutes that belongs to one vote, from the introduction of its document, or the end of the vote before, to the presiding officer's declaration after its tally. `read_passages(text)` in `src/docket/analysis/vote_passage.py` returns one `VotePassage` per vote the parser finds, in order.

The five judged fields of a reading. `role`: one of the nine values of `ROLES` (adoption, unanimous_consent, amend, substitute, defer, reconsider, consent_block, procedural, unknown), which are the values migration 053 allows in `votes.vote_role`. `declared_result`: passed or failed, from the declaration (decision `0166`: a resolution of denial declared adopted is an adoption that passed). `number`: the resolution or ordinance number of the vote's document, when the vote opens one. `opens_document`: whether the vote's passage introduces a document. `unit`: the index of the vote whose document this vote acts on (its own index when it opens one; -1 for a procedural vote, which acts on none).

A unit: the votes that share a `unit` value, for instance a motion for unanimous consent and the adoption that follows it. A unit takes one agenda item.

A floor motion: a motion made with no document introduced before it, for instance to go into executive session or to refer a named matter to a committee.

The declaration: the sentence after the tally in which the presiding officer says what was decided. The motion: the sentence before the tally in which a member moves it.

A heading: an agenda row with no leading marker and no description (`is_heading` in `src/docket/analysis/agenda_match.py`); no vote is linked to one (decision `0161`). A non-heading item is every other row.

A merge group: agenda rows of one meeting that print the same item number and are one item of the agenda; the item files carry `printed_number`.

Blind: a reading made without sight of what the program under test said.

The directing session: the session that starts each milestone session, runs `tools/judge-milestone` before and after it, and records the operator's rulings. A milestone session does neither.

### What part one hands over

From `docs/research/2026-12-28-vote-linking-pilot/README.md` ("What the pilot found, part one", "For part two", "For steps 2 and 3") and `D269`:

The reader's six kinds of miss, with the rows of `passage-sample.tsv` the operator ruled wrong (16, 19, 20, 45, 51, 57, 60, 93, 96, 102, 103, 105, 111, 112, 113, 115, 117) and the reason for each in `m6-scripts/fill_verdicts.py`: a vote tied to the nearest earlier, different document; a role taken from the declaration when the motion was something else; a role left `unknown` though the motion states it; a motion to reconsider read as procedural; a `The following Resolution was introduced` line, with a capital R, not seen; a heading number followed by an underscore not read. And a seventh the README names: a number printed only after `to adopt the resolution as amended as follows:`.

The item side: the agenda does not print an item's own resolution number, so the number is not an anchor within a meeting; items cite earlier numbers. In the tuning meetings a dollar amount with cents stands in 628 of 1,232 items of 2010, 737 of 1,609 of 2016 and 397 of 800 of 2022, and is unique within its meeting for 588, 647 and 358; `Case No.` stands in 39, 41 and 24. One item can stand on several rows. 47 tuning rows have a section by number alone; `is_consent` and the section marker disagree on 14 rows; 2010's text was given on the item number alone for nine rows in ten, which the operator asked be verified before step 2 (that verification is step 2's, not this plan's).

The recovered numbers: where both exist the reader's number and the stored one agree 469 to 1, and the reader recovers 447 the store lacks. The operator: "This should be preserved and leveraged for cross-meeting matter linking" (`D273`). The proposed-links file of this plan carries each vote's number for that reason.

### What stays unread, stated plainly

Tuning (60 meetings with paired votes, 741 votes): read freely, by part one and by this plan's author.

Reserve (31 meetings, 333 paired votes): unread by eye as of authoring. M4 reads its sample of about 107 rows; after M4 the class is spent.

Held_out (31 meetings, 396 paired votes): unread by eye as of authoring, with the one exception recorded in the Decision Log (the agendas of clips 952 and 1572, by part one's author: item count, headings found, first item's title). M8 reads the final sample there and nowhere else. No milestone before M8 opens a line of `passages-held.jsonl`, `items-held.jsonl`, or the minutes or agenda of a held_out meeting; M2, M3, M5 and M7 run programs over them and print counts.

The author of this plan ran programs over the held files that printed counts only (Surprises), and the trial reader over the held minutes printing two counts of changed readings. No rule was chosen from those counts.

### What the code says

`src/docket/analysis/vote_passage.py`, as it stands at `0079372`. An introduction is a line matching `The following (?:resolution|ordinance)s?`, case-sensitive. A motion is found by `made a (substitute )?motion|moved`. The role and the result come from the declaration alone (`_role_and_result`). The unit of a vote that opens a document is itself; of one that does not, the nearest earlier vote that does; of a procedural vote, -1. Heading numbers come from `_HEADING_RE` and `heading_numbers` of `src/docket/analysis/vote_resolution_extractor.py`, which reject a trailing underscore. That extractor's `own_number` is under debt row `D255` and this plan does not edit the extractor: the underscore is mended in what `vote_passage.py` passes to it.

`src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py`: four commands, `items`, `read`, `passages`, `sample-passages`. `read` needs no database; `passages` reads the copy and writes the two passages files to `--out-dir`. Nothing under `src/docket` or `scripts/` other than `scripts/vote_pilot.py` and `src/docket/services/vote_pilot.py` imports `vote_passage` (the author's grep at `0079372`).

`src/docket/analysis/vote_matcher.py`: the daily matcher's text tiers are `_try_resolution_match`, `_try_item_number_match`, `_try_structured_fact_match`, `_try_keyword_match`, and `_match_consent_block` for the consent agenda. They read `votes.raw_text` and `match_context`, a window around the tally, not the vote's own passage, and item titles more than descriptions. This plan reads them for what not to repeat and changes none of them.

### Debt rows this work passes

Found by `grep -n "vote_passage\|vote_pilot\|read_passages" docs/DEBT.md` and by reading: `D269` (what part two inherits; rewritten or cleared at M9), `D270` (32 stored results that differ from the declared; not this plan's to mend, given a dated line), `D273` (the recovered numbers kept), `D263` (the twins), `D255` (`own_number`; not tripped, the extractor is not edited), `D258` (the declaration read; re-deferred by part one to step 3), `D271`, `D272`, `D274`. M9 gives each a dated line saying tripped, not tripped, or re-deferred, and why.

### Work in flight, and sequencing

Pull request #236 (`feat/birmingham-unlinked-votes`, step 1) is open; this branch stands on it. Pull request #235 is a runbook record. Neither is changed here. The branch `plan/birmingham-vote-linking-pilot` is local only; this plan pushes nothing and opens no pull request.

`./tools/verify` last ran at `bee53ea` (part one's M7): `5604 passed, 5 skipped, 4 xfailed` and `1233 passed`, all 7 checks, about 110 s. `git diff --stat bee53ea 0079372 -- . ':(exclude)plans'` prints nothing (the author ran it), so that is the baseline M1 starts from.

## Plan of Work

### Before M1, the directing session

It confirms the copy and the run directory are there: the guard lines of Concrete Steps print no error, and `ls "$RUN/out"` shows the four files and the three dumps. If the copy is gone it restores it (Idempotence and Recovery). It runs `tools/judge-milestone snapshot` on this plan before each milestone session and `judge` after, as `AGENTS.md` Commands shows.

### M1. The mend, the two kinds that state something false

Scope: `src/docket/analysis/vote_passage.py`, its tests, and fixtures. Nothing else under `src/`.

Fixtures first. The session copies from `$RUN/minutes/` to `tests/fixtures/minutes/pilot/` the minutes of the eleven tuning clips that hold the 17 rows and the picked-up-from-the-table form: 447, 451, 467, 468, 470, 944, 984, 992, 1005, 1010, 1579 (Artifacts and Notes holds each one's byte count and sha256; about 1.5 MB together). Before copying each it confirms the clip is tuning (`venv/bin/python -c "from docket.services.pilot_snapshot import meeting_class; print(meeting_class('944'))"`). It copies no other minutes.

Tests first, committed failing. In `tests/unit/test_vote_passage.py`, for each vote named below, a test of the reading the minutes give, with the fixture's sha256 checked as the existing fixture tests do; and a constructed text for each rule, built from the clerk's sentences as the file already does.

The rules of this milestone (Interfaces and Dependencies states each exactly):

The motion clause and its kind. The reader finds the clause of the motion (from the last motion words before the tally to the end of the passage, or to a document printed after the motion) and reads its kind from the words outside any quotation: unanimous consent, adoption, amend, defer (which includes refer, table, continue, delay, hold, carry), reconsider, substitute, procedural (executive session, recess, adjourn, suspend the rules). `called for the vote on` counts as motion words.

The role, where the declaration says adoption and the motion was something else: the role is the motion's. The result is always the declaration's. The declaration's role stands for a consent agenda and for the denial form of decision `0166`. This is the operator's "a parser that confuses a failed amendment with a failed ordinance should not feed the rematch step": in clip 1010, vote index 6 (stored vote 5210, sample row 60) is a motion to amend that failed, and reads `amend`, `failed`, not `adoption`, `failed`.

The unit, for a vote whose span holds no introduction line. If the motion names a matter (a title after `a resolution` or `an ordinance`, or `Resolution No.` or `Ordinance No.` and a number), the vote's unit is the nearest earlier non-consent vote whose passage holds that title's words or whose headings hold that number; if there is none, the vote opens its own matter (`opens_document` true, unit itself). If the motion names nothing, the unit is the current matter: the unit of the most recent vote that has one. A procedural vote has unit -1 and does not become the current matter unless it opens a document. So a motion to go into executive session (clip 467, index 5; stored vote 9582, row 16) is `procedural` with no unit and no number, not an adoption of the resolution before it; and a floor motion to refer a named matter (clip 468, indices 18 and 19) opens its own matter and is not tied to the resolution before it.

Expected, by clip and index, after M1 (the author's trial; a dash is none): clip 467 index 5: opens nothing, no number, `procedural`, `passed`, unit -1. Clip 468 indices 18 and 19: each opens, `passed`, unit itself (their role after M1 is `unknown` or `defer` according to which milestone reads it; M1 asserts the unit and the opening only). Clip 1010: index 4 opens, `defer`, `failed`, unit 4; index 5 `amend`, `passed`, unit 4; index 6 `amend`, `failed`, unit 4; index 7 `adoption`, `passed`, unit 4. Clip 944: indices 7 and 8 unit 6; index 15 opens, unit 15; indices 18 to 21 unit 15, index 18 `amend`. Clip 470: indices 11 and 13 units 10 and 12. Clip 468: index 13 unit 12. The author did not measure the state after M1 alone, only after both mends; where a reading above waits on an M2 rule the M1 session says so under Surprises and asserts what M1 can.

The session then runs `scripts/vote_pilot.py read` over the tuning clips and records the totals, and counts by program how many of the 741 tuning lines' five fields change against `$RUN/out/passages-tuning.jsonl`, by field. It opens no held file and runs `read` on no held clip.

A removals file, `tests/removals/birmingham-vote-linking-pilot-rematch/m1.json`, names each rule's line and what replaces it, and `tools/removal-check` is run on it.

### M2. The mend, the other kinds, and the passages written again

Scope: `src/docket/analysis/vote_passage.py`, `src/docket/services/vote_pilot.py` only if a count line needs the new field, tests, and the files under `$RUN/out2/`.

Tests first, committed failing, then the rules:

The role, where the declaration gives `unknown` or `procedural` and the motion has a kind: the role is the motion's. This is the operator's ruling 3 ("keep counting `unknown` as wrong when the minutes explicitly state the motion") and the reconsider kind: a motion to reconsider is `reconsider`. A motion to override a veto is read `reconsider` (Open question 2).

The introduction line: `Resolution` and `Ordinance` in either case, and `The following item was picked up from the table` (and `items were`).

The heading with a trailing underscore: read as the number without it, by cleaning the line before it reaches the extractor.

The number after `as amended as follows:`: for a vote that opens nothing, the first heading after those words in its passage is its `number`; it still opens nothing and keeps its unit.

Expected whole readings of four fixtures after M2 are in Artifacts and Notes (clips 944, 468, 1010, 470). Further single votes: clip 984 index 9 opens, 1204-16, `adoption`; clip 1005 index 2 `adoption`, opens nothing, unit of the vote before; clip 447 index 6 opens, `defer`, `passed`, own unit; clip 451 index 23 opens, `unanimous_consent`, `failed`, own unit; clip 992 index 3 opens, 1515-16, `reconsider`, `passed`, own unit; clip 1579: the two votes after `The following item was picked up from the table:` open with numbers 22-122 and 1455-22.

Then, on the copy, read-only, after the guard lines: `passages` writes `$RUN/out2/passages-tuning.jsonl` and `passages-held.jsonl`. The session records, by program: the count of changed readings among the tuning lines by field and by year (the author's figure is 41: role 16, opens 16, unit 21, number 18); for each of the 17 rows ruled wrong, that the new reading equals the row of `passage-sample-own-readings.tsv` in all five fields; for each of the 103 rows ruled right, that the reading is unchanged; and for the held file, counts only: lines per class, changed readings per class, roles per class. Each difference from the author's figures is a Surprises entry that says, from the tuning minutes, which is right. A changed reading in tuning that the session judges wrong is mended in this milestone, with a test.

The scripts are kept under `docs/research/2026-12-28-vote-linking-pilot/part-two/m2-scripts/` and their output as `part-two/m2-figures.txt`.

### M3. The reserve sample, drawn

Scope: `src/docket/services/vote_pilot.py`, `scripts/vote_pilot.py`, tests. No reader rule changes; if the session finds one it must change, it stops and says so.

`sample-held --passages <file> --class reserve --cache <minutes> --out <prefix>` draws from the lines of the named class only and refuses any other class, any twin clip, and `--class tuning`. The year stratum: for each year, the 30 lines of lowest md5 of `passage-sample-2:<vote id>` (all, if fewer). The rare stratum: every remaining line that is rare by part one's rule (`_is_rare`), over the mended reader's values. It writes three files. `<prefix>-blind.md` and `<prefix>-blind.tsv`: the rows in the order of that md5, numbered from 1, each with the vote id, the clip, the date, the stored tally, the offset of the tally in the minutes text, the index and offset of each earlier tally of the meeting (the parser's, so the reader can name a unit), and the minutes' words from 1,500 characters before the tally to 400 after; and empty columns `role`, `result`, `number`, `opens`, `unit`, `quote`, `note`. No stratum, no value of `read_passages`, no span. `<prefix>.tsv`, the keyed file: part one's sixteen `SAMPLE_COLUMNS` in the same order of rows, with the reader's values and the stratum. The same input gives the same bytes.

`compare-sample --blind <tsv> --keyed <tsv>` fills the keyed file's `proposed` with `right` where the five fields of the blind reading equal the reader's and `differs` where not, and `wrong_fields` with the fields that differ. It refuses a blind file with an empty `role` on any row.

Tests use tuning lines and constructed lines (the command is given `--class reserve` over lines the test marks reserve). The session then draws: `sample-held` over `$RUN/out2/passages-held.jsonl` to `$RUN/out2/reserve-sample`. It prints and records counts only: rows, rows by year stratum and rare, meetings touched by year, and what of reserve has no sampled row (meetings and votes by year). It does not open any of the three files, and it says so.

### M4. The second reading

Precondition: the three files of M3 exist; the session has not opened `$RUN/out2/reserve-sample.tsv`, either passages file of `out2`, or run `read` on a reserve clip. No code is written.

The session reads every row of `reserve-sample-blind.md` and, where the sheet's words do not settle a row, the minutes of that row's meeting in `$RUN/minutes/`, and fills the blind TSV: the role, the result declared, the number or nothing, whether the vote opens a document, and the unit (`own`, the index of an earlier tally, or `none`), with a quotation of at most 200 characters. It copies the two blind files to `docs/research/2026-12-28-vote-linking-pilot/part-two/` and commits them; that commit is before any sight of the keyed file.

Then it runs `compare-sample`. For each row that differs it reads the minutes again with both readings before it and settles the row: `proposed` becomes `right` when the reader is right and the session's own reading was the slip (the note says so), `wrong` when the reader is wrong, `cannot tell` when the words do not settle it. It copies the keyed file and its sheet to the research directory as `reserve-sample.tsv` and `reserve-sample.md`, and adds to the README a section "The reader's second sample (part two, M4)": the command that drew it, the counts by stratum and by field, the year stratum's score as proposed, and each kind of wrong reading with an example. It changes no rule.

This is the spend of the reserve class. The session reads nothing of a held_out meeting.

### After M4, the operator: the ruling on the reader

The operator reads `reserve-sample.md` and fills the `operator` column of `reserve-sample.tsv` with `right` or `wrong` for every row (about 107), and `operator_note` where the ruling differs from the proposal. The operator may instead rule in words (for instance "the proposals stand except row 14, which is wrong"); the directing session then fills the column, records the operator's words in the Decision Log, and commits. A row that cannot be settled is `wrong`.

The gate: M5 starts only if at least 86 of the 90 rows of the year stratum are `right` in the operator's column. If fewer, the stop of "If a measurement fails" applies.

If the reader passes with rows ruled wrong, the reader is not changed before the rematch unless the operator says so; the kinds of miss go to the README and to what step 3 inherits (Open question 4).

### M5. The matcher, on the tuning meetings

Scope: a new `src/docket/analysis/vote_item_match.py`; `src/docket/services/vote_pilot.py`; `scripts/vote_pilot.py`; tests; a test that nothing in the daily path imports the new module or `vote_passage`.

`propose_links(passages, texts, items)` is pure: the `VotePassage` list of a meeting, the minutes text, and the meeting's item lines; it returns one proposal per vote. Interfaces and Dependencies gives the shape. What it uses, from the outline and part one:

The unit is what is matched. All votes of a unit get the unit's item: an adoption and its unanimous-consent motion take one item; an amendment, a deferral, a referral, a reconsideration take the item of their document. The unit's text is the whole of its votes' passages, from the opening vote's `span_start` to the end of its last vote, never the caption.

A procedural vote with no unit takes no item: proposed `no_item`, reason `procedural`.

The consent agenda is one to many: a `consent_block` vote takes every non-heading item of the consent section (part one's `section` in the item file; the session measures on tuning how `is_consent` and the section marker disagree and says which it follows), less any item another unit of the meeting takes by a stronger method. Method `consent_section`.

A non-consent unit is tried against the non-heading items of its meeting by these, in this order, stopping at the first that names exactly one item: `amount` (a dollar amount with cents in the unit's text that stands in exactly one item of the meeting); `case_number` (a planning or zoning case number likewise); `cited_number` (a resolution or ordinance number the unit's text cites that exactly one item carries; never the unit's own number, which no item carries); `text` (the item whose words the unit's text holds, by a rarity-weighted share with a floor and a lead over the second item). Agenda order is a weak signal only: where a method leaves two or more items, the item that lies between the items of the units before and after in the minutes is taken, and the method is named with `+order`. Section is used to keep a non-consent unit from an item that the consent vote takes, unless the minutes say the item was pulled; the session measures that on tuning before fixing it. Where an item stands on several rows the proposal names the first row in agenda order and lists the others.

Everything else is `unlinked`, with the reason (no candidate; two or more and no order; the meeting has no item file line).

The thresholds and patterns the author tried are in Surprises and are a starting point, not a rule; M5 fixes its own from tests and from the tuning figures, and M6 mends them.

`rematch --passages <file> --items <file> --cache <minutes> --class <class> --out <file>` runs `read_passages` on each meeting's minutes, pairs by the passages file's `clip` and `index`, and writes one JSON line per stored paired vote: vote id, clip, date, class, unit's opening vote id, role, number, the proposal (`link`, `no_item`, `unlinked`), the item ids, the method, the tokens or score that decided it, and the stored active item ids for comparison. It prints, per year and in all: votes; proposed links by method; `no_item`; `unlinked` by reason; and, against the stored active links, how many proposals agree, differ, are new, and how many stored links have no proposal. It opens no database connection; a test pins that. With `--class tuning` it is run and its lines are read freely. With `--class held_out` or `reserve` it prints counts only and the file it writes is not opened by a session before M8.

`sample-links --proposed <file> --class <class> --per-method 30 --unlinked-per-year 20 --key <string> --out <prefix>` draws, by md5 of `<key>:<vote id>:<item id>`, up to 30 proposed links per method and up to 20 votes per year that are `unlinked` or `no_item`; from a consent vote's many links at most 30 in all. It writes a blind sheet and TSV (the vote's unit text in full, or for a consent vote the words around the tally and the item asked about; and the meeting's non-heading items by printed number, title and the first 300 characters of text; empty columns `item`, `quote`, `note`; no proposal, no method, and links and unlinked votes mixed in md5 order) and a keyed TSV. For a link row the blind question is "which item of this meeting, if any, did this vote act on"; for a consent link row, "was this item adopted by this consent vote". `compare-links` fills `proposed` in the keyed file: `right` when the session's item is the proposed item (or any row of its merge group), `differs` otherwise; for an unlinked or no-item row, `right` when the session also found no item, `should link` when it found one.

The session runs `rematch --class tuning`, records the figures in `part-two/m5-figures.txt`, reads enough proposals of each method in the tuning meetings to mend plain faults with tests, and draws the tuning sample with `--key tuning-links-1`: about 200 links and 60 unlinked or no-item votes, or all there are. It records how many could be drawn per method and per year.

### M6. The tuning reading

Precondition: the tuning sample of M5. The session reads the blind sheet first, fills `item` for every row, commits the blind files to `part-two/`, and only then runs `compare-links`. For each row that differs it settles `proposed` (`right`, `wrong`, `should link`, `cannot tell`) with a quotation.

Then it mends. For each kind of miss it writes a failing test from the tuning minutes and items, mends the rule in `vote_item_match.py`, and runs `rematch --class tuning` again. Because the blind readings name the true item of each sampled vote, the new proposals for the same votes are scored by program (`compare-links` again, to a second keyed file). It records the score before and after, per method and overall, and for the unlinked rows; and it draws a second tuning sample with `--key tuning-links-2`, of 60 links and 30 unlinked, reads it blind the same way, and records that score too, so that the figure is not only of rows the rules were mended on. It stops mending when no kind of miss with two or more rows remains or when a mend would cost more right links than it gains; it says which.

It writes `tuning-sample.tsv` and `tuning-sample.md` (and the second pair) to `part-two/`, and a README section "The rematch on the tuning meetings (part two, M6)" with the figures and each kind of miss left.

### After M6, the operator: the ruling on the tuning sample, and the word to spend held_out

The operator reads `tuning-sample.md` and rules on its rows in the `operator` column (about 260 rows; the second sample's 90 only if the operator wishes), or in words, as after M4. The directing session records it.

The gate: M7 starts only on the operator's word that the rules be fixed and the held_out class spent. The plan's default is to ask for that word only if the tuning figures, by the operator's column, meet the bar; if they do not, the directing session reports the kinds of miss and the operator decides between one more tuning milestone (added to this plan as a new Progress entry) and the stop.

### M7. The rules fixed, the run over three years, the final sample drawn

Scope: no rule changes. The session names the commit at which `vote_passage.py` and `vote_item_match.py` stand and records their sha256; from here to the close neither file changes, and a test asserts nothing about that (the record is the commit and the two hashes, checked again by M8 and M9).

It runs `rematch` three times, for tuning, held_out and reserve, to `$RUN/out2/proposed-links-<class>.jsonl`, and records the printed counts per year and in all: this is the dry run over every paired vote of the three years, linked or not. For held_out and reserve it reads counts only. It records what the three years would leave for hand rulings: votes `unlinked` by reason and year, and stored active links that the rematch would not propose.

It draws the final sample with `sample-links --class held_out --key final-links` from the held_out file only, leaving out clip 1572: up to 30 links per method (about 180 if six methods have 30) and 20 unlinked or no-item votes per year (60). It prints and records the counts drawn per method and per year and what could not be drawn. It opens neither sheet nor file.

If fewer than 100 links can be drawn in all, or fewer than 30 unlinked rows, the session stops after recording the counts, and the directing session asks the operator whether the reserve file's proposals may be sampled too (the reserve meetings' passages were read in M4, but their items and proposed links have not been).

### M8. The final reading

Precondition: M7's sample; the session has seen no proposed link of a held_out meeting, and confirms the two hashes of M7. No code is written.

As M6's first half, on the final sample: read blind, fill `item`, commit the blind files, then `compare-links`, then settle each differing row with a quotation. No rule is mended. It writes `final-sample.tsv` and `final-sample.md` to `part-two/` and a README section "The final sample (part two, M8)" with, as proposed: right of read, per method and overall; the overall figure both over the sampled links as drawn and weighted by each method's share of the held_out proposals, with and without the consent agenda's links; and of the unlinked and no-item rows, how many should have had a link. It sets each beside the bar's threshold (Validation and Acceptance) and says, as proposed, which hold.

This is the spend of the held_out class.

### After M8, the operator: the ruling on the bar

The operator rules on the rows of `final-sample.md` (about 240) in the `operator` column or in words. The directing session fills the column, computes the same figures over the operator's column, and records in the Decision Log whether the bar is met, in the operator's words where given.

### M9. The close

Whatever the outcome, including a stop. The session writes, from the records and with figures only a session observed:

The README's "What the pilot found, part two": the mend and its count; the reader's second score and the operator's ruling; the rematch's figures on tuning and on the final sample, per method; the count of votes of the three years left unlinked and why; whether the bar was met; and what was not measured.

"What steps 2, 3 and 4 inherit": for step 2 (item text for every year), what the item side must carry for the methods that worked (sections, merge groups, the amount and case tokens) and the operator's 2010 verification still owed; for step 3 (the reader over every year), the reader's rules, the kinds of miss left, the role vocabulary's gap, the recovered numbers (`D273`) and the 32 stored results (`D270`); for step 4 (the rematch on production), the methods with their measured rates, which were below 95% and so stay off, the proposed-links file's shape, and that the twins need their cleanup first (the operator: "a deduplication and cleanup plan is required before Steps 4-5 run in production").

`docs/specs/votes.md`: "The reader of a vote's own passage" restated to the mended rules, and a new section for the passage-to-item matcher, saying it is a pilot's tool that nothing in the daily path calls. `docs/specs/item-text.md` where the item side's facts changed. Decisions, with numbers taken by the rule of the Decision Log: at least one for the mended reader's rules (the role from the motion where the declaration is general; the unit by named matter) and one for the rematch's methods and the outcome. `docs/DEBT.md`: `D269` cleared if the pilot's hand-over is complete and the copy may be dropped, else rewritten to what is left; a dated line on each row of "Debt rows this work passes"; new rows for what the pilot leaves owed.

It does not drop the copy, remove the run directory, move the plan, or write the closing retrospective.

### If a measurement fails

After M4, fewer than 86 of 90 by the operator's column: no further milestone but M9 starts. The directing session records the stop in the Decision Log with the kinds of miss by count. M5 to M8 stay open in Progress and M9 says they were not run. The held_out class stays unread. No further mend of the reader is measured on unread meetings, and no unread meeting is spent, without the operator's word: reserve is spent, so a third measurement could only draw on held_out, which would leave the rematch nothing to be measured on. That choice is the operator's alone.

After M6, the tuning figures under the bar and the operator not giving the word: the same stop, with held_out unread.

After M8, the bar not met by the operator's column: M9 reports it, per method, with the kinds of miss. Both held classes are then spent. The plan proposes nothing further: no method is retuned against the final sample, and steps 2 to 4 do not start on this matcher without the operator's word. A method that met 95% alone, where the whole did not meet 97%, is reported as such for the operator to weigh.

## Concrete Steps

All commands run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot`, with the worktree's own `venv/bin/python`.

The worktree's `.env` names the developer's database `docket_db`. No command of this plan may write to it, and none needs it. Before any database command, a session confirms what `DATABASE_URL` names.

The guard lines. Every line that reads the copy is run in a shell or from a script file that has first run these:

    export RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
    unset DATABASE_URL
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
    case "$DATABASE_URL" in */docket_pilot_*) export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "select current_database()"

The last prints `docket_pilot_votes`. No milestone of this plan writes to the copy, so `PGOPTIONS` stays set. The author ran these lines on 2026-12-28 and they printed that name.

Only M2 needs the copy (the `passages` command). M1, M3 to M8 read files.

A milestone's tests, never bare `pytest` (the suite's conftest refuses a database whose name does not begin `docket_test_`):

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE > /tmp/m1-tests.txt 2>&1; echo "exit=$?"
    tools/test-db --drop --suffix m1

with the milestone's own suffix and, from M5, `tests/unit/test_vote_item_match.py` added. The whole output is kept and read, not its last line.

M1 and M2, the reader over tuning clips only (the command exists; the author ran it over clips 944, 468, 1010 and 470 at `0079372` and it printed `texts=4 votes=72` and nine more lines):

    venv/bin/python scripts/vote_pilot.py read --cache "$RUN/minutes" $(venv/bin/python -c "import json, sys; print(' '.join(sorted({'--clip ' + json.loads(l)['clip'] for l in open(sys.argv[1])})))" "$RUN/out/passages-tuning.jsonl")

That names the 60 tuning clips that have a paired vote, from part one's tuning file. The author did not run this line over all 60. `$RUN/out/meetings.txt` also gives each meeting's class (a line reads `2010-01-05 clip 437 council tuning items=50 ...`), and includes tuning meetings with no minutes.

M2, the passages again, after the guard lines (the author ran `passages --help` and it lists these arguments):

    mkdir -p "$RUN/out2"
    for y in 2010 2016 2022; do venv/bin/python scripts/vote_pilot.py passages --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out2/$y" | tee "$RUN/out2/passages-$y.txt"; done
    venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out2" | tee "$RUN/out2/passages-all.txt"

How part one's M5 ran it is in `docs/research/2026-12-28-vote-linking-pilot/m5-scripts/01-passages.sh`; the session reads that script first and follows it where it differs from the lines above (the author did not run `passages` and does not know whether one run over 2010 to 2022 takes only the three years' meetings; the copy holds only those three years, so it should).

M3, M5, M7: the new commands, as the Plan of Work names them. They do not exist at authoring; each milestone records the exact line it ran.

The removal check, on a clean tree, per code milestone (M1, M2, M3, M5, M6):

    tools/removal-check tests/removals/birmingham-vote-linking-pilot-rematch/m1.json

`docs/capabilities/removal-check.md` is its contract.

Every milestone ends:

    ./tools/verify
    git status --porcelain

The first prints `verify: all 7 checks passed`; the second prints nothing after the commit. Every commit of a milestone changes this plan file (its Progress, Surprises, Decision Log or the "Observed" paragraphs of Validation and Acceptance), because the judge refuses a commit that does not.

## Validation and Acceptance

Each milestone's session writes under its heading here a paragraph "Observed by the Mn session on <date>" with what it saw, as part one did. An operator's step is not a milestone's acceptance.

### M1

Tests: every case of `tests/unit/test_vote_passage.py` and `tests/services/test_vote_pilot.py` passes; the new cases were committed failing first (the commit and its `failed`/`passed` line recorded), each a failing test and not an error of collection. For the votes the Plan of Work names, the readings are the ones stated. The three old fixtures' readings (478, 985, 1602) are unchanged: their existing tests pass unedited. Constructed cases exist for: a motion to go into executive session after a resolution (procedural, unit -1, no number); a floor motion naming a matter no earlier vote holds (opens its own); a motion naming a matter an earlier vote holds (that vote's unit, across an unrelated unit between); a failed motion to amend followed by the adoption (amend failed, then adoption, one unit); a consent agenda declaration with a motion to adopt (stays `consent_block`); the denial form (stays adoption, passed).

`tools/removal-check` on `m1.json` ends `As the file expects.`, with every survivor accepted with a reason in the file.

`git diff --stat <start> HEAD -- src scripts` shows `src/docket/analysis/vote_passage.py` and nothing else under `src/`; `vote_resolution_extractor.py`, `minutes_parser.py` and `vote_matcher.py` are not changed.

The count of changed tuning readings by field is recorded. `./tools/verify` passes; the first total is the baseline's 5,604 plus the cases added, which the session counts.

Observed by the M1 session on 2026-12-28, the tests before the mend. The eleven minutes texts were copied from `$RUN/minutes/` to `tests/fixtures/minutes/pilot/` after `meeting_class` printed `tuning` for each of 447, 451, 467, 468, 470, 944, 984, 992, 1005, 1010 and 1579, and the byte count and sha256 of each is the one Artifacts and Notes gives. With the new cases added to `tests/unit/test_vote_passage.py` and `src/` as it stood at `139b624`, the line of Concrete Steps (`DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE`) ended `107 failed, 138 passed, 1 warning in 4.39s` with exit 1, no `ERROR` line and no error of collection: the 138 are every case the two files held before, and the 107 are every case added (25 test functions, counted from the `FAILED` lines). The commit that holds this paragraph is that state.

Observed by the M1 session on 2026-12-28, the mend. Commits: `0dc41b3` (the fixtures and the tests, failing), `1de1899` (the mend, the removals file, the scripts and figures), and the commit that holds this paragraph (the record only). At `1de1899` the same pytest line ended `249 passed, 1 warning in 3.22s`, exit 0: the 138 old cases unedited (`git diff 139b624 HEAD -- tests/unit/test_vote_passage.py` removes no line), the 107 committed failing, and 4 added after (Surprises names them). The three old fixtures' tests pass unedited. The readings the Plan of Work states for clips 467, 468, 470, 944 and 1010 are asserted in `MEND_READINGS` and the tests beside it, with clip 944 index 20 left to M2 (Surprises); clips 447 index 6 and 451 index 23 open their own matter and are asserted too. The six constructed cases the acceptance lists are `test_a_motion_to_go_into_executive_session_after_a_resolution_is_tied_to_nothing`, `test_a_floor_motion_that_names_a_matter_no_earlier_vote_holds_opens_its_own`, `test_a_motion_that_names_a_matter_an_earlier_vote_holds_is_of_that_votes_unit`, `test_a_failed_motion_to_amend_and_then_the_adoption_are_one_unit`, `test_the_consent_agendas_vote_keeps_its_role_whatever_its_motion`, and the denial rows of `test_the_role_is_the_motions_where_the_declaration_says_only_adopted`.

The removal check, on the clean tree at `1de1899`: `tools/removal-check tests/removals/birmingham-vote-linking-pilot-rematch/m1.json` printed first `removal-check: commit 1de18992fb96 tree clean | removals tests/removals/birmingham-vote-linking-pilot-rematch/m1.json sha256 5d52f3c5153e | 104 removals | 1 test sets | timeout 300s` and last `removal-check: 104 tried: 104 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0. No removal carries a `survives` reason. A first run on the uncommitted tree had ended `100 failed a test, 4 survived (0 accepted)`; the four were pinned (Surprises).

`git diff --stat 139b624 HEAD -- src scripts` at `1de1899` printed one file, `src/docket/analysis/vote_passage.py | 186 ++++++++++++++++++++++++++++++++----`, `1 file changed, 166 insertions(+), 20 deletions(-)`; `vote_resolution_extractor.py`, `minutes_parser.py`, `vote_matcher.py` and everything under `scripts/` are unchanged.

The count of changed tuning readings: 17 of 741 (unit 14, opens a document 9, role 5), in Surprises and in `part-two/m1-figures.txt`. No held file was opened, `read` was run on no held clip, and no database but the throwaway ones of `tools/test-db`, `tools/removal-check` and `./tools/verify` was touched.

`./tools/verify` at `1de1899`, tree clean, was run twice. The first run ended `verify: 1 of 7 checks failed in 115s.`: `unit+web+services` printed `5715 passed, 5 skipped, 4 xfailed, 10 warnings, 1 error in 48.13s`, the error at the teardown of `tests/services/test_pilot_snapshot.py::test_url_and_meetings_run_in_a_session_that_may_not_write`, whose `DROP DATABASE IF EXISTS "docket_pilot_t_docket_test_bc7c121d_gw7" WITH (FORCE)` raised `psycopg2.errors.InsufficientPrivilege: permission denied to terminate process`; that file and the code it tests are not changed by this milestone, and the other six checks passed. The second run, of the same commit, ended `verify: all 7 checks passed in 110s.` with `5715 passed, 5 skipped, 4 xfailed` (the baseline's 5,604 and the 111 cases added) and `1233 passed`, and left no throwaway database (a count of `docket_pilot_t_%` and `docket_test_%` databases after it printed 0; after the first run it had printed the one name above). `tools/check-plans` printed `ok` for this plan and `plans: 3 of 3 ok`. `git status --porcelain` printed nothing after each commit.

### M2

Tests as M1, with the readings of the four whole fixtures of Artifacts and Notes asserted index by index and the single votes named in the Plan of Work. Constructed cases: `unknown` declaration with a motion to adopt; a motion to reconsider; a motion to override a veto; `The following Resolution was introduced`; `The following item was picked up from the table:`; `RESOLUTION NO. 123-16_`; a number after `as amended as follows:`.

On the files: `$RUN/out2/passages-tuning.jsonl` has 741 lines and `passages-held.jsonl` 729, the same vote ids as part one's two files (a program compares the sets). For the 17 rows ruled wrong, the program prints `17 of 17 equal the own readings in five fields`; for the 103 ruled right, `103 of 103 unchanged`; a row that fails either is a defect to mend or, if the minutes bear the new reading out, a Surprises entry that quotes them. The changed-readings count over tuning is recorded beside the author's 41. For the held file only counts are printed, and the session states it opened no line of it.

Removal check on `m2.json`. `git diff --stat` shows no file of the daily path. `./tools/verify` passes.

Observed by the M2 session on 2026-12-28, the tests before the mend. With the new cases added to `tests/unit/test_vote_passage.py` and `tests/services/test_vote_pilot.py`, ten old cases edited (Decision Log), and `src/` as it stood at `9192e26`, the line of Concrete Steps with the suffix `m2` (`DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE`) ended `44 failed, 255 passed, 1 warning in 4.24s` with exit 1, no `ERROR` line and no error of collection. The 44 are, by test function: the whole readings of clips 468, 470 and 944 (clip 1010's whole reading already holds after M1 and passes); the single readings of clips 984, 992, 1005 and 1579 (those of 447 and 451 hold after M1); the introductions M1 did not see; ten rows of the role where the declaration names no kind; the unknown declaration with a motion to adopt; the motion to reconsider; the motion to override a veto; six introduction lines; the item picked up with no heading; three underscored headings; two cases of the number after `as amended as follows:`; one case of the service's `read_texts` over clips 992 and 944; and the ten edited old cases. The commit that holds this paragraph is that state.

Observed by the M2 session on 2026-12-28, the mend. Commits: `f67649a` (the tests, failing), `b00f575` (the mend, the removals file, the scripts and figures, the files of `$RUN/out2/`), and the commit that holds this paragraph (the record only). At `b00f575` the same pytest line ended `299 passed, 1 warning in 3.93s`, exit 0: M1's 249 and 50 added, ten of the 249 edited as the Decision Log says. The whole readings of clips 944, 468, 1010 and 470 are asserted index by index in `WHOLE_READINGS` and are the tables of Artifacts and Notes, with no difference; the single votes the Plan of Work names are in `SINGLE_READINGS` (clip 984 indices 4 to 10, clip 1005 indices 1, 2 and 4, clip 447 index 6, clip 451 index 23, clip 992 indices 3 and 4, clip 1579 indices 12 to 14). The constructed cases the acceptance lists: an `unknown` declaration with a motion to adopt (`test_an_unknown_declaration_with_a_motion_to_adopt_is_an_adoption_of_its_document` and the rows of `test_the_role_is_the_motions_where_the_declaration_names_no_kind`); a motion to reconsider (`test_a_motion_to_reconsider_is_of_the_matter_it_names`); a motion to override a veto (`test_a_motion_to_override_a_veto_opens_the_matter_whose_number_it_names`); `The following Resolution was introduced` and `The following item was picked up from the table:` (`test_a_line_that_introduces_a_document`, with `test_a_line_that_introduces_no_document`); `RESOLUTION NO. 123-16_` (`test_a_heading_number_with_an_underscore_after_it_is_read`, with `test_a_heading_line_that_gives_no_number`); a number after `as amended as follows:` (`test_the_number_printed_after_as_amended_as_follows_is_the_votes` and the three tests after it).

On the files, from `part-two/m2-figures.txt`. After the guard lines printed `docket_pilot_votes`, under `default_transaction_read_only=on`, `passages` ran once per year to `$RUN/out2/<year>/` and once over the three years to `$RUN/out2/` (exit 0 each time; the three years' files hold the same lines as the one run's, by a hash of the sorted lines), and printed `wrote: .../out2/passages-tuning.jsonl votes=741` and `wrote: .../out2/passages-held.jsonl votes=729`; `wc -l` gave 741 and 729; a second run wrote the same bytes (`sha256sum -c`, both `OK`); the counts and hashes of the copy's five tables were the same before and after (`the copy is as it was`); part one's two files in `$RUN/out/` were not written. By program the vote ids of each file are part one's (741 shared, 0 on either side alone; held_out 396 and reserve 333 likewise). The changed readings over tuning: 41, beside the author's 41, the same by field, year and clip. The sample: `16 of 17 equal the own readings in five fields`, where the acceptance expects 17 of 17; the row is 117, in its role, by this plan's own rule for a veto, and the Surprises entry quotes the minutes; `17 of 17 equal the own readings in every field the row was ruled wrong for`; `103 of 103 unchanged`. For the held file only counts were printed (lines, vote ids shared, changed readings by field and year, roles, the rare count, per class; held_out 17 changed beside the author's 14, reserve 6 beside 6); the session opened no line of `passages-held.jsonl` of `out` or `out2`, no line of `items-held.jsonl`, and no minutes or agenda of a held_out or reserve meeting, and ran `read` and the `--each` listing over tuning clips only. Every clip number printed in `m2-figures.txt` is of class tuning (23 clips, by `meeting_class`).

The removal check, on the clean tree at `b00f575`: `tools/removal-check tests/removals/birmingham-vote-linking-pilot-rematch/m2.json` printed first `removal-check: commit b00f5753d802 tree clean | removals tests/removals/birmingham-vote-linking-pilot-rematch/m2.json sha256 35dac377d3fd | 26 removals | 2 test sets | timeout 300s` and last `removal-check: 26 tried: 26 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0, on its first run. No removal carries a `survives` reason and no assertion was added after `f67649a` for a survivor; between `f67649a` and `b00f575` the two test files did not change (`git diff --stat f67649a b00f575 -- tests` names the removals file alone).

`git diff --stat 9192e26 HEAD -- src scripts` at `b00f575` printed one file, `src/docket/analysis/vote_passage.py | 60 ++++++++++++++++++++++++++++++-------`, `1 file changed, 49 insertions(+), 11 deletions(-)`: no file of the daily path, and not `src/docket/services/vote_pilot.py`, `vote_resolution_extractor.py`, `minutes_parser.py` or `vote_matcher.py`.

`./tools/verify` at `b00f575`, tree clean, one run: `verify: all 7 checks passed in 111s.`, with `5765 passed, 5 skipped, 4 xfailed` (M1's 5,715 and the 50 cases added) and `1233 passed`. `tools/check-plans` printed `ok` for this plan and `plans: 3 of 3 ok`. `git status --porcelain` printed nothing after each commit. No database was touched but the copy, read only, and the throwaway ones of `tools/test-db`, `tools/removal-check` and `./tools/verify`.

### M3

Tests: `sample-held` refuses a tuning line, a twin clip, and a class not asked for; draws 30 a year by the stated key and every rare line besides; writes the same bytes twice; its blind files hold no column or word of the reader's values (a test reads the blind TSV's header and asserts the set of columns, and asserts that a line's `role` value planted as a marker string appears nowhere in either blind file); `compare-sample` marks `right` and `differs` and names the fields, and refuses an unfilled blind file.

On the files: `reserve-sample.tsv` has 90 rows of year strata, 30 a year, and the rare rows besides (the author's count is 17, so about 107; fewer if rare votes fall inside the year strata); every row's class is reserve and none is of clip 953 (counted by program). A second run is byte for byte the first (`cmp`). The session records what is left of reserve with no sampled row, by year. Removal check on `m3.json`. `./tools/verify` passes.

Observed by the M3 session on 2026-12-28, the tests before the code. The new cases are at the foot of `tests/services/test_vote_pilot.py`, over minutes and lines built in the test (the test marks a line `reserve` or `held_out`; no line or text of a held meeting is read). The session wrote them beside a draft of the two commands, set the draft aside as a patch in its scratchpad so that `src/` and `scripts/` stood as at `7529f9e` (`git status --short` then named the test file alone), and ran the line of Concrete Steps with the suffix `m3` (`DATABASE_URL=$(tools/test-db --suffix m3) venv/bin/python -m pytest tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE`): `54 failed, 299 passed, 1 warning in 5.62s`, exit 1, 54 `FAILED` lines, no `ERROR` line and no error of collection. The 299 are every case the two files held at `7529f9e`, none edited; the 54 are every case added, in 22 test functions. The commit that holds this paragraph is that state.

### M4

`part-two/reserve-sample-blind.tsv` has every row's `role`, `result`, `opens`, `unit` and `quote` filled, committed at a hash the session records, and that commit holds no keyed file; `git log` shows it before the commit that adds `reserve-sample.tsv`. `reserve-sample.tsv` has `right`, `wrong` or `cannot tell` in `proposed` on every row, `wrong_fields` on every `wrong` row, and an empty `operator` column (counted by `awk`, as part one's M6 did). Every quotation is in the minutes of its row's clip, white space made single, checked by a few lines of Python whose count is recorded. `git diff --stat` over the milestone shows no file under `src/`, `scripts/` or `tests/`. The README section exists with the year stratum's score as proposed. `./tools/verify` passes.

### M5

Tests in `tests/unit/test_vote_item_match.py`, from tuning minutes and items and constructed lines, for: a unit's votes all taking its item; an amendment and a deferral taking their document's item; a procedural vote taking none; the consent vote taking the consent section's items and not an item another unit took; each of `amount`, `case_number`, `cited_number`, `text` naming one item, and each refusing when two items hold the token; the unit's own number not used; `+order` only between neighbours; a merge group named once; a heading never proposed; the caption never read (a token that stands only after the 400th character of the document decides a link). A test asserts that `rematch` opens no database connection. A test walks the imports of `src/docket` and asserts that only `docket.services.vote_pilot` imports `docket.analysis.vote_item_match` and `docket.analysis.vote_passage`, and that only `scripts/vote_pilot.py` imports `docket.services.vote_pilot`.

On the files: `rematch --class tuning` prints its counts and writes one line per tuning paired vote (741); the sum of `link`, `no_item` and `unlinked` votes is 741 per the printed lines. `sample-links` writes the tuning sample; the counts drawn per method and per year are recorded, with what could not be drawn. Removal check on `m5.json`. `git diff --stat` shows no change to `vote_matcher.py` or any file of the daily path. `./tools/verify` passes.

### M6

The blind files of both tuning samples are committed before their keyed files. Every row of both keyed files has a `proposed` verdict and a quotation. Every rule mended has a test committed failing first. The scores before and after, per method, overall and for the unlinked rows, on the first sample, and the second sample's score, are in the README section and in `part-two/m6-figures.txt`. Removal check on `m6.json` if code changed. `./tools/verify` passes.

### M7

The commit and the two sha256 values are recorded. The three `proposed-links-<class>.jsonl` files exist with 741, 396 and 333 lines. The counts per year and in all are in `part-two/m7-figures.txt`. The final sample's files exist under `$RUN/out2/`; every row's class is held_out and none is of clips 952 or 1572 (by program); the counts drawn per method and per year are recorded. The session states it opened no line of a held file or sheet. `git diff --stat` over the milestone shows no file under `src/` or `scripts/`. `./tools/verify` passes.

### M8

The two hashes are M7's. The blind files are committed before the keyed file. Every row of `final-sample.tsv` has a `proposed` verdict and, where it differs from the proposal, a quotation; the `operator` column is empty. The README section holds the figures. The thresholds, for n rows read of a kind: overall, at least `ceil(0.97 n)` right (175 of 180); each method, at least `ceil(0.95 n)` right (29 of 30; a method with fewer than 20 rows is reported and marked too small to show 95%); of the unlinked and no-item rows, at most `floor(0.05 n)` that should have had a link (3 of 60). `git diff --stat` shows no file under `src/`, `scripts/` or `tests/`. `./tools/verify` passes.

### M9

The README sections, the two specs, the decisions and the debt rows exist as the Plan of Work says; every figure in them is one a milestone's "Observed" paragraph or figures file holds (the session names the source of each). `grep -n "D269" docs/DEBT.md` shows the row cleared or rewritten with the date. `tools/check-plans` prints `ok` for this plan. `./tools/verify` passes.

### The operator and the directing session

The three rulings, and the bar's verdict over the operator's column, are recorded by the directing session in the Decision Log with the date and, where the operator ruled in words, the words. They are not acceptance of any milestone.

## Idempotence and Recovery

Nothing in this plan writes to production, and no milestone writes to the copy (the one exception is a restore, below, by the directing session). Every output is a file; a command run twice writes the same bytes, and the samples are functions of their input file and key.

If the copy is gone or damaged before M2: the directing session, not a milestone session, restores it. `venv/bin/python scripts/pilot_snapshot.py create --run "$RUN" --replace` makes the database again (it drops only a database whose name begins `docket_pilot_`), and `$RUN/out/copy-before-m3.dump` (a `pg_dump -Fc`, sha256 beginning `6bf0176630b5`) is restored into it with `pg_restore`. That dump is the copy before part one's M3 wrote 2016's agenda text (3,169 rows); `docs/research/2026-12-28-vote-linking-pilot/m3-scripts/04-agenda-apply-2016.sh` writes it again, and is the one write to the copy this plan can ever need. The author has not run a restore; the session that does reads `scripts/pilot_snapshot.py --help` and part one's "For M4 and later, what the copy is after M3" first, records the lines it ran, and confirms the state by `linked=639` in `scripts/hide_heading_links.py check --by-year` as part one's M3 recorded it. The `passages` command reads votes and links, which the dump already holds as M3 left them.

This plan writes under `$RUN/out2/` and never over a file of `$RUN/out/`.

If the reader changes after a sample was drawn from its output (it must not, after M3, without the operator's word), the sample is void: the keyed file is kept under another name and the directing session records it.

If a session opens a held file, sheet or minutes outside its milestone's stated sample, it says so under Surprises & Discoveries with what it read. The directing session then decides, in the Decision Log, whether the class is spoiled, and tells the operator.

A milestone that fails half way is retried from its start commit; nothing outside the repository needs undoing, since `out2` files are written again.

When the pilot is over, the copy is dropped and the run directory kept or removed at the operator's word, not by a session of this plan.

## Artifacts and Notes

The fixtures M1 adds, from `$RUN/minutes/` (bytes, sha256), all tuning:

    minutes-447.txt    47702   134751e367cd0caaa1d866446a0205a896a3dc8051be20a78f677751263bf80c
    minutes-451.txt   144436   042ab0bea6f40d82dfed1ce9efe60472463008df4e3cb53cd6c289678950c372
    minutes-467.txt   118360   a803a46df32ce3f44c56a849c71b07fcf2d3352dd93d022efbb512566ed5b69b
    minutes-468.txt   119609   bb2a71cbe217c20745f118d76d7063d4777a01bdb399ee45dec69f565265ff89
    minutes-470.txt   120326   5314255c78186d63f5b39210e534fda6d89d2ad7d2bc5e2103067c7f682f1639
    minutes-944.txt    98485   63c616ad677b7d689e27aa00dfe2491c68dbfd1c807a0b019543354c2a0e1cf4
    minutes-984.txt   124628   cca82c165653694173baae65723dbee522a476adfb983241017f16780931f05a
    minutes-992.txt   250135   90caf2d319f23d6d2e9c6ed3ed21c41f92f7b488bfd3dcf412d106730c7a24fe
    minutes-1005.txt  170118   45176d8b5ced6175bd7d64f1f7271e10ff56a0f4739a762b8764cb2badacd0d6
    minutes-1010.txt  149772   d8323c4f8844873bfc73f6b23f9d6ec8f09fbc5c7a5b29637523c9657385e5c2
    minutes-1579.txt  171222   dcc52e30bbff10af6b7633b7e57d72f70134f4719dedf2c835e69ddc9a869e65

Where the 17 rows are, by stored vote id and index in the minutes: clip 467: 9582 (5). Clip 468: 9570 (13), 9577 (19). Clip 470: 9548 (9), 9550 (11), 9552 (13). Clip 944: 5790 (6), 5791 (7), 5792 (8), 5803 (20), 5804 (21). Clip 984: 5503 (9). Clip 1005: 5270 (2). Clip 1010: 5210 (6). Clip 447: 9722 (6). Clip 451: 9683 (23). Clip 992: 5434 (3).

The readings of four fixtures after both mends, by the author's trial (expected, not observed by a session). Columns: index, whether it opens a document, number, role, declared result, unit. An asterisk marks a reading the mend changes.

Clip 944, 22 votes:

     0   opens  -        consent_block      passed  unit 0
     1   opens  303-16   adoption           passed  unit 1
     2   opens  -        unanimous_consent  passed  unit 2
     3   -      -        adoption           passed  unit 2
     4   opens  16-29    adoption           failed  unit 4
     5   opens  16-30    adoption           passed  unit 5
     6*  opens  16-31    defer              failed  unit 6
     7*  -      -        defer              failed  unit 6
     8*  -      -        adoption           passed  unit 6
     9   opens  -        amend              passed  unit 9
    10*  -      304-16   adoption           passed  unit 9
    11   opens  -        amend              passed  unit 11
    12*  -      305-16   adoption           passed  unit 11
    13   opens  306-16   adoption           passed  unit 13
    14   opens  307-16   adoption           passed  unit 14
    15*  opens  -        adoption           passed  unit 15
    16   opens  308-16   unanimous_consent  passed  unit 16
    17   -      -        adoption           passed  unit 16
    18*  -      -        amend              passed  unit 15
    19*  -      -        adoption           passed  unit 15
    20*  -      -        reconsider         passed  unit 15
    21*  -      -        unanimous_consent  failed  unit 15

Clip 468, 20 votes: 0 opens, `consent_block`, unit 0; 1 to 3 open, 896-10, 897-10, 898-10, `adoption`, own units; 4 opens, 10-86, `unanimous_consent`, and 5 `adoption`, unit 4; 6 and 7 open, 899-10 and 900-10, `adoption`; 8 opens, 901-10, `unanimous_consent`, and 9 `adoption`, unit 8; 10 opens, 902-10, `unanimous_consent`, and 11 `adoption`, unit 10; 12 opens, 10-87, `defer`, `failed`, unit 12; 13* opens nothing, `adoption`, `passed`, unit 12; 14 opens, 903-10, `unanimous_consent`, and 15 `adoption`, unit 14; 16 opens, 904-10, `unanimous_consent`, and 17 `adoption`, unit 16; 18* opens, no number, `defer`, `passed`, unit 18; 19* opens, no number, `defer`, `passed`, unit 19. Every result `passed` but index 12's.

Clip 1010, 11 votes: 0 opens, `consent_block`, unit 0; 1 opens, 2954-16, `adoption`; 2 opens, 16-236, `unanimous_consent`, and 3 `adoption`, unit 2; 4* opens, no number, `defer`, `failed`, unit 4; 5* `amend`, `passed`, unit 4; 6* `amend`, `failed`, unit 4; 7 `adoption`, `passed`, unit 4; 8 to 10 open, 2955-16, 2956-16, 2957-16, `adoption`, own units.

Clip 470, 19 votes: 0 opens, 979-10, `unanimous_consent`, and 1 `adoption`, unit 0; 2 opens, `consent_block`; 3 opens, 990-10, `unanimous_consent`, and 4 `adoption`, unit 3; 5 opens, 10-92, `unanimous_consent`, and 6 `adoption`, unit 5; 7 and 8 open, 991-10, 992-10, `adoption`; 9* opens, 10-93, `adoption`, unit 9; 10 opens, 10-94, `defer`, `failed`, unit 10; 11* `adoption`, `passed`, unit 10; 12 opens, 10-95, `defer`, `failed`, unit 12; 13* `adoption`, `passed`, unit 12; 14 to 17 open, 10-96 to 10-99, `adoption`; 18 opens, 993-10, `adoption`. Every result `passed` but those of 10 and 12.

Changed readings per fixture clip in the author's trial: 944 ten, 984 six, 468, 470, 1010 three each, 1005 and 1579 two each, 447, 451, 467, 992 one each. The other tuning clips with a change: 483 three, 448 two, 437, 936, 1601 one each.

The operator's rulings are quoted in this plan only from `docs/research/2026-12-28-vote-linking-pilot/operator-rulings-2026-12-28.md`.

## Interfaces and Dependencies

No new package. Python standard library only in the two analysis modules.

`src/docket/analysis/vote_passage.py` after M2. `read_passages(text: str) -> list[VotePassage]` keeps its signature. `VotePassage` gains `motion_kind: str | None`, the kind read from the motion clause (one of `ROLES` less `consent_block` and `unknown`, or None). `ROLES` is unchanged. The rules, as the author's trial had them; a milestone may state a rule better, and says so in the Decision Log, but the readings of Validation and Acceptance are the test:

The introduction line: `^[ \t]*The following (?:(?i:resolution|ordinance)s?\b|items? (?:was|were) picked up from the table)[^\n]*`.

Motion words: the present `made a (substitute )?motion|moved`, and `called\s+for\s+the\s+vote\s+on`.

The motion clause: from the last motion words in the passage before the limit, to the limit; the limit is the end of the first `(?:as\s+amended\s+as\s+follows|the\s+following\s+(?:resolution|ordinance))\s*:` in the passage, case ignored, or the passage's end.

The motion's kind: with any quoted span (first opening to last closing double quotation mark) removed from the clause, the earliest match among: unanimous_consent `\bunanimous\s+consent\s+be\b`; adoption `\bto\s+adopt\b|\bbe\s+adopted\b|\b(?:its|their|the)\s+adoption\b`; amend `\bto\s+amend(?:ed)?\b|\bbe\s+amended\b`; defer `\bto\s+(?:defer|delay|refer|table|continue|hold|carry)\b|\bbe\s+(?:deferred|delayed|referred|tabled|continued|held|carried)\b`; reconsider `\bto\s+reconsider\b|\bbe\s+reconsidered\b|\bto\s+override\b`; substitute `\bto\s+substitute\b`; procedural `\bexecutive\s+session\b|\bto\s+go\s+into\b|\bto\s+recess\b|\bto\s+adjourn\b|\bto\s+suspend\b`.

The role: let d be the declaration's role as now and m the motion's kind. The result is the declaration's always. d stands when it is `consent_block`, or when it is `adoption` and the declaration holds `application` (the denial form). Otherwise, when m is not None: if d is `unknown` or `procedural` (M2), the role is m; if d is `adoption` and m is not `adoption` (M1), the role is m. A declaration that itself names a specific motion (unanimous consent, amend, defer and so on) stands.

The trailing underscore: before headings are read from a passage, `^([ \t]*(?:RESOLUTION|ORDINANCE)[ \t]+NO\.[^\n]*?\d)_+[ \t]*$` is replaced by its first group. `vote_resolution_extractor.py` is not edited.

The number after the motion: for a vote that opens nothing, the first heading after `as amended as follows:` in its passage is its `number`.

The named matter, for a vote whose span has no introduction line and whose role is not procedural. A title is found by `(?:“\s*)?\ban?\s+(?:resolution|ordinance)\b(?!\s+(?:be|as|was|is)\b)`; its key is the lower-case letters and digits of what follows, cut at `”\s*,?\s*be\b`, `,?\s+which\s+motion`, `,?\s+and\s+upon\s+the\s+roll`, `\bupon\s+the\s+roll\b` or `\bbe\s+(?:referred|deferred|amended|adopted|reconsidered)\b`, the first 60 characters, and at least 20 or it is no key. The key is taken from the motion clause, or failing that from the last such title in the span before the motion. A named number is `(?:Resolution|Ordinance) No. <number>` in the motion clause. If there is a key or a named number: the unit is the unit of the nearest earlier non-consent vote whose passage's letters and digits hold the key or whose heading numbers hold the number; if none, the vote opens its own matter. If there is neither: the unit is the current matter, the unit of the most recent vote that has one; a vote that opens a document becomes the current matter. A procedural vote has unit -1.

`src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py` gain `sample-held` and `compare-sample` (M3), `rematch`, `sample-links` and `compare-links` (M5), as the Plan of Work describes them. `sample_passages` and its refusal of non-tuning lines stay as they are.

`src/docket/analysis/vote_item_match.py` (M5). `propose_links(passages: Sequence[VotePassage], text: str, items: Sequence[Mapping]) -> list[Proposal]`, one per passage, in order. `Proposal` is a frozen dataclass: `index`, `unit`, `kind` (`link`, `no_item`, `unlinked`), `item_ids` (a tuple; many for a consent vote, one otherwise, the first row of a merge group), `other_rows` (the rest of the merge group), `method` (`consent_section`, `amount`, `case_number`, `cited_number`, `text`, each possibly with `+order`; None unless `link`), `evidence` (the token or the scores), `reason` (for `no_item` and `unlinked`). `METHODS` lists the method names; a test asserts every proposal's method is one of them. The module imports `vote_passage` and `agenda_match.is_heading` and nothing of the matcher, the database or the web.

The item lines are those of `items-tuning.jsonl` and `items-held.jsonl`: the author read from them `clip`, `meeting_date`, `item_id`, `printed_number`, `title`, `description`; `section` and the consent marker are as part one's M3 wrote them, and the M5 session reads `list_items` in `vote_pilot.py` for the exact names. The passages lines: `vote_id`, `clip`, `meeting_date`, `class`, `index`, `unit`, `role`, `result`, `declared_result`, `number`, `opens_document`, `introductions`, `text`, `passage_chars`, `item_ids` (the stored active links).

Nothing in `src/docket/analysis/vote_matcher.py`, `minutes_parser.py`, `vote_resolution_extractor.py`, the worker, the web or any migration is changed by this plan.

## Open questions for the operator

Each has the default the plan takes if the operator says nothing.

1. The shape of the reader's second sample. Default: 30 votes a year across all reserve meetings and every rare vote reserve holds (about 107 rows to rule on), after which reserve is spent and nothing is left for a third measurement. The other shape: whole meetings (3, 3 and 5 of them, the 90 rows drawn inside them, and only the rare votes those meetings hold), which by the author's count leaves 2, 9 and 9 reserve meetings with 9, 120 and 91 votes unread, enough for a third measurement of 2016 and 2022 but not of 2010, at the price of 90 rows from eleven meetings.

2. A motion to override a veto. Default: read as `reconsider`, since the role vocabulary of migration 053 has no value for it and `procedural` would make it take no item. The alternative is a new role value, which is a migration and belongs to step 3.

3. The class of the final measurement. Default: held_out, which the records show unread by eye but for part one's author's look at the agendas of clips 952 and 1572 (item count, headings, first title); clip 1572 is left out of the final sample. The rulings file speaks of a "previously seen held-out quarter"; if the operator holds that held_out is seen, there is no unread class left for the rematch after reserve is spent on the reader, and the plan stops after M4 for the operator's word.

4. A reader that passes with rows ruled wrong. Default: the reader is not changed between its second measurement and the rematch; the misses are recorded for step 3. The alternative, mending them on tuning and going on unmeasured, is the operator's to allow.

5. The sizes. Default: the reader's sample about 107 rows; the tuning sample about 200 links and 60 unlinked or no-item votes (and a second of 90 that the operator need not rule on); the final sample up to 180 links (30 per method) and 60 unlinked or no-item votes (20 a year). The bar scaled to what is read: 175 of 180 overall, 29 of 30 per method, at most 3 of 60 unlinked that should have had a link. A method with fewer than 20 links in held_out cannot show 95% and is reported as too small; the default is that such a method stays off in step 4.

6. What "overall" is counted over. A consent vote yields hundreds of links (in held_out, by the stored links, 1,316 of them on 29 votes), so links counted one by one are mostly the consent agenda's. Default: the overall figure is reported four ways (as drawn; weighted by each method's share of proposals; each with and without the consent agenda's links) and the bar must hold in the weighted figure both with and without them.

7. The tuning gate. Default: the directing session asks for the word to spend held_out only if the tuning figures meet the bar by the operator's column.

## Revision notes

- 2026-12-28 (UTC): authored, as the part two that `plans/active/birmingham-vote-linking-pilot.md` names. Reason: the operator's rulings of 2026-12-28 on part one's hand-check (the reader mended and measured again on reserve before the rematch). Nothing executed.
