-- Birmingham: checks made against a second review of the plan: storage headroom, link columns and triggers, hidden links by kind, items with several one-to-one votes, unanimous-consent motions with a nay, agenda order among the cleaner links, and what one passage of the stored minutes texts holds.
-- Read-only; run with PGOPTIONS='-c default_transaction_read_only=on'.
show transaction_read_only;
select now() at time zone 'utc' as run_at_utc;

\echo == database and table sizes
SELECT pg_size_pretty(pg_database_size(current_database())) AS database;
SELECT relname, pg_size_pretty(pg_total_relation_size(c.oid)) AS total FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r' ORDER BY pg_total_relation_size(c.oid) DESC LIMIT 12;
\echo == vote_agenda_items columns; triggers on agenda_items
SELECT string_agg(column_name, ', ' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_name='vote_agenda_items';
SELECT tgname, pg_get_triggerdef(oid) FROM pg_trigger WHERE tgrelid IN ('agenda_items'::regclass, 'vote_agenda_items'::regclass, 'votes'::regclass) AND NOT tgisinternal;
\echo == hidden links by kind
SELECT vai.association_type, vai.match_method, count(*) FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham' AND NOT vai.is_active GROUP BY 1,2 ORDER BY 3 DESC;
\echo == section and data_quality on items
SELECT count(*) FILTER (WHERE ai.section IS NOT NULL AND ai.section <> '') AS has_section, count(*) AS items, count(*) FILTER (WHERE coalesce(ai.description,'')='' AND ai.title !~* 'item\s+[0-9]') AS no_marker_no_description
FROM agenda_items ai JOIN meetings m ON m.id=ai.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham';
\echo == items by number of active one-to-one votes
WITH c AS (SELECT vai.agenda_item_id, count(*) AS n FROM vote_agenda_items vai JOIN votes v ON v.id=vai.vote_id JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham' AND vai.is_active AND vai.association_type='explicit' GROUP BY 1)
SELECT least(n, 5) AS votes_on_item, count(*) AS items FROM c GROUP BY 1 ORDER BY 1;
\echo == motions for unanimous consent with a nay, by stored result
WITH v AS (SELECT v.result, v.nays, lower(regexp_replace(right(left(v.raw_text, greatest(length(v.raw_text)-200,0)), 600), '\s+', ' ', 'g')) AS tail FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham' AND v.source='minutes_text')
SELECT result, count(*) FROM v WHERE tail ~ 'unanimous consent be granted' AND tail !~ 'declared the motion to give unanimous consent' AND nays > 0 GROUP BY 1;
\echo == agenda order among one-to-one links that do not point at a heading
WITH lv AS (
  SELECT v.id, v.meeting_id, (SELECT min(vai.agenda_item_id) FROM vote_agenda_items vai JOIN agenda_items ai ON ai.id=vai.agenda_item_id WHERE vai.vote_id=v.id AND vai.is_active AND vai.association_type='explicit' AND vai.match_method IN ('resolution_number','structured_fact') AND (ai.title ~* 'item\s+[0-9]' OR coalesce(ai.description,'')<>'')) AS item_id
  FROM votes v JOIN meetings m ON m.id=v.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id WHERE mu.slug='birmingham' AND v.source='minutes_text'),
x AS (SELECT *, lag(item_id) OVER (PARTITION BY meeting_id ORDER BY id) AS prev_item FROM lv)
SELECT count(*) AS pairs, count(*) FILTER (WHERE item_id = prev_item) AS same_item, count(*) FILTER (WHERE item_id > prev_item) AS later_item, count(*) FILTER (WHERE item_id < prev_item) AS earlier_item FROM x WHERE item_id IS NOT NULL AND prev_item IS NOT NULL;
\echo == passages in the 44 stored minutes texts: documents opened between one tally and the next
WITH seg AS (
  SELECT mt.meeting_id, s.ord, s.seg FROM minutes_texts mt JOIN meetings m ON m.id=mt.meeting_id JOIN municipalities mu ON mu.id=m.municipality_id,
       LATERAL regexp_split_to_table(mt.text, 'Nays:') WITH ORDINALITY AS s(seg, ord) WHERE mu.slug='birmingham'),
c AS (SELECT length(seg) AS len, regexp_count(seg, 'introduced by Council', 1, 'i') AS opens, seg ~* 'consent agenda matters' AS consent,
             regexp_count(seg, '(referred to the|was withdrawn|were withdrawn|held over|was deferred|voice vote|without objection)', 1, 'i') AS other_dispositions FROM seg WHERE seg ~ 'Ayes:')
SELECT CASE WHEN consent THEN 'consent block' WHEN opens = 0 THEN 'no document opened (motion only)' WHEN opens = 1 THEN 'one document opened' ELSE 'two or more documents opened' END AS passage,
       count(*) AS passages, round(avg(len)) AS avg_chars, count(*) FILTER (WHERE other_dispositions > 0) AS mentions_referral_withdrawal_or_deferral
FROM c GROUP BY 1 ORDER BY 2 DESC;
