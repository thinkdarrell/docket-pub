"""The unmatched rows of TUNING meetings only, sorted by cause. Reads $RUN/out/unmatched-tuning-<year>.jsonl (which
06-figures.py wrote for tuning meetings alone) and the cached agenda text of tuning clips. No database."""
import json, os, re, sys, collections
from pathlib import Path
from docket.services.pilot_snapshot import meeting_class
from docket.analysis.agenda_match import leading_marker, _normalised, _compare, HEAD_LENGTH
from docket.analysis.agenda_parser import parse_agenda
RUN = Path(os.environ.get("RUN", "/home/thinkdarrell/docket-pub-runs/vote-pilot")); OUT = RUN / "out"
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 10**9   # read only the first N of each outcome and year
show = int(sys.argv[2]) if len(sys.argv) > 2 else 3
_parsed = {}
def parsed(clip):
    assert meeting_class(clip) == "tuning"
    if clip not in _parsed:
        _parsed[clip] = parse_agenda((RUN / "agendas" / f"{clip}.txt").read_text())
    return _parsed[clip]
def norm(s): return _normalised(s or "")[0]
MOJI = re.compile("[\u00c2\u00c3]|\u00e2\u20ac")
def _bytes(part):
    out = bytearray()
    for ch in part:
        try: out += ch.encode("cp1252")
        except UnicodeEncodeError:
            if ord(ch) < 256: out.append(ord(ch))   # the five bytes Windows-1252 leaves undefined
            else: raise
    return bytes(out)
def demoji(t):
    out = []
    for part in re.split("(\\s+)", t):
        try: out.append(_bytes(part).decode("utf-8"))
        except (UnicodeEncodeError, UnicodeDecodeError): out.append(part)
    return "".join(out)
NOTE = re.compile(r"SHOULD\s+(READ|BE)|AMEND|CORRECTION|RECONSIDERATION", re.I)
OTHER_BODY = re.compile(r"^\s*Item \d+ - ")
def cause(u):
    t = u["stored_title"]; m = leading_marker(t)
    if u["pdf_title"] and MOJI.search(t):
        fixed = demoji(t); fm = leading_marker(fixed)
        if fixed != t and fm is not None and _compare(fixed, fm, u["pdf_title"])[0] == "matched_text":
            return "stored text mis-decoded (UTF-8 bytes read as Windows-1252); agrees with the PDF once decoded"
    after = t[m.end:]; n_after = norm(after)
    first_line = t.split("\n", 1)[0]
    add = re.search(r"ADDEND?UM", t[:120], re.I) is not None
    items = parsed(u["clip"])
    nums = [p.item_number for p in items]
    # is the stored text another item of the same agenda?
    elsewhere = None
    body = norm(t.split("\n", 1)[1]) if "\n" in t else ""
    probe = body or n_after
    if len(probe) >= 30:
        for p in items:
            pn = norm(p.title)
            if pn and (pn[:HEAD_LENGTH] in probe or probe[:HEAD_LENGTH] in pn) and p.item_number != m.number:
                elsewhere = p.item_number; break
    if u["outcome"] == "not_in_pdf":
        if add: return "addendum item, not in the agenda PDF"
        if elsewhere: return "the item's text is in the PDF under another number"
        try: beyond = int(m.number) > max(int(x) for x in nums)
        except ValueError: beyond = False
        if beyond: return "number above the PDF's last, no ADDENDUM word"
        return "number missing inside the PDF's range"
    if u["outcome"] == "text_differs":
        if elsewhere: return "the item's text is in the PDF under another number"
        if len(n_after) < 60 and "\n" not in t.strip(): return "marker and a clerk's note only, no item text"
        if add: return "addendum item whose number the PDF gives to another item"
        if u["differs_at"] is not None and "\n" in t and len(body) < 30: return "marker and a clerk's note only, no item text"
        if OTHER_BODY.search(first_line): return "another body's agenda on the same clip (Item N - ...)"
        if NOTE.search(t[:200]): return "the clerk's correction or amendment of the item's words"
        return "different words under the same number"
    if u["outcome"] == "tail_differs":
        s = norm(t); p = norm(u["pdf_title"])
        # how alike are the tails: count of differing positions over the shorter after alignment at head
        i = s.find(p[:HEAD_LENGTH]); a = s[i:]; k = min(len(a), len(p))
        diff = sum(1 for x, y in zip(a[:k], p[:k]) if x != y)
        first = next((j for j, (x, y) in enumerate(zip(a[:k], p[:k])) if x != y), k)
        rest_same = a[first+1:first+31] == p[first+1:first+31] or a[first:first+30] == p[first+1:first+31] or a[first+1:first+31] == p[first:first+30] or a[first+2:first+32]==p[first:first+30] or a[first:first+30]==p[first+2:first+32]
        if rest_same: return "one or two characters differ (a typing or spelling difference), the rest agrees"
        if NOTE.search(first_line): return "the clerk's correction or amendment of the item's words"
        return "same opening, then different words"
    return "?"
tot = collections.Counter(); ex = collections.defaultdict(list)
for y in (2022, 2016, 2010):
    seen = collections.Counter()
    for l in (OUT / f"unmatched-tuning-{y}.jsonl").open():
        u = json.loads(l); seen[u["outcome"]] += 1
        if seen[u["outcome"]] > FIRST: continue
        c = cause(u); tot[(y, u["outcome"], c)] += 1; ex[(y, u["outcome"], c)].append(u)
    print(y, "rows in tuning meetings by outcome:", dict(seen))
for k in sorted(tot, key=lambda k: (-k[0], k[1], -tot[k])):
    print(f"\n### {k[0]} {k[1]} | {k[2]} = {tot[k]}")
    for u in ex[k][:show]:
        print(f"  clip {u['clip']} {u['date']} item {u['id']} at={u['differs_at']}")
        print(f"    stored: {u['stored_title'][:200]!r}")
        if u["pdf_title"]: print(f"    pdf:    {u['pdf_title'][:130]!r}")
        if u["stored_near"]: print(f"    near:   {u['stored_near']!r} | {u['pdf_near']!r}")
