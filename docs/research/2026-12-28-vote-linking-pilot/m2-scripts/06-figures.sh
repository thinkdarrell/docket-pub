#!/bin/bash
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
echo "== check after the agenda apply"
venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year; echo "exit=$?"
venv/bin/python /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/06-figures.py
