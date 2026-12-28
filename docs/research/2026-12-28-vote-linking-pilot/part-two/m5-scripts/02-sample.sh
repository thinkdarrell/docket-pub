#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M5. Draws the tuning sample of proposals with
# the key `tuning-links-1`, twice, and compares the two runs byte for byte. Tuning only.
# No database.
# Run from the worktree root, after 01-rematch.sh: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
draw() {
    venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-tuning.jsonl" \
        --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class tuning \
        --per-method 30 --unlinked-per-year 20 --key tuning-links-1 --out "$1"
}
echo "== sample-links"
draw "$RUN/out2/tuning-sample"
echo "exit=$?"
echo "== a second run, to a directory of its own"
again=$(mktemp -d) || exit 1
draw "$again/tuning-sample" > /dev/null
echo "exit=$?"
for name in tuning-sample-blind.md tuning-sample-blind.tsv tuning-sample.tsv; do
    cmp "$RUN/out2/$name" "$again/$name" && echo "$name: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the three files"
(cd "$RUN/out2" && sha256sum tuning-sample-blind.md tuning-sample-blind.tsv tuning-sample.tsv \
    && wc -c tuning-sample-blind.md tuning-sample-blind.tsv tuning-sample.tsv)
echo "== a class the file does not hold is refused"
venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-tuning.jsonl" \
    --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class held_out \
    --key tuning-links-1 --out "$RUN/out2/refused-sample"
echo "exit=$?"
ls "$RUN/out2" | grep -c refused-sample
