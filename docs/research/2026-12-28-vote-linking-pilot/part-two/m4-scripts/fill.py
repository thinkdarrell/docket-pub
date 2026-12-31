"""Fill the blind table from readings.py, with a quotation from the minutes for each row.
Reads the blind table and the cached minutes only."""
import csv, re, sys
from readings import READ
RUN = '/home/thinkdarrell/docket-pub-runs/vote-pilot'
BLIND = RUN + '/out2/reserve-sample-blind.tsv'
one = lambda s: ' '.join(s.split())
MANUAL = {
 29: 'The following ordinance was picked up from the table: RESOLUTION NO. 430-22',
 42: 'was called by the Presiding Officer and made a part of the Consent Agenda: RESOLUTION NO. 1517-16',
 65: 'the Presiding Officer declared the motion to give unanimous consent for adoption of said ordinance was NOT adopted.',
 71: 'be adopted on its first reading and upon the roll being called the votes were as follows for unanimous consent:',
 72: 'the Presiding Officer declared the motion to approve the application NOT adopted and the above resolution adopted.',
 89: 'Councilmember Hoyt made a motion to amend the resolution to strike a term not to exceed five (5) years and add “for a term of one year which motion was seconded by Councilmember Hoyt',
 90: 'a motion which motion was seconded by Councilmember Hoyt, that the ordinance be adopted as amended as follows: ORDINANCE NO. _1896-G__',
 91: 'the Presiding Officer declared the motion to approve the application NOT adopted and the above resolution adopted.',
 93: 'Councilmember Roberson made a motion to suspend the rules to allow for the speakers, which motion was seconded by Councilmember Parker and upon the roll being called the vote was as follows:',
 95: 'motion which motion was seconded by Councilmember Hoyt, that the ordinance be adopted as amended, and upon the roll being called the vote was as follows:',
 98: 'The following resolution was introduced by Councilmember Smitherman: RESOLUTION NO. 141-22',
 99: 'Councilmember Parker made a motion to amending the resolution to strike (up to three additional terms of one year each)”which motion was seconded by Councilmember Hoyt',
 100: 'Councilmember O’Quinn made a motion which was seconded by Councilmember Abbott and adopted to go into Executive Session and reconvene at the call of the Chair',
 101: 'Councilmember Williams made a motion which was seconded by Councilmember Smitherman and adopted to go into Executive Session and reconvene at the call of the Chair',
 102: 'be deferred to the regular meeting on Tuesday, February 9, 2010 at 9:30 o’clock a.m. and upon the roll being called, the vote was as follows:',
 103: 'Council President Austin made a motion to cut off debate which was second by Councilmember Lundy and upon the roll being called the vote was as follows:',
 104: 'Councilmember Parker made a motion to challenge the ruling of the chair which was second by Councilmember Roberson and upon the roll being called the vote was as follows:',
 105: 'Councilmember Parker made a motion which was seconded by Councilmember Scales and adopted to recess and upon the roll being called the vote was as follows:',
 107: 'declared the motion to approve the application NOT adopted and the above resolution adopted.',
}
STARTS = re.compile(r'The (?:resolution|ordinance) was read by|Whereupon Councilmember')
HEADER = re.compile(r'\n(?:[A-Z]{3,4} \d{1,2} \d{4}(?: \d+)?|\d+)\n')
def quote_for(n, text, off, role):
    if n in MANUAL: return MANUAL[n]
    if role == 'consent_block':
        end = text.find('\n', text.find('Nays', off))
        m = re.search(r'declared\s+said\s+resolutions\s+and\s+ordinances\s+adopted', text[end:end + 400])
        s = text.rfind('The vote was then', end, end + m.start())
        return one(text[s:end + m.end()])
    starts = [m.start() for m in STARTS.finditer(text, max(0, off - 700), off)]
    s = starts[-1]
    frag = text[s:off]
    cut = frag.find(', and upon the roll')
    if cut < 0: cut = frag.find(' and upon the roll')
    frag = frag[:cut] if cut > 0 else frag
    if HEADER.search(frag):  # a page header inside the motion: quote the declaration instead
        end = text.find('\n', text.find('Nays', off))
        m = re.search(r'The vote was then.*?adopted', text[end:end + 400], re.S)
        frag = m.group(0)
        assert not HEADER.search(frag), n
    q = one(frag)
    if len(q) > 200: q = q.split(', which motion was seconded')[0].split(' which motion was seconded')[0]
    assert len(q) <= 200, (n, len(q), q)
    return q
rows = list(csv.reader(open(BLIND, newline='', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
head = rows[0]; col = {c: i for i, c in enumerate(head)}
bad = 0
for r in rows[1:]:
    n = int(r[col['n']]); role, result, number, opens, unit, note = READ[n]
    text = open(f"{RUN}/minutes/minutes-{r[col['clip']]}.txt", encoding='utf-8').read()
    off = int(r[col['tally_offset']]); idx = int(r[col['index']])
    q = quote_for(n, text, off, role)
    if one(q) not in one(text) or len(q) > 200: bad += 1; print('QUOTE NOT IN MINUTES', n, len(q), q)
    earlier = dict(e.split('@') for e in r[col['earlier_tallies']].split())
    if unit not in ('own', 'none'):
        assert unit in earlier, (n, unit)
    if number:
        lo = int(list(earlier.values())[-1]) if earlier else 0
        if not re.search(r'NO\.\s*_?' + re.escape(number), text[lo:off + 300]): print('NUMBER NOT IN SPAN', n, number)
    assert '\t' not in q and '\t' not in note
    for k, v in (('role', role), ('result', result), ('number', number), ('opens', opens), ('unit', unit), ('quote', q), ('note', note)):
        r[col[k]] = v
    if '-v' in sys.argv: print(n, role, result, number or '-', opens, unit, '|', q)
print('rows', len(rows) - 1, 'quotes not matched', bad)
if '--write' in sys.argv and not bad:
    with open(BLIND, 'w', newline='', encoding='utf-8') as f:
        for r in rows: f.write('\t'.join(r) + '\n')
    print('wrote', BLIND)
