# Birmingham vote linking, the pilot, part one: the agenda items and the votes of 2022, 2016 and 2010 read in full on a local copy, with figures

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

docket.pub files each Birmingham City Council vote under the agenda item it was on. A reading of production on 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/README.md`) found 3,983 of 10,520 votes with no item and about half of a sample of the existing links wrong, and the operator agreed an outline of six steps to mend it (`plan-outline.md` in that directory, revision 5). Step 1, which stops the matcher filing votes under agenda headings, is built (`plans/active/birmingham-vote-links-stop-the-damage.md`). The next three steps are the expensive ones: give every agenda item of 2008 to 2023 its full text from the city's agenda PDF (step 2), read each vote's own passage from the city's minutes, with its motion, what the presiding officer declared, and the part the vote played (step 3), and match passage against item again (step 4). The outline puts a pilot before them: take three years, 2022, 2016 and 2010, through steps 2, 3 and 4 end to end before building any of them for sixteen years, so that each design meets real documents first and the accuracy bar the operator set is measured once on a small scale.

The bar, set by the operator on 2026-12-27: on a held-out, hand-checked sample of 300 links at least 97% right overall and at least 95% for each automated method, and of 100 votes left unlinked or marked as having no item at most 5 that should have had a link. The operator accepted more hand rulings in step 5 as the price.

The pilot is two plans, because it is more than one plan's worth and because the design of the rematch depends on what the first half finds in the documents. This plan is part one. It writes nothing to production. It copies the three years' rows from production, read-only, into a database on the operator's own machine, and does everything else there and in files. After it, four things exist that do not exist now. A command that makes that local copy and refuses to write anywhere else. The three years' agenda items on the copy holding the agenda PDF's text, with the figures that say whether the city's agenda PDFs for those years still serve and parse. A reader that gives, for each vote the minutes print, the vote's own passage, the number of its document, its motion, the presiding officer's declaration, the declared result and the vote's role, with the figures that say how often each is read and a sample of its readings that the operator has ruled on. And a research record, `docs/research/2026-12-28-vote-linking-pilot/`, that answers the first two of the pilot's four questions with those figures and hands part two what it needs.

Part two, a successor plan named `birmingham-vote-linking-pilot-rematch` and not authored here, matches passage against item on the same copy, has the operator rule on a tuning sample and then on a held-out sample, measures the bar, and counts the votes left for rulings. This plan fixes now the things part two cannot fix later: which meetings are held out, that no session reads them row by row, how a sample file is kept and who rules on it.

How to see it working. In the repository, the tests named under Validation and Acceptance fail before each milestone's change and pass after, and `./tools/verify` passes at the end of every milestone. On the operator's machine, `scripts/pilot_snapshot.py meetings --run /home/thinkdarrell/docket-pub-runs/vote-pilot` lists the three years' meetings with their class; `scripts/hide_heading_links.py check --city birmingham --by-year`, run against the copy, prints `check: ok`; `scripts/vote_pilot.py passages` prints, year by year, how many stored votes were found in their minutes and how many have a declaration, a role and a number; and the research record's README states each figure with the command that printed it.

## Progress

Seven milestones, each one session. A completed entry is written as `- [x] (YYYY-MM-DD HH:MMZ) <text>` with the time the work was observed, never an estimate, and an entry's text is never reworded once written (decision `0037`; the judge in `docs/capabilities/judge-milestone.md` identifies entries by their text). As authored on 2026-12-28 (UTC), nothing has been executed.

- [x] (2026-12-28 11:04Z) M1: `scripts/pilot_snapshot.py`, over `src/docket/services/pilot_snapshot.py`, creates a local database named `docket_pilot_votes`, exports a city's rows for named years from any database in one read-only transaction to files with a manifest, loads those files into the local database and into no database of another name, prints the copy's address only when it is the copy, and lists each meeting with its class (`held_out`, `reserve`, `tuning`); proved on seeded throwaway databases.
- [x] (2026-12-28 11:37Z) M2: on the copy, step 1's links to headings are hidden and the check passes; the agenda items of each of the three years are matched to the city's cached agenda PDFs by the existing dry run and, for each year the dry run does not stop, the text is written to the copy; each year's figures and a reading of the rows that did not match are recorded in `docs/research/2026-12-28-vote-linking-pilot/`.
- [x] (2026-12-28 12:03Z) M3: `item_sections` in `src/docket/analysis/agenda_parser.py` gives each agenda item the section heading it stands under, and `scripts/vote_pilot.py items` writes the copy's items that are not headings, each with its full text and its section, to one file for the tuning meetings and one for the held meetings, and prints each year's share with full text and with a section.
- [x] (2026-12-28 12:33Z) M4: `read_passages` in `src/docket/analysis/vote_passage.py` gives, for each vote a minutes text prints, its own passage, the number of its document, its caption, its motion, the declaration, the declared result, its role and the vote that opened its document; `scripts/vote_pilot.py read` prints the totals over cached texts; proved on three whole minutes texts saved as fixtures, with the expected readings this plan states.
- [ ] M5: `scripts/vote_pilot.py passages` pairs every stored minutes vote of the copy with the vote its minutes print and writes each one's reading to a file, prints for each year how many were paired and how many have each field, and lists where the declared result differs from the stored one; `scripts/vote_pilot.py sample-passages` draws the reading sample; proved on seeded rows and run on the copy.
- [ ] M6: the reading: the sample of passages drawn from the tuning meetings is read row by row against the minutes' words, and `docs/research/2026-12-28-vote-linking-pilot/passage-sample.tsv` holds a proposed verdict and the quoted words for every row, with the sheet the operator reads beside it.
- [ ] M7: the close: the research record's README answers, with figures, whether the agenda PDFs of the three years serve and parse and whether the passage reader gives the motion, the declared result and the role, as the operator's rulings on the sample count them; the specs say what code now exists; the durable decisions are in `docs/decisions/`; `docs/DEBT.md` carries what part two and steps 2 and 3 inherit.

## Surprises & Discoveries

As authored on 2026-12-28 (UTC), nothing has been executed. The observations below are the author's, made while writing the plan, each from a command the author ran; none is a milestone's.

- Observation (author, 2026-12-28): the city's Granicus host answered this machine. Seven requests were made from the Legion's WSL terminal between 09:50 and 09:53 UTC, at least three seconds apart: `https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=<clip>` for clips 1572 (twice), 440, 482, 952, 985 and 1602. Each answered 200 with `application/pdf`, 48,859 to 322,660 bytes. The author had been told the host is not reachable from this machine, and `docs/DEBT.md` row `D117` says "Granicus refuses the development machine"; on this day it did not.
  Evidence: `curl -sS -L -o agenda-<clip>.pdf -w '%{http_code} %{content_type} %{size_download}'`, which printed `200 application/pdf 134987` for clip 1572.

- Observation (author, 2026-12-28): five of the five council agendas fetched hold native text and the repository's parser reads them. `extract_text_from_pdf` and `parse_agenda` gave 30 items for clip 482 (2010-09-21), 55 for 952 (2016-04-12), 69 for 985 (2016-09-13), 35 for 1572 (2022) and 33 for 1602 (2022), no number printed twice, bodies averaging 503 to 1,465 characters. Clip 440 (2010-01-19) is a meeting of type `other`, an election night, and its PDF holds 150 characters and no item; the existing commands read council meetings only.
  Evidence: the author's uncommitted script over the six files; the counts are restated under Context, "What the author measured".

- Observation (author, 2026-12-28): in the minutes of the three years a sentence of the presiding officer follows every tally. Over the 33 minutes texts of 2010, 2016 and 2022 already cached in the main checkout (`/home/thinkdarrell/docket-pub/data/minutes_cache/vote-numbers/`), `parse_minutes` read 496 votes, and after each of the 496 the words `Presiding Officer declared` begin between 50 and 99 characters after the end of the vote's tally. The words say what was voted on: `the resolution adopted` (236), `the ordinance adopted` (79), `the motion to give unanimous consent for adoption of said resolution adopted` (67), `said resolutions and ordinances adopted` (32, the consent agenda), `the motion to amend the resolution adopted` (10), `the ordinance NOT adopted` (4), and a tail of single forms.
  Evidence: the author's uncommitted script; the table is restated under Context.

- Observation (author, 2026-12-28): this worktree has no `venv/`. `ls venv/bin/python` printed `No such file or directory`. The author ran the repository's code with the main checkout's interpreter and this worktree's `src` on the path.
  Evidence: the `ls` line; `python -c "import docket; print(docket.__file__)"` with `PYTHONPATH=<worktree>/src` printed the worktree's path.

- Observation (the directing session, before M1): counts P1 to P5 were run on production on 2026-12-28, read-only (`PGOPTIONS='-c default_transaction_read_only=on'`), and saved as `docs/research/2026-12-28-vote-linking-pilot/counts-p1-p5.txt` with the statements beside it; each assumption the plan states holds, with three things it did not state.
  Evidence: P1: council meetings 52 (2010), 53 (2016), 53 (2022), all archived, with agenda links 52, 53, 51 and minutes links 50, 52, 49; council meetings with no stored item 1, 3, 3; no full minutes stored. Not stated: 2022 also holds 107 committee meetings and 2016 two, none archived, none with a link or an item, and 2010 one archived meeting of type `other` with an agenda link and no item. P2: 405, 706 and 440 votes, all `minutes_text` and first-writer, linked 177, 454 and 285 (the figures of step 1's `check --by-year`), 2.8 million characters of stored text. Not stated: the 405 votes of 2010 lie in 33 meetings, though 50 council meetings of that year have a minutes link (49 of 52 in 2016, 44 of 49 in 2022). P3: 2,770, 3,973 and 3,011 items, none with a description, about 667, 663 and 593 headings (24%, 17%, 20%), 10.9 MB. P4: 6,914 links (6,829 active) and 12,322 member rows. P5: the two pairs, 454 with 453 (18 votes) and 953 with 952 (21 votes).

- Observation (M1 session): the new tests fail before the service exists, each as a failing test and none as an error of collection. `tests/services/test_pilot_snapshot.py` imports the service inside each test, creates its target database on first use from inside a test, and holds 34 test functions that collect as 41 cases.
  Evidence: at the commit that adds the test file alone, `DATABASE_URL=<the throwaway docket_test_bc7c121d_m1 of tools/test-db --suffix m1> venv/bin/python -m pytest tests/services/test_pilot_snapshot.py -q -p no:cacheprovider` ended `41 failed, 1 warning in 0.53s` (2026-12-28 10:21Z).

- Observation (M1 session): a database the migration runner has just built is not empty, and two of its triggers write over columns a load brings. It holds 4 rows of `municipalities` and 32 of `council_members`. `meetings_search_update`, before every insert on `meetings`, sets `updated_at` to the time of the insert; `agenda_items_search_update` computes an item's `search_vector` again from the row and from its row of `agenda_item_search_cards`, a table the export does not carry. Neither `search_vector` is a generated column, so the export carries both.
  Evidence: on the throwaway `docket_test_bc7c121d_m1`, `SELECT count(*)` gave 4, 32 and 0 for `municipalities`, `council_members` and `meetings`; `SELECT prosrc FROM pg_proc WHERE proname = 'meetings_search_update'` holds `NEW.updated_at := NOW();`. With the triggers on, `test_load_gives_the_same_rows_value_for_value` failed on `meetings` (`AssertionError: meetings`); the load now turns each table's triggers off while its rows go in (Decision Log).

- Observation (M1 session): three faults of the test file as first committed (`d246ed7`) were mended in the commit that adds the service; each was a fault of the test's own seed or of its reach, and no property is asserted more weakly. One: the test of the address asserted that no file of the export holds `://`, and the files hold the seeded meetings' own `agenda_url` and `minutes_url`, as production's will; the test now asserts that no file, line or log record holds the host, the port, the password, the host with its user and password, or the whole address, and that the manifest and everything printed hold no `://` at all. Two: the test of `create` against another machine read the target's name from `DATABASE_URL` after it had set that to the other machine's address; it now reads the name first. Three: the seed gained an item whose `search_vector` is not what its trigger computes, and the load test gained three assertions (that vector as exported, no `updated_at` of the time of the load, every trigger on again afterwards).
  Evidence: with the service as first written and the test file of `d246ed7`, the run ended `6 failed, 35 passed`; the six were the address test (`AssertionError: ://`, on a line of `meetings.copy` holding `https://example.org/AgendaViewer.php?view_id=2&clip_id=478`), the four cases of the `create` test (`AssertionError: railway`, from the test's own helper) and the load test above. After the three mends and the trigger rule: `41 passed, 1 warning in 2.89s`.

- Observation (M1 session): two settings of a session do not reach PostgreSQL the way a shell line suggests. psycopg2 sets the date style to ISO on every connection, so `PGOPTIONS='-c datestyle=German,DMY'` changes nothing a psycopg2 client reads; and a time zone given in `PGOPTIONS` loses to `PGTZ`, which `tests/conftest.py` sets to UTC for every test.
  Evidence: in a test with `PGOPTIONS='-c datestyle=German,DMY -c timezone=Asia/Tokyo -c extra_float_digits=0'`, `SELECT DATE '2010-08-24'::text` through psycopg2 gave `2010-08-24` and a `timestamptz` printed ` 12:00:00+00`; with `PGTZ=Asia/Tokyo` in its place the same value printed `21:00:00+09`, and `123.456789::real::text` gave `123.457`.

- Observation (M1 session): the first run of the removal check, on the tree before the commit that holds the removals file, left seven of 104 removals not as the file expected; five were rules no test pinned, and each now has an assertion. `104 tried: 93 failed a test, 11 survived (6 accepted), 0 timed out, 0 refused. NOT as the file expects: 020, 025, 079, 086, 087, 089, 091.` Two (025, the files' id order; 091, the class of one refusal) failed a test where the file said they would survive, and lost their `survives` reason. The five unpinned, and what was added after `ca72474`, the commit that holds the service: links of the exported votes only (the seed gained a link from a vote of the year not asked for to an exported item); a column inside the export listed only when a row changed (`test_a_second_load_is_refused_though_the_first_brought_no_meeting` asserts the whole `nulled` list); an error rolls the load back (`test_load_that_fails_after_its_last_table_leaves_nothing`: a database error aborts the transaction by itself, so the old test could not tell a rollback from a commit; the new one raises an error that is not the database's after the last table); the two reasons `url` gives for a database that is not loaded (the tests now match each reason's words); and the reason for a copy that cannot be reached, which must not be what the server said (the test now asserts the whole sentence).
  Evidence: `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m1.json` on the uncommitted tree, exit 1, the line above its last. The tests added after `ca72474` for rules the plan or this session states: the settings test and the two encoding tests, the empty `DATABASE_URL`, the half-built database dropped when the runner fails, a manifest with a table more and no manifest at all, a column that must be NULL and may not be, the second load after a first that brought no meeting, the load that fails after its last table, and the `cleared:` line of the script.

- Observation (the directing session, after M1): the copy was made, the three years exported from production read-only and loaded, and the two fetches run, on 2026-12-28, with the lines of Concrete Steps; the run directory is `/home/thinkdarrell/docket-pub-runs/vote-pilot` (outputs under `out/`). The exported rows are counts P1 to P4 to the row, and the city's site answered every request.
  Evidence: `create`: `created: docket_pilot_votes on this machine, its schema built by the migration runner`, exit 0. `export`, under `PGOPTIONS='-c default_transaction_read_only=on'`: `municipalities rows=1`, `council_members rows=28`, `meetings rows=268`, `agenda_items rows=9754`, `votes rows=1551`, `member_votes rows=12322`, `vote_agenda_items rows=6914`, `minutes_texts rows=0`, `links left out, their item not in the export=0`, `exported: 8 tables from railway as of 2026-12-28T11:06:22Z`, exit 0, 16 MB of files. `load`: the five `cleared:` lines the M1 session saw, the same eight table lines, `set NULL: council_members.district_id rows=9` and the three `meetings` columns `rows=0`, `loaded: 8 tables from railway as of 2026-12-28T11:06:22Z`, exit 0. `meetings`: `2010: meetings=53 held_out=13 reserve=9 tuning=31 votes=405`, `2016: meetings=55 held_out=13 reserve=13 tuning=29 votes=706`, `2022: meetings=160 held_out=39 reserve=42 tuning=79 votes=440` (2022's 160 include the 107 committee meetings of P1, which hold no vote). Agenda fetch: 2022 `fetched=51 seeded=0 cached=0 skipped=2` (clips 1563 and 1627, `skipped no agenda`, the two council meetings P1 counts without an agenda link), 2016 `fetched=53 ... skipped=0`, 2010 `fetched=52 ... skipped=0`. Minutes fetch: `meetings=126 fetched=93 cached=33 skipped=0`. The agenda and the minutes directories hold 42 MB each.

- Observation (M2 session): the dry run of 2016 stops, and the cause is how production's rows of that year were stored, not the agendas. `unmatched=183 of 3310 rows with a marker (5.53%)`, `STOP: unmatched share 5.53% is above 5%`, exit 4; 2022 printed 2.40% (58 of 2,418) and 2010 4.04% (85 of 2,103), both exit 0. 42 of 2016's 183 unmatched rows (27 `tail_differs`, 15 `text_differs`) hold a stored title in which a curly quotation mark, a dash or a section sign reads `â€œ`, `â€“` or `Â§` (UTF-8 bytes read as Windows-1252), and each agrees with its PDF item once the title is decoded; without the 42 the share is 141 of 3,310, 4.26%. 123 titles of 2016 in 47 meetings hold such signs, headings among them; none of 2010 or 2022 does. By the Decision Log nothing was written for 2016 and no rule was changed. Whether production holds the same bytes was not checked by this session, which reaches no production; the export is byte for byte by M1's tests, and one read-only count there would say (`SELECT count(*) FROM agenda_items WHERE title ~ 'â€'`).
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/agenda-dry-run-2016.txt`; `m2-figures.txt` in that directory, the block "mis-decoded titles, counts over all meetings", printed by `m2-scripts/08-misdecoded.py`, which decodes the stored title and asks `_compare` of `src/docket/analysis/agenda_match.py` again: `2016 unmatched=183 unmatched, holds the signs=77 unmatched, agrees once decoded=42 of them tail_differs=27 of them text_differs=15 | unmatched without them=141 of 3310 (4.26%)` and `copy now, 2016: items=3973 titles that hold the signs=123 in meetings=47`.

- Observation (M2 session): clip 985 is the meeting of 2016-06-28, not of 2016-09-13 as this plan dates it in two places (the author's observation of the five agendas under Surprises, and M4's fixtures), and the copy holds no item for it. Its agenda and its minutes are the files the author hashed: `sha256sum` of `$RUN/agendas/985.txt` and `$RUN/minutes/minutes-985.txt` printed the two hashes this plan gives. The agenda's sixth line is `June 28, 2016 – 6:00 P.M.` and the minutes open `JUNE 28, 2016 at 9:30 A.M.`. On the copy the meeting has 0 items and 9 minutes votes, so the dry run skips it (`skipped: 2016-06-28 clip 985 no stored items`), M3's item file will hold no line for it though its agenda is M3's fixture, and its 9 votes are among the check's `source missing`.
  Evidence: `$RUN/out/meetings.txt` line 82, `2016-06-28 clip 985 council tuning items=0 minutes votes=9 video votes=0 agenda link=yes minutes link=yes`; `m2-figures.txt`, the block of the skipped tuning meetings.

- Observation (M2 session): the hide on the copy took 533 links and kept 3, and the linked share fell from 59.1% to 41.2%. `check --by-year` before: `linked=916 (59.1%)`, `waiting=597`, `an active link to a heading=536`, `check: FAILED`, exit 4. The listing's first line ended ` to hide=533 to keep=3`, with 14 lines `ruling for a link not listed`. `apply --yes`: `hidden=533 kept as manual=3`. `no-item`: 21 lines `no such vote`, two `would mark procedural`, `marked=2`. After: `linked=639 (41.2%)`, `no item=2 (procedural=2, off_agenda=0)`, `source missing=38`, `waiting=872`, by year `2010: votes=405 linked=74`, `2016: votes=706 linked=340`, `2022: votes=440 linked=225`, the three faults `=0`, `check: ok`, exit 0. In 2010 fewer than one vote in five is left linked.
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/hide-on-the-copy.txt`, the whole output of the six commands and of each writing line's second run.

- Observation (M2 session): the agenda apply inserts no item in any of the three years, and never would for rows of this shape. `items to insert=0` three times. `match_rows` looks for a missing item only in a meeting that has a PDF row and no row with a marker; every stored row here that is not a heading has a marker (`pdf_row=0`). Counted apart, 39 PDF items in 11 planned meetings of 2022, 3 in 3 of 2016 and 23 in 9 of 2010 are named by no stored row.
  Evidence: `m2-figures.txt`, last block, printed by `m2-scripts/12-pdf-items-without-a-row.py`: `2022 meetings planned=48 PDF items=2272 PDF items some stored row names=2233 PDF items no stored row names=39 meetings with such an item=11`, and the lines of 2016 and 2010.

- Observation (M2 session): in 2010 nine in ten of the rows given text were matched on their number alone. `matched_number_only=1819 matched_text=199` for 2010, against 133 and 2,227 for 2022 and 42 and 3,085 for 2016: the clerk of 2010 typed a bare marker on the video for most items. The text such a row now holds on the copy is whatever the served PDF prints under that number, and no rule compared a word. Clip 457 (2010-04-20, tuning) shows the risk: its 13 unmatched rows include floor items 49 to 52 and a run of `SHOULD READ` corrections, one item's text stands in the PDF under another number, and its bare markers were matched all the same.
  Evidence: `agenda-dry-run-2010.txt`, the line `rows by outcome:`; `unmatched-reading.md` in the research directory.

- Observation (M2 session): the `--applied` file of the agenda apply is not its undo. Each of its lines holds the ids updated, inserted and refused and no old value; the old title, description, consent flag, sponsor, amount and topic of every changed row are in the dry run's `--out` file. The undo of the copy's two applies is therefore `$RUN/out/agenda-plan-2022.jsonl` and `agenda-plan-2010.jsonl`, or the dump `$RUN/out/copy-after-hide.dump`.
  Evidence: `apply_window` in `src/docket/services/agenda_text.py` appends `{"slug", "meeting_id", "clip", "date", "updated", "inserted", "refused"}`; `wc -l` of the two applied files printed 48 and 50, one line per meeting.

- Observation (M2 session): one item stands on several rows, and after the apply each of them holds the same full text. The dry runs print `merge groups=113 rows a merge would retire=134` (2022), `38` and `44` (2016), `48` and `51` (2010). M3's item file will therefore hold some items two or three times, with one printed number.
  Evidence: the three `agenda-dry-run-<year>.txt`.

- Observation (the directing session, after M2): the mis-decoded titles M2 found on the copy are on production too, in five years, counted read-only on 2026-12-28 with `SELECT extract(year FROM m.meeting_date)::int, count(*) FILTER (WHERE ai.title ~ 'â€|Â'), count(*) FILTER (WHERE ai.description ~ 'â€|Â'), count(DISTINCT m.id) FILTER (WHERE ai.title ~ 'â€|Â'), count(*) FROM agenda_items ai JOIN meetings m ... WHERE mu.slug = 'birmingham' GROUP BY 1`.
  Evidence: year, titles, descriptions, meetings, items: `2014|2|0|1|3263`, `2015|75|0|19|3010`, `2016|120|0|47|3973`, `2017|132|0|40|3980`, `2018|120|0|28|3730`; no other year has one. 449 titles in 135 meetings, no description. So step 2 meets them in five of its sixteen years, and the dry run's stop would likely fire in more years than 2016.

- Observation (M3 session): the tests of the mend fail before the code, each as a failing test. 31 cases of `tests/unit/test_agenda_match.py` and one of `tests/services/test_agenda_text.py` were added in one commit with no change under `src/`; `mend_misdecoded` is imported inside each test.
  Evidence: on the throwaway `docket_test_bc7c121d_m3` (`tools/test-db --suffix m3`), `venv/bin/python -m pytest tests/unit/test_agenda_match.py tests/services/test_agenda_text.py -q -p no:cacheprovider -rfE` ended `34 failed, 195 passed, 1 warning in 12.79s` (2026-12-28 11:43Z). The two new cases that pass before the code are `test_misdecoded_text_that_differs_still_differs` and `test_a_real_letter_the_pdf_does_not_print_is_a_difference`, which say what must stay a difference.

- Observation (M3 session): the signs on the copy, counted over every stored title and description with no row read. Only titles of 2016 hold them: `â€“` 57, `â€œ` 32, `â€` followed by U+009D 29 (the closing quotation mark, whose third byte Windows-1252 leaves undefined), `Â§` 27, `â€™` 18, `Â¼` 4, `Ã©` 4 (a letter, é), `Â` and a no-break space 1, `Â®` 1; and two titles end inside a sign, one in `â€` and one in `Â`, where the player cut them. The same year holds a few correctly stored marks (`–` 3, `’` 3, `”` 2, `§` 1).
  Evidence: `$RUN/m3-scripts/01-signs.sh`, read-only, its output `$RUN/out/m3-01-signs.txt`.

- Observation (M3 session): three seeds of the mend's tests as first committed (`858ae34`) were faults of the tests' own and were mended in the commit that adds the code; no assertion is weaker. One: the test of a title cut inside a sign built its text from `the city’s own` and cut one character, which is the `n` of `own` and no sign; the text now ends at the apostrophe. Two: `test_a_misdecoded_player_row_is_matched_on_text` asserted that its mis-decoded title is shorter than 238 characters, and it is 251; the assertion on the length was a guess about the seed and is gone, and the row is cut at 255 as every player row of the file is. Three: the service test mis-decoded its titles with Python's `cp1252`, which refuses byte 0x9D where the stored titles hold U+009D; its helper now passes that byte through. One assertion was added after `858ae34`, for a rule the first tests left free: signs in the clerk's note followed by a mis-decoded opening mark (the offset of the cut is an offset in the stored title).
  Evidence: with the code and the tests of `858ae34`, `3 failed, 322 passed` over `tests/unit/test_agenda_match.py`, `tests/services/test_agenda_text.py` and `tests/unit/test_granicus_adapter.py`: `AssertionError: assert 'the fiscal y...the city’s ow' == 'the fiscal year – the city'`, `assert (... and 251 < (255 - 17))`, and `UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d in position 45`. After the three mends: `325 passed, 1 warning in 36.00s`.

- Observation (M3 session): the comparison the mend changes is not the backfill's alone. `src/docket/adapters/granicus.py` calls `match_rows` and `new_values` for every archived clip the daily ingest reads, on the player's rows as it has just fetched them. A title with no sign is compared as before there too; a player row that held a sign would now be matched to its agenda item where it was left unmatched. `tests/unit/test_granicus_adapter.py` passes unchanged.
  Evidence: `grep -n "match_rows\|new_values" src/docket/adapters/granicus.py` (lines 28, 29, 289, 369); the run above.

- Observation (M3 session): with the mend the dry run of 2016 does not stop, at exactly the share M2 computed, and the year's text is on the copy. `unmatched=141 of 3310 rows with a marker (4.26%)`, exit 0, where M2's run printed `183 of 3310 (5.53%)` and stopped; `text_differs` fell from 30 to 15 and `tail_differs` from 28 to 1, the 42 rows M2 counted, and nothing else in the outcome line moved but `matched_text` (3,085 to 3,127). The apply: `meetings applied=49 faulted=0 rows updated=3169 items inserted=0 rows left alone by the guard=0`, `database size before=55310015 after=63002303 bytes`; the second apply `rows updated=0`. Rows that are not headings and hold full text are now 2,360 of 2,418 (2022, 97.6%), 3,169 of 3,310 (2016, 95.7%, from none) and 2,018 of 2,103 (2010, 96.0%): 7,547 of 7,831 (96.4%). 80 titles of 2016 still hold a sign, 45 headings and 35 unmatched rows, and no row with full text does. `check --by-year` is as it was (`linked=639 (41.2%)`, `check: ok`).
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/agenda-dry-run-2016-with-the-mend.txt`, `agenda-apply-2016.txt`, `agenda-apply-2016-second.txt`, and `m3-figures.txt` (the blocks of `m3-scripts/03`, `04` and `05`), run 2026-12-28 11:48Z to 11:50Z.

- Observation (M3 session): 2022 and 2010 are compared as before the mend, byte for byte. On the copy as it stands each year's dry run was run read-only with the tree of `c72ad8e` (unpacked with `git archive`) and with the mend, each with `--out`: `cmp` found the two plan files and the two listings of each year the same (sha256 of the plan files `ad995c89...` and `12c675db...`). Against M2's files, which were printed before M2's apply: the unmatched lines are the same (`58 of 2418 (2.40%)`, `85 of 2103 (4.04%)`), `not_in_pdf`, `text_differs` and `tail_differs` are the same (51, 3, 4; 26, 52, 7), and the matched rows, then 133 by number and 2,227 by text (1,819 and 199 in 2010), are all `matched_text` now, since they hold the agenda's text; `rows that would change=0`.
  Evidence: `m3-figures.txt`, the block of `m3-scripts/02-compare-readonly.sh`; the plan files are under `$RUN/out/m3-compare/` and were compared, not opened.

- Observation (M3 session): the tests of `item_sections` and of the item file fail before the code, each as a failing test. The three agenda fixtures have the sha256 this plan gives (`sha256sum $RUN/agendas/482.txt 985.txt 1602.txt` printed `ba13946e...`, `2f711fbb...`, `109b2998...`), and each test of a fixture checks the hash again.
  Evidence: at the commit that adds the tests and the fixtures alone, on the throwaway `docket_test_bc7c121d_m3`: `tests/unit/test_agenda_parser.py` ended `10 failed, 76 passed, 1 warning in 2.38s` and `tests/services/test_vote_pilot.py` `9 failed, 1 passed, 1 warning in 0.42s` (the one that passes asserts the classes of the seeded clips with M1's `meeting_class`); 2026-12-28 11:56Z. Correction, same session: the time was written wrong; the runs were made at 11:51Z and 11:52Z, and the clock read 11:53Z after the commit.

- Observation (M3 session): `item_sections` gives the three fixture agendas the sections this plan states, and the new tests pass on the first run of the code, which is why the removal check below is the evidence that they test it.
  Evidence: with `item_sections`, `src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py` added, `tests/services/test_vote_pilot.py tests/unit/test_agenda_parser.py` ended `96 passed, 1 warning in 2.81s` (2026-12-28 11:55Z). Clip 482: items 1 to 30 under the introduction heading; clip 985: 1 to 6 final passage, 7 to 69 introduction; clip 1602: 1 to 6 final passage, 7 to 31 introduction, 32 and 33 `COMMUNICATIONS FROM THE CITY CLERK`.

- Observation (M3 session): writing the removals file showed five rules of the item file and one of the mend that the tests as first committed could not tell from their absence, and the seed of `tests/services/test_vote_pilot.py` and one test of the mend gained what pins them, in the commit that holds the removals file (after `85b87f4` and `858ae34`, the commits that hold the tests failing). The seed: a meeting dated before the window (the window's start); the addendum row numbered 10 where it was 40, so that an order by the number as text differs from an order by the number; a row with a description and neither a marker nor a number (it comes after the numbered rows); a description of white space alone on the addendum row (it is no full text). The mend: a real `â` followed by a mended `€` at the very end of a text is not taken for a sign the cut left unfinished. No assertion was taken out; the expected figures of the seeded year 2010 changed with its two new rows (6 items, 4 with full text).
  Evidence: `tests/unit/test_agenda_match.py tests/services/test_agenda_text.py tests/unit/test_agenda_parser.py tests/services/test_vote_pilot.py` ended `325 passed, 1 warning in 15.08s` (2026-12-28 11:56Z) with the seed so changed.

- Observation (M3 session): the removal check found no rule unpinned: 37 removals, each failing a test.
  Evidence: `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m3.json` on `856a5f7`, tree clean, exit 0, last line `removal-check: 37 tried: 37 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.` (2026-12-28 11:58Z); the verdict lines are the last block of `docs/research/2026-12-28-vote-linking-pilot/m3-figures.txt`.

- Observation (M3 session): the item file. The three years hold 7,831 items that are not headings (3,641 in 74 tuning meetings, 4,190 in held ones); 7,547 hold full text (96.4%) and 7,625 a section (97.4%). Only three of the clerk's five section headings are ever an item's section: introduction and first reading (6,055), final passage (1,538) and the clerk's communications (32); no item stands under `CONSIDERATION OF CONSENT AGENDA` or `ADDENDUM`. In the tuning file every item with full text has a section, and the 86 with no section are rows the agenda does not print (70 with an addendum marker). In the held file four items with full text have no section, a count this session did not look behind.
  Evidence: `m3-figures.txt`, the block of `m3-scripts/06-items.sh`, whose last listing counts both files by year, class, text and section; `jq` counts over `items-tuning.jsonl` in the research README's section "The item file (M3)".

- Observation (M3 session): three things about the item file that part two's matcher must not take for more than they are. A row with a section and no full text (47 in the tuning file) has the section of the agenda's item of its number, by number alone, though its stored words did not match that item. One item stands on several rows (39 printed numbers of 2010 on 82 rows in the tuning file, 24 of 2016 on 51, 25 of 2022 on 54), each a line with the same `printed_number` and its own `position`. And `is_consent` disagrees with the marker's word on 14 rows of the tuning file.
  Evidence: the `jq` counts recorded in the research README's section "The item file (M3)".

- Observation (M3 session): two errors of this session's own record, left visible. Two Surprises entries above give a time one to three minutes later than the clock (`11:56Z` for runs made at 11:51Z and 11:52Z, corrected in place; `11:55Z` for a run made before the commit of 11:54Z): the session wrote the time before it read it. And the M2 paragraph under Concrete Steps, "what the copy is after M2", says no row of 2016 holds a description; that was true until this session's apply, and the paragraph after it, "what the copy is after M3", is the present state.
  Evidence: `git log --format='%h %cI' 85b87f4 3213f6c` gives the two commits' times.

- Observation (M3 session): a third error of this session's record. The first Surprises entry on the mend's tests says 31 cases of `tests/unit/test_agenda_match.py` were added; 35 were (33 that failed before the code and the two the entry names as passing), with the one of `tests/services/test_agenda_text.py`. The run's line there, `34 failed, 195 passed`, is as printed.
  Evidence: the closing run's first total, 5,476, is M2's 5,420 and 56: 35, 1, 10 and 10 (Validation and Acceptance, M3).

- Observation (M4 session): the three minutes fixtures have the sha256 this plan gives, and the tests of the passage reader fail before the code, each as a failing test and none as an error of collection. `tests/unit/test_vote_passage.py` (85 cases) imports the reader inside each test; `tests/services/test_vote_pilot.py` gains 9 cases for `read_texts` and the script's `read`. The three texts are 71,332, 146,116 and 75,886 bytes, 293,334 together (296K on disk under `tests/fixtures/minutes/pilot/`), beside `tests/fixtures/agendas` at 300K, `tests/fixtures/committee_documents` at 2.2M and `tests/fixtures/vote_frames` at 4.0M; no rule of the repository sets a size for a fixture.
  Evidence: `sha256sum $RUN/minutes/minutes-478.txt minutes-985.txt minutes-1602.txt` printed `6040746f...`, `3e20953c...` and `17c7f0d3...`. At the commit that adds the tests and the fixtures alone, on the throwaway `docket_test_bc7c121d_m4` (`tools/test-db --suffix m4`), `venv/bin/python -m pytest tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE` ended `94 failed, 10 passed, 1 warning in 1.24s` (2026-12-28 12:16Z): 85 `ModuleNotFoundError: No module named 'docket.analysis.vote_passage'`, 6 for the missing `read_texts`, 3 `SystemExit: 2` from the script's unknown command `read`; the 10 that pass are M3's.

- Observation (M4 session): the committed reader gives, for the three fixtures, every role, declared result, number and unit this plan states (29 votes), and `read` over the 18 clips prints the author's figures to the vote. The new tests pass on the first run of the code, which is why the removal check is the evidence that they test it.
  Evidence: with `src/docket/analysis/vote_passage.py`, `read_texts` and the script's `read` added, `tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py` ended `105 passed, 1 warning in 0.90s` (2026-12-28 12:18Z; one test was added after the commit that holds the tests failing, `test_a_document_with_nothing_after_its_introduction_line_has_no_caption`, and no seed was mended). `scripts/vote_pilot.py read --cache $RUN/minutes` with the 18 `--clip` arguments of Concrete Steps printed `texts=18 votes=264`, `declared=264 declared result=264 differs from the count=3`, `opens a document=191 with a number=159 motion=259 caption=173`, `takes an earlier vote's unit=72 no unit=1`, `two or more introductions=4 first and last heading differ=1`, `roles: adoption=176 amend=6 consent_block=18 defer=3 procedural=1 reconsider=0 substitute=0 unanimous_consent=60 unknown=0`, then `units=191 with more than one vote=68`, `unanimous consent declared failed though its count passes=1`, `a tally inside the passage that was not read=3`, `passage chars under 600=68 600 to 1499=80 1500 to 4999=78 5000 and over=38 median=1231`, exit 0. The author's `caption` count, not taken, is 173: the 191 that open a document less the 18 consent-agenda votes.

- Observation (M4 session): one expected reading of this plan is not what the minutes say, and the reader keeps the minutes' words. Clip 1602, vote 4: the plan has the declaration read `the ordinance adopted Councilmember Tate absented herself`, "a known residue the test states as it is". The minutes print `The vote was then announced by the City Clerk, whereupon the Presiding Officer declared the`, `ordinance adopted`, `Councilmember Tate absented herself.`, three lines, with no full stop after `adopted`. What was declared is `the ordinance adopted`; the reader gives that, `declared_end` is the end of `adopted`, and the next vote's stretch begins with the line about Councilmember Tate (Decision Log). The role, the result, the number and the unit of the vote are the plan's.
  Evidence: `tests/unit/test_vote_passage.py::test_the_residues_of_clip_1602`, which asserts `text[declared_end - 17:declared_end + 14] == "ordinance adopted\nCouncilmember"`. Over the 18 clips this is the one declaration that ends without a full stop (counted with a scratch script, no row read).

- Observation (M4 session): the minutes of clip 985 print nine tallies and `parse_minutes` reads eight, so the passage of vote 4 holds another vote. Between the substitute motion to refer (vote 3) and the vote that did not adopt the ordinance (vote 4) the minutes print `Whereupon Councilmember Hoyt made a motion which was seconded by Councilmember Austin and adopted to reconsider An Ordinance ...`, `Ayes: Abbott, Hoyt, Lundy, Parker, Rafferty, Scales, Tyson, Austin`, `Nays Roberson` (no colon), and `declared the motion to reconsider the ordinance adopted.` The parser finds no `Nays:` label before the next `Ayes:` label and reads no vote there. The plan's eight expected readings stand; the stretch of vote 4 begins at the end of vote 3's declaration and so holds the reconsider motion, its tally and its declaration before its own motion (`Whereupon Councilmember Hoyt made a motion which was seconded by Councilmember Scales to adopt the following Ordinance:`). The motion read for vote 4 is its own, the last of the passage; `unread_tallies` is 1 for it and 0 for the other 28 votes of the fixtures. `parse_minutes` is not changed; the tally that is not read is `D254`'s and `D265`'s kind of residue and is M5's `printed and not stored` only if the parser reads it, which it does not.
  Evidence: `tests/unit/test_vote_passage.py::test_the_referred_ordinance_of_clip_985`; `read` over the 18 clips, `a tally inside the passage that was not read=3`.

- Observation (M4 session): two of the plan's rules, applied as written, give readings the fixtures' words do not support, in fields for which the plan states no expected value; both are mended (Decision Log). The motion of clip 985, vote 3, by the plan's rule is the passage's first 600 characters (`The following resolution was introduced by Councilmember Abbott: “A An Ordinance ...`), which do not hold the substitute motion that was voted on; the reader now gives `Whereupon Councilmember Hoyt made a substitute motion to refer the ordinance to the Committee of the Whole which motion was seconded by Councilmember Austin, and upon the roll being called, the vote was as follows:`. The caption of clip 1602, vote 10, by the plan's rule ends `that Jeffrey V.`; it now runs on to `Havercroft be and he hereby is appointed ...`. The plan's two stated values, the caption of clip 478 vote 5 and the motion of clip 478 vote 6, are what the reader gives.
  Evidence: the first run of the reader as the plan words it, in the session's scratchpad, and the tests `test_the_referred_ordinance_of_clip_985`, `test_the_residues_of_clip_1602` and `test_the_captions_and_motions_of_clip_478`.

- Observation (M4 session): what the reader gets wrong or leaves rough on the fixtures, known and not mended. (1) A motion's text can begin with the end of a signature block, because its sentence is found by the full stop before it: clip 985, vote 2, reads `Director of Finance The ordinance was read by the City Clerk, and unanimous consent for its immediate consideration being granted, Councilmember Roberson moved its adoption ...` (the line before is `J. Thomas Barnett, Jr.`). (2) A caption is the document's first 400 characters when no full stop ends a line before that, which for a resolution of recitals is the first `WHEREAS` and part of the second (clip 478, vote 0). (3) A vote with no motion printed has none: clip 1602, vote 13, a resolution `picked up from the table`, goes from the resolution's last line to `and upon the roll being called the vote was as follows:`. (4) The page-stamp pattern takes any line that is a month in capitals, a day and a year alone, so such a date line inside a document would be left out of the passage; the fixtures hold none. (5) The introduction of clip 985, vote 2, says `The following resolution` and the document is `ORDINANCE NO. 16-125`; the reader gives the heading's number and the role from the declaration (`the ordinance adopted`), and does not use the introduction's word.
  Evidence: the readings printed from the three fixtures by the session's scratch script; (3) is asserted in `test_the_residues_of_clip_1602`.

- Observation (M4 session): writing the removals file showed six rules the tests as first committed (`fbe5217`) could not tell from their absence, and two clauses of the reader that nothing can; the tests gained what pins the six and the two clauses were taken out of the code, in the commit that holds the removals file. Added to `tests/unit/test_vote_passage.py`: a full stop inside a declaration that no white space follows (`$1,500.00`) does not end it; a declaration of more than 300 characters is not read (`test_a_declaration_of_more_than_300_characters_is_not_read`); the words of an introduction after a full stop inside a line, with a capital `The`, are no introduction (the seed of `test_the_words_of_an_introduction_inside_a_line_are_no_introduction` gained the sentence); a space at the caption's cut is dropped. Added to `tests/services/test_vote_pilot.py`: the built text gained a tabled resolution before its document (two introductions in one span) and its recess motion is now declared not adopted though three of five voted for it (a declared result that differs from the count and is no unanimous-consent motion); a second built text, unanimous consent declared granted where the nays outnumber the ayes, which no clerk wrote and is there for the arithmetic (it differs from its count and is not a unanimous-consent motion declared failed); and the median of an even number of passages. No assertion was taken out. Taken out of the code: the end of the passage as a second ending of the caption (`\Z` beside the line end; with no full stop that ends a line the caption already runs to the end of the passage) and a `max` in the reading of a stretch (a page stamp that is not skipped always ends after the place reading has reached).
  Evidence: `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m4.json` on the uncommitted tree (`commit a6ac52b36a4d tree dirty (4 paths)`), after those changes: `removal-check: 105 tried: 103 failed a test, 2 survived (2 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0 (2026-12-28, 159 seconds). The run on the clean tree is recorded under Validation and Acceptance. `tests/unit/test_vote_passage.py tests/services/test_vote_pilot.py` then ended `107 passed, 1 warning in 0.94s`.

- Observation (M4 session): a correction of the entry above on the removals file. It says six rules were unpinned; the list it gives holds eight: four of the reader (a full stop inside a declaration, the 300 characters, an introduction's words inside a line, the space at the caption's cut) and four of `read` (two introductions, a declared result that differs and is no unanimous-consent motion, a unanimous-consent motion declared passed against a failing count, the median of an even number).
  Evidence: the entry's own list; `git diff a6ac52b 535805a -- tests`.

- Observation (M4 session): `read` over the cached minutes of the three years, by class, with totals only (no reading of a held meeting was printed or opened). The 126 meetings of `$RUN/out/meetings.txt` whose minutes are cached are 62 tuning and 64 held (`held_out` and `reserve`), and the reader gives 779 and 771 votes, 1,550 where the copy stores 1,551 minutes votes. Tuning: a declaration for 778 of 779 (99.9%) and a declared result for 776 (99.6%), 18 of which differ from the count; 560 open a document (71.9%) and 472 have a number, which is 472 of the 498 that open one and are not the consent agenda's vote (94.8%); a motion for 760 (97.6%); 213 take an earlier vote's unit and 6 have none; roles `adoption` 509 (65.3%), `unanimous_consent` 176 (22.6%), `consent_block` 62 (8.0%), `amend` 9, `defer` 8, `procedural` 6, `unknown` 9 (1.2%), `reconsider` 0, `substitute` 0; 560 units, 195 of them named by more than one vote (34.8%); 2 unanimous-consent motions declared failed though their count passes; 3 passages that hold a tally the parser did not read; 11 with two or more introductions and 2 whose last heading is not the first; passages under 600 characters 207 (26.6%), 600 to 1,499 231 (29.7%), 1,500 to 4,999 220 (28.2%), 5,000 and over 121 (15.5%), median 1,186. Held: 771 declared of 771, a result for 768, 17 that differ from the count, `unknown` 5, 585 units of which 168 hold more than one vote, 2 unanimous-consent motions declared failed against their count, median 1,162. By year the tuning meetings differ: in 2010, 12 of 265 declared results differ from the count, against 4 of 310 in 2016 and 2 of 201 in 2022, and the median passage is 890, 1,118 and 2,054 characters. Against M5's promotion rule (a declaration for at least 98% of the paired, under 3% `unknown`), the reader over every printed vote of the tuning meetings gives 99.9% and 1.2%; M5 measures the rule on the stored votes.
  Evidence: `docs/research/2026-12-28-vote-linking-pilot/m4-figures.txt`, the whole output of `m4-scripts/01-read.sh` (2026-12-28 12:29Z), every block ending `exit=0`. The nine `unknown` roles and the 18 results that differ of the tuning meetings were counted and their declarations not listed: by this plan the session opens no minutes text but the three fixtures, so that M5's sample is drawn from passages no session has read.

- Observation (M4 session): the copy stores nine minutes votes for clip 985 and the reader, like `parse_minutes`, gives eight. `$RUN/out/meetings.txt` line 82 reads `2016-06-28 clip 985 council tuning items=0 minutes votes=9`. The ninth tally of those minutes is the motion to reconsider, printed `Nays Roberson` (the entry above on clip 985). How the ninth stored row was read and what M5's pairing makes of it was not looked at; M4 reads no database.
  Evidence: the line quoted; `read --cache tests/fixtures/minutes/pilot` prints `texts=3 votes=29`, of which clip 985 gives 8.

- Observation (M5 session): the tests of the passages of the stored votes and of the sample fail before the code, each as a failing test and none as an error of collection. `tests/services/test_vote_pilot.py` gains 27 cases, each of which imports the service's new names inside the test: 19 for `plan_passages` and the script's `passages`, 8 for `sample_passages` and the script's `sample-passages`. The plan names "the built text of `tests/services/test_minutes_reread.py` for clip 688" as the merged tally to seed; that file builds no text for a clip 688 (`grep -n 688 tests/services/test_minutes_reread.py` prints nothing), so the test builds its own minutes for a clip 688, in the form that file calls form A (the `Nays:` label at the end of the `Ayes:` line, which the first reading ran past).
  Evidence: at the commit that adds the tests alone, on the throwaway `docket_test_bc7c121d_m5` (`tools/test-db --suffix m5`, from `$RUN/m5-scripts/00-tests.sh`, which exits unless the database's name begins `docket_test_`), `venv/bin/python -m pytest tests/services/test_vote_pilot.py -q -p no:cacheprovider -rfE` ended `26 failed, 20 passed, 1 warning in 2.08s` (2026-12-28 12:44Z): 13 `ImportError: cannot import name 'plan_passages'`, 6 `ImportError: cannot import name 'sample_passages'`, 7 `SystemExit: 2` from the script's unknown commands; the 20 that pass are M3's and M4's 19 and the one new case that asserts the classes of the seeded clips with M1's `meeting_class`.

- Observation (M5 session): the new tests pass on the first run of the code, which is why the removal check is the evidence that they test it; writing the removals file showed thirteen rules the tests as first committed (`97a65e3`) could not tell from their absence, and one clause of the code that nothing can. The seed of `tests/services/test_vote_pilot.py` and its tests gained what pins the thirteen, and the clause was taken out, in the commit that holds the removals file. Added to the seed: clip 688's minutes begin with a vote stored in the ordinary way, so the merged block is not the first vote of its text (the first reading's vote is paired with the tally-rule vote at its own label, not with the first); the merged block is stored with white space the minutes do not have (texts are compared with white space made single, and the md5 written is of the text as stored); clip 447 gains a consent agenda of one short document (a consent passage of fewer than 6,000 characters is whole) and a unanimous-consent motion declared not granted on eight ayes and one nay; clip 457, one passage three times over with one row stored under no place (a text two votes of a reading hold is the text of neither); clip 444, a third day that holds the twins' vote, never fetched (no cached text comes before the shared minutes; the twin named is the first by date); clip 451, with neither a link nor a text (no link comes before no text); clips 441 and 443, held twins (counted, not named); a meeting before the window; a stored number where none is read and none stored where one is read. Added tests: `test_a_stored_text_that_two_printed_votes_hold_is_not_found` and `test_none_of_the_three_common_roles_makes_a_vote_rare` (three cases; the first removal run left `unanimous_consent` and `consent_block` unpinned as common roles, the built file holding neither). Added assertions: the md5 against the database's own `md5(raw_text)`; the stored bytes against the database's `octet_length`; the five number counts and the two result counts adding up to the paired; no `\u` escape in the written file and a character above 127 in it (the first test's `or` let either pass). The sample's built lines gained meeting ids that differ inside a stratum. No assertion was taken out; the expected figures of the two seeded years changed with their new rows. Taken out of the code: `w.meeting_id <> v.meeting_id` in the twin statement, which the condition on the date already says (a meeting has one date); and the window is now one `BETWEEN`, so that a removal can name each end.
  Evidence: with the code of `5784788` and the tests of `97a65e3`, `46 passed, 1 warning in 2.31s` (2026-12-28 12:45Z). `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m5.json` on the uncommitted tree with the seed so changed and before the test of the common roles (`commit 578478802665 tree dirty (3 paths)`): `removal-check: 119 tried: 114 failed a test, 5 survived (3 accepted), 0 timed out, 0 refused. NOT as the file expects: 089, 090.`, the two being `rare: unanimous_consent is a common role` and `rare: consent_block is a common role`. After that test was added: `50 passed, 1 warning in 2.46s`. The run on the clean tree is recorded under Validation and Acceptance.

## Decision Log

Every entry below is the author's, made on 2026-12-28 (UTC) while writing the plan, unless it names a session. A session appends its own beneath them.

- Decision: The pilot writes nothing to production. The three years' rows are exported from production in one read-only transaction and loaded into a database on the operator's machine, `docket_pilot_votes` (the copy), and every write of the pilot (step 1's hide, the agenda text, later the rematch) is made there.
  Rationale: The pilot's product is evidence and working code paths. Every figure it needs can be had from the rows as they stand plus the city's documents; none needs a row changed on production. A copy also removes the pilot's dependence on step 1's operator steps (`D266`), which have not been run: the hide is run on the copy. It lets a milestone session, which may not reach production, run the real commands on real rows. And it puts no byte on a 1 GB volume that stands at 440 MB. The cost is that the copy is a snapshot: a vote changed on production afterwards is not changed on it (see "Work in flight, and sequencing").
  Date/Author: 2026-12-28, plan author.

- Decision: The pilot is two plans. This one makes the copy and reads both sides in full; `birmingham-vote-linking-pilot-rematch` matches them, samples, and measures the bar.
  Rationale: Counted honestly the pilot is twelve or thirteen milestones with four operator steps between them, where step 1 was eight. `plans/PLANS.md` allows one composition for work too big for a file: two plans, the first naming its successor. The seam is real: the rematch's rules (which anchors, what weights) depend on what the items and the passages turn out to hold, and this plan measures that.
  Date/Author: 2026-12-28, plan author.

- Decision: Every meeting of the three years has a class, a pure function of its clip id: `int(md5(external_id).hexdigest()[:8], 16) % 4`, where 0 is `held_out`, 1 is `reserve` and 2 and 3 are `tuning`. No session of this plan or of part two's tuning reads a row of a `held_out` or `reserve` meeting: commands may count over them, and they write their rows to a separate file that no session opens until part two's rules are frozen at a named commit.
  Rationale: The bar is a held-out figure, and a sample is held out only if nothing that shaped the rules ever read it. Holding out whole meetings, not single links, keeps a meeting's neighbouring votes and its agenda's wording out of the tuning as well. The class is fixed by arithmetic before any row is read, so nobody chooses it. `reserve` is a second held-out set for the case that the first is spoiled (a rule changed after the held-out run was read). By the author's count over the meetings table of the stale local database, which is not production: 2010 has 13 held-out, 9 reserve and 31 tuning meetings, 2016 has 12, 13 and 28, 2022 has 16, 15 and 22.
  Date/Author: 2026-12-28, plan author.

- Decision: On the copy, step 1's hide is run with the two rulings files as committed (`docs/runbooks/birmingham-heading-links-kept.md`, 17 proposed `keep` lines; `docs/runbooks/birmingham-votes-no-item.md`, 23 proposed `procedural` lines), which the operator has not approved.
  Rationale: The pilot must stand on the state step 1 leaves, or its count of existing links holds thousands that point at headings. The rulings bind nothing on production, and a ruling the operator later changes moves at most a few dozen links of the three years. Put to the operator as open question 4.
  Date/Author: 2026-12-28, plan author.

- Decision: The agenda text is matched with the existing commands unchanged (`scripts/match_agenda_text.py fetch`, `dry-run`, `apply`). When a year's dry run stops (exit 4, more than 5% of marker rows unmatched) nothing is written for that year, the M2 session records the forms that did not match and changes no rule, and the year's items go on with the text they have.
  Rationale: The first question of the pilot is whether the design of step 2, as built for 2024 to 2026, holds for older years; the answer is the existing code's own figures. A session that mends the parser until a year passes has answered a different question and left nothing to compare. A stop is a finding for the operator and for step 2's plan, and the directing session revises this plan if a year must be mended before part two.
  Date/Author: 2026-12-28, plan author.

- Decision: An item's section is computed (`item_sections`) and carried in the pilot's files. It is not written to `agenda_items.section`, on the copy or anywhere, and `apply_window` is not changed.
  Rationale: The outline says to store the section in "the existing empty `section` column". The column is not unread: `item_detail.html` prints `item.section` in the item page's byline and six queries of `src/docket/services/query.py` select it, so a stored section appears on every Birmingham item page. Whether it should is step 2's decision, with the operator; the pilot needs only the value.
  Date/Author: 2026-12-28, plan author.

- Decision: A meeting with votes and no stored item is left as it is. Its votes are counted as `source missing`, the state step 1's check already gives them.
  Rationale: The outline's step 2 says to include the 30 such meetings, and `plan_window` skips a meeting with the reason `no stored items`; inserting a whole meeting's items is new code with its own questions (ids, video times, what the daily ingest then does). The diagnosis counted one such council meeting of 12 votes in 2010 to 2014, seven in 2015 to 2019 and fourteen from 2020; count P1 says how many fall in the three years. Left to step 2's plan.
  Date/Author: 2026-12-28, plan author.

- Decision: A vote's role and result are read from the presiding officer's declaration, the sentence that follows the tally, and only failing that from the motion before it.
  Rationale: The declaration followed all 496 tallies the author counted, it is the minutes' own statement of what the vote decided, and its wording is far more regular than the motions' (`moved its adoption`, `made a motion that said resolution be adopted`, `moved their adoption`, a motion to amend in free words). It also gives the result where the count misleads: `the motion to give unanimous consent NOT granted`, `the ordinance NOT adopted`, and a resolution of denial adopted nine to nothing against the application (`D258`).
  Date/Author: 2026-12-28, plan author.

- Decision: The number of a vote's document is the first heading line after the introduction of that document, and a consent-agenda vote and a vote with no introduction have none. `own_number` in `src/docket/analysis/vote_resolution_extractor.py`, which takes the last heading of the passage, is not edited.
  Rationale: A document quotes other documents. In the minutes of 2010-08-24 (clip 478) the passage of Ordinance No. 10-112 holds `RESOLUTION NO. 1197-10` forty lines further down, quoted in a recital; the last heading is the wrong one and the first is the document's own (`D255` names this fault). Editing `own_number` would change the daily reader and trip `D255`'s trigger; the pilot counts how often the two disagree and leaves the edit to step 3's plan.
  Date/Author: 2026-12-28, plan author.

- Decision: The passages go to files. No column of `votes` is written by this plan, on the copy or anywhere: not `raw_text`, not `caption`, `motion_text`, `declared_text` or `vote_role`.
  Rationale: The outline's step 3 stores the passage "in place of the 1,500-character slice". `votes.raw_text` is the key by which three services find a stored vote in its minutes (`_find_vote` in `vote_number_recovery.py`, `_own_tally` in `minutes_reread.py`, and the pairing of `plan_reread`, each by the stored text's words), so replacing it is a change with readers to trace and is step 3's. The pilot's questions are answered by the readings themselves; a write path would be built before anyone knows whether the readings are right.
  Date/Author: 2026-12-28, plan author.

- Decision: `caption`, for a Birmingham vote, is read as the opening of the vote's document as the minutes print it: from its heading line (or, with none, from the end of the introduction line) to the first full stop that ends a line, at most 400 characters.
  Rationale: The column was made for Mobile, whose minutes print a caption for each item; Birmingham's print the whole document. Its opening sentence says what the document is and is what a reader or a matcher would want first. Put to the operator as open question 5.
  Date/Author: 2026-12-28, plan author.

- Decision: A session proposes each verdict of a sample and the operator rules. A sample row counts as right only when the operator's column says `right`. The reader is promoted to part two as it stands when at least 86 of the 90 rows of the year stratum are right; below that, part two opens with a milestone that mends the reader and draws a fresh sample from tuning meetings.
  Rationale: The diagnosis's sample was read by Claude and, as its README says, not by the operator; a figure the bar is held to needs the operator's eye. 86 of 90 is 95.6%, the per-method bar. Put to the operator as open question 2.
  Date/Author: 2026-12-28, plan author.

- Decision: A meeting whose stored votes are word for word another day's (`D263`) is listed as `shares its minutes`, both meetings of the pair, and is left out of every sample and counted apart.
  Rationale: Two of the five pairs `D263` names lie in the pilot's years: clips 953 (2016-04-19) and 952 (2016-04-12), 21 votes, and clips 454 (2010-03-30) and 453 (2010-03-23), 18 votes. Nobody has read which meeting of either pair holds the wrong minutes, and a link from a vote of the wrong day to an item of this day's agenda cannot be judged. Put to the operator as open question 1.
  Date/Author: 2026-12-28, plan author.

- Decision: The city's documents, the snapshot and every output file are kept in `/home/thinkdarrell/docket-pub-runs/vote-pilot/`, outside the repository; the research record holds the listings and the sample files, not the documents.
  Rationale: Step 1 kept its run files beside it in `/home/thinkdarrell/docket-pub-runs/heading-links/`. A worktree is removed when its plan closes, and part two and steps 2 and 3 need the same PDFs; the main checkout's `data/` caches belong to two runbooks in flight whose listings are compared by `diff`.
  Date/Author: 2026-12-28, plan author.

- Decision: Decision numbers, debt ids and a migration number, should one be needed, are not fixed here. The session that needs one takes the lowest number above every one spent on `origin/main` and on any open pull request at that moment (`D70`). No migration is planned.
  Rationale: `skills/plan-author/SKILL.md`, step 6: a number written at authoring goes stale while other work merges.
  Date/Author: 2026-12-28, plan author.

- Decision: `D258` (Birmingham's `result` is read by count where the clerk declares otherwise), whose trigger is "the next plan that reads a declaration from Birmingham's minutes", is tripped by M4 and re-deferred to step 3's plan. M7 writes a dated sentence on the row with the count M5 finds.
  Rationale: This plan reads the declaration and writes no vote, so it cannot pay the row; it can say how large it is.
  Date/Author: 2026-12-28, plan author.

- Decision (M1 session): the starting `./tools/verify` was run, not read from the plan.
  Rationale: `skills/plan-execute/SKILL.md` lets a session read the run from the plan only when `git diff --stat <the commit of the passing run> HEAD -- . ':(exclude)plans'` prints nothing. `git status --short` printed nothing, but `git diff --stat 0588cf9 HEAD -- . ':(exclude)plans'` printed two files, `docs/research/2026-12-28-vote-linking-pilot/counts-p1-p5.sql` and `counts-p1-p5.txt` (98 insertions), and this worktree's `venv/` was built after that run and had never run the check. The run, at `f71b0a1` before any edit: `5370 passed, 5 skipped, 4 xfailed`, `1233 passed`, `verify: all 7 checks passed in 116s.`, exit 0.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `create_copy` takes the copy's name (`name`, default `docket_pilot_votes`; `--name` on the command line), and every name must match `docket_pilot_[a-z0-9_]+`.
  Rationale: the plan has the tests create a target named `docket_pilot_t_<the test database's name>`, and a command that could make only `docket_pilot_votes` could not be tested without making the operator's copy. The pattern is checked before anything connects, and again inside `_drop_database`, the one place this module drops a database; it also keeps the name safe to write into `CREATE DATABASE`. The directing session's line does not give `--name`.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): the service opens its connections with its own `_connect(dsn)`, not with `docket.db.db`.
  Rationale: `docket.db` binds the one address `docket.config` read at import. This service reaches three databases: the source (`DATABASE_URL`, read from `docket.config` at the time of the call), the server's `postgres` database, and the copy, which a file names. `load`, `url` and `meetings` never read `DATABASE_URL`, so a shell line that forgot to set it cannot send them to the developer's `docket_db`.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `load` empties the copy's eight tables, and what points at them, before it loads (`TRUNCATE ... CASCADE` inside the load's transaction), and prints `cleared: <table> rows=<n> (rows the migrations seeded)` for each that held a row.
  Rationale: the plan's test of an empty copy is that `meetings` holds no row, because a database the migration runner built is not otherwise empty: it holds the four cities and 32 council members the migrations seed (Surprises), and production's Birmingham row would meet the seeded one on `slug`. The copy holds one city afterwards, which the plan's Concrete Steps assume ("The copy holds one city, so the statement names none"). Deleting only the seeded Birmingham lost to this: the other three cities' rows are of no use to the pilot and their ids could meet production's.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `load` reads each file into a temporary table and inserts from there, with the table's own triggers off; a foreign-key column that may be NULL and points at a row the export does not hold is set NULL on that row and printed, like a column that points at a table the export does not carry.
  Rationale: the plan asks for the columns that point outside the export to be set NULL, which a COPY straight into the table cannot do before the foreign key is checked. The second rule covers `member_votes.council_member_id`, the one such column among the eight tables: a member row that names a council member of another city would otherwise fail the whole load on the directing session's first try, and the member row's own `member_name` and `position` are what the pilot reads. The triggers are off because two of them write over exported columns (Surprises), and the plan's acceptance is the same rows, value for value. A column that may not be NULL and points outside the export is refused by name; there is none today.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `load`, `url` and `meetings` refuse a `database-url` whose server is not this machine, as `create` does, and before they connect.
  Rationale: the plan gives them the name test alone. `create` writes the file and has already refused another machine, so the test changes nothing for a file `create` wrote; it closes the case of a file written by hand that names a database called `docket_pilot_*` somewhere else. The rule is one function, `_is_local`: every host of the address is `localhost`, `127.0.0.1`, `::1` or a socket path; with no host in the address the host is `PGHOST`'s; an address that names a service-file entry, or a shell with `PGSERVICE` set, is not local.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): a refusal is one line on standard error beginning `refused: `, exit 3, for every command; a failed export that is not a refusal or an unknown city prints `export failed: <the error's class>; what the error said is withheld, so that the address of the database read is never printed` and exits 1.
  Rationale: the plan gives exit statuses 0, 2 and 3 and says of `url` that the reason goes to standard error; one channel for every refusal keeps standard output for what a shell line captures. The message of a failed connection holds the host, the port and the user (`connection to server at "<host>" (<address>), port <n> failed: FATAL: password authentication failed for user "<user>"`), so the export's catch-all prints the class and nothing the error said. Exit 1 is the fourth status, for a failure that is neither a usage error nor a refusal.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): a meeting with no `external_id` has no class. `meetings` prints its clip and its class as `-`, counts it in its year's `meetings` and in none of the three classes, and ends that year's line ` no clip id=<n>`.
  Rationale: the class is a function of the clip id and the plan gives it to "every meeting of the three years", but `meetings.external_id` may be NULL and count P1 found 107 committee meetings of 2022 that are not archived. Such a meeting holds no vote and no item (P1), so no sample can draw from it; a class invented for it would be a number the three classes do not add up to without saying why.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): the export sets six output settings for its transaction (`client_encoding`, `datestyle`, `intervalstyle`, `timezone`, `extra_float_digits`, `bytea_output`), each with `SET LOCAL`, and the load sets the same; `create_copy` returns the database's name, not its address; the manifest's keys are `exported_at` (the source server's time at the start of the export's transaction, UTC), `source_database` (what `current_database()` gives), `server_version`, `highest_migration`, `slug`, `years`, `links_left_out` and `tables`.
  Rationale: COPY's text keeps every type exactly only when both ends write and read a date, a time and a float the same way, and a role or a database can carry its own `datestyle` or `timezone`. `SET LOCAL` is not a write and a read-only transaction allows it. The name is returned because the address holds this machine's password and nothing that calls `create_copy` needs it; the file `database-url` is written for its owner alone (mode 0600). The source's name comes from the server and never from `DATABASE_URL`, so no part of the address is in the manifest.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `export` and `create` refuse an empty `DATABASE_URL` before they connect.
  Rationale: the directing session's export line takes the address from a pipeline (`railway variables ... | grep ... | cut ...`). When that pipeline prints nothing the variable is set and empty, `docket.config` keeps the empty value (python-dotenv does not write over a variable that is set), and libpq, given an empty address, picks a database from the shell's own settings. Nothing would be written, but the export would be of the wrong database or fail for a reason that says nothing. A variable that is not set at all still falls back to `.env`, the developer's `docket_db`: the export's last line names the database it read (`exported: 8 tables from <name>`), and the directing session reads that name before it loads (production's is not `docket_db`).
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session), correcting the entry above on the output settings: the export and the load set three, not six: `client_encoding`, `timezone` and `extra_float_digits`.
  Rationale: the removal check holds every rule to a test, and three of the six could not be given one. `datestyle` cannot differ: psycopg2 sets it to ISO on every connection it opens (Surprises). `intervalstyle` and `bytea_output` shape columns of types none of the eight tables has. The three kept are each pinned by `test_export_writes_the_same_bytes_whatever_the_settings_of_the_session` (a shell with `PGTZ=Asia/Tokyo`, `PGCLIENTENCODING=LATIN9` and `extra_float_digits=0` gives the same bytes) and, for the load, by `test_load_reads_the_files_as_utf8_whatever_the_client_encoding_of_the_shell`.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `copy_url` and `list_meetings` declare no transaction mode.
  Rationale: each makes SELECTs only (two and one), on the copy, and a declaration that no test can tell from its absence is a claim the code does not need. They run in a session that may not write (`test_url_and_meetings_run_in_a_session_that_may_not_write`). The export, which is pointed at production, is the one command whose declaration is the safety property, and it is pinned twice.
  Date/Author: 2026-12-28, M1 session.

- Decision (M1 session): `load` names every table its truncate emptied, not the eight alone: it counts the rows of every table of the public schema before and after the TRUNCATE ... CASCADE and prints `cleared: <table> rows=<n> (rows the migrations seeded)` for each whose count changed, in the order of their names.
  Rationale: the cascade reaches every table that points at the eight. On a database the migration runner has just built that is three more tables that hold rows, `districts` (20), `mayoral_terms` (2) and `priority_badges_config` (4), and a listing that named only `municipalities` and `council_members` would have left a later session to find the other three empty with nothing to say why. `outlets` and `priority_badge_templates` point at none of the eight and keep their rows. M2 runs on a copy in which Birmingham has no district, no mayoral term and no badge configuration (see the note under Concrete Steps).
  Date/Author: 2026-12-28, M1 session.

- Decision (M2 session): the starting `./tools/verify` was not run; it is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs. The plan holds M1's closing run at `ceaa987` (all 7 checks, 5,420 and 1,233). At HEAD `6b065f5`, `git status --short` printed nothing and `git diff --stat ceaa987 HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): every command that reads or writes the copy was run from a script file that first sources `guard.sh`, the plan's guard lines with one line more (`unset DATABASE_URL` before the address is taken), and the commands that only read were run with `PGOPTIONS='-c default_transaction_read_only=on'` set again after the guard. The script files are `$RUN/m2-scripts/`, copied to `docs/research/2026-12-28-vote-linking-pilot/m2-scripts/`.
  Rationale: the guard lines end `unset PGOPTIONS`, which the two writing commands of the hide and the agenda apply need. A check, a listing, a dry run and this session's own counting scripts need no write, and a session that may not write cannot write by mistake; step 1's runbook runs the same commands the same way. Each script prints `guard passed: docket_pilot_votes`, the name the server gives, before anything else.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): two dumps of the copy were taken with `pg_dump -Fc`, `$RUN/out/copy-before-m2.dump` before the first write and `$RUN/out/copy-after-hide.dump` after the hide and before the agenda text.
  Rationale: the plan discourages a second export during the pilot, so the copy as loaded is worth keeping whole; `pg_restore --clean` of the first into `docket_pilot_votes` brings back the state the directing session loaded, and of the second the state M2's agenda apply started from. Their sha256 begin `9ef01dd9` and `3f6deebe`. The hide's own undo is its two save files, and the agenda apply's is the dry run's `--out` files (Surprises).
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): for 2016, whose dry run stopped, nothing more was run and no rule was changed; the session did not run `apply` for the year to see it refuse.
  Rationale: the author's decision above ("When a year's dry run stops ... nothing is written for that year"), and Plan of Work M2 ("For a year that exits 4, nothing more is run"). The copy's 3,310 items of 2016 that are not headings keep the player's text, cut at about 255 characters, with no description, and 123 of the year's titles keep their mis-decoded signs. Whether 2016 is mended before part two (by decoding the stored titles on the copy, which would bring the year under the stop) is the directing session's, as that decision says.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): the reading sorted all 170 unmatched rows of the tuning meetings by cause with a script and read by eye the first twenty of each outcome and year (117 rows) and every row of the smaller causes; the held meetings' rows were counted and never listed.
  Rationale: the plan asks for the first twenty rows of each outcome and what they are. Twenty rows of 2016's `not_in_pdf` are all addenda and say nothing of the other 37, and a count by cause over every tuning row is what step 2's plan needs. The discipline: `m2-scripts/06-figures.py` takes the clip from the head of each meeting line of a plan file, computes `meeting_class`, and writes only the tuning meetings' unmatched rows to `$RUN/out/unmatched-tuning-<year>.jsonl`; every later script reads those three files, and the one that opens an agenda text asserts the clip's class first. Counts over all meetings (titles lengthened, mis-decoded titles, PDF items no row names) are printed as numbers alone. No held file exists yet; the plan files hold every meeting, and part two and later sessions must filter them the same way.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): beside the files the plan names, the research directory holds `hide-on-the-copy.txt` (the hide's six commands), `agenda-apply-<year>-second.txt` (the second apply of each written year), `m2-figures.txt` (the counting scripts' output) and `m2-scripts/`; the plan files, the save files, the applied files and the dumps stay under `$RUN/out/`.
  Rationale: each figure of the README's section "The item side" is beside the file it was read from, as the acceptance asks, and a figure that came from a script of this session needs the script to be checked. The larger files (4 MB each plan file) are not the repository's.
  Date/Author: 2026-12-28, M2 session.

- Decision (M2 session): no removals file is committed for M2.
  Rationale: the milestone adds no code and changes no behaviour; `git diff --stat` over it shows no file under `src/`, `scripts/` or `tests/`. There is no rule to take out.
  Date/Author: 2026-12-28, M2 session.

- Decision (the directing session, after M2, under the operator's standing instruction of 2026-12-27 to continue unless there is a major issue; not typed by the operator): M3's scope gains two things, done before its own work, so that the pilot's third year has full item text. First, `src/docket/services/agenda_text.py` compares a stored title with the agenda's text after mending text that was decoded as Windows-1252 where it was UTF-8 (the signs `â€œ`, `â€`, `â€™`, `Â§` and their kind): a pure function with its own tests, committed failing first; a title that holds no such sign is compared exactly as before, and the function changes no stored value by itself (what the apply writes is the agenda's text, as now). Second, the M3 session runs 2016's dry run again on the copy and, if it no longer stops, its apply, with the lines M2 ran for the other two years, taking a dump of the copy first, and records the figures beside M2's.
  Rationale: M2 found that 42 of 2016's 183 unmatched rows agree with the PDF once decoded and that without them the share is 4.26%, under the 5% stop; production holds 449 such titles in 2014 to 2018 (Surprises), so step 2 needs the same mend and the pilot is where to test it. Leaving 2016 without text would make the item file's and part two's figures for a third of the pilot's votes worthless. If the dry run of 2016 still stops after the mend, the session records the figures, writes nothing for 2016, and goes on with M3's own work; it does not raise the stop.
  Date: 2026-12-28

- Decision (M3 session): the starting `./tools/verify` was not run; it is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs. The plan holds M2's closing run at `98ce5b1` (all 7 checks, 5,420 and 1,233). At HEAD `c72ad8e`, `git status --short` printed nothing and `git diff --stat 98ce5b1 HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): the mend is `mend_misdecoded(text: str) -> str` in `src/docket/analysis/agenda_match.py`, beside the comparison it serves, and not in `src/docket/services/agenda_text.py`, which the directing session's entry names.
  Rationale: the service compares nothing itself: `plan_window` calls `match_rows`, and the comparison of a stored title with the agenda's text is `_compare` in the analysis module (with `_is_bare`, `_agreement_offset` and `first_difference`, which read the stored text the same way). Mending the rows in the service before `match_rows` would have had `new_values` keep a mended prefix where the rule is that the stored title is kept byte for byte up to the point of agreement, and the guard of the apply compares the old title as it is stored. In the analysis module the stored text is mended only on its way into the comparison, and every offset the comparison gives is an offset in the title as it is stored. The cost is named under Surprises: the daily Granicus adapter calls the same `match_rows`.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): what `mend_misdecoded` takes for mis-decoded text, since the repository has no `ftfy` and none is added. A sign is one of the letters `Â` to `ß` followed by one character, or `à` to `ï` followed by two, where each following character is one a Windows-1252 reading gives for a byte from 0x80 to 0xBF (the five bytes that code page leaves undefined count as the control character of the same number, which is how the copy's `â€` and U+009D came to be), the bytes are well-formed UTF-8, and the character they spell is one Windows-1252 can itself give for a byte from 0x80 up or one of the General Punctuation block (U+2000 to U+206F). Everything else is left as it is. The text is read again until nothing changes, for text mis-decoded twice, and a later reading takes a sign only when every character of it was given by the reading before. At the very end of the text, `â` and one following character that begin such a sign are left out (the player cut the title inside the sign); a lone letter at the end is kept.
  Rationale: each clause is what keeps a correctly stored character from becoming another. A real `â` or `Â` is followed by a letter or a space, never by a byte from 0x80 to 0xBF (`Châteaux`, `PÂTÉ`). The limit on what the bytes may spell keeps `Café”…` (bytes E9 94 85, a Chinese character in UTF-8) and `CAFÉ”` as they are, and still reads every sign counted on the copy: `â€“` 57, `â€œ` 32, `â€` with U+009D 29, `Â§` 27, `â€™` 18, `Â¼` 4, `Ã©` 4, `Â` with a no-break space 1, `Â®` 1 (`$RUN/out/m3-01-signs.txt`). The rule on later readings keeps a real `Ã` beside a mis-decoded no-break space from being read as `à`. What it cannot tell: a correctly stored `Â` or `Ã` directly followed by a Latin-1 symbol or a typographic mark (`Â»`), which no agenda of the three years holds.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): the details of the item file the plan leaves open. (1) The held file, `items-held.jsonl`, takes the items of `held_out` and of `reserve` meetings; each line says which in `class`. (2) Every archived meeting of the window is read, whatever its type, since a class is a function of the clip id alone. (3) `printed_number` is a string, the marker's number, or the row's `item_number` when it has no marker (null when that is null); `marker` is the marker's text as `leading_marker` gives it, or null. (4) `position` counts from 1 among the meeting's items that are not headings, in the order of the printed number read as an integer, then the item's id; a row whose number is not all digits, or that has none, comes after the numbered ones, by id. (5) The lines of a file are in the order of the meeting's date, the meeting's id and the position, so a second run writes the same bytes. (6) The lines printed after each year's first are `<year>: section <heading>=<n>` for each heading seen, in the order of the headings' names, then `<year>: no section=<n>` and `<year>: meetings with no agenda text=<n>`; the last counts archived meetings that hold at least one item that is not a heading and have no `<clip>.txt` in the cache. `items=<n>` is the items that are not headings, and both shares are of that number. After the years the script prints `wrote: <file> items=<n>` for each of the two files. (7) `list_items` returns `{"tuning": [...], "held": [...], "years": {<year>: {"items", "headings", "full_text", "with_section", "consent", "sections", "meetings_no_text"}}}` and writes no file; the script writes the two files, each whole (a second run replaces them), and exits 2 for an unknown city. (8) The JSON is written with its characters as they are (`ensure_ascii=False`), one object a line.
  Rationale: the plan gives the fields and the first printed line and leaves these to the session. The held file is one file because the plan names two files, tuning and held, and defines the held meetings as both classes; part two reads `class` to keep the reserve unspent. Reading every archived meeting costs nothing on the copy (the one archived meeting that is not a council meeting holds no item) and leaves no item of the window in neither file. The order by printed number is the agenda's order, which part two takes as its tie-break; a player row's `item_number` is its place in the player's list and is not used.
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): the mend reaches every place the stored title is read for the comparison, four functions of `agenda_match.py`: `_compare`, `_is_bare` (a marker followed only by a mis-decoded dash is a bare marker), `_agreement_offset` (a mis-decoded opening quotation mark is not kept in front of the agenda's) and `first_difference` (the place two texts differ, in the dry run's `--out` file, is the first real difference and not the first sign). The agenda's own text is never mended. `src/docket/services/agenda_text.py`, `scripts/match_agenda_text.py` and the stop rule are not edited.
  Rationale: the four read one stored text and must read it one way, or a row would be matched at an offset another function computes differently. A matched row keeps its stored title byte for byte up to the point of agreement, as before, so a sign inside a clerk's note on the marker's line would be kept as stored; on the copy no row with full text holds one after the apply (Surprises).
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): 2016's second dry run and apply keep M2's files. The new listing is `agenda-dry-run-2016-with-the-mend.txt` beside M2's `agenda-dry-run-2016.txt`, the new plan file `$RUN/out/agenda-plan-2016-with-the-mend.jsonl` beside M2's; the apply's files take the names M2 used for the other two years (`agenda-apply-2016.txt`, `agenda-apply-2016-second.txt`, `$RUN/out/agenda-applied-2016.jsonl`), which did not exist. `$RUN/out/unmatched-tuning-2016.jsonl` and `unmatched-reading.md` are M2's and describe the 183 rows unmatched before the mend; they were not made again.
  Rationale: M2's files are the evidence of the stop and are what this run is read beside. The reading of unmatched rows is M2's work and the 141 rows left are a subset of the 183 it sorted (the 42 that agree once decoded are the ones that left).
  Date/Author: 2026-12-28, M3 session.

- Decision (M3 session): `docs/specs/item-text.md` is not edited in M3. M7, which this plan gives the specs, adds the mend of mis-decoded stored titles to that file beside `item_sections`, and says there that the daily Granicus adapter shares the comparison.
  Rationale: the plan puts every spec change in M7, and until then the module's own docstring states the rule. Named here so that M7's session finds it: the plan's M7 text was written before the mend existed and lists only `item_sections` for that file.
  Date/Author: 2026-12-28, M3 session.

- Decision (the directing session, after M3, under the operator's standing instruction to continue; not typed by the operator): the mend stays where M3 put it, in the comparison the daily Granicus adapter shares, and is not confined to the backfill.
  Rationale: M3 found that `src/docket/adapters/granicus.py` calls the same `match_rows`, so a player row whose title holds a mis-decoding sign would now match its agenda where it did not. That is the wanted outcome on the daily path too, a title with no sign is compared exactly as before, and the adapter's tests pass unchanged. It is a change to what the daily path does once this branch merges, so it is named in the pull request for the operator to refuse.
  Date: 2026-12-28

- Decision (M4 session): the starting `./tools/verify` was not run; it is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs. The plan holds M3's closing run at `1281325` (all 7 checks, 5,476 and 1,233). At HEAD `7ec11c5`, `git status --short` printed nothing and `git diff --stat 1281325 HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): `VotePassage` holds four fields the plan's sketch does not: `span_start` (where the vote's own stretch begins, the end of the declaration of the vote before), `declared_end` (where it ends: the end of the vote's own declaration, or of its tally when none was read), `introductions` (how many introduction lines the span holds) and `unread_tallies` (how many `Ayes:` labels stand inside the span). `start`, `end` and `text` are as the plan gives them: the passage runs from its introduction line (or from `span_start`) to the vote's `tally_start`.
  Rationale: the later steps need the vote's own stretch whole, from the end of the vote before to the end of this vote's declaration, which stands after the `Nays:` line; `minutes[span_start:declared_end]` is that stretch, and `text` stays the part before the tally, which the number, the caption and the motion are read from and which M5 writes apart from the declaration. The stretches tile the minutes: each vote's `span_start` is the `declared_end` of the vote before (a test asserts it on the three fixtures). `introductions` is what `read` and M5 count as "two or more introductions". `unread_tallies` is there because a fixture shows the case (Surprises: clip 985): a passage that holds a tally `parse_minutes` did not read holds another vote's words, and a reader of the passage must be able to tell; the reader does not cut the span at such a label, because the unread tally may be the first vote of a pair, whose span holds the document's introduction.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): a declaration with no full stop ends with its line. Beside the plan's ending (a full stop that white space or the end follows, the stop of `No.` excepted), the sentence ends at the end of a line whose last word is `adopted`, `granted`, `carried`, `denied`, `failed` or `lost` when the next line begins with a capital letter. `declared_end` is then the end of that word.
  Rationale: the minutes of clip 1602 print `declared the\nordinance adopted\nCouncilmember Tate absented herself.`; the plan's rule reads `the ordinance adopted Councilmember Tate absented herself` and the plan has the test state it "as it is". The presiding officer declared the ordinance adopted and nothing about Councilmember Tate, so the reader gives `the ordinance adopted` (Surprises). A line that ends with the result and goes on in small letters (`adopted\nas amended.`) is not ended there, and a line that ends with another word is not; both are tested. The result words are matched in small letters only.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): the details of the motion and the caption the plan leaves open, and two it gets wrong on the fixtures. The motion: the words looked for are `made a motion`, `made a substitute motion` and the word `moved`, in the passage's last 1,500 characters; the sentence begins after the last full stop followed by white space before those words, looked for in the whole passage; the text is single-spaced, then cut at 600 characters and a space at the cut dropped; when the sentence from its start to the motion's words is longer than 600 characters single-spaced, the text begins at the start of the line that holds the words. The caption: its end is looked for from the heading line (from the end of the introduction line with none); the full stop of an initial (one capital letter after white space, `Jeffrey V.`) does not end it; the text is single-spaced, then cut at 400 characters; a document with nothing after its introduction line has none.
  Rationale: clip 985, vote 3: `Councilmember Abbott moved its adoption which motion was seconded by Councilmember Hoyt. Whereupon Councilmember Hoyt made a substitute motion to refer the ordinance to the Committee of the Whole`. The plan's pattern does not know `made a substitute motion`, so it took Abbott's `moved`, whose sentence begins at the passage's start, and the cut at 600 characters then left out the motion that was voted on. Over the 18 clips the plan names, 7 of the 259 motions read by the plan's rule held neither `moved` nor `made a motion` after the cut (counted, not read); with the two mends none does. Clip 1602, vote 10: the caption by the plan's rule is `RESOLUTION NO. 1863-22 BE IT RESOLVED by the Council of the City of Birmingham, Alabama that Jeffrey V.`, cut at an initial that ends a line.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): page stamps are found on whole lines of the minutes, once, and left out of every stretch that is read; a stretch is never searched for stamps by itself. The reader keeps, for each stretch, where its kept pieces lie in the minutes, so `start` and `declared_end` are offsets in the minutes though the text they were found in has no stamp.
  Rationale: the plan removes stamp lines "from any stretch of text before that stretch is read". A stretch can begin or end inside a line (the 400 characters after a tally end where they end), and the pattern applied to the stretch would take the cut-off piece of a line for a whole line.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): what `opens_document`, `number` and `caption` say of a vote whose role is not an adoption. They describe the document the vote's passage opens, whatever the vote decided. A `procedural` vote has unit -1 by the plan's rule even when its span holds an introduction line; it is then still the nearest earlier vote that opened a document, so the vote that follows and opens nothing takes its index, and reaches the document's number and caption through it. A vote with no declaration read (`unknown`) keeps its number, its caption, its motion and its unit: only the fields that were not read say so.
  Rationale: the plan's rules give this as written (the unit rule names "the nearest earlier vote of the text that opened a document" and does not except a procedural one); it is stated because the unit of one vote may be a vote whose own unit is -1, which M5's `unit_vote_id` and part two's "linked as one" must expect. The alternative, to give a procedural vote no number, would leave the adoption after a recess with no way to its document.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): the details of `read` the plan leaves open. It reads the files named `minutes-<digits>.txt`, in the order of their numbers; a clip named whose file is not there is a ValueError of the service and exit 2 of the script, with nothing printed on standard output. `first and last heading differ` counts the votes with a number whose passage's last heading line prints another number (the consent agenda's vote, which has no number, is not counted): the votes for which `own_number`, the last heading, is not the first. After the plan's six lines it prints four more: `units=<n> with more than one vote=<n>` (a unit is a document some vote names as its unit), `unanimous consent declared failed though its count passes=<n>`, `a tally inside the passage that was not read=<n>`, and `passage chars under 600=<n> 600 to 1499=<n> 1500 to 4999=<n> 5000 and over=<n> median=<n>` (the bands of M5's line; the median is the lower of two middle values). `read_texts` returns the totals as a dict (Interfaces) and no vote's reading, so `read` may be run over the texts of held meetings.
  Rationale: the four lines are the figures the directing session asked of this milestone (how many units hold more than one vote, how long passages are, how many unanimous-consent motions were declared failed against their count), and each is a count; M5 prints the same bands for the stored votes.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): `vote_passage.py` imports `_HEADING_RE`, a private name of `src/docket/analysis/vote_resolution_extractor.py`, to find where the first heading line stands (the caption begins there); `heading_numbers` gives the numbers and not their place. Nothing of that module is edited.
  Rationale: a second copy of the heading pattern would be a second rule for what a heading line is, and `D255`'s later edit would have to find both.
  Date/Author: 2026-12-28, M4 session.

- Decision (M4 session): the research directory gains `m4-figures.txt` and `m4-scripts/01-read.sh`, and its README a short section "The passage reader (M4)". The script is kept in the repository only and writes nothing under `$RUN`; it reads `$RUN/out/meetings.txt` for each meeting's class and `$RUN/minutes` for the texts, and needs no database and no guard lines.
  Rationale: M2 and M3 kept the script that printed each figure beside the figure. This session works inside the worktree and only reads the run directory. `read` prints totals alone, so running it over the held meetings' texts reads no row of them; the script passes each class's clips to it apart so that the tuning figures stand alone.
  Date/Author: 2026-12-28, M4 session.

- Decision (M5 session): the starting `./tools/verify` was not run; it is read from this plan.
  Rationale: `skills/plan-execute/SKILL.md` allows it when the plan names the commit of a passing run and nothing but the plan differs. The plan holds M4's closing run at `759544d` (all 7 checks, 5,573 and 1,233). At HEAD `0addab6`, `git status --short` printed nothing and `git diff --stat 759544d HEAD -- . ':(exclude)plans'` printed nothing. The closing run is made.
  Date/Author: 2026-12-28, M5 session.

- Decision (M5 session): the details of `passages` the plan leaves open. (1) A meeting's state is asked in this order: no minutes link, no cached text, shares its minutes, read; `meetings` counts the archived meetings of the window that hold a minutes vote, and `video votes` the video votes of every archived meeting of the window. (2) A meeting shares its minutes when one of its minutes votes holds, word for word, the stored text of a minutes vote of any meeting of the city of another date, in the window or not, named by `--clip` or not, archived or not: the statement of count P5, asked for the meetings read. Two clips of one day, another city's meeting and a video vote make no twin. The line names the first such meeting in the order of the dates. (3) `paired twice` is two or more stored votes on one printed vote; none of them is read, none has a line in either file, and the printed vote is not `printed and not stored`. (4) A line holds, beside the plan's fields, the stored `abstentions`, the four fields M4 added to `VotePassage`, `tally` (the minutes from the vote's `Ayes:` label to the end of its tally) and `after_tally` (the minutes' next 400 characters as they stand, page stamps and all: the reach in which the reader looks for the declaration, so that a person can rule on a declaration the reader did not read). The keys are in the order of the service's docstring. A consent agenda's passage longer than 6,000 characters is its first 3,000, a line `[...]`, and its last 3,000; `passage_chars` is the whole length. `unit_vote_id` is the vote's own id when it opened its document, the id of the stored vote paired once with the opener otherwise, and null when the unit is -1, when no stored vote is paired with the opener, or when the opener is paired twice. (5) The lines of a file are in the order of the meeting's date, the meeting's id and the vote's place in the minutes, so a second run writes the same bytes. (6) The declared result is compared with the stored `result` only when one was read (`same as stored` and `differs` add up to `declared result`). The number read is compared with the stored `resolution_number` as the two strings stand: `the same`, `differs`, `stored and not read`, `read and not stored`, and a fifth count the plan's line does not have, `neither`, so that the five add up to the paired; `first and last heading differ` follows a bar because it is not one of them. (7) `bytes` counts, over the paired votes, the UTF-8 bytes of the stored `raw_text` and of the passages as written. (8) Three lines are printed for each year that the plan does not give: `not read:` (the votes not read by reason), `a unit that is a stored vote=<n> unanimous consent declared failed though its count passes=<n> a tally inside the passage that was not read=<n>`, and `shares:` (the three percentages of the promotion rule). The totals are labelled `all`. (9) After the totals come the lists, each of tuning meetings only: `result differs:`, `not found in the minutes: vote <id> <date> clip <clip>`, `paired twice: vote <id> <date> clip <clip>`, `shares its minutes: <date> clip <clip> with clip <N> votes=<n>`; then one line, `held meetings, counted and not listed: result differs=<n> not found in the minutes=<n> paired twice=<n> meetings that share their minutes=<n>`; then `wrote: <file> votes=<n>` twice. (10) `plan_passages` returns `{"tuning", "held", "years", "all", "listed", "held_counts", "shares"}` and writes no file; the script writes the two files, each whole, and exits 2 for an unknown city.
  Rationale: the plan gives the fields, the nine lines and the pairing and leaves these to the session. The twin is asked over the whole city because a meeting's minutes are no more its own for the other meeting standing outside the window. `after_tally` and `tally` are there because M6 rules "from the minutes' words" and the sheet is built from the file alone; without them a row whose declaration was not read could not be ruled on from the sheet. `neither` and the `not read:` line make each identity one a reader can add up from the printed line. The lists name tuning meetings only because the held-out discipline lets a session count over held meetings and never read a row of one; the plan gives that rule for `result differs` and the session applies it to every list.
  Date/Author: 2026-12-28, M5 session.

- Decision (M5 session): the details of `sample-passages` the plan leaves open. (1) Every line given must be a tuning meeting's: a line of another class is a ValueError of the service and exit 2 of the script, with nothing written, so the held file cannot be sampled by a mistyped path. (2) The strata are named by the year (`2010`, `2016`, `2022`) and `rare`; the rows stand in the order of the years, then `rare`, and inside a stratum in the order of the minutes (the meeting's date, its id, the vote's place), so that a reader meets a meeting's votes together; `n` counts from 1. (3) A declared result that was not read makes no vote rare: `differs` is a result read that is not the stored one. (4) In the TSV a field not read is an empty cell and `opens_document` is `yes` or `no`. (5) The sheet gives, for each `n`: the minutes' address; one line with the role, the declared result, the stored result with its count, the number, whether the vote opens a document, and the unit (`its own`, `none`, `none of the stored votes`, or the unit's vote id with the number and the caption read for it, taken from that vote's line of the file, a clip left out of the sample included); the passage, whole under 1,600 characters, else its first and last 800 with a line `[...]` between, each line indented four spaces; the tally; the minutes' 400 characters after the tally; the declaration, the motion and the caption as read, or `none read`. (6) `sample_passages` returns the rows, each the sixteen columns and beside them `passage` (the line) and `unit_passage` (the unit's line, when it is another vote of the file); the script writes the two files and prints counts only: the lines, how many the eight clips took, the population, and each stratum's size.
  Rationale: the plan gives the population, the two strata and the columns. The order by the minutes costs nothing (the draw is by md5 and the order is only how the drawn rows are laid out) and saves the reader of 120 rows from jumping between meetings. The unit's number and caption are on the sheet because whether a unit is right cannot be told from the vote's own passage when that passage opens nothing. The script prints no row, so that the session that draws the sample does not read it.
  Date/Author: 2026-12-28, M5 session.

## Outcomes & Retrospective

As authored on 2026-12-28 (UTC), nothing has been executed and there is no outcome to report. The closing milestone writes here what was found against the Purpose. The plan stays under `plans/active/` after M7; the move to `plans/completed/` and the closing retrospective are the retro's.

## Context and Orientation

### The system in one paragraph

docket.pub is a Python 3.10, Flask and PostgreSQL application (`AGENTS.md`). A worker ingests Birmingham's meetings from the city's Granicus site every day and files votes under items with `match_all_unmatched` in `src/docket/analysis/vote_matcher.py`. An operator runs one-off scripts under `scripts/` from a laptop against production; each script is a thin command line over a function in `src/docket/services/`, which owns the transaction. Production is a Railway database of 440 MB on a 1 GB volume. The operator's machine is the Legion, a Windows desktop whose WSL terminal holds the main checkout `/home/thinkdarrell/docket-pub` and a local PostgreSQL server. Production writes and deploys are the operator's.

### The terms this plan uses

A vote is a row of `votes`. A minutes vote has `source = 'minutes_text'`; every Birmingham minutes vote has `minutes_reader` NULL. A video vote has `source = 'video_ocr'`. An item is a row of `agenda_items`. A link is a row of `vote_agenda_items`; it is active when `is_active` is true, and pages read only active links.

A clip is an archived meeting, one whose `external_id` is all digits; the digits are the city's Granicus clip id. The agenda of clip N is served at `https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=N` and its minutes at `MinutesViewer.php` with the same query; `meetings.agenda_url` and `meetings.minutes_url` hold those addresses.

A heading is an item with no leading marker and no description (`is_heading` in `src/docket/analysis/agenda_match.py`): `ROLL CALL`. A leading marker is the clerk's item label at the start of a stored title, such as `CONSENT ITEM 13.` (`leading_marker` in the same module). A player row is an item that came from the video player's list: a marker, text cut at about 255 characters, no description. A PDF row came from the agenda PDF: a description and the printed number.

A tally is the `Ayes:` line and the `Nays:` line of one roll call as the minutes print it. The minutes reader is `parse_minutes` in `src/docket/analysis/minutes_parser.py`; it returns one `ParsedVote` per tally with four offsets into the text: `block_start` (the phrase "upon the roll being called" or "the vote was as follows" before the label, or the label), `tally_start` and `tally_end` (the `Ayes:` label), and `block_end` (the end of the last line read). `votes.raw_text` is the 1,500 characters before the block, the block, and 200 characters after it.

A unanimous-consent pair is two roll calls on one document: a motion "that unanimous consent be granted to adopt said resolution", then, after the presiding officer declares that motion adopted, the motion "that said resolution be adopted". Birmingham's minutes record both.

A passage, in this plan, is the stretch of the minutes that belongs to one vote: from where its document is introduced, or from the end of the declaration of the vote before when no document is introduced, to its own `Ayes:` label. A page stamp is a line the minutes print at each page break, the date and the page number in either order: `AUG 24 2010 233`, `234 AUG 24 2010`, `APR 12, 2016 39`.

The copy is the local database `docket_pilot_votes`. The run directory, written `$RUN` below, is `/home/thinkdarrell/docket-pub-runs/vote-pilot`. A meeting's class is `held_out`, `reserve` or `tuning` (Decision Log). The held meetings are those of the first two classes.

The directing session is the interactive session, working at the operator's word, that starts each milestone session and takes the steps a milestone session may not: a read of production, a request to the city. A milestone session reaches neither.

### The effort, and what is already agreed

Read `docs/research/2026-12-27-unlinked-votes-diagnosis/README.md` and `plan-outline.md` for the findings and the six steps; they are not restated here beyond what a milestone needs. Step 1 is plan `birmingham-vote-links-stop-the-damage`: eight milestones built on branch `feat/birmingham-unlinked-votes` (pull request #236, not merged when this was written), from which this plan's branch `plan/birmingham-vote-linking-pilot` is cut. It added migration `053_vote_link_reasons` (`vote_agenda_items.deactivated_reason`, `votes.no_item_reason`, `votes.vote_role`), the rule that no vote is linked to a heading, and `scripts/hide_heading_links.py` with four commands: `list`, `apply`, `no-item` and `check`. `check` puts every vote of a city in one of four states (linked, no item, source missing, waiting) and fails on an active link to a heading. Its operator steps, `docs/runbooks/birmingham-heading-links.md` and row `D266`, have not been run on production: the 3,577 links to headings are still active there and migration 053 is not deployed.

### What the pilot reuses

For the item side, `src/docket/services/agenda_text.py` and its command line `scripts/match_agenda_text.py`, built for 2024 to 2026 (`docs/specs/item-text.md`). `fetch --city --since --until --cache DIR --delay 2.0` downloads the agenda PDF of every archived council meeting of the window, one request at a time, and saves `<clip>.pdf` and `<clip>.txt` in the cache; it reads the meetings from the database `DATABASE_URL` names. `dry-run` with the same window reads the stored rows in a read-only transaction, matches each meeting to its cached text, and prints the totals; `--out FILE` saves every old and new value. It exits 4 after `STOP: unmatched share <x>% is above 5%`. `apply --applied FILE --yes` writes title, description, `is_consent`, sponsor, dollar amount and topic onto the matched rows, one transaction per meeting, and inserts the items the PDF holds and no row does. It reads only meetings with `meeting_type = 'council'`, and skips a meeting with no stored item.

For the vote side, `parse_minutes`; `own_passage` and `heading_numbers` in `src/docket/analysis/vote_resolution_extractor.py` (a heading is a line that is `RESOLUTION NO. <number>` or `ORDINANCE NO. <number>` and nothing else); `fetch_meeting_texts` and `_find_vote` in `src/docket/services/vote_number_recovery.py` (the minutes of clip N are kept as `minutes-<N>.txt` in a cache directory; a stored vote is the parsed vote at the position its `external_id` `<clip>-vote-<n>` names when the texts agree, else the one parsed vote with its text); `votes_as_first_read` in `minutes_parser.py`, the reading before the tally rule, by which votes stored before 2026-12-26 with a merged tally can still be found; and `scripts/reread_minutes_votes.py fetch --city --cache DIR --clip N ...`, which keeps the minutes of the named clips in the cache, two seconds apart, and writes nothing to the database.

For step 1 on the copy, `scripts/hide_heading_links.py` as the runbook gives its lines.

### What the code and the documents say that the outline did not

Read from the code and the city's documents on 2026-12-28; each is settled in the Decision Log or left, by name, to a later plan.

The declaration is after the tally. The outline's step 3 takes "the result of a unanimous-consent motion from what the presiding officer declared", and has a passage run to the vote's tally. The sentence that declares the vote stands after the `Nays:` line, which `own_passage` gives to the next vote. A reading of a vote therefore takes text from both sides of its tally.

`votes.raw_text` cannot simply be replaced. Three services find a stored vote in its minutes by it (Decision Log). The outline's rule that the two runbooks finish first covers the votes those runbooks will touch; it does not give the re-read a way to find a vote whose stored text has become its passage.

The `section` column is read. It is printed in the item page's byline (Decision Log).

The agenda does not print an item's own number. The outline's first anchor is "a resolution or ordinance number held by one item". A resolution's number is assigned when it is adopted, so the agenda cannot hold it: in the five council agendas the author read, each cites 1 to 11 resolution or ordinance numbers and every one is an earlier document the item refers to (`pursuant to Resolution No. 708-16`). They hold 6 to 74 dollar amounts with cents each. Part two's design starts from that; it is recorded here because part one's item file must carry the text those anchors are read from.

`match_agenda_text.py` does not include the meetings with no stored items, and reads council meetings only (Decision Log).

The reader the daily path and a backfill would share is `parse_minutes` in the analysis layer, not `src/docket/services/minutes_reread.py`, which plans and writes the re-read of stored votes. The pilot's reader is a second function of the analysis layer over `parse_minutes`' output.

Two of the pilot's years hold a pair of meetings with one day's minutes (Decision Log, `D263`).

The outline names two samples and the operator's brief a third wording. Its pilot section has "at least 200 of the pilot's proposed links" become a permanent test set that sets the thresholds; its last section has a held-out sample of 300 "not used for tuning". The first is a tuning sample and the second is the bar. Part two draws both at the pilot's scale (under "Part two").

The repository's record of the votes re-read differs by branch. On this branch `docs/runbooks/birmingham-votes-reread.md` says of each of its steps "not yet run". Commit `b41e087` on branch `docs/reread-runbook-record` (pull request #235, not merged) records steps 1 to 9 as run on production on 2026-12-26 and 2026-12-27.

### What the author measured, and how far it reaches

Every figure in this section is the author's, from uncommitted scripts run on 2026-12-28 over files on the Legion. None is production's. The rules the scripts applied are the rules M3 and M4 state, and M3, M4 and M5 each print the same figures with committed code; a difference is a Surprises entry and a reading, not a silent fix.

The meetings. The local database of the main checkout is stale and holds no vote and no Birmingham item, but it holds the meetings. It lists 53 archived Birmingham meetings dated 2010 (51 council, 2 other; clips 437 to 497), 53 dated 2016 (all council; clips 935 to 1011) and 53 dated 2022 (51 council, 2 other; clips 1518 to 1627); 51, 53 and 49 of the council meetings have an agenda link and 50, 52 and 49 a minutes link. Production's own figures for council meetings, from `checks.txt` of the diagnosis, are 52 of 52, 53 of 53 and 51 of 53 with an agenda link.

The agendas. In the three council agendas of tuning meetings that the author fetched, every item stands after a section heading printed alone on its line. Clip 482: items 1 to 30 under `INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS`. Clip 985: items 1 to 6 under `CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE`, items 7 to 69 under the introduction heading. Clip 1602: items 1 to 6 under final passage, 7 to 31 under introduction, 32 and 33 under `COMMUNICATIONS FROM THE CITY CLERK`. The heading `CONSIDERATION OF CONSENT AGENDA` stands in the order of business before the first item and no item follows it directly; a consent item is known by its marker (`CONSENT ITEM 12.`), not by its section. The sha256 of the three texts as `extract_text_from_pdf` gave them: `ba13946e96a25429125297164a5c21dc3e72415841f88f064a094f909e4bc15c` (482), `2f711fbbdad54147fb9dd037bbaf8f1736403c19f64cdbf34e340d984e71af2f` (985), `109b299892db06ade359be1d8ec3060c3343fb6c284da642d97558da8784bc2a` (1602). The author also fetched the agendas of two held-out meetings, 952 and 1572, and read of them only the item count, the headings found, and the first item's title.

The minutes. The 33 cached texts of the three years (7 of 2010, 20 of 2016, 6 of 2022) hold 496 votes; a declaration follows each (Surprises). Counted over all 33 with no row read, by a looser pattern than M4's rule and over the whole stretch since the tally before: 340 passages hold an introduction and 156 hold none; 325 hold one heading line, 36 two or more, 135 none; four hold two introductions. The meetings in that cache are not a fair sample of their years: they are the ones two runbooks named for a wrong tally or a doubted number.

The reader's rules, as M4 states them, applied to the 18 of those texts that belong to tuning meetings (clips 447, 448, 451, 478, 482, 483, 936, 947, 955, 985, 991, 992, 997, 1008, 1010, 1559, 1602 and 1611) gave 264 votes: a declaration read for 264 and a declared result for 264, of which 3 differ from the result the count gives; 191 open a document and 159 have a number; a motion was read for 259; 72 open no document and take the unit of an earlier vote, and 1 has no unit; by role, 176 `adoption`, 60 `unanimous_consent`, 18 `consent_block`, 6 `amend`, 3 `defer`, 1 `procedural`, none `unknown`. Row by row the author read only the readings of clips 478, 985 and 1602, which M4 takes as its fixtures, and the endings of passages and the introduction lines of clips 478, 482, 483, 955, 985, 991, 1602 and 1611, with digits masked. Those eight meetings are left out of M5's sample for that reason.

### Counts the directing session runs before M2

The author could reach no production database. Each statement below is read-only; the directing session runs it with `PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL"` against production and pastes what it prints under Surprises & Discoveries, and saves the output as `docs/research/2026-12-28-vote-linking-pilot/counts-p1-p5.txt`. A result that breaks the stated assumption is a Surprises entry and a decision before M2 starts, not a silent fix. `meetings.meeting_date` is a date.

P1, the meetings of the three years. The design assumes about 53 a year, nearly all archived council meetings with both links, at most three a year with no stored item, and no full minutes text stored.

    SELECT extract(year FROM m.meeting_date)::int AS yr, m.meeting_type, (m.external_id ~ '^[0-9]+$') AS archived,
           count(*) AS meetings,
           count(*) FILTER (WHERE m.agenda_url IS NOT NULL) AS agenda_link,
           count(*) FILTER (WHERE m.minutes_url IS NOT NULL) AS minutes_link,
           count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM agenda_items ai WHERE ai.meeting_id = m.id)) AS no_items,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM minutes_texts t WHERE t.meeting_id = m.id)) AS full_minutes_stored
      FROM meetings m
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
     GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

P2, the votes. The design assumes 405 votes in 2010 of which 177 are linked (what step 1's `check --by-year` printed on production on 2026-12-28), 400 to 800 in each of the other two years, nearly all first-writer minutes votes, and under 4 MB of stored text in all.

    SELECT extract(year FROM m.meeting_date)::int AS yr, v.source, (v.minutes_reader IS NULL) AS first_writer,
           count(*) AS votes, count(DISTINCT v.meeting_id) AS meetings,
           count(*) FILTER (WHERE EXISTS (SELECT 1 FROM vote_agenda_items l WHERE l.vote_id = v.id AND l.is_active)) AS linked,
           sum(length(v.raw_text)) AS raw_text_chars
      FROM votes v
      JOIN meetings m ON m.id = v.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
     GROUP BY 1, 2, 3 ORDER BY 1, 2, 3;

P3, the items. The design assumes about 3,000 a year (49,639 over the sixteen years 2008 to 2023), none with a description, 15 to 20% headings, and under 30 MB in all.

    SELECT extract(year FROM m.meeting_date)::int AS yr, count(*) AS items,
           count(*) FILTER (WHERE ai.description ~ '\S') AS has_description,
           count(*) FILTER (WHERE (ai.description IS NULL OR ai.description !~ '\S')
                              AND left(split_part(ai.title, E'\n', 1), 60) !~* '\mITEM[ \t]+#?[ \t]*[0-9]') AS headings_approx,
           count(*) FILTER (WHERE ai.is_consent) AS consent,
           sum(pg_column_size(ai.*)) AS bytes
      FROM agenda_items ai
      JOIN meetings m ON m.id = ai.meeting_id
      JOIN municipalities mu ON mu.id = m.municipality_id
     WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
     GROUP BY 1 ORDER BY 1;

P4, the rows that hang on the votes. The design assumes under 15,000 links and under 20,000 member rows.

    SELECT extract(year FROM m.meeting_date)::int AS yr,
           count(DISTINCT l.id) AS links,
           count(DISTINCT l.id) FILTER (WHERE l.is_active) AS active_links,
           count(DISTINCT mv.id) AS member_rows
      FROM meetings m
      JOIN municipalities mu ON mu.id = m.municipality_id
      JOIN votes v ON v.meeting_id = m.id
      LEFT JOIN vote_agenda_items l ON l.vote_id = v.id
      LEFT JOIN member_votes mv ON mv.vote_id = v.id
     WHERE mu.slug = 'birmingham' AND extract(year FROM m.meeting_date) IN (2010, 2016, 2022)
     GROUP BY 1 ORDER BY 1;

P5, meetings of different days that share a vote's text. The design assumes two pairs, clips 952 and 953 (21 votes) and 453 and 454 (18 votes), as `D263` measured on 2026-12-25.

    SELECT m1.external_id AS clip, m1.meeting_date, m2.external_id AS other_clip, m2.meeting_date AS other_date, count(*) AS shared_votes
      FROM votes v1
      JOIN meetings m1 ON m1.id = v1.meeting_id
      JOIN municipalities mu ON mu.id = m1.municipality_id
      JOIN votes v2 ON v2.raw_text = v1.raw_text AND v2.meeting_id <> v1.meeting_id AND v2.source = 'minutes_text'
      JOIN meetings m2 ON m2.id = v2.meeting_id AND m2.municipality_id = m1.municipality_id
     WHERE mu.slug = 'birmingham' AND v1.source = 'minutes_text'
       AND extract(year FROM m1.meeting_date) IN (2010, 2016, 2022)
       AND m1.meeting_date <> m2.meeting_date AND m1.id < m2.id
     GROUP BY 1, 2, 3, 4 ORDER BY 2;

The author ran the five against the main checkout's local database, read-only, to see that each parses: P1 printed the meetings figures quoted under "What the author measured"; P3, P4 and P5 printed no row, because that database holds no Birmingham item and no vote; P2 was refused there (`column v.minutes_reader does not exist`: the local database predates migration 050, which production has applied) and parsed with that column taken out. None has been run on production.

### Who reads and writes what this plan changes

On production, nothing is written and no column takes a new value. On the copy: `scripts/hide_heading_links.py apply` and `no-item` write `vote_agenda_items.is_active`, `deactivated_reason`, `is_manual` and `votes.no_item_reason`, as step 1 built them; `scripts/match_agenda_text.py apply` writes six columns of `agenda_items` and inserts rows. No page is served from the copy.

The code this plan adds is called by nothing in the daily path: `item_sections` is a new function beside `parse_agenda`, which is not changed; `read_passages` is a new module over `parse_minutes`, which is not changed. No route, worker task or existing script imports either.

No statement written by hand in a runbook or a spec writes the tables this plan's code reads on production, because this plan's code does not run there.

### Debt rows this work passes

Found by grepping `docs/DEBT.md` for each file the Plan of Work edits or runs. `src/docket/analysis/agenda_parser.py` (edited by M3): no row names it. `src/docket/services/agenda_text.py` and `scripts/match_agenda_text.py` (run, not edited): `D239` (titles before 2024 stay cut), whose trigger asks for exactly M2's work, "fetch and dry-run one earlier year first ... and read its unmatched share and its skipped meetings before any write", stays open for step 2's plan and gains a dated sentence in M7 with the three years' figures; `D241` and `D247`, not tripped, no rule changed and no request added to a service; `D246`, whose trigger is "the next plan that touches `apply_window` or the script", not tripped, neither is edited. `src/docket/analysis/minutes_parser.py` (called, not edited): `D254`, `D261`, `D264` and `D265` name edits to `_parse_votes` or reports and are not tripped; `D258` is tripped and re-deferred (Decision Log). `src/docket/analysis/vote_resolution_extractor.py` (called, not edited): `D255`, not tripped; M7 adds the count of passages whose first and last headings differ. `src/docket/services/vote_number_recovery.py` and `src/docket/services/minutes_reread.py` (called, not edited): `D242`, `D256`, `D257`, `D260`, `D263` and `D268` are operator's steps and their residue; see Sequencing. `D266` (step 1's operator steps) and `D267` (real rows the heading rule takes for headings): the copy is where the pilot sees their size for three years, and M2 records it.

### Work in flight, and sequencing

`plans/active/` holds one other plan, `birmingham-vote-links-stop-the-damage`, whose milestones are done and which stays there until its retro. This plan's branch contains its commits, so this plan's pull request can merge only after pull request #236 has.

Step 1's operator steps (`D266`). Nothing in this plan or in part two waits for them. The pilot runs the hide on the copy. Three things do depend on them and are named so that nobody takes the pilot's figures for more than they are. The copy's linked share after the hide is production's "true baseline" for the three years only once the operator has run the hide on production with the same rulings. Part two's count of existing links confirmed and contradicted is over the copy's links, for the same reason. And nothing the pilot proposes can be applied to production until migration 053 is deployed there, which is step 1's; the pilot applies nothing.

The votes re-read (`docs/runbooks/birmingham-votes-reread.md`, row `D256`). Steps 1 to 9 are recorded as run (pull request #235): five votes of clip 1219 removed, 14 meetings written, 22 votes corrected. 61 meetings are held back until `D257` is settled (the re-read would take away member rows of five council members), and step 10 hands over to the second runbook. The vote-numbers recovery (`docs/runbooks/birmingham-vote-numbers.md`, row `D242`): none of its steps has been run.

The outline's rule is that both runbooks finish before step 3 starts, "because they rewrite vote rows". That rule binds the step that writes passages to production, a later plan. It does not bind the pilot, which writes no vote. The pilot meets the two runbooks in three places.

First, a vote of the 61 held-back meetings that lies in the three years still holds a merged tally and the old reading's text. `_find_vote` does not find such a vote in the minutes as the tally rule reads them; M5 finds it by the first reading (`votes_as_first_read`) and counts it apart (`by the first reading`), and counts what it cannot find at all. The pilot's reading of such a vote is the reading of the tally the minutes print at that place, which may be one of several the stored row merged.

Second, a vote the number recovery would correct holds a later vote's number, or none. The pilot does not read `votes.resolution_number` to match anything: M4 reads each vote's number from its own passage, and M5 prints how many stored numbers agree with the number read. That count is also a check on the recovery.

Third, the copy is a snapshot. If either runbook writes a vote of the three years after the export, the copy no longer agrees with production for that vote. The manifest records when the export was made; every line of M5's file carries the md5 of the stored `raw_text` it paired, so a later comparison can tell. The author's recommendation, which the operator may overrule: do not wait for either runbook to make the copy, and do not re-export during the pilot; finish both runbooks before the plan that writes passages to production, as the outline says.

### Part two, named and not authored here

`birmingham-vote-linking-pilot-rematch`. On the same copy and the same files: a matcher of passage against item (identifiers the two texts share and one item alone holds, such as a dollar amount with cents, a case number, a named party, an address; words weighted by how rare they are within the meeting; a veto where the passage names a number the item contradicts; agenda order as the tie-break); a vote and the votes that share its unit linked as one; the consent-agenda vote through the existing one-to-many path over rows that are not headings; a dry run over every vote of the tuning meetings that says new, confirmed or contradicted for each link; a tuning sample of 200 proposed links, verdicts proposed by a session and ruled by the operator, kept as a permanent test set that `./tools/verify` runs and that sets the thresholds; the rules frozen at a named commit; then one run over the `held_out` meetings, a sample of 180 links (30 for each method, or all when a method has fewer, spread over the three years) and 60 votes left unlinked or proposed as having no item (20 a year), proposed and ruled the same way; the bar computed from the operator's rulings, each method apart; and the count of votes left for rulings. Its sample sizes are the operator's to change (open question 2). The final sample of 300 and 100 belongs to the end of the whole effort, after step 5.

Still later, each its own plan: step 2 for all of 2008 to 2023; step 3 with its write to production; step 4's apply and the item page's display of each vote's role; step 5's rulings; step 6.

## Plan of Work

### Before M1, the directing session

Build this worktree's own interpreter, as `docs/specs/operations.md` Local environment gives it (`python3.10 -m venv venv`, then `venv/bin/pip install -e ".[dev]"`), because each worktree needs its own. Run counts P1 to P5, at the latest before M2, and record them.

### M1. The copy

Add `src/docket/services/pilot_snapshot.py` and its command line `scripts/pilot_snapshot.py`, with five commands. The script parses arguments and prints; the service owns every transaction.

`create --run DIR` makes the database `docket_pilot_votes` on the server `DATABASE_URL` names and builds its schema with the migration runner (`python -m docket.migrations.runner`, with `DATABASE_URL` set to the new database), then writes the new database's address to `DIR/database-url`. It refuses, exit 3, when the server is not this machine (the host of `DATABASE_URL` is not `localhost`, `127.0.0.1`, `::1` or a socket path) and when the database exists, unless `--replace` is given, which drops it first. It never drops a database whose name does not begin `docket_pilot_`.

`export --city SLUG --year Y [--year Y ...] --out DIR` reads, in one transaction declared `ISOLATION LEVEL REPEATABLE READ, READ ONLY` (so it runs under `PGOPTIONS='-c default_transaction_read_only=on'`), the city's row of `municipalities`, its `council_members`, its `meetings` whose `meeting_date` falls in a named year, and for those meetings their `agenda_items`, `votes`, `minutes_texts`, and the `member_votes` and `vote_agenda_items` of those votes. Each table is written whole, every column that is not generated, to `DIR/<table>.copy` in PostgreSQL's COPY text format, which keeps every type exactly. `DIR/manifest.json` holds the time, the source database's name and server version, the highest migration the source has applied, the slug, the years, and for each table its columns, its row count and the sha256 of its file. A link whose item is not in the export is left out and counted in the manifest. It refuses a directory that already holds a manifest. It writes nothing to the database.

`load --run DIR --from DIR2` reads `DIR/database-url`, refuses (exit 3) a database whose name does not begin `docket_pilot_`, one whose `meetings` table is not empty, and files whose sha256 or row counts are not the manifest's, and then, in one transaction, loads the tables in the order the foreign keys need. A column of the files that the copy's table lacks is refused by name. A column of the copy that the files lack (the three of migration 053, when the source has not applied it) is left NULL. A foreign-key column that points at a table the export does not carry is set NULL on every row, and the listing prints the column and the count. It then sets each table's id sequence above its highest id, and records the manifest in a table it creates, `pilot_snapshot`, which production never has. It prints one line per table, `<table> rows=<n>`, then `loaded: <n> tables from <source database> as of <time>`.

`url --run DIR` prints the copy's address and exits 0 only when the database it names begins `docket_pilot_` and holds one row in `pilot_snapshot`; otherwise it prints nothing on standard output, a reason on standard error, and exits 3. Every later command of this plan takes its `DATABASE_URL` from this command. `docket.config` falls back to the developer's `docket_db` when `DATABASE_URL` is empty, and a step 1 session once wrote a seeded meeting there by a shell line that failed before it set the variable, so a line that takes the address stops when `url` fails (Concrete Steps).

`meetings --run DIR` prints, for the copy, one line per meeting in date order, `<date> clip <clip> <type> <class> items=<n> minutes votes=<n> video votes=<n> agenda link=<yes|no> minutes link=<yes|no>`, then for each year `<year>: meetings=<n> held_out=<n> reserve=<n> tuning=<n> votes=<n>`.

The class is `meeting_class(external_id: str) -> str` in the service, as the Decision Log gives it. Applied by the author: `'478'`, `'482'`, `'985'`, `'1602'`, `'453'` and `'454'` are `tuning`; `'952'` and `'1572'` are `held_out`; `'953'` is `reserve`.

Tests, `tests/services/test_pilot_snapshot.py`, on throwaway databases only. The source is the test's own database (`docket_test_*`), seeded with one city, meetings in two years and in a third that is not asked for, items, votes, member rows, links (one to an item of the year not asked for) and a second city. The target is a database the test creates and drops, named `docket_pilot_t_` followed by the test database's own name, so that parallel workers do not share one. Committed failing first, then passing: the export of the two years holds exactly the rows of those meetings and none of the second city or the third year, and the link to the outside item is left out and counted; the export under a session that may not write succeeds and writes nothing; a load into a database of another name is refused with nothing written; a load gives the same rows, value for value, for every exported column, with the migration 053 columns NULL; a second load is refused; `url` prints nothing and exits 3 for a database that holds no `pilot_snapshot` row and for a name that does not begin `docket_pilot_`; `meeting_class` gives the nine values above; a file changed after the export is refused by its sha256.

As built by the M1 session (each difference from the text above is a Decision Log entry of that session). `create` takes `--name` for a copy of another name that begins `docket_pilot_`; the tests use it and the directing session does not. A refusal of any command is one line on standard error that begins `refused: `, exit 3. `export` and `create` refuse an empty `DATABASE_URL`. A failed export that is not a refusal prints `export failed: <the error's class>; ...` and exits 1, and never what the error said. `export` prints, after its eight table lines, `links left out, their item not in the export=<n>` and `exported: 8 tables from <the database's own name> as of <time> to <DIR>`. `load` prints, before its eight table lines, `cleared: <table> rows=<n> (rows the migrations seeded)` for every table its truncate emptied, and after them `set NULL: <table>.<column> rows=<n> (<why>)` for each column it set NULL; it also refuses a copy that is not on this machine, loads with the tables' triggers off, and sets NULL a `member_votes.council_member_id` whose council member is not in the export. `meetings` prints `-` for the clip and the class of a meeting with no `external_id` and ends that year's line ` no clip id=<n>`. The test file holds 41 test functions that collect as 50 cases.

### After M1, the directing session: the export, the load and the two fetches

These are not a milestone's. The lines are under Concrete Steps. In order: make the run directory and the copy; export from production, read-only; load; fetch the agendas of the three years into `$RUN/agendas`; copy the minutes already cached in the main checkout into `$RUN/minutes` and fetch the rest. Everything a later milestone needs then lies on this machine, and no later milestone reaches production or the city.

Where each fetch runs: on the Legion, in a WSL terminal, from this plan's worktree, by the directing session or the operator; never by a milestone session and never on the worker, whose memory a second heavy process exhausts. The agenda fetch makes one request for each council meeting with an agenda link, about 155; the minutes fetch one for each meeting with minutes votes whose text is not already cached, about 120 after the copy of the 33; each at least two seconds after the one before, some ten minutes in all. The host answered this machine on 2026-12-28 (Surprises) and has refused it before (`D117`; it reset connections on 2026-10-21 and answered again three days later). If it refuses: wait, and run the same line again with `--retry-skipped`; a meeting still skipped is counted by M2 or M5 as not fetched and the pilot goes on without it. Do not fetch from the worker.

### M2. The item side on the copy

Precondition: `venv/bin/python scripts/pilot_snapshot.py url --run /home/thinkdarrell/docket-pub-runs/vote-pilot` exits 0, and `$RUN/agendas` holds the fetch's files. If either fails, stop without ticking the entry.

No code is written. The session runs existing commands against the copy, from a script file that begins with the guard lines of Concrete Steps, and records what they print.

First the starting state: `hide_heading_links.py check --city birmingham --by-year`. Then step 1's hide, as `docs/runbooks/birmingham-heading-links.md` gives its lines, with the two committed rulings files: `list --keep`, `apply` as a dry run and then with `--yes`, `no-item` as a dry run and then with `--yes` when it would mark any vote, and `check` again, which is expected to print `an active link to a heading=0` and `check: ok`. A ruling that names a vote or a link outside the three years prints `no such vote` or `ruling for a link not listed`; that is expected. The save files go to `$RUN/out/`.

Then, for each of the three years, the agenda dry run with `--out $RUN/out/agenda-plan-<year>.jsonl`, its printed lines saved to the research directory as `agenda-dry-run-<year>.txt` with the exit status as the last line. For a year that exits 0: `apply --applied $RUN/out/agenda-applied-<year>.jsonl --yes`, its lines saved as `agenda-apply-<year>.txt`, then the same `apply` line again with a new `--applied` name, which by `docs/specs/item-text.md` changes nothing. For a year that exits 4, nothing more is run (Decision Log).

Then the reading. From each year's plan file, for meetings of class `tuning` only (the session computes the class with `meeting_class`, and opens no line of a held meeting), the session reads the first twenty rows of each unmatched outcome (`not_in_pdf`, `addendum_bare`, `text_differs`, `tail_differs`) and every skipped meeting, and writes `docs/research/2026-12-28-vote-linking-pilot/unmatched-reading.md`: for each outcome and year, what the rows are (an addendum item, a clerk's rewording, a marker form the parser does not know, a different agenda) with two quoted examples.

The research directory, which holds only the directing session's `counts-p1-p5.txt` until now, gains in this milestone a `README.md` that says what the pilot is, where the copy and the documents are, and holds a section "The item side" with, for each year: council meetings in the window, fetched and skipped by reason, planned and skipped by reason, rows by outcome, the unmatched share, rows that would change, items to insert, `is_consent` values that would change, description bytes added, the copy's size before and after the apply, and the linked share from `check --by-year` before the hide and after it. Beneath them, the figure step 2 needs for production's volume: the bytes the three years added, times sixteen over three.

What promotes the design of step 2, stated here so the figure has a meaning: in each year at least nine in ten council meetings that have an agenda link are planned, and the dry run does not stop. What sends it back: fewer than half of a year's meetings planned. Between the two, the reading says why. The session reports which holds; it decides nothing.

As run by the M2 session on 2026-12-28 (each difference from the text above is a Decision Log or Surprises entry of that session). The commands were run from script files under `$RUN/m2-scripts/`, each beginning with the guard lines, the reading ones in a session that may not write. Two dumps of the copy were taken first. The hide took 533 links, kept 3 and marked 2 votes, and the check passes. The dry runs of 2022 and 2010 exited 0 and their text was written (2,360 and 2,018 rows, no item inserted, a second apply changing nothing); the dry run of 2016 stopped at 5.53% and nothing was written for that year. The second apply's lines are saved as `agenda-apply-<year>-second.txt`. The reading covers all 170 unmatched rows of the tuning meetings, sorted by cause, and the six skipped tuning meetings. The research directory also holds `hide-on-the-copy.txt`, `m2-figures.txt` and `m2-scripts/`. Of the promotion rule: 2022 and 2010 meet it (48 of 51 and 50 of 52 planned, no stop); 2016 has 49 of 53 planned and stops, so it lies between the two rules, and the reading gives the cause, stored titles of that year that are mis-decoded.

### M3. Sections, and the item file

In `src/docket/analysis/agenda_parser.py` add `item_sections(text: str) -> dict[str, str | None]`. It finds every item marker with the module's own `_ITEM_MARKER_RE`, in the order of the text, and every line that, stripped of spaces and tabs, is exactly one of `_SECTION_HEADINGS`. An item's section is the last such heading line before its marker, or None when no heading line stands before it; an item number met twice keeps the first. `parse_agenda` is not changed.

Add `src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py`, with the command `items --city SLUG --since DATE --until DATE --cache DIR --out-dir DIR`. In one read-only transaction it reads the archived meetings of the window and their items, leaves out every heading (`is_heading`), and for each remaining item finds its printed number (the number of its leading marker, or `item_number` for a row with no marker) and looks that number up in `item_sections` of the meeting's cached agenda text (`DIR/<clip>.txt`). It writes `items-tuning.jsonl` and `items-held.jsonl` to the output directory, one JSON object per item: `item_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `printed_number`, `marker`, `is_consent`, `section`, `title`, `description`, and `position`, the item's place in its meeting in the order of its printed number and then its id. It prints, for each year, `<year>: items=<n> headings left out=<n> with full text=<n> (<x>%) with a section=<n> (<x>%) consent=<n>`, one line per section with its count, and `meetings with no agenda text=<n>`. An item has full text when its description holds a character that is not white space.

Tests. `tests/unit/test_agenda_parser.py` gains the three agendas as fixtures, `tests/fixtures/agendas/pilot/agenda-482.txt`, `-985.txt` and `-1602.txt`, copied from `$RUN/agendas/482.txt`, `985.txt` and `1602.txt`, each checked against the sha256 under Context before it is copied (a different hash is a Surprises entry; the fixture is then the file as fetched and the session derives the expected sections by reading it), with the expected sections stated there; a constructed text with an item before any heading, which has none; and a heading's words in the middle of a body, which are not a heading. `tests/services/test_vote_pilot.py` seeds one tuning meeting and one held meeting, each with a heading, a player row matched to its text and a PDF row, and asserts which file each item is in, that no heading is in either, the section of each, and the printed line.

Then the session runs `items` on the copy for the three years and adds a section "The item file" to the research README with the printed lines.

As built by the M3 session on 2026-12-28 (each difference from the text above is a Decision Log or Surprises entry of that session). First the two things the directing session added. `mend_misdecoded(text)` in `src/docket/analysis/agenda_match.py` reads UTF-8 that was read as Windows-1252 (`â€œ`, `Â§`, `Ã©`), once or twice, and the comparison of a stored title with the agenda's text (`_compare`, `_is_bare`, `_agreement_offset`, `first_difference`) reads the stored side through it; every offset stays an offset in the title as stored, text with no sign is compared as before, and nothing stored is changed. 2016's dry run then printed 141 of 3,310 unmatched (4.26%) and did not stop, and its apply wrote 3,169 rows on the copy. Then M3 as written: `item_sections` as specified; `src/docket/services/vote_pilot.py` with `list_items`, which returns the two lists and each year's figures and writes no file; `scripts/vote_pilot.py items`, which writes the two files and prints, after each year's first line, `<year>: section <heading>=<n>` for each heading seen, `<year>: no section=<n>` and `<year>: meetings with no agenda text=<n>`, and then `wrote: <file> items=<n>` twice. The held file takes `held_out` and `reserve` meetings. Every archived meeting of the window is read, whatever its type. The service test seeds a tuning meeting (clip 478), a held-out one (952) and a reserve one (953), and more: a tuning meeting with no cached agenda, a meeting that holds a heading alone, and meetings outside the window, not archived, and of another city.

### M4. The reader of a vote's own passage

Add `src/docket/analysis/vote_passage.py`, with no database and no network.

    @dataclass(frozen=True)
    class VotePassage:
        index: int                    # the vote's place among parse_minutes(text).votes
        start: int                    # offset in the minutes text where the passage begins
        end: int                      # the vote's tally_start
        text: str                     # the passage, page-stamp lines removed
        opens_document: bool
        heading_numbers: tuple[str, ...]
        number: str | None
        caption: str | None
        motion_text: str | None
        declared_text: str | None
        declared_result: str | None   # 'passed', 'failed' or None
        role: str                     # a value of votes.vote_role
        unit: int                     # index of the vote that opened this vote's document; -1 for none

    def read_passages(text: str) -> list[VotePassage]

The rules, in the order they are applied to each vote `v` of `parse_minutes(text).votes`, in the text's order. `parse_minutes` is not changed.

A page-stamp line is a line that matches, alone,

    ^[ \t]*(?:\d{1,4}[ \t]+)?[A-Z]{3,9}\.?[ \t]+\d{1,2},?[ \t]+\d{4}(?:[ \t]+\d{1,4})?[ \t]*$

and is removed, with its line end, from any stretch of text before that stretch is read.

The declaration. Take the text from `v.block_end` to 400 characters after it, or to the next vote's `tally_start` when that is nearer; remove page-stamp lines; find the first match of

    Presiding\s+Officer\s+declared\s+(.{0,300}?)(?<![Nn][Oo])\.(?=\s|\Z)

with a dot that matches line ends. `declared_text` is the group with every run of white space made one space; with no match it is None. The full stop after `No` does not end the sentence (`Resolution No. 12`). The declaration ends, in the minutes, at that full stop.

The span of `v` runs from the end of the declaration of the vote before (from that vote's `block_end` when it has no declaration, from 0 for the first vote) to `v.tally_start`.

The role and the declared result, from `declared_text`. With none, the role is `unknown` and the result None. Otherwise strip leading `the`, `said` and `above`, and call the rest `s`. A clause is passed when it holds the word `adopted`, `granted` or `carried` and failed when it holds `not adopted`, `not granted`, `lost`, `failed` or `denied`, case ignored, failed taking precedence; with neither it is None.

- When `s` begins `motion to` or `substitute motion`: if `s` does not hold `unanimous consent` and holds ` and ` followed, after any of `the`, `said`, `above`, by `resolution` or `ordinance` (singular or plural), the role is `adoption` and the result is that last clause's (`the motion to approve the application NOT adopted and the above resolution adopted` is an adoption that passed). Otherwise the role is `unanimous_consent` when `s` holds `unanimous consent`; else `amend` when it holds `motion to amend`; else `substitute` when it holds `motion to substitute`; else `defer` when it holds `motion to` followed by `defer`, `delay`, `refer`, `table`, `continue`, `hold` or `carry`; else `reconsider` when it holds `motion to reconsider`; else `procedural`. The result is that of the whole of `s`.
- When `s` begins `resolutions` or `ordinances`: `consent_block`, the result of `s`.
- When `s` begins `resolution` or `ordinance`: `adoption`, the result of `s`.
- Otherwise `unknown`, the result of `s`.

The introduction. An introduction line is a line of the span that begins, after spaces and tabs, `The following resolution`, `The following resolutions`, `The following ordinance` or `The following ordinances`. `opens_document` is true when the span holds one. The passage begins at the last introduction line of the span, at the first one when the role is `consent_block`, and at the start of the span when there is none. `text` is the span from there with page-stamp lines removed.

The numbers. `heading_numbers` is `heading_numbers(text)` of `src/docket/analysis/vote_resolution_extractor.py` when the vote opens a document, and empty otherwise. `number` is the first of them, and None for a `consent_block` vote.

The caption. For a vote that opens a document and is not a `consent_block`: from the start of the first heading line (from the end of the introduction line when the passage holds no heading line) to the first full stop that is followed by a line end or the end of the passage, or 400 characters, whichever comes first, white space made single. Otherwise None.

The motion. In the last 1,500 characters of `text`, find the last occurrence of `made a motion` or of the word `moved`, case ignored. `motion_text` runs from the end of the last full stop followed by white space before that occurrence (from the start of `text` when there is none) to the end of `text`, white space made single, cut at 600 characters. With no occurrence it is None.

The unit. A `procedural` vote has unit -1. A vote that opens a document is its own unit. Any other vote takes the index of the nearest earlier vote of the text that opened a document, or -1 when there is none. So the second vote of a unanimous-consent pair, which opens nothing, takes the first's index.

Add to `scripts/vote_pilot.py` the command `read --cache DIR [--clip N ...]`, which needs no database: it reads `DIR/minutes-<clip>.txt` for each clip named, or every such file, and prints

    texts=<n> votes=<n>
    declared=<n> declared result=<n> differs from the count=<n>
    opens a document=<n> with a number=<n> motion=<n> caption=<n>
    takes an earlier vote's unit=<n> no unit=<n>
    two or more introductions=<n> first and last heading differ=<n>
    roles: adoption=<n> amend=<n> consent_block=<n> defer=<n> procedural=<n> reconsider=<n> substitute=<n> unanimous_consent=<n> unknown=<n>

"Differs from the count" counts votes whose declared result is not None and is not the result the reader gives by count (failed when the nays outnumber the ayes, else passed).

Tests, `tests/unit/test_vote_passage.py`. Three whole minutes texts are saved as fixtures under `tests/fixtures/minutes/pilot/`, copied from `$RUN/minutes/` and checked by sha256 before the copy: `minutes-478.txt` (2010-08-24; `6040746f85abd3b6b1692eedbed7f1ea99d3e59241a927fe2e27abf62062350e`), `minutes-985.txt` (2016-09-13; `3e20953ca98aa6c38c9902b1ce75991e7a7f7c106bad820929ec01f6b96b5b37`) and `minutes-1602.txt` (2022; `17c7f0d33171f9fe237f9622f6205d1ee64657cdceea66776446e9dcaddf3a8d`). They are the city's public minutes, 293 kB together. The expected readings are under Validation and Acceptance, M4; they were obtained by applying the rules above to these three texts with the author's script. Where the committed reader gives another value, the session reads the passage in the fixture, records which is right and why under Surprises, and mends the rule's wording in this plan or the code, whichever is wrong; it does not bend one to the other unread. Beside the fixtures, constructed texts for what the three do not hold: a declaration `NOT granted` after a unanimous-consent motion with a nay (role `unanimous_consent`, result `failed`); a declaration cut by a page stamp (`declared the\nAPR 12, 2016 39\nresolution adopted.`); a `Resolution No.` inside a declaration; a tally with no declaration before the next tally (`unknown`, None); two introduction lines in one span (the passage begins at the second); a motion to go into executive session (`procedural`, unit -1) between a pair's two votes (the second still takes the first's index).

The session develops the reader on these three texts and on constructed text only, and opens no other minutes text. It then runs `read` over the 18 clips named under Context and records the lines beside the author's figures.

As built by the M4 session on 2026-12-28 (each difference from the text above is a Decision Log or Surprises entry of that session). `VotePassage` holds the fields above and four more: `span_start` and `declared_end`, the two ends of the vote's own stretch of the minutes (from the end of the declaration of the vote before to the end of its own declaration), `introductions`, and `unread_tallies`, the `Ayes:` labels inside the span that `parse_minutes` read no vote from. The rules are the ones above with five differences. A declaration with no full stop ends with the line of its result when the next line begins with a capital letter, so clip 1602's vote 4 reads `the ordinance adopted` and not the residue the acceptance below states. The motion's words include `made a substitute motion`, and a motion whose sentence is longer than the 600-character cut begins at the line of its own words. The full stop of an initial does not end a caption. Page stamps are found on whole lines of the minutes, not of a stretch. And the unit of a vote may be a `procedural` vote whose passage opened the document. The fixtures are clips 478 (2010-08-24), 985 (2016-06-28, not 2016-09-13) and 1602 (2022-10-25), with the sha256 above. `read` prints the six lines above and four more (units, unanimous-consent motions declared failed against their count, passages with a tally not read, passage lengths), reads the files named `minutes-<digits>.txt`, and exits 2 for a clip named whose text is not cached. The session opened by eye the three fixtures and no other minutes text.

### M5. The passages of the stored votes

Precondition: `url` exits 0 and `$RUN/minutes` holds the fetch's files.

In `src/docket/services/vote_pilot.py` add `plan_passages(slug, since, until, cache_dir) -> dict`, and to the script the command `passages --city SLUG --since DATE --until DATE --cache DIR --out-dir DIR [--clip N ...]`. In one read-only transaction it reads the archived meetings of the window, their votes and their links. For each meeting with a minutes vote:

- with no `minutes_url`, its votes are `no minutes link`; with no cached text, `minutes not fetched`;
- when a stored minutes vote of it has the same `raw_text` as a minutes vote of a meeting of another date (the statement of count P5, over the copy), the meeting `shares its minutes with clip <N>` and its votes are counted under that and not read;
- otherwise the text is read with `read_passages`, and each stored minutes vote is paired: first with `_find_vote` of `vote_number_recovery.py` (`by its text`); failing that, when its `raw_text`, white space made single, is the `raw_text` of exactly one vote of `votes_as_first_read(text)`, with the tally-rule vote whose `tally_start` is that vote's (`by the first reading`); failing both it is `not found in the minutes`. Two stored votes paired with one parsed vote are both listed `paired twice` and not read. A parsed vote no stored vote is paired with is counted `printed and not stored`.

For each paired vote it writes one JSON object to `passages-tuning.jsonl` or `passages-held.jsonl` by the meeting's class: `vote_id`, `meeting_id`, `clip`, `meeting_date`, `class`, `paired` (how), `raw_text_md5`, the stored `result`, `resolution_number`, `yeas`, `nays`, and every field of the `VotePassage` but `text`, which is written whole except for a `consent_block` vote, where the first and the last 3,000 characters are kept; `unit_vote_id`, the stored vote paired with the vote that opened its document, or null; `passage_chars`; `minutes_url`; and the ids of the items its active links name.

It prints, for each year and then for all three:

    <year>: meetings=<n> minutes read=<n> no minutes link=<n> minutes not fetched=<n> shares its minutes=<n>
    <year>: minutes votes=<n> paired=<n> (by its text=<n>, by the first reading=<n>) not found=<n> paired twice=<n> not read=<n> | printed and not stored=<n> | video votes=<n>
    <year>: declared=<n> declared result=<n> same as stored=<n> differs=<n>
    <year>: opens a document=<n> takes an earlier vote's unit=<n> no unit=<n> two or more introductions=<n>
    <year>: with a number=<n> stored number the same=<n> differs=<n> stored and not read=<n> read and not stored=<n> first and last heading differ=<n>
    <year>: motion=<n> caption=<n>
    <year>: roles: adoption=<n> ... unknown=<n>
    <year>: passage chars under 600=<n> 600 to 1499=<n> 1500 to 4999=<n> 5000 and over=<n> median=<n>
    <year>: bytes: stored raw_text=<n> passages=<n> (consent passages cut to 6000)

and then one line for each paired vote whose declared result differs from the stored one, `result differs: vote <id> <date> clip <clip> stored <result> <yeas>-<nays> declared "<declared_text>"`, for tuning meetings only; the held meetings' are counted. In each year `paired + not found + paired twice + not read` equals `minutes votes`, where `not read` is the votes of meetings with no minutes link, not fetched, or sharing their minutes.

Add the command `sample-passages --passages FILE --out-dir DIR`. Its population is the lines of `passages-tuning.jsonl` whose clip is not one of 478, 482, 483, 955, 985, 991, 1602 and 1611. The year stratum is, for each year, the 30 votes with the lowest `md5('passage-sample:' + str(vote_id))`. The rare stratum is, of the rest, the votes whose role is not `adoption`, `unanimous_consent` or `consent_block`, or whose declared result differs from the stored one, or whose passage holds two or more introductions: the 30 with the lowest such md5, all of them when there are fewer. It writes `passage-sample.tsv`, one row per vote with the columns `n`, `stratum`, `vote_id`, `clip`, `meeting_date`, `role`, `declared_result`, `stored_result`, `number`, `unit_vote_id`, `opens_document`, `proposed`, `wrong_fields`, `quote`, `operator`, `operator_note`, the last five empty; and `passage-sample.md`, the sheet: for each `n`, the minutes' address, the passage (whole under 1,600 characters, else its first and last 800), the tally's line, the declaration, the motion and the caption as read. Run twice on one file it writes the same rows.

Tests, `tests/services/test_vote_pilot.py`. The fixture text of clip 478 is the minutes of a seeded tuning meeting whose seven votes are stored as ingest stores them (the `raw_text` and `external_id` that `parse_minutes` and the adapter give): seven paired `by its text`, the printed lines, the unit of the second vote of each pair naming the first's vote id. A second seeded meeting stores one row as the first reading read it, with a merged tally (the built text of `tests/services/test_minutes_reread.py` for clip 688 is such a text): `by the first reading`. A stored vote whose text is nowhere in the minutes: `not found in the minutes`. Two meetings of different dates seeded from one text: both `shares its minutes`, neither read. A held meeting's votes are in the held file and in no `result differs` line. The identity above holds on the seeded rows. The sample: seeded from a built file of more than 30 votes a year, it leaves out the eight clips, takes 30 a year, and gives the same rows on a second run.

Then the session runs `passages` on the copy for the three years and `sample-passages` on the tuning file, both into `$RUN/out/`, opens neither held file, and adds a section "The vote side" to the research README with the printed lines. It also runs `venv/bin/python scripts/reread_minutes_votes.py detect --city birmingham` against the copy and records its first four lines: the votes of the three years whose stored tally is not their own text's, which the re-read would rewrite on production.

What promotes the design of step 3, stated here so the figures have a meaning: in each year at least 95% of the minutes votes of meetings whose minutes were read are paired, a declaration is read for at least 98% of the paired, and fewer than 3% of roles are `unknown`. The session reports which hold; it decides nothing.

### M6. The reading

Precondition: `$RUN/out/passage-sample.tsv` and `passage-sample.md` exist.

No code is written. The session reads every row of the sheet against the minutes' words and fills three columns of the TSV. `proposed` is `right` when the role, the declared result, the number (or its absence), whether the vote opens a document, and the unit are each what the minutes say, `wrong` when any is not, and `cannot tell` when the sheet's text does not settle it. `wrong_fields` names the fields that are wrong. `quote` holds the words of the minutes that support the verdict, at most 200 characters. The operator's two columns are left empty. Where the first and last 800 characters do not settle a row, the session reads the whole passage from `$RUN/out/passages-tuning.jsonl` by vote id; it opens no held file.

It copies the two files to `docs/research/2026-12-28-vote-linking-pilot/`, and adds to the README a section "The passage sample" with the command that drew it, the counts of proposed verdicts by stratum and by field, and each kind of wrong reading with an example. It changes no rule of the reader.

### After M6, the operator: the ruling

The operator reads `passage-sample.md` and fills the `operator` column of `passage-sample.tsv` with `right` or `wrong` for every row, and `operator_note` where the ruling differs from the proposal. A row the operator cannot settle from the sheet is opened in the minutes by the address the sheet gives; one that cannot be settled at all is `wrong`. The directing session commits the file. The operator may instead rule in words (for instance "the proposals stand except rows 14 and 61, which are wrong"); the directing session then fills the column and records the operator's words in the Decision Log.

### M7. The close

Precondition: every row of the committed `passage-sample.tsv` has `right` or `wrong` in its `operator` column. If not, stop without ticking the entry.

The research README gains "What the pilot found, part one": the answer to each of the two questions with its figures. Whether the agenda PDFs of the three years serve and parse: fetched, planned, the unmatched share, by year, and which of the promotion rules of M2 held. Whether the reader gives the motion, the declared result and the role: M5's shares by year, and the operator's rulings counted, year stratum and rare stratum apart, by field, with the reader promoted or not by the rule in the Decision Log. Then "For part two": the files and their forms, the class rule, the meetings no session may read, the eight clips and the sampled votes already read, what the item file says about anchors. Then "For steps 2 and 3": the bytes each would add to production, the meetings skipped and why, the readers of `section` and of `raw_text` that those plans must trace, and the counts for `D255` and `D258`.

`docs/specs/votes.md` gains a short section saying that `read_passages` exists, what it returns, that nothing in the daily path calls it, and which tests pin it. `docs/specs/item-text.md` gains `item_sections` the same way. `docs/specs/operations.md` names `scripts/pilot_snapshot.py` and `scripts/vote_pilot.py` where it lists operator scripts, with the rule that the copy is never production. The durable decisions go to `docs/decisions/` under the numbers the session takes: that the pilot runs on a local copy and writes nothing to production; that meetings are held out by class and no session reads a held meeting; that a vote's role and result are read from the declaration. `docs/DEBT.md`: a dated sentence on `D239`, `D255` and `D258` with the pilot's figures; a new row for what part two inherits (the copy and the run directory to be kept until part two closes, the reserve class unspent, and the reader's known wrong readings from the sample); and a new row for each thing found that no plan yet owns. The plan stays under `plans/active/`.

## Concrete Steps

Every command is run from the worktree root, `/home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot`, with its own `venv/`. Lines marked "expected" were not run by the author, because the commands they name do not exist yet; the author ran the argument parsing of each existing command line below (`reread_minutes_votes.py fetch --help`, `hide_heading_links.py check`, `apply` and `list --help`, `match_agenda_text.py dry-run` as far as its required arguments) with the main checkout's interpreter and this worktree's `src`.

The directing session, before M1:

    python3.10 -m venv venv && venv/bin/pip install -e ".[dev]"

The directing session, after M1. `RUN` is set once; the production address is taken as step 1's runbook takes it and is never printed.

    export RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
    mkdir -p "$RUN/snapshot" "$RUN/agendas" "$RUN/minutes" "$RUN/out"
    DATABASE_URL=$(grep '^DATABASE_URL=' /home/thinkdarrell/docket-pub/.env | cut -d= -f2-) venv/bin/python scripts/pilot_snapshot.py create --run "$RUN"
    DATABASE_URL=$(railway variables --service docket-web --kv | grep DATABASE_PUBLIC_URL | cut -d= -f2-) PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python scripts/pilot_snapshot.py export --city birmingham --year 2010 --year 2016 --year 2022 --out "$RUN/snapshot"
    venv/bin/python scripts/pilot_snapshot.py load --run "$RUN" --from "$RUN/snapshot"
    venv/bin/python scripts/pilot_snapshot.py meetings --run "$RUN" > "$RUN/out/meetings.txt"

Expected: `create` prints the database's name and writes `$RUN/database-url`; `export` prints one line per table and writes nine files; `load` ends `loaded: 8 tables from <the source database's name> as of <time>`; the last three lines of `meetings.txt` are the three years' totals, near `meetings=53` each.

Observed by the M1 session, which ran each of these lines' commands on throwaway databases (the source a `docket_test_*` database seeded with four Birmingham meetings of the three years and one of 2018, the copy made with `--name docket_pilot_t_m1check`; the transcript is under Artifacts and Notes): `create` exits 0 and prints `created: <name> on this machine, its schema built by the migration runner` and `wrote: <RUN>/database-url`; `export`, under `PGOPTIONS='-c default_transaction_read_only=on'`, exits 0, prints the eight `<table> rows=<n>` lines, `links left out, their item not in the export=<n>` and `exported: 8 tables from <name> as of <time> to <RUN>/snapshot`, and writes nine files; `load` exits 0 and prints five `cleared:` lines, the eight table lines, four `set NULL:` lines and `loaded: 8 tables from <name> as of <time>`; `meetings` exits 0 and ends with one line for each year. The session did not run the `railway` pipeline, did not reach production, and did not make `docket_pilot_votes`.

Three things for the directing session, from that run. First, read the name in the export's last line before loading: it is the name the server gives the database that was read (`current_database()`), and when `DATABASE_URL` was not set at all the export reads the database of `.env`, the developer's `docket_db`, read-only, and says so there; an empty `DATABASE_URL` (the `railway` pipeline printed nothing) is refused with exit 3. Second, a failed export prints one line, `export failed: <the error's class>; what the error said is withheld, so that the address of the database read is never printed`, and exits 1: `OperationalError` is a connection that failed (the address, the password, the network), and the cause has to be found with another tool, because the command will not print it. Third, `create` exits 3 with `refused: the database docket_pilot_votes exists; --replace drops it and builds it again` on a second run, and the export exits 3 on a directory that holds a manifest; neither is written over.

For M2, what the copy is after the load. It holds one city. Besides the eight tables, `load` empties every table that points at them; on a database the migration runner has just built those are `districts` (20 rows), `mayoral_terms` (2) and `priority_badges_config` (4), so on the copy Birmingham has no district, no mayoral term and no badge configuration, and every `council_members.district_id` is NULL. `meetings.calendar_event_id`, `hidden_by` and `type_locked_by` are NULL on every row. The exported columns are otherwise the source's, `search_vector` and `updated_at` included; the columns of migration 053 are NULL when the source has not applied it. The copy has a ninth table, `pilot_snapshot`, whose one row holds the manifest (`SELECT manifest->>'exported_at', manifest->>'source_database', manifest->>'highest_migration' FROM pilot_snapshot`). A write to `meetings` or `agenda_items` on the copy fires the two search triggers as on production. A command that reads `DATABASE_URL` reaches the copy only after the guard lines below; `load`, `url` and `meetings` read `$RUN/database-url` and never `DATABASE_URL`.

The guard lines. Every line below that reads or writes the copy, in this section and in every milestone, is run in a shell or from a script file that has first run these, so that no command falls back to another database:

    export RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
    DATABASE_URL=$(venv/bin/python scripts/pilot_snapshot.py url --run "$RUN") || exit 1
    case "$DATABASE_URL" in */docket_pilot_*) export DATABASE_URL ;; *) echo "not the copy" >&2; exit 1 ;; esac
    unset PGOPTIONS

The two fetches, by the directing session, after the guard lines. The agenda fetch reads its meetings from the copy:

    for y in 2022 2016 2010; do venv/bin/python scripts/match_agenda_text.py fetch --city birmingham --since $y-01-01 --until $y-12-31 --cache "$RUN/agendas" --delay 2.0 | tee "$RUN/out/agenda-fetch-$y.txt"; done

Each ends `fetched=<n> seeded=0 cached=<n> skipped=<n>`. The minutes:

    cp --update=none /home/thinkdarrell/docket-pub/data/minutes_cache/vote-numbers/minutes-*.txt "$RUN/minutes/"
    venv/bin/python scripts/reread_minutes_votes.py fetch --city birmingham --cache "$RUN/minutes" --delay 2.0 $(psql "$DATABASE_URL" -At -c "SELECT '--clip ' || m.external_id FROM meetings m WHERE m.external_id ~ '^[0-9]+\$' AND m.minutes_url IS NOT NULL AND EXISTS (SELECT 1 FROM votes v WHERE v.meeting_id = m.id AND v.source = 'minutes_text') ORDER BY m.meeting_date") | tee "$RUN/out/minutes-fetch.txt"

Its last line is `meetings=<n> fetched=<n> cached=<n> skipped=<n>`; expect `cached` near 33. The copy holds one city, so the statement names none. A meeting skipped is asked for again with `--retry-skipped` on the same line.

M2, after the guard lines; `$R` is `docs/research/2026-12-28-vote-linking-pilot`:

    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year
    venv/bin/python scripts/hide_heading_links.py list --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --top 40 --out "$RUN/out/heading-links.jsonl" --propose "$RUN/out/proposed-no-item.md"
    venv/bin/python scripts/hide_heading_links.py apply --city birmingham --keep docs/runbooks/birmingham-heading-links-kept.md --expect-hide <N> --expect-keep <K> --save "$RUN/out/heading-links-saved.json" --yes
    venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md
    venv/bin/python scripts/hide_heading_links.py no-item --city birmingham --rulings docs/runbooks/birmingham-votes-no-item.md --expect <M> --save "$RUN/out/no-item-saved.json" --yes
    venv/bin/python scripts/hide_heading_links.py check --city birmingham --by-year

`<N>` and `<K>` are the two figures at the end of the listing's first line (` to hide=<N> to keep=<K>`); `<M>` is the dry run's `would mark=<M>`, and the writing line is left out when it is 0. The last `check` is expected to print `an active link to a heading=0` and `check: ok` and exit 0. Then, for each year:

    venv/bin/python scripts/match_agenda_text.py dry-run --city birmingham --since 2022-01-01 --until 2022-12-31 --cache "$RUN/agendas" --out "$RUN/out/agenda-plan-2022.jsonl" > "$R/agenda-dry-run-2022.txt"; echo "exit=$?" >> "$R/agenda-dry-run-2022.txt"
    venv/bin/python scripts/match_agenda_text.py apply --city birmingham --since 2022-01-01 --until 2022-12-31 --cache "$RUN/agendas" --applied "$RUN/out/agenda-applied-2022.jsonl" --yes > "$R/agenda-apply-2022.txt"; echo "exit=$?" >> "$R/agenda-apply-2022.txt"

Observed by the M2 session on 2026-12-28, 11:25 to 11:31 UTC; the whole output of the six lines of the hide is `docs/research/2026-12-28-vote-linking-pilot/hide-on-the-copy.txt` and of the agenda lines the files named above. `<N>` was 533, `<K>` 3 and `<M>` 2. The first `check` exited 4 (`check: FAILED`, `an active link to a heading=536`), which is the expected starting state; the last printed `an active link to a heading=0` and `check: ok` and exited 0. The dry runs ended `exit=0` (2022), `exit=4` (2016, after `STOP: unmatched share 5.53% is above 5%`) and `exit=0` (2010); the `apply` line was run for 2022 and 2010 and ended `meetings applied=48 faulted=0 rows updated=2360 items inserted=0 rows left alone by the guard=0` and `meetings applied=50 faulted=0 rows updated=2018 items inserted=0 rows left alone by the guard=0`, each `exit=0`; the same line a second time, with `--applied` naming a new file, ended `meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0` for both years and made no file. The agenda commands wrote nothing to standard error.

For M3 and later, what the copy is after M2. Its links: 533 hidden with `deactivated_reason = 'heading'`, 3 manual, 6,296 active; two votes of 2016 carry `no_item_reason = 'procedural'`. Its items: 2,360 rows of 2022 and 2,018 of 2010 hold a description and the agenda's title after their marker; no row of 2016 holds a description, and 123 titles of 2016 hold mis-decoded signs (`â€œ`, `Â§`); 85 rows of 2010 and 58 of 2022 that are not headings have no description (addenda, floor items, the clerk's corrections); no row was inserted, so every row that is not a heading has a leading marker and `item_number` is still the player's position. One item can stand on two or three rows with the same text. Clip 985 has no item on the copy. The plan files `$RUN/out/agenda-plan-<year>.jsonl` hold rows of every meeting, held ones included, and are not to be opened by eye; `$RUN/out/unmatched-tuning-<year>.jsonl` hold the tuning meetings' unmatched rows alone. To bring the copy back: `pg_restore --clean --if-exists -d "$DATABASE_URL" "$RUN/out/copy-after-hide.dump"` gives the copy after the hide and before the agenda text, and `copy-before-m2.dump` the copy as loaded; neither was run by this session.

M3, M4 and M5, after the guard lines where the command reads the copy:

    venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/agendas" --out-dir "$RUN/out"
    venv/bin/python scripts/vote_pilot.py read --cache "$RUN/minutes" --clip 447 --clip 448 --clip 451 --clip 478 --clip 482 --clip 483 --clip 936 --clip 947 --clip 955 --clip 985 --clip 991 --clip 992 --clip 997 --clip 1008 --clip 1010 --clip 1559 --clip 1602 --clip 1611
    venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2010-01-01 --until 2022-12-31 --cache "$RUN/minutes" --out-dir "$RUN/out"
    venv/bin/python scripts/vote_pilot.py sample-passages --passages "$RUN/out/passages-tuning.jsonl" --out-dir "$RUN/out"

The window 2010-01-01 to 2022-12-31 is safe because the copy holds only the three years.

Observed by the M3 session on 2026-12-28, 11:40 to 11:55 UTC. Its script files are `$RUN/m3-scripts/` (copied to `docs/research/2026-12-28-vote-linking-pilot/m3-scripts/`), each beginning with `guard.sh`, the plan's guard lines; all but `04-agenda-apply-2016.sh` set `PGOPTIONS='-c default_transaction_read_only=on'` after the guard. In order: `01-signs.sh` (the signs the stored titles hold, counted); `02-compare-readonly.sh` (the dry runs of 2022 and 2010 with the code before the mend and with it: the same bytes); `03-dump-and-dry-run-2016.sh` (`pg_dump -Fc` to `$RUN/out/copy-before-m3.dump`, sha256 `6bf0176630b58b1ab64599198806f23917481e247a9e1e338115ca252a26f78a`, then the dry run of 2016, `unmatched=141 of 3310 rows with a marker (4.26%)`, `exit=0`); `04-agenda-apply-2016.sh`, the one write (`meetings applied=49 faulted=0 rows updated=3169 items inserted=0 rows left alone by the guard=0`, `exit=0`; the second apply `rows updated=0`, `exit=0`); `05-figures.sh` (`check: ok`, and the shares with full text); `06-items.sh`, the `items` line above, which printed

    2010: items=2103 headings left out=667 with full text=2018 (96.0%) with a section=2076 (98.7%) consent=1458
    2016: items=3310 headings left out=663 with full text=3169 (95.7%) with a section=3183 (96.2%) consent=2419
    2022: items=2418 headings left out=593 with full text=2360 (97.6%) with a section=2366 (97.8%) consent=2141

with, under each, three `section` lines (the clerk's communications 2, 5, 25; final passage 491, 475, 572; introduction 1,583, 2,703, 1,769), `no section=` 27, 127 and 52, and `meetings with no agenda text=0`; then `wrote: .../items-tuning.jsonl items=3641` and `wrote: .../items-held.jsonl items=4190`, exit 0. Every line printed is in `m3-figures.txt` of the research directory.

For M4 and later, what the copy is after M3. As after M2 (the paragraph above), with one change: the rows of 2016 now hold the agenda's text. 3,169 of 2016's 3,310 rows that are not headings hold a description and the agenda's title after their marker; 141 do not (125 whose number the agenda does not print, 15 `text_differs`, 1 `tail_differs`). 80 titles of 2016 still hold a mis-decoded sign (45 headings, 35 unmatched rows); no row with a description does. No row was inserted in any year. The links, the two `no_item_reason` values and `check --by-year` are as after M2 (`linked=639 (41.2%)`, `check: ok`). The database is 63,002,303 bytes. To bring the copy back to the state before M3's write: `pg_restore --clean --if-exists -d "$DATABASE_URL" "$RUN/out/copy-before-m3.dump"` (not run by this session); the old values of each changed row of 2016 are in `$RUN/out/agenda-plan-2016-with-the-mend.jsonl`. The files M3 leaves under `$RUN/out/`: `items-tuning.jsonl` (3,641 lines, 74 meetings, all `tuning`; a session may open it) and `items-held.jsonl` (4,190 lines of `held_out` and `reserve` meetings; no session opens it until part two's rules are frozen), `agenda-plan-2016-with-the-mend.jsonl` and `m3-compare/plan-*.jsonl` (every meeting's rows: not opened by eye), and `agenda-applied-2016.jsonl`. M4 needs no database: `read` takes its minutes from `$RUN/minutes`.

Observed by the M4 session on 2026-12-28, 12:18 to 12:29 UTC. The `read` line above, with its 18 `--clip` arguments, printed

    texts=18 votes=264
    declared=264 declared result=264 differs from the count=3
    opens a document=191 with a number=159 motion=259 caption=173
    takes an earlier vote's unit=72 no unit=1
    two or more introductions=4 first and last heading differ=1
    roles: adoption=176 amend=6 consent_block=18 defer=3 procedural=1 reconsider=0 substitute=0 unanimous_consent=60 unknown=0
    units=191 with more than one vote=68
    unanimous consent declared failed though its count passes=1
    a tally inside the passage that was not read=3
    passage chars under 600=68 600 to 1499=80 1500 to 4999=78 5000 and over=38 median=1231

and exited 0: every figure the author gave is the figure printed. `bash docs/research/2026-12-28-vote-linking-pilot/m4-scripts/01-read.sh > docs/research/2026-12-28-vote-linking-pilot/m4-figures.txt` ran the same command over the three fixtures and over the cached minutes of each year's tuning and held meetings, the clips taken from `$RUN/out/meetings.txt`; the tuning meetings of the three years together printed `texts=62 votes=779`, `declared=778 declared result=776 differs from the count=18`, `opens a document=560 with a number=472 motion=760 caption=498`, `takes an earlier vote's unit=213 no unit=6`, `two or more introductions=11 first and last heading differ=2`, `roles: adoption=509 amend=9 consent_block=62 defer=8 procedural=6 reconsider=0 substitute=0 unanimous_consent=176 unknown=9`, `units=560 with more than one vote=195`, `unanimous consent declared failed though its count passes=2`, `a tally inside the passage that was not read=3`, `passage chars under 600=207 600 to 1499=231 1500 to 4999=220 5000 and over=121 median=1186`. M4 wrote nothing under `$RUN` and read no database.

For M5, what the reader gives and what it does not. `read_passages(text)[i]` is the reading of `parse_minutes(text).votes[i]`; a pairing that finds a stored vote's parsed vote by its `tally_start` finds its passage by the same index, and `VotePassage.end` is that `tally_start`. M5 writes "every field of the `VotePassage` but `text`", which now takes in `span_start`, `declared_end`, `introductions` and `unread_tallies`; `minutes[span_start:declared_end]` is the vote's whole stretch, tally and declaration included, should the sheet want it. `unit` is an index into the same list and may name a vote whose own `unit` is -1 (a procedural vote whose passage opened the document) or a vote no stored row pairs with; `unit_vote_id` is then null by the plan's wording. A consent agenda's passage is long (109,586 characters in clip 985), and the reader gives it whole. A passage with `unread_tallies` above 0 holds another vote's motion, tally and declaration before its own (three in the tuning meetings; clip 985's vote 4 is one, and that clip stores nine votes where the reader gives eight). The motion can begin with the tail of a signature block and a caption can be the first 400 characters of the recitals (Surprises). `read_texts` and the script's `read` exist; `plan_passages` and `sample_passages` do not. Of the tuning meetings' minutes, this session read by eye clips 478, 985 and 1602, which are among the eight clips M5's sample leaves out, and no other; the nine `unknown` roles and the 18 declared results that differ from their count in the tuning meetings were counted and not read.

Every milestone's tests are run on a throwaway database from a script file that exits unless the database's name begins `docket_test_`, with the whole output kept:

    DATABASE_URL=$(tools/test-db --suffix m1) venv/bin/python -m pytest tests/services/test_pilot_snapshot.py -q -p no:cacheprovider -rfE > /tmp/m1-tests.txt 2>&1; echo "exit=$?"; tail -3 /tmp/m1-tests.txt
    tools/test-db --drop --suffix m1

and every milestone ends with `./tools/verify` on a clean tree.

## Validation and Acceptance

Each code milestone (M1, M3, M4, M5): the new tests are committed failing before the code and pass after it; the removals file the session commits under `tests/removals/birmingham-vote-linking-pilot/` is run by `tools/removal-check` as `skills/plan-execute/SKILL.md` says; `./tools/verify` exits 0 with `all 7 checks passed`, its two pytest totals above the run before by the tests the new files collect, which the session counts and records (the baseline is 5,370 and 1,233, the closing run of step 1's M8 at `0588cf9`).

### M1

`tests/services/test_pilot_snapshot.py` passes, holding the cases the Plan of Work names. Against a throwaway database with no `pilot_snapshot` table, `scripts/pilot_snapshot.py url --run <a directory whose database-url names it>` prints nothing on standard output and exits 3. `scripts/pilot_snapshot.py load` given a `database-url` that names a `docket_test_*` database prints a line beginning `refused:` and exits 3, and a count of that database's meetings is what it was.

Observed by the M1 session on 2026-12-28. The tests: committed failing at `d246ed7` (`41 failed, 1 warning in 0.53s`, each a failing test, none an error of collection), passing from `ca72474`; on the tree of the milestone's last code commit, `ceaa987`, `venv/bin/python -m pytest tests/services/test_pilot_snapshot.py -q -p no:cacheprovider` with `DATABASE_URL` naming the throwaway `docket_test_bc7c121d_m1` that `tools/test-db --suffix m1` built ended `50 passed, 1 warning in 4.29s`. The removal check, `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m1.json`, on that commit with a clean tree: first line `removal-check: commit ceaa98774d94 tree clean | removals tests/removals/birmingham-vote-linking-pilot/m1.json sha256 3db2496efc79 | 105 removals | 1 test sets | timeout 300s`, last line `removal-check: 105 tried: 99 failed a test, 6 survived (6 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0. The six that survive carry their reasons in the file: no year named; a generated column (the eight tables have none); the cross-check of a file's lines against the server's count; the manifest written under another name until it is whole; the files checked before the connection; the loaded rows checked against the manifest's count. Which assertions came after the commit that holds the tests failing is under Surprises & Discoveries.

The safety properties, each with the test of `tests/services/test_pilot_snapshot.py` that fails when it is removed (the removal's label in `m1.json` in brackets). The export reads in one read-only transaction: `test_export_reads_every_table_in_one_read_only_transaction_at_one_snapshot`, in which the export's own cursor tries a write before each table and is refused with no `PGOPTIONS` set, and a meeting another session commits between two tables is not exported ("export: the transaction is declared read-only", "export: the transaction reads at one snapshot"). The export writes nothing and runs in a session that may not write: `test_export_runs_in_a_session_that_may_not_write_and_writes_nothing`, which compares the count of the database's relations and a hash of every row of nine tables before and after. The export never gives the address it read: `test_export_never_gives_the_address_of_the_database_it_reads` (the host, the port, the password and the whole address are in no file, no printed line and no log record, and the manifest and the printed lines hold no `://`) and `test_export_that_cannot_connect_does_not_print_the_address`, for a server that does not answer and for one that refuses the password ("export script: a failure prints the error's class and not what it said", "export script: any error is caught, not only the database's", "export: the source's name is the server's own"). `create` refuses a server that is not this machine: `test_create_refuses_a_server_that_is_not_this_machine_before_it_connects`, four addresses, with the connection function replaced by one that fails the test, and the two tests of `_is_local` ("create: a server that is not this machine is refused" and the eleven "local:" removals). `create` never drops a database outside `docket_pilot_`: `test_drop_never_takes_a_database_whose_name_does_not_begin_docket_pilot`, which hands the one dropping function a database made for the test and finds it still there, and `test_create_refuses_a_name_that_does_not_begin_docket_pilot` ("drop: no database is dropped whose name does not begin docket_pilot_", "create: the name begins docket_pilot_", "create: the name is checked before anything connects"). `load` refuses a database of another name: `test_load_refuses_a_database_of_another_name_before_it_connects` and `test_load_into_the_test_database_is_refused_and_its_rows_are_what_they_were` ("copy address: the name begins docket_pilot_"). `load` refuses a copy that is not empty: `test_a_second_load_is_refused_and_changes_nothing`, `test_a_second_load_is_refused_though_the_first_brought_no_meeting` and `test_load_refuses_a_copy_whose_meetings_table_holds_a_row` (the two "load: a copy ..." removals). `load` refuses files that are not the manifest's: `test_load_refuses_files_that_are_not_the_manifests`, six cases (the six "load: a file ..." and "load: a manifest ..." removals). `url` prints an address only for a loaded copy: `test_url_gives_the_address_of_a_loaded_copy_alone`, `test_url_is_refused_for_a_database_of_another_name_though_it_holds_the_table`, `test_url_is_refused_with_no_address_file_and_with_one_that_is_no_address` and `test_url_is_refused_when_the_copy_does_not_exist` (the "url:" removals and "copy address: the name begins docket_pilot_").

The two commands of the acceptance, run by hand on throwaway databases. `scripts/pilot_snapshot.py url --run <a directory whose database-url names docket_pilot_t_m1check, created and not loaded>` printed `refused: the database docket_pilot_t_m1check holds no pilot_snapshot table: it is not loaded; `load` fills it` on standard error and exited 3; for a directory whose `database-url` names `docket_test_bc7c121d_m1`, which has no such table either, it wrote 0 bytes to standard output and exited 3. `scripts/pilot_snapshot.py load --run <that directory> --from <an export>` printed `refused: the database <path>/database-url names, docket_test_bc7c121d_m1, does not begin docket_pilot_` and exited 3, and `SELECT count(*) FROM meetings` on that database printed 5 before and 5 after.

`./tools/verify` at `ceaa987`, tree clean, exit 0:

    verify: pytest tiers run with -n auto on 8 cores.
    verify: running unit+web+services: venv/bin/python -m pytest tests/unit tests/web tests/services -q -p no:cacheprovider -n auto --dist loadfile
    5420 passed, 5 skipped, 4 xfailed, 10 warnings in 46.97s
    verify: running integration: venv/bin/python -m pytest tests/integration -q -p no:cacheprovider -n auto --dist loadfile
    1233 passed, 17 warnings in 27.52s
    verify: running judge-fixtures: tools/fixtures/judge/run
    verify: running workflows: tools/check-workflows
    verify: running transcriber: venv/bin/python -m pytest transcriber/tests -q -p no:cacheprovider
    verify: running plans: tools/check-plans
    verify: running removal-check-fixtures: tools/fixtures/removal-check/run
    verify: test-db ... ok (0s) <the throwaway database>
    verify: unit+web+services ... ok (49s)
    verify: integration ... ok (28s)
    verify: judge-fixtures ... ok (0s)
    verify: workflows ... ok (1s)
    verify: transcriber ... ok (10s)
    verify: plans ... ok (1s)
    verify: removal-check-fixtures ... ok (19s)
    verify: 109s of the 480 s budget (AGENTS.md Commands).
    verify: all 7 checks passed in 109s.

The two pytest totals are 5,420 and 1,233: the first is above the starting run's 5,370 by the 50 cases `tests/services/test_pilot_snapshot.py` collects, and the second is unchanged, the milestone adding no integration test.

### M2

After the hide, `check --city birmingham --by-year` against the copy prints `an active link to a heading=0` and `check: ok` and exits 0. `docs/research/2026-12-28-vote-linking-pilot/` holds `README.md`, `counts-p1-p5.txt`, `unmatched-reading.md` and, for each of 2010, 2016 and 2022, `agenda-dry-run-<year>.txt` ending `exit=0` or `exit=4`. For each year that ended `exit=0`, `agenda-apply-<year>.txt` exists and ends `exit=0`, and the second apply's totals line reads `rows updated=0 items inserted=0` (expected from `docs/specs/item-text.md`, "A second apply changes nothing"; what it prints is recorded). The README's section "The item side" states every figure the Plan of Work lists, each beside the file and line it was read from. `git diff --stat` over the milestone shows no file under `src/` or `scripts/`.

Observed by the M2 session on 2026-12-28. After the hide, `check --city birmingham --by-year` against the copy printed `an active link to a heading=0`, `an active link and a no-item reason=0`, `an active link that carries a reason=0` and `check: ok`, exit 0 (`hide-on-the-copy.txt`), and the same again after the agenda text was written (`m2-figures.txt`). The research directory holds `README.md`, `counts-p1-p5.txt`, `unmatched-reading.md`, `agenda-dry-run-2010.txt` (last line `exit=0`), `agenda-dry-run-2016.txt` (`exit=4`) and `agenda-dry-run-2022.txt` (`exit=0`). For the two years that ended `exit=0`, `agenda-apply-2010.txt` and `agenda-apply-2022.txt` end `exit=0`, and the second apply's totals line, in `agenda-apply-<year>-second.txt`, reads `meetings applied=0 faulted=0 rows updated=0 items inserted=0 rows left alone by the guard=0` for both, `exit=0`. The README's section "The item side" states each figure the Plan of Work lists beside its file. `git diff --stat 6b065f5 HEAD -- src scripts tests` at the commit that holds the evidence, `98ce5b1`, printed nothing: the milestone changes 28 files, the plan and 27 under `docs/research/2026-12-28-vote-linking-pilot/`.

One carve-out against the Plan of Work, none against this acceptance: the agenda text of 2016 is not on the copy, because that year's dry run stopped and the plan's own decision is that nothing is then written. M3's item file will show 2016 with no full text.

`./tools/verify` at `98ce5b1`, tree clean, exit 0 (2026-12-28 11:37Z): `5420 passed, 5 skipped, 4 xfailed, 10 warnings in 46.10s`; `1233 passed, 17 warnings in 27.84s`; `verify: test-db ... ok (0s)`, `unit+web+services ... ok (49s)`, `integration ... ok (28s)`, `judge-fixtures ... ok (1s)`, `workflows ... ok (0s)`, `transcriber ... ok (11s)`, `plans ... ok (0s)`, `removal-check-fixtures ... ok (21s)`; `verify: 110s of the 480 s budget (AGENTS.md Commands).`; `verify: all 7 checks passed in 110s.` The two pytest totals are M1's closing totals, the milestone adding no test.

### M3

`item_sections` of the three fixture agendas gives: clip 482, items 1 to 30 `INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS`; clip 985, items 1 to 6 `CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE` and 7 to 69 the introduction heading; clip 1602, items 1 to 6 final passage, 7 to 31 introduction, 32 and 33 `COMMUNICATIONS FROM THE CITY CLERK`. `items` on the copy prints one line per year, writes the two files, and no line of either file is a heading (a test asserts it on seeded rows; on the copy, `jq -r 'select(.marker == null and (.description // "" | test("\\S") | not)) | .item_id' "$RUN/out/items-tuning.jsonl" | wc -l` prints 0).

Observed by the M3 session on 2026-12-28. The tests, on the throwaway `docket_test_bc7c121d_m3` of `tools/test-db --suffix m3`: of the mend, committed failing at `858ae34` (`34 failed, 195 passed` over `tests/unit/test_agenda_match.py` and `tests/services/test_agenda_text.py`) and passing from `2faf8ce`; of `item_sections` and the item file, committed failing at `85b87f4` (`10 failed, 76 passed` in `tests/unit/test_agenda_parser.py`, `9 failed, 1 passed` in `tests/services/test_vote_pilot.py`) and passing from `3213f6c`; at `856a5f7` the four files ended `325 passed, 1 warning in 15.08s`. `item_sections` of the three fixtures gives exactly the sections stated above (`test_item_sections_of_a_whole_agenda`, three cases, each of which checks the fixture's sha256). The removal check, `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m3.json`, on `856a5f7` with a clean tree: first line `removal-check: commit 856a5f70bd2a tree clean | removals tests/removals/birmingham-vote-linking-pilot/m3.json sha256 fb350dc78f3b | 37 removals | 4 test sets | timeout 300s`, last line `removal-check: 37 tried: 37 failed a test, 0 survived (0 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0 (11:58Z). The 37: fifteen of the mend, six of `item_sections`, fourteen of the service and two of the script. Which assertions and seed rows came after the commits that hold the tests failing is under Surprises & Discoveries.

On the copy: `items` printed one first line for each of 2010, 2016 and 2022 (quoted under Concrete Steps), wrote the two files (3,641 and 4,190 lines), and exited 0; the `jq` line above printed 0 for the tuning file, and 0 for the held file, which was counted and not opened; every line of the tuning file has `"class": "tuning"`; a second run wrote the same bytes. The research README's sections "The item side again: 2016 with the mend of mis-decoded titles (M3)" and "The item file (M3)" hold the printed lines.

The mend's three conditions, as the directing session set them. A title with no sign is compared as before: for 2022 and 2010 the dry run's plan file and listing are the same bytes with the code of `c72ad8e` and with the mend (`cmp`, on the copy as it stands, read-only), and their unmatched lines are M2's (`58 of 2418 (2.40%)`, `85 of 2103 (4.04%)`). A correctly stored character is not turned into another: `test_mend_leaves_correctly_stored_text_as_it_is` (thirteen texts, a real `Â`, `â` and `Ã` among them), `test_mend_reads_every_mark_windows_1252_or_the_punctuation_block_holds`, `test_mend_reads_text_that_was_misdecoded_twice`, `test_a_second_reading_takes_only_what_the_first_reading_gave` and `test_a_real_letter_the_pdf_does_not_print_is_a_difference`. The stop rule is not changed: `UNMATCHED_STOP_SHARE` and `plan_window` are as they were (`git diff c72ad8e HEAD -- src/docket/services/agenda_text.py` prints nothing), and the new service test seeds one differing row in five and asserts `stop` is true.

One difference from the Plan of Work, none against this acceptance: the mend the directing session placed in `src/docket/services/agenda_text.py` is in `src/docket/analysis/agenda_match.py`, where the comparison is (Decision Log), and so the daily Granicus adapter, which calls the same comparison, reads a stored sign the same way (Surprises).

`./tools/verify` at `1281325`, tree clean, exit 0 (2026-12-28 12:03Z): `5476 passed, 5 skipped, 4 xfailed, 10 warnings in 46.24s`; `1233 passed, 17 warnings in 27.29s`; `verify: test-db ... ok (0s)`, `unit+web+services ... ok (48s)`, `integration ... ok (28s)`, `judge-fixtures ... ok (0s)`, `workflows ... ok (1s)`, `transcriber ... ok (10s)`, `plans ... ok (0s)`, `removal-check-fixtures ... ok (21s)`; `verify: 108s of the 480 s budget (AGENTS.md Commands).`; `verify: all 7 checks passed in 108s.` The first total is above M2's 5,420 by the 56 cases the milestone adds: 35 in `tests/unit/test_agenda_match.py`, 1 in `tests/services/test_agenda_text.py`, 10 in `tests/unit/test_agenda_parser.py` and 10 in `tests/services/test_vote_pilot.py`. The second is unchanged, the milestone adding no integration test.

### M4

`read_passages` of the three fixtures gives these readings, by index. A dash is None.

Clip 478, seven votes:

    0  opens  number 1264-10  unanimous_consent  passed  unit 0
    1  -      -               adoption           passed  unit 0
    2  opens  -               consent_block      passed  unit 2   heading_numbers begin 1265-10, 1266-10, 1267-10
    3  opens  number 10-111   adoption           passed  unit 3
    4  opens  number 10-112   adoption           passed  unit 4   heading_numbers are 10-112, 1197-10
    5  opens  number 1286-10  unanimous_consent  passed  unit 5
    6  -      -               adoption           passed  unit 5

Clip 985, eight votes:

    0  opens  -               consent_block      passed  unit 0
    1  opens  number 1168-16  adoption           passed  unit 1
    2  opens  number 16-125   adoption           passed  unit 2
    3  opens  -               defer              passed  unit 3   declared "the substitute motion to refer the ordinance to the Committee of Whole adopted"
    4  -      -               adoption           failed  unit 3   declared "the ordinance NOT adopted"
    5  opens  number 1169-16  adoption           passed  unit 5
    6  opens  number 1170-16  unanimous_consent  passed  unit 6
    7  -      -               adoption           passed  unit 6

Clip 1602, fourteen votes: 0 opens, 1839-22, `unanimous_consent`, unit 0; 1 opens nothing, `adoption`, unit 0; 2 opens, no number, `consent_block`, unit 2; 3 to 7 each open and are `adoption` with numbers 2065-G, 2066-G, 22-146, 1861-22 and 1862-22, each its own unit; 8 opens, 22-147, `unanimous_consent`, unit 8; 9 opens nothing, `adoption`, unit 8; 10 to 13 each open and are `adoption` with numbers 1863-22 to 1866-22, each its own unit; every declared result `passed`. The declaration of index 4 reads `the ordinance adopted Councilmember Tate absented herself`: the minutes print no full stop a line end follows after `adopted` there, a known residue the test states as it is.

For clip 478, the declaration of index 5 is `the motion to give unanimous consent for adoption of said resolution adopted`; its caption, derived by hand from the passage, begins `RESOLUTION NO. 1286-10 BE IT RESOLVED by the Council of the City of Birmingham that a resolution expressing condolences to the family of Cecil Whitmire` and ends `as if set out in full herein.`; the motion of index 6 begins `Whereupon Councilmember Austin made a motion that said resolution be adopted`.

`scripts/vote_pilot.py read` over the 18 clips prints `texts=18 votes=264`, `declared=264 declared result=264 differs from the count=3`, `opens a document=191 with a number=159 motion=259` followed by a caption count the author did not take, `takes an earlier vote's unit=72 no unit=1`, and roles `adoption=176 amend=6 consent_block=18 defer=3 procedural=1 reconsider=0 substitute=0 unanimous_consent=60 unknown=0`. These are the author's figures, expected and not observed by a session; each line that differs is a Surprises entry that says, from the passages of the three fixtures or from constructed text, which reading is right.

Observed by the M4 session on 2026-12-28. The tests, on the throwaway `docket_test_bc7c121d_m4` of `tools/test-db --suffix m4`: committed failing at `fbe5217` (`94 failed, 10 passed`, the ten being M3's; each a failing test, none an error of collection) and passing from `a6ac52b` (`105 passed`); at `535805a`, with the assertions the removals file asked for, `107 passed, 1 warning in 0.84s`: 88 cases in `tests/unit/test_vote_passage.py` and 19 in `tests/services/test_vote_pilot.py`, 9 of them new. `read_passages` of the three fixtures gives every reading stated above but one: for each of the 29 votes whether it opens a document, its number, its role, its declared result and its unit are the plan's (`test_the_readings_of_a_whole_minutes_text`, three cases, each of which checks the fixture's sha256); the heading numbers of clip 478's votes 2 and 4, the declaration of its vote 5, the caption of its vote 5 from `RESOLUTION NO. 1286-10 BE IT RESOLVED` to `as if set out in full herein.` and the motion of its vote 6 are the plan's; the declaration of clip 985's vote 3 is the plan's. The one: the declaration of clip 1602's vote 4 is `the ordinance adopted`, not `the ordinance adopted Councilmember Tate absented herself`, because that is what the minutes say was declared (Surprises, Decision Log). Of the 29 votes of the fixtures: a declaration, a declared result and a role other than `unknown` for 29; 23 open a document and 6 take an earlier vote's unit, none has no unit; a number for 19 (not for the 3 consent-agenda votes, the 6 that open nothing, and clip 985's vote 3, whose ordinance is introduced with no heading line); a caption for 20 (not for the 3 and the 6); a motion for 28 (clip 1602's vote 13 prints none); `unread_tallies` 1 for clip 985's vote 4 and 0 for the rest.

The constructed cases the Plan of Work names each have a test: `test_a_unanimous_consent_motion_with_a_nay_fails_though_its_count_passes` (four ayes and one nay, count `passed`, declared `failed`), `test_a_declaration_cut_by_a_page_stamp`, `test_the_full_stop_of_a_number_does_not_end_the_declaration`, `test_a_tally_with_no_declaration_before_the_next_tally` (`unknown`, None, and the vote keeps its number and its unit), `test_the_passage_begins_at_the_last_introduction_of_its_span`, and `test_a_procedural_vote_between_the_two_votes_of_a_pair` (units 0, -1, 0). `ROLES` is asserted against the text of migration `053_vote_link_reasons` (`test_every_role_is_a_value_of_the_votes_table`).

The removal check, `tools/removal-check tests/removals/birmingham-vote-linking-pilot/m4.json`, on `535805a` with a clean tree: first line `removal-check: commit 535805a0d516 tree clean | removals tests/removals/birmingham-vote-linking-pilot/m4.json sha256 458478b2dfeb | 105 removals | 2 test sets | timeout 300s`, last line `removal-check: 105 tried: 103 failed a test, 2 survived (2 accepted), 0 timed out, 0 refused. As the file expects.`, exit 0 (12:28Z). The 105: eight of the page stamp, thirteen of the declaration and the span, 32 of the role and the result, eighteen of the introduction, the passage, the numbers and the caption, eleven of the motion, five of the unit and the passage's counts, and eighteen of `read`. The two that survive carry their reasons in the file: the order in which `read` takes the texts, which no total depends on, and the exact edge of a length band, which no fixture passage sits on. Which assertions and seeds came after the commit that holds the tests failing is under Surprises & Discoveries.

`scripts/vote_pilot.py read` over the 18 clips printed the author's figures, each one (Concrete Steps holds the ten lines): `texts=18 votes=264`, `declared=264 declared result=264 differs from the count=3`, `opens a document=191 with a number=159 motion=259`, the caption count the author did not take, 173, `takes an earlier vote's unit=72 no unit=1`, and the roles `adoption=176 amend=6 consent_block=18 defer=3 procedural=1 reconsider=0 substitute=0 unanimous_consent=60 unknown=0`. No line differs, so no line needed a reading.

`git diff --stat 7ec11c5 535805a -- src scripts` shows three files: `src/docket/analysis/vote_passage.py` (new), `src/docket/services/vote_pilot.py` and `scripts/vote_pilot.py`; `src/docket/analysis/minutes_parser.py` and `vote_resolution_extractor.py` are not changed.

`./tools/verify` at `759544d`, tree clean, exit 0 (2026-12-28 12:33Z): `5573 passed, 5 skipped, 4 xfailed, 10 warnings in 47.05s`; `1233 passed, 17 warnings in 27.15s`; `verify: test-db ... ok (0s)`, `unit+web+services ... ok (50s)`, `integration ... ok (27s)`, `judge-fixtures ... ok (1s)`, `workflows ... ok (0s)`, `transcriber ... ok (11s)`, `plans ... ok (0s)`, `removal-check-fixtures ... ok (20s)`; `verify: 109s of the 480 s budget (AGENTS.md Commands).`; `verify: all 7 checks passed in 109s.` The first total is above M3's 5,476 by the 97 cases the milestone adds: 88 in `tests/unit/test_vote_passage.py` and 9 in `tests/services/test_vote_pilot.py`. The second is unchanged, the milestone adding no integration test. No carve-out against this acceptance; the one expected reading the session did not reproduce, the declaration of clip 1602's vote 4, is corrected from the minutes' words and named above.

### M5

`tests/services/test_vote_pilot.py` passes, holding the cases named. On the copy, `passages` prints the nine lines for each of 2010, 2016 and 2022 and for all three; in each year `paired + not found + paired twice + not read` equals `minutes votes`; `$RUN/out/passages-tuning.jsonl` and `passages-held.jsonl` exist and no line of the first has `"class": "held_out"` or `"class": "reserve"` (`grep -c '"class": "tuning"' "$RUN/out/passages-tuning.jsonl"` equals `wc -l`). `sample-passages` writes a TSV of at most 120 rows, 30 in each year's stratum unless a year has fewer, none from the eight clips, and a second run's file is byte for byte the first's (`cmp`). The README's section "The vote side" holds the printed lines and says which of the three promotion rules hold.

### M6

`docs/research/2026-12-28-vote-linking-pilot/passage-sample.tsv` has `right`, `wrong` or `cannot tell` in `proposed` and a quotation in `quote` on every row (`awk -F'\t' 'NR > 1 && ($12 == "" || $14 == "")' passage-sample.tsv | wc -l` prints 0), `wrong_fields` on every `wrong` row, and an empty `operator` column. Every quotation is in the minutes text of its row's clip, white space made single; the session checks each with a few lines of Python over `$RUN/minutes/` and records the count that matched. `passage-sample.md` is beside it. `git diff --stat` over the milestone shows no file under `src/` or `scripts/`.

### M7

`awk -F'\t' 'NR > 1 && $15 != "right" && $15 != "wrong"' docs/research/2026-12-28-vote-linking-pilot/passage-sample.tsv | wc -l` prints 0 before the session starts its work. The README holds the three closing sections, and its count of the operator's `right` rows in the year stratum is the count that `awk` gives. `grep -c "read_passages" docs/specs/votes.md` and `grep -c "item_sections" docs/specs/item-text.md` each print 1 or more. `docs/DEBT.md` holds the dated sentences and the new rows. `tools/check-plans` prints `ok` for this plan, and `./tools/verify` passes.

### The operator and the directing session

Before M1: the worktree's `venv/`, and counts P1 to P5. After M1: the export, the load and the two fetches, with what each printed pasted under Surprises & Discoveries. After M6: the ruling. No step follows the merge: this plan changes nothing on production and deploys nothing.

## Idempotence and Recovery

Nothing in this plan writes to production; the export runs in a transaction declared read-only, under a session that may not write.

The copy is disposable. `create --replace` drops and rebuilds it, `load` fills it from the saved files, and the M2 commands bring it to the same state again, since the hide and the agenda apply read their inputs from committed rulings and cached documents. A milestone that fails half way on the copy is retried the same way. A second `load` into a filled copy is refused, not merged. The export refuses a directory that holds a manifest, so the snapshot the pilot stands on is not written over; a new export goes to a new directory, and every figure recorded before it is then dated to the old one.

The fetches never ask twice for a file the cache holds, and record a meeting they could not fetch so that it is asked again only with `--retry-skipped`.

The hide on the copy saves the rows it changes and prints `nothing to do` on a second run, as step 1 built it. The agenda apply is guarded on the old title and description and changes nothing on a second run.

The sample is a function of the passages file: the same file gives the same rows. If the passages file changes after M6 has read the sample (a reader mended), the sample is drawn again and the old TSV is kept beside the new under another name, not written over.

If a session opens a held file by mistake, it says so under Surprises & Discoveries with what it read. The directing session then decides, in the Decision Log, whether the `held_out` class is spoiled and `reserve` takes its place.

When the pilot is over (after part two), the copy is dropped with `dropdb docket_pilot_votes` and the run directory is kept or removed at the operator's word; steps 2 and 3 can reuse its documents.

## Artifacts and Notes

The five commands on throwaway databases, as the M1 session ran them on 2026-12-28 (`$SRC` a `docket_test_*` database, `$RUN` a scratch directory; `==` lines are the script's own labels, standard error is shown with standard output, and the lines of the seeding, of two listings of files and of the two acceptance commands, which Validation and Acceptance quotes, are left out; the three lines after `guard passed` are `SELECT count(*)` of the copy's `meetings` and `municipalities` and its `pilot_snapshot` row):

    == create
    created: docket_pilot_t_m1check on this machine, its schema built by the migration runner
    wrote: <RUN>/database-url
    exit=0
    == create again, no --replace
    refused: the database docket_pilot_t_m1check exists; --replace drops it and builds it again
    exit=3
    == create against a server that is not this machine
    refused: the server DATABASE_URL names is not this machine; the copy is made on this machine only
    exit=3
    == url before the load
    refused: the database docket_pilot_t_m1check holds no pilot_snapshot table: it is not loaded; `load` fills it
    exit=3
    == export, read-only session
    municipalities rows=1
    council_members rows=12
    meetings rows=4
    agenda_items rows=2
    votes rows=3
    member_votes rows=0
    vote_agenda_items rows=0
    minutes_texts rows=0
    links left out, their item not in the export=0
    exported: 8 tables from docket_test_bc7c121d_m1 as of 2026-12-28T10:52:28Z to <RUN>/snapshot
    exit=0
    == export again into the same directory
    refused: <RUN>/snapshot already holds a manifest; a new export goes to a new directory
    exit=3
    == export, unknown city
    no municipality with slug 'no_such_city'
    exit=2
    == export, a server that does not answer
    export failed: OperationalError; what the error said is withheld, so that the address of the database read is never printed
    exit=1
    == load
    cleared: council_members rows=32 (rows the migrations seeded)
    cleared: districts rows=20 (rows the migrations seeded)
    cleared: mayoral_terms rows=2 (rows the migrations seeded)
    cleared: municipalities rows=4 (rows the migrations seeded)
    cleared: priority_badges_config rows=4 (rows the migrations seeded)
    municipalities rows=1
    council_members rows=12
    meetings rows=4
    agenda_items rows=2
    votes rows=3
    member_votes rows=0
    vote_agenda_items rows=0
    minutes_texts rows=0
    set NULL: council_members.district_id rows=9 (districts is not in the export)
    set NULL: meetings.calendar_event_id rows=0 (city_calendar_events is not in the export)
    set NULL: meetings.hidden_by rows=0 (admin_users is not in the export)
    set NULL: meetings.type_locked_by rows=0 (admin_users is not in the export)
    loaded: 8 tables from docket_test_bc7c121d_m1 as of 2026-12-28T10:52:28Z
    exit=0
    == load again
    refused: the database docket_pilot_t_m1check is not empty: it holds meetings or a snapshot; `create --replace` builds it again
    exit=3
    == meetings
    exit=0
    2010-08-24 clip 478 council tuning items=1 minutes votes=1 video votes=0 agenda link=yes minutes link=yes
    2016-04-12 clip 952 council held_out items=1 minutes votes=1 video votes=0 agenda link=yes minutes link=yes
    2016-04-19 clip 953 council reserve items=0 minutes votes=0 video votes=0 agenda link=yes minutes link=yes
    2022-09-13 clip 1602 council tuning items=0 minutes votes=1 video votes=0 agenda link=yes minutes link=yes
    2010: meetings=1 held_out=0 reserve=0 tuning=1 votes=1
    2016: meetings=2 held_out=1 reserve=1 tuning=0 votes=1
    2022: meetings=1 held_out=0 reserve=0 tuning=1 votes=1
    == the guard lines
    guard passed for docket_pilot_t_m1check
    4
    1
    1|docket_test_bc7c121d_m1|[2010, 2016, 2022]
    exit=0
    == guard lines against a run directory that is not a loaded copy
    refused: the database <RUN>/acc/database-url names, docket_test_bc7c121d_m1, does not begin docket_pilot_
    exit=1

The seeded meeting of 2018 is in no file and no line. The databases the run made were dropped at its end, and `SELECT count(*) FROM pg_database WHERE datname LIKE 'docket_pilot%'` then printed 0.

The forms of the declaration over the 496 votes of the 33 cached texts, leading `the`, `said` and `above` removed and the target of a motion to refer or defer elided (the author's count):

    236 resolution adopted
     79 ordinance adopted
     67 motion to give unanimous consent for adoption of resolution adopted
     32 resolutions and ordinances adopted
     25 motion to give unanimous consent for adoption of ordinance adopted
     12 resolution adopted as amended
     10 motion to amend resolution adopted
      4 ordinance NOT adopted
      4 resolution NOT adopted
      3 motion to approve application NOT adopted and resolution adopted
      2 motion to go into executive session adopted
      2 ordinance not adopted and held over to regular meeting on Tuesday, April 19, 2016 at 9:30 ...
      and one each of some fifteen more, among them: motion to give unanimous consent NOT granted;
      substitute motion to refer ... adopted; motion to go into recess adopted; ordinance not adopted
      due to item being an item of permanent operation ...; and five with a page stamp inside the sentence

How passages end, over the 105 votes of eight tuning meetings (digits masked): `Whereupon <member> made a motion that said resolution be adopted, which motion was seconded by <member>, and upon the roll being called, the vote was as follows:` (18); `... that unanimous consent be granted to adopt said resolution, which motion was seconded ...` (17); `... was read by the City Clerk, whereupon <member> moved its adoption which motion was seconded ...` (16, and 9 more with `Deputy City Clerk`); `... consent having been previously granted, <member> moved their adoption ...` (8, the consent agenda). How documents are introduced: `The following resolution was introduced by <member>:` (42), `The following ordinance was introduced by <member>:` (18), `The following resolutions and ordinances designated as Consent Agenda items were introduced by <member>:` (8), `The following ordinance which was first introduced and read at the regular meeting on <date> ...` (several forms), `The following ordinance was picked up from the table.` (2).

The passage of vote index 4 of clip 478, which shows why the first heading is the document's own: it opens `The following ordinance which was first introduced and read at the regular meeting on Tuesday, August 3, 2010 ... was called up by the Presiding Officer`, then `ORDINANCE NO. 10-112`, `AN ORDINANCE TO ADOPT THE TECHNICAL CODES`, and some lines on, inside a recital, `RESOLUTION NO. 1197-10`.

## Interfaces and Dependencies

No new library. `psycopg2`'s `copy_expert` for the export and the load; `hashlib` for the class and the checksums; the repository's `parse_minutes`, `votes_as_first_read`, `heading_numbers`, `_find_vote`, `parse_agenda`, `_ITEM_MARKER_RE`, `_SECTION_HEADINGS`, `leading_marker` and `is_heading`.

In `src/docket/services/pilot_snapshot.py`:

    COPY_PREFIX = "docket_pilot_"
    COPY_NAME = "docket_pilot_votes"
    TABLES = ("municipalities", "council_members", "meetings", "agenda_items", "votes", "member_votes", "vote_agenda_items", "minutes_texts")

    def meeting_class(external_id: str) -> str: ...            # 'held_out' | 'reserve' | 'tuning'
    def create_copy(run_dir: Path, *, replace: bool = False, name: str = COPY_NAME) -> str: ...   # the database's name
    def export_snapshot(slug: str, years: Sequence[int], out_dir: Path) -> dict: ...   # the manifest
    def load_snapshot(run_dir: Path, from_dir: Path) -> dict: ...
    def copy_url(run_dir: Path) -> str: ...                      # raises NotTheCopy
    def list_meetings(run_dir: Path) -> dict: ...

    class Refused(Exception): ...
    class NotTheCopy(Refused): ...

`scripts/pilot_snapshot.py` exits 0, 1 for an export that failed, 2 for an unknown city or a usage error, 3 for a refusal. As built, `export_snapshot` returns the manifest with the keys `exported_at`, `source_database`, `server_version`, `highest_migration`, `slug`, `years`, `links_left_out` and `tables` (for each table `columns`, `rows`, `sha256`); `load_snapshot` returns `{"database", "source_database", "exported_at", "cleared", "tables", "nulled"}`; `list_meetings` returns `{"meetings", "years"}`; and the copy's table is `pilot_snapshot (id integer PRIMARY KEY, loaded_at timestamptz NOT NULL DEFAULT now(), manifest jsonb NOT NULL)`.

In `src/docket/analysis/agenda_parser.py`: `def item_sections(text: str) -> dict[str, str | None]`.

In `src/docket/analysis/agenda_match.py` (M3): `def mend_misdecoded(text: str) -> str`, pure; the comparison reads the stored title through it and no other caller exists.

As built (M3), `list_items` returns `{"tuning": [item, ...], "held": [item, ...], "years": {<year>: {"items", "headings", "full_text", "with_section", "consent", "sections": {<heading>: <n>}, "meetings_no_text"}}}`, each item the twelve fields of the item file in that order, `printed_number` a string or null, `position` from 1. `scripts/vote_pilot.py items` exits 0, and 2 for an unknown city.

In `src/docket/analysis/vote_passage.py`: `VotePassage` and `read_passages(text: str) -> list[VotePassage]`, as M4 gives them, and `ROLES`, the nine values of the CHECK on `votes.vote_role` in migration `053_vote_link_reasons`: `adoption`, `unanimous_consent`, `amend`, `substitute`, `defer`, `reconsider`, `consent_block`, `procedural`, `unknown`. A test asserts the tuple against the migration's text.

As built (M4), `VotePassage` is a frozen dataclass whose fields are, in order: `index`, `span_start`, `start`, `end`, `declared_end`, `text`, `opens_document`, `introductions`, `unread_tallies`, `heading_numbers` (a tuple), `number`, `caption`, `motion_text`, `declared_text`, `declared_result`, `role`, `unit`. Every offset is an offset in the minutes text given. A field that was not read is None (`number`, `caption`, `motion_text`, `declared_text`, `declared_result`), `unknown` (`role`) or -1 (`unit`). The module also names `DECLARATION_REACH = 400`, `MOTION_REACH = 1500`, `MOTION_MAX = 600` and `CAPTION_MAX = 400`. `read_texts` returns `{"texts", "votes", "declared", "declared_result", "differs_from_count", "opens_document", "with_number", "motion", "caption", "earlier_unit", "no_unit", "two_introductions", "heading_differs", "roles": {<each of ROLES>: <n>}, "units", "units_with_more_votes", "consent_failed_against_count", "unread_tallies", "passage_chars": {"under_600", "600_to_1499", "1500_to_4999", "5000_and_over", "median"}}` and raises ValueError for a clip named whose text is not cached; `scripts/vote_pilot.py read` exits 0, and 2 for that.

In `src/docket/services/vote_pilot.py`:

    AUTHOR_READ_CLIPS = ("478", "482", "483", "955", "985", "991", "1602", "1611")

    def list_items(slug: str, since: date, until: date, cache_dir: Path) -> dict: ...
    def read_texts(cache_dir: Path, clips: Sequence[str] | None = None) -> dict: ...
    def plan_passages(slug: str, since: date, until: date, cache_dir: Path, clips: Sequence[str] | None = None) -> dict: ...
    def sample_passages(passages: Iterable[dict]) -> list[dict]: ...

`scripts/vote_pilot.py` has the commands `items`, `read`, `passages` and `sample-passages`; part two adds its own beside them. It writes to no database: every transaction of the service is declared read-only.

The files part two reads, all under `$RUN/out/`: `items-tuning.jsonl`, `items-held.jsonl`, `passages-tuning.jsonl`, `passages-held.jsonl`, with the fields M3 and M5 give. The sample files, under `docs/research/2026-12-28-vote-linking-pilot/`: `passage-sample.tsv` and `passage-sample.md`.

## Open questions for the operator

Each has the default the plan takes if it is not answered.

1. Which meeting of each pair holds the wrong minutes: clip 953 (2016-04-19) or 952 (2016-04-12), and clip 454 (2010-03-30) or 453 (2010-03-23)? Default: nobody knows, all four meetings are left out of every sample and counted apart.
2. The sample sizes and the reader's threshold: 90 passages by year and up to 30 rare ones now, at least 86 of the 90 right for the reader to go to part two unmended; in part two a tuning sample of 200 links, then a held-out sample of 180 links and 60 unlinked votes. Default: as written. Some 120 rows to rule on in this plan and some 440 in part two.
3. May the directing session run the read-only export against production and the two fetches (about 275 requests to the city, two seconds apart) at the operator's standing word, as it ran step 1's read-only listing? Default: yes, and it records what each printed.
4. The copy carries step 1's proposed rulings (17 `keep`, 23 `procedural`) though the operator has not approved them. Default: yes; they bind nothing on production.
5. What `caption` should hold for a Birmingham vote. Default: the opening of the vote's document, as the Decision Log gives it; the sample shows the operator what that reads like before anything is stored.

## Revision notes

2026-12-28 (UTC), authored. Nothing revised.

2026-12-28 (UTC), the M1 session. M1 executed. Added, and nothing of the author's reworded: the session's entries under Surprises & Discoveries and the Decision Log; an "As built" paragraph at the end of Plan of Work M1; under Concrete Steps, what the directing session's lines printed on throwaway databases, three things for the directing session and what M2 finds on the copy; the observed acceptance under Validation and Acceptance M1; the transcript under Artifacts and Notes. Changed in Interfaces and Dependencies, because the code is the fact: `create_copy` takes `name` and returns the database's name, and the script has a fourth exit status, 1.

2026-12-28 (UTC), the M2 session. M2 executed. Added, and nothing of the author's reworded: the session's entries under Surprises & Discoveries and the Decision Log; an "As run" paragraph at the end of Plan of Work M2; under Concrete Steps, what M2's lines printed and what the copy is after M2; the observed acceptance under Validation and Acceptance M2. The author's date for clip 985 (2016-09-13) is wrong and is left as written, with the correction under Surprises: the meeting is of 2016-06-28.

2026-12-28 (UTC), the directing session, after M2. M3's scope extended by a Decision Log entry: the agenda-text comparison mends mis-decoded stored titles, and 2016's dry run and apply are run again on the copy. Added: one Surprises entry (the count on production) and that Decision Log entry. Nothing reworded.

2026-12-28 (UTC), the M3 session. M3 executed, the mend and 2016's second run first. Added, and nothing of the author's or of an earlier session reworded: the session's entries under Surprises & Discoveries and the Decision Log; an "As built" paragraph at the end of Plan of Work M3; under Concrete Steps, what M3's lines printed and what the copy is after M3; the observed acceptance under Validation and Acceptance M3; two paragraphs under Interfaces and Dependencies (`mend_misdecoded`, and what `list_items` returns). The mend is in `src/docket/analysis/agenda_match.py`, not in the service the directing session's entry names, because the comparison is there (Decision Log).

2026-12-28 (UTC), the M4 session. M4 executed. Added, and nothing of the author's or of an earlier session reworded: the session's entries under Surprises & Discoveries and the Decision Log; an "As built" paragraph at the end of Plan of Work M4; under Concrete Steps, what M4's lines printed and what M5 should know of the reader; the observed acceptance under Validation and Acceptance M4; a paragraph under Interfaces and Dependencies (the fields of `VotePassage` and what `read_texts` returns). One expected reading of the author's is corrected by a Surprises entry and left as written where it stands: the declaration of clip 1602's vote 4. The reader has four fields and five rules the plan's text does not, each a Decision Log entry.
