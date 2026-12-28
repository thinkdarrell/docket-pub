#!/bin/bash
# reads only
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
echo "== check after the agenda apply of 2016"
venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year; echo "exit=$?"
echo "== items by year"
venv/bin/python "$RUN/m3-scripts/05-figures.py"
