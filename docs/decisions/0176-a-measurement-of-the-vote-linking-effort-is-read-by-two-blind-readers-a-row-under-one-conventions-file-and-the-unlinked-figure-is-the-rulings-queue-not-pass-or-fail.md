# 0176 — A measurement of the vote-linking effort is read by two blind readers a row under one conventions file, and the unlinked figure is the rulings queue, not pass or fail

## Decision

A sample that the operator's bar is held by is read so. The rules under test are fixed at a named commit before the draw. Each row is read by two independent readers who see nothing of what the program proposed and nothing of each other's work, and a third reads the rows on which the two differ. One conventions file, committed with its hash before any row of the sample is drawn or read, says how a row is answered. The readings are committed before the keyed file is opened or any comparison is run. A method needs 20 read rows to show 95%. A figure on rows a rule was built or adjusted on is reported as adjusted on and never as a score. Votes left unlinked are reported as the size and make-up of the hand-rulings queue, not as pass or fail; a vote wrongly proposed `no_item` is an error and is counted apart. The verdicts are proposals until the operator rules, and a row that cannot be settled is not right.

## Rationale

The pilot's one measurement (decision `0170`) rested on one blind reader a row: 153 of its final sample's 181 rows were read the same by one reading session and the program, and four of those were read again (`D276` as the pilot wrote it). It also used two conventions for a meeting with no stored item, so its unlinked figure on the final sample was not like for like with the tuning samples'. And its report set the 27 of 59 sampled unlinked votes that had acted on an agenda item beside the two figures of the bar. The operator answered "with your rec" on 2026-12-28 to the recommendation to go on "with the unlinked figure treated as the size of the hand-rulings queue, not as pass or fail": an unlinked vote states nothing false and waits for a ruling, and a wrong link is a false record, so the bar counts proposed links.

Plan `birmingham-vote-linking-fixes` read its two samples this way (`sample-links` and `merge-readings` of `scripts/vote_pilot.py`, `docs/specs/votes.md`; the conventions and the readers' aids under `docs/research/2026-12-29-vote-linking-fixes/`). The alternative, one reader a row, is half the reading; it lost because an agreed row then rests on one reading and the program under test.

What the two samples showed of the rule itself, so that the next measurement does not take it for more than it is. At the rehearsal the two readers differed on 2 of 155 rows and the third reader split them. On the final sample they agreed on all 357 rows, so no third reading tested any row: agreement of two readings by sessions of one kind under one conventions file does not show a slip both make alike. The readers took about 9 seconds a row reading; a log of each reader's calls made the reading countable per reader, not per row, and readers told to report counts alone, with no answer, did so, where the rehearsal's reports had carried answers the measuring session saw before the commit. The conventions file did not stay unchanged between the two samples to the letter: four rules for an answer were added after the rehearsal and before the final sample was drawn, two by the operator's ruling and two that were the directing session's calls, each recorded with the file's new hash; the rule as written above (committed before any row of the sample it serves is drawn) is what was kept. Three methods had fewer than 20 links in all the held meetings, so the 20-row line left them unmeasured, and a year whose items could not be given their text was left out whole.

## Date

2026-12-29 (UTC), by M10 of plan `birmingham-vote-linking-fixes`, from that plan's Decision Log (the author's entries on two readers a row and on figures adjusted on; the operator's entries at gates 2 and 3) and the operator's standing rule of 2026-12-28.

## Status

accepted
