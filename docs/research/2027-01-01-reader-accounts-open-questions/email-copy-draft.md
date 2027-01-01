# Email and sign-up copy — DRAFT for owner review

Draft of 2027-01-01. Not legal advice. Every `[OWNER: ...]` is a blank to fill or a choice to make. `{braces}` are template variables. Numbers (24 hours, 15 minutes) are the recommended defaults from `../notes/q5-legal.md`; the copy must follow the build.

Three kinds of email, and they are not treated alike:

| Kind | Examples | Unsubscribe link and headers | Postal address |
|---|---|---|---|
| Subscribed | daily alert, weekly digest, correction alert | Required: body link plus `List-Unsubscribe` and `List-Unsubscribe-Post` headers | Yes |
| Transactional | confirm your sign-up, sign-in link | None. There is nothing to unsubscribe from, and a link here confuses | Yes (harmless, and keeps one footer rule) |
| Service notice | policy change, breach notice, service ending | None; sent to every account holder | Yes |

---

## (c) Footer block — every alert, digest and correction

Plain-text version (the HTML version carries the same words and the same links, no images):

```
--
You got this because {email} watches {watch_summary} on docket.pub.
Every line above links to the city's own document. That document is the official record.

Change what you watch:  {manage_url}
Stop all email from docket.pub (one click, no sign-in):  {unsubscribe_url}

docket.pub · [OWNER: operator legal name] · [OWNER: PO Box number, city, AL ZIP]
Privacy: https://docket.pub/privacy/
```

Rules behind the block:

- `{watch_summary}` names the watch that matched, for example `Maple Street and 2 other watches`. Never a house number (none is stored).
- `{manage_url}` goes to the sign-in page. It carries no token. A forwarded email must not open someone's watch list.
- `{unsubscribe_url}` carries a signed token that can only unsubscribe. It does not expire. Opening it shows a page with one button; pressing it stops all mail. Mail programs that support one-click use the header instead.
- Headers on the same messages:
  `List-Unsubscribe: <{unsubscribe_url}>`
  `List-Unsubscribe-Post: List-Unsubscribe=One-Click`
- From: `docket.pub <[OWNER: sending address, e.g. alerts@docket.pub]>`. Reply-To: an inbox a person reads, `[OWNER: e.g. hello@docket.pub]`. Do not send from a no-reply address.
- If a vote in the email was read from video or a transcript, the label "provisional, read by software from the meeting video" sits beside that line in the body, not in the footer.

Footer for transactional emails (confirmation, sign-in):

```
--
docket.pub · [OWNER: operator legal name] · [OWNER: PO Box number, city, AL ZIP]
Privacy: https://docket.pub/privacy/
```

Unsubscribe page, after the button is pressed:

```
You are unsubscribed.

docket.pub will not send any more email to {masked_email}.
Your watches are kept in case you come back. Sign in to turn email on again.

[ Delete my account too ]
```

`{masked_email}` looks like `j•••@example.com`. The page shows no watches.

---

## (d) Sign-up form microcopy

Heading:

```
Get an email when your street, district or a company comes up at city hall
```

Under the heading:

```
Free. One email address, no password.
```

Email field label: `Email address`

Field help text:

```
We use it to send the alerts you choose. We do not sell or share it.
```

Address field (district lookup) label: `Your address (optional)`

Help text:

```
Used once to find your council district. We keep the district number and the street name. We do not keep the house number.
```

Delivery choice:

```
( ) Daily alert, the morning after something you watch appears
( ) Weekly digest
( ) Both
```

Line beside the button:

```
By signing up you agree to the Terms and the Privacy page. You must be 13 or older [OWNER: or 18].
```

Button: `Send me a confirmation link`

Page shown after submitting — the same words whether or not the address is already registered, bounced or suppressed, so the form cannot be used to test who has an account:

```
Check your email.

If {email} can receive mail from us, a confirmation link is on its way. It works for 24 hours.
Nothing is sent to you until you confirm.
If you do not confirm, we erase the address within two days.

No email after a few minutes? Check your spam folder, or write to [OWNER: contact email].
```

Rate-limit message:

```
Too many tries from this connection. Please wait {minutes} minutes and try again.
```

---

## (d) Confirmation email (double opt-in)

Sent once per sign-up. No reminder is ever sent.

Subject:

```
Confirm your docket.pub alerts
```

Body (plain text):

```
Someone asked docket.pub to send alerts to this address.

If that was you, confirm here:
{confirm_url}

The link works for 24 hours and only once.

You asked to watch:
{watch_list}

You chose: {delivery_choice}

If this was not you, do nothing. No alerts will be sent, and this address is erased from our list within two days.

docket.pub reads public meeting records from Alabama cities. Each alert links to the city's own document.

--
docket.pub · [OWNER: operator legal name] · [OWNER: PO Box number, city, AL ZIP]
Privacy: https://docket.pub/privacy/
```

Notes:

- `{confirm_url}` opens a page with a `Confirm` button. The button, not the page load, confirms. Mail scanners open links on their own and would otherwise confirm for people who never saw the email. [OWNER/ENG: confirm this is how the build works. The email text is the same either way; the risk of scanner-made confirmations is not.]
- `{watch_list}` repeats what was typed, as stored: street name and district, never a house number. If a stranger entered someone else's address, the recipient sees only what is held.
- Nothing promotional goes in this email. It must stay a plain transactional message.

Page after confirming:

```
Confirmed.

docket.pub will email {email} when something you watch appears. The first email may take a day or more; it depends on what the city posts.
Every email has a one-click unsubscribe link.

[ See or change my watches ]
```

---

## (d) Sign-in email (magic link)

Subject:

```
Your docket.pub sign-in link
```

Body (plain text):

```
Use this link to sign in to docket.pub:
{signin_url}

It works for 15 minutes and only once. Do not forward it; anyone who has it can open your account.

If you did not ask to sign in, do nothing. No one can get in without this email.

--
docket.pub · [OWNER: operator legal name] · [OWNER: PO Box number, city, AL ZIP]
Privacy: https://docket.pub/privacy/
```

Sign-in form:

```
Sign in

Email address: [            ]
[ Email me a sign-in link ]

We will send a link that works for 15 minutes. There is no password.
```

Page after submitting (same words whether or not an account exists):

```
Check your email.

If {email} has a docket.pub account, a sign-in link is on its way. It works for 15 minutes.
```

---

## Account page: delete

```
Delete my account

This erases your email address, your watches and the record of alerts we sent you. It cannot be undone.

[ Delete my account ]
```

After deleting:

```
Your account is deleted.

We no longer hold your email address or your watches. You will get no more email from docket.pub.
```

No "sorry to see you go" email is sent after deletion: there is no address left to send it to.

---

## Owner blanks in this file

1. Operator legal name (person or LLC).
2. PO Box line.
3. Sending address and Reply-To address.
4. Contact email for "no email arrived".
5. Minimum age: 13 or 18.
6. Whether the confirmation link confirms by button (recommended) or on load.
