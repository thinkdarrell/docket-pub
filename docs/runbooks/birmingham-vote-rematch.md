# Birmingham: link each stored minutes vote to its agenda item from its own passage, by the three methods switched on, and queue every other vote for a ruling

The operator's steps that set every stored Birmingham minutes vote's own passage (the nine columns of `docs/runbooks/birmingham-vote-passages.md`) against the agenda items of its meeting with the passage-to-item matcher (`propose_links` in `src/docket/analysis/vote_item_match.py`, its rules pinned by decision `0175`), write a link for each vote that has none where the matcher's method is one of the three switched on (`case_number` and `text`: 99 of 100 right in the blind reading of 2026-12-29; `amount`: 103 of 104 in the sealed reading of 2027-01-02, decision `0186`; `consent_section`, the consent agenda's vote's, was switched off on 2027-01-02, decision `0188`), and write every other vote, with the matcher's suggestion and its reason, to a queue file per year that plan `birmingham-vote-rulings` reads. Steps 1 to 7 are step 4 of the vote-linking effort (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5) and step 8, the items whose own documents say why no vote was taken, its step 6; they follow the merge of the pull request of plan `birmingham-vote-rematch`. What each command does is in `docs/specs/votes.md`, "The rematch"; why, in decision `0183`. On the copy of the operator's export of 2027-01-01 the dry run over every year would link 2,192 more votes: from 4,749 of 10,520 linked (45.1%) to 6,941 (66.0%); 610 of them by `amount`, switched on since this page was rehearsed.

None of these steps is a factory session's, and every step that writes is the operator's, from the operator's machine. Nothing below is evidence until it has been run and what it printed is written under "Record" at the end. No step has run on production. Every figure given as expected comes from two rehearsals on other databases, recorded under "What a session ran": the copy of the operator's export of production of 2027-01-01T21:02Z (`docket_pilot_links`, loaded on the development machine with its votes' passages backfilled), where the dry run was made for every year and the apply for 2026 alone, and a throwaway database of one seeded meeting; production takes in meetings every day, so each figure a writing step is held to is taken from that day's own dry run and never from this page.

One command line, `scripts/rematch_vote_passages.py`, does the reading and the writing. Without `--apply` it is a dry run in a transaction it declares read-only: it puts every minutes vote of the years asked in one of nine states, prints one line per year and one for the total, and writes three files, the plan (`--out`), the queue (`--queue`, one `queue-<year>.jsonl` a year) and the printed lines (`--figures`). The writing line reads the dry run's plan file back (`--plan`), so that what is written is what the operator read, and adds `--apply --save FILE --expect N`. The write is held to the count the dry run printed, saves the rows it is about to insert to a file it never writes over, writes one meeting per transaction in one INSERT that repeats every condition the dry run read (the vote still the city's, from the minutes, with no minutes reader, no no-item ruling, the same passage offsets and reader version, and no active link), leaves a pair whose row already exists as it is (a hidden link is never rewritten, decision `0162`), rolls a meeting back whole when the statement writes another count of rows than planned, never touches a vote that has an active link or a no-item ruling, deletes nothing, and has nothing to do when typed a second time. Exit statuses: 0 done (a dry run and `nothing to do` included); 1 an unknown city; 2 a file or an argument that is wrong (a cache or plan file that is not there, a save file that exists, `--apply` without `--save` and `--expect`); 3 a refused write (the count was not the plan's, nothing written; or a meeting rolled back, the rest written).

## Before the first step

The rulings of a year come before its rematch (added 2027-01-02 by plan `birmingham-vote-rulings`; decision `0187`). For each year that has approved files under `docs/runbooks/birmingham-vote-rulings/`, 2018 to 2026 today, `docs/runbooks/birmingham-vote-rulings.md` is run first and steps 3 and 4 below after it, so the years of this page need not all be written on one day. `new_link` is then lower than the copy's figures in step 3, by the votes the files rule: 82 (2018), 61 (2019), 72 (2020), 51 (2021), 34 (2022), 6 (2023), 11 (2024), 14 (2025) and 7 (2026) on the copy, with the three methods of decision `0175` on. That page also says what the years without files wait for.

Three things come before both pages, in the outline's order. The steps of `docs/runbooks/birmingham-vote-numbers.md` (the numbers recovered from the minutes and the number links ruled wrong; its Record must say its steps 1 to 8 ran), because they rewrite vote rows and hide links, and the rematch reads both. The steps of `docs/runbooks/birmingham-vote-passages.md` for every year 2008 to 2026 (its Record's step 5, nineteen `written` figures), because the rematch reads each vote's `passage_reader`, `passage_start` and `passage_end` and pairs the vote with the passage the cached minutes give at those offsets: a vote the backfill has not reached is `unlinked`, reason `no_passage`, on the year's line and in the queue, and is not linked. And that runbook's step 3, which fills the shared minutes cache (`$CACHE` below) with every archived meeting's minutes: a meeting whose text is not in the cache is listed `no cached text` and its votes `unlinked no_cached_text`.

The twins. Ten Birmingham meetings are five pairs whose minutes are word for word another day's (`docs/research/2027-01-01-vote-links-finish/twins.md` says which of each pair holds the wrong minutes; `D263`). Until the operator settles a pair with `scripts/reread_minutes_votes.py remove --city birmingham --clip <clip>` (`docs/runbooks/birmingham-votes-reread.md`, step 5's form: first as a dry run, then with `--apply --save`), both meetings of it are held out of the apply and the queue alike: step 3 writes their clips to `$RUN/hold-clips.txt` and every dry run and apply is given `--hold-clips` with that file. A held meeting is counted `held=` on its year's line, its votes get no line, and nothing is written for them. When a pair is settled, strike its two clips from the file and run that year's steps 3 and 4 again, which then plan and write the surviving meeting's votes.

What is not read by hand here. The dry run lists, beside the new links, three kinds of existing link the matcher does not confirm: `unconfirmed` (an active link and the matcher proposes nothing), `contradicted` (a one-to-one link the matcher would replace with another item) and `consent_differs` (the consent agenda's vote, or a vote carrying the daily matcher's consent links, whose item set differs from the matcher's, item by item). On the copy they are 542, 563 and 541 votes, 1,646 of the 4,448 linked votes read. The operator does not hand-read them, and this page's apply never changes them: they go to the queue files with the suggestions and the unlinked, and plan `birmingham-vote-rulings` has them read blind, row by row, under its conventions, with a ruling the operator approves; the outline's "hand-check each group before any apply" is met there, and the measure of the methods is that plan's sealed scoring (decisions `0175`, `0176` and `0186`), not a reading here. A method is switched on or off by a ruling and a change to `METHODS_ON` in `src/docket/services/vote_passage_rematch.py`, never by an edit made on the day.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit; `git log --oneline -1` is the merge or later). Never on the worker: a second heavy Python process there runs it out of memory. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export RUN=/home/thinkdarrell/docket-pub-runs/vote-rematch
    export CACHE=data/minutes_cache/vote-numbers
    mkdir -p "$RUN"
    export PGOPTIONS='-c default_transaction_read_only=on'

`$RUN` is a directory outside the repository for the hold file, the plan files, the queue, the figures and the save files; keep it until the work is accepted, and hand its `queue/` directory to plan `birmingham-vote-rulings`. `$CACHE` is the minutes cache the passages runbook filled (`minutes-<clip>.txt` files under the checkout, which git ignores); nothing here fetches anything.

`PGOPTIONS` as set above makes every session the terminal opens one that may not write, and it stays set for every line but the writing line of step 4, the matching of step 6 and the undo. The dry runs, the checks and the `psql` lines all run under it. Under it the writing line reads the plan, saves the rows to its save file (a SELECT and a file, which a read-only session allows) and then fails at its first locking read with a traceback that ends `psycopg2.errors.ReadOnlySqlTransaction: cannot execute SELECT FOR UPDATE in a read-only transaction`, exit 1, having written nothing to the database; the save file it made records no write, so it is removed before the writing run is made, or the writing run is given another save file's name.

After any command, `echo "exit=$?"` prints its exit status.

The steps are in order. Steps 1, 3 and 5 write nothing to production. Step 2 is the deploy. Step 4 writes, one year at a time, each year from the plan file of its own dry run and behind the count that dry run printed; all nineteen years are written in one day. Step 6 is the morning after, and step 8 comes after it, on any day, with its own list, count, save file and undo. The worker's daily `vote_matching` task need not be avoided: it asks no tier of a Birmingham meeting before 2024 (decisions `0167` and `0178`), so it cannot link a planned vote of those years, and a planned vote of 2024 or later that it links meanwhile is passed over by the apply and counted `skipped`.

## Step 1. The starting figures, before the deploy

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year

Read only. The check puts every vote of the city in one of four states (`linked`, `no item`, `source missing`, `waiting`), one line for the city and one for each year, and counts three kinds of fault. Write down the `linked` line and every year's line: step 5 expects each up by what step 4 wrote for that year. On the copy as exported it read `linked=4749 (45.1%)`, `no item=23 (procedural=23, off_agenda=0)`, `source missing=305`, `waiting=5443`, the three faults `=0` and `check: ok`, the same figures as production's Record of 2026-12-29 (`docs/runbooks/birmingham-heading-links.md`), and the passages backfill changes no link, so production before this page is expected to read the same but for the meetings ingested and matched since. Exit 0.

## Step 2. Merge, then deploy the web service, then the worker

    git checkout main && git pull
    scripts/deploy.sh --service docket-web
    scripts/deploy.sh --service worker

In that order (`docs/specs/operations.md`, Deploying). The web service carries the role line of the item page and the meeting page (the part each vote played, printed before its result, and the sentence under a prevailing vote that was not the adoption; `docs/specs/votes.md`, "The rematch"), and its start runs the migrations, so migration `056_no_vote_reason` (this plan's M6: `agenda_items.no_vote_reason`, and `rematch_undo` added to the CHECK on `vote_agenda_items.deactivated_reason`) is applied by the first deploy when the merge holds it. The undo at the end of this page and step 8 need that migration and nothing else here does; the apply of step 4 writes `match_method` values (`passage_amount`, `passage_case_number`, `passage_text`) that no CHECK constrains. The worker carries nothing this page uses: the daily matcher's pauses for Birmingham before 2024 stay after the rematch (decision `0183`).

    railway ssh --service docket-web "cat /app/COMMIT_SHA"
    railway ssh --service worker     "cat /app/COMMIT_SHA"
    env -u PGOPTIONS venv/bin/python -m docket.migrations.runner --status | tail -2

Each `ssh` prints the commit of the merge or later. The runner's `--status` is run with `PGOPTIONS` unset for that one line (`env -u`), because the runner first makes sure its own table exists, which a read-only session refuses; it changes nothing else. Its last lines list the highest migrations the merge carries as `[applied]`; stop if one reads `[pending]`, deploy again and read the status again. The undo below is not run until `056` reads `[applied]`.

## Step 3. The hold file, and the dry run, one year at a time

The hold file, once:

    printf '# The ten twin clips (docs/research/2027-01-01-vote-links-finish/twins.md), held out of the apply and the queue until the operator settles them (D263).\n453\n454\n952\n953\n1329\n1253\n605\n600\n576\n511\n' > "$RUN/hold-clips.txt"

One clip a line, `#` beginning a comment. Then, for each year `<Y>` from 2008 to 2026:

    venv/bin/python scripts/rematch_vote_passages.py --city birmingham --cache "$CACHE" --year <Y> --hold-clips "$RUN/hold-clips.txt" --out "$RUN/plan-<Y>.json" --queue "$RUN/queue" --figures "$RUN/figures-<Y>.txt"

It reads the database in a transaction declared read-only and the cached minutes, and prints

    year=<Y> meetings=<m> read=<r> votes=<v> linked_before=<l> no_item_ruled=<n> new_link=<N> (amount=<b> case_number=<c> text=<d>) confirmed=<n> unconfirmed=<n> (manual=<n>) contradicted=<n> (manual=<n>) consent_differs=<n> (manual=<n> items=<n>) stretch_items=<n> suggestion=<n> (cited_number=<n> text+order=<n> text+series=<n> ...) no_item_suggestion=<n> unlinked=<n> (no_candidate=<n> two_or_more=<n> ...) video=<n> held=<h> would_link=<..>%
    total <the same line over the years asked, one here>
    plan: $RUN/plan-<Y>.json
    queue: 1 files in $RUN/queue (<q> lines)
    figures: $RUN/figures-<Y>.txt
    nothing written

and exit 0. `meetings` are the year's archived meetings and `read` those whose minutes were read against their items (a held meeting, a meeting with no item that is not a heading, one with no cached text, and one whose stored passages do not pair with the text are listed and not read; the plan file's `meetings` say which is which); `votes` the stored minutes votes of the meetings not held; `linked_before` those with an active link; `new_link=<N>` the votes with no link that the apply will link, by the three methods switched on, and the figure step 4 is held to, taken from this run's own line; `confirmed` the existing links the matcher agrees with; `unconfirmed`, `contradicted` and `consent_differs` the three kinds it does not (above, "What is not read by hand here"; `items` the differing items of the consent votes, one queue line each); `stretch_items` the items the agenda does not mark consent whose documents the minutes print among those the consent agenda's vote adopted, each asked about in the queue and written by nobody (decision `0189`; a vote that is `confirmed` may have some); `suggestion` a link by a method switched off, and `no_item_suggestion` a proposal of no item, each shown to a reader and written by nobody; `unlinked` the rest, each with its reason, the matcher's (`no_candidate`, `two_or_more`, `thin_text`, ...) or the run's (`no_passage`, `no_cached_text`, `hidden_pair`, `reader_differs`, `passages_differ`); `video` the meetings' video votes, which are not proposed; `held` the meetings held out; `would_link` the share of `votes` that `linked_before` and `new_link` make together. Each year's run adds its `queue-<Y>.jsonl` to the one `$RUN/queue` directory, so after the nineteenth the directory is the queue of every year, which is the input of plan `birmingham-vote-rulings`: one line per vote left (`suggestion`, `no_item_suggestion`, `unlinked`, `unconfirmed`, `contradicted`), and, for a consent agenda's vote in any state, one yes/no line per item its links and the matcher's proposals differ on. The plan and the figures files are written over by a second run of the same year; a year run again writes its queue file over and leaves the other years' files.

The copy's year lines, to compare with. The last dry run, of 2027-01-02 with `consent_section` off and the rules on like documents (`docs/research/2027-01-01-vote-links-finish/rematch-figures-2027-01-02-rules2.txt` has every figure): `new_link` 264 (2008), 347 (2009), 135 (2010), 97 (2011), 74 (2012), 97 (2013), 98 (2014), 136 (2015), 143 (2016), 124 (2017), 119 (2018), 117 (2019), 111 (2020), 101 (2021), 120 (2022), 17 (2023), 40 (2024), 32 (2025) and 4 (2026), 2,176 in all and 2,192 with the 16 of 2026 the rehearsal had written to the copy, by `text` 1,064, `amount` 610 and `case_number` 502 (the 16 apart); `confirmed` 2,867, `unconfirmed` 477, `contradicted` 571, `consent_differs` 534 with 4,887 differing items, `stretch_items` 2,340, `suggestion` 435, `no_item_suggestion` 77, `unlinked` 2,948 (the reasons beside those below: `no_own_name` 67, `consent_document` 18); the queue 11,756 lines; `would_link` 65.7% over all. The run before it, with `amount` switched on and five more rules that only suggest (`rematch-figures-2027-01-02-rules1.txt`; `rematch-figures-2027-01-01-m2b.txt` the run before them): `new_link` 267 (2008), 351 (2009), 135 (2010), 108 (2011), 97 (2012), 99 (2013), 122 (2014), 137 (2015), 144 (2016), 126 (2017), 122 (2018), 119 (2019), 123 (2020), 102 (2021), 120 (2022), 17 (2023), 40 (2024), 33 (2025), 20 (2026: that run's 4, and the 16 the rehearsal had written to the copy), 2,282 in all, by `text` 1,149, `amount` 618, `case_number` 512 and `consent_section` 3; `confirmed` 2,859, those 16 among them; `unconfirmed` 466, `contradicted` 581, `consent_differs` 543 with 4,901 differing items; `suggestion` 429 and `no_item_suggestion` 77; `unlinked` 2,864, of them `no_candidate` 2,327, `no_items` 326 (the 32 meetings with no stored item, `D293`), `two_or_more` 110, `no_passage` 20 (votes the passages backfill did not reach: 2010 2, 2013 12, and one-off rows elsewhere) and `no_cached_text` 6; 783 meetings read of 1,067, 10 held; the queue 9,318 lines for 4,960 votes; `would_link` from 54.4% (2011) to 87.2% (2026), 66.6% over all. Production's figures differ by the meetings ingested and the rows corrected since, and by the votes the passages backfill reached there; a year whose `new_link` is far from the copy's is read in its plan file before it is written (`jq '.lines[] | select(.state == "new_link")' "$RUN/plan-<Y>.json"` prints each with its method, its evidence and the item's printed number). Stop at `reader_differs` above 0 (a vote read by another version of the passage reader than the one this checkout carries: the passages runbook was run from an older or newer checkout, and nothing here is written until the two agree) and at a `passages differ` meeting in the plan file (a vote whose stored offsets pair with no passage of the cached text: the text in the cache is not the text the backfill read; fetch the meeting's minutes again, or read which).

## Step 4. The apply, one year at a time, in one day, and the second run

For each year, with `<N>` its `new_link` from the step 3 line of the same day, the writing line, with `PGOPTIONS` unset for this one line:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/rematch_vote_passages.py --city birmingham --plan "$RUN/plan-<Y>.json" --apply --save "$RUN/saved-<Y>.json" --expect <N>
    export PGOPTIONS='-c default_transaction_read_only=on'

The `echo` prints `not set`. The apply reads the plan file step 3 wrote (the computation is not made again: what is written is what was read), prints the year line and the total line from it, refuses before anything is written if `<N>` is not that plan's `new_link`, finds which planned votes still stand as planned, saves the rows it will insert (vote id, item id, `match_method`) to the save file, and then writes one meeting per transaction, under a lock on the meeting's planned votes, one INSERT each. Its last line is

    written=<rows> votes=<N> hidden=<h> skipped=<s> refused=0 saved=<the save file>

and exit 0: `rows` the link rows written (one a vote, with the methods switched on today), `votes` the votes linked, `hidden` the pairs left alone because a hidden row for them exists, `skipped` the planned votes that gained an active link or a no-item ruling between the dry run and the lock. Each row written carries `association_type` `explicit` (`consent_named` for a consent method's, none of which is switched on), `match_method` `passage_<method>`, `match_confidence` 0.97, 0.99 or 0.98 (the measured rates of decisions `0175` and `0186`), `excerpt_context` the method's evidence and the motion's words, `provisional` FALSE, `is_manual` FALSE, `is_active` TRUE. No row is deleted, no row is updated, and no vote with an active link or a ruling is touched. On the copy, 2026's 16 votes were written in about a second.

What makes the operator stop: `refused: --expect <N> where the plan has new_link=<n>; nothing written` (exit 3; the figure typed is not the plan file's: the plan file does not move, so take `<N>` from the year's line again); one or more lines `refused: clip <c>: <r> rows would be written where <p> were planned (<h> hidden pairs left alone); the meeting is rolled back` and exit 3 (a row of that meeting changed between the lock and the write; the other meetings are written and that one is not, and the save file names its rows too, which the undo's statement passes over since they were never active: run the year's dry run again to files of other names, which now plans that meeting alone, and write it with its count); `<file> exists and is not written over; name a save file that does not exist` (exit 2, before the database is read; a save file of that name is already there: read it, because it is the record of a write that was made, or of a writing run `PGOPTIONS` stopped, before choosing another name); a traceback ending `cannot execute SELECT FOR UPDATE in a read-only transaction` (`PGOPTIONS` was still set; nothing was written, and the save file that was made records no write: remove it, unset `PGOPTIONS`, and run the line again); `nothing to do` with no `written=` line (every planned vote was linked or ruled since the dry run, which a second run of the line shows and a first should not).

Then the second run, the writing line with another save file's name, which reads only and so runs with `PGOPTIONS` set again:

    venv/bin/python scripts/rematch_vote_passages.py --city birmingham --plan "$RUN/plan-<Y>.json" --apply --save "$RUN/saved-<Y>-again.json" --expect <N>

It prints the plan's lines and then `nothing to do`, exit 0, and makes no file: every planned vote has an active link now. The writing line typed again as it stands is refused on its save file (exit 2), which is the guard and not a fault. Then the dry run of step 3 again, to files of its own so that step 3's are kept:

    venv/bin/python scripts/rematch_vote_passages.py --city birmingham --cache "$CACHE" --year <Y> --hold-clips "$RUN/hold-clips.txt" --out "$RUN/plan-<Y>-after.json" --queue "$RUN/queue-after" --figures "$RUN/figures-<Y>-after.txt"

Its year line reads `new_link=0 (amount=0 case_number=0 text=0)` with `linked_before` and `confirmed` each up by `<N>` less any `skipped`, every other figure as before, and it ends `nothing written`, exit 0; its queue file holds the same count of lines as step 3's. Keep every save file: the undo is written from them.

## Step 5. The check after

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    psql "$DATABASE_URL" -At -c "SELECT match_method, association_type, count(*) FROM vote_agenda_items WHERE match_method LIKE 'passage_%' GROUP BY 1, 2 ORDER BY 1;"

Both read only. The check's `linked` is step 1's plus the sum of the nineteen `votes=` figures of step 4, each year's line up by its own, with `an active link to a heading=0`, `an active link and a no-item reason=0`, `an active link that carries a reason=0` and `check: ok`, exit 0. On the copy, with 2026 alone applied, the city's line moved from `linked=4749 (45.1%)` to `linked=4765 (45.3%)` and 2026's from `linked=512` to `linked=528` of 591; with every year applied the copy's figure would be 6,941 of 10,520 (66.0%). The `psql` line counts the rows this page wrote by method and kind: on the copy after 2026, `passage_case_number|explicit|10` and `passage_text|explicit|6`; after every year about 2,200 rows in all, `passage_amount|explicit` among them. Stop at `check: FAILED` (a link to a heading, or a link both active and carrying a reason: nothing here writes either, so read which fault is above 0), and at a `linked` that is not step 1's plus what was written.

## Step 6. The morning after: the matching by hand, and the check

After a night, run the worker's daily matching once by hand from this terminal, as the canary: it is what `vote_matching` runs (`match_all_unmatched`), and it must neither undo a link this page wrote nor file a queued vote of an old year under the rules the diagnosis found weak.

    unset PGOPTIONS
    venv/bin/python scripts/run_vote_matching.py
    export PGOPTIONS='-c default_transaction_read_only=on'
    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    psql "$DATABASE_URL" -At -c "SELECT count(*) FILTER (WHERE NOT is_active) AS hidden, count(*) FILTER (WHERE is_active AND deactivated_reason IS NOT NULL) AS with_reason FROM vote_agenda_items WHERE match_method LIKE 'passage_%';"
    psql "$DATABASE_URL" -At -c "SELECT count(*) FROM vote_agenda_items vai JOIN votes v ON v.id = vai.vote_id JOIN meetings m ON m.id = v.meeting_id JOIN municipalities mu ON mu.id = m.municipality_id WHERE mu.slug = 'birmingham' AND vai.is_active AND vai.match_method IN ('resolution_number', 'structured_fact', 'text_similarity') AND m.meeting_date < DATE '2024-01-01' AND vai.created_at > '<the time of step 4>';"

The matching prints `Matched across <m> meetings:` and three counts, and may link a vote of a meeting of 2024 or later that has no link and no ruling, which moves the check's `linked` by that many and no more; a Birmingham meeting before 2024 is asked no tier. Expect the check's faults `=0` and `check: ok`, the first `psql` line `0|0` (no row this page wrote is hidden or carries a reason: the daily path hides provisional consent links, and these are not provisional), and the second `0` (no link by the paused tiers in an old meeting since step 4). Stop and read at any other figure: a hidden row this page wrote names a writer that should not have touched it, and a link by a paused tier names a pause that is not in force.

## Step 7. Record

Write under Record what each step printed, with the date, and the sum of the `votes=` and `written=` figures. In `docs/DEBT.md`, rewrite row `D276` to what is left once production holds the links, and rows `D275` and `D291` to say the rematch has run and the pauses stay until the daily path is designed on the rulings plan's gold set (the plan's Decision Log); in `docs/specs/votes.md` replace the sentence of "The rematch" that says nothing has run on production; in `GOALS.md`, Known unknowns, write step 5's `linked` figure and its date beside the baseline.

## Step 8. The items whose documents say why no vote was taken: the list, the mark, the check

Step 6 of the outline, and the last thing done here, after steps 3 to 6 for every year: an item the rematch will still link is left out of the list, but a wrong order means a second run. What is written is `agenda_items.no_vote_reason`, one of eleven values (`withdrawn`, `deferred`, `referred`, `communication`, `presentation`, `hearing`, `tabled`, `held_over`, `preliminary`, `nomination`, `no_action`), on an item with no vote link of which the city's agenda or its minutes say in words why no vote was taken; the item's page then prints one sentence ("No vote was taken: the agenda marks this item withdrawn.") with a link to the document that says it. The rules are `docs/specs/votes.md`, "Why an item has no vote", and the reasons for them decision `0184`.

What gets no value, and why this is not a count of the items without votes. Most items with no linked vote were voted on. On the copy 6,964 items of 824 meetings have no link and would get none from the rematch; 1,189 of them get a value here. 2,877 are items the agenda does not mark consent that the minutes print inside the consent agenda's vote (the council took them up with it), 182 are marked consent items there, 1,076 stand in another roll call, and 255 are second rows of a linked number: a vote was taken and the link is missing, which is the business of plan `birmingham-vote-rulings` and of a later rule of the matcher, and never a value of this column. Of the rest the documents say nothing that names the item (258 hold no text; 405 are nowhere in the minutes, most under the clerk's blanket `ALL OTHER MATTERS WENT OVER`), or the minutes print it with no heading over it. None of these may be marked by hand either: "no vote found" is no value. The list counts each kind on its `no value=` line.

The agendas' texts come first, once. The section an item stands under is read from the agenda's text, `<clip>.txt`, and no one directory of the Legion holds every year's, so they are gathered under `$RUN` and the meetings since the last fetch are asked of the city, one request every two seconds:

    export AGENDAS="$RUN/agendas"
    mkdir -p "$AGENDAS"
    cp --update=none /home/thinkdarrell/docket-pub-runs/item-text/agendas/*.txt data/archived_agendas/text-backfill/*.txt "$AGENDAS"/
    venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since 2024-01-01 --until 2026-12-31 --cache "$AGENDAS"

The fetch ends `fetched=<n> seeded=0 cached=<n> skipped=<n>`; `skipped` are the meetings with no agenda on the city's site. A meeting whose agenda is not in the directory is still listed, by its marks and its minutes, and counted `without agenda text`. (Three cached agendas are another meeting's file, clips 256, 243 and 1422; on the copy no item of those meetings gets a value from it.)

Then, for each year `<Y>` from 2008 to 2026, with `PGOPTIONS` set as the whole terminal has it, the list:

    venv/bin/python scripts/mark_no_vote_items.py list --city birmingham --year <Y> --cache "$CACHE" --agendas "$AGENDAS" --hold-clips "$RUN/hold-clips.txt" --out "$RUN/no-vote-<Y>.json"

It prints one line an item, `item <id> clip <clip> <date> no. <printed number>: <value> (agenda|minutes): <the document's own words>`, and then

    city=birmingham year=<Y> meetings=<m> held=<h> without agenda text=<n> without minutes text=<n>
    items=<n> linked=<n> the rematch would link=<n> duplicate rows=<n> asked=<n>
    withdrawn=<n> deferred=<n> referred=<n> communication=<n> presentation=<n> hearing=<n> tabled=<n> held_over=<n> preliminary=<n> nomination=<n> no_action=<n>
    no value=<n> (no_text=<n> no_minutes=<n> consent_vote=<n> roll_call=<n> elsewhere=<n> nowhere=<n>) withheld=<n>
    would mark=<M> already marked=<n> marked otherwise=<n>
    list: $RUN/no-vote-<Y>.json
    nothing written

and exits 0. Read the item lines: each must be a sentence the quoted words bear out, and that is the whole check, since the list is short (12 lines for 2026 on the copy, 135 for 2013, the longest). `the rematch would link` is 0 after step 4 wrote the year; any other figure says step 4 is not done for it. `withheld` counts items a rule gave a value and a roll call in the minutes took back: an item listed as referred or tabled, and adopted the same day. The copy's `would mark` by year, before the rematch's apply of any year but 2026: 54 (2008), 58, 51, 82, 73, 135 (2013), 55, 94, 102, 123 (2017), 74, 106, 37 (2020), 44, 33, 8, 29, 19, 12 (2026), 1,189 in all: `deferred` 371, `withdrawn` 369, `referred` 258, `communication` 171, `held_over` 10, `hearing` 6, `tabled` 3, `preliminary` 1, and none of `presentation`, `nomination` or `no_action`.

The dry run of the write, `<M>` the list's `would mark`:

    venv/bin/python scripts/mark_no_vote_items.py apply --city birmingham --year <Y> --list "$RUN/no-vote-<Y>.json" --expect <M> --save "$RUN/no-vote-saved-<Y>.json"

It prints `would mark=<n> expected=<M> skipped=<n> (no such item=<n> has a value=<n> has an active link=<n> other words=<n>)` and `nothing written; --yes writes`, exit 0. Then the writing line, and the same line a second time with another save file's name, with `PGOPTIONS` unset for the two:

    unset PGOPTIONS
    echo "${PGOPTIONS:-not set}"
    venv/bin/python scripts/mark_no_vote_items.py apply --city birmingham --year <Y> --list "$RUN/no-vote-<Y>.json" --expect <M> --save "$RUN/no-vote-saved-<Y>.json" --yes
    venv/bin/python scripts/mark_no_vote_items.py apply --city birmingham --year <Y> --list "$RUN/no-vote-<Y>.json" --expect <M> --save "$RUN/no-vote-saved-<Y>-again.json" --yes
    export PGOPTIONS='-c default_transaction_read_only=on'

The write ends `marked=<n> saved=$RUN/no-vote-saved-<Y>.json`, `<n>` being `<M>` less any `skipped`; the second run prints `nothing to do`, exit 0, and makes no file. The apply reads the list's file and computes nothing again, so what is written is what was read. In one transaction it locks the listed rows, passes over one that has gained a link or a value or whose title or description has changed since the list (`skipped`), saves the rest to the save file, and runs one UPDATE that sets one column and repeats every condition. (The table's own trigger computes each written row's `search_vector` again from the same words and search cards, as it does at every update of an item, so the search is unchanged.) What makes the operator stop: `refused: --expect <M> where the list has would mark=<n>; nothing written` (exit 3: take the figure from the list again); `refused: <r> rows would change where <n> were to be marked; rolled back` (exit 3, nothing kept, no save file); a traceback ending `cannot execute SELECT FOR UPDATE in a read-only transaction` (`PGOPTIONS` was still set; nothing was written and no file made); a `skipped` above 0 with `other words`, which says the items were rewritten since the list: list the year again.

After the last year, the check, which reads only:

    venv/bin/python scripts/mark_no_vote_items.py check --city birmingham

It prints `city=birmingham items=<n> with a value=<n>` (the sum of the `marked=` figures), the count of each value, `a value on an item with an active vote link=0` and `check: ok`, exit 0. `check: FAILED` (exit 4) names each item that has a value and, since it was given, an active vote link: a ruling or the daily matching has linked a vote to it. Its page prints the vote and not the value, so no reader is misled; run the check again after each year of plan `birmingham-vote-rulings` is applied, read such an item, and where the link is right clear its value, with `PGOPTIONS` unset for the line:

    psql "$DATABASE_URL" -c "UPDATE agenda_items ai SET no_vote_reason = NULL WHERE ai.id = <item id> AND EXISTS (SELECT 1 FROM vote_agenda_items vai WHERE vai.agenda_item_id = ai.id AND vai.is_active);"

Nothing of the daily path writes this column (`D300`): a meeting ingested after these lists has no values until its year is listed again, which is the same lines, and an item already marked is `already marked` and is not written again. Record the nineteen `marked=` figures and the check's lines under Record, and in `docs/specs/votes.md` replace the sentence of "Why an item has no vote" that says nothing is written on production.

## Undo

Each year's apply saved the rows it was about to insert to `$RUN/saved-<Y>.json`: a JSON object `{"slug": "birmingham", "expect": <N>, "reader": "vote_passage/2", "rows": [{"vote_id", "agenda_item_id", "match_method"}, ...]}`, one entry per link row. The undo of a year hides those links, with the reason `rematch_undo`, in one statement run from that file, in the committed file `docs/runbooks/birmingham-vote-rematch-undo.sql`, with `PGOPTIONS` unset; it needs migration 056 (step 2), which adds `rematch_undo` to the CHECK on `vote_agenda_items.deactivated_reason`, and before that migration is applied it is refused whole (`ERROR:  new row for relation "vote_agenda_items" violates check constraint "vote_agenda_items_deactivated_reason_check"`) and changes no row:

    unset PGOPTIONS
    psql "$DATABASE_URL" -v save="$RUN/saved-<Y>.json" -f docs/runbooks/birmingham-vote-rematch-undo.sql
    export PGOPTIONS='-c default_transaction_read_only=on'

The file's first line reads the rows of the save file into a `psql` variable through `jq` (`\set rows` and a backquoted command, so no command-line length limit applies, and `:'rows'` then quotes them as one SQL literal); its statement is, in full,

    UPDATE vote_agenda_items vai SET is_active = FALSE, deactivated_reason = 'rematch_undo', updated_at = NOW() FROM json_populate_recordset(NULL::vote_agenda_items, :'rows'::json) AS s WHERE vai.vote_id = s.vote_id AND vai.agenda_item_id = s.agenda_item_id AND vai.is_active AND NOT vai.is_manual;

It prints `UPDATE <n>`, n the number of rows the file names that are active and not manual, which after the apply is every row it wrote (`<rows>`) and none that a refused meeting left unwritten; run a second time it prints `UPDATE 0`. A link the operator has locked as manual since is left as it is, no row is deleted, and no row of another vote than the file names is touched. After it the check of step 5 reads as before the apply (the hidden rows carry a reason and are not active, which is no fault), and the year's dry run (step 3) lists each of those votes `unlinked`, reason `hidden_pair`, and plans it again for nothing: a hidden link is left as its writer left it (decision `0162`), so the rematch does not write the pair a second time. To have the rematch plan those votes again, the hidden rows must go, which is a DELETE of the rows the file names whose `deactivated_reason` is `rematch_undo` (no table refers to a row of `vote_agenda_items`, so nothing points at them); that statement is not given here, because the undo is the UPDATE, and the DELETE is a decision taken when the rematch is wanted again. For one vote, run the statement with `AND vai.vote_id = <id>` added, from a copy of the file. The undo of every year is the same line once per save file.

Step 8 has an undo of its own, one year at a time from the save file its apply wrote, in the committed file `docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql`, with `PGOPTIONS` unset:

    unset PGOPTIONS
    psql "$DATABASE_URL" -v save="$RUN/no-vote-saved-<Y>.json" -f docs/runbooks/birmingham-vote-rematch-no-vote-undo.sql
    export PGOPTIONS='-c default_transaction_read_only=on'

Its statement is, in full,

    UPDATE agenda_items ai SET no_vote_reason = NULL FROM json_populate_recordset(NULL::agenda_items, :'rows'::json) AS s WHERE ai.id = s.id AND ai.no_vote_reason = s.no_vote_reason;

It prints `UPDATE <n>`, the rows the file names that still hold the value the file gives them, and `UPDATE 0` the second time. The apply writes only where the column was NULL, so NULL is what each row held before. After it the year's list reads as it did before the apply.

## What a session ran

On 2027-01-02 (UTC) the session that wrote these steps (M4 of plan `birmingham-vote-rematch`, Claude) ran the writing steps on two databases and production on neither.

On a throwaway database built from the migrations by `tools/test-db --suffix m4` (migrations 001 to 055; no 056 yet), by the test `tests/services/test_vote_rematch_runbook.py::test_the_runbooks_command_lines_run_as_written`, which reads this file, takes every line that begins `venv/bin/python scripts/` and holds the list to the eight above (the check three times, the dry run, the apply, the second run, the dry run after, the matching), writes the hold file with this page's own `printf` line, and runs each line in order with its flags and the test's city, cache, directory, year and figure in place of this page's, in a session that may not write for every line but the apply and the matching: the check before (`linked=2`); the dry run (`new_link=6`, a queue file of 14 lines); the apply first with `PGOPTIONS` still set (the save file written, 73 rows, the first locking read refused, nothing written) and then written (`written=73 votes=6 hidden=1 skipped=0 refused=0`); the second run (`nothing to do`, no file); the writing line typed again (exit 2 on its save file); the dry run after (`new_link=0`, `confirmed=7`, the same 14 queue lines); the check after (`linked=8`, no fault); the matching by hand and the check again (nothing moved); then the undo statement read from `docs/runbooks/birmingham-vote-rematch-undo.sql` and run on the save file: refused by the CHECK while the database stands at migration 055, then, with `rematch_undo` added to the constraint as migration 056 adds it (and the constraint of 055 put back at the end), 72 of the 73 rows hidden with the reason (one had been locked as manual meanwhile and was left, as was a link another writer had made on one of the votes, which is no saved pair), the check clean (`linked=4`), the dry run showing `new_link=0`, `contradicted=2` and `hidden_pair=5` (four votes with no active pair left, and the vote whose only pair was seeded hidden), and the undo a second time changing no row. `test_the_undo_is_one_statement_that_the_runbook_shows_in_full` holds the undo file to its `\set` line and one UPDATE, quoted on this page word for word. So a command line changed here is a test that fails. The seeded meeting is clip 980 (2016-06-21, a tuning meeting of the matcher's fixtures), its 21 votes stored as the passages backfill stores them, with a ruling, a link the matcher agrees with, a manual link it does not, two hidden pairs, a vote with no passage and a video vote.

On the copy of production (`docket_pilot_links`, the operator's export of 2027-01-01T21:02Z, 10,520 votes, their passages backfilled by plan `birmingham-vote-passages`' M3), for the year 2026 alone, with `$RUN` a scratch directory and `$CACHE` the development machine's cache of the city's minutes (`/home/user/docket-pub-runs/vote-links/cache/minutes`): the lines of steps 1, 3, 4 and 5 as written, `<Y>` 2026, `PGOPTIONS` set and unset as the steps say, from a script that exits unless the database's name is `docket_pilot_links`. The transcript is `docs/research/2027-01-01-vote-links-finish/rematch-rehearsal-2027-01-02.txt`. Step 1: `linked=4749 (45.1%)`, `2026: votes=591 linked=512 no item=1 source missing=0 waiting=78`, `check: ok`. Step 3: `year=2026 meetings=89 read=36 votes=312 linked_before=252 no_item_ruled=1 new_link=16 (consent_section=0 case_number=10 text=6) confirmed=180 unconfirmed=18 (manual=0) contradicted=12 (manual=0) consent_differs=40 (manual=0 items=740) suggestion=4 (amount=4) no_item_suggestion=0 unlinked=41 (no_candidate=32 two_or_more=2 no_consent_items=1 no_cached_text=6) video=279 held=0 would_link=85.9%`, the queue file 815 lines, `nothing written`; `<N>` 16. Step 4: `written=16 votes=16 hidden=0 skipped=0 refused=0 saved=...`, exit 0; the second run `nothing to do`, exit 0, no file; the writing line typed again, exit 2; the dry run after `new_link=0 (consent_section=0 case_number=0 text=0) confirmed=196` with `linked_before=268`, the queue file 815 lines, `nothing written`. Step 5: `linked=4765 (45.3%)`, `2026: votes=591 linked=528 no item=1 source missing=0 waiting=62`, the three faults `=0`, `check: ok`; the rows `passage_case_number|explicit|10`, `passage_text|explicit|6`. The copy keeps those 16 links (the undo was not run on it: it has no migration 056, and nothing else was to be written to it); step 6's matching was not run on the copy, since it writes, and the copy is read by other sessions. The hold file was written by the `printf` line, the same ten clips the dry runs of 2027-01-01 used.

The session that wrote step 8 (M6 of the same plan, Claude, 2027-01-02 UTC) ran it on two databases and production on neither, and took out the stand-in for migration 056 the paragraph above describes: the undo now runs in the test on the database as the migrations build it.

On a throwaway database, by `test_step_8s_command_lines_run_as_written` in the same test file, which reads this page's lines after the eight above and holds them to six (the fetch, the list, the dry run, the write, the second run, the check), and runs each in order on a made-up meeting with an item for each rule (`tests/support/no_vote_meeting.py`), in a session that may not write for every line but the two typed with `PGOPTIONS` unset; then the undo's statement from its committed file, which left the one value changed since and had nothing to change the second time.

On the copy, for 2026 alone, in a year the rematch had been applied to (`docs/research/2027-01-01-vote-links-finish/no-vote-rehearsal-2027-01-02.txt`, which also holds the list's counts for every year): the migration (`Applied migration 56`; no row of `agenda_items`, `vote_agenda_items` or `votes` changed); the list `would mark=12` (`withdrawn` 9, `deferred` 1, `referred` 1, `communication` 1; 38 items asked about, 16 of them in the consent agenda's vote); the dry run; the writing line with a count of 13 (`refused`, exit 3); the write `marked=12`; the second run `nothing to do`; the check `with a value=12`, no fault, `check: ok`; the list again `would mark=0 already marked=12`; seven of the items' pages, each with its sentence and its document's link; the undo `UPDATE 12`, then `UPDATE 0`; the check `with a value=0`; and the list again, the same file byte for byte as before the write. The migration stays on the copy, with the column empty. The trigger named in step 8 took the cards' words out of six of the twelve rows' `search_vector` there, because the copy holds no search cards, and the session put the six back from the export; on production the cards are there.

Lines no test runs: the `export`, `mkdir`, `env -u`, `unset`, `echo` and `printf` lines (the `printf` line is run by the test through the shell, and the hold file it writes is read back); the `psql` lines of steps 5 and 6 and the undo's `psql -f` line (the tests run the undo's statement; the step 5 `psql` line was run by this session on the copy); the `git`, `scripts/deploy.sh` and `railway` lines; and of step 8 the `cp` line, and the `psql` line that clears the value of an item linked since (the undo's `psql -f` line was run on the copy). Not run by any session: anything that writes to production, and anything at all against production.

## Record

No step has run on production.

Step 1. Not yet run.

Step 2. Not yet run.

Step 3. Not yet run.

Step 4. Not yet run.

Step 5. Not yet run.

Step 6. Not yet run.

Step 7. Not yet run.

Step 8. Not yet run.
