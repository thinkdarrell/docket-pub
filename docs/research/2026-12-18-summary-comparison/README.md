# Summary comparison of 2026-12-18

Research the operator commissioned on why docket.pub's item and meeting summaries go wrong and what to change. It is input to plans, not a description of current behaviour; `docs/birmingham/04-ai-summaries.md` and `src/docket/ai/` own what the pipeline does.

## Files

- `summarization-methods.md`: how Starbridge and the published civic pipelines (Ames, Huntsville, citymeetings.nyc, OpenCouncil, Austin) summarize documents, what docket.pub's pipeline feeds its model by comparison, and seven changes in order of expected payoff.
- `birmingham-summary-comparison.md`: the site's summaries for ten Birmingham City Council meetings graded against the agenda PDFs (2026-11-17 to 2026-12-15, 388 items) and the official minutes (2026-09-01 to 2026-09-29, 325 items), with the verdict tables, named examples, and the test's limits.
- `meeting-page-mockup-2026-09-15.html`: a mock-up of the meeting page for 2026-09-15 built from the official minutes, with the summary on the site that day beside each item. A design input, not a template.

## Where they came from

The two Markdown files were converted with pandoc on 2026-12-18 from the Word documents "Starbridge document summarization methods" and "Birmingham summary comparison: agenda PDFs and official minutes"; underline markup on links and escapes before `$` and `#` were removed, and nothing else was edited. The mock-up is the HTML file as received. The Word originals and a PDF print of the mock-up are not committed.

## What is not here

The per-item grading results behind the verdict tables (713 graded items and their evidence quotes) are not in this directory; only the tables and the named examples are.

## Read against the code on 2026-12-18

- `summarization-methods.md` cites the 300-character cut of CivicClerk descriptions at `adapters/civicclerk.py:205`. On `main` at `814f4ca` it is at `src/docket/adapters/civicclerk.py:507`.
- The transcript pipeline already stores minutes text with page offsets (`minutes_texts`, `src/docket/ai/transcripts/minutes.py`) and extracts minutes-side events tied to agenda items (`extract_minutes_side` in `src/docket/ai/transcripts/events.py`); the documents do not mention either.
- The comparison's matching of minutes to items "worked for every item" by a model's reading. docket.pub's own matcher leaves most minutes votes unlinked (`GOALS.md`, Known unknowns).
