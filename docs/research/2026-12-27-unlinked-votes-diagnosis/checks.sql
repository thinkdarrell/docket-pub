-- Birmingham: checks made while reviewing the plan (vote order, pair outcomes, meetings without items, hidden links, agenda links by year).
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

\echo == order: do consecutive linked minutes votes point at items in agenda order?
WITH lv AS (
  SELECT v.id, v.meeting_id, (SELECT min(vai.agenda_item_id) FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active AND vai.association_type='explicit') AS item_id
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text'),
x AS (SELECT *, lag(item_id) OVER (PARTITION BY meeting_id ORDER BY id) AS prev_item FROM lv)
SELECT count(*) AS consecutive_linked_pairs,
       count(*) FILTER (WHERE item_id = prev_item) AS same_item,
       count(*) FILTER (WHERE item_id > prev_item) AS later_item,
       count(*) FILTER (WHERE item_id < prev_item) AS earlier_item
FROM x WHERE item_id IS NOT NULL AND prev_item IS NOT NULL;

\echo == unlinked votes fenced by linked neighbours: how many unvoted items sit between the items of its neighbours?
WITH lv AS (
  SELECT v.id, v.meeting_id,
         EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) AS linked,
         (SELECT min(vai.agenda_item_id) FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active AND vai.association_type='explicit') AS item_id
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text'),
x AS (SELECT *, lag(item_id) OVER w AS p, lead(item_id) OVER w AS n FROM lv WINDOW w AS (PARTITION BY meeting_id ORDER BY id)),
y AS (SELECT x.id, (SELECT count(*) FROM agenda_items ai WHERE ai.meeting_id=x.meeting_id AND ai.id > x.p AND ai.id < x.n
                     AND NOT ai.is_consent AND NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id=ai.id AND vai.is_active)) AS between_unvoted
      FROM x WHERE NOT linked AND p IS NOT NULL AND n IS NOT NULL AND n > p)
SELECT CASE WHEN between_unvoted=0 THEN '0' WHEN between_unvoted=1 THEN '1 (single candidate)' WHEN between_unvoted<=3 THEN '2-3' ELSE '4+' END AS unvoted_items_between, count(*) AS votes
FROM y GROUP BY 1 ORDER BY 1;

\echo == result of the first vote in unanimous-consent pairs
WITH allv AS (
  SELECT v.id, v.meeting_id, v.result, v.nays,
         lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text'),
s AS (SELECT *, tail ~ 'unanimous consent be granted' AND tail !~ 'declared the motion to give unanimous consent' AS first,
             lead(tail ~ 'declared the motion to give unanimous consent') OVER (PARTITION BY meeting_id ORDER BY id) AS next_second FROM allv)
SELECT next_second AS followed_by_adoption_vote, result, (nays > 0) AS any_nays, count(*) FROM s WHERE first GROUP BY 1,2,3 ORDER BY 1,2,3;

\echo == the meetings with votes but no agenda items
SELECT m.meeting_type, extract(year from m.meeting_date)::int/5*5 AS from_year, count(DISTINCT m.id) AS meetings,
       count(DISTINCT m.id) FILTER (WHERE m.agenda_url IS NOT NULL) AS with_agenda_url, count(v.id) AS votes
FROM meetings m JOIN municipalities mu ON mu.id=m.municipality_id JOIN votes v ON v.meeting_id=m.id
WHERE mu.slug='birmingham' AND NOT EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id=m.id) GROUP BY 1,2 ORDER BY 1,2;

\echo == hidden links, and council meetings with an agenda url by era
SELECT count(*) FILTER (WHERE NOT vai.is_active) AS hidden_links, count(*) FILTER (WHERE vai.is_manual) AS manual_links, count(*) AS all_links
FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham';
SELECT extract(year from m.meeting_date)::int AS yr, count(*) AS council_meetings, count(*) FILTER (WHERE m.agenda_url IS NOT NULL) AS with_agenda_url
FROM meetings m JOIN municipalities mu ON mu.id=m.municipality_id
WHERE mu.slug='birmingham' AND m.meeting_type='council' AND m.external_id ~ '^[0-9]+$' AND m.meeting_date < '2024-01-01' GROUP BY 1 ORDER BY 1;
