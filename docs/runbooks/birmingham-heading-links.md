# Birmingham: hide the vote links to agenda headings, mark the votes ruled to have no item, and take the true baseline

The operator's steps that take off the pages every Birmingham vote link that points at an agenda heading (`ROLL CALL`, `REQUEST FROM THE PUBLIC`, `OLD AND NEW BUSINESS` and the like: a stored row with no leading item marker and no description), lock as manual the few such links a written ruling keeps, mark the votes a written ruling says have no agenda item, and then read the share of Birmingham's votes that are linked, which is the baseline the later steps of the vote-linking effort are measured against. They follow the merge of the pull request of plan `birmingham-vote-links-stop-the-damage`. What each command does is in `docs/specs/votes.md`, "Headings, hidden links and votes with no item"; why, in decisions `0161`, `0162` and `0163`.

None of these steps is a factory session's, and every step that writes is the operator's, from the operator's machine. Nothing below is evidence until it has been run and what it printed is written under "Record" at the end. Steps 1 to 7 were run on production on 2026-12-28 and 2026-12-29 and step 8 was written on 2026-12-29; the Record holds what each printed. Every figure given as seen on production in the steps comes from three read-only runs of 2026-12-28, recorded under Record; production takes in meetings and matches votes every day, so each figure a writing step is held to is taken from that day's own listing and never from this page.

One command line, `scripts/hide_heading_links.py`, does all of it, with four commands. `list` and `check` never write. `apply` and `no-item` write only when given `--yes`; without it each is a dry run in a transaction it declares read-only, and the writing line is the dry run's line with `--yes` added. Each write is held to a count the operator gives on the command line, saves the rows it is about to change to a file it never writes over, deletes nothing, and prints `nothing to do` when typed a second time. Exit statuses: 0 done (a dry run, `nothing to do` and `check: ok` included); 1 an unknown city; 2 a rulings file that is missing or does not parse, a save file that exists, or `no-item --yes` without `--expect` and `--save`; 3 a refused write, nothing written; 4 a check that found a fault.

## The two files of written rulings

`docs/runbooks/birmingham-heading-links-kept.md` (steps 3 and 4) holds one line for each link to a heading that is kept, `- vote <vote id> item <item id> | keep | <reason>`. `docs/runbooks/birmingham-votes-no-item.md` (step 5) holds one line for each vote ruled to have no agenda item, `- vote <vote id> | procedural | <reason>` or `- vote <vote id> | off_agenda | <reason>`.

As committed by the plan, the first holds 17 lines and the second 23. They were proposed by Claude on 2026-12-28 from that day's read-only listing, and on 2026-12-28 the operator read both and approved them as they stand. The operator's approval of each file, by merging it as it stands or by editing it first, is what makes its lines rulings. Read both before step 3, against the listing's `--out` file: for a kept link, the row's title and the vote's text; for a vote with no item, the motion in the last words before its tally. Strike a line that does not read right, add one for a link or a vote that does, and commit the file as edited before the step that reads it. A file with no ruling line is a valid file.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export RUN=/home/thinkdarrell/docket-pub-runs/heading-links/after-merge
    mkdir -p "$RUN"
    export PGOPTIONS='-c default_transaction_read_only=on'

`$RUN` is a directory outside the repository for the listing's files and the two save files; keep it until the work is accepted. The files of the read-only runs of 2026-12-28 are one directory up and are not written over by anything below.

`PGOPTIONS` as set above makes every session the terminal opens one that may not write, and it stays set for every step but two lines. `check`, `list`, both dry runs and the `psql` line of the baseline all run under it. Only `apply --yes` (step 4) and `no-item --yes` (step 5) need it unset; each of those steps says so, unsets it on the line before, and sets it again on the line after. Under it either writing line fails on its first locking read with a traceback that ends `psycopg2.errors.ReadOnlySqlTransaction: cannot execute SELECT FOR UPDATE in a read-only transaction`, having written nothing and made no file. The undo statements at the end also need it unset.

After any command, `echo "exit=$?"` prints its exit status.

The steps are in order. Steps 1, 3, 6 and 7 write nothing to production. Step 2 is the deploy, which runs migration 053. Step 4 hides links and step 5 marks votes, each only with `--yes`, each after a dry run the operator reads. Steps 4 and 5 are best done in one sitting, and steps 3 to 6 between two runs of the worker's daily `vote_matching` task: a vote the daily matching files in between changes the listing's count (the apply then refuses, and step 3 is run again) or reads `has an active link, left alone` in step 5.

## Step 1. The starting figures, before the deploy

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    psql "$DATABASE_URL" -f docs/research/2026-12-26-vote-link-baseline/counts.sql

Both read only. The first puts every vote of the city in one of four states (`linked`, `no item`, `source missing`, `waiting`), by year as well, and counts three kinds of fault. The second is the baseline of `docs/research/2026-12-26-vote-link-baseline/`: agenda items with an active vote link and votes with one, by year; its `votes_linked_to_item` on the `all` row is the check's `linked`.

Before the deploy the database has no migration 053, and the check says so: `no item=not available`, the last two faults `not available`, the line `migration 053_vote_link_reasons is not applied: no vote can be marked and no link can carry a reason`, then `check: FAILED` and exit 4, on the links to a heading alone. Run on production on 2026-12-28 (Record), it printed:

    city=birmingham votes=10520
    linked=6537 (62.1%)
    no item=not available
    source missing=305
    waiting=3678
    an active link to a heading=3577
    an active link and a no-item reason=not available
    an active link that carries a reason=not available
    migration 053_vote_link_reasons is not applied: no vote can be marked and no link can carry a reason
    check: FAILED

with one line per year between `waiting` and the faults, and exit 4. Those are the starting figures of the effort. If days have passed, run both lines again and keep what they print: the figures move with every day's ingest. Before the merge the script is only in the plan's worktree (`.claude/worktrees/birmingham-unlinked-votes`), where the run of 2026-12-28 was made; after the merge and before the deploy it runs from the main checkout and prints the same lines. Exit 4 here is expected and is not a stop.

## Step 2. Merge, then deploy the web service, then the worker

    git checkout main && git pull
    scripts/deploy.sh --service docket-web
    scripts/deploy.sh --service worker

In that order (`docs/specs/operations.md`, Deploying). The web service's start runs the migrations, so migration `053_vote_link_reasons` is applied by the first deploy: three nullable columns (`vote_agenda_items.deactivated_reason`, `votes.no_item_reason`, `votes.vote_role`), no row written. The worker's matcher reads `votes.no_item_reason`, so the worker is deployed after the web service and not before. From the worker's deploy on, the daily matching files no vote under a heading, does not rewrite a hidden link, and passes over a marked vote; it is deployed before anything is hidden so that the votes step 4 leaves without a link are taken up by the new rules and not the old.

    railway ssh --service docket-web "cat /app/COMMIT_SHA"
    railway ssh --service worker     "cat /app/COMMIT_SHA"

Each prints the commit of the merge or later. Then the check again:

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year

Expect `no item=0 (procedural=0, off_agenda=0)`, the last two faults `=0`, no `migration` line, and still `check: FAILED`, exit 4, on `an active link to a heading=`. Stop if the `migration ... is not applied` line is still printed: the web deploy did not run the migration, and neither writing step will run without it (each refuses with exit 3, `refused: this database has no column ...; nothing written`).

## Step 3. The listing, and the two figures

    venv/bin/python scripts/hide_heading_links.py list --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --top 40 --out "$RUN/heading-links.jsonl" --propose "$RUN/heading-links-proposed.md"

It writes nothing to production; its last line is `nothing written`. Its first line is

    city=birmingham links to a heading=<n> (one-to-one=<a>, consent=<b>, video=<c>, other=<d>) votes=<v> headings=<h> meetings=<m> to hide=<N> to keep=<K>

and the two figures at its end, `<N>` and `<K>`, are what step 4 is held to. Take both from this run's own first line. On 2026-12-28, with the 17 proposed rulings, the line ended ` to hide=3560 to keep=17` (Record); that is not the figure to type, since production moves daily and the rulings file may have been edited since. `<K>` is the number of `keep` lines in the rulings file that name a link the listing holds.

Then the forty headings with the most links, one line each, a line counting the rest, the line `likely procedural: ...`, the line `after the hide, the daily matching would file: none=<n>, resolution_number=<n>, item_number=<n>, structured_fact=<n>, text_similarity=<n>, consent block=<n>, has another active link=<n>` (keep it: step 7 compares the next day with it; for a meeting held before 2024-01-01 the daily matching asks the resolution-number tier and nothing after it, so the `structured_fact` and `text_similarity` figures of this line count only votes of meetings of 2024 and later, and a vote of an older meeting that either would have filed is under `none`), and, before the last line, one line `ruling for a link not listed: vote <id> item <id>` for each `keep` ruling that names a link the listing does not hold. `--out` holds one JSON object per link, each saying whether it is `kept`; `--propose` holds the votes the listing itself proposes as `procedural` on its two signs. Both files are written over by a second run.

Read the heading lines: every large group should be a heading a reader would call one. Read the `--out` objects of any group that reads as business. Stop, before step 4, at any `ruling for a link not listed` line: the ruling names a link that is no longer active, no longer on that item, or already manual; find out which before going on, and strike the line or leave it knowingly. If the rulings file is edited, commit it and run this step again.

## Step 4. Hide the links, and lock the kept as manual

The dry run, with the two figures of step 3:

    venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --expect-hide <N> --expect-keep <K> --save "$RUN/heading-links-saved.json"

It writes nothing and makes no file. Expect

    to hide=<N> expected=<N>
    to keep=<K> expected=<K>
    nothing written; --yes writes

and exit 0. If it prints `refused: the listing is not the one expected; nothing written` (exit 3), the links changed between step 3 and now, most likely by the worker's matching: run step 3 again and take the figures afresh. Then the writing run, the same line with `--yes`, with `PGOPTIONS` unset for this one line:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --expect-hide <N> --expect-keep <K> --save "$RUN/heading-links-saved.json" --yes
    export PGOPTIONS='-c default_transaction_read_only=on'

The `echo` prints `not set`. The apply makes the listing again inside the transaction that writes, reads the listed rows under a lock, saves them whole to the save file, and then runs two statements: one sets `is_active` false and `deactivated_reason` `heading` on the `<N>` links, one sets `is_manual` true on the `<K>` kept. Its last line is

    hidden=<N> kept as manual=<K> saved=<the save file>

and exit 0. No row is deleted and no other column is written. How long it takes on production is not observed: no session has run the apply against production or a copy of it, and the nearest figure is the read-only listing, which was run there on 2026-12-28. While it runs it holds a row lock on every listed link, so the worker's matching, if it writes one of those rows in that time, waits for the commit.

What makes the operator stop: `refused: <n> rows would change where <m> were listed; rolled back` (exit 3; a link changed while the command ran, nothing is written and the save file is removed: run step 3 again); `... exists and is not written over; name a save file that does not exist` (exit 2; a save file of that name is already there: read it before choosing another name, because it is the record of a write that was made); a traceback ending `cannot execute SELECT FOR UPDATE in a read-only transaction` (`PGOPTIONS` was still set; nothing was written, no file was made; unset it and run the line again).

Run the writing line a second time, as it stands; with nothing left to hide it reads only, so it runs with `PGOPTIONS` set again. It prints one line `ruling for a link not listed: vote <id> item <id>` for each of the `<K>` links just kept, which are manual now and so no longer listed, and then `nothing to do`, exit 0; that is the expected output and not a fault, and the save file is as the first run left it. Keep the save file: the undo is written from it.

## Step 5. Mark the votes ruled to have no item

After step 4 and not before: a vote whose link to a heading is still active reads `has an active link, left alone`. The first dry run, which gives the figure:

    venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md

It writes nothing. It prints `rulings=<n> procedural=<a> off_agenda=<b>`, one line `vote <id>: <state>` for each ruling in the file's order, `would mark=<M>` and `nothing written; --yes writes`. Read every line. The states are `would mark procedural` or `would mark off_agenda`; `has an active link, left alone` (the worker's matching has filed the vote since the hide, or the vote holds another link: write it down, and read where the vote is filed before ruling again); `already marked <reason>`; `already marked <reason>, ruled <other>; left alone` (the file and the database disagree: a mark is never written over, so to change one, clear it with the undo statement below and run again); `no such vote`; and `not a vote of birmingham without a minutes reader, left alone`. Stop at either of the last two and find out why. What the 23 proposed lines print on production has not been observed.

Then the dry run held to the figure, and the writing run, the same line with `--yes`, with `PGOPTIONS` unset for that one line:

    venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md --expect <M> --save "$RUN/votes-no-item-saved.json"
    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md --expect <M> --save "$RUN/votes-no-item-saved.json" --yes
    export PGOPTIONS='-c default_transaction_read_only=on'

The first of the two ends `would mark=<M> expected=<M>` and `nothing written; --yes writes`, and makes no file. The second saves the `<M>` vote rows whole to the save file and then, in one statement, sets `votes.no_item_reason` and no other column on the votes that are still the city's, without a minutes reader, unmarked and without an active link. Its last line is

    marked=<M> saved=<the save file>

and exit 0. The stops are the apply's: `refused: the count is not the one expected; nothing written` (exit 3; run the first dry run again), `refused: <n> rows would change where <m> were to be marked; rolled back` (exit 3), a save file that exists (exit 2), a traceback ending `cannot execute SELECT FOR UPDATE in a read-only transaction` (`PGOPTIONS` still set). When no ruling can be applied the command prints `nothing to do` in place of the `would mark` line and exits 0, with or without `--yes`; the lines above it say why for each vote.

Run the writing line a second time; it too runs with `PGOPTIONS` set again. Each vote the first run marked reads `already marked <reason>`, and the last line is `nothing to do`. Keep the save file.

## Step 6. The check, and the baseline before the next daily matching

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    psql "$DATABASE_URL" -f docs/research/2026-12-26-vote-link-baseline/counts.sql

Expect of the check `an active link to a heading=0`, `an active link and a no-item reason=0`, `an active link that carries a reason=0`, `check: ok` and exit 0, with `no item=<M> (procedural=<a>, off_agenda=<b>)` as step 5 marked them. A kept link is manual and is not a fault. Stop at `check: FAILED` (exit 4) and read which fault is above 0: a link to a heading that the worker's matching or another writer made since step 4 (run step 3 to see it), a marked vote that has an active link, or an active link that still carries the reason it was once hidden for (the undo below was run without clearing the reason, or the older undo sentence of another runbook was).

The `linked` line of this run is the true baseline: the share of Birmingham's votes with an active link once no link points at a heading. It is lower than the 62.1% of step 1, and that drop is the point. By the listing of 2026-12-28, 1,831 votes held a one-to-one link to a heading and no other active link (the `none`, `resolution_number`, `structured_fact` and `text_similarity` figures of its `after the hide` line with the 17 rulings: 1495, 1, 70 and 265), so `linked` is expected lower by about that many, and by any consent or video vote whose every link was to a heading, which the listing does not count apart; nobody has observed the figure. Those four figures are what was seen on 2026-12-28 and stay as that day's record. The rule has changed since (2026-12-28, decision `0167`): the shared-facts and title's-words tiers are not asked for a meeting held before 2024-01-01, so the votes of such meetings that the hide frees stay `waiting`, and the baseline is not then raised the next day by links those two tiers make for them. Write the check's lines and the baseline's two `all` rows under Record with the time, before the worker's next `vote_matching` run, which moves them.

## Step 7. The next day, after the worker's daily matching

After the worker's task `vote_matching` has run (it calls `match_all_unmatched`, which takes up every vote left with no active link and no mark):

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    psql "$DATABASE_URL" -f docs/research/2026-12-26-vote-link-baseline/counts.sql

Expect `check: ok` and exit 0 again, with `an active link to a heading=0`: the matcher files nothing under a heading. Stop if that figure is above 0, and run step 3's line to see the links. Write beside step 6's figures how `linked` moved, and compare the rise with the `after the hide, the daily matching would file` line of step 3: the votes it counted under `resolution_number`, `structured_fact` and `text_similarity` are the ones the old text rules were expected to file under a real item the next day (336 by the listing of 2026-12-28 with the 17 rulings), and the votes under `none` stay `waiting`. A vote marked in step 5 is not filed. Those refiled links are made by the rules the diagnosis found weak (`docs/research/2026-12-27-unlinked-votes-diagnosis/README.md`); they are not this runbook's to judge, and the later steps of the effort rematch every vote.

Since 2026-12-28 (decision `0167`, after the listing above was run) the matcher asks neither the shared-facts tier nor the title's-words tier for a meeting held before 2024-01-01. So for meetings before 2024 the freed votes stay `waiting`, and only the resolution-number tier may file one the next day; a vote of a meeting of 2024 or later is filed as before. The 336 of 2026-12-28 (265 by `text_similarity`, 70 by `structured_fact`, 1 by `resolution_number`) is the record of what the old rule would have done and is not the rise to expect: expect the rise to be the `resolution_number`, `structured_fact` and `text_similarity` figures of the line step 3 printed on the day, which is run after the deploy and so by the new rule. How many of the 336 were in meetings of 2024 or later was not counted on 2026-12-28. Stop and read if `linked` rose by more than that line said: a link by `structured_fact` or `text_similarity` made after the deploy in a meeting before 2024 is one the matcher should not have made (`SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND vai.is_active AND vai.match_method IN ('structured_fact', 'text_similarity') AND m.meeting_date < DATE '2024-01-01' AND vai.created_at > '<the time of the deploy>'` is expected to print 0).

## Step 8. Record

Write under Record what each step printed. In `GOALS.md`, Known unknowns, replace the sentence that says the true baseline is not yet taken with step 6's figure and its date. Then, in `docs/DEBT.md`, delete row `D266` or rewrite it to what is left.

## Undo

Each write saved the rows it changed, whole and as they stood, before it changed them. The save files are JSON objects: `{"slug": "birmingham", "hidden": [<row>, ...], "kept_as_manual": [<row>, ...]}` for step 4 and `{"slug": "birmingham", "marked": [<row>, ...]}` for step 5, each row every column of its table. The undo statements take their ids from those lists. Each is one statement and changes nothing more when run a second time; each needs `PGOPTIONS` unset (`unset PGOPTIONS` first, and set it again afterwards).

The marks of step 5, first if both are undone (a vote that is both linked and marked is a fault of the check):

    psql "$DATABASE_URL" -c "UPDATE votes SET no_item_reason = NULL WHERE id = ANY('{$(jq -r '.marked | map(.id) | join(",")' "$RUN/votes-no-item-saved.json")}');"

The hide of step 4, good until the matcher has given a vote another link (after that the vote would hold both; read step 7's figures first):

    psql "$DATABASE_URL" -c "UPDATE vote_agenda_items SET is_active = TRUE, deactivated_reason = NULL, updated_at = NOW() WHERE id = ANY('{$(jq -r '.hidden | map(.id) | join(",")' "$RUN/heading-links-saved.json")}') AND NOT is_active AND deactivated_reason = 'heading';"

The kept links of step 4:

    psql "$DATABASE_URL" -c "UPDATE vote_agenda_items SET is_manual = FALSE, updated_at = NOW() WHERE id = ANY('{$(jq -r '.kept_as_manual | map(.id) | join(",")' "$RUN/heading-links-saved.json")}') AND is_manual;"

Each prints `UPDATE <n>`, n the number of rows the list holds; run a second time, the two statements on links print `UPDATE 0`, and the statement on votes prints the same n, having set NULL where NULL already stood. For one link or one vote, the same statement with `id = <id>` in place of the `ANY`. The undo of the hide clears `deactivated_reason` as it sets `is_active`; a statement that sets `is_active = TRUE` alone leaves an active link that carries a reason, which the check counts as a fault. No code path brings back a link hidden as `heading`, so these statements are the only way. After any undo, run the check of step 6 and write down what it prints.

Migration 053 has a down path (`venv/bin/python -m docket.migrations.runner --down 53`), which drops the three columns and with them every reason and every mark, leaving each link as active or hidden as it was; it is not part of any step here.

## What a session ran

On 2026-12-28 (UTC) the session that wrote these steps (M8 of the plan, Claude) ran every command line above but five against a throwaway database built from the migrations by `tools/test-db`, from a script file that exits unless the database's name begins `docket_test_`, with `$RUN` a scratch directory: twice, first with no vote in the database and then with one seeded Birmingham meeting that holds the very vote and item ids the two committed rulings files name (17 kept links to 13 marker-less rows, the 23 ruled votes each linked to a `ROLL CALL` row, one more vote linked to that row, one vote linked to a real item, one vote with no link). The five not run: the `export` of the production address, `git checkout main && git pull`, the two `scripts/deploy.sh` lines and the two `railway ssh` lines. Migration 053 was taken down for step 1 and put back for step 2 (`venv/bin/python -m docket.migrations.runner --down 53`, then the runner again), to stand for the deploy. None of it shows what production holds; it shows that each line starts, reads the committed files, and prints what the steps say.

With no vote: both rulings files parse (`list --keep` printed 17 lines `ruling for a link not listed: vote <id> item <id>` and a first line ending ` to hide=0 to keep=0`; `no-item` printed `rulings=23 procedural=23 off_agenda=0` and 23 lines `vote <id>: no such vote`); `apply` and `no-item`, with and without `--yes`, ended `nothing to do`, exit 0, and made no file; `check --by-year` printed its lines with every count 0 and `check: ok`, exit 0, with `no item=not available` and the `migration ... is not applied` line while the migration was down. The baseline's `psql` line printed `transaction_read_only` `on`, the time, and `ERROR:  division by zero` for each of its two counts, which is what it does for a city with no item and no vote.

With the seeded meeting, in the steps' order and with `PGOPTIONS` set and unset as the steps say:

- Step 1, migration down: `city=birmingham votes=43`, `linked=42 (97.7%)`, `no item=not available`, `source missing=0`, `waiting=1`, `2012: votes=43 linked=42 no item=not available source missing=0 waiting=1`, `an active link to a heading=41`, the two other faults `not available`, the `migration` line, `check: FAILED`, exit 4. The baseline: `all | 15 | 15 | 100.0` for items and `all | 43 | 42 | 97.7` for votes, the check's `linked`.
- Step 2, migration up: the same figures with `no item=0 (procedural=0, off_agenda=0)`, the two other faults `=0`, no `migration` line, `check: FAILED`, exit 4.
- Step 3: first line `city=birmingham links to a heading=41 (one-to-one=41, consent=0, video=0, other=0) votes=41 headings=2 meetings=1 to hide=24 to keep=17`, two heading lines, `likely procedural: heading sign=24 votes, both signs=23 (proposed), heading sign only=1`, `after the hide, the daily matching would file: none=24, resolution_number=0, item_number=0, structured_fact=0, text_similarity=0, consent block=0, has another active link=17`, `nothing written`, exit 0; `--out` held 41 objects and `--propose` 23 lines.
- Step 4: the dry run printed `to hide=24 expected=24`, `to keep=17 expected=17`, `nothing written; --yes writes`, exit 0, and made no file. The writing line with `PGOPTIONS` still set ended `psycopg2.errors.ReadOnlySqlTransaction: cannot execute SELECT FOR UPDATE in a read-only transaction`, exit 1, and made no file. With it unset (`echo` printed `not set`): `hidden=24 kept as manual=17 saved=<the save file>`, exit 0. A second time, with `PGOPTIONS` set again: 17 lines `ruling for a link not listed: ...` and `nothing to do`, exit 0.
- Step 5: the first dry run printed `rulings=23 procedural=23 off_agenda=0`, 23 lines `vote <id>: would mark procedural`, `would mark=23`, `nothing written; --yes writes`, exit 0; with `--expect 23 --save`, `would mark=23 expected=23` and the same last line, no file. The writing line with `PGOPTIONS` still set ended in the same read-only error, exit 1, no file; with it unset, `marked=23 saved=<the save file>`, exit 0; a second time, with `PGOPTIONS` set again, 23 lines `already marked procedural` and `nothing to do`, exit 0.
- Steps 6 and 7 (the matcher was not run in between; the tests below run it): `linked=18 (41.9%)`, `no item=23 (procedural=23, off_agenda=0)`, `waiting=2`, the three faults `=0`, `check: ok`, exit 0. The baseline: `all | 15 | 14 | 93.3` and `all | 43 | 18 | 41.9`.
- Undo, with `PGOPTIONS` unset, the three lines as written above, in that order: `UPDATE 23`, `UPDATE 24`, `UPDATE 17`. The two link statements run again printed `UPDATE 0` each. The check then printed the figures of step 2 again (`linked=42 (97.7%)`, `an active link to a heading=41`, `check: FAILED`, exit 4): the undo puts the links back as they were. The undo line of the marks was also expanded under zsh, the shell of this machine's terminal, where its quoting reads the same.

The database was then dropped.

What stands behind the lines that tell whether a step worked is tests on seeded rows (`tests/services/test_heading_links.py`). `test_the_runbooks_command_lines_run_as_written` reads this file, takes every line that begins `venv/bin/python scripts/hide_heading_links.py`, holds the list to the ten lines above (the check four times, the listing, the apply's two lines, the no-item's three), and runs each in order with its flags, the city, the two rulings files, `$RUN` and the three figures replaced by the test's own: in a session that may not write for every line but the two that end `--yes`, it asserts the check's exit 4 and its lines before, the two figures at the end of the listing's first line and its two files, each dry run's lines and that it wrote nothing, that each writing line is refused by the database while `PGOPTIONS` is set, each writing line's last line, each writing line a second time (`nothing to do`), and `check: ok`, exit 0, before and after the matcher's run. So a command line changed here is a test that fails. `test_the_committed_rulings_files_read_as_rulings` reads the two committed rulings files with the script's own readers. The three tests the plan named run the same order with other flag sets: `test_the_runbooks_lines_first_run_second_run` (`list --keep --top 40`, `apply` without and with `--yes`, again, and the ids of the save file's two lists), `test_the_runbooks_lines_resumed` (the order stopped after the apply and taken up again from the listing) and `test_check_is_ok_after_the_apply_and_the_matcher` (check, list, apply, no-item, the matcher, check). `test_check_on_a_database_without_migration_053` has step 1's `not available` lines on seeded rows; `test_the_save_file_undoes_the_apply` and `test_the_no_item_save_file_undoes_the_marks` run the three undo statements with the ids of a save file the command wrote; `test_a_vote_with_a_link_to_a_heading_is_not_marked_before_the_hide` shows why step 5 follows step 4.

Lines no test runs: the `export`, `mkdir`, `unset` and `echo` lines; the baseline's `psql` line (run by this session as above); the three `psql` lines of the undo as shell lines with `jq` (run by this session as above; the tests run their statements); the `git`, `scripts/deploy.sh` and `railway` lines. Not run by any session: anything that writes to production, and anything at all against production after the merge.

## Record

Three read-only runs on production before the merge, each made on 2026-12-28 with `PGOPTIONS='-c default_transaction_read_only=on'` from the plan's worktree by the session that directed the plan's milestone sessions (Claude), not typed by the operator; the plan's Surprises & Discoveries hold each as it was recorded, and the files are in `/home/thinkdarrell/docket-pub-runs/heading-links/`. No milestone session watched them. The times are the plan's; by the commits that recorded them each run was made a few minutes earlier than the time it gives (the listing's commit is stamped 07:32 UTC, the check's 09:26 UTC).

- The listing, at about 07:40 UTC, at commit `a6f1fb1`, with `--top 45`, `--out` and `--propose`: first line `city=birmingham links to a heading=3577 (one-to-one=1848, consent=1710, video=19, other=0) votes=2702 headings=82 meetings=763`. The largest groups: `CONSIDERATION OF CONSENT AGENDA` 856, `ROLL CALL` 658, `APPROVAL OF CONSENT AGENDA` 617, `APPROVAL OF THE CONSENT AGENDA` 278, `REQUEST FROM THE PUBLIC` 225, `OLD AND NEW BUSINESS` 216, `COMMUNICATIONS FROM THE CITY CLERK` 160, `PLEDGE OF ALLEGIANCE` 129, `STATEMENT OF CONDUCT OF BUSINESS` 98, `INVOCATION` 93. `likely procedural: heading sign=669 votes, both signs=42 (proposed), heading sign only=627`. `after the hide, the daily matching would file: none=1506, resolution_number=2, item_number=0, structured_fact=73, text_similarity=267, consent block=0, has another active link=0`. Last line `nothing written`, exit 0. `--out` held 3,577 lines and `--propose` 44 (42 proposals).
- The check, at about 09:35 UTC, at commit `253e707`, with `--by-year`, before migration 053: the ten lines quoted in step 1, exit 4. By year the linked share ran from 177 of 405 (2010) to 542 of 591 (2026). It ran in a few seconds.
- The listing with `--keep`, the same session, with the 17 keep rulings it proposed (now the lines of `docs/runbooks/birmingham-heading-links-kept.md`): the first line ended ` to hide=3560 to keep=17`; `after the hide, the daily matching would file: none=1495, resolution_number=1, item_number=0, structured_fact=70, text_similarity=265, consent block=0, has another active link=17`; `nothing written`, exit 0.

The baseline of `docs/research/2026-12-26-vote-link-baseline/` (2026-12-27 04:32 UTC) is the earlier reading of the same count: 6,534 of 10,520 votes linked, 62.1%.

Steps 1 to 6 were typed by the operator on 2026-12-28 and step 7 on 2026-12-29, on the Legion in a WSL terminal in the main checkout at the merge `c0a2772`, and pasted or shown to the directing session (Claude), which kept them in `/home/thinkdarrell/docket-pub-runs/heading-links/after-merge/` (`step6-2026-12-28.txt`, `step7-2026-12-29.txt`, beside the two save files and the listing). Where a line below says "read-only by the session", the session ran it itself with `PGOPTIONS='-c default_transaction_read_only=on'`.

Step 1. The check before the deploy, as run read-only on 2026-12-28 above: 10,520 votes, 6,537 linked (62.1%), 305 source missing, 3,678 waiting, 3,577 active links to a heading, exit 4.

Step 2. The pull request merged as `c0a2772`. The operator deployed both services; the first check after it still printed the `migration ... is not applied` line, and the operator deployed again. Read-only by the session after the second deploy: both services' latest deployment `SUCCESS` and running `c0a2772`, the web log's `All migrations applied`, and the three columns of migration 053 present. The check then printed `no item=0 (procedural=0, off_agenda=0)` with no migration line and `check: FAILED` on the heading links, as the step expects. Why the first deploy's check did not show the migration was not established.

Step 3. First line `city=birmingham links to a heading=3577 (one-to-one=1848, consent=1710, video=19, other=0) votes=2702 headings=82 meetings=763 to hide=3560 to keep=17`; `likely procedural: heading sign=669 votes, both signs=42 (proposed), heading sign only=627`; `after the hide, the daily matching would file: none=1785, resolution_number=1, item_number=0, structured_fact=23, text_similarity=22, consent block=0, has another active link=17`; `nothing written`.

Step 4. The dry run printed `to hide=3560 expected=3560`, `to keep=17 expected=17`, `nothing written; --yes writes`. The writing line printed `hidden=3560 kept as manual=17 saved=...`. Read-only by the session after it: 3,560 links inactive with `deactivated_reason` `heading`. The second run expecting `nothing to do` was not shown to the session.

Step 5. The dry run printed 23 lines `would mark procedural` and `would mark=23`; the writing line `marked=23 saved=...`.

Step 6. 2026-12-28, the baseline's `run_at_utc` 22:13:56: `votes=10520`, `linked=4685 (44.5%)`, `no item=23 (procedural=23, off_agenda=0)`, `source missing=305`, `waiting=5507`, the three faults `=0`, `check: ok`. By year the linked share ran from 74 of 405 (2010, 18.3%) to 503 of 591 (2026, 85.1%). The baseline: items with a vote 33,923 of 58,900 (57.6%); votes linked 4,685 of 10,520 (44.5%). This is the true baseline: 1,852 votes fewer than step 1's 6,537.

Step 7. 2026-12-29, after the worker's `vote_matching` (the links it made are stamped 15:00 to 15:01 UTC): `linked=4749 (45.1%)`, `no item=23`, `source missing=305`, `waiting=5443`, `an active link to a heading=0`, the two other faults `=0`, `check: ok` (the operator's run showed the baseline's tables; the check's lines are the session's read-only run of the same day). The baseline: items with a vote 33,946 of 58,900 (57.6%); votes linked 4,749 (45.1%). `linked` rose by 64, which is more than the 46 step 3's line said (1 + 23 + 22), so the step's "stop and read" applied, and the session read, read-only: the step's own query for a `structured_fact` or `text_similarity` link made after the deploy in a meeting before 2024 printed 0; the 64 votes are all Birmingham's, in 2012 (1, by `resolution_number`), 2024 (24), 2025 (30) and 2026 (9); 42 of them had a hidden heading link (`resolution_number` 1, `structured_fact` 20, `text_similarity` 21, against the line's 1, 23, 22); the other 22 had no link of any kind before, active or hidden, are of meetings of 2024 (10), 2025 (7) and 2026 (5), and were filed by `text_similarity`. Why those 22 were filed only now was not established; the likeliest cause, not checked, is that with headings no longer candidates a real item now leads where a heading led or tied before. Eight of the 22 were looked at by the session from the stored excerpt and the item's text, which cannot show whether a link is right; in two the excerpt speaks of "said ordinance" and the item is a resolution. As the step says, these are links by the rules the diagnosis found weak and are for the rematch of the later steps to make again, not for this runbook to judge.

Step 8. This record, the sentence in `GOALS.md` and row `D266`, written by the session on 2026-12-29 from the files named above.
