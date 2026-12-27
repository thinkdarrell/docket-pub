-- Birmingham: agenda items with an active vote link, and votes with one, by year.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

WITH items AS (
  SELECT ai.id, extract(year from m.meeting_date)::int AS yr,
         EXISTS (SELECT 1 FROM vote_agenda_items vai
                 WHERE vai.agenda_item_id = ai.id AND vai.is_active) AS has_vote
  FROM agenda_items ai
  JOIN meetings m ON m.id = ai.meeting_id
  JOIN municipalities mu ON mu.id = m.municipality_id
  WHERE mu.slug = 'birmingham')
SELECT coalesce(yr::text, 'all') AS year, count(*) AS items,
       count(*) FILTER (WHERE has_vote) AS items_with_vote,
       round(100.0 * count(*) FILTER (WHERE has_vote) / count(*), 1) AS pct
FROM items GROUP BY ROLLUP(yr) ORDER BY yr NULLS LAST;

WITH v AS (
  SELECT v.id, extract(year from m.meeting_date)::int AS yr,
         EXISTS (SELECT 1 FROM vote_agenda_items vai
                 WHERE vai.vote_id = v.id AND vai.is_active) AS linked
  FROM votes v
  JOIN meetings m ON m.id = v.meeting_id
  JOIN municipalities mu ON mu.id = m.municipality_id
  WHERE mu.slug = 'birmingham')
SELECT coalesce(yr::text, 'all') AS year, count(*) AS votes,
       count(*) FILTER (WHERE linked) AS votes_linked_to_item,
       round(100.0 * count(*) FILTER (WHERE linked) / count(*), 1) AS pct
FROM v GROUP BY ROLLUP(yr) ORDER BY yr NULLS LAST;
