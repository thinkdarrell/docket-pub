#!/bin/bash
# WRITES the copy: the agenda apply of 2016, whose dry run with the mend ended exit=0, twice.
# Undo: the old values of every changed row are in $RUN/out/agenda-plan-2016-with-the-mend.jsonl; the whole copy before is $RUN/out/copy-before-m3.dump.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
date -u +%FT%TZ
y=2016
[ "$(tail -n 1 "$R/agenda-dry-run-$y-with-the-mend.txt")" = "exit=0" ] || { echo "$y: dry run did not end exit=0"; exit 1; }
[ -s "$RUN/out/agenda-plan-$y-with-the-mend.jsonl" ] || exit 1
[ -s "$RUN/out/copy-before-m3.dump" ] || { echo "no dump"; exit 1; }
[ -e "$RUN/out/agenda-applied-$y.jsonl" ] && { echo "applied file exists"; exit 1; }
venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --applied "$RUN/out/agenda-applied-$y.jsonl" --yes > "$R/agenda-apply-$y.txt" 2> "$RUN/out/agenda-apply-$y.stderr"; echo "exit=$?" >> "$R/agenda-apply-$y.txt"
echo "== $y first apply"; grep -v ' clip [0-9]* updated=' "$R/agenda-apply-$y.txt" | tail -n 8; grep -c ' updated=' "$R/agenda-apply-$y.txt"; wc -c "$RUN/out/agenda-apply-$y.stderr"; wc -l "$RUN/out/agenda-applied-$y.jsonl"
venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --applied "$RUN/out/agenda-applied-$y-second.jsonl" --yes > "$R/agenda-apply-$y-second.txt" 2> "$RUN/out/agenda-apply-$y-second.stderr"; echo "exit=$?" >> "$R/agenda-apply-$y-second.txt"
echo "== $y second apply"; cat "$R/agenda-apply-$y-second.txt"; ls -l "$RUN/out/agenda-applied-$y-second.jsonl" 2>&1
date -u +%FT%TZ
