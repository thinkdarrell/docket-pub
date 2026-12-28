# 0163 — A vote can be ruled to have no agenda item, and every vote is in one of four counted states

## Decision

A vote that a written ruling says is on no agenda item is marked in `votes.no_item_reason` (`procedural`, a motion on the meeting itself; `off_agenda`, a matter never on the agenda), only by a guarded operator command, only while it has no active link and no minutes reader, and the matcher passes over a marked vote. Every vote of a city is in exactly one of four states, by the first that fits: linked (an active link), no item (marked), source missing (its meeting holds no agenda row), waiting. The count is a command over the service layer (`scripts/hide_heading_links.py check`), read-only at one snapshot, which fails on an active link to a heading, on a vote both linked and marked, and on an active link that carries a reason.

## Rationale

A motion to approve the minutes, to adjourn or to go into executive session is a real vote with no item, and until now the only thing to do with one was to leave it unlinked, where the daily matching took it up every day and filed it under whatever row the title rule preferred; 669 Birmingham votes were linked to a `ROLL CALL`, minutes or adjournment heading on 2026-12-28. Without a state for such a vote, hiding its link to the heading would only send it round again, and no count of "votes still to link" could ever reach zero. With it, the goal of the effort can be stated: every vote linked or ruled to have no item.

The mark is written by a ruling and not by a rule. The heading alone is a weak sign (most votes linked to `ROLL CALL` are on real business), so the listing only proposes a vote, on two signs, and a person rules; a mark is never written over, and a vote is never both linked and marked, because a link is a claim that there is an item. The alternative, a classifier that marks votes procedural by their text, would be a new matching rule inside a plan whose purpose was to stop bad ones, and a wrong mark hides a vote from the matcher for good.

The check is a command and not a `.sql` file beside the baseline of 2026-12-26, because the heading rule is Python and a copy of it in SQL would be a second owner that drifts, and because a command can be pinned by tests on seeded rows. Its `linked` figure counts what that baseline counts, so the two can be compared. It exits with a status of its own on a fault and reads in one read-only snapshot, because it is run after every later batch of the effort, by sessions that may only read, on a database the worker is writing to.

`votes.vote_role` came in the same migration because a migration costs a deploy; nothing writes or reads it until the step that reads each vote's own passage.

`docs/specs/votes.md`, "Headings, hidden links and votes with no item", states the behaviour.

## Date

2026-12-28, the author of plan `birmingham-vote-links-stop-the-damage` (Claude), on the outline the operator agreed on 2026-12-27; the check's read-only snapshot, its exit status and the one word `--yes` for both write commands were decided the same day by the session directing the plan's milestones; built by M1, M3 and M7 of the plan.

## Status

accepted
