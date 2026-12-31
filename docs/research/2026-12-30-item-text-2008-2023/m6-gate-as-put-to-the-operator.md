# Birmingham step 2: the gate before any production write

Date: 2026-12-31. Nothing has been written to production. Everything below comes from read-only dry runs of 2008 to 2023 against production, run on 2026-12-31.

Your rulings on the six questions below decide what the runbook says. My recommendation is first under each.

## What the apply would do

- 732 meetings planned, 103 skipped, across sixteen years.
- 37,449 item rows would change (title, description, consent flag, sponsor, dollar amount, topic).
- 31,584 rows match their agenda item by their own words. 6,057 rows in planned meetings match by item number only; almost all of those are in 2008 to 2011.
- No item would be inserted in any year.
- 140 consent flags would flip (60 to consent, 80 away from it).
- 865 duplicate rows would be retired in 771 merge groups.

## The scorecard

| Year | Planned | Skipped | Rows | By words | By number only | Unmatched (raw) | Unexplained |
|---|---|---|---|---|---|---|---|
| 2008 | 36 | 11 | 1,625 | 74 | 1,347 | 12.55% | 3.63% |
| 2009 | 48 | 6 | 2,219 | 38 | 1,991 | 8.56% | 0.54% |
| 2010 | 50 | 2 | 2,103 | 199 | 1,819 | 4.04% | 1.05% |
| 2011 | 47 | 9 | 2,077 | 1,602 | 302 | 8.33% | 3.51% |
| 2012 | 51 | 5 | 2,454 | 2,393 | 6 | 2.24% | 0.86% |
| 2013 | 50 | 4 | 2,724 | 2,596 | 46 | 3.01% | 0.48% |
| 2014 | 47 | 8 | 2,589 | 2,356 | 98 | 5.21% | 0.23% |
| 2015 | 48 | 7 | 2,354 | 2,165 | 29 | 6.80% | 0.81% |
| 2016 | 49 | 4 | 3,310 | 3,127 | 42 | 4.26% | 0.48% |
| 2017 | 48 | 8 | 3,331 | 3,035 | 169 | 3.81% | 0.93% |
| 2018 | 49 | 3 | 3,062 | 3,006 | 6 | 1.63% | 0.29% |
| 2019 | 50 | 4 | 3,214 | 3,139 | 38 | 1.15% | 0.09% |
| 2020 | 52 | 7 | 2,812 | 2,582 | 68 | 5.76% | 0.32% |
| 2021 | 43 | 9 | 2,357 | 2,188 | 57 | 4.75% | 0.64% |
| 2022 | 48 | 5 | 2,418 | 2,227 | 133 | 2.40% | 0.29% |
| 2023 | 16 | 11 | 866 | 857 | 0 | 1.04% | 0.35% |
| All | 732 | 103 | 39,515 | 31,584 | 6,151 | 4.50% | 0.80% |

"Unmatched" rows are stored rows the agenda PDF has no match for; they are left as stored. "Unexplained" leaves out the ones a program can explain: items added on the floor (numbered above the PDF's last item) and short clerk's notes.

## Question 1: the six years over the 5% line

2008, 2009, 2011, 2014, 2015 and 2020 are over the 5% raw line, so the command stops unless you allow them. All six are under 5% unexplained.

- **What puts them over:** items added after the agenda was printed (113 to 153 rows a year), which the PDF can't contain. None of the excess is a parser fault.
- **2008 and 2011** have the highest unexplained shares. In both, most of it sits in a few meetings the command already skips: three meetings in 2011 hold 57 of 73 unexplained rows, and four in 2008 hold 41 of 59.
- **Samples read:** 20 "addendum" rows per year were what the label says in five of six years. In 2011 ten of 20 came from one wrong-file meeting that is skipped anyway.

**Recommendation: allow all six years.** The sheets are `explained-sample-<year>.md` and `unexplained-<year>.md` in the `birmingham-step-2-gate` folder.

## Question 2: three meetings whose agenda file is wrong

The city's archive serves the wrong file for these, and as planned the apply would write it:

| Meeting | What the file is | Rows that would change |
|---|---|---|
| 2008-12-02 (clip 256) | the Nov 4, 2008 agenda | 36 |
| 2008-11-12 (clip 243) | the Nov 4, 2008 agenda | 15 |
| 2021-03-09 (clip 1422) | that meeting's minutes, not its agenda | 43 |

For the two 2008 meetings, all 51 rows are bare numbers, so they would take another meeting's text with nothing else to catch it.

**Recommendation: hold all three** (94 rows stay as stored). A fourth, 2011-09-27, has the same fault and is already skipped.

## Question 3: rows matched by number only

About 6,000 early rows hold only an item number, so the apply trusts that stored item 12 is the PDF's item 12. You set a bar of at most 3% taking another item's text, measured on 2010.

- **Measured:** 39 existing readings from 2010. 37 took the right item's text, 0 took another item's, and 2 could not be told (stock expense lines that neighbours repeat word for word).
- **Limit:** with 37 rows, 0 wrong does not rule out a true rate of up to about 8%. It is one year, and the verdicts on 18 rows are a session's reading, not yours.
- **Supporting evidence:** where early meetings do carry words, they match their own item 38 to 0 in 2009 and 170 to 3 in 2010. The one real renumbering found in sixteen years (2011-10-11) is skipped.
- **The guard** you approved withholds nothing in any year. It mostly cannot see in 2008 to 2010, so this measurement is what vouches for those years.

**Recommendation: accept, and apply the number-only rows.** The undo restores any year from its record. The alternative is a new two-reader sample of 60 rows from 2010 first, which tightens the bound to about 5% and costs a reading round. The sheet is `number-only-2010.md`.

## Question 4: consent flags

The apply flips 140 consent flags as it does today (60 to consent, 80 away). None of the nine waiting consent votes would link as a result.

**Recommendation: keep the flips.**

## Question 5: what stays out of this plan

These were your defaults; the figures are now known.

- **Meetings with no stored items:** 43 meetings, 2,078 items in their agendas. Adding them would create consent links and AI spend. Stay out.
- **The `section` column:** the parser only ever says "first reading" or "final passage". Stay empty.
- **AI summaries of changed rows:** 32,574 items before 2024 have an AI headline written from the old title. Re-running the changed ones costs on the order of $350 to $390. Not re-run in this plan.

**Recommendation: keep all three out.** The stale AI headlines are the one with a visible cost: an old item's page will show a headline written from a bare title next to the full text.

## Question 6: order of the apply

**Recommendation:** newest year first (2023 down to 2008), one record file per year, with two pauses for you to look at the site: after 2023, and after 2011, the first year that is mostly bare numbers.

## What has to be merged first

The apply command with the record and undo is not on `main` yet. Before the first apply, in this order:

1. #244, the matcher pause, merged and deployed.
2. #237, then #241, then #246 (this step's branch). I change each one's base to `main` as the one below it merges.

## Things the dry run found that are not fixed here

- One 2014 meeting prints its item markers in a form the parser doesn't read; its rows stay as stored.
- 34 rows differ from the PDF only by a leading "A" or "The", or carry the payee line as a title. They are left as stored, never given wrong text.
- 2023: 11 of 27 archive meetings are skipped, and its 24 YouTube-only meetings have no agenda at all.

## Not verified

- Whether other early meetings have a wrong agenda file that the date check doesn't catch. Only flagged meetings and byte-identical files were checked.
- The record and undo have run on seeded test rows only, never on production rows.
- The sample verdicts are a session's proposals until you read the sheets.
