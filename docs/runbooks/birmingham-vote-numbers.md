# Birmingham: recover vote numbers from the minutes, and deactivate the number links ruled wrong

The operator's steps that correct the Birmingham minutes votes holding a later vote's number, give the votes the correction of 2026-12-22 set to NULL (`docs/runbooks/birmingham-fix-the-record.md`, step 7) the number their own heading prints where the city's minutes show one heading, and hide the vote links ruled `deactivate` in `docs/runbooks/birmingham-vote-number-links.md`. They follow the merge of the pull request of plan `birmingham-votes-carry-printed-numbers`. What each command does is in `docs/specs/votes.md`, "Two sources"; why, in decisions `0155` and `0159`.

None of these steps is a factory session's. Nothing below is evidence until the operator has run it and written what it printed under "Record" at the end. Every figure given as expected comes from the second read-only run, of 2026-12-25, recorded there; a vote ingested or changed since can move it.

Run the re-read first (added 2026-12-26 by plan `birmingham-votes-end-at-their-own-tally`). `docs/runbooks/birmingham-votes-reread.md` corrects the stored votes whose tally is not their own and removes the votes of clip 1219, and its steps come before step 1 below; the order is row `D256` of `docs/DEBT.md`. The re-read changes the stored text, the context and, for a vote whose tally it corrects, the number of the votes these steps read, and it removes five votes (3686 to 3690), so every figure below that is quoted from the run of 2026-12-25 is superseded: the totals of step 2, its 27 vote lines and the 14 votes named under it, the `link not found again` pair, the totals of step 3 and the 136 of step 4. None is replaced here by a figure nobody observed. After the re-read the operator makes the listings afresh (step 2's first command, then step 3's dry run), reads them, and takes the expected figures of the later steps from those fresh listings; the `diff` lines against `run2/` are then expected to print differences, and each is read, not taken for a stop by itself. Until the 58 meetings the re-read's runbook holds back are written (row `D257`), their merged votes are still as the run of 2026-12-25 read them.

The correction now takes `--withhold` (same plan): a vote a written ruling names is set to NULL when it holds a number and is given none, is counted in `votes read` and in no other total, and is listed `withheld: vote <id> holds <old>, its own heading <new>` after the vote lines; the line `withheld by a written ruling=<n>` stands after `set from NULL=`. Every command of the correction below carries the flag, so that vote 4195 (a motion to close nominations, which holds the number of the resolution after it) and votes 2823 and 11154 are not numbered by it. Without the flag the script prints what it printed on 2026-12-25.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. No deploy is needed: the worker runs none of the code these steps use. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)

The steps are in order. Steps 1, 3, 5 and 7 write nothing to production. Step 2 writes vote numbers the correction changes, step 4 writes the recovered numbers and step 6 hides links, each only with its own word (`--apply`, `apply`), each in one statement, and each after a listing the operator reads.

Keep until the work is accepted: the directory `data/minutes_cache/vote-numbers/` (git ignores it), which holds `vote-numbers.txt` (the listing of 2026-12-22 with every old number), the minutes texts, the files of the first read-only run, the files of the second under `run2/`, and what the steps below add.

Two committed files of written rulings are read by the steps: `docs/runbooks/birmingham-vote-numbers-withheld.md` (the recovered votes whose number is held back; steps 3, 4 and 7) and `docs/runbooks/birmingham-vote-number-links.md` (the links; step 6). To give a held-back vote its number after all, strike its line from the first file before step 4.

## Step 1. Bring the cache over, and fetch what is missing

The read-only runs saved the minutes in the plan's worktree. Copy them so the city is not asked twice:

    mkdir -p data/minutes_cache
    cp -r --update=none .claude/worktrees/birmingham-votes-carry-printed-numbers/data/minutes_cache/vote-numbers data/minutes_cache/
    venv/bin/python scripts/recover_vote_numbers.py fetch --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --delay 2.0

The fetch prints one line per meeting and last `meetings=<n> fetched=<n> cached=<n> skipped=<n>`. Expect `meetings=157 fetched=0 cached=157 skipped=0`. A `fetched` above 0 is a meeting the cache did not hold, asked of the city two seconds after the one before; that is not a stop. A `skipped` above 0 is a meeting with no minutes link, or one for which no PDF with text came back: the city served none, or the request failed, and the answer does not say which (the downloader's own error line, when a request failed, is printed above the meeting's line). For the second kind the fetch prints, before its last line, `skipped for no PDF with text=<n>; --retry-skipped asks the city for these again`. Such a meeting is not asked for again by a plain run. Ask again with:

    venv/bin/python scripts/recover_vote_numbers.py fetch --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --delay 2.0 --retry-skipped

A meeting still skipped after that is written down, and its votes read `minutes not read` in step 3.

If the worktree is gone, copy `vote-numbers.txt` from `data/archived_agendas/kept-run-files/` into `data/minutes_cache/vote-numbers/` and run the fetch; it asks the city for every meeting, one request at a time, two seconds apart. The comparisons with `run2/` below then have nothing to compare with, and the Record's figures stand in for the files.

## Step 2. The correction by the vote's own tally

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/vote-numbers/vote-numbers-2.txt

It writes nothing to production; its last line is `nothing written`. Its first eight lines on the second read-only run, made without `--withhold` and before the re-read, and so superseded (the top of this runbook), were:

    city=birmingham votes read=10246
    unchanged=6260
    changed=11
    set to NULL=13 (whole passage read=2, a heading after the vote=11)
    set from NULL=3
    no tally=0
    own tally only and no heading in the stored text, left alone=3959 (holding NULL=3959, holding a number=0)
    active resolution_number links of a changed vote=1 (found again=0, not found again=1)

then 27 lines `vote <id>  <old> -> <new>` (listed under Record) and one line `link not found again: vote 4055 item 21168`. These 27 votes hold the number of the vote after them, or NULL where their own heading is in their stored text: the parser read two votes as one, or the next vote's tally fell inside the stored text. Compare with the second run's listing:

    diff data/minutes_cache/vote-numbers/run2/correction-now.txt data/minutes_cache/vote-numbers/vote-numbers-2.txt

It prints nothing when the two agree. A line it prints is a vote that changed in between; read it. Read any `link not found again` line: the pair `vote 4055 item 21168` has a ruling (`deactivate`); any other pair has none, and is written down and left as it is.

What no session read before this write (the review of 2026-12-25 after the plan's last milestone; added by the plan's retro). Fourteen of the 27 lines give a vote a number it does not hold now: the 11 `changed` (votes 3267, 3688, 3942, 4055, 4195, 4596, 5936, 7580, 7618, 8098 and 9989) and the 3 `set from NULL` (votes 10431, 10433 and 10435). Each new number is the last heading of the vote's own text as stored, the rule row `D255` of `docs/DEBT.md` describes; nobody read the heading and the motion of the 14 as every recovered vote of step 3 was read, and this script took no `--withhold` then (it does now, and the commands here carry it; vote 4195 of the 14 has a ruling since 2026-12-26). The review found two of them, votes 4055 and 8098, in the saved minutes, each with one heading that reads right; the minutes of the other twelve are not in the cache. The listing counts `resolution_number` links only, so it does not say whether each of the 14 holds an active link of any method: one that holds none is asked of the matcher's number tier, with its new number, at the next daily matching. This prints how many active links each holds (run by the retro on a throwaway database with no vote, where it printed no row; not run on production):

    psql "$DATABASE_URL" -c "SELECT v.id, v.resolution_number, count(vai.id) FILTER (WHERE vai.is_active) AS active_links FROM votes v LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id WHERE v.id IN (3267, 3688, 3942, 4055, 4195, 4596, 5936, 7580, 7618, 8098, 9989, 10431, 10433, 10435) GROUP BY v.id, v.resolution_number ORDER BY v.id;"

A vote of the 14 whose stored text (`votes.raw_text`) does not show the new number as the heading of the motion voted on is one to leave out. Until 2026-12-26 the script had no way to leave one out; it now leaves out a vote named by a `withhold` line in `docs/runbooks/birmingham-vote-numbers-withheld.md`, so such a vote gets a line there, with its reason, and the listing is made again before anything is written. Then write:

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --apply

Its last line is `updated=<n>`, n the number of `vote` lines (27 on the second run). It writes one statement, each vote only while it still holds the number the listing read, and changes no link. Then, without `--apply`:

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --withhold docs/runbooks/birmingham-vote-numbers-withheld.md

Expect `changed=0`, `set to NULL=0 (whole passage read=0, a heading after the vote=0)` and `set from NULL=0`, and no `vote` line. Stop before step 3 if any of the three is above 0, and read the `vote` lines.

The undo is one statement setting each vote of `vote-numbers-2.txt` back to the number before its arrow. Keep the file.

## Step 3. The recovery's dry run, and read it

    venv/bin/python scripts/recover_vote_numbers.py dry-run --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt --passages data/minutes_cache/vote-numbers/recovery-passages-after-merge.jsonl

Its last line is `nothing written`. Its first eleven lines are the totals. On the second read-only run, which was given no `--withhold` file, they were:

    city=birmingham candidates=178 not in the old-numbers file=3781
    meetings=140
    recovered=138 (same as the old number=1, differs from the old number=137, no old number=0)
    more than one heading in the passage=14
    withheld by a written ruling=0
    no heading in the passage=26
    vote not found in the text=0
    minutes not read=0
    no minutes link=0
    minutes not fetched=0
    unlinked votes the number tier would newly link=0

With the file, expect `recovered=136`, and the fifth line `withheld by a written ruling=2 rulings that name a vote not otherwise recovered=0`: votes 2823 and 11154 move from `recovered` to `withheld by a written ruling`, and each of their lines reads `withheld by a written ruling (old <old>; its heading <number>)`. The 14 votes of `more than one heading in the passage` store nothing: their passage holds several heading numbers (13 adopt the whole consent agenda), and the last, which the line prints, is not known to be the vote's. `not in the old-numbers file=` is expected above 3781 by the votes step 2 set to NULL that the recovery can now read (11 on the second run); no run has shown that figure.

    diff data/minutes_cache/vote-numbers/run2/recovery-dry-run.txt data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt

The lines it prints should be those just named: the first line's second figure, the `recovered=` line, the `withheld` line, and the lines of votes 2823 and 11154. Any other line is a vote that changed in between; read it. Stop before step 4 if `rulings that name a vote not otherwise recovered` is above 0 (a ruling names a vote the recovery would not write anyway: find out why), if `minutes not fetched` is above 0 (run step 1 again), or if `recovered` is far from 136 and the difference is not explained by votes ingested since.

    grep 'would link item' data/minutes_cache/vote-numbers/recovery-dry-run-after-merge.txt

Each line it prints is a vote with no link today that the worker will file under that item at its next daily matching once the number is stored. Both read-only runs had none.

## Step 4. Write the recovered numbers

    venv/bin/python scripts/recover_vote_numbers.py apply --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --withhold docs/runbooks/birmingham-vote-numbers-withheld.md

It prints the listing of step 3 again and last `updated=<n>`, n the `recovered` figure of step 3 (136 expected). It writes one statement, only votes that still hold NULL, no vote the withheld file names, and no link. Run the same line a second time; its last line is `updated=0`.

The undo is one statement setting `resolution_number = NULL` on the ids of the `recovered` lines of `recovery-dry-run-after-merge.txt`. Adding a line to the withheld file after this step does not take a number back; for one vote the undo is `UPDATE votes SET resolution_number = NULL WHERE id = <id>`.

## Step 5. The correction agrees

    venv/bin/python scripts/correct_vote_resolution_numbers.py --city birmingham --withhold docs/runbooks/birmingham-vote-numbers-withheld.md

It writes nothing. Expect the three zeros of step 2 again (`changed=0`, `set to NULL=0 (whole passage read=0, a heading after the vote=0)`, `set from NULL=0`), and on the line `own tally only and no heading in the stored text, left alone=<n> (holding NULL=<n>, holding a number=<n>)` a `holding a number=` of at least the n of step 4. On the second read-only run that line read `left alone=3959 (holding NULL=3959, holding a number=0)`. This is the check that the correction and the recovery agree on production. If `set to NULL` or `changed` is above 0, do not run the correction with `--apply`; read the `vote <id>` lines it prints and find out why.

## Step 6. Deactivate the links ruled wrong

    venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt

It writes nothing and prints `rulings=68 keep=43 deactivate=25`, `links in the old-numbers file with no ruling=0`, `rulings for a link the file does not name=0`, one line `vote <id> item <id>: <state>` for each of the 25 deactivations, `would deactivate=<n>` and `nothing written`. Read every line. Expect each state to be `would deactivate` and the count 25. Stop if a line reads `no such link` or `manual, left alone` and find out why; a line that reads `already inactive` or `not a resolution_number link, left alone` is a link something else changed since the read-only run, and is written down. Then:

    venv/bin/python scripts/recover_vote_numbers.py deactivate --city birmingham --rulings docs/runbooks/birmingham-vote-number-links.md --expect data/minutes_cache/vote-numbers/vote-numbers.txt --apply

Its last line is `deactivated=<n>`, n the `would deactivate` figure. One statement sets `is_active` false and `deactivated_reason` `number_ruling` on those links; no row is deleted. Run the same line a second time: each line reads `already inactive` and the last is `deactivated=0`.

The undo is one statement setting `is_active = TRUE, deactivated_reason = NULL` on the pairs listed as `would deactivate`, good until the matcher has given such a vote another link. The reason is cleared with it (rewritten 2026-12-28 by plan `birmingham-vote-links-stop-the-damage`): since migration 053 a link hidden by this step carries `number_ruling`, and an active link that still carries a reason is a fault that `scripts/hide_heading_links.py check` counts.

## Step 7. The next day, what the matcher did

After the worker's daily vote matching has run (task `vote_matching`, which calls `match_all_unmatched`):

    venv/bin/python scripts/recover_vote_numbers.py links --city birmingham --old-numbers data/minutes_cache/vote-numbers/vote-numbers.txt --cache data/minutes_cache/vote-numbers --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/vote-numbers/links-after-matching.jsonl > data/minutes_cache/vote-numbers/links-after-matching.txt
    grep -c '; inactive;' data/minutes_cache/vote-numbers/links-after-matching.txt

The count is the n of step 6 (25). For each deactivated link, the object of `links-after-matching.jsonl` for its pair names in `other_items` the items the vote is filed under now; compare it with the last clause of the link's ruling. The rulings expect 11 of the 25 votes to have no item, one to be under an item that reads right (vote 7541 under item 40787), and 13 to be under an item that reads wrong: votes 6448, 6450, 6452, 6456, 6457, 6460, 6462, 6466, 6468 and 6470 under item 35390 (`OLD AND NEW BUSINESS`), votes 9955 and 9956 under item 53148 (`ROLL CALL`), and vote 4055 under item 21171 (`OLD AND NEW BUSINESS`). Those 13 are on row `D26` of `docs/DEBT.md`; this runbook does not move them. Added 2026-12-28 by plan `birmingham-vote-links-stop-the-damage`: that expectation was computed with the matcher as it was on 2026-12-25. Once the worker runs that plan's matcher, no vote is filed under a heading and the item-number tier is not asked for these meetings, so the 13 are expected to have no item, or another item's link by a remaining tier, and not the headings named here; the listing of this step is made afresh and read for what the matcher did, and nobody has observed it.

Vote 4055 is the one whose next match was not computed with the number it will hold: the listing asked with `223-109`, and step 2 gives the vote `222-19`. If one item of the meeting of 2019-01-22 holds `222-19` in its title or description, the matcher's number tier files the vote there and not under item 21171; read which it did.

## Step 8. Record

Write under Record what each step printed. Then, in `docs/DEBT.md`, delete row `D242` or rewrite it to what is left.

## What a session ran

On 2026-12-25 (UTC) the session that wrote the steps as they stand (M10 of the plan) ran every command above but the `export` line, with the same program and flags, against a throwaway database built from the migrations (which holds Birmingham and no vote) and a copy of the cache in its scratch directory standing for the main checkout's `data/minutes_cache/`. What each printed there:

- `mkdir -p` and the `cp` of step 1: exit 0, 176 files in the copy, `run2/` and its six files among them; the `cp` run a second time exited 0 and left 176, with no directory nested inside.
- `fetch`, and `fetch` with `--retry-skipped`: `meetings=0 fetched=0 cached=0 skipped=0`, exit 0, each time; no request is made for no meeting, and no `--retry-skipped` line is printed with none skipped.
- the correction with `--out`: `city=birmingham votes read=0`, `set to NULL=0 (whole passage read=0, a heading after the vote=0)`, the other six totals as zeros, `nothing written`, exit 0, and a file of the eight totals lines; with `--apply`, last line `updated=0`, exit 0; without it again, the same eight lines and `nothing written`.
- `diff` of the second run's correction listing against that file: exit 1 and the differing lines, as it must between production's listing and an empty database's; of a file against itself, nothing and exit 0.
- `dry-run` with `--withhold`, `--out` and `--passages`: `city=birmingham candidates=0 not in the old-numbers file=0`, `withheld by a written ruling=0 rulings that name a vote not otherwise recovered=2` (the database holds neither vote the file names), the other nine totals as zeros, `nothing written`, exit 0.
- `diff` of the second run's recovery listing against that one: exit 1; `grep -c 'would link item'` on the second run's listing: `0`; `grep -c ': recovered '` on it: `138`.
- `apply` with `--withhold`: the same totals and `updated=0`, exit 0, twice.
- `deactivate`: 30 lines, `rulings=68 keep=43 deactivate=25`, both `--expect` lines with `=0`, 25 lines ending `no such link`, `would deactivate=0`, `nothing written`, exit 0; with `--apply`, last line `deactivated=0`, exit 0.
- `links` with `--withhold`: exit 0, `links in the old-numbers file=68`, `still active=0 inactive=0 no such link=68`, 68 numbered lines and 68 JSON objects; the `grep -c '; inactive;'` printed `0`.

None of that shows what production holds. What stands behind the lines that tell whether a step worked is three tests, each of which runs a script's `main` with the flags given above on seeded rows. `test_after_the_apply_the_correction_changes_nothing_and_the_vote_is_a_recovery_candidate` (`tests/services/test_vote_numbers.py`) runs step 2: the correction's listing (`changed=1`, `set to NULL=1 (whole passage read=0, a heading after the vote=1)`, `set from NULL=1`, `nothing written`), `--apply` (`updated=3`), the listing again (`changed=0`, `set to NULL=0 (whole passage read=0, a heading after the vote=0)`, `set from NULL=0`) and `--apply` again (`updated=0`), and shows that the vote set to NULL is then one the recovery reads. `test_the_runbooks_lines_first_run_and_second_run` (`tests/services/test_vote_number_recovery.py`) runs step 3's `dry-run` with `--old-numbers`, `--withhold`, `--out` and `--passages` (`recovered=1`, `withheld by a written ruling=1 rulings that name a vote not otherwise recovered=0`, `nothing written`), step 4's `apply` with `--withhold` (`updated=1`, the held-back vote still NULL), step 5's correction (`changed=0`, `set to NULL=0 (whole passage read=0, a heading after the vote=0)`, `set from NULL=0`, `holding a number=1`) and the `apply` again (`updated=0`). `test_the_runbooks_deactivation_first_run_and_second_run` (the same file) runs step 6's `deactivate` with `--rulings` and `--expect` (`links in the old-numbers file with no ruling=0`, `would deactivate=2`, `nothing written`), then with `--apply` (`deactivated=2`), then again (`already inactive` twice, `deactivated=0`).

Lines none of those three tests runs: the `cp`; step 1's two `fetch` lines with `--old-numbers` and `--delay 2.0` (other tests of the file run `fetch`, and `fetch --retry-skipped`, with a replaced adapter and other flags); step 2's correction with `--out` (the test runs it without; `test_script_prints_the_plan_and_writes_nothing` and others of `tests/services/test_vote_numbers.py` hold the saved listing); the three `diff` lines and both `grep` lines; and step 7's `links` line (`test_the_next_match_is_asked_with_the_number_the_vote_will_hold` and `test_the_link_listing_holds_back_a_withheld_vote` run `links` with `--withhold` and `--out`, on seeded links). Not run by any session: the `export` line and anything against production after the merge. The two read-only runs under Record were the operator's.

The steps as first written, seven of them with the recovery before the correction and no withheld file, were run the same way by M5 of the plan on 2026-12-25; the review that followed found 14 of the 152 numbers they would have stored were not the vote's own, and those steps were never run on production.

## Record

The first read-only run, before the merge. Its lines are the plan's "Operator, before M3" (Concrete Steps), which set `PGOPTIONS='-c default_transaction_read_only=on'`; the files it saved are in the plan's worktree under `data/minutes_cache/vote-numbers/` and are dated 2026-12-24, 22:19 to 22:36 local time (2026-12-25, 04:19Z to 04:36Z). The figures below were read from those files by M3 of the plan; no factory session watched the run. The code was the branch's as M1 and M2 left it: the recovery took the last heading of a passage, and both scripts took the last tally of a stored text for the vote's own.

- The correction, as the branch had it then: `votes read=10246`, `unchanged=6291`, `changed=0`, `set to NULL=0 (whole passage read)`, `set from NULL=0`, `no tally=0`, `own tally only and no heading in the stored text, left alone=3955 (holding NULL=3955, holding a number=0)`.
- The fetch: `meetings=157 fetched=157 cached=0 skipped=0`.
- The recovery's dry run, its nine totals lines: `city=birmingham candidates=178 not in the old-numbers file=3777`, `meetings=140`, `recovered=152 (same as the old number=1, differs from the old number=151, no old number=0)`, `no heading in the passage=26`, `vote not found in the text=0`, `minutes not served=0`, `no minutes link=0`, `minutes not fetched=0`, `unlinked votes the number tier would newly link=0`. Of 178 votes, 152 recovered and 26 with no heading in their passage; none not found, none whose minutes were not served. Fourteen of the 152 had more than one heading in their passage and had been given the last.
- The link listing: `links in the old-numbers file=68`, `still active=68 inactive=0 no such link=0`, `found again with the number held or recovered=0`, `next match: same item=19 another item=21 none=28 consent block=0`, `passage from the minutes=68 from the stored window=0`.
- The cross-checks: 6,561 first-writer minutes votes of Birmingham hold no number, 3,955 of them with one tally in their stored text, in 791 meetings; 175 active `resolution_number` links, none inactive, none manual.

The second read-only run, before the merge, with the code as the steps above use it. Its lines are the plan's "Operator, before M8" (Concrete Steps), with the same `PGOPTIONS`; the files are in the plan's worktree under `data/minutes_cache/vote-numbers/run2/`, written 2026-12-25 at 10:13 local time (16:13Z). The figures below were read from those files by M8 and M9 of the plan; no factory session watched the run. It was given no `--withhold` file, because none existed yet.

- The correction: the eight lines quoted in step 2. Its 27 vote lines: `vote 1856  1584-24 -> NULL`, `vote 3267  1897-20 -> 1896-20`, `vote 3686  19-9 -> NULL`, `vote 3688  223-109 -> 222-19`, `vote 3938  1142-19 -> NULL`, `vote 3942  1148-19 -> 1144-19`, `vote 4029  400-19 -> NULL`, `vote 4053  19-9 -> NULL`, `vote 4055  223-109 -> 222-19`, `vote 4195  2236-18 -> 2235-18`, `vote 4596  242-18 -> 240-18`, `vote 5440  16-140 -> NULL`, `vote 5935  15-175 -> NULL`, `vote 5936  2053-15 -> 2052-15`, `vote 5963  1884-15 -> NULL`, `vote 6015  1745-15 -> NULL`, `vote 7554  13-139 -> NULL`, `vote 7580  1954-13 -> 1953-13`, `vote 7618  1909-13 -> 1901-13`, `vote 7634  13-119 -> NULL`, `vote 7959  13-50 -> NULL`, `vote 8098  2273-12 -> 12-166`, `vote 8573  12-33 -> NULL`, `vote 9989  1470-09 -> 1469-09`, `vote 10431  NULL -> 289-09`, `vote 10433  NULL -> 290-09`, `vote 10435  NULL -> 291-09`. Its one link line: `link not found again: vote 4055 item 21168`.
- The fetch: `meetings=157 fetched=0 cached=157 skipped=0`; the city was asked for nothing.
- The recovery's dry run: the eleven totals lines quoted in step 3. Of 178 votes, 138 recovered, 14 with more than one heading in their passage and 26 with none; none not found, none whose minutes were not read. All 138 recovered votes were read by M8 of the plan: 136 keep their number and 2 are held back (`docs/runbooks/birmingham-vote-numbers-withheld.md`).
- The link listing: the five lines of the first run, the same; the two listings do not differ in any line. Of the 68 objects saved beside them one differs, the passage of vote 4055 to item 21168, which the first run had read from the vote after it (`docs/runbooks/birmingham-vote-number-links.md`, the second reading).

Step 1. Not yet run.

Step 2. Not yet run.

Step 3. Not yet run.

Step 4. Not yet run.

Step 5. Not yet run.

Step 6. Not yet run.

Step 7. Not yet run.

Step 8. Not yet run.
