#!/bin/bash
# Plan birmingham-vote-linking-pilot-rematch, M6. The first sample scored again by program
# against the mended matcher's proposals, and the second sample drawn. Tuning only; no database.
# Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
P=docs/research/2026-12-28-vote-linking-pilot/part-two
echo "== the first sample's rows with the new proposals"
venv/bin/python $P/m6-scripts/02-rescore.py $P/tuning-sample.tsv "$RUN/out2/proposed-links-tuning.jsonl" \
    "$RUN/out/items-tuning.jsonl" "$RUN/out2/tuning-sample-after.tsv"
echo "== compare-links, the same blind readings against them"
venv/bin/python scripts/vote_pilot.py compare-links --blind $P/tuning-sample-blind.tsv --keyed "$RUN/out2/tuning-sample-after.tsv"
echo "exit=$?"
echo "== the second sample: sample-links --per-method 10 --unlinked-per-year 10 --key tuning-links-2"
venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-tuning.jsonl" \
    --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class tuning --per-method 10 \
    --unlinked-per-year 10 --key tuning-links-2 --out "$RUN/out2/tuning-sample-2"
echo "exit=$?"
again=$(mktemp -d) || exit 1
venv/bin/python scripts/vote_pilot.py sample-links --proposed "$RUN/out2/proposed-links-tuning.jsonl" \
    --items "$RUN/out/items-tuning.jsonl" --cache "$RUN/minutes" --class tuning --per-method 10 \
    --unlinked-per-year 10 --key tuning-links-2 --out "$again/tuning-sample-2" > /dev/null
for f in tuning-sample-2-blind.md tuning-sample-2-blind.tsv tuning-sample-2.tsv; do
    cmp "$RUN/out2/$f" "$again/$f" && echo "$f: the second run is byte for byte the first"
done
rm -r "$again"
(cd "$RUN/out2" && sha256sum tuning-sample-2-blind.md tuning-sample-2-blind.tsv tuning-sample-2.tsv | cut -c1-12,65- && wc -c tuning-sample-2-blind.md)
echo "== the second sample's rows that are votes of the first sample too (counted from the two blind tables)"
venv/bin/python - "$RUN/out2/tuning-sample-2-blind.tsv" $P/tuning-sample-blind.tsv <<'PY'
import csv, sys
second, first = ([r for r in csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE)] for p in sys.argv[1:3])
votes = {r["vote_id"] for r in first}
pairs = {(r["vote_id"], r["asks"]) for r in first}
print("rows=%d asking about one item=%d asking which item=%d" % (len(second), sum(1 for r in second if r["asks"]), sum(1 for r in second if not r["asks"])))
print("of a vote of the first sample=%d of them the same question=%d" % (sum(1 for r in second if r["vote_id"] in votes), sum(1 for r in second if (r["vote_id"], r["asks"]) in pairs)))
PY
