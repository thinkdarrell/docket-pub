# Birmingham summary comparison: agenda PDFs and official minutes

Run on 2026-12-18. Companion to "Starbridge document summarization
methods".

## What was tested

Two side-by-side tests of the item summaries (headline and "why it
matters") that docket.pub currently shows for Birmingham City Council
meetings.

1.  **Agenda test.** Five meetings from Nov 17 to Dec 15, 2026 (388
    graded items). Each Granicus agenda PDF was read directly, page by
    page, and the site's current summary for each item was graded
    against what the agenda actually says.

2.  **Minutes test.** Five meetings from Sept 1 to Sept 29, 2026 (325
    graded items), the most recent Birmingham meetings with official
    minutes. All five sets of minutes were adopted on Nov 17. The site's
    current summaries, and its meeting-level summaries, were graded
    against the official minutes.

Current summaries came from the production database (read-only). The
PDFs came from bhamal.granicus.com.

## Main findings

1.  **The official record contradicts the site on a small number of
    items, and they are the ones readers most need right.** Across the
    five September meetings, 319 of 325 graded items were adopted as
    presented. The exceptions include a liquor license the council
    denied 1 to 6 that the site shows as "Council considers", a license
    transfer that was withdrawn but shown as "approved", and a rezoning
    shown as "approved" when only a hearing was set.

2.  **The most common fault is detail the source does not support.**
    About 19% of agenda-test items and 28% of minutes-test items add
    specifics such as "abandoned", "sole-source", "downtown", "state
    grant" or "first-time homebuyers" that appear nowhere in the
    document. Several "sole-source" labels are directly contradicted by
    the minutes, which cite cooperative contracts or state bids.

3.  **The model's own counting and adding is unreliable.** Totals and
    parcel counts on long lists are frequently wrong. Per-parcel figures
    copied from the text are right.

4.  **Meeting summaries inherit and amplify item errors.** Of 70 factual
    claims in the five meeting summaries, 44 were supported by the
    minutes, 13 were contradicted and 13 could not be found.

5.  **Splitting the agenda into items is not the problem.** In every
    agenda-test meeting the site's item count and consent flags matched
    the PDF, and no text bled between items.

6.  **The minutes are a much richer source than the agenda, but arrive
    late and contain their own errors.** Four of the five sets include
    the full text of nearly every resolution, plus named roll-call
    votes. They were adopted about ten weeks after the meetings.

## Agenda test results

Verdict on the site's current summary, judged against the agenda PDF.
Past-tense wording on consent items was not counted as an error, because
the site switches to past tense on purpose once the meeting date has
passed.

| **Verdict** | **Items** | **Share** |
|----|----|----|
| Accurate and informative | 236 | 61% |
| Detail the agenda does not support | 72 | 19% |
| Stage misstated (first reading, hearing-setting or application written as done) | 26 | 7% |
| Wrong amount, count or total | 18 | 5% |
| Missed the key fact | 18 | 5% |
| Wrong party or fact | 8 | 2% |
| Visibly truncated | 7 | 2% |
| Vague | 3 | 1% |

A direct read of the PDF was materially better on 139 items, about equal
on 245 and worse on 4.

Examples:

- **Arithmetic (Dec 8).** "9 properties assessed $4,595 total" where
  the nine listed charges add to $4,098.66. A stated total of $7,109
  where the fifteen charges add to $6,576.05. Both confirmed by hand.

- **Counts (Dec 8).** "104 blighted parcels" where the PDF lists 135.
  "28 blighted properties" where it lists 35. These are the two longest
  lists in the meeting.

- **Cumulative totals as new money (Nov 24).** "East Side Park gets
  $1.3M boost" where the item adds $300,000 and $1.3M is the running
  not-to-exceed total.

- **Ceilings as spending (Dec 1).** "City spends $20K on employee
  awards" where the agenda says the total "shall not equal or exceed"
  $20,000.

- **Applications as awards (Nov 24).** "EPA $500K grant to clean up
  North Birmingham Elementary" where the item only authorizes the mayor
  to apply.

- **First readings as adopted (Nov 24, Dec 8).** "Council adopts
  short-term rental regulations... New rules set licensing, safety, and
  occupancy standards" on a first-reading item whose agenda text
  contains no rule content.

- **Unsupported description.** Demolition items that give only an
  address get "abandoned structure", "helps stabilize surrounding
  property values" and "clearing the way for future redevelopment".

- **Contradicted description (Nov 17).** "Competitive unit prices" where
  the agenda says "(One Bid Submitted)".

- **Identical items scored differently.** 47 word-for-word identical
  demolition items in one meeting carry significance scores from 3 to 7.

- **The stored dollar figure.** For Edwards Lake Road the regex stored
  $1,375,000, the original project estimate, where the city's cost is
  $792,237. The headline had the right figure.

## Minutes test results

Verdict on the site's current summary, judged against the official
minutes. Past tense was treated as correct wherever the minutes show the
item adopted.

| **Verdict**                                 | **Items** | **Share** |
|---------------------------------------------|-----------|-----------|
| Consistent with the minutes and informative | 175       | 54%       |
| Detail the minutes do not support           | 92        | 28%       |
| Missed the key fact                         | 20        | 6%        |
| Wrong party or fact                         | 13        | 4%        |
| Vague                                       | 9         | 3%        |
| Wrong amount, count or total                | 6         | 2%        |
| Outcome wrong                               | 5         | 2%        |
| Visibly truncated                           | 5         | 2%        |

A summary written from the minutes would be materially better on 145
items and about equal on 180. The current summary was better on none.

The "detail not supported" count is inflated by one habit: about 40 of
the 92 are the word "abandoned" applied to vehicles the minutes call
only "inoperable". One grader rated its meeting's errors as 7 material
and 27 minor.

Outcome errors and near misses:

- **Sept 15, Trap KTCHXXN liquor license.** Site: "Council considers
  liquor license". Minutes: application denied, one aye, six nays.

- **Sept 15, Boys and Girls Club rezoning.** Site: "Zoning change
  approved". Minutes: a hearing was set for Oct 13; the item is marked
  not recommended by the Zoning Advisory Committee.

- **Sept 29, Welcome Mart license transfer.** Site: "approved". Minutes:
  withdrawn, no vote.

- **Sept 29, affordable housing density bonus.** Site: "removed from
  zoning code... will make it harder to build affordable multi-family
  housing". Minutes: only a hearing was set, and the draft removes one
  district from the bonus while keeping it for three others. The meeting
  summary repeats the error.

- **Sept 22, Pratt-Ensley rezoning.** Site: "moves to final vote".
  Minutes: adopted on second reading.

- **Sept 8, rezoning hearing resolution.** First failed 0 to 8, then
  reconsidered and adopted 7 to 0. Not mentioned on the site.

- **Sept 1, P Legendary lounge license.** Adopted 5 to 2, the only split
  vote of the meeting. Not mentioned on the site.

Other examples:

- **Grant applications as grants won.** "City secures $5M federal
  grant", "$4M federal grant" (Sept 15) and "City secures $3.5M
  federal grant" (Sept 29) where the council only authorized applying.
  Match figures given on the site do not appear in the minutes.

- **Counts.** "137 blighted properties" where the minutes list 233 (Sept
  15). "285 properties" where the adopted list has 252 and 91 more were
  withdrawn (Sept 29). The Sept 15 meeting summary also says 14
  demolition orders (minutes: 28) and 1 vehicle abatement (minutes: 26).

- **"Sole-source" without basis.** Applied to the $7.5M police uniform
  contract, which the minutes say was bought through a purchasing
  cooperative, and to ten other purchases across the five meetings.

- **Who pays.** "City funds violence intervention program $1.15M" where
  the minutes say Jefferson County agreed to reimburse the city.

- **Lawsuits characterized.** "Use-of-force claim... involving police
  conduct" for a settlement where the minutes give only a case name,
  number and amount.

- **A missing item.** A Sept 15 resolution cutting a Woodlawn
  affordable-housing project from 16 homes to 11 and removing its
  federal housing funds has no counterpart on the site.

- **Blank or vague expense items.** The minutes list every traveler,
  trip and amount. For Sept 8 these add to about $62,000 (computed by
  script, not stated in the minutes).

## The minutes as a source

- **Full text.** Four of the five PDFs (129 to 194 pages) carry an
  appendix with the full text of nearly every resolution and ordinance.
  Body text could be recovered for almost every site item in those
  meetings. The Sept 1 PDF is 30 pages and ends at an appendix cover
  sheet with nothing behind it; whether the clerk published it that way
  or the Granicus file is incomplete is not known.

- **Votes.** Named roll calls with mover and seconder, including
  abstentions and the one denial. No discussion is recorded.

- **No agenda item numbers.** The minutes use resolution and ordinance
  numbers and put the consent block first. Matching to site items has to
  be by text, which worked for every item because the minutes repeat the
  agenda captions nearly word for word.

- **Withdrawals are easy to miss.** They appear in a note after the
  signature block.

- **Errors in the minutes themselves.** A roll call naming three people
  not on that meeting's roll; two resolutions headed "withdrawn and
  reconsidered" but recorded as adopted; stated property counts that do
  not match the lists (289 against 272, 274 against 270); conflicting
  refund totals; a struck-through number whose markup is lost in the
  text layer.

- **Timing.** About ten weeks after the meeting. Nothing from October
  onward has minutes yet.

## What this suggests for docket.pub

1.  **Add an outcome pass from the minutes.** When minutes are adopted,
    match each item by caption text, record adopted, amended, denied,
    withdrawn or hearing set, attach the roll call, and rewrite the item
    from the full resolution text. Until then, label item text as
    scheduled business, not as decided.

2.  **Stop the model from adding description.** Rewrite the prompt
    examples with placeholders and ban characterizations the source does
    not contain. "Abandoned" and "sole-source" alone account for a large
    share of the faults found.

3.  **Take counting and adding away from the model.** Count parcels and
    sum charges in code and pass the result in.

4.  **Read the stage tags.** First reading, second reading, public
    hearing and consent markers sit in the agenda's margins and
    headings, which the current text extraction drops.

5.  **Label each amount by its role.** New money, cumulative total,
    ceiling, amount requested, amount received.

6.  **Build the meeting summary from checked facts and outcomes, not
    from item headlines.**

7.  **Check figures against the source in code**, whichever source is
    used. The minutes need this as much as the agenda does.

## Limits of this test

- **The comparison reads were done by a stronger model than the pipeline
  uses.** Part of the improvement is the model, not the source document.
  The test shows what is achievable, not what a like-for-like swap would
  produce.

- **Each meeting was graded once, by one grader.** Graders differed on
  how strictly to count boilerplate and single unsupported words. Counts
  are indicative, not precise.

- **Tense was normalized after the fact in the agenda test.** Two
  graders had counted past-tense wording as an error; those items were
  moved to accurate using the graders' own breakdowns.

- **Some pages were read from extracted text, not as images.** Long
  parcel lists and templated appendix pages were parsed by script and
  spot-checked.

- **Quote verification.** Every evidence quote was checked in code
  against the PDF text: 489 of 491 in the agenda test (the two misses
  are a hyphen lost at a line break) and 1,107 of 1,107 in the minutes
  test. This confirms the quotes exist in the source. It does not
  confirm each grading judgment.

- **Ten meetings, one city, one season.** Birmingham's agendas are
  born-digital with a clean text layer. Scanned documents were not
  tested.
