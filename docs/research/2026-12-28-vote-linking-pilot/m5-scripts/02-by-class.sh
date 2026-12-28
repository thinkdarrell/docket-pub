#!/bin/bash
# no database: counts over the two passages files by year and class, numbers alone. No line of either file is printed.
set -u
RUN=/home/thinkdarrell/docket-pub-runs/vote-pilot
for f in tuning held; do
  echo "== passages-$f.jsonl: year, class, how paired"
  jq -r '[.meeting_date[0:4], .class, .paired] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, role"
  jq -r '[.meeting_date[0:4], .role] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, declaration read, declared result against the stored result"
  jq -r '[.meeting_date[0:4], (if .declared_text == null then "no declaration" else "declared" end), (if .declared_result == null then "no result" elif .declared_result == .result then "same" else "differs" end)] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, number read against the stored number"
  jq -r '[.meeting_date[0:4], (if .number != null and .resolution_number != null then (if .number == .resolution_number then "same" else "differs" end) elif .resolution_number != null then "stored and not read" elif .number != null then "read and not stored" else "neither" end)] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, the stored number against the number of the unit's document (the vote's own when it opens one)"
  jq -r -s 'INDEX(.vote_id) as $by | .[] | (if .unit_vote_id == null then null else $by[(.unit_vote_id|tostring)].number end) as $u | [.meeting_date[0:4], (if .resolution_number == null and $u == null then "neither" elif .resolution_number == null then "unit has a number, none stored" elif $u == null then "stored, the unit has none" elif .resolution_number == $u then "same" else "differs" end)] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, opens a document, has a unit, the unit is a stored vote"
  jq -r '[.meeting_date[0:4], (if .opens_document then "opens" else "opens nothing" end), (if .unit < 0 then "no unit" else "unit" end), (if .unit_vote_id == null then "no stored vote" else "stored vote" end)] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
  echo "== passages-$f.jsonl: year, votes with an active link"
  jq -r '[.meeting_date[0:4], (if (.item_ids | length) > 0 then "linked" else "no link" end)] | @tsv' "$RUN/out/passages-$f.jsonl" | sort | uniq -c
done
echo "== both files: votes with no unit, by role; votes with a stored number and none read, by whether they open a document and by role"
jq -r 'select(.unit < 0) | ["no unit", .role, (if .opens_document then "opens" else "opens nothing" end)] | @tsv' "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl" | sort | uniq -c
jq -r 'select(.resolution_number != null and .number == null) | ["stored and not read", (if .opens_document then "opens" else "opens nothing" end), .role] | @tsv' "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl" | sort | uniq -c
echo "== both files: votes that open a document and are not the consent agenda's, by whether a heading line was read"
jq -r 'select(.opens_document and .role != "consent_block") | (if (.heading_numbers | length) > 0 then "a heading" else "no heading" end)' "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl" | sort | uniq -c
echo "== both files: the votes paired by the first reading, by role and by whether their passage holds a tally that was not read"
jq -r 'select(.paired == "by the first reading") | [.meeting_date[0:4], .role, (if .unread_tallies > 0 then "unread tally" else "-" end)] | @tsv' "$RUN/out/passages-tuning.jsonl" "$RUN/out/passages-held.jsonl" | sort | uniq -c
