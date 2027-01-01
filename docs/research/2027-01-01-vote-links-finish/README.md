# Vote links, finished: the record of plans `birmingham-vote-passages`, `birmingham-vote-rematch` and `birmingham-vote-rulings`

The working record of steps 3 to 6 of the Birmingham vote-linking effort (`docs/research/2026-12-27-unlinked-votes-diagnosis/plan-outline.md`, revision 5), begun on 2027-01-01 from the operator's brief of that day (`briefs/01.md` of the operator's artifact "docket.pub big bets"; the brief is the operator's and is not copied here). It is input to and evidence of the three plans under `plans/active/`, which govern; `docs/specs/votes.md` owns present behaviour.

## Files

- `granicus-listing-2027-01-01.json`: the city's Granicus listing (`ViewPublisher.php?view_id=2`) as the authoring session read it once on 2027-01-01: 1,033 meetings, 1,032 of them clips with a digit id, with each clip's date, title, agenda and minutes addresses.
- `fetch_city_documents.py`: the script that fetched every clip's minutes PDF and agenda PDF into a cache outside the repository (`/home/user/docket-pub-runs/vote-links/cache/`, `minutes/` as `minutes-<clip>.txt` and `.pdf`, `agendas/` as `<clip>.txt` and `.pdf`), newest first, one request at a time, two seconds apart, beginning 2027-01-01 15:34 UTC. The city serves both (`bhamal.granicus.com` answered 200 on the first request). What it fetched and what it skipped is `fetch-log.txt` in that directory.
- `make_classes.py` and `meeting-classes.tsv`: the class of every clip by the pilot's arithmetic (decision `0165`), the split (`held` for `held_out` and `reserve`, `development` for `tuning`) and whether the held meeting is spent (`D289`). Written before any vote was read. Counts: 346 held and not spent, 169 held and spent, 515 development, 2 development twins. sha256 `8b0a54061cb32715e829c5a94efbf6f854ef1061bf76c9687c784cee097f5f18`. The 2023 meetings that Granicus never recorded (decision `0033`, non-digit ids) are not in the listing and get their class by the same arithmetic on their stored `external_id` when the export arrives.
- `conventions.txt`: how a reader answers a row of a blind sheet (plan `birmingham-vote-rulings`). sha256 `129e3b6e9d3d9f2ceb47eb45fa36e8b76c785ce8f1f84569fad7b675330596b0`, recorded before any sheet was built.
- `aids/`: the programs a reader runs (plan `birmingham-vote-rulings`, M2).
- `held/`: the readings of held meetings. Sealed: no session that designs or changes a rule, and not the directing session, opens anything in it; `scripts/vote_rulings.py score` reads it and prints counts.
- `standin/`: the stand-in database builder (plan `birmingham-vote-passages`, Decision Log): meetings from the listing, items from the cached agendas, votes from the cached minutes through the ingest's own `raw_votes_from_parse`. Its ids are its own; no figure from it is a score.
- `try-it/`: the operator's page (`index.html`, `data/status.json`, `data/rulings-<year>.json`), published as the artifact "Birmingham vote linking: try it" and republished after each milestone.
- Figures files named `<step>-figures-<date>.txt` as the milestones add them.

## Environment of the authoring session

A cloud container with no production access, no export and none of the operator's run directories; Python 3.13 (the repository asks 3.10; `./tools/verify` passed all seven checks on the untouched tree at `f8e49ea` in 506 s on four cores, over the 480 s budget line, which changes no exit status), PostgreSQL 16, tesseract installed for the OCR tests. The operator was asked on the page for a read-only export (`scripts/pilot_snapshot.py export`) and a way to read it.

## Found while fetching

- Twenty clips' minutes links serve a Microsoft Word binary file (`.doc`, the OLE `bjbj` marker), not a PDF: clips 1556, 1607, 1614, 1616, 1626, 1631, 1633, 1635, 1637, 1639, 1640, 1642, 1644, 1662, 1666, 1667 (2022 and 2023) and 1844, 1855, 1859, 1883 (2024 to 2026). The adapter's `fetch_minutes_text` returns None for a body that does not begin `%PDF-`, so production holds no minutes votes for these meetings and no vote of theirs is in the 10,520; the site shows them with no votes unless the video pipeline read some. Outside this effort's scope; a debt row is owed when `docs/DEBT.md` is next edited (the highest id is `D294`; the three plans reserve `D295` to `D306`). Fifty-two clips have no minutes link at all (recent meetings, and 2023 meetings with no minutes posted).
