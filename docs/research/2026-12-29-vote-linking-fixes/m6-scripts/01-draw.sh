#!/bin/sh
# The rehearsal sample drawn (plan `birmingham-vote-linking-fixes`, M6). Run from the worktree root:
#
#     sh docs/research/2026-12-29-vote-linking-fixes/m6-scripts/01-draw.sh
#
# It draws from the tuning meetings of 2013, 2018 and 2021 alone: `--class tuning` refuses any line
# of a held meeting, and `--year` passes over the lines of 2009 and 2014, which gate 1 left out
# whole. It opens no database (`DATABASE_URL` names no host) and prints counts, hashes and sizes
# only: no row of any of the three files it writes is printed. A second run to a directory of its
# own is compared byte for byte.
set -eu
NEW=/home/thinkdarrell/docket-pub-runs/vote-fixes
export DATABASE_URL=postgresql://nobody@no-such-host.invalid/none
unset PGOPTIONS || true

echo "HEAD $(git rev-parse --short HEAD); git status --short -- src scripts tests: $(git status --short -- src scripts tests | wc -l) lines"
echo "sha256 of src/docket/analysis/vote_item_match.py: $(sha256sum src/docket/analysis/vote_item_match.py | cut -d' ' -f1)"
echo "sha256 of src/docket/analysis/vote_passage.py: $(sha256sum src/docket/analysis/vote_passage.py | cut -d' ' -f1)"
echo "sha256 of docs/research/2026-12-29-vote-linking-fixes/conventions.txt: $(sha256sum docs/research/2026-12-29-vote-linking-fixes/conventions.txt | cut -d' ' -f1)"
for f in proposed-links-tuning.jsonl items-tuning.jsonl; do
    echo "input \$NEW/out/$f: lines=$(wc -l < "$NEW/out/$f") sha256=$(sha256sum "$NEW/out/$f" | cut -d' ' -f1)"
done

draw() {
    venv/bin/python scripts/vote_pilot.py sample-links \
        --proposed "$NEW/out/proposed-links-tuning.jsonl" --items "$NEW/out/items-tuning.jsonl" \
        --cache "$NEW/minutes" --class tuning --key fixes-rehearsal-1 \
        --per-method 20 --method-size consent_section=30 --consent-per-vote 2 \
        --unlinked-per-year 10 --all-no-item \
        --year 2013 --year 2018 --year 2021 --words-shown 1500 --out "$1"
}

echo "--- the draw: sample-links --class tuning --key fixes-rehearsal-1 --per-method 20 --method-size consent_section=30 --consent-per-vote 2 --unlinked-per-year 10 --all-no-item --year 2013 --year 2018 --year 2021 --words-shown 1500 --out \$NEW/out/rehearsal-sample"
draw "$NEW/out/rehearsal-sample" | sed "s|$NEW|\$NEW|g"
echo "exit=$?"
mkdir -p "$NEW/out/m6-second-run"
draw "$NEW/out/m6-second-run/rehearsal-sample" > /dev/null
for end in -blind.md -blind.tsv .tsv; do
    if cmp -s "$NEW/out/rehearsal-sample$end" "$NEW/out/m6-second-run/rehearsal-sample$end"; then
        echo "second run: rehearsal-sample$end is byte for byte the first"
    else
        echo "second run: rehearsal-sample$end DIFFERS"; exit 1
    fi
done
for end in -blind.md -blind.tsv .tsv; do
    f="$NEW/out/rehearsal-sample$end"
    echo "wrote \$NEW/out/rehearsal-sample$end: bytes=$(wc -c < "$f") lines=$(wc -l < "$f") sha256=$(sha256sum "$f" | cut -d' ' -f1)"
done
