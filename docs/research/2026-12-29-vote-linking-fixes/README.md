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
