# Birmingham: write the approved rulings of the votes the rules leave, one file at a time

The operator's steps that write on production what readers found for the Birmingham votes no rule could place. Each vote was read twice, blind, by two readers of different models, and by a third where the two differed. Their answers stand in eighteen files under `docs/runbooks/birmingham-vote-rulings/`: two for each year from 2018 to 2026, `<year>.md` and `<year>-held.md`. A line says that a vote took an item, that it took none, or that one item was or was not among the matters a consent vote adopted. An approved line becomes a link made by hand, a mark that the vote has no item, or a wrong link hidden. No row is deleted. What the command does is in `docs/specs/votes.md`; the plan is `plans/active/birmingham-vote-rulings.md`.

No step has run on production. Every figure here comes from a rehearsal on a copy of the operator's export of 2027-01-01 ("What a session ran"). Nothing counts as done until it has been run and written under "Record".

## Where these steps stand among the others

In this order, each finished before the next begins:

1. `docs/runbooks/birmingham-vote-numbers.md`, steps 1 to 8. The matching reads the numbers it corrects, and it hides 25 wrong links. It changes no line here: with its writes made on the copy, all 3,059 rulings stood as before.
2. The merge, then the deploy of the web service, then of the worker (step 2 of `docs/runbooks/birmingham-vote-passages.md`). The web service's start applies migrations 054, 055 and 056. Without 055 the writing line here is refused.
3. `docs/runbooks/birmingham-vote-passages.md`, steps 3 to 7. Step 3 fills the cache of minutes by which this page finds each vote. Steps 4 and 5 do not matter to the rulings, and the rematch needs them.
4. This page, for 2018 to 2026.
5. `docs/runbooks/birmingham-vote-rematch.md`, steps 1 and 3 to 7, for the same years. Its dry run is made after the rulings of its year are written.
6. Step 8 of that page, the items whose documents say why no vote was taken, last of all, because it leaves out every item that has a vote by then.

**The rulings of a year are written before its rematch.** The rematch writes links on votes these files rule as well. A file that comes second finds such a vote already linked, prints `left alone: has an active link`, and writes nothing, and that line reads the same whether the link is the ruled one or a wrong one. Rehearsed both ways:

| | rulings first | rematch first |
|---|---|---|
| `2024.md`, three methods on | 247 written, then 31 links by the rematch | the same: the two share no vote |
| `2024-held.md`, three methods on | 84 written, then 11 links by the rematch | 31 links by the rematch, then 64 written: 20 approved lines are not |
| `2024.md`, the method `amount` on as well | 247 written, then 35 links | 40 links, then 242 written: 5 approved lines are not |

Over the nine years the three methods would link 534 votes, and the files rule 196 of them, all in the held files. With `amount` on, which another branch of 2027-01-02 does, they meet in the development files too, on 91 votes, and on three of those the rematch picks another item than the readers (`1184/9`, `1184/10`, `1826/4`): written second, those rulings would have left the wrong link standing and said nothing. The other way round costs nothing. The rematch passes over every vote that has a link or a mark by then, even from a plan file made before the rulings (the plan's 31 votes for 2024: 11 written, 20 `skipped`).

Two things stay out of this sequence until it is over. The 61 meetings the re-read holds back (`D257`) are not written before this page, because that write changes the stored text of their votes and 14 lines here would no longer find theirs; written after, it changed no row of a ruling. And the ten twin clips (`D263`) have no line written, whichever of each pair is removed.

The years 2008 to 2017 have no files yet. Whether their rematch waits for them is the operator's to say: see "What the operator decides".

## How a file is approved

1. Read the file. Each line quotes the minutes, and for an item the agenda. Strike a line you do not accept, or change its answer. A line whose note says `unsure` or `readers differed` deserves the look most.
2. Look at the foot, "Links a ruling contradicts that no line names". These are votes that have a link today which the ruling contradicts, and which the file leaves alone. If you do nothing, the link stays. What each kind asks:
   - **Made by hand** (2 in the development files, 3 in the held ones). You chose that link, so nothing here changes it. The two in `2020.md` are votes `1389/17` and `1389/18`, whose links you kept on 2026-12-28 (`docs/runbooks/birmingham-heading-links-kept.md`): leave them.
   - **A reader was unsure** (16 and 13). Read the two quotations. If you are sure, make the line name the links it replaces, as below.
   - **The consent agenda's own vote** (0 and 136). It carries many items where the line names one, so the other links are not shown wrong. Leave it.
   - **Another of the vote's links agrees** (0 and 6). A motion may take up two items together. Leave it unless you know better.
   - **Not placed** (0 and 58). The item is not on the site, or the meeting is one of the twins. Nothing can be written.
3. To make a line replace a link, write `replaces link <item id>; ` in front of its note, with every active link of the vote named, several with commas between. This prints a vote's links, `<vote id>` being the line's `id`:

   `psql "$DATABASE_URL" -c "SELECT vai.agenda_item_id, vai.match_method, vai.is_manual, left(ai.title, 90) AS item FROM vote_agenda_items vai JOIN agenda_items ai ON ai.id = vai.agenda_item_id WHERE vai.vote_id = <vote id> AND vai.is_active ORDER BY 1;"`

4. Give your word, file by file. A session commits your changes, and the merge to `main` is what makes the lines rulings. The merge writes nothing on production: the steps below do, from the files as `main` holds them.

The held files are yours to read. No session that designs a rule may see a line of one, because they measure the rules. Do not paste a held file's lines, or what a command prints about one vote of it, into a session. The figures line of step 2 may be pasted.

## Where every command is run

One machine, the Legion. One window, a WSL terminal. One folder, the main checkout `/home/thinkdarrell/docket-pub`, on a clean `main` that holds the merge (`git status` prints nothing to commit). Never on the worker. Set once in that terminal:

    export DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-)
    export RUN=/home/thinkdarrell/docket-pub-runs/vote-rulings
    mkdir -p "$RUN/cache"
    ln -sfn "$(pwd)/data/minutes_cache/vote-numbers" "$RUN/cache/minutes"
    export PGOPTIONS='-c default_transaction_read_only=on'

`$RUN` is outside the repository and holds the printed lines and the save files. Keep it: a save file is the only undo. The `ln` line shows the command the cache of minutes that the passages runbook filled.

`PGOPTIONS` as set above makes every session of the terminal one that may not write. It is unset for the writing line of step 3 and for the undo, and set again right after each.

## Step 1. Once, before the first file

The migrations. The line changes nothing; `PGOPTIONS` is unset for it because the runner first makes sure its own table exists.

    env -u PGOPTIONS venv/bin/python -m docket.migrations.runner --status | grep -E ' 5[456]:'

Three lines, each beginning `[applied]`. Stop if one reads `[pending]`: the web service has not been deployed from the merge.

The cache, how many meetings' minutes it holds:

    ls "$RUN/cache/minutes/" | grep -cE '^minutes-[0-9]+\.txt$'

About 830. Stop at 0, or at 157, which is the cache before the passages runbook filled it.

The starting figures:

    venv/bin/python scripts/vote_rulings.py check --city birmingham --by-year > "$RUN/check-before.txt"; echo "exit=$?"

    grep -E '^(linked|no item|waiting|check)' "$RUN/check-before.txt"

`exit=0`, and last `check: ok`. On the copy: `linked=4749 (45.1%)`, `no item=23`, `waiting=5443`, `linked by ruling=0`.

## Step 2. One file: name it, and the dry run

Steps 2 to 6 are one file. Do all five for a file before the next. Take a year's `<year>` first and its `<year>-held` second, in any order of years; 2026 to 2024 soonest, because the worker's daily matching still links votes of those years and a line whose vote it links is then left alone.

    export F=2026

The dry run reads and writes nothing:

    venv/bin/python scripts/vote_rulings.py apply --city birmingham --rulings "docs/runbooks/birmingham-vote-rulings/$F.md" --cache "$RUN/cache" > "$RUN/$F-dry.txt"; echo "exit=$?"

    tail -2 "$RUN/$F-dry.txt"

    grep -oE ': (refused|not found|left alone)' "$RUN/$F-dry.txt" | sort | uniq -c

The first prints `exit=0`, the second the figures and `nothing written; --yes writes`, the third how many lines will write nothing. What each figure means:

- `would link`: links the apply will make, a vote to the item the line names.
- `would mark`: votes it will mark as having no item.
- `would replace`: wrong links it will hide because a line names them. They go with that line's one link or mark.
- `would hide`: links from a consent vote to an item its `no` line says it did not adopt.
- `confirmed`: consent lines the site already agrees with.
- `<N>`, for step 3, is `would link` + `would mark` + `would hide`. The replaced links are not in it.

Compare with the file's row. These are the copy's figures, with the links production has and none of the rematch's:

| `$F` | would link | would mark | would replace | would hide | `<N>` | left alone | refused | not found |
|---|---|---|---|---|---|---|---|---|
| 2026 | 22 | 32 | 12 | 438 | 492 | 5 | 0 | 0 |
| 2026-held | 18 | 11 | 225 | 0 | 29 | 100 | 0 | 0 |
| 2025 | 33 | 25 | 22 | 46 | 104 | 5 | 0 | 0 |
| 2025-held | 29 | 38 | 192 | 0 | 67 | 128 | 0 | 0 |
| 2024 | 63 | 44 | 17 | 140 | 247 | 7 | 0 | 0 |
| 2024-held | 38 | 46 | 158 | 0 | 84 | 126 | 0 | 0 |
| 2023 | 3 | 6 | 2 | 125 | 134 | 0 | 0 | 0 |
| 2023-held | 15 | 19 | 2 | 0 | 34 | 18 | 0 | 18 |
| 2022 | 44 | 46 | 56 | 0 | 90 | 2 | 0 | 0 |
| 2022-held | 77 | 34 | 168 | 0 | 111 | 119 | 0 | 9 |
| 2021 | 29 | 22 | 22 | 0 | 51 | 9 | 0 | 0 |
| 2021-held | 85 | 16 | 76 | 0 | 101 | 89 | 0 | 8 |
| 2020 | 65 | 73 | 89 | 0 | 138 | 8 | 0 | 0 |
| 2020-held | 58 | 27 | 63 | 0 | 85 | 41 | 15 | 8 |
| 2019 | 53 | 85 | 22 | 0 | 138 | 3 | 0 | 0 |
| 2019-held | 46 | 39 | 14 | 0 | 85 | 68 | 0 | 0 |
| 2018 | 22 | 69 | 127 | 0 | 91 | 0 | 0 | 0 |
| 2018-held | 77 | 107 | 124 | 0 | 184 | 6 | 0 | 0 |
| all | 777 | 739 | 1,391 | 749 | 2,265 | 734 | 15 | 43 |

A line you struck or changed moves its file's figures by that much. Most lines `left alone` are votes whose link the readers confirmed. Go on when the row agrees, or differs by what you changed. When `left alone`, `refused` or `not found` is higher than the row, look at the lines with `grep -E ': (refused|not found|left alone)' "$RUN/$F-dry.txt"` and at "What a refusal means"; a few more is no stop, and the rest of the file may be written. Stop when the figures are far off or read `nothing to do`.

## Step 3. The apply

`<N>` is the sum from this file's dry run of today, typed by hand.

    unset PGOPTIONS

    echo "${PGOPTIONS:-not set}"

    venv/bin/python scripts/vote_rulings.py apply --city birmingham --rulings "docs/runbooks/birmingham-vote-rulings/$F.md" --cache "$RUN/cache" --expect <N> --save "$RUN/$F-saved.json" --yes > "$RUN/$F-write.txt"; echo "exit=$?"

    export PGOPTIONS='-c default_transaction_read_only=on'

    tail -1 "$RUN/$F-write.txt"

The `echo` prints `not set`, the writing line `exit=0`, and the last `linked=<n> marked=<n> replaced=<n> hidden=<n> saved=<file>`, the four figures of the dry run. It took about two seconds a file in the rehearsal. The whole file is one transaction: either every line that could be written is, or none. Before the first write it saves every row it will change to `$RUN/$F-saved.json`, and it never writes over a save file.

Any other `exit=` means nothing was written. The reason is on the screen, and below.

## Step 4. The second run

The same line with another save file's name. It finds every ruling standing and writes nothing, so `PGOPTIONS` stays set:

    venv/bin/python scripts/vote_rulings.py apply --city birmingham --rulings "docs/runbooks/birmingham-vote-rulings/$F.md" --cache "$RUN/cache" --expect <N> --save "$RUN/$F-saved-again.json" --yes > "$RUN/$F-again.txt"; echo "exit=$?"

    tail -1 "$RUN/$F-again.txt"

`exit=0` and `nothing to do`. Anything else is a stop: something has changed a vote of this file since step 3.

## Step 5. The check after

    venv/bin/python scripts/vote_rulings.py check --city birmingham --by-year > "$RUN/$F-check.txt"; echo "exit=$?"

    grep -E "^(linked|no item|waiting|check|${F%-held}:)" "$RUN/$F-check.txt"

`exit=0` and `check: ok`. `no item` is up by `marked`. `linked by ruling` counts the links of every file written so far, and `hidden by ruling` the sum of every `replaced` and `hidden`. `linked` rises by less than the links made, because many replaced a wrong one and a mark takes a vote off the count. Stop at `check: FAILED`.

After both files of a year, the copy's line for it read:

| year | before | after both files |
|---|---|---|
| 2026 | `linked=512 no item=1 waiting=78` | `linked=517 no item=44 waiting=30` |
| 2025 | `linked=308 no item=2 waiting=100` | `linked=331 no item=65 waiting=14` |
| 2024 | `linked=284 no item=1 waiting=134` | `linked=317 no item=91 waiting=11` |
| 2023 | `linked=42 no item=0 waiting=42` | `linked=55 no item=25 waiting=6` |
| 2022 | `linked=225 no item=0 waiting=200` | `linked=317 no item=80 waiting=34` |
| 2021 | `linked=231 no item=2 waiting=144` | `linked=287 no item=40 waiting=51` |
| 2020 | `linked=186 no item=2 waiting=273` | `linked=264 no item=102 waiting=97` |
| 2019 | `linked=207 no item=1 waiting=248` | `linked=270 no item=125 waiting=61` |
| 2018 | `linked=252 no item=0 waiting=292` | `linked=286 no item=176 waiting=82` |
| city | `linked=4749 no item=23 waiting=5443` | `linked=5146 no item=762 waiting=4318` |

## Step 6. Look at the site

Five items that gained a vote, and five that lost a wrong one:

    jq -r '[.linked[].item_id] | unique | .[:5][] | "https://docket.pub/al/birmingham/items/\(.)/"' "$RUN/$F-saved.json"

    jq -r '[.hidden[].agenda_item_id] | unique | .[:5][] | "https://docket.pub/al/birmingham/items/\(.)/"' "$RUN/$F-saved.json"

On a page of the first list the vote reads `manually linked`, and `Read minutes` opens the document the vote is in. On a page of the second list the wrong vote is gone; the item may still show a right one, or none.

For `2024` two pages show the whole of it. `https://docket.pub/al/birmingham/items/4487/` (item 34 of 2024-12-23) showed the votes of items 35, 36 and 37 besides its own, and shows its own alone. `https://docket.pub/al/birmingham/items/6798/` (an ordinance of 2024-02-13) showed `said resolution adopted`, the vote on a tribute, and now shows its own motion for unanimous consent over the sentence `This was not the vote that adopted the item.` Its adoption comes with the rematch (`D299`).

Then the next file, from step 2. After the eighteenth, go to the rematch's step 1.

## What a refusal means

A line that is refused, not found or left alone is not written, and the file's other lines are. Nothing in the first table needs an answer that day: write the key down under Record, and a session writes the line again for a later pull request.

| printed beside a line | what it means | what to do |
|---|---|---|
| `left alone: has an active link` | The vote has a link, and the line names none to replace. Up to the table's figure these were known. More means a link was made since 2027-01-01: by the daily matching, or by a rematch run too early. | If the rematch wrote it, undo that year of the rematch and run the dry run again. Else write the key down. |
| `left alone: marked <reason>` | You have already marked the vote as having no item. | Nothing. |
| `left alone: manual link` | A consent line says `no` to a link made by hand. | Nothing, or change the link by hand. |
| `link <id> is no longer active` | The wrong link the line names has been hidden by something else since. | Write the key down. |
| `link <id> is manual` | The link has been locked by hand since. | Nothing: your word stands over the file's. |
| `link <id> is not this vote's` | The line names a link the vote does not have here. | Write the key down. |
| `the vote has an active link the line does not name (<ids>)` | The vote gained a link since the file was written. | Write the key down. |
| `refused: twin clip` | One of the ten meetings whose minutes may be another day's (`D263`): 15 lines of `2020-held`. | Nothing, until the pair is settled. |
| `not found: no item <N> among the items of clip <C>` | The agenda has the item and the site does not (43 lines of four held files). | Nothing, until the item is added (`D278`, `D293`). |
| `not found: the vote at index <i> of clip <C> has md5 <x>, the key names <y>` | The vote's stored text has changed since it was read. The re-read does that (`D257`); nothing else on these pages does. | Do not edit the key yourself. The ruling still holds, and a session renews the key. |
| `not found: no stored vote is the minutes' vote <i> of clip <C>` | The cache holds another text of that meeting's minutes, or the vote was removed. | Write the key down. |
| `not found: the minutes of clip <C> have <n> tallies, no index <i>` | The cache holds another text of that meeting's minutes. | Write the key down. |
| `not found: no cached minutes for clip <C>` | That meeting's minutes are not in the cache. When every line reads so, the `ln` line points at the wrong place, and the run ends `nothing to do`. | Mend the cache (step 3 of the passages runbook) and run the dry run again. |
| `not found: id <id> and the key name two rows` | The file and this database disagree on which vote it is. | Stop, and ask. |

| printed instead of the last line | `exit=` | what to do |
|---|---|---|
| `refused: the count is not the one expected; nothing written` | 3 | `<N>` is not today's sum. Run step 2 again and read it. |
| `does not admit` and `nothing written` | 3 | Migration 055 is not applied: step 1. |
| `were resolved; rolled back` | 3 | A row changed in the seconds the apply took. Nothing was kept, the save file included. Run step 2 again. |
| `cannot execute SELECT FOR UPDATE in a read-only transaction` | 1 | `PGOPTIONS` was still set. Nothing was written and no save file made. Unset it and type the line again. |
| `exists and is not written over; name a save file that does not exist` | 2 | That file was written before, and its save file is the undo. Do not remove it. Run step 4 and see. |
| `is not a ruling in any of the three line forms` | 2 | An edit broke a line; the message prints it. Mend it in the repository, not on the day. |

## Undo

One file at a time, from its save file, in any order. The files of a year do not touch each other's votes. `$F` names the file:

    unset PGOPTIONS

    psql "$DATABASE_URL" -v save="$RUN/$F-saved.json" -f docs/runbooks/birmingham-vote-rulings-undo.sql; echo "exit=$?"

    export PGOPTIONS='-c default_transaction_read_only=on'

It prints `BEGIN`, three `UPDATE <n>` lines, `COMMIT` and `exit=0`: the links the file wrote, now hidden with the reason `ruling_undo`; the marks it set, now cleared; and the links it had hidden, now active again with what each of them held. The three are the `linked`, the `marked`, and `replaced` and `hidden` together, of step 3. A second run prints `UPDATE 0` three times. At `exit=3` nothing was kept: `in a read-only transaction` says `PGOPTIONS` was still set, `invalid input syntax for type json` that the save file is not there.

After it every vote and every link that stood before reads as it did, but for `updated_at`. The links the file made stay as hidden rows, which no page shows. Step 2 then prints the file's figures again and it may be written again. The rematch does not link a vote to an item an undone ruling had linked it to (it lists the vote `unlinked`, reason `hidden_pair`), since a hidden link is never rewritten by a program (decision `0162`); to have it choose freely, those rows must be deleted, which is a decision of its own and not given here.

To take back one line and keep the rest, ask a session: the save file holds the key of each link it wrote.

## What the operator decides

- **Which files, and which lines.** See "How a file is approved".
- **The rematch of 2008 to 2017.** These years have no rulings files. Waiting keeps the rule of this page simple: a year's rulings, then its rematch. Not waiting puts 1,130 more links on the site now (the rematch's figure for those years, three methods on); each year's files must then be written from a fresh export taken after that rematch, so that a ruling can name a link of the rematch it replaces. That way has not been rehearsed.

## What a session ran

On 2027-01-02 (UTC) the session that wrote these steps (M-final of plan `birmingham-vote-rulings`, brought forward; Claude) ran them on three databases, and production on none. The transcript, with no line of a held file in it, is `docs/research/2027-01-01-vote-links-finish/rulings-rehearsal-2027-01-02.txt`.

- On a throwaway database, by `tests/services/test_vote_rulings_runbook.py`, which reads this page and runs every line of steps 1 to 6 and of the undo as typed, on a made-up meeting, in a session that may not write for every line but the two with `PGOPTIONS` unset. A command line changed here is a test that fails.
- On a private clone of the copy of the export, all eighteen files, their second runs, the rematch after them and the undo of everything; 2024 in both orders; the figures with each other runbook's writes made first; the daily matching, which moved 2 lines; and the second table of refusals but `were resolved; rolled back`. That one, and the lines refused for a link that has changed since, are held by `tests/services/test_vote_rulings.py`.
- On the copy itself, 2024 with both files, as steps 1 to 6 have it, and the undo: every column of the 10,520 votes as before, and of the 44,465 links every column but the `updated_at` of 315. What stayed was the 101 links the files had made, hidden, and the links' id sequence 101 further on; the session then deleted those 101 rows and put the times back, because other sessions read the copy.

Not run by any session: anything on production; the `railway`, `git` and deploy lines; the rehearsal on a database as production stands today, which has taken in the meetings since 2027-01-01.

## Record

No step has run on production. For each file write the date, the dry run's figures line, the count of each kind of line not written and its keys (for a held file the counts alone), the last line of step 3, and what you saw in step 6. After the eighteenth, the `linked`, `no item` and `waiting` lines of the check.

Step 1. Not yet run.

| `$F` | date | dry run | written | second run | seen on the site |
|---|---|---|---|---|---|
| 2026 | | | | | |
| 2026-held | | | | | |
| 2025 | | | | | |
| 2025-held | | | | | |
| 2024 | | | | | |
| 2024-held | | | | | |
| 2023 | | | | | |
| 2023-held | | | | | |
| 2022 | | | | | |
| 2022-held | | | | | |
| 2021 | | | | | |
| 2021-held | | | | | |
| 2020 | | | | | |
| 2020-held | | | | | |
| 2019 | | | | | |
| 2019-held | | | | | |
| 2018 | | | | | |
| 2018-held | | | | | |

Then `docs/specs/votes.md`, the sentence that says no ruling is written on production, and the row `D299` of `docs/DEBT.md`, which closes when 2024 has had both its rulings and its rematch.
