# Birmingham: link each vote to the item it was on (revision 5)

**Goal:** every Birmingham vote is linked to the item it was on, marked "no item", or listed with a reason; the links that exist are right; and a reader can tell an adoption from a motion about it.

**What the diagnosis found (2026-12-27)**
- 3,983 votes have no link; over half are unanimous-consent pairs (one item, two roll calls).
- About half of a 100-link sample of existing links is wrong; 1,708 one-to-one links, 1,579 consent links and 17 video links point at a heading such as ROLL CALL.
- The matcher compares a 1,500-character slice of the minutes with a label. For 2008-2023 the labels are headings, empty, or cut at 255 characters.
- 22 motions for unanimous consent that drew a nay are stored as "passed"; one nay defeats such a motion.
- Record: `docs/research/2026-12-27-unlinked-votes-diagnosis/` on branch `feat/birmingham-unlinked-votes`.

**Ground rules**
- Read-only listing, you read it, one guarded apply with old-value checks and an expected row count, a second run that shows nothing to do, result in a runbook. Each apply writes a save file of the rows it changed.
- Links are hidden, never deleted, and a hidden link records why.
- After every batch, one check query must show every vote in exactly one state (linked, no item, source missing, waiting) and zero rows for: a link to a heading, a vote with both a link and a "no item" reason.
- The votes re-read and vote-number runbooks finish before step 3 starts, because they rewrite vote rows.
- Work is recorded as an ExecPlan in `plans/active/`.

**Step 1: stop the damage**
- Matcher: a heading is never a candidate, by the rule `agenda_match` already uses (no item marker and no description); the item-number rule is off for archived meetings.
- Link writer: a hidden link is never brought back by the matcher. The pair is skipped and not counted. (Revision 4 said the opposite; 748 of the 827 hidden links are consent links hidden on purpose.)
- Migration: `vote_agenda_items.deactivated_reason`, `votes.no_item_reason` (`procedural`, `off_agenda`), `votes.vote_role` (adoption, unanimous consent, amend, substitute, defer, reconsider, consent block, procedural, unknown).
- Hide the links to headings from a reviewed listing. Votes whose heading was minutes, roll call or adjournment are listed as likely "procedural" for your ruling.
- Record the linked rate after this as the true baseline.

**Pilot before the long run: 2022, 2016, 2010**
- Take these three years through steps 2, 3 and 4 as a dry run, end to end, before any other year.
- Hand-check at least 200 of the pilot's proposed links. They become a permanent test set in the repo, run by `./tools/verify`, and set the score thresholds.
- Fix what the pilot breaks, then run the remaining years newest first.

**Step 2: give the item side its full text**
- `match_agenda_text.py` for 2008-2023, year by year; it already matches rows by item marker and then text, keeps row ids, and caches PDFs. 2024-2026 are already done.
- Also store each item's agenda section in the existing empty `section` column, for steps 4 and 6.
- Review items the PDF adds and consent flags that change. Include the 30 meetings with no stored items.

**Step 3: give the vote side its own passage**
- Extend the existing minutes re-read (`services/minutes_reread.py`), so the daily reader and the backfill share one reader.
- A vote's passage starts where its document is introduced, or at the previous tally when none is; page stamps are stripped.
- Store the passage in place of the 1,500-character slice (consent blocks capped). This is about size-neutral: non-consent passages average 2,600 characters and the database is at 440 MB of 1 GB.
- Fill the existing empty columns `caption`, `motion_text`, `declared_text`, and the new `vote_role`. Take the result of a unanimous-consent motion from what the presiding officer declared.
- A motion-only passage walks back to the nearest vote that opened a document and takes its item, or its "off agenda" status.
- Report per batch: share of votes with a number, passage lengths, share motion-only. A jump means the reader broke.

**Step 4: rematch passage against item**
- First, anchors: a resolution or ordinance number held by one item; a printed item number together with its section.
- Then text: words weighted by how rare they are within the meeting, over title and description; a veto when the passage names an address, amount or number the item contradicts; agenda order as a tie-breaker (cleaner links follow agenda order 93% of the time).
- Consent block votes go through the existing one-to-many path again, with clean passages and no headings. Video votes keep the timestamp rule without headings and are reported separately.
- Dry run over every vote, linked or not: new links, existing links confirmed, existing links contradicted. Hand-check each group before any apply.
- Before the apply reaches readers, the item page shows each vote's role, so a deferral or consent motion is not read as the adoption. 1,101 items already carry two or more votes.

**Step 5: rulings for what's left, in year batches**
- Listing per vote: top five candidates with scores, neighbouring votes and their items, sorted by confidence.
- I propose a match, role or "no item" with the quoted words that support it; you approve a Markdown rulings file; applied as manual links.
- After two year-batches, turn repeated misses into rules and re-run the test set before continuing.

**Step 6 (follow-on): "no vote" marker for items**
- Own diagnosis first, using the sections from step 2, then `agenda_items.no_vote_reason`.

**Done when**
- Every vote is linked, ruled "no item", or in a named list with a reason, and no link points at a heading.
- A held-out sample of 300 links, not used for tuning, spread across years and methods, is at least 97% right overall and at least 95% for each automated method. (Decided 2026-12-27: the higher bar, met with more step 5 rulings.)
- A sample of 100 "no item" and unlinked votes holds no more than 5 that should have been linked.

**Second review: taken**
- Vote roles and the item-page display; the walk-back for chains of motions; "off agenda" inheritance.
- No automatic reactivation of hidden links, with a recorded reason.
- The check query with one state per vote; the runbooks as a hard prerequisite.
- The three-year pilot; a permanent test set; a higher bar with a larger held-out sample and a check of the "no item" side.
- Rarity-weighted text, contradiction veto, agenda order; printed number only with its section.
- Passage starts at the document's introduction; page stamps stripped; reader statistics per batch.

**Second review: dropped after checking**
- Object storage for passages: they fit in the database at about the size of the slices they replace.
- Intervening items polluting a passage: 1 of 360 passages in the stored minutes opens a second document. The pilot re-checks this for older years.
- Digit-drop repair: the review's example (1970-25 and 970-25) is two real resolutions, and the PDFs carry native text.
- Consent votes "unaccounted for": the one-to-many path exists; its faults are headings flagged as consent and misread passages, both covered above.
- Pausing downstream jobs during step 2: one search trigger fires; the apply leaves AI columns alone.
- Prefix collisions among cut titles: rows are matched by item marker number first.
- A stored "source missing" reason, a batch id column, an `is_heading` column, a city-neutral engine: each can be read from existing data or adds structure with nothing yet to use it.
