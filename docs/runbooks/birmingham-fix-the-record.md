# Birmingham: fix the record (2024 to 2026)

The operator's steps that bring Birmingham's stored agenda items and vote numbers of 2024, 2025 and 2026 into agreement with the city's agenda PDFs and minutes. They follow the merge of the pull request of plan `birmingham-items-match-city-documents`. What each command does is in `docs/specs/item-text.md`, `docs/specs/votes.md` and `docs/specs/item-summaries.md`; why, in decisions `0153`, `0154` and `0155`. The steps were run on 2026-12-22 and 2026-12-23, and what each printed is under "Record" at the end.

None of these steps is a factory session's. Nothing below is evidence until the operator has run it and written what it printed under "Record" at the end.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. Every command but the deploy of step 1 needs, set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)

The steps are in order. Steps 2, 3 and 4 write nothing to production. Steps 5, 6, 7, 8 and 9 write, each only with its own flag, and each is preceded by a listing the operator reads.

Keep until the work is accepted: `agenda-text-plan.jsonl` (every old value beside the new one; the text can be written back from it), `agenda-text-applied.jsonl` (step 9 reads it), `agenda-text-queued.jsonl`, `merge-plan.txt`, `vote-numbers.txt`, `hearings-before.txt`, `hearings-after.txt`.

## What was already run from the branch

On 2026-12-22 (03:59Z), before the code of steps 5, 6 and 9 was written (step 7's was, by M2; step 8's script is older than the plan), steps 3 and 4 were run from the branch, read-only (`PGOPTIONS='-c default_transaction_read_only=on'`), and the totals are in the plan's Surprises & Discoveries under "Operator dry run from the branch". They are the figures to compare step 4 with:

- fetch: `fetched=63 seeded=84 cached=0 skipped=22` (17 `fetch failed`, each a 404 from the city, all dated 2026; 5 `no agenda`). Three of the 17 hold stored items: clips 1968 (1 item), 1972 (14) and 2005 (34).
- dry run: exit 0, `meetings=169`, `planned=138 skipped=31` (fetch failed 17, no agenda 5, no marker found in the text 2, no stored items 7).
- rows by outcome: `pdf_row=1861 not_an_item=1453 not_in_pdf=67 addendum_bare=0 matched_number_only=308 matched_text=5311 text_differs=9 tail_differs=13`.
- `rows that would change=5736 (2024=1956, 2025=2566, 2026=1214)`; `items to insert=10`; `unmatched=89 of 5708 rows with a marker (1.56%)`.
- values that would change: `is_consent=3 sponsor=4214 dollars_amount=1122 topic=1793`; one value would become empty (item 4061, `dollars_amount`: the agenda prints `2,222.77` with no dollar sign).
- hearings: `newly read=63 date newly found=5 no longer read=0 date differs=0 same=5668`.
- `merge groups=86 rows a merge would retire=109`.
- changed rows dated 2025-01-01 or later: 3780 (completed 3477, cross_stage_conflict 6, data_quality_skipped 283, withdrawn 14); before: 1956.
- `description bytes to add=5445196`.

The agendas that run fetched were in the plan's worktree. Step 3 copied them into the main checkout on 2026-12-22 so the city was not asked twice, and the worktree was removed on 2026-12-24.

## Step 1. Deploy

From the clean `main`:

    scripts/deploy.sh --service docket-web
    scripts/deploy.sh --service worker

The web service applies migration 052 when it starts. Then, with `DATABASE_URL` set as above:

    venv/bin/python -m docket.migrations.runner --status

Expect the last line `[applied] 52: docket.migrations.052_agenda_item_redirects`. Stop if it is not there: no row is retired (step 6) before the redirect table and the route are live.

## Step 2. Counts before (read-only)

The cut titles by year (statement P1 of `scripts/spikes/lineage/sql/production_counts.sql`):

    PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -c "SELECT extract(year FROM m.meeting_date)::int AS yr, count(*) AS items, count(*) FILTER (WHERE length(a.title) BETWEEN 254 AND 256) AS cut, count(*) FILTER (WHERE length(a.title) BETWEEN 254 AND 256 AND a.description IS NULL) AS cut_null_description, count(*) FILTER (WHERE a.description IS NULL) AS null_description FROM agenda_items a JOIN meetings m ON m.id = a.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' GROUP BY 1 ORDER BY 1;" > titles-before.txt

On 2026-12-21 it printed, as `cut` of `items`: 2024, 1,480 of 2,602; 2025, 1,917 of 3,270; 2026, 671 of 3,395. As `cut_null_description`, the column step 5 reads: 1,480, 1,917 and 667.

The hearings as the reader reads them now:

    venv/bin/python scripts/backfill_hearings.py --city birmingham --since 2024-01-01 --dry-run > hearings-before.txt

The meetings whose minutes are a web page and hold no stored vote (for `D237` (c); nothing is built from it):

    PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -c "SELECT m.id, m.external_id, m.meeting_date, m.minutes_url FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.external_id ~ '^[0-9]+\$' AND m.meeting_date >= DATE '2024-01-01' AND m.meeting_date < DATE '2027-01-01' AND m.minutes_url IS NOT NULL AND NOT EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text') ORDER BY m.meeting_date;"

For each row it prints, two seconds apart:

    curl -sI "<minutes_url>" | grep -i content-type

The number of rows whose type is `text/html` is the figure. Write it under Record and on row `D237`.

## Step 3. Fetch the agendas, politely

There is nothing to copy first. What the branch run fetched is already in the main checkout, under `data/archived_agendas/text-backfill/` (316 files, copied on 2026-12-22 from the worktree `birmingham-items-match-city-documents`, which was removed on 2026-12-24 after the two folders were compared and found identical). In a checkout without that folder, the fetch asks the city for each agenda once. The seed is the 85 agenda PDFs the lineage research fetched, kept in the main checkout under `data/archived_agendas/lineage-spike-2026-12-20/agendas/`; the worktree `birmingham-matter-linking-measured` they were first read from is gone. Do not delete that folder before this step.

    venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since 2024-01-01 --until 2026-12-31 --seed data/archived_agendas/lineage-spike-2026-12-20/agendas --delay 2.0

It prints one line per meeting and `fetched=<n> seeded=<n> cached=<n> skipped=<n>`. With those files in place, expect nearly every meeting `cached` and `fetched` only for clips archived since 2026-12-22. It makes one request every two seconds or slower and writes only under `data/archived_agendas/text-backfill/`. A meeting recorded as skipped is not asked for again; `--retry-skipped` asks again (the 17 that answered 404).

## Step 4. The dry run (read-only), and read it

    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since 2024-01-01 --until 2026-12-31 --out agenda-text-plan.jsonl

Compare its totals with the branch run's above. They differ only by what changed in between: clips archived since, and meetings the worker has ingested. Read every unmatched row in the file (the `unmatched` lists: stored title, the PDF title it was compared with, and where they first differ) and a sample of old and new values.

Stop, and write nothing, if: the command exits 4 (its last line is `STOP: unmatched share <x>% is above 5%`); the unmatched rows are anything but addendum items the PDF lacks and a clerk's amended wording; a meeting is skipped as `unmatched share above 25%` (a wrong or replaced PDF); or a `values that would become empty` line lists more than item 4061 and the value is one worth keeping (the old value is in the file and can be written back by hand).

## Step 5. Apply the text

    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since 2024-01-01 --until 2026-12-31 --applied agenda-text-applied.jsonl --yes

It prints the dry run's totals again, `database size before=<n> bytes`, one line per meeting (`<date> clip <clip> updated=<n> inserted=<n> left alone by the guard=<n>`), `meetings applied=<n> faulted=<n> rows updated=<n> items inserted=<n> rows left alone by the guard=<n>` and `database size before=<n> after=<n> bytes`. Without `--yes` it prints the totals and `nothing written; --yes writes`.

Stop and read if: it prints `REFUSED:` (the plan says stop, or the database is above 800 MB; nothing was written); `STOPPED: database size ...` (it lists the meetings left; nothing is half-written, and running the command again resumes); a line `FAULT, rolled back:` (that meeting was not written, the others were; exit 1). A row "left alone by the guard" was changed by another hand since the plan was read and is not written. Running the command a second time changes nothing.

Then:

1. Run step 2's first statement again into `titles-after.txt`. Read `cut_null_description` for 2024 to 2026, not `cut`: it should fall by the rows the apply wrote whose old title was cut, and what is left is the rows the apply did not write (unmatched rows, rows of meetings not planned, rows with no item marker, and items of meetings that are not archived council meetings, which the statement also counts). By the branch dry run's file and the counts of 2026-12-21 that is about 68, 76 and 11 (1,480 less 1,412; 1,917 less 1,841; 667 less 656), 40 of them unmatched rows. This is arithmetic, not a reading of production. `cut` stays higher, because it counts every title of 254 to 256 characters whether or not it has a description: in the branch dry run 77 changed rows take a whole new title of that length (35 in 2024, 25 in 2025, 17 in 2026), each with a description, so expect `cut` near 103, 101 and 32. A `cut_null_description` well above the first three figures is what a failed apply looks like.
2. Open `https://docket.pub/al/birmingham/items/254/`: its title was nothing but `(ph) ITEM 2.`, and it now shows the item's text.
3. Free the old row versions for the writes that follow:

        psql "$DATABASE_URL" -c "VACUUM (ANALYZE) agenda_items"

## Step 6. Merge rows that are one item

    venv/bin/python scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31 --out merge-plan.txt

It prints one line per group (`<date> clip <clip> item <n>: rows <ids>; survivor <id> (<why>); retires <ids>`), one per number whose rows differ (`same number, different text: rows <ids> | <ids>`), `groups=<n> rows to retire=<n> numbers with different text=<n>` and `nothing written`. The dry run of step 4 expects about 86 groups and 109 rows. Read it: each of the pairs 360/361, 721/731, 50/52, 1669/1671, 3673/3674, 1436/1438 and 58820/58821 should be a group, and 58820/58821's survivor should be the withdrawn row. A survivor keeps its own title: where the survivor is the earliest row and a retired row carried a clerk's note that is not a withdrawal (`AFTER TABLE`), that note will be on no live row. Stop if a group joins rows that are not one item.

Then the same with the two flags that write:

    venv/bin/python scripts/merge_duplicate_items.py --city birmingham --since 2024-01-01 --until 2026-12-31 --apply --yes

It prints one `merged <ids> into <id>` line per group and `groups merged=<n> rows retired=<n> faulted=<n>`. A `FAULT, rolled back:` line is a group that was not merged (exit 1); the others were. A merge is not undone by a command: the redirect record holds the retired row whole.

Check one retired id:

    curl -sI https://docket.pub/al/birmingham/items/<a retired id>/ | grep -iE "^HTTP|^location"

Expect `301` and a `location` ending `/al/birmingham/items/<the survivor>/`.

## Step 7. Vote numbers

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --out vote-numbers.txt

It prints `city=birmingham votes read=<n>`, `unchanged=<n>`, `changed=<n>`, `set to NULL=<n> (whole passage read=<n>, own tally only=<n>)`, `set from NULL=<n>`, `no tally=<n>`, `active resolution_number links of a changed vote=<n> (found again=<n>, not found again=<n>)`, one `vote <id>  <old> -> <new>` per change, one `link not found again: vote <id> item <id>` per such link, and `nothing written`. On the 2025 and 2026 votes the plan's author read: 287 unchanged, 26 changed, 70 set to NULL, and 5 of 27 links not found again. Read the changes and every link not found again; no link is changed by this script. Then:

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --apply

Its last line is `updated=<n>`. Check:

    psql "$DATABASE_URL" -c "SELECT resolution_number FROM votes WHERE id = 1378"

Expect `1970-25`. Write the `own tally only` count and the links not found again on row `D242`. Added 2026-12-25 (plan `birmingham-votes-carry-printed-numbers`): the script's fourth line now reads `set to NULL=<n> (whole passage read)`, and a line `own tally only and no heading in the stored text, left alone=<n> (holding NULL=<n>, holding a number=<n>)` follows `no tally=<n>`; a vote whose stored text holds one tally and no heading is left alone, and its number is read from the city's minutes by the steps of `docs/runbooks/birmingham-vote-numbers.md`. Added later on 2026-12-25 (the same plan, after its review): the fourth line now reads `set to NULL=<n> (whole passage read=<n>, a heading after the vote=<n>)`, because the script finds the vote's own tally by the context stored with the vote and no longer takes a later vote's tally in the stored text for it; on a read-only run of production that day it listed 27 votes this changes (11 take another number, 13 are set to NULL, 11 of those for a number that is a heading after the vote, and 3 take a number from NULL), which step 2 of that runbook writes.

## Step 8. Hearings

    venv/bin/python scripts/backfill_hearings.py --city birmingham --since 2024-01-01 --dry-run > hearings-after.txt

Compare with `hearings-before.txt`: hearings newly found, newly dated, and replaced. A replaced hearing takes a new id, so a calendar subscriber may see it as a new event. Then the same without `--dry-run`:

    venv/bin/python scripts/backfill_hearings.py --city birmingham --since 2024-01-01

## Step 9. The AI lines of 2025 and 2026 (spends money; read the figure first)

The count:

    venv/bin/python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --list

Its last two lines are `meetings=<n> re-run=<n> not re-run=<n>` and `rows to queue in meetings not re-run=<n> left alone=<n> still pending=<n>`. The `--queued` file need not exist at the first count. Give it every time: the listing calls a meeting re-run only when that file names it, so without the flag every meeting prints `not re-run` however much has been run. The cost per item of the last full run:

    psql "$DATABASE_URL" -c "SELECT SUM(cost_usd) AS cost, SUM(rows_processed) AS items, ROUND((SUM(cost_usd) / NULLIF(SUM(rows_processed), 0))::numeric, 4) AS per_item FROM ai_runs WHERE stage = 'items' AND started_at >= '2026-12-19' AND started_at < '2026-12-21';"

Rows to queue times `per_item` is the estimate; whole descriptions are longer than cut titles, so expect more. Decide before going on. `AI_DAILY_BUDGET_USD` (default 10) stops a run above the day's budget: either let the work take as many days as the estimate divided by the budget, or set `AI_DAILY_BUDGET_USD=<n>` in this terminal for these runs only. The worker's own setting on Railway is not changed.

If authorised, first set in this terminal what the worker has and a laptop does not. Without `IMPACT_FIRST_ENABLED=true` the AI run takes the old pipeline, which does not read the queue: it claims rows by their prompt version, lowest id first, and writes a summary and scores over rows nobody queued (it did, on 2026-12-22; see Record). The key is the worker's:

    export IMPACT_FIRST_ENABLED=true
    export ANTHROPIC_API_KEY=$(railway variables --service worker --kv | grep '^ANTHROPIC_API_KEY=' | cut -d= -f2-)
    venv/bin/python -c "from docket import config; print(config.IMPACT_FIRST_ENABLED)"

The last line prints `True`. Run one meeting (`--max-meetings 1`) and see its own rows `completed` before running more. Then:

    venv/bin/python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --run --max-meetings 5 --yes

It prints `rows already pending in the city=<n>`, then per meeting `<date> clip <clip> queued=<n> to run=<n>` and `<date> clip <clip> run; still pending=<n>; spent today=$<n>`, then `meetings run=<n>`. It queues one meeting and runs it before it queues the next. Read what it printed and run it again until the `--list` line above, with `--queued`, shows every meeting re-run.

What makes it stop, and what to do:

- It refuses, queuing nothing, when rows of the city are already `pending` that it did not queue. The items step 5 inserted are new and `pending`, as is any newly ingested upcoming item: wait for the worker's own AI run to take them, or pass `--allow-other-pending`. With that flag each meeting's run spends part of its allowance on those rows and stops with rows of its own left, batch after batch, until they are gone; one `venv/bin/python -m docket.ai.cli --items --limit <rows pending>` clears them, and the batches then run without stopping.
- `STOPPED: the run of clip <clip> raised: <error>` (the daily budget included) or `... left <n> rows pending`: nothing further was queued. The worker's claim is not bound to a city, so a `pending` row of another city in a later-dated meeting is taken first and a row of this meeting is left. Run the command again; it resumes at that meeting: a meeting the `--queued` file already names is not queued again (it prints `queued=0 to run=<n>`), and only its rows still `pending` are run.

One meeting by hand: `requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --meeting-date <date> --yes`, and at once `venv/bin/python -m docket.ai.cli --items --limit <the count it printed>`.

Without `--since`, 2024 is never queued (`requeue --since 2024-01-01` reaches it by the same path, and on 2026-12-23 it did; see Record). Its count:

    venv/bin/python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --list --before-since

## Step 10. Record

Write under Record what each step printed. Then, in `docs/DEBT.md`: fill the counts on `D241` (unmatched and skipped rows) and `D242` (votes set to NULL from their own tally only; links not found again); rewrite `D158` to what is now paid ((a) and (b) for the matched rows of 2024 to 2026) and `D237` (of (a), the record is fixed and the fresh test of linking is what is left; the HTML-minutes count of (c) is step 2's); and delete the row that held these steps and, if 2024 was re-run, the row that held its count. Done on 2026-12-23.

## What a session ran

On 2026-12-22 the session that wrote this runbook ran every command above that has no production or network part, with the same program and flags, against a throwaway database built from the migrations (which holds Birmingham and no meeting): the migration status, the two SELECTs of step 2, the hearings script with and without `--dry-run`, `fetch` (with an empty seed directory; no request is made for no meeting), `dry-run`, `apply --yes`, the `VACUUM`, the merge listing and `--apply --yes`, the vote correction with `--out` and with `--apply`, `requeue --list`, `--list --before-since`, `--run --max-meetings 5 --yes`, the cost statement, and the `cp` of step 3 into a scratch directory. Each exited 0 and printed its totals as zeros. `requeue --meeting-date` for a date no applied meeting has exited 2 with `no applied meeting is dated <date>`. The SELECT of vote 1378 was first listed here as run; the plan's record of that session, which gives each command and what it printed, does not hold it, so it is not counted. Not run by any session: the `export` line, the two deploys, either `curl` line, `python -m docket.ai.cli --items`, and anything against production after the read-only branch run above.

## Record

Run on 2026-12-22 by a Claude Code session at the operator's word, one go-ahead for each step that writes, from the main checkout on `main` at `2bac49b` (the merge of pull request #218, `bdeb0cb`, and one merge after it). The operator ran the two deploys. The files the steps wrote are in `data/archived_agendas/kept-run-files/` of the main checkout, which git ignores; `vote-numbers.txt` there is the only record of step 7's old numbers.

Step 1. Both services answered `2bac49b` from `/app/COMMIT_SHA` and both deployments read `SUCCESS` (about 15:29Z). `runner --status` cannot be run on a read-only connection (it creates its bookkeeping table first), so the check was `SELECT max(version) FROM schema_migrations`, which gave 52; `agenda_item_redirects` existed with no row.

Step 2. Cut titles with no description: 1,480 (2024), 1,917 (2025), 667 (2026). Hearings dry run: `matched=111 dated=99 undated=12 hearings=89`. Six meetings have a minutes link and no stored minutes vote; three serve `text/html` (clips 1844, 1855, 1859), two a PDF (1685, 1986) and one a Word file (1883). The `curl -sI` line needs `-L`: the links redirect.

Step 3. `fetched=0 seeded=0 cached=147 skipped=22`. Nothing was asked of the city again.

Step 4. Exit 0. Every total and every skipped meeting was the same as the branch run above: 138 of 169 meetings planned, 5,736 rows to change, 10 items to insert, 89 of 5,708 marker rows unmatched, 86 merge groups retiring 109 rows, one value to become empty (item 4061).

Step 5. `meetings applied=138 faulted=0 rows updated=5736 items inserted=10 rows left alone by the guard=0`. The database went from 438,064,831 to 446,011,071 bytes. Cut titles with no description after: 68 (2024), 76 (2025), 11 (2026). Item 254's page showed its whole text. `VACUUM (ANALYZE) agenda_items` ran. A second apply reported `rows that would change=0`.

Step 6. The listing read `groups=96 rows to retire=125 numbers with different text=4`, ten groups and sixteen rows more than the dry run. The 86 groups of the dry run were all there; the ten more are addendum items the council added on the floor, whose numbers the agenda PDF does not print, stored as two to four player rows with one label and one text. One of them joins rows 4017 and 4024 (`Addendum Item 19`) with row 4026 (`After Reconsideration Item 19`) of clip 1838, so that note is on no live row. Applied: `groups merged=96 rows retired=125 faulted=0`. Addresses 361, 58820, 4026 and 3343 answered 301 to 360, 58821, 4017 and 3341. A second listing read `groups=0`.

Step 7. The script has no window, so it read every Birmingham minutes vote, 2008 to 2026, where this runbook's expected figures were read on 2025 and 2026: `votes read=10246 unchanged=9101 changed=280`, set to NULL 852 (whole passage 674, own tally only 178), set from NULL 13; of 172 active number links of changed votes, 104 found again and 68 not (23 of them in 2015, 9 in 2024 to 2026). The operator chose all years. Applied: `updated=1145`. Vote 1378 holds `1970-25`. A second listing read `unchanged=10246`.

Step 8. Dry run after: `matched=163 dated=156 undated=7 hearings=154`. Written: `created=88 linked=156`. The coming-up page answered 200.

Step 9. The count read `meetings=97 re-run=0 not re-run=97` and `rows to queue in meetings not re-run=3676 left alone=20 still pending=0`; the cost per item of the last full run was $0.0073 (74.1717 over 10,186 items), so about $27; and `--before-since` gave 1,931 changed rows in 41 meetings of 2024. The operator set a day's budget of $40.

A fault of the session's, written here whole. The first run was made without `IMPACT_FIRST_ENABLED=true`, which this runbook did not then ask for. The AI run took the old pipeline, left the seven queued rows of clip 2046 pending, and wrote instead over rows 5132 to 5138 of the meeting of 2024-10-08, which nobody had queued: `summary`, `significance_score`, `consent_placement_score`, `ai_metadata`, `ai_prompt_version` and `ai_generated_at` (`ai_runs` id 935, 7 rows, $0.0188). Their headline, why-it-matters line and extracted facts were not touched, and the old values of the six columns were not kept. The command stopped itself (`STOPPED: the run of clip 2046 left 7 rows pending`). The operator chose to leave the seven rows as they are. Five of them (5132 to 5135 and 5138) were among 2024's changed rows and were run again on the current pipeline the next day; 5136 and 5137 were not.

With the flag set, one meeting was run first and its seven rows read `completed`. The ten items step 5 inserted then made each batch stop with rows of its own left, until one `python -m docket.ai.cli --items --limit 8` cleared what was pending (8 rows, $0.1211). After that the batches ran to the end: `meetings=97 re-run=97 not re-run=0`, `rows to queue in meetings not re-run=0 left alone=26 still pending=0`, in 98 runs that processed 3,672 rows for $35.36 ($0.0096 a row), from 20:02Z on 2026-12-22 to 07:29Z on 2026-12-23. Six rows ended `failed_permanent`, each because the model's facts lacked a required field (`location`, `next_steps`): items 108, 1123, 1127, 2029, 2032 and 3185. They keep the lines they had.

2024, at the operator's word, on 2026-12-23 with `--since 2024-01-01` and a day's budget of $50: its 41 meetings, 2,029 rows processed for $19.04, two `failed_permanent` for the same cause (items 6139 and 6875). The morning's ingest made the 76 items of the council meeting of 2026-12-22 pending part way through; the AI run takes the newest pending rows first, so four runs in a row went to that meeting and the command stopped each time, and running it again went on. Last listing: `meetings=138 re-run=138 not re-run=0`, `rows to queue in meetings not re-run=0 left alone=54 still pending=0`. All the runs marked `agenda_text_requeue` together: 5,701 rows, 8 failed, $54.39. The database is 459,560,639 bytes.

Step 10. This record; in `docs/DEBT.md`, `D241`, `D242`, `D158` and `D237` rewritten, the row that held these steps and the row that held 2024's count deleted, and `D248` added for the eight rows that failed (deleted on 2026-12-24, when the last of them, item 2029, completed on a further try: `Processed 1 items, 0 failed, cost $0.0281`).
