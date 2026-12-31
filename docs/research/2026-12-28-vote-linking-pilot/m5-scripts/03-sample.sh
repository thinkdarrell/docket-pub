#!/bin/bash
# no database: the reading sample, drawn from the tuning file. Prints counts only; the rows are M6's to read and are
# not opened here.
set -u
cd /home/thinkdarrell/docket-pub/.claude/worktrees/birmingham-vote-pilot || exit 1
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
date -u +%FT%TZ
venv/bin/python scripts/vote_pilot.py sample-passages --passages "$RUN/out/passages-tuning.jsonl" --out-dir "$RUN/out"; echo "exit=$?"
echo "== rows of the TSV (with its header line) and sections of the sheet"
wc -l < "$RUN/out/passage-sample.tsv"
grep -c '^## ' "$RUN/out/passage-sample.md"
echo "== rows by stratum (column 2)"
cut -f2 "$RUN/out/passage-sample.tsv" | tail -n +2 | sort | uniq -c
echo "== rows of the eight clips the author and M4 read by eye, and of the twin clips 453 and 454 (expected 0)"
cut -f4 "$RUN/out/passage-sample.tsv" | tail -n +2 | grep -cxE '478|482|483|955|985|991|1602|1611|453|454'
echo "== rows whose clip is not a tuning meeting's by the arithmetic of its id (expected 0)"
cut -f4 "$RUN/out/passage-sample.tsv" | tail -n +2 | sort -u | venv/bin/python -c "
import sys
from docket.services.pilot_snapshot import meeting_class
clips = sys.stdin.read().split()
print(sum(1 for c in clips if meeting_class(c) != 'tuning'), 'of', len(clips), 'clips')"
echo "== the rare stratum by role, and rows of every stratum by year (columns 6 and 5, counted)"
awk -F'\t' 'NR > 1 && $2 == "rare" {print $6}' "$RUN/out/passage-sample.tsv" | sort | uniq -c
awk -F'\t' 'NR > 1 {print $2, substr($5, 1, 4)}' "$RUN/out/passage-sample.tsv" | sort | uniq -c
echo "== the votes the rare stratum was drawn from: rare votes of the population that no year's stratum took, counted"
cut -f2,3 "$RUN/out/passage-sample.tsv" | tail -n +2 | venv/bin/python -c "
import json, sys
from docket.services import vote_pilot
taken = {int(line.split()[1]) for line in sys.stdin if line.split()[0] != 'rare'}
lines = [json.loads(line) for line in open('$RUN/out/passages-tuning.jsonl', encoding='utf-8')]
rest = [l for l in lines if l['clip'] not in vote_pilot.AUTHOR_READ_CLIPS and l['vote_id'] not in taken]
rare = [l for l in rest if vote_pilot._is_rare(l)]
print('population less the year strata=%d of them rare=%d' % (len(rest), len(rare)))
for year in sorted({l['meeting_date'][:4] for l in lines}):
    pop = [l for l in lines if l['meeting_date'][:4] == year and l['clip'] not in vote_pilot.AUTHOR_READ_CLIPS]
    print(year, 'lines=%d population=%d rare among those left=%d' % (
        sum(1 for l in lines if l['meeting_date'][:4] == year), len(pop), sum(1 for l in rare if l['meeting_date'][:4] == year)))"
echo "== the five columns M6 and the operator fill are empty on every row (rows where one is not: expected 0)"
awk -F'\t' 'NR > 1 && ($12 != "" || $13 != "" || $14 != "" || $15 != "" || $16 != "")' "$RUN/out/passage-sample.tsv" | wc -l
echo "== a second run writes the same bytes"
sha256sum "$RUN/out/passage-sample.tsv" "$RUN/out/passage-sample.md" > "$RUN/out/m5-sample.sha256"; cat "$RUN/out/m5-sample.sha256"
cp "$RUN/out/passage-sample.tsv" "$RUN/out/passage-sample.first.tsv"; cp "$RUN/out/passage-sample.md" "$RUN/out/passage-sample.first.md"
venv/bin/python scripts/vote_pilot.py sample-passages --passages "$RUN/out/passages-tuning.jsonl" --out-dir "$RUN/out" > /dev/null; echo "exit=$?"
cmp "$RUN/out/passage-sample.first.tsv" "$RUN/out/passage-sample.tsv" && cmp "$RUN/out/passage-sample.first.md" "$RUN/out/passage-sample.md" && echo "the same bytes"
rm "$RUN/out/passage-sample.first.tsv" "$RUN/out/passage-sample.first.md"
date -u +%FT%TZ
