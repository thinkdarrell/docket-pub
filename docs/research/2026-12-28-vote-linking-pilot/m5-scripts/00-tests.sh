#!/bin/bash
# the milestone's tests, on a throwaway database only: exits unless the database's name begins docket_test_
cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot || exit 1
unset PGOPTIONS
DATABASE_URL=$(tools/test-db --suffix m5 2>/dev/null) || exit 1
case "$DATABASE_URL" in */docket_test_*) export DATABASE_URL ;; *) echo "not a test database" >&2; exit 1 ;; esac
venv/bin/python -m pytest "${@:-tests/services/test_vote_pilot.py}" -q -p no:cacheprovider -rfE > /tmp/claude-1000/s/309235200558/scratchpad/m5-tests.txt 2>&1; echo "exit=$?"
tail -3 /tmp/claude-1000/s/309235200558/scratchpad/m5-tests.txt
