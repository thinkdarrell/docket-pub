# (number assigned when a plan graduates this) — An address a reader types is turned into a district and not stored, and the boundaries are the city's own current layer

## Decision

An address typed into the district lookup is sent to the US Census geocoder, placed inside the city's own current council district layer saved in the repository with its source and retrieval date, and then dropped: no table, log line or analytics event holds it. What is kept is the district, and for a street watch the street name. Birmingham's 2018 Open Data file is never used.

## Rationale

A watch list already shows what a reader cares about; a stored house address beside it shows where they live, and nothing in V1 needs it. The alternative, keeping the address so the lookup need not be repeated, would make a breach of this database a list of homes and would add a line to the privacy policy that the draft does not have. `track.js` sends a search text of 40 characters or fewer as an event, and "1234 Maple St" is 13, so the lookup form must not be a search form.

The city's own layer, because the 2018 file holds the plan from before the 2022 redistricting and differs from the current layer on 63 of 918 sampled in-city points, while the current layer agrees with the plan adopted in 2022 on all but 2 of 1,195. Mobile's layer is layer 1 of `Operational_Map_Data1_MS` on the city's REST server. Census only, because a commercial geocoder would be one more company that receives addresses. The files are saved in the repository because a milestone session may not fetch from a city's server. Evidence: `docs/research/2027-01-01-reader-accounts-open-questions/02-district-boundaries.md` and `05-privacy-and-terms.md`.

Neither city's REST service states a reuse licence; that is the operator's to settle.

## Date

2027-01-01, proposed by the research session (Claude); not yet ruled on by the operator.

## Status

draft
