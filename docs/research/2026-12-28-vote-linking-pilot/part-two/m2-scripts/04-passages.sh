#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M2. The passages of the copy's stored minutes
# votes, written again with the mended reader to $RUN/out2/ (never over a file of $RUN/out/).
# Reads only: the plan's guard lines first, in a session that may not write, and a hash of
# every row of the five tables before and after. The held file is written and counted by
# program and never printed. The five state rows are sorted: the UNION ALL gives them in no fixed order. Run from the worktree root: bash <this file>
set -u
cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot || exit 1
export RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
unset DATABASE_URL
DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
case "$DATABASE_URL" in */docket_pilot_*) export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
export PGOPTIONS='-c default_transaction_read_only=on'
echo "guard passed: $(psql "$DATABASE_URL" -At -c "select current_database()")"
date -u +%FT%TZ
mkdir -p "$RUN/out2"
state() { psql "$DATABASE_URL" -At -c "SELECT 'votes', count(*), md5(string_agg(md5(v::text), '' ORDER BY v.id)) FROM votes v UNION ALL SELECT 'vote_agenda_items', count(*), md5(string_agg(md5(l::text), '' ORDER BY l.id)) FROM vote_agenda_items l UNION ALL SELECT 'meetings', count(*), md5(string_agg(md5(m::text), '' ORDER BY m.id)) FROM meetings m UNION ALL SELECT 'agenda_items', count(*), md5(string_agg(md5(a::text), '' ORDER BY a.id)) FROM agenda_items a UNION ALL SELECT 'member_votes', count(*), md5(string_agg(md5(mv::text), '' ORDER BY mv.id)) FROM member_votes mv" | sort; }
echo "== the copy before: rows, and a hash of every vote, link, meeting, item and member vote"
state > "$RUN/out2/m2-state-before.txt"; cat "$RUN/out2/m2-state-before.txt"
echo "== passages, a year at a time (each to $RUN/out2/<year>/, its lines to passages-<year>.txt; exit status only here)"
for y in 2010 2016 2022; do
  mkdir -p "$RUN/out2/$y"
  venv/bin/python scripts/vote_pilot.py passages --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out2/$y" > "$RUN/out2/passages-$y.txt"; echo "$y exit=$? printed lines=$(wc -l < "$RUN/out2/passages-$y.txt")"
done
echo "== passages, the three years in one run (to $RUN/out2/, its lines to passages-all.txt and below)"
venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out2" | tee "$RUN/out2/passages-all.txt"; echo "exit=${PIPESTATUS[0]}"
echo "== the copy after: the same rows and hashes"
state > "$RUN/out2/m2-state-after.txt"; cmp "$RUN/out2/m2-state-before.txt" "$RUN/out2/m2-state-after.txt" && echo "the copy is as it was"
echo "== lines"
wc -l "$RUN/out2/passages-tuning.jsonl" "$RUN/out2/passages-held.jsonl"
echo "== the three years' files together are the one run's lines"
for f in passages-tuning.jsonl passages-held.jsonl; do
  cat "$RUN/out2/2010/$f" "$RUN/out2/2016/$f" "$RUN/out2/2022/$f" | sort | sha256sum | cut -c1-16
  sort "$RUN/out2/$f" | sha256sum | cut -c1-16
done
echo "== a second run writes the same bytes"
sha256sum "$RUN/out2/passages-tuning.jsonl" "$RUN/out2/passages-held.jsonl" > "$RUN/out2/m2-passages.sha256"; cat "$RUN/out2/m2-passages.sha256"
venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out2" > /dev/null; echo "exit=$?"
sha256sum -c "$RUN/out2/m2-passages.sha256"
echo "== part one's files are as they were"
sha256sum "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl"
date -u +%FT%TZ
