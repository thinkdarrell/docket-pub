"""Fetch Birmingham's minutes and agenda PDFs into a cache, one request at a time, two seconds apart.

Layouts match the repository's services: minutes as `minutes-<clip>.txt` (and the PDF beside it as
`minutes-<clip>.pdf`, kept for page offsets), agendas as `<clip>.pdf` + `<clip>.txt` through
`docket.services.agenda_text.fetch_agendas`. Clips come from the saved Granicus listing.
"""
import json, sys, time, logging
from pathlib import Path
import requests
from docket.analysis.minutes_parser import extract_text_from_pdf
from docket.services.agenda_text import fetch_agendas

logging.basicConfig(level=logging.WARNING)
LISTING = Path(sys.argv[1]); ROOT = Path(sys.argv[2]); DELAY = 2.0
rows = [r for r in json.load(open(LISTING)) if r["external_id"].isdigit()]
rows.sort(key=lambda r: r["date"], reverse=True)  # newest first
mins_dir, ag_dir = ROOT / "minutes", ROOT / "agendas"
log = open(ROOT / "fetch-log.txt", "a")
def say(s):
    print(s, flush=True); log.write(s + "\n"); log.flush()
say(f"start {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} clips={len(rows)}")
n_min = {"cached": 0, "fetched": 0, "skipped": 0}
for r in rows:
    clip = r["external_id"]
    tp, sp, pp = mins_dir / f"minutes-{clip}.txt", mins_dir / f"minutes-{clip}.skip", mins_dir / f"minutes-{clip}.pdf"
    if tp.exists():
        n_min["cached"] += 1; continue
    if sp.exists():
        n_min["skipped"] += 1; continue
    if not r["minutes_url"]:
        sp.write_text("no minutes link\n"); n_min["skipped"] += 1; say(f"minutes {clip} {r['date']} skipped: no link"); continue
    try:
        resp = requests.get(r["minutes_url"], timeout=60, allow_redirects=True)
        resp.raise_for_status(); content = resp.content
    except requests.RequestException as exc:
        sp.write_text(f"fetch failed: {exc}\n"); n_min["skipped"] += 1; say(f"minutes {clip} {r['date']} skipped: {exc}"); time.sleep(DELAY); continue
    time.sleep(DELAY)
    if content[:5] != b"%PDF-":
        sp.write_text("not a PDF\n"); n_min["skipped"] += 1; say(f"minutes {clip} {r['date']} skipped: not a PDF ({len(content)} bytes)"); continue
    try:
        text = extract_text_from_pdf(content)
    except Exception as exc:
        sp.write_text(f"text could not be read: {exc}\n"); n_min["skipped"] += 1; say(f"minutes {clip} {r['date']} skipped: unreadable {exc}"); continue
    if not text:
        sp.write_text("no text\n"); n_min["skipped"] += 1; say(f"minutes {clip} {r['date']} skipped: no text"); continue
    pp.write_bytes(content); tp.write_bytes(text.encode("utf-8")); n_min["fetched"] += 1
    say(f"minutes {clip} {r['date']} fetched {len(content)} bytes, {len(text)} chars")
say(f"minutes done {n_min}")
results = fetch_agendas([{"external_id": r["external_id"], "agenda_url": r["agenda_url"]} for r in rows], ag_dir, delay=DELAY)
from collections import Counter
say(f"agendas done {dict(Counter(x['status'] for x in results))}")
for x in results:
    if x["status"] == "skipped": say(f"agenda {x['clip']} skipped: {x['reason']}")
say(f"end {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")
