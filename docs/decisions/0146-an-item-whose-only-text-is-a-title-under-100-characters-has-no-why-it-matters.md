# 0146 — An item whose only text is a title under 100 characters has no "why it matters", and code removes it

## Decision

An agenda item is title-only when its description and raw text are both empty after stripping white space and its title, stripped, is under 100 characters (`is_title_only` and `TITLE_ONLY_MAX_CHARS` in `src/docket/ai/rewrite_guard.py`). For such an item code sets `why_it_matters` to NULL whatever the model returned, on every path. A longer title with no description is the city's whole caption and is treated as the item's text. `ItemRewrite` allows any substantive item to have no `why_it_matters`.

## Rationale

A line about consequences written from a short label is written from nothing, which is what the comparison of 2026-12-18 (`docs/research/2026-12-18-summary-comparison/`) found on the site. The rule is decided in code and not left to the prompt because a test can then state it and the result is certain; the prompt says the same so that the headline is a plain restatement.

The obvious rule, "no description means title-only", was the plan's first and was wrong. Production, read on 2026-12-18, showed that one Birmingham meeting stores captions of 200 to 399 characters in `title` alone while every other meeting stores the same kind of caption in both columns; a 300-character caption is not nothing, and the rule would have taken the line from a whole meeting for how its adapter happened to file the text. 100 sits in the empty stretch of the measured lengths (one title of 60 to 99 characters and none from 100 to 199 among the items with no description).

The rule does not reach a short caption that has a description (the 71-character expense-account resolutions, whose description is the caption again with its submitter). Measuring the text after removing the submitter note was tried against production and the pattern did not remove the notes as stored, so it was left out; for those items the prompt's rule (null when the text gives no consequence) is the only control, and the golden case `sparse-expense-accounts` measures it.

The old rule that every substantive item must have a "why it matters" was a standing instruction to invent one, which is why the schema now accepts NULL for any substantive item and not only a title-only one.

## Date

2026-12-18, the author of plan `item-summaries-say-only-the-text` (Claude, `cycle-plan`); the length test was added the same day, before any milestone ran, by the revision after a team review, in the operator's session. Built by the plan's M1 on 2026-12-19.

## Status

accepted
