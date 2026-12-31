"""Counts over saved dry-run plans of `scripts/match_agenda_text.py`, for the readers M0 traces.

Plan `birmingham-item-text-2008-2023`, M0. No database and no network; reads
the plan files named and prints counts only (no title, no text).

    venv/bin/python <this file> YEAR=FILE [YEAR=FILE ...]

Per plan, from its totals line: the rows to change, the rows whose
`is_consent` would change, the hearing reader's forecast (`hearings`, what
`read_hearing` gives the old and the new title), and the changed rows by
`processing_status` (`before_ai_rerun_rows_by_status`: the rows a `requeue
--since` would be asked about; it queues the `completed` and the
`data_quality_skipped`). From its meetings: the rows whose title the adoption
sweep (`is_adoption_title`) reads as approving minutes before and after, the
consent flips by direction, and the meetings given a whole agenda with the
items they would be given (a plan made with `--insert-empty`).
"""

from __future__ import annotations

import json
import sys
from collections import Counter

from docket.analysis.minutes_approval import is_adoption_title


def main() -> int:
    grand = Counter()
    for spec in sys.argv[1:]:
        year, _, path = spec.partition("=")
        tally = Counter()
        totals = {}
        with open(path) as lines:
            for line in lines:
                entry = json.loads(line)
                if entry.get("kind") != "meeting":
                    totals = entry.get("totals", totals)
                    continue
                if entry.get("status") != "planned":
                    continue
                if entry.get("whole_agenda"):
                    tally["meetings given a whole agenda"] += 1
                    tally["items they would be given"] += len(entry.get("inserts", []))
                    tally["of them, titles read as approving minutes"] += sum(
                        is_adoption_title(i["title"]) for i in entry.get("inserts", []))
                    continue
                tally["items to insert in a meeting that has items"] += len(entry.get("inserts", []))
                for change in entry.get("changes", []):
                    old, new = change["old"], change["new"]
                    was, now = is_adoption_title(old["title"]), is_adoption_title(new["title"])
                    tally["adoption title before"] += was
                    tally["adoption title after"] += now
                    tally["adoption title newly read"] += (now and not was)
                    if old["is_consent"] != new["is_consent"]:
                        tally["consent to true" if new["is_consent"] else "consent to false"] += 1
        by_status = totals.get("before_ai_rerun_rows_by_status", {})
        queued = by_status.get("completed", 0) + by_status.get("data_quality_skipped", 0)
        print(f"year {year}: rows to change {totals.get('rows_to_change')}; is_consent changes "
              f"{totals.get('columns_to_change', {}).get('is_consent')} (to true {tally['consent to true']}, "
              f"to false {tally['consent to false']}); hearings {json.dumps(totals.get('hearings'), sort_keys=True)}; "
              f"changed rows by processing_status {json.dumps(by_status, sort_keys=True)}; "
              f"rows a requeue would queue (completed and data_quality_skipped) {queued}; "
              f"changed rows whose title reads as approving minutes: before {tally['adoption title before']}, "
              f"after {tally['adoption title after']}, newly {tally['adoption title newly read']}; "
              f"items to insert in a meeting that has items {tally['items to insert in a meeting that has items']}; "
              f"meetings given a whole agenda {tally['meetings given a whole agenda']}, "
              f"items they would be given {tally['items they would be given']}, "
              f"of them titles read as approving minutes {tally['of them, titles read as approving minutes']}")
        grand["rows to change"] += totals.get("rows_to_change") or 0
        grand["queued"] += queued
        grand["completed"] += by_status.get("completed", 0)
        for key, n in (totals.get("hearings") or {}).items():
            grand[f"hearings {key}"] += n
        grand["adoption newly"] += tally["adoption title newly read"]
    print(f"all plans named: rows to change {grand['rows to change']}; changed rows that are completed "
          f"{grand['completed']}; rows a requeue would queue {grand['queued']}; hearings newly_read "
          f"{grand['hearings newly_read']}, date_newly_found {grand['hearings date_newly_found']}, "
          f"date_differs {grand['hearings date_differs']}, no_longer_read {grand['hearings no_longer_read']}; "
          f"titles newly read as approving minutes {grand['adoption newly']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
