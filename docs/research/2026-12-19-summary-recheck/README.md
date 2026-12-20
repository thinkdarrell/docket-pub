# Summary recheck of 2026-12-19

A paired, blind regrading of docket.pub's item summaries for the ten Birmingham City Council meetings that the comparison of 2026-12-18 graded (`docs/research/2026-12-18-summary-comparison/`). It was run the day those meetings were rewritten on production under the prompts of plan `item-summaries-say-only-the-text` (rewrite version 5, extraction version 2), to measure the old lines against the new ones with one grader per meeting reading both. It is a record of a measurement and input to plans, not a description of current behaviour; `docs/specs/item-summaries.md` and `src/docket/ai/` own what the pipeline does.

## Files

- `results.md`: the method, the verdict tables for both tests and by meeting, what the new lines still get wrong, and the limits.
- `new-line-faults.md`: all 72 new lines a grader faulted, by verdict, each with the grader's note and the passage of the city's document it cites. Generated from `grades/`.
- `grades/<date>.json`: one file per meeting, one object per item: the item's id, number and title, then `old` and `new`, each with the headline, the "why it matters" line, the verdict, the grader's note and the quoted passage, and `shown_as` (whether the grader saw that line as A or as B); `better` is `old`, `new` or `equal`. 723 items.
- `sources/`: the text of the city's documents the graders read, extracted with `pdftotext -layout`: five agendas (`agenda-<clip>.txt`) and five sets of minutes (`minutes-<clip>.txt`). `tally.py` maps each meeting date to its file.
- `grading-brief.md`: the instructions every grader was given, as given.
- `tally.py`: prints the totals from `grades/` and checks every evidence quote against `sources/`. Run on 2026-12-19 from this directory's files it printed the totals in `results.md` and matched 400 of 400 quotes.

## Where the documents came from

Downloaded on 2026-12-19 from the city's Granicus archive, `https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=<clip>` for the agendas (clips 2046, 2045, 2043, 2041, 2039 for 2026-12-15, 12-08, 12-01, 11-24 and 11-17) and `https://bhamal.granicus.com/MinutesViewer.php?view_id=2&clip_id=<clip>` for the minutes (clips 2008, 2009, 2010, 2011, 2014 for 2026-09-01, 09-08, 09-15, 09-22 and 09-29). The PDFs (46 MB) are not committed; the extracted text is.

## What is not here

- Each item's description, which is what the summarizer read. It is in production's `agenda_items` under the ids in `grades/`.
- The graders' own closing messages and working files.
- The golden-set comparison of the same day (63 items, phrase counts, both voices); its tables are in a comment on pull request 210.

## What has changed since

The new lines here are the ones the version 5 prompts wrote on 2026-12-19, before the count check of plan `item-counts-come-from-the-text` (decision `0151`) was deployed that evening. Eighteen stored lines carrying a count the item's text does not state were rewritten after it, among them several of the wrong parcel counts listed in `new-line-faults.md`; those rewritten lines were not regraded.
