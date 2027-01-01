# 0179 — A window over the 5% stop line is written only by the operator's ruling, and only while its unexplained share is at or under 5%

## Decision

The stop line of the agenda-text apply stays where it was: when more than 5% of a window's rows with a marker match no item of the agenda PDF, `dry-run` prints `STOP:` and `apply` writes nothing. A window over the line is written only when `apply` is given `--allow-explained`, which is the operator's ruling on that window, and only while its unexplained share, the rows coded `gap` or `differs` over the rows with a marker, is at or under 5%. A row with any of the four codes (`addendum`, `clerk_note`, `gap`, `differs`) keeps all six columns as stored and is never given another item's text. The ruling is made after the operator has been shown, for that window, twenty rows of each explained code drawn by hash.

## Rationale

The line was set for 2024 to 2026, where an unmatched row is rare and a high share means the parser or the file is wrong. In older years it also means something harmless: the council added items after the agenda was printed, the stored rows hold them and the PDF cannot, and before 2011 the clerk sometimes stored a note of what was done in place of the item's words. Six of the sixteen years of 2008 to 2023 are over the line for that reason (2008 at 12.52%, 2009 at 8.56%, 2011 at 8.33%, 2014 at 5.21%, 2015 at 6.80%, 2020 at 5.76%; the dry runs of 2026-12-31, `docs/research/2026-12-30-item-text-2008-2023/m7-figures.txt` section A), and none is over 3.51% once the rows a program can explain are set apart.

The obvious alternative was to move the line, to 10% or to a figure per year. It lost because the line would then stop nothing in the years it was raised for: a year whose parser had failed on one row in twelve would pass. Leaving the line and adding a second share keeps the old stop for what cannot be explained, and makes the exception a named argument the operator gives for a named window, so no year passes by default. The other alternative, holding every year over the line, would have left six years of items with titles cut mid-word because of rows that were going to be left as stored either way.

The codes are rules a program applies from the stored row and the PDF's text (`src/docket/analysis/agenda_checks.py`, `row_code`), so the explained share is the same figure in the dry run, the apply and the check, and nobody's reading of a row moves a year across the line. They are not always right, and the samples exist to show it: `addendum` read as the code says in 20 of 20 sampled rows in five of the six years, and in 2011 ten of 20 were rows of one meeting whose agenda file is another meeting's, which is skipped; `clerk_note` gives its code to seven labels of another body's meetings in 2014 and 2015 (the research README, "M5", section 2). A miscoded row costs nothing in what is written, since every coded row keeps its text; it costs only in the share, which is why the argument also needs the operator.

The operator approved the rule on 2026-12-30 with the outline (`operator-approved-outline.md` in the research directory, section 3.2 and open question 4) and ruled on the six years at the gate of 2026-12-31: asked whether the six recommendations of `m6-gate-as-put-to-the-operator.md` were accepted as written, the first being "allow all six years", the operator answered "yes". The verdicts on the sampled rows are a session's proposals; the operator did not say the sheets were read. All six were written on 2026-12-31 with the argument, each printing `ALLOWED: unmatched share <x>% is above 5%; unexplained share <x>% is not` (the Record of `docs/runbooks/birmingham-item-text-2008-2023.md`).

A meeting held by ruling (`--hold-clips`) is in neither side of either share, so holding one moves a window's share; the dry run given the same file shows what the apply will see. `docs/specs/item-text.md`, "The agenda-file check and the explained share", states the behaviour.

## Date

2026-12-31, the operator, at the gate of plan `birmingham-item-text-2008-2023` (the rule approved on 2026-12-30 with the plan's outline); built by M2 of that plan, whose session (Claude) chose the names and what each code reads where the outline's words left it open.

## Status

accepted
