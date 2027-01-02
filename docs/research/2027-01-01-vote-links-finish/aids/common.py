"""What the reading aids of plan `birmingham-vote-rulings` share (M2), and the format of the sheets
they read, which `scripts/vote_rulings.py sheet` (M3 of the plan) writes.

The aids are `view.py` (rows of the sheet), `items.py` (a meeting's items), `mins.py` (the minutes
and the agenda of a meeting) and `put.py` (write one reading), beside this file, run from the
worktree root with `venv/bin/python`. Every aid takes first the three arguments the reader was
given and then its log, which every call writes:

    --run RUN       the run directory, outside the repository (its layout is below)
    --year YEAR     the year batch, as 2023, or the name of a sample sheet, as consent-sample (the
                    sheet is RUN/sheets/<year>-<split>.md either way; plan birmingham-vote-rulings, M5)
    --split SPLIT   `development` or `held`
    --log FILE      a file of the reader's own; each call of an aid appends one line, the UTC time,
                    the aid's name and its other arguments, so that what a reader looked at can be
                    counted; a log under RUN/sheets, RUN/cache or RUN/readings is refused

The four may be handed over as one word, `"--run RUN --year 2023 --split development --log FILE"`
(a shell that does not split a variable into words, zsh, does that), and `shared` splits them
before they are parsed.

The meetings an aid may open are those with a `## Clip` heading in the sheet of the year and split
given, and every one of them must be of that split by the arithmetic of `meeting_class`
(`docket.services.pilot_snapshot`; `held_out` and `reserve` are `held`, `tuning` is `development`,
as `make_classes.py` beside `meeting-classes.tsv` maps them): otherwise the aid stops before it
reads anything. Nothing here reads a queue file, a listing, a plan file or the stored links of a
vote, and nothing matches a vote to an item.

The run directory

    RUN/sheets/<year>-<split>.md          the blind sheet, whose format is below
    RUN/sheets/<year>-<split>-rows.tsv    the keyed table beside it: a reader never opens it, and no aid
                                          reads it but put.py, which keeps of each line the cells of its
                                          columns `n`, `key`, `clip` and `index` and drops every other
                                          cell before anything else happens (`Given.table_keys`)
    RUN/cache/minutes/minutes-<clip>.txt  the text of the clip's minutes
    RUN/cache/agendas/<clip>.txt          the text of the clip's agenda (39 clips have none)
    RUN/cache/agendas-from-items/<clip>.txt
                                          the meeting's stored items as the copy has them, which
                                          `scripts/vote_rulings.py` writes beside each sheet: one block per
                                          printed number, `ITEM <N>`, then the title and the description.
                                          mins.py --agenda and --agenda-at search it after the agenda's
                                          text and say which they are searching; put.py accepts an agenda
                                          quotation that stands in it, with `item not in agenda text` in
                                          the note (conventions, item 9): for an addendum item whose words
                                          are not in the agenda PDF, or a clip with no cached agenda
    RUN/readings/<year>/<split>/<reader>-<batch>.tsv
                                          a reader's own file, written by put.py and by nothing else

The sheet's format (`RUN/sheets/<year>-<split>.md`; M3 writes it, these aids read it)

    The first line is the head and begins `# `: the year, the split, the count of rows and of
    meetings, when and by what the sheet was built, and the sha256 of the conventions file it was
    built under. Then, for each meeting, in the order of the meeting date and then the clip, a
    heading

        ## Clip <clip> (<meeting_date>)

    and under it one section per vote of the meeting to be read, in the order of the vote's index:

        ### Row <n>
        Key: <clip>/<index>/<hex8>
        Its tally is index <index>: <tally words>
        Asks: which item
        Unit words (offset <o>, <k> characters):
            <the words, every line indented four spaces>
            [... <N> characters ...]
            <the words' last part>
        Motion:
            <the motion's words, every line indented four spaces>

    `n` counts the rows of the whole sheet from 1 in the order printed, and no number is used twice.
    `<clip>/<index>/<hex8>` is the vote's key (the plan's Decision Log): the clip; the vote's index
    among the tallies of the cached minutes text, in the order `parse_minutes` of
    `docket.analysis.minutes_parser` returns them, counted from 0; and the first eight hex characters
    of the md5 of the vote's stored `raw_text`. The `Its tally is index` line repeats the index and
    gives the tally's own lines (`Ayes:` and `Nays:`) made one line. `Asks:` is `which item` for a
    row of a year batch, or `item <printed number>` for a yes/no row of the score's sample
    (conventions, item 7 at their foot). `Unit words` names the offset of the minutes text at which
    the unit's words begin and their length, and the words follow as the minutes print them, every
    line indented four spaces (so that no line of the words begins a heading or an item line); when
    the words are over 3,000 characters the first 1,500 and the last 1,500 are printed with the mark
    `[... N characters ...]` on its own indented line between them, N the characters left out, which
    the reader asks `mins.py --at` for. `Motion:` and the motion's words, indented the same, are
    printed only when the vote is a bare motion on the unit's document; a row with no such motion has
    no `Motion:` line. A blank line may stand between sections. After a meeting's rows:

        ### Items of clip <clip>
        - <printed number> (<marker>): <the first 300 characters of the item's text, white space made single>

    one line per printed number, in agenda order, where <marker> is the agenda's own label of the
    item (`Item 12`; an addendum's marker), white space made single, and may be empty. A meeting
    whose items are not known has no `### Items of clip` section. The sheet prints no vote id and
    nothing of what any program proposed: no state, method, candidate, evidence or existing link.

The keyed table (`RUN/sheets/<year>-<split>-rows.tsv`) is tab-separated with a header line; its
first columns are `n`, `key`, `id`, `clip`, `meeting_date`, `index` and `asks`, and M3 may add
columns after them (the rules' state, method and item, for the directing session's later
comparison), which no aid reads. A line of the table and the row of the sheet with the same `n`
name the same vote: put.py refuses a batch in which the key, clip or index of the two disagree.

A reader's file (`RUN/readings/<year>/<split>/<reader>-<batch>.tsv`; the reader is A, B or C, the
batch name is the one the session that started the reader gave) is tab-separated with the header

    n  key  id  clip  meeting_date  index  answer  role  minutes_quote  agenda_quote  note

and one line per row read so far, in the order of the batch; `id` is empty (put.py knows no vote
id; M3's merge fills it from the keyed table where the table has one).
"""
import argparse
import re
import shlex
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from docket.services.pilot_snapshot import meeting_class

SPLITS = ("development", "held")
SPLIT_OF = {"held_out": "held", "reserve": "held", "tuning": "development"}
SHARED = ("--run", "--year", "--split", "--log")
READING_COLUMNS = ("n", "key", "id", "clip", "meeting_date", "index", "answer", "role",
                   "minutes_quote", "agenda_quote", "note")
TABLE_KEYS = ("n", "key", "clip", "index")
ROLES = ("adoption", "unanimous_consent", "amend", "substitute", "defer", "reconsider",
         "consent_block", "procedural", "unknown")
READERS = ("A", "B", "C")

CLIP = r"[A-Za-z0-9][A-Za-z0-9_.-]*"   # a Granicus clip id, or an archived meeting's `yt-…` or `archive-…` (decision 0033)
MEETING = re.compile(r"^Clip (%s) \((\d{4}-\d{2}-\d{2})\)\n" % CLIP)
ROW = re.compile(r"^Row (\d+)\n")
ITEMS = re.compile(r"^Items of clip (%s)\n" % CLIP)
KEY = re.compile(r"^Key: (%s)/(\d+)/([0-9a-f]{8})$" % CLIP)
TALLY = re.compile(r"^Its tally is index (\d+): ")
ASKS = re.compile(r"^Asks: (?:which item|item (\S+))$")
ITEM_LINE = re.compile(r"^- (\S+) \((.*?)\): ")


def stop(message):
    print("REFUSED: " + message, file=sys.stderr)
    sys.exit(2)


def flat(text):
    """The text with every run of white space (line ends included) made one space, and the ends trimmed."""
    return re.sub(r"\s+", " ", text).strip()


def year_or_name(word):
    """A four-digit year, as 2023, read as a number, or the name of a sample sheet, as consent-sample."""
    if re.fullmatch(r"\d{4}", word):
        return int(word)
    if re.fullmatch(r"[a-z][a-z0-9-]*", word):
        return word
    raise argparse.ArgumentTypeError("a four-digit year, as 2023, or a name of lower-case letters, digits and "
                                     "hyphens, as consent-sample, not %r" % word)


def parser(description):
    p = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run", required=True, type=Path)
    p.add_argument("--year", required=True, type=year_or_name)
    p.add_argument("--split", required=True, choices=SPLITS)
    p.add_argument("--log", required=True, type=Path)
    return p


def shared(argv):
    """`argv` with the shared arguments split where a shell handed them over as one word."""
    out = []
    for word in argv:
        if re.match(r"--(?:run|year|split|log)\s", word):
            out += shlex.split(word)
        else:
            out.append(word)
    return out


@dataclass
class Row:
    """One `### Row` section of the sheet."""

    n: int
    clip: str
    meeting_date: str
    key: str
    index: int
    asks: str | None   # the printed number a yes/no row asks about; None for `which item`
    text: str          # the section as the sheet prints it, from `### Row`


def parse_sheet(text):
    """The sheet's meetings (clip to date), rows (n to Row) and items (clip to its `- ` lines)."""
    if not text.startswith("# "):
        stop("the sheet does not begin with a head line")
    meetings, rows, items = {}, {}, {}
    for part in re.split(r"(?m)^## ", text)[1:]:
        m = MEETING.match(part)
        if not m:
            stop("a `## ` heading of the sheet is not `## Clip <clip> (<date>)`: %s" % part.split("\n")[0])
        clip, date = m.group(1), m.group(2)
        if clip in meetings:
            stop("clip %s has two sections in the sheet" % clip)
        meetings[clip] = date
        for block in re.split(r"(?m)^### ", part)[1:]:
            r = ROW.match(block)
            if r:
                n = int(r.group(1))
                lines = block.split("\n")
                k = KEY.match(lines[1]) if len(lines) > 1 else None
                t = TALLY.match(lines[2]) if len(lines) > 2 else None
                a = ASKS.match(lines[3]) if len(lines) > 3 else None
                if not (k and t and a):
                    stop("row %d of the sheet lacks its Key, tally or Asks line" % n)
                if k.group(1) != clip or k.group(2) != t.group(1):
                    stop("row %d: its key names another clip or index than its section" % n)
                if n in rows:
                    stop("row %d is in the sheet twice" % n)
                rows[n] = Row(n, clip, date, lines[1][len("Key: "):], int(k.group(2)), a.group(1),
                              "### " + block.rstrip() + "\n")
                continue
            i = ITEMS.match(block)
            if i:
                if i.group(1) != clip:
                    stop("an `Items of clip %s` section stands under clip %s" % (i.group(1), clip))
                items[clip] = [line for line in block.split("\n")[1:] if line.startswith("- ")]
                continue
            stop("a `### ` heading of the sheet is neither `Row <n>` nor `Items of clip <clip>`: %s"
                 % block.split("\n")[0])
    if not rows:
        stop("the sheet has no rows")
    return meetings, rows, items


class Given:
    """The run directory, the year, the split and the sheet, checked once before anything is read."""

    def __init__(self, args, argv=()):
        self.run, self.year, self.split, self.log = args.run, args.year, args.split, args.log
        self.sheet = self.run / "sheets" / ("%s-%s.md" % (self.year, self.split))
        self.table = self.run / "sheets" / ("%s-%s-rows.tsv" % (self.year, self.split))
        if not self.sheet.is_file():
            stop("no sheet %s" % self.sheet)
        self.meetings, self.rows, self.items = parse_sheet(self.sheet.read_text(encoding="utf-8"))
        self.clips = set(self.meetings)
        for clip in sorted(self.clips):
            if SPLIT_OF[meeting_class(clip)] != self.split:
                stop("the sheet holds clip %s, which is not a %s meeting" % (clip, self.split))
        log = self.log.resolve()
        for kept in ("sheets", "cache", "readings"):
            if log.is_relative_to((self.run / kept).resolve()):
                stop("the log is under RUN/%s; it is a file of the reader's own scratch directory" % kept)
        # The call, less the shared arguments and their values; written only once the sheet is allowed.
        own, skip = [], 0
        for word in argv:
            if skip:
                skip -= 1
            elif word in SHARED:
                skip = 1
            else:
                own.append(flat(word))
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\n" % (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                       Path(sys.argv[0]).name, " ".join(shlex.quote(word) for word in own)))

    def allowed(self, clip):
        if clip not in self.clips:
            stop("clip %s has no row in the sheet of %s %s" % (clip, self.year, self.split))
        return clip

    def minutes(self, clip):
        path = self.run / "cache" / "minutes" / ("minutes-%s.txt" % self.allowed(clip))
        if not path.is_file():
            stop("no minutes text cached for clip %s (%s)" % (clip, path))
        return path.read_text(encoding="utf-8", errors="replace")

    def agenda(self, clip):
        text = self.agenda_if_cached(clip)
        if text is None:
            stop("no agenda text cached for clip %s (%s)" % (clip, self.run / "cache" / "agendas" / ("%s.txt" % clip)))
        return text

    def agenda_if_cached(self, clip):
        """The clip's agenda text, or None where none is cached (39 clips have no agenda link)."""
        path = self.run / "cache" / "agendas" / ("%s.txt" % self.allowed(clip))
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None

    def agenda_items(self, clip):
        """The clip's stored items as `scripts/vote_rulings.py` writes them beside the agendas
        (RUN/cache/agendas-from-items/<clip>.txt; conventions, item 9), or None where the file is not there."""
        path = self.run / "cache" / "agendas-from-items" / ("%s.txt" % self.allowed(clip))
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None

    def agenda_sources(self, clip):
        """The agenda's text and the stored items, each as (label, text or None), in the order they are
        searched; refused where neither is there."""
        agenda, stored = self.agenda_if_cached(clip), self.agenda_items(clip)
        if agenda is None and stored is None:
            stop("no agenda text cached for clip %s and no agendas-from-items/%s.txt (the stored items)" % (clip, clip))
        return [("agendas/%s.txt" % clip, agenda), ("agendas-from-items/%s.txt (the stored items)" % clip, stored)]

    def table_keys(self):
        """Of the keyed table, the cells of the columns n, key, clip and index only, by n; every other
        cell of a line is dropped unread. put.py alone calls this, to see that a row of its batch is
        the vote the sheet says."""
        if not self.table.is_file():
            stop("no table %s beside the sheet" % self.table)
        out = {}
        with self.table.open(encoding="utf-8") as f:
            header = f.readline().rstrip("\n").split("\t")
            for name in TABLE_KEYS:
                if name not in header:
                    stop("the table beside the sheet has no column %s" % name)
            at = [header.index(name) for name in TABLE_KEYS]
            for line in f:
                cells = line.rstrip("\n").split("\t")
                if len(cells) < len(header):
                    continue
                n, key, clip, index = (cells[i] for i in at)
                if n.isdigit() and index.isdigit():
                    out[int(n)] = (key, clip, int(index))
        return out

    def listed_numbers(self, clip):
        """The printed numbers of the items the sheet lists for the clip, or None where it lists no section."""
        if clip not in self.items:
            return None
        return {m.group(1) for m in (ITEM_LINE.match(line) for line in self.items[clip]) if m}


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
