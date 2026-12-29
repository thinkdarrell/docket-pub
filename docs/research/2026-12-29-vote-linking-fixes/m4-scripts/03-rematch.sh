#!/bin/bash
# Plan birmingham-vote-linking-fixes, M4. The rematch of the old years with the consent rule in
# place: `rematch` for each of the three classes from the pilot's passages files ($OLD/out2) and
# the item files M1 wrote ($OLD/out3), each twice, the two runs compared byte for byte. Written
# to $OLD/out3/m4/, so that the proposals files of M1 ($OLD/out3/), M2 (out3/m2/) and M3 (out3/m3/) stay as
# those milestones' figures read them.
# The rematch opens no database: DATABASE_URL names a host that does not exist, so a command
# that did open one would fail here and not reach any real database. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m4-scripts/03-rematch.sh
set -u
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
export DATABASE_URL=postgresql://nobody@no-database.invalid:1/none
out="$OLD/out3/m4"
mkdir -p "$out"
echo "HEAD $(git rev-parse HEAD)"
echo "git status --short -- src scripts tests: $(git status --short -- src scripts tests | wc -l) lines"
sha256sum src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py
echo "== the passages files are the ones the pilot's M2 wrote; the item files are M1's"
sha256sum -c "$OLD/out2/m2-passages.sha256" | sed 's|^.*/||'
(cd "$OLD/out3" && sha256sum items-tuning.jsonl items-held.jsonl)
again=$(mktemp -d) || exit 1
for c in tuning held_out reserve; do
    f=held; [ $c = tuning ] && f=tuning
    echo "== rematch --class $c"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$OLD/out2/passages-$f.jsonl" \
        --items "$OLD/out3/items-$f.jsonl" --cache "$OLD/minutes" --class $c \
        --out "$out/proposed-links-$c.jsonl" | tee "$out/m4-rematch-$c.txt"
    echo "exit=${PIPESTATUS[0]}"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$OLD/out2/passages-$f.jsonl" \
        --items "$OLD/out3/items-$f.jsonl" --cache "$OLD/minutes" --class $c \
        --out "$again/proposed-links-$c.jsonl" > /dev/null
    echo "a second run, to a directory of its own: exit=$?"
    cmp "$out/proposed-links-$c.jsonl" "$again/proposed-links-$c.jsonl" \
        && echo "proposed-links-$c.jsonl: the second run is byte for byte the first"
done
rm -r "$again"
echo "== the files"
(cd "$out" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl \
    && wc -l proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
echo "== M1's proposals files under out3/ are as M1 left them"
(cd "$OLD/out3" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
echo "== M2's proposals files under out3/m2/ are as M2 left them"
(cd "$OLD/out3/m2" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
echo "== M3's proposals files under out3/m3/ are as M3 left them"
(cd "$OLD/out3/m3" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
