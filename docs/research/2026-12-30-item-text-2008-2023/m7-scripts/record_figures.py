"""Plan `birmingham-item-text-2008-2023`, M7: the figures of each year's apply, read from saved files.

    record_figures.py --run DIR --runbook FILE

`DIR` is the run directory outside the repository (`/home/thinkdarrell/docket-pub-runs/item-text`).
It holds the plans of the read-only dry runs of 2026-12-31 (`out/agenda-plan-<year>.jsonl`) and,
under `out/apply`, every output the runbook's steps saved on the day of the apply. `FILE` is the
runbook, whose table of approved figures (step 3b) each year is held to.

This script opens no database and asks nothing of the network. It only reads: it opens no file
for writing and prints to standard output. It prints counts, years, clips, times, sizes and file
names: no title and no agenda text. Every time printed is UTC; a file's time is its last
modification, so for a file written more than once it is the last write.

Sections:

  A  each year's dry run against the runbook's table, and its plan against the plan of 2026-12-31
  B  each year's apply without `--yes`
  C  each year's apply with `--yes`: what it printed, and what the record file holds
  D  each year's check
  E  each year's files and their times, in the order the applies were made
  F  the size lines and the links lines
  G  the two pauses, the ten items, the check of all sixteen years
  H  the record's old values against the export made before the first apply
  I  what the runbook names and the directory lacks, and what it holds beyond the runbook
  J  the rows of the runbook's Record table, written from the figures above
"""

from __future__ import annotations

import argparse
import csv
import datetime
import itertools
import json
import re
import sys
from pathlib import Path

YEARS = list(range(2023, 2007, -1))
ALLOWED = {2008, 2009, 2011, 2014, 2015, 2020}
PAUSE_YEARS = (2023, 2011)
VACUUM_AFTER = (2020, 2016, 2012, 2008)
SIX = ("title", "description", "is_consent", "sponsor", "dollars_amount", "topic")


def utc(path: Path) -> str:
    if not path.exists():
        return "absent"
    stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime, datetime.timezone.utc)
    return stamp.strftime("%Y-%m-%d %H:%M:%SZ")


def lines_of(path: Path) -> list[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def first(lines: list[str], prefix: str) -> str | None:
    for line in lines:
        if line.startswith(prefix):
            return line
    return None


def jsonl(path: Path) -> list[dict]:
    out = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                out.append(json.loads(line))
    return out


def runbook_table(path: Path) -> dict[int, dict]:
    """The step 3b table: one row a year."""
    table = {}
    for line in lines_of(path):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 10 or not re.fullmatch(r"20\d\d", cells[0]):
            continue
        unmatched = re.fullmatch(r"(\d+) of (\d+) \(([\d.]+)%\)", cells[6])
        unexplained = re.fullmatch(r"(\d+) \(([\d.]+)%\)", cells[7])
        table[int(cells[0])] = {
            "allow": cells[1].strip("`"),
            "meetings": int(cells[2]),
            "planned": int(cells[3]),
            "skipped": int(cells[4]),
            "rows": int(cells[5]),
            "unmatched": (int(unmatched[1]), int(unmatched[2]), unmatched[3]),
            "unexplained": (int(unexplained[1]), unexplained[2]),
            "exit": int(cells[8]),
            "writes": int(cells[9]),
        }
    return table


def printed_figures(lines: list[str]) -> dict:
    """What a dry run or an apply printed, as the runbook's table names it."""
    got: dict = {}
    head = first(lines, "city=")
    m = re.search(r"meetings=(\d+)", head or "")
    got["meetings"] = int(m[1]) if m else None
    m = re.fullmatch(r"planned=(\d+) skipped=(\d+)", first(lines, "planned=") or "")
    got["planned"], got["skipped"] = (int(m[1]), int(m[2])) if m else (None, None)
    m = re.match(r"rows that would change=(\d+)", first(lines, "rows that would change=") or "")
    got["rows"] = int(m[1]) if m else None
    m = re.match(r"items to insert=(\d+)", first(lines, "items to insert=") or "")
    got["inserts"] = int(m[1]) if m else None
    m = re.match(r"unmatched=(\d+) of (\d+) rows with a marker \(([\d.]+)%\)", first(lines, "unmatched=") or "")
    got["unmatched"] = (int(m[1]), int(m[2]), m[3]) if m else None
    m = re.match(r"unexplained=(\d+) of \d+ rows with a marker \(([\d.]+)%\)", first(lines, "unexplained=") or "")
    got["unexplained"] = (int(m[1]), m[2]) if m else None
    m = re.match(r"number-only guard: version_mismatch meetings=(\d+) number-only rows withheld=(\d+) ", first(lines, "number-only guard:") or "")
    got["guard"] = (int(m[1]), int(m[2])) if m else None
    m = re.fullmatch(r"--hold-clips: clips named=(\d+) meetings held by ruling=(\d+)", first(lines, "--hold-clips:") or "")
    got["hold"] = (int(m[1]), int(m[2])) if m else None
    got["stop"] = first(lines, "STOP")
    got["hold_line"] = first(lines, "HOLD")
    got["allow_line"] = first(lines, "--allow-explained:")
    got["nothing"] = first(lines, "nothing written")
    got["exits"] = [line for line in lines if line.startswith("exit=")]
    return got


def meeting_lines(path: Path) -> list[str]:
    """The lines the runbook's `diff` of step 3b sets side by side."""
    return [
        f"{m['date']} clip {m['clip']} {m['status']} changes={len(m['changes'])} unmatched={len(m['unmatched'])}"
        for m in jsonl(path)
        if m.get("kind") == "meeting"
    ]


def same_value(column: str, recorded, exported: str) -> bool:
    """A record's old value against the export's cell (csv: an empty cell is NULL or '')."""
    if recorded is None or recorded == "":
        return exported == ""
    if column == "is_consent":
        return exported == ("t" if recorded else "f")
    if column == "dollars_amount":
        try:
            return float(recorded) == float(exported)
        except ValueError:
            return False
    return str(recorded) == exported


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--runbook", required=True, type=Path)
    args = parser.parse_args()
    saved = args.run / "out"
    out = saved / "apply"
    table = runbook_table(args.runbook)
    if sorted(table) != sorted(YEARS):
        print(f"the runbook's table was not read: years {sorted(table)}")
        return 2

    print("A. Each year's dry run (dry-run-<year>.txt) against the runbook's table, and plan-<year>.jsonl against agenda-plan-<year>.jsonl of 2026-12-31")
    dry = {}
    summary: dict[int, dict] = {}
    not_as_table = []
    for y in YEARS:
        row = table[y]
        got = printed_figures(lines_of(out / f"dry-run-{y}.txt"))
        dry[y] = got
        want_exit = [f"exit={row['exit']}"]
        checks = {
            "meetings": got["meetings"] == row["meetings"],
            "planned": got["planned"] == row["planned"],
            "skipped": got["skipped"] == row["skipped"],
            "rows that would change": got["rows"] == row["rows"],
            "unmatched": got["unmatched"] == row["unmatched"],
            "unexplained": got["unexplained"] == row["unexplained"],
            "exit": got["exits"] == want_exit,
            "items to insert=0": got["inserts"] == 0,
            "withheld=0": got["guard"] is not None and got["guard"][1] == 0,
            "allow line": (got["allow_line"] is not None) == (y in ALLOWED),
            "STOP line": (got["stop"] is not None) == (y in ALLOWED),
            "no HOLD line": got["hold_line"] is None,
        }
        differs = [name for name, ok in checks.items() if not ok]
        if differs:
            not_as_table.append(y)
        old = meeting_lines(saved / f"agenda-plan-{y}.jsonl")
        new = meeting_lines(out / f"plan-{y}.jsonl")
        moved = [(a, b) for a, b in zip(old, new) if a != b]
        summary[y] = {"dry_time": utc(out / f"dry-run-{y}.txt"), "dry_ok": not differs, "dry_exits": got["exits"], "moved": moved, "got": got}
        u, e = got["unmatched"], got["unexplained"]
        print(
            f"  {y}: meetings={got['meetings']} planned={got['planned']} skipped={got['skipped']} rows that would change={got['rows']} "
            f"unmatched={u[0]} of {u[1]} ({u[2]}%) unexplained={e[0]} ({e[1]}%) items to insert={got['inserts']} "
            f"guard: version_mismatch meetings={got['guard'][0]} withheld={got['guard'][1]} hold: named={got['hold'][0]} held={got['hold'][1]} "
            f"{' '.join(got['exits']) or 'no exit line'} | as the table: {'yes' if not differs else 'NO: ' + ', '.join(differs)} "
            f"| plan lines old={len(old)} new={len(new)} differing={len(moved)}"
        )
        for a, b in moved:
            print(f"      < {a}")
            print(f"      > {b}")
    print(f"  years whose dry run is not as the table: {not_as_table or 'none'}")
    print(f"  all years: meetings={sum(d['meetings'] for d in dry.values())} planned={sum(d['planned'] for d in dry.values())} "
          f"skipped={sum(d['skipped'] for d in dry.values())} rows that would change={sum(d['rows'] for d in dry.values())} "
          f"unmatched={sum(d['unmatched'][0] for d in dry.values())} of {sum(d['unmatched'][1] for d in dry.values())} "
          f"({100 * sum(d['unmatched'][0] for d in dry.values()) / sum(d['unmatched'][1] for d in dry.values()):.2f}%) "
          f"unexplained={sum(d['unexplained'][0] for d in dry.values())} "
          f"({100 * sum(d['unexplained'][0] for d in dry.values()) / sum(d['unmatched'][1] for d in dry.values()):.2f}%)")
    print(f"  the table's own sums: meetings={sum(r['meetings'] for r in table.values())} planned={sum(r['planned'] for r in table.values())} "
          f"skipped={sum(r['skipped'] for r in table.values())} rows={sum(r['rows'] for r in table.values())} writes={sum(r['writes'] for r in table.values())}")

    print()
    print("B. Each year's apply without --yes (apply-dry-<year>.txt)")
    for y in YEARS:
        got = printed_figures(lines_of(out / f"apply-dry-{y}.txt"))
        same = all(got[k] == dry[y][k] for k in ("meetings", "planned", "skipped", "rows", "inserts", "unmatched", "unexplained", "guard", "hold"))
        print(f"  {y}: figures as the dry run's: {'yes' if same else 'NO'} | {got['nothing']!r} | {' '.join(got['exits']) or 'no exit line'}")

    print()
    print("C. Each year's apply with --yes: apply-<year>.txt, record-<year>.jsonl, applied-<year>.jsonl")
    totals = {"meetings": 0, "rows": 0}
    records: dict[int, list[dict]] = {}
    for y in YEARS:
        row = table[y]
        lines = lines_of(out / f"apply-{y}.txt")
        runs = [line for line in lines if line.startswith("record=")]
        total = first(lines, "meetings applied=") or ""
        m = re.fullmatch(r"meetings applied=(\d+) faulted=(\d+) rows updated=(\d+) items inserted=(\d+) rows left alone by the guard=(\d+)", total)
        applied, faulted, updated, inserted, left = (int(g) for g in m.groups()) if m else (None,) * 5
        size = next((g for g in (re.fullmatch(r"database size before=(\d+) after=(\d+) bytes", line) for line in lines) if g), None)
        per_meeting = [re.fullmatch(r"(\S+) clip (\S+) updated=(\d+) inserted=(\d+) left alone by the guard=(\d+)", line) for line in lines]
        per_meeting = [p for p in per_meeting if p]
        bad = [line for line in lines if "FAULT" in line or line.startswith(("STOPPED", "REFUSED"))]
        allowed_line = first(lines, "ALLOWED:")
        exits = [line for line in lines if line.startswith("exit=")]
        rec = jsonl(out / f"record-{y}.jsonl")
        records[y] = rec
        pending = [r for r in rec if r["kind"] == "pending"]
        committed = [r for r in rec if r["kind"] == "committed"]
        other = [r for r in rec if r["kind"] not in ("pending", "committed")]
        run_ids = sorted({r["run"] for r in rec})
        pend_keys = {(r["run"], r["meeting_id"]) for r in pending}
        comm_keys = {(r["run"], r["meeting_id"]) for r in committed}
        rows_pending = sum(len(r["rows"]) for r in pending)
        rows_committed = sum(len(r["updated"]) for r in committed)
        ids_pending = {row_["id"] for r in pending for row_ in r["rows"]}
        ids_committed = {i for r in committed for i in r["updated"]}
        times = sorted(r["time"] for r in rec)
        applied_file = jsonl(out / f"applied-{y}.jsonl")
        plan = [m_ for m_ in jsonl(out / f"plan-{y}.jsonl") if m_.get("kind") == "meeting"]
        plan_ids = {c["id"] for m_ in plan for c in m_["changes"]}
        plan_meetings = {m_["meeting_id"] for m_ in plan if m_["changes"]}
        after_differs = 0
        plan_new = {c["id"]: c["new"] for m_ in plan for c in m_["changes"]}
        for r in pending:
            for row_ in r["rows"]:
                new = plan_new.get(row_["id"])
                if new is None or any(str(new[c]) != str(row_["after"][c]) for c in SIX if c != "dollars_amount"):
                    after_differs += 1
        summary[y].update(applied=applied, faulted=faulted, updated=updated, left=left, inserted=inserted, t0=times[0], t1=times[-1], allowed_line=allowed_line, apply_exits=exits)
        totals["meetings"] += applied or 0
        totals["rows"] += updated or 0
        print(
            f"  {y}: runs in apply-{y}.txt={len(runs)} ({', '.join(r.split('run=')[1] for r in runs)}) | meetings applied={applied} faulted={faulted} rows updated={updated} "
            f"items inserted={inserted} left alone by the guard={left} | meeting lines={len(per_meeting)} their updated sum={sum(int(p[3]) for p in per_meeting)} "
            f"| as the table (writes={row['writes']}, rows={row['rows']}): {'yes' if (applied, updated) == (row['writes'], row['rows']) else 'NO'} "
            f"| ALLOWED line: {'yes' if allowed_line else 'no'} (expected {'yes' if y in ALLOWED else 'no'}) | FAULT/STOPPED/REFUSED lines={len(bad)} | {' '.join(exits) or 'no exit line'}"
        )
        print(f"        size printed by the apply: before={size[1] if size else None} after={size[2] if size else None} bytes")
        print(
            f"        record: lines={len(rec)} pending={len(pending)} committed={len(committed)} other={len(other)} runs={len(run_ids)} "
            f"pending with no committed line={len(pend_keys - comm_keys)} committed with no pending line={len(comm_keys - pend_keys)} "
            f"rows in pending lines={rows_pending} rows in committed lines' updated={rows_committed} same ids={'yes' if ids_pending == ids_committed else 'NO'} "
            f"left_alone={sum(len(r['left_alone']) for r in committed)} inserted={sum(len(r['inserted']) for r in committed)} inserts in pending={sum(len(r['inserts']) for r in pending)} "
            f"first line {times[0]} last line {times[-1]}"
        )
        print(
            f"        against plan-{y}.jsonl: the plan's changed ids are the record's={'yes' if plan_ids == ids_committed else 'NO'} "
            f"the plan's meetings with a change are the record's={'yes' if plan_meetings == {r['meeting_id'] for r in committed} else 'NO'} "
            f"record rows whose new values are not the plan's={after_differs} | applied-{y}.jsonl: lines={len(applied_file)} "
            f"updated={sum(len(a['updated']) for a in applied_file)} inserted={sum(len(a['inserted']) for a in applied_file)} refused={sum(len(a['refused']) for a in applied_file)}"
        )
    print(f"  all years: meetings applied={totals['meetings']} rows updated={totals['rows']}")

    print()
    print("D. Each year's check (check-<year>.txt)")
    holding_total = marker_total = 0
    year_lines = {}
    for y in YEARS:
        lines = lines_of(out / f"check-{y}.txt")
        year_line = first(lines, f"year {y}: meetings=") or ""
        year_lines[y] = year_line
        m = re.search(r"rows with a marker=(\d+) holding agenda text=(\d+) \(([\d.]+)%\) still to change=(\d+) withheld by the guard=(\d+) left by code: addendum=(\d+) clerk_note=(\d+) gap=(\d+) differs=(\d+) matched with no text to write=(\d+) in skipped meetings=(\d+)", year_line)
        marker, holding, share, still, withheld, addendum, clerk, gap, differs_, notext, skipped = m.groups()
        holding_total += int(holding)
        marker_total += int(marker)
        rec_line = first(lines, f"record year {y}:") or ""
        nomark = first(lines, f"year {y}: rows without a marker") or ""
        exits = [line for line in lines if line.startswith("exit=")]
        last = [line for line in lines if not line.startswith("exit=")][-1]
        held = first(lines, f"year {y}: skipped, held by ruling:")
        pend = [line for line in lines if line.startswith("record: pending with no committed line")]
        summary[y].update(marker=marker, holding=holding, share=share, check_last=last, check_exits=exits, held=held)
        print(
            f"  {y}: rows with a marker={marker} holding agenda text={holding} ({share}%) still to change={still} withheld by the guard={withheld} "
            f"addendum={addendum} clerk_note={clerk} gap={gap} differs={differs_} no text to write={notext} in skipped meetings={skipped} | {nomark.split(': ', 1)[-1]}"
        )
        print(f"        {rec_line} | pending-with-no-committed lines={len(pend)} | last line: {last!r} | {' '.join(exits) or 'no exit line'}" + (f" | {held.split(': ', 1)[-1]}" if held else ""))
    print(f"  all years: rows with a marker={marker_total} holding agenda text={holding_total} ({100 * holding_total / marker_total:.2f}%)")

    print()
    print("E. The files of each year and their times (UTC), in the order of the first line of each record")
    order = sorted(YEARS, key=lambda y: min(r["time"] for r in records[y]))
    print(f"  order of the applies by the records' first lines: {' '.join(str(y) for y in order)}")
    for y in YEARS:
        names = [f"dry-run-{y}.txt", f"plan-{y}.jsonl", f"apply-dry-{y}.txt", f"apply-{y}.txt", f"record-{y}.jsonl", f"applied-{y}.jsonl", f"check-{y}.txt", f"read-ten-{y}.txt", f"rows-{y}-after.txt"]
        print(f"  {y}: " + " | ".join(f"{n} {utc(out / n)[11:] if (out / n).exists() else 'absent'}" for n in names))
    print(f"  day of every file above: {sorted({utc(p)[:10] for p in out.iterdir() if p.is_file()})}")
    lists = sorted({utc(p)[:16] for p in (out / 'lists').iterdir()}) if (out / "lists").is_dir() else []
    print(f"  lists/: files={len(list((out / 'lists').iterdir())) if lists else 0} first {lists[0] if lists else None} last {lists[-1] if lists else None}")
    gaps = []
    for a, b in itertools.pairwise(order):
        end_a = max(r["time"] for r in records[a])
        start_b = min(r["time"] for r in records[b])
        gaps.append(f"{a}->{b}: last line of {a} {end_a}, first line of {b} {start_b}")
    for g in gaps:
        print(f"  {g}")
    print("  seconds from a record's first line to its last, and from the last writing of dry-run-<year>.txt to the record's first line:")
    for y in YEARS:
        begin = datetime.datetime.fromisoformat(min(r["time"] for r in records[y]))
        end = datetime.datetime.fromisoformat(max(r["time"] for r in records[y]))
        dry_at = datetime.datetime.fromtimestamp((out / f"dry-run-{y}.txt").stat().st_mtime, datetime.timezone.utc)
        wait = int((begin - dry_at).total_seconds())
        print(f"      {y}: apply {(end - begin).total_seconds():.1f} s | dry run to apply {wait // 3600}h{wait % 3600 // 60:02d}m{wait % 60:02d}s")

    print()
    print("F. sizes.txt and links.txt, every line")
    for name in ("sizes.txt", "links.txt"):
        print(f"  {name} ({utc(out / name)}):")
        for line in lines_of(out / name):
            print(f"      {line}")
    sizes = [re.match(r"(\S+ \S+) database=(\d+) bytes agenda_items=(\d+) bytes(.*)", line) for line in lines_of(out / "sizes.txt")]
    sizes = [s for s in sizes if s]
    print(f"  size lines={len(sizes)} marked '(after vacuum)'={sum(1 for s in sizes if 'after vacuum' in s[4])} largest database={max(int(s[2]) for s in sizes)} bytes "
          f"({max(int(s[2]) for s in sizes) / 1048576:.1f} MiB) first={sizes[0][2]} last={sizes[-1][2]} growth={int(sizes[-1][2]) - int(sizes[0][2])} bytes; "
          f"750 MB is 786432000 bytes and 800 MB is 838860800")
    print("  the size line that follows each apply (the first size line at or after the apply's last record line, by the minute):")
    for y in order:
        end = max(r["time"] for r in records[y])
        stamp = end[:10] + " " + end[11:16]
        after = [s for s in sizes if s[1] >= stamp]
        summary[y]["size"] = after[0][2] if after else None
        summary[y]["size_time"] = after[0][1] if after else None
        apply_after = re.search(r"after=(\d+)", first(lines_of(out / f"apply-{y}.txt")[::-1], "database size before=") or "")
        print(f"      {y}: record's last line {end} | size line {after[0][1] if after else None} database={after[0][2] if after else None} agenda_items={after[0][3] if after else None} | the apply's own after={apply_after[1] if apply_after else None}")
    links = lines_of(out / "links.txt")
    figures = {re.sub(r"^\S+ \S+ ", "", line) for line in links}
    print(f"  links lines={len(links)} distinct after the time={len(figures)}")

    print()
    print("G. The pauses, the ten items, and check-all.txt")
    for y in PAUSE_YEARS:
        after, morning = out / f"rows-{y}-after.txt", out / f"rows-{y}-morning.txt"
        same = after.exists() and morning.exists() and after.read_bytes() == morning.read_bytes()
        print(f"  pause after {y}: rows-{y}-after.txt {utc(after)} lines={len(lines_of(after))} | rows-{y}-morning.txt {utc(morning)} lines={len(lines_of(morning))} | byte for byte the same: {'yes' if same else 'no' if morning.exists() else 'no morning file'} | check-{y}-morning.txt {utc(out / f'check-{y}-morning.txt')}")
        cm = lines_of(out / f"check-{y}-morning.txt")
        if cm:
            print(f"      check-{y}-morning.txt: last line {[line for line in cm if not line.startswith('exit=')][-1]!r} {' '.join(line for line in cm if line.startswith('exit='))} | same lines as check-{y}.txt: {'yes' if cm == lines_of(out / f'check-{y}.txt') else 'no'}")
    extra = out / "rows-2023-after-matching.txt"
    if extra.exists():
        print(f"  rows-2023-after-matching.txt {utc(extra)} lines={len(lines_of(extra))} same bytes as rows-2023-after.txt: {'yes' if extra.read_bytes() == (out / 'rows-2023-after.txt').read_bytes() else 'no'}")
    for y in YEARS:
        ten = lines_of(out / f"read-ten-{y}.txt")
        if not ten:
            print(f"  read-ten-{y}.txt: absent")
            continue
        ids = [int(re.search(r"/items/(\d+)/", line)[1]) for line in ten]
        written = {i for r in records[y] if r["kind"] == "committed" for i in r["updated"]}
        print(f"  read-ten-{y}.txt {utc(out / f'read-ten-{y}.txt')}: lines={len(ten)} distinct items={len(set(ids))} all written by the year's apply: {'yes' if set(ids) <= written else 'NO'}")
    allc = lines_of(out / "check-all.txt")
    print(f"  check-all.txt {utc(out / 'check-all.txt')}: lines={len(allc)} first line {allc[0]!r} exit lines={[line for line in allc if line.startswith('exit=')]}")
    same_year = [y for y in YEARS if first(allc, f"year {y}: meetings=") == year_lines[y]]
    print(f"      years whose 'year <y>: meetings=' line is the line of check-<year>.txt: {len(same_year)} of 16; not the same: {[y for y in YEARS if y not in same_year] or 'none'}")
    still = [re.search(r"still to change=(\d+)", line)[1] for line in allc if "holding agenda text=" in line]
    ins = [re.search(r"rows without a marker still to change=(\d+) items to insert=(\d+)", line).groups() for line in allc if "rows without a marker" in line]
    print(f"      'still to change' over the sixteen year lines: {sorted(set(still))}; 'rows without a marker still to change' and 'items to insert': {sorted(set(ins))}; record lines in it: {sum(1 for line in allc if line.startswith('record'))}")
    skipped: dict[str, list[int]] = {}
    for line in allc:
        m = re.fullmatch(r"year (\d+): skipped, (.+): meetings=(\d+) rows with a marker=(\d+)", line)
        if m:
            bucket = skipped.setdefault(m[2], [0, 0])
            bucket[0] += int(m[3])
            bucket[1] += int(m[4])
    for reason in sorted(skipped):
        print(f"      skipped, {reason}: meetings={skipped[reason][0]} rows with a marker={skipped[reason][1]}")

    print()
    print("H. The old values in the records against items-before.csv")
    export = out / "items-before.csv"
    print(f"  items-before.csv {utc(export)} | first pending line of any record: {min(r['time'] for rs in records.values() for r in rs)}")
    csv.field_size_limit(sys.maxsize)
    with export.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames
        before = {int(r["id"]): r for r in reader}
    print(f"  columns: {','.join(header)} | rows={len(before)}")
    for y in YEARS:
        rows = [row_ for r in records[y] if r["kind"] == "pending" for row_ in r["rows"]]
        missing = sum(1 for row_ in rows if row_["id"] not in before)
        differ = {c: 0 for c in SIX}
        any_differ = 0
        for row_ in rows:
            exported = before.get(row_["id"])
            if exported is None:
                continue
            hit = False
            for c in SIX:
                if not same_value(c, row_["before"][c], exported[c]):
                    differ[c] += 1
                    hit = True
            any_differ += hit
        print(f"  {y}: record rows={len(rows)} not in the export={missing} rows with an old value that is not the export's={any_differ} by column: {' '.join(f'{c}={n}' for c, n in differ.items())}")

    print()
    print("I. Files the runbook's Record names, and what the directory holds beyond them")
    named = {"sizes.txt", "links.txt", "items-before.csv", "check-all.txt"}
    for y in YEARS:
        named |= {f"dry-run-{y}.txt", f"plan-{y}.jsonl", f"apply-dry-{y}.txt", f"apply-{y}.txt", f"check-{y}.txt", f"record-{y}.jsonl", f"applied-{y}.jsonl"}
    for y in PAUSE_YEARS:
        named |= {f"rows-{y}-after.txt", f"rows-{y}-morning.txt", f"check-{y}-morning.txt"}
    present = {p.name for p in out.iterdir() if p.is_file()}
    print(f"  named and absent: {sorted(named - present) or 'none'}")
    print(f"  present and not named: {sorted(present - named) or 'none'}")
    print(f"  undo files (undo-*.txt): {sorted(n for n in present if n.startswith('undo')) or 'none'}")
    print(f"  directories: {sorted(p.name for p in out.iterdir() if p.is_dir())}")
    helper = args.run / "apply-years.sh"
    print(f"  {helper.name} in the run directory: {utc(helper)}" + (f" lines={len(lines_of(helper))}" if helper.exists() else ""))

    print()
    print("J. The rows of the runbook's Record table (markdown), from sections A, C, D, F and G")
    for y in YEARS:
        v = summary[y]
        if v["moved"]:
            clips = ", ".join(sorted({a.split()[2] for a, _ in v["moved"]}, key=int, reverse=True))
            moved = f"the `diff` prints only the held clip{'s' if len(v['moved']) > 1 else ''} {clips}"
        else:
            moved = "the `diff` prints nothing"
        g = v["got"]
        dry_cell = (
            f"{'yes' if v['dry_ok'] else 'NO'}: planned {g['planned']}, skipped {g['skipped']}, {g['rows']} rows, unmatched {g['unmatched'][0]} of {g['unmatched'][1]} ({g['unmatched'][2]}%), "
            f"unexplained {g['unexplained'][0]} ({g['unexplained'][1]}%), `{' '.join(v['dry_exits'])}`; {moved}; file of {v['dry_time'][11:16]}Z"
        )
        apply_cell = f"{v['applied']} / {v['updated']} / {v['left']} / {v['faulted']}"
        check_cell = f"`{v['check_last']}`, `{' '.join(v['check_exits'])}`"
        holding_cell = f"{v['holding']} of {v['marker']} ({v['share']}%)"
        ten = out / f"read-ten-{y}.txt"
        ten_cell = f"ten pages listed at {utc(ten)[11:16]}Z; no file says they were read" if ten.exists() else "no list saved; no file says any was read"
        notes = [f"`{' '.join(v['apply_exits'])}`", f"items inserted={v['inserted']}"]
        if v["allowed_line"]:
            notes.append(f"`{v['allowed_line']}`")
        if v["held"]:
            notes.append(f"held by ruling: {v['held'].split(': ', 2)[-1]}")
        print(f"| {y} | {v['t0'][:10]}, {v['t0'][11:19]}Z to {v['t1'][11:19]}Z | {dry_cell} | {apply_cell} | {check_cell} | {holding_cell} | {v['size']} (the line of {v['size_time'][11:]}Z) | {ten_cell} | {'; '.join(notes)} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
