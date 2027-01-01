**Target Repo Path:** docs/research/2026-12-31-reader-accounts-and-watch-lists/synthesis.md  
**Date:** 2026-12-31  
**Branch:** plan/reader-accounts-and-watch-lists  
**Inputs:** Consolidated from the 2026-12-28 (resident follow/digest) and 2026-12-31 (watch-lists/alerts) planning sessions and codebase audits.

# 1. Current Codebase Baseline

- **Reader accounts and email:** None exist under src/. Existing auth (src/docket/web/auth.py, migration 006_admin_users.py) covers only the 50 admin routes. Public subscriptions are limited to fixed RSS feeds (/al/\<city\>/upcoming-hearings.rss, /coverage.rss) and a calendar feed (/al/\<slug\>/coming-up.ics).

- **Extracted item fields:** src/docket/ai/extraction_schema.py already extracts counterparty, funding_source, procurement_method, address, parcel, and neighborhood per processed item, though no public payee page, totals view, or address lookup exists.

- **Search and matching gaps:**

  - **Payees:** Stored as unnormalized free text with no measured error rate. A live query for "Massey Asphalt Paving" returned 1 true match followed by 19 unrelated "paving" items.

  - **Streets/addresses:** Written inconsistently across agendas; single items can reference dozens of properties.

  - **Topics:** Assigned in src/docket/enrichment/topics.py as one label per item (first keyword match wins), which misses secondary topics.

  - **Districts and neighborhoods:** The districts table holds only names and numbers (no boundary polygons). The checked-in neighborhood schedule covers 2026 only (D161).

  - **Votes:** Official Birmingham minutes arrive roughly 10 weeks after a meeting, while OCR and transcript vote signals arrive much earlier. minutes_vs_video exists in code but is currently switched off (docs/specs/operations.md).

- **Security and capacity blockers:**

  - docs/SECURITY_CHECKLIST.md has 41 boxes (9 done in fact, 16 partly, 11 open, 4 operator-only, 1 outdated).

  - Missing protections blocking public forms: zero rate limiting (D197), only 1 of 5 security headers live (HSTS only), missing CSRF on 29+ admin POST routes (D14 / issue \#83), placeholder SECRET_KEY fallback with no fail-closed startup check (src/docket/config.py), and no privacy/terms pages.

  - Current serving capacity is roughly 12 pages/sec (1 gunicorn worker, 4 threads, no Cloudflare HTML caching).

- **Infrastructure limits:** Production Postgres on Railway sits at ~440 to 460 MB against a 1 GB volume cap (+12 MB/week). The Railway worker idles near 954 MB; heavy jobs must not spawn a second heavy Python process.

# 2. Market and Editorial Guardrails

- **Source or silence applies to email:** Under docs/PRINCIPLES.md, every alert or digest line is a shown fact and must link back to the city's official source document (or timestamped video/transcript for provisional vote alerts).

- **Accuracy drives retention:** Comparable civic alert tools lose reader trust fastest when AI summaries state unverified outcomes as fact (for example, reporting funding approvals that were refused or procedural).

- **Commercial path later:** Local government monitoring tools command strong B2B pricing for developers, contractors, and law firms, but require near-zero missed mentions. Proving matching precision and deliverability on a free V1 audience first protects credibility while keeping the schema ready for paid firm tiers in Phase 3.
