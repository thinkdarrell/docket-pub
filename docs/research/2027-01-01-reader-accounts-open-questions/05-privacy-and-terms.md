# Open question 5: privacy and terms, the memo

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.
## Answer

The three drafts are beside this file. CAN-SPAM most likely does not reach a free alert with no advertising, and meeting its terms anyway is cheap; Gmail's and Yahoo's sender rules bind in practice; Alabama's breach-notice statute applies. Sixteen decisions for the owner, each with a default, are in section 4; five points are marked `[LAWYER]`. Not legal advice.



Written 2027-01-01. **Not legal advice.** Items marked **[LAWYER]** are the ones worth an hour of an Alabama lawyer's time before launch. Drafts are in `../drafts/privacy.md`, `../drafts/terms.md`, `../drafts/email-copy.md`.

Confidence labels: **checked** = read in a source this session (URL given); **memory** = general knowledge, not re-verified today.

## 0. What the repository says today (read 2027-01-01)

- No `/privacy` or `/terms` route or template exists. The only privacy text is a section of `src/docket/web/templates/about.html` ("How we measure traffic"), which says the site sets **no cookies**. Reader sign-in will set a session cookie, so that sentence becomes false the day accounts ship and must be changed in the same pull request.
- Analytics: self-hosted Umami at `stats.docket.pub`, cookieless, `data-do-not-track="true"`, `data-exclude-search="true"` (`base.html` lines 22–28). The dashboard is **public**. Query strings are dropped but **URL paths are recorded**. Two custom events exist: `outbound_source_click` and `search_submit` (`static/js/track.js`), the latter sending the search text when it is 40 characters or fewer. "1234 Maple St" is 13 characters, so the guardrail does not stop an address.
- `base.html` loads htmx from `unpkg.com`, a third party that sees each visitor's IP address.
- The `Dockerfile` start line passes no `--access-logfile`, so gunicorn writes no access log of its own. Railway and Cloudflare keep their own request logs.
- `docs/SECURITY_CHECKLIST.md` already says "no credentials or PII in log output" (unchecked). Contact address in the footer is `hello@docket.pub`.
- The spec's Milestone 0 gate 6 already requires approved Privacy and Terms pages and a USPS PO Box in every email footer; `operating-costs.md` has the PO Box approved.

## 1. Legal landscape

### CAN-SPAM (federal) — probably does not apply to the alerts; comply anyway
- The Act regulates "commercial" email: a message whose **primary purpose** is advertising or promoting a commercial product or service. The FTC's guide sorts content into commercial, transactional/relationship, and "other", and the primary purpose decides mixed messages (checked: https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business).
- A free alert that says "your street is on Tuesday's agenda" with a link to the city's PDF is "other" content. Sign-up confirmation and sign-in link emails are transactional. So in V1 the Act most likely does not reach these emails. **[LAWYER]** confirm.
- That changes the day an email promotes the paid firm tier (Phase 3), a donation ask, or a sponsor. One promotional line does not automatically flip the primary purpose, but it makes the question arguable, and the penalty is per email (up to $53,088 each on the FTC page as read today; the figure is inflation-adjusted yearly).
- Recommendation: **meet the requirements from day one** so nothing has to change later. They are cheap:
  1. Honest From, Reply-To and routing headers; subject lines that say what is inside.
  2. A valid physical postal address in every email. A PO Box registered with USPS qualifies (checked, same FTC page).
  3. A clear opt-out that works for at least 30 days after sending, honoured within 10 business days, with no fee, no sign-in, and no information demanded beyond the email address. The signed one-click link does this; it must not expire in under 30 days (recommend: never expires).
  4. No selling or passing on the address of someone who opted out.
- "Identify the message as an ad" applies only to commercial messages; the alerts need no such label.

### Gmail and Yahoo sender rules — these bind in practice, whatever CAN-SPAM says
- Gmail, all senders: SPF or DKIM, valid PTR, TLS, spam-complaint rate under 0.3%. Bulk senders (about 5,000+ a day to personal Gmail): SPF **and** DKIM **and** DMARC with alignment, and "marketing messages and subscribed messages must support one-click unsubscribe" plus a visible unsubscribe link in the body (checked: https://support.google.com/a/answer/81126). Google's FAQ says to honour unsubscribes within 48 hours and that transactional messages are excluded (checked: https://support.google.com/a/answer/14229414).
- Yahoo: the same header requirement (`List-Unsubscribe` with the RFC 8058 POST method) for marketing and subscribed mail, 0.3% spam ceiling; the "within 2 days" figure was found in third-party summaries (AWS, Resend), not on Yahoo's own page this session (https://senders.yahooinc.com/best-practices, https://senders.yahooinc.com/faqs).
- docket.pub will be far below 5,000 a day, but daily alerts and the weekly digest are "subscribed messages", and the providers' filters reward the same behaviour at any volume. Treat the bulk rules as the standard: both headers (`List-Unsubscribe: <https://...>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`), a body link, effect **immediate** (which beats both 48 hours and 10 business days), DMARC aligned.
- The sign-in and confirmation emails are transactional: no unsubscribe header needed, and adding one to a sign-in email only confuses.

### Alabama — two statutes matter
**(a) Alabama Personal Data Protection Act (APDPA) — enacted, not yet in force, and it will not cover docket.pub.**
- The bill named in the task, HB 283, is the 2025 bill and it died in the Senate (LegiScan: https://legiscan.com/AL/drafts/HB283/2025). The law is **HB 351 of 2026**, signed by Governor Ivey on 16 April 2026 (one firm says 17 April), **effective 1 May 2027** (checked: https://www.wilmerhale.com/en/insights/blogs/wilmerhale-privacy-and-cybersecurity-law/20260422-alabama-enacts-nations-twenty-first-state-comprehensive-privacy-law and https://www.dwt.com/blogs/privacy--security-law-blog/2026/05/alabama-personal-data-protection-act-key-takeaways). So: as of 2027-01-01 Alabama has no comprehensive privacy act **in force**; it will have one four months from now.
- It applies to those who do business in Alabama or target Alabama residents and either control or process the personal data of more than 25,000 consumers (payment-only data excluded) or take more than 25% of gross revenue from selling personal data. Businesses with fewer than 500 employees and nonprofits with fewer than 100 are exempt unless they sell personal data. Attorney General enforcement only, 45-day cure period, up to $15,000 per violation, no private right of action (same two sources).
- docket.pub: one operator, no sale of data, far under 25,000 readers. Exempt on two independent grounds. The one way to lose the exemption is to **sell personal data**, so the policy's "we do not sell or rent reader data" is also the thing that keeps the law away. **[LAWYER]** confirm against the enrolled text, since I read law-firm summaries and not the act itself.
- The drafts nonetheless follow the Act's notice shape (what is collected and why, who receives it by category, a contact, how to use your rights) because it costs nothing and is what a careful reader expects.

**(b) Alabama Data Breach Notification Act of 2018 (Ala. Code § 8-38-1 et seq.) — in force; the passwordless design keeps reader data outside its definition.**
- "Sensitive personally identifying information" is an Alabama resident's first name or initial and last name **combined with** an identifier such as a Social Security number, driver's licence number, financial account number with access code, or health data; **or** a user name or email address combined with a password or security question and answer that would permit access to an online account affiliated with the covered entity (search-confirmed from the code text and firm charts: https://law.justia.com/codes/alabama/title-8/chapter-38/section-8-38-2/, https://perkinscoie.com/insights/publication/security-breach-notification-chart-alabama; Justia refused a direct fetch, so the wording is from search extracts).
- An **email address plus a watch list is not on that list**. With magic links there is no password or security question to steal. So a leak of the reader table most likely triggers no statutory notice. **[LAWYER]** confirm, and confirm whether a stolen unexpired sign-in token could be argued to be the equivalent of a password. Storing only a hash of each token closes the argument.
- If it did apply: notice to affected people within 45 days of deciding a breach is reasonably likely to cause substantial harm; written notice to the Attorney General when more than 1,000 people must be notified (§ 8-38-6); consumer reporting agencies past the same number; a duty of reasonable security and of disposal for covered data; Attorney General enforcement, no private right of action.
- Phase 3 does not change this if Stripe Checkout holds the card and bank data and the site stores only Stripe's customer id.
- Recommendation: promise **voluntary** notice in the policy (draft says so), because the harm of a leaked "this email watches this street" is real even though the statute is silent.

**Also Alabama:** a privacy policy is a public promise. Breaking it is the classic "deceptive practice" under the FTC Act § 5 and the Alabama Deceptive Trade Practices Act (memory; both are aimed at trade or commerce, so their reach over a free site is arguable, and is clear once there is a paid tier). This is why section 2 ties every sentence to a test.

### Other states — thresholds keep them away, with one cheap exception
- Comprehensive acts elsewhere have floors a tiny free site cannot reach: typically 100,000 residents of that state, or 25,000–35,000 in the smaller states (Montana, Delaware, New Hampshire, Maryland, Rhode Island); Texas, Nebraska and Minnesota instead exempt small businesses as the SBA defines them (memory; not re-verified). A site about Alabama city councils will have a handful of readers in any other state.
- **CCPA/CPRA (California):** for-profit businesses only, and only above about $26.6 million revenue, or 100,000 California consumers or households, or half of revenue from selling or sharing data (memory). Not applicable.
- **The exception — CalOPPA (California) and its Delaware and Nevada cousins** (memory): they have **no size threshold** and require a posted privacy policy from the operator of a "commercial" website that collects personal information from that state's residents, including an effective date, how changes are announced, and how the site responds to Do Not Track signals. A free civic site is arguably not commercial; the paid tier makes it so. The draft already carries an effective date, a change process and a Do Not Track sentence, so it complies either way.

### COPPA
- Applies to commercial sites directed to children under 13 or with actual knowledge of collecting from them (memory). docket.pub is neither. The draft says accounts are for people 13 and over and that an account found to belong to a younger child is deleted. Do **not** add an age field to the form: asking creates knowledge and stores more data. **[OWNER]** may prefer 18+, which is also cleaner for the Terms as a contract; see section 4.

### GDPR and UK GDPR
- They reach a non-EU site only if it offers goods or services to people in the EU/UK or monitors their behaviour there (Art. 3(2)). Mere reachability is not targeting (memory). Alabama council records in English with no EU offer is not targeting. **[LAWYER]** only if the owner ever courts overseas readers.
- Practical stance, reflected in the draft: give everyone, wherever they live, the same rights (see, correct, delete), and say data is kept in the United States. Do not write "GDPR compliant".

### Stripe (Phase 3)
- Use Stripe Checkout and the customer portal so card and bank numbers never touch the server; store Stripe's customer and subscription ids and the plan only. Add a short "Paying customers" section to the policy then, not now: a policy that describes data not yet collected is also untrue.
- A paid tier makes the site plainly commercial: CAN-SPAM then clearly covers any email that promotes the tier, CalOPPA clearly applies, and Terms need refund, renewal and cancellation terms and Alabama sales-tax treatment. **[LAWYER]** at Phase 3. The 25,000-consumer count in the APDPA excludes data processed solely for payment.

### What a watch list reveals, and what follows
| Watch | What it can reveal | Design consequence |
|---|---|---|
| Street or address | Very likely where the reader lives | Never store house number or coordinates; street name and district number only |
| District from address | Home district | Geocode once server-side, keep the district number, discard the rest |
| Company / payee | A business, legal, lobbying or competitive interest | Never show who watches what; no follower counts; no admin export |
| Council member, topic | Political interest; for a reporter, what they are working on | Same; treat the whole list as confidential |
| Neighborhood | Roughly where the reader lives | Same |

What follows for design: (1) email + watch list is the sensitive record, so minimise it and be able to delete it completely; (2) no public or per-target follower counts (a count of 1 on a short street names a household); (3) the link in a forwarded email must not open the watch list — the unsubscribe token only unsubscribes, and "manage" requires a fresh sign-in; (4) the operator is the only person who can read the table; no bulk export route; (5) a subpoena or court order is the realistic outside demand, and the less is held the less can be produced — the draft says readers are told unless the law forbids it **[LAWYER]** wording; (6) nothing about readers goes to the Anthropic API.

## 2. Data-minimising design: each promise and the test that proves it

| # | Promise in the policy | Recommended behaviour | Testable as |
|---|---|---|---|
| 1 | "We keep your email address and your watches" | `readers`: id, `email` (trimmed, lowercased, unique), `verified_at`, `created_at`, tier, delivery settings. No name, no phone, no password. | Schema test: the column list of reader tables equals an allow-list; a new column fails until the policy's owner file is updated |
| 2 | "We do not keep your house number or a map point" | Address lookup is a **POST**. Server calls the Census geocoder, computes the district, stores `district` and normalised `street_name` only. If matching on a long street needs position, store the **hundred-block** ("1200 block"), never the number. The raw address and coordinates are never written to a table or a log line. | Service test: after saving an address watch for "1234 Maple St", no column of any reader table contains "1234" and no numeric lat/lon columns exist; log-capture test asserts the address is absent from log output |
| 3 | "We do not track opens or clicks" | Provider open and click tracking **off** at account and message level; links in emails are the real docket.pub and city URLs, not redirects; no remote images needed to read the email. | Unit test on the rendered email: no `<img>` with a tracking host, every `href` host is docket.pub or an allow-listed source host; send call passes tracking-off flags. Stage 3 live check inspects a received message |
| 4 | "IP addresses are used to limit abuse and are not stored by us" | flask-limiter with **in-memory** storage (one gunicorn worker, so memory is sufficient); counters expire with their window, longest window 24 h; no IP column anywhere; app log lines do not include the IP. Railway and Cloudflare keep their own request logs — name that. | Schema test: no column named like `ip`; log-capture test on a rate-limited request |
| 5 | "An unconfirmed sign-up is deleted after 24 hours" | Provisional row (email, draft watches, token **hash**, `expires_at`). **N = 24 h** — long enough for "I'll confirm tomorrow morning", short enough to say in one breath. A worker sweep deletes expired rows daily, and reads ignore expired rows, so worst-case life on disk is under 48 h; the policy says "within two days" to stay true. At most one confirmation email per address per 24 h, and never a reminder. | Service test with a frozen clock: row unreadable at 24 h + 1 s; sweep deletes it; second sign-up inside the window sends no second email |
| 6 | "Unsubscribe stops all email at once" | GET shows a page with one button (mail scanners follow GET links); POST, and the RFC 8058 one-click POST, set `unsubscribed_at` in the same transaction. Dispatch checks the flag at send time, not only at match time. Token is signed, scoped to unsubscribe only, does not expire. The page shows no watch list and masks the address. | Web test: POST with a valid token and no session → flag set; dispatch test: a queued alert for that reader is not sent; token for reader A cannot act on reader B |
| 7 | "Delete my account removes your email and watches" | Hard `DELETE` of the reader row; watches, sessions, tokens and send-log rows go by `ON DELETE CASCADE`. No soft-delete flag. Database backups roll off on their own schedule — say so. Also ask the email provider's API to delete the contact where it has one. | Service test: after delete, a search of every reader-linked table for the id and the address returns nothing |
| 8 | "We keep a scrambled record only if mail bounced or was reported as spam" | Suppression table: `HMAC-SHA256(server key, lowercased email)`, reason, date. No plain address. It survives account deletion **on purpose**: if the address is typed in again (by anyone), the site must not mail a dead mailbox or a person who said "this is spam" — repeat bounces and complaints are what get a small sender blocked, and the second case is also what the complainant wants. Use a keyed hash, not a per-row salt: a per-row salt cannot be looked up. Be honest that a keyed hash is pseudonymous, not anonymous, and that the email provider keeps its own suppression list in clear. A plain unsubscribe is **not** a suppression: the row simply carries the flag, or is deleted. | Service test: webhook bounce → hash row; delete account → reader row gone, hash row present; new sign-up with that address sends nothing and shows the same neutral page |
| 9 | "We keep a record of what we sent you for 90 days" | Send log (reader id, match key, kind, sent-at, provider message id; no body). Needed to stop duplicate sends on worker retries and to decide whether a later minutes-based correction is owed. **90 days** default; a daily bounded `DELETE ... WHERE sent_at < now() - interval` keeps it true. If minutes routinely arrive later than 90 days after the vote, raise to 180 and change the one number in the policy (owner decision 6). | Service test with frozen clock; the sweep is one statement with a WHERE and a LIMIT (PRINCIPLES: production is not a sandbox) |
| 10 | "Sign-in links work once and expire" | Confirmation link 24 h; sign-in link **15 minutes**; both single use; only the hash stored. | Service test |
| 11 | "Analytics count pages, not people, and never see your account pages" | Do **not** load the Umami script or `track.js` on sign-up, confirm, sign-in, unsubscribe or manage pages. Umami records URL paths and the dashboard is public, so a token in a path would be published. Keep tokens out of paths anyway, and send `Referrer-Policy: no-referrer` on those pages. The address-lookup form must not fire `search_submit`. | Web test: those routes' HTML contains neither script tag |
| 12 | "One cookie, only when you sign in" | Session cookie: `Secure`, `HttpOnly`, `SameSite=Lax`, holds a random id only; set on sign-in, not on anonymous browsing (this also keeps the Cloudflare cache rule simple). Update `about.html` in the same change. | Web test: anonymous GET sets no cookie |
| 13 | "Nothing about you goes to the AI provider" | Summaries are written per item before matching; no reader id, email or watch term is in any prompt. | Unit test: the dispatch path imports no `docket.ai` client |
| 14 | "No one can see who watches what" | No public or per-target follower counts in V1 or V2; no admin CSV export of readers; admin reader view shows counts by default. | Web test: target pages render no follower number |

Two things the copy deliberately does not promise: that an alert will always be sent (Terms say the opposite), and a number of days for provider and host logs that the owner has not confirmed (left as `[OWNER: ...]`).

One owner per fact: the retention numbers (24 h, 15 min, 90 days) should live in one config module that both the sweeps and the privacy page template read, so the page cannot drift from the behaviour.

## 3. Drafts
See `../drafts/privacy.md`, `../drafts/terms.md`, `../drafts/email-copy.md`. Every `[OWNER: ...]` is a blank to fill or a choice to make.

## 4. Decisions for the owner, with a recommended default

1. **Who is "we"?** A named individual or an LLC. Default: form or use an LLC before Phase 3; for V1 name the operator truthfully as is. **[LAWYER]** — this decides who is liable under the Terms.
2. **Postal address.** Default: the approved USPS PO Box, rented before the first outside email; never a home address.
3. **Minimum age.** Default: 13+ (matches COPPA, admits high-school civics students). Alternative 18+ if the lawyer prefers a clean contract.
4. **Provisional sign-up life (N).** Default: 24 hours, stated publicly as "within two days" to cover the sweep.
5. **What unsubscribe does to the account.** Default: stops all mail immediately and keeps the account so watches are not lost; the confirmation page offers "Delete my account too"; an account with all mail off for 12 months is deleted automatically. (The spec's phrase "unsubscribe deletion" fits this without making every unsubscribe destructive.)
6. **Send-log retention.** Default: 90 days; 180 if minutes lag beyond 90.
7. **Suppression list.** Default: keyed hash kept until the reader asks for removal by email; bounce entries can be cleared on request, complaint entries only by the address owner writing in.
8. **Email provider settings.** Default: open and click tracking off; shortest message-content retention the plan allows; record the provider's actual retention in the policy blank.
9. **Geocoder.** Default: US Census only. Mapbox would add a commercial company that receives addresses and a line in the policy.
10. **Street watches.** Default: street name only; hundred-block only if the replay evaluation shows street name alone gives too many false alarms.
11. **Breach notice promise.** Default: "by email without undue delay, and within 7 days of confirming it", which is stricter than the statute's 45 days and realistic for one operator.
12. **Legal demands.** Default: comply only with valid legal process, tell the reader first unless forbidden, and publish nothing more. **[LAWYER]** wording.
13. **Governing law and courts.** Default: Alabama law; state and federal courts for the operator's home county `[OWNER: county]`. No arbitration clause for a free service.
14. **Changes to the policy.** Default: email account holders at least 14 days before any change that collects more or shares more; keep prior versions in git and link the history.
15. **Self-host htmx.** Default: yes, serve it from `static/` so `unpkg.com` drops out of the "who else touches it" list.
16. **Lawyer review.** Default: one fixed-fee review of the three drafts plus the five [LAWYER] points before Milestone 0 gate 6 closes.

