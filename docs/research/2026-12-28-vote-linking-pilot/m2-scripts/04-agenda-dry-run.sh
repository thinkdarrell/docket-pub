#!/bin/bash
# reads only: the agenda dry run of each year, in a session that may not write
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
mkdir -p "$R"
date -u +%FT%TZ
pg_dump -Fc -f "$RUN/out/copy-after-hide.dump" "$DATABASE_URL"; echo "pg_dump exit=$?"; sha256sum "$RUN/out/copy-after-hide.dump"
for y in 2022 2016 2010; do
  venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --out "$RUN/out/agenda-plan-$y.jsonl" > "$R/agenda-dry-run-$y.txt" 2> "$RUN/out/agenda-dry-run-$y.stderr"; echo "exit=$?" >> "$R/agenda-dry-run-$y.txt"
  echo "== $y"; cat "$R/agenda-dry-run-$y.txt"; wc -c "$RUN/out/agenda-dry-run-$y.stderr" "$RUN/out/agenda-plan-$y.jsonl"
done
date -u +%FT%TZ
