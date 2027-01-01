**Target Repo Path:** docs/specs/reader-accounts-and-watch-lists.md  
**Status:** Draft for Engineering Review  
**Target Branch:** plan/reader-accounts-and-watch-lists  
**Owner Decisions Locked:** 2026-12-31

# 1. Product Scope and Phasing

## V1 (Launch Scope)

- **Pricing:** Free-only for residents and reporters. Data model must include a clean tier/entitlement hook so paid firm tiers can be added in Phase 3 without schema rewrites.

- **Cities:** Birmingham and Mobile at launch (extendable to Vestavia Hills and Homewood with clear UI labels where votes or hearings are unavailable).

- **Auth & sign-up:** Passwordless email magic links with double opt-in. Unverified sign-ups and draft watches live in a short-lived provisional table that auto-expires. Every email carries a signed, one-click unsubscribe link that works without signing in.

- **Watch types:**

  1.  **Street or address** (normalized street-variant matching)

  2.  **Address-to-district lookup** ("Enter your address -\> District X", showing the user's council member and upcoming items nearby, backed by verified municipal GIS boundaries with source links)

  3.  **Company / Payee** (includes payee search, payee detail/information surface, and company watch-lists built on normalized counterparty data)

  4.  **Council member** (sponsor and vote activity)

  5.  **Topic** (upgraded beyond single first-match-wins labeling where needed to prevent missed mentions)

  6.  **Neighborhood** (linked to extracted neighborhood facts and upcoming neighborhood meeting schedules)

- **Delivery rhythms:**

  - **Morning-after alert:** Daily post-ingest email when a watched target appears on a newly posted agenda, public hearing notice, or newly detected vote.

  - **Weekly city digest:** Consolidated weekly rollup per city summarizing matched items, dollar totals, and votes.

- **Vote alert rules (OCR/Transcript vs. Official Minutes):**

  - Trigger alerts immediately when a vote is captured via **OCR and/or transcript**, clearly labeled as provisional/machine-read, distinguishing procedural/amendment votes from final outcomes, and linking to the timestamped video/transcript source.

  - When official **minutes** arrive later, **do not send a duplicate alert** unless there is a material variation against the OCR/transcript record (for example, outcome flip, tally mismatch, or member vote disagreement). When a material variation occurs, send a clearly labeled correction/update alert linking to the official minutes page.

## V2 (Fast Follow)

- Authenticated /my-docket/ on-site personal feed showing recent matches across all followed targets.

- Inline follow/unfollow chips across item, meeting, payee, topic, and member pages.

## Phase 3 (Commercial Expansion)

- Paid B2B firm tier (Stripe Billing with card and ACH support): higher watch limits, multi-city coverage across expanded Alabama governments, priority delivery, and CSV export.

# 2. Mandatory Milestone 0 Prerequisites (Security & Operations)

No public sign-up or watch-management POST route may ship to production until these gates from docs/SECURITY_CHECKLIST.md close with tests in ./tools/verify:

1.  **Rate limiting (D197):** flask-limiter active on sign-up, magic-link request, address lookup, and search routes, correctly resolving visitor IP behind Cloudflare and Railway.

2.  **CSRF & secrets (D14, \#83):** CSRF protection enabled across all state-changing routes (existing admin POST routes and new reader POST routes). App refuses to start if SECRET_KEY equals the .env.example placeholder.

3.  **Security headers & bot defense:** Live CSP, X-Content-Type-Options: nosniff, X-Frame-Options: DENY, Referrer-Policy, and HSTS; Cloudflare Turnstile on public sign-up forms.

4.  **Safe caching:** Cloudflare rules cache anonymous public HTML while bypassing cache on any request carrying a session cookie.

5.  **Storage:** Railway Postgres volume expanded from 1 GB to 5 GB before deploying new migrations.

6.  **Legal & compliance:** Approved Privacy Policy and Terms pages live; USPS PO Box postal address in every email footer.

# 3. Architecture & Editorial Guardrails

- **Source or silence (docs/PRINCIPLES.md):** Every alert and digest line must link directly to the city's source document (agenda PDF, minutes page, or timestamped video moment) plus the corresponding docket.pub permalink.

- **Service layer transactions (ARCHITECTURE.md):** Nothing under src/docket/web/ executes SQL; all reader, watch, and dispatch transactions live in src/docket/services/.

- **Worker memory ceiling (GOALS.md):** Alert matching and email dispatch run inside the existing worker schedule without spawning secondary heavy Python processes.

- **Deliverability hygiene:** Automatic bounce/complaint suppression via provider webhooks, idempotent send logs (preventing duplicate alerts on worker retries), and plain-text + HTML email templates.

# 4. Acceptance Criteria & Evaluation Plan

Made-up fixtures are for unit tests only and never count as release scores.

1.  **Stage 1 (Pre-Deploy Offline Replay):** Replay 12 months of real Birmingham meetings in publication order against a hidden hand-labeled watch set. Target: **at least 95% recall** of true mentions and **under 5% false alarms**.

2.  **Stage 2 (District Lookup Check):** Verify address-to-district resolution against official city boundary maps on 300 real addresses (100% agreement on unambiguous interior addresses).

3.  **Stage 3 (Pre-Announcement Live Check):** Run 30 operator-held watches on production for 2 to 4 weeks across three major inbox providers (Gmail, Outlook, iCloud/Apple Mail) and verify zero missed mentions, zero ungrounded claims, working one-click unsubscribe, and accurate OCR-vs-minutes discrepancy triggering.

# 5. Open Team To-Dos Before Implementation

| Item | Status | Action Needed |
|----|----|----|
| **Email provider selection** | Open (leaning Resend Pro) | Dev team to compare Resend Pro vs. Postmark Basic on bounce webhooks, transactional/broadcast stream separation, Flask integration, and DNS setup, then draft docs/decisions/01XX-email-delivery-provider.md. |
| **Municipal GIS boundaries** | Open | Dev team to verify whether Birmingham's 2018 Open Data GeoJSON reflects current post-2020 Census council districts (cross-check gisweb.birminghamal.gov) and pull Mobile's active Council District dataset from Mobile's ArcGIS Hub. |
| **Payee resolution scope for V1** | Open | Dev team to propose a bounded V1 payee normalization and search strategy (avoiding a full 2008 ledger blocker while beating raw keyword search). |
| **Material variation threshold** | Open | Define exact rules for when official minutes trigger a correction alert over an earlier OCR/transcript vote alert (ties into minutes_vs_video). |
| **Privacy & Terms copy** | Pending owner iteration | Draft plain-language privacy/terms copy covering stored email data, provisional tables, and unsubscribe deletion for owner review. |
| **Held-back evaluation ownership** | TBD | Confirm who builds and verifies the private outside-the-repo replay labels and 30 live watches before Milestone 2 begins. |
