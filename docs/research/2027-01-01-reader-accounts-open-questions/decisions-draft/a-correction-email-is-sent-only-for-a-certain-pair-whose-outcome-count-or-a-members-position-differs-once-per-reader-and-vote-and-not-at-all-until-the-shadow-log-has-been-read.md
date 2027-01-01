# (number assigned when a plan graduates this) — A correction email is sent only for a certain pair whose outcome, count or a member's position differs, once per reader and vote, and not at all until the shadow log has been read

## Decision

A vote alert from a machine-read source is labelled machine-read and never called final. When minutes arrive, the minutes vote is paired to the machine-read vote; a correction is owed only on a certain pair, and only when the outcome differs, a member's yes and no differ, the yes or no count differs by one or more, or a member is yes/no in one and abstain in the other. Yes/no against absent goes to that member's watchers only. At most one correction is sent per reader and vote, in the next morning email; an ingest that would correct more than 20% of a meeting's paired votes is held for the operator. Until the operator has read the would-be corrections of 10 meetings that have both sources, the comparison writes verdicts only and sends nothing. V1 vote alerts go to member watches and to items with an active link.

## Rationale

The draft spec tied the rule to `minutes_vs_video`. That feature compares transcript events with minutes, writes no `votes` rows, and its vote branch has produced no note on real data (issue #115). The two vote sources are never paired today (`docs/specs/votes.md`, `D28`), so the comparison is a new, narrow one between rows, joined on `council_member_id` with both vocabularies normalized.

The alternative, correcting on any difference, would send mail for an uncertain pairing, and 49 of 100 sampled vote links read wrong on 2026-12-28 with 44.5% of Birmingham votes linked (`GOALS.md`). A wrong correction is a false statement about a named member sent to an inbox, where it cannot be withdrawn. The correction compares the minutes against a snapshot of what the alert said, not the current row, which a rescan can rewrite. The site shows a certain pair's disagreement beside both votes before any email links to it, so the email is never the only place it exists.

Shadow first, because the mismatch rate is unmeasured: about 35 machine-read votes arrive a month, and 2 to 4 corrections a month rests on an assumed 5 to 10%. Evidence and the full table: `docs/research/2027-01-01-reader-accounts-open-questions/04-vote-correction-rule.md`.

## Date

2027-01-01, proposed by the research session (Claude); not yet ruled on by the operator.

## Status

draft
