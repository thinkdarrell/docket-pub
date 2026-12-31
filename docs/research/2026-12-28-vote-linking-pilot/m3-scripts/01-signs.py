"""Counts only, over all meetings of the copy: which runs of non-ASCII characters the stored titles and descriptions hold,
by year. Prints each distinct run (as code points) with its count; prints no row and no title."""
import collections, os, re
import psycopg2
url = os.environ["DATABASE_URL"]; assert "/docket_pilot_" in url
conn = psycopg2.connect(url); conn.set_session(readonly=True); cur = conn.cursor()
cur.execute("SELECT extract(year FROM m.meeting_date)::int, ai.title, ai.description FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id")
runs = collections.Counter()
for year, title, description in cur.fetchall():
    for col, text in (("title", title), ("description", description)):
        for run in re.findall(r"[^\x00-\x7f]+", text or ""):
            runs[(year, col, run)] += 1
for (year, col, run), n in sorted(runs.items(), key=lambda kv: (kv[0][0], kv[0][1], -kv[1])):
    print(year, col, n, " ".join(f"U+{ord(c):04X}" for c in run), repr(run))
