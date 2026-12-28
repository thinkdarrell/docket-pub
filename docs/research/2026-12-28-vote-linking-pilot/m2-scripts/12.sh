#!/bin/bash
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
venv/bin/python /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/12-pdf-items-without-a-row.py
