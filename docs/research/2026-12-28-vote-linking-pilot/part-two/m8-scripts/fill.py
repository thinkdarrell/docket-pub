"""Write the readings of the final sample into its blind table (plan
`birmingham-vote-linking-pilot-rematch`, M8).

    fill.py <filled table to write>

It reads the blind table as drawn, the six batch files of `readings/` and the
minutes of the sampled meetings, and nothing else; it holds no value of the
matcher. Every row 1 to 181 must be read exactly once, in the file of the batch
its clip belongs to (`batches.tsv`) and in no other, with an item (a printed
number or `none`; on a row that asks about one item, `yes` or `no`) and a
quotation of at most 200 characters that stands in the minutes of its meeting.
"""
import re
import sys
from pathlib import Path

from common import COLUMNS, HERE, batches, blind_rows, flat, minutes

from docket.services.pilot_snapshot import meeting_class


def main(argv):
    out = Path(argv[0])
    rows = blind_rows()
    assert [row["n"] for row in rows] == [str(i) for i in range(1, 182)], "the table is not rows 1 to 181"
    batch_of = {clip: b for b, clips in batches().items() for clip in clips}
    assert {row["clip"] for row in rows} == set(batch_of), "the batches are not the sample's clips"
    read, per_batch = {}, {}
    for b in sorted(batches()):
        lines = [line for line in (HERE / "readings" / ("batch-%s.tsv" % b)).read_text(encoding="utf-8").split("\n")[1:] if line]
        for line in lines:
            cells = line.split("\t")
            assert len(cells) == 8, (b, len(cells), line[:80])
            assert cells[0] not in read, ("read twice", cells[0])
            assert batch_of[cells[2]] == b, ("a row of another batch in batch %s" % b, cells[0])
            read[cells[0]] = cells
        per_batch[b] = len(lines)
    print("rows per batch file: %s" % " ".join("%s=%d" % kv for kv in sorted(per_batch.items())))
    texts, bad, kinds = {}, [], {}
    for row in rows:
        assert row["n"] in read, ("not read", row["n"])
        cells = read.pop(row["n"])
        assert (cells[1], cells[2], cells[3], cells[4]) == (row["vote_id"], row["clip"], row["index"], row["asks"]), row["n"]
        assert meeting_class(row["clip"]) == "held_out", row["clip"]
        item, quote, note = (c.strip() for c in cells[5:8])
        if row["asks"]:
            assert item in ("yes", "no"), (row["n"], item)
        else:
            assert item == "none" or re.fullmatch(r"[0-9A-Za-z.\-]+", item), (row["n"], item)
        kind = item if item in ("yes", "no", "none") else "an item"
        kinds[kind] = kinds.get(kind, 0) + 1
        if row["clip"] not in texts:
            texts[row["clip"]] = flat(minutes(row["clip"]))
        if not quote or len(quote) > 200 or flat(quote) not in texts[row["clip"]]:
            bad.append(row["n"])
        row.update(item=item, quote=flat(quote), note=flat(note))
    assert not read, ("readings of rows the table does not hold", sorted(read))
    print("rows %d, each read exactly once and in its own batch's file: %s" % (len(rows), " ".join("%s=%d" % kv for kv in sorted(kinds.items()))))
    print("notes that say unsure: %s" % (" ".join(r["n"] for r in rows if "unsure" in r["note"].lower()) or "none"))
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
