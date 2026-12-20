# 0152 — The one retry of an item summary names the fault, and no prompt changes for it

## Decision

When a Stage 2 answer is sent back, the retry's text says exactly what is wrong: for a headline or "why it matters" over its cap, its length, how far over it is, and a target of the cap minus `LENGTH_RETRY_MARGIN` (15) characters; for a substantive answer with a null score, which score is null and that a thin item is still scored, whether or not a line of the same answer is also too long. That wording lives in `_examine` in `src/docket/ai/rewrite.py`, is not part of any prompt and raises no prompt version. A second answer that still has a null score fails the row; code does not supply a score.

## Rationale

About 7,400 items of Birmingham and Mobile were rewritten on production on 2026-12-19 and 2026-12-20. Of the 36 rows that took the fallback, 26 had a headline still over 80 characters after a retry that said only "Write a shorter headline": the line is over by a few characters because a party's name is long, and the model, which does not count characters exactly, returned 84 for a cap of 80. Six items failed because a substantive answer on an item with almost no text had a null score ("significance cannot be assessed from the text alone") and the retry said only that "the answer's fields contradict each other"; when the same answer also had a line too long, `ItemRewrite` never reached its cross-field rules, the null score was not reported at all, and the row failed later at the fallback with an error that named no field.

The obvious alternative is a sentence in the two Stage 2 prompts: always score, and keep a headline well under the cap. A prompt change raises `ITEM_REWRITE_PROMPT_VERSION` and its upcoming twin, which would mark every row rewritten on those two days as written under an older prompt, for one sentence. The retry's wording is code, changes no stored value, and reaches only the answers that need it; its cost is one more model call on an item whose first answer has a null score.

The wording was measured before it was built (plan `item-retries-name-the-fault`, Surprises & Discoveries): on the 30 production items that had failed or fallen back for length, three runs each on the real model, the code as it stood stored a headline in 69 of 90 runs with 4 failures and 16 headline fallbacks; with only the retry's two sentences changed, 84 of 90 with no failure and 3 headline fallbacks. The two sentences in the code are the ones that were run, character for character, and the margin is 15 for both lines because that is what was run; a different margin, or a target at the cap, is a wording no one has measured.

A second null score still fails the row because `ItemRewrite` requires both scores of a substantive row, the fallback row keeps the model's scores, and nothing downstream can rank a row with none; a score made up by code would be a value the source of the row, the model's answer, did not supply (`docs/PRINCIPLES.md`, "Source or silence"). What changes is that the failure's message names the score.

Known and not measured: a shorter headline can lose a word that mattered. One of the measured runs returned "Structure at 855 S. Washington demolished" for an item that orders a demolition. No one read all the shortened headlines against their items, and whether the lower target makes this more frequent than the old retry did is not known; the operator's steps (`D236` of `docs/DEBT.md`) read the rewritten rows for it. The strict dollar check is not touched (decision `0148`).

## Date

2026-12-20, the author of plan `item-retries-name-the-fault` (Claude); the measurement is the author's, made that day with the real model on items read read-only from production. Built by the plan's M1 the same day.

## Status

accepted
