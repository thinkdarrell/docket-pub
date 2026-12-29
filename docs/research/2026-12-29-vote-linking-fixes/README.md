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
