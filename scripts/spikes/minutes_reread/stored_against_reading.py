"""Stored Birmingham minutes votes against today's reading of the same minutes.

Research for the revision of plan birmingham-votes-end-at-their-own-tally on
2026-12-25. Read-only: it writes nothing to a database and asks the city for
nothing. Run from the worktree root as

    PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/stored_against_reading.py CACHE_DIR

Needs DATABASE_URL (run it with PGOPTIONS='-c default_transaction_read_only=on').
For each cached meeting it finds each stored vote in today's reading by its text
and compares the counts and the member rows.
"""
import os, sys, glob, collections, psycopg2
from docket.analysis.minutes_parser import parse_minutes
norm = lambda t: " ".join((t or "").split())
d = sys.argv[1]
c = psycopg2.connect(os.environ['DATABASE_URL']); cur = c.cursor()
cur.execute("show transaction_read_only"); print("read_only", cur.fetchone()[0])
C = collections.Counter(); ex = collections.defaultdict(list)
for f in sorted(glob.glob(d + "/minutes-*.txt")):
    clip = os.path.basename(f)[8:-4]; text = open(f).read()
    res = parse_minutes(text)
    parsed = {}
    for i, v in enumerate(res.votes):
        mv = [(n, 'yea') for n in v.ayes] + [(n, 'nay') for n in v.nays] + [(n, 'abstain') for n in v.abstentions]
        if res.attendance:
            voted = set(v.ayes + v.nays + v.abstentions)
            mv += [(n, 'absent') for n in res.attendance[-1].absent if n not in voted]
        parsed.setdefault(norm(v.raw_text), []).append((v, mv))
    cur.execute("""select v.id, v.raw_text, v.yeas, v.nays, v.abstentions, v.created_at::date,
        (select array_agg(mv.member_name || '|' || mv.position) from member_votes mv where mv.vote_id=v.id)
        from votes v join meetings m on m.id=v.meeting_id join municipalities mu on mu.id=m.municipality_id
        where mu.slug='birmingham' and m.external_id=%s and v.source='minutes_text' and v.minutes_reader is null""", (clip,))
    rows = cur.fetchall()
    if not rows: C['clips with no stored votes'] += 1; continue
    C['clips'] += 1
    anymiss = False
    for vid, raw, y, n, a, created, mvs in rows:
        C['stored votes'] += 1
        hit = parsed.get(norm(raw))
        if not hit: C['NOT FOUND by text'] += 1; anymiss = True; ex['notfound'].append((clip, vid)); continue
        if len(hit) > 1: C['text shared by >1 parsed vote'] += 1
        v, mv = hit[0]
        if (y, n, a) != (len(v.ayes), len(v.nays), len(v.abstentions)): C['counts differ'] += 1; ex['counts'].append((clip, vid, (y,n,a), (len(v.ayes), len(v.nays), len(v.abstentions))))
        S = collections.Counter(tuple(x.split('|')) for x in (mvs or [])); P = collections.Counter(mv)
        if S == P: C['member rows equal (all positions)'] += 1
        else:
            Sx = collections.Counter({k: c_ for k, c_ in S.items() if k[1] != 'absent'}); Px = collections.Counter({k: c_ for k, c_ in P.items() if k[1] != 'absent'})
            if Sx == Px: C['differ only in absent rows'] += 1; ex['absent'].append((clip, vid, str(created), sorted(k[0] for k in (S - P)), sorted(k[0] for k in (P - S))))
            elif not (Sx - Px): C['stored voting rows are a subset (parse has extra names)'] += 1; ex['subset'].append((clip, vid, str(created), sorted(k[0] for k in (Px - Sx))[:8]))
            else: C['voting rows differ otherwise'] += 1; ex['other'].append((clip, vid, str(created), sorted((S - P).keys())[:6], sorted((P - S).keys())[:6]))
    C['clips with a vote not found'] += anymiss
for k, v in C.items(): print(f"{k}={v}")
for k in ex:
    print("--", k, len(ex[k]))
    for e in ex[k][:10]: print("   ", e)
import collections as cc
print("absent-diff by clip:", cc.Counter(e[0] for e in ex['absent']).most_common(8))
print("subset extras:", cc.Counter(n for e in ex['subset'] for n in e[3]).most_common(25))
