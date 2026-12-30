#!/bin/bash
# Plan `birmingham-item-text-2008-2023`, M3: writes m3-figures.txt beside this directory.
# Run from the worktree root. For 2009 and 2014, which stand unapplied on the second copy, it runs
# the command itself, read-only (the guard lines of the plan's Concrete Steps), with its plans and
# lists under $NEW/out/item-text-m3, which hold titles of those years and are not opened by a
# session. For all eight local-copy years it runs figures.py over the plan saved before each apply
# and the cached texts, and then usable_rows.py over the existing blind readings. Writes nothing to
# a database and nothing over a file an earlier plan left. A second run writes the same bytes.
set -u
HERE=docs/research/2026-12-30-item-text-2008-2023
OUT="$HERE/m3-figures.txt"
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
M3="$NEW/out/item-text-m3"

guard() {  # guard <run dir> <database name>: the plan's guard lines; exits unless the copy answers
    unset DATABASE_URL
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$1") || exit 1
    case "$DATABASE_URL" in */"$2") export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    export PGOPTIONS='-c default_transaction_read_only=on'
    [ "$(psql "$DATABASE_URL" -At -c "select current_database()")" = "$2" ] || { echo "not the copy" >&2; exit 1; }
}

fig() {  # fig <year> <saved plan> <run dir> [more arguments of figures.py]
    year=$1; plan=$2; run=$3; shift 3
    PYTHONPATH=src venv/bin/python $HERE/m3-scripts/figures.py --year "$year" --plan "$plan" \
        --agendas "$run/agendas" --minutes "$run/minutes" "$@"
    echo
}

mkdir -p "$M3"
{
echo "M3 figures, plan birmingham-item-text-2008-2023. Written by $HERE/m3-scripts/run.sh."
echo "Counts, dates, clip ids, row ids and item numbers only. The old copy is docket_pilot_votes (2010, 2016, 2022); the second copy is docket_pilot_fixes (2009, 2013, 2014, 2018, 2021)."

echo
echo "== 1. The command on 2009 and 2014 (scripts/match_agenda_text.py dry-run, the second copy, read-only) =="
guard "$NEW" docket_pilot_fixes
echo "database $(psql "$DATABASE_URL" -At -c "select current_database()"), default_transaction_read_only $(psql "$DATABASE_URL" -At -c "show default_transaction_read_only")"
for y in 2009 2014; do
    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 \
        --cache "$NEW/agendas" --minutes-cache "$NEW/minutes" --lists "$M3" \
        --out "$M3/agenda-plan-$y.jsonl" > "$M3/dry-run-$y.txt" 2>&1
    echo "$y: exit=$?"
    # The lines that hold counts, clips and item numbers; none holds a title.
    grep -E '^(city=|planned=|rows by outcome|rows that would change|unmatched=|unexplained=|number-only guard|guard year|version_mismatch|one shifted row|HOLD|STOP|nothing written)' "$M3/dry-run-$y.txt"
    echo "$y: lines printed $(wc -l < "$M3/dry-run-$y.txt"), of them parity lines $(grep -c '^parity ' "$M3/dry-run-$y.txt")"
    # M2 ran the same window before the guard existed: the lines both runs print, set side by side.
    echo "$y: lines of M2's run (\$NEW/out/item-text-m2/dry-run-$y.txt) that this run does not print as they were: $(grep -vxFf "$M3/dry-run-$y.txt" "$NEW/out/item-text-m2/dry-run-$y.txt" | grep -vc '^lists written')"
    echo
done
unset DATABASE_URL

echo "== 2. Each year from the plan saved before its apply and the cached texts (figures.py) =="
fig 2009 "$NEW/out/agenda-plan-2009.jsonl" "$NEW" --command-plan "$M3/agenda-plan-2009.jsonl"
fig 2010 "$OLD/out/agenda-plan-2010.jsonl" "$OLD"
fig 2013 "$NEW/out/agenda-plan-2013.jsonl" "$NEW"
fig 2014 "$NEW/out/agenda-plan-2014.jsonl" "$NEW" --command-plan "$M3/agenda-plan-2014.jsonl"
fig 2016 "$OLD/out/agenda-plan-2016-with-the-mend.jsonl" "$OLD"
fig 2018 "$NEW/out/agenda-plan-2018.jsonl" "$NEW"
fig 2021 "$NEW/out/agenda-plan-2021.jsonl" "$NEW"
fig 2022 "$OLD/out/agenda-plan-2022.jsonl" "$OLD"

echo "== 3. The read rows the number-only measurement can use (usable_rows.py) =="
PYTHONPATH=src venv/bin/python $HERE/m3-scripts/usable_rows.py --pilot docs/research/2026-12-28-vote-linking-pilot \
    --fixes docs/research/2026-12-29-vote-linking-fixes --old "$OLD" --new "$NEW"
} > "$OUT" 2>&1
echo "wrote $OUT: $(wc -l < "$OUT") lines, md5 $(md5sum < "$OUT" | cut -d' ' -f1)"
