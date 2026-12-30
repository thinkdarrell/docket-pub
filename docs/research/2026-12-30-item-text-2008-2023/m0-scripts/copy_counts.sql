-- Plan `birmingham-item-text-2008-2023`, M0. Counts on a local copy; SELECT only, run with
-- PGOPTIONS='-c default_transaction_read_only=on'. No title or text is selected.

\echo -- A. agenda items of clip meetings by year: the columns of the item pipeline
SELECT extract(year FROM m.meeting_date)::int AS year, count(*) AS items,
       count(*) FILTER (WHERE a.processing_status = 'completed') AS completed,
       count(*) FILTER (WHERE a.headline IS NOT NULL) AS with_headline,
       count(*) FILTER (WHERE a.why_it_matters IS NOT NULL) AS with_why_it_matters,
       count(*) FILTER (WHERE a.summary IS NOT NULL) AS with_summary,
       count(*) FILTER (WHERE a.ai_generated_at IS NOT NULL) AS with_ai_generated_at,
       count(*) FILTER (WHERE a.ai_rewrite_version IS NOT NULL) AS with_rewrite_version
  FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id
 WHERE m.external_id ~ '^[0-9]+$' GROUP BY 1 ORDER BY 1;

\echo -- B. the same items by processing_status, with those that have no video time and an agenda-<clip>-<n> id
SELECT extract(year FROM m.meeting_date)::int AS year, a.processing_status::text AS status, count(*) AS items,
       count(*) FILTER (WHERE a.video_timestamp_seconds IS NULL) AS no_video_time,
       count(*) FILTER (WHERE a.external_id LIKE 'agenda-%') AS agenda_id
  FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id
 WHERE m.external_id ~ '^[0-9]+$' GROUP BY 1, 2 ORDER BY 1, 2;

\echo -- C. meetings by year: visited by the daily matcher (a waiting vote), holding an active provisional link, and re-parsed by it (both, and minutes adopted)
WITH w AS (SELECT DISTINCT v.meeting_id FROM votes v
            WHERE v.minutes_reader IS NULL AND v.no_item_reason IS NULL
              AND NOT EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)),
     p AS (SELECT DISTINCT v.meeting_id FROM vote_agenda_items l JOIN votes v ON v.id = l.vote_id
            WHERE l.provisional AND l.is_active AND NOT l.is_manual)
SELECT extract(year FROM m.meeting_date)::int AS year,
       count(*) FILTER (WHERE m.id IN (SELECT meeting_id FROM w)) AS visited_daily,
       count(*) FILTER (WHERE m.id IN (SELECT meeting_id FROM p)) AS with_provisional_link,
       count(*) FILTER (WHERE m.id IN (SELECT meeting_id FROM w) AND m.id IN (SELECT meeting_id FROM p)
                          AND m.minutes_adopted_at IS NOT NULL) AS reparsed_daily
  FROM meetings m GROUP BY 1 ORDER BY 1;

\echo -- D. votes by year and source (a video vote is what the timestamp rule reads)
SELECT extract(year FROM m.meeting_date)::int AS year, v.source, count(*) AS votes
  FROM votes v JOIN meetings m ON m.id = v.meeting_id GROUP BY 1, 2 ORDER BY 1, 2;
