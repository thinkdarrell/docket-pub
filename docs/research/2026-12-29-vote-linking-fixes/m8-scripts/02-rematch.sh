#!/bin/bash
# Plan birmingham-vote-linking-fixes, M8. The rematch of every class of both copies with the matcher
# as M8 leaves it (`token_after_vote`): `rematch` for each of the three classes, each twice, the two
# runs compared byte for byte. The old years from the pilot's passages files ($OLD/out2) and M1's item
# files ($OLD/out3), written to $OLD/out3/m8/; the fresh years from M5's files ($NEW/out), written to
# $NEW/out/m8/, so that the proposals files of the earlier milestones stay as their figures read them.
# The rematch opens no database: DATABASE_URL names a host that does not exist.
# What `rematch` prints is sums by year and nothing else. Of the new copy this script shows the sums
# of 2013, 2018 and 2021 alone: the lines of 2009 and 2014, and the `all:` lines that sum them in, stay
# in the run directory and are counted here, not shown. It opens no proposals file. Run from the
# worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m8-scripts/02-rematch.sh
set -u
export OLD=/home/thinkdarrell/docket-pub-runs/vote-pilot
export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
export DATABASE_URL=postgresql://nobody@no-database.invalid:1/none
echo "HEAD $(git rev-parse HEAD)"
echo "git status --short -- src scripts tests: $(git status --short -- src scripts tests | wc -l) lines"
sha256sum src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py
again=$(mktemp -d) || exit 1
one() {  # one <label> <passages dir> <items dir> <minutes dir> <out dir> <years shown, a pattern>
    label=$1; passages=$2; items=$3; minutes=$4; out=$5; years=$6
    mkdir -p "$out" "$again/$label"
    echo "==== the $label copy: passages and items (sha256)"
    sha256sum "$passages/passages-tuning.jsonl" "$passages/passages-held.jsonl" "$items/items-tuning.jsonl" "$items/items-held.jsonl" | sed 's|  /.*/|  |'
    for c in tuning held_out reserve; do
        f=held; [ $c = tuning ] && f=tuning
        echo "== $label: rematch --class $c"
        venv/bin/python scripts/vote_pilot.py rematch --passages "$passages/passages-$f.jsonl" \
            --items "$items/items-$f.jsonl" --cache "$minutes" --class $c \
            --out "$out/proposed-links-$c.jsonl" > "$out/m8-rematch-$c.txt" 2> "$out/m8-rematch-$c.stderr"
        echo "exit=$? | stderr: $(wc -c < "$out/m8-rematch-$c.stderr") bytes | lines printed=$(wc -l < "$out/m8-rematch-$c.txt")"
        grep -E "^($years): (votes=|votes linked by method|links by method|no link by reason)" "$out/m8-rematch-$c.txt"
        echo "lines of other years or of all years together, not shown=$(grep -cvE "^($years): |^wrote: " "$out/m8-rematch-$c.txt")"
        grep -E "^wrote: " "$out/m8-rematch-$c.txt"
        venv/bin/python scripts/vote_pilot.py rematch --passages "$passages/passages-$f.jsonl" \
            --items "$items/items-$f.jsonl" --cache "$minutes" --class $c \
            --out "$again/$label/proposed-links-$c.jsonl" > /dev/null 2>&1
        echo "a second run, to a directory of its own: exit=$?"
        cmp "$out/proposed-links-$c.jsonl" "$again/$label/proposed-links-$c.jsonl" \
            && echo "proposed-links-$c.jsonl: the second run is byte for byte the first"
    done
    echo "== $label: the files (sha256, lines)"
    (cd "$out" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl \
        && wc -l proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl)
}
one old "$OLD/out2" "$OLD/out3" "$OLD/minutes" "$OLD/out3/m8" "2010|2016|2022|all"
one new "$NEW/out" "$NEW/out" "$NEW/minutes" "$NEW/out/m8" "2013|2018|2021"
rm -r "$again"
echo "== the proposals files of the milestones before are as they were (sha256)"
(cd "$OLD/out3/m4" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl | sed 's|  |  old out3/m4/|')
(cd "$NEW/out" && sha256sum proposed-links-tuning.jsonl proposed-links-held_out.jsonl proposed-links-reserve.jsonl | sed 's|  |  new out/|')
