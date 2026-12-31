# Birmingham: read the stored minutes votes again from the city's minutes

The operator's steps that correct the Birmingham minutes votes stored with a tally that is not their own: a block that ran past its tally and stored two or more votes as one, or the line after an empty `Nays:` line stored as the nays. They also remove the votes of the meeting of 2019-10-22 (Granicus clip 1219), whose minutes link serves the minutes of 2019-01-22. They follow the merge of the pull request of plan `birmingham-votes-end-at-their-own-tally`, and they come before the steps of `docs/runbooks/birmingham-vote-numbers.md`. What each command does is in `docs/specs/votes.md`, "Two sources"; why, in decision `0160`.

None of these steps is a factory session's. Nothing below is evidence until the operator has run it and written what it printed under "Record" at the end. Every figure given as expected comes from the operator's read-only run of 2026-12-26, recorded there; a vote ingested or changed since can move it.

## Not every meeting may be written yet

Read this before step 5. The dry run of 2026-12-26 was read vote by vote, and the reading is `docs/runbooks/birmingham-votes-reread-reading.md`: 134 lines, 102 of them `stop`, in 58 of the 78 meetings read. All 102 stop for one reason. `apply` deletes the member rows of a vote it recounts and writes back one row for each name the roster resolves on the meeting's day, and production's roster does not resolve five council members on the days of those meetings (Lundy, Parker, O’Quinn, Hoyt and Smitherman, each printed by the minutes as voting). Written as the code stands, each of those votes would lose the member row of one to three members and hold fewer rows than its count.

So the writing steps below name, with `--clip`, only 17 meetings: clips 230, 338, 447, 573, 646, 685, 687, 688, 696, 837, 927, 951, 985, 1025, 1133, 1376 and 2001. They are the 20 meetings that hold no `stop` line, less three that the closing review of 2026-12-26 found the same fault in: clips 482, 570 and 599. In each of the three the one vote to recount (votes 9435, 8609 and 8306, `count corrected`, each `reads right` in the reading file) has `"absent_unresolved": ["Smitherman"]` in `passages.jsonl`, and the minutes print `Absent: Smitherman` in the roll call: `apply` would delete the vote's member rows and write back no `absent` row for him. The listing does not show it, because `not on the roster:` prints only the names read as voting, and the reading looked only at those. Whether production holds an `absent` row for him on those votes was not seen. In the 17 the dry run would recount 12 votes (8 `count corrected` and 4 `tally corrected`, votes 7634, 7580, 7554 and 5963), write the text alone of 10 more (`text corrected`, one in each of clips 338, 646, 685, 687, 688, 696, 927, 985, 1133 and 1376), and add none; so 14 of the 17 are written, and three (clips 230, 447 and 1025) hold only votes left alone and votes not stored. The 10 were counted from the listing (`dry-run.txt` of 2026-12-26); the reading file and `passages.jsonl` hold no `text corrected` vote, and a count made from them misses these. The other 61 meetings (the 58 with a `stop` line, 1152 among them, and those three) wait for the operator's ruling on how the member rows are to be kept: the roster's terms mended on production, `apply` changed to keep the stored row of a name it does not resolve, or both. That is row `D257` of `docs/DEBT.md`, and a change of code is a plan of its own. Two read-only statements say what production holds; neither has been run on production (a session ran both on a throwaway database built from the migrations, where the first printed nothing and the second printed `6|Crystal N. Smitherman|2025-10-28||t|{}` and `5|Darrell O'Quinn|2025-10-28||t|{}`):

    psql "$DATABASE_URL" -At -c "SELECT v.id, v.yeas, count(mv.id) FILTER (WHERE mv.position = 'yea') AS yea_rows, count(mv.id) FILTER (WHERE mv.council_member_id IS NULL) AS rows_with_no_member, string_agg(mv.member_name, ', ' ORDER BY mv.member_name) FILTER (WHERE mv.member_name IN ('Hoyt', 'Parker', 'O’Quinn', 'Lundy', 'Smitherman')) AS held FROM votes v LEFT JOIN member_votes mv ON mv.vote_id = v.id WHERE v.id IN (10296, 9088, 7531, 5009, 4500, 3555, 1856) GROUP BY v.id ORDER BY v.id;"
    psql "$DATABASE_URL" -At -c "SELECT cm.id, cm.name, cm.term_start, cm.term_end, cm.active, cm.aliases FROM council_members cm JOIN municipalities mu ON mu.id = cm.municipality_id WHERE mu.slug = 'birmingham' AND (cm.name ILIKE '%Hoyt%' OR cm.name ILIKE '%Parker%' OR cm.name ILIKE '%Quinn%' OR cm.name ILIKE '%Lundy%' OR cm.name ILIKE '%Smitherman%') ORDER BY cm.name, cm.term_start;"

The first says, for seven of the stopped votes, whether the stored rows hold the names the dry run did not resolve; the second shows the roster rows and their terms.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. The re-read runs from the checkout and needs no deploy of its own; step 1's deploy is for the meetings the worker ingests next.

Steps 3, 4, 7, 8 and 9 write nothing to production. Step 5 removes the votes of clip 1219 and step 6 corrects votes and hides links, each only with its own word (`--apply`, `apply`), each after a listing the operator reads, and each saving the rows it will change to a file before it writes.

Keep until the work is accepted: the directories `data/minutes_cache/vote-numbers/` (the minutes texts) and `data/minutes_cache/reread/` (the files of the read-only run of 2026-12-26, and under `after-merge/` what the steps below add). Git ignores both.

One committed file of written rulings is read by steps 3 and 6: `docs/runbooks/birmingham-vote-numbers-withheld.md` (the votes whose number is held back).

## Step 1. Deploy the worker

    scripts/deploy.sh --service worker

So that a meeting ingested from now on is read by the corrected reader, and no new merged vote is stored while the steps run. The deploy is the operator's (`AGENTS.md`, Commands); no session ran it.

## Step 2. A shell that can write

The read-only run set `PGOPTIONS` to make every transaction read-only, and a writing step fails under it. In the terminal the steps are run in:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)

The `echo` prints `not set`. Stop if it prints anything else.

## Step 3. Bring the cache over, detect, fetch, and the dry run

The read-only run saved the minutes and its own files in the plan's worktree. Copy both, so the city is not asked twice and the listings below have something to be compared with:

    mkdir -p data/minutes_cache/reread/after-merge
    cp -r --update=none .claude/worktrees/birmingham-votes-end-at-their-own-tally/data/minutes_cache/vote-numbers data/minutes_cache/
    cp -r --update=none .claude/worktrees/birmingham-votes-end-at-their-own-tally/data/minutes_cache/reread data/minutes_cache/
    venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham --out data/minutes_cache/reread/after-merge/detect.txt
    diff data/minutes_cache/reread/detect.txt data/minutes_cache/reread/after-merge/detect.txt

`detect` reads the database alone. On 2026-12-26 its first four lines were `city=birmingham votes read=10246`, `stored tally is not its own text's=128 (no Nays line of its own=12)`, `cannot tell, no context in the stored text=0` and `meetings=79`. The `diff` prints nothing when the two listings agree; a line it prints is a vote ingested or changed in between, and is read.

    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --delay 2.0

Its last line is `meetings=<n> fetched=<n> cached=<n> skipped=<n>`; expect `meetings=78 fetched=0 cached=78 skipped=0`. A `fetched` above 0 is a meeting the cache did not hold, asked of the city two seconds after the one before; that is not a stop. A `skipped` above 0 is a meeting with no minutes link or one for which no PDF with text came back; `--retry-skipped` on the same line asks for those again, and a meeting still skipped is listed `minutes not read` by the dry run and is not written.

    venv/bin/python scripts/reread_minutes_votes.py dry-run --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/reread/after-merge/dry-run.txt --passages data/minutes_cache/reread/after-merge/passages.jsonl
    diff data/minutes_cache/reread/dry-run.txt data/minutes_cache/reread/after-merge/dry-run.txt

The dry run's last line is `nothing written`. Its first eight lines on 2026-12-26 are under Record. The `diff` prints nothing when the listing is the one that was read. Stop when it prints a line: a vote the `diff` shows was not read against its passage, and its meeting is left out of step 6 until it has been (the passage is in `after-merge/passages.jsonl`; the form of a reading line is in `docs/runbooks/birmingham-votes-reread-reading.md`).

Also a stop, whatever the `diff` says: a line `shares its minutes with clip ...` under any meeting but 1219's twin (a pair nobody has named; the read-only run listed none), and a line `not written, a stored vote was not found`.

## Step 4. The reading's stop lines

    grep -c '| stop |' docs/runbooks/birmingham-votes-reread-reading.md

It prints `102` for the file as committed on 2026-12-26. Every meeting that holds a `stop` line is left out of step 6, which is why step 6 names its meetings; "Not every meeting may be written yet" above has the list of the meetings written: the 20 with none, less the three it names. When the operator's ruling has been carried out and a later reading changes a `stop` line to `reads right`, that vote's meeting joins the list.

## Step 5. Remove the votes of clip 1219

This comes before any `apply`. The removal wants every vote of clip 1219 to be word for word a vote of clip 1152, and the re-read changes the text of clip 1152's merged vote; once clip 1152 is written, the removal is refused (`test_the_wrong_meeting_is_removed_first_and_its_twin_is_then_reread` in `tests/services/test_minutes_reread.py` holds both orders). It does not wait for the ruling on the member rows: the five votes are another day's, whatever rows they hold.

    venv/bin/python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219 > data/minutes_cache/reread/after-merge/remove-1219.txt
    diff data/minutes_cache/reread/remove-1219.txt data/minutes_cache/reread/after-merge/remove-1219.txt

Nothing is written. The file of 2026-12-26 holds five vote lines (votes 3686 to 3690, each `= vote <id> of clip 1152 (2019-01-22)`, quoted under Record), then `votes=5 all word for word those of clip 1152` and `nothing written`. The `diff` prints nothing when the listing is the same. Stop on any line beginning `refused:` (the command then exits 1): a vote that is not word for word another meeting's, votes of more than one other meeting, or a manual link on a vote of the clip. Then remove:

    venv/bin/python scripts/reread_minutes_votes.py remove --city birmingham --clip 1219 --apply --save data/minutes_cache/reread/after-merge/removed-1219.json

Its last two lines are `rows saved to data/minutes_cache/reread/after-merge/removed-1219.json` and `removed=5`. The votes go in one statement, their member rows and links with them; the meeting keeps its row and stays marked as scanned, so ingest does not read the wrong minutes again. A save file that exists is refused with exit 1 and nothing is removed. A second run of the dry-run line prints `votes=0, no first-writer minutes vote to remove` and `nothing written`.

The lines that tell whether this step worked are the ones `test_remove_saves_the_rows_then_deletes_in_one_statement_and_a_second_run_removes_nothing` runs.

## Step 6. The dry run again, then write the meetings with no stop line

    venv/bin/python scripts/reread_minutes_votes.py dry-run --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --out data/minutes_cache/reread/after-merge/dry-run-2.txt
    diff data/minutes_cache/reread/after-merge/dry-run.txt data/minutes_cache/reread/after-merge/dry-run-2.txt

Expect the `diff` to print nothing: on built texts a session saw the listing after the removal equal to the one before it, the named clip still listed `named as not its minutes` with no vote line and its twin read as before. A line it prints is read before anything is written.

Then write, naming the 17 meetings (a clip added to this list is one whose every line in the reading file is `reads right` and whose objects in `passages.jsonl` name no member in `absent_unresolved`):

    venv/bin/python scripts/reread_minutes_votes.py apply --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --clip 230 --clip 338 --clip 447 --clip 573 --clip 646 --clip 685 --clip 687 --clip 688 --clip 696 --clip 837 --clip 927 --clip 951 --clip 985 --clip 1025 --clip 1133 --clip 1376 --clip 2001 --save data/minutes_cache/reread/after-merge/saved.json --out data/minutes_cache/reread/after-merge/apply.txt

It prints the listing of those meetings, then `rows saved to data/minutes_cache/reread/after-merge/saved.json`, then for each meeting, as soon as it is written, one line `inserted vote <id> after vote <after_id> clip <clip> external_id <clip>-vote-<n>` for each vote it adds and one line `clip <clip>: corrected=<n> added=<n> links deactivated=<n>`, and last `meetings written=<n> votes corrected=<n> votes added=<n> links deactivated=<n>`. Each meeting is one transaction of at most five statements, and a stored vote keeps its id. `corrected` counts every row the first statement changed, the `text corrected` ones included, so `votes corrected` is expected to be 22 (the 12 and the 10 `text corrected` votes of those meetings, the figure the listing's third line gives as `text corrected=`) and `meetings written` 14; `votes added` is expected to be 0 and `links deactivated` 2 (item 41018 of vote 7580 and item 40901 of vote 7554). The `clip` line is printed for a meeting a statement was issued for, so the three meetings with nothing to write (clips 230, 447 and 1025) are expected to have none, which no session saw in a run that also wrote; clips 338, 646, 985, 1133 and 1376, whose one written vote is `text corrected`, each print `corrected=1 added=0 links deactivated=0` and are in `saved.json`. Stop when a vote line of the listing is not the line step 3's dry run gave for that vote.

Then the same line again with new file names:

    venv/bin/python scripts/reread_minutes_votes.py apply --city birmingham --cache data/minutes_cache/vote-numbers --not-its-minutes 1219 --withhold docs/runbooks/birmingham-vote-numbers-withheld.md --clip 230 --clip 338 --clip 447 --clip 573 --clip 646 --clip 685 --clip 687 --clip 688 --clip 696 --clip 837 --clip 927 --clip 951 --clip 985 --clip 1025 --clip 1133 --clip 1376 --clip 2001 --save data/minutes_cache/reread/after-merge/saved-2.json --out data/minutes_cache/reread/after-merge/apply-2.txt

Its last line is `nothing to do`, and it writes no `saved-2.json`. A run stopped part way leaves whole meetings written; the same line with a new `--save` name writes the rest.

The lines that tell whether this step worked are the ones `test_the_runbooks_lines_first_run_second_run_and_a_run_resumed` in `tests/services/test_minutes_reread.py` runs: `nothing written`, the `clip` and `meetings written` lines, and `nothing to do`.

## Step 7. Detect again

    venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham --out data/minutes_cache/reread/after-merge/detect-2.txt

Every vote it still lists is expected to be one of two kinds: a vote of a meeting left out of step 6, or one of the 12 votes the re-read leaves alone (its line ends `its own Ayes line has no Nays line of its own`; 11 of them are in the 17 meetings). No vote of clip 1219 is listed. A vote of the 17 meetings listed with `its own tally reads` is a stop, and is written down.

## Step 8. The meeting of 2019-10-22

    psql "$DATABASE_URL" -At -c "SELECT m.id, m.meeting_date, (SELECT count(*) FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text') AS minutes_votes FROM meetings m JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND m.external_id = '1219';"

It prints the meeting's id, `2019-10-22` and `0`. Open the page of that id in the Windows browser and write down what it shows where the votes were:

    https://docket.pub/al/birmingham/meetings/<id>/

The meeting still links to the minutes of 2019-01-22 (row `D262`).

## Step 9. The next day, what the matcher did

After the worker's daily `vote_matching` task has run once. The four `tally corrected` votes of step 6, with the dry run's `next match` for each: vote 7634, item 41255 by `structured_fact`; vote 7580, none; vote 7554, none; vote 5963, item 33538 `REQUEST FROM THE PUBLIC` by `text_similarity`, which is not what was voted on (row `D26`).

    psql "$DATABASE_URL" -At -c "SELECT v.id, v.yeas, v.nays, v.abstentions, v.result, v.resolution_number, vai.agenda_item_id, vai.match_method, vai.association_type, vai.is_active FROM votes v LEFT JOIN vote_agenda_items vai ON vai.vote_id = v.id WHERE v.id IN (7634, 7580, 7554, 5963) ORDER BY v.id, vai.agenda_item_id;"

Each deactivated link reads `f` in the last column, and a link the matcher made since reads `t`. Write down each vote's links beside its `next match`.

## Step 10. The numbers

The steps of `docs/runbooks/birmingham-vote-numbers.md`, from its step 1, with a fresh listing and `--withhold` on the correction, as that runbook now says at its top.

## Undo

A `count corrected` or `tally corrected` vote is put back from `saved.json`, which holds, for each meeting written, the `votes` rows, the `member_votes` rows and the `vote_agenda_items` rows as they were; no command reads the file back, and the restoring is by hand. The old member rows of a merged vote are words of the minutes stored as members and are not worth restoring. A vote `apply` added is deleted by the id its `inserted vote` line gives (`apply.txt` keeps the lines):

    psql "$DATABASE_URL" -c "DELETE FROM votes WHERE id IN (<ids>) AND source = 'minutes_text' AND minutes_reader IS NULL;"

The removed votes of clip 1219 are in `removed-1219.json` in the same form, and putting them back is by hand too.

## What a session ran

Run by the M7 session of plan `birmingham-votes-end-at-their-own-tally` on 2026-12-26, on a throwaway database built from the migrations (`tools/test-db --suffix m7`). Not run: the `scripts/deploy.sh` line, the `export` and its `railway` call, and anything against production or the city. The paths under `data/minutes_cache/` were a directory of the session's scratchpad standing for it, and the `cp` source a second scratch directory, with the same program and flags; nothing was written under the worktree's own `data/`.

The database held four meetings of `birmingham` seeded from the built texts of `tests/services/test_minutes_reread.py`, stored as the reading before the tally rule gave them: clip 687 (2013-10-01, an empty `Nays:` line), clip 688 (2013-10-08, a block of several tallies with one swallowed vote stored nowhere), and clips 1152 (2019-01-22) and 1219 (2019-10-22) from one text. The cache held the texts of 687, 688 and 1152. The lines above were run first as the read-only run would have run them (`detect`, `fetch`, `remove`, `dry-run`), to have files to compare with, and then in the order of the steps:

- Step 2: `echo "${PGOPTIONS:-not set}"` printed `not set`.
- Step 3: `mkdir` and both `cp` lines exited 0. `detect` began `city=birmingham votes read=8`, `stored tally is not its own text's=4 (no Nays line of its own=0)`, `cannot tell, no context in the stored text=0`, `meetings=4`; its `diff` printed nothing. `fetch` printed `2013-10-01 clip 687 cached`, `2013-10-08 clip 688 cached`, `2019-01-22 clip 1152 cached` and `meetings=3 fetched=0 cached=3 skipped=0`: no request was made, and clip 1219 was left out. The dry run ended `nothing written` and its `diff` printed nothing. Its listing held `vote 1: count corrected 9-2-0 passed -> 9-0-0 passed`, `vote 3: tally corrected 54-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13; links kept 0, to deactivate 0; next match none`, `new vote after vote 3: 2-1-0 passed; number 1952-13; next match none`, `vote 5: tally corrected 36-0-0 passed -> 9-0-0 passed; number 1954-13 -> 1953-13; links kept 0, to deactivate 0; next match none; not on the roster: Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson` and `2019-10-22 clip 1219: named as not its minutes`.
- Step 4: the `grep` printed `102`.
- Step 5: the dry run's `diff` printed nothing. With `--apply --save` the output was `vote 7 = vote 5 of clip 1152 (2019-01-22); member rows 20; links 0 (active 0, manual 0)`, `vote 8 = vote 6 of clip 1152 (2019-01-22); member rows 9; links 0 (active 0, manual 0)`, `votes=2 all word for word those of clip 1152`, `rows saved to data/minutes_cache/reread/after-merge/removed-1219.json`, `removed=2`. The dry-run line again printed `votes=0, no first-writer minutes vote to remove` and `nothing written`.
- Step 6: the second dry run ended `nothing written` and its `diff` against the first printed nothing. `apply --clip 687 --clip 688` (clip 1152 left out, as a meeting with a `stop` line is) began `city=birmingham meetings=2` and ended `rows saved to data/minutes_cache/reread/after-merge/saved.json`, `clip 687: corrected=1 added=0 links deactivated=0`, `inserted vote 9 after vote 3 clip 688 external_id 688-vote-3`, `clip 688: corrected=2 added=1 links deactivated=0`, `meetings written=2 votes corrected=3 votes added=1 links deactivated=0`. The same line with new file names ended `nothing to do` and left no `saved-2.json`.
- Step 7: `detect` began `city=birmingham votes read=7`, `stored tally is not its own text's=1 (no Nays line of its own=0)`, and listed only `vote 5 2019-01-22 clip 1152: stored 36-0-0, its own tally reads 9-0-0`, the meeting left out.
- Step 8: the statement printed `4|2019-10-22|0`. No page was opened.
- Step 9: the statement exited 0 and printed no row (the database holds none of the four ids).
- Undo: the `DELETE` with `9` for `<ids>` printed `DELETE 1`. `saved.json` held the keys `slug` and `meetings`, and its first meeting `meeting_id`, `clip`, `meeting_date`, `votes`, `member_votes` and `vote_agenda_items`.

The two statements of "Not every meeting may be written yet" were run by the M6 session, as that section says.

## Record

The read-only run, 2026-12-26, by the operator, against production with `PGOPTIONS='-c default_transaction_read_only=on'` (`counts.txt` begins `on`), from the worktree of plan `birmingham-votes-end-at-their-own-tally`; its seven files are in that worktree's `data/minutes_cache/reread/`. Read from the files by the plan's M6 session, not observed being made.

`counts.txt`: `10246|147|3063` (first-writer minutes votes, those holding a member more than once, the highest `yeas`); `86|61|8|3` (votes with more nays counted than nay rows while their yeas agree, their meetings, those with as many nays as ayes or more, those stored `failed`); `contested|17|14` and `split_vote|164|147` (badges, and items, linked to a vote whose counts are not its rows).

`detect.txt`: `city=birmingham votes read=10246`, `stored tally is not its own text's=128 (no Nays line of its own=12)`, `cannot tell, no context in the stored text=0`, `meetings=79`.

`fetch.txt` ends `meetings=78 fetched=62 cached=16 skipped=0`.

`texts.txt` ends `texts=219 first reading=3218 tally rule=3224`, `same=3067 tally differs=114 text only=25 no longer read=12 added=18`, `votes of one tally whose empty Nays line was followed by words=92`, `other block-pattern votes of one tally read differently=1`, `texts with an added vote and no tally that differs=3`. The one vote of the check line is vote 7602, an empty `Abstained:` line, read as the rule says.

`dry-run.txt` begins:

    city=birmingham meetings=79
    minutes read=78 not fetched=0 not read=0 no minutes link=0 shares its minutes=0 named as not its minutes=1
    stored votes=1156 unchanged=1005 tally corrected=21 count corrected=93 text corrected=25 new votes=8
    left alone=12 (no Nays line of its own=12, already stored as another vote=0, not found in the minutes=0)
    not stored, outside any stored block=10
    meetings not written, a stored vote was not found=0
    numbers of tally-corrected votes: kept=4 changed=6 set to NULL=11 set from NULL=0 withheld by a written ruling=0
    links of tally-corrected votes: kept=256 to deactivate=6 manual=0 inactive=1

`remove-1219.txt`, whole:

    vote 3686 = vote 4053 of clip 1152 (2019-01-22); member rows 31; links 53 (active 53, manual 0)
    vote 3687 = vote 4054 of clip 1152 (2019-01-22); member rows 9; links 0 (active 0, manual 0)
    vote 3688 = vote 4055 of clip 1152 (2019-01-22); member rows 26; links 1 (active 1, manual 0)
    vote 3689 = vote 4056 of clip 1152 (2019-01-22); member rows 9; links 0 (active 0, manual 0)
    vote 3690 = vote 4057 of clip 1152 (2019-01-22); member rows 9; links 0 (active 0, manual 0)
    votes=5 all word for word those of clip 1152
    nothing written

The reading: `docs/runbooks/birmingham-votes-reread-reading.md`, 134 lines, 102 `stop` and 32 `reads right`.

The two statements on the member rows and the roster: run read-only on production on 2026-12-26 (Central) by an interactive session at the operator's word, from the main checkout on merge `b0ff930`; output kept in `data/minutes_cache/reread/after-merge/member-rows-and-roster.txt`. The first printed `1856|223|18|0|O’Quinn, O’Quinn, Smitherman, Smitherman, Smitherman`, `3555|9|9|0|Hoyt, O’Quinn, Parker, Parker, Smitherman`, `4500|8|8|0|Hoyt, O’Quinn, Parker`, `5009|8|8|0|Hoyt, Lundy, Parker`, `7531|9|9|0|Hoyt, Lundy`, `9088|9|9|0|Hoyt, Parker, Smitherman` and `10296|8|8|0|Hoyt, Parker, Smitherman`: the stored rows hold the names, and none is without a member. The second printed `34|Carole Smitherman|2005-11-08|2017-11-14|f|{}`, `6|Crystal N. Smitherman|2005-11-08||t|{}`, `5|Darrell O'Quinn|2025-10-28||t|{}`, `36|Marcus Lundy|2009-11-10|2013-11-12|f|{}`, `40|Maxine Parker|2005-11-08|2009-11-10|f|{}`, `30|Steven W. Hoyt|2005-11-08|2017-11-14|f|{}` and `31|William A. Parker|2005-11-08|2017-11-14|f|{}`. The dry run's standard error names `Parker` (members 31 and 40) and `Smitherman` (members 6 and 34) as ambiguous on the days it reads them. Whether those terms are the ones served was not checked against a source; the ruling is the operator's (`D257`).

Step 1, the worker's deploy: the operator said on 2026-12-26 (Central) that the worker was deployed, before step 5 was run. No session ran or observed it.

Step 2, the shell: for steps 5 and 6 `echo "${PGOPTIONS:-not set}"` printed `not set`. Steps 3, 4, 7, 8 and 9 were run with `PGOPTIONS='-c default_transaction_read_only=on'` set, which the steps allow since they write nothing.

Step 3, the cache, `detect`, `fetch` and the dry run: run on 2026-12-26 (Central) by the same session, in `/home/thinkdarrell/docket-pub`. `detect` began with the four lines of the read-only run and its `diff` printed nothing. `fetch` ended `meetings=78 fetched=0 cached=78 skipped=0`. The dry run ended `nothing written` and its `diff` printed nothing; no `shares its minutes with` line and no `not written` line.

Step 4, the stop lines: the `grep` printed `102`.

Step 5, the removal of clip 1219's votes: run on 2026-12-27 about 04:26 UTC, at the operator's word ("worker is deployed, go ahead"). The listing's `diff` printed nothing. With `--apply --save` the output was the five vote lines above, `votes=5 all word for word those of clip 1152`, `rows saved to data/minutes_cache/reread/after-merge/removed-1219.json` and `removed=5`. The dry-run line again printed `votes=0, no first-writer minutes vote to remove` and `nothing written`.

Step 6, the second dry run and `apply`: run on 2026-12-27 about 04:27 UTC. The second dry run ended `nothing written` and its `diff` against step 3's printed nothing. `apply` on the 17 clips began `city=birmingham meetings=17`, `minutes read=17 ...`, `stored votes=246 unchanged=213 tally corrected=4 count corrected=8 text corrected=10 new votes=0`, then `rows saved to data/minutes_cache/reread/after-merge/saved.json`, then `clip 338: corrected=1`, `clip 573: corrected=1`, `clip 646: corrected=1`, `clip 685: corrected=3`, `clip 687: corrected=2`, `clip 688: corrected=2 added=0 links deactivated=1`, `clip 696: corrected=4 added=0 links deactivated=1`, `clip 837: corrected=1`, `clip 927: corrected=2`, `clip 951: corrected=1`, `clip 985: corrected=1`, `clip 1133: corrected=1`, `clip 1376: corrected=1`, `clip 2001: corrected=1` (each other line `added=0 links deactivated=0`), and last `meetings written=14 votes corrected=22 votes added=0 links deactivated=2`. Clips 230, 447 and 1025 printed no `clip` line, as expected. The same line with new file names ended `nothing to do` and wrote no `saved-2.json`. The full output is `after-merge/apply.stdout`.

Step 7, `detect` again: began `city=birmingham votes read=10241`, `stored tally is not its own text's=114 (no Nays line of its own=12)`, `cannot tell, no context in the stored text=0`, `meetings=70`. Of the 17 meetings it lists only the 11 votes left alone (10716, 10717, 9989, 9719, 9721, 7959, 7618, 5510, 5080, 4195, 3267), each ending `its own Ayes line has no Nays line of its own`; no vote of clip 1219.

Step 8, the meeting page of 2019-10-22: the statement printed `350|2019-10-22|0`. The operator opened `https://docket.pub/al/birmingham/meetings/350/` on 2026-12-26 (Central) and reported that it shows 0 votes recorded.

Step 9, the links the next day: run read-only on 2026-12-27 15:32 UTC; the matcher's new links carry `created_at` 2026-12-27 15:01 UTC. The statement printed `5963|0|5|0|failed||33538|text_similarity|explicit|t`, `7554|0|8|0|failed||40901|text_similarity|explicit|f`, `7580|0|9|0|failed|1953-13|41006|structured_fact|explicit|t`, `7580|0|9|0|failed|1953-13|41018|text_similarity|explicit|f` and `7634|0|8|0|failed||41255|structured_fact|explicit|t`. Beside each `next match`: vote 7634, item 41255 by `structured_fact`, as listed; vote 5963, item 33538 `REQUEST FROM THE PUBLIC` by `text_similarity`, as listed, and not what was voted on (`D26`); vote 7554, none, as listed, its old link inactive; vote 7580, listed `none`, and the matcher linked item 41006 (`(ph) ITEM 2. A Resolution relative to the application of Tien Quoc Tr...`) by `structured_fact`, which the dry run did not foresee and nobody has read against the minutes; its old link to item 41018 is inactive.

Step 10, the numbers: not yet run.
