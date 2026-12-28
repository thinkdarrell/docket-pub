"""M2 figures: aggregates over all meetings (counts only), and the tuning meetings' unmatched rows to files.
Reads the plan files and, read-only, the copy. Prints no row of a held meeting."""
import json, os, re, sys, collections
from pathlib import Path
import psycopg2, psycopg2.extras
from docket.services.pilot_snapshot import meeting_class
from docket.analysis.agenda_match import is_heading, leading_marker

RUN = Path(os.environ["RUN"]); OUT = RUN / "out"
url = os.environ["DATABASE_URL"]; assert "/docket_pilot_" in url
UNM = ("not_in_pdf", "addendum_bare", "text_differs", "tail_differs")
clip_re = re.compile(r'"clip": "(\d+)"')

print("== plan files, aggregates over all meetings (the state the dry run read, before any apply)")
for y in (2022, 2016, 2010):
    c = collections.Counter(); bycls = collections.Counter(); skipped_share = 0
    tun = (OUT / f"unmatched-tuning-{y}.jsonl").open("w")
    with (OUT / f"agenda-plan-{y}.jsonl").open() as f:
        head = json.loads(f.readline()); assert head["kind"] == "totals"
        for line in f:
            clip = clip_re.search(line[:400]).group(1)
            cls = meeting_class(clip)
            m = json.loads(line)
            assert m["clip"] == clip
            c["meetings"] += 1; c[f"meetings {m['status']}"] += 1
            bycls[(cls, m["status"], m["reason"])] += 1
            for ch in m["changes"]:
                o, n = ch["old"], ch["new"]
                c["rows changed"] += 1
                c[f"changed, outcome {ch['outcome']}"] += 1
                if len(n["title"] or "") > len(o["title"] or ""): c["title lengthened"] += 1
                elif (n["title"] or "") != (o["title"] or ""): c["title changed, not longer"] += 1
                else: c["title the same"] += 1
                if not (o["description"] or "").strip() and (n["description"] or "").strip(): c["description gained"] += 1
                if o["is_consent"] != n["is_consent"]:
                    c["is_consent changed"] += 1
                    c[f"is_consent {o['is_consent']} -> {n['is_consent']}"] += 1
                c["title bytes added"] += len((n["title"] or "").encode()) - len((o["title"] or "").encode())
                c["description bytes added"] += len((n["description"] or "").encode()) - len((o["description"] or "").encode())
            for u in m["unmatched"]:
                c[f"unmatched {u['outcome']}"] += 1
                c[f"unmatched in {('tuning' if cls == 'tuning' else 'held')} meetings"] += 1
                if cls == "tuning":
                    tun.write(json.dumps({"clip": clip, "date": m["date"], "status": m["status"], **u}) + "\n")
            c["inserts"] += len(m["inserts"])
    tun.close()
    print(y, "stop=", head["stop"])
    for k in sorted(c): print(f"  {k}={c[k]}")
    for k in sorted(bycls, key=str): print(f"  class/status/reason {k}={bycls[k]}")

print("== the copy now, by year (counts only)")
conn = psycopg2.connect(url); conn.set_session(readonly=True)
cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
cur.execute("""SELECT extract(year FROM m.meeting_date)::int AS yr, m.external_id AS clip, m.meeting_type, ai.id, ai.title, ai.description, ai.is_consent
                 FROM agenda_items ai JOIN meetings m ON m.id = ai.meeting_id ORDER BY ai.id""")
tot = collections.defaultdict(collections.Counter)
head_titles = collections.defaultdict(collections.Counter)
for r in cur:
    y = r["yr"]; t = tot[y]
    t["items"] += 1
    h = is_heading(r)
    has = bool((r["description"] or "").strip())
    if h: t["headings by is_heading"] += 1
    else:
        t["not headings"] += 1
        if has: t["not headings, with full text"] += 1
        else: t["not headings, no description"] += 1
    if has: t["with a description"] += 1
    if r["is_consent"]: t["is_consent"] += 1
    if leading_marker(r["title"]) is not None: t["with a leading marker"] += 1
    if h and meeting_class(r["clip"]) == "tuning":
        t["headings in tuning meetings"] += 1
        first = (r["title"] or "").split("\n")[0].strip()
        head_titles[y][re.sub(r"\d+", "#", first)[:70]] += 1
for y in sorted(tot):
    t = tot[y]
    print(y, " ".join(f"{k}={t[k]}" for k in t), f"| share of all items with full text={t['with a description']/t['items']*100:.1f}% | share of non-heading items with full text={t['not headings, with full text']/t['not headings']*100:.1f}%")
a = collections.Counter()
for t in tot.values(): a.update(t)
print("all", " ".join(f"{k}={a[k]}" for k in a), f"| share of all items with full text={a['with a description']/a['items']*100:.1f}% | share of non-heading items with full text={a['not headings, with full text']/a['not headings']*100:.1f}%")
cur.execute("SELECT pg_database_size(current_database()) AS db, pg_total_relation_size('agenda_items') AS items_total, pg_relation_size('agenda_items') AS items_heap, (SELECT sum(octet_length(description)) FROM agenda_items) AS desc_bytes, (SELECT sum(octet_length(title)) FROM agenda_items) AS title_bytes")
print(dict(cur.fetchone()))
with (OUT / "heading-titles-tuning.txt").open("w") as f:
    for y in sorted(head_titles):
        for title, n in head_titles[y].most_common():
            f.write(f"{y}\t{n}\t{title}\n")
print("wrote heading-titles-tuning.txt, unmatched-tuning-<year>.jsonl")
