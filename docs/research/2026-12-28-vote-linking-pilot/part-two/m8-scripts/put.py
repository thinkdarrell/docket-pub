"""Write one reading of one row into the reader's own batch file (plan
`birmingham-vote-linking-pilot-rematch`, M8).

    put.py <batch> --rows                      the rows of the batch, and which are read
    put.py <batch> <n> <item> <quote> [<note>] the reading of row n (again: it replaces the first)

A batch writes `readings/batch-<batch>.tsv` and no other file, and takes only rows
of its own clips (`batches.tsv`). The item is a printed number or `none`; on a row
that asks about one item, `yes` or `no`. The quotation must be at most 200
characters and stand in the minutes of the row's meeting, white space made single:
otherwise nothing is written. It reads the blind table and the minutes only.
"""
import re
import sys

from common import HERE, batches, blind_rows, flat, minutes


def main(argv):
    batch = argv[0]
    clips = batches()[batch]
    rows = {row["n"]: row for row in blind_rows() if row["clip"] in clips}
    path = HERE / "readings" / ("batch-%s.tsv" % batch)
    read = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").split("\n")[1:]:
            if line:
                read[line.split("\t")[0]] = line
    if argv[1] == "--rows":
        for n, row in rows.items():
            print("%s\tclip %s\tindex %s\t%s\t%s" % (n, row["clip"], row["index"],
                  "asks about item %s" % row["asks"] if row["asks"] else "which item",
                  "read: " + read[n].split("\t")[5] if n in read else "NOT READ"))
        print("rows=%d read=%d" % (len(rows), len(read)))
        return 0
    n, item, quote = argv[1], argv[2].strip(), flat(argv[3])
    note = flat(argv[4]) if len(argv) > 4 else ""
    assert n in rows, "row %s is not of batch %s" % (n, batch)
    row = rows[n]
    if row["asks"]:
        assert item in ("yes", "no"), "row %s asks about one item: yes or no" % n
    else:
        assert item == "none" or re.fullmatch(r"[0-9A-Za-z.\-]+", item), "a printed number or none: %r" % item
    assert "\t" not in argv[3] + note
    if not quote or len(quote) > 200:
        print("NOT WRITTEN: the quotation is empty or over 200 characters (%d)" % len(quote))
        return 1
    if quote not in flat(minutes(row["clip"])):
        print("NOT WRITTEN: the quotation does not stand in minutes-%s.txt as typed" % row["clip"])
        return 1
    read[n] = "\t".join((n, row["vote_id"], row["clip"], row["index"], row["asks"], item, quote, note))
    with path.open("w", encoding="utf-8", newline="") as f:
        f.write("n\tvote_id\tclip\tindex\tasks\titem\tquote\tnote\n")
        for k in rows:
            if k in read:
                f.write(read[k] + "\n")
    print("written: row %s of batch %s (%d of %d read)" % (n, batch, len(read), len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
