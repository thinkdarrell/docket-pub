# 0151 — A count of properties in an item summary must be a number the item's text states, and code does not count the list

## Decision

A headline or "why it matters" that gives a count of ten or more properties, parcels, lots, vehicles, structures, buildings, addresses, homes, houses or sites is refused by `unsupported_counts` in `src/docket/ai/rewrite_guard.py` unless that number stands by itself in the item's title or description. The rule is "the number is stated", not "the count is correct": code does not count a list. A refused line is sent back once and a second failure takes the title-only fallback, as a wrong dollar figure does (decision `0147`). Two other checks proposed with it, on characterising words and on the stage of an item, are not built.

## Rationale

`docs/PRINCIPLES.md`, "Source or silence". On 2026-12-19 a paired grading of 723 items of ten Birmingham council meetings against the city's agenda PDFs and minutes found every count the model had made itself of a long list wrong: 104 where the list holds 165, 97 for 135, 134 for 233, 154 for 252, 129 for 196. Where the city's text states the number ("291 properties") the line was right every time. Both Stage 2 prompts already tell the model to leave out a count the text does not state, and it counts anyway.

The obvious alternative is to count the list in code and compare. List formats differ by item and by city, a counter would be a parser per format, and a wrong counter would refuse right lines or pass wrong ones with code's authority behind them. "Is the number in the text" needs no parser. Its cost is that a correct count the model made itself is refused too: a prototype of the rule run read-only on the 1,011 headline-bearing rows production held under rewrite versions 5 and 101 on 2026-12-19 refused 12: nuisance lists with a self-made count (162, 129, 134, 154, 115 twice, 104, 97), three weed-assessment items whose count of 15 or 30 a grader had found correct, and one "35–40 homes" over a text that writes the range another way. It caught five of the six wrong parcel counts the graders found on the new lines. About one line in a hundred is refused, and a refused line says what the item does without the number, which the prompts' own rule already asks for.

The floor is ten because the model's counts under ten were not seen wrong and one wrong count seen was 28. A stated number is one that stands by itself; a more permissive reading (any run of digits) missed "129 properties", because 129 occurs inside the parcel identifier "13-26-3-00-129.000" (8 refused of 1,002, four of the six wrong counts caught). The rule has a known miss: a headline said 28 properties where the list holds 35, and the description holds a standalone "28", the agenda's running number printed before "Parcel ID:", so the text does state the number.

A second failure takes the fallback because code cannot take a count out of a sentence without cutting the sentence, and a line is never cut (decision `0147`). No prompt is changed and no prompt version is raised: the prompts say nothing new, and a raised version would mark as old every row written that day.

The word check (refusing "abandoned", "vacant", "sole-source", "competitive" unless the text has them) and the stage check (refusing "approved" or "adopted" on a first reading) were prototyped on 977 such rows and are not built: the first fired on 4 items of which graders had rated 3 accurate, the second on 4 of which 3 were accurate and none was among the 6 lines graders marked for stage or outcome, and neither caught any of the 33 lines marked as unsupported detail. A check that mostly refuses acceptable lines costs retries and headlines for nothing.

## Date

2026-12-19, the author of plan `item-counts-come-from-the-text` (Claude), on the operator's instruction to fold in the quick improvements that pay; the measurements are the author's, made read-only on production that day. Built by the plan's M1 the same day.

## Status

accepted
