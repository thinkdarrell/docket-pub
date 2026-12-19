# The golden set of item summaries

`cases.json` holds the faulty headlines and "why it matters" lines that the comparison of 2026-12-18 quotes, as cases, with control items beside them. It is the old-against-new comparison that decision `0028` asks for, for the item pipeline. `scripts/golden_summaries.py` reads it; `src/docket/services/golden_summaries.py` holds the rules stated here.

## Where the cases come from

Twenty-four cases are the lines that `docs/research/2026-12-18-summary-comparison/birmingham-summary-comparison.md` quotes from the site, each with the document's own words in `quoted` and one sentence of what the document says is wrong in `said`. Their `test` is `agenda` (the five meetings of 2026-11-17 to 2026-12-15, graded against the agenda PDFs) or `minutes` (the five of 2026-09-01 to 2026-09-29, graded against the official minutes). The twenty-fifth, `sparse-expense-accounts`, has the test `production`: its line was read from the production database on 2026-12-18 and is in neither test. A unit test holds every `quoted` line of the first twenty-four to the document's text, and holds every `quoted` line to its own case: the line must fail the case's check, so a check that could not detect the documented fault fails the test.

A case's check is two lists. A line fails when any `forbid` phrase occurs in the headline and "why it matters" joined, ignoring case, or when `require_any` is not empty and none of its phrases occurs. The phrases are matched anywhere, so a sound line can trip one ("before the rezoning can be approved" holds "approved"); the counts are aids, and the report the comparison writes is meant to be read.

## `items` is filled by capture and never edited by hand

As checked in by the plan `item-summaries-say-only-the-text`, every case's `items` list is empty and so is `controls.items`. The item texts are in no file of the repository, and inventing agenda captions would be the fault the set exists to measure. The operator fills them once, read-only, from the production database:

    venv/bin/python scripts/golden_summaries.py capture --city birmingham

and commits the file. Capture finds a case's items by its `dates` and `find` fragments in each item's stored headline, "why it matters" and title, takes the first `take` in order of meeting date then item id, never gives one item to two cases, and records each item's title, description and the summary stored that day as `old`. It must run before any item is reprocessed, because reprocessing replaces the old lines. A case not found stays empty and is printed; so is a captured item whose old lines pass the case's own check. After capture the items are not edited by hand: an item is the city's text and the site's stored line, and a corrected copy would no longer be either. Capture refuses a file that already holds items unless `--recapture` is given.

## The controls

Every case is a known fault, so a prompt that called real items procedural or stripped every figure would score well on the cases alone. `controls` holds fifteen items chosen by rule at capture from the same ten dates: `completed` items with a stored headline that no case took and whose stored lines fail none of the computed checks `unsupported_dollar_figure`, `over_length` and `truncated`; in order of meeting date then item id, the first eight whose title or description holds a dollar sign, then the first seven that hold none. The comparison counts, for the controls, how many became procedural, fell back, errored, or lost a figure the old lines held.

## What was left out, and why

Named in the two research documents and not in the set:

- The Trap KTCHXXN liquor licence, the Welcome Mart licence transfer, the Pratt-Ensley rezoning, the Sept 8 reconsidered resolution and the P Legendary lounge licence: their outcomes are known only from the minutes, which the item model is not shown.
- The 47 identical demolition items scored 3 to 7: a fault of scores, not of text.
- The Edwards Lake Road and KultureCity stored figures: the amount a regular expression stored, not the headline.
- The missing Woodlawn item and the blank expense items: there is no summary to grade.

The per-item grading behind the documents' tables is not in the repository, so the set holds only the lines the comparison document quotes. Counting parcels and adding charges stay the model's work, so the four count cases (`agenda-count-104`, `agenda-count-28`, `minutes-count-137`, `minutes-count-285`) may still fail after the prompts changed; the set counts them so that it shows.
