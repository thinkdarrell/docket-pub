#!/bin/bash
# Plan `birmingham-item-text-2008-2023`, M4: the per-year sequence, rehearsed on a throwaway
# database. Run from the worktree root. Builds docket_test_<hash>_m4r with tools/test-db, seeds
# it with one year before 2024 (seed.py beside this file), runs each line the runbook will give
# for one year with the real command line, in order (dry run; apply without --yes; apply with
# --record --yes; check; undo without --yes; undo --yes; check), and writes what each printed to
# m4-rehearsal.txt beside this directory, with the work directory written as $WORK, the run id
# as <run> and the database's size as <n>, so that a second run writes the same bytes. Drops the
# database when it ends. Touches no other database.
set -u
HERE=docs/research/2026-12-30-item-text-2008-2023
OUT="$HERE/m4-rehearsal.txt"
WORK=$(mktemp -d)
DATABASE_URL=$(tools/test-db --suffix m4r 2>"$WORK/test-db.err") || { cat "$WORK/test-db.err" >&2; exit 1; }
case "$DATABASE_URL" in */docket_test_*_m4r) export DATABASE_URL ;; *) echo "not the throwaway database" >&2; exit 1 ;; esac
PY=venv/bin/python
CMD="$PY scripts/match_agenda_text.py"
WINDOW="--city test_agenda_text --since 2012-01-01 --until 2012-12-31 --cache $WORK/cache --minutes-cache $WORK/minutes"
FILES="--applied $WORK/applied-2012.jsonl --record $WORK/record-2012.jsonl"

run() {  # run <line...>: the line as the operator types it, what it printed, its exit status
    echo "\$ $*"
    "$@" 2>&1
    echo "exit=$?"
    echo
}

{
echo "M4 rehearsal, plan birmingham-item-text-2008-2023. Written by $HERE/m4-scripts/rehearse.sh."
echo "A throwaway database (docket_test_<hash>_m4r), one seeded year, 2012: three meetings, 36 rows with a marker."
echo
run $PY $HERE/m4-scripts/seed.py seed "$WORK"
run $PY $HERE/m4-scripts/seed.py snapshot
echo "== 1. the dry run =="
run $CMD dry-run $WINDOW --lists "$WORK/lists" --out "$WORK/plan-2012.jsonl"
echo "== 2. apply, without --yes =="
run $CMD apply $WINDOW $FILES
run ls "$WORK"
echo "== 3. apply, with --record and --yes =="
run $CMD apply $WINDOW $FILES --yes
echo "lines of the record by kind and clip:"
$PY -c "import json,sys; [print(' ', l['kind'], l['clip'], 'rows=%d' % len(l['rows']) if l['kind'] == 'pending' else 'updated=%d left_alone=%d inserted=%d' % (len(l['updated']), len(l['left_alone']), len(l['inserted']))) for l in map(json.loads, open(sys.argv[1]))]" "$WORK/record-2012.jsonl"
echo "lines of the applied file: $(wc -l < "$WORK/applied-2012.jsonl")"
echo
echo "== 4. check =="
run $CMD check $WINDOW --record "$WORK/record-2012.jsonl"
echo "== 5. apply again: nothing is left to write =="
run $CMD apply $WINDOW $FILES --yes
echo "== 6. undo, without --yes =="
run $CMD undo --record "$WORK/record-2012.jsonl"
echo "== 7. undo, with --yes =="
run $CMD undo --record "$WORK/record-2012.jsonl" --yes
echo "== 8. check, and the rows against the snapshot taken before the apply =="
run $CMD check $WINDOW --record "$WORK/record-2012.jsonl"
run $PY $HERE/m4-scripts/seed.py snapshot
echo "== 9. undo again: nothing is left to put back =="
run $CMD undo --record "$WORK/record-2012.jsonl" --yes
} 2>&1 | sed -e "s|$WORK|\$WORK|g" -e 's/run=[0-9TZ]*-[0-9a-f]\{8\}/run=<run>/' \
            -e 's/database size before=[0-9]* after=[0-9]* bytes/database size before=<n> after=<n> bytes/' \
            -e 's/database size before=[0-9]* bytes/database size before=<n> bytes/' > "$OUT"
tools/test-db --drop --suffix m4r
rm -rf "$WORK"
echo "wrote $OUT: $(wc -l < "$OUT") lines, md5 $(md5sum < "$OUT" | cut -d' ' -f1)"
