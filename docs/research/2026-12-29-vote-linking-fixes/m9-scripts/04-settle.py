"""The final sample's rows settled, its figures and the operator's sheet (plan `birmingham-vote-linking-fixes`, M9).

    04-settle.py --run DIR

Run after the blind commit and after `compare-links` wrote `proposed` into the keyed file of the
research directory. It (1) writes the M9 session's proposed verdict and a quotation of the minutes
into the keyed file for each row on which the reading and the proposal differ and for each row it
holds `cannot tell` (the verdicts are in SETTLED below, each made by the session from the minutes;
every quotation is checked to stand in the minutes of the row's meeting), leaving every `operator`
and `operator_note` cell empty; (2) writes `m9-figures.txt`; (3) writes `final-sample.md`, the
operator's sheet. Everything is counted again from the files each time; a second run writes the
same bytes. It reads the held meetings of 2013, 2018 and 2021 that have a row in the sample, which
the sample spent, and no other meeting: of the held item file it keeps the lines of those clips.

Every verdict is a proposal for the operator, not a ruling. The script prints each figure beside its
threshold and says `at or above` or `below`; whether the bar is met is the operator's to say.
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
HERE = Path(__file__).resolve().parent
KEYED = R / "final-sample.tsv"
BLIND = R / "final-sample-blind.tsv"
READINGS = R / "final-readings"

# The proposed links of the held meetings of 2013, 2018 and 2021, both classes, per method: what the
# draw printed (`m9-run-01-rematch-and-draw.txt`), the weights of the weighted figure.
HELD_LINKS = OrderedDict([("consent_section", 3258), ("amount", 158), ("case_number", 78), ("cited_number", 14),
                          ("text", 253), ("text+order", 11), ("text+series", 10)])

SERIES = "like items of one series, and agenda order chose"
K_SERIES = "a series of like items, none clear of the others"
K_FLOOR = "the true item under the floor"
K_APPOINT = "a vote on appointing a nominee, read as procedural"

# row -> (verdict, kind, whose, quotation of the minutes or None for the reading's, what the session read)
SETTLED = OrderedDict([
    # links, by method
    (49, ("wrong", "a consent item voted by itself after the consent vote; the item is a stub no unit took",
          "the item side's and the consent rule's",
          "BE IT RESOLVED by the Council of the City of Birmingham that the employee ‘EXPENSE’ of the following be and the same is hereby approved for payment:",
          "Item 57 is `A Resolution approving the itemized expense accounts of city employees`, a consent item that "
          "names nobody. The consent agenda's vote is tally 1, at offset 68388. The item's document is Resolution "
          "No. 1717-18, printed at 319677 after tally 56 with a motion and a roll call of its own: at this meeting "
          "the consent resolutions were moved one by one. No unit could take a stub of nine words, so the consent "
          "vote was given it with two other leftovers (`3 consent items`). Both readers answered no.")),
    (112, ("cannot tell", "the item's document is not in the minutes' print", "the minutes'",
           "Janice Johnson-Browne Survey: Tuxedo Park $970.29",
           "Items 30 to 33 are four quit claim deeds to Janice Johnson-Browne for the same lot, three for $970.29 "
           "(accounts 2801, 2802, 2803) and item 33 for $983.78 (account 2573). The minutes print three ordinances "
           "in the consent stretch, Nos. 13-53, 13-54 and 13-55, with accounts 2801, 2802 and 2803; `983`, `2573` and "
           "an Ordinance No. 13-56 are nowhere in the minutes, and the next ordinance printed is 13-57. Item 33 is "
           "not among the matters the minutes list as withdrawn. Both readers answered no with `unsure`, each "
           "noting that a fourth ordinance may have been adopted and left out of the print. The minutes' words do "
           "not show the item adopted and do not show it dropped, so the session holds it `cannot tell`, which is "
           "not right.")),
    (113, ("wrong", "a consent item the minutes list as withdrawn in a note after the adjournment",
           "the consent rule's",
           "NOTE: The following matters were withdrawn: A Resolution determining that the building or structure located at 813 – 37th Place North, Birmingham, to be unsafe",
           "Item 38 is the demolition of 813 – 37th Place North. A speaker appeared about it (`Agenda Item No. 38`), "
           "the consent agenda was reconsidered, and the note after the signatures at the end of the minutes lists "
           "the resolution among the matters withdrawn. Its document is not printed in the consent stretch. The "
           "agenda does not print WITHDRAWN on it, and the rule of M4 reads the clerk's headings `THE FOLLOWING "
           "MATTER(S) WERE ...`, not this note. Both readers answered no.")),
    (194, ("wrong", "the unit takes in matters only listed before the motion", "the reader of passages'",
           "by appropriating $9,000,000.00 to Street Resurfacing, funds to be repaid from bond proceeds,” be deferred to the regular meeting Tuesday, March 12, 2013",
           "The vote defers the ordinance amending the General Fund and Capital Fund budgets by $9,000,000.00 for "
           "street resurfacing, which is item 11. The vote's unit begins at the end of the vote before and so "
           "takes in the list under `THE FOLLOWING MATTER(S) WERE REFERRED TO THE COMMITTEE OF THE WHOLE`, which "
           "names the Banks, Finley, White appointment `in an amount not to exceed $33,750.00`; that amount stands "
           "in item 49 alone, and `amount` gave the vote item 49. By words item 11 scores 0.930 and item 49 0.928. "
           "Both readers answered 11. The kind is the one row 103 of the rehearsal showed.")),
    (215, ("wrong", "an amount that stands in another document too (the same travel sum for another traveller)",
           "the matcher's",
           "Desmond Wilson, Media Specialist, City Council, Washington, DC, $1,685.70, March 10-13, 2018 to attend National League of Cities Congressional City Conference",
           "Resolution No. 446-18, advance accounts of Hilliard, Jones, Parker (Orlando, Montgomery), Perry and "
           "Wilson, introduced after the listed business and adopted by unanimous consent (tallies 4 and 5). Item "
           "47 is the consent resolution of advance accounts of Hoyt, O’Quinn, Parker (Washington), Pettway and "
           "others, printed in the consent stretch at offset 74175. `$1,685.70` is Parker's sum in item 47 and "
           "Perry's and Wilson's in No. 446-18: the same conference, the same sum, other travellers. No name of "
           "No. 446-18 but Parker's is in the agenda's text. By words item 47 scores 0.574. Both readers answered "
           "none: a resolution from the floor. This row and row 263 are the two votes of one unit.")),
    (263, ("wrong", "an amount that stands in another document too (the same travel sum for another traveller)",
           "the matcher's",
           "Desmond Wilson, Media Specialist, City Council, Washington, DC, $1,685.70, March 10-13, 2018 to attend National League of Cities Congressional City Conference",
           "The motion for unanimous consent on Resolution No. 446-18; the same unit as row 215, which see.")),
    (261, ("wrong", "a stub item of three words scores high by words", "the item side's and the matcher's",
           "Declaration of Vacation executed by WF Real Property Resources and Mortgage Realty, LLC, being the owners",
           "Resolution No. 2154-13, Case No. SUB 2013-00032, assenting to a vacation on behalf of WF Real Property "
           "Resources and Mortgage Realty, LLC: item 2, which names the same owners. The link proposed is item 41, "
           "stored as `ITEM 41 Public Purpose Parker`, 29 characters: its three words stand in almost any unit (a "
           "`public` way, a public `purpose`, `Parker` in the roll call), so it scores 0.804 over 0.546 in a unit of "
           "8,829 characters, where item 2 scores 0.525. `thin_text` did not refuse it. Both readers answered 2.")),
    (240, ("wrong", SERIES, "the matcher's",
           "AN ORDINANCE TO ADOPT THE GENERAL BOND DEBT RESERVE FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014",
           "Ordinance No. 13-126, the General Bond Debt Reserve Fund budget: item 38. The meeting adopts the fund "
           "budgets of one fiscal year one after another, and the agenda lists each in the same words but the "
           "fund's name. Item 38 scores highest by words (0.983) and item 49, the Debt Service Fund, second (0.967); "
           "no lead, so agenda order chose, and it chose item 49 for this vote and for rows 132, 259 and 311. The "
           "Debt Service Fund's own vote is row 205, left unlinked. Both readers answered 38.")),
    (132, ("wrong", SERIES, "the matcher's",
           "AN ORDINANCE TO ADOPT THE TAX INCREMENT FINANCING FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014",
           "Ordinance No. 13-127, the Tax Increment Financing Fund budget: item 39, which scores highest by words "
           "(0.980 over item 49's 0.967). Agenda order chose item 49. See row 240. Both readers answered 39.")),
    (259, ("wrong", SERIES, "the matcher's",
           "AN ORDINANCE TO ADOPT THE HIGHWAY IMPROVEMENT FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014",
           "Ordinance No. 13-129, the Highway Improvement Fund budget: item 41, which ties item 49 by words (0.967 "
           "each). Agenda order chose item 49. See row 240. Both readers answered 41.")),
    (311, ("wrong", SERIES, "the matcher's",
           "AN ORDINANCE TO ADOPT THE FUEL TAX FUND BUDGET FOR THE FISCAL YEAR ENDING JUNE 30, 2014",
           "Ordinance No. 13-130, the Fuel Tax Fund budget: item 42, which scores highest by words (0.972 over item "
           "49's 0.967). Agenda order chose item 49. See row 240. Both readers answered 42.")),
    # votes proposed no item
    (350, ("should link", K_APPOINT, "the reader of passages'",
           "The Council voted on the appointment of Sheila Tyson, as recommended by the Administration Committee",
           "Under the heading `ELECTION TO FILL COUNCIL DISTRICT 6 VACANCY` the council votes on the name the "
           "committee recommended; the motion is declared NOT adopted. It is a vote on the appointment itself, and "
           "item 28 is `A Resolution appointing a representative to the fill the unexpired term of the vacant "
           "District 6 Birmingham City Council seat`. The conventions: the vote that makes the appointment takes "
           "the appointment's item. The reader of passages gave it the role `procedural`; its passage also holds a "
           "motion to lay the resolution on the table and a suspension of the rules. Both readers answered 28.")),
    (321, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor",
           "After the nominations were closed, the vote on appointing the first nominee, declared `the motion to "
           "appoint Varick Taylor NOT adopted`. Item 28, as row 350. Both readers answered 28.")),
    (185, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on appointing James Stewart",
           "The vote on appointing the second nominee, declared NOT adopted. Item 28, as row 350. Both readers "
           "answered 28.")),
    (331, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson",
           "The vote on appointing the third nominee, declared NOT adopted. Item 28, as row 350. Both readers "
           "answered 28.")),
    (340, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on the nomination of Varick Taylor",
           "The meeting of the week after prints the same election in the same words (clip 663, 2013-05-07): the vote "
           "on appointing Varick Taylor, declared NOT adopted. Item 45 there is the appointment to the vacant "
           "District 6 seat. Both readers answered 45.")),
    (300, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on appointing James Stewart",
           "Clip 663: the vote on appointing James Stewart, declared NOT adopted. Item 45, as row 340. Both readers "
           "answered 45.")),
    (352, ("should link", K_APPOINT, "the reader of passages'",
           "Whereupon the Presiding Officer called for the vote on appointing Sheila Tyson",
           "Clip 663: the vote on appointing Sheila Tyson, declared NOT adopted. Item 45, as row 340. Both readers "
           "answered 45.")),
    (276, ("should link", "a substitute motion to amend, read as procedural", "the reader of passages'",
           "Councilmember Scales made a substitute motion to change the linear feet to 5,000 feet which motion was seconded by Councilmember Hoyt",
           "At the public hearing on the ordinance adding `Payday Loans (Deferred Presentment) and Title Loans` to "
           "the zoning ordinance, a motion to amend it to 2,000 linear feet and a substitute motion to make it "
           "5,000, voted and declared NOT adopted. A motion to amend takes the item of its document, and item 1 is "
           "that ordinance (0.867 by words). The reader of passages gave the vote the role `procedural`. Both "
           "readers answered 1.")),
    # votes left unlinked
    (90, ("should link", K_SERIES, "the matcher's", None,
          "Ordinance No. 18-89, the Storm Water Fund budget for the fiscal year ending June 30, 2019: item 16. The "
          "fund budgets of the year are like items: by words item 20 scores 0.962, item 16 0.909, item 10 0.891. "
          "`two_or_more`. Both readers answered 16 (item 38, the Stormwater Appeals Board, is another matter).")),
    (205, ("should link", K_SERIES, "the matcher's", None,
           "Ordinance No. 13-136, the Debt Service Fund budget: item 49, the item agenda order gave to four other "
           "fund budgets of the same meeting (rows 132, 240, 259, 311). In its own unit (4,633 characters, with the "
           "budget's table) items 39, 42, 47 and 41 score 0.980 to 0.967 and item 49 0.967. `two_or_more`. Both "
           "readers answered 49.")),
    (214, ("should link", K_SERIES, "the matcher's and the minutes'", None,
           "Ordinance No. 18-40, the General Obligation Warrant, Series 2018 LRSRF-02, not to exceed $467,000: item "
           "36. Item 35 is the like ordinance for Series LRSRF-01 (Ordinance No. 18-39, the votes before). The "
           "ordinance is printed whole, so the unit is 38,112 characters and four consent stubs of 139 characters "
           "score 0.784 each over item 36's 0.628. `two_or_more`. Both readers answered 36, each after reading the "
           "agenda's text to tell 35 from 36.")),
    (342, ("should link", K_SERIES, "the matcher's", None,
           "Resolution No. 2332-21, Case No. SUB 2021-00066, the vacation of 12,786 square feet for Norfolk Southern: "
           "item 51. Item 53 is a like vacation of 12,715 square feet and item 52 the fee waiver. By words item 51 "
           "scores 0.621 and item 53 0.486, a lead of 0.135 where 0.15 is asked. `two_or_more`. Both readers "
           "answered 51.")),
    (345, ("should link", "the true item highest by words, its lead under 0.15", "the matcher's", None,
           "Ordinance No. 2054-G, the rezoning of 4700 Richard Arrington Jr. Blvd N after its public hearing: item "
           "2 (Case No. ZAC2020-00012), which scores 0.567 by words; item 3, the zoning text amendment voted next, "
           "scores 0.421, a lead of 0.146 where 0.15 is asked. `two_or_more`. Both readers answered 2 after "
           "reading the agenda's text for the address.")),
    (151, ("should link", K_FLOOR, "the matcher's",
           "hereby appoints Sheila Tyson to serve the remaining term of the period 2009-2013 for Council District 6.",
           "Resolution No. 1681-13 appoints the member elected for District 6 to the unexpired term: item 58, `A "
           "Resolution appointing one (1) member to fill an unexpired term in the vacant District 6 Birmingham City "
           "Council seat`, which names no person and scores 0.269, the highest of the meeting. `no_candidate`. Both "
           "readers answered 58.")),
    (257, ("should link", K_FLOOR, "the matcher's",
           "to the Board of Directors of the Birmingham Civil Rights Institute, Inc. for a term expiring September 1, 2023, be and hereby is confirmed",
           "Resolution No. 2338-21 confirming appointments to the board of the Birmingham Civil Rights Institute: "
           "addendum item 112, which the sheet lists. It scores 0.431, the highest of the meeting. `no_candidate`. "
           "Both readers answered 112 with `addendum`.")),
    (288, ("should link", K_FLOOR, "the matcher's", None,
           "Ordinance No. 21-146 amending Title 1, Chapter 7, Section 14 of the zoning ordinance (nonconforming "
           "signs): item 3, the amendment of the same section (Case No. ZAC2021-00014), which scores 0.350, the "
           "highest of the meeting: the ordinance prints the new section's text, the item its title. "
           "`no_candidate`. Both readers answered 3.")),
    (304, ("should link", K_FLOOR + "; the minutes print the document as a table", "the matcher's and the minutes'",
           "I recommend the above appropriation in the amount of $36,018.00.",
           "Ordinance No. 21-175, `TO FURTHER AMEND THE DONATION FUND BUDGET`, voted by itself. Item 5 is the "
           "donations fund ordinance whose nine sums in the agenda's text ($2,500.00, $5,000.00, $10,000.00, "
           "$3,518.00, $2,500.00, $2,500.00, $2,500.00, $2,500.00, $5,000.00) add to $36,018.00, the sum the Mayor "
           "recommends in the minutes; item 3 is the like ordinance of $6,000. The budget table is printed letter "
           "by letter, so item 5 scores 0.281 and item 3 0.483. `no_candidate`. Both readers answered 5.")),
    (324, ("should link", K_FLOOR, "the matcher's",
           "Declaration of Vacation executed by the Arlington Redevelopment LLC, being the owner",
           "Resolution No. 1334-21, Case No. SUB 2021-00037, the vacation of 5,001 square feet of alley for "
           "Arlington Redevelopment LLC: item 6, which scores 0.443 in a unit of 6,954 characters; item 7, the "
           "agreement of the same owner, 0.363. `no_candidate`. Both readers answered 6.")),
    (329, ("should link", K_FLOOR, "the matcher's", None,
           "Resolution No. 1801-21 on claims under the Guaranteed Energy Cost Savings Act, voted by itself: item "
           "29, a consent item of 1,723 characters, which scores 0.272, the highest of the meeting. `no_candidate`. "
           "Both readers answered 29 after reading the agenda's text to tell 28 from 29.")),
    (332, ("should link", K_FLOOR, "the matcher's", None,
           "Resolution No. 1848-21 adopting the Division “G” Multi-Jurisdictional Hazard Mitigation Plan: item 31, "
           "the only item with those words, which scores 0.476, 0.024 under the floor. `no_candidate`. Both readers "
           "answered 31.")),
    (326, ("should link", "the item is a stub", "the item side's",
           "Michael Pickett, Lieutenant, Police Department, Washington, DC, $1,080.89, July 28-29, 2021 to attend Executive Meetings.",
           "Resolution No. 1183-21, the advance account of one employee, adopted by a roll call of its own straight "
           "after Resolution No. 1182-21, which is addendum item 56 (the advance accounts of Fields and others). "
           "Addendum item 57 is `A Resolution approving the advanced expense accounts of city employees`, which "
           "names nobody; the addendum is not in the agenda's text. The other like item, 48, is Resolution No. "
           "1171-21 in the consent stretch. Both readers answered 57 with `unsure`. The session holds it `should "
           "link` on the order of the minutes (56, then 57); the operator may hold it `cannot tell`.")),
    (70, ("cannot tell", "an addendum item listed with no text", "the item side's",
          "Dan Johnson, Landfill Supervisor, Public Works, Orange Beach, AL, $867.78, April 2-4, 2018 to attend Solid Waste Association of North America",
          "Resolution No. 590-18, an advance account introduced after item 44 and adopted by unanimous consent. "
          "The sheet lists `ADDENDUM ITEM 45.` with no text, and the agenda's text prints no addendum; several "
          "resolutions from the floor follow item 44 and nothing shows which, if any, is item 45. At another "
          "meeting of the sample (row 326) an addendum item is an advance account. Both readers answered none "
          "with `unsure`. No link was proposed; whether one should have been cannot be told from the minutes.")),
])

# rows the reading marked `unsure` that the session read again and holds right: row -> what it read
UNSURE_RIGHT = OrderedDict([
    (99, "A resolution of condolence `to be prepared by Councilor Hilliard`, from the floor, in the meeting of row "
         "70: the readers' doubt is item 45, listed with no text. A courtesy resolution prepared after the meeting "
         "is not an agenda item; read none, no link proposed."),
    (103, "A consent row. Resolution No. 1725-13, the held-over advance accounts, is printed `made part of the "
          "consent agenda` between tallies 11 and 12, after the held-over resolutions of items 49 to 51; item 52 is "
          "the held-over advance accounts item. One reader's doubt was only that the agenda gives item 52 no names."),
    (158, "Resolution No. 1726-18 congratulating Tyrone Ward, from the floor at the end of the meeting; the doubt is "
          "`ITEM 64`, listed with no text beside items 65 and 66 on the Youth Leadership Council. Read none, no "
          "link proposed."),
    (282, "A motion that nominations be reopened, declared NOT adopted (clip 663). The conventions name the motion to "
          "close nominations as procedural, by the operator's ruling of 2026-12-29, and do not name the motion to "
          "reopen them; both readers read it the same way, one with `unsure`. Proposed no item; read none."),
    (327, "The same motion to reopen nominations in clip 662. Proposed no item; read none, one reader `unsure`."),
])


def table(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def single(text):
    return re.sub(r"\s+", " ", text).strip()


def held(clip):
    return int(hashlib.md5(clip.encode()).hexdigest()[:8], 16) % 4 in (0, 1)


def same(a, b):
    norm = lambda x: "none" if x.strip().lower() in ("none", "-", "—") else x.strip().lower()
    return norm(a) == norm(b)


def versus(right, need):
    return "at or above" if right >= need else "below"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", required=True)
    run = Path(p.parse_args().run)
    keyed = table(KEYED)
    columns = list(keyed[0].keys())
    blind = {int(r["n"]): r for r in table(BLIND)}
    sets = {"A": {}, "B": {}}
    for path in sorted(READINGS.glob("readings-*.tsv")):
        for r in table(path):
            sets[path.name[9]][int(r["n"])] = r
    assert all(held(r["clip"]) and r["meeting_date"][:4] in ("2013", "2018", "2021") for r in keyed)
    assert sorted(sets["A"]) == sorted(sets["B"]) == sorted(blind) == list(range(1, len(keyed) + 1))
    key = {int(r["n"]): r for r in keyed}

    # (1) the verdicts
    minutes = {}

    def mins(clip):
        if clip not in minutes:
            minutes[clip] = single((run / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8"))
        return minutes[clip]

    quoted = {}
    for r in keyed:
        n = int(r["n"])
        assert not r["operator"] and not r["operator_note"]
        if n in SETTLED:
            verdict, _kind, _whose, quote, _read = SETTLED[n]
            quote = quote or single(blind[n]["quote"])
            assert single(quote) in mins(r["clip"]), f"row {n}: the quotation is not in the minutes"
            assert r["proposed"] in ("differs", "should link", "right", verdict), (n, r["proposed"])
            if verdict == "should link":
                assert r["proposal"] != "link"
            r["proposed"], r["quote"] = verdict, quote
            quoted[n] = quote
        else:
            assert r["proposed"] == "right", (n, r["proposed"])
    unsure = [n for n in sorted(blind) if "unsure" in blind[n]["note"].lower()]
    assert set(unsure) <= set(SETTLED) | set(UNSURE_RIGHT), sorted(set(unsure) - set(SETTLED) - set(UNSURE_RIGHT))
    assert all(key[n]["proposed"] == "right" for n in UNSURE_RIGHT)
    with open(KEYED, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, columns, delimiter="\t", quoting=csv.QUOTE_NONE, lineterminator="\n")
        w.writeheader()
        w.writerows(keyed)

    differ = [n for n in sorted(blind) if not same(sets["A"][n]["item"], sets["B"][n]["item"])]
    out = []
    say = out.append
    say("The final sample (M9), counted from the committed files by m9-scripts/04-settle.py.")
    say("The held meetings (held_out and reserve) of 2013, 2018 and 2021, read blind once; the rules were fixed before the draw.")
    say("Every verdict is the M9 session's proposal, not a ruling; the operator's column is empty. Each figure stands beside")
    say("its threshold; whether the bar is met is the operator's to say.")
    say("")
    say("1. The two readings")
    kinds = Counter(("one item" if blind[n]["asks"] else "which item") for n in blind)
    dk = Counter(("one item" if blind[n]["asks"] else "which item") for n in differ)
    say(f"rows={len(blind)} | A and B the same={len(blind) - len(differ)} differed={len(differ)}"
        + (f" ({', '.join(map(str, differ))})" if differ else "") + " | rows read by a third reader=0")
    for k in ("which item", "one item"):
        say(f"  {k}: rows={kinds[k]} the same={kinds[k] - dk[k]} differed={dk[k]}")
    say(f"  the two readers of a row wrote the same quotation on "
        f"{sum(1 for n in blind if sets['A'][n]['quote'] == sets['B'][n]['quote'])} rows and the same note on "
        f"{sum(1 for n in blind if sets['A'][n]['note'] == sets['B'][n]['note'])}")
    ua = [n for n in sorted(blind) if "unsure" in sets["A"][n]["note"].lower()]
    ub = [n for n in sorted(blind) if "unsure" in sets["B"][n]["note"].lower()]
    say(f"rows whose note says `unsure`: A {len(ua)} ({', '.join(map(str, ua))}); B {len(ub)} "
        f"({', '.join(map(str, ub))}); either {len(unsure)} ({', '.join(map(str, unsure))})")
    say("  each read again by the session: " + "; ".join(
        f"row {n} {key[n]['proposed']}" for n in unsure))
    c0 = Counter(("link" if r["proposal"] == "link" else r["proposal"]) for r in keyed)
    say(f"`compare-links`, run once: rows={len(keyed)} right=325 differs=11 should link=21 (m9-run-04-compare-links.txt); "
        f"links={c0['link']} unlinked={c0['unlinked']} no_item={c0['no_item']}")
    say("")
    say("2. Right of read, per method, as proposed (threshold per method ceil(0.95 n); a method with fewer than 20 rows is too small to show 95%)")
    methods = [m for m in HELD_LINKS if any(r["method"] == m for r in keyed)]
    links = [r for r in keyed if r["proposal"] == "link"]
    assert {r["method"] for r in links} == set(methods)
    per = OrderedDict()
    for m in methods:
        rows = [r for r in links if r["method"] == m]
        c = Counter(r["proposed"] for r in rows)
        assert set(c) <= {"right", "wrong", "cannot tell"}
        need = math.ceil(0.95 * len(rows))
        per[m] = (len(rows), c["right"], c["wrong"], c["cannot tell"], need)
        small = len(rows) < 20
        say(f"  {m}: rows={len(rows)} right={c['right']} wrong={c['wrong']} cannot tell={c['cannot tell']} | "
            f"threshold {need} | {100 * c['right'] / len(rows):.1f}% | "
            + ("fewer than 20 rows; stays off by the operator's word at gate 2" if small
               else f"20 rows or more: {versus(c['right'], need)} the threshold"))
    say("")
    say("3. Overall, as proposed (threshold as drawn ceil(0.97 n); weighted 97.0%)")
    big = [m for m in methods if per[m][0] >= 20]
    figures = {}
    for label, ms in (("the methods with 20 rows or more (" + ", ".join(big) + ")", big), ("every method", methods)):
        n = sum(per[m][0] for m in ms)
        right = sum(per[m][1] for m in ms)
        need = math.ceil(0.97 * n)
        weight = sum(HELD_LINKS[m] for m in ms)
        weighted = 100 * sum(HELD_LINKS[m] * per[m][1] / per[m][0] for m in ms) / weight
        figures[label] = (n, right, need, weighted, weight)
        say(f"  {label}:")
        say(f"    as drawn: rows={n} right={right} | threshold {need} | {100 * right / n:.2f}% | {versus(right, need)} the threshold")
        say(f"    weighted by each method's share of the {weight:,} proposed links of the held meetings: {weighted:.2f}% | "
            f"threshold 97.0% | {'at or above' if weighted >= 97.0 else 'below'} the threshold")
    say("  the weights (links proposed in the held meetings of 2013, 2018 and 2021, both classes): " + " ".join(
        f"{m}={v}" for m, v in HELD_LINKS.items()))
    say("  links not proposed right: " + "; ".join(
        f"row {n} ({key[n]['method']}, {SETTLED[n][0]}: {SETTLED[n][1]}; {SETTLED[n][2]})"
        for n in SETTLED if key[n]["proposal"] == "link"))
    say("")
    say("4. Votes proposed no item (a vote wrongly marked no_item is an error counted apart)")
    noi = [r for r in keyed if r["proposal"] == "no_item"]
    c = Counter(r["proposed"] for r in noi)
    say(f"  rows={len(noi)} right (read none)={c['right']} should link={c['should link']} cannot tell={c['cannot tell']}")
    for kind, v in Counter(SETTLED[int(r["n"])][1] for r in noi if r["proposed"] == "should link").items():
        say(f"  should link, {kind}: {v}")
    for r in noi:
        n = int(r["n"])
        if r["proposed"] == "should link":
            say(f"  row {n} (clip {r['clip']}, {r['meeting_date']}, vote {r['vote_id']}): read {blind[n]['item']} | "
                f"{SETTLED[n][1]} | {SETTLED[n][2]}")
    say("")
    say("5. Votes left unlinked (the make-up of the hand-rulings queue; this figure does not decide the bar)")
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
    bykind = OrderedDict()
    for r in unl:
        n = int(r["n"])
        if r["proposed"] == "should link":
            bykind.setdefault(SETTLED[n][1].split(";")[0], []).append(n)
    for kind, ns in bykind.items():
        years = Counter(key[n]["meeting_date"][:4] for n in ns)
        say(f"  should link, {kind}: {len(ns)} ({', '.join(map(str, ns))}) | "
            + " ".join(f"{y}={years[y]}" for y in sorted(years)))
    for r in unl:
        n = int(r["n"])
        if n in SETTLED:
            say(f"  row {n} (clip {r['clip']}, {r['meeting_date']}, {r['reason']}): read {blind[n]['item']} | "
                f"{SETTLED[n][0]} | {SETTLED[n][1]} | {SETTLED[n][2]}")
    say("")
    say("6. Every row, by what was proposed and the verdict")
    for k, v in sorted(Counter((r["stratum"], r["proposal"], r["method"] or r["reason"], r["proposed"])
                               for r in keyed).items()):
        say(f"  stratum {k[0]}: {k[1]} {k[2]}: {k[3]}={v}")
    say(f"  rows={len(keyed)} | `proposed` filled={sum(1 for r in keyed if r['proposed'])} | `operator` filled="
        f"{sum(1 for r in keyed if r['operator'] or r['operator_note'])}")
    years = Counter(r["meeting_date"][:4] for r in keyed)
    meetings = {y: len({r["clip"] for r in keyed if r["meeting_date"][:4] == y}) for y in years}
    say("  rows by year: " + " ".join(f"{y}={years[y]} (meetings {meetings[y]})" for y in sorted(years))
        + f" | meetings={len({r['clip'] for r in keyed})}")
    say("")
    say("7. The readers (tool calls and seconds as the harness reported each; the two times as each reader's `date -u`;")
    say("   the calls of each aid counted from the reader's own --log file after the blind commit)")
    readers = table(HERE / "readers.tsv")
    for r in readers:
        rows, secs = int(r["rows"]), int(r["duration_ms"]) / 1000
        aid = int(r["view"]) + int(r["mins"]) + int(r["items"])
        say(f"  {r['batch']}: rows={rows} unsure={r['unsure']} tool calls={r['tool_uses']} seconds={secs:.0f} "
            f"({secs / rows:.1f} a row) | {r['start']} to {r['end']} | aid calls: view={r['view']} mins={r['mins']} "
            f"items={r['items']} put={r['put']} | view, mins and items a row={aid / rows:.1f} mins a row="
            f"{int(r['mins']) / rows:.1f}" + (f" | named: {r['named']}" if r["named"] else ""))
    rows = sum(int(r["rows"]) for r in readers)
    secs = sum(int(r["duration_ms"]) for r in readers) / 1000
    aid = sum(int(r["view"]) + int(r["mins"]) + int(r["items"]) for r in readers)
    per_row = [(int(r["view"]) + int(r["mins"]) + int(r["items"])) / int(r["rows"]) for r in readers]
    say(f"  all 39: row readings={rows} seconds={secs:.0f} ({secs / rows:.1f} a row reading) tool calls="
        f"{sum(int(r['tool_uses']) for r in readers)} | aid calls besides put={aid} ({aid / rows:.1f} a row reading; "
        f"the least of a reader {min(per_row):.1f}, the most {max(per_row):.1f}) | mins.py calls="
        f"{sum(int(r['mins']) for r in readers)} ({sum(int(r['mins']) for r in readers) / rows:.1f} a row reading)")
    (R / "m9-figures.txt").write_text("\n".join(out) + "\n", encoding="utf-8")

    # (3) the operator's sheet
    clips = {r["clip"] for r in keyed}
    items = {}
    for line in open(run / "out" / "items-held.jsonl", encoding="utf-8"):
        d = json.loads(line)
        if str(d["clip"]) in clips and d["printed_number"] is not None:
            text = single(d.get("description") or "") or single(d.get("title") or "")
            items.setdefault((str(d["clip"]), str(d["printed_number"])), text)

    def item_text(clip, number, cut=230):
        text = items.get((clip, str(number).strip()), "")
        return (text[:cut] + "…") if len(text) > cut else text

    def proposal(r):
        if r["proposal"] == "link":
            return f"item {r['printed_number']} by `{r['method']}` ({r['evidence']})"
        if r["proposal"] == "no_item":
            return "no item (procedural)"
        return f"no link (`{r['reason']}`" + (f"; {r['evidence']}" if r["evidence"] else "") + ")"

    def asked(n):
        return f"is item {blind[n]['asks']} among the matters the consent vote adopted? " if blind[n]["asks"] else ""

    md = []
    w = md.append
    unl_sl = [r for r in unl if r["proposed"] == "should link"]
    noi_sl = [r for r in noi if r["proposed"] == "should link"]
    w("# The final sample, for the operator (M9)")
    w("")
    w(f"{len(keyed)} rows from the held meetings (`held_out` and `reserve`) of 2013, 2018 and 2021, "
      f"{len({r['clip'] for r in keyed})} meetings: {len(links)} proposed links, {len(unl)} votes left unlinked, "
      f"{len(noi)} votes proposed no item. The rules were fixed before the draw. Every row was read blind by two "
      "readers who did not see each other's work or the proposal; they gave the same answer on every row, so no "
      "third reading was made. The readings were committed before the proposals were opened. Each verdict below is "
      "the M9 session's proposal, made from the minutes; it is not a ruling. The `operator` column of "
      "`final-sample.tsv` is empty and is yours. The figures are in `m9-figures.txt`.")
    w("")
    w("As proposed, beside each threshold:")
    w("")
    w("| method | rows | right | wrong | cannot tell | threshold `ceil(0.95 n)` | |")
    w("|---|---|---|---|---|---|---|")
    for m in methods:
        n, right, wrong, cannot, need = per[m]
        w(f"| `{m}` | {n} | {right} | {wrong} | {cannot} | {need} | "
          + ("fewer than 20 rows" if n < 20 else f"{versus(right, need)} the threshold") + " |")
    w("")
    for label, (n, right, need, weighted, weight) in figures.items():
        w(f"- Over {label}: as drawn {right} of {n} right ({100 * right / n:.2f}%), threshold {need} "
          f"(`ceil(0.97 n)`): {versus(right, need)}. Weighted by each method's share of the {weight:,} links "
          f"proposed in the held meetings: {weighted:.2f}%, threshold 97.0%: "
          f"{'at or above' if weighted >= 97.0 else 'below'}.")
    w(f"- Votes proposed no item that should have had a link: {len(noi_sl)} of {len(noi)} (an error counted apart).")
    w(f"- Votes left unlinked that should have had a link: {len(unl_sl)} of {len(unl)}; held `cannot tell` "
      f"{sum(1 for r in unl if r['proposed'] == 'cannot tell')}. This is the make-up of the hand-rulings queue "
      "and does not decide the bar.")

    def block(n):
        r, b = key[n], blind[n]
        verdict, kind, whose, _quote, read = SETTLED[n]
        w(f"### Row {n}: vote {r['vote_id']}, clip {r['clip']}, {r['meeting_date']}: `{verdict}`")
        w("")
        w(f"- The minutes: “{quoted[n]}”")
        w(f"- Proposed: {asked(n)}{proposal(r)}" + (f": “{item_text(r['clip'], r['printed_number'])}”"
                                                   if r["proposal"] == "link" else ""))
        w(f"- Read: A {sets['A'][n]['item']}, B {sets['B'][n]['item']}"
          + (f": “{item_text(r['clip'], b['item'])}”" if b["item"].strip().isdigit() else ""))
        w(f"- Kind of miss: {kind} ({whose}).")
        w(f"- {read}")
        w("")

    def section(title, rows, lead=None):
        w("")
        w(f"## {title} ({len(rows)})")
        w("")
        if lead:
            w(lead)
            w("")
        groups = OrderedDict()
        for n in rows:
            groups.setdefault(SETTLED[n][1].split(";")[0] if key[n]["proposal"] != "link" else SETTLED[n][1], []).append(n)
        for kind, ns in groups.items():
            w(f"**{kind[0].upper() + kind[1:]}** ({len(ns)}: rows {', '.join(map(str, ns))})")
            w("")
            for n in ns:
                block(n)

    w("")
    w("# Rows not proposed right, by kind")
    section("Links proposed that are wrong", [n for n in SETTLED if key[n]["proposal"] == "link" and SETTLED[n][0] == "wrong"],
            "By method: " + "; ".join(f"`{m}` {per[m][2]}" for m in methods if per[m][2]) + ".")
    section("Links held `cannot tell`", [n for n in SETTLED if key[n]["proposal"] == "link" and SETTLED[n][0] == "cannot tell"],
            "A row that cannot be settled is not right.")
    section("Votes proposed no item that should have had a link", [n for n in SETTLED if key[n]["proposal"] == "no_item"],
            "An error counted apart from the links. Seven of the eight are one election on two days; whether a vote on "
            "appointing a nominee that fails takes the appointment's item is the operator's to rule: the conventions say "
            "the vote that makes the appointment takes it, and both readers read these so.")
    section("Votes left unlinked that should have had a link",
            [n for n in SETTLED if key[n]["proposal"] == "unlinked" and SETTLED[n][0] == "should link"],
            "The make-up of the hand-rulings queue; this does not decide the bar. By year: " + ", ".join(
                f"{y} {sum(1 for r in unl_sl if r['meeting_date'][:4] == y)} of "
                f"{sum(1 for r in unl if r['meeting_date'][:4] == y)}" for y in ("2013", "2018", "2021")) + ".")
    section("Votes left unlinked held `cannot tell`",
            [n for n in SETTLED if key[n]["proposal"] == "unlinked" and SETTLED[n][0] == "cannot tell"])
    w("")
    w(f"## Rows a reader marked `unsure` that are proposed right ({len(UNSURE_RIGHT)})")
    w("")
    for n, read in UNSURE_RIGHT.items():
        r = key[n]
        w(f"- Row {n} (clip {r['clip']}, {r['meeting_date']}, vote {r['vote_id']}): {asked(n)}proposed {proposal(r)}; "
          f"read A {sets['A'][n]['item']}, B {sets['B'][n]['item']}. {read}")
    w("")
    w("A question for the operator, not a miss: the motion to reopen nominations (rows 282 and 327) is held "
      "procedural here, as the motion to close them is by the ruling of 2026-12-29. If it takes the appointment's "
      "item, these two are `no_item` votes that should have linked.")

    right_rows = [int(r["n"]) for r in keyed if r["proposed"] == "right"]
    check = sorted(right_rows, key=lambda n: hashlib.md5(f"fixes-final-check:{n}".encode()).hexdigest())[:20]
    w("")
    w("# Twenty rows proposed right, for the operator's own eye")
    w("")
    w("Chosen by program: the rows proposed `right`, put in the order of the md5 of `fixes-final-check:<row number>`, "
      "and the first twenty taken. Nobody picked them.")
    w("")
    for n in check:
        r, b = key[n], blind[n]
        w(f"### Row {n}: vote {r['vote_id']}, clip {r['clip']}, {r['meeting_date']}, tally index {b['index']}")
        w("")
        w(f"- The minutes (the reading's quotation): “{single(b['quote'])}”")
        w(f"- Proposed: {asked(n)}{proposal(r)}" + (f": “{item_text(r['clip'], r['printed_number'])}”"
                                                   if r["proposal"] == "link" else ""))
        w(f"- Read: A {sets['A'][n]['item']}, B {sets['B'][n]['item']}")
        w(f"- The readers' notes: {single(b['note'])}")
        w("")
    w("# Every row")
    w("")
    w("| n | clip | date | vote | proposed | A | B | verdict | the minutes (the reading's quotation, cut) |")
    w("|---|---|---|---|---|---|---|---|---|")
    for r in keyed:
        n = int(r["n"])
        b = blind[n]
        asks = f"item {b['asks']}? " if b["asks"] else ""
        q = single(b["quote"]).replace("|", "/")
        w(f"| {n} | {r['clip']} | {r['meeting_date']} | {r['vote_id']} | {asks}{proposal(r)} | {sets['A'][n]['item']} "
          f"| {sets['B'][n]['item']} | {r['proposed']} | {q[:90]}{'…' if len(q) > 90 else ''} |")
    (R / "final-sample.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
