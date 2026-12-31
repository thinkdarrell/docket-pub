"""Plan `birmingham-item-text-2008-2023`, M5: the sheets the operator reads at the gate.

    sheets.py --out DIR --agendas DIR --sheets DIR

Reads the saved plans (`DIR/agenda-plan-<year>.jsonl`), the lists the command wrote
(`DIR/lists/explained-sample-<year>.tsv`) and the cached agenda texts, and writes under `--sheets`,
which is outside the repository because the sheets hold stored titles and agenda text:

  explained-sample-<year>.md   for each year over the 5% stop line: the 20 rows of each explained
                               code (`addendum`, `clerk_note`) drawn by the plan's rule (the first
                               20 of that code and year ordered by the md5 of
                               `<year>:<code>:<row id>`), the stored title beside the PDF text
  unexplained-<year>.md        for the same years: every `gap` and `differs` row
  shifted-rows.md              every meeting with a shifted row, sixteen years: the stored title,
                               the PDF item of the row's own number and the item it reads as

It prints to standard output counts only: per year and code, how many rows each sheet holds,
whether the rows drawn here are the rows of the command's own sample file, and three signs a
program can count on an `addendum` row (says ADDENDUM; number above the PDF's highest; the
stored words found anywhere in the agenda text). Opens no database and no minutes file.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from docket.analysis import agenda_match
from docket.analysis.agenda_parser import parse_agenda

YEARS = list(range(2008, 2024))
EXPLAINED = ("addendum", "clerk_note")
UNEXPLAINED = ("gap", "differs")
SHARE_SKIP = "unmatched share above 25%"
SAMPLE = 20
SHOWN = 700


def load(out: Path, year: int) -> list[dict]:
    lines = [json.loads(line) for line in (out / f"agenda-plan-{year}.jsonl").read_text().splitlines() if line.strip()]
    return lines[1:]


def flat(text: str | None, limit: int = SHOWN) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= limit else text[:limit] + f" [... {len(text) - limit} more characters]"


def letters(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", agenda_match.mend_misdecoded(text or "").lower())


class Agenda:
    def __init__(self, agendas: Path, clip: str):
        path = agendas / f"{clip}.txt"
        self.text = path.read_text() if path.exists() else ""
        self.items = parse_agenda(self.text)
        self.by_number = {}
        for item in self.items:
            self.by_number.setdefault(str(int(item.item_number)), item)
        numbers = [int(item.item_number) for item in self.items]
        self.highest = max(numbers) if numbers else None
        self.letters = letters(self.text)
        self.says_addendum = len(re.findall(r"addend", self.text, re.IGNORECASE))


def after_marker(title: str) -> tuple[str | None, str, bool]:
    marker = agenda_match.leading_marker(title)
    if marker is None:
        return None, title, False
    first, _, rest = title.partition("\n")
    return str(int(marker.number)), (first[marker.end:] + " " + rest).strip(), marker.is_addendum


def words_found(agenda: Agenda, words: str) -> str:
    """Whether the stored words (their first 120 letters and digits, or all of them when they are
    fewer; under 30 is `no words`) stand anywhere in the agenda text. Sixty were tried first and
    found the stock opening of another item (`A Resolution approving the advanced expense
    accounts of city employees`), which is not the row's own item."""
    key = letters(words)
    if len(key) < 30:
        return "no words"
    return "yes" if key[:120] in agenda.letters else "no"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agendas", required=True, type=Path)
    parser.add_argument("--sheets", required=True, type=Path)
    args = parser.parse_args()
    args.sheets.mkdir(parents=True, exist_ok=True)
    cache: dict[str, Agenda] = {}

    def agenda(clip: str) -> Agenda:
        if clip not in cache:
            cache[clip] = Agenda(args.agendas, clip)
        return cache[clip]

    shifted_lines: list[str] = ["# Every meeting with a shifted row, 2008 to 2023",
                                "", "Stored titles and agenda text only. Written by m5-scripts/sheets.py.", ""]
    shifted_count = 0
    for year in YEARS:
        meetings = load(args.out, year)
        compared = [m for m in meetings if m["status"] == "planned" or m["reason"] == SHARE_SKIP]
        marker_rows = sum(m["marker_rows"] for m in compared)
        unmatched = [(m, u) for m in compared for u in m["unmatched"]]
        over = len(unmatched) > 0.05 * marker_rows

        for m in meetings:
            if not m["shifted_rows"]:
                continue
            a = agenda(m["clip"])
            by_id = {u["id"]: u for u in m["unmatched"]}
            kind = ("version_mismatch" if m["version_mismatch"] else
                    "one shifted row" if len(m["shifted_rows"]) == 1 else "one shifted number")
            shifted_lines += [f"## {year}, clip {m['clip']} ({m['date']}): {kind}, {m['status']}"
                              + (f" ({m['reason']})" if m["reason"] else ""),
                              f"Rows by outcome: {json.dumps(m['rows_by_outcome'], sort_keys=True)}. "
                              f"Parity: {json.dumps(m['parity'], sort_keys=True)}.", ""]
            for s in m["shifted_rows"]:
                shifted_count += 1
                own, other = a.by_number.get(str(s["stored_number"])), a.by_number.get(str(s["pdf_number"]))
                shifted_lines += [
                    f"### row {s['id']}: stored item {s['stored_number']} reads as PDF item {s['pdf_number']} ({s['offset']:+d})",
                    f"- Stored title: {flat(by_id[s['id']]['stored_title'])}",
                    f"- PDF item {s['stored_number']} (its own number): {flat(own.body if own else None, 400) or '(none)'}",
                    f"- PDF item {s['pdf_number']} (the one it reads as): {flat(other.body if other else None, 400) or '(none)'}",
                    ""]

        if not over:
            continue
        # The explained sample: the plan's hash rule, checked against the command's own file.
        drawn: dict[str, list[tuple[dict, dict]]] = {}
        for code in EXPLAINED:
            rows = [(hashlib.md5(f"{year}:{code}:{u['id']}".encode()).hexdigest(), m, u)
                    for m, u in unmatched if u["code"] == code]
            drawn[code] = [(m, u) for _, m, u in sorted(rows, key=lambda r: r[0])[:SAMPLE]]
        with (args.out / "lists" / f"explained-sample-{year}.tsv").open(newline="") as handle:
            theirs = [(r["code"], r["id"]) for r in csv.DictReader(handle, delimiter="\t")]
        mine = [(code, str(u["id"])) for code in sorted(EXPLAINED) for _, u in drawn[code]]
        print(f"{year}: sample rows drawn here {len(mine)}, in the command's explained-sample-{year}.tsv {len(theirs)}, "
              f"the same rows in the same order: {'yes' if mine == theirs else 'NO'}")

        lines = [f"# {year}: the sample of explained rows the operator reads at the gate", "",
                 f"The first {SAMPLE} rows of each explained code of {year}, ordered by the md5 of `<year>:<code>:<row id>` "
                 "(the plan's rule; the same rows as the command's `lists/explained-sample-" f"{year}.tsv`). Stored titles and "
                 "agenda PDF text only. Written by m5-scripts/sheets.py.", "",
                 "What each code says. `addendum`: the row is an item added after the agenda PDF was printed (the row "
                 "says ADDENDUM, or its number is above the highest the PDF prints), so the PDF has no text for it. "
                 "`clerk_note`: the stored words are a clerk's note on the item of that number (eight words or fewer, "
                 "none of five letters or more found in the PDF item), not the item's text.", ""]
        for code in EXPLAINED:
            total = sum(1 for _, u in unmatched if u["code"] == code)
            signs = Counter()
            lines += [f"## {code}: {len(drawn[code])} of the year's {total} rows", ""]
            for n, (m, u) in enumerate(drawn[code], 1):
                a = agenda(m["clip"])
                number, words, says = after_marker(u["stored_title"])
                found = words_found(a, words)
                if code == "addendum":
                    above = a.highest is not None and number is not None and int(number) > a.highest
                    signs["says ADDENDUM"] += says
                    signs["number above the PDF's highest"] += above
                    signs[f"stored words in the agenda text: {found}"] += 1
                    signs["neither says ADDENDUM nor numbered above the highest"] += (not says and not above)
                lines += [f"### {code} {n} of {len(drawn[code])}: clip {m['clip']} ({m['date']}), row {u['id']}, "
                          f"outcome {u['outcome']}, meeting {m['status']}",
                          f"- Stored title: {flat(u['stored_title'])}",
                          f"- Stored number {number}; the PDF's highest number {a.highest}; the PDF prints {len(a.items)} items; "
                          f"the agenda text says `addend...` {a.says_addendum} times; stored words found in the agenda text: {found}",
                          f"- PDF text of item {number}: {flat(u.get('pdf_body')) or '(the PDF prints no item of this number)'}",
                          ""]
            if code == "addendum":
                print(f"{year} addendum sample ({len(drawn[code])} rows): "
                      + "; ".join(f"{k}={v}" for k, v in sorted(signs.items())))
        (args.sheets / f"explained-sample-{year}.md").write_text("\n".join(lines) + "\n")

        # Whole-year signs of the addendum rows, counted by program.
        signs = Counter()
        for m, u in unmatched:
            if u["code"] != "addendum":
                continue
            a = agenda(m["clip"])
            number, words, says = after_marker(u["stored_title"])
            above = a.highest is not None and number is not None and int(number) > a.highest
            signs["rows"] += 1
            signs["says ADDENDUM"] += says
            signs["number above the PDF's highest"] += above
            signs[f"stored words in the agenda text: {words_found(a, words)}"] += 1
        print(f"{year} addendum, all rows: " + "; ".join(f"{k}={v}" for k, v in sorted(signs.items())))

        lines = [f"# {year}: every unexplained row (`gap` and `differs`)", "",
                 "Stored titles and agenda PDF text only. Written by m5-scripts/sheets.py.", ""]
        count = Counter()
        for m in compared:
            rows = [u for u in m["unmatched"] if u["code"] in UNEXPLAINED]
            if not rows:
                continue
            a = agenda(m["clip"])
            lines += [f"## clip {m['clip']} ({m['date']}), {m['status']}" + (f" ({m['reason']})" if m["reason"] else "")
                      + f": {len(rows)} unexplained of {m['marker_rows']} rows with a marker"
                      + (f"; flags {', '.join(m['agenda_flags'])}" if m["agenda_flags"] else ""),
                      f"The PDF prints {len(a.items)} items, highest number {a.highest}. Parity: {json.dumps(m['parity'], sort_keys=True)}.", ""]
            for u in rows:
                number, words, _ = after_marker(u["stored_title"])
                found = words_found(a, words)
                count[u["code"]] += 1
                count[f"{u['code']}, stored words in the agenda text: {found}"] += 1
                lines += [f"### {u['code']}: row {u['id']}, outcome {u['outcome']}, stored number {number}; "
                          f"stored words found in the agenda text: {found}",
                          f"- Stored title: {flat(u['stored_title'], 500)}",
                          f"- PDF text of item {number}: {flat(u.get('pdf_body'), 500) or '(the PDF prints no item of this number)'}",
                          ""]
        (args.sheets / f"unexplained-{year}.md").write_text("\n".join(lines) + "\n")
        print(f"{year} unexplained sheet: " + "; ".join(f"{k}={v}" for k, v in sorted(count.items())))

    (args.sheets / "shifted-rows.md").write_text("\n".join(shifted_lines) + "\n")
    print(f"shifted-rows.md: {shifted_count} shifted rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
