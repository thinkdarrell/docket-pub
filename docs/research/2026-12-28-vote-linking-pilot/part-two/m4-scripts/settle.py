"""Settle the rows compare-sample marked `differs`, fill `quote` on every row, write the keyed file and the
operator's sheet, and check every quotation against the cached minutes. Run after compare-sample; a second run writes the same bytes.
The verdicts are the M4 session's proposals; the operator's two columns are left empty."""
import csv, collections, os, sys
RUN = '/home/thinkdarrell/docket-pub-runs/vote-pilot'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)  # part-two/
one = lambda s: ' '.join(s.split())
def table(path):
    rows = list(csv.reader(open(path, newline='', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    return rows[0], [dict(zip(rows[0], r)) for r in rows[1:]]
bhead, blind = table(OUT + '/reserve-sample-blind.tsv')            # the committed blind readings, never altered
khead, keyed = table(RUN + '/out2/reserve-sample.tsv')              # as compare-sample left it
assert [(b['n'], b['vote_id']) for b in blind] == [(k['n'], k['vote_id']) for k in keyed]
# n: (proposed, wrong_fields, what the minutes say, what the reader said, the kind or the note)
SETTLED = {
 '71': ('wrong', 'role',
        'unanimous_consent, failed: one roll call, "for unanimous consent", 5 ayes and 4 nays, the ordinance held over to the next meeting for want of unanimous consent',
        'adoption, failed',
        'a single roll call for unanimous consent on a motion worded "be adopted on its first reading", read as the vote on the ordinance. The motion\'s own words are of adoption, so the operator may hold the reader right; the session proposes wrong because the clerk names the roll "for unanimous consent", five of nine voted aye, and the ordinance was held over, not voted down'),
 '90': ('wrong', 'number',
        'the ordinance is No. 1896-G, printed in the vote\'s own passage as ORDINANCE NO. _1896-G__',
        'no number (role, result, opens and unit as the minutes have them)',
        'a heading whose number is printed between underscores is not read'),
 '103': ('wrong', 'role,unit',
         'procedural, no unit: a motion to cut off debate',
         'role unknown, with the unit of vote 5464 (index 5, in whose passage Resolution No. 1446-16 is introduced)',
         'a floor-management motion in words the reader does not know: the role is left unknown and, not being procedural, the vote keeps the unit of the matter under debate'),
 '104': ('wrong', 'role,unit',
         'procedural, no unit: a motion to challenge the ruling of the chair',
         'role unknown, with the unit of vote 5464 (index 5, in whose passage Resolution No. 1446-16 is introduced)',
         'a floor-management motion in words the reader does not know: the role is left unknown and, not being procedural, the vote keeps the unit of the matter under debate'),
 '105': ('right', '',
         'procedural, passed, no unit; the motion to recess opens no document and has no number',
         'procedural, passed, no number, opens nothing, no unit',
         'the session\'s own blind reading was the slip: it gave opens yes and the number 795-16 because RESOLUTION NO. 795-16 (the election of the President and President Pro Tempore) is printed between the head of the minutes and this tally. That resolution\'s business, two roll calls by name, was declared finished before the motion to recess was made, and the motion introduces nothing. The reader is right'),
}
# Quotations given in the sheet and the README besides the rows' own, each checked against its clip.
EXTRA = [
 ('990', 'be adopted on its first reading and upon the roll being called the votes were as follows for unanimous consent:'),
 ('990', 'the ordinance not adopted and held over to the regular meeting on Tuesday, August 16, 2016 at'),
 ('990', '9:30 o’clock a.m. due to not receiving unanimous consent for immediate consideration on its first reading.'),
 ('990', 'THE FOLLOWING MATTER(S) WERE HELD OVER:'),
 ('493', 'that the ordinance be adopted as amended as follows: ORDINANCE NO. _1896-G__'),
 ('493', 'declared the ordinance adopted.'),
 ('989', 'Council President Austin made a motion to cut off debate which was second by Councilmember Lundy'),
 ('989', 'Councilmember Parker made a motion to challenge the ruling of the chair which was second by Councilmember Roberson'),
 ('989', 'the Presiding Officer declared the motion NOT adopted.'),
 ('989', 'Whereupon the presiding officer called for the vote on the original motion to adopt the resolution'),
 ('989', 'Councilmember Roberson made a motion to suspend the rules to allow for the speakers'),
 ('989', 'The following resolution was introduced by Councilmember Parker: RESOLUTION NO. 1446-16'),
 ('956', 'RESOLUTION NO. 795-16 BE IT RESOLVED that the City Council of the City of Birmingham held an election for the positions of President and President Pro Tempore'),
 ('956', 'adopted to recess and upon the roll being called the vote was as follows:'),
 ('956', 'the Presiding Officer declared the motion to go into recess adopted.'),
 ('951', 'the Presiding Officer declared the motion to give unanimous consent for adoption of said ordinance was NOT adopted.'),
 ('951', 'Ayes: Abbott, Rafferty Nays: Hoyt, Lundy, Parker, Scales, Tyson, Austin'),
 ('951', 'to adopt the resolution as amended as follows: RESOLUTION NO. 515-16'),
 ('951', 'to adopt the resolution as amended as follows: RESOLUTION NO. 570-16'),
 ('1558', 'The following resolution was picked up from the table: A Resolution authorizing the expenditure of $92,374.87'),
 ('1558', 'adopted to go into Executive Session and reconvene at the call of the Chair'),
 ('1520', 'The following ordinance was introduced by Councilmember Williams: ORDINANCE NO. 22-9'),
 ('1520', 'The following resolution was introduced by Councilmember Smitherman: RESOLUTION NO. 141-22'),
 ('446', 'be deferred to the regular meeting on Tuesday, February 9, 2010 at 9:30 o’clock a.m. and upon the roll being called, the vote was as follows:'),
 ('446', 'declared the motion to defer the resolution adopted.'),
 ('1531', 'The following ordinance was picked up from the table: RESOLUTION NO. 430-22'),
 ('1002', 'declared said resolution adopted. The following ordinance was introduced by Councilmember Roberson:'),
 ('1530', 'the motion to approve the application NOT adopted and the above resolution adopted.'),
 ('456', 'declared the motion to approve the application NOT adopted and the above resolution adopted.'),
]
minutes = {}
def text_of(clip):
    if clip not in minutes: minutes[clip] = one(open(f'{RUN}/minutes/minutes-{clip}.txt', encoding='utf-8').read())
    return minutes[clip]
matched = unmatched = 0
for b, k in zip(blind, keyed):
    n = k['n']
    assert k['operator'] == '' and k['operator_note'] == ''
    if n in SETTLED:  # the five rows compare-sample marked `differs`; a second run finds them settled already
        assert k['proposed'] in ('differs', SETTLED[n][0]), n
        k['proposed'], k['wrong_fields'] = SETTLED[n][0], SETTLED[n][1]
    else:
        assert k['proposed'] == 'right' and k['wrong_fields'] == '', n
    k['quote'] = b['quote']
    ok = one(k['quote']) in text_of(k['clip']) and 0 < len(k['quote']) <= 200
    matched += ok; unmatched += not ok
    if not ok: print('NOT IN MINUTES', n, k['quote'])
ex = sum(one(q) in text_of(c) for c, q in EXTRA)
for c, q in EXTRA:
    if one(q) not in text_of(c): print('EXTRA NOT IN MINUTES', c, q)
print(f'rows={len(keyed)} quotations matched={matched} not matched={unmatched}')
print(f'other quotations given in the sheet and the README={len(EXTRA)} matched={ex} not matched={len(EXTRA) - ex}')
if unmatched or ex != len(EXTRA): sys.exit(1)
for path in (RUN + '/out2/reserve-sample.tsv', OUT + '/reserve-sample.tsv'):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        f.write('\t'.join(khead) + '\n')
        for k in keyed: f.write('\t'.join(k[c] for c in khead) + '\n')
# ---- the counts
by = collections.Counter((k['stratum'], k['proposed']) for k in keyed)
for st in ('2010', '2016', '2022', 'rare'):
    print(f"stratum {st}: rows={sum(v for (s, _), v in by.items() if s == st)} right={by[(st, 'right')]} wrong={by[(st, 'wrong')]} cannot tell={by[(st, 'cannot tell')]}")
year = [k for k in keyed if k['stratum'] != 'rare']; rare = [k for k in keyed if k['stratum'] == 'rare']
print(f"the year stratum: right={sum(k['proposed'] == 'right' for k in year)} of {len(year)}; rare: right={sum(k['proposed'] == 'right' for k in rare)} of {len(rare)}")
fields = collections.Counter(f for k in keyed if k['proposed'] == 'wrong' for f in k['wrong_fields'].split(','))
print('by field over the wrong rows:', ' '.join(f'{f}={fields[f]}' for f in ('role', 'declared_result', 'number', 'opens_document', 'unit')))
for name, part in (('the year stratum', year), ('rare', rare)):
    c = collections.Counter(k['role'] for k in part)
    print(f'roles the reader gave, {name}:', ' '.join(f'{r}={v}' for r, v in sorted(c.items(), key=lambda x: -x[1])))
# ---- the sheet
L = []
L.append('# The reader\'s second sample, with the proposed verdicts: 107 votes of reserve meetings\n')
L.append('This is the sheet for the operator\'s ruling on the passage reader\'s second measurement (plan `birmingham-vote-linking-pilot-rematch`, M4). It goes with `reserve-sample.tsv` (one row for each vote, the reader\'s values, a proposed verdict, a quotation from the minutes; the columns `operator` and `operator_note` are empty and are the operator\'s) and with `reserve-sample-blind.md`, which prints for each row, under the same number, the minutes\' own words around the vote\'s tally, and `reserve-sample-blind.tsv`, the reading the M4 session made of every row before it saw any value of the reader.\n')
L.append('**Every verdict here is a proposal of the M4 session, not a ruling.** A row is right when the role, the declared result, the number or its absence, whether the vote opens a document, and the unit are each what the minutes say. To rule: write `right` or `wrong` in the `operator` column of every row, or rule in words (for instance "the proposals stand except row 71, which is right").\n')
L.append('## The figures, two ways\n')
L.append('| Stratum | Rows | Proposed right | Proposed wrong | Cannot tell |\n|---|---|---|---|---|')
for st in ('2010', '2016', '2022'):
    L.append(f"| {st} | 30 | {by[(st, 'right')]} | {by[(st, 'wrong')]} | {by[(st, 'cannot tell')]} |")
yr = sum(k['proposed'] == 'right' for k in year); rr = sum(k['proposed'] == 'right' for k in rare)
L.append(f"| The three years (the gate) | 90 | {yr} | {90 - yr} | 0 |")
L.append(f"| rare (reported, does not gate) | 17 | {rr} | {17 - rr} | 0 |")
L.append(f"| All | 107 | {yr + rr} | {107 - yr - rr} | 0 |\n")
L.append(f'The gate is at least 86 of the 90 rows of the three years right by the operator\'s column. On these proposals it is {yr} of 90.\n')
cy = collections.Counter(k['role'] for k in year)
L.append('Read beside it what the 90 are. By the chance of the draw none of the 17 rare votes of the reserve meetings fell among them: the reader gives the 90 the roles ' + ', '.join(f'`{r}` {v}' for r, v in sorted(cy.items(), key=lambda x: -x[1])) + ', and no motion to amend, defer, reconsider or of floor management, which are the kinds every miss of the first measurement was in. The 17 rare rows are where those kinds are, and on these proposals ' + f'{rr} of the 17 are right and {17 - rr} wrong.\n')
L.append('## Rows proposed wrong\n')
for k in keyed:
    if k['proposed'] != 'wrong': continue
    s = SETTLED[k['n']]
    L.append(f"### Row {k['n']} ({k['stratum']}), vote {k['vote_id']}, clip {k['clip']}, {k['meeting_date']}: `{k['wrong_fields']}`\n")
    L.append(f"- The minutes say: {s[2]}.\n- The reader said: {s[3]}.\n- The kind: {s[4]}.\n- From the minutes: `{k['quote']}`\n")
L.append('The minutes\' words for row 71: under `THE FOLLOWING MATTER(S) WERE HELD OVER:`, a motion that a named ordinance `be adopted on its first reading and upon the roll being called the votes were as follows for unanimous consent:`, five ayes and four nays, and the presiding officer declared `the ordinance not adopted and held over to the regular meeting on Tuesday, August 16, 2016 at` `9:30 o’clock a.m. due to not receiving unanimous consent for immediate consideration on its first reading.` A page that showed the vote as read would say the ordinance failed 5 to 4.\n')
L.append('For rows 103 and 104: Resolution No. 1446-16 was introduced and moved, then came three roll calls on how the debate was run: `Councilmember Roberson made a motion to suspend the rules to allow for the speakers` (row 93, which the reader has as `procedural` with no unit), `Council President Austin made a motion to cut off debate which was second by Councilmember Lundy` (row 103) and `Councilmember Parker made a motion to challenge the ruling of the chair which was second by Councilmember Roberson` (row 104), and only then `Whereupon the presiding officer called for the vote on the original motion to adopt the resolution`. By the operator\'s line of 2026-12-28 a motion that only governs how the meeting is run takes no item; with the role `unknown` and the resolution\'s unit, rows 103 and 104 would be proposed the resolution\'s item.\n')
L.append('## Rows where the two readings differed and the reader is proposed right\n')
k = next(k for k in keyed if k['n'] == '105'); s = SETTLED['105']
L.append(f"### Row 105 (rare), vote {k['vote_id']}, clip {k['clip']}, {k['meeting_date']}\n")
L.append(f"- The minutes say: {s[2]}.\n- The reader said: {s[3]}.\n- {s[4][0].upper() + s[4][1:]}. The committed blind reading is left as it was written.\n- From the minutes: `{k['quote']}`\n")
L.append('## Rows proposed right that the operator may want to see\n')
L.append('- Row 65 (rare, vote 5706, clip 951). A motion for unanimous consent on an ordinance headed with a blank number; the tally prints eight ayes and no nays, and `the Presiding Officer declared the motion to give unanimous consent for adoption of said ordinance was NOT adopted.` The reader gives `unanimous_consent`, `failed`, as declared, and so did the blind reading. The minutes then print the vote on the ordinance itself (`Ayes: Abbott, Rafferty Nays: Hoyt, Lundy, Parker, Scales, Tyson, Austin`), so the declaration of the first vote and its tally do not agree in the minutes themselves; the proposal follows the declaration, as the ruling on resolutions of denial does.')
L.append('- Rows 93 and 101 (rare, votes 5464 and 2513). Motions of floor management (to suspend the rules for speakers; to go into Executive Session) made after a document was introduced and before it was voted: `The following resolution was introduced by Councilmember Parker: RESOLUTION NO. 1446-16`, and `The following resolution was picked up from the table: A Resolution authorizing the expenditure of $92,374.87`. Both readings have them `procedural` with no unit, and `opens` yes because the stretch of minutes since the vote before introduces the document; row 93 so carries the number 1446-16 though it acts on no document. Nothing false is stated of the vote, but the number of Resolution 1446-16 stands on a procedural vote and not on the vote that adopted it.')
L.append('- Row 105 (above). `RESOLUTION NO. 795-16 BE IT RESOLVED that the City Council of the City of Birmingham held an election for the positions of President and President Pro Tempore` is decided by two roll calls printed by name, which are no stored vote; no vote holds its number.')
L.append('- Rows 72, 91 and 107 (rare). Resolutions of denial, declared `the motion to approve the application NOT adopted and the above resolution adopted.` on 2 ayes to 7 and on none to 8: `adoption`, `passed`, by the operator\'s ruling of 2026-12-28.')
L.append('- Rows 89 and 99 (rare, clip 951). Motions to amend a resolution introduced by its title; the number is printed only afterwards (`to adopt the resolution as amended as follows: RESOLUTION NO. 515-16`, and the same for `RESOLUTION NO. 570-16`). The amend vote has no number in its own passage, as in part one.')
L.append('- Row 102 (rare, vote 9730, clip 446). A resolution first named in the motion to defer it (`be deferred to the regular meeting on Tuesday, February 9, 2010 at 9:30 o’clock a.m. and upon the roll being called, the vote was as follows:`, `declared the motion to defer the resolution adopted.`): the reader has `defer`, `passed`, opening its own matter, which is the kind of row the first measurement had wrong.')
L.append('- Row 98 (rare, vote 2714, clip 1520). The stretch before the vote holds two introductions, `The following ordinance was introduced by Councilmember Williams: ORDINANCE NO. 22-9`, with no vote printed, and then `The following resolution was introduced by Councilmember Smitherman: RESOLUTION NO. 141-22`; the reader gives 141-22, the document voted.')
L.append('- Rows 29, 31 and 68 (the year stratum). The clerk\'s nouns do not match the document: `The following ordinance was picked up from the table: RESOLUTION NO. 430-22` (row 29), and an ordinance declared `said resolution adopted` (row 31, `declared said resolution adopted. The following ordinance was introduced by Councilmember Roberson:`). The reader reads the heading and the motion, and is right on each.\n')
L.append('## Every row\n')
L.append('The reader\'s values, then the proposal. `unit` is `own`, `none`, or the index of the earlier tally of the meeting whose document the vote acts on. The minutes\' words for a row are under its number in `reserve-sample-blind.md`.\n')
L.append('| n | Stratum | Vote | Clip | Date | Role | Declared | Number | Opens | Unit | Proposed | Wrong fields | From the minutes |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for k in keyed:
    L.append(f"| {k['n']} | {k['stratum']} | {k['vote_id']} | {k['clip']} | {k['meeting_date']} | {k['role']} | {k['declared_result']} | {k['number']} | {k['opens_document']} | {k['unit']} | {k['proposed']} | {k['wrong_fields']} | {k['quote'].replace('|', '/')} |")
open(OUT + '/reserve-sample.md', 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('wrote reserve-sample.tsv (run directory and research directory) and reserve-sample.md')
