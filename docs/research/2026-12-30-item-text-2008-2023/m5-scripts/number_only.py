"""Plan `birmingham-item-text-2008-2023`, M5: the number-only error measurement of the outline's
section 3.3, on 2010, from the readings that already exist. No new reading is drawn.

    number_only.py --pilot DIR --plan FILE --minutes DIR --sheet FILE [--by-eye FILE]

`--pilot` is `docs/research/2026-12-28-vote-linking-pilot`; `--plan` the saved production plan of
2010 (`agenda-plan-2010.jsonl`); `--minutes` a directory of `minutes-<clip>.txt`; `--sheet` a file
outside the repository that receives, for each usable reading, the agenda text and the minutes'
words side by side (it holds agenda text and minutes text of 2010).

The usable readings are the ones `m3-scripts/usable_rows.py` counts, by the same rule: a blind row
of `tuning-sample`, `tuning-sample-2` or `final-sample` that names a true item (a printed number,
or `yes` to "did the consent agenda's vote adopt item N"), ruled by the operator other than
`cannot tell`, not of a twin meeting (clips 453, 454, 952, 953), counted once, whose item is a row
the plan matched by number alone. Only meetings dated 2010 are taken, and before any minutes file
is opened the program checks each clip's date in the plan and that it is not a twin, and stops
otherwise.

For each reading the program sets the agenda text the plan gives the row (its new title after the
marker's line, and its new description) beside the vote's passage:

  which item   the vote's unit text (`vote_item_match.unit_text`) and its own stretch
  consent      the stretch of the minutes that holds the reader's quote, from the heading
               (`RESOLUTION NO.` or `ORDINANCE NO.`) before it to the heading after it; where the
               quote is not found, 1,500 characters either side of the best place, said so

and reports the signs they share: dollar amounts with cents, case numbers (`ZAC2010-00064`), and
words of five letters or more that are not stock words of every item. A reading that shares an
amount or a case number is `same item` by program; every other is listed `to read`. `--by-eye`
names the file of the session's proposals for the readings the program could not settle
(`reading`, `kind`, `proposed`: `right item's text`, `another item's text` or `cannot tell`); with
it the program prints the measurement's totals and refuses a file that does not name exactly the
readings left to read. Standard output holds counts, ids and numbers only: no agenda text and no
minutes line.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from docket.analysis import agenda_match
from docket.analysis.vote_item_match import unit_text
from docket.analysis.vote_passage import read_passages
from docket.services.pilot_snapshot import meeting_class

TWINS = {"453", "454", "952", "953"}
SAMPLES = ("tuning-sample", "tuning-sample-2", "final-sample")
AMOUNT_RE = re.compile(r"\$\s?(\d[\d,]*\.\d{2})")
CASE_RE = re.compile(r"\b([A-Z]{2,4})[ -]?(\d{4})[ -]?-[ ]?(\d{3,5})\b")
WORD_RE = re.compile(r"[A-Za-z]{5,}")
HEADING_RE = re.compile(r"^[ \t]*(?:RESOLUTION|ORDINANCE)[ \t]+NO\.", re.MULTILINE)
STOCK = set("""resolution ordinance council birmingham alabama mayor submitted recommended committee director
finance amount exceed authorizing approving following city’s citys which whereas resolved hereby
shall being adopted adoption councilmember councillor presiding officer declared motion seconded
called follows members thereof there their these those under pursuant other further amend general
budget fiscal ending account accounts expense employee employees department office public works
planning engineering permits attorney chairperson purchasing agent between agreement execute
provide services service street avenue north south located property parties hearing interested""".split())


def _rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def signs(text: str) -> tuple[set[str], set[str], set[str]]:
    amounts = {m.replace(",", "") for m in AMOUNT_RE.findall(text)}
    cases = {f"{a}{b}-{c}" for a, b, c in CASE_RE.findall(text)}
    words = {w.lower() for w in WORD_RE.findall(text)} - STOCK
    return amounts, cases, words


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pilot", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--minutes", required=True, type=Path)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--by-eye", type=Path)
    args = parser.parse_args()

    meetings = {}
    for line in args.plan.read_text().splitlines()[1:]:
        if line.strip():
            meeting = json.loads(line)
            meetings[meeting["clip"]] = meeting

    def number_only_rows(clip: str, number: str) -> list[dict]:
        found = []
        for change in meetings[clip]["changes"]:
            marker = agenda_match.leading_marker(change["old"]["title"])
            if marker is not None and str(int(marker.number)) == number and change["outcome"] == "matched_number_only":
                found.append(change)
        return found

    usable, seen = [], set()
    for name in SAMPLES:
        ruled = {(r["n"], r["vote_id"]): (r.get("operator") or "").strip()
                 for r in _rows(args.pilot / "part-two" / f"{name}.tsv")}
        for row in _rows(args.pilot / "part-two" / f"{name}-blind.tsv"):
            if not row["meeting_date"].startswith("2010"):
                continue
            item, asks = (row["item"] or "").strip(), (row.get("asks") or "").strip()
            if item.isdigit():
                number, kind = str(int(item)), "which item"
            elif item == "yes" and asks.isdigit():
                number, kind = str(int(asks)), "consent"
            else:
                continue
            ruling = ruled.get((row["n"], row["vote_id"]), "")
            if not ruling or ruling == "cannot tell" or row["clip"] in TWINS:
                continue
            key = (row["vote_id"], row["clip"], number)
            if key in seen:
                continue
            seen.add(key)
            if row["clip"] in meetings and number_only_rows(row["clip"], number):
                usable.append({"sample": name, "kind": kind, "number": number, "ruling": ruling, **row})

    clips = sorted({u["clip"] for u in usable}, key=int)
    print(f"usable readings of 2010: {len(usable)} ({sum(u['kind'] == 'which item' for u in usable)} which item, "
          f"{sum(u['kind'] == 'consent' for u in usable)} consent) in {len(clips)} meetings")
    print("each meeting, looked up before its minutes file is opened (clip date class twin):")
    for clip in clips:
        date = meetings[clip]["date"]
        print(f"   {clip} {date} {meeting_class(clip)} {'TWIN' if clip in TWINS else 'not a twin'}")
        if not date.startswith("2010") or clip in TWINS:
            raise SystemExit(f"clip {clip} is not a meeting of 2010 whose minutes may be read")

    sheet = ["# The number-only measurement on 2010: each usable reading, the agenda text beside the minutes",
             "", "Agenda text and minutes text of 2010. Written by m5-scripts/number_only.py.", ""]
    tally = {"which item": Counter(), "consent": Counter()}
    to_read: dict[str, str] = {}
    minutes: dict[str, tuple[str, list]] = {}
    print("reading | sample n | vote:clip:item | kind | rows of that number matched by number alone | "
          "amounts shared | case numbers shared | other words shared | by program")
    for n, u in enumerate(sorted(usable, key=lambda u: (int(u["clip"]), int(u["vote_id"]), int(u["number"]))), 1):
        clip = u["clip"]
        if clip not in minutes:
            text = (args.minutes / f"minutes-{clip}.txt").read_text()
            minutes[clip] = (text, read_passages(text))
        text, passages = minutes[clip]
        rows = number_only_rows(clip, u["number"])
        agenda_text = "\n".join((c["new"]["title"].partition("\n")[2] + "\n" + (c["new"]["description"] or "")) for c in rows)
        index = int(u["index"])
        where = ""
        if u["kind"] == "which item":
            passage = passages[index]
            own = text[passage.span_start:passage.declared_end]
            words = (unit_text(passages, text, passage.unit) if passage.unit >= 0 else "") + "\n" + own
            where = "the vote's unit text and its own stretch"
        else:
            quote = flat(u["quote"])
            flat_text = flat(text)
            at = flat_text.find(quote[:60]) if quote else -1
            if at < 0 and quote:
                at = flat_text.find(quote[:25])
            if at >= 0:
                # the place in the unflattened text: the same count of non-space characters before it
                before = len(re.sub(r"\s", "", flat_text[:at]))
                raw_at, count = 0, 0
                while count < before and raw_at < len(text):
                    count += not text[raw_at].isspace()
                    raw_at += 1
                heads = [m.start() for m in HEADING_RE.finditer(text)]
                start = max([h for h in heads if h <= raw_at] or [max(0, raw_at - 1500)])
                end = min([h for h in heads if h > raw_at + 10] or [min(len(text), raw_at + 1500)])
                start, end = max(start, raw_at - 6000), min(end, raw_at + 6000)
                words = text[start:end]
                where = "the minutes from the heading before the reader's quote to the heading after it"
            else:
                passage = passages[index]
                words = text[max(passage.span_start, passage.end - 3000):passage.declared_end]
                where = "the reader's quote was not found; the 3,000 characters before the consent vote's tally"
        a_amounts, a_cases, a_words = signs(agenda_text)
        p_amounts, p_cases, p_words = signs(words + "\n" + u["quote"])
        amounts, cases, shared = a_amounts & p_amounts, a_cases & p_cases, a_words & p_words
        verdict = "same item" if amounts or cases else "to read"
        tally[u["kind"]][verdict] += 1
        if verdict == "to read":
            to_read[f"{u['vote_id']}:{clip}:{u['number']}"] = u["kind"]
        print(f"{n} | {u['sample']} {u['n']} | {u['vote_id']}:{clip}:{u['number']} | {u['kind']} | {len(rows)} | "
              f"{len(amounts)} of {len(a_amounts)} | {len(cases)} of {len(a_cases)} | {len(shared)} of {len(a_words)} | {verdict}")
        sheet += [f"## Reading {n}: vote {u['vote_id']}, clip {clip} ({u['meeting_date']}), item {u['number']} ({u['kind']}); "
                  f"{u['sample']} row {u['n']}; operator's ruling: {u['ruling']}; by program: {verdict}",
                  f"- Shared amounts: {', '.join(sorted(amounts)) or 'none'} (the agenda text holds {len(a_amounts)}); "
                  f"shared case numbers: {', '.join(sorted(cases)) or 'none'}; other shared words ({len(shared)} of {len(a_words)}): "
                  f"{', '.join(sorted(shared)[:40])}",
                  f"- Agenda text the plan gives the row: {flat(agenda_text)[:900]}",
                  f"- The reader's quote: {flat(u['quote'])[:400]}",
                  f"- The reader's note: {flat(u['note'])[:400]}",
                  f"- The minutes ({where}; {len(words)} characters, the first 1,500 shown): {flat(words)[:1500]}",
                  ""]
    args.sheet.parent.mkdir(parents=True, exist_ok=True)
    args.sheet.write_text("\n".join(sheet) + "\n")
    for kind in ("which item", "consent"):
        print(f"{kind}: same item by program {tally[kind]['same item']}, to read by eye {tally[kind]['to read']}")
    if args.by_eye is None:
        return 0
    proposals = {r["reading"]: r for r in _rows(args.by_eye)}
    if set(proposals) != set(to_read) or any(proposals[k]["kind"] != kind for k, kind in to_read.items()):
        raise SystemExit("the by-eye file does not name exactly the readings left to read")
    final = {kind: Counter({"right item's text": tally[kind]["same item"]}) for kind in tally}
    for key, kind in to_read.items():
        proposed = proposals[key]["proposed"]
        if proposed not in ("right item's text", "another item's text", "cannot tell"):
            raise SystemExit(f"{key}: {proposed!r} is not a verdict")
        final[kind][proposed] += 1
    print("the measurement (by program where an amount or a case number is shared, else the session's reading by eye; "
          "proposals until the operator rules):")
    whole = Counter()
    for kind in ("which item", "consent"):
        f = final[kind]
        whole.update(f)
        print(f"   {kind}: readings {sum(f.values())}; right item's text {f[chr(114) + 'ight item' + chr(39) + 's text']}; "
              f"another item's text {f[chr(97) + 'nother item' + chr(39) + 's text']}; cannot tell {f['cannot tell']}")
    right, other, cannot = whole["right item's text"], whole["another item's text"], whole["cannot tell"]
    settled = right + other
    print(f"   all: readings {right + other + cannot}; settled {settled}; right item's text {right}; another item's text {other}; "
          f"cannot tell {cannot}; rate of another item's text {100.0 * other / settled:.2f}% of the settled, "
          f"{100.0 * other / (settled + cannot):.2f}% of all")
    guarded = sorted(c for c in clips if meetings[c].get("version_mismatch"))
    print(f"   readings in a meeting the guard withholds: {sum(1 for u in usable if u['clip'] in guarded)}; "
          "so the rate is the same with and without the guard")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
