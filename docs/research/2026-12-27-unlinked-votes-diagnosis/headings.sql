-- Birmingham: active one-to-one links from minutes votes that point at an agenda heading (Roll Call, Pledge of Allegiance, ...) and not at an item.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

WITH l AS (
  SELECT vai.match_method, extract(year from m.meeting_date)::int AS yr, ai.title,
         (ai.title ~* '^\s*(roll call|pledge of allegiance|invocation|request(s)? from the public|communications? from|old and new business|presentations?|consideration of consent|approval of the consent|approval of (the )?minutes|minutes not ready|call to order|adjourn|public hearing[s]?\s*$|consent agenda\s*$|proclamations?|announcements?|introduction and first reading)') AS header_item,
         (ai.title ~ '^\s*(CONSENT|ADDENDUM|PERMANENT|P)?\s*(\(ph\))?\s*(ADDENDUM\s+)?ITEM\s+[0-9]+[A-Z]?\.\s*$') AS empty_title
  FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN agenda_items ai ON ai.id=vai.agenda_item_id
  JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND vai.is_active AND vai.association_type='explicit' AND v.source='minutes_text')
SELECT match_method, count(*) AS links, count(*) FILTER (WHERE header_item) AS to_header_item,
       round(100.0*count(*) FILTER (WHERE header_item)/count(*),1) AS pct_header,
       count(*) FILTER (WHERE empty_title) AS to_item_with_no_title_text,
       count(*) FILTER (WHERE header_item AND yr>=2024) AS header_2024_26
FROM l GROUP BY ROLLUP(match_method) ORDER BY 2 DESC;
WITH l AS (
  SELECT vai.match_method, upper(regexp_replace(left(ai.title, 34), '\s+', ' ', 'g')) AS t
  FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN agenda_items ai ON ai.id=vai.agenda_item_id
  JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND vai.is_active AND vai.association_type='explicit' AND v.source='minutes_text'
    AND ai.title !~* 'item\s+[0-9]' AND m.meeting_date < '2024-01-01')
SELECT t AS title_start_of_items_without_an_item_marker_pre2024, count(*) FROM l GROUP BY 1 ORDER BY 2 DESC LIMIT 25;
