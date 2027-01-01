# Open question 1: the email provider

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.


Researched 2027-01-01. Every fact marked **[read]** was read on the provider's own page today (URL given).
Facts marked **[unverified]** come from memory or a third party and were not confirmed today.

## Recommendation

**Use Resend Pro ($20/month), sending from two subdomains, behind a one-function provider-neutral interface.**
Keep Postmark as the named fallback for sign-in mail only.

Three facts drive it:

1. **Unsubscribe control.** Resend passes custom `List-Unsubscribe` and `List-Unsubscribe-Post` headers on any message with no approval.
   Postmark requires alerts and digests to go through a broadcast stream, where it injects its own unsubscribe link and headers and "there is not a way to edit" them, unless Postmark Support approves self-managed unsubscribes.
   The spec's signed, per-reader unsubscribe link needs our own endpoint, so on Postmark the launch waits on a support ticket.
2. **Retry safety.** Resend accepts an `Idempotency-Key` header (24 hours, up to 256 characters) on single and batch sends, signs webhooks (Svix HMAC), and retries them for about 27 hours.
   Postmark documents no idempotency key, has no webhook signature, and stops retrying after about 51 minutes.
3. **Cost across the whole growth range.** Resend Pro is $20 flat up to 50,000 emails/month.
   Postmark Basic is $15 at 10,000 and $55 at 50,000.

What Resend is worse at, and how the plan covers it:

- **No infrastructure separation.** Postmark sends transactional and broadcast mail from separate IP ranges. Resend separates reputation only by sending domain, on shared IPs. Cover: two subdomains, and the interface below lets sign-in mail move to Postmark without touching alert code.
- **Team-wide suppression.** A reader who marks a digest as spam is suppressed for sign-in mail too. Postmark suppresses per stream. Cover: the sign-in page says so when the address is suppressed (see Suppression below).
- **Microsoft delivery incidents in 2026** (third-party mirror of Resend's status page, not read on Resend's own site): about 23 hours in March and 26 hours in July of delayed or degraded delivery to Outlook.com and Hotmail. Resend's own post confirms a 15 February 2026 outage of 3 h 31 min with sends delayed about 2 hours and none lost.

## Comparison

| | Resend Pro | Postmark Basic | Amazon SES (best third option) |
|---|---|---|---|
| Price at launch (3–4K/month) | $20 (50K included) | $15 (10K included) | about $0.40 |
| Price at 30–45K/month | $20 | $55 (50K tier) | $3 to $4.50 |
| Overage per 1,000 | $0.90 | $1.80 | $0.10 |
| Free tier | 3,000/month, **100/day cap** | 100/month | credits for new accounts only |
| Dedicated IP | not offered on Pro; not needed | $50/month, 300K+/month only; not needed | $24.95/month; not needed |
| Sending domains | 10 | 5 | unlimited |
| Hard bounce and complaint auto-suppression | Yes, one list for the whole team, all domains | Yes, per message stream; complaint suppressions cannot be deleted | Account-level list, must be switched on [unverified] |
| Webhook events | `email.sent`, `delivered`, `delivery_delayed`, `bounced`, `complained`, `failed`, `suppressed`, `opened`, `clicked` | Delivery, Bounce, SpamComplaint, Open, Click, SubscriptionChange | via SNS topics [unverified] |
| Webhook authenticity | HMAC-SHA256 signature (`svix-id`, `svix-timestamp`, `svix-signature`) | None. Basic auth in the URL, plus IP allowlist | SNS certificate signature [unverified] |
| Webhook retries | immediately, 5 s, 5 min, 30 min, 2 h, 5 h, 10 h, 10 h | 1, 5, 10, 10, 10, 15 min; only on 5xx, 408, 429 | SNS policy [unverified] |
| Stream separation | By sending subdomain only | Transactional and broadcast streams on separate IP ranges | Configuration sets [unverified] |
| Custom `List-Unsubscribe` headers | Yes, any message | Transactional stream: yes. Broadcast stream: only after Support approval | Yes [unverified] |
| Idempotency key | Yes, `Idempotency-Key` header | Not documented | No [unverified] |
| Batch send | 100 per call, no attachments | 500 per call, 50 MB | 50 destinations [unverified] |
| Rate limit | 10 requests/second per team | Unpublished; 429 on excess | Per-account sending rate [unverified] |
| Plain `requests` POST | Yes, bearer token; **`User-Agent` header required** or 403 | Yes, `X-Postmark-Server-Token` | No: needs SigV4 signing (boto3) or SMTP |
| Account approval | None documented | Manual approval; must state what you send | Sandbox exit request [unverified] |
| DNS records per sending domain | 3 (MX, SPF TXT, DKIM TXT) | 2 (DKIM TXT, Return-Path CNAME) | 3 DKIM CNAMEs plus MAIL FROM [unverified] |

Sources read today:
https://resend.com/pricing ·
https://postmarkapp.com/pricing ·
https://postmarkapp.com/pricing.txt ·
https://aws.amazon.com/ses/pricing/ ·
https://resend.com/docs/webhooks/event-types.md ·
https://resend.com/docs/webhooks/verify-webhooks-requests.md ·
https://resend.com/docs/webhooks/retries-and-replays.md ·
https://docs.svix.com/receiving/verifying-payloads/how-manual ·
https://postmarkapp.com/developer/webhooks/webhooks-overview ·
https://postmarkapp.com/developer/webhooks/bounce-webhook ·
https://postmarkapp.com/developer/api/suppressions-api ·
https://resend.com/docs/dashboard/emails/email-suppressions.md ·
https://resend.com/docs/api-reference/emails/send-email.md ·
https://resend.com/docs/api-reference/emails/send-batch-emails.md ·
https://resend.com/docs/api-reference/introduction.md ·
https://postmarkapp.com/developer/api/email-api ·
https://postmarkapp.com/message-streams ·
https://postmarkapp.com/support/article/1299-how-to-include-a-list-unsubscribe-header ·
https://postmarkapp.com/support/article/managing-your-own-unsubscribe-process

## Other third options

None beats Resend for this use.

- **Amazon SES.** Saves at most $17/month. Costs a sandbox-exit request, SNS plumbing for bounces, and either boto3 or SMTP in place of one `requests` call. Resend's own sending records point at `amazonses.com`, so the underlying network is the same. Revisit above about 100K emails/month.
- **Cloudflare Email Service.** It now sends: REST API, SMTP, and Workers binding. Workers Paid includes 3,000 emails/month, then $0.35 per 1,000 (https://developers.cloudflare.com/email-service/platform/pricing/). About $20/month at 45K including the $5 Workers plan, so no saving. Cloudflare's docs still call sending a beta, and I found no general-availability notice. Not verified: whether it permits digests, and whether it has bounce and complaint webhooks. Do not launch on it.
- **Mailgun, Brevo, MailerSend, Buttondown, Loops, Plunk.** Pricing pages **not checked today**. From memory: Mailgun and MailerSend cost more than Resend at 50K; Brevo's free tier has a daily cap and adds branding; Buttondown and Loops charge by subscriber and are newsletter tools, a poor fit for magic links; Plunk is a thin layer over SES at about $1 per 1,000.

## Two sending subdomains: yes

Resend's docs recommend subdomains to isolate reputation, and each is added separately (https://resend.com/docs/dashboard/domains/introduction.md).

- `account.docket.pub`: sign-in links and sign-up confirmations.
- `alerts.docket.pub`: morning-after alerts and the weekly digest.

Limits of the separation:

- Gmail counts the 5,000/day bulk threshold by primary domain, so both subdomains add up, and bulk status never expires once assigned (https://support.google.com/a/answer/14229414).
- Both subdomains share Resend's IP pool.
- Resend's suppression list spans both.

A weekly digest to 3,000 to 5,000 readers can reach the 5,000/day threshold on digest day. Build as a bulk sender from the first email.

## Bulk-sender rules as they stand

| Rule | Gmail | Yahoo | Microsoft (Outlook.com, Hotmail, Live) |
|---|---|---|---|
| Threshold | 5,000/day to personal Gmail | "Bulk senders", no number given | 5,000/day |
| Authentication | SPF and DKIM and DMARC (p=none accepted); From aligned with SPF or DKIM | Same | Same, enforced since 5 May 2025 |
| One-click unsubscribe | Required on marketing and subscribed mail: both headers, one HTTPS URL, plus a visible body link. `mailto:` alone does not count. Transactional mail exempt | Required on marketing and subscribed mail; RFC 8058 POST "highly recommended" | Recommended, not confirmed as required [unverified against Microsoft's page] |
| Honor unsubscribe | Within 48 hours | Within 2 days | not stated |
| Complaint rate | Under 0.1%; never reach 0.3%. Above 0.3% no mitigation until 7 clean days | Under 0.3% | not stated |
| Enforcement | "Starting November 2025, Gmail is ramping up its enforcement on non-compliant traffic" | in force | junk folder, then rejection |

Sources: https://support.google.com/a/answer/81126 · https://support.google.com/a/answer/14229414 · https://senders.yahooinc.com/best-practices/ · Microsoft's rules via search summaries of https://techcommunity.microsoft.com/blog/microsoftdefenderforoffice365blog/strengthening-email-ecosystem/4399730 (page not fetched).

Gmail and Google Workspace may not report complaints to Resend at all (Resend's suppression page says so). Watch Gmail complaint rate in Google Postmaster Tools.

### What the one-click endpoint must do

Headers on every alert and digest:

```
List-Unsubscribe: <https://docket.pub/unsubscribe/<signed-token>>
List-Unsubscribe-Post: List-Unsubscribe=One-Click
```

The endpoint:

- Accepts `POST` at exactly that URL with body `List-Unsubscribe=One-Click` (form-encoded or multipart).
- Needs no cookie, no login, no CSRF token. The signed token in the URL is the only credential. It must be exempt from `src/docket/web/csrf.py`.
- Returns 200 or 202 with an empty body. No redirect.
- Is idempotent: a second POST also returns 200.
- On `GET`, shows a page with a button that POSTs. A GET never unsubscribes, because mail scanners fetch links.
- Takes effect immediately, well inside the 48-hour limit.

Not verified: that Resend's DKIM signature covers both headers, which RFC 8058 requires. Check the `h=` list in the raw headers of the first test email.

Sign-in and confirmation emails are transactional and exempt from the header rule. Give them a visible footer link and skip the headers.

## Magic-link pitfalls

- **Scanners consume single-use tokens.** Microsoft Safe Links, Proofpoint, and Mimecast fetch links before the reader does. Pattern: `GET /signin/<token>` renders a page with a "Sign in" button and changes nothing; the button `POST`s; only the POST consumes the token and issues the session. Use the same pattern for sign-up confirmation.
- **Token life:** 15 to 20 minutes, single use on POST, stored hashed.
- **Click and open tracking off.** Tracking rewrites the link through the provider's domain, which breaks trust and adds a redirect. On Resend it is a per-domain option; the default is not stated in the docs, so confirm both toggles are off on both subdomains.
- Set `Referrer-Policy: no-referrer` on the confirm page.
- Resend delayed sends by about 2 hours on 15 February 2026. The sign-in page needs a "send another link" control.

## Suppression

Resend suppresses an address team-wide after a hard bounce or a complaint, and later sends to it show as `suppressed`.

- On `email.bounced` and `email.complained` webhooks, mark the reader's address undeliverable locally and stop queuing mail to it.
- When a suppressed reader asks for a sign-in link, the page says mail to that address is blocked and how to reach the operator. Removing a suppression is one API call or one dashboard click.

## Postal address (CAN-SPAM)

Not legal advice.

- CAN-SPAM's address and opt-out rules apply to messages whose primary purpose is commercial: promoting a commercial product or service. The FTC guide lists a third category, "other content", and does not apply those rules to it (https://www.ftc.gov/business-guidance/resources/can-spam-act-compliance-guide-business).
- A free alert about a city council agenda, with no advertising, is "other content". The postal address is **not legally required** for it today.
- It becomes required the day an email promotes something commercial: a paid tier, a sponsor, possibly a donation appeal.
- A USPS-registered PO box is a valid address under the FTC guide.
- Neither provider was found to require a postal address in API-sent mail. Postmark requires an unsubscribe link on broadcast streams.

Consequence for the plan: the PO box the spec already approved can stay as cheap insurance, but it does not have to block launch. That is an owner decision.

## Setup: what the operator does by hand

1. Create a Resend account and subscribe to Pro. The free tier's 100/day cap breaks at the first digest over 100 readers.
2. Add domains `account.docket.pub` and `alerts.docket.pub` in Resend (region `us-east-1`).
3. Add DNS in Cloudflare, either with Resend's "Sign in to Cloudflare" button or by hand. Per subdomain, all **DNS only**, values copied from Resend's Records tab:

   | Type | Name | Value |
   |---|---|---|
   | MX | `send.account` | `feedback-smtp.us-east-1.amazonses.com`, priority 10 |
   | TXT | `send.account` | `v=spf1 include:amazonses.com ~all` |
   | TXT | `resend._domainkey.account` | the DKIM key Resend shows |

   Repeat with `alerts`. Verification usually completes within 15 minutes; allow up to 72 hours (https://resend.com/docs/add-a-domain.md, https://resend.com/docs/knowledge-base/cloudflare.md).
4. Add one DMARC record: TXT `_dmarc` = `v=DMARC1; p=none; rua=mailto:<reports address>`. Move to `p=quarantine` after two to four weeks of clean reports. Check first that the root domain's existing mail, if any, passes.
5. Confirm open and click tracking are off on both domains.
6. Create one API key with sending access only. Set it on Railway for `docket-web` and `worker`.
7. Create one webhook pointing at `https://docket.pub/webhooks/email/resend`, subscribed to `email.bounced`, `email.complained`, `email.delivery_delayed`, `email.failed`, `email.suppressed`. Copy its signing secret (`whsec_...`) to Railway.
8. Register `docket.pub` in Google Postmaster Tools.
9. Send one test of each email type to Gmail, Yahoo, and Outlook.com addresses. Check SPF, DKIM, and DMARC pass, and that the unsubscribe button appears.

## What code does

- Builds each message (plain text and HTML) and calls `send()`.
- Writes a send-log row before sending, keyed by a deterministic idempotency key, and passes the same key to Resend.
- Verifies and applies webhooks.
- Serves the unsubscribe endpoint and the sign-in confirm page.

## Env vars

| Name | Purpose |
|---|---|
| `EMAIL_PROVIDER` | `resend`, or `console` for development and tests (prints, sends nothing) |
| `RESEND_API_KEY` | sending key |
| `RESEND_WEBHOOK_SECRET` | `whsec_...` signing secret |
| `EMAIL_FROM_ACCOUNT` | e.g. `docket.pub <signin@account.docket.pub>` |
| `EMAIL_FROM_ALERTS` | e.g. `docket.pub <alerts@alerts.docket.pub>` |
| `EMAIL_REPLY_TO` | a monitored inbox |
| `EMAIL_POSTAL_ADDRESS` | footer address; empty means no address line |

The unsubscribe token can be signed with the existing `SECRET_KEY` via `itsdangerous`, which ships with Flask.

## Provider-neutral interface

`requests` is already in `requirements.txt`. No SDK and no `svix` package are needed.

```python
# src/docket/services/email_delivery.py  (sketch)
from dataclasses import dataclass, field

@dataclass(frozen=True)
class Message:
    kind: str                 # "signin" | "confirm" | "alert" | "digest"
    to: str
    subject: str
    text: str
    html: str
    idempotency_key: str      # e.g. "alert:<reader_id>:<meeting_id>:<date>", 256 chars max
    unsubscribe_url: str | None = None   # set for alert and digest
    tags: dict[str, str] = field(default_factory=dict)

class PermanentSendError(Exception): ...   # 4xx other than 429: do not retry
class TransientSendError(Exception): ...   # 429, 5xx, network: retry next tick

def send(message: Message) -> str:
    """Send one message. Return the provider's message id. Raise on failure."""
```

Resend implementation, in outline:

```python
def _send_resend(m: Message) -> str:
    headers = {}
    if m.unsubscribe_url:
        headers["List-Unsubscribe"] = f"<{m.unsubscribe_url}>"
        headers["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    r = requests.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Idempotency-Key": m.idempotency_key,
            "User-Agent": "docket-pub/1.0",      # required; missing gives 403
        },
        json={
            "from": FROM_BY_KIND[m.kind], "to": [m.to], "reply_to": EMAIL_REPLY_TO,
            "subject": m.subject, "text": m.text, "html": m.html, "headers": headers,
            "tags": [{"name": k, "value": v} for k, v in m.tags.items()],
        },
        timeout=10,
    )
    if r.status_code == 429 or r.status_code >= 500:
        raise TransientSendError(r.text)
    if r.status_code >= 400:
        raise PermanentSendError(r.text)
    return r.json()["id"]
```

Webhook verification with the standard library:

```python
def verify_resend_webhook(raw_body: bytes, headers, secret: str, tolerance_s: int = 300) -> None:
    msg_id, ts, sigs = headers["svix-id"], headers["svix-timestamp"], headers["svix-signature"]
    if abs(time.time() - int(ts)) > tolerance_s:
        raise ValueError("stale")
    key = base64.b64decode(secret.removeprefix("whsec_"))
    expected = base64.b64encode(
        hmac.new(key, f"{msg_id}.{ts}.".encode() + raw_body, hashlib.sha256).digest()).decode()
    if not any(hmac.compare_digest(expected, s.split(",", 1)[1]) for s in sigs.split() if "," in s):
        raise ValueError("bad signature")
```

Use `request.get_data()` for the raw body; re-serialized JSON fails verification. Store `svix-id` to drop replays. The webhook route is also exempt from CSRF.

Notes for the plan:

- Send one email per API call. At 10 requests/second, 5,000 digests take under 10 minutes and each gets its own idempotency key and send-log row. Batch is not needed.
- Idempotency keys expire after 24 hours, so the local send log remains the long-term guard.
- Tag values may contain only ASCII letters, digits, underscores, and dashes.

## Not verified today

- Resend's `email.bounced` payload fields (bounce subtype), webhook success criteria and timeout, and webhook source IPs.
- That Resend's DKIM signature covers the `List-Unsubscribe` headers.
- Resend's default for open and click tracking.
- Postmark's exact DKIM selector name and its stated verification time (a search summary said TXT at a `._domainkey` host, Return-Path CNAME `pm-bounces` to `pm.mtasv.net`, up to 48 hours).
- Microsoft's unsubscribe wording, read only through search summaries.
- The 2026 Resend Microsoft incidents, read through a third-party status mirror.
- Pricing for Mailgun, Brevo, MailerSend, Buttondown, Loops, and Plunk.
- SES details beyond price.
- Cloudflare Email Service's general-availability status, content policy, and bounce events.

