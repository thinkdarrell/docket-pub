#!/bin/bash
# Plan birmingham-vote-linking-fixes, M1, step 2 of 3 on the old copy (docket_pilot_votes):
# apply --insert-empty --yes for each of the three years, then the same apply a second time
# with a record file of another name. THE ONLY WRITE M1 makes to a database: rows inserted
# into agenda_items of the copy for council meetings that had no stored item. Refuses to run
# without the dump of step 1. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m1-scripts/02-apply-twice.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
[ -s "$OLD/out3/copy-before-fixes-m1.dump" ] || { echo "no dump; run 01 first" >&2; exit 1; }
for name in agenda-applied agenda-applied-second; do
    for y in 2010 2016 2022; do
        echo "== apply --insert-empty --yes $y, record $name-$y.jsonl"
        (unset PGOPTIONS; venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 \
            --until $y-12-31 --cache "$OLD/agendas" --insert-empty --applied "$OLD/out3/$name-$y.jsonl" --yes)
        echo "exit=$?"
    done
done
echo "== the copy after"
psql "$DATABASE_URL" -At -F ' | ' -f "$here/state.sql" | tee "$OLD/out3/m1-state-after.txt"
echo "== the record files"
(cd "$OLD/out3" && wc -l agenda-applied-*.jsonl 2>&1)
