"""What the reading aids share (plan `birmingham-vote-linking-fixes`, M6; the pilot's aids of
`docs/research/2026-12-28-vote-linking-pilot/part-two/m8-scripts/`, made to name no sample).

Every aid takes the same three arguments first, which the milestone session gives the reader:

    --run DIR      the run directory: `DIR/minutes/minutes-<clip>.txt`, `DIR/agendas/<clip>.txt`
    --sheet FILE   the blind sheet, `<prefix>-blind.md`; the blind table is beside it, `<prefix>-blind.tsv`
    --class CLASS  a class the reader may read; may be given more than once

and may take a fourth (M8 of the plan, after its rehearsal reading):

    --log FILE     a file of the reader's own, to which each call of an aid adds one line: the time,
                   the aid and its other arguments, so that what a reader looked at can be counted

The three (and the fourth) may be given as one argument, `"--run DIR --sheet FILE --class CLASS"`:
a shell that does not split a variable into words (zsh) hands them over so, and `shared` splits
them before they are parsed.

The meetings a reading may open are those with a row in the blind table and no other, and every
meeting of the table must be of a class given: otherwise the aid stops before it reads anything.
Nothing here reads a keyed file, a proposals file, a passages file or an items file, and nothing
matches a vote to an item.
"""
import argparse
import csv
import re
import shlex
import sys
from datetime import datetime, timezone
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

TWINS = {"453", "454", "952", "953"}
COLUMNS = ("n", "vote_id", "clip", "meeting_date", "index", "asks", "item", "quote", "note")
CLASSES = ("tuning", "held_out", "reserve")


def stop(message):
    print("REFUSED: " + message, file=sys.stderr)
    sys.exit(2)


def flat(text):
    return re.sub(r"\s+", " ", text).strip()


def parser(description):
    p = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True, type=Path)
    p.add_argument("--sheet", required=True, type=Path)
    p.add_argument("--class", required=True, dest="classes", action="append", choices=CLASSES)
    p.add_argument("--log", type=Path)
    return p


def shared(argv):
    """`argv` with the shared arguments split where a shell handed them over as one word."""
    out = []
    for word in argv:
        if re.match(r"--(?:run|sheet|class|log)\s", word):
            out += shlex.split(word)
        else:
            out.append(word)
    return out


class Given:
    """The run directory, the sheet and its table, and the classes: checked once, before anything is read."""

    def __init__(self, args, argv=()):
        self.run, self.sheet, self.classes = args.run, args.sheet, tuple(args.classes)
        if not self.sheet.name.endswith("-blind.md"):
            stop("the sheet is a file named <prefix>-blind.md: %s" % self.sheet.name)
        self.table = self.sheet.with_name(self.sheet.name[:-len(".md")] + ".tsv")
        if "tuning" in self.classes and len(set(self.classes)) > 1:
            stop("class tuning with a held class")
        with self.table.open(encoding="utf-8", newline="") as f:
            self.rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        if not self.rows or tuple(self.rows[0].keys()) != COLUMNS:
            stop("%s is not a blind table" % self.table)
        self.clips = {row["clip"] for row in self.rows}
        for clip in sorted(self.clips):
            if meeting_class(clip) not in self.classes or clip in TWINS:
                stop("the sample holds a meeting that is not of the classes given")
        if args.log:
            # The call, less the shared arguments and their values; written only once the sample is allowed.
            own, skip = [], 0
            for word in argv:
                if skip:
                    skip -= 1
                elif word in ("--run", "--sheet", "--class", "--log"):
                    skip = 1
                else:
                    own.append(flat(word))
            if args.log.resolve() in (self.sheet.resolve(), self.table.resolve()):
                stop("the log is a file of the sample")
            args.log.parent.mkdir(parents=True, exist_ok=True)
            with args.log.open("a", encoding="utf-8") as f:
                f.write("%s\t%s\t%s\n" % (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                           Path(sys.argv[0]).name, " ".join(shlex.quote(word) for word in own)))

    def allowed(self, clip):
        if clip not in self.clips:
            stop("clip %s has no row in the sample" % clip)
        return clip

    def minutes(self, clip):
        return (self.run / "minutes" / ("minutes-%s.txt" % self.allowed(clip))).read_text(encoding="utf-8")

    def agenda(self, clip):
        return (self.run / "agendas" / ("%s.txt" % self.allowed(clip))).read_text(encoding="utf-8", errors="replace")


def sections(path):
    """The sheet's sections: its rows by number, as (clip, text), and each meeting's items."""
    text = Path(path).read_text(encoding="utf-8")
    rows, items = {}, {}
    for part in re.split(r"(?m)^## ", text)[1:]:
        m = re.match(r"(\d+)\. vote (\d+), (\S+), clip (\d+)\n", part)
        if m:
            rows[int(m.group(1))] = (m.group(4), part)
            continue
        m = re.match(r"Items of clip (\d+)\n", part)
        if m:
            items[m.group(1)] = part
    return rows, items


def row_numbers(spec):
    """`3,5,9-12` as the numbers 3, 5, 9, 10, 11, 12."""
    out = []
    for part in spec.split(","):
        part = part.strip()
        if re.fullmatch(r"\d+", part):
            out.append(int(part))
        elif re.fullmatch(r"\d+-\d+", part):
            a, b = (int(x) for x in part.split("-"))
            out += list(range(a, b + 1))
        else:
            stop("--rows %s: numbers and ranges, as 3,5,9-12" % spec)
    return out
