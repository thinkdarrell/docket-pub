# The vote-linking pilot, part one: research record

Evidence gathered by plan `birmingham-vote-linking-pilot` (`plans/active/birmingham-vote-linking-pilot.md`). Not current behaviour: a dated record of what commands printed. Each milestone of the plan adds a section.

## What the pilot is

docket.pub files each Birmingham City Council vote under the agenda item it was on, and a reading of production on 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/`) found 3,983 of 10,520 votes with no item and about half of a sample of the links wrong. The agreed outline mends that in six steps. The pilot takes three years, 2022, 2016 and 2010, through steps 2 to 4 (the agenda items' full text, each vote's own passage, the rematch) before any of them is built for sixteen years. Part one, this plan, reads both sides in full on a local copy and writes nothing to production.

## Where things are

- The copy: the database `docket_pilot_votes` on the operator's machine (the Legion, WSL), loaded on 2026-12-28 from a read-only export of production made at 2026-12-28T11:06:22Z: 268 meetings, 9,754 agenda items, 1,551 votes, 12,322 member rows, 6,914 links. Its address is printed by `venv/bin/python scripts/pilot_snapshot.py url --run /home/thinkdarrell/docket-pub-runs/vote-pilot` and by nothing else.
- The run directory, `$RUN` below: `/home/thinkdarrell/docket-pub-runs/vote-pilot`, outside the repository. `snapshot/` holds the export, `agendas/` the agenda PDF and its text for 156 council meetings (`<clip>.pdf`, `<clip>.txt`), `minutes/` the minutes text of 126 meetings, `out/` every command's output and the larger files, `m2-scripts/` the script files M2 ran.
- Each meeting's class (`held_out`, `reserve`, `tuning`): `scripts/pilot_snapshot.py meetings --run $RUN`, saved as `$RUN/out/meetings.txt`. No session reads the rows of a `held_out` or `reserve` meeting.
- In this directory: `counts-p1-p5.sql` and `.txt` (production, read-only, before M1); for M2, `hide-on-the-copy.txt`, `agenda-dry-run-<year>.txt`, `agenda-apply-<year>.txt` and `agenda-apply-<year>-second.txt`, `m2-figures.txt`, `unmatched-reading.md`, and `m2-scripts/` (copies of the script files, each of which begins with the plan's guard lines through `guard.sh`).
- For M3: `agenda-dry-run-2016-with-the-mend.txt`, `agenda-apply-2016.txt` and `agenda-apply-2016-second.txt`, `m3-figures.txt` (everything the M3 scripts printed, and the removal check's lines), and `m3-scripts/`. Under `$RUN/out/`: the dump `copy-before-m3.dump`, the plan file `agenda-plan-2016-with-the-mend.jsonl` and the applied file `agenda-applied-2016.jsonl`, the compared plan files `m3-compare/`, and the item files `items-tuning.jsonl` and `items-held.jsonl`. The held file and the plan files hold held meetings' rows and are not opened.
- For M5: `m5-figures.txt` (everything the M5 scripts printed, and the removal check's lines) and `m5-scripts/`. Under `$RUN/out/`: `passages-tuning.jsonl` (741 lines) and `passages-held.jsonl` (729 lines, not opened by any session), `passage-sample.tsv` and `passage-sample.md` (the reading sample of 120 votes, for M6, which copies them here once read), `m5-detect.txt` (the whole listing of `detect`, which names votes of held meetings and is counted, not read) and `m5-0<n>-*.txt`, each script's output.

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
