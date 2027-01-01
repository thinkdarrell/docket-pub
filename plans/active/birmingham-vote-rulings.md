# Birmingham vote rulings: every vote the rules leave is read twice, blind, with the minutes' and the agenda's words quoted and checked, in per-year files the operator approves and applies as manual links; held meetings are sealed and score the rules

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

After the rematch of plan `birmingham-vote-rematch` (step 4) the rules will have linked some of Birmingham's 5,443 waiting votes; the rest are in a queue, each with a reason and a suggestion. The operator's goal is that every one of the 10,520 votes is linked to the item it decided, ruled to have no item, or listed with a reason, that a held-out sample of 300 links is at least 97% right and at least 95% for each automated method, and that of 100 votes left unlinked or ruled no item at most 5 should have been linked. Rules cannot reach that alone; readings can, if each is made blind, twice, quoting the city's own words, checked by program, and approved by the operator.

After this plan: every Birmingham council meeting has a committed class (held or development) fixed by arithmetic on its clip id before any row was read; the queue of each year is turned into blind sheets; two independent readers of different models read each vote from the minutes and the agenda and write an answer with a quotation from each; a program refuses a quotation that is not in the source; a third reader settles disagreements; the merged readings become a Markdown rulings file per year, one for development meetings and one for held meetings, which the operator approves by merging; an apply writes approved rulings as manual links or no-item marks behind the repository's guards; the readings of held meetings are sealed from every rule-designing session and score the rules once per fixed commit; after two year-batches the repeated misses on development meetings become rules, measured on the sealed set before they are switched on; and the operator's try-it page shows, per year, each vote, the minutes' words, the agenda's words, the ruling and the disagreements, beside the count of votes in each state. It is step 5 of `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md` (revision 5) and the measurement its "Done when" asks for.

How to see it working: the try-it page (`docs/research/2027-01-01-vote-links-finish/try-it/`, republished as an artifact after each year) lists a year's rulings with the quotes; `scripts/vote_rulings.py apply --city birmingham --rulings docs/runbooks/birmingham-vote-rulings/2023.md` on a rehearsal database writes them and `scripts/hide_heading_links.py check --city birmingham` shows them as `linked` and `no item`.

## Progress

- [x] (2027-01-01 18:05Z) M1: the classes file `docs/research/2027-01-01-vote-links-finish/meeting-classes.tsv` (1,032 clips: held 346 unspent and 169 spent, development 515 and 2 twins; sha256 `8b0a5406…7f5f18`), the sealed directories `held/` and `docs/runbooks/birmingham-vote-rulings/`, the conventions file (sha256 `129e3b6e…596b0`, written before any sheet or reading), the research README. Observed: `make_classes.py` printed 1,033 lines (header and 1,032 rows); the per-year split counts are in the README's file; no vote has been read.
- [ ] M2: the aids (`view.py`, `mins.py`, `items.py`, `put.py` under `docs/research/2027-01-01-vote-links-finish/aids/`) adapted to a run directory of queue files and cached minutes and agendas; `put.py` checks both quotations; the reader brief.
- [ ] M3: `scripts/vote_rulings.py`: `sheet` (blind sheets per meeting from a queue file or a whole held meeting), `listing` (the designers' view with candidates and neighbours), `merge` (A, B and C into one table with `differs` and `unsure`), `file` (the per-year rulings Markdown), `apply` (guarded), `check`, `page` (the try-it page's data files); tests.
- [ ] M4: the twins (`D263`): a reader's report on each of the five pairs, proposing which meeting's minutes are another day's, in `docs/research/2027-01-01-vote-links-finish/twins.md`.
- [ ] M5: the first year read (development and held), its two files, the page republished; the operator asked.
- [ ] M6: the second year; then rules from the misses of the two years on development meetings, measured on the sealed set; `D289` rewritten.
- [ ] M7 onward: one milestone per remaining year, newest first, each with its files and the page; a rules milestone after every two years while the queue shrinks.
- [ ] M-final: the held-out scoring at a fixed commit: 300 links across years and methods, 100 unlinked or no-item votes; `GOALS.md`'s known unknown answered; the closing runbook record.

## Surprises & Discoveries

- Observation: the fixes plan's conventions scored the consent method with `yes`/`no` rows about one item; a year batch that reads the consent agenda's vote as one row naming one item cannot score a consent link to another item. The conventions keep the `yes`/`no` rule for the score's sample only (item 7 at their foot), added before the hash was taken.
  Evidence: `conventions.txt`, "A row that asks about one item"; the file was hashed after the addition (`129e3b6e…`), and an earlier draft's hash (`af755af7…`) was never recorded in a commit.

## Decision Log

- Decision: A meeting's class is the pilot's (`meeting_class` in `src/docket/services/pilot_snapshot.py`: `int(md5(clip).hexdigest()[:8], 16) % 4`; 0 `held_out`, 1 `reserve`, 2 and 3 `tuning`), and for this plan `held` is classes 0 and 1 and `development` classes 2 and 3. The classes of every Birmingham clip of 2008 to 2026 are committed in M1 before any vote is read. The years `D289` calls spent (2010, 2016, 2022, 2013, 2018, 2021) keep their class but their held meetings are marked `spent` and count in no score.
  Rationale: Decision `0165`: whole meetings, by arithmetic nobody chose, fixed before reading. The brief asks the split by meeting and the classes committed first.
  Date/Author: 2027-01-01, the author of this plan (Claude).
- Decision: Held meetings are read whole (every minutes vote, linked by a rule or not); development meetings are read from the queue (the votes the rules left). Readings of held meetings are written under paths that contain `held` (`docs/research/2027-01-01-vote-links-finish/held/` and `docs/runbooks/birmingham-vote-rulings/<year>-held.md`), and no session that designs or changes a rule, nor the directing session, opens any path containing `held`; they receive counts from `scripts/vote_rulings.py score`, which prints no row.
  Rationale: The 300-link sample is of links the rules made; to score them a reader must have read them blind, so the held meetings' rule-linked votes are read too. The sealed set then also holds every held ruling the operator must approve, which the operator reads and the designers do not. A rule measured on rows its designer saw is adjusted on, not scored (decision `0176`).
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The two readers of a row are sessions of two different models (reader A the directing session's model, reader B a Sonnet-class model), each alone under one conventions file; the third reader, on differing rows, is a session of the first model that sees both readings. A row counts as agreed only when both answers are the same printed number or both `none`; `unsure` in either note marks the row.
  Rationale: The last measurement's two readers agreed on all 357 rows at about nine seconds a row, so nothing tested a slip both make alike (`0175`). Two models make different slips. Quotations from both sources, checked by program, are the other half of the brief's answer to that weakness.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Every reading carries two quotations, the minutes' and the agenda's, each at most 200 characters copied from the source; `put.py` refuses a reading whose minutes quotation is not in that meeting's minutes text, or whose agenda quotation is not in that meeting's agenda text when the answer is an item (for `none`, the agenda quotation is the nearest item considered or the word `none`, and the note says why). The reader also answers the vote's role from the nine values of `votes.vote_role`.
  Rationale: The brief: quote both and check each by program. The role answer costs the reader nothing (the motion is read anyway) and measures plan `birmingham-vote-passages`' reader on the sealed set (`D277`).
  Date/Author: 2027-01-01, the author (Claude).
- Decision: A rulings line names a vote by a key that needs no production id, `<clip>/<index>/<md5-8>`: the clip, the vote's index among the tallies of the cached minutes (the order `parse_minutes` gives), and the first eight hex characters of the md5 of the stored `raw_text` the reading was made from; where the export gives the production vote id it is written too. The apply resolves the key on the database it runs on and refuses a line whose id and key name two rows.
  Rationale: The readings may be made on a stand-in whose ids are its own (plan `birmingham-vote-passages`, Decision Log) and applied to production later; a content key survives that, and the md5 guards against a row whose text changed since.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The rulings line forms, one Markdown list line per vote, any other line prose:
  `- vote <key> [id <id>] | item <printed number> | <role> | minutes "<quotation>" | agenda "<quotation>" | <note>` and
  `- vote <key> [id <id>] | none | procedural|off_agenda | <role> | minutes "<quotation>" | <note>`.
  An approved item line becomes one `vote_agenda_items` row on the first row by position of the printed number's group (`is_manual` TRUE, `match_method` `ruling`, `association_type` `explicit`, `provisional` FALSE, `match_confidence` 1.0, `excerpt_context` the minutes quotation); an approved `none` line writes `votes.no_item_reason`. A vote with an active link is left alone and listed, unless the line's note begins `replaces link <item id>`, in which case that link is hidden with `deactivated_reason` `ruling` (migration 055 of plan `birmingham-vote-rematch` adds the value) in the same statement.
  Rationale: The form of the two existing rulings files (`docs/runbooks/birmingham-votes-no-item.md`, `birmingham-heading-links-kept.md`), with the quotations the brief asks for. A manual link is shielded from every program (decision `0008`). Replacing a link is a ruling the operator reads in the file.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The order of years is the brief's: the first year is the one whose queue is smallest among the unspent years with cached minutes for every meeting (the page's first version), then newest first. A year's two files are written when both readers have read every row of the year and the third every differing row; the operator is asked and work on the next year does not wait.
  Rationale: The brief: a first version as soon as one year works; work never waits, only production does.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Rules from misses (M6 and later) are designed on the development readings only, by a session that has read none of the held files; a changed rule is scored by `score` on the sealed set at its commit, and switched on (added to `METHODS_ON` of the rematch) only when 20 or more sealed rows of that method show 95% and the whole stays at 97%; the report says so after (the brief's gate, default yes).
  Rationale: Decisions `0175` and `0176`, and the brief.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Reserved ids for this plan: `D302` to `D306`, decisions `0186` to `0189`.
  Rationale: See plan `birmingham-vote-passages`.
  Date/Author: 2027-01-01, the author (Claude).

## Outcomes & Retrospective

(written at the close)

## Context and Orientation

Read `AGENTS.md` and `docs/PRINCIPLES.md` first. Paths are relative to the repository root; commands run there with the checkout's own `venv/`.

What exists. The last measurement of this effort (plan `birmingham-vote-linking-fixes`, merged) left its reading protocol in `docs/research/2026-12-29-vote-linking-fixes/`: `conventions.txt` (how a row is answered: a printed item number or `none`; which motions take an item and which take none, in the operator's words; the consent agenda's rows answered `yes` or `no`; quotations of at most 200 characters), `m6-scripts/` (the aids a reader runs: `view.py` shows rows of a sheet, `mins.py` searches the minutes and shows them at an offset or between tallies, `items.py` lists a meeting's items, `put.py` writes a reading and refuses a quotation not in the minutes), `m9-scripts/reader-brief.txt` (the brief a reader session is started with: the blind order, the forbidden files, the closing report with counts only), and the sample files (`final-sample-blind.tsv` columns `n vote_id clip meeting_date index asks item quote note`). Decision `0176` states the protocol and `0175` the operator's rulings on roles (a failed vote on appointing a nominee takes the appointment's item; closing or reopening nominations and the 2021 motion to affirm the agenda's actions are procedural). `scripts/vote_pilot.py` has `sample-links`, `merge-readings` and `compare-links`, which drew and compared samples on the pilot's local copies; they read the pilot's file layouts and are not reused here, but their code is the model.

The queue. Plan `birmingham-vote-rematch`'s dry run writes `queue-<year>.jsonl`, one line per vote the rules left: `vote_id`, `clip`, `meeting_date`, `index`, `role`, `unit_vote_id`, `state` (`suggestion`, `no_item_suggestion`, `unlinked`, `contradicted`), `method`, `item_ids`, `printed_numbers`, `evidence`, `reason`, `candidates` (five `item_id, printed_number, score, lead`), `neighbours`, `existing`. A reader must see none of `state`, `method`, `candidates`, `evidence` or `existing`; the sheet shows the vote and the meeting's items, nothing of what the program thought.

The sources. The cached minutes (`minutes-<clip>.txt`) and agendas (`<clip>.txt`, beside `<clip>.pdf`) of every Birmingham clip are in the run directory's cache (`/home/user/docket-pub-runs/vote-links/cache/` in the authoring session; the operator's machine has its own), fetched from the city two seconds apart on 2027-01-01. `minutes_url` and `agenda_url` of each clip are in `docs/research/2027-01-01-vote-links-finish/granicus-listing-2027-01-01.json`. Each vote's passage, motion, declaration and unit are on its row after plan `birmingham-vote-passages`; the sheet prints the unit's words (the opening vote's passage) and the vote's own motion, as the fixes plan's sheets did ("What the sheet shows" in its conventions).

The writes. A manual link (`vote_agenda_items.is_manual` TRUE) is never changed by any program (decision `0008`; `_upsert_link` in `src/docket/analysis/vote_matcher.py` returns False for one). `votes.no_item_reason` (`procedural`, `off_agenda`) is written only through a written ruling. `mark_no_item` in `src/docket/services/heading_links.py` is the form of a guarded write (dry run by default, expected count, `FOR UPDATE`, save file opened with `"x"`, the statement repeating every condition, rowcount check, rollback that removes the save file, `nothing to do` the second time). `scripts/hide_heading_links.py check --city birmingham` puts every vote in one state and is run after every apply.

Terms. *Blind*: a reader sees the sheet, the minutes, the items and the agenda, and nothing of what a program proposed, nothing of another reader. *Sealed*: readings of held meetings, which no rule-designing session opens; a program compares them with the rules' proposals and prints counts. *Gold set*: the agreed readings, development and held. *Year batch*: all the votes to read of one year, development and held, read and filed together. *Score*: the share of the rules' links in held meetings that the sealed readings agree with, per method and overall, at one commit of the rules; a method with fewer than 20 read rows has no score.

## Plan of Work

M1. `docs/research/2027-01-01-vote-links-finish/meeting-classes.tsv`: columns `clip`, `meeting_date`, `year`, `class` (`held_out`, `reserve`, `tuning`), `split` (`held`, `development`), `spent` (`yes` for the held meetings of 2010, 2016, 2022, 2013, 2018, 2021, and for clips 952 and 953, 453 and 454 of the twins; else `no`), one row per digit-only clip of the Granicus listing, by a script kept beside it (`make_classes.py`) that imports `meeting_class` from `docket.services.pilot_snapshot`; its sha256 is written in the README and in this plan. The directories `docs/research/2027-01-01-vote-links-finish/held/` and `docs/runbooks/birmingham-vote-rulings/` with a README line each. The conventions file `docs/research/2027-01-01-vote-links-finish/conventions.txt`: the fixes plan's conventions with these changes, listed at its foot: the aids take a run directory, a year and a split; a reading has two quotations and a role; the `none` row's agenda quotation; the key form; held meetings are read whole; a row of a vote the rules linked looks like any other row. Its sha256 is recorded here before M2 begins. The README of the research directory names every file and the page.

M2. The aids under `docs/research/2027-01-01-vote-links-finish/aids/`: `view.py RUN YEAR SPLIT n...` (rows of the sheets), `mins.py RUN YEAR SPLIT clip ...` (`'pattern'`, `--tallies`, `--at`, `--key-lines`, `--agenda 'pattern'`, `--agenda-at`), `items.py RUN YEAR SPLIT clip [words]` (`--full`), `put.py RUN YEAR SPLIT --reader A --rows ROWS n <item|none> <role> '<minutes quote>' '<agenda quote>' '<note>'` (`--list`). Each refuses a clip outside the sheets of that year and split, logs each call to the reader's log, and `put.py` refuses an answer the row does not allow, a role outside the nine values, an empty or over-long quotation, a minutes quotation not in the clip's minutes text, an agenda quotation not in the clip's agenda text when the answer is an item, and writes one TSV line `n key id clip meeting_date index answer role minutes_quote agenda_quote note` to the reader's own file. The reader brief `reader-brief.txt`: the fixes plan's brief with the new paths and the forbidden list widened to every path containing `held` for a development reader, `queue*`, `plan*.json`, `listing*`, the matcher, the rematch service and this plan. Tests in `tests/unit/test_vote_rulings_aids.py` for `put.py`'s refusals (a quotation not in the text, a role outside the list, a row outside the batch).

M3. `scripts/vote_rulings.py` with a service module `src/docket/services/vote_rulings.py` that owns every statement: `sheet --run RUN --year Y --split development|held [--queue FILE] [--whole]` writes `RUN/sheets/<year>-<split>.md` (per meeting: each row's number, key, index, tally, the unit's words with the two-ends rule and offsets, the vote's motion; then the meeting's items by printed number with 300 characters each) and `RUN/sheets/<year>-<split>-rows.tsv` (the keyed table a reader never opens: row, key, id, clip, index, and for the directing session's later comparison the rules' state, method and item); `listing` writes the designers' file with candidates and neighbours for development rows only; `merge --a FILE... --b FILE... [--c FILE...] --out FILE` (every row read by A and B; a differing row needs a C reading or the command exits 2; the output adds `answer` (the agreed answer, or C's), `differs`, `unsure`, `a`, `b`, `c`); `file --merged FILE --out docs/runbooks/birmingham-vote-rulings/<year>[-held].md` writes the rulings file in the line forms of the Decision Log, with a head that says how it was made and its hash; `apply --city --rulings FILE [--expect N --save FILE --yes]` resolves each line (key → meeting by clip, vote by the cached minutes' index and the `raw_text` md5 through `_find_vote`; id checked when given; item by printed number among the meeting's rows, first by position) and writes, in one transaction per rulings file and one statement per kind (links, no-item marks, replaced links), only where the vote still has no active link (or the link the note names), refusing on a wrong `--expect`, saving first, `nothing to do` the second time, and printing per line `linked`, `marked`, `left alone: has an active link`, `not found: <why>`; `check --city` is `hide_heading_links`' check plus a count of `ruling` links and marks; `page --run RUN --city --out DIR` writes `status.json` (the four states from `check`, by rule and by ruling, the date of the database it read, the stages) and `rulings-<year>.json` (one record per merged row: `vote_key`, `meeting_date`, `minutes_url`, `minutes_quote`, `agenda_quote`, `ruling`, `role`, `differs`, `unsure`, `reader_a`, `reader_b`, `reader_c`, `note`, `held`, `by_rule` (the rules' method where the rules linked the same item, else empty)). Tests in `tests/services/test_vote_rulings.py` on the throwaway database: a seeded meeting, a rulings file with an item line, a `none` line, a `replaces link` line and a line for a vote with an active link; the apply writes two rows and a mark, hides one link, leaves one alone, refuses a wrong expect, `nothing to do` the second time; `merge` exits 2 on a differing row with no C.

M4. The twins: for each of the five pairs of `D263` (953/952, 454/453, 1329/1253, 605/600, 576/511), a reader session that opens only the two cached minutes texts reports the date each minutes' heading prints, the first three motions of each, and which clip's minutes are another day's; `twins.md` records the five proposals with the quoted headings for the operator, whose `remove --clip` (the re-read's runbook) is the only apply. Until the operator acts, the ten clips are held out of every apply (`--hold-clips` of the rematch, and `apply` here refuses a line of one of them).

M5. The first year: `sheet` for development (from the queue) and held (whole); batches of at most 40 rows; reader A and B sessions per batch with the brief; `merge`; C sessions for the differing rows; `file` twice; the files committed; `page`; the try-it artifact republished from the page files by the directing session without opening the held data; the operator asked, on the page and in the session. The plan records per year: rows, agreed, differing, unsure, time, and nothing of the answers of held rows.

M6. The second year, as M5. Then the rules milestone: a session that has opened no held file reads the development readings of the two years against the rules' proposals (`listing`), groups the misses by kind (the brief names the likely ones: the true item under the text floor, a series of like items, addendum rows with a name and no words, the unanimous-consent pairs, motion-only passages that walk back wrong), proposes each rule change in `src/docket/analysis/vote_item_match.py` or `vote_passage.py` with a test, records the development figures as adjusted on, and asks `score` for the sealed figures at the new commit; a method or rule is switched on by the gate's default and the report says so. `D289` is rewritten: the held meetings of the years read are now scored sets for the commits named, and spent for nothing else until a rule is changed and scored again.

M7 onward. One milestone per remaining year, newest first among 2026 to 2008 less the ones done, each M5's shape; after every two years, a rules milestone as M6's. The queue of each year shrinks as rules are switched on; a year already filed is not re-read, and a rule switched on later links votes the file already rules the same way (the apply leaves a vote with an active link alone).

M-final. `score --run RUN --commit <sha> --links 300 --unlinked 100 --seed <sha>`: draws, from the held meetings of unspent years, 300 links the rules at that commit made, stratified by year and by method (each method switched on with at least 20 rows where it has them), and 100 votes the rules left unlinked or proposed `no_item`, compares each with the sealed readings, and prints per method and overall right, wrong, cannot tell (an `unsure` reading), the role agreement, and for the 100 the count that should have been linked; nothing per row. The figures go to the research README, the runbook's Record, `GOALS.md`'s known unknown and the page. The runbook `docs/runbooks/birmingham-vote-rulings.md` (how a year's files are approved and applied, the check, the undo from the save file) closes with the Record.

## Concrete Steps

M1:

    venv/bin/python docs/research/2027-01-01-vote-links-finish/make_classes.py docs/research/2027-01-01-vote-links-finish/granicus-listing-2027-01-01.json > docs/research/2027-01-01-vote-links-finish/meeting-classes.tsv
    sha256sum docs/research/2027-01-01-vote-links-finish/meeting-classes.tsv docs/research/2027-01-01-vote-links-finish/conventions.txt

M5, per year (RUN is the run directory outside the repository):

    venv/bin/python scripts/vote_rulings.py sheet --run $RUN --year 2023 --split development --queue $RUN/rematch/queue/queue-2023.jsonl
    venv/bin/python scripts/vote_rulings.py sheet --run $RUN --year 2023 --split held --whole
    # reader sessions, then:
    venv/bin/python scripts/vote_rulings.py merge --a $RUN/readings/2023/development/A-*.tsv --b $RUN/readings/2023/development/B-*.tsv --c $RUN/readings/2023/development/C-*.tsv --out $RUN/readings/2023/development/merged.tsv
    venv/bin/python scripts/vote_rulings.py file --merged $RUN/readings/2023/development/merged.tsv --out docs/runbooks/birmingham-vote-rulings/2023.md
    venv/bin/python scripts/vote_rulings.py page --run $RUN --city birmingham --out docs/research/2027-01-01-vote-links-finish/try-it/data

The apply, on a rehearsal database and, by the operator, on production:

    PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python scripts/vote_rulings.py apply --city birmingham --rulings docs/runbooks/birmingham-vote-rulings/2023.md
    venv/bin/python scripts/vote_rulings.py apply --city birmingham --rulings docs/runbooks/birmingham-vote-rulings/2023.md --expect <n> --save $RUN/apply/2023.json --yes
    venv/bin/python scripts/hide_heading_links.py check --city birmingham

## Validation and Acceptance

M1: the classes file has one row per digit clip of the listing, the split counts are printed and recorded, the two hashes are in this plan before M2's first commit. M2: `put.py` refuses the three cases in the tests and accepts a good reading; a reader brief exists. M3: the services tests pass; a sheet file shows no `state`, `method`, `candidates`, `evidence` or `existing` word (a test greps it). M4: `twins.md` has five proposals with quoted headings. M5: the year's two files exist with the line forms, every row has two quotations, the page shows the year, the plan records the counts. M6: the rules report names each change, its test, the development figure as adjusted on, and the sealed counts at its commit. M-final: `score` prints the figures and they are recorded; the known unknown in `GOALS.md` is answered with them.

## Idempotence and Recovery

Sheets, merges and files are regenerated from the readings, which are append-only TSVs. The apply is guarded and has nothing to do the second time; its save file is the undo (one UPDATE hiding the rows with `deactivated_reason` `ruling_undo`, added to the CHECK by migration 055, and one clearing the marks). A reader session that ends mid-batch leaves its TSV; the next session of that reader lists what is read and reads the rest. A session that ends inside a milestone splits it in `Progress`.

## Artifacts and Notes

The research directory `docs/research/2027-01-01-vote-links-finish/` and the rulings files under `docs/runbooks/birmingham-vote-rulings/`. The gates of the brief and their defaults are decided in this plan's Decision Log as they come due; the try-it page lists them.

## Interfaces and Dependencies

In `src/docket/services/vote_rulings.py`:

    def vote_key(clip: str, index: int, raw_text: str | None) -> str: ...
    def build_sheet(run: Path, year: int, split: str, *, queue: Path | None, whole: bool, cache: Path) -> tuple[Path, Path]: ...
    def merge_readings(a: list[Path], b: list[Path], c: list[Path], out: Path) -> dict: ...
    def write_rulings_file(merged: Path, out: Path, *, held: bool) -> dict: ...
    def read_rulings(path: Path) -> list[dict]: ...
    def apply_rulings(slug: str, rulings: list[dict], cache: Path, *, write: bool, expect: int | None, save_path: Path | None) -> dict: ...
    def score(run: Path, slug: str, *, commit: str, links: int, unlinked: int, seed: str) -> dict: ...
    def page_data(run: Path, slug: str, out: Path) -> dict: ...

`scripts/vote_rulings.py` with the subcommands above. The aids under the research directory. No new dependency.

Revision note, 2027-01-01 (the author): written from the outline's step 5 and "Done when", the brief of 2027-01-01, decisions `0165`, `0175` and `0176`, `D263`, `D289` and the fixes plan's protocol files; nothing here is observed evidence yet.
