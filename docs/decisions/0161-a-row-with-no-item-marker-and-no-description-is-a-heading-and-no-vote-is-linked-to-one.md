# 0161 — A row with no item marker and no description is a heading, and no vote is linked to one

## Decision

A stored agenda row whose title has no leading item marker and whose description is absent or only white space is a heading (`is_heading` in `src/docket/analysis/agenda_match.py`, the one statement of the rule), and no path of the vote matcher links a vote to one: the text tiers, which have one owner of their order (`first_tier_match`), the consent paths, the video timestamp rule and the re-match of stored video links all pass over such a row. A link to such a row that a person has read as right is kept only by a written ruling, which makes it a manual link. For an archived meeting (a Granicus clip) the item-number tier is not asked.

## Rationale

The video player's list for a Birmingham meeting holds `ROLL CALL`, `REQUEST FROM THE PUBLIC`, `OLD AND NEW BUSINESS` and the like beside the items, each is stored as an `agenda_items` row, and the matcher treated every row of the meeting as a candidate. Read on production on 2026-12-27 and 2026-12-28, 3,577 active links on 2,702 votes pointed at such a row, 1,848 of them one-to-one links from minutes votes (most by title similarity, because the two words of `ROLL CALL` stand in the boilerplate near a meeting's first votes), and of 100 sampled links 49 read wrong. A reader who opened the `ROLL CALL` row of a meeting was shown a vote on a liquor licence.

The obvious alternative is a list or a pattern of heading titles. It has to name every heading the clerk ever typed (the two patterns the diagnosis used disagreed by 40 links), and it would be a second statement of something the repository already decides: `match_rows` reads the same row as `not_an_item` for the agenda-text match (`docs/specs/item-text.md`). So the rule that was there is given a name and asked everywhere. Its cost is known: it also catches a few kinds of real business (a mistyped marker, an `ADDENDUM 54.` row, a `UC REQUEST` row, the agenda's minutes-approval line), counted on production at 8 links or fewer a group. For those the lever is a written ruling and a manual link, not an allow-list in code, which would be the title pattern again; `D267` in `docs/DEBT.md` holds what is left of that cost.

Headings stay in the list of cue points of the video rule, which then writes nothing when the row it names is a heading. Taking them out would hand a vote read under `OLD AND NEW BUSINESS` to whatever item came before that heading, a new wrong link in place of the old; writing nothing is the rule without a guess (`docs/PRINCIPLES.md`, "Source or silence").

The item-number tier is off for an archived meeting because `item_number` on a player row is its position in the player's list, not the number the agenda prints; all 201 links the tier had made were in such meetings, and none of 13 sampled read right. A finer rule, the printed number with its section, belongs to the later step that rematches every vote.

`docs/specs/votes.md`, "Headings, hidden links and votes with no item", states the behaviour.

## Date

2026-12-28, the author of plan `birmingham-vote-links-stop-the-damage` (Claude), on the outline the operator agreed on 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`); the re-match's part was added the same day by the session directing the plan's milestones; built by M2, M3 and M5 of the plan.

## Status

accepted
