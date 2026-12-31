# 0172 — A batch's cost is in the day's spend from the moment it is ingested

## Decision

The day's spend that the budget gates read (`_today_spend` in `src/docket/ai/worker.py`) is the `cost_usd` of the day's `ai_runs` plus that of every `ai_batches` row whose `ingested_at` falls in the day. A batch writes no `ai_runs` row.

## Rationale

`ingest_batch` writes `cost_usd` and `ingested_at` in one statement, so `ingested_at` is the moment the cost becomes known; before it the cost is NULL. Every gate already reads the one function, so one change reaches every gate. The alternative, an `ai_runs` row written by `ingest_batch`, would put one cost in two tables and need a rule for which is read; a session that adds such a row without changing `_today_spend` counts the batch twice. The cost of this choice: a batch counts on the day it is ingested, which can be the day after Anthropic ran it, and it counts after it is spent. On a day a costly batch is ingested the daily model tasks skip until the next day, which is the budget working.

## Date

2026-12-29, plan `four-debts-before-the-big-jobs` (its Decision Log), Claude.

## Status

accepted
