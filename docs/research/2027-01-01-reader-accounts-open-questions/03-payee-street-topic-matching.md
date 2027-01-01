# Open question 3: payee, street and topic matching for V1

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.
## Answer

For V1 a watch is a normalized phrase, matched as a whole-word phrase against both the extracted field and the item's own `title` and `description`. No fuzzy match decides an alert; trigram similarity only proposes merges to the operator. Payee entities are built from the trailing 24 months and forward, none from the 2008 to 2023 archive. Streets get a `street_key` and a table of every address found in the item's text. Topics store every label, not the first. The measurements below are on six weeks of one body, read from the site's rewrite and not the city's text, and are not a held-out test; what is unverified is in "What the sample is, and its limits" and at the end.



Written 2027-01-01. Repo read-only. Scripts: `matching/scripts/` (`norm.py` normalizers, `analyze.py` measurements, `parse_cards.py`). Pages: `.../matching/data/`.

## What the sample is, and its limits (read first)

- 7 Birmingham council meeting pages (meetings 3207, 3246, 3574, 3829, 3835, 3843 = Nov 17 to Dec 22 2026, plus upcoming 3873 = Jan 5 2027) gave **490 item cards** with the extracted facts (counterparty, action type, location, cost). Plus item pages: all 108 queued were fetched, but the analysis ran when 86 had arrived and was not re-run. 119 requests in total, under 1 per second.
- **Not spread over 2026**: the meetings list's first page only reaches back to November, and I did not page further. Six weeks, one body.
- **The public site does not show the raw agenda text.** Item and meeting pages show the AI headline and "why" line, not `agenda_items.title`/`description`. So every "text" measurement below is on the rewrite (plus a transcript excerpt on 22 of the 86 item pages), which is shorter and cleaner than the city's text. The real matcher must run on `title` + `description`; that is untested here.
- The payee ground truth is my own hand grouping of the 159 counterparty strings, and I wrote the normalizer while looking at the same strings. It is not a held-out test. The street "truth" is the normalizer's own output, spot-checked by eye on the printed examples, so the street table measures how raw substring search fails, not how accurate the normalizer is.

## 1. What the code has today

- `src/docket/ai/extraction_schema.py`: `StructuredFacts.counterparty` is **one nullable string** per item; `location` is one `LocationDetail` (`ward_or_district`, `neighborhood`, `address`, `parcel_id`, each one string); `parcels_affected` int. No list of parties, no list of addresses. Stored as JSONB in `agenda_items.extracted_facts`.
- `pg_trgm` **is enabled** (migration `013_impact_first_refactor.py` line 19) and there is already a trigram GIN index on the counterparty (`idx_agenda_items_counterparty_trgm`, 013 line 272). `unaccent` is not enabled anywhere.
- The only existing use of counterparty matching is the `amends_prior_contract` badge (`src/docket/ai/badges_process.py`): `similarity(lower(trim(a)), lower(trim(b))) >= 0.6`, confidence 0.6.
- Search (`docs/specs/search.md`): counterparty is in the search vector at weight B, and **any one word is enough to match**. That is why "Massey Asphalt Paving" returns every "paving" item. Search is the wrong engine for watches.
- Normalization helpers that exist: `normalize_name` in `src/docket/services/member_votes.py` (council member names), `normalize_title` in `src/docket/adapters/_helpers.py` (meeting titles). Nothing for companies or streets.
- `src/docket/enrichment/topics.py`: `classify_topic` (first match wins, fills `agenda_items.topic`, one TEXT column from migration 003) and an unused-by-storage `classify_topics` (all matches). Keywords are **bare substrings**: "street", "road", "park", "water", "wine", "plat", "arts".
- `docs/DEBT.md`: no row about payee, street or topic normalization. `D59` (cancelled-meeting items counted twice in the topics door) matters to alerts: a cancelled meeting's items reappear, so a watch would fire twice.
- The item card's Location line shows address, else neighborhood, else district (`_facts_strip.html`), so the neighborhood is hidden whenever an address exists. I could not measure the neighborhood field separately from the site.

## 2. Measured on the sample

### Payees
- 174 of 490 items (36%) carry a counterparty. Excluding demolition and weed items: 174 of 215 (81%).
- 159 distinct raw strings. Lower-casing alone merges none (159). The rule normalizer gives **154 forms**, so 5 real variant pairs in six weeks:
  - `Summit Sales & Service Co. Inc.` / `Summit Sales & Service, Co. Inc.`
  - `The Penny Foundation` / `The Penny Foundation, Inc.`
  - `Bare Hands Gallery Inc` / `Bare Hands Gallery, Inc.`
  - `Jefferson County Greenways Foundation` / `... (JCGF)`; `University of Alabama at Birmingham` / `... (UAB)`
- Three more that rules alone do not merge but phrase matching catches: `The Public Athletic, Cultural and Entertainment Facilities Board (PACE Board)` vs `... Board of the City of Birmingham (PACE Board)`; `Lorraine Fancher` vs `Lorraine Fancher and Nationwide Insurance Company`.
- Most entities appear once: 154 forms for 174 mentions. Repeat payees are the minority, so an alias table grows by roughly one row per contract item.
- Other string shapes seen: city-state tails (`Carahsoft Technology Corporation, Reston, Virginia`, `Syms Contractors, Birmingham`), d/b/a (`Arsenal Chiropractic, Inc. dba Firehousebeds.com`, `McWane Science Center d/b/a McWane Center`), 7 multi-party strings (`DC BLOX LLC and DCB LAND ACQUISITION LLC`; `Marx Management, Sloss #2 Shaw, LLC, Sloss Overlook, LLC, and Seaboard Yard Townhomes Association, Inc.`).
- Field wrong or not a payee: `Birmingham Police Department employee` (a settlement), `Smithfield Estates, Neighborhood`, `Arlington House`, `Office of the City Attorney`, `Department of Transportation` (which one?). Near-names that must NOT merge: `Smithfield Phase II, LP` vs `Smithfield Phase VII, LP`; `Lambert Realty & Associates, LLC` vs `Lambert Financial, LLC`. A trigram threshold would merge the Smithfield pair; that is the case for a human check on merges.
- I did not find an item where the text names a payee and the field is empty, but I only had the rewrite to look at, so this is not evidence that it does not happen.

### Payee trial: 10 watches, 24 true items, 490 items searched

| method | recall | false alarms |
|---|---|---|
| exact string equal to the field | 4/24 (17%) | 0 |
| raw substring in field + headline + why | 14/24 (58%) | 0 |
| any keyword (what site search does) | 24/24 | 98 of 122 alerts (80%) |
| normal form, whole-word phrase, field + text | 24/24 | 1 of 25 (4%) |

- Substring misses: `Summit Sales & Service Co., Inc.` (comma placement, 0 of 3), `Amazon Capital Services, Inc.` (city writes no "Inc.", 0 of 3), `Sherrod Construction Co., Inc.` (city writes "Company", 0 of 2), `The Penny Foundation, Inc.` and `Urban Impact Inc` (1 of 2 each).
- Keyword false alarms: `Summit Sales & Service` 28, `Jefferson County Greenways Foundation` 23, `Penny Foundation` 10.
- The one normalized "false alarm": watch `PACE Board` matched item 70444, whose counterparty field is not the PACE Board. I did not open it; it may be a true mention in the headline that the field missed (which would make it a point for text matching, not against it).
- What this tells us: on six weeks of clean rewrites, deterministic normal form + phrase match is enough to reach the bar, and fuzzy matching is not needed for recall. It says nothing yet about the raw agenda text or a 12-month span, where OCR noise and older spellings live.

### Streets
- 341 items have a location. 288 start with a house number, 274 carry a ZIP, 47 name no street (a place, neighborhood or "District 4"), 25 are lettered avenues (`5617 Avenue H`, `2720 Avenue W`), 44 use a short directional (`SW`), 10 name two or more streets, 1 is a from-to description (`Woodcrest Road South from its intersection with Warwick Drive South ...`).
- The extracted field is already fairly uniform (`9117 14th Avenue North, Birmingham, 35206`); only 2 use a short suffix and none an ordinal word. The inconsistency is between field and text: the headline says `201 4th Ave South`, `1231 32nd St. N`, `600 MLK Jr Drive`, `5128 Jefferson Ave` (dropping `SW`), and weed items use upper-case assessor style (`4438 GRASSELLI AVE SW 35221`).
- Addresses per item from the field: 0 for 196, 1 for 284, 2 for 4, 3 for 3, then 4, 5 and 14 once each. Birmingham now writes **one demolition item per address** (232 such items), so the "dozens of properties" case is the weed lists.
- **Batch weed items are the gap.** 20 items speak of N properties (`291 properties declared nuisance for weeds; hearing Jan. 5`, `86 properties ...`); the field names a street in only 4 of them, and the rest say nothing, `Multiple locations`, or a neighborhood. Those addresses are in the city's text or attachment, not in anything the site shows.
- Regex over the text found a street in 7 items whose field had none; 5 are real (weed items, streets named in the transcript excerpt: `inglenook st`, `warrior rd`, `42 st n`), 2 are regex false hits (`clears the way`, `police department and municipal ct`, `41st Annual ... Dr`). So the text regex helps and needs a "house number or capitalised name" guard.

### Street trial: 10 watches as a reader types them, 24 true items
Raw substring: **18/24 recall, 17 false alarms.**
- Misses: `3rd Ave W` vs `3rd Avenue West` (0 of 2); `Third Avenue North` vs `600 3rd Avenue North`; `MLK Drive` vs `Martin Luther King Jr Drive`; `24th St S` vs `24th Street South`.
- False alarms: `Avenue W` matches `12th Avenue West`, `34th Avenue West` (8); `1st Avenue North` matches `41st Avenue North`, `21st Avenue North` (8); `24th St S` matches `24th Street SW`.
- The normalizer keys (`3 ave w`, `avenue-w`, `1 ave n`, `martin luther king jr dr`) separate all of these in the examples I read. Rules that turned out to be needed: lettered avenues as their own key; the direction is part of the key (24th St S is not 24th St SW); a small named-street alias list (MLK, Arrington, Shuttlesworth); the Ensley/Wylam qualifier (`1801 19TH Street Ensley`).
- Open risk: headlines drop the direction (`5128 Jefferson Ave` for `... SW`), so a strict key misses; V1 should match a direction-less mention to a watch only when the house number also fits or the city has one street of that name.

### Topics
- Running `classify_topics` on headline + why: 0 labels 89, 1 label 301, 2 labels 91, 3 or more 9 (of 490). So 20% get a second label.
- Most of those second labels are wrong: every address with "Street" or "Road" becomes Public Works (`Building at 415 12th Street SW ordered demolished` → public_safety + public_works; a liquor licence at `708 29th Street South` → public_works + licensing). I did not hand-label how many items truly have two topics.
- On the 86 item pages, 48 show no topic chip at all.
- What this tells us: multi-label is one line of code away, but with substring keywords it would raise false alarms sharply. The keyword list has to become whole-word rules first.

## 3. Proposed V1 design (bounded)

**Principle: a watch is a normalized phrase, matched with whole-word phrase matching against both the extracted field and the item's own text. No fuzzy matching decides an alert.** Trigram similarity only suggests merges to a person.

### Payees
1. `payee_normal_form(raw)` in a new pure module (e.g. `src/docket/analysis/entity_names.py`): ASCII fold, lower, `&` → `and`, drop leading "the", drop parenthetical (keep as alias), split on d/b/a (both sides become aliases), drop city-state tail, drop legal suffix tokens (inc, llc, lp, llp, co, company, corp, corporation, ltd), strip punctuation. The prototype is 25 lines.
2. Tables:
   - `entities(id, municipality_id, display_name, normal_form UNIQUE per city, first_seen, last_seen, mention_count)`
   - `entity_aliases(entity_id, alias_normal_form, source: rule|acronym|dba|operator)`
   - `item_entities(agenda_item_id, entity_id, source: field|text, matched_text)`
3. Build **from the trailing 24 months and forward only**, at ingest and by one backfill pass. Nothing from the 2008 to 2023 archive. An entity row is created from the counterparty field only, never from free text.
4. Merge queue: after each ingest, list pairs with `similarity(normal_form) >= 0.5` or token-containment, **only where either side has 2 or more mentions**; an operator accepts (adds an alias) or rejects (stored so it is not asked again). Nothing merges on its own. Expected load from this sample: about 3 to 8 pairs per six weeks.
5. Watch creation: the reader types; autocomplete over `entities` by trigram; they pick an entity (watch = entity id, so later aliases apply) or keep free text (watch = normal form of what they typed).
6. Match at ingest: an item matches when the entity's normal form or any alias appears as a whole-word token phrase in (a) the normalized counterparty, or (b) normalized `title + description`. Guard: a form of one token shorter than 5 letters, or a common word, matches the field only.
7. The alert line says which it was: "named as the counterparty" or "named in the agenda text", linked to the source.

### Streets
1. `street_key(name)` + `find_addresses(text)`: ordinal words and suffixes to numbers, suffix table, directionals kept in the key, lettered avenues, named-street aliases, house number kept apart.
2. Table `item_addresses(agenda_item_id, house_number int null, house_number_to int null, street_key, source: field|text, raw)`, filled at ingest from `location.address` **and** from `title + description` by the regex. Index on `(municipality_id, street_key)`.
3. Watch = street key plus optional house-number range ("my block": 1200 to 1299). An address watch is a range of one.
4. Batch lists: run the same regex over the item's full text; if `parcels_affected` or the text says N properties and fewer addresses were found, the item is flagged "list not fully read" and the alert for a street watch is not sent from a guess. That shortfall is a counted number in the replay.

### Topics
1. Store all labels: `agenda_item_topics(agenda_item_id, topic)`; keep `agenda_items.topic` as the primary.
2. Rewrite the keywords as whole-word patterns and remove the ones that are address words ("street", "road", "park" as bare substrings); add `action_type` as a second signal (demolition → property; liquor_license → licensing).
3. A topic watch matches any label. Topic watches go in the weekly digest by default, not the morning alert, because their volume is high and their precision is the lowest of the three.

### Left out of V1, and what would pull it in
- Pre-2025 payees and the 2008 ledger. Pulled in by: payee pages or totals needing history.
- Automatic fuzzy merges, parent and subsidiary links, state business-registry lookup. Pulled in by: the replay showing recall under 95% with misses caused by spelling, not by extraction.
- A second model pass to list every party or every address in an item. Pulled in by: replay misses where the field is empty and the text regex also fails (the batch weed lists are the likely first case).
- Parcel-number watches, geocoding, "within 500 feet". Pulled in by: the district lookup work, which needs geocoding anyway.
- Attachments (the weed lists' PDFs). Pulled in by: the "list not fully read" count being more than a few a month.

### Size (estimate, not measured on the database)
Sample rate: about 70 items a council meeting, 36% with a counterparty, about 0.9 new forms per mention. For Birmingham, about 3,500 council items a year → about 1,250 payee mentions, about 1,000 entity rows a year, about 2,000 for the 24-month build. `item_addresses`: about 2,500 to 6,000 rows a year. `agenda_item_topics`: about 4,500 a year. With indexes, **under 5 MB for the first build and under 3 MB a year per city**. Against about 450 MB used of 1 GB this is not the constraint.

## 4. How the hidden replay set should be labelled

- **Who:** someone who did not write the matcher and does not see its output. Labels live outside the repository.
- **From what:** the city's own agenda PDFs and minutes for the 12 months, not docket.pub's pages or extracted fields. Otherwise the test only measures agreement with the extractor.
- **How many:** about 60 watches: 20 payees, 20 streets or addresses, 10 topics, 5 members, 5 neighborhoods. Choose them by rule, not by taste: half drawn at random from names that occur, a quarter known hard cases (variant spellings, d/b/a, lettered avenues, a street with N and S halves), and a quarter **watches that should never fire** or have a near-twin (Smithfield Phase II against Phase VII; 24th Street South against 24th Street SW). With 60 watches, expect a few hundred true mentions; each 1% of recall is then 2 to 4 items, so report counts, not only percentages.
- **What counts as a true mention:** the entity is a party to the action (payee, applicant, grantee, owner, other side of a settlement), or the street is the location acted on. A vendor's mailing address (`Southeastern Sealcoating, Inc., 1330 Adamsville Industrial Parkway`) is **not** a mention of that street; decide this before labelling and write it down. A mention only inside an attachment is labelled separately ("attachment only") and reported as its own line, since V1 does not read attachments.
- **Recall** = true mentions alerted / true mentions. **False alarms** = alerts that are not true mentions / alerts sent. Report per watch type; a blended number would let streets hide topics.
- Count an item once when a cancelled meeting's agenda is re-posted (`D59`).
- Run the replay in publication order with the entity table built only from what had been published by then, so aliases learned later do not leak backward.

## 5. Not done
- No sample before Nov 17 2026, no committee meetings, no Mobile.
- Raw agenda text never seen; no measurement of text-only payee mentions.
- The last 22 of the 108 item pages are saved but not in the numbers (analysis not re-run).
- Item 70444 (the one normalized payee false alarm) not opened.
- True second-topic share not hand-labelled.
- No table size measured on the database; estimates only.

