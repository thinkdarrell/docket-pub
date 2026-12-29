# The final sample, for the operator (M9)

357 rows from the held meetings (`held_out` and `reserve`) of 2013, 2018 and 2021, 71 meetings: 275 proposed links, 60 votes left unlinked, 22 votes proposed no item. The rules were fixed before the draw. Every row was read blind by two readers who did not see each other's work or the proposal; they gave the same answer on every row, so no third reading was made. The readings were committed before the proposals were opened. Each verdict below is the M9 session's proposal, made from the minutes; it is not a ruling. The `operator` column of `final-sample.tsv` is empty and is yours. The figures are in `m9-figures.txt`.

As proposed, beside each threshold:

| method | rows | right | wrong | cannot tell | threshold `ceil(0.95 n)` | |
|---|---|---|---|---|---|---|
| `consent_section` | 100 | 97 | 2 | 1 | 95 | at or above the threshold |
| `amount` | 40 | 37 | 3 | 0 | 38 | below the threshold |
| `case_number` | 40 | 40 | 0 | 0 | 38 | at or above the threshold |
| `cited_number` | 14 | 14 | 0 | 0 | 14 | fewer than 20 rows |
| `text` | 60 | 59 | 1 | 0 | 57 | at or above the threshold |
| `text+order` | 11 | 7 | 4 | 0 | 11 | fewer than 20 rows |
| `text+series` | 10 | 10 | 0 | 0 | 10 | fewer than 20 rows |

- Over the methods with 20 rows or more (consent_section, amount, case_number, text): as drawn 233 of 240 right (97.08%), threshold 233 (`ceil(0.97 n)`): at or above. Weighted by each method's share of the 3,747 links proposed in the held meetings: 96.96%, threshold 97.0%: below.
- Over every method: as drawn 264 of 275 right (96.00%), threshold 267 (`ceil(0.97 n)`): below. Weighted by each method's share of the 3,782 links proposed in the held meetings: 96.89%, threshold 97.0%: below.
- Votes proposed no item that should have had a link: 8 of 22 (an error counted apart).
- Votes left unlinked that should have had a link: 13 of 60; held `cannot tell` 1. This is the make-up of the hand-rulings queue and does not decide the bar.

# Rows not proposed right, by kind

## Links proposed that are wrong (10)

By method: `consent_section` 2; `amount` 3; `text` 1; `text+order` 4.

**A consent item voted by itself after the consent vote; the item is a stub no unit took** (1: rows 49)

### Row 49: vote 4267, clip 1122, 2018-07-31: `wrong`

- The minutes: “BE IT RESOLVED by the Council of the City of Birmingham that the employee ‘EXPENSE’ of the following be and the same is hereby approved for payment:”
- Proposed: is item 57 among the matters the consent vote adopted? item 57 by `consent_section` (3 consent items): “A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Read: A no, B no
- Kind of miss: a consent item voted by itself after the consent vote; the item is a stub no unit took (the item side's and the consent rule's).
- Item 57 is `A Resolution approving the itemized expense accounts of city employees`, a consent item that names nobody. The consent agenda's vote is tally 1, at offset 68388. The item's document is Resolution No. 1717-18, printed at 319677 after tally 56 with a motion and a roll call of its own: at this meeting the consent resolutions were moved one by one. No unit could take a stub of nine words, so the consent vote was given it with two other leftovers (`3 consent items`). Both readers answered no.

**A consent item the minutes list as withdrawn in a note after the adjournment** (1: rows 113)

### Row 113: vote 7650, clip 684, 2013-09-17: `wrong`

- The minutes: “NOTE: The following matters were withdrawn: A Resolution determining that the building or structure located at 813 – 37th Place North, Birmingham, to be unsafe”
- Proposed: is item 38 among the matters the consent vote adopted? item 38 by `consent_section` (48 consent items): “A Resolution determining that the building or structure located at 813 – 37th Place North, Birmingham, to be unsafe, a public nuisance, and directing that it be demolished. (Submitted by the Mayor) (Recommended by the Director of …”
- Read: A no, B no
- Kind of miss: a consent item the minutes list as withdrawn in a note after the adjournment (the consent rule's).
- Item 38 is the demolition of 813 – 37th Place North. A speaker appeared about it (`Agenda Item No. 38`), the consent agenda was reconsidered, and the note after the signatures at the end of the minutes lists the resolution among the matters withdrawn. Its document is not printed in the consent stretch. The agenda does not print WITHDRAWN on it, and the rule of M4 reads the clerk's headings `THE FOLLOWING MATTER(S) WERE ...`, not this note. Both readers answered no.

**The unit takes in matters only listed before the motion** (1: rows 194)

### Row 194: vote 7972, clip 645, 2013-03-05: `wrong`

- The minutes: “by appropriating $9,000,000.00 to Street Resurfacing, funds to be repaid from bond proceeds,” be deferred to the regular meeting Tuesday, March 12, 2013”
- Proposed: item 49 by `amount` (33750.00): “ITEM 49. Resolution approving the appointment of Banks, Finley, White and Company, Birmingham, in an amount not to exceed $33,750.00, to provide auditing services in connection with the Official Statement for the City's Series 201…”
- Read: A 11, B 11: “An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2013 by appropriating $9,000,000.00 to Non Departmental – Transfer to Fund 102 Capital Improvement Fund and “TO FURTHER AMEND THE CAPITAL …”
- Kind of miss: the unit takes in matters only listed before the motion (the reader of passages').
- The vote defers the ordinance amending the General Fund and Capital Fund budgets by $9,000,000.00 for street resurfacing, which is item 11. The vote's unit begins at the end of the vote before and so takes in the list under `THE FOLLOWING MATTER(S) WERE REFERRED TO THE COMMITTEE OF THE WHOLE`, which names the Banks, Finley, White appointment `in an amount not to exceed $33,750.00`; that amount stands in item 49 alone, and `amount` gave the vote item 49. By words item 11 scores 0.930 and item 49 0.928. Both readers answered 11. The kind is the one row 103 of the rehearsal showed.

**An amount that stands in another document too (the same travel sum for another traveller)** (2: rows 215, 263)

### Row 215: vote 4561, clip 1096, 2018-03-06: `wrong`

- The minutes: “Desmond Wilson, Media Specialist, City Council, Washington, DC, $1,685.70, March 10-13, 2018 to attend National League of Cities Congressional City Conference”
- Proposed: item 47 by `amount` (1685.70): “A Resolution approving the following Advanced Expense Accounts: (Submitted by the Mayor) (Recommended by the Director of Finance)** Steven Hoyt, Councilor, City Council, Washington, District of Columbia, $3,544.64, March 11-14, 20…”
- Read: A none, B none
- Kind of miss: an amount that stands in another document too (the same travel sum for another traveller) (the matcher's).
- Resolution No. 446-18, advance accounts of Hilliard, Jones, Parker (Orlando, Montgomery), Perry and Wilson, introduced after the listed business and adopted by unanimous consent (tallies 4 and 5). Item 47 is the consent resolution of advance accounts of Hoyt, O’Quinn, Parker (Washington), Pettway and others, printed in the consent stretch at offset 74175. `$1,685.70` is Parker's sum in item 47 and Perry's and Wilson's in No. 446-18: the same conference, the same sum, other travellers. No name of No. 446-18 but Parker's is in the agenda's text. By words item 47 scores 0.574. Both readers answered none: a resolution from the floor. This row and row 263 are the two votes of one unit.

### Row 263: vote 4560, clip 1096, 2018-03-06: `wrong`

- The minutes: “Desmond Wilson, Media Specialist, City Council, Washington, DC, $1,685.70, March 10-13, 2018 to attend National League of Cities Congressional City Conference”
- Proposed: item 47 by `amount` (1685.70): “A Resolution approving the following Advanced Expense Accounts: (Submitted by the Mayor) (Recommended by the Director of Finance)** Steven Hoyt, Councilor, City Council, Washington, District of Columbia, $3,544.64, March 11-14, 20…”
- Read: A none, B none
- Kind of miss: an amount that stands in another document too (the same travel sum for another traveller) (the matcher's).
- The motion for unanimous consent on Resolution No. 446-18; the same unit as row 215, which see.

**A stub item of three words scores high by words** (1: rows 261)

### Row 261: vote 7522, clip 701, 2013-11-19: `wrong`

- The minutes: “Declaration of Vacation executed by WF Real Property Resources and Mortgage Realty, LLC, being the owners”
- Proposed: item 41 by `text` (0.804 over 0.546): “ITEM 41 Public Purpose Parker”
- Read: A 2, B 2: “A Resolution assenting to the vacation of approximately 12,500 square feet of right-of-way situated between 60th Street South and 61st Street South and also between 1st Avenue South and Georgia Road, on behalf of WF Real Property …”
- Kind of miss: a stub item of three words scores high by words (the item side's and the matcher's).
- Resolution No. 2154-13, Case No. SUB 2013-00032, assenting to a vacation on behalf of WF Real Property Resources and Mortgage Realty, LLC: item 2, which names the same owners. The link proposed is item 41, stored as `ITEM 41 Public Purpose Parker`, 29 characters: its three words stand in almost any unit (a `public` way, a public `purpose`, `Parker` in the roll call), so it scores 0.804 over 0.546 in a unit of 8,829 characters, where item 2 scores 0.525. `thin_text` did not refuse it. Both readers answered 2.

**Like items of one series, and agenda order chose** (4: rows 240, 132, 259, 311)

### Row 240: vote 7606, clip 687, 2013-10-01: `wrong`

- The minutes: “AN ORDINANCE TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014”
- Proposed: item 49 by `text+order` (0.983 over 0.967): “An Ordinance “TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Read: A 38, B 38: “An Ordinance “TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Kind of miss: like items of one series, and agenda order chose (the matcher's).
- Ordinance No. 13-126, the General Bond Debt Reserve Fund budget: item 38. The meeting adopts the fund budgets of one fiscal year one after another, and the agenda lists each in the same words but the fund's name. Item 38 scores highest by words (0.983) and item 49, the Debt Service Fund, second (0.967); no lead, so agenda order chose, and it chose item 49 for this vote and for rows 132, 259 and 311. The Debt Service Fund's own vote is row 205, left unlinked. Both readers answered 38.

### Row 132: vote 7607, clip 687, 2013-10-01: `wrong`

- The minutes: “AN ORDINANCE TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014”
- Proposed: item 49 by `text+order` (0.980 over 0.967): “An Ordinance “TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Read: A 39, B 39: “An Ordinance” TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2014” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Kind of miss: like items of one series, and agenda order chose (the matcher's).
- Ordinance No. 13-127, the Tax Increment Financing Fund budget: item 39, which scores highest by words (0.980 over item 49's 0.967). Agenda order chose item 49. See row 240. Both readers answered 39.

### Row 259: vote 7609, clip 687, 2013-10-01: `wrong`

- The minutes: “AN ORDINANCE TO ADOPT THE HIGHWAY IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014”
- Proposed: item 49 by `text+order` (0.967 over 0.967): “An Ordinance “TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Read: A 41, B 41: “An Ordinance “TO ADOPT THE HIGHWAY IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Kind of miss: like items of one series, and agenda order chose (the matcher's).
- Ordinance No. 13-129, the Highway Improvement Fund budget: item 41, which ties item 49 by words (0.967 each). Agenda order chose item 49. See row 240. Both readers answered 41.

### Row 311: vote 7610, clip 687, 2013-10-01: `wrong`

- The minutes: “AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014”
- Proposed: item 49 by `text+order` (0.972 over 0.967): “An Ordinance “TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Read: A 42, B 42: “An Ordinance “TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Kind of miss: like items of one series, and agenda order chose (the matcher's).
- Ordinance No. 13-130, the Fuel Tax Fund budget: item 42, which scores highest by words (0.972 over item 49's 0.967). Agenda order chose item 49. See row 240. Both readers answered 42.


## Links held `cannot tell` (1)

A row that cannot be settled is not right.

**The item's document is not in the minutes' print** (1: rows 112)

### Row 112: vote 7911, clip 654, 2013-03-26: `cannot tell`

- The minutes: “Janice Johnson-Browne Survey: Tuxedo Park $970.29”
- Proposed: is item 33 among the matters the consent vote adopted? item 33 by `consent_section` (38 consent items): “An Ordinance authorizing the Mayor to execute a Quit Claim Deed to Janice Johnson-Browne in the amount of $983.78, for the sale of property legally described as Lot 39, Block 8, according to the Survey Tuxedo Park, as recorded in …”
- Read: A no, B no
- Kind of miss: the item's document is not in the minutes' print (the minutes').
- Items 30 to 33 are four quit claim deeds to Janice Johnson-Browne for the same lot, three for $970.29 (accounts 2801, 2802, 2803) and item 33 for $983.78 (account 2573). The minutes print three ordinances in the consent stretch, Nos. 13-53, 13-54 and 13-55, with accounts 2801, 2802 and 2803; `983`, `2573` and an Ordinance No. 13-56 are nowhere in the minutes, and the next ordinance printed is 13-57. Item 33 is not among the matters the minutes list as withdrawn. Both readers answered no with `unsure`, each noting that a fourth ordinance may have been adopted and left out of the print. The minutes' words do not show the item adopted and do not show it dropped, so the session holds it `cannot tell`, which is not right.


## Votes proposed no item that should have had a link (8)

An error counted apart from the links. Seven of the eight are one election on two days; whether a vote on appointing a nominee that fails takes the appointment's item is the operator's to rule: the conventions say the vote that makes the appointment takes it, and both readers read these so.

**A vote on appointing a nominee, read as procedural** (7: rows 350, 321, 185, 331, 340, 300, 352)

### Row 350: vote 7854, clip 662, 2013-04-30: `should link`

- The minutes: “The Council voted on the appointment of Sheila Tyson, as recommended by the Administration Committee”
- Proposed: no item (procedural)
- Read: A 28, B 28: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- Under the heading `ELECTION TO FILL COUNCIL DISTRICT 6 VACANCY` the council votes on the name the committee recommended; the motion is declared NOT adopted. It is a vote on the appointment itself, and item 28 is `A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat`. The conventions: the vote that makes the appointment takes the appointment's item. The reader of passages gave it the role `procedural`; its passage also holds a motion to lay the resolution on the table and a suspension of the rules. Both readers answered 28.

### Row 321: vote 7856, clip 662, 2013-04-30: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor”
- Proposed: no item (procedural)
- Read: A 28, B 28: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- After the nominations were closed, the vote on appointing the first nominee, declared `the motion to appoint Varick Taylor NOT adopted`. Item 28, as row 350. Both readers answered 28.

### Row 185: vote 7857, clip 662, 2013-04-30: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on appointing James Stewart”
- Proposed: no item (procedural)
- Read: A 28, B 28: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- The vote on appointing the second nominee, declared NOT adopted. Item 28, as row 350. Both readers answered 28.

### Row 331: vote 7866, clip 662, 2013-04-30: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson”
- Proposed: no item (procedural)
- Read: A 28, B 28: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- The vote on appointing the third nominee, declared NOT adopted. Item 28, as row 350. Both readers answered 28.

### Row 340: vote 7831, clip 663, 2013-05-07: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor”
- Proposed: no item (procedural)
- Read: A 45, B 45: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- The meeting of the week after prints the same election in the same words (clip 663, 2013-05-07): the vote on appointing Varick Taylor, declared NOT adopted. Item 45 there is the appointment to the vacant District 6 seat. Both readers answered 45.

### Row 300: vote 7832, clip 663, 2013-05-07: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on appointing James Stewart”
- Proposed: no item (procedural)
- Read: A 45, B 45: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- Clip 663: the vote on appointing James Stewart, declared NOT adopted. Item 45, as row 340. Both readers answered 45.

### Row 352: vote 7833, clip 663, 2013-05-07: `should link`

- The minutes: “Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson”
- Proposed: no item (procedural)
- Read: A 45, B 45: “A Resolution appointing a representative to the fill the unexpired term of the vacant District 6 Birmingham City Council seat. (Submitted by Council President Royal, Chairman, Administration Committee) (Recommended by the Administ…”
- Kind of miss: a vote on appointing a nominee, read as procedural (the reader of passages').
- Clip 663: the vote on appointing Sheila Tyson, declared NOT adopted. Item 45, as row 340. Both readers answered 45.

**A substitute motion to amend, read as procedural** (1: rows 276)

### Row 276: vote 7449, clip 715, 2013-12-17: `should link`

- The minutes: “Councilmember Scales made a substitute motion to change the linear feet to 5,000 feet which motion was seconded by Councilmember Hoyt”
- Proposed: no item (procedural)
- Read: A 1, B 1: “An Ordinance amending Title Two “Zone Districts,” Article II “Commercial Classifications,” Section 1, Subsection 2.21, Section 3, Subsection 2.38; Article III “Industrial Classifications,” Section 2, Subsection 2.21, and Title III…”
- Kind of miss: a substitute motion to amend, read as procedural (the reader of passages').
- At the public hearing on the ordinance adding `Payday Loans (Deferred Presentment) and Title Loans` to the zoning ordinance, a motion to amend it to 2,000 linear feet and a substitute motion to make it 5,000, voted and declared NOT adopted. A motion to amend takes the item of its document, and item 1 is that ordinance (0.867 by words). The reader of passages gave the vote the role `procedural`. Both readers answered 1.


## Votes left unlinked that should have had a link (13)

The make-up of the hand-rulings queue; this does not decide the bar. By year: 2013 2 of 20, 2018 2 of 20, 2021 9 of 20.

**A series of like items, none clear of the others** (4: rows 90, 205, 214, 342)

### Row 90: vote 4395, clip 1115, 2018-06-19: `should link`

- The minutes: “ORDINANCE TO ADOPT THE STORM WATER FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2019”
- Proposed: no link (`two_or_more`)
- Read: A 16, B 16: “An Ordinance “TO FURTHER AMEND THE STORM WATER FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2019,” as presented by the Mayor on May 1, 2018 with amendments. (Submitted by the Mayor and the City Council) (Recommended by the Dire…”
- Kind of miss: a series of like items, none clear of the others (the matcher's).
- Ordinance No. 18-89, the Storm Water Fund budget for the fiscal year ending June 30, 2019: item 16. The fund budgets of the year are like items: by words item 20 scores 0.962, item 16 0.909, item 10 0.891. `two_or_more`. Both readers answered 16 (item 38, the Stormwater Appeals Board, is another matter).

### Row 205: vote 7616, clip 687, 2013-10-01: `should link`

- The minutes: “AN ORDINANCE TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014”
- Proposed: no link (`two_or_more`)
- Read: A 49, B 49: “An Ordinance “TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014,” as presented by the Mayor on May 14, 2013. (Submitted by the Mayor) (Recommended by the Director of Finance)**”
- Kind of miss: a series of like items, none clear of the others (the matcher's).
- Ordinance No. 13-136, the Debt Service Fund budget: item 49, the item agenda order gave to four other fund budgets of the same meeting (rows 132, 240, 259, 311). In its own unit (4,633 characters, with the budget's table) items 39, 42, 47 and 41 score 0.980 to 0.967 and item 49 0.967. `two_or_more`. Both readers answered 49.

### Row 214: vote 4548, clip 1099, 2018-03-20: `should link`

- The minutes: “OBLIGATION WARRANT, SERIES 2018 LRSRF-02 OF THE CITY OF BIRMINGHAM, ALABAMA IN A MAXIMUM PRINCIPAL AMOUNT NOT TO EXCEED $467,000”
- Proposed: no link (`two_or_more`)
- Read: A 36, B 36: “An Ordinance to provide for the issuance of one General Obligation Warrant, Series 2018 LRSRF-02 of the City of Birmingham, Alabama in a maximum principal amount not to exceed $467,000.00, in connection with the loan to the City u…”
- Kind of miss: a series of like items, none clear of the others (the matcher's and the minutes').
- Ordinance No. 18-40, the General Obligation Warrant, Series 2018 LRSRF-02, not to exceed $467,000: item 36. Item 35 is the like ordinance for Series LRSRF-01 (Ordinance No. 18-39, the votes before). The ordinance is printed whole, so the unit is 38,112 characters and four consent stubs of 139 characters score 0.784 each over item 36's 0.628. `two_or_more`. Both readers answered 36, each after reading the agenda's text to tell 35 from 36.

### Row 342: vote 2738, clip 1516, 2021-12-21: `should link`

- The minutes: “The Public Right-of-Way to be vacated contains 12,786 square feet or 0.294 acres.”
- Proposed: no link (`two_or_more`)
- Read: A 51, B 51: “A Resolution assenting to the vacation of 12,786 square feet of the right of way that is located parallel to and between 22nd Street S. and 24th Street S. and perpendicular to and between Powell Avenue so that the owner can consol…”
- Kind of miss: a series of like items, none clear of the others (the matcher's).
- Resolution No. 2332-21, Case No. SUB 2021-00066, the vacation of 12,786 square feet for Norfolk Southern: item 51. Item 53 is a like vacation of 12,715 square feet and item 52 the fee waiver. By words item 51 scores 0.621 and item 53 0.486, a lead of 0.135 where 0.15 is asked. `two_or_more`. Both readers answered 51.

**The true item highest by words, its lead under 0.15** (1: rows 345)

### Row 345: vote 2860, clip 1498, 2021-09-07: `should link`

- The minutes: “For the property located at 4700 Richard Arrington Jr. Blvd N; situated in the NE ¼ of Section 20,”
- Proposed: no link (`two_or_more`)
- Read: A 2, B 2: “An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2020-00012) to change zone district boundaries from CB-1 Contingency Neighborhood Business District to “Q”C-2 Qualified General Commerc…”
- Kind of miss: the true item highest by words, its lead under 0.15 (the matcher's).
- Ordinance No. 2054-G, the rezoning of 4700 Richard Arrington Jr. Blvd N after its public hearing: item 2 (Case No. ZAC2020-00012), which scores 0.567 by words; item 3, the zoning text amendment voted next, scores 0.421, a lead of 0.146 where 0.15 is asked. `two_or_more`. Both readers answered 2 after reading the agenda's text for the address.

**The true item under the floor** (7: rows 151, 257, 288, 304, 324, 329, 332)

### Row 151: vote 7638, clip 684, 2013-09-17: `should link`

- The minutes: “hereby appoints Sheila Tyson to serve the remaining term of the period 2009-2013 for Council District 6.”
- Proposed: no link (`no_candidate`)
- Read: A 58, B 58: “A Resolution appointing one (1) member to fill an unexpired term in the vacant District 6 Birmingham City Council seat. (Submitted and Recommended by Council President Royal)”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 1681-13 appoints the member elected for District 6 to the unexpired term: item 58, `A Resolution appointing one (1) member to fill an unexpired term in the vacant District 6 Birmingham City Council seat`, which names no person and scores 0.269, the highest of the meeting. `no_candidate`. Both readers answered 58.

### Row 257: vote 2746, clip 1516, 2021-12-21: `should link`

- The minutes: “to the Board of Directors of the Birmingham Civil Rights Institute, Inc. for a term expiring September 1, 2023, be and hereby is confirmed”
- Proposed: no link (`no_candidate`)
- Read: A 112, B 112: “ITEM 112. ADDENDUM ITEM TO MAKE APPOINTMENTS TO THE CIVIL RIGHTS INSTITUTE A Resolution appointing ten (10) members to the Board of Directors of the Birmingham Civil Rights Institute as appointed by the board, two (2) members to f…”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 2338-21 confirming appointments to the board of the Birmingham Civil Rights Institute: addendum item 112, which the sheet lists. It scores 0.431, the highest of the meeting. `no_candidate`. Both readers answered 112 with `addendum`.

### Row 288: vote 2862, clip 1498, 2021-09-07: `should link`

- The minutes: “7, Section 14 of the City of Birmingham Zoning Ordinance, Ordinance No. 15-133, as amended, is hereby amended to read as follows: SECTION 14. NONCONFORMING SIGNS”
- Proposed: no link (`no_candidate`)
- Read: A 3, B 3: “An Ordinance adopting the proposed amendment to Title 1, Chapter 7, Section 14 of the City of Birmingham Zoning Ordinance, filed by the Department of Planning, Engineering & Permits, and the hearing of all interested parties, (Cas…”
- Kind of miss: the true item under the floor (the matcher's).
- Ordinance No. 21-146 amending Title 1, Chapter 7, Section 14 of the zoning ordinance (nonconforming signs): item 3, the amendment of the same section (Case No. ZAC2021-00014), which scores 0.350, the highest of the meeting: the ordinance prints the new section's text, the item its title. `no_candidate`. Both readers answered 3.

### Row 304: vote 2789, clip 1508, 2021-11-02: `should link`

- The minutes: “I recommend the above appropriation in the amount of $36,018.00.”
- Proposed: no link (`no_candidate`)
- Read: A 5, B 5: “CONSENT ITEM 5. An Ordinance "TO AMEND THE DONATIONS FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2022", by appropriating $2,500.00 to Zion City NA, $5,000.00 to Roebuck Springs NA, $10,000.00 to Huffman NA, $3,518.00 to Pine K…”
- Kind of miss: the true item under the floor; the minutes print the document as a table (the matcher's and the minutes').
- Ordinance No. 21-175, `TO FURTHER AMEND THE DONATION FUND BUDGET`, voted by itself. Item 5 is the donations fund ordinance whose nine sums in the agenda's text ($2,500.00, $5,000.00, $10,000.00, $3,518.00, $2,500.00, $2,500.00, $2,500.00, $2,500.00, $5,000.00) add to $36,018.00, the sum the Mayor recommends in the minutes; item 3 is the like ordinance of $6,000. The budget table is printed letter by letter, so item 5 scores 0.281 and item 3 0.483. `no_candidate`. Both readers answered 5.

### Row 324: vote 2901, clip 1492, 2021-08-17: `should link`

- The minutes: “Declaration of Vacation executed by the Arlington Redevelopment LLC, being the owner”
- Proposed: no link (`no_candidate`)
- Read: A 6, B 6: “A Resolution assenting to the vacation of 5,001 square feet of the alleyway that is located parallel to and between 22th Street S. and Arlington Avenue S. and perpendicular to and between Red Mountain Expressway and 23rd Street S,…”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 1334-21, Case No. SUB 2021-00037, the vacation of 5,001 square feet of alley for Arlington Redevelopment LLC: item 6, which scores 0.443 in a unit of 6,954 characters; item 7, the agreement of the same owner, 0.363. `no_candidate`. Both readers answered 6.

### Row 329: vote 2821, clip 1504, 2021-10-12: `should link`

- The minutes: “controlled by the Guaranteed Energy Cost Savings Act, ALA. CODE § 41-16-143 (the “Act”); and”
- Proposed: no link (`no_candidate`)
- Read: A 29, B 29: “A Resolution authorizing the Mayor to investigate and prosecute any and all potential claims that the City may have in civil litigation in connection with qualified providers that have contracted with the City of Birmingham pursua…”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 1801-21 on claims under the Guaranteed Energy Cost Savings Act, voted by itself: item 29, a consent item of 1,723 characters, which scores 0.272, the highest of the meeting. `no_candidate`. Both readers answered 29 after reading the agenda's text to tell 28 from 29.

### Row 332: vote 2816, clip 1505, 2021-10-19: `should link`

- The minutes: “adopt and approve the Division “G” Multi-Jurisdictional Hazard Mitigation Plan and is immediately made effective on, October 19, 2021.”
- Proposed: no link (`no_candidate`)
- Read: A 31, B 31: “A Resolution adopting the Division “G” Multi-Jurisdictional Hazard Mitigation Plan as a requirement to fulfill the requirements set forth by the Disaster Mitigation Act of 2000, filed by the Department of Planning, Engineering and…”
- Kind of miss: the true item under the floor (the matcher's).
- Resolution No. 1848-21 adopting the Division “G” Multi-Jurisdictional Hazard Mitigation Plan: item 31, the only item with those words, which scores 0.476, 0.024 under the floor. `no_candidate`. Both readers answered 31.

**The item is a stub** (1: rows 326)

### Row 326: vote 2955, clip 1484, 2021-07-20: `should link`

- The minutes: “Michael Pickett, Lieutenant, Police Department, Washington, DC, $1,080.89, July 28-29, 2021 to attend Executive Meetings.”
- Proposed: no link (`no_candidate`)
- Read: A 57, B 57: “CONSENT ITEM 57. ADDENDUM A Resolution approving the advanced expense accounts of city employees.”
- Kind of miss: the item is a stub (the item side's).
- Resolution No. 1183-21, the advance account of one employee, adopted by a roll call of its own straight after Resolution No. 1182-21, which is addendum item 56 (the advance accounts of Fields and others). Addendum item 57 is `A Resolution approving the advanced expense accounts of city employees`, which names nobody; the addendum is not in the agenda's text. The other like item, 48, is Resolution No. 1171-21 in the consent stretch. Both readers answered 57 with `unsure`. The session holds it `should link` on the order of the minutes (56, then 57); the operator may hold it `cannot tell`.


## Votes left unlinked held `cannot tell` (1)

**An addendum item listed with no text** (1: rows 70)

### Row 70: vote 4537, clip 1100, 2018-03-27: `cannot tell`

- The minutes: “Dan Johnson, Landfill Supervisor, Public Works, Orange Beach, AL, $867.78, April 2-4, 2018 to attend Solid Waste Association of North America”
- Proposed: no link (`no_candidate`)
- Read: A none, B none
- Kind of miss: an addendum item listed with no text (the item side's).
- Resolution No. 590-18, an advance account introduced after item 44 and adopted by unanimous consent. The sheet lists `ADDENDUM ITEM 45.` with no text, and the agenda's text prints no addendum; several resolutions from the floor follow item 44 and nothing shows which, if any, is item 45. At another meeting of the sample (row 326) an addendum item is an advance account. Both readers answered none with `unsure`. No link was proposed; whether one should have been cannot be told from the minutes.


## Rows a reader marked `unsure` that are proposed right (5)

- Row 99 (clip 1100, 2018-03-27, vote 4532): proposed no link (`no_candidate`); read A none, B none. A resolution of condolence `to be prepared by Councilor Hilliard`, from the floor, in the meeting of row 70: the readers' doubt is item 45, listed with no text. A courtesy resolution prepared after the meeting is not an agenda item; read none, no link proposed.
- Row 103 (clip 684, 2013-09-17, vote 7650): is item 52 among the matters the consent vote adopted? proposed item 52 by `consent_section` (48 consent items); read A yes, B yes. A consent row. Resolution No. 1725-13, the held-over advance accounts, is printed `made part of the consent agenda` between tallies 11 and 12, after the held-over resolutions of items 49 to 51; item 52 is the held-over advance accounts item. One reader's doubt was only that the agenda gives item 52 no names.
- Row 158 (clip 1122, 2018-07-31, vote 4335): proposed no link (`no_candidate`); read A none, B none. Resolution No. 1726-18 congratulating Tyrone Ward, from the floor at the end of the meeting; the doubt is `ITEM 64`, listed with no text beside items 65 and 66 on the Youth Leadership Council. Read none, no link proposed.
- Row 282 (clip 663, 2013-05-07, vote 7834): proposed no item (procedural); read A none, B none. A motion that nominations be reopened, declared NOT adopted (clip 663). The conventions name the motion to close nominations as procedural, by the operator's ruling of 2026-12-29, and do not name the motion to reopen them; both readers read it the same way, one with `unsure`. Proposed no item; read none.
- Row 327 (clip 662, 2013-04-30, vote 7858): proposed no item (procedural); read A none, B none. The same motion to reopen nominations in clip 662. Proposed no item; read none, one reader `unsure`.

A question for the operator, not a miss: the motion to reopen nominations (rows 282 and 327) is held procedural here, as the motion to close them is by the ruling of 2026-12-29. If it takes the appointment's item, these two are `no_item` votes that should have linked.

# Twenty rows proposed right, for the operator's own eye

Chosen by program: the rows proposed `right`, put in the order of the md5 of `fixes-final-check:<row number>`, and the first twenty taken. Nobody picked them.

### Row 143: vote 7464, clip 715, 2013-12-17, tally index 17

- The minutes (the reading's quotation): “condolences to the family of Henry Young to be prepared by Councilmember Kimberly Rafferty”
- Proposed: no link (`no_candidate`)
- Read: A none, B none
- The readers' notes: Resolution 2379-13 of condolences, from the floor; tally 16 unanimous consent, tally 17 its adoption; no item and no agenda text holds Young or condolences: not on the agenda as listed | tally 17 adopts condolence Resolution 2379-13 introduced from the floor; not among the listed items nor in the agenda text (searched Henry Young, condolences); not on the agenda as listed

### Row 190: vote 4506, clip 1104, 2018-04-17, tally index 5

- The minutes (the reading's quotation): “Sybil Scarbrough, Administration Assistant, Mayor’s Office, Cleveland, OH, $1,872.66, April”
- Proposed: no link (`no_candidate`)
- Read: A none, B none
- The readers' notes: Resolution 787-18, an ADVANCE account for Scarbrough, brought by unanimous consent after the consent vote: not on the agenda as listed; Scarbrough, 1,872.66 and Black Public Administrators are in no item and not in the agenda text. Items 80 and 82 (advanced expense accounts) are Resolutions 783-18 and 785-18 in the consent stretch, by the agenda order; item 82 has no names and is the nearest other candidate. Tally 5 is the unanimous consent motion | Resolution No. 787-18, advance account of Sybil Scarbrough, tally 5 is the unanimous consent motion on it; not on the agenda as listed: no item holds Scarbrough, agenda text searched (Scarbrough, Sybil, 1,872) 0 places; items 79-82 are other expense resolutions adopted in the consent stretch

### Row 86: vote 4571, clip 1092, 2018-02-13, tally index 0

- The minutes (the reading's quotation): “Agent, for a period of one (1) year, from Red River Specialties LLC, Shreveport, LA, for the Public Works Department, be and the same hereby is accepted and approved”
- Proposed: is item 13 among the matters the consent vote adopted? item 13 by `consent_section` (23 consent items): “A Resolution accepting and approving the bid of Red River Specialties LLC, Shreveport, Louisiana, for pesticides, fertilizers, and soil amendments, as needed at the unit prices on file in the Office of the Purchasing Agent, for a …”
- Read: A yes, B yes
- The readers' notes: Resolution 286-18 at 12186, before tally 0 (the consent vote); no tally of its own; searched Red River, Shreveport | Resolution 286-18 printed in the consent stretch before tally 0 (the first tally); no tally of its own; searched Red River, pesticides (seven like resolutions, this the Red River one)

### Row 59: vote 4240, clip 1126, 2018-08-28, tally index 0

- The minutes (the reading's quotation): “COST: $4,425.12 ACCT# 8468 CON2015-00123”
- Proposed: is item 39 among the matters the consent vote adopted? item 39 by `consent_section` (50 consent items): “A Resolution fixing a special assessment in the amount of $4,425.12 against the property located at 2301 Eufaula Avenue, Birmingham, for the cost incurred for the demolition of an unsafe building or structure. (Submitted by the Ma…”
- Read: A yes, B yes
- The readers' notes: special assessment for 2301 Eufaula Avenue printed at 51000-52600, in the consent stretch before tally 0; no tally of its own; searched 4,425.12 and Eufaula (2316 and 2222 Eufaula are other items) | document at 51070-52537 ($4,425.12, 2301 Eufaula Avenue), before tally 0 (consent vote at 144937), no tally of its own; searched Eufaula, 4,425.12, 4425.12

### Row 239: vote 4140, clip 1141, 2018-11-20, tally index 3

- The minutes (the reading's quotation): “a BOLD Services Agreement with the Create Birmingham, under which Create Birmingham, as part of the City’s Building Opportunities for Lasting Development”
- Proposed: item 16 by `amount` (117000.00): “A Resolution approving and authorizing the Mayor to execute a BOLD Program Agreement with Create Birmingham, under which Create Birmingham, as part of the City’s Building Opportunities for Lasting Development (“BOLD”) program, wil…”
- Read: A 16, B 16
- The readers' notes: Res. 2525-18, Create Birmingham, training for entrepreneurs in Pratt-Ensley and North Birmingham, $117,000.00; voted by itself at tally 3; other BOLD items name other parties; searched Create Birmingham, 117,000 | Resolution 2525-18, Create Birmingham, $117,000.00, own tally 3; item 16 consent-marked but voted by itself; agenda read ($117,000.00 stands in item 16); searched Create Birmingham

### Row 212: vote 2902, clip 1492, 2021-08-17, tally index 5

- The minutes (the reading's quotation): “Vacation Fee in the amount of $40,141.36 for case SUB2021-00037 (proposed Arlington”
- Proposed: item 7 by `amount` (40141.36): “A Resolution approving and authorizing the Mayor to execute an agreement with Arlington Redevelopment LLC, under which Arlington Redevelopment LLC will agree to undertake certain infrastructure improvements in the public right-of-…”
- Read: A 7, B 7
- The readers' notes: tally 5 is the adoption of Res. 1335-21, the agreement with Arlington Redevelopment LLC (infrastructure improvements in lieu of the vacation fee), item 7; the vacation itself (item 6) was tally 4; searched Arlington Redevelopment, SUB2021-00037 | Resolution 1335-21, agreement waiving the vacation fee for infrastructure improvements, own tally 5; item 7 is the agreement, item 6 the vacation itself (Resolution 1334-21, tally 4)

### Row 139: vote 7665, clip 682, 2013-09-03, tally index 5

- The minutes (the reading's quotation): “Part of Address: 711 Rex Lake Road, Birmingham, Alabama, 35094”
- Proposed: item 58 by `text` (0.813 over 0.445): “An Ordinance annexing into the City of Birmingham a 1.25 acre tract of land located at 711 Rex Lake Road in unincorporated Jefferson County, as petitioned by United States Steel Corporation, a Delaware Corporation (formerly known …”
- Read: A 58, B 58
- The readers' notes: ordinance 13-111 annexing United States Steel land at 711 Rex Lake Road; tally 5 is the unanimous consent motion on it, same document; item 58 | Ordinance 13-111, annexation petitioned by United States Steel, 711 Rex Lake Road; motion for unanimous consent on it.

### Row 242: vote 4280, clip 1122, 2018-07-31, tally index 14

- The minutes (the reading's quotation): “for the Alabama Department of Economic and Community Affairs Emergency Solutions Grant Program funding in the amount of up to $200,000.00”
- Proposed: item 13 by `amount` (200000.00): “A Resolution authorize the Mayor to enter into an agreement for the Alabama Department of Economic and Community Affairs Emergency Solutions Grant Program funding in the amount of up to $200,000.00. Upon award of said grant the Ma…”
- Read: A 13, B 13
- The readers' notes: Resolution 1673-18, own tally 14; item 13 same ADECA ESG grant and amount; agenda read at CONSENT ITEM 13 | Res 1673-18, own tally 14; item 13 same grant and amount

### Row 202: vote 2801, clip 1507, 2021-10-26, tally index 1

- The minutes (the reading's quotation): “Case No. ZAC2021-00013 ORDINANCE NO. 2056-G BE IT ORDAINED by the Council of the City of Birmingham as follows:”
- Proposed: item 3 by `case_number` (ZAC202100013): “An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2021-00013) to change zone district boundaries from D-3 Single Family District to “Q”I-1 Qualified Light Manufacturing District, filed …”
- Read: A 3, B 3
- The readers' notes: rezoning ordinance 2056-G, Case No. ZAC2021-00013, D-3 to Q I-1, adopted by its own tally 1 after the public hearing; item 3 has the same case number | Ordinance No. 2056-G, Case No. ZAC2021-00013, D-3 to Q I-1, called up for public hearing and adopted at tally 1 (one tally in the unit); item 3 holds the same case number; searched ZAC2021: 1 place, in this unit

### Row 14: vote 4260, clip 1123, 2018-08-07, tally index 0

- The minutes (the reading's quotation): “claim arising from an on-the-job injury on or about March 23, 2015 to employee Randolph Rogers.”
- Proposed: is item 55 among the matters the consent vote adopted? item 55 by `consent_section` (85 consent items): “A Resolution authorizing the City Attorney, upon her recommendation, to settle all claims against the City for Plaintiff’s claims arising from an on- the-job injury occurring on or about March 23, 2015, pursuant to the provisions …”
- Read: A yes, B yes
- The readers' notes: settlement resolution ($60,000, ledger 001-042-02300-527-045) printed at 104200, in the consent stretch before tally 0; no tally of its own; searched March 23, 2015 and 60,000 | resolution printed at 104400 in the consent stretch before tally 0 (the first tally), $60,000 and ledger 001-042-02300-527-045 match; no tally of its own; searched March 23, 2015 / 60,000 / on-the-job injury, one place each

### Row 105: vote 4116, clip 1142, 2018-11-27, tally index 0

- The minutes (the reading's quotation): “888 44th Street North in the City of Birmingham, more particularly described as:”
- Proposed: is item 32 among the matters the consent vote adopted? item 32 by `consent_section` (47 consent items; disposed: 21645 21646): “A Resolution determining that the building or structure located at 888 – 44th Street North, Birmingham, to be unsafe, a public nuisance, and directing that it be demolished. (Submitted by the Mayor) (Recommended by the Director of…”
- Read: A yes, B yes
- The readers' notes: demolition document printed at 102162 in the consent stretch before tally 0; no tally of its own; searched 888, 44th Street | demolition resolution for 888 44th Street North stands at about 102160, before tally 0 (the consent vote), no roll call of its own; searched 888, 44th Street

### Row 355: vote 2744, clip 1516, 2021-12-21, tally index 12

- The minutes (the reading's quotation): “and heartfelt prayers to the family of Deacon Charles Chancellor, Sr. His life was a portrait of”
- Proposed: no link (`no_candidate`)
- Read: A none, B none
- The readers' notes: unanimous consent motion on Resolution 2339-21 (Deacon Charles Chancellor, Sr.); condolence resolution from the floor, not on the agenda as listed: no item holds it (items searched: condolence, passing; agenda searched for the name, condolence, passing, memory, tribute: 0 places) | Res 2339-21 condolence resolution, tally 12 the unanimous consent motion on it; not on the agenda as listed: no item holds Chancellor or condolence, agenda text searched, 0 places

### Row 258: vote 4559, clip 1096, 2018-03-06, tally index 3

- The minutes (the reading's quotation): “Property Address: 4108 Richard Arrington Jr., Boulevard, Birmingham, Alabama 35212.”
- Proposed: item 10 by `text` (0.737 over 0.282): “A Resolution authorizing the exercise of the City of Birmingham’s power of eminent domain to acquire real property located at 4108 Richard Arrington Jr., Boulevard Birmingham, Alabama 35212 for urban renewal purposes. (Submitted b…”
- Read: A 10, B 10
- The readers' notes: Res 445-18, eminent domain, 4108 Richard Arrington Jr Blvd; own tally 3; same address as item 10 | Resolution No. 445-18, eminent domain to acquire 4108 Richard Arrington Jr. Boulevard, adopted at tally 3; item 10 is the same address and matter; searched Richard Arrington and eminent domain: 1 place each, in this unit

### Row 195: vote 7458, clip 715, 2013-12-17, tally index 11

- The minutes (the reading's quotation): “Agreement with Lewis Communications, Inc. under which Lewis will establish within the City a facility located at 2030 1st Avenue North”
- Proposed: item 13 by `amount` (375000.00): “A Resolution authorizing the Mayor to execute a Project Agreement with Lewis Communications, Inc. under which Lewis will establish within the City a facility located at 2030 1st Avenue North in which it will employ initially not l…”
- Read: A 13, B 13
- The readers' notes: Resolution 2374-13 adopted at tally 11 on a motion to adopt; item 13 same party, address and matter; searched Lewis Communications | tally 11 adopts Resolution 2374-13, Project Agreement with Lewis Communications, 2030 1st Avenue North, $375,000; searched Lewis Communications

### Row 110: vote 7798, clip 665, 2013-05-21, tally index 0

- The minutes (the reading's quotation): “616 15th Place SW & Garage in the City of Birmingham, more particularly described as:”
- Proposed: is item 51 among the matters the consent vote adopted? item 51 by `consent_section` (48 consent items; disposed: 42309): “A Resolution determining that the building or structure located at 616 – 15th Place S.W. and Garage, Birmingham, to be unsafe, a public nuisance, and directing that it be demolished. (Submitted by the Mayor) (Recommended by the Di…”
- Read: A yes, B yes
- The readers' notes: demolition resolution for 616 15th Place SW and Garage stands in the consent stretch before tally 0; the address occurs once only, no tally of its own | demolition resolution for 616 15th Place SW and Garage stands at about 89900, before tally 0 (the consent vote), no roll call of its own; searched 616, 15th Place

### Row 68: vote 3012, clip 1454, 2021-05-25, tally index 1

- The minutes (the reading's quotation): “payment to CSX Transportation, Inc., Atlanta, GA, in the amount of $12,360.00, for the annual renewal fee for real estate – land only”
- Proposed: is item 21 among the matters the consent vote adopted? item 21 by `consent_section` (17 consent items): “A Resolution approving payment to CSX Transportation, Inc., Atlanta, Georgia, in the amount of $12,360.00, for the annual renewal fee for real estate – land only, in accordance with Section 3-1-7 of the Birmingham City Code. [G/L …”
- Read: A yes, B yes
- The readers' notes: Resolution No. 765-21 printed at about 34440, between tally 0 and consent tally 1, no tally of its own; searched CSX and 12,360: one place each | Res 765-21 CSX payment stands in consent stretch between tally 0 and tally 1; no tally of its own; searched CSX, 12,360

### Row 127: vote 7661, clip 682, 2013-09-03, tally index 0

- The minutes (the reading's quotation): “1304 1st Avenue West in the City of Birmingham, more particularly described as: LOT 7 BLK 18 COMPTON RISING”
- Proposed: is item 69 among the matters the consent vote adopted? item 69 by `consent_section` (75 consent items): “A Resolution determining that the building or structure located at 1304 – 1st Avenue West, Birmingham, to be unsafe, a public nuisance, and directing that it be demolished. (Submitted by the Mayor) (Recommended by the Director of …”
- Read: A yes, B yes
- The readers' notes: demolition resolution 1654-13 for 1304 1st Avenue West stands at offset 95191 before tally 0, the consent vote; no tally of its own; searched 1304 (other hits are weed-list addresses) | Resolution 1654-13, 1304 1st Avenue West, stands among the consent resolutions before tally 0, no tally of its own. Searched 1304, 1st Avenue West.

### Row 273: vote 4105, clip 1143, 2018-12-04, tally index 1

- The minutes (the reading's quotation): “A portion of public right of way known as 24th Court North, according to the Map of North Birmingham, Block 307,”
- Proposed: item 5 by `case_number` (SUB201800033): “A Resolution assenting to the vacation of 7,356 square feet of 24th Court North (between Finley Boulevard and 24th Avenue North), on behalf of Mitchell Properties-Birmingham 23rd St, LLC, owners, so that Truckworx can expand their…”
- Read: A 5, B 5
- The readers' notes: Res. 2635-18, Case No. SUB 2018-00033, vacation of 24th Court North for Mitchell Properties-Birmingham 23rd St, LLC; adoption at tally 1; searched Mitchell Properties, SUB 2018-00033, 24th Court | Res 2635-18, Case SUB 2018-00033, vacation of 24th Court North for Mitchell Properties-Birmingham 23rd St, LLC; own roll call; item 6 is the other vacation (Henrietta Road)

### Row 164: vote 7668, clip 682, 2013-09-03, tally index 8

- The minutes (the reading's quotation): “which increases the amount to be paid to the contractor to $285,000.00, inclusive of any reimbursable expenses, to provide architectural and engineering design services for the Police”
- Proposed: item 88 by `amount` (285000.00): “A Resolution approving the amended appointment of Exford Architects, LLC, Birmingham, in the additional amount of $69,100.00 which increases the amount to be paid to the contractor to $285,000.00, inclusive of any reimbursable exp…”
- Read: A 88, B 88
- The readers' notes: resolution 1677-13 picked up from the table, Exford Architects, Police West Precinct, $285,000.00; items 87 and 88 begin alike, agenda was read: 87 is $310,150.00 Fountain Heights (tally 7), 88 is $285,000.00 Police West Precinct | Resolution 1677-13, Exford Architects, Police West Precinct, to $285,000.00; item 87 is the like resolution to $310,150.00 (Resolution 1676-13, tally 7). Picked up from the table.

### Row 318: vote 7806, clip 665, 2013-05-21, tally index 9

- The minutes (the reading's quotation): “Whereupon Councilmember Austin made a motion that said ordinance be adopted as amended which motion was seconded by Councilmember Abbott”
- Proposed: item 1 by `cited_number` (04-96): “An Ordinance to regulate towing and vehicle immobilization services within the City, to create licensing requirements, general operating standards for towing and vehicle immobilization services, and limit fees charged to the publi…”
- Read: A 1, B 1
- The readers' notes: adoption as amended of Ordinance 13-81 (towing and vehicle immobilization); item 1; the title occurs once in the minutes, key lines of the long unit show one ordinance only | tally 9 is the adoption as amended of Ordinance 13-81 (towing and vehicle immobilization) after the unanimous consent motion at tally 8; key lines of the long unit read; searched the title

# Every row

| n | clip | date | vote | proposed | A | B | verdict | the minutes (the reading's quotation, cut) |
|---|---|---|---|---|---|---|---|---|
| 1 | 673 | 2013-07-09 | 7732 | no link (`no_candidate`) | none | none | right | hereby salute the life of Private First Class Errol “Elijah” Duran Aster Milliard, our hom… |
| 2 | 1508 | 2021-11-02 | 2787 | item 31? item 31 by `consent_section` (37 consent items) | yes | yes | right | 4013 Fairmont Place in the City of Birmingham, more particularly described as: LOTS 16-17 … |
| 3 | 1104 | 2018-04-17 | 4496 | item 68? item 68 by `consent_section` (77 consent items) | yes | yes | right | Electric Company, Birmingham, Alabama, in the amount of $5,930.00, for the purchase of |
| 4 | 1491 | 2021-08-10 | 2916 | item 8 by `text` (0.921 over 0.473) | 8 | 8 | right | AN ORDINANCE TO REQUIRE LOGGING OPERATIONS TO OBTAIN A PERMIT |
| 5 | 1418 | 2021-02-09 | 3128 | item 37? item 37 by `consent_section` (49 consent items) | yes | yes | right | A Resolution fixing a special assessment in the amount of $10,552.00 against the property … |
| 6 | 703 | 2013-12-03 | 7497 | item 19? item 19 by `consent_section` (62 consent items) | yes | yes | right | Location: 752 ATTALLA PL 35224 Account: 97309 Cost: $293.95 |
| 7 | 1497 | 2021-08-31 | 2867 | item 61? item 61 by `consent_section` (56 consent items) | yes | yes | right | 821 4th Court West in the City of Birmingham, more particularly described as: |
| 8 | 1100 | 2018-03-27 | 4535 | item 6 by `text` (0.892 over 0.321) | 6 | 6 | right | for a Special Retail Liquor License 160 to be used at BridgeStreet, 213 Richard Arrington … |
| 9 | 1505 | 2021-10-19 | 2814 | item 9? item 9 by `consent_section` (35 consent items) | yes | yes | right | 111 Parcel ID: 22-23-4-15-11.000-RR; Batch No: L-18 Legal: LOTS 2204 2206 & 2208 M A MAY L… |
| 10 | 1099 | 2018-03-20 | 4553 | item 57? item 57 by `consent_section` (90 consent items) | yes | yes | right | COST: $3,231.16 ACCT# 8333 CON2014-00147 |
| 11 | 1497 | 2021-08-31 | 2867 | item 28? item 28 by `consent_section` (56 consent items) | yes | yes | right | CADILLAC CAR 4-DOOR COLOR: WHITE TAG: UNKNOWN VIN: UNKNOWN located at 3707 4TH ST W, 35207… |
| 12 | 1085 | 2018-01-09 | 4621 | item 17? item 17 by `consent_section` (54 consent items) | yes | yes | right | CAVALIER COLOR: GREEN TAG: UNKNOWN VIN: 1G1JC1240VM152709 located at 948 GARRETT DR, 35235… |
| 13 | 1120 | 2018-07-17 | 4347 | item 85? item 85 by `consent_section` (93 consent items; disposed: 23078) | yes | yes | right | payment to Paul Pierce Auto Paint and Body, Birmingham, AL in the amount of $1232.20 to au… |
| 14 | 1123 | 2018-08-07 | 4260 | item 55? item 55 by `consent_section` (85 consent items) | yes | yes | right | claim arising from an on-the-job injury on or about March 23, 2015 to employee Randolph Ro… |
| 15 | 702 | 2013-11-26 | 7516 | item 71? item 71 by `consent_section` (55 consent items; disposed: 40646) | yes | yes | right | ‘EXPENSE’ accounts of the following be and the same is hereby approved for payment: Roy Br… |
| 16 | 687 | 2013-10-01 | 7599 | item 7? item 7 by `consent_section` (75 consent items; disposed: 41126 41130) | yes | yes | right | Location: 7627 OPORTO MADRID BLVD S 35206 |
| 17 | 1420 | 2021-02-23 | 3116 | item 8? item 8 by `consent_section` (23 consent items) | yes | yes | right | A Resolution fixing a special assessment in the amount of $12,678.52 against the property … |
| 18 | 665 | 2013-05-21 | 7809 | no link (`no_candidate`) | none | none | right | does hereby extend heartfelt condolences to the family of Master Tytiwaan Ard |
| 19 | 1497 | 2021-08-31 | 2867 | item 19? item 19 by `consent_section` (56 consent items) | yes | yes | right | PONTIAC FIREBIRD COLOR: UNKNOWN TAG: UNKNOWN VIN: UNKNOWN located at 820 10TH ST N, 35204 … |
| 20 | 1433 | 2021-03-23 | 3072 | item 2 by `case_number` (ZAC202000024) | 2 | 2 | right | BIRMINGHAM” (Case No. ZAC2020-00024) to change zone district boundaries from R-3 Single Fa… |
| 21 | 1502 | 2021-10-05 | 2831 | item 45? item 45 by `consent_section` (78 consent items) | yes | yes | right | building or structure located at 1644 Martin Avenue, Ensley in the City of Birmingham, mor… |
| 22 | 630 | 2013-01-02 | 8034 | item 6? item 6 by `consent_section` (5 consent items) | yes | yes | right | WHEREAS, the City and Metro Changers desire to amend the Contract in the amount of $399,67… |
| 23 | 1421 | 2021-03-02 | 3101 | item 4 by `amount` (70000.00) | 4 | 4 | right | A Resolution approving and authorizing the Mayor to execute a BOLD Program Agreement with … |
| 24 | 1517 | 2021-12-29 | 2732 | item 8? item 8 by `consent_section` (20 consent items) | yes | yes | right | GMC TRUCK COLOR: RED TAG: UNKNOWN VIN: UNKNOWN located at 6901 66TH ST S, 35212 Parcel ID … |
| 25 | 703 | 2013-12-03 | 7497 | item 9? item 9 by `consent_section` (62 consent items) | yes | yes | right | William Cochran for a Division I Dance Permit to be used at Cochran’s Lounge Bar, 2604 – 1… |
| 26 | 1125 | 2018-08-21 | 4249 | item 41? item 41 by `consent_section` (60 consent items) | yes | yes | right | Engineering and Permits is hereby directed to cause such building or structure to be demol… |
| 27 | 1131 | 2018-09-25 | 4207 | item 13? item 13 by `consent_section` (26 consent items) | yes | yes | right | 4 DR CAR COLOR: BROWN RUST TAG: UNKNOWN VIN: UNKNOWN located at 8 2ND ST N, 35204 Parcel I… |
| 28 | 653 | 2013-03-19 | 7924 | item 9? item 9 by `consent_section` (35 consent items) | yes | yes | right | Location: 948 MARTINWOOD DR N 35235 Account: 96667 Cost: $695.65 |
| 29 | 1502 | 2021-10-05 | 2830 | no link (`no_candidate`) | none | none | right | Kelvin Datcher, Director of External Affairs, Mayor’s Office, Atlanta, GA, $576.72, Octobe… |
| 30 | 664 | 2013-05-14 | 7815 | item 33? item 33 by `consent_section` (52 consent items) | yes | yes | right | 2713 34th Avenue North in the City of Birmingham, more particularly described as: |
| 31 | 1105 | 2018-04-24 | 4490 | item 57? item 57 by `consent_section` (107 consent items) | yes | yes | right | 000_04220.542-001 District #2 Discretionary Projects $ (6,000.00) |
| 32 | 1433 | 2021-03-23 | 3070 | item 46? item 46 by `consent_section` (43 consent items) | yes | yes | right | A Resolution approving payment to The Hon Company, LLC, Atlanta, Georgia, for the purchase… |
| 33 | 1100 | 2018-03-27 | 4521 | item 11? item 11 by `consent_section` (33 consent items) | yes | yes | right | 4 DOOR HONDA ACCORD COLOR: SILVER TAG: UNK/VIN: UNK located at 1321 |
| 34 | 1123 | 2018-08-07 | 4260 | item 81? item 81 by `consent_section` (85 consent items) | yes | yes | right | purchase of Asbestos Abatement, as needed at unit prices on file in the office of the |
| 35 | 666 | 2013-05-28 | 7783 | item 15? item 15 by `consent_section` (89 consent items) | yes | yes | right | YUKON TRUCK, BLACK, TAG AM21586, VIN NONE, located at 5984 GEORGIA RD 35212 |
| 36 | 1104 | 2018-04-17 | 4496 | item 50? item 50 by `consent_section` (77 consent items) | yes | yes | right | 1301 2nd Avenue West |
| 37 | 1100 | 2018-03-27 | 4521 | item 32? item 32 by `consent_section` (33 consent items) | yes | yes | right | Collision Repair, LLC Adamsville , AL in the amount of $1193.40 for wreck repair to automo… |
| 38 | 631 | 2013-01-08 | 8032 | item 59? item 59 by `consent_section` (71 consent items) | yes | yes | right | XPEDX, Birmingham, AL, for City Stores Warehouse, be and the same hereby is accepted and a… |
| 39 | 1105 | 2018-04-24 | 4490 | item 39? item 39 by `consent_section` (107 consent items) | yes | yes | right | 182 Parcel ID: 22-35-2-15-07.000-RR Batch No.: R-14 |
| 40 | 1492 | 2021-08-17 | 2897 | item 16? item 16 by `consent_section` (33 consent items) | yes | yes | right | I recommend the above appropriation in the amount of $1,500.00. |
| 41 | 1122 | 2018-07-31 | 4270 | item 5 by `cited_number` (1632-18) | 5 | 5 | right | revoking the Certificates of Public Necessity and Convenience issued to Birmingham Metro C… |
| 42 | 1142 | 2018-11-27 | 4116 | item 15? item 15 by `consent_section` (47 consent items; disposed: 21645 21646) | yes | yes | right | to purchase trash containers for the Ensley Highland Neighborhood Association in conjuncti… |
| 43 | 1085 | 2018-01-09 | 4621 | item 26? item 26 by `consent_section` (54 consent items) | yes | yes | right | 1625 34th Street, Ensley in the City of Birmingham, more particularly described as: LOT 6 … |
| 44 | 662 | 2013-04-30 | 7847 | item 58 by `amount` (18634.72) | 58 | 58 | right | of Travel Designers, Inc., Birmingham in an amount not to exceed $18,634.72 to arrange for… |
| 45 | 1092 | 2018-02-13 | 4571 | item 19? item 19 by `consent_section` (23 consent items) | yes | yes | right | International, Inc., Charlotte, NC, in the amount of $4,800.00, for various medical suppli… |
| 46 | 685 | 2013-09-24 | 7626 | item 25? item 25 by `consent_section` (72 consent items) | yes | yes | right | Location: 1400 17TH ST SW 35211 |
| 47 | 665 | 2013-05-21 | 7798 | item 34? item 34 by `consent_section` (48 consent items; disposed: 42309) | yes | yes | right | 910 6th Street North in the City of Birmingham, more particularly described as: |
| 48 | 1126 | 2018-08-28 | 4240 | item 32? item 32 by `consent_section` (50 consent items) | yes | yes | right | Engineering and Permits is hereby directed to cause such building or structure to be demol… |
| 49 | 1122 | 2018-07-31 | 4267 | item 57? item 57 by `consent_section` (3 consent items) | no | no | wrong | BE IT RESOLVED by the Council of the City of Birmingham that the employee ‘EXPENSE’ of the… |
| 50 | 673 | 2013-07-09 | 7736 | item 31? item 31 by `consent_section` (38 consent items) | yes | yes | right | WHEREAS, the Woodland Park Neighborhood Association has requested the allocation of $280 t… |
| 51 | 1141 | 2018-11-20 | 4137 | item 43? item 43 by `consent_section` (52 consent items) | yes | yes | right | 3921 George Avenue in the City of Birmingham, more particularly described as: |
| 52 | 1121 | 2018-07-24 | 4345 | item 10? item 10 by `consent_section` (45 consent items; disposed: 22965) | yes | yes | right | submitted by Shop the Kloset LLC to the City of Birmingham, Alabama, dated July 3, 2018 fo… |
| 53 | 1096 | 2018-03-06 | 4557 | item 1 by `text` (0.898 over 0.438) | 1 | 1 | right | Sidewalks,” of the General Code of the City Of Birmingham, 1980, to add a new article for … |
| 54 | 715 | 2013-12-17 | 7448 | item 20? item 20 by `consent_section` (20 consent items) | yes | yes | right | amount of up to Six Thousand One Hundred Thirty and No/100 Dollars ($6,130.00), may be |
| 55 | 1454 | 2021-05-25 | 3012 | item 15? item 15 by `consent_section` (17 consent items) | yes | yes | right | be and hereby is amended to remove the following parcels due to satisfaction of weed asses… |
| 56 | 684 | 2013-09-17 | 7655 | no link (`no_candidate`) | none | none | right | a resolution expressing condolences to the family of Lavelle Sam Anderson to be prepared b… |
| 57 | 1087 | 2018-01-23 | 4604 | item 5? item 5 by `consent_section` (81 consent items) | yes | yes | right | 3 Parcel ID: 29-02-3-06-02.000-RR Batch No.: B-14 Legal: LOT 9 BLK 17 WALKER LAND COS ADD … |
| 58 | 1096 | 2018-03-06 | 4556 | item 30? item 30 by `consent_section` (45 consent items) | yes | yes | right | COST: $2,782.64 ACCT# 8322 CON2013-00208 |
| 59 | 1126 | 2018-08-28 | 4240 | item 39? item 39 by `consent_section` (50 consent items) | yes | yes | right | COST: $4,425.12 ACCT# 8468 CON2015-00123 |
| 60 | 1125 | 2018-08-21 | 4249 | item 64? item 64 by `consent_section` (60 consent items) | yes | yes | right | Sales Corporation, Chicago, IL, in the amount of $40,242.95, for the Stryker Stair-PRO (62… |
| 61 | 1104 | 2018-04-17 | 4496 | item 81? item 81 by `consent_section` (77 consent items) | yes | yes | right | Carolyn Adams, Training and Development Manager, Municipal Court, Atlanta, GA, |
| 62 | 715 | 2013-12-17 | 7448 | item 14? item 14 by `consent_section` (20 consent items) | yes | yes | right | the agreement with Engineering Design Technologies, Inc., Birmingham, AL, in the additiona… |
| 63 | 1105 | 2018-04-24 | 4490 | item 36? item 36 by `consent_section` (107 consent items) | yes | yes | right | 39 Parcel ID: 22-35-3-21-17.000-RR Batch No.: Q-15 |
| 64 | 1142 | 2018-11-27 | 4116 | item 44? item 44 by `consent_section` (47 consent items; disposed: 21645 21646) | yes | yes | right | 2649 Pike Road, Ensley in the City of Birmingham, more particularly described as: |
| 65 | 631 | 2013-01-08 | 8032 | item 57? item 57 by `consent_section` (71 consent items) | yes | yes | right | Central Paper, Homewood, AL for City Stores Warehouse, be and the same hereby is accepted … |
| 66 | 1110 | 2018-05-22 | 4448 | item 27? item 27 by `consent_section` (42 consent items; disposed: 23690) | yes | yes | right | The Board will provide incentives for students for the 2017-2018 school year at Huffman Ac… |
| 67 | 1433 | 2021-03-23 | 3069 | no item (procedural) | none | none | right | made a motion to affirm the status of the proposed actions contained on the agenda |
| 68 | 1454 | 2021-05-25 | 3012 | item 21? item 21 by `consent_section` (17 consent items) | yes | yes | right | payment to CSX Transportation, Inc., Atlanta, GA, in the amount of $12,360.00, for the ann… |
| 69 | 1092 | 2018-02-13 | 4571 | item 21? item 21 by `consent_section` (23 consent items) | yes | yes | right | Gas and Supply of Birmingham, LLC, Birmingham, AL, in the amount of $643.50, for various m… |
| 70 | 1100 | 2018-03-27 | 4537 | no link (`no_candidate`) | none | none | cannot tell | Dan Johnson, Landfill Supervisor, Public Works, Orange Beach, AL, $867.78, April 2-4, 2018 |
| 71 | 1418 | 2021-02-09 | 3128 | item 23? item 23 by `consent_section` (49 consent items) | yes | yes | right | A Resolution determining that the building or structure located at 5313 Avenue I, Birmingh… |
| 72 | 1502 | 2021-10-05 | 2831 | item 33? item 33 by `consent_section` (78 consent items) | yes | yes | right | deliver an agreement with Positive Maturity, Inc., in an amount not to exceed Twenty-nine … |
| 73 | 1122 | 2018-07-31 | 4301 | item 34 by `amount` (3046.00) | 34 | 34 | right | ADDRESS: 5404 Lewisburg Road |
| 74 | 1121 | 2018-07-24 | 4338 | no link (`no_candidate`) | none | none | right | pause in its deliberations to honor Ms. Dora U. Sims upon the occasion of her designation … |
| 75 | 635 | 2013-01-29 | 8015 | item 15? item 15 by `consent_section` (26 consent items) | yes | yes | right | authorized to enter into an Agreement whereby Newk’s Express Café is allowed to install on… |
| 76 | 1143 | 2018-12-04 | 4104 | item 52? item 52 by `consent_section` (47 consent items) | yes | yes | right | Sean Edwards, Captain, Police Department, Detroit, MI, $1,052.03, December 11-12, 2018 to … |
| 77 | 1122 | 2018-07-31 | 4326 | item 61 by `case_number` (ZAC201800009) | 61 | 61 | right | Case No. ZAC2018-00009: The Council of the City of Birmingham will hold a public hearing t… |
| 78 | 1125 | 2018-08-21 | 4249 | item 6? item 6 by `consent_section` (60 consent items) | yes | yes | right | 000_04220.542-001 District #2 Discretionary Projects $ (10,000.00) |
| 79 | 1143 | 2018-12-04 | 4111 | item 53 by `text` (0.852 over 0.340) | 53 | 53 | right | it hereby directs that notice be given of an election for Member Number 3, Member Number 5… |
| 80 | 1131 | 2018-09-25 | 4207 | item 26? item 26 by `consent_section` (26 consent items) | yes | yes | right | the purchase of Firefighter Turnout Gear as needed at unit prices on file in the office of… |
| 81 | 1121 | 2018-07-24 | 4343 | no link (`no_candidate`) | none | none | right | commending and recognizing Georgia Wilson to be prepared by Councilor Tyson |
| 82 | 1484 | 2021-07-20 | 2944 | item 2? item 2 by `consent_section` (46 consent items) | yes | yes | right | A Resolution granting Operating Authority Permit with one (1) Certificate of Public Necess… |
| 83 | 1122 | 2018-07-31 | 4306 | item 39 by `amount` (14264.74) | 39 | 39 | right | ADDRESS: 1611 31st Avenue North |
| 84 | 1504 | 2021-10-12 | 2820 | item 28 by `text` (0.998 over 0.663) | 28 | 28 | right | claims that the City may have in civil litigation in connection with the presence of a cer… |
| 85 | 1110 | 2018-05-22 | 4448 | item 44? item 44 by `consent_section` (42 consent items; disposed: 23690) | yes | yes | right | ‘ADVANCE’ accounts of the following be and the same is hereby approved for payment: |
| 86 | 1092 | 2018-02-13 | 4571 | item 13? item 13 by `consent_section` (23 consent items) | yes | yes | right | Agent, for a period of one (1) year, from Red River Specialties LLC, Shreveport, LA, for t… |
| 87 | 654 | 2013-03-26 | 7911 | item 22? item 22 by `consent_section` (38 consent items) | yes | yes | right | BLACK 4 DOOR HYUNDAI ACCENTTAG/VIN# NONE located at 1856 ST CHARLES AVE SW 35211, Parcel I… |
| 88 | 675 | 2013-07-23 | 7730 | no link (`no_candidate`) | none | none | right | the Council received an invitation from the A. G. Gaston Boys and Girls Club determining t… |
| 89 | 702 | 2013-11-26 | 7516 | item 4? item 4 by `consent_section` (55 consent items; disposed: 40646) | yes | yes | right | Location: 1026 19TH ST SW 35213 Account: 98802 Cost: $157.85 |
| 90 | 1115 | 2018-06-19 | 4395 | no link (`two_or_more`) | 16 | 16 | should link | ORDINANCE TO ADOPT THE STORM WATER FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2019 |
| 91 | 1120 | 2018-07-17 | 4347 | item 73? item 73 by `consent_section` (93 consent items; disposed: 23078) | yes | yes | right | payment to Thompson Tractor, Birmingham, AL in the amount of $43,706.85 for miscellaneous … |
| 92 | 631 | 2013-01-08 | 8032 | item 18? item 18 by `consent_section` (71 consent items) | yes | yes | right | 1991 WHITE BUICK CENTURY TAG: D46A9 (Handicap)/VIN: NONE located at 2306 STEINER AVE SW 35… |
| 93 | 1504 | 2021-10-12 | 2818 | item 18? item 18 by `consent_section` (62 consent items) | yes | yes | right | CHEVY PICK UP COLOR: WHITE TAG: UNKNOWN VIN: UNKNOWN located at 8317 VASSAR AVE, 35206 Par… |
| 94 | 1120 | 2018-07-17 | 4347 | item 8? item 8 by `consent_section` (93 consent items; disposed: 23078) | yes | yes | right | 4 DOOR CADILLAC COLOR: BLUE TAG: UNKNOWN/VIN: UNKNOWN located at 1503 34TH ST, 35208 Parce… |
| 95 | 703 | 2013-12-03 | 7501 | item 44 by `text` (0.952 over 0.403) | 44 | 44 | right | a Revolving Loan and Security Agreement with the Housing Authority of the Birmingham Distr… |
| 96 | 1127 | 2018-09-04 | 4234 | item 12? item 12 by `consent_section` (48 consent items) | yes | yes | right | 4829 Park Avenue SW |
| 97 | 1491 | 2021-08-10 | 2919 | item 10 by `text` (0.649 over 0.335) | 10 | 10 | right | AN ORDINANCE ASSENTING TO THE ANNEXATION OF TERRITORY |
| 98 | 666 | 2013-05-28 | 7790 | no link (`no_candidate`) | none | none | right | does hereby honor Louise Catharine Wooster posthumously upon the occasion of the 100th Ann… |
| 99 | 1100 | 2018-03-27 | 4532 | no link (`no_candidate`) | none | none | right | condolences to the family of the Reverend Milton McGregor be prepared by Councilor Hilliar… |
| 100 | 1110 | 2018-05-22 | 4448 | item 18? item 18 by `consent_section` (42 consent items; disposed: 23690) | yes | yes | right | 000_04220.542-001 District #2 Discretionary Projects $ (8,250.00) |
| 101 | 653 | 2013-03-19 | 7924 | item 32? item 32 by `consent_section` (35 consent items) | yes | yes | right | the building or structure located at 316 75th Street South in the City of Birmingham, more… |
| 102 | 662 | 2013-04-30 | 7843 | item 48 by `amount` (5185000.00) | 48 | 48 | right | Saiia Construction Company, Inc., 4400 Lewisburg Road, Birmingham, Alabama 35207 be awarde… |
| 103 | 684 | 2013-09-17 | 7650 | item 52? item 52 by `consent_section` (48 consent items) | yes | yes | right | ‘ADVANCE’ accounts of the following be and the same is hereby approved for payment: Harry … |
| 104 | 684 | 2013-09-17 | 7650 | item 2? item 2 by `consent_section` (48 consent items) | yes | yes | right | for a Special Events Retail License 140 to be used at Cask and Drum, October 12, 2013 at 2… |
| 105 | 1142 | 2018-11-27 | 4116 | item 32? item 32 by `consent_section` (47 consent items; disposed: 21645 21646) | yes | yes | right | 888 44th Street North in the City of Birmingham, more particularly described as: |
| 106 | 682 | 2013-09-03 | 7661 | item 63? item 63 by `consent_section` (75 consent items) | yes | yes | right | City Council’s Debriefing Workshop that is being held Saturday, September 7, 2013, at Ruff… |
| 107 | 1501 | 2021-09-28 | 2832 | item 7? item 7 by `consent_section` (53 consent items) | yes | yes | right | Location: 591 64TH ST S 35212 |
| 108 | 1481 | 2021-07-13 | 2956 | item 54? item 54 by `consent_section` (64 consent items) | yes | yes | right | payment to Donohoo Chevrolet, LLC., Fort Payne, AL, for purchase of 2021 Police Pursuit Ta… |
| 109 | 682 | 2013-09-03 | 7664 | item 64 by `text` (0.860 over 0.428) | 64 | 64 | right | the Congressional Gold Medal Ceremony honoring the Four Little Girls that is being held Tu… |
| 110 | 665 | 2013-05-21 | 7798 | item 51? item 51 by `consent_section` (48 consent items; disposed: 42309) | yes | yes | right | 616 15th Place SW & Garage in the City of Birmingham, more particularly described as: |
| 111 | 1517 | 2021-12-29 | 2732 | item 4? item 4 by `consent_section` (20 consent items) | yes | yes | right | 4 DR HONDA CAR COLOR: SILVER TAG: UNKNOWN VIN: UNKNOWN located at 8 22ND AVE W, 35204 Parc… |
| 112 | 654 | 2013-03-26 | 7911 | item 33? item 33 by `consent_section` (38 consent items) | no | no | cannot tell | Janice Johnson-Browne Survey: Tuxedo Park $970.29 |
| 113 | 684 | 2013-09-17 | 7650 | item 38? item 38 by `consent_section` (48 consent items) | no | no | wrong | NOTE: The following matters were withdrawn: A Resolution determining that the building or … |
| 114 | 685 | 2013-09-24 | 7626 | item 76? item 76 by `consent_section` (72 consent items) | yes | yes | right | ADDRESS: 519 Omega Street |
| 115 | 1099 | 2018-03-20 | 4553 | item 66? item 66 by `consent_section` (90 consent items) | yes | yes | right | COST: $6,218.08 ACCT# 8342 CON2014-00237 |
| 116 | 1143 | 2018-12-04 | 4104 | item 15? item 15 by `consent_section` (47 consent items) | yes | yes | right | 04280.542-001 District 9 Discretionary Projects (500.00) 800-001 Transfer to Fund 031 Neig… |
| 117 | 1497 | 2021-08-31 | 2875 | item 48 by `amount` (10000.00) | 48 | 48 | right | High Speed Rail Conference to be held on or around November 1st, 2021 - March 31st, 2022, … |
| 118 | 645 | 2013-03-05 | 7964 | item 27? item 27 by `consent_section` (40 consent items) | yes | yes | right | 352 Irving Street Sherman Heights in the City of Birmingham, more particularly described a… |
| 119 | 702 | 2013-11-26 | 7516 | item 50? item 50 by `consent_section` (55 consent items; disposed: 40646) | yes | yes | right | ADDRESS: 1313 Avenue I Ensley |
| 120 | 1502 | 2021-10-05 | 2831 | item 22? item 22 by `consent_section` (78 consent items) | yes | yes | right | Location: 417 MILLVALE ST 35224 |
| 121 | 654 | 2013-03-26 | 7919 | item 43 by `amount` (30867.00) | 43 | 43 | right | Contracting Company Inc., 828 Bridgeview Drive, Alpine, AL 35014, for Highland Golf and Te… |
| 122 | 1505 | 2021-10-19 | 2814 | item 44? item 44 by `consent_section` (35 consent items) | yes | yes | right | Lee Frazier, City Clerk, City Clerk, Riverside, CA, $.00, October 21-25, 2021 to attend Bo… |
| 123 | 1481 | 2021-07-13 | 2956 | item 42? item 42 by `consent_section` (64 consent items) | yes | yes | right | that a permit may be issued to ELLIS BAPTISTE to conduct necessary and required repairs at… |
| 124 | 1481 | 2021-07-13 | 2956 | item 59? item 59 by `consent_section` (64 consent items) | yes | yes | right | payment to Samson Equipment Company, Birmingham, AL, for the purchase of Elgin Broom Bear … |
| 125 | 687 | 2013-10-01 | 7599 | item 8? item 8 by `consent_section` (75 consent items; disposed: 41126 41130) | yes | yes | right | Location: 504 FRANCES ST 35211 |
| 126 | 1516 | 2021-12-21 | 2737 | item 94? item 94 by `consent_section` (102 consent items) | yes | yes | right | ADDRESS: 9113 14th Avenue North |
| 127 | 682 | 2013-09-03 | 7661 | item 69? item 69 by `consent_section` (75 consent items) | yes | yes | right | 1304 1st Avenue West in the City of Birmingham, more particularly described as: LOT 7 BLK … |
| 128 | 685 | 2013-09-24 | 7626 | item 68? item 68 by `consent_section` (72 consent items) | yes | yes | right | ADDRESS: 1832 Ethel Avenue |
| 129 | 666 | 2013-05-28 | 7783 | item 31? item 31 by `consent_section` (89 consent items) | yes | yes | right | 1996 MERCURY GRAND MARQUIS, SILVER, TAG CAC3374 GA, VIN NONE, located at 5801 GEORGIA RD 3… |
| 130 | 1141 | 2018-11-20 | 4137 | item 46? item 46 by `consent_section` (52 consent items) | yes | yes | right | 1305 Westminster Place NOV 20 2018 33 in the City of Birmingham, more particularly describ… |
| 131 | 1484 | 2021-07-20 | 2954 | item 56 by `amount` (1141.95) | 56 | 56 | right | Ed Fields, Chief Strategist, Mayor’s Office, Washington, DC, $1,141.95, July 27-29, 2021 t… |
| 132 | 687 | 2013-10-01 | 7607 | item 49 by `text+order` (0.980 over 0.967) | 39 | 39 | wrong | AN ORDINANCE TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING J… |
| 133 | 715 | 2013-12-17 | 7457 | item 9 by `text` (0.984 over 0.508) | 9 | 9 | right | AN ORDINANCE AUTHORIZING THE ISSUANCE, EXECUTION, SALE AND DELIVERY OF $4,225,000 PRINCIPA… |
| 134 | 703 | 2013-12-03 | 7503 | item 48 by `amount` (400000.00) | 48 | 48 | right | with the Birmingham Zoo, Inc., Birmingham, AL, for fiscal year ending June 30, 2014, in an… |
| 135 | 679 | 2013-08-20 | 7697 | item 13 by `case_number` (ZAC201300013) | 13 | 13 | right | Located at 6001 Crestwood Blvd; and situated in the NW¼ of Section 27, Township 17-S, Rang… |
| 136 | 1484 | 2021-07-20 | 2952 | item 54 by `cited_number` (2349-20) | 54 | 54 | right | No. 2349-20, adopted by the Council December 8, 2021, approving the application of Santos … |
| 137 | 685 | 2013-09-24 | 7631 | item 40 by `amount` (150000.00 1959686.20 2566187.00 756500.80) | 40 | 40 | right | appropriating $1,959,686.20 to Non Departmental, Transfer to Fund 102 Capital Improvement … |
| 138 | 635 | 2013-01-29 | 8012 | no link (`no_candidate`) | none | none | right | expressing sympathy to the family of Jewel Bates Heard to be prepared by Councilmember Kim… |
| 139 | 682 | 2013-09-03 | 7665 | item 58 by `text` (0.813 over 0.445) | 58 | 58 | right | Part of Address: 711 Rex Lake Road, Birmingham, Alabama, 35094 |
| 140 | 1508 | 2021-11-02 | 2797 | item 18 by `amount` (500000.00) | 18 | 18 | right | that the Mayor be and hereby is authorized to explore funding for the NUSFL football leagu… |
| 141 | 1491 | 2021-08-10 | 2922 | item 13 by `amount` (25000.00) | 13 | 13 | right | authorized to execute and deliver an agreement with State of Alabama Ballet, Inc. (hereina… |
| 142 | 715 | 2013-12-17 | 7462 | item 40 by `case_number` (ZAC201300023) | 40 | 40 | right | Case No. ZAC2013-00023: The Council of the City of Birmingham will hold a public hearing t… |
| 143 | 715 | 2013-12-17 | 7464 | no link (`no_candidate`) | none | none | right | condolences to the family of Henry Young to be prepared by Councilmember Kimberly Rafferty |
| 144 | 654 | 2013-03-26 | 7912 | item 52 by `text` (0.940 over 0.259) | 52 | 52 | right | Improvement Bonds (Methodist Home for the Aging), Series 2013, in an aggregate principal a… |
| 145 | 1421 | 2021-03-02 | 3112 | item 25 by `case_number` (SUB202000065) | 25 | 25 | right | to the vacation of 1,500 square feet of the alleyway that is located parallel to and betwe… |
| 146 | 1143 | 2018-12-04 | 4115 | no link (`no_candidate`) | none | none | right | to be paid to S & W Electric, to provide the installation of Christmas Lights on the North… |
| 147 | 682 | 2013-09-03 | 7672 | no link (`no_candidate`) | none | none | right | Jose Perry, Administrative Assistant, City Council, Atlanta, GA, $571.52 September 10-12, … |
| 148 | 702 | 2013-11-26 | 7519 | item 37 by `text` (0.758 over 0.185) | 37 | 37 | right | hereby appoints William Parker to fill the unexpired term of the vacant District 4 Birming… |
| 149 | 687 | 2013-10-01 | 7590 | no link (`no_candidate`) | none | none | right | heartfelt condolences to the family of Attorney W.L. Williams, Jr., a proud native son of … |
| 150 | 1122 | 2018-07-31 | 4314 | item 47 by `amount` (6701.08) | 47 | 47 | right | ADDRESS: 4030 29th Street North & Garage |
| 151 | 684 | 2013-09-17 | 7638 | no link (`no_candidate`) | 58 | 58 | should link | appoints Sheila Tyson to serve the remaining term of the period 2009-2013 for Council Dist… |
| 152 | 676 | 2013-07-30 | 7716 | item 14 by `text` (0.580 over 0.128) | 14 | 14 | right | George A. Smith be and he hereby is appointed a member of the Industrial Development Board… |
| 153 | 1122 | 2018-07-31 | 4329 | item 65 by `text` (0.915 over 0.377) | 65 | 65 | right | motion to amend said ordinance to “correct the names in the ordinance,” |
| 154 | 1110 | 2018-05-22 | 4447 | no link (`no_candidate`) | none | none | right | do publicly recognize and commend Mr. Stephen Moode on his retirement |
| 155 | 685 | 2013-09-24 | 7633 | item 85 by `amount` (14920.00 1532.00 6328.00 7060.00) | 85 | 85 | right | Weathertech Distributing Co Inc., Birmingham, AL, for the purchase of one (1) 5 Ton HVAC u… |
| 156 | 1087 | 2018-01-23 | 4613 | item 94 by `case_number` (ZAC201700013) | 94 | 94 | right | February 27, 2018 at 9:30 a.m. in the City Council Chamber, Third Floor, City Hall, to con… |
| 157 | 1122 | 2018-07-31 | 4279 | item 12 by `text+series` (0.818 over 0.500) | 12 | 12 | right | for the Lead-Based Paint Hazard Reduction Grant up to $3,500,000 and Healthy Homes Supplem… |
| 158 | 1122 | 2018-07-31 | 4335 | no link (`no_candidate`) | none | none | right | congratulating Tyrone Ward for 50 years of service for the Public Works Department to be p… |
| 159 | 662 | 2013-04-30 | 7861 | no link (`no_candidate`) | none | none | right | Back to School Rally that is being held in August 2013 is a valuable and worthy event; and |
| 160 | 1105 | 2018-04-24 | 4492 | item 65 by `text` (0.818 over 0.183) | 65 | 65 | right | the agreement with Carter Consulting Corp. for Travel Management Services to provide servi… |
| 161 | 630 | 2013-01-02 | 8035 | item 1 by `case_number` (SUB201200041) | 1 | 1 | right | curve for a distance of 47.86 feet to the POINT OF BEGINNING. Said parcel contains 4,889 s… |
| 162 | 1117 | 2018-07-03 | 4373 | item 20 by `amount` (129681.04 3152900.04) | 20 | 20 | right | submitted by Taylor+Miree Construction, Inc., 11 Dexter Avenue, Birmingham, AL 35213, for … |
| 163 | 1505 | 2021-10-19 | 2813 | item 23 by `amount` (0.60) | 23 | 23 | right | Contract with Terminus Municipal Advisors, LLC, in substantially the same form as on file … |
| 164 | 682 | 2013-09-03 | 7668 | item 88 by `amount` (285000.00) | 88 | 88 | right | which increases the amount to be paid to the contractor to $285,000.00, inclusive of any r… |
| 165 | 664 | 2013-05-14 | 7814 | no link (`no_candidate`) | none | none | right | the Council is justly proud to honor Birmingham Public Library Director, Irene “Renee” Bla… |
| 166 | 701 | 2013-11-19 | 7524 | item 5 by `text` (0.945 over 0.392) | 5 | 5 | right | ALLOW COURTESY SHUTTLE SERVICES FOR EMPLOYERS WITH MORE THAN 15,000 |
| 167 | 677 | 2013-08-06 | 7713 | no link (`no_candidate`) | none | none | right | Mayor to declare the City of Birmingham’s Community Development Department Subrecipient Co… |
| 168 | 1105 | 2018-04-24 | 4489 | no link (`no_candidate`) | none | none | right | 2018, as Lupus Awareness Month in the City of Birmingham. |
| 169 | 1088 | 2018-01-30 | 4599 | no link (`no_candidate`) | none | none | right | John Hilliard, City Councilor, City Council, Charlotte, NC, $797.00, February 2, 2018 for … |
| 170 | 1143 | 2018-12-04 | 4113 | no link (`no_candidate`) | none | none | right | a resolution expressing condolences to the family of the Giles Perkins to be prepared by C… |
| 171 | 1122 | 2018-07-31 | 4317 | item 51 by `text` (0.976 over 0.600) | 51 | 51 | right | from Johnson Controls Fire Protection LP/formally Simplex Grinnell LP, Irondale, AL for th… |
| 172 | 1122 | 2018-07-31 | 4318 | item 52 by `text` (0.949 over 0.200) | 52 | 52 | right | for and the purchase of Safety Shoes and Boots, as needed at unit prices on file in the of… |
| 173 | 1505 | 2021-10-19 | 2804 | item 25 by `amount` (1000000.00) | 25 | 25 | right | documents required for the City to complete and submit a grant application with Bloomberg … |
| 174 | 1121 | 2018-07-24 | 4346 | no link (`no_candidate`) | none | none | right | pause in its deliberations to honor Ms. Dora U. Sims upon the occasion of her designation … |
| 175 | 1104 | 2018-04-17 | 4500 | item 34 by `text` (0.692 over 0.129) | 34 | 34 | right | Nielsen be and she hereby is appointed to the Birmingham Library Board for a term expiring |
| 176 | 1421 | 2021-03-02 | 3109 | item 12 by `amount` (50000.00) | 12 | 12 | right | The Workshop & Rehabilitation Facilities for the Blind and Disabled, Inc. |
| 177 | 662 | 2013-04-30 | 7859 | no link (`no_candidate`) | none | none | right | Music and Movie Festivals that are being held in June and July 2013 are valuable and worth… |
| 178 | 684 | 2013-09-17 | 7649 | no link (`no_candidate`) | none | none | right | hereby calls for the star of Dr. A.G. Gaston and Minnie Gaston remain where it is until fu… |
| 179 | 1105 | 2018-04-24 | 4488 | no link (`no_candidate`) | none | none | right | May, 2018 as Lupus Awareness Month in the City of Birmingham; and |
| 180 | 1126 | 2018-08-28 | 4245 | item 20 by `amount` (161279.00) | 20 | 20 | right | Association to provide for the maintenance, care and control of Oak Hill, Elyton and East … |
| 181 | 1511 | 2021-11-23 | 2774 | item 10 by `text` (0.645 over 0.164) | 10 | 10 | right | Ronald Buford be and he hereby is appointed to the Board of Directors of the Educational B… |
| 182 | 1122 | 2018-07-31 | 4290 | item 23 by `amount` (800.00) | 23 | 23 | right | for the purchase of food and supplies for the Garden Highlands Neighborhood Association’s … |
| 183 | 666 | 2013-05-28 | 7795 | no link (`no_candidate`) | none | none | right | congratulating Circuit Court Judge Houston Brown on being Jefferson County’s first African… |
| 184 | 1087 | 2018-01-23 | 4618 | item 25 by `text` (0.826 over 0.408) | 25 | 25 | right | AN ORDINANCE TO AMEND ARTICLE I, SCHEDULE 083 OF CITY OF BIRMINGHAM BUSINESS LICENSE CODE,… |
| 185 | 662 | 2013-04-30 | 7857 | no item (procedural) | 28 | 28 | should link | Whereupon the Presiding Officer called for the vote on appointing James Stewart and upon t… |
| 186 | 1143 | 2018-12-04 | 4107 | item 6 by `case_number` (SUB201800057) | 6 | 6 | right | All of Henrietta Road lying East of 22nd Street South and West of the Red Mountain Express… |
| 187 | 1088 | 2018-01-30 | 4593 | item 9 by `amount` (26350.00 6587.50) | 9 | 9 | right | to execute the Lease Agreement under which the City will lease approximately 3,100 square … |
| 188 | 662 | 2013-04-30 | 7840 | no link (`no_candidate`) | none | none | right | determining that 1963 Children’s Re-enactment March that is being held Thursday, May 2, 20… |
| 189 | 631 | 2013-01-08 | 8028 | no link (`no_candidate`) | none | none | right | 1 Music and Movie Festival that is being held July 2013 serves a public purpose; and |
| 190 | 1104 | 2018-04-17 | 4506 | no link (`no_candidate`) | none | none | right | Sybil Scarbrough, Administration Assistant, Mayor’s Office, Cleveland, OH, $1,872.66, Apri… |
| 191 | 1421 | 2021-03-02 | 3106 | item 9 by `amount` (90000.00) | 9 | 9 | right | Create Birmingham, under which Create Birmingham, as part of the City’s Building Opportuni… |
| 192 | 1112 | 2018-06-05 | 4421 | no link (`no_candidate`) | none | none | right | It is with feelings of deepest regret, the Council of the City of Birmingham records the p… |
| 193 | 1127 | 2018-09-04 | 4238 | item 2 by `text` (0.924 over 0.210) | 2 | 2 | right | DEPARTMENT’S PARTICIPATION IN THE ALABAMA DRUG ENFORCEMENT |
| 194 | 645 | 2013-03-05 | 7972 | item 49 by `amount` (33750.00) | 11 | 11 | wrong | BUDGET” by appropriating $9,000,000.00 to Street Resurfacing, funds to be repaid from bond… |
| 195 | 715 | 2013-12-17 | 7458 | item 13 by `amount` (375000.00) | 13 | 13 | right | Agreement with Lewis Communications, Inc. under which Lewis will establish within the City… |
| 196 | 1421 | 2021-03-02 | 3099 | no item (procedural) | none | none | right | made a motion to affirm the status of the proposed actions contained on the agenda |
| 197 | 631 | 2013-01-08 | 8019 | item 76 by `amount` (20000.00) | 76 | 76 | right | with McWane, Inc., dba McWane Science Center, Birmingham, AL, in an amount not to exceed $… |
| 198 | 1481 | 2021-07-13 | 2961 | item 69 by `text` (0.894 over 0.222) | 69 | 69 | right | that the City of Birmingham’s Heroism and Valor Ceremony, serves a public purpose and prom… |
| 199 | 1087 | 2018-01-23 | 4608 | item 73 by `case_number` (SUB201700083) | 73 | 73 | right | A right of way vacation of a part of Avenue "G'', Ensley situated in the Southwest quarter… |
| 200 | 1115 | 2018-06-19 | 4408 | item 36 by `text` (0.739 over 0.293) | 36 | 36 | right | appointed to the Birmingham Planning Commission to fill the unexpired term of Dr. Douglas … |
| 201 | 668 | 2013-06-04 | 7782 | item 4 by `text` (0.752 over 0.289) | 4 | 4 | right | WHEREAS, a certain petition signed by M. Renee Hyatt, a sole femme (Widow), being the owne… |
| 202 | 1507 | 2021-10-26 | 2801 | item 3 by `case_number` (ZAC202100013) | 3 | 3 | right | Case No. ZAC2021-00013 ORDINANCE NO. 2056-G BE IT ORDAINED by the Council of the City of B… |
| 203 | 1508 | 2021-11-02 | 2792 | item 11 by `text` (0.974 over 0.351) | 11 | 11 | right | Grant Agreement with the US Department of Homeland Security's FEMA Flood Mitigation Assist… |
| 204 | 1122 | 2018-07-31 | 4273 | item 8 by `text+order` (0.926 over 0.914) | 8 | 8 | right | Authorizing the Issuance of General Obligation Refunding Bonds, Series 2018-A |
| 205 | 687 | 2013-10-01 | 7616 | no link (`two_or_more`) | 49 | 49 | should link | AN ORDINANCE TO ADOPT THE DEBT SERVICE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 201… |
| 206 | 653 | 2013-03-19 | 7929 | no link (`no_candidate`) | none | none | right | Birmingham Branch determining that their Women’s History Month Reception that is being hel… |
| 207 | 1421 | 2021-03-02 | 3102 | item 5 by `amount` (45000.00) | 5 | 5 | right | Birmingham Business Resource Center, under which Birmingham Business Resource Center, as |
| 208 | 1123 | 2018-08-07 | 4262 | item 1 by `case_number` (ZAC201700012) | 1 | 1 | right | BIRMINGHAM” (Case No. ZAC2017-00012) to change zone district boundaries from R-3, |
| 209 | 1122 | 2018-07-31 | 4316 | item 50 by `cited_number` (832-18) | 50 | 50 | right | Resolution No. 832-18 adopted by the Council on April 24, 2018, which assessed properties … |
| 210 | 1122 | 2018-07-31 | 4295 | item 28 by `text` (0.849 over 0.403) | 28 | 28 | right | 2436 31st Street West |
| 211 | 679 | 2013-08-20 | 7695 | item 19 by `text` (0.667 over 0.442) | 19 | 19 | right | United States Steel Corporation will pay the fire dues required to be paid pursuant to Act… |
| 212 | 1492 | 2021-08-17 | 2902 | item 7 by `amount` (40141.36) | 7 | 7 | right | Vacation Fee in the amount of $40,141.36 for case SUB2021-00037 (proposed Arlington |
| 213 | 1088 | 2018-01-30 | 4596 | item 15 by `text` (0.940 over 0.204) | 15 | 15 | right | with EMS Management & Consultants, Inc., Lewisville, NC (EMS/MC), increasing the monthly r… |
| 214 | 1099 | 2018-03-20 | 4548 | no link (`two_or_more`) | 36 | 36 | should link | OBLIGATION WARRANT, SERIES 2018 LRSRF-02 OF THE CITY OF BIRMINGHAM, ALABAMA IN A MAXIMUM P… |
| 215 | 1096 | 2018-03-06 | 4561 | item 47 by `amount` (1685.70) | none | none | wrong | John Hilliard, Councilor, City Council, Orlando, FL, $1,149.82, March 8-9, 2018 to attend … |
| 216 | 1125 | 2018-08-21 | 4256 | item 31 by `text` (0.835 over 0.203) | 31 | 31 | right | Burton, IV be and he hereby is appointed Director 2 of the Land Bank Authority of the City… |
| 217 | 715 | 2013-12-17 | 7466 | item 8 by `text+series` (0.750 over 0.400) | 8 | 8 | right | AN ORDINANCE TO AMEND ARTICLE I, SCHEDULE 240 OF CITY OF BIRMINGHAM BUSINESS LICENSE CODE,… |
| 218 | 702 | 2013-11-26 | 7517 | item 31 by `amount` (187000.00) | 31 | 31 | right | Museum of Art (001_080_03535) 534-021 Exhibit Expense $ 187,000.00 |
| 219 | 1115 | 2018-06-19 | 4405 | item 26 by `text` (0.784 over 0.444) | 26 | 26 | right | to change the name of the “Law Department” to “Office of City Attorney”. |
| 220 | 1110 | 2018-05-22 | 4452 | no link (`no_candidate`) | none | none | right | RESOLUTION RECINDING RESOLUTION NUMBER 1043-18 AND DECLARING THE NUSA CONFERENCE SERVES A … |
| 221 | 1511 | 2021-11-23 | 2777 | item 6 by `text` (0.865 over 0.245) | 6 | 6 | right | Jefferson County the City’s interest in three parcels of property located at 4150, 4530 an… |
| 222 | 1088 | 2018-01-30 | 4597 | no link (`no_candidate`) | none | none | right | Kelvin Datcher, Director of Intergovernmental Affairs, Mayor’s Office, Charlotte, NC, $1,0… |
| 223 | 1104 | 2018-04-17 | 4502 | item 35 by `text` (0.702 over 0.275) | 35 | 35 | right | unexpired term of C. Patrick Bodden, said term expiring on October 6, 2018, and |
| 224 | 1142 | 2018-11-27 | 4125 | item 58 by `text` (0.937 over 0.764) | 58 | 58 | right | the bid for Janitorial Services at the North & West Police precincts, group two (2), as ne… |
| 225 | 1121 | 2018-07-24 | 4340 | no link (`no_candidate`) | none | none | right | Birmingham is proud to commend Mrs. Gwendolyn B. Guster Welch for her many years of distin… |
| 226 | 1516 | 2021-12-21 | 2741 | item 54 by `amount` (65034.62) | 54 | 54 | right | ($65,034.62) be waived by the City of Birmingham in connection with the vacation of |
| 227 | 1501 | 2021-09-28 | 2839 | item 61 by `case_number` (ZAC202100013) | 61 | 61 | right | Case No. ZAC2021-00013 |
| 228 | 1143 | 2018-12-04 | 4106 | no item (procedural) | none | none | right | Councilmember Hilliard made a motion which was seconded by Councilmember Williams and adop… |
| 229 | 666 | 2013-05-28 | 7784 | item 57 by `cited_number` (13-74) | 57 | 57 | right | AN ORDINANCE TO AMEND SECTION 1 OF ORDINANCE NO. 13-74, SECTION 12-10-40, TO CORRECT A CLE… |
| 230 | 684 | 2013-09-17 | 7641 | item 25 by `text` (0.817 over 0.399) | 25 | 25 | right | Part of Address: 711 Rex Lake Road, Birmingham, Alabama, 35094 |
| 231 | 1484 | 2021-07-20 | 2945 | item 16 by `text` (0.959 over 0.246) | 16 | 16 | right | a Foreign-Trade Zone Operator Agreement between the City of Birmingham and Mercedes-Benz U… |
| 232 | 1112 | 2018-06-05 | 4417 | no link (`no_candidate`) | none | none | right | a resolution expressing condolences to the family of the Kevin Studdard to be prepared by … |
| 233 | 1508 | 2021-11-02 | 2790 | item 7 by `text` (0.773 over 0.420) | 7 | 7 | right | a First Amendment to Lease Agreement between the City of Birmingham, as lessor, and the Je… |
| 234 | 1491 | 2021-08-10 | 2925 | item 37 by `case_number` (ZAC202100014) | 37 | 37 | right | 7, Section 14 of the City of Birmingham Zoning Ordinance, Ordinance No. 15-133, as amended… |
| 235 | 1122 | 2018-07-31 | 4309 | item 42 by `amount` (8564.00) | 42 | 42 | right | ADDRESS: 324 6th Avenue North |
| 236 | 1504 | 2021-10-12 | 2819 | item 27 by `amount` (57600.00) | 27 | 27 | right | Agreement with Kinetic Communications, LLP to provide website maintenance and enhancements… |
| 237 | 1120 | 2018-07-17 | 4350 | item 97 by `case_number` (SUB201800034) | 97 | 97 | right | All that part of 23rd Street North lying between the Northwesterly right-of-way line of |
| 238 | 654 | 2013-03-26 | 7918 | item 37 by `text` (0.988 over 0.340) | 37 | 37 | right | RESOLUTION AUTHORIZING THE GRANT OF PUBLIC FUNDS AND THINGS OF VALUE IN AID OF ZOOM INDY G… |
| 239 | 1141 | 2018-11-20 | 4140 | item 16 by `amount` (117000.00) | 16 | 16 | right | a BOLD Services Agreement with the Create Birmingham, under which Create Birmingham, as pa… |
| 240 | 687 | 2013-10-01 | 7606 | item 49 by `text+order` (0.983 over 0.967) | 38 | 38 | wrong | AN ORDINANCE TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING… |
| 241 | 1497 | 2021-08-31 | 2874 | item 39 by `amount` (1.00) | 39 | 39 | right | the Mayor is authorized to execute, on behalf of the City, an Agreement with Bush Hills |
| 242 | 1122 | 2018-07-31 | 4280 | item 13 by `amount` (200000.00) | 13 | 13 | right | for the Alabama Department of Economic and Community Affairs Emergency Solutions Grant Pro… |
| 243 | 687 | 2013-10-01 | 7598 | item 4 by `text` (0.852 over 0.202) | 4 | 4 | right | for a Special Events Retail License 140 to be used at Motus Motorcycles, October 12, 2013 … |
| 244 | 635 | 2013-01-29 | 8008 | item 39 by `text` (0.753 over 0.178) | 39 | 39 | right | LLC, dba Olympia Catering Plus, Birmingham, AL, for a concession and catering management s… |
| 245 | 1418 | 2021-02-09 | 3131 | item 3 by `text` (0.947 over 0.732) | 3 | 3 | right | A Resolution relative to the application of Ampersandwich LLC for an On and Off Premise Be… |
| 246 | 715 | 2013-12-17 | 7453 | item 7 by `text+series` (0.800 over 0.500) | 7 | 7 | right | AN ORDINANCE TO AMEND ARTICLE I, SCHEDULE 083 OF CITY OF BIRMINGHAM BUSINESS LICENSE CODE,… |
| 247 | 1122 | 2018-07-31 | 4299 | item 32 by `text` (0.889 over 0.603) | 32 | 32 | right | 2209 Avenue O, Ensley a.k.a. 2201 Avenue O, Ensley |
| 248 | 715 | 2013-12-17 | 7460 | item 36 by `text` (0.569 over 0.134) | 36 | 36 | right | Owens be and he hereby is reappointed to the Board of Directors of the Birmingham Parking … |
| 249 | 682 | 2013-09-03 | 7663 | item 62 by `text` (0.596 over 0.187) | 62 | 62 | right | Frederick Chatman be and he hereby is reappointed to the Birmingham Housing Board of Appea… |
| 250 | 1491 | 2021-08-10 | 2914 | item 6 by `text` (0.874 over 0.277) | 6 | 6 | right | submitted by Event Concessions, Inc. to the City of Birmingham, Alabama, dated July 30, 20… |
| 251 | 635 | 2013-01-29 | 7999 | item 12 by `text` (0.917 over 0.756) | 12 | 12 | right | Project No. CMAQ-9802(926) Reference No. 100029559 CBD Incident and Congestion Management … |
| 252 | 654 | 2013-03-26 | 7921 | item 45 by `text` (0.956 over 0.321) | 45 | 45 | right | purchase of dumpster service/garbage collection for the Public Works Department as needed … |
| 253 | 1105 | 2018-04-24 | 4494 | item 111 by `case_number` (SUB201800015) | 111 | 111 | right | Vacation executed by Catherine Sloss Jones, being the owner, and the reading in part as fo… |
| 254 | 1126 | 2018-08-28 | 4246 | item 59 by `text` (0.962 over 0.168) | 59 | 59 | right | authorized to execute and deliver on behalf of the City an agreement with Airbnb, Inc. for… |
| 255 | 1126 | 2018-08-28 | 4242 | item 16 by `case_number` (SUB201700077) | 16 | 16 | right | and adopted to reconsider Item No. 16 “A Resolution waiving the vacation fee for Case No. |
| 256 | 680 | 2013-08-27 | 7683 | item 63 by `cited_number` (1534-13) | 63 | 63 | right | Resolution No. 1534-13, adopted on August 20, 2013, is hereby amended by deleting the word… |
| 257 | 1516 | 2021-12-21 | 2746 | no link (`no_candidate`) | 112 | 112 | should link | the appointment of the following persons to the Board of Directors of the Birmingham Civil… |
| 258 | 1096 | 2018-03-06 | 4559 | item 10 by `text` (0.737 over 0.282) | 10 | 10 | right | Property Address: 4108 Richard Arrington Jr., Boulevard, Birmingham, Alabama 35212. |
| 259 | 687 | 2013-10-01 | 7609 | item 49 by `text+order` (0.967 over 0.967) | 41 | 41 | wrong | AN ORDINANCE TO ADOPT THE HIGHWAY IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE … |
| 260 | 1141 | 2018-11-20 | 4143 | item 21 by `text` (0.993 over 0.447) | 21 | 21 | right | (1) year for a fee in the amount of Sixty Thousand and No/100 Dollars ($60,000.00). |
| 261 | 701 | 2013-11-19 | 7522 | item 41 by `text` (0.804 over 0.546) | 2 | 2 | wrong | Vacation executed by WF Real Property Resources and Mortgage Realty, LLC, being the owners… |
| 262 | 1505 | 2021-10-19 | 2812 | item 22 by `text` (0.953 over 0.711) | 22 | 22 | right | AN ORDINANCE TO AUTHORIZE THE ISSUANCE AND PAYMENT OF GENERAL OBLIGATION REFUNDING BONDS (… |
| 263 | 1096 | 2018-03-06 | 4560 | item 47 by `amount` (1685.70) | none | none | wrong | John Hilliard, Councilor, City Council, Orlando, FL, $1,149.82, March 8-9, 2018 to attend … |
| 264 | 1122 | 2018-07-31 | 4313 | item 46 by `amount` (7778.12) | 46 | 46 | right | ADDRESS: 4008 29th Street North & Rear Structure |
| 265 | 1504 | 2021-10-12 | 2823 | item 1 by `cited_number` (2399-18) | 1 | 1 | right | that the following business licenses issued to Euphoria Sports Bar & Hookah Lounge, LLC, 7… |
| 266 | 680 | 2013-08-27 | 7680 | item 39 by `text` (0.972 over 0.237) | 39 | 39 | right | Urban Impact, Inc., Birmingham, AL, in an amount not to exceed $30,000.00, to provide assi… |
| 267 | 1100 | 2018-03-27 | 4522 | item 16 by `text` (0.955 over 0.273) | 16 | 16 | right | Agreement and a Project Cooperation Agreement with the Birmingham-Jefferson Civic Center |
| 268 | 1112 | 2018-06-05 | 4420 | item 8 by `text` (0.902 over 0.344) | 8 | 8 | right | Birmingham will provide Mulga with the surplus 1990 Mack MC688FC Fire/Pumper Truck |
| 269 | 666 | 2013-05-28 | 7792 | item 6 by `text` (0.992 over 0.209) | 6 | 6 | right | based on all evidence presented the appeal of King Motors LLC, 6503 – 3rd Avenue North, Bi… |
| 270 | 1115 | 2018-06-19 | 4406 | item 26 by `text` (0.784 over 0.444) | 26 | 26 | right | to change the name of the “Law Department” to “Office of City Attorney”. |
| 271 | 631 | 2013-01-08 | 8020 | item 75 by `text` (0.992 over 0.236) | 75 | 75 | right | with Four Spirits Committee, LLC, Birmingham, AL, in an amount not to exceed $25,000.00, t… |
| 272 | 1122 | 2018-07-31 | 4305 | item 38 by `amount` (3619.20) | 38 | 38 | right | ADDRESS: 3445 31st Place North |
| 273 | 1143 | 2018-12-04 | 4105 | item 5 by `case_number` (SUB201800033) | 5 | 5 | right | A portion of public right of way known as 24th Court North, according to the Map of North … |
| 274 | 1141 | 2018-11-20 | 4147 | item 20 by `amount` (181250.00) | 20 | 20 | right | reviewing and selecting proposals from development teams for the redevelopment of the Rams… |
| 275 | 1115 | 2018-06-19 | 4404 | item 25 by `text` (0.645 over 0.283) | 25 | 25 | right | authorized to provide for the payment of salary continuation (longevity) payments as set o… |
| 276 | 715 | 2013-12-17 | 7449 | no item (procedural) | 1 | 1 | should link | Councilmember Scales made a substitute motion to change the linear feet to 5,000 feet whic… |
| 277 | 1418 | 2021-02-09 | 3133 | item 5 by `text` (0.960 over 0.642) | 5 | 5 | right | A Resolution relative to the application of CBOCS, Inc. for a Restaurant Retail Liquor Lic… |
| 278 | 1433 | 2021-03-23 | 3071 | item 1 by `case_number` (ZAC202000023) | 1 | 1 | right | BIRMINGHAM” (Case No. ZAC2020-00023) to change zone district boundaries from Q”C-2 Qualifi… |
| 279 | 665 | 2013-05-21 | 7810 | item 1 by `cited_number` (04-96) | 1 | 1 | right | AN ORDINANCE TO REGULATE TOWING AND VEHICLE IMMOBILIZATION SERVICES WITHIN THE CITY, TO CR… |
| 280 | 1497 | 2021-08-31 | 2869 | item 2 by `case_number` (ZAC202100001) | 2 | 2 | right | Case No. ZAC2021-00001 ORDINANCE NO. 2053-G |
| 281 | 687 | 2013-10-01 | 7595 | item 113 by `case_number` (ZAC201300016) | 113 | 113 | right | owner, Avondale Turn, LLC., for properties located at 4112 and 4116 4th Avenue South; and |
| 282 | 663 | 2013-05-07 | 7834 | no item (procedural) | none | none | right | Whereupon Councilmember Royal made a motion that nominations be reopened which motion was … |
| 283 | 1516 | 2021-12-21 | 2745 | no link (`no_candidate`) | none | none | right | Whereupon Councilmember Moore made a motion that said resolution be adopted |
| 284 | 1492 | 2021-08-17 | 2898 | item 1 by `case_number` (ZAC202100002) | 1 | 1 | right | Case No. ZAC2021-00002 ORDINANCE NO. 2050-G |
| 285 | 687 | 2013-10-01 | 7597 | item 2 by `case_number` (ZAC201300013) | 2 | 2 | right | CITY OF BIRMINGHAM” (Case No. ZAC2013-00013) to change zone district boundaries |
| 286 | 1421 | 2021-03-02 | 3111 | item 24 by `case_number` (SUB201900001) | 24 | 24 | right | to the vacation of 13,615 square feet of the right of way (unpaved) that is located perpen… |
| 287 | 717 | 2013-12-31 | 7445 | item 1 by `case_number` (ZAC201300022) | 1 | 1 | right | CITY OF BIRMINGHAM” (Case No. ZAC2013-00022) to change zone district boundaries from “C”O&… |
| 288 | 1498 | 2021-09-07 | 2862 | no link (`no_candidate`) | 3 | 3 | should link | 7, Section 14 of the City of Birmingham Zoning Ordinance, Ordinance No. 15-133, as amended… |
| 289 | 1502 | 2021-10-05 | 2828 | no link (`no_candidate`) | none | none | right | A resolution expressing sympathy to the family of Judy Morring, the sister of former Birmi… |
| 290 | 645 | 2013-03-05 | 7966 | item 48 by `case_number` (ZAC201300001) | 48 | 48 | right | WHEREAS, Peter Allsopp, representing the United States Steel Corporation has filed an appl… |
| 291 | 715 | 2013-12-17 | 7454 | item 7 by `text+series` (0.800 over 0.500) | 7 | 7 | right | AN ORDINANCE TO AMEND ARTICLE I, SCHEDULE 083 OF CITY OF BIRMINGHAM BUSINESS LICENSE CODE,… |
| 292 | 668 | 2013-06-04 | 7779 | item 1 by `case_number` (ZAC201300003) | 1 | 1 | right | Located at 2931 Avenue S, and situated in the SW¼ of Section 5, Township 18-S, Range 3 Wes… |
| 293 | 635 | 2013-01-29 | 8002 | item 2 by `case_number` (ZAC201200021) | 2 | 2 | right | Case No. ZAC2012-00021 ORDINANCE NO. 1924-G BE IT ORDAINED by the Council of the City of B… |
| 294 | 662 | 2013-04-30 | 7853 | item 1 by `cited_number` (90-130) | 1 | 1 | right | BE IT ORDAINED by the Council of the City of Birmingham that the Zoning Ordinance of the C… |
| 295 | 1511 | 2021-11-23 | 2775 | item 18 by `case_number` (SUB202100066) | 18 | 18 | right | The Public Right-of-Way to be vacated contains 12,786 square feet or 0.294 acres. |
| 296 | 666 | 2013-05-28 | 7797 | item 1 by `case_number` (ZAC201300005) | 1 | 1 | right | Case No. ZAC2013-00005 ORDINANCE NO. 1925-G |
| 297 | 1115 | 2018-06-19 | 4403 | item 24 by `text+order` (0.629 over 0.536) | 24 | 24 | right | a 1.0% cost of living allowance (COLA) has been approved for fiscal year 2018-2019 for all… |
| 298 | 679 | 2013-08-20 | 7690 | item 12 by `case_number` (ZAC201300009) | 12 | 12 | right | Case No. ZAC2013-00009: The Council of the City of Birmingham will hold a public hearing t… |
| 299 | 1115 | 2018-06-19 | 4400 | item 21 by `text+order` (0.961 over 0.925) | 21 | 21 | right | AN ORDINANCE TO ADOPT THE ALABAMA TRUST FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 20… |
| 300 | 663 | 2013-05-07 | 7832 | no item (procedural) | 45 | 45 | should link | Whereupon the Presiding Officer called for the vote on appointing James Stewart and upon t… |
| 301 | 1115 | 2018-06-19 | 4401 | item 22 by `text+order` (0.973 over 0.925) | 22 | 22 | right | AN ORDINANCE TO ADOPT THE LAND BANK AUTHORITY FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE … |
| 302 | 1126 | 2018-08-28 | 4241 | item 1 by `case_number` (ZAC201800009) | 1 | 1 | right | For the property located at 259 Lakeshore Parkway; situated in the NW ¼ of Section 26, Tow… |
| 303 | 1087 | 2018-01-23 | 4607 | item 72 by `case_number` (SUB201700075) | 72 | 72 | right | Vacation executed by BTT Group, LLC, being the owner, and the reading in part as follows: … |
| 304 | 1508 | 2021-11-02 | 2789 | no link (`no_candidate`) | 5 | 5 | should link | I recommend the above appropriation in the amount of $36,018.00. |
| 305 | 1131 | 2018-09-25 | 4208 | no item (procedural) | none | none | right | Councilmember Williams made a motion which was seconded by Councilmember O’Quinn and adopt… |
| 306 | 1420 | 2021-02-23 | 3118 | item 25 by `case_number` (ZAC202000023) | 25 | 25 | right | ZAC2020-00023) to change zone district boundaries from “Q”C-2 (Qualified General Commercia… |
| 307 | 1484 | 2021-07-20 | 2949 | item 51 by `case_number` (SUB202100037) | 51 | 51 | right | The Public Right-of-Way to be vacated contains 5,001 square feet. |
| 308 | 1104 | 2018-04-17 | 4503 | item 83 by `case_number` (ZAC201800001) | 83 | 83 | right | Case No. ZAC2018-00001: The Council of the City of Birmingham will hold a public hearing t… |
| 309 | 687 | 2013-10-01 | 7594 | item 112 by `case_number` (ZAC201300014) | 112 | 112 | right | Diesel Equipment Company, Inc. and Norfolk Southern Combined Railroad, for properties loca… |
| 310 | 1087 | 2018-01-23 | 4605 | item 1 by `case_number` (ZAC201700016) | 1 | 1 | right | Case No. ZAC2017-00016 ORDINANCE NO. 1986-G BE IT ORDAINED by the Council of the City of B… |
| 311 | 687 | 2013-10-01 | 7610 | item 49 by `text+order` (0.972 over 0.967) | 42 | 42 | wrong | AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014 |
| 312 | 703 | 2013-12-03 | 7500 | item 36 by `case_number` (SUB201300035) | 36 | 36 | right | Declaration of Vacation executed by Harbert Realty Services, Inc., being the owner |
| 313 | 1105 | 2018-04-24 | 4491 | item 1 by `case_number` (ZAC201700010) | 1 | 1 | right | For the property located at 101 42nd Street South; situated in the SW ¼ of Section 29, Tow… |
| 314 | 1122 | 2018-07-31 | 4333 | item 3 by `text+series` (1.000 over 0.000) | 3 | 3 | right | McClain for a Division I Dance Permit to be used at Robin McClain LLC, 100 – 3rd Avenue No… |
| 315 | 1498 | 2021-09-07 | 2859 | no link (`no_candidate`) | none | none | right | pauses in its deliberations to congratulate members of the Alabama Heat Track Club on thei… |
| 316 | 1092 | 2018-02-13 | 4573 | item 25 by `cited_number` (1451-16 1453-16) | 25 | 25 | right | that said Council will hold a public show cause hearing to consider the matter of revoking… |
| 317 | 1418 | 2021-02-09 | 3127 | no item (procedural) | none | none | right | made a motion to affirm the status of the proposed actions contained on the agenda |
| 318 | 665 | 2013-05-21 | 7806 | item 1 by `cited_number` (04-96) | 1 | 1 | right | Whereupon Councilmember Austin made a motion that said ordinance be adopted as amended whi… |
| 319 | 1516 | 2021-12-21 | 2733 | no link (`no_candidate`) | none | none | right | upon its records this tribute to the memory of Mr. Alexander Ashley, Sr. This honor will s… |
| 320 | 1126 | 2018-08-28 | 4243 | item 17 by `case_number` (SUB201800030) | 17 | 17 | right | Vacation executed by the BNSF Railway Company, a Delaware Corporation, being the owner, an… |
| 321 | 662 | 2013-04-30 | 7856 | no item (procedural) | 28 | 28 | should link | Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor and… |
| 322 | 1100 | 2018-03-27 | 4536 | item 7 by `cited_number` (1451-16 1453-16) | 7 | 7 | right | regarding the operation of a business known as Eastlake Suppertter, Inc., aka Eastlake Sup… |
| 323 | 1122 | 2018-07-31 | 4334 | item 4 by `text+series` (1.000 over 0.000) | 4 | 4 | right | McClain for a Division II Dance Permit to be used at Robin McClain LLC, 100 – 3rd Avenue N… |
| 324 | 1492 | 2021-08-17 | 2901 | no link (`no_candidate`) | 6 | 6 | should link | The Public Right-of-Way to be vacated contains 5,001 square feet. |
| 325 | 1516 | 2021-12-21 | 2740 | item 53 by `text+series` (0.800 over 0.250) | 53 | 53 | right | The total Public Right-of-Way to be vacated contains 12,715 square feet or 0.292 acres. |
| 326 | 1484 | 2021-07-20 | 2955 | no link (`no_candidate`) | 57 | 57 | should link | Michael Pickett, Lieutenant, Police Department, Washington, DC, $1,080.89, July 28-29, 202… |
| 327 | 662 | 2013-04-30 | 7858 | no item (procedural) | none | none | right | Whereupon Councilmember Royal made a motion that nominations be reopened which motion was … |
| 328 | 1502 | 2021-10-05 | 2829 | no link (`no_candidate`) | none | none | right | Kelvin Datcher, Director of External Affairs, Mayor’s Office, Atlanta, GA, $576.72, Octobe… |
| 329 | 1504 | 2021-10-12 | 2821 | no link (`no_candidate`) | 29 | 29 | should link | controlled by the Guaranteed Energy Cost Savings Act, ALA. CODE § 41-16-143 (the “Act”); a… |
| 330 | 666 | 2013-05-28 | 7785 | item 57 by `cited_number` (13-74) | 57 | 57 | right | Whereupon Councilmember Abbott made a motion that said ordinance be adopted, which motion … |
| 331 | 662 | 2013-04-30 | 7866 | no item (procedural) | 28 | 28 | should link | Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson and upon th… |
| 332 | 1505 | 2021-10-19 | 2816 | no link (`no_candidate`) | 31 | 31 | should link | adopt and approve the Division “G” Multi-Jurisdictional Hazard Mitigation Plan and is imme… |
| 333 | 1516 | 2021-12-21 | 2734 | no link (`no_candidate`) | none | none | right | Whereupon Councilmember Abbott made a motion that said resolution be adopted |
| 334 | 1498 | 2021-09-07 | 2861 | no item (procedural) | none | none | right | and adopted to go into Executive Session and reconvene at the call of the Chair and upon t… |
| 335 | 1502 | 2021-10-05 | 2827 | no link (`no_candidate`) | none | none | right | A resolution expressing sympathy to the family of Judy Morring, the sister of former Birmi… |
| 336 | 635 | 2013-01-29 | 8006 | no item (procedural) | none | none | right | Councilmember Royal made a motion which was seconded by Councilmember Hoyt and adopted to … |
| 337 | 1516 | 2021-12-21 | 2735 | no link (`no_candidate`) | none | none | right | and heartfelt prayers to the family of Mrs. Rosalind Yvonne Rudolph Young, her life was a |
| 338 | 1122 | 2018-07-31 | 4274 | item 8 by `text+order` (0.926 over 0.914) | 8 | 8 | right | Authorizing the Issuance of General Obligation Refunding Bonds, Series 2018-A |
| 339 | 662 | 2013-04-30 | 7855 | no item (procedural) | none | none | right | Councilmember Scales to close the nominations and upon the roll being called the vote was … |
| 340 | 663 | 2013-05-07 | 7831 | no item (procedural) | 45 | 45 | should link | Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor and… |
| 341 | 687 | 2013-10-01 | 7603 | item 48 by `text+order` (0.993 over 0.981) | 48 | 48 | right | COMMUNITY DEVELOPMENT BLOCK GRANT BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014 |
| 342 | 1516 | 2021-12-21 | 2738 | no link (`two_or_more`) | 51 | 51 | should link | The Public Right-of-Way to be vacated contains 12,786 square feet or 0.294 acres. |
| 343 | 715 | 2013-12-17 | 7451 | item 1 by `cited_number` (90-130) | 1 | 1 | right | Councilmember Rafferty to adopt the ordinance as amended and upon the roll being called, t… |
| 344 | 1122 | 2018-07-31 | 4286 | item 19 by `text+series` (1.000 over 0.000) | 19 | 19 | right | assistance with band items for the A.H. Parker High School band for band items and support… |
| 345 | 1498 | 2021-09-07 | 2860 | no link (`two_or_more`) | 2 | 2 | should link | For the property located at 4700 Richard Arrington Jr. Blvd N; situated in the NE ¼ of Sec… |
| 346 | 1516 | 2021-12-21 | 2736 | no link (`no_candidate`) | none | none | right | and heartfelt prayers to the family of Mrs. Rosalind Yvonne Rudolph Young, her life was a |
| 347 | 715 | 2013-12-17 | 7450 | item 1 by `cited_number` (90-130) | 1 | 1 | right | The Presiding Officer called for the vote on the original motion to amend the ordinance to… |
| 348 | 1504 | 2021-10-12 | 2824 | no item (procedural) | none | none | right | Alexander and adopted to go into Executive Session and reconvene at the call of the Chair … |
| 349 | 715 | 2013-12-17 | 7455 | item 8 by `text+series` (0.750 over 0.400) | 8 | 8 | right | AN ORDINANCE TO AMEND ARTICLE I, SCHEDULE 240 OF CITY OF BIRMINGHAM BUSINESS LICENSE CODE,… |
| 350 | 662 | 2013-04-30 | 7854 | no item (procedural) | 28 | 28 | should link | The Council voted on the appointment of Sheila Tyson, as recommended by the Administration… |
| 351 | 1122 | 2018-07-31 | 4285 | item 18 by `text+series` (1.000 over 0.000) | 18 | 18 | right | assistance with choir items for the A.H. Parker High School choir for choir items and supp… |
| 352 | 663 | 2013-05-07 | 7833 | no item (procedural) | 45 | 45 | should link | Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson and upon th… |
| 353 | 1099 | 2018-03-20 | 4544 | item 39 by `text+order` (0.612 over 0.498) | 39 | 39 | right | A RESOLUTION APPROVING A FUNDING AGREEMENT FOR THE BENEFIT OF THE LIBERTY PARK AREA PUBLIC… |
| 354 | 1454 | 2021-05-25 | 3015 | no item (procedural) | none | none | right | made a motion to affirm the status of the proposed actions contained on the agenda |
| 355 | 1516 | 2021-12-21 | 2744 | no link (`no_candidate`) | none | none | right | and heartfelt prayers to the family of Deacon Charles Chancellor, Sr. His life was a portr… |
| 356 | 663 | 2013-05-07 | 7830 | no item (procedural) | none | none | right | Councilmember Royal made a motion which was seconded by Councilmember Scales to close the … |
| 357 | 1420 | 2021-02-23 | 3115 | no item (procedural) | none | none | right | made a motion to affirm the status of the proposed actions contained on the agenda |
