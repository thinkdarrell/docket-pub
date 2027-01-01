# Open question 4: when minutes correct an earlier vote alert

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.
## Answer

A correction is owed only on a certain pair of one machine-read vote and one minutes vote, and only when the outcome differs, a member's yes and no differ, a yes or no count differs by one or more, or a member is yes/no in one and abstain in the other (section 4, table (d)). An uncertain pairing never sends. At most one correction per reader and vote; corrections ride in the next morning email. V1 sends none: the pairing runs in shadow and writes verdicts for the operator, and correction emails start after 10 meetings with both sources have been read (section 5). `minutes_vs_video` compares transcript events with minutes and is not the tool (section 1). The mismatch rate is unmeasured; gaps are in section 7.



Read-only research. Paths are relative to the repository. "Not verified" marks what I did not open.

## 1. What the repo says today (evidence)

### Data model
- `votes`: `meeting_id, external_id, result, yeas, nays, abstentions, source ('video_ocr'|'minutes_text'|'api'|'manual'), confidence, header_result, needs_review, review_reason, video_timestamp, raw_text` — `src/docket/migrations/001_initial.py:115-132`. No `absent` count column; absence exists only as `member_votes.position='absent'` (`001_initial.py:138-144`).
- Added later: `resolution_number, match_context` (`008_vote_matching_support.py:9-10`); `minutes_reader, source_page, caption, motion_text, declared_text` (`050_minutes_votes.py:76-80`, written only by the Mobile reader, `docs/specs/votes.md:17-21`); `no_item_reason ('procedural'|'off_agenda')`, `vote_role` (`adoption, unanimous_consent, amend, substitute, defer, reconsider, consent_block, procedural, unknown`) (`053_vote_link_reasons.py:54-66`).
- **`vote_role` is not populated.** The migration says "nothing writes or reads it until the step that reads each vote's own passage" (`053_vote_link_reasons.py:23-27`); the only non-migration reference in `src/` and `scripts/` is the pilot's pure reader `src/docket/analysis/vote_passage.py:7,131`. Decisions 0166/0168/0169 define the role rules (titles only read; bodies not verified) but they are pilot rules, and decision 0170's title says the pilot matcher "missed the bar and is not run on production as it stands".
- Vote→item link: `vote_agenda_items (vote_id, agenda_item_id, association_type explicit|consent_named|consent_implicit|positional, match_method, match_confidence, provisional, is_manual, is_active)` + `meetings.minutes_adopted_at` (`009_vote_agenda_items.py:4-26`); `deactivated_reason` (`053:47-52`).
- Position vocabularies differ by source: minutes `yea/nay/abstain/absent` (`docs/specs/votes.md:9`), OCR `yes/no/abstain/absent` under OCR roster names like `C. Woods` (`docs/specs/votes.md:13`). Any comparison must normalise both and join on `council_member_id`, never on the printed name.
- Result vocabularies differ: Birmingham minutes `passed|failed` counted from names, tie written `passed` (`votes.md:9`); OCR `passed|failed|tabled|unknown` (`votes.md:91`); Mobile reader `passed|failed|unknown` from the declaration (`votes.md:23`).

### Two sources are never paired today
- "The two sources are never merged: a meeting with both has both sets of rows, each under its own `source` (decision 0005)" — `docs/specs/votes.md:13`; `docs/decisions/0005-ocr-and-minutes-coexist.md`.
- "which of two readings of one motion is right is not decided anywhere; `D28` … is the reconciliation that stays unbuilt, and the meeting page shows both readings" — `docs/specs/votes.md:15`. `D28`: "Source reconciliation (OCR versus minutes on the same meeting) not built … Why: Few meetings have both … Trigger: A meeting where both sources disagree reaches a reader" — `docs/DEBT.md:27`. **An alert email is exactly that trigger.**
- Counting rule is per meeting, minutes first, flagged votes never counted (`briefing.chosen_source_cte`, decision 0056) — `votes.md:15`.
- Issue #162 (open): badges double-count a motion both sources recorded; "Not measured on production: how many items have active links to votes from both sources."
- PRINCIPLES "Keep the sources apart": a disagreement "is displayed as a disagreement, not resolved by code" (`docs/PRINCIPLES.md`, second rule); GOALS success condition, same wording (`GOALS.md`, Success conditions, 2nd bullet).

### What `minutes_vs_video` actually is (it is NOT a vote-row comparison)
- It is the transcript-vs-minutes discrepancy feature: `minutes_discrepancies` rows built from two event timelines (transcript events vs minutes-PDF events), `docs/specs/transcripts.md:39`. Public surface: `src/docket/web/public.py:414-421`, `templates/minutes_vs_video.html`, `partials/minutes_vs_video.html`, included on `meeting_detail.html:323` and `item_detail.html:112`.
- Off because of decision 0032: `MINUTES_VS_VIDEO_UI` unset until the ship gate reads "met" (`docs/specs/operations.md:126`); gate = ≥70% of material candidates approved over the first 10 reviewed meetings or first 30 reviewed candidates (`docs/runbooks/transcripts.md:113-118`). Live: `GET https://docket.pub/minutes-vs-video/` → 404 on 2027-01-01.
- Public shows only human-`approved` rows (`transcripts.md:41`; `src/docket/services/discrepancies.py:197-206`).
- Its vote branch is deterministic, no model: `vote_outcome` rows come only from the tally check (`transcripts.md:45`). `details_differ` flags a pair when canonical results differ or any of `yeas/nays/abstentions` present on both sides differ (`src/docket/ai/transcripts/aligner.py:122-129`); `vote_outcome_candidates` compares a transcript vote event to a `votes` row picked by item refs and order (`aligner.py:219-240`). `canonical_result` → pass / fail / no-outcome, with tabled/deferred/carried over = no outcome, and a comparison is skipped when either side names no outcome (`transcripts.md:49`; `aligner.py:117-119`).
- It compares transcript **events** with minutes; transcripts write no `votes` rows (only `video_ocr` and `minutes_text` writers exist, `votes.md:9-13`). Member-level positions from transcripts: not verified to exist.
- Issue #115 (open): the vote branch's note has never appeared on real data; on meeting 2364 the aligner emitted zero `vote_outcome` candidates after PR #109; "about 45" compared transcripts on 2026-10-11.

### Labels on pages today
- Meeting badge "Provisional · minutes not yet adopted" when `meeting.ai_metadata.phase == 'provisional'` (`templates/meeting_detail.html:151-152`).
- Callout "Video OCR source — Some/All votes on this meeting were extracted from video via OCR, not from official minutes. OCR results may contain errors — verify against the original video." (`meeting_detail.html:177-179`).
- Per-vote chips `video OCR · <confidence>` / `official minutes · <confidence>` (`meeting_detail.html:204-206`); link chip `provisional` (`:198-199`); "Needs review" callout with the reason code (`:311`).
- OCR review reasons: `header_not_terminal, extraction_failed, counts_mismatch, header_counts_disagree, header_inferred_from_counts` (`votes.md:91`).

### Linking state
- 2026-12-28 true baseline: 4,685 of 10,520 Birmingham votes linked (44.5%), 23 ruled no item, 305 source missing, 5,507 waiting; 45.1% next day (`GOALS.md`, Known unknowns). 49 of 100 sampled links read wrong (same paragraph).
- By year before the heading hide: 2026 = 542 of 591 linked (91.7%) (`docs/research/2026-12-26-vote-link-baseline/counts.txt`, second table).
- Video votes link by cue timestamp only (`match_votes_by_timestamp`, `votes.md:97-101`), confidence 1.0/0.8/0.5/0.3 by gap, halved when flagged; near-cue rule `NEAR_CUE_S=15`; known one-item-late cases `D26` (`votes.md:105`).
- Mobile: minutes reader votes link by printed code, `match_confidence` 1.0, `provisional` false (`votes.md:29`); a re-read gives every vote a new id (`votes.md:41`) — a send-log keyed on `votes.id` breaks for Mobile.

## 2. Every measured number found on OCR/transcript vs minutes

| Number | Source |
|---|---|
| Birmingham votes by source: `minutes_text` 10,241; `video_ocr` 279 (2026-12-28) | `docs/research/2026-12-27-unlinked-votes-diagnosis/plan-counts-q1-q4.txt:97-99` |
| 279 active explicit `video_ocr` links, 17 to a heading, 104 to an item flagged consent | `docs/research/2026-12-27-unlinked-votes-diagnosis/context.txt:33` |
| 237 attached video votes on 2026-11-07: 78 within 10 s of the cue, 2 at 11–30 s, 157 at ≥31 s; 79 moved | `docs/specs/votes.md:105`, `docs/specs/operations.md:146` |
| 5 `video_ocr` rows with `result='unknown'` | `docs/DEBT.md:55` (D66) |
| OCR claims only the last 60 days | `docs/DEBT.md:19` (D20); issue #115 |
| Transcript compare: about 45 compared transcripts (2026-10-11); 0 `vote_outcome` candidates on meeting 2364 | issue #115 |
| Minutes lag "roughly 10 weeks" | `docs/research/2026-12-31-reader-accounts-and-watch-lists/synthesis.md:22` (asserted, no measurement cited) |

**Not found anywhere in the repo:** an OCR-vs-minutes agreement rate, flip rate, tally-mismatch rate, member-level disagreement rate, or a count of votes/meetings with both sources. Issue #162 says so in terms ("Not measured on production"). I also did not run any production query. The threshold therefore has to be set by rule and then measured by replay; it cannot be tuned from existing numbers.

## 3. Live-site probe (13 requests, ≥1 s apart, 2027-01-01)

- Meeting 3184 (2026-10-27, council): 3 votes, all `video OCR · medium`, all 9–0, all "Needs review · header_inferred_from_counts"; badge "Provisional · minutes not yet adopted"; no minutes vote 9.4 weeks later.
- Meeting 3197 (2026-11-10): 5 votes, all video OCR; no minutes votes.
- Meeting 2364 (2026-07-21): both sources. "Some votes on this meeting were extracted from video via OCR". Vote #12287 `video OCR · high`, "Re: #39 … advanced expense accounts", 7–0, link `timestamp · 80%`; then vote #12361 `official minutes · high`, "Consent vote — covers 39 items". Rendered as separate blocks; nothing says whether they are the same roll call. **This is the pairing hazard in one page: an OCR vote filed under one item by cue time, and a minutes consent vote covering many items.**
- Six committee meetings sampled (3100, 3130, 3150, 3165, 3175, 3180): no votes of either source.
- So OCR yields roughly 1–5 roll-call votes per council meeting, not one per item; most are unanimous.

## 4. The rule set

Terms: P = the earlier provisional vote (a `votes` row, `source='video_ocr'`); M = a later `minutes_text` row; "positions" = `member_votes` normalised to yes/no/abstain/absent and keyed on `council_member_id`.

### (a) Which captured votes are alert-worthy
1. Trigger is a `votes` row only. A transcript vote event is not a trigger in V1 (no `votes` row, no verified member positions, and its comparison branch has never fired on real data, issue #115); it may supply the timestamp link.
2. Never alert on a vote with `result='unknown'` or review reason `header_not_terminal` / `extraction_failed` (no readable result: source or silence). Other flagged votes (`counts_mismatch`, `header_counts_disagree`, `header_inferred_from_counts`) may alert only with the flag stated in the line ("the count and the names on screen did not agree").
3. Member watch: fires on any alert-worthy vote where the member has a resolved `council_member_id` row, linked to an item or not. Unlinked → the line names the meeting and timestamp and says no agenda item is linked; it never guesses one.
4. Payee / street / topic / item watch: fires only through an active `vote_agenda_items` link to a matched item. Unlinked votes produce nothing for these watches (they remain on the site). For video votes require `match_method='timestamp'` with `match_confidence ≥ 0.8` and `needs_review` false; otherwise member watches only.
5. Consent-block votes (`consent_named` / `consent_implicit`): no per-item vote alert in morning mail; the item appears in the weekly digest as "adopted on the consent agenda (one vote covering N items)". A consent vote with any no/abstain is alert-worthy.
6. Role: `vote_role` is empty in production, so V1 cannot claim "final passage". Wording is "the council voted 9–0 on a motion under item N", not "passed the ordinance". Once `vote_role` is written: `adoption`/`unanimous_consent`/`consent_block` = outcome; `amend`/`substitute`/`defer`/`reconsider` = labelled step, alert-worthy for item and member watches; `procedural` = member-watch digest only; `unknown` = treated as a step, never as an outcome.
7. Mobile already distinguishes through `declared_text` (`votes.md:23`): print the declaration verbatim.

### (b) Provisional alert wording constraints
- Only stored fields: result as read (`header_result`), counts, each named position, meeting date, item number/title when linked.
- Must carry the words "read by machine from the meeting video; not the official minutes" and "minutes for this meeting are not yet published" only when `minutes_adopted_at` is NULL and no `minutes_text` vote exists.
- One link to the timestamped video (built by `docket.services.video_links`, as every timed link on the site is) and one to the docket.pub vote anchor.
- No inferred verb: a NULL count is omitted, never printed as 0; no "unanimously" unless all seated members are listed yes; no summary of what the item "means" beyond the stored headline.

### (c) Pairing P to M
Certain pair (all must hold), else **uncertain**:
1. Same `meeting_id`.
2. Both have exactly one active link, to the same `agenda_item_id`, with M's link `explicit` (one-to-one), and neither link points at a heading.
3. P is the only OCR vote and M the only one-to-one minutes vote on that item, or their order among the item's votes matches one-for-one with equal counts of votes on both sides.
4. Once roles exist: same role.
Fallback when M is a consent-block vote or P is unlinked: pair only if M is the unique minutes vote of the meeting whose full position set equals P's exactly (that is a confirmation by identity, so it can only ever yield "no variation").
Uncertain pairing → never a correction email. Both rows show on the site as they do today, and the pair goes to an operator queue. A correction needs a certain pair.

### (d) Material variation — decision table (certain pairs only)

| # | Difference between P and M | Material? | Action |
|---|---|---|---|
| 1 | Canonical outcome differs (pass vs fail, both sides name an outcome) | Yes | Correction |
| 2 | Any member's yes↔no differs | Yes | Correction, names the member(s) |
| 3 | Yes or no count differs by ≥1 | Yes | Correction |
| 4 | A member is yes/no in one and abstain in the other | Yes | Correction (an abstention is a position) |
| 5 | A member is yes/no in one and absent in the other | Yes for that member's watchers only | Correction to member watchers; item watchers get nothing unless row 3 also holds |
| 6 | Abstain↔absent only, counts of yes/no equal | No | Silent; shown on site |
| 7 | One side names no outcome (tabled/deferred/unknown) and the other pass/fail | No email from code | Operator queue (mirrors `_results_differ` skipping, `aligner.py:117-119`) |
| 8 | Identical | No | Silent; site label changes to official |
| 9 | P exists, no M after the meeting's minutes are scanned | No | Silent; site keeps "video only". Minutes "sometimes omit roll calls" (decision 0005), so absence is not a contradiction |
| 10 | M exists, no P | Not a correction | Rule (g): first alert, labelled official, only if never alerted |
| 11 | Item link changed after the alert (rematch, heading hide, manual) | Yes if the alert named an item | One "we filed this vote under the wrong item" correction to readers who got it through an item/payee/topic watch; member watchers get nothing |
| 12 | Role reclassified step↔outcome | Yes only if the email called it an outcome | Correction; V1 never says outcome, so this cannot fire in V1 |
| 13 | P had `needs_review` and M agrees with what was printed | No | Silent |
| 14 | Unresolved member name on either side | Not comparable | Rows 2/4/5 skipped for that member; counts still compared |

Recommendation on abstain/absent: material when it changes a named member from having voted to not having voted (rows 4, 5), immaterial when it is only a relabelling between two ways of not voting (row 6).

### (e) Rate caps
- At most one correction per reader × vote, ever. A second change goes to the site and the operator queue.
- Corrections never send immediately; they ride in the next morning email, at the top, under "Corrections".
- If one meeting yields more than 3 corrections for a reader, send one line per meeting linking to the meeting page.
- Kill switch: if a single minutes ingest would produce corrections for more than 20% of that meeting's paired votes, hold all of them for the operator (a parser fault looks like this; decision 0160's re-read found whole meetings misread).

### (f) Stored so a retry never double-sends
- `vote_alert_sends (reader_id, vote_key, kind, sent_at, payload_hash)` with `UNIQUE (reader_id, vote_key, kind)`, `kind ∈ {provisional, official_first, correction}`, inserted in the same transaction that enqueues the email; a retry hits the constraint.
- `vote_key` must not be the bare `votes.id` for reader votes: Mobile re-reads give new ids (`votes.md:41`). Use `votes.id` for Birmingham and `(meeting_id, resolution_number or raw_text hash)` for reader votes, the same identity `_replace_votes` uses (`votes.md:29`).
- Store a snapshot of what was said (`result, yeas, nays, positions, item id`) on the `provisional` row. The correction compares M against the snapshot, not against the current P row, which a rescan can rewrite.
- `vote_pairs (provisional_vote_id, minutes_vote_id, certainty, verdict, decided_at)` so the comparison runs once per minutes arrival.

### (g) Minutes-only cities (Mobile; Birmingham votes the board never showed)
- The minutes vote is the first and only alert, `kind='official_first'`, labelled "from the official minutes, page N", linking the page viewer. No provisional label.
- It is a late alert for Birmingham (about ten weeks): say the meeting date first, and put these in the weekly digest by default, not the morning mail.
- `needs_review` reader votes (`declaration_not_read`, `declaration_ambiguous`, `declaration_contradicts_count`, `votes.md:25`) do not alert.

### (h) Prerequisites
- `MINUTES_VS_VIDEO_UI` does **not** need switching on. It gates a public block of human-approved transcript findings; vote alerts need a narrower, deterministic row-to-row comparison of `votes`/`member_votes`. Reuse `canonical_result` (`aligner.py`) as the one owner of outcome reading.
- This comparison is `D28`; building it pays that debt and should also fix #162's double count.
- Before item/payee/topic vote alerts ship for Birmingham: the link methods decision 0175 allows must be on and the linked share measured on 2026 meetings at the operator's 97% bar (GOALS Known unknowns). Until then: member alerts on any vote; item-linked alerts only for links at confidence ≥0.8 that are not to headings.
- The site must show a certain pair's disagreement beside both votes before any correction email links to it (source or silence: the email cannot be the only place the disagreement exists).

## 5. Phasing

- **V1 (small, honest):** member-vote alerts and item-linked vote alerts from OCR for Birmingham, labelled machine-read, never the word "final"; Mobile `official_first`; the send log with snapshots. No correction emails. When minutes arrive, run the pairing and the table and write verdicts to `vote_pairs` only (shadow mode), visible in admin.
- **V1.1:** correction emails for rows 1–4 on certain pairs, after the shadow log has covered at least 10 meetings with both sources and the operator has read every would-be correction.
- **V2:** role wording once `vote_role` is written in production; rows 5, 11, 12; payee/street/topic vote alerts once linking meets the bar.

## 6. Testing on real history, and the expected volume

- Replay script (read-only, on a local copy per decision 0164's practice): for every Birmingham meeting holding both `video_ocr` and `minutes_text` votes, treat each OCR vote as P at its `created_at`, each minutes vote as arriving later; run pairing and the table; print per meeting: OCR votes, certain pairs, uncertain, verdict per row number. The operator reads every "material" row against video and minutes before V1.1.
- Fixtures: one test per table row, plus 2364's shape (OCR vote on one item vs consent vote covering 39) asserting "uncertain → no email", plus a retry test asserting the unique key blocks a second send.
- Volume, bounded from repo numbers, not measured: 279 OCR votes exist in total since the OCR port of 2026-05 (`GOALS.md` Non-goals; `plan-counts-q1-q4.txt:99`), about 35 a month, 1–5 per council meeting (live probe). That is the ceiling on provisional vote alerts and on pairs. The mismatch rate is unmeasured. If it were 5–10% (an assumption, stated as one), corrections would be about 2–4 votes a month before the per-reader filter; most readers would see zero in most months. The replay replaces this guess with a count.

## 7. Gaps in this research
- Did not read `docs/specs/video-links.md` or the bodies of decisions 0161–0163, 0166, 0168–0170, 0175 (titles only).
- Did not query production; the count of meetings/votes with both sources is still unknown (issue #162).
- Did not confirm whether transcript vote events carry member positions.
- Only one both-source meeting (2364) was seen live; no rendered disagreement was found.

