#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M6. The rematch over the tuning meetings again,
# with the matcher as M6 mended it. M5's proposals are kept beside it under another name, since
# the first sample's keyed file was drawn from them. Tuning only; no database.
# Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
echo "== M5's proposals, kept as proposed-links-tuning-m5.jsonl"
[ -e "$RUN/out2/proposed-links-tuning-m5.jsonl" ] || cp "$RUN/out2/proposed-links-tuning.jsonl" "$RUN/out2/proposed-links-tuning-m5.jsonl"
(cd "$RUN/out2" && sha256sum proposed-links-tuning-m5.jsonl | cut -c1-12,65-)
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
(cd "$RUN/out2" && sha256sum proposed-links-tuning.jsonl | cut -c1-12,65- && wc -l proposed-links-tuning.jsonl)
