# Item text

Where the title and description of a Birmingham agenda item come from, how the agenda PDF is read, how the text of an archived meeting's stored rows is brought into agreement with the agenda PDF, and how rows that are one agenda item become one row whose retired address still answers. Present tense. Birmingham's meetings come from Granicus (`src/docket/adapters/granicus.py`); a CivicClerk city's items are in `docs/specs/civicclerk-ingest.md`. The video time and chapter id of an item are in `docs/specs/video-links.md`, the vote's number in `docs/specs/votes.md`, and the operator's order for the stored rows of 2024 to 2026 in `docs/runbooks/birmingham-fix-the-record.md`. Decisions `0153` and `0154` say why.

The operator's steps of that runbook were run on 2026-12-22 and 2026-12-23 (its Record), so production's stored rows of archived meetings of 2024 to 2026 hold the agenda's text where a row was matched; the rows that were not are `D241` of `docs/DEBT.md`.

## Where an item's text comes from

Ingest stores a meeting's items once (`_ingest_agenda_items` in `src/docket/services/ingest.py`, `ON CONFLICT (meeting_id, external_id) DO NOTHING`) and never rewrites their text afterwards. What it stores is what the adapter's `fetch_agenda_items` returns, cleaned and enriched by `enrich_agenda_item` (`src/docket/services/enrichment.py`: the cleaned title, sponsor, dollar amount, topic and two scores). There are three ways a Birmingham meeting gets its items.

An upcoming meeting (external id `event-<n>`). The adapter downloads the agenda PDF named by `meetings.agenda_url`, turns it to text with `extract_text_from_pdf` and parses it with `parse_agenda`. Each item has the printed number as `item_number`, a title (the body up to the first `(Submitted by` or `(Recommended by`), the whole body as `description`, the id `event-<n>-<number>` and no video time. The agenda's minutes-approval line is stored as an un-numbered item.

A clip that was an upcoming row. When the upcoming row becomes a clip (an all-digit external id), its items are already stored and are not fetched again; the video-time backfill gives them their times and chapter ids (`docs/specs/video-links.md`).

A clip that never was an upcoming row. `fetch_agenda_items` reads the player page's index points (`fetch_index_points`: one request, the adapter's pause) and, when the meeting has an agenda link, downloads and parses the agenda PDF through the same helper the upcoming path uses (`_read_agenda_pdf`: one more request and its pause). When the PDF gives at least one item, the points are matched to the PDF's items by the rule below, each point standing as a stored row with no description, and the adapter returns, in the player's order:

- for the first point matched to a PDF item (`matched_text`, or `matched_number_only` for a point that is only a marker), one item with the agenda's title, body and consent flag, the point's time, the chapter id as `external_id` and the printed number as `item_number`. When the point's label carries a clerk's note (words before the marker, or after it, such as `WITHDRAWN`), the title is the label as the clerk wrote it up to the point of agreement, followed by the agenda's title, so a withdrawal marked on the video is still read from the start of the title. A later point matched to an item already taken is not returned; when the first point's label carries no note and a later one's does (the clerk opens an item and later marks it `CONSENT ITEM 2. WITHDRAWN`), the item's title takes the first such note, and keeps the first point's time and chapter id. The INFO line counts the later points left out and how many gave a title its note.
- for a point that carries an item marker and matches no PDF item (`not_in_pdf`, `addendum_bare`, `text_differs`, `tail_differs`), the player row: the label as title, no description, the point's position as `item_number`, the chapter id and the time. This keeps an item the council added on the floor and keeps a clerk's reworded item under the clerk's words. For the last two outcomes the PDF item of that number is not returned as well. A PDF item whose own title is empty is withheld and its point stays a player row.
- for a point with no item marker whose label begins with a number and a full stop after at most three words (`ADDENDUM 54.` and its text, an item added on the floor that the clerk labels without the word ITEM), the player row as above. `leading_marker` is not widened: the rule is the adapter's alone, and the backfill's match and the merge still read such a stored title as `not_an_item`.
- for any other point with no item marker (`ROLL CALL`, `ADJOURNMENT`), nothing.
- after the player's, in the agenda's order, each PDF item no point names, with the id `agenda-<clip>-<number>` and no time, and last the agenda's minutes-approval line with the id `agenda-<clip>-minutes-approval`.

The clip keeps its player rows exactly as the player gives them, and the adapter logs `clip <clip>: player rows kept: <reason>` at INFO, when there is no agenda link, the agenda fetch fails, the body is not a PDF, the PDF cannot be read, the parser finds no item, or the PDF prints one number twice. Otherwise it logs the counts of each kind returned. A player page with no index point and a readable agenda gives every agenda item with no time.

## The marker and where a body ends

`parse_agenda` in `src/docket/analysis/agenda_parser.py` finds an item by its marker: an optional `ADDENDUM` (or the clerk's `ADDENUM`), then an optional `P` (only when the character before it is not a letter or digit) or `CONSENT`, then an optional `(ph)` with spaces allowed inside the brackets, then the word `ITEM` in capitals, the number, and either a full stop after any spaces or, with no stop, the end of the line or of the text. The parts of the prefix are separated by spaces and tabs only, so a prefix never reaches back over a line break; case is ignored in the prefix and not in the word `ITEM`; the marker is not anchored to the start of a line. So `P ITEM 6.`, `(ph) ITEM 2.`, `P(ph) ITEM 1.`, `CONSENT (ph) ITEM 2.`, `ADDENDUM ITEM 76.`, `CONSENT ITEM 52 .` and a `CONSENT ITEM 28` alone on its line are each one marker, the whole prefix belongs to the marker and is not left on the item before, and `pursuant to Item 5. The Director` inside a body is not a marker. `is_consent` is true when the prefix holds the word CONSENT.

An item's body runs to the next marker, less what belongs to no item. After page-header lines are removed, the body stops at the first line that is exactly one of the clerk's closing headings (`OLD AND NEW BUSINESS`, `PRESENTATIONS`, `REQUEST FROM THE PUBLIC`, `ADJOURNMENT`, `REGULAR MEETING OF THE COUNCIL`) or that begins `NOTE: The following matters were withdrawn`; then trailing lines that are empty or exactly one of the section headings (`INTRODUCTION AND FIRST READING OF ORDINANCES AND RESOLUTIONS`, `CONSIDERATION OF ORDINANCES AND RESOLUTIONS FOR FINAL PASSAGE`, `CONSIDERATION OF CONSENT AGENDA`, `COMMUNICATIONS FROM THE CITY CLERK`, `ADDENDUM`) are dropped. The lists are fixed (`_CLOSING_HEADINGS`, `_SECTION_HEADINGS`): a body that ends in a line of capitals that is not on them keeps it, a section heading's words in the middle of a body are kept, and a `NOTE:` of another kind is the item's. Items on an addendum page after the closing note are still found.

Known residue: a marker with scanning damage in front of it (`ONSENT ITEM 12.`) is found, and the damaged characters stay on the body before.

## The two shapes of stored row

An archived council meeting (all-digit external id, `meeting_type = 'council'`) holds rows of two shapes, and after the third path above one meeting can hold both.

A player row has a title that begins with a marker as the clerk typed it on the video (`CONSENT ITEM 13.`, a line break, then text that Granicus cuts at about 255 characters), the chapter id as `external_id`, and its position in the player's list as `item_number`. Before its text is matched it has no description.

A PDF row has a title with no marker, a description, and the printed number as `item_number`.

`item_number` therefore means two things, and nothing renumbers a player row: a position can equal a printed number of the same meeting. `_backfill_video_timestamps` groups a meeting's rows by `item_number` and leaves a chapter id unwritten, with the warning `item number <n> is on 2 rows`, when two rows share one; the item-number tier of the vote matcher reads the same column (`D91`), and for that reason is not asked for an archived meeting, where the column of a player row is a position (`docs/specs/votes.md`, "Headings, hidden links and votes with no item").

## The match

`src/docket/analysis/agenda_match.py` holds the rule, with no database and no network. `leading_marker(title)` reads the marker from a stored title's first line: the agenda's marker as the clerk types it on the player (the word ITEM in any case, a `#` before the number, the stop optional, ADDENDUM before the marker or after the number at the line's end), found after at most 40 characters of anything (`AFTER TABLE P  ITEM 29.`). `ADDENDUM 54.`, with no word ITEM, has no marker.

`match_rows(stored_rows, parsed_items)` gives each stored row of one meeting one outcome:

- `not_an_item`: no leading marker and no description (`ROLL CALL`). Left alone and not counted. The test is `is_heading`, which the vote matcher also asks, so that no vote is linked to such a row (`docs/specs/votes.md`, "Headings, hidden links and votes with no item").
- `pdf_row`: a description and no leading marker. Matched to the parsed item whose number equals the row's `item_number`; when the PDF has no such number the row keeps the outcome with no item and is not changed.
- A row whose title begins with a marker takes the marker's path whether or not it has a description, so a row whose text was already written is matched to the same item again and nothing changes:
  - `not_in_pdf`: no parsed item has the marker's number.
  - `addendum_bare`: only a marker, and the marker says ADDENDUM.
  - `matched_number_only`: only a marker (no letter or digit follows it).
  - Otherwise the stored text after the marker and the parsed title are reduced to lower-case letters and digits. `text_differs`: the first 40 such characters of the parsed title (all of it when shorter) are not in the stored text. `tail_differs`: they are, and the two do not agree from there to the end of the shorter. `matched_text`: they agree; stored text before the point of agreement is the clerk's note.

A parsed item no stored row has, in a meeting that has at least one PDF row and no row with a marker, is a missing item (an item the old parser swallowed into its neighbour). A PDF that prints one number twice is not matched at all.

`new_values` gives what a matched row would hold. For a matched player row the title is the stored title up to the point of agreement, byte for byte (marker, line break, note), followed by the agenda's title as ingest would clean it; for a bare marker it is the stored title less trailing white space, a line break, and that title. The description is the agenda item's whole body, and `is_consent`, `sponsor`, `dollars_amount` and `topic` are what ingest would store for the agenda item. For a PDF row all six columns are what ingest would store. A title is never written empty.

## The dry run and its two thresholds

`src/docket/services/agenda_text.py` owns the reads and the write; `scripts/match_agenda_text.py` is its command line. `fetch` downloads the agenda of each archived council meeting of a window into a cache (`data/archived_agendas/text-backfill`, ignored by git), one request at a time with at least two seconds after each, never asks twice for a file it has, and records a meeting it could not fetch in a `.skip` file. `dry-run` reads the stored rows in a read-only transaction, matches each meeting to its cached text, prints the totals, saves every old and new value with `--out`, and writes nothing.

A meeting is planned or skipped, with a reason: `no agenda`, `fetch failed`, `not fetched`, `no stored items`, `no marker found in the text`, `number twice in PDF`, `unmatched share above 25%`. The unmatched share is the rows with outcome `not_in_pdf`, `addendum_bare`, `text_differs` or `tail_differs` over the rows with a leading marker. A single meeting whose share is above 25% (`MEETING_SKIP_SHARE`) is skipped and listed; when the share over every compared meeting of the window is above 5% (`UNMATCHED_STOP_SHARE`) the plan's `stop` is true, the script prints `STOP: unmatched share <x>% is above 5%` and exits 4, and `apply` writes nothing.

## What the apply writes and never writes

`apply` recomputes the plan from the cache and the database, prints the dry run's lines, and writes only with `--yes`. It refuses when the plan says stop and when the database is larger than 800 MB (`MAX_DATABASE_BYTES_TO_START`), and reads the size again before every meeting, stopping there when it is above. It works meeting by meeting, newest first, one transaction each: one `UPDATE agenda_items ... FROM (VALUES ...)` that sets `title`, `description`, `is_consent`, `sponsor`, `dollars_amount` and `topic` on the planned rows of that meeting, guarded so that a row is written only while it still holds the title and description the plan read; then one insert per missing item (`agenda-<clip>-<number>`, the printed number, no video time, `ON CONFLICT DO NOTHING`). A value the agenda's text does not give is written empty, and the dry run lists each such value by row first. A second apply changes nothing. A fault in one meeting rolls that meeting back and the run goes on. Each meeting written is one JSON line in the `--applied` file.

It never changes an existing row's `id`, `external_id`, `item_number`, video time, `processing_status` or any AI column, and nothing that points at a row is touched. The search vector follows the new text by the row trigger, with no separate step. The headline and summary of a changed row are still the ones written from the old text until the row is re-queued; `docs/specs/item-summaries.md` ("Rows whose text the agenda backfill changed") owns that.

## One row for one item

The clerk sometimes places two or more markers on the video for one item, and each became a row. `find_groups(slug, since, until)` in `src/docket/services/item_merge.py` reads, in a read-only transaction, the items of the city's archived council meetings in the window and groups them by meeting and by the number in the title's leading marker. Within one number, rows agree when their descriptions are both present and equal byte for byte, or both absent (a description of white space is absent) with the same text after the marker: for a title of more than one line the marker's line is dropped and the rest compared, for a one-line title what follows the marker, both reduced to lower-case letters and digits. Every set of two or more rows that agree is a group. A number whose rows fall into more than one set is also listed as `same number, different text`, and sets are never merged with each other. A committee-typed or `event-` row is not read.

The survivor of a group is the withdrawn row when exactly one row is withdrawn (its `processing_status` is `withdrawn`, or `is_withdrawn_or_deferred` in `src/docket/ai/wave0.py` accepts its title); otherwise the row with the earliest video time (0 is a time, equal times go to the lower id, a row with no time loses to any row with one); otherwise the lowest id.

`merge_group(survivor_id, retired_ids)` is one transaction. It refuses, writing nothing, when the survivor is among the rows to retire, names no row, or a row to retire is in another meeting; a retired id that names no row is passed over, so a second merge of a group does nothing. For each retired row it saves the whole row, moves what hangs off it to the survivor, saves in `kept_back` whatever could not be moved because the survivor already had its like, records the redirect, and deletes the row:

- vote links move, except where both rows link one vote: the link kept on the survivor is the manual one, else the active one, else the one with the higher confidence, the survivor's own on a tie, and the other is saved;
- badges the survivor lacks move and the rest are saved; a batch row moves unless the survivor is in the same batch; the search card and the hearing link move when the survivor has none and are saved otherwise, and a hearing this merge left with no item is deleted (`move_item_link` in `src/docket/services/hearings.py`);
- the badge audit, status audit, transcript segments and minutes discrepancies are repointed; coverage links of type `agenda_item` are repointed, one that would collide being saved; the id is replaced in `meeting_events.agenda_item_refs`, the survivor named once;
- an earlier redirect that named the retired row as its survivor is repointed, so a chain ends at the last survivor.

The survivor is then touched once so its search vector takes a moved card. Its own title, text, status, AI lines, video time and chapter id are not changed: a clerk's note that was only on a retired row, and that row's AI lines, time and chapter id, are in the redirect record and on no live row.

`scripts/merge_duplicate_items.py --city <slug> --since <date> --until <date>` prints each group with its survivor and why, each number whose rows differ, and the totals, and writes nothing; it merges, group by group, only with both `--apply` and `--yes`. A group that faults is rolled back and printed, the rest are still merged, and the exit status is then 1.

## The redirect

`agenda_item_redirects` (migration `052_agenda_item_redirects`) holds one row per retired item: `retired_id` (the primary key, with no foreign key, since the row it names is gone), `survivor_id` (a reference to `agenda_items`, cascading on delete), `retired_row` (the whole retired row as JSON, without its search vector), `kept_back` (one list per table of the dependent rows that were not moved, each saved whole), and `created_at`. The table refuses a row that redirects an id to itself.

The item page `/al/<slug>/items/<id>/` (`item_detail` in `src/docket/web/public.py`) asks `item_merge.get_redirect(id)` when it finds no item. When that names a survivor the public query finds (so its meeting is not hidden) and whose meeting belongs to the city of the slug, the answer is 301 to the survivor's address; otherwise 404, as for an id that never existed. A retired id is not in the sitemap, which lists rows that exist. The route `/items/<id>/badges` has no redirect.

A merge is not undone by a command; the redirect record holds what is needed to restore a row by hand.

## Tests

`tests/unit/test_agenda_parser.py` (the marker forms, where a body ends, and three whole agendas under `tests/fixtures/agendas/`); `tests/unit/test_agenda_match.py` (every outcome and the values written); `tests/services/test_agenda_text.py` (the fetch, the plan, the two thresholds, the apply and its guard, the size refusal, the re-queue); `tests/unit/test_granicus_adapter.py` (`TestFetchIndexPoints`, `TestClipTakesItsItemsFromTheAgendaPdf`, `TestClipFallsBackToThePlayerRows`, `TestClipAgendaPdfRequestIsFollowedByThePause`, `TestEventMeetingBehavesAsBefore`); `tests/integration/test_052_migration.py`; `tests/services/test_item_merge.py`; `tests/web/test_item_redirect.py`.

## Known limits

- Titles before 2024 are not matched: the window the operator runs is 2024 to 2026 (`D239`).
- A row the match leaves alone keeps its cut title: an addendum item the agenda PDF does not hold, a clerk's reworded item, and every row of a meeting with no agenda, a failed fetch or no marker in its text (`D241`).
- A PDF row whose title holds the word `Item` and a number within the first 40 characters of its first line is read as a row with a marker; it is compared with the agenda item of that number, comes out `text_differs` and is left alone and listed. None was seen in the dry run of 2026-12-22.
- A bare `ADDENDUM ITEM <n>.` point whose number the agenda also prints is kept as a player row, the agenda's item of that number is stored with no time, and the next video-time backfill gives that item the addendum point's time. The dry run of 2026-12-22 counted no bare addendum marker in 169 meetings.
- An agenda item no point names has no time, so its meeting's player page is fetched on every ingest run until a point names it (`D102`).
