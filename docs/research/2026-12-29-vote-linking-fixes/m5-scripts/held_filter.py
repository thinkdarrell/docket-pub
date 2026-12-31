"""Plan birmingham-vote-linking-fixes, M5: keep the held meetings out of what a session sees.

Reads the printed output of a command (a file) and writes to standard output every line that
names no meeting of a held class, and in place of the lines that do, sums: how many lines,
of which kind, and the totals of the numbers they hold. A line names a meeting by `clip <id>`.
The class of a clip is the arithmetic of decision 0165 (`meeting_class`), asserted here against
the classes `pilot_snapshot.py meetings` wrote to $NEW/out/meetings.txt. A line that names an
item by its id (`would become empty: item <id> <column>`) names no clip and its meeting's class
is not known here, so it is counted and not shown. The text of a FAULT line of a held meeting
is not shown: its error could quote a row.

    venv/bin/python held_filter.py <file> [<meetings.txt>]
"""
import collections
import re
import sys
from pathlib import Path

sys.path.insert(0, "src")
from docket.services.pilot_snapshot import meeting_class  # noqa: E402

NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
CLIP = re.compile(r"\bclip (\d+)")
# the reasons the service gives a skipped meeting; any other is counted as `another reason`
REASONS = ("no agenda", "no marker found in the text", "number twice in PDF", "no stored items",
           "unmatched share above 25%", "fewer than half the PDF items matched", "no agenda text")
NUMBER = re.compile(r"\b(updated|inserted|left alone by the guard|items|consent|votes)=(\d+)")


def listed_classes(path: Path) -> dict:
    """clip -> class as `meetings` printed it, each checked against the arithmetic."""
    classes = {}
    for line in path.read_text().splitlines():
        m = re.match(r"\d{4}-\d\d-\d\d clip (\S+) \S+ (held_out|reserve|tuning) ", line)
        if m:
            assert meeting_class(m.group(1)) == m.group(2), "a class in meetings.txt is not the arithmetic's"
            classes[m.group(1)] = m.group(2)
    return classes


def kind_of(line: str) -> str:
    s = line.strip()
    if s.startswith("skipped:"):
        rest = CLIP.split(s, maxsplit=1)[-1].strip()
        return "skipped: " + (rest if rest in REASONS else "another reason")
    if "FAULT" in s:
        return "FAULT, rolled back"
    if s.startswith("clip ") and "items=" in s:
        return "given the agenda's items"
    if "updated=" in s and "inserted=" in s:
        return "applied"
    return "another line"


def main(argv) -> int:
    source = Path(argv[1])
    classes = listed_classes(Path(argv[2]) if len(argv) > 2 else NEW / "out" / "meetings.txt")
    held = collections.Counter()
    sums = collections.defaultdict(collections.Counter)
    by_class = collections.Counter()
    item_lines = 0
    for line in source.read_text().splitlines():
        if line.startswith("would become empty: item"):
            item_lines += 1
            continue
        clips = CLIP.findall(line)
        named = {classes.get(c) or meeting_class(c) for c in clips}
        if named <= {"tuning"}:
            assert all(meeting_class(c) == "tuning" for c in clips)
            print(line)
            continue
        kind = kind_of(line)
        held[kind] += 1
        for c in clips:
            by_class[meeting_class(c)] += 1
        for name, value in NUMBER.findall(line):
            sums[kind][name] += int(value)
    print(f"[held_filter] lines that name a meeting of a held class, counted and not shown={sum(held.values())}"
          f" (clips named, by class: " + " ".join(f"{k}={by_class[k]}" for k in sorted(by_class)) + ")")
    for kind in sorted(held):
        more = " ".join(f"{name}={sums[kind][name]}" for name in sorted(sums[kind]))
        print(f"[held_filter]   {kind}={held[kind]}" + (f" | sums: {more}" if more else ""))
    print(f"[held_filter] lines that name an item by its id (would become empty), counted and not shown={item_lines}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
