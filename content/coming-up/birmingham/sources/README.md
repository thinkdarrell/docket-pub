# Source saved for the "What's coming up" page

The city's own file, fetched on 2026-12-28 and kept as fetched, so a reviewer can check every row of `../neighborhood-schedule.yaml` against the page it was transcribed from. It is a working copy for checking the transcription, not something the site serves: the page links the public address. `src/docket/services/neighborhood_schedule.py` refuses to load the schedule when this file's SHA-256 is not the one below, which is also recorded in the YAML's `source` block.

| File | What it is | Public address | Read | SHA-256 |
| --- | --- | --- | --- | --- |
| `NA_Meeting_Schedule_2026_rev._0.pdf` | "City of Birmingham Community Resource Services Division Neighborhood Association Meeting Schedule", printed "Revised 2/18/2026". Five pages, one table of 99 associations: the association, its meeting date and time, the meeting type, and the meeting information. | https://s3.us-east-2.amazonaws.com/assets.birminghamal.gov/s3fs-public/2026-02/NA_Meeting_Schedule_2026_rev._0.pdf | 2026-12-28 | `d4095019285c1ed619d7787d389591ea3b407ad6ef9c3cafaf821e5713f8ef9a` |

When the city publishes a later revision or the next year's schedule, the new PDF is saved here, this row and the YAML are updated together, and the transcription is checked again. The procedure is owned by `docs/specs/coming-up.md`, "Saving a later revision or the next year's schedule".
