# The no-vote diagnosis: why a Birmingham agenda item has no vote linked to it

Plan `birmingham-vote-rematch`, M5. Written by `no_vote_diagnosis.py` beside this file, at commit `5b393e6` (`src/` clean), on 2027-01-02 01:23 UTC, read-only on the copy `docket_pilot_links` (the operator's export of 2027-01-01T21:02:38Z, whose 2026 carries the 16 links M4's rehearsal applied; the database's clock read 2027-01-02T01:23:39.617465+00:00), after the dry run's plan `/home/user/docket-pub-runs/vote-links/rematch/m2b/plan-all.json` (methods on: case_number, consent_section, text; reader `vote_passage/2`), with the cache `/home/user/docket-pub-runs/vote-links/cache`. The command is in the script's docstring; the per-row file is `/home/user/docket-pub-runs/vote-links/rematch/m5/items.jsonl`, one JSON line a row, from which every count here can be checked. Nothing was written to the database.

## What was counted

The population is every row of `agenda_items` in a Birmingham meeting that holds minutes votes (`source` `minutes_text`, no `minutes_reader`): 824 meetings, 52130 rows. The 10 meetings the plan holds (the twin clips) are left out with their 644 rows, since the plan has no lines for them and so says nothing of what it would link. Of the rest, 9827 rows are headings (`is_heading`: no leading marker and no description) and 41659 are items. 33486 items carry an active link (`vote_agenda_items.is_active`, any vote), 1209 more would get one from the plan's `new_link` lines, and 6964 have neither: the items diagnosed here (3518 of them in development meetings, the rest in held-out and reserve meetings, whose rows are counted but never quoted). The arithmetic: 9827 + 41659 = 51486 = 52130 - 644; 33486 + 1209 + 6964 = 41659; the kinds below add to 6964.

Each item is put in one kind; the script's docstring defines each. The kinds read from the agenda come first, in the order of the table, and the first that fits decides; then, among the stretches of the minutes the item's words stand in, the one with the highest score decides, ties in the order of the table, except that a marked consent item in the consent vote's stretch is `consent_in_stretch` whatever else holds it (the consent method keeps such an item). An item's words `stand in` a stretch of the minutes when its `text` score there, by the matcher's own `_scores` and `_weight` over the meeting's items, is at least `TEXT_FLOOR` (0.5), the consent method's rule. The section is read from `agenda_items.section` where filled (it is filled for no Birmingham row on the copy), else from the cached agenda text through `item_sections` (the agenda's printed order of business; the parser's list names the three business headings, the City Clerk's communications and the addendum), else from the nearest stored heading row above the item in the video index, which lists COMMUNICATIONS FROM THE MAYOR, PRESENTATIONS, NOMINATIONS and REQUESTS FROM THE PUBLIC where the agenda text prints those headings before the first item with no item under them.

## Counts by kind

| kind | items | share | consent | not consent | in development meetings |
|---|---:|---:|---:|---:|---:|
| `duplicate_row` | 255 | 3.7% | 16 | 239 | 110 |
| `no_text` | 258 | 3.7% | 18 | 240 | 132 |
| `agenda_withdrawn` | 275 | 3.9% | 29 | 246 | 129 |
| `agenda_tabled` | 15 | 0.2% | 0 | 15 | 7 |
| `agenda_deferred` | 3 | 0.0% | 0 | 3 | 1 |
| `section_communications` | 208 | 3.0% | 0 | 208 | 98 |
| `section_presentations` | 39 | 0.6% | 0 | 39 | 16 |
| `section_nominations` | 5 | 0.1% | 0 | 5 | 1 |
| `section_public` | 29 | 0.4% | 0 | 29 | 23 |
| `section_preliminary` | 6 | 0.1% | 0 | 6 | 2 |
| `notice_received` | 15 | 0.2% | 0 | 15 | 6 |
| `hearing_held` | 26 | 0.4% | 0 | 26 | 14 |
| `no_minutes_text` | 2 | 0.0% | 0 | 2 | 0 |
| `consent_in_stretch` | 182 | 2.6% | 182 | 0 | 74 |
| `in_consent_stretch_unmarked` | 2877 | 41.3% | 0 | 2877 | 1487 |
| `minutes_withdrawn` | 101 | 1.5% | 4 | 97 | 50 |
| `minutes_deferred` | 369 | 5.3% | 1 | 368 | 163 |
| `minutes_referred` | 263 | 3.8% | 2 | 261 | 145 |
| `minutes_held_over` | 10 | 0.1% | 0 | 10 | 5 |
| `in_a_vote` | 1076 | 15.5% | 4 | 1072 | 546 |
| `in_minutes_elsewhere` | 557 | 8.0% | 370 | 187 | 291 |
| `words_nowhere` | 393 | 5.6% | 9 | 384 | 218 |
| all | 6964 | 100% | 635 | 6329 | 3518 |

## Counts by year and kind

| year | items | `duplicate_row` | `no_text` | `agenda_withdrawn` | `agenda_tabled` | `agenda_deferred` | `section_communications` | `section_presentations` | `section_nominations` | `section_public` | `section_preliminary` | `notice_received` | `hearing_held` | `no_minutes_text` | `consent_in_stretch` | `in_consent_stretch_unmarked` | `minutes_withdrawn` | `minutes_deferred` | `minutes_referred` | `minutes_held_over` | `in_a_vote` | `in_minutes_elsewhere` | `words_nowhere` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2008 | 648 | 27 | 108 | 6 | 0 | 0 | 4 | 2 | 0 | 1 | 0 | 0 | 0 | 0 | 48 | 252 | 16 | 28 | 4 | 0 | 110 | 10 | 32 |
| 2009 | 679 | 25 | 47 | 3 | 0 | 0 | 0 | 1 | 0 | 3 | 0 | 0 | 2 | 0 | 19 | 312 | 16 | 42 | 2 | 0 | 158 | 25 | 24 |
| 2010 | 291 | 12 | 11 | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 1 | 1 | 0 | 0 | 160 | 10 | 25 | 14 | 0 | 45 | 2 | 8 |
| 2011 | 515 | 10 | 12 | 12 | 9 | 0 | 5 | 4 | 0 | 8 | 0 | 0 | 2 | 0 | 7 | 246 | 4 | 31 | 26 | 0 | 85 | 32 | 22 |
| 2012 | 481 | 9 | 2 | 24 | 0 | 0 | 3 | 2 | 0 | 0 | 0 | 0 | 2 | 0 | 31 | 257 | 3 | 21 | 22 | 0 | 59 | 12 | 34 |
| 2013 | 589 | 20 | 2 | 21 | 0 | 2 | 3 | 10 | 0 | 0 | 0 | 0 | 3 | 0 | 0 | 222 | 2 | 51 | 54 | 0 | 73 | 108 | 18 |
| 2014 | 498 | 20 | 1 | 11 | 0 | 0 | 5 | 5 | 0 | 0 | 1 | 0 | 0 | 0 | 41 | 281 | 3 | 11 | 30 | 0 | 45 | 0 | 44 |
| 2015 | 647 | 16 | 2 | 26 | 2 | 1 | 4 | 2 | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 355 | 3 | 33 | 31 | 0 | 105 | 11 | 54 |
| 2016 | 582 | 28 | 6 | 19 | 3 | 0 | 4 | 2 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 240 | 14 | 24 | 40 | 3 | 111 | 21 | 65 |
| 2017 | 647 | 30 | 10 | 19 | 0 | 0 | 16 | 1 | 0 | 1 | 0 | 2 | 5 | 0 | 1 | 241 | 10 | 63 | 19 | 2 | 91 | 118 | 18 |
| 2018 | 236 | 9 | 5 | 18 | 0 | 0 | 41 | 3 | 1 | 0 | 0 | 0 | 2 | 0 | 0 | 86 | 4 | 8 | 7 | 0 | 31 | 9 | 12 |
| 2019 | 310 | 14 | 2 | 61 | 0 | 0 | 38 | 1 | 3 | 0 | 0 | 2 | 3 | 0 | 0 | 48 | 1 | 4 | 2 | 0 | 29 | 94 | 8 |
| 2020 | 316 | 14 | 2 | 12 | 0 | 0 | 25 | 4 | 0 | 15 | 0 | 0 | 0 | 0 | 0 | 65 | 2 | 9 | 1 | 1 | 43 | 106 | 17 |
| 2021 | 177 | 7 | 11 | 11 | 0 | 0 | 25 | 0 | 0 | 0 | 0 | 1 | 2 | 0 | 0 | 64 | 0 | 4 | 4 | 4 | 30 | 2 | 12 |
| 2022 | 130 | 13 | 6 | 6 | 0 | 0 | 23 | 1 | 1 | 0 | 0 | 7 | 0 | 0 | 18 | 4 | 0 | 5 | 1 | 0 | 33 | 5 | 7 |
| 2023 | 15 | 1 | 0 | 2 | 1 | 0 | 4 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 | 4 | 1 | 0 |
| 2024 | 94 | 0 | 23 | 19 | 0 | 0 | 2 | 1 | 0 | 0 | 2 | 0 | 1 | 0 | 14 | 9 | 3 | 3 | 1 | 0 | 11 | 0 | 5 |
| 2025 | 71 | 0 | 6 | 2 | 0 | 0 | 4 | 0 | 0 | 0 | 2 | 0 | 2 | 0 | 0 | 21 | 4 | 6 | 3 | 0 | 9 | 0 | 12 |
| 2026 | 38 | 0 | 2 | 2 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 2 | 2 | 14 | 6 | 1 | 1 | 0 | 4 | 1 | 1 |
| all | 6964 | 255 | 258 | 275 | 15 | 3 | 208 | 39 | 5 | 29 | 6 | 15 | 26 | 2 | 182 | 2877 | 101 | 369 | 263 | 10 | 1076 | 557 | 393 |

## Breakdowns inside the kinds

`in_minutes_elsewhere`, by the clerk's phrase on the best line: (no phrase) 329, adopted 87, tabled 50, deferred 30, appointed 18, received 10, presented 10, read 9, referred 7, held_over 4, no_action 2, withdrawn 1.

`in_minutes_elsewhere`, by whether `read_passages` found the consent agenda's vote in the meeting: the reader found no consent vote in the meeting 406, the reader found a consent vote 151; of the consent items in the kind, 368 are in a meeting where it found none.

`in_consent_stretch_unmarked` (2877): the stored index lists the row between the consent headings for 2555 of them; by the agenda's section: INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS 2120, CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE 395, None 362; the words also stand under a heading of disposition for 36 and in another vote's stretch for 110; by the plan's state of the consent vote: ['consent_differs'] 1420, ['confirmed'] 1380, ['consent_differs', 'unlinked'] 26, ['confirmed', 'unconfirmed', 'unconfirmed'] 22, ['new_link'] 11, [] 11, ['unconfirmed'] 4, ['unlinked'] 3.

`words_nowhere`, by the index's section and the agenda's: consent/first_reading 183, consent/None 45, first_reading/first_reading 44, consent/final_passage 22, final_passage/final_passage 19, first_reading/None 18, final_passage/first_reading 16, None/first_reading 7; by whether the reader found a consent vote: found 383, none 10.

`in_a_vote`, by the state and reason (or method) the plan gives the vote whose stretch holds the item's words: suggestion/amount 353, unlinked/two_or_more 130, contradicted/text 123, contradicted/amount 107, contradicted/case_number 75, suggestion/text+order 56, suggestion/cited_number 50, suggestion/text+series 48, consent_differs/text 35, unconfirmed/two_or_more 13, confirmed/amount 11, new_link/text 11, unlinked/role_unknown 8, consent_differs/amount 8.

`words_nowhere`, by whether the meeting's minutes print `ALL OTHER MATTERS WENT OVER`: minutes print ALL OTHER MATTERS WENT OVER 387, no such line 6.

`minutes_deferred`, by the heading: deferred 204, introduced, read and deferred 165.

Items marked or placed as a first reading (`[First Reading]` in the text, or the section INTRODUCTION AND FIRST READING): 4408, by kind: `in_consent_stretch_unmarked` 2122, `in_a_vote` 762, `in_minutes_elsewhere` 308, `words_nowhere` 282, `minutes_deferred` 172, `minutes_referred` 172, `duplicate_row` 139, `consent_in_stretch` 130, `agenda_withdrawn` 130, `no_text` 90, `minutes_withdrawn` 64, `notice_received` 15, `agenda_tabled` 12, `minutes_held_over` 6, `section_communications` 3, `no_minutes_text` 1.

`notice_received`, by what the text is: receiving 15.

What the minutes say of the 328 items the agenda's section or form decided (the stretch their words stand best in, a check on the rule): elsewhere 139, consent 60, nowhere 57, vote 46, disposition 26; by kind and stretch: `section_communications` in elsewhere 130, `section_communications` in nowhere 35, `section_presentations` in consent 26, `section_communications` in consent 21, `section_communications` in vote 20, `section_public` in vote 18, `hearing_held` in disposition 17, `notice_received` in nowhere 8, `section_public` in consent 5, `section_presentations` in nowhere 5, `notice_received` in elsewhere 5, `hearing_held` in nowhere 4, `section_public` in disposition 4, `section_presentations` in vote 4, `section_nominations` in consent 4, `hearing_held` in vote 3, `section_presentations` in disposition 3, `section_preliminary` in nowhere 3, `hearing_held` in elsewhere 2, `section_communications` in disposition 2, `notice_received` in consent 2, `section_preliminary` in consent 2, `section_preliminary` in vote 1, `section_presentations` in elsewhere 1, `section_public` in elsewhere 1, `section_public` in nowhere 1, `section_nominations` in nowhere 1.

Items whose words stand in the consent vote's stretch too but better under a heading of disposition: `minutes_deferred` 107, `minutes_referred` 74, `minutes_withdrawn` 23, `minutes_held_over` 1.

The section read for every diagnosed item (class, source): first_reading from agenda 4299, final_passage from agenda 1548, consent from index 501, communications from agenda 177, first_reading from index 95, final_passage from index 82, consent from agenda 55, presentations from index 41, other from index 40, communications from index 39, public from index 35, old_new_business from index 21, none from - 16, preliminary from index 9, nominations from index 5, executive_session from index 1.

`consent_in_stretch`, by the plan's state of the consent vote: ['consent_differs'] 151, [] 31.

## Examples by kind, from development meetings only

Up to 20 a kind, spread over the years (every k-th item of the kind in clip order), each as the clip, the printed number, the first 120 characters of the item's text, and the words of the agenda or the minutes that place it (under 200 characters). No held-out or reserve meeting is quoted.

### `duplicate_row` (110 in development meetings)

- clip 115, item 15: ITEM 15. RESOLUTION NO. _____________ Whereas, the City of Birmingham and Cobb Environmental and Technical Services, Inc — another row of printed number 15 is linked
- clip 228, item 6: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $800,000.00 to Fund 001 General Fund – Revenue  — another row of printed number 6 is linked
- clip 317, item 9: A Resolution authorizing the Mayor to enter into an Agreement with the Birmingham-Jefferson Civic Center Authority to as — another row of printed number 9 is linked
- clip 448, item 18: A Resolution finding that the expenditure of funds allocated to the City’s ninety-nine (99) Neighborhood Associations on — another row of printed number 18 is linked
- clip 481, item 44: A Resolution approving the estimated expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Di — another row of printed number 44 is linked
- clip 520, item 21: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $10,000,000.00 to Planning, Engineering and Per — another row of printed number 21 is linked
- clip 562, item 3: ITEM 3. & 4 together — another row of printed number 3 is linked
- clip 625, item 34: An Ordinance authorizing the Mayor to execute a Purchase and Sale Agreement with Alabama Power Company under which Alaba — another row of printed number 34 is linked
- clip 688, item 42: A Resolution repealing, rescinding and cancelling Resolution No. 1462-13 adopted July 30, 2013 awarding a contract to Bi — another row of printed number 42 is linked
- clip 733, item 102: ADDENDUM (ph) ITEM 102. A public show cause hearing to consider revoking the business license(s) issued to Castro’s Prom — another row of printed number 102 is linked
- clip 877, item 1: A Resolution amending the Amended and Restated North Birmingham Urban Renewal and Urban Redevelopment Plan, and the hear — another row of printed number 1 is linked
- clip 944, item 39: AFTER RECONSIDERATION ITEM 39. ADDENDUM A Resolution authorizing the Council President to sign the contract of Masters S — another row of printed number 39 is linked
- clip 1007, item 56: ITEM 56. ADDENDUM An Ordinance â€œTO FURTHER AMEND THE GENERAL FUND BUDGETâ€ for the fiscal year ending June 30, 2017,  — another row of printed number 56 is linked
- clip 1027, item 144: A Resolution setting a public hearing April 18, 2017 to consider the adoption of an Ordinance “TO AMEND THE ZONING DISTR — another row of printed number 144 is linked
- clip 1037, item 5: A Resolution relative to the application of Do Dah Day, Inc. for a Special Events Retail License 140 to be used at Do Da — another row of printed number 5 is linked
- clip 1046, item 36: ADDENDUM ITEM 36. A Resolution appointing O. Tameka Wren, Esq. to the Industrial Development Board of the City of Birmin — another row of printed number 36 is linked
- clip 1151, item 29: A Resolution amending The World Games 2021 Local Organizing Committee and City of Birmingham Agreement. (Submitted by Co — another row of printed number 29 is linked
- clip 1162, item 20: A Resolution fixing a special assessment against the following properties for the abatement of noxious or dangerous weed — another row of printed number 20 is linked
- clip 1255, item 31: A Resolution setting a public hearing February 25, 2020 to consider the adoption of an Ordinance “TO AMEND THE ZONING DI — another row of printed number 31 is linked
- clip 1307, item 73: An Ordinance to levy ad valorem taxes for the City tax year commencing October 1, 2020, and to grant an exemption from a — another row of printed number 73 is linked

### `no_text` (132 in development meetings)

- clip 104, item 2: (ph) ITEM 2. — the row's text is '(ph) ITEM 2.': nothing to look for
- clip 104, item 21: ADDENDUM ITEM 21. — the row's text is 'ADDENDUM ITEM 21.': nothing to look for
- clip 165, item 22: (ph) ITEM 22. — the row's text is '(ph) ITEM 22.': nothing to look for
- clip 165, item 7: (ph) ITEM 7. — the row's text is '(ph) ITEM 7.': nothing to look for
- clip 165, item 30: ITEM 30. — the row's text is 'ITEM 30.': nothing to look for
- clip 165, item 53: ITEM 53. — the row's text is 'ITEM 53.': nothing to look for
- clip 216, item 12: ITEM 12. — the row's text is 'ITEM 12.': nothing to look for
- clip 216, item 45: ITEM 45. — the row's text is 'ITEM 45.': nothing to look for
- clip 216, item 1: (ph) ITEM 1. — the row's text is '(ph) ITEM 1.': nothing to look for
- clip 226, item 32: ITEM 32. WITHDRAWN — the row's text is 'ITEM 32. WITHDRAWN': nothing to look for
- clip 237, item 71: ITEM 71. — the row's text is 'ITEM 71.': nothing to look for
- clip 243, item 11: ITEM 11. — the row's text is 'ITEM 11.': nothing to look for
- clip 259, item 7: ITEM 7. WITHDRAWN — the row's text is 'ITEM 7. WITHDRAWN': nothing to look for
- clip 439, item 32: ITEM 32 — the row's text is 'ITEM 32': nothing to look for
- clip 505, item 24: ITEM 24. — the row's text is 'ITEM 24.': nothing to look for
- clip 505, item 14: ITEM 14. — the row's text is 'ITEM 14.': nothing to look for
- clip 1047, item 100: ADDENDUM ITEM 100 — the row's text is 'ADDENDUM ITEM 100': nothing to look for
- clip 1270, item 112: ITEM 112. ADDENDUM — the row's text is 'ITEM 112. ADDENDUM': nothing to look for
- clip 1494, item 90: ITEM 90. ADDENDUM — the row's text is 'ITEM 90. ADDENDUM': nothing to look for
- clip 1764, item 14: CONSENT ITEM 14. — the row's text is 'CONSENT ITEM 14.': nothing to look for

### `agenda_withdrawn` (129 in development meetings)

- clip 216, item 14: ITEM 14. WITHDRAWN NO VOTE NECESSARY — agenda: WITHDRAWN NO VOTE NECESSARY
- clip 513, item 1: An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2010-00132) to change zon — agenda: WITHDRAWN
- clip 521, item 40: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” by transferring $123,750.00 of Fund 131 Economic Recovery Zone W — agenda: WITHDRAWN
- clip 574, item 39: WITHDRAWN ITEM 39. An Ordinance "TO FURTHER AMEND THE GENERAL FUND BUDGET" by appropriating ($560,000 SHOULD BE THE CORR — agenda: WITHDRAWN An Ordinance "TO FURTHER AMEND THE GENERAL FUND BUDGET" by appropriating ($560,0
- clip 597, item 6: An Ordinance “TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2013,” as presented — agenda: WITHDRAWN
- clip 597, item 11: An Ordinance “TO ADOPT THE FAIR TRIAL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2013,” as presented by the May — agenda: WITHDRAWN
- clip 643, item 53: A Resolution approving bond funds be appropriated for the renovation, designing, construction, improving, reconstructing — agenda: WITHDRAWN
- clip 698, item 5: A Resolution revoking the Certificates of Public Necessity and Convenience issued to Progress House Taxicab Service, 360 — agenda: WITHDRAWN - A Resolution revoking the Certificates of Public Necessity and Convenience iss
- clip 813, item 9: A Resolution accepting the unit price bid of Utility Lines Construction Services, Inc., 617 – 13th Street North, Birming — agenda: WITHDRAWN
- clip 879, item 17: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2015, by increasing Revenue  — agenda: WITHDRAWN
- clip 921, item 29: A Resolution approving the appointment with Schneider Historic Preservation, LLC, Birmingham, in an amount not to exceed — agenda: NEXT ITEMS 36-72 WITHDRAWN PER PEP
- clip 1005, item 71: WITHDRAWN ITEM 71. ADDENDUM A Resolution approving the agreement with The Civil Rights Activist Committee, Birmingham, i — agenda: WITHDRAWN
- clip 1080, item 14: A Resolution supporting $30 million for the 5-year (2018-2023) capital budget for Legion Field, a portion of the $100 mi — agenda: WITHDRAWN
- clip 1128, item 57: A Resolution authorizing the Mayor to execute an Amendment to the PACT Agreement, dated August 2, 2016, Trane and the Ci — agenda: WITHDRAWN
- clip 1160, item 50: A Resolution expressing support for infrastructure upgrades at George Ward Park in an amount not to exceed $1.2 million  — agenda: WITHDRAWN
- clip 1175, item 59: A Resolution authorizing the Director of Planning, Engineering and Permits to issue a condemnation repair permit to Davi — agenda: WITHDRAWN
- clip 1317, item 3: A Resolution authorizing the Mayor to execute a Construction Right of Way Agreement between the City of Birmingham and L — agenda: WITHDRAWN
- clip 1458, item 81: ITEM 81. ADDENDUM WITHDRAWN A Resolution authorizing the Mayor to utilize funding received by the City of Birmingham fro — agenda: ADDENDUM WITHDRAWN
- clip 1586, item 38: ITEM 38. ADDENDUM WITHDRAW A Resolution authorizing the Mayor to execute for and as the act of said City, a management a — agenda: ADDENDUM WITHDRAW
- clip 1800, item 20: A Resolution confirming the previous Capital Budget appropriations. (Submitted by the Mayor and the City Council) (Recom — agenda: WITHDRAW

### `agenda_tabled` (7 in development meetings)

- clip 548, item 10: A Resolution urging the Jefferson County Legislative Delegation, the Alabama Legislature, and Governor to act favorably  — agenda: ITEM 10. TABLED 10
- clip 548, item 2: A Resolution relative to the application of Mark E. Pettaway, 3705 – 4th Street West, Birmingham for an Itinerant Junk D — agenda: ITEM 2 (TABLED EARLIER IN THE MEETING)
- clip 919, item 33: A Resolution accepting the lump sum bid of CRM SERVICES, LLC, Austell, Georgia, in the amount of $30,796.38, for the Eme — agenda: TABLED ITEM 33.
- clip 924, item 3: A Resolution relative to the application of Beejan Iradji for a Division I Dance Permit to be used at 8 Seconds, 2824 –  — agenda: (ph) ITEM 3. TABLED
- clip 943, item 36: A Resolution approving payment to Cumulus Birmingham, Birmingham, in the amount of $5,000.00, to provide advertisement,  — agenda: TABLED ITEM 36.
- clip 943, item 37: A Resolution approving payment to Jeremy Kemp dba Outdoor Event Specialties, LLC, Oneonta, Alabama, in the amount of $3, — agenda: TABLED ITEM 37.
- clip 1007, item 7: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2017, by appropriating $19,5 — agenda: ITEM 7. TABLED

### `agenda_deferred` (1 in development meetings)

- clip 927, item 2: A Resolution relative to the application of Ebonieyez Entertainment LLC for a Lounge Retail Liquor Class I License to be — agenda: REQUESTED TO BE DEFERRED INDEFINITELY PER COUNCILOR HOYT

### `section_communications` (98 in development meetings)

- clip 236, item 38: Receiving the Emergency Demolition Notice from the Director of Planning, Engineering and Permits relative to the demolit — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 561, item 44: Receiving an Emergency Purchase Notice from the Purchasing Agent relative to medical supplies.** — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 696, item 1: Receiving the Election Certification of the August 27, 2013 Mayor, City Council and Board of Education Election and the  — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 726, item 66: ADDENDUM ITEM 66. An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” for the fiscal year ending June 30, 2014, by a — agenda (index): under COMMUNICATIONS FROM THE CITY CLERK
- clip 943, item 48: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to professional engineering support services  — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1084, item 59: Receiving an Emergency Purchase Notice from the Purchasing Agent relative to an emergency purchase by the Public Works D — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1109, item 54: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the emergency purchase of a chill water pu — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1130, item 49: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the purchase of patrol vehicle items.** — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1135, item 69: ITEM 69. ADDENDUM A Resolution authorizing an expenditure, pursuant to 11-40-1 and 11-47-11, Code of Alabama 1975, in th — agenda (index): under COMMUNICATIONS FROM THE MAYOR
- clip 1156, item 34: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the purchase and repair of the circulating — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1166, item 58: Receiving the Emergency Repair Notice from the Purchasing Agent relative to the emergency repair of the bay doors at Fir — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1168, item 104: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the replacement of a gas water heater at F — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1184, item 67: Receipt from Segal Edward Drummond, Jr. President of Montclair Storage, LLC appealing the suspension of an application b — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1191, item 47: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to providing food to the detainees and staff  — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1262, item 50: Receiving the Emergency Repair Notice from the Purchasing Agent relative to the emergency repair of the HVAC unit at the — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1307, item 75: ITEM 75 ADDENDUM - A Resolution approving the Lounge Retail Liquor Class I License to be used at Perfect Catch — agenda (index): under COMMUNICATIONS FROM THE MAYOR
- clip 1324, item 92: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the replacement of a broken window unit at — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1455, item 73: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the repair of the air conditioning in a po — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1461, item 18: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the emergency purchase of two (2) A/C Unit — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK
- clip 1494, item 84: Receiving the Emergency Repair Notice from the Purchasing Agent relative to emergency repairs to the roof at the Equipme — agenda (agenda): under COMMUNICATIONS FROM THE CITY CLERK

### `section_presentations` (16 in development meetings)

- clip 259, item 34: ITEM 34. A Resolution requesting that the U.S. Senate and House of Representatives consider including funding for the Fi — agenda (index): under PRESENTATIONS
- clip 259, item 32: ITEM 32. A Resolution appointing Christian Service Mission to provide faith-based services to the Office of Council Pres — agenda (index): under PRESENTATIONS
- clip 307, item 1: A Resolution setting a public hearing on Wednesday, May 27, 2009 at 6:00 o’clock p.m. in the Council Chambers on the May — agenda (index): under Presentation of the Mayor's Proposed General Fund Budget; and Budget Message for Fiscal Year 2009-20
- clip 518, item 1: A Resolution setting a public hearing on Thursday, June 2, 2011 at 4:00 o’clock p.m. in the Council Chambers on the Mayo — agenda (index): under Presentation of the Mayor's Proposed General Fund; Capital Budget and Budget Message for Fiscal Year
- clip 518, item 1: A Resolution setting a public hearing on Thursday, June 2, 2011 at 4:00 o’clock p.m. in the Council Chambers on the Mayo — agenda (index): under Presentation of the Mayor's Proposed General Fund; Capital Budget and Budget Message for Fiscal Year
- clip 602, item 62: ITEM 62 A Resolution approving the appointment of Miles College, Fairfield, AL in an amount not to exceed $15,000 to pro — agenda (index): under PRESENTATIONS
- clip 602, item 59: P ITEM 59. An Ordinance providing for ordering an election to be held in the City of Birmingham on Tuesday, October 9, 2 — agenda (index): under PRESENTATIONS
- clip 646, item 59: ADDENDUM ITEM 59. A Resolution authorizing the Mayor to issue, on behalf of the City, a firm commitment to allocate $650 — agenda (index): under PRESENTATIONS
- clip 646, item 60: ADDENDUM ITEM 60. A Resolution amending Resolution No. 2279-12, adopted by the Council of the City of Birmingham on Dece — agenda (index): under PRESENTATIONS
- clip 646, item 61: ADDENDUM ITEM 61. A Resolution approving the following Advanced Expense Account: ** Jose Perry, Jr., Courier/Council Ass — agenda (index): under PRESENTATIONS
- clip 731, item 68: Addendum ITEM 68. A Resolution to set a public show cause hearing to consider revoking the business license(s) issued to — agenda (index): under PRESENTATIONS
- clip 1168, item 1: A Resolution setting a public hearing on Thursday, June 6, 2019 at 5:30 o’clock p.m. in the Council Chambers on the Mayo — agenda (index): under Presentation of the Mayor's Proposed General Fund; Capital Budget and Budget Message for Fiscal Year
- clip 1270, item 113: ITEM 113 ADDENDUM An Ordinance to amend the General Fund Budget for the fiscal year ending June 30, 2020 to transfer $7, — agenda (index): under PRESENTATIONS
- clip 1317, item 56: ITEM 56. A Resolution amending Resolution No. 465-20 adopted by the Council of the City of Birmingham March 10, 2020 aut — agenda (index): under PRESENTATIONS
- clip 1390, item 79: ITEM 79. ADDENDUM A Resolution authorizing the Mayor to enter into a Right of Way Encroachment License Agreement whereby — agenda (index): under PRESENTATIONS
- clip 1802, item 35: ADDENDUM ITEM 35. A Resolution approving the advanced expense account of an elected official. . — agenda (index): under PRESENTATIONS

### `section_nominations` (1 in development meetings)

- clip 1106, item 1: A Resolution setting a public hearing on Thursday, May 10, 2018 at 5:30 o’clock p.m., in the Council Chambers on the May — agenda (index): under ANNOUNCEMENT OF BOARDS AND AGENCIES EXPIRATIONS - June 2018

### `section_public` (23 in development meetings)

- clip 525, item 19: ADDENDUM ITEM 19. An Ordinance “TO FURTHER AMEND AND APPROVE THE GENERAL FUND BUDGET” for the fiscal year ending June 30 — agenda (index): under SPEAKERS
- clip 525, item 21: ADDENDUM ITEM 21. An Ordinance “TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2 — agenda (index): under SPEAKERS
- clip 525, item 22: ADDENDUM ITEM 22. An Ordinance “TO ADOPT THE NEIGHBORHOOD ALLOCATION FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 201 — agenda (index): under SPEAKERS
- clip 525, item 24: ADDENDUM ITEM 24. An Ordinance “TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012,” as presente — agenda (index): under SPEAKERS
- clip 525, item 26: ADDENDUM ITEM 26. An Ordinance “TO ADOPT THE CORRECTIONS FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012,” as prese — agenda (index): under SPEAKERS
- clip 525, item 27: ADDENDUM ITEM 27. An Ordinance “TO ADOPT THE FAIR TRIAL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012,” as pr — agenda (index): under SPEAKERS
- clip 525, item 28: ADDENDUM ITEM 28. An Ordinance “TO ADOPT THE BIRMINGHAM FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2012,” as presen — agenda (index): under SPEAKERS
- clip 525, item 29: ADDENDUM ITEM 29. An Ordinance “TO ADOPT THE COMMUNITY DEVELOPMENT BLOCK GRANT FUND BUDGET FOR THE FISCAL YEAR ENDING JU — agenda (index): under SPEAKERS
- clip 1378, item 56: ITEM 56. ADDENDUM An Ordinance “TO ADOPT THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2021, as presented — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 58: ITEM 58. ADDENDUM An Ordinance “TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2 — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 59: ITEM 59. ADDENDUM An Ordinance “TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 202 — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 60: ITEM 60. ADDENDUM An Ordinance “TO ADOPT THE NEIGHBORHOOD ALLOCATION FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 202 — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 62: ITEM 62. ADDENDUM An Ordinance “TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,” as presente — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 63: ITEM 63. ADDENDUM An Ordinance “TO FURTHER AMEND THE STORM WATER FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,”  — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 64: ITEM 64. ADDENDUM An Ordinance “TO ADOPT THE CORRECTIONS FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,” as prese — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 66: ITEM 66. ADDENDUM An Ordinance “TO ADOPT THE SPORTING AND ENTERTAINMENT RECRUITING FUND BUDGET FOR THE FISCAL YEAR ENDIN — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 67: ITEM 67. ADDENDUM An Ordinance “TO ADOPT THE REBUILD ALABAMA ACT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,”  — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 68: ITEM 68. ADDENDUM An Ordinance “TO ADOPT THE CAPITAL IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,”  — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 69: ITEM 69. ADDENDUM An Ordinance “TO ADOPT THE NEIGHBORHOOD REVITALIZATION FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, — agenda (index): under REQUEST FROM THE PUBLIC
- clip 1378, item 71: ITEM 71. ADDENDUM An Ordinance “TO ADOPT THE ALABAMA TRUST FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2021,” as pre — agenda (index): under REQUEST FROM THE PUBLIC

### `section_preliminary` (2 in development meetings)

- clip 733, item 103: ADDENDUM ITEM 103. A Resolution amending Resolution No. 734-14, adopted by the Council April 15, 2014 which changed the  — agenda (index): under MINUTES NOT READY: February 25 - April 15, 2104
- clip 1876, item 124: ADDENDUM ITEM 124. A Resolution amending Resolution 285-25, adopted by the Council March 4, 2025, approving the transfer — agenda (index): under STATEMENT OF CONDUCT OF BUSINESS All items designated as "Consent" are routine and non-controversial

### `notice_received` (6 in development meetings)

- clip 480, item 30: Receiving the Emergency Repair Notice from the Director of Planning, Engineering and Permits relative to emergency repai — agenda: the item is a receiving communication: Receiving the Emergency Repair Notice from the Director of Planning, Engineering and Permi
- clip 923, item 27: Receiving the emergency Repair Notice from the Director of Planning, Engineering and Permits relative to emergency repai — agenda: the item is a receiving communication: Receiving the emergency Repair Notice from the Director of Planning, Engineering and Permi
- clip 1080, item 34: Receiving an Emergency Purchase Notice from the Purchasing Agent relative to an emergency purchase for Public Works rela — agenda: the item is a receiving communication: Receiving an Emergency Purchase Notice from the Purchasing Agent relative to an emergency 
- clip 1550, item 31: Receiving the Emergency Repair Notice from the Purchasing Agent relative to Chiller Repair at Highland Golf and Tennis.* — agenda: the item is a receiving communication: Receiving the Emergency Repair Notice from the Purchasing Agent relative to Chiller Repair
- clip 1550, item 32: Receiving the Emergency Repair Notice from the Purchasing Agent relative to Repairs at City Hall for Burst Pipe.** — agenda: the item is a receiving communication: Receiving the Emergency Repair Notice from the Purchasing Agent relative to Repairs at Cit
- clip 1628, item 58: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the emergency request for repair of the HV — agenda: the item is a receiving communication: Receiving the Emergency Purchase Notice from the Purchasing Agent relative to the emergenc

### `hearing_held` (14 in development meetings)

- clip 321, item 2: A public hearing to consider the appeal of Lucile Consola, Margaret Foster, Eva Mae and Ida Bell Martin, Nathan Oliver,  — agenda: the item is a hearing held: A public hearing to consider the appeal of Lucile Consola, Margaret Foster, Eva Mae and Ida Bell Mar
- clip 467, item 1: A public show cause hearing, to consider revoking the business license(s) issued to Castro Promotions, Inc., d/b/a Conti — agenda: the item is a hearing held: A public show cause hearing, to consider revoking the business license(s) issued to Castro Promotion
- clip 554, item 1: A public show cause hearing to consider revoking the business license and bingo permit issued to Take-A-Step-Up, 1286 Oa — agenda: the item is a hearing held: A public show cause hearing to consider revoking the business license and bingo permit issued to Tak
- clip 595, item 2: A public show cause hearing to consider revoking the business license(s) issued to Nomtae Entertainment Event Center, LL — agenda: the item is a hearing held: A public show cause hearing to consider revoking the business license(s) issued to Nomtae Entertainm
- clip 669, item 3: A public show cause hearing to consider the possible revocation of the business licenses issued to Steven Eric Jackson,  — agenda: the item is a hearing held: A public show cause hearing to consider the possible revocation of the business licenses issued to S
- clip 1042, item 1: A public show cause hearing to consider the revocation of the business license(s) issued to South West Supermarket, LLC, — agenda: the item is a hearing held: A public show cause hearing to consider the revocation of the business license(s) issued to South We
- clip 1046, item 1: A public show cause hearing to consider the revocation of the business license(s) issued to South West Supermarket, LLC, — agenda: the item is a hearing held: A public show cause hearing to consider the revocation of the business license(s) issued to South We
- clip 1076, item 2: A public show cause hearing to consider revoking the business licenses issued to Anthony Earl Clark, dba Onyx, 615 8th A — agenda: the item is a hearing held: A public show cause hearing to consider revoking the business licenses issued to Anthony Earl Clark,
- clip 1094, item 2: A public show cause hearing to consider revoking the business licenses issued to Anthony Earl Clark, dba Onyx, 615 8th A — agenda: the item is a hearing held: A public show cause hearing to consider revoking the business licenses issued to Anthony Earl Clark,
- clip 1128, item 2: A public show cause hearing to consider revoking the business licenses issued to Express Mart of AL, L.L.C., 800 3rd Ave — agenda: the item is a hearing held: A public show cause hearing to consider revoking the business licenses issued to Express Mart of AL,
- clip 1208, item 2: A public hearing of an appeal from T. Michael Brown appealing the suspension of an application by Morningstar Storage to — agenda: the item is a hearing held: A public hearing of an appeal from T. Michael Brown appealing the suspension of an application by Mo
- clip 1208, item 2: A public hearing of an appeal from T. Michael Brown appealing the suspension of an application by Morningstar Storage to — agenda: the item is a hearing held: A public hearing of an appeal from T. Michael Brown appealing the suspension of an application by Mo
- clip 1872, item 1: A public show cause hearing to consider the matter of revoking the business license issued to Happy Hour Hangout, 2417 A — agenda: the item is a hearing held: A public show cause hearing to consider the matter of revoking the business license issued to Happy 
- clip 1983, item 1: A public show cause hearing to consider the matter of revoking the business license(s) issued to Beccar Inc., dba Nana F — agenda: the item is a hearing held: A public show cause hearing to consider the matter of revoking the business license(s) issued to Bec

### `consent_in_stretch` (74 in development meetings)

- clip 228, item 4: A Resolution authorizing the abatement of the nuisances existing on the following properties and the costs of such abate — consent vote [10766] (1.00): 337. 13-34-1-00-25.000-RR-04 1040 EL CAMINO DR 35217 POB 568 FT SO OF NE COR OF SW 1/4 NE 1/4 SEC 34 TP 16 S
- clip 236, item 3: A Resolution granting three (3) Certificates of Public Safety and Convenience to Legacy Limousine LLC, Trussville, Alaba — consent vote [10673] (0.81): Certificates of Public Necessity and Convenience are granted to Legacy Limousine, LLC, 459
- clip 236, item 22: A Resolution determining that the 2008 Magic City Classic Scholarship Breakfast, sponsored by the Birmingham Regional Ch — consent vote [10673] (0.92): of Commerce declaring the 2008 Magic City Classic Scholarship Breakfast that is being held
- clip 236, item 25: A Resolution determining that the District Four Holiday Festival to be held Thursday, December 4, 2008 at Shields Confer — consent vote [10673] (0.97): that is being held Thursday, December 4, 2008, from 6:00 – 9:00 p.m., at Shields Conference
- clip 236, item 31: A Resolution authorizing the Director of Planning, Engineering and Permits to issue a building permit to Louise Smith, t — consent vote [10673] (0.83): remove the weeds and trash from the premises within ten (10) days and make substantial repairs to
- clip 236, item 27: A Resolution electing the City’s option to have liens enforced as any other lien for municipal or other improvements and — consent vote [10673] (0.59): required by Act no. 105 of the Third Special Session of the Alabama Legislature 1971, as amended
- clip 333, item 12: A Resolution determining that the building or structure located at 425 – 4th Street Thomas, Birmingham, to be unsafe, a  — consent vote [10025] (0.97): 425 4th Street, Thomas
- clip 333, item 15: A Resolution determining that the building or structure located at 800 Avenue H Pratt City, Birmingham, to be unsafe, a  — consent vote [10025] (0.96): 800 Avenue H, PC
- clip 333, item 18: A Resolution determining that the building or structure located at 485 38th Avenue West, Birmingham, to be unsafe, a pub — consent vote [10025] (0.97): 485 38th Avenue West
- clip 333, item 21: A Resolution determining that the building or structure located at 3020 Balsam Avenue S.W., Birmingham, to be unsafe, a  — consent vote [10025] (0.97): 3020 Balsam Avenue SW
- clip 333, item 25: A Resolution authorizing the Director of Finance to make five (5) refunds in the total amount of $16,949.67. (Submitted  — consent vote [10025] (0.82): TOTAL $16,949.67
- clip 556, item 2: A Resolution authorizing the abatement of the nuisances existing on the following properties and the costs of such abate — consent vote [8719] (1.00): 298 22-12-3-08-24.000-RR; 3132 44TH TER N, P O B 428 FT S E OF NE INTER
- clip 556, item 4: A Resolution authorizing the abatement and removal of the following inoperable motor vehicle as a public nuisance existi — consent vote [8719] (0.82): Monte Carlo, White rusted, no tag or vin, located at 4268MORRIS AVE 35222, Parcel
- clip 556, item 9: A Resolution amending Resolution No. 1489-11 adopted by the Council on October 18, 2011, revoking three (3) Certificates — consent vote [8719] (0.83): Public Necessity and Convenience issued to CBS Charter and Tours, 4301 Crawford Avenue
- clip 1602, item 8: A Resolution authorizing the Mayor to enter into a Right of Way Encroachment License Agreement whereby Aptitude Birmingh — consent vote [2331] (0.99): stop signs, ADA parking stalls, crosswalks, updated traffic signals, storm drain connection,
- clip 1602, item 11: A Resolution authorizing the Mayor to execute and deliver an Agreement with Cancer Awareness Network for Children, Inc., — consent vote [2331] (0.99): program(s) will provide aid to families and patients in need as a result of the diagnosis. The fee for
- clip 1602, item 15: A Resolution approving and authorizing the Mayor to execute a Vendor Agreement with the University of Alabama Health Ser — consent vote [2331] (0.98): provides drug screen testing, pre-employment physicals, care for non-emergent on the job injuries
- clip 1602, item 18: A Resolution, pursuant to §11-47-19, Code of Alabama, 1975, authorizing the Mayor to expend funds in an amount not to ex — consent vote [2331] (1.00): purchase “No Dumping Signs”. The locations of the signs have not been determined. Said funds to
- clip 1602, item 23: A Resolution approving payment to Emergency Equipment Professionals, Pelham, Alabama, in the amount of $56,448.00, for t — consent vote [2331] (0.79): Safety Air PAK and Cylinder, in accordance with the Houston-Galveston Area Council (H-GAC)
- clip 1602, item 29: A Resolution approving the advanced expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — consent vote [2331] (0.67): ‘EXPENSE’ accounts of the following be and the same is hereby approved for payment:

### `in_consent_stretch_unmarked` (1487 in development meetings)

- clip 115, item 11: ITEM 11. ORDINANCE NO._______________ Whereas, the Liberty Highlands area of the City of Birmingham is a growing communi — consent vote [11173] (0.92): Whereas, the Liberty Highlands area of the City of Birmingham is a growing community in the
- clip 220, item 32: ITEM 32. An Ordinance to “FURTHER AMEND THE GENERAL FUND BUDGET” by transferring $325,000.65 of Fund 001 General Fund fr — consent vote [10826] (0.93): 500-003 Salaries & Wages-Appointed Salaries and Wages 157,811.04
- clip 255, item 52: A Resolution approving the estimated expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Di — consent vote [10593] (0.72): BE IT RESOLVED by the Council of the City of Birmingham that the employee expense accounts
- clip 333, item 31: ITEM 31. A Resolution approving the appointment of Miles College, Fairfield, Alabama, in the amount of $20,000.00, to pr — consent vote [10025] (0.98): Classic Football Game, which will be held at Legion Field Stadium, and provide in-kind services
- clip 451, item 13: A Resolution authorizing the Mayor to execute a Development Agreement with Integrated Medical Systems International, Inc — consent vote [9669] (0.88): improvements, including trees, street lights, sidewalks, and signage along certain portions Second
- clip 507, item 16: A Resolution approving the appointment of Lewis and Associates, Cooper City, Florida, in the amount of $10,000.00, inclu — consent vote [9274] (0.93): reimbursable expenses, to perform franchise fee compliance examination on the books of
- clip 530, item 6: A Resolution relative to the application of Jordan Scrap, Inc., for a Junk Dealer’s License to be used at 125 Finley Bou — consent vote [8989] (0.56): Ivor J. Brooks, Fire Chief, Birmingham Fire & Rescue, $1,723.00, August 24 – 28, 2011, to attend
- clip 572, item 20: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” by appropriating$19,167.00 to Cahaba Road/Highway 280 Improvemen — consent vote [8593] (0.89): PEP102CP 003740 Cahaba Road/Highway 280 Improvements $ 19,167.00
- clip 597, item 22: A Resolution approving the agreement with Dorsey Architects and Associates, Inc., Birmingham, in an amount not to exceed — consent vote [8347] (0.94): inclusive of any reimbursable expenses, to provide basic architectural services for design and
- clip 629, item 9: A Resolution authorizing the Mayor to execute a Construction Agreement for and on the behalf of the City of Birmingham b — consent vote [8036] (0.94): Project No. CMAQ-PE02( ) Reference No. 100039846 Village Creek Greenway Phase 2
- clip 696, item 17: A Resolution authorizing the Mayor to execute a Project Funding Agreement with Fern Street Enterprise, LLC under which F — consent vote [7550] (0.99): operate a “Dixie Fish Company” restaurant at 101 Resource Center Parkway in the City of
- clip 726, item 63: ADDENDUM ITEM 63. An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” for the fiscal year ending June 30, 2014, by a — consent vote [7319] (0.87): One Federal Place Sidewalks $ 106,362.56
- clip 808, item 17: A Resolution authorizing the Mayor to accept the proposal of Midwest Employers Casualty Company for Excess Workers’ Comp — consent vote [6812] (0.97): client authorization to bind coverage to permit Arthur J. Gallagher Risk Management Services, Inc.
- clip 855, item 51: A Resolution approving the advanced expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — consent vote [6529] (0.80): ‘EXPENSE’ accounts of the following be and the same is hereby approved for payment:
- clip 918, item 8: A Resolution authorizing the Mayor to execute a Laboratory Testing Agreement with the Water Works and Sewer Board of the — consent vote [6135] (0.99): Board, through its EnviroLab, will perform various water sampling tests for a term of one (1) year
- clip 927, item 4: A Resolution rescinding Resolution No. 1575-15, which was adopted by the Council October 13, 2015, approving the applica — consent vote [5968] (0.95): license being incorrect per the Alabama Alcoholic Beverage Control Board.
- clip 971, item 54: A Resolution approving the following Advanced Expense Accounts: (Submitted by the Mayor) (Recommended by the Director of — consent vote [5564] (0.93): Sherri Nielson, Executive Assistant to the Mayor, Mayor’s Office, Las Vegas, NV, $2,517.08,
- clip 1028, item 28: An Ordinance “TO AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2017, by transferring $356,163.00 fr — consent vote [5036] (0.92): 99999.513-020 Weed Abatements (Operation Green Wave) 356,163.00
- clip 1106, item 76: ADDENDUM ITEM 76. A Resolution approving payment to Kinetic, Birmingham, AL, for the purchase of website enhancement and — consent vote [4485] (0.92): Birmingham, AL, for the purchase of website enhancement and rebranding of the Birmingham
- clip 1270, item 66: A Resolution amending Resolution No. 63-18, adopted by the Council January 9, 2018, fixing a special assessment against  — consent vote [3491] (0.80): Due to lack of documentation.

### `minutes_withdrawn` (50 in development meetings)

- clip 123, item 1: An Ordinance “TO AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2007-00199) to change zone distri — NOTE: The following matters were withdrawn: | Single Family District to M-1A General Industrial District, filed by Russ Jones of Davidson
- clip 209, item 9: A Resolution allowing the Birmingham Water Works and Sewer Board of the City of Birmingham to defease its obligations un — NOTE: The following matters were withdrawn: | pay or defease the series 1998-A G.O. Warrants, the Series 1998-B G.O. while using the Bond
- clip 215, item 1: A Resolution granting Rare Transportation LLC, 154 Highland View Drive, Birmingham two (2) additional Temporary Certific — NOTE: The following matters were withdrawn: | (2) additional Temporary Certificates of Public Necessity and Convenience to operate a
- clip 237, item 24: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by unappropriating $1,695,659.50 from Salaries and Wages from Ci — NOTE: The following matter was withdrawn: | unappropriating $1,695,659.50 from Salaries and Wages from City Departments and
- clip 237, item 35: A Resolution increasing the annual base salary of the City Council from $15,000.00 to $35,000.00 and the Council Preside — NOTE: The following matter was withdrawn: | $35,000.00 and the Council President’s salary from $17,500.00 to $37,500.00, effective
- clip 240, item 2: A Resolution relative to the application of Crohns and Colitis Foundation – AL/NWFL for an Annual Bingo Permit to be use — NOTE: The following matters were withdrawn: | A Resolution relative to the application of Crohns and Colitis Foundation-AL/NWFL for an
- clip 285, item 22: A Resolution approving payment to Birmingham Jefferson County Animal Control, Birmingham, in the amount of $63,389.02 pe — NOTE: The following matters were withdrawn: | month to month basis until such time that a new contract can be awarded. [Appropriated in the FY
- clip 378, item 33: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $554,104.00 to Planning, Engineering and Permit — NOTE: The following matters were withdrawn: | implementation and refinement of its Storm Water Management Program; work with the Alabama
- clip 448, item 1: A Resolution relative to the application of Daniel Day McSweeney for an On and Off Premise Beer and Wine License to be u — NOTE: The following matters were withdrawn: | Premise Beer and Wine License to be used at Daniel Day Gallery and Melody Madeit, 3023-3025
- clip 480, item 27: A Resolution approving payment to Bright House Networks, Tampa, FL, in the amount of $824.52 for cable fees for the Dire — NOTE: The following matters were withdrawn: | A Resolution approving payment to Bright House Networks, Tampa, FL, in the
- clip 483, item 27: An Ordinance to amend Title 12 “Licensing and Regulation” Chapter 1 “Advertising”, Section 12-1-2 “posting advertisement — NOTE: The following matter was withdrawn: | Section 12-1-2 “posting advertisements on fences, buildings, poles, viaducts, etc.” of the
- clip 500, item 27: A Resolution determining that the banquet, parade and day in the park honoring the Honorable Demetrius C. Newton by the  — NOTE: The following matters were withdrawn: | Honorable Demetrius C. Newton by the Fairfield Industrial High School Alumni
- clip 513, item 1: An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2010-00132) to change zon — NOTE: The following matters were withdrawn: | filed by Randall Morgan Smith, representing the owner, Rufus Biggs, for property
- clip 595, item 36: An Ordinance “TO FURTHER AMEND THE STORM WATER FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2013,” as presented by th — NOTE: The following matters were withdrawn: | An Ordinance “TO FURTHER AMEND THE STORM WATER FUND BUDGET
- clip 678, item 12: A Resolution approving an agreement with Urban Impact, Inc., Birmingham, in an amount not to exceed $30,000.00, to provi — NOTE: The following matters were withdrawn: | Historical Fourth Avenue Business District and maintenance of its historical structures, and
- clip 794, item 12: A Resolution (1) finding that the total payment of $7,575.00 to the Birmingham Jefferson County Transit Authority to mat — NOTE: The following matters were withdrawn: | Jefferson County Transit Authority to match funds for one (1) large bus shelter to be placed
- clip 920, item 27: A Resolution authorizing the Mayor to execute a Standard Project Resolution and Plans with the State of Alabama Departme — NOTE: The following matters were withdrawn: | Roadway Lighting on Corridor X (Future I-22) from 4,500 Feet West on I-65 to I-65 Route
- clip 997, item 99: A Resolution setting a public hearing October 25, 2016 to consider the adoption of an Ordinance “TO AMEND THE ZONING DIS — NOTE: The following matters were withdrawn: | the owner, Realty Income Corp. for the property located at 5110 Oporto Madrid Blvd. situated in the
- clip 1019, item 47: A Resolution accepting and approving the proposal of Hitachi Data Systems Corp., Santa Clara, California, to provide, in — NOTE: The following matters were withdrawn: | Clara, California, to provide, install and monitor a security camera surveillance system for the
- clip 1046, item 4: A Resolution authorizing the Mayor to execute an Agreement for Consulting Services with STRADA Professional Services, LL — NOTE: The following matter(s) were withdrawn: | funding has been approved and included in the City’s General Fund Budget for FY2017-2018.

### `minutes_deferred` (163 in development meetings)

- clip 115, item 3: (ph) ITEM 3. A Resolution relative to the application of Giau Le for an Off Premise Beer and Wine License to be used at  — THE FOLLOWING MATTER WAS DEFERRED: | Beer and Wine License to be used at Eastlake Supertter Texaco, 421 Oporto Madrid
- clip 254, item 1: An Ordinance amending Title III: “Miscellaneous Regulations,” Article VIII; “Zoning Board of Adjustment,” Section 5: “Po — THE FOLLOWING MATTERS WERE DEFERRED: | authority to grant a special exception for the re-establishment of legal non-conforming uses,
- clip 375, item 2: A Resolution relative to the application of Alabamians for Education, Inc. for a Class II Bingo Permit to be used at 500 — THE FOLLOWING MATTERS WERE DEFERRED: | Inc. for a Class II Bingo Permit to be used at 500 Palisades Boulevard, Birmingham, and the
- clip 467, item 6: A Resolution relative to the application of Razzle Inc for a Special Retail Liquor License160 to be used at Razzle, 1201 — THE FOLLOWING MATTERS WERE DEFERRED: | License160 to be used at Razzle, 1201 Bessemer Road Suite A, Birmingham, and the hearing of
- clip 482, item 22: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by transferring $1,200,000.00 from Fund Balance and appropriatin — THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED: | transferring $1,200,000.00 from Fund Balance and appropriating $1,200,000.00 to Planning,
- clip 525, item 23: ADDENDUM ITEM 23. & 20 An Ordinance “TO ADOPT THE HIGHWAY IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 20 — THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND DEFERRED: | adopted that, “An Ordinance “TO ADOPT THE HIGHWAY IMPROVEMENT FUND
- clip 557, item 2: A Resolution relative to the application of Cornelius Callins for a Division I Dance Permit to be used at Klub Mazerati, — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | Dance Permit to be used at Klub Mazerati, 800 20th Street Ensley, Suite A, Birmingham, and
- clip 606, item 38: A Resolution approving the appointment of Shepphard-Harris & Associates, P.C., Birmingham, in an amount not to exceed $1 — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | adopted that a resolution approving the appointment of Shepphard-Harris & Associates, P.C.,
- clip 655, item 2: A Resolution relative to the application of Randy Shunnarah for a Lounge Retail Liquor Class I License to be used at Sun — THE FOLLOWING MATTER(S) WERE DEFERRED: | Liquor Class I License to be used at Sunset Lounge, 409 – 41st Street South, Birmingham, and the
- clip 656, item 25: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $27,000.00 to Planning, Engineering and Permits — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | Engineering and Permits – Appointed Salaries for the two (2) Deputy Director positions
- clip 656, item 34: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $346,360.00 to Public Works for Classified Sala — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | ($4,960.00) for 20th Street repairs, and Utilities – Alarm System ($30,000.00) from Use
- clip 714, item 1: An Ordinance amending Title Two “Zone Districts,” Article II “Commercial Classifications,” Section 1, Subsection 2.21, S — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | Article VI “Supplementary Regulations and Modifications,” by adding Section 21 “Payday
- clip 877, item 8: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2015, by increasing Revenue  — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | $1,500,000.00 to Vehicles (Police & Fire), $1,200,000.00 to Weed Abatement, $1,593,116.00
- clip 931, item 53: ADDENDUM P ITEM 53. An Ordinance to amend â€œThe Business License Code of the City of Birmingham, Alabama,â€ as adopted — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | additional NAICS sub-sector and corresponding license schedule for “Other Transit and
- clip 947, item 3: An Ordinance authorizing the Council President to sign the contract of Masters Solutions LLC and the “Lobbyist Registrat — THE FOLLOWING MATTER(S) WERE DEFERRED: | administrative measures are completed in a manner to procure the services contracted,” be
- clip 1023, item 42: A Resolution appointing two (2) members to the Birmingham Planning Commission, said terms expiring October 6, 2022. (Sub — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED: | Commission, said terms expiring October 6, 2022 be deferred to the regular meeting on Tuesday,
- clip 1028, item 31: A Resolution authorizing the Mayor to execute, for and as the act of said City, an Agreement with the Birmingham Urban L — THE FOLLOWING MATTER(S) WERE DEFERRED: | job training and workforce development certification programs for citizens grades 9-12 and
- clip 1049, item 76: A Resolution approving the agreement with Shadow Lawn Memorial Gardens Maintenance and Perpetual Care Association, in an — THE FOLLOWING MATTER(S) WERE DEFERRED: | to maintain graves, burial places, walks, driveways, roads and boundary fences located on Shadow
- clip 1163, item 16: An Ordinance approving, and authorizing the Mayor to execute a Contract for Sale of Mortgage and Redevelopment of Real E — THE FOLLOWING MATTER(S) WERE DEFERRED: | Equipment Rentals will obtain clear title to the property and undertake a project to expand its
- clip 1528, item 2: A Resolution relative to the application of Montego Temple for a Division I Dance Permit to be used at Mahogany, 1709 3r — THE FOLLOWING MATTERS WERE DEFERRED: | Dance Permit to be used at Mahogany, 1709 3rd Avenue West, Birmingham, and the hearing

### `minutes_referred` (145 in development meetings)

- clip 226, item 30: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET FOR FISCAL YEAR ENDING JUNE 30, 2008” by transferring 1,980,000.0 — THE FOLLOWING MATTERS WERE REFERRED TO THE COMMITTEE: | YEAR ENDING JUNE 30, 2008” by transferring 1,980,000.00 of Fund 102 Capital Improvement
- clip 480, item 10: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by transferring $100,000.00 from Non Departmental – 2010 Recover — THE FOLLOWING MATTERS WERE INTRODUCED, READ, AND REFERRED TO | appropriating $100,000.00 to Non Departmental – Bank Loan Interest.
- clip 521, item 26: A Resolution approving payment to Dar-ran Furniture Ind., Inc., High Point, North Carolina for office furniture as neede — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | and adopted that “A Resolution approving payment to Dar-ran Furniture Ind., Inc., High
- clip 521, item 32: A Resolution approving payment to Kreuger International (KI), Green Bay, Wisconsin for office furniture as needed for a  — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | and adopted that “A Resolution approving payment to Kreuger International (KI), Green
- clip 550, item 3: A Resolution relative to the application of Anthony Rudolph, 1017 Tarrant Huffman Road, Birmingham for an Itinerant Junk — THE FOLLOWING MATTERS WERE REFERRED: | Huffman Road, Birmingham for an Itinerant Junk Dealer’s Permit, and the hearing of all
- clip 591, item 5: A Resolution relative to the application of Leroy Johnson, 4126 – 40th Place North, Birmingham for an Itinerant Junk Dea — THE FOLLOWING MATTER(S) WERE REFERRED TO THE PUBLIC SAFTETY | A Resolution relative to the application of Leroy Johnson, 4126 – 40th Place North,
- clip 660, item 54: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” for the fiscal year ending June 30, 2013, by transferring $1,016 — THE FOLLOWING MATTER(S) WERE REFERRED TO THE COMMITTEE OF TH | Your Block (Park Improvements), $75,000.00 to Sixteenth Street Baptist Church, $221,250.00
- clip 660, item 15: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $355,000.00 to Non Departmental – Transfer to F — THE FOLLOWING MATTER(S) WERE REFERRED TO THE COMMITTEE OF TH | $255,000.00 to Human Resource System Replacement and $100,000.00 to IMS Computer
- clip 690, item 24: A Resolution opposing the current and alternate plans the Alabama Department of Transportation (ALDOT) is proposing for  — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | requesting that ALDOT relocate the Interstate 20/59 access bridges via the Finley Avenue
- clip 698, item 15: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $117,000.00 to Non Departmental – Transfer to F — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND REFERRED  | Equipment Management – Equipment from Miscellaneous Revenue received.” be referred to
- clip 728, item 99: A Resolution supporting the redesign and replacement option for the I- 20/59 bridge corridor through Downtown Birmingham — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND REFERRED | integrity of intrastate and interstate traffic and commerce along this corridor” be referred
- clip 820, item 46: A resolution approving the agreement with Volkert, Inc., Birmingham, AL, in an amount not to exceed $922,479.00, inclusi — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | County ALDOT Project No. HPP-1602(510) Finley Boulevard Extension East from 26th Street to
- clip 867, item 9: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” for the fiscal year ending June 30, 2015, by transferring $1,500 — THE FOLLOWING MATTER WAS REFERRED TO THE COMMITTEE: | Crossplex Warm-up Pool and appropriating $1,500,000.00 to Regions Baseball Stadium. be
- clip 918, item 9: A Resolution authorizing the Mayor to execute a Contract with Burr Forman to provide legal services in an amount not to  — THE FOLLOWING MATTER(S) WERE REFERRED: | Forman to provide legal services in an amount not to exceed $750,000.00 for a term ending
- clip 921, item 24: A Resolution authorizing the Mayor to execute a Mobile Pay Services Agreement between the City of Birmingham and Passpor — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | park services, including mobile applications, voice, SMS, and a web portal, in an amount not to
- clip 936, item 9: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2016, by appropriating $123, — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | Maxway Roof Repair, said funding source being Miscellaneous Revenue received from BP oil
- clip 971, item 24: A Resolution authorizing the incorporation of The Birmingham - Jefferson County Port Authority under Chapter 94 of Title — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | County Port Authority under Chapter 94 of Title 11 of the Code of Alabama (1975) and the
- clip 1004, item 10: A Resolution authorizing the Mayor to execute a Funding Agreement with The U.S. National Senior Sports Organization, d.b — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | U.S. National Senior Sports Organization, d.b.a. The National Senior Games Association
- clip 1005, item 14: A Resolution authorizing the Mayor to execute a Wellness and Disease Management Program with Employee Care Management LL — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | ECMLLC will provide skills, expertise and professional experience to assist the City in
- clip 1027, item 5: A Resolution relative to the application of Michael Robert Miller for a Division II Dance Permit to be used at Iron City — THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE: | Division II Dance Permit to be used at Iron City Development, LLC, 100 3rd Avenue North,

### `minutes_held_over` (5 in development meetings)

- clip 1009, item 21: An Ordinance to amend Title 2, “General Government,” Chapter 2, “Council,” Section 15, “Ordinances, Resolutions, Motions — THE FOLLOWING MATTER WAS INTRODUCED, READ, AND HELD OVER: | Section 15, “Ordinances, Resolutions, Motions and Contracts,” of the General Code of
- clip 1010, item 14: An Ordinance approving and authorizing the Mayor to execute a Lease and Agreement for Professional Services with Fisher  — THE FOLLOWING MATTER(S) WERE HELD OVER: | located at 421 8th Avenue North, to Fisher Chiropractic for use two days per week, for a
- clip 1036, item 24: An Ordinance to amend Section 4 of Ordinance No. 17-23, establishing the “Healthy Food Incentive Program for the City of — THE FOLLOWING MATTER(S) WERE HELD OVER: | Food Incentive Program for the City of Birmingham,” to amend the start date for accepting
- clip 1065, item 5: An Ordinance to amend Title 3, “Finance and Fiscal,” Chapter 3, “Purchasing and Contracting,” to add Section 3-3-18, “No — THE FOLLOWING MATTER(S) WERE HELD OVER UNTIL SEPTEMBER 19, | An Ordinance to amend Title 3, “Finance and Fiscal,” Chapter 3, “Purchasing and
- clip 1376, item 11: An Ordinance authorizing the Mayor to execute a Grant Agreement with the Birmingham Emergency Communication District (“B — THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND HELD OVER | Birmingham for overtime compensation to ensure adequate personnel are being deployed as

### `in_a_vote` (546 in development meetings)

- clip 115, item 22: ITEM 22. RESOLUTION NO. ______________________ BE IT RESOLVED by the Council of the City of Birmingham, Alabama, that th — vote 11176 (adoption; plan suggestion/amount; 0.89): sum bid of Thirteen Million Eight Hundred Eighty Thousand Two Hundred Dollars and 00/100
- clip 215, item 8: An Ordinance “TO ADOPT THE COMMUNITY DEVELOPMENT BLOCK GRANT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2009,” as p — vote 10894 (adoption; plan suggestion/text+order; 0.95): Development Block Grant Budget, as presented by the Mayor on May 20, 2008, attached hereto
- clip 236, item 14: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET AND CAPITAL FUND BUDGET” by transferring $90,000.00 of Fund 001 G — vote 10680 (adoption; plan suggestion/amount; 0.89): 540-001 Echo Highlands NA (12070_12073_15199) 10,000.00
- clip 297, item 15: A Resolution accepting the lump sum bid of S & W Electric Company, Inc., Birmingham, in the amount of $14,656.00, for th — vote 10323 (adoption; plan suggestion/amount; 0.89): 35201, for the disposal of eighteen (18) transformers located at the FAIRGROUNDS,
- clip 324, item 15: A Resolution approving the appointment of Choy Lichenstein, LLC, Birmingham, in an amount not to exceed $150,000.00, to  — vote 10052 (adoption; plan contradicted/amount; 0.90): Choy Lichenstein, LLC, Birmingham, AL, in an amount not to exceed $150,000.00, to represent
- clip 378, item 31: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET AND CAPITAL BUDGET” by appropriating $5,000,000.00 to New Starts  — vote 9883 (adoption; plan suggestion/amount; 0.86): Curb/Gutters - ADA 158,980.00
- clip 470, item 6: An Ordinance “TO ADOPT THE CAPITAL BUDGET for the Fiscal Year ending June 30, 2011 and the CAPITAL IMPROVEMENT PROGRAM c — vote 9549 (defer; plan unlinked/two_or_more; 0.99): recommended Capital Improvement projects for said fiscal year and for the four years thereafter,
- clip 528, item 9: A Resolution approving the agreement with Frost, Cummings, Tidwell Group, LLC, Birmingham, in an amount not to exceed $1 — vote 9011 (adoption; plan suggestion/amount; 0.92): $150,000.00, to assemble financial projections, provide syndication consulting, transaction
- clip 557, item 54: A Resolution approving the agreement with Herrington Architects PC, Birmingham, in an amount not to exceed $128,930.00,  — vote 8711 (adoption; plan suggestion/amount; 0.88): Herrington Architects PC, Birmingham, AL, in an amount not to exceed $128,930.00, inclusive of
- clip 617, item 32: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” by appropriating $255,305.50 to Planning, Engineering and Permit — vote 8175 (defer; plan contradicted/amount; 0.97): preparation costs to be reimbursed up to seventy-five percent (75%) by F.E.M.A.” be deferred two
- clip 714, item 21: An Ordinance supplementing Ordinance No. 13-146 to provide for the issuance and sale of a $2,690,000.00 original princip — vote 7478 (unanimous_consent; plan suggestion/cited_number; 0.97): Obligation Capital Improvement Bond, Series 2013-B, in an original principal amount of
- clip 808, item 9: An Ordinance authorizing the issuance of Taxable General Obligation Refunding Bonds, Series 2014-D. [First Reading] (Sub — vote 6814 (adoption; plan unlinked/two_or_more; 0.89): The indebtedness evidenced by the Series 2014-D Bonds shall be a general obligation of the
- clip 874, item 40: ADDENDUM ITEM 40. A Resolution approving the following Expense Accounts: ** Terry Burney, Chief Administrative Analyst,  — vote 6346 (adoption; plan suggestion/amount; 0.84): Terry Burney, Chief Administrative Analyst, Mayor’s Office, Houston, TX, $1,767.24, May
- clip 922, item 51: A Resolution determining that the building or structure located at 1632 Madison Avenue SW aka 120 Madison Avenue SW (2 A — vote 6065 (adoption; plan suggestion/text+order; 0.94): RESOLUTION NO. 1632-15
- clip 971, item 18: A Resolution authorizing the Mayor to execute an Agreement with Empowerment, Inc. under which Empowerment shall host the — vote 5568 (adoption; plan suggestion/amount; 0.72): funds and things of value in aid of Empowerment, Inc. Steel City Jazz Festival; and
- clip 1019, item 26: An Ordinance authorizing the Mayor, upon receipt of payment in the amount of $2,150.76, to execute a quitclaim deed to B — vote 5133 (unanimous_consent; plan contradicted/amount; 0.80): Bank of America Survey: 1st Add to Central $2,150.76
- clip 1047, item 57: An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” for the fiscal year ending June 30, 2017, by transferring $250,0 — vote 4912 (adoption; plan unconfirmed/token_after_vote; 0.65): PR135CP 003845 Recreation Center Impr-Replace Gym Floors (186,797.26)
- clip 1170, item 37: A Resolution authorizing the Director of Planning, Engineering and Permits to issue a condemnation repair permit to Wilb — vote 3917 (adoption; plan suggestion/text+series; 0.87): and trash from the premises within ten (10) days and make substantial repairs to the building(s) or
- clip 1374, item 2: An Ordinance “TO FURTHER AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2020-00004) to change zon — vote 3279 (adoption; plan new_link/case_number; 0.52): BIRMINGHAM” (Case No. ZAC2020-00009) to change zone district boundaries from B-6 (Health
- clip 1528, item 23: A Resolution assenting to the vacation of 1,997 square feet of the right of way that is located parallel to and between  — vote 2680 (adoption; plan contradicted/case_number; 0.69): Vacation executed by The Board of Trustees of The University of Alabama on behalf of The

### `in_minutes_elsewhere` (291 in development meetings)

- clip 209, item 19: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2009, as presented by the Ma — BUDGET” for the fiscal year ending June 30, 2009, as presented by the Mayor on May 20, 2008 ‖ with amendments,“ be deferred to the regular meeting on Tuesday, July 8, 2008 at
- clip 500, item 7: An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET AND NEIGHBORHOOD ALLOCATIONS FUND BUDGET” by transferring $324.00 — Transfer from Fund 031 Neighborhood Allocations $ (324.00)
- clip 500, item 28: A Resolution determining that the building or structure located at 2500 Lee Avenue S.W., Birmingham, to be unsafe, a pub — 2500 Lee Avenue SW
- clip 549, item 25: A Resolution urging the Mayor to locate within the 2011-2012 budget $50,000.00 to support the Birmingham Education Found — for Education”, a worthy educational initiative geared towards significantly elevating the ‖ quality of education for 25,000 students within the Birmingham City Schools,” be
- clip 699, item 5: An Ordinance amending Title 12, Chapter 14 of the General City Code 1980 to add a new chapter to establish regulations f — General City Code 1980 to add a new chapter to establish regulations for mobile food vehicles ‖ FOLLOWING MATTER WAS INTRODUCED, READ AND DEFERRED:
- clip 1008, item 67: P ITEM 67. ADDENDUM An Ordinance to amend Title 2, â€œGeneral Government,â€ Chapter 2, â€œCouncil,â€ Section 15, â€œOr — under THE FOLLOWING MATTER(S) WERE INTRODUCED, | Section 15, “Ordinances, Resolutions, Motions and Contracts,” of the General Code of ‖ ordinances and resolutions for consideration by the Council, was
- clip 1065, item 34: ADDENDUM ITEM 34 A Resolution supporting the continuation of the federal Deferred Action for Childhood Arrivals (DACA) p — and encouraging Congress to create a permanent path to legal residency for DACA ‖ continuation of the federal Deferred Action for Childhood Arrivals (DACA0 progra
- clip 1160, item 10: A Resolution fixing a special assessment against the following properties for the abatement of noxious or dangerous weed — Legal: THE N 34 FT OF LOTS 7 & 8 BLK 613 BHAM W/L OF 30TH ST AT A PT 173-1/3 FT N OF
- clip 1160, item 24: A Resolution authorizing the abatement and removal of the following inoperable motor vehicle as a public nuisance existi — CHEVY CAVALIER COLOR: GOLD TAG: 1BW7735 VIN: UNKNOWN located at 2012
- clip 1160, item 38: A Resolution authorizing the abatement and removal of the following inoperable motor vehicle as a public nuisance existi — 4 DOOR BUICK CAR COLOR: MAROON TAG: UNKNOWN VIN: UNKNOWN
- clip 1160, item 56: A Resolution determining that the building or structure located at 1134 – 4th Terrace West, Birmingham, to be unsafe, a  — 1134 4th Terrace West
- clip 1160, item 69: A Resolution determining that the building or structure located at 7816 – 6th Avenue North, Birmingham, to be unsafe, a  — 7816 6th Avenue North
- clip 1160, item 84: A resolution approving payment to Paul Pierce Paint Body, Birmingham, in the amount of $3,155.80 for wreck repair to aut — Paint Body, Birmingham, AL in the amount of $3155.80 for wreck repair to automobile on vehicle ‖ the Birmingham City Code, be and the same hereby is approved.
- clip 1255, item 29: A Resolution setting a public hearing February 25, 2020 to consider the adoption of an Ordinance “TO AMEND THE ZONING DI — CB-2, Contingency General Business District, B-6, Health and Institutional District and CO&I, ‖ Smitherman and adopted, that a “A Resolution setting a public hearing February 2
- clip 1324, item 12: A Resolution authorizing the abatement and removal of the following inoperable motor vehicle as a public nuisance existi — TRAILBLAZER COLOR: BROWN TAG: UNKNOWN VIN: UNKNOWN
- clip 1324, item 27: A Resolution amending Resolution No. 1147-20, adopted by the Council June 9, 2020, fixing a special assessment in the am — costs of such demolition has been reported to the Council to be the sum of $4,068.00; and
- clip 1324, item 41: A Resolution amending Resolution No. 1161-20, adopted by the Council June 9, 2020, fixing a special assessment in the am — ADDRESS: 912 44th Street North
- clip 1324, item 54: A Resolution amending Resolution No. 1206-20, adopted by the Council June 16, 2020, fixing a special assessment in the a — 20 adopted on the June 16, 2020; be amended due to a clerical error in the case number to
- clip 1324, item 67: A Resolution fixing a special assessment in the amount of $9,733.84 against the property located at 1709 – 50th Street E — ADDRESS: 1709 50th Street Ensley
- clip 1324, item 81: A Resolution amending Resolution No. 877-20, adopted by the Council May 12, 2020, fixing a special assessment against va — LOT 12 HOWARD COLLEGE EST 1ST ADD

### `words_nowhere` (218 in development meetings)

- clip 123, item 2: A Resolution ratifying and confirming Improvement Ordinance No. 3379-D, An Ordinance to provide for the construction of  — nowhere (best stretch 0.19); the minutes print ALL OTHER MATTERS WENT OVER
- clip 230, item 69: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.36); the minutes print ALL OTHER MATTERS WENT OVER
- clip 334, item 33: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.37); the minutes print ALL OTHER MATTERS WENT OVER
- clip 501, item 27: A Resolution setting a public hearing March 8, 2011 to consider the adoption of an Ordinance “TO AMEND THE ZONING DISTRI — nowhere (best stretch 0.34); the minutes print ALL OTHER MATTERS WENT OVER
- clip 584, item 60: ITEM 60- WEEDS CLICK THIS ONE — nowhere (best stretch 0.35); the minutes print ALL OTHER MATTERS WENT OVER
- clip 607, item 62: A Resolution approving the estimated expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Di — nowhere (best stretch 0.36); the minutes print ALL OTHER MATTERS WENT OVER
- clip 629, item 17: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.38); the minutes print ALL OTHER MATTERS WENT OVER
- clip 729, item 48: ADDENDUM ITEM 48. A Resolution approving the advanced expense accounts of city employees. — nowhere (best stretch 0.37); the minutes print ALL OTHER MATTERS WENT OVER
- clip 771, item 26: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.48); the minutes print ALL OTHER MATTERS WENT OVER
- clip 806, item 23: A Resolution approving the estimated expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Di — nowhere (best stretch 0.34); the minutes print ALL OTHER MATTERS WENT OVER
- clip 855, item 46: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.46); the minutes print ALL OTHER MATTERS WENT OVER
- clip 874, item 43: ADDENDUM ITEM 43. A Resolution approving the advanced expense accounts of city employees. — nowhere (best stretch 0.27); the minutes print ALL OTHER MATTERS WENT OVER
- clip 920, item 54: ADDENDUM ITEM 54. A Resolution approving the itemized expense accounts of city employees. — nowhere (best stretch 0.31); the minutes print ALL OTHER MATTERS WENT OVER
- clip 927, item 47: A Resolution approving the advanced expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.42); the minutes print ALL OTHER MATTERS WENT OVER
- clip 948, item 49: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.34); the minutes print ALL OTHER MATTERS WENT OVER
- clip 991, item 74: A Resolution approving the itemized expense accounts of city employees. (Submitted by the Mayor) (Recommended by the Dir — nowhere (best stretch 0.31); the minutes print ALL OTHER MATTERS WENT OVER
- clip 1007, item 11: A Resolution authorizing the Mayor to execute a Wellness and Disease Management Program with Employee Care Management LL — nowhere (best stretch 0.29); the minutes print ALL OTHER MATTERS WENT OVER
- clip 1056, item 27: P ADDENDUM ITEM 27. A Resolution setting a public hearing September 5, 2017 to consider the adoption of an Ordinance cha — nowhere (best stretch 0.45); the minutes print ALL OTHER MATTERS WENT OVER
- clip 1156, item 32: A Resolution setting a public hearing March 26, 2019, to consider the adoption of a resolution assenting to the vacation — nowhere (best stretch 0.48); the minutes print ALL OTHER MATTERS WENT OVER
- clip 1270, item 96: A Resolution accepting and approving the bid renewal of Red River Specialties, LLC, Alabaster, Alabama, for pesticides,  — nowhere (best stretch 0.37); the minutes print ALL OTHER MATTERS WENT OVER

## A proposed vocabulary for `agenda_items.no_vote_reason`

Each value below is assigned by a rule over the agenda's or the minutes' own words, as the kinds above read them; the share is of the items diagnosed. The kinds a value covers are named so the rule can be checked against the per-row file. The values are proposed, not decided: M6 writes the CHECK from what the operator approves.

| value | rule | kinds covered | items | share |
|---|---|---|---:|---:|
| `withdrawn` | the agenda's title (or its description, in capitals) prints WITHDRAWN, or the minutes list the item under `The following matters were withdrawn:` | `agenda_withdrawn`, `minutes_withdrawn` | 376 | 5.4% |
| `deferred` | the agenda's title prints DEFERRED or CARRIED OVER as a mark, or the minutes list the item under `THE FOLLOWING MATTER(S) WERE DEFERRED:` or `... INTRODUCED, READ, AND DEFERRED:` | `agenda_deferred`, `agenda_carried_over`, `minutes_deferred` | 372 | 5.3% |
| `referred` | the minutes list the item under `THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:` (or `REFERRED:`) | `minutes_referred` | 263 | 3.8% |
| `held_over` | the minutes list the item under `THE FOLLOWING MATTER(S) WERE HELD OVER:` | `minutes_held_over` | 10 | 0.1% |
| `tabled` | the agenda's title prints TABLED and not AFTER | `agenda_tabled` | 15 | 0.2% |
| `no_action` | the agenda's title prints NO ACTION | `agenda_no_action` | 0 | 0.0% |
| `communication` | the item stands under COMMUNICATIONS FROM THE MAYOR or FROM THE CITY CLERK, or its text begins `Receiving` or prints NOTICE in capitals (a communication received, not a matter voted on) | `section_communications`, `notice_received` | 223 | 3.2% |
| `hearing` | the item's text begins `A public hearing` or `A public show cause hearing`: a hearing held, not a matter voted on | `hearing_held` | 26 | 0.4% |
| `presentation` | the item stands under PRESENTATIONS, a PROCLAMATION heading, REQUESTS FROM THE PUBLIC or SPEAKERS | `section_presentations`, `section_proclamations`, `section_public` | 68 | 1.0% |
| `nomination` | the item stands under NOMINATIONS TO BOARDS AND AGENCIES or the announcement of their expirations | `section_nominations` | 5 | 0.1% |
| `preliminary` | the item stands under ROLL CALL, INVOCATION, PLEDGE OF ALLEGIANCE, MINUTES NOT READY or the conduct of business, with no business heading after it | `section_preliminary` | 6 | 0.1% |
| covered | | | 1364 | 19.6% |

Two rules the operator may add, weaker than the ones above because they read a clerk's sentence within three lines of the item's printed words rather than a heading over them: `tabled` for an item the minutes say was laid on the table or tabled with no roll call (47 more items), and `deferred` for one the minutes say was deferred in a sentence under no heading (30 more); with them the covered share is 20.7%. `carried_over` and `no_action` are in the plan's list and in no row's words: the agenda prints neither mark on the copy, and the minutes print `no action` for 2 items.

## The items no rule covers

5600 items (80.4%) get no value from the rules above. By kind:

- `duplicate_row`, 255 (3.7%): a second row of a printed number whose first row carries the link: the merge of duplicate rows (`D278` (c)), not a vote that was not taken.
- `consent_in_stretch`, 182 (2.6%): the consent agenda's vote adopted it and the link is missing: the rulings plan's per-item reading of the consent vote (`only_in_proposal`), not a vote that was not taken.
- `in_consent_stretch_unmarked`, 2877 (41.3%): the clerk printed the item among the matters the consent vote adopted, though the agenda does not mark it consent (the council made it part of the consent agenda at the meeting): a vote was taken and the link is missing, and no method of the matcher makes it, since `consent_section` takes marked items only; a rule for the matcher (the index's place between the consent headings, or the words in the consent stretch) is a plan of its own, not a value of this column. The stored index lists 2555 of them between CONSIDERATION OF CONSENT AGENDA and APPROVAL OF CONSENT AGENDA, the clerk's own mark that the item was taken up as consent.
- `in_a_vote`, 1076 (15.5%): a vote's own stretch holds the item's words: a vote was taken and the link is missing (the queue's business), not a vote that was not taken.
- `no_text`, 258 (3.7%): the row holds no text beyond its marker, so no rule can read it; the agenda PDF's text must be loaded on the row first (plan `birmingham-item-text-2008-2023` reached the rows whose numbers its parser matched).
- `no_minutes_text`, 2 (0.0%): the minutes are not in the cache; nothing of the minutes can be read.
- `in_minutes_elsewhere`, 557 (8.0%): the clerk recorded the item with no roll call under no heading of disposition; the phrase on the best line is counted below, and a value would need a rule per phrase the operator accepts. 406 of them are in a meeting where `read_passages` found no consent agenda's vote at all, so the consent matters the clerk printed stand in no vote's stretch: a question for the passage reader (plan `birmingham-vote-passages`), not a reason no vote was taken; the other 151 are the clerk's records with no roll call, by phrase: tabled 47, deferred 30, adopted 23, (no phrase) 15, appointed 10, read 9, referred 6, held_over 4, presented 4, no_action 2, withdrawn 1.
- `words_nowhere`, 393 (5.6%): no stretch of the minutes holds the item's words; a value (`went_over`, from the clerk's blanket `ALL OTHER MATTERS WENT OVER`) would be an inference about this item from a line that does not name it, which `docs/PRINCIPLES.md` (source or silence) leaves to the operator. The minutes print `ALL OTHER MATTERS WENT OVER` for 387 of them; the index lists 250 between the consent headings.

## Running it again

The command is in the script's docstring; it reads the copy in one transaction declared read-only, needs the dry run's plan file and the cache, and writes the report and the per-row file where it is told. A later plan file (after an apply, or with more years) changes the population by the links it would write; the kinds and the rules do not move.
