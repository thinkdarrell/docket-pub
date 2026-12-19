# 0147 — A model line that fails a check is sent back once and never cut, and a second failure shows the city's title

## Decision

A Stage 2 headline or "why it matters" that is over its cap, carries a dollar figure the item's text does not hold, or carries a bracketed placeholder is never shortened or repaired by code. The model is asked once more with every problem stated: one retry in all, through `settle_rewrite` in `src/docket/ai/rewrite.py`, which is the only place a Stage 2 answer becomes an `ItemRewrite`. If the second answer still fails, the row is stored with `headline` NULL and `why_it_matters` NULL, the model's scores, and the reason under `text_fallback` in `score_overrides`, so a reader sees the city's own title. Such a row still reaches the meeting summary's input, by its title.

## Rationale

Before this, `_truncate_overlong_strings` cut an over-length line at the cap, and the comparison of 2026-12-18 found lines on the site ending in mid-phrase. A cut line is a sentence nobody wrote. Sending it back costs one model call; cutting costs a reader a wrong or broken sentence with a source link beside it.

One budget and not one per kind of problem: separate retries for length and for figures would allow three calls an item and two different rules for a second failure. A second answer that breaks a cross-field rule (no scores) still fails the row, because there is nothing to store.

The fallback is NULL and not the city's title copied into `headline`: the column refuses more than 80 characters (migration 020), so copying would cut the title, and the card and the item page already print `item.headline or item.title`. It is not a third model answer either; after two failed answers there is no model text left to trust. The scores are kept because they are the model's reading of the item, not text shown as fact, and the floors still bound them. The reason rides in `score_overrides`, which the same UPDATE already writes, so it needed no column and no migration, and one query counts fallbacks.

The meeting summary's input query would have left such a row out, because it selects rows with a headline. That was first called the conservative outcome and was reversed: the items likeliest to fall back are long captions with uneven figures, the contracts and settlements a meeting summary most needs, and they were in its input before. The title is the source itself.

On the batch path the retry is a live call inside the ingest loop on a client with `max_retries=0`. An API error there is answered by settling the first answer without a retry (the fallback, with a reason ending "the retry could not be made"), not by leaving the loop: a rate limit used to abandon the batch, and the next poll repeated it from its first row, paying again for every retry before the one that failed. Backoff inside the loop was left out as a second retry policy beside the worker's. The fallback is never cached, so re-queuing the row asks the model afresh; re-queuing means the statement of `docs/specs/item-summaries.md`, which clears the stored rewrite version as well as setting `pending`, because the worker does not claim a row at the current versions.

## Date

2026-12-18, the author of plan `item-summaries-say-only-the-text` (Claude, `cycle-plan`); the meeting-summary input and the batch path's API error were decided the same day by the revision after a team review, in the operator's session. Built by the plan's M2 and M3 on 2026-12-19.

## Status

accepted
