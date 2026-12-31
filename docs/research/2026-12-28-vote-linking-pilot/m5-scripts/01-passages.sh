#!/bin/bash
# reads only: the passages of the stored minutes votes of the three years, in a session that may not write. Writes
# $RUN/out/passages-tuning.jsonl and passages-held.jsonl; the held file is counted and never opened.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m5-scripts/guard.sh
date -u +%FT%TZ
echo "== the copy before: rows, and a hash of every vote, link and meeting"
state() { psql "$DATABASE_URL" -At -c "SELECT 'votes', count(*), md5(string_agg(md5(v::text), '' ORDER BY v.id)) FROM votes v UNION ALL SELECT 'vote_agenda_items', count(*), md5(string_agg(md5(l::text), '' ORDER BY l.id)) FROM vote_agenda_items l UNION ALL SELECT 'meetings', count(*), md5(string_agg(md5(m::text), '' ORDER BY m.id)) FROM meetings m UNION ALL SELECT 'agenda_items', count(*), md5(string_agg(md5(a::text), '' ORDER BY a.id)) FROM agenda_items a UNION ALL SELECT 'member_votes', count(*), md5(string_agg(md5(mv::text), '' ORDER BY mv.id)) FROM member_votes mv"; }
state > "$RUN/out/m5-state-before.txt"; cat "$RUN/out/m5-state-before.txt"
echo "== passages"
venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out"; echo "exit=$?"
echo "== the copy after: the same rows and hashes"
state > "$RUN/out/m5-state-after.txt"; cmp "$RUN/out/m5-state-before.txt" "$RUN/out/m5-state-after.txt" && echo "the copy is as it was"
echo "== lines"
wc -l "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl"
echo "== the acceptance's line: lines of the tuning file whose class is tuning"
grep -c '"class": "tuning"' "$RUN/out/passages-tuning.jsonl"
echo "== classes, counted, both files"
jq -r '.class' "$RUN/out/passages-tuning.jsonl" | sort | uniq -c
jq -r '.class' "$RUN/out/passages-held.jsonl" | sort | uniq -c
echo "== a second run writes the same bytes"
sha256sum "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl" > "$RUN/out/m5-passages.sha256"; cat "$RUN/out/m5-passages.sha256"
venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out" > /dev/null; echo "exit=$?"
sha256sum -c "$RUN/out/m5-passages.sha256"
date -u +%FT%TZ
