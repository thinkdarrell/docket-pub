"""Vote rulings: blind sheets of Birmingham votes, the merge of independent readings, the per-year
rulings file the operator approves, and the guarded apply that writes approved rulings as manual links
or no-item marks (plan `birmingham-vote-rulings`, M3).

The flow. The rematch (plan `birmingham-vote-rematch`) leaves a queue file per year, `queue-<year>.jsonl`,
one JSON line per vote the rules did not link. `build_sheet` turns the queue's votes of the development
meetings of a year, or every minutes vote of the held meetings of a year (`whole`), into a blind sheet:
Markdown a reader opens, which shows each vote's key, tally, the minutes' own words about it and the
meeting's items, and nothing of what any program proposed. Beside the sheet it writes the keyed table,
which carries the vote id and the rules' state, method and item for the directing session's later
comparison; no reader opens it. The sheet's format is fixed by the module docstring of
`docs/research/2027-01-01-vote-links-finish/aids/common.py`, which the reading aids parse, and is
restated in the plan under "The sheet's format". Of the queue's lines (the rematch's M2b shape), a
per-item line of a `consent_differs` vote (`asks` the printed number of one item the existing links and
the matcher's proposal disagree on, `side` which of the two names it) is a row whose `Asks:` is
`item <N>`, answered `yes` or `no`; a line whose `index` is None (a vote the rules did not reach: no
passage, no cached text, a meeting with no items) is not a row but a line of the listed-with-a-reason
file beside the sheet, `RUN/sheets/<year>-<split>-listed.tsv`; every other line is a `which item` row.
A sheet may be named rather than dated (`year` a name such as `consent-sample`, built from a file of
queue lines of any years, the meetings found by clip): the consent sample of M5. Beside the sheet, for
every meeting in it, `write_items_texts` writes `RUN/cache/agendas-from-items/<clip>.txt`, the meeting's
stored items as the copy has them (`items_text`: one block per printed number, `ITEM <N>`, the title, the
description), which the aids search after the agenda's text and accept a quotation from, for an item
whose words are not in the agenda's text (an addendum row the video player listed, a meeting with no
cached agenda; conventions, item 9); `items_texts_for_sheet` writes them for an existing sheet from its
table's clip column without touching the sheet. `reader_batches` cuts
a sheet's rows into batches of at most `BATCH_LIMIT` rows, a meeting's rows never split, and
`write_batches` writes `RUN/readings/batches.tsv`. `write_listing` gives the designers the queue's
candidates and neighbours for development rows only. `merge_readings` puts reader A's and reader B's
files together with reader C's readings of the rows they differ on, into one table; a row only one of
the two read differs, the missing side empty, until C reads it. `write_rulings_file`
writes that table as the Markdown rulings file of the year, one list line per row, in the three line forms
below, which the operator approves by merging; its head names the hash of the conventions the rows were
read under, which the caller states, since the file is revised between batches. `read_rulings` parses such
a file, and `apply_rulings` writes what it says, behind the guards every writer of this repository has (dry run by default, the
expected count, a save file opened with "x", one statement per kind whose row count is checked, a
rollback on a mismatch, `nothing to do` the second time). `check_rulings` is the heading-links check
with the rulings' counts added, and `page_data` writes the try-it page's data files and prints no row.

A vote's key is `<clip>/<index>/<hex8>`: the clip (`meetings.external_id`), the vote's index among the
tallies of the cached minutes text in the order `parse_minutes` returns them (from 0), and the first eight
hex characters of the md5 of the vote's stored `raw_text`. It names a vote without a database id, so a
reading made on a stand-in applies to production; `apply_rulings` resolves it on the database it runs
on and refuses a line whose id and key name two rows.

The line forms of a rulings file (any other line is prose):

    - vote <key> [id <id>] | item <printed number> | <role> | minutes "<quotation>" | agenda "<quotation>" | <note>
    - vote <key> [id <id>] | none | procedural|off_agenda | <role> | minutes "<quotation>" | <note>
    - vote <key> [id <id>] | consent item <printed number> | yes|no | <role> | minutes "<quotation>" | agenda "<quotation>" | <note>

The third is a row that asked about one item (`Asks: item <N>`: whether the item's document was among the
matters a consent vote adopted); a vote may have several, one per item asked, beside at most one `item` or
`none` line. The printed number is the keyed table's `asks` (the merged table does not carry it), and the
note ends `(side: links)` or `(side: proposal)`, the side of the difference the row was drawn for. An
approved `yes` whose vote has an active link to the item is `confirmed` and writes nothing; a `yes` with no
such link writes one manual link (`is_manual` TRUE, `match_method` `ruling`, `association_type`
`consent_named`, `provisional` FALSE, `match_confidence` 1.0, the minutes quotation as its context); a `no`
whose vote has an active link to the item that is not manual hides it (`deactivated_reason` `ruling`); a
`no` with no such link is `confirmed`; a manual link a `no` names is left alone (decision `0008`).

An approved item line becomes one `vote_agenda_items` row on the first row (by id) of the printed
number's group of the meeting's items: `is_manual` TRUE, `match_method` `ruling`, `association_type`
`explicit`, `provisional` FALSE, `match_confidence` 1.0, `excerpt_context` the minutes quotation. A manual
link is shielded from every program (decision `0008`). An approved `none` line writes
`votes.no_item_reason`. A vote with an active link is left alone and listed, unless the line's note begins
`replaces link <item id>[, <item id>...]` and names every active link of the vote, none of them manual, in
which case those links are hidden with `deactivated_reason` `ruling` (migration `055_ruling_reasons`) in the
same transaction, before the new link or the mark is written; a line that names other links than those is
refused and says why. `write_rulings_file`, given the city, writes those notes itself, read-only, for a vote
all of whose active links the ruling contradicts, and lists at the foot the votes it leaves to the operator
(`NOT_NAMED`). The undo of an apply is its save file, read by `docs/runbooks/birmingham-vote-rulings-undo.sql`:
one UPDATE hiding the links it lists as written with `deactivated_reason` `ruling_undo`, one clearing the
marks, and one giving the links it hid, and the hidden rows it wrote over, what they held
(`docs/specs/votes.md`). A line for a clip of the twins of `D263` (`TWIN_CLIPS`) is refused until the operator
settles which meeting of each pair holds another day's minutes.

Stored votes are paired with the minutes' votes as the recovery and the pilot pair them
(`docket.services.vote_pilot._pair`: the parsed vote at the place the `external_id` names when the
texts agree, else the one parsed vote with the stored text, else the first reading's vote). The unit of a
vote is the passage at `VotePassage.unit` (`docket.analysis.vote_passage.read_passages`), or the vote's
own passage when it opens a document or has no unit; the sheet shows that passage's words and, when the
vote is a bare motion on another vote's document, the vote's own motion after them. The consent block's
row shows the words about its tally: the 600 characters before it and the declaration after.

Every transaction here is declared read-only unless it is the apply's writing run. Nothing in the daily
path calls this module.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Sequence
from datetime import datetime, timezone
from pathlib import Path

import psycopg2.extras

from docket.analysis.agenda_match import is_heading, leading_marker
from docket.analysis.minutes_parser import parse_minutes, votes_as_first_read
from docket.analysis.vote_passage import ROLES, read_passages
from docket.db import db
from docket.services.heading_links import (
    DRY_RUN,
    NO_ITEM_REASONS,
    NOT_AS_EXPECTED,
    NOTHING_TO_DO,
    WRITTEN,
    Refused,
    _city_id,
    check_vote_links,
)
from docket.services.pilot_snapshot import meeting_class
from docket.services.vote_pilot import NOT_FOUND, _pair, _place

SPLITS = ("development", "held")
SPLIT_OF = {"held_out": "held", "reserve": "held", "tuning": "development"}

# The ten clips of the five pairs of `D263`: each pair's meetings hold the same votes, and which of the
# two holds another day's minutes is not settled. No ruling is applied to any of them until it is.
TWIN_CLIPS = frozenset({"453", "454", "952", "953", "1329", "1253", "605", "600", "576", "511"})

# A queue line (plan `birmingham-vote-rematch`, `write_queue`): the fields a line carries. The sheet
# shows none of `HIDDEN_FROM_READER`; the keyed table and the listing carry them.
QUEUE_FIELDS = ("vote_id", "clip", "meeting_date", "index", "role", "unit_vote_id", "state", "method",
                "item_ids", "printed_numbers", "evidence", "reason", "candidates", "neighbours", "existing",
                "only_in_links", "only_in_proposal", "in_both", "asks", "side")
QUEUE_REQUIRED = ("vote_id", "clip")       # `index` may be None: a vote the rules did not reach (listed, not read)
QUEUE_LISTS = ("item_ids", "printed_numbers", "candidates", "neighbours", "existing", "only_in_links",
               "only_in_proposal", "in_both")
QUEUE_STATES = ("suggestion", "no_item_suggestion", "unlinked", "unconfirmed", "contradicted", "consent_differs")
CONSENT_DIFFERS = "consent_differs"        # its per-item lines carry `asks` and `side`
SIDES = ("links", "proposal")
HIDDEN_FROM_READER = ("state", "method", "candidates", "evidence", "existing", "side", "proposal")

TABLE_COLUMNS = ("n", "key", "id", "clip", "meeting_date", "index", "asks", "state", "method", "item", "side")
LISTED_COLUMNS = ("vote_id", "clip", "meeting_date", "state", "reason")   # the listed-with-a-reason file
ITEMS_TEXTS = "agendas-from-items"         # under RUN/cache: the stored items of each meeting of a sheet, <clip>.txt
SET_ASIDE = "set-aside"                    # under RUN/readings: readings set aside by the directing session; no page reads it
_BATCH_NAME_RE = re.compile(r"\d{4}|[a-z][a-z0-9-]*")   # a readings directory: a year, or a sheet's name
BATCH_LIMIT = 40                           # rows in a reader's batch, at most, unless one meeting alone has more
BATCH_COLUMNS = ("sheet", "split", "batch", "rows")
READING_COLUMNS = ("n", "key", "id", "clip", "meeting_date", "index", "answer", "role",
                   "minutes_quote", "agenda_quote", "note")
MERGED_COLUMNS = (*READING_COLUMNS, "differs", "unsure", "a", "b", "c", "a_role", "b_role", "c_role")
LISTING_FIELDS = ("n", "key", "id", "clip", "meeting_date", "index", "role", "unit_vote_id", "state",
                  "method", "item_ids", "printed_numbers", "evidence", "reason", "candidates", "neighbours",
                  "existing")

WHICH_ITEM = "which item"
ITEM_TEXT = 300            # characters of an item's text the sheet prints
WORDS_MAX = 3000           # over this many characters, the unit's words are printed at both ends
WORDS_END = 1500           # so many characters at each end
CONSENT_BEFORE = 600       # the consent block's row: so many characters before its tally
MOTION_FALLBACK = 600      # with no motion read, the last so many characters of the vote's own passage
QUOTE_MAX = 200
INDENT = "    "

RULING_METHOD = "ruling"           # vote_agenda_items.match_method of a link an approved ruling wrote
RULING_REASON = "ruling"           # deactivated_reason of a link a ruling replaced
UNDO_REASON = "ruling_undo"        # deactivated_reason of a ruling's link the operator undid
MIGRATION = "055_ruling_reasons"
DEACTIVATED_CONSTRAINT = "vote_agenda_items_deactivated_reason_check"

CONVENTIONS = Path(__file__).resolve().parents[3] / "docs" / "research" / "2027-01-01-vote-links-finish" / "conventions.txt"
RULINGS_DIR = Path("docs") / "runbooks" / "birmingham-vote-rulings"

LEFT_ALONE_LINKED = "left alone: has an active link"
REFUSED_TWIN = "refused: twin clip"
WOULD_LINK = "would link"
WOULD_MARK = "would mark"
LINKED = "linked"
MARKED = "marked"
CONSENT_ITEM = "consent_item"      # the kind of a line that answers yes or no about one item of a consent vote
YES_NO = ("yes", "no")
CONFIRMED = "confirmed"            # a consent-item line the database already agrees with: nothing to write
WOULD_HIDE = "would hide"          # a consent-item `no` whose vote has an active link to the item that is not manual
HIDDEN = "hidden"
LEFT_ALONE_MANUAL = "left alone: manual link"

# Why `write_rulings_file` lists a vote whose ruling contradicts one of its links instead of naming the
# link on its line; a vote is listed once, under the first that applies.
NOT_NAMED = {
    "by_hand": "A contradicted link was made by hand, and no program changes one (decision `0008`)",
    "unsure": "A reader was unsure of the ruling",
    "consent_vote": "The vote is the consent agenda's own, which carries many items where the line names one",
    "some_agree": "Another of the vote's links agrees with the ruling (a motion may take up two items together, and a "
                  "reader answers one number, so the others are not shown wrong)",
    "not_placed": "The apply would not place the line (its vote or item is not found on this database, or its meeting is one "
                  "of the twins of `D263`), so no link was compared",
}

CLIP = r"[A-Za-z0-9][A-Za-z0-9_.-]*"
_KEY_RE = re.compile(r"^(%s)/(\d+)/([0-9a-f]{8})$" % CLIP)
_HEAD_RE = re.compile(r"^- vote (%s/\d+/[0-9a-f]{8})(?: id (\d+))? \| " % CLIP)
_ITEM_LINE_RE = re.compile(
    r"^- vote (?P<key>%s/\d+/[0-9a-f]{8})(?: id (?P<id>\d+))? \| item (?P<item>\S+) \| (?P<role>[a-z_]+) \| "
    r"minutes \"(?P<minutes>.*?)\" \| agenda \"(?P<agenda>.*?)\" \| (?P<note>.*)$" % CLIP)
_NONE_LINE_RE = re.compile(
    r"^- vote (?P<key>%s/\d+/[0-9a-f]{8})(?: id (?P<id>\d+))? \| none \| (?P<reason>[a-z_]+) \| (?P<role>[a-z_]+) \| "
    r"minutes \"(?P<minutes>.*?)\" \| (?P<note>.*)$" % CLIP)
_CONSENT_LINE_RE = re.compile(
    r"^- vote (?P<key>%s/\d+/[0-9a-f]{8})(?: id (?P<id>\d+))? \| consent item (?P<item>\S+) \| (?P<answer>yes|no) \| "
    r"(?P<role>[a-z_]+) \| minutes \"(?P<minutes>.*?)\" \| agenda \"(?P<agenda>.*?)\" \| (?P<note>.*)$" % CLIP)
_REPLACES_RE = re.compile(r"^replaces link (\d+(?:,\s*\d+)*)\b")
_UNSURE_RE = re.compile(r"\bunsure\b", re.IGNORECASE)
_SPACE_RE = re.compile(r"\s+")
_DIGITS_RE = re.compile(r"^\d+$")
_SHA256_RE = re.compile(r"[0-9a-f]{64}")


def _flat(text: str | None) -> str:
    return _SPACE_RE.sub(" ", text or "").strip()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def vote_key(clip: str, index: int, raw_text: str | None) -> str:
    """`<clip>/<index>/<hex8>`: the first eight hex characters of the md5 of the stored `raw_text`."""
    return f"{clip}/{index}/{hashlib.md5((raw_text or '').encode('utf-8')).hexdigest()[:8]}"


def parse_key(key: str) -> tuple[str, int, str]:
    """The clip, index and hex8 of a key; ValueError for anything else."""
    match = _KEY_RE.match(key or "")
    if match is None:
        raise ValueError(f"not a vote key (`<clip>/<index>/<hex8>`): {key!r}")
    return match.group(1), int(match.group(2)), match.group(3)


def split_of(clip: str) -> str:
    """`held` or `development`, by the arithmetic of `meeting_class` on the clip (decision `0165`)."""
    return SPLIT_OF[meeting_class(str(clip))]


# --- the queue -------------------------------------------------------------------------------------


def read_queue(path: Path) -> list[dict]:
    """The rematch's queue file: one JSON object per line, each with at least `vote_id` and `clip`.

    `vote_id` is read as an integer and `clip` as a string; `index` is an integer or None (a vote the
    rules did not reach, which `sheet_rows` lists with its reason and never shows as a row); a missing
    field of `QUEUE_FIELDS` reads as None (the list fields of `QUEUE_LISTS` as an empty list). `asks`,
    the printed number a per-item line of a `consent_differs` vote asks yes/no about, is read as a string;
    `side` is `links`, `proposal` or None. A line that is not a JSON object, lacks `vote_id` or `clip`,
    carries an `index` or `vote_id` that is not a whole number, a `side` outside the two, or is a
    `consent_differs` line without `asks`, raises ValueError naming the line. Blank lines are skipped.
    """
    lines: list[dict] = []
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            record = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}: line {number} is not JSON: {exc}") from None
        if not isinstance(record, dict):
            raise ValueError(f"{path}: line {number} is not a JSON object")
        missing = [name for name in QUEUE_REQUIRED if record.get(name) is None]
        if missing:
            raise ValueError(f"{path}: line {number} lacks {', '.join(missing)}")
        try:
            line = {name: record.get(name) for name in QUEUE_FIELDS}
            line["vote_id"] = int(record["vote_id"])
            line["index"] = None if record.get("index") is None else int(record["index"])
            line["clip"] = str(record["clip"])
        except (TypeError, ValueError):
            raise ValueError(f"{path}: line {number}: vote_id and index must be whole numbers") from None
        for name in QUEUE_LISTS:
            if line[name] is None:
                line[name] = []
        if line["asks"] is not None:
            line["asks"] = str(line["asks"]).strip() or None
        if line["side"] not in (None, *SIDES):
            raise ValueError(f"{path}: line {number}: side is links or proposal, not {line['side']!r}")
        if line["state"] == CONSENT_DIFFERS and line["asks"] is None:
            raise ValueError(f"{path}: line {number}: a consent_differs line needs asks (the printed number)")
        lines.append(line)
    return lines


# --- the meeting's rows ----------------------------------------------------------------------------


def _pair_votes(rows: Sequence[dict], text: str, parsed: list) -> dict[int, dict]:
    """The stored minutes votes of a meeting by the index of the parsed vote each one is; a vote the
    pairing does not find is left out."""
    first = votes_as_first_read(text)
    by_index: dict[int, dict] = {}
    for row in rows:
        how, place = _pair(row, parsed, first)
        if how != NOT_FOUND and place is not None and place not in by_index:
            by_index[place] = row
    return by_index


def items_of(cur, meeting_ids: Sequence[int]) -> dict[int, list[dict]]:
    """The agenda items of the meetings that are not headings, grouped by printed number, per meeting.

    Each group is `{"printed_number", "marker", "item_ids", "text", "stored"}`: the rows' ids in id order
    (the first is the row a ruling links), the first row's marker (the agenda's own label, or an empty
    string), the rows' texts (description, else title) made one line, and `stored`, each row's title and
    description as the copy has them (for `items_text`). The groups stand in the
    order of `docket.services.vote_pilot._place` (the printed number as a whole number, then the id).
    `printed_number` is the number of the title's leading marker, else the row's `item_number`; a row
    with neither is left out, since no reader can name it and no line can link it.
    """
    if not meeting_ids:
        return {}
    cur.execute(
        """SELECT id, meeting_id, item_number, title, description
             FROM agenda_items
            WHERE meeting_id = ANY(%s)
            ORDER BY id""",
        (list(meeting_ids),),
    )
    groups: dict[int, dict[str, dict]] = {}
    for row in cur.fetchall():
        row = dict(row)
        if is_heading(row):
            continue
        marker = leading_marker(row["title"])
        if marker is not None:
            number = marker.number
        else:
            number = None if row["item_number"] is None else str(row["item_number"])
        if number is None:
            continue
        group = groups.setdefault(row["meeting_id"], {}).setdefault(number, {
            "printed_number": number, "marker": marker.marker if marker is not None else "",
            "item_ids": [], "texts": [], "stored": []})
        group["item_ids"].append(row["id"])
        group["texts"].append(_flat(row["description"] or row["title"]))
        group["stored"].append({"title": row["title"], "description": row["description"]})
    out: dict[int, list[dict]] = {}
    for meeting_id, by_number in groups.items():
        ordered = sorted(by_number.values(), key=lambda g: _place({"printed_number": g["printed_number"],
                                                                   "item_id": g["item_ids"][0]}))
        for group in ordered:
            group["text"] = " ".join(text for text in group.pop("texts") if text)
        out[meeting_id] = ordered
    return out


def _meetings_of(cur, city_id: int, year: int | None, clips: Sequence[str] | None) -> list[dict]:
    """The city's meetings with a digit clip, of `year`, or of any year when `year` is None (a named
    sheet, whose meetings are the clips given); `clips` narrows either."""
    if year is None and not clips:
        return []
    cur.execute(
        """SELECT m.id, m.external_id AS clip, m.meeting_date, m.minutes_url
             FROM meetings m
            WHERE m.municipality_id = %s
              AND m.external_id ~ '^[0-9]+$'
              AND (%s::int IS NULL OR EXTRACT(YEAR FROM m.meeting_date) = %s)
            ORDER BY m.meeting_date, m.external_id::int""",
        (city_id, year, year),
    )
    meetings = [dict(row) for row in cur.fetchall()]
    if clips is not None:
        wanted = {str(clip) for clip in clips}
        meetings = [m for m in meetings if m["clip"] in wanted]
    return meetings


def _minutes_votes(cur, meeting_ids: Sequence[int]) -> dict[int, list[dict]]:
    if not meeting_ids:
        return {}
    cur.execute(
        """SELECT id, meeting_id, external_id, raw_text, no_item_reason
             FROM votes
            WHERE meeting_id = ANY(%s) AND source = 'minutes_text' AND minutes_reader IS NULL
            ORDER BY id""",
        (list(meeting_ids),),
    )
    out: dict[int, list[dict]] = {}
    for row in cur.fetchall():
        out.setdefault(row["meeting_id"], []).append(dict(row))
    return out


def _minutes_text(cache: Path, clip: str) -> str | None:
    path = Path(cache) / "minutes" / f"minutes-{clip}.txt"
    if not path.is_file():
        return None
    return path.read_bytes().decode("utf-8")


def _words_of(text: str, parsed: list, passages: list, index: int) -> tuple[int, str, str | None]:
    """The offset and the words the sheet shows for the vote at `index`, and the motion line's words or None."""
    passage = passages[index]
    if passage.role == "consent_block":
        vote = parsed[index]
        start = max(0, vote.tally_start - CONSENT_BEFORE)
        return start, text[start:passage.declared_end], None
    unit = passage.unit if passage.unit >= 0 else index
    shown = passages[unit]
    if unit == index:
        return shown.start, shown.text, None
    motion = passage.motion_text
    if motion is None:
        motion = passage.text[-MOTION_FALLBACK:]
    return shown.start, shown.text, motion


def format_words(words: str) -> list[str]:
    """The words as the sheet prints them: every line indented, and over `WORDS_MAX` characters the
    first and the last `WORDS_END` with `[... N characters ...]` between."""
    if len(words) > WORDS_MAX:
        left_out = len(words) - 2 * WORDS_END
        parts = (words[:WORDS_END], f"[... {left_out} characters ...]", words[-WORDS_END:])
    else:
        parts = (words,)
    lines: list[str] = []
    for part in parts:
        lines.extend(INDENT + line for line in part.split("\n"))
    return lines


def sheet_rows(slug: str, year: int | str, split: str, *, queue: Path | None, whole: bool, cache: Path,
               clips: Sequence[str] | None = None) -> dict:
    """The rows of a year's blind sheet and what was left out, read from the database and the cache.

    With `queue`, the rows are the queue's votes whose clip is of `split` (a vote of the other split
    is counted under `other split`); with `whole`, every stored minutes vote of every meeting of the
    year and split that has a cached minutes text. `clips` narrows either to the clips named. Exactly
    one of `queue` and `whole` is given. `year` is a four-digit year, or the name of a sheet built
    from a file of queue lines of any years (`consent-sample`), whose meetings are the lines' clips;
    a named sheet is never built whole.

    A queue line whose `index` is None (a vote the rules did not reach) is not a row: it is listed in
    `listed` with the line's state and reason. A per-item line of a `consent_differs` vote is a row
    whose `asks` is the line's printed number (the sheet prints `Asks: item <N>`), with the vote's own
    words, one row per line; every other line is a `which item` row (`asks` None).

    Returns `{"meetings", "skipped", "rows", "items", "listed"}`. `meetings` is one `{"id", "clip",
    "meeting_date", "minutes_url"}` per meeting with a row, in date then clip order; `rows` one
    `{"n", "key", "vote_id", "clip", "meeting_date", "index", "asks", "tally", "offset", "words",
    "motion", "state", "method", "item", "side"}` per row, numbered from 1 in the order printed
    (meeting, then index, then the queue's order); `items` the groups of `items_of` per meeting id;
    `listed` one `{"vote_id", "clip", "meeting_date", "state", "reason"}` per index-None line of the
    split; `skipped` counts, by reason, the votes or meetings left out (`other split`, `no cached
    minutes`, `not found in the minutes`, `index differs from the queue`, `no meeting`, `not a vote of
    the meeting`). One transaction, declared read-only. Raises ValueError for an unknown city, a split
    outside `SPLITS`, neither or both of `queue` and `whole`, or a named year with `whole`.
    """
    if split not in SPLITS:
        raise ValueError(f"split must be one of {', '.join(SPLITS)}: {split!r}")
    if bool(queue) == bool(whole):
        raise ValueError("give a queue file or --whole, not both and not neither")
    named = not isinstance(year, int)
    if named and whole:
        raise ValueError(f"a whole sheet needs a four-digit year, not the name {year!r}; a named sheet is built "
                         "from a file of queue lines")
    wanted = None if clips is None else {str(clip) for clip in clips}
    queued: dict[str, list[dict]] = {}
    skipped: dict[str, int] = {}
    listed: list[dict] = []

    def skip(reason: str, n: int = 1) -> None:
        skipped[reason] = skipped.get(reason, 0) + n

    if queue is not None:
        for line in read_queue(queue):
            if wanted is not None and line["clip"] not in wanted:
                continue
            if split_of(line["clip"]) != split:
                skip("other split")
                continue
            if line["index"] is None:
                listed.append({"vote_id": line["vote_id"], "clip": line["clip"], "meeting_date": line["meeting_date"],
                               "state": line["state"], "reason": line["reason"]})
                continue
            queued.setdefault(line["clip"], []).append(line)

    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        found = _meetings_of(cur, city_id, None if named else year, sorted(queued) if named else clips)
        meetings = [m for m in found if split_of(m["clip"]) == split]
        if queue is not None:
            known = {m["clip"] for m in meetings}
            for clip in queued:
                if clip not in known:
                    skip("no meeting", len(queued[clip]))
            meetings = [m for m in meetings if m["clip"] in queued]
        votes = _minutes_votes(cur, [m["id"] for m in meetings])
        items = items_of(cur, [m["id"] for m in meetings])

    rows: list[dict] = []
    with_rows: list[dict] = []
    for meeting in meetings:
        clip = meeting["clip"]
        text = _minutes_text(cache, clip)
        if text is None:
            skip("no cached minutes", len(queued.get(clip, [])) if queue is not None else 1)
            continue
        parsed = parse_minutes(text).votes
        passages = read_passages(text)
        by_index = _pair_votes(votes.get(meeting["id"], []), text, parsed)
        by_id = {row["id"]: index for index, row in by_index.items()}
        if queue is not None:
            picked: list[tuple[int, dict, dict]] = []
            for order, line in enumerate(queued.get(clip, [])):
                index = by_id.get(line["vote_id"])
                if index is None:
                    skip("not a vote of the meeting" if line["vote_id"] not in
                         {row["id"] for row in votes.get(meeting["id"], [])} else "not found in the minutes")
                    continue
                if index != line["index"]:
                    skip("index differs from the queue")
                    continue
                picked.append((index, order, by_index[index], line))
        else:
            stored = votes.get(meeting["id"], [])
            if len(stored) > len(by_index):
                skip("not found in the minutes", len(stored) - len(by_index))
            picked = [(index, 0, by_index[index], {}) for index in sorted(by_index)]
        picked.sort(key=lambda item: item[:2])
        if not picked:
            continue
        with_rows.append(meeting)
        for index, _order, vote, line in picked:
            offset, words, motion = _words_of(text, parsed, passages, index)
            tally = parsed[index]
            rows.append({
                "n": len(rows) + 1,
                "key": vote_key(clip, index, vote["raw_text"]),
                "vote_id": vote["id"],
                "clip": clip,
                "meeting_date": meeting["meeting_date"].isoformat(),
                "index": index,
                "asks": line.get("asks") if line.get("state") == CONSENT_DIFFERS else None,
                "tally": _flat(text[tally.tally_start:tally.block_end]),
                "offset": offset,
                "words": words,
                "motion": motion,
                "state": line.get("state") or "",
                "method": line.get("method") or "",
                "item": ",".join(str(n) for n in (line.get("printed_numbers") or [])),
                "side": line.get("side") or "",
            })
    return {"meetings": with_rows, "skipped": skipped, "rows": rows,
            "items": {m["id"]: items.get(m["id"], []) for m in with_rows}, "listed": listed}


def sheet_text(year: int | str, split: str, planned: dict, *, conventions: Path = CONVENTIONS) -> str:
    """The blind sheet, in the format `aids/common.py` fixes. Nothing of `HIDDEN_FROM_READER` is printed:
    a row's `Asks:` line is `which item`, or `item <N>` for a per-item row of a `consent_differs` vote."""
    rows, meetings = planned["rows"], planned["meetings"]
    digest = _sha256(conventions) if Path(conventions).is_file() else "unknown"
    lines = [f"# Blind sheet {year} {split}: {len(rows)} rows of {len(meetings)} meetings; built {_now()} "
             f"by scripts/vote_rulings.py sheet; conventions sha256 {digest}", ""]
    by_clip: dict[str, list[dict]] = {}
    for row in rows:
        by_clip.setdefault(row["clip"], []).append(row)
    for meeting in meetings:
        clip = meeting["clip"]
        lines += [f"## Clip {clip} ({meeting['meeting_date'].isoformat()})", ""]
        for row in by_clip.get(clip, []):
            lines += [
                f"### Row {row['n']}",
                f"Key: {row['key']}",
                f"Its tally is index {row['index']}: {row['tally']}",
                f"Asks: {WHICH_ITEM if row['asks'] is None else 'item ' + row['asks']}",
                f"Unit words (offset {row['offset']}, {len(row['words'])} characters):",
                *format_words(row["words"]),
            ]
            if row["motion"] is not None:
                lines += ["Motion:", *format_words(row["motion"])]
            lines.append("")
        groups = planned["items"].get(meeting["id"], [])
        if groups:
            lines.append(f"### Items of clip {clip}")
            for group in groups:
                lines.append(f"- {group['printed_number']} ({_flat(group['marker'])}): {group['text'][:ITEM_TEXT]}")
            lines.append("")
    return "\n".join(lines)


def table_text(planned: dict) -> str:
    """The keyed table beside the sheet: `TABLE_COLUMNS`, tab-separated, one line per row; `asks` is the
    printed number of a per-item row and empty for a `which item` row, `side` the queue line's or empty."""
    lines = ["\t".join(TABLE_COLUMNS)]
    for row in planned["rows"]:
        lines.append("\t".join(str(value) for value in (
            row["n"], row["key"], row["vote_id"], row["clip"], row["meeting_date"], row["index"],
            row["asks"] or "", row["state"], row["method"], row["item"], row.get("side") or "")))
    return "\n".join(lines) + "\n"


def listed_text(planned: dict) -> str:
    """The listed-with-a-reason file beside the sheet: `LISTED_COLUMNS`, tab-separated, one line per queue
    line whose `index` is None (a vote the rules did not reach: no row, no key)."""
    lines = ["\t".join(LISTED_COLUMNS)]
    for entry in planned.get("listed", []):
        lines.append("\t".join("" if entry.get(name) is None else str(entry[name]) for name in LISTED_COLUMNS))
    return "\n".join(lines) + "\n"


def sheet_paths(run: Path, year: int | str, split: str) -> tuple[Path, Path]:
    return (Path(run) / "sheets" / f"{year}-{split}.md", Path(run) / "sheets" / f"{year}-{split}-rows.tsv")


def listed_path(run: Path, year: int | str, split: str) -> Path:
    return Path(run) / "sheets" / f"{year}-{split}-listed.tsv"


def build_sheet(run: Path, year: int | str, split: str, *, queue: Path | None, whole: bool, cache: Path,
                slug: str = "birmingham", clips: Sequence[str] | None = None,
                conventions: Path = CONVENTIONS) -> tuple[Path, Path]:
    """Write `RUN/sheets/<year>-<split>.md` and `RUN/sheets/<year>-<split>-rows.tsv`; return the two paths.

    `sheet_rows` reads the rows; `sheet_text` and `table_text` are the two files' contents. Both files
    are written over. With `queue`, `RUN/sheets/<year>-<split>-listed.tsv` (`listed_text`) is written
    beside them too; a whole sheet lists nothing and writes none. `cache` is the run's cache directory
    (`minutes/minutes-<clip>.txt` under it); for every meeting of the sheet the stored items' file
    `agendas-from-items/<clip>.txt` is written under it too (`write_items_texts`).
    """
    planned = sheet_rows(slug, year, split, queue=queue, whole=whole, cache=cache, clips=clips)
    sheet, table = sheet_paths(run, year, split)
    sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.write_text(sheet_text(year, split, planned, conventions=conventions), encoding="utf-8")
    table.write_text(table_text(planned), encoding="utf-8")
    if queue is not None:
        listed_path(run, year, split).write_text(listed_text(planned), encoding="utf-8")
    write_items_texts(cache, planned)
    return sheet, table


# --- the stored items beside the agendas (M5, tooling) ---------------------------------------------


def items_texts_dir(cache: Path) -> Path:
    return Path(cache) / ITEMS_TEXTS


def items_texts_path(cache: Path, clip: str) -> Path:
    """`RUN/cache/agendas-from-items/<clip>.txt`: the meeting's stored items, which the aids search after the
    agenda's text and accept a quotation from (conventions, item 9)."""
    return items_texts_dir(cache) / f"{clip}.txt"


def items_text(groups: Sequence[dict]) -> str:
    """The stored items of one meeting as a text a reader may search and quote: one block per printed number
    of the groups the items section prints (`items_of`), `ITEM <N>` then each stored row's title and
    description as the copy has them (ends trimmed, inner line ends kept), blocks a blank line apart, and no
    head line, so that nothing in the file but the city's words can be quoted. For an item whose words are
    not in the agenda's text: an addendum row the video player listed (`D278` (a)), or a meeting with no
    cached agenda (39 clips have no agenda link). Empty for a meeting with no stored item."""
    blocks: list[str] = []
    for group in groups:
        lines = [f"ITEM {group['printed_number']}"]
        for row in group.get("stored", []):
            for text in (row.get("title"), row.get("description")):
                if text and text.strip():
                    lines.append(text.strip())
        blocks.append("\n".join(lines) + "\n")
    return "\n".join(blocks)


def write_items_texts(cache: Path, planned: dict) -> list[Path]:
    """Write `items_texts_path` for every meeting of `planned` (`sheet_rows`' result, or any `{"meetings",
    "items"}` of the same shape), each written over; return the paths."""
    paths: list[Path] = []
    for meeting in planned["meetings"]:
        path = items_texts_path(cache, meeting["clip"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(items_text(planned["items"].get(meeting["id"], [])), encoding="utf-8")
        paths.append(path)
    return paths


def _table_clips(path: Path) -> list[str]:
    """The distinct clips of a keyed table in its order, from its `clip` column alone; no other cell is used."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ValueError(f"{path}: empty")
    header = lines[0].split("\t")
    if "clip" not in header:
        raise ValueError(f"{path}: no column clip")
    at = header.index("clip")
    clips: list[str] = []
    for line in lines[1:]:
        cells = line.split("\t")
        if len(cells) > at and cells[at] and cells[at] not in clips:
            clips.append(cells[at])
    return clips


def items_texts_for_sheet(run: Path, year: int | str, split: str, *, slug: str = "birmingham",
                          cache: Path | None = None) -> dict:
    """Write the stored items' files for the meetings of an existing sheet without touching the sheet or the
    table beside it: the clips are read from the table's `clip` column (`_table_clips`), the meetings and
    their items from the database in one transaction declared read-only. Returns `{"directory", "clips",
    "written", "no_meeting"}`, the last the clips of the table with no meeting on this database, which get
    no file."""
    run = Path(run)
    cache = Path(cache) if cache is not None else run / "cache"
    clips = _table_clips(sheet_paths(run, year, split)[1])
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        meetings = _meetings_of(cur, city_id, None, clips)
        items = items_of(cur, [m["id"] for m in meetings])
    written = write_items_texts(cache, {"meetings": meetings, "items": items})
    found = {m["clip"] for m in meetings}
    return {"directory": items_texts_dir(cache), "clips": len(clips), "written": written,
            "no_meeting": [clip for clip in clips if clip not in found]}


# --- the reader batches ----------------------------------------------------------------------------


def reader_batches(rows: Sequence[tuple[int, str]], *, limit: int = BATCH_LIMIT) -> list[list[int]]:
    """The rows (`n`, clip) of a sheet, in its order, cut into batches of at most `limit` rows, a meeting's
    rows never split between two batches; a meeting alone with more rows than the limit is a batch of its
    own, over the limit. Returns the batches' row numbers."""
    meetings: list[list[int]] = []
    last_clip = None
    for n, clip in rows:
        if meetings and clip == last_clip:
            meetings[-1].append(n)
        else:
            meetings.append([n])
            last_clip = clip
    batches: list[list[int]] = []
    for group in meetings:
        if batches and len(batches[-1]) + len(group) <= limit:
            batches[-1].extend(group)
        else:
            batches.append(list(group))
    return batches


def row_ranges(numbers: Sequence[int]) -> str:
    """The numbers as the aids' `--rows` takes them: `1-3,5,9-10`."""
    parts: list[str] = []
    start = prev = None
    for n in list(numbers) + [None]:
        if start is not None and n is not None and n == prev + 1:
            prev = n
            continue
        if start is not None:
            parts.append(str(start) if start == prev else f"{start}-{prev}")
        start = prev = n
    return ",".join(parts)


def write_batches(run: Path, out: Path | None = None, *, limit: int = BATCH_LIMIT) -> dict:
    """Write the reader batches of every sheet under `RUN/sheets` to `out` (`RUN/readings/batches.tsv`):
    `BATCH_COLUMNS`, one line per batch, the sheet's name (`2023-development`), its split, the batch's
    name (`2023-dev-1`, `2023-held-1`, `consent-sample-dev-1`) and its rows as a range list. The rows
    and their meetings are read from each keyed table's `n` and `clip` columns; no other cell is used or
    printed. Returns `{"path", "sheets": {name: {"rows", "batches"}}, "over_limit": [(batch, rows)]}`."""
    out = Path(out) if out is not None else Path(run) / "readings" / "batches.tsv"
    lines = ["\t".join(BATCH_COLUMNS)]
    sheets: dict[str, dict] = {}
    over: list[tuple[str, int]] = []
    for table in sorted((Path(run) / "sheets").glob("*-rows.tsv")):
        name = table.name[:-len("-rows.tsv")]
        split = name.rsplit("-", 1)[-1]
        if split not in SPLITS:
            continue
        prefix = name[:-len(split)] + ("dev" if split == "development" else split)
        rows = [(n, row["clip"]) for n, row in sorted(read_table(table).items())]
        batches = reader_batches(rows, limit=limit)
        for k, batch in enumerate(batches, 1):
            lines.append("\t".join((name, split, f"{prefix}-{k}", row_ranges(batch))))
            if len(batch) > limit:
                over.append((f"{prefix}-{k}", len(batch)))
        sheets[name] = {"rows": len(rows), "batches": len(batches)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"path": out, "sheets": sheets, "over_limit": over}


# --- the designers' listing ------------------------------------------------------------------------


def read_table(path: Path) -> dict[int, dict]:
    """The keyed table by `n`, every column a string."""
    rows: dict[int, dict] = {}
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ValueError(f"{path}: empty")
    header = lines[0].split("\t")
    for name in TABLE_COLUMNS[:7]:
        if name not in header:
            raise ValueError(f"{path}: no column {name}")
    for line in lines[1:]:
        if not line.strip():
            continue
        cells = line.split("\t")
        row = {name: (cells[i] if i < len(cells) else "") for i, name in enumerate(header)}
        rows[int(row["n"])] = row
    return rows


def write_listing(run: Path, year: int, queue: Path, out: Path | None = None) -> dict:
    """The designers' file: the queue's lines of development meetings with the sheet's row number and
    key, one JSON object per line (`LISTING_FIELDS`). Held clips are left out and counted. Reads the
    keyed table of the development sheet, so the sheet is built first. Returns `{"path", "rows",
    "held_left_out", "not_in_sheet"}`."""
    table = read_table(sheet_paths(run, year, "development")[1])
    by_vote = {int(row["id"]): row for row in table.values() if row["id"].isdigit()}
    out = Path(out) if out is not None else Path(run) / "listing" / f"{year}-development.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    held = missing = 0
    written = 0
    with out.open("w", encoding="utf-8") as handle:
        for line in read_queue(queue):
            if split_of(line["clip"]) != "development":
                held += 1
                continue
            row = by_vote.get(line["vote_id"])
            if row is None:
                missing += 1
                continue
            record = {"n": int(row["n"]), "key": row["key"], "id": line["vote_id"], "clip": line["clip"],
                      "meeting_date": row["meeting_date"], "index": line["index"]}
            record.update({name: line.get(name) for name in LISTING_FIELDS if name not in record})
            handle.write(json.dumps(record) + "\n")
            written += 1
    return {"path": out, "rows": written, "held_left_out": held, "not_in_sheet": missing}


# --- the merge -------------------------------------------------------------------------------------


def _read_readings(paths: Iterable[Path], name: str) -> dict[int, dict]:
    read: dict[int, dict] = {}
    for path in paths:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
        if not lines:
            continue
        header = lines[0].split("\t")
        if tuple(header) != READING_COLUMNS:
            raise ValueError(f"{path}: the header is not {' '.join(READING_COLUMNS)}")
        for line in lines[1:]:
            if not line.strip():
                continue
            cells = line.split("\t")
            row = {column: (cells[i] if i < len(cells) else "") for i, column in enumerate(READING_COLUMNS)}
            n = int(row["n"])
            if n in read and read[n]["_path"] != str(path):
                raise ValueError(f"row {n} is read in two files of {name}: {read[n]['_path']} and {path}")
            row["_path"] = str(path)
            read[n] = row    # within one file, a later reading of a row replaces the earlier
        for n, row in read.items():
            if not row["answer"].strip():
                raise ValueError(f"row {n} of {name} has no answer")
            if row["role"] not in ROLES:
                raise ValueError(f"row {n} of {name} has the role {row['role']!r}, not one of the nine")
    return read


def _said(answer: str) -> str:
    answer = answer.strip()
    return "none" if answer.lower() == "none" else answer


def merge_readings(a: list[Path], b: list[Path], c: list[Path], out: Path, *, table: Path | None = None) -> dict:
    """One table from reader A's and reader B's files and reader C's readings of the rows they differ on.

    The rows are those A or B read. A row both read must be the same row in both (`key`, `clip`,
    `index`); a row of C must be one that differs, the same row as in the file that holds it. A row is
    agreed when both answers are the same printed number or both `none`; a row only one of the two
    read differs, the missing side's answer and role empty (M5, tooling: two readers may leave
    different rows unwritten, a reader stopped short or a reading set aside; `merge` takes only the
    files named). An agreed row takes A's answer, role, quotations and the notes of both (`<A's> |
    <B's>` where both wrote one and they differ; where the roles differ the note says so); a differing
    row takes C's answer, role and quotations, and its note is `readers differed: A <a>, B <b>` (`(no
    reading)` for a side that did not read it), then `; ` and C's note. `unsure` is set when the word
    stands in any reader's note of the row. `id` is filled from `table` (the keyed table) where it has
    one. The output, `MERGED_COLUMNS` tab-separated, is written only when every differing row has a C
    reading; otherwise nothing is written and `unsettled` names the rows.

    Returns `{"rows", "same", "differed", "unsure", "unsettled", "third": {"with_a", "with_b",
    "with_neither"}, "path"}`. Raises ValueError for the faults above.
    """
    read_a, read_b, read_c = _read_readings(a, "A"), _read_readings(b, "B"), _read_readings(c, "C")
    rows_read = sorted(set(read_a) | set(read_b))
    same_row = ("key", "clip", "index")
    for n in rows_read:
        if n in read_a and n in read_b and any(read_a[n][column] != read_b[n][column] for column in same_row):
            raise ValueError(f"row {n} is not the same row in A and in B")
    differ = [n for n in rows_read
              if n not in read_a or n not in read_b or _said(read_a[n]["answer"]) != _said(read_b[n]["answer"])]
    for n in sorted(read_c):
        if n not in differ:
            raise ValueError(f"row {n} of C: A and B do not differ on it")
        held_by, name = (read_a[n], "A") if n in read_a else (read_b[n], "B")
        if any(held_by[column] != read_c[n][column] for column in same_row):
            raise ValueError(f"row {n} is not the same row in {name} and in C")
    ids: dict[int, str] = {}
    if table is not None:
        for n, row in read_table(table).items():
            first = read_a.get(n) or read_b.get(n)
            if first is not None and row["key"] != first["key"]:
                raise ValueError(f"row {n} of the table is not the row the readings name")
            ids[n] = row["id"]

    third = {"with_a": 0, "with_b": 0, "with_neither": 0}
    merged: list[dict] = []
    unsure = 0
    for n in rows_read:
        own_a, own_b, own_c = read_a.get(n), read_b.get(n), read_c.get(n)
        first = own_a if own_a is not None else own_b
        row = {column: first[column] for column in READING_COLUMNS}
        row["id"] = ids.get(n, "")
        notes = [_flat(own_a["note"]) if own_a else "", _flat(own_b["note"]) if own_b else ""]
        row.update(differs="no", a=_said(own_a["answer"]) if own_a else "", b=_said(own_b["answer"]) if own_b else "",
                   c="", a_role=own_a["role"] if own_a else "", b_role=own_b["role"] if own_b else "", c_role="")
        if n in differ:
            if own_c is None:
                continue
            row.update(answer=_said(own_c["answer"]), role=own_c["role"], minutes_quote=own_c["minutes_quote"],
                       agenda_quote=own_c["agenda_quote"], differs="yes", c=_said(own_c["answer"]),
                       c_role=own_c["role"])
            said = _said(own_c["answer"])
            third["with_a" if own_a and said == row["a"] else "with_b" if own_b and said == row["b"]
                  else "with_neither"] += 1
            note = f"readers differed: A {row['a'] or '(no reading)'}, B {row['b'] or '(no reading)'}"
            if _flat(own_c["note"]):
                note += "; " + _flat(own_c["note"])
            notes.append(_flat(own_c["note"]))
        else:
            row["answer"] = _said(own_a["answer"])
            kept = [notes[0]] if notes[0] == notes[1] and notes[0] else [note for note in notes[:2] if note]
            if own_a["role"] != own_b["role"]:
                kept.append(f"roles differed: A {own_a['role']}, B {own_b['role']}")
            note = " | ".join(kept)
        row["note"] = note
        row["unsure"] = "yes" if any(_UNSURE_RE.search(note or "") for note in notes) else "no"
        unsure += row["unsure"] == "yes"
        merged.append(row)
    unsettled = [n for n in differ if n not in read_c]
    result = {"rows": len(rows_read), "same": len(rows_read) - len(differ), "differed": len(differ), "unsure": unsure,
              "unsettled": unsettled, "third": third, "path": None}
    if unsettled:
        return result
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = ["\t".join(MERGED_COLUMNS)]
    for row in merged:
        lines.append("\t".join(_flat(str(row[column])) for column in MERGED_COLUMNS))
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    result["path"] = out
    return result


def read_merged(path: Path) -> list[dict]:
    """The merged table's rows, every column a string, in file order."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if not lines:
        raise ValueError(f"{path}: empty")
    header = lines[0].split("\t")
    for name in MERGED_COLUMNS:
        if name not in header:
            raise ValueError(f"{path}: no column {name}")
    rows = []
    for line in lines[1:]:
        if line.strip():
            cells = line.split("\t")
            rows.append({name: (cells[i] if i < len(cells) else "") for i, name in enumerate(header)})
    return rows


# --- the rulings file ------------------------------------------------------------------------------


def _quoted(text: str) -> str:
    return _flat(text).replace("\t", " ")


def ruling_line(row: dict) -> str:
    """One merged row as a rulings line, in the form the answer takes: `none`; `consent item <N>` for a
    `yes` or `no` answer, N the row's `asks` (the printed number the row asked about, which the keyed table
    gives and the merged table does not), the row's `side`, when given, ending the note as `(side: links)`;
    else `item <N>`. The links the row `replaces`, when given, stand in front of the note. Raises ValueError
    for a `yes`/`no` row with no `asks`."""
    head = f"- vote {row['key']}" + (f" id {row['id']}" if str(row.get('id') or '').strip() else "")
    note = _flat(row.get("note")) or "(no note)"
    if row.get("replaces"):
        note = f"replaces link {', '.join(map(str, row['replaces']))}; {note}"
    minutes = _quoted(row["minutes_quote"])
    said = _said(row["answer"])
    if said == "none":
        reason = "procedural" if row["role"] == "procedural" else "off_agenda"
        agenda = _quoted(row.get("agenda_quote", ""))
        if agenda and agenda.lower() != "none":
            note += f' (agenda: "{agenda}")'
        return f'{head} | none | {reason} | {row["role"]} | minutes "{minutes}" | {note}'
    if said.lower() in YES_NO:
        asks = str(row.get("asks") or "").strip()
        if not asks:
            raise ValueError(f"row {row.get('n', '?')} ({row['key']}) answers {said.lower()} about one item and nothing "
                             "says which: the keyed table's `asks` is empty")
        side = str(row.get("side") or "").strip()
        if side:
            note += f" (side: {side})"
        return (f'{head} | consent item {asks} | {said.lower()} | {row["role"]} | minutes "{minutes}" | '
                f'agenda "{_quoted(row["agenda_quote"])}" | {note}')
    return (f'{head} | item {said} | {row["role"]} | minutes "{minutes}" | '
            f'agenda "{_quoted(row["agenda_quote"])}" | {note}')


def table_beside(merged: Path) -> Path | None:
    """The keyed table of the sheet whose readings a merged table holds, by the run directory's layout:
    `RUN/readings/<year>/<split>/<file>` names `RUN/sheets/<year>-<split>-rows.tsv` (the path, whether or
    not the file exists). None when the merged table does not lie in that layout."""
    parents = Path(merged).parents
    if len(parents) < 4:
        return None
    split, year, readings = parents[0].name, parents[1].name, parents[2].name
    if readings != "readings" or split not in SPLITS or not _BATCH_NAME_RE.fullmatch(year):
        return None
    return sheet_paths(parents[3], year, split)[1]


def _read_under(conventions_sha256: Sequence[str] | None) -> str:
    """The head's words after the conventions file's path, for the hashes given (`write_rulings_file`)."""
    if not conventions_sha256:
        live = _sha256(CONVENTIONS) if CONVENTIONS.is_file() else "unknown"
        return f"(sha256 `{live}`, as the file stands when this file was written)"
    for digest in conventions_sha256:
        if not _SHA256_RE.fullmatch(digest):
            raise ValueError(f"the conventions sha256 {digest!r} is not a full digest (64 lower-case hex digits)")
    named = "at sha256 " + ", ".join(f"`{digest}`" for digest in conventions_sha256)
    if len(conventions_sha256) > 1:
        named += " (the batches were read under the text in force when each began)"
    return named


def _name_replaced_links(slug: str, rows: Sequence[dict], cache: Path) -> dict:
    """Give each of the merged rows whose ruling contradicts every active link of its vote those links, as
    `row["replaces"]` (the links' agenda item ids, in the links' order); return `{"replacing" (the rows named
    on), "replaced" (the links named), "not_named" ({kind of NOT_NAMED: [vote key]}), "database"}`.

    The votes, their active links and the items are read as the apply reads them (`resolve_rulings`), in a
    transaction declared read-only. A link agrees with an `item` ruling when its item is any row of the
    printed number's group; every link contradicts a `none` ruling; a `yes`/`no` row names no link. A vote
    with a contradicted link that is not named is listed under the first kind of `NOT_NAMED` that applies.
    """
    rulings = parse_rulings([ruling_line(row) for row in rows], "the merged table")
    named: dict = {"replacing": 0, "replaced": 0, "not_named": {kind: [] for kind in NOT_NAMED}}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        resolved = resolve_rulings(cur, _city_id(cur, slug), rulings, cache)
        cur.execute("SELECT current_database() AS name")
        named["database"] = cur.fetchone()["name"]
    for row, record in zip(rows, resolved, strict=True):
        kind, key = record["ruling"]["kind"], record["ruling"]["key"]
        if kind == CONSENT_ITEM:
            continue
        if record["vote_id"] is None or (kind == "item" and record["item_id"] is None):
            named["not_named"]["not_placed"].append(key)
            continue
        against = [link for link in record["links"] if link["agenda_item_id"] not in record["item_ids"]]
        if not against:
            continue
        if any(link["is_manual"] for link in against):
            named["not_named"]["by_hand"].append(key)
        elif row["unsure"] == "yes":
            named["not_named"]["unsure"].append(key)
        elif row["role"] == "consent_block":
            named["not_named"]["consent_vote"].append(key)
        elif len(against) < len(record["links"]):
            named["not_named"]["some_agree"].append(key)
        else:
            row["replaces"] = [link["agenda_item_id"] for link in against]
            named["replacing"] += 1
            named["replaced"] += len(against)
    return named


def _not_named_section(not_named: dict[str, list[str]]) -> list[str]:
    """The foot of a file whose replaced links are named: the votes left to the operator, by kind."""
    lines = [
        "",
        "## Links a ruling contradicts that no line names",
        "",
        "An apply of this file leaves these votes' links as they are. To replace them the operator writes "
        "`replaces link <item id>[, <item id>...]` at the head of the line's note, naming every active link of the vote, one "
        "that agrees with the ruling included (it is written again as the ruling's own); a link made by hand is changed by "
        "hand. A vote is listed once, under the first kind that applies, by its key.",
        "",
    ]
    for kind, words in NOT_NAMED.items():
        keys = not_named[kind]
        lines.append(f"- {words}: {len(keys)}" + (": " + ", ".join(f"`{key}`" for key in keys) if keys else ""))
    return lines


def write_rulings_file(merged: Path, out: Path, *, held: bool, table: Path | None = None,
                       conventions_sha256: Sequence[str] | None = None, slug: str | None = None,
                       cache: Path | None = None) -> dict:
    """Write the per-year rulings file from a merged table; return `{"path", "lines", "items", "none",
    "consent_items", "year", "sha256"}`, the hash that of the merged table.

    With `slug`, the city whose rows `DATABASE_URL` holds, each `item` or `none` line whose ruling
    contradicts every active link of its vote names those links at the head of its note (`replaces link
    <item id>[, <item id>...]`), the head says which database they were read from and when, the foot lists
    the votes whose contradicted links are not named (`_name_replaced_links`, `NOT_NAMED`), and the result
    also holds `replacing`, `replaced`, `not_named` and `database`. `cache` is the cache directory the votes
    are found by, `RUN/cache` by the run's layout when None (ValueError where the merged table does not lie
    in it). Without `slug` no database is read and no link named.

    The head says the year, the split, how the file was made (the merged table and its hash, the
    conventions and their hash), the three line forms and that the operator's approval by merging is
    what makes the lines rulings. `conventions_sha256` is the hash of the conventions the rows were read
    under, or, when they were revised between the batches, each hash in order: a reader read the file as it
    stood when the reader began, which the file at writing need not be. None names the live file's hash and
    says it is that. Every row of the merged table becomes one line, in the table's
    order. A `none` row's reason is `procedural` when its role is `procedural`, else `off_agenda`;
    its agenda quotation, when not the word `none`, goes into the note. A `yes`/`no` row (a row that
    asked about one item) is a `consent item <N>` line, N and the side from the keyed table, `table`
    or, when None, the one beside the merged table by the run's layout (`table_beside`). Raises
    ValueError when the rows' meeting dates span two years, when a `yes`/`no` row has no keyed table
    or no row in it, when the table's row names another vote, or when a hash given is not a full
    lower-case digest.
    """
    read_under = _read_under(conventions_sha256)
    rows = read_merged(merged)
    keyed: dict[int, dict] | None = None
    found = None
    for row in rows:
        answer = _said(row["answer"]).lower()
        if answer not in YES_NO:
            continue
        if keyed is None:
            found = Path(table) if table is not None else table_beside(merged)
            if found is None or not found.is_file():
                where = "none beside it by the run layout" if found is None else f"{found} is not there"
                raise ValueError(f"{merged}: row {row['n']} answers {answer} about one item and no keyed table says which item "
                                 f"({where}; give the table)")
            keyed = read_table(found)
        table_row = keyed.get(int(row["n"]))
        if table_row is None:
            raise ValueError(f"{merged}: row {row['n']} answers {answer} about one item and the keyed table {found} has no row {row['n']}")
        if table_row["key"] != row["key"]:
            raise ValueError(f"row {row['n']} of the table is not the row the readings name")
        row["asks"], row["side"] = table_row.get("asks", ""), table_row.get("side", "")
    named = None
    if slug is not None:
        beside = table_beside(merged)
        if cache is None and beside is None:
            raise ValueError(f"{merged}: no cache beside it by the run layout; give the cache")
        named = _name_replaced_links(slug, rows, Path(cache) if cache is not None else beside.parents[1] / "cache")
    years = sorted({row["meeting_date"][:4] for row in rows})
    if len(years) != 1:
        raise ValueError(f"{merged}: the rows are of {len(years)} years ({', '.join(years)}), not one")
    year = years[0]
    digest = _sha256(merged)
    which = "held meetings" if held else "development meetings"
    lines = [
        f"# Birmingham vote rulings, {year}: {which}",
        "",
        f"The rulings of the {year} votes of Birmingham's {which} that plan `birmingham-vote-rulings` reads: "
        "each vote was read blind by two independent readers of two models, and by a third where the two "
        "differed, under `docs/research/2027-01-01-vote-links-finish/conventions.txt` "
        f"{read_under}. This file was written by `scripts/vote_rulings.py file` on {_now()} from "
        f"the merged table `{Path(merged).name}` (sha256 `{digest}`), {len(rows)} rows. A line's note says "
        "`readers differed` where the third reader settled it and `unsure` where a reader was.",
        "",
        "The line forms, one Markdown list line per ruling; any line that does not begin `- vote ` is prose, "
        "and a vote is ruled on once by an `item` or `none` line and asked once about each item by consent-item "
        "lines. The key is `<clip>/<index>/<hex8>`: the clip, the vote's index among "
        "the tallies of the cached minutes, and the first eight hex characters of the md5 of its stored text; "
        "the id, where given, is the vote's id on the database the readings were made on.",
        "",
        '    - vote <key> [id <id>] | item <printed number> | <role> | minutes "<quotation>" | agenda "<quotation>" | <note>',
        '    - vote <key> [id <id>] | none | procedural|off_agenda | <role> | minutes "<quotation>" | <note>',
        '    - vote <key> [id <id>] | consent item <printed number> | yes|no | <role> | minutes "<quotation>" | agenda "<quotation>" | <note>',
        "",
        "An approved item line becomes one manual link (`is_manual` TRUE, `match_method` `ruling`) from the "
        "vote to the first row of the printed number's group of the meeting's items, with the minutes "
        "quotation as its context; an approved `none` line marks the vote in `votes.no_item_reason`. A vote "
        "with an active link is left alone unless the note begins `replaces link <item id>`. The operator's "
        "approval of this file, by merging it as it stands or by editing it first (striking a line, adding one, "
        "changing a ruling or a note), is what makes its lines rulings; until then no command that writes has "
        "read it. `scripts/vote_rulings.py apply --city birmingham --rulings <this file> --cache <cache>` "
        "applies it, as a dry run without `--yes`.",
        "",
        "A consent-item line answers whether one item's document was among the matters the vote adopted (a row "
        "that asked `item <N>`, drawn where a vote's consent links and the rules' proposal differ on the item); a "
        "vote may have several such lines, one per item asked, beside at most one `item` or `none` line, and the "
        "note ends `(side: links)` where the existing links named the item and `(side: proposal)` where the rules' "
        "proposal did. An approved `yes` whose vote has an active link to the item changes nothing (`confirmed`); "
        "a `yes` with no such link writes one manual link (`is_manual` TRUE, `match_method` `ruling`, "
        "`association_type` `consent_named`, `provisional` FALSE, `match_confidence` 1.0, the minutes quotation as "
        "its context); a `no` whose vote has an active link to the item that is not manual hides it "
        "(`deactivated_reason` `ruling`); a `no` with no such link changes nothing (`confirmed`). A manual link a "
        "`no` line names is left alone (decision `0008`).",
        "",
    ]
    if named is not None:
        lines += [
            f"The links a ruling replaces were read from the database `{named['database']}` on {_now()}. An `item` or `none` "
            "line whose ruling contradicts every active link of its vote names them all at the head of its note, `replaces "
            "link <item id>[, <item id>...]`, each link by the id of its agenda item; an approved line's links are hidden "
            "(`deactivated_reason` `ruling`), not deleted, before its own link or mark is written, and the line is refused "
            f"when they are no longer the vote's active links. {named['replacing']} lines name {named['replaced']} links. The votes "
            "whose contradicted links no line names are listed at the foot.",
            "",
        ]
    items = none = consent_items = 0
    for row in rows:
        lines.append(ruling_line(row))
        said = _said(row["answer"])
        if said == "none":
            none += 1
        elif said.lower() in YES_NO:
            consent_items += 1
        else:
            items += 1
    if named is not None:
        lines += _not_named_section(named["not_named"])
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"path": out, "lines": len(rows), "items": items, "none": none, "consent_items": consent_items,
            "year": int(year), "sha256": digest, **(named or {})}


def read_rulings(path: Path) -> list[dict]:
    """Read a rulings file: one record per `- vote ` line, in file order.

    A record is `{"line", "key", "clip", "index", "hex8", "id", "kind", "item", "answer", "reason", "role",
    "minutes_quote", "agenda_quote", "note", "replaces"}`: `kind` is `item`, `none` or `consent_item`;
    `item` the printed number (None for `none`); `answer` `yes` or `no` for a consent-item line, else None;
    `reason` one of `NO_ITEM_REASONS` (None but for `none`); `id` an int or None; `replaces` the item ids a
    note beginning `replaces link <id>[, <id>...]` names on an item or `none` line, else empty. Every line
    that begins `- vote ` must be one of the three forms with a role of the nine and, for `none`, a reason of the two;
    a vote is ruled on once by an `item` or `none` line and asked once about each item by consent-item
    lines, which may stand beside that one line; `item yes` and `item no` name no item and are refused:
    anything else raises ValueError naming the line. Other lines are prose and are ignored.
    """
    return parse_rulings(Path(path).read_text(encoding="utf-8").splitlines(), path)


def parse_rulings(lines: Iterable[str], path: Path | str) -> list[dict]:
    """`read_rulings` of lines already read; `path` is what a fault is said to be in."""
    rulings: list[dict] = []
    seen: dict[str, int] = {}
    asked: dict[tuple[str, str], int] = {}
    for number, line in enumerate(lines, 1):
        if not line.startswith("- vote "):
            continue
        for kind, pattern in ((CONSENT_ITEM, _CONSENT_LINE_RE), ("item", _ITEM_LINE_RE), ("none", _NONE_LINE_RE)):
            match = pattern.match(line)
            if match is not None:
                break
        else:
            raise ValueError(f"{path}: line {number} is not a ruling in any of the three line forms: " + line)
        found = match.groupdict()
        if found["role"] not in ROLES:
            raise ValueError(f"{path}: line {number}: the role {found['role']!r} is not one of the nine")
        if kind == "none" and found["reason"] not in NO_ITEM_REASONS:
            raise ValueError(f"{path}: line {number}: the reason {found['reason']!r} is not procedural or off_agenda")
        if kind == "item" and found["item"].lower() in YES_NO:
            raise ValueError(f"{path}: line {number}: `item {found['item']}` names no item; a row that answered yes or no "
                             "about one item is a `consent item <printed number>` line")
        clip, index, hex8 = parse_key(found["key"])
        if kind == CONSENT_ITEM:
            pair = (found["key"], found["item"])
            if pair in asked:
                raise ValueError(f"{path}: line {number} asks again about item {found['item']} of vote {found['key']}, "
                                 f"asked at line {asked[pair]}")
            asked[pair] = number
        else:
            if found["key"] in seen:
                raise ValueError(f"{path}: line {number} rules again on vote {found['key']}, ruled on at line {seen[found['key']]}")
            seen[found["key"]] = number
        note = found["note"].rstrip()
        replaces = _REPLACES_RE.match(note) if kind != CONSENT_ITEM else None
        rulings.append({
            "line": number, "key": found["key"], "clip": clip, "index": index, "hex8": hex8,
            "id": int(found["id"]) if found.get("id") else None, "kind": kind,
            "item": found.get("item") if kind != "none" else None,
            "answer": found["answer"] if kind == CONSENT_ITEM else None,
            "reason": found.get("reason") if kind == "none" else None,
            "role": found["role"], "minutes_quote": found["minutes"],
            "agenda_quote": found.get("agenda") if kind != "none" else None,
            "note": note, "replaces": [int(word) for word in replaces.group(1).split(",")] if replaces else [],
        })
    return rulings


# --- the apply -------------------------------------------------------------------------------------


_HIDE_SQL = """UPDATE vote_agenda_items vai
   SET is_active = FALSE, deactivated_reason = %s, updated_at = NOW()
 WHERE vai.id = ANY(%s) AND vai.is_active AND NOT vai.is_manual"""

_WRITTEN_OVER_SQL = """SELECT vai.* FROM vote_agenda_items vai
  JOIN unnest(%s::int[], %s::int[]) AS p(vote_id, item_id) ON vai.vote_id = p.vote_id AND vai.agenda_item_id = p.item_id
 WHERE NOT vai.is_active ORDER BY vai.id FOR UPDATE OF vai"""

_LINK_SQL = """INSERT INTO vote_agenda_items
       (vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context,
        provisional, is_manual, is_active, deactivated_reason)
SELECT r.vote_id, r.item_id, 'explicit', %s, 1.0, r.quote, FALSE, TRUE, TRUE, NULL
  FROM unnest(%s::int[], %s::int[], %s::text[]) AS r(vote_id, item_id, quote)
  JOIN votes v ON v.id = r.vote_id
 WHERE v.no_item_reason IS NULL
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items x WHERE x.vote_id = v.id AND x.is_active)
ON CONFLICT (vote_id, agenda_item_id) DO UPDATE
   SET is_active = TRUE, is_manual = TRUE, match_method = EXCLUDED.match_method,
       association_type = 'explicit', provisional = FALSE, match_confidence = 1.0,
       excerpt_context = EXCLUDED.excerpt_context, deactivated_reason = NULL, updated_at = NOW()"""

_CONSENT_LINK_SQL = """INSERT INTO vote_agenda_items
       (vote_id, agenda_item_id, association_type, match_method, match_confidence, excerpt_context,
        provisional, is_manual, is_active, deactivated_reason)
SELECT r.vote_id, r.item_id, 'consent_named', %s, 1.0, r.quote, FALSE, TRUE, TRUE, NULL
  FROM unnest(%s::int[], %s::int[], %s::text[]) AS r(vote_id, item_id, quote)
  JOIN votes v ON v.id = r.vote_id
 WHERE v.no_item_reason IS NULL
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items x
                    WHERE x.vote_id = v.id AND x.agenda_item_id = r.item_id AND x.is_active)
ON CONFLICT (vote_id, agenda_item_id) DO UPDATE
   SET is_active = TRUE, is_manual = TRUE, match_method = EXCLUDED.match_method,
       association_type = 'consent_named', provisional = FALSE, match_confidence = 1.0,
       excerpt_context = EXCLUDED.excerpt_context, deactivated_reason = NULL, updated_at = NOW()"""

_MARK_SQL = """UPDATE votes v
   SET no_item_reason = r.reason
  FROM unnest(%s::int[], %s::text[]) AS r(vote_id, reason)
 WHERE v.id = r.vote_id
   AND v.no_item_reason IS NULL
   AND v.minutes_reader IS NULL
   AND NOT EXISTS (SELECT 1 FROM vote_agenda_items x WHERE x.vote_id = v.id AND x.is_active)"""


def _constraint_admits(cur, value: str) -> bool:
    cur.execute("SELECT pg_get_constraintdef(oid) AS def FROM pg_constraint WHERE conname = %s",
                (DEACTIVATED_CONSTRAINT,))
    row = cur.fetchone()
    return row is not None and f"'{value}'" in row["def"]


def _active_links(cur, vote_ids: Sequence[int]) -> dict[int, list[dict]]:
    if not vote_ids:
        return {}
    cur.execute(
        """SELECT id, vote_id, agenda_item_id, is_manual, match_method
             FROM vote_agenda_items WHERE vote_id = ANY(%s) AND is_active ORDER BY id""",
        (list(vote_ids),),
    )
    out: dict[int, list[dict]] = {}
    for row in cur.fetchall():
        out.setdefault(row["vote_id"], []).append(dict(row))
    return out


def _hidden_pairs(cur, vote_ids: Sequence[int]) -> set[tuple[int, int]]:
    """The (vote, agenda item) pairs of the votes' links that are not active."""
    cur.execute("SELECT vote_id, agenda_item_id FROM vote_agenda_items WHERE vote_id = ANY(%s) AND NOT is_active",
                (list(vote_ids),))
    return {(row["vote_id"], row["agenda_item_id"]) for row in cur.fetchall()}


def _replace_faults(record: dict, hidden: set[tuple[int, int]]) -> str:
    """Why the links a line's note names may not be replaced, or an empty string: a link named is no longer
    active, is not the vote's, or is manual (decision `0008`), or the vote has an active link the line does
    not name. A link to the ruled item may be named beside the others: it is hidden with them and written
    again as the ruling's own."""
    named, active = record["ruling"]["replaces"], {link["agenda_item_id"]: link for link in record["links"]}
    faults = []
    for item_id in named:
        if item_id not in active:
            no_longer = (record["vote_id"], item_id) in hidden
            faults.append(f"link {item_id} is no longer active" if no_longer else f"link {item_id} is not this vote's")
        elif active[item_id]["is_manual"]:
            faults.append(f"link {item_id} is manual")
    others = [str(item_id) for item_id in active if item_id not in named]
    if others:
        faults.append(f"the vote has an active link the line does not name ({', '.join(others)})")
    return "; ".join(faults)


def resolve_rulings(cur, city_id: int, rulings: Sequence[dict], cache: Path) -> list[dict]:
    """Each ruling with the vote and item it names on this database and its state before any write.

    Per ruling, `{"ruling", "state", "vote_id", "item_id", "item_ids", "links", "hide_link_ids"}`: `item_ids`
    the rows of the printed number's group (`item_id` the first), `links` the vote's active links, and
    `hide_link_ids` the links the line would hide. The state is `refused: twin clip`; `not found: <why>`
    (no meeting with the clip, two meetings, no cached minutes, no such index, no stored vote at that
    index, the md5 of the vote there is another, the id and the key name two rows, no item of that
    printed number); `left alone: has an active link` (a linked vote whose line names no link to replace, or whose links are all to the item the line
    rules: an approved line applied before); `left alone: marked <reason>` (the vote carries a mark
    already); `refused: <why>` (a line that names links to replace which are not the vote's active links,
    every one and no other, or are manual: `_replace_faults`); `would link`, `would mark`, or either with
    ` (replacing link <item id>[, <item id>...])`. For a consent-item line (the item the printed number's
    group names; an active link to any row of the group counts): `confirmed` (a `yes` with such a link,
    a `no` without one), `would link` (a `yes` without one and no mark; `left alone: marked <reason>`
    with one), `would hide` (a `no` whose links to the item are active and none manual; `hide_link_ids`
    names them), `left alone: manual link` (a `no` naming a manual link, decision `0008`).
    """
    states: list[dict] = []
    wanted_clips = sorted({ruling["clip"] for ruling in rulings if ruling["clip"] not in TWIN_CLIPS})
    cur.execute(
        """SELECT id, external_id AS clip, meeting_date FROM meetings
            WHERE municipality_id = %s AND external_id = ANY(%s) ORDER BY id""",
        (city_id, wanted_clips),
    )
    meetings: dict[str, list[dict]] = {}
    for row in cur.fetchall():
        meetings.setdefault(row["clip"], []).append(dict(row))
    meeting_ids = [m[0]["id"] for m in meetings.values() if len(m) == 1]
    votes = _minutes_votes(cur, meeting_ids)
    items = items_of(cur, meeting_ids)
    marks = {row["id"]: row["no_item_reason"] for rows in votes.values() for row in rows}
    links = _active_links(cur, list(marks))
    hidden = _hidden_pairs(cur, list(marks))
    paired: dict[str, dict[int, dict] | None] = {}

    for ruling in rulings:
        record = {"ruling": ruling, "state": None, "vote_id": None, "item_id": None, "item_ids": [], "links": [],
                  "hide_link_ids": []}
        states.append(record)
        clip = ruling["clip"]
        if clip in TWIN_CLIPS:
            record["state"] = REFUSED_TWIN
            continue
        found = meetings.get(clip, [])
        if not found:
            record["state"] = f"not found: no meeting with clip {clip}"
            continue
        if len(found) > 1:
            record["state"] = f"not found: {len(found)} meetings with clip {clip}"
            continue
        meeting = found[0]
        if clip not in paired:
            text = _minutes_text(cache, clip)
            if text is None:
                paired[clip] = None
            else:
                parsed = parse_minutes(text).votes
                paired[clip] = {"parsed": len(parsed), "by_index": _pair_votes(votes.get(meeting["id"], []), text, parsed)}
        if paired[clip] is None:
            record["state"] = f"not found: no cached minutes for clip {clip}"
            continue
        if not 0 <= ruling["index"] < paired[clip]["parsed"]:
            record["state"] = f"not found: the minutes of clip {clip} have {paired[clip]['parsed']} tallies, no index {ruling['index']}"
            continue
        vote = paired[clip]["by_index"].get(ruling["index"])
        if vote is None:
            record["state"] = f"not found: no stored vote is the minutes' vote {ruling['index']} of clip {clip}"
            continue
        hex8 = hashlib.md5((vote["raw_text"] or "").encode("utf-8")).hexdigest()[:8]
        if hex8 != ruling["hex8"]:
            record["state"] = f"not found: the vote at index {ruling['index']} of clip {clip} has md5 {hex8}, the key names {ruling['hex8']}"
            continue
        if ruling["id"] is not None and ruling["id"] != vote["id"]:
            record["state"] = f"not found: id {ruling['id']} and the key name two rows (the key's vote is id {vote['id']})"
            continue
        record["vote_id"] = vote["id"]
        active = record["links"] = links.get(vote["id"], [])
        if ruling["kind"] == CONSENT_ITEM:
            group = next((g for g in items.get(meeting["id"], []) if g["printed_number"] == ruling["item"]), None)
            if group is None:
                record["state"] = f"not found: no item {ruling['item']} among the items of clip {clip}"
                continue
            record["item_id"] = group["item_ids"][0]
            to_item = [link for link in active if link["agenda_item_id"] in group["item_ids"]]
            if ruling["answer"] == "yes":
                if to_item:
                    record["state"] = CONFIRMED
                elif marks.get(vote["id"]) is not None:
                    record["state"] = f"left alone: marked {marks[vote['id']]}"
                else:
                    record["state"] = WOULD_LINK
            elif not to_item:
                record["state"] = CONFIRMED
            elif any(link["is_manual"] for link in to_item):
                record["state"] = LEFT_ALONE_MANUAL
            else:
                record["state"] = WOULD_HIDE
                record["hide_link_ids"] = [link["id"] for link in to_item]
            continue
        if ruling["kind"] == "item":
            group = next((g for g in items.get(meeting["id"], []) if g["printed_number"] == ruling["item"]), None)
            if group is None:
                record["state"] = f"not found: no item {ruling['item']} among the items of clip {clip}"
                continue
            record["item_id"], record["item_ids"] = group["item_ids"][0], group["item_ids"]
        named = ruling["replaces"]
        if active and (not named or all(link["agenda_item_id"] in record["item_ids"] for link in active)):
            record["state"] = LEFT_ALONE_LINKED
            continue
        if marks.get(vote["id"]) is not None:
            record["state"] = f"left alone: marked {marks[vote['id']]}"
            continue
        faults = _replace_faults(record, hidden) if named else ""
        if faults:
            record["state"] = f"refused: {faults}"
            continue
        record["state"] = WOULD_LINK if ruling["kind"] == "item" else WOULD_MARK
        if named:
            record["hide_link_ids"] = [link["id"] for link in active]
            record["state"] += f" (replacing link {', '.join(map(str, named))})"
    return states


def apply_rulings(slug: str, rulings: list[dict], cache: Path, *, write: bool, expect: int | None,
                  save_path: Path | None) -> dict:
    """Say how each ruling stands and, with `write`, write those that may be written.

    Returns `{"slug", "outcome", "states", "would_link", "would_mark", "would_replace", "would_hide",
    "confirmed", "linked", "marked", "replaced", "hidden", "save_path", "warnings"}`. `states` is one
    `{"line", "key", "kind", "item", "state"}` per ruling in file order, the state as `resolve_rulings`
    gives it before any write. `would_link` counts the consent-item lines' links too; `would_replace` is the links hidden
    because a line names them, `would_hide` the links a consent-item `no` hides, `confirmed` the
    consent-item lines that change nothing. `outcome` is `nothing to do` (no line would write), `not
    as expected` (`expect` is given and is not `would_link` + `would_mark` + `would_hide`; the links a `replaces
    link` note names are hidden as part of their line's one link or mark and are not counted), `dry run`
    (`write` is false) or `written`. In the first three nothing is written, the save file included.

    One transaction, read-only by declaration unless `write`, which needs `expect` and `save_path`
    (ValueError otherwise) and a CHECK on `deactivated_reason` that admits `ruling` (migration 055;
    `Refused` otherwise, and a dry run carries a warning). A writing run locks the votes and the links
    to hide (`FOR UPDATE`), saves to `save_path`, opened with "x" (FileExistsError before any row is
    written), `{"slug", "linked": [{vote_id, item_id, key, line}], "marked": [votes rows], "hidden":
    [link rows], "written_over": [link rows]}` (the last, the rows already hidden that a link is written
    over), then runs one statement per kind: the links to hide, the consent-item links to hide
    (active and not manual), the links to write, the consent-item links to write (`consent_named`, where
    the vote has no active link to the item), the marks, each repeating its conditions. When a
    statement's row count is not the count resolved, `Refused` is raised, the transaction rolled back
    and the save file removed.
    """
    if write and (expect is None or save_path is None):
        raise ValueError("a writing run needs the number of lines expected and a save file")
    result = {"slug": slug, "outcome": NOTHING_TO_DO, "states": [], "would_link": 0, "would_mark": 0,
              "would_replace": 0, "would_hide": 0, "confirmed": 0, "linked": 0, "marked": 0, "replaced": 0, "hidden": 0,
              "save_path": None, "warnings": []}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        if not write:
            cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        if not _constraint_admits(cur, RULING_REASON):
            message = (f"the CHECK on vote_agenda_items.deactivated_reason does not admit '{RULING_REASON}' "
                       f"(migration {MIGRATION} is not applied)")
            if write:
                raise Refused(f"refused: {message}; nothing written")
            result["warnings"].append(message + ": a writing run would be refused")
        resolved = resolve_rulings(cur, city_id, rulings, Path(cache))
        consent = [r for r in resolved if r["ruling"]["kind"] == CONSENT_ITEM]
        to_link = [r for r in resolved if r["state"].startswith(WOULD_LINK) and r["ruling"]["kind"] != CONSENT_ITEM]
        to_mark = [r for r in resolved if r["state"].startswith(WOULD_MARK)]
        hide_ids = sorted(link_id for r in (*to_link, *to_mark) for link_id in r["hide_link_ids"])
        to_consent_link = [r for r in consent if r["state"] == WOULD_LINK]
        to_consent_hide = [r for r in consent if r["state"] == WOULD_HIDE]
        consent_hide_ids = sorted(link_id for r in to_consent_hide for link_id in r["hide_link_ids"])
        result["states"] = [{"line": r["ruling"]["line"], "key": r["ruling"]["key"], "kind": r["ruling"]["kind"],
                             "item": r["ruling"]["item"], "state": r["state"]} for r in resolved]
        result.update(would_link=len(to_link) + len(to_consent_link), would_mark=len(to_mark),
                      would_replace=len(hide_ids), would_hide=len(consent_hide_ids),
                      confirmed=sum(r["state"] == CONFIRMED for r in consent))
        if not to_link and not to_mark and not to_consent_link and not to_consent_hide:
            return result
        writes = len(to_link) + len(to_mark) + len(to_consent_link) + len(consent_hide_ids)
        if expect is not None and writes != expect:
            result["outcome"] = NOT_AS_EXPECTED
            return result
        if not write:
            result["outcome"] = DRY_RUN
            return result

        save_path = Path(save_path)
        vote_ids = sorted({r["vote_id"] for r in (*to_link, *to_mark, *to_consent_link, *to_consent_hide)})
        cur.execute("SELECT * FROM votes WHERE id = ANY(%s) ORDER BY id FOR UPDATE", (vote_ids,))
        vote_rows = {row["id"]: dict(row) for row in cur.fetchall()}
        cur.execute("SELECT * FROM vote_agenda_items WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
                    (hide_ids + consent_hide_ids,))
        document = {
            "slug": slug,
            "linked": [{"vote_id": r["vote_id"], "item_id": r["item_id"], "key": r["ruling"]["key"],
                        "line": r["ruling"]["line"]} for r in (*to_link, *to_consent_link)],
            "marked": [vote_rows[r["vote_id"]] for r in to_mark],
            "hidden": [dict(row) for row in cur.fetchall()],
        }
        # The hidden rows a link statement's ON CONFLICT will write over, as they stand: the undo gives them back.
        cur.execute(_WRITTEN_OVER_SQL, ([link["vote_id"] for link in document["linked"]],
                                        [link["item_id"] for link in document["linked"]]))
        document["written_over"] = [dict(row) for row in cur.fetchall()]
        try:
            handle = open(save_path, "x")
        except FileExistsError:
            raise FileExistsError(
                f"{save_path} exists and is not written over; name a save file that does not exist") from None
        try:
            with handle:
                json.dump(document, handle, default=str, indent=1)
                handle.write("\n")
            if hide_ids:
                cur.execute(_HIDE_SQL, (RULING_REASON, hide_ids))
                if cur.rowcount != len(hide_ids):
                    raise Refused(f"refused: {cur.rowcount} links would be hidden where {len(hide_ids)} were resolved; rolled back")
                result["replaced"] = cur.rowcount
            if consent_hide_ids:
                cur.execute(_HIDE_SQL, (RULING_REASON, consent_hide_ids))
                if cur.rowcount != len(consent_hide_ids):
                    raise Refused(f"refused: {cur.rowcount} consent links would be hidden where {len(consent_hide_ids)} "
                                  "were resolved; rolled back")
                result["hidden"] = cur.rowcount
            if to_link:
                cur.execute(_LINK_SQL, (RULING_METHOD, [r["vote_id"] for r in to_link], [r["item_id"] for r in to_link],
                                        [r["ruling"]["minutes_quote"] for r in to_link]))
                if cur.rowcount != len(to_link):
                    raise Refused(f"refused: {cur.rowcount} links would be written where {len(to_link)} were resolved; rolled back")
                result["linked"] = cur.rowcount
            if to_consent_link:
                cur.execute(_CONSENT_LINK_SQL, (RULING_METHOD, [r["vote_id"] for r in to_consent_link],
                                                [r["item_id"] for r in to_consent_link],
                                                [r["ruling"]["minutes_quote"] for r in to_consent_link]))
                if cur.rowcount != len(to_consent_link):
                    raise Refused(f"refused: {cur.rowcount} consent links would be written where {len(to_consent_link)} "
                                  "were resolved; rolled back")
                result["linked"] += cur.rowcount
            if to_mark:
                cur.execute(_MARK_SQL, ([r["vote_id"] for r in to_mark], [r["ruling"]["reason"] for r in to_mark]))
                if cur.rowcount != len(to_mark):
                    raise Refused(f"refused: {cur.rowcount} votes would be marked where {len(to_mark)} were resolved; rolled back")
                result["marked"] = cur.rowcount
        except BaseException:
            # Nothing of this transaction is kept, so the file would describe a write that was not made.
            save_path.unlink()
            raise
        result.update(outcome=WRITTEN, save_path=save_path)
        return result


# --- the check and the page ------------------------------------------------------------------------


def check_rulings(slug: str, *, by_year: bool = False) -> dict:
    """`check_vote_links` with the rulings' counts: `ruling_links` (active links with `match_method`
    `ruling`), `ruling_votes` (the votes they link), `ruling_hidden` (links hidden with reason `ruling`)
    and `ruling_undone` (with reason `ruling_undo`). The counts are read in a second read-only transaction
    after the check's own; `ok` is the check's."""
    result = check_vote_links(slug, by_year=by_year)
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        cur.execute(
            """SELECT count(*) FILTER (WHERE vai.is_active AND vai.match_method = %s) AS links,
                      count(DISTINCT vai.vote_id) FILTER (WHERE vai.is_active AND vai.match_method = %s) AS votes,
                      count(*) FILTER (WHERE NOT vai.is_active AND vai.deactivated_reason = %s) AS hidden,
                      count(*) FILTER (WHERE NOT vai.is_active AND vai.deactivated_reason = %s) AS undone
                 FROM vote_agenda_items vai
                 JOIN votes v ON v.id = vai.vote_id
                 JOIN meetings m ON m.id = v.meeting_id
                WHERE m.municipality_id = %s""",
            (RULING_METHOD, RULING_METHOD, RULING_REASON, UNDO_REASON, city_id),
        )
        row = cur.fetchone()
        cur.execute("SELECT current_database() AS name")
        database = cur.fetchone()["name"]
    result.update(ruling_links=row["links"], ruling_votes=row["votes"], ruling_hidden=row["hidden"],
                  ruling_undone=row["undone"], database=database)
    return result


def _minutes_urls(slug: str, clips: Sequence[str]) -> dict[str, str | None]:
    if not clips:
        return {}
    with db() as conn, conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        city_id = _city_id(cur, slug)
        cur.execute("SELECT external_id AS clip, minutes_url FROM meetings WHERE municipality_id = %s AND external_id = ANY(%s)",
                    (city_id, list(clips)))
        return {row["clip"]: row["minutes_url"] for row in cur.fetchall()}


def _batch_order(year: int | str) -> tuple:
    """The years first, newest first, then the named batches in their order."""
    return (1, 0, year) if isinstance(year, str) else (0, -year, "")


def page_data(run: Path, slug: str, out: Path) -> dict:
    """Write the try-it page's `status.json` and `rulings-<year>.json` under `out`; print nothing.

    `status.json`: the keys an existing file holds are kept (`export`, `stages`, `page_version`,
    anything else), and `counts` (`votes`, `linked`, `no_item`, `source_missing`, `waiting`,
    `linked_by_rule`, `linked_by_ruling`, `no_item_by_ruling`, `as_of`), `rulings_files` (one
    `{"year", "state", "file"}` per batch with a merged table under `RUN/readings/<year>/<split>/
    merged.tsv`, `year` a year or, for a named batch such as the consent sample, its name; the years
    first, newest first, then the names in order; `set-aside` is never read) and `data_written` are
    written anew. `rulings-<year>.json`: one record per merged row of both splits, `vote_key`,
    `meeting_date`, `minutes_url`, `minutes_quote`, `agenda_quote`, `ruling`, `role`, `differs`,
    `unsure`, `reader_a`, `reader_b`, `reader_c`, `note`, `held`, `by_rule` (the keyed table's method
    where its item is the ruled number, else ""), `asks` (the keyed table's `asks`: the printed number
    a `yes`/`no` row asked about, else ""; such a row's `ruling` is `item <N>: yes|no`). Returns counts
    only: `{"status_path", "years": {year: {"rows", "held"}}}` in the order written; no row is returned.
    """
    run, out = Path(run), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    status_path = out / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else {}
    check = check_rulings(slug)
    counts = {
        "as_of": f"{_now()} ({check['database']})",
        "votes": check["votes"], "linked": check["linked"], "no_item": check["no_item"],
        "source_missing": check["source_missing"], "waiting": check["waiting"],
        "linked_by_rule": check["linked"] - check["ruling_votes"], "linked_by_ruling": check["ruling_votes"],
        "no_item_by_ruling": check["no_item"],
    }
    years: dict[int | str, dict] = {}
    readings = run / "readings"
    if readings.is_dir():
        for batch_dir in sorted(readings.iterdir()):
            name = batch_dir.name
            if not batch_dir.is_dir() or name == SET_ASIDE or not _BATCH_NAME_RE.fullmatch(name):
                continue
            splits = {split: batch_dir / split / "merged.tsv" for split in SPLITS}
            merged = {split: path for split, path in splits.items() if path.is_file()}
            if merged:
                years[int(name) if name.isdigit() else name] = merged
    files: list[dict] = []
    written: dict[int | str, dict] = {}
    for year in sorted(years, key=_batch_order):
        records: list[dict] = []
        held_rows = 0
        for split, merged in years[year].items():
            rows = read_merged(merged)
            table_path = sheet_paths(run, year, split)[1]
            table = read_table(table_path) if table_path.is_file() else {}
            urls = _minutes_urls(slug, sorted({row["clip"] for row in rows}))
            for row in rows:
                keyed = table.get(int(row["n"]) if row["n"].isdigit() else -1, {})
                said = _said(row["answer"])
                by_rule = keyed.get("method", "") if keyed and keyed.get("item", "") == said and keyed.get("method") else ""
                asks = keyed.get("asks", "") if keyed else ""
                ruling = f"item {asks}: {said.lower()}" if said.lower() in YES_NO and asks else said
                records.append({
                    "vote_key": row["key"], "meeting_date": row["meeting_date"], "minutes_url": urls.get(row["clip"]),
                    "minutes_quote": row["minutes_quote"], "agenda_quote": row["agenda_quote"],
                    "ruling": ruling, "role": row["role"], "differs": row["differs"] == "yes",
                    "unsure": row["unsure"] == "yes", "reader_a": row["a"], "reader_b": row["b"],
                    "reader_c": row["c"], "note": row["note"], "held": split == "held", "by_rule": by_rule,
                    "asks": asks,
                })
                held_rows += split == "held"
        records.sort(key=lambda r: (r["meeting_date"], r["vote_key"]))
        (out / f"rulings-{year}.json").write_text(json.dumps(records, indent=1) + "\n", encoding="utf-8")
        state = "merged: " + ", ".join(sorted(years[year]))
        filed = [name for name, path in ((f"{year}.md", RULINGS_DIR / f"{year}.md"),
                                         (f"{year}-held.md", RULINGS_DIR / f"{year}-held.md")) if path.is_file()]
        if filed:
            state += "; filed: " + ", ".join(filed)
        files.append({"year": year, "state": state, "file": f"data/rulings-{year}.json"})
        written[year] = {"rows": len(records), "held": held_rows}
    status.setdefault("export", {"date": None, "note": ""})
    status.setdefault("stages", [])
    status.update(counts=counts, rulings_files=files, data_written=_now())
    status_path.write_text(json.dumps(status, indent=1) + "\n", encoding="utf-8")
    return {"status_path": status_path, "years": written}
