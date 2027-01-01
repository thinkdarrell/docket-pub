# (number assigned when a plan graduates this) — Reader email is sent through Resend from two subdomains, behind one provider-neutral function, and Postmark is the fallback for sign-in mail

## Decision

Reader email goes out through Resend (Pro plan), sign-in mail from one subdomain and alerts and digests from another, and every send passes through one function in `src/docket/services/` that takes the message and an idempotency key and knows nothing of the provider. Postmark is the named fallback for sign-in mail only. Open and click tracking stay off.

## Rationale

The alternative was Postmark Basic, which the draft spec weighed against Resend. Three things read on the providers' own pages on 2027-01-01 decide it (`docs/research/2027-01-01-reader-accounts-open-questions/01-email-provider.md`). Resend passes our own `List-Unsubscribe` and `List-Unsubscribe-Post` headers with no approval; Postmark sends alerts and digests through a broadcast stream that injects its own unsubscribe link and headers unless its support approves self-managed unsubscribes, so the spec's signed per-reader link would wait on a support ticket. Resend accepts an `Idempotency-Key` (24 hours) and signs its webhooks; Postmark documents neither. Resend Pro is $20 flat to 50,000 emails a month; Postmark is $15 at 10,000 and $55 at 50,000.

Two subdomains, because a complaint about a digest then cannot lower the standing of the domain that carries sign-in links. One function, because the provider is the part most likely to change, and the send log, not the provider's key, is what makes a retry unable to send twice.

Not verified when this was written: Resend's bounce payload fields, its webhook time-out, and whether its DKIM signature covers the unsubscribe headers. The plan that builds the sender reads them.

## Date

2027-01-01, proposed by the research session (Claude); not yet ruled on by the operator.

## Status

draft
