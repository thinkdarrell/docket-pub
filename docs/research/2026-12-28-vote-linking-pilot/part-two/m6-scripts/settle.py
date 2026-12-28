"""Settle the rows of a tuning sample of proposed links and write its keyed files and
its sheet for the operator (plan `birmingham-vote-linking-pilot-rematch`, M6).

    settle.py 1     the first sample: tuning-sample.tsv (M5's proposals), tuning-sample-after.tsv
                    (the mended matcher's proposals for the same votes) and tuning-sample.md
    settle.py 2     the second sample: tuning-sample-2.tsv and tuning-sample-2.md

Run after `compare-links` has filled `proposed` in the keyed file. Every row gets a
verdict (`right`, `wrong`, `should link`, `cannot tell`) and a quotation of the minutes: the
quotation of the blind reading of the row, each checked again to stand in the minutes of the
row's meeting. The rows `compare-links` left `differs` or `should link` are settled below, by
hand, each read against the minutes with both readings in view. The `operator` columns are
left empty. Tuning only: every clip is asserted to be of a tuning meeting.
"""
import csv
import json
import re
import shutil
import sys
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
PART = Path(__file__).resolve().parents[1]

KINDS = {
    "short": "A text link to a short item made of common words. The vote is a resolution from the floor that is on "
             "no agenda; an item of a line or two (a withdrawn item's marker, a notice of a veto) holds few words, "
             "and the resolution's own words (a date, `adopted by the Council`) cover half of them.",
    "several": "A unit whose words hold several matters. Matters disposed of with no roll call are printed before "
               "the one the roll was called on, inside the same vote's passage; the amount of an earlier one named "
               "its item.",
    "reader": "The reader's, not the matcher's: a second document printed with no introduction line. The minutes "
              "print `RESOLUTION NO.` and the next document straight after a declaration, with no `The following "
              "resolution was introduced` line; the reader does not see it open, so the vote stays in the unit of "
              "the document before and takes that document's item.",
    "read": "A consent item the consent agenda's vote did not adopt. The agenda marks the item `CONSENT`; the minutes "
            "do not print it among the consent resolutions but later, under `The following was read by the City "
            "Clerk:`, with no roll call. The consent vote takes every item the agenda marks, and nothing checks an "
            "item's words against the consent agenda's passage.",
    "alike": "No link where two or three items are alike. The true item is first or second by words, and another "
             "item of like text (the same applicant's other licence, another budget ordinance) is within the lead "
             "of 0.15, so the text method names none.",
    "under": "No link where the item's words are not the document's. The agenda's line and the resolution say the "
             "same thing in other words (a garbled agenda line, a table of figures, `nominating two members` "
             "against the members' names), and the true item stays under the floor of 0.5.",
}

# n: (verdict of M5's proposal, verdict of the mended matcher's proposal, kind, what the minutes show)
SETTLED_1 = {
    49: ("should link", "should link", "alike",
         "Resolution No. 896-10 denies the Special Retail Liquor License at Razzle: item 1. Item 2 is the dance permit "
         "at the same address (Resolution No. 897-10, the next vote). Scores 0.632 for item 1 and 0.641 for item 2."),
    64: ("should link", "should link", "under",
         "A motion to amend the resolution supporting the Legislature's funding of the Genesis Corporation: item 40, "
         "whose agenda line is garbled (`AMEND THE LANGUAGE TO A Resolution EXPRESSING THE COUNCIL'S INTENT`). Score 0.300."),
    74: ("wrong", "wrong", "short",
         "Resolution No. 1592-16 is a resolution of recognition from the floor, on no agenda. Proposed item 107, "
         "`Notice from the City Clerk of the Mayor's Veto of Resolution No. 1515-16`, at 0.520. Not mended: one row "
         "of this kind is left after the mend of withdrawn items."),
    79: ("should link", "should link", "under",
         "Resolution No. 1396-10, estimated expense accounts, adopted by itself: item 44 or 45, two withdrawn consent "
         "items of the same words; agenda order makes it 44 and the words cannot say which. The reader's part: "
         "Resolution No. 1395-10 (a condolence, adopted with no roll call) is printed in the same passage with no "
         "introduction line, so the unit's words are of two documents."),
    92: ("wrong", "right", "short",
         "Resolution No. 245-10 is a resolution of recognition from the floor, on no agenda. Proposed item 27, whose "
         "whole text is `CONSENT ITEM 27. WITHDRAWN`, at 0.526. Mended: a withdrawn item has no score by words; the "
         "vote is now left with no link."),
    101: ("should link", "should link", "alike",
          "Ordinance No. 10-94, the Capital Budget: item 6. Items 8 and 9 are the Corrections Fund and the Capital "
          "Improvement Fund budgets, whose lines share nearly every word: 0.991, 0.982, 0.978."),
    103: ("should link", "right", "alike",
          "Resolution No. 504-22, the emergency contract for the roadway at the 2900 Block of 15th Avenue North, "
          "$50,000.00: item 78. Item 77, the receiving of the notice of that emergency, was first by words (0.692 "
          "over 0.640) and the amount was refused for it. Mended: an amount names an item over the floor; the vote "
          "is now linked to item 78 by `amount`."),
    110: ("wrong", "right", "several",
          "`THE FOLLOWING MATTERS WERE REFERRED TO COMMITTEE:` three matters referred with no roll call, then the "
          "Civil Rights Activist Committee's appointment ($40,000.00, item 43) referred by this roll call. Proposed "
          "item 13 by the amount $186,046.67 of the second matter. Mended: of the items a unit's amounts name, the "
          "one named last; the vote is now linked to item 43."),
    115: ("should link", "should link", "alike",
          "Ordinance No. 16-223 appropriates $425,396.42 to Law Department, Claims, from Fund Balance; item 56 "
          "(addendum, `AFTER CONSENT READOPTED`) is the same department, account and source at $375,000.00, and the "
          "vote stands right after the consent agenda's. The amounts differ, so the operator may hold this `cannot "
          "tell`. Scores 0.514 for item 56 and 0.456 for item 8."),
    173: ("should link", "should link", "under",
          "Ordinance No. 22-33 further amends the General Fund Budget; its table is garbled in the minutes' text and "
          "its total is $39,530,975.00, where item 29 opens with $11,630,975.00 (one line of the table). Score 0.298."),
    183: ("should link", "should link", "under",
          "Resolution No. 1864-22 nominates Walter Body and one other to the Park and Recreation Board: item 20, "
          "`nominating two (2) members to the Birmingham Parks and Recreation Board`. Score 0.414."),
    196: ("wrong", "wrong", "reader",
          "The vote (3 ayes, 3 nays, 1 abstained) is on Resolution No. 2813-16, the wellness agreement with Employee "
          "Care Management LLC: item 15. It is printed straight after the declaration on Resolution No. 2811-16 "
          "(Triangle Foods, item 2), and the vote was read into that unit and given item 2 by a number the first "
          "document cites. Not mended: the reader is not changed in this milestone."),
}
# n: (verdict of the mended matcher's proposal, the same, kind, what the minutes show)
SETTLED_2 = {
    8: ("wrong", "wrong", "read",
        "Item 27, the judgment in Sharon Alexander v. City of Birmingham ($44,460.00), is marked `CONSENT` on the "
        "agenda. The minutes print it, and item 28's judgment after it, only after tally 9, under `The following was "
        "read by the City Clerk:`, with no vote; the consent resolutions before tally 0 do not hold it. Proposed as "
        "one of the consent vote's 71 items. Not mended: one row of this kind."),
    50: ("should link", "should link", "under",
         "The same unit as row 79 of the first sample (its other vote): Resolution No. 1396-10, estimated expense "
         "accounts: item 44 or 45, two withdrawn consent items of the same words; agenda order makes it 44. A "
         "withdrawn item has no score by words since the mend, so the reason is now `no_candidate`."),
    52: ("should link", "should link", "under",
         "Row 173 of the first sample again: Ordinance No. 22-33, the budget amendment whose table is garbled in the "
         "minutes' text: item 29. Score 0.298."),
    62: ("should link", "should link", "under",
         "Resolution No. 120-16, the employees' `ADVANCE` accounts, lists names, cities and amounts; item 54 says "
         "only `A Resolution approving the advanced expense accounts of city employees`. Score 0.212."),
    75: ("wrong", "wrong", "reader",
         "Row 196 of the first sample again: the vote is on Resolution No. 2813-16 (the wellness agreement, item 15), "
         "printed with no introduction line after the declaration on Resolution No. 2811-16, and takes that "
         "document's item 2. The reader's; not mended."),
}


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def read(path):
    return list(csv.DictReader(open(path, encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))


def write(path, rows):
    columns = list(rows[0].keys())
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(columns) + "\n")
        for row in rows:
            f.write("\t".join(row[c] for c in columns) + "\n")


def items_by_id():
    out = {}
    for line in (RUN / "out" / "items-tuning.jsonl").open(encoding="utf-8"):
        row = json.loads(line)
        assert meeting_class(row["clip"]) == "tuning"
        out[str(row["item_id"])] = flat((row.get("description") or "").strip() or row.get("title") or "")
    return out


def settle(keyed, blind, settled, which, minutes):
    """Fill `proposed` and `quote`; return the count of quotations found in the minutes."""
    found = 0
    for row, own in zip(keyed, blind):
        assert (row["n"], row["vote_id"]) == (own["n"], own["vote_id"])
        assert meeting_class(row["clip"]) == "tuning"
        n = int(row["n"])
        if row["proposed"] != "right":
            assert n in settled, f"row {n} is `{row['proposed']}` and not settled"
            row["proposed"] = settled[n][which]
        elif n in settled:
            assert settled[n][which] == "right", (n, "the comparison says right, the settlement", settled[n][which])
        row["quote"] = own["quote"]
        if row["clip"] not in minutes:
            minutes[row["clip"]] = flat((RUN / "minutes" / f"minutes-{row['clip']}.txt").read_text(encoding="utf-8"))
        found += flat(own["quote"]) in minutes[row["clip"]] and 0 < len(own["quote"]) <= 200
        row["operator"] = row["operator_note"] = ""
    return found


def tally(rows, title):
    print(title)
    strata = []
    for row in rows:
        if row["stratum"] not in strata:
            strata.append(row["stratum"])
    links = [row for row in rows if row["proposal"] == "link"]
    none = [row for row in rows if row["proposal"] != "link"]

    def count(of, verdict):
        return sum(1 for row in of if row["proposed"] == verdict)

    for stratum in sorted(strata):
        of = [row for row in rows if row["stratum"] == stratum]
        print("  stratum %s: rows=%d right=%d wrong=%d should link=%d cannot tell=%d" % (
            stratum, len(of), count(of, "right"), count(of, "wrong"), count(of, "should link"), count(of, "cannot tell")))
    for method in sorted({row["method"] for row in links}):
        of = [row for row in links if row["method"] == method]
        print("  proposed links by %s: %d right=%d wrong=%d" % (method, len(of), count(of, "right"), len(of) - count(of, "right")))
    print("  proposed links: %d right=%d wrong=%d" % (len(links), count(links, "right"), len(links) - count(links, "right")))
    plain = [row for row in links if row["method"] != "consent_section"]
    print("  proposed links, the consent agenda's apart: %d right=%d wrong=%d" % (len(plain), count(plain, "right"), len(plain) - count(plain, "right")))
    print("  votes proposed no link: %d right=%d should link=%d" % (len(none), count(none, "right"), len(none) - count(none, "right")))


def said(row, items):
    if row["proposal"] != "link":
        return "no link (%s)" % row["reason"]
    text = items.get(row["item_id"], "")
    return "item %s by `%s`: %s" % (row["printed_number"], row["method"], text[:90] + ("..." if len(text) > 90 else ""))


def cell(text):
    return text.replace("|", "/")


def sheet(name, title, intro, rows, blind, after, settled, items):
    out = ["# " + title, "", *intro, ""]
    which = {int(row["n"]): row for row in rows}
    own = {int(row["n"]): row for row in blind}
    later = {int(row["n"]): row for row in after} if after else {}
    out += ["## Rows proposed `wrong` or `should link`, by kind of miss", ""]
    for kind, words in KINDS.items():
        of = [n for n in sorted(settled) if settled[n][2] == kind]
        if not of:
            continue
        out += ["### " + words.split(".")[0] + " (rows %s)" % ", ".join(map(str, of)), "", words, ""]
        for n in of:
            row = which[n]
            answer = own[n]["item"]
            out += ["- Row %d, vote %s, clip %s, %s, tally %s. The minutes: \"%s\". The reading: %s. Proposed: %s. Verdict: **%s**. %s" % (
                n, row["vote_id"], row["clip"], row["meeting_date"], own[n]["index"], own[n]["quote"],
                ("item " + answer) if answer not in ("none", "yes", "no") else answer, said(row, items), row["proposed"], settled[n][3])]
            if later and (later[n]["proposal"], later[n]["item_id"]) != (row["proposal"], row["item_id"]):
                out += ["  After the mend: %s. Verdict: **%s**." % (said(later[n], items), later[n]["proposed"])]
        out += [""]
    out += ["## Every row", "",
            "`asks`: the item a consent row asks about. `reading`: the blind reading's answer. The operator's column is in the `.tsv`.", "",
            "| n | vote | clip, tally | asks | the minutes say | reading | proposed | verdict |", "|---|---|---|---|---|---|---|---|"]
    for row in rows:
        n = int(row["n"])
        verdict = row["proposed"] if row["proposed"] == "right" else "**%s**" % row["proposed"]
        if later and (later[n]["proposal"], later[n]["item_id"]) != (row["proposal"], row["item_id"]):
            verdict += "; after the mend %s: %s" % (said(later[n], items).split(":")[0], later[n]["proposed"])
        out += ["| %d | %s | %s, %s | %s | %s | %s | %s | %s |" % (
            n, row["vote_id"], row["clip"], own[n]["index"], own[n]["asks"], cell(own[n]["quote"]), own[n]["item"],
            cell(said(row, items)), verdict)]
    (PART / name).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("wrote: %s (%d bytes)" % (name, len("\n".join(out)) + 1))


def main(argv):
    items, minutes = items_by_id(), {}
    if argv[0] == "1":
        blind = read(PART / "tuning-sample-blind.tsv")
        keyed, after = read(RUN / "out2" / "tuning-sample.tsv"), read(RUN / "out2" / "tuning-sample-after.tsv")
        found = settle(keyed, blind, SETTLED_1, 0, minutes)
        settle(after, blind, SETTLED_1, 1, minutes)
        print("rows=%d quotations in the minutes=%d not=%d" % (len(keyed), found, len(keyed) - found))
        tally(keyed, "the first sample, M5's proposals, as settled:")
        tally(after, "the first sample's votes, the mended matcher's proposals, as settled:")
        for name, rows in (("tuning-sample.tsv", keyed), ("tuning-sample-after.tsv", after)):
            write(RUN / "out2" / name, rows)
            shutil.copyfile(RUN / "out2" / name, PART / name)
        sheet("tuning-sample.md", "The tuning sample of proposed links, for the operator: 200 rows", INTRO_1, keyed, blind, after, SETTLED_1, items)
    else:
        blind = read(PART / "tuning-sample-2-blind.tsv")
        keyed = read(RUN / "out2" / "tuning-sample-2.tsv")
        found = settle(keyed, blind, SETTLED_2, 0, minutes)
        print("rows=%d quotations in the minutes=%d not=%d" % (len(keyed), found, len(keyed) - found))
        tally(keyed, "the second sample, the mended matcher's proposals, as settled:")
        first = {(row["vote_id"], row["asks"]) for row in read(PART / "tuning-sample-blind.tsv")}
        fresh = [row for row, own in zip(keyed, blind) if (own["vote_id"], own["asks"]) not in first]
        tally(fresh, "the second sample, the rows that were no row of the first sample:")
        write(RUN / "out2" / "tuning-sample-2.tsv", keyed)
        shutil.copyfile(RUN / "out2" / "tuning-sample-2.tsv", PART / "tuning-sample-2.tsv")
        sheet("tuning-sample-2.md", "The second tuning sample of proposed links, for the operator: %d rows" % len(keyed), INTRO_2, keyed, blind, None, SETTLED_2, items)


INTRO_1 = [
    "Plan `birmingham-vote-linking-pilot-rematch`, M6. One row is one stored vote of a tuning meeting. `proposed` is what "
    "the matcher of M5 proposed for it (an item by a method, or no link); `reading` is what a blind reading of the minutes "
    "found (an item's printed number, `none`, or on a consent row `yes`/`no` to the item asked about); the verdict is the "
    "session's proposal, not a ruling: `right`, `wrong` (a link to another item, or to an item where there is none), or "
    "`should link` (no link proposed where the vote acted on an item). The quotation is of the minutes of the row's meeting. "
    "Three rules were mended after this sample was compared; where the mended matcher proposes otherwise for a row, the row "
    "says so (`tuning-sample-after.tsv` holds those proposals for all 200 rows).",
    "",
    "The minutes' words in full are in `tuning-sample-blind.md`; to rule, fill `operator` in `tuning-sample.tsv`.",
]
INTRO_2 = [
    "Plan `birmingham-vote-linking-pilot-rematch`, M6. Drawn after the mend with the key `tuning-links-2` and read blind the "
    "same way, so that the figure is not only of rows the rules were mended on. Columns as in `tuning-sample.md`. The "
    "proposals are the mended matcher's.",
]

if __name__ == "__main__":
    main(sys.argv[1:])
