# The rows the agenda dry run did not match, read in the tuning meetings

Written by the M2 session of plan `birmingham-vote-linking-pilot` on 2026-12-28 (UTC), from the three plan files the dry run saved (`$RUN/out/agenda-plan-<year>.jsonl`, `$RUN` being `/home/thinkdarrell/docket-pub-runs/vote-pilot`) before anything was written to the copy. It says, for each year and each unmatched outcome, what the rows are, with two rows quoted. It is a reading by Claude; the operator has not read it.

## What was read, and how the held meetings were kept out

An unmatched row is a stored row whose title begins with an item marker and that the dry run could not pair with an item of the agenda PDF: `not_in_pdf` (the PDF has no item of that number), `addendum_bare` (a bare marker that says ADDENDUM; none in the three years), `text_differs` (the first 40 letters and digits of the PDF item's title are not in the stored text) and `tail_differs` (they are, and the two then part).

Only rows of meetings whose class is `tuning` were read. `m2-scripts/06-figures.py` reads each meeting line of a plan file, takes the clip id from the head of the line, computes the class with `meeting_class`, and writes the unmatched rows of tuning meetings alone to `$RUN/out/unmatched-tuning-<year>.jsonl`; of the held meetings (`held_out` and `reserve`) it prints counts and nothing else. Every row quoted or classified below came from those three tuning files, and the only agenda texts opened were those of tuning clips (`07-reading.py` asserts the class before it reads one). No plan-file line, item, vote or agenda text of a held meeting was opened by eye.

The tuning meetings hold 170 of the 326 unmatched rows:

    year   unmatched, all meetings   in tuning meetings   in held meetings
    2022   58                        19                   39
    2016   183                       101                  82
    2010   85                        50                   35

The plan asks for the first twenty rows of each outcome and year; that is 117 rows. The session sorted all 170 by cause with `m2-scripts/07-reading.py` (rules below), read by eye the first twenty of each outcome and year, and then every row of every cause but three that are plain on their face (an addendum item, a mis-decoded title, a bare clerk's note), of which it read the first twenty's share. The sorting is a script's; where the eye disagreed with it the rule was changed and the script run again (twice: the decoding rule first missed titles holding a byte Windows-1252 leaves undefined, and "different words" was split in three). The whole listing with three examples of each cause is `$RUN/out/unmatched-tuning-by-cause.txt`; the counts are in `m2-figures.txt`.

## The causes, with counts over all 170 tuning rows

    cause                                                              2022  2016  2010
    an addendum item the agenda PDF does not hold                        17    54     5
    a number above the PDF's last, no ADDENDUM word                       -     3     6
    the stored title is mis-decoded and agrees once decoded               -    37     -
    a marker and a clerk's note only, no item text                        -     -    25
    the clerk's correction or amendment of the item's words               1     1     7
    the item's text is in the PDF under another number                    -     1     2
    another body's agenda on the same clip                                -     5     -
    one or two characters differ, the rest agrees                         1     -     1
    same opening, then different words; different words (see below)       -     -     4
    total                                                                19   101    50

### `not_in_pdf`: 17 (2022), 57 (2016), 12 (2010)

An addendum item (76 of the 86). The council took up an item that was added after the agenda was printed; the clerk marked it on the video with the word ADDENDUM and a number above the PDF's last. The PDF the city serves is the agenda as printed and does not hold it. These rows keep the player's text, cut at about 255 characters.

    clip 1586, 2022-09-20, item 8845: "ITEM 38. ADDENDUM WITHDRAW / A Resolution authorizing the Mayor to execute for and as the act of said City, a management agreement with the Jazz Hall of Fame of Alabama, Inc., ..."
    clip 1009, 2016-12-13, item 29351: "ITEM 73. ADDENDUM / A Resolution approving the advanced expense accounts of city employees."

Several are the same addendum item marked two or three times (clip 1579: `ITEM 28 and 29.  ADDENDUM` on three rows, two of them bare).

A number above the PDF's last with no ADDENDUM word (9). The same thing without the word: an item added on the floor, or a bare marker for one.

    clip 1005, 2016-11-15, item 29709: "ITEM 73. NOT CALLED UP / A Resolution approving the lump sum bid of Chilton Contractors, Clanton, Alabama, in the amount of $3,744,957.24, ..."
    clip 457, 2010-04-20, item 51798: "ITEM 51. / A Resolution authorizing the Mayor to execute the First Amendment to the  Development Agreement with the Railroad Park Foundation ..."

The item's text is in the PDF under another number (1, clip 457, item 51794, `ITEM 49.`): the meeting of 2010-04-20 was held from a later agenda than the PDF the city serves; its 13 unmatched rows, the most of any tuning meeting of 2010, have among them items 49 to 52 and a run of `SHOULD READ` corrections.

### `text_differs`: 1 (2022), 21 (2016), 32 (2010)

A marker and a clerk's note only (25, all 2010). In 2010 the clerk typed only the marker on the video for most items, and a note where there was one. A bare marker is matched by its number; a marker with a note is compared as text with the PDF item and fails. The agenda's item of that number is very likely the row's item.

    clip 488, 2010-11-02, item 50129: "CONSENT ITEM 36. ALONG WITH 37"
    clip 483, 2010-09-28, item 50420: "CONSENT(ph) ITEM 13. WITHDRAWN"

The stored title is mis-decoded (15 of 2016's 21). The stored text holds `â€œ`, `â€` and `Â§` where the agenda prints a curly quotation mark or a section sign: UTF-8 bytes that were read as Windows-1252 when the row was stored. The rule reduces both texts to letters and digits, `â` and `Â` are letters, and the texts part at the first such sign. Decoded, each of the 15 agrees with its PDF item (the script decodes the stored title and asks the repository's own comparison again).

    clip 936, 2016-01-12, item 33016: stored "ITEM 9. / An Ordinance â€œTO FURTHER AMEND THE GENERAL FUND BUDGETâ€ for the fiscal year ending June 30, 2016, by appropriating $123,500.00 ..." against the PDF's "An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2016, by appropriating $123,500.00 ..."
    clip 1010, 2016-12-20, item 29280: stored "P  ITEM 13. / An Ordinance to amend Title 2, â€œGeneral Government,â€ Chapter 2, â€œCouncil,â€ ..." against "An Ordinance to amend Title 2, “General Government,” Chapter 2, “Council,” ..."

Another body's agenda on the same clip (5, clip 1007, 2016-11-29). The council sat that day as the board of the Emergency Management Communication District as well; the clerk marked that board's five items `Item 1 - ` to `Item 5 - `, the marker rule reads `Item 1` as a marker, and each row is compared with the council agenda's item of the same number.

    item 29529: "Item 1 - Approval of Birmingham ECD Tax ID / Resolution of the Board of Commissioners Birmingham Emergency Management Communication District ..." against the council's item 1, "An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2016-00018) ..."
    item 29531: "Item 3 - Approval of Tyler Contract ..." against "A Resolution authorizing the abatement of the nuisances existing on the following properties ..."

The clerk's correction or amendment (1 in 2022, 4 in 2010). The stored text is the item as corrected or amended on the floor, and its opening words are not the agenda's.

    clip 457, 2010-04-20, item 51779: "ITEM 47 .  SHOULD READ / A Resolution APPROVING PAYMENT TO Daktronics, in the amount of $265,660.00, ..." against "A Resolution accepting the lump sum bid of Daktronics, in the amount of $265,660.00, ..."
    clip 1532, 2022-03-22, item 10461: "CONSENT ITEM 51. / Resolution amending Resolution No. 1562-21, ..." against "A Resolution amending Resolution No. 1562-21, ..." (the clerk dropped the article; the first 40 characters then differ)

The item's text is in the PDF under another number (1 in 2016, 1 in 2010), and different words under the same number (2, 2010; both are the clerk's own rewriting with no note word, clip 451 item 52060 and clip 448 item 52220).

    clip 944, 2016-02-23, item 32652: "ITEM 22 APPROVED PRIOR TO ITEM 17- LIBRARY BOARD APPOINTMENT / P ITEM 17. / An Ordinance amending Ordinance No. 16-25 ..." (one row carrying two markers; the first is read)
    clip 448, 2010-02-16, item 52220: "ITEM 18.  A Resolution finding that the "CURRENT REQUESTS IN THE AMOUNT OF $34, 512.24 FOR" expenditure of funds ..." against "A Resolution finding that the expenditure of funds ..."

### `tail_differs`: 1 (2022), 23 (2016), 6 (2010)

The stored title is mis-decoded (22 of 2016's 23). As above, with the sign after the fortieth character.

    clip 1010, 2016-12-20, item 29209: stored "... from Love Your Block pursuant to Â§11-47-19, Code of Alabama, 1975 ..." against "... from Love Your Block pursuant to §11-47-19, Code of Alabama ..."
    clip 1010, 2016-12-20, item 29278: stored "... according to the NE Â¼ OF N..." against "... according to the NE ¼ OF NE ¼ OF SEC 21 ..."

The clerk's correction (1 in 2016, 3 in 2010 by the script's note words), one or two characters that differ (1 in 2022, 1 in 2010), and the same opening followed by different words (2, 2010). By eye the script's line between these is loose in 2010's six rows: two of its three "corrections" are one item marked twice as `ITEM 36 AFTER RECONSIDERATION`, whose text is another budget ordinance than the PDF's item 36 (quoted below); its one "character" row is a `SHOULD READ` correction of an amount ($6,410.00 for the agenda's $6,419.00, clip 457 item 51763); and its two rows of "different words" are amendments the clerk typed in capitals with no note word (clip 457 item 51797, `cost AND BENEFIT reductions`; clip 453 item 51980, `in AN amount NOT TO EXCEED $9,900.00`). So of the six, four are the clerk's correction or amendment and two are a different item under the same number.

    clip 943, 2016-02-16, item 32701: "CONSENT ITEM 30. [CORRECTION] / A Resolution accepting and approving the bid of MCKESSON Medical Surgical, Inc., ..." against "... the bid of Medical Surgical, Inc., ..."
    clip 1582, 2022-09-06, item 8975: "... a Deed Addendum to Land Use for the East Lake Park and Amusement Co. ..." against the PDF's "... for the Eat Lake Park ..." (the agenda's own misprint)
    clip 488, 2010-11-02, items 50136 and 50137: "ITEM 36 AFTER RECONSIDERATION / An Ordinance to FURTHER AMEND THE GENERAL FUND BUDGET ... by transferring $10,000,000.00 from Fund Balance ..." against the PDF's item 36, "... by transferring $918,000.00 from Fund Balance ..." (two budget ordinances that open alike; the clerk's number and the PDF's are not the same item)

## What the reading says of the rule

Three of the causes are rows the agenda's text could be given to with a small, checkable rule, and one is a row the rule should not have read as an item:

- the mis-decoded titles (37 of 2016's 101 tuning rows; 42 of the year's 183 by count over every meeting, 27 `tail_differs` and 15 `text_differs`; none in 2010 or 2022). Without those 42 the year's unmatched share is 141 of 3,310, 4.26%, under the stop; with them it is 5.53% and the year stops. 123 stored titles of 2016, in 47 meetings, hold the signs, headings among them (`MINUTES NOT READY:  August #, # â€“ December #, #`, its digits masked by the script that listed it).
- the marker with a clerk's note in 2010 (25 of 50), which a number match would take as it takes the bare markers beside them.
- the clerk's correction (9), where the agenda's text is the item before the correction and the stored text is the truth of what was voted.
- another body's items (5), which no council agenda holds.

The rest, 85 of 170, are items the printed agenda does not hold (addenda and floor items) and stay without full text whatever the rule; their text is in the minutes or in an addendum document the pilot did not fetch.

## The meetings the dry run skipped

Eleven of the 158 council meetings, by the dry-run listings. The six of class `tuning` were opened; of the five held meetings only the listing's own line is known.

`no marker found in the text` (4, all tuning): clips 465 (2010-06-02), 972 (2016-05-25), 1551 (2022-06-06) and 1557 (2022-06-16). Each is a special meeting for the budget hearing; its agenda is a page of six to eighteen lines with no item (`SPECIAL ADJOURNED MEETING OF THE COUNCIL / ... / INVOCATION / ROLL CALL / PUBLIC HEARING ON THE PROPOSED 2022-2023 FISCAL YEAR CITY BUDGET / ADJOURNMENT`), its three to six stored rows are all headings, and it holds no vote. Nothing is lost.

`no stored items` (5: tuning 985 and 988; held 954, 1541 and 460). Clip 985 (2016-06-28, a regular meeting held at Loveman Village) has an agenda of 69 items that the parser reads, no stored row, and 9 minutes votes. Clip 988 (2016-07-26) was cancelled (`Regular City Council Meeting- Cancelled (All Items will appear on the next scheduled meeting 8/2/16)`): an agenda of 83 items, no stored row, no vote. By count, the three council meetings with no stored item that hold votes are clips 985, 954 and 1541, with 9, 14 and 15 votes: 38 votes, the `source missing` of the check.

`no agenda` (2, held: clips 1563 and 1627 of 2022): no agenda link, no stored item, no vote (the listing of `scripts/pilot_snapshot.py meetings`).
