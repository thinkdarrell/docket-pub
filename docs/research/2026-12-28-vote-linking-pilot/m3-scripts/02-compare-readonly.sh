#!/bin/bash
# reads only: the dry run of 2022 and 2010 on the copy as it stands, once with the code before the mend
# (the tree of c72ad8e, unpacked by git archive to OLD) and once with the worktree's, in a session that may not write.
# The plan files hold every meeting and are compared by hash, never opened.
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m3-scripts/guard.sh
export PGOPTIONS='-c default_transaction_read_only=on'
OLD=/tmp/claude-1000/s/309235200558/scratchpad/old
C="$RUN/out/m3-compare"; mkdir -p "$C"
date -u +%FT%TZ
echo "old code is: $(PYTHONPATH=$OLD/src venv/bin/python -c 'import docket.analysis.agenda_match as m; print(m.__file__, hasattr(m, "mend_misdecoded"))')"
echo "new code is: $(venv/bin/python -c 'import docket.analysis.agenda_match as m; print(m.__file__, hasattr(m, "mend_misdecoded"))')"
for y in 2022 2010; do
  PYTHONPATH=$OLD/src venv/bin/python $OLD/scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --out "$C/plan-$y-before-the-mend.jsonl" > "$C/dry-run-$y-before-the-mend.txt" 2> "$C/dry-run-$y-before-the-mend.stderr"; echo "exit=$?" >> "$C/dry-run-$y-before-the-mend.txt"
  venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --out "$C/plan-$y-with-the-mend.jsonl" > "$C/dry-run-$y-with-the-mend.txt" 2> "$C/dry-run-$y-with-the-mend.stderr"; echo "exit=$?" >> "$C/dry-run-$y-with-the-mend.txt"
  echo "== $y"
  sha256sum "$C/plan-$y-before-the-mend.jsonl" "$C/plan-$y-with-the-mend.jsonl" "$C/dry-run-$y-before-the-mend.txt" "$C/dry-run-$y-with-the-mend.txt"
  cmp "$C/plan-$y-before-the-mend.jsonl" "$C/plan-$y-with-the-mend.jsonl" && echo "$y: the two plan files are the same bytes"
  cmp "$C/dry-run-$y-before-the-mend.txt" "$C/dry-run-$y-with-the-mend.txt" && echo "$y: the two listings are the same bytes"
  wc -c "$C"/dry-run-$y-*.stderr
  echo "-- $y, with the mend, on the copy as it stands (the text of M2's apply is on it):"
  grep -E '^(planned|rows by outcome|unmatched|rows that would change|items to insert|merge groups|exit)' "$C/dry-run-$y-with-the-mend.txt"
  echo "-- $y, M2's dry run (before M2's apply), the same lines:"
  grep -E '^(planned|rows by outcome|unmatched|rows that would change|items to insert|merge groups|exit)' "$R/agenda-dry-run-$y.txt"
done
date -u +%FT%TZ
