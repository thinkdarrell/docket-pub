"""Counts only, over all meetings of the copy, by year: items, headings (is_heading), items that are not headings and how many
hold a description, and the titles that still hold a mis-decoded sign, by kind of row. Prints no row."""
import collections, os, re
import psycopg2
from docket.analysis.agenda_match import is_heading, mend_misdecoded
url = os.environ["DATABASE_URL"]; assert "/docket_pilot_" in url
conn = psycopg2.connect(url); conn.set_session(readonly=True); cur = conn.cursor()
cur.execute("SELECT extract(year FROM m.meeting_date)::int, ai.title, ai.description FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id")
c = collections.defaultdict(collections.Counter)
for year, title, description in cur.fetchall():
    k = c[year]; k["items"] += 1
    row = {"title": title, "description": description}
    full = bool(re.search(r"\S", description or ""))
    signed = mend_misdecoded(title or "") != (title or "")
    if is_heading(row):
        k["headings"] += 1; k["headings whose title holds a sign"] += signed
    else:
        k["not headings"] += 1; k["with full text"] += full
        k["with full text, title holds a sign"] += signed and full
        k["without full text, title holds a sign"] += signed and not full
    k["descriptions that hold a sign"] += mend_misdecoded(description or "") != (description or "")
for year in sorted(c):
    k = c[year]
    print(f"{year}: items={k['items']} headings={k['headings']} not headings={k['not headings']} with full text={k['with full text']} "
          f"({k['with full text'] / k['not headings'] * 100:.1f}%) | titles that hold a sign: headings={k['headings whose title holds a sign']} "
          f"with full text={k['with full text, title holds a sign']} without full text={k['without full text, title holds a sign']} "
          f"| descriptions that hold a sign={k['descriptions that hold a sign']}")
cur.execute("SELECT pg_database_size(current_database())"); print("database bytes:", cur.fetchone()[0])
