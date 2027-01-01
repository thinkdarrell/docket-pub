# Reader accounts: the six open questions, researched 2027-01-01

Research the operator asked for on 2027-01-01 after reading `docs/specs/reader-accounts-and-watch-lists.md` and `docs/research/2026-12-31-reader-accounts-and-watch-lists/`: answer the six open to-dos in section 5 of the draft spec and cut the work into plans the factory can run. It is input to plans, not a description of current behaviour. Nothing here has been ruled on by the operator.

## How it was done

Agents (Claude), each with one question, read the repository at commit `31f66c4`, the email providers' and the cities' public pages, and made a limited number of polite requests to the live site (14 for the data baseline, 13 for the vote probe, 119 under one a second for the matching sample, two `curl -sI` for headers) and to the cities' GIS servers and the Census geocoder (46 requests, 0.2 s apart). No production database was read. No `venv/` existed in the checkout the agents read, so `./tools/verify` was not run and route counts come from an AST walk of `src/docket/web/*.py`, not from Flask's `url_map`. Each note marks a claim as observed, inferred or not verified; those marks are kept.

The numbered files and the two baselines are the agents' notes with the session's scratch paths shortened and an answer put first; they were not rewritten, so some repetition remains. Paths in them that begin `gis/`, `matching/` or `probe/` name work files that were not saved here.

## The six open to-dos, answered

| To-do (spec section 5) | Answer | Evidence |
| --- | --- | --- |
| Email provider selection | Resend Pro, $20 a month, sending sign-in mail and alert mail from two subdomains, behind one provider-neutral function; Postmark is the named fallback for sign-in mail only. Resend passes our own `List-Unsubscribe` headers, accepts an `Idempotency-Key`, and signs webhooks; Postmark's broadcast stream rewrites the unsubscribe headers unless its support approves otherwise. | `01-email-provider.md` |
| Municipal GIS boundaries | Birmingham's 2018 Open Data file is stale and must not be used: the city's current layer differs from it on 63 of 918 sampled in-city points (6.9%). The current layer on `gisweb.birminghamal.gov` agrees with the plan adopted in 2022 (2 of 1,195 sampled points differ). Mobile's layer was pulled from the city's own REST server (layer 1 of `Operational_Map_Data1_MS`), not from an ArcGIS Hub, where none was found. Vestavia Hills has nothing to look up; Homewood has wards and no GIS layer was found. | `02-district-boundaries.md` |
| Payee resolution scope for V1 | A watch is a normalized phrase matched as a whole-word phrase against the extracted field and the item's own full text; no fuzzy match decides an alert, and trigram similarity only proposes merges to the operator. Entities are built from the trailing 24 months and forward, none from 2008 to 2023. On 490 item cards a cleaned name matched as a phrase found all 24 true items with one possible false alarm; plain search found 58%. The sample is six weeks, one body, on the site's rewrite and not the city's text, and is not held out. | `03-payee-street-topic-matching.md` |
| Material variation threshold | A decision table over certain pairs only: a changed outcome, a member's yes against no, a yes or no count off by one or more, or yes/no against abstain is a correction; an uncertain pairing never is. One correction per reader and vote, in the next morning email. V1 sends no correction emails: the pairing runs in shadow and writes verdicts for the operator; corrections start after 10 meetings with both sources have been read. `minutes_vs_video` compares transcript events with minutes, not vote rows, and is not the tool. | `04-vote-correction-rule.md` |
| Privacy and Terms copy | Drafted, with the owner's open points marked `[OWNER: ...]` and five points marked for a lawyer. CAN-SPAM most likely does not reach a free alert with no advertising; Gmail's and Yahoo's sender rules bind in practice. Not legal advice. | `05-privacy-and-terms.md`, `privacy-draft.md`, `terms-draft.md`, `email-copy-draft.md` |
| Held-back evaluation ownership | The operator owns the bar, the rulings and a sample of about 40 agreed rows plus every row the third reader could not settle. Blind reader sessions build the labels under decisions `0164`, `0165` and `0176`; a committed script scores; no session that writes matching code opens the held file. About one hour of the operator's time for Stage 1. | `06-held-back-evaluation.md` |

`plan-sequence.md` is the plan the answers lead to. `decisions-draft/` holds five decision records in the repository's format, without numbers; a plan graduates them. `baseline-data.md` is the state of the data and code the plans start from. The security baseline, the file-by-file state of form protection, the signing key, rate limits, headers and caching that the claims below cite, is kept outside this repository because the repository is public; the operator holds it. `market.md` is the business reading; its prices came from search-result summaries and were not confirmed on the vendors' pages.

## Corrections to the 2026-12-31 synthesis

Each was read in the file named; none was checked by running code.

- `D161` is cited for the neighborhood schedule. `D161` does not appear in `docs/DEBT.md` (two greps); the neighborhood-schedule row is `D162`, and it is about the schedule being loaded on first use. The "2026 only" claim was not verified. (`baseline-data.md`, section 5.)
- `D197` is cited as the debt row for sign-up rate limits. `D197` is about the minutes page viewer holding the four threads, says the rate rule "is the operator's choice in Cloudflare's dashboard, not a factory session's", and suggests 20 to 30 requests a minute on `/al/*/meetings/*/minutes/*`. That there is no application rate limit is confirmed (`docs/specs/crawlers.md`); the plan amends `D197` or adds a row. (The security baseline, kept outside this repository, claim 3.)
- "Missing CSRF on 29+ admin POST routes": there are 42 state-changing routes, all POST, all under `/admin`; 6 carry CSRF (`admin_transcripts.py:19-24`) and 36 do not: `admin.py` 32, `admin_badge_review.py` 2, `auth.py` 2. Login and logout are in neither `D14` nor issue #83. A line grep of `admin.py` gives 27 because five decorators are split over lines. (Claim 2.)
- "The 50 admin routes": 50 is `admin.py` alone. The admin surface is 63 routes and the whole app 105. (Claim 1.)
- "Refuses to start if SECRET_KEY equals the `.env.example` placeholder": there are two placeholder strings. `.env.example:7` holds `generate-a-secure-key-here`; the code's fallback (`config.py:31`) and `docker-compose.yml:26` hold `dev-secret-change-in-production`. A check on the first alone misses the one the code uses. `FLASK_ENV` defaults to `development`, so today's hardening fails open if that variable is missing. (Claim 5.)
- CSRF "via flask-wtf": `src/docket/web/csrf.py` (36 lines) already exists, is a Jinja global and has tests; `flask-wtf` is not installed. The gate is a retrofit of 36 routes, 24 templates and 16 test files. (Claim 13.)
- `flask-limiter` "resolving visitor IP": `ProxyFix` is set without `x_for` (`web/__init__.py:40`), so `request.remote_addr` is Railway's proxy; nothing reads `CF-Connecting-IP`. The Railway origin hostname is written in the repository, so that header is only as good as the origin lock. One gunicorn process makes in-memory limiter storage correct; no Redis is needed. (Claim 12.)
- `minutes_vs_video` is described as the basis of the correction rule. It compares transcript events with minutes; transcripts write no `votes` rows, and issue #115 records that its vote branch has never produced a note on real data. The two vote sources are never paired today (`docs/specs/votes.md:13-15`, `D28`). (`04-vote-correction-rule.md`, section 1.)
- The checklist's "9 done, 16 partly, 11 open, 4 operator-only, 1 outdated": `docs/SECURITY_CHECKLIST.md` holds 41 boxes and none is ticked. The split is written nowhere in the repository and could not be reproduced. (Claim 10.)
- "Roughly 12 pages a second" and "440 to 460 MB, +12 MB a week": no source found in the repository; `GOALS.md:46` confirms only the 1 GB volume. "Minutes lag roughly 10 weeks" (`synthesis.md:22`) cites no measurement. (Claims 7 and 8; `04`, section 2.)
- Vote alerts assume votes are linked to items. The true baseline of 2026-12-28 is 4,685 of 10,520 Birmingham votes linked (44.5%), and 49 of 100 sampled links read wrong (`GOALS.md`, Known unknowns). `vote_role` is not populated (`053_vote_link_reasons.py:23-27`).
- Confirmed as written: one of five security headers live (HSTS), no `/privacy` or `/terms` route, one worker and four threads, the 1 GB volume, the worker near 954 MB, `districts` without geometry, and the "Massey Asphalt Paving" search result.

## What was not verified

| Not verified | Who, and when |
| --- | --- |
| Production's `SECRET_KEY` and `FLASK_ENV`, database size and growth, Cloudflare dashboard settings, whether the Railway origin answers directly | Operator, sitting A, before plan 1 is deployed |
| The share of items with a counterparty or an address over the whole database, and any matching on `title` and `description` (the sample read the site's rewrite) | Plan 2's first milestone, on the operator's export |
| Street normalizer accuracy (its "truth" was its own output) and payee grouping (hand-made while writing the rule) | Plans 7 and 8 on tuning meetings, then plan 10 on held meetings |
| The OCR-against-minutes mismatch rate; 2 to 4 corrections a month rests on an assumed 5 to 10% | Plan 9's shadow log, read by the operator over 10 meetings |
| Resend's bounce payload fields, webhook time-out and source addresses, whether its DKIM covers the `List-Unsubscribe` headers, its tracking defaults | Plan 4's author, on Resend's pages, and the operator's first test send |
| Birmingham's redistricting ordinance number and date ("April 2022, 7-2" is from search summaries), Mobile's ordinance, any reuse licence for either city's REST data, Homewood's ward map, the Census geocoder's limits and terms | Plan 3's author at authoring; the licence question is the operator's |
| The five `[LAWYER]` points and every `[OWNER: ...]` mark in the drafts | Operator and a lawyer, before plan 5 turns its flag on |
| Every price in `market.md` | Nobody yet; not needed by plans 1 to 11 |
| Minute and row estimates for the evaluation, and each plan's milestone count | Each plan's author; observed figures go in the plan's retrospective |

## What the draft spec should change

1. Vote alerts in V1 are limited to member watches and to items with an active link; an email never calls a vote final.
2. Corrections run in shadow first: V1 pairs the rows and records verdicts, and sends no correction email until the operator has read the would-be corrections of 10 meetings.
3. Section 2 gates 3 and 6: Turnstile and the privacy and terms pages move out of "Milestone 0" into the sign-in plan, which is the first to add a public form. Cite `D14` and #83 for 36 of 42 routes, and a new debt row, not `D197`, for rate limits.
4. The PO box is not a launch blocker: a postal address is not required for a free alert with no advertising. Rent it before any email promotes a paid tier. This is the owner's choice (see Contradictions below).
5. The start-up check refuses both placeholder strings, and does not depend on `FLASK_ENV`.
6. Matching reads the item's full text (`title` and `description`), not only the one counterparty and one address stored per item; a name is merged only by a stated rule or the operator.
7. The reader's address is never stored: the lookup keeps the district, and a street watch keeps the street name.
8. Stage 3 cannot test corrections, because a disagreement may not occur in 2 to 4 weeks. Stage 1 tests the correction rule on historical pairs; Stage 3 checks only that agreeing minutes send nothing.
9. Stage 1 adds the operator's reading of a 40-row sample, which the vote pilot never had (`0176` records that two readers of one kind agreed on all 357 rows).
10. Section 5's provider row names Resend and two sending subdomains; the Birmingham 2018 file is named as not to be used.

## Contradictions between notes

- Postal address. `01-email-provider.md` says the PO box need not block launch; `05-privacy-and-terms.md` recommends meeting CAN-SPAM's terms from day one, with the box rented before the first outside email. Both agree it is not legally required today. The plan follows the first and leaves the choice with the owner.
- House numbers. `03` proposes a street watch with an optional house-number range; `05` defaults to street name only, with the hundred block added only if the replay shows too many false alarms. The plan follows `05`. Addresses printed in the city's own agenda text are stored against the item either way.
- Send-log life. `05` defaults to 90 days; `04` wants at most one correction per reader and vote "ever". The vote-alert record is kept apart from the 90-day send log for that reason.

## Files

- `01-email-provider.md` to `06-held-back-evaluation.md`: one per open question.
- `privacy-draft.md`, `terms-draft.md`, `email-copy-draft.md`: the drafts, with their `[OWNER: ...]` marks.
- `baseline-data.md`: what the code holds today. The security baseline is kept outside this repository.
- `market.md`: business and market notes.
- `plan-sequence.md`: the eleven plans, the operator's sittings, the rules and the acceptance stages.
- `decisions-draft/`: five unnumbered decision records.
