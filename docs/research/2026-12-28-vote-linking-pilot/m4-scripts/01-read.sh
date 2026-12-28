#!/bin/bash
# Plan birmingham-vote-linking-pilot, M4. The totals of the passage reader over the cached
# minutes of the three years, by year and by class. No database: the meetings and their
# classes are read from $RUN/out/meetings.txt (M1's listing), the minutes from $RUN/minutes.
# `read` prints totals only, no vote's reading, so the held meetings' texts are counted here
# and not read. Run from the worktree root: bash <this file>
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
echo "== the 18 clips this plan names (the author's figures are for these)"
venv/bin/python scripts/vote_pilot.py read --cache "$RUN/minutes" --clip 447 --clip 448 --clip 451 --clip 478 --clip 482 --clip 483 --clip 936 --clip 947 --clip 955 --clip 985 --clip 991 --clip 992 --clip 997 --clip 1008 --clip 1010 --clip 1559 --clip 1602 --clip 1611
echo "exit=$?"
echo "== the three fixtures"
venv/bin/python scripts/vote_pilot.py read --cache tests/fixtures/minutes/pilot
echo "exit=$?"
for y in 2010 2016 2022 all; do
  for cls in tuning held; do
    clips=$(awk -v y=$y -v cls=$cls '$2=="clip" && (y=="all" || substr($1,1,4)==y) {
        c=$5; if ((cls=="tuning" && c=="tuning") || (cls=="held" && (c=="held_out" || c=="reserve"))) print $3 }' "$RUN/out/meetings.txt" |
      while read -r c; do [ -f "$RUN/minutes/minutes-$c.txt" ] && printf -- "--clip %s " "$c"; done)
    echo "== $y $cls (held is held_out and reserve): the meetings of $RUN/out/meetings.txt whose minutes are cached"
    # shellcheck disable=SC2086
    venv/bin/python scripts/vote_pilot.py read --cache "$RUN/minutes" $clips
    echo "exit=$?"
  done
done
