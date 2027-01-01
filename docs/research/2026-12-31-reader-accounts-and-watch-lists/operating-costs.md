**Target Repo Path:** docs/research/2026-12-31-reader-accounts-and-watch-lists/operating-costs.md

**Scope:** Net-new recurring product and infrastructure costs required to operate user accounts, watch-lists, email delivery, and address lookup. Excludes baseline web/worker hosting and existing AI ingest spend (~\$0.40/day steady, unaffected by subscriber growth because watch matching runs deterministically in PostgreSQL).

# 1. Monthly Service Breakdown

| Component | Target Choice / Options | Est. Monthly Cost | Notes |
|----|----|----|----|
| **Email delivery** | *Team to verify (leaning Resend Pro)*: Resend Pro (\$20/mo for 50K emails) vs. Postmark Basic (\$15/mo for 10K emails) | **\$15 to \$20 / mo** | Avoid free tiers with 100/day caps once weekly digests exceed ~100 readers. |
| **CAN-SPAM postal address** | **USPS PO Box (Size 1)** (approved) | **\$6 to \$15 / mo** | Annual/semi-annual fee varies by post office group; required in every email footer. |
| **Railway Postgres volume** | Expand volume from 1 GB to **5 GB** (approved) | **~\$0.60 / mo** | Covers reader tables, provisional tokens, watch rules, and delivery logs (~\$0.15/GB-mo). |
| **Rate limiting & queues** | Postgres-backed or small 128 MB Redis on Railway | **\$0 to \$1.50 / mo** | Required for flask-limiter and safe email dispatch retries. |
| **Bot protection & caching** | Cloudflare Free + Turnstile | **\$0 / mo** | Protects sign-up/magic-link forms from abuse; caches anonymous HTML while bypassing logged-in cookies. |
| **Address geocoding** | US Census Geocoder (free) or Mapbox (100K/mo free) + local GIS polygons | **\$0 / mo** | Geocode once on address save; perform point-in-polygon district matching locally. |
| **Reader authentication** | In-house Flask passwordless magic links | **\$0 / mo** | No per-user auth SaaS fees; no password hashes stored. |
| **Payments (Phase 3 only)** | Stripe Billing + Cards (3.6% + \$0.30) / ACH (1.5%) | **\$0 in V1** | Deferred until paid B2B firm tiers launch. |

# 2. Projected Monthly Run Rate

- **V1 Beta & Launch (up to 500 readers, ~3K to 4K emails/mo):** **\$22 to \$37 / mo**

- **Active Free Audience (3,000 to 5,000 readers, ~30K to 45K emails/mo):** **\$30 to \$42 / mo**

- **Phase 3 Paid Tier (5,000 free + 20 firms @ \$250/mo):** **\$130 to \$250 / mo** (primarily Stripe transaction fees, ~2.6% to 5.0% of gross revenue)
