# 0139 — A pre-council session is the council's work session, read by a narrow rule and kept apart by the matcher

## Decision

A title that names a pre-council session classifies as `meeting_type` `council`, `session_kind` `work_session`, in the shared title classifier (`_session_kind` in `src/docket/adapters/_helpers.py`), and only when the title holds a pre-council phrase and, with every such phrase taken out, no longer holds the words "council meeting". No value is added to either vocabulary. In the YouTube pass a pre-council recording belongs to a work-session row and to no other: it attaches to the day's one work-session row that holds no recording, becomes a `yt-` row of its own when there is none, and is reported `ambiguous` and stored nowhere when there are several; a regular council recording is never offered a work-session row; and a work-session row is neither absorbed nor absorbs.

## Rationale

Mobile's channel carries, for each council Tuesday, a recording of the meeting and a recording of the pre-council session held before it, and titles them almost alike ("City of Mobile City Council Meeting", "Mobile City Pre-Council Meeting"). Read as they were, both were the council's regular meeting, so both would have attached to the one council row and the pre-council session would have been listed as a second recording of the meeting. The operator chose that each pre-council session be a meeting of its own.

The reading lives in the shared classifier and not in the YouTube module because the type ladder classifies every row from its stored title after each pass (`resolve_and_store`), so a rule held only by the matcher would be undone at the row's next resolve.

The rule is narrow because the loose one ("the title mentions pre-council") is wrong for Birmingham, whose archive holds regular council meetings titled like "Regular City Council Meeting (5:30 p.m. Pre-Council) - Loveman Village, 300 1st Avenue S.W."; a loose rule would relabel them work sessions and drop them from every count of council meetings. Under the narrow rule none of the titles in the development database and none of the 1,050 readable titles of Birmingham's channel changed, and 334 of Mobile's became work sessions. The phrase is replaced by a bar and not a space, so that "City Council Pre-Council Meeting" does not read "council meeting" across the gap. The cost is one known misreading: "City Council Meeting Pre-Council Meeting" stays regular, and that row is set by hand (`docs/DEBT.md`).

`work_session` is used, and no new kind added, because the kind already has a label ("Council work session") and the city page's opener already leaves work sessions out of "the council met"; a new value would need a migration of two CHECK constraints and an answer from every reader of the column for no difference a reader of the site would see.

The matcher keeps the two apart in both directions because either mixing is a wrong page. Before this, with a council row and a pre-council `yt-` row on one day, a council recording chose between them by length and could join the pre-council row; and a pre-council `yt-` row could be absorbed into a council row that arrived later. With several work-session rows the recording is stored nowhere, because a third row on the date is worse than a line in the report, and it is offered again on each later run. Whether such a row is created at once or after the three-day wait is a per-city list, `youtube_create_at_once`: Mobile's portal lists no pre-council session, so waiting for the city's own row buys nothing there; Birmingham's Granicus source can list a work session, and since work-session rows never absorb, a `yt-` row made at once there could stand beside the city's own row for good.

## Date

2026-11-30, plan `mobile-recordings-from-youtube` (M2 and M3). The operator chose the separate row and the lifted wait; the plan's author chose the rule and where it lives.

## Status

accepted
