-- Birmingham: unanimous-consent pairs by link state, link rate by era, and the items left to match to.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

WITH allv AS (
  SELECT v.id, v.meeting_id, extract(year from m.meeting_date)::int AS yr, v.resolution_number AS num,
         lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail,
         EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) AS linked
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text'
    AND EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id=v.meeting_id)
), s AS (
  SELECT *, CASE WHEN tail ~ 'declared the motion to give unanimous consent' THEN 'second'
                 WHEN tail ~ 'unanimous consent be granted' THEN 'first'
                 WHEN tail ~ '(be deferred|to defer|be delayed|substitute motion|be amended|to amend|be referred|be tabled|to table|reconsider|be withdrawn|as amended|original motion|minutes|adjourn|recess|suspend|executive session|agenda be)' THEN 'procedural'
                 ELSE 'plain' END AS shape FROM allv
), p AS (
  SELECT *, lag(shape) OVER w AS prev_shape, lag(linked) OVER w AS prev_linked,
            lead(shape) OVER w AS next_shape, lead(linked) OVER w AS next_linked
  FROM s WINDOW w AS (PARTITION BY meeting_id ORDER BY id))
SELECT 'pairs (first followed by second)' AS what, count(*) AS n FROM p WHERE shape='first' AND next_shape='second'
UNION ALL SELECT 'pair: both linked', count(*) FROM p WHERE shape='first' AND next_shape='second' AND linked AND next_linked
UNION ALL SELECT 'pair: only first linked (second can inherit)', count(*) FROM p WHERE shape='first' AND next_shape='second' AND linked AND NOT next_linked
UNION ALL SELECT 'pair: only second linked (first can inherit)', count(*) FROM p WHERE shape='first' AND next_shape='second' AND NOT linked AND next_linked
UNION ALL SELECT 'pair: neither linked', count(*) FROM p WHERE shape='first' AND next_shape='second' AND NOT linked AND NOT next_linked
UNION ALL SELECT 'pair: neither linked, first has a number', count(*) FROM p WHERE shape='first' AND next_shape='second' AND NOT linked AND NOT next_linked AND num IS NOT NULL
UNION ALL SELECT 'second with no first before it', count(*) FROM p WHERE shape='second' AND prev_shape IS DISTINCT FROM 'first'
UNION ALL SELECT 'first with no second after it', count(*) FROM p WHERE shape='first' AND next_shape IS DISTINCT FROM 'second';

WITH allv AS (
  SELECT CASE WHEN extract(year from m.meeting_date) >= 2024 THEN '2024-26 (full item text)' ELSE '2008-23 (titles cut)' END AS era,
         v.resolution_number IS NOT NULL AS has_num,
         lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail,
         EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) AS linked
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text'
    AND EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id=v.meeting_id))
SELECT era, CASE WHEN tail ~ 'unanimous consent' THEN 'unanimous-consent votes' ELSE 'all other votes' END AS shape,
       count(*) AS votes, count(*) FILTER (WHERE linked) AS linked, round(100.0*count(*) FILTER (WHERE linked)/count(*),1) AS pct
FROM allv GROUP BY 1,2 ORDER BY 1,2;

-- do meetings with unlinked plain votes have unvoted non-consent items left to match to?
WITH mv AS (
  SELECT v.meeting_id, count(*) AS unlinked_votes FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) GROUP BY 1),
mi AS (
  SELECT ai.meeting_id, count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id=ai.id AND vai.is_active)) AS unvoted_items,
         count(*) AS items FROM agenda_items ai GROUP BY 1)
SELECT count(*) AS meetings_with_unlinked_votes, sum(unlinked_votes) AS unlinked_votes,
       count(*) FILTER (WHERE coalesce(mi.items,0)=0) AS meetings_no_items,
       count(*) FILTER (WHERE mi.items>0 AND mi.unvoted_items=0) AS meetings_all_items_already_voted,
       sum(unlinked_votes) FILTER (WHERE mi.items>0 AND mi.unvoted_items=0) AS votes_in_those,
       round(avg(mi.unvoted_items) FILTER (WHERE mi.items>0),1) AS avg_unvoted_items_per_meeting
FROM mv LEFT JOIN mi USING (meeting_id);
