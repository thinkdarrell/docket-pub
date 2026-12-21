# **Tracking Birmingham City Council Legislation End-to-End on docket.pub**

Birmingham's Granicus portal (bhamal.granicus.com) runs Granicus MediaManager/ViewPublisher rather than a public Legistar or Peak legislative-management backend, and neither data.birminghamal.gov nor docket.pub's adapter exposes any hidden cross-meeting matter ID inside Granicus  
1  
. Every Granicus chapter ID (meta\_id) and upcoming event-\<id\> key is scoped to one meeting  
1  
. Even without a city-supplied primary key, reliable start-to-finish tracking—and closing debt entry D87(a) so readers get accurate timelines, "failed, 3–6" holdovers stop reading as defeats, and "new late night ordinance" reaches item 58874—is achievable using documents the city already publishes combined with a strict, auditable strong-inference engine  
5  
.  
Three empirical findings change the engineering path for docket.pub. First, **Granicus already hosts the uncut text that MediaPlayer truncates, and truncation is less destructive than assumed**: archived clips carry AgendaViewer PDFs (confirmed born-digital with a clean text layer across tested 2026 meetings) and 129–194-page official MinutesViewer appendices containing full ordinance text and enacted ordinance/resolution numbers  
3  
. Even inside currently stored 254–256-character titles from the birmingham-coming-up.md hearing fixtures, **13 of 15 (86.7%) truncated items retain a structural anchor** (12 of 15 if excluding a weed property count), including every truncated zoning map amendment  
9  
. Second, **upstream committee and planning PDFs already publish explicit lineage chains**: Birmingham's standing committee minutes (already stored in committee\_documents and committee\_items under migration 045, though unlinked to agenda\_items) and uningested Department of Planning, Engineering, and Permits (PEP) PDFs on assets.birminghamal.gov and gisweb.birminghamal.gov print exact Zoning Advisory Committee (ZAC) dates, Planning Commission actions, and Jefferson County parcel IDs that canonicalize cleanly across three incompatible city formats  
10  
. Third, **a five-tier deterministic and strong-inference cascade backed by a relational fingerprint schema resolves all five core Birmingham failure modes**—separating near-identical sibling ordinances via municipal code sections, bridging informal committee titles within 21-day committee-scoped windows, and linking May 5 (58824) to May 12 (58874) via converging statutory, spoken, and enacted-number signals—while consuming an estimated **122.4 MB (11.9%)** of Railway's 1 GB PostgreSQL volume versus **\~703.1 MB (\~69%)** for pgvector(1536) embeddings  
6  
.  
Two hard record boundaries remain under docs/PRINCIPLES.md ("Source or silence")  
14  
. Birmingham's online Municode General Code is codified only through Ordinance No. 20-107 (enacted June 29, 2020; Supplement No. 3\) and blocks automated readers  
6  
, and no city platform publishes a structured mayoral signature log or machine-readable legal-notice feed from *The Alabama Messenger*  
6  
. Post-vote mayoral review and newspaper publication can only be marked positive when a later official record confirms enactment or recall (such as December 15 Item 4 citing "Ordinance No. 26-153" for the December 8 short-term rental ordinance)  
7  
; otherwise, those stops must stay explicitly labeled as unrecorded alongside the statutory 10-day mayoral window under Ala. Code § 45-37A-52.64  
6  
.

## **Forensic Audit of Birmingham's Primary and Secondary Sources**

Under Birmingham General Code Title 2, Chapter 2, Article A (§§ 2-2-1 to 2-2-18), the Mayor-Council Act (Ala. Code § 45-37A-52.64), and the Birmingham Zoning Ordinance (Title 1, Chapter 9, Article II), an ordinance or resolution travels through up to seven procedural stops—submission by Wednesday 5:00 p.m., upstream planning and standing-committee review, council agenda placement (with consent and public-hearing side routes), first reading (requiring unanimous consent of members present for same-day passage of permanent-operation P measures), optional holdover to second reading, final passage, and post-vote mayoral review (48-hour transmittal, 10-day veto window where silence equals approval, 6-of-9 override) followed by newspaper publication  
6  
. Because Birmingham distributes these stops across six disconnected publishing surfaces with asymmetric identifier lifecycles, no single scrape captures the full chain.  
![][image1]  
Mapping each source surface against what docket.pub already ingests highlights where real cross-meeting identifiers live today and where specific gaps require recovery or honest silence.

| Source Surface | Host / Access Pattern | Observed Coverage | Cross-Meeting Signals Supplied | Current docket.pub Status | Key Constraints & Caveats |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Granicus MediaPlayer Index Points | bhamal.granicus.com/MediaPlayer.php?view\_id=2\&clip\_id=\<id\> | 2008–present (2023 absent on Granicus; backfilled via manifest) 1 | Video cue timestamps, per-clip meta\_id, position item\_number 1 | Ingested for archived clips (\#archive) 1 | Truncates titles at **254–256 chars**; stores description \= NULL; drops trailing case IDs and (Recommended by ...) 3 |
| Granicus AgendaViewer PDFs | bhamal.granicus.com/AgendaViewer.php?view\_id=2\&clip\_id=\<id\> (and event\_id=\<id\>); mirrored on s3fs-public 3 | Tested 2026 agendas born-digital with clean text layer; older archive coverage unmeasured 8 | **Uncut full captions**, P/(ph)/CONSENT(ph) margin tags, section headers, ZAC/SUB/EEN/NOP, code sections, Held Over notes, (Recommended by ...) 6 | Parsed **only** for upcoming event- rows; archived clips skip their stored agenda\_url PDF 3 | Current agenda\_parser.py bleeds P, (ph), and section headings onto item N-1 6 |
| Granicus MinutesViewer PDFs & HTML | bhamal.granicus.com/MinutesViewer.php?view\_id=2\&clip\_id=\<id\> 3 | 2017–present (HTML observed for clips 1793–1962, Sep 2024–Mar 2026; PDFs otherwise) 27 | **Official Ord./Res. numbers**, verbatim captions, full resolution appendix (129–194 pp. in 4 of 5 Sep 2026 tests), named roll calls, mover/seconder, holdover declarations, post-signature withdrawals 8 | Parsed for votes only (PDF fetcher skips HTML); appendix text and holdover declarations unused 3 | Adopted **\~10 weeks late**; occasional incomplete appendices (Sept 1, 2026 ended at cover sheet) and clerical errors 8 |
| Council Standing Committee Pages | birminghamal.gov/.../council-committees-2025-2027/\<slug\> \-\> s3fs-public PDFs 12 | Dec 2025–present (196–199 PDFs surveyed Nov 12–13, 2026 across 8 committees) 5 | Committee items, Action Taken, mover/seconder, exact ZAC IDs, **upstream ZAC & Planning Commission dates**, funding sources, dollar amounts 6 | Ingested in committee\_documents & committee\_items (migration 045); **unlinked** to agenda\_items (D134) 1 | Pre-Dec 2025 PDFs 404 on old birminghamalcitycouncil.org (Wayback: 198 for 2022, 138 for 2023, 98 for 2024, only 10 for 2025); D143/D144 parser gaps 5 |
| PEP Upstream Archive (ZAC / BPC / SUB / DRC) | assets.birminghamal.gov/s3fs-public/ (2025–2026) & gisweb.birminghamal.gov/PEPPublicMeetings/ (2019–2024) 31 | 2019–2026 (2025–2026 ZAC/BPC PDFs actively published) 33 | ZAC/SUB case IDs, **16/18-digit Parcel PINs**, addresses, neighborhoods, applicants, Q-conditions, named ZAC roll-call votes 32 | **Not ingested** (ZAC stops currently show "not in the record" on journeys) 6 | Irregular S3 filenames (6-2-26 ZAC Agenda.pdf, ZAC Minutes 3-17-26.pdf, PEPMTG\_PCMIN\_11052025.pdf) require index-page discovery 32 |
| Whisper Transcripts & Search Cards | transcript\_segments \+ agenda\_item\_search\_cards (migration 041) 36 | Transcribed Birmingham council clips (post-events stage) 36 | Spoken refers\_to sentences ("acted on the previous week"), spoken identifiers (26-50), everyday aliases ("late night establishment rules"), ASR name variants 7 | Built and stored; refers\_to currently unused by any reader (D87(a)) 5 | Requires closing D91 (guarding card identifiers against agenda/transcript before trusting them for merges) 5 |
| Council Communications (Medium & Podcast) | medium.com/@bhamcitycouncil & birminghamal.gov/.../motion-to-adjourn-podcast 38 | 2026 weekly recaps (43 podcast episodes as of Dec 10, 2026\) 39 | Plain-language recaps tied to exact ITEM N numbers and cross-meeting context (e.g., May 12 ITEM 31 Felder rescission; ITEM 32 referencing Apr 28 delay) 39 | **Not ingested** | Secondary editorial summaries, never primary legal proof; occasional date typos (e.g., "6.9.19" published June 10, 2026\) 39 |
| Accela Citizen Access Portal | aca-prod.accela.com/BIRMINGHAM/ (public search without login) 42 | Active permitting & enforcement DB 42 | Special Use Permits (required for liquor/dance licenses), demolitions, condemnations, EEN/NOP enforcement records 42 | **Not ingested** | Legacy ASP.NET WebForms; best suited for on-demand link-outs or targeted lookups rather than bulk scraping 42 |
| Municode & Legal Newspapers | library.municode.com/al/birmingham/ & *Alabama Messenger* / *Western Star* 15 | Municode stalled at **June 29, 2020** (Ord. 20-107); newspapers partial 15 | Statutory effective dates upon publication (Ala. Code § 11-45-8; Zoning Ord. Art. II § 6\) 6 | Static manually saved snapshots for rules explainer only 6 | Municode blocks bots and is 6+ years stale; *Alabama Messenger* lacks a complete structured online feed 6 |

### **Critical Discovery: Granicus Already Hosts the Uncut Text That MediaPlayer Truncates**

Inspection of src/docket/adapters/granicus.py explains why Birmingham titles stored before May 2026—and isolated later meetings such as meeting 2624 on October 20, 2026—are cut at 255 or 256 characters with description \= NULL  
3  
. When docket.pub ingests an **upcoming meeting (**event-\<id\>**)** before a recording exists, \_fetch\_agenda\_items\_from\_pdf() downloads AgendaViewer.php?view\_id=2\&event\_id=\<id\> and stores the uncut caption and body; once recorded, ingest upgrades the meeting row in place and only backfills video cue timestamps, preserving the full text  
3  
. When docket.pub ingests an **already archived clip (**\<clip\_id\>**)**, however, fetch\_agenda\_items() bypasses the agenda PDF completely and scrapes MediaPlayer.php div.index-point chapters—where Granicus hard-truncates captions at 255–256 characters  
3  
.  
Yet \_parse\_archive\_row() *already stores* agenda\_url \= AgendaViewer.php?view\_id=2\&clip\_id=\<clip\_id\> on archived clips whenever Granicus posts an Agenda link  
3  
, and the city mirrors identical agenda PDFs on s3fs-public (BIRMINGHAM%20CITY%20COUNCIL%20MEETING%20AGENDA,%20\<Date\>.pdf)  
21  
. In addition, bhamal.granicus.com serves both view\_id=2 (used by docket.pub) and view\_id=6 (linked officially from data.birminghamal.gov)  
46  
—making a quick spike comparison between view\_id=2 and view\_id=6 (and checking ViewPublisherRSS.php  
48  
) worthwhile to confirm no meetings or PDFs are missed. Re-parsing the stored agenda\_url PDFs for 2024–2026 archived council clips (\~150 meetings at a 1-second polite delay, taking under three minutes from a laptop) immediately restores uncut titles, end-of-sentence ZAC/SUB IDs, EEN/NOP case numbers, and (Recommended by ...) lines directly from primary city documents  
6  
.  
A second untapped recovery channel sits inside Granicus's **official minutes** (MinutesViewer.php?view\_id=2\&clip\_id=\<clip\_id\>). In docket.pub's December 18, 2026 audit of five September 2026 meetings, four of the five minutes PDFs (129 to 194 pages each) carried an appendix printing the full text of nearly every resolution and ordinance, repeating agenda captions nearly word-for-word, and binding each adopted item to its newly assigned official **Ordinance Number** (26-50, 26-61, 26-102, 26-153) or **Resolution Number** (1487-26, 1892-26)  
8  
. One operational subtlety found in the workspace's own download\_html\_minutes.sh script (March 2026\) warrants checking during the spike: for clips 1793–1962 (September 2024 through March 2026), Granicus served minutes as HTML rather than PDFs  
27  
. Because GranicusAdapter.fetch\_votes() calls download\_minutes\_pdf(), verifying whether those 2024–2026 clips now serve PDFs or still require an HTML parser branch ensures historical enacted ordinance numbers are not silently skipped  
3  
. Although official minutes arrive roughly ten weeks after a meeting  
8  
, harvesting their (enacted\_number, caption) pairs during the adoption sweep is the most reliable way to close long-range historical chains—such as tying 2026 weed-abatement liens back to "Resolution No. 218-24, adopted February 13, 2024"  
52  
.

### **Upstream Goldmine: Committee Minutes and PEP Archives Already Chain Earlier Stops**

Even before adding a new scraper, docket.pub already ingests an overlooked upstream provenance source inside committee\_items.body from Birmingham's Planning and Zoning Committee minutes (stored via migration 045)  
11  
. Across real 2025–2026 P\&Z minutes (December 9, 2025, January 13, 2026, March 24, 2026, May 12, 2026), committee staff print upstream review dates and historical case links directly inside each item block  
11  
. For example, ZAC2025-00016 (1700 31st Ave N, Acipco-Finley) explicitly records "Case Z-40-89", "Recommended by the Zoning Advisory Committee on July 15, 2025", and a prior "Planning & Zoning Committee on October 8, 2025" continuance  
11  
; Framework Plan rezonings ZAC2025-00011 and ZAC2025-00015 record both exact Birmingham Planning Commission dates (June 25, 2025 and July 16, 2025) and earlier P\&Z dates (August 13, 2025)  
11  
; and ZAC2026-00001 (the Data Center Ordinance) records the Planning Commission's amendment, P\&Z's March 24, 2026 setback modification (1,320 ft to 1,000 ft from BRT stations), and target hearing dates (March 31 / April 28, 2026)  
55  
.  
Ingesting PEP's own **2025–2026 ZAC and Planning Commission PDFs** from s3fs-public (such as ZAC Minutes 3-17-26.pdf, ZAC Minutes 2-3-26\_0.pdf, 6-2-26 ZAC Agenda.pdf, and PEPMTG\_PCMIN\_11052025.pdf) fills the remaining "not in the record" ZAC stop on zoning timelines  
6  
. Those minutes supply named ZAC roll-call votes (such as ZAC2026-00003 failing 2–2 on March 17, 2026), exact Q-conditions, applicants, owners, and 16-digit parcel IDs, while gisweb.birminghamal.gov/PEPPublicMeetings/ preserves the 2019–2024 historical archive of ZAC, Subdivision Committee (SC), Planning Commission (BPC), and Design Review Committee (DRC) packets  
31  
.  
Benchmarking against third-party Birmingham trackers confirms that docket.pub's combination of official PDFs, committee minutes, and transcripts is uniquely positioned. *Alabama Record* (alabamarecord.org) groups rezoning appearances under ZAC pages (such as ZAC2026-08017 for DC BLOX), but relies solely on city recordings, lacks committee minutes, and double-logs consecutive sessions (Nov 23 and Nov 24, 2026)  
59  
. *OpenPublica* cross-checks agendas, minutes, and transcripts to surface enacted ordinance numbers and withdrawals per meeting, but builds no cross-meeting matter graph  
51  
. *TP on the Record* demonstrates one technique worth adopting natively inside docket.pub's Whisper card stage: capturing spoken upstream committee dates announced by staff presenters on the council floor (such as Planner Roger Lowe stating that "SUB 2026-000070" passed Subdivision Committee on September 9, 2026, and Community Development on October 5, 2026\)  
61  
.

## **Anatomy of Birmingham's Identifiers, Truncation Realities, and Linking Traps**

A practical lineage engine must be built around what actually appears inside Birmingham's stored text rather than idealized municipal conventions. Running deterministic identifier extractors and boilerplate prefix measurements across the **25 production hearing fixtures** in birmingham-coming-up.md (15 truncated at 254–256 characters and 10 full-length titles) alongside real 2026 council and committee PDFs establishes four core engineering constraints  
9  
. Because those 15 truncated items are a hearing-specific fixture set rather than a random sample of all 58,437 rows (measured on production November 12, 2026  
6  
), the exact citywide survival rate must be re-measured in the D87(a) spike; however, the structural failure modes they expose are deterministic and apply across the archive.  
![][image2]

### **Truncation Destroys Trailing Text-Amendment IDs, Not Zoning Map Amendments**

Across the 15 truncated hearing fixtures, 13 (86.7%) preserve at least one structural anchor—or 12 (80.0%) when excluding item 4412's weed property count, which is safe only inside a same-date hearing check  
9  
. In standard Birmingham zoning map amendments (An Ordinance "TO AMEND THE ZONING DISTRICT MAP OF THE CITY OF BIRMINGHAM" (Case No. ZACYYYY-NNNNN)), the ZAC case number sits at **characters 169–194** (or ending at character 256 when preceded by a \[CHANGE HEARING DATE...\] tag, as in item 2116), so all four truncated map-amendment fixtures (1680, 1681, 2116, 4425) plus text amendment 58869 (ZAC2026-00001) retain complete case numbers  
10  
. Truncation *does* destroy case numbers on verbose zoning repeals (item 63108 places ZAC2026-08010 at characters 344–357), right-of-way vacations (where SUBYYYY-NNNNN sits at the end), and pre-May 2026 weed declarations (where "providing for a public hearing" falls past character 256, leaving 269 "noxious" items since 2025 unmatched by hearings.py)  
9  
. Yet even under truncation, right-of-way vacations keep exact square footage and bounding street corridors (36,000 sq ft vs. 1,185 sq ft on items 1152/1153), and show-cause hearings keep business names and Birmingham addresses (2417 Avenue C, 4400 7th Avenue North)  
9  
. Only 2 of the 15 cut fixtures (746, a data center moratorium; 3131, a generic Ord. 15-133 text amendment) lose every unique identifier—and both recover cleanly from their AgendaViewer PDFs  
10  
.

### **Three Incompatible Jefferson County Parcel Formats Canonicalize to One Super-Key**

Birmingham's departments print the exact same parcel in three mutually incompatible formats across ZAC packets, council nuisance items, and special-assessment resolutions  
10  
. Normalizing all three to Jefferson County's hyphenated tax-map form MM-SS-Q-BB-PP.SSS (2-digit township/map, 2-digit section, 1-digit quarter where 1=NE, 2=NW, 3=SW, 4=SE, 2-digit block, 2-digit parcel, and 3-digit sub-parcel  
10  
) unlocks deterministic cross-agency joins between ZAC, PEP enforcement, and council liens. Case IDs similarly require zero-pad and whitespace normalization via (PREFIX)(YEAR)-(INT) because agendas print SUB2026-00070 while spoken transcripts render SUB 2026-000070 (both normalizing to SUB2026-70)  
10  
.

| City Source Format | Where Observed | Raw Example | Canonical Super-Key | Normalization Rule |
| :---- | :---- | :---- | :---- | :---- |
| Hyphenated Tax Map (+ RR suffix) | Council Weed (EEN), Demolition, & Lien Agendas 23 | 29-17-04-17-10.003RR | 29-17-4-17-10.003 | Strip trailing RR/R; strip leading zero on quarter section (04 \-\> 4) 10 |
| 16-Digit Compact Numeric | 2025–2026 ZAC Agendas & Minutes 32 | 2900182002061000 (Sec 18, Q2) | 29-18-2-02-61.000 | Slice MM(2) \+ SSSS(4) \+ Q(1) \+ BBB(3) \+ PPP(3) \+ SSS(3) and drop padding zeros 10 |
| 18-Digit County-Prefixed Numeric | NOP Inoperable Vehicles, Lien Removals, & 2021 ZACs 21 | 012900104018003000 | 29-10-4-18-03.000 | Strip statewide Jefferson County prefix 01 63 , then slice as 16-digit compact 10 |
| Padded / Spaced Case Numbers | Agendas, Committee Minutes, & Transcripts 61 | SUB 2026-000070 | SUB2026-70 | Uppercase, collapse whitespace, parse integer suffix (int(seq)) 10 |

### **Four Lethal Linking Traps That Require Explicit Hard Vetoes**

Because standard Birmingham captions share 37 to 319 normalized alphanumeric characters of identical opening text  
10  
, any fuzzy or prefix-based linker will generate high-impact false merges unless guarded by four explicit hard vetoes.

| Linking Trap | Concrete Production Example | Why Naive Linking Fails | Mandatory Hard-Veto Guardrail |
| :---- | :---- | :---- | :---- |
| Sibling Ordinances \+ Floor Amendments | Parking Fines Title 8, Ch. 3, Sec. 10 (58893 \-\> 58990 \-\> 59026) vs. sibling Sec. 8 (58894 \-\> 59025) 6 | May 19 was withdrawn (no Held Over note on May 26); on June 2 *both* siblings share "Held Over from 5/26/2026 to 6/2/2026" while 59026 gained an "as amended" title clause 6 | Extract CODE:8-3-10 vs. CODE:8-3-8; **hard-veto** any merge where two items cite conflicting code sections; use asymmetric token containment rather than symmetric Jaccard 10 |
| Framework-Ordinance Collapse | Ordinance No. 15-133 (entire Zoning Ordinance) & Ordinance No. 97-183 (Business License Schedule) 9 | Appears across hundreds of unrelated zoning text amendments and license-schedule updates 18 | Tag every instrument number with a role (enacted\_as, amends\_or\_recalls, base\_code\_framework); block base\_code\_framework from standalone linking without a paired ZAC, code section, or NAICS schedule 10 |
| Weed-Lot Property-Count Collision | item 63109 (Dec 8 hearing, 136 properties) vs. item 63166 (Dec 15 hearing, 136 properties) 9 | hearings.py's weeds:136 key works only because public\_hearings scopes uniqueness by hearing\_date; across meetings, two unrelated batches share the identical count 10 | **Never** link weed items across meetings by property count; link Stage 1 \-\> Stage 2 by EEN set Jaccard overlap / Parcel PIN overlap \+ hearing date, and Stage 2 \-\> Stage 3/4 by prior Resolution No. 10 |
| Ghost event- Rows & Intra-Meeting Doubles | Meeting 2613 (event-2713, Oct 26, mislabelled committee, D137) repeats Oct 13 (62832 copies 62781; 62881 copies 62830); intra-meeting doubles 3626–3629 5 | Unrecorded leftover event- rows masquerade as a second appearance of an already-voted item 6 | Pre-pass quarantine: any unrecorded event- row whose item-title overlap with a recorded council meeting exceeds 70% is tagged duplicate\_copy and excluded as a new timeline stop 6 |

### **Legislative Taxonomy and Per-Class Fingerprints**

Because each class of Birmingham business follows a distinct statutory path and exposes different durable keys, the fingerprint extractor should classify every item first and apply class-specific matchers and vetoes.

| Legislative Class | Typical Lifecycle Stops | Primary Deterministic Fingerprints | Secondary / Strong-Inference Anchors | Class-Specific Veto Rule |
| :---- | :---- | :---- | :---- | :---- |
| Zoning Map Amendments | ZAC \-\> P\&Z Committee \-\> Hearing Set (1st Rdg) \-\> Hearing & Vote (2nd Rdg) 6 | ZACYYYY-N (chars 169–194 in standard captions); Canonical Parcel PIN (MM-SS-Q-BB-PP.SSS) 10 | Street address \+ zone transition (D-3 \-\> C-1) \+ applicant/owner \+ hearing target date 23 | Different ZAC IDs or different Parcel PINs never merge 10 |
| Zoning Text Amendments & Moratoria | Planning Comm./ZAC \-\> P\&Z \-\> Hearing Set \-\> Delay/Reset \-\> Vote 39 | ZACYYYY-N (often past char 256; needs Agenda PDF); Zoning Title/Chapter/Article/Section 10 | Hearing target date \+ subject keywords (data centers, density bonus) 8 | Ignore bare Ord. 15-133 10 |
| General Code Ordinances (P) | Standing Committee \-\> 1st Reading (Withdrawn/Held Over) \-\> 2nd Reading \-\> Recall/Follow-Up 6 | Municipal Code Section (CODE:8-3-10, CODE:12-23, CODE:12-10-46); Enacted Ord. No. YY-NN 13 | Held Over from \<Date\> temporal filter; Named Statute (Kelvyn Felder); Search-card refers\_to; NAICS schedule (213B/213D) 7 | Conflicting CODE: sections hard-veto merge; ignore bare Ord. 97-183 10 |
| Right-of-Way Vacations & Street Closures | Subdivision Comm. \-\> Community Dev. Comm. \-\> Hearing Set \-\> Hearing & Vote 52 | SUBYYYY-N (zero-pad normalized); Exact square footage (23,277 sq ft) \+ bounding street corridor 9 | Hearing target date \+ applicant/owner (Marx Management, McWane) \+ amended Res. No. 9 | Different square footage on same day (36,000 vs 1,185) hard-vetos merge 9 |
| Liquor & Hemp Licenses (CONSENT(ph)) | Accela Special Use \-\> Public Safety Comm. \-\> Council Public Hearing & Vote 6 | Exact Business/Applicant (Greenawalt Hospitality, Surf & Turf) \+ Normalized Street Address \+ License Type 6 | Public Safety committee date within 1–28 days before council hearing 6 | Same street (5017 vs 5117 Richard Arrington Jr Blvd N) must match exact street number 69 |
| Contracts, Grants & Bid Awards | Budget & Finance / Econ. Dev. \-\> Council Consent or Regular \-\> 1st/2nd Amendments 6 | Bid/RFP Number (bid \#26-27); G/L Account (001-01004240-542001, FIN039RM) \+ Counterparty; Prior Agreement Date 18 | Counterparty \+ exact original dollar ceiling (\$1,050,240.44 \-\> \$1,080,839.97 Huffman Ball Park) 23 | Recurring vendors (APAC-Alabama, Johnson Controls) require G/L code, project name, or amendment wording 72 |
| Weed Abatement (4-Stage Lifecycle) | Declaration (EEN \+ hearing set) \-\> Abatement Hearing \-\> Special Assessment Lien \-\> Lien Removal 23 | EENYYYY-N set Jaccard overlap (≥ 0.60); Canonical Parcel PINs; Prior Resolution No. NNN-YY \+ adoption date 10 | Exact scheduled hearing date linking declaration to abatement hearing 9 | **Never** match across meetings by property count 10 |
| Inoperable Vehicles & Demolitions | PEP Enforcement \-\> Council CONSENT(ph) Abatement \-\> Special Assessment Lien 21 | NOPYYYY-N case number; 17-char Vehicle VIN; Canonical Parcel PIN \+ Street Address 10 | Exact parcel \+ address for demolition assessment (976 Edwards Lake Road, \$13,043.88) 23 | Multiple vehicles at one address (NOP2026-00248..00254 at 333 16th Ave SW) require NOP ID or VIN 21 |
| Boards, Commissions & Budget | Committee/Mayor Nomination \-\> Vote (or Budget Hearing \-\> Adoption \-\> Amendments) 6 | Board Name \+ Term Expiration (Feb 3, 2029); Fiscal Year (FY 2026-2027) \+ Fund Name 18 | Committee recommender (Planning & Zoning \-\> Planning Commission) 23 | Do not collapse unrelated FY27 budget amendments into a single matter 18 |

## **The Five-Tier Linking Cascade and Strong-Inference Engine**

To satisfy both Source or silence and high recall across imperfect records, the linker runs as a **deterministic, explainable five-tier cascade**—strongest evidence first—recording tier, match\_method, confidence, and evidence\_json on every edge, with zero runtime LLM matching  
6  
.

| Tier | Method Family | Scope & Time Window | Confidence Band | Policy & Reader Provenance |
| :---- | :---- | :---- | :---- | :---- |
| **Tier 1** | Normalized Case/Enforcement IDs (ZAC/SUB/NOP/EEN Jaccard ≥ 0.60), Enacted Instrument Back-Links (Ord./Res. excluding base codes), and Constrained Held Over Pointers | Cross-table (agenda\_items, committee\_items, PEP); unbounded for exact IDs / exact date for Held Over | 0.96–1.00 | **Auto-link**; displayed as official record lineage |
| **Tier 2** | Specific Municipal Code Sections (CODE:8-3-10, CODE:12-23), Scheduled Hearing \-\> Hearing-Day Action Bridge, and Contract/Bid Amendment Anchors | ≤ 90 days (code sections); H to H+14d (hearings); ≤ 365 days (contracts) | 0.90–0.96 | **Auto-link**; displayed with matched statutory, hearing, or contract anchor |
| **Tier 3** | Spoken Cross-Meeting Inference via existing agenda\_item\_search\_cards (refers\_to temporal resolution \+ verified names/identifiers \+ margin gate) | Target date parsed from refers\_to (\-7d, \-14d, explicit date) or \[-35d, \-1d\] | 0.85–0.93 | **Auto-link** when margin gate passes (≥ 1.5× runner-up); labelled "Linked via meeting transcript" |
| **Tier 4** | Committee-Scoped Strong Inference (committee\_items \<-\> agenda\_items narrowed by council (Recommended by \<Committee\>) tag) | \[council\_date \- 45d, \-1d\] (preferring 1–21d per Code § 2-2-15(c)) | 0.92–0.98 (exact anchor) / 0.78–0.88 (informal title) | Auto-link exact anchors & high-margin informal titles (≥ 0.85); 0.72–0.84 to review; labelled "Inferred committee link" when informal |
| **Tier 5** | Boilerplate-Stripped Lexical & Trigram Fallback (pg\_trgm ≥ 0.72 or containment ≥ 0.80 \+ rank margin \+ zero veto conflicts) | ≤ 35 days, same matter\_kind | 0.75–0.85 | **Review queue** below 0.85; always labelled "Matched by title similarity" where shown 6 |

**Tier 1 (Explicit City Pointers and Exact Instrument IDs)** forms the deterministic backbone. Exact matches on normalized ZAC, SUB, and NOP IDs (or EEN set Jaccard overlap ≥ 0.60) chain zoning cases like ZAC2026-08007 (P\&Z Committee \-\> September 15 Hearing Set \-\> October 13 Final Vote) and ZAC2026-00001 (March 24 P\&Z \-\> May 12 Hearing Set \-\> June 9 Adoption) without touching text similarity  
6  
. Enacted instrument back-links fire whenever an item cites a specific Ordinance No. YY-NN or Resolution No. NNN-YY beside a linking verb (recall, rescind, amend, repeal, as declared by, as defined in), joining backward to prior items whose official minutes vote stores votes.resolution\_number \= \<num\> (or whose D91\-verified search card holds that ID) while filtering out base framework codes (15-133, 97-183)  
5  
. This deterministically bridges item 58874 (May 12 recall of Ord. 26-50) to item 58824 once May 5 minutes arrive, bridges March 24 weed liens back to Res. 218-24 and Res. 20-25, and bridges December 15 Item 4 (business license tax schedules) to December 8's Short-Term Rental ordinance (Ord. 26-153)  
7  
. Finally, "Held Over from \<D1\> to \<D2\>" is never treated as a bare 1:1 link because sibling ordinances share the exact same date; instead, \<D1\> acts as a strict temporal filter restricting candidates to meeting \<D1\> (prioritizing held\_over, \[First Reading\], P, or tabled items), disambiguated by code section or asymmetric token containment \|A ∩ B\| / min(\|A\|, \|B\|) ≥ 0.70 so "as amended" title additions never break the match  
10  
.  
**Tier 2 (Statutory, Physical, and Financial Identity Anchors)** closes the multi-week gaps where neither a Held Over pointer nor an enacted ordinance number exists yet. Matching specific municipal code sections (Title X, Chapter Y, Section Z or newly adopted chapters like Title 12, Chapter 23) within 90 days deterministically chains withdrawn May 19 item 58893 to re-introduced May 26 item 58990 (CODE:8-3-10) while vetoing sibling 58894 (CODE:8-3-8)  
6  
. Extending public\_hearings (migration 047) forward links hearing-setting resolutions for date H to (ph) / \[Second Reading\] items on H (through H \+ 14d for postponements) via ZAC/SUB, Canonical Parcel PIN, exact right-of-way square footage \+ street corridor, or address \+ business name  
6  
. For contracts and grants, Bid/RFP numbers (bid \#26-27), G/L funding codes \+ counterparty, or Counterparty \+ original agreement date/dollar ceiling (Huffman Recreation Board \+ \$1,050,240.44; Smithfield Phase II, LP \+ February 18, 2026) link original awards to First and Second Amendments across up to 365 days  
18  
.  
**Tier 3 (Spoken Cross-Meeting Inference via Existing Search Cards)** turns agenda\_item\_search\_cards (migration 041) into a zero-additional-token linker  
36  
. Whenever a card holds a non-null refers\_to.text, a deterministic temporal parser converts relative or explicit date cues ("last week" / "previous week" \-\> meeting\_date \- 7d; "two weeks ago" \-\> \-14d; "April 28" \-\> 2026-04-28; fallback \[-35d, \-1d\]), then scores candidates in those target meetings by overlap on card.names \+ ASR variants (e.g., Kelvyn Felder / Kelvin Felder), D91\-verified card.identifiers, and search\_b aliases  
5  
. Applying vote\_matcher.py's rank-margin safeguard (best \>= 0.40 and best \>= 1.5 \* second\_best, with zero Tier 1/2 veto conflicts) produces high-precision links with the exact spoken refers\_to sentence and segment seq preserved in evidence\_json  
7  
.  
**Tier 4 (Committee-Scoped Strong Inference)** connects committee\_items (migration 045) to agenda\_items by exploiting the council agenda's own (Recommended by \<Committee\>) / (NOT Recommended by \<Committee\>) / (No Recommendation by \<Committee\>) attribution  
6  
. Mapping that committee name through committee\_documents.committees\_named() narrows candidates strictly to that committee's forwarding items (recommended, recommended\_consent, recommended\_no\_quorum, no\_recommendation, recommended\_deny) within \[council\_date \- 45d, \-1d\] (preferring 1–21d per General Code § 2-2-15(c)(2) and (5))—typically just 3 to 15 candidate items  
6  
. Within that tiny pool, exact anchors (ZAC, Parcel PIN, address, counterparty \+ dollar amount, or verbatim resolution wording) deterministically solve ZAC2026-08007 (P\&Z), Greenawalt Hospitality / Legion Field (Public Safety), and Friends of Avondale Park / \$4,000 (Budget & Finance)  
6  
. For informal briefing titles—such as Transportation & Infrastructure's May 11, 2026 Item VI ("Parking Reform Update"), whose name never appears in council ordinances 58893/58894—scoring \`committee\_item.name \|  
\| ' ' \| \| committee\_item.bodyagainst the council item's stripped title \+search\_b aliases via significant-word overlap (excluding council surnames and procedural noise), shared fee/numeric/section mentions (parking, fines, administrative fee, citations/tickets), and tight ≤ 21-day committee recency passes the margin gate (top \>= 0.35, top \- second \>= 0.15) cleanly \[cite: 6, 74\]. Because one committee briefing can produce multiple sibling ordinances, matter\_appearancesallows a singlecommittee\_item\_idto attach to multiple siblingmatters\`  
6  
.  
**Tier 5 (Boilerplate-Stripped Lexical and Trigram Fallback)** handles remaining unnumbered resolutions (such as withdrawn-then-reintroduced policy items or legacy cut rows prior to PDF backfill) strictly within a 35-day window and matching matter\_kind. After stripping Birmingham's standard opening templates and trailing parentheticals and enforcing all Tier 1/2 vetoes, items scoring pg\_trgm ≥ 0.72 (or token containment ≥ 0.80) with a clear margin over the second-best candidate are routed to admin review below 0.85 and always labelled "Matched by title similarity" on public pages  
6  
.  
![][image3]

### **Solving the** D87(a) **Headline Search Miss (**new late night ordinance **\-\>** 58874**)**

Look closely at how three converging signals join item 58824 (May 5, 2026\) and item 58874 (May 12, 2026\) even before official minutes arrive. On day zero, both items carry the named statute "Kelvyn Felder" in their stored agenda text (confirmed by pre-card live searches returning 58874 at \#1 and 58824 at \#2  
7  
), while the underlying 2026 amendment text governs Sections 12-10-40 through 12-10-54 / 12-10-46(b) (per the third-party compliance publication Checkpoint  
70  
) so code-section matching fires wherever 12-10-46 appears in the uncut agenda or minutes appendix. On day one after transcription, 58874's Tier 3 search card provides refers\_to: "The ordinance being recalled was acted on by the council the previous week" (\-7d \-\> May 5, meeting 2224), outcome \= 'recalled', and names: Kelvyn Felder Ordinance  
7  
. Once May 5's official minutes (approved July 21, 2026, per OpenPublica  
51  
) record Ordinance No. 26-50, Tier 1B locks the link deterministically.  
Once 58824 and 58874 share a matter\_id, extending agenda\_items\_search\_update() (migration 041) to read matters.propagated\_search\_text—the union of active sibling items' official\_identifiers and verified search\_b aliases/names—and fold it into agenda\_items.search\_vector at **Weight C** solves the search miss with zero pgvector overhead  
37  
. Because Weight C ranks strictly below an item's own Weight A title/headline and Weight B search card, "new late night ordinance" immediately returns 58824 first (direct Weight B match) and 58874 beside it (Weight C matter-propagated match), while "26-50" returns 58874 first and retroactively surfaces 58824  
76  
. Like agenda\_item\_search\_cards, propagated\_search\_text is never displayed to readers, preserving Source or silence  
78  
. On /search, multiple hits sharing a matter\_id can then roll up into a unified **Matter Card** showing the canonical title, current status (Recalled · Ord. 26-50), and compact multi-date timeline (May 5: Passed \-\> May 12: Recalled), while /al/birmingham/items/\<id\>/ renders live cross-meeting timeline pills alongside the four hand-traced journeys already live on /al/birmingham/how-it-works/ (parking-fines, rezoning-huffman-road, liquor-licence-legion-field, and consent-avondale-park)  
6  
.

## **PostgreSQL Schema, Prerequisite Fixes, and the Railway 1 GB Budget**

### **Three Prerequisite Fixes Before Automated Linking**

Running a lineage linker over docket.pub's current tables without repairing three upstream defects will bake known data bugs directly into matter timelines. First, src/docket/analysis/agenda\_parser.py **must stop bleeding markers across item boundaries**: \_ITEM\_MARKER\_RE currently accepts only CONSENT(...) before ITEM N., dumping P, bare (ph), and section headers (CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE, INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS) onto the tail of item N-1, discarding (ph) inside CONSENT(ph), and leaving agenda\_items.section NULL on every row  
6  
. Updating \_ITEM\_MARKER\_RE to capture compound prefixes (P, (ph), P(ph), CONSENT, CONSENT(ph)), split cleanly after item N-1's trailing \*\* marker, populate agenda\_items.section, and store the full recommender array currently discarded by src/docket/enrichment/sponsors.py inside a procedural\_state JSONB column (plus procedural\_parser\_version SMALLINT) fixes new agendas cleanly; a bounded laptop backfill re-parsing AgendaViewer PDFs for 2024–2026 archived council clips then repairs pre-May 2026 cuts and marker bleed without changing existing item IDs  
6  
.  
Second, **unanimous-consent holdover roll calls must be reclassified as** votes.result \= 'held\_over'. Today, vote 12206 (linked to item 58990, May 26, 2026\) and unlinked second-attempt vote 12219 both store result \= 'failed' despite the Presiding Officer's explicit declaration in votes.raw\_text (*"declared the ordinance not adopted due to the item being an item of permanent operation and therefore needing unanimous consent... held over to the meeting of June 2, 2026 for a second reading"*)  
6  
. Adding 'held\_over' triggered **solely** by explicit unanimous-consent holdover declarations in votes.raw\_text (never inferred from P \+ \[First Reading\] and never applied to video\_ocr rows) and treating 'held\_over' as **no outcome** alongside 'tabled' in AGAINST\_OUTCOME\_PREDICATE (amending decision 0057 after measuring member dissent deltas) corrects the "failed, 3–6" paradox across item, meeting, member, and city briefing pages at once  
6  
. Auditing how many unlinked held\_over roll calls like 12219 occur under Old and New Business lets vote\_matcher.py attach them cleanly  
13  
.  
Third, **closing** D91 **and** D143**/**D144 **protects automated edges from upstream parser faults**. Paying down D91 in src/docket/ai/transcripts/cards.py (\_valid\_identifiers) checks every card identifier against the item's agenda text or cited transcript segment (±2 neighbors) so a hallucinated ordinance number can never trigger a Tier 1B merge  
5  
. Fixing D143 (single-letter applicant initials like "A. G. Gaston Lounge" misparsed as headings; non-action section text bleeding into the next item) and D144 (headers printing "MEETING MINUTES" misclassified as agendas) in committee\_documents.py (PARSER\_VERSION bump) prevents silent Tier 4 committee-link misses  
5  
.

### **Relational Schema Specification (Aligned with** docket.pub **Invariants)**

Following ARCHITECTURE.md and migrations 001, 009, 041, 045, and 047, pure extraction and scoring logic belongs in src/docket/enrichment/fingerprints.py and src/docket/enrichment/lineage.py (standard library only, no DB/service imports), while src/docket/services/lineage.py owns all transactions  
9  
. Every table uses SERIAL primary keys and respects an is\_manual \= FALSE human-override shield (decision 0008), and **pairwise evidence edges (**matter\_links**) remain decoupled from connected-component groups (**matters**)** so rejecting one disputed edge cleanly splits a cluster without mutating unrelated links  
29  
.

```sql
-- 1. Deterministic structural anchors across agenda_items & committee_items
CREATE TABLE IF NOT EXISTS item_fingerprints (
    id SERIAL PRIMARY KEY,
    municipality_id INTEGER NOT NULL REFERENCES municipalities(id) ON DELETE CASCADE,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('agenda_item', 'committee_item')),
    entity_id INTEGER NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN (
        'zac_case', 'sub_case', 'een_case', 'nop_case', 'ord_num', 'res_num',
        'code_section', 'parcel_pin', 'street_addr', 'sqft_corridor', 'gl_code',
        'bid_num', 'vin', 'named_statute', 'counterparty', 'held_over_date',
        'hearing_target_date'
    )),
    role TEXT NOT NULL DEFAULT 'subject' CHECK (role IN (
        'subject', 'enacted_as', 'amends_or_recalls', 'base_code_framework', 'temporal_pointer'
    )),
    value TEXT NOT NULL,           -- canonical key (e.g. 'ZAC2026-8007', 'CODE:8-3-10', '29-18-2-02-61.000')
    source TEXT NOT NULL CHECK (source IN (
        'agenda_text', 'minutes_vote', 'search_card', 'committee_minutes'
    )),
    rule_version SMALLINT NOT NULL,
    UNIQUE (entity_type, entity_id, kind, role, value)
);
CREATE INDEX IF NOT EXISTS idx_item_fp_lookup
    ON item_fingerprints (municipality_id, kind, value) WHERE role <> 'base_code_framework';
CREATE INDEX IF NOT EXISTS idx_item_fp_entity
    ON item_fingerprints (entity_type, entity_id);

-- 2. Canonical legislative matters (connected components of approved/auto edges)
CREATE TABLE IF NOT EXISTS matters (
    id SERIAL PRIMARY KEY,
    municipality_id INTEGER NOT NULL REFERENCES municipalities(id) ON DELETE CASCADE,
    canonical_title TEXT NOT NULL,
    matter_kind TEXT NOT NULL,
    enacted_number TEXT,           -- e.g. 'Ord. 26-61', 'Res. 1892-26'
    current_stage TEXT NOT NULL,   -- 'committee' | 'first_reading' | 'held_over' | 'adopted' | 'recalled' | ...
    first_seen_date DATE,
    last_action_date DATE,
    propagated_search_text TEXT NOT NULL DEFAULT '',
    is_manual BOOLEAN NOT NULL DEFAULT FALSE,
    linker_version SMALLINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_matters_city_last_date
    ON matters (municipality_id, last_action_date DESC);

-- 3. Timeline membership linking matters to agenda_items and/or committee_items
CREATE TABLE IF NOT EXISTS matter_appearances (
    id SERIAL PRIMARY KEY,
    matter_id INTEGER NOT NULL REFERENCES matters(id) ON DELETE CASCADE,
    agenda_item_id INTEGER REFERENCES agenda_items(id) ON DELETE CASCADE,
    committee_item_id INTEGER REFERENCES committee_items(id) ON DELETE CASCADE,
    appearance_date DATE,
    stage_role TEXT NOT NULL,      -- 'committee_review' | 'first_reading' | 'held_over' | 'final_vote' | 'recall' | 'duplicate_copy'
    is_manual BOOLEAN NOT NULL DEFAULT FALSE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK ((agenda_item_id IS NOT NULL) <> (committee_item_id IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_ma_active_agenda_item
    ON matter_appearances (agenda_item_id) WHERE agenda_item_id IS NOT NULL AND is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_ma_matter ON matter_appearances (matter_id) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_ma_committee ON matter_appearances (committee_item_id) WHERE committee_item_id IS NOT NULL;

-- 4. Auditable pairwise evidence graph (drives component assembly + admin review)
CREATE TABLE IF NOT EXISTS matter_links (
    id SERIAL PRIMARY KEY,
    municipality_id INTEGER NOT NULL REFERENCES municipalities(id) ON DELETE CASCADE,
    source_type TEXT NOT NULL CHECK (source_type IN ('agenda_item', 'committee_item')),
    source_id INTEGER NOT NULL,
    target_type TEXT NOT NULL CHECK (target_type IN ('agenda_item', 'committee_item')),
    target_id INTEGER NOT NULL,
    relation_type TEXT NOT NULL,   -- 'same_case' | 'held_over' | 'code_section' | 'enacted_to_recall' | 'committee_to_council' | 'spoken_refers_to' | 'duplicate_copy'
    tier SMALLINT NOT NULL CHECK (tier BETWEEN 1 AND 5),
    match_method TEXT NOT NULL,
    confidence REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    evidence_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL CHECK (status IN ('auto_linked', 'needs_review', 'approved', 'rejected')),
    is_manual BOOLEAN NOT NULL DEFAULT FALSE,
    linker_version SMALLINT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (source_type, source_id, target_type, target_id, match_method)
);
CREATE INDEX IF NOT EXISTS idx_ml_review_queue
    ON matter_links (municipality_id, confidence DESC) WHERE status = 'needs_review';
```

### **Storage Footprint Estimate Against Railway's 1 GB Constraint**

The November 4, 2026 product spec (Civic Search & Issue Lineage Engine) proposed pgvector with 1536-dimensional float32 embeddings on agenda\_items  
76  
. Against docket.pub's production Railway PostgreSQL volume (**1 GB total**, with an **800 MB** operational ceiling recorded in D178  
5  
), pgvector is disk-prohibitive. Modeling conservative PostgreSQL heap tuple sizes plus B-tree/HNSW index multipliers (rows × avg\_bytes × index\_multiplier / 1024²) across 60,000 agenda\_items and 5,000 committee\_items puts the full relational lineage footprint at an estimated **122.4 MB (11.9% of 1 GB)**—comprising item\_fingerprints (130k × 120 B × 2.8 \= 41.7 MB), matters (52k × 280 B × 2.2 \= 30.5 MB), matter\_appearances (65k × 140 B × 2.5 \= 21.7 MB), procedural\_state JSONB (60k × 220 B × 1.3 \= 16.4 MB), and matter\_links (18k × 320 B × 2.2 \= 12.1 MB)—plus **3.6 MB** for a 2024–2026 uncut PDF text backfill (6k × 450 B × 1.4) or **21.0 MB** for a full 2008–2026 backfill (35k × 450 B × 1.4)  
10  
. By contrast, pgvector(1536) float32 vectors plus an HNSW index (60k × 1536 × 4 B × 2.0) consume an estimated **703.1 MB (\~69% of the entire 1 GB volume)** before counting existing tables  
10  
.  
![][image4]  
Scoping initial materialization to **2024–2026 items plus historical multi-appearance chains**—leaving pre-2024 single-meeting consent items unmaterialized—reduces the starting footprint even further to roughly **\~37 MB** (estimating \~15k matters at 8.8 MB, \~20k appearances at 6.7 MB, \~10k edges at 6.7 MB, \~40k fingerprints at 12.8 MB, and 6k JSONB rows at 1.6 MB), preserving comfortable headroom alongside Mobile and Vestavia Hills backfills  
5  
.

## **Phased Execution Roadmap for the D87(a) Spike and Rollout**

Aligned with docket.pub's ExecPlan discipline (Evidence or silence, Production is not a sandbox, and read-only production validation ahead of every schema write)  
9  
, the implementation splits cleanly into one read-only spike and three incremental ExecPlans.

### **Step 0: The** D87(a) **Read-Only Spike (Zero Production Writes)**

1. Run read-only SQL queries against production to refresh the November 12, 2026 baseline counts  
2. 6  
3. : count 2024–2026 archived Birmingham meetings with a non-null agenda\_url, check whether clips 1793–1962 still serve HTML minutes rather than PDFs  
4. 27  
5. , compare view\_id=2 vs. view\_id=6 listings  
6. 48  
7. , count votes.raw\_text rows carrying unanimous-consent holdover declarations (including unlinked rows like 12219)  
8. 13  
9. , and audit agenda\_item\_search\_cards for non-null refers\_to rows and unverified identifiers (D91)  
10. 5  
11. .  
12. Run a pure-Python prototype of fingerprints.py and Tiers 1–4 against a read-only export of 2025–2026 Birmingham agenda\_items, votes, committee\_items, and agenda\_item\_search\_cards.  
13. Hand-grade **100 sampled proposed links** across Tiers 1–4 alongside the five canonical benchmark chains (Parking Fines \+ sibling, Kelvyn Felder 58824 \<-\> 58874, Huffman Road ZAC2026-08007 \+ ghost 62832, Short-Term Rentals Ord. 26-153, and Weed Abatement 63109 vs. 63166), recording exact per-tier precision, recall, and false-merge rates before freezing auto-link cutoffs  
14. 6  
15. .

### **ExecPlan 1: Phase 3 Procedural Foundation (Agenda Parser, Uncut PDFs, Holdover Votes)**

1. Update src/docket/analysis/agenda\_parser.py to capture P, (ph), P(ph), CONSENT(ph), section, and the full recommended\_by list onto the right row, storing parsed facts in procedural\_state JSONB alongside procedural\_parser\_version  
2. 6  
3. .  
4. Execute a bounded laptop backfill (dry-run diff first, 1-second polite delay) re-parsing AgendaViewer PDFs for 2024–2026 archived council clips so pre-May 2026 titles and case numbers are restored in place without breaking item IDs  
5. 6  
6. .  
7. Introduce votes.result \= 'held\_over' strictly from votes.raw\_text holdover declarations, measure the before-and-after impact on member dissent counts (decision 0057), update AGAINST\_OUTCOME\_PREDICATE, and update \_vote\_result\_block.html so vote 12206 renders as "Held over (3–6) · Unanimous consent required at 1st reading"  
8. 6  
9. .  
10. Close D91 (\_valid\_identifiers agenda/transcript verification in cards.py) and D143/D144 (committee\_documents.py heading and header fixes)  
11. 5  
12. .

### **ExecPlan 2:** D87(a) **Core Lineage Engine and Zero-Vector Search Propagation**

1. Apply the relational migration creating item\_fingerprints, matters, matter\_appearances, and matter\_links, and ship src/docket/enrichment/fingerprints.py, src/docket/enrichment/lineage.py, and src/docket/services/lineage.py.  
2. Wire incremental lineage updates directly inside ingest\_municipality (mirroring stage 3c hearings.refresh\_recent so no new worker task is added and D34/D65/D69 are not tripped  
3. 9  
4. ), plus post-run hooks after committee\_documents.refresh\_city and cards.write\_cards.  
5. Update agenda\_items\_search\_update() to fold matters.propagated\_search\_text into search\_vector at Weight C, then re-run scripts/golden\_search.py to verify that both 58824 and 58874 land on page 1 for "new late night ordinance" and "26-50"  
6. 7  
7. .  
8. Ship the live multi-meeting progress strip on /al/birmingham/items/\<id\>/ with explicit provenance tags for Tier 3/4/5 inferred edges, "not in the record" markers for unrecorded stops, and quarantine of duplicate\_copy ghost rows  
9. 6  
10. .

### **ExecPlan 3: Upstream PEP Expansion and Admin Lineage Review Queue**

1. Add a lightweight /admin/lineage review queue for status \= 'needs\_review' edges (0.72–0.84 confidence) and an admin merge/split override control setting is\_manual \= TRUE  
2. 76  
3. .  
4. Build a dedicated PEP adapter ingesting 2025–2026 ZAC agendas/minutes and Planning Commission minutes from birminghamal.gov / s3fs-public, feeding ZAC IDs and canonical Parcel PINs into item\_fingerprints so zoning timelines open at the recorded ZAC vote rather than "not in the record"  
5. 6  
6. .  
7. Evaluate optionally ingesting Birmingham City Council's weekly Medium "Highlights" posts strictly as hidden search-card alias enrichment (never as primary legislative facts) to capture plain-language hooks on meetings lacking Whisper transcripts  
8. 39  
9. .

### **Structural Gaps That Should Remain Explicitly Unlinked**

Four gaps originate in Birmingham's own record-keeping rather than docket.pub's linker and should remain visibly marked as gaps rather than filled by guesswork  
6  
. For **mayoral signatures and vetoes**, render "Not in city digital record · 10-day mayoral window ran through \<date\> (Ala. Code § 45-37A-52.64)" unless a later agenda records a recall, veto override, or enacted ordinance reference  
6  
. For **newspaper publication effective dates**, display the statutory publication rule (Ala. Code § 11-45-8 or Zoning Ord. Art. II § 6) and state plainly that no digital publication date is published  
6  
. For the **2025 standing-committee PDF gap**—where old birminghamalcitycouncil.org PDFs return 404 and the Wayback Machine holds only 10 files for 2025  
6  
—recovery requires either a mailed or hand-delivered Public Records Request to the City Clerk  
83  
or running the Legion Whisper pipeline across 2025 committee YouTube recordings  
1  
. Finally, for **pre-2024 single-meeting items** lacking uncut agendas or minutes appendices, suppress the timeline strip rather than printing misleading "not in the record" badges across older archives  
6  
.

#### **Works cited**

1. 01-sources.md, [https\://drive.google.com/open?id=1aoK0IKOrBDIIqcHa8c3C7ww6XfKjrcwJ](https://drive.google.com/open?id=1aoK0IKOrBDIIqcHa8c3C7ww6XfKjrcwJ)  
2. City Clerk Office \- Organizations \- Birmingham, [https\://data.birminghamal.gov/organization/city-clerk-office](https://data.birminghamal.gov/organization/city-clerk-office)  
3. granicus.py, [https\://drive.google.com/open?id=1Xm3qaAJuWyRv5tDHB2lmc16kzYSWPnhI](https://drive.google.com/open?id=1Xm3qaAJuWyRv5tDHB2lmc16kzYSWPnhI)  
4. Dataset \- City of Birmingham, [https\://data.birminghamal.gov/dataset/?\_res\_format\_limit=0\&organization=city-clerk-office\&sort=views\_recent+desc\&license\_id=cc-by](https://data.birminghamal.gov/dataset/?_res_format_limit=0&organization=city-clerk-office&sort=views_recent+desc&license_id=cc-by)  
5. DEBT.md, [https\://drive.google.com/open?id=1pk8UAKz7UJLmECUKyO1ILrH6LO5m5zQ0](https://drive.google.com/open?id=1pk8UAKz7UJLmECUKyO1ILrH6LO5m5zQ0)  
6. 2026-11-12-how-it-works-design.md, [https\://drive.google.com/open?id=1mKWGRcf3cIGDMQzRssUgyUyoc9WBN8V-](https://drive.google.com/open?id=1mKWGRcf3cIGDMQzRssUgyUyoc9WBN8V-)  
7. search-finds-what-was-said.md, [https\://drive.google.com/open?id=1omcLCnJWzzDAEdPUClhDb9uL0Ti5cU5F](https://drive.google.com/open?id=1omcLCnJWzzDAEdPUClhDb9uL0Ti5cU5F)  
8. Birmingham summary comparison: agenda PDFs and official minutes, [https\://drive.google.com/open?id=13x1yaDdPe-VF54yi49xgZVtB0kiASenFC7uZwdGbb78](https://drive.google.com/open?id=13x1yaDdPe-VF54yi49xgZVtB0kiASenFC7uZwdGbb78)  
9. birmingham-coming-up.md, [https\://drive.google.com/open?id=1imGasUSr35o18CyZATSuaxl1YUxVY19P](https://drive.google.com/open?id=1imGasUSr35o18CyZATSuaxl1YUxVY19P)  
10. unknown\_url  
11. Planning and Zoning Committee meeting minutes, December 9, 2025, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20December%209%2C%202025.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20December%209%2C%202025.pdf)  
12. 045\_committee\_documents.py, [https\://drive.google.com/open?id=1DqE61ZAFXd87B2eKf8U7YAWVA4yt2xMa](https://drive.google.com/open?id=1DqE61ZAFXd87B2eKf8U7YAWVA4yt2xMa)  
13. UX and Data Audit for City Council Legislative Tracker Plan, [https\://drive.google.com/open?id=1ioD96s\_nGGkMpJpAh2PwtF\_LSZlTc7A5uaG-XL0vjgw](https://drive.google.com/open?id=1ioD96s_nGGkMpJpAh2PwtF_LSZlTc7A5uaG-XL0vjgw)  
14. README.md, [https\://drive.google.com/open?id=18AyiVjrJ0oauCnuHlySyJVh4D\_egNW9z](https://drive.google.com/open?id=18AyiVjrJ0oauCnuHlySyJVh4D_egNW9z)  
15. General Code of the City of Birmingham XML, [https\://data.birminghamal.gov/dataset/general-code-of-the-city-of-birminghamxml/resource/e6aae8b8-c4da-4df2-831c-3ece536543aa](https://data.birminghamal.gov/dataset/general-code-of-the-city-of-birminghamxml/resource/e6aae8b8-c4da-4df2-831c-3ece536543aa)  
16. Tree Removal Permit in Birmingham, AL (2026 Guide) \| PermitDeck, [https\://permitdeck.com/tree-permits/birmingham-al](https://permitdeck.com/tree-permits/birmingham-al)  
17. NOTICE OF ELECTRONIC FILING, [https\://npr.brightspotcdn.com/36/8a/25c59b2845efa427d07671391085/sansom-hilley-v-hoar-et-al-6-29-26.pdf](https://npr.brightspotcdn.com/36/8a/25c59b2845efa427d07671391085/sansom-hilley-v-hoar-et-al-6-29-26.pdf)  
18. BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-December-15, [https\://birminghamwatch.org/wp-content/uploads/2026/12/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-December-15-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/12/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-December-15-2026.pdf)  
19. [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-07/City%20of%20Birmingham%20Zoning%20Ordinance%20July%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-07/City%20of%20Birmingham%20Zoning%20Ordinance%20July%202026.pdf)  
20. [https\://almonline.org/Assets/Files/LegalSelectedReadings/12.%20Municipal%20Ordinances.pdf](https://almonline.org/Assets/Files/LegalSelectedReadings/12.%20Municipal%20Ordinances.pdf)  
21. THIRD FLOOR CITY HALL June 9, 2026 \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/BIRMINGHAM%20CITY%20COUNCIL%20MEETING%20AGENDA,%20June%209,%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/BIRMINGHAM%20CITY%20COUNCIL%20MEETING%20AGENDA,%20June%209,%202026.pdf)  
22. THIRD FLOOR CITY HALL July 7, 2026 \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-07/BIRMINGHAM%20CITY%20COUNCIL%20MEETING%20AGENDA,%20July%207,%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-07/BIRMINGHAM%20CITY%20COUNCIL%20MEETING%20AGENDA,%20July%207,%202026.pdf)  
23. BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-October-13, [https\://birminghamwatch.org/wp-content/uploads/2026/10/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-October-13-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/10/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-October-13-2026.pdf)  
24. [https\://birminghamwatch.org/wp-content/uploads/2026/11/Birmingham-City-Council-agenda-Dec.-1-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/11/Birmingham-City-Council-agenda-Dec.-1-2026.pdf)  
25. 02-ingest.md, [https\://drive.google.com/open?id=1RePIFl-hEfArxSYD1-mpFtiUF1SeGloM](https://drive.google.com/open?id=1RePIFl-hEfArxSYD1-mpFtiUF1SeGloM)  
26. agenda\_parser.py, [https\://drive.google.com/open?id=15VYBLv9tW1gzm-G8qkUZab0lJs4Gq15I](https://drive.google.com/open?id=15VYBLv9tW1gzm-G8qkUZab0lJs4Gq15I)  
27. download\_html\_minutes.sh, [https\://drive.google.com/open?id=1JwoLfrogk0PRX31TFBJul3jqUbxp-z5a](https://drive.google.com/open?id=1JwoLfrogk0PRX31TFBJul3jqUbxp-z5a)  
28. parse\_votes.py, [https\://drive.google.com/open?id=17OZCpd7Gr5aQFgVxT6ZmjbUC\_GIrjW\_Z](https://drive.google.com/open?id=17OZCpd7Gr5aQFgVxT6ZmjbUC_GIrjW_Z)  
29. 03-votes-and-facts.md, [https\://drive.google.com/open?id=12Ru5r1ik7jFlOqcPzmW8s8PVDNXj-42p](https://drive.google.com/open?id=12Ru5r1ik7jFlOqcPzmW8s8PVDNXj-42p)  
30. committee\_documents.py, [https\://drive.google.com/open?id=1kaNTGSY65kCrAskv0XWigPQbnyXJR-Lk](https://drive.google.com/open?id=1kaNTGSY65kCrAskv0XWigPQbnyXJR-Lk)  
31. City of Birmingham Design Review Committee Meeting Minutes, [https\://gisweb.birminghamal.gov/PEPPublicMeetings/DRC/2022/Documents/PEPMTG\_DRCMIN\_011222.pdf](https://gisweb.birminghamal.gov/PEPPublicMeetings/DRC/2022/Documents/PEPMTG_DRCMIN_011222.pdf)  
32. 6-2-26 ZAC Agenda \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/6-2-26%20ZAC%20Agenda.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/6-2-26%20ZAC%20Agenda.pdf)  
33. BIRMINGHAM PLANNING COMMISSION \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-04/PEPMTG\_PCMIN\_11052025.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-04/PEPMTG_PCMIN_11052025.pdf)  
34. ZAC Minutes 3-17-26 \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Minutes%203-17-26.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Minutes%203-17-26.pdf)  
35. ZAC Minutes 2-3-26 \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Minutes%202-3-26\_0.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Minutes%202-3-26_0.pdf)  
36. cards.py, [https\://drive.google.com/open?id=1WX\_T8l5itzTX3fd5XgEtQkhuOlZzFUcy](https://drive.google.com/open?id=1WX_T8l5itzTX3fd5XgEtQkhuOlZzFUcy)  
37. 041\_search\_cards.py, [https\://drive.google.com/open?id=1L4TSN3ruto9ZwSzYSjVmYgXCPBKBlOFC](https://drive.google.com/open?id=1L4TSN3ruto9ZwSzYSjVmYgXCPBKBlOFC)  
38. Motion to Adjourn Podcast, [https\://podcasts.apple.com/ug/podcast/motion-to-adjourn-podcast/id1877694302](https://podcasts.apple.com/ug/podcast/motion-to-adjourn-podcast/id1877694302)  
39. [https\://medium.com/@bhamcitycouncil/birmingham-city-council-highlights-5-12-26-55a3ab2b5ec5](https://medium.com/@bhamcitycouncil/birmingham-city-council-highlights-5-12-26-55a3ab2b5ec5)  
40. Motion to Adjourn Podcast, [https\://motiontoadjournpodcast.buzzsprout.com/](https://motiontoadjournpodcast.buzzsprout.com/)  
41. [https\://bhamcitycouncil.medium.com/birmingham-city-council-highlights-6-9-19-52d091246c67?source=rss-------1](https://bhamcitycouncil.medium.com/birmingham-city-council-highlights-6-9-19-52d091246c67?source=rss-------1)  
42. My Records \- Accela Citizen Access, [https\://aca-prod.accela.com/BIRMINGHAM/welcome.aspx?Redirect=False\&ReturnUrl=/Birmingham/cap/MyRecordsCap.aspx](https://aca-prod.accela.com/BIRMINGHAM/welcome.aspx?Redirect=False&ReturnUrl=/Birmingham/cap/MyRecordsCap.aspx)  
43. Birmingham Services Portal, [https\://aca-prod.accela.com/Birmingham/Customization/common/allcaptypes.aspx](https://aca-prod.accela.com/Birmingham/Customization/common/allcaptypes.aspx)  
44. Legal Notices Week of Mar 20, 2026 \- The Western Star, [https\://thewesternstar.news/2026/03/20/legal-notices-week-of-mar-20-2026/](https://thewesternstar.news/2026/03/20/legal-notices-week-of-mar-20-2026/)  
45. July 29 \- Alabama Messenger, [https\://www\.alabamamessenger.com/wp-content/uploads/2023/07/July-29-Issue-2023.pdf](https://www.alabamamessenger.com/wp-content/uploads/2023/07/July-29-Issue-2023.pdf)  
46. Agenda – October 20, 2026 \| BirminghamWatch, [https\://bhamal.granicus.com/AgendaViewer.php?view\_id=2\&clip\_id=2024](https://bhamal.granicus.com/AgendaViewer.php?view_id=2&clip_id=2024)  
47. Agenda – December 8, 2026 \| BirminghamWatch, [https\://bhamal.granicus.com/AgendaViewer.php?view\_id=6\&clip\_id=2044](https://bhamal.granicus.com/AgendaViewer.php?view_id=6&clip_id=2044)  
48. Live & Archived City Council Meeting Videos \- Birmingham, [https\://data.birminghamal.gov/dataset/b7322286-85a7-4006-8742-68eb3c73b8ad/resource/d3913806-6b11-42bc-b7dc-6f1d9f029dc5](https://data.birminghamal.gov/dataset/b7322286-85a7-4006-8742-68eb3c73b8ad/resource/d3913806-6b11-42bc-b7dc-6f1d9f029dc5)  
49. 001\_initial.py, [https\://drive.google.com/open?id=18CIqV0s8OSjHyTAB\_wH08D\_6PFOr7myJ](https://drive.google.com/open?id=18CIqV0s8OSjHyTAB_wH08D_6PFOr7myJ)  
50. How to download video of city government public meetings \- Oakland, [https\://localwiki.org/oakland/How\_to\_download\_video\_of\_city\_government\_public\_meetings](https://localwiki.org/oakland/How_to_download_video_of_city_government_public_meetings)  
51. [https\://www\.openpublica.com/birmingham-alabama/meetings?page=5](https://www.openpublica.com/birmingham-alabama/meetings?page=5)  
52. BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-March-24-2026, [https\://birminghamwatch.org/wp-content/uploads/2026/03/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-March-24-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/03/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-March-24-2026.pdf)  
53. Planning and Zoning Committee meeting agenda, January 27, 2026, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%20AGENDA%2C%20January%2027%2C%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%20AGENDA%2C%20January%2027%2C%202026.pdf)  
54. planning and zoning committee meeting wednesday, may 12, 2026, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-09/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20May%2012%2C%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-09/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20May%2012%2C%202026.pdf)  
55. planning and zoning committee meeting wednesday, march 24, 2026, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20March%2024%2C%202026.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-06/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%2C%20March%2024%2C%202026.pdf)  
56. planning & zoning committee meeting josh vasa (d3) & darrell o, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2025-12/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%20AGENDA,%20December%209,%202025.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2025-12/PLANNING%20AND%20ZONING%20COMMITTEE%20MEETING%20AGENDA,%20December%209,%202025.pdf)  
57. CITY OF BIRMINGHAM, [https\://gisweb.birminghamal.gov/PEPPublicMeetings/ZAC/2021/Documents/PEPMTG\_ZACRES\_051821.pdf](https://gisweb.birminghamal.gov/PEPPublicMeetings/ZAC/2021/Documents/PEPMTG_ZACRES_051821.pdf)  
58. SUBDIVISION COMMITTEE OF THE BIRMINGHAM PLANNING, [https\://gisweb.birminghamal.gov/PEPPublicMeetings/SC/2021/Documents/PEPMTG\_SCAG\_051221.pdf](https://gisweb.birminghamal.gov/PEPPublicMeetings/SC/2021/Documents/PEPMTG_SCAG_051221.pdf)  
59. DC BLOX data center expansion rezoning (ZAC2026-08017): Latest, [https\://alabamarecord.org/birmingham/development/dc-blox-data-center-expansion-rezoning-zac2026-08017](https://alabamarecord.org/birmingham/development/dc-blox-data-center-expansion-rezoning-zac2026-08017)  
60. [https\://www\.openpublica.com/meetings/birmingham-alabama-city-council-2026-12-08-6b189442bca676c0662fd35c](https://www.openpublica.com/meetings/birmingham-alabama-city-council-2026-12-08-6b189442bca676c0662fd35c)  
61. Birmingham City Council \- On the Record, [https\://tpontherecord.com/boards/birmingham-city-council](https://tpontherecord.com/boards/birmingham-city-council)  
62. prompts.py, [https\://drive.google.com/open?id=1JzphHqVUCSQDOOClL7o4yukO2JDm-tL\_](https://drive.google.com/open?id=1JzphHqVUCSQDOOClL7o4yukO2JDm-tL_)  
63. Parcel Number (APN) in Alabama: Free Parcel ID Lookup 2026, [https\://www\.beycome.com/blog/alabama-parcel-number-apn-folio-or-tax-id/](https://www.beycome.com/blog/alabama-parcel-number-apn-folio-or-tax-id/)  
64. Birmingham, Alabama City Council \- October 14, 2026 \| Open Publica, [https\://www\.openpublica.com/meetings/birmingham-alabama-city-council-2026-10-14-6ad220021872a4be43baa203](https://www.openpublica.com/meetings/birmingham-alabama-city-council-2026-10-14-6ad220021872a4be43baa203)  
65. 11-18-25 ZAC Agenda \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2025-11/11-18-25%20ZAC%20Agenda.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2025-11/11-18-25%20ZAC%20Agenda.pdf)  
66. AGENDA \- Birmingham GIS, [https\://gisweb.birminghamal.gov/PEPPublicMeetings/ZAC/2021/Documents/PEPMTG\_ZACAG\_072021.pdf](https://gisweb.birminghamal.gov/PEPPublicMeetings/ZAC/2021/Documents/PEPMTG_ZACAG_072021.pdf)  
67. 047\_public\_hearings.py, [https\://drive.google.com/open?id=19PHnDx4bn1qsa6EWmI\_l9FmbuwDGGMIB](https://drive.google.com/open?id=19PHnDx4bn1qsa6EWmI_l9FmbuwDGGMIB)  
68. ZAC Applicant Checklist \- Amazon S3, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Applicant%20Checklist.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-05/ZAC%20Applicant%20Checklist.pdf)  
69. Agenda – October 20, 2026 \| BirminghamWatch, [https\://birminghamwatch.org/wp-content/uploads/2026/10/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-October-20-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/10/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-October-20-2026.pdf)  
70. What Is the Kelvyn Felder Ordinance? A Guide for Birmingham, [https\://www\.checkpointsafe.com/blog/what-is-kelvyn-felder-ordinance-birmingham](https://www.checkpointsafe.com/blog/what-is-kelvyn-felder-ordinance-birmingham)  
71. BOLD Funding Program FY27 Cycle Request for Proposal Issuance, [https\://ieo.birminghamal.gov/wp-content/uploads/2026/07/BOLD-FY27-RFP-Final.pdf](https://ieo.birminghamal.gov/wp-content/uploads/2026/07/BOLD-FY27-RFP-Final.pdf)  
72. Agenda \- Googleapis.com, [https\://storage.googleapis.com/voterheads-agendas/11918/6e62b3a0-54fc-4b34-8f6b-e354d1afa882](https://storage.googleapis.com/voterheads-agendas/11918/6e62b3a0-54fc-4b34-8f6b-e354d1afa882)  
73. BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-September-22, [https\://birminghamwatch.org/wp-content/uploads/2026/09/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-September-22-2026.pdf](https://birminghamwatch.org/wp-content/uploads/2026/09/BIRMINGHAM-CITY-COUNCIL-MEETING-AGENDA-September-22-2026.pdf)  
74. vote\_matcher.py, [https\://drive.google.com/open?id=1SPVNTHfoW8nJAxHaVF5gOWhu1a9R6hkh](https://drive.google.com/open?id=1SPVNTHfoW8nJAxHaVF5gOWhu1a9R6hkh)  
75. committee-documents.md, [https\://drive.google.com/open?id=1EjyviNFZnBIQcniYuArMsGEWTDBLdGjB](https://drive.google.com/open?id=1EjyviNFZnBIQcniYuArMsGEWTDBLdGjB)  
76. Yes, combine our architecture and these handoff r..., [https\://drive.google.com/open?id=19qpsUcxH-o2bWB0ci\_Kd7Rp\_PRiT1bB2eNzmJdxkuoo](https://drive.google.com/open?id=19qpsUcxH-o2bWB0ci_Kd7Rp_PRiT1bB2eNzmJdxkuoo)  
77. felder Amendment 2026 \- Checkpoint, [https\://www\.checkpointsafe.com/felder-amendment-2026.pdf](https://www.checkpointsafe.com/felder-amendment-2026.pdf)  
78. search.md, [https\://drive.google.com/open?id=1w1NnnWhAtRuaBM8Cczx9Trwrg-TDvejw](https://drive.google.com/open?id=1w1NnnWhAtRuaBM8Cczx9Trwrg-TDvejw)  
79. how-it-works-explainer.md, [https\://drive.google.com/open?id=1qNaNvB5bjuQ7liTUBbIwNFfTdLQQzK\_F](https://drive.google.com/open?id=1qNaNvB5bjuQ7liTUBbIwNFfTdLQQzK_F)  
80. sponsors.py, [https\://drive.google.com/open?id=1gIiYUIHQa9AojdyJ0855B6Cmggg1on6A](https://drive.google.com/open?id=1gIiYUIHQa9AojdyJ0855B6Cmggg1on6A)  
81. 009\_vote\_agenda\_items.py, [https\://drive.google.com/open?id=1xDQADkQTtXynMf4Vxf3lxeNASZxOeeM5](https://drive.google.com/open?id=1xDQADkQTtXynMf4Vxf3lxeNASZxOeeM5)  
82. README.md, [https\://drive.google.com/open?id=1t0fgGXKoxYcnX-fZwc0dWMYwkhH-XFpi](https://drive.google.com/open?id=1t0fgGXKoxYcnX-fZwc0dWMYwkhH-XFpi)  
83. 1 REQUEST FOR PUBLIC RECORDS The City of Birmingham, [https\://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2024-12/Public-Records-Request-Form-2024.pdf](https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2024-12/Public-Records-Request-Form-2024.pdf)

[image1]: <DATAIMG>

[image2]: <DATAIMG>

[image3]: <DATAIMG>

[image4]: <DATAIMG>