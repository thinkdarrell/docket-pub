# 0167 — The shared-facts and title-similarity tiers of the vote matcher are off for a meeting held before 2024

## Decision

For a meeting held before 2024-01-01 the one-to-one vote matcher asks the resolution-number tier (and the item-number tier where decision `0161` leaves it asked) and nothing after it: neither the shared-facts tier (`structured_fact`) nor the title-similarity tier (`text_similarity`). The cut is the one constant `TEXT_TIERS_FROM` in `src/docket/analysis/vote_matcher.py`, read only by `first_tier_match`, and it stays until the step of the vote-linking effort that rematches every vote replaces the two tiers or turns them back on. A meeting of 2024-01-01 or later, and a meeting with no stored date, is matched as before.

## Rationale

Decision `0161` stopped the matcher linking a vote to an agenda heading, and the operator's hide takes down the links to headings that exist. The day after the hide the daily matching takes up every vote the hide freed, and by the listing run read-only on production on 2026-12-28 the two text tiers would have filed 335 of them again under some other row (265 by title similarity, 70 by shared facts; the number tier, 1). For the meetings before 2024 the stored titles are cut short and the rows hold no full text, which is what those two tiers read, and the diagnosis's sample of 100 links over all methods read 28 right and 49 wrong (`docs/research/2026-12-27-unlinked-votes-diagnosis/README.md`). The two tiers were not measured apart over rows that are not headings; the operator was told so and decided on 2026-12-28 to turn them off for those meetings.

The obvious alternative is to leave the tiers running, as the plan was first written: the listing counts what they would file and a later step rematches every vote. It lost because the links would stand on the public pages until that step, made by rules already found weak, and because nothing is lost by not making them: the rematch takes up every vote, linked or not. A vote left with no link is counted as `waiting`, which is true; a vote filed under the wrong item is shown to a reader as a fact.

The cut is a date and not "the meeting's items hold no full text". The effort's step 2 restores the text of the older meetings, and a test of the text would turn the two tiers back on by itself the day it ran; whether they come back is for the rematch to decide with a measurement, not a side effect. The resolution-number tier stays on for every year: by the title pattern counted on production on 2026-12-28, none of its 175 links pointed at a heading. A meeting with no date is not known to be before 2024, and the operator's word was for the meetings before 2024, so it is asked every tier. The item-number tier is as `0161` left it, off for a Granicus clip of any year.

The cut is on what the matcher files. The re-read of stored minutes votes (`0160`) asks the same owner of the tier order which item a corrected vote names, to decide whether a link the vote already holds is kept; that question is asked without the date, of every tier, so the cut takes down no link that stands. Only what a listing foretells of the daily matching is asked with the date.

`docs/specs/votes.md`, "Headings, hidden links and votes with no item", states the behaviour; `D275` in `docs/DEBT.md` holds the trigger for lifting it.

## Date

2026-12-28, the operator, asked "Do you want me to add this change to pull request #236?" after the directing session's recommendation and answering "add it yes"; built by M9 of plan `birmingham-vote-links-stop-the-damage`, whose session (Claude) chose the treatment of a meeting with no date and of the re-read's link rule.

## Status

accepted
