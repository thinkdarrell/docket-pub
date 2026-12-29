# 0169 — A motion that only governs how the meeting is run takes no agenda item, a deferral or an amendment takes its document's item, and a vote of unknown role is proposed no link

## Decision

A Birmingham vote on a motion that only governs how the meeting is run (to suspend the rules, to cut off debate, to recess, to go into executive session, to approve the minutes or the order of the agenda) takes no agenda item, even when it is made during the debate of a document. A vote that defers, refers, amends or reconsiders a document takes that document's item. A program that proposes links gives a vote whose role its reader leaves `unknown` no link, whatever document the reader ties it to, and leaves it for a hand ruling.

## Rationale

The first two sentences rest on the operator's line, given on 2026-12-28 in a ruling on six votes of the step 1 no-item file (motions to suspend the rules to let someone speak, and one to cut off debate, each made during debate on an ordinance): "Deferrals and amendments directly change the ordinance—either its text or its timeline. They belong on the item's page. Speaking time and cutting off debate ... only govern how the meeting is run", and "floor-management motions shouldn't live alongside an ordinance's actual legislative history." The list in brackets joins that line to what decision `0163` already calls `procedural` (a motion on the minutes, an adjournment, a recess, an executive session, the rules); that a motion on the minutes or the order of the agenda falls under it is how the sessions of the pilot read the line, not a separate ruling. The alternative, to file every vote made during a document's debate under that document, is what a reader of positions in the minutes would do, and it would put a vote on speaking time in an ordinance's history.

It binds three things. In the pilot's matcher (`propose_links`, `docs/specs/votes.md`) a vote of role `procedural` is `no_item` and a vote of role amend, defer or reconsider takes its unit's item. In any hand reading of a sample, such votes are judged the same way. And in the rulings of step 1 and step 5 of the vote-linking effort (`votes.no_item_reason`, decision `0163`) a floor-management vote is `procedural`.

The third sentence is a safeguard the operator agreed to on the same day. The second sample of the passage reader showed two floor-management motions in words the reader does not know as procedural (`to cut off debate`, `to challenge the ruling of the chair`): it left their role `unknown` and kept them in the unit of the resolution under debate, so a matcher that trusted the unit would have given them the resolution's item, the thing the ruling forbids. The directing session recommended that the reader go forward unchanged with this safeguard in the matcher, and the operator answered "yes, continue with your rec". The alternative was to mend the reader for those words; it lost because the reader had just been measured and the class it could be measured on again was spent. An unlinked vote states nothing false and waits for a ruling; a wrong link is a false record. On the pilot's three years the safeguard left 2 votes unlinked, both in meetings whose proposals no session read. The reader's miss itself is row `D277`.

## Date

2026-12-28, the operator, in the words the Decision Log of plan `birmingham-vote-linking-pilot-rematch` records; written into the matcher by M5 of that plan, and graduated to this record on 2026-12-29 (UTC) by its M9.

## Status

accepted
