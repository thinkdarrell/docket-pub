#!/bin/bash
# Plan `birmingham-item-text-2008-2023`, M6: the runbook, rehearsed on a throwaway database.
# Run from the worktree root. Builds docket_test_<hash>_m6r with tools/test-db and refuses any
# other database, seeds it (seed.py beside this file: three years before 2024 under the city
# birmingham, among them the three held clips and a year over the raw stop line), makes for each
# year the plan file that stands for the dry run of 2026-12-31 (the command's dry-run without the
# hold file, as M5's Concrete Steps line has it), then runs the runbook's own command lines under
# zsh, the operator's shell, in the order runbook_lines.py gives them. Writes what each printed to
# m6-rehearsal.txt beside this directory, with the scratch directory written as $SCRATCH, run ids,
# sizes, times and commits as <run>, <n>, <time> and <commit>. Drops the database when it ends.
# Touches no other database and asks nothing of the network.
set -u
HERE=docs/research/2026-12-30-item-text-2008-2023
RUNBOOK=docs/runbooks/birmingham-item-text-2008-2023.md
OUTFILE="$HERE/m6-rehearsal.txt"
SCRATCH=$(mktemp -d)
WORK=$(mktemp -d)
DATABASE_URL=$(tools/test-db --suffix m6r 2>"$WORK/test-db.err") || { cat "$WORK/test-db.err" >&2; exit 1; }
case "$DATABASE_URL" in */docket_test_*_m6r) export DATABASE_URL ;; *) echo "not the throwaway database" >&2; exit 1 ;; esac
case "$(psql "$DATABASE_URL" -At -c 'select current_database()')" in docket_test_*_m6r) ;; *) echo "not the throwaway database" >&2; exit 1 ;; esac
unset PGOPTIONS
PY=venv/bin/python

{
echo "M6 rehearsal, plan birmingham-item-text-2008-2023. Written by $HERE/m6-scripts/rehearse.sh."
echo "The command lines of $RUNBOOK, run under $(zsh --version | cut -d' ' -f1-2) on a throwaway database (docket_test_<hash>_m6r)."
echo "A line that begins \$ is a command line as the runbook has it (runbook_lines.py says what is put in place of what);"
echo "under it what it printed, then [status n], the status of the line's last command."
echo
echo "== Set-up, not the runbook's: the seed, and the plans that stand for the dry runs of 2026-12-31 =="
echo "\$ $PY $HERE/m6-scripts/seed.py seed \$SCRATCH"
$PY $HERE/m6-scripts/seed.py seed "$SCRATCH" 2>&1
echo "\$ $PY $HERE/m6-scripts/seed.py snapshot"
$PY $HERE/m6-scripts/seed.py snapshot 2>&1
mkdir -p "$SCRATCH/out"
for y in $(seq 2023 -1 2008); do
    PGOPTIONS='-c default_transaction_read_only=on' $PY scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$SCRATCH/agendas" --minutes-cache "$SCRATCH/minutes" --lists "$SCRATCH/out/lists" --out "$SCRATCH/out/agenda-plan-$y.jsonl" > "$SCRATCH/out/agenda-dry-run-$y.txt" 2>&1
    echo "exit=$?" >> "$SCRATCH/out/agenda-dry-run-$y.txt"
    echo "dry run of $y without the hold file: $(grep -E '^(planned=|rows that would change=|unmatched=)' "$SCRATCH/out/agenda-dry-run-$y.txt" | tr '\n' ' ')$(tail -n 1 "$SCRATCH/out/agenda-dry-run-$y.txt")"
done
echo
$PY $HERE/m6-scripts/runbook_lines.py "$RUNBOOK" "$SCRATCH" "$WORK/lines" > "$WORK/drive.zsh" || exit 1
cat > "$WORK/head.zsh" <<'ZSH'
T=$(mktemp)
run() {
    print -r -- "\$ $(<$1)"
    source $1
    print -r -- "[status $?]"
    print
}
quiet() {
    print -r -- "\$ $(<$1)"
    source $1 > $T 2>&1
    local s=$?
    print -r -- "  [$(wc -l < $T | tr -d ' ') lines printed; the last: $(tail -n 1 $T)]"
    print -r -- "[status $s]"
    print
}
ZSH
zsh -c "source $WORK/head.zsh; source $WORK/drive.zsh" 2>&1
echo
echo "== After everything: the rows of the three seeded years =="
echo "\$ $PY $HERE/m6-scripts/seed.py snapshot"
$PY $HERE/m6-scripts/seed.py snapshot 2>&1
} 2>&1 | sed -e "s|$SCRATCH|\$SCRATCH|g" -e "s|$WORK|\$WORK|g" \
            -e 's/run=[0-9TZ]*-[0-9a-f]\{8\}/run=<run>/g' -e 's/run [0-9TZ]*-[0-9a-f]\{8\}/run <run>/g' \
            -e 's/database size before=[0-9]* after=[0-9]* bytes/database size before=<n> after=<n> bytes/' \
            -e 's/database size before=[0-9]* bytes/database size before=<n> bytes/' \
            -e 's/database=[0-9]* bytes agenda_items=[0-9]* bytes/database=<n> bytes agenda_items=<n> bytes/' \
            -e 's/^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9] /<time> /' \
            -e 's/\b[0-9a-f]\{40\}\b/<commit>/g' -e 's/^[0-9a-f]\{7,12\} \(plan\|docs\|research\|test\|feat\)/<commit> \1/' > "$OUTFILE"
tools/test-db --drop --suffix m6r
rm -rf "$SCRATCH" "$WORK"
echo "wrote $OUTFILE: $(wc -l < "$OUTFILE") lines"
