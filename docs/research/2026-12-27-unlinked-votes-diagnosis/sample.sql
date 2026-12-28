-- Birmingham: a fixed sample of 100 active vote-to-item links for hand-checking, by match method.
-- The order is md5 of the link id, so the same rows come back while they stay active.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
WITH l AS (
  SELECT vai.id AS link_id, vai.vote_id, vai.agenda_item_id, vai.match_method, vai.match_confidence,
         m.meeting_date::date AS meeting_date,
         CASE WHEN vai.association_type = 'explicit' THEN vai.match_method ELSE 'consent' END AS grp,
         row_number() OVER (PARTITION BY CASE WHEN vai.association_type = 'explicit' THEN vai.match_method ELSE 'consent' END
                            ORDER BY md5(vai.id::text)) AS rn
  FROM vote_agenda_items vai
  JOIN votes v ON v.id = vai.vote_id
  JOIN meetings m ON m.id = v.meeting_id
  JOIN municipalities mu ON mu.id = m.municipality_id
  WHERE mu.slug = 'birmingham' AND vai.is_active AND v.source = 'minutes_text')
SELECT l.grp, l.link_id, l.vote_id, l.agenda_item_id, l.meeting_date, l.match_method, l.match_confidence,
       v.resolution_number AS vote_number, ai.item_number,
       regexp_replace(left(ai.title, 220), '\s+', ' ', 'g') AS item_title,
       regexp_replace(left(coalesce(ai.description, ''), 120), '\s+', ' ', 'g') AS item_description,
       regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text) - 200, 0)), 600), '\s+', ' ', 'g') AS before_tally
FROM l JOIN votes v ON v.id = l.vote_id JOIN agenda_items ai ON ai.id = l.agenda_item_id
WHERE (l.grp = 'structured_fact' AND l.rn <= 32) OR (l.grp = 'text_similarity' AND l.rn <= 32)
   OR (l.grp = 'item_number' AND l.rn <= 13) OR (l.grp = 'resolution_number' AND l.rn <= 13)
   OR (l.grp = 'consent' AND l.rn <= 10)
ORDER BY l.grp, l.rn;
