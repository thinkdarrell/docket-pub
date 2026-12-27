# Vote link baseline of 2026-12-26

A measurement the operator asked to be kept as a baseline: of the Birmingham agenda items docket.pub holds, how many have a vote linked to them, and of its votes, how many are linked to an item. It is a figure to compare later readings with, not a description of current behaviour; `docs/specs/votes.md` owns how votes are linked to items.

## The baseline

Production, read-only, 2026-12-27 04:32 UTC (2026-12-26 Central):

- Agenda items with an active vote link: 36,220 of 58,791, 61.6%.
- Votes linked to at least one item by an active link: 6,534 of 10,520, 62.1%.

The figures by year of the meeting are in `counts.txt`. The lowest years for items are 2010 (36.9%), 2023 (37.2%), 2009 (41.0%) and 2008 (46.1%); the highest for votes is 2026 (91.7%).

## What is counted

An item counts when a row of `vote_agenda_items` names it with `is_active` true, whatever the match method or association type; a vote counts the same way. Every Birmingham meeting, every item and every vote of any source is in the denominator. Some items are never voted on (a presentation, public comment), so the item figure cannot reach 100%, and what its ceiling is was not measured.

## When it was taken

After the operator's steps 5 and 6 of `docs/runbooks/birmingham-votes-reread.md` were run on production the same day: the five votes of clip 1219 removed (54 active links with them) and 14 meetings rewritten (2 links deactivated). No figure from before those steps was taken, and no earlier figure was found to compare with. The year 2023 holds 1,063 items and 104 votes, about a third of its neighbours; why was not looked into.

## Files

- `counts.sql`: the statements. Run them again with `PGOPTIONS='-c default_transaction_read_only=on' psql "$DATABASE_URL" -f docs/research/2026-12-26-vote-link-baseline/counts.sql`.
- `counts.txt`: their output on production as run above; its first lines are the session's read-only setting, `on`, and the time.
