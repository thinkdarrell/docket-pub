"""Milestone 1 measurements of plan `birmingham-matter-linking-measured`.

Reads the files operator step O1 left under ``data/lineage/`` (untracked) and
the session's own D91 verdicts, and prints four lines: the agenda sample, the
minutes check, the listing comparison, and the D91 reading. It opens no
database and makes no network request.

Run from the worktree root:

    venv/bin/python -m scripts.spikes.lineage.m1_measure

It writes two working files beside its inputs:
``data/lineage/agenda_sample_report.tsv`` (one row per sampled clip) and
``data/lineage/agenda_sample_notfound.tsv`` (every stored row that was counted
and not found in the parsed agenda, for the session to read).
"""

from __future__ import annotations

import csv
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from docket.analysis.agenda_parser import parse_agenda

DATA = Path("data/lineage")
RESEARCH = Path("docs/research/2026-12-20-item-lineage")
D91_VERDICTS = RESEARCH / "d91-identifiers.jsonl"

MIN_TEXT_CHARS = 2000  # characters that are not white space
MIN_TITLE_CHARS = 60  # normalised characters a stored title must have
CLEAN_FRACTION = 0.9

# The three leading markers the plan names: ``ITEM N.``, ``CONSENT ITEM N.``
# and ``CONSENT(ph) ITEM N.``.
_NAMED_MARKER_RE = re.compile(
    r"^\s*(?:CONSENT(?:\s*\([a-z]+\))?\s+)?ITEM\s+\d+\.", re.IGNORECASE
)
# Every leading marker the stored rows of the sample carry: the three above
# and the same with ``P``, ``P(ph)``, ``(ph)`` or ``ADDENDUM`` (once spelled
# ``ADDENUM``) in front. The agenda parser's own marker, which is searched
# for anywhere, finds the ``ITEM N.`` inside each of them.
_ANY_MARKER_RE = re.compile(
    r"^\s*(?:(?:CONSENT|ADDEND?UM|P)\b)?\s*(?:\([a-z]+\))?\s*ITEM\s+\d+\.",
    re.IGNORECASE,
)

csv.field_size_limit(10**9)


def normalise(text: str) -> str:
    """Lower-case and keep only letters and digits."""
    return "".join(ch for ch in text.lower() if ch.isalnum())


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def agenda_text(clip: str) -> str:
    """The ``pdftotext -layout`` text of a fetched agenda, extracted once."""
    pdf = DATA / "agendas" / f"agenda-{clip}.pdf"
    txt = DATA / "agendas" / f"agenda-{clip}.txt"
    if not txt.exists():
        subprocess.run(
            ["pdftotext", "-layout", str(pdf), str(txt)],
            check=False,
            stderr=subprocess.DEVNULL,
        )
    return txt.read_text(encoding="utf-8", errors="replace") if txt.exists() else ""


def stored_rows() -> dict[str, list[dict]]:
    """Stored agenda items by meeting id, from the export and the 2024 list."""
    by_meeting: dict[str, list[dict]] = {}
    for row in read_csv(DATA / "export" / "agenda_items.csv"):
        by_meeting.setdefault(row["meeting_id"], []).append(row)
    for row in read_csv(DATA / "items_2024.csv"):
        row = dict(row, id=row["agenda_item_id"])
        by_meeting.setdefault(row["meeting_id"], []).append(row)
    return by_meeting


def measure_agenda_sample() -> str:
    sample = [r for r in read_csv(DATA / "agenda_list.csv") if r["in_sample"] == "1"]
    stored = stored_rows()
    report_rows = []
    notfound_rows = []
    n_pdf = n_text = n_clean = 0
    for row in sample:
        clip = row["clip"]
        pdf = DATA / "agendas" / f"agenda-{clip}.pdf"
        is_pdf = pdf.exists() and pdf.read_bytes()[:4] == b"%PDF"
        text = agenda_text(clip) if is_pdf else ""
        chars = len("".join(text.split()))
        has_text = is_pdf and chars >= MIN_TEXT_CHARS
        parsed = parse_agenda(text) if has_text else []
        haystacks = [normalise(f"{p.title} {p.body}") for p in parsed]
        whole = normalise(text)

        rows = stored.get(row["meeting_id"], [])
        counted = found = found_named = found_in_text = 0
        for item in rows:
            title = item["title"] or ""
            key = normalise(_ANY_MARKER_RE.sub("", title, count=1))
            if len(key) < MIN_TITLE_CHARS:
                continue
            counted += 1
            key = key[:MIN_TITLE_CHARS]
            hit = any(key in h for h in haystacks)
            found += hit
            named_key = normalise(_NAMED_MARKER_RE.sub("", title, count=1))
            found_named += any(named_key[:MIN_TITLE_CHARS] in h for h in haystacks)
            in_text = key in whole
            found_in_text += in_text
            if not hit:
                notfound_rows.append(
                    [clip, row["meeting_date"], item["id"], item["item_number"],
                     "yes" if in_text else "no", " ".join(title.split())[:200]]
                )

        with_description = [i for i in rows if (i.get("description") or "").strip()]
        if with_description and len(with_description) * 2 >= len(rows):
            same_numbers = (
                "yes"
                if {i["item_number"] for i in rows} == {p.item_number for p in parsed}
                else "no"
            )
        else:
            same_numbers = "n/a"

        fraction = found / counted if counted else 0.0
        clean = has_text and bool(parsed) and counted > 0 and fraction >= CLEAN_FRACTION
        n_pdf += is_pdf
        n_text += has_text
        n_clean += clean
        report_rows.append(
            [clip, row["meeting_date"], "pdf" if is_pdf else "not-pdf", chars,
             len(parsed), len(rows), counted, found, f"{fraction:.3f}",
             found_named, found_in_text, same_numbers, "clean" if clean else "not-clean"]
        )

    with (DATA / "agenda_sample_report.tsv").open("w", newline="", encoding="utf-8") as h:
        writer = csv.writer(h, delimiter="\t")
        writer.writerow(
            ["clip", "date", "pdf", "chars", "parsed", "stored", "counted", "found",
             "fraction", "found_three_named_markers", "found_anywhere_in_text",
             "same_item_numbers", "verdict"]
        )
        writer.writerows(report_rows)
    with (DATA / "agenda_sample_notfound.tsv").open("w", newline="", encoding="utf-8") as h:
        writer = csv.writer(h, delimiter="\t")
        writer.writerow(["clip", "date", "item_id", "item_number", "in_text", "title"])
        writer.writerows(notfound_rows)

    return (
        f"agenda sample: {len(sample)} listed, {n_pdf} fetched as PDF, "
        f"{n_text} with a text layer, {n_clean} clean "
        f"(found/stored per clip in {DATA / 'agenda_sample_report.tsv'})"
    )


def measure_minutes() -> str:
    listed = read_csv(DATA / "minutes_list.csv")
    kinds: Counter[str] = Counter()
    for row in listed:
        path = DATA / "minutes-check" / f"minutes-{row['clip']}.bin"
        head = path.read_bytes()[:200] if path.exists() else b""
        if head[:4] == b"%PDF":
            kinds["pdf"] += 1
        elif b"<html" in head.lower() or b"<!doctype" in head.lower():
            kinds["html"] += 1
        else:
            kinds["other"] += 1
    return (
        f"minutes check: {len(listed)} listed, {kinds['pdf']} PDF, "
        f"{kinds['html']} HTML, {kinds['other']} other"
    )


def measure_listing() -> str:
    def clips(name: str) -> set[int]:
        text = (DATA / "listing" / name).read_text(encoding="utf-8", errors="replace")
        return {int(m) for m in re.findall(r"clip_id=(\d+)", text)}

    def show(ids: set[int]) -> str:
        if not ids:
            return "none"
        ordered = sorted(ids)
        if len(ordered) > 12:
            return f"{len(ordered)} ids, {ordered[0]} to {ordered[-1]}"
        return " ".join(str(i) for i in ordered)

    two, six = clips("view2.html"), clips("view6.html")
    return (
        f"listing: view 2 lists {len(two)} clips, view 6 lists {len(six)}; "
        f"in view 6 only: {show(six - two)}; in view 2 only: {show(two - six)}"
    )


def measure_d91() -> str:
    if not D91_VERDICTS.exists():
        return f"d91: no verdicts yet ({D91_VERDICTS} does not exist)"
    verdicts: Counter[str] = Counter()
    lines = [l for l in D91_VERDICTS.read_text(encoding="utf-8").splitlines() if l.strip()]
    for line in lines:
        verdicts[json.loads(line)["verdict"]] += 1
    return (
        f"d91: {len(lines)} identifiers read: {verdicts['agenda']} agenda, "
        f"{verdicts['transcript']} transcript, {verdicts['both']} both, "
        f"{verdicts['neither']} neither"
    )


def main() -> int:
    print(measure_agenda_sample())
    print(measure_minutes())
    print(measure_listing())
    print(measure_d91())
    return 0


if __name__ == "__main__":
    sys.exit(main())
