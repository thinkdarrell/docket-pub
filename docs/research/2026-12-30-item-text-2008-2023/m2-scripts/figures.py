"""Plan `birmingham-item-text-2008-2023`, M2: the codes, the two shares, the agenda-file flags
and the consent flips of one local-copy year, from a saved dry-run plan and the cached texts.

    figures.py --year 2010 --plan FILE --agendas DIR --minutes DIR [--command-plan FILE]

`--plan` is a plan `scripts/match_agenda_text.py dry-run --out` saved before M2 (so it holds no
code and no flag): each unmatched row's code is worked out again here from its stored title and
the cached agenda text by `docket.analysis.agenda_checks.row_code`, the function the command
calls, and each cached agenda's flags by `agenda_file_flags`. A meeting planned whole by
`--insert-empty` (`whole_agenda`) has no stored row and is left out of every count of rows; its
agenda file is still checked. A meeting whose agenda file is its minutes is skipped, as the
command skips it, and its rows leave the counts.

`--command-plan` is the plan the command itself saved for the same year at M2 (2009 and 2014,
which stand unapplied on the second copy): its figures are printed beside this script's and
each line says whether the two are equal.

Prints counts, clip ids and row counts only: no title, no agenda text, no minutes text.
Reads no database. A second run prints the same bytes.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from docket.analysis import agenda_checks, agenda_match
from docket.analysis.agenda_parser import parse_agenda

MARKER_OUTCOMES = ("not_in_pdf", "addendum_bare", "matched_number_only", "matched_text", "text_differs", "tail_differs")
IS_THE_MINUTES = "agenda file is the minutes"
SHARE_ABOVE = "unmatched share above 25%"


def _read(path: Path) -> tuple[dict, list[dict]]:
    lines = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return lines[0], lines[1:]


def _text(directory: Path, name: str) -> str | None:
    path = directory / name
    return path.read_text() if path.exists() else None


def from_saved_plan(plan_path: Path, agendas: Path, minutes: Path) -> dict:
    """The figures of one year from a plan saved before M2 and the cached texts."""
    _, meetings = _read(plan_path)
    out = {
        "meetings": len(meetings), "compared": 0, "marker_rows": 0, "unmatched_rows": 0,
        "rows_by_code": dict.fromkeys(agenda_checks.CODES, 0),
        "flags": {flag: [] for flag in agenda_checks.AGENDA_FLAGS},
        "consent_flips": 0, "flips_to_true": 0, "flips_to_false": 0,
        "skipped_as_the_minutes": [], "skipped_above_25": 0,
        # How far the cached text is the text the saved plan was made from.
        "pdf_title_same": 0, "pdf_title_differs": 0, "meetings_with_an_unmatched_row": 0,
    }
    for meeting in meetings:
        clip = meeting["clip"]
        text = _text(agendas, f"{clip}.txt")
        flags: list[str] = []
        if text is not None:
            flags = agenda_checks.agenda_file_flags(
                text, _text(minutes, f"minutes-{clip}.txt"), date.fromisoformat(meeting["date"]))
            for flag in flags:
                out["flags"][flag].append(clip)
        if agenda_checks.SAME_AS_MINUTES in flags:
            out["skipped_as_the_minutes"].append(clip)
            continue
        compared = meeting["status"] == "planned" or meeting["reason"] == SHARE_ABOVE
        if not compared or meeting.get("whole_agenda"):
            continue
        out["compared"] += 1
        out["skipped_above_25"] += meeting["reason"] == SHARE_ABOVE
        out["marker_rows"] += sum(meeting["rows_by_outcome"].get(outcome, 0) for outcome in MARKER_OUTCOMES)
        out["unmatched_rows"] += len(meeting["unmatched"])
        out["meetings_with_an_unmatched_row"] += bool(meeting["unmatched"])
        parsed_items = parse_agenda(text)
        by_number = {p.item_number: p for p in parsed_items}
        for row in meeting["unmatched"]:
            marker = agenda_match.leading_marker(row["stored_title"])
            parsed = by_number.get(marker.number)
            same = (parsed.title if parsed is not None else None) == row["pdf_title"]
            out["pdf_title_same" if same else "pdf_title_differs"] += 1
            match = agenda_match.RowMatch({"title": row["stored_title"]}, row["outcome"], parsed=parsed, marker=marker)
            out["rows_by_code"][agenda_checks.row_code(match, parsed_items)] += 1
        for change in meeting["changes"]:
            old, new = bool(change["old"]["is_consent"]), bool(change["new"]["is_consent"])
            if old != new:
                out["consent_flips"] += 1
                out["flips_to_true" if new else "flips_to_false"] += 1
    return out


def from_command_plan(plan_path: Path, year: int) -> dict:
    """The same figures as the command itself counted them, from the plan it saved at M2."""
    head, meetings = _read(plan_path)
    totals = head["totals"]
    counted = totals["by_year"].get(str(year), {"marker_rows": 0, "unmatched_rows": 0, "consent_flips": 0,
                                                "rows_by_code": dict.fromkeys(agenda_checks.CODES, 0)})
    flips = [(bool(c["old"]["is_consent"]), bool(c["new"]["is_consent"]))
             for m in meetings for c in m["changes"] if c["old"]["is_consent"] != c["new"]["is_consent"]]
    return {
        "meetings": totals["meetings"],
        "compared": sum(1 for m in meetings if m["status"] == "planned" or m["reason"] == SHARE_ABOVE),
        "marker_rows": counted["marker_rows"], "unmatched_rows": counted["unmatched_rows"],
        "rows_by_code": counted["rows_by_code"], "flags": totals["agenda_flags"],
        "consent_flips": counted["consent_flips"],
        "flips_to_true": sum(1 for _, new in flips if new), "flips_to_false": sum(1 for _, new in flips if not new),
        "skipped_as_the_minutes": [m["clip"] for m in meetings if m["reason"] == IS_THE_MINUTES],
        "skipped_above_25": totals["meetings_skipped"].get(SHARE_ABOVE, 0),
        "meetings_with_an_unmatched_row": sum(1 for m in meetings if m["unmatched"]),
        "stop": head["stop"],
    }


def _percent(part: int, whole: int) -> str:
    return f"{(part / whole * 100 if whole else 0.0):.2f}%"


def lines_of(found: dict) -> list[tuple[str, str]]:
    codes = found["rows_by_code"]
    unexplained = codes["gap"] + codes["differs"]
    lines = [
        ("meetings in the plan", str(found["meetings"])),
        ("meetings compared with their agenda", f"{found['compared']} ({found['skipped_above_25']} of them skipped above 25%)"),
        ("rows with a marker", str(found["marker_rows"])),
        ("unmatched rows, raw share", f"{found['unmatched_rows']} ({_percent(found['unmatched_rows'], found['marker_rows'])})"),
        ("rows by code", " ".join(f"{code}={codes[code]}" for code in agenda_checks.CODES)),
        ("explained rows", str(codes["addendum"] + codes["clerk_note"])),
        ("unexplained rows, unexplained share", f"{unexplained} ({_percent(unexplained, found['marker_rows'])})"),
        ("unexplained share at or under 5%", "yes" if unexplained <= 0.05 * found["marker_rows"] else "no"),
        ("meetings with an unmatched row", str(found["meetings_with_an_unmatched_row"])),
        ("is_consent flips", f"{found['consent_flips']} (to true {found['flips_to_true']}, to false {found['flips_to_false']})"),
        ("skipped as the minutes", ", ".join(found["skipped_as_the_minutes"]) or "none"),
    ]
    for flag in agenda_checks.AGENDA_FLAGS:
        clips = found["flags"][flag]
        lines.append((f"agenda-file flag {flag}", f"{len(clips)} meetings" + (": clips " + ", ".join(clips) if clips else "")))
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
    print(f"unmatched rows whose PDF title in the saved plan is the cached text's: {script['pdf_title_same']} "
          f"of {script['pdf_title_same'] + script['pdf_title_differs']}")
    if args.command_plan is not None:
        command = from_command_plan(args.command_plan, args.year)
        print(f"-- {args.year}: the command's own figures ({args.command_plan.name}), beside the script's")
        print(f"the command's plan says stop: {'yes' if command['stop'] else 'no'}")
        equal = 0
        pairs = list(zip(lines_of(script), lines_of(command), strict=True))
        for (label, mine), (_, its) in pairs:
            equal += mine == its
            print(f"{label}: script {mine} | command {its} | {'equal' if mine == its else 'DIFFERENT'}")
        print(f"lines equal: {equal} of {len(pairs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
