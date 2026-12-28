"""A blind view of the reserve sample: the minutes' words around each sampled tally.
Reads only the blind table and the cached minutes; nothing of the reader's."""
import csv, re, sys
RUN = '/home/thinkdarrell/docket-pub-runs/vote-pilot'
KEY = re.compile(r'RESOLUTION NO|ORDINANCE NO|Resolution No|Ordinance No|introduced|motion|moved|Ayes|Nays|declared|defer|substitut|reconsider|consent|Executive|veto|suspend|withdraw|called by the Presiding|as amended|to amend|Whereupon', re.I)
rows = list(csv.DictReader(open(RUN + '/out2/reserve-sample-blind.tsv', newline='', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
lo, hi = int(sys.argv[1]), int(sys.argv[2])
for r in rows:
    n = int(r['n'])
    if not lo <= n <= hi: continue
    text = open(f"{RUN}/minutes/minutes-{r['clip']}.txt", encoding='utf-8').read()
    off = int(r['tally_offset'])
    earlier = [e.split('@') for e in r['earlier_tallies'].split()]
    prev = int(earlier[-1][1]) if earlier else None
    print(f"=== {n}. vote {r['vote_id']} clip {r['clip']} {r['meeting_date']} stored {r['stored_tally']} index {r['index']} @{off} prev {'%s@%s' % tuple(earlier[-1]) if earlier else 'none'}" + (f" prev2 {earlier[-2][0]}@{earlier[-2][1]}" if len(earlier) > 1 else ''))
    near = max(0, off - 430)
    start = max(0, (prev - 350) if prev is not None else off - 6000)
    if start < near:
        mid = text[start:near]
        lines = [l for l in mid.split('\n') if KEY.search(l)]
        if len(lines) > 36:
            lines = lines[:18] + [f'   ... ({len(lines) - 36} key lines left out) ...'] + lines[-18:]
        print(f"--- key lines of {start}..{near} ({near - start} chars):")
        for l in lines: print('  | ' + l.strip()[:150])
    print('--- before:')
    print(text[near:off])
    end = text.find('\n', text.find('Nays', off))
    print('--- tally: ' + ' / '.join(text[off:end].split('\n')))
    print('--- after:')
    print(text[end:end + 300].strip())
    print()
