# The rehearsal sample, for the operator (M7)

155 rows from the tuning meetings of 2013, 2018 and 2021: 107 proposed links, 30 votes left unlinked, 18 votes proposed no item. Every row was read blind by two readers who did not see each other's work or the proposal; the two rows they differed on were read by a third. The readings were committed before the proposals were opened. Each verdict below is the M7 session's proposal, made from the minutes; the `operator` column of `rehearsal-sample.tsv` is empty and is yours. The figures are in `m7-figures.txt`.

As proposed: links right 105 of 107; votes left unlinked that should have linked 5 of 30; votes proposed no item that should have linked 0 of 18; rows held `cannot tell` 0.

## Links proposed that are wrong (2)

Both are one kind: the reader of passages put two documents in one unit, and a number of the second document named the item for a vote on the first.

### Row 120: vote 3040, clip 1440, 2021-04-27: `wrong`

- The minutes: “and enter into the attached Interlocal Cooperation Agreement with the Jefferson County Department of Health”
- Proposed: item 1 by `case_number` (ZAC202000026): “An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2020-00026) to change zone district boundaries from R-3 Single Family District to “Q”D- 5 Qualified Multiple Dwelling District to allow…”
- Read: A 43, B 43: “P ITEM 43. ADDENDUM An Ordinance, pursuant to Alabama Act 1969-916, authorizing the Mayor to execute an Interlocal Cooperation Agreement, for a term not to exceed six (6) months, between the City of Birmingham and the Jefferson Co…”
- Kind of miss: a unit that holds two documents (the reader of passages').
- The vote is the motion for unanimous consent on Ordinance No. 21-40, the interlocal agreement with the Jefferson County Department of Health, which is addendum item 43. The next ordinance is opened by the words `to pick up the following ordinance from the table: Case No. ZAC2020-00026 ORDINANCE NO. 2046-G`, which the reader of passages did not take as the start of a new document, so the unit runs over both (8,044 characters, four votes) and the case number of the second names item 1. By words alone the unit scores item 43 at 0.870 and item 1 at 0.685. Both blind readers answered 43.

### Row 144: vote 7482, clip 714, 2013-12-10: `wrong`

- The minutes: “declare the NCAA Championships Announce Party to be held Wednesday, December 11, 2013 at”
- Proposed: item 53 by `cited_number` (718-13): “ADDENDUM ITEM 53. A Resolution amending Resolution No. 718-13, adopted by the Council April 16, 2013, which determined that the District 4 Christmas Celebration, to be held December 12, 2013 at Shields Conference Center, serves a …”
- Read: A 52, B 52: “ADDENDUM ITEM 52. A Resolution determining that the NCAA Championships Announce Party to be held December 11, 2013 at the Birmingham Crossplex serves a public purpose that promotes goodwill and serves a public interest, and reques…”
- Kind of miss: a unit that holds two documents (the reader of passages').
- The vote adopts Resolution No. 2342-13, the NCAA Championships Announce Party, which is addendum item 52. Resolution No. 2343-13, `amending Resolution No. 718-13`, is printed after this vote's declaration with no line of introduction, so the reader of passages put both resolutions in one unit and the cited number of the second names item 53. Row 155, the vote on No. 2343-13, is linked to item 53 and is right. By words alone the unit scores item 52 at 0.866 and item 53 at 0.684. Both blind readers answered 52. A document printed with no introduction line is the kind `D277` already names.

## Votes left unlinked that should have linked (5, all of 2021)

Five different kinds, one row each.

### Row 75: vote 2991, clip 1458, 2021-06-15: `should link`

- The minutes: “John Hilliard, Councilor, City Council, Houston, TX, $1,139.56, June 18-20, 2021 to attend”
- Proposed: no link (`no_candidate`)
- Read: A 84, B 84: “ITEM 84 TRAVEL ADDEMUM JUNE 17-20 PARKER AND HILLIARD”
- Kind of miss: the item is a stub (the item side's).
- Resolution No. 935-21 approves the advance accounts of Hilliard and Parker for Houston. Item 84 is stored as `ITEM 84 TRAVEL ADDEMUM JUNE 17-20 PARKER AND HILLIARD`, 53 characters and no description: an addendum item the agenda PDF does not print. It scores 0.380 by words, under the floor. Both readers answered 84, each noting that the stub says June 17-20 and the minutes June 18-20.

### Row 78: vote 3056, clip 1434, 2021-03-30: `should link`

- The minutes: “A Resolution relative to the application of Pizza Town LLC for the transfer of a Restaurant Retail Liquor License”
- Proposed: no link (`no_consent_items`)
- Read: A 3, B 3: “A Resolution relative to the application of Pizza Town LLC for the transfer of a Restaurant Retail Liquor License to be used at Iron City Pizza Co, 2005 – 11th Avenue South, Birmingham, and the hearing of all interested parties. T…”
- Kind of miss: the meeting's items are not an agenda's (the item side's).
- The consent agenda's own vote, left `no_consent_items`. The meeting had no stored item and was given 61 items from its cached agenda (M5), but `agendas/1434.txt` is byte for byte `minutes-1434.txt`: the city's agenda link for that meeting serves the minutes. So the 61 items are cut from the minutes, none carries the consent mark, and the consent vote has nothing to take. Both readers answered item 3, the first matter the vote adopted, by the convention added after M6. It is the only meeting of the 225 with both files whose agenda text is its minutes text (tuning 1; held 0, counted only).

### Row 79: vote 3045, clip 1440, 2021-04-27: `should link`

- The minutes: “Lounge, LLC, for a Club Liquor Class II License to be used at Bosses Private Lounge, 1179 16th”
- Proposed: no link (`no_candidate`)
- Read: A 6, B 6: “A Resolution relative to the application of Bosses Private Lounge LLC for a Club Liquor Class II License to be used at Bosses Private Lounge, 1179 – 16th Avenue West, Birmingham, and the hearing of all interested parties. (Submitt…”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 575-21, NOT approving the Club Liquor Class II License of Bosses Private Lounge, which is item 6 (item 7 is the same applicant's dance permit, voted next). The unit is 960 characters and holds 0.499 of item 6's words by weight, 0.001 under the floor of 0.5; item 7 scores 0.305. The item's 849 characters hold a long tail of who submitted and recommended it. Both readers answered 6.

### Row 96: vote 2977, clip 1459, 2021-06-22: `should link`

- The minutes: “The following ordinance was picked up from the table: ORDINANCE NO. 21-70”
- Proposed: no link (`no_candidate`)
- Read: A 9, B 9: “An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2021, by transferring $7,396.11 from District #5 Discretionary Projects, and appropriating $7,396.11 to Non Departmental, Transfer to Fund…”
- Kind of miss: the minutes print the document as a table, amended (the item side's and the minutes').
- Item 9 (transferring $7,396.11 from District #5 Discretionary Projects, for HVAC equipment) is the only ordinance the minutes lay on the table: `by appropriating $7,396.11 to Parks and Recreation for HVAC equipment” be laid on the table.` Ordinance No. 21-70 is then `picked up from the table` and adopted. Its text is a budget table the PDF prints letter by letter (`$ ( 7 ,3 9 6`), and as adopted it totals $8,325.11 from Districts #4 and #1, not the agenda's $7,396.11 from District #5. Item 9 scores 0.316. Both readers answered 9 and both noted the changed figures. The session holds it `should link` on the words `picked up from the table` with one ordinance tabled; the operator may hold it `cannot tell`.

### Row 103: vote 2973, clip 1460, 2021-06-29: `should link`

- The minutes: “ITEM 1, A public show cause hearing to consider the matter of revoking the business licenses issued to Club Euphoria”
- Proposed: no link (`two_or_more`)
- Read: A 1, B 1: “A public show cause hearing to consider the matter of revoking the business licenses issued to Club Euphoria/Euphoria Sports Bar & Hookah Lounge, 7 15th Street West, Birmingham, AL 35208, and to consider rescinding Resolution No. …”
- Kind of miss: the unit takes in matters only read before the motion (the reader of passages').
- The vote is the motion, carried 5 to 4, that `ITEM 1 ... be deferred thirteen (13) weeks`, printed under `THE FOLLOWING MATTER WAS DEFERRED:`. A deferral takes its document's item. The vote's unit is 6,948 characters because it begins at the end of the vote before and takes in two emergency purchase memoranda that were only read (items 76 and 77), so by words item 1 scores 0.878, item 77 0.744 and item 76 0.663: `two_or_more`. And `Resolution No. 2399-18`, which stands in item 1 alone, is read as the unit's own heading number, so `cited_number` does not name the item. Both readers answered 1.

## Rows held `cannot tell` (0)

None. Row 96 above is the nearest to it.

## Rows the two readers differed on (2)

- Row 86 (clip 1133, vote 4197): A 23, B none, C none. Proposed: no link (`no_candidate`). Verdict `right`. “WHEREAS, the Council received a request to declare the Prayer Breakfast organized by the Birmingham Police Department’s Domestic Violence Unit and Project S.A.F”
- Row 153 (clip 1136, vote 4164): A none, B 1, C none. Proposed: no item (procedural). Verdict `right`. “Councilmember Parker made a motion which was seconded by Councilmember Williams to close the nominations and upon the roll being called the vote was as follows:”

Row 86: reader A went by the tally number `mins.py --tallies` prints, which in that meeting runs one ahead of the sheet's index (it counts an `Ayes:` line with no `Nays:` line), and so read the vote before; B and C read the unit the sheet prints, a resolution from the floor. A's was the slip, and the aid caused it. Row 153: a motion to close the nominations inside the resolution appointing a councilmember; B read it as a step of the appointment (item 1), A and C as a motion on how the meeting is run (none), each `unsure`.

## Two motions the conventions do not place (a question for the operator, not a miss)

- A motion to close the nominations of an appointment: rows 113, 136, 153. Proposed no item; read none, `unsure`. If the operator rules that it takes the appointment's item, these three are `no_item` votes that should have linked.
- A motion “to affirm the status of the proposed actions contained on the agenda” (the virtual meetings of 2021): rows 58, 91, 93, 94, 107, 131, 133, 135, 137, 146, 150, 151. Proposed no item; read none by every reader.

## Every row

| n | clip | date | vote | proposed | A | B | C | verdict | the minutes (the reading's quotation, cut) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 1145 | 2018-12-18 | 4082 | item 57? item 57 by `consent_section` (73 consent items) | yes | yes |  | right | ADDRESS: 5620 Terrace J a.k.a. 5604 Terrace J |
| 2 | 1455 | 2021-06-01 | 3004 | item 15? item 15 by `consent_section` (65 consent items) | yes | yes |  | right | Location: 7132 4TH CT N 35206 Account: n/a Cost: $286.56 |
| 3 | 1419 | 2021-02-16 | 3120 | item 29? item 29 by `consent_section` (28 consent items) | yes | yes |  | right | William Parker, Council President, City Council, Montgomery, Alabama, $230.93, January 1-2… |
| 4 | 643 | 2013-02-19 | 7989 | item 31? item 31 by `consent_section` (39 consent items) | yes | yes |  | right | ADDRESS: 14 Woodcrest Drive (Foundation Only) |
| 5 | 1514 | 2021-12-07 | 2762 | item 72 by `text` (0.610 over 0.290) | 72 | 72 |  | right | RESOLUTION DECLARING THE 2022 WORLD GAMES SERVES A PUBLIC |
| 6 | 1116 | 2018-06-26 | 4388 | item 56? item 56 by `consent_section` (69 consent items; disposed: 23287 23288) | yes | yes |  | right | Home Shield, Birmingham, AL for CRGP Housing Rehabilitation for Line Items 2, 5, 6, 7, 8, … |
| 7 | 1114 | 2018-06-12 | 4411 | item 68? item 68 by `consent_section` (72 consent items) | yes | yes |  | right | Building Products, Birmingham, AL, in the amount of $756.00, for hardware, parts and acces… |
| 8 | 1459 | 2021-06-22 | 2975 | item 57? item 57 by `consent_section` (61 consent items) | yes | yes |  | right | dba Peach Auto Painting and Collision, Birmingham AL in the amount of $594.60 for wreck re… |
| 9 | 1116 | 2018-06-26 | 4388 | item 59? item 59 by `consent_section` (69 consent items; disposed: 23287 23288) | yes | yes |  | right | Southern Remodeling, Adger, AL for CRGP Housing Rehabilitation for Line Item 2 on file in … |
| 10 | 1130 | 2018-09-18 | 4214 | item 37? item 37 by `consent_section` (38 consent items) | yes | yes |  | right | needed at unit prices on file in the office of the Purchasing Agent from General Traffic E… |
| 11 | 1134 | 2018-10-16 | 4187 | item 2? item 2 by `consent_section` (61 consent items) | yes | yes |  | right | PICK UP COLOR: GREEN TAG: UNKNOWN /VIN: UNKNOWN located at 126 71ST ST N, 35206 Parcel ID … |
| 12 | 1107 | 2018-05-08 | 4468 | item 26? item 26 by `consent_section` (67 consent items) | yes | yes |  | right | Location: 6826 41ST AVE N 35206 |
| 13 | 1133 | 2018-10-09 | 4193 | item 51? item 51 by `consent_section` (49 consent items) | yes | yes |  | right | Emergency Consultants Roanoke, AL in the amount of $3,895.00 for wreck repair on vehicle n… |
| 14 | 1459 | 2021-06-22 | 2975 | item 15? item 15 by `consent_section` (61 consent items) | yes | yes |  | right | High School to assist with expenses associated with the Volleyball team. |
| 15 | 698 | 2013-11-05 | 7535 | item 18? item 18 by `consent_section` (14 consent items) | yes | yes |  | right | Bhate Geosciences Corporation, Birmingham, AL, in an amount not to exceed $85,000.00 |
| 16 | 660 | 2013-04-23 | 7868 | no link (`no_candidate`) | none | none |  | right | encourage and support the efforts of Bank on Birmingham |
| 17 | 1107 | 2018-05-08 | 4468 | item 65? item 65 by `consent_section` (67 consent items) | yes | yes |  | right | Automotive, Inc., Tallassee, AL, for the purchase of two 2019 Ford F-350 Regular Cab Truck… |
| 18 | 669 | 2013-06-11 | 7769 | item 44 by `amount` (26250.00) | 44 | 44 |  | right | Segal Company, Atlanta, GA, in an amount not to exceed $26,250.00, to provide professional… |
| 19 | 1111 | 2018-05-29 | 4427 | item 62? item 62 by `consent_section` (68 consent items) | yes | yes |  | right | Commercial Interiors, LLC., Birmingham, AL, in the amount of $3,159.00, for office chairs,… |
| 20 | 688 | 2013-10-08 | 7578 | item 27? item 27 by `consent_section` (39 consent items) | yes | yes |  | right | for state taxes, 57 3rd Street South in the City of Birmingham, more particularly describe… |
| 21 | 1145 | 2018-12-18 | 4082 | item 50? item 50 by `consent_section` (73 consent items) | yes | yes |  | right | ADDRESS: 4740 Terrace S and storage house |
| 22 | 1419 | 2021-02-16 | 3120 | item 12? item 12 by `consent_section` (28 consent items) | yes | yes |  | right | A Resolution fixing a special assessment in the amount of $6,889.84 against the property l… |
| 23 | 1128 | 2018-09-11 | 4228 | item 33? item 33 by `consent_section` (55 consent items) | yes | yes |  | right | Location: 2901 WENONAH RD 35020 |
| 24 | 1135 | 2018-10-23 | 4180 | item 70 by `amount` (10000.00) | 70 | 70 |  | right | between the City of Birmingham and Jefferson State Community College, to provide unemploye… |
| 25 | 1515 | 2021-12-14 | 2753 | item 37 by `text` (0.664 over 0.255) | 37 | 37 |  | right | reappointed members of the Birmingham Jefferson County Transit Authority for a term expiri… |
| 26 | 1515 | 2021-12-14 | 2747 | item 2? item 2 by `consent_section` (41 consent items) | yes | yes |  | right | Location: 620 14TH AVE NW 35215 |
| 27 | 1102 | 2018-04-03 | 4518 | item 27? item 27 by `consent_section` (63 consent items) | yes | yes |  | right | Board of Education shall coordinate with the Birmingham Board of Education Family Involvem… |
| 28 | 1437 | 2021-04-06 | 3048 | item 12? item 12 by `consent_section` (37 consent items) | yes | yes |  | right | CAR COLOR: GREEN TAG: UNKNOWN VIN: UNKNOWN located at 15 15th AVE W, 35204 Parcel ID Numbe… |
| 29 | 669 | 2013-06-11 | 7767 | item 15? item 15 by `consent_section` (31 consent items) | yes | yes |  | right | Pless Appraisal, Birmingham, AL, in an amount not to exceed $7,450.00, to provide valuatio… |
| 30 | 660 | 2013-04-23 | 7879 | item 40 by `amount` (16000.00) | 40 | 40 |  | right | payment to Lamar Outdoor Advertising, Birmingham, AL, in an amount not to exceed $16,000.0… |
| 31 | 1494 | 2021-08-24 | 2879 | item 54? item 54 by `consent_section` (67 consent items; disposed: 12456) | yes | yes |  | right | per title search information 204 2nd Avenue South in the City of Birmingham, more particul… |
| 32 | 1441 | 2021-05-04 | 3016 | item 5? item 5 by `consent_section` (69 consent items) | yes | yes |  | right | Trans Security Admin Grant (Nat’l Explosives POL035GR 016133 Detection Canine Team) $ 454,… |
| 33 | 1441 | 2021-05-04 | 3016 | item 33? item 33 by `consent_section` (69 consent items) | yes | yes |  | right | per title search information 6405 3rd Avenue South |
| 34 | 1133 | 2018-10-09 | 4193 | item 36? item 36 by `consent_section` (49 consent items) | yes | yes |  | right | ADDRESS: 413 15th Street SW |
| 35 | 714 | 2013-12-10 | 7469 | no link (`no_candidate`) | none | none |  | right | determining that the Green Club initiatives including a one (1) mile walk in April 2014 is… |
| 36 | 1103 | 2018-04-10 | 4507 | item 23? item 23 by `consent_section` (54 consent items) | yes | yes |  | right | Location: 7825 VIENNA AVE 35206 |
| 37 | 1093 | 2018-02-20 | 4568 | item 63? item 63 by `consent_section` (64 consent items) | yes | yes |  | right | Kelvin Datcher, Director Inter-Governmental Affairs, Mayor’s Department, Charlotte, NC, |
| 38 | 1111 | 2018-05-29 | 4430 | item 9 by `text` (0.894 over 0.347) | 9 | 9 |  | right | Library Board”, Section 72 “Membership; term; election; vacancies”, to reduce the size of |
| 39 | 696 | 2013-10-22 | 7553 | item 6 by `case_number` (ZAC201300009) | 6 | 6 |  | right | (Case No. ZAC2013-00009) to change zone district boundaries from R-3 Single Family Distric… |
| 40 | 660 | 2013-04-23 | 7869 | no link (`no_candidate`) | none | none |  | right | the Council received an invitation from Malik Kofi determining that The Malik Kofi Documen… |
| 41 | 1135 | 2018-10-23 | 4179 | item 69 by `amount` (14999.00) | 69 | 69 |  | right | between the City of Birmingham and Alabama State University Foundation, Inc., to provide u… |
| 42 | 696 | 2013-10-22 | 7557 | item 22 by `text` (0.919 over 0.270) | 22 | 22 |  | right | supports efforts that would greater restrict access to conveniently placed beer, wine and … |
| 43 | 1111 | 2018-05-29 | 4431 | item 10 by `case_number` (SUB201800027) | 10 | 10 |  | right | plat or map entitled LIBERTY PARKWAY SURVEY, which is proposed to be recorded in the |
| 44 | 1103 | 2018-04-10 | 4508 | item 1 by `text` (0.953 over 0.267) | 1 | 1 |  | right | AN ORDINANCE TO AMEND SEC. 12-10-7 OF THE GENERAL CODE OF THE CITY |
| 45 | 1419 | 2021-02-16 | 3124 | no link (`no_candidate`) | none | none |  | right | A Resolution expressing sympathy to the family of Ana Marie Downing |
| 46 | 690 | 2013-10-15 | 7568 | item 27 by `text` (0.727 over 0.333) | 27 | 27 |  | right | does hereby commend Council President Roderick V. Royal for his life-changing service unto… |
| 47 | 1488 | 2021-07-27 | 2935 | item 5 by `text` (0.837 over 0.359) | 5 | 5 |  | right | submitted by Boss Lady Enterprise, Inc. to the City of Birmingham, Alabama, dated Septembe… |
| 48 | 688 | 2013-10-08 | 7579 | item 1 by `text` (0.793 over 0.223) | 1 | 1 |  | right | submitted by Son H. Diep to the City of Birmingham, Alabama, July 2, 2013 for the transfer… |
| 49 | 1136 | 2018-10-30 | 4168 | item 23 by `text` (0.908 over 0.199) | 23 | 23 |  | right | to Trisect LLC, 1030 Warrior Road, Birmingham, Alabama 35218, to be used in the operation … |
| 50 | 643 | 2013-02-19 | 7991 | item 5 by `text` (0.918 over 0.438) | 5 | 5 |  | right | AN ORDINANCE AUTHORIZING THE EXECUTION OF A BOND PURCHASE AGREEMENT WITH RESPECT TO THE IS… |
| 51 | 1441 | 2021-05-04 | 3024 | item 73 by `case_number` (ZAC202000027) | 73 | 73 |  | right | Case No. ZAC2020-00027 RESOLUTION NO. 650-21 |
| 52 | 660 | 2013-04-23 | 7871 | no link (`no_candidate`) | none | none |  | right | the Council received an invitation from the Birmingham Bar and Magic City Bar Associations… |
| 53 | 656 | 2013-04-09 | 7888 | item 27 by `amount` (500000.00) | 27 | 27 |  | right | 415-001 Sales Tax $ 900,000.00 Law Department 527-001 Attorney Fees $ 500,000.00 534-013 C… |
| 54 | 696 | 2013-10-22 | 7560 | item 48 by `case_number` (SUB201300036) | 48 | 48 |  | right | Vacation executed by Diesel Equipment Co., Inc. and Central of Georgia Railroad Company |
| 55 | 1457 | 2021-06-08 | 2997 | item 6 by `amount` (2700.00) | 6 | 6 |  | right | Contract for Sale of Real Estate with Erik Delk, in substantially the same form as on file… |
| 56 | 1132 | 2018-10-02 | 4205 | item 14 by `text` (0.762 over 0.176) | 14 | 14 |  | right | Council hereby confirms the appointment, by the Mayor, of Jason Eppenger as Director 5 of … |
| 57 | 1135 | 2018-10-23 | 4174 | item 7 by `text+series` (1.000 over 0.000) | 7 | 7 |  | right | a Division II Dance Permit to be used at Robin McClain LLC, 100 – 3rd Avenue North, Birmin… |
| 58 | 1434 | 2021-03-30 | 3055 | no item (procedural) | none | none |  | right | Whereupon Councilmember Woods made a motion to affirm the status of the proposed actions c… |
| 59 | 1499 | 2021-09-14 | 2854 | item 18 by `text` (0.844 over 0.306) | 18 | 18 |  | right | TO PROVIDE FOR A COOPERATIVE AGREEMENT BETWEEN THE DRUG ENFORCEMENT ADMINISTRATION AND THE… |
| 60 | 672 | 2013-07-02 | 7744 | item 15 by `text` (0.665 over 0.194) | 15 | 15 |  | right | Walthall be and he hereby is appointed to the Board of Directors of the Public Educational… |
| 61 | 688 | 2013-10-08 | 7586 | item 13 by `text` (0.854 over 0.294) | 13 | 13 |  | right | determine that the 2013 Magic City Classic and its related activities that is being held i… |
| 62 | 1111 | 2018-05-29 | 4428 | item 1 by `case_number` (ZAC201800004) | 1 | 1 |  | right | For the property located at 1115 27th Street North; situated in the NE ¼ of Section 25, To… |
| 63 | 1515 | 2021-12-14 | 2754 | item 38 by `text` (0.630 over 0.240) | 38 | 38 |  | right | Vanessa Falls be and he hereby is appointed a member of the Industrial Development of the … |
| 64 | 660 | 2013-04-23 | 7875 | item 48 by `case_number` (ZAC201300003) | 48 | 48 |  | right | filed by Rodney Beasley, representing the owner, Beasley Properties, LLC., for property lo… |
| 65 | 1106 | 2018-05-01 | 4473 | no link (`no_candidate`) | none | none |  | right | Wayne A. Wiegand, often referred to as the “Dean of American Library Historians,” is F. Wi… |
| 66 | 1103 | 2018-04-10 | 4517 | item 62 by `text` (0.872 over 0.405) | 62 | 62 |  | right | WHEREAS, the City and Urban Community Development Consortium, LLC (the |
| 67 | 1111 | 2018-05-29 | 4429 | item 9 by `text` (0.894 over 0.347) | 9 | 9 |  | right | Library Board”, Section 72 “Membership; term; election; vacancies”, to reduce the size of |
| 68 | 1440 | 2021-04-27 | 3033 | item 8 by `text` (0.714 over 0.182) | 8 | 8 |  | right | submitted by Lakeview Oyster House, Inc. to the City of Birmingham, Alabama, dated April 1… |
| 69 | 1441 | 2021-05-04 | 3023 | item 72 by `case_number` (ZAC202000026) | 72 | 72 |  | right | Case No. ZAC2020-00026 RESOLUTION NO. 649-21 |
| 70 | 643 | 2013-02-19 | 7990 | item 5 by `text` (0.918 over 0.438) | 5 | 5 |  | right | Councilmember Hoyt made a motion to refer the ordinance to the Committee of Whole |
| 71 | 690 | 2013-10-15 | 7569 | item 6 by `amount` (201358.00 37500.00) | 6 | 6 |  | right | Arcadis, U.S., Inc. will assist the City in the management of its storm water program |
| 72 | 672 | 2013-07-02 | 7750 | no link (`no_candidate`) | none | none |  | right | Revitalization and The City of Birmingham for the 2013 Recognition of the Excellence Award… |
| 73 | 1116 | 2018-06-26 | 4376 | item 77 by `text` (0.963 over 0.176) | 77 | 77 |  | right | under which The Dannon Project will incorporate a Conflict |
| 74 | 1145 | 2018-12-18 | 4097 | no link (`no_candidate`) | none | none |  | right | designation and operation of the Pepper Entertainment District, as authorized by Alabama A… |
| 75 | 1458 | 2021-06-15 | 2991 | no link (`no_candidate`) | 84 | 84 |  | should link | John Hilliard, Councilor, City Council, Houston, TX, $1,139.56, June 18-20, 2021 to attend… |
| 76 | 1111 | 2018-05-29 | 4434 | item 11 by `amount` (10095.70) | 11 | 11 |  | right | the City of Birmingham to enter into an agreement with the Purchasing Association of Centr… |
| 77 | 1437 | 2021-04-06 | 3054 | item 17 by `amount` (50000.00) | 17 | 17 |  | right | An Ordinance authorizing the Mayor to execute (i) a Redevelopment Agreement with ZIMMERMAN… |
| 78 | 1434 | 2021-03-30 | 3056 | no link (`no_consent_items`) | 3 | 3 |  | should link | A Resolution relative to the application of Pizza Town LLC for the transfer of a Restauran… |
| 79 | 1440 | 2021-04-27 | 3045 | no link (`no_candidate`) | 6 | 6 |  | should link | Lounge, LLC, for a Club Liquor Class II License to be used at Bosses Private Lounge, 1179 … |
| 80 | 644 | 2013-02-26 | 7975 | no link (`no_candidate`) | none | none |  | right | respect and appreciation that we recognize Mr. Alan Drennen, former Birmingham City Counci… |
| 81 | 1116 | 2018-06-26 | 4386 | no link (`no_candidate`) | none | none |  | right | condolences to the family of the B J. Love to be prepared by Councilor Tyson and is hereby |
| 82 | 655 | 2013-04-02 | 7907 | no link (`no_candidate`) | none | none |  | right | determining that the 2nd Annual Golf Tournament to Benefit the March of Dimes that is bein… |
| 83 | 1510 | 2021-11-16 | 2780 | item 30 by `amount` (500000.00) | 30 | 30 |  | right | the Paving Reimbursement Agreement between Jefferson County and the City of Birmingham, in… |
| 84 | 1111 | 2018-05-29 | 4432 | item 10 by `case_number` (SUB201800027) | 10 | 10 |  | right | plat or map entitled LIBERTY PARKWAY SURVEY, which is proposed to be recorded in the |
| 85 | 1423 | 2021-03-16 | 3098 | item 32 by `amount` (750000.00) | 32 | 32 |  | right | A Resolution authorizing the Mayor to execute a Project Agreement with Community Shelves L… |
| 86 | 1133 | 2018-10-09 | 4197 | no link (`no_candidate`) | 23 | none | none | right | WHEREAS, the Council received a request to declare the Prayer Breakfast organized by the B… |
| 87 | 1130 | 2018-09-18 | 4215 | item 1 by `case_number` (ZAC201800007) | 1 | 1 |  | right | For the property located at 1575 Pleasant Grove Road; situated in the SE ¼ of Section 16, |
| 88 | 714 | 2013-12-10 | 7478 | item 21 by `cited_number` (13-146) | 21 | 21 |  | right | ORDINANCE NO. 13-146 TO PROVIDE FOR |
| 89 | 643 | 2013-02-19 | 7996 | no link (`no_candidate`) | none | none |  | right | Council pauses in its deliberations with great pride to recognize Mr. Anthony L. Barnes |
| 90 | 1423 | 2021-03-16 | 3086 | item 29 by `amount` (1500000.00) | 29 | 29 |  | right | (CDBG-CV) Program funding in the amount of up to $1,500,000.00 to be utilized on projects … |
| 91 | 1459 | 2021-06-22 | 2974 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 92 | 698 | 2013-11-05 | 7546 | no link (`no_candidate`) | none | none |  | right | Homegoing Celebration honoring the life Mrs. Lela George Levert |
| 93 | 1460 | 2021-06-29 | 2969 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 94 | 1419 | 2021-02-16 | 3125 | no item (procedural) | none | none |  | right | made a motion to affirm the status of the proposed actions contained on the agenda |
| 95 | 1107 | 2018-05-08 | 4466 | no link (`no_candidate`) | none | none |  | right | Council of the City of Birmingham is justly proud to commemorate the 60th Anniversary of |
| 96 | 1459 | 2021-06-22 | 2977 | no link (`no_candidate`) | 9 | 9 |  | should link | The following ordinance was picked up from the table: ORDINANCE NO. 21-70 AN ORDINANCE TO … |
| 97 | 1423 | 2021-03-16 | 3093 | item 38 by `case_number` (ZAC202000032) | 38 | 38 |  | right | ZAC2020-00032) to change zone district boundaries from R-7 Multiple-Dwelling District to |
| 98 | 1133 | 2018-10-09 | 4198 | no link (`no_candidate`) | none | none |  | right | WHEREAS, the Council received a request to declare the Prayer Breakfast organized by the B… |
| 99 | 1515 | 2021-12-14 | 2749 | item 23 by `amount` (2815.89) | 23 | 23 |  | right | YW HOMES, INC Block 0001 Lot 0005 $2,815.89 |
| 100 | 1130 | 2018-09-18 | 4223 | no link (`no_candidate`) | none | none |  | right | Happy Birthday to Eugene Marshall to be prepared by Councilor O’Quinn and is hereby adopte… |
| 101 | 1414 | 2021-02-02 | 3135 | no link (`no_candidate`) | none | none |  | right | A Resolution approving the Advanced Expense Account for Council President William Parker, … |
| 102 | 678 | 2013-08-13 | 7706 | no link (`no_candidate`) | none | none |  | right | condolences to the family of Doris Parker to be prepared by Council President Roderick V. … |
| 103 | 1460 | 2021-06-29 | 2973 | no link (`two_or_more`) | 1 | 1 |  | should link | business licenses issued to Club Euphoria/Euphoria Sports Bar & Hookah Lounge, 7 15th Stre… |
| 104 | 1494 | 2021-08-24 | 2886 | no link (`thin_text`; item 12425 at 0.554, 0 of its 3 own pairs) | none | none |  | right | submitted by Brasfield and Gorrie, LLC 3021 7th Avenue, South Birmingham, AL 35233 for the… |
| 105 | 1135 | 2018-10-23 | 4170 | item 3 by `case_number` (ZAC201800010) | 3 | 3 |  | right | For the property located at 4291 Sicard Hollow Road; situated in the SE ¼ of the NE ¼ Sect… |
| 106 | 1128 | 2018-09-11 | 4226 | no link (`no_candidate`) | none | none |  | right | Brenda Brown Bosom Buddies’ Sistah Strut, Walk, Run and Stroll a public purpose to be prep… |
| 107 | 1441 | 2021-05-04 | 3025 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 108 | 656 | 2013-04-09 | 7893 | item 105 by `cited_number` (1333-11) | 105 | 105 |  | right | Community Development Block Grant Interim Float Loan to University Flats Development Group… |
| 109 | 714 | 2013-12-10 | 7479 | item 21 by `cited_number` (13-146) | 21 | 21 |  | right | ORDINANCE NO. 13-146 TO PROVIDE FOR |
| 110 | 1145 | 2018-12-18 | 4089 | no link (`no_candidate`) | none | none |  | right | condolences to the family of Dr. Dannetta K. Thornton to be prepared by Councilor Alexande… |
| 111 | 656 | 2013-04-09 | 7889 | item 31 by `amount` (1100000.00) | 31 | 31 |  | right | 527-046 Professional Fees Medical $ 1,100,000.00 |
| 112 | 696 | 2013-10-22 | 7558 | item 43 by `amount` (99.00) | 43 | 43 |  | right | Sheraton Hotel, Birmingham, AL, for lodging rooms for the State of Alabama High School Vol… |
| 113 | 1145 | 2018-12-18 | 4101 | no item (procedural) | none | none |  | right | Hilliard to close the nominations and upon the roll being called the vote was as follows: |
| 114 | 1494 | 2021-08-24 | 2890 | item 33 by `amount` (159104.00) | 33 | 33 |  | right | the Mayor be and hereby is authorized to execute an Agreement with McWane, Inc. d/b/a McWa… |
| 115 | 1135 | 2018-10-23 | 4171 | item 4 by `case_number` (ZAC201800015) | 4 | 4 |  | right | For the properties generally located between 50th Street North and 52nd Street North and b… |
| 116 | 1130 | 2018-09-18 | 4224 | no link (`no_candidate`) | none | none |  | right | Happy Birthday to Eugene Marshall to be prepared by Councilor O’Quinn and is hereby adopte… |
| 117 | 1441 | 2021-05-04 | 3019 | item 9 by `amount` (1.00) | 9 | 9 |  | right | the act of said City, a Redevelopment Agreement with Housing Reinvestment Corporation of A… |
| 118 | 1434 | 2021-03-30 | 3065 | no link (`no_candidate`) | none | none |  | right | A Resolution endorsing the pension plan legislation currently before the Alabama Legislatu… |
| 119 | 656 | 2013-04-09 | 7887 | item 22 by `amount` (3500.00) | 22 | 22 |  | right | Mayor's Office (Economic Development) Marketing & Promotion $ 3,500.00 |
| 120 | 1440 | 2021-04-27 | 3040 | item 1 by `case_number` (ZAC202000026) | 43 | 43 |  | wrong | and enter into the attached Interlocal Cooperation Agreement with the Jefferson County Dep… |
| 121 | 1135 | 2018-10-23 | 4175 | item 29 by `amount` (1400000.00) | 29 | 29 |  | right | Affordable Housing Redevelopment Agreement with Neighborhood Housing Services, Inc., in |
| 122 | 1510 | 2021-11-16 | 2782 | no link (`no_candidate`) | none | none |  | right | Dansby-Goodman on the joyous occasion of her 91st birthday - and extend sincere best wishe… |
| 123 | 698 | 2013-11-05 | 7536 | item 2 by `case_number` (ZAC201300016) | 2 | 2 |  | right | (Case No. ZAC2013-00016) to change zone district boundaries from R-6, Multiple Dwelling Di… |
| 124 | 696 | 2013-10-22 | 7555 | item 14 by `amount` (1000000.00 2000000.00 260849.00) | 14 | 14 |  | right | accept the proposal of Midwest Employers Casualty Company for Excess Workers’ Compensation… |
| 125 | 1434 | 2021-03-30 | 3057 | item 2 by `case_number` (ZAC202000034) | 2 | 2 |  | right | (Case No. ZAC2020-00034) to change zone district boundaries from CR-5 Contingency Multiple… |
| 126 | 1135 | 2018-10-23 | 4176 | item 63 by `case_number` (SUB201800033) | 63 | 63 |  | right | Vacation executed by Mitchell Properties-Birmingham 23rd St, LLC, being the owner, and the |
| 127 | 669 | 2013-06-11 | 7770 | item 4 by `text+order` (0.576 over 0.450) | 4 | 4 |  | right | LeVi’an Grill & Bar LLC to the City of Birmingham, Alabama, dated March 18, 2013 for a Res… |
| 128 | 1119 | 2018-07-10 | 4358 | item 47 by `case_number` (ZAC201800013) | 47 | 47 |  | right | attached map labeled West End Community Rezoning ZAC2018-00013 with the following Q |
| 129 | 1136 | 2018-10-30 | 4166 | item 3 by `case_number` (ZAC201800018) | 3 | 3 |  | right | For the properties located at 2401 and 2403 22nd Street North, 2225 24th Avenue North and … |
| 130 | 656 | 2013-04-09 | 7886 | item 1 by `case_number` (ZAC201300001) | 1 | 1 |  | right | Development, Case Z-14-93, for the herein described area zoned MXD and approved the design… |
| 131 | 1458 | 2021-06-15 | 2978 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 132 | 1145 | 2018-12-18 | 4087 | item 79 by `case_number` (ZAC201800023) | 79 | 79 |  | right | Case No. ZAC2018-00023: The Council of the City of Birmingham will hold a public hearing t… |
| 133 | 1455 | 2021-06-01 | 3003 | no item (procedural) | none | none |  | right | Whereupon Councilmember Hilliard made a motion to affirm the status of the proposed action… |
| 134 | 690 | 2013-10-15 | 7574 | item 2 by `text+series` (1.000 over 0.333) | 2 | 2 |  | right | restriction and expand operations at the New Georgia Landfill located at 2800 47th Avenue … |
| 135 | 1437 | 2021-04-06 | 3047 | no item (procedural) | none | none |  | right | Whereupon Councilmember Williams made a motion to affirm the status of the proposed action… |
| 136 | 1145 | 2018-12-18 | 4098 | no item (procedural) | none | none |  | right | motion which was seconded by Councilmember Williams to close the nominations and upon the |
| 137 | 1423 | 2021-03-16 | 3083 | no item (procedural) | none | none |  | right | Whereupon Councilmember Abbott made a motion to affirm the status of the proposed actions … |
| 138 | 1109 | 2018-05-15 | 4460 | no item (procedural) | none | none |  | right | Williams and adopted to go into Executive Session and upon the roll being called the vote … |
| 139 | 1461 | 2021-07-06 | 2965 | item 1 by `cited_number` (938-21) | 1 | 1 |  | right | adopted by the Council June 22, 2021, approving the application of Ronald McDonald House C… |
| 140 | 1103 | 2018-04-10 | 4511 | item 30 by `cited_number` (13-18) | 30 | 30 |  | right | AN ORDINANCE TO AMEND SECTION 3A-3-29 OF THE GENERAL CODE OF THE |
| 141 | 690 | 2013-10-15 | 7573 | item 1 by `text+series` (1.000 over 0.143) | 1 | 1 |  | right | acreage restriction and expand operations at the Eastern Area Landfill, 2787 Alton Drive |
| 142 | 1424 | 2021-01-19 | 3143 | no item (procedural) | none | none |  | right | Alexander to recess the meeting until the call of the chair, and upon the roll being calle… |
| 143 | 1135 | 2018-10-23 | 4173 | item 6 by `text+series` (1.000 over 0.000) | 6 | 6 |  | right | McClain for a Division I Dance Permit to be used at Robin McClain LLC, 100 – 3rd Avenue No… |
| 144 | 714 | 2013-12-10 | 7482 | item 53 by `cited_number` (718-13) | 52 | 52 |  | wrong | declare the NCAA Championships Announce Party to be held Wednesday, December 11, 2013 at |
| 145 | 698 | 2013-11-05 | 7539 | item 16 by `cited_number` (97-183) | 16 | 16 |  | right | AN ORDINANCE TO AMEND “THE BUSINESS LICENSE CODE OF THE CITY OF BIRMINGHAM, ALABAMA”, AS A… |
| 146 | 1461 | 2021-07-06 | 2964 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 147 | 714 | 2013-12-10 | 7481 | item 50 by `cited_number` (12-162) | 50 | 50 |  | right | a public hearing to consider amending Title 12, “Licensing and Regulation,” Chapter 16, Ta… |
| 148 | 1494 | 2021-08-24 | 2888 | item 31 by `text+series` (1.000 over 0.000) | 31 | 31 |  | right | Preliminary Engineering Agreement, with the State of Alabama; acting by and through the Al… |
| 149 | 1455 | 2021-06-01 | 3005 | no item (procedural) | none | none |  | right | to go into Executive Session under the provisions of Alabama Codes section 36-25A-7 of the… |
| 150 | 1457 | 2021-06-08 | 2993 | no item (procedural) | none | none |  | right | Whereupon Councilmember Williams made a motion to affirm the status of the proposed action… |
| 151 | 1440 | 2021-04-27 | 3026 | no item (procedural) | none | none |  | right | Whereupon Councilmember Alexander made a motion to affirm the status of the proposed actio… |
| 152 | 1103 | 2018-04-10 | 4510 | item 30 by `cited_number` (13-18) | 30 | 30 |  | right | AN ORDINANCE TO AMEND SECTION 3A-3-29 OF THE GENERAL CODE OF THE |
| 153 | 1136 | 2018-10-30 | 4164 | no item (procedural) | none | 1 | none | right | Councilmember Parker made a motion which was seconded by Councilmember Williams to close t… |
| 154 | 698 | 2013-11-05 | 7540 | item 16 by `cited_number` (97-183) | 16 | 16 |  | right | AN ORDINANCE TO AMEND “THE BUSINESS LICENSE CODE OF THE CITY OF BIRMINGHAM, ALABAMA”, AS A… |
| 155 | 714 | 2013-12-10 | 7483 | item 53 by `cited_number` (718-13) | 53 | 53 |  | right | amending Resolution No. 718-13 to change the date of the District 4 Holiday Celebration th… |
