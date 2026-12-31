#!/bin/bash
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
echo "== archived meetings with no stored item, and their votes, by year and type (counts)"
psql "$DATABASE_URL" -At -c "with x as (select m.id, extract(year from m.meeting_date)::int yr, m.meeting_type, m.agenda_url is not null as agenda, (select count(*) from votes v where v.meeting_id=m.id) votes from meetings m where m.external_id ~ '^[0-9]+$' and not exists (select 1 from agenda_items ai where ai.meeting_id=m.id)) select yr, meeting_type, count(*) as meetings_no_items, count(*) filter (where agenda) as with_agenda_link, count(*) filter (where votes>0) as with_votes, sum(votes) as votes from x group by 1,2 order by 1,2"
echo "== council meetings by year: all, with an agenda link"
psql "$DATABASE_URL" -At -c "select extract(year from meeting_date)::int, count(*), count(*) filter (where agenda_url is not null) from meetings where meeting_type='council' and external_id ~ '^[0-9]+$' group by 1 order by 1"
echo "== sizes now"
psql "$DATABASE_URL" -At -c "select pg_database_size(current_database()), pg_total_relation_size('agenda_items'), (select sum(octet_length(description)) from agenda_items), (select sum(octet_length(title)) from agenda_items)"
