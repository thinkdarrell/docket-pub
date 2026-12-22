# 0153 — An archived item's text is the agenda PDF's, written onto the row that exists, never by deleting and re-ingesting

## Decision

The title and description of a stored Birmingham agenda item of an archived meeting are brought into agreement with the city's agenda PDF by writing the PDF's text onto the existing row, one guarded statement per meeting. No `agenda_items.id` changes; a row keeps its `external_id`, `item_number`, video time, status and AI columns, and its title keeps the clerk's marker and note, as stored, in front of the agenda's title. A row is written only when its own marker's number and its own text both agree with a PDF item; a row that does not match is left as it is and listed, never written on a guess.

## Rationale

For most archived council meetings of 2024 to 2026 the stored title was the video player's label, cut at about 255 characters, with no description (1,480, 1,917 and 667 such titles on production on 2026-12-21). The city publishes the whole text in the agenda PDF of the same meeting.

The obvious alternative is to delete a meeting's items and ingest them again from the PDF, which `scripts/reset_agenda_items.py` does for another purpose. It gives every item a new id. Vote links, badges, transcript segments, search cards, hearing links, coverage links and audit rows all point at an item's id, and so does every address `/al/birmingham/items/<id>/` a reader has saved or a search engine holds. Writing onto the existing row loses none of it.

The marker and the clerk's note stay at the start of the title because Wave 0 (`src/docket/ai/wave0.py`) reads a withdrawal from the start of the title (`CONSENT ITEM 22. WITHDRAWN`), and because the note is the clerk's record of what happened on the video, which the agenda does not hold. `item_number` is not changed on a row that came from the player, where it is the row's position in the player's list: it orders the meeting page and feeds the matcher's item-number tier, and changing it on about 4,000 rows is a change of its own (`D91` in `docs/DEBT.md`).

The match is by the number in the row's own marker and then by text (the first 40 letters and digits of the PDF title must be in the stored text, and the two must agree to the end of the shorter). Number alone would write the wrong text when the clerk renumbers; text alone cannot place a row that is only a marker. A fuzzy or renumbering match was weighed and declined: the rows that differ are a clerk's amended wording or an item added on the floor, where the PDF's text over the clerk's would be a guess. On production on 2026-12-22 a read-only dry run over 169 meetings left 89 of 5,708 marker rows unmatched (1.56%), every one read and found to be of those two kinds. The run stops, writing nothing, above 5% over the window and skips a single meeting above 25%, so a wrong or replaced PDF shows as a refusal and not as wrong text.

The write is one `UPDATE ... FROM (VALUES ...)` per meeting (decision `0026`), guarded on the title and description the plan read, so a row another hand changed is left alone and a second run changes nothing. A newly archived clip that never was an upcoming meeting is given the same result at ingest by the same rule, so the stored record does not depend on which path a meeting took. `docs/specs/item-text.md` states the behaviour.

## Date

2026-12-21, the author of plan `birmingham-items-match-city-documents` (Claude) with the operator's answers of that day; revised the same day after a team review; built by the plan's M1, M3, M4 and M5 on 2026-12-22.

## Status

accepted
