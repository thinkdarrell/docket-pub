"""Match a city's stored agenda items to its agenda PDFs: fetch the PDFs, say what would change, and write it.

For most archived Birmingham council meetings the stored agenda item holds
the label on the city's video player, cut at about 255 characters, and not the
text of the agenda PDF the city publishes for the same meeting. This script
has six sub-commands. ``fetch``, ``dry-run`` and ``check`` never write to the
database; ``apply``, ``undo`` and ``requeue`` write only with ``--yes``.

``fetch`` downloads the agenda PDF of every archived council meeting of the
window into the cache directory, one request at a time with ``--delay``
seconds (never fewer than 2.0) after every request, and saves each PDF's
text beside it. A file already in the cache is not asked for again; with
``--seed DIR`` a file ``DIR/agenda-<clip>.pdf`` is copied in place of a
download. A meeting with no agenda link, or whose fetch failed, is recorded
as ``<clip>.skip`` and not asked for again without ``--retry-skipped``. It
prints one line per meeting and then

    fetched=<n> seeded=<n> cached=<n> skipped=<n>

``dry-run`` reads the stored rows of the same meetings and the cached texts
(``docket.services.agenda_text``, whose rules are
``docket.analysis.agenda_match``'s) and prints:

    city=<slug> window=<since>..<until> meetings=<n>
    planned=<n> skipped=<n>
    skipped, <reason>=<n>                         (one line per reason)
    rows by outcome: <outcome>=<n> ...
    rows that would change=<n> (<year>=<n>, ...)
    items to insert=<n>
    unmatched=<n> of <n> rows with a marker (<x>%)
    values that would change: is_consent=<n> sponsor=<n> dollars_amount=<n> topic=<n>
    values that would become empty=<n>
    would become empty: item <id> <column>        (one line per value)
    hearings, old title against new: newly read=<n> date newly found=<n> no longer read=<n> date differs=<n> same=<n>
    merge groups=<n> rows a merge would retire=<n>
    changed rows dated 2025-01-01 or later=<n> (<status>=<n>, ...)
    changed rows dated before 2025-01-01=<n> (<status>=<n>, ...)
    description bytes to add=<n>
    skipped: <date> clip <clip> <reason>          (one line per skipped meeting)
    nothing written

Rows by outcome and the unmatched share are counted over every meeting that
was compared with its PDF; the rest over the meetings planned. With
``--out FILE`` the whole plan is saved as JSON lines: the first line holds
the totals, and each line after it one meeting with every old and new value,
every unmatched row with its stored title, the PDF title it was compared
with, and the offset and twenty characters either side of the first place
the two differ.

``dry-run`` exits 0, or 4 after the line ``STOP: unmatched share <x>% is
above 5%`` when more than 5% of the rows that carry an item marker match no
PDF item. Both sub-commands exit 2 for an unknown city.

With ``--insert-empty`` (off unless given) a meeting that has no stored item
is not skipped for that: when its cached agenda parses, the plan gives it
every item the agenda prints, as rows to insert, and ``dry-run`` and
``apply`` print, after the lines above,

    meetings with no stored item given the agenda's items=<n> items=<m>
      clip <clip> <date> items=<k> consent=<c>    (one line per such meeting)

Without the flag neither sub-command does anything it did not do before the
flag existed. Plan `birmingham-vote-linking-fixes`, M1, built it and ran it
on local copies only; the readers of ``agenda_items`` on production have not
been traced for rows made this way.

The agenda-file check and the explained share. ``dry-run`` and ``apply`` ask
of each cached agenda text whether it is an agenda and give every unmatched
row a code (``docket.analysis.agenda_checks``): ``addendum`` and
``clerk_note`` are explained, ``gap`` and ``differs`` are not. After every
line above (and after ``apply``'s own lines below) both print:

    unexplained=<n> of <n> rows with a marker (<x>%)
    year <year>: unmatched=<n> of <n> rows with a marker (<x>%) unexplained=<n> (<x>%)
    year <year>: rows by code: addendum=<n> clerk_note=<n> gap=<n> differs=<n>
    year <year>: is_consent flips=<n>                     (the three lines once per year)
    meeting <date> clip <clip> <status>: unmatched=<n> of <n> (<x>%) unexplained=<n> (<x>%)
                                                          (one line per meeting with an unmatched row)
    agenda-file flags: same_as_minutes=<n> reads_as_minutes=<n> little_text=<n> date_differs=<n>
    agenda-file flag <flag>: clip <clip>, clip <clip>     (one line per flag that names a meeting)
    --allow-explained: unmatched share <x>% is above 5%; unexplained share <x>% is not
    --allow-explained: refused, unexplained share <x>% is above 5%
    lists written to <DIR>: <n> files

The unexplained share is the rows coded ``gap`` or ``differs`` over the rows
with a marker, counted as the unmatched share is. Without one of the four
arguments below, no meeting is skipped that was not skipped before them, no
row is planned differently, and every line above is printed as it was.

``--minutes-cache DIR`` names a directory of ``minutes-<clip>.txt`` files: a
meeting whose agenda text is its minutes text, byte for byte, is skipped as
``agenda file is the minutes``. The other three flags are listed and skip
nothing, unless ``--skip-agenda-flag KIND`` (``reads_as_minutes``,
``little_text`` or ``date_differs``; repeatable) names one: a meeting it fits
is then skipped as ``agenda file flagged: <KIND>``. With ``--insert-empty`` a
meeting with no stored item whose agenda file carries any flag is skipped
the same way and given no item.

``--allow-explained`` is the operator's ruling on a window over the stop
line. ``dry-run`` still prints ``STOP:`` and exits 4. ``apply`` prints one of
the two ``--allow-explained:`` lines: when the unexplained share is at or
under 5% it does not stop (without ``--yes`` it exits 0; with it, it writes,
and the apply's second line is ``ALLOWED: unmatched share <x>% is above 5%;
unexplained share <x>% is not``); otherwise it stops as it does without the
argument. The rows with a code keep what they hold either way.

``--lists DIR`` writes four tab-separated files for each year of the window:
``consent-flips-<year>.tsv`` (clip, date, row id, stored value, new value,
the marker), ``explained-<year>.tsv`` (every unmatched row with its outcome,
code, stored title and the PDF title), ``explained-sample-<year>.tsv`` (for
each explained code its first 20 rows ordered by the md5 of
``<year>:<code>:<row id>``, with the stored title and the PDF item) and
``agenda-flags-<year>.tsv``. A line break or a tab inside a title is written
as ``\\n`` or ``\\t``. Plan `birmingham-item-text-2008-2023`, M2.

The number-only guard, in a window whose ``--until`` is before 2024-01-01
and in no other. A row that is only a marker is matched by its number alone,
so ``dry-run`` and ``apply`` read each meeting's worded rows: a row that
differs from the PDF item of its number and holds the words of another item
is shifted, and a meeting whose shifted rows carry two or more different
stored numbers is ``version_mismatch``: its number-only matches are withheld
(not written, and listed), its text matches are written as ever. One shifted
row is reported and nothing is withheld; so is one number shifted on two rows
or more (one video chapter stored twice), in a line of its own, and such a
meeting is counted in neither count of meetings. After every line above (the lists' line included)
both print:

    number-only guard: version_mismatch meetings=<n> number-only rows withheld=<n> of <n> rows with a marker (<x>%) meetings with one shifted row=<n>
    guard year <year>: version_mismatch meetings=<n> number-only rows withheld=<n> of <n> rows with a marker (<x>%) meetings with one shifted row=<n>
                                                          (once per year)
    version_mismatch <date> clip <clip> <status>: shifted rows=<n> number-only rows withheld=<n>: item <a> reads as item <b> (<b - a>), ...
    one shifted row <date> clip <clip> <status>: item <a> reads as item <b> (<b - a>); nothing withheld
    one shifted number <date> clip <clip> <status>: shifted rows=<n>: item <a> reads as item <b> (<b - a>), ...; nothing withheld
    parity <date> clip <clip>: stored numbers=<n> PDF numbers=<n> stored numbers the PDF lacks at or below its highest=<n> (<numbers>) PDF numbers no stored row carries=<n> (<numbers>)
                                                          (one line per meeting where either side lacks a number; for reading only)
    HOLD: the guard withholds <x>% of <year>'s rows with a marker, above 5%
    --allow-withheld: an apply writes this window though the guard holds <years>

A year of which the guard withholds more than 5% of the rows with a marker
is held: ``dry-run`` prints ``HOLD:`` and exits 4, and ``apply`` prints
``nothing written`` and the same, having written nothing, unless
``--allow-withheld`` (the operator's ruling, after the list has been read)
is given: ``apply`` then goes on as for a window that is not held, its
second line of a write being ``ALLOWED: the guard withholds more than 5% of
the rows with a marker of <years>``. The withheld rows keep what they hold
either way. A window that ends on 2024-01-01 or later is planned, saved and
printed as it was before the guard existed, with or without the flag. Plan
`birmingham-item-text-2008-2023`, M3 and M3b.

``apply`` reads the plan again from the cache and the database, so it writes
what the database holds now, and prints the dry run's lines. Without
``--yes`` it then prints ``nothing written; --yes writes``. With ``--yes`` it
writes the text onto the rows that exist, newest meeting first, one statement
and one transaction per meeting, and prints:

    database size before=<n> bytes
    <date> clip <clip> updated=<n> inserted=<n> left alone by the guard=<n>   (one line per meeting)
    <date> clip <clip> FAULT, rolled back: <error>                            (a meeting that faulted)
    STOPPED: database size <n> bytes is above <n> bytes; meetings left=<n>: clip <clip>, ...
    meetings applied=<n> faulted=<n> rows updated=<n> items inserted=<n> rows left alone by the guard=<n>
    database size before=<n> after=<n> bytes

A row whose stored title or description is no longer what the plan read is
left alone by the guard and counted. One JSON line per meeting is appended to
the ``--applied`` file; keep it, ``requeue`` reads it. ``apply`` writes
nothing and prints ``REFUSED: ...`` when the database is larger than 800 MB,
and stops between two meetings when it passes that size. It exits 0; 4 after
the ``STOP:`` line, having written nothing; 1 when the size refused or
stopped it or a meeting faulted; 2 for an unknown city.

The record. With ``--record FILE`` (JSON lines; off unless given) ``apply
--yes`` writes each meeting in four steps, none begun before the one before
it is done: a ``pending`` line in FILE, flushed and synced to disk, holding
the run's id, the meeting and, for each row it will write, the six columns
before and after; the meeting's transaction, whose guard then reads all six
columns (a row is written only while every one is what the plan read); a
``committed`` line, flushed and synced, with the ids updated, those the
guard left alone and those inserted; and the meeting's line in the
``--applied`` file, in the format it always had. It prints, before the first
meeting, ``record=<FILE> run=<id>``, and when a file cannot be written:

    REFUSED: the record <FILE> cannot be written: <error>; nothing written
    STOPPED: the record <FILE> could not be written (<error>); <date> clip <clip> is not written; meetings left=<n>: clip <clip>, ...
    STOPPED: the record <FILE> could not be written (<error>); <date> clip <clip> is written and its committed line is not in the record; undo reads its pending line; meetings left=<n>: ...
    STOPPED: the --applied file <FILE> could not be written (<error>); <date> clip <clip> is written and the record names it; meetings left=<n>: ...

and exits 1 after any of them. A run cut short before a meeting's
transaction leaves a ``pending`` line and rows that hold "before"; one cut
short after it, a ``pending`` line and rows that hold "after"; ``undo``
reads the rows to tell which. Without ``--record`` the apply does and prints
what it did before the record existed, and one FILE may hold many runs. A
``--record`` that names the ``--applied`` file is refused with exit 2.

``--hold-clips FILE`` (``dry-run``, ``apply`` and ``check``; one clip a
line, ``#`` opens a comment) is the operator's ruling on single meetings:
each is skipped as ``held by ruling`` before its agenda is read, so none of
its rows is compared, counted or written, and the last line printed is

    --hold-clips: clips named=<n> meetings held by ruling=<n>

``undo --record FILE [--meeting-id N]`` puts back what the apply wrote: a
dry run unless ``--yes`` is given, one transaction per meeting, the meeting
applied last first. A row is set back to its six "before" values only while
all six still equal "after"; a row that holds "before" already is counted,
a row another hand changed since is left and listed, a row the apply's guard
left alone is never touched, and a row the apply inserted is never deleted
and is listed. It prints:

    undo record=<FILE> lines=<n> pending=<n> committed=<n> unreadable=<n>
    <date> clip <clip> meeting <id>: restored=<n> already as before=<n> changed since and left=<n> missing=<n> never written by the apply=<n> inserted and not undone=<n>
    <date> clip <clip> meeting <id>: run <run> has a pending line and no committed line; resolved by reading its rows
    left: item <id> of clip <clip> changed since the apply
    left: item <id> of clip <clip> is missing
    not undone: item <id> of clip <clip> was inserted by the apply
    not undone: item <id> of clip <clip> may have been inserted by an interrupted apply (run <run>)
    <date> clip <clip> meeting <id> FAULT, rolled back: <error>
    meetings=<n> rows restored=<n> already as before=<n> changed since and left=<n> missing=<n> never written by the apply=<n> inserted and not undone=<n> faulted=<n>
    database size before=<n> after=<n> bytes

Without ``--yes`` the words are ``would restore=`` and ``rows to
restore=``, and the last line is ``nothing written; --yes writes``. A
``committed`` line whose ``pending`` line is not in the record holds no
value to put back: its rows are not touched, and the first line then ends
`` committed with no pending line=<n>``. Run a
second time it restores nothing more. It exits 0; 1 when a meeting faulted;
2 when the record does not exist or does not name the meeting. It does not
touch a row's status or AI columns: rows re-queued since keep what the
pipeline wrote from the fuller text.

``check --city --since --until [--cache DIR] [--record FILE]`` writes
nothing and reads in read-only transactions. It plans the window as
``dry-run`` does (give it the ``--minutes-cache``, ``--skip-agenda-flag``
and ``--hold-clips`` the apply had) and prints, per year:

    check city=<slug> window=<since>..<until> meetings=<n>
    year <year>: meetings=<n> rows with a marker=<n> holding agenda text=<n> (<x>%) still to change=<n> withheld by the guard=<n> left by code: addendum=<n> clerk_note=<n> gap=<n> differs=<n> matched with no text to write=<n> in skipped meetings=<n>
    year <year>: skipped, <reason>: meetings=<n> rows with a marker=<n>     (one line per reason)
    year <year>: rows without a marker still to change=<n> items to insert=<n>

Every row with a marker is in exactly one of the counts of the first line.
With ``--record FILE`` it then reads every row the record's ``committed``
lines of that city and window list as updated (by the last line that names
it) and prints:

    record=<FILE> lines=<n> pending=<n> committed=<n> unreadable=<n> outside the window=<n>
    record year <year>: committed rows=<n> hold what the apply wrote=<n> hold what they held before=<n> hold neither=<n> missing=<n>
    record: item <id> of clip <clip> <date> holds neither what the apply wrote nor what it held before
    record: item <id> of clip <clip> <date> is missing
    record: pending with no committed line: <date> clip <clip> run <run> rows=<n> hold what the apply would write=<n> hold what they held before=<n> hold neither=<n> missing=<n> named by a later committed line=<n>
    record: every committed row holds what the apply wrote
    record: <n> committed rows do not hold what the apply wrote; <n> pending lines have rows no committed line names

It exits 0, or 1 when a record was given and the last line is not ``every
committed row holds what the apply wrote`` (after an undo it is 1); 2 for an
unknown city. Plan `birmingham-item-text-2008-2023`, M4.

``requeue`` sets rows the apply changed ``pending`` for the item pipeline
(``processing_status = 'pending'`` and ``ai_rewrite_version = NULL``
together), only rows whose status is ``completed`` or
``data_quality_skipped``, and only in meetings dated ``--since`` (default
2025-01-01) or later. It has three modes.

``--list`` writes nothing and prints, newest first,

    <date> clip <clip> would queue=<n> left alone=<n> (<status>=<n>, ...) queued=<n or -> still pending=<n> re-run|not re-run
    meetings=<n> re-run=<n> not re-run=<n>
    rows to queue in meetings not re-run=<n> left alone=<n> still pending=<n>

counting only rows that still exist; a meeting is re-run when the
``--queued`` file names it and none of the rows that file names is still
``pending``. ``--list --before-since`` prints instead the one line

    changed rows in <n> meetings dated before <since>=<n> (<status>=<n>, ...); never queued

``--meeting-date YYYY-MM-DD --yes`` queues the meeting of that date, appends
one JSON line to the ``--queued`` file and prints the count; run
``python -m docket.ai.cli --items --limit <count>`` at once after it.

``--run --max-meetings N --yes`` does both for at most N meetings that are
not re-run, newest first: it queues one meeting, runs the counted item path
on it, and only then takes the next. It stops, with a ``STOPPED:`` line and
exit status 1, at the first meeting whose run raises (the daily budget
included) or leaves a row pending. It first prints ``rows already pending in
the city=<n>`` (rows its own ``--queued`` file names are not counted) and
refuses, exit status 1, when that is not 0, unless
``--allow-other-pending`` is given: the item run takes the newest pending
rows of any meeting.

Without ``--yes`` the last two modes print ``<date> clip <clip> would
queue=<n>`` per meeting and ``nothing written; --yes writes``.

    python scripts/match_agenda_text.py fetch --city birmingham --since 2024-01-01 --until 2026-12-31 --seed DIR
    python scripts/match_agenda_text.py dry-run --city birmingham --since 2024-01-01 --until 2026-12-31 --out agenda-text-plan.jsonl
    python scripts/match_agenda_text.py apply --city birmingham --since 2024-01-01 --until 2026-12-31 --applied agenda-text-applied.jsonl --yes
    python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --list
    python scripts/match_agenda_text.py requeue --applied agenda-text-applied.jsonl --queued agenda-text-queued.jsonl --run --max-meetings 5 --yes
    python scripts/match_agenda_text.py apply --city birmingham --since 2012-01-01 --until 2012-12-31 --applied applied-2012.jsonl --record record-2012.jsonl --yes
    python scripts/match_agenda_text.py check --city birmingham --since 2012-01-01 --until 2012-12-31 --record record-2012.jsonl
    python scripts/match_agenda_text.py undo --record record-2012.jsonl

Against production the operator sets DATABASE_URL to DATABASE_PUBLIC_URL
(``docs/specs/operations.md``). Plan `birmingham-items-match-city-documents`, M3 and M4.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from docket.services import agenda_text

DEFAULT_CACHE = Path("data/archived_agendas/text-backfill")


def _counts(counts: dict) -> str:
    return ", ".join(f"{key}={counts[key]}" for key in sorted(counts, key=str))


def _percent(share: float) -> str:
    return f"{share * 100:.2f}%"


def listing(plan: dict) -> list[str]:
    totals = plan["totals"]
    skipped = totals["meetings_skipped"]
    hearings = totals["hearings"]
    columns = totals["columns_to_change"]
    lines = [
        f"city={plan['slug']} window={plan['since']}..{plan['until']} meetings={totals['meetings']}",
        f"planned={totals['meetings_planned']} skipped={sum(skipped.values())}",
    ]
    lines += [f"skipped, {reason}={skipped[reason]}" for reason in sorted(skipped)]
    lines += [
        "rows by outcome: " + " ".join(f"{k}={v}" for k, v in totals["rows_by_outcome"].items()),
        f"rows that would change={totals['rows_to_change']} ({_counts(totals['rows_to_change_by_year'])})",
        f"items to insert={totals['items_to_insert']}",
        f"unmatched={totals['unmatched_rows']} of {totals['marker_rows']} rows with a marker "
        f"({_percent(totals['unmatched_share'])})",
        "values that would change: " + " ".join(f"{k}={v}" for k, v in columns.items()),
        f"values that would become empty={len(totals['values_to_become_empty'])}",
    ]
    lines += [f"would become empty: item {v['id']} {v['column']}" for v in totals["values_to_become_empty"]]
    lines += [
        "hearings, old title against new: "
        f"newly read={hearings['newly_read']} date newly found={hearings['date_newly_found']} "
        f"no longer read={hearings['no_longer_read']} date differs={hearings['date_differs']} "
        f"same={hearings['same']}",
        f"merge groups={totals['merge_groups']} rows a merge would retire={totals['merge_rows_to_retire']}",
        f"changed rows dated {agenda_text.AI_RERUN_SINCE} or later={totals['ai_rerun_rows']} "
        f"({_counts(totals['ai_rerun_rows_by_status'])})",
        f"changed rows dated before {agenda_text.AI_RERUN_SINCE}={totals['before_ai_rerun_rows']} "
        f"({_counts(totals['before_ai_rerun_rows_by_status'])})",
        f"description bytes to add={totals['description_bytes_to_add']}",
    ]
    lines += [
        f"skipped: {m['date']} clip {m['clip']} {m['reason']}"
        for m in plan["meetings"] if m["status"] == "skipped"
    ]
    return lines


def write_plan(plan: dict, path: Path) -> None:
    """Save a plan as JSON lines: the totals, then one line per meeting."""
    head = {"kind": "totals", "slug": plan["slug"], "since": plan["since"], "until": plan["until"],
            "stop": plan["stop"], "totals": plan["totals"]}
    with path.open("w") as out:
        out.write(json.dumps(head, default=str) + "\n")
        for meeting in plan["meetings"]:
            out.write(json.dumps({"kind": "meeting", **meeting}, default=str) + "\n")


def _fetch(args) -> int:
    meetings = agenda_text.list_window(args.city, args.since, args.until)
    dates = {str(m["external_id"]): m["meeting_date"] for m in meetings}
    results = agenda_text.fetch_agendas(
        meetings, args.cache, seed_dir=args.seed, delay=args.delay, retry_skipped=args.retry_skipped)
    counts = dict.fromkeys(("fetched", "seeded", "cached", "skipped"), 0)
    for result in results:
        counts[result["status"]] += 1
        reason = f" {result['reason']}" if result["reason"] else ""
        print(f"{dates[result['clip']]} clip {result['clip']} {result['status']}{reason}")
    print(" ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


def _stop_line(plan: dict) -> str:
    return (f"STOP: unmatched share {_percent(plan['totals']['unmatched_share'])} is above "
            f"{agenda_text.UNMATCHED_STOP_SHARE * 100:.0f}%")


NOT_WRITTEN = "nothing written; --yes writes"


def given_items(plan: dict) -> list[str]:
    """The lines of ``--insert-empty``: the meetings with no stored item given their agenda's items."""
    given = [m for m in plan["meetings"] if m.get("whole_agenda")]
    lines = [f"meetings with no stored item given the agenda's items={len(given)} "
             f"items={sum(len(m['inserts']) for m in given)}"]
    lines += [
        f"  clip {m['clip']} {m['date']} items={len(m['inserts'])} "
        f"consent={sum(1 for item in m['inserts'] if item['is_consent'])}"
        for m in given
    ]
    return lines


def checks_listing(plan: dict) -> list[str]:
    """The lines of the agenda-file check and the explained share, printed after every other."""
    totals = plan["totals"]
    lines = [f"unexplained={totals['unexplained_rows']} of {totals['marker_rows']} rows with a marker "
             f"({_percent(totals['unexplained_share'])})"]
    for year, counted in totals["by_year"].items():
        lines += [
            f"year {year}: unmatched={counted['unmatched_rows']} of {counted['marker_rows']} rows with a marker "
            f"({_percent(counted['unmatched_share'])}) unexplained={counted['unexplained_rows']} "
            f"({_percent(counted['unexplained_share'])})",
            f"year {year}: rows by code: " + " ".join(f"{k}={v}" for k, v in counted["rows_by_code"].items()),
            f"year {year}: is_consent flips={counted['consent_flips']}",
        ]
    for m in plan["meetings"]:
        if m["unmatched"]:
            unexplained = sum(1 for row in m["unmatched"] if row["code"] in agenda_text.UNEXPLAINED_CODES)
            lines.append(
                f"meeting {m['date']} clip {m['clip']} {m['status']}: unmatched={len(m['unmatched'])} "
                f"of {m['marker_rows']} ({_percent(m['unmatched_share'])}) unexplained={unexplained} "
                f"({_percent(m['unexplained_share'])})")
    flags = totals["agenda_flags"]
    lines.append("agenda-file flags: " + " ".join(f"{flag}={len(clips)}" for flag, clips in flags.items()))
    lines += [f"agenda-file flag {flag}: " + ", ".join(f"clip {clip}" for clip in clips)
              for flag, clips in flags.items() if clips]
    return lines


def _signed(offset: int) -> str:
    return f"{offset:+d}"


def _reads_as(shifted: list[dict]) -> str:
    return ", ".join(f"item {row['stored_number']} reads as item {row['pdf_number']} ({_signed(row['offset'])})"
                     for row in shifted)


def _numbers(numbers: list[int]) -> str:
    return f"{len(numbers)}" + (f" ({', '.join(str(n) for n in numbers)})" if numbers else "")


def guard_listing(plan: dict) -> list[str]:
    """The lines of the number-only guard, printed after every other; none for a window that has no guard."""
    guard = plan["totals"].get("guard")
    if guard is None:
        return []

    def counted(mismatched: int, withheld: int, marker_rows: int, share: float, one_shifted: int) -> str:
        return (f"version_mismatch meetings={mismatched} number-only rows withheld={withheld} of {marker_rows} "
                f"rows with a marker ({_percent(share)}) meetings with one shifted row={one_shifted}")

    totals = plan["totals"]
    lines = ["number-only guard: " + counted(
        len(guard["version_mismatch_meetings"]), guard["withheld_rows"], totals["marker_rows"],
        guard["withheld_share"], len(guard["one_shifted_meetings"]))]
    lines += [
        f"guard year {year}: " + counted(c["version_mismatch_meetings"], c["withheld_rows"], c["marker_rows"],
                                         c["withheld_share"], c["one_shifted_meetings"])
        for year, c in totals["by_year"].items()
    ]
    lines += [
        f"version_mismatch {m['date']} clip {m['clip']} {m['status']}: shifted rows={len(m['shifted_rows'])} "
        f"number-only rows withheld={len(m['withheld'])}: {_reads_as(m['shifted_rows'])}"
        for m in plan["meetings"] if m["version_mismatch"]
    ]
    lines += [
        f"one shifted row {m['date']} clip {m['clip']} {m['status']}: {_reads_as(m['shifted_rows'])}; "
        "nothing withheld"
        for m in plan["meetings"] if len(m["shifted_rows"]) == 1
    ]
    # One number shifted on two rows or more (one chapter stored twice): neither of the two above.
    lines += [
        f"one shifted number {m['date']} clip {m['clip']} {m['status']}: shifted rows={len(m['shifted_rows'])}: "
        f"{_reads_as(m['shifted_rows'])}; nothing withheld"
        for m in plan["meetings"] if len(m["shifted_rows"]) > 1 and not m["version_mismatch"]
    ]
    lines += [
        f"parity {m['date']} clip {m['clip']}: stored numbers={m['parity']['stored_numbers']} "
        f"PDF numbers={m['parity']['pdf_numbers']} stored numbers the PDF lacks at or below its highest="
        f"{_numbers(m['parity']['stored_not_in_pdf'])} PDF numbers no stored row carries="
        f"{_numbers(m['parity']['pdf_not_stored'])}"
        for m in plan["meetings"]
        if m["parity"] is not None and (m["parity"]["stored_not_in_pdf"] or m["parity"]["pdf_not_stored"])
    ]
    lines += [
        f"HOLD: the guard withholds {_percent(totals['by_year'][year]['withheld_share'])} of {year}'s rows "
        f"with a marker, above {agenda_text.WITHHELD_HOLD_SHARE * 100:.0f}%"
        for year in guard["hold_years"]
    ]
    return lines


def _plan(args) -> dict:
    # Without --insert-empty, and without the arguments of the agenda-file check, the explained
    # share and the number-only guard, the service is called exactly as it was before each existed.
    more: dict = {"insert_empty": True} if args.insert_empty else {}
    if args.minutes_cache is not None:
        more["minutes_cache_dir"] = args.minutes_cache
    if args.skip_agenda_flag:
        more["skip_agenda_flags"] = tuple(args.skip_agenda_flag)
    if args.allow_explained:
        more["allow_explained"] = True
    if args.allow_withheld:
        more["allow_withheld"] = True
    if args.hold_clips is not None:
        more["hold_clips"] = tuple(agenda_text.read_hold_clips(args.hold_clips))
    return agenda_text.plan_window(args.city, args.since, args.until, args.cache, **more)


def _after(args, plan: dict) -> None:
    """Everything printed after the lines the sub-command printed before the checks existed."""
    print("\n".join(checks_listing(plan)))
    if args.allow_explained and plan["stop"]:
        print(f"--allow-explained: {agenda_text.explained_line(plan)}")
    if args.lists is not None:
        written = agenda_text.write_lists(plan, args.lists)
        print(f"lists written to {args.lists}: {len(written)} files")
    # The number-only guard's lines come after every other; a window with no guard has none.
    guard = guard_listing(plan)
    if guard:
        print("\n".join(guard))
    if args.allow_withheld and plan.get("hold"):
        years = ", ".join(str(year) for year in plan["totals"]["guard"]["hold_years"])
        print(f"--allow-withheld: an apply writes this window though the guard holds {years}")
    if args.hold_clips is not None:
        named = len(agenda_text.read_hold_clips(args.hold_clips))
        held = plan["totals"]["meetings_skipped"].get(agenda_text.HELD_BY_RULING, 0)
        print(f"--hold-clips: clips named={named} meetings held by ruling={held}")


def _dry_run(args) -> int:
    plan = _plan(args)
    print("\n".join(listing(plan)))
    if args.insert_empty:
        print("\n".join(given_items(plan)))
    if args.out is not None:
        write_plan(plan, args.out)
    print("nothing written")
    if plan["stop"]:
        print(_stop_line(plan))
    _after(args, plan)
    return 4 if plan["stop"] or plan.get("hold") else 0


def _apply(args) -> int:
    plan = _plan(args)
    print("\n".join(listing(plan)))
    if args.insert_empty:
        print("\n".join(given_items(plan)))
    stopped = plan["stop"] and not plan.get("explained_allowed")
    held = plan.get("hold") and not plan.get("withheld_allowed")
    if stopped or held:
        print("nothing written")
        if stopped:
            print(_stop_line(plan))
        _after(args, plan)
        return 4
    if not args.yes:
        print(NOT_WRITTEN)
        _after(args, plan)
        return 0
    # Without --record the service is called exactly as it was before the record existed.
    if args.record is None:
        result = agenda_text.apply_window(plan, args.applied, report=print)
    else:
        result = agenda_text.apply_window(plan, args.applied, report=print, record_path=args.record)
    _after(args, plan)
    stopped = result["stopped_for_size"] or result.get("stopped_for_file")
    return 1 if result["refused"] or stopped or result["faulted"] else 0


def _undo(args) -> int:
    result = agenda_text.undo_record(args.record, meeting_id=args.meeting_id, write=args.yes, report=print)
    return 1 if result["faulted"] else 0


def check_listing(found: dict) -> list[str]:
    """The lines of ``check``: one block a year, then the record's."""
    lines = [f"check city={found['slug']} window={found['since']}..{found['until']} meetings={found['meetings']}"]
    for year, n in found["by_year"].items():
        lines.append(
            f"year {year}: meetings={n['meetings']} rows with a marker={n['marker_rows']} "
            f"holding agenda text={n['holding']} ({_percent(n['holding'] / n['marker_rows'] if n['marker_rows'] else 0.0)}) "
            f"still to change={n['to_change']} withheld by the guard={n['withheld']} left by code: "
            + " ".join(f"{code}={count}" for code, count in n["rows_by_code"].items())
            + f" matched with no text to write={n['no_text_to_write']} in skipped meetings={n['in_skipped_meetings']}")
        lines += [f"year {year}: skipped, {reason}: meetings={s['meetings']} rows with a marker={s['marker_rows']}"
                  for reason, s in sorted(n["skipped"].items())]
        lines.append(f"year {year}: rows without a marker still to change={n['other_rows_to_change']} "
                     f"items to insert={n['items_to_insert']}")
    return lines


def record_listing(record: dict, path: Path) -> list[str]:
    """The lines of ``check --record``; the last says whether the record is whole."""
    lines = [f"record={path} lines={record['lines']} pending={record['pending']} committed={record['committed']} "
             f"unreadable={record['unreadable']} outside the window={record['outside_window']}"]
    lines += [
        f"record year {year}: committed rows={n['committed_rows']} hold what the apply wrote={n['hold_after']} "
        f"hold what they held before={n['hold_before']} hold neither={n['hold_neither']} missing={n['missing']}"
        for year, n in record["by_year"].items()
    ]
    # A row put back by an undo is counted above; a row that holds neither, or is gone, is named.
    for row in record["not_after"]:
        where = f"record: item {row['id']} of clip {row['clip']} {row['date']}"
        if row["holds"] == "neither":
            lines.append(f"{where} holds neither what the apply wrote nor what it held before")
        elif row["holds"] == "missing":
            lines.append(f"{where} is missing")
    lines += [
        f"record: pending with no committed line: {p['date']} clip {p['clip']} run {p['run']} rows={p['rows']} "
        f"hold what the apply would write={p['hold_after']} hold what they held before={p['hold_before']} "
        f"hold neither={p['hold_neither']} missing={p['missing']} named by a later committed line={p['named_later']}"
        for p in record["pending_only"]
    ]
    if record["whole"]:
        lines.append("record: every committed row holds what the apply wrote")
    else:
        unnamed = sum(1 for p in record["pending_only"] if p["hold_after"] > p["named_later"])
        lines.append(f"record: {len(record['not_after'])} committed rows do not hold what the apply wrote; "
                     f"{unnamed} pending lines have rows no committed line names")
    return lines


def _check(args) -> int:
    more: dict = {}
    if args.minutes_cache is not None:
        more["minutes_cache_dir"] = args.minutes_cache
    if args.skip_agenda_flag:
        more["skip_agenda_flags"] = tuple(args.skip_agenda_flag)
    if args.hold_clips is not None:
        more["hold_clips"] = tuple(agenda_text.read_hold_clips(args.hold_clips))
    found = agenda_text.check_window(args.city, args.since, args.until, args.cache, record_path=args.record, **more)
    print("\n".join(check_listing(found)))
    if found["record"] is None:
        return 0
    print("\n".join(record_listing(found["record"], args.record)))
    return 0 if found["record"]["whole"] else 1


def _listed(meeting: dict) -> str:
    left = meeting["left_alone"]
    statuses = f" ({_counts(left)})" if left else ""
    queued = "-" if meeting["queued"] is None else meeting["queued"]
    return (f"{meeting['date']} clip {meeting['clip']} would queue={meeting['would_queue']} "
            f"left alone={sum(left.values())}{statuses} queued={queued} "
            f"still pending={meeting['still_pending']} {'re-run' if meeting['rerun'] else 'not re-run'}")


def _requeue(args) -> int:
    found = agenda_text.requeue_listing(args.applied, args.queued, args.since)
    if args.list:
        if args.before_since:
            before = found["before_since"]
            print(f"changed rows in {before['meetings']} meetings dated before {args.since}={before['rows']} "
                  f"({_counts(before['rows_by_status'])}); never queued")
            return 0
        totals = found["totals"]
        for meeting in found["meetings"]:
            print(_listed(meeting))
        print(f"meetings={totals['meetings']} re-run={totals['meetings_rerun']} "
              f"not re-run={totals['meetings_not_rerun']}")
        print(f"rows to queue in meetings not re-run={totals['rows_would_queue']} "
              f"left alone={totals['rows_left_alone']} still pending={totals['rows_still_pending']}")
        return 0

    if args.meeting_date is not None:
        ids = {m["meeting_id"] for m in agenda_text.meetings_dated(args.applied, args.since, args.meeting_date)}
        if not args.yes:
            for meeting in found["meetings"]:
                if meeting["meeting_id"] in ids:
                    print(f"{meeting['date']} clip {meeting['clip']} would queue={meeting['would_queue']}")
            print(NOT_WRITTEN)
            return 0
        result = agenda_text.requeue(args.applied, args.queued, args.since, args.meeting_date)
        for meeting in result["meetings"]:
            print(f"{meeting['date']} meeting {meeting['meeting_id']} queued={len(meeting['ids'])}")
        print(f"queued={result['queued']}")
        return 0

    if not args.yes:
        for meeting in [m for m in found["meetings"] if not m["rerun"]][:max(args.max_meetings, 0)]:
            print(f"{meeting['date']} clip {meeting['clip']} would queue={meeting['would_queue']}")
        print(NOT_WRITTEN)
        return 0
    result = agenda_text.requeue_and_run(args.applied, args.queued, args.since, args.max_meetings,
                                         allow_other_pending=args.allow_other_pending, report=print)
    if result["refused_pending"] is not None or result["stopped"] is not None:
        return 1
    print(f"meetings run={len(result['meetings'])}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    def window(sub):
        sub.add_argument("--city", required=True, help="municipality slug")
        sub.add_argument("--since", required=True, type=date.fromisoformat, metavar="YYYY-MM-DD",
                         help="first meeting date of the window")
        sub.add_argument("--until", required=True, type=date.fromisoformat, metavar="YYYY-MM-DD",
                         help="last meeting date of the window")
        sub.add_argument("--cache", type=Path, default=DEFAULT_CACHE, metavar="DIR",
                         help=f"the cache directory (default {DEFAULT_CACHE})")

    def insert_empty(sub):
        sub.add_argument("--insert-empty", action="store_true",
                         help="give a meeting that has no stored item every item its cached agenda prints "
                              "(off unless given)")

    def checks(sub):
        sub.add_argument("--minutes-cache", type=Path, default=None, metavar="DIR",
                         help="a directory of minutes-<clip>.txt files: a meeting whose agenda file is its "
                              "minutes, byte for byte, is skipped")
        sub.add_argument("--skip-agenda-flag", action="append", default=[], metavar="KIND",
                         choices=agenda_text.REPORT_ONLY_AGENDA_FLAGS,
                         help="skip a meeting whose agenda file carries this flag ("
                              + ", ".join(agenda_text.REPORT_ONLY_AGENDA_FLAGS) + "); repeatable. "
                              "Without it the three are listed and skip nothing")
        sub.add_argument("--allow-explained", action="store_true",
                         help="the operator's ruling: apply a window over the 5%% stop line when its "
                              "unexplained share is at or under 5%%")
        sub.add_argument("--allow-withheld", action="store_true",
                         help="the operator's ruling: apply a window before 2024 though the number-only guard "
                              "withholds more than 5%% of a year's rows with a marker")
        sub.add_argument("--lists", type=Path, default=None, metavar="DIR",
                         help="write the consent flips, the unmatched rows by code, a sample of each "
                              "explained code and the agenda-file flags, one file a year, into DIR")
        hold_clips(sub)

    def hold_clips(sub):
        sub.add_argument("--hold-clips", type=Path, default=None, metavar="FILE",
                         help="the operator's ruling: skip each meeting FILE names (one clip a line) as "
                              "held by ruling")

    fetch = commands.add_parser("fetch", help="download the window's agenda PDFs into the cache")
    window(fetch)
    fetch.add_argument("--seed", type=Path, default=None, metavar="DIR",
                       help="copy DIR/agenda-<clip>.pdf in place of a download when it is there")
    fetch.add_argument("--delay", type=float, default=agenda_text.MIN_DELAY,
                       help="seconds after every request (default and least 2.0)")
    fetch.add_argument("--retry-skipped", action="store_true",
                       help="ask again for a meeting recorded as skipped")
    fetch.set_defaults(run=_fetch)

    dry_run = commands.add_parser("dry-run", help="print what would change and write nothing")
    window(dry_run)
    insert_empty(dry_run)
    checks(dry_run)
    dry_run.add_argument("--out", type=Path, default=None, metavar="FILE",
                         help="save the whole plan to this file as JSON lines")
    dry_run.set_defaults(run=_dry_run)

    apply = commands.add_parser("apply", help="write the text onto the stored rows (only with --yes)")
    window(apply)
    insert_empty(apply)
    checks(apply)
    apply.add_argument("--applied", required=True, type=Path, metavar="FILE",
                       help="append one JSON line per meeting written to this file; requeue reads it")
    apply.add_argument("--record", type=Path, default=None, metavar="FILE",
                       help="append to FILE, before each meeting's transaction, the six columns of every row "
                            "before and after, and after it what was written; undo and check read it")
    apply.add_argument("--yes", action="store_true", help="write; without it, print what would be written")
    apply.set_defaults(run=_apply)

    undo = commands.add_parser(
        "undo", help="put back what an apply with --record wrote (only with --yes)")
    undo.add_argument("--record", required=True, type=Path, metavar="FILE", help="the record the apply wrote")
    undo.add_argument("--meeting-id", type=int, default=None, metavar="N",
                      help="undo only the meeting with this id (the record's meeting_id)")
    undo.add_argument("--yes", action="store_true", help="write; without it, print what would be put back")
    undo.set_defaults(run=_undo)

    check = commands.add_parser(
        "check", help="print per year what holds agenda text and what was left; writes nothing")
    window(check)
    check.add_argument("--record", type=Path, default=None, metavar="FILE",
                       help="also say whether every row the record lists as updated still holds what was written")
    check.add_argument("--minutes-cache", type=Path, default=None, metavar="DIR",
                       help="as for dry-run: the minutes cache the apply was given")
    check.add_argument("--skip-agenda-flag", action="append", default=[], metavar="KIND",
                       choices=agenda_text.REPORT_ONLY_AGENDA_FLAGS,
                       help="as for dry-run: the flags the apply was told to skip; repeatable")
    hold_clips(check)
    check.set_defaults(run=_check)

    requeue = commands.add_parser(
        "requeue", help="queue rows the apply changed for the item pipeline (only with --yes)")
    requeue.add_argument("--applied", required=True, type=Path, metavar="FILE",
                         help="the file apply wrote")
    requeue.add_argument("--queued", type=Path, default=None, metavar="FILE",
                         help="the record of what was queued; needed to write, and to know what is re-run")
    mode = requeue.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="print what is left to queue and what is re-run")
    mode.add_argument("--meeting-date", type=date.fromisoformat, default=None, metavar="YYYY-MM-DD",
                      help="queue the meeting of this date")
    # dest: `run` is the sub-command's function (set_defaults above).
    mode.add_argument("--run", dest="run_meetings", action="store_true",
                      help="queue a meeting, run the item path on it, then the next; needs --max-meetings")
    requeue.add_argument("--max-meetings", type=int, default=None, metavar="N",
                         help="with --run: the most meetings to queue and run")
    requeue.add_argument("--allow-other-pending", action="store_true",
                         help="with --run: go on though other rows of the city are already pending")
    requeue.add_argument("--before-since", action="store_true",
                         help="with --list: print the count of changed rows before --since, which are never queued")
    requeue.add_argument("--since", type=date.fromisoformat, default=agenda_text.AI_RERUN_SINCE,
                         metavar="YYYY-MM-DD",
                         help=f"queue nothing dated before this (default {agenda_text.AI_RERUN_SINCE})")
    requeue.add_argument("--yes", action="store_true", help="write; without it, print what would be written")
    requeue.set_defaults(run=_requeue)

    args = parser.parse_args(argv)
    if args.command == "requeue":
        if args.run_meetings and args.max_meetings is None:
            parser.error("--run needs --max-meetings")
        if args.yes and not args.list and args.queued is None:
            parser.error("--queued FILE is needed to write")
    try:
        return args.run(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
