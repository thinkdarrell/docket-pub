"""Migration 054 — each vote's own passage of the minutes, where it stands, the vote that opened its document and the reader that read it: `votes.passage`, `passage_start`, `passage_end`, `unit_vote_id` and `passage_reader`.

A Birmingham vote read from the city's minutes has had one text, `raw_text`,
the 1,500 characters before its tally, which in most votes reaches into the
vote before or misses the opening of its own document. Five nullable columns
on `votes`, filled by the reader of a vote's own passage
(`docket.analysis.vote_passage.passage_columns`), which the daily ingest and
the operator's backfill share; `raw_text` is not changed:

- `passage`: the stretch of the minutes that is the vote's own, from the
  line that introduces its document (or the end of the declaration of the
  vote before) to its `Ayes:` label, page stamps left out. For the consent
  agenda's block, whose passage runs to tens of thousands of characters, the
  first and last 3,000 characters with ` [... N characters ...] ` between.
- `passage_start`, `passage_end`: where the passage begins and ends, as
  offsets into the minutes text the city's PDF gives, whole even where the
  stored text is capped, so a later reader can cut the block from the text.
- `unit_vote_id`: the vote that opened this vote's document, when this vote
  is a bare motion on a document an earlier vote introduced (the second
  roll call of a unanimous-consent pair, a motion to defer or amend). NULL
  for a vote that opened its own document or is tied to none. Set to NULL
  when that vote is deleted, so a re-read that removes a row breaks no
  insert or update.
- `passage_reader`: the version of the reader that wrote the row
  (`vote_passage/2` first), so a later backfill can tell rows read by an
  older reader and read them again.

The caption, the motion's words, the declaration's words and the role go to
the columns migration 050 and 053 added (`caption`, `motion_text`,
`declared_text`, `vote_role`). An index on `unit_vote_id` serves the item
page that lists the votes of one document.

No value is set on existing rows: a vote with a NULL `passage_reader` has
not been read. Additive, and every statement is harmless to repeat. The
down drops the index and the five columns and nothing else.
Plan `birmingham-vote-passages`, M1.
"""

from __future__ import annotations


SQL_UP = r"""
ALTER TABLE votes
    ADD COLUMN IF NOT EXISTS passage TEXT NULL,
    ADD COLUMN IF NOT EXISTS passage_start INTEGER NULL,
    ADD COLUMN IF NOT EXISTS passage_end INTEGER NULL,
    ADD COLUMN IF NOT EXISTS unit_vote_id INTEGER NULL REFERENCES votes(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS passage_reader TEXT NULL;

CREATE INDEX IF NOT EXISTS votes_unit_vote_id_idx ON votes (unit_vote_id);
"""

SQL_DOWN = r"""
DROP INDEX IF EXISTS votes_unit_vote_id_idx;

ALTER TABLE votes
    DROP COLUMN IF EXISTS passage_reader,
    DROP COLUMN IF EXISTS unit_vote_id,
    DROP COLUMN IF EXISTS passage_end,
    DROP COLUMN IF EXISTS passage_start,
    DROP COLUMN IF EXISTS passage;
"""
