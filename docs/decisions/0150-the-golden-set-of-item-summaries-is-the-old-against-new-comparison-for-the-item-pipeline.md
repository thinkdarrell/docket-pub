# 0150 — The golden set of item summaries is the old-against-new comparison for the item pipeline, with its items captured from production and controls beside its cases

## Decision

A change to the item prompts or to the checks on their text is compared, before it ships, by `scripts/golden_summaries.py compare --limit N` over `tests/fixtures/golden_summaries/cases.json`: this is the comparison decision `0028` asks for, for item summaries. The file's cases hold no invented item text; the operator's `capture` fills each case's item and the controls from the production database, read-only, and the "old" column is the summary stored at capture. The comparison does not read or write the response cache. Its counts are aids beside a report that is written to be read.

## Rationale

`0028` requires old against new on real rows; until this there was no fixed set for item summaries, and the faults of 2026-12-18 were found by a one-off grading of ten meetings.

The item texts are in no file of the repository and no factory session can read production. Writing captions by hand to fit the documented faults would be the fault the set exists to measure, so the cases are checked in empty (dates, fragments to find, phrases to forbid or require, and the faulty line as the comparison document quotes it) and a test holds every quoted line to failing its own case's check. Capture must run before anything is reprocessed, because reprocessing replaces the old lines.

Every case is a known fault, so the cases alone would score a prompt that marks real items procedural, or strips every figure, as an improvement. Fifteen controls, items whose stored lines fail no computed check, show that; and an item with no new headline is counted under exactly one of `text_fallback`, `marked_procedural` and `model_error`, where one count would hide which.

The cache is bypassed because it is keyed by prompt version: a prompt edit without a version rise would be answered from the old prompt's cache and the comparison would show nothing.

The counts match phrases anywhere and so can trip on a sound line; they are not a gate, and no threshold on them is checked in. The per-item report is the evidence. Counting and summing stay the model's, so the set's four count cases may still fail; the set counts them so that it shows.

## Date

2026-12-18, the author of plan `item-summaries-say-only-the-text` (Claude, `cycle-plan`); the controls, the twenty-fifth case and the three-way split were added the same day by the revision after a team review, in the operator's session. Built by the plan's M5 on 2026-12-19.

## Status

accepted
