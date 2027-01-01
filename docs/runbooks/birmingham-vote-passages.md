# Birmingham: give every stored minutes vote its own passage, its motion, its declaration, its role and the vote that opened its document

The operator's steps that write, on every Birmingham vote read from the city's minutes (10,241 rows on the export of 2027-01-01), the nine columns the passage reader gives it: `passage` (the stretch of the minutes that is the vote's own, from the line that introduces its document, or from the end of the vote before, to its tally; the consent agenda's capped at its first and last 3,000 characters), `passage_start` and `passage_end` (its offsets into the minutes text), `caption`, `motion_text`, `declared_text`, `vote_role` (`adoption`, `unanimous_consent`, `amend`, `substitute`, `defer`, `reconsider`, `consent_block`, `procedural` or `unknown`), `unit_vote_id` (the vote that opened the document a bare motion acts on) and `passage_reader` (`vote_passage/2`, the reader's version). They are step 3 of the vote-linking effort (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5) and follow the merge of the pull request of plan `birmingham-vote-passages`. What each command does is in `docs/specs/votes.md`, "The reader of a vote's own passage"; why, in decision `0182`. The daily ingest writes the same nine columns for every meeting it takes in from the deploy of step 2 on; these steps give them to the votes stored before it.

None of these steps is a factory session's, and every step that writes is the operator's, from the operator's machine. Nothing below is evidence until it has been run and what it printed is written under "Record" at the end. No step has run on production. Every figure given as expected comes from two rehearsals on other databases, recorded under "What a session ran": the read-only copy of the operator's export of production of 2027-01-01T21:02Z (`docket_pilot_links`, loaded on the development machine; its rows are production's as the re-read left them) and a throwaway database of two seeded meetings; production takes in meetings every day, so each figure a writing step is held to is taken from that day's own dry run and never from this page.

One command line, `scripts/reread_minutes_votes.py passages`, does the reading and the writing. Without `--apply` it is a dry run in a transaction it declares read-only, and the writing line is the dry run's line with `--apply --save FILE --expect N` added. The write is held to the count the operator takes from the dry run, saves the nine columns of every row it is about to change to a file it never writes over, writes one meeting per transaction in one UPDATE that repeats every condition the dry run read (the stored `raw_text` hashed as the plan read it, `minutes_reader` still NULL), rolls a meeting back whole when the statement changes another count of rows than planned, deletes nothing, and has nothing to do when typed a second time. Exit statuses: 0 done (a dry run and `nothing written` included); 1 an unknown city; 2 a save file that exists, a clip the city holds no meeting for, or bad arguments; 3 a refused write (the count was not the one expected, nothing written; or a meeting rolled back, the rest written).

## Before the first step

The outline runs the steps of `docs/runbooks/birmingham-vote-numbers.md` (the numbers recovered from the minutes and the number links ruled wrong) before this one, because they rewrite vote rows, and this page's apply reads each row's `raw_text` as its guard. Its Record must say its steps 1 to 8 ran. On 2027-01-01 it said `Not yet run` of each; until it says otherwise, steps 1 and 2 below may be run (they read, and deploy code the daily ingest needs), and steps 3 to 6 wait. The vote-numbers steps change `resolution_number` and links and not `raw_text`, so an apply made after them is guarded as well as one made before; the order is the outline's, kept so that one change to a vote row is read before the next is made.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export RUN=/home/thinkdarrell/docket-pub-runs/vote-passages
    export CACHE=data/minutes_cache/vote-numbers
    mkdir -p "$RUN" "$CACHE"
    export PGOPTIONS='-c default_transaction_read_only=on'

`$RUN` is a directory outside the repository for the plan files, the figures and the nineteen save files; keep it until the work is accepted. `$CACHE` is the minutes cache the number recovery and the re-read share (`docs/runbooks/birmingham-vote-numbers.md`, `docs/runbooks/birmingham-votes-reread.md`), `minutes-<clip>.txt` files under the checkout, which git ignores; the fetch of step 3 fills it.

`PGOPTIONS` as set above makes every session the terminal opens one that may not write, and it stays set for every line but the writing one of step 5 and the undo. The dry runs, the checks, the `psql` lines and the migration runner's `--status` all run under it. Under it the writing line saves the rows to its save file (a SELECT, which a read-only session allows) and then fails at its first UPDATE with a traceback that ends `psycopg2.errors.ReadOnlySqlTransaction: cannot execute UPDATE in a read-only transaction`, having written nothing to the database; the save file it made records no write, so the writing run is given another save file's name, or that file is removed first.

After any command, `echo "exit=$?"` prints its exit status.

The steps are in order. Steps 1, 3, 4 and 6 write nothing to production. Step 2 is the deploy, which runs migration 054 and carries the daily reader. Step 5 writes, one year at a time, each year after a dry run the operator reads and behind the count it printed. Nothing of the worker's daily work touches the nine columns of a stored vote, so the steps need not fall between two runs of its tasks; a meeting the worker ingests while they run arrives with its nine columns already written by the daily reader, and step 4 reads it as `same` or, while its minutes are not in the cache, not at all.

## Step 1. The starting figures, before the deploy

    env -u PGOPTIONS venv/bin/python -m docket.migrations.runner --status | tail -2
    venv/bin/python scripts/hide_heading_links.py check --city birmingham
    psql "$DATABASE_URL" -At -c "SELECT count(*) AS minutes_votes, count(*) FILTER (WHERE v.minutes_reader IS NULL) AS first_writer FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text';"

All three read only. The runner's `--status` is run with `PGOPTIONS` unset for that one line (`env -u`), because the runner first makes sure its own table exists (`CREATE TABLE IF NOT EXISTS schema_migrations`), which a read-only session refuses with a traceback ending `cannot execute CREATE TABLE in a read-only transaction` and an empty `tail`; it changes nothing else and then lists the migrations. Its last lines are `[pending] 54: docket.migrations.054_vote_passages` and any later migration the merge carries, pending too. The check puts every vote of the city in one of four states (`linked`, `no item`, `source missing`, `waiting`) and counts three kinds of fault; write down its `linked` line, because nothing here changes a link and step 6 expects the same line (on 2026-12-29 it read `linked=4749 (45.1%)`, `docs/runbooks/birmingham-heading-links.md`, Record). The `psql` line counts the Birmingham minutes votes and, of them, the first-writer ones (no minutes reader): on the export of 2027-01-01, `10241|10241`. The figures move with every day's ingest. Exit 0 from each.

## Step 2. Merge, then deploy the web service, then the worker

    git checkout main && git pull
    scripts/deploy.sh --service docket-web
    scripts/deploy.sh --service worker

In that order (`docs/specs/operations.md`, Deploying). The web service's start runs the migrations, so migration `054_vote_passages` is applied by the first deploy: five nullable columns on `votes` (`passage`, `passage_start`, `passage_end`, `unit_vote_id` with its index, `passage_reader`), no row written. The worker carries the daily reader: from its deploy on, `raw_votes_from_parse` in the Granicus adapter reads the passage of each vote of a new meeting's minutes and ingest's `_ingest_votes` stores the nine columns with the vote, the unit by one UPDATE in the same transaction (`docs/specs/votes.md`). It is deployed after the web service and not before, since its INSERT names the new columns.

    railway ssh --service docket-web "cat /app/COMMIT_SHA"
    railway ssh --service worker     "cat /app/COMMIT_SHA"
    env -u PGOPTIONS venv/bin/python -m docket.migrations.runner --status | tail -2
    psql "$DATABASE_URL" -At -c "SELECT count(*) AS minutes_votes, count(passage) AS with_passage, count(passage_reader) AS with_reader, count(unit_vote_id) AS with_unit FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text';"

Each `ssh` prints the commit of the merge or later. The status now lists `[applied] 54`. The count reads `<the step 1 count>|0|0|0`, or with a small `with_passage` when the worker has taken in a meeting since its deploy. Stop if the status still says `[pending] 54`: the web deploy did not run the migration (the heading-links runbook's deploy needed a second try on 2026-12-28, its Record), the `psql` line then ends `ERROR:  column "passage" does not exist`, and the dry run of step 4 ends in a traceback `psycopg2.errors.UndefinedColumn: column v.passage does not exist`, exit 1; deploy again and read the status again before going on.

## Step 3. The cache: the minutes of every archived meeting

    psql "$DATABASE_URL" -At -c "SELECT m.external_id FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.external_id ~ '^[0-9]+$' AND m.meeting_date >= DATE '2008-01-01' ORDER BY m.meeting_date, m.id" > "$RUN/clips.txt"
    wc -l "$RUN/clips.txt"
    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache "$CACHE" --delay 2.0 $(sed 's/^/--clip /' "$RUN/clips.txt")

The first line lists every archived Birmingham meeting (a Granicus clip, a digit id) of 2008 onward, one clip a line: on the export of 2027-01-01, 1,067. The fetch asks the city for the minutes of each meeting in that list whose text the cache does not hold, one request at a time and two seconds apart, and keeps each as `minutes-<clip>.txt`; it writes nothing to the database. It prints one line per meeting, `<date> clip <clip> cached`, `fetched` or `skipped: <reason>`, then `skipped for no PDF with text=<n>; --retry-skipped asks the city for these again` when any was, then `meetings=<m> fetched=<f> cached=<c> skipped=<s>`. Expect `fetched` and `cached` together about 830 to 840 and `skipped` about 230: on 2027-01-01, 159 of the 1,067 meetings had no minutes link (most of 2026, whose minutes are not yet posted) and for 72 no PDF with text came back, twenty of them because the city's link serves a Word file (`docs/research/2027-01-01-vote-links-finish/README.md`, "Found while fetching"). A meeting skipped is not asked for again unless `--retry-skipped` is given. With the recovery's 157 texts already in the cache the fetch takes about half an hour; a run stopped part way is resumed by running the line again. Exit 0.

## Step 4. The dry run, one year at a time, and the stop rule

For each year `<Y>` from 2008 to 2026:

    venv/bin/python scripts/reread_minutes_votes.py passages --city birmingham --cache "$CACHE" --year <Y> --out "$RUN/plan-<Y>.json" --figures "$RUN/figures-<Y>.txt"

It reads the database in a transaction declared read-only and the cached minutes, writes the plan and the figures to the two files (each written over by a second run), and prints

    year=<Y> meetings=<m> read=<r> votes=<v> paired=<p> to write=<N> same=<s> number=<..>% opens=<..>% motion-only=<..>% declared=<..>% unknown=<..>% median=<..> p90=<..> max=<..> bytes=<..>
    all meetings=<m> read=<r> ... (the same line for the years asked, one here)
    not read: no cached text=<n> no minutes link=<n> shares its minutes=<n> reader disagrees=<n>; stored votes not read=<n> not found=<n> units whose opening vote is not paired=<n>
    roles: adoption=<n> unanimous_consent=<n> amend=<n> substitute=<n> defer=<n> reconsider=<n> consent_block=<n> procedural=<n> unknown=<n>
    nothing written

and exit 0. `votes` are the stored minutes votes of the meetings read (a meeting with no cached text, with no minutes link, or whose votes another day's meeting holds word for word is listed and not read); `paired` those found in their minutes, by their stored text or by the first reading; `to write` the paired whose rows do not yet hold the nine values, which is the figure `<N>` step 5 is held to, taken from this run's own line; `same` those that already do (0 before the apply, unless the daily reader wrote the meeting). The shares are of the paired: a number read, the vote opened a document, it opened none and is not procedural, a declaration read, the role `unknown`.

The stop rule. A line `STOP: <Y> paired|declared|unknown outside the pilot's range by more than 2 points` between the year line and the totals means that year's `paired` or `declared` is more than 2 points under the pilot's 99.8%, or its `unknown` more than 2 points over the pilot's 0.4%: stop, write the line down, and read the year's `plan-<Y>.json` before writing anything; the reader or the cache has met something the rehearsals did not. The line is the operator's stop and not the command's: the apply of step 5 does not refuse on it (the rehearsal's seeded year, two meetings with 3 `unknown` votes of 36, printed one and was written all the same), so read before writing. No year of the copy of 2027-01-01 printed one. Stop as well at `reader disagrees` above 0 (the reader read another count of votes than the parser on a text; no column is stored for that meeting, and none was expected), and read before going on if `not found` is well above the copy's for the year: the copy's 12 not found are 2008 clip 230 votes 10716 and 10717, 2009 clip 302 vote 10297 and clip 338 vote 9989, 2010 clip 447 votes 9719 and 9721, 2013 clip 646 vote 7959 and clip 687 vote 7618, 2016 clip 985 vote 5510, 2017 clip 1025 vote 5080, 2018 clip 1133 vote 4195 and 2020 clip 1376 vote 3267, each a stored row whose text is not a vote of the city's file as it stands (its number was corrected or the PDF changed); they keep NULL in the nine columns and plan `birmingham-vote-rulings` lists each with a reason. A vote whose opening vote is not paired (one on the copy, 2019 clip 1152 vote 4056) is written with `unit_vote_id` NULL and counted on the `not read:` line.

The copy's year lines of 2027-01-01, to compare with (`docs/research/2027-01-01-vote-links-finish/passages-figures-2027-01-01.txt` has every figure): `to write` 744 (2008), 762 (2009), 367 (2010), 680 (2011), 615 (2012), 583 (2013), 754 (2014), 776 (2015), 663 (2016), 578 (2017), 543 (2018), 461 (2019), 437 (2020), 416 (2021), 440 (2022), 104 (2023), 440 (2024), 410 (2025), 306 (2026), 10,079 in all of 10,091 votes of 826 meetings read; `paired` 99.5% (2010) to 100.0%; `declared` 99.2% (2009) to 100.0%; `unknown` at most 1.5% (2008); the roles over all years `adoption=6782 unanimous_consent=1941 amend=115 substitute=3 defer=233 reconsider=16 consent_block=801 procedural=159 unknown=29`; 28.6 MB of text. Production's figures differ by the meetings ingested and the rows corrected since; a year whose `to write` is far from the copy's is read before it is written. Several years in one run (`--year 2008 --year 2009 ...`) print one line per year and the totals over them, which is how the copy's `all` line was taken; the writing step below is per year all the same.

## Step 5. The apply, one year at a time, and the second run

For each year, with `<N>` its `to write` from the step 4 line of the same day, the writing line, with `PGOPTIONS` unset for this one line:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/reread_minutes_votes.py passages --city birmingham --cache "$CACHE" --year <Y> --apply --save "$RUN/saved-<Y>.json" --expect <N> --figures "$RUN/apply-<Y>.txt"
    export PGOPTIONS='-c default_transaction_read_only=on'

The `echo` prints `not set`. The apply makes the year's plan again, prints the same four lines as the dry run (with `to write=<N> same=0` on the year line), refuses before anything is written if `<N>` is not that plan's count, saves the nine columns of every row it will write, as they stand, to the save file, and then writes one meeting per transaction, one UPDATE each. Its last line is

    written=<N> refused=0 saved=<the save file>

and exit 0. No row is deleted, no other column is written, and no row of a meeting not read is touched. On the copy the nineteen years took about two minutes together, 10,079 rows.

What makes the operator stop: `expected <N> votes to write where the plan holds <n>; nothing written` (exit 3; the rows moved between step 4 and now: run step 4 for the year again and take `<N>` afresh); one or more lines `refused clip <c>: <n> planned, <m> still as the plan read them; rolled back` and exit 3 (a row of that meeting changed while the command ran, between its plan and its write; the other meetings are written and the refused one is not: run the year's dry run again, which now shows only the refused meeting's rows `to write`, and write them with that count and a new save file's name); `<file> exists and is not written over; name a save file that does not exist` (exit 2, before the database is read; a save file of that name is already there: read it, because it is the record of a write that was made, or of a writing run `PGOPTIONS` stopped, before choosing another name); a traceback ending `cannot execute UPDATE in a read-only transaction` (`PGOPTIONS` was still set; nothing was written, and the save file that was made records no write: unset it and run the line again with another save file's name).

Then the second run, the dry run of step 4 again, read-only, to files of its own so that the plan of step 4 is kept:

    venv/bin/python scripts/reread_minutes_votes.py passages --city birmingham --cache "$CACHE" --year <Y> --out "$RUN/plan-<Y>-after.json" --figures "$RUN/figures-<Y>-after.txt"

Its year line reads `to write=0 same=<N>` with the other figures as before, and it ends `nothing written`, exit 0. The writing line typed again as it stands is refused on its save file (exit 2), which is the guard and not a fault; typed with a new save file's name and `--expect 0` it too ends `nothing written` and makes no file. Keep every save file: the undo is written from them.

## Step 6. The check after

    venv/bin/python scripts/hide_heading_links.py check --city birmingham
    psql "$DATABASE_URL" -At -c "SELECT count(*) AS minutes_votes, count(passage) AS with_passage, count(passage_reader) AS with_reader, count(unit_vote_id) AS with_unit, count(*) FILTER (WHERE passage LIKE '%% [... %%') AS consent_capped, sum(length(passage)) AS characters FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text';"
    psql "$DATABASE_URL" -At -c "SELECT coalesce(vote_role, 'NULL'), count(*) FROM votes v JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND v.source = 'minutes_text' GROUP BY 1 ORDER BY 2 DESC;"
    psql "$DATABASE_URL" -At -c "SELECT count(*) FROM votes v JOIN votes u ON u.id = v.unit_vote_id WHERE v.meeting_id <> u.meeting_id;"

All read only. The check prints the `linked` line of step 1 unchanged and `check: ok`, exit 0: no link was made, hidden or moved. The first `psql` line counts the votes with a passage (the sum of the nineteen `written` figures, plus any the daily reader wrote), with a reader, with a unit, the consent blocks stored capped and the characters stored: on the copy after its apply, `10241|10079|10079|2143|798|28473060`. The second prints one line per role; on the copy `adoption 6782`, `unanimous_consent 1941`, `consent_block 801`, `defer 233`, `NULL 162` (the 150 votes of meetings not read and the 12 not found), `procedural 159`, `amend 115`, `unknown 29`, `reconsider 16`, `substitute 3`. The third is the cross-check that no unit points into another meeting: `0`. Stop at `check: FAILED` (a link changed, which nothing here does: read which fault is above 0), at a unit count in another meeting above 0, or at a count of passages that is not the sum written.

## Step 7. Record

Write under Record what each step printed, with the date, and the sum of the `written` figures. In `docs/DEBT.md`, rewrite row `D277` to what is left once production holds the columns, and in `docs/specs/votes.md` replace the sentence of "The reader of a vote's own passage" that says the backfill has not run on production.

## Undo

Each year's apply saved the nine columns of every row it was about to write, as they stood, before it wrote them, to `$RUN/saved-<Y>.json`: a JSON object `{"slug": "birmingham", "expect": <N>, "columns": [<the nine>], "meetings": [{"meeting_id", "clip", "meeting_date", "votes": [<row>, ...]}, ...]}`, each row the vote's `id`, `meeting_id` and the nine columns (NULL, every one, for a row written by this runbook's first apply). The undo of a year is one statement run from that file, in the committed file `docs/runbooks/birmingham-vote-passages-undo.sql`, with `PGOPTIONS` unset:

    unset PGOPTIONS
    psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f docs/runbooks/birmingham-vote-passages-undo.sql
    export PGOPTIONS='-c default_transaction_read_only=on'

The file's first line reads the rows of the save file into a `psql` variable through `jq` (`\set rows` and a backquoted command, so no command-line length limit applies, and `:'rows'` then quotes them as one SQL literal, apostrophes and all); its statement is, in full,

    UPDATE votes v SET passage = s.passage, passage_start = s.passage_start, passage_end = s.passage_end, caption = s.caption, motion_text = s.motion_text, declared_text = s.declared_text, vote_role = s.vote_role, unit_vote_id = s.unit_vote_id, passage_reader = s.passage_reader FROM json_populate_recordset(NULL::votes, :'rows'::json) AS s WHERE v.id = s.id AND v.meeting_id = s.meeting_id AND v.passage_reader IS DISTINCT FROM s.passage_reader;

It prints `UPDATE <n>`, n the number of rows the file holds whose `passage_reader` is not the saved one, which after the apply is every row the apply wrote (`<N>`) and none that a refused meeting left unwritten; run a second time it prints `UPDATE 0`. It touches no row of another meeting than the file names and deletes nothing. After it the year's dry run (step 4) shows `to write=<N>` again, and the check of step 6 reads as before. For one vote, run the statement with `AND v.id = <id>` added, from a copy of the file. The undo of every year is the same line once per save file.

Migration 054 has a down path (`venv/bin/python -m docket.migrations.runner --down 54`), which drops the five columns and the index and with them every passage, unit and reader version, and leaves `caption`, `motion_text`, `declared_text` and `vote_role` as the apply set them; it is not part of any step here.

## What a session ran

On 2027-01-01 (UTC) the session that wrote these steps (M4 of plan `birmingham-vote-passages`, Claude) ran every command line above but seven against a throwaway database built from the migrations by `tools/test-db --suffix rehearsal` (`docket_test_0d19321c_rehearsal`, migrations 001 to 055), from a script file that exits unless the database's name begins `docket_test_`, with `$RUN` a scratch directory and `$CACHE` the development machine's cache of the city's minutes (`/home/user/docket-pub-runs/vote-links/cache/minutes`, fetched 2027-01-01). The seven not run: the `export` of the production address, `git checkout main && git pull`, the two `scripts/deploy.sh` lines and the two `railway ssh` lines. The database held the city's row as migration 002 seeds it and two meetings of the development class (`docs/research/2027-01-01-vote-links-finish/meeting-classes.tsv`): clips 104 (2008-03-18, 9 votes) and 115 (2008-03-25, 27 votes: one unanimous-consent pair and five bare motions on documents introduced earlier), their votes stored from the cached texts through `raw_votes_from_parse` and the eleven columns ingest wrote before the passage columns, every passage column NULL, as production's rows stand. Migration 054 was taken down for step 1 and put back for step 2 (`--down 54`, then the runner), to stand for the deploy. The whole transcript is `docs/research/2027-01-01-vote-links-finish/passages-rehearsal-2027-01-01.txt`. None of it shows what production holds; it shows that each line starts, reads the cache and the database, and prints what the steps say.

In the steps' order, with `PGOPTIONS` set and unset as the steps say, `<Y>` 2008:

- Step 1, migration 054 down: the runner's status as first written, under `PGOPTIONS`, ended in `cannot execute CREATE TABLE in a read-only transaction`, the runner's exit 1 hidden by the `tail`, which is why the line carries `env -u PGOPTIONS`; so run, `[pending] 54: docket.migrations.054_vote_passages`, `[applied] 55: docket.migrations.055_ruling_reasons` (the throwaway database had the merge's later migration, which does not depend on 054). The check: `city=birmingham votes=36`, `linked=0 (0.0%)`, `no item=0 (procedural=0, off_agenda=0)`, `source missing=36`, `waiting=0`, the three faults `=0`, `check: ok`, exit 0. The count: `36|36`. Run before the migration was back, the step 2 count line printed `ERROR:  column "passage" does not exist`, exit 1, and the dry run a traceback ending `psycopg2.errors.UndefinedColumn: column v.passage does not exist`, exit 1.
- Step 2, the runner in place of the deploy: `Applying migration 54: docket.migrations.054_vote_passages`, `Applied migration 54`, `All migrations applied.`; the status `[applied] 54`, `[applied] 55`; the count `36|0|0|0`.
- Step 3: `clips.txt` held 2 lines; the fetch printed `2008-03-18 clip 104 cached`, `2008-03-25 clip 115 cached`, `meetings=2 fetched=0 cached=2 skipped=0`, exit 0; no request was made.
- Step 4: `year=2008 meetings=2 read=2 votes=36 paired=36 to write=36 same=0 number=44.4% opens=83.3% motion-only=13.9% declared=100.0% unknown=8.3% median=1302 p90=6418 max=37216 bytes=74KB`, then `STOP: 2008 unknown outside the pilot's range by more than 2 points` (3 of 36 votes `unknown`: a zoning motion whose words the reader has no kind for, a motion `to Lay "A Resolution ..."` on the table with the title between the verb and the table, and a motion `to call for a Division of the question`; two meetings are no year, and the line shows the stop rule's form), the `all` line with the same figures, `not read: no cached text=0 no minutes link=0 shares its minutes=0 reader disagrees=0; stored votes not read=0 not found=0 units whose opening vote is not paired=0`, `roles: adoption=26 unanimous_consent=1 amend=0 substitute=0 defer=2 reconsider=0 consent_block=2 procedural=2 unknown=3`, `nothing written`, exit 0; `plan-2008.json` (121 KB) and `figures-2008.txt` written. `<N>` 36.
- Step 5: the writing line with `PGOPTIONS` still set wrote `saved-2008.json` (36 rows, every value null) and ended `psycopg2.errors.ReadOnlySqlTransaction: cannot execute UPDATE in a read-only transaction`, exit 1, `count(passage)` still 0; typed again as it stood it printed `.../saved-2008.json exists and is not written over; name a save file that does not exist`, exit 2. With `PGOPTIONS` unset (`echo` printed `not set`) and the save file named `saved-2008-2.json`: the four lines of step 4 again, the `STOP` line among them (the apply does not refuse on it), and `written=36 refused=0 saved=$RUN/saved-2008-2.json`, exit 0; the save file held `expect` 36, the nine columns and 36 rows, every value null. The second run: `year=2008 meetings=2 read=2 votes=36 paired=36 to write=0 same=36 ...`, `nothing written`, exit 0; the writing line typed again as it stood, exit 2 on its save file; with a third save file's name and `--expect 0`, `nothing written`, exit 0, and no file made.
- Step 6: the check as in step 1 (`linked=0 (0.0%)`, `check: ok`, exit 0); the counts `36|36|36|5|2|73507` (36 passages, 36 readers, 5 units, 2 consent blocks capped, 73,507 characters); the roles `adoption 26`, `unknown 3`, `consent_block 2`, `defer 2`, `procedural 2`, `unanimous_consent 1`; units in another meeting `0`. The five units: `115-vote-7` (adoption) on `115-vote-6` (adoption), `115-vote-16` (adoption) on `115-vote-15` (procedural: the motion to cut off debate that stands between the resolution's introduction and its vote is read as opening the document, `D277`), `115-vote-19` (unknown) on `115-vote-18` (defer), `115-vote-21` (adoption) on `115-vote-20` (defer) and `115-vote-27` (adoption) on `115-vote-26` (unanimous_consent), each opening vote's passage beginning `The following resolution was introduced by`.
- Undo, with `PGOPTIONS` unset, the `psql -f` line on `saved-2008-2.json`: `UPDATE 36`, exit 0; a second time, `UPDATE 0`. After it every one of the nine columns was NULL on all 36 rows (`36|0|0|0|0|0|0|0`: votes, passage, reader, unit, role, caption, motion, declaration). The dry run then printed step 4's lines again, `to write=36 same=0` and `nothing written`, exit 0, and its plan file differed from step 4's in no line.

The database was then dropped.

On the copy of production (`docket_pilot_links`, 10,241 minutes votes, loaded on the development machine from the operator's export of 2027-01-01T21:02Z), the M3 session of the plan ran the dry run and the apply of every year on 2027-01-01 (21:41Z to 21:48Z; `docs/research/2027-01-01-vote-links-finish/passages-figures-2027-01-01.txt`): 10,079 rows written, `refused=0` in every year, the second run `to write=0 same=10079`. The M4 session ran the second run over all nineteen years again at 22:30Z, read-only: `all meetings=1067 read=827 votes=10101 paired=10089 to write=10 same=10079 number=71.1% opens=77.5% motion-only=21.3% declared=99.9% unknown=0.3% median=1231 p90=11798 max=304520 bytes=28.6MB`, `nothing written`, exit 0, with 2013 `read=45 ... to write=10 same=583`: the minutes of clip 643 (2013-02-19, ten votes) had been cached by another session at 22:21Z, after M3's runs, so a meeting not read for want of a text is written by the next run once its text is in the cache, and the copy holds those ten rows unwritten. The undo has run on the throwaway database alone, never on the copy or on production.

What stands behind the lines that tell whether a step worked is tests on seeded rows (`tests/services/test_vote_passages_runbook.py`). `test_the_runbooks_command_lines_run_as_written` reads this file, takes every line that begins `venv/bin/python scripts/`, holds the list to the six above (the check twice, the fetch, the dry run, the apply, the second run), and runs each but the fetch in order with its flags and the test's city, cache, directory, year and figure in place of this page's, in a session that may not write for every line but the apply: the check's lines before and after (the same), the dry run's lines and its two files, the apply first with `PGOPTIONS` still set (the save file written, the first statement refused, nothing written) and then written (`written=7 refused=0`), the second run's `to write=0 same=7`, then the undo statement read from `docs/runbooks/birmingham-vote-passages-undo.sql` and run on the save file (7 rows, the nine columns NULL again), the dry run showing `to write=7` once more, and the undo a second time changing no row. `test_the_undo_is_one_statement_that_the_runbook_shows_in_full` holds the undo file to its `\set` line and one UPDATE of the nine columns, quoted on this page word for word. So a command line changed here is a test that fails. The fetch line is held to its shape and not run, since it asks the city for its minutes.

Lines no test runs: the `export`, `mkdir`, `env -u`, `unset` and `echo` lines; the `psql` lines of steps 1, 3 and 6 and the undo's `psql -f` line (run by this session as above; the tests run the undo's statement); the `git`, `scripts/deploy.sh` and `railway` lines. Not run by any session: anything that writes to production, and anything at all against production.

## Record

No step has run on production.

Step 1. Not yet run.

Step 2. Not yet run.

Step 3. Not yet run.

Step 4. Not yet run.

Step 5. Not yet run.

Step 6. Not yet run.

Step 7. Not yet run.
