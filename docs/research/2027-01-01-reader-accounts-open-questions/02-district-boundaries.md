# Open question 2: council district boundaries and address lookup

Research input of 2027-01-01, not current behaviour. Read with `README.md` in this directory, which says how the research was done and what was not verified. Paths that begin `gis/`, `matching/`, `probe/` or `../drafts/` name the researching session's work files, which are not in the repository; the drafts are beside this file as `privacy-draft.md`, `terms-draft.md` and `email-copy-draft.md`.


Retrieved and measured 2027-01-01 (UTC). Work files: `gis/` (`data/` downloads, `scripts/` code, `derived/` simplified sets, `geocode_results.json`, `geocode_run.log`, `compare_out.txt`).

## Answer to the open question

**Is Birmingham's 2018 Open Data GeoJSON current? No. It is stale and must not be used.**

- The 2018 file holds the pre-2022 plan: 11 features, councilor names from the 2013-2017 council (Johnathan Austin, Kim Rafferty, Marcus Lundy, Sheila Tyson). CKAN record modified 2018-04-18.
- Birmingham redistricted after the 2020 census in April 2022 (7-2 vote, per WBHM/BirminghamWatch search results). The current city layer on gisweb.birminghamal.gov differs from the 2018 file on **63 of 918 sampled in-city points (6.9%)**; at least 52 of the 63 are district-to-district moves (largest: 2 to 1, 1 to 4, 2 to 5, 5 to 9). Per-district symmetric difference over union: D1 24%, D2 10%, D3 13%, D4 12%, D5 30%, D6 20%, D7 9%, D8 18%, D9 5%. (Monte Carlo, 4,000 points over the bounding box, fixed seed; the sample is small, so read these as rough sizes, not exact areas.)
- The current city layer agrees with the plan adopted in 2022: against the consultant-published "Adopted_Birmingham_City_Council_Districts" layer (last edited 2022-04-27), only 2 of 1,195 sampled points changed district; the other 47 differences are in-city versus out-of-city (the consultant layer is whole census blocks, the city layer is clipped to city limits).

**Mobile's active council district layer: pulled.** It is layer 1 of `Operational_Map_Data1_MS` on maps.cityofmobile.org, 7 districts. I did not find it on an ArcGIS Hub site: one Hub API search returned nothing, so the city's own REST server is the source used.

## Sources

### Birmingham (9 districts) - current

- Layer: https://gisweb.birminghamal.gov/arcgis/rest/services/CityCouncil/CouncilDistricts/MapServer/0
- Query used: `https://gisweb.birminghamal.gov/arcgis/rest/services/CityCouncil/CouncilDistricts/MapServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson`
- Same data also at `.../arcgis/rest/services/EssentialsPublic/MapServer/70`.
- Features: 9. District field: `DISTRICT` (small integer). Also `COUNCILOR`.
- Download: 2,409,238 bytes, 59,022 vertices, 0.8 s.
- `editingInfo`: **absent** (MapServer layer, ArcGIS Server 11.5). No effective-date field. No licence or copyright text on the service (`licenseInfo` and `copyrightText` empty).
- Evidence it is maintained: the `COUNCILOR` values (Josh Vasa D3, Brian Gunn D4, Sonja Q. Smith D8) differ from the 2021-2025 council as I know it, so the layer was edited after the August 2025 election. That is an inference, not a date from the server.
- Terms: https://gisweb.birminghamal.gov/disclaimer.html says data are "for general reference only ... provided as is". No reuse licence stated.
- City map PDF of the 2022 plan: https://gisweb.birminghamal.gov/StandardMaps/CityCouncil/CityWideColor2022Nhood.pdf (Last-Modified 2022-07-19, 4.0 MB).
- City locator: `https://gisweb.birminghamal.gov/arcgis/rest/services/addresspoint_locator/GeocodeServer` advertises only `ReverseGeocode,Suggest`; `findAddressCandidates` returned error 400 "not supported". `PortalLocator/GeocodeServer` accepted the call but returned zero candidates for "710 20th St N" (one attempt, not investigated).
- Parcels: `https://gisweb.birminghamal.gov/arcgis/rest/services/Parcel/MapServer/0` has `ADDR`, `HSENO`, `STREET`, `ZIPP`, but **no council district attribute**. It also carries owner names: never request those fields.

### Birmingham - the 2018 open data file (stale)

- CKAN record: https://data.birminghamal.gov/dataset/birmingham-city-council-maps (licence: Creative Commons Attribution).
- Resource URL in the record: `http://birminghamsandbox.ogopendata.com/dataset/26db079c-7cfd-4020-950c-d41a1ec164f1/resource/7c5c2a3d-a473-4248-85dc-9b5936b0d4ed/download/councildistricts.geojson` - reachable, redirects to S3, 1,690,920 bytes.
- The same path on `data.birminghamal.gov` returned 404.

### Birmingham - adopted 2022 plan (third party, used only as a check)

- https://services2.arcgis.com/Z4oonA9tfgNvnlIk/arcgis/rest/services/Adopted_Birmingham_City_Council_Districts/FeatureServer/0 (owner `matthew.porter_Censeo`, layer name `City_Council_Districts_04_22`, `lastEditDate` 2022-04-27, 9 features, field `District`, 578,387 bytes).

### Mobile (7 districts) - current

- Layer: https://maps.cityofmobile.org/arcgis/rest/services/Operational_Map_Data1_MS/MapServer/1 (also `.../FeatureServer/1`)
- Query used: `https://maps.cityofmobile.org/arcgis/rest/services/Operational_Map_Data1_MS/MapServer/1/query?where=1%3D1&outFields=*&outSR=4326&f=geojson`
- Features: 7. District field: `name2` ("1".."7"); `name` is "District N"; `person`, `phone`.
- Download: 450,916 bytes, 11,003 vertices, 0.5 s.
- `editingInfo`: **absent**; no date fields on this layer. No licence text.
- Evidence it is current: `person` shows Samantha Ingram (D2) and Beau Fleming (D5); the county-hosted copy from January 2025 shows William Carroll and Joel Daves, so the city layer was edited after the 2025 election (inference).
- Redistricting: the council approved an ordinance reapportioning all seven districts on 2023-10-31 after the 2023 annexation (https://www.cityofmobile.gov/city-council/mobile-city-council-meeting-recap-october-31-2023/). Ordinance number not stated there. Search results for the city FAQ (https://www.cityofmobile.org/redistricting-faq) say the lines took effect with the 2025-08-26 municipal election; I did not read that page directly.
- Corporate limits: `.../Operational_Map_Data1_MS/MapServer/0`, the MOBILE feature has `rev_date` 2026-10-06. Limits do move: against the county copy below, 6 of 316 sampled District 7 points are now outside the city.
- County-hosted copy (check only): https://services2.arcgis.com/dJHAcAx6kccDBtM6/arcgis/rest/services/Political_Boundaries_of_Mobile_County/FeatureServer/7 (`lastEditDate` 2025-01-30, features revised 2025-01-09, 400,201 bytes). District assignment identical to the city layer on 2,340 of 2,346 sampled points; the 6 differences are the District 7 points above.
- Address points: https://maps.cityofmobile.org/arcgis/rest/services/Address_Points_MS/MapServer/0 - 155,867 points; `address`, `hsn`, `roadname`, `zipcode`, `city`. No council attribute.
- **Parcels with a council attribute (the oracle):** https://maps.cityofmobile.org/arcgis/rest/services/Parcel_Details_MS/MapServer/0 - fields `address`, `councildistrict`, `lat_y`, `long_x`, `muncode_desc`. Also carries owner names and mailing addresses: request only the four fields needed.

### Vestavia Hills - nothing to look up

Mayor and four council "places" are elected at large; places are seat labels, not areas (https://vhal.org/faqs-government). No district lookup applies.

### Homewood - wards exist, no GIS layer found

- Voters approved council-manager government on 2024-09-24. From the term that began November 2025 the council is the mayor plus four members, one per ward (was five wards, 11 members). Sources: https://www.cityofhomewood.com/new-govt-passed , https://thehomewoodstar.com/news/municipal-election-set-for-aug-26-as-city-enters-new-form-of/
- Only a PDF ward map was found: https://irp.cdn-website.com/441cb6f7/files/uploaded/4%20Ward%20Map_map.pdf (posted with the 2024-02-20 update at https://www.cityofhomewood.com/city-manager-update, described there as proposed). I did not confirm the adopting ordinance or that this PDF is the final map, and did not find a REST layer. Homewood needs a shapefile from the city before it can be supported.

## Geocoder trial (US Census)

Endpoint: `https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=...&benchmark=Public_AR_Current&format=json`. No key. The API document (https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html) states no rate limit and no terms; batch limit 10,000 records per file.

46 requests, sequential, 0.2 s apart, through this session's proxy:

| Measure | Result |
|---|---|
| HTTP errors | 0 of 46 |
| Latency | median 0.25 s, mean 0.27 s, max 0.52 s |
| Well-formed in-city addresses with ZIP | 38 of 40 matched (95%) |
| No match | "2000 Rev Abraham Woods Jr Blvd" (honorary street name), "601 Stanton Rd, Mobile" (exists in the city parcel layer), and an address sent with no city or state |
| Without ZIP, with city and state | matched (2 of 2) |
| More than one candidate | 1 (520 16th St N: input ZIP 35203, returned 35204) |

Failure modes that matter more than the misses - **confident wrong matches**:

- "1201 25th St Ensley, 35218" matched "1201 25TH ST N, 35234": a different place.
- "1112 Lincoln Ave" and "928 Lincoln Ave" (Mobile) matched "LINCOLN ST".
- "1224 Old Springville Rd" matched "1224 SPRINGVILLE RD"; "4 McGregor Ave S" matched "4 MCGREGOR AVE".
- Points are interpolated along street ranges, not rooftops. The Birmingham Zoo address (2630 Cahaba Rd) landed 13 m outside every district polygon, so the lookup said "not in the city". Four of 43 matched points were within 25 m of a boundary.

So the matched address must be shown back to the reader, and a match whose street name, suffix, or ZIP differs from the input must be treated as unconfirmed.

Alternatives:

- **Mobile's own layers** are better than any geocoder for Mobile: exact-match the typed address against `Parcel_Details_MS` and read `councildistrict` directly. Census then becomes the fallback.
- **Birmingham's own locator** did not geocode in this trial (see above).
- Mapbox and Geocodio were not tested. From general knowledge, not checked today: both need a key and are paid past a free tier; Mapbox restricts storing results.

## Point-in-polygon trial

`scripts/pip.py`: ray casting, even-odd, Polygon and MultiPolygon, holes excluded, bounding-box prefilter, plus distance to nearest boundary. No dependencies.

Districts found (Census point through the downloaded polygons):

- Birmingham: City Hall 5, Central Library 5, Civil Rights Institute 5, West End Library 6, Avondale Library 3, Five Points West Library 8, Springville Road Library 1, North Birmingham Library 9, Ramsay HS 6, Huffman HS 1, Legion Field 8, Vulcan Park 3, Zoo none (boundary), Rickwood Field 8, Sloss Furnaces 5, Woodlawn HS 4, Railroad Park 6, Wenonah HS 7, "Ensley Library" 9 (wrong geocode), Homewood and Vestavia city halls none (correct).
- Mobile: Government Plaza 2, Main Library 2, History Museum 2, Museum of Art 7, Murphy HS 2, LeFlore HS 1, Davidson HS 5, Ladd-Peebles 2, West Regional Library 4, Parkway Library 3, USA 7, Regional Airport 7, Spring Hill Library 5, Lincoln Ave samples 2, Heritage Dr 5, Seabreeze Rd 5, Magnolia Place Ct 6, Prichard City Hall none (correct).

Cross-checks:

- **Mobile, independent official attribute:** 16 addresses were found by address text in the city parcel layer. 15 of 15 in-city parcels carry the same `councildistrict` as the local result; the 16th (Prichard) is `N/A` there and "no district" locally. **16 of 16 agree.**
- **Birmingham, same polygons, city's server:** 22 of 22 points gave the same answer from the city's server-side intersect query as from the local code. This proves the algorithm, not the data. I found no independent per-address official source for Birmingham; the data-level check is the 2022 adopted-plan comparison above.

## Storage size

| Set | Bytes | gzip | Vertices |
|---|---|---|---|
| Birmingham as downloaded | 2,409,238 | - | 59,022 |
| Birmingham, district field only, 6 decimals | 1,345,476 | 295,536 | 59,021 |
| Birmingham, simplified about 2 m | 170,553 | 47,787 | 7,435 |
| Mobile as downloaded | 450,916 | - | 11,003 |
| Mobile, district field only, 6 decimals | 251,374 | 65,638 | 11,003 |
| Mobile, simplified about 2 m | 64,732 | 17,650 | 2,806 |

Simplified versus original: 1 of 1,373 (Birmingham) and 1 of 2,758 (Mobile) sampled points changed answer. Both cities fit in about 235 KB simplified. Checking the files into the repository as content (the pattern `content/coming-up/` already uses for a saved source) costs no database volume at all.

## Design notes

**Privacy-minimal flow.** Geocode on submit; compute the district in process; store only the city and district number (optionally the normalized street name). Never store or log the house number, the full address string, or coordinates. Note the address does leave the server: it is sent to the Census Bureau. Say so on the form. Keep it out of URLs (POST, not GET) and out of request logs.

**Outcomes the form needs.**
- One district: show it with the matched address echoed back and the boundary source link and retrieved date.
- No match, or matched street/ZIP differs from input: do not guess; offer a "pick your district" list with the city's map link.
- Matched but outside every polygon: "this address does not appear to be inside city limits", with the same manual pick (the zoo case shows this can be wrong at the edge).
- Within about 30 m of a boundary: show the result as uncertain and offer the manual pick.
- Manual pick is always available, so the feature never blocks on the geocoder.

**Keeping boundaries current.** Neither city layer exposes `editingInfo.lastEditDate`, so the planned lastEditDate comparison cannot work for these two sources. Store instead: source URL, retrieved date, feature count, and a hash of the normalized geometry plus district field. A monthly worker task refetches, recomputes the hash, and alerts the operator on any change (or on a fetch failure); it never replaces the stored set itself. Hash geometry and district number only, so a councilor name change does not page anyone. Mobile's limits changed between January 2025 and now, so changes are real.

**The 300-address acceptance test without hand labelling.**
- Mobile: sample parcels from `Parcel_Details_MS` stratified by `councildistrict` (fields `address`, `councildistrict`, `lat_y`, `long_x` only). The attribute is the expected answer. Keep only parcels whose own point is more than about 50 m from a boundary ("unambiguous interior"). Run each address through the real geocode-then-lookup path and require 100% agreement among those that match; report the match rate separately.
- Birmingham: no attribute oracle exists. Sample parcel addresses from the city parcel layer, take the expected district from the city's own server-side intersect on the parcel's point, apply the same 50 m rule. This tests geocoder placement against the city's parcel position, which is the part that can actually go wrong.
- Save the sample as a fixture with its retrieval date so the test does not call the network in `./tools/verify`; the live run belongs in the live tier.

## Not reached or not confirmed

- Birmingham's redistricting ordinance number and exact adoption date (WBHM article URL returned 404; the council page redirected and was not followed). "April 2022, 7-2" comes from search result summaries.
- Mobile's 2023 ordinance number and the FAQ page text.
- A City of Mobile ArcGIS Hub dataset for council districts.
- Any licence statement for either city's REST data; only Birmingham's 2018 CKAN record states one (CC-BY).
- Homewood's final adopted ward map and any GIS source for it.
- Census geocoder rate limits and terms (the API document states none).
- Mapbox and Geocodio (not tested).
- Birmingham parcel sampling: my paginated query with a land-use filter returned error 400 and was not retried.

