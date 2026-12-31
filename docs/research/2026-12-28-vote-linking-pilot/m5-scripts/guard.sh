# sourced by every M5 script that reads the copy: the plan's guard lines. Exits the calling script unless DATABASE_URL names
# the copy. M5 writes nothing to the copy: each script sets PGOPTIONS to a session that may not write, after the guard.
set -u
cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot || exit 1
export RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
unset DATABASE_URL
DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
case "$DATABASE_URL" in */docket_pilot_*) export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
unset PGOPTIONS
R=docs/research/2026-12-28-vote-linking-pilot
echo "guard passed: $(psql "$DATABASE_URL" -At -c 'select current_database()')"
export PGOPTIONS='-c default_transaction_read_only=on'
