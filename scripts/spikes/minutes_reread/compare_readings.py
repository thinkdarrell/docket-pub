"""Today's reading against the revised tally rule over saved minutes texts.

Research for the revision of plan birmingham-votes-end-at-their-own-tally on
2026-12-25. Read-only: it writes nothing to a database and asks the city for
nothing. Run from the worktree root as

    PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/compare_readings.py CACHE_DIR

Pairs each vote of today's reading with the vote of the revised rule at the same
Ayes label and counts which differ and why.
"""
import re, sys, glob, os, collections
from docket.analysis import minutes_parser as mp
AYES = re.compile(r"\bAyes?:", re.I); NAYS = re.compile(r"\bNays?:", re.I)
REST = re.compile(r"[ \t]*([^\n]*)(?:\n|\Z)")          # the rest of the label's own line
NEXT = re.compile(r"[ \t]*([^\n]+)(?:\n|\Z)")          # one following line
ABST = re.compile(r"[ \t]*Abstain(?:ing|ed)?:[ \t]*([^\n]*)(?:\n|\Z)", re.I)
NAME = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")
def only_names(s):
    toks = [t.rstrip(",.") for t in re.split(r"[,\s]+", s.strip()) if t]
    return bool(toks) and all(NAME.match(t) for t in toks)
def is_none(s): return s.strip().rstrip(".").lower() == "none"
def fixed(text):
    out, consumed = [], 0
    labels = list(AYES.finditer(text))
    for i, label in enumerate(labels):
        if label.start() < consumed: continue
        nays = NAYS.search(text, label.end())
        if nays is None: continue
        ayes_end = nays.start()
        between = [l for l in labels[i + 1:] if l.start() < nays.start()]
        if between:
            r = between[0]
            if len(between) == 1 and not text[r.end():nays.start()].strip(" \t") and only_names(text[label.end():r.start()]): ayes_end = r.start()
            else: continue
        rest = REST.match(text, nays.end()); nays_text = rest.group(1); end = rest.end(); how = 'same line'
        if not nays_text.strip():
            nxt = NEXT.match(text, end)
            if nxt and (is_none(nxt.group(1)) or only_names(nxt.group(1))): nays_text = nxt.group(1); end = nxt.end(); how = 'next line'
            else: how = 'blank'
        ab = ABST.match(text, end)
        if ab: end = ab.end()
        ayes = mp._parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
        nn = mp._parse_vote_names(nays_text.strip().rstrip(","))
        abst = mp._parse_vote_names((ab.group(1) if ab else "").strip().rstrip(","))
        if not ayes and not nn: continue
        out.append(dict(ts=label.start(), end=end, ayes=ayes, nays=nn, abst=abst, how=how))
        consumed = end
    return out
def first(text):
    out = []; seen = set()
    for pat, rb in ((mp._VOTE_BLOCK_RE, 'block'), (mp._AYES_NAYS_RE, 'bare')):
        for m in pat.finditer(text):
            if rb == 'bare' and any(abs(m.start() - p) < 50 for p in seen): continue
            seen.add(m.start())
            ayes = mp._parse_vote_names(m.group(1).strip().rstrip(",")); nn = mp._parse_vote_names(m.group(2).strip().rstrip(",")); ab = mp._parse_vote_names((m.group(3) or "").strip().rstrip(","))
            if not ayes and not nn: continue
            ts = AYES.search(text, m.start()).start()
            out.append(dict(ts=ts, end=m.end(), ayes=ayes, nays=nn, abst=ab, rb=rb, tallies=len(AYES.findall(text[m.start():m.end()]))))
    return out
d = sys.argv[1]; C = collections.Counter(); ex = collections.defaultdict(list)
for f in sorted(glob.glob(d + "/minutes-*.txt")):
    clip = os.path.basename(f)[8:-4]; text = open(f).read()
    F = first(text); N = {v['ts']: v for v in fixed(text)}; C['first reading'] += len(F); C['fixed rule'] += len(N); claimed = set()
    for v in F:
        n = N.get(v['ts'])
        if n is None: C['no longer read'] += 1; ex['gone'].append((clip, v['rb'], v['tallies'], len(v['ayes']))); continue
        claimed.add(v['ts'])
        same = (v['ayes'], v['nays'], v['abst']) == (n['ayes'], n['nays'], n['abst'])
        one = v['tallies'] == 1
        if same: C['names same'] += 1
        else:
            C['names differ'] += 1
            if one:
                C['  of one tally, names differ'] += 1
                if n['how'] == 'blank' and v['ayes'] == n['ayes'] and v['abst'] <= n['abst'] + v['abst']: C['    its Nays label stood alone and the next line was prose'] += 1; ex['blank'].append((clip, f"{len(v['ayes'])}-{len(v['nays'])}-{len(v['abst'])} -> {len(n['ayes'])}-{len(n['nays'])}-{len(n['abst'])}", v['nays'][:6]))
                else: C['    OTHER'] += 1; ex['other'].append((clip, v['rb'], v['ayes'], v['nays'], v['abst'], n))
            else: C['  merged (several tallies)'] += 1
    C['added'] += len(set(N) - claimed)
    C['fixed: nays on the next line'] += sum(1 for n in N.values() if n['how'] == 'next line')
    if len(set(N) - claimed) and not any((v['ayes'], v['nays']) != (N[v['ts']]['ayes'], N[v['ts']]['nays']) for v in F if v['ts'] in N): C['texts with added votes and no tally that differs'] += 1; ex['silent'].append((clip, len(set(N) - claimed)))
for k, v in C.items(): print(f"{k}={v}")
for k in ex:
    print("--", k, len(ex[k]))
    for e in ex[k][:14]: print("   ", str(e)[:330])
