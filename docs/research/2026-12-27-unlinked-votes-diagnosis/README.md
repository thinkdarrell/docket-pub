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

## What text the match compares

Asked by the operator on 2026-12-27: is the match comparing headings and cut labels where it should read a whole item or document? It is, on both sides (`context.sql`, `context.txt`; the rules are `_try_item_number_match`, `_try_structured_fact_match` and `_try_keyword_match` in `src/docket/analysis/vote_matcher.py`).

The item side. Of the 49,639 items of 2008-2023, 8,867 are headings, 6,185 hold an item marker and no text ("CONSENT ITEM 34."), and 23,886 hold a title cut at about 255 characters; none has a description. The 9,152 items of 2024-2026 have a description on 7,542, averaging 951 characters. The text-similarity rule reads the title only, never the description, and scores the share of the title's words found near the vote, so the shorter the title the easier the match. Every row of the meeting is a candidate: headings, consent items, items already voted on.

The vote side. Each rule reads `votes.raw_text`, a fixed 1,500 characters before the tally. In a sample of 360 minutes votes located in the full text of their minutes, measured from the previous tally to the vote's own: 86 passages are under 600 characters and 140 are 600 to 1,500, so in 63% the 1,500 characters reach back into the previous vote's text; 58 are 1,500 to 5,000 and 76 over 5,000, so in 37% they miss the opening of the vote's own passage, where the minutes print the resolution number and what it is. Across all 10,241 minutes votes, 5,026 windows hold an earlier tally and 3,741 show neither an earlier tally nor an opening. `votes.caption` and `votes.motion_text` are empty for every Birmingham vote.

The documents. `minutes_texts` holds the full text of 44 Birmingham meetings, all of 2024-2026, averaging 182,117 characters; none earlier. At that size the 824 meetings with minutes votes would be about 150 MB, against a production volume of 1 GB. The agenda PDFs are fetched to an operator's cache and not stored.

Other links to headings. 1,661 heading rows are flagged as consent items, and 1,579 consent links point at headings; 17 video links do. The item-number rule compares an "Item N" found anywhere in the 1,500 characters with `item_number`, which for archived meetings is the row's position in the video player's list and not the printed number; none of the 13 sampled links by that rule was right.

AI summaries and headlines are not read by any matching rule.

## Checks against a second review

`checks2.sql`, `checks2.txt`, read on production the same day:

- The database is 440 MB of a 1 GB volume. `agenda_items` is 178 MB, `votes` 24 MB, `minutes_texts` 3 MB; the two backup tables of 2026-05-04 are 24 MB together.
- In the 44 stored minutes texts, cut at each `Nays:` label, 227 passages open one document ("introduced by Councilmember"), averaging 2,636 characters; 89 open none (a motion only), averaging 999; 43 are the consent block, averaging 83,012; one opens two documents. Between one tally and the next the minutes of 2024-2026 almost never hold a second document.
- `vote_agenda_items` has no column saying why a link is inactive. The 827 inactive links are 748 consent links and 77 `timestamp` links, which the consent re-parse and the video re-match deactivated on purpose, and 2 `text_similarity` links.
- 1,101 items have two or more active one-to-one votes.
- 23 motions "that unanimous consent be granted" have a nay; 22 are stored as `passed`. `result` is counted from ayes and nays, and a motion for unanimous consent fails on one nay.
- Among one-to-one links by `resolution_number` or `structured_fact` to rows that are not headings, consecutive votes point at the same or a later item in 1,422 of 1,535 cases (92.6%). The 84% in `checks.txt` was depressed by the links to headings.
- `agenda_items.section` is empty on every Birmingham row. The one trigger on `agenda_items` maintains `search_vector`.
- `votes.caption`, `votes.motion_text` and `votes.declared_text` exist (migration 050) and are empty for Birmingham; `meeting_detail.html` already prints `motion_text` when a vote has one.
- `plan-outline.md`: the outline the operator agreed on 2026-12-27 after two reviews (revision 5): six steps and a three-year pilot, what was taken from each review and what was dropped. It is input to the ExecPlans under `plans/`, which govern once written.
- `plan-counts-q1-q4.txt`: the four counts plan `birmingham-vote-links-stop-the-damage` asks for before its merge, as run on production on 2026-12-28 05:46 UTC; the statements are in the plan.
