#!/bin/bash
# Plan birmingham-vote-linking-fixes, M1, step 3 of 3 on the old copy (docket_pilot_votes):
# the item files written again to $OLD/out3, and the rematch of each class with the matcher
# as it stands, each rematch twice, the two runs compared byte for byte. Reads the copy
# read-only (items); the rematch opens no database. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m1-scripts/03-items-and-rematch.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
echo "HEAD $(git rev-parse HEAD)"
sha256sum src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py
echo "== the passages files are the ones the pilot's M2 wrote"
sha256sum -c "$OLD/out2/m2-passages.sha256" | sed 's|^.*/||'
echo "== items"
venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2010-01-01 --until 2022-12-31 \
    --cache "$OLD/agendas" --out-dir "$OLD/out3"; echo "exit=$?"
again=$(mktemp -d) || exit 1
for c in tuning held_out reserve; do
    f=held; [ $c = tuning ] && f=tuning
    echo "== rematch --class $c"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$OLD/out2/passages-$f.jsonl" \
        --items "$OLD/out3/items-$f.jsonl" --cache "$OLD/minutes" --class $c \
        --out "$OLD/out3/proposed-links-$c.jsonl" | tee "$OLD/out3/m1-rematch-$c.txt"
    echo "exit=${PIPESTATUS[0]}"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$OLD/out2/passages-$f.jsonl" \
        --items "$OLD/out3/items-$f.jsonl" --cache "$OLD/minutes" --class $c \
        --out "$again/proposed-links-$c.jsonl" > /dev/null
    echo "a second run, to a directory of its own: exit=$?"
    cmp "$OLD/out3/proposed-links-$c.jsonl" "$again/proposed-links-$c.jsonl" \
        && echo "proposed-links-$c.jsonl: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the files"
(cd "$OLD/out3" && sha256sum items-tuning.jsonl items-held.jsonl proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl \
    && wc -l items-tuning.jsonl items-held.jsonl proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
echo "== the pilot's files under out/ and out2/ are as they were"
sha256sum -c "$OLD/out/m3-items.sha256" | sed 's|^.*/||'
