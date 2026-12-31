# 0166 — A Birmingham vote's role and result are read from the presiding officer's declaration, and a denial resolution declared adopted passed

## Decision

For a vote of Birmingham's minutes, the part it played (`role`) and what it decided (`declared_result`) are read from the sentence the presiding officer speaks after the tally (`the Presiding Officer declared the resolution adopted`), not from the count. A resolution of denial that the presiding officer declares adopted is `adoption`, `passed`, whatever the roll call on the application; that what passed was a denial is for the page to make plain, not for the stored vote to guess. A role the reader leaves `unknown` where the minutes state the motion counts as a wrong reading. Where the declaration names the document and the motion was something else, the motion must decide the role: the reader of 2026-12-28 does not yet do this, and is not to feed a rematch until it does.

## Rationale

The declaration is the minutes' own statement of what the vote decided, and it follows every tally: the plan's author counted it after all 496 votes of 33 minutes texts, and the reader found one for 1,469 of the 1,470 stored votes it paired. Its wording is far more regular than the motions'. And it gives the result where the count misleads: of 1,464 declared results on the pilot's copy, 32 are not the result stored from the count (ties stored as passed, unanimous consent refused on a count that passes, an ordinance of permanent operation not adopted at 8 to 1, resolutions of denial stored as failed). On the pilot's sample of 120 readings the declared result was right in every row.

The denial case was put to the operator, who ruled on 2026-12-28: "Side with the reader (`adoption, passed`) at the data layer; handle clarity in the UI." The alternative, to store such a vote as failed because every member voted against the application, was the stored result; the operator's reason against it: "Training the parser to record these as `failed` forces it to contradict the parliamentary record and guess semantic intent, which introduces brittle edge cases." The page's part is row `D271`.

The declaration alone is not enough for the role, and the sample showed where. A motion to go into executive session declared `said resolution adopted` was read as the adoption of the resolution two votes before, and a motion to amend declared `the ordinance NOT adopted` as the ordinance failing; seven more declarations (`the motion adopted`, `the original motion to approve the ordinance adopted`, one the minutes cut off) left the role `unknown` though the motion says what was moved. The operator ruled that these count as wrong ("Yes — keep counting `unknown` as wrong when the minutes explicitly state the motion") and that the reader is mended before the rematch: "a parser that confuses a failed amendment with a failed ordinance should not feed the rematch step." So the rule is the declaration for the result, and the declaration checked against the motion for the role (`D269`).

`docs/specs/votes.md`, "The reader of a vote's own passage", states what the reader returns; nothing in the daily path calls it, and the stored `result` is still the count's (`D258`, `D270`).

## Date

2026-12-28, the author of plan `birmingham-vote-linking-pilot` (Claude), built by M4 of the plan; the rulings on the denial resolution, on `unknown` and on the mending are the operator's, of the same day (`docs/research/2026-12-28-vote-linking-pilot/operator-rulings-2026-12-28.md`).

## Status

accepted
