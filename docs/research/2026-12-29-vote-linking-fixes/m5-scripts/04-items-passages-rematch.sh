#!/bin/bash
# Plan birmingham-vote-linking-fixes, M5, step 3 of 3 on the new copy (docket_pilot_fixes):
# the item files and the passages files over the five years to $NEW/out, and the rematch of
# each class with the reader and the matcher as they stand, each rematch twice, the two runs
# compared byte for byte. Reads the copy read-only (items, passages); the rematch opens no
# database. Writes files under $NEW/out only. What the commands print is counts, but for the
# lines `passages` gives of single votes and meetings, which it lists for tuning meetings
# alone; everything is shown through held_filter.py all the same. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m5-scripts/04-items-passages-rematch.sh
set -u
here=$(dirname "$0")
. "$here/guard.sh"
echo "HEAD $(git rev-parse HEAD)"
git status --short -- src scripts tests | wc -l | sed 's/^/git status --short -- src scripts tests: lines=/'
sha256sum src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py
show() { venv/bin/python "$here/held_filter.py" "$1"; }
echo "== items"
venv/bin/python scripts/vote_pilot.py items --city birmingham --since 2009-01-01 --until 2021-12-31 \
    --cache "$NEW/agendas" --out-dir "$NEW/out" > "$NEW/out/m5-items.txt" 2> "$NEW/out/m5-items.stderr"
echo "exit=$?" >> "$NEW/out/m5-items.txt"; show "$NEW/out/m5-items.txt"; echo "stderr: $(wc -c < "$NEW/out/m5-items.stderr") bytes"
echo "== passages"
venv/bin/python scripts/vote_pilot.py passages --city birmingham --since 2009-01-01 --until 2021-12-31 \
    --cache "$NEW/minutes" --out-dir "$NEW/out" > "$NEW/out/m5-passages.txt" 2> "$NEW/out/m5-passages.stderr"
echo "exit=$?" >> "$NEW/out/m5-passages.txt"; show "$NEW/out/m5-passages.txt"; echo "stderr: $(wc -c < "$NEW/out/m5-passages.stderr") bytes"
again=$(mktemp -d) || exit 1
for c in tuning held_out reserve; do
    f=held; [ $c = tuning ] && f=tuning
    echo "== rematch --class $c"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$NEW/out/passages-$f.jsonl" \
        --items "$NEW/out/items-$f.jsonl" --cache "$NEW/minutes" --class $c \
        --out "$NEW/out/proposed-links-$c.jsonl" > "$NEW/out/m5-rematch-$c.txt" 2> "$NEW/out/m5-rematch-$c.stderr"
    echo "exit=$?" >> "$NEW/out/m5-rematch-$c.txt"; show "$NEW/out/m5-rematch-$c.txt"; echo "stderr: $(wc -c < "$NEW/out/m5-rematch-$c.stderr") bytes"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$NEW/out/passages-$f.jsonl" \
        --items "$NEW/out/items-$f.jsonl" --cache "$NEW/minutes" --class $c \
        --out "$again/proposed-links-$c.jsonl" > /dev/null 2>&1
    echo "a second run, to a directory of its own: exit=$?"
    cmp "$NEW/out/proposed-links-$c.jsonl" "$again/proposed-links-$c.jsonl" \
        && echo "proposed-links-$c.jsonl: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the files (sha256, lines, bytes)"
(cd "$NEW/out" && sha256sum items-tuning.jsonl items-held.jsonl passages-tuning.jsonl passages-held.jsonl proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl \
    && wc -lc items-tuning.jsonl items-held.jsonl passages-tuning.jsonl passages-held.jsonl proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
