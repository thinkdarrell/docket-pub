-- Birmingham: what text each side of the vote-to-item match holds: item text by era, the vote text window, links of every kind that point at headings, and the full minutes text stored.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

\echo == item text by era
WITH i AS (
  SELECT CASE WHEN m.meeting_date >= '2024-01-01' THEN '2024-26' WHEN m.meeting_date >= '2016-01-01' THEN '2016-23' ELSE '2008-15' END AS era,
         ai.title, coalesce(ai.description,'') AS d,
         ai.title ~* '^\s*(roll call|pledge of allegiance|invocation|request(s)? from the public|communications? from|old and new business|presentations?\s*$|consideration of consent|approval of (the )?consent|approval of (the )?minutes|minutes not ready|call to order|adjourn|public hearing[s]?\s*$|consent agenda\s*$|proclamations?|announcements?|introduction and first reading)' AS heading,
         ai.title ~ '^\s*(CONSENT|ADDENDUM|PERMANENT|P)?\s*(\(ph\))?\s*(ADDENDUM\s+)?ITEM\s+[0-9]+[A-Z]?\.\s*$' AS marker_only
  FROM agenda_items ai JOIN meetings m ON m.id=ai.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham')
SELECT era, count(*) AS items, count(*) FILTER (WHERE heading) AS headings, count(*) FILTER (WHERE marker_only) AS marker_no_text,
       count(*) FILTER (WHERE NOT heading AND NOT marker_only AND length(title) BETWEEN 240 AND 260 AND d = '') AS title_cut_no_description,
       count(*) FILTER (WHERE d <> '') AS has_description,
       round(avg(length(title)) FILTER (WHERE NOT heading)) AS avg_title_chars,
       round(avg(length(d)) FILTER (WHERE d <> '')) AS avg_description_chars,
       max(length(d)) AS max_description_chars
FROM i GROUP BY 1 ORDER BY 1;
\echo == vote text window by era (minutes votes)
WITH v AS (
  SELECT CASE WHEN m.meeting_date >= '2024-01-01' THEN '2024-26' WHEN m.meeting_date >= '2016-01-01' THEN '2016-23' ELSE '2008-15' END AS era,
         v.raw_text, left(v.raw_text, greatest(length(v.raw_text)-200,0)) AS pre, v.caption, v.motion_text, v.match_context
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text')
SELECT era, count(*) AS votes,
       count(*) FILTER (WHERE raw_text IS NULL OR raw_text = '') AS no_raw_text,
       count(*) FILTER (WHERE (length(pre) - length(replace(pre, 'Ayes:', ''))) / 5 >= 2) AS window_holds_an_earlier_tally,
       count(*) FILTER (WHERE pre ~* '(was|were) introduced by|RESOLUTION NO\.|ORDINANCE NO\.') AS window_shows_a_start,
       count(*) FILTER (WHERE (length(pre) - length(replace(pre, 'Ayes:', ''))) / 5 < 2 AND pre !~* '(was|were) introduced by|RESOLUTION NO\.|ORDINANCE NO\.') AS window_is_mid_document_only,
       count(*) FILTER (WHERE caption IS NOT NULL) AS has_caption, count(*) FILTER (WHERE motion_text IS NOT NULL) AS has_motion_text,
       round(avg(length(raw_text))) AS avg_raw_chars
FROM v GROUP BY 1 ORDER BY 1;
\echo == other link kinds that point at headings
SELECT vai.association_type, v.source, count(*) AS active_links,
       count(*) FILTER (WHERE ai.title ~* '^\s*(roll call|pledge of allegiance|invocation|request(s)? from the public|communications? from|old and new business|presentations?\s*$|consideration of consent|approval of (the )?consent|approval of (the )?minutes|call to order|adjourn)') AS to_heading,
       count(*) FILTER (WHERE ai.is_consent) AS to_item_flagged_consent
FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN agenda_items ai ON ai.id=vai.agenda_item_id JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
WHERE mu.slug='birmingham' AND vai.is_active GROUP BY 1,2 ORDER BY 3 DESC;
\echo == headings flagged as consent items, and consent items per meeting
SELECT count(*) FILTER (WHERE ai.is_consent AND ai.title ~* '^\s*(roll call|pledge of allegiance|invocation|request(s)? from the public|communications? from|old and new business|presentations?\s*$|consideration of consent|approval of (the )?consent)') AS headings_flagged_consent,
       count(*) FILTER (WHERE ai.is_consent) AS consent_items, count(*) FILTER (WHERE ai.title ~* '^\s*CONSENT' AND NOT ai.is_consent) AS titled_consent_not_flagged,
       count(*) FILTER (WHERE ai.is_consent AND ai.title !~* 'consent') AS flagged_without_consent_in_title
FROM agenda_items ai JOIN meetings m ON m.id=ai.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham';
\echo == full minutes text held, Birmingham
SELECT CASE WHEN m.meeting_date >= '2024-01-01' THEN '2024-26' WHEN m.meeting_date >= '2016-01-01' THEN '2016-23' ELSE '2008-15' END AS era,
       count(DISTINCT m.id) FILTER (WHERE EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id=m.id AND v.source='minutes_text')) AS meetings_with_minutes_votes,
       count(DISTINCT mt.meeting_id) AS meetings_with_full_text, round(avg(length(mt.text))) AS avg_chars
FROM meetings m JOIN municipalities mu ON mu.id=m.municipality_id LEFT JOIN minutes_texts mt ON mt.meeting_id=m.id
WHERE mu.slug='birmingham' GROUP BY 1 ORDER BY 1;
\echo == how long is the own passage of a vote (previous tally to its own tally), against the 1,500 characters the matcher sees
WITH s AS (
  SELECT v.id, mt.text, strpos(mt.text, substr(v.raw_text, length(v.raw_text) - 420, 160)) AS pos
  FROM votes v JOIN minutes_texts mt ON mt.meeting_id=v.meeting_id JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id
  WHERE mu.slug='birmingham' AND v.source='minutes_text' AND length(v.raw_text) > 600
  ORDER BY md5(v.id::text) LIMIT 1500),
p AS (
  SELECT id, pos, CASE WHEN pos > 0 THEN length(left(text, pos)) - length(regexp_replace(left(text, pos), '^.*Nays:', '', 's')) END AS prev_tally_end FROM s),
q AS (SELECT id, pos, pos - coalesce(prev_tally_end, 0) AS own_chars FROM p WHERE pos > 0)
SELECT (SELECT count(*) FROM s) AS sampled, count(*) AS located_in_full_text,
       count(*) FILTER (WHERE own_chars < 600) AS own_under_600, count(*) FILTER (WHERE own_chars BETWEEN 600 AND 1500) AS own_600_to_1500,
       count(*) FILTER (WHERE own_chars BETWEEN 1501 AND 5000) AS own_1500_to_5000, count(*) FILTER (WHERE own_chars > 5000) AS own_over_5000,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY own_chars) AS median_own_chars
FROM q;
