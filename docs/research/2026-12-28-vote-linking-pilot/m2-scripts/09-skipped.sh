#!/bin/bash
# reads only: the skipped meetings of class tuning (465, 972, 1551, 1557 no marker; 985, 988 no stored items)
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
for c in 465 972 1551 1557 985 988; do
  echo "== clip $c class=$(venv/bin/python -c "from docket.services.pilot_snapshot import meeting_class; print(meeting_class('$c'))") pdf bytes=$(stat -c %s "$RUN/agendas/$c.pdf") text chars=$(wc -m < "$RUN/agendas/$c.txt") lines=$(wc -l < "$RUN/agendas/$c.txt") 'ITEM <n>' markers=$(grep -cE 'ITEM +[0-9]+' "$RUN/agendas/$c.txt") parsed items=$(venv/bin/python -c "from docket.analysis.agenda_parser import parse_agenda; print(len(parse_agenda(open('$RUN/agendas/$c.txt').read())))")"
  head -c 420 "$RUN/agendas/$c.txt" | tr '\n' '|' ; echo
  psql "$DATABASE_URL" -At -c "select m.meeting_date, m.meeting_type, m.title, (select count(*) from agenda_items ai where ai.meeting_id=m.id) items, (select count(*) from votes v where v.meeting_id=m.id) votes, (select string_agg(left(replace(ai.title, E'\n', ' / '), 60), ' ;; ' order by ai.id) from agenda_items ai where ai.meeting_id=m.id) from meetings m where m.external_id='$c'"
done
echo "== meetings with votes and no stored item, by year and class (counts)"
psql "$DATABASE_URL" -At -c "select extract(year from m.meeting_date)::int, m.meeting_type, count(*) filter (where not exists (select 1 from agenda_items ai where ai.meeting_id=m.id)) no_items, count(*) filter (where not exists (select 1 from agenda_items ai where ai.meeting_id=m.id) and exists (select 1 from votes v where v.meeting_id=m.id)) no_items_with_votes, (select count(*) from votes v join meetings m2 on m2.id=v.meeting_id where extract(year from m2.meeting_date)=extract(year from m.meeting_date) and m2.meeting_type=m.meeting_type and not exists (select 1 from agenda_items ai where ai.meeting_id=m2.id)) votes_there from meetings m where m.external_id ~ '^[0-9]+$' group by 1,2 order by 1,2"
