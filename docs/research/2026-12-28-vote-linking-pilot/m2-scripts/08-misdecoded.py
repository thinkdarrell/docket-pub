"""Counts only, over all meetings: unmatched rows whose stored title is mis-decoded and agrees with the PDF once decoded;
the unmatched share each year would have without them; items of the copy whose title holds the signs. Prints no row."""
import json, os, sys, collections, importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("reading", Path(__file__).with_name("07-reading.py"))
# reuse the decoder and the test without running the reading: copy the few lines
import re
from docket.analysis.agenda_match import leading_marker, _compare
import psycopg2
MOJI = re.compile("[\u00c2\u00c3]|\u00e2\u20ac")
def _bytes(part):
    out = bytearray()
    for ch in part:
        try: out += ch.encode("cp1252")
        except UnicodeEncodeError:
            if ord(ch) < 256: out.append(ord(ch))
            else: raise
    return bytes(out)
def demoji(t):
    out = []
    for part in re.split(r"(\s+)", t):
        try: out.append(_bytes(part).decode("utf-8"))
        except (UnicodeEncodeError, UnicodeDecodeError): out.append(part)
    return "".join(out)
OUT = Path(os.environ["RUN"]) / "out"
for y in (2022, 2016, 2010):
    c = collections.Counter()
    with (OUT / f"agenda-plan-{y}.jsonl").open() as f:
        head = json.loads(f.readline()); t = head["totals"]
        for line in f:
            m = json.loads(line)
            for u in m["unmatched"]:
                c["unmatched"] += 1
                st = u["stored_title"]
                if MOJI.search(st): c["unmatched, holds the signs"] += 1
                if u["pdf_title"] and MOJI.search(st):
                    fx = demoji(st); fm = leading_marker(fx)
                    if fx != st and fm is not None and _compare(fx, fm, u["pdf_title"])[0] == "matched_text":
                        c["unmatched, agrees once decoded"] += 1; c[f"  of them {u['outcome']}"] += 1
            for ch in m["changes"]:
                if MOJI.search(ch["old"]["title"] or ""): c["matched rows whose old title holds the signs"] += 1
                if MOJI.search(ch["new"]["title"] or ""): c["matched rows whose NEW title holds the signs"] += 1
    rest = t["unmatched_rows"] - c["unmatched, agrees once decoded"]
    print(y, " ".join(f"{k}={v}" for k, v in c.items()), f"| unmatched without them={rest} of {t['marker_rows']} ({rest / t['marker_rows'] * 100:.2f}%)")
url = os.environ["DATABASE_URL"]; assert "/docket_pilot_" in url
conn = psycopg2.connect(url); conn.set_session(readonly=True); cur = conn.cursor()
cur.execute("SELECT extract(year FROM m.meeting_date)::int, count(*), count(*) FILTER (WHERE ai.title ~ '[ÂÃ]|â€'), count(DISTINCT m.id) FILTER (WHERE ai.title ~ '[ÂÃ]|â€') FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id GROUP BY 1 ORDER BY 1")
for r in cur.fetchall(): print(f"copy now, {r[0]}: items={r[1]} titles that hold the signs={r[2]} in meetings={r[3]}")
