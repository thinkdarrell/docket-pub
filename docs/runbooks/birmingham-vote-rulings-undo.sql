-- The undo of one rulings file of Birmingham's votes (docs/runbooks/birmingham-vote-rulings.md, "Undo"): what the
-- apply of that file wrote is taken back from its save file, in one transaction of three statements. Run as
--     psql "$DATABASE_URL" -v save="$RUN/rulings-<F>-saved.json" -f docs/runbooks/birmingham-vote-rulings-undo.sql
-- with PGOPTIONS unset. The three \set lines read the save file through jq (no command-line length limit applies, and
-- :'name' quotes what was read as one SQL literal); a statement that fails stops the file and nothing is kept.
-- 1. The links the file's lines wrote are hidden with the reason ruling_undo (migration 055).
-- 2. The no-item marks the file's lines wrote are cleared.
-- 3. The links the apply hid are made active again, and a hidden row it wrote a ruling's link over is given back what it
--    held, each with the columns the save file holds for it. Only a row that is hidden for a ruling's reason is
--    reached, so a link another writer has hidden since stays as that writer left it.
-- No row is deleted. A second run prints UPDATE 0 three times.
\set ON_ERROR_STOP on
\set linked `jq -c '[.linked[] | {vote_id, agenda_item_id: .item_id}]' :'save'`
\set marked `jq -c '[.marked[] | {id}]' :'save'`
\set hidden `jq -c '.hidden + (.written_over // [])' :'save'`
BEGIN;
UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'ruling_undo', updated_at = NOW() FROM json_populate_recordset(NULL::vote_agenda_items, :'linked'::json) AS s WHERE vai.vote_id = s.vote_id AND vai.agenda_item_id = s.agenda_item_id AND vai.is_active AND vai.is_manual AND vai.match_method = 'ruling';
UPDATE votes v SET no_item_reason = NULL FROM json_populate_recordset(NULL::votes, :'marked'::json) AS s WHERE v.id = s.id AND v.no_item_reason IS NOT NULL;
UPDATE vote_agenda_items vai SET is_active = s.is_active, deactivated_reason = s.deactivated_reason, is_manual = s.is_manual, match_method = s.match_method, association_type = s.association_type, provisional = s.provisional, match_confidence = s.match_confidence, excerpt_context = s.excerpt_context, updated_at = NOW() FROM json_populate_recordset(NULL::vote_agenda_items, :'hidden'::json) AS s WHERE vai.id = s.id AND NOT vai.is_active AND vai.deactivated_reason IN ('ruling', 'ruling_undo') AND (s.is_active OR vai.deactivated_reason IS DISTINCT FROM s.deactivated_reason);
COMMIT;
