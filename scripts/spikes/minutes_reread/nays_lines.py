"""What stands after each Nays label in saved minutes texts.

Research for the revision of plan birmingham-votes-end-at-their-own-tally on
2026-12-25. Read-only: it writes nothing to a database and asks the city for
nothing. Run from the worktree root as

    PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/nays_lines.py CACHE_DIR

Uses the plan's first prototype (white space skipped across line ends) and counts
the votes whose Nays label stood alone on its line, and what the next line was.
"""
import re, sys, glob, os, collections
from docket.analysis import minutes_parser as mp
AYES = re.compile(r"\bAyes?:", re.I); NAYS = re.compile(r"\bNays?:", re.I)
PREAMBLE = re.compile(r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)[:\s]*\Z", re.I)
LINE = re.compile(r"\s*([^\n]+)\n"); ABSTAIN = re.compile(r"\s*Abstain(?:ing|ed)?:\s*([^\n]+)\n", re.I)
NAME = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")
def only_names(s):
    toks = [t.rstrip(",.") for t in re.split(r"[,\s]+", s.strip()) if t]
    return bool(toks) and all(NAME.match(t) for t in toks)
def new_votes(text):
    votes, consumed = [], 0
    labels = list(AYES.finditer(text))
    for i, label in enumerate(labels):
        if label.start() < consumed: continue
        nays = NAYS.search(text, label.end())
        if nays is None: continue
        ayes_end = nays.start()
        between = [l for l in labels[i + 1:] if l.start() < nays.start()]
        if between:
            r = between[0]
            if (len(between) == 1 and not text[r.end():nays.start()].strip(" \t") and only_names(text[label.end():r.start()])):
                ayes_end = r.start()
            else: continue
        line = LINE.match(text, nays.end())
        if line is None:
            votes.append(dict(kind='EOF', tally_start=label.start())); continue
        end = line.end()
        abstain = ABSTAIN.match(text, end)
        if abstain: end = abstain.end()
        ayes = mp._parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
        nn = mp._parse_vote_names(line.group(1).strip().rstrip(","))
        ab = mp._parse_vote_names((abstain.group(1) if abstain else "").strip().rstrip(","))
        if not ayes and not nn: continue
        same_line = text[nays.end():text.find("\n", nays.end())]
        nxt_start = end; nxt = text[nxt_start:text.find("\n", nxt_start)] if text.find("\n", nxt_start) >= 0 else text[nxt_start:]
        votes.append(dict(kind='v', tally_start=label.start(), end=end, ayes=ayes, nays=nn, abst=ab,
            nays_same_line=same_line, nays_text=line.group(1), abst_text=(abstain.group(0) if abstain else None), next_line=nxt,
            ayes_text=text[label.end():ayes_end]))
        consumed = end
    return votes
d = sys.argv[1]; C = collections.Counter(); ex = collections.defaultdict(list)
members = collections.Counter()
allv = {}
for f in sorted(glob.glob(d + "/minutes-*.txt")):
    clip = os.path.basename(f)[8:-4]; text = open(f).read()
    C['texts'] += 1; C['ends_with_newline'] += text.endswith("\n")
    vs = new_votes(text); allv[clip] = vs
    for v in vs:
        if v['kind'] == 'EOF': C['EOF nays line no newline'] += 1; ex['eof'].append(clip); continue
        C['votes'] += 1
        for n in v['ayes'] + v['nays'] + v['abst']: members[n] += 1
        blank = not v['nays_same_line'].strip()
        if blank:
            C['nays label blank on its line'] += 1
            t = v['nays_text'].strip()
            if t.lower() == 'none': C['  blank -> next line None'] += 1
            elif only_names(t): C['  blank -> next line only names'] += 1; ex['blank_names'].append((clip, t[:80]))
            else: C['  blank -> next line OTHER'] += 1; ex['blank_other'].append((clip, t[:110], v['nays']))
        # wrapped nays: nays line ends with comma, or next line only names (short)
        if v['nays_text'].rstrip().endswith(','): C['nays line ends with comma'] += 1; ex['nays_comma'].append((clip, v['nays_text'][-60:], v['next_line'][:60]))
        if v['abst_text'] is None and only_names(v['next_line']) and v['next_line'].strip().lower() != 'none' and len(v['next_line']) < 80:
            C['line after nays line is only names (no abstain)'] += 1; ex['next_names'].append((clip, v['nays_text'][-50:], v['next_line'][:70]))
        if v['abst_text'] is not None:
            C['abstain lines'] += 1
            m = re.match(r"\s*Abstain(?:ing|ed)?:([^\n]*)\n", v['abst_text'], re.I)
            if m is None or not m.group(1).strip(): C['  abstain label blank on its line'] += 1; ex['abst_blank'].append((clip, v['abst_text'][:100]))
            if v['abst_text'].rstrip().endswith(','): C['  abstain line ends with comma'] += 1
for k, v in C.items(): print(f"{k}={v}")
for k in ex:
    print("--", k, len(ex[k]))
    for e in ex[k][:12]: print("   ", e)
# non-member tokens: rare names
print("names seen:", len(members)); print("rare (<=3):", sorted((n, c) for n, c in members.items() if c <= 3))
