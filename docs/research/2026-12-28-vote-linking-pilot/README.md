# The vote-linking pilot, part one: research record

Evidence gathered by plan `birmingham-vote-linking-pilot` (`plans/completed/birmingham-vote-linking-pilot.md`, under `plans/active/` until its close on 2027-01-01). Not current behaviour: a dated record of what commands printed. Each milestone of the plan adds a section.

## What the pilot is

docket.pub files each Birmingham City Council vote under the agenda item it was on, and a reading of production on 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/`) found 3,983 of 10,520 votes with no item and about half of a sample of the links wrong. The agreed outline mends that in six steps. The pilot takes three years, 2022, 2016 and 2010, through steps 2 to 4 (the agenda items' full text, each vote's own passage, the rematch) before any of them is built for sixteen years. Part one, this plan, reads both sides in full on a local copy and writes nothing to production.

## Where things are

- The copy: the database `docket_pilot_votes` on the operator's machine (the Legion, WSL), loaded on 2026-12-28 from a read-only export of production made at 2026-12-28T11:06:22Z: 268 meetings, 9,754 agenda items, 1,551 votes, 12,322 member rows, 6,914 links. Its address is printed by `venv/bin/python scripts/pilot_snapshot.py url --run /home/thinkdarrell/docket-pub-runs/vote-pilot` and by nothing else.
- The run directory, `$RUN` below: `/home/thinkdarrell/docket-pub-runs/vote-pilot`, outside the repository. `snapshot/` holds the export, `agendas/` the agenda PDF and its text for 156 council meetings (`<clip>.pdf`, `<clip>.txt`), `minutes/` the minutes text of 126 meetings, `out/` every command's output and the larger files, `m2-scripts/` the script files M2 ran.
- Each meeting's class (`held_out`, `reserve`, `tuning`): `scripts/pilot_snapshot.py meetings --run $RUN`, saved as `$RUN/out/meetings.txt`. No session reads the rows of a `held_out` or `reserve` meeting.
- In this directory: `counts-p1-p5.sql` and `.txt` (production, read-only, before M1); for M2, `hide-on-the-copy.txt`, `agenda-dry-run-<year>.txt`, `agenda-apply-<year>.txt` and `agenda-apply-<year>-second.txt`, `m2-figures.txt`, `unmatched-reading.md`, and `m2-scripts/` (copies of the script files, each of which begins with the plan's guard lines through `guard.sh`).
- For M3: `agenda-dry-run-2016-with-the-mend.txt`, `agenda-apply-2016.txt` and `agenda-apply-2016-second.txt`, `m3-figures.txt` (everything the M3 scripts printed, and the removal check's lines), and `m3-scripts/`. Under `$RUN/out/`: the dump `copy-before-m3.dump`, the plan file `agenda-plan-2016-with-the-mend.jsonl` and the applied file `agenda-applied-2016.jsonl`, the compared plan files `m3-compare/`, and the item files `items-tuning.jsonl` and `items-held.jsonl`. The held file and the plan files hold held meetings' rows and are not opened.
- For M5: `m5-figures.txt` (everything the M5 scripts printed, and the removal check's lines) and `m5-scripts/`. Under `$RUN/out/`: `passages-tuning.jsonl` (741 lines) and `passages-held.jsonl` (729 lines, not opened by any session), `passage-sample.tsv` and `passage-sample.md` (the reading sample of 120 votes, for M6, which copies them here once read), `m5-detect.txt` (the whole listing of `detect`, which names votes of held meetings and is counted, not read) and `m5-0<n>-*.txt`, each script's output.
- For M6 and M7: `passage-sample.tsv` (the 120 rows, with the M6 session's proposals and, since commit `c72c491`, the operator's ruling on every row), `passage-sample.md` (the sheet), `passage-sample-own-readings.tsv`, `m6-scripts/`, `operator-rulings-2026-12-28.md` (the operator's own document, the only source of the operator's words quoted below), and `m7-scripts/` with `m7-figures.txt` (the counts the three closing sections add; no database).
- For part two (plan `birmingham-vote-linking-pilot-rematch`): everything under `part-two/`, a figures file and a scripts directory for each milestone (`m1-figures.txt` to `m8-figures.txt`; M4 has scripts only), the three samples as blind pair, keyed file and sheet (`reserve-sample*`, `tuning-sample*`, `final-sample*`), and under `$RUN/out2/` the mended reader's passages files and the three `proposed-links-<class>.jsonl`. The sections from "The reader's second sample (part two, M4)" down are part two's; the close is "What the pilot found, part two (M9)" and "What steps 2, 3 and 4 inherit".

## The item side

Run by the M2 session on 2026-12-28 between 11:25 and 11:31 UTC, against the copy only, from the script files of `m2-scripts/`. A dump of the copy as loaded is `$RUN/out/copy-before-m2.dump` (`pg_dump -Fc`, sha256 `9ef01dd9...857d86`), and one after the hide and before the agenda text, `$RUN/out/copy-after-hide.dump` (sha256 `3f6deebe...bcf3ef`).

The rulings files the hide used (`docs/runbooks/birmingham-heading-links-kept.md`, `docs/runbooks/birmingham-votes-no-item.md`) are proposals the operator has not approved. Every figure below is the copy's, for three years; none is production's.

### Step 1's hide on the copy

Source: `hide-on-the-copy.txt`.

    check --by-year            before the hide          after the hide
    all     votes=1551         linked=916 (59.1%)       linked=639 (41.2%)   no item=2    source missing=38   waiting=872
    2010    votes=405          linked=177 (43.7%)       linked=74  (18.3%)   no item=0    source missing=0    waiting=331
    2016    votes=706          linked=454 (64.3%)       linked=340 (48.2%)   no item=2    source missing=23   waiting=341
    2022    votes=440          linked=285 (64.8%)       linked=225 (51.1%)   no item=0    source missing=15   waiting=200
    an active link to a heading    536 (check: FAILED, exit 4)    0 (check: ok, exit 0)

The percentages by year are computed here from the two counts; the check prints the city's alone. Before the hide `waiting` was 597 (228, 229, 140).

The listing: `links to a heading=536 (one-to-one=279, consent=257, video=0, other=0) votes=416 headings=27 meetings=122 to hide=533 to keep=3`. Fourteen of the 17 `keep` rulings name a link the copy does not hold (`ruling for a link not listed`), as expected of rulings written for every year. `apply --yes`: `hidden=533 kept as manual=3`; by year the hidden links are 180 (2010), 205 (2016) and 148 (2022), and the three kept are of 2010. A second run printed `nothing to do`. `no-item`: of 23 rulings, 21 printed `no such vote` and two `would mark procedural`; `marked=2` (votes 5608 and 5697, both of 2016); a second run printed `already marked procedural` twice and `nothing to do`. The save files are `$RUN/out/heading-links-saved.json` and `$RUN/out/no-item-saved.json`.

The listing's forecast for the daily matcher, which does not run on the copy: `after the hide, the daily matching would file: none=226, resolution_number=0, item_number=0, structured_fact=11, text_similarity=39, consent block=0, has another active link=3`.

The check run again after the agenda text was written printed the same lines (`m2-figures.txt`): the apply changes no link.

### The agenda text, year by year

Sources: `agenda-dry-run-<year>.txt` (the dry run, before any write), `agenda-apply-<year>.txt`, and `m2-figures.txt` for the counts taken from the plan files `$RUN/out/agenda-plan-<year>.jsonl` and from the copy.

                                                  2022        2016            2010
    council meetings in the window                53          53              52
      with an agenda link                         51          53              52
      agenda fetched                              51          53              52
    planned                                       48          49              50
      share of those with an agenda link          94.1%       92.5%           96.2%
    skipped                                       5           4               2
      no agenda                                   2           0               0
      no stored items                             1           3               1
      no marker found in the text                 2           1               1
      number twice in PDF / share above 25%       0           0               0
    rows by outcome
      not_an_item (headings)                      586         658             661
      matched_text                                2227        3085            199
      matched_number_only                         133         42              1819
      not_in_pdf                                  51          125             26
      text_differs                                3           30              52
      tail_differs                                4           28              7
      addendum_bare, pdf_row                      0           0               0
    unmatched of rows with a marker               58 of 2418  183 of 3310     85 of 2103
      share                                       2.40%       5.53%           4.04%
    dry run's exit                                0           4 (STOP)        0
    rows that would change                        2360        3127            2018
      title lengthened                            1566        1355            1929
      title changed and not longer                548         1500            67
      title the same                              246         272             22
      description gained                          2360        3127            2018
      is_consent changed                          12          5               6
        true to false / false to true             11 / 1      4 / 1           2 / 4
      sponsor / dollars_amount / topic changed    1673/609/669  1825/215/532  1895/1017/1683
    items to insert                               0           0               0
    description bytes to add                      2,241,656   1,882,811       2,369,894
    title bytes to add                            293,528     193,883         560,054
    merge groups / rows a merge would retire      113 / 134   38 / 44         48 / 51
    written to the copy                           yes         no              yes
      meetings applied                            48          -               50
      rows updated                                2360        -               2018
      items inserted                              0           -               0
      left alone by the guard, faulted            0, 0        -               0, 0
    second apply                                  rows updated=0 items inserted=0   -   rows updated=0 items inserted=0

The fetch (the directing session's, `$RUN/out/agenda-fetch-<year>.txt`): 2022 `fetched=51 seeded=0 cached=0 skipped=2`, the two skipped `no agenda`; 2016 and 2010 every meeting fetched. None was refused.

2016 stopped: `STOP: unmatched share 5.53% is above 5%`, exit 4. By the plan's decision nothing was written for 2016, no rule was changed, and its items go on with the text they have. The reading (`unmatched-reading.md`) finds the cause: 42 of the year's 183 unmatched rows are stored titles whose curly quotation marks, dashes and section signs were stored mis-decoded (`â€œ`, `Â§`), and each agrees with its PDF item once decoded; without them the share is 141 of 3,310, 4.26%. 123 stored titles of 2016, in 47 meetings, hold such signs; no title of 2010 or 2022 does.

### What the copy's items hold afterwards

Source: `m2-figures.txt`, "the copy now". A heading is a row `is_heading` takes for one: no leading marker and no description.

                                                  2022        2016        2010        all
    items                                         3011        3973        2770        9754
    rows the heading rule takes for headings      593         663         667         1923
    rows that are not headings                    2418        3310        2103        7831
      with full text (a description)              2360        0           2018        4378
      share of the rows that are not headings     97.6%       0.0%        96.0%       55.9%
      share of all items                          78.4%       0.0%        72.9%       44.9%
    is_consent true                               2233        2518        1555        6306

The heading counts are what they were before the apply (count P3: 593, 663, 667): the apply gives text only to rows with a marker, and inserted nothing. Had 2016 been written, 3,127 of its 3,310 rows that are not headings (94.5%) would hold full text, and 7,505 of 7,831 over the three years (95.8%).

Of the heading rows, the tuning meetings hold 979 (244, 348, 387). Sorted by title, 958 are the clerk's order of business (`ROLL CALL`, `INVOCATION:`, `MINUTES NOT READY: ...`) and 21 are something else (5, 5, 11), listed in `m2-figures.txt`: in 2010 among them `Liquor License`, `Citizens Advisory Item UC`, `UC Request Councillor Austin`, `Resolution Rescinding Resolution #-# Adopted by the Council Sept. #, #` and `#. AFTER PICKING UP FROM THE TABLE` (digits masked by the listing), which read as business with no marker (`D267`); the rest are procedural motions (`EXECUTIVE SESSION VOTE`, `SUSPENSION OF THE RULES`), four rows of another body's meeting, and forms of the order of business the sorting pattern did not know.

### Size

`pg_database_size` of the copy, from the commands' own lines: 40,007,359 bytes as loaded; 40,302,271 before the first apply; 49,002,175 after 2022's (8,699,904 more); 54,720,191 after 2010's (5,718,016 more). The growth of 14,417,920 bytes for two years' 4,378 rows is more than the text: the text added is 4,611,550 bytes of description and 853,582 of title, and the rest is the old row versions the updates left behind (nothing was vacuumed) and the search index.

For production's volume, which stood at 440 MB on a 1 GB volume: the plan asks for the bytes the three years added times sixteen over three. Two years were written, so both readings are given. Text alone, the three years' dry runs: 6,494,361 bytes of description and 1,047,465 of title, 7,541,826 in all, times 16/3 is about 40 MB. Database size as observed, unvacuumed: 14,417,920 bytes for two years, 7.2 MB a year, about 115 MB for sixteen years. Either is far under the 800 MB at which the apply refuses to start.

### The promotion rule

The plan's rule for step 2's design: promoted when in each year at least nine in ten council meetings that have an agenda link are planned and the dry run does not stop; sent back when fewer than half of a year's meetings are planned.

- 2022: 48 of 51 planned (94.1%), no stop. Holds.
- 2010: 50 of 52 planned (96.2%), no stop. Holds.
- 2016: 49 of 53 planned (92.5%), and the dry run stops at 5.53%. The first half holds, the second does not; the year is between the two rules, and the reading says why (the mis-decoded titles).

The session reports this and decides nothing.

### What the existing script lacks for step 2 on all of 2008 to 2023

From the three years' figures and the reading; each is for step 2's plan to settle.

1. Meetings with no stored items are skipped (named by the plan). Five council meetings of the three years; three of them hold votes (38 votes, the check's `source missing`).
2. Council meetings only (named by the plan). One archived meeting of type `other` in 2010 has an agenda link and no item.
3. Mis-decoded stored titles are compared as they stand. In 2016 this alone carries the year over the stop. The comparison needs the stored text decoded first, or the signs left out of it, and the stored titles themselves (123 in 2016, headings included) want mending whether or not they match.
4. An agenda item no stored row names is never added. `items to insert=0` in all three years, because a missing item is looked for only in a meeting that has a PDF row and no row with a marker, and every meeting here is the other kind. By count (`m2-figures.txt`, last block): 39 PDF items in 11 meetings of 2022, 3 in 3 of 2016 and 23 in 9 of 2010 have no stored row.
5. In 2010 the text is given on the number alone. 1,819 of the year's 2,018 matched rows are `matched_number_only`: the clerk typed a bare marker on the video, and nothing compares words. Where the meeting was held from another agenda than the PDF served (clip 457 of 2010-04-20 was, by its floor items 49 to 52 and its corrections), a bare `ITEM 36.` takes whatever the PDF prints as item 36. The per-meeting test (more than a quarter unmatched) does not see this, since bare markers always match.
6. A marker followed by a clerk's note and no item text is `text_differs` and gets no text (25 of the 50 unmatched tuning rows of 2010: `CONSENT ITEM 36. ALONG WITH 37`, `CONSENT(ph) ITEM 13. WITHDRAWN`), though the bare marker beside it gets it.
7. Addendum and floor items stay cut (85 of the 170 unmatched tuning rows): the printed agenda does not hold them. Their text would have to come from an addendum document or from the minutes.
8. One item on several rows. The merge groups (113, 38 and 48) are rows the clerk marked more than once for one item; after the apply each row of a group holds the same full text. Whatever matches votes to items next must treat them as one item or merge them first (`scripts/merge_duplicate_items.py`).
9. Another body's items on the council's clip (the Emergency Management Communication District board, `Item 1 - ` to `Item 5 - `) are read as the council's items of those numbers; they come out `text_differs`, which is the right result for the wrong reason.
10. The apply's `--applied` file holds ids only. The old values of every changed row are in the dry run's `--out` file, so that file must be kept as the undo.

What it does well, on the same figures: every agenda asked for was served (156 of 156), and every one the dry run compared was parsed but four one-page budget-hearing agendas that hold no item; in 2022 and 2016 nine in ten matched rows were matched on their words; and a second apply changed nothing.

## The item side again: 2016 with the mend of mis-decoded titles (M3)

Run by the M3 session on 2026-12-28 between 11:40 and 11:50 UTC, against the copy only, from the script files of `m3-scripts/` (each begins with the guard lines; the reading ones run in a session that may not write). Everything they printed is `m3-figures.txt`. The directing session extended M3 after M2 (the plan's Decision Log): the comparison of a stored title with the agenda's text first reads mis-decoded signs (`mend_misdecoded` in `src/docket/analysis/agenda_match.py`), and 2016 is run again.

What the copy's titles held before, counted over every title and description with no row read (`m3-scripts/01-signs.py`): only titles of 2016 hold signs, `â€“` 57, `â€œ` 32, `â€` and U+009D 29, `Â§` 27, `â€™` 18, `Â¼` 4, `Ã©` 4, `Â` and a no-break space 1, `Â®` 1, and two titles cut inside a sign (`â€`, `Â`).

2022 and 2010 are compared exactly as before. On the copy as it stands, the dry run of each year was run twice, read-only, once with the code of `c72ad8e` (before the mend) and once with the mend, each with `--out`; the two plan files and the two listings of each year are the same bytes (`cmp`; sha256 of the plan files `ad995c89...` for 2022 and `12c675db...` for 2010, of the listings `2ee263b6...` and `327d69f4...`). Beside M2's dry run of the same years, which ran before M2's apply: `unmatched=58 of 2418 rows with a marker (2.40%)` and `unmatched=85 of 2103 rows with a marker (4.04%)`, as then; `not_in_pdf`, `text_differs` and `tail_differs` 51, 3, 4 and 26, 52, 7, as then; the rows M2 matched by number alone or by text (133 and 2,227; 1,819 and 199) are all `matched_text` now (2,360; 2,018), because they hold the agenda's text; `rows that would change=0`.

2016, `agenda-dry-run-2016-with-the-mend.txt` beside M2's `agenda-dry-run-2016.txt`:

                                          M2 (no mend)        M3 (with the mend)
    planned / skipped                     49 / 4              49 / 4
    matched_text                          3,085               3,127
    matched_number_only                   42                  42
    not_in_pdf                            125                 125
    text_differs                          30                  15
    tail_differs                          28                  1
    unmatched of rows with a marker       183 of 3,310        141 of 3,310
    unmatched share                       5.53%, STOP         4.26%
    rows that would change                3,127               3,169
    description bytes to add              1,882,811           1,903,607
    merge groups / rows a merge retires   38 / 44             40 / 46
    exit                                  4                   0

The 42 rows that left the unmatched are the 42 M2 counted as agreeing once decoded (27 `tail_differs`, 15 `text_differs`); the share is the 4.26% M2 computed. The stop rule is as it was (above 5%).

The apply (`agenda-apply-2016.txt`): `meetings applied=49 faulted=0 rows updated=3169 items inserted=0 rows left alone by the guard=0`, `database size before=55310015 after=63002303 bytes`, exit 0. The same line a second time (`agenda-apply-2016-second.txt`): `meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0`, exit 0, and no applied file made. A dump of the copy before this write is `$RUN/out/copy-before-m3.dump` (`pg_dump -Fc`, sha256 `6bf0176630b58b1ab64599198806f23917481e247a9e1e338115ca252a26f78a`); the old values of every changed row are in `$RUN/out/agenda-plan-2016-with-the-mend.jsonl` (every meeting's rows: not to be opened by eye).

What the copy's items hold now (`m3-scripts/05-figures.py`, counts over all meetings):

                                                  2022        2016        2010        all
    items                                         3,011       3,973       2,770       9,754
    headings                                      593         663         667         1,923
    not headings                                  2,418       3,310       2,103       7,831
    with full text                                2,360       3,169       2,018       7,547
    share with full text                          97.6%       95.7%       96.0%       96.4%

After M2 the same shares were 97.6%, 0% and 96.0%. Of 2016's titles, 80 still hold a sign: 45 headings and 35 rows that are not headings and were not matched (addenda and floor items the agenda does not print); no row that holds full text does, and no description does. The mend changes no stored value; the titles that were matched hold the agenda's text after their marker.

`check --city birmingham --by-year` after the apply: unchanged, `linked=639 (41.2%)`, the three faults `=0`, `check: ok`, exit 0.

The promotion rule of the plan for 2016, with the mend: 49 of 53 council meetings with an agenda link planned (92.5%) and no stop, so the year now meets it as 2022 and 2010 do. Without the mend it stops. Production holds 449 such titles in 2014 to 2018 (counted read-only by the directing session), so step 2 needs the mend for those five years.

## The item file (M3)

`scripts/vote_pilot.py items`, over `src/docket/services/vote_pilot.py`, writes the copy's agenda items that are not headings, one JSON object a line, to `$RUN/out/items-tuning.jsonl` (the meetings whose class is `tuning`) and `$RUN/out/items-held.jsonl` (`held_out` and `reserve`). Each object holds `item_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `printed_number`, `marker`, `is_consent`, `section`, `title`, `description` and `position`. The section is what `item_sections` in `src/docket/analysis/agenda_parser.py` gives the item's printed number in the meeting's cached agenda text: the last of the clerk's section headings that stands, alone on its line, before the item's marker. Nothing is written to `agenda_items.section`. No session opens the held file; everything said of it below is a count.

Run on the copy by the M3 session on 2026-12-28 at 11:54 UTC, read-only (`m3-scripts/06-items.sh`; its whole output is the last block of `m3-figures.txt`):

    venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/agendas" --out-dir "$RUN/out"

    2010: items=2103 headings left out=667 with full text=2018 (96.0%) with a section=2076 (98.7%) consent=1458
    2010: section COMMUNICATIONS FROM THE CITY CLERK=2
    2010: section CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE=491
    2010: section INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS=1583
    2010: no section=27
    2010: meetings with no agenda text=0
    2016: items=3310 headings left out=663 with full text=3169 (95.7%) with a section=3183 (96.2%) consent=2419
    2016: section COMMUNICATIONS FROM THE CITY CLERK=5
    2016: section CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE=475
    2016: section INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS=2703
    2016: no section=127
    2016: meetings with no agenda text=0
    2022: items=2418 headings left out=593 with full text=2360 (97.6%) with a section=2366 (97.8%) consent=2141
    2022: section COMMUNICATIONS FROM THE CITY CLERK=25
    2022: section CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE=572
    2022: section INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS=1769
    2022: no section=52
    2022: meetings with no agenda text=0
    wrote: $RUN/out/items-tuning.jsonl items=3641
    wrote: $RUN/out/items-held.jsonl items=4190

Exit 0. The tuning file holds 3,641 lines, every one `"class": "tuning"`; the held file 4,190 (2,025 `held_out`, 2,165 `reserve`); together the 7,831 items that are not headings. The plan's check, `jq -r 'select(.marker == null and (.description // "" | test("\\S") | not)) | .item_id' "$RUN/out/items-tuning.jsonl" | wc -l`, printed 0, and 0 for the held file. A second run wrote the same bytes (`sha256sum -c`; the tuning file's sha256 begins `fa43f3c0`, the held file's `e172e287`).

Three section headings are seen in the three years and no other: final passage, introduction and first reading, and the clerk's communications. No item stands under `CONSIDERATION OF CONSENT AGENDA`, which the agendas print in the order of business before the first item, nor under `ADDENDUM`. A consent item is known by its marker and its `is_consent`, not by its section: two items in three are consent items (1,458 of 2,103, 2,419 of 3,310, 2,141 of 2,418), and in the tuning file 2,225 of the 2,723 consent items stand under the introduction heading and 470 under final passage.

What the tuning file shows, by count (`jq` over `items-tuning.jsonl` alone):

- It holds 74 meetings: 29 of 2010 (1,232 items), 25 of 2016 (1,609) and 20 of 2022 (800).
- Every item with full text has a section. The 86 items with no section (12, 57 and 17 by year) have no full text either: 70 carry an addendum marker (5, 52, 13) and are items the council added on the floor, which the agenda does not print; the other 16 carry a number the agenda does not print.
- 47 items of the tuning file have a section and no full text (38, 7, 2): rows whose number the agenda prints and whose stored words did not match it (`text_differs`, `tail_differs`). Their section is the section of the agenda's item of that number, by number alone, and may not be the row's own.
- One item can stand on several rows: 39 printed numbers of 2010 stand on 82 rows, 24 of 2016 on 51, 25 of 2022 on 54. Each row is a line of the file with the same `printed_number` and its own `position`.
- The median description is 381 characters (2010), 339 (2016) and 491 (2022); the longest are 58,811, 40,252 and 52,582 (lists of lots and vehicles inside one item).
- `is_consent` and the marker's word agree but for 14 rows (4 consent rows of 2010, 4 of 2016 and 1 of 2022 whose marker does not say CONSENT; 1 row of 2016 and 4 of 2022 whose marker says CONSENT and whose flag is false).

In 2010 nine in ten rows were given their text by number alone (M2), so an item's text and section there are what the served agenda prints under the number the clerk typed on the video, and no word of the row was compared.

## The passage reader (M4)

`read_passages` in `src/docket/analysis/vote_passage.py` reads, for each vote a minutes text prints, the vote's own stretch of the minutes, the passage of its document, its number, its caption, its motion, the presiding officer's declaration, the declared result, its role and the vote that opened its document. `scripts/vote_pilot.py read --cache DIR [--clip N ...]` prints its totals over cached minutes texts and no vote's reading; it needs no database. `m4-figures.txt` is the output of `m4-scripts/01-read.sh` (2026-12-28): the 18 clips the plan's author measured, the three fixtures, and the cached minutes of each year's tuning and held meetings. M5 pairs these readings with the stored votes and writes "The vote side".

Over the 18 clips the committed reader prints the author's figures to the vote: 264 votes, a declaration and a declared result for all, 3 results that differ from the count, 191 that open a document, 159 with a number, 259 with a motion, 72 that take an earlier vote's unit and 1 with none, and the roles 176 `adoption`, 60 `unanimous_consent`, 18 `consent_block`, 6 `amend`, 3 `defer`, 1 `procedural`, none `unknown`.

Over the minutes of the 62 tuning meetings of the three years (20 of 2010, 24 of 2016, 18 of 2022), by count alone: 779 votes; a declaration for 778 (99.9%) and a declared result for 776; 18 declared results that differ from the count, 12 of them in 2010; 560 votes open a document and 472 have a number (94.8% of the 498 that open one and are not the consent agenda's vote); a motion for 760 (97.6%); roles 509 `adoption`, 176 `unanimous_consent`, 62 `consent_block`, 9 `amend`, 8 `defer`, 6 `procedural`, 9 `unknown` (1.2%); 560 documents are some vote's unit and 195 of them (34.8%) are named by more than one vote; 2 unanimous-consent motions were declared failed though their count passes; 3 passages hold a tally the parser did not read; the median passage is 1,186 characters, 207 are under 600 and 121 are 5,000 or over. The 64 held meetings give 771 votes and were counted the same way and not read. The two classes together are 1,550 votes, where the copy stores 1,551.

What the reader was developed on: the minutes of clips 478, 985 and 1602 and constructed text, and no other minutes text was opened. The plan's Surprises hold the one expected reading that was corrected (a declaration printed with no full stop, clip 1602) and what the reader leaves rough.


## The vote side (M5)

`scripts/vote_pilot.py passages` pairs every stored minutes vote of the copy with the vote its meeting's cached minutes print, and writes each paired vote's reading (`read_passages`, M4) to `$RUN/out/passages-tuning.jsonl` (741 lines) and `$RUN/out/passages-held.jsonl` (729 lines, `held_out` and `reserve`; counted, never opened). It reads the copy in one read-only transaction and was run in a session that may not write; the copy's rows hash the same before and after. `m5-figures.txt` is the output of the four scripts in `m5-scripts/` (2026-12-28), and every figure below is a line of it. The lists in it name tuning meetings only; of the held meetings it holds counts.

How a stored vote is paired. `by its text`: the vote the tally rule reads in the minutes holds the stored `raw_text` (`_find_vote` of the number recovery). `by the first reading`: the stored text is a vote's of the reading before the tally rule (`votes_as_first_read`), and the vote is the tally rule's at the same `Ayes:` label; these are the rows the votes re-read has not yet rewritten. `not found`: neither. Two stored votes on one printed vote would be `paired twice`; the copy has none.

### What the command printed

    2010: meetings=33 minutes read=31 no minutes link=0 minutes not fetched=0 shares its minutes=2
    2010: minutes votes=405 paired=367 (by its text=365, by the first reading=2) not found=2 paired twice=0 not read=36 | printed and not stored=2 | video votes=0
    2010: not read: no minutes link=0 minutes not fetched=0 shares its minutes=36
    2010: declared=367 declared result=367 same as stored=353 differs=14
    2010: opens a document=260 takes an earlier vote's unit=106 no unit=1 two or more introductions=9
    2010: a unit that is a stored vote=366 unanimous consent declared failed though its count passes=1 a tally inside the passage that was not read=0
    2010: with a number=211 stored number the same=117 differs=1 stored and not read=20 read and not stored=93 neither=136 | first and last heading differ=2
    2010: motion=353 caption=229
    2010: roles: adoption=224 amend=11 consent_block=31 defer=11 procedural=1 reconsider=0 substitute=0 unanimous_consent=84 unknown=5
    2010: passage chars under 600=99 600 to 1499=127 1500 to 4999=87 5000 and over=54 median=890
    2010: bytes: stored raw_text=664007 passages=790375 (consent passages cut to 6000)
    2010: shares: paired 99.5% of the votes of minutes read, declared 100.0% of the paired, unknown 1.4% of the paired
    2016: meetings=49 minutes read=47 no minutes link=0 minutes not fetched=0 shares its minutes=2
    2016: minutes votes=706 paired=663 (by its text=654, by the first reading=9) not found=1 paired twice=0 not read=42 | printed and not stored=0 | video votes=0
    2016: not read: no minutes link=0 minutes not fetched=0 shares its minutes=42
    2016: declared=662 declared result=657 same as stored=643 differs=14
    2016: opens a document=496 takes an earlier vote's unit=160 no unit=7 two or more introductions=7
    2016: a unit that is a stored vote=656 unanimous consent declared failed though its count passes=3 a tally inside the passage that was not read=1
    2016: with a number=419 stored number the same=237 differs=0 stored and not read=37 read and not stored=182 neither=207 | first and last heading differ=0
    2016: motion=641 caption=449
    2016: roles: adoption=461 amend=7 consent_block=47 defer=5 procedural=7 reconsider=0 substitute=0 unanimous_consent=127 unknown=9
    2016: passage chars under 600=168 600 to 1499=222 1500 to 4999=164 5000 and over=109 median=1072
    2016: bytes: stored raw_text=1199248 passages=1781576 (consent passages cut to 6000)
    2016: shares: paired 99.8% of the votes of minutes read, declared 99.8% of the paired, unknown 1.4% of the paired
    2022: meetings=44 minutes read=44 no minutes link=0 minutes not fetched=0 shares its minutes=0
    2022: minutes votes=440 paired=440 (by its text=440, by the first reading=0) not found=0 paired twice=0 not read=0 | printed and not stored=0 | video votes=0
    2022: not read: no minutes link=0 minutes not fetched=0 shares its minutes=0
    2022: declared=440 declared result=440 same as stored=436 differs=4
    2022: opens a document=336 takes an earlier vote's unit=101 no unit=4 two or more introductions=2
    2022: a unit that is a stored vote=436 unanimous consent declared failed though its count passes=0 a tally inside the passage that was not read=0
    2022: with a number=287 stored number the same=115 differs=0 stored and not read=16 read and not stored=172 neither=137 | first and last heading differ=0
    2022: motion=439 caption=292
    2022: roles: adoption=293 amend=0 consent_block=44 defer=0 procedural=4 reconsider=0 substitute=0 unanimous_consent=99 unknown=0
    2022: passage chars under 600=104 600 to 1499=108 1500 to 4999=138 5000 and over=90 median=1651
    2022: bytes: stored raw_text=800820 passages=1357355 (consent passages cut to 6000)
    2022: shares: paired 100.0% of the votes of minutes read, declared 100.0% of the paired, unknown 0.0% of the paired
    all: meetings=126 minutes read=122 no minutes link=0 minutes not fetched=0 shares its minutes=4
    all: minutes votes=1551 paired=1470 (by its text=1459, by the first reading=11) not found=3 paired twice=0 not read=78 | printed and not stored=2 | video votes=0
    all: not read: no minutes link=0 minutes not fetched=0 shares its minutes=78
    all: declared=1469 declared result=1464 same as stored=1432 differs=32
    all: opens a document=1092 takes an earlier vote's unit=367 no unit=12 two or more introductions=18
    all: a unit that is a stored vote=1458 unanimous consent declared failed though its count passes=4 a tally inside the passage that was not read=1
    all: with a number=917 stored number the same=469 differs=1 stored and not read=73 read and not stored=447 neither=480 | first and last heading differ=2
    all: motion=1433 caption=970
    all: roles: adoption=978 amend=18 consent_block=122 defer=16 procedural=12 reconsider=0 substitute=0 unanimous_consent=310 unknown=14
    all: passage chars under 600=371 600 to 1499=457 1500 to 4999=389 5000 and over=253 median=1202
    all: bytes: stored raw_text=2664075 passages=3929306 (consent passages cut to 6000)
    all: shares: paired 99.8% of the votes of minutes read, declared 99.9% of the paired, unknown 1.0% of the paired

In each year `paired + not found + paired twice + not read` is `minutes votes`: 367 + 2 + 0 + 36 = 405, 663 + 1 + 0 + 42 = 706, 440 + 0 + 0 + 0 = 440. Every line from `declared` on counts the paired votes.

### The pairing

1,470 of the 1,551 stored minutes votes are paired with a printed vote, 1,459 by their text and 11 by the first reading (2 of 2010, 9 of 2016, none of 2022). Three are not found, all in tuning meetings: votes 9719 and 9721 (2010-02-09, clip 447) and vote 5510 (2016-06-28, clip 985). Clip 985's is the row M4 expected: its minutes print a ninth tally, `Nays Roberson` with no colon, which the first reading stored in a block that ran on and which the tally rule reads no vote from. Two printed votes of 2010 have no stored row (`printed and not stored`); which meetings they stand in was not looked at. No stored vote shares a printed vote with another (`paired twice=0`), so no merged tally is hidden behind a pairing: the eleven rows paired by the first reading are the merged or mis-read rows, each paired with the vote at its own `Ayes:` label.

The 78 votes not read are those of the four meetings that hold another day's minutes (`D263`): clips 453 and 454 of 2010 (18 votes each, tuning) and two held meetings of 2016 (42 votes together). Nobody knows which meeting of a pair the minutes belong to; the four are counted apart, have no line in either file, and so cannot be drawn into a sample. Every other meeting with a minutes vote has a minutes link and a cached text.

### What the reader gives for the paired votes

| | 2010 | 2016 | 2022 | all |
|---|---|---|---|---|
| paired | 367 | 663 | 440 | 1,470 |
| a declaration read | 367 | 662 | 440 | 1,469 (99.9%) |
| a declared result | 367 | 657 | 440 | 1,464 (99.6%) |
| a role other than `unknown` | 362 | 654 | 440 | 1,456 (99.0%) |
| opens a document | 260 | 496 | 336 | 1,092 (74.3%) |
| a number read | 211 | 419 | 287 | 917 |
| a caption | 229 | 449 | 292 | 970 |
| a motion | 353 | 641 | 439 | 1,433 (97.5%) |
| a unit | 366 | 656 | 436 | 1,458 (99.2%) |
| a unit that is a stored vote | 366 | 656 | 436 | 1,458 |

A number is read for 917 of the 970 votes that open a document and are not the consent agenda's (94.5%); the 53 without one are documents whose passage holds no heading line. Every unit the reader gives is a stored vote that was paired, so part two can link a vote and the votes of its unit as one for all 1,458. The twelve with no unit are the twelve procedural votes.

### The declared result against the stored result

The stored `result` is the count's (`D258`). Of 1,464 declared results 1,432 are the stored one and 32 are not: 14 of 2010, 14 of 2016, 4 of 2022; 19 in tuning meetings and 13 in held ones. The nineteen, as the command lists them:

    result differs: vote 9754 2010-01-05 clip 437 stored passed 4-4 declared "the motion to amend the agreement NOT adopted due to a tie vote"
    result differs: vote 9755 2010-01-05 clip 437 stored passed 4-4 declared "the motion NOT adopted due to a tie vote"
    result differs: vote 9683 2010-03-09 clip 451 stored passed 5-1 declared "the motion to give unanimous consent NOT granted"
    result differs: vote 9589 2010-06-08 clip 466 stored passed 9-0 declared "the ordinance NOT adopted"
    result differs: vote 9590 2010-06-08 clip 466 stored passed 9-0 declared "the ordinance NOT adopted"
    result differs: vote 9578 2010-06-15 clip 467 stored failed 0-8 declared "the motion to approve the application NOT adopted and the above resolution adopted"
    result differs: vote 9579 2010-06-15 clip 467 stored failed 0-8 declared "the motion to approve the application NOT adopted and the above resolution adopted"
    result differs: vote 9559 2010-06-22 clip 468 stored failed 0-8 declared "the motion to approve the application NOT adopted and the above resolution adopted"
    result differs: vote 9560 2010-06-22 clip 468 stored failed 0-8 declared "the motion to approve the application NOT adopted and the above resolution adopted"
    result differs: vote 9561 2010-06-22 clip 468 stored failed 0-8 declared "the motion to approve the application NOT adopted and the above resolution adopted"
    result differs: vote 9549 2010-07-06 clip 470 stored passed 4-4 declared "the substitute motion to defer the ordinance two (2) weeks NOT adopted"
    result differs: vote 9387 2010-10-12 clip 485 stored passed 3-3 declared "the resolution NOT adopted"
    result differs: vote 5788 2016-02-23 clip 944 stored passed 6-2 declared "the ordinance was NOT adopted"
    result differs: vote 5791 2016-02-23 clip 944 stored passed 4-4 declared "the motion not adopted"
    result differs: vote 5804 2016-02-23 clip 944 stored passed 5-1 declared "the motion to give unanimous consent NOT adopted and said ordinance is held over until March 1, 2016"
    result differs: vote 5437 2016-08-16 clip 991 stored passed 4-4 declared "the ordinance NOT adopted"
    result differs: vote 5440 2016-08-16 clip 991 stored passed 203-0 declared "the resolution NOT adopted"
    result differs: vote 2493 2022-06-28 clip 1559 stored passed 8-1 declared "the ordinance not adopted due to the item being an item of permanent operation and therefore needing unanimous consent to be adopted at it's first reading"
    result differs: vote 2346 2022-10-18 clip 1601 stored passed 8-1 declared "the ordinance not adopted due to the item being an item of permanent operation and therefore needing unanimous consent to be adopted at it's first reading"

By the declarations' own words they are of five kinds: a tie stored as `passed` (six, the parser's rule that a tie passes); a resolution of denial adopted with no aye for the application, stored `failed` (five, `D258`'s case); unanimous consent refused, or an ordinance of permanent operation not adopted, on a count that passes (four); a document declared not adopted on a count that passes, 9-0 twice and 6-2 once (three); and a stored count that is itself wrong, `203-0` (one, in clip 991). The session printed these lines and did not open the passages behind them; whether each declaration was read right is for the sample, which drew 12 of the 19.

### The stored number against the number read

`votes.resolution_number` and the number the reader gives a vote (the first heading of the passage its own span opens) can be compared for 470 paired votes: 469 agree and 1 differs (a vote of 2010 in a tuning meeting). For the other 1,000 there is nothing to compare: 73 have a stored number and none read, 447 a number read and none stored, 480 neither. The 447 are votes whose own passage prints a heading and whose stored row holds no number. Of the 73, 53 are the consent agenda's vote, to which the reader gives no number of its own, 19 open no document, and 1 opens a document with no heading line.

Counted over the two files with `jq` (`m5-scripts/02-by-class.sh`), the stored number against the number of the vote's unit, which for the second vote of a pair is the pair's document: in the tuning file 212 the same and 9 that differ (1, 6, 2 by year), 30 stored where the unit has none, 416 where the unit has a number and none is stored, 74 neither; in the held file 257 the same, 1 that differs, 34, 364 and 73.

`first and last heading differ=2`: for two paired votes, both of 2010, `own_number` (the last heading, `D255`) would give another number than the first heading.

### What the re-read would still rewrite

`scripts/reread_minutes_votes.py detect --city birmingham` on the copy, its first four lines:

    city=birmingham votes read=1551
    stored tally is not its own text's=15 (no Nays line of its own=3)
    cannot tell, no context in the stored text=0
    meetings=11

15 stored votes in 11 meetings hold a tally that is not their own text's: 4 of 2010 in 3 tuning meetings, 11 of 2016 in 8 meetings (6 votes in 4 tuning meetings, 5 in 4 held ones), none of 2022. Three of them have an `Ayes:` line with no `Nays:` line of its own (2 of 2010, 1 of 2016). The lines after the fourth name single votes and were counted, not read. Beside M5's pairing, which found 11 stored rows by the first reading alone and 3 not at all: the two are different rules (`detect` compares a row's stored counts with the tally of its own stored text; the pairing compares its stored text with the minutes), and which votes each names was not compared.

### The promotion rule

The plan's rule for the design of step 3: in each year at least 95% of the minutes votes of meetings whose minutes were read are paired, a declaration is read for at least 98% of the paired, and fewer than 3% of roles are `unknown`. All three hold in each year: paired 99.5%, 99.8% and 100.0%; declared 100.0%, 99.8% and 100.0%; `unknown` 1.4%, 1.4% and 0.0%. Whether what was read is right is not in these figures; that is the sample's.

### The reading sample

`scripts/vote_pilot.py sample-passages --passages $RUN/out/passages-tuning.jsonl --out-dir $RUN/out` wrote `$RUN/out/passage-sample.tsv` (120 rows) and `$RUN/out/passage-sample.md` (the sheet, 318 kB). The population is the 636 lines of the tuning file that are not of the eight clips the plan's author and M4 read by eye (478, 482, 483, 955, 985, 991, 1602, 1611; 105 lines): 184 of 2010, 277 of 2016, 175 of 2022. The year stratum is 30 votes of each year, those with the lowest md5 of `passage-sample:<vote id>`. The rare stratum is the 30 with the lowest such md5 among the 44 votes of the rest whose role is not `adoption`, `unanimous_consent` or `consent_block`, or whose declared result is not the stored one, or whose span holds two or more introductions (18 of 2010, 9 of 2016, 3 of 2022 were drawn). The twin clips 453 and 454 have no line in the file and so none in the sample; every sampled clip is a tuning meeting's by the arithmetic of its id (42 clips). A second run wrote the same bytes (sha256 of the TSV `f56f6388...`, of the sheet `078f9b6c...`).

Each row has the columns `n`, `stratum`, `vote_id`, `clip`, `meeting_date`, `role`, `declared_result`, `stored_result`, `number`, `unit_vote_id`, `opens_document`, and five that are empty: `proposed`, `wrong_fields` and `quote` for M6, `operator` and `operator_note` for the operator. The sheet gives, for each `n`, the minutes' address, the reading in one line (with the number and caption of the unit's document when the unit is another vote), the passage (whole under 1,600 characters, else its first and last 800), the tally, the 400 characters the minutes print after the tally, and the declaration, the motion and the caption as read. The two files are not in this directory yet: M6 reads them, fills its three columns, and copies them here. The session that drew the sample printed counts of it and did not open its rows.

## The passage sample (M6)

The sample is the one M5 drew: `venv/bin/python scripts/vote_pilot.py sample-passages --passages "$RUN/out/passages-tuning.jsonl" --out-dir "$RUN/out"`, 120 rows, 30 of each year and 30 rare (the section above). The two files as drawn have the sha256 M5 recorded (`f56f6388...` the rows, `078f9b6c...` the sheet). `passage-sample.tsv` here is that file with `proposed`, `wrong_fields` and `quote` filled on every row and the operator's two columns empty; `passage-sample.md` is the sheet, unchanged. **Every verdict below is a proposal of the M6 session. A row counts as right only when the operator's column says so.**

### How the rows were read

The session read the minutes' words for each row before the reader's values. `m6-scripts/blind_view.py` prints, for each row, the 220 characters before the vote's span, the span (whole under 1,000 characters; else its two ends and, of the middle, every heading line, introduction line, motion, tally and declaration), the tally and the 520 characters after it, from `$RUN/minutes/minutes-<clip>.txt` at the offsets of the tuning file, and no value the reader gave. From that the session wrote its own role, declared result, number, opens-a-document and unit for all 120 rows (`passage-sample-own-readings.tsv`), and only then compared them with the reader's by program. Rows 1 to 10 were read in the sheet itself, where the reader's line stands above the passage. Where the two differed, or the unit was another vote, or the view did not settle a row, the session read the minutes around the offsets: clips 459, 468, 944, 1010, 943, 439, 451 and 480. `m6-scripts/fill_verdicts.py` holds the rulings and wrote the three columns. No held file was opened and no minutes of a meeting outside the sample's rows.

Three conventions decide rows the five fields do not settle by themselves; the operator may hold otherwise, and the rows each touches are named.

- The number is judged in the vote's own passage. A vote that opens no document has none of its own and takes its unit's, so an empty number is right for it (the second vote of every unanimous-consent pair). A heading printed with a blank (`ORDINANCE NO. _________________`) is no number (rows 13, 71, 108, 119).
- A resolution that denies a licence is moved by "a motion to approve the application", the roll call is 0 ayes, and the presiding officer declares `the motion to approve the application NOT adopted and the above resolution adopted`. The reader gives `adoption`, `passed`. The session proposes `right`: the declaration says the resolution was adopted, and that is the vote's effect on its document. The count beside it is 0 to 8 (rows 15, 97, 98, 99, 100).
- When a vote's document is named for the first time in the vote's own motion (a matter deferred or referred under `THE FOLLOWING MATTERS WERE DEFERRED:`, a resolution for which consent to consider was asked), the passage is where the minutes introduce it and the unit is its own. The reader, which knows an introduction only by a line `The following resolution ...`, says the vote opens nothing and gives it the unit of the nearest earlier document. The unit is wrong on any reading; `opens_document` is named beside it by this convention (rows 19, 93, 96, 117).

### The counts

`awk -F'\t' 'NR>1{c[$2" "$12]++} END{for(k in c)print k, c[k]}' passage-sample.tsv | sort`:

| Stratum | Rows | Proposed right | Proposed wrong | Cannot tell |
|---|---|---|---|---|
| 2010 | 30 | 27 | 3 | 0 |
| 2016 | 30 | 26 | 4 | 0 |
| 2022 | 30 | 30 | 0 | 0 |
| The three years | 90 | 83 | 7 | 0 |
| rare | 30 | 20 | 10 | 0 |
| All | 120 | 103 | 17 | 0 |

On these proposals the year stratum has 83 of 90 right (92.2%), below the plan's 86 of 90 for the reader to go to part two as it stands. The operator's ruling decides it, not this count.

By field, over the 17 rows proposed wrong (a row may name several): `role` 10, `unit` 8, `opens_document` 5, `number` 3, `declared_result` 0. No declared result was read wrong in 120 rows, and in the one row where the minutes print no result (row 57) the reader gives none.

Every quotation is in the minutes of its row's clip: `fill_verdicts.py` compares each, white space made single, with `$RUN/minutes/minutes-<clip>.txt` and printed `rows=120 quotations matched=120 not matched=0`. None is longer than 200 characters.

### Each kind of wrong reading

1. **The role left `unknown` where the motion says what was moved** (7 rows: 57 in the year strata; 102, 103, 105, 111, 112, 113 rare). The reader takes the role from the declaration alone, and these declarations are in forms it does not know. `the original motion to approve the ordinance adopted`, after `The Presiding Officer called for the vote on the original motion to adopt the ordinance` (vote 9570, clip 468, row 102; also 103, 105): an adoption. `the motion not adopted` and `the motion adopted` after `made a motion to refer the ordinance to Economic Development and Finance Committee`, `made a motion to defer the ordinance for 1 week` and `made a motion to adopt the ordinance` (votes 5790, 5791, 5792, clip 944, rows 111 to 113): `defer`, `defer`, `adoption`. And a declaration the minutes cut off, `whereupon the Presiding Officer declared` and then `Councilmember Lundy absented himself.` (vote 5270, clip 1005, row 57), after `made a motion that said resolution be adopted`. In all seven the declared result, the number and the unit are right; the reader abstains on the role and does not misstate it.
2. **The role taken from a declaration that names the document when the motion was something else** (2 rows: 16, 60). `Councilmember Royal made a motion to go into Executive Session with the Acting Chief Assistant City Attorney`, declared `said resolution adopted` (vote 9582, clip 467, row 16): read `adoption` with the unit of Resolution 859-10, two votes before; it is `procedural` with no unit. `Councilmember Rafferty to amended an ordinance to amend Title 2 ... be amended to strike wording`, declared `the ordinance NOT adopted` (vote 5210, clip 1010, row 60): read `adoption`, `failed`; it is a motion to amend that failed, and the next motion adopts the same ordinance as No. 16-237. A page that showed row 60 as read would say the ordinance was voted down.
3. **A motion to reconsider read as `procedural`** (1 row: 45). `adopted to reconsider Item No. 39 “A Ordinance authorizing the Council President to sign the contract of Masters Solutions LLC`, declared `the motion to be reconsider adopted` (vote 5803, clip 944): the rule looks for `motion to reconsider` and the clerk wrote `to be reconsider`. As `procedural` it has no unit, though the item was voted on earlier in the meeting (vote 5798).
4. **A vote on a matter named in its motion, given the unit of the nearest earlier document** (5 rows: 19 in the year strata; 93, 96, 115, 117 rare). `that “An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” ... by appropriating $234,000.00 to Municipal Court ...” be referred to the Budget and Finance Committee` (vote 9577, clip 468, row 19) has the unit of vote 9572, Resolution 904-10, a congratulation. The same for a bingo permit deferred (vote 9722, clip 447, row 93: the unit is Resolution 148-10, a pumper truck), for `a motion that unanimous consent be granted to consider a resolution relative to the Highway 280 Overpass Project` (vote 9683, clip 451, row 96: the unit is Resolution 296-10) and for the unanimous-consent motion on Item No. 39 after its reconsideration (vote 5804, clip 944, row 115: the unit is Resolution 308-16, a gift of refrigerators). The override of a veto, `adopted to override the Mayor’s Veto of Resolution No. 1515-16`, declared `the motion to override the Veto or Resolution No. 1515-16 adopted` (vote 5434, clip 992, row 117), is read `procedural` with no number and no unit; the passage prints the number of the resolution voted on, and the role's vocabulary has no value for an override. This kind is the one that would file votes under the wrong item: the unit is a real vote on another document.
5. **An introduction line not seen** (1 row: 51). `The following Resolution was introduced by Councilmember Abbott:` then `RESOLUTION NO. 1204-16` (vote 5503, clip 984): the reader's line begins `The following resolution`, small r, so the vote is read as opening nothing, with no number, and takes the unit of Ordinance 16-129, five votes before; the four votes between open nothing by the reader either, in a clip whose clerk wrote the capital more than once (the next introduction, of Resolution 1205-16, has it too).
6. **A heading's number not read** (1 row: 20). `ORDINANCE NO. 10-93_` (vote 9548, clip 470): the underscore after the number leaves `heading_numbers` empty; role, result and unit are right.

### Rows proposed right that the operator may want to see

- Rows 15, 97, 98, 99, 100: the resolutions of denial (the second convention above). `adoption`, `passed`, on 0 ayes and 8 nays.
- Rows 5, 36, 114 (and 95, whose resolution was then tabled): a resolution introduced with no number, or a blank, and amended; the minutes print the number only after this vote, with the resolution as amended (`to adopt the resolution as amended as follows: RESOLUTION NO. 177-10`, clip 448). An empty number is what the amend vote's own passage holds. But the adoption vote that follows opens nothing by the reader's rule and takes the amend vote's unit, so the unit never gets the number the minutes print. None of those adoption votes is in the sample. If the operator holds the number to be the unit's, these rows are wrong on `number`.
- Row 60: its unit, vote 5209, is the first vote on the same ordinance and is right; but the introduction in 5209's passage prints another title (`An Ordinance to amend Title 3 ... Section 7`) than the motions and the ordinance adopted (`Title 2 ... Section 15`), so the unit's caption is not this document's.
- Rows 101 and 104: `a substitute motion to refer the ordinance` and `a substitute motion to defer the ordinance`, read `defer`. Proposed right: the motion's substance is the referral.
- Rows 70, 79, 85: the clerk writes `resolution` for an ordinance or the reverse (`made a motion that said resolution be adopted` ... `declared said ordinance adopted`, Ordinance 22-57). The readings are right.
- Rows 110 and 119: 6 to 2 and 8 to 1, declared NOT adopted; read `failed`, as declared.
- Row 107: the span holds a roll call that is no stored vote, on Resolution 1346-10, printed `Ayes None` with no colon. The sampled vote, on Ordinance 10-119, is read right.

### What part two and the mending take from this

By kind, for the reader's mending (no rule was changed in M6): read the role from the motion when the declaration is `the motion adopted`, `the motion not adopted`, `the original motion to ...`, absent, or names a document the motion did not move (kinds 1 and 2: 9 of the 17); take `reconsider` from the motion (kind 3); give a vote whose motion names its own matter no earlier document's unit (kind 4); match the introduction line without regard to case (kind 5); read a heading number that a stray underscore follows (kind 6); and read a number printed after `to adopt the resolution as amended as follows:`. Seen in passing and not a sampled row: vote 5798 (clip 944), the first vote on Item No. 39, moved `to adopt “A Resolution authorizing the Council President to sign the contract of Masters Solutions LLC ...”` with no introduction line, has the unit of Resolution 307-16.

## What the pilot found, part one (M7)

Written by the M7 session on 2026-12-28 from the files of this directory. Every figure is the copy's, for the three years, and is a line of the file named beside it; none is production's. The operator's words are quoted from `operator-rulings-2026-12-28.md` and from nowhere else. The counts this section adds are `m7-figures.txt`, the output of `m7-scripts/00-figures.sh` (no database).

Part one had two questions.

### Do the agenda PDFs of the three years serve and parse?

They serve: every agenda asked for was fetched, 156 of 156, and none was refused. They parse: every one the dry run compared was read, but four one-page budget-hearing agendas that hold no item.

                                                  2022          2016                      2010
    council meetings in the window                53            53                        52
      with an agenda link                         51            53                        52
      agenda fetched                              51            53                        52
    planned                                       48 (94.1%)    49 (92.5%)                50 (96.2%)
    skipped: no agenda                            2             0                         0
    skipped: no stored items                      1             3                         1
    skipped: no marker found in the text          2             1                         1
    unmatched of rows with a marker               58 of 2,418   183 of 3,310, then 141    85 of 2,103
      share                                       2.40%         5.53% (STOP), then 4.26%  4.04%
    rows that are not headings, with full text    2,360 (97.6%) 3,169 (95.7%)             2,018 (96.0%)

Sources: `agenda-dry-run-<year>.txt`, `agenda-dry-run-2016-with-the-mend.txt`, `m3-figures.txt`. Over the three years 7,547 of the 7,831 rows that are not headings hold the agenda's text (96.4%).

The promotion rule of M2 (in each year at least nine in ten council meetings with an agenda link planned, and the dry run does not stop): 2022 and 2010 hold with the code as it stood. 2016 held its first half and stopped at 5.53%; with the mend of mis-decoded stored titles that M3 added to the comparison it does not stop (4.26%) and holds. So the design of step 2 is promoted for the three years with that mend, and not without it for 2016. Production holds 449 such titles in 2014 to 2018.

What the answer does not cover, each from the sections above: in 2010, 1,819 of the 2,018 rows given text were matched on the marker's number alone, with no word compared ("For steps 2 and 3" below says what the code shows of this and what it does not); no item was inserted in any year, and 65 PDF items in 23 planned meetings are named by no stored row; five council meetings have no stored item, three of them with votes (38 votes); addendum and floor items stay cut.

### Does the passage reader give the motion, the declared result and the role?

How often something is read (M5, `m5-figures.txt`, the paired votes):

                                                  2010      2016      2022      all
    paired, of the votes of minutes read          99.5%     99.8%     100.0%    99.8%
    a declaration read, of the paired             100.0%    99.8%     100.0%    99.9%
    a declared result                             367/367   657/663   440/440   1,464 of 1,470 (99.6%)
    a role other than `unknown`                   362/367   654/663   440/440   1,456 of 1,470 (99.0%)
    a motion                                      353/367   641/663   439/440   1,433 of 1,470 (97.5%)

The promotion rule of M5 (at least 95% paired, a declaration for at least 98% of the paired, under 3% `unknown`) holds in each year.

Whether what is read is right is the sample's, and the operator ruled on it. The ruling, in the operator's words: "Yes — let the proposals stand as written." The directing session filled the `operator` column of all 120 rows with the proposal (commit `c72c491`); no row's ruling differs from its proposal and no `operator_note` is written (`m7-figures.txt`: 0 and 0).

`awk -F'\t' 'NR>1{c[$2" "$15]++} END{for(k in c)print k, c[k]}' passage-sample.tsv | sort`, the operator's column:

| Stratum | Rows | Right | Wrong |
|---|---|---|---|
| 2010 | 30 | 27 | 3 |
| 2016 | 30 | 26 | 4 |
| 2022 | 30 | 30 | 0 |
| The year stratum | 90 | 83 (92.2%) | 7 |
| The rare stratum | 30 | 20 | 10 |
| All | 120 | 103 | 17 |

By field, over the rows ruled wrong (a row may name several):

| Field | Year stratum (7 rows) | Rare stratum (10 rows) |
|---|---|---|
| `role` | 4 | 6 |
| `unit` | 4 | 4 |
| `opens_document` | 2 | 3 |
| `number` | 2 | 1 |
| `declared_result` | 0 | 0 |

The declared result was read right in all 120 rows. The motion's text has no column of its own in the sample; it is on the sheet, and the six kinds of wrong reading above say where the role was read from the declaration against what the motion says.

**The reader is not promoted.** The plan's rule is at least 86 of the 90 rows of the year stratum right for the reader to go to part two as it stands; the operator's rulings give 83. The operator: "The reader scored 83/90 (92%) on the by-year sample against the 86/90 threshold", and "Even if borderline rows were overturned, a parser that confuses a failed amendment with a failed ordinance should not feed the rematch step."

Two more rulings of the operator bear on the count. A resolution of denial reads `adoption`, `passed` (rows 15, 97, 98, 99, 100, ruled right): "Side with the reader (`adoption, passed`) at the data layer; handle clarity in the UI." That a page must make plain that what passed was a denial is row `D271`. And a role left `unknown` counts as wrong: "Yes — keep counting `unknown` as wrong when the minutes explicitly state the motion."

So, to the second question: the declared result, yes, in every row read; the role and the unit, not yet. In the year stratum the role is wrong in 4 of 90 rows and the unit in 4 of 90, and two of the six kinds of miss state something false about a vote (a floor motion or a motion on the meeting itself filed under the nearest earlier document; a motion to amend read as the ordinance failing).

### What else the three years showed

- The stored `result` is not the declared one for 32 of the 1,464 paired votes with a declared result (14 of 2010, 14 of 2016, 4 of 2022; 19 in tuning meetings, listed in "The vote side (M5)", 13 in held ones, counted): ties stored `passed`, resolutions of denial stored `failed`, unanimous consent refused or a document declared not adopted on a count that passes, and one stored count that is itself wrong. The operator: "Track these as a dedicated follow-up fix once the minutes reader is validated so they do not get buried in the linking work." It is row `D270` of `docs/DEBT.md`.
- The number the reader gives a vote from its own passage agrees with the stored `resolution_number` in 469 of the 470 votes that have both, and the reader gives a number to 447 votes that store none. The operator: "This should be preserved and leveraged for cross-meeting matter linking" (row `D273`).
- Four meetings hold another day's minutes (clips 453 and 454 of 2010, 952 and 953 of 2016; 78 stored votes). They were read by no command and are in no sample.
- Step 1's hide on the copy leaves 639 of 1,551 votes linked (41.2%), and 74 of 405 in 2010 (18.3%).

## For part two

Part two is the successor plan `birmingham-vote-linking-pilot-rematch`, not yet authored. This section is what it inherits; the same is held as row `D269` of `docs/DEBT.md`.

### The reader first: mend, then measure again on the reserve class

The reader does not go to the rematch as it stands. By the operator's ruling of 2026-12-28 part two opens by mending the six kinds of miss named in "Each kind of wrong reading" above, and then measures the reader again. The core decision, in the operator's words: "Let the Section 7 proposals stand, mend the six failure modes in the minutes reader, and re-measure on a fresh sample drawn from the reserve quarter before running the rematch."

The order of the mends. The operator: "Prioritize document-boundary and declaration fixes. Among the six failure modes, the 5 "wrong document" errors and 2 "motion taken from declaration" errors actively produce false records. Ensure the mend specifically tightens how floor motions and Executive Session motions are prevented from attaching to the nearest prior resolution." In this record's terms those are kind 4 (a vote on a matter named in its own motion, given the unit of the nearest earlier document: rows 19, 93, 96, 115, 117) and kind 2 (the role taken from a declaration that names the document when the motion was something else: rows 16 and 60). A floor motion, and a motion to go into executive session, must not take the unit of the nearest earlier resolution. Then kinds 1, 3, 5 and 6, and the number printed only after `to adopt the resolution as amended as follows:`, which the sample showed and no sampled row was charged with.

The sample. The operator: "Draw the fresh re-measurement sample from the reserve quarter. Because the initial 120 rows have now been inspected, the re-measurement sample must come strictly from the untouched reserve quarter (not the tuning half or previously seen held-out quarter) so the 86/90 verification remains genuinely blind." This replaces the plan's own rule, which had the fresh sample drawn from tuning meetings.

**This spends reserve meetings.** The reserve class was the second held-out set, kept for the case that the first is spoiled. Once a session or the operator reads a reserve meeting's passages, that meeting is no longer unread, and part two's plan must state what it holds out for its own later samples (the tuning sample of proposed links and the held-out sample the bar is measured on). What the files say of the room there is, by count alone (`m7-figures.txt`, the held file counted and not opened by eye):

                  meetings with a paired vote    paired votes    rare by the sample's rule
    reserve 2010  5                              47              3
    reserve 2016  12                             155             10
    reserve 2022  14                             131             5
    held_out 2010 8                              93              11
    held_out 2016 11                             195             14
    held_out 2022 12                             108             0

A year stratum of 30 a year can be drawn from the reserve class (in 2010 it is 30 of 47 votes, from five meetings, so nearly every reserve meeting of 2010 is touched). A rare stratum of 30 cannot: the reserve class holds 18 votes the sample's rule calls rare. The 86-of-90 rule is on the year stratum. The mended reader changes the passages file, so the new sample is drawn from a new file, and this sample's TSV is kept beside it and not written over (the plan's Idempotence and Recovery).

### The files and their forms

All under `$RUN/out/` (`/home/thinkdarrell/docket-pub-runs/vote-pilot/out/`), outside the repository; the copy and the run directory are to be kept until part two closes.

- `items-tuning.jsonl` (3,641 lines) and `items-held.jsonl` (4,190: 2,025 `held_out`, 2,165 `reserve`): one JSON object for each agenda item that is not a heading, with `item_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `printed_number`, `marker`, `is_consent`, `section`, `title`, `description`, `position`. Written by `scripts/vote_pilot.py items`; the form is in "The item file (M3)".
- `passages-tuning.jsonl` (741 lines) and `passages-held.jsonl` (729: 396 `held_out`, 333 `reserve`): one object for each stored minutes vote paired with a printed vote, with the stored row's fields, how it was paired, the md5 of the stored `raw_text`, and the reading: `text` (the passage; a consent agenda's passage over 6,000 characters cut to its two ends), `span_start`, `start`, `end`, `declared_end` (offsets into `$RUN/minutes/minutes-<clip>.txt`), `number`, `heading_numbers`, `caption`, `motion_text`, `declared_text`, `declared_result`, `role`, `opens_document`, `introductions`, `unread_tallies`, `unit`, `unit_vote_id`, `tally`, `after_tally`, and `item_ids` (the vote's active links on the copy). Written by `scripts/vote_pilot.py passages`; the form is the docstring of `plan_passages` in `src/docket/services/vote_pilot.py`.
- `meetings.txt`: every meeting of the copy with its class.
- The copy itself, `docket_pilot_votes`, in the state M3 left it: step 1's hide applied with the proposed rulings, the agenda's text on 7,547 rows. The dumps `copy-before-m2.dump`, `copy-after-hide.dump` and `copy-before-m3.dump` bring earlier states back.

### The class rule, and what no session may read

A meeting's class is `int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 is `held_out`, 1 is `reserve`, 2 and 3 are `tuning` (`meeting_class` in `src/docket/services/pilot_snapshot.py`). No session reads a row of a `held_out` or `reserve` meeting: commands may count over them. The files that hold such rows and are not opened by eye: `items-held.jsonl`, `passages-held.jsonl`, `m5-detect.txt` after its fourth line, the plan files `agenda-plan-<year>.jsonl` and `agenda-plan-2016-with-the-mend.jsonl` and those under `m3-compare/` (every meeting's rows; filter by class first, as `m2-scripts/06-figures.py` does), and the minutes and agenda texts of held meetings under `$RUN/minutes/` and `$RUN/agendas/`. Nothing of a held meeting has been read row by row by any session of this plan. The one exception is the plan author's, before the plan: the agendas of clips 952 and 1572, both `held_out`, of which the author read the item count, the headings found and the first item's title.

### What has already been read by eye in the tuning meetings

A sample drawn from tuning meetings again would meet these.

- The eight clips left out of this sample because the author and M4 read them: 478, 482, 483, 955, 985, 991, 1602, 1611 (105 lines of the tuning file). Clips 478, 985 and 1602 are the reader's fixtures, whole.
- The 120 sampled votes, in 42 clips: 437, 439, 447, 448, 451, 459, 466, 467, 468, 470, 477, 480, 481, 485, 935, 936, 937, 943, 944, 950, 980, 984, 992, 997, 1004, 1005, 1008, 1010, 1518, 1528, 1532, 1533, 1543, 1545, 1550, 1559, 1576, 1579, 1584, 1586, 1601, 1612. Their vote ids are column 3 of `passage-sample.tsv`. Around the offsets of some rows M6 read more of the minutes of clips 439, 451, 459, 468, 480, 943, 944 and 1010.
- The nineteen votes of tuning meetings whose declared result is not the stored one, listed with the reader's declaration in "The vote side (M5)".
- On the item side, the 170 unmatched rows of the tuning meetings (`unmatched-reading.md`).
- The twin clips 453 and 454 (tuning) have no line in any file and were not read.

### What the rematch must and must not take from the files

- **Compare against the vote's full document text, not the caption.** `caption` is the opening of the document, at most 400 characters. The operator accepted it "with caveat": "Fine for display, provided the Step 4 rematch compares against the full document text rather than the 400-character caption so trailing case numbers are not truncated." The full text is `text` of the passages file; for a consent agenda's vote that field is cut to 6,000 characters, and the whole passage is the minutes at `start` to `end`.
- **Keep the numbers the reader recovers.** `number` of the passages file, the first heading of the vote's own passage: 469 of 470 agree with the stored number and 447 are numbers no stored row holds. They are to be carried through part two's files and not dropped, for linking a matter across meetings later (row `D273`). The agenda does not print an item's own number (a number is assigned at adoption), so the number is not an anchor from vote to item inside one meeting.
- What an item's text holds that a passage could share, counted over the tuning file (`m7-figures.txt`; patterns in `m7-scripts/01-counts.py`): a dollar amount with cents in 628 of 1,232 items of 2010, 737 of 1,609 of 2016 and 397 of 800 of 2022, and in 588, 647 and 358 of them an amount that no other printed number of the meeting holds; a resolution or ordinance cited by number in 160, 33 and 83 (earlier documents the item refers to); the words `Case No.` in 39, 41 and 24. About half the items of each year hold no amount with cents at all. These are counts of what the text holds, not of what matches a passage.
- A row with a section and no full text (47 in the tuning file) has its section by number alone. One item stands on several rows (39, 24 and 25 printed numbers on 82, 51 and 54 rows). `is_consent` and the marker's word disagree on 14 rows. In 2010 an item's text was given by the marker's number alone for nine rows in ten.
- A unit may be a vote whose own unit is -1 (a procedural vote that opens a document); every unit of a paired vote is a stored vote that was paired (1,458).
- Twin meetings stay out of every sample. The operator: "Appropriate so duplicates do not skew pilot metrics, but a deduplication and cleanup plan is required before Steps 4–5 run in production" (`D263`).
- The copy carries step 1's proposed rulings (17 `keep`, 23 `procedural`), which the operator accepted for the local copy: "Acceptable on the local copy". Part two's count of links confirmed and contradicted is over the copy's links after that hide.
- The operator did not rule on whether the old text rules stay on after step 1's hide ("Consider overruling / pause"). That question is step 1's, and the directing session has put it back to the operator; nothing here depends on it, since the daily matcher does not run on the copy.

## For steps 2 and 3

Step 2 gives every agenda item of 2008 to 2023 its full text on production; step 3 stores each vote's passage and reading there. Neither is planned yet. The figures are the copy's; each "times sixteen over three" is arithmetic on three years and not a measurement of sixteen.

### Bytes

Step 2. Text alone, from the dry runs: 6,515,157 bytes of description for the three years (2,241,656, 1,903,607 and 2,369,894) and about 1.05 MB of title (M2's count, 2016 before the mend), which times 16/3 is about 40 MB. The copy's size as the applies printed it, with nothing vacuumed: 8,699,904 bytes more after 2022's apply, 5,718,016 after 2010's and 7,692,288 after 2016's, 22,110,208 for three years, which times 16/3 is about 118 MB. Production stood at 440 MB on a 1 GB volume, and the apply refuses to start above 800 MB.

Step 3. The passages of the 1,470 paired votes are 3,929,306 bytes as written (a consent agenda's passage cut to 6,000 characters; whole, they are more, and how much was not counted), where the stored `raw_text` of the same votes is 2,664,075: 1,265,231 more, or about 2,670 bytes a vote in place of about 1,810. Times 16/3 the passages are about 21 MB, about 7 MB more than the text they would replace.

### Meetings skipped, and why

Step 2 on the three years skipped 11 council meetings of 158: two with no agenda link (clips 1563 and 1627 of 2022), five with no stored item (clips 460; 954, 985, 988; 1541), and four one-page budget-hearing agendas with no item (clips 465, 972, 1551, 1557), which lose nothing. The five with no stored item are the case the existing script does not handle; three of them hold 38 votes that the check counts `source missing`. One archived meeting of type `other` (clip 440) has an agenda link and no item, and the commands read council meetings only.

Step 3 on the three years read the minutes of 122 of the 126 meetings that hold a minutes vote. The four not read are the twins. Every meeting had a minutes link and the city served every text. Three stored votes were not found in their minutes (9719 and 9721 of clip 447, 5510 of clip 985) and eleven were found only by the first reading, the rows the votes re-read has not rewritten (`D256`).

### How far 2010's `matched_number_only` rows can be trusted

The operator asked that this be confirmed before step 2 runs on the early years: "explicitly confirm that the pilot matched printed item numbers from the title against the PDF (not row positions) before running Step 2 across 2008–2013."

What the code shows (`match_rows` in `src/docket/analysis/agenda_match.py`). A stored row whose title begins with a marker is matched by the number in that marker, the number the clerk typed at the start of the title (`by_number.get(marker.number)`, where `by_number` is the agenda PDF's items by their printed number). Such a row is never matched by its `item_number`, which on a player row is its position in the player's list; the module's docstring says so and the code reads `item_number` only for a row with a description and no marker (`pdf_row`). In the three years no row took that path: `pdf_row` is 0 in each dry run. So no row of the pilot was matched by a row position.

What the code also shows. For a bare marker, a title in which no letter or digit follows the marker, the outcome is `matched_number_only` and no word is compared: the row is given whatever the served PDF prints under that number. 1,819 of 2010's 2,018 matched rows are of this kind, against 133 of 2,360 in 2022 and 42 of 3,169 in 2016.

What the figures show and do not show. Where a row of 2010 did carry words, they could be compared: 199 agreed with the PDF's item of the marker's number and 59 did not (52 `text_differs`, 7 `tail_differs`). M2 read the tuning meetings' share of those 59 (`unmatched-reading.md`): most are a clerk's note or correction on the item of that number, and a few are another item than the one the PDF prints under the number (clip 488, `ITEM 36 AFTER RECONSIDERATION`, marked twice). Clip 457 (2010-04-20) was held from a later agenda than the PDF the city serves: it has floor items 49 to 52, a run of `SHOULD READ` corrections, and one item whose text stands in the PDF under another number; its bare markers were matched all the same. Nothing measured says how often a bare marker's number names another item than the served PDF prints under it: the row holds no word to test, and the per-meeting test (more than a quarter unmatched) does not see it, since a bare marker always matches. That is the open part, and it is row `D272`.

### Readers a write must trace

`agenda_items.section`. The pilot computes a section (`item_sections`) and writes it to no column. The column is read: `src/docket/web/templates/item_detail.html` prints `item.section` in the item page's byline, and six queries of `src/docket/services/query.py` select `ai.section`. A stored section would appear on every Birmingham item page; whether it should is step 2's, with the operator.

`votes.raw_text`. The pilot writes passages to files and no column of `votes`. Three services find a stored vote in its minutes by the stored text: `_find_vote` in `src/docket/services/vote_number_recovery.py`, `_own_tally` in `src/docket/services/minutes_reread.py`, and the pairing of `plan_reread` in the same module. A step that stores the passage in place of the 1,500-character slice must give each of them another way to find the vote, or run after both runbooks are finished (`D242`, `D256`).

The mend of mis-decoded titles is in the comparison the daily Granicus adapter shares (`docs/specs/item-text.md`, "Stored text that was decoded wrongly"). It changes what is compared and never what is kept of a stored title: a title that was mis-decoded and did not match stays mis-decoded on the page (`D274`).

### The counts for `D239`, `D255` and `D258`

`D239` (titles before 2024 stay cut): the three years' figures are the first table of "What the pilot found, part one". An earlier year was fetched and dry-run before any write, as the row's trigger asks; the unmatched shares are 2.40%, 4.26% with the mend (5.53% without) and 4.04%.

`D255` (`own_number` gives the last of several headings): of the 1,470 paired votes, two, both of 2010, have a passage whose last heading line is not its first, so `own_number` would give another number than the reader's. Over every printed vote of the tuning meetings M4 counted 2 of 779.

`D258` (the result read by count where the clerk declares otherwise): 32 of 1,464 declared results are not the stored `result`. By the operator's ruling the declared result stands, a resolution of denial declared adopted included.

## The reader's second sample (part two, M4)

The operator ruled on 2026-12-28 that the passage reader be mended and measured again "on a fresh sample drawn from the reserve quarter" before the rematch. Part two's M1 and M2 mended it; M3 drew the sample; M4 read it. The files are in `part-two/`: `reserve-sample-blind.md` (the minutes' words around each vote's tally, with no value of the reader), `reserve-sample-blind.tsv` (the M4 session's own reading of every row, committed at `4a1f39d` before the session saw any value of the reader), `reserve-sample.tsv` (the reader's values, with `proposed`, `wrong_fields` and `quote` filled on every row and the operator's two columns empty) and `reserve-sample.md` (the sheet for the operator's ruling). **Every verdict below is a proposal of the M4 session. A row counts as right only when the operator's column says so.**

### How it was drawn

`venv/bin/python scripts/vote_pilot.py sample-held --passages "$RUN/out2/passages-held.jsonl" --class reserve --cache "$RUN/minutes" --out "$RUN/out2/reserve-sample"` (M3; `part-two/m3-scripts/01-draw.sh`): from the 333 paired votes of the 31 reserve meetings, the 30 of each year with the lowest md5 of `passage-sample-2:<vote id>`, and every remaining vote that is rare by part one's rule, 17 of them. 107 rows in 27 meetings. The three files as drawn have the sha256 `m3-figures.txt` records (`79448b17...` the sheet, `182fefda...` the blind table, `66bf219c...` the keyed file); M4 checked them before it read anything.

The draw stands as made, and it has a property the figures must be read with: by its chance none of the 17 rare votes fell among the 90 rows of the three years. The reader gives those 90 the roles `adoption` 60, `unanimous_consent` 21 and `consent_block` 9, and nothing else. Every miss of the first measurement was in a harder kind of vote (a motion to amend, defer, refer or reconsider, a floor motion), and in this sample those kinds are all in the rare stratum. The figures are therefore given two ways.

### How the rows were read

The session read the minutes for all 107 rows before it saw any value of the reader: rows 1 to 12 in the blind sheet, and every row in a view of its own (`part-two/m4-scripts/view.py`), which prints the minutes from the tally before to the row's tally and 300 characters after, at the offsets the blind table gives, and reads nothing but that table and `$RUN/minutes/`. It wrote the role, the declared result, the number, whether the vote opens a document, and the unit for each row (`m4-scripts/readings.py`), filled the blind table with a quotation for each (`fill.py`), and committed the blind pair. Only then did it run `venv/bin/python scripts/vote_pilot.py compare-sample --blind "$RUN/out2/reserve-sample-blind.tsv" --keyed "$RUN/out2/reserve-sample.tsv"`, once: `rows=107 right=102 differs=5`. It read the minutes again for the five rows with both readings before it (`m4-scripts/settle.py` holds what it settled and why). The blind table is as committed; where the session's own reading was the slip, the row is proposed right and the sheet says so.

The conventions are part one's (the number is of the vote's own passage; a resolution of denial declared adopted is `adoption`, `passed`, by the operator's ruling; a vote whose document is first named in its own motion opens it), with the operator's line of 2026-12-28 that a motion which only governs how the meeting is run is `procedural` and takes no item.

### The counts

`awk -F'\t' 'NR>1{c[$2" "$12]++} END{for(k in c)print k, c[k]}' part-two/reserve-sample.tsv | sort`:

| Stratum | Rows | Proposed right | Proposed wrong | Cannot tell |
|---|---|---|---|---|
| 2010 | 30 | 29 | 1 | 0 |
| 2016 | 30 | 30 | 0 | 0 |
| 2022 | 30 | 30 | 0 | 0 |
| The three years (the gate) | 90 | 89 | 1 | 0 |
| rare (reported, does not gate) | 17 | 14 | 3 | 0 |
| All | 107 | 103 | 4 | 0 |

The first way: on these proposals the year stratum has 89 of 90 right (98.9%), against the gate of 86 of 90; the first measurement had 83. The operator's ruling decides it, not this count.

The second way: of the 17 rare rows, 14 are right and 3 wrong (rows 71, 103 and 104). The rare rows hold, by the reader's values, `adoption` 5 (three of them resolutions of denial), `procedural` 4, `amend` 2, `consent_block` 2, `unknown` 2, `unanimous_consent` 1 and `defer` 1. The first measurement's rare stratum was 20 of 30. Seventeen rows are too few to put a rate on; what they show is which kinds still miss.

By field, over the 4 rows proposed wrong (a row may name several): `role` 3, `unit` 2, `number` 1, `opens_document` 0, `declared_result` 0. No declared result was read wrong in 107 rows.

Every quotation is in the minutes of its row's clip: `settle.py` compares each, white space made single, with `$RUN/minutes/minutes-<clip>.txt` and printed `rows=107 quotations matched=107 not matched=0`, and for the 29 other quotations this section and the sheet give, `matched=29 not matched=0`. None of the rows' quotations is longer than 200 characters.

### Each kind of wrong reading

1. **A floor-management motion in words the reader does not know: the role left `unknown`, and the unit of the matter under debate kept** (2 rows, both rare: 103, 104). In clip 989, after `The following resolution was introduced by Councilmember Parker: RESOLUTION NO. 1446-16` and a motion to suspend the rules for speakers (row 93, read `procedural` and right), `Council President Austin made a motion to cut off debate which was second by Councilmember Lundy` (vote 5465, row 103) and `Councilmember Parker made a motion to challenge the ruling of the chair which was second by Councilmember Roberson` (vote 5466, row 104, declared `the Presiding Officer declared the motion NOT adopted.`). The reader gives both the role `unknown` and the unit of vote 5464, in whose passage the resolution is introduced. They are `procedural` with no unit. By the operator's ruling of 2026-12-28 an `unknown` role is wrong where the minutes state the motion, and by the operator's line on floor management these two would be proposed the resolution's item, which is the thing that line forbids. The reader has motions `to suspend the rules`, `to go into Executive Session` and `to recess` as `procedural` (rows 93, 100, 101 and 105, all right); it does not have `to cut off debate` or `to challenge the ruling of the chair` so.
2. **One roll call for unanimous consent on a motion worded as an adoption, read as the vote on the ordinance** (1 row, rare: 71). In clip 990, under `THE FOLLOWING MATTER(S) WERE HELD OVER:`, a motion that a named ordinance `be adopted on its first reading and upon the roll being called the votes were as follows for unanimous consent:`, five ayes and four nays, declared `the ordinance not adopted and held over to the regular meeting on Tuesday, August 16, 2016 at` `9:30 o’clock a.m. due to not receiving unanimous consent for immediate consideration on its first reading.` (vote 5459). The reader gives `adoption`, `failed`; the session proposes `unanimous_consent`, `failed`. This is the one row of the four where the reader has the minutes' own word on its side (the motion says `be adopted`, the declaration `not adopted`), and the operator may hold it right. The session proposes wrong because the clerk names the roll as the one for unanimous consent, a majority voted aye, and the ordinance was held over and not defeated: a page showing `adoption`, `failed` would say it was voted down 5 to 4.
3. **A heading whose number is printed between underscores not read** (1 row, of 2010: 90). In clip 493 an ordinance called up for its public hearing is moved `that the ordinance be adopted as amended as follows: ORDINANCE NO. _1896-G__` and `declared the ordinance adopted.` (vote 9362). The reader has the role, the result and the unit right and gives no number; the number is 1896-G. M2's mend reads a number with an underscore after a digit (`ORDINANCE NO. 10-93_`); this one has an underscore before it and ends in a letter. It is the only miss among the 90, and it states nothing false: the number is left out.

### Rows proposed right that the operator may want to see

- Row 105 (rare, vote 5608, clip 956), the one row where the two readings differed and the reader is proposed right. A motion `adopted to recess and upon the roll being called the vote was as follows:`, declared `the Presiding Officer declared the motion to go into recess adopted.` The session's blind reading gave it `opens` yes and the number 795-16, because `RESOLUTION NO. 795-16 BE IT RESOLVED that the City Council of the City of Birmingham held an election for the positions of President and President Pro Tempore` stands between the head of the minutes and the tally. That was the session's slip: the election was declared finished before the motion, and a motion to recess introduces nothing. The reader's `procedural`, no number, opens nothing, no unit, is what the minutes say. The election's two roll calls are printed by name and are no stored vote, so no vote holds 795-16.
- Row 65 (rare, vote 5706, clip 951). The tally of a motion for unanimous consent prints eight ayes and no nays, and `the Presiding Officer declared the motion to give unanimous consent for adoption of said ordinance was NOT adopted.` Both readings follow the declaration (`unanimous_consent`, `failed`). The minutes then print the vote on the ordinance (`Ayes: Abbott, Rafferty Nays: Hoyt, Lundy, Parker, Scales, Tyson, Austin`), so the first declaration and its tally disagree in the minutes themselves.
- Rows 93 and 101 (rare). Floor-management motions made between a document's introduction and its vote. Both readings have them `procedural` with no unit and `opens` yes, since the stretch of minutes since the vote before introduces a document (`The following resolution was picked up from the table: A Resolution authorizing the expenditure of $92,374.87` before a motion `adopted to go into Executive Session and reconvene at the call of the Chair`); row 93 so carries the number 1446-16 though it acts on no document, and the vote that adopted that resolution is not in the sample.
- Rows 72, 91 and 107 (rare). Resolutions of denial (`the motion to approve the application NOT adopted and the above resolution adopted.`): `adoption`, `passed`, by the operator's ruling.
- Rows 89 and 99 (rare, clip 951). Motions to amend, each with its number printed only after the vote (`to adopt the resolution as amended as follows: RESOLUTION NO. 515-16`; `to adopt the resolution as amended as follows: RESOLUTION NO. 570-16`): `amend`, `passed`, no number in the vote's own passage.
- Row 102 (rare, vote 9730, clip 446). A resolution first named in the motion to defer it, `declared the motion to defer the resolution adopted.`: read `defer`, `passed`, opening its own matter. This is part one's fourth kind of miss, read right on a meeting no one had read.
- Row 98 (rare, vote 2714, clip 1520). Two introductions before one vote, `The following ordinance was introduced by Councilmember Williams: ORDINANCE NO. 22-9` with no vote printed and then `The following resolution was introduced by Councilmember Smitherman: RESOLUTION NO. 141-22`: the reader gives 141-22, the document voted.

### What this does and does not show

On easy votes the mended reader is right 89 times in 90 on meetings never read, and its one miss leaves a number out. On the 17 harder votes it is right on a deferral named in its own motion, two amendments, three denials and four floor motions, among others, and wrong on three: two floor-management motions in words it does not know, which it leaves `unknown` and ties to the resolution under debate, and one single roll call for unanimous consent. None of the three is in the 90. The session changed no rule; the reserve class is spent.

## The rematch on the tuning meetings (part two, M6)

Every figure here is printed by `part-two/m6-scripts/04-figures.sh` into `part-two/m6-figures.txt`. Tuning meetings only (2010, 2016, 2022; 741 stored votes). The verdicts are the session's proposals; the operator's column of every keyed file is empty.

### How it was read

M5's sample (`tuning-sample-blind.md`, 200 rows: 140 proposed links by method, 60 votes proposed no link, 20 a year) was read blind against the minutes, the readings committed (`c74efc3`), and only then compared (`63906a0`). The reading was made by six reading sessions, one per batch of rows, that were shown the sheet, the meeting's items and the minutes and nothing of the matcher, its proposals or the keyed file; the conventions they read by are `m6-scripts/conventions.txt` and their batch files are in `m6-scripts/readings/`. After the mend a second sample was drawn with the key `tuning-links-2` (88 rows: 58 links, ten of each method and the eight of `text+order`; 30 votes with no link, ten a year), read blind by three more reading sessions, committed (`d3539e5`) and then compared. 37 of its 88 rows ask what a row of the first sample asked (the methods with few links leave little else to draw); 51 are new. Where the two readings met on the same question they gave the same answer on all 37.

On no differing row of either sample was the blind reading found to be the slip.

### The counts

The first sample, M5's proposals, and the mended matcher's proposals for the same 200 votes (`tuning-sample.tsv`, `tuning-sample-after.tsv`):

| | before the mend | after the mend |
|---|---|---|
| all rows right | 188 of 200 | 191 of 200 |
| proposed links right | 136 of 140 | 138 of 140 |
| `amount` | 29 of 30 | 31 of 31 |
| `case_number` | 30 of 30 | 30 of 30 |
| `cited_number` | 11 of 12 | 11 of 12 |
| `consent_section` | 30 of 30 | 30 of 30 |
| `text` | 28 of 30 | 28 of 29 |
| `text+order` | 8 of 8 | 8 of 8 |
| votes proposed no link, right | 52 of 60 | 53 of 60 |
| votes proposed no link that acted on an item | 8 of 60 | 7 of 60 |

The second sample, the mended matcher's proposals (`tuning-sample-2.tsv`): 83 of 88 rows right; proposed links 56 of 58 (`amount` 10 of 10, `case_number` 10 of 10, `cited_number` 9 of 10, `consent_section` 9 of 10, `text` 10 of 10, `text+order` 8 of 8); votes proposed no link 27 of 30 right, 3 that acted on an item. On its 51 rows that were no row of the first sample: links 27 of 28, votes with no link 21 of 23 right.

Against the bar (97% of all rows, 95% of each method of 20 rows or more, no more than 5% of the votes left without a link that acted on an item):

- All rows: 191 of 200 where 194 are asked; 83 of 88 where 86 are asked. Under the bar.
- Each method: every method of 20 rows or more meets it on the first sample (`text` 28 of 29, where 28 are asked). `cited_number` has 12 links in all of tuning and one of them is wrong in both samples (the same vote).
- Votes left without a link: 7 of 60 acted on an item where 3 are allowed; 3 of 30 where 1 is allowed. Under the bar.
- The links alone, which is what a reader of the site would see: 138 of 140 (98.6%) and 56 of 58 (96.6%).

So a proposed link is nearly always the right item; the shortfall is in votes the matcher declines to link.

### What was mended

Three rules of `vote_item_match.py`, each with a test committed failing first (`ead647d`, then the mend `bb69dc9`):

- An item the agenda prints `WITHDRAWN` (in capitals, in its title or text) is not taken by the consent agenda's vote and has no score by words; an amount, a case number or a cited number still names it. 29 of M5's 2,091 consent links went to such items, which the minutes list only under "The following items were withdrawn"; none was among the 30 sampled consent rows. Row 92's text link to an item whose whole text is `CONSENT ITEM 27. WITHDRAWN` is gone with it.
- An amount names an item when the item's words are over the floor, not only when it leads by words (row 103).
- Of the items a unit's amounts name, the one whose amount stands last in the unit is taken, since matters disposed of with no roll call are printed before the one the roll was called on (row 110). `amount+order` no longer arises.

The rematch with the mended matcher: 490 votes linked, 5 no item, 246 unlinked (M5: 493, 5, 243). Votes linked by method: `consent_section` 58, `amount` 175, `case_number` 59, `cited_number` 12, `text` 178, `text+order` 8. By year: 2010 112 linked, 2 no item, 113 unlinked of 227; 2016 227, 1, 85 of 313; 2022 151, 2, 48 of 201. Unlinked by reason: `no_candidate` 219, `two_or_more` 18, `no_items` 8, `no_consent_items` 1.

### Each kind of miss left

Row numbers are of the first sample unless marked `2:`.

- The true item's words are not the document's, so it stays under the floor of 0.5 (rows 64, 79, 173, 183; 2:50, 2:52 which is row 173 again, 2:62; six votes). A garbled agenda line, a table of figures, "nominating two members" against the members' names, "advanced expense accounts of city employees" against a list of names and sums. Scores 0.21 to 0.41. Not mended: on the 212 votes the two samples read, a floor of 0.45 gains no right link and adds a wrong one; 0.40 gains one and adds one; 0.30 gains none and adds two (`05-thresholds.py`).
- Two or three items alike within the lead of 0.15 (rows 49, 101, 115; three votes). The same applicant's two licences, three budget ordinances, a claims appropriation whose amount differs from the agenda's. Not mended: a lead of 0.10 loses two right links and adds two wrong; 0.05 loses three and adds two. Row 115's amounts differ ($425,396.42 in the minutes, $375,000.00 on the agenda) and the operator may hold it `cannot tell`.
- A text link to a short item of common words (row 74; one vote). A resolution of recognition from the floor linked at 0.520 to a one-line notice of a veto. One row, not mended.
- A consent item the consent vote did not adopt (2:8; one row). Item 27 of clip 1532 is marked `CONSENT`, and the minutes print it only later under "The following was read by the City Clerk:" with no vote. One row, not mended; the reading session noted that if that later reading is only the reading of a judgment the consent vote did adopt, the answer is `yes` and the link right.
- The reader's, not the matcher's (row 196, which is 2:75; one vote). The minutes print `RESOLUTION NO. 2813-16` straight after the declaration on the document before, with no introduction line; the reader does not see a document open, the vote stays in the earlier unit and takes its item. The reader was not changed. Rows 79 and 2:50 are partly of the same cause: a condolence resolution adopted with no roll call stands in the same unit.

Mending stopped on the plan's second condition: two kinds with two or more rows remain, and each mend measured for them cost as many or more right links than it gained.

### What this does and does not show

It shows the matcher on meetings its rules were written against, by one session's proposals over readings made by sessions it started; the operator's ruling is not in it. It does not show the matcher on unread meetings: no held_out or reserve meeting was read, and nothing here was run with `--class held_out`. The second sample shares 37 questions with the first, so its figure is of 51 new rows more than of 88.

## The final sample (part two, M8)

The one measurement of the rematch on meetings no one had read: 181 rows of the held_out class, 122 proposed links and 59 votes proposed no link, drawn by M7 with the rules fixed at `bdc3211`. This is the spend of the held_out class. The verdicts below are the M8 session's proposals; the operator's column of `part-two/final-sample.tsv` is empty and the ruling is the operator's. `part-two/final-sample.md` is the sheet to rule from (58,570 bytes: the rows not proposed `right` first, by kind of miss, then every row); `part-two/m8-figures.txt` is what `m8-scripts/settle.py` printed.

### How it was read

The two rule files had M7's sha256 (`51342220b319...`, `6dddd0c20f61...`). The conventions (`part-two/m8-scripts/conventions.txt`) were committed at `2e3ed15` before any row was read. Six reading sessions, each with one batch of meetings, a scratch directory of its own and one output file of its own, read the rows from the blind sheet, the minutes and, where the sheet's 300 characters of an item did not settle a row, the agenda's text; none was given the keyed file or any proposal. By program every row 1 to 181 has exactly one reading, each batch file holds only rows of its own meetings, and every quotation stands in the minutes of its meeting. The blind pair was committed at `585037e`; `compare-links` was run after that, once, and its output committed at `8219801`. Then each differing row was read against the minutes by the M8 session. No single reader saw all 181 rows.

### The proposed links, each beside its threshold

Right of read, as proposed (per method at least `ceil(0.95 n)`, overall at least `ceil(0.97 n)`):

| method | rows | right | wrong | cannot tell | threshold | as proposed |
|---|---|---|---|---|---|---|
| consent_section | 30 | 29 | 1 | 0 | 29 | holds |
| amount | 30 | 30 | 0 | 0 | 29 | holds |
| text | 30 | 27 | 1 | 2 | 29 | does not hold (29 of 30, and holds, were the two `cannot tell` ruled right) |
| case_number | 14 | 14 | 0 | 0 | 14 | too small to show 95%; no miss |
| cited_number | 6 | 6 | 0 | 0 | 6 | too small to show 95%; no miss |
| text+order | 12 | 12 | 0 | 0 | 12 | too small to show 95%; no miss |
| all links, as drawn | 122 | 118 | 2 | 2 | 119 | does not hold (120 of 122, and holds, were the two ruled right) |
| as drawn, without the consent agenda's | 92 | 89 | 1 | 2 | 90 | does not hold (91 of 92, and holds, were the two ruled right) |

Weighted by each method's share of the held_out proposals the sample was drawn from (1,415 links with clip 1572 left out: consent_section 1,188, amount 90, case_number 14, cited_number 6, text 105, text+order 12), against 97%: with the consent agenda's links 96.46%, does not hold (96.95% were the two ruled right, still under); without them (227 links) 95.37%, does not hold (98.46% were the two ruled right, holds). By the shares of all 1,450 held_out proposals the four figures are 96.44%, 96.95%, 95.26% and 98.42%. The weighted figure with the consent agenda's links rests on one row: the consent agenda's links are 84 in 100 of all proposed links, and one miss in thirty sampled puts the whole under 97% whatever the other methods do.

So, as proposed: `amount` and `consent_section` hold; `text` holds or not by the ruling on rows 40 and 73; the overall figure as drawn holds or not by the same two rows; the weighted overall figure with the consent agenda's links does not hold either way.

### The rows that are not right

Two links are proposed `wrong`. Row 5 (clip 474): the consent agenda's vote is given item 4, marked `CONSENT(ph)`, which the minutes defer after the last tally by a motion of its own ("be deferred to the regular meeting on Tuesday, August 10, 2010"); its words stand nowhere before the consent vote. Row 84 (clip 1003): Resolution No. 2433-16 from the floor, opposing statewide Amendment 14, is given item 23, a demolition at 14 Center Place S.W., by `text` (0.510 over 0.351); no item of the agenda holds the resolution.

Two links are held `cannot tell`, rows 40 and 73 (clip 949), the adoption and the motion for unanimous consent of one ordinance, so one link of one unit counted twice. The minutes adopt Ordinance No. 16-61, "$42,735,000 General Obligation Refunding Bonds, Series 2016-B"; the proposed item 57 prints "$23,990,000.00 General Obligation Refunding Bonds, Series 2016A [First Reading]". It is the only bond ordinance of the minutes and the only bond item of the agenda; the blind reading gave 57 with `unsure`, as the matcher does. The minutes do not say the two are one matter, and the session does not settle it for the matcher or against it.

### The votes proposed no link

Of the 59, 32 are right and 27 should have had a link, beside `floor(0.05 n)` = 2. By the operator's word of 2026-12-28 this figure does not decide the bar: it is the share of the unlinked votes that hand rulings, or a mended item side, would link. By year: 2 of 20 (2010), 13 of 20 (2016), 12 of 19 (2022). By the kind of miss:

- Like items of one series, within the lead, 12 rows (the proposal's reason is `two_or_more` on each): sixteen fund budget ordinances of clip 993 that differ in the fund's name alone (rows 16, 56, 67, 78, 103); nine quit deeds to the Salvation Army of clip 945 that differ by the City Account alone (52, 55, 60, 70, 75); two urban renewal plans of clip 1578 (59, 165). In each the minutes print the word that tells the items apart.
- The item file holds no text of the item, only a stub, 3 rows: items 21 and 46 of clip 474, whose text is `WITH 1 & 21` and the like (153, 25), and addendum item 60 of clip 1534, whose text is `GMB Basketball` (152). This is the item side's, not the matcher's.
- The copy holds no item row for the meeting (`no_items`), 12 of the 18 such rows: clips 954 (42, 57, 87) and 1541 (54, 58, 133, 150, 151, 158, 162, 163, 167). The readers found each matter in the agenda's own text by its `ITEM` number; row 133 is the consent agenda's vote of clip 1541. No program could link these until the two agendas have item rows. The other 6 rows of these meetings are resolutions from the floor.

Leaving out the 18 rows of the two meetings with no item rows, 15 of 41 should have had a link. The one vote proposed `no_item` (row 97, a motion to go into executive session) is right: no `no_item` row should have had a link.

### Where the blind reading was the slip

On no differing row was the blind reading wrong about the minutes. On row 133 the blind reading's `none` came from a gap in the M8 session's convention (one number cannot answer the consent agenda's vote of a meeting with no listed items); the comparison read it `right` and the session proposes `should link`. The committed blind table is unchanged.

### What this does and does not show

It shows that a link the matcher proposes on unread meetings is nearly always the right item (118 of 122, or 120 by the ruling on one bond ordinance), that both wrong links are of kinds the tuning reading did not mend (a consent item deferred after the consent vote; a floor resolution drawn to a short item by its words), and that the votes left without a link are far more often linkable than on tuning: nearly half of them, mostly series of like items in 2016 and two meetings whose agendas have no item rows. It does not show 95% for `case_number`, `cited_number` or `text+order`, which have 14, 6 and 12 rows. The 30 consent rows come from 17 consent votes and the weighted figure leans on them. The two meetings with no items were read against the agenda's text, a convention M6 did not use, so the unlinked figure is not like for like with M6's. Nothing was mended after this reading, and nothing can be measured blind on held_out again.

## What the pilot found, part two (M9)

Written by the M9 session of plan `birmingham-vote-linking-pilot-rematch` on 2026-12-29 (UTC; the evening of 2026-12-28 where the operator is, the day the plan's Decision Log gives the last ruling), from that plan's records and the files of `part-two/`. The session measured nothing and opened no row of a held meeting: every figure below is one that a milestone's "Observed" paragraph in the plan's Validation and Acceptance, a figures file of `part-two/`, a Surprises entry of the plan or an operator entry of its Decision Log already holds, and the source is named in brackets beside it. Every figure is the local copy's, for 2010, 2016 and 2022; none is production's, and nothing here was run on production. The operator's words are quoted as the plan's Decision Log records them, and nowhere else from memory.

### The outcome

**The bar is not met.** On the final sample, drawn from meetings no one had read, by the operator's column: proposed links 118 of 122 right, against the 119 the bar asks (`ceil(0.97 x 122)`); 2 wrong and 2 `cannot tell`, which count as not right. Per method: `consent_section` 29 of 30 and `amount` 30 of 30, each at or over the 29 asked; `text` 27 of 30, under 29; `case_number` 14 of 14, `cited_number` 6 of 6 and `text+order` 12 of 12, each with no miss and each too few rows to show 95%. The shortfall is one row overall and two for `text`. Of the 59 votes proposed no link, 27 should have had one. [Decision Log, the operator's entry after M8; `part-two/m8-figures.txt`.]

The directing session reported those proposals to the operator and asked whether they stand, with rows 40 and 73 counted as not right, and whether the pilot be closed on a bar that is missed and the next plan written around three fixes; the question is quoted whole in the Decision Log. The operator answered: "yes". The pilot closes on that outcome. By the plan ("If a measurement fails", after M8): no method is retuned against the final sample, both held classes are spent, and steps 2 to 4 do not start on this matcher without the operator's word. Nothing in the daily path calls the reader or the matcher, and no stored link was written by either.

### The mend of the reader (M1, M2)

Part one's reader scored 83 of 90 where 86 were asked, and the operator ruled that it be mended and measured again before the rematch. Two milestones mended it, tests first, on tuning minutes only.

- M1, the two kinds that state something false: a vote takes its role from its motion where the declaration says only that a document was adopted or not and the motion was something else; a vote with no document introduced before it is tied to the matter its motion names, to its own when no earlier vote holds that matter, and to the current matter when it names none. After M1 alone 17 of the 741 tuning readings changed in the five judged fields (unit 14, opens a document 9, role 5). [Plan, Surprises, M1; `part-two/m1-figures.txt`.]
- M2, the other kinds: the role is the motion's where the declaration names no kind; a motion to reconsider, and one to override a veto, is `reconsider`; `The following Resolution was introduced` and `The following item was picked up from the table:` open a document; a heading number followed by an underscore is read; a number printed after `as amended as follows:` is taken. With both mends 41 of the 741 tuning readings differ from part one's file: unit 21, number 18, opens a document 16, role 16; 15 of 2010, 23 of 2016, 3 of 2022. Roles over the 741, part one's file to the mended reader: `unknown` 9 to 0, `reconsider` 0 to 2, `amend` 9 to 13, `defer` 8 to 11, `procedural` 6 to 5, `unanimous_consent` 168 to 169, `adoption` 481 and `consent_block` 60 unchanged. [Plan, Surprises, M2; `part-two/m2-figures.txt`.]
- Against part one's sample of 120: the 103 rows the operator ruled right are unchanged (103 of 103); the 17 ruled wrong read as the M6 session of part one read them in every field they were ruled wrong for (17 of 17) and in all five fields for 16 of 17. The one is row 117, the override of a veto, which this plan's rule reads `reconsider` where the own reading says `procedural`; the role vocabulary has no value for an override. [`part-two/m2-figures.txt`; plan, Surprises, M2.]
- Over the held meetings, by count only: 17 readings of held_out changed and 6 of reserve. The plan's author had expected 14 for held_out; the difference of three was recorded and not pursued, because finding the votes would have meant opening a held line. [Plan, Surprises and Decision Log, M2.]
- The two test files held 299 cases after M2 (138 before M1), and the removal checks on `m1.json` and `m2.json` ended with every removal failing a test (104 of 104, 26 of 26). [Plan, "Observed by the M1 session", "Observed by the M2 session".]

The reader's rules were last changed at `b00f575` (M2) and fixed at `bdc3211` with sha256 `51342220b319...`. [Plan, Decision Log, M7.]

### The reader's second score, and the ruling (M3, M4)

The sample is 107 rows of the reserve class: 30 votes of each year and all 17 votes of reserve that are rare by part one's rule, from 27 of reserve's 31 meetings. By the draw's chance none of the 17 rare votes is among the 90: the reader gives those 90 the roles `adoption` 60, `unanimous_consent` 21 and `consent_block` 9 and nothing else, so the figure the gate is counted on is of easy votes, and the rare rows are reported beside it. [`part-two/m3-figures.txt`; plan, Surprises, M3 and M4.]

A session that had seen no value of the reader read all 107 rows against the minutes, committed its readings (`4a1f39d`), and only then compared: 102 rows the same in all five fields, 5 differing. As settled: the year stratum 89 of 90 right (2010 29 of 30, 2016 and 2022 30 of 30), the rare rows 14 of 17; four rows wrong (71, 90, 103, 104), by field `role` 3, `unit` 2, `number` 1, `opens_document` 0, `declared_result` 0. No declared result was read wrong in 107 rows. [Plan, "Observed by the M4 session"; "The reader's second sample (part two, M4)" above.]

The ruling. The directing session reported those proposals and recommended that they stand and the reader go forward unchanged, with one safeguard in the rematch: a vote whose role the reader leaves `unknown` gets no proposed link. It asked "Do the proposals stand, and may the reader go forward to the rematch with that safeguard?" The operator answered: "yes, continue with your rec". The directing session filled the `operator` column of `part-two/reserve-sample.tsv` from `proposed` on all 107 rows: 103 `right`, 4 `wrong`. The gate: 89 of the 90 rows of the year stratum are right in the operator's column, against 86. The reader was not changed after this measurement, and the reserve class is spent. [Decision Log, the operator's entry after M4.]

The kinds of miss the reader still has, none of them mended:

1. A floor-management motion in words the reader does not know (`to cut off debate`, `to challenge the ruling of the chair`) is left `unknown` and kept in the unit of the document under debate (rows 103 and 104, clip 989). [M4 section above.]
2. A heading whose number is printed between underscores (`ORDINANCE NO. _1896-G__`) gives no number (row 90, clip 493); it states nothing false. [M4 section above.]
3. A single roll call "for unanimous consent" on a motion worded as adoption is read `adoption`, `failed`, where the ordinance was held over for want of unanimous consent (row 71, clip 990). The motion's own words are on the reader's side, and the row was proposed wrong with that said. [M4 section above; plan, Decision Log, M4.]
4. A document printed straight after the declaration before, with no introduction line, is not seen to open: the vote stays in the earlier unit (clip 1008, `RESOLUTION NO. 2813-16`; row 196 of the first tuning sample, where it gave a wrong link). Found by M6, in the matcher's sample, not in the reader's. [Plan, Surprises, M6.]

### The matcher, and the rematch on the tuning meetings (M5, M6)

`propose_links` in `src/docket/analysis/vote_item_match.py` sets each unit's own words against the whole text of its meeting's items that are not headings, and proposes a link by a dollar amount with cents (`amount`), a planning case number (`case_number`), a cited resolution or ordinance number (`cited_number`) or the words (`text`), with agenda order choosing only among items a method left (`+order`); the consent agenda's vote takes the consent items no other unit took (`consent_section`); a procedural vote takes none; a vote of role `unknown` is left unlinked (`role_unknown`). It writes a file and opens no database. `docs/specs/votes.md`, "The passage-to-item matcher", states the rules.

The operator's line that binds it, of 2026-12-28, ruling on six votes of step 1's no-item file: "Deferrals and amendments directly change the ordinance—either its text or its timeline. They belong on the item's page. Speaking time and cutting off debate ... only govern how the meeting is run", and "floor-management motions shouldn't live alongside an ordinance's actual legislative history." [Decision Log, the operator's entry before M4.]

Over the 741 tuning votes, the matcher as M5 wrote it and as M6 mended it [plan, "Observed by the M5 session", "Observed by the M6 session"; `part-two/m5-figures.txt`, `m6-figures.txt`]:

                                  M5        after M6's mend
    proposed a link               493       490
    no item (procedural)          5         5
    unlinked                      243       246
    votes linked by method
      consent_section             58        58   (2,091 links, then 2,062)
      amount                      174       175
      case_number                 59        59
      cited_number                12        12
      text                        182       178
      text+order                  8         8
      the three other +order      0         0

M6 mended three rules, each with a test committed failing first: an item the agenda prints `WITHDRAWN` is not the consent vote's and has no score by words (29 of M5's consent links went to such items); an amount names an item whose words are over the floor, not only the item that leads; of the items a unit's amounts name, the one named last is taken. [Plan, Decision Log, M6.]

Two samples were read blind by reading sessions and committed before their keyed files. The first, 200 rows (140 links, 60 votes with no link), scored before and after the mend by program; the second, 88 rows drawn after the mend, shares 37 questions with the first, so it is a figure of 51 new rows more than of 88. As the operator's column now holds them [Decision Log, the operator's entry after M6; "The rematch on the tuning meetings (part two, M6)" above]:

                                              first sample,    first sample,    second
                                              before the mend  after the mend   sample
    all rows right                            188 of 200       191 of 200       83 of 88
      the bar asks                            194              194              86
    proposed links right                      136 of 140       138 of 140       56 of 58
    votes with no link that acted on an item  8 of 60          7 of 60          3 of 30

The tuning figures are under the bar as written, and the shortfall is on the side of the votes left without a link. The kinds of miss left on tuning: the true item's agenda words are not the document's, so it stays under the floor (six votes); two or three like items within the lead (three); a text link to a short item of common words at 0.520 (one); a consent item the minutes print only as read later (one); and the reader's own (one, kind 4 above). No floor from 0.30 to 0.45 and no lead of 0.10 or 0.05 gained more right links than the wrong ones it added on the 212 votes the two samples read; a floor above 0.5 was not tried. [Plan, Surprises, M6; `m6-figures.txt` under `05-thresholds.py`.]

The ruling. The directing session reported those figures and recommended going on to the final measurement "with the unlinked figure treated as the size of the hand-rulings queue, not as pass or fail". It asked: "Do the proposed verdicts on the tuning sample stand?" and "May I fix the rules as they are and spend the held-out quarter on the final measurement, with links held to 97% overall and 95% per method, and the unlinked figure reported as the rulings queue?" The operator answered: "with your rec". So for the final sample the thresholds on proposed links stood, and the count of unlinked rows that should have had a link is recorded beside its threshold and does not decide the bar; a `no_item` row that should have had a link is counted apart. [Decision Log, the operator's entry after M6.]

### The three years, by the fixed rules (M7)

The rules were fixed at `bdc3211` (`vote_item_match.py` sha256 `6dddd0c20f61...`) and `rematch` was run over every paired vote of the three years; for held_out and reserve the session read counts only. [Plan, "Observed by the M7 session"; `part-two/m7-figures.txt`.]

                     votes    proposed a link   no item   unlinked
    tuning           741      490               5         246
    held_out         396      261               2         133
    reserve          333      235               4         94
    all              1,470    986               11        473
    2010             367      197               2         168
    2016             663      451               5         207
    2022             440      338               4         98

The 986 votes carry 5,599 proposed links: `consent_section` 4,731, `amount` 337, `case_number` 96, `cited_number` 26, `text` 386, `text+order` 23; `amount+order`, `case_number+order` and `cited_number+order` none in any class. The 11 `no_item` votes are all `procedural`.

The 473 votes left unlinked are what the three years would leave for hand rulings, and why, by the matcher's reason: `no_candidate` 369, `two_or_more` 65, `no_items` (the meeting has no item line in the copy) 36, `role_unknown` 2, `no_consent_items` 1. By year: 2010 `no_candidate` 155, `two_or_more` 12, `no_consent_items` 1; 2016 `no_candidate` 140, `two_or_more` 44, `no_items` 21, `role_unknown` 2; 2022 `no_candidate` 74, `no_items` 15, `two_or_more` 9. The `role_unknown` safeguard fired on 2 votes, both of reserve and of 2016, the only time it acted on minutes not built for a test; tuning and held_out have no vote of role `unknown`.

Against the stored active links of the copy (after step 1's hide): of the 5,599 proposed links 5,016 agree with a stored link, 145 differ and 438 are new; 960 of the 6,095 stored links are ones the rematch would not propose (233, 323 and 404 by year). Of the 615 votes with a stored active link 67 are proposed none; of the 855 with none, 438 are proposed one. [Plan, Surprises, M7.]

The 81 stored votes of the three years that are not paired with a passage (the 78 of the four twin meetings and 3 not found in their minutes) are in none of these figures. [Plan, Surprises, the author's count.]

### The final sample, and the ruling on the bar (M8)

181 rows of the held_out class, clip 1572 left out: 122 proposed links and 59 votes proposed no link, from all 30 meetings. Six reading sessions that had seen no proposal read every row once, blind; the blind pair was committed (`585037e`) before `compare-links` was run (`8219801`); the M8 session then read the 28 differing rows and the four whose blind note says `unsure` against the minutes. [Plan, "Observed by the M8 session".]

By the operator's column, which the directing session filled from `proposed` on all 181 rows after the operator's "yes" [Decision Log, the operator's entry after M8; `part-two/m8-figures.txt`]:

| method | rows | right | wrong | cannot tell | asked | |
|---|---|---|---|---|---|---|
| `consent_section` | 30 | 29 | 1 | 0 | 29 | at the threshold |
| `amount` | 30 | 30 | 0 | 0 | 29 | over |
| `text` | 30 | 27 | 1 | 2 | 29 | under |
| `case_number` | 14 | 14 | 0 | 0 | | too few rows to show 95%; no miss |
| `cited_number` | 6 | 6 | 0 | 0 | | too few rows to show 95%; no miss |
| `text+order` | 12 | 12 | 0 | 0 | | too few rows to show 95%; no miss |
| all links, as drawn | 122 | 118 | 2 | 2 | 119 | under |

Weighted by each method's share of the 1,415 held_out links the sample was drawn from, the figure is 96.46% with the consent agenda's links and 95.37% without them, each under 97%; the consent agenda's links are 1,188 of the 1,415, so one miss in the 30 sampled puts the whole under 97% whatever the other methods score. [`m8-figures.txt`; plan, Surprises, M8.]

The four links that are not right:

- Row 5 (clip 474), `consent_section`, wrong: an item marked `CONSENT(ph)` that the minutes defer by a motion of its own after the last tally, with no roll call, is given to the consent agenda's vote. M6's mend took out items the agenda prints `WITHDRAWN`; a deferral is printed only in the minutes.
- Row 84 (clip 1003), `text`, wrong: Resolution No. 2433-16, a resolution from the floor that no item of the agenda holds, is given item 23, a demolition, at a score of 0.510 over 0.351, just over the floor of 0.5.
- Rows 40 and 73 (clip 949), `text`, `cannot tell`: the adoption and the motion for unanimous consent of one ordinance, so one link counted twice. The minutes adopt Ordinance No. 16-61, "$42,735,000 General Obligation Refunding Bonds, Series 2016-B"; the proposed item 57 prints "$23,990,000.00 General Obligation Refunding Bonds, Series 2016A". It is the only bond ordinance of the minutes and the only bond item of the agenda, and the minutes do not say the two are one matter. The operator's entry: "a row that cannot be settled is not right, as the plan has it for every sample."

[`part-two/final-sample.md`; "The final sample (part two, M8)" above.]

The votes proposed no link: of 59, 32 are right and 27 should have had a link (2 of 20 for 2010, 13 of 20 for 2016, 12 of 19 for 2022), beside a threshold of 2 that, by the operator's word after M6, does not decide the bar. The one vote proposed `no_item` is right. By kind, the 27 [`m8-figures.txt`, `by kind` and `by reason`]:

- 12 are like items of one series, which the matcher leaves `two_or_more`: sixteen fund budget ordinances of clip 993 that differ in the fund's name alone, nine quit deeds of clip 945 that differ by the City Account alone, two urban renewal plans of clip 1578. The minutes print the word that tells them apart. 13 of the 14 sampled `two_or_more` rows should have linked (the thirteenth is a stub, below).
- 12 are votes of the two sampled meetings whose agendas have no item row in the copy (`no_items`; clips 954 and 1541), 12 of the 18 such rows. The readers found each matter in the agenda's own text. No program could link them until those meetings have stored items.
- 3 are items whose text in the item file is a stub (`WITH 1 & 21`, `GMB Basketball`).

These two figures are not like for like with tuning's (7 of 60 and 3 of 30). M8's convention answered the rows of a meeting with no item rows from the agenda's text; M6's answered such rows `none`. Leaving out the 18 rows of the two meetings, 15 of 41 should have had a link. [Plan, Decision Log, M8, the conventions; `m8-figures.txt`.]

### What was not measured

Said plainly, so that nothing above is read for more than it holds.

- Nothing on production, and no year but 2010, 2016 and 2022. The local copy is production as exported on 2026-12-28 with part one's changes.
- The bar at the size the outline states it. `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md` ("Done when") speaks of "a held-out sample of 300 links, not used for tuning, spread across years and methods" and of a sample of 100 "no item" and unlinked votes; the pilot's final sample is 122 links and 59 votes of three years, with the thresholds scaled to what was read.
- 95% for `case_number`, `cited_number` and `text+order`: the final sample holds all of held_out's links of each (14, 6 and 12), with no miss, and fewer than 20 rows cannot show 95%.
- `amount+order`, `case_number+order` and `cited_number+order`: no link of any of the three exists in any class, so none was ever read.
- The `role_unknown` safeguard on real minutes: it fired on 2 reserve votes, and no session read those two proposals. The reserve proposals file (235 votes linked, 1,655 links) was never opened by eye: reserve was spent on the reader, and its proposed links are unread. Whether the two votes are rows 103 and 104 of the reader's sample was not checked.
- The agreement the final figure rests on. The 153 rows that `compare-links` read the same were each read by one blind reading session, and only the four of them with `unsure` in their note were read again; a blind reader's slip that agrees with the matcher's would not show. No single reader saw all 181 rows, so a convention read differently by two batches would not show either. The tuning samples have the same weakness. [Plan, Decision Log, M6 and M8.]
- The operator's own reading of the rows of part two. The three rulings were given in words on the directing session's reports, and the `operator` column of each keyed file was filled from `proposed` by the directing session; no `operator_note` differs from a proposal. [Decision Log, the three operator entries.]
- A reader mended after its second measurement. The four kinds of miss above stand unmended, and with reserve and held_out both spent nothing can be measured blind on the three years again.
- The three votes by which the committed reader and the author's trial differ over held_out (17 changed readings against 14).
- Whether the 960 stored links the rematch would not propose, or the 145 where it names another item, are right or wrong; only the rows that fell in a sample were read.
- How many of the 473 unlinked votes hand rulings would link: the share was read on samples of tuning and of held_out under two conventions, and never on reserve.
- A stricter test for `text`, a rule for like items of one series, or a floor above 0.5: none was built, so none was measured. M6 tried a second look among like items on a scratch copy, which settled one row and lost two right links; that trial was not kept and is no evidence.
- Clip 1572 (held_out, left out of the sample because part one's author had seen its agenda's head): its 30 consent links and 5 text links were not sampled.
- The four twin meetings (78 votes) and the 3 stored votes not found in their minutes: read by no command.
- 2010's number-only item text (`D272`): not verified by this plan.

## What steps 2, 3 and 4 inherit

Written by the same session from the same records. The steps are those of `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`: 2, every agenda item its full text; 3, every vote its own passage and reading; 4, the rematch; 5, hand rulings for what is left. None is planned, and by the plan none starts on this matcher without the operator's word.

### Before any rematch on production: three things, measured on years not yet read

The directing session recommended, in the words the Decision Log records, that the next plan "hold three things before any rematch on production: a rule for like items of one series, stored items for the meetings that have none, and a stricter test for links by words alone, measured on years not yet read". The operator answered "yes" on 2026-12-28. The three, with what the pilot measured of each:

1. **A rule for like items of one series.** The matcher leaves a unit `two_or_more` when two or more items are within the lead; in held_out's final sample 12 of the 27 unlinked votes that should have linked are of this kind, series the minutes tell apart by one word (the fund's name, the City Account, the plan's name). Over the three years 65 votes are `two_or_more` (18 tuning, 40 held_out, 7 reserve; 44 of them in 2016). On tuning the kind showed three times and a lead of 0.10 or 0.05 lost more than it gained. [`m8-figures.txt`; `m7-figures.txt`; `m6-figures.txt`.]
2. **Stored items for the meetings that have none.** 12 of the 27 are votes of two meetings with no item row in the copy (clips 954 and 1541), found by the readers in the agenda's own text. Over the three years 36 votes are `no_items` (8 tuning, 28 held_out, none in reserve). Part one names the five council meetings of the three years with no stored item (clips 460; 954, 985, 988; 1541) and that the existing script skips such a meeting. The 12 were counted by M8's convention (answered from the agenda's text) and M6's convention answered such rows `none`, so held_out's 27 of 59 and tuning's 7 of 60 are not like for like. This one is step 2's. [`m8-figures.txt`; plan, Decision Log, M8; "Meetings skipped, and why" above.]
3. **A stricter test for links by words alone.** `text` is the one method that fell under its threshold, 27 of 30. Row 84 is a resolution from the floor linked at 0.510 where the floor is 0.5; the first tuning sample's row 74 is the same kind at 0.520. Rows 40 and 73 are the bond ordinance, where the words and the uniqueness speak for the link and the amount and the series against it. M6 measured floors below 0.5 and found none that gained; nothing above 0.5, and no second sign for a text link (an amount that must not contradict, a floor resolution recognised as such), was tried. [`final-sample.md`; `tuning-sample.md`; `m6-figures.txt`.]

"Years not yet read" binds the measurement: 2010, 2016 and 2022 have no unread class left for the matcher (held_out is spent on the final sample, reserve on the reader, and reserve's passages have been read though its proposals have not), so a new measurement draws its held classes from other years, by the class rule of decision `0165`.

What that measurement should not repeat: each agreed row resting on one blind reader; three methods with too few rows to show 95%; and two conventions for the rows of a meeting with no stored items.

### For step 2 (the item side)

- What the methods that worked read from an item: the whole description (never the title's first line), in which `amount` wants dollar amounts with cents and `case_number` the planning case numbers (`ZAC2016-00012`, `SUB2010-00031`); `cited_number` the earlier resolution or ordinance an item cites. The agenda prints no item's own number. [Plan, Surprises, the author's and M5's; `src/docket/analysis/vote_item_match.py`.]
- Merge groups: rows of one printed number are one item, and the matcher joins their texts and names the first row. The item files carry `printed_number` for it. Whatever step 2 stores must let a reader of the rows do the same, or merge them first.
- The consent mark is not in the section. The item file's `section` never says consent; a consent item is one whose marker prints `CONSENT` or whose `is_consent` is true, and the matcher takes both, because they disagree on 14 of the 3,641 tuning rows (9 with the flag alone, 5 with the marker alone). [Plan, Surprises and Decision Log, M5; `m5-figures.txt`.]
- What the agenda prints and the minutes undo. An item printed `WITHDRAWN` is left out of the consent vote (M6). An item marked consent that the minutes defer by its own motion, or print only as read later, is not known from the item side at all (final sample row 5; second tuning sample row 8). Items marked consent that the minutes vote by a roll call of their own are common; the matcher lets such a unit take the item and the consent vote then does not (of the 355 tuning units linked by a method other than `consent_section`, 56 are linked to an item the agenda marks consent). [Plan, Surprises, M5, M6, M8.]
- Rows that hold no text the matcher can use: a clerk's note in place of the item (`WITH 1 & 21`), an addendum item stored by a name alone (`GMB Basketball`), items the item file holds and the agenda's text does not (addenda of clips 993, 996, 998, 1519, 1523, 1542; clip 986, whose file lists the same advance accounts as items 50 and 63). Three of the 27 are of this kind; on tuning the "true item under the floor" kind (six votes) is partly garbled or tabular agenda text. [Plan, Surprises, M6 and M8.]
- Meetings with no stored items: item 2 of the three things above.
- **Still owed, the operator's 2010 verification.** In 2010 nine rows in ten were given their text on the marker's number alone, and the operator asked that this be verified before step 2 runs on the early years (`D272`; "How far 2010's `matched_number_only` rows can be trusted" above). This plan did not verify it. What part two adds is only this, and it is not a verification: 2010 is the year with the largest share of its votes left unlinked, 168 of 367, against 207 of 663 for 2016 and 98 of 440 for 2022, and nobody read why by year. [`m7-figures.txt`.]

### For step 3 (the vote side)

- The reader's rules as mended are `docs/specs/votes.md`, "The reader of a vote's own passage", and decisions `0166` and `0168`; the module's docstring states each in the order applied. Its second measurement: 89 of 90 by the operator's column on easy votes, 14 of 17 on the rare ones.
- The four kinds of miss left, listed under "The reader's second score" above: a floor motion in words it does not know; a number between underscores; a single roll call for unanimous consent on a motion worded as adoption; a document printed with no introduction line. The first is closed in the matcher by the `role_unknown` safeguard and not in the reader. They are row `D277`.
- The role vocabulary's gap: migration 053's `votes.vote_role` has no value for a motion to override a veto, and the reader says `reconsider` (the plan's Open question 2, on which the operator did not rule; the default stands). A new value is a migration and is step 3's to weigh.
- A procedural vote that stands between a document's introduction and its vote is read `opens` yes and carries the document's number though it acts on no document (reserve sample rows 93 and 101). A step that stores `number` must not give such a vote the document's number. [M4 section above.]
- The recovered numbers (`D273`): each line of the proposed-links files carries the vote's `number` as the reader gives it, so they came through part two; nothing stores them.
- The 32 stored results that are not the declared ones (`D270`): its trigger, the reader passing its second measurement, was met on 2026-12-28. The declared result was read right in all 107 rows of the second sample, as in all 120 of the first. The correction is a plan of its own, by the operator's word, and not this pilot's.
- The operator's line on which votes take an item (decision `0169`) binds what a reading means downstream: `procedural` takes none; `amend`, `defer` and `reconsider` take their document's item.
- Unchanged from part one and still owed: the three services that find a vote by its stored `raw_text`, the bytes, the eleven rows the votes re-read has not rewritten ("For steps 2 and 3" above).

### For step 4 (the rematch)

- The methods and what was measured of each. Only the last column is on meetings no one had read.

  | method | tuning, first sample after the mend | tuning, second sample | held_out, final sample |
  |---|---|---|---|
  | `consent_section` | 30 of 30 | 9 of 10 | 29 of 30 |
  | `amount` | 31 of 31 | 10 of 10 | 30 of 30 |
  | `case_number` | 30 of 30 | 10 of 10 | 14 of 14 |
  | `cited_number` | 11 of 12 | 9 of 10 | 6 of 6 |
  | `text` | 28 of 29 | 10 of 10 | 27 of 30 |
  | `text+order` | 8 of 8 | 8 of 8 | 12 of 12 |
  | all links | 138 of 140 | 56 of 58 | 118 of 122 |

  [`m6-figures.txt`; `m8-figures.txt`; Decision Log, the operator's entries after M6 and M8.]
- Which stay off. `text` was under 95% on the final sample (27 of 30). `case_number`, `cited_number` and `text+order` had no miss in the final sample, on 14, 6 and 12 rows, and could not show 95%; the plan's default (Open question 5, on which the operator did not rule) is that a method too small to show 95% stays off in step 4. `consent_section` (29 of 30) and `amount` (30 of 30) each met 95% alone where the whole did not meet 97%; the plan reports that "for the operator to weigh" and proposes nothing. Nothing is on: the matcher runs nowhere but in the pilot's command.
- The consent miss: an item deferred by its own motion after the consent vote, with no roll call, is still given to the consent vote. Because `consent_section` is 84 in 100 of all proposed links, its one miss in thirty decides the weighted figure.
- The `role_unknown` safeguard stays: a vote whose role the reader leaves `unknown` is proposed no link whatever unit it has. It fired on 2 reserve votes.
- The shape of the proposed-links file (`rematch`, one JSON line per stored paired vote; `PROPOSED_FIELDS` in `src/docket/services/vote_pilot.py`): `vote_id`, `clip`, `meeting_date`, `class`, `index`, `unit`, `unit_vote_id` (the unit's opening vote), `role` and `number` as `rematch` read them, `proposal` (`link`, `no_item`, `unlinked`), `item_ids` (many for a consent vote; the first row of a merge group), `other_rows` (the rest of the group), `method`, `evidence` (the tokens or scores that decided it), `reason` (for `no_item` and `unlinked`) and `stored_item_ids` (the stored active links). The three files are `$RUN/out2/proposed-links-<class>.jsonl` (741, 396 and 333 lines), outside the repository. [Plan, Plan of Work M5 and "Observed by the M7 session".]
- The unlinked votes are the hand-rulings queue of step 5: 473 of 1,470 on the three years. The operator had said of the bar "more rulings in 5 should be fine" (Decision Log, the entry after M6, Rationale).
- Stored links. The rematch agrees with 5,016 stored links, differs on 145 and would not propose 960; what step 4 does with a stored link it would not propose is not decided anywhere, and the text tiers that made many of them are off before 2024 (`D275`).
- **The twins first.** The four twin meetings of the three years were left out of every file. The operator's ruling of 2026-12-28 on that, from `operator-rulings-2026-12-28.md`: "a deduplication and cleanup plan is required before Steps 4–5 run in production" (`D263`).
- The standing rows: `D270` (the 32 stored results), `D272` (2010's number-only text), `D273` (the recovered numbers), and the new `D276` (the three things), `D277` (the reader's misses), `D278` (the item side) and `D279` (three stale removals of `m1.json`).

### The copy, the run directory and the plan

The copy `docket_pilot_votes` and the run directory `/home/thinkdarrell/docket-pub-runs/vote-pilot` are as M8 left them; M9 opened neither. They are dropped or kept at the operator's word, by the directing session and not by a milestone session (`D269`). The plan file stayed in `plans/active/` until its closing retrospective was written on 2027-01-01 (UTC); it is `plans/completed/birmingham-vote-linking-pilot.md`, and part two's is `plans/completed/birmingham-vote-linking-pilot-rematch.md`.
