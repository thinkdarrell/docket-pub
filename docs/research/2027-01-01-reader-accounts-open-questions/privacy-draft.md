# Privacy Policy — DRAFT for owner review

Draft of 2027-01-01. Not legal advice; see `../notes/q5-legal.md` for the reasoning and the test behind each sentence. Every `[OWNER: ...]` is a blank to fill or a choice to make. Each number below (24 hours, 15 minutes, 90 days, 12 months) is a recommended default; if the build differs, change the number here, not the other way round. Body is about 840 words counting headings and owner blanks (about 740 without the blanks), over the 500 to 700 target; the sections to cut first are "If something goes wrong" and "Changes".

---

# Privacy

Effective [OWNER: date]. docket.pub is run by [OWNER: legal name of the operator, person or LLC] in Alabama. Questions: [OWNER: privacy contact, e.g. hello@docket.pub].

## The short version

You can read everything on docket.pub without an account. If you sign up for alerts, we keep your email address and the list of things you asked us to watch. We use them to send the emails you asked for. We do not sell, rent or trade them. You can stop the emails or delete your account at any time.

## What we keep if you sign up

- **Your email address**, and the date you confirmed it.
- **Your watches**: the streets, council districts, companies, council members, topics and neighborhoods you chose.
- **Your settings**: daily alerts, weekly digest, or both.
- **A record of the alerts we sent you**, kept for 90 days. It stops duplicate alerts and lets us send a correction when the official minutes differ from an earlier reading.

We do not ask for your name, phone number or a password.

## Your address

A watch list can show where you live or what you care about. We treat it as private. No one else can see who watches what.

If you type in an address to find your council district, we send it to the U.S. Census Bureau's address service. We then keep only the district number and the street name. We do not keep the house number or the map point.

## If you do not confirm

When you sign up we send one email with a confirmation link. Until you use it, your email address and draft watches sit in a temporary list. If you do not confirm within 24 hours, the entry expires. It is erased within two days of sign-up. We send no reminders.

## What we do not do

- We do not put tracking images in our emails or record which emails you open or which links you click.
- We do not show ads or build a profile of you.
- We do not give reader information to the AI service that helps write our summaries.
- We do not track you across other websites, so a "Do Not Track" setting has nothing to turn off.

## Cookies, page counts and IP addresses

We set one cookie, only when you sign in, to keep you signed in.

We count page views with our own software. It uses no cookies, does not identify you, and is not loaded on sign-up or account pages.

Your IP address is used briefly to limit abuse of our forms. It is held in memory for up to 24 hours and is not written to our database. The companies that host and protect the site keep their own short-term request logs. [OWNER: confirm and state their log retention.]

## Who else handles your information

- **Email delivery:** [OWNER: email provider name]. It receives your email address and the emails we send you, and keeps delivery records for [OWNER: provider retention period].
- **Hosting and database:** [OWNER: hosting provider name], in the United States.
- **Network protection and the sign-up check:** [OWNER: network provider name]. It checks that a sign-up comes from a person.
- **Address lookup:** the U.S. Census Bureau.

Each may use your information only to do that job.

We hand over information only when a court order or other valid legal demand requires it. We will tell you first unless the law forbids it.

## Stopping email

Every alert and digest has an unsubscribe link. It works with one click, without signing in, and stops all email from us right away. Your watches are kept in case you return. An account with all email off for 12 months is deleted.

## Deleting your account

Delete your account from your account page, or write to us. We erase your email address, your watches and your send record. Backups roll off within [OWNER: backup retention period].

One exception. If mail to your address bounced or was reported as spam, we keep a scrambled code made from the address. We cannot read the address back from it. It makes sure we never email that address again. Our email provider keeps its own list for the same purpose.

## Your choices

Wherever you live, you can ask what we hold about you, ask us to correct it, or ask us to delete it. Write to [OWNER: privacy contact]. We answer within [OWNER: suggest 30 days].

## Children

Accounts are for people aged 13 and over [OWNER: or 18]. If we learn that a younger child has signed up, we delete the account.

## If something goes wrong

If someone gets at reader information who should not have, we will email the readers affected within [OWNER: suggest 7 days] of confirming it.

## Changes

Before any change that collects more or shares more, we will email account holders at least [OWNER: suggest 14 days] ahead. Earlier versions: [OWNER: link to the page history].

---

## Notes for the owner (not part of the page)

- `about.html` currently says the site sets no cookies. That sentence must change in the same pull request that ships sign-in, and the about page's privacy section should link here rather than restate this page (one owner per fact).
- Add a "Paying customers" section when the paid tier ships (payment provider by role and name, what it holds, what the site holds). Do not add it before then.
- If the build keeps a hundred-block for street watches, change "only the district number and the street name" to "only the district number, the street name and the block (for example, the 1200 block)".
- If htmx is still loaded from `unpkg.com` at launch, add that company under "Who else handles your information", or self-host the file and leave the list as it is.
- If a geocoder other than the Census Bureau is used, name it in "Your address" and in the list.
