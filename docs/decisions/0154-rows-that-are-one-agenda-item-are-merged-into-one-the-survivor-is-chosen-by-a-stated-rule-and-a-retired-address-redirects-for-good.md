# 0154 — Rows that are one agenda item are merged into one, the survivor is chosen by a stated rule, and a retired address redirects for good

## Decision

Two or more rows of one archived council meeting whose titles begin with a marker of the same number, and whose descriptions are both present and equal or both absent with the same text after the marker, are one agenda item and are merged into one row. The survivor is the withdrawn row when exactly one row of the group is withdrawn (by status or by title), otherwise the row with the earliest video time, otherwise the lowest id. Every retired row is saved whole in `agenda_item_redirects`, with every dependent that could not be moved, and its address `/al/<slug>/items/<id>/` answers 301 to the survivor's for good. Rows of one number that do not agree are listed and never merged.

## Rationale

The clerk sometimes places two or more markers on the video for one item: it is opened, set aside, taken up again. Each marker became a row, so a reader saw one item two, three or four times in a meeting, each with its own page, votes and summary. The dry run of 2026-12-22 counted 86 such groups and 109 rows a merge would retire in 2024 to 2026.

The rule is on stored data, after the agenda's text has been written (decision `0153`): two rows that hold the identical agenda body under the same number are one item, which is the strongest evidence available without reading the PDF again. Merging by number alone was declined, because the clerk also reuses a number for a reworded item; such rows are shown to the operator and left.

The withdrawn row survives because withdrawal is the item's outcome and the page treats a withdrawn item differently; the title is read as well as the status because the merge runs before the AI re-run, when a row's status may not yet have caught up with its title. Otherwise the earliest video time survives so the item's video link opens where the council first takes the item up. The survivor's own title, status, AI lines, time and chapter id are not rewritten from a retired row; the retired row's are kept in the redirect record.

The obvious alternative to a redirect is to delete the duplicate and let its address answer 404. An item address is a public, permanent citation: it is in the sitemap, in search engines and in links readers saved, and "nothing shown to a reader may lose its link to the source" covers the links into docket.pub as well. The redirect table has no foreign key on the retired id, because the row it names is gone, and refuses a row that points at itself; a chain of merges ends at the last survivor. A merge is not undone by a command, which is why the script prints its plan and writes only with `--apply --yes`, and why the record holds the whole retired row and every dependent that was not moved: a row can be restored by hand. Where both rows hold a dependent of the same kind, the survivor keeps one by a stated order (for a vote link: manual, then active, then the higher confidence, the survivor's own on a tie) and the other is saved, not dropped. `docs/specs/item-text.md` states the behaviour.

## Date

2026-12-21, the author of plan `birmingham-items-match-city-documents` (Claude); the reading of the title for the survivor was added the same day after a team review; built by the plan's M6 on 2026-12-22.

## Status

accepted
