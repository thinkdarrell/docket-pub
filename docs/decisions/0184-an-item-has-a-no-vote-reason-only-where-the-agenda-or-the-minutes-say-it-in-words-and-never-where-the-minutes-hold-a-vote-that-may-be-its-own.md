# 0184 — An item has a no-vote reason only where the agenda or the minutes say it in words, and never where the minutes hold a vote that may be its own

## Decision

`agenda_items.no_vote_reason` holds one of eleven values (`withdrawn`, `deferred`, `referred`, `communication`, `presentation`, `hearing`, `tabled`, `held_over`, `preliminary`, `nomination`, `no_action`) under a CHECK, and is written only for an item with no vote link of which a document of the city says, in words that name the item or stand over it, why no vote was taken: the agenda's mark beside its number, the clerk's heading of disposition over it in the minutes, or, for an item that is not a resolution or an ordinance, the section it stands under or its own first words. Four things follow and bind a later change. "No vote found" is not a value, in the column or under another name, and an item whose vote was taken and is not linked gets none. A resolution or an ordinance gets nothing from the heading it stands under. No value is given where a roll call in the minutes holds the item's words, or the consent agenda's vote holds them as well as anything else does; only the agenda's own WITHDRAWN, DEFERRED, CARRIED OVER or NO ACTION on the item stands against that. And the page prints the sentence only with a link to the document that says it, and says "no vote was taken" only of a matter withdrawn or marked no action.

## Rationale

The item page said "We couldn't match a specific vote to this item" of an item the clerk had printed as withdrawn, and the obvious cure was to mark every item still without a vote once the links were as good as they would get. The diagnosis of plan `birmingham-vote-rematch` (M5) showed what that would publish: of 6,964 such items on the copy of production about 63% were voted on and lack the link, 2,877 of them adopted with the consent agenda though the agenda does not mark them consent. Source or silence (`docs/PRINCIPLES.md`) leaves the rest to what the documents say.

The diagnosis proposed a rule for each value, and the operator, asked to approve the vocabulary, said nothing, which the plan took as its default: the vocabulary as proposed, applied only to what the documents state. Setting the rules beside the minutes before anything was written showed three of them stating what the documents do not, and they were narrowed under that same clause while the vocabulary stood. The section was read from the video player's list where the agenda's text places no item, and every item of the development meetings it put under PRESENTATIONS, SPEAKERS, REQUEST FROM THE PUBLIC or ROLL CALL was a resolution or an ordinance (42 of 42; the budget ordinances of 2011-06-21 and of 2020-09-29 among them), and the words of 36 stand in a roll call or the consent vote of that day: hence the second rule. An item the agenda marks TABLED was picked up from the table and adopted by roll call later in the same meeting (clip 919, item 33, 2015-09-22; clip 924, item 3, 2015-10-27), and one listed among the matters referred to committee was adopted five to three (clip 1135, item 7, 2018-10-23): hence the third. A public hearing the minutes list among the matters deferred was not held: so the minutes' heading decides before the item's form. The values given fell from the 1,364 proposed to 1,189. WITHDRAWN on the item is left to stand alone because the words it would be weighed by are often a sister item's (one budget ordinance of twenty) and no item so marked was found adopted in the development meetings.

`presentation`, `nomination` and `no_action` are in the vocabulary and on no row. They were kept because the vocabulary is what was put to the operator, a CHECK with room for a document's statement costs nothing, and removing a value later is a migration either way.

The column holds the value and not the document, and the page tells the document from the value and the item's own words. A second column for it was considered and not added: for nine values the document follows from the value, and for `withdrawn` and `deferred` the agenda's mark is on the row itself or it is not, so a stored source could only disagree with it.

The write reads the list the operator read and computes nothing again, holds to its count, saves first, and repeats each condition, as every bulk write of this effort does (decisions `0162`, `0183`). The daily path writes nothing: the links are about to change under the rematch and the rulings (`D300`).

## Date

2027-01-02, the M6 session of plan `birmingham-vote-rematch` (Claude). The vocabulary is M5's proposal, taken on the operator's silence by the plan's stated default; the operator has not read the rules. Rehearsed on the copy for 2026 and undone; not yet run on production (`docs/runbooks/birmingham-vote-rematch.md`, Record).

## Status

accepted
