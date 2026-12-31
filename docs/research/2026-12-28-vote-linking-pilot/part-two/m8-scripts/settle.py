"""Settle the rows of the final sample and write the sheet for the operator (plan
`birmingham-vote-linking-pilot-rematch`, M8). Run after `compare-links`, never before.

    settle.py <keyed file as compare-links left it> <keyed file to write> <sheet to write>

Every row gets a proposed verdict and a quotation of the minutes. A row where the
blind reading and the proposal agree keeps `right` and the blind reading's
quotation. The rows below were each read against the minutes by the M8 session
after the comparison; their verdicts and reasons are written here by hand. The
operator's two columns are left empty. It matches no vote to an item.
"""
import csv
import json
import math
import sys
from collections import Counter, OrderedDict

from common import HERE, RUN, flat, minutes

BLIND = HERE.parent / "final-sample-blind.tsv"

# n: (verdict, kind of miss, quotation or None for the blind reading's, why)
LIKE = "like items of one series, within the lead (two_or_more)"
STUB = "the item file holds no text of the item, only a stub"
NOITEMS = "the copy holds no item row for the meeting (no_items)"
SETTLED = OrderedDict([
    (5, ("wrong", "a consent item the minutes defer by a motion of its own",
         "be deferred to the regular meeting on Tuesday, August 10, 2010 at 9:30 o’clock a.m.",
         "Item 4 (Avia Luxor Limousines) is marked CONSENT(ph) but its words stand nowhere before the consent vote's tally; after the last tally the minutes defer it to August 10 by a motion without a roll call. The consent vote did not adopt it.")),
    (84, ("wrong", "a resolution from the floor given an unlike item by its words",
          None,
          "Resolution No. 2433-16, opposing statewide Amendment 14, introduced from the floor; no item of the agenda holds it. The proposed item 23 is a demolition at 14 Center Place S.W. (text score 0.510 over 0.351).")),
    (40, ("cannot tell", "the one bond ordinance of the minutes against the one bond item of the agenda, amount and series differing",
          "THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS,",
          "The minutes adopt Ordinance No. 16-61, $42,735,000 General Obligation Refunding Bonds, Series 2016-B; item 57 prints $23,990,000.00 General Obligation Refunding Bonds, Series 2016A [First Reading]. It is the only bond ordinance of the minutes and the only bond item of the agenda, and the minutes name neither 2016A nor $23,990,000. The blind reading gave 57 with `unsure`, as the proposal does; the minutes do not say that the two are one matter.")),
    (73, ("cannot tell", "the one bond ordinance of the minutes against the one bond item of the agenda, amount and series differing",
          "THE PAYMENT OF $42,735,000 GENERAL OBLIGATION REFUNDING BONDS,",
          "The motion for unanimous consent on the same Ordinance No. 16-61 as row 40; the same doubt.")),
    (16, ("should link", LIKE, None, "Item 23, the Birmingham Fund budget: one of sixteen budget ordinances (items 11 to 26) that differ in the fund's name alone.")),
    (56, ("should link", LIKE, None, "Item 25, the Land Bank Authority Fund budget; the same series.")),
    (67, ("should link", LIKE, None, "Item 15, the Tax Increment Financing Fund budget; the same series.")),
    (78, ("should link", LIKE, None, "Item 20, the Corrections Fund budget; the same series.")),
    (103, ("should link", LIKE, None, "Item 18, the Fuel Tax Fund budget; the same series.")),
    (52, ("should link", LIKE, None, "Item 14: nine quit deeds to the Salvation Army (items 8 to 16) differ by the City Account alone; the minutes print City Account 5789 in this ordinance and the agenda prints it in item 14.")),
    (55, ("should link", LIKE, None, "Item 9, City Account 5784; the same series.")),
    (70, ("should link", LIKE, None, "Item 9, City Account 5784 (the adoption after row 55's motion).")),
    (60, ("should link", LIKE, None, "Item 13, City Account 5788; the same series.")),
    (75, ("should link", LIKE, None, "Item 13, City Account 5788 (the adoption after row 60's motion).")),
    (59, ("should link", LIKE, None, "Item 1, the Arlington-West End Urban Renewal Plan; item 2 is the like resolution for Downtown West.")),
    (165, ("should link", LIKE, None, "Item 2, the Downtown West Urban Renewal Plan; item 1 is the like resolution for Arlington-West End.")),
    (152, ("should link", STUB, None, "Addendum item 60, whose text in the item file is `GMB Basketball` and nothing more; the minutes' resolution is the agreement with GMB Basketball, LLC.")),
    (25, ("should link", STUB, None, "Item 46, the dedication of the Tuscaloosa Avenue Relocation Record Map (Case No. SUB2008-00109): the item file's text of items 1, 21 and 46 is `WITH 1 & 21` and the like; the agenda's own text names the matter.")),
    (153, ("should link", STUB, None, "Item 21, the vacation of Tuscaloosa Avenue; the item file's text is `WITH 1 & 46`.")),
    (42, ("should link", NOITEMS, None, "ITEM 34 of the agenda's text (HABD Repayment and Seven Springs to Residential Infrastructure Support).")),
    (57, ("should link", NOITEMS, None, "ITEM 77 of the agenda's text (the advance account of Renee Kemp-Rotan).")),
    (87, ("should link", NOITEMS, None, "ITEM 39 of the agenda's text (the parks capital budget ordinance).")),
    (54, ("should link", NOITEMS, None, "ITEM 21 of the agenda's text ($6,525.00 to the Legion Field camp).")),
    (58, ("should link", NOITEMS, None, "ITEM 57 of the agenda's text (Waypoint Investments, 801 Tom Martin Drive).")),
    (150, ("should link", NOITEMS, None, "CONSENT ITEM 25 of the agenda's text (Black & White Photography), voted by itself as Ordinance No. 22-48.")),
    (151, ("should link", NOITEMS, None, "ITEM 23 of the agenda's text (quitclaim to John Regal, $5,321.67).")),
    (158, ("should link", NOITEMS, None, "ITEM 23 of the agenda's text (the motion for unanimous consent before row 151's adoption).")),
    (162, ("should link", NOITEMS, None, "ITEM 22 of the agenda's text (quitclaim to John Regal, $5,077.83).")),
    (167, ("should link", NOITEMS, None, "ITEM 22 of the agenda's text (the motion for unanimous consent before row 162's adoption).")),
    (163, ("should link", NOITEMS, None, "ITEM 1 of the agenda's text (Case No. ZAC2021-00022, 4641 Highway 280).")),
    (133, ("should link", NOITEMS, None, "The consent agenda's vote of a meeting with no item row: the agenda's text prints 32 `CONSENT ITEM` markers. The blind reading gave `none` with `unsure` because one number cannot answer a vote on many items, and the comparison so read `right`; that was a gap of the M8 session's convention, not a finding that the vote acted on no item.")),
])
REMARKS = {
    85: "The item file lists the same advance accounts twice, as items 50 and 63; the blind reading gave 50 with `unsure`, and the proposal is 50.",
    88: "A sympathy resolution from the floor; the addendum items 41 to 43 of this meeting have no text in the item file, so it cannot be ruled out that it is one of them.",
}
THRESHOLD_OVERALL, THRESHOLD_METHOD, THRESHOLD_UNLINKED = 0.97, 0.95, 0.05
# links by method of the held_out proposals (m7-figures.txt): the whole class, and the lines the sample was drawn from (clip 1572 left out)
HELD = {"consent_section": 1218, "amount": 90, "case_number": 14, "cited_number": 6, "text": 110, "text+order": 12}
DRAWN_FROM = {"consent_section": 1188, "amount": 90, "case_number": 14, "cited_number": 6, "text": 105, "text+order": 12}


def table(path):
    return list(csv.DictReader(open(path, encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))


def main(argv):
    keyed, blind = table(argv[0]), {r["n"]: r for r in table(BLIND)}
    assert [r["n"] for r in keyed] == [str(i) for i in range(1, 182)]
    items = {}
    for line in open(RUN / "out" / "items-held.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d["class"] == "held_out":
            items.setdefault((str(d["clip"]), str(d["printed_number"])), flat(d.get("description") or d.get("title") or ""))
    texts, missing = {}, []
    for row in keyed:
        n, own = int(row["n"]), blind[row["n"]]
        compared = row["proposed"]
        if n in SETTLED:
            verdict, kind, quote, why = SETTLED[n]
            assert compared != "right" or n in (40, 73, 133), n
            row.update(proposed=verdict, quote=flat(quote or own["quote"]))
        else:
            assert compared == "right", (n, compared)
            row.update(quote=own["quote"])
        assert not row["operator"] and not row["operator_note"]
        if row["clip"] not in texts:
            texts[row["clip"]] = flat(minutes(row["clip"]))
        if not row["quote"] or len(row["quote"]) > 200 or row["quote"] not in texts[row["clip"]]:
            missing.append(row["n"])
    print("rows=%d quotations in the minutes=%d not=%d %s" % (len(keyed), len(keyed) - len(missing), len(missing), " ".join(missing)))
    assert not missing
    cols = list(keyed[0].keys())
    with open(argv[1], "w", encoding="utf-8", newline="") as f:
        f.write("\t".join(cols) + "\n")
        for row in keyed:
            f.write("\t".join(row[c] for c in cols) + "\n")

    links = [r for r in keyed if r["proposal"] == "link"]
    rest = [r for r in keyed if r["proposal"] != "link"]
    out = []

    def say(line=""):
        out.append(line)
        print(line)

    def need(n, share):
        return math.ceil(share * n - 1e-9)

    say("proposed links: %d %s" % (len(links), " ".join("%s=%d" % kv for kv in sorted(Counter(r["proposed"] for r in links).items()))))
    rates = {}
    for m in HELD:
        rows = [r for r in links if r["method"] == m]
        c = Counter(r["proposed"] for r in rows)
        rates[m] = (c["right"], len(rows), c["cannot tell"])
        small = len(rows) < 20
        say("  %-16s rows=%2d right=%2d wrong=%d cannot tell=%d | threshold ceil(0.95 n)=%d | %s" % (
            m, len(rows), c["right"], c["wrong"], c["cannot tell"], need(len(rows), THRESHOLD_METHOD),
            ("too small to show 95%% (fewer than 20 rows); %s" % ("no miss" if c["right"] == len(rows) else "a miss")) if small
            else ("holds" if c["right"] >= need(len(rows), THRESHOLD_METHOD) else "does not hold")))
    for label, rows in (("all links as drawn", links), ("links as drawn without the consent agenda's", [r for r in links if r["method"] != "consent_section"])):
        right = sum(r["proposed"] == "right" for r in rows)
        ct = sum(r["proposed"] == "cannot tell" for r in rows)
        say("%s: right=%d of %d (%.1f%%) | threshold ceil(0.97 n)=%d | %s | were the %d `cannot tell` ruled right: %d of %d, %s" % (
            label, right, len(rows), 100.0 * right / len(rows), need(len(rows), THRESHOLD_OVERALL),
            "holds" if right >= need(len(rows), THRESHOLD_OVERALL) else "does not hold", ct, right + ct, len(rows),
            "holds" if right + ct >= need(len(rows), THRESHOLD_OVERALL) else "does not hold"))
    for label, weights in (("the held_out proposals the sample was drawn from (clip 1572 left out)", DRAWN_FROM), ("all held_out proposals", HELD)):
        for sub, ms in (("with the consent agenda's links", list(HELD)), ("without them", [m for m in HELD if m != "consent_section"])):
            total = sum(weights[m] for m in ms)
            w = sum(weights[m] * rates[m][0] / rates[m][1] for m in ms) / total
            w2 = sum(weights[m] * (rates[m][0] + rates[m][2]) / rates[m][1] for m in ms) / total
            say("weighted by each method's share of %s, %s (%d links): %.2f%% right | threshold 97%% | %s | were the `cannot tell` ruled right: %.2f%%, %s" % (
                label, sub, total, 100 * w, "holds" if w >= THRESHOLD_OVERALL else "does not hold", 100 * w2, "holds" if w2 >= THRESHOLD_OVERALL else "does not hold"))
    c = Counter(r["proposed"] for r in rest)
    say("votes proposed no link: %d right=%d should link=%d | threshold floor(0.05 n)=%d | recorded, does not decide the bar (the operator, 2026-12-28)" % (
        len(rest), c["right"], c["should link"], math.floor(THRESHOLD_UNLINKED * len(rest))))
    for key, name in ((lambda r: r["meeting_date"][:4], "year"), (lambda r: r["reason"], "reason")):
        say("  by %s: %s" % (name, "; ".join("%s rows=%d should link=%d" % (k, sum(1 for r in rest if key(r) == k), sum(1 for r in rest if key(r) == k and r["proposed"] == "should link")) for k in sorted({key(r) for r in rest}))))
    kinds = Counter(SETTLED[int(r["n"])][1] for r in rest if r["proposed"] == "should link")
    say("  by kind: %s" % "; ".join("%s=%d" % kv for kv in sorted(kinds.items())))
    with_items = [r for r in rest if r["reason"] != "no_items"]
    say("  of the %d rows of meetings that have item rows: should link=%d" % (len(with_items), sum(r["proposed"] == "should link" for r in with_items)))
    ni = [r for r in rest if r["proposal"] == "no_item"]
    say("votes proposed `no_item`: %d right=%d should have had a link=%d" % (len(ni), sum(r["proposed"] == "right" for r in ni), sum(r["proposed"] != "right" for r in ni)))
    say("all rows: %s" % " ".join("%s=%d" % kv for kv in sorted(Counter(r["proposed"] for r in keyed).items())))

    def proposal(row):
        if row["proposal"] == "link":
            return "item %s by `%s`%s" % (row["printed_number"], row["method"], " (%s)" % row["evidence"] if row["evidence"] else "")
        return "no link (`%s`, %s)" % (row["proposal"], row["reason"])

    def reading(own):
        return ("adopted by the consent vote: %s" % own["item"]) if own["asks"] else ("item %s" % own["item"] if own["item"] != "none" else "none")

    md = ["# The final sample of proposed links, for the operator's ruling: 181 rows", "",
          "Plan `birmingham-vote-linking-pilot-rematch`, M8. Each row is one stored vote of a held_out meeting. `proposed` is what the matcher proposed (an item by a method, or no link); `blind` is what a reader who had not seen the proposal read from the minutes; `verdict` is the M8 session's proposal, not a ruling. The operator's column in `final-sample.tsv` is empty. The rows that are not `right` come first, by kind of miss; the table of every row is at the foot. The whole words of each vote are in `final-sample-blind.md`, by the same row number.", "",
          "## The figures, as proposed", ""]
    md += ["    " + line for line in out] + [""]
    md += ["## Rows not proposed `right`", ""]
    order = [("wrong", "Links proposed `wrong`"), ("cannot tell", "Links held `cannot tell`"), ("should link", "Votes proposed no link that should have had one")]
    for verdict, head in order:
        md += ["### " + head, ""]
        groups = OrderedDict()
        for n, (v, kind, _, why) in SETTLED.items():
            if v == verdict:
                groups.setdefault(kind, []).append(n)
        for kind, ns in groups.items():
            md += ["#### %s (%d rows: %s)" % (kind[0].upper() + kind[1:], len(ns), ", ".join(str(n) for n in sorted(ns))), ""]
            for n in sorted(ns):
                row, own = keyed[n - 1], blind[str(n)]
                md.append("- **Row %d**, vote %s, %s, clip %s, tally %s. Proposed: %s. Blind: %s. Verdict: **%s**." % (
                    n, row["vote_id"], row["meeting_date"], row["clip"], own["index"], proposal(row), reading(own), row["proposed"]))
                md.append("  Minutes: \"%s\"" % row["quote"])
                for label, num in (("Proposed item", row["printed_number"]), ("Item read", own["asks"] or (own["item"] if own["item"] != "none" else ""))):
                    text = items.get((row["clip"], num)) if num else None
                    if text and not (label == "Item read" and num == row["printed_number"]):
                        md.append("  %s %s: %s" % (label, num, text[:220]))
                md.append("  %s" % SETTLED[n][3])
                if own["note"]:
                    md.append("  The blind reading's note: %s" % own["note"][:400])
                md.append("")
    md += ["### Rows proposed `right` that the operator may want to see", ""]
    for n, text in REMARKS.items():
        row, own = keyed[n - 1], blind[str(n)]
        md += ["- **Row %d**, vote %s, clip %s. Proposed: %s. Blind: %s. %s" % (n, row["vote_id"], row["clip"], proposal(row), reading(own), text), ""]
    md += ["## Every row", "", "| n | vote | date | clip | tally | proposed | blind | verdict | minutes |", "|---|---|---|---|---|---|---|---|---|"]
    for row in keyed:
        own = blind[row["n"]]
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            row["n"], row["vote_id"], row["meeting_date"], row["clip"], own["index"], proposal(row).replace("|", "/"),
            reading(own), row["proposed"], row["quote"][:110].replace("|", "/")))
    open(argv[2], "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("wrote: %s and %s" % (argv[1], argv[2]))


if __name__ == "__main__":
    main(sys.argv[1:])
