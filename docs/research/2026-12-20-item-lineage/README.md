# Item lineage research of 2026-12-20

Research the operator commissioned on tracking Birmingham City Council legislation from its first appearance to its last, and the measurements plan `birmingham-matter-linking-measured` made to test it. The research is unverified input to plans, not fact and not a description of current behaviour; `docs/birmingham/` and `src/docket/` own what the system does. The plan is the spike debt row `D87` (a) asks for: it reads production, runs a prototype kept under `scripts/spikes/lineage/`, and changes nothing a reader of the site or the worker would run.

## Files

- `lineage-analysis.md`: the research as delivered, images stripped, 71,809 bytes, SHA-256 `8680076a7aa55e6aa3e3ef26a61a3d630933990cc62abe5ea4762d63cade164e`. Nothing in it was edited.
- `results.md`: what the plan measured. Sections 1 to 8 are the production figures; sections 9 to 14 are the graded links, the misses, the benchmark chains, the largest matter, the links a week and the enacted-number figures; the closing section says the stop condition for linking was met, that no linking rule is frozen, and gives a go for "fix the record" and a no-go for "link and show".
- `production/counts.txt`: the output of `scripts/spikes/lineage/sql/production_counts.sql` against production, read-only, on 2026-12-21 04:55 UTC (statements P0 to P10).
- `sources/agenda-<clip>.txt`: the text of the 30 sampled agenda PDFs, extracted with `pdftotext -layout`. Milestone 2 added `agenda-1971.txt` (the agenda of 2026-04-07, not in the sample), which a grade in `grades/tier3.jsonl` quotes.
- `prototype-report.txt`: the output of `venv/bin/python -m scripts.spikes.lineage.link report`, the prototype linker's counts, as run on 2026-12-21 UTC.
- `grades/`: the hand grading of Milestone 2. `benchmarks.md` is the five benchmark chains with the text read; `tier1.jsonl`, `tier2.jsonl`, `tier3.jsonl` and `unlinked.jsonl` hold one verdict with quoted evidence per sampled pair; `largest-matter.jsonl` reads the largest tier 1 matter member by member; `spot-check.md` is the operator's spot-check of 2026-12-21 (Central), whose verdicts on tier 1's 13 `partial` pairs `results.md` counts. `venv/bin/python -m scripts.spikes.lineage.check_grades` tallies them and finds every quote in its source.
- `d91-identifiers.jsonl`: 50 stored search-card identifiers, each read against the agenda text and the transcript, one verdict and its quoted passages per line.

The statements that produced the figures are in `scripts/spikes/lineage/sql/`, and `scripts/spikes/lineage/m1_measure.py` prints the four lines `results.md` quotes. The working files they read (the export of 2025 and 2026 Birmingham rows, the fetched PDFs, the two listings) are under `data/lineage/`, which is not committed.

## What was checked in the research, and what was not

Four of its claims about the code were read against the source by the operator on 2026-12-20 and again by the plan's author:

- An archived clip's items come from the video player's chapter markers, and the agenda PDF is not read although `agenda_url` is stored for it. Confirmed in `src/docket/adapters/granicus.py` (`fetch_agenda_items`, `_parse_archive_row`).
- The agenda parser's item marker accepts only an optional `CONSENT` or `CONSENT(<letters>)` before `ITEM N.`. Confirmed in `src/docket/analysis/agenda_parser.py` (`_ITEM_MARKER_RE`).
- The adapter reads minutes only as PDF. Confirmed: `fetch_votes` calls `_download_minutes_pdf` and no branch reads HTML.
- Vote results are `passed`, `failed` or `tabled` only. Not confirmed: `docs/specs/votes.md` says `passed`, `failed` or `unknown`, and production holds those three and no `tabled` (statement P5 in `production/counts.txt`).

The operator's review found five faults the plan tests or avoids:

- (a) It builds matters as the connected components of every edge, so an item that only cites a resolution is merged into it.
- (b) Its confidence bands and thresholds were never measured.
- (c) No step of it builds the reader of enacted numbers its strongest tier depends on, and the minutes that print those numbers arrive weeks after a meeting.
- (d) It cites debt row `D178` for an "800 MB ceiling". `D178` does hold the figure, as the point at which two CivicClerk fetch caps are set to 0 during Mobile's refill; it is not a general ceiling for the volume.
- (e) Its production counts were not checked before this plan; `results.md` holds the ones that were measured.

Its third-party and legal citations (the works cited, the Municode and state-code references) were not checked.

## Where the documents came from

Fetched by the operator on 2026-12-21 UTC from the city's Granicus archive, each file once, two seconds apart: `https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=<clip>` for 85 agendas (84 returned a PDF, clip 1972 returned 404), `https://bhamal.granicus.com/MinutesViewer.php?view_id=2&clip_id=<clip>` for 10 sets of minutes, and the two listings `ViewPublisher.php?view_id=2` and `view_id=6`. The PDFs are not committed; the extracted text of the 30 sampled agendas is.
