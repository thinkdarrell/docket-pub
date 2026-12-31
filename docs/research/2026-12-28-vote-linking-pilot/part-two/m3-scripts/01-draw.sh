#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M3. Draws the reader's second sample from the
# reserve lines of the held passages file of `$RUN/out2/` (the mended reader, as M2 wrote
# it), twice, and compares the two runs byte for byte. `sample-held` prints counts only, and
# this script prints nothing of the three files but their names, sizes and hashes: no row of
# the sheet or of the keyed file, and no line of the held file, is shown. No database.
# Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
echo "== the passages files are the ones M2 wrote"
sha256sum -c "$RUN/out2/m2-passages.sha256" | sed 's|^.*/||'
echo "== sample-held"
venv/bin/python scripts/vote_pilot.py sample-held --passages "$RUN/out2/passages-held.jsonl" --class reserve \
    --cache "$RUN/minutes" --out "$RUN/out2/reserve-sample"
echo "exit=$?"
echo "== a second run, to a directory of its own"
again=$(mktemp -d) || exit 1
venv/bin/python scripts/vote_pilot.py sample-held --passages "$RUN/out2/passages-held.jsonl" --class reserve \
    --cache "$RUN/minutes" --out "$again/reserve-sample" > /dev/null
echo "exit=$?"
for name in reserve-sample-blind.md reserve-sample-blind.tsv reserve-sample.tsv; do
    cmp "$RUN/out2/$name" "$again/$name" && echo "$name: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the three files"
(cd "$RUN/out2" && sha256sum reserve-sample-blind.md reserve-sample-blind.tsv reserve-sample.tsv \
    && wc -c reserve-sample-blind.md reserve-sample-blind.tsv reserve-sample.tsv)
echo "== the other classes are refused"
for class in tuning held_out; do
    venv/bin/python scripts/vote_pilot.py sample-held --passages "$RUN/out2/passages-held.jsonl" --class "$class" \
        --cache "$RUN/minutes" --out "$RUN/out2/refused-sample"
    echo "exit=$?"
done
ls "$RUN/out2" | grep -c refused-sample
