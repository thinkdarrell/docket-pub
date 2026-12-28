# Unlinked votes diagnosis of 2026-12-27

A reading the operator asked for before any work on Birmingham's votes that have no agenda item: why each unlinked vote is unlinked, and how good the links that exist are. It is input to a plan, not a description of current behaviour; `docs/specs/votes.md` owns how votes are linked to items. It follows `docs/research/2026-12-26-vote-link-baseline/`, whose figure was 6,534 of 10,520 votes linked (62.1%).

## What was found

Production, read-only, 2026-12-28 05:06 UTC (2026-12-27 Central). 3,983 Birmingham votes have no active link to an item.

Sorted by the wording in the 600 characters before each tally (`reasons.sql`, `reasons.txt`):

- 2,251 are unanimous-consent votes. Birmingham's minutes record two roll calls for one item that needs immediate adoption: a motion "that unanimous consent be granted to adopt said resolution" (1,010 unlinked), then, after "the Presiding Officer declared the motion to give unanimous consent … adopted", the motion "that said resolution be adopted" (1,146 unlinked). A further 95 note unanimous consent inline.
- 1,053 are plain adoption motions; 463 of them carry a resolution number.
- 305 are in 30 meetings that hold no agenda items at all; 29 of those meetings have an agenda link.
- 177 are motions to defer, amend, substitute or refer; 45 concern minutes, adjournment, the agenda or the rules; 152 fit none of these.

The sorting is by regular expression, spot-checked against 24 votes, so the counts are approximate.

Unanimous-consent pairs (`pairs.sql`, `pairs.txt`): of 1,660 adjacent pairs among minutes votes, 615 have both votes linked, 168 only the first, 34 only the second, and 843 neither. Minutes votes link at 71.4% in 2008-2023 and 84.1% in 2024-2026 when they are not unanimous-consent votes, and at 50.1% and 69.8% when they are; the items of 2024-2026 carry the agenda PDF's full text and the earlier ones mostly do not.

## The links that exist

A fixed sample of 100 active links from minutes votes (`sample.sql`; verdicts in `sample-verdicts.tsv`) was read by Claude against the 600 characters before each tally and the linked item's title. It has not been read by the operator. Right 28, wrong 49, cannot tell 23:

- `text_similarity` (32 sampled): 4 right, 26 wrong, 2 cannot tell.
- `structured_fact` (32): 9 right, 9 wrong, 14 cannot tell.
- `item_number` (13): 0 right, 11 wrong, 2 cannot tell.
- `resolution_number` (13): 8 right, 0 wrong, 5 cannot tell.
- consent links (10): 7 right, 3 wrong. The three wrong ones are votes on a single resolution that were read as the consent block.

"Cannot tell" is mostly the second vote of a unanimous-consent pair, whose text holds the first vote's tally and not the item.

Most of the wrong ones point at an agenda heading, not an item. Counted over every active one-to-one link from a minutes vote (`headings.sql`, `headings.txt`): 1,708 of 5,377 (31.8%) name a row whose title is a heading: ROLL CALL (613 before 2024), REQUEST FROM THE PUBLIC (222), OLD AND NEW BUSINESS (203), COMMUNICATIONS FROM THE CITY CLERK (159), the consent agenda heading, PLEDGE OF ALLEGIANCE, INVOCATION, PRESENTATIONS. By method: 1,457 of 2,027 `text_similarity` links (71.9%), 80 of 201 `item_number` links, 171 of 2,974 `structured_fact` links, none of 175 `resolution_number` links. A heading's few words ("roll", "call", "city clerk", "request", "public") occur in the boilerplate around every tally, which is what the title-recall rule scores.

So the baseline's 62.1% overstates what is correctly linked. If the votes whose only link is to a heading were unlinked, roughly 1,700 fewer votes would count, about 46% of 10,520; that figure was not measured directly.

## Checks made for the plan

`checks.sql`, `checks.txt`:

- Consecutive linked minutes votes point at the same or a later item 84% of the time (3,064 of 3,639) and at an earlier one 16%. Of unlinked votes with a linked vote on each side, 54 have exactly one unvoted non-consent item between the neighbours' items.
- Of the first votes of unanimous-consent pairs, one failed; no adoption vote followed it.
- Birmingham holds 827 inactive links and no manual ones.
- Every year 2008-2023 has an agenda link for nearly all council meetings (24 of 27 in 2023, 46 of 47 in 2008). The agenda PDFs of clips 435 (2009), 830 (2015) and 1572 (2022) were fetched on 2026-12-27 and each held readable text. The Wayback Machine's index held 13 Birmingham agenda captures.

## Files

- `reasons.sql`, `pairs.sql`, `checks.sql`, `headings.sql`: the statements. Run one again with `PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -f docs/research/2026-12-27-unlinked-votes-diagnosis/<file>.sql`.
- `reasons.txt`, `pairs.txt`, `checks.txt`, `headings.txt`: their output on production as run above; the first lines are the session's read-only setting, `on`, and the time.
- `sample.sql`: the 100-link sample, ordered by the md5 of the link id so the same rows come back while they stay active.
- `sample-verdicts.tsv`: one row per sampled link with its ids, the verdict and a note.
