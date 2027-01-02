# 0188 — The rematch no longer writes the links of the `consent_section` method

## Decision

`METHODS_ON` in `src/docket/services/vote_passage_rematch.py` is `amount`, `case_number` and `text`. A link the matcher proposes by `consent_section`, the consent agenda's vote's items that the agenda marks consent, is a suggestion for a reader, asked about item by item, and is written by nobody until the sealed readings have judged the method again. No link any earlier run or the daily matcher wrote is changed or hidden by this.

## Rationale

Decision `0175` switched the method on by 97 of 100 links read, item by item. Plan `birmingham-vote-rulings` wrote its rule before each run on the sealed class `held_out` (its Decision Log, 2027-01-02, 04:13 and 06:38 UTC): a method that is on and falls under 95% with 20 right or wrong rows or more is switched off. On the second run `consent_section` had 28 rows and 69.36%, weighted, and the rule decides with no further choice.

What the figure measures is the vote's set and not its links. A row of that run is a consent vote, a reader names the first item it adopted, and the row is right when that item is among those the rules give the vote. The same readings made on development meetings, which may be looked at, say why it fails: of 95 consent votes 20 score wrong, in every one the item the reader named is one the agenda does not mark consent, its document is printed in the consent stretch of the minutes, and no link in the 95 sets was shown wrong. The obvious alternative was therefore to leave the method on and call the figure a fault of the measure. It was refused because the rule was written first, and because a page that lists a consent vote's items without the ones the clerk prints among them is short of what the vote did; decision `0189` gives those items a method of their own and has each method judged by its own items.

What it costs is small: the dry run over every year planned a new link by `consent_section` for three votes. The daily matcher, which is not changed, still links a new consent vote to its marked items.

## Date

2027-01-02, the directing session of plan `birmingham-vote-rulings` (Claude), by the rule it had written before the run; written here by the plan's second rules session.

## Status

accepted
