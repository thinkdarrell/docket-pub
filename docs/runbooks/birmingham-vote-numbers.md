# Birmingham: recover vote numbers from the minutes, and deactivate the number links ruled wrong

The operator's steps that give Birmingham's stored minutes votes the number their own heading prints, where the correction of 2026-12-22 (`docs/runbooks/birmingham-fix-the-record.md`, step 7) could not see the heading, and that hide the vote links ruled `deactivate` in `docs/runbooks/birmingham-vote-number-links.md`. They follow the merge of the pull request of plan `birmingham-votes-carry-printed-numbers`. What each command does is in `docs/specs/votes.md`, "Two sources"; why, in decisions `0155` and `0159`.

None of these steps is a factory session's. Nothing below is evidence until the operator has run it and written what it printed under "Record" at the end. Every figure given as expected comes from the read-only run of 2026-12-24 recorded there; a vote ingested or changed since can move it.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. No deploy is needed: the worker runs none of the code these steps use. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)

The steps are in order. Steps 1, 2, 4 and 6 write nothing to production. Step 3 writes vote numbers and step 5 hides links, each only with its own word (`apply`, `--apply`), each in one statement, and each after a listing the operator reads.

Keep until the work is accepted: the directory `data/minutes_cache/vote-numbers/` (git ignores it), which holds `vote-numbers.txt` (the listing of 2026-12-22 with every old number), the minutes texts, `recovery-dry-run.txt` and `links.txt` of the read-only run, and what the steps below add.

## Step 1. Bring the cache over, and fetch what is missing

The read-only run saved the minutes in the plan's worktree. Copy them so the city is not asked twice:

    mkdir -p data/minutes_cache
    cp -r --update=none .claude/worktrees/birmingham-votes-carry-printed-numbers/data/minutes_cache/vote-numbers data/minutes_cache/
    venv/bin/python scripts/recover_vote_numbers.py fetch --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --delay 2.0

The fetch prints one line per meeting and last `meetings=<n> fetched=<n> cached=<n> skipped=<n>`. Expect `meetings=157 fetched=0 cached=157 skipped=0`. A `fetched` above 0 is a meeting the cache did not hold, asked of the city two seconds after the one before; that is not a stop. A `skipped` above 0 is a meeting whose minutes the city did not serve as a PDF with text: write down its line, and its votes will read `minutes not served` in step 2.

If the worktree is gone, copy `vote-numbers.txt` from `data/archived_agendas/kept-run-files/` into `data/minutes_cache/vote-numbers/` and run the fetch; it asks the city for every meeting, one request at a time, two seconds apart.

## Step 2. The dry run, and read it

    venv/bin/python scripts/recover_vote_numbers.py dry-run --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --out data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt --passages data/minutes_cache/vote-numbers/recovery-passages-after-merge.jsonl

Its last line is `nothing written`. Its first nine lines are the totals; on the read-only run they were:

    city=birmingham candidates=178 not in the old-numbers file=3777
    meetings=140
    recovered=152 (same as the old number=1, differs from the old number=151, no old number=0)
    no heading in the passage=26
    vote not found in the text=0
    minutes not served=0
    no minutes link=0
    minutes not fetched=0
    unlinked votes the number tier would newly link=0

Compare the whole listing with the read-only run's:

    diff data/minutes_cache/vote-numbers/recovery-dry-run.txt data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt

It prints nothing when the two agree. A line it prints is a vote that changed in between; read it. Stop before step 3 if `minutes not fetched` is above 0 (run step 1 again) or if `recovered` is far from 152 and the difference is not explained by votes ingested since.

    grep 'would link item' data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt

Each line it prints is a vote with no link today that the worker will file under that item at its next daily matching once the number is stored. The read-only run had none.

## Step 3. Write the recovered numbers

    venv/bin/python scripts/recover_vote_numbers.py apply --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers

It prints the listing of step 2 again and last `updated=<n>`, n the `recovered` figure (152 on the read-only run). It writes one statement, only votes that still hold NULL, and no link. Run the same line a second time; its last line is `updated=0`.

The undo is one statement setting `resolution_number = NULL` on the ids of the `recovered` lines of `recovery-dry-run-after-merge.txt`.

## Step 4. The older correction agrees

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham

It writes nothing. Expect `changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0`, and on the line `own tally only and no heading in the stored text, left alone=<n> (holding NULL=<n>, holding a number=<n>)` a `holding a number=` of at least the n of step 3. On the read-only run that line read `left alone=3955 (holding NULL=3955, holding a number=0)`; if nothing else changed, 152 of them move from `holding NULL` to `holding a number`. This is the check that the correction and the recovery agree on production. If `set to NULL` or `changed` is above 0, do not run the correction with `--apply`; read the `vote <id>` lines it prints and find out why.

## Step 5. Deactivate the links ruled wrong

    venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt

It writes nothing and prints `rulings=68 keep=43 deactivate=25`, `links in the old-numbers file with no ruling=0`, `rulings for a link the file does not name=0`, one line `vote <id> item <id>: <state>` for each of the 25 deactivations, `would deactivate=<n>` and `nothing written`. Read every line. Expect each state to be `would deactivate` and the count 25. Stop if a line reads `no such link` or `manual, left alone` and find out why; a line that reads `already inactive` or `not a resolution_number link, left alone` is a link something else changed since the read-only run, and is written down. Then:

    venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt --apply

Its last line is `deactivated=<n>`, n the `would deactivate` figure. One statement sets `is_active` false on those links; no row is deleted. Run the same line a second time: each line reads `already inactive` and the last is `deactivated=0`.

The undo is one statement setting `is_active = TRUE` on the pairs listed as `would deactivate`, good until the matcher has given such a vote another link.

## Step 6. The next day, what the matcher did

After the worker's daily vote matching has run (task `vote_matching`, which calls `match_all_unmatched`):

    venv/bin/python scripts/recover_vote_numbers.py links --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --out data/minutes_cache/vote-numbers/links-after-matching.jsonl > data/minutes_cache/vote-numbers/links-after-matching.txt
    grep -c '; inactive;' data/minutes_cache/vote-numbers/links-after-matching.txt

The count is the n of step 5 (25). For each deactivated link, the object of `links-after-matching.jsonl` for its pair names in `other_items` the items the vote is filed under now; compare it with the last clause of the link's ruling. The rulings expect 11 of the 25 votes to have no item, two to be under an item that reads right (vote 4055 under item 21171, vote 7541 under item 40787), and 12 to be under an item that reads wrong: votes 6448, 6450, 6452, 6456, 6457, 6460, 6462, 6466, 6468 and 6470 under item 35390 (`OLD AND NEW BUSINESS`) and votes 9955 and 9956 under item 53148 (`ROLL CALL`). Those 12 are on row `D26` of `docs/DEBT.md`; this runbook does not move them.

## Step 7. Record

Write under Record what each step printed. Then, in `docs/DEBT.md`, delete row `D242` or rewrite it to what is left.

## What a session ran

On 2026-12-25 (UTC) the session that wrote this runbook (M5 of the plan) ran every command above but the `export` line, with the same program and flags, against a throwaway database built from the migrations (which holds Birmingham and no vote) and a copy of the cache in its scratch directory standing for the main checkout's `data/minutes_cache/`. What each printed there:

- `mkdir -p` and the `cp` of step 1: exit 0, 165 files in the copy; the `cp` run a second time exited 0 and left 165, with no directory nested inside.
- `fetch`: `meetings=0 fetched=0 cached=0 skipped=0`, exit 0; no request is made for no meeting.
- `dry-run`: `city=birmingham candidates=0 not in the old-numbers file=0`, the other eight totals as zeros, `nothing written`, exit 0.
- `diff` of the read-only run's listing against that one: exit 1 and the differing lines, as it must between production's listing and an empty database's; of a file against itself, nothing and exit 0.
- `grep 'would link item'` on the read-only run's listing, with `-c`: `0`.
- `apply`: the same totals and `updated=0`, exit 0.
- the correction: `set to NULL=0 (whole passage read)`, `own tally only and no heading in the stored text, left alone=0 (holding NULL=0, holding a number=0)`, `nothing written`, exit 0.
- `deactivate`: 30 lines, `rulings=68 keep=43 deactivate=25`, both `--expect` lines with `=0`, 25 lines ending `no such link`, `would deactivate=0`, `nothing written`, exit 0; with `--apply`, last line `deactivated=0`, exit 0.
- `links`: exit 0, `links in the old-numbers file=68`, `still active=0 inactive=0 no such link=68`, 68 numbered lines and 68 JSON objects; the `grep -c '; inactive;'` printed `0`.

None of that shows what production holds. What stands behind the lines that tell whether a step worked is two tests of `tests/services/test_vote_number_recovery.py`, each of which runs the script's `main` with the flags given above on seeded rows. `test_the_runbooks_lines_first_run_and_second_run` runs step 2's `dry-run` (with `--out` and `--passages`; `nothing written`), step 3's `apply` (`updated=1`), step 4's correction (`changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0`, `holding a number=1`) and the `apply` again (`updated=0`). `test_the_runbooks_deactivation_first_run_and_second_run` runs step 5's `deactivate` with `--rulings` and `--expect` (`links in the old-numbers file with no ruling=0`, `would deactivate=2`, `nothing written`), then with `--apply` (`deactivated=2`), then again (`already inactive` twice, `deactivated=0`).

Lines neither of those two tests runs: the `cp`; step 1's `fetch` with `--old-numbers` and `--delay 2.0` (other tests of the file run `fetch` with a replaced adapter and other flags); the `diff` and both `grep` lines; and step 6's `links` line (other tests of the file run `links` with the same four flags, on seeded links). Not run by any session: the `export` line and anything against production after the merge. The read-only run under Record was the operator's.

## Record

The read-only run, before the merge. Its lines are the plan's "Operator, before M3" (Concrete Steps), which set `PGOPTIONS='-c default_transaction_read_only=on'`; the files it saved are in the plan's worktree under `data/minutes_cache/vote-numbers/` and are dated 2026-12-24, 22:19 to 22:36 local time (2026-12-25, 04:19Z to 04:36Z). The figures below were read from those files by M3 of the plan; no factory session watched the run.

- The correction, as the branch has it: `votes read=10246`, `unchanged=6291`, `changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0`, `no tally=0`, `own tally only and no heading in the stored text, left alone=3955 (holding NULL=3955, holding a number=0)`.
- The fetch: `meetings=157 fetched=157 cached=0 skipped=0`.
- The recovery's dry run: the nine totals lines quoted in step 2. Of 178 votes, 152 recovered and 26 with no heading in their passage; none not found, none whose minutes were not served.
- The link listing: `links in the old-numbers file=68`, `still active=68 inactive=0 no such link=0`, `found again with the number held or recovered=0`, `next match: same item=19 another item=21 none=28 consent block=0`, `passage from the minutes=68 from the stored window=0`.
- The cross-checks: 6,561 first-writer minutes votes of Birmingham hold no number, 3,955 of them with one tally in their stored text, in 791 meetings; 175 active `resolution_number` links, none inactive, none manual.

Step 1. Not yet run.

Step 2. Not yet run.

Step 3. Not yet run.

Step 4. Not yet run.

Step 5. Not yet run.

Step 6. Not yet run.

Step 7. Not yet run.
