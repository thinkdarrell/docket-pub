# 0189 — The consent vote's unmarked items have a method of their own, and every item of the vote stands beside its method in the plan, the queue and the score

## Decision

The consent agenda's vote has two methods. `consent_section` names the items the agenda marks consent. `consent_stretch` names the items it does not mark whose own documents the clerk prints in the vote's stretch of the minutes, and never an item another vote took, or that the agenda or the minutes show withdrawn, deferred or referred. Neither is switched on.

In a plan line `item_ids` holds the items of both, and `item_methods` the method of each, in the same order. A method switched on writes its own items alone. An item only `consent_stretch` proposes does not unsettle a vote whose links hold the rest: the vote stays `confirmed`, and the item is in `only_in_proposal` with its method and its evidence. The queue asks about every item of a consent vote that is proposed and neither linked nor to be written, one line an item, `asks` its printed number, `side` `proposal`, `method` the item's own, and never asks which one item a consent vote is on. In the score a consent vote's row is right among the links only when the item its reader named is linked or would be; an item that is only proposed is right among the suggestions, for the method that proposes it; and each method is judged item by item by a sample of its own items (`consent-sample`, `stretch-sample`).

## Rationale

The diagnosis of items with no vote (`D301`) found 2,877 unmarked items whose words stand in the consent vote's stretch, 41% of all items with no vote, and the sealed readings found the consent vote's set short of them (decision `0188`). The obvious alternative was to let `consent_section` take them too. It was refused because the method would then be a new one under an old name, with one rate for two kinds of evidence: a mark the agenda prints, and a document recognised by its words. Apart, each can be read, scored and switched on by itself.

The rule is the minutes' own: the stretch is cut at the clerk's heading lines and each document is asked which item of the meeting it is, by the rules that read what is an item's own. The list's place between the consent headings, which `D301` proposed as a second sign, is not used. It agrees: 1,087 of the 1,211 items named on development meetings stand there. It was left out so that it can serve as a check, and since 124 items the minutes print among the consent documents stand elsewhere in the list.

The state of a vote is settled without the items by `consent_stretch` because the other way would have moved three in four of the confirmed consent votes (232 of 310) to `consent_differs`, which the score counts in no table: the votes whose sets are short would have left the count of the whole, and the whole would have risen with no link the better. For the same reason the whole still counts a vote as wrong when the item named is only proposed.

What switching `consent_stretch` on does not do: the apply writes nothing to a vote that has an active link (decision `0183`), and nearly every consent vote has the daily matcher's. `D304` says what that would take.

## Date

2027-01-02, the second rules session of plan `birmingham-vote-rulings` (Claude), in the plan's Decision Log.

## Status

accepted
