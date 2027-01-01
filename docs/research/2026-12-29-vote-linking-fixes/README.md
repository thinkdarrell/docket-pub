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

## The fresh years (M5)

No code. The second copy, `docket_pilot_fixes`, was made, loaded and its agendas and minutes fetched by the directing session (the plan's Decision Log holds what each step printed). M5 ran existing commands against it from `m5-scripts/`, each after the guard lines, which printed `docket_pilot_fixes` for psql and for the application's own connection every time. The transcripts are `m5-run-01-check-dump-dry-run.txt`, `m5-run-03-apply-twice.txt` and `m5-run-04-items-passages-rematch.txt`; every figure below is from them or from `m5-figures.txt`, which `m5-scripts/05-figures.py` wrote from files alone.

What was and was not looked at. A fresh year's `tuning` meetings may be read; its `held_out` and `reserve` meetings are the held meetings, and nobody reads them until M9. Of the held meetings this milestone saw sums only, by year and class. Each command's printed lines went whole to a file under `$NEW/out/` that the session did not open and were shown through `m5-scripts/held_filter.py`, which passes a line only when every clip it names is `tuning` and otherwise counts it. Not opened by the session, by eye or by any program that prints a line of them: `items-held.jsonl`, `passages-held.jsonl`, `proposed-links-held_out.jsonl`, `proposed-links-reserve.jsonl`, the five `agenda-plan-<year>.jsonl` and the three `agenda-applied-<year>.jsonl` (programs summed them; of the plan files a program printed rows of tuning meetings only, the class asserted), the unfiltered outputs under `$NEW/out/` (`agenda-dry-run-<year>.txt`, `m5-agenda-applied*-<year>.txt`, `m5-items.txt`, `m5-passages.txt`, `m5-rematch-<class>.txt`), and the minutes and the agenda of every held meeting. `$NEW/out/meetings.txt` (date, clip, type, class and counts of every meeting, no text) was read. Read by eye, of tuning meetings: the unmatched rows of the 2009 and 2014 dry runs (stored title beside the PDF's, the five and six meetings with most), the lines `passages` lists of single votes, and four links by words of 2009 with their item's title.

### The check, the dump, the write

`hide_heading_links.py check --city birmingham --by-year` printed `an active link to a heading=0` and `check: ok` (votes 3,073; linked 1,240; source missing 97; by year as the plan's authoring figures: 764, 595, 754, 544, 416 votes).

The dump of the copy as loaded: `$NEW/out/copy-as-loaded-m5.dump`, 5,229,382 bytes, sha256 `757c0cbd0e12878165106417a08f00d607e59bad48a442c08b3989568b2d37eb`.

Written, to `docket_pilot_fixes` and no other database, by `apply --insert-empty --yes` for 2013, 2018 and 2021: `agenda_items` 7,892 rows updated and 339 inserted in 151 meetings, none faulted, none left alone by the guard. `agenda_items` 16,230 rows before and 16,569 after; rows with a description 0 and 8,231; `meetings`, `votes`, `member_votes` and `vote_agenda_items` the same count and the same md5 of every row before and after; the database 59,561,663 and 94,402,239 bytes. The second apply of each year changed nothing (`meetings applied=0 ... rows updated=0 items inserted=0`). 2009 and 2014 were not applied, because their dry runs stopped.

### The agenda text, per year

| | 2009 | 2013 | 2014 | 2018 | 2021 | the old years |
|---|---|---|---|---|---|---|
| council meetings | 54 | 54 | 55 | 52 | 53 | 52, 53, 53 |
| with an agenda link | 53 | 53 | 54 | 50 | 52 | |
| agenda text fetched | 52 | 53 | 54 | 50 | 52 | |
| planned by the dry run | 50 | 51 | 51 | 50 | 50 | 51, 52, 49 |
| planned, of those with an agenda link | 94.3% | 96.2% | 94.4% | 100.0% | 96.2% | |
| skipped: no agenda | 1 | 1 | 1 | 2 | 0 | |
| skipped: fetch failed | 1 | 0 | 0 | 0 | 0 | |
| skipped: no marker found in the text | 1 | 1 | 2 | 0 | 1 | |
| skipped: unmatched share above 25% | 1 | 1 | 1 | 0 | 0 | |
| skipped: number twice in PDF | 0 | 0 | 0 | 0 | 1 | |
| rows with a marker | 2,219 | 2,724 | 2,589 | 3,062 | 2,357 | |
| unmatched rows | 190 | 82 | 135 | 50 | 112 | |
| unmatched share | 8.56% | 3.01% | 5.21% | 1.63% | 4.75% | 4.04%, 4.26%, 2.40% |
| the dry run | STOP, exit 4 | exit 0 | STOP, exit 4 | exit 0 | exit 0 | |
| matched rows (`matched_number_only` + `matched_text`) | 2,029 | 2,642 | 2,454 | 3,012 | 2,245 | |
| of them `matched_number_only` (`D272`) | 1,991, 98.1% | 46, 1.7% | 98, 4.0% | 6, 0.2% | 57, 2.5% | |
| `not_in_pdf` / `text_differs` / `tail_differs` | 139 / 48 / 3 | 63 / 17 / 2 | 125 / 8 / 2 | 43 / 5 / 2 | 97 / 8 / 7 | |
| meetings with no stored item the dry run would give items | 2 (130 items) | 1 (37) | 4 (210) | 1 (64) | 7 (238) | |
| applied: rows updated | not applied | 2,635 | not applied | 3,012 | 2,245 | |
| applied: items inserted | not applied | 37 | not applied | 64 | 238 | |
| applied: meetings | not applied | 51 | not applied | 50 | 50 | |
| meetings given items by `--insert-empty`, by class | none | held 1 | none | held 1 | tuning 4 (128 items), held 3 (110) | |
| items that are not headings | 2,221 | 2,829 | 2,633 | 3,126 | 2,646 | |
| of them with full text | 0, 0.0% | 2,672, 94.5% | 0, 0.0% | 3,076, 98.4% | 2,483, 93.8% | 96.1%, 96.0%, 97.7% |

The one council meeting of 2021 whose id is not a number (reserve, no agenda link) is outside the agenda command's window and is in no row above but the first.

In the three years applied, every inserted item is an item of a council meeting that had no stored item (9 meetings: 2013 one, 2018 one, 2021 seven; the tuning ones are clips 1434, 1419, 1425 and 1424 of 2021 with 61, 31, 23 and 13 items). The stored votes of those nine meetings: 2013 0, 2018 0, 2021 39 (tuning 30, held 9). After the applies no vote of the three years is `no_items`.

Meetings the dry run skipped keep their stored rows as they were. Their stored votes, in the three years applied: 2013 7 (reserve; two meetings), 2018 0, 2021 13 (reserve; the meeting whose agenda prints a number twice).

### The six agendas the fetch skipped

The six the directing session's entry in the plan's Decision Log names: one of 2009 whose body was not a PDF (clip 312, tuning) and five with `no agenda`, of 2009, 2013, 2014 and 2018 (two of 2018); four of the six are tuning meetings (clips 312, 811, 1098, 1146) and two are held. Five of the six have no agenda link at all. Together they hold 88 stored item rows, which keep their stored title, and no stored minutes vote: they cost the measurement no vote. Three of them hold no stored item (the three tuning ones of 2014 and 2018).

### The reader's health, per year

From `passages`, every class together. No meeting shares its minutes with another in any year (`shares its minutes=0`; `held meetings, counted and not listed: ... meetings that share their minutes=0`).

| | 2009 | 2013 | 2014 | 2018 | 2021 | all five | the pilot's years (2010, 2016, 2022; all) | the plan's line |
|---|---|---|---|---|---|---|---|---|
| meetings whose minutes were read | 43 | 44 | 48 | 47 | 43 | 225 | | |
| stored minutes votes | 764 | 595 | 754 | 544 | 416 | 3,073 | | |
| paired | 762 | 593 | 754 | 543 | 416 | 3,068 | | |
| not found in the minutes | 2 | 2 | 0 | 1 | 0 | 5 | | |
| paired, of the votes of minutes read | 99.7% | 99.7% | 100.0% | 99.8% | 100.0% | 99.8% | 99.5, 99.8, 100.0; 99.8 | at least 97 |
| with a declaration, of the paired | 99.2% (756) | 99.8% (592) | 100.0% | 100.0% | 100.0% | 99.8% (3,061) | 100.0, 99.8, 100.0; 99.9 | at least 98 |
| role `unknown`, of the paired | 1.3% (10) | 0.2% (1) | 0.0% | 0.4% (2) | 0.0% | 0.4% (13) | 1.4, 1.4, 0.0; 1.0 before the reader's mend (0.0, 0.3, 0.0; 0.1 after) | at most 3 |
| declared result differs from the stored | 23 | 23 | 3 | 4 | 6 | 59 | | |

Paired votes by class (tuning / held_out / reserve): 2009 239 / 337 / 186; 2013 212 / 163 / 218; 2014 451 / 105 / 198; 2018 193 / 252 / 98; 2021 218 / 48 / 150; all 1,313 / 905 / 850.

### The rematch, per year and class

One line a paired stored vote; the matcher at sha256 `57220f5f...` (M4's), the reader at `51342220...`; each class's second run byte for byte the first. For the held classes these are counts and nothing else was seen.

| votes | 2009 | 2013 | 2014 | 2018 | 2021 | 2013+2018+2021 | all five |
|---|---|---|---|---|---|---|---|
| tuning: votes | 239 | 212 | 451 | 193 | 218 | 623 | 1,313 |
| tuning: link | 128 (53.6%) | 141 (66.5%) | 207 (45.9%) | 118 (61.1%) | 175 (80.3%) | 434 (69.7%) | 769 (58.6%) |
| tuning: no item | 3 | 0 | 2 | 4 | 14 | 18 | 23 |
| tuning: unlinked | 108 | 71 | 242 | 71 | 29 | 171 | 521 |
| held_out: votes | 337 | 163 | 105 | 252 | 48 | 463 | 905 |
| held_out: link | 159 (47.2%) | 91 (55.8%) | 60 (57.1%) | 162 (64.3%) | 36 (75.0%) | 289 (62.4%) | 508 (56.1%) |
| held_out: no item | 6 | 1 | 0 | 1 | 3 | 5 | 11 |
| held_out: unlinked | 172 | 71 | 45 | 89 | 9 | 169 | 386 |
| reserve: votes | 186 | 218 | 198 | 98 | 150 | 466 | 850 |
| reserve: link | 89 (47.8%) | 114 (52.3%) | 96 (48.5%) | 59 (60.2%) | 135 (90.0%) | 308 (66.1%) | 493 (58.0%) |
| reserve: no item | 3 | 12 | 0 | 1 | 4 | 17 | 20 |
| reserve: unlinked | 94 | 92 | 102 | 38 | 11 | 141 | 337 |

Votes linked by method (the links are the same numbers but for `consent_section`, whose links are in brackets):

| | `consent_section` | `amount` | `case_number` | `cited_number` | `text` | `text+order` | `text+series` |
|---|---|---|---|---|---|---|---|
| tuning 2009 | 16 [351] | 12 | 0 | 0 | 39 | 1 | 60 |
| tuning 2013 | 16 [424] | 22 | 14 | 8 | 78 | 1 | 2 |
| tuning 2014 | 26 [1,035] | 65 | 14 | 10 | 74 | 8 | 10 |
| tuning 2018 | 21 [1,134] | 33 | 20 | 2 | 40 | 0 | 2 |
| tuning 2021 | 21 [900] | 42 | 24 | 1 | 86 | 0 | 1 |
| tuning, 2013+2018+2021 | 58 [2,458] | 97 | 58 | 11 | 204 | 1 | 5 |
| tuning, all five | 100 [3,844] | 174 | 72 | 21 | 317 | 10 | 75 |
| held_out 2009 | 14 [312] | 15 | 1 | 4 | 49 | 18 | 58 |
| held_out 2013 | 13 [572] | 24 | 9 | 3 | 42 | 0 | 0 |
| held_out 2014 | 7 [257] | 11 | 8 | 0 | 32 | 1 | 1 |
| held_out 2018 | 17 [721] | 59 | 18 | 4 | 57 | 2 | 5 |
| held_out 2021 | 7 [297] | 4 | 9 | 1 | 14 | 0 | 1 |
| reserve 2009 | 10 [253] | 10 | 0 | 1 | 35 | 8 | 25 |
| reserve 2013 | 13 [550] | 22 | 17 | 5 | 48 | 5 | 4 |
| reserve 2014 | 13 [463] | 38 | 4 | 0 | 32 | 3 | 6 |
| reserve 2018 | 9 [578] | 8 | 11 | 0 | 27 | 4 | 0 |
| reserve 2021 | 14 [540] | 41 | 14 | 1 | 65 | 0 | 0 |
| held (both), 2013+2018+2021 | 73 [3,258] | 158 | 78 | 14 | 253 | 11 | 10 |
| held (both), all five | 117 [4,543] | 232 | 91 | 19 | 401 | 41 | 100 |

No link, by reason (`procedural` is the `no_item` votes):

| | `no_candidate` | `two_or_more` | `no_items` | `thin_text` | `role_unknown` | `procedural` | other |
|---|---|---|---|---|---|---|---|
| tuning 2009 | 23 | 79 | 0 | 0 | 6 | 3 | |
| tuning 2013 | 70 | 1 | 0 | 0 | 0 | 0 | |
| tuning 2014 | 205 | 29 | 0 | 6 | 0 | 2 | `no_consent_items` 1, `consent_unit` 1 |
| tuning 2018 | 65 | 0 | 0 | 4 | 2 | 4 | |
| tuning 2021 | 24 | 3 | 0 | 1 | 0 | 14 | `no_consent_items` 1 |
| held (both) 2009 | 32 | 183 | 45 | 0 | 4 | 9 | `no_consent_items` 1, `no_unit` 1 |
| held (both) 2013 | 151 | 11 | 0 | 0 | 1 | 13 | |
| held (both) 2014 | 109 | 24 | 12 | 2 | 0 | 0 | |
| held (both) 2018 | 111 | 15 | 0 | 0 | 0 | 2 | `no_unit` 1 |
| held (both) 2021 | 18 | 2 | 0 | 0 | 0 | 7 | |
| held (both), 2013+2018+2021 | 280 | 28 | 0 | 0 | 1 | 22 | `no_unit` 1 |
| held (both), all five | 421 | 235 | 57 | 2 | 5 | 31 | `no_consent_items` 1, `no_unit` 2 |

`kind_differs` and `series_differs` are 0 in every class and year. `m5-figures.txt` holds each class apart.

### Which years are doubtful, by the plan's test

- 2009: doubtful. Its agenda dry run stops: unmatched 190 of 2,219 rows with a marker, 8.56%, over 5%. No other test fails (planned 50 of 53 linked meetings, 94.3%; paired 99.7%; declared 99.2%; unknown 1.3%; no shared minutes).
- 2013: not doubtful.
- 2014: doubtful. Its agenda dry run stops: unmatched 135 of 2,589, 5.21%, over 5%. No other test fails (planned 51 of 54, 94.4%; paired 100.0%; declared 100.0%; unknown 0.0%).
- 2018: not doubtful.
- 2021: not doubtful (unmatched 4.75%, under the line by 0.25 of a point; planned 50 of 52, 96.2%).

By the plan's default a year whose dry run stopped is left out whole, which leaves 2013, 2018 and 2021: three years. The session decides nothing; the question is the operator's.

Why, read in the tuning meetings only (`m5-unmatched-by-class.txt`; `02-unmatched-by-class.py --rows`). 2014, tuning: 77 unmatched rows, 71 of them `not_in_pdf`, and 68 of those 71 are stored rows whose title says `ADDENDUM`: items added to the meeting after the agenda PDF was printed, numbered past its last item (clip 726 of 2014-03-04: eleven, `ADDENDUM ITEM 57.` to `66.`, all budget ordinances), often stored two or three times over. It is the kind the pilot's years showed at 4.0% and 4.3%, here a little more of it. 2009, tuning: 57 unmatched rows; 41 `not_in_pdf`, of which 8 say `ADDENDUM` and 33 do not but are of the same make (items numbered past the PDF's last, e.g. clip 323 `ITEM 32.` to `38.`); and 15 `text_differs` whose stored title is under 80 characters, the clerk's note of what was done in place of the item's words (`ITEM 24.- PASSED`, `CONSENT ITEM 32. WITHDRAWN`, `ITEM 21. & 22 were approved together`), which the PDF's item cannot match. The held meetings' unmatched rows were counted, not read: 2009 held_out 85 and reserve 48; 2014 held_out 26 and reserve 32.

What the two years are as they stand on the copy, since nothing was written for them: none of their items has a description (2009 0 of 2,221, 2014 0 of 2,633), their meetings with no stored item still have none (2009 two meetings with 46 votes, 2014 one with 12 votes and four with none), and the rematch ran on the stored titles. For 2009 those titles are bare markers: of the 733 items of its tuning meetings 676 have under 40 characters of text (median 16), and every one of its 60 tuning links by `text+series`, 37 of its 39 by `text` and its one by `text+order` is to an item with under 40 characters (`ITEM 10.`, `CONSENT ITEM 24.`): the "words" matched are the item's number (`m5-item-text-of-links-by-words.txt`). So the 2009 lines of the three proposals files are not a rematch on item text, and 143 of the five years' 175 `text+series` votes are 2009's. 2014's stored titles hold words (median 255 characters in tuning) but are cut, and 45.9% of its tuning votes link where the three applied years link 69.7%.

### What the held meetings give a final sample

Links in the held meetings (held_out and reserve together), all five years and the three not doubtful: `consent_section` 4,543 and 3,258 (117 and 73 consent votes); `amount` 232 and 158; `case_number` 91 and 78; `cited_number` 19 and 14; `text` 401 and 253; `text+order` 41 and 11; `text+series` 100 and 10. With the three years, `cited_number`, `text+order` and `text+series` each have fewer than 20 links in the held meetings; with all five, `cited_number` has 19. The plan expected, by the pilot's rates on five years, about 26 `cited_number` and 23 `text+order` in the held half.

## The sampling commands, the conventions and the rehearsal sample (M6)

No rule of the reader or the matcher changed (`src/docket/analysis/vote_item_match.py` sha256 `57220f5f…104f` before and after). What changed is how a sample is drawn, how it is printed, and how two readings become one table.

### `sample-links`

`scripts/vote_pilot.py sample-links` takes, beside what it took:

- `--proposed` and `--class` more than once: one sample over the held_out and reserve files together. A line of a class not named, a twin clip, and `tuning` beside a held class are refused.
- `--method-size METHOD=N`: a size for one method in place of `--per-method`.
- `--consent-per-vote K`: at most K sampled links of one consent vote, taken in the draw's md5 order, the next link taking a passed-over link's place.
- `--all-no-item`: every vote proposed `no_item` (stratum `no_item`), beside `--unlinked-per-year` votes proposed `unlinked` of each year.
- `--exclude-votes FILE`: vote ids passed over.
- `--year YYYY`, more than once: only the lines of those years are counted or drawn. Not in the plan's M6; added because gate 1 left 2009 and 2014 out whole and the files under `$NEW/out/` still hold their lines. Test: `test_a_draw_of_the_years_named_holds_no_line_of_another_year`.
- `--words-shown N`: on the sheet, words longer than 2N characters are shown as their first and last N with their length and the offset in the minutes where they begin. The two tables are the same bytes with and without it.

The draw is still by the md5 of `<key>:<vote id>:<item id>`; the same input gives the same bytes.

### `merge-readings`

`scripts/vote_pilot.py merge-readings --a FILE --b FILE [--c FILE] --out FILE [--blind TABLE] [--cache DIR] [--differing FILE]` (`--a`, `--b`, `--c` each once or more, one file a reader). Where A and B answer alike the row takes that answer; where they differ, C's, and the note begins `readers differed`. It refuses a row read twice in one set, a row in one set and not the other, an answer the row's question does not allow, a C row that did not differ, and with `--cache` a quotation that is empty, over 200 characters or not in the minutes. While a differing row has no third reading it prints the counts, writes the differing rows where `--differing` says, writes no `--out`, and exits 2.

### The conventions and the aids

`conventions.txt` (sha256 `0f49c7b174192f7297f4f3fc11532d374fccc53d24465eb4f6de84b887616638`) is the one file for the rehearsal and the final sample, written before the rehearsal sample was drawn. It is the pilot's last conventions with the plan's four changes (paths and tools; the operator's ruling word for word; one rule for a meeting with no listed item; an item with no marker is the agenda PDF's) and two sections that are not rules for an answer (two readers each alone; what the cut sheet shows). Its foot lists the differences.

`m6-scripts/`: `view.py`, `items.py`, `mins.py`, `put.py`, `batches.py`, over `common.py`. Each takes `--run DIR --sheet FILE --class CLASS` and names no sample. `mins.py` refuses a meeting with no row in the sample; `put.py --rows ROWS --out FILE` writes only the reader's own file and refuses a row outside the batch and a quotation not in the minutes of the row's meeting. `selfcheck.py` tries all of it on files it builds: `36 checks, 36 ok` (`m6-aids-selfcheck.txt`).

### The rehearsal sample

Drawn by `m6-scripts/01-draw.sh` from the tuning meetings of 2013, 2018 and 2021 (`--class tuning --year 2013 --year 2018 --year 2021 --key fixes-rehearsal-1 --per-method 20 --method-size consent_section=30 --consent-per-vote 2 --unlinked-per-year 10 --all-no-item --words-shown 1500`), to `$NEW/out/rehearsal-sample{-blind.md,-blind.tsv,.tsv}`; a second run to `$NEW/out/m6-second-run/` is byte for byte the same. Everything below is from `m6-figures.txt`; the session opened none of the three files.

| | there are | drawn | short |
|---|---|---|---|
| `consent_section` (size 30, at most 2 a vote) | 2,458 links of 58 votes | 30, of 23 votes | 0 |
| `amount` | 97 | 20 | 0 |
| `case_number` | 58 | 20 | 0 |
| `cited_number` | 11 | 11 | 9 |
| `text` | 204 | 20 | 0 |
| `text+order` | 1 | 1 | 19 |
| `text+series` | 5 | 5 | 15 |
| `amount+order`, `case_number+order`, `cited_number+order` | 0 | 0 | 20 each |
| votes left unlinked, 2013 / 2018 / 2021 | 71 / 71 / 29 | 10 / 10 / 10 | 0 |
| votes proposed `no_item` | 18 | 18 | |

155 rows: 107 links and 48 votes with no link; 2013 45 rows, 2018 55, 2021 55; 51 of the 59 tuning meetings that hold a vote; 690 lines of 2009 and 2014 passed over and no row of either year. 30 rows ask about one item, 125 ask which item.

The sheet is 1,256,867 bytes: its 155 rows 379,459 (43 blocks cut, 211,162 characters not shown) and the items of its 51 meetings 876,641. It is not a file to read whole. A reader reads its batch through `view.py` and `items.py`: by `batches.py`'s batches a reader's rows are 76,000 to 101,000 bytes (the short last batch less) and the items of its meetings, listed at 170 characters each, 74,000 to 150,000.

### What the held meetings of the three years give a final sample

Sums of the held files by `m6-scripts/03-held-counts.py`, no line printed. Links in held_out and reserve together: `consent_section` 3,258 of 73 votes (219 under a cap of 3 a vote), `text` 253, `amount` 158, `case_number` 78, `cited_number` 14, `text+order` 11, `text+series` 10, the three other `+order` methods 0. Against M9's sizes: four methods reach their size; `cited_number`, `text+order` and `text+series` cannot reach 20 read rows. Votes left unlinked 310 (2013 163, 2018 127, 2021 20), proposed `no_item` 22.

### The removal check

`tests/removals/birmingham-vote-linking-fixes/m6.json`, 120 removals. First run (`m6-removal-check-first.txt`): 115 failed a test, 5 survived; four were given assertions and one a `survives` reason. The closing run is `m6-removal-check.txt`.

## The rehearsal (M7)

The rehearsal sample's 155 rows were read blind and then compared. Everything here is from `m7-figures.txt`, written by `m7-scripts/03-settle.py` from the committed files; the verdicts are the M7 session's proposals and the `operator` column of `rehearsal-sample.tsv` is empty. This comparison is a score: no rule was adjusted on these meetings (the tuning meetings of 2013, 2018 and 2021). It is a rehearsal on 107 links, not the measurement the bar is held by.

### How it was read

Two sets of readers, A and B, each covered all 155 rows in the batches `m6-scripts/batches.py` lays out (five sessions a set, 5 to 39 rows a session), each session a fresh one with its own output file and scratch directory, given the conventions file (sha256 `6f37dc75…`), the aids, the sheet's path and its rows, and nothing of what the sample is. Each reading was written through `put.py`. By program (`m7-scripts/01-check-readings.py`): each file holds its own batch's rows only, each once, and each set holds every row 1 to 155 exactly once. `merge-readings` checked every quotation against the minutes and found A and B the same on 153 rows and different on 2 (rows 86 and 153, both rows that ask which item; the 30 consent rows all the same). One third reader, C, read those two with both answers before it: it sided with B on row 86 and with A on row 153. The readers' files (`rehearsal-readings/`) and the one blind table (`rehearsal-sample-blind.tsv`) were committed in `d7f304e` before the keyed file was opened or `compare-links` run.

### Right of read, as proposed

| method | rows | right | wrong | threshold `ceil(0.95 n)` | |
|---|---|---|---|---|---|
| `consent_section` | 30 | 30 | 0 | 29 | meets |
| `amount` | 20 | 20 | 0 | 19 | meets |
| `case_number` | 20 | 19 | 1 | 19 | meets |
| `text` | 20 | 20 | 0 | 19 | meets |
| `cited_number` | 11 | 10 | 1 | 11 | under 20 rows: too small |
| `text+series` | 5 | 5 | 0 | 5 | under 20 rows: too small |
| `text+order` | 1 | 1 | 0 | 1 | under 20 rows: too small |
| all links | 107 | 105 | 2 | 104 (`ceil(0.97 n)`) | meets, 98.1% |
| the four methods with 20 rows | 90 | 89 | 1 | 88 | meets, 98.9% |

No row is held `cannot tell`. The two links proposed wrong (rows 120 and 144) are one kind and it is the reader of passages', not the matcher's: two documents in one unit, so a case number or a cited number of the second document names the item for a vote on the first. In clip 1440 the second ordinance is opened by `to pick up the following ordinance from the table:`; in clip 714 the second resolution is printed with no line of introduction, the kind `D277` names. In both, the unit's words alone score the right item highest (0.870 over 0.685; 0.866 over 0.684).

### The votes with no link

Of the 30 sampled votes left unlinked, 25 were read as acting on no listed item and 5 should have linked, all five of 2021 (2013 0 of 10, 2018 0 of 10, 2021 5 of 10), each a different kind:

| row | clip | the matcher's reason | read | kind | whose |
|---|---|---|---|---|---|
| 75 | 1458 | `no_candidate` | 84 | the item is a stub (`ITEM 84 TRAVEL ADDEMUM JUNE 17-20 PARKER AND HILLIARD`) | the item side's |
| 78 | 1434 | `no_consent_items` | 3 | the consent agenda's own vote; the meeting's cached agenda is its minutes, so its 61 inserted items carry no consent mark | the item side's |
| 79 | 1440 | `no_candidate` | 6 | the true item at 0.499, under the floor of 0.5 | the matcher's |
| 96 | 1459 | `no_candidate` | 9 | an ordinance laid on the table, picked up and adopted amended, printed as a table letter by letter | the item side's and the minutes' |
| 103 | 1460 | `two_or_more` | 1 | a deferral whose unit takes in two memoranda only read before the motion | the reader of passages' |

Row 104 is a link the `thin_text` refusal withheld (a $26,317,152.00 bid given a demolition item at 0.554 with none of its three own pairs): both readers read none, so the refusal was right there.

Of the 18 votes proposed `no_item`, all 18 were read none; none should have linked by the reading. Three of them (rows 113, 136 and 153) are a motion to close the nominations of an appointment, which the conventions do not place: every reader but one answered none and wrote `unsure`, naming the appointment's item. That is the operator's to rule. Twelve are the 2021 motion “to affirm the status of the proposed actions contained on the agenda”, which the conventions do not name either and every reader answered none.

### The kinds of miss, for M8

No kind has two rows that a mend of the matcher reaches. Two documents in one unit has two rows (120 and 144), and a unit that begins too early a third (103); all three are the reader of passages', which this plan does not edit (`D277`). The one miss that is the matcher's is row 79, a true item 0.001 under the floor, one row. The rest are the item side's (`D278`): a stub, and a meeting whose agenda link serves its minutes.

### What the rehearsal showed about the protocol

The readers were fast: 310 row readings in 2,543 seconds of session time, 8.2 seconds a row, about one tool call a row, because each reader batched many searches into one command. The pilot's readers took about four seconds a row. Every reader said it searched the minutes for every row but one, which said it had not for three rows (91, 93 and 94, each a motion to affirm the status of the agenda). The readers' closing reports carried their answers, which the session had not meant to see before the commit. What went wrong with the aids and the conventions is listed in the plan's Surprises for M7, with what M9 should do differently.

## The mends the rehearsal asked for (M8)

Everything here is from `m8-trials.txt`, `m8-run-01-rematch.txt`, `m8-figures.txt`, `m8-removal-check.txt` and `m8-aids-selfcheck.txt`. The verdicts of the rehearsal are still M7's proposals; the operator has not ruled.

### What was tried, and what was kept

`m8-scripts/01-trials.py` runs variants of the matcher (its source as it stood before M8, one piece of text replaced) over every meeting that may be read: the 122 meetings of the old years (1,470 votes) and the 59 tuning meetings of 2013, 2018 and 2021 (623 votes), and scores each on the read rows there are: 485 read votes that ask which item (the rehearsal and the pilot's three samples) and 100 read consent rows. As built before M8 the read votes stood: link right 309, link wrong 3, no link and none read 148, no link and should link 24.

| Mend | Votes that change of 2,093 | On the read rows | Kept |
| --- | --- | --- | --- |
| The floor of `text` at 0.499 or 0.495 (row 79's item scores 0.4987) | 0 | nothing: under the floor row 79 is `thin_text` | no |
| The floor at 0.49 | 6 gain a link | 1 new link known wrong (old clip 974, at 0.495), 0 new right | no |
| The floor at 0.45 | 14 | 2 new wrong, 1 new right, 1 right link lost | no |
| The floor at 0.495 and `thin_text` asking fewer pairs of a short unit | 1 (row 79) | 1 new right; a figure fitted to one row, a known wrong link 0.004 below it | no |
| `token_after_vote`: a vote before a second document whose token named the unit's item is left unlinked | 3 | 2 links not right removed (rows 120 and 144), 0 right links sent to the queue | yes |
| The whole unit left unlinked when its token stands after its first vote | 6 | 2 removed, 1 right link lost (row 155) | no |
| A token's link refused when the unit's clear words name another item | 7 | 2 removed, 1 right link lost | no |

The one mend kept is a refusal, and it mends nothing of the reader of passages: the two votes it takes from wrong items go to the hand-rulings queue as votes that should link (their true items are 43 and 52). The reader's cut of the unit stays owed (`D277`). The refusal is switched by one name, `ANCHOR_REFUSALS` in `src/docket/analysis/vote_item_match.py`; with it empty the matcher proposes what it did before M8. M7 wrote that no kind of miss had two rows a mend of the matcher reaches; the M8 session read "two documents in one unit" (two rows) as reachable by a refusal that edits only the matcher, and the plan's Decision Log holds both readings for the directing session.

Not built, and owed: a guard against an agenda file that is the meeting's minutes (clip 1434: the two files are the same 37,000 bytes). It is the item side's (`--insert-empty`), outside M8's scope, and matters before step 2 runs on production.

### The rematch after it

| | Votes of the three years | Link before | Link after | `token_after_vote` |
| --- | --- | --- | --- | --- |
| Old copy, every class (2010, 2016, 2022) | 1,470 | 1,026 | 1,026 | 0 |
| New copy, tuning (2013, 2018, 2021) | 623 | 434 | 431 | 3 |
| New copy, held_out | 463 | 289 | 289 | 0 |
| New copy, reserve | 466 | 308 | 308 | 0 |

The proposals files of the old copy and of the two held classes of the new copy are byte for byte what they were before M8. The mend changes three votes, all in the two tuning meetings it was fitted on. So the final sample, if drawn, is drawn from the same proposals M5 wrote, and M8 gives no reason to expect a different figure from it than the rehearsal's.

### The rehearsal rows after the mend (adjusted on)

Not a score: the mend was fitted to rows 120 and 144 of this sample. With it in place the 155 rows show links 105 of 105 right (before: 105 of 107), and votes with no link 32, of which 25 right and 7 that should link (before: 30, 25 and 5). `case_number` falls to 19 rows and `cited_number` to 10.

### What the held meetings of 2013, 2018 and 2021 hold to draw from

Sums only; no line of a held meeting was opened. Unchanged from M6.

| Method | held_out | reserve | Together | Asked by M9 | 20 rows or more |
| --- | --- | --- | --- | --- | --- |
| `consent_section` (at most 3 of one consent vote) | 111 | 108 | 219 | 100 | yes |
| `text` | 113 | 140 | 253 | 60 | yes |
| `amount` | 87 | 71 | 158 | 40 | yes |
| `case_number` | 36 | 42 | 78 | 40 | yes |
| `cited_number` | 8 | 6 | 14 | 40 | no |
| `text+order` | 2 | 9 | 11 | 40 | no |
| `text+series` | 6 | 4 | 10 | 40 | no |

Four methods can reach 20 read rows, in either held class alone or in both; three cannot, even with both classes spent.

### The reading aids

Mended in `m6-scripts/`, with the selfcheck at 52 checks, all ok: `mins.py --tallies` numbers a tally by the sheet's index (it ran one ahead in clip 1133, where rows 86 and 98 stand); an option may stand before or after the clip; the shared arguments may come as one word, as zsh hands them over; `view.py` prints whole rows up to 24,000 characters and names the rows it left; a space in a pattern crosses a line end; `items.py` looks for a word at a word's start and says what it searched; `--log FILE` keeps one line a call. `conventions.txt` was not edited; the lines it needs are listed in the plan's Decision Log for the directing session, and each changes its hash.

## The final sample (M9)

The one blind measurement on meetings no session had read: 357 rows from the held meetings (`held_out` and `reserve`) of 2013, 2018 and 2021, drawn after the rules were fixed, read blind by two sets of readers, committed, and only then compared. Everything here is from `m9-figures.txt`, written by `m9-scripts/04-settle.py` from the committed files. Every verdict is the M9 session's proposal for the operator, not a ruling: the `operator` column of `final-sample.tsv` is empty, and each figure below stands beside its threshold without a word on whether the bar is met, which is the operator's to say. The operator's sheet is `final-sample.md`: the rows not proposed right first, by kind; then twenty rows proposed right, chosen by the md5 of `fixes-final-check:<row number>`; then every row. 2009 and 2014 were left out at gate 1 and are in nothing here.

### The rules, and the draw

The rules stood at commit `34a69dd`: `src/docket/analysis/vote_item_match.py` sha256 `627becca9498a41fc97cdc27172a5cf8d7872bf6dd69105a3ff033be19a7ffa8` (last changed in `575f1c4`), `src/docket/analysis/vote_passage.py` `51342220b319ef8da428fac1e99acb79078b766a323e3627dbdb085dc1e2263b` (`b00f575`), `conventions.txt` `b8d7b549c8e3289e9f0aaac567c97b4e912968c4d514c224f80dc9d622e10473` (`34a69dd`). `rematch` of the two held classes, run once more, wrote M8's bytes. The draw (`m9-scripts/01-rematch-and-draw.sh`, `m9-run-01-rematch-and-draw.txt`), key `fixes-final`, the plan's sizes:

| stratum | there are | drawn |
|---|---|---|
| `consent_section` links (at most 3 of a consent vote; 73 consent votes, 52 with a link drawn) | 3,258 | 100 |
| `text` | 253 | 60 |
| `amount` | 158 | 40 |
| `case_number` | 78 | 40 |
| `cited_number` | 14 | 14 |
| `text+order` | 11 | 11 |
| `text+series` | 10 | 10 |
| votes left unlinked, 2013 / 2018 / 2021 | 163 / 127 / 20 | 20 / 20 / 20 |
| votes proposed `no_item` | 22 | 22 |

357 rows: 275 links, 60 votes left unlinked, 22 proposed `no_item`; 71 meetings (36 of 38 `held_out`, 35 of 37 `reserve`): 27 of 2013 (129 rows), 24 of 2018 (134), 20 of 2021 (94). A second draw gave the same bytes.

### How it was read

Sets A and B each covered all 357 rows in the batches `m6-scripts/batches.py --size 15` lays out: 19 sessions for A (13 to 35 rows) and 20 for B (15 to 28), each a fresh session given one brief (`m9-scripts/reader-brief.txt`), its batch and its rows, an output file and a scratch directory of its own with its `--log` file in it, and nothing of how the matcher works or what it proposed. Each reader's closing report held counts, two times, what failed and what it named of its own conduct, and no answer. By program (`m9-scripts/02-check-readings.py`): each file holds its own batch's rows only, each once, each with an answer and a quotation, and each set holds every row 1 to 357 exactly once. `merge-readings` checked every quotation against the minutes and found A and B the same on all 357 rows (257 that ask which item, 100 that ask about one item), so there was no row for a third reader and none was started. The two readers of a row wrote the same quotation on 127 rows and the same note on none. The readers' files (`final-readings/`) and the one blind table (`final-sample-blind.tsv`) were committed in `708bd1a` before the keyed file was opened or `compare-links` run. `compare-links`, run once: `rows=357 right=325 differs=11 should link=21`. The session then read the minutes of each of those 32 rows and of the 8 rows a reader marked `unsure`, and wrote a verdict with a quotation of the minutes for each.

The readers took 6,465 seconds of session time for 714 row readings, 9.1 seconds a row reading (8.2 at the rehearsal). Their logs, counted after the blind commit, show 3,094 calls of `view.py`, `mins.py` and `items.py`, 4.3 a row reading (the least of a reader 2.2, the most 6.2), of them 2,307 of `mins.py`, 3.2 a row reading; a reader made about 1.2 tool calls a row reading, each chaining several aid calls. Sixteen readers named something of their own conduct (`m9-scripts/readers.tsv`): the first `date -u` out of its place or without the `cd` (six); the fixed sequence of the brief not kept to the letter (aid calls chained; `mins.py --at` not run for every row; the middle of a long unit not read where its two ends named the matter; `items.py` by words and not whole); a reading written in the same command as its last look at the minutes, five rows in two readers, each of whom said the look agreed; one `tr` in a filter; one output the harness saved to a file of its own, which the reader did not open. None named an opening of anything forbidden.

### Right of read, as proposed, beside each threshold

| method | rows | right | wrong | cannot tell | threshold `ceil(0.95 n)` | has 20 rows | right against the threshold |
|---|---|---|---|---|---|---|---|
| `consent_section` | 100 | 97 | 2 | 1 | 95 | yes | at or above |
| `amount` | 40 | 37 | 3 | 0 | 38 | yes | below |
| `case_number` | 40 | 40 | 0 | 0 | 38 | yes | at or above |
| `text` | 60 | 59 | 1 | 0 | 57 | yes | at or above |
| `cited_number` | 14 | 14 | 0 | 0 | 14 | no | fewer than 20 rows |
| `text+order` | 11 | 7 | 4 | 0 | 11 | no | fewer than 20 rows |
| `text+series` | 10 | 10 | 0 | 0 | 10 | no | fewer than 20 rows |

`cited_number`, `text+order` and `text+series` have fewer than 20 rows, all there are in the held meetings; by the operator's word at gate 2 they stay off whatever they score.

| the links counted | as drawn: rows | right | threshold `ceil(0.97 n)` | | weighted | threshold | |
|---|---|---|---|---|---|---|---|
| the four methods with 20 rows | 240 | 233 (97.08%) | 233 | at or above | 96.96% | 97.0% | below |
| every method | 275 | 264 (96.00%) | 267 | below | 96.89% | 97.0% | below |

The weighted figure gives each method's share right the weight of its share of the proposed links of the held meetings: `consent_section` 3,258, `amount` 158, `case_number` 78, `text` 253 (3,747 together); with every method `cited_number` 14, `text+order` 11 and `text+series` 10 besides (3,782). `consent_section` is 87% of the weight, so the weighted figure is near that method's 97 of 100; one consent row more or fewer right moves it by 0.87 of a point.

The eleven links not proposed right:

| row | clip | method | verdict | kind | whose |
|---|---|---|---|---|---|
| 49 | 1122 | `consent_section` | wrong | a consent item voted by itself after the consent vote; the item is a stub no unit took | the item side's and the consent rule's |
| 113 | 684 | `consent_section` | wrong | a consent item the minutes list as withdrawn, in a note after the adjournment | the consent rule's |
| 112 | 654 | `consent_section` | cannot tell | the item's document is not in the minutes' print (Ordinance No. 13-56 is not printed) | the minutes' |
| 194 | 645 | `amount` | wrong | the unit takes in matters only listed before the motion, and an amount of one names the item | the reader of passages' |
| 215, 263 | 1096 | `amount` | wrong, wrong | the two votes of one unit: a resolution from the floor whose travel sum, $1,685.70, is another traveller's in a consent item | the matcher's |
| 261 | 701 | `text` | wrong | a stub item of three words (`ITEM 41 Public Purpose Parker`) scores 0.804 in a long unit | the item side's and the matcher's |
| 132, 240, 259, 311 | 687 | `text+order` | wrong, each | the fund budgets of one fiscal year, like items; agenda order gave four of them item 49 | the matcher's |

### Votes proposed `no_item` that should have had a link, an error counted apart

Of the 22 votes proposed `no_item`, 14 were read none and 8 should have had a link, by the reading and the session's own look at the minutes:

| row | clip | date | vote | read | kind |
|---|---|---|---|---|---|
| 350, 321, 185, 331 | 662 | 2013-04-30 | 7854, 7856, 7857, 7866 | 28 | the votes on appointing a nominee to the vacant District 6 seat, each declared not adopted, under `ELECTION TO FILL COUNCIL DISTRICT 6 VACANCY` |
| 340, 300, 352 | 663 | 2013-05-07 | 7831, 7832, 7833 | 45 | the same election, printed in the same words the week after |
| 276 | 715 | 2013-12-17 | 7449 | 1 | a substitute motion to amend the payday and title loans ordinance, declared not adopted |

All eight are the reader of passages' role (`procedural`), not the matcher's choice of item. Seven are one kind in two meetings: whether a failed vote on appointing a nominee takes the appointment's item is the operator's to rule; the conventions say "the vote that makes the appointment takes the appointment's item", and both readers read them so. Two more `no_item` rows (282 and 327) are the motion to reopen nominations, which the conventions do not name; they are proposed right beside the motion to close nominations, with the question put to the operator.

### Votes left unlinked that should have had a link

This is the make-up of the hand-rulings queue. It is not pass or fail and does not decide the bar.

Of the 60 sampled votes left unlinked, 46 were read as acting on no listed item, 13 should have had a link and 1 cannot be told. By year: 2013 2 of 20, 2018 2 of 20 (and the one that cannot be told), 2021 9 of 20. In 2021 only 20 votes were left unlinked in the held meetings at all, and all 20 were drawn; in 2013 there are 163 and in 2018 127.

| kind | rows | 2013 | 2018 | 2021 | whose |
|---|---|---|---|---|---|
| the true item under the floor of 0.5 (0.269 to 0.476) | 151, 257, 288, 304, 324, 329, 332 | 1 | 0 | 6 | the matcher's (304 also the minutes': a table printed letter by letter) |
| a series of like items, none clear of the others | 90, 205, 214, 342 | 1 | 2 | 1 | the matcher's |
| the true item highest by words, its lead 0.146 under the 0.15 asked | 345 | 0 | 0 | 1 | the matcher's |
| the item is a stub that names nobody | 326 | 0 | 0 | 1 | the item side's |
| cannot tell: an addendum item listed with no text | 70 | 0 | 1 | 0 | the item side's |

By the reason the matcher gave: 8 of the 55 `no_candidate` and all 5 `two_or_more`.

### What the sample does not show

The two readers agreed on every row, where the rehearsal's differed on 2 of 155; no third reading tested any row. The agreement is of two readings under one conventions file by sessions of one kind, and a slip both make alike would not show. Whether each reader searched the minutes for every row is counted only per reader, from its log, not per row. Rows 215 and 263 are two votes of one unit and stand as two rows of `amount`'s forty, as the draw gives them.

## What this plan found (M10)

Written at the close, from the records. Nothing was measured, read or judged again to write it: every figure below is one that a figures file of this directory, a section above, or the plan (`plans/completed/birmingham-vote-linking-fixes.md`, under `plans/active/` until its close on 2027-01-01: an "Observed" paragraph, a Surprises entry, an Outcomes entry or an entry of the Decision Log) already holds, and its source stands beside it. The operator is quoted only in words the plan's Decision Log holds. Nothing here was run on production.

### In short

The plan built the three things the operator asked for and a rule for the consent agenda's vote, and measured the mended matcher once, blind, on meetings no session had read: 357 rows of the held meetings of 2013, 2018 and 2021, each read by two readers ("The final sample (M9)").

The operator ruled on it at gate 3 (the plan's Decision Log, "gate 3, the ruling on the bar"). The directing session recommended four things and the operator's answer, whole, was "all of your recs make sense". By that entry:

- The verdicts of the final sample stand as proposed.
- `consent_section`, `case_number` and `text` may be switched on in step 4.
- `amount`, `cited_number`, `text+order` and `text+series` stay off, their votes going to the rulings queue with the suggestion beside them.
- No vote is marked `no_item` on the matcher's proposal alone: those proposals go to the queue as suggestions.
- A failed vote on appointing a nominee takes the appointment's item, and a motion to reopen nominations is procedural.

The three methods switched on together were right on 196 of 200 sampled links as drawn (98.0%; `ceil(0.97 x 200)` is 194) and 97.16% weighted by each method's proposed links in the held meetings (3,258, 78 and 253), the weighted figure computed by the directing session; both at or above 97% (the same entry).

Five fresh years were planned and three were measured. 2009 and 2014 were left out at gate 1 because their agenda-text dry runs were over the command's 5% stop line, which is a finding for step 2 (below).

### The years

The fresh years of the measurement are 2013, 2018 and 2021. The plan named five: 2009 and 2014 besides. M5's agenda-text dry run stopped for 2009 at 190 of 2,219 marker rows unmatched (8.56%) and for 2014 at 135 of 2,589 (5.21%), over the line of 5% (`UNMATCHED_STOP_SHARE`), so nothing was applied for either year ("The agenda text, per year", from `m5-figures.txt`). Gate 1 was taken at the plan's default, the operator not having answered: both years left out whole (the plan's Decision Log, "gate 1 taken at the plan's default"). Their held meetings were not read and are not spent (the same entry).

What this says to step 2, from the tuning meetings only ("Which years are doubtful, by the plan's test", from `m5-unmatched-by-class.txt`): what fails to match is mostly addendum items, which the stored rows hold and the printed agenda does not (2014, tuning: 77 unmatched rows, 71 of them `not_in_pdf`, 68 of those 71 with `ADDENDUM` in the stored title); in 2009 also the clerk's note of what was done, stored in place of the item's words (15 `text_differs` rows of tuning), and stored titles that are bare markers, so that 1,991 of 2,029 matched rows (98.1%) are matched on the number alone (`D272`; "The agenda text, per year"). 2014 is over the line by six rows and 2021 under it by five (the plan's Outcomes, M5). The stop line is a constant of the operator's command and this plan did not move it (gate 1's entry).

### The three fixes and the consent rule, each on the old years and on the fresh years

A figure on the old years (2010, 2016, 2022) is "adjusted on": the rules were built on those meetings, so it is a record and not a score. The scores are the rehearsal's first comparison (M7, 107 links of the tuning meetings of 2013, 2018 and 2021, before any mend from it) and the final sample (M9).

Stored items for the meetings that have none (`--insert-empty`, M1). What it does: with the flag, `scripts/match_agenda_text.py dry-run` and `apply` give a council meeting that has no stored item, and whose cached agenda parses, every item the agenda prints; without it nothing changes. On the old years: five meetings were given 354 items; the votes `no_items` fell from 36 to 0, 27 of the 36 proposed a link and 9 left `no_candidate`; on the 18 rows of the pilot's final sample in clips 954 and 1541, which no rule was adjusted on, all 11 rows a blind reader answered with a number are linked to that number and the 6 resolutions from the floor get no link ("Items for the meetings that had none (M1)", from `m1-figures.txt`). On the fresh years: nine meetings of 2013, 2018 and 2021 were given 339 items and after the applies no vote of the three years is `no_items` ("The agenda text, per year"). The final sample has no stratum of its own for such meetings, so it shows nothing of them apart. What went wrong: one of the nine (clip 1434, tuning, 2021) was given its items from its minutes, because the city's agenda link for it serves the minutes (the two cached files are the same 37,000 bytes); its 61 inserted items carry no consent mark and its consent vote was left unlinked (rehearsal row 78; "The votes with no link" of M7, and the plan's Decision Log, the M8 session's entry on the guard). The guard against that is not built and is owed before the flag is used on production (`D287`).

The rule for like items of one series (`text+series`, M2). What it does: where the words leave two or more near items and no token names one, the item whose telling words the unit holds is taken, at a share of 0.6 and a lead of 0.3. On the old years, adjusted on: it links 27 votes of 17 units; `two_or_more` falls from 65 votes to 41; six of the twelve final-sample rows of the pilot link, not the eight the plan hoped ("The rule for like items of one series (M2)", from `m2-figures.txt`). On the fresh years: 5 of 5 right at the rehearsal and 10 of 10 on the final sample (`m7-figures.txt`, `m9-figures.txt`). Ten links are all the held meetings of the three years hold, fewer than the 20 rows that show 95%, so the method stays off. Series are still where the matcher fails: of the 13 sampled votes left unlinked that should have had a link, 4 are a series of like items with none clear of the others, and all 5 sampled `two_or_more` votes should have linked; and the four wrong links of `text+order` are one meeting's fund budgets, where agenda order gave four of them item 49 (clip 687; `m9-figures.txt` sections 3 and 5).

The stricter test for links by words alone (`thin_text`, `series_differs`; M3). What it does: a link by `text`, `text+order` or `text+series` is not proposed when its score is under 0.60 and the unit shares fewer than three of the item's own pairs, or when the two sides print series designations that share none; `kind_differs` is built and not in force. On the old years, adjusted on: `thin_text` takes 9 votes of 5 units and `series_differs` 2 votes of 1 unit; none of the eleven was right by the operator's column or the session's reading, and no link the samples hold right is lost; votes proposed a link fall from 1,037 to 1,026 (the plan's Outcomes, M3; `m3-figures.txt`). On the fresh years: `text` was 20 of 20 at the rehearsal, where `thin_text` withheld one sampled link (row 104) and both readers read none, and 59 of 60 on the final sample (`m7-figures.txt`, `m9-figures.txt`). The one wrong link of `text` (row 261) is a stub item of three words that scores 0.804 in a long unit, which `thin_text`, asked only under 0.60, does not refuse (`m9-figures.txt` section 3; the M9 section's table). In the held meetings of the three years `thin_text` refused no vote and `series_differs` none ("The rematch, per year and class": `thin_text` 0 for "held (both), 2013+2018+2021"; `series_differs` 0 in every class and year), so the final sample holds no row either refusal made and says nothing of them.

The consent agenda's vote and what the minutes dispose of otherwise (M4). What it does: the consent vote leaves out a consent item the minutes print under one of the clerk's four headings of disposition (deferred; referred; introduced, read and deferred or referred; the note of the matters withdrawn) and not in the consent vote's own stretch. On the old years, adjusted on: it removes 38 consent links of 29 meetings; by the session's own reading, made before the rule and not blind, 37 were not adopted by the consent vote and 1 was (the plan's Outcomes, M4; `m4-figures.txt`). On the fresh years: `consent_section` was 30 of 30 at the rehearsal and 97 of 100 on the final sample, 2 wrong and 1 that cannot be told (`m7-figures.txt`, `m9-figures.txt`). Both wrong rows are kinds the rule does not reach: a consent item voted by itself after the consent vote, the item a stub that no unit took (row 49), and a consent item the minutes list as withdrawn only in a note after the adjournment (row 113) (`m9-figures.txt` section 3).

The mend the rehearsal asked for (`token_after_vote`, M8). A link a number made is not proposed for a vote taken before the second document whose number named the unit's item. It was fitted to the two wrong links of the rehearsal (rows 120 and 144), changes three votes, all in the two tuning meetings it was fitted on, and none in the old years or in any held meeting, whose proposals files are byte for byte M5's ("The mends the rehearsal asked for (M8)"; the plan's Outcomes, M8). So the final sample says nothing of it either.

The old years by all the mended rules, a record and not a measurement: votes proposed a link 986 to 1,026 of 1,470, unlinked 473 to 433, links 5,599 to 5,751 ("The old years by the mended rules (M4)", from `m4-figures.txt`); M8 changed no vote of them ("The rematch after it").

### The bar, per method

The bar: of proposed links at least 97% right overall and at least 95% right for each automated method, a method needing 20 read rows to show 95% (the plan, "The operator's standing rules, restated"; gate 2's entry). Right of read, with the threshold `ceil(0.95 n)` in brackets:

| method | the rehearsal (M7), as proposed | the final sample (M9), by the operator's column | 20 rows on the final sample | by the ruling of gate 3 |
|---|---|---|---|---|
| `consent_section` | 30 of 30 (29) | 97 of 100 (95) | yes | on |
| `case_number` | 19 of 20 (19) | 40 of 40 (38) | yes | on |
| `text` | 20 of 20 (19) | 59 of 60 (57) | yes | on |
| `amount` | 20 of 20 (19) | 37 of 40 (38) | yes | off: below its threshold |
| `cited_number` | 10 of 11 | 14 of 14 | no | off |
| `text+order` | 1 of 1 | 7 of 11 | no | off |
| `text+series` | 5 of 5 | 10 of 10 | no | off |

Sources: the rehearsal column is `m7-figures.txt` ("Right of read, as proposed" of M7); its verdicts stand as proposed by the operator's word at gate 2. The final sample's column is `m9-figures.txt` section 2; the directing session filled the `operator` column of `final-sample.tsv` from `proposed` on all 357 rows, and gate 3's entry restates the four methods with 20 rows over that column. The three small methods stay off by the operator's word at gate 2 ("4 yes", to the question whether they stay off whatever they score) and again at gate 3.

Overall. The three methods switched on: 196 of 200 as drawn, 98.0%, against 194; 97.16% weighted, against 97.0% (gate 3's entry). With `amount` counted the four methods were 233 of 240 as drawn, at the threshold of 233, and 96.96% weighted, below 97.0%, "which is why it stays off" (gate 3's entry; `m9-figures.txt` section 3). Every method together: 264 of 275 as drawn against 267, and 96.89% weighted (`m9-figures.txt` section 3). The weights are links, so `consent_section`, with 3,258 of the links, carries most of any weighted figure: 87% of the weight over the four methods (the plan's Decision Log, the M9 session's entry on the weights).

The rehearsal as a whole, as proposed: 105 of 107 links right (98.1%, the line is 104) (`m7-figures.txt`).

### Which methods may be switched on in step 4

By the operator's entry at gate 3 and no other source: `consent_section`, `case_number` and `text` may be switched on. `amount`, `cited_number`, `text+order` and `text+series` stay off: a method not switched on proposes no link, and its votes go to the rulings queue with its suggestion beside them. A vote the matcher proposes `no_item` is not marked so without a ruling: of the 22 such votes sampled, 8 should have had a link (seven failed votes on appointing a nominee, by the ruling, and one substitute motion to amend), "which is why no such proposal is applied without a ruling" (gate 3's entry). All eight are the role the reader of passages gave (`procedural`), not the matcher's choice of an item (`m9-figures.txt` section 4).

Nothing is switched on by this plan. `propose_links` still proposes by every method and writes no stored link; the switch, the queue and the suggestions are step 4's to build.

### The rulings queue: its size and its make-up

The votes left unlinked are the make-up of the hand-rulings queue. The figure is not pass or fail and decided nothing (the operator's standing rule; gate 3's entry).

Its size, in the held meetings of 2013, 2018 and 2021, where it was counted: of 929 paired votes, 597 are proposed a link, 310 are left unlinked and 22 are proposed `no_item` (`held_out` and `reserve`: 463 and 466 votes, 289 and 308 proposed a link, 169 and 141 left unlinked: the plan's "Observed" of M8; 22: the draw of M9). The 597 votes linked are, by method, `consent_section` 73, `text` 253, `amount` 158, `case_number` 78, `cited_number` 14, `text+order` 11 and `text+series` 10 ("The rematch, per year and class", the row "held (both), 2013+2018+2021"). By the ruling the queue takes the 310, the 22, and the votes of the four methods that stay off (158, 14, 11 and 10). Added up here from those figures, and printed by no session as one figure: 525 of the 929 votes go to the queue, and 404 (73, 78 and 253) are linked by a method switched on. The 73 consent votes carry 3,258 links.

By the reason the matcher gave, the same meetings: `no_candidate` 280, `two_or_more` 28, `role_unknown` 1, `no_unit` 1, and the 22 `procedural` ("The rematch, per year and class").

Its make-up, by the final sample (`m9-figures.txt` sections 4 and 5):

- Of 60 sampled votes left unlinked, 46 acted on no listed item, 13 should have had a link and 1 cannot be told. By year: 2013 2 of 20, 2018 2 of 20 and the one that cannot be told, 2021 9 of 20. In 2021 only 20 votes were left unlinked in the held meetings and all were drawn; in 2013 there are 163 and in 2018 127.
- The 13 by kind: the true item under the floor of 0.5, 7 (6 of them 2021); a series of like items, none clear of the others, 4; the true item highest by words with its lead under 0.15, 1; the item a stub, 1.
- Of 22 votes proposed `no_item`, 14 were read none and 8 should have had a link.
- The suggestions of the methods that stay off were right, on the sample, 37 of 40 (`amount`), 14 of 14 (`cited_number`), 7 of 11 (`text+order`) and 10 of 10 (`text+series`).

The size of the queue on production was not measured: nothing here was run on production, and no year but 2013, 2018 and 2021 is in these figures.

### The reader's health, per year

From `passages`, every class together ("The reader's health, per year", from `m5-figures.txt`). The reader (`read_passages`) was not edited by this plan.

| | 2009 | 2013 | 2014 | 2018 | 2021 | all five | the plan's line |
|---|---|---|---|---|---|---|---|
| stored minutes votes | 764 | 595 | 754 | 544 | 416 | 3,073 | |
| paired with a passage | 762 | 593 | 754 | 543 | 416 | 3,068 | |
| paired, of the votes of minutes read | 99.7% | 99.7% | 100.0% | 99.8% | 100.0% | 99.8% | at least 97 |
| with a declaration, of the paired | 99.2% | 99.8% | 100.0% | 100.0% | 100.0% | 99.8% | at least 98 |
| role `unknown`, of the paired | 1.3% | 0.2% | 0.0% | 0.4% | 0.0% | 0.4% | at most 3 |
| declared result differs from the stored | 23 | 23 | 3 | 4 | 6 | 59 | |

All five years are inside the pilot's ranges and no meeting shares its minutes with another (the plan's Outcomes, M5). These are counts of what the reader gave, not of whether it was right. Where the samples show it wrong: two documents in one unit (the rehearsal's rows 120 and 144), a unit that begins too early and takes in matters only read or listed (the rehearsal's row 103, the final sample's row 194), and the role `procedural` given to a failed vote on appointing a nominee (seven rows) and to a substitute motion to amend (row 276) (`m7-figures.txt`; `m9-figures.txt` sections 3 and 4). Each is `D277`. The 59 stored results that differ from the declaration are `D270`'s.

### What was not measured, and what the measurement does not show

- The two readers of a row, A and B, agreed on all 357 rows, and no third reading tested any (gate 3's entry; `m9-figures.txt` section 1). The agreement is of two readings under one conventions file by sessions of one kind, and a slip both make alike would not show ("What the sample does not show").
- The readers took about 9 seconds a row reading: 6,465 seconds of session time for 714 row readings, 9.1 a row reading (`m9-figures.txt` section 7). Whether each reader searched the minutes for every row is counted per reader, from its log, not per row.
- The verdicts are the M9 session's proposals, which the operator let stand: the `operator` column was filled from `proposed` on all 357 rows (gate 3's entry).
- The figure on the votes left unlinked (13 of 60 should have linked, one cannot be told) is the queue's make-up and is not a pass (gate 3's entry).
- 2009 and 2014 were not measured, and no year but 2013, 2018 and 2021 was measured blind by these rules.
- `cited_number`, `text+order` and `text+series` have 14, 11 and 10 rows, all there are in the held meetings; none can show 95% ("Right of read, as proposed, beside each threshold").
- `thin_text`, `series_differs` and `token_after_vote` refused no vote of the held meetings, so the final sample holds no row any of them made (above).
- Of the 3,258 consent links of the held meetings 100 were read, at most 3 of one consent vote ("The rules, and the draw").
- The conventions file changed between the rehearsal and the final sample: four rules for an answer were added, two by the operator's ruling at gate 2 and two that are the directing session's calls (the plan's Decision Log, "`conventions.txt` changed once more").
- Rows 215 and 263 are two votes of one unit and stand as two of `amount`'s forty rows ("What the sample does not show").
- Nothing was run on production, and no command of this plan writes a stored link.

### What is owed before any rematch on production

Each is a row of `docs/DEBT.md`, or a dated line on one, written by M10:

- `D276`, rewritten: what step 4 must build from the ruling (the three methods on, the four off with their suggestions, no `no_item` on a proposal alone) and the matcher's kinds of miss the final sample showed and nothing mends: `thin_text` not refusing a stub item in a long unit (row 261); the consent vote handed a stub item whose resolution had its own roll call (row 49) and an item withdrawn only in a note after the adjournment (row 113); `amount` taking a sum that also stands in another item (rows 215 and 263) or in a unit that begins too early (row 194); `text+order` giving four like budgets one item (clip 687).
- `D287`, new: a guard against an agenda file that is the meeting's minutes (clip 1434), before `--insert-empty` is used on production.
- `D288`, new: the readers of `agenda_items` that a production run of `--insert-empty` must trace; this plan traced none.
- `D289`, new: the years now spent and the years left unread, for whoever measures next.
- `D277`, a dated line: the reader of passages' unmended kinds, now with the role `procedural` given to a failed appointment vote and to a substitute motion to amend, and the unit that begins too early.
- `D278`, a dated line: the item side's gaps, with the finding of 2009 and 2014 and the stub and no-text items of the two samples.
- `D270`, still due: the stored results that differ from the declaration.
- `D263` (the twins), `D272` (text given on the number alone), `D273` and `D275` stand as they were, each with a dated line.

The decisions that record the outcome are `0175` (the matcher's rules and the ruling) and `0176` (how a measurement of this effort is read).
