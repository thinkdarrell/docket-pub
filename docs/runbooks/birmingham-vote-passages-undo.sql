-- The undo of one year of the backfill of Birmingham's vote passages (docs/runbooks/birmingham-vote-passages.md,
-- "Undo"): the nine columns of every row the apply saved, put back as the save file holds them. Run as
--     psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f docs/runbooks/birmingham-vote-passages-undo.sql
-- with PGOPTIONS unset. The first line reads the save file's rows into a psql variable through jq (no
-- command-line length limit applies, and :'rows' quotes them as one SQL literal); the statement is one
-- UPDATE, and a row is changed only while its passage_reader is not the saved one, so a second run prints
-- UPDATE 0. A row of another meeting than the save file names is never touched.
\set rows `jq -c '[.meetings[].votes[]]' :'save'`
UPDATE votes v SET passage = s.passage, passage_start = s.passage_start, passage_end = s.passage_end, caption = s.caption, motion_text = s.motion_text, declared_text = s.declared_text, vote_role = s.vote_role, unit_vote_id = s.unit_vote_id, passage_reader = s.passage_reader FROM json_populate_recordset(NULL::votes, :'rows'::json) AS s WHERE v.id = s.id AND v.meeting_id = s.meeting_id AND v.passage_reader IS DISTINCT FROM s.passage_reader;
