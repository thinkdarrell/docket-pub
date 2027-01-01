# Market notes

Research input of 2027-01-01, not current behaviour. Two notes follow: the business reading of the repository, then the market scout. Prices in the scout came from web-search result summaries; the primary pages were not opened (one fetch returned 403), so every price is as reported by a third party and not confirmed. Every revenue figure is an estimate with its basis stated, and none is measured.

## Part 1: business notes


Every number carries its source. "Repo" paths are under the repository. Estimates are labelled ESTIMATE.

The sections on who runs the project and what it spends were left out of this saved copy.

### 3. Scale of the data

- Birmingham agenda items: 58,791, of which 36,220 (61.6%) had an active vote link; votes 10,520, of which 6,534 (62.1%) linked, on 2026-12-27 04:32 UTC (docs/research/2026-12-26-vote-link-baseline/README.md). True linked share once links to headings are hidden: 4,685 of 10,520 (44.5%) on 2026-12-28; 4,749 (45.1%) on 2026-12-29 (GOALS.md Known unknowns). 49 of 100 sampled links read wrong (GOALS.md).
- Years: Birmingham meetings back to 2005 (GOALS.md Outcomes); per-year item counts 2008-2025 run 1,063 (2023) to 3,980 (2017) (counts.txt). 2023 is thin: 24 meetings recovered from archives (docs/birmingham/01-sources.md line 46).
- Minutes vote parser: 870 meetings, ~6,800 votes (README.md line 60). Mobile: 225 meetings paired, 8,354 votes read from minutes (operations.md line 169). Mobile has 124 structured meetings (plans/completed/mobile-agendas-flow-again.md).
- Recordings/transcripts: 329 Birmingham meetings with an attached recording on 2026-11-06; 313 recordings `passed` transcription (docs/DEBT.md text). Search cards 858 in a three-year pilot copy (research 2026-12-28).
- Whole-system items at v3 cutover (May 2026): 57,553 items (README.md line 69).
- Database: ~440-460 MB on a 1 GB volume, growing +12 MB/week (synthesis.md). Serving capacity about 12 pages/second: 1 gunicorn worker, 4 threads, no HTML caching (synthesis.md).
- Cities: 4 producing data (Birmingham, Mobile, Vestavia Hills, Homewood); Hoover/Montgomery unknown (GOALS.md).
- Code: 52 migration files; 49 completed plans; verify takes ~106 s locally, budget 480 s (AGENTS.md).
- Official Birmingham minutes arrive about 10 weeks after a meeting; OCR/transcript signals arrive the same day or evening (synthesis.md; operations.md line 134). This lag is the product's strongest timing edge.

### 4. Prior planning on audience and revenue

- docs/research/ holds nine dated directories. Eight are about record correctness (summary comparison 12-18, summary recheck 12-19 with 723 graded items, item lineage 12-20, vote-link baseline 12-26, unlinked-votes diagnosis 12-27, vote-linking pilot 12-28, fixes 12-29, item text 2008-2023 12-30). Only 2026-12-31 (reader accounts and watch lists) is about audience. It has no README (AGENTS.md says each directory has one), only synthesis.md, operating-costs.md and digest-concept.jpg.
- synthesis.md says: no reader accounts or email exist; admin auth only (50 admin routes); public subscriptions are RSS and one .ics feed; extraction already captures counterparty, funding_source, procurement_method, address, parcel, neighborhood; payee search is poor ("Massey Asphalt Paving" returned 1 true match then 19 unrelated); topics are first-match-wins; districts table has no polygons; `minutes_vs_video` is switched off; security checklist 41 boxes (9 done, 16 partly, 11 open, 4 operator-only, 1 outdated). Market section is three bullets with no named rivals, no prices and no audience numbers: "strong B2B pricing for developers, contractors, and law firms, but require near-zero missed mentions".
- docs/superpowers: no pricing, subscriber or B2B planning found. Audience-adjacent history: editorial coverage + RSS (2026-05-13), Umami analytics (2026-05-15), blog (2026-06-02), city front page (2026-10-18/19). The summary-methods research (12-18) studied Starbridge, citymeetings.nyc, OpenCouncil, Ames, Huntsville, Austin as summarizers, not as businesses.
- Launch gate: docs/SECURITY_CHECKLIST.md (116 lines; GOALS.md non-goals say it "gates launch"; its last section is "Comparison Notes (from Councilmatic review)"). GOALS.md lists "What does public launch require beyond the checklist, and when?" as a known unknown. No launch date exists.
- The draft spec (docs/specs/reader-accounts-and-watch-lists.md, "Draft for Engineering Review", owner decisions locked 2026-12-31): V1 free-only, Birmingham + Mobile, magic links with double opt-in, six watch types (street/address, address-to-district, company/payee, council member, topic, neighborhood), morning-after alert + weekly digest, provisional OCR vote alerts with corrections on material variation; V2 /my-docket/ feed and follow chips; Phase 3 paid firm tier via Stripe. Milestone 0 has six gates (rate limiting, CSRF + secret check, headers + Turnstile, safe caching, 5 GB volume, privacy/terms + PO Box). Acceptance: 12-month replay at >=95% recall and <5% false alarms; 300 addresses; 30 live watches for 2-4 weeks on Gmail, Outlook, iCloud.
- The six open to-dos (spec section 5):
  1. Email provider selection — open, leaning Resend Pro vs Postmark Basic; write a decision file.
  2. Municipal GIS boundaries — open; is Birmingham's 2018 GeoJSON current for post-2020 districts; pull Mobile's council district dataset.
  3. Payee resolution scope for V1 — open; bounded normalization that beats keyword search without a full 2008 ledger.
  4. Material variation threshold — open; exact rules for a correction alert when minutes differ from the OCR/transcript vote.
  5. Privacy and Terms copy — pending owner iteration.
  6. Held-back evaluation ownership — TBD; who builds the private replay labels and the 30 live watches.
- A gap the draft does not name: the vote record it would alert on is 45% rightly linked today and five active plans are still repairing it.

### 5. Rivals and comparables (web research, 2027-01-01)

WebSearch worked; two WebFetch calls for vendor pricing pages were refused (myhamlet.com 429, civiciq.com 403). No vendor in this market publishes a price; all figures below are third-party or derived.

- Curate (FiscalNote): claims 12,000+ municipalities and 4,000 school districts, dashboard plus daily email reports; quote-only (Capterra "contact vendor"). FiscalNote overall averages $7,335/year for SMBs and $67,404/year for enterprises per SpendHound (third-party estimate). Buyers: trade associations, construction, telecom, government-affairs teams.
- Cloverleaf AI (Denver, 2021): meeting audio/video + documents turned into buying signals for B2G sales teams and contractors; alerts on keywords, client names, firm name (G2 review); $2.8M seed 2024, ~$8M round January 2026 (GovTech, CB Insights); revenue under $1M (Dealroom, unverified); no published price.
- Hamlet (California): meeting video search, keyword alerts, 14-day Pro trial; founder says "over a dozen clients" and "hundreds of thousands" in revenue, mostly real estate developers, then data-centre developers and retailers; raised ~$10M (The Hustle, via search summary). Derived: roughly $15k-$40k per client per year. Also sells summaries to cities (Saratoga, Palo Alto).
- CivicIQ: a rival of Cloverleaf that publishes comparison pages; price not retrieved.
- Open Council Network: has an API pricing page (not read).
- Councilmatic (DataMade): open source, MIT, daily digest emails linking to official actions; free; docket.pub's security checklist already borrowed from it.
- Agenda Watch (Stanford): free research tool, keyword + municipality, emails twice a week.
- City-run notices (Legistar/Granicus alerts, CivicPlus Notify Me, Oakland, LA, Madison): free, agenda-posted emails, no matching on payee, address or vote.
- citymeetings.nyc, City Bureau Documenters, CivicSearch, LocalLens: nothing on funding, price or subscribers found in two searches.
- Birmingham media: Bham Now says "more than 20,000" newsletter sign-ups (2024 post), the only local subscriber figure found. Birmingham Watch lists a Monday meeting-calendar newsletter with its start date still "to be determined". Nothing found for AL.com's The Lede.
- Who pays, across the comparables: real estate and data-centre developers, contractors and B2G vendors, law and government-affairs firms, trade associations. Not residents; resident products are free, grant-funded, or paid for by the city itself.
- What users want / complain about: alerts on their own names and keywords (G2 on Cloverleaf); no public complaint text was retrieved. The repo's own synthesis says trust is lost fastest when AI summaries state unverified outcomes as fact.
- Population: Birmingham 195,893 and Mobile 200,824 (July 1 2025 estimates, citypopulation.de; PARCA confirms direction: Birmingham -4,333 since 2020, Mobile about +13,800 after a 2023 annexation). Birmingham households 88,527, 2.14 persons each (Census QuickFacts 2019-2023). Mobile households not found; ESTIMATE 80,000-85,000 at about 2.4 persons each.
- Alabama firms that would pay for council monitoring: no source found. ESTIMATE 150-400 firms with a recurring money stake in Birmingham or Mobile council and committee actions (developers and land-use lawyers, paving/engineering/utility contractors, city vendors, lobbyists, title and appraisal firms, newsrooms); perhaps 30-80 of them would take a sales call in the first year.

Sources: census.gov QuickFacts (Birmingham, Mobile); citypopulation.de/en/usa/cities/alabama; parcalabama.org/?p=16506; capterra.com/p/253803/Curate; spendhound.com/marketplace/fiscalnote-pricing; fiscalnote.com/solutions/local-government-relations; govtech.com/biz/cloverleaf-ai-raises-2-8m-to-help-gov-tech-suppliers; govtech.com/biz/procurement-firm-cloverleaf-ai-reveals-8m-funding-round; g2.com discussion on Cloverleaf AI; civiciq.com/civic-iq-vs-cloverleaf-ai; thehustle.co/news/local-government-but-more-accessible-and-hilarious; hamlet-web-v2.vercel.app; publicceo.com (Hamlet, Saratoga and Palo Alto); technical.ly Councilmatic email notifications; cj2021.northeastern.edu CJ_2020_paper_69 (Agenda Watch); bhamnow.com/2024/08/19/sign-up-newsletter-win-100-local-gift-card; birminghamwatch.org/?p=82553.

### Fair estimates of what reader accounts + watch lists are worth

All ESTIMATES, round numbers, reader's judgment from the figures above.

- Free audience, year one after an announced launch: 500 to 3,000 verified readers, central guess 1,500. Basis: about 170,000 households across Birmingham and Mobile; a civic niche of 0.5% to 2% of households; Bham Now's 20,000+ is the ceiling a general local newsletter reached over years with marketing staff. The repo's own cost sheet plans for 500 at launch and 3,000-5,000 as the "active" case. Without an announcement or a press partner: under 200.
- Cash value of the free audience: $0 directly. Its worth is proof (match precision, deliverability, named users) for the paid tier, and the first reason for the site to be announced at all.
- Paid firm tier, once it exists and the record is trusted: 5 to 30 firms at $100 to $500 a month = $6,000 to $180,000 a year; central guess 15 firms at $250 = $45,000 a year. The repo's own figure is 20 firms at $250 = $60,000 a year. National comparables charge $7k-$40k a year per client but cover thousands of governments; two Alabama cities support a lower price. Upside case with Jefferson County, Huntsville, Montgomery and suburbs added: $150k-$300k a year.
- Cost to run: $25-$40 a month for V1, $130-$250 a month with 20 firms (operating-costs.md).
- Engineering a small human team would need for the whole feature (Milestone 0 security gates, accounts and magic links, six watch types including payee normalization and district polygons, matching, dispatch with bounce handling, daily and weekly emails, vote-correction rules, the three evaluation stages, privacy/terms, V2 feed and chips, Phase 3 Stripe tier):
  - V1: about 30-36 engineer-weeks (two engineers for 4 months) plus 4-6 weeks of product/design/legal-copy and evaluation labelling.
  - V2: about 5 engineer-weeks. Phase 3: about 8 engineer-weeks.
  - Total: about 45-55 person-weeks, roughly one engineer-year. At $6,000 a week ($150/hour, US contract rate): $270,000 to $330,000; round to $300,000. V1 alone about $200,000.
- Ratio: a year of central-case paid revenue ($45k-$60k) covers about a sixth of what the feature would cost a human team; it pays only because the factory builds it for the price of a subscription. The scarce input is operator attention (hand labels, rulings, deploys), not money.

## Part 2: market scout


Written 2027-01-01. About 12 minutes of work. Read-only on the repo.

### How far to trust this

- Market facts below come from web-search result summaries. I did not open the primary pages (one fetch of a competitor page returned 403). Treat every price as "reported by a third party", not confirmed.
- Every revenue figure is my own rough estimate. The basis is stated each time. None is measured.
- "Agents vs human team" durations are judgement, not measurement.
- Not found in the time: prices for Curate, Cloverleaf AI, Hamlet, Civic IQ, LocalLens, LegiScan paid tiers; Documenters pay; counts of Alabama home builders, real-estate licensees, and land-use law firms; how many Alabama municipalities sit on each meeting platform.

### Market facts found

#### What people pay today

| Product | What it is | Price found | Source |
|---|---|---|---|
| GovSpend | state and local purchasing data | median buyer $11,576 a year (Vendr, 37 purchases) | https://www.vendr.com/buyer-guides/gov-spend |
| GovWin IQ (Deltek) | bid and opportunity intelligence | $13,000 to $119,000 a year, average about $29,000 (Vendr) | https://g2.com/products/govwin-iq/pricing , https://civiciq.com/blog/govwin-iq-pricing-2026 |
| BidNet Direct | bid notices | $0 basic; $599 a year for one state; $1,199 for three states; $1,999 national (as reported by a competitor's blog) | https://civiciq.com/blog/civic-iq-bidnet-direct-pricing |
| Plural Policy | state bill tracking | Basic plan $3,500 a year; no per-seat charge | https://pluralpolicy.com/pricing/ , https://help.pluralpolicy.com/how-much-does-plural-cost |
| LegiScan | state bill tracking | free tier plus paid subscriptions; no figures found | https://www.legiscan.com/pricing |
| Curate (FiscalNote) | local meeting monitoring, 12,000+ cities and counties, 4,000+ school districts | quote only | https://fiscalnote.com/products/curate , https://www.capterra.com/p/253803/Curate/ |
| Cloverleaf AI | meeting video and document "signals" each morning, 45,000+ agencies (its own figure) | quote only | https://civiciq.com/civic-iq-vs-cloverleaf-ai , https://www.carahsoft.com/cloverleaf-ai |
| Hamlet | council and planning-commission summaries for developers and retailers; 3,000+ governing bodies (Feb 2026); seed round Dec 2025, total funding reported between $5M and $20M (sources disagree) | none published | https://www.publicceo.com/2026/02/hamlet-launches-nationwide-public-meeting-coverage-over-3000-local-governments-videos-now-discoverable/ , https://www.cbinsights.com/company/hamlet-2/ |
| LocalLens | meeting transcripts for newsrooms; bought by American Public Media Nov 2025; MPR News monitors 250 local governments, Chalkbeat about 80 school districts | beta, no price | https://www.americanpublicmedia.org/blog/american-public-media-acquires-locallens-ai-tool-to-empower-journalists-nationwide , https://niemanlab.org/2025/03/local-newsrooms-are-using-ai-to-listen-in-on-public-meetings |

What this says about the planned $250 a month ($3,000 a year): it sits above a one-state bid-notice feed ($599) and well below purchasing-intelligence suites ($11,000 to $29,000). It is about the price of a state bill tracker ($3,500). So the price is believable for a firm, provided the product does one money job better than the national tools.

#### Alabama sizing found

| Fact | Figure | Source |
|---|---|---|
| Licensed general contractors (commercial work of $100,000 or more) | 10,594 (undated figure on the board's site) | https://genconbd.alabama.gov/ |
| Registered lobbyists | 545 to 619 (three columns in the FY2025 report; labels unclear in the snippet) | https://ethics.alabama.gov/docs/annualreport/AnnualReport2025(PrintableView).pdf |
| Principals represented by lobbyists | 921 to 1,103 (same table) | same |
| Active Alabama State Bar members | 19,231 (2023-24 annual report) | https://www.alabar.org/assets/2024/07/2023-24-Annual-Report.pdf |
| Incorporated municipalities | 466 | https://almonline.org/PressRelease |
| Public works contracts over $100,000 need a newspaper bid notice | statute, per League of Municipalities | https://almonline.org/Assets/Files/46. Public-Works-Bidding_REVISED-01-2026.pdf |

#### What the competition means

The national tools already cover Birmingham-size councils, broadly and shallowly (keyword and transcript signals across thousands of bodies). docket.pub cannot win on breadth. It can win on three things they do not show:

1. Depth: 20 years of Birmingham items with payee, amount, funding source and procurement method extracted per item.
2. Proof: every line links to the city's own document.
3. A measured miss rate. No competitor I found publishes one.

#### Repo facts that shape the bets

- The spec already requires a 12-month replay of real Birmingham meetings against hidden labels (Stage 1: 95% recall, under 5% false alarms). `docs/specs/reader-accounts-and-watch-lists.md`
- Payees are free text with no measured error rate; a live search for one paving firm returned 1 true match and 19 unrelated. `docs/research/2026-12-31-reader-accounts-and-watch-lists/synthesis.md`
- The extraction schema already holds `public_hearing_date`, `comment_period_end`, `procurement_method` (competitive, sole_source, no_bid, rfp), `parcel_id`, `neighborhood`, and action types including liquor licence, annexation and bid rejection. It has no contract term or expiry field. `src/docket/ai/extraction_schema.py`
- Only 45.1% of Birmingham votes are rightly linked to an item (2026-12-29), and official minutes arrive about 10 weeks late. Member and vote watches will have holes. `GOALS.md`
- Non-goals that limit some bets: no public REST API before launch; no coverage outside Alabama; a human deploys.

### The central finding

The replay engine the spec already demands for its Stage 1 test is the same machine as the two strongest sales features. Build it once, use it three times:

1. Release test (already required).
2. "What you would have received in the last 12 months", shown for any watch before sign-up.
3. A published, dated miss rate per watch type.

That is the cheapest route to a product nobody else in this market has.

### Shared sizing for the paid tier (estimate)

At four cities, the firm market is small:

- Contractors: 10,594 statewide; assume 5 to 10% chase Birmingham or Mobile municipal work (500 to 1,000); 1 to 3% take-up gives 5 to 30 firms.
- Lobbying principals: about 1,000; assume 10 to 20% have municipal interests in these cities (100 to 200); 5% gives 5 to 10.
- Land-use, real-estate and municipal law firms: no count found; assume 50 to 150 firms in the two metros; 5 to 10% gives 3 to 15.

Total: roughly 13 to 55 firms, or $39,000 to $165,000 a year at $250 a month. The research file's own "20 firms" ($60,000 a year) is a fair near-term figure. Ten times that needs either statewide coverage or a dearer money product (renewals and bid lead time), or both.

### The jobs

Each entry: who it is for; worth to the operator; proof with real data the agents cannot see; hardest part; time.

#### 1. Backtested preview before sign-up ("what you would have received")

- For: everyone. It turns a sign-up form into a demonstration.
- Worth: the largest lift on sign-up rate of anything here, and the firm tier's sales demo ("type your company, see 12 months"). I cannot put a number on the lift; it would need an A/B test after launch.
- Proof: the hidden hand-labelled watch set the spec already calls for. The preview for each labelled watch must list the true mentions (95% or better) with under 5% false alarms.
- Hardest part: speed on a public, unauthenticated page (rate limits are a Milestone 0 gate), and honest handling of watch types with known holes (votes).
- Time: agents 2 to 4 days on top of the matcher. Human team 2 to 3 weeks, and most would not build it before launch.

#### 2. Payee ledger and "who gets paid" pages (20 years of Birmingham)

- For: vendors and contractors (competitors' awards), reporters, residents. It is the substance behind payee watches.
- Worth: the base of the paid tier (most of the $39,000 to $165,000 above depends on it), plus search traffic from company-name queries.
- Proof: a held-out sample of 300 to 500 items with payee hand-checked against the source PDF; and 50 named companies whose full award lists an outsider compiles by hand.
- Hardest part: name resolution. The payee field is unnormalised and unmeasured. A wrong merge puts a false claim about a named company on a public page.
- Time: agents 1 to 2 weeks including the measurement. Human team 2 to 3 months. This is the job a small team would never attempt across 20 years.

#### 3. Published missed-mention rate and lead time

- For: firm buyers, reporters, funders. It is the sales proof.
- Worth: no direct revenue; it is what makes $250 a month believable against tools that publish nothing. Also a press angle.
- Proof: the hidden labels plus the spec's 30 operator-held live watches. Add a side-by-side: take a trial of one national tool for 30 days and count what each caught. (Whether trials are offered is unconfirmed.)
- Hardest part: the number must be allowed to be bad, and the labels must stay outside the repo.
- Time: agents 1 to 2 days once the replay exists. Human team about a week, and rarely done.

#### 4. Contract-renewal and expiring-agreement alerts

- For: incumbent vendors and their rivals. This is the strongest money job: knowing a contract is up before the bid notice.
- Worth: supports a higher price ($500 or more a month) for perhaps 10 to 30 vendors: $60,000 to $180,000 a year (estimate).
- Proof: forward holdout. Extract terms from items through 2025; check predicted expiries against renewal items that actually appeared in 2026.
- Hardest part: the schema has no term or expiry field. It needs a new extraction pass over old items (AI budget cap applies), and many agenda items do not state a term.
- Time: agents 1 to 2 weeks. Human team 2 months or more.

#### 5. "About to go to bid" lead alerts

- For: contractors. Council items that authorise advertising for bids or appropriate project money come before the newspaper notice.
- Worth: shares the vendor revenue in job 4; BidNet sells the later notice at $599 a year.
- Proof: median days between the docket.pub alert and the official bid notice, measured on 2026.
- Hardest part: collecting the bid notices to compare against.
- Time: agents 3 to 5 days. Human team 3 to 4 weeks.

#### 6. Parcel-keyed rezoning, liquor-licence and demolition alerts with a map

- For: developers, zoning lawyers, title and real-estate firms, neighbours.
- Worth: the second paid segment (law and development firms: 3 to 15 firms, $9,000 to $45,000 a year at four cities), and the most shareable resident feature.
- Proof: 300 real addresses (the spec's Stage 2 set) plus a hand-built list of every 2026 rezoning and liquor-licence item with its parcel.
- Hardest part: one item can list dozens of properties written inconsistently; parcel boundaries need county data.
- Time: agents 1 week. Human team 6 to 8 weeks.

#### 7. Public-hearing "speak before it's decided" alerts

- For: residents and neighbourhood groups. The hearing date and comment deadline are already extracted.
- Worth: audience and goodwill; the strongest free-tier reason to stay subscribed.
- Proof: every 2026 hearing checked by hand: was the date right and would the alert have arrived before it?
- Hardest part: how-to-comment steps must be sourced per city, and a wrong date does real harm.
- Time: agents 3 to 4 days. Human team 2 to 3 weeks.

#### 8. Reporter tip sheet before the meeting

- For: newsrooms. Flags unusual amounts, no-bid awards, first-time payees, split votes on related past items.
- Worth: audience and citations; possibly grants. No price found for newsroom tools.
- Proof: replay 2026 and check which flagged items local outlets later covered.
- Hardest part: "unusual" needs the ledger (job 2) to be right; must not editorialise (a stated non-goal).
- Time: agents 3 to 5 days after the ledger. Human team 3 to 4 weeks.

#### 9. Neighbourhood-association officer digests

- For: officers of Birmingham's neighbourhood associations (99, per the brief).
- Worth: a few hundred highly engaged readers who forward email; no revenue.
- Proof: two or three officers read four weeks of digests and mark what was missing.
- Hardest part: the neighbourhood schedule in the repo covers 2026 only (D161); neighbourhood facts are extracted but unmeasured.
- Time: agents 2 to 3 days. Human team 2 weeks.

#### 10. Statewide expansion of watches

- For: firm buyers, who work across cities.
- Worth: the real multiplier on revenue. If the top 20 to 30 cities were covered, the firm estimate could plausibly rise three to five times (estimate).
- Proof: per city, a hand count of one month's meetings against what was ingested.
- Hardest part: each platform and city differs; Hoover and Montgomery are listed as unknowns; polite-scraping and volume limits; platform counts not found.
- Time: agents 1 to 3 days per city once an adapter exists, weeks for new platforms. Human team months.

#### 11. Firm tier plumbing (seats, Slack, Teams, webhook, CSV)

- For: paying firms.
- Worth: needed to charge, but no buyer chooses on it.
- Proof: two or three pilot firms use it for a month.
- Hardest part: webhooks edge toward the deferred public API.
- Time: agents 3 to 5 days. Human team 3 to 4 weeks.

#### 12. Address history report

- For: title and real-estate firms, buyers. Every council action touching an address or parcel in 20 years, as one page or PDF.
- Worth: one-off sales ($25 to $100 each) or a firm-tier feature; size unknown.
- Proof: 50 addresses with a hand-compiled history.
- Hardest part: same address matching as job 6, over older, messier records.
- Time: agents 3 to 4 days after job 6. Human team 3 weeks.

#### 13. Embeddable widgets and feeds for newsrooms

- For: local outlets.
- Worth: backlinks and reach; no revenue.
- Proof: one outlet embeds it.
- Hardest part: the site's frame-blocking header (X-Frame-Options: DENY is a Milestone 0 gate) conflicts with embedding.
- Time: agents 1 to 2 days. Human team 1 week.

#### 14. SMS

- For: residents who do not read email.
- Worth: low. Adds per-message cost and carrier registration; source links read poorly in a text.
- Proof: opt-in rate in a pilot.
- Hardest part: compliance and cost.
- Time: agents 2 days. Human team 1 to 2 weeks.

### Ranking (worth × how striking)

1. Backtested preview (job 1)
2. Payee ledger (job 2)
3. Renewal and bid-lead alerts (jobs 4 and 5)
4. Published miss rate and lead time (job 3) — nearly free once job 1 exists
5. Parcel alerts with map (job 6)
6. Hearing deadline alerts (job 7)
7. Statewide expansion (job 10) — highest revenue ceiling, slowest and least certain
8. Reporter tip sheet (job 8)
9. Firm tier plumbing (job 11)
10. Neighbourhood officer digests (job 9)
11. Address history report (job 12)
12. Widgets (job 13)
13. SMS (job 14)

### Top three and why

1. **Replay engine as product (jobs 1 and 3).** Already required as a test. It gives value before an account exists and a public miss rate no competitor shows. Lowest added cost, highest trust.
2. **Payee ledger (job 2).** It is what the depth of the archive is for. Payee watches, the tip sheet and vendor sales all rest on it. It also settles the spec's open question on payee scope: measure first, publish only names above a confidence bar.
3. **Renewal and bid-lead alerts (jobs 4 and 5).** The one job a firm will pay more than $250 for, because it is about their revenue, not their curiosity.

### Recommended 10× version

"Proof-first watches": every watch shows its own 12-month backtest before sign-up, and the site publishes its miss rate and lead time. The money watches (payee, renewal, going to bid) sit on a measured 20-year ledger.

Order that keeps it easy: matcher and replay (serves the test, the preview and the proof page) → measured payee ledger → renewal extraction. Statewide expansion follows once the proof exists.

### Open risks

- The firm market at four cities is small (my estimate: 13 to 55 firms). Ten times the revenue is not reachable without more cities or a dearer product.
- The ledger can publish a wrong claim about a named company. It needs a measured error rate before any page goes public.
- Vote and member watches rest on 45% vote linkage; the preview would expose that.
- Renewal alerts need an extraction field that does not exist yet, under a daily AI budget.
