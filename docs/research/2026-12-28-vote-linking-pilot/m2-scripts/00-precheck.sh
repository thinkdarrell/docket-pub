#!/bin/bash
. /home/thinkdarrell/docket-pub-runs/vote-pilot/m2-scripts/guard.sh
date -u +%FT%TZ
psql "$DATABASE_URL" -At -c "SELECT manifest->>'exported_at', manifest->>'source_database', manifest->>'highest_migration' FROM pilot_snapshot"
psql "$DATABASE_URL" -At -c "select 'meetings',count(*) from meetings union all select 'items',count(*) from agenda_items union all select 'votes',count(*) from votes union all select 'links',count(*) from vote_agenda_items union all select 'active links',count(*) from vote_agenda_items where is_active union all select 'items with description', count(*) from agenda_items where description ~ '\S'"
psql "$DATABASE_URL" -At -c "select pg_database_size(current_database())"
psql "$DATABASE_URL" -At -c "select version from schema_migrations order by 1 desc limit 3" 2>&1 | head -5
ls "$RUN/agendas" | sed 's/.*\.//' | sort | uniq -c
pg_dump --version
pg_dump -Fc -f "$RUN/out/copy-before-m2.dump" "$DATABASE_URL"; echo "pg_dump exit=$?"
ls -l "$RUN/out/copy-before-m2.dump"; sha256sum "$RUN/out/copy-before-m2.dump"
pg_restore -l "$RUN/out/copy-before-m2.dump" | grep -c 'TABLE DATA'
