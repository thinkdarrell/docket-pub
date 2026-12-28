"""M6 working view: for each sampled vote, the minutes' own words around it,
without any value the reader gave (no role, result, number, opens, unit).
Offsets (span_start, end) are the reader's; the words are the minutes'."""
import csv, json, re, sys
RUN = '/home/thinkdarrell/docket-pub-runs/vote-pilot'
rows = list(csv.DictReader(open(f'{RUN}/out/passage-sample.tsv'), delimiter='\t'))
L = {}
for l in open(f'{RUN}/out/passages-tuning.jsonl'):
    d = json.loads(l); L[d['vote_id']] = d
STRUCT = re.compile(r'^\s*(RESOLUTION NO|ORDINANCE NO|The following|Whereupon|Councilmember|Council President|An Ordinance|A Resolution|“A)|made a (substitute )?motion|moved|Ayes:|Nays:|Presiding\s+Officer|declared (the|said|that)|unanimous consent')
HEAD = re.compile(r'^\s*(RESOLUTION NO|ORDINANCE NO)')
lo, hi = int(sys.argv[1]), int(sys.argv[2])
for r in rows:
    n = int(r['n'])
    if not lo <= n <= hi: continue
    d = L[int(r['vote_id'])]
    t = open(f"{RUN}/minutes/minutes-{r['clip']}.txt").read()
    s, e = d['span_start'], d['end']
    assert t[e:e+5] == 'Ayes:', (n, t[e:e+20])
    print(f"=== {n}. vote {r['vote_id']} clip {r['clip']} {r['meeting_date']} [{r['stratum']}] span {s}-{e} ({e-s} chars)")
    print('--- before the span:'); print(t[max(0, s-220):s].strip())
    span = t[s:e]
    print('--- span:')
    if len(span) <= 1000:
        print(span.strip())
    else:
        print(span[:380].strip()); print('  [... structural lines of the middle:]')
        mid = span[380:-480].split('\n')
        st = [x for x in mid if STRUCT.search(x)]
        heads = [x for x in st if HEAD.search(x)]; other = [x for x in st if not HEAD.search(x)]
        if len(st) > 30:
            print(f'  ({len(heads)} heading lines; first 5, last 5:)')
            for x in heads[:5] + ['  ...'] + heads[-5:]: print('  | ' + x.strip()[:110])
            print(f'  ({len(other)} other structural lines; first 8, last 8:)')
            for x in (other[:8] + ['  ...'] + other[-8:]) if len(other) > 16 else other: print('  | ' + x.strip()[:140])
        else:
            for x in st: print('  | ' + x.strip()[:140])
        print('  [...]'); print(span[-480:].strip())
    print('--- tally and after:'); print(t[e:e+520].strip()); print()
