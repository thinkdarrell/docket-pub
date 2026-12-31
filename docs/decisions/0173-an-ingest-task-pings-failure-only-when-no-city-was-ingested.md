# 0173 — An ingest task pings failure only when no city was ingested

## Decision

`ingest_all` and `ingest_afternoon` ping failure when no city was ingested, and success, with one WARNING line naming the cities missed, when at least one was. A city was ingested when `ingest_municipality` returned without raising and the result found at least one meeting or reported no error. A skipped name counts as not ingested, and so does having no active municipality (`ingest_all`). An empty `AFTERNOON_INGEST_SLUGS` turns the afternoon task off and pings success.

## Rationale

Both tasks pinged success when they had read nothing, so the check that decision `0115` creates to page on a missed afternoon ingest stayed green on a total failure. Raising alone would not have been enough: `ingest_municipality` returns, and does not raise, for a city whose site cannot be read. Each task has one Healthchecks check for all its cities, and a check has two states. If one failed city failed the task, a city whose site is broken for a week would hold the check red for a week and hide a total failure behind it. The cost of this choice: one city, Birmingham included, can fail for days under a green check, visible only in the log (a row of `docs/DEBT.md`, whose payment is a check per city).

## Date

2026-12-29, plan `four-debts-before-the-big-jobs` (its Decision Log), Claude.

## Status

accepted
