# 0164 — The vote-linking pilot runs on a local copy and writes nothing to production

## Decision

The pilot of the Birmingham vote-linking effort reads production once, in one read-only transaction, and makes every write on a database of the operator's own machine whose name begins `docket_pilot_` (the copy) or in files of a run directory outside the repository. `src/docket/services/pilot_snapshot.py` is the whole of that boundary: it creates the copy only on this machine, loads an export into no database of another name or on another machine, drops no database of another name, and gives the copy's address only for a database that holds the row the load writes. A command of the pilot takes the copy's address from `scripts/pilot_snapshot.py url` and from nowhere else.

## Rationale

The pilot's product is evidence and working code paths: whether the city's agenda PDFs of 2010, 2016 and 2022 still serve and parse, whether a reader of the minutes gives each vote's motion, declared result and role, and later whether a rematch meets the operator's bar. Every figure it needs can be had from the rows as they stand and the city's documents; none needs a row changed on production.

The alternative was to run the steps on production for three years, behind their dry runs. It would have put the text on a 1 GB volume (the copy grew by 22 MB for the three years, unvacuumed) that stood at 440 MB before anyone knew whether the text was right, made the pilot wait for step 1's operator steps (the hide of links to headings, `D266`), which had not been run, and kept every milestone session out, since a milestone session may not reach production. On the copy the hide is run with the proposed rulings, the agenda apply and its second run are observed for real, and a session may run the real commands on real rows. In 2010 nine in ten rows were then found to have been given their text by the marker's number alone, with no word compared (`D272`): on production that text would already be on the page.

The cost is that the copy is a snapshot. A vote changed on production after the export is not changed on it, the copy's linked share is production's only once the operator runs the same hide there, and nothing the pilot proposes is applied anywhere. Every line of the pilot's passages file carries the md5 of the stored text it read, so a later comparison can tell.

The name test is in the code and not in a runbook because the worktree's `.env` names the developer's own database and a shell line that forgets a variable falls back to it: `load`, `url` and `meetings` never read `DATABASE_URL`, and the unit tier of the tests deletes rows from whatever that variable names (`D37`).

`docs/specs/operations.md` names the two scripts and the rule.

## Date

2026-12-28, the author of plan `birmingham-vote-linking-pilot` (Claude), on the outline the operator agreed on 2026-12-27; built by M1 of the plan, whose session added the name pattern, the test of the machine and the refusal's form.

## Status

accepted
