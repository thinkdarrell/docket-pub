# Plan birmingham-vote-linking-fixes, the guard lines for the old copy (Concrete Steps).
# Sourced by every M1 script that reads or writes the copy; run from the worktree root.
# After it DATABASE_URL names docket_pilot_votes and nothing else, and every transaction is
# read-only by default (PGOPTIONS), until a script unsets PGOPTIONS for a dump or an apply.
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
RUN="$OLD"; NAME=docket_pilot_votes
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
