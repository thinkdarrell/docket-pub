-- Plan birmingham-vote-linking-fixes, M5: what the new copy holds, read-only, as counts and
-- hashes. Names no vote, no item and no clip. Run before and after the applies.
SELECT 'agenda_items' AS what, count(*) FROM agenda_items
UNION ALL SELECT 'agenda_items inserted from an agenda PDF (external_id agenda-%)', count(*) FROM agenda_items WHERE external_id LIKE 'agenda-%'
UNION ALL SELECT 'agenda_items with a description', count(*) FROM agenda_items WHERE COALESCE(description, '') <> ''
UNION ALL SELECT 'meetings', count(*) FROM meetings
UNION ALL SELECT 'votes', count(*) FROM votes
UNION ALL SELECT 'member_votes', count(*) FROM member_votes
UNION ALL SELECT 'vote_agenda_items', count(*) FROM vote_agenda_items;
SELECT 'md5 of the id and external_id of every agenda_items row whose external_id is not agenda-%' AS what,
       md5(COALESCE(string_agg(a.id::text || ':' || a.external_id, '|' ORDER BY a.id), '')) FROM agenda_items a WHERE a.external_id NOT LIKE 'agenda-%';
SELECT 'md5 of every meetings row' AS what, md5(COALESCE(string_agg(m::text, '|' ORDER BY m.id), '')) FROM meetings m;
SELECT 'md5 of every votes row' AS what, md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) FROM votes v;
SELECT 'md5 of every member_votes row' AS what, md5(COALESCE(string_agg(v::text, '|' ORDER BY v.id), '')) FROM member_votes v;
SELECT 'md5 of every vote_agenda_items row' AS what, md5(COALESCE(string_agg(l::text, '|' ORDER BY l.vote_id, l.agenda_item_id), '')) FROM vote_agenda_items l;
-- per year: agenda rows, rows from an agenda PDF, rows with a description, and their bytes
SELECT 'year ' || extract(year FROM m.meeting_date)::int AS what,
       'agenda_items=' || count(*) || ' from an agenda PDF=' || count(*) FILTER (WHERE a.external_id LIKE 'agenda-%')
       || ' with a description=' || count(*) FILTER (WHERE COALESCE(a.description, '') <> '')
       || ' description bytes=' || COALESCE(sum(octet_length(a.description)), 0)
       || ' title bytes=' || COALESCE(sum(octet_length(a.title)), 0)
  FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id GROUP BY 1 ORDER BY 1;
-- per year: the council meetings with no stored item, and their votes
SELECT 'year ' || extract(year FROM m.meeting_date)::int AS what,
       'council meetings with no stored item=' || count(*) || ' their votes=' || COALESCE(sum((SELECT count(*) FROM votes v WHERE v.meeting_id = m.id)), 0)
  FROM meetings m
 WHERE m.meeting_type = 'council' AND m.external_id ~ '^[0-9]+$'
   AND NOT EXISTS (SELECT 1 FROM agenda_items a WHERE a.meeting_id = m.id)
 GROUP BY 1 ORDER BY 1;
SELECT 'database bytes' AS what, pg_database_size(current_database());
