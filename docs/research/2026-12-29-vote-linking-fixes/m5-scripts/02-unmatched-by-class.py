"""Plan birmingham-vote-linking-fixes, M5: where each year's unmatched rows lie, by class.

Reads the agenda plan files the dry runs saved ($NEW/out/agenda-plan-<year>.jsonl), which hold
every meeting's rows. Of a meeting of a held class (held_out, reserve) it adds numbers into
sums and prints nothing else: no clip, no row, no title. Of a tuning meeting it prints one
line of counts, and, with `--rows <year>`, the unmatched rows of that year's tuning meetings
(stored title beside the PDF's, each cut to 110 characters), the class asserted on each line
printed. Opens no database.

    venv/bin/python docs/research/2026-12-29-vote-linking-fixes/m5-scripts/02-unmatched-by-class.py [--kinds | --rows YEAR [--most N]]
"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from docket.services.pilot_snapshot import meeting_class  # noqa: E402

NEW = Path("/home/thinkdarrell/docket-pub-runs/vote-fixes")
YEARS = (2009, 2013, 2014, 2018, 2021)
UNMATCHED = ("not_in_pdf", "text_differs", "tail_differs", "addendum_bare")
MATCHED = ("matched_number_only", "matched_text")


def meetings(year):
    with (NEW / "out" / f"agenda-plan-{year}.jsonl").open() as f:
        head = json.loads(f.readline())
        assert head["kind"] == "totals"
        return head, [json.loads(line) for line in f]


def cut(text, n=110):
    text = " ".join(str(text or "").split())
    return text if len(text) <= n else text[:n] + "..."


def summary():
    for year in YEARS:
        head, found = meetings(year)
        t = head["totals"]
        print(f"== {year}: stop={head['stop']} meetings={t['meetings']} planned={t['meetings_planned']} "
              f"unmatched={t['unmatched_rows']} of {t['marker_rows']} ({t['unmatched_share'] * 100:.2f}%)")
        by_class = collections.defaultdict(collections.Counter)
        for m in found:
            c = by_class[meeting_class(m["clip"])]
            c["meetings"] += 1
            c[m["status"]] += 1
            if m["reason"]:
                c["skipped, " + m["reason"]] += 1
            if m.get("whole_agenda"):
                c["given the agenda's items"] += 1
                c["items to insert, whole agenda"] += len(m["inserts"])
            elif m["inserts"]:
                c["items to insert, a meeting with rows"] += len(m["inserts"])
            c["rows to change"] += len(m["changes"])
            c["unmatched rows"] += len(m["unmatched"])
            for outcome, n in m["rows_by_outcome"].items():
                c["rows " + outcome] += n
            if m["unmatched"]:
                c["meetings with an unmatched row"] += 1
        for klass in ("tuning", "held_out", "reserve"):
            c = by_class[klass]
            print(f"   {klass}: " + " ".join(f"{k}={c[k]}" for k in sorted(c)))
        # without the meetings of each kind: what the share would be (arithmetic, nothing is changed)
        marker = sum(sum(n for o, n in m["rows_by_outcome"].items() if o in UNMATCHED + MATCHED) for m in found)
        print(f"   rows of an unmatched or matched outcome, every meeting that was compared: {marker}")
        tuning = [m for m in found if meeting_class(m["clip"]) == "tuning"]
        for m in sorted(tuning, key=lambda m: -len(m["unmatched"])):
            assert meeting_class(m["clip"]) == "tuning"
            if not m["unmatched"] and m["status"] == "planned" and not m.get("whole_agenda"):
                continue
            rows = " ".join(f"{k}={v}" for k, v in sorted(m["rows_by_outcome"].items()))
            print(f"   tuning clip {m['clip']} {m['date']} {m['status']}"
                  f"{' (' + m['reason'] + ')' if m['reason'] else ''}"
                  f"{' whole agenda, items=' + str(len(m['inserts'])) if m.get('whole_agenda') else ''}"
                  f" unmatched={len(m['unmatched'])} | {rows}")


def rows(year, most):
    _, found = meetings(year)
    tuning = [m for m in found if meeting_class(m["clip"]) == "tuning" and m["unmatched"]]
    for m in sorted(tuning, key=lambda m: -len(m["unmatched"]))[:most]:
        assert meeting_class(m["clip"]) == "tuning"
        print(f"== tuning clip {m['clip']} {m['date']} {m['status']} {m['reason'] or ''} unmatched={len(m['unmatched'])}")
        for u in m["unmatched"]:
            assert meeting_class(m["clip"]) == "tuning"
            print(f"   {u['outcome']}: stored [{cut(u['stored_title'])}] | pdf [{cut(u['pdf_title'])}]")


def kinds():
    """The unmatched rows of the tuning meetings, by a kind a program can tell from the stored title."""
    for year in YEARS:
        _, found = meetings(year)
        c = collections.Counter()
        for m in found:
            if meeting_class(m["clip"]) != "tuning":
                continue
            for u in m["unmatched"]:
                stored = (u["stored_title"] or "").upper()
                if u["outcome"] == "not_in_pdf":
                    c["not_in_pdf, the stored title says ADDENDUM" if "ADDENDUM" in stored
                      else "not_in_pdf, no ADDENDUM in the stored title"] += 1
                else:
                    c[u["outcome"] + (", the stored title is under 80 characters" if len(stored) < 80
                                      else ", the stored title is 80 characters or more")] += 1
        print(f"{year} tuning, unmatched rows by kind: " + " | ".join(f"{k}={c[k]}" for k in sorted(c)))


if __name__ == "__main__":
    if "--kinds" in sys.argv:
        kinds()
    elif "--rows" in sys.argv:
        year = int(sys.argv[sys.argv.index("--rows") + 1])
        most = int(sys.argv[sys.argv.index("--most") + 1]) if "--most" in sys.argv else 4
        rows(year, most)
    else:
        summary()
