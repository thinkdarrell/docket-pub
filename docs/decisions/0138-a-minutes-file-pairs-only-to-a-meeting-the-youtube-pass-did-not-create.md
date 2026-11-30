# 0138 — A minutes file pairs only to a meeting the YouTube pass did not create

## Decision

When the minutes reader dates a file and counts the city's meetings on that date, it counts only rows whose `external_id` is NULL or does not begin `yt-` (`_pair` in `src/docket/services/minutes_votes.py`). A row the YouTube pass created is never counted and never paired to: with exactly one other meeting on the date the file pairs to that meeting, and a date whose only row is a `yt-` row is `no_meeting`.

## Rationale

The pairing rule is "exactly one meeting on the file's date, or `no_meeting`" (decision `0123`), and it was written when every Mobile row came from the city's CivicClerk portal. Mobile's YouTube channel puts a second row on most council Tuesdays, the pre-council session, which the portal does not list and which the YouTube pass therefore stores as a `yt-` row (decision `0139`). Counted, that row would have made every such date hold two meetings, so every minutes file read afterwards would be `no_meeting` and Mobile's votes would stop arriving. A file is read once, so it would have stayed `no_meeting` for good, and a raised `READER_VERSION` would have unpaired every file already paired on such a date and deleted its votes and its minutes link. That is why the rule landed before the channel was turned on.

A `yt-` row is a recording with no documents; minutes are the city's record of the meeting its own system lists. The alternative that looks obvious, leaving out work-session rows, is wrong in the other direction: it would also leave out a work session the city itself lists and publishes minutes for, and it would still count a `yt-` row made for a regular council recording on a date the portal has no meeting for. The test is of who made the row, not of what kind of sitting it is.

The `IS NULL` arm is not decoration. `meetings.external_id` is nullable (migration 001) and `NULL NOT LIKE 'yt-%'` is not true, so the bare condition would stop counting a row without an id. Two rows of the city's own on one date are still `no_meeting`, as before.

## Date

2026-11-30, plan `mobile-recordings-from-youtube` (M1), decided by the plan's author and reviewed by the operator before any milestone ran.

## Status

accepted
