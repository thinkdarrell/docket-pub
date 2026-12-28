# 0162 — A hidden vote link is never rewritten, brought back or counted by the matcher, and says why it was hidden

## Decision

When the matcher's choice for a vote is a pair whose `vote_agenda_items` row exists and is hidden (`is_active` false), it writes nothing, does not count the vote as matched, and does not fall through to a lower tier or another item; no statement of the matcher writes to a hidden row. Every writer that hides a link records why in `vote_agenda_items.deactivated_reason` (`heading`, `consent_pulled`, `near_cue_rematch`, `number_ruling`, `reread`), every writer that brings a link back clears it, and a link hidden as `heading` is brought back by no code path. No constraint ties the reason to `is_active`, and no old row was given a reason.

## Rationale

The matcher never set `is_active` true, so a hidden link was never brought back by it. But its upsert overwrote the hidden row's method, confidence and excerpt and reported the vote as matched, two statements of the re-parse rewrote hidden rows as well, and two other writers (the consent reactivation, the video re-match) did set `is_active` true with no way to tell a link an operator had hidden on purpose from one hidden by an earlier pass. Hiding some 3,500 links to headings on those terms would have left a record that contradicted itself, and the consent reactivation run afterwards would have brought the consent ones back.

Falling through to the next tier for a hidden pair was the alternative, and it is the damage the plan stops: the vote would be filed under whatever item a weaker rule prefers. Nothing written, nothing counted is what the operator agreed.

A reason column, and not a second table or a log, because the reason is a fact about the row that the writers that bring links back must read in the statement that does it. A CHECK on a TEXT column is the repository's form for a small fixed vocabulary (`meetings.hidden_reason`, migration 044), which is also the precedent for not backfilling: the 827 links hidden before the column existed keep NULL, because their reason was not recorded and a value written from the kind of link would be a plausible default presented as a fact.

A cross-column constraint (a reason only on a hidden row) was weighed and left out: the undo by hand that the runbooks give is one statement setting `is_active` true, and under such a constraint it would fail in the middle of an undo on any link hidden since. The check command counts an active link that still carries a reason as a fault instead, and the runbooks' undo statements clear the reason.

`docs/specs/votes.md`, "Headings, hidden links and votes with no item", states the behaviour.

## Date

2026-12-28, the author of plan `birmingham-vote-links-stop-the-damage` (Claude), on the outline the operator agreed on 2026-12-27; the guard on the re-parse's two statements was added the same day by the session directing the plan's milestones after M3 found them; built by M1, M3 and M4 of the plan.

## Status

accepted
