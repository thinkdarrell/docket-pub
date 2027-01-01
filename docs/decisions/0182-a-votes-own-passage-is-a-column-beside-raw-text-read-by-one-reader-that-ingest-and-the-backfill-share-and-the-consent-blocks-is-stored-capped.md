# 0182 — A vote's own passage is a column beside `raw_text`, read by one reader that ingest and the backfill share, and the consent block's is stored capped

## Decision

A Birmingham minutes vote's own passage, with its caption, motion, declaration, role, the vote that opened its document and the reader's version, is stored in columns of `votes` beside `raw_text` (`passage`, `passage_start`, `passage_end`, `caption`, `motion_text`, `declared_text`, `vote_role`, `unit_vote_id`, `passage_reader`; migration 054), and `raw_text` is not changed. One function, `passage_columns` in `src/docket/analysis/vote_passage.py`, is what is stored of each vote, called by the daily ingest for a new meeting and by the operator's backfill (`scripts/reread_minutes_votes.py passages`) for the stored ones; no second reading of a passage exists. The consent agenda's passage is stored as its first and last 3,000 characters with ` [... N characters ...] ` between, while `passage_start` and `passage_end` keep the true offsets into the minutes text.

## Rationale

The outline of the vote-linking effort said the passage would be stored "in place of the 1,500-character slice" that `raw_text` holds. Three services find a stored vote by its `raw_text`: the re-read's guard (`UPDATE votes ... WHERE raw_text = <the text the plan read>`), the number correction (`scripts/correct_vote_resolution_numbers.py`) and the number recovery (`_find_vote`), and the vote-numbers runbook, which had not run, reads `raw_text` in every step. Replacing it would have broken all three unless both vote runbooks were finished first. Size was the outline's reason, and size is not a problem: 10,241 passages at about 2,600 characters, the consent blocks capped, is about 30 MB on a volume at 532 MB of 1 GB. The daily matcher's tiers keep reading `raw_text`, and the backfill's own guard is `raw_text` hashed as the plan read it, which a replaced column could not have given.

One reader for both paths, rather than a reading in the adapter and another in the backfill, because a row written today by ingest and a row written by the backfill must hold the same thing for the same minutes: the backfill's second run counts a row `same` only when its nine values are exactly what the reader gives, which is how the operator sees that a year is done, and the rematch and the rulings plans read the columns without asking which path wrote them. `passage_reader` carries the reader's version (`vote_passage/2`) so that a later reader can find the rows an older one wrote.

The cap, because the consent block averages 83,000 characters and 824 meetings of it would be about 70 MB for text the matcher reads from the cached minutes anyway (the consent method of `propose_links` works on the full text by offsets); the pilot stored its passage files the same way, and the offsets let any later reader cut the whole block from the minutes text. `N` is the count of characters left out.

The alternatives weighed and refused: replacing `raw_text` (above); reading the passage at page time from the cached minutes, which a reader of the site cannot do since the cache is the operator's and production holds no minutes text; and storing the consent block whole, which would have been 70 MB for a text nothing reads from the row.

## Date

2027-01-01, the author of plan `birmingham-vote-passages` (Claude), in the plan's Decision Log; carried through its four milestones, the backfill written on the copy of the operator's export and rehearsed on a throwaway database, not yet applied to production (`docs/runbooks/birmingham-vote-passages.md`, Record).

## Status

accepted
