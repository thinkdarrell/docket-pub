# 0174 — A listing that read none of its pages raises, and one that read some returns what it read

## Decision

An adapter's `list_meetings` never returns an empty list for a source it could not read. `GenericCMSAdapter.list_meetings` (Homewood, eleven archive pages) raises `requests.RequestException` when no archive page could be read; when some pages were read and some were not, it returns what it read and warns once for each page that failed. A page that answers and holds no PDF link is a page that was read, and an adapter configured with no archive page returns no meeting.

## Rationale

Decision `0173` counts a city as ingested when its result holds a meeting or no error, and `ingest_municipality` turns a listing that raises into a result with an error. Homewood's listing caught every failed fetch, logged it, and returned an empty list, so a city whose site was unreachable counted as a clean visit and `ingest_all` pinged success with every city's site down; the other listings (`granicus.py`, `civicclerk.py`) let a failed request rise. The closing review of plan `four-debts-before-the-big-jobs` found it after the plan had recorded the debt as paid.

The obvious alternative, raising when any page failed, would drop the ten bodies whose pages were read because the eleventh was down. That is the case `0173` settled for one city of several, applied to one page of several: a partial failure must not look like a total one, and its cost is the same, a page that can go unread for days under a green check, visible only as a `Failed to fetch` warning (the partial-failure row of `docs/DEBT.md`). Telling a blocked or redesigned page that answers 200 from a page with nothing posted was left out: it needs a rule about what a page should hold, and the same line is drawn for every adapter by `0173` (a clean visit that found no meeting counts as ingested).

## Date

2026-12-29, plan `four-debts-before-the-big-jobs` (its Decision Log, the revision's two entries on M5's design and the M5 session's entry on an empty configuration); graduated by the plan's retro, Claude.

## Status

accepted
