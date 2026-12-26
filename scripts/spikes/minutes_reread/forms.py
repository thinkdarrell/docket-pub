"""The revised tally rule, and today's reader, on the plan's built texts.

Research for the revision of plan birmingham-votes-end-at-their-own-tally on
2026-12-25. Read-only: it writes nothing to a database and asks the city for
nothing. Run from the worktree root as

    PYTHONPATH=src venv/bin/python scripts/spikes/minutes_reread/forms.py [CACHE_DIR]

With no argument it prints both readings of each built text; with a directory of
minutes-<clip>.txt files it prints how many votes the revised rule reads there.
"""
import re, sys, glob, os, collections
from docket.analysis import minutes_parser as mp
from docket.analysis.vote_resolution_extractor import own_number
AYES = re.compile(r"\bAyes?:", re.I)
NAYS = re.compile(r"\bNays?:", re.I)
PREAMBLE = re.compile(r"(?:the\s+vote\s+was\s+as\s+follows|upon\s+the\s+roll\s+being\s+called)[:\s]*\Z", re.I)
REST = re.compile(r"[ \t]*([^\n]*)(?:\n|\Z)")
NEXT_LINE = re.compile(r"[ \t]*([^\n]+)(?:\n|\Z)")
ABSTAIN = re.compile(r"[ \t]*Abstain(?:ing|ed)?:[ \t]*([^\n]*)(?:\n|\Z)", re.I)
NAME = re.compile(r"^[A-Z][A-Za-z'\u2019\u2018'-]+$")

def only_names(s):
    toks = [t.rstrip(",.") for t in re.split(r"[,\s]+", s.strip()) if t]
    return bool(toks) and all(NAME.match(t) for t in toks)

def is_none(s):
    return s.strip().rstrip(".").lower() == "none"

def new_votes(text):
    votes, consumed = [], 0
    labels = list(AYES.finditer(text))
    for i, label in enumerate(labels):
        if label.start() < consumed:
            continue
        nays = NAYS.search(text, label.end())
        if nays is None:
            continue
        ayes_end = nays.start()
        between = [l for l in labels[i + 1:] if l.start() < nays.start()]
        if between:
            r = between[0]
            if (len(between) == 1 and not text[r.end():nays.start()].strip()
                    and only_names(text[label.end():r.start()])):
                ayes_end = r.start()
            else:
                continue
        rest = REST.match(text, nays.end())
        nays_text, end = rest.group(1), rest.end()
        if not nays_text.strip():
            nxt = NEXT_LINE.match(text, end)
            if nxt and (is_none(nxt.group(1)) or only_names(nxt.group(1))):
                nays_text, end = nxt.group(1), nxt.end()
        abstain = ABSTAIN.match(text, end)
        if abstain:
            end = abstain.end()
        pre = PREAMBLE.search(text, max(0, label.start() - 300), label.start())
        start = pre.start() if pre else label.start()
        ayes = mp._parse_vote_names(text[label.end():ayes_end].strip().rstrip(","))
        nays_names = mp._parse_vote_names(nays_text.strip().rstrip(","))
        abst = mp._parse_vote_names((abstain.group(1) if abstain else "").strip().rstrip(","))
        if not ayes and not nays_names:
            continue
        result = "failed" if len(nays_names) > len(ayes) else "passed"
        votes.append(dict(ayes=ayes, nays=nays_names, abst=abst, result=result,
                          number=own_number(text[:label.end()]), ts=label.start(), start=start, end=end))
        consumed = end
    return votes

NINE = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales, Tyson"
EIGHT = "Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Tyson"
PRE = ("RESOLUTION NO. 1953-13\nBE IT RESOLVED that the application for a liquor license be and is NOT approved.\n"
       "The resolution was read by the City Clerk, whereupon Councilmember Hoyt moved its\n"
       "adoption, which motion was seconded by Councilmember Tyson, and upon the roll being\ncalled the vote was as follows:\n")
NEXT = ("RESOLUTION NO. 1954-13\nBE IT RESOLVED by the Council of the City of Birmingham that the claim be paid.\n"
        "The resolution was read by the City Clerk, whereupon Councilmember Scales moved its\n"
        "adoption, which motion was seconded by Councilmember Abbott, and upon the roll being\ncalled the vote was as follows:\n"
        f"Ayes: {NINE}\nNays: None\nThe President of the Council announced that the ayes had it.\n")
DECL = "The President declared the resolution adopted.\n"
F = collections.OrderedDict()
F['A'] = PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + NEXT
F['A1'] = PRE + f"Ayes: {NINE} Nays: None\n" + DECL + NEXT
F['B'] = PRE + f"Ayes:\nNays: {NINE}\n" + DECL + NEXT
F['C'] = PRE + f"Ayes: {NINE}\nAyes: Nays: None\n" + DECL + NEXT
F['D'] = PRE + f"Ayes: {NINE}\nNays: None\n" + DECL + NEXT
F['E'] = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy,\nParker, Rafferty\nNays: Tyson\nAbstained: Scales\n" + DECL + NEXT
F['F'] = PRE + f"Ayes: {NINE}\n" + DECL + NEXT
F['G'] = (PRE + f"Ayes: {NINE} Nays:\nNone\n" + DECL + PRE.replace("1953", "1952") + "Ayes: Abbott, Austin Nays:\nHoyt\n" + DECL + NEXT)
F['N'] = ("Councilmember Hoyt made a motion to close the nominations, which motion was seconded, and upon the roll being called the vote was as follows:\n"
          "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales Nays: None\n"
          "The roll was called on the appointment and the vote was as follows:\n"
          "Carly Miller: Abbott, Austin, Hoyt, Lundy, Parker\nDavid Russell: Rafferty, Roberson\nBernard Kincaid: Scales\n"
          "The President declared Carly Miller appointed.\n") + NEXT
F['H'] = PRE + f"Ayes: {NINE}\nNays:\n" + DECL + NEXT
F['I'] = PRE + f"Ayes: {EIGHT}\nNays:\nAbstained: Scales\n" + DECL + NEXT
F['J'] = PRE + f"Ayes: {NINE}\nNays: None\nAbstained:\n" + DECL + NEXT
F['K'] = NEXT.rstrip("\n").rsplit("\n", 1)[0]          # ends "Nays: None" with no line end
F['L'] = PRE + "Ayes: Abbott, Austin, Hoyt, Lundy, Parker, Rafferty, Roberson, Scales\nNays: Hoyt\n" + DECL + NEXT
F['M'] = PRE + f"Ayes: {NINE}\nAyes:\nNays: None\n" + DECL + NEXT
F['P'] = PRE + f"Ayes: {NINE}\nNays:\nOCT 8 2013 65\n" + DECL + NEXT
def show(v): return f"{len(v['ayes'])}-{len(v['nays'])}-{len(v['abst'])} {v['result']} {v['number']}"
if len(sys.argv) == 1:
    for k, t in F.items():
        old = mp.parse_minutes(t).votes
        print(f"== {k}\n  old: " + "; ".join(f"{len(v.ayes)}-{len(v.nays)}-{len(v.abstentions)} {v.result} {v.resolution_number}" + (f" nays={v.nays}" if 0 < len(v.nays) < 7 else "") + (f" abst={v.abstentions}" if v.abstentions else "") for v in old))
        print("  new: " + "; ".join(show(v) + (f" nays={v['nays']}" if 0 < len(v['nays']) < 7 else "") + (f" abst={v['abst']}" if v['abst'] else "") for v in new_votes(t)))
    print(repr(F['K'][-40:]))
else:
    tot = 0
    for f in sorted(glob.glob(sys.argv[1] + "/minutes-*.txt")): tot += len(new_votes(open(f).read()))
    print("votes over the saved minutes:", tot)
