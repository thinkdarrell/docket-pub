\echo === P1
SELECT extract(year FROM m.meeting_date)::int AS yr, m.meeting_type, (m.external_id ~ '^[0-9]+$') AS archived,
       count(*) AS meetings,
       count(*) FILTER (WHERE m.agenda_url IS NOT NULL) AS agenda_link,
       count(*) FILTER (WHERE m.minutes_url IS NOT NULL) AS minutes_link,
       count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id = m.id)) AS no_items,
       count(*) FILTER (WHERE EXISTS (SELECT 1 FROM minutes_texts t WHERE t.meeting_id = m.id)) AS full_minutes_stored
  FROM meetings m
  JOIN municipalities mu ON mu.id = m.municipality_id
 WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
 GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;
\echo === P2
SELECT extract(year FROM m.meeting_date)::int AS yr, v.source, (v.minutes_reader IS NULL) AS first_writer,
       count(*) AS votes, count(DISTINCT v.meeting_id) AS meetings,
       count(*) FILTER (WHERE EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS linked,
       sum(length(v.raw_text)) AS raw_text_chars
  FROM votes v
  JOIN meetings m ON m.id = v.meeting_id
  JOIN municipalities mu ON mu.id = m.municipality_id
 WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
 GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;
\echo === P3
SELECT extract(year FROM m.meeting_date)::int AS yr, count(*) AS items,
       count(*) FILTER (WHERE ai.description ~ '\S') AS has_description,
       count(*) FILTER (WHERE (ai.description IS NULL OR ai.description !~ '\S')
                          AND left(split_part(ai.title, E'\n', 1), 60) !~* '\mITEM[ \t]+#?[ \t]*[0-9]') AS headings_approx,
       count(*) FILTER (WHERE ai.is_consent) AS consent,
       sum(pg_column_size(ai.*)) AS bytes
  FROM agenda_items ai
  JOIN meetings m ON m.id = ai.meeting_id
  JOIN municipalities mu ON mu.id = m.municipality_id
 WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
 GROUP BY 1 ORDER BY 1;
\echo === P4
SELECT extract(year FROM m.meeting_date)::int AS yr,
       count(DISTINCT l.id) AS links,
       count(DISTINCT l.id) FILTER (WHERE l.is_active) AS active_links,
       count(DISTINCT mv.id) AS member_rows
  FROM meetings m
  JOIN municipalities mu ON mu.id = m.municipality_id
  JOIN votes v ON v.meeting_id = m.id
  LEFT JOIN vote_agenda_items l ON l.vote_id = v.id
  LEFT JOIN member_votes mv ON mv.vote_id = v.id
 WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
 GROUP BY 1 ORDER BY 1;
\echo === P5
SELECT m1.external_id AS clip, m1.meeting_date, m2.external_id AS other_clip, m2.meeting_date AS other_date, count(*) AS shared_votes
  FROM votes v1
  JOIN meetings m1 ON m1.id = v1.meeting_id
  JOIN municipalities mu ON mu.id = m1.municipality_id
  JOIN votes v2 ON v2.raw_text = v1.raw_text AND v2.meeting_id <> v1.meeting_id AND v2.source = 'minutes_text'
  JOIN meetings m2 ON m2.id = v2.meeting_id AND m2.municipality_id = m1.municipality_id
 WHERE mu.slug = 'birmingham' AND v1.source = 'minutes_text'
   AND extract(year FROM m1.meeting_date) IN (2010, 2016, 2022)
   AND m1.meeting_date <> m2.meeting_date AND m1.id < m2.id
 GROUP BY 1, 2, 3, 4 ORDER BY 2;
