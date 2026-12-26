"""Stored context repeated in a vote's text, and meetings that share vote texts.

Research for the revision of plan birmingham-votes-end-at-their-own-tally on
2026-12-25. Read-only: it writes nothing to a database and asks the city for
nothing. Run from the worktree root as

    PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/stored_context_and_twins.py 

Needs DATABASE_URL (run it with PGOPTIONS='-c default_transaction_read_only=on').
"""
import os, re, collections, psycopg2
TALLY = re.compile(r"\bAyes?:", re.I)
c = psycopg2.connect(os.environ['DATABASE_URL']); cur = c.cursor()
cur.execute("show transaction_read_only"); print("read_only", cur.fetchone()[0])
cur.execute("""select v.id, v.meeting_id, m.external_id, m.meeting_date, v.raw_text, v.match_context, v.external_id
  from votes v join meetings m on m.id=v.meeting_id join municipalities mu on mu.id=m.municipality_id
  where mu.slug='birmingham' and v.source='minutes_text' and v.minutes_reader is null""")
rows = cur.fetchall(); C = collections.Counter(); ex = collections.defaultdict(list)
bytext = collections.defaultdict(set); textlen = {}
for vid, mid, clip, d, raw, ctx, ext in rows:
    C['votes'] += 1
    if not raw: C['raw_text NULL or empty'] += 1; continue
    if not ctx: C['match_context NULL or empty'] += 1; continue
    bytext[raw].add((mid, clip, str(d))); textlen[raw] = len(raw)
    n = raw.count(ctx)
    if n == 0: C['context not in text'] += 1; continue
    if n > 1:
        C['context occurs more than once'] += 1
        first = raw.find(ctx) + len(ctx); last = raw.rfind(ctx) + len(ctx)
        # last occurrence ending within the pre window
        ends = [m.start() + len(ctx) for m in re.finditer(re.escape(ctx), raw)]
        inwin = [e for e in ends if e <= 1500 + 5]
        pick = max(inwin) if inwin else min(ends)
        t = lambda e: next((m.start() for m in TALLY.finditer(raw) if m.start() >= e), None)
        if t(last) != t(pick): C['  last occurrence gives a different tally than the one in the window'] += 1; ex['diff'].append((vid, clip, ends, len(raw)))
        if t(first) != t(pick): C['  first occurrence gives a different tally than the one in the window'] += 1; ex['firstdiff'].append((vid, clip, ends, len(raw)))
    e = raw.rfind(ctx) + len(ctx)
    if e > 1505: C['last occurrence ends past 1505'] += 1
    if not re.match(r"^\d+-vote-\d+$", ext or ""): C['external_id not <clip>-vote-<n>'] += 1; ex['ext'].append((vid, ext))
for k, v in C.items(): print(f"{k}={v}")
for k in ex:
    print("--", k, len(ex[k]))
    for e in ex[k][:12]: print("   ", e)
shared = {t: ms for t, ms in bytext.items() if len(ms) > 1}
pairs = collections.Counter(); minlen = {}
for t, ms in shared.items():
    key = tuple(sorted(ms)); pairs[key] += 1; minlen[key] = min(minlen.get(key, 10**9), len(t))
print("texts shared across meetings:", len(shared))
permeeting = collections.Counter(mid for *_ , in [()] )
cur.execute("""select m.id, count(*) from votes v join meetings m on m.id=v.meeting_id join municipalities mu on mu.id=m.municipality_id where mu.slug='birmingham' and v.source='minutes_text' and v.minutes_reader is null group by 1""")
tot = dict(cur.fetchall())
for key, n in pairs.most_common(20): print("   ", [(clip, d, tot[mid]) for mid, clip, d in key], "shared votes", n, "shortest shared text", minlen[key])
