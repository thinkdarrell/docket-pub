# The sequence of plans for reader accounts and watch lists

Proposed 2027-01-01 from the research in this directory. Not a plan and not current behaviour: each entry is the input to one `/cycle-plan` run. Milestone counts and durations are estimates. The slugs are proposals; `/cycle-plan` fixes them.

The first plan is already authored as `plans/active/public-forms-are-safe-to-open.md`.

`AGENTS.md` allows one factory run at a time, and five plans were active at commit `31f66c4`, so "can start" below means "depends on nothing", not "can run beside another".

## The eleven plans

### 1. `public-forms-are-safe-to-open`

- Seen when done: `./tools/verify` fails if a state-changing route lacks CSRF; the site answers with all five security headers; a start with either placeholder secret is refused.
- Needs first: nothing.
- Milestones: 4 to 5.
- Acceptance: 42 of 42 POST routes validate a token (36 lack one today, login and logout among them); both placeholder strings refused whatever `FLASK_ENV` says; rate limits keyed on `CF-Connecting-IP` with in-memory counts; `Cache-Control` set on HTML so a response that varies by session is never cached; verify's time stated before and after.
- Goal: already authored; run `/cycle-run plans/active/public-forms-are-safe-to-open.md`.

### 2. `watch-replay-is-scored-blind`

- Seen when done: the operator runs one command on a local copy and gets recall and false-alarm rate per watch type on tuning meetings, with the held labels made and unopened.
- Needs first: the operator's export of 12 months of Birmingham (sitting A).
- Milestones: 5 to 6.
- Acceptance: classes by decision `0165`; conventions file committed with its hash before a held row is read; readings hashed and the hash committed before any comparison; the before number on tuning meetings recorded; the replay is not in `./tools/verify`.
- Goal: `/cycle-plan Build the held-out replay for watch matching: a local copy named docket_pilot_watches under decision 0164, meeting classes by decision 0165, a committed conventions file for what counts as a mention per watch type, about 60 watches half committed and half hidden in the run directory, item-by-item blind labels by two readers and a third under decision 0176, and scripts/watch_replay.py score printing recall and false alarms per watch type with a 20-row minimum. The operator exports production once before the first milestone and reads 40 agreed rows plus every unsettled row; the operator's run sits between two milestones and its output is named by path. The replay stays out of ./tools/verify and includes historical OCR and minutes vote pairs for the correction rule.`

### 3. `an-address-shows-its-district`

- Seen when done: a reader types a Birmingham or Mobile address and sees the district, the member and a link to the city's map; nothing of the address is kept.
- Needs first: the two boundary files fetched and committed by the author.
- Milestones: 4 to 5.
- Acceptance: Stage 2, 300 real addresses, 100% agreement on unambiguous interior addresses; a test that no table, log or analytics event holds the address.
- Goal: `/cycle-plan Add /al/<slug>/district/ for Birmingham and Mobile: an address goes to the US Census geocoder, the point is placed in the city's own current council district layer (Birmingham gisweb CityCouncil/CouncilDistricts/MapServer/0, 9 districts; Mobile maps.cityofmobile.org Operational_Map_Data1_MS layer 1, 7 districts), saved in the repository simplified with source URL and retrieval date, with no PostGIS. The address is never stored or logged and the form is not a search form; Birmingham's 2018 Open Data file is not used; Vestavia Hills and Homewood say plainly that there is no lookup. Acceptance is 300 real addresses with full agreement on unambiguous interior ones, the list built by the author and committed.`

### 4. `docket-sends-each-email-once`

- Seen when done: the operator sends a test message twice with one key and one arrives; an unsubscribe click without sign-in stops mail; a bounce suppresses the address.
- Needs first: nothing in code; the Resend account and DNS records for a live send (sitting A).
- Milestones: 4 to 5.
- Acceptance: a unique constraint makes a retry unable to send twice; `List-Unsubscribe` and `List-Unsubscribe-Post` on every alert; webhook signature checked; plain text and HTML; no provider call in any test.
- Goal: `/cycle-plan Build the email sender in src/docket/services/: one provider-neutral send function with a Resend adapter, a send log with a unique key written in the same transaction that enqueues the message, a signed one-click unsubscribe endpoint that needs no sign-in and never expires, a signed webhook for bounces and complaints feeding a suppression list kept as keyed hashes, and plain-text plus HTML templates from the committed copy. Two sending subdomains, one for sign-in and one for alerts; tracking off; send-log rows deleted after 90 days. No milestone calls the provider: the operator's test send is in Validation.`

### 5. `a-reader-signs-in-by-email-link`

- Seen when done: with the flag on, a reader signs up, confirms, signs in by link, and deletes the account; `/privacy/` and `/terms/` are live.
- Needs first: plans 1 and 4.
- Milestones: 5 to 6.
- Acceptance: the link opens a page with a button, so a mail scanner's fetch signs nobody in; unconfirmed sign-ups expire in 24 hours; Turnstile on the sign-up form; the "no cookies" sentence in `about.html` corrected in the same change; flag off by default; no SQL under `src/docket/web/`.
- Goal: `/cycle-plan Add reader sign-up and sign-in by emailed link behind a flag that is off in production: double opt-in, a provisional table swept after 24 hours, a link that opens a confirm page with a button, Cloudflare Turnstile on the sign-up form, account deletion, and /privacy/ and /terms/ rendered from the committed drafts with the owner's marks filled. Minimum age 13, unsubscribe stops mail and keeps the account, an account with all mail off for 12 months is deleted, htmx is served from static/. The postal address is a setting that may be empty.`

### 6. `a-watch-on-a-member-or-topic-finds-its-items`

- Seen when done: tuning scores for member and topic watches printed by the replay.
- Needs first: plan 2.
- Milestones: 4 to 5.
- Acceptance: every topic label stored, keywords matched as whole words, member matched on `council_member_id`; scores on tuning meetings recorded as "adjusted on".
- Goal: `/cycle-plan Build the member and topic matchers for watches and score them on the replay's tuning meetings: store every topic label per item in a new table and keep agenda_items.topic as the primary, rewrite the keywords as whole-word patterns with action_type as a second signal, and match a member watch on sponsor and on votes by council_member_id for votes with an active link. Topic watches go to the weekly digest by default. Held meetings are never read.`

### 7. `a-watch-on-a-street-or-neighborhood-finds-its-items`

- Seen when done: tuning scores for street and neighborhood watches; the count of items whose address list was not fully read.
- Needs first: plan 2.
- Milestones: 4 to 5.
- Acceptance: `street_key` makes "Ave W" and "Avenue West" one; addresses read from `title` and `description` as well as the field; an item flagged "list not fully read" sends no street alert from a guess.
- Goal: `/cycle-plan Build the street and neighborhood matchers and score them on the replay's tuning meetings: a pure street_key and find_addresses, a table of every address found in an item's location field and its title and description, and a watch that is a street name (no house number in V1). An item whose text says more properties than were found is flagged and counted, not guessed. Held meetings are never read.`

### 8. `a-watch-on-a-payee-finds-its-items`

- Seen when done: a payee search box and page for the last 24 months; an operator merge queue; tuning scores.
- Needs first: plan 2. The riskiest of the three matchers, so last.
- Milestones: 5 to 6.
- Acceptance: whole-word phrase match on the field and the full text; no merge without a stated rule or the operator; a one-token form under 5 letters matches the field only; the alert line says "named as the counterparty" or "named in the agenda text".
- Goal: `/cycle-plan Build payee matching for watches from the trailing 24 months forward: a pure payee_normal_form, entities and aliases created from the counterparty field only, an operator merge queue fed by trigram similarity of 0.5 or more where either side has two mentions, and a whole-word phrase match against the normalized counterparty and the item's title and description. Nothing merges on its own and nothing from 2008 to 2023 is loaded. Score on the replay's tuning meetings; held meetings are never read.`

### 9. `a-watched-item-sends-one-alert`

- Seen when done: on the operator's addresses, a morning-after email and a weekly digest, each line linked to the city's document; vote pairs and verdicts visible in admin.
- Needs first: plans 4, 5 and 6 (7 and 8 add watch types as they merge).
- Milestones: 5 to 6.
- Acceptance: runs inside the worker's schedule with no second heavy process; a worker retry sends nothing twice; vote alerts labelled machine-read, for member watches and linked items only; corrections in shadow; operator steps listed in a `docs/DEBT.md` row triggered by the merge.
- Goal: `/cycle-plan Add the worker task that, after the daily ingest, matches new items, hearings and votes against every watch and sends one morning email per reader, plus a weekly digest per city, through the existing sender and its send log. Vote alerts go only to member watches and items with an active vote link, are labelled machine-read and never say final; when minutes arrive the pairing and the decision table run in shadow, write vote_pairs verdicts for admin and send no correction. Everything is behind the reader flag; deploy, variables and the cache rule are the operator's, listed in a debt row.`

### 10. `watch-replay-meets-the-bar`

- Seen when done: one committed score on held meetings and the operator's ruling.
- Needs first: plans 6 to 9.
- Milestones: 2 to 3.
- Acceptance: rules fixed at a named commit before the score; at least 95% recall and under 5% false alarms overall, per type where 20 rows exist; a miss is reported as a miss and `reserve` is kept for one re-measurement.
- Goal: `/cycle-plan Take the release score for watch matching once: name the commit the rules are fixed at, have the operator run scripts/watch_replay.py score against the held labels on the local copy, commit the output, the labels and the readings under docs/research, and record the operator's ruling against 95% recall and under 5% false alarms. No rule changes after the score; a miss goes to a successor plan that measures on the reserve class.`

### 11. `thirty-watches-run-on-production`

- Seen when done: a final report after 2 to 4 weeks of 30 committed watches across Gmail, Outlook and iCloud.
- Needs first: plan 10 and the deploy (sitting B).
- Milestones: 3.
- Acceptance: zero missed mentions against the weekly ledger, every line sourced, unsubscribe clicked once per provider, agreeing minutes send no duplicate. Correction triggering is not tested here.
- Goal: `/cycle-plan Build the live check for reader alerts: a committed list of 30 watches, some expected to fire and some to stay silent, a weekly export line for the operator, blind labelling of each week's items against the 30 watches, and a script that compares the ledger with the send log. The operator's inbox checks and the weekly export are in the runbook, not in any milestone; the closing milestone writes the report from the operator's saved outputs, named by path.`

## What can start today

Plans 1, 2, 3 and 4 depend on nothing in code and can go in any order; plan 1 is written. Plan 2 waits only on the operator's export, plan 4's live send on the provider account. Plans 6, 7 and 8 are independent of each other.

## The operator's steps, in three sittings

To be kept as `docs/runbooks/reader-accounts-operator-steps.md`.

Sitting A, day one, because of lead times:

| Step | Lead time |
| --- | --- |
| Rule on the five draft decisions and the owner's marks in the drafts | none; the plans' goals assume the defaults |
| Resend account, Pro plan, DNS records for two subdomains | DNS verification; Resend's stated time was not read (a search summary gave up to 48 hours for Postmark) |
| Production export to `docket_pilot_watches` (`scripts/pilot_snapshot.py`) | about 10 minutes |
| Read production's `SECRET_KEY`, `FLASK_ENV`, database size | minutes |
| Railway volume 1 GB to 5 GB (and the `GOALS.md` Constraint rewritten by a plan) | minutes |
| Turnstile keys; three test mailboxes (Gmail, Outlook, iCloud) | minutes |
| Lawyer's review of the drafts and five points | days to weeks |
| PO box, if the owner wants it before launch | days; not a blocker |

Sitting B, after plan 9 merges: Railway variables; the Cloudflare cache rule and the origin lock; deploy with the flag off; flag on for the operator's addresses only; one test send.

Sitting C, weekly during Stage 3: the export line (about 5 minutes) and the inbox checks (about 15 minutes).

## Twelve rules from past trouble

From `06-held-back-evaluation.md`, Part B and C, where each is tied to the plan that went wrong.

1. Settle the six to-dos as decisions before `/cycle-plan` and put the answers in the goal, or the run stops with questions.
2. Six milestones or fewer per plan; eight back to back is the longest run measured.
3. No milestone's acceptance or Progress text holds a production read, a deploy, a DNS or provider step, or a secret.
4. Where real rows are needed, two milestones with the operator's run between, its output named by path.
5. The author fetches every outside fact at authoring and commits the script or the whole source file; no milestone goes looking.
6. Build the measurement first and record the before number.
7. Keep the replay out of `./tools/verify`; state verify's time before and after (continuous integration already takes 311 to 418 s of 480).
8. Everything ships behind a flag that is off in production.
9. Every operator gate has a written default.
10. No outside review while a run is in flight.
11. One verify per checkout; merge plans one at a time, because `docs/DEBT.md` conflicts when `main` moves.
12. Never record a debt as paid, or a fault as fixed, on a check narrower than the claim.

## The acceptance stages, and who does what

| Stage | What | Sessions | Operator |
| --- | --- | --- | --- |
| 1, replay scored blind | 12 months of Birmingham in publication order; only held meetings scored; 95% recall, under 5% false alarms; the correction rule on historical pairs | Blind readers label; a committed script scores; builders never open held rows | The export, 40 agreed rows plus unsettled rows (30 to 45 minutes), two rulings |
| 2, 300 addresses | Lookup against the cities' layers; full agreement on unambiguous interior addresses | Author builds and commits the list; the test runs in the plan | Reads the disagreements |
| 3, 30 live watches | 2 to 4 weeks on production, three inbox providers; no missed mention, no duplicate on agreeing minutes | Label each week's export; compare with the send log | Weekly export, inbox placement, one unsubscribe click per provider |

Stages 1 and 3 run on the operator's machine; a cloud session has no run directory.

## Later jobs, as named successors

- The payee ledger, 2005 onward, with a measured wrong-merge rate: after plan 8.
- Renewal and going-to-bid alerts: after the ledger; needs a contract-term field the extraction does not have.
- Hearing alerts in time to speak: after plan 9; every 2026 hearing date checked by hand first.
- The firm tier (billing, seats, exports): after plan 9 and the ledger.
- The personal feed and follow buttons (the spec's V2): after plan 9.
- Correction emails (V1.1): after the shadow log has covered 10 meetings.

## A first week

An estimate: a plan takes about 17 minutes to author and a milestone 10 to 20 minutes, and nothing here has been run.

- Day 1: sitting A. Run plan 1. Author plan 2.
- Day 2: merge plan 1. Run plan 2 to its operator step; the operator runs the export step; finish plan 2. Author plans 3 and 4.
- Day 3: run and merge plan 3, then plan 4.
- Day 4: plan 5; plan 6.
- Day 5: plans 7 and 8.
- Days 6 and 7: plan 9; sitting B; plan 10. Plan 11 then runs for 2 to 4 weeks.
