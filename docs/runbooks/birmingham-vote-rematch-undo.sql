-- The undo of one year of the rematch of Birmingham's votes (docs/runbooks/birmingham-vote-rematch.md, "Undo"):
-- every link the apply saved to its save file is hidden with the reason rematch_undo, which migration 056 adds
-- to the CHECK on vote_agenda_items.deactivated_reason; before 056 is applied the statement is refused by that
-- constraint (violates check constraint "vote_agenda_items_deactivated_reason_check") and changes no row. Run as
--     psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f docs/runbooks/birmingham-vote-rematch-undo.sql
-- with PGOPTIONS unset. The first line reads the save file's rows into a psql variable through jq (no
-- command-line length limit applies, and :'rows' quotes them as one SQL literal); the statement is one UPDATE,
-- and a row is reached only while it is active and not manual, so a second run prints UPDATE 0, a link the
-- operator has locked as manual since is left as it is, and no row is deleted. A pair hidden this way is listed
-- by the next dry run as unlinked, reason hidden_pair, and is not planned again (decision 0162).
\set rows `jq -c '.rows' :'save'`
UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'rematch_undo', updated_at = NOW() FROM json_populate_recordset(NULL::vote_agenda_items, :'rows'::json) AS s WHERE vai.vote_id = s.vote_id AND vai.agenda_item_id = s.agenda_item_id AND vai.is_active AND NOT vai.is_manual;
