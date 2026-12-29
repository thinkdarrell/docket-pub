#!/bin/bash
# Plan birmingham-vote-linking-fixes, M9. The rules named and hashed; `rematch` of the two held
# classes of the new copy once more, to $NEW/out/m9/, compared by hash with M8's files
# ($NEW/out/m8/); then the final sample drawn from those two files together, 2013, 2018 and 2021
# only (`--year`), key `fixes-final`, to $NEW/out/final-sample; a second draw to a directory of its
# own compared byte for byte.
#
# It opens no database (DATABASE_URL names a host that does not exist). It prints counts, hashes and
# sizes only: no row of any file it writes is printed. Of what `rematch` prints (sums by year) it
# shows the lines of 2013, 2018 and 2021 alone; the lines of 2009 and 2014 and the `all:` lines that
# sum them in stay in the run directory and are counted, not shown. Run from the worktree root:
#   bash docs/research/2026-12-29-vote-linking-fixes/m9-scripts/01-rematch-and-draw.sh
set -u
export NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
export DATABASE_URL=postgresql://nobody@no-database.invalid:1/none
unset PGOPTIONS || true
D=docs/research/2026-12-29-vote-linking-fixes
echo "HEAD $(git rev-parse HEAD)"
echo "git status --short -- src scripts tests: $(git status --short -- src scripts tests | wc -l) lines"
echo "the commit at which each rule file last changed:"
for f in src/docket/analysis/vote_passage.py src/docket/analysis/vote_item_match.py $D/conventions.txt; do
    echo "  $f: $(git log -1 --format='%h %ci' -- "$f") sha256=$(sha256sum "$f" | cut -d' ' -f1)"
done
echo "the aids ($D/m6-scripts/*.py), sha256:"
sha256sum $D/m6-scripts/*.py | sed 's|  .*/|  |'
echo "==== inputs (sha256, lines)"
for f in passages-held.jsonl items-held.jsonl; do
    echo "\$NEW/out/$f: lines=$(wc -l < "$NEW/out/$f") sha256=$(sha256sum "$NEW/out/$f" | cut -d' ' -f1)"
done
years="2013|2018|2021"
out="$NEW/out/m9"
mkdir -p "$out"
for c in held_out reserve; do
    echo "== rematch --class $c"
    venv/bin/python scripts/vote_pilot.py rematch --passages "$NEW/out/passages-held.jsonl" \
        --items "$NEW/out/items-held.jsonl" --cache "$NEW/minutes" --class $c \
        --out "$out/proposed-links-$c.jsonl" > "$out/m9-rematch-$c.txt" 2> "$out/m9-rematch-$c.stderr"
    echo "exit=$? | stderr: $(wc -c < "$out/m9-rematch-$c.stderr") bytes | lines printed=$(wc -l < "$out/m9-rematch-$c.txt")"
    grep -E "^($years): (votes=|votes linked by method|links by method|no link by reason)" "$out/m9-rematch-$c.txt"
    echo "lines of other years or of all years together, not shown=$(grep -cvE "^($years): |^wrote: " "$out/m9-rematch-$c.txt")"
    a=$(sha256sum "$out/proposed-links-$c.jsonl" | cut -d' ' -f1)
    b=$(sha256sum "$NEW/out/m8/proposed-links-$c.jsonl" | cut -d' ' -f1)
    echo "proposed-links-$c.jsonl: m9 sha256=$a lines=$(wc -l < "$out/proposed-links-$c.jsonl")"
    echo "proposed-links-$c.jsonl: m8 sha256=$b"
    if [ "$a" = "$b" ] && cmp -s "$out/proposed-links-$c.jsonl" "$NEW/out/m8/proposed-links-$c.jsonl"; then
        echo "proposed-links-$c.jsonl: byte for byte M8's"
    else
        echo "proposed-links-$c.jsonl: DIFFERS from M8's"; exit 1
    fi
done

draw() {
    venv/bin/python scripts/vote_pilot.py sample-links \
        --proposed "$out/proposed-links-held_out.jsonl" --proposed "$out/proposed-links-reserve.jsonl" \
        --items "$NEW/out/items-held.jsonl" --cache "$NEW/minutes" \
        --class held_out --class reserve --key fixes-final \
        --per-method 40 --method-size consent_section=100 --method-size text=60 --consent-per-vote 3 \
        --unlinked-per-year 20 --all-no-item \
        --year 2013 --year 2018 --year 2021 --words-shown 1500 --out "$1"
}
echo "--- the draw: sample-links --class held_out --class reserve --key fixes-final --per-method 40 --method-size consent_section=100 --method-size text=60 --consent-per-vote 3 --unlinked-per-year 20 --all-no-item --year 2013 --year 2018 --year 2021 --words-shown 1500 --out \$NEW/out/final-sample"
draw "$NEW/out/final-sample" | sed "s|$NEW|\$NEW|g"
echo "exit=${PIPESTATUS[0]}"
mkdir -p "$NEW/out/m9-second-run"
draw "$NEW/out/m9-second-run/final-sample" > /dev/null
for end in -blind.md -blind.tsv .tsv; do
    if cmp -s "$NEW/out/final-sample$end" "$NEW/out/m9-second-run/final-sample$end"; then
        echo "second run: final-sample$end is byte for byte the first"
    else
        echo "second run: final-sample$end DIFFERS"; exit 1
    fi
done
for end in -blind.md -blind.tsv .tsv; do
    f="$NEW/out/final-sample$end"
    echo "wrote \$NEW/out/final-sample$end: bytes=$(wc -c < "$f") lines=$(wc -l < "$f") sha256=$(sha256sum "$f" | cut -d' ' -f1)"
done
