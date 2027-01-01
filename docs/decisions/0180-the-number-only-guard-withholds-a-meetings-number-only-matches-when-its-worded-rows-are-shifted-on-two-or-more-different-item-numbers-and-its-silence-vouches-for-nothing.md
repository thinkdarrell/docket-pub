# 0180 — The number-only guard withholds a meeting's number-only matches when its worded rows are shifted on two or more different item numbers, and its silence vouches for nothing

## Decision

In a window that ends before 2024-01-01, a meeting whose worded rows hold the words of another item of the same agenda PDF on two or more different stored item numbers is `version_mismatch`: its rows matched by number alone are withheld and listed, and its rows matched by text are written as ever. The count is of different stored numbers, not of rows. A year of which the guard withholds more than 5% of the rows with a marker is written only with `--allow-withheld`. The guard finding nothing in a meeting is not evidence that the meeting's number-only rows are right: that rests on a measurement against minutes already read, and on the agenda-file flags.

## Rationale

A stored row that is only a marker (`ITEM 12.`) is given whatever the served PDF prints under that number, and no word of the row can show it wrong (the row `D272` of `docs/DEBT.md` asked how far that can be trusted, before the apply of 2008 to 2023, where about 6,000 rows are of that kind). When the stored rows were made from a later or earlier version of the agenda, the meeting's worded rows show it: they differ from their own item and agree with a neighbour's. So the worded rows are asked, by the match's own comparison and no second one (`compare_text`), and a meeting that shows the sign has its number-only rows left as stored.

Why different numbers and not rows. As first built (M3 of plan `birmingham-item-text-2008-2023`) two shifted rows made a mismatch. On the eight years held on local copies that fired once, on clip 488 of 2010, and withheld 41 rows of a meeting that was not renumbered: one video chapter had been stored twice, so one item's shift was counted twice. The directing session narrowed the rule the same day (M3b), and under it the guard's one catch in sixteen years of production is clip 547 of 2011-10-11, a real renumbering in which stored items 2 to 15 hold the PDF's items 1 to 14 (the research README, "M5", section 5). The alternative of keeping the count of rows would have withheld right text for a storage accident; the alternative of one shifted number would have withheld in the eleven meetings of the sixteen years that have one shifted row or one shifted number, each of which was read against its PDF and none of which is a renumbering.

Why its silence vouches for nothing. On the local copies of 2009 and 2010, 971 number-only rows stand in 27 meetings that hold no worded row at all (`m3-figures.txt` of the research directory), and 2009 has no shifted row; the guard cannot read those meetings. And it cannot see a wrong file: clips 256 and 243 of 2008 were planned from the agenda of another meeting, all 51 of their rows to change were bare markers, and only the `date_differs` flag showed it. So the number-only rows of the early years were applied on a measurement, not on the guard: on 2010, of 39 rows whose item a blind reading of the minutes had already settled, 37 hold the right item's text, none another item's, and 2 cannot be told (the README, "M5", section 7). The operator had set the bar at no more than 3% of sampled rows carrying another item's text (open question 6 of the outline) and at the gate of 2026-12-31 accepted the recommendation to apply on that measurement with no new sample, told that 0 of 37 does not rule out a true rate near 8%, that it is one year, and that 18 of the verdicts are a session's reading. The three meetings whose file is wrong were held by ruling. What makes that acceptable is that every row written is in a record from which it can be put back (decision `0181`).

A later reader who finds the guard quiet on a year of bare markers should not take the year as checked, and one who finds it withholding should read the list before giving `--allow-withheld`. A window of 2024 or later is not asked, so that the plans and prints of the years already applied do not change. `docs/specs/item-text.md`, "The number-only guard", states the behaviour.

## Date

2026-12-30, the operator, approving the guard with the outline of plan `birmingham-item-text-2008-2023` (section 3.3); narrowed to different numbers the same day by the directing session (Claude; the plan's Decision Log, "M3b is added"), and the number-only rows ruled on by the operator at the gate of 2026-12-31. Built by M3 and M3b of that plan.

## Status

accepted
