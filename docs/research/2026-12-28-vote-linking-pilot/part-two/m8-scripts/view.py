"""A view of rows of a blind sheet of proposed links, for a reading by eye (plan
`birmingham-vote-linking-pilot-rematch`, M8; M6's aid, unchanged in what it does).

It reads the blind sheet and nothing else: no keyed file, no proposals file, no
code of the matcher. It matches nothing; it only cuts a long printed document to
its head, the lines a reader looks for, and its foot.

    view.py <blind.md> 3 5 18        rows 3, 5 and 18, long documents cut
    view.py <blind.md> --full 3      row 3 whole
    view.py <blind.md> --rows-of 944 the numbers of the rows of clip 944
"""
import re
import sys

KEEP = re.compile(r"The following|RESOLUTION NO|ORDINANCE NO|made a |moved|motion|Ayes:|Nays:|declared|"
                  r"Case No|\$[\d,]+\.\d\d|unanimous consent|ITEM|Item No", re.I)
HEAD, FOOT = 900, 700


def sections(path):
    text = open(path, encoding="utf-8").read()
    parts = re.split(r"(?m)^## ", text)
    rows, items = {}, {}
    for part in parts[1:]:
        m = re.match(r"(\d+)\. vote (\d+), (\S+), clip (\d+)\n", part)
        if m:
            rows[int(m.group(1))] = (m.group(4), part)
            continue
        m = re.match(r"Items of clip (\d+)\n", part)
        if m:
            items[m.group(1)] = part
    return rows, items


def cut(block):
    if len(block) <= HEAD + FOOT + 400:
        return block
    middle = block[HEAD:-FOOT]
    kept = [line[:160] for line in middle.split("\n") if KEEP.search(line)]
    if len(kept) > 40:
        kept = kept[:20] + ["    [... %d more such lines ...]" % (len(kept) - 40)] + kept[-20:]
    return (block[:HEAD] + "\n    [... %d characters cut; of them the lines with a heading, a motion, a tally, "
            "an amount or a case number: ...]\n" % len(middle) + "\n".join(kept)
            + "\n    [... the foot: ...]\n" + block[-FOOT:])


def show(part, full):
    if full:
        return part
    out, block = [], []
    for line in part.split("\n"):
        if line.startswith("    "):
            block.append(line)
        else:
            if line.strip() == "" and block:
                block.append(line)
                continue
            if block:
                out.append(cut("\n".join(block)))
                block = []
            out.append(line)
    if block:
        out.append(cut("\n".join(block)))
    return "\n".join(out)


def main(argv):
    rows, _ = sections(argv[0])
    args = argv[1:]
    if args and args[0] == "--rows-of":
        print(" ".join(str(n) for n, (clip, _) in sorted(rows.items()) if clip == args[1]))
        return
    full = "--full" in args
    for a in args:
        if a == "--full":
            continue
        print("## " + show(rows[int(a)][1], full).rstrip() + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
