#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M5. The rematch over the tuning meetings: the
# passages file M2 wrote and part one's item file of the tuning meetings, set against each
# other by `rematch`, twice, and the two runs compared byte for byte. Tuning only: no held
# file is named here. No database.
# Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
echo "== the passages files are the ones M2 wrote"
sha256sum -c "$RUN/out2/m2-passages.sha256" | sed 's|^.*/||'
echo "== rematch --class tuning"
venv/bin/python scripts/vote_pilot.py rematch --passages "$RUN/out2/passages-tuning.jsonl" \
    --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class tuning \
    --out "$RUN/out2/proposed-links-tuning.jsonl"
echo "exit=$?"
echo "== a second run, to a directory of its own"
again=$(mktemp -d) || exit 1
venv/bin/python scripts/vote_pilot.py rematch --passages "$RUN/out2/passages-tuning.jsonl" \
    --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class tuning \
    --out "$again/proposed-links-tuning.jsonl" > /dev/null
echo "exit=$?"
cmp "$RUN/out2/proposed-links-tuning.jsonl" "$again/proposed-links-tuning.jsonl" \
    && echo "proposed-links-tuning.jsonl: the second run is byte for byte the first"
rm -r "$again"
echo "== the file"
(cd "$RUN/out2" && sha256sum proposed-links-tuning.jsonl && wc -l proposed-links-tuning.jsonl)
