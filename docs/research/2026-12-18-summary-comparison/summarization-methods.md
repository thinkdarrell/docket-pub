# Starbridge reads documents; docket.pub reads titles

Starbridge looks consistent mainly because it does a different and
easier job than docket.pub, and because its model is handed the actual
document. It does not publish a neutral summary of each government
document. It retrieves passages that match a customer's search phrases,
has a model score them against that customer's rubric, and shows
verbatim quotes linked to the page or video timestamp, so the reader
checks the source instead of trusting prose. docket.pub's gap is
upstream of the model: by its own code, the item summarizer never sees a
document at all, only a title, a description that is sometimes cut at
300 characters, a sponsor, and one regex-picked dollar figure. The civic
projects that publish their methods (citymeetings.nyc, OpenCouncil, and
open-source digests for Ames, Iowa and Huntsville, Alabama) all give the
model the item's real text, one coherent unit at a time, return a typed
record in which blank beats guessed, keep counting and ranking in code,
and check every figure against the source. **The highest-payoff change
for docket.pub is therefore to get source text to the model, then to
check what it writes against that text. Prompt wording and model choice
come well after.** Two cautions on evidence: nothing public measures
Starbridge's summary accuracy (its published accuracy figures concern
contacts and vendor detection), and no one has published a measured
error rate for agenda-item summaries on current models, so the
recommendations rest on converging practitioner experience, not on
controlled tests.

## Starbridge answers a customer's question and shows the quote

Starbridge's unit of output is a "signal": a row in an AI-enriched
spreadsheet called a Bridge, created when a document matches search
phrases the customer wrote ([How Bridges
work](https://hc.starbridge.ai/what-is-a-bridge.md)). Each row
carries a match score, written reasoning that refers to the customer's
own scoring prompt, and a short signal summary that Starbridge's help
center says is currently available for meetings only ([Building
Bridges](https://hc.starbridge.ai/builders/new-bridge-building-flow.md)).
The customer supplies up to 30 phrases and a free-text rubric that tells
the model what to score up (a stated pain point, a budget discussion)
and what to exclude (a vendor already selected, a retrospective review)
([Meetings
Bridge](https://hc.starbridge.ai/builders/meetings-bridge.md)). In
research terms this is **query-focused retrieval and classification, not
cold summarization**. The model is asked a narrow question about a
passage ("is this relevant to this seller, and why"), which is a far
more forgiving task than "tell a resident what this item is and why it
matters."

Two design features make the output feel trustworthy. A "Relevant
Snippets" column holds direct quotes from the document or transcript,
linked to the exact page or timestamp ([Meetings
Bridge](https://hc.starbridge.ai/builders/meetings-bridge.md)), and
the account-level Buyer Summary is described as grounding every claim in
a source signal with click-through to the original ([Buyer Summary
release
note](https://hc.starbridge.ai/release-notes/march-2026-buyer-summary.md)).
Starbridge's own documentation also concedes the scoring needs tuning:
builders are told to expect two to three calibration rounds
([Meetings
Bridge](https://hc.starbridge.ai/builders/meetings-bridge.md)). And
its users are sales reps, for whom a noisy lead costs a few minutes. A
resident-facing headline that states the wrong dollar amount has no such
cushion.

What Starbridge has not published matters as much. There is no
engineering account of its OCR, parsing, transcription, or chunking, and
no accuracy figure for document reading. The numbers it does publish are
"98% contact accuracy" and "96%+ accuracy of finding competitor usage
info," both without methodology ([Starbridge platform
page](https://starbridge.ai/platform); [competitors and spend
data](https://hc.starbridge.ai/data/competitor-presence-spend-data)).
The named technical details come from a supplier's co-marketing case
study, which says an early human-labeling approach was abandoned as slow
and expensive ([Parallel case
study](https://parallel.ai/blog/case-study-starbridge.md)), and from
a job posting that lists OpenAI, Anthropic, Gemini and Parallel.ai
alongside generic evaluation duties ([Built In
posting](https://builtin.com/job/ai-engineer/9195171)). Criticism of
signal noise exists only in competitor marketing
([Pursuit](https://pursuit.us/blog/starbridge-alternatives-and-competitors);
[NationGraph](https://www.nationgraph.com/post/nationgraph-vs-starbridge)).
The fair reading is that Starbridge's quality is **unverified, not
proven good**, and that the help-center wording here was read through a
summarizing fetch tool and should be re-checked before being quoted
verbatim. Starbridge is a weak model for docket.pub to copy in any case.
The useful templates are the civic projects below.

## Published civic pipelines hand the model one item's real text

The projects that document their methods converge on one architecture:
build the agenda outline without a model, split the material into units
that have a single subject, make one typed call per unit, and write the
meeting-level lead in a separate step. The Ames, Iowa digest makes one
model call per packet-item PDF and returns a record with a summary, a
three-level significance rating, a nullable headline amount, a "why it
matters" that is left empty for routine items, the staff recommendation,
up to three labelled facts, and a source page ([ames-council-digest
summarize.py](https://github.com/mpdavis/ames-council-digest/blob/HEAD/ames_digest/summarize.py)).
Its author reports about **$1.40 per regular meeting** on a mid-tier
Claude model for the whole packet ([ames-council-digest
README](https://github.com/mpdavis/ames-council-digest)). The
Huntsville project feeds the model the verbatim agenda outline plus
attachment excerpts such as expenditure lists and bid summaries
([Huntsville layman's-summary
prompt](https://github.com/Caden-Helbling/hsv-city-council-transcripts/blob/HEAD/scripts/prompts/laymans-summary.md)).
citymeetings.nyc learned the same lesson from a failure: its fully
automated three-step chain broke down because errors compounded, and the
rebuilt process works because, in its author's words, a prompt works
well "if I give the AI small coherent chunks" ([citymeetings.nyc 2025
talk
transcript](https://dn711204.ca.archive.org/0/items/nycsodata2025/04_A_year_of_using_AI_at_citymeetings_dot_nyc.EN.TRANSCRIPT.pdf)).

The errors these authors report are rarely wild fabrication. They are
binding and status errors: a real dollar amount drifting to the
neighbouring item, a count or ranking computed wrong, a scheduled or
discussed action written up as approved, a legal action softened or
widened. The Huntsville prompt is unusually valuable because nearly
every rule is annotated with the failure behind it. It tells the model
not to rank a fund table itself because "the largest fund has been left
out that way more than once," requires that every dollar figure "MUST
appear verbatim" in the source, forbids softening "condemn" or
"terminate" into "address" or "review," and writes its examples with
placeholders "so nothing in them can be mistaken for a fact"
([Huntsville layman's-summary
prompt](https://github.com/Caden-Helbling/hsv-city-council-transcripts/blob/HEAD/scripts/prompts/laymans-summary.md)).
The project backs the figure rule with code that flags any dollar amount
in a draft that appears in no source, and reports that every flag so far
has been genuine ([Huntsville
README](https://github.com/Caden-Helbling/hsv-city-council-transcripts)).

Status errors are handled by structure. Ames, Huntsville and the Austin
Council Monitor all write a pre-meeting preview and then a separate
outcome pass from the minutes or transcript, and Ames attaches outcomes
by exact label so that an unmatched item reads "Not recorded in the
minutes" instead of inheriting a neighbour's vote
([ames-council-digest
README](https://github.com/mpdavis/ames-council-digest); [Austin
Council Monitor](https://austincouncil.app/about)). Evaluation is
mostly human review plus cheap mechanical guards. The only formal golden
set in this group covers extraction, not prose: OpenCouncil's 164
hand-labelled decision documents, chosen to cover every layout and
scored field by field ([OpenCouncil decision-extraction
eval](https://github.com/schemalabz/opencouncil-tasks/blob/HEAD/docs/decision-extraction-eval.md)).

## docket.pub's model never sees the document it describes

Set against that pattern, the code read-through of docket.pub
(2026-12-18, repo at ~/docket-pub) shows the gap plainly. No code
fetches packets, attachments or staff reports. Birmingham's recorded
meetings supply only the video index-point title. CivicClerk
descriptions for Vestavia Hills and Mobile are hard-cut at 300
characters (adapters/civicclerk.py:205). Homewood's adapters return no
items. About 7,500 consent items sit skipped as no_agenda_text although
their text exists in the minutes PDFs, and roughly 90% of the Birmingham
archive was first classed the same way, which is why a title-as-body
fallback exists. Where PDF text is extracted, whitespace is collapsed so
tables and line items are lost, and scanned documents are skipped
because there is no OCR for documents.

On that thin input the pipeline then asks for the richest output: a
resident-facing headline, a "why it matters," and a 0 to 10 significance
score. The Stage 2 prompt's own examples of good output include
specifics such as "Affects ~3,400 households" and "Project finishes
summer 2027." A model shown a bare title and examples like those is
being invited to supply detail the source does not contain, which is
exactly the example-leakage failure the Huntsville author guards against
with placeholders. This is an inferred risk from reading the prompt;
docket.pub has not measured how often it happens, because nothing checks
headline or why-it-matters text against the source. The dollar figure
passed in is the largest one a regex finds, which is how the KultureCity
item came to store $39.5M (the campus total) where the city's share is
$7M (decision 0060). The meeting summary is then written from item
headlines only, with no votes or minutes, yet in the "adopted" phase the
model is told to write as though outcomes are known. That is the status
error the two-pass projects are built to prevent.

docket.pub already owns most of the right machinery, but in the wrong
place. Its transcript pipeline uses exact-quote rules and a
quote-substring guard, and those transcript events, spoken details and
minutes discrepancies never reach the visible summaries. One listed gap
is not a gap: the pipeline sets no temperature, but Anthropic's current
release notes say sampling parameters including temperature can return
an error on newer models, so consistency now has to come from schemas,
fixed prompts and pinned model versions anyway ([Anthropic API
release
notes](https://platform.claude.com/docs/en/release-notes/api)).

## Seven changes for docket.pub, ordered by expected payoff

The table gives the order. The reasoning follows.

| **#** | **Change** | **Expected payoff** | **Effort** | **Strength of evidence** |
|----|----|----|----|----|
| 1 | Feed the model text docket.pub already has or can cheaply get: remove the 300-character cut, recover consent-item text from minutes, keep line structure | Very high | Low to medium | Strong (every documented pipeline does this) |
| 2 | Fetch per-item attachments and staff reports where the clerk system exposes them | Highest, but only where available | Medium to high | Strong on the pattern; availability per city is unchecked |
| 3 | Fix the prompt's examples, allow "not stated," end silent truncation | High for the cost | Low | Practitioner reports, no measurements |
| 4 | Check every figure, name and number in visible text against the source in code; require an evidence quote for each extracted fact | High | Medium | Good on the mechanism, no effect size |
| 5 | Add an outcome pass and rebuild the meeting summary from fact records plus votes | High for completed meetings | Medium | Strong (three independent projects) |
| 6 | Build a 50 to 100 item golden set and an error log | Enables everything else | Low to medium, mostly review time | Practitioner consensus; the set size is an extrapolation |
| 7 | Then test a stronger model, OCR for scans, and fix the batch path | Moderate | Varies | Thin for current models |

**First, stop starving the model.** Removing the 300-character cut is
close to a one-line change. Recovering the 7,500 consent-item bodies
from minutes PDFs and preserving line breaks during extraction are
larger, but they use documents docket.pub already downloads. Until an
item has real body text, it should get a plain restatement of its title
and no "why it matters," which is what Ames does for routine items and
what Huntsville does when its model step fails.

**Second, get the staff report.** This is where the contract terms,
scope, funding source and true city share live. The documented way to
split a packet is to avoid splitting it: take per-item files from the
clerk system and fuzzy-match them to the agenda outline with a logged
match rate and a visible "no document" bucket ([ames-council-digest
README](https://github.com/mpdavis/ames-council-digest)). Whether
CivicClerk's API exposes per-item attachments for Vestavia Hills and
Mobile has not been checked and is the first thing to find out.
docket.pub's own notes say Granicus gives Birmingham no packets, so
Birmingham will lean on steps 1 and 5. No project in the notes has
published a validated method for splitting one merged packet PDF by
item, so that route is an open problem, not a known recipe. Cost is not
the obstacle: the Ames figure of about $1.40 per meeting fits inside
docket.pub's $10 daily budget.

**Third, clean the prompt.** Rewrite the Stage 2 examples with
placeholders in place of invented households and dates, add an explicit
rule that a cost or count absent from the source is left out, never
estimated, and borrow Huntsville's rules on preserving legal force and
scope. Replace silent truncation at 80 and 280 characters with a
rejection and retry, since a clipped headline is a defect the reader
sees. These rules are author judgment; no reader testing shows they
improve comprehension.

**Fourth, verify in code.** Extend the dollar check from decision 0060
to headlines and why-it-matters text, and add the same test for names
and ordinance numbers. Replace the largest-dollar regex with a
model-extracted amount that must come with a verbatim supporting quote,
then confirm in code that the quote exists in the source and the figure
appears inside it. Anthropic's guidance recommends extracting
word-for-word quotes before the task and allowing "I don't know"
([Anthropic: reduce
hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)).
Match strictly: one audit found a fuzzy matcher accepted every planted
meaning-changing edit while strict checks rejected all of them
([gTrex, arXiv 2612.09958](https://arxiv.org/abs/2612.09958)).
The quote guard in docket.pub's transcript stages is the template to
port. No study measures how much this reduces wrong numbers; the case
for it is that it is cheap and catches the exact KultureCity class of
error.

**Fifth, separate preview from outcome.** Write the pre-meeting item
text as scheduled business, then update it from votes, minutes and the
transcript events docket.pub already extracts, matching by item label
and showing "not recorded" where nothing matches. Build the meeting
summary from the item fact records and outcomes, not from headlines
alone.

**Sixth, measure.** This step belongs in parallel with the first,
because decision 0028 already requires old-versus-new comparison on real
rows and a frozen set makes that cheap. Practitioner guidance is to read
20 to 50 real outputs after any significant change, record errors as
pass or fail by failure type, and avoid generic similarity metrics
([Hamel Husain evals
FAQ](https://hamel.dev/blog/posts/evals-faq/)). For a BI
practitioner this is familiar work: a labelled table of items, the
correct amount, counterparty and action for each, and per-field accuracy
by city. Choose items for coverage (consent items, amended items, cases
where the right answer is "not stated"), as OpenCouncil does. Do not use
a model as the sole judge of faithfulness; the one council-meeting
benchmark found model judges weak, and its numbers come from 2023-era
models read through a summarizing tool
([TofuEval](https://arxiv.org/html/2402.13249v2)).

**Seventh, tune the rest.** Stages 1 and 2 run on Haiku 4.5, which emits
the string "null" and out-of-enum values. Strict structured outputs
guarantee valid types and required fields, though not correct content
([Anthropic structured
outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)).
Anthropic's pricing page lists the newer Haiku 5.5 at a tenth of Haiku
4.5's price for prompts under 100,000 tokens ([Anthropic
pricing](https://platform.claude.com/docs/en/about-claude/pricing)),
so a stronger or cheaper model is worth testing against the golden set,
but no published comparison of current Claude models on this task
exists. Scanned documents need a real OCR pass before the model reads
them, because general vision models rewrite imperfect text into
plausible text more often than OCR tools do, which is dangerous for
dollar amounts ([Do VLMs Read or Rewrite?, arXiv
2607.21617](https://arxiv.org/abs/2607.21617)). No civic project in
the notes has published a working OCR stage, so list unreadable
documents by name on the page, as Ames does, until one is built.
Finally, fix the batch path, which uses the completed-meeting voice and
omits the badge list regardless of meeting date.

## Conclusion

The question assumed Starbridge had solved a summarization problem
docket.pub has not. The evidence points elsewhere: Starbridge
sidestepped cold summarization by letting each customer define the
question and by putting a quote next to every answer, and nobody outside
the company knows how accurate the result is. docket.pub chose the
harder product, a standalone plain-language account for residents, and
then built it on the thinnest input in the comparison set. That makes
the fix less glamorous and more tractable than a better prompt or a
bigger model. It is a data-supply and verification problem, which is
close to the operator's own trade.

One Starbridge idea is worth taking directly: show the source. A
verbatim snippet with a page or timestamp link beside each item summary
would let readers catch what the checks miss, and docket.pub's
transcript pipeline already produces guarded quotes that could serve.
The honest limit is context no document contains. citymeetings.nyc's
author notes that public records never tell the whole story, and no
project in the notes has solved item history across meetings. That is a
later problem, and one where docket.pub's multi-year archive for a small
set of cities is an advantage a nationwide product does not have.
