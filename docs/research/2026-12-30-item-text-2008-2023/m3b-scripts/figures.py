"""Plan `birmingham-item-text-2008-2023`, M3b: the number-only guard on one local-copy year, by the
rule M3b gives it (two or more different stored numbers shifted) beside the rule M3 built (two or
more shifted rows), from a saved dry-run plan and the cached agenda texts. A copy of
`m3-scripts/figures.py` with the count of numbers; M3's script is its record and is not edited.

    figures.py --year 2010 --plan FILE --agendas DIR --minutes DIR [--command-plan FILE]

`--plan` is a plan `scripts/match_agenda_text.py dry-run --out` saved before the year was applied
on its copy (so it holds every number-only row as a change, and no key of the guard). For each
meeting that was compared with its agenda, the worded rows that differ are asked again here, from
their stored titles and the cached agenda text, by `docket.analysis.agenda_checks.shifted_rows`,
the function the command calls; a meeting whose shifted rows carry two or more different stored
numbers is `version_mismatch` (`is_version_mismatch`) and, when it is planned, its number-only rows
are what the guard withholds. A meeting with one number shifted on two rows or more is listed apart
from the meetings with exactly one shifted row. What M3's rule gave (two or more shifted rows) is
counted here by the rows, for the line that sets the two rules side by side. A meeting planned whole by `--insert-empty` (`whole_agenda`) has no stored row and is
left out; a meeting whose agenda file is its minutes is skipped, as the command skips it.

`--command-plan` is the plan the command itself saved for the same year at M3b (2009 and 2014,
which stand unapplied on the second copy): its figures are printed beside this script's and each
line says whether the two are equal.

Beyond the guard's own figures it prints two things for the reading of the threshold, neither of
which the command acts on: how many worded rows each meeting with a number-only row holds (a
meeting with none gives the guard nothing to read), and how many rows whose number the PDF does
not print hold the words of another item.

Prints counts, dates, clip ids, row ids and item numbers only: no title, no agenda text, no
minutes text. Reads no database. A second run prints the same bytes.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import date
from pathlib import Path

from docket.analysis import agenda_checks, agenda_match
from docket.analysis.agenda_parser import parse_agenda

MARKER_OUTCOMES = ("not_in_pdf", "addendum_bare", "matched_number_only", "matched_text", "text_differs", "tail_differs")
WORDED_OUTCOMES = ("matched_text", "text_differs", "tail_differs")
SHARE_ABOVE = "unmatched share above 25%"
HOLD_SHARE = 0.05
# The rule M3 built, which M3b replaced: this many shifted rows, or more.
M3_SHIFTED_ROWS_FOR_MISMATCH = 2


def _read(path: Path) -> tuple[dict, list[dict]]:
    lines = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return lines[0], lines[1:]


def _text(directory: Path, name: str) -> str | None:
    path = directory / name
    return path.read_text() if path.exists() else None


def _reads_as(shifted: list[dict]) -> str:
    return ", ".join(f"item {row['stored_number']} reads as item {row['pdf_number']} ({row['offset']:+d}), row {row['id']}"
                     for row in shifted)


def from_saved_plan(plan_path: Path, agendas: Path, minutes: Path) -> dict:
    """The guard's figures of one year from a plan saved before its apply and the cached texts."""
    _, meetings = _read(plan_path)
    out = {
        "compared": 0, "marker_rows": 0, "number_only_rows": 0, "number_only_rows_planned": 0,
        "mismatch": [], "one_shifted": [], "one_number": [], "withheld": 0, "m3_mismatch": [], "m3_withheld": 0, "offsets": Counter(), "multi_fit": 0,
        "worded_in_number_only_meetings": Counter(), "number_only_by_worded": Counter(),
        "meetings_with_number_only": 0, "not_in_pdf_fitting": 0, "not_in_pdf_fitting_meetings": [],
        "worded_matched": 0, "worded_differ": 0, "worded_shifted": 0,
    }
    for meeting in meetings:
        clip = meeting["clip"]
        text = _text(agendas, f"{clip}.txt")
        compared = meeting["status"] == "planned" or meeting["reason"] == SHARE_ABOVE
        if text is None or not compared or meeting.get("whole_agenda"):
            continue
        flags = agenda_checks.agenda_file_flags(
            text, _text(minutes, f"minutes-{clip}.txt"), date.fromisoformat(meeting["date"]))
        if agenda_checks.SAME_AS_MINUTES in flags:
            continue
        by_outcome = meeting["rows_by_outcome"]
        number_only = by_outcome.get("matched_number_only", 0)
        out["compared"] += 1
        out["marker_rows"] += sum(by_outcome.get(outcome, 0) for outcome in MARKER_OUTCOMES)
        out["number_only_rows"] += number_only
        if meeting["status"] == "planned":
            out["number_only_rows_planned"] += number_only
        parsed_items = parse_agenda(text)
        by_number = {p.item_number: p for p in parsed_items}
        matches = []
        fitting = 0
        for row in meeting["unmatched"]:
            marker = agenda_match.leading_marker(row["stored_title"])
            match = agenda_match.RowMatch({"id": row["id"], "title": row["stored_title"]}, row["outcome"],
                                          parsed=by_number.get(marker.number), marker=marker)
            matches.append(match)
            if row["outcome"] == "not_in_pdf" and any(
                    agenda_match.compare_text(row["stored_title"], marker, p.title) == agenda_match.MATCHED_TEXT
                    for p in parsed_items):
                fitting += 1
        if fitting:
            out["not_in_pdf_fitting"] += fitting
            out["not_in_pdf_fitting_meetings"].append(clip)
        shifted = agenda_checks.shifted_rows(matches, parsed_items)
        out["multi_fit"] += sum(1 for row in shifted if len(row["fits"]) > 1)
        for row in shifted:
            out["offsets"][row["offset"]] += 1
        entry = {"clip": clip, "date": meeting["date"], "status": meeting["status"], "shifted": shifted,
                 "number_only": number_only, "withheld": 0}
        if len(shifted) >= M3_SHIFTED_ROWS_FOR_MISMATCH:
            out["m3_mismatch"].append(entry)
            if meeting["status"] == "planned":
                out["m3_withheld"] += number_only
        if agenda_checks.is_version_mismatch(shifted):
            if meeting["status"] == "planned":
                entry["withheld"] = number_only
                out["withheld"] += number_only
            out["mismatch"].append(entry)
        elif len(shifted) == 1:
            out["one_shifted"].append(entry)
        elif shifted:
            out["one_number"].append(entry)
        if number_only:
            worded = sum(by_outcome.get(outcome, 0) for outcome in WORDED_OUTCOMES)
            band = "0" if worded == 0 else "1 to 4" if worded <= 4 else "5 to 19" if worded <= 19 else "20 or more"
            out["meetings_with_number_only"] += 1
            out["worded_in_number_only_meetings"][band] += 1
            out["number_only_by_worded"][band] += number_only
            out["worded_matched"] += by_outcome.get("matched_text", 0)
            out["worded_differ"] += by_outcome.get("text_differs", 0) + by_outcome.get("tail_differs", 0)
            out["worded_shifted"] += len(shifted)
    return out


def from_command_plan(plan_path: Path, year: int) -> dict:
    """The same figures as the command itself counted them, from the plan it saved at M3b."""
    head, meetings = _read(plan_path)
    guard = head["totals"]["guard"]
    counted = head["totals"]["by_year"][str(year)]
    compared = [m for m in meetings if m["status"] == "planned" or m["reason"] == SHARE_ABOVE]
    entries = [{"clip": m["clip"], "date": m["date"], "status": m["status"], "shifted": m["shifted_rows"],
                "number_only": m["rows_by_outcome"].get("matched_number_only", 0), "withheld": len(m["withheld"])}
               for m in compared]
    return {
        "compared": len(compared), "marker_rows": counted["marker_rows"],
        "number_only_rows": sum(e["number_only"] for e in entries),
        "number_only_rows_planned": sum(e["number_only"] for e in entries if e["status"] == "planned"),
        "mismatch": [e for e, m in zip(entries, compared, strict=True) if m["version_mismatch"]],
        "one_shifted": [e for e in entries if len(e["shifted"]) == 1],
        "one_number": [e for e, m in zip(entries, compared, strict=True)
                       if len(e["shifted"]) > 1 and not m["version_mismatch"]],
        "m3_mismatch": [e for e in entries if len(e["shifted"]) >= M3_SHIFTED_ROWS_FOR_MISMATCH],
        "m3_withheld": sum(e["number_only"] for e in entries
                           if len(e["shifted"]) >= M3_SHIFTED_ROWS_FOR_MISMATCH and e["status"] == "planned"),
        "withheld": counted["withheld_rows"],
        "offsets": Counter(row["offset"] for e in entries for row in e["shifted"]),
        "multi_fit": sum(1 for e in entries for row in e["shifted"] if len(row["fits"]) > 1),
        "hold_years": guard["hold_years"],
        "command_mismatch_clips": guard["version_mismatch_meetings"],
        "command_one_shifted_clips": guard["one_shifted_meetings"],
        "parity_stored_lacks": sum(1 for m in compared if m["parity"]["stored_not_in_pdf"]),
        "parity_pdf_lacks": sum(1 for m in compared if m["parity"]["pdf_not_stored"]),
        "parity_pdf_numbers_unstored": sum(len(m["parity"]["pdf_not_stored"]) for m in compared),
    }


def _percent(part: int, whole: int) -> str:
    return f"{(part / whole * 100 if whole else 0.0):.2f}%"


def lines_of(found: dict) -> list[tuple[str, str]]:
    withheld, marker_rows = found["withheld"], found["marker_rows"]
    offsets = found["offsets"]
    lines = [
        ("meetings compared with their agenda", str(found["compared"])),
        ("rows with a marker", str(marker_rows)),
        ("number-only rows, all meetings compared", str(found["number_only_rows"])),
        ("before the guard: number-only rows planned", str(found["number_only_rows_planned"])),
        ("meetings version_mismatch", f"{len(found['mismatch'])}"
         + (": clips " + ", ".join(e["clip"] for e in found["mismatch"]) if found["mismatch"] else "")),
        ("meetings with exactly one shifted row", f"{len(found['one_shifted'])}"
         + (": clips " + ", ".join(e["clip"] for e in found["one_shifted"]) if found["one_shifted"] else "")),
        ("meetings with one number shifted on two rows or more (not version_mismatch)", f"{len(found['one_number'])}"
         + (": clips " + ", ".join(e["clip"] for e in found["one_number"]) if found["one_number"] else "")),
        ("number-only rows withheld, share of rows with a marker", f"{withheld} ({_percent(withheld, marker_rows)})"),
        ("the guard withholds more than 5% of the year's rows with a marker",
         "yes" if marker_rows and withheld / marker_rows > HOLD_SHARE else "no"),
        ("after the guard: number-only rows planned", str(found["number_only_rows_planned"] - withheld)),
        ("shifted rows by offset (PDF number less stored number)",
         " ".join(f"{offset:+d}={offsets[offset]}" for offset in sorted(offsets)) or "none"),
        ("shifted rows that fit more than one other item", str(found["multi_fit"])),
        ("by M3's rule (two or more shifted rows): meetings version_mismatch", f"{len(found['m3_mismatch'])}"
         + (": clips " + ", ".join(e["clip"] for e in found["m3_mismatch"]) if found["m3_mismatch"] else "")),
        ("by M3's rule: number-only rows withheld, share of rows with a marker",
         f"{found['m3_withheld']} ({_percent(found['m3_withheld'], marker_rows)})"),
    ]
    for kind, entries in (("version_mismatch", found["mismatch"]), ("one shifted row", found["one_shifted"]),
                          ("one shifted number", found["one_number"])):
        for e in entries:
            lines.append((f"{kind} {e['date']} clip {e['clip']} {e['status']}",
                          f"shifted rows={len(e['shifted'])} "
                          f"different stored numbers={len(agenda_checks.shifted_numbers(e['shifted']))} "
                          f"number-only rows={e['number_only']} "
                          f"withheld={e['withheld']}: {_reads_as(e['shifted'])}"))
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--agendas", required=True, type=Path)
    parser.add_argument("--minutes", required=True, type=Path)
    parser.add_argument("--command-plan", type=Path, default=None)
    args = parser.parse_args()

    script = from_saved_plan(args.plan, args.agendas, args.minutes)
    print(f"-- {args.year}: from the plan saved before the apply ({args.plan.name}) and the cached texts")
    for label, value in lines_of(script):
        print(f"{label}: {value}")
    bands = ("0", "1 to 4", "5 to 19", "20 or more")
    print(f"meetings that hold a number-only row: {script['meetings_with_number_only']}; by how many worded rows "
          "they hold (matched by text or differing), meetings / number-only rows: "
          + "; ".join(f"{band} worded: {script['worded_in_number_only_meetings'][band]} / "
                      f"{script['number_only_by_worded'][band]}" for band in bands))
    print(f"worded rows of those meetings: matched their own number's item by text {script['worded_matched']}; "
          f"differ from it {script['worded_differ']}, of them shifted {script['worded_shifted']}")
    print(f"rows whose number the PDF does not print that hold the words of another item (not asked by the rule): "
          f"{script['not_in_pdf_fitting']}"
          + (f" in {len(script['not_in_pdf_fitting_meetings'])} meetings: clips "
             + ", ".join(script["not_in_pdf_fitting_meetings"]) if script["not_in_pdf_fitting"] else ""))
    if args.command_plan is not None:
        command = from_command_plan(args.command_plan, args.year)
        print(f"-- {args.year}: the command's own figures ({args.command_plan.name}), beside the script's")
        equal = 0
        pairs = list(zip(lines_of(script), lines_of(command), strict=True))
        for (label, mine), (its_label, its) in pairs:
            same = (label, mine) == (its_label, its)
            equal += same
            print(f"{label}: script {mine} | command {its} | {'equal' if same else 'DIFFERENT'}")
        print(f"lines equal: {equal} of {len(pairs)}")
        print(f"the command's totals: version_mismatch clips {', '.join(command['command_mismatch_clips']) or 'none'}; "
              f"one shifted row clips {', '.join(command['command_one_shifted_clips']) or 'none'}; "
              f"years held {', '.join(str(y) for y in command['hold_years']) or 'none'}")
        print(f"the command's parity (report only): meetings where a stored number at or below the PDF's highest is "
              f"not printed {command['parity_stored_lacks']}; meetings where the PDF prints a number no stored row "
              f"carries {command['parity_pdf_lacks']} ({command['parity_pdf_numbers_unstored']} such numbers)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
