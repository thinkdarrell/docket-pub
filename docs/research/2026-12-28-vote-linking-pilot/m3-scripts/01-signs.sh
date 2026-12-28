#!/bin/bash
# reads only
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
venv/bin/python "$RUN/m3-scripts/01-signs.py"
