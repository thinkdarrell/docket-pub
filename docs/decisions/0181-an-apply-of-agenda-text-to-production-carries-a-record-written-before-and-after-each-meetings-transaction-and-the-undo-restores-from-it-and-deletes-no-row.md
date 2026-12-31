# 0181 — An apply of agenda text to production carries a record written before and after each meeting's transaction, and the undo restores from it and deletes no row

## Decision

An apply of `scripts/match_agenda_text.py` that writes to production is given `--record FILE`. With it each meeting is written in a fixed order: a `pending` line holding the six columns of every row before and after, synced to disk; the meeting's transaction; a `committed` line, synced; then the `--applied` line. Under a record the write's guard reads all six columns, so a row is written only while it holds exactly what the record calls "before". `undo` sets a row back only while all six columns still equal "after", leaves and lists a row another hand has changed, and never deletes a row, one the apply inserted included. The record files are kept for as long as an undo may be wanted; they are outside git and are the only undo.

## Rationale

Before this the apply's only trace was the `--applied` file: row ids, appended after the commit and outside the `try`, so a failed append lost the meeting, and nothing held what a row had held (`D246` part (a)). That was tolerable for 2024 to 2026, where every row was matched by its words. For 2008 to 2023 about 6,000 rows are given text on their number alone, and the operator applied them on a measurement that cannot rule out a few percent of wrong rows (decision `0180`). The ruling is sound only if any row, meeting or year can be put back exactly, so the old values have to be on disk before the write, not reconstructed after.

The order. A `pending` line before the transaction and a `committed` line after it mean that whatever moment a run dies at, the record names every row that may have been written, and reading the row says which side of the commit it died on. The alternative, one line after the commit, is the fault that was being mended. The cost is one state that looks wrong and is not: a run that dies between the commit and the `committed` line leaves a `pending` line alone, and `check --record` then exits 1 for that record for good, though every row is as it should be.

The whole-row guard was not in the outline the operator approved, which says the guard is unchanged; the session of M4 added it. The plan reads a row and the write happens later, and the worker's enrichment writes three of the six columns in between. With the old guard (title and description only) such a row would be written over, the record's "before" would be a value the row did not hold when it was written, and an undo would put back the wrong sponsor, figure or topic. Reading the rows again just before the `pending` line narrows that gap and does not close it. Without `--record` the guard is the old one, so that the applies already made behave as they did.

The undo deletes nothing because an inserted row may by then carry AI lines, a vote link or a hearing link, and a delete would cascade through what points at it. An item the apply inserted is listed as not undone; what removes one is the operator's to rule if it is ever needed, which matters for a run with `--insert-empty` (`D293`). The undo also leaves a row's status and AI columns alone.

On production the record was used for all sixteen years on 2026-12-31: every record holds as many `committed` lines as `pending` lines, and every old value in them is the value an export made before the first apply holds for that row, 37,355 rows with none differing (`docs/research/2026-12-30-item-text-2008-2023/m7-figures.txt`, sections C and H). The undo has run only on seeded rows of throwaway databases (the drill `test_the_drill_apply_apply_again_undo_and_undo_again` and the interrupted cases in `tests/services/test_agenda_text.py`, and two rehearsals in the research directory), never on a production row. `docs/specs/item-text.md`, "The record, the hold file, `undo` and `check`", states the behaviour.

## Date

2026-12-30, the operator, approving the record and the undo with the outline of plan `birmingham-item-text-2008-2023` (section 3.8); the whole-row guard and that the undo deletes no row are the M4 session's (Claude), the second at the directing session's word that where the plan is silent no row is deleted.

## Status

accepted
