#!/bin/bash
# WRITES the copy: marks the 2 votes the dry run named; then the check
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
date -u +%FT%TZ
RUL=docs/runbooks/birmingham-votes-no-item.md
echo "== no-item, dry run held to 2"
venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings $RUL --expect 2 --save "$RUN/out/no-item-saved.json" 2>&1 | grep -v 'no such vote'; rc=${PIPESTATUS[0]}; echo "exit=$rc"
[ $rc -eq 0 ] || exit 1
echo "== no-item --yes"
venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings $RUL --expect 2 --save "$RUN/out/no-item-saved.json" --yes 2>&1 | grep -v 'no such vote'; rc=${PIPESTATUS[0]}; echo "exit=$rc"
[ $rc -eq 0 ] || exit 1
jq -r '"saved marked=\(.marked|length) ids=\(.marked|map(.id)|join(","))"' "$RUN/out/no-item-saved.json"
echo "== no-item --yes, a second time"
venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings $RUL --expect 2 --save "$RUN/out/no-item-saved.json" --yes 2>&1 | grep -v 'no such vote'; echo "exit=${PIPESTATUS[0]}"
echo "== check after the hide"
venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year; echo "exit=$?"
echo "== the hidden and the marked, by year"
psql "$DATABASE_URL" -At -c "select extract(year from m.meeting_date)::int, count(*) filter (where not l.is_active and l.deactivated_reason='heading') as hidden, count(*) filter (where l.is_manual) as manual, count(*) filter (where l.is_active) as active, count(*) from vote_agenda_items l join votes v on v.id=l.vote_id join meetings m on m.id=v.meeting_id group by 1 order by 1"
psql "$DATABASE_URL" -At -c "select extract(year from m.meeting_date)::int, v.id, v.no_item_reason from votes v join meetings m on m.id=v.meeting_id where v.no_item_reason is not null order by 1"
date -u +%FT%TZ
