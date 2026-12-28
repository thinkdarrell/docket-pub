"""Write the readings of a blind sample of proposed links into its blind table
(plan `birmingham-vote-linking-pilot-rematch`, M6).

    fill.py <blind table as drawn> <filled table to write> <readings file> [<readings file> ...]

A readings file has the columns n, vote_id, clip, index, asks, item, quote, note.
Every row of the table must be read exactly once, with an item (a printed number
or `none`; on a row that asks about one item, `yes` or `no`) and a quotation of at
most 200 characters that stands in the minutes of the row's meeting, white space
made single. It reads the blind table, the readings and the minutes of tuning
meetings, and nothing else; it holds no value of the matcher.
"""
import csv
import re
import sys
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

RUN = Path("/home/thinkdarrell/docket-pub-runs/vote-pilot")
COLUMNS = ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def main(argv):
    drawn, out, readings = Path(argv[0]), Path(argv[1]), argv[2:]
    rows = list(csv.DictReader(drawn.open(encoding="utf-8", newline=""), delimiter="\t", quoting=csv.QUOTE_NONE))
    assert tuple(rows[0].keys()) == COLUMNS, rows[0].keys()
    read = {}
    for name in readings:
        for line in Path(name).read_text(encoding="utf-8").split("\n")[1:]:
            if not line:
                continue
            cells = line.split("\t")
            assert len(cells) == 8, (name, len(cells), line[:80])
            assert cells[0] not in read, ("read twice", cells[0])
            read[cells[0]] = cells
    minutes, bad, kinds = {}, [], {}
    for row in rows:
        cells = read.pop(row["n"])
        assert (cells[1], cells[2], cells[3], cells[4]) == (row["vote_id"], row["clip"], row["index"], row["asks"]), row["n"]
        assert meeting_class(row["clip"]) == "tuning", row["clip"]
        item, quote, note = (c.strip() for c in cells[5:8])
        if row["asks"]:
            assert item in ("yes", "no"), (row["n"], item)
        else:
            assert item == "none" or re.fullmatch(r"[0-9A-Za-z.\-]+", item), (row["n"], item)
        kind = item if item in ("yes", "no", "none") else "an item"
        kinds[kind] = kinds.get(kind, 0) + 1
        if row["clip"] not in minutes:
            minutes[row["clip"]] = flat((RUN / "minutes" / f"minutes-{row['clip']}.txt").read_text(encoding="utf-8"))
        if not quote or len(quote) > 200 or flat(quote) not in minutes[row["clip"]]:
            bad.append(row["n"])
        row.update(item=item, quote=flat(quote), note=flat(note))
    assert not read, ("readings of rows the table does not hold", sorted(read))
    print("rows %d: %s" % (len(rows), " ".join("%s=%d" % kv for kv in sorted(kinds.items()))))
    print("quotations not in the minutes, empty or over 200 characters: %d %s" % (len(bad), " ".join(bad)))
    if bad:
        return 1
    with out.open("w", encoding="utf-8", newline="") as f:
        f.write("\t".join(COLUMNS) + "\n")
        for row in rows:
            f.write("\t".join(row[c] for c in COLUMNS) + "\n")
    print("wrote: %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
