# Results: item lineage measurements

Plan `birmingham-matter-linking-measured`. This file is written in stages. Milestone 1 (2026-12-21 UTC) wrote the production figures below; the prototype's links, their grades and the decision are added by the later milestones and are not here yet.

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
