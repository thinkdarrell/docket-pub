# Twins: which meeting of each pair holds another day's minutes (plan birmingham-vote-rulings, M4)

Read on 2027-01-01 between 19:07 and 19:11 UTC by a reader session that opened only the ten cached minutes texts, `/home/user/docket-pub-runs/vote-links/cache/minutes/minutes-<clip>.txt` (the PDFs beside them were hashed, not opened), and the clip listing `granicus-listing-2027-01-01.json` for each clip's stored date and minutes URL.

This is a proposal for the operator. The only apply is the operator's `scripts/reread_minutes_votes.py remove --clip <clip>` (`docs/runbooks/birmingham-votes-reread.md`: first as a dry run, then with `--apply --save <file>`). Until the operator acts, the ten clips stay out of every apply (`--hold-clips` of the rematch; the rulings `apply` refuses a line of one of them).

This reading read no vote against any agenda item, names no agenda item, and opened no agenda file: it is about dates and identity only, so that it spends no held-out meeting for the link measurement. "Prints" below means what the text of the minutes says; "stored" means the meeting date the listing (and production) gives the clip.

## Pair 1: clips 953 (stored 2016-04-19) and 952 (stored 2016-04-12)

1. Heading: both texts print `REGULAR MEETING OF THE COUNCIL / OF THE CITY OF BIRMINGHAM / April 12, 2016 at 9:30 A.M.` and `Birmingham on April 12, 2016 at 9:30 a.m., in regular meeting.` (lines 3 and 6).
2. Roll call: `Present on Roll Call: Council President Austin (Arrived as herein indicated)`, then Abbott, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson. First three resolutions: `RESOLUTION NO. 572-16` (line 23), `RESOLUTION NO. 573-16` (30), `RESOLUTION NO. 574-16` (36).
3. Identity: byte-identical texts, 93,895 bytes each, md5 `8e034da46676f1ba7aa3e8d70800d7b6`; the two PDFs are byte-identical too (438,556 bytes). Two minutes URLs (clip_id=953 and 952) served one file.
4. The only mention of April 19, 2016 is line 1492, an ordinance `held over to the regular meeting on Tuesday, April 19, 2016`, which is what the minutes of April 12 would say.

Proposal: clip 953 holds another day's minutes. Its stored date (2016-04-19) does not match the printed date; clip 952's (2016-04-12) does. Settled.

## Pair 2: clips 454 (stored 2010-03-30) and 453 (stored 2010-03-23)

1. Heading: both texts print `REGULAR MEETING OF THE COUNCIL / OF THE CITY OF BIRMINGHAM / MARCH 23, 2010, at 9:30 A.M.` and `Birmingham on March 23, 2010, at 9:30 a.m., in regular meeting.` (lines 3 and 5).
2. Roll call: `Present on Roll Call: Council President Royal`, then Abbott, Austin, Hoyt, Parker, Rafferty, Roberson, Scales, Smitherman; `Absent: None`. First three numbers: `RESOLUTION NO. 297-10` (line 21), `RESOLUTION NO. 298-10` (85), `ORDINANCE NO. 10-36` (184). First motion: `made a motion that unanimous consent be granted to adopt said resolution, which motion was` (54).
3. Identity: byte-identical texts, 77,697 bytes each, md5 `8c724f61315a89496853eafec82bf402`; PDFs byte-identical (210,365 bytes).
4. The text never mentions March 30, 2010 (0 lines); the adjournment is `the Council adjourned at 12:42 o'clock p.m.` (line 1193). The files were fetched at about 19:09 UTC and their sizes were read twice, unchanged.

Proposal: clip 454 holds another day's minutes. Its stored date (2010-03-30) does not match the printed date; clip 453's (2010-03-23) does. Settled.

## Pair 3: clips 1329 (stored 2020-07-21) and 1253 (stored 2020-01-21)

1. Heading: both texts open with a pre-council page, `PRE-COUNCIL MEETING OF THE COUNCIL / OF THE CITY OF BIRMINGHAM / July 21, 2020 at 9:00 A.M.` ... `Pre-Council Meeting was not held.`, then `REGULAR MEETING OF THE COUNCIL / OF THE / CITY OF BIRMINGHAM / July 21, 2020 at 9:30 A.M.` and `Birmingham on July 21, 2020 at 9:30 a.m., in regular meeting.` (lines 19 to 21 of the non-blank text). The page footer near the end prints `JULY 21 2020 92` in both.
2. Roll call: `Present on Roll Call: Council President Parker`, then Alexander and the rest. First three resolutions in both: `RESOLUTION NO. 1476-20` (line 1008), `RESOLUTION NO. 1477-20` (1110), `RESOLUTION NO. 1478-20` (1142). First motion line in both: `previously granted, Councilmember Alexander moved their adoption which motion was` (1329 line 2604, 1253 line 2350).
3. Identity: the texts differ. 1329 is 186,779 bytes, 3,358 lines, md5 `1e1ed9d8fd9b88ead9e993fefa66a3e8`; 1253 is 186,171 bytes, 3,039 lines, md5 `c3c446a371334cc7455d1d18d13e57ba`. The PDFs differ too (793,243 and 930,183 bytes; md5 `fda7ebe0...` and `125f431d...`), so the two minutes URLs serve two files. The whole difference is six hunks (text lines 1832 to 2149 and 2732 to 2803 of 1329) where 1329's extraction scatters the budget-amendment tables into single characters (345 lines, none holding a four-letter word) and 1253's gives them as 26 readable rows (`AMOUNT`, `Title of Appropriation Increase/Decrease`, `035 Grants Fund`...). Outside those tables the texts are the same; both end `the Council adjourned at 11:15 o'clock a.m.`
4. Neither text mentions January 21, 2020 (0 lines in each).

Proposal: clip 1253 holds another day's minutes, the minutes of July 21, 2020, in a second PDF of the same document. Its stored date (2020-01-21) matches nothing the text prints; clip 1329's does. Settled on the date. One caution for the apply: `D263` counts 14 of 15 votes shared, and the runbook says `remove` is refused for a vote that is not word for word another meeting's, so the dry run of `remove --clip 1253` may print `refused:`; the unshared vote most likely lies in a garbled table region, which this reading did not look into.

## Pair 4: clips 605 (stored 2012-09-11) and 600 (stored 2012-08-14)

1. Heading: both texts print `REGULAR MEETING OF THE COUNCIL / OF THE CITY OF BIRMINGHAM / AUGUST 14, 2012 at 9:30 A.M.` and `Birmingham on August 14, 2012 at 9:30 a.m., in regular meeting.` (lines 3 and 6).
2. Roll call: `Present on Roll Call: Council President Royal`, then Abbott, Austin, Hoyt, Parker, Rafferty, Roberson, Scales, Smitherman; `Absent: None`. First three resolutions: `RESOLUTION NO. 1296-12` (line 34), `RESOLUTION NO. 1297-12` (802), `RESOLUTION NO. 1298-12` (1173). First motion: `been previously granted, Councilmember Hoyt moved their adoption which motion was` (1778).
3. Identity: byte-identical texts, 178,015 bytes each, md5 `51c0ee4d6e4c7c843bfb42efb57c4406`; PDFs byte-identical (342,112 bytes).
4. The only mention of September 11, 2012 is line 2663, an item `deferred to the regular meeting Tuesday, September 11, 2012 at 9:30 o'clock a.m.`, as August 14's minutes would say. The Mayor's announcements name `Wednesday, August 15, 2012`.

Proposal: clip 605 holds another day's minutes. Its stored date (2012-09-11) does not match the printed date; clip 600's (2012-08-14) does. Settled.

## Pair 5: clips 576 (stored 2012-03-20) and 511 (stored 2011-03-22)

1. Heading: both texts print `REGULAR MEETING OF THE COUNCIL / OF THE CITY OF BIRMINGHAM / MARCH 20, 2012 at 9:30 A.M.` and `Birmingham on March 20, 2012 at 9:30 a.m., in regular meeting.` (lines 3 and 6).
2. Roll call: `Present on Roll Call: Council President Royal`, then Abbott, Austin, Hoyt, Parker, Rafferty, Roberson, Scales, Smitherman. First three resolutions: `RESOLUTION NO. 379-12` (line 69), `RESOLUTION NO. 380-12` (84), `RESOLUTION NO. 381-12` (101); the `-12` suffix is the 2012 series. First motion: `been previously granted, Councilmember Rafferty moved their adoption which motion was` (1454).
3. Identity: byte-identical texts, 99,835 bytes each, md5 `2468de0884b30f86c7a800959ff7b10f`; PDFs byte-identical (254,051 bytes).
4. The text never mentions March 22, 2011 (0 lines). One oddity: line 19 reads `The minutes of January 17 and 24, 2011 were approved as submitted.`, a year that matches neither stored date as a meeting date; with a 2012 heading and 2012 resolution numbers it reads as the clerk's slip for January 2012, and it does not make the text 2011's.

Proposal: clip 511 holds another day's minutes, a year apart. Its stored date (2011-03-22) does not match the printed date; clip 576's (2012-03-20) does. Settled.

## Summary

| Pair | Proposed wrong clip | Confidence | Reason |
|---|---|---|---|
| 953 / 952 | 953 (stored 2016-04-19) | settled | identical text prints April 12, 2016 |
| 454 / 453 | 454 (stored 2010-03-30) | settled | identical text prints March 23, 2010 |
| 1329 / 1253 | 1253 (stored 2020-01-21) | settled | both texts print July 21, 2020; differ only in table extraction |
| 605 / 600 | 605 (stored 2012-09-11) | settled | identical text prints August 14, 2012 |
| 576 / 511 | 511 (stored 2011-03-22) | settled | identical text prints March 20, 2012 |

In each pair the wrong clip is the one whose Granicus minutes link serves another meeting's minutes: for clips 953, 454 and 605 an earlier meeting's (one week, one week and four weeks before the stored date), for clips 1253 and 511 a later meeting's (six months and a year after). Nothing here was applied; the ten clips stay held out until the operator runs `remove --clip` for the five named.
