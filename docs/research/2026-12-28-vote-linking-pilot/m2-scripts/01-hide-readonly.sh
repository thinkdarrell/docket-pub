#!/bin/bash
# reads only: the starting check and the listing
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
date -u +%FT%TZ
echo "== check before the hide"
venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year; echo "exit=$?"
echo "== list"
venv/bin/python scripts/hide_heading_links.py list --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --top 40 --out "$RUN/out/heading-links.jsonl" --propose "$RUN/out/proposed-no-item.md"; echo "exit=$?"
wc -l "$RUN/out/heading-links.jsonl" "$RUN/out/proposed-no-item.md"
