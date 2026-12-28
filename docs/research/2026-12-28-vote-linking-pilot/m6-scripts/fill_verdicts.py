"""M6: fill proposed, wrong_fields and quote of passage-sample.tsv from the
session's own readings (out/m6-own-readings.tsv) and its rulings below, and
check every quotation against the minutes of its row's clip, white space single."""
import csv, re, sys
RUN = '/home/thinkdarrell/docket-pub-runs/vote-pilot'
WRONG = {  # n: (wrong fields, quotation, why)
 16: ('role,unit', None, 'the motion is to go into Executive Session; the declaration is the clerk\'s form "said resolution adopted"; the unit named, vote 9580, is Resolution 859-10'),
 19: ('opens_document,unit', 'that “An Ordinance “TO FURTHER AMEND THE GENERAL FUND BUDGET” for the fiscal year ending June 30, 2010, by appropriating $234,000.00 to Municipal Court', 'the ordinance referred is named in the motion itself and nowhere before; the unit named, vote 9572, is Resolution 904-10'),
 20: ('number', 'ORDINANCE NO. 10-93_', 'the heading prints 10-93 with a trailing underscore and no number was read'),
 45: ('role,unit', 'adopted to reconsider Item No. 39 “A Ordinance authorizing the Council President to sign the contract of Masters Solutions LLC', 'a motion to reconsider, declared "the motion to be reconsider adopted", read as procedural with no unit; the item was voted on earlier in the meeting (vote 5798)'),
 51: ('number,opens_document,unit', 'The following Resolution was introduced by Councilmember Abbott: Case No. SUB 2016-00024 RESOLUTION NO. 1204-16', 'the introduction is printed with a capital R and was not seen; the unit named, vote 5499, is Ordinance 16-129'),
 57: ('role', None, 'the motion is that said resolution be adopted; the minutes print "the Presiding Officer declared" with no object, and the role was left unknown'),
 60: ('role', None, 'the motion is to amend the ordinance; the declaration is "the ordinance NOT adopted" and the next motion is to adopt the same ordinance'),
 93: ('opens_document,unit', 'that, “A Resolution relative to the application of Angel Community Development Corporation for an Annual Bingo Permit', 'the resolution deferred is named in the motion itself and nowhere before; the unit named, vote 9720, is Resolution 148-10'),
 96: ('opens_document,unit', 'Councilmember Abbott made a motion that unanimous consent be granted to consider a resolution relative to the Highway 280 Overpass Project', 'the resolution is named in the motion alone; the unit named, vote 9681, is Resolution 296-10'),
 102: ('role', None, 'declared "the original motion to approve the ordinance adopted"; the role was left unknown'),
 103: ('role', None, 'declared "the original motion to approve the ordinance adopted"; the role was left unknown'),
 105: ('role', None, 'declared "the original motion to approve the ordinance adopted"; the role was left unknown'),
 111: ('role', None, 'a motion to refer, declared "the motion not adopted"; the role was left unknown'),
 112: ('role', None, 'a motion to defer, declared "the motion not adopted"; the role was left unknown'),
 113: ('role', None, 'a motion to adopt the ordinance, declared "the motion adopted"; the role was left unknown'),
 115: ('unit', None, 'the ordinance is Item No. 39 (Masters Solutions), reconsidered by the vote before; the unit named, vote 5799, is Resolution 308-16'),
 117: ('number,opens_document,unit', 'adopted to override the Mayor’s Veto of Resolution No. 1515-16.', 'the vote is on the veto of Resolution No. 1515-16, which the passage prints; read as procedural with no number and no unit'),
}
own = {int(r['n']): r for r in csv.DictReader(open(f'{RUN}/out/m6-own-readings.tsv'), delimiter='\t')}
src = f'{RUN}/out/passage-sample.tsv'
rows = list(csv.reader(open(src), delimiter='\t'))
head = rows[0]; P, W, Q = head.index('proposed'), head.index('wrong_fields'), head.index('quote')
one = lambda s: re.sub(r'\s+', ' ', s).strip()
bad = 0; notes = []
for r in rows[1:]:
    n = int(r[0]); o = own[n]
    if n in WRONG:
        f, q, why = WRONG[n]; r[P], r[W], r[Q] = 'wrong', f, q or o['quote']; notes.append((n, why))
    else:
        r[P], r[W], r[Q] = 'right', '', o['quote']
        if o['note']: notes.append((n, o['note']))
    text = one(open(f"{RUN}/minutes/minutes-{r[head.index('clip')]}.txt").read())
    if one(r[Q]) not in text or len(r[Q]) > 200 or '\t' in r[Q]:
        bad += 1; print('QUOTE NOT FOUND', n, repr(r[Q]))
print(f'rows={len(rows)-1} quotations matched={len(rows)-1-bad} not matched={bad}')
if bad == 0 and len(sys.argv) > 1 and sys.argv[1] == '--write':
    with open(src, 'w', newline='') as f: csv.writer(f, delimiter='\t', lineterminator='\n', quoting=csv.QUOTE_NONE, quotechar=None, escapechar=None).writerows(rows)
    with open(f'{RUN}/out/m6-notes.tsv', 'w') as f:
        for n, why in notes: f.write(f'{n}\t{why}\n')
    print('written')
