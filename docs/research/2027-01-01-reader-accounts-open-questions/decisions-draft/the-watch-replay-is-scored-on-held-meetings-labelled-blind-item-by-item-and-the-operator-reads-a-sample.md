# (number assigned when a plan graduates this) — The watch replay is scored on held meetings labelled blind, item by item, and the operator reads a sample before the score is taken

## Decision

The release score for watch matching is taken once, on the `held_out` meetings of decision `0165`, from labels made under decision `0176` on a local copy under decision `0164`. Labels are made item by item against the whole watch set, not alert by alert. The held labels and the hidden half of the watch set stay in the run directory outside the repository until the score is taken, and are committed afterwards. No session that writes matching code opens them. Before the score the operator reads every row the third reader could not settle and 40 agreed rows drawn at random. The correction rule is scored in this replay on historical pairs, not in the live check.

## Rationale

Labelling the alerts the matcher raised would measure false alarms and hide every miss, so recall would depend on the thing being measured; labelling each held item against every watch does not. False alarms are then judged in a table that mixes the matcher's alerts with known positives and random negatives, so a reader cannot tell which rows the program proposed.

The operator's sample is the one addition to `0176`, which records that its two readers agreed on all 357 rows and that agreement of two readings by sessions of one kind does not show a slip both make alike. No person read a row then. Forty rows is about 30 to 45 minutes, once.

The live check of 30 watches need not be secret, because future meetings cannot be tuned on; it cannot test corrections, because a disagreement between sources may not occur in 2 to 4 weeks. Evidence: `docs/research/2027-01-01-reader-accounts-open-questions/06-held-back-evaluation.md`.

## Date

2027-01-01, proposed by the research session (Claude); not yet ruled on by the operator.

## Status

draft
