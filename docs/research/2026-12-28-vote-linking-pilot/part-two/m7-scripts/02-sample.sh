#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M7. Draws the final sample from the held_out
# proposals with the key `final-links`, clip 1572 left out, twice, and compares the two runs byte
# for byte. Only the counts `sample-links` prints, the files' hashes and their sizes are shown;
# no row of any of the three files is printed. No database.
# Run from the worktree root, after 01-rematch.sh: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
draw() {
    venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-held_out.jsonl" \
        --items "$RUN/out/items-held.jsonl" --cache "$RUN/minutes" --class held_out \
        --per-method 30 --unlinked-per-year 20 --key final-links --leave-out 1572 --out "$1"
}
echo "== sample-links --class held_out --per-method 30 --unlinked-per-year 20 --key final-links --leave-out 1572"
draw "$RUN/out2/final-sample"
echo "exit=$?"
echo "== a second run, to a directory of its own"
again=$(mktemp -d) || exit 1
draw "$again/final-sample" > /dev/null
echo "exit=$?"
for name in final-sample-blind.md final-sample-blind.tsv final-sample.tsv; do
    cmp "$RUN/out2/$name" "$again/$name" && echo "$name: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the three files"
(cd "$RUN/out2" && sha256sum final-sample-blind.md final-sample-blind.tsv final-sample.tsv \
    && wc -c final-sample-blind.md final-sample-blind.tsv final-sample.tsv)
echo "== another class over the held_out proposals is refused"
for class in tuning reserve; do
    venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-held_out.jsonl" \
        --items "$RUN/out/items-held.jsonl" --cache "$RUN/minutes" --class $class \
        --key final-links --out "$RUN/out2/refused-sample"
    echo "exit=$?"
done
echo "files named refused-sample: $(ls "$RUN/out2" | grep -c refused-sample)"
