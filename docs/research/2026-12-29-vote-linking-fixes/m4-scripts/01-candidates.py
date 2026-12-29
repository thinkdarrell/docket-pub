"""Plan birmingham-vote-linking-fixes, M4: the consent links to read before the consent rule is built.

Reads files only and opens no database: M3's proposals ($OLD/out3/m3), the pilot's passages files
(for the list of meetings), M1's item files and the cached minutes of the old years (2010, 2016,
2022; every class may be read: the plan's Decision Log, Open question 1 at its default). It uses the
matcher's own words and scores (`_items`, `_words`, `_scores`) and none of M4's code, so it prints
the same list before and after the rule is built.

A candidate is a consent link (an item the consent agenda's vote is given) whose item scores at
least 0.5 by words in a no-vote stretch of the minutes (between the end of one vote's declaration
and the start of the next vote's passage, or after the last declaration) and under 0.5 in the
consent vote's own stretch. For each it prints the two scores, whether the stretch holds a word of
disposition (the plan author's list), the heading the item's words stand under (the last line
that begins THE FOLLOWING, ALL OTHER MATTERS, NOTE: or The following before the part of the stretch
that holds the item's words best), and what the
M4 session read in the minutes: whether the consent agenda's vote adopted the item, with the
clerk's words. Run from the worktree root:

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m4-scripts/01-candidates.py > docs/research/2026-12-29-vote-linking-fixes/m4-candidates.txt
"""

import collections
import json
import os
import re
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "postgresql://nobody@no-database.invalid:1/none")

from docket.analysis import vote_item_match as m  # noqa: E402
from docket.analysis.vote_passage import read_passages  # noqa: E402

OLD = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
CLASSES = ("tuning", "held_out", "reserve")
WORD_OF_DISPOSITION = re.compile(r"\b(deferred|withdrawn|referred|held over|laid on the table|delayed|continued)\b", re.I)
HEADING = re.compile(r"^[ \t]*(?:THE FOLLOWING\b|ALL OTHER MATTERS\b|NOTE:|The following\b).*$", re.M)

NOT = "not adopted by the consent agenda's vote"
# (clip, the item's printed number) -> (the session's reading, the clerk's words). Each was read in the minutes:
# the stretch the item's words stand in, its heading, and the consent agenda's stretch for the item's document
# (in none of those read `not adopted` does the consent stretch print it: `m4-figures.txt` gives, for each, the
# best score of any window of the consent stretch).
READ = {
    ("448", "12"): (NOT, "at the foot, after the signatures: `NOTE: The following matters were withdrawn:` ... `An Ordinance authorizing the Mayor to execute a Redevelopment Agreement with Independent Living Resources of Greater Birmingham, Inc.`"),
    ("451", "32"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution finding that providing assistance to senior citizens for lawncare services through Franklin Outreach Ministries constitutes a public purpose`"),
    ("483", "3"): (NOT, "`THE FOLLOWING MATTERS WERE DEFERRED:` `“A Resolution revoking the Certificates of Public Necessity and Convenience issued to Avia Valet and Parking Services ...,” be deferred to the regular meeting Tuesday, October 5, 2010`"),
    ("485", "35"): (NOT, "`THE FOLLOWING MATTER WAS REFERRED TO PUBLIC SAFTEY COMMITTEE:` `“A Resolution accepting and approving the bid of Duncan Parking Technologies, Inc. ... be referred to the Public Safety Committee.`"),
    ("937", "24"): (NOT, "`THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:` `An Ordinance “TO FURTHER AMEND THE GRANTS FUND BUDGET” ... by appropriating $146,135.00 to Crossplex/NCAA D1 ... be referred to the Economic Development and Budget and Finance Committee`"),
    ("950", "10"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `a resolution relative to the application of Charles Smith Jr. and Eddie Campbell Jr. for a Towing and Vehicle Immobilization Service License ... be deferred to the regular meeting on Tuesday, April 12, 2016`"),
    ("950", "17"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `A Resolution approving the agreement with the Birmingham Business Alliance ... be deferred to the regular meeting on Tuesday, April 5, 2016`"),
    ("997", "34"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution to authorize the Mayor to execute a Purchase Agreement by and between the City of Birmingham, Alabama, a municipal corporation and Kronos Incorporated`"),
    ("997", "88"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution approving the lump sum bid of NelBran Glass LLC ... for Lobby Protection Upgrades for the East Precinct Police Department`"),
    ("1009", "4"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `a resolution relative to the application of Veronica Armstrong Jenkins for a Lounge Retail Liquor Class I License ... be deferred to the regular meeting on Tuesday, December 20, 2016`"),
    ("1602", "12"): (NOT, "`THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED:` `a resolution authorizing the Mayor to execute an Event Sponsorship Agreement with ESPN Productions Inc. ... be deferred to the regular`"),
    ("450", "4"): (NOT, "`THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:` `“A Resolution relative to the application of Wesley Williams, 2948 Avenue Z, Birmingham, for an Itinerant Junk Dealer’s Permit ...” be referred to the Public Safety Committee.`"),
    ("474", "4"): (NOT, "row 5 of the pilot's final sample. `THE FOLLOWING MATTERS WERE DEFERRED:` `Councilmember Hoyt made a motion ... “A Resolution revoking the Certificates of Public Necessity and Convenience issued to Avia Valet and Parking Services ...”, be deferred to the regular meeting on Tuesday, August 10, 2010`"),
    ("474", "49"): (NOT, "between two votes, under no heading: `Councilmember Rafferty motion which was seconded by Councilmember Royal, and adopted, that \"A Resolution approving the itemized expense accounts of city employees.\" be laid on the table.`"),
    ("479", "6"): (NOT, "between two votes, under no heading and with no word of disposition: `The following ordinance was introduced by Councilmember Parker ORDINANCE NO. 10-114 AN ORDINANCE TO FURTHER AMEND THE GENERAL FUND BUDGET`, taken up by itself after the consent agenda's vote; the minutes print a motion to suspend the rules after it and no roll call on it"),
    ("479", "32"): (NOT, "`THE FOLLOWING MATTER WAS REFERRED TO THE TRANSPORTATION AND COMMUNICATION COMMITTEE` `A Resolution rescinding Resolution No. 1387-06 ... issued to HTRC, Inc, d/b/a Camelot Bus Charters and Tours`"),
    ("487", "7"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution revoking the Certificates of Public Necessity and Convenience issued to Fancy Traveling Carriage, Vinemont, Alabama`"),
    ("487", "48"): (NOT, "`THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED:` `adopted to defer, “A Resolution accepting the lump sum bid of Titan Electric, Inc. ... for Wiggins Park Ballfield Lighting ...,” to the regular meeting Tuesday, November 2, 2010`"),
    ("949", "8"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `An Ordinance “TO FURTHER AMEND THE CAPITAL FUND BUDGET” ... appropriating $445,512.94 to Morris Avenue Streetscape.” be deferred to the regular meeting on Tuesday, April 5, 2016`"),
    ("987", "8"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution authorizing the Mayor to expend funds in an amount not to exceed $2,000.00 to purchase a 50 inch or greater wall mounted television`"),
    ("1003", "59"): (NOT, "`THE FOLLOWING MATTER(S) WERE REFERRED TO COMMITTEE:` `\"A Resolution approving the lump sum bid of Chilton Contractors, Clanton, Alabama, in the amount of $3,744,957.24 ...\" be referred to the Economic Development and Finance Committee`"),
    ("1536", "80"): ("ADOPTED by the consent agenda's vote", "the consent agenda adopts item 80 (`transferring $6,000.00 from City Council, Professional Fees-Consulting`) as ORDINANCE NO. 22-44, a table whose figures the text prints letter by letter (`$ ( 6 ,0 0 0 .0`; `I recommend the above appropriation in the amount of $6,000.00`). What stands under `THE FOLLOWING MATTER WAS INTRODUCED, READ, AND DEFERRED:` is another ordinance of the same series, item 81: `transferring $6,525.00 from City Council, Professional Fees-Consulting and appropriating $6,252.00 to Parks and Recreation for Camp at Legion Field.,” be deferred to the regular meeting on Tuesday, April 26, 2022`"),
    ("1541", "24"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution authorizing the Mayor to execute and deliver an agreement with ASL Creative in an amount not to exceed $14,999.00`"),
    ("1542", "12"): (NOT, "`THE FOLLOWING MATTER WAS REFERRED TO COMMITTEE:` `A Resolution ... authorizing the Mayor to execute and deliver an Agreement with Jones Valley Urban Farm d/b/a Jones Valley Teaching Farm ... be referred to the Budget and Finance Committee.`"),
    ("1605", "4"): (NOT, "`THE FOLLOWING MATTER WAS REFERRED TO THE PUBLIC SAFETY COMMITTEE:` `“A Resolution relative to the application of Derrick Laron Bell for a Towing Service License ...,” be referred to the Public Safety Committee.`"),
    ("1609", "6"): (NOT, "`THE FOLLOWING MATTER WAS DEFERRED:` `“A Resolution authorizing the Mayor to execute and deliver an agreement with the Birmingham Board of Education, in an amount not to exceed $112,727.00 ...” be deferred to the regular meeting on Tuesday, November 29, 2022`"),
    ("449", "10"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution revoking the Outdoor Café Permit issued to Five Points Grill, 1035 South 20th Street`"),
    ("456", "4"): (NOT, "`THE FOLLOWING MATTER WAS DEFERRED:` `“A Resolution relative to the application of F & M Store Inc. for the transfer of an Off Premise Beer and Wine License ...” be deferred to the regular meeting on Tuesday, April 20, 2010`"),
    ("976", "36"): (NOT, "`THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED:` `A Resolution approving payment to Cumulus-Birmingham, Chicago, Illinois, in the amount of $9,500.00 ... be deferred to the regular meeting on Tuesday, June 21, 2016`"),
    ("995", "8"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `“An Ordinance ... authorizing the Mayor to execute a Cost Sharing Agreement between the City of Birmingham and the Birmingham 911 Emergency Communications District ... be deferred to the regular meeting on Tuesday, September 20, 2016`"),
    ("995", "9"): (NOT, "`NOTE: The following matters were withdrawn:` `A Resolution authorizing the Mayor to enter into an original Construction Agreement with the State of Alabama ... for Project No. STPBH-UR14(605)`"),
    ("995", "13"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `“A Resolution approving an agreement with ADAH International, Inc., in an amount not to exceed $150,000.00 ... be deferred to the regular meeting on Tuesday, September 27, 2016`"),
    ("995", "14"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `“A Resolution appointing Leslie Patton and Associates (“LPA”) to conduct planning and advisory services ... be deferred to the regu[lar meeting]`"),
    ("1521", "1"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `“A Resolution relative to the application of Montego Temple for the transfer of a Lounge Retail Liquor Class I License ...”, be deferred to the regular meeting on Tuesday, February 1, 2022`"),
    ("1521", "2"): (NOT, "`THE FOLLOWING MATTER(S) WERE DEFERRED:` `“A Resolution relative to the application of Montego Temple for a Division I Dance Permit ...”, be deferred to the regular meeting on Tuesday, February 1, 2022`"),
    ("1531", "47"): ("not read (no disposal is printed)", "the stretch between two votes is an emergency-purchase memorandum (`Re: Emergency Request – IMS Tax Tables License`), which holds the stock words of the expense-accounts item at 0.564 and says nothing of it; no word of disposition; whether the consent agenda adopted the expense accounts was not read"),
    ("1581", "39"): (NOT, "printed twice: `THE FOLLOWING MATTER(S) WERE INTRODUCED, READ, AND DEFERRED:` `“A Resolution authorizing the Mayor to execute ... a management agreement with the Jazz Hall of Fame of Alabama, Inc. ...“ deferred to the regular meeting on Tuesday, September 13, 2022`, and again under `NOTE: The following matters were withdrawn:`"),
    ("1597", "7"): (NOT, "`NOTE: The following matters were withdrawn:` `A Resolution relative to the application of Slice, LLC for a Special Events Retail License 140 to be used at Breakin Bread 2022`"),
    ("1599", "15"): (NOT, "`THE FOLLOWING MATTERS WERE INTRODUCED READ AND DEFERRED:` `“A Resolution approving and authorizing the Mayor to execute ... a Housing Investment Partnerships Program and Development Agreement ...,” be deferred to the regular meeting on Tuesday, October 25, 2022`"),
    ("1599", "18"): (NOT, "`THE FOLLOWING MATTERS WERE INTRODUCED READ AND DEFERRED:` `“A Resolution approving and authorizing the Mayor to execute ... a Community Development Block Grant (CDBG) small business loan in the amount of $30,730.91 ...,” be deferred to the regular meeting on Tuesday, October 25, 2022`"),
    ("1599", "36"): (NOT, "`NOTE: The following matters were withdrawn:` ... `A Resolution accepting the bid of SHI International Corporation, Philadelphia, Pennsylvania, for SeeClickFix`"),
}
# The two consent misses the pilot's samples hold, read the same way.
KNOWN = [
    ("474", "4", "final sample, row 5 (stored vote 9503), `wrong` in the operator's column: a candidate above, under `THE FOLLOWING MATTERS WERE DEFERRED:`"),
    ("1532", "27", "second tuning sample, row 8: the judgment in favor of Sharon Alexander. The minutes print it only after the last ordinance's declaration, with no vote, under `The following was read by the City Clerk:` (`Pursuant to the provisions of §2-3-27 ... to pay the judgment rendered in favor of the Plaintiff in the lawsuit of Sharon Alexander Et AL v. City of Birmingham`). That line says the matter was read, not what was done with it; it is mixed case and no heading of disposition, and the stretch holds no word of disposition, so the item is no candidate by the list above"),
]


def lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    items: dict[str, list[dict]] = collections.defaultdict(list)
    for row in lines(OLD / "out3" / "items-tuning.jsonl") + lines(OLD / "out3" / "items-held.jsonl"):
        items[row["clip"]].append(row)
    print("Plan birmingham-vote-linking-fixes, M4: the consent links read before the rule was built.")
    print("The old years (2010, 2016, 2022), every class; these are meetings the rule was then built and adjusted on.")
    total = collections.Counter()
    found = []
    for name in CLASSES:
        by_clip: dict[str, list[dict]] = collections.defaultdict(list)
        for line in lines(OLD / "out3" / "m3" / f"proposed-links-{name}.jsonl"):
            by_clip[line["clip"]].append(line)
        for clip in sorted(by_clip, key=int):
            rows = items.get(clip, [])
            agenda = m._items(rows)
            if not agenda:
                continue
            text = (OLD / "minutes" / f"minutes-{clip}.txt").read_text(encoding="utf-8")
            passages = read_passages(text)
            number = {row["item_id"]: str(row["printed_number"]) for row in rows}
            words = [m._words(item.text) for item in agenda]
            count = collections.Counter(word for of_item in words for word in of_item)
            weight = {word: 1 / n for word, n in count.items()}
            gaps = [(a.declared_end, b.start) for a, b in zip(passages, passages[1:]) if b.start > a.declared_end]
            gaps.append((passages[-1].declared_end, len(text)))
            scores = [m._scores(m._words(text[start:end]), words, weight) for start, end in gaps]
            place = {item.ids[0]: n for n, item in enumerate(agenda)}
            for line in by_clip[clip]:
                if line["method"] != "consent_section":
                    continue
                vote = passages[line["index"]]
                own = m._scores(m._words(text[vote.start:vote.declared_end]), words, weight)
                for item_id in line["item_ids"]:
                    k = place[item_id]
                    total[name, "consent links"] += 1
                    total[name, "of them under 0.5 in the consent vote's own stretch"] += own[k] < 0.5
                    held = [(scores[j][k], j) for j in range(len(gaps)) if scores[j][k] >= 0.5]
                    total[name, "of them at 0.5 or more in a no-vote stretch"] += bool(held)
                    if not held or own[k] >= 0.5:
                        continue
                    total[name, "candidates: at 0.5 or more in a no-vote stretch and under 0.5 in the consent stretch"] += 1
                    score, j = max(held)
                    start, end = gaps[j]
                    # The heading the item's words stand under: the stretch is cut at each heading-like line, and the
                    # part that holds the item's words best names its heading.
                    cuts = [(start, "(before any heading of the stretch)")] + [
                        (found_.start(), found_.group(0).strip()) for found_ in HEADING.finditer(text, start, end)]
                    parts = [(m._scores(m._words(text[at:after]), [words[k]], weight)[0], heading)
                             for (at, heading), (after, _next) in zip(cuts, [*cuts[1:], (end, "")])]
                    before = [max(parts, key=lambda part: part[0])[1]]
                    word = bool(WORD_OF_DISPOSITION.search(text[start:end]))
                    total[name, "candidates whose stretch holds a word of disposition"] += word
                    found.append((name, clip, line["vote_id"], number[item_id], item_id, own[k], score,
                                  "the last stretch (the foot)" if j == len(gaps) - 1 else "between two votes", word,
                                  before[-1]))
    for name in CLASSES:
        print(f"\n{name}:")
        for (of, what), n in total.items():
            if of == name:
                print(f"  {what}: {n}")
    print(f"\nall classes: candidates {len(found)}, in {len({row[1] for row in found})} meetings; "
          f"with a word of disposition {sum(row[8] for row in found)}, in {len({row[1] for row in found if row[8]})} meetings")
    verdicts = collections.Counter(READ[row[1], row[3]][0] for row in found)
    print("the session's reading of the candidates: " + "; ".join(f"{what}: {n}" for what, n in sorted(verdicts.items())))
    print("\nEach candidate: class, clip, stored consent vote, the item's printed number (item id); its score in the consent")
    print("vote's own stretch and in the no-vote stretch; the stretch; the heading its words stand under; the reading.")
    for name, clip, vote_id, printed, item_id, own, score, where, word, heading in found:
        verdict, quote = READ[clip, printed]
        print(f"\n{name} clip {clip} vote {vote_id} item {printed} (id {item_id}): consent stretch {own:.3f}, no-vote stretch {score:.3f}, "
              f"{where}{'' if word else ', no word of disposition'}")
        print(f"  heading: {heading}")
        print(f"  read: {verdict}. {quote}")
    print("\nThe two consent misses the pilot's samples hold:")
    for clip, printed, what in KNOWN:
        print(f"  clip {clip} item {printed}: {what}")


if __name__ == "__main__":
    main()
