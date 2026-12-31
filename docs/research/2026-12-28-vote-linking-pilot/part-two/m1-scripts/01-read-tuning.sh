#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M1. The totals of the passage reader over the
# 60 tuning clips that have a paired vote, named from part one's tuning passages file. Each
# clip's class is checked before anything is read; no held file and no held clip is opened.
# `read` prints totals only. No database. Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
clips=$(venv/bin/python -c "
import json, sys
from docket.services.pilot_snapshot import meeting_class
clips = sorted({json.loads(l)['clip'] for l in open(sys.argv[1])}, key=int)
assert all(meeting_class(c) == 'tuning' for c in clips), 'a clip that is not tuning'
print(' '.join('--clip ' + c for c in clips))" "$RUN/out/passages-tuning.jsonl") || exit 1
echo "== clips named: $(echo "$clips" | tr ' ' '\n' | grep -c clip), every one of class tuning"
# shellcheck disable=SC2086
venv/bin/python scripts/vote_pilot.py read --cache "$RUN/minutes" $clips
echo "exit=$?"
