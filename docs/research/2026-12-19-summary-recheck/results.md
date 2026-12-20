# Old and new item summaries against the city's documents

Ten Birmingham City Council meetings, 723 items. For each item the line the site showed before 2026-12-19 (the old line) and the line written that day under the version 5 prompts (the new line) were graded against the city's own document: the agenda PDF for the five meetings of 2026-11-17 to 2026-12-15, the official minutes for the five of 2026-09-01 to 2026-09-29. These are the meetings and the two tests of the comparison of 2026-12-18.

## Method

- The old headline and "why it matters" of every completed item were saved from production before the meeting was set to be rewritten; the new ones were read after. The items are the meeting's completed items; procedural and skipped items have no line and were left out.
- For each item the two lines were shown as A and B in an order shuffled per item by a seeded random draw. The key was kept in a directory the graders were told not to read, and nothing in a grader's input says which line is which.
- One grader per meeting, ten in all: a fresh agent of the model that ran the session (Claude Fable 5.2), given `grading-brief.md`, the document's extracted text and the item file, and told to query no database and no website. Each graded every item, both lines, with one verdict per line from the brief's ordered list, and named which line serves a resident better.
- For every verdict other than accurate, no line and not found, the grader quoted a passage of the document. Each quote was matched in code against the extracted text with runs of white space collapsed: 400 of 400 matched (199 agenda, 201 minutes).
- Every item was found in its document; no line was graded `not_found` or `vague`.

The item model that writes the lines is `claude-haiku-4-5-20251001` (`AI_ITEM_MODEL`), for old and new alike. What differs between them is the prompts and the code checks.

## Results

### Agenda test: 391 items against the agenda PDFs

| Verdict | Old lines | New lines |
|---|---|---|
| Wrong amount, count or total | 14 | 5 |
| Wrong party or fact | 4 | 5 |
| Stage or outcome wrong | 12 | 2 |
| Detail the document does not support | 131 | 13 |
| Missed the key fact | 4 | 6 |
| Truncated | 3 | 0 |
| No line | 3 | 1 |
| Accurate and informative | 220 | 359 |

Which line serves a resident better: the new line on 158 items, the old line on 16, no material difference on 217.

### Minutes test: 332 items against the official minutes

| Verdict | Old lines | New lines |
|---|---|---|
| Wrong amount, count or total | 8 | 5 |
| Wrong party or fact | 10 | 8 |
| Stage or outcome wrong | 5 | 4 |
| Detail the document does not support | 127 | 20 |
| Missed the key fact | 7 | 4 |
| Truncated | 3 | 0 |
| No line | 7 | 4 |
| Accurate and informative | 165 | 287 |

Which line serves a resident better: the new line on 146 items, the old line on 22, no material difference on 164.

### By meeting

| Meeting | Graded against | Items | Old lines accurate | New lines accurate | New better | Old better | Equal |
|---|---|---|---|---|---|---|---|
| 2026-12-15 | agenda | 104 | 53 | 92 | 46 | 5 | 53 |
| 2026-12-08 | agenda | 112 | 56 | 102 | 52 | 5 | 55 |
| 2026-12-01 | agenda | 59 | 38 | 56 | 22 | 2 | 35 |
| 2026-11-24 | agenda | 66 | 49 | 63 | 16 | 3 | 47 |
| 2026-11-17 | agenda | 50 | 24 | 46 | 22 | 1 | 27 |
| 2026-09-29 | minutes | 83 | 44 | 75 | 35 | 6 | 42 |
| 2026-09-22 | minutes | 64 | 36 | 58 | 25 | 4 | 35 |
| 2026-09-15 | minutes | 98 | 33 | 85 | 55 | 3 | 40 |
| 2026-09-08 | minutes | 37 | 23 | 30 | 13 | 3 | 21 |
| 2026-09-01 | minutes | 50 | 29 | 39 | 18 | 6 | 26 |

Accurate and informative, old to new: 220 to 359 of 391 on the agenda test (56% to 92%), 165 to 287 of 332 on the minutes test (50% to 86%).

## What the new lines still get wrong

`new-line-faults.md` lists all 72. By kind, both tests together:

- Wrong amount, count or total (10). Six are a count of properties the model made itself from a long nuisance or weed list, and each is wrong: 104 where the document lists 165, 97 for 135, 28 for 35, 134 for 233, 154 for 252, 129 for 196. Where the item's text states the count the line is right. The rest are a total or a period misread (an appropriation "annually" that is one sum, $40,000 where the minutes give $40,000 twice).
- Wrong party or fact (13, against 14 before). No gain. The cases are misreadings with no shared pattern: who pays whom, an extension written as a new commitment, an application for final passage written as setting a hearing.
- Stage or outcome wrong (6, against 17). A first reading or the setting of a hearing written as done. Separately, on the minutes test the summarizer cannot know an outcome: a licence transfer that was withdrawn and a licence denied 1 to 6 have neutral new lines, which the graders did not fault.
- Detail the document does not support (33, against 258). What remains is mostly a word added to a demolition, vehicle or contract item ("abandoned", "vacant", a future use, "sole-source", "competitive").
- Missed the key fact (10, against 11).

## What was done with it

- The count fault became plan `item-counts-come-from-the-text` (decision `0151`): a count of ten or more properties, parcels, lots and the like is refused when the item's text does not state the number.
- A list of refused words and a check on first readings were measured the same day on the rewritten lines and left out: each fired on four lines of about a thousand and three of the four were lines a grader had rated accurate.

## Limits

- One grader per meeting. The graders differed in how strictly they read boilerplate, so a count for one meeting is not comparable with another's to within a few items; the old-against-new difference within a meeting is, because one grader read both.
- The grading model is stronger than the model that writes the lines, and it too can misread a document. No grade was checked by a person.
- A grader can sometimes tell the two lines apart by style (the old lines are longer and say more), so the blind is partial.
- The agenda test cannot see an outcome, and the minutes test grades a line written from the agenda's text against what the council then did.
- Ten meetings of one city, all from the autumn of 2026.
