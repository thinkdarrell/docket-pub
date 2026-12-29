# 0168 — A Birmingham vote's role is its motion's where the declaration names no kind or only the document, and a vote with no document introduced before it belongs to the matter its motion names

## Decision

In the reader of a vote's own passage (`read_passages` in `src/docket/analysis/vote_passage.py`) the declared result is always the declaration's, and the role is the kind of the motion wherever the motion has one and the declaration either names no kind of motion (`the motion adopted`, `the motion to be reconsider adopted`, nothing read) or reads as the adoption or defeat of a document that the motion did not move (`the ordinance NOT adopted` after a motion to amend); the declaration's role stands for the consent agenda's vote, for the denial form of decision `0166`, and wherever it names its own motion's kind. A vote with no document introduced before it is never tied to the nearest earlier document: its unit is the matter its motion names (a title or a number), the unit of the earlier vote that holds that matter, its own when none does, and the current matter only when the motion names nothing; a procedural vote has no unit. A motion to override a veto is read `reconsider`.

## Rationale

Decision `0166` read the role and the result from the declaration and said the declaration was not enough for the role. The first sample of 120 readings showed where: 83 of the 90 rows of its year stratum were right where 86 were asked, and the operator ruled on 2026-12-28 that the reader be mended before any rematch, the two kinds that state something false first. Those two were a floor motion or a motion to go into executive session filed under the nearest earlier resolution, and a failed motion to amend read as the ordinance failing; in the operator's words, from `docs/research/2026-12-28-vote-linking-pilot/operator-rulings-2026-12-28.md`, "a parser that confuses a failed amendment with a failed ordinance should not feed the rematch step."

The alternative for the role was to widen the list of declaration forms. It loses to the motion because the clerk declares a failed amendment in the words of a failed ordinance: no reading of that declaration alone can be right, while the motion says `to amend`. The motion is not trusted over a declaration that names its own kind, because the declaration is the more regular sentence and the result is always its.

The alternative for the unit was the rule the reader had, the nearest earlier vote that opens a document, which is right for the second vote of a unanimous-consent pair and wrong for every floor motion: a referral of a budget ordinance took the unit of a congratulation. The matter named in the motion is what the minutes themselves give; a motion that names nothing (`said resolution`) still reaches its document through the current matter.

A veto override is `reconsider` because the vocabulary of `votes.vote_role` (migration 053) has no value for it and `procedural` would make it a vote on no document; a new value is a migration and was left to the step that stores roles. The operator was asked (the plan's Open question 2) and did not rule; the default stands.

With both mends 41 of the 741 readings of the pilot's tuning meetings changed, none of them a row the operator had ruled right, and the 17 rows ruled wrong read as the minutes say in every field they were ruled wrong for. On a second sample of 107 readings of meetings no one had read, ruled by the operator on 2026-12-28, 89 of the 90 rows of the year stratum were right against 86, and 14 of the 17 rare rows. That sample's 90 rows held, by the draw's chance, only adoptions, unanimous-consent motions and consent votes, so the rule's harder cases rest on the 17. Four kinds of miss are known and unmended (`D277`). Nothing in the daily path calls the reader; `docs/specs/votes.md`, "The reader of a vote's own passage", states what it returns.

## Date

2026-12-28, the author of plan `birmingham-vote-linking-pilot-rematch` (Claude), built by M1 and M2 of the plan and measured by M3 and M4; the ruling that the reader be mended and measured again, and the ruling on the second sample ("yes, continue with your rec", to the directing session's report and recommendation, in the plan's Decision Log), are the operator's, of the same day. Graduated to this record on 2026-12-29 (UTC) by M9 of the plan.

## Status

accepted
