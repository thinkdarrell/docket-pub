# 0186 — The rematch writes the links of the `amount` method too, and `cited_number` was judged and stays off

## Decision

`METHODS_ON` in `src/docket/services/vote_passage_rematch.py` is `consent_section`, `amount`, `case_number` and `text`: a link the matcher proposes by a dollar amount is written like those of the three methods of decision `0175`, with `match_method` `passage_amount` and `match_confidence` 0.97. `cited_number` was judged on the same readings by the same rule and stays off, its links suggestions for a reader; `text+series` and `text+order` have too few rows to be judged and stay off. A method is switched on by what it shows on the sealed readings of class `held_out`, under a rule written down before the figures are seen, and by nothing it shows on the development readings.

## Rationale

Decision `0175` left `amount` off because 37 of its 40 links in the sample of 2026-12-29 were right where 38 are asked. Plan `birmingham-vote-rulings` then had the held meetings of nine years read blind and twice, and the directing session wrote the rule before the first run on them (the plan's Decision Log, 2027-01-02 04:13 UTC): a method that only suggests is switched on when its links and suggestions together have 20 or more right or wrong rows and are 95% right; when its suggestions alone are too, where they have 20 such rows; and when the whole, with it on, is 97% right. On 2027-01-02 at 04:13 UTC `amount` was right on 103 of 104 rows and the whole with it on 99.63%; its suggestions alone had 9 rows, 8 right, too few for the second condition to ask anything. `cited_number` was right on 22 of 24, 91.67%, and fails the first. The counts are in `docs/research/2027-01-01-vote-links-finish/held/score-held_out-1-2027-01-02.txt`.

What the figure does not show: 95 of the 104 rows are links an older tier had already made, which are the easier kind, and what switching on adds is the suggestions. On the development meetings, whose readings the rules may be adjusted on and which are no score, the suggestions are 87 of 90 right. The rate written beside each link, 0.97, is therefore that of the method's two blind readings together, 140 of 144, and not the 0.99 of the second alone.

The obvious alternative was to mend the method first. The three development suggestions the readings call wrong are of two kinds: a resolution from the floor for one festival beside an item for another event, both of $10,000.00 (two votes), and the assent to a street's vacation, which states the fee that the next item waives (one vote). No one plain condition on the evidence refuses the three at little cost. To ask that no other item's words be better held refuses one of the three and, read by eye, 12 right links among the 19 others it refuses on development votes no reader has read. To ask that at least a third of the item's own word pairs stand in the minutes refuses the three with 9 of the 118 right links read. So the method is the one that was judged, unchanged, and the class `reserve` judges it again at the plan's end.

## Date

2027-01-02, the directing session of plan `birmingham-vote-rulings` (Claude), by the rule it had written before the run, the operator having been told the figures; written here by the plan's rules session.

## Status

accepted
