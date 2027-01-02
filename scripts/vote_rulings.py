"""Blind sheets, merged readings, per-year rulings files and the guarded apply of Birmingham vote rulings
(plan `birmingham-vote-rulings`, M3), and the score of the rules on those readings. Every statement is in
`docket.services.vote_rulings`, the score's rules in `docket.services.vote_rulings_score`.

    python scripts/vote_rulings.py sheet --run RUN --year 2023 --split development --queue RUN/rematch/m2b/queue/queue-2023.jsonl
    python scripts/vote_rulings.py sheet --run RUN --year 2023 --split held --whole
    python scripts/vote_rulings.py sheet --run RUN --year 2024 --split development --whole --clip 1681
    python scripts/vote_rulings.py sheet --run RUN --year consent-sample --split development --lines RUN/sheets/consent-sample-lines.jsonl

``sheet`` writes the blind sheet ``RUN/sheets/<year>-<split>.md`` and the keyed table
``RUN/sheets/<year>-<split>-rows.tsv`` (the format is the module docstring of
``docs/research/2027-01-01-vote-links-finish/aids/common.py``). With ``--queue`` the rows are the queue's
votes of the meetings of the split (plan ``birmingham-vote-rematch`` writes the queue, one JSON object a
line with ``vote_id``, ``clip``, ``index`` and the rest): a per-item line of a ``consent_differs`` vote
(``asks`` a printed number, ``side`` ``links`` or ``proposal``) is a row whose ``Asks:`` is ``item <N>``, a
line whose ``index`` is None (a vote the rules did not reach) is written to the listed-with-a-reason file
``RUN/sheets/<year>-<split>-listed.tsv`` and not to the sheet, and every other line is a ``which item``
row. With ``--whole`` every stored minutes vote of every meeting of the year and split that has a cached
minutes text (no listed file); ``--clip`` narrows either to the clips named. ``--year`` is a four-digit
year, or, with ``--lines FILE`` (a file of queue lines of any years, such as the consent sample's draw),
the name of the sheet (``consent-sample``), whose meetings are the lines' clips. ``--city`` defaults to
``birmingham`` and ``--cache`` to ``RUN/cache``. It prints the sheet's head line, then ``sheet=<path>
table=<path>``, with ``--queue`` or ``--lines`` ``listed=<path> rows=<n>``, ``agendas-from-items=<dir> files=<n>``, and, for
whatever was left out, ``skipped: <reason>=<n>``. The sheet prints no vote id and nothing of what any program
proposed; the table does (its last column is the line's ``side``). For every meeting of the sheet it also
writes ``RUN/cache/agendas-from-items/<clip>.txt``, the meeting's stored items as the copy has them (one
block per printed number: ``ITEM <N>``, the title, the description), which the aids search after the
agenda's text and accept a quotation from, for an item whose words are not in the agenda's text (an
addendum the video player listed, a meeting with no cached agenda; conventions, item 9).

    python scripts/vote_rulings.py agendas-from-items --run RUN --year 2023 --split held [--city birmingham] [--cache RUN/cache]

``agendas-from-items`` writes those files for an existing sheet without rebuilding or touching it: the clips
are read from the keyed table's ``clip`` column alone, the items from the database. It prints
``agendas-from-items=<dir> files=<n> clips=<n>`` and, for a clip of the table with no meeting on this database,
``no meeting: <clips>``.

    python scripts/vote_rulings.py batches --run RUN [--out RUN/readings/batches.tsv] [--limit 40]

``batches`` cuts the rows of every sheet under ``RUN/sheets`` into reader batches of at most ``--limit``
rows, a meeting's rows never split (a meeting alone over the limit is a batch of its own, and is named),
and writes ``sheet  split  batch  rows`` (the batch ``2023-dev-1``, ``2023-held-1``,
``consent-sample-dev-1``; the rows as ``--rows`` takes them, ``1-38``). It reads the keyed tables' ``n``
and ``clip`` columns and prints counts only.

    python scripts/vote_rulings.py listing --run RUN --year 2023 --queue FILE [--out FILE]

``listing`` writes the designers' file, one JSON object per development row of the queue with the sheet's
row number and key and the queue's state, method, candidates, neighbours and existing links; held clips
are left out. Default ``RUN/listing/<year>-development.jsonl``. The development sheet must exist.

    python scripts/vote_rulings.py merge --a A-*.tsv --b B-*.tsv [--c C-*.tsv] --out merged.tsv [--table ROWS.tsv]

``merge`` puts the readers' files together: every row read by A or B, a differing row settled by C; a row
only one of the two read differs, the missing side empty, until C reads it (the files named are all it
takes: a reading set aside is simply not named). It prints ``rows=<n> same=<n> differed=<n> unsure=<n>
third: with A=<n> with B=<n> neither=<n>`` and writes the table; a differing row with no C reading prints
``unsettled rows: <n, n, ...>``, writes nothing and exits 2. ``--table`` fills the ``id`` column from the
keyed table.

    python scripts/vote_rulings.py file --merged merged.tsv --out docs/runbooks/birmingham-vote-rulings/2023.md [--held] [--table ROWS.tsv] [--conventions-sha256 HEX[,HEX...]] [--city birmingham --name-replaced-links [--cache RUN/cache]]

``file`` writes the year's rulings file in the three line forms (``item <N>``, ``none``, and ``consent item <N> |
yes|no`` for a row that asked about one item, several of which may stand beside one ``item`` or ``none`` line
of the same vote) and prints ``wrote <path>: lines=<n> item=<a> none=<b> consent item=<c> merged
sha256=<hash>``. The printed number of a yes/no row is the keyed table's ``asks`` (the merged table does not
carry it): ``--table`` names the table, and without it the one beside the merged table by the run's layout
is read (``RUN/readings/<year>/<split>/<file>`` to ``RUN/sheets/<year>-<split>-rows.tsv``); a yes/no row no
table explains is refused (exit 2). ``--conventions-sha256`` is the sha256 of the conventions the rows were
read under, which the head names; when the conventions were revised between the batches, every hash, in
order, with commas between. Each is a full digest (64 lower-case hex digits), or exit 2. Without the option
the head names the hash of the conventions file as it stands at writing, and says so.

``--name-replaced-links``, with ``--city``, reads the active links of the file's votes from the database
``DATABASE_URL`` names, read-only, and writes ``replaces link <item id>[, <item id>...]; `` before the reader's
note on each ``item`` or ``none`` line whose ruling contradicts every active link of its vote. A vote with a
contradicted link made by hand, one a reader was unsure of, the consent agenda's own vote, and a vote another of
whose links agrees with the ruling are not named but listed at the foot of the file, with any line ``apply``
would not place. The votes are found as ``apply`` finds them, by the cached minutes
(``--cache``; by default ``RUN/cache`` by the run's layout). It prints a second line, ``replaced links=<n> of <m>
votes; listed, not named: by hand=<a> unsure=<b> consent vote=<c> some agree=<d> not placed=<e>``. Without the
option no database is read and no link is named.

    python scripts/vote_rulings.py apply --city birmingham --rulings FILE --cache RUN/cache
    python scripts/vote_rulings.py apply --city birmingham --rulings FILE --cache RUN/cache --expect N --save FILE --yes

``apply`` prints one line per ruling, ``<key>: <state>`` (``would link``, ``would mark``, either with
`` (replacing link <item id>[, <item id>...])``, ``left alone: has an active link``, ``left alone: marked
<reason>``, ``not found: <why>``, ``refused: twin clip``, ``refused: <why>`` for a line whose note names links to
replace that are not the vote's active links, every one and no other, or are manual; after a write the first two
read ``linked`` and ``marked``), for a consent-item line ``<key> consent item <N>: <state>``
(``confirmed``, ``would link``, ``would hide``, ``left alone: manual link``; after a write ``linked`` and
``hidden``), then ``would link=<n> would mark=<n> would replace=<n> would hide=<n> confirmed=<n>[ expected=<N>]``
(``would replace`` the links hidden because a line names them, ``would hide`` the links a consent-item ``no``
hides) and one of ``nothing written; --yes writes``, ``linked=<n> marked=<n> replaced=<n> hidden=<n>
saved=<path>``, ``nothing to do``, or ``refused: ...`` on stderr. ``--expect`` is ``would link`` + ``would mark`` +
``would hide``; the links replaced go with their line's one link or mark and are not counted. Without ``--yes``
it is a dry run in a transaction declared read-only; ``--yes`` needs ``--expect`` and ``--save``.

    python scripts/vote_rulings.py check --city birmingham [--by-year]
    python scripts/vote_rulings.py page --run RUN --city birmingham --out docs/research/2027-01-01-vote-links-finish/try-it/data

``check`` prints the lines of ``scripts/hide_heading_links.py check`` and then ``linked by ruling=<votes>
(<links> links) hidden by ruling=<n> undone rulings=<n>``. ``page`` writes ``status.json`` and
``rulings-<year>.json`` and prints ``status=<path>`` and one ``<year>: rows=<n> held=<n>`` per batch with a
merged table (the years newest first, then a named batch such as ``consent-sample``), no row.

    python scripts/vote_rulings.py score --run RUN --plan PLAN.json --class held_out --commit SHA
    python scripts/vote_rulings.py score --run RUN --plan PLAN.json --class reserve --commit SHA --final --seed S [--links 300] [--unlinked 100]

``score`` sets the links and suggestions of a rematch dry run's plan file against the merged readings of one
class of meetings and prints counts and rates, never a row: by method, by year, the unlinked side by reason,
the roles, the consent sample item by item, and for each method and the whole whether it ``passes`` the gate.
``--class tuning`` is the development readings, never a score; ``held_out`` and ``reserve`` are sealed, and a
run on either is written to ``RUN/scores/log.tsv`` before a reading is opened. ``reserve`` is scored only with
``--final``, which draws its links and unlinked votes by the seed and takes no other class. ``--commit`` must
be the checkout's HEAD with nothing changed under ``src/``. Each refusal is exit 2. The rules of the score are
the module docstring of ``docket.services.vote_rulings_score``.

Exit status: 0 done (a dry run, ``nothing to do`` and ``check: ok`` included); 1 an unknown city; 2 a
file that is missing or does not parse, a save file that exists, ``--yes`` without ``--expect`` and
``--save``, a merge with unsettled rows, or bad arguments; 3 a refused write, nothing written; 4 a check
that found a fault.
"""

from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

from docket.services import vote_rulings, vote_rulings_score
from docket.services.heading_links import DRY_RUN, NOT_AS_EXPECTED, NOTHING_TO_DO, Refused

# Run as a file, the script's own directory is on the path and the repository root is not; the check's
# lines are printed by the sibling script's function, not copied.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.hide_heading_links import CHECK_FAILED, check_lines  # noqa: E402


def _year(word: str):
    """A four-digit year as a number, or the name of a sheet built from a file of lines."""
    if word.isdigit() and len(word) == 4:
        return int(word)
    if word and word[0].isalpha() and word == word.lower() and all(c.isalnum() or c == "-" for c in word):
        return word
    raise argparse.ArgumentTypeError(f"a four-digit year, as 2023, or a name of lower-case letters, digits and hyphens, "
                                     f"as consent-sample, not {word!r}")


def _sheet(args) -> int:
    if bool(args.queue) == bool(args.whole):
        print("sheet needs --queue FILE (or --lines FILE) or --whole, not both", file=sys.stderr)
        return 2
    cache = args.cache if args.cache is not None else args.run / "cache"
    planned = vote_rulings.sheet_rows(args.city, args.year, args.split, queue=args.queue, whole=args.whole,
                                      cache=cache, clips=args.clip)
    sheet, table = vote_rulings.sheet_paths(args.run, args.year, args.split)
    sheet.parent.mkdir(parents=True, exist_ok=True)
    text = vote_rulings.sheet_text(args.year, args.split, planned)
    sheet.write_text(text, encoding="utf-8")
    table.write_text(vote_rulings.table_text(planned), encoding="utf-8")
    print(text.split("\n", 1)[0])
    print(f"sheet={sheet} table={table}")
    if args.queue is not None:
        listed = vote_rulings.listed_path(args.run, args.year, args.split)
        listed.write_text(vote_rulings.listed_text(planned), encoding="utf-8")
        print(f"listed={listed} rows={len(planned['listed'])}")
    texts = vote_rulings.write_items_texts(cache, planned)
    print(f"agendas-from-items={vote_rulings.items_texts_dir(cache)} files={len(texts)}")
    for reason, n in sorted(planned["skipped"].items()):
        print(f"skipped: {reason}={n}")
    return 0


def _agendas_from_items(args) -> int:
    result = vote_rulings.items_texts_for_sheet(args.run, args.year, args.split, slug=args.city, cache=args.cache)
    print(f"agendas-from-items={result['directory']} files={len(result['written'])} clips={result['clips']}")
    if result["no_meeting"]:
        print("no meeting: " + " ".join(result["no_meeting"]))
    return 0


def _batches(args) -> int:
    result = vote_rulings.write_batches(args.run, args.out, limit=args.limit)
    print(f"batches={result['path']}")
    for name, counts in result["sheets"].items():
        print(f"{name}: rows={counts['rows']} batches={counts['batches']}")
    for name, n in result["over_limit"]:
        print(f"over the limit of {args.limit}: {name} ({n} rows of one meeting)")
    return 0


def _listing(args) -> int:
    result = vote_rulings.write_listing(args.run, args.year, args.queue, args.out)
    print(f"listing={result['path']} rows={result['rows']} held left out={result['held_left_out']} "
          f"not in the sheet={result['not_in_sheet']}")
    return 0


def _merge(args) -> int:
    result = vote_rulings.merge_readings(args.a, args.b, args.c or [], args.out, table=args.table)
    third = result["third"]
    print(f"rows={result['rows']} same={result['same']} differed={result['differed']} unsure={result['unsure']} "
          f"third: with A={third['with_a']} with B={third['with_b']} neither={third['with_neither']}")
    if result["unsettled"]:
        print("unsettled rows: " + ", ".join(map(str, result["unsettled"])), file=sys.stderr)
        return 2
    print(f"merged={result['path']}")
    return 0


def _file(args) -> int:
    if args.name_replaced_links and not args.city:
        print("--name-replaced-links needs --city SLUG, whose links it reads", file=sys.stderr)
        return 2
    if not args.name_replaced_links and (args.city or args.cache):
        print("--city and --cache go with --name-replaced-links; without it no database is read", file=sys.stderr)
        return 2
    result = vote_rulings.write_rulings_file(args.merged, args.out, held=args.held, table=args.table,
                                             conventions_sha256=args.conventions_sha256, slug=args.city, cache=args.cache)
    print(f"wrote {result['path']}: lines={result['lines']} item={result['items']} none={result['none']} "
          f"consent item={result['consent_items']} merged sha256={result['sha256']}")
    if args.name_replaced_links:
        listed = " ".join(f"{kind.replace('_', ' ')}={len(keys)}" for kind, keys in result["not_named"].items())
        print(f"replaced links={result['replaced']} of {result['replacing']} votes; listed, not named: {listed}")
    return 0


def _apply(args, rulings: list[dict]) -> int:
    try:
        result = vote_rulings.apply_rulings(args.city, rulings, args.cache, write=args.yes, expect=args.expect,
                                            save_path=args.save)
    except FileExistsError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except Refused as exc:
        print(str(exc), file=sys.stderr)
        return 3
    written = result["outcome"] not in (NOTHING_TO_DO, NOT_AS_EXPECTED, DRY_RUN)
    lines = []
    for state in result["states"]:
        said = state["state"]
        if written:
            said = said.replace(vote_rulings.WOULD_LINK, vote_rulings.LINKED, 1).replace(
                vote_rulings.WOULD_MARK, vote_rulings.MARKED, 1).replace(vote_rulings.WOULD_HIDE, vote_rulings.HIDDEN, 1)
        name = state["key"]
        if state["kind"] == vote_rulings.CONSENT_ITEM:     # several lines may share a key: name the item asked about
            name += f" consent item {state['item']}"
        lines.append(f"{name}: {said}")
    lines += [f"warning: {warning}" for warning in result["warnings"]]
    if result["outcome"] == NOTHING_TO_DO:
        print("\n".join([*lines, "nothing to do"]))
        return 0
    lines.append(f"would link={result['would_link']} would mark={result['would_mark']} "
                 f"would replace={result['would_replace']} would hide={result['would_hide']} "
                 f"confirmed={result['confirmed']}" + ("" if args.expect is None else f" expected={args.expect}"))
    if result["outcome"] == NOT_AS_EXPECTED:
        print("\n".join(lines), flush=True)
        print("refused: the count is not the one expected; nothing written", file=sys.stderr)
        return 3
    if result["outcome"] == DRY_RUN:
        lines.append("nothing written; --yes writes")
    else:
        lines.append(f"linked={result['linked']} marked={result['marked']} replaced={result['replaced']} hidden={result['hidden']} "
                     f"saved={result['save_path']}")
    print("\n".join(lines))
    return 0


def _check(args) -> int:
    result = vote_rulings.check_rulings(args.city, by_year=args.by_year)
    lines = check_lines(result)
    lines.insert(len(lines) - 1, f"linked by ruling={result['ruling_votes']} ({result['ruling_links']} links) "
                                 f"hidden by ruling={result['ruling_hidden']} undone rulings={result['ruling_undone']}")
    print("\n".join(lines))
    return 0 if result["ok"] else CHECK_FAILED


def _page(args) -> int:
    result = vote_rulings.page_data(args.run, args.city, args.out)
    print(f"status={result['status_path']}")
    for year, counts in result["years"].items():    # the years newest first, then the named batches
        print(f"{year}: rows={counts['rows']} held={counts['held']}")
    return 0


def _score(args, words: list[str]) -> int:
    print("\n".join(vote_rulings_score.score(
        args.run, args.plan, args.class_name, commit=args.commit, command=shlex.join(["vote_rulings.py", *words]),
        final=args.final, links=args.links, unlinked=args.unlinked, seed=args.seed)))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)

    sheet = commands.add_parser("sheet", help="write a year's blind sheet and its keyed table")
    sheet.add_argument("--run", required=True, type=Path, metavar="RUN", help="the run directory, outside the repository")
    sheet.add_argument("--year", required=True, type=_year, help="a four-digit year, or with --lines the sheet's name")
    sheet.add_argument("--split", required=True, choices=vote_rulings.SPLITS)
    sheet.add_argument("--queue", type=Path, default=None, metavar="FILE", help="the rematch's queue-<year>.jsonl")
    sheet.add_argument("--lines", dest="queue", type=Path, metavar="FILE",
                       help="a file of queue lines of any years, for a sheet named rather than dated")
    sheet.add_argument("--whole", action="store_true", help="every minutes vote of the meetings of the split")
    sheet.add_argument("--clip", action="append", default=None, metavar="CLIP", help="only this clip (repeatable)")
    sheet.add_argument("--city", default="birmingham", help="municipality slug")
    sheet.add_argument("--cache", type=Path, default=None, metavar="DIR", help="the cache directory; RUN/cache")

    texts = commands.add_parser("agendas-from-items",
                                help="write RUN/cache/agendas-from-items/<clip>.txt for the meetings of an existing sheet")
    texts.add_argument("--run", required=True, type=Path, metavar="RUN")
    texts.add_argument("--year", required=True, type=_year, help="a four-digit year, or the sheet's name")
    texts.add_argument("--split", required=True, choices=vote_rulings.SPLITS)
    texts.add_argument("--city", default="birmingham", help="municipality slug")
    texts.add_argument("--cache", type=Path, default=None, metavar="DIR", help="the cache directory; RUN/cache")

    batches = commands.add_parser("batches", help="write RUN/readings/batches.tsv: the reader batches of every sheet")
    batches.add_argument("--run", required=True, type=Path, metavar="RUN")
    batches.add_argument("--out", type=Path, default=None, metavar="FILE", help="RUN/readings/batches.tsv")
    batches.add_argument("--limit", type=int, default=vote_rulings.BATCH_LIMIT, metavar="N", help="rows in a batch, at most")

    listing = commands.add_parser("listing", help="write the designers' file of development rows; needs the sheet")
    listing.add_argument("--run", required=True, type=Path, metavar="RUN")
    listing.add_argument("--year", required=True, type=int)
    listing.add_argument("--queue", required=True, type=Path, metavar="FILE")
    listing.add_argument("--out", type=Path, default=None, metavar="FILE")

    merge = commands.add_parser("merge", help="one table from readers A and B, and C on the rows they differ on")
    merge.add_argument("--a", required=True, nargs="+", type=Path, metavar="FILE")
    merge.add_argument("--b", required=True, nargs="+", type=Path, metavar="FILE")
    merge.add_argument("--c", nargs="*", type=Path, default=[], metavar="FILE")
    merge.add_argument("--out", required=True, type=Path, metavar="FILE")
    merge.add_argument("--table", type=Path, default=None, metavar="FILE", help="the keyed table, for the id column")

    filed = commands.add_parser("file", help="write the per-year rulings file from a merged table")
    filed.add_argument("--merged", required=True, type=Path, metavar="FILE")
    filed.add_argument("--out", required=True, type=Path, metavar="FILE")
    filed.add_argument("--held", action="store_true", help="the rows are of held meetings")
    filed.add_argument("--table", type=Path, default=None, metavar="FILE",
                       help="the keyed table, which says which item a yes/no row asked about; by default the one "
                            "beside the merged table by the run's layout (RUN/sheets/<year>-<split>-rows.tsv)")
    filed.add_argument("--conventions-sha256", type=lambda word: word.split(","), default=None, metavar="HEX,...",
                       help="the sha256 of the conventions the rows were read under, or every one, in order, when they were "
                            "revised between the batches; by default the live file's, and the head says so")
    filed.add_argument("--name-replaced-links", action="store_true",
                       help="name on each line the active links of its vote that the ruling replaces, read from the database "
                            "(read-only), and list at the foot the votes whose contradicted links it does not name")
    filed.add_argument("--city", default=None, help="municipality slug; --name-replaced-links needs it")
    filed.add_argument("--cache", type=Path, default=None, metavar="DIR",
                       help="the cache directory --name-replaced-links finds the votes by; RUN/cache by the run's layout")

    apply = commands.add_parser("apply", help="write approved rulings as manual links and marks; a dry run without --yes")
    apply.add_argument("--city", required=True, help="municipality slug")
    apply.add_argument("--rulings", required=True, type=Path, metavar="FILE")
    apply.add_argument("--cache", required=True, type=Path, metavar="DIR", help="the cache directory (minutes/ under it)")
    apply.add_argument("--expect", type=int, default=None, metavar="N", help="would link + would mark + would hide; --yes needs it")
    apply.add_argument("--save", type=Path, default=None, metavar="FILE", help="never written over; --yes needs it")
    apply.add_argument("--yes", action="store_true", help="write; without it nothing is written")

    check = commands.add_parser("check", help="the heading-links check with the rulings' counts; writes no row")
    check.add_argument("--city", required=True)
    check.add_argument("--by-year", action="store_true")

    page = commands.add_parser("page", help="write the try-it page's status.json and rulings-<year>.json")
    page.add_argument("--run", required=True, type=Path, metavar="RUN")
    page.add_argument("--city", required=True)
    page.add_argument("--out", required=True, type=Path, metavar="DIR")

    score = commands.add_parser("score", help="a rematch plan against one class's merged readings: counts and rates only")
    score.add_argument("--run", required=True, type=Path, metavar="RUN")
    score.add_argument("--plan", required=True, type=Path, metavar="FILE", help="the rematch's dry-run plan, a JSON file")
    score.add_argument("--class", dest="class_name", required=True, choices=vote_rulings_score.CLASS_NAMES)
    score.add_argument("--commit", required=True, metavar="SHA", help="the checkout's HEAD, nothing changed under src/")
    score.add_argument("--final", action="store_true", help="the final check, on class reserve alone; needs --seed")
    score.add_argument("--links", type=int, default=None, metavar="N", help="links drawn by --final; 300")
    score.add_argument("--unlinked", type=int, default=None, metavar="N", help="unlinked votes drawn by --final; 100")
    score.add_argument("--seed", default=None, metavar="S", help="the seed of --final's draw")

    args = parser.parse_args(argv)

    rulings = None
    try:
        if args.command == "apply":
            if args.yes and (args.expect is None or args.save is None):
                print("apply --yes needs --expect N and --save FILE", file=sys.stderr)
                return 2
            rulings = vote_rulings.read_rulings(args.rulings)
        elif args.command == "sheet" and args.queue is not None:
            vote_rulings.read_queue(args.queue)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    try:
        if args.command == "sheet":
            return _sheet(args)
        if args.command == "agendas-from-items":
            return _agendas_from_items(args)
        if args.command == "batches":
            return _batches(args)
        if args.command == "listing":
            return _listing(args)
        if args.command == "merge":
            return _merge(args)
        if args.command == "file":
            return _file(args)
        if args.command == "apply":
            return _apply(args, rulings)
        if args.command == "check":
            return _check(args)
        if args.command == "score":
            return _score(args, sys.argv[1:] if argv is None else argv)
        return _page(args)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1 if args.command in ("apply", "check", "file", "page", "sheet", "agendas-from-items") and "municipality" in str(exc) else 2
    except OSError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
