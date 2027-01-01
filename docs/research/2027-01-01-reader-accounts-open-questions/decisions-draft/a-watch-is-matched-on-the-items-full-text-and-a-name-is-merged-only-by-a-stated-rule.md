# (number assigned when a plan graduates this) — A watch is matched on the item's full text as a whole-word phrase, and a name is merged only by a stated rule or by the operator

## Decision

A payee or street watch is a normalized phrase. An item matches when that phrase, or an alias, appears as a whole-word token phrase in the normalized extracted field or in the normalized `title` and `description`. No similarity score decides an alert. Two names become one entity only through the written normal form, a d/b/a or acronym rule, or the operator's acceptance in the merge queue; trigram similarity only proposes pairs. Entities are built from the trailing 24 months and forward.

## Rationale

Each item stores one counterparty and one address, so matching on the stored field alone misses every item that names a second company or lists several properties. Matching on search instead was measured on 490 item cards from seven Birmingham meetings: plain search found 58% of a company's items, any-keyword search found all of them with 80% of its hits wrong, and a cleaned name as a whole phrase found all 24 with one possible false alarm; plain street search gave 17 false alarms for 18 hits.

Automatic merging by similarity is the obvious alternative and is refused because a wrong merge publishes a false claim about a named company, and the sample held 159 spellings in 490 items. The 2008 to 2023 archive is left out so that V1 does not wait on a ledger.

The sample was six weeks of one body, read from the site's rewrite and not the city's text, and the rule was written while looking at the same strings. It is not a score; the held-out replay gives the score. Evidence: `docs/research/2027-01-01-reader-accounts-open-questions/03-payee-street-topic-matching.md`.

## Date

2027-01-01, proposed by the research session (Claude); not yet ruled on by the operator.

## Status

draft
