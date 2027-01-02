"""A sample of the links the rules make in the development meetings of 2008 to 2017, to be read twice, blind, so that a
rules session can see why such links go wrong there (plan `birmingham-vote-rulings`, Decision Log of 2027-01-02, "the
second sealed run"). The sealed meetings showed only that they do; their rows are opened by nobody.

    venv/bin/python docs/research/2027-01-01-vote-links-finish/draw_link_sample.py --run RUN --plan RUN/rematch/rules1

Of the `confirmed` and `new_link` lines of `<plan>/plan-all.json` in those meetings (twins of `D263` and meetings with no
cached minutes left out) it takes every `consent_section` line, and of the others `--others` (220) by
`random.Random("link-sample-1")` over the lines sorted by vote id, each method and state holding its share. It writes
`<plan>/read/link-sample.jsonl`, the lines of the sheet named `link-sample`, and prints counts only. Run twice, it writes the same files.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

SEED = "link-sample-1"
TWIN_CLIPS = {"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"}


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--plan", type=Path, required=True)
    p.add_argument("--others", type=int, default=220)
    args = p.parse_args(argv)
    with open(Path(__file__).with_name("meeting-classes.tsv"), newline="", encoding="utf-8") as handle:
        known = {row["clip"]: row for row in csv.DictReader(handle, delimiter="\t")}
    groups = defaultdict(list)
    for line in json.loads((args.plan / "plan-all.json").read_text(encoding="utf-8"))["lines"]:
        clip = str(line["clip"])
        meeting = known.get(clip)
        if (meeting and meeting["split"] == "development" and 2008 <= int(meeting["year"]) <= 2017
                and clip not in TWIN_CLIPS and line["state"] in ("confirmed", "new_link") and line["index"] is not None
                and (args.run / "cache" / "minutes" / f"minutes-{clip}.txt").is_file()):
            groups[line["state"], line["method"]].append(line)
    rng = random.Random(SEED)
    taken = []
    rest = sum(len(lines) for (_, method), lines in groups.items() if method != "consent_section")
    for key in sorted(groups):
        lines = sorted(groups[key], key=lambda line: line["vote_id"])
        n = len(lines) if key[1] == "consent_section" else max(1, round(args.others * len(lines) / rest))
        taken += rng.sample(lines, min(n, len(lines)))
    taken.sort(key=lambda line: (int(line["clip"]), line["index"]))
    (args.plan / "read" / "link-sample.jsonl").write_text(
        "".join(json.dumps(line, ensure_ascii=False) + "\n" for line in taken), encoding="utf-8")
    by_year = Counter(known[str(line["clip"])]["year"] for line in taken)
    print("drawn", len(taken), dict(Counter(line["method"] for line in taken)))
    print("by year", dict(sorted(by_year.items())))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
