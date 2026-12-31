#!/bin/bash
# Plan birmingham-vote-linking-fixes, M1, step 1 of 3 on the old copy (docket_pilot_votes):
# its state, a dump of it, and the agenda dry run with --insert-empty for each of the three
# years. Writes no row. Writes files under $OLD/out3 only. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m1-scripts/01-dump-and-dry-run.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
mkdir -p "$OLD/out3"
echo "== the copy before"
psql "$DATABASE_URL" -At -F ' | ' -f "$here/state.sql" | tee "$OLD/out3/m1-state-before.txt"
echo "== the dump (PGOPTIONS unset for it, set again after)"
if [ -e "$OLD/out3/copy-before-fixes-m1.dump" ]; then
    echo "the dump is already there and is not written over"
else
    (unset PGOPTIONS; pg_dump -Fc -f "$OLD/out3/copy-before-fixes-m1.dump" "$DATABASE_URL"); echo "pg_dump exit=$?"
fi
(cd "$OLD/out3" && sha256sum copy-before-fixes-m1.dump && wc -c copy-before-fixes-m1.dump)
for y in 2010 2016 2022; do
    echo "== dry-run --insert-empty $y"
    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 \
        --cache "$OLD/agendas" --insert-empty --out "$OLD/out3/agenda-plan-$y.jsonl"; echo "exit=$?"
done
