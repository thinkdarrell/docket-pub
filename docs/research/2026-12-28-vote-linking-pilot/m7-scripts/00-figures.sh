#!/bin/bash
# M7 of plan `birmingham-vote-linking-pilot`: every count the closing sections state that no
# earlier milestone's file holds. No database. Run from the worktree's root:
#   bash docs/research/2026-12-28-vote-linking-pilot/m7-scripts/00-figures.sh > docs/research/2026-12-28-vote-linking-pilot/m7-figures.txt 2>&1
set -u
R=docs/research/2026-12-28-vote-linking-pilot
T=$R/passage-sample.tsv
run() { echo "\$ $1"; bash -c "$1"; echo "exit=$?"; echo; }
run "PYTHONPATH=src venv/bin/python $R/m7-scripts/01-counts.py"
run "PYTHONPATH=src venv/bin/python $R/m7-scripts/02-mend-and-writes.py"
run "grep -rn 'mend_misdecoded\|_mended\|_normalised_stored' src scripts --include='*.py'"
echo "# the precondition of M7: rows whose operator column is neither right nor wrong"
run "awk -F'\t' 'NR > 1 && \$15 != \"right\" && \$15 != \"wrong\"' $T | wc -l"
echo "# the operator's rulings by stratum"
run "awk -F'\t' 'NR>1{c[\$2\" \"\$15]++} END{for(k in c)print k, c[k]}' $T | sort"
echo "# the operator's wrong rows by field, the year stratum and the rare stratum apart (a row may name several)"
run "awk -F'\t' 'NR>1 && \$15==\"wrong\"{n=split(\$13,a,/[ ,;]+/); for(i=1;i<=n;i++) c[(\$2==\"rare\"?\"rare\":\"year\")\" \"a[i]]++} END{for(k in c)print k,c[k]}' $T | sort"
echo "# rows whose operator column is not the proposal; rows with an operator_note"
run "awk -F'\t' 'NR>1 && \$12!=\$15' $T | wc -l"
run "awk -F'\t' 'NR>1 && \$16!=\"\"' $T | wc -l"
