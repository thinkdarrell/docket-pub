# The reading, batch by batch

One line per reader launched by the directing session (plan `birmingham-vote-rulings`, M5 on): the batch, the reader's letter and model, the rows it reported read, the rows whose note says unsure, and what was done with its file. Reader A was Fable until its allowance ran out on 2027-01-02 at 02:21 UTC and is Sonnet from 02:27 UTC on; reader B was Sonnet for the first batches of 2023 and the consent sample and is Opus from the set-aside decision of 2027-01-02 00:30 UTC on; reader C reads the rows A and B differ on. Each reader's closing report stands verbatim under `RUN/readings/reports/<name>.txt` (the run directory, outside the repository, `/home/user/docket-pub-runs/vote-links` on the authoring machine); a report names the reader's own lapses of order, which are not repeated here. A file set aside stands under `RUN/readings/set-aside/` with a `.why.txt`. `evidence_check.py` beside this file reads the call logs for the order of every batch. The merge of each year and split is in `RUN/readings/<year>/<split>/merge.log` or was printed when run; the held merges' counts are in the Progress of the plan.

Development and held are the meeting classes of `meeting-classes.tsv`; a held batch's rows, answers and quotations were not read by the directing session.

| year | split | batch | reader | model | rows read | unsure | disposition | report | launched (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | development | 2023-dev-1 | A | Fable | 64 of 64 | 0 | kept | Reader-A-2023-dev-1.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-1 | B | Sonnet | 64 of 64 | 0 | set aside whole; re-read | Reader-B-2023-dev-1.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-1 | B | Opus | 64 of 64 | 0 | the re-read | Reader-B-opus-2023-dev-1.txt | 2027-01-02 00:18 |
| 2023 | development | 2023-dev-2 | A | Fable | 63 of 63 | 0 | kept | Reader-A-2023-dev-2.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-2 | B | Sonnet | 63 of 63 | 1 | set aside whole; re-read | Reader-B-2023-dev-2.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-2 | B | Sonnet | 63 of 63 | 0 | the re-read | Reader-B-again-2023-dev-2.txt | 2027-01-02 00:17 |
| 2023 | development | 2023-dev-3 | A | Fable | 5 of 5 | 0 | kept | Reader-A-2023-dev-3.txt | 2027-01-02 00:13 |
| 2023 | development | 2023-dev-3 | B | Sonnet | 5 | 0 | kept | Reader-B-2023-dev-3.txt | 2027-01-02 00:13 |
| 2023 | held | 2023-held-1 | A | Fable | 31 of 31 | 0 | kept | Reader-A-2023-held-1.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-1 | B | Sonnet | 31 of 31 | 0 | set aside whole; re-read | Reader-B-2023-held-1.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-1 | B | Opus | 31 of 31 | 0 | the re-read | Reader-B-opus-2023-held-1.txt | 2027-01-02 00:18 |
| 2023 | held | 2023-held-2 | A | Fable | 39 of 39 | 1 | kept | Reader-A-2023-held-2.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-2 | B | Sonnet | 39 | 1 | set aside whole; re-read | Reader-B-2023-held-2.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-2 | B | Opus | 39 of 39 | 1 | the re-read | Reader-B-opus-2023-held-2.txt | 2027-01-02 00:18 |
| consent-sample | development | consent-sample-c1 | C | Fable | 1 | 0 | kept | Reader-C-consent-sample-row-100.txt | 2027-01-02 01:34 |
| consent-sample | development | consent-sample-dev-1 | A | Fable | 39 of 39 | 0 | kept | Reader-A-consent-sample-dev-1.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-1 | B | Sonnet | 39 of 39 | 1 | set aside whole; re-read | Reader-B-consent-sample-dev-1.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-1 | B | Opus | 39 of 39 | 0 | the re-read | Reader-B-opus-consent-sample-dev-1.txt | 2027-01-02 00:18 |
| consent-sample | development | consent-sample-dev-2 | A | Fable | 39 of 39 | 1 | kept | Reader-A-consent-sample-dev-2.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-2 | B | Sonnet | 36 of 39 | 1 | set aside whole; re-read | Reader-B-consent-sample-dev-2.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-2 | B | Opus | 39 of 39 | 4 | the re-read | Reader-B-opus-consent-sample-dev-2.txt | 2027-01-02 01:15 |
| consent-sample | development | consent-sample-dev-3 | A | Fable | 30 of 32 | 0 | kept | Reader-A-consent-sample-dev-3.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-3 | B | Sonnet | ? | 4 | kept | Reader-B-consent-sample-dev-3.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-3b | A | Fable | 2 of 2 | 1 | the rows an earlier reader left unread | Reader-A-consent-sample-dev-3b-rows-84-85.txt | 2027-01-02 01:15 |
| consent-sample | development | consent-sample-dev-3b | B | Opus | 2 | 1 | the rows an earlier reader left unread | Reader-B-opus-consent-sample-dev-3b-rows-84-85.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-1 | A | Fable | 37 of 37 | 6 | kept | Reader-A-2026-dev-1.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-1 | B | Opus | 37 of 37 | 4 | kept | Reader-B-opus-2026-dev-1.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-10 | A | Fable | 63 of 63 | 0 | kept | Reader-A-2026-dev-10.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-10 | B | Opus | 63 of 63 | 2 | kept | Reader-B-opus-2026-dev-10.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-11 | A | Fable | 4 of 4 | 0 | kept | Reader-A-2026-dev-11.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-11 | B | Opus | 4 | 0 | kept | Reader-B-opus-2026-dev-11.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-12 | A | Fable | 78 of 78 | 0 | kept | Reader-A-2026-dev-12.txt | 2027-01-02 01:19 |
| 2026 | development | 2026-dev-12 | B | Opus | 78 of 78 | 0 | kept | Reader-B-opus-2026-dev-12.txt | 2027-01-02 01:19 |
| 2026 | development | 2026-dev-2 | A | Fable | 4 of 4 | 0 | kept | Reader-A-2026-dev-2.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-2 | B | Opus | 4 | 0 | kept | Reader-B-opus-2026-dev-2.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-3 | A | Fable | 82 of 82 | 0 | kept | Reader-A-2026-dev-3.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-3 | B | Opus | 82 of 82 | 1 | kept | Reader-B-opus-2026-dev-3.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-4 | A | Fable | 38 of 38 | 0 | kept | Reader-A-2026-dev-4.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-4 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2026-dev-4.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-5 | A | Fable | 3 of 3 | 0 | kept | Reader-A-2026-dev-5.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-5 | B | Opus | 3 | 0 | kept | Reader-B-opus-2026-dev-5.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-6 | A | Fable | 40 of 40 | 1 | kept | Reader-A-2026-dev-6.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-6 | B | Opus | 40 | 1 | kept | Reader-B-opus-2026-dev-6.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-6b | A | Sonnet | 1 | 0 | row 201 read again under the current conventions | Reader-A-sonnet-2026-dev-6b-row-201.txt | 2027-01-02 02:29 |
| 2026 | development | 2026-dev-6b | B | Opus | 1 | 0 | row 201 read again under the current conventions | Reader-B-opus-2026-dev-6b-row-201.txt | 2027-01-02 02:29 |
| 2026 | development | 2026-dev-7 | A | Fable | 47 of 47 | 0 | kept | Reader-A-2026-dev-7.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-7 | B | Opus | 47 of 47 | 1 | kept | Reader-B-opus-2026-dev-7.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-8 | A | Fable | 20 of 20 | 0 | kept | Reader-A-2026-dev-8.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-8 | B | Opus | 20 of 20 | 0 | kept | Reader-B-opus-2026-dev-8.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-9 | A | Fable | 81 of 81 | 0 | kept | Reader-A-2026-dev-9.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-9 | B | Opus | 81 of 81 | 0 | kept | Reader-B-opus-2026-dev-9.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-c1 | C | Fable | 1 | 1 | kept | Reader-C-2026-dev-row-415.txt | 2027-01-02 01:34 |
| 2026 | held | 2026-held-1 | A | Fable | 35 of 35 | 0 | kept | Reader-A-2026-held-1.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-1 | B | Opus | 35 | 0 | kept | Reader-B-opus-2026-held-1.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-2 | A | Fable | 37 of 37 | 0 | kept | Reader-A-2026-held-2.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-2 | B | Opus | 37 of 37 | 0 | kept | Reader-B-opus-2026-held-2.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-3 | A | Fable | 39 of 39 | 0 | kept | Reader-A-2026-held-3.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-3 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2026-held-3.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-4 | A | Fable | 18 of 18 | 0 | kept | Reader-A-2026-held-4.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-4 | B | Opus | 18 of 18 | 0 | kept | Reader-B-opus-2026-held-4.txt | 2027-01-02 01:19 |
| 2025 | development | 2025-dev-1 | A | Fable | 32 of 32 | 1 | kept | Reader-A-2025-dev-1.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-1 | B | Opus | 32 of 32 | 1 | kept | Reader-B-opus-2025-dev-1.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-2 | A | Fable | 39 of 39 | 1 | kept | Reader-A-2025-dev-2.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-2 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2025-dev-2.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-3 | A | Fable | 38 of 38 | 1 | kept | Reader-A-2025-dev-3.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-3 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2025-dev-3.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-4 | A | Fable | 3 | 0 | kept | Reader-A-2025-dev-4.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-4 | B | Opus | 3 of 3 | 0 | kept | Reader-B-opus-2025-dev-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-1 | A | Fable | 40 of 40 | 0 | kept | Reader-A-2025-held-1.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-1 | B | Opus | 40 | 0 | kept | Reader-B-opus-2025-held-1.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-2 | A | Fable | 35 of 35 | 2 | kept | Reader-A-2025-held-2.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-2 | B | Opus | 35 of 35 | 2 | kept | Reader-B-opus-2025-held-2.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-3 | A | Fable | 39 of 39 | 0 | kept | Reader-A-2025-held-3.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-3 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2025-held-3.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-4 | A | Fable | 30 of 30 | 3 | kept | Reader-A-2025-held-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-4 | B | Opus | 30 of 30 | 2 | kept | Reader-B-opus-2025-held-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | A | Fable | 33 of 33 | 0 | kept | Reader-A-2025-held-5.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | B | Opus | 33 of 33 | 0 | set aside whole; re-read | Reader-B-opus-2025-held-5.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | B | Opus | 33 of 33 | 0 | the re-read | Reader-B-opus-again-2025-held-5.txt | 2027-01-02 01:38 |
| 2025 | held | 2025-held-6 | A | Fable | 18 of 18 | 1 | kept | Reader-A-2025-held-6.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-6 | B | Opus | 18 of 18 | 1 | kept | Reader-B-opus-2025-held-6.txt | 2027-01-02 01:33 |
| 2024 | development | 2024-dev-1 | A | Fable | 25 of 25 | 0 | kept | Reader-A-2024-dev-1.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-1 | B | Opus | 25 of 25 | 0 | kept | Reader-B-opus-2024-dev-1.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-2 | A | Fable | 39 of 39 | 17 | kept | Reader-A-2024-dev-2.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-2 | B | Opus | 39 of 39 | 16 | kept | Reader-B-opus-2024-dev-2.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-3 | A | Fable | 40 of 40 | 0 | kept | Reader-A-2024-dev-3.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-3 | B | Opus | 40 | 0 | kept | Reader-B-opus-2024-dev-3.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-4 | A | Fable | 54 of 54 | 0 | kept | Reader-A-2024-dev-4.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-4 | B | Opus | 54 of 54 | 0 | kept | Reader-B-opus-2024-dev-4.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-5 | A | Fable | 61 of 61 | 0 | kept | Reader-A-2024-dev-5.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-5 | B | Opus | 61 of 61 | 0 | kept | Reader-B-opus-2024-dev-5.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-6 | A | Fable | 36 of 36 | 4 | kept | Reader-A-2024-dev-6.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-6 | B | Opus | 36 of 36 | 4 | kept | Reader-B-opus-2024-dev-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-1 | A | Fable | 36 of 36 | 3 | kept | Reader-A-2024-held-1.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-1 | B | Opus | 36 of 36 | 0 | kept | Reader-B-opus-2024-held-1.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-2 | A | Fable | 33 of 33 | 0 | kept | Reader-A-2024-held-2.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-2 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2024-held-2.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-3 | A | Fable | 33 of 33 | 1 | kept | Reader-A-2024-held-3.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-3 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2024-held-3.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-4 | A | Fable | 39 of 39 | 2 | kept | Reader-A-2024-held-4.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-4 | B | Opus | 39 of 39 | 1 | kept | Reader-B-opus-2024-held-4.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-5 | A | Fable | 40 of 40 | 3 | kept | Reader-A-2024-held-5.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-5 | B | Opus | 40 of 40 | 2 | kept | Reader-B-opus-2024-held-5.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-6 | A | Fable | 29 of 29 | 0 | kept | Reader-A-2024-held-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-6 | B | Opus | 29 of 29 | 0 | kept | Reader-B-opus-2024-held-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-c1 | C | Fable | 3 of 3 | 3 | kept | Reader-C-2024-held-rows-131-162-165.txt | 2027-01-02 01:53 |
| 2022 | development | 2022-dev-1 | A | Fable | 39 of 39 | 0 | kept | Reader-A-2022-dev-1.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-1 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2022-dev-1.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-2 | A | Fable | 27 of 27 | 0 | kept | Reader-A-2022-dev-2.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-2 | B | Opus | 27 of 27 | 0 | kept | Reader-B-opus-2022-dev-2.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-3 | A | Fable | 26 of 26 | 0 | kept | Reader-A-2022-dev-3.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-3 | B | Opus | 26 of 26 | 0 | kept | Reader-B-opus-2022-dev-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | A | Fable | 39 of 39 | 4 | kept | Reader-A-2022-held-1.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | B | Opus | 39 of 39 | 2 | set aside whole; re-read | Reader-B-opus-2022-held-1.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | B | Opus | 39 of 39 | 4 | kept; rows 3 and 4 lifted out and re-read as 2022-held-1b | Reader-B-opus-again-2022-held-1.txt | 2027-01-02 01:57 |
| 2022 | held | 2022-held-1b | B | Opus | 2 | 0 | the lifted rows' fresh reading (rows 3 and 4) | Reader-B-opus-2022-held-1b-rows-3-4.txt | 2027-01-02 02:05 |
| 2022 | held | 2022-held-2 | A | Fable | 40 of 40 | 4 | kept | Reader-A-2022-held-2.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-2 | B | Opus | 40 of 40 | 4 | kept | Reader-B-opus-2022-held-2.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | A | Fable | 39 of 39 | 5 | kept | Reader-A-2022-held-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | B | Opus | 39 of 39 | 1 | set aside whole; re-read | Reader-B-opus-2022-held-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | B | Opus | 39 of 39 | 1 | the re-read | Reader-B-opus-again-2022-held-3.txt | 2027-01-02 01:56 |
| 2022 | held | 2022-held-4 | A | Fable | 38 of 38 | 0 | kept | Reader-A-2022-held-4.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-4 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2022-held-4.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-5 | A | Fable | 39 of 39 | 0 | kept | Reader-A-2022-held-5.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-5 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2022-held-5.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-6 | A | Fable | 33 of 33 | 0 | kept | Reader-A-2022-held-6.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-6 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2022-held-6.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-7 | A | Fable | 11 of 11 | 0 | kept | Reader-A-2022-held-7.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-7 | B | Opus | 11 of 11 | 0 | kept | Reader-B-opus-2022-held-7.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-c1 | C | Fable | 2 | 2 | kept | Reader-C-2022-held-rows-47-48.txt | 2027-01-02 02:08 |
| 2021 | development | 2021-dev-1 | A | Fable | 40 of 40 | 3 | kept | Reader-A-2021-dev-1.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-1 | B | Opus | 40 of 40 | 0 | set aside whole; re-read | Reader-B-opus-2021-dev-1.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-1 | B | Opus | 40 of 40 | 0 | the re-read | Reader-B-opus-again-2021-dev-1.txt | 2027-01-02 02:01 |
| 2021 | development | 2021-dev-2 | A | Fable | 20 of 20 | 4 | kept | Reader-A-2021-dev-2.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-2 | B | Opus | 20 of 20 | 4 | kept | Reader-B-opus-2021-dev-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-1 | A | Fable | 30 of 30 | 1 | kept | Reader-A-2021-held-1.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-1 | B | Opus | 30 of 30 | 1 | kept | Reader-B-opus-2021-held-1.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-2 | A | Fable | 38 of 38 | 0 | kept | Reader-A-2021-held-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-2 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2021-held-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-3 | A | Fable | 33 of 33 | 1 | kept | Reader-A-2021-held-3.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-3 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2021-held-3.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-4 | A | Fable | 37 of 37 | 2 | kept | Reader-A-2021-held-4.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-4 | B | Opus | 37 of 37 | 0 | kept | Reader-B-opus-2021-held-4.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | A | Fable | 38 of 38 | 0 | kept | Reader-A-2021-held-5.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | B | Opus | 38 of 38 | 0 | set aside whole; re-read | Reader-B-opus-2021-held-5.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | B | Opus | 38 of 38 | 0 | the re-read | Reader-B-opus-again-2021-held-5.txt | 2027-01-02 02:01 |
| 2021 | held | 2021-held-6 | A | Fable | 22 of 22 | 0 | kept | Reader-A-2021-held-6.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-6 | B | Opus | 22 of 22 | 0 | set aside whole; re-read | Reader-B-opus-2021-held-6.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-6 | B | Opus | 22 of 22 | 0 | the re-read | Reader-B-opus-again-2021-held-6.txt | 2027-01-02 02:01 |
| consent-sample | held | consent-sample-held-1 | A | Fable | 40 of 40 | 0 | kept | Reader-A-consent-sample-held-1.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-1 | B | Opus | 40 of 40 | 0 | kept | Reader-B-opus-consent-sample-held-1.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-2 | A | Fable | 40 of 40 | 0 | kept | Reader-A-consent-sample-held-2.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-2 | B | Opus | 40 | 0 | kept | Reader-B-opus-consent-sample-held-2.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-3 | A | Fable | 22 of 22 | 0 | kept | Reader-A-consent-sample-held-3.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-3 | B | Opus | 22 of 22 | 0 | kept | Reader-B-opus-consent-sample-held-3.txt | 2027-01-02 01:57 |
| 2020 | development | 2020-dev-1 | A | Fable | 39 of 39 | 1 | kept | Reader-A-2020-dev-1.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-1 | B | Opus | 39 | 0 | kept | Reader-B-opus-2020-dev-1.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-2 | A | Fable | 35 of 35 | 2 | kept | Reader-A-2020-dev-2.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-2 | B | Opus | 35 of 35 | 6 | kept | Reader-B-opus-2020-dev-2.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-3 | A | Fable | 33 of 33 | 8 | kept | Reader-A-2020-dev-3.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-3 | B | Opus | 33 | 0 | kept | Reader-B-opus-2020-dev-3.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-4 | A | Fable | 39 of 39 | 9 | kept | Reader-A-2020-dev-4.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-4 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2020-dev-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-1 | A | Fable | 33 of 33 | 0 | kept | Reader-A-2020-held-1.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-1 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2020-held-1.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-2 | A | Fable | 27 of 27 | 1 | kept | Reader-A-2020-held-2.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-2 | B | Opus | 27 of 27 | 0 | kept | Reader-B-opus-2020-held-2.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-3 | A | Fable | 38 of 38 | 0 | kept | Reader-A-2020-held-3.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-3 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2020-held-3.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-4 | A | Fable | 31 of 31 | 0 | kept | Reader-A-2020-held-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-4 | B | Opus | 31 of 31 | 0 | kept | Reader-B-opus-2020-held-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-5 | A | Fable | 20 of 20 | 2 | kept | Reader-A-2020-held-5.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-5 | B | Opus | 20 | 2 | kept | Reader-B-opus-2020-held-5.txt | 2027-01-02 02:06 |
| 2019 | development | 2019-dev-1 | A | Fable | 7 of 33 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-dev-1.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-1 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2019-dev-1.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-1b | A | Sonnet | 26 of 26 | 0 | the rows an earlier reader left unread | Reader-A-sonnet-2019-dev-1b.txt | 2027-01-02 02:28 |
| 2019 | development | 2019-dev-2 | A | Fable | 12 of 40 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-dev-2.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-2 | B | Opus | 40 | 0 | kept | Reader-B-opus-2019-dev-2.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-2b | A | Sonnet | 28 of 28 | 1 | the rows an earlier reader left unread | Reader-A-sonnet-2019-dev-2b.txt | 2027-01-02 02:28 |
| 2019 | development | 2019-dev-3 | A | Fable | 13 of 37 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-dev-3.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-3 | B | Opus | 37 of 37 | 2 | kept | Reader-B-opus-2019-dev-3.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-3b | A | Sonnet | 32 of 32 | 1 | the rows an earlier reader left unread | Reader-A-sonnet-2019-dev-3b.txt | 2027-01-02 02:28 |
| 2019 | development | 2019-dev-4 | A | Fable | 23 of 31 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-dev-4.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-4 | B | Opus | 31 | 1 | kept | Reader-B-opus-2019-dev-4.txt | 2027-01-02 02:16 |
| 2019 | development | 2019-dev-c1 | C | Opus | 5 of 5 | 1 | kept | Reader-C-opus-2019-dev-rows-46-49-98.txt | 2027-01-02 02:35 |
| 2019 | held | 2019-held-1 | A | Fable | 6 of 34 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-held-1.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-1 | B | Opus | 34 of 34 | 0 | kept | Reader-B-opus-2019-held-1.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-1b | A | Sonnet | 28 of 28 | 0 | kept but for the rows lifted (item list seen cut short) | Reader-A-sonnet-2019-held-1b.txt | 2027-01-02 02:35 |
| 2019 | held | 2019-held-1c | A | Sonnet | 3 | 0 | rows read again: the first reader had seen the item list cut short | Reader-A-sonnet-2019-held-1c-rows-32-34.txt | 2027-01-02 02:42 |
| 2019 | held | 2019-held-2 | A | Fable | 0 of 34 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-held-2.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-2 | B | Opus | 34 of 34 | 3 | kept | Reader-B-opus-2019-held-2.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-2b | A | Sonnet | 34 of 34 | 3 | the rows an earlier reader left unread | Reader-A-sonnet-2019-held-2b.txt | 2027-01-02 02:35 |
| 2019 | held | 2019-held-3 | A | Fable | 13 of 30 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-held-3.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-3 | B | Opus | 30 of 30 | 0 | kept | Reader-B-opus-2019-held-3.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-3b | A | Sonnet | 25 of 25 | 0 | the rows an earlier reader left unread | Reader-A-sonnet-2019-held-3b.txt | 2027-01-02 02:35 |
| 2019 | held | 2019-held-4 | A | Fable | 11 of 39 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-held-4.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-4 | B | Opus | 39 | 0 | kept | Reader-B-opus-2019-held-4.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-4b | A | Sonnet | 28 of 28 | 0 | the rows an earlier reader left unread | Reader-A-sonnet-2019-held-4b.txt | 2027-01-02 02:35 |
| 2019 | held | 2019-held-5 | A | Fable | 8 of 16 |  | stopped by the model's allowance; the rows it wrote are kept on its call log alone, the rest read as the b batches | Reader-A-2019-held-5.txt | 2027-01-02 02:16 |
| 2019 | held | 2019-held-5 | B | Opus | 16 of 16 | 0 | kept | Reader-B-opus-2019-held-5.txt | 2027-01-02 02:16 |
| 2018 | development | 2018-dev-1 | A | Sonnet | 40 | 0 | kept | Reader-A-sonnet-2018-dev-1.txt | 2027-01-02 02:35 |
| 2018 | development | 2018-dev-1 | B | Opus | 40 of 40 | 0 | kept | Reader-B-opus-2018-dev-1.txt | 2027-01-02 02:29 |
| 2018 | development | 2018-dev-2 | A | Sonnet | 51 | 0 | kept | Reader-A-sonnet-2018-dev-2.txt | 2027-01-02 02:35 |
| 2018 | development | 2018-dev-2 | B | Opus | 51 of 51 | 0 | kept | Reader-B-opus-2018-dev-2.txt | 2027-01-02 02:29 |
| 2018 | held | 2018-held-1 | A | Sonnet | 34 of 34 | 4 | kept | Reader-A-sonnet-2018-held-1.txt | 2027-01-02 02:35 |
| 2018 | held | 2018-held-1 | B | Opus | 34 of 34 | 4 | kept | Reader-B-opus-2018-held-1.txt | 2027-01-02 02:29 |
| 2018 | held | 2018-held-2 | A | Sonnet | 35 of 35 | 1 | kept but for the rows lifted (item list seen cut short) | Reader-A-sonnet-2018-held-2.txt | 2027-01-02 02:35 |
| 2018 | held | 2018-held-2 | B | Opus | 35 of 35 | 5 | kept | Reader-B-opus-2018-held-2.txt | 2027-01-02 02:29 |
| 2018 | held | 2018-held-2b | A | Sonnet | 6 | 0 | rows read again: the first reader had seen the item list cut short | Reader-A-sonnet-2018-held-2b.txt | 2027-01-02 02:41 |
| 2018 | held | 2018-held-3 | A | Sonnet | 36 of 36 | 0 | kept | Reader-A-sonnet-2018-held-3.txt | 2027-01-02 02:35 |
| 2018 | held | 2018-held-3 | B | Opus | 36 | 0 | kept | Reader-B-opus-2018-held-3.txt | 2027-01-02 02:29 |
| 2018 | held | 2018-held-4 | A | Sonnet | 39 | 0 | kept | Reader-A-sonnet-2018-held-4.txt | 2027-01-02 02:35 |
| 2018 | held | 2018-held-4 | B | Opus | 39 of 39 | 2 | kept | Reader-B-opus-2018-held-4.txt | 2027-01-02 02:29 |
| 2018 | held | 2018-held-5 | A | Sonnet | 46 | 1 | kept | Reader-A-sonnet-2018-held-5.txt | 2027-01-02 02:35 |
| 2018 | held | 2018-held-5 | B | Opus | 46 of 46 | 3 | kept | Reader-B-opus-2018-held-5.txt | 2027-01-02 02:29 |

## 2008 to 2017, and rows read again

Run as workflows from 2027-01-02 05:45 UTC: reader A is Sonnet, B is Opus, C reads the rows they differ on. Each reader's report is structured: counts, times, lapses in words, and the numbers of the rows written before their minutes were looked at, answered from an item list cut short, or whose left-out middle was not read; the reports stand under `RUN/readings/reports/<reader>-<batch>.json`. Batches ending `-r` and `-v1` hold the older years' rows so named, or found by program, read again by a fresh reader of the same letter; batches ending `-u` are the 69 rows of 2018 to 2026 whose middle neither reader had opened. The merges are in the plan's Progress.

| year | split | batch | reader | model | rows read | unsure | what was done | launched (UTC) |
|---|---|---|---|---|---|---|---|---|
| 2025 | development | 2025-dev-u | B | Opus | 3 of 3 | 0 | kept | 2027-01-02 06:32 |
| 2025 | held | 2025-held-u | B | Opus | 13 of 13 | 0 | kept | 2027-01-02 06:33 |
| 2024 | development | 2024-dev-u | B | Opus | 2 of 2 | 0 | kept | 2027-01-02 06:32 |
| 2024 | held | 2024-held-u | B | Opus | 3 of 3 | 0 | kept | 2027-01-02 06:32 |
| 2023 | held | 2023-held-u | B | Opus | 8 of 8 | 0 | kept | 2027-01-02 06:31 |
| 2022 | held | 2022-held-u | B | Opus | 6 of 6 | 0 | kept | 2027-01-02 06:31 |
| 2021 | held | 2021-held-u | B | Opus | 5 of 5 | 0 | kept | 2027-01-02 06:31 |
| 2020 | development | 2020-dev-u | B | Opus | 7 of 7 | 0 | kept | 2027-01-02 06:31 |
| 2020 | held | 2020-held-u | B | Opus | 15 of 15 | 0 | kept | 2027-01-02 06:31 |
| 2019 | held | 2019-held-u | B | Opus | 3 of 3 | 0 | kept | 2027-01-02 06:31 |
| 2018 | development | 2018-dev-u | B | Opus | 2 of 2 | 0 | kept | 2027-01-02 06:31 |
| 2018 | held | 2018-held-u | B | Opus | 2 of 2 | 0 | kept | 2027-01-02 06:31 |
| 2017 | development | 2017-dev-1 | A | Sonnet | 48 of 48 | 6 | rows it named read again: 6 | 2027-01-02 05:49 |
| 2017 | development | 2017-dev-1 | B | Opus | 48 of 48 | 0 | kept | 2027-01-02 05:49 |
| 2017 | development | 2017-dev-2 | A | Sonnet | 49 of 49 | 0 | rows it named read again: 1 | 2027-01-02 05:51 |
| 2017 | development | 2017-dev-2 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 05:52 |
| 2017 | development | 2017-dev-3 | A | Sonnet | 12 of 12 | 1 | kept | 2027-01-02 05:52 |
| 2017 | development | 2017-dev-3 | B | Opus | 12 of 12 | 0 | kept | 2027-01-02 05:52 |
| 2017 | development | 2017-dev-r | A | Sonnet | 10 of 10 | 0 | kept | 2027-01-02 06:26 |
| 2017 | development | 2017-dev-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2017 | held | 2017-held-1 | A | Sonnet | 42 of 42 | 1 | rows it named read again: 2 | 2027-01-02 05:45 |
| 2017 | held | 2017-held-1 | B | Opus | 42 of 42 | 0 | kept | 2027-01-02 05:45 |
| 2017 | held | 2017-held-2 | A | Sonnet | 50 of 50 | 11 | kept | 2027-01-02 05:45 |
| 2017 | held | 2017-held-2 | B | Opus | 50 of 50 | 5 | rows it named read again: 2 | 2027-01-02 05:45 |
| 2017 | held | 2017-held-3 | A | Sonnet | 44 of 44 | 4 | rows it named read again: 1 | 2027-01-02 05:45 |
| 2017 | held | 2017-held-3 | B | Opus | 44 of 44 | 5 | kept | 2027-01-02 05:45 |
| 2017 | held | 2017-held-4 | A | Sonnet | 29 of 29 | 0 | kept | 2027-01-02 05:45 |
| 2017 | held | 2017-held-4 | B | Opus | 29 of 29 | 0 | kept | 2027-01-02 05:45 |
| 2017 | held | 2017-held-r | A | Sonnet | 6 of 6 | 0 | kept | 2027-01-02 06:26 |
| 2017 | held | 2017-held-r | B | Opus | 2 of 2 | 0 | kept | 2027-01-02 06:26 |
| 2016 | development | 2016-dev-1 | A | Sonnet | 45 of 45 | 7 | kept | 2027-01-02 05:46 |
| 2016 | development | 2016-dev-1 | B | Opus | 45 of 45 | 6 | kept | 2027-01-02 05:46 |
| 2016 | development | 2016-dev-2 | A | Sonnet | 47 of 47 | 1 | rows it named read again: 3 | 2027-01-02 05:54 |
| 2016 | development | 2016-dev-2 | B | Opus | 47 of 47 | 0 | kept | 2027-01-02 05:54 |
| 2016 | development | 2016-dev-3 | A | Sonnet | 19 of 19 | 1 | kept | 2027-01-02 05:54 |
| 2016 | development | 2016-dev-3 | B | Opus | 19 of 19 | 0 | kept | 2027-01-02 05:54 |
| 2016 | development | 2016-dev-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2016 | held | 2016-held-1 | A | Sonnet | 46 of 46 | 3 | rows it named read again: 4 | 2027-01-02 05:46 |
| 2016 | held | 2016-held-1 | B | Opus | 46 of 46 | 5 | kept | 2027-01-02 05:46 |
| 2016 | held | 2016-held-2 | A | Sonnet | 50 of 50 | 3 | kept | 2027-01-02 05:46 |
| 2016 | held | 2016-held-2 | B | Opus | 50 of 50 | 3 | kept | 2027-01-02 05:46 |
| 2016 | held | 2016-held-3 | A | Sonnet | 52 of 52 | 3 | kept | 2027-01-02 05:46 |
| 2016 | held | 2016-held-3 | B | Opus | 52 of 52 | 2 | kept | 2027-01-02 05:46 |
| 2016 | held | 2016-held-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2015 | development | 2015-dev-1 | A | Sonnet | 44 of 44 | 0 | kept | 2027-01-02 05:53 |
| 2015 | development | 2015-dev-1 | B | Opus | 44 of 44 | 0 | kept | 2027-01-02 05:53 |
| 2015 | development | 2015-dev-2 | A | Sonnet | 50 of 50 | 3 | rows it named read again: 3 | 2027-01-02 05:53 |
| 2015 | development | 2015-dev-2 | B | Opus | 50 of 50 | 1 | kept | 2027-01-02 05:54 |
| 2015 | development | 2015-dev-3 | A | Sonnet | 45 of 45 | 4 | kept | 2027-01-02 05:54 |
| 2015 | development | 2015-dev-3 | B | Opus | 45 of 45 | 2 | kept | 2027-01-02 05:54 |
| 2015 | development | 2015-dev-4 | A | Sonnet | 25 of 25 | 0 | kept | 2027-01-02 05:58 |
| 2015 | development | 2015-dev-4 | B | Opus | 25 of 25 | 1 | kept | 2027-01-02 06:00 |
| 2015 | development | 2015-dev-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2015 | held | 2015-held-1 | A | Sonnet | 46 of 46 | 2 | rows it named read again: 5 | 2027-01-02 05:46 |
| 2015 | held | 2015-held-1 | B | Opus | 46 of 46 | 0 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-2 | A | Sonnet | 39 of 39 | 0 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-2 | B | Opus | 39 of 39 | 0 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-3 | A | Sonnet | 43 of 43 | 0 | rows it named read again: 6 | 2027-01-02 05:46 |
| 2015 | held | 2015-held-3 | B | Opus | 43 of 43 | 0 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-4 | A | Sonnet | 46 of 46 | 3 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-4 | B | Opus | 46 of 46 | 2 | kept | 2027-01-02 05:46 |
| 2015 | held | 2015-held-5 | A | Sonnet | 34 of 34 | 0 | rows it named read again: 11 | 2027-01-02 05:52 |
| 2015 | held | 2015-held-5 | B | Opus | 34 of 34 | 1 | kept | 2027-01-02 05:52 |
| 2015 | held | 2015-held-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2014 | development | 2014-dev-1 | A | Sonnet | 48 of 48 | 0 | rows it named read again: 4 | 2027-01-02 06:02 |
| 2014 | development | 2014-dev-1 | B | Opus | 48 of 48 | 0 | kept | 2027-01-02 06:02 |
| 2014 | development | 2014-dev-2 | A | Sonnet | 43 of 43 | 4 | rows it named read again: 24 | 2027-01-02 06:02 |
| 2014 | development | 2014-dev-2 | B | Opus | 43 of 43 | 4 | kept | 2027-01-02 06:02 |
| 2014 | development | 2014-dev-3 | A | Sonnet | 40 of 40 | 3 | kept | 2027-01-02 06:04 |
| 2014 | development | 2014-dev-3 | B | Opus | 40 of 40 | 4 | kept | 2027-01-02 06:05 |
| 2014 | development | 2014-dev-4 | A | Sonnet | 41 of 41 | 3 | kept | 2027-01-02 06:07 |
| 2014 | development | 2014-dev-4 | B | Opus | 41 of 41 | 1 | kept | 2027-01-02 06:08 |
| 2014 | development | 2014-dev-5 | A | Sonnet | 43 of 43 | 1 | kept | 2027-01-02 06:09 |
| 2014 | development | 2014-dev-5 | B | Opus | 43 of 43 | 5 | kept | 2027-01-02 06:09 |
| 2014 | development | 2014-dev-6 | A | Sonnet | 50 of 50 | 0 | rows it named read again: 2 | 2027-01-02 06:10 |
| 2014 | development | 2014-dev-6 | B | Opus | 50 of 50 | 0 | kept | 2027-01-02 06:10 |
| 2014 | development | 2014-dev-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2014 | held | 2014-held-1 | A | Sonnet | 49 of 49 | 4 | kept | 2027-01-02 05:55 |
| 2014 | held | 2014-held-1 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 05:55 |
| 2014 | held | 2014-held-2 | A | Sonnet | 39 of 39 | 1 | kept | 2027-01-02 05:55 |
| 2014 | held | 2014-held-2 | B | Opus | 39 of 39 | 0 | kept | 2027-01-02 05:55 |
| 2014 | held | 2014-held-3 | A | Sonnet | 48 of 48 | 7 | rows it named read again: 3 | 2027-01-02 05:57 |
| 2014 | held | 2014-held-3 | B | Opus | 48 of 48 | 1 | kept | 2027-01-02 05:57 |
| 2014 | held | 2014-held-4 | A | Sonnet | 40 of 40 | 0 | rows it named read again: 10 | 2027-01-02 06:01 |
| 2014 | held | 2014-held-4 | B | Opus | 40 of 40 | 1 | kept | 2027-01-02 06:01 |
| 2014 | held | 2014-held-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2013 | development | 2013-dev-1 | A | Sonnet | 49 of 49 | 0 | kept | 2027-01-02 06:02 |
| 2013 | development | 2013-dev-1 | B | Opus | 49 of 49 | 1 | kept | 2027-01-02 06:03 |
| 2013 | development | 2013-dev-2 | A | Sonnet | 25 of 25 | 0 | rows it named read again: 5 | 2027-01-02 06:03 |
| 2013 | development | 2013-dev-2 | B | Opus | 25 of 25 | 0 | kept | 2027-01-02 06:04 |
| 2013 | development | 2013-dev-r | A | Sonnet | 5 of 5 | 0 | kept | 2027-01-02 06:26 |
| 2013 | held | 2013-held-1 | A | Sonnet | 34 of 34 | 0 | kept | 2027-01-02 05:54 |
| 2013 | held | 2013-held-1 | B | Opus | 34 of 34 | 0 | kept | 2027-01-02 05:54 |
| 2013 | held | 2013-held-2 | A | Sonnet | 50 of 50 | 0 | rows it named read again: 1 | 2027-01-02 05:55 |
| 2013 | held | 2013-held-2 | B | Opus | 50 of 50 | 0 | kept | 2027-01-02 05:55 |
| 2013 | held | 2013-held-3 | A | Sonnet | 42 of 42 | 0 | rows it named read again: 2 | 2027-01-02 05:57 |
| 2013 | held | 2013-held-3 | B | Opus | 42 of 42 | 0 | kept | 2027-01-02 05:57 |
| 2013 | held | 2013-held-4 | A | Sonnet | 49 of 49 | 0 | rows it named read again: 2 | 2027-01-02 05:59 |
| 2013 | held | 2013-held-4 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 06:00 |
| 2013 | held | 2013-held-5 | A | Sonnet | 29 of 29 | 0 | kept | 2027-01-02 06:00 |
| 2013 | held | 2013-held-5 | B | Opus | 29 of 29 | 0 | kept | 2027-01-02 06:01 |
| 2013 | held | 2013-held-r | A | Sonnet | 5 of 5 | 0 | kept | 2027-01-02 06:26 |
| 2012 | development | 2012-dev-1 | A | Sonnet | 37 of 37 | 1 | kept | 2027-01-02 06:06 |
| 2012 | development | 2012-dev-1 | B | Opus | 37 of 37 | 1 | kept | 2027-01-02 06:06 |
| 2012 | development | 2012-dev-2 | A | Sonnet | 43 of 43 | 2 | rows it named read again: 3 | 2027-01-02 06:08 |
| 2012 | development | 2012-dev-2 | B | Opus | 43 of 43 | 0 | kept | 2027-01-02 06:08 |
| 2012 | development | 2012-dev-3 | A | Sonnet | 45 of 45 | 0 | kept | 2027-01-02 06:09 |
| 2012 | development | 2012-dev-3 | B | Opus | 45 of 45 | 0 | kept | 2027-01-02 06:09 |
| 2012 | development | 2012-dev-4 | A | Sonnet | 56 of 56 | 0 | rows it named read again: 1 | 2027-01-02 06:10 |
| 2012 | development | 2012-dev-4 | B | Opus | 56 of 56 | 1 | kept | 2027-01-02 06:12 |
| 2012 | held | 2012-held-1 | A | Sonnet | 40 of 40 | 0 | kept | 2027-01-02 06:00 |
| 2012 | held | 2012-held-1 | B | Opus | 40 of 40 | 0 | kept | 2027-01-02 06:00 |
| 2012 | held | 2012-held-2 | A | Sonnet | 49 of 49 | 4 | kept | 2027-01-02 06:01 |
| 2012 | held | 2012-held-2 | B | Opus | 49 of 49 | 1 | kept | 2027-01-02 06:01 |
| 2012 | held | 2012-held-3 | A | Sonnet | 43 of 43 | 0 | rows it named read again: 1 | 2027-01-02 06:01 |
| 2012 | held | 2012-held-3 | B | Opus | 43 of 43 | 0 | kept | 2027-01-02 06:02 |
| 2012 | held | 2012-held-4 | A | Sonnet | 51 of 51 | 0 | kept | 2027-01-02 06:02 |
| 2012 | held | 2012-held-4 | B | Opus | 51 of 51 | 0 | kept | 2027-01-02 06:04 |
| 2012 | held | 2012-held-v1 | A | Sonnet | no report |  |  | 2027-01-02 06:38 |
| 2011 | development | 2011-dev-1 | A | Sonnet | 40 of 40 | 4 | kept | 2027-01-02 06:11 |
| 2011 | development | 2011-dev-1 | B | Opus | 40 of 40 | 4 | kept | 2027-01-02 06:11 |
| 2011 | development | 2011-dev-2 | A | Sonnet | 41 of 41 | 0 | kept | 2027-01-02 06:13 |
| 2011 | development | 2011-dev-2 | B | Opus | 41 of 41 | 12 | kept | 2027-01-02 06:14 |
| 2011 | development | 2011-dev-3 | A | Sonnet | 31 of 31 | 2 | kept | 2027-01-02 06:15 |
| 2011 | development | 2011-dev-3 | B | Opus | 31 of 31 | 0 | kept | 2027-01-02 06:15 |
| 2011 | development | 2011-dev-4 | A | Sonnet | 44 of 44 | 1 | kept | 2027-01-02 06:16 |
| 2011 | development | 2011-dev-4 | B | Opus | 44 of 44 | 1 | kept | 2027-01-02 06:17 |
| 2011 | development | 2011-dev-5 | A | Sonnet | 49 of 49 | 0 | rows it named read again: 1 | 2027-01-02 06:18 |
| 2011 | development | 2011-dev-5 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 06:18 |
| 2011 | development | 2011-dev-6 | A | Sonnet | 37 of 37 | 0 | kept | 2027-01-02 06:19 |
| 2011 | development | 2011-dev-6 | B | Opus | 37 of 37 | 0 | kept | 2027-01-02 06:20 |
| 2011 | development | 2011-dev-r | A | Sonnet | 1 of 1 | 0 | kept | 2027-01-02 06:26 |
| 2011 | held | 2011-held-1 | A | Sonnet | 42 of 42 | 0 | kept | 2027-01-02 06:05 |
| 2011 | held | 2011-held-1 | B | Opus | 42 of 42 | 0 | kept | 2027-01-02 06:05 |
| 2011 | held | 2011-held-2 | A | Sonnet | 49 of 49 | 0 | kept | 2027-01-02 06:06 |
| 2011 | held | 2011-held-2 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 06:07 |
| 2011 | held | 2011-held-3 | A | Sonnet | 38 of 38 | 1 | rows it named read again: 6 | 2027-01-02 06:08 |
| 2011 | held | 2011-held-3 | B | Opus | 38 of 38 | 0 | kept | 2027-01-02 06:09 |
| 2011 | held | 2011-held-4 | A | Sonnet | 48 of 48 | 1 | rows it named read again: 6 | 2027-01-02 06:09 |
| 2011 | held | 2011-held-4 | B | Opus | 48 of 48 | 1 | kept | 2027-01-02 06:11 |
| 2011 | held | 2011-held-r | A | Sonnet | 11 of 11 | 0 | kept | 2027-01-02 06:26 |
| 2010 | development | 2010-dev-1 | A | Sonnet | 48 of 48 | 0 | rows it named read again: 3 | 2027-01-02 06:14 |
| 2010 | development | 2010-dev-1 | B | Opus | 48 of 48 | 2 | kept | 2027-01-02 06:15 |
| 2010 | development | 2010-dev-2 | A | Sonnet | 46 of 46 | 4 | kept | 2027-01-02 06:15 |
| 2010 | development | 2010-dev-2 | B | Opus | 46 of 46 | 4 | kept | 2027-01-02 06:16 |
| 2010 | development | 2010-dev-3 | A | Sonnet | 28 of 28 | 1 | kept | 2027-01-02 06:17 |
| 2010 | development | 2010-dev-3 | B | Opus | 28 of 28 | 9 | kept | 2027-01-02 06:17 |
| 2010 | held | 2010-held-1 | A | Sonnet | 49 of 49 | 0 | kept | 2027-01-02 06:11 |
| 2010 | held | 2010-held-1 | B | Opus | 49 of 49 | 0 | kept | 2027-01-02 06:12 |
| 2010 | held | 2010-held-2 | A | Sonnet | 8 of 8 | 0 | kept | 2027-01-02 06:13 |
| 2010 | held | 2010-held-2 | B | Opus | 8 of 8 | 0 | kept | 2027-01-02 06:14 |
| 2009 | development | 2009-dev-1 | A | Sonnet | 49 of 49 | 2 | rows it named read again: 1 | 2027-01-02 06:21 |
| 2009 | development | 2009-dev-1 | B | Opus | 49 of 49 | 3 | kept | 2027-01-02 06:22 |
| 2009 | development | 2009-dev-2 | A | Sonnet | 39 of 39 | 7 | kept | 2027-01-02 06:23 |
| 2009 | development | 2009-dev-2 | B | Opus | 39 of 39 | 1 | kept | 2027-01-02 06:23 |
| 2009 | held | 2009-held-1 | A | Sonnet | 40 of 40 | 1 | rows it named read again: 3 | 2027-01-02 06:12 |
| 2009 | held | 2009-held-1 | B | Opus | 40 of 40 | 2 | kept | 2027-01-02 06:13 |
| 2009 | held | 2009-held-2 | A | Sonnet | 45 of 45 | 3 | kept | 2027-01-02 06:14 |
| 2009 | held | 2009-held-2 | B | Opus | 45 of 45 | 5 | kept | 2027-01-02 06:15 |
| 2009 | held | 2009-held-3 | A | Sonnet | 38 of 38 | 9 | kept | 2027-01-02 06:15 |
| 2009 | held | 2009-held-3 | B | Opus | 38 of 38 | 5 | kept | 2027-01-02 06:16 |
| 2009 | held | 2009-held-4 | A | Sonnet | 40 of 40 | 8 | rows it named read again: 3 | 2027-01-02 06:18 |
| 2009 | held | 2009-held-4 | B | Opus | 40 of 40 | 3 | kept | 2027-01-02 06:18 |
| 2009 | held | 2009-held-5 | A | Sonnet | 35 of 35 | 4 | rows it named read again: 3 | 2027-01-02 06:19 |
| 2009 | held | 2009-held-5 | B | Opus | 35 of 35 | 6 | kept | 2027-01-02 06:20 |
| 2008 | development | 2008-dev-1 | A | Sonnet | 37 of 37 | 4 | rows it named read again: 3 | 2027-01-02 06:25 |
| 2008 | development | 2008-dev-1 | B | Opus | 37 of 37 | 3 | kept | 2027-01-02 06:28 |
| 2008 | development | 2008-dev-2 | A | Sonnet | 41 of 41 | 5 | kept | 2027-01-02 06:28 |
| 2008 | development | 2008-dev-2 | B | Opus | 41 of 41 | 1 | kept | 2027-01-02 06:28 |
| 2008 | development | 2008-dev-3 | A | Sonnet | 41 of 41 | 4 | kept | 2027-01-02 06:28 |
| 2008 | development | 2008-dev-3 | B | Opus | 41 of 41 | 4 | kept | 2027-01-02 06:29 |
| 2008 | development | 2008-dev-4 | A | Sonnet | 39 of 39 | 5 | kept | 2027-01-02 06:29 |
| 2008 | development | 2008-dev-4 | B | Opus | 39 of 39 | 11 | kept | 2027-01-02 06:31 |
| 2008 | held | 2008-held-1 | A | Sonnet | 49 of 49 | 26 | kept | 2027-01-02 06:18 |
| 2008 | held | 2008-held-1 | B | Opus | 49 of 49 | 20 | kept | 2027-01-02 06:20 |
| 2008 | held | 2008-held-2 | A | Sonnet | 47 of 47 | 0 | rows it named read again: 8 | 2027-01-02 06:21 |
| 2008 | held | 2008-held-2 | B | Opus | 47 of 47 | 0 | kept | 2027-01-02 06:22 |
| 2008 | held | 2008-held-3 | A | Sonnet | 40 of 40 | 3 | kept | 2027-01-02 06:22 |
| 2008 | held | 2008-held-3 | B | Opus | 40 of 40 | 1 | kept | 2027-01-02 06:22 |
| 2008 | held | 2008-held-4 | A | Sonnet | 40 of 40 | 8 | rows it named read again: 3 | 2027-01-02 06:22 |
| 2008 | held | 2008-held-4 | B | Opus | 40 of 40 | 6 | kept | 2027-01-02 06:23 |
