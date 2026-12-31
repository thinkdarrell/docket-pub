#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M7. The rules fixed, and the rematch over all three
# years: the commit and the sha256 of the reader and the matcher, then `rematch` for each of the
# three classes, each twice, the two runs compared byte for byte. For held_out and reserve only
# the counts `rematch` prints are shown; no line of their files is printed. No database.
# Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
echo "== the rules: the commit and the two files"
echo "HEAD $(git rev-parse HEAD)"
for f in src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py; do
    echo "$f: last changed at $(git log -1 --format=%H -- $f)"
done
echo "git status --short -- src scripts tests: $(git status --short -- src scripts tests | wc -l) lines"
sha256sum src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py
echo "== the passages files are the ones M2 wrote, the item files the ones part one's M3 wrote"
sha256sum -c "$RUN/out2/m2-passages.sha256" | sed 's|^.*/||'
sha256sum -c "$RUN/out/m3-items.sha256" | sed 's|^.*/||'
again=$(mktemp -d) || exit 1
for class in tuning held_out reserve; do
    case $class in tuning) which=tuning ;; *) which=held ;; esac
    echo "== rematch --class $class"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$RUN/out2/passages-$which.jsonl" \
        --items "$RUN/out/items-$which.jsonl" --cache "$RUN/minutes" --class $class \
        --out "$RUN/out2/proposed-links-$class.jsonl" | tee "$RUN/out2/m7-rematch-$class.txt"
    echo "exit=${PIPESTATUS[0]}"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$RUN/out2/passages-$which.jsonl" \
        --items "$RUN/out/items-$which.jsonl" --cache "$RUN/minutes" --class $class \
        --out "$again/proposed-links-$class.jsonl" > /dev/null
    echo "a second run, to a directory of its own: exit=$?"
    cmp "$RUN/out2/proposed-links-$class.jsonl" "$again/proposed-links-$class.jsonl" \
        && echo "proposed-links-$class.jsonl: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the three files"
(cd "$RUN/out2" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl \
    && wc -l proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
