"""The first tuning sample's votes set against the mended matcher's proposals (plan
`birmingham-vote-linking-pilot-rematch`, M6): a second keyed file of the same rows, in the
same order and strata, whose proposal for each row is the one the new proposals file holds
for the row's vote. `compare-links` then scores it against the same blind readings.

    02-rescore.py <keyed file as drawn> <new proposals> <item file> <keyed file to write>

A row of the consent agenda's vote keeps the item it asks about: it is a link when the
vote's new proposal still holds that item, and no link (reason `not_taken`) when not.
Tuning only: every line read is asserted to be of a tuning meeting.
"""
import csv
import json
import sys

from docket.services.pilot_snapshot import meeting_class


def main(argv):
    drawn, proposals, items, out = argv
    rows = list(csv.DictReader(open(drawn, encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))
    new = {}
    for line in open(proposals, encoding="utf-8"):
        p = json.loads(line)
        assert p["class"] == "tuning" and meeting_class(p["clip"]) == "tuning"
        new[str(p["vote_id"])] = p
    number = {}
    for line in open(items, encoding="utf-8"):
        r = json.loads(line)
        assert meeting_class(r["clip"]) == "tuning"
        number[r["item_id"]] = str(r["printed_number"])
    columns = list(rows[0].keys())
    changed = 0
    for row in rows:
        p = new[row["vote_id"]]
        before = (row["proposal"], row["method"], row["item_id"])
        if row["stratum"] == "consent_section":
            asked = int(row["item_id"])
            if p["proposal"] == "link" and (asked in p["item_ids"] or asked in p["other_rows"]):
                row.update(proposal="link", method=p["method"], reason="", evidence=p["evidence"] or "")
            else:
                row.update(proposal="unlinked", method="", reason="not_taken", evidence="")
        elif p["proposal"] == "link":
            row.update(proposal="link", method=p["method"], reason="", item_id=str(p["item_ids"][0]),
                       printed_number=number[p["item_ids"][0]], evidence=p["evidence"] or "")
        else:
            row.update(proposal=p["proposal"], method="", reason=p["reason"] or "", item_id="", printed_number="", evidence="")
        row.update(proposed="", quote="", operator="", operator_note="")
        if before != (row["proposal"], row["method"], row["item_id"]):
            changed += 1
            print("row %s (%s, vote %s, clip %s): %s -> %s" % (
                row["n"], row["stratum"], row["vote_id"], row["clip"], " ".join(before).strip(),
                " ".join((row["proposal"], row["method"] or row["reason"], row["printed_number"])).strip()))
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(columns) + "\n")
        for row in rows:
            f.write("\t".join(row[c] for c in columns) + "\n")
    print("rows=%d with another proposal than M5's=%d" % (len(rows), changed))


if __name__ == "__main__":
    main(sys.argv[1:])
