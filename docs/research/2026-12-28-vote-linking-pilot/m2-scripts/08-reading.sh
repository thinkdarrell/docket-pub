#!/bin/bash
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
echo "== mis-decoded titles, counts over all meetings"
venv/bin/python /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/08-misdecoded.py
echo "== the unmatched rows of tuning meetings by cause (all of them), three examples each"
venv/bin/python /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/07-reading.py 100000 3 > "$RUN/out/unmatched-tuning-by-cause.txt"
grep '^###\|^20' "$RUN/out/unmatched-tuning-by-cause.txt"
echo "== the same over the first twenty rows of each outcome and year"
venv/bin/python /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/07-reading.py 20 0 | grep '^###'
