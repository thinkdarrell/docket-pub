# Birmingham vote linking, the three fixes: like items of one series told apart, stored items for the meetings that have none, a stricter test for links by words alone, and one blind measurement on five years not yet read

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub files each Birmingham City Council vote under the agenda item it was on. On production, after the first step of the mending effort was run on 2026-12-28, 4,685 of 10,520 Birmingham votes (44.5%) have an item and 5,507 wait for one. The effort's outline (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5) gives the rest to four steps: every agenda item its full text (step 2), every vote its own passage of the minutes (step 3), a rematch of the two (step 4), and hand rulings for what is left (step 5). A pilot tried steps 2 to 4 on three years (2010, 2016, 2022) on a local copy and built a matcher, `propose_links`. On its one measurement on meetings nobody had read the matcher missed the operator's bar: proposed links 118 of 122 right where 119 are asked, links by words alone 27 of 30 where 29 are asked, and of 59 votes it left without a link 27 had acted on an agenda item.

The directing session then recommended, and the operator answered "yes" on 2026-12-28 (recorded in the last operator entry of the Decision Log of `plans/active/birmingham-vote-linking-pilot-rematch.md`), that the next plan "hold three things before any rematch on production: a rule for like items of one series, stored items for the meetings that have none, and a stricter test for links by words alone, measured on years not yet read". This is that plan.

After it, these exist that do not exist now. The agenda-text command can give a meeting that has no stored item the items its agenda PDF prints, behind a flag that is off unless asked for. The matcher tells like items of one series apart by the words in which they differ, refuses three kinds of link by words alone that the pilot saw go wrong, and no longer gives the consent agenda's vote an item the minutes say was deferred or referred. Five more years of Birmingham (2009, 2013, 2014, 2018, 2021) stand on a second local copy with their items' full text and each vote's passage. And there is one measurement of the mended matcher on meetings of those five years that no session has read, each row read by two independent blind readers, set beside the operator's bar, with the operator's ruling on it.

What someone can see when it is done: `docs/research/2026-12-29-vote-linking-fixes/README.md` holds, per method, right of read on the final sample beside its threshold, which methods may be switched on in step 4, and the size and make-up of the hand-rulings queue; and `venv/bin/python scripts/vote_pilot.py rematch` prints the counts behind them again from the same files.

Nothing in this plan writes to production, deploys, or changes what the daily matcher or the worker does. Production is read once, read-only, by the directing session, to export the five years.

The milestones, stated up front. Ten, each one fresh session:

1. M1: stored items for the meetings that have none (the flag, its tests, the five such meetings of the pilot's years).
2. M2: the rule for like items of one series.
3. M3: the stricter test for links by words alone.
4. M4: the consent agenda's vote does not take an item the minutes dispose of otherwise; the pilot's three years by the mended rules.
5. M5: the five fresh years built on the second copy (no code).
6. M6: the sampling commands for two readers per row, the conventions, and the rehearsal sample drawn.
7. M7: the rehearsal reading, on the fresh years' tuning meetings.
8. M8: the mends the rehearsal asks for.
9. M9: the rules fixed, the final sample drawn from the held meetings of the fresh years and read.
10. M10: the close.

The operator's gates fall after M5 (only if a year is doubtful), after M8 (the word to fix the rules and spend the held meetings) and after M9 (the ruling on the bar). The directing session's export, load and fetches fall before M5.

## Progress

Ten milestones, each one fresh session. A completed entry is written as `- [x] (YYYY-MM-DD HH:MMZ) <text>` with the time the work was observed, never an estimate, and an entry's text is never reworded once written (decision `0037`; the judge in `docs/capabilities/judge-milestone.md` identifies entries by their text). Between milestones stand steps of the operator and of the directing session (the session that starts the milestone sessions); they are not entries here, and each is recorded in the Decision Log when it happens. As authored on 2026-12-29 (UTC), nothing has been executed.

- [x] (2026-12-29 02:42Z) M1: `scripts/match_agenda_text.py dry-run` and `apply` take `--insert-empty`, with which a meeting that has no stored item and whose cached agenda parses is given every item the agenda prints, and without which nothing changes; tests first; run on the pilot's copy for its five such meetings, with the item files written again and the figures of what the matcher then proposes for their votes.
- [x] (2026-12-29 03:10Z) M2: `propose_links` tells like items of one series apart by the words in which they differ and names the method `text+series`; tests first, from the minutes of the pilot's three years; the figures on every row of those years that has been read.
- [ ] M3: `propose_links` does not propose a link by words alone that is thin, that joins a resolution to an ordinance, or whose series designations differ, and says which; tests first; the figures on every read row.
- [ ] M4: the consent agenda's vote does not take a consent item whose document the minutes print under the clerk's own heading of matters deferred, referred or withdrawn and not in the consent stretch; tests first; the candidates of the pilot's three years read; and the three years' proposals by the mended rules, in all.
- [ ] M5: on the second copy, the agenda items of 2009, 2013, 2014, 2018 and 2021 hold the agenda PDF's text, the meetings with no stored item hold the agenda's items, each stored minutes vote is paired with its passage, and the rematch has run over every class; figures per year, and counts only for the held meetings.
- [ ] M6: `sample-links` draws from several classes with a size for each method and a cap for each consent vote, `merge-readings` makes one blind table from two readings and a third, the conventions and the readers' aids are committed, and the rehearsal sample is drawn from the fresh years' tuning meetings; the session prints counts and opens no row.
- [ ] M7: the rehearsal reading: every row of the rehearsal sample is read blind by two independent readers, the rows on which they differ by a third, the readings are committed, and only then compared; the keyed file holds a proposed verdict for every row and the README the figures.
- [ ] M8: the mends the rehearsal reading asks for, tests first, each kept or dropped by the plan's stated trade; the rehearsal rows scored again by program; the rematch over every class again, counts only for the held meetings.
- [ ] M9: the rules are fixed at a named commit; the final sample is drawn from the held meetings of the five fresh years only, read blind by two independent readers and a third where they differ, committed, and only then compared; `final-sample.tsv` holds a proposed verdict for every row and the README the figures the bar is measured by.
- [ ] M10: the close: the README's findings, `docs/specs/votes.md` and `docs/specs/item-text.md`, the decisions, and `docs/DEBT.md` (`D276` rewritten or cleared, a dated line on every row this work passes, new rows for what is left owed).

## Surprises & Discoveries

As authored on 2026-12-29 (UTC), nothing has been executed. The entries below are the author's, from trials run while authoring. Every trial read files only (`/home/thinkdarrell/docket-pub-runs/vote-pilot/out2/passages-tuning.jsonl`, `out/items-tuning.jsonl`, the cached minutes and agenda texts of tuning meetings of 2010, 2016 and 2022, and the committed samples under `docs/research/2026-12-28-vote-linking-pilot/part-two/`), opened no database, asserted that every clip read is of class `tuning`, and wrote nothing. The author's scripts are not committed (the authoring brief allowed the plan file alone), so each figure is the author's and reproduced by no one: the milestone that builds the rule counts it again by program, and a difference is a Surprises entry of that milestone, not a silent fix. "Read votes" are the 212 tuning votes with a blind reading of which item, in the two tuning samples of the pilot. The matcher is at `bdc3211` (sha256 of `src/docket/analysis/vote_item_match.py` begins `6dddd0c20f61`).

- Observation: a higher floor for links by words is a blunt tool. The two wrong links by words that the pilot's samples hold are both scored just over the floor (0.520 on tuning, 0.510 on the final sample), and so is a third the author found by reading.
  Evidence: over the read votes, floor 0.50 (as it stands): links right 127, wrong 2, no link and none read 74, no link and an item read 9; 490 of 741 votes linked, 178 by `text`. Floor 0.55: 125, 1, 75, 11; 474 linked, 164 by `text`. Floor 0.60: 121, 1, 75, 15; 467; 159. Floor 0.70: 119, 1, 75, 17; 451; 144. The 13 tuning units linked by `text` at a score from 0.50 to under 0.55 were all read by the author against the minutes: 11 right (appointments of named members to a board the item names, a contract, an ordinance), 2 wrong. The two wrong are a resolution of recognition, No. 1592-16 of clip 992, linked at 0.520 to a one-line notice of a veto (row 74 of the first tuning sample, wrong by the operator's column), and a resolution of condolence, No. 1110-16 of clip 980 (stored votes 5533 and 5534), linked at 0.540 to `An Ordinance rescinding Ordinance No. 15-9`, which no sample held. So a floor of 0.55 removes 2 wrong units and sends 11 right ones to the hand-rulings queue.
- Observation: what tells the two wrong links from the right ones in that band is that they share only stock word pairs with their item.
  Evidence: take the pairs of adjacent words of an item's text that stand in no other item of the meeting ("own pairs"). The wrong unit of clip 980 shares one with its item (`adopted by`), that of clip 992 two (`city clerk`, `resolution no`). Of the 186 tuning votes linked by `text` or `text+order`, the rule "score under 0.60 and fewer than three own pairs shared" takes the link from 4 votes, the four votes of those two units, and from no vote known right (57 of the 186 are known right, by a blind reading or by the author's). Without the score condition it would also take three known right (clip 470, three fund budgets whose items have one to three own pairs in all; clip 971, a resolution of recognition that is on the agenda in other words).
- Observation: a resolution linked to an ordinance is a second sign, free on tuning.
  Evidence: 143 tuning units linked by words show their kind on both sides (the unit's heading reads `RESOLUTION NO.` or `ORDINANCE NO.` within its first 400 characters, and the item's text opens `A Resolution` or `An Ordinance`); 142 agree, and the one that differs is the wrong unit of clip 980.
- Observation: a veto on amounts that disagree would cost right links and is not proposed. A veto on series designations that disagree fires on nothing in tuning.
  Evidence: 4 of the 152 tuning units linked by words print dollar amounts on both sides and share none; all four are right (clips 991 and 1543 by blind readings, 1004 and 482 by the author's): the agenda prints $34,314.00 where the minutes print $34,414.00, an agreement "not to exceed $5,000.00" is adopted at $10,000.00, a table prints its figures in brackets. Row 115 of the first tuning sample is the same thing on a vote left unlinked ($425,396.42 against $375,000.00). Three linked tuning units print a designation of the form `Series 2016A` on both sides and in all three the two sides share one. The pilot's unsettled bond ordinance (final sample rows 40 and 73, clip 949: `Series 2016-B` in the minutes, `Series 2016A` on the agenda) is of the held_out class of 2016 and the author did not run it.
- Observation: dropping the words that most of a meeting's units hold, and asking for a share of an item's rare words, do not help.
  Evidence: with words that stand in nine in ten of the meeting's units given no weight, the read votes come out links right 124, wrong 1, an item read and no link 12, worse than the floor of 0.55. The wrong unit of clip 992 holds more than six in ten of its item's rare words (the date and the number of the resolution vetoed are in the minutes too). The clerk's stock phrases of ceremony (`custom of this Legislative Body`, `adopted by reference`) stand in 35 tuning units, 32 of them unlinked and 3 linked by words, of which two are the wrong units and one is right at 0.657.
- Observation: the rule for a series, tried on tuning, settles two units and both are right; tuning holds few series.
  Evidence: 13 tuning units (18 votes) are `two_or_more`; in 9 of them `text` left two or more items within the lead. With the rule of M2 at a share of 0.6 and a lead of 0.3: clip 468, stored vote 9559, takes item 1 (shares 0.67 and 0.25; the blind reading says 1), and clip 470, vote 9554, takes item 8, the Corrections Fund budget (1.0 and 0.0; right by the author's reading: the minutes print `AN ORDINANCE TO ADOPT THE CORRECTIONS FUND BUDGET`). Left unsettled: clip 470 votes 9549 and 9550 (the blind reading says item 6; the unit holds every telling word of all three near items, 1.0 each, because the capital budget's ordinance names the other funds), clip 470 vote 9548, clips 447, 448 and 1559 (two different matters in one unit), and two pairs of items whose texts are the same (clips 483 and 955), which no words can tell apart. The series the pilot's final sample showed (clips 993, 945, 1578) are of the held_out class and the author did not run them; M2 does.
- Observation: whether a consent item's words stand in the consent stretch does not show the consent miss; where they stand outside it does.
  Evidence: of the 2,062 consent links of tuning, 71 are to an item whose score by words in the consent vote's own passage is under 0.5, and most of those are expense-account items, whose document is a list of names; of the 39 consent rows the tuning samples read, the one answered `no` scores over 0.5 and two answered `yes` score under. But 11 consent links, in 9 meetings (clips 448, 451, 483, 485, 937, 950 twice, 997 twice, 1009, 1602), are to an item whose words score at least 0.5 in a stretch of the minutes that belongs to no vote and holds a word of disposition, and under 0.5 in the consent passage. The author read the head of each stretch and no more: six stand under the clerk's heading `THE FOLLOWING MATTER(S) WERE DEFERRED`, `WAS REFERRED TO ... COMMITTEE` or `WAS INTRODUCED, READ, AND DEFERRED`; three are in the foot of the minutes after `ALL OTHER MATTERS WENT OVER`; two begin with a motion to suspend the rules. None of the 11 was in a sample. If all 11 are wrong, tuning's consent links are 2,051 of 2,062 right, 99.5%.
- Observation: the agenda of a meeting with no stored item parses, and with its items the matcher proposes links.
  Evidence: clip 985 is the one tuning meeting with paired votes and no stored item (8 votes). `parse_agenda` on `$OLD/agendas/985.txt` gives 69 items, 51 of them consent. With those as item lines `propose_links` proposes 6 of the 8 votes a link (the consent agenda's vote 51 items, one by `text` at 0.745, four by `amount`) and leaves 2 `no_candidate`. Two units are both given item 13 by the amount $30,000.00; the author did not read whether that is right. The pilot's tuning readings answered such rows `none` by convention, so they do not say.
- Observation: the five fresh years hold votes in meetings with no stored item.
  Evidence: the operator's `scripts/hide_heading_links.py check --city birmingham --by-year` on production after step 1's hide, 2026-12-28, as relayed to the author: 2009 votes 764, linked 181, source missing 46; 2013 595, 277, 0; 2014 754, 299, 12; 2018 544, 252, 0; 2021 416, 231, 39. `source missing` counts the votes of meetings with no agenda item: 97 of the five years' 3,073 votes.
The entries below are the M1 session's, 2026-12-29 (UTC), each from a command the session ran. Sources: `docs/research/2026-12-29-vote-linking-fixes/m1-figures.txt` and the three `m1-run-*.txt` transcripts beside it.

- Observation (M1): the old copy holds seven council meetings with no stored item, not five; the two more have no agenda and no vote, and nothing changes for them.
  Evidence: `m1-scripts/state.sql` before the applies lists clips 460, 954, 985, 988, 1541, 1563 and 1627 (votes 0, 14, 9, 0, 15, 0, 0). The 2022 dry run prints `skipped, no agenda=2` and `skipped: 2022-12-27 clip 1627 no agenda`, `skipped: 2022-07-12 clip 1563 no agenda`; `$OLD/agendas/1563.skip` and `1627.skip` each hold `no agenda`. After the applies the same query lists those two alone. The plan's five are the five that have a cached agenda.
- Observation (M1): the author's figures for the meetings with no stored item, counted again by program, all hold; one of the author's words does not.
  Evidence: the votes that were `no_items` are 36 (tuning 8, held_out 28, reserve 0); the pilot's totals over 1,470 votes are 986, 11 and 473 with 5,599 links (`consent_section` 4,731, `amount` 337, `case_number` 96, `cited_number` 26, `text` 386, `text+order` 23; `no_candidate` 369, `two_or_more` 65); clip 985 is given 69 items, 51 of them consent, and 6 of its 8 votes are proposed a link (the consent vote 51 items, one by `text` at `0.745 over 0.397`, four by `amount`) with 2 `no_candidate`. The author wrote that "two units are both given item 13 by the amount $30,000.00"; the proposals file gives item 13 to two votes of one unit (stored votes 5509, role `defer`, and 5514, role `adoption`, both `unit` 3), and no item of any of the five meetings is given to two units.
- Observation (M1): the 18 final-sample rows of clips 954 and 1541 are 11 answered with a number and 7 answered `none` in the blind table, not 12 and 6; the twelfth `should link` of the keyed file is the consent agenda's vote.
  Evidence: `final-sample-blind.tsv`, column `item`: rows 42, 54, 57, 58, 87, 150, 151, 158, 162, 163 and 167 hold a number, rows 133, 141, 142, 145, 169, 177 and 181 hold `none`. `final-sample.tsv`, column `operator`: `should link` on 12 rows (the 11 and row 133), `right` on 6. Row 133 is stored vote 2575, the consent vote of clip 1541, whose blind note reads "no single item number answers it".
- Observation (M1): with the agenda's items stored, the pilot's matcher links every sampled vote of those two meetings that a blind reader gave a number, to that number, and gives no link to any of the six resolutions from the floor.
  Evidence: `m1-figures.txt`: `read a number, now linked to that number: 11` (8 by `amount`, 2 by `text`, 1 by `case_number`), `read none, now no link: 6`, `read none (the consent agenda's vote), now the consent items: 1`. No rule was adjusted on these rows. Over the old years: votes proposed a link 986 to 1,013, unlinked 473 to 446, `no_items` 36 to 0, `no_candidate` 369 to 378, links 5,599 to 5,774; `votes of every other meeting whose proposal line differs from the pilot's: 0`.
- Observation (M1): a second apply that has nothing to write writes no record file, so the second apply's evidence is its printed line.
  Evidence: `m1-run-02-apply-twice.txt`: each of the three second applies prints `meetings with no stored item given the agenda's items=0 items=0` and `meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0`; `$OLD/out3/` holds `agenda-applied-2010.jsonl` (1 line), `-2016` (3) and `-2022` (1) and no `agenda-applied-second-*.jsonl`.
The entries below are the M2 session's, 2026-12-29 (UTC), each from a command the session ran or from minutes it read. Sources: `docs/research/2026-12-29-vote-linking-fixes/m2-figures.txt`, `m2-variants.txt` and `m2-run-01-rematch.txt`. Every figure is on rows the rule was built or adjusted on.

- Observation (M2): with 0.6 and 0.3 the rule links six of the twelve final-sample rows to the item read, not eight, and no constant and no use of the caption reaches the other six.
  Evidence: `m2-figures.txt`: `of the twelve: link to the item read=6, stay two_or_more=6, link to another item=0`. The six are the five quit deeds of clip 945 (rows 52, 55, 60, 70, 75) and row 16 of clip 993. Rows 56, 67, 78 and 103 of clip 993 stay because beside each fund's own item stands item 23, "TO ADOPT THE BIRMINGHAM FUND BUDGET", whose one telling word is `birmingham`, which every ordinance holds (`item 15: score 0.974, 3 of 3 telling; item 23: score 0.934, 1 of 1 telling`): two shares of 1.0, which no threshold separates. Rows 59 and 165 of clip 1578 stay because `text` scores the other plan's item under the floor (`item 1: score 0.536; the second: 0.441`), so there is one near item and the rule is for two or more. `m2-variants.txt`: share 0.5, 0.75, lead 0.5, 0.2, 0.15, 0.05 each give `of the twelve rows: 6`; the caption gives 1.
- Observation (M2): the author's counts for tuning hold when counted again by program, and the three worked cases are as the plan states them.
  Evidence: `m2-figures.txt`: tuning `two_or_more` before, 12, 3 and 3 votes in 2010, 2016 and 2022 (18 votes; 13 units by the list of units), of which `text` left two or more near items in 9. Clip 468 unit 1: `item 2: score 0.641, 2 of 8 telling; item 1: score 0.632, 4 of 6 telling`, taken to item 1 at `0.667 over 0.250`. Clip 470 unit 15: `item 8: score 0.966, 3 of 3 telling; item 9: score 0.821, 0 of 2 telling`, taken to item 8. Clip 470 unit 10: 12 of 12, 4 of 4 and 3 of 3, nothing taken. One difference from the author's "settles two units" on tuning: the rule also takes clip 937 unit 2 (stored vote 5869), which agenda order had linked to the same item 17 and which is therefore not among the `two_or_more`.
- Observation (M2): three votes that agenda order linked are now linked by the series rule, to the same items, because the plan has the series rule asked first.
  Evidence: `m2-figures.txt`: `text+order->text+series=3`: clip 937 vote 5869 (item 17; read item 17 in both tuning samples), clip 1006 votes 5262 (item 64, `0.667 over 0.333`) and 5264 (item 66). `votes linked before and now linked to another item: 0`. `text+order` falls from 23 votes to 20.
- Observation (M2): a link by the series rule takes its item from the consent agenda's vote, as a link by any other method does.
  Evidence: clip 957: stored vote 5593 (Resolution No. 873-16, "Central Library Hydraulic Elevator Power Unit Upgrade (Elevator #1)", adopted by its own roll call) is given item 34, a consent item, and the consent vote 5575 goes from 26 items to 25. The next vote, 5594 (No. 874-16, `Elevator #2`, item 35 by the session's reading), stays `two_or_more`, because its document prints "One (1) proposal submitted" and so holds the `1` that is item 34's one telling word as well as its own `2`; the consent vote still takes item 35.
- Observation (M2): an item whose only telling word is a word every document holds can win for no good reason. The rule as built made no wrong link that way on the old years; a wider variant did.
  Evidence: clip 993 row 16 links to item 23 at `1.000 over 0.333` because the other near item, the General Fund's, has two of its three telling words missing, not because `birmingham` tells anything. With an item under the floor and within the lead counted as near (`m2-variants.txt`), clip 1559 unit 2 (stored votes 2479 and 2480) is taken to item 16, "TO ADOPT THE BIRMINGHAM FUND BUDGET", at `1.000 over 0.250`; the session read the unit: it is Resolution No. 1169-22B, a resolution recognising Mr. Wilbur Jackson and "the 50th Anniversary of the integration of collegiate football at The University of Alabama". No sample read it; by the session's reading that link is wrong.
- Observation (M2): a one-character telling word decides two of the rule's links.
  Evidence: clip 957 unit 18, `item 34: 1 of 1 telling; item 35: 0 of 1 telling` (the words are `1` and `2`); clip 1002 unit 1, items 29 and 30, "Refunding Bonds, Series 2016-C" and "Series 2016-D" (the words are `c` and `d`), where the 56,717 characters of the unit of Ordinance No. 16-210 hold no `d` standing alone, and the unit of No. 16-211 holds both and is refused. Both links are right by the session's reading of the minutes.
- Observation (M2): adjacent pairs of words would tell clip 993's budgets apart, and would also link the capital budget that names every fund.
  Evidence: `m2-variants.txt`, "words, and pairs where words take nothing": `units taken=44 votes=56 | votes with a blind reading: to the item read=29 to another item=0 | of the twelve rows: 10`. Of the 27 units it adds, 15 are units agenda order already links to the same item (twelve of clip 957, three of clip 470) and 12 are new links: eleven budgets of clip 993 (units 4 to 11 and 14 to 16; rows 67, 103, 78 and 56 among them, as read) and clip 470 unit 10 (item 6 at `0.909 over 0.500`; the blind reading says 6). Seven of the twelve have no reading.

## Decision Log

As authored on 2026-12-29 (UTC), nothing has been executed. The entries below are the author's.

- Decision (author): one plan holds the three fixes and their measurement, in ten milestones, and names what follows it instead of a part two.
  Rationale: the operator's "yes" was to fixes "measured on years not yet read"; a plan that ended at rules tuned and unmeasured would leave the one thing the pilot lacked still lacking. Each milestone is cut smaller than the pilot's (its M6 mended rules and read two samples in one session and went through two compactions): here building a rule, drawing a sample, reading it and mending are four different sessions. What would make a second plan is said under "What follows this plan".
  Date/Author: 2026-12-29, the author.
- Decision (author): the fresh years are 2009, 2013, 2014, 2018 and 2021, on a second local copy named `docket_pilot_fixes` in a run directory of its own.
  Rationale: the measurement must be on years not yet read, and 2010, 2016 and 2022 have no unread class left. Five years because the methods that make few links make about one link in fifty votes each (26 `cited_number` and 23 `text+order` links in the pilot's 1,470 paired votes), and a method needs 20 read rows to show 95%: by the pilot's rates the held half of five years (about 1,450 paired votes) gives about 26 and 23, where three years would give about 16 and 14. These five because they span the three kinds of stored text (2009 and 2013 of the years whose rows are mostly bare markers, 2014 and 2018 of the years whose titles were stored mis-decoded, 2021 of the later years), hold no meeting of a known twin pair (`D263` names clips of 2010, 2011, 2012, 2016 and 2020, and clip 1219 of 2019), and leave 2008, 2015, 2017, 2019 and 2023 wholly unread, one or two of each kind, for the measurements still to come (the outline's closing sample of 300 links; the reader's next measurement, `D277`). The cost is under "What it costs to bring the five years in".
  Date/Author: 2026-12-29, the author.
- Decision (author): in the five fresh years the class rule of decision `0165` holds unchanged: `tuning` meetings (classes 2 and 3 of the rule) may be read from M5 on; `held_out` and `reserve` meetings together are the held meetings, read by nobody until M9's sample, and both are spent on that one sample.
  Rationale: a meeting is spent once any of its rows is read, and the small methods are spread thinly over most meetings, so a sample that reaches 20 rows of each cannot leave a quarter untouched. Decision `0165` asks that the cost of drawing on `reserve` be said each time: after M9 the five years hold no unread meeting, and a later measurement draws on the years left unread. The operator may hold `reserve` back at the gate after M8 (Open question 3); the methods that then have under 20 rows stay off.
  Date/Author: 2026-12-29, the author.
- Decision (author): for this plan every meeting of 2010, 2016 and 2022 on the pilot's copy is tuning data for the matcher, the twins apart: its held_out and reserve meetings may be read freely from M1 on.
  Rationale: decision `0165`: "A class is spent, for every later sample, once its rows have been read." Both classes are spent (`D269`), nothing can be measured blind on them again, and the cases the three fixes are about lie there: the series of clips 993, 945 and 1578, the two meetings with no stored item (954 and 1541), the floor resolution of clip 1003 and the bond ordinance of clip 949 are all held_out. A rule cannot be given a test on minutes its session may not open. The author did not use this licence: the author's trials read tuning meetings only. Open question 1.
  Date/Author: 2026-12-29, the author.
- Decision (author): every figure taken on rows a rule was built or adjusted on is reported as "adjusted on", never as a score. The only scores of this plan are the rehearsal's first comparison (M7, before any mend from it) and the final sample (M9).
  Rationale: `skills/plan-author/SKILL.md`: a figure graded on a sample is stated over the members that could have failed. The rows of the pilot's three samples named in M2 to M4 pass by construction once their rule exists.
  Date/Author: 2026-12-29, the author.
- Decision (author): a stricter test is kept when, on the read rows it is tried on, it sends at most five right links to the hand-rulings queue for each link not right that it removes; a rule that makes new links (the series rule, a mend of M8) is kept only if it makes no link known wrong on those rows.
  Rationale: the operator's rule for the bar counts proposed links, and a vote left unlinked goes to hand rulings and is not pass or fail; the operator's recorded words on that are "more rulings in 5 should be fine". The pilot's M6 stopped mending when a mend "cost as many or more right links than it gained", which weighed a wrong link the same as a right one sent to the queue; at a bar of 97% one wrong link outweighs thirty-two right ones. Five to one is the author's proposal and the operator's to change (Open question 5).
  Date/Author: 2026-12-29, the author.
- Decision (author): the unmended kinds of miss of the passage reader (`D277`) stay with step 3. `src/docket/analysis/vote_passage.py` is not edited by this plan.
  Rationale: the reader passed its second measurement by the operator's column (89 of 90 where 86 were asked) and the operator's "yes, continue with your rec" sent it to the rematch unchanged with the `role_unknown` safeguard, which stays. A reader changed here would have to be measured blind again, a second sample and a second gate on meetings this plan needs for the links; `D277`'s own trigger is "the plan of step 3 ..., or the next plan that changes `read_passages`", and this plan is neither. What this plan does about the reader: its one kind of miss that made a wrong link in the pilot (a document printed with no introduction line; one row in 200) is counted in the samples by kind, as "the reader's", against the method that made the link; and M5 prints the reader's health figures for each fresh year (the share of stored votes paired, with a declaration, of role `unknown`), because the reader has only ever been measured on three years, and a year that falls out of range is the operator's gate after M5.
  Date/Author: 2026-12-29, the author.
- Decision (author): of the item side's gaps (`D278`) this plan takes the first, meetings with no stored item, and on local copies only. The rest stay with step 2: stub rows, addendum items, the consent mark, one item on several rows, items whose agenda words are not the document's.
  Rationale: stored items for such meetings are one of the three things the operator agreed, and the matcher cannot be measured on those votes without them. The others need a source the agenda PDF is not (an addendum document, the minutes) or a decision about what production stores, which is the design of step 2 and `D278`'s trigger ("the authoring of the plan for step 2"). This plan measures what they cost instead of mending them: a sampled vote left unlinked whose true item is a stub or is not in the item file is reported by that kind. What only the minutes say of a consent item (`D278`, item 4) is taken up on the matcher's side by M4, because it is the consent miss `D276` names.
  Date/Author: 2026-12-29, the author.
- Decision (author): `--insert-empty` is built into `scripts/match_agenda_text.py`, off by default, and this plan runs it on local copies only. Whether and when it is run on production is step 2's and the operator's.
  Rationale: the command is the operator's tool for the item text of 2024 to 2026 (`docs/runbooks/birmingham-fix-the-record.md`), not part of the daily path, and it is the tool step 2 will run; items made by any other road on the copy would be measured and then built again. With the flag off every line of the runbook does what it did, and a test pins that. On production the flag would add agenda items to meetings that have none, which the item pages, the search index and the item pipeline all read; this plan traces none of those readers and says so in the debt row M10 writes. Open question 7.
  Date/Author: 2026-12-29, the author.
- Decision (author): the twins' cleanup (`D263`) is not this plan's.
  Rationale: the operator's words are "a deduplication and cleanup plan is required before Steps 4–5 run in production"; this plan runs nothing on production, the five fresh years hold no known twin, and the four twin meetings of the pilot's years stay out of every file as before. If `passages` reports a meeting of a fresh year that shares its minutes with another, M5 leaves both out and says so.
  Date/Author: 2026-12-29, the author.
- Decision (author): each row of the rehearsal sample and of the final sample is read by two independent blind readers, and by a third where they differ; one conventions file, committed before either sample is read, serves both samples unchanged.
  Rationale: the pilot's record of what its measurement did not show: 153 of the final sample's 181 rows rested on one blind reader and the program agreeing; readers of the first tuning sample shared scratch space; no reader saw every row; and a meeting with no stored item was answered two ways in two samples. Two readings of every row make a reader's slip that agrees with the matcher show as a difference between readers; the conventions' hash is recorded at M6 and checked at M7 and M9.
  Date/Author: 2026-12-29, the author.
- Decision (author): decision numbers and debt row ids are not fixed in this plan. M10 takes, for each, the lowest number above every one spent on `origin/main` and on every open pull request at the time (row `D70` of `docs/DEBT.md` is why), and says which it took.
  Date/Author: 2026-12-29, the author.
- Decision (author): no milestone moves this plan to `plans/completed/` or writes the closing retrospective; that is the directing session's, after the operator's last word. No milestone pushes, opens a pull request, or merges.
  Date/Author: 2026-12-29, the author.
- Decision (M1 session): the starting run of `./tools/verify` was not made; the baseline is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` lets the run be read from the plan when the plan names a commit a passing run was made on and nothing but the plan differs from it. "Work in flight, and sequencing" names `0c219cd` (`verify: all 7 checks passed in 111s.`). Observed at the session's start, HEAD `f46fbd8`: `git status --short` printed nothing and `git diff --stat 0c219cd HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): the new tests, committed failing before the code. Observed: `DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/services/test_agenda_text.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE` printed `17 failed, 258 passed, 1 warning in 17.67s`, exit 1. The 17 are the new tests that call `plan_window(..., insert_empty=...)` or the script with `--insert-empty` (16 in `tests/services/test_agenda_text.py`, among them the plan's five; one in `tests/services/test_vote_pilot.py`, the plan's sixth) and the test of the docstring's `requeue` example. One new test passes before the code and is meant to: `test_script_without_insert_empty_does_what_it_did` pins what the script does without the flag (the lines printed, the keys of the saved plan file, that `plan_window` is called with four values and no name), so it holds on both sides of the change.
  Rationale: the plan's first test, as worded ("`plan_window` without the new argument skips it with `no stored items`, as today"), would pass before the code. So that the six fail at the commit that adds them, as the M1 acceptance asks, the test `test_plan_without_insert_empty_skips_a_meeting_with_no_stored_item` also asserts that the argument given as `False` is the argument not given, which is a `TypeError` before the argument exists. The six, by name: `test_plan_without_insert_empty_skips_a_meeting_with_no_stored_item`, `test_plan_with_insert_empty_gives_a_meeting_with_no_stored_item_every_item_its_agenda_prints`, `test_apply_of_a_whole_agenda_inserts_its_items_and_a_second_plan_has_nothing_left`, `test_a_meeting_with_no_stored_item_and_no_marker_in_its_agenda_is_still_skipped`, `test_a_meeting_that_has_stored_rows_is_planned_the_same_with_and_without_insert_empty`, and, in `tests/services/test_vote_pilot.py`, `test_items_inserted_from_the_agenda_alone_are_listed_by_their_agenda_numbers_and_none_is_a_heading`.
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): three things the plan's wording of `insert_empty` left open, settled inside the milestone.
  Rationale: (1) Without the argument the plan a caller gets holds no new key: `totals["meetings_given_items"]` is set only when `insert_empty` is true, and `"whole_agenda"` stands only on an entry planned from its agenda alone. The plan says "the totals gain `meetings_given_items`"; a key added to every plan would change the first line of the file `dry-run --out` saves with the flag off, and the rule is that without the flag nothing changes. `test_plan_without_insert_empty_skips_a_meeting_with_no_stored_item` and `test_script_without_insert_empty_does_what_it_did` pin the keys of the plan and of the saved file as they were. (2) The script passes `insert_empty=True` to `plan_window` only when the flag is given, and otherwise calls it with the four values it always passed, so an existing test that replaces `plan_window` with a function of positional arguments (`test_script_apply_exits_1_when_a_meeting_faulted`) is untouched and the call without the flag is the old call; pinned by the same test. (3) A meeting with no stored item whose agenda prints a number twice is skipped with `number twice in PDF`, as a meeting with rows is: its two items would take one `external_id` and the second would be dropped by `ON CONFLICT ... DO NOTHING` without a word. The plan names only the no-marker case; pinned by `test_with_insert_empty_an_agenda_that_prints_a_number_twice_is_skipped_as_any_other`. With the flag, a meeting with no stored item and no marker in its agenda is skipped with `no marker found in the text` (without the flag it is still `no stored items`, since the agenda is not parsed).
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): the code of `--insert-empty`, after the failing tests. Observed with the code in place: the same pytest line printed `275 passed, 1 warning in 15.88s`, exit 0 (17 failed, 258 passed at the commit before). No assertion was added to a test after the commit that holds the tests failing, up to this commit.
  Rationale: the M1 acceptance (the tests fail at the commit that adds them and pass at the milestone's end).
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): the removal check, on the clean tree at `41b218c`. Observed: `tools/removal-check tests/removals/birmingham-vote-linking-fixes/m1.json` printed first `removal-check: commit 41b218c3f06f tree clean | removals tests/removals/birmingham-vote-linking-fixes/m1.json sha256 1c6953818893 | 27 removals | 2 test sets | timeout 300s` and last `removal-check: 27 tried: 27 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0. The whole output is `docs/research/2026-12-29-vote-linking-fixes/m1-removal-check.txt`.
  Rationale: the new tests passed on the first run of the code, so each rule was taken out alone: 14 removals in `src/docket/services/agenda_text.py` (the default, the skip with and without the argument, which meetings are planned from the agenda alone, the two keys, the no-marker and number-twice skips, every item an insert and in order, the two totals, the `continue` that keeps the inserts; one of them run against `tests/services/test_vote_pilot.py` to show the item file's test reads rows the argument made) and 13 in `scripts/match_agenda_text.py` (the call with and without the flag, the printed lines with and without it for each sub-command, each count on them, the flag on each sub-command, the `requeue` example). None survived, so no assertion was added after the commit that holds the tests failing.
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): what was written to which database. To the old copy `docket_pilot_votes` and to no other database: 354 rows inserted into `agenda_items` for clips 460 (64), 954 (81), 985 (69), 988 (83) and 1541 (57), by `apply --insert-empty --yes` run once for each of 2010, 2016 and 2022 from `m1-scripts/02-apply-twice.sh`, after the guard lines and the dump `$OLD/out3/copy-before-fixes-m1.dump` (8,027,240 bytes, sha256 `c7f0becf96b894f9600c985941aa8ef5f87cc877a9e9a9c42b376cea3cd8b704`). No row was updated (`rows updated=0` in each year). Observed before and after, by `m1-scripts/state.sql`: `agenda_items` 9,754 then 10,108; `meetings` 268, `votes` 1,551 and `vote_agenda_items` 6,914 both times; the md5 of every `agenda_items` row whose `external_id` is not `agenda-%` (`936f9b75...`), of every `votes` row (`c929ffce...`) and of every `vote_agenda_items` row (`07c64af3...`) the same both times; the database 63,567,551 then 63,723,199 bytes. The developer's database `docket_db` was not opened by any command of the session: each script's guard prints the database the application's own connection names and stops when it is not the copy, and it printed `docket_pilot_votes` each time. The tests ran on `docket_test_*` databases that `tools/test-db`, `tools/removal-check` and `./tools/verify` made.
  Rationale: the plan's M1 and its standing rules name this as the one write of the milestone.
  Date/Author: 2026-12-29, the M1 session.
- Decision (M1 session): the 18 final-sample rows are reported by the blind table's own column, 11 and 7, with row 133 set apart, and not forced into the plan's 12 and 6.
  Rationale: the plan asks for "the proposal set beside the blind reading's answer (the printed number the reader took from the agenda's text, or `none`)" and expects 12 answered with a number; the blind table holds 11 (Surprises). Row 133 is the only row not as the reading says, and the session read its minutes: the consent vote's passage prints 50 headings `RESOLUTION NO.` or `ORDINANCE NO.` and the proposal takes 50 of the agenda's 51 consent items, the one left out being item 25, which the minutes adopt apart as Ordinance No. 22-48 and the matcher gives to that vote (row 150). The 50 links were not checked one by one.
  Date/Author: 2026-12-29, the M1 session.
- Decision (M2 session): the starting run of `./tools/verify` was made, not read from the plan. Observed at HEAD `8655e00`, before any edit: `verify: all 7 checks passed in 112s.`, exit 0.
  Rationale: `skills/plan-execute/SKILL.md` lets the run be read from the plan only when nothing but the plan differs from the tree a passing run measured. The plan names `6ea3f19` "with one uncommitted change" for M1's closing run; `git status --short` printed nothing and `git diff --stat 6ea3f19 HEAD -- . ':(exclude)plans'` printed two files (`m1-figures.txt` and `m1-scripts/04-figures.py`, 37 insertions and 1 deletion), so the run was made.
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): the fixtures and the tests of the series rule, committed failing before the code. Observed on this commit's tree: `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit/test_vote_item_match.py -q -p no:cacheprovider -rfE` printed `18 failed, 94 passed, 1 warning in 1.74s`, exit 1. The 18 are 17 of the 23 new tests and the existing `test_every_method_named_is_one_of_the_methods`, which now asks `METHODS` for `text+series`. Six new tests pass before the code and are meant to, because each asserts that nothing is taken: two items of one text, an item whose every word another holds, a document that names every member of the series, one that names none, a token that names the item first, and the two urban renewal plans of clip 1578.
  Rationale: the fixtures are the minutes of clips 945, 993 and 1578 (103,151, 246,277 and 43,101 bytes) and the item lines of clips 470, 945, 993 and 1578 cut whole from `$OLD/out3/items-tuning.jsonl` and `items-held.jsonl` (13, 57, 96 and 31 lines); the sha256 and the byte count of each are in the test file. The item lines of clip 468 already in the tree are byte for byte the lines `$OLD/out3/items-tuning.jsonl` holds for it (`cmp` silent), and the minutes of clips 468 and 470 in the tree are the run directory's (`cmp` silent), so they were not copied again. "What the matcher gave before" is shown in each test of a link by switching the rule off (`SERIES_SHARE` set over one, which no share reaches) and asserting `two_or_more`. The plan says the twelve rows' item is what "the operator's column" holds; that column holds `should link` on all twelve and names no item, so each test takes the printed number of the blind table (`final-sample-blind.tsv`, column `item`). The session read the minutes of each row to write its test.
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): the series rule, as the plan states it, with `SERIES_SHARE` 0.6 and `SERIES_LEAD` 0.3 on the unit's whole text; and two test files outside the milestone's stated scope changed because the plan's own instructions break them. Observed with the code in place: the pytest line above printed `112 passed, 1 warning in 1.90s`, exit 0 (18 failed, 94 passed at the commit before), and `tests/unit/test_vote_item_match.py tests/services/test_vote_pilot.py tests/unit/test_vote_passage.py` together printed `499 passed, 1 warning in 6.28s`.
  Rationale: the rule is `_series` in `src/docket/analysis/vote_item_match.py` and is asked where `text` leaves two or more near items and no token named one; a share is an exact fraction, so a share of exactly 0.6 and a lead of exactly 0.3 pass (seven tenths less four tenths is under 0.3 in floating point). Its links stand in `chosen`, with the links of agenda order, so a unit it places is no neighbour that order reads and the consent agenda's vote does not take its item. `text+series` stands last in `METHODS`, so the lines `rematch` and `sample-links` print keep their order and gain one entry. That one entry is why four tests of `tests/services/test_vote_pilot.py` that pin those printed lines and count dictionaries failed with the code; each gained `text+series=0` (or its line) and nothing else, and no file of the service or the script was changed. And `tests/unit/test_vote_passage.py::test_every_minutes_text_of_the_mend_is_the_one_copied` asserts that `tests/fixtures/minutes/pilot/` holds the reader's fixtures and no other file, so it failed from the commit that copied the three minutes there as the plan directs (observed on that commit's tree with the two other files: `19 failed, 480 passed`, the nineteenth being this test); it now leaves out a named set, `MATCHER_MINUTES`, of the three clips. M3 and M4 copy more minutes to the same directory and will meet the same test.
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): the removal check, on the clean tree at `bcc369d`. Observed: `tools/removal-check tests/removals/birmingham-vote-linking-fixes/m2.json` printed first `removal-check: commit bcc369d733fa tree clean | removals tests/removals/birmingham-vote-linking-fixes/m2.json sha256 51d5360451c4 | 20 removals | 1 test sets | timeout 300s` and last `removal-check: 20 tried: 20 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0. The whole output is `docs/research/2026-12-29-vote-linking-fixes/m2-removal-check.txt`.
  Rationale: six new tests pass before the code, so each clause was taken out alone: the method in `METHODS`; each threshold raised and lowered; the common words taken over the near items and not the whole agenda; the telling words less the common words; the stop where a near item has no telling word; the exact fraction; the ranking; the lead over the second highest share and not the lowest; each half of the condition; the evidence; the whole text and not the caption; the method's name; that a unit the rule places is no neighbour of agenda order; that its links are proposed; that it is asked before order; and that the near items are over the floor. None survived. Two of the twenty (the share lowered to 0.4, the lead lowered to 0.2) failed only the test that states the two constants: the cases built at exactly two fifths and one fifth do not pass a threshold of 0.4 or 0.2 in floating point, so those two removals were pinned by the constants' own assertion and by no case of behaviour. Two assertions were therefore added after the commit that holds the tests failing, one to each of `test_the_share_is_of_the_telling_words_and_must_reach_the_threshold` (one telling word of two, a half, takes nothing) and `test_the_share_must_lead_every_other_near_items_by_the_lead` (four of four against three of four, a lead of a quarter, takes nothing), and the check was run again; the second run is the next entry.
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): the removal check run again, on the clean tree at `0a84ab1`, with the two assertions in. Observed: `tools/removal-check tests/removals/birmingham-vote-linking-fixes/m2.json` printed first `removal-check: commit 0a84ab15adb1 tree clean | removals tests/removals/birmingham-vote-linking-fixes/m2.json sha256 51d5360451c4 | 20 removals | 1 test sets | timeout 300s` and last `removal-check: 20 tried: 20 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0. The share lowered to 0.4 and the lead lowered to 0.2 now each fail 2 of the 112 tests where they failed 1.
  Rationale: the acceptance is the run on the tree the milestone ends with. The whole output is `docs/research/2026-12-29-vote-linking-fixes/m2-removal-check.txt`; the first run's is `m2-removal-check-first.txt`.
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): the rule is kept as the plan states it, with 0.6 and 0.3 on the whole text; no variant is built, and the six rows it cannot link stay in the queue with tests that assert `two_or_more`.
  Rationale: the plan lets the session change the two constants or read the caption when fewer than 8 of the 12 rows link, and asks a Decision Log entry for a rule of another kind. Observed (`m2-variants.txt`; 69 units, 88 votes, 39 of them with a blind reading): as built, 17 units, 8 read votes to the item read and none to another, 6 of the twelve rows. No constant gains a row: share 0.5 the same 17 units; share 0.75 or lead 0.5, 15 units; lead 0.2 or 0.15, 18 units (one more, clip 448 unit 12, unread) and still 6 rows; lead 0.05, 19 units with one link the blind reading says is wrong (clip 1532 vote 2635 to item 26, read 20). The caption: 16 units, 1 of the twelve rows, and row 78 (clip 993 vote 5403) given to item 23 where item 20 was read, with four more budgets of that meeting given to item 23; it makes a link known wrong and is dropped by the plan's trade. Two rules of another kind were measured and not built. Counting an item under the floor as near links rows 59 and 165 (8 of the twelve) and makes a link the session read as wrong (clip 1559 votes 2479 and 2480; Surprises); it is a rule about one weakly held item, not about a series, and is dropped. Adjacent pairs of words, asked where the words take nothing, links 10 of the twelve rows and no read row wrongly; it is not built because (1) it links clip 470 unit 10, the capital budget that names every fund, which the plan's third worked case and the directing session's brief for this milestone say the rule must refuse, (2) what it adds beyond a change of method is twelve units of two budget meetings, seven of them unread, which is a rule fitted to two meetings, and (3) a vote left unlinked goes to hand rulings while a wrong link counts against the bar. It is set down in Surprises for M8 and the operator to weigh on meetings not yet read. By the plan's trade the rule as built is kept: it makes no link known wrong on the read rows (9 sampled rows, all as read) and none the session found wrong by reading the minutes of every other link it makes (19 votes).
  Date/Author: 2026-12-29, the M2 session.
- Decision (M2 session): M2's rematch is written to `$OLD/out3/m2/` and not over M1's files; M2 wrote to no database.
  Rationale: the plan names `$OLD/out3/` for the new keyed files and does not name where M2's proposals go; M1's `m1-figures.txt` records the sha256 of the three proposals files under `$OLD/out3/` and its script reads them, so writing over them would leave M1's figures unreproducible. Observed (`m2-run-01-rematch.txt`): after the run the three files under `$OLD/out3/` still have M1's sha256 (`6b52f0ba...`, `5a011fd7...`, `0cf10db0...`); M2's are `d3214d70...`, `d6d89122...` and `44900cdd...` (741, 396 and 333 lines), each written a second time to another directory with `cmp` silent. `01-rematch.sh` and the figures scripts set `DATABASE_URL` to a host that does not exist, so no command of M2 on the run directory could open a database, and none failed; the tests ran on `docket_test_*` databases that `tools/test-db --suffix m2`, `tools/removal-check` and `./tools/verify` made. Final-sample row 133 (the consent vote of clip 1541, which M1 set apart) cannot be a row of `compare-links` either way and is left out of the tallies and named in `m2-figures.txt`.
  Date/Author: 2026-12-29, the M2 session.

## Outcomes & Retrospective

As authored on 2026-12-29 (UTC), nothing has been executed and there is no outcome to record. Each milestone adds a dated paragraph here when it lands. The closing entry is written by the directing session, not by M10.
M1, 2026-12-29 (UTC). `scripts/match_agenda_text.py dry-run` and `apply` take `--insert-empty`, off unless given; `plan_window` takes `insert_empty`. Without it the plan, the printed lines and the saved plan file are what they were, pinned by tests (the script calls the service with the four values it always passed). On the old copy the five meetings with no stored item and a cached agenda were given 354 items (clips 460, 954, 985, 988, 1541), nothing else was written, and a second apply inserted nothing. With those items the pilot's matcher, unchanged, leaves no vote `no_items` (36 before): 27 of the 36 are proposed a link and 9 are `no_candidate`. On the 18 final-sample rows of clips 954 and 1541, which no rule was adjusted on, all 11 rows a blind reader answered with a number are linked to that number, the 6 resolutions from the floor get no link, and the consent vote takes 50 consent items. Not shown: the 18 proposals of clips 954 and 985 outside the sample are unread, and the consent vote's 50 links were not checked singly. Gap against the plan's wording: the blind table holds 11 numbered rows and 7 `none`, not 12 and 6 (Surprises). `D246` part (b) is mended in the docstring; part (a) is untouched, as the plan says. Next is M2.
M2, 2026-12-29 (UTC). `propose_links` asks, where `text` leaves two or more near items and no token named one, which item's telling words the unit's text holds, and links at a share of 0.6 and a lead of 0.3 with the method `text+series`, before agenda order; the rule is the plan's as written. On the old years it links 27 votes of 17 units (24 that were `two_or_more`, 3 that agenda order had linked to the same item); `two_or_more` falls from 65 votes to 41; no vote linked before is linked to another item. Eight of the 27 have a blind reading and are as read; the other nineteen the session read against the minutes and found none wrong. All of it is adjusted on: the rule was built on these meetings. Shortfall against what the plan hoped: six of the twelve final-sample rows link, not eight. The four other budgets of clip 993 stay in the queue because the Birmingham Fund's item has the city's name for its one telling word, and the two plans of clip 1578 because the second item is under the floor; no constant and no use of the caption reaches them, and the two wider rules that do were measured and not built (one makes a link read as wrong, the other links the document the rule is to refuse and is fitted to two meetings). Lesson for M8 and the measurement: the rule is fitted to few examples, and its two seen weaknesses (a telling word every document holds; a telling word of one character) are set down in Surprises unmended. Next is M3.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python service that collects city council meetings, their agenda items and their votes into PostgreSQL and shows them on a website. For Birmingham, Alabama, votes come from the clerk's minutes (a PDF turned to text; `src/docket/analysis/minutes_parser.py` finds each tally) and are stored in `votes`; agenda items are in `agenda_items`; a link between the two is a row of `vote_agenda_items`. The daily matcher (`src/docket/analysis/vote_matcher.py`) writes those links, and the worker runs it. This plan touches neither.

### The terms this plan uses

A clip: a meeting, named by its Granicus id, which is `meetings.external_id`.

A class: every meeting is in one of three by `int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 is `held_out`, 1 is `reserve`, 2 and 3 are `tuning` (`meeting_class` in `src/docket/services/pilot_snapshot.py`; decision `0165`). A session reads tuning meetings freely; a held meeting is read only as a named sample, and its class is spent once read. "Read by eye" means a session saw the words; a program that prints counts has not read.

The old years: 2010, 2016 and 2022, on the pilot's copy. The old copy: the PostgreSQL database `docket_pilot_votes` on the operator's machine. `$OLD`: its run directory, `/home/thinkdarrell/docket-pub-runs/vote-pilot`, outside the repository, holding `minutes/` (`minutes-<clip>.txt`), `agendas/` (`<clip>.pdf`, `<clip>.txt`), `out/` (`items-tuning.jsonl`, 3,641 lines, and `items-held.jsonl`, 4,190) and `out2/` (`passages-tuning.jsonl`, 741 lines; `passages-held.jsonl`, 729: 396 held_out and 333 reserve; the pilot's proposals and samples). This plan writes there only under `$OLD/out3/`, and M1 writes item rows to the old copy for five meetings.

The fresh years: 2009, 2013, 2014, 2018 and 2021. The new copy: `docket_pilot_fixes`, made by the directing session before M5. `$NEW`: its run directory, `/home/thinkdarrell/docket-pub-runs/vote-fixes`. The held meetings: the `held_out` and `reserve` meetings of the fresh years. The fresh tuning meetings: their `tuning` meetings.

A twin: one of the meetings that share their minutes with a meeting of another day (`D263`; clips 453, 454, 952 and 953 in the old years). They are in no file and no sample.

A passage, a unit, a role: `read_passages(text)` in `src/docket/analysis/vote_passage.py` gives, for each vote the minutes print, the stretch of the minutes that is its own (from the line that introduces its document, or the end of the vote before, to the presiding officer's declaration), its role (one of adoption, unanimous_consent, amend, substitute, defer, reconsider, consent_block, procedural, unknown) and its unit: the index of the vote that opened the document it acts on. The votes that share a unit take one agenda item.

A heading: an agenda row with no leading marker and no description (`is_heading` in `src/docket/analysis/agenda_match.py`); no vote is linked to one. An item, to the matcher, is the rows of one printed number that are not headings.

The matcher: `propose_links(passages, text, items)` in `src/docket/analysis/vote_item_match.py`, pure, called only by `rematch` of `scripts/vote_pilot.py`. Its module docstring and `docs/specs/votes.md`, "The passage-to-item matcher", state its rules; in short: a procedural vote takes no item (`no_item`); a vote of role `unknown` is left `unlinked` (`role_unknown`); every other unit is tried by four methods in turn, `amount` (a dollar amount with cents that stands in exactly one item), `case_number`, `cited_number`, and `text` (each item scored by the share of its words the unit's text holds, a word weighing one over the number of the meeting's items that hold it; the highest wins at a score of at least `TEXT_FLOOR`, 0.5, and a lead of at least `TEXT_LEAD`, 0.15, over the second); where a method leaves several items agenda order may choose (`+order`); a unit nothing names is `unlinked` with the reason `two_or_more` or `no_candidate`, or `no_items` when its meeting has no item at all; and the consent agenda's vote takes every consent item no other unit took and that the agenda does not print `WITHDRAWN` (`consent_section`).

A method: the name on a proposed link of how it was found. The bar is held per method.

Blind: a reading made without sight of what the matcher proposed. A reader: a session started by a milestone session to read rows blind. The directing session: the session that starts each milestone session, runs `tools/judge-milestone` before and after it, talks to the operator and records the operator's rulings. A milestone session does none of that.

### The operator's standing rules, restated

The bar. Of proposed links at least 97% right overall and at least 95% right for each automated method. Votes left unlinked go to hand rulings, and their figure is reported as the size of the rulings queue, not as pass or fail (the operator's "with your rec" of 2026-12-28, to the recommendation to go on "with the unlinked figure treated as the size of the hand-rulings queue, not as pass or fail"). A vote wrongly marked `no_item` is an error and is counted apart.

Which votes take an item (decision `0169`). The operator, 2026-12-28: "Deferrals and amendments directly change the ordinance—either its text or its timeline. They belong on the item's page. Speaking time and cutting off debate ... only govern how the meeting is run", and "floor-management motions shouldn't live alongside an ordinance's actual legislative history." So a motion that only governs how the meeting is run is procedural and takes no item; a deferral, an amendment or a reconsideration takes its document's item; and a vote whose role the reader leaves `unknown` is proposed no link.

Blind measurement. A reader that has not seen the matcher's proposal reads the minutes and commits its readings before any comparison. Tuning meetings are kept apart from held ones. No session reads held data by eye before the reading.

Rulings are the operator's. After each reading the directing session brings the proposals to the operator, who may rule in words; the directing session records the words in the Decision Log and fills the `operator` column. Milestone sessions leave every `operator` and `operator_note` column empty. A row that cannot be settled is not right.

No production writes and no deploys by any session. Production is read only by the directing session, read-only. Nothing in the daily path (`src/docket/analysis/vote_matcher.py` and what the worker runs) changes in this plan. No command writes to the developer's local database `docket_db`; tests run only on `docket_test_*` databases. The twins' cleanup comes before steps 4 and 5 run on production (`D263`) and is not this plan's.

### What the pilot hands over

From `docs/research/2026-12-28-vote-linking-pilot/README.md` ("What the pilot found, part two (M9)", "What steps 2, 3 and 4 inherit") and debt row `D276`.

The final sample, by the operator's column: `consent_section` 29 of 30, `amount` 30 of 30, `text` 27 of 30, `case_number` 14 of 14, `cited_number` 6 of 6, `text+order` 12 of 12; all links 118 of 122. The four not right: row 5 (clip 474), a consent item the minutes defer by a motion of its own after the last tally, given to the consent vote; row 84 (clip 1003), a resolution from the floor given a demolition item by `text` at 0.510 over 0.351; rows 40 and 73 (clip 949), the two votes on one bond ordinance, `$42,735,000 ... Series 2016-B` in the minutes and `$23,990,000.00 ... Series 2016A` on the agenda, which could not be settled.

Of the 59 sampled votes left without a link, 27 should have had one: 12 like items of one series left `two_or_more` (sixteen fund budget ordinances of clip 993, rows 16, 56, 67, 78, 103; nine quit deeds of clip 945 that differ by the City Account alone, rows 52, 55, 60, 70, 75; two urban renewal plans of clip 1578, rows 59 and 165); 12 votes of the two sampled meetings with no stored item (clips 954 and 1541), which the readers answered from the agenda's own text; 3 whose item is stored as a stub.

Over the old years' 1,470 paired votes the matcher proposes 986 a link (5,599 links, 4,731 of them the consent agenda's), 11 no item, and leaves 473 unlinked: `no_candidate` 369, `two_or_more` 65, `no_items` 36, `role_unknown` 2, `no_consent_items` 1. Five council meetings of the old years have no stored item: clips 460 (reserve), 954 and 1541 (held_out), 985 and 988 (tuning).

What the next measurement must not repeat (`D276`): an agreed row resting on one blind reader; methods with too few rows to show 95%; two conventions for a meeting with no stored items. And the pilot's own record of its sessions: readers that shared scratch space (M6), and a session that worked through two compactions (M6).

### What the code says

`src/docket/services/agenda_text.py`. `plan_window(slug, since, until, cache_dir)` compares each council meeting's stored rows with the items `parse_agenda` finds in its cached agenda text and returns, for each meeting, the changes and the inserts; `apply_window` writes them, one transaction a meeting. A meeting with no stored row is skipped with the reason `no stored items` (`NO_STORED_ITEMS`) before its agenda is parsed. `_insert_entry(clip, parsed)` already makes an insertable row from a parsed item (`external_id` `agenda-<clip>-<number>`, `item_number`, the cleaned title, the body as `description`, `is_consent`), and `_INSERT_SQL` inserts it `ON CONFLICT (meeting_id, external_id) DO NOTHING`; today that path serves only a meeting that has agenda-PDF rows and lacks some. `scripts/match_agenda_text.py` is the command line (`fetch`, `dry-run`, `apply`, `requeue`); its callers of `plan_window` are at two places in the script and nowhere else under `src/` or `scripts/`. The worker does not import the module. The runbook that uses the script on production is `docs/runbooks/birmingham-fix-the-record.md`.

`src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py`: nine commands. `items` writes the item files from a copy (`list_items`: a row's `printed_number` is the number of its title's leading marker, or its `item_number` when it has no marker, so a row inserted from the agenda PDF takes its agenda number); `passages` pairs each stored minutes vote with the vote its minutes print; `rematch` runs the reader and the matcher over one class and writes one JSON line per stored paired vote (`PROPOSED_FIELDS`); `sample-links` draws a blind sheet, a blind table and a keyed file from one proposals file of one class, with one size for every method; `compare-links` sets a filled blind table against the keyed file and writes `proposed` (`right`, `differs`, `should link`). Nothing in the daily path imports `vote_passage`, `vote_item_match` or `vote_pilot`, and a test pins that.

The readers' aids of the pilot's last reading are `docs/research/2026-12-28-vote-linking-pilot/part-two/m8-scripts/` (`view.py`, `items.py`, `mins.py`, `put.py`, `common.py`, `settle.py`, `conventions.txt`); they name the pilot's run directory and its sample in their own text.

### What it costs to bring the five years in

Part one of the pilot brought three years in on one day (2026-12-28): the export at 11:06 UTC, the fetches by the directing session, the item text written by 11:55, the passages by 13:01, with three new commands written on the way. Here no command is new but M1's flag.

The export and the load are seconds. The fetches are the cost in time and the only requests this plan makes to the city: one request for each council meeting with an agenda link (the pilot's three years had 156) and one for each meeting with minutes votes whose text is not already cached, each at least two seconds after the one before; for five years about 260 and about 235, some seventeen minutes. They are the directing session's, from the operator's machine, never a milestone session's and never the worker's. The city's host has refused that machine before (`D117`); a meeting still skipped after `--retry-skipped` is counted by M5 as not fetched.

The item text on the copy grew the pilot's copy by about 7 MB a year; five years are about 40 MB of local disk. Production is not written.

The reading is the larger cost. The rehearsal sample is about 200 rows and the final sample up to about 460 (up to 360 links and 100 votes with no link, the size the outline's "Done when" names), each row read twice. The pilot's final reading of 181 rows took six readers about two minutes each.

What is used up: after M9 the five years hold no unread meeting. Left unread for later measurements: 2008, 2015, 2017, 2019 and 2023 whole, and 2011, 2012 and 2020, which hold twins and wait on `D263`.

### Debt rows this work passes

Found by `grep -n` in `docs/DEBT.md` for each file the Plan of Work edits (`vote_item_match.py`, `vote_pilot.py`, `agenda_text.py`, `match_agenda_text.py`) and by reading the rows of the effort. M10 gives each a dated line.

`D276` (what is owed before any rematch on production): this plan is its trigger and pays it or rewrites it to what is left. `D278` (the item side): its first item is taken on local copies; the row stays for step 2. `D246`, whose trigger is "the next plan that touches `apply_window` or the script": tripped by M1, which edits the script. M1 mends its part (b), the docstring's example line that lacks `--queued`; part (a), the order of the write and the record inside `apply_window`, is re-deferred, because it changes how the operator's production run behaves and step 2's plan, which will run that apply over sixteen years, is the place to settle it; M10 writes the dated sentence. `D239` (titles before 2024 stay cut): its trigger's first step, a fetch and a dry run of earlier years read-only, is taken for five more years on a copy; the row stays for step 2. `D272` (2010's text given on the number alone): not paid; M5 prints the share of number-only rows for 2009 and 2013 and the row gains that figure. `D241` and `D247`: not tripped; no unmatched row of 2024 to 2026 is touched and `fetch_agendas` is not edited. `D277`, `D279`, `D255`, `D270`, `D273`: not tripped; `vote_passage.py` is not edited. `D263` (the twins): not tripped. `D269` (the pilot's copy and run directory): this plan wants both kept until it closes, which the row asks a later plan to say before any drop; the directing session tells the operator before M1. `D275` (the text tiers off before 2024): step 4's.

### Work in flight, and sequencing

This branch, `plan/birmingham-vote-linking-fixes`, stands on the pilot's branch at `195ec2e`. Whether the pilot's pull request has merged is the directing session's to know; no milestone depends on it. `./tools/verify` last ran at `0c219cd` (the pilot's M9): `verify: all 7 checks passed in 111s.`, with `5956 passed, 5 skipped, 4 xfailed` and `1233 passed`; `git diff --stat 0c219cd 195ec2e -- . ':(exclude)plans'` prints nothing (the author ran it), so that is the baseline M1 starts from.

### What follows this plan

If the bar is met for the methods the operator switches on: the plan of step 2 on production (item text for 2008 to 2023 with `--insert-empty` for the meetings with no stored item, `D239`, `D272`, `D274`, `D278`), the twins' cleanup (`D263`), then step 3 with the reader's mends (`D277`) and step 4. If it is not met: no method is retuned against the final sample; M10 reports the kinds of miss; and a further attempt is a new plan that draws on the years left unread.

## Plan of Work

### Before M1, the directing session

It confirms the old copy and its run directory are there (the guard lines of Concrete Steps for `$OLD` print `docket_pilot_votes`; `ls "$OLD/out2"` shows the two passages files), tells the operator that this plan wants them kept (`D269`), and puts the Open questions to the operator; where the operator says nothing the defaults stand and the directing session records that in the Decision Log. It runs `tools/judge-milestone snapshot` on this plan before each milestone session and `judge` after, as `AGENTS.md` Commands shows.

### M1. Stored items for the meetings that have none

Scope: `src/docket/services/agenda_text.py`, `scripts/match_agenda_text.py`, `tests/services/test_agenda_text.py`, `tests/services/test_vote_pilot.py`, a removals file, the research directory, and the old copy. Not `src/docket/analysis/agenda_match.py`, which the daily Granicus adapter shares.

Tests first, committed failing. In `tests/services/test_agenda_text.py`, on the suite's own throwaway database, with a seeded council meeting that has no agenda item and a cached agenda text of three items, one of them consent: (1) `plan_window` without the new argument skips it with `no stored items`, as today; (2) with `insert_empty=True` the meeting is `planned`, its `inserts` are the three parsed items in agenda order with `external_id` `agenda-<clip>-<number>`, its `changes` are empty, and the totals count it; (3) `apply_window` of that plan inserts three rows and a second `plan_window(..., insert_empty=True)` on the same database plans no insert and no change for the meeting; (4) a meeting with no stored item whose agenda text holds no item marker is still skipped with the reason the code gives today for an agenda with no marker; (5) a meeting that has stored rows is planned the same with and without the argument. In `tests/services/test_vote_pilot.py`: (6) `list_items` over a meeting whose rows were all inserted that way gives each row with `printed_number` equal to its agenda number, `marker` None, `is_consent` as parsed, and leaves none out as a heading.

Then the code. `plan_window` gains `insert_empty: bool = False`; when it is true, a meeting with no stored row, a cached agenda text and at least one parsed item is planned with every parsed item an insert (through the existing `_insert_entry`) and carries `"whole_agenda": True`; the totals gain `meetings_given_items`. `dry-run` and `apply` of the script gain `--insert-empty` and print, when it is given, `meetings with no stored item given the agenda's items=<n> items=<m>` and one line for each, `  clip <clip> <date> items=<k> consent=<c>`. The module docstring's `requeue` example gains `--queued` (`D246`, part b). The removals file `tests/removals/birmingham-vote-linking-fixes/m1.json` names each new condition and what replaces it.

Then, on the old copy, after its guard lines and a dump (`pg_dump -Fc` to `$OLD/out3/copy-before-fixes-m1.dump`, its sha256 recorded): for each of 2010, 2016 and 2022 the dry run with `--insert-empty`, then `apply --insert-empty --yes`, then the same `apply` again with a new `--applied` name. Expected, not run by the author: only the five meetings with no stored item gain rows (clips 460; 954, 985, 988; 1541), `rows updated=0` in each year (the years' text was written by the pilot), and the second apply inserts nothing. Then `items` to `$OLD/out3/` and `rematch` for each class to `$OLD/out3/proposed-links-<class>.jsonl` with the matcher as it stands.

The figures, by a script kept under the research directory's `m1-scripts/` and its output as `m1-figures.txt`: for each of the five meetings, the items inserted and how many are consent; the 36 votes that were `no_items`, by what they are now proposed (method or reason) and by class; and for the 18 rows of the pilot's final sample that are votes of clips 954 and 1541, the proposal set beside the blind reading's answer (the printed number the reader took from the agenda's text, or `none`): how many of the 12 answered with a number are now linked to that number, to another, or left unlinked, and how many of the 6 answered `none` are now given a link. These 18 rows could have failed: no rule was adjusted on them. They are reported as counts, with each row that is not as the reading says listed with the reason the session reads from the minutes.

The research directory `docs/research/2026-12-29-vote-linking-fixes/` gains its `README.md`: what this plan is, where the two copies and the files are, and a section "Items for the meetings that had none (M1)".

### M2. The rule for like items of one series

Scope: `src/docket/analysis/vote_item_match.py`, `tests/unit/test_vote_item_match.py`, fixtures, a removals file, figures. No other file under `src/`.

The rule, as the author tried it. It applies to a unit that no anchor method named an item for and that `text` leaves with two or more items: those not withdrawn with a score of at least `TEXT_FLOOR` and within `TEXT_LEAD` of the highest (the "near" items). The common words are the words every near item's text holds. An item's telling words are its words less the common words. If any near item has no telling word, the texts cannot be told apart and the rule decides nothing. Otherwise each near item's share is the fraction of its telling words that the unit's text holds; the item with the highest share is taken when that share is at least `SERIES_SHARE` (0.6) and exceeds every other near item's by at least `SERIES_LEAD` (0.3). The method is `text+series` and the evidence the two highest shares. It is tried before agenda order; a unit it links is not one of the neighbours agenda order reads, as a unit linked by order is not.

Worked on the author's two cases, which the tests assert with the other rule's answer beside them. Clip 468, the unit of stored vote 9559: `text` scores items 2 and 1 at 0.641 and 0.632, so today it is `two_or_more`; item 2 has eight telling words of which the unit holds two (0.25), item 1 six of which it holds four (0.67); 0.67 is at least 0.6 and leads by 0.42, so item 1 is taken. Clip 470, vote 9554: items 8 and 9 at 0.966 and 0.821; item 8's three telling words (`amendments`, `corrections`, `with`) are all held (1.0), item 9's two (`capital`, `improvement`) are not (0.0); item 8 is taken. Clip 470, votes 9549 and 9550: three near items whose telling words the unit holds entire (1.0, 1.0, 1.0); no lead, nothing is taken, and the unit stays `two_or_more`.

Fixtures first. The session copies to `tests/fixtures/minutes/pilot/` the minutes of clips 945, 993 and 1578 (clips 468 and 470 are there already) and to `tests/fixtures/items/pilot/` the item lines of the five clips cut from `$OLD/out3/items-tuning.jsonl` and `items-held.jsonl`, each with its byte count and sha256 written into the test file as the existing fixture tests do. Tests first, committed failing: the three cases above; for each of the twelve final-sample rows named under "What the pilot hands over", the item the operator's column of `docs/research/2026-12-28-vote-linking-pilot/part-two/final-sample.tsv` holds (the session reads the minutes of each to write the test; the blind reading's printed number is in `final-sample-blind.tsv`); a constructed meeting of three items alike but for one word; and a constructed pair of identical items, on which nothing is taken.

Then the rule, then the count. If with 0.6 and 0.3 fewer than 8 of the 12 rows link to the item read, or any link the rule makes on a read row is wrong, the session may change the two constants, or test the telling words against the opening of the unit's document (`VotePassage.caption`) in place of its whole text, recording each variant's figures; the author tried the caption on tuning and it did not separate better (clip 470, vote 9549: 0.83 against 0.67). A rule of another kind needs a Decision Log entry that says why these would not do. A row the rule cannot link stays in the queue and its test asserts `two_or_more`.

The figures (`m2-scripts/`, `m2-figures.txt`): over the old years' 1,470 votes, `two_or_more` before and after and the `text+series` links by class and year; the twelve rows, each as adjusted on; and every row of the pilot's three link samples scored again by program against its blind reading (`compare-links` to new keyed files under `$OLD/out3/`): links right and wrong, before and after. The rule is kept only if it makes no link known wrong (Decision Log).

### M3. The stricter test for links by words alone

Scope: as M2.

Three refusals, each applied to a link `text`, `text+order` or `text+series` would make, each leaving the unit `unlinked` with a reason of its own so that the queue says why.

`thin_text`. The link's score is under `THIN_SCORE` (0.60) and the unit's text holds fewer than `THIN_PAIRS` (3) of the item's own pairs. A pair is two adjacent words of the item's text, words as the matcher already cuts them (lower case, letters and digits); an own pair is one that stands in no other item of the meeting.

`kind_differs`. The first heading within the first 400 characters of the unit's text reads `RESOLUTION NO.` and the item's text opens with `An Ordinance` within its first 200 characters, or `ORDINANCE NO.` and `A Resolution`. Where either side shows no kind the rule says nothing.

`series_differs`. The unit's text and the item's text each print at least one designation of the form `Series`, a year, an optional hyphen and a capital letter, and they share none.

Fixtures (the minutes and item lines of clips 980, 992, 1003 and 949, as in M2) and tests first, committed failing. Links that must go: clip 992, stored votes 5426 and 5427 (`thin_text`: 0.520, two own pairs shared); clip 980, votes 5533 and 5534 (`thin_text`: 0.540, one own pair; with `THIN_PAIRS` set to 0 in the test it is `kind_differs`, so each rule is shown alone); clip 1003, the vote of final-sample row 84 (0.510; which rule takes it, if any, the session finds and the test then asserts); clip 949, the votes of rows 40 and 73 (`series_differs`, if the two designations read as the pilot's record quotes them). Links that must stay, each read right by a blind reading or by the author: clip 943 votes 5809 and 5810 (0.508), clip 937 votes 5875 to 5877 (0.519), clip 468 vote 9562 (`text+order`, 0.528), clip 477 vote 9495 (0.583), clip 451 vote 9681 (0.543), clip 971 vote 5565 (0.657, no own pair shared: it stays because its score is over `THIN_SCORE`), clip 944 vote 5794 (both sides print `2007A` and `2016B`). The author's counts for tuning, to be met or explained: `thin_text` takes the link of 4 votes of 186 and `kind_differs` of none beyond them.

If row 84 is taken by none of the three, the session records what the unit and the item share and may adjust `THIN_SCORE` and `THIN_PAIRS` under the trade of the Decision Log (at most five right links lost on read rows for each link not right removed); it does not raise `TEXT_FLOOR`, whose cost the author measured (11 right units for 2 wrong at 0.55), without a Decision Log entry that weighs it against the same trade.

A veto on dollar amounts that disagree is not built: all four tuning links it would take are right (Surprises).

The figures (`m3-scripts/`, `m3-figures.txt`): over the old years, the votes each refusal leaves unlinked, by class; and every read row of the pilot's three link samples scored again, links right and not right, and right links sent to the queue, before and after.

### M4. The consent agenda's vote, and the old years by the mended rules

Scope: as M2.

The rule. A no-vote stretch is the minutes between the end of one vote's declaration and the start of the next vote's passage, and from the last declaration to the end of the text. A disposing stretch is the part of a no-vote stretch that follows one of the clerk's headings of disposition (a line in capitals that says the matters that follow were deferred, were referred to a committee, were introduced, read and deferred or referred, or were withdrawn) up to the next line in capitals that is a heading of another kind or the end of the stretch. A consent item is left out of the consent agenda's vote, with the reason `disposed`, when its score by words in a disposing stretch is at least `TEXT_FLOOR` and its score in the consent vote's own passage is under `TEXT_FLOOR`. The proposal's `evidence` names the items left out and why, so that the queue can show them.

First the reading, because the author did not make it. The session lists by program, for every class of the old years, the consent links whose item's words stand in a no-vote stretch that holds a word of disposition and not in the consent passage (the author's count for tuning is 11 in 9 meetings; Surprises), reads each against the minutes, and writes down for each whether the consent vote adopted the item. It reads the same way final-sample row 5 (clip 474, item 4) and row 8 of the second tuning sample (clip 1532, item 27, which the minutes print only later under `The following was read by the City Clerk:` with no vote). From what it reads it fixes the headings the rule knows, as a list of patterns each of which a test pins with the clerk's own line. A kind the rule cannot reach (the three candidates in the foot of the minutes after `ALL OTHER MATTERS WENT OVER`, should they be wrong links; an item only read later) is said plainly and left for the measurement to count.

Tests first, committed failing, from fixtures of the meetings read: for each candidate read as not adopted and reachable, that the consent vote no longer takes the item; for row 5, the same; for two consent items of the same meetings that the minutes print in the consent stretch, that the vote still takes them; for an item whose words stand both in the consent stretch and in a disposing stretch, that it is kept.

Then the old years by the mended rules, with all of M1 to M4 in place: `rematch` over the three classes to `$OLD/out3/`, and one table for the README, "The old years by the mended rules (M4)": votes proposed a link, no item and unlinked; links by method; unlinked by reason; each beside the pilot's figure (986, 11 and 473; `consent_section` 4,731, `amount` 337, `case_number` 96, `cited_number` 26, `text` 386, `text+order` 23; `no_candidate` 369, `two_or_more` 65, `no_items` 36). And the pilot's three link samples scored once more by program: of the links not right in the operator's column (four in the final sample, two in each tuning sample after the mend), how many are no longer proposed; of the links right, how many are lost; of the sampled votes that should have linked, how many now link right. All of it adjusted on. The session records the sha256 of `vote_item_match.py`.

### Before M5, the directing session: the export, the load and the two fetches

Not a milestone's. The lines are under Concrete Steps. In order: make `$NEW` and the copy `docket_pilot_fixes`; export the five years from production, read-only; load; `meetings` to `$NEW/out/meetings.txt`; fetch the agendas of the five years into `$NEW/agendas`; copy the minutes already cached in the main checkout into `$NEW/minutes` and fetch the rest. It records in the Decision Log the lines the commands printed (the export's eight table lines, the load's last line, each fetch's last line) and, from the copy, the counts C1 to C3 of Concrete Steps. Everything a later milestone needs then lies on this machine, and no later milestone reaches production or the city.

### M5. The five fresh years on the second copy

Precondition: the guard lines for `$NEW` print `docket_pilot_fixes`; `$NEW/agendas` and `$NEW/minutes` hold the fetches' files; M1 is ticked. If any fails, stop without ticking the entry. No code is written.

The session runs existing commands against the new copy from script files that begin with the guard lines, and records what they print. `hide_heading_links.py check --city birmingham --by-year` first: production's hide was run before the export, so it is expected to print `an active link to a heading=0`; if it does not, the session stops and says so. A dump of the copy as loaded. Then, for each year, the agenda dry run with `--insert-empty` and `--out`, its printed lines saved to the research directory with the exit status as the last line; for a year that exits 0, `apply --insert-empty --yes` and the same apply a second time, which changes nothing. Then `items` and `passages` over the five years to `$NEW/out/`, and `rematch` for `tuning`, `held_out` and `reserve` to `$NEW/out/proposed-links-<class>.jsonl`.

Of the held meetings the session sees only what the commands print as counts, file hashes, sizes and line counts, and what a counting script of its own prints, which is sums over whole files and names no vote, no item and no clip. It opens no line of `items-held.jsonl`, `passages-held.jsonl`, the two held proposals files, the agenda plan files (which hold every meeting's rows), or the minutes or agenda of a held meeting. The counting script is committed, so the next session can see what was printed.

The figures per year (README section "The fresh years (M5)", `m5-figures.txt`): council meetings, with an agenda link, fetched, planned, skipped by reason; rows by outcome, the unmatched share, and the share of matched rows that are `matched_number_only` (`D272`); meetings given the agenda's items and the items inserted; the share of rows that are not headings with full text; from `passages`, meetings read, votes paired, not found, `shares its minutes`, the share with a declaration and the roles; from `rematch`, per class, votes proposed a link, no item, unlinked by reason, and links by method.

A year is doubtful when any of these holds, each the pilot's figure with room: its agenda dry run stops (an unmatched share above 5%) or plans fewer than nine in ten of its council meetings that have an agenda link; fewer than 97 in 100 of the stored votes of the minutes read are paired (the pilot: 99.8); fewer than 98 in 100 of the paired have a declaration (99.9); more than 3 in 100 of the paired are of role `unknown` (1.0 before the reader's mend); or `passages` reports a meeting that shares its minutes. For a doubtful year the session reads why in its tuning meetings only, writes it down, and writes nothing more for that year if it was the dry run that stopped. It decides nothing.

### After M5, the operator, only if a year is doubtful

The directing session reports each doubtful year with its figure and the session's reading, and asks: "Is year Y left out of the measurement, or kept as it is?" The default, if the operator says nothing: a year whose dry run stopped or that holds a meeting sharing its minutes is left out whole; a year doubtful only by the reader's figures is kept and its figures are reported beside the result. If fewer than three years remain, M6 does not start and the directing session asks the operator which year replaces them; there is no default for that.

### M6. The sampling commands, the conventions, and the rehearsal sample drawn

Scope: `src/docket/services/vote_pilot.py`, `scripts/vote_pilot.py`, `tests/services/test_vote_pilot.py`, a removals file, the research directory's `m6-scripts/`. No rule of the reader or the matcher changes.

`sample-links` gains: `--proposed` and `--class` each given more than once, so that one sample is drawn over the held_out and reserve files together (every line must be of a named class; a twin clip and `--class tuning` mixed with a held class are refused); `--method-size METHOD=N`, more than once, a size for one method that overrides `--per-method`; `--consent-per-vote K`, at most K sampled links of any one consent vote; `--all-no-item`, every vote proposed `no_item`, beside the `--unlinked-per-year` votes proposed `unlinked`; `--exclude-votes FILE`, vote ids to pass over. The draw stays by the md5 of `<key>:<vote id>:<item id>`, and the same input gives the same bytes. It prints, per method, the links there are, drawn, and short of the size; per year the votes with no link and drawn; and the meetings touched per class.

`merge-readings --a FILE --b FILE [--c FILE] --out FILE` makes the blind table from two filled reading tables of the same rows: where A and B give the same answer, that answer; where they differ, C's answer for that row, and the row's `note` says `readers differed`; it refuses when a row is missing from A or B, or differs and is missing from C, and prints rows, rows the same, rows that differed, by kind of row.

The conventions and the aids. The session writes `docs/research/2026-12-29-vote-linking-fixes/conventions.txt` from the pilot's `part-two/m8-scripts/conventions.txt`, with these changed and nothing else: the paths; the operator's line on which votes take an item, word for word as above; one convention for a meeting whose sheet lists no item (answered from the minutes and the agenda's text as the pilot's last reading did, the note beginning `no items in the sheet;`), which is now the rule for every sample; and that an item listed in the sheet with no marker is an item the agenda PDF gave. It copies the pilot's aids to `m6-scripts/` and makes each take the run directory, the sample's sheet and the classes it may read as arguments, `mins.py` refusing any meeting that has no row in the sample named and `put.py` any row outside its reader's batch and any quotation that does not stand in the minutes of the row's meeting. The sha256 of `conventions.txt` is recorded.

Tests on constructed lines and tuning lines of the old years. Then the draw, from the fresh tuning meetings only: `--key fixes-rehearsal-1 --per-method 20 --method-size consent_section=30 --consent-per-vote 2 --unlinked-per-year 10 --all-no-item`, to `$NEW/out/rehearsal-sample`. The session prints and records the counts and opens none of the three files.

### M7. The rehearsal reading

Precondition: M6's three files, with the hashes M6 recorded; the conventions file with M6's hash. No code is written and no rule changes.

The reading protocol, which M9 uses unchanged. The milestone session puts the rows in batches by meeting twice, set A by ascending clip id and set B by the md5 of the clip id, so that no two readers share a batch's make-up, about 35 rows a batch. It starts one reader for each batch of each set. A reader is given the conventions file, the aids, its batch's row numbers and an output file and a scratch directory that are its own; it is forbidden the keyed file, every proposals and passages file, `src/docket/analysis/vote_item_match.py` and its tests, `src/docket/services/vote_pilot.py`, `scripts/vote_pilot.py`, every figures file, the other samples and the other readers' files, any database and git; it reports at its end that it kept to that. Then `merge-readings` without `--c` names the rows on which A and B differ; one more reader, C, is given those rows with both answers and both notes and the same prohibitions, and writes its own answer for each. Then `merge-readings` with `--c` writes the blind table. The session commits the A, B and C files and the blind table to the research directory; that commit is before any sight of the keyed file or of a proposal of the sampled classes, and its hash is the proof of the order. Up to that commit the milestone session itself opens only the blind table's row numbers, clips and questions.

Then `compare-links`, on a copy of the keyed file in the research directory. For each row that differs the session reads the minutes with both before it and settles `proposed`: `right`, `wrong`, `should link`, `cannot tell`, with a quotation; a row is never settled in the matcher's favour without the minutes' words for it. For a vote with no link that should have had one it writes the kind: a series, a stub, no item for the meeting, the true item under the floor, the reader's, other. For a link not right, likewise: which refusal should have caught it, or the reader's, or a kind not yet seen.

The README gains "The rehearsal (M7)": how many rows A and B read the same; right of read per method and overall, as proposed; the votes with no link by kind; the `no_item` rows that should have had a link, named. This comparison is a score: no rule was adjusted on these meetings. The session ends by listing the kinds of miss with two or more rows, for M8.

If the session's context nears its limit before the comparison is settled, it splits the entry in place in Progress, records the split, and stops; it does not work through a compaction.

### M8. The mends the rehearsal asks for

Scope: `src/docket/analysis/vote_item_match.py`, tests, fixtures from fresh tuning meetings and old years, a removals file, figures.

For each kind of miss M7 listed, the session writes a failing test from the minutes and items of a tuning meeting, mends the rule, and scores the mend on every read row there is (the rehearsal's and the pilot's three samples) by program. A mend is kept by the trade of the Decision Log and dropped otherwise, and each tried and dropped is recorded with its figures. The thresholds of M2 and M3 may be moved under the same trade. The session stops mending when no kind with two or more rows remains or no mend passes the trade, and says which.

Then `rematch` over every class of both copies again, counts only for the held meetings, and the figures: the rehearsal rows after the mends (adjusted on); and, for the gate, the links per method in the held meetings of the fresh years, per class, which is what the final sample can draw.

### After M8, the operator: the ruling on the rehearsal, and the word to fix the rules

The directing session reports the rehearsal's score, the mends, and the links each method has in the held meetings, and asks three things. "Do the proposed verdicts on the rehearsal sample stand?" "May I fix the rules as they are and spend the held meetings of the five years, both classes, on the final sample, with links held to 97% overall and 95% for each method?" "These methods have fewer than 20 links in the held meetings: [names]. Are they left off, as the plan's default has it?" The operator may instead ask for a second rehearsal, which is added to this plan as two new Progress entries (a draw with `--key fixes-rehearsal-2 --exclude-votes` naming the first sample's votes, and a reading).

The default if the operator says nothing: nothing is spent. M9 does not start without the operator's word.

### M9. The rules fixed, the final sample drawn and read

Precondition: the operator's word, recorded in the Decision Log. No code is written and no rule changes.

The session names the commit at which `vote_passage.py` and `vote_item_match.py` stand and records their sha256 and that of `conventions.txt`. It runs `rematch` for `held_out` and `reserve` of the new copy once more and confirms the files are M8's bytes. It draws the final sample from those two files together with `--key fixes-final`, and these sizes unless the operator's word changed them: `consent_section` 100 with at most 3 of any consent vote; `text` 60; `amount`, `case_number`, `cited_number`, `text+order` and `text+series` 40 each, or all there are; any other method the rules name, all there are up to 40; 20 votes left `unlinked` for each year; every vote proposed `no_item`. It records the counts drawn and the meetings touched.

Then the reading, by the protocol of M7, word for word: two sets of readers, a third for the rows that differ, the blind table committed before `compare-links` is run once. Then each differing row settled with a quotation, and each row whose blind note says `unsure` read again.

The README gains "The final sample (M9)" with, as proposed and beside each threshold: for each method, rows, right, wrong, cannot tell; whether it has 20 rows; the overall figure as drawn over the methods that have 20 rows, and weighted by each of those methods' share of the proposed links of the held meetings; the same two with every method counted; the `no_item` rows that should have had a link, named, as an error counted apart; and of the votes left unlinked, how many should have had a link, by kind and by year, as the make-up of the hand-rulings queue. `final-sample.md` is the sheet for the operator: the rows not proposed `right` first, by kind; then twenty of the rows proposed `right`, chosen by the md5 of `fixes-final-check:<row number>`, for the operator's own eye; then every row.

This spends the held meetings of the five fresh years, both classes.

### After M9, the operator: the ruling on the bar

The operator rules on the rows of `final-sample.md` in the `operator` column or in words. The directing session fills the column, computes the same figures over it, and records in the Decision Log, in the operator's words where given, which methods met 95% on 20 rows or more, whether the links of those methods together met 97%, and which methods the operator says may be switched on in step 4. A method not switched on proposes no link; its votes go to the rulings queue with its suggestion beside them.

The default if the operator says nothing: no method is switched on, and M10 reports the sample as read and proposed, not ruled.

### M10. The close

Whatever the outcome, including a stop at any gate. The session writes, from the records and with figures only a session observed, each with its source named:

The README's "What this plan found": the three fixes and the consent rule, each with what it does on the old years (adjusted on) and on the fresh years (the rehearsal's score, the final sample); the bar per method; which methods may be switched on, by the operator's entry; the queue's size and make-up; the reader's health figures per year; and what was not measured.

`docs/specs/votes.md`, "The passage-to-item matcher": the rules as they now stand and the new measurement. `docs/specs/item-text.md`: `--insert-empty`, what it writes and that it is off by default. `docs/specs/operations.md` where it counts the commands of `scripts/vote_pilot.py` or names the copies.

Decisions, with numbers taken by the rule of the Decision Log: at least one for the matcher's rules and the outcome, and one for how a measurement of this effort is read (two readers a row, one conventions file, the unlinked figure as the queue).

`docs/DEBT.md`: `D276` cleared if nothing of it is left, else rewritten to what is left; a dated line on each row of "Debt rows this work passes", `D246`'s saying that part (b) is paid and part (a) re-deferred to step 2's plan and why; `D269` rewritten to name both copies and both run directories; new rows for what this plan leaves owed, among them the readers of `agenda_items` that a production run of `--insert-empty` must trace, and the years now spent and left unread.

It does not drop a copy, remove a run directory, move this file, or write the closing retrospective.

### If a measurement fails

After M5 with fewer than three years usable, after M8 without the operator's word, or after M9 with the bar not met: no further milestone but M10 starts, the open entries stay open in Progress, and M10 says they were not run. No rule is changed after M9's reading for any reason, and no row of the final sample is used to tune anything in this plan. A method that met 95% alone is reported as such for the operator to weigh.

## Concrete Steps

All commands run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot`, with the worktree's own `venv/bin/python`. The worktree's `.env` names the developer's database `docket_db`; no command of this plan may write to it and none needs it.

The guard lines. Every line that reads or writes a copy is run in a shell or from a script file that has first run these, with `RUN` set to `$OLD` or `$NEW` and the name to match:

    export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
    export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
    RUN="$OLD"; NAME=docket_pilot_votes
    unset DATABASE_URL
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
    case "$DATABASE_URL" in */"$NAME") export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "select current_database()"

The last prints the copy's name. The author ran these for `$OLD` on 2026-12-29 as far as the `case` line, which matched `docket_pilot_votes`. `PGOPTIONS` stays set for every line but the `apply` lines of M1 and M5 and the `pg_dump` before them, which a script file runs after `unset PGOPTIONS` and which are the only writes this plan makes to any database but the tests' own.

A milestone's tests, never bare `pytest` (the suite's conftest refuses a database whose name does not begin `docket_test_`), with the whole output kept and read:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/services/test_agenda_text.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE > /tmp/fixes-m1-tests.txt 2>&1; echo "exit=$?"
    tools/test-db --drop --suffix m1

with the milestone's own suffix and files (`tests/unit/test_vote_item_match.py` for M2, M3, M4 and M8).

M1, on the old copy, after the guard lines (expected; `--insert-empty` does not exist at authoring; the author ran `dry-run --help` and `apply --help` and they list the other arguments):

    mkdir -p "$OLD/out3"
    for y in 2010 2016 2022; do venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$OLD/agendas" --insert-empty --out "$OLD/out3/agenda-plan-$y.jsonl"; echo "exit=$?"; done
    for y in 2010 2016 2022; do venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 --until $y-12-31 --cache "$OLD/agendas" --insert-empty --applied "$OLD/out3/agenda-applied-$y.jsonl" --yes; echo "exit=$?"; done
    venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$OLD/agendas" --out-dir "$OLD/out3"
    for c in tuning held_out reserve; do f=held; [ $c = tuning ] && f=tuning; venv/bin/python scripts/vote_pilot.py rematch --passages "$OLD/out2/passages-$f.jsonl" --items "$OLD/out3/items-$f.jsonl" --cache "$OLD/minutes" --class $c --out "$OLD/out3/proposed-links-$c.jsonl"; done

The agenda plan files hold every meeting's rows; on the old copy every class may now be read. The `rematch` line is the pilot's (`docs/research/2026-12-28-vote-linking-pilot/part-two/m7-scripts/01-rematch.sh` holds it as run).

The directing session, before M5 (expected; none was run by the author; the first three follow the lines part one of the pilot ran, with `--name`):

    mkdir -p "$NEW/snapshot" "$NEW/agendas" "$NEW/minutes" "$NEW/out"
    DATABASE_URL=$(grep '^DATABASE_URL=' /home/thinkdarrell/docket-pub/.env | cut -d= -f2-) venv/bin/python scripts/pilot_snapshot.py create --run "$NEW" --name docket_pilot_fixes
    DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-) PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python scripts/pilot_snapshot.py export --city birmingham --year 2009 --year 2013 --year 2014 --year 2018 --year 2021 --out "$NEW/snapshot"
    venv/bin/python scripts/pilot_snapshot.py load --run "$NEW" --from "$NEW/snapshot"
    venv/bin/python scripts/pilot_snapshot.py meetings --run "$NEW" > "$NEW/out/meetings.txt"

The export's last line names the database that was read; the directing session reads that name before loading (an unset `DATABASE_URL` reads the developer's database, read-only, and says so there). Then, after the guard lines for `$NEW` with `PGOPTIONS` set:

    for y in 2021 2018 2014 2013 2009; do venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since $y-01-01 --until $y-12-31 --cache "$NEW/agendas" --delay 2.0 | tee "$NEW/out/agenda-fetch-$y.txt"; done
    cp --update=none /home/thinkdarrell/docket-pub/data/minutes_cache/vote-numbers/minutes-*.txt "$NEW/minutes/"
    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache "$NEW/minutes" --delay 2.0 $(psql "$DATABASE_URL" -At -c "SELECT '--clip ' || m.external_id FROM meetings m WHERE m.external_id ~ '^[0-9]+\$' AND m.minutes_url IS NOT NULL AND EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text') ORDER BY m.meeting_date") | tee "$NEW/out/minutes-fetch.txt"

A meeting skipped is asked for again with `--retry-skipped` on the same line. The counts, from the new copy, read-only:

    -- C1: meetings and votes of each year, by class is printed by `meetings`; this gives the votes in meetings with no item
    SELECT extract(year FROM m.meeting_date)::int AS year, count(DISTINCT m.id) AS meetings, count(v.id) AS votes FROM meetings m JOIN votes v ON v.meeting_id = m.id WHERE NOT EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id = m.id) GROUP BY 1 ORDER BY 1;
    -- C2: the clips of the known twins and of the meeting with another day's minutes; expected: no row
    SELECT external_id, meeting_date FROM meetings WHERE external_id IN ('453','454','511','576','600','605','952','953','1219','1253','1329');
    -- C3: active links to an item, by year
    SELECT extract(year FROM m.meeting_date)::int AS year, count(*) FROM vote_agenda_items l JOIN votes v ON v.id = l.vote_id JOIN meetings m ON m.id = v.meeting_id WHERE l.is_active GROUP BY 1 ORDER BY 1;

The design assumes C1 gives about 46, 12 and 39 votes for 2009, 2014 and 2021 and none for 2013 and 2018, and C2 no row. A result that breaks either is a Surprises entry and a decision of the directing session, not a silent fix.

M5, after the guard lines for `$NEW`; `$R` is `docs/research/2026-12-29-vote-linking-fixes`:

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    for y in 2009 2013 2014 2018 2021; do venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$NEW/agendas" --insert-empty --out "$NEW/out/agenda-plan-$y.jsonl" > "$R/agenda-dry-run-$y.txt"; echo "exit=$?" >> "$R/agenda-dry-run-$y.txt"; done
    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since 2009-01-01 --until 2009-12-31 --cache "$NEW/agendas" --insert-empty --applied "$NEW/out/agenda-applied-2009.jsonl" --yes
    venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2009-01-01 --until 2021-12-31 --cache "$NEW/agendas" --out-dir "$NEW/out"
    venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2009-01-01 --until 2021-12-31 --cache "$NEW/minutes" --out-dir "$NEW/out"

and `rematch` three times as in M1 with `$NEW/out` for every file. The `apply` line is run for each year whose dry run exited 0, after `unset PGOPTIONS`. The window 2009-01-01 to 2021-12-31 is safe because the new copy holds only the five years. The saved dry-run files in `$R` print totals and lists that name clips: the session checks by program that every clip a saved file names is of class `tuning` before it opens the file, and saves a file that names held clips under `$NEW/out/` instead, recording only its counts.

M6, M7 and M9: the new arguments and `merge-readings` do not exist at authoring; each milestone records the exact line it ran, in a script under its `m<N>-scripts/`, with a second run to a directory of its own and `cmp` for each draw.

The removal check, on a clean tree, per code milestone (M1, M2, M3, M4, M6, M8):

    tools/removal-check tests/removals/birmingham-vote-linking-fixes/m1.json

`docs/capabilities/removal-check.md` is its contract.

Every milestone ends:

    ./tools/verify
    tools/check-plans
    git status --porcelain

The first prints `verify: all 7 checks passed`; the second prints `ok` for this plan; the third prints nothing after the commit. Every commit of a milestone changes this plan file, because the judge refuses a commit that does not. No git hook is bypassed.

## Validation and Acceptance

Each milestone's acceptance is what a judge can check from the repository and the files named. Beneath each, the session adds an "Observed by the M<n> session" paragraph with the exact commands and what they printed. Common to every code milestone and not repeated below: its new tests are committed failing in a commit of their own before the code; `tools/removal-check` on its removals file ends with every removal failing a test, or each survivor explained in the Decision Log; `./tools/verify` prints `verify: all 7 checks passed`; `tools/check-plans` prints `ok` for this plan; `git diff --stat <the milestone's first commit>^ HEAD -- src/docket/analysis/vote_matcher.py src/docket/analysis/vote_passage.py src/docket/analysis/agenda_match.py src/docket/worker` prints nothing.

### M1

The six tests named in the Plan of Work exist by name in the two test files, failed at the commit that added them and pass at the milestone's end. Run on the old copy, the dry run with `--insert-empty` prints one `meetings with no stored item given the agenda's items=` line per year, and `m1-figures.txt` holds: the five clips with the items each was given (or, for a clip that was not given any, the reason printed); a second apply's line with `items inserted=0`; the count of votes of the old years whose reason is `no_items` before (36) and after; and the table of the 18 final-sample rows of clips 954 and 1541 against their blind readings, with every row that is not as the reading says listed. The old copy's dump exists at the path named with its sha256 recorded. `git diff --stat` for `scripts/match_agenda_text.py` shows the docstring's `requeue` example carrying `--queued`.

Observed by the M1 session, 2026-12-29 (UTC). Commits: `2f1471a` (the tests, failing), `41b218c` (the code and the removals file), `6ea3f19` (the runs on the old copy, the figures, the README), and the commit that holds this paragraph.

The tests. `DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/services/test_agenda_text.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE` printed `17 failed, 258 passed, 1 warning in 17.67s` (exit 1) on the tree of `2f1471a` and `275 passed, 1 warning in 15.88s` (exit 0) on the tree of `41b218c`. The six tests of the Plan of Work are named in the Decision Log; all six are among the 17. The test that pins the script without the flag, `test_script_without_insert_empty_does_what_it_did`, passes on both sides.

The removal check. `tools/removal-check tests/removals/birmingham-vote-linking-fixes/m1.json` at `41b218c`, tree clean, file sha256 `1c6953818893`: `27 tried: 27 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0.

On the old copy (`m1-scripts/01-dump-and-dry-run.sh`, `02-apply-twice.sh`, `03-items-and-rematch.sh`, each after the guard lines, which printed `docket_pilot_votes` for psql and for the application's connection). The dump: `$OLD/out3/copy-before-fixes-m1.dump`, 8,027,240 bytes, sha256 `c7f0becf96b894f9600c985941aa8ef5f87cc877a9e9a9c42b376cea3cd8b704`. The dry run with `--insert-empty`, exit 0 in each year: 2010 `meetings with no stored item given the agenda's items=1 items=64` and `  clip 460 2010-05-10 items=64 consent=45`; 2016 `=3 items=233` with clips 988 (83, consent 68), 985 (69, 51) and 954 (81, 50); 2022 `=1 items=57` with clip 1541 (57, 51); `rows that would change=0 ()` in each. The first applies: `meetings applied=1 faulted=0 rows updated=0 items inserted=64`, `meetings applied=3 ... items inserted=233`, `meetings applied=1 ... items inserted=57`. The second applies, each year: `meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0`. `items` wrote `$OLD/out3/items-tuning.jsonl` (3,793 lines, sha256 `38842ca5...`) and `items-held.jsonl` (4,392, `49868695...`); the pilot's two item files and two passages files still check against their recorded sha256. `rematch` wrote 741, 396 and 333 lines for `tuning`, `held_out` and `reserve` (sha256 `6b52f0ba...`, `5a011fd7...`, `0cf10db0...`; the reserve file is byte for byte the pilot's, since clip 460 holds no paired vote), each a second time to another directory with `cmp` silent.

`m1-figures.txt` (written by `m1-scripts/04-figures.py`, files only) holds the five clips with their items, the applies' printed lines with the three `items inserted=0`, `no_items` 36 before and 0 after by class, and the table of the 18 rows: 11 read with a number and now linked to that number, 6 read `none` and now no link, and row 133 (the consent vote, read `none`, keyed `should link`, now 50 consent items), listed with the session's reading in the README.

`git diff --stat 2f1471a^ HEAD -- src/docket/analysis/vote_matcher.py src/docket/analysis/vote_passage.py src/docket/analysis/agenda_match.py src/docket/worker` printed nothing. `git diff 2f1471a^ HEAD -- scripts/match_agenda_text.py` shows the docstring's line `requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --list`.

`./tools/verify`, run alone on the tree of `6ea3f19` with one uncommitted change outside `src`, `scripts` and `tests` (the figures script gained the applies' printed lines, and `m1-figures.txt` with it): `verify: all 7 checks passed in 111s.`, with `5974 passed, 5 skipped, 4 xfailed` and `1233 passed`; no teardown error appeared. `tools/check-plans` printed `ok` for this plan.

Departures from the M1 text, each in the Decision Log or Surprises: the totals and the entry gain their new keys only when the argument is given; an agenda that prints a number twice is skipped for a meeting with no stored item too; the first test also passes the argument as `False` so that it fails before the code; the blind table holds 11 and 7 where the plan says 12 and 6; seven council meetings have no stored item, of which five have an agenda.

### M2

The tests of the three worked cases assert both what the rule gives and what the matcher gave before it (`two_or_more`), and the constructed pair of identical items asserts that nothing is taken. `m2-figures.txt` holds: of the twelve rows, how many link to the item the operator's column holds, each marked adjusted on; `two_or_more` over the 1,470 votes before and after; and the three samples scored again with no link known wrong added, or the row named and the rule's keeping argued in the Decision Log. `METHODS` in `vote_item_match.py` holds `text+series`, and `rematch` prints a count for it.

Observed by the M2 session, 2026-12-29 (UTC). Commits: `284481a` (the fixtures and the tests, failing), `bcc369d` (the rule, the removals file, and the two other test files the change touches), `0a84ab1` (the rematch, the figures, the variants, the README, two assertions), and the commit that holds this paragraph. The starting `./tools/verify` at `8655e00`: `verify: all 7 checks passed in 112s.`

The tests. `DATABASE_URL=$(tools/test-db --suffix m2) venv/bin/python -m pytest tests/unit/test_vote_item_match.py -q -p no:cacheprovider -rfE` printed `18 failed, 94 passed, 1 warning in 1.74s` (exit 1) on the tree of `284481a` and `112 passed, 1 warning in 1.90s` (exit 0) on the tree of `bcc369d`. The three worked cases are `test_the_license_of_clip_468_is_told_from_the_dance_permit_beside_it`, `test_the_corrections_fund_budget_of_clip_470_is_told_from_the_capital_improvement_funds` and `test_the_capital_budget_of_clip_470_names_every_fund_and_is_given_none`; each asserts the proposal with the rule and, with the rule switched off (`SERIES_SHARE` over one), `two_or_more`. `test_two_items_of_one_text_cannot_be_told_apart` asserts that nothing is taken. The twelve rows are in `test_the_quit_deeds_of_clip_945_are_told_apart_by_the_city_account`, `test_the_birmingham_fund_budget_of_clip_993_is_told_from_the_general_funds`, `test_the_other_fund_budgets_of_clip_993_stay_in_the_queue` and `test_the_urban_renewal_plans_of_clip_1578_stay_in_the_queue`; the last two assert `two_or_more`.

The removal check. At `0a84ab1`, tree clean, file sha256 `51d5360451c4`: `20 tried: 20 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0 (and the same last line at `bcc369d`, before the two assertions).

The figures (`m2-figures.txt`). `of the twelve: link to the item read=6, stay two_or_more=6, link to another item=0 [adjusted on]`. `all: two_or_more votes before=65 units before=48 after=41 units after=34 | text+series votes=27 units=17 (before: text+order=3 unlinked:two_or_more=24)`. Over the 1,470 votes: link 1,013 to 1,037, unlinked 446 to 422, links 5,774 to 5,797 (`consent_section` 4,882 to 4,881, `text+order` 23 to 20, `text+series` 27). The three samples by `compare-links`: `the three samples, before: link differs=10 link right=325 no link right=108 no link should link=25` and `after: link differs=10 link right=332 no link right=108 no link should link=18`; `sampled rows now linked by text+series: 9; of them not as the blind reading says: 0`. No link known wrong is added. `rematch` prints `text+series=3`, `=18` and `=6` for tuning, held_out and reserve (`m2-run-01-rematch.txt`). The sha256 of `src/docket/analysis/vote_item_match.py` is `2433680aabe77fb7ffa58d400ee17ba263f4982309dfcf103fad9bc2bdbd28bd`.

`git diff --stat 284481a^ HEAD -- src/docket/analysis/vote_matcher.py src/docket/analysis/vote_passage.py src/docket/analysis/agenda_match.py src/docket/worker` printed nothing; `git diff --stat 284481a^ HEAD -- src scripts` names `src/docket/analysis/vote_item_match.py` alone.

`./tools/verify`, run alone on the clean tree of `0a84ab1`: `verify: all 7 checks passed in 112s.`, with `5997 passed, 5 skipped, 4 xfailed` and `1233 passed`; no teardown error appeared and it was run once. `tools/check-plans` printed `ok` for this plan.

Departures from the M2 text, each in the Decision Log or Surprises: six of the twelve rows link, not eight, and the rule was kept as written; the item beside each of the twelve rows is the blind table's, since the operator's column names none; `tests/services/test_vote_pilot.py` (four pinned lists of methods) and `tests/unit/test_vote_passage.py` (the inventory of the fixture directory) were changed though the scope names one test file; M2's proposals are under `$OLD/out3/m2/`; final-sample row 133 is in no tally; two assertions were added after the failing-tests commit. Not done because the plan does not ask it of M2: no spec or debt row was edited (M10's).

### M3

For each of the three refusals a test shows a link taken away by that rule alone and a link of the same shape left standing. The tests for the links that must stay pass. `m3-figures.txt` holds, for tuning, the author's counts met or each difference explained (4 votes of 186 by `thin_text`); for every class, the votes each refusal leaves unlinked; and, over the read rows of the three samples, links not right removed and right links sent to the queue, whose ratio is within the trade or argued. The Decision Log says what became of final-sample row 84 and of rows 40 and 73.

### M4

The research directory holds the list of candidates read, each with clip, item, the clerk's heading it stands under and the session's reading with a quotation. A test for each pattern of heading the rule knows, built from the clerk's own line. The README's table "The old years by the mended rules (M4)" exists with every cell filled from `m4-figures.txt`, and beside it the three samples' rows scored again, marked adjusted on. The sha256 of `vote_item_match.py` is recorded.

### M5

`check --by-year` on the new copy printed `an active link to a heading=0`. For each of the five years the research directory holds the dry run's saved output with its exit status, or its counts where the file names held clips. `$NEW/out/` holds `items-tuning.jsonl`, `items-held.jsonl`, `passages-tuning.jsonl`, `passages-held.jsonl` and three proposals files, with their line counts and sha256 in `m5-figures.txt`. The README section holds every figure the Plan of Work lists, per year, and says of each year whether it is doubtful and by which figure. The session's "Observed" paragraph lists every file of held meetings it did not open, and the counting script is committed.

### M6

Tests show: a draw over two classes together; a size for one method that differs from the rest; no consent vote with more than K sampled links; every `no_item` vote drawn; a second run giving the same bytes; `merge-readings` taking A's answer where A and B agree, C's where they differ, and refusing a differing row with no C. `conventions.txt` and the aids are committed and the conventions' sha256 recorded. `m6-figures.txt` holds the rehearsal draw's printed counts and the three files' hashes, and the "Observed" paragraph says the session opened none of the three.

### M7

`git log` shows the commit that holds the A, B and C reading files and the blind table before the commit that holds the keyed file as `compare-links` left it. By program: every row has exactly one answer in A and one in B; every row on which they differ has one in C; every quotation stands in the minutes of its row's meeting. The keyed file's `proposed` is filled on every row and its `operator` column is empty on every row. The README section holds the count of rows A and B read the same, right of read per method and overall, and the votes with no link by kind. `git diff --stat <the milestone's first commit>^ HEAD -- src scripts tests` prints nothing.

### M8

Each mend has a test that failed first; each mend tried and dropped has its figures in the Decision Log. `m8-figures.txt` holds the rehearsal rows after the mends, marked adjusted on, and the links per method in the held meetings per class. No file of held meetings was opened, and the "Observed" paragraph says so.

### M9

The two rule files and the conventions file have the hashes recorded at the milestone's start, and `git diff --stat <the milestone's first commit>^ HEAD -- src scripts tests` prints nothing. The order of commits and the three checks by program are as in M7. `final-sample.tsv` has `proposed` on every row and an empty `operator` column. The README section sets, for each method, right of read beside `ceil(0.95 n)` (for 100 rows 95, for 60 rows 57, for 40 rows 38, for 20 rows 19) and says which methods have fewer than 20 rows; sets the overall figure as drawn beside `ceil(0.97 n)` and the weighted figure beside 97.0%; names every `no_item` row that should have had a link; and gives the votes left unlinked that should have had a link by kind and by year, beside the words that this figure is the queue's make-up and does not decide the bar.

### M10

The README's closing section, the two specs, the decisions and the debt rows exist as the Plan of Work lists them; every figure in them is one an "Observed" paragraph, a figures file, a Surprises entry or an operator entry of this plan holds, with the source named beside it; the operator is quoted only as this plan's Decision Log or the pilot's records hold the words. `git diff --stat <the milestone's first commit>^ HEAD -- src scripts tests` prints nothing.

### The operator and the directing session

The export, the load and the fetches before M5; the three gates; the filling of every `operator` column; the closing retrospective and the move of this file; any drop of a copy. Each is recorded in the Decision Log when it happens, with the operator's words where the operator spoke. A step that can only follow a merge (a run of `--insert-empty` on production, the rematch itself) is no part of any milestone here and belongs to the plans named under "What follows this plan".

## Idempotence and Recovery

Every command of this plan that writes a file writes it under `$OLD/out3/`, `$NEW/out/` or the research directory, and a second run with the same inputs writes the same bytes; the draws are by md5 of a fixed key. No file of the pilot under `$OLD/out/` or `$OLD/out2/` is written over.

The two writes to a copy are the agenda applies of M1 and M5. Each is preceded by a dump; the insert is `ON CONFLICT (meeting_id, external_id) DO NOTHING` and a second apply changes nothing, which M1's third test pins. To bring a copy back: `pg_restore --clean --if-exists -d "$DATABASE_URL" <the dump>` after the guard lines with `PGOPTIONS` unset. If the new copy is lost, the directing session's lines make it again from `$NEW/snapshot` without reaching production; if the snapshot is lost, the export is run again and the classes are the same, since a class is arithmetic on the clip id.

A blind reading cannot be made twice. If a reader stops part way, its batch's unread rows are given to a new reader of the same set with the same instructions; a row already answered is not read again. If the keyed file or a proposal of the sampled class is opened before the blind table is committed, the sample is spoiled: the session stops, records it, and the directing session takes it to the operator. For the final sample there is no second draw in this plan.

A milestone that will not fit splits its entry in place in Progress (completed and remaining), records the split in the Decision Log, and exits. No session works through a compaction.

## Artifacts and Notes

The pilot's final sample, the rows this plan's rules are built on (from `docs/research/2026-12-28-vote-linking-pilot/part-two/final-sample.tsv`, by the operator's column):

    row  clip  method           evidence            verdict
    5    474   consent_section  37 consent items    wrong        (item 4, deferred by its own motion)
    84   1003  text             0.510 over 0.351    wrong        (a resolution from the floor)
    40   949   text             0.845 over 0.574    cannot tell  (the bond ordinance's adoption)
    73   949   text             0.845 over 0.574    cannot tell  (its motion for unanimous consent)

The author's trial of floors, over the 212 read votes of tuning (links right, links wrong, no link and none read, no link and an item read; votes linked of 741; of them by `text`):

    floor 0.50   127  2  74   9   490  178
    floor 0.55   125  1  75  11   474  164
    floor 0.60   121  1  75  15   467  159
    floor 0.70   119  1  75  17   451  144

The tuning links by words scored from 0.50 to under 0.55, each unit read by the author:

    clip  stored vote  score  item                                               read
    943   5809, 5810   0.508  appointing four members to the Library Board       right (two units)
    1528  2683         0.515  appointing eight to the Planning Commission        right
    937   5875-5877    0.519  three members, Civil Rights Institute board        right (three units)
    992   5426         0.520  notice of the Mayor's veto of No. 1515-16          wrong
    1576  2447         0.527  seven members, Art Museum board                    right
    468   9562         0.528  an ordinance to dedicate George Ward Park          right (text+order)
    468   9564         0.535  agreement with Judicial Correction Services        right
    944   5788         0.539  an ordinance incorporating Section 11-43-56        right
    980   5533         0.540  an ordinance rescinding Ordinance No. 15-9         wrong
    451   9681         0.543  intent to support the Genesis Corporation          right

The tuning consent links whose item stands in a no-vote stretch with a word of disposition and not in the consent passage (clip, stored consent vote, item's printed number, how the stretch begins):

    448   9704  12   ALL OTHER MATTERS WENT OVER
    451   9669  32   THE FOLLOWING MATTERS WERE DEFERRED
    483   9406  3    THE FOLLOWING MATTERS WERE DEFERRED
    485   9382  35   THE FOLLOWING MATTER WAS REFERRED TO PUBLIC SAFTEY COMMITTEE
    937   5867  24   (a motion to suspend the rules)
    950   5717  10   THE FOLLOWING MATTER(S) WERE DEFERRED
    950   5717  17   THE FOLLOWING MATTER(S) WERE DEFERRED
    997   5337  34   ALL OTHER MATTERS WENT OVER
    997   5337  88   ALL OTHER MATTERS WENT OVER
    1009  5216  4    (a motion to suspend the rules)
    1602  2331  12   THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED

What the five years are expected to give, by the pilot's rates per paired vote (arithmetic on three years, not a measurement): of some 2,900 paired votes, about 1,450 in the held meetings; there about 330 links by `amount`, 380 by `text`, 95 by `case_number`, 26 by `cited_number`, 23 by `text+order`, and about 120 consent votes. `text+series` has no rate yet.

## Interfaces and Dependencies

No new library. Python 3.10, the standard library, `psycopg2` as the services already use it.

In `src/docket/services/agenda_text.py`, at the end of M1:

    def plan_window(slug: str, since: date, until: date, cache_dir: Path, insert_empty: bool = False) -> dict

A meeting entry planned from its agenda alone holds `"status": "planned"`, `"whole_agenda": True`, `"changes": []` and `"inserts"` as `_insert_entry` makes them; `totals["meetings_given_items"]` counts such meetings. `apply_window` is unchanged.

In `src/docket/analysis/vote_item_match.py`, at the end of M4:

    SERIES = "+series"            # METHODS gains "text+series"
    SERIES_SHARE = 0.6
    SERIES_LEAD = 0.3
    THIN_SCORE = 0.60
    THIN_PAIRS = 3
    THIN_TEXT = "thin_text"       # REASONS gains these three
    KIND_DIFFERS = "kind_differs"
    SERIES_DIFFERS = "series_differs"
    def propose_links(passages: Sequence[VotePassage], text: str, items: Sequence[Mapping]) -> list[Proposal]

The signature and `Proposal` are unchanged. A consent vote's `evidence` reads `<n> consent items` followed, when any were left out as disposed, by `; disposed: <item ids>`. `rematch` prints a count for each new method and reason, and the files it writes keep `PROPOSED_FIELDS`.

In `scripts/vote_pilot.py`, at the end of M6: `sample-links` with `--proposed` and `--class` repeatable, `--method-size METHOD=N`, `--consent-per-vote K`, `--all-no-item`, `--exclude-votes FILE`; and `merge-readings --a FILE --b FILE [--c FILE] --out FILE`. The blind table's columns stay `n`, `vote_id`, `clip`, `meeting_date`, `index`, `asks`, `item`, `quote`, `note`; the keyed file's stay the fifteen of the pilot's (`n`, `stratum`, `vote_id`, `clip`, `meeting_date`, `proposal`, `method`, `reason`, `item_id`, `printed_number`, `evidence`, `proposed`, `quote`, `operator`, `operator_note`).

Files this plan creates: `docs/research/2026-12-29-vote-linking-fixes/` (`README.md`, `conventions.txt`, `m<N>-figures.txt`, `m<N>-scripts/`, the two samples as blind table, readings, keyed file and sheet); `tests/removals/birmingham-vote-linking-fixes/m<N>.json`; fixtures under `tests/fixtures/minutes/pilot/` and `tests/fixtures/items/pilot/`.

## Open questions for the operator

Each has a default, which stands if the operator says nothing; the directing session records which stood.

1. May the held_out and reserve meetings of 2010, 2016 and 2022, both spent, be read freely as tuning data from M1 on? Default: yes. Without it M2 to M4 can test their rules only on the tuning meetings, which hold few of the cases.
2. Are the fresh years 2009, 2013, 2014, 2018 and 2021? Default: yes. Fewer years cost less reading and leave the methods that make few links unmeasured.
3. Are both held classes of the fresh years spent on the one final sample? Default: yes, at the gate after M8. Holding `reserve` back keeps a second measurement possible in these years and leaves the small methods off.
4. Does a method with fewer than 20 read rows stay off in step 4? Default: yes, as the pilot's plan had it.
5. Is a stricter test kept at up to five right links sent to the hand-rulings queue for each link not right removed? Default: five.
6. Is "97% overall" held on both figures, the sampled links as drawn and the figure weighted by each method's share of the proposed links, over the methods to be switched on? Default: both. The weighted figure rests mostly on the consent agenda's links, which are about 84 in 100 of all proposed links, which is why the sample reads 100 of them.
7. Is `--insert-empty` built into the operator's agenda-text command, off by default, and run by this plan on local copies only? Default: yes. Its use on production is step 2's.
8. Do the reader's unmended kinds of miss (`D277`) stay with step 3, and the item side's other gaps (`D278`, all but meetings with no stored item) with step 2? Default: yes, for the reasons in the Decision Log.

## Revision notes

As authored on 2026-12-29 (UTC): the plan as first written. Nothing has been executed.
