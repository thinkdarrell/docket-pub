"""Plan `birmingham-item-text-2008-2023`, M5: what the `differs` rows are, by signs a program counts.

    differs_signs.py --out DIR --agendas DIR

For every unmatched row coded `differs` in the saved production plans of 2008 to 2023
(`DIR/agenda-plan-<year>.jsonl`), in this order, the first that fits:

  wrong file        the meeting's agenda file is flagged `date_differs` (it is another meeting's agenda)
  shifted           the row is one of its meeting's shifted rows (its words fit another item of the PDF)
  article           the match's own comparison says `matched_text` once the PDF title's leading
                    `A ` or `An ` is dropped: the stored title is the item's with its first word missing
  in the body       the first 60 letters and digits of the stored words stand in the PDF item's own
                    body, past its title (the player carries a line of the item, not its opening)
  item after note   the PDF title's first 40 letters and digits stand in the stored words but the two
                    then part (`tail_differs`): the clerk's correction or a reworded item
  other             none of these

Counts, clip ids and row ids only. No file under `src` is changed by this: `compare_text` is called
as it stands, with a second title the script builds. Opens no database and no minutes file.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from docket.analysis import agenda_match

YEARS = list(range(2008, 2024))
SHARE_SKIP = "unmatched share above 25%"
KINDS = ("wrong file", "shifted", "article", "in the body", "item after note", "other")


def letters(text: str | None) -> str:
    return re.sub(r"[^a-z0-9]", "", agenda_match.mend_misdecoded(text or "").lower())


def kind_of(meeting: dict, row: dict) -> str:
    if "date_differs" in meeting["agenda_flags"]:
        return "wrong file"
    if row["id"] in {s["id"] for s in meeting["shifted_rows"]}:
        return "shifted"
    title = row["stored_title"]
    marker = agenda_match.leading_marker(title)
    pdf_title = row.get("pdf_title") or ""
    without = re.sub(r"^\s*(?:P\s+)?(?:An|A)\s+", "", pdf_title)
    if without != pdf_title and agenda_match.compare_text(title, marker, without) == "matched_text":
        return "article"
    first, _, rest = title.partition("\n")
    words = letters(first[marker.end:] + " " + rest)
    body = letters(row.get("pdf_body"))
    if len(words) >= 30 and words[:60] in body[len(letters(pdf_title)) // 2:]:
        return "in the body"
    if row["outcome"] == "tail_differs":
        return "item after note"
    return "other"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agendas", required=True, type=Path)
    args = parser.parse_args()
    print("year | differs rows | " + " | ".join(KINDS) + " | of them in planned meetings: article, in the body")
    total = Counter()
    listed: dict[str, list[str]] = {"article": [], "in the body": []}
    for year in YEARS:
        lines = [json.loads(line) for line in (args.out / f"agenda-plan-{year}.jsonl").read_text().splitlines() if line.strip()]
        count = Counter()
        for meeting in lines[1:]:
            if meeting["status"] != "planned" and meeting["reason"] != SHARE_SKIP:
                continue
            for row in meeting["unmatched"]:
                if row["code"] != "differs":
                    continue
                kind = kind_of(meeting, row)
                count[kind] += 1
                count["rows"] += 1
                if kind in listed:
                    listed[kind].append(f"{year}:{meeting['clip']}:{row['id']}")
                    if meeting["status"] == "planned":
                        count[f"planned {kind}"] += 1
        total.update(count)
        print(f"{year} | {count['rows']} | " + " | ".join(str(count[k]) for k in KINDS)
              + f" | {count['planned article']}, {count['planned in the body']}")
    print(f"all | {total['rows']} | " + " | ".join(str(total[k]) for k in KINDS)
          + f" | {total['planned article']}, {total['planned in the body']}")
    for kind, rows in listed.items():
        print(f"{kind} (year:clip:row id): " + " ".join(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
