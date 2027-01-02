"""Set each Birmingham minutes vote's own passage against its meeting's agenda items: a read-only dry
run that puts every vote in one state and writes the rulings queue, and a guarded apply that writes
only the new links of the methods switched on (`docket.services.vote_passage_rematch`).

    python scripts/rematch_vote_passages.py --city birmingham --cache DIR [--year Y ...] [--clip N ...]
        [--hold-clips FILE] [--out FILE] [--queue DIR] [--figures FILE]

The dry run. `--cache DIR` holds the city's minutes texts as `minutes-<clip>.txt` (the cache
of `docs/research/2027-01-01-vote-links-finish/fetch_city_documents.py`, its `minutes/`
directory). `--year` and `--clip` choose the archived meetings; neither means every one.
`--hold-clips FILE` names clips, one per line (`#` begins a comment), whose meetings are
listed `held` and given no vote: kept out of the apply and the queue alike. It prints one
line per year and one for the total,

    year=2010 meetings=53 read=52 votes=405 linked_before=74 no_item_ruled=2 new_link=164 (amount=20 case_number=21 text=123) confirmed=70 unconfirmed=2 (manual=0) contradicted=1 (manual=1) consent_differs=1 (manual=0 items=12) stretch_items=84 suggestion=50 (consent_section=37 cited_number=3 text+order=8 text+series=2) no_item_suggestion=12 unlinked=105 (no_candidate=61 two_or_more=18 ...) video=0 held=0 would_link=58.8%

where `votes` are the minutes votes read, `linked_before` those with an active link,
`would_link` the share `linked_before` and `new_link` make together, `unconfirmed`,
`contradicted` and `consent_differs` the active links the matcher does not confirm (it
proposes nothing; it would replace a one-to-one link; a consent vote's set differs, item by
item, `items` the differing items), `stretch_items` the items the agenda does not mark consent
whose documents the consent vote adopted and no link names, the bracket after `unlinked` each reason (the matcher's,
and `no_passage`, `reader_differs`, `passages_differ`, `no_cached_text` for a vote the rules
did not reach), and then `nothing written`. `--out FILE` saves the whole plan as JSON,
`--queue DIR` writes `queue-<year>.jsonl` (the votes left for a ruling: `suggestion`,
`no_item_suggestion`, `unlinked`, `unconfirmed`, `contradicted`, and a consent vote in any state
as one yes/no line per item its links and the proposals differ on; the printed count is the lines written) and `--figures FILE`
saves the printed lines; each is written over.

    python scripts/rematch_vote_passages.py --city birmingham --cache DIR --year 2010 --apply --save FILE --expect N
    python scripts/rematch_vote_passages.py --city birmingham --plan FILE --apply --save FILE --expect N

The apply. The plan is computed as above, or read from `--plan FILE` (a dry run's `--out`,
so that what is written is what was hand-checked; its city must be `--city`). `--expect N`
is the dry run's `new_link` count, `--save FILE` a file that does not exist, to which the
rows to be written (vote id, item id, method) are saved before the first statement. It then
prints `nothing to do`, or

    written=<rows> votes=<n> hidden=<pairs left alone> skipped=<votes linked meanwhile> refused=<meetings> saved=<path>

Exit 0; 1 for an unknown city; 2 for a file or an argument that is wrong (a cache or plan
that is not there, a save file that exists, `--apply` without `--save` and `--expect`); 3 for
a refused write (`--expect` not the plan's count, a meeting whose row count was not the
planned one and was rolled back). Plan `birmingham-vote-rematch`, M2 and M2b.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from docket.services.heading_links import NOTHING_TO_DO, Refused
from docket.services.vote_passage_rematch import (
    apply_rematch,
    figures_line,
    plan_rematch,
    write_queue,
)


def read_hold_clips(path: Path) -> list[str]:
    """The clip ids of a hold file: one per line, blank lines and `#` comments passed over."""
    clips = []
    for line in path.read_text(encoding="utf-8").splitlines():
        clip = line.split("#", 1)[0].strip()
        if clip:
            clips.append(clip)
    return clips


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--city", required=True, help="municipality slug")
    parser.add_argument("--cache", type=Path, default=None, metavar="DIR", help="the cached minutes texts")
    parser.add_argument("--year", type=int, action="append", default=None, metavar="Y", help="a year; repeatable")
    parser.add_argument("--clip", action="append", default=None, metavar="N", help="a clip id; repeatable")
    parser.add_argument("--hold-clips", type=Path, default=None, metavar="FILE",
                        help="clips to keep out of the apply and the queue, one per line")
    parser.add_argument("--plan", type=Path, default=None, metavar="FILE", help="a dry run's --out to apply")
    parser.add_argument("--out", type=Path, default=None, metavar="FILE", help="save the plan as JSON")
    parser.add_argument("--queue", type=Path, default=None, metavar="DIR", help="write queue-<year>.jsonl here")
    parser.add_argument("--figures", type=Path, default=None, metavar="FILE", help="save the printed lines")
    parser.add_argument("--apply", action="store_true", help="write the new links")
    parser.add_argument("--save", type=Path, default=None, metavar="FILE", help="where the rows to write are saved")
    parser.add_argument("--expect", type=int, default=None, metavar="N", help="the dry run's new_link count")
    args = parser.parse_args(argv)

    if args.apply and (args.save is None or args.expect is None):
        print("--apply needs --save FILE and --expect N", file=sys.stderr)
        return 2
    if not args.apply and (args.save is not None or args.expect is not None):
        print("--save and --expect go with --apply", file=sys.stderr)
        return 2
    if args.plan is None and args.cache is None:
        print("--cache DIR is needed unless --plan FILE is given", file=sys.stderr)
        return 2
    if args.cache is not None and not args.cache.is_dir():
        print(f"{args.cache} is not a directory", file=sys.stderr)
        return 2
    hold = []
    if args.hold_clips is not None:
        if not args.hold_clips.is_file():
            print(f"{args.hold_clips} is not there", file=sys.stderr)
            return 2
        hold = read_hold_clips(args.hold_clips)

    if args.plan is not None:
        if not args.plan.is_file():
            print(f"{args.plan} is not there", file=sys.stderr)
            return 2
        with open(args.plan, encoding="utf-8") as handle:
            plan = json.load(handle)
        if plan.get("slug") != args.city:
            print(f"{args.plan} is a plan of {plan.get('slug')!r}, not {args.city!r}", file=sys.stderr)
            return 2
    else:
        try:
            plan = plan_rematch(args.city, args.cache, years=args.year, clips=args.clip, hold_clips=hold)
        except ValueError as error:
            print(error, file=sys.stderr)
            return 1

    lines = [figures_line(f"year={year}", counts) for year, counts in plan["years"].items()]
    lines.append(figures_line("total", plan["counts"]))
    for line in lines:
        print(line)
    if args.out is not None:
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump(plan, handle, indent=1, default=str)
            handle.write("\n")
        print(f"plan: {args.out}")
    if args.queue is not None:
        paths = write_queue(plan, args.queue)
        written = sum(len(path.read_text(encoding="utf-8").splitlines()) for path in paths)
        print(f"queue: {len(paths)} files in {args.queue} ({written} lines)")
    if args.figures is not None:
        args.figures.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
        print(f"figures: {args.figures}")
    if not args.apply:
        print("nothing written")
        return 0

    try:
        result = apply_rematch(args.city, plan, args.save, expect=args.expect)
    except FileExistsError as error:
        print(error, file=sys.stderr)
        return 2
    except Refused as refusal:
        print(refusal)
        return 3
    if result["outcome"] == NOTHING_TO_DO:
        print(NOTHING_TO_DO)
        return 0
    for entry in result["meetings"]:
        if entry["outcome"] not in (NOTHING_TO_DO, "written"):
            print(entry["outcome"])
    print(f"written={result['written_rows']} votes={result['written_votes']} hidden={result['hidden']} "
          f"skipped={result['skipped']} refused={result['refused']} saved={result['save_path']}")
    return 3 if result["refused"] else 0


if __name__ == "__main__":
    sys.exit(main())
