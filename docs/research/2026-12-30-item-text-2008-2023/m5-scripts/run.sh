#!/bin/bash
# Plan `birmingham-item-text-2008-2023`, M5: writes m5-figures.txt beside this directory.
# Run from the worktree root. Reads only saved files: the directing session's read-only production
# dry runs of 2026-12-31 under $RUN/out, the cached agenda texts under $RUN/agendas, the cached
# minutes texts of 2010 under $RUN/minutes, and the pilot's committed samples. Opens no database
# and asks nothing of the network. Writes the figures file, and under $RUN/out/m5-sheets (outside
# the repository) the sheets that hold stored titles, agenda text and, for 2010, minutes text.
# A second run writes the same bytes.
set -u
HERE=docs/research/2026-12-30-item-text-2008-2023
OUT="$HERE/m5-figures.txt"
RUN=/home/thinkdarrell/docket-pub-runs/item-text
SHEETS="$RUN/out/m5-sheets"
{
echo "M5 figures, plan birmingham-item-text-2008-2023. Written by $HERE/m5-scripts/run.sh."
echo "From the saved outputs of the directing session's read-only production dry runs (\$RUN = $RUN). Counts, dates, clip ids, row ids and item numbers only."
echo
echo "#### A. The scorecard (scorecard.py) ####"
PYTHONPATH=src venv/bin/python $HERE/m5-scripts/scorecard.py --out "$RUN/out" --agendas "$RUN/agendas"
echo
echo "#### B. The sheets written under \$RUN/out/m5-sheets, and what a program counts on them (sheets.py) ####"
PYTHONPATH=src venv/bin/python $HERE/m5-scripts/sheets.py --out "$RUN/out" --agendas "$RUN/agendas" --sheets "$SHEETS"
echo
echo "#### C. The differs rows by sign (differs_signs.py) ####"
PYTHONPATH=src venv/bin/python $HERE/m5-scripts/differs_signs.py --out "$RUN/out" --agendas "$RUN/agendas"
echo
echo "#### D. The number-only measurement on 2010 (number_only.py) ####"
PYTHONPATH=src venv/bin/python $HERE/m5-scripts/number_only.py --pilot docs/research/2026-12-28-vote-linking-pilot \
    --plan "$RUN/out/agenda-plan-2010.jsonl" --minutes "$RUN/minutes" --sheet "$SHEETS/number-only-2010.md" \
    --by-eye "$HERE/m5-number-only-by-eye.tsv"
} > "$OUT" 2>&1
echo "wrote $OUT: $(wc -l < "$OUT") lines, md5 $(md5sum < "$OUT" | cut -d' ' -f1)"
echo "sheets: $(ls "$SHEETS" | wc -l) files, md5 of their names and bytes $(cd "$SHEETS" && md5sum * | md5sum | cut -d' ' -f1)"
