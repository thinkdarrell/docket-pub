# 0149 — The batch path chooses the Stage 2 voice by the meeting's date, judged as of the day the batch was submitted

## Decision

A batch request carries the upcoming or completed Stage 2 prompt by `select_item_voice(item)`, as the daily worker's call does. At ingest the item carries `voice_as_of`, the Chicago date of `ai_batches.submitted_at`, and `select_item_voice` uses it in place of today, so the retry's prompt and the stored `ai_rewrite_voice` and `ai_rewrite_version` are those of the prompt the batch request carried, whatever day the batch is ingested.

## Rationale

Before this the batch path sent the completed-voice prompt for every item and stored voice `completed`, whatever the meeting's date, so an upcoming meeting's items were written in the past tense ("Council awards") before any vote.

Choosing the voice by today's date at ingest was the obvious fix and is wrong: a batch is ingested up to a day after it is submitted. If the meeting happens in between, ingest would label forward-voice text `completed`, and `recast_post_meeting_ai`, which re-queues only rows whose stored voice is `upcoming`, would never rewrite it. The stored voice has to say what was sent.

`voice_as_of` counts only when it is a `date` that is not a `datetime`; anything else falls back to today. A `datetime` compared with the meeting's date raises `TypeError`, which on the batch path would leave the ingest loop and stop the batch.

## Date

2026-12-18, the author of plan `item-summaries-say-only-the-text` (Claude, `cycle-plan`). Built by the plan's M4 on 2026-12-19.

## Status

accepted
