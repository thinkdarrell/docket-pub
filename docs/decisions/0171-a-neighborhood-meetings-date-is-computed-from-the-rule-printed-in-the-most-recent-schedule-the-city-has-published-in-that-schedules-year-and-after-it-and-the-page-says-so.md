# 0171 — A neighborhood meeting's date is computed from the rule printed in the most recent schedule the city has published, in that schedule's year and after it, and the page says so

## Decision

The city's own published schedule is the only source of a neighborhood meeting's date, and no third-party site is read. The rule printed for an association gives its dates in the schedule's year and in every later year until a later schedule is saved, never in an earlier one. Every date in a later year than the schedule's (a carried date) says which year's schedule it comes from and the day docket.pub last found no later one on the city's page, on the entry itself, so in the calendar feed too, and under the list with a link to that page. A row that states no recurring day is given no dates. No date is moved or annotated for a holiday.

## Rationale

This record supersedes `0110`. It keeps all of `0110` but its last clause: the printed rule is still the one source, the schedule PDF is still saved beside its hand transcription and compared with it on every run, Glen Iris and Bridlewood are still undated and named with the schedule's own words, and a holiday still changes nothing (`D156`). What changes is "no date is produced for a year other than the schedule's".

`0110` stopped at the year because a rule carried forward "would print dates under a link to a document that does not cover them", and it named the cost: the neighborhood section empty from January 1 until the next schedule is saved (`D161`). On 2026-12-28 that cost was three days away and already showing. The city's page listed its 2026 schedule and none for another year, the 60-day window had held no January or February meeting since early November, and from 2027-01-01 the page, the feed and each association's own feed would have listed no neighborhood meeting at all, while 97 associations went on meeting by rules the city had not changed and had not printed again. The operator decided the same day, in his words: "we can change that rule, the purpose of that rule was to prevent using some third party site, not be super strict around birmingham city produced items".

The alternative was to wait for the city's 2027 schedule. It would have kept every listed date under a document that names its year, and it would have cost the section for as long as the city took, a time docket.pub has no way to know, with nothing on the page for a resident to go by in the meantime. A limit of one carried year was also considered and lost for the same reason a year later: it empties the section again on the next January 1 with the rules unchanged.

A carried date is still docket.pub's reading of a city document, but "the city has published nothing newer" is docket.pub's own claim, and an undated claim goes stale without anyone seeing it (`docs/PRINCIPLES.md`, "Source or silence"). So the claim is dated and linked: the schedule file holds the city's page and the day a person last looked at it and found no schedule for a later year, both required, and each carried entry and the page's paragraph print that day, the page with a link, so a reader can check it. The day is kept by hand and nothing fetches the city's page; `D280` in `docs/DEBT.md` holds the trigger for looking again. Nothing is produced for a year before the schedule's, because a later schedule says nothing about what an association did before it.

`docs/specs/coming-up.md` states the behaviour.

## Date

2026-12-28, Darrell Nance (operator), on the question put by Claude; built by plan `birmingham-neighborhood-dates-in-2027`.

## Status

accepted
