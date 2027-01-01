"""Write the class of every Birmingham clip: one row per digit-only clip of the saved Granicus listing.

    venv/bin/python docs/research/2027-01-01-vote-links-finish/make_classes.py <listing.json> > meeting-classes.tsv

The class is the pilot's (`meeting_class` of `docket.services.pilot_snapshot`, decision 0165): arithmetic on
the clip id, fixed before any row was read. `split` is `held` for `held_out` and `reserve`, `development` for
`tuning`. `spent` is `yes` for the held meetings of the years `D289` calls spent (2010, 2016, 2022, 2013, 2018,
2021) and for the four twin clips the pilot kept out (453, 454, 952, 953); such a meeting counts in no score.
"""
import json
import sys

from docket.services.pilot_snapshot import meeting_class

SPENT_YEARS = {2010, 2013, 2016, 2018, 2021, 2022}
TWIN_CLIPS = {"453", "454", "952", "953"}

rows = [r for r in json.load(open(sys.argv[1])) if r["external_id"].isdigit()]
rows.sort(key=lambda r: (r["date"], int(r["external_id"])))
print("clip\tmeeting_date\tyear\tclass\tsplit\tspent")
for r in rows:
    cls = meeting_class(r["external_id"])
    split = "held" if cls in ("held_out", "reserve") else "development"
    year = int(r["date"][:4])
    spent = "yes" if (split == "held" and year in SPENT_YEARS) or r["external_id"] in TWIN_CLIPS else "no"
    print(f"{r['external_id']}\t{r['date']}\t{year}\t{cls}\t{split}\t{spent}")
