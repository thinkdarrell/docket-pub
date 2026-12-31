"""The rehearsal's rows settled, its figures and the operator's sheet (plan `birmingham-vote-linking-fixes`, M7).

    03-settle.py --run DIR

Run after the blind commit and after `compare-links` wrote `proposed` into the keyed file of the
research directory. It (1) writes the M7 session's proposed verdict and a quotation of the minutes
into the keyed file for each row on which the reading and the proposal differ (the verdicts are in
SETTLED below, each made by the session from the minutes; every quotation is checked to stand in
the minutes of the row's meeting), leaving every `operator` and `operator_note` cell empty;
(2) writes `m7-figures.txt`; (3) writes `rehearsal-sample.md`, the operator's sheet. Everything is
counted again from the files each time; a second run writes the same bytes. Tuning meetings only.
"""

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter, OrderedDict
from pathlib import Path

R = Path(__file__).resolve().parent.parent
KEYED = R / "rehearsal-sample.tsv"
BLIND = R / "rehearsal-sample-blind.tsv"
READINGS = R / "rehearsal-readings"

# row -> (verdict, kind, whose, quotation of the minutes, what the session read)
SETTLED = OrderedDict([
    (120, ("wrong", "a unit that holds two documents", "the reader of passages'",
           "and enter into the attached Interlocal Cooperation Agreement with the Jefferson County Department of Health",
           "The vote is the motion for unanimous consent on Ordinance No. 21-40, the interlocal agreement with the "
           "Jefferson County Department of Health, which is addendum item 43. The next ordinance is opened by the "
           "words `to pick up the following ordinance from the table: Case No. ZAC2020-00026 ORDINANCE NO. 2046-G`, "
           "which the reader of passages did not take as the start of a new document, so the unit runs over both "
           "(8,044 characters, four votes) and the case number of the second names item 1. By words alone the unit "
           "scores item 43 at 0.870 and item 1 at 0.685. Both blind readers answered 43.")),
    (144, ("wrong", "a unit that holds two documents", "the reader of passages'",
           "declare the NCAA Championships Announce Party to be held Wednesday, December 11, 2013 at",
           "The vote adopts Resolution No. 2342-13, the NCAA Championships Announce Party, which is addendum item "
           "52. Resolution No. 2343-13, `amending Resolution No. 718-13`, is printed after this vote's declaration "
           "with no line of introduction, so the reader of passages put both resolutions in one unit and the cited "
           "number of the second names item 53. Row 155, the vote on No. 2343-13, is linked to item 53 and is right. "
           "By words alone the unit scores item 52 at 0.866 and item 53 at 0.684. Both blind readers answered 52. "
           "A document printed with no introduction line is the kind `D277` already names.")),
    (75, ("should link", "the item is a stub", "the item side's",
          "John Hilliard, Councilor, City Council, Houston, TX, $1,139.56, June 18-20, 2021 to attend",
          "Resolution No. 935-21 approves the advance accounts of Hilliard and Parker for Houston. Item 84 is "
          "stored as `ITEM 84 TRAVEL ADDEMUM JUNE 17-20 PARKER AND HILLIARD`, 53 characters and no description: "
          "an addendum item the agenda PDF does not print. It scores 0.380 by words, under the floor. Both readers "
          "answered 84, each noting that the stub says June 17-20 and the minutes June 18-20.")),
    (78, ("should link", "the meeting's items are not an agenda's", "the item side's",
          "A Resolution relative to the application of Pizza Town LLC for the transfer of a Restaurant Retail Liquor License",
          "The consent agenda's own vote, left `no_consent_items`. The meeting had no stored item and was given "
          "61 items from its cached agenda (M5), but `agendas/1434.txt` is byte for byte `minutes-1434.txt`: the "
          "city's agenda link for that meeting serves the minutes. So the 61 items are cut from the minutes, none "
          "carries the consent mark, and the consent vote has nothing to take. Both readers answered item 3, the "
          "first matter the vote adopted, by the convention added after M6. It is the only meeting of the 225 with "
          "both files whose agenda text is its minutes text (tuning 1; held 0, counted only).")),
    (79, ("should link", "the true item under the floor", "the matcher's",
          "Lounge, LLC, for a Club Liquor Class II License to be used at Bosses Private Lounge, 1179 16th",
          "Resolution No. 575-21, NOT approving the Club Liquor Class II License of Bosses Private Lounge, which "
          "is item 6 (item 7 is the same applicant's dance permit, voted next). The unit is 960 characters and "
          "holds 0.499 of item 6's words by weight, 0.001 under the floor of 0.5; item 7 scores 0.305. The item's "
          "849 characters hold a long tail of who submitted and recommended it. Both readers answered 6.")),
    (96, ("should link", "the minutes print the document as a table, amended", "the item side's and the minutes'",
          "The following ordinance was picked up from the table: ORDINANCE NO. 21-70",
          "Item 9 (transferring $7,396.11 from District #5 Discretionary Projects, for HVAC equipment) is the only "
          "ordinance the minutes lay on the table: `by appropriating $7,396.11 to Parks and Recreation for HVAC "
          "equipment” be laid on the table.` Ordinance No. 21-70 is then `picked up from the table` and adopted. "
          "Its text is a budget table the PDF prints letter by letter (`$ ( 7 ,3 9 6`), and as adopted it totals "
          "$8,325.11 from Districts #4 and #1, not the agenda's $7,396.11 from District #5. Item 9 scores 0.316. "
          "Both readers answered 9 and both noted the changed figures. The session holds it `should link` on the "
          "words `picked up from the table` with one ordinance tabled; the operator may hold it `cannot tell`.")),
    (103, ("should link", "the unit takes in matters only read before the motion", "the reader of passages'",
           "ITEM 1, A public show cause hearing to consider the matter of revoking the business licenses issued to Club Euphoria",
           "The vote is the motion, carried 5 to 4, that `ITEM 1 ... be deferred thirteen (13) weeks`, printed under "
           "`THE FOLLOWING MATTER WAS DEFERRED:`. A deferral takes its document's item. The vote's unit is 6,948 "
           "characters because it begins at the end of the vote before and takes in two emergency purchase "
           "memoranda that were only read (items 76 and 77), so by words item 1 scores 0.878, item 77 0.744 and item "
           "76 0.663: `two_or_more`. And `Resolution No. 2399-18`, which stands in item 1 alone, is read as the "
           "unit's own heading number, so `cited_number` does not name the item. Both readers answered 1.")),
])

# The readers, as the harness reported each on its completion (tool calls, seconds) and as each
# reported its own `date -u` (UTC, 2026-12-29). Not counted from a file: observed by the session.
READERS = [
    ("A-1", 39, 38, 292, "06:13:41", "06:17:58"), ("A-2", 37, 25, 216, "06:13:39", "06:16:44"),
    ("A-3", 38, 34, 354, "06:13:41", "06:19:01"), ("A-4", 36, 48, 366, "06:13:40", "06:19:16"),
    ("A-5", 5, 9, 67, "06:13:39", "06:14:26"), ("B-1", 35, 34, 295, "06:13:39", "06:18:05"),
    ("B-2", 35, 29, 266, "06:13:41", "06:17:35"), ("B-3", 35, 31, 249, "06:13:41", "06:17:21"),
    ("B-4", 35, 40, 310, "06:13:41", "06:18:19"), ("B-5", 15, 15, 128, "06:13:41", "06:15:25"),
    ("C-1", 2, 11, 69, "06:20:09", "06:21:02"),
]


def table(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def single(text):
    return re.sub(r"\s+", " ", text).strip()


def tuning(clip):
    return int(hashlib.md5(clip.encode()).hexdigest()[:8], 16) % 4 in (2, 3)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    run = Path(p.parse_args().run)
    keyed = table(KEYED)
    columns = list(keyed[0].keys())
    blind = {int(r["n"]): r for r in table(BLIND)}
    sets = {"A": {}, "B": {}, "C": {}}
    for path in sorted(READINGS.glob("readings-*.tsv")):
        for r in table(path):
            sets[path.name[9]][int(r["n"])] = r
    assert all(tuning(r["clip"]) for r in keyed)
    assert sorted(sets["A"]) == sorted(sets["B"]) == sorted(blind) == list(range(1, len(keyed) + 1))

    # (1) the verdicts
    minutes = {}
    for r in keyed:
        n = int(r["n"])
        assert not r["operator"] and not r["operator_note"]
        if n in SETTLED:
            verdict, _kind, _whose, quote, _read = SETTLED[n]
            clip = r["clip"]
            if clip not in minutes:
                minutes[clip] = single((run / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8"))
            assert single(quote) in minutes[clip], f"row {n}: the quotation is not in the minutes"
            assert r["proposed"] in ("differs", "should link", verdict), (n, r["proposed"])
            r["proposed"], r["quote"] = verdict, quote
        else:
            assert r["proposed"] == "right", (n, r["proposed"])
    with open(KEYED, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, columns, delimiter="\t", quoting=csv.QUOTE_NONE, lineterminator="\n")
        w.writeheader()
        w.writerows(keyed)

    def same(a, b):
        norm = lambda x: "none" if x.strip().lower() in ("none", "-", "—") else x.strip().lower()
        return norm(a) == norm(b)

    differ = [n for n in sorted(blind) if not same(sets["A"][n]["item"], sets["B"][n]["item"])]
    out = []
    say = out.append
    say("The rehearsal reading (M7), counted from the committed files by m7-scripts/03-settle.py.")
    say("A score: no rule was adjusted on these meetings. Every verdict is the M7 session's proposal; the operator's column is empty.")
    say("")
    say("1. The two readings")
    kinds = Counter(("one item" if blind[n]["asks"] else "which item") for n in blind)
    dk = Counter(("one item" if blind[n]["asks"] else "which item") for n in differ)
    say(f"rows={len(blind)} | A and B the same={len(blind) - len(differ)} differed={len(differ)} "
        f"({', '.join(map(str, differ))})")
    for k in ("which item", "one item"):
        say(f"  {k}: rows={kinds[k]} the same={kinds[k] - dk[k]} differed={dk[k]}")
    key = {int(r["n"]): r for r in keyed}
    for n in differ:
        a, b, c = sets["A"][n]["item"], sets["B"][n]["item"], sets["C"][n]["item"]
        side = "A" if same(c, a) else "B" if same(c, b) else "neither"
        k = key[n]
        prop = k["printed_number"] if k["proposal"] == "link" else "none"
        say(f"  row {n} (clip {k['clip']}): A={a} B={b} C={c} (C with {side}) | proposed: {k['proposal']}"
            f"{' ' + k['reason'] if k['reason'] else ''} | the proposal as an answer: {prop}: "
            f"with A={'yes' if same(prop, a) else 'no'} with B={'yes' if same(prop, b) else 'no'} "
            f"with C={'yes' if same(prop, c) else 'no'}")
    unsure = [n for n in sorted(blind) if "unsure" in blind[n]["note"].lower()]
    say(f"rows whose merged note says `unsure`: {len(unsure)} ({', '.join(map(str, unsure))})")
    say("")
    say("2. Right of read, per method, as proposed (threshold per method ceil(0.95 n); overall ceil(0.97 n))")
    methods = [m for m in ("consent_section", "amount", "case_number", "cited_number", "text", "text+order",
                           "text+series") if any(r["method"] == m for r in keyed)]
    links = [r for r in keyed if r["proposal"] == "link"]
    assert {r["method"] for r in links} == set(methods)
    big_n = big_right = 0
    for m in methods:
        rows = [r for r in links if r["method"] == m]
        c = Counter(r["proposed"] for r in rows)
        need = math.ceil(0.95 * len(rows))
        small = len(rows) < 20
        if not small:
            big_n += len(rows)
            big_right += c["right"]
        say(f"  {m}: rows={len(rows)} right={c['right']} wrong={c['wrong']} cannot tell={c['cannot tell']} | "
            f"threshold {need} | " + ("under 20 rows: too small to show 95%" if small else
                                       ("meets" if c["right"] >= need else "MISSES")))
    c = Counter(r["proposed"] for r in links)
    need = math.ceil(0.97 * len(links))
    say(f"  all links: rows={len(links)} right={c['right']} wrong={c['wrong']} cannot tell={c['cannot tell']} | "
        f"threshold {need} | {'meets' if c['right'] >= need else 'MISSES'} ({100 * c['right'] / len(links):.1f}%)")
    need = math.ceil(0.97 * big_n)
    say(f"  links of the methods with 20 rows or more: rows={big_n} right={big_right} | threshold {need} | "
        f"{'meets' if big_right >= need else 'MISSES'} ({100 * big_right / big_n:.1f}%)")
    say("  links proposed wrong: " + "; ".join(
        f"row {n} ({key[n]['method']}, {SETTLED[n][2]}: {SETTLED[n][1]})" for n in SETTLED if SETTLED[n][0] == "wrong"))
    say("")
    say("3. Votes with no link (the make-up of the hand-rulings queue; not pass or fail)")
    unl = [r for r in keyed if r["proposal"] == "unlinked"]
    for y in sorted({r["meeting_date"][:4] for r in unl}):
        rows = [r for r in unl if r["meeting_date"][:4] == y]
        c = Counter(r["proposed"] for r in rows)
        say(f"  {y}: rows={len(rows)} right (no item read)={c['right']} should link={c['should link']} "
            f"cannot tell={c['cannot tell']}")
    c = Counter(r["proposed"] for r in unl)
    say(f"  all: rows={len(unl)} right={c['right']} should link={c['should link']} cannot tell={c['cannot tell']}")
    say("  by the reason the matcher gave: " + " ".join(
        f"{k}={v}" for k, v in sorted(Counter(r["reason"] for r in unl).items())))
    say("  should link, by the reason the matcher gave: " + " ".join(
        f"{k}={v}" for k, v in sorted(Counter(r["reason"] for r in unl if r["proposed"] == "should link").items())))
    for n in SETTLED:
        if SETTLED[n][0] == "should link":
            say(f"  row {n} (clip {key[n]['clip']}, {key[n]['reason']}): read {blind[n]['item']} | {SETTLED[n][1]} "
                f"| {SETTLED[n][2]}")
    say("")
    say("4. Votes proposed no item (a vote wrongly marked no_item is an error counted apart)")
    noi = [r for r in keyed if r["proposal"] == "no_item"]
    c = Counter(r["proposed"] for r in noi)
    say(f"  rows={len(noi)} right (read none)={c['right']} should link={c['should link']} cannot tell={c['cannot tell']}")
    close = [int(r["n"]) for r in noi if "close the nominations" in blind[int(r["n"])]["quote"]]
    affirm = [int(r["n"]) for r in noi if "affirm" in (blind[int(r["n"])]["quote"] + blind[int(r["n"])]["note"]).lower()]
    say(f"  of them a motion to close the nominations of an appointment, which the conventions do not place: "
        f"{len(close)} ({', '.join(map(str, close))}); each read none with `unsure`, the item of the appointment named")
    say(f"  of them a motion to affirm the status of the agenda's actions (the virtual meetings of 2021), which the "
        f"conventions do not name: {len(affirm)} ({', '.join(map(str, affirm))}); each read none")
    say("")
    say("5. Every row, by what was proposed and the verdict")
    for k, v in sorted(Counter((r["stratum"], r["proposal"], r["method"] or r["reason"], r["proposed"])
                               for r in keyed).items()):
        say(f"  stratum {k[0]}: {k[1]} {k[2]}: {k[3]}={v}")
    say(f"  rows={len(keyed)} | `proposed` filled={sum(1 for r in keyed if r['proposed'])} | `operator` filled="
        f"{sum(1 for r in keyed if r['operator'] or r['operator_note'])}")
    say("")
    say("6. The readers (tool calls and seconds as the harness reported each; the two times as each reader's `date -u`)")
    for name, rows, calls, secs, t0, t1 in READERS:
        say(f"  {name}: rows={rows} tool calls={calls} seconds={secs} ({secs / rows:.1f} a row, "
            f"{calls / rows:.1f} calls a row) | {t0} to {t1}")
    ab = [x for x in READERS if x[0][0] != "C"]
    say(f"  A and B together: row readings={sum(x[1] for x in ab)} seconds={sum(x[3] for x in ab)} "
        f"({sum(x[3] for x in ab) / sum(x[1] for x in ab):.1f} a row reading)")
    (R / "m7-figures.txt").write_text("\n".join(out) + "\n", encoding="utf-8")

    # (3) the operator's sheet
    items = {}
    for line in open(run / "out" / "items-tuning.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if d["printed_number"] is not None:
            text = single(d.get("description") or "") or single(d.get("title") or "")
            items.setdefault((str(d["clip"]), str(d["printed_number"])), text)

    def item_text(clip, number, cut=230):
        text = items.get((clip, str(number)), "")
        return (text[:cut] + "…") if len(text) > cut else text

    def proposal(r):
        if r["proposal"] == "link":
            return f"item {r['printed_number']} by `{r['method']}` ({r['evidence']})"
        if r["proposal"] == "no_item":
            return "no item (procedural)"
        return f"no link (`{r['reason']}`" + (f"; {r['evidence']}" if r["evidence"] else "") + ")"

    md = []
    w = md.append
    w("# The rehearsal sample, for the operator (M7)")
    w("")
    w("155 rows from the tuning meetings of 2013, 2018 and 2021: 107 proposed links, 30 votes left unlinked, 18 "
      "votes proposed no item. Every row was read blind by two readers who did not see each other's work or the "
      "proposal; the two rows they differed on were read by a third. The readings were committed before the "
      "proposals were opened. Each verdict below is the M7 session's proposal, made from the minutes; the "
      "`operator` column of `rehearsal-sample.tsv` is empty and is yours. The figures are in `m7-figures.txt`.")
    w("")
    w(f"As proposed: links right {c_links(links)} of {len(links)}; votes left unlinked that should have linked "
      f"{sum(1 for r in unl if r['proposed'] == 'should link')} of {len(unl)}; votes proposed no item that should "
      f"have linked {sum(1 for r in noi if r['proposed'] == 'should link')} of {len(noi)}; rows held `cannot tell` "
      f"{sum(1 for r in keyed if r['proposed'] == 'cannot tell')}.")

    def block(n):
        r, b = key[n], blind[n]
        verdict, kind, whose, quote, read = SETTLED[n]
        w(f"### Row {n}: vote {r['vote_id']}, clip {r['clip']}, {r['meeting_date']}: `{verdict}`")
        w("")
        w(f"- The minutes: “{quote}”")
        w(f"- Proposed: {proposal(r)}" + (f": “{item_text(r['clip'], r['printed_number'])}”"
                                          if r["proposal"] == "link" else ""))
        a, bb = sets["A"][n]["item"], sets["B"][n]["item"]
        w(f"- Read: A {a}, B {bb}" + (f", C {sets['C'][n]['item']}" if n in sets["C"] else "")
          + (f": “{item_text(r['clip'], b['item'])}”" if b["item"].strip().isdigit() else ""))
        w(f"- Kind of miss: {kind} ({whose}).")
        w(f"- {read}")
        w("")

    w("")
    w("## Links proposed that are wrong (2)")
    w("")
    w("Both are one kind: the reader of passages put two documents in one unit, and a number of the second "
      "document named the item for a vote on the first.")
    w("")
    for n in SETTLED:
        if SETTLED[n][0] == "wrong":
            block(n)
    w("## Votes left unlinked that should have linked (5, all of 2021)")
    w("")
    w("Five different kinds, one row each.")
    w("")
    for n in SETTLED:
        if SETTLED[n][0] == "should link":
            block(n)
    w("## Rows held `cannot tell` (0)")
    w("")
    w("None. Row 96 above is the nearest to it.")
    w("")
    w("## Rows the two readers differed on (2)")
    w("")
    for n in differ:
        r, b = key[n], blind[n]
        w(f"- Row {n} (clip {r['clip']}, vote {r['vote_id']}): A {sets['A'][n]['item']}, B {sets['B'][n]['item']}, "
          f"C {sets['C'][n]['item']}. Proposed: {proposal(r)}. Verdict `{r['proposed']}`. “{single(b['quote'])[:160]}”")
    w("")
    w("Row 86: reader A went by the tally number `mins.py --tallies` prints, which in that meeting runs one ahead of "
      "the sheet's index (it counts an `Ayes:` line with no `Nays:` line), and so read the vote before; B and C read "
      "the unit the sheet prints, a resolution from the floor. A's was the slip, and the aid caused it. Row 153: a "
      "motion to close the nominations inside the resolution appointing a councilmember; B read it as a step of the "
      "appointment (item 1), A and C as a motion on how the meeting is run (none), each `unsure`.")
    w("")
    w("## Two motions the conventions do not place (a question for the operator, not a miss)")
    w("")
    w(f"- A motion to close the nominations of an appointment: rows {', '.join(map(str, close))}. Proposed no item; "
      "read none, `unsure`. If the operator rules that it takes the appointment's item, these three are `no_item` "
      "votes that should have linked.")
    w(f"- A motion “to affirm the status of the proposed actions contained on the agenda” (the virtual meetings of "
      f"2021): rows {', '.join(map(str, affirm))}. Proposed no item; read none by every reader.")
    w("")
    w("## Every row")
    w("")
    w("| n | clip | date | vote | proposed | A | B | C | verdict | the minutes (the reading's quotation, cut) |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for r in keyed:
        n = int(r["n"])
        b = blind[n]
        asks = f"item {b['asks']}? " if b["asks"] else ""
        q = single(b["quote"]).replace("|", "/")
        w(f"| {n} | {r['clip']} | {r['meeting_date']} | {r['vote_id']} | {asks}{proposal(r)} | {sets['A'][n]['item']} "
          f"| {sets['B'][n]['item']} | {sets['C'][n]['item'] if n in sets['C'] else ''} | {r['proposed']} | "
          f"{q[:90]}{'…' if len(q) > 90 else ''} |")
    (R / "rehearsal-sample.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(out))


def c_links(links):
    return sum(1 for r in links if r["proposed"] == "right")


if __name__ == "__main__":
    main()
