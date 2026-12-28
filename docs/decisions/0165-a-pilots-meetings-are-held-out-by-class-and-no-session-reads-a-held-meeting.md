# 0165 — A pilot's meetings are held out by class, and no session reads a held meeting

## Decision

Every meeting of the vote-linking pilot has a class that is a pure function of its Granicus clip id, `int(md5(external_id).hexdigest()[:8], 16) % 4`: 0 is `held_out`, 1 is `reserve`, 2 and 3 are `tuning` (`meeting_class` in `src/docket/services/pilot_snapshot.py`). No session reads a row of a `held_out` or `reserve` meeting, by eye or into its context: a command may count over them, their rows go to files of their own (`items-held.jsonl`, `passages-held.jsonl`) that no session opens, and a listing that names single votes names tuning meetings only. A sample row counts as right only when the operator's column says so. A class is spent, for every later sample, once its rows have been read.

## Rationale

The operator's bar (97% of a hand-checked sample of links right, 95% for each automated method) is a held-out figure, and a sample is held out only if nothing that shaped the rules ever read it. The sessions that write the rules are the same kind of reader as the one that would check them, and the diagnosis before this effort was a sample read by Claude and not by the operator; a figure the bar is held to needs both a set nobody tuned on and the operator's eye.

Whole meetings are held out, not single votes or links, because a meeting's neighbouring votes, its agenda's wording and its clerk's habits teach the rules as much as the sampled row does. The class is arithmetic on the clip id, fixed before any row was read, so nobody chooses which meetings are easy. The alternative, a random draw recorded in a file, would have needed the file to exist before the first reading and to be trusted not to have been redrawn.

`reserve` is a second held-out set, for the case that the first is spoiled. It has a cost that must be said each time it is drawn on. On 2026-12-28 the operator ruled that the passage reader, which scored 83 of 90 where 86 were asked, is mended and measured again on a fresh sample "drawn from the reserve quarter", "not the tuning half or previously seen held-out quarter". That spends reserve meetings: the plan that draws the sample must state what it then holds out for its own later samples.

What the rule does not cover is said where it happened: before the plan existed its author read, of the agendas of two `held_out` meetings (clips 952 and 1572), the item count, the headings found and the first item's title.

## Date

2026-12-28, the author of plan `birmingham-vote-linking-pilot` (Claude); applied by each of its milestone sessions, which extended it from the one listing the plan named to every listing; the ruling on the reserve class is the operator's, of the same day (`docs/research/2026-12-28-vote-linking-pilot/operator-rulings-2026-12-28.md`).

## Status

accepted
