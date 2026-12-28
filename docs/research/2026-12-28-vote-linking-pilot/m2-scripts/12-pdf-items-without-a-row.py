"""Counts only, over all council meetings the dry run planned: the agenda PDF's items against the stored rows' marker numbers."""
import os, json, collections
from pathlib import Path
import psycopg2
from docket.analysis.agenda_parser import parse_agenda
from docket.analysis.agenda_match import leading_marker
RUN = Path(os.environ["RUN"]); url = os.environ["DATABASE_URL"]; assert "/docket_pilot_" in url
conn = psycopg2.connect(url); conn.set_session(readonly=True); cur = conn.cursor()
for y in (2022, 2016, 2010):
    planned = {}
    with (RUN / "out" / f"agenda-plan-{y}.jsonl").open() as f:
        f.readline()
        for line in f:
            m = json.loads(line)
            if m["status"] == "planned": planned[m["meeting_id"]] = m["clip"]
    c = collections.Counter()
    for mid, clip in planned.items():
        items = parse_agenda((RUN / "agendas" / f"{clip}.txt").read_text())
        nums = {p.item_number for p in items}
        cur.execute("SELECT title FROM agenda_items WHERE meeting_id = %s", (mid,))
        stored = collections.Counter()
        for (title,) in cur.fetchall():
            lm = leading_marker(title)
            if lm is not None: stored[lm.number] += 1
        c["meetings planned"] += 1
        c["PDF items"] += len(nums)
        c["PDF items some stored row names"] += len(nums & set(stored))
        c["PDF items no stored row names"] += len(nums - set(stored))
        c["meetings with such an item"] += bool(nums - set(stored))
        c["stored marker rows"] += sum(stored.values())
        c["distinct stored numbers"] += len(stored)
        c["stored rows beyond the first of their number"] += sum(stored.values()) - len(stored)
        c["PDF body chars"] += sum(len(p.body or "") for p in items)
    print(y, " ".join(f"{k}={v}" for k, v in c.items()), f"| mean PDF body chars={c['PDF body chars'] // max(c['PDF items'], 1)}")
