#!/bin/bash
# WRITES the copy: the hide of 533 links and the lock of 3 kept, then the no-item dry run
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
date -u +%FT%TZ
K=docs/runbooks/birmingham-heading-links-kept.md
echo "== apply, dry run"
venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep $K --expect-hide 533 --expect-keep 3 --save "$RUN/out/heading-links-saved.json"; rc=$?; echo "exit=$rc"
[ $rc -eq 0 ] || exit 1
[ -e "$RUN/out/heading-links-saved.json" ] && { echo "save file exists after a dry run"; exit 1; }
echo "== apply --yes"
venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep $K --expect-hide 533 --expect-keep 3 --save "$RUN/out/heading-links-saved.json" --yes; rc=$?; echo "exit=$rc"
[ $rc -eq 0 ] || exit 1
ls -l "$RUN/out/heading-links-saved.json"; jq -r '"saved hidden=\(.hidden|length) kept_as_manual=\(.kept_as_manual|length)"' "$RUN/out/heading-links-saved.json"
echo "== apply --yes, a second time"
venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep $K --expect-hide 533 --expect-keep 3 --save "$RUN/out/heading-links-saved.json" --yes; echo "exit=$?"
echo "== no-item, dry run"
venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md; echo "exit=$?"
date -u +%FT%TZ
