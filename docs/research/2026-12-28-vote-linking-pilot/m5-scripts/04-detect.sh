#!/bin/bash
# reads only: what `detect` of the votes re-read says of the copy's three years, in a session that may not write. The
# listing is saved whole; its first four lines are counts, and the lines after them, one a vote, are counted by year
# and class and not printed.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m5-scripts/guard.sh
date -u +%FT%TZ
venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham > "$RUN/out/m5-detect.txt"; echo "exit=$?"
head -4 "$RUN/out/m5-detect.txt"
echo "== the listed votes by year and class, counted (votes, then meetings)"
tail -n +5 "$RUN/out/m5-detect.txt" | venv/bin/python -c "
import re, sys
from collections import Counter
from docket.services.pilot_snapshot import meeting_class
votes, meetings, kinds = Counter(), {}, Counter()
for line in sys.stdin:
    m = re.match(r'vote \d+ (\d{4})-\d\d-\d\d clip (\d+): (.*)', line)
    held = 'tuning' if meeting_class(m.group(2)) == 'tuning' else 'held'
    votes[(m.group(1), held)] += 1
    meetings.setdefault((m.group(1), held), set()).add(m.group(2))
    kinds[(m.group(1), 'no Nays line of its own' if 'has no Nays line' in m.group(3) else 'another tally')] += 1
for key in sorted(votes):
    print(key[0], key[1], 'votes=%d meetings=%d' % (votes[key], len(meetings[key])))
for key in sorted(kinds):
    print(key[0], key[1], kinds[key])"
date -u +%FT%TZ
