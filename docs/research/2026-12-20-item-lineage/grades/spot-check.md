# Spot-check of the graded pairs (operator step O2)

Date: 2026-12-21 (Central).

## Who read what

The operator supplied a written review, "Birmingham Item Lineage Spike: O2 Spot-Check Review and Team Handoff" (2026-12-21), which reports reading every graded pair and all five benchmark chains. The operator session (Claude) separately read 34 pairs against the exported text and checked the review's specific claims against the export, `results.md` and the code. The operator adopted the review's determinations and chose the stop-condition path below.

- `tier1.jsonl`: 60 of 60 in the supplied review; 12 by the operator session.
- `tier2.jsonl`: 6 of 6 in both.
- `tier3.jsonl`: 6 of 6 in both.
- `unlinked.jsonl`: 60 of 60 in the supplied review; 10 by the operator session.
- `grades/benchmarks.md`: 5 of 5 in the supplied review; read by the operator session.

## Pairs where the operator's verdict differs

No `same_matter` or `different` verdict is overturned. The 13 `partial` verdicts of `tier1.jsonl` are given a verdict:

- Same matter (10 pairs, a weed-lot declaration and the later abatement resolution of the same batch, the second list a subset of the first): items 59093 and 60598, 62831 and 63175, 61167 and 61789, 60928 and 61353, 62183 and 63110, 63109 and 70073, 58979 and 60518, 60734 and 61221, 61608 and 62782, 61967 and 62983.
- Different, a wrong link (3 pairs, different batches joined through one property declared twice): items 63166 and 66528, 61608 and 66528, 62782 and 66528.

With these, tier 1 reads 55 same matter and 5 wrong of 60: the 3 overlaps and the 2 `enacted_number` links (items 1173 and 1673, 404 and 1673) that rest on vote 1378.

Two pairs the grader left to the operator stay `different`: tier 1 items 404 and 1673 (two amendments of Resolution No. 970-25; co-amenders are not linked), and unlinked items 61212 and 62033 (a licence transfer and a new licence for one premises, neither text naming the other).

## A note corrected

Unlinked items 60894 and 60972: the grader's note says neither text refers to the other. Item 60972's stored text ends "(Delayed one (1) week from July 28, 2026, to August 4, 2026)". The verdict (`same_matter`, missed) stands; the miss is of a pointer the city printed, not an inferred one. Checked in the export: across its 6,665 items the stored text holds "Held Over from" on 3, "(Delayed ... from" on 1 and "(Deferred from" on 1, so widening the pointer rule adds 2 items as stored. Most titles of the window are cut before any such note.

## Checked claims of the supplied review

- Confirmed in the export: six pairs of rows that store one agenda item twice in one meeting (360/361, 721/731, 50/52, 1669/1671, 3673/3674, 1436/1438).
- Confirmed in `src/docket/analysis/minutes_parser.py`: a vote's `resolution_number` is the last number matched in the text before the vote, so an amending resolution that cites the number it amends after its own heading stores the cited number. Vote 1378 (RESOLUTION NO. 1970-25, stored as 970-25) is that fault and not a one-off.
- Confirmed in `d91-identifiers.jsonl`: 40 `both`, 7 `agenda`, 3 `neither`.
- Not checked by the operator session: the review's count of 301 marker-only rows, and its count of 27 weed-lot pairs among the 48 `different` unlinked pairs.

## The grading rule for shared case identifiers

Confirmed with one refinement: two items that share a single-case identifier (ZAC, SUB, NOP) are the same matter; for weed-lot lists of EEN cases, a later list that is a subset of an earlier one is the same matter, and lists that share only an isolated case are different.

## Stop condition

The operator's direction for Milestone 3: strict stop. Tier 1 was wrong on more than 1 of 50, so the stop condition is met and is recorded as such; no linking rule is frozen. The per-method results are still written up, the go or no-go for "fix the record" is still given on its own evidence, and linking is tested again after that work lands.
