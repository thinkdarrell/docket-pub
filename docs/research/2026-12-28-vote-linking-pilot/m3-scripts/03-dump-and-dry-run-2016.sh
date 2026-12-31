#!/bin/bash
# reads only: a dump of the copy before M3 writes anything, then the dry run of 2016 with the mend, in a session that may not write.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
[ -e "$RUN/out/copy-before-m3.dump" ] && { echo "the dump exists"; exit 1; }
pg_dump -Fc -f "$RUN/out/copy-before-m3.dump" "$DATABASE_URL"; echo "pg_dump exit=$?"; sha256sum "$RUN/out/copy-before-m3.dump"; ls -l "$RUN/out/copy-before-m3.dump"
y=2016
venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --out "$RUN/out/agenda-plan-$y-with-the-mend.jsonl" > "$R/agenda-dry-run-$y-with-the-mend.txt" 2> "$RUN/out/agenda-dry-run-$y-with-the-mend.stderr"; echo "exit=$?" >> "$R/agenda-dry-run-$y-with-the-mend.txt"
echo "== $y with the mend"; cat "$R/agenda-dry-run-$y-with-the-mend.txt"; wc -c "$RUN/out/agenda-dry-run-$y-with-the-mend.stderr" "$RUN/out/agenda-plan-$y-with-the-mend.jsonl"
echo "== $y, M2's"; cat "$R/agenda-dry-run-$y.txt"
date -u +%FT%TZ
