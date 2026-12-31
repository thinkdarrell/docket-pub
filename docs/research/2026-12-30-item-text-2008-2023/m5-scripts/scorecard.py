"""Plan `birmingham-item-text-2008-2023`, M5: the sixteen-year scorecard.

    scorecard.py --out DIR --agendas DIR

`DIR` (`--out`) holds what the directing session saved from its read-only production dry runs of
2026-12-31: `agenda-dry-run-<year>.txt` (what the command printed, ending in an `exit=` line),
`agenda-plan-<year>.jsonl` (the saved plan) for 2008 to 2023, `p3-waiting-votes-by-year.txt` and
`p3-waiting-votes-listing.tsv`. `--agendas` is the cache of agenda texts (`<clip>.txt`). This
script opens no database and asks nothing of the network. It reads the saved files and prints
counts, dates, clip ids, row ids and item numbers: no title, no agenda text, no minutes line.

Every figure of a year is computed from the plan's meeting lines (one a meeting), not copied from
the plan's totals line, so that section 3 can set each beside the line the command itself printed.
The one exception is the hearing reader's forecast, which only the totals hold.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from docket.analysis import agenda_match
from docket.analysis.agenda_parser import parse_agenda
from docket.analysis.minutes_approval import is_adoption_title

YEARS = list(range(2008, 2024))
OUTCOMES = ("pdf_row", "not_an_item", "not_in_pdf", "addendum_bare", "matched_number_only", "matched_text",
            "text_differs", "tail_differs")
CODES = ("addendum", "clerk_note", "gap", "differs")
FLAGS = ("same_as_minutes", "reads_as_minutes", "little_text", "date_differs")
SHARE_SKIP = "unmatched share above 25%"
TWINS = ("453", "454", "952", "953")
STOP = 0.05

# The eight local-copy years as the README's M2 table and M3b table give them (rows with a marker,
# unmatched, addendum, clerk_note, gap, differs, is_consent flips, number-only rows of planned
# meetings, meetings with exactly one shifted row, meetings with one number shifted on two rows).
LOCAL = {
    2009: (2219, 190, 139, 39, 0, 12, 9, 1981, 0, 0),
    2010: (2103, 85, 26, 37, 0, 22, 6, 1819, 1, 1),
    2013: (2724, 82, 63, 6, 0, 13, 3, 46, 2, 0),
    2014: (2589, 135, 125, 4, 0, 6, 4, 98, 0, 0),
    2016: (3310, 141, 125, 0, 0, 16, 5, 42, 2, 0),
    2018: (3062, 50, 40, 1, 3, 6, 2, 6, 0, 0),
    2021: (2357, 112, 96, 1, 1, 14, 40, 57, 0, 0),
    2022: (2418, 58, 51, 0, 0, 7, 12, 133, 2, 0),
}
LOCAL_NAMES = ("rows with a marker", "unmatched", "addendum", "clerk_note", "gap", "differs", "is_consent flips",
               "number-only rows of planned meetings", "meetings with exactly one shifted row",
               "meetings with one number shifted on two rows or more")


def pct(n: int, d: int) -> str:
    return f"{(100.0 * n / d if d else 0.0):.2f}%"


def load(out: Path, year: int) -> tuple[dict, list[dict]]:
    lines = [json.loads(line) for line in (out / f"agenda-plan-{year}.jsonl").read_text().splitlines() if line.strip()]
    return lines[0], lines[1:]


def figures(meetings: list[dict]) -> dict:
    """One year's figures, from its meeting lines."""
    f: dict = {"meetings": len(meetings)}
    planned = [m for m in meetings if m["status"] == "planned"]
    compared = [m for m in meetings if m["status"] == "planned" or m["reason"] == SHARE_SKIP]
    f["planned"] = len(planned)
    f["skipped"] = Counter(m["reason"] for m in meetings if m["status"] != "planned")
    f["outcomes"] = Counter()
    for m in compared:
        f["outcomes"].update(m["rows_by_outcome"])
    f["outcomes_planned"] = Counter()
    for m in planned:
        f["outcomes_planned"].update(m["rows_by_outcome"])
    f["marker_rows"] = sum(m["marker_rows"] for m in compared)
    f["codes"] = Counter()
    for m in compared:
        f["codes"].update(m["rows_by_code"])
    f["unmatched"] = sum(f["codes"][c] for c in CODES)
    f["unexplained"] = f["codes"]["gap"] + f["codes"]["differs"]
    f["rows_to_change"] = sum(len(m["changes"]) for m in planned)
    f["inserts"] = sum(len(m["inserts"]) for m in planned)
    f["merge_groups"] = sum(len(m["merge_groups"]) for m in planned)
    f["merge_retire"] = sum(len(g) - 1 for m in planned for g in m["merge_groups"])
    flips = [(c["old"]["is_consent"], c["new"]["is_consent"]) for m in planned for c in m["changes"]
             if c["old"]["is_consent"] != c["new"]["is_consent"]]
    f["flips"] = len(flips)
    f["flips_to_true"] = sum(1 for _, new in flips if new)
    f["flips_to_false"] = sum(1 for _, new in flips if not new)
    f["flags"] = {flag: [m["clip"] for m in meetings if flag in m["agenda_flags"]] for flag in FLAGS}
    f["version_mismatch"] = [m["clip"] for m in meetings if m["version_mismatch"]]
    f["one_shifted"] = [m["clip"] for m in meetings if len(m["shifted_rows"]) == 1]
    f["one_number"] = [m["clip"] for m in meetings if len(m["shifted_rows"]) >= 2 and not m["version_mismatch"]]
    f["withheld"] = sum(len(m["withheld"]) for m in planned)
    f["withheld_meetings"] = [m["clip"] for m in planned if m["withheld"]]
    f["number_only_changes"] = sum(1 for m in planned for c in m["changes"] if c["outcome"] == "matched_number_only")
    f["adoption_new"] = sum(1 for m in planned for c in m["changes"]
                            if is_adoption_title(c["new"]["title"]) and not is_adoption_title(c["old"]["title"]))
    f["status_of_changes"] = Counter(c.get("processing_status") for m in planned for c in m["changes"])
    return f


def printed(out: Path, year: int) -> list[str]:
    return (out / f"agenda-dry-run-{year}.txt").read_text().splitlines()


def expected_lines(year: int, f: dict, totals: dict) -> list[str]:
    """The lines the command prints for these figures, built from the meeting lines."""
    o = f["outcomes"]
    lines = [
        f"city=birmingham window={year}-01-01..{year}-12-31 meetings={f['meetings']}",
        f"planned={f['planned']} skipped={sum(f['skipped'].values())}",
        "rows by outcome: " + " ".join(f"{name}={o[name]}" for name in OUTCOMES),
        f"rows that would change={f['rows_to_change']} ({year}={f['rows_to_change']})",
        f"items to insert={f['inserts']}",
        f"unmatched={f['unmatched']} of {f['marker_rows']} rows with a marker ({pct(f['unmatched'], f['marker_rows'])})",
        f"merge groups={f['merge_groups']} rows a merge would retire={f['merge_retire']}",
        f"unexplained={f['unexplained']} of {f['marker_rows']} rows with a marker ({pct(f['unexplained'], f['marker_rows'])})",
        f"year {year}: rows by code: " + " ".join(f"{c}={f['codes'][c]}" for c in CODES),
        f"year {year}: is_consent flips={f['flips']}",
        "agenda-file flags: " + " ".join(f"{flag}={len(f['flags'][flag])}" for flag in FLAGS),
        f"number-only guard: version_mismatch meetings={len(f['version_mismatch'])} number-only rows withheld="
        f"{f['withheld']} of {f['marker_rows']} rows with a marker ({pct(f['withheld'], f['marker_rows'])}) "
        f"meetings with one shifted row={len(f['one_shifted'])}",
    ]
    lines += [f"skipped, {reason}={n}" for reason, n in sorted(f["skipped"].items())]
    if f["unmatched"] > STOP * f["marker_rows"]:
        lines.append(f"STOP: unmatched share {pct(f['unmatched'], f['marker_rows'])} is above 5%")
    return lines


def no_stored_items(meetings: list[dict], agendas: Path) -> list[tuple[str, str, int | None]]:
    found = []
    for m in meetings:
        if m["reason"] == "no stored items":
            path = agendas / f"{m['clip']}.txt"
            found.append((m["clip"], m["date"], len(parse_agenda(path.read_text())) if path.exists() else None))
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--agendas", required=True, type=Path)
    args = parser.parse_args()
    out = args.out

    data = {year: load(out, year) for year in YEARS}
    figs = {year: figures(data[year][1]) for year in YEARS}

    print("== 1. The saved files (the directing session's read-only production runs of 2026-12-31) ==")
    for year in YEARS:
        lines = printed(out, year)
        print(f"{year}: agenda-dry-run-{year}.txt {len(lines)} lines, last line {lines[-1]}; "
              f"agenda-plan-{year}.jsonl {1 + len(data[year][1])} lines, stop={str(data[year][0]['stop']).lower()}")

    print()
    print("== 2. The scorecard, one line a year ==")
    print("Rows are counted over every meeting compared with its agenda (the planned ones and the ones skipped "
          "above 25%), as the command's share is; `planned n-o` is the number-only rows of planned meetings, "
          "which is what an apply would write.")
    print("year | meetings | planned | skipped | rows with a marker | matched by text | number-only | planned n-o | "
          "unmatched | raw | addendum | clerk_note | gap | differs | unexplained | unexpl. share | flips | "
          "guard: mismatch meetings | withheld | over the stop line")
    grand = Counter()
    for year in YEARS:
        f = figs[year]
        o = f["outcomes"]
        print(f"{year} | {f['meetings']} | {f['planned']} | {sum(f['skipped'].values())} | {f['marker_rows']} | "
              f"{o['matched_text']} | {o['matched_number_only']} | {f['outcomes_planned']['matched_number_only']} | "
              f"{f['unmatched']} | {pct(f['unmatched'], f['marker_rows'])} | "
              + " | ".join(str(f["codes"][c]) for c in CODES)
              + f" | {f['unexplained']} | {pct(f['unexplained'], f['marker_rows'])} | {f['flips']} | "
              f"{len(f['version_mismatch'])} | {f['withheld']} | "
              f"{'yes' if f['unmatched'] > STOP * f['marker_rows'] else 'no'}")
        for key in ("meetings", "planned", "marker_rows", "unmatched", "unexplained", "flips", "withheld",
                    "rows_to_change", "inserts", "merge_groups"):
            grand[key] += f[key]
        grand["skipped"] += sum(f["skipped"].values())
        grand["matched_text"] += o["matched_text"]
        grand["number_only"] += o["matched_number_only"]
        grand["number_only_planned"] += f["outcomes_planned"]["matched_number_only"]
    print(f"all | {grand['meetings']} | {grand['planned']} | {grand['skipped']} | {grand['marker_rows']} | "
          f"{grand['matched_text']} | {grand['number_only']} | {grand['number_only_planned']} | {grand['unmatched']} | "
          f"{pct(grand['unmatched'], grand['marker_rows'])} | | | | | {grand['unexplained']} | "
          f"{pct(grand['unexplained'], grand['marker_rows'])} | {grand['flips']} | | {grand['withheld']} |")
    print(f"rows that would change, all years: {grand['rows_to_change']}; items to insert: {grand['inserts']}; "
          f"merge groups: {grand['merge_groups']}")

    print()
    print("== 3. The script's figures against the lines the command printed ==")
    agree_years = 0
    for year in YEARS:
        have = set(printed(out, year))
        want = expected_lines(year, figs[year], data[year][0]["totals"])
        missing = [line for line in want if line not in have]
        stop_printed = any(line.startswith("STOP:") for line in have)
        stop_wanted = any(line.startswith("STOP:") for line in want)
        exit_line = printed(out, year)[-1]
        exit_ok = exit_line == ("exit=4" if stop_wanted else "exit=0")
        ok = not missing and stop_printed == stop_wanted and exit_ok
        agree_years += ok
        print(f"{year}: lines built {len(want)}, found as printed {len(want) - len(missing)}; "
              f"STOP printed {'yes' if stop_printed else 'no'}, expected {'yes' if stop_wanted else 'no'}; "
              f"{exit_line}, {'as expected' if exit_ok else 'NOT as expected'}")
        for line in missing:
            print(f"   NOT PRINTED AS BUILT: {line}")
    print(f"years on which every built line was found as printed and the exit status is as expected: {agree_years} of {len(YEARS)}")
    totals_agree = 0
    for year in YEARS:
        t, f = data[year][0]["totals"], figs[year]
        same = (t["marker_rows"] == f["marker_rows"] and t["unmatched_rows"] == f["unmatched"]
                and t["unexplained_rows"] == f["unexplained"] and t["rows_to_change"] == f["rows_to_change"]
                and t["items_to_insert"] == f["inserts"] and t["merge_groups"] == f["merge_groups"]
                and t["guard"]["withheld_rows"] == f["withheld"]
                and t["by_year"][str(year)]["consent_flips"] == f["flips"])
        totals_agree += same
    print(f"years on which the plan's own totals line holds the same eight figures: {totals_agree} of {len(YEARS)}")

    print()
    print("== 4. The eight local-copy years beside M2's and M3b's figures (README tables) ==")
    for year in sorted(LOCAL):
        f = figs[year]
        now = (f["marker_rows"], f["unmatched"], f["codes"]["addendum"], f["codes"]["clerk_note"], f["codes"]["gap"],
               f["codes"]["differs"], f["flips"], f["outcomes_planned"]["matched_number_only"], len(f["one_shifted"]),
               len(f["one_number"]))
        diffs = [f"{name}: local {a}, production {b}" for name, a, b in zip(LOCAL_NAMES, LOCAL[year], now) if a != b]
        print(f"{year}: figures equal {len(LOCAL_NAMES) - len(diffs)} of {len(LOCAL_NAMES)}"
              + ("" if not diffs else "; differs: " + "; ".join(diffs)))

    print()
    print("== 5. Per year: skips, flips, inserts, merges, hearings, meetings with no stored items ==")
    for year in YEARS:
        f, totals = figs[year], data[year][0]["totals"]
        h = totals["hearings"]
        print(f"-- {year}")
        print("skipped by reason: " + ("; ".join(f"{reason}={n}" for reason, n in sorted(f["skipped"].items())) or "none"))
        for reason in sorted(f["skipped"]):
            clips = [f"{m['clip']} ({m['date']})" for m in data[year][1] if m["reason"] == reason]
            print(f"   {reason}: clips " + ", ".join(clips))
        print(f"is_consent flips={f['flips']} (to true {f['flips_to_true']}, to false {f['flips_to_false']})")
        print(f"items to insert={f['inserts']}; merge groups={f['merge_groups']}, rows a merge would retire={f['merge_retire']}")
        print(f"hearings (the totals line): newly read={h['newly_read']} date newly found={h['date_newly_found']} "
              f"no longer read={h['no_longer_read']} date differs={h['date_differs']}")
        print(f"changed rows whose new title the adoption sweep reads as approving minutes and whose old one it does not: {f['adoption_new']}")
        print("changed rows by processing_status: "
              + ", ".join(f"{k}={v}" for k, v in sorted(f["status_of_changes"].items(), key=lambda kv: str(kv[0]))))
        empty = no_stored_items(data[year][1], args.agendas)
        given = sum(n or 0 for _, _, n in empty)
        print(f"meetings with no stored items: {len(empty)}; items the agenda parser finds in their cached agendas: {given}")
        for clip, day, n in empty:
            print(f"   clip {clip} ({day}): " + ("no cached agenda text" if n is None else f"{n} items parsed"))
        twins = [m for m in data[year][1] if m["clip"] in TWINS]
        for m in twins:
            print(f"twin clip {m['clip']} ({m['date']}): {m['status']}" + (f", {m['reason']}" if m["reason"] else "")
                  + f", rows to change {len(m['changes'])}")

    print()
    print("== 6. The years over the stop line: where the unmatched rows are ==")
    for year in YEARS:
        f = figs[year]
        if f["unmatched"] <= STOP * f["marker_rows"]:
            continue
        compared = [m for m in data[year][1] if m["status"] == "planned" or m["reason"] == SHARE_SKIP]
        with_un = sorted((m for m in compared if sum(m["rows_by_code"].values())),
                         key=lambda m: -sum(m["rows_by_code"].values()))
        print(f"-- {year}: unmatched {f['unmatched']} of {f['marker_rows']} ({pct(f['unmatched'], f['marker_rows'])}); "
              + " ".join(f"{c}={f['codes'][c]}" for c in CODES)
              + f"; unexplained {f['unexplained']} ({pct(f['unexplained'], f['marker_rows'])})")
        print(f"meetings compared {len(compared)}, with an unmatched row {len(with_un)}, with an unexplained row "
              f"{sum(1 for m in compared if m['rows_by_code']['gap'] + m['rows_by_code']['differs'])}")
        skipped = [m for m in compared if m["status"] != "planned"]
        un_sk = sum(sum(m["rows_by_code"].values()) for m in skipped)
        ux_sk = sum(m["rows_by_code"]["gap"] + m["rows_by_code"]["differs"] for m in skipped)
        mk_sk = sum(m["marker_rows"] for m in skipped)
        print(f"in the {len(skipped)} meetings skipped above 25%: unmatched {un_sk}, unexplained {ux_sk}, rows with a marker {mk_sk}; "
              f"over the planned meetings alone: unmatched {f['unmatched'] - un_sk} of {f['marker_rows'] - mk_sk} "
              f"({pct(f['unmatched'] - un_sk, f['marker_rows'] - mk_sk)}), unexplained {f['unexplained'] - ux_sk} "
              f"({pct(f['unexplained'] - ux_sk, f['marker_rows'] - mk_sk)})")
        sizes = Counter()
        for m in compared:
            n = m["rows_by_code"]["addendum"]
            sizes["0" if n == 0 else "1-3" if n <= 3 else "4-9" if n <= 9 else "10+"] += 1
        print("meetings by their count of addendum rows: " + ", ".join(f"{k}: {sizes[k]}" for k in ("0", "1-3", "4-9", "10+")))
        print("the ten meetings with the most unmatched rows (clip date status: rows with a marker; unmatched; by code; "
              "stored numbers / PDF numbers; PDF numbers no stored row carries):")
        for m in with_un[:10]:
            p = m["parity"] or {}
            print(f"   clip {m['clip']} {m['date']} {m['status']}: {m['marker_rows']}; {sum(m['rows_by_code'].values())}; "
                  + " ".join(f"{c}={m['rows_by_code'][c]}" for c in CODES)
                  + f"; {p.get('stored_numbers')} / {p.get('pdf_numbers')}; {len(p.get('pdf_not_stored', []))}")
        print("every meeting with an unexplained row (clip date status: gap, differs; outcomes of its unexplained rows):")
        for m in compared:
            if m["rows_by_code"]["gap"] + m["rows_by_code"]["differs"]:
                kinds = Counter(u["outcome"] for u in m["unmatched"] if u["code"] in ("gap", "differs"))
                print(f"   clip {m['clip']} {m['date']} {m['status']}: gap={m['rows_by_code']['gap']} "
                      f"differs={m['rows_by_code']['differs']}; " + ", ".join(f"{k}={v}" for k, v in sorted(kinds.items()))
                      + (f"; flags {','.join(m['agenda_flags'])}" if m["agenda_flags"] else ""))

    print()
    print("== 7. The agenda-file flags, sixteen years ==")
    by_all = {m["clip"]: (year, m) for year in YEARS for m in data[year][1]}
    for flag in FLAGS:
        named = [(year, m) for year in YEARS for m in data[year][1] if flag in m["agenda_flags"]]
        print(f"{flag}: {len(named)} meetings")
        for year, m in named:
            print(f"   {year} clip {m['clip']} ({m['date']}): {m['status']}" + (f", {m['reason']}" if m["reason"] else "")
                  + f"; rows with a marker {m['marker_rows']}, unmatched {sum(m['rows_by_code'].values())}, rows to change {len(m['changes'])}")

    print("one agenda text cached under more than one clip (the same bytes), with each meeting's date and plan:")
    by_hash: dict[str, list[str]] = {}
    for year in YEARS:
        for m in data[year][1]:
            path = args.agendas / f"{m['clip']}.txt"
            if path.exists():
                by_hash.setdefault(hashlib.md5(path.read_bytes()).hexdigest(), []).append(m["clip"])
    groups = sorted((clips for clips in by_hash.values() if len(clips) > 1), key=lambda clips: int(clips[-1]))
    other_day = 0
    for clips in groups:
        dates = {by_all[c][1]["date"] for c in clips}
        parts = []
        for c in sorted(clips, key=int):
            m = by_all[c][1]
            number_only = sum(1 for ch in m["changes"] if ch["outcome"] == "matched_number_only")
            parts.append(f"clip {c} ({m['date']}) {m['status']}" + (f" ({m['reason']})" if m["reason"] else "")
                         + f", rows with a marker {m['marker_rows']}, unmatched {sum(m['rows_by_code'].values())}, "
                         f"rows to change {len(m['changes'])} (number-only {number_only})"
                         + (f", flags {','.join(m['agenda_flags'])}" if m["agenda_flags"] else ""))
        other_day += len(dates) > 1
        print(f"   {'DIFFERENT DAYS' if len(dates) > 1 else 'one day'}: " + "; ".join(parts))
    print(f"groups: {len(groups)}, of them across different meeting days: {other_day}")
    print("the shares of each year that holds a flagged meeting, were every flagged meeting skipped "
          "(arithmetic over the plan's meeting lines; the command was not run with --skip-agenda-flag):")
    for year in YEARS:
        flagged = [m for m in data[year][1] if m["agenda_flags"] and (m["status"] == "planned" or m["reason"] == SHARE_SKIP)]
        if not flagged:
            continue
        f = figs[year]
        marker = f["marker_rows"] - sum(m["marker_rows"] for m in flagged)
        unmatched = f["unmatched"] - sum(sum(m["rows_by_code"].values()) for m in flagged)
        unexplained = f["unexplained"] - sum(m["rows_by_code"]["gap"] + m["rows_by_code"]["differs"] for m in flagged)
        changes = sum(len(m["changes"]) for m in flagged)
        print(f"   {year}: without clips {', '.join(m['clip'] for m in flagged)}: unmatched {unmatched} of {marker} "
              f"({pct(unmatched, marker)}; as planned {pct(f['unmatched'], f['marker_rows'])}), unexplained {unexplained} "
              f"({pct(unexplained, marker)}); rows no longer to change {changes}; "
              f"{'over' if unmatched > STOP * marker else 'not over'} the stop line")

    print()
    print("== 8. The guard: every meeting with a shifted row ==")
    for year in YEARS:
        for m in data[year][1]:
            if not m["shifted_rows"]:
                continue
            kind = ("version_mismatch" if m["version_mismatch"] else
                    "one shifted row" if len(m["shifted_rows"]) == 1 else "one shifted number")
            number_only = m["rows_by_outcome"].get("matched_number_only", 0)
            print(f"{year} clip {m['clip']} ({m['date']}) {kind}, {m['status']}"
                  + (f" ({m['reason']})" if m["reason"] else "")
                  + f": number-only rows {number_only}, withheld {len(m['withheld'])}; "
                  + ", ".join(f"row {s['id']} item {s['stored_number']} reads as item {s['pdf_number']} ({s['offset']:+d})"
                              for s in m["shifted_rows"]))
    print("version_mismatch meetings, all years: "
          + (", ".join(f"{year}: {clip}" for year in YEARS for clip in figs[year]["version_mismatch"]) or "none"))
    print(f"number-only rows withheld, all years: {sum(figs[y]['withheld'] for y in YEARS)}")

    print()
    print("== 9. The waiting consent-agenda votes (statement P3 and its listing) ==")
    waiting = {}
    for line in (out / "p3-waiting-votes-by-year.txt").read_text().splitlines():
        found = re.match(r"\s*(\d{4})\s*\|\s*(\d+)\s*$", line)
        if found:
            waiting[int(found.group(1))] = int(found.group(2))
    rows = []
    with (out / "p3-waiting-votes-listing.tsv").open(newline="") as handle:
        header = None
        for raw in csv.reader(handle, delimiter="\t"):
            if not raw:
                continue
            if raw[0].startswith("# vote_id"):
                header = [raw[0][2:]] + raw[1:]
            elif not raw[0].startswith("#") and header:
                rows.append(dict(zip(header, raw)))
    by_clip = {m["clip"]: (year, m) for year in YEARS for m in data[year][1]}
    for year in YEARS:
        of_year = [r for r in rows if r["meeting_date"].startswith(str(year))]
        consent = [r for r in of_year if r["class"] == "consent_block"]
        print(f"{year}: waiting votes P3 {waiting.get(year)}, in the listing {len(of_year)}; consent-agenda votes {len(consent)}, "
              f"of them in a meeting that holds an item {sum(1 for r in consent if int(r['meeting_items']) > 0)}")
    would = 0
    print("the consent-agenda votes whose meeting holds items, each against its meeting's plan:")
    for r in rows:
        if r["class"] != "consent_block" or int(r["meeting_items"]) == 0:
            continue
        year, m = by_clip[r["clip"]]
        to_true = [c["id"] for c in m["changes"] if c["new"]["is_consent"] and not c["old"]["is_consent"]]
        stays = [c["id"] for c in m["changes"] if c["new"]["is_consent"] and c["old"]["is_consent"]
                 and agenda_match.leading_marker(c["new"]["title"]) is not None]
        links = bool(to_true or stays or int(r["consent_rows_not_heading"]) > 0)
        would += links
        print(f"   vote {r['vote_id']} clip {r['clip']} ({r['meeting_date']}): stored items {r['meeting_items']}, "
              f"is_consent rows {r['consent_rows']}, of them not a heading {r['consent_rows_not_heading']}, hidden links "
              f"{r['hidden_links']} ({r['hidden_reasons']}); plan: {m['status']}" + (f" ({m['reason']})" if m["reason"] else "")
              + f", rows with a marker {m['marker_rows']}, rows to change {len(m['changes'])}, flipped to is_consent true "
              f"{len(to_true)}, changed rows that stay is_consent true {len(stays)}; "
              f"a consent row that is not a heading after the apply: {'yes' if links else 'no'}")
    print(f"consent-agenda votes the daily consent path could link after the text apply: {would}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
