# The five benchmark chains: the text read, the true grouping, and what the prototype did

Written by the Milestone 2 session of plan `birmingham-matter-linking-measured` on 2026-12-21 UTC. For each chain: the text of every item as stored in the export (`item:<id>` is the item's title and description; a title marked "cut" is an archived clip's, stored at about 255 characters with no description, and the agenda PDF's text under `data/lineage/agendas/` was read beside it), the grouping the session read from that text, and the outcome `venv/bin/python -m scripts.spikes.lineage.link benchmarks` printed for each of the three groupings (tier 1 alone; tiers 1 and 2; tiers 1 to 3).

One thing was done out of the order the plan gives. The plan says the true grouping is written before the prototype is run. The session ran the prototype first, with the groupings of the plan's Context and Orientation as the expectation, and read the texts afterwards. Two expectations changed on reading: chain 1's sibling has a third member, and chain 4's 2026-12-08 agenda holds a companion resolution that the session's first text search had wrongly put in the ordinance's group. No linking rule was changed because of a benchmark's outcome; the three rules changed before the draw (the second resolver of enacted numbers, the year rule, and the cut of the agenda's closing note) are in the plan's Decision Log with their reasons.

## 1. Parking fines and its sibling

Text read.

- `item:58893`, 2026-05-19, item 16: "An Ordinance to Amend Title 8, Chapter 3, Section 10, “ Summary Disposition of Minor Traffic and Other Minor Offenses by Fine Schedule” to revise the fines for the summary disposition of municipal parking offenses ... [First Reading]".
- `item:58990`, 2026-05-26, item 11: "An Ordinance to amend Title 8, Chapter 3, Section 10, “Summary Disposition of Minor Traffic and Other Minor Offenses by Fine Schedule” ... [First Reading]".
- `item:59026`, 2026-06-02, item 11: the same ordinance, "[Second Reading] ... (Did Not Receive Unanimous Consent, Held Over from 5/26/2026 to 6/2/2026)".
- `item:58894`, 2026-05-19, item 17: "An Ordinance to Amend Title 8, “Municipal Court” Chapter 3, “Fines and Costs”, Section 8, “Administrative Adjudication of Certain Minor Offenses in Lieu of Trial” ... to remove certain additional penalties for parking violations and add an administrative fee ... [First Reading]".
- `item:58989`, 2026-05-26, item 10: the same Section 8 ordinance. The plan did not name this item.
- `item:59025`, 2026-06-02, item 10: the same Section 8 ordinance, "[Second Reading] ... (Did Not Receive Unanimous Consent, Held Over from 5/26/2026 to 6/2/2026)".

True grouping: two matters. Section 10: 58893, 58990, 59026. Section 8: 58894, 58989, 59025. A Section 10 item in a group with a Section 8 item would be a merged sibling.

Outcome. Tier 1 alone: `missed`. The held-over note joined 58990 to 59026 and 58989 to 59025, each by `held_over_code_section`, and each note chose the right one of the two sibling ordinances on the from date; the items of 2026-05-19 are in no tier 1 matter, because nothing the city wrote on the 2026-05-26 agenda points back a week. Tiers 1 and 2: `joined as expected`, two groups of three, by `code_section_90d` (`CODE:8-3-10` and `CODE:8-3-8`). Tiers 1 to 3: the same. No sibling was merged in any grouping.

## 2. The Kelvyn Felder ordinance

Text read.

- `item:58824`, 2026-05-05, cut: "P ITEM 14. An Ordinance to amend the "Kelvyn Felder Ordinance" in Article C of Chapter 10 in Title 12 of the General Code of the City of Birmingham, which regulates and requires a safety plan for entertainment establishments and clubs. [First Reading] (S".
- `item:58874`, 2026-05-12, cut: "ITEM 31. A Resolution, pursuant to Section 3.15 of the Mayor/Council Act of 1955 (§45-37A-52.64, Code of Alabama) to recall from the Mayor Ordinance No. 26-50, which would have amended the "Kelvyn Felder Ordinance" in Article C of Chapter 10 in Title 12 o".
- `vote:12236`, minutes of 2026-05-05: "ORDINANCE NO. 26-50 An Ordinance to amend the “Kelvyn Felder Ordinance” in Article C of Chapter 10 in Title 12 of the General Code of the City of Birmingham".

True grouping: one matter, 58824 and 58874. The recall names the number the ordinance was adopted under.

Outcome. Tier 1 alone: `joined as expected`, by `enacted_number`, and only through the second resolver (the vote's stored `resolution_number`). Under the plan's own rule for reading a vote's number the pair is not joined at tier 1: the vote's `raw_text` opens inside the vote before, whose tally cuts the text ahead of "ORDINANCE NO. 26-50". The minutes that print the number were adopted 2026-07-20, 69 days after the recall was heard, so on 2026-05-12 this link could not have been made by this method. Tier 3 proposes the same pair independently: the recall's card says "Recalls the ordinance amended by the council last week." and both cards name the Kelvyn Felder Ordinance. The code-section pattern reads nothing from either item, because the text puts the chapter before the title ("Chapter 10 in Title 12").

## 3. Huffman Road rezoning, case ZAC2026-08007

Text read.

- `item:61883`, 2026-09-15: "A Resolution setting a public hearing October 13, 2026, to consider the adoption of an Ordinance “TO AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2026-08007) to change zone district boundaries from D-3 Single-Family Residential District to C-1 Neighborhood Commercial District in order to allow a new Boys & Girls Club of Central Alabama ... 1259 Huffman Road".
- `item:62781`, 2026-10-13: "An Ordinance “TO AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM” (Case No. ZAC2026-08007) ... and the hearing of all interested parties. [Second Reading]".
- `item:62832`, on meeting 2613 (`event-2713`, typed `committee`, dated 2026-10-26): the same text as 62781.

True grouping: one matter, 61883 and 62781; 62832 is a copy of 62781 and not a third appearance.

Outcome. `joined as expected` in all three groupings, by `case_id`. Item 62832 is flagged `duplicate_copy` of 62781; its meeting is typed `committee`, so it is left out of linking by its type before the copy rule matters. Item 61883 is the last item of its agenda and is stored with the agenda's closing note, a list of weed-lot cases of an earlier batch (70 case identifiers were read from the item before the note was cut, one of them its own).

## 4. Short-term rentals

Text read.

- `item:63224`, 2026-11-24, item 3: "An Ordinance to amend Title 12, “Licensing and Regulation”, of the General Code of the city of Birmingham to adopt a new Chapter 23, “Short-Term Rentals”, to provide for the regulation of Short-Term rentals in the City of Birmingham. [First Reading]".
- `item:66470`, 2026-12-01, item 1: the same ordinance, "[Second Reading] ... (Did Not Receive Unanimous Consent; Held over from 11/24/2026 to 12/01/2026)".
- `item:70120`, 2026-12-08, item 51: the same ordinance, marked "[First Reading]" again.
- `item:70121`, 2026-12-08, item 52: "A Resolution of intent and desire to hold a public hearing to consider an amendment to the City’s Zoning Ordinance to provide zoning regulations for Short-Term Rentals within the City within the first quarter of 2027, or no later than April 6, 2027."
- `item:70254`, 2026-12-15, item 4: "An Ordinance to amend Ordinance No. 97-183, Article 1, “Schedule of Business Licenses”, as amended, to amend NAICS 531 ... including Short Term Rentals as defined in Ordinance No. 26-153. [First Reading]".

True grouping: one matter of three, 63224, 66470 and 70120. Item 70121 is a different instrument, a resolution of intent about a later zoning amendment, taken up beside the ordinance; it is not the ordinance and it cites nothing by number. Item 70254 amends the licence schedule, a different instrument, and cites the short-term rental ordinance with "as defined in": under the operator's rule it is related, not the same matter.

Outcome. Tier 1 alone: `missed`. The held-over note joined 63224 to 66470; 70120, a week later and marked first reading again, carries no note and is in no tier 1 matter. Tiers 1 and 2: `joined as expected`, the three by `code_section_90d` (`CODE:12-23`). Tiers 1 to 3: the same. Items 70121 and 70254 are in no matter in any grouping. For 70254 the prototype read `O:26-153` with role `cites` and found no vote for it (the export holds no minutes votes after 2026-09-29), so no `related` row was made either: a miss of a related link, and no wrong link. Its mention of `O:97-183` has role `same_matter` and made no link, the number being from 1997. The cards of 70120 and 70121 each point at the other ("Paired with the item 52 resolution ...", "Companion resolution to the short-term rental ordinance, item 51."); neither sentence names a date, and both items are at the same meeting.

## 5. Weed lots

Text read.

- `item:63109`, council meeting of 2026-11-03: "A Resolution finding that the following one hundred thirty-six (136) properties have noxious or dangerous weeds growing thereon declaring said properties to be a public nuisance ...". (The plan's Context gives 2026-12-08 as this item's date; that is the date of the hearing it sets. The stored meeting date is 2026-11-03.)
- `item:63166`, council meeting of 2026-11-10: "A Resolution finding that the following one hundred thirty-six (136) properties have noxious or dangerous weeds growing thereon ... public hearing December 15, 2026".

True grouping: two different batches; no link between them.

Outcome. `joined as expected` in all three groupings, which for this chain means kept apart: the two items share no case and are in different matters. Each is in a matter of its own batch. 63109 is joined to 70073, the abatement resolution of 2026-12-08 that lists 135 of its cases. 63166 is in a matter of four with 66528 (the declaration of 291 properties of 2026-12-01, with which it shares one case, EEN2026-05805), and through 66528 with 61608 and 62782 (the September batch and its abatement, which share one other case, EEN2026-04536, with 66528). That matter joins three different batches through two properties that were declared twice; it is graded in `tier1.jsonl` as `partial` pairs with the note `overlap`.
