# Plan birmingham-vote-linking-fixes, M5: the guard lines for the new copy (Concrete Steps).
# Sourced by every M5 script that reads or writes the copy; run from the worktree root.
# After it DATABASE_URL names docket_pilot_fixes and nothing else, and every transaction is
# read-only by default (PGOPTIONS), until a script unsets PGOPTIONS for the dump or an apply.
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
RUN="$NEW"; NAME=docket_pilot_fixes
unset DATABASE_URL
DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
case "$DATABASE_URL" in */"$NAME") export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
export PGOPTIONS='-c default_transaction_read_only=on'
echo "psql connects to: $(psql "$DATABASE_URL" -At -c "select current_database()")"
# The application's own connection, which is what the commands below use.
app=$(venv/bin/python -c "
from docket.db import db
with db() as c, c.cursor() as cur:
    cur.execute('select current_database()'); print(cur.fetchone()[0])") || exit 1
echo "the commands connect to: $app"
[ "$app" = "$NAME" ] || { echo "not the copy" >&2; exit 1; }
R=docs/research/2026-12-29-vote-linking-fixes
