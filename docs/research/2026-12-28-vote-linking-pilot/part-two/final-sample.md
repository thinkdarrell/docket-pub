# The final sample of proposed links, for the operator's ruling: 181 rows

Plan `birmingham-vote-linking-pilot-rematch`, M8. Each row is one stored vote of a held_out meeting. `proposed` is what the matcher proposed (an item by a method, or no link); `blind` is what a reader who had not seen the proposal read from the minutes; `verdict` is the M8 session's proposal, not a ruling. The operator's column in `final-sample.tsv` is empty. The rows that are not `right` come first, by kind of miss; the table of every row is at the foot. The whole words of each vote are in `final-sample-blind.md`, by the same row number.

## The figures, as proposed

    proposed links: 122 cannot tell=2 right=118 wrong=2
      consent_section  rows=30 right=29 wrong=1 cannot tell=0 | threshold ceil(0.95 n)=29 | holds
      amount           rows=30 right=30 wrong=0 cannot tell=0 | threshold ceil(0.95 n)=29 | holds
      case_number      rows=14 right=14 wrong=0 cannot tell=0 | threshold ceil(0.95 n)=14 | too small to show 95% (fewer than 20 rows); no miss
      cited_number     rows= 6 right= 6 wrong=0 cannot tell=0 | threshold ceil(0.95 n)=6 | too small to show 95% (fewer than 20 rows); no miss
      text             rows=30 right=27 wrong=1 cannot tell=2 | threshold ceil(0.95 n)=29 | does not hold
      text+order       rows=12 right=12 wrong=0 cannot tell=0 | threshold ceil(0.95 n)=12 | too small to show 95% (fewer than 20 rows); no miss
    all links as drawn: right=118 of 122 (96.7%) | threshold ceil(0.97 n)=119 | does not hold | were the 2 `cannot tell` ruled right: 120 of 122, holds
    links as drawn without the consent agenda's: right=89 of 92 (96.7%) | threshold ceil(0.97 n)=90 | does not hold | were the 2 `cannot tell` ruled right: 91 of 92, holds
    weighted by each method's share of the held_out proposals the sample was drawn from (clip 1572 left out), with the consent agenda's links (1415 links): 96.46% right | threshold 97% | does not hold | were the `cannot tell` ruled right: 96.95%, does not hold
    weighted by each method's share of the held_out proposals the sample was drawn from (clip 1572 left out), without them (227 links): 95.37% right | threshold 97% | does not hold | were the `cannot tell` ruled right: 98.46%, holds
    weighted by each method's share of all held_out proposals, with the consent agenda's links (1450 links): 96.44% right | threshold 97% | does not hold | were the `cannot tell` ruled right: 96.95%, does not hold
    weighted by each method's share of all held_out proposals, without them (232 links): 95.26% right | threshold 97% | does not hold | were the `cannot tell` ruled right: 98.42%, holds
    votes proposed no link: 59 right=32 should link=27 | threshold floor(0.05 n)=2 | recorded, does not decide the bar (the operator, 2026-12-28)
      by year: 2010 rows=20 should link=2; 2016 rows=20 should link=13; 2022 rows=19 should link=12
      by reason: no_candidate rows=26 should link=2; no_items rows=18 should link=12; procedural rows=1 should link=0; two_or_more rows=14 should link=13
      by kind: like items of one series, within the lead (two_or_more)=12; the copy holds no item row for the meeting (no_items)=12; the item file holds no text of the item, only a stub=3
      of the 41 rows of meetings that have item rows: should link=15
    votes proposed `no_item`: 1 right=1 should have had a link=0
    all rows: cannot tell=2 right=150 should link=27 wrong=2

## Rows not proposed `right`

### Links proposed `wrong`

#### A consent item the minutes defer by a motion of its own (1 rows: 5)

- **Row 5**, vote 9503, 2010-08-03, clip 474, tally 0. Proposed: item 4 by `consent_section` (37 consent items). Blind: adopted by the consent vote: no. Verdict: **wrong**.
  Minutes: "be deferred to the regular meeting on Tuesday, August 10, 2010 at 9:30 o’clock a.m."
  Proposed item 4: A Resolution revoking the Certificates of Public Necessity and Convenience issued to Avia Valet and Parking Services, d/b/a Avia Luxor Limousines, 270 Doug Baker Boulevard, Suite 700-315, Birmingham, to operate a limousi
  Item 4 (Avia Luxor Limousines) is marked CONSENT(ph) but its words stand nowhere before the consent vote's tally; after the last tally the minutes defer it to August 10 by a motion without a roll call. The consent vote did not adopt it.
  The blind reading's note: not in the consent stretch; minutes print it after tally 11 under deferred matters, by a motion to defer of its own; searched Avia, Luxor

#### A resolution from the floor given an unlike item by its words (1 rows: 84)

- **Row 84**, vote 5282, 2016-11-01, clip 1003, tally 0. Proposed: item 23 by `text` (0.510 over 0.351). Blind: none. Verdict: **wrong**.
  Minutes: "opposition of statewide Amendment 14 of the Alabama Constitution being considered on the ballot"
  Proposed item 23: A Resolution determining that the building or structure located at 14 Center Place S.W., Birmingham, to be unsafe, a public nuisance, and directing that it be demolished. (Submitted by the Mayor) (Recommended by the Dire
  Resolution No. 2433-16, opposing statewide Amendment 14, introduced from the floor; no item of the agenda holds it. The proposed item 23 is a demolition at 14 Center Place S.W. (text score 0.510 over 0.351).
  The blind reading's note: resolution opposing Amendment 14 is not among the listed items nor in the agenda text (searched Amendment 14: 0 places); from the floor

### Links held `cannot tell`

#### The one bond ordinance of the minutes against the one bond item of the agenda, amount and series differing (2 rows: 40, 73)

- **Row 40**, vote 5738, 2016-03-22, clip 949, tally 8. Proposed: item 57 by `text` (0.845 over 0.574). Blind: item 57. Verdict: **cannot tell**.
  Minutes: "THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS,"
  Proposed item 57: An Ordinance authorizing the issuance and making provision for the payment of $23,990,000.00 General Obligation Refunding Bonds, Series 2016A [First Reading] (Submitted by the Mayor) (Recommended by the Director of Finan
  The minutes adopt Ordinance No. 16-61, $42,735,000 General Obligation Refunding Bonds, Series 2016-B; item 57 prints $23,990,000.00 General Obligation Refunding Bonds, Series 2016A [First Reading]. It is the only bond ordinance of the minutes and the only bond item of the agenda, and the minutes name neither 2016A nor $23,990,000. The blind reading gave 57 with `unsure`, as the proposal does; the minutes do not say that the two are one matter.
  The blind reading's note: unsure: adoption after unanimous consent; the only bond ordinance of the minutes and item 57 the only bond item, but item 57 prints $23,990,000.00 Series 2016A, minutes $42,735,000 Series 2016-B; other reading none. Agenda read: it has no 42,735

- **Row 73**, vote 5737, 2016-03-22, clip 949, tally 7. Proposed: item 57 by `text` (0.845 over 0.574). Blind: item 57. Verdict: **cannot tell**.
  Minutes: "THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS,"
  Proposed item 57: An Ordinance authorizing the issuance and making provision for the payment of $23,990,000.00 General Obligation Refunding Bonds, Series 2016A [First Reading] (Submitted by the Mayor) (Recommended by the Director of Finan
  The motion for unanimous consent on the same Ordinance No. 16-61 as row 40; the same doubt.
  The blind reading's note: unsure: unanimous consent motion; the only bond ordinance of the minutes and item 57 the only bond item, but item 57 prints $23,990,000.00 Series 2016A, minutes $42,735,000 Series 2016-B; other reading none. Agenda read: it has no 42,735

### Votes proposed no link that should have had one

#### Like items of one series, within the lead (two_or_more) (12 rows: 16, 52, 55, 56, 59, 60, 67, 70, 75, 78, 103, 165)

- **Row 16**, vote 5406, 2016-08-30, clip 993, tally 13. Proposed: no link (`unlinked`, two_or_more). Blind: item 23. Verdict: **should link**.
  Minutes: "AN ORDINANCE TO ADOPT THE BIRMINGHAM FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017"
  Item read 23: An Ordinance “TO ADOPT THE BIRMINGHAM FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2017,” as presented by the Mayor on May 10, 2016. (Submitted by the Mayor and City Council) (Recommended by the Director of Finance)**
  Item 23, the Birmingham Fund budget: one of sixteen budget ordinances (items 11 to 26) that differ in the fund's name alone.
  The blind reading's note: Birmingham Fund budget = item 23

- **Row 52**, vote 5770, 2016-03-01, clip 945, tally 15. Proposed: no link (`unlinked`, two_or_more). Blind: item 14. Verdict: **should link**.
  Minutes: "City Account 5789"
  Item read 14: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,252.43, to execute a Quit Deed to Salvation Army for the sale of property legally described as Lots 001 thru 0012, Block 0290, according to 
  Item 14: nine quit deeds to the Salvation Army (items 8 to 16) differ by the City Account alone; the minutes print City Account 5789 in this ordinance and the agenda prints it in item 14.
  The blind reading's note: Ordinance 16-43, Salvation Army quit deed, City Account 5789 (unanimous consent motion): item 14. Agenda read: items 8-16 differ only by City Account (and item 8 by amount)

- **Row 55**, vote 5760, 2016-03-01, clip 945, tally 5. Proposed: no link (`unlinked`, two_or_more). Blind: item 9. Verdict: **should link**.
  Minutes: "City Account 5784"
  Item read 9: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,252.43, to execute a Quit Deed to Salvation Army for the sale of property legally described as Lots 001 thru 0012, Block 0290, according to 
  Item 9, City Account 5784; the same series.
  The blind reading's note: Ordinance 16-38, Salvation Army quit deed, City Account 5784 (unanimous consent motion): item 9. Agenda read: items 8-16 differ only by City Account

- **Row 56**, vote 5408, 2016-08-30, clip 993, tally 15. Proposed: no link (`unlinked`, two_or_more). Blind: item 25. Verdict: **should link**.
  Minutes: "AN ORDINANCE TO ADOPT THE LAND BANK AUTHORITY FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017"
  Item read 25: An Ordinance “TO ADOPT THE LAND BANK AUTHORITY FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2017,” as presented by the Mayor on May 10, 2016. (Submitted by the Mayor and City Council) (Recommended by the Director of Finan
  Item 25, the Land Bank Authority Fund budget; the same series.
  The blind reading's note: Land Bank Authority fund budget = item 25

- **Row 59**, vote 2438, 2022-08-16, clip 1578, tally 1. Proposed: no link (`unlinked`, two_or_more). Blind: item 1. Verdict: **should link**.
  Minutes: "Arlington-West End Plan herein adopted shall be held invalid by a court of competent jurisdiction"
  Item read 1: A Resolution amending the Arlington-West End Urban Renewal and Redevelopment Plan to include an expansion of the Plan’s redevelopment boundary area and the hearing of all interested parties. [Second Reading] (Submitted b
  Item 1, the Arlington-West End Urban Renewal Plan; item 2 is the like resolution for Downtown West.
  The blind reading's note: Res. 1425-22 amending the Arlington-West End Urban Renewal Plan; item 1

- **Row 60**, vote 5768, 2016-03-01, clip 945, tally 13. Proposed: no link (`unlinked`, two_or_more). Blind: item 13. Verdict: **should link**.
  Minutes: "City Account 5788"
  Item read 13: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,252.43, to execute a Quit Deed to Salvation Army for the sale of property legally described as Lots 001 thru 0012, Block 0290, according to 
  Item 13, City Account 5788; the same series.
  The blind reading's note: Ordinance 16-42, Salvation Army quit deed, City Account 5788 (unanimous consent motion): item 13. Agenda read: items 8-16 differ only by City Account

- **Row 67**, vote 5398, 2016-08-30, clip 993, tally 5. Proposed: no link (`unlinked`, two_or_more). Blind: item 15. Verdict: **should link**.
  Minutes: "AN ORDINANCE TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017"
  Item read 15: An Ordinance “TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2017,” as presented by the Mayor on May 10, 2016. (Submitted by the Mayor and City Council) (Recommended by the Director of F
  Item 15, the Tax Increment Financing Fund budget; the same series.
  The blind reading's note: TIF fund budget ordinance = item 15

- **Row 70**, vote 5761, 2016-03-01, clip 945, tally 6. Proposed: no link (`unlinked`, two_or_more). Blind: item 9. Verdict: **should link**.
  Minutes: "City Account 5784"
  Item read 9: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,252.43, to execute a Quit Deed to Salvation Army for the sale of property legally described as Lots 001 thru 0012, Block 0290, according to 
  Item 9, City Account 5784 (the adoption after row 55's motion).
  The blind reading's note: Ordinance 16-38, Salvation Army quit deed, City Account 5784 (adoption): item 9. Agenda read: items 8-16 differ only by City Account

- **Row 75**, vote 5769, 2016-03-01, clip 945, tally 14. Proposed: no link (`unlinked`, two_or_more). Blind: item 13. Verdict: **should link**.
  Minutes: "City Account 5788"
  Item read 13: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,252.43, to execute a Quit Deed to Salvation Army for the sale of property legally described as Lots 001 thru 0012, Block 0290, according to 
  Item 13, City Account 5788 (the adoption after row 60's motion).
  The blind reading's note: Ordinance 16-42, Salvation Army quit deed, City Account 5788 (adoption): item 13. Agenda read: items 8-16 differ only by City Account

- **Row 78**, vote 5403, 2016-08-30, clip 993, tally 10. Proposed: no link (`unlinked`, two_or_more). Blind: item 20. Verdict: **should link**.
  Minutes: "AN ORDINANCE TO ADOPT THE CORRECTIONS FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017"
  Item read 20: An Ordinance “TO ADOPT THE CORRECTIONS FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2017,” as presented by the Mayor on May 10, 2016, with amendments. (Submitted by the Mayor and City Council) (Recommended by the Director
  Item 20, the Corrections Fund budget; the same series.
  The blind reading's note: Corrections fund budget with amendments = item 20

- **Row 103**, vote 5401, 2016-08-30, clip 993, tally 8. Proposed: no link (`unlinked`, two_or_more). Blind: item 18. Verdict: **should link**.
  Minutes: "AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017"
  Item read 18: An Ordinance “TO ADOPT THE FUEL TAX FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2017,” as presented by the Mayor on May 10, 2016. (Submitted by the Mayor and City Council) (Recommended by the Director of Finance)**
  Item 18, the Fuel Tax Fund budget; the same series.
  The blind reading's note: Fuel Tax fund budget ordinance = item 18

- **Row 165**, vote 2439, 2022-08-16, clip 1578, tally 2. Proposed: no link (`unlinked`, two_or_more). Blind: item 2. Verdict: **should link**.
  Minutes: "6. The Amended Downtown West Plan is incorporated by reference as if fully set out"
  Item read 2: A Resolution amending the Downtown West Urban Renewal and Redevelopment Plan and the hearing of all interested parties. [Second Reading] (Submitted by Councilor Abbott, Chair, Planning and Zoning Committee) (Recommended 
  Item 2, the Downtown West Urban Renewal Plan; item 1 is the like resolution for Arlington-West End.
  The blind reading's note: Res. 1426-22 amending the Downtown West Urban Renewal Plan; item 2

#### The item file holds no text of the item, only a stub (3 rows: 25, 152, 153)

- **Row 25**, vote 9505, 2010-08-03, clip 474, tally 3. Proposed: no link (`unlinked`, no_candidate). Blind: item 46. Verdict: **should link**.
  Minutes: "public grounds as shown on the plat or map of Tuscaloosa Ave. Relocation Record Map, which"
  Item read 46: CONSENT ITEM 46. WITH 1 & 21
  Item 46, the dedication of the Tuscaloosa Avenue Relocation Record Map (Case No. SUB2008-00109): the item file's text of items 1, 21 and 46 is `WITH 1 & 21` and the like; the agenda's own text names the matter.
  The blind reading's note: dedication of Tuscaloosa Ave Relocation Record Map; sheet prints items 1, 21, 46 only as WITH ...; agenda read: ITEM 46 is the dedication (21 is the vacation, 1 the rezoning)

- **Row 152**, vote 2612, 2022-04-05, clip 1534, tally 9. Proposed: no link (`unlinked`, two_or_more). Blind: item 60. Verdict: **should link**.
  Minutes: "hereby is authorized to execute, for and as the act of said City, an agreement with GMB"
  Item read 60: ADDENDUM ITEM 60. GMB Basketball
  Addendum item 60, whose text in the item file is `GMB Basketball` and nothing more; the minutes' resolution is the agreement with GMB Basketball, LLC.
  The blind reading's note: GMB Basketball, LLC consulting agreement; addendum item 60 whose listed text is GMB Basketball

- **Row 153**, vote 9514, 2010-08-03, clip 474, tally 2. Proposed: no link (`unlinked`, no_candidate). Blind: item 21. Verdict: **should link**.
  Minutes: "Vacation executed by Baptist Health Systems (Baptist Medical Center-Princeton), being the"
  Item read 21: (ph) ITEM 21. WITH 1 & 46
  Item 21, the vacation of Tuscaloosa Avenue; the item file's text is `WITH 1 & 46`.
  The blind reading's note: vacation of Tuscaloosa Avenue, Case SUB 2008-00109; sheet prints items 1, 21, 46 only as WITH ...; agenda read: ITEM 21 is the vacation (46 the dedication, same case no.)

#### The copy holds no item row for the meeting (no_items) (12 rows: 42, 54, 57, 58, 87, 133, 150, 151, 158, 162, 163, 167)

- **Row 42**, vote 5653, 2016-04-26, clip 954, tally 5. Proposed: no link (`unlinked`, no_items). Blind: item 34. Verdict: **should link**.
  Minutes: "PEP118CP 003703 Seven Springs Infrastructure $ (4,072.28)"
  ITEM 34 of the agenda's text (HABD Repayment and Seven Springs to Residential Infrastructure Support).
  The blind reading's note: no items in the sheet; Ord. 16-79 moves $325,501.77 HABD Repayment and $4,072.28 Seven Springs to Residential Infrastructure Support $329,574.05; number read in the agenda text at ITEM 34. (offset 17103)

- **Row 54**, vote 2577, 2022-04-26, clip 1541, tally 4. Proposed: no link (`unlinked`, no_items). Blind: item 21. Verdict: **should link**.
  Minutes: "additional appropriation of $6,525.00 provided for in the proposed ordinance."
  ITEM 21 of the agenda's text ($6,525.00 to the Legion Field camp).
  The blind reading's note: no items in the sheet; Ordinance 22-47 budget amendment $6,525.00 City Council consulting to Legion Field camp; number read from agenda text ITEM 21 (agenda says General Fund Budget, minutes General Fund and Donations Fund; same amount and purpose)

- **Row 57**, vote 5657, 2016-04-26, clip 954, tally 9. Proposed: no link (`unlinked`, no_items). Blind: item 77. Verdict: **should link**.
  Minutes: "$1,345.00, May 18-22, 2016 to attend American Institute of Architects"
  ITEM 77 of the agenda's text (the advance account of Renee Kemp-Rotan).
  The blind reading's note: no items in the sheet; advance account of Renee Kemp-Rotan, Philadelphia $1,345.00; number read in the agenda text at ITEM 77. (offset 40086)

- **Row 58**, vote 2583, 2022-04-26, clip 1541, tally 10. Proposed: no link (`unlinked`, no_items). Blind: item 57. Verdict: **should link**.
  Minutes: "Investments LLC, for the property located at 801 Tom Martin Drive and situated in the NE ¼ of"
  ITEM 57 of the agenda's text (Waypoint Investments, 801 Tom Martin Drive).
  The blind reading's note: no items in the sheet; Resolution 792-22 setting the May 24, 2022 zoning hearing, Waypoint Investments, 801 Tom Martin Drive; number read from agenda text P ITEM 57

- **Row 87**, vote 5651, 2016-04-26, clip 954, tally 3. Proposed: no link (`unlinked`, no_items). Blind: item 39. Verdict: **should link**.
  Minutes: "$90,000.00 to Recreation Center Flooring, $27,000.00 to Gym Floor Replacements, $81,000.00 to Resurface Pool Surface"
  ITEM 39 of the agenda's text (the parks capital budget ordinance).
  The blind reading's note: no items in the sheet; capital fund budget ordinance for parks ($11,252,500.00, Ord. 16-78), amended and adopted; number read in the agenda text at ITEM 39. (offset 19001), same appropriations

- **Row 133**, vote 2575, 2022-04-26, clip 1541, tally 2. Proposed: no link (`unlinked`, no_items). Blind: none. Verdict: **should link**.
  Minutes: "The following resolutions and ordinances designated as Consent Agenda items were"
  The consent agenda's vote of a meeting with no item row: the agenda's text prints 32 `CONSENT ITEM` markers. The blind reading gave `none` with `unsure` because one number cannot answer a vote on many items, and the comparison so read `right`; that was a gap of the M8 session's convention, not a finding that the vote acted on no item.
  The blind reading's note: no items in the sheet; this is the consent agenda vote, which adopted many agenda items at once (weed assessments ITEM 2 onward and other CONSENT items), so no single item number answers it; unsure how such a row is meant to be answered

- **Row 150**, vote 2578, 2022-04-26, clip 1541, tally 5. Proposed: no link (`unlinked`, no_items). Blind: item 25. Verdict: **should link**.
  Minutes: "refurbish and transform the former Five Points West Library located at 4626 Avenue V"
  CONSENT ITEM 25 of the agenda's text (Black & White Photography), voted by itself as Ordinance No. 22-48.
  The blind reading's note: no items in the sheet; Ordinance 22-48 Black & White Photography redevelopment agreement, $25,000.00 use value; number read from agenda text CONSENT ITEM 25, printed there as a Resolution on consent but voted by itself as an ordinance

- **Row 151**, vote 2582, 2022-04-26, clip 1541, tally 9. Proposed: no link (`unlinked`, no_items). Blind: item 23. Verdict: **should link**.
  Minutes: "JOHN REGAL BHAM: P O B 114 FT NW $5,321.67"
  ITEM 23 of the agenda's text (quitclaim to John Regal, $5,321.67).
  The blind reading's note: no items in the sheet; adoption of Ordinance 22-50, quitclaim to John Regal $5,321.67; number read from agenda text P ITEM 23 (ITEM 22 is the other John Regal deed)

- **Row 158**, vote 2581, 2022-04-26, clip 1541, tally 8. Proposed: no link (`unlinked`, no_items). Blind: item 23. Verdict: **should link**.
  Minutes: "JOHN REGAL BHAM: P O B 114 FT NW $5,321.67"
  ITEM 23 of the agenda's text (the motion for unanimous consent before row 151's adoption).
  The blind reading's note: no items in the sheet; unanimous consent motion on Ordinance 22-50, quitclaim to John Regal $5,321.67; number read from agenda text P ITEM 23 (ITEM 22 is the other John Regal deed, $5,077.83)

- **Row 162**, vote 2580, 2022-04-26, clip 1541, tally 7. Proposed: no link (`unlinked`, no_items). Blind: item 22. Verdict: **should link**.
  Minutes: "JOHN REGAL LOT 4 BLK 22 BHAM $5,077.83"
  ITEM 22 of the agenda's text (quitclaim to John Regal, $5,077.83).
  The blind reading's note: no items in the sheet; adoption of Ordinance 22-49, quitclaim to John Regal $5,077.83; number read from agenda text P ITEM 22 (ITEM 23 is the other John Regal deed)

- **Row 163**, vote 2576, 2022-04-26, clip 1541, tally 3. Proposed: no link (`unlinked`, no_items). Blind: item 1. Verdict: **should link**.
  Minutes: "For the property located at 4641 Highway 280 and situated in the SW¼ of Section 36, Township"
  ITEM 1 of the agenda's text (Case No. ZAC2021-00022, 4641 Highway 280).
  The blind reading's note: no items in the sheet; Ordinance 2060-G, Case No. ZAC2021-00022, A-1 to C-2 at 4641 Highway 280; number read from agenda text P(ph) ITEM 1

- **Row 167**, vote 2579, 2022-04-26, clip 1541, tally 6. Proposed: no link (`unlinked`, no_items). Blind: item 22. Verdict: **should link**.
  Minutes: "JOHN REGAL LOT 4 BLK 22 BHAM $5,077.83"
  ITEM 22 of the agenda's text (the motion for unanimous consent before row 162's adoption).
  The blind reading's note: no items in the sheet; unanimous consent motion on Ordinance 22-49, quitclaim to John Regal $5,077.83; number read from agenda text P ITEM 22 (ITEM 23 is the other John Regal deed, $5,321.67)

### Rows proposed `right` that the operator may want to see

- **Row 85**, vote 5494, clip 986. Proposed: item 50 by `amount` (3712.76 4172.64). Blind: item 50. The item file lists the same advance accounts twice, as items 50 and 63; the blind reading gave 50 with `unsure`, and the proposal is 50.

- **Row 88**, vote 2700, clip 1523. Proposed: no link (`unlinked`, no_candidate). Blind: none. A sympathy resolution from the floor; the addendum items 41 to 43 of this meeting have no text in the item file, so it cannot be ruled out that it is one of them.

## Every row

| n | vote | date | clip | tally | proposed | blind | verdict | minutes |
|---|---|---|---|---|---|---|---|---|
| 1 | 2320 | 2022-11-01 | 1605 | 0 | item 24 by `consent_section` (44 consent items) | adopted by the consent vote: yes | right | 2. That the sum of $4,578.52 shall be hereby fixed as a special assessment against the |
| 2 | 5473 | 2016-07-19 | 987 | 0 | item 12 by `consent_section` (50 consent items) | adopted by the consent vote: yes | right | Alabama that the Mayor is authorized to execute and deliver an agreement with Larry Hayes to |
| 3 | 2373 | 2022-09-27 | 1592 | 0 | item 23 by `consent_section` (46 consent items) | adopted by the consent vote: yes | right | Improvement Fund Budget of the City of Birmingham $4,812.00 unencumbered and unappropriated, sufficient to mee |
| 4 | 5731 | 2016-03-22 | 949 | 0 | item 23 by `consent_section` (33 consent items) | adopted by the consent vote: yes | right | Assessment as levied against PARAMOUNT AUTO LLC & JABARA A. MOSLEY |
| 5 | 9503 | 2010-08-03 | 474 | 0 | item 4 by `consent_section` (37 consent items) | adopted by the consent vote: no | wrong | be deferred to the regular meeting on Tuesday, August 10, 2010 at 9:30 o’clock a.m. |
| 6 | 9529 | 2010-07-20 | 472 | 0 | item 29 by `consent_section` (63 consent items) | adopted by the consent vote: yes | right | a Development Agreement with Ball Healthcare-Mountainview, Inc. in substantially the |
| 7 | 2596 | 2022-04-19 | 1536 | 0 | item 69 by `consent_section` (75 consent items) | adopted by the consent vote: yes | right | LLC., Mount Laurel, NJ, for the purchase of office furniture in the amount of $28,010.25 |
| 8 | 5414 | 2016-08-30 | 993 | 21 | item 29 by `amount` (9231.58) | item 29 | right | allowed to purchase the Property for the amount of $9,231.58 which represents the total amount of |
| 9 | 5327 | 2016-10-04 | 998 | 0 | item 47 by `consent_section` (86 consent items) | adopted by the consent vote: yes | right | ADDRESS: 3026 15th Street West LEGAL DESCRIPTION: LOT 9 BLK 2 OAKHURSTAS RECORDED IN MAP BOOK |
| 10 | 9374 | 2010-10-26 | 487 | 6 | item 56 by `case_number` (ZAC201000130) | item 56 | right | Case No. ZAC2010-00130 |
| 11 | 5363 | 2016-09-20 | 996 | 0 | item 53 by `consent_section` (68 consent items) | adopted by the consent vote: yes | right | ADDRESS: 4317 Pulaski Street LEGAL DESCRIPTION: LOT 20 BLK 8 BOYLES PARK AS RECORDED IN MAP |
| 12 | 9735 | 2010-01-26 | 443 | 4 | item 5 by `consent_section` (13 consent items) | adopted by the consent vote: yes | right | Lounge Retail Liquor Class I License to be used at The Plum, 108 |
| 13 | 5363 | 2016-09-20 | 996 | 0 | item 36 by `consent_section` (68 consent items) | adopted by the consent vote: yes | right | ADDRESS: 3428 32nd Avenue North LEGAL DESCRIPTION: LOTS 21 THRU 23 BLK 3 DOUGLASVILLE AS RECORDED |
| 14 | 2309 | 2022-11-15 | 1609 | 0 | item 60 by `consent_section` (60 consent items) | adopted by the consent vote: yes | right | Company, LLC., Muscatine, IA., for the purchase of one hundred twenty (120) office chairs in the amount of $47 |
| 15 | 2437 | 2022-08-16 | 1578 | 0 | item 22 by `consent_section` (24 consent items) | adopted by the consent vote: yes | right | Aerials, Duluth, MN, for the purchase of a 1999 International 4900 chassis bridge inspection truck |
| 16 | 5406 | 2016-08-30 | 993 | 13 | no link (`unlinked`, two_or_more) | item 23 | should link | AN ORDINANCE TO ADOPT THE BIRMINGHAM FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017 |
| 17 | 2380 | 2022-09-27 | 1592 | 7 | item 52 by `case_number` (ZAC202200009) | item 52 | right | Case No. ZAC2022-00009: The Council of the City of Birmingham will hold a public hearing |
| 18 | 5363 | 2016-09-20 | 996 | 0 | item 60 by `consent_section` (68 consent items) | adopted by the consent vote: yes | right | ADDRESS: 1909 Woodland Avenue LEGAL DESCRIPTION: LOT 3 BLK 7 OAKWOOD ESTS AS RECORDED IN MAP |
| 19 | 5778 | 2016-03-01 | 945 | 24 | item 49 by `amount` (1508.25) | item 49 | right | April Odom, Director of Communications, MAYOR’S OFFICE, Washington, DC, $1,508.25 |
| 20 | 5731 | 2016-03-22 | 949 | 0 | item 20 by `consent_section` (33 consent items) | adopted by the consent vote: yes | right | FOR HOSTING THE CONFERENCE USA MEN’S AND WOMEN’S BASKETBALL CHAMPIONSHIPS |
| 21 | 9529 | 2010-07-20 | 472 | 0 | item 69 by `consent_section` (63 consent items) | adopted by the consent vote: yes | right | ADDRESS: 1029 16th Street North Birmingham, Alabama 35203 |
| 22 | 2309 | 2022-11-15 | 1609 | 0 | item 21 by `consent_section` (60 consent items) | adopted by the consent vote: yes | right | per title search information 7108 Division Avenue in the City of Birmingham, more particularly described as: |
| 23 | 2565 | 2022-05-03 | 1542 | 0 | item 19 by `consent_section` (35 consent items) | adopted by the consent vote: yes | right | medical supplies - group 3, as needed at the unit prices on file in the office of the Purchasing Agent, for a  |
| 24 | 5394 | 2016-08-30 | 993 | 0 | item 37 by `consent_section` (58 consent items) | adopted by the consent vote: yes | right | 3913 Rutledge Avenue in the City of Birmingham, more particularly described as: LOT 13 BL 1 M A HINES 1ST ADD  |
| 25 | 9505 | 2010-08-03 | 474 | 3 | no link (`unlinked`, no_candidate) | item 46 | should link | public grounds as shown on the plat or map of Tuscaloosa Ave. Relocation Record Map, which |
| 26 | 2373 | 2022-09-27 | 1592 | 0 | item 32 by `consent_section` (46 consent items) | adopted by the consent vote: yes | right | Alabama that the Mayor shall execute and deliver an Agreement with HWB Community Development Corporation, unde |
| 27 | 9474 | 2010-08-31 | 479 | 11 | item 19 by `amount` (344000.00) | item 19 | right | in an amount not to exceed $344,000.00, to provide professional engineering services for the permitting of the |
| 28 | 5731 | 2016-03-22 | 949 | 0 | item 6 by `consent_section` (33 consent items) | adopted by the consent vote: yes | right | PEP122EXP MISC99 Expenses that are not Capital Proj (George Ward Park) $ (20,171.79) Evergreen Community Cente |
| 29 | 5333 | 2016-10-04 | 998 | 8 | no link (`unlinked`, no_candidate) | none | right | Ernestine Washington transitioned from Earth to Heaven on Sunday, October 2, 2016; and |
| 30 | 9478 | 2010-08-31 | 479 | 15 | item 44 by `amount` (9203187.00) | item 44 | right | by transferring $9,203,187.00 from Funds Available and appropriating $9,203,187.00 to Fund 002, Voluntary Reti |
| 31 | 9503 | 2010-08-03 | 474 | 0 | item 41 by `consent_section` (37 consent items) | adopted by the consent vote: yes | right | Assessment as levied against, KAF LLC & FAISAL ELNAHAM the person responsible for the |
| 32 | 9372 | 2010-10-26 | 487 | 4 | item 34 by `consent_section` (48 consent items) | adopted by the consent vote: yes | right | ADDRESS: 4301 Jackson Street |
| 33 | 5327 | 2016-10-04 | 998 | 0 | item 31 by `consent_section` (86 consent items) | adopted by the consent vote: yes | right | 1340 Woodland Avenue in the City of Birmingham, more particularly described as: LOT 14 BLK 40 WEST END LAND &  |
| 34 | 2604 | 2022-04-05 | 1534 | 0 | item 13 by `consent_section` (54 consent items) | adopted by the consent vote: yes | right | 122 Parcel ID: 22-32-4-29-39.000-RR; Batch No: M-18 |
| 35 | 9522 | 2010-07-27 | 473 | 7 | item 27 by `case_number` (SUB201000030) | item 27 | right | Vacation executed by Woodlawn Methodist Church and Cornerstone School, being the owners, |
| 36 | 2519 | 2022-06-07 | 1552 | 0 | item 10 by `consent_section` (45 consent items) | adopted by the consent vote: yes | right | 366 Parcel ID: 22-27-1-28-04.000-RR; Batch No: I-19 Legal: LOT 1 A G MEANS ADD TO MELVILLE COURT Location: 200 |
| 37 | 2596 | 2022-04-19 | 1536 | 0 | item 62 by `consent_section` (75 consent items) | adopted by the consent vote: yes | right | Services Inc., Acworth, GA in the amount of $3,008.63 to pay for flooring |
| 38 | 9529 | 2010-07-20 | 472 | 0 | item 4 by `consent_section` (63 consent items) | adopted by the consent vote: yes | right | Location: 8820 ZION CITY RD 35000 |
| 39 | 2596 | 2022-04-19 | 1536 | 0 | item 15 by `consent_section` (75 consent items) | adopted by the consent vote: yes | right | that the Mayor is authorized to expend funds to purchase 25 meeting yard signs for the Eastwood Neighborhood |
| 40 | 5738 | 2016-03-22 | 949 | 8 | item 57 by `text` (0.845 over 0.574) | item 57 | cannot tell | THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS, |
| 41 | 5327 | 2016-10-04 | 998 | 0 | item 52 by `consent_section` (86 consent items) | adopted by the consent vote: yes | right | ADDRESS: 516 Athens Avenue LEGAL DESCRIPTION: LOT 11 W H BROYLES SUR AS RECORDED IN MAP BOOK |
| 42 | 5653 | 2016-04-26 | 954 | 5 | no link (`unlinked`, no_items) | item 34 | should link | PEP118CP 003703 Seven Springs Infrastructure $ (4,072.28) |
| 43 | 2694 | 2022-02-01 | 1523 | 4 | item 25 by `amount` (24558.83) | item 25 | right | PATRICK CHATMAN N 120 FT OF LOTS 1 AND 2 $24,558.83 |
| 44 | 5475 | 2016-07-19 | 987 | 2 | item 56 by `amount` (2538.36 3712.76 4172.64 952.56) | item 56 | right | Alicia Brown, Social Media Manager, Mayor’s Office, Philadelphia, PA, $2,538.36, July 24- |
| 45 | 9475 | 2010-08-31 | 479 | 12 | item 21 by `amount` (1000.00 1500.00 2000.00) | item 21 | right | provides an annual allocation of funds (“City Funding”) to the City’s associated ninety-nine Neighborhood Asso |
| 46 | 5589 | 2016-05-17 | 957 | 14 | item 24 by `text+order` (0.895 over 0.801) | item 24 | right | 1752 33rd Street North, a.k.a. 3300 17th Avenue North |
| 47 | 5369 | 2016-09-20 | 996 | 6 | item 13 by `text` (0.900 over 0.263) | item 13 | right | ownership of the Zion Memorial Gardens Cemetery, located at 501 Tarrant Huffman Road |
| 48 | 9509 | 2010-08-03 | 474 | 7 | item 44 by `text` (0.852 over 0.292) | item 44 | right | permit to perform the necessary and required repairs to abate such nuisance and is requesting a |
| 49 | 5833 | 2016-02-09 | 942 | 6 | item 9 by `text` (0.990 over 0.277) | item 9 | right | authorized to execute a Contract for Professional Services with Public Resource Management Alliance Corporatio |
| 50 | 5483 | 2016-07-19 | 987 | 10 | no link (`unlinked`, no_candidate) | none | right | submitted by Bajalieh Brothers Catering and Concessions LLC to the City of Birmingham, |
| 51 | 2589 | 2022-04-19 | 1536 | 2 | item 7 by `text` (0.826 over 0.302) | item 7 | right | AN ORDINANCE TO REAPPORTION COUNCIL DISTRICT BOUNDARIES FOR THE |
| 52 | 5770 | 2016-03-01 | 945 | 15 | no link (`unlinked`, two_or_more) | item 14 | should link | City Account 5789 |
| 53 | 9691 | 2010-03-02 | 450 | 8 | item 18 by `amount` (5000.00) | item 18 | right | BE IT RESOLVED that the NAACP Birmingham Chapter is appointed fiscal agent for the Winnie |
| 54 | 2577 | 2022-04-26 | 1541 | 4 | no link (`unlinked`, no_items) | item 21 | should link | additional appropriation of $6,525.00 provided for in the proposed ordinance. |
| 55 | 5760 | 2016-03-01 | 945 | 5 | no link (`unlinked`, two_or_more) | item 9 | should link | City Account 5784 |
| 56 | 5408 | 2016-08-30 | 993 | 15 | no link (`unlinked`, two_or_more) | item 25 | should link | AN ORDINANCE TO ADOPT THE LAND BANK AUTHORITY FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017 |
| 57 | 5657 | 2016-04-26 | 954 | 9 | no link (`unlinked`, no_items) | item 77 | should link | $1,345.00, May 18-22, 2016 to attend American Institute of Architects |
| 58 | 2583 | 2022-04-26 | 1541 | 10 | no link (`unlinked`, no_items) | item 57 | should link | Investments LLC, for the property located at 801 Tom Martin Drive and situated in the NE ¼ of |
| 59 | 2438 | 2022-08-16 | 1578 | 1 | no link (`unlinked`, two_or_more) | item 1 | should link | Arlington-West End Plan herein adopted shall be held invalid by a court of competent jurisdiction |
| 60 | 5768 | 2016-03-01 | 945 | 13 | no link (`unlinked`, two_or_more) | item 13 | should link | City Account 5788 |
| 61 | 5828 | 2016-02-09 | 942 | 1 | no link (`unlinked`, no_candidate) | none | right | Mrs. Luvenia E. Little transitioned from Earth to Heaven on Friday, February 5, 2016 |
| 62 | 2591 | 2022-04-19 | 1536 | 4 | item 8 by `text` (0.894 over 0.665) | item 8 | right | BIRMINGHAM TO AMEND THE DEFINITION OF “CIGAR BAR” AND TO PROVIDE |
| 63 | 2572 | 2022-05-03 | 1542 | 7 | item 43 by `text` (0.645 over 0.153) | item 43 | right | Operating Authority Permit with one (1) Certificate of Public Necessity and Convenience is issued |
| 64 | 5287 | 2016-11-01 | 1003 | 6 | item 14 by `text` (0.722 over 0.311) | item 14 | right | Board of Directors for terms expiring August 31, 2022 be and hereby are confirmed: |
| 65 | 9536 | 2010-07-20 | 472 | 8 | no link (`unlinked`, no_candidate) | none | right | WHEREAS, recently, the Council received an invitation to attend the Strong Kids Program |
| 66 | 2699 | 2022-02-01 | 1523 | 9 | item 33 by `amount` (768.92) | item 33 | right | Mosquito Control Products, Saint Charles, IL in the amount of $768.92 |
| 67 | 5398 | 2016-08-30 | 993 | 5 | no link (`unlinked`, two_or_more) | item 15 | should link | AN ORDINANCE TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017 |
| 68 | 2691 | 2022-02-01 | 1523 | 1 | item 24 by `amount` (1200000.00) | item 24 | right | a Contract for Sale of Real Estate between the City of Birmingham and Legacy3 Group |
| 69 | 5597 | 2016-05-17 | 957 | 22 | item 44 by `amount` (1879.20 5187.42) | item 44 | right | Vatican City-Rome, Italy $5,187.42, July 19-23, 2015 to attend Human Rights Meetings with Pope Francis |
| 70 | 5761 | 2016-03-01 | 945 | 6 | no link (`unlinked`, two_or_more) | item 9 | should link | City Account 5784 |
| 71 | 2441 | 2022-08-16 | 1578 | 4 | item 16 by `text` (0.676 over 0.275) | item 16 | right | Mack be and hereby is appointed to the Board of Directors of the Birmingham Parking Authority, said term expir |
| 72 | 9743 | 2010-01-26 | 443 | 5 | item 1 by `text` (0.959 over 0.208) | item 1 | right | Birmingham to make it unlawful to park a motor vehicle in the front yard of a residence and or |
| 73 | 5737 | 2016-03-22 | 949 | 7 | item 57 by `text` (0.845 over 0.574) | item 57 | cannot tell | THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS, |
| 74 | 2611 | 2022-04-05 | 1534 | 8 | item 49 by `amount` (199900.00) | item 49 | right | submitted by The Pennington Group, Inc, 516 Scott Street Homewood, Alabama |
| 75 | 5769 | 2016-03-01 | 945 | 14 | no link (`unlinked`, two_or_more) | item 13 | should link | City Account 5788 |
| 76 | 2324 | 2022-11-01 | 1605 | 4 | item 5 by `amount` (46500.00) | item 5 | right | the additional appropriation of $46,500.00 provided for in the proposed ordinance. |
| 77 | 5591 | 2016-05-17 | 957 | 16 | item 26 by `text+order` (0.895 over 0.801) | item 26 | right | 1716 33rd Street North, a.k.a. 3300 17th Avenue North |
| 78 | 5403 | 2016-08-30 | 993 | 10 | no link (`unlinked`, two_or_more) | item 20 | should link | AN ORDINANCE TO ADOPT THE CORRECTIONS FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017 |
| 79 | 2321 | 2022-11-01 | 1605 | 1 | item 1 by `text` (0.843 over 0.195) | item 1 | right | transfer of an Off Premise Beer and Wine License to be used at 31st Street QP, 3100 12th Avenue |
| 80 | 5375 | 2016-09-20 | 996 | 12 | item 83 by `case_number` (SUB201600049) | item 83 | right | Case No. SUB 2016-00049 RESOLUTION NO. 1982-16 |
| 81 | 2606 | 2022-04-05 | 1534 | 2 | item 29 by `text` (0.922 over 0.297) | item 29 | right | for the construction of intersection improvements and maintenance of Sydney Drive |
| 82 | 5368 | 2016-09-20 | 996 | 5 | item 6 by `amount` (4376.00) | item 6 | right | Doris Guevara Survey: FAIRPOINT $4,376.00 |
| 83 | 5780 | 2016-03-01 | 945 | 26 | no link (`unlinked`, no_candidate) | none | right | the Home Going Celebration honoring the life, legacy and contributions of Mrs. Jacqueline Moore Givner |
| 84 | 5282 | 2016-11-01 | 1003 | 0 | item 23 by `text` (0.510 over 0.351) | none | wrong | opposition of statewide Amendment 14 of the Alabama Constitution being considered on the ballot |
| 85 | 5494 | 2016-07-12 | 986 | 4 | item 50 by `amount` (3712.76 4172.64) | item 50 | right | July 25-29, 2016 to attend Behind the Ballot Exhibit/Democratic National Convention be |
| 86 | 9527 | 2010-07-27 | 473 | 9 | no link (`unlinked`, no_candidate) | none | right | condolences to the family of James Eddie Threatt to be prepared by Council President Roderick |
| 87 | 5651 | 2016-04-26 | 954 | 3 | no link (`unlinked`, no_items) | item 39 | should link | $90,000.00 to Recreation Center Flooring, $27,000.00 to Gym Floor Replacements, $81,000.00 to Resurface Pool S |
| 88 | 2700 | 2022-02-01 | 1523 | 10 | no link (`unlinked`, no_candidate) | none | right | a resolution of sympathy for the family of Mr. Curtis Muhamed be prepared by the office of Councilor Carol Cla |
| 89 | 5371 | 2016-09-20 | 996 | 8 | item 77 by `amount` (5771.65) | item 77 | right | Lisa Cooper, Director of Economic Development, Mayor’s Office, Tokyo, Japan, $5,771.65, |
| 90 | 5598 | 2016-05-17 | 957 | 23 | item 45 by `amount` (1571.97) | item 45 | right | Washington, DC, $1,571.97, May 22-24, 2016 to attend Meetings with Department of Interior & National Park |
| 91 | 5732 | 2016-03-22 | 949 | 1 | item 4 by `text` (0.916 over 0.411) | item 4 | right | Solutions LLC and the City in an amount not to exceed $125,000.00 |
| 92 | 5335 | 2016-10-04 | 998 | 4 | item 84 by `amount` (323316.50) | item 84 | right | submitted by Alabama Power Company, P.O. Box 83960, Birmingham, AL 35283, for Lighting Services NESC Lease Agr |
| 93 | 5416 | 2016-08-30 | 993 | 23 | item 34 by `text` (0.773 over 0.250) | item 34 | right | feasibility study and funding from federal, state and local governmental agencies for a Pedestrian Bridge at t |
| 94 | 5290 | 2016-11-01 | 1003 | 9 | no link (`unlinked`, two_or_more) | none | right | prayers to the family of Freddie Jones, II, whose life was a portrait of service on behalf of others. |
| 95 | 2697 | 2022-02-01 | 1523 | 7 | item 29 by `text` (0.878 over 0.285) | item 29 | right | to the Zoning Board of Adjustment of the City of Birmingham, to fill the unexpired term of Henry L. Penick, re |
| 96 | 5586 | 2016-05-17 | 957 | 11 | item 21 by `text+order` (0.895 over 0.801) | item 21 | right | 1744 33rd Street North, a.k.a. 3300 17th Avenue North |
| 97 | 5480 | 2016-07-19 | 987 | 7 | no link (`no_item`, procedural) | none | right | adopted to go into Executive Session and upon the roll being called the vote was as follows: |
| 98 | 9371 | 2010-10-26 | 487 | 3 | no link (`unlinked`, no_candidate) | none | right | immense sorry to note the transition of Mr. Thomas E. |
| 99 | 5743 | 2016-03-22 | 949 | 4 | item 56 by `amount` (1200000.00 1250000.00) | item 56 | right | by appropriating $1,200,000.00 to Carver Theatre Improvements and $1,250,000.00 to the Birmingham Civil Rights |
| 100 | 5482 | 2016-07-19 | 987 | 9 | no link (`unlinked`, no_candidate) | none | right | submitted by Marble Ring LLC to the City of Birmingham, Alabama, dated June 21, 2016 for a |
| 101 | 2374 | 2022-09-27 | 1592 | 1 | item 22 by `amount` (6684.50) | item 22 | right | unappropriated, sufficient to meet the additional appropriation of $6,684.50 provided for in the proposed ordi |
| 102 | 5419 | 2016-08-30 | 993 | 26 | item 91 by `amount` (1896.72) | item 91 | right | Chaz Mitchell, Deputy Council Administrator, City Council, Washington, DC, $1,896.72, September 13-17, 2016 to |
| 103 | 5401 | 2016-08-30 | 993 | 8 | no link (`unlinked`, two_or_more) | item 18 | should link | AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2017 |
| 104 | 9524 | 2010-07-27 | 473 | 10 | no link (`unlinked`, no_candidate) | none | right | Bishop William E. Lockett, the new Presiding Prelate of the 5th Episcopal District to Birmingham, |
| 105 | 9470 | 2010-08-31 | 479 | 6 | no link (`unlinked`, no_candidate) | none | right | has declared August 31, 2010 as University of Alabama at Birmingham “Blazer” Day |
| 106 | 2378 | 2022-09-27 | 1592 | 5 | item 35 by `text` (0.974 over 0.181) | item 35 | right | to execute and deliver an agreement for Microtransit Services between River North Transit, LLC, a wholly owned |
| 107 | 5425 | 2016-08-30 | 993 | 1 | item 10 by `text` (0.704 over 0.391) | item 10 | right | consisting of 2.8 acres more or less, located at 9099 Liberty Parkway, in the City of Birmingham |
| 108 | 5782 | 2016-03-01 | 945 | 28 | item 18 by `text` (0.989 over 0.545) | item 18 | right | An Ordinance authorizing the Council President to sign the contract of Masters Solutions LLC and the “Lobbyist |
| 109 | 9465 | 2010-08-31 | 479 | 1 | item 1 by `case_number` (ZAC200500123 ZAC201000070) | item 1 | right | Case No. ZAC2010-00070 |
| 110 | 9685 | 2010-03-02 | 450 | 1 | item 1 by `case_number` (ZAC200900157) | item 1 | right | Regulations, Article VI: Supplementary Regulations and Modifications, Section 2.4c; Article VII: |
| 111 | 5286 | 2016-11-01 | 1003 | 5 | item 67 by `text` (0.778 over 0.307) | item 67 | right | an amount not to exceed Forty-Five Thousand Dollars ($45,000.00) for the purpose of providing |
| 112 | 2319 | 2022-11-15 | 1609 | 10 | item 9 by `amount` (100000.00) | item 9 | right | under which the City shall convey 20 multi-family affordable rental units in the Pratt City area |
| 113 | 5285 | 2016-11-01 | 1003 | 4 | item 67 by `text` (0.778 over 0.307) | item 67 | right | an amount not to exceed Forty-Five Thousand Dollars ($45,000.00) for the purpose of providing |
| 114 | 2696 | 2022-02-01 | 1523 | 6 | item 26 by `text` (0.964 over 0.229) | item 26 | right | PARTICIPATION IN THE ALABAMA DRUG ENFORCEMENT |
| 115 | 2692 | 2022-02-01 | 1523 | 2 | item 24 by `amount` (1200000.00) | item 24 | right | a Contract for Sale of Real Estate between the City of Birmingham and Legacy3 Group |
| 116 | 2607 | 2022-04-05 | 1534 | 3 | item 30 by `text` (0.972 over 0.376) | item 30 | right | AN ORDINANCE TO CREATE THE CITY OF BIRMINGHAM RETENTION |
| 117 | 5365 | 2016-09-20 | 996 | 2 | item 84 by `text` (0.693 over 0.271) | item 84 | right | Thomas Lucas, Jr. for a Division II Dance Permit to be used at Side Effects, 400 |
| 118 | 9689 | 2010-03-02 | 450 | 6 | item 14 by `amount` (150000.00 25000.00) | item 14 | right | for Professional Services with Handprint Bell Consulting, LLC, in substantially the same form as |
| 119 | 2567 | 2022-05-03 | 1542 | 2 | item 6 by `text` (0.854 over 0.365) | item 6 | right | that the City should transfer its interest in the Properties to the County in accordance with the Unification  |
| 120 | 2566 | 2022-05-03 | 1542 | 1 | item 3 by `text` (0.801 over 0.352) | item 3 | right | Restaurant Retail Liquor License to be used at Social, 1034 20th Street South, Birmingham |
| 121 | 5830 | 2016-02-09 | 942 | 3 | item 2 by `text` (0.539 over 0.312) | item 2 | right | hereby approves the application of Think Pink, Inc. to renew its City of Birmingham Solid Waste Facility Licen |
| 122 | 5596 | 2016-05-17 | 957 | 21 | item 43 by `amount` (1168.91 1287.47 1673.68 2086.64 481.42) | item 43 | right | Johnathan Austin, Councilor, City Council, Hilton Head Island, SC, $1,673.68, November 7- |
| 123 | 9734 | 2010-01-26 | 443 | 3 | no link (`unlinked`, no_candidate) | none | right | the Council of the City of Birmingham takes great pleasure in saluting Mr. Marcel Dareus, a |
| 124 | 5328 | 2016-10-04 | 998 | 1 | item 9 by `amount` (650000.00) | item 9 | right | PEP035GR 003810_002 Norwood Nghbd Streetscape along 12th Ave No $ 650,000.00 |
| 125 | 2571 | 2022-05-03 | 1542 | 6 | item 15 by `amount` (29471356.00 982183.00) | item 15 | right | Order #2 submitted by Brasfield and Gorrie LLC, 3021 7th Avenue South, Birmingham 35233 |
| 126 | 2693 | 2022-02-01 | 1523 | 3 | item 25 by `amount` (24558.83) | item 25 | right | PATRICK CHATMAN N 120 FT OF LOTS 1 AND 2 $24,558.83 |
| 127 | 2724 | 2022-01-11 | 1519 | 7 | item 65 by `text` (0.847 over 0.308) | item 65 | right | authorized on behalf of the City to execute a BOLD Program Agreement with Rebirth Community Corporation |
| 128 | 9737 | 2010-01-26 | 443 | 7 | item 2 by `text` (0.722 over 0.291) | item 2 | right | WHEREAS, a certain petition signed by The City of Vestavia Hills, Alabama, being the |
| 129 | 5289 | 2016-11-01 | 1003 | 8 | item 63 by `amount` (400.89 898.88) | item 63 | right | Steven Hoyt, Councilor, City Council, Atlanta, GA, $898.88, November 11-13 2016 to attend |
| 130 | 9400 | 2010-10-05 | 484 | 5 | no link (`unlinked`, no_candidate) | none | right | a resolution expressing condolences to the family of John Garrick |
| 131 | 2377 | 2022-09-27 | 1592 | 4 | item 30 by `amount` (1000000.00) | item 30 | right | Birmingham, the Birmingham Board of Education and IMC Financial Consulting, LLC, in substantially the same for |
| 132 | 2328 | 2022-11-01 | 1605 | 8 | item 50 by `case_number` (ZAC202200016) | item 50 | right | of the City of Birmingham (revisions to opioid replacement therapy treatment facilities and the addition of me |
| 133 | 2575 | 2022-04-26 | 1541 | 2 | no link (`unlinked`, no_items) | none | should link | The following resolutions and ordinances designated as Consent Agenda items were |
| 134 | 5757 | 2016-03-01 | 945 | 2 | item 7 by `cited_number` (97-183) | item 7 | right | SCHEDULE FOR “FUEL PIPELINE FACILITY” TO ARTICLE I “SCHEDULE OF BUSINESS LICENSES”, NAICS SECTOR 493 “WAREHOUS |
| 135 | 9370 | 2010-10-26 | 487 | 2 | no link (`unlinked`, no_candidate) | none | right | immense sorry to note the transition of Mr. Thomas E. |
| 136 | 5832 | 2016-02-09 | 942 | 5 | item 8 by `cited_number` (15-124) | item 8 | right | WHEREAS, the Council adopted Ordinance No. 15-124 on August 18, 2015 changing the minimum wage and making the  |
| 137 | 9528 | 2010-07-27 | 473 | 12 | no link (`unlinked`, no_candidate) | none | right | condolences to the family of Ernie Spangler to be prepared by Councilmember Lashunda Scales |
| 138 | 9521 | 2010-07-27 | 473 | 6 | item 26 by `case_number` (SUB201000029) | item 26 | right | 27th Place South, lying between 10th Avenue South and Hanover Circle. |
| 139 | 5590 | 2016-05-17 | 957 | 15 | item 25 by `text+order` (0.895 over 0.801) | item 25 | right | 1704 33rd Street North, a.k.a. 3300 17th Avenue North |
| 140 | 9377 | 2010-10-26 | 487 | 9 | item 9 by `cited_number` (02-113) | item 9 | right | TO INCREASE THE RATE OF THE LODGINGS TAX BY AN ADDITIONAL THREE-AND- ONE-HALF PERCENT |
| 141 | 2584 | 2022-04-26 | 1541 | 11 | no link (`unlinked`, no_items) | none | right | Deputy Chief John Fisher, Jr. dedicated his purposeful life and career in faithful service to both |
| 142 | 2585 | 2022-04-26 | 1541 | 12 | no link (`unlinked`, no_items) | none | right | Deputy Chief John Fisher, Jr. dedicated his purposeful life and career in faithful service to both |
| 143 | 5582 | 2016-05-17 | 957 | 7 | item 17 by `text+order` (0.888 over 0.801) | item 17 | right | 3264 17th Avenue North, a.k.a. 3300 17th Avenue North |
| 144 | 5585 | 2016-05-17 | 957 | 10 | item 20 by `text+order` (0.895 over 0.801) | item 20 | right | 1736 33rd Street North, a.k.a. 3300 17th Avenue North |
| 145 | 2586 | 2022-04-26 | 1541 | 13 | no link (`unlinked`, no_items) | none | right | live in communities that foster healthy growth and development. Child abuse and neglect is a |
| 146 | 5477 | 2016-07-19 | 987 | 4 | item 63 by `case_number` (SUB201600011) | item 63 | right | Vacation executed by MARATHON PETROLEUM COMPANY LP, Delaware limited |
| 147 | 9516 | 2010-07-27 | 473 | 1 | item 1 by `case_number` (ZAC201000064) | item 1 | right | Located at 1325 Edwards Lake Road, and situated in the SW |
| 148 | 9526 | 2010-07-27 | 473 | 13 | no link (`unlinked`, no_candidate) | none | right | condolences to the family of Ernie Spangler to be prepared by Councilmember Lashunda Scales |
| 149 | 9731 | 2010-01-26 | 443 | 0 | no link (`unlinked`, no_candidate) | none | right | Horn, a Senior at Ramsay High School, whose magic in the classroom and fast pace on the |
| 150 | 2578 | 2022-04-26 | 1541 | 5 | no link (`unlinked`, no_items) | item 25 | should link | refurbish and transform the former Five Points West Library located at 4626 Avenue V |
| 151 | 2582 | 2022-04-26 | 1541 | 9 | no link (`unlinked`, no_items) | item 23 | should link | JOHN REGAL BHAM: P O B 114 FT NW $5,321.67 |
| 152 | 2612 | 2022-04-05 | 1534 | 9 | no link (`unlinked`, two_or_more) | item 60 | should link | hereby is authorized to execute, for and as the act of said City, an agreement with GMB |
| 153 | 9514 | 2010-08-03 | 474 | 2 | no link (`unlinked`, no_candidate) | item 21 | should link | Vacation executed by Baptist Health Systems (Baptist Medical Center-Princeton), being the |
| 154 | 9534 | 2010-07-20 | 472 | 6 | no link (`unlinked`, no_candidate) | none | right | Neighborhood Summit that is being held Monday, August 30, 2010, at the Northeast YMCA |
| 155 | 9480 | 2010-08-31 | 479 | 7 | no link (`unlinked`, no_candidate) | none | right | has declared August 31, 2010 as University of Alabama at Birmingham “Blazer” Day |
| 156 | 9537 | 2010-07-20 | 472 | 9 | no link (`unlinked`, no_candidate) | none | right | WHEREAS, recently, the Council received an invitation to attend the Strong Kids Program |
| 157 | 5756 | 2016-03-01 | 945 | 1 | item 7 by `cited_number` (97-183) | item 7 | right | SCHEDULE FOR “FUEL PIPELINE FACILITY” TO ARTICLE I “SCHEDULE OF BUSINESS LICENSES”, NAICS SECTOR 493 “WAREHOUS |
| 158 | 2581 | 2022-04-26 | 1541 | 8 | no link (`unlinked`, no_items) | item 23 | should link | JOHN REGAL BHAM: P O B 114 FT NW $5,321.67 |
| 159 | 5831 | 2016-02-09 | 942 | 4 | item 8 by `cited_number` (15-124) | item 8 | right | WHEREAS, the Council adopted Ordinance No. 15-124 on August 18, 2015 changing the minimum wage and making the  |
| 160 | 9525 | 2010-07-27 | 473 | 11 | no link (`unlinked`, no_candidate) | none | right | Bishop William E. Lockett, the new Presiding Prelate of the 5th Episcopal District to Birmingham, |
| 161 | 5581 | 2016-05-17 | 957 | 6 | item 16 by `text+order` (0.895 over 0.801) | item 16 | right | 1745 33rd Street North, a.k.a. 3300 17th Avenue North |
| 162 | 2580 | 2022-04-26 | 1541 | 7 | no link (`unlinked`, no_items) | item 22 | should link | JOHN REGAL LOT 4 BLK 22 BHAM $5,077.83 |
| 163 | 2576 | 2022-04-26 | 1541 | 3 | no link (`unlinked`, no_items) | item 1 | should link | For the property located at 4641 Highway 280 and situated in the SW¼ of Section 36, Township |
| 164 | 5580 | 2016-05-17 | 957 | 5 | item 15 by `text+order` (0.895 over 0.801) | item 15 | right | 1749 33rd Street North, a.k.a. 3300 17th Avenue North |
| 165 | 2439 | 2022-08-16 | 1578 | 2 | no link (`unlinked`, two_or_more) | item 2 | should link | 6. The Amended Downtown West Plan is incorporated by reference as if fully set out |
| 166 | 9741 | 2010-01-26 | 443 | 11 | no link (`unlinked`, no_candidate) | none | right | Gadsden resident on rendering a great humanitarian deed, donating to the Birmingham Haiti Relief |
| 167 | 2579 | 2022-04-26 | 1541 | 6 | no link (`unlinked`, no_items) | item 22 | should link | JOHN REGAL LOT 4 BLK 22 BHAM $5,077.83 |
| 168 | 5584 | 2016-05-17 | 957 | 9 | item 19 by `text+order` (0.895 over 0.801) | item 19 | right | 1720 33rd Street North, a.k.a. 3300 17th Avenue North |
| 169 | 2587 | 2022-04-26 | 1541 | 14 | no link (`unlinked`, no_items) | none | right | live in communities that foster healthy growth and development. Child abuse and neglect is a |
| 170 | 9523 | 2010-07-27 | 473 | 8 | no link (`unlinked`, no_candidate) | none | right | condolences to the family of James Eddie Threatt to be prepared by Council President Roderick |
| 171 | 9533 | 2010-07-20 | 472 | 5 | no link (`unlinked`, no_candidate) | none | right | Golden Corral Restaurant, serves a public purpose; and |
| 172 | 5364 | 2016-09-20 | 996 | 1 | item 2 by `case_number` (ZAC201600016) | item 2 | right | For the properties located at 1800 and 1808 30th Street; situated in the NW |
| 173 | 5583 | 2016-05-17 | 957 | 8 | item 18 by `text+order` (0.895 over 0.801) | item 18 | right | 1717 33rd Street North, a.k.a. 3300 17th Avenue North |
| 174 | 5587 | 2016-05-17 | 957 | 12 | item 22 by `text+order` (0.895 over 0.801) | item 22 | right | 1748 33rd Street North, a.k.a. 3300 17th Avenue North |
| 175 | 2322 | 2022-11-01 | 1605 | 2 | item 2 by `cited_number` (1403-22) | item 2 | right | Concession, LLC, dated June 7, 2022, for the transfer of a Special Retail Liquor License 150, to be used at Ir |
| 176 | 5332 | 2016-10-04 | 998 | 7 | item 99 by `case_number` (ZAC201600022) | item 99 | right | (Case No. ZAC2016-00022) to change zone district boundaries from B-5, Mixed Business District to B-2, General  |
| 177 | 2573 | 2022-04-26 | 1541 | 0 | no link (`unlinked`, no_items) | none | right | Birmingham School of Law Chapter, during the commemoration of Law Day on May 1, 2022 |
| 178 | 2311 | 2022-11-15 | 1609 | 2 | item 3 by `case_number` (SUB202200064) | item 3 | right | A (20) twenty-foot alley extending from the north right-of-way line of 11th Court South |
| 179 | 5592 | 2016-05-17 | 957 | 17 | item 27 by `text+order` (0.895 over 0.801) | item 27 | right | 1737 33rd Street North, a.k.a. 3300 17th Avenue North |
| 180 | 2379 | 2022-09-27 | 1592 | 6 | item 51 by `case_number` (ZAC202200005) | item 51 | right | Case No. ZAC2022-00005: The Council of the City of Birmingham will hold a public hearing |
| 181 | 2574 | 2022-04-26 | 1541 | 1 | no link (`unlinked`, no_items) | none | right | Birmingham School of Law Chapter, during the commemoration of Law Day on May 1, 2022 |
