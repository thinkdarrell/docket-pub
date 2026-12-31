#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M6. Every figure of the milestone again, in order:
# the rematch with the mended matcher, the first sample scored against it, the second sample
# drawn, its comparison, and both samples as settled. Run only after both blind pairs were
# committed. Tuning only; no database. Its output is part-two/m6-figures.txt.
# Run from the worktree root: bash <this file> > docs/research/2026-12-28-vote-linking-pilot/part-two/m6-figures.txt 2>&1
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
P=docs/research/2026-12-28-vote-linking-pilot/part-two
echo "#### 01-rematch.sh"
bash $P/m6-scripts/01-rematch.sh
echo "#### 03-after.sh"
bash $P/m6-scripts/03-after.sh
echo "#### compare-links, the second sample's blind readings against its keyed file"
venv/bin/python scripts/vote_pilot.py compare-links --blind $P/tuning-sample-2-blind.tsv --keyed "$RUN/out2/tuning-sample-2.tsv"
echo "exit=$?"
echo "#### settle.py 1"
venv/bin/python $P/m6-scripts/settle.py 1
echo "#### settle.py 2"
venv/bin/python $P/m6-scripts/settle.py 2
echo "#### 05-thresholds.py"
venv/bin/python $P/m6-scripts/05-thresholds.py
echo "#### the keyed files: rows with no verdict, no quotation, or anything in the operator's columns"
for f in tuning-sample tuning-sample-after tuning-sample-2; do
    awk -F'\t' -v f=$f 'FNR>1 && ($12=="" || $13=="" || $14!="" || $15!="") {bad++} FNR>1 {c[$12]++} END{printf "%s.tsv: such rows=%d;", f, bad; for(k in c) printf " %s=%d", k, c[k]; print ""}' $P/$f.tsv
done
