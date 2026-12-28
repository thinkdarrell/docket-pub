#!/bin/bash
# WRITES the copy: the agenda apply of the years whose dry run ended exit=0 (2022 and 2010), each twice.
# Undo: the old values of every changed row are in $RUN/out/agenda-plan-<year>.jsonl; the whole copy before is $RUN/out/copy-after-hide.dump.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
date -u +%FT%TZ
for y in 2022 2010; do
  [ "$(tail -1 "$R/agenda-dry-run-$y.txt")" = "exit=0" ] || { echo "$y: dry run did not end exit=0"; exit 1; }
  [ -s "$RUN/out/agenda-plan-$y.jsonl" ] || exit 1
  [ -e "$RUN/out/agenda-applied-$y.jsonl" ] && { echo "applied file exists"; exit 1; }
  venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --applied "$RUN/out/agenda-applied-$y.jsonl" --yes > "$R/agenda-apply-$y.txt" 2> "$RUN/out/agenda-apply-$y.stderr"; echo "exit=$?" >> "$R/agenda-apply-$y.txt"
  echo "== $y first apply"; grep -v ' clip [0-9]* updated=' "$R/agenda-apply-$y.txt" | tail -8; grep -c ' updated=' "$R/agenda-apply-$y.txt"; wc -c "$RUN/out/agenda-apply-$y.stderr"; wc -l "$RUN/out/agenda-applied-$y.jsonl"
  venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --applied "$RUN/out/agenda-applied-$y-second.jsonl" --yes > "$R/agenda-apply-$y-second.txt" 2> "$RUN/out/agenda-apply-$y-second.stderr"; echo "exit=$?" >> "$R/agenda-apply-$y-second.txt"
  echo "== $y second apply"; cat "$R/agenda-apply-$y-second.txt"; ls -l "$RUN/out/agenda-applied-$y-second.jsonl" 2>&1
done
date -u +%FT%TZ
