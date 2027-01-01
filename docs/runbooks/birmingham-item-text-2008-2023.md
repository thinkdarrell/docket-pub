# Birmingham: write the agenda PDF's text onto the stored items of 2008 to 2023

The operator's steps that give every Birmingham agenda item of an archived council meeting of 2008 to 2023 the text its agenda PDF prints, where the match could place it: the whole title in place of the video player's label cut at about 255 characters, and a description. One year at a time, newest first, each year with a record from which every written row can be put back. They are step 2 of the vote-linking effort and follow plan `birmingham-item-text-2008-2023`. What the command does is in the module docstring of `scripts/match_agenda_text.py`.

None of these steps is a factory session's. Every step that writes is the operator's, from the operator's machine. Nothing below is evidence until the operator has run it and its output is under "Record" at the end. The steps were run on production on 2026-12-31 (UTC), all sixteen years; "Record" says what the saved outputs show, where the run departed from these steps, and what has not been seen yet. The figures each year is held to come from read-only dry runs of production made on 2026-12-31 (`docs/research/2026-12-30-item-text-2008-2023/README.md`, section "M5"); the figures of 2021 and 2008 are computed from those runs, because three meetings are now held (below).

## What the operator ruled

The operator's ruling at the gate, 2026-12-31, is the last entry of the plan's Decision Log: the six recommendations of `docs/research/2026-12-30-item-text-2008-2023/m6-gate-as-put-to-the-operator.md` are accepted as written. For this runbook that means:

1. Six years are over the 5% raw stop line: 2008, 2009, 2011, 2014, 2015 and 2020. Each is applied with `--allow-explained`. No other year takes it.
2. Three meetings are held, because the city's archive serves the wrong file for them: clips 256 (2008-12-02) and 243 (2008-11-12), whose file is the agenda of 2008-11-04, and clip 1422 (2021-03-09), whose file is the meeting's minutes. Their rows stay as stored. The file `docs/runbooks/birmingham-item-text-2008-2023-held-clips.txt` names them and is given to every dry run, apply and check as `--hold-clips`.
3. Rows that hold only an item number are written (the measurement on 2010: 37 right, 0 another item's, 2 not tellable, of 39). No new sample first.
4. The consent flags the PDF corrects are written with the text.
5. Left out: meetings with no stored items (no `--insert-empty`), the `section` column, and any re-run of AI summaries.
6. Newest year first, 2023 down to 2008, one record file a year, and two pauses for the operator to look at the site: after 2023 and after 2011.

No year takes `--allow-withheld`: the number-only guard withholds nothing in any year.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main`. Never on the worker. Set once in that terminal, and again in any new terminal (every line here may be run again):

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export RUN=/home/thinkdarrell/docket-pub-runs/item-text
    export OUT="$RUN/out/apply"
    export HOLD=docs/runbooks/birmingham-item-text-2008-2023-held-clips.txt
    mkdir -p "$OUT"
    set -o pipefail
    export PGOPTIONS='-c default_transaction_read_only=on'
    psql "$DATABASE_URL" -At -c "SHOW default_transaction_read_only"

The last line prints `on`. Never print `$DATABASE_URL`.

`$RUN` is the run directory outside the repository that the dry runs of 2026-12-31 used. `$RUN/agendas` holds the agenda files and `$RUN/minutes` the minutes texts; no step here asks the city for anything. `$OUT` is where every output of this runbook is saved. Nothing here writes over the files of 2026-12-31 under `$RUN/out`. Keep `$OUT` until the work is closed: the record files in it are the undo.

`set -o pipefail` makes the `exit=` line after each command show the command's own exit status.

`PGOPTIONS` as set above makes every database session the terminal opens one that may not write. It stays set for every line but two kinds: `apply ... --yes` and `undo ... --yes`. Each of those is given with `unset PGOPTIONS` on the line before and the `export PGOPTIONS=...` line after. Run all three lines together, every time. If `apply --yes` is run with `PGOPTIONS` still set, nothing is written: every meeting prints `FAULT, rolled back: cannot execute UPDATE in a read-only transaction` and the exit status is 1. That is harmless: the record then holds a `pending` line for each meeting, which the check goes on printing, and the rows are untouched. Unset it and run the line again.

## Step 1. Before anything: the code is on main and the pause is live

Four pull requests must be merged first, in this order: #244 (the matcher pause), then #237, #241 and #246 (the command with the record, the undo and the check). #244 must also be deployed, so that the worker's daily vote matching does not make new links from the new text.

    git checkout main && git pull
    git status --short
    git log --oneline -1
    venv/bin/python scripts/match_agenda_text.py undo --help | head -1
    venv/bin/python scripts/match_agenda_text.py check --help | grep -c -- '--hold-clips'
    grep -c '^NUMBER_TIER_PAUSED_CITIES = ' src/docket/analysis/vote_matcher.py

Expect: `git status --short` prints nothing. The `undo --help` line prints a line that begins `usage: match_agenda_text.py undo`. The next prints `2` and the last prints `1`. Stop if `undo` is an invalid choice or the `--hold-clips` count is `0` (#246 is not merged), or if the last line prints `0` (#244 is not merged).

Then the deploy, if #244 has not been deployed yet (`docs/specs/operations.md`, Deploying), and the check that the worker runs it:

    scripts/deploy.sh --service docket-web
    scripts/deploy.sh --service worker
    DEPLOYED=$(railway ssh --service worker "cat /app/COMMIT_SHA" | tr -d '[:space:]')
    git grep -c '^NUMBER_TIER_PAUSED_CITIES = ' "$DEPLOYED" -- src/docket/analysis/vote_matcher.py

Expect the last line to print the commit, the file's path and `:1`. That says the commit the worker runs holds the pause. Stop if it prints nothing, or `fatal:`: the worker does not run the pause yet, and no year is applied until it does.

## Step 2. Once, before the first year

Read the hold file, see that the cache is there, and see what `$OUT` already holds:

    cat "$HOLD"
    ls "$RUN/agendas" | wc -l
    ls "$OUT"

The hold file names clips 256, 243 and 1422, one a line, each under a comment line that says why. The cache holds some thousands of files. On the first day `$OUT` is empty.

Save the rows as they stand, once. This is a second copy of the old values, apart from the record files:

    [ -e "$OUT/items-before.csv" ] && echo "items-before.csv exists; not exported again" || psql "$DATABASE_URL" -c "\copy (SELECT a.id, a.meeting_id, a.title, a.description, a.is_consent, a.sponsor, a.dollars_amount, a.topic, a.section FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date >= DATE '2008-01-01' AND m.meeting_date < DATE '2024-01-01' ORDER BY a.id) TO '$OUT/items-before.csv' WITH (FORMAT csv, HEADER)"

It prints `COPY <n>`, the number of rows saved. Run after a year has been applied, it prints `items-before.csv exists; not exported again` and leaves the file alone: the file is only of use if it was made before the first apply.

The sizes, and the starting figures for the next-morning check:

    psql "$DATABASE_URL" -At -c "SELECT to_char(now(), 'YYYY-MM-DD HH24:MI') || ' database=' || pg_database_size(current_database()) || ' bytes agenda_items=' || pg_total_relation_size('agenda_items') || ' bytes'" | tee -a "$OUT/sizes.txt"
    psql "$DATABASE_URL" -At -c "SELECT to_char(now(), 'YYYY-MM-DD HH24:MI') || ' vote links in meetings before 2024: all=' || (SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01') || ' active=' || (SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01' AND vai.is_active) || '; of the nine waiting consent votes, linked=' || (SELECT count(DISTINCT vai.vote_id) FROM vote_agenda_items vai WHERE vai.is_active AND vai.vote_id IN (9541, 8922, 8901, 8619, 8198, 8199, 8104, 6596, 3466)) || '; hearings tied to an item before 2024=' || (SELECT count(*) FROM public_hearing_items phi JOIN agenda_items a ON a.id = phi.agenda_item_id JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01')" | tee -a "$OUT/links.txt"

Each prints one line and adds it to a file. The first is the size line (how to read it is under "Sizes"). The second is the links line: three figures the apply must not move. Expect `linked=0` for the nine votes. Keep both files; every later run of these two lines adds a line under the one before.

## Step 3. One year

Do the whole of this step for one year, then the next: 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014, 2013, 2012, 2011, 2010, 2009, 2008. After 2023 and after 2011 comes the pause of step 4 before the next year. After 2020, 2016, 2012 and 2008 comes step 5.

### 3a. Set the year

Change the year on the first line, then run both:

    Y=2023
    case $Y in 2008|2009|2011|2014|2015|2020) ALLOW=--allow-explained ;; *) ALLOW= ;; esac; echo "year=$Y allow=${ALLOW:-none}"

It prints `year=<year> allow=--allow-explained` for the six years the operator allowed, and `allow=none` for the other ten.

### 3b. The dry run

    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since $Y-01-01 --until $Y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" $ALLOW --lists "$OUT/lists" --out "$OUT/plan-$Y.jsonl" 2>&1 | tee "$OUT/dry-run-$Y.txt"; echo "exit=$?" | tee -a "$OUT/dry-run-$Y.txt"
    grep -E '^(planned=|rows that would change=|items to insert=|unmatched=|unexplained=|STOP|HOLD|--allow-explained|number-only guard|--hold-clips)' "$OUT/dry-run-$Y.txt"
    diff <(jq -r 'select(.kind=="meeting") | "\(.date) clip \(.clip) \(.status) changes=\(.changes|length) unmatched=\(.unmatched|length)"' "$RUN/out/agenda-plan-$Y.jsonl") <(jq -r 'select(.kind=="meeting") | "\(.date) clip \(.clip) \(.status) changes=\(.changes|length) unmatched=\(.unmatched|length)"' "$OUT/plan-$Y.jsonl")

The first line writes nothing to the database. It saves what it printed to `$OUT/dry-run-<year>.txt`, the plan to `$OUT/plan-<year>.jsonl` and four lists to `$OUT/lists`. The second line prints the lines to hold against the year's row of the table below. The third sets this dry run beside the one of 2026-12-31, meeting by meeting.

Expect:

- `planned=`, `rows that would change=`, `unmatched=` and `unexplained=` as the table gives them for the year.
- `items to insert=0`.
- `number-only guard: version_mismatch meetings=<0 or 1> number-only rows withheld=0 of ...`. Only 2011 has a `version_mismatch` meeting (clip 547, skipped anyway); every year withholds 0.
- `--hold-clips: clips named=3 meetings held by ruling=<n>`: 2 in 2008, 1 in 2021, 0 in every other year.
- For the ten years under the line: no `STOP` line, and `exit=0`.
- For the six allowed years: `STOP: unmatched share <x>% is above 5%`, then `--allow-explained: unmatched share <x>% is above 5%; unexplained share <y>% is not`, and `exit=4`. Exit 4 here is expected: a dry run always says so for a year over the line.
- The `diff` prints nothing, with two exceptions that are the hold at work. In 2021 it prints a line of numbers and then two lines for clip 1422: `< 2021-03-09 clip 1422 planned changes=43 unmatched=8` and `> 2021-03-09 clip 1422 skipped changes=0 unmatched=0`. In 2008 it prints the same for clips 256 (`changes=36`) and 243 (`changes=15`).

| Year | `allow` | meetings | planned | skipped | rows that would change | unmatched | unexplained | dry run exit | meetings the apply writes |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | none | 27 | 16 | 11 | 857 | 9 of 866 (1.04%) | 3 (0.35%) | 0 | 16 |
| 2022 | none | 53 | 48 | 5 | 2360 | 58 of 2418 (2.40%) | 7 (0.29%) | 0 | 48 |
| 2021 | none | 52 | 42 | 10 | 2202 | 104 of 2306 (4.51%) | 7 (0.30%) | 0 | 42 |
| 2020 | `--allow-explained` | 59 | 52 | 7 | 2573 | 162 of 2812 (5.76%) | 9 (0.32%) | 4 | 51 |
| 2019 | none | 54 | 50 | 4 | 3177 | 37 of 3214 (1.15%) | 3 (0.09%) | 0 | 50 |
| 2018 | none | 52 | 49 | 3 | 3012 | 50 of 3062 (1.63%) | 9 (0.29%) | 0 | 49 |
| 2017 | none | 56 | 48 | 8 | 3164 | 127 of 3331 (3.81%) | 31 (0.93%) | 0 | 48 |
| 2016 | none | 53 | 49 | 4 | 3169 | 141 of 3310 (4.26%) | 16 (0.48%) | 0 | 49 |
| 2015 | `--allow-explained` | 55 | 48 | 7 | 2165 | 160 of 2354 (6.80%) | 19 (0.81%) | 4 | 47 |
| 2014 | `--allow-explained` | 55 | 47 | 8 | 2443 | 135 of 2589 (5.21%) | 6 (0.23%) | 4 | 47 |
| 2013 | none | 54 | 50 | 4 | 2635 | 82 of 2724 (3.01%) | 13 (0.48%) | 0 | 50 |
| 2012 | none | 56 | 51 | 5 | 2399 | 55 of 2454 (2.24%) | 21 (0.86%) | 0 | 51 |
| 2011 | `--allow-explained` | 56 | 47 | 9 | 1864 | 173 of 2077 (8.33%) | 73 (3.51%) | 4 | 46 |
| 2010 | none | 52 | 50 | 2 | 2018 | 85 of 2103 (4.04%) | 22 (1.05%) | 0 | 50 |
| 2009 | `--allow-explained` | 54 | 48 | 6 | 2018 | 190 of 2219 (8.56%) | 12 (0.54%) | 4 | 47 |
| 2008 | `--allow-explained` | 47 | 34 | 13 | 1299 | 196 of 1566 (12.52%) | 52 (3.32%) | 4 | 34 |
| all | | 835 | 729 | 106 | 37355 | | | | 725 |

Where the figures come from. Fourteen rows are what the dry runs of 2026-12-31 printed. The rows of 2021 and 2008 are computed: the three held meetings were planned in those runs, and no run has been made with the hold file. `docs/research/2026-12-30-item-text-2008-2023/m6-scripts/held_figures.py` takes them out of the saved plans the way the command does and wrote `m6-figures.txt` beside it. Without the hold the runs printed, for 2021, planned 43, 2245 rows, 112 of 2357 (4.75%), 15 unexplained; for 2008, planned 36, 1350 rows, 204 of 1625 (12.55%), 59 unexplained. The hold moves no year across a line: 2021 stays under 5%, and 2008 stays over 5% raw and under 5% unexplained. The last column (planned meetings that have a row to change) is computed from the saved plans for every year.

**If a figure differs from the table, or the `diff` prints anything but the lines above: stop. Do not apply that year.** Keep `$OUT/dry-run-<year>.txt` and `$OUT/plan-<year>.jsonl`. The `diff` lines name the meetings that moved. A row of an old meeting does not change by itself, so a difference means something wrote to those rows after 2026-12-31, or the cache or the hold file is not the one expected. The operator rules on the year again before it is applied. Also stop at a `HOLD:` line, at `items to insert=` above 0, or at `number-only rows withheld=` above 0.

### 3c. The apply, without `--yes`

    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $Y-01-01 --until $Y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" $ALLOW --applied "$OUT/applied-$Y.jsonl" --record "$OUT/record-$Y.jsonl" 2>&1 | tee "$OUT/apply-dry-$Y.txt"; echo "exit=$?" | tee -a "$OUT/apply-dry-$Y.txt"

It writes nothing and makes neither file. Expect the dry run's figures again, the line `nothing written; --yes writes`, and `exit=0` for every year, the six allowed years included. Stop if it prints `nothing written` without `; --yes writes` and `exit=4`: the apply would refuse the year (`allow` was not set, or the unexplained share is above 5%).

### 3d. The apply, with `--yes`

Run the four lines together:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since $Y-01-01 --until $Y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" $ALLOW --applied "$OUT/applied-$Y.jsonl" --record "$OUT/record-$Y.jsonl" --yes 2>&1 | tee -a "$OUT/apply-$Y.txt"; echo "exit=$?" | tee -a "$OUT/apply-$Y.txt"
    export PGOPTIONS='-c default_transaction_read_only=on'

The `echo` prints `not set`. The apply prints the dry run's figures, then:

    database size before=<n> bytes
    ALLOWED: unmatched share <x>% is above 5%; unexplained share <y>% is not        (the six allowed years only)
    record=<the record file> run=<id>
    <date> clip <clip> updated=<n> inserted=0 left alone by the guard=0             (one line a meeting, newest first)
    meetings applied=<n> faulted=0 rows updated=<n> items inserted=0 rows left alone by the guard=0
    database size before=<n> after=<n> bytes

and `exit=0`. Expect `meetings applied=` as the table's last column and `rows updated=` as its `rows that would change`. It writes one meeting at a time, each in its own transaction, and before each meeting it writes that meeting's old and new values to the record file `$OUT/record-<year>.jsonl`. Each year has its own record file and its own `applied` file. Its output is added to `$OUT/apply-<year>.txt`, so a second run after an interruption does not write over the first.

What makes the operator stop is under "Stops" below. A row `left alone by the guard` changed between the plan and the write; it is not written and not harmed, but the count should be 0: read step 3e's check before going on.

### 3e. The check

    venv/bin/python scripts/match_agenda_text.py check --city birmingham --since $Y-01-01 --until $Y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" --record "$OUT/record-$Y.jsonl" 2>&1 | tee "$OUT/check-$Y.txt"; echo "exit=$?" | tee -a "$OUT/check-$Y.txt"
    psql "$DATABASE_URL" -At -c "SELECT to_char(now(), 'YYYY-MM-DD HH24:MI') || ' database=' || pg_database_size(current_database()) || ' bytes agenda_items=' || pg_total_relation_size('agenda_items') || ' bytes'" | tee -a "$OUT/sizes.txt"

The check writes nothing. Expect:

    check city=birmingham window=<year>-01-01..<year>-12-31 meetings=<n>
    year <year>: meetings=<n> rows with a marker=<n> holding agenda text=<n> (<x>%) still to change=0 withheld by the guard=0 left by code: addendum=<n> clerk_note=<n> gap=<n> differs=<n> matched with no text to write=<n> in skipped meetings=<n>
    year <year>: skipped, <reason>: meetings=<n> rows with a marker=<n>                (one line a reason)
    year <year>: rows without a marker still to change=0 items to insert=0
    record=<the record file> lines=<n> pending=<n> committed=<n> unreadable=0 outside the window=0
    record year <year>: committed rows=<n> hold what the apply wrote=<n> hold what they held before=0 hold neither=0 missing=0
    record: every committed row holds what the apply wrote

and `exit=0`. `committed rows=` is the apply's `rows updated=`. The check counts the rows of every meeting, the skipped ones too (they are under `in skipped meetings=`), so its `rows with a marker=` is larger than the dry run's. In 2008 and 2021 one of the `skipped` lines is `held by ruling`, with 2 meetings and 1. Stop if `still to change=` is above 0, if the last line is not `record: every committed row holds what the apply wrote`, or at `exit=1`.

### 3f. Read ten items against the PDF

    jq -r 'select(.kind=="committed") | .clip as $c | .updated[] | "clip \($c) https://docket.pub/al/birmingham/items/\(.)/"' "$OUT/record-$Y.jsonl" | shuf -n 10

It prints ten item pages the apply wrote, each with its clip. Open each page, and beside it the meeting's agenda, `$RUN/agendas/<clip>.pdf`. The page should show the whole text of the item of that number in that PDF. Stop if a page shows another item's text, or another meeting's.

## Step 4. The two pauses: after 2023 and after 2011

At each pause the next year waits until the next morning's worker run has been seen. `Y` is still the year just applied.

### 4a. The same day, after the year's check

Save the year's rows as they stand now, one line a meeting:

    psql "$DATABASE_URL" -At -F ' ' -c "SELECT m.external_id, count(*), md5(string_agg(concat_ws('|', a.id, a.title, coalesce(a.description, '<null>'), a.is_consent, coalesce(a.sponsor, '<null>'), coalesce(a.dollars_amount::text, '<null>'), coalesce(a.topic, '<null>')), '~' ORDER BY a.id)) FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date >= DATE '$Y-01-01' AND m.meeting_date <= DATE '$Y-12-31' GROUP BY 1 ORDER BY 1" > "$OUT/rows-$Y-after.txt"; wc -l < "$OUT/rows-$Y-after.txt"

It prints the number of meetings of the year that hold items.

Then look at the site. After 2023:

- `https://docket.pub/al/birmingham/meetings/156/` (2023-04-25, clip 1661; 69 rows written): the item list reads as an agenda, each item with its whole title.
- `https://docket.pub/al/birmingham/items/7038/`, `.../items/7039/` and `.../items/7040/`: three items of that meeting, each matched by its words. Each shows the whole item and a description, where it showed a title cut mid-sentence.
- The ten pages of step 3f.
- `https://docket.pub/al/birmingham/` and a search for a word from one of those items: the pages load as before.

After 2011, the same for:

- `https://docket.pub/al/birmingham/meetings/785/` (2011-12-27, clip 562; 37 rows written).
- `https://docket.pub/al/birmingham/items/46918/`, `.../items/46921/` and `.../items/46922/`: three rows that held only an item number, such as `(ph) ITEM 12.`, and were matched by number alone. Each now shows an item's text. Read each against `$RUN/agendas/562.pdf`: it must be the PDF's item of the same number. These are the rows the pause is for: 2011 has 279 of them, and in 2010, 2009 and 2008 most rows are such rows (1,819, 1,981 and 1,236).
- `https://docket.pub/al/birmingham/items/46919/` and `.../items/46920/`: two rows of the same meeting matched by their words.

What makes the operator stop at a pause: a page that shows the text of another item or another meeting; a page that fails to load; an item page that is worse to read than before. Then undo the meeting or the year (below) and do not go on.

### 4b. The next morning, after the worker's daily run

After the worker's `ingest_all` and `vote_matching` tasks have run. In a new terminal, set up again as under "Where every command is run", then set `Y` to the year of the pause with the two lines of step 3a. Then:

    psql "$DATABASE_URL" -At -F ' ' -c "SELECT m.external_id, count(*), md5(string_agg(concat_ws('|', a.id, a.title, coalesce(a.description, '<null>'), a.is_consent, coalesce(a.sponsor, '<null>'), coalesce(a.dollars_amount::text, '<null>'), coalesce(a.topic, '<null>')), '~' ORDER BY a.id)) FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date >= DATE '$Y-01-01' AND m.meeting_date <= DATE '$Y-12-31' GROUP BY 1 ORDER BY 1" > "$OUT/rows-$Y-morning.txt"; wc -l < "$OUT/rows-$Y-morning.txt"
    diff "$OUT/rows-$Y-after.txt" "$OUT/rows-$Y-morning.txt"; echo "exit=$?"
    venv/bin/python scripts/match_agenda_text.py check --city birmingham --since $Y-01-01 --until $Y-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" --record "$OUT/record-$Y.jsonl" 2>&1 | tee "$OUT/check-$Y-morning.txt"; echo "exit=$?" | tee -a "$OUT/check-$Y-morning.txt"
    psql "$DATABASE_URL" -At -c "SELECT to_char(now(), 'YYYY-MM-DD HH24:MI') || ' vote links in meetings before 2024: all=' || (SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01') || ' active=' || (SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01' AND vai.is_active) || '; of the nine waiting consent votes, linked=' || (SELECT count(DISTINCT vai.vote_id) FROM vote_agenda_items vai WHERE vai.is_active AND vai.vote_id IN (9541, 8922, 8901, 8619, 8198, 8199, 8104, 6596, 3466)) || '; hearings tied to an item before 2024=' || (SELECT count(*) FROM public_hearing_items phi JOIN agenda_items a ON a.id = phi.agenda_item_id JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01')" | tee -a "$OUT/links.txt"
    psql "$DATABASE_URL" -c "SELECT vai.match_method, count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.meeting_date < DATE '2024-01-01' AND vai.created_at > now() - interval '36 hours' GROUP BY 1 ORDER BY 1"

Expect:

- The `diff` prints nothing and `exit=0`: the worker's ingest changed no row of the year. (Ingest never rewrites an item's text; this shows it.)
- The check ends `record: every committed row holds what the apply wrote`, `exit=0`.
- The links line, set beside the line of step 2 in `$OUT/links.txt`: `all=` and `active=` have not risen, `linked=0` for the nine waiting consent votes, and the hearings figure is the same. That is the pause at work: the daily matcher links nothing in a meeting before 2024 from the new text, and the consent path links none of the nine votes.
- The last line prints `(0 rows)`: no vote link was made in the last 36 hours in a meeting before 2024.

Also open `https://docket.pub/al/birmingham/coming-up/`: no hearing of an old meeting is listed.

Stop if the `diff` prints a line, if the check exits 1, if `all=` or `active=` rose, if `linked=` is not 0, if the hearings figure rose, or if the last line lists a method. A rise in the links is to be read before anything is undone: the last line says by which method they were made. If another runbook's step was run in between (a hide of links lowers `active=`), say so in the Record.

Then the next year: 2022 after the first pause, 2010 after the second.

## Step 5. After 2020, 2016, 2012 and 2008: vacuum, and the size

    psql "$DATABASE_URL" -c "VACUUM (ANALYZE) agenda_items"
    psql "$DATABASE_URL" -At -c "SELECT to_char(now(), 'YYYY-MM-DD HH24:MI') || ' database=' || pg_database_size(current_database()) || ' bytes agenda_items=' || pg_total_relation_size('agenda_items') || ' bytes'" | tee -a "$OUT/sizes.txt"

The first prints `VACUUM`. It is a plain vacuum: it frees the old row versions the applies left, for the writes that follow, and takes no lock a reader notices. Never `VACUUM FULL`. It runs with `PGOPTIONS` set.

## Step 6. After 2008

All sixteen years in one check, and the links the next morning:

    venv/bin/python scripts/match_agenda_text.py check --city birmingham --since 2008-01-01 --until 2023-12-31 --cache "$RUN/agendas" --minutes-cache "$RUN/minutes" --hold-clips "$HOLD" 2>&1 | tee "$OUT/check-all.txt"; echo "exit=$?" | tee -a "$OUT/check-all.txt"

It prints the three kinds of `year` line for each of the sixteen years and `exit=0`. Expect `still to change=0` and `items to insert=0` in every year. `holding agenda text=<n> (<x>%)` is each year's result: the share of its rows with an item marker that now hold the PDF's text.

The next morning, run the last two lines of step 4b (the links line and the 36-hour line), with the same expectations.

## Sizes

The apply will not start when the database is larger than 800 MB, and stops between two meetings when it passes that size. In bytes, as the size lines print it: 800 MB is 838,860,800. The operator's own pause is 750 MB, 786,432,000 bytes: at or above it, do not start the next year; ask first.

The size line of steps 2, 3e and 5 reads `<time> database=<bytes> bytes agenda_items=<bytes> bytes`. The first figure is the one the two limits are held to. The apply prints the same figure itself, as `database size before=<n> after=<n> bytes`.

The dry runs of 2026-12-31 put the new description text at 37,134,456 bytes over the sixteen years, between 0.6 and 3.1 million a year. The database grows by more than that while the applies run, because each written row leaves its old version behind until a vacuum; step 5 is what gives that room back to later writes. What production's size is today has not been read by any session. (Written before the apply. The size lines of the day of the apply are in the Record: 461,371,071 bytes before the first year and 532,272,831 after the last.)

## Stops

Stop and read, and do not start the next year, at any of these. The apply lines:

- `nothing written` and `STOP: unmatched share ...`, `exit=4`: the year is over the line and `allow` was not set, or its unexplained share is above 5%. Nothing was written.
- `REFUSED: database size ...`: the database is above 800 MB. Nothing was written.
- `REFUSED: the record ... cannot be written`: the record file could not be made. Nothing was written. Look at the disk.
- `STOPPED: ...`: see "Interruptions".
- `<date> clip <clip> FAULT, rolled back: <error>`, and `faulted=` above 0, `exit=1`: that meeting was not written; the others were. If the error is `cannot execute UPDATE in a read-only transaction`, `PGOPTIONS` was still set: unset it and run step 3d again. For any other error, run step 3e's check, then step 3d once more; if the meeting faults again, stop.
- `inserted=` above 0 on any line: no item should be inserted in any year. Stop; an undo does not delete an inserted row.
- `left alone by the guard=` above 0: a row changed between the plan and the write. Run step 3e's check; a second run of step 3d writes it from a fresh plan.

Elsewhere: a dry run that differs from the table (step 3b); a check that does not end `record: every committed row holds what the apply wrote` (step 3e); a page that shows the wrong text (steps 3f and 4a); anything of step 4b's list; 750 MB.

## Interruptions

The apply writes one meeting at a time, and the record says where it stood. Whatever stopped it, first run step 3e's check, then read here.

A killed terminal, a closed laptop, a lost connection, Ctrl-C. Each meeting is whole or untouched. The check prints one line for the meeting that was in hand:

    record: pending with no committed line: <date> clip <clip> run <id> rows=<n> hold what the apply would write=<a> hold what they held before=<b> hold neither=0 missing=0 named by a later committed line=0

- `hold what they held before=<n>` (all of its rows): the meeting was not written. The check ends `record: every committed row holds what the apply wrote`, `exit=0`, with `still to change=` above 0. Run step 3d again as it stands. It writes the meetings that were left and nothing twice. Then step 3e: `still to change=0`, `exit=0`. The old `pending` line stays in the record and the check goes on printing it, now with `named by a later committed line=<n>`; that is expected.
- `hold what the apply would write=<n>` (all of its rows): the meeting was written, and the run died before it could say so in the record. The check ends `record: 0 committed rows do not hold what the apply wrote; 1 pending lines have rows no committed line names` and `exit=1`. Nothing is wrong with the rows. Run step 3d again: it writes the meetings that were left. The check keeps `exit=1` for this year, because no `committed` line will ever name that meeting's rows; write that in the Record. The record still holds their old values, and an undo puts them back by reading the rows.

`STOPPED: database size <n> bytes is above 838860800 bytes; meetings left=<n>: clip ...`: the size stop. Nothing is half-written. Do not run it again. Run step 5, and ask before going on.

`STOPPED: the record <file> could not be written (<error>); <date> clip <clip> is not written; meetings left=...`: the disk refused a line before the meeting was begun. Nothing of that meeting is written. Fix the disk, then step 3d again.

`STOPPED: the record <file> could not be written (<error>); <date> clip <clip> is written and its committed line is not in the record; undo reads its pending line; meetings left=...`: the second case of the killed terminal above. Fix the disk, then step 3d again; the check keeps `exit=1` for the year.

`STOPPED: the --applied file <file> could not be written (<error>); <date> clip <clip> is written and the record names it; meetings left=...`: the record is whole. Fix the disk, then step 3d again. The `applied` file lacks that meeting, which matters to nothing in this runbook.

A half-written last line in the record (the disk filled, the machine lost power) is kept apart by the next run and counted by the check as `unreadable=1`. The meeting it belonged to had not been begun.

## Undo

The undo puts back the six columns of every row the apply wrote, from the year's record file, and only on rows that still hold what the apply wrote. A row another hand has changed since is left and listed. It never deletes a row: a row the apply inserted would be listed as `not undone` (none is expected, `items inserted=0` in every year). It does not touch a row's AI columns or its status. It is always a dry run first.

`Y` is the year (the two lines of step 3a).

### One meeting

Put the meeting's clip in place of `<clip>`:

    CLIP=<clip>
    MID=$(jq -r --arg c "$CLIP" 'select(.kind=="committed" and .clip==$c) | .meeting_id' "$OUT/record-$Y.jsonl" | sort -u); echo "clip $CLIP is meeting ${MID:-not in this record}"
    venv/bin/python scripts/match_agenda_text.py undo --record "$OUT/record-$Y.jsonl" --meeting-id "$MID" 2>&1 | tee "$OUT/undo-dry-$Y-$CLIP.txt"; echo "exit=$?" | tee -a "$OUT/undo-dry-$Y-$CLIP.txt"

The second line prints `clip <clip> is meeting <id>`. Stop if it prints `not in this record`: the clip was not written in that year. The third is the dry run. Expect:

    undo record=<the record file> lines=<n> pending=<n> committed=<n> unreadable=0
    <date> clip <clip> meeting <id>: would restore=<n> already as before=0 changed since and left=0 missing=0 never written by the apply=0 inserted and not undone=0
    meetings=1 rows to restore=<n> already as before=0 changed since and left=0 missing=0 never written by the apply=0 inserted and not undone=0 faulted=0
    nothing written; --yes writes

and `exit=0`. `would restore=` should be the meeting's `updated=` of the apply. Then the write, the four lines together:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/match_agenda_text.py undo --record "$OUT/record-$Y.jsonl" --meeting-id "$MID" --yes 2>&1 | tee -a "$OUT/undo-$Y.txt"; echo "exit=$?" | tee -a "$OUT/undo-$Y.txt"
    export PGOPTIONS='-c default_transaction_read_only=on'

It prints the same lines with `restored=<n>` and `rows restored=<n>`, then `database size before=<n> after=<n> bytes`, and `exit=0`.

### A whole year

    venv/bin/python scripts/match_agenda_text.py undo --record "$OUT/record-$Y.jsonl" 2>&1 | tee "$OUT/undo-dry-$Y.txt"; echo "exit=$?" | tee -a "$OUT/undo-dry-$Y.txt"

The dry run: one line a meeting, `meetings=<n> rows to restore=<n> ...`, `nothing written; --yes writes`, `exit=0`. `rows to restore=` should be the year's `rows updated=`, less any meeting already undone. Then, the four lines together:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/match_agenda_text.py undo --record "$OUT/record-$Y.jsonl" --yes 2>&1 | tee -a "$OUT/undo-$Y.txt"; echo "exit=$?" | tee -a "$OUT/undo-$Y.txt"
    export PGOPTIONS='-c default_transaction_read_only=on'

It ends `meetings=<n> rows restored=<n> ... faulted=0`, the size line, and `exit=0`. Run a second time it restores nothing more and counts every row as `already as before`.

### After any undo

Run step 3e's check. It now prints, for the rows put back,

    record year <year>: committed rows=<n> hold what the apply wrote=<a> hold what they held before=<b> hold neither=0 missing=0
    record: <b> committed rows do not hold what the apply wrote; 0 pending lines have rows no committed line names

and `exit=1`. Exit 1 after an undo is by design: the check says the record and the rows no longer agree, which is what an undo does. `still to change=` is above 0 again by the rows put back. Stop only if `hold neither=` or `missing=` is above 0, or if the undo printed a line `left: item <id> ... changed since the apply`: that row was changed by something else and is as that left it.

A meeting or a year that was undone can be applied again with step 3d; the new run is added to the same record, and the check is whole again.

## What is deliberately not done

Do not run any of these by habit from the 2024 to 2026 runbook. Each is the operator's ruling (gate question 5).

- No `requeue`, in any mode, and no `python -m docket.ai.cli --items` for these rows. The AI headlines and summaries of the changed rows are not re-run in this plan. An old item's page will show a headline written from the old title beside the new full text. That is known and accepted for now.
- No `--insert-empty`. The 43 meetings that hold no stored item are given none. The dry runs print `items to insert=0`, and so must every apply.
- No `--allow-withheld` and no `--skip-agenda-flag`. The three held meetings are held by the hold file alone.
- The `section` column is left empty. Nothing here writes it.
- No `fetch`. The cache under `$RUN/agendas` is the one the dry runs read; nothing here asks the city for a file.
- No `VACUUM FULL`.
- The three held meetings (clips 256, 243, 1422) keep what they hold. Do not apply them some other way.

## What a session ran

On 2026-12-31 (UTC) the session that wrote these steps (M6 of the plan, Claude) ran every command line above but four against a throwaway database built from the migrations by `tools/test-db` (`docket_test_<hash>_m6r`), under zsh, the shell of the operator's terminal, with `$RUN` a scratch directory. A program took the lines out of this file, so what was run is what is written here: `docs/research/2026-12-30-item-text-2008-2023/m6-scripts/rehearse.sh`, whose `runbook_lines.py` says what it put in place of what. What each line printed is in `docs/research/2026-12-30-item-text-2008-2023/m6-rehearsal.txt`. None of it shows what production holds. It shows that each line starts, reads the committed hold file, and prints what the steps say.

The database was seeded with eight made-up council meetings of three years under the city `birmingham` (`m6-scripts/seed.py`; no production text): 2023 with two meetings, a year under the line; 2021 with clip 1422 and one other; 2008 with clips 256 and 243 and two meetings whose rows the agenda does not print put the year at 4 of 24 unmatched (16.67%), all explained. The other thirteen years held no meeting; their lines were run too, on empty windows. Before the steps, a dry run of each year without the hold file was saved as `$RUN/out/agenda-plan-<year>.jsonl`, to stand for the runs of 2026-12-31.

The four lines not run: the `export` of the production address, `git checkout main && git pull`, and the two `scripts/deploy.sh` lines. In the `DEPLOYED=` line, `git rev-parse HEAD` stood for the `railway ssh` call; the `git grep` after it was run as written. `Y=2023` was run with each year in turn, and `CLIP=<clip>` as `CLIP=251`.

What was seen, in the steps' order:

- Set-up and steps 1 and 2. `SHOW default_transaction_read_only` printed `on`. `undo --help | head -1` printed `usage: match_agenda_text.py undo [-h] --record FILE [--meeting-id N] [--yes]`; the `--hold-clips` count printed `2`; the pause's `grep` printed `1` and the `git grep` `<commit>:src/docket/analysis/vote_matcher.py:1`. `git status --short` printed the rehearsal's own output file, which was being written. The export printed `COPY 90`, and after the applies `items-before.csv exists; not exported again`. The size line and the links line each printed one line (`all=0 active=0`, `linked=0`, hearings `0`: the database holds no vote).
- Step 3 for 2023 (`allow=none`): the dry run printed `planned=2 skipped=0`, `rows that would change=29 (2023=29)`, `unmatched=1 of 30 rows with a marker (3.33%)`, `--hold-clips: clips named=3 meetings held by ruling=0`, `exit=0`; the `diff` printed nothing. The apply without `--yes` ended `nothing written; --yes writes`, `exit=0`, and made no file. With `PGOPTIONS` unset (`not set`): `meetings applied=2 faulted=0 rows updated=29 items inserted=0 rows left alone by the guard=0`, `exit=0`. The check: `still to change=0`, `record year 2023: committed rows=29 hold what the apply wrote=29 ...`, `record: every committed row holds what the apply wrote`, `exit=0`. Step 3f printed ten item pages with their clips.
- Step 3 for 2021: `planned=1 skipped=1`, `skipped, held by ruling=1`, `--hold-clips: clips named=3 meetings held by ruling=1`, `exit=0`. The `diff` printed `2c2` and the two lines of clip 1422 (`planned changes=10` and `skipped changes=0`). The apply wrote one meeting, `rows updated=10`. The check printed `year 2021: skipped, held by ruling: meetings=1 rows with a marker=10` and `exit=0`: the held meeting's rows are counted under `in skipped meetings` and are not written.
- Step 3 for 2008 (`allow=--allow-explained`): the dry run printed `STOP: unmatched share 16.67% is above 5%`, `--allow-explained: unmatched share 16.67% is above 5%; unexplained share 0.00% is not`, `meetings held by ruling=2`, `exit=4`. The `diff` printed the lines of clips 256 and 243. The apply without `--yes`: `nothing written; --yes writes`, `exit=0`. With `--yes`: `ALLOWED: unmatched share 16.67% is above 5%; unexplained share 0.00% is not`, two meetings, `rows updated=20`, `exit=0`. The check: `still to change=0`, `skipped, held by ruling: meetings=2 rows with a marker=16`, `exit=0`.
- The thirteen empty years: every line ran; each dry run, apply and check ended `exit=0`, the six allowed years with `allow=--allow-explained`.
- Step 4 after 2023 and after 2011, with no worker run in between: the two row files were equal (`diff` printed nothing, `exit=0`), the check ended `exit=0`, the links line printed the same figures, and the 36-hour line `(0 rows)`.
- Step 5, four times: `VACUUM`, with `PGOPTIONS` set, and a size line. Step 6: the `year` lines of 2008, 2021 and 2023, `exit=0`.
- Undo, one meeting (clip 251 of 2008): `clip 251 is meeting 8`; the dry run `would restore=10`, `nothing written; --yes writes`; the write `rows restored=10`, `exit=0`. The check after it: `hold what the apply wrote=10 hold what they held before=10`, `record: 10 committed rows do not hold what the apply wrote; 0 pending lines have rows no committed line names`, `exit=1`. Undo, the year: the dry run `rows to restore=10 already as before=10`; the write `rows restored=10 already as before=10`; the check `exit=1` with `hold what they held before=20`; a second write `rows restored=0 already as before=20`. Applied again with step 3d (`rows updated=20`), the check ended `record: every committed row holds what the apply wrote`, `exit=0`.
- Step 3d's apply line with `PGOPTIONS` still set, on a year made to stand as not yet applied: two lines `FAULT, rolled back: cannot execute UPDATE in a read-only transaction`, `meetings applied=0 faulted=2 rows updated=0`, `exit=1`; the check then `still to change=29` and `exit=0`. Step 3d as written then wrote both meetings, and the check ended `exit=0`, still printing the two `pending with no committed line` lines, now `named by a later committed line=`.
- A killed apply, twice, by `m6-scripts/interrupted.py` (it raises at one point of the apply what nothing catches, as the tests of M4 do). Killed before the second meeting's transaction: the check printed `holding agenda text=9 (30.00%) still to change=20`, one `pending with no committed line` line with `hold what they held before=20`, and `exit=0`; step 3d again wrote the one meeting left (`meetings applied=1 ... rows updated=20`), and the check ended `exit=0`. Killed after the first meeting's commit and before the record said so: the check printed `hold what the apply would write=9`, `record: 0 committed rows do not hold what the apply wrote; 1 pending lines have rows no committed line names`, `exit=1`; step 3d again wrote the meeting left; the check kept that last line and `exit=1`; the year's undo, dry, printed `rows to restore=29` and, for each meeting, `... has a pending line and no committed line; resolved by reading its rows`.

The database was then dropped.

What stands behind the lines that tell whether a step worked is tests on seeded rows (`tests/services/test_agenda_text.py`, plan `birmingham-item-text-2008-2023`, M4): `test_the_runbooks_lines_for_one_year_on_a_first_run` and `test_the_runbooks_lines_for_one_year_resumed_after_a_stop_part_way` run the dry run, the apply without and with `--yes`, the check and the undo of one year in order; the tests of `--hold-clips`, of `--allow-explained`, of the record and of each `STOPPED:` line are beside them. Those two tests run the year's lines without `--hold-clips` and `$ALLOW`; no test reads this file, so a line changed here is not a test that fails. The rehearsal script reads it and can be run again.

Not run by any session: the four lines above; anything against production, read or write; the applies of the real sixteen years, so no session has seen a real year's `apply --yes` print, how long a year takes, or what it does to the size; the pages of step 4a, whose ids come from the saved plans of 2026-12-31 and were not opened; a real night of the worker between steps 4a and 4b; the three `STOPPED:` lines for a disk that refuses a write and the size stop (the tests of M4 raise each).

## Record

Written on 2026-12-31 (UTC) by the session of M7 (Claude) from the saved outputs under `$OUT` (`/home/thinkdarrell/docket-pub-runs/item-text/out/apply`), on the day of the apply. The session opened no production connection, ran no line of this runbook, opened no page of the site, and wrote nothing under `$RUN`. Every figure below is printed by `docs/research/2026-12-30-item-text-2008-2023/m7-scripts/record_figures.py`, which only reads those files, into `docs/research/2026-12-30-item-text-2008-2023/m7-figures.txt`; the letter after a figure is that file's section. Every time is UTC. A file's time is its last writing.

What a saved file can and cannot say. A file says what a command printed and when the file was last written. It does not say whose hand ran the line. The plan's Decision Log (the directing session's entry after the apply, 2026-12-31) records the operator's words that every year was run that day, says that every line that writes was the operator's, and names the outputs a session made for the operator, read-only: `rows-2023-morning.txt`, `check-2023-morning.txt`, the 17:56 line of `links.txt`, a 36-hour statement whose print is in no file, and the second writing of `dry-run-2022.txt`, `plan-2022.jsonl` and `apply-dry-2022.txt`. For every other file, whether the operator typed the line or a session ran it at the operator's word is not established. No file says that anyone opened a page of the site.

Where each output is saved: `sizes.txt` and `links.txt` hold every size line and links line; `items-before.csv` is the export; for each year `dry-run-<year>.txt`, `plan-<year>.jsonl`, `apply-dry-<year>.txt`, `apply-<year>.txt`, `check-<year>.txt`, `record-<year>.jsonl` and `applied-<year>.jsonl`; `rows-<year>-after.txt` for every year; `rows-2023-morning.txt` and `check-2023-morning.txt`; `check-all.txt`. No `undo` file exists. The files this section named before the run and the directory lacks: `rows-2011-morning.txt` and `check-2011-morning.txt` (I).

Step 1 (the code and the pause). No output of step 1's lines was saved or copied here, so what they printed on the operator's machine is not recorded. What stands in for them: the directing session's entry says pull requests #244, #237, #241 and #246 are merged, `main` at `24934ded` (the merge of #246, 15:16Z), that `railway ssh --service worker "cat /app/COMMIT_SHA"` and the same for `docket-web` each printed `24934ded4bf33e1e340af87526c19ef15388b33f`, and that Railway lists both deployments at 15:32Z; the M7 session did not see those prints. The M7 session ran step 1's last line against that commit in its own checkout: `git grep -c '^NUMBER_TIER_PAUSED_CITIES = ' 24934ded -- src/docket/analysis/vote_matcher.py` printed `24934ded:src/docket/analysis/vote_matcher.py:1`. The first line of the first record is of 15:35:38Z, after 15:32Z.

Step 2 (the export, the sizes, the starting links line). `items-before.csv` is of 15:29:44Z, before the first record line (15:35:38Z); it holds 49,639 rows and the nine columns of step 2's statement (H). The `COPY <n>` line it printed was not saved. Every old value in the sixteen records is the export's value for that row: 37,355 record rows, 0 not in the export, 0 with an old value that differs, in any of the six columns (H). The starting size line: `2026-12-31 15:29 database=461371071 bytes agenda_items=186417152 bytes`. The starting links line: `2026-12-31 15:29 vote links in meetings before 2024: all=35715 active=31990; of the nine waiting consent votes, linked=0; hearings tied to an item before 2024=0` (F). No file holds what `cat "$HOLD"`, the count of the cache or `ls "$OUT"` printed; every dry run, apply and check printed `--hold-clips: clips named=3`.

The years. "Dry run as the table?" sets what `dry-run-<year>.txt` printed beside the year's row of the table of step 3b: meetings, planned, skipped, rows that would change, unmatched, unexplained, exit status, `items to insert=0`, `number-only rows withheld=0`, and the `STOP` and `--allow-explained` lines for the six allowed years and no other (A). The `diff` of step 3b prints to the terminal and is not saved; the script made the same comparison from `plan-<year>.jsonl` and `$RUN/out/agenda-plan-<year>.jsonl`. The date is the time of the first and the last line of the year's record. "Size after" is the size line that follows the year's apply in `sizes.txt`; in every year it is the figure the apply itself printed as `after=` (F).

| Year | Date | Dry run as the table? | `meetings applied` / `rows updated` / `left alone by the guard` / `faulted` | Check's last line and exit | `holding agenda text` | Size after (bytes) | Ten items read | Notes |
|---|---|---|---|---|---|---|---|---|
| 2023 | 2026-12-31, 15:35:38Z to 15:36:07Z | yes: planned 16, skipped 11, 857 rows, unmatched 9 of 866 (1.04%), unexplained 3 (0.35%), `exit=0`; the `diff` prints nothing; file of 15:29Z | 16 / 857 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 857 of 866 (98.96%) | 461403839 (the line of 15:36Z) | ten pages listed at 15:36Z; no file says they were read | `exit=0`; items inserted=0 |
| 2022 | 2026-12-31, 18:07:31Z to 18:09:00Z | yes: planned 48, skipped 5, 2360 rows, unmatched 58 of 2418 (2.40%), unexplained 7 (0.29%), `exit=0`; the `diff` prints nothing; file of 17:56Z | 48 / 2360 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2360 of 2418 (97.60%) | 463058623 (the line of 18:10Z) | ten pages listed at 18:10Z; no file says they were read | `exit=0`; items inserted=0 |
| 2021 | 2026-12-31, 18:14:40Z to 18:15:58Z | yes: planned 42, skipped 10, 2202 rows, unmatched 104 of 2306 (4.51%), unexplained 7 (0.30%), `exit=0`; the `diff` prints only the held clip 1422; file of 15:29Z | 42 / 2202 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2202 of 2408 (91.45%) | 467318463 (the line of 18:16Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0; held by ruling: meetings=1 rows with a marker=51 |
| 2020 | 2026-12-31, 18:16:09Z to 18:17:43Z | yes: planned 52, skipped 7, 2573 rows, unmatched 162 of 2812 (5.76%), unexplained 9 (0.32%), `exit=4`; the `diff` prints nothing; file of 15:30Z | 51 / 2573 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2573 of 2812 (91.50%) | 473495231 (the line of 18:17Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 5.76% is above 5%; unexplained share 0.32% is not` |
| 2019 | 2026-12-31, 18:17:53Z to 18:19:27Z | yes: planned 50, skipped 4, 3177 rows, unmatched 37 of 3214 (1.15%), unexplained 3 (0.09%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 50 / 3177 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 3177 of 3214 (98.85%) | 478885567 (the line of 18:19Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2018 | 2026-12-31, 18:19:37Z to 18:21:10Z | yes: planned 49, skipped 3, 3012 rows, unmatched 50 of 3062 (1.63%), unexplained 9 (0.29%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 49 / 3012 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 3012 of 3062 (98.37%) | 484112063 (the line of 18:21Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2017 | 2026-12-31, 18:21:20Z to 18:22:51Z | yes: planned 48, skipped 8, 3164 rows, unmatched 127 of 3331 (3.81%), unexplained 31 (0.93%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 48 / 3164 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 3164 of 3335 (94.87%) | 490723007 (the line of 18:22Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2016 | 2026-12-31, 18:23:01Z to 18:24:31Z | yes: planned 49, skipped 4, 3169 rows, unmatched 141 of 3310 (4.26%), unexplained 16 (0.48%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 49 / 3169 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 3169 of 3310 (95.74%) | 497489599 (the line of 18:24Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2015 | 2026-12-31, 18:24:41Z to 18:26:08Z | yes: planned 48, skipped 7, 2165 rows, unmatched 160 of 2354 (6.80%), unexplained 19 (0.81%), `exit=4`; the `diff` prints nothing; file of 15:30Z | 47 / 2165 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2165 of 2354 (91.97%) | 503404223 (the line of 18:26Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 6.80% is above 5%; unexplained share 0.81% is not` |
| 2014 | 2026-12-31, 18:26:18Z to 18:27:45Z | yes: planned 47, skipped 8, 2443 rows, unmatched 135 of 2589 (5.21%), unexplained 6 (0.23%), `exit=4`; the `diff` prints nothing; file of 15:30Z | 47 / 2443 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2443 of 2633 (92.78%) | 508393151 (the line of 18:27Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 5.21% is above 5%; unexplained share 0.23% is not` |
| 2013 | 2026-12-31, 18:27:54Z to 18:29:26Z | yes: planned 50, skipped 4, 2635 rows, unmatched 82 of 2724 (3.01%), unexplained 13 (0.48%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 50 / 2635 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2635 of 2792 (94.38%) | 513955519 (the line of 18:29Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2012 | 2026-12-31, 18:29:36Z to 18:31:11Z | yes: planned 51, skipped 5, 2399 rows, unmatched 55 of 2454 (2.24%), unexplained 21 (0.86%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 51 / 2399 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2399 of 2522 (95.12%) | 519247551 (the line of 18:31Z) | ten pages listed at 18:45Z; no file says they were read | `exit=0`; items inserted=0 |
| 2011 | 2026-12-31, 18:49:08Z to 18:50:32Z | yes: planned 47, skipped 9, 1864 rows, unmatched 173 of 2077 (8.33%), unexplained 73 (3.51%), `exit=4`; the `diff` prints nothing; file of 15:30Z | 46 / 1864 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 1864 of 2147 (86.82%) | 524179135 (the line of 18:50Z) | no list saved; no file says any was read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 8.33% is above 5%; unexplained share 3.51% is not` |
| 2010 | 2026-12-31, 19:08:26Z to 19:09:57Z | yes: planned 50, skipped 2, 2018 rows, unmatched 85 of 2103 (4.04%), unexplained 22 (1.05%), `exit=0`; the `diff` prints nothing; file of 15:30Z | 50 / 2018 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2018 of 2103 (95.96%) | 526816959 (the line of 19:10Z) | no list saved; no file says any was read | `exit=0`; items inserted=0 |
| 2009 | 2026-12-31, 19:10:07Z to 19:11:32Z | yes: planned 48, skipped 6, 2018 rows, unmatched 190 of 2219 (8.56%), unexplained 12 (0.54%), `exit=4`; the `diff` prints nothing; file of 15:30Z | 47 / 2018 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 2018 of 2221 (90.86%) | 530224831 (the line of 19:11Z) | no list saved; no file says any was read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 8.56% is above 5%; unexplained share 0.54% is not` |
| 2008 | 2026-12-31, 19:11:41Z to 19:12:43Z | yes: planned 34, skipped 13, 1299 rows, unmatched 196 of 1566 (12.52%), unexplained 52 (3.32%), `exit=4`; the `diff` prints only the held clips 256, 243; file of 15:30Z | 34 / 1299 / 0 / 0 | `record: every committed row holds what the apply wrote`, `exit=0` | 1299 of 1701 (76.37%) | 532272831 (the line of 19:12Z) | no list saved; no file says any was read | `exit=0`; items inserted=0; `ALLOWED: unmatched share 12.52% is above 5%; unexplained share 3.32% is not`; held by ruling: meetings=2 rows with a marker=59 |

All sixteen years: 725 meetings applied, 37,355 rows updated, as the table's sums (725 and 37,355); 0 faulted, 0 left alone by the guard, 0 items inserted (C). The sixteen dry runs: 835 meetings, 729 planned, 106 skipped, 37,355 rows that would change, 1,764 of 39,405 rows with a marker unmatched (4.48%), 303 unexplained (0.77%); no year's dry run differs from the table in any figure (A). The apply without `--yes` of every year printed the dry run's figures, `nothing written; --yes writes` and `exit=0` (B). Each `apply-<year>.txt` holds one run, and each record one run: as many `pending` lines as `committed` lines, none without the other, the rows of the `pending` lines the rows of the `committed` lines' `updated`, no `left_alone`, no `inserted`; the ids the record names are the ids the year's plan would change, and the new values in the record are the plan's (C). Each `applied-<year>.jsonl` holds one line a meeting written and no `refused` id (C). Every check printed `still to change=0`, `withheld by the guard=0`, `rows without a marker still to change=0 items to insert=0`, `hold what they held before=0 hold neither=0 missing=0` and no `pending with no committed line` (D). The check counts the rows of skipped meetings too: over the sixteen years 37,355 of 39,898 rows with a marker hold agenda text (93.63%) (D). The only `version_mismatch` meeting is 2011's one (A); the hold file held 1 meeting in 2021 (51 rows with a marker) and 2 in 2008 (59) (D). A year's apply took between 29 seconds (2023) and 95 seconds (2012), by its record's first and last line (E).

Step 3f (ten items against the PDF). `read-ten-<year>.txt` is not a file these steps name; step 3f prints to the terminal. Such a file exists for 2023 (15:36Z), 2022 (18:10Z) and 2021 to 2012 (ten files written within fifteen seconds, 18:45:26Z to 18:45:41Z, fourteen minutes after the apply of 2012), each with ten different item pages, every one a row the year's apply wrote (G). None exists for 2011, 2010, 2009 or 2008. Whether the ten pages of any year were opened and read against the PDF, no file says. Not recorded as done for any year.

The pause after 2023. The pages looked at, and the date: no file says; not recorded as done. `rows-2023-after.txt` is of 15:37:05Z, 17 lines. The next morning: not held. 2022's first record line is of 18:07:31Z the same day, 2 hours 31 minutes after 2023's last, and no night and no daily worker run stood between them. What stood in its place: the operator's words (Decision Log) are that a vote matching job run by hand was running at this pause, and the directing session's entry gives it as `scripts/run_vote_matching.py` from the main checkout, started 16:54Z; nothing it printed is under `$OUT` and the M7 session did not see it. After it, the directing session ran step 4b's lines for the operator, read-only, the same day: `rows-2023-morning.txt` (17:56:19Z) is byte for byte `rows-2023-after.txt`; `check-2023-morning.txt` (17:56:22Z) holds the same lines as `check-2023.txt` and ends `record: every committed row holds what the apply wrote`, `exit=0`; the links lines of 17:55 and 17:56 give `all=35715 active=31990`, `linked=0` and hearings `0`, the figures of 15:29 (F, G); the 36-hour statement printed `(0 rows)` by that entry, and its print is in no file. Which of the three observations that leaves: no new vote link in a meeting before 2024 was seen after a matching run made by hand, not after the worker's nightly run; no hearing tied to an old item (the figure is 0), with the coming-up page not opened by anyone a file names; and the rows of 2023 were unchanged after 2 hours 19 minutes in which, by anything recorded, no ingest ran, so the ingest observation has not been made.

The pause after 2011. Not held. 2010's first record line is of 19:08:26Z, 17 minutes 54 seconds after 2011's last (18:50:32Z) (E). The pages looked at, and the date: no file says; not recorded as done. Saved the same day: `rows-2011-after.txt` (18:53:22Z, 56 lines) and a links line of 18:53 with the figures of 15:29. The next morning, and the date: not yet run; no `rows-2011-morning.txt` and no `check-2011-morning.txt` exists. None of the three observations has been made for this pause.

Step 5 (vacuum and size). `sizes.txt` holds eighteen lines: the starting line, one after each of the sixteen years, and one last line, `2026-12-31 19:28 database=532272831 bytes agenda_items=257343488 bytes (after vacuum)`, which is the size of the line before it (F). The words `(after vacuum)` are not printed by step 5's line as written. The `VACUUM` line's own print is not saved by these steps, so no file says a vacuum ran other than that mark; no size line stands after 2020, 2016 or 2012 beyond the year's own. So: one vacuum, after 2008, by the mark on one line; the three earlier ones are not recorded as run. The largest size on any line is 532,272,831 bytes (507.6 MiB), under the operator's pause of 786,432,000 and the command's stop of 838,860,800; the day added 70,901,760 bytes to the database and 70,926,336 to `agenda_items`.

Step 6 (all sixteen years; the links the next morning). `check-all.txt` is of 19:14:59Z, 86 lines, and has no `exit=` line, so the check's exit status is not recorded. Each of its sixteen `year <year>: meetings=` lines is the line of that year's `check-<year>.txt`; `still to change=0` and `items to insert=0` in every year (G). Its skipped meetings over the sixteen years, by reason: no stored items 43 (0 rows with a marker), no agenda 27 (187), unmatched share above 25% 16 (584), no marker found in the text 11 (44), fetch failed 3 (40), held by ruling 3 (110), number twice in PDF 2 (112), agenda file is the minutes 1 (0) (G). A links line of 19:14 follows the last year, with the figures of 15:29: all six lines of `links.txt` give `all=35715 active=31990`, `linked=0`, hearings `0` (F). The next morning's two lines: not yet run.

Any stop, interruption or undo. None is in the files: no `FAULT`, `STOPPED` or `REFUSED` line in any `apply-<year>.txt`, every `exit=` line of an apply and of a year's check is `exit=0`, no record has a `pending` line without its `committed` line, and no `undo` file exists (C, D, I).

Where the run departed from these steps, each read from the files:

- All sixteen years were applied on one day, 2026-12-31, in the order the steps give, between 15:35:38Z and 19:12:43Z (E). Neither pause waited for a morning.
- Step 3 was not run whole for one year and then the next. The dry run and the apply without `--yes` of fifteen years were made in one pass before the first apply, 2023 down to 2008 between 15:29:47Z and 15:31:00Z; those of 2022 are of 17:56Z, written again by the directing session (its entry), and whether 2022 was in the first pass the files cannot say, since the second writing took the names (E). So for 2021 to 2008 the dry run held to the table was made between 2 hours 44 minutes and 3 hours 41 minutes before the year's apply (E). The apply plans the window again itself, and each year's record names exactly the ids of that earlier plan with its new values (C).
- A file these steps do not name stands in the run directory: `$RUN/apply-years.sh` (18:11:19Z, 49 lines). It runs steps 3d and 3e for each year given, 2021 to 2008 only, with the flags of this runbook; it sends the apply's print to `apply-<year>.txt` with `>>` and the check's to `check-<year>.txt` with `>` (no `tee`), adds the `exit=` lines, refuses a year that already has a record file, stops unless the apply's totals line is the table's and the check ends as step 3e expects, and adds the size line. The M7 session did not run it. The records fit its use: the first record line of each of 2020 to 2012, and of 2009 and 2008, follows the last line of the year before by about ten seconds, with breaks before 2021, before 2011 (18 minutes) and before 2010 (18 minutes) (E). Who started it, and with which years each time, no file says.
- The ten items of step 3f: lists were saved for twelve years and not for the last four, ten of them in one pass after the apply of 2012; no reading is recorded (above).
- `rows-<year>-after.txt` was saved for all sixteen years, where the steps ask for it at the two pauses only: 2023 at 15:37Z, 2022 at 18:10Z, 2021 to 2012 in one pass at 18:45Z, 2011 at 18:53Z, 2010 to 2008 at 19:14Z (E). They are what a next-morning comparison of any year would be made against.
- `rows-2023-after-matching.txt` (17:55:57Z, 17 lines) is a file these steps do not name. It is byte for byte `rows-2023-after.txt` (G). The links line of 17:55 stands beside it; which hand made the two is not established.
- Step 5 after 2020, 2016 and 2012 is not recorded as run, and `check-all.txt` has no `exit=` line (above).
- Step 1's prints were not copied here (above).

Not yet run when this was written, and owed to this Record by whoever runs them, in a commit that says so: the operator's afternoon check of 2026-12-31; the worker's daily run of the night of 2026-12-31 and, after it, the next morning's lines of steps 4b and 6 (the links line and the 36-hour line; the row files and the check where they are run); and the coming-up page.

Added on 2027-01-01 (UTC) by the directing session, from the saved files alone and with no production connection: the afternoon check of 2026-12-31. It was run from the operator's other terminal at 23:05Z (17:05 Central) and is not this session's. It saved `rows-<year>-evening.txt` for each of the sixteen years (23:05:02Z to 23:05:13Z), the statement of step 4a run again, and one more line in `links.txt`. Each of the sixteen evening files is byte for byte the year's `rows-<year>-after.txt` (`cmp`; 17, 50, 45, 56, 51, 49, 51, 50, 54, 50, 53, 56, 56, 51, 52 and 42 lines, 2023 down to 2008), so no row of an item of 2008 to 2023 changed between each year's apply and 23:05Z. The links line of 23:05 reads as the line of 15:29 before the first apply: `all=35715 active=31990`, none of the nine waiting consent votes linked, hearings tied to an item before 2024 `0`. The operator's word on it, to the directing session: "the 505 check int he other terminal went well". Whether the worker's afternoon ingest had run before 23:05Z is in no file (the check read the worker's log for it and printed to that terminal), so this is not yet the ingest observation of step 4b, and it is not a morning after the worker's nightly run. Still owed, as above: the worker's daily run of the night of 2026-12-31 and the next morning's lines of steps 4b and 6, and the coming-up page.

The morning of 2027-01-01, after the worker's runs. Run by the directing session (Claude) at the operator's question, not by the operator's hand, every database session read-only (`SHOW default_transaction_read_only` printed `on`), from the main checkout at `24934ded`; the check the operator had planned for 09:00 Central had left no file. The worker's log (`railway logs --service worker`, read the same morning; the worker's container was started 2026-12-31 15:33Z) shows: `ingest_afternoon` ran 2026-12-31 22:30Z to 22:32Z (`birmingham: found=1033 inserted=1 updated=1032 items=23 votes=0 errors=0`), so the afternoon check of 23:05Z above was made after an ingest; `ingest_all` ran 2027-01-01 12:00Z to 12:07Z and was logged `executed successfully`; `vote_matching` ran 15:00Z to 15:03Z and logged `vote_matching meetings=759 ts=0 sub=0 consent=0`, no link made by any path. At 15:26Z: the statement of step 4a for each of the sixteen years, saved as `rows-<year>-morning-0101.txt` (the name `rows-2023-morning.txt` was left as the file of 2026-12-31 17:56Z), each byte for byte the year's `rows-<year>-after.txt` (`cmp`; 17, 50, 45, 56, 51, 49, 51, 50, 54, 50, 53, 56, 56, 51, 52 and 42 lines, 2023 down to 2008): two ingests and a night on, no row of an item of 2008 to 2023 had changed. The links line, added to `links.txt`: `2027-01-01 15:26 vote links in meetings before 2024: all=35715 active=31990; of the nine waiting consent votes, linked=0; hearings tied to an item before 2024=0`, the figures of 2026-12-31 15:29 before the first apply. The 36-hour statement printed `(0 rows)` (saved, `links-36h-0101.txt`): no vote link was made in a Birmingham meeting before 2024 in the 36 hours that hold every apply and every run of the worker since. `check --record` for 2023 and for 2011 (`check-2023-morning-0101.txt`, `check-2011-morning-0101.txt`) each ended `record: every committed row holds what the apply wrote`, `exit=0`. Step 6's check of all sixteen years, run again and saved with its exit line (`check-all-0101.txt`): `exit=0`, `still to change=0` and `items to insert=0` in every year, and its sixteen `year <year>: meetings=` lines are those of `check-all.txt`. `https://docket.pub/al/birmingham/coming-up/` answered 200 (303,925 bytes); the earliest date among its entries is 2027-01-01 and none is of a year before 2024. So the three observations each pause was for (no vote link made by the daily run in a meeting before 2024, no hearing of an old meeting surfaced, ingest leaving the applied rows as they were) are made once, for all sixteen years, on the morning after the whole apply, and not after each pause as the steps ask. The pages of step 4a, the ten items of step 3f, step 1's prints and three of step 5's vacuums stay as written above: no file says.
