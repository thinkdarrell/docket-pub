#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M7. Every figure of the milestone again, in order:
# the rules' commit and hashes and the rematch over the three classes, the final sample drawn,
# and the counts over the files. Counts, hashes, classes and clip numbers only: nothing here
# prints a line of a held_out or reserve file. No database. Its output is part-two/m7-figures.txt.
# Run from the worktree root: bash <this file> > docs/research/2026-12-28-vote-linking-pilot/part-two/m7-figures.txt 2>&1
set -u
P=docs/research/2026-12-28-vote-linking-pilot/part-two
echo "#### 01-rematch.sh"
bash $P/m7-scripts/01-rematch.sh
echo "#### 02-sample.sh"
bash $P/m7-scripts/02-sample.sh
echo "#### 03-figures.py"
PYTHONDONTWRITEBYTECODE=1 venv/bin/python $P/m7-scripts/03-figures.py
