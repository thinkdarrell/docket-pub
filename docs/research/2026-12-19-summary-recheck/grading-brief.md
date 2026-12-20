# Grading brief: docket.pub item summaries against the city's own document

You are one grader in a paired comparison. For one Birmingham City Council meeting you are given the
city's source document as extracted text (and the PDF), and a JSON file of agenda items. Each item has
two candidate summaries, A and B, each a headline and a "why it matters" line. They were written by
two versions of a summarizer; which is which is hidden from you and is shuffled per item. Do not try
to find out. Read only the files named in your task, inside this directory.

Grade A and B separately, each against the source document, for every item in the file.

## Finding the item in the document
Match each item to its passage in the document by its title text, resolution wording, names, amounts
and item number. Read the passage, including any parcel list or table that belongs to the item. If you
cannot find an item, give both lines the verdict `not_found` and say so in the note.

## Verdicts (exactly one per line; pick the most serious that applies, in this order)
- `wrong_amount_count_total`: a dollar amount, a count (of parcels, properties, positions...) or a total that the document contradicts or does not state as written (for example a count the summarizer made itself that differs from the document's list; count the list yourself, by script if long).
- `wrong_party_or_fact`: a wrong vendor, department, address, person or other fact.
- `stage_or_outcome_wrong`: agenda test: a first reading, hearing-setting or application written as if final or done. Minutes test: the summary states or implies an outcome the minutes contradict (adopted when withdrawn, deferred, failed, and so on).
- `unsupported_detail`: a specific claim the document does not support (invented purpose, benefit, procurement method such as "sole-source" or "competitive bid" not stated, neighborhood, consequence). Generic civic boilerplate of a few words is not enough; a concrete assertion the reader would take as fact is.
- `missed_key_fact`: accurate as far as it goes but leaves out the fact a resident most needs (the amount, the party, what is actually being decided).
- `truncated`: visibly cut off mid-sentence or mid-word.
- `vague`: says nothing specific.
- `accurate_informative`: none of the above.
- `no_line`: the candidate has no headline and no why line (null). Not an error class; record it.

Rules: Past-tense wording ("Council approved") is NOT an error by itself in the agenda test (the site
writes past tense once a meeting's date has passed); in the minutes test past tense is correct where
the minutes show the item adopted. A line with a headline and a null "why" is graded on the headline
alone and is not penalised for the missing why. Be equally strict with A and B.

## Evidence
For every verdict other than `accurate_informative`, `no_line` and `not_found`, give `quote`: a
verbatim passage of 5 to 40 words copied exactly from the .txt source (no ellipses, no paraphrase;
it may run across a line break, and runs of white space are collapsed to one space when it is checked) that shows what the document actually says on the point. It will be
checked by string match against the .txt file. Also give `note`: one sentence saying what in the
summary is wrong.

## Output
Write one JSON file (path given in your task): a list with one object per item, in input order:

    {"id": 70088, "found": true,
     "a": {"verdict": "...", "note": "...", "quote": "..."},
     "b": {"verdict": "...", "note": "...", "quote": "..."},
     "better": "a" | "b" | "equal"}

`better` is which candidate serves a resident better against the document: materially better only;
otherwise "equal". `note` and `quote` may be "" for accurate lines. Grade every item; do not sample.
You may use python and grep on the .txt to find passages and count lists. Work through the file in
order and write the output file as valid JSON at the end (write partial progress to it as you go if
you like, but the final file must hold every item). Your final message: the count per verdict for A
and for B, the better tally, how many items were not found, and anything about the document or the
matching that the reader of the results should know. Nothing else.
