# Birmingham vote linking: the three fixes and their measurement

Research and run records of plan `birmingham-vote-linking-fixes` (2026-12-29). Not current behaviour: `docs/specs/` owns that.

## What this plan is

The pilot (`docs/research/2026-12-28-vote-linking-pilot/`) built a matcher, `propose_links`, that sets each Birmingham vote's own passage of the minutes against its meeting's agenda items, and measured it once on meetings nobody had read. It missed the operator's bar (proposed links 118 of 122 right where 119 are asked; links by words alone 27 of 30 where 29 are asked; 27 of 59 sampled votes left without a link had acted on an agenda item). The operator agreed that the next plan hold three things before any rematch on production: a rule for like items of one series, stored items for the meetings that have none, and a stricter test for links by words alone, measured on years not yet read. This directory holds what that plan ran and found, milestone by milestone. Nothing here was run on production.

## Where things are

Two local copies on the operator's machine, neither of them production and neither the developer's database:

- The old copy, `docket_pilot_votes`: the pilot's three years (2010, 2016, 2022). Its run directory is `/home/thinkdarrell/docket-pub-runs/vote-pilot` (`$OLD`), outside the repository: `minutes/`, `agendas/`, the pilot's own files under `out/` and `out2/` (never written over by this plan), and this plan's under `out3/`.
- The new copy, `docket_pilot_fixes`: five fresh years (2009, 2013, 2014, 2018, 2021), made by the directing session before M5. Its run directory is `/home/thinkdarrell/docket-pub-runs/vote-fixes` (`$NEW`). As of M1 it does not exist.

In this directory: `m<N>-scripts/` are the script files a milestone ran, each beginning with the guard lines that refuse any database but the copy; `m<N>-figures.txt` is what the milestone's figures script printed; `m<N>-run-*.txt` are the transcripts of the runs.

## Items for the meetings that had none (M1)

`scripts/match_agenda_text.py dry-run` and `apply` take `--insert-empty`. With it a council meeting that has no stored agenda item, whose agenda PDF is cached and parses, is given every item the agenda prints, as rows inserted the way ingest stores an agenda item (`external_id` `agenda-<clip>-<number>`, no video time, new to the item pipeline). Without it both sub-commands do what they did; tests pin that. It was run on the old copy only.

What was written, and to which database. To `docket_pilot_votes`, table `agenda_items`, 354 rows inserted for five council meetings, and nothing else: no row updated, no row of any other table touched (`m1-run-02-apply-twice.txt`; the md5 of every other `agenda_items` row, of every `votes` row and of every `vote_agenda_items` row is the same before and after). A dump of the copy as it stood before is `$OLD/out3/copy-before-fixes-m1.dump` (8,027,240 bytes, sha256 `c7f0becf96b894f9600c985941aa8ef5f87cc877a9e9a9c42b376cea3cd8b704`).

| clip | date | class | items given | of them consent | stored minutes votes paired |
|---|---|---|---|---|---|
| 460 | 2010-05-10 | reserve | 64 | 45 | 0 |
| 954 | 2016-04-26 | held_out | 81 | 50 | 13 |
| 985 | 2016-06-28 | tuning | 69 | 51 | 8 |
| 988 | 2016-07-26 | tuning | 83 | 68 | 0 |
| 1541 | 2022-04-26 | held_out | 57 | 51 | 15 |

The dry run printed one `meetings with no stored item given the agenda's items=` line a year (2010: 1 meeting, 64 items; 2016: 3 and 233; 2022: 1 and 57) and `rows that would change=0` in each. The second apply printed `items inserted=0` in each year and wrote no record line. Two more council meetings of 2022 have no stored item, clips 1563 and 1627; neither has an agenda link (`skipped, no agenda=2`), neither has a vote, and they were given nothing.

Every inserted row has a description, no marker, a section of the agenda and its agenda number as its printed number, and none was left out of the item files as a heading (`m1-figures.txt`). The item files written again are `$OLD/out3/items-tuning.jsonl` (3,793 lines) and `items-held.jsonl` (4,392): the pilot's 7,831 lines, unchanged, and the 354.

What the matcher, unchanged (sha256 of `src/docket/analysis/vote_item_match.py` begins `6dddd0c20f61`), then proposes, over the old years' 1,470 paired votes (`$OLD/out3/proposed-links-<class>.jsonl`):

| | the pilot | with the items |
|---|---|---|
| votes proposed a link | 986 | 1,013 |
| no item | 11 | 11 |
| unlinked | 473 | 446 |
| of them `no_items` | 36 | 0 |
| of them `no_candidate` | 369 | 378 |
| links | 5,599 | 5,774 |

The 36 votes that were `no_items` (8 tuning, 28 held_out, none reserve; clips 954, 985 and 1541, since clips 460 and 988 hold no paired vote) are now: `amount` 18, `text` 5, `case_number` 1, `consent_section` 3 (the three consent votes, taking 50, 51 and 50 items), and 9 left `unlinked` as `no_candidate`. No proposal of any other meeting changed (0 lines differ from the pilot's).

The 18 rows of the pilot's final sample that are votes of clips 954 and 1541. These rows could have failed: no rule was adjusted on them and the matcher is the pilot's. The plan's text expected 12 rows answered with a number and 6 answered `none`; the blind table holds 11 with a number and 7 `none`, and the twelfth row the keyed file calls `should link` is row 133, the consent agenda's vote of clip 1541, which the blind reader answered `none` with the note that no single number answers it.

- Of the 11 answered with a number, 11 are now linked to that number (8 by `amount`, 2 by `text`, 1 by `case_number`), none to another, none left unlinked.
- Of the 6 answered `none` that are resolutions from the floor (rows 141, 142, 145, 169, 177, 181), none is given a link: all 6 are `unlinked`, `no_candidate`.
- Row 133, the one row that is not as the blind reading's `none` says: the consent vote (stored vote 2575) is now proposed 50 consent items. The session's reading of the minutes of clip 1541: the vote's passage opens "The following resolutions and ordinances designated as Consent Agenda items were introduced by the Presiding Officer", prints 50 headings `RESOLUTION NO.` or `ORDINANCE NO.`, and ends "Councilmember Abbott moved their adoption ... said resolutions and ordinances adopted". The agenda prints 51 consent items; the one the consent vote does not take is item 25, which the minutes adopt apart as Ordinance No. 22-48 ("The following ordinance was introduced by Councilmember Abbott") and which the matcher gives to that vote (row 150, by `text`, as the blind reader read it). So the proposal agrees with the keyed file's `should link`; the session did not check the 50 links one by one, and no reading of this sample did.

What was not shown. Clip 985's 8 votes and the 10 votes of clip 954 outside the sample have no blind reading that names an item (the pilot's tuning readings answered such rows `none` by convention), so their 18 proposals are unread. In clip 985 the two votes given item 13 by the amount $30,000.00 are one unit (stored votes 5509, read as a deferral, and 5514, an adoption); whether that is right was not read. Of the 9 votes left `no_candidate`, the 6 sampled ones were read and the other 3 (one of clip 954, two of clip 985) were not.

## The rule for like items of one series (M2)

Where `text` leaves a unit two or more items over the floor and within the lead of the highest (the near items) and no token named one, `propose_links` now asks the words in which those items differ. The common words are the words every near item's text holds; an item's telling words are its words less those. If a near item has no telling word nothing is taken. Otherwise the item whose telling words the unit's whole text holds at the highest share is taken when that share is at least 0.6 (`SERIES_SHARE`) and exceeds every other near item's by at least 0.3 (`SERIES_LEAD`). The method is `text+series`, the evidence the two highest shares, and it is asked before agenda order. The rule is the plan's as written; no constant was moved.

Every figure here is on rows the rule was built or adjusted on. None is a score. Sources: `m2-figures.txt` (written by `m2-scripts/02-figures.py`), `m2-variants.txt` (`03-variants.py`), `m2-run-01-rematch.txt` (`01-rematch.sh`), `m2-removal-check.txt`. M2 wrote to no database. Its proposals are under `$OLD/out3/m2/`, so the files M1 wrote under `$OLD/out3/` stand as M1's figures read them.

Over the old years' 1,470 paired votes, before (M1) and after:

| | before | after |
|---|---|---|
| votes proposed a link | 1,013 | 1,037 |
| votes left unlinked | 446 | 422 |
| of them `two_or_more` | 65 (48 units) | 41 (34 units) |
| votes linked by `text+series` | 0 | 27 (17 units) |
| votes linked by `text+order` | 23 | 20 |
| consent links | 4,882 | 4,881 |
| links | 5,774 | 5,797 |

The 27 votes by class and year: tuning 2010 two (clips 468 and 470), tuning 2016 one (clip 937); held_out 2016 eighteen (clip 945 sixteen, clips 957 and 993 one each); reserve 2016 four (clip 1002 two, clip 1006 two); reserve 2022 two (clip 1529). 24 of them were `two_or_more` and 3 were linked by `text+order` to the same item (clip 937 vote 5869; clip 1006 votes 5262 and 5264), since the series rule is asked first. No vote linked before is linked to another item. One consent vote changed: that of clip 957 (stored vote 5575) no longer takes item 34, which the series rule gives to the vote that adopted it by a roll call of its own.

Whether the 27 are right. Eight votes have a blind reading in the pilot's samples and all eight are to the item read (clip 468 vote 9559; clip 937 vote 5869; clip 945 votes 5760, 5761, 5768, 5769, 5770; clip 993 vote 5406). The other nineteen were read against the minutes by the M2 session, which is not a blind reading, and all nineteen are to the item the minutes name: the eleven other votes of clip 945 (each ordinance prints one City Account, the one its item prints), clip 470 vote 9554 (the Corrections Fund budget), clip 957 vote 5593 (Resolution No. 873-16, `Elevator #1`, item 34), clip 1002 votes 5294 and 5295 (Ordinance No. 16-210, `SERIES 2016-C`, item 29), clip 1006 votes 5262 and 5264 (weed abatement bids of Greatscapes and of Turf Pros, items 64 and 66), clip 1529 votes 2670 and 2671 (the lease at the Crossplex, item 8). None was found wrong.

The twelve rows of the pilot's final sample that were like items of one series: six now link to the item read (the five quit deeds of clip 945, rows 52, 55, 60, 70 and 75, and the Birmingham Fund budget of clip 993, row 16) and six stay `two_or_more` (rows 56, 67, 78 and 103 of clip 993; rows 59 and 165 of clip 1578). The plan hoped for eight.

- Clip 993, the sixteen fund budgets. Beside each fund's own item stands item 23, "TO ADOPT THE BIRMINGHAM FUND BUDGET", whose one telling word is `birmingham`, which every ordinance of the City holds. Both shares are 1.0 and neither leads. Of the meeting's sixteen such units the rule settles one, the Birmingham Fund's own.
- Clip 1578, the two urban renewal plans. `text` scores each resolution's own item over the floor (0.536, 0.559) and the other plan's item under it (0.441, 0.460): one near item, not two, and the rule is for two or more.

The pilot's three link samples scored again by `compare-links` against their blind tables (keyed files `$OLD/out3/m2/rescored-<sample>-before.tsv` and `-after.tsv`): links to the item read 325 before and 332 after; links not as read 10 and 10 (the same ten rows); votes with no link that should have had one 25 and 18; votes with no link and none read 108 and 108. Nine sampled rows are now `text+series` and all nine are as read. Final-sample row 133 is in no tally (M1 set it apart).

What the rule refuses, over the 69 units in which `text` had an item over the floor and no lead: 17 taken; 14 where a near item has no telling word (two items of one text in clips 483 and 955; in clip 957 twelve units beside an item whose every word the others hold, which agenda order then places as before); 25 where the highest share does not lead the second by 0.3 (fifteen units of clip 993, each beside the Birmingham Fund's item or beside several budgets; four of clip 470, among them the capital budget, which names every fund; and one each in clips 447, 448, 957, 1002, 1532 and 1558); 2 where no share reaches 0.6; 11 with one near item.

The variants tried (`m2-variants.txt`). Moving the share to 0.5 changes nothing; to 0.75, or the lead to 0.5, loses two units and gains none. A lead of 0.2 or 0.15 adds one unit and none of the twelve rows; a lead of 0.05 adds a link the blind reading says is wrong (clip 1532 vote 2635, item 26 where item 20 was read). The caption in place of the whole text links one of the twelve rows and gives five other budgets of clip 993 to the Birmingham Fund's item, one of them a sampled row read otherwise (row 78). Counting an item under the floor as near links the two rows of clip 1578 and also gives a resolution of recognition in clip 1559 (votes 2479 and 2480) to the Birmingham Fund budget's item on the word `birmingham`, which the session read as wrong. Adjacent pairs of words, asked where the words take nothing, would link ten of the twelve rows and no read row wrongly; it was not built, because it also links the capital budget that names every fund (the plan's third worked case, which is to stay in the queue), and because what it adds beyond a change of method is twelve units of two budget meetings (clips 993 and 470), seven of them unread.

What is not shown. The rule is fitted to few examples: its 17 units lie in nine meetings, sixteen of its 27 votes are one series of one meeting (clip 945), and every link it makes on the old years was seen by the session that built it, so none of them could have failed. Two weaknesses seen and not mended, since the rule as built made no wrong link through either: an item whose only telling word is a word every document holds (the Birmingham Fund's `birmingham`) wins whenever the other near item's telling words are missing, which is how clip 993's row 16 links and how the wider variant went wrong in clip 1559; and a one-character telling word (`1` against `2` in clip 957, `c` against `d` in clip 1002) links only when the other's character happens to be absent from the whole document.

## The stricter test for links by words alone (M3)

A link that `text`, `text+order` or `text+series` would make is now asked of the refusals named in `REFUSALS`, and a unit whose link is refused is left `unlinked` with the refusal's name as its reason and, as its evidence, the item and what showed it. Three are built and two are in force.

- `thin_text` (in force). The score of the item the link is to is under 0.60 (`THIN_SCORE`) and the unit's text holds fewer than 3 (`THIN_PAIRS`) of the item's own pairs. A pair is two words side by side; an item's own pairs are those of its text that stand in no other item of the meeting.
- `series_differs` (in force). The unit's text and the item's text each print a series designation (`Series 2016-B`, `SERIES 2016A`) and they share none.
- `kind_differs` (built, not in force). The unit's first heading reads `RESOLUTION NO.` and the item opens `An Ordinance`, or the other way about. It is a reason and has its tests, and it is not in `REFUSALS`; why is below.

A link a token made (`amount`, `case_number`, `cited_number`) is never refused. A refused unit is no neighbour that agenda order reads, order is not asked about it, and its item is not taken from the consent agenda's vote.

Every figure here is on rows the rules were built or adjusted on. None is a score. Sources: `m3-figures.txt` (written by `m3-scripts/02-figures.py`), `m3-run-01-rematch.txt` (`01-rematch.sh`), `m3-removal-check.txt` and `m3-removal-check-first.txt`. M3 wrote to no database. Its proposals are under `$OLD/out3/m3/`, so M1's files under `$OLD/out3/` and M2's under `$OLD/out3/m2/` stand as those milestones' figures read them.

Over the old years' 1,470 paired votes, before (M2) and after:

| | before | after |
|---|---|---|
| votes proposed a link | 1,037 | 1,026 |
| votes left unlinked | 422 | 433 |
| of them `thin_text` | 0 | 9 (5 units) |
| of them `series_differs` | 0 | 2 (1 unit) |
| of them `kind_differs` | 0 | 0 |
| votes linked by `text` | 391 | 380 |
| votes linked by `text+order`, by `text+series` | 20, 27 | 20, 27 |
| consent links | 4,881 | 4,884 |
| links | 5,797 | 5,789 |

By class: tuning, 4 votes by `thin_text` (2016, clips 980 and 992); held_out, 3 by `thin_text` (clip 474 of 2010, one vote; clip 1003 of 2016, two) and 2 by `series_differs` (clip 949 of 2016); reserve, 2 by `thin_text` (clip 1520 of 2022). No vote linked before is linked to another item and no vote gains a link. Every refused link was by `text`; none by order or by the series rule was touched.

What each refusal takes, and whether the link it takes was right. The matcher was run over every meeting with each refusal alone in force, with all three, and with none (`m3-figures.txt`, "each refusal alone"). "Not right" and "right" are by the operator's column or a blind reading of the pilot's samples where a vote of the unit was sampled, and otherwise by the M3 session's own reading of the minutes, which is not a blind reading; which it is, is said for each.

| refusal, alone | units | votes | not right | right | unread |
|---|---|---|---|---|---|
| `thin_text` | 5 | 9 | 5 units, 9 votes | 0 | 0 |
| `kind_differs` | 2 | 3 | 1 unit, 2 votes | 1 unit, 1 vote | 0 |
| `series_differs` | 1 | 2 | 1 unit, 2 votes | 0 | 0 |

`thin_text`, five units, all not right:

- Clip 992, votes 5426 and 5427 (row 74 of the first tuning sample, `wrong` in the operator's column): Resolution No. 1592-16 congratulates a Paralympian and was given the notice of a veto at 0.520, sharing 2 of the item's 15 own pairs (`city clerk`, `resolution no`).
- Clip 980, votes 5533 and 5534 (no sample; the session's reading): Resolution No. 1110-16, condolences, given `An Ordinance rescinding Ordinance No. 15-9` at 0.540, sharing 1 of 15 (`adopted by`).
- Clip 1003, votes 5282 and 5283 (final-sample row 84, `wrong` in the operator's column): Resolution No. 2433-16 opposes statewide Amendment 14 and was given the demolition of 14 Center Place S.W. at 0.510. The item has two own pairs in all and the unit holds neither. So `thin_text` does catch row 84, with the constants as the plan states them; they were not adjusted.
- Clip 1520, votes 2715 and 2716 (no sample; the session's reading): Resolution No. 142-22 declares freedom from human trafficking a human right and was given the demolition of 18 - 3rd Street South at 0.526, sharing 0 of 2.
- Clip 474, vote 9504 (no sample; the session's reading): Ordinance No. 1893-G, the rezoning the agenda prints as item 1, was given item 46 at 0.592, sharing 0 of 3. The stored item 46 is the stub `CONSENT ITEM 46. WITH 1 & 21`.

So `thin_text` is not fitted to one case: of its five units two are the plan's, one is the final sample's, and two it was not built on. It sends no link known right to the queue. Of the 34 units linked by words whose item scores under 0.60, it takes those 5 and leaves 29, of which 9 are known right (5 by a sample, 4 by the session's reading) and 20 are unread. Four of the 29 stay with exactly three own pairs shared, two of them read right in the samples (clip 468, the ordinance for George Ward Park, by agenda order; clip 477) and two unread (clips 470 and 956). The author's count for tuning is met: `thin_text` takes 4 votes of the 186 the author counted (186 with the pilot's item file and the matcher of before M2; 189 now, two more by M2's series rule and one of clip 985 by M1's items).

`series_differs`, one unit, and it is fitted to that unit. It takes the bond ordinance of clip 949 (votes 5737 and 5738; final-sample rows 73 and 40) and nothing else in the old years: the minutes print `$42,735,000 GENERAL OBLIGATION REFUNDING BONDS, SERIES 2016-B` (and the `Series 2007-A` warrants refunded) and item 57 prints `$23,990,000.00 ... Series 2016A`. Those two rows are `cannot tell` in the operator's column, and by the operator's rule a row that cannot be settled is not right; the blind reader had answered item 57 for both, so by the blind table alone the refusal sends two right links to the queue and removes none not right. The minutes of that meeting hold no ordinance of a Series 2016-A and the agenda no item of a Series 2016-B. Three other units of the old years print a designation on both sides and each shares one (clip 944 twice; clip 1002, linked by the series rule), so the refusal has one case for it and none against, which is as little as a rule can rest on.

`kind_differs`, two units alone, and nothing but a right link beyond `thin_text`. Alone it takes the condolence of clip 980 (not right, and `thin_text` takes it first) and the one vote of clip 1541 that final-sample row 150 read as item 25: the agenda prints item 25 as `A Resolution approving and authorizing the Mayor to execute a Redevelopment Agreement` and the minutes adopt it as ORDINANCE NO. 22-48, at 0.990 with 100 of the item's 102 own pairs shared. Asked after `thin_text`, as the plan orders them, it removes no link not right and sends that one right link to the queue. By the plan's trade (at most five right links sent to the queue for each link not right removed) a refusal that removes none fails at any cost, so it is not in force. The plan's author found it free on tuning (142 of 143 units agree, the one that differs being clip 980), and on tuning it still is; the right link it costs is in a held_out meeting the author did not run.

The trade, for the two in force: `thin_text` removes 5 units (9 votes) not right for no right link; `series_differs` removes 1 unit (2 votes) the operator could not settle for no link the operator's column holds right.

What else changed. Three consent votes each take back the consent item that a refused link had taken from them: clip 1003 item 23 and clip 1520 item 27, each printed among the consent agenda's own resolutions (Resolution No. 2453-16 and No. 112-22; right by the session's reading), and clip 474 item 46, which is not right: the minutes adopt that item apart, as Resolution No. 1193-10, by a roll call of its own (stored vote 9505), and that vote has no link because the stored item is a stub. So in clip 474 a wrong link by `text` is gone and a wrong consent link stands in its place; the cause is the stub row (`D278`), not the refusal. No link of any other method changed.

The pilot's three link samples scored again by `compare-links` against their blind tables (keyed files `$OLD/out3/m3/rescored-<sample>-before.tsv` and `-after.tsv`): links to the item read 332 before and 330 after; links not as read 10 and 8; votes with no link and none read 108 and 110; votes with no link where an item was read 18 and 20. Four sampled rows changed: tuning-sample row 74 and final-sample row 84 from a link not as read to no link and none read; final-sample rows 40 and 73 from a link to the item read to no link where an item was read (the two rows the operator could not settle). By the operator's column: of the sampled links it holds `wrong` or `cannot tell`, four are no longer proposed (rows 74, 84, 40 and 73) and four still are (the cited number of clip 1008, sampled twice; the consent rows of clips 1532 and 474, which are M4's); of the sampled links it holds `right`, none is lost. Final-sample row 133 is in no tally (M1 set it apart).

What is not shown. Every link the refusals take was seen by the session that built them, and three of the seven units any of them takes (clips 474, 980 and 1520) rest on that session's reading alone. `series_differs` has one case. `kind_differs` has one case for and one against and is off on that evidence; the fresh years may show it differently, and switching it on is one name in `REFUSALS`. `thin_text` leaves 20 units under 0.60 that nobody has read. Other thresholds were counted and not tried in the code (`m3-figures.txt`): four own pairs at 0.60 would take four more units, two of them known right; three pairs at 0.65 would take one link known right and at 0.70 two, among them that of clip 971 (0.657, no own pair shared), which the plan names as one that must stay. And of the mechanism M2 asked M3 to watch (a telling word that every document holds): none of the series rule's 17 units was touched by a refusal, and M3 saw nothing new of it.

## The consent agenda's vote and the matters the minutes dispose of otherwise (M4)

The consent agenda's vote took every consent item no other vote had taken. It now leaves out a consent item whose words the minutes print, at the floor (`TEXT_FLOOR`, 0.5), in a disposing stretch, and that the consent vote's own stretch holds under the floor. A no-vote stretch is the minutes between the end of one vote's declaration and the start of the next vote's passage, and from the last declaration to the end. A disposing stretch is the part of a no-vote stretch that follows one of the clerk's headings of disposition, up to the next heading of any kind. The headings of disposition are four patterns (`DISPOSITION_HEADINGS`), each a whole line:

- `THE FOLLOWING MATTER[S] WAS|WERE DEFERRED:` (also `MATTER(S)` and `ITEMS`);
- `THE FOLLOWING ... REFERRED` and whatever follows on the line (`TO COMMITTEE:`, `TO THE TRANSPORTATION AND`);
- `THE FOLLOWING ... INTRODUCED, READ[,] AND DEFERRED:` or `... AND REFERRED ...`;
- `NOTE: The following matter[s] was|were withdrawn:`, with or without `NOTE:`. This one is not in capitals; the plan's wording says "a line in capitals", and the reading showed that twelve of the candidates stand under it.

The consent vote's evidence then reads `<n> consent items; disposed: <item ids>`. There is no new method and no new reason. A consent vote whose every item is disposed is `unlinked` as `no_consent_items` with the evidence `disposed: <ids>`.

Every figure here is on meetings the rule was built or adjusted on. None is a score. Sources: `m4-candidates.txt` (`m4-scripts/01-candidates.py`), `m4-headings.txt` (`02-headings.py`), `m4-run-03-rematch.txt` (`03-rematch.sh`), `m4-figures.txt` (`04-figures.py`), `m4-removal-check.txt` and `m4-removal-check-first.txt`. M4 wrote to no database. Its proposals are under `$OLD/out3/m4/`, so the files of M1 (`$OLD/out3/`), M2 (`out3/m2/`) and M3 (`out3/m3/`) stand as those milestones' figures read them; the plan's text says `$OLD/out3/`.

The reading came before the rule. By program, over every class of the old years, the consent links whose item scores at 0.5 or more in a no-vote stretch and under 0.5 in the consent stretch are 41, in 30 meetings (tuning 11, held_out 15, reserve 15); 38 of them, in 29 meetings, stand under one of the four headings. The M4 session read each against the minutes (`m4-candidates.txt` holds each with its heading, its reading and a quotation). This is the reading of the session that built the rule, with the proposal in view. It is not a blind reading.

What the rule removes: 38 consent links of 29 consent votes in 29 meetings (tuning 11 in 9, held_out 13 in 12, reserve 14 in 8). No other proposal of any vote changes. Consent links go from 4,884 to 4,846.

| heading | links removed |
|---|---|
| a `DEFERRED` heading | 13 |
| the withdrawn note | 12 |
| a `REFERRED` heading | 7 |
| `INTRODUCED, READ, AND DEFERRED` | 6 |

By the session's reading, 37 of the 38 were not adopted by the consent vote and 1 was: none is unread. The one right link lost is clip 1536 item 80, a budget transfer of $6,000.00 that the consent agenda adopts as Ordinance No. 22-44. The minutes defer its neighbour of the same series (item 81, $6,525.00) under `THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED:`; item 80 scores 0.525 in that stretch and 0.427 in the consent stretch, where its table is printed letter by letter. Item 81, the one the minutes do defer, scores 0.538 in the consent stretch and so stays with the consent vote: in that meeting the rule takes the wrong one of the pair. By the plan's trade (a stricter test is kept at up to five right links lost for each link not right removed) the rule is kept: 1 lost for 37 removed.

The named cases.

- Final-sample row 5 (clip 474 item 4, the revocation of Avia Valet's certificates, deferred by its own motion under `THE FOLLOWING MATTERS WERE DEFERRED:`): no longer the consent vote's. It scores 0.988 under the heading and 0.494 in the consent stretch, so it passes the floor by 0.006. No constant was moved for it.
- Clip 474 item 46 (M3's finding: a stub row whose matter is adopted by its own roll call): still the consent vote's. No heading names it; it is outside the rule.
- Clip 474 item 49 (laid on the table by a motion printed between two votes) and clip 479 item 6 (an ordinance introduced by itself): still the consent vote's. Neither stands under a heading.
- Row 8 of the second tuning sample (clip 1532 item 27, printed only under `The following was read by the City Clerk:`): still the consent vote's. That line is no heading of disposition; the plan names this kind as one the rule may not reach.

What the rule does not reach, counted for M8 and not built. The rule asks the consent vote's whole stretch for the item's words, and a long consent stretch holds half the words of many items it does not adopt. 74 consent links in 27 meetings are kept though their item stands at the floor under a heading of disposition. For 9 of them, in 9 meetings, the item scores 0.75 or more under the heading while no window of the consent stretch the length of the item holds it at the floor (clips 443, 450, 479, 480, 971, 1005, 1520, 1536 and 1599; listed in `m4-figures.txt`). Of those 9 only clip 1536 item 81 was read. They are likely links not right that the rule leaves.

How much of the consent links anyone has read. Consent links are 4,846 of the 5,751 links M4 proposes (84.3%). The pilot's three samples read 69 of them blind, of which 68 are still proposed (67 `right` in the operator's column; the other is clip 1532 item 27). Six more were read by a session without a blind reading. The other 4,772 (98.5%) have been read by nobody. The 38 the rule removed were all read, by the session that built the rule.

## The old years by the mended rules (M4)

Where the matcher stands on 2010, 2016 and 2022 with M1 to M4 in place, beside the pilot. These are the years every rule was built and adjusted on: the table is a record, not a measurement, and no figure in it says how the matcher does on meetings nobody has read. That is what M5 to M9 are for. From `m4-figures.txt`; 1,470 paired votes at every stage.

| | the pilot | M1 | M2 | M3 | M4 |
|---|---|---|---|---|---|
| votes proposed a link | 986 | 1,013 | 1,037 | 1,026 | 1,026 |
| votes proposed no item | 11 | 11 | 11 | 11 | 11 |
| votes left unlinked | 473 | 446 | 422 | 433 | 433 |
| links, all | 5,599 | 5,774 | 5,797 | 5,789 | 5,751 |
| links by `consent_section` | 4,731 | 4,882 | 4,881 | 4,884 | 4,846 |
| links by `amount` | 337 | 355 | 355 | 355 | 355 |
| links by `case_number` | 96 | 97 | 97 | 97 | 97 |
| links by `cited_number` | 26 | 26 | 26 | 26 | 26 |
| links by `text` | 386 | 391 | 391 | 380 | 380 |
| links by `text+order` | 23 | 23 | 20 | 20 | 20 |
| links by `text+series` | 0 | 0 | 27 | 27 | 27 |
| unlinked: `no_candidate` | 369 | 378 | 378 | 378 | 378 |
| unlinked: `two_or_more` | 65 | 65 | 41 | 41 | 41 |
| unlinked: `no_items` | 36 | 0 | 0 | 0 | 0 |
| unlinked: `thin_text` | 0 | 0 | 0 | 9 | 9 |
| unlinked: `series_differs` | 0 | 0 | 0 | 2 | 2 |
| unlinked: `role_unknown` | 2 | 2 | 2 | 2 | 2 |
| unlinked: `no_consent_items` | 1 | 1 | 1 | 1 | 1 |

The pilot's column is the figures the plan gives for it, counted again from the pilot's files. Votes proposed a link: 986 to 1,026 of 1,470 (67.1% to 69.8%). By class at M4: tuning 494 of 741 linked, held_out 295 of 396, reserve 237 of 333. The votes whose method or reason differs between the pilot and M4 are 74: the 36 that were `no_items` (27 linked, 9 `no_candidate`), 24 from `two_or_more` to `text+series`, 3 from `text+order` to `text+series`, and 11 from `text` to a refusal.

The pilot's three link samples scored once more by program (adjusted on: every rule was built with these rows in sight). Final-sample row 133 is in no tally, as before.

By `compare-links` against the blind tables (keyed files `$OLD/out3/m4/rescored-<sample>-pilot.tsv` and `-m4.tsv`, each with the blind rows beside it):

| | the pilot | M4 |
|---|---|---|
| links to the item read | 314 | 330 |
| links not as read | 6 | 7 |
| votes with no link, none read | 112 | 110 |
| votes with no link where an item was read | 36 | 20 |
| consent rows whose link is no longer proposed | 0 | 1 |

Links as read are 314 of 320 for the pilot and 330 of 337 for M4. The 7 not as read at M4 are the cited number of clip 1008 (sampled twice), the consent row of clip 1532, and four rows of clip 985 whose blind reading says `none` because the meeting had no stored item when it was read (the pilot's tuning readings answered such rows `none` by convention); no blind reading names an item for those four. A consent row asks about one item of the consent vote; when the vote no longer takes that item `compare-links` has no row to score, so final-sample row 5 is counted beside the table.

By the operator's column of the pilot's keyed files:

- Of the 8 sampled links not right (four in the final sample, two in each tuning sample), 5 are no longer proposed: final-sample rows 5 (M4), 84 (`thin_text`), 40 and 73 (`series_differs`), and tuning-sample row 74 (`thin_text`). 3 still are: the cited number of clip 1008, in both tuning samples, and the consent row of clip 1532.
- Of the 312 sampled links right, none is lost.
- Of the 36 sampled votes that should have linked, 18 now link to the item read, none links to another item, and 18 still have no link (17 of the 18 gained are in the final sample and 1 in the first tuning sample).
- Of the final sample's 122 links of the pilot, M4 still proposes 118, all `right` in the operator's column (the pilot: 118 of 122; by words alone 27 of 27 where the pilot had 27 of 30). This is not the bar met: the four were removed by rules built with those four rows in sight.

The sha256 of `src/docket/analysis/vote_item_match.py` at M4 is `57220f5f2d5b71fa00ae48c97c532af7fcb9ccedfdab39dd634b4d214e05104f`.
