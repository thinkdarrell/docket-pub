#!/bin/bash
# Plan birmingham-vote-linking-fixes, M5, step 1 of 3 on the new copy (docket_pilot_fixes):
# the heading check, the copy's state as counts, a dump of it as loaded, and the agenda dry
# run with --insert-empty for each of the five years. Writes no row. Each dry run's printed
# lines go whole to $NEW/out/agenda-dry-run-<year>.txt (they name clips of every class) and
# are shown, and saved to the research directory, through held_filter.py, which gives sums
# in place of every line that names a held meeting. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m5-scripts/01-check-dump-dry-run.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
echo "HEAD $(git rev-parse HEAD)"
echo "== check --by-year"
venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year; echo "exit=$?"
echo "== the copy before"
psql "$DATABASE_URL" -At -F ' | ' -f "$here/state.sql" | tee "$NEW/out/m5-state-before.txt"
echo "== the dump (PGOPTIONS unset for it, set again after)"
if [ -e "$NEW/out/copy-as-loaded-m5.dump" ]; then
    echo "the dump is already there and is not written over"
else
    (unset PGOPTIONS; pg_dump -Fc -f "$NEW/out/copy-as-loaded-m5.dump" "$DATABASE_URL"); echo "pg_dump exit=$?"
fi
(cd "$NEW/out" && sha256sum copy-as-loaded-m5.dump && wc -c copy-as-loaded-m5.dump)
for y in 2009 2013 2014 2018 2021; do
    echo "== dry-run --insert-empty $y"
    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 \
        --cache "$NEW/agendas" --insert-empty --out "$NEW/out/agenda-plan-$y.jsonl" \
        > "$NEW/out/agenda-dry-run-$y.txt" 2> "$NEW/out/agenda-dry-run-$y.stderr"
    status=$?
    echo "exit=$status" >> "$NEW/out/agenda-dry-run-$y.txt"
    venv/bin/python "$here/held_filter.py" "$NEW/out/agenda-dry-run-$y.txt" | tee "$R/agenda-dry-run-$y.txt"
    echo "stderr: $(wc -c < "$NEW/out/agenda-dry-run-$y.stderr") bytes"
    echo "the whole output: $(wc -l < "$NEW/out/agenda-dry-run-$y.txt") lines, sha256 $(sha256sum < "$NEW/out/agenda-dry-run-$y.txt" | cut -c1-16)"
    echo "the plan file: $(wc -l < "$NEW/out/agenda-plan-$y.jsonl") lines, $(wc -c < "$NEW/out/agenda-plan-$y.jsonl") bytes, sha256 $(sha256sum < "$NEW/out/agenda-plan-$y.jsonl" | cut -c1-16)"
done
