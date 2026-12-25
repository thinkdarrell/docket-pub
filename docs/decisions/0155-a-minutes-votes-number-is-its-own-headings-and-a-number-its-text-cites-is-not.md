# 0155 — A minutes vote's number is its own heading's, and a number its text cites is not

## Decision

The `resolution_number` of a vote read from Birmingham's minutes is the number on the last heading line (`RESOLUTION NO. <n>` or `ORDINANCE NO. <n>` alone on its line) between the tally before the vote and the vote's own tally. A number cited in running text is never the vote's number, and a vote with no heading in its own passage holds NULL. The matcher's number tier may still link a vote to an agenda item through a number the vote's own passage cites, and only when exactly one item of the meeting holds that number.

## Rationale

The parser took the last `RESOLUTION` or `ORDINANCE` number in the 1,500 characters before the tally. A resolution that amends another names it after its own heading, so vote 1378, whose minutes print `RESOLUTION NO. 1970-25` and then "that Resolution No. 970-25, adopted by the Council on June 17, 2025", was stored as `970-25`; and the window often opens inside the motion before, so a vote with no heading of its own took its neighbour's number. On the 384 numbered minutes votes of 2025 and 2026 the plan's author read, the own-number rule keeps 287, corrects 26 and sets 70 to NULL, 47 of which held the previous vote's number and 23 a number their text only cites.

The alternative is to keep a cited number where there is no heading, on the ground that some number is better than none. It is not: the number is what a later test of linking one matter across meetings joins on, and that test was refused a go on 2026-12-20 partly because two of its wrong links rested on a vote whose stored number was the one it cites. A wrong number joins two different instruments; NULL joins nothing (`docs/PRINCIPLES.md`, "Source or silence").

The heading forms are the ones the clerk is seen to write in the 722 stored minutes votes (a number ending in a letter such as `2091-G` or `78-25A`, `NO.` twice, a bracketed note or `Adopted as amended` after the number); forms a review guessed at and nobody saw are not read, and a number that ends in a hyphen or is a blank of underscores is no number.

The matcher's tier keeps cited numbers, in a narrower form, because an agenda item never prints the number the clerk gives a resolution after the meeting; it prints the number of the resolution it amends. All 27 active links this tier had made in 2025 and 2026 were made through a number that is not the vote's own, and 22 of them are found again through a number cited in the vote's own passage. The tier requires that exactly one item hold the number because item descriptions are now whole (decision `0153`) and a whole description cites more numbers than a cut title did. Stored links are not rematched; the correction's dry run lists the links the tier would not make again for the operator to read.

A stored vote corrected from its `raw_text` holds NULL where the heading lies before the stored window. Recovering those from the minutes PDFs was left out; the correction counts them apart (`D242` in `docs/DEBT.md`). `docs/specs/votes.md` states the behaviour.

## Date

2026-12-21, the author of plan `birmingham-items-match-city-documents` (Claude); the heading forms and the one-item rule were added the same day by the operator's session after a team review; built by the plan's M2 on 2026-12-22.

## Status

accepted; `0159` has the correction leave alone a stored vote whose text holds one tally and no heading, where the last paragraph of this Rationale has it hold NULL, and recovers such a vote's number from the city's minutes; the rest stands
