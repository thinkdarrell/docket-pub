# Results: item lineage measurements

Plan `birmingham-matter-linking-measured`. This file was written in stages. Milestone 1 (2026-12-21 UTC) wrote the production figures of sections 1 to 8; Milestone 3 (2026-12-21 UTC) added sections 9 to 14 and the closing section from the prototype Milestone 2 ran and graded, and from the operator's spot-check.

Stop condition for linking: met. Tier 1 was wrong on 5 of its 60 graded links, where the limit is 1 in 50. No linking rule is frozen. The closing section, "Stop condition met", says what the wrong links had in common and what follows.

Stop condition for the agenda record: not met. 27 of the 30 sampled agenda PDFs parse cleanly under the measure as run, and 16 of 30 under the narrower marker rule the plan first wrote; both are above the line of 15 (section 2).

## How the figures were obtained

Production was read once, by the operator, on 2026-12-21 04:55 UTC, in sessions opened with `default_transaction_read_only=on` (statement P0 printed `on`, server 18.7). The statements are `scripts/spikes/lineage/sql/production_counts.sql` (P0 to P10; output saved whole as `production/counts.txt`), `production_lists.sql` and `production_export.sql`. The export holds Birmingham's 2025 and 2026 rows: 319 meetings, 6,665 agenda items, 991 votes, 6,184 vote links, 858 search cards. The city's files were fetched once each, two seconds apart; the logs are `data/lineage/agendas/fetch.log` and `data/lineage/minutes-check/fetch.log` (not committed). `venv/bin/python -m scripts.spikes.lineage.m1_measure`, run on 2026-12-21 UTC, printed:

    agenda sample: 30 listed, 30 fetched as PDF, 30 with a text layer, 27 clean (found/stored per clip in data/lineage/agenda_sample_report.tsv)
    minutes check: 10 listed, 9 PDF, 0 HTML, 1 other
    listing: view 2 lists 1047 clips, view 6 lists 1047; in view 6 only: none; in view 2 only: none
    d91: 50 identifiers read: 7 agenda, 0 transcript, 40 both, 3 neither

A figure marked "session's reading" is a count the session made from O1's files with a throwaway script, not one of those four lines or a production statement.

## 1. Cut titles by year, with NULL descriptions

Source: P1. A title is counted as cut when it is stored at 254 to 256 characters.

| Year | Items | Cut | Cut and no description | No description |
|---|---|---|---|---|
| 2024 | 2,602 | 1,480 | 1,480 | 2,602 |
| 2025 | 3,270 | 1,917 | 1,917 | 3,270 |
| 2026 | 3,395 | 671 | 667 | 1,373 |

Every Birmingham year from 2008 to 2025 has no description on any item; 2008 to 2023 are in `production/counts.txt`. In the export window (2025 and 2026) 2,584 of 6,665 items are cut with no description, 39 percent. In 2025 it is 59 percent; in 2026, 20 percent, and 2,022 of that year's 3,395 items carry a description.

A second kind of missing text, not asked for by the plan (session's reading of the export, archived council meetings only): a stored title that is an item marker and nothing else, such as `CONSENT ITEM 20.` with no text after it. 79 rows in 2025 and 223 in 2026, in 13 meetings; three meetings hold most of them (clip 1945 of 2026-01-27 has 137 of its 172 rows, clip 1929 of 2025-11-18 has 69 of 126, clip 1971 of 2026-04-07 has 36). These are not counted as cut by P1, because they are short.

## 2. Archived council meetings with an `agenda_url`, and the agenda sample

Source: P2 for the counts; `data/lineage/agendas/fetch.log` and `m1_measure` line 1 for the sample.

| Year | Archived council meetings | With `agenda_url` | With `minutes_url` | With items | With a cut item |
|---|---|---|---|---|---|
| 2024 | 50 | 49 | 45 | 42 | 41 |
| 2025 | 52 | 49 | 50 | 49 | 49 |
| 2026 | 67 | 66 | 38 | 52 | 20 |

The fetch. 85 agendas were listed (the sample of 30 and 55 more 2025 and 2026 meetings holding a cut item) and all 85 were requested: 84 returned `200 application/pdf`, and clip 1972 (2026-04-13, not in the sample) returned `404 text/html`.

The sample. Ten meetings a year for 2024, 2025 and 2026, in the order of the MD5 of the clip id. All 30 are PDFs with a text layer (the smallest holds 11,077 characters that are not white space) and the production parser, `parse_agenda`, returned items from every one (1,855 in all). 27 of 30 are clean: at least 90 percent of the meeting's counted stored rows were found in the parsed items. Over the whole sample, 2,188 rows are stored, 1,680 were counted (their title, after the leading marker, normalises to 60 characters or more), and 1,611 were found, 95.9 percent.

| Clip | Date | Parsed | Stored | Counted | Found | Fraction | Clean |
|---|---|---|---|---|---|---|---|
| 1746 | 2024-02-20 | 36 | 50 | 38 | 36 | 0.947 | yes |
| 1758 | 2024-04-09 | 26 | 34 | 1 | 1 | 1.000 | yes |
| 1772 | 2024-05-21 | 54 | 66 | 57 | 56 | 0.982 | yes |
| 1784 | 2024-07-16 | 47 | 60 | 49 | 47 | 0.959 | yes |
| 1792 | 2024-08-13 | 78 | 89 | 79 | 76 | 0.962 | yes |
| 1799 | 2024-09-10 | 59 | 71 | 61 | 58 | 0.951 | yes |
| 1808 | 2024-10-15 | 28 | 46 | 31 | 28 | 0.903 | yes |
| 1814 | 2024-11-05 | 21 | 34 | 23 | 21 | 0.913 | yes |
| 1823 | 2024-12-17 | 130 | 145 | 131 | 125 | 0.954 | yes |
| 1824 | 2024-12-23 | 53 | 73 | 58 | 56 | 0.966 | yes |
| 1840 | 2025-03-04 | 67 | 80 | 68 | 66 | 0.971 | yes |
| 1844 | 2025-03-25 | 49 | 66 | 53 | 49 | 0.925 | yes |
| 1863 | 2025-06-03 | 23 | 38 | 26 | 23 | 0.885 | no |
| 1866 | 2025-06-10 | 38 | 49 | 40 | 37 | 0.925 | yes |
| 1891 | 2025-09-09 | 50 | 62 | 52 | 50 | 0.962 | yes |
| 1895 | 2025-09-23 | 37 | 51 | 41 | 29 | 0.707 | no |
| 1929 | 2025-11-18 | 110 | 126 | 46 | 42 | 0.913 | yes |
| 1930 | 2025-11-25 | 59 | 70 | 60 | 58 | 0.967 | yes |
| 1931 | 2025-12-02 | 73 | 89 | 78 | 75 | 0.962 | yes |
| 1933 | 2025-12-09 | 77 | 91 | 78 | 76 | 0.974 | yes |
| 1945 | 2026-01-27 | 155 | 172 | 21 | 18 | 0.857 | no |
| 1950 | 2026-02-17 | 22 | 36 | 24 | 23 | 0.958 | yes |
| 1978 | 2026-05-05 | 49 | 64 | 52 | 49 | 0.942 | yes |
| 1983 | 2026-05-26 | 36 | 36 | 36 | 36 | 1.000 | yes |
| 1985 | 2026-06-02 | 78 | 78 | 78 | 78 | 1.000 | yes |
| 1989 | 2026-06-16 | 43 | 44 | 43 | 43 | 1.000 | yes |
| 1994 | 2026-07-07 | 64 | 64 | 63 | 63 | 1.000 | yes |
| 2024 | 2026-10-20 | 76 | 87 | 76 | 75 | 0.987 | yes |
| 2045 | 2026-12-08 | 112 | 112 | 112 | 112 | 1.000 | yes |
| 2046 | 2026-12-15 | 105 | 105 | 105 | 105 | 1.000 | yes |

Three things about that table are not the PDF's doing and should be read with it.

The marker rule. The plan said to remove a leading `ITEM N.`, `CONSENT ITEM N.` or `CONSENT(ph) ITEM N.` from a stored title before comparing. The stored rows of the sample also begin `P ITEM N.`, `P(ph) ITEM N.`, `(ph) ITEM N.`, `CONSENT (ph) ITEM N.` and `ADDENDUM ITEM N.` (once `ADDENUM`), and under the plan's three forms the leading letters stay on the title and the row cannot be found whatever the PDF holds. The measure as run removes every one of those forms. Under the plan's three forms alone, 1,540 of the 1,680 counted rows are found and 16 of 30 files are clean; `data/lineage/agenda_sample_report.tsv` carries both counts per clip. Both figures are above the stop line of 15.

The rows that are not counted. 508 of the 2,188 stored rows normalise to fewer than 60 characters and are left out: short chapter markers (`ROLL CALL`), and titles that are a marker with no text. Clip 1758 is clean on one counted row of 34 and clip 1945 is not clean on 21 of 172; neither fraction says much about its PDF.

The six meetings ingested from the PDF (clips 1983 to 2046, where the stored rows carry descriptions) are found 437 of 437. For four of them the stored and parsed item numbers are the same set. For 1989 and 1994 they are not: each holds one stored row with an empty item number, the minutes-approval line (`APPROVAL OF MINUTES FROM PREVIOUS MEETINGS`), and for 1994 the parser returns an item 65 that is not stored.

The 69 rows counted and not found, read by the session (`data/lineage/agenda_sample_notfound.tsv`):

- 45 are chapter markers of the video player that are not agenda items: the invocation, the pledge, the statement of conduct of business, each sometimes stored two or three times. Their words are in the PDF, outside any item, so the parser rightly returns no item for them. All three files below the line fall short for this reason first: clip 1863 misses 3 rows and all 3 are of this kind; clip 1945 misses 3 and 2 are; clip 1895 misses 12 and 6 are.
- 19 are items whose chapter marker carries a clerk's note or other wording between the marker and the item's text, so the first 60 characters differ from the agenda's: `[AMEND $500.00 TO $1,600.00; ...]`, `WITHDRAWN PER P.E.P.`, `CORRECTION: TO READ ...`, `Corrected`, `AFTER TABLE`, and once a different spelling of the city's own (`advanced` in the marker, `advances` in the PDF). The item's text is in the parsed agenda once the note is set aside. Six of clip 1895's twelve are of this kind.
- 4 are addendum items that the agenda PDF does not hold (clips 1746, 1808, 1891, 1945; none of those four texts contains the word addendum, and the PDF of 1945 ends at item 155 where the stored row is item 156).
- 1 is a stored marker written `ITEM 13 .` (clip 1792), which the measure's own marker removal does not accept; the item is in the PDF.

None of the 69 is an agenda item the parser failed to find because of a marker form `_ITEM_MARKER_RE` does not accept. Read the other way, of 1,856 lines of the 30 texts that look like an item marker, one is not accepted by `_ITEM_MARKER_RE`: `CONSENT ITEM 28` with no full stop, in clip 1994 (session's reading).

## 3. Minutes of clips 1793 to 1962, as HTML or PDF

Source: P3 and `data/lineage/minutes-check/fetch.log`; `m1_measure` line 2.

80 meetings have a clip id from 1793 to 1962 (2024-08-20 to 2026-03-10). 77 have a `minutes_url` and 73 have at least one stored vote read from minutes.

Ten of the 77 were fetched, in the order of the MD5 of the clip id. All ten returned `200`. Nine are PDFs. The tenth, clip 1844 (2025-03-25), was served as `text/html`. The plan's rule calls a file HTML when its first 200 bytes hold `<html` or `<!doctype`; this file begins with a `<script>` tag and holds neither in its first 200 bytes, so the script prints it as `other`. It is an HTML page: 59,828 bytes, a `<title>` of `Regular City Council Meeting`, and the minutes as text ("The Council of the City of Birmingham met in the Council Chambers ... upon the roll being called, the vote was as follows: Ayes: V. Abbott, C. Clarke ..."). The export holds no vote for that meeting, though its minutes were adopted on 2025-07-08. So the sample is 9 PDF and 1 HTML, and the one HTML set of minutes has no stored votes. One in ten is too few to say how many of the 77 are HTML; it is enough to say the form exists inside the range and that the adapter, which reads PDF only, stored nothing from it.

## 4. Minutes votes with `resolution_number` by year, and minutes with the appendix

Source: P4 and P6.

| Year | Minutes votes | With `resolution_number` | With an active item link | Numbered and linked |
|---|---|---|---|---|
| 2020 | 468 | 153 | 271 | 103 |
| 2021 | 416 | 122 | 294 | 99 |
| 2022 | 440 | 148 | 285 | 111 |
| 2023 | 104 | 26 | 60 | 16 |
| 2024 | 440 | 136 | 265 | 104 |
| 2025 | 410 | 164 | 281 | 127 |
| 2026 | 312 | 220 | 242 | 185 |

The enacted-number tier can resolve a citation only to a vote that is both numbered and linked: 127 in 2025 and 185 in 2026. The 269 votes read from video in 2026 carry no number (P4).

Stored minutes texts (P6): `minutes_texts` holds 44 Birmingham texts, 8 for 2025 meetings and 36 for 2026. 43 of the 44 hold 20 or more standalone `RESOLUTION NO.` or `ORDINANCE NO.` heading lines (2025: 23 to 106 a text; 2026: 0 to 188, one text with none).

What marks the appendix (session's reading of three saved texts, `minutes-2009.txt`, `minutes-2010.txt` and `minutes-2014.txt` under `docs/research/2026-12-19-summary-recheck/sources/`, then counted in all fourteen texts on disk). The appendix opens with the line `Appendix to the Minutes of <date>` followed by `Full Text of Resolutions, Ordinances and Zoning Ordinances`, after the adjournment; in `minutes-2010.txt` the first instrument after it is headed `Resolution No: 1896-26`. The heading count of P6 does not separate texts with an appendix from texts without: the nine minutes PDFs fetched for section 3 (meetings of 2024-09-10 to 2026-02-17) hold 22 to 128 standalone headings each and none holds the appendix line. All five texts saved by the earlier research (meetings of 2026-09-01 to 2026-09-29) hold the line; in four of them 31 to 93 heading lines follow it, and in the fifth (clip 2008) the line is the last of the text and nothing follows.

Not measured: how many of the 44 stored texts hold the appendix line, by year. P6 counted heading lines, not that line, and the texts themselves were not exported. What can be said is 5 of 5 for September 2026 and 0 of 9 for the sampled meetings up to February 2026.

## 5. Holdover declarations, linked and unlinked

Source: P7, all Birmingham minutes votes of every year.

| Pattern in `raw_text` | Votes | Linked | Unlinked |
|---|---|---|---|
| `unanimous consent` | 5,275 | 2,737 | 2,538 |
| held, laid, carried (and so on) `over` | 91 | 63 | 28 |
| both | 60 | 37 | 23 |

Which pattern is the declaration (session's reading). The plan asked for ten matching passages from the export; the export's 722 minutes votes hold seven that match `over` (six of them match both), so all seven were read, with the vote before one of them.

`unanimous consent` alone is not the declaration: it is in the standing sentence of the consent agenda ("unanimous consent having been previously granted") and matches more than half of all minutes votes.

The declaration has two wordings, both in the minutes of 2026-05-26. One, from vote 12206: "the Presiding Officer declared the ordinance not adopted due to the item being an item of permanent operation and therefore needing unanimous consent to be adopted at it's first reading. *The item was held over to the meeting of June 2, 2026 for a second reading." The other, from vote 12219: "the Presiding Officer declared the ordinance not adopted and held over to the regular meeting on Tuesday, June 2, 2026 at 9:30 o’clock a.m. due to not receiving unanimous consent for immediate consideration on its first reading as an item of permanent operation." A third wording matches the same patterns and is not a declaration: the recital at the later meeting, "which was introduced for a first reading at the regular meeting on Tuesday, May 26, 2026 ... and which was held over to the regular meeting on Tuesday, June 2, 2026 ... due to not receiving unanimous consent was called by the Presiding Officer" (votes 12270 and 12271, and vote 1737 in a form without "unanimous consent").

So `both` is the nearest of the three patterns, and it is still not a count of declarations, for a reason the statement could not see: `raw_text` is a window of about 1,800 characters around the tally, which opens with the end of the vote before and is cut soon after "declared". Of the seven read, three hold a declaration that belongs to the vote before them (12206, 12207, 12219), two of those also hold or begin their own, one holds only the start of its own (12218, cut at "due"), and three are the later meeting's recital. Vote 12205, the first-reading vote on the Section 8 parking ordinance, was held over and matches no `over` pattern, because its window ends at "therefore needing unanimous c". Vote 12207 matches and is an unrelated ordinance that passed.

The figures above are therefore upper and lower bounds on nothing in particular; the true count of holdover declarations, linked or not, was not measured and cannot be from `raw_text` as stored. In the export the four passages that hold a declaration (12206, 12207, 12218, 12219) are all from one meeting, 2026-05-26; vote 12219 (the Section 10 ordinance's unanimous-consent vote) has no active item link and the other three are linked.

## 6. Search cards with `refers_to` and with identifiers, and the 50 read

Source: P8 for the counts; `d91-identifiers.jsonl` and `m1_measure` line 4 for the reading.

858 cards, for meetings of 2025-10-28 to 2026-12-08. 89 carry a `refers_to` sentence. 546 carry at least one identifier, 640 identifiers in all.

Fifty identifiers were drawn in the order of an MD5 of item id and position (36 of kind `agenda_number`, 6 `case`, 3 `resolution`, 3 `ordinance`, 2 `other`) and each was read against the agenda text and against the transcript segments in the card's reach. 40 are in both, 7 in the agenda only, none in the transcript only, and 3 in neither.

What "in the agenda" rests on: for 19, the stored title or description; for 12, the agenda PDF's text (10 from this directory's `sources/`, 2 from the earlier research's); for 16, all of kind `agenda_number` on rows ingested from the PDF whose agenda was not fetched, the stored `item_number` column, which ingest took from the PDF's marker. All 16 of those are also in the transcript, so no verdict rests on the column alone. Two identifiers (`SUB 25-97`, `Amendment No. 772`) are on items whose stored title is cut before the fact; the agenda PDF holds it.

The three in neither are all of kind `agenda_number`, and all are on chapter markers that are not agenda items: `Item 1` on the invocation and `Item 3` on the roll call of clip 1973 (2026-04-14), and `Item 3` on the public hearing chapter of the budget hearing of 2026-06-03 (clip 1986). In each the value equals the stored `item_number`, which for an archived clip is the position of the chapter marker in the video player and not a number the agenda prints; the agenda of clip 1973 prints `ITEM 1.` and `ITEM 3.` on other business. Nobody says the number in the segments in reach. The agenda of clip 1986 was not fetched, so that one verdict rests on the stored rows and the transcript.

No resolution, ordinance or case number among the 50 was found in neither. The trigger of debt row `D91` is a value found in neither source, and three were found; what that fires and what the row should say is Milestone 3's to write.

## 7. The `view_id=2` and `view_id=6` listings

Source: `data/lineage/listing/view2.html` (1,492,038 bytes) and `view6.html` (2,718,595 bytes), fetched on 2026-12-21 UTC; `m1_measure` line 3.

Both pages list the same 1,047 clips; no clip is in one and not the other. Each links 1,003 agendas and 908 sets of minutes, with its own `view_id` in the links. The page for view 2 is titled "Birmingham, Alabama - Birmingham City Council" and the page for view 6 "iframe View": the same archive in another layout. The address the research gave for view 6 works and adds no meeting.

## 8. Database size against 1 GB

Source: P9. 437,958,335 bytes, 418 MB, 40.8 percent of the 1 GB volume, on 2026-12-21. The largest relations are `agenda_items` (163 MB), `ai_response_cache` (62 MB), `transcript_segments` and `agenda_item_badges` (38 MB each), and `votes` (23 MB).

## Two further statements

Vote results (P5). Production holds `passed` (9,961 from minutes, 257 from video), `failed` (285 and 7) and `unknown` (5, video only). There is no `tabled`, which the research said was one of three values.

The benchmark rows as stored (P10). All fifteen ids exist. Items 58824 and 58874 (the Kelvyn Felder pair) are cut at 256 and 255 characters with no description; 58874's stored text reaches "to recall from the Mayor Ordinance No. 26-50," before the cut. The parking items (58893, 58894, 58990, 59025, 59026) and the Huffman Road items (61883, 62781) carry descriptions. Items 62832 and 62881 are on meeting 2613, `event-2713`, typed `committee` and dated 2026-10-26, and repeat items 62781 and 62830 of the council meeting of 2026-10-13 at the same item numbers and title lengths. The two weed-lot items are stored at the meetings of 2026-11-03 (63109) and 2026-11-10 (63166), each a resolution naming 136 properties.

## How the links were obtained and graded

The prototype is `scripts/spikes/lineage/` (`fingerprints.py`, `link.py`, `check_grades.py`). It was run by Milestone 2 on 2026-12-21 UTC against a throwaway database loaded from the export, and what `link report` printed is saved whole as `prototype-report.txt`. It read 6,607 items of 121 council meetings of 2025 and 2026 and proposed 98 links: 86 at tier 1, 6 at tier 2 and 6 at tier 3, with 2 `related` rows. The hand grades are in `grades/`, one verdict with quoted evidence per pair, and `venv/bin/python -m scripts.spikes.lineage.check_grades`, run again by Milestone 3, printed:

    grades: tier1 60 graded: 45 same_matter, 0 related, 2 different, 13 partial, 0 unreadable; quotes 120 of 120 found
    grades: tier2 6 graded: 6 same_matter, 0 related, 0 different, 0 partial, 0 unreadable; quotes 12 of 12 found
    grades: tier3 6 graded: 4 same_matter, 0 related, 2 different, 0 partial, 0 unreadable; quotes 12 of 12 found
    grades: unlinked 60 graded: 12 same_matter (missed), 0 related, 48 different, 0 partial, 0 unreadable; quotes 120 of 120 found
    grades: largest-matter 6 graded: 6 same_matter, 0 related, 0 different, 0 partial, 0 unreadable; quotes 12 of 12 found

Those lines are the grader's verdicts as committed, and the grades files were not edited after the spot-check. The operator's spot-check, `grades/spot-check.md` (operator step O2, 2026-12-21 Central), overturned no `same_matter` or `different` verdict and gave a verdict to each of tier 1's 13 `partial` pairs: 10 the same matter and 3 different. Where the two differ, the counts below are the operator's, and each table says so.

Three rules were added to the prototype by the Milestone 2 session before any sample was drawn, and every count below is with them: a second way of reading the number a vote enacted (the vote's stored `resolution_number`, beside the plan's reading of `raw_text`); the rule that an item counts as enacted under a number only at a meeting of the year the number carries; and cutting the agenda's closing note off the last item of an agenda before its fingerprints are read.

## 9. Graded links by tier and method

Tier 1: 86 links proposed, 60 graded.

| Method | Proposed | Graded | Same matter (grader) | Different (grader) | Partial (grader) | Same matter (operator) | Wrong (operator) |
|---|---|---|---|---|---|---|---|
| `case_id` | 77 | 51 | 38 | 0 | 13 | 48 | 3 |
| `enacted_number` | 6 | 6 | 4 | 2 | 0 | 4 | 2 |
| `held_over_code_section` | 3 | 3 | 3 | 0 | 0 | 3 | 0 |
| `held_over_same_text` | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Tier 1 | 86 | 60 | 45 | 2 | 13 | 55 | 5 |

`case_id`. The 13 `partial` pairs are all weed-lot lists of EEN cases. Ten are a declaration and the later abatement resolution of the same batch, every case of the later list being on the earlier one (for example items 59093 and 60598: all 200 of the later item's cases are among the earlier item's 252); the operator counts these as the same matter. Three join different batches through one property declared twice (items 63166 and 66528, 61608 and 66528, 62782 and 66528); the operator counts these as wrong. No graded `case_id` link on a zoning, subdivision or vehicle case is wrong. Of the 16 `case_id` links proposed on EEN cases, 3 share exactly one case (the plan's Surprises, Milestone 2).

`enacted_number`. All six proposed links were graded. Five were made only by the stored-column reading and one by both readings (items 652 and 61040, right). The two wrong links, items 1173 and 1673 and items 404 and 1673, both rest on vote 1378: its passage is headed "RESOLUTION NO. 1970-25" and amends "Resolution No. 970-25", and its stored `resolution_number` is `970-25`, the number it cites. The spot-check confirmed in `src/docket/analysis/minutes_parser.py` that a vote's `resolution_number` is the last number matched in the text before the vote, so an amending resolution that cites the number it amends after its own heading stores the cited number; the fault is the stored column's and is not a single bad row.

`held_over_code_section`. Three links, all right; the two parking links each chose the right one of two sibling ordinances that carry the same note. The note was read from only 3 items of the export, because it is printed at the end of an item and archived clips store titles cut at about 255 characters. `held_over_same_text` made no link.

Tier 2, `code_section_90d`: 6 proposed, 6 graded, 6 the same matter. All six are in two benchmark chains (the two parking ordinances and the short-term rental ordinance), so the tier has been graded on no pair the benchmarks did not already name.

Tier 3, `card_refers_to`: 6 proposed, 6 graded, 4 the same matter and 2 wrong. One wrong link (items 58979 and 59096) matched the card's name variant `CAB` inside a word of a weed-lot list; the other (items 52 and 363) matched a public speaker's name at two different zoning hearings. Of 89 cards with a `refers_to` sentence, 74 on council items name no date the rule reads and 8 name a date on which no item shares a name.

Related rows: 2, both by the stored-column reading; neither was graded as a link, since a `related` row joins no matter.

## 10. What the prototype missed

Sixty unlinked pairs were drawn from 123 candidates (pairs of items at different council meetings within 90 days that share at least three rare words and have no link). 12 of the 60 are the same matter and were missed; 48 are different, 27 of them two weed-lot lists that share street or subdivision names (the grader's count; the operator's session did not check it).

Six misses are an item that amends or rescinds a numbered resolution whose enacting item is in the export, where the number resolved to no vote (items 75 and 60725, 62163 and 63035, 61574 and 61905, 60883 and 61137, 59207 and 60540, 58852 and 59004).

Six are the same item printed again one to six weeks later (items 60646 and 61038, 62989 and 63231, 60894 and 60972, 60714 and 61142, 62990 and 63084, 2267 and 2693). The grader marked five of them as inferred, neither text referring to the other, and the sixth as resting on a WITHDRAWN mark. The spot-check corrects one note: item 60972's stored text ends "(Delayed one (1) week from July 28, 2026, to August 4, 2026)", so the miss of items 60894 and 60972 is of a pointer the city printed. Across the export's 6,665 items the stored text holds "Held Over from" on 3, "(Delayed ... from" on 1 and "(Deferred from" on 1 (the operator session's count), so widening the pointer rule adds 2 items as the text is stored today.

One pair the grader left to the operator stays `different`: items 61212 and 62033, a licence transfer and a new licence for one premises, neither text naming the other.

## 11. The five benchmark chains

`link benchmarks` printed `MERGED SIBLINGS` for no chain in any of the three groupings, so the second half of the stop condition is not met. The text read and the true grouping of each chain are in `grades/benchmarks.md`.

| Chain | Tier 1 alone | Tiers 1 and 2 | Tiers 1 to 3 |
|---|---|---|---|
| 1. Parking fines and its sibling | missed | joined as expected | joined as expected |
| 2. The Kelvyn Felder ordinance | joined as expected | joined as expected | joined as expected |
| 3. Huffman Road rezoning | joined as expected | joined as expected | joined as expected |
| 4. Short-term rentals | missed | joined as expected | joined as expected |
| 5. Weed lots (kept apart) | joined as expected | joined as expected | joined as expected |

Chains 1 and 4 are missed at tier 1 because the first appearance carries no pointer: the held-over note joins the second reading to the first reading a week before and nothing on that agenda points further back. Tier 2's shared code section joins them. Chain 2 is joined at tier 1 only by the stored-column reading of the enacted number; under the plan's own reading of `raw_text` it is not joined at tier 1, and the minutes that print the number were adopted 69 days after the recall was heard. Chain 5's two items are kept apart, and item 63166 nevertheless sits in a matter of four that joins three different batches through two properties declared twice (section 12).

## 12. The largest matter

Tier 1 alone gives 48 matters: 37 of two items, 5 of three, 3 of four, 2 of five and 1 of six. Tiers 1 and 2 give 48 (largest 6); tiers 1 to 3 give 51 (largest 7). No matter has more than ten items.

The largest, read member by member in `grades/largest-matter.jsonl`, is one rezoning case, `ZAC2026-00002`, stored as six rows at three meetings: items 360, 361, 58820, 58821, 58829 and 59099. All six are the same matter. Two pairs of the six are second rows of one agenda item in one meeting (360 and 361; 58820 and 58821, the second marked WITHDRAWN), so the matter has six rows and four appearances. The spot-check confirmed six such pairs of rows in the export (360/361, 721/731, 50/52, 1669/1671, 3673/3674, 1436/1438).

A matter of four is wrong: items 61608 and 62782 (the batch declared 2026-09-08 and its abatement), 63166 (declared 2026-11-10) and 66528 (declared 2026-12-01), joined because 66528 shares one case with the first two and another with 63166. It is the three wrong `case_id` links of section 9 seen as a group.

Before the agenda's closing note was cut, the largest tier 1 matter had 9 items and held an expense-accounts resolution among weed-lot batches; 15 council items are stored with that note after their own text.

## 13. Links a week

Over the 102 ISO weeks that hold a council meeting: tier 1, median 0 links a week and at most 9; tier 2, median 0 and at most 2; tier 3, median 0 and at most 1; cases not linked that name a pointer the city wrote (an ambiguous or unresolved held-over note, an ambiguous `refers_to`), median 0 and at most 0. With 98 links in 102 weeks, a person reading every proposed link would have read about one a week, and nine in the heaviest week. The figure is small because the prototype proposes little, not because little is linkable: section 10 found one same-subject pair in five to be a missed link.

## 14. Enacted numbers: unresolved and late

Of 140 instrument mentions with a same-matter verb, 6 became links. 90 name a 2025 or 2026 number and resolved to no item (`enacted_number_unresolved_in_window`); 44 name an earlier year (`enacted_number_outside_window`). 19 mentions found a vote whose passage names the number at a meeting that is not of the number's year, and made no link under the year rule; each is also counted in the unresolved lines. Of mentions with role `cites`, 24 in the window and 247 outside it resolved to no item.

Why so few resolve. 83 of the 121 council meetings have any minutes vote, and the last council meeting with one is 2026-09-29. The plan's reading of `raw_text` finds a number in 135 of the export's 722 minutes votes and the stored column holds one for 384 (Milestone 2's count, plan Decision Log); the stored column is the one that stores a cited number in place of the vote's own. Six of the twelve misses of section 10 are this kind.

How late. Of the 6 `enacted_number` links, 4 rest on minutes adopted after the citing item's meeting, by 27, 48, 48 and 69 days (median 48); the other two rest on minutes adopted 57 and 78 days before it. So four of six could not have been made on the day the citing item was heard.

Numbers cited with a same-matter verb by three or more items: `O:97-183` (the business licence schedule) by 6, `R:970-25` by 6, `O:15-133` (the zoning ordinance) by 5, and `R:2220-25`, `R:357-26` and `R:844-25` by 3 each. Co-citers are not linked to each other; the two wrong `enacted_number` links are two of the six items that amend `R:970-25`, joined to a third that also amends it.

## Stop condition met

The condition. The operator's outline stops the freezing of rules if tier 1 is wrong on more than 1 of its 50 graded links, or if any benchmark chain merges siblings. The first is met: tier 1 is wrong on 5 of 60 graded links by the operator's verdicts (the grader's own verdicts give 2 wrong and 13 `partial`, which already exceeds the limit). The second is not met (section 11). The condition is met whichever reading of enacted numbers is counted: setting aside the five graded links that only the stored-column reading made leaves 55 graded links, 3 of them wrong.

The operator's direction, in `grades/spot-check.md`, is a strict stop: no linking rule is frozen, the per-method results are still written up, the go or no-go for "fix the record" is given on its own evidence, and linking is tested again after that work lands. No decision record on same matter against related is written, because none is written when rules are not frozen; the operator's decisions on that question stand in the plan's Decision Log as the rules the prototype was graded under.

What the wrong links had in common. Neither kind is a wrong reading of the identifier in the item's own text.

- The three wrong `case_id` links take one shared property for a shared batch. A weed-lot item lists hundreds of cases, a property can be declared in more than one batch, and "share at least one case ID" then joins batches that have nothing else in common. The rule fits an item that carries one case and does not fit a list.
- The two wrong `enacted_number` links take a vote's stored `resolution_number` for the number the vote enacted, and vote 1378 stores the number its passage amends. The rule is right about the items' text and wrong about the stored record it resolves through.

What is not frozen, and what the grading says about each, for the rethink. Nothing below is a rule.

- `case_id` on a single case (ZAC, SUB, NOP): no graded link wrong.
- `case_id` on weed-lot lists: right when the later list is a subset of the earlier, wrong when two lists share an isolated case. The operator confirmed the grading rule for shared case identifiers with that refinement. A rule that tells the two apart has not been written or graded.
- `enacted_number`: 4 of 6 right; unusable through the stored column as it is, and the plan's own reading resolves 1 link.
- `held_over_code_section`: 3 of 3 right, on the only 3 items whose stored text holds the note.
- `held_over_same_text`: no link made, so nothing measured.
- `code_section_90d`: 6 of 6 right, all inside two benchmark chains.
- `card_refers_to`: 4 of 6 right; both wrong links come from matching a name inside other text.

Fix the record: go, on its own evidence. The measurements say linking is limited first by what is stored, and that what is missing is in the city's documents.

- The agenda PDF holds the text. 27 of 30 sampled agenda PDFs parse cleanly and 1,611 of 1,680 counted stored rows are found in them (section 2); 2,584 of the export's 6,665 items are stored cut with no description, and 302 rows of archived council meetings are a marker with no text (section 1).
- The pointers the city prints are past the cut. The held-over note is read from 3 items in two years; "Delayed" and "Deferred" notes are stored on 1 item each (section 10).
- Three faults of the stored rows each made a link that is about the record and not the matter, or would have: the agenda's closing note stored on the last item of 15 agendas; an item stored with the whole of the next item after it where the next marker is written `CONSENT ITEM 52 .` (item 60597, plan Surprises, Milestone 2); and one agenda item stored as two rows in one meeting (six pairs).
- A vote's `resolution_number` stores a cited number in place of the vote's own. This must be corrected before any link is resolved through it: both wrong `enacted_number` links and the eight links the year rule removed come from it.

Whether "fix the record" must include a reader of enacted numbers: yes, as far as correcting which number a vote is stored under, since 90 in-window citations resolve to nothing and six of twelve misses are of this kind. Whether it needs a reader of the appendix that prints full texts is not shown: how many stored minutes hold the appendix was not measured (section 4), and minutes arrive a median of 48 days after the citing meeting, so no reader of minutes makes these links on the day.

Whether "fix the record" must include a reader of HTML minutes: not shown. One of ten sampled sets of minutes is HTML and has no stored votes (section 3); in that range 77 meetings have a minutes link and 73 have stored minutes votes, so at most 4 of the 77 lack them. That is a count to take before building a reader, not a reason to build one.

Link and show: no-go. It waits on the rethink of the two tier 1 rules above and on a fresh test of linking after "fix the record" lands, graded on a new draw.
