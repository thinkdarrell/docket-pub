#!/bin/bash
# Plan birmingham-vote-linking-fixes, M5, step 2 of 3 on the new copy (docket_pilot_fixes):
# apply --insert-empty --yes for each year whose dry run exited 0, then the same apply a
# second time with a record file of another name. THE ONLY WRITE M5 makes to a database:
# agenda_items rows of the copy updated with the agenda PDF's text, and rows inserted for the
# items a stored meeting lacks and for council meetings that had no stored item. A year whose
# dry run stopped is not applied. Refuses to run without the dump of step 1. Each apply's
# printed lines go whole to $NEW/out/ and are shown through held_filter.py. Run from the
# worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m5-scripts/03-apply-twice.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
echo "HEAD $(git rev-parse HEAD)"
[ -s "$NEW/out/copy-as-loaded-m5.dump" ] || { echo "no dump; run 01 first" >&2; exit 1; }
for name in agenda-applied agenda-applied-second; do
    for y in 2009 2013 2014 2018 2021; do
        dry=$(tail -1 "$NEW/out/agenda-dry-run-$y.txt")
        if [ "$dry" != "exit=0" ]; then
            echo "== $y: the dry run ended $dry; not applied"
            continue
        fi
        echo "== apply --insert-empty --yes $y, record $name-$y.jsonl"
        (unset PGOPTIONS; venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $y-01-01 \
            --until $y-12-31 --cache "$NEW/agendas" --insert-empty --applied "$NEW/out/$name-$y.jsonl" --yes) \
            > "$NEW/out/m5-$name-$y.txt" 2> "$NEW/out/m5-$name-$y.stderr"
        echo "exit=$?" >> "$NEW/out/m5-$name-$y.txt"
        venv/bin/python "$here/held_filter.py" "$NEW/out/m5-$name-$y.txt"
        echo "stderr: $(wc -c < "$NEW/out/m5-$name-$y.stderr") bytes"
    done
done
echo "== the copy after"
psql "$DATABASE_URL" -At -F ' | ' -f "$here/state.sql" | tee "$NEW/out/m5-state-after.txt"
echo "== the record files (lines, bytes)"
(cd "$NEW/out" && wc -lc agenda-applied-*.jsonl 2>&1)
