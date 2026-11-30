# 0140 — A city's metadata lists the bodies its YouTube channel brings in

## Decision

Which bodies' recordings the YouTube pass brings in for a city is a list in that city's metadata, `youtube_meeting_types`, holding values of `meetings.meeting_type`. A recording of a body outside the list is reported `left_out` in the run's report and its count line and is not stored; a city without the key, or with an empty list, brings in every body. Mobile's list is `council` alone.

## Rationale

Mobile's channel carries committees, the Planning Commission and the Board of Adjustment beside the council. docket.pub has no Mobile rows for those bodies, so each of their recordings would become a meeting with no agenda, no minutes and no votes, and the operator chose to bring in the council's meeting and its pre-council session only (2026-11-30). Birmingham must not change: its channel is where most committee meetings are recorded at all.

A list in metadata, and not a condition on the city's slug in the code, because the pass already reads the city's metadata for its channel id, the choice is the operator's and may be widened one body at a time without a deploy, and the next city will need its own answer. The default is "every body" so that a city given only a channel id behaves as Birmingham does.

A recording left out is reported and never dropped in silence: the daily count line and the backfill's output then show what the choice costs (215 groups of Mobile's channel since 2021-11-01, counted from the listing saved on 2026-11-30), and a later change of mind starts from a number. A value under the key that is not a list is read as no list, so a mistyped key brings in everything, which is visible, and does not silently bring in nothing.

The same shape holds the city's two other YouTube settings, `youtube_create_at_once` (session kinds whose council recordings get a row with no three-day wait) and `youtube_channel_owner` (whose channel the page says it is; one value, `city`, is known, and anything else reads as the council's, because the word is printed inside sentences).

## Date

2026-11-30, plan `mobile-recordings-from-youtube` (M3 and M4). The operator chose the bodies; the plan's author chose the key.

## Status

accepted
