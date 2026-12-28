#!/bin/bash
# reads only: the item file of the three years, in a session that may not write. Writes $RUN/out/items-tuning.jsonl and
# items-held.jsonl; the held file is counted and never opened.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/agendas" --out-dir "$RUN/out"; echo "exit=$?"
echo "== lines"
wc -l "$RUN/out/items-tuning.jsonl" "$RUN/out/items-held.jsonl"
echo "== headings in the tuning file (the plan's jq line; expected 0)"
jq -r 'select(.marker == null and (.description // "" | test("\\S") | not)) | .item_id' "$RUN/out/items-tuning.jsonl" | wc -l
echo "== headings in the held file, the same line, a count alone"
jq -r 'select(.marker == null and (.description // "" | test("\\S") | not)) | .item_id' "$RUN/out/items-held.jsonl" | wc -l
echo "== classes, counted"
jq -r '.class' "$RUN/out/items-tuning.jsonl" | sort | uniq -c
jq -r '.class' "$RUN/out/items-held.jsonl" | sort | uniq -c
echo "== a second run writes the same bytes"
sha256sum "$RUN/out/items-tuning.jsonl" "$RUN/out/items-held.jsonl" > "$RUN/out/m3-items.sha256"; cat "$RUN/out/m3-items.sha256"
venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/agendas" --out-dir "$RUN/out" > /dev/null; echo "exit=$?"
sha256sum -c "$RUN/out/m3-items.sha256"
echo "== counts by year and class, both files (numbers alone)"
jq -r '[.meeting_date[0:4], .class, (if (.description // "" | test("\\S")) then "full" else "no text" end), (if .section == null then "no section" else "section" end)] | @tsv' "$RUN/out/items-tuning.jsonl" "$RUN/out/items-held.jsonl" | sort | uniq -c
date -u +%FT%TZ
