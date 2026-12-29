-- Plan birmingham-vote-linking-fixes, M1: what the old copy holds, read-only. Run before and after the applies.
SELECT 'agenda_items' AS what, count(*) FROM agenda_items
UNION ALL SELECT 'agenda_items inserted from an agenda PDF (external_id agenda-%)', count(*) FROM agenda_items WHERE external_id LIKE 'agenda-%'
UNION ALL SELECT 'meetings', count(*) FROM meetings
UNION ALL SELECT 'votes', count(*) FROM votes
UNION ALL SELECT 'vote_agenda_items', count(*) FROM vote_agenda_items;
-- every row but the ones an agenda insert makes, as one hash: the applies must leave it as it is
SELECT 'md5 of every agenda_items row whose external_id is not agenda-%' AS what,
       md5(COALESCE(string_agg(a::text, '|' ORDER BY a.id), '')) FROM agenda_items a WHERE a.external_id NOT LIKE 'agenda-%';
SELECT 'md5 of every votes row' AS what, md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) FROM votes v;
SELECT 'md5 of every vote_agenda_items row' AS what, md5(COALESCE(string_agg(l::text, '|' ORDER BY l.vote_id, l.agenda_item_id), '')) FROM vote_agenda_items l;
-- the council meetings with no stored item, with their votes
SELECT m.external_id AS clip, m.meeting_date, (SELECT count(*) FROM votes v WHERE v.meeting_id = m.id) AS votes
  FROM meetings m
 WHERE m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$'
   AND NOT EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id)
 ORDER BY m.meeting_date;
-- the rows the agenda inserts made, by meeting
SELECT m.external_id AS clip, m.meeting_date, count(*) AS inserted_rows, count(*) FILTER (WHERE a.is_consent) AS consent,
       (SELECT count(*) FROM agenda_items b WHERE b.meeting_id = m.id) AS rows_of_the_meeting
  FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id
 WHERE a.external_id LIKE 'agenda-%'
 GROUP BY m.id, m.external_id, m.meeting_date ORDER BY m.meeting_date;
SELECT 'database bytes' AS what, pg_database_size(current_database());
