-- The undo of one year of the no-vote reasons of Birmingham's items (docs/runbooks/birmingham-vote-rematch.md,
-- step 8 and "Undo"): every value the apply saved to its save file is cleared. Run as
--     psql "$DATABASE_URL" -v save="$RUN/no-vote-saved-<Y>.json" -f docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql
-- with PGOPTIONS unset. The first line reads the save file's rows into a psql variable through jq (no
-- command-line length limit applies, and :'rows' quotes them as one SQL literal); the statement is one UPDATE of
-- one column. The apply writes only where the column was NULL, so NULL is what each row held before; a row is
-- reached only while it still holds the value the file names, so a value another writer has set since is left,
-- and a second run prints UPDATE 0.
\set rows `jq -c '.rows' :'save'`
UPDATE agenda_items ai SET no_vote_reason = NULL FROM json_populate_recordset(NULL::agenda_items, :'rows'::json) AS s WHERE ai.id = s.id AND ai.no_vote_reason = s.no_vote_reason;
