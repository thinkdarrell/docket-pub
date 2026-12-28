-- Birmingham: the votes with no active link to an agenda item, sorted by the wording just before the tally.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

WITH allv AS (
  SELECT v.id, v.meeting_id, extract(year from m.meeting_date)::int AS yr, v.source, v.resolution_number,
         lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail,
         lower(coalesce(v.raw_text,'')) AS txt,
         EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) AS linked,
         lag(EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active)) OVER (PARTITION BY v.meeting_id ORDER BY v.id) AS prev_linked,
         lead(EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active)) OVER (PARTITION BY v.meeting_id ORDER BY v.id) AS next_linked,
         (SELECT count(*) FROM agenda_items ai WHERE ai.meeting_id=v.meeting_id) AS n_items
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham'
), c AS (
  SELECT *, CASE
    WHEN n_items = 0 THEN 'a meeting has no agenda items'
    WHEN tail ~ 'declared the motion to give unanimous consent' THEN 'b 2nd of pair: adopt after unanimous consent granted'
    WHEN tail ~ 'unanimous consent be granted' THEN 'c 1st of pair: motion to grant unanimous consent'
    WHEN tail ~ 'unanimous consent for its immediate consideration' THEN 'd adopt, unanimous consent noted inline'
    WHEN tail ~ '(be deferred|to defer|be delayed|substitute motion|be amended|to amend|be referred|be tabled|to table|reconsider|be withdrawn|as amended|original motion)' THEN 'e defer / amend / substitute / refer motion'
    WHEN tail ~ '(minutes|adjourn|recess|suspend|executive session|agenda be)' THEN 'f minutes / adjourn / agenda / rules'
    WHEN tail ~ '(moved its adoption|be adopted|be approved|moved (their|the) adoption)' THEN 'g plain adoption motion'
    ELSE 'h other' END AS bucket FROM allv WHERE NOT linked)
SELECT bucket, count(*) AS votes,
       count(*) FILTER (WHERE yr<=2015) AS y08_15, count(*) FILTER (WHERE yr BETWEEN 2016 AND 2023) AS y16_23, count(*) FILTER (WHERE yr>=2024) AS y24_26,
       count(*) FILTER (WHERE resolution_number IS NOT NULL) AS has_num,
       count(*) FILTER (WHERE prev_linked) AS prev_vote_linked,
       count(*) FILTER (WHERE next_linked) AS next_vote_linked,
       count(*) FILTER (WHERE txt ~ 'at the recommendation of') AS honorary
FROM c GROUP BY ROLLUP(bucket) ORDER BY bucket NULLS LAST;
-- how do the same motion shapes fare among LINKED votes (for rate by shape)
WITH allv AS (
  SELECT lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail,
         EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.vote_id=v.id AND vai.is_active) AS linked
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text' AND EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id=v.meeting_id))
SELECT CASE WHEN tail ~ 'declared the motion to give unanimous consent' THEN 'b 2nd of pair'
            WHEN tail ~ 'unanimous consent be granted' THEN 'c 1st of pair'
            WHEN tail ~ 'unanimous consent for its immediate consideration' THEN 'd inline uc'
            ELSE 'everything else' END AS shape,
       count(*) AS votes, count(*) FILTER (WHERE linked) AS linked, round(100.0*count(*) FILTER (WHERE linked)/count(*),1) AS pct
FROM allv GROUP BY 1 ORDER BY 1;
