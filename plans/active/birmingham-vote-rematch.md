# Birmingham vote rematch: each vote's own passage against its meeting's items behind the operator's switch, a queue with suggestions for the rest, the vote's role on the item page, and a no-vote marker for items

This ExecPlan is a living document. The sections `Progress`, `Surprises & Discoveries`, `Decision Log`, and `Outcomes & Retrospective` must be kept up to date as work proceeds.

This document must be maintained in accordance with `plans/PLANS.md`.

## Purpose / Big Picture

On 2026-12-29, 4,749 of Birmingham's 10,520 council votes (45.1%) were linked to the agenda item they decided, 23 were ruled to have no item, 305 belong to meetings with no stored agenda, and 5,443 wait. The daily matcher's text and number tiers are paused for meetings before 2024 because half their links were wrong; since plan `birmingham-item-text-2008-2023` the items of those years hold the agenda PDF's text, and since plan `birmingham-vote-passages` (step 3) each vote holds its own passage. The matcher that reads a passage against the items, `propose_links` in `src/docket/analysis/vote_item_match.py`, was measured blind on 357 rows of 2013, 2018 and 2021: its links by `consent_section`, `case_number` and `text` were 196 of 200 right, and the operator ruled on 2026-12-29 that those three methods may write links in step 4 while `amount`, `cited_number`, `text+order` and `text+series` only suggest, and that no vote is marked "no item" on the matcher's word (decision `0175`).

After this plan the rematch exists as an operator's command: a read-only dry run over every Birmingham minutes vote that says, per vote, `new link`, `confirmed`, `contradicted`, `suggestion`, `no_item suggestion` or `unlinked <reason>`, with the top five candidate items and their scores; a guarded apply that writes only the new links of the three methods switched on, never touches a vote with an active link or a no-item ruling, saves first and has nothing to do the second time; a per-year queue file of every vote left, with its reason and suggestion, which is the input of plan `birmingham-vote-rulings` (step 5); the item page and the meeting page print each vote's role, so a deferral or a consent motion is never read as the adoption; and, step 6 of the outline, a diagnosis of the agenda items no vote ever links to and a column, `agenda_items.no_vote_reason`, that says why, printed on the item page. It is steps 4 and 6 of `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md` (revision 5).

How to see it working: after the apply, `scripts/hide_heading_links.py check --city birmingham --by-year` prints a larger `linked` and a smaller `waiting`, `check: ok`, and zero for every fault; an item page whose item had a motion to defer and an adoption at a later meeting shows both votes, each with its role.

## Progress

- [ ] M1: `propose_links` returns its candidates and scores beside its decision, without changing any rule (the proposals of the tuning meetings identical before and after, shown by a recorded comparison); the switch lives in the new service.
- [x] (2027-01-01 18:35Z) M1, the first step: the three tests of the candidates committed failing on the unchanged module, with the comparison script and its before-run. Observed: `DATABASE_URL=<the throwaway of tools/test-db> venv/bin/python -m pytest tests/unit/test_vote_item_match.py -q` printed `3 failed, 246 passed`, the three being `ImportError: cannot import name 'Candidate'` and twice `AttributeError: 'Proposal' object has no attribute 'candidates'`; `venv/bin/python docs/research/2027-01-01-vote-links-finish/compare_proposals.py run --out /home/user/docket-pub-runs/vote-links/rematch/compare-before.jsonl` at 310a3f2 printed `src clean`, `clips 20: 448 451 468 470 477 483 485 714 937 943 944 950 971 980 992 997 1009 1440 1532 1602` and `lines 366` (its output is `compare-before.log` beside the file). Remaining of M1: the module, the after-run and its diff, the removals file, the closing verify.
- [ ] M2: `src/docket/services/vote_passage_rematch.py`: `plan_rematch` (the dry run, the classification, the queue file) and `apply_rematch` (the guarded write), and `scripts/rematch_vote_passages.py`; run read-only on the rehearsal database for every year.
- [ ] M3: the vote's role on the item page and the meeting page (`get_vote_for_item`, `list_votes`, the two templates), with web tests.
- [ ] M4: the runbook `docs/runbooks/birmingham-vote-rematch.md` rehearsed on a throwaway database; `docs/specs/votes.md` reflected; `D276` rewritten; decision `0183`; the removals file.
- [ ] M5: the no-vote diagnosis on the rehearsal database, `docs/research/2027-01-01-vote-links-finish/no-vote-diagnosis.md`, with a proposed vocabulary for `no_vote_reason`.
- [ ] M6: migration 055 (`agenda_items.no_vote_reason`), `scripts/mark_no_vote_items.py` (list, apply, check) with guards, the item page's line, the runbook section, decision `0184`.

## Surprises & Discoveries

- Observation (M1): the cache holds no agenda text yet, so no cached meeting has both texts. `fetch_city_documents.py` fetches every minutes PDF before any agenda, newest first; at 18:00Z on 2027-01-01 it had reached the minutes of 2022-04 and `cache/agendas/` was empty. The comparison's meetings are therefore the twenty tuning meetings whose minutes and item lines are fixtures of the matcher's own tests (`tests/fixtures/minutes/pilot/`, `tests/fixtures/items/pilot/`), every one `development` in `meeting-classes.tsv`; the held fixtures the tests also hold were not used. The script takes a cached agenda through `parse_agenda` when one exists, for the later run.
  Evidence: `ls cache/agendas/` printed nothing; `compare-before.log` lists `minutes=fixture items=fixture` for all 20 clips.
- Observation (M1): four milestone sessions ran `./tools/verify` at once on this machine's four cores (load average 26 to 33), and the session of plan `birmingham-vote-passages` wrote its run to the same scratchpad log path as this session's first run, so that log's lines could not be attributed. The first run was stopped at about 1000 s, in its first tier, with no exit line of its own; the integration pytest it had spawned meanwhile (pid 17505, holding `venv/verify.lock`) was stopped too, and `tools/test-db --drop` run. The second run, logged to a private path, passed. Under that load the OCR tests' tesseract processes ran for nine minutes each, and the first tier took 1937 s.
  Evidence: the second run printed `verify: unit+web+services ... ok (1942s)`, `integration ... ok (202s)`, `judge-fixtures ... ok (2s)`, `workflows ... ok (0s)`, `transcriber ... ok (25s)`, `plans ... ok (0s)`, `removal-check-fixtures ... ok (86s)`, `verify: OVER BUDGET: 2258s against the 480 s budget`, `verify: all 7 checks passed in 2258s.`, exit 0 (the first tier: `6437 passed, 5 skipped, 4 xfailed`).
- Observation (M1): a procedural vote never has a unit: the reader gives it `unit = -1` (`src/docket/analysis/vote_passage.py`, line 453, and its docstring: "A procedural vote has none"), and -1 is never a unit the matcher scores. So "empty for a procedural vote" needs no rule in the matcher; a guard for it was dead code that `tools/removal-check` could not tell from its absence, and it was not written.
  Evidence: `read_passages` on the two procedural fixtures of the tests gave `(0, 'procedural', -1)` and `(1, 'procedural', -1)`; the 20 tuning fixtures hold 2 procedural votes, both with unit -1.

## Decision Log

- Decision: The switch is the service's, not the analysis module's. `propose_links` keeps proposing by every method and now also reports the candidates it ranked; `vote_passage_rematch.METHODS_ON = frozenset({"consent_section", "case_number", "text"})` decides which proposals become links and which become suggestions.
  Rationale: Decision `0175` pins the rules of `vote_item_match.py` by hash and forbids retuning; exposing what the module already computes (the `ranked` list of `_scores`) changes no decision, and a recorded comparison shows identical proposals on the tuning meetings of the spent years. Keeping the switch out of the module keeps the rule (what matches) apart from the policy (what is written), which the operator changes by ruling (the brief's gate: a method is switched on when 20 or more sealed rows show 95% and the whole stays at 97%).
  Date/Author: 2027-01-01, the author of this plan (Claude).
- Decision: A link the rematch writes carries `match_method` `passage_consent_section`, `passage_case_number` or `passage_text`, `association_type` `consent_named` for a consent link and `explicit` otherwise, `provisional` FALSE, `is_manual` FALSE, `match_confidence` 0.97, 0.99 and 0.98 (the measured rates of decision `0175`: 97 of 100, 40 of 40, 59 of 60), and `excerpt_context` the method's evidence and the motion's words, cut at 500 characters.
  Rationale: `match_method` has no CHECK, so new names need no migration, and a name that says `passage_` tells these links from the daily tiers' in every count. `provisional` FALSE keeps `strict_reparse_meeting` from promoting, hiding or rewriting them (it works on provisional consent links). The confidence is a measured figure and not a guess, which is what `match_confidence` is for.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: A `contradicted` vote (an active link the rematch would not make) is listed and never changed by the apply; a `confirmed` one is left as it is. The operator hand-checks the contradicted list (the outline: "Hand-check each group before any apply"), and any hide is a written ruling applied by `scripts/hide_heading_links.py`'s form or by plan `birmingham-vote-rulings`' apply, never by this service.
  Rationale: Links are hidden with a reason and never by a program's disagreement alone (decision `0162`); the 22 unexplained `text_similarity` links of 2024 to 2026 (`D266`) are the kind a list shows and a ruling settles.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The queue is a file per year, `queue-<year>.jsonl`, written by the dry run, and no column of `votes` says "waiting with reason". The check command's four states stand.
  Rationale: The fixes plan dropped a stored waiting reason as structure with nothing to use it; the rulings plan reads the queue from the file, and the try-it page prints it. A vote's state is computed from what it has (a link, a ruling) and not from a flag that can go stale.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The daily matcher's pauses (`TEXT_TIERS_FROM`, `NUMBER_TIER_PAUSED_BEFORE`) stay after the rematch. Making `propose_links` the daily path for Birmingham is a later plan, named in the Outcomes.
  Rationale: The paused tiers were 28 right in 100; lifting them after the rematch would file the votes the rematch left (the queue) under the old rules the morning after. The brief's "then go further" is the rulings plan's rules-from-misses milestones, after which the daily path is designed on the gold set.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Votes of the 43 meetings with no stored item (`D293`, default no) are classified `unlinked no_items` and listed in the queue with that reason; the rematch inserts no item.
  Rationale: The brief's gate and the operator's two rulings.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Rows of one printed number are read as one item, as `propose_links` already does (its merge groups); a link is written to the group's first row by position, and the merge of duplicate rows (`D278` (c)) is not run first.
  Rationale: The brief's gate, default no.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: The rehearsal database is the operator's export when it arrives and the stand-in of plan `birmingham-vote-passages` until then; figures from the stand-in say so and are never a score.
  Rationale: As in that plan.
  Date/Author: 2027-01-01, the author (Claude).
- Decision: Reserved ids for this plan: `D298` to `D301`, decisions `0183` to `0185`.
  Rationale: Three plans beside each other; see plan `birmingham-vote-passages`.
  Date/Author: 2027-01-01, the author (Claude).
- Decision (M1): a `Candidate`'s `lead` is its score less the next-ranked item's score, and the last item of the agenda leads by its whole score (the rule reads a second of 0.0 when there is none). The candidates are `ranked[:CANDIDATES]` with `CANDIDATES = 5`, whatever the scores (a withdrawn item stands at 0.0, as the rule ranks it).
  Rationale: the `text` rule decides on exactly that difference for the top item (`TEXT_LEAD`); the same figure on each candidate tells a reader where the gap is. The plan named the field and not its arithmetic.
  Date/Author: 2027-01-01, the M1 session (Claude).
- Decision (M1): every vote of a unit the text rule scored carries the unit's candidates, a vote of role `unknown` in such a unit included; a procedural vote, the consent agenda's vote, a vote with no unit or no items, and a unit of one vote of role `unknown` carry none. `candidates_for` answers for any unit a passage opens and is empty otherwise.
  Rationale: the plan says "of the unit"; the rulings queue's reader of a `role_unknown` vote is the one who wants them; the consent block is not scored by the text rule at all.
  Date/Author: 2027-01-01, the M1 session (Claude).
- Decision (M1): the comparison is `docs/research/2027-01-01-vote-links-finish/compare_proposals.py` (`run` writes one JSON line a vote; `diff` counts the lines that differ with `candidates` dropped), not the pilot's `rematch`, which wants a passages file and a database; its sources are the test fixtures and, when present, the cached minutes and agendas of development clips, never a held clip.
  Rationale: this environment has no export; the script reads what is here and is kept for the export.
  Date/Author: 2027-01-01, the M1 session (Claude).
- Decision (M1): the removals file of M1 is `tests/removals/birmingham-vote-rematch/m1.json`; M4's `m1-m4.json` stays M4's to write for M2 to M4, or M4 extends this one.
  Rationale: `skills/plan-execute/SKILL.md` asks each milestone to make the check before its new tests count as acceptance.
  Date/Author: 2027-01-01, the M1 session (Claude).

## Outcomes & Retrospective

(written at the close)

## Context and Orientation

Read `AGENTS.md` and `docs/PRINCIPLES.md` first. Paths are relative to the repository root; commands run there with the checkout's own `venv/`.

The matcher. `src/docket/analysis/vote_item_match.py` holds `propose_links(passages, text, items) -> list[Proposal]`, pure. `passages` are the `VotePassage` objects of `read_passages(text)` (`src/docket/analysis/vote_passage.py`), `text` the minutes text, `items` the meeting's rows that are not headings, each a mapping with `item_id`, `printed_number`, `marker`, `is_consent`, `title`, `description`, `position`. A `Proposal` has `index`, `unit`, `kind` (`link`, `no_item`, `unlinked`), `item_ids` (the first row of each printed-number group; several for a consent link), `other_rows`, `method` (one of `METHODS`: `consent_section`, `amount`, `case_number`, `cited_number`, `text`, `amount+order`, `case_number+order`, `cited_number+order`, `text+order`, `text+series`), `evidence` (a string such as `0.812 over 0.401`), `reason` (one of `REASONS`: `procedural`, `role_unknown`, `no_unit`, `no_items`, `no_candidate`, `two_or_more`, `no_consent_items`, `consent_unit`, `thin_text`, `kind_differs`, `series_differs`, `token_after_vote`). It matches the unit (the document's passage), not the bare motion, so the second vote of a unanimous-consent pair takes what the first takes. Its rules and thresholds are in its docstring and in `docs/specs/votes.md`, "The passage-to-item matcher"; decision `0175` fixes them at sha256 `627becca9498a41fc97cdc27172a5cf8d7872bf6dd69105a3ff033be19a7ffa8` and says which methods may write. The text scores live in the local `ranked` of `propose_links` (about lines 462 to 483) and are not returned today.

The items. A meeting's rows are `agenda_items` (`id`, `meeting_id`, `item_number`, `title`, `description`, `is_consent`, `section`); a heading is a row with no leading marker and no description (`is_heading` in `src/docket/analysis/agenda_match.py`) and is never a candidate. `list_items` in `src/docket/services/vote_pilot.py` shows how rows become the mapping `propose_links` wants (the printed number from the title's leading marker, `position` by printed number then id); reuse its logic through a shared helper rather than a second copy.

The votes and their passages. After plan `birmingham-vote-passages`, a Birmingham minutes vote holds `passage`, `passage_start`, `passage_end`, `caption`, `motion_text`, `declared_text`, `vote_role`, `unit_vote_id`, `passage_reader`. The rematch needs the `VotePassage` objects for `propose_links`; it builds them by running `read_passages` on the cached minutes text (`minutes-<clip>.txt` in the cache directory), and checks that each stored vote's `passage_start` and `passage_end` equal the passage's at the index its pairing gives, so that what the matcher reads is what the row stores; a meeting where they differ is listed `passages differ` and skipped.

The links. `vote_agenda_items` (`vote_id`, `agenda_item_id`, `association_type`, `match_method`, `match_confidence`, `excerpt_context`, `provisional`, `is_manual`, `is_active`, `deactivated_reason`), unique on `(vote_id, agenda_item_id)`. `_upsert_link` in `src/docket/analysis/vote_matcher.py` is how the daily matcher writes one; `mark_no_item` in `src/docket/services/heading_links.py` is the form of a guarded write this repository uses (dry run by default, expected count, `SELECT ... FOR UPDATE`, save file opened with `"x"`, a statement that repeats every condition, rowcount check, rollback that removes the save file, `nothing to do` the second time). `scripts/hide_heading_links.py check --city birmingham` puts every vote in one state and counts faults; it is the count to run after any batch.

The pages. `get_vote_for_item(item_id)` in `src/docket/services/query.py` (about line 4169) returns the prevailing vote and the history of an item (manual first, then most recent meeting, then `explicit` before consent, then id); `src/docket/web/templates/partials/_vote_result_block.html` prints them on the item page, and `list_votes` with `meeting_detail.html` prints a meeting's votes. `vote_label` and `vote_tone` in `src/docket/models/vote.py` give the printed result and its colour from `result` and `declared_text`.

Terms. *Dry run*: a read-only run that writes a plan file and prints counts and writes nothing to the database. *Queue*: the votes the rematch does not link, each with the reason and the suggestion (a proposed item by a method that is off, or a `no_item` proposal), for a hand ruling. *Suggestion*: a proposal shown to a reader and never written by a program. *Contradicted*: a vote with an active link to an item the rematch would not propose.

## Plan of Work

M1. In `vote_item_match.py`, `Proposal` gains `candidates: tuple[Candidate, ...]` where `Candidate` is `(item_id, printed_number, score, lead)` for the five best-scoring groups of the unit by the text rule (empty for a consent block and a procedural vote), filled from the `ranked` list the function already builds, and the module exports `candidates_for(passages, text, items, unit) -> tuple[Candidate, ...]` for the rulings plan's sheets. No rule, threshold or refusal changes. Test: the existing tests of `tests/unit/test_vote_item_match.py` pass unchanged, and a new test asserts the candidates of a fixture. Record the comparison: run the pilot's `rematch` (or a ten-line script) on the cached minutes and the rehearsal database's items of the tuning meetings of 2010, 2016 and 2022 at the commit before and after, diff the proposals with `candidates` dropped, and record `0 lines differ` in Surprises with the file's path.

M2. `src/docket/services/vote_passage_rematch.py`: `METHODS_ON`, `CONFIDENCE = {"consent_section": 0.97, "case_number": 0.99, "text": 0.98}`, `items_of(cur, meeting_ids) -> dict[int, list[dict]]` (the `list_items` logic, shared), `plan_rematch(slug, cache_dir, *, years=None, clips=None) -> dict`: one read-only transaction reads the city's archived meetings of the years asked, their `minutes_text` votes with `minutes_reader IS NULL` and a passage, their active links (`is_active`) with `is_manual`, their `no_item_reason`, and their items; per meeting with a cached text: `read_passages`, the pairing check above, `propose_links`, and per vote a line `{"vote_id", "clip", "meeting_date", "index", "role", "unit_vote_id", "state", "method", "item_ids", "printed_numbers", "evidence", "reason", "candidates", "neighbours" (the items of the votes before and after, by `unit_vote_id`'s links), "existing" (active links: item id, method, is_manual)}`, where `state` is: `no_item_ruled` (the vote has `no_item_reason`; nothing proposed), `confirmed` (an active link and the proposal names the same item set), `contradicted` (an active link and the proposal names another item or no item; manual links included, flagged `manual`), `new_link` (no active link, proposal `link` by a method in `METHODS_ON`), `suggestion` (no active link, proposal `link` by a method not in `METHODS_ON`), `no_item_suggestion` (no active link, proposal `no_item`), `unlinked` (no active link, proposal `unlinked`, with its reason); video votes are counted per year and not proposed; a meeting with no items gives every vote `unlinked no_items`. Returns `{"slug", "meetings", "lines", "counts", "years"}` with counts per state and per method, per year and overall. The dry run writes `--out plan.json`, `--queue DIR` (one `queue-<year>.jsonl` with the lines whose state is `suggestion`, `no_item_suggestion`, `unlinked`, `contradicted`), and prints per year `year=2010 votes=405 linked_before=74 new_link=181 (consent_section=37 case_number=21 text=123) confirmed=70 contradicted=4 suggestion=33 no_item_suggestion=12 unlinked=105 (no_candidate=61 two_or_more=18 ...) video=0 would_link=63.0%`. `apply_rematch(slug, plan, save_path, *, expect) -> dict`: refuses when `expect` differs from the plan's `new_link` count or the save file exists; saves the rows it will insert (vote id, item id, method) to `save_path` first; per meeting one transaction: `SELECT ... FOR UPDATE` of the meeting's planned votes, each still with no active link, no `no_item_reason`, the same `passage_reader` and `passage_start`/`passage_end`, then one `INSERT INTO vote_agenda_items (...) SELECT ... FROM (VALUES ...)` with `ON CONFLICT (vote_id, agenda_item_id) DO NOTHING` (a hidden row for the pair is left hidden and the vote counted `hidden pair, left alone`, decision `0162`), rowcount checked against the planned count minus the hidden pairs, rollback of the meeting on a mismatch (`refused`). A second run finds every planned vote with an active link and prints `nothing to do`. `scripts/rematch_vote_passages.py` with `--city`, `--cache DIR`, `--year Y` (repeatable), `--clip N`, `--out`, `--queue DIR`, `--figures FILE`, and `--apply --save FILE --expect N`; exits 0, 1 unknown city, 2 files or arguments, 3 refused. Tests in `tests/services/test_vote_passage_rematch.py` on the throwaway database: a seeded meeting with passages and items gives the six states; the apply writes the new links with the stated columns, skips a hidden pair, refuses a wrong `--expect`, and prints `nothing to do` the second time.

M3. `VoteEntry` (in `query.py`) gains `vote_role`, `motion_text` and `unit_vote_id`; `get_vote_for_item` reads them and keeps its order; `_vote_result_block.html` prints before the result a role line from a small mapping in `src/docket/models/vote.py` (`role_label(vote_role)`: `adoption` → nothing extra, `unanimous_consent` → "Motion for unanimous consent", `amend` → "Motion to amend", `substitute` → "Substitute motion", `defer` → "Motion to defer", `reconsider` → "Motion to reconsider", `consent_block` → "Consent agenda vote", `procedural` → "Procedural motion", `unknown`/NULL → nothing) and, where the prevailing vote's role is not `adoption` or `consent_block`, a sentence "This was not the vote that adopted the item." under the banner; the history list prints each vote's role. `meeting_detail.html` prints the role line in each vote block beside `motion_text`. Web tests in `tests/web/` render an item with a `defer` vote and an `adoption` vote and assert both labels and the sentence.

M4. The runbook `docs/runbooks/birmingham-vote-rematch.md` in the heading-links form: where it runs; the prerequisites (plan `birmingham-vote-passages`' runbook run for every year, the vote-numbers runbook run, the twins settled or their ten clips held out of the apply with `--hold-clips`, which the script takes as a file of clip ids); the deploy; the dry run per year with `--out`, `--queue`, `--figures`; the hand-check of the `contradicted` list and of a sample of `new_link` per method (the rulings plan's sealed scoring is the measure; the runbook names it); the apply per year with `--expect` and `--save` in one day with a hand-run `vote_matching` as the canary the morning after (the brief's gate, default yes), the second run, the check, the undo (one UPDATE setting `is_active` FALSE, `deactivated_reason` `rematch_undo`, which migration 055 adds to the CHECK; or DELETE of the rows the save file names when nothing points at them: the runbook gives the UPDATE); the Record. `docs/specs/votes.md` gets a section "The rematch" (states, switch, columns written, the queue); `D276` is rewritten with what is built and what is left; decision `0183` (the rematch writes only the three methods' links, provisional false, and lists the rest) is written; the removals file `tests/removals/birmingham-vote-rematch/m1-m4.json`.

M5. The no-vote diagnosis, read-only on the rehearsal database after a dry run's plan exists: every item of a Birmingham meeting that has minutes votes and no active link and is not a heading, by: `is_consent` and whether the item's words stand in the consent stretch (`disposing_stretches` and the consent method's logic); the agenda's `WITHDRAWN`, `DEFERRED`, `CARRIED OVER`, `NO ACTION` markers in title or description; a printed hearing notice (`PUBLIC HEARING`, `NOTICE`); `COMMUNICATIONS`, `PRESENTATIONS`, `PROCLAMATION`, `APPOINTMENT` sections; items whose words appear in the minutes under `deferred`, `referred`, `withdrawn`, `no action`, `held over`; items whose words appear nowhere in the minutes; and the rest. `docs/research/2027-01-01-vote-links-finish/no-vote-diagnosis.md` gives the counts by year and kind, twenty examples by kind (tuning meetings only), and a proposed vocabulary for `no_vote_reason` with the rule that assigns each value and the share it covers.

M6. Migration `055_no_vote_reason.py`: `agenda_items.no_vote_reason TEXT NULL` with a CHECK on the vocabulary M5 proposed and the operator approved (the default on silence: the vocabulary as proposed, applied only to values the minutes or the agenda state in words, never "no vote found"), and `rematch_undo` added to `vote_agenda_items.deactivated_reason`'s CHECK. `scripts/mark_no_vote_items.py list --city --year --out`, `apply --city --year --expect N --save FILE [--yes]`, `check --city`: the listing gives per item the value and the words that support it (agenda or minutes, quoted); the apply writes one UPDATE per year with the value only where the row still has no active link and the same words, saves first, second run `nothing to do`; `check` counts items by `no_vote_reason` and faults (a value on an item with an active vote link). The item page prints, where `vote_data` is None and the item has a value, one sentence per value ("No vote was taken: the agenda marks this item withdrawn."), with the source link to the agenda or the minutes. The runbook section and decision `0184`.

## Concrete Steps

M1:

    venv/bin/python -m pytest tests/unit/test_vote_item_match.py -q
    # the comparison, before and after, on the rehearsal database:
    venv/bin/python scripts/vote_pilot.py rematch --passages ... --items ... --cache ... --class tuning --out /home/user/docket-pub-runs/vote-links/rematch/compare-before.jsonl
    diff <(jq -c 'del(.candidates)' compare-before.jsonl) <(jq -c 'del(.candidates)' compare-after.jsonl) | wc -l    # 0

M2, read-only on the rehearsal database:

    PGOPTIONS='-c default_transaction_read_only=on' venv/bin/python scripts/rematch_vote_passages.py --city birmingham --cache /home/user/docket-pub-runs/vote-links/cache --year 2010 --out /home/user/docket-pub-runs/vote-links/rematch/plan-2010.json --queue /home/user/docket-pub-runs/vote-links/rematch/queue --figures /home/user/docket-pub-runs/vote-links/rematch/figures-2010.txt
    echo "exit=$?"

then every year. The figures of every year go to `docs/research/2027-01-01-vote-links-finish/rematch-figures-<date>.txt`.

M4, the throwaway rehearsal: seed, dry run, apply with `--expect` and `--save`, second run (`nothing to do`), the undo, the check.

## Validation and Acceptance

M1: the existing matcher tests pass unchanged; the diff of proposals before and after is empty, recorded with the commit ids. M2: on the rehearsal database every year prints its line and `nothing written`; the services tests pass; on a seeded meeting a vote with a hidden pair is `hidden pair, left alone`. M3: the item page of an item with a `defer` vote and a later `adoption` shows "Motion to defer" in the history and no "not the vote that adopted" sentence when the adoption prevails, and shows the sentence when a deferral prevails. M4: the rehearsal transcript in the Record; `tools/removal-check` exits 0; `./tools/verify` exits 0. M5: the diagnosis file exists with counts that add up to the items counted and a vocabulary that covers a stated share. M6: `check` prints zero faults after the apply on the throwaway database; the item page prints the sentence for a marked item.

## Idempotence and Recovery

Every dry run is read-only and regenerable. The apply writes only where its conditions hold and has nothing to do the second time; its save file is the undo. Migrations 054 and 055 are additive with `IF NOT EXISTS`. A session that ends inside a milestone splits it in `Progress` and records the split.

## Artifacts and Notes

The research directory is `docs/research/2027-01-01-vote-links-finish/` (its README names the files). The try-it page there is republished after M2 with the per-year `would_link` figures and after M4 with the rehearsal's record.

## Interfaces and Dependencies

In `src/docket/analysis/vote_item_match.py`:

    Candidate = namedtuple("Candidate", "item_id printed_number score lead")
    class Proposal: ... candidates: tuple[Candidate, ...] = ()
    def candidates_for(passages, text, items, unit: int) -> tuple[Candidate, ...]: ...

In `src/docket/services/vote_passage_rematch.py`:

    METHODS_ON = frozenset({"consent_section", "case_number", "text"})
    CONFIDENCE = {"consent_section": 0.97, "case_number": 0.99, "text": 0.98}
    STATES = ("no_item_ruled", "confirmed", "contradicted", "new_link", "suggestion", "no_item_suggestion", "unlinked")
    def items_of(cur, meeting_ids: list[int]) -> dict[int, list[dict]]: ...
    def plan_rematch(slug: str, cache_dir: Path, *, years=None, clips=None, hold_clips=None) -> dict: ...
    def write_queue(plan: dict, queue_dir: Path) -> list[Path]: ...
    def apply_rematch(slug: str, plan: dict, save_path: Path, *, expect: int) -> dict: ...

`scripts/rematch_vote_passages.py`, `scripts/mark_no_vote_items.py`, migration `055_no_vote_reason.py`, `role_label` in `src/docket/models/vote.py`. No new dependency.

Revision note, 2027-01-01 (the author): written from the outline's steps 4 and 6, the brief of 2027-01-01, decisions `0175` and `0176`, `D276`, `D278`, `D293` and the code at `f8e49ea`; nothing here is observed evidence yet.
