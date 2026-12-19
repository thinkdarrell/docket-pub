# 0148 — A dollar figure in an item summary must equal one in the item's text, with no tolerance, and the check does not judge what the amount is

## Decision

Every dollar figure in an item's headline and "why it matters" must have exactly the value of some figure in the item's title or description, compared as `Decimal` by `unsupported_figures` in `src/docket/ai/rewrite_guard.py`, where "$4.2M" has the value 4,200,000. The guard has its own reader, reads both sides the same way, and fails closed on what it cannot read. It also refuses any bracketed span. It does not judge an amount's role: a ceiling or a running total that the text states passes, and the prompt's wording is the only control on that.

## Rationale

`docs/PRINCIPLES.md`, "Source or silence", calls a model summary that states a dollar amount not strictly present in the source a violation. The comparison of 2026-12-18 found totals the model had added up wrongly and figures rounded away from the text.

A verbatim string match would refuse every abbreviated figure and spend the headline's 80 characters on digits. Any tolerance would accept rounding: the city page's `passes_dollar_check` (decision `0060`), which has one, accepts "$792K" over a text that gives $792,237. That check answers another question (may a stored amount be said aloud in the briefing) and is not changed. Here `$3,897` for `$3,896.60` is a figure the text does not give.

The existing reader, `extract_dollar_amounts`, could not be reused: it returns nothing for "$1.15M" and "$20k", so a figure it does not read would pass unseen. The guard's reader also reads an amount in words, the scale `MM` and a leading decimal point, because each would otherwise have passed unseen or refused a correct line. A scale it does not know (`bn`) and a hyphen range are not interpreted; reading both sides the same way means the worst case is a refused line, which shows the city's title. Any square bracket is refused, not a list of placeholder words, so the check cannot drift from the prompts' placeholder examples.

The role of an amount is left to the prompt because amount-role fields in the schema were out of the work's scope, and a guard that guessed a role from nearby words would be a second model. "East Side Park gets $1.3M boost" passes the guard when the text holds $1,300,000 as a not-to-exceed total; the rule block's "name what an amount is" and the golden cases of type `amount_role` are what bear on it.

The cost is known and not yet measured on a model. On 2026-12-18, 115 of the 273 stored lines of ten Birmingham meetings that carry a figure would have failed, most by dropped cents or rounding to thousands. The prompts now forbid both and the retry lists the text's figures, but whether the strict rule ships as written is the operator's to decide on the golden comparison's retry and fallback rates before the merge (`docs/DEBT.md`, `D229`): if more than about one item in twenty takes the fallback, the rule or the prompt changes first, by a new record that names this one. Whole-dollar rounding was not decided here.

## Date

2026-12-18, the author of plan `item-summaries-say-only-the-text` (Claude, `cycle-plan`); the reader's extensions, the bracket check and the decision point were added the same day by the revision after a team review, in the operator's session. Built by the plan's M3 on 2026-12-19.

## Status

accepted
