#!/bin/bash
# Plan `birmingham-item-text-2008-2023`, M0: writes m0-figures.txt beside this directory.
# Run from the worktree root. Reads the two local copies read-only (the guard lines of the
# plan's Concrete Steps) and the saved plans and cached agendas of their run directories.
# Writes nothing but the figures file. A second run writes the same bytes.
set -u
HERE=docs/research/2026-12-30-item-text-2008-2023
OUT="$HERE/m0-figures.txt"
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes

guard() {  # guard <run dir> <database name>: the plan's guard lines; exits unless the copy answers
    unset DATABASE_URL
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$1") || exit 1
    case "$DATABASE_URL" in */"$2") export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    export PGOPTIONS='-c default_transaction_read_only=on'
    [ "$(psql "$DATABASE_URL" -At -c "select current_database()")" = "$2" ] || { echo "not the copy" >&2; exit 1; }
}

{
echo "M0 figures, plan birmingham-item-text-2008-2023. Written by $HERE/m0-scripts/run.sh."
echo "Counts, clip ids and row ids only. The old copy is docket_pilot_votes (2010, 2016, 2022); the second copy is docket_pilot_fixes (2009, 2013, 2014, 2018, 2021)."

echo
echo "== 1. What item_sections yields (section_figures.py) =="
guard "$OLD" docket_pilot_votes
venv/bin/python $HERE/m0-scripts/section_figures.py --cache "$OLD/agendas" --show-lines 2010 --show-lines 2016 --show-lines 2022
guard "$NEW" docket_pilot_fixes
venv/bin/python $HERE/m0-scripts/section_figures.py --cache "$NEW/agendas" --show-lines 2013 --show-lines 2018 --show-lines 2021

echo
echo "== 2. The waiting consent-agenda votes (consent_votes.py) =="
guard "$OLD" docket_pilot_votes
venv/bin/python $HERE/m0-scripts/consent_votes.py \
    --undo-plan 2010="$OLD/out/agenda-plan-2010.jsonl" --undo-plan 2016="$OLD/out/agenda-plan-2016-with-the-mend.jsonl" \
    --undo-plan 2022="$OLD/out/agenda-plan-2022.jsonl" \
    --inserted "$OLD/out/agenda-applied-2010.jsonl" --inserted "$OLD/out/agenda-applied-2016.jsonl" \
    --inserted "$OLD/out/agenda-applied-2022.jsonl" --inserted "$OLD/out3/agenda-applied-2010.jsonl" \
    --inserted "$OLD/out3/agenda-applied-2016.jsonl" --inserted "$OLD/out3/agenda-applied-2022.jsonl"
guard "$NEW" docket_pilot_fixes
venv/bin/python $HERE/m0-scripts/consent_votes.py \
    --plan 2009="$NEW/out/agenda-plan-2009.jsonl" --plan 2014="$NEW/out/agenda-plan-2014.jsonl" \
    --undo-plan 2013="$NEW/out/agenda-plan-2013.jsonl" --undo-plan 2018="$NEW/out/agenda-plan-2018.jsonl" \
    --undo-plan 2021="$NEW/out/agenda-plan-2021.jsonl" \
    --inserted "$NEW/out/agenda-applied-2013.jsonl" --inserted "$NEW/out/agenda-applied-2018.jsonl" \
    --inserted "$NEW/out/agenda-applied-2021.jsonl"

echo
echo "== 3. The waiting votes as the production listing prints them, consent_block lines and year lines only (waiting_votes_listing.py) =="
guard "$OLD" docket_pilot_votes
venv/bin/python $HERE/m0-scripts/waiting_votes_listing.py | awk -F'\t' '/^#/ || $5 == "consent_block"'
guard "$NEW" docket_pilot_fixes
venv/bin/python $HERE/m0-scripts/waiting_votes_listing.py | awk -F'\t' '/^#/ || $5 == "consent_block"'

echo
echo "== 4. The saved dry-run plans made before each apply (plan_figures.py) =="
venv/bin/python $HERE/m0-scripts/plan_figures.py \
    2009="$NEW/out/agenda-plan-2009.jsonl" 2010="$OLD/out/agenda-plan-2010.jsonl" 2013="$NEW/out/agenda-plan-2013.jsonl" \
    2014="$NEW/out/agenda-plan-2014.jsonl" 2016="$OLD/out/agenda-plan-2016-with-the-mend.jsonl" \
    2018="$NEW/out/agenda-plan-2018.jsonl" 2021="$NEW/out/agenda-plan-2021.jsonl" 2022="$OLD/out/agenda-plan-2022.jsonl"

echo
echo "== 5. Counts on the copies (copy_counts.sql) =="
guard "$OLD" docket_pilot_votes
echo "database docket_pilot_votes"
psql "$DATABASE_URL" -X -q -P pager=off -f $HERE/m0-scripts/copy_counts.sql
guard "$NEW" docket_pilot_fixes
echo "database docket_pilot_fixes"
psql "$DATABASE_URL" -X -q -P pager=off -f $HERE/m0-scripts/copy_counts.sql
} > "$OUT" 2>&1
echo "wrote $OUT: $(wc -l < "$OUT") lines, md5 $(md5sum < "$OUT" | cut -d' ' -f1)"
