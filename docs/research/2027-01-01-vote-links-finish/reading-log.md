# The reading, batch by batch

One line per reader launched by the directing session (plan `birmingham-vote-rulings`, M5 on): the batch, the reader's letter and model, the rows it reported read, the rows whose note says unsure, and what was done with its file. Reader A is the directing session's model; reader B was Sonnet for the first batches of 2023 and the consent sample and Opus from the set-aside decision of 2027-01-02 00:30 UTC on; reader C (the third reader, on rows A and B differ on) is the directing session's model. Each reader's closing report stands verbatim under `RUN/readings/reports/<name>.txt` (the run directory, outside the repository, `/home/user/docket-pub-runs/vote-links` on the authoring machine); a report names the reader's own lapses of order, which are not repeated here. A file set aside stands under `RUN/readings/set-aside/` with a `.why.txt`. The merge of each year and split is in `RUN/readings/<year>/<split>/merge.log` or was printed when run; the held merges' counts are in the Progress of the plan.

Development and held are the meeting classes of `meeting-classes.tsv`; a held batch's rows, answers and quotations were not read by the directing session.

| year | split | batch | reader | model | rows read | unsure | disposition | report | launched (UTC) |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | development | 2023-dev-1 | A | Fable (the directing session's model) | 64 of 64 | 0 | kept | Reader-A-2023-dev-1.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-1 | B | Sonnet | 64 of 64 | 0 | set aside whole; re-read | Reader-B-2023-dev-1.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-1 | B | Opus | 64 of 64 | 0 | the re-read | Reader-B-opus-2023-dev-1.txt | 2027-01-02 00:18 |
| 2023 | development | 2023-dev-2 | A | Fable (the directing session's model) | 63 of 63 | 0 | kept | Reader-A-2023-dev-2.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-2 | B | Sonnet | 63 of 63 | 1 | set aside whole; re-read | Reader-B-2023-dev-2.txt | 2027-01-02 00:14 |
| 2023 | development | 2023-dev-2 | B | Sonnet | 63 of 63 | 0 | the re-read | Reader-B-again-2023-dev-2.txt | 2027-01-02 00:17 |
| 2023 | development | 2023-dev-3 | A | Fable (the directing session's model) | 5 of 5 | 0 | kept | Reader-A-2023-dev-3.txt | 2027-01-02 00:13 |
| 2023 | development | 2023-dev-3 | B | Sonnet | 5 | 0 | kept | Reader-B-2023-dev-3.txt | 2027-01-02 00:13 |
| 2023 | held | 2023-held-1 | A | Fable (the directing session's model) | 31 of 31 | 0 | kept | Reader-A-2023-held-1.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-1 | B | Sonnet | 31 of 31 | 0 | set aside whole; re-read | Reader-B-2023-held-1.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-1 | B | Opus | 31 of 31 | 0 | the re-read | Reader-B-opus-2023-held-1.txt | 2027-01-02 00:18 |
| 2023 | held | 2023-held-2 | A | Fable (the directing session's model) | 39 of 39 | 1 | kept | Reader-A-2023-held-2.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-2 | B | Sonnet | 39 | 1 | set aside whole; re-read | Reader-B-2023-held-2.txt | 2027-01-02 00:14 |
| 2023 | held | 2023-held-2 | B | Opus | 39 of 39 | 1 | the re-read | Reader-B-opus-2023-held-2.txt | 2027-01-02 00:18 |
| consent-sample | development | consent-sample-c1 | C | Fable (the directing session's model) | 1 | 0 | kept | Reader-C-consent-sample-row-100.txt | 2027-01-02 01:34 |
| consent-sample | development | consent-sample-dev-1 | A | Fable (the directing session's model) | 39 of 39 | 0 | kept | Reader-A-consent-sample-dev-1.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-1 | B | Sonnet | 39 of 39 | 1 | set aside whole; re-read | Reader-B-consent-sample-dev-1.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-1 | B | Opus | 39 of 39 | 0 | the re-read | Reader-B-opus-consent-sample-dev-1.txt | 2027-01-02 00:18 |
| consent-sample | development | consent-sample-dev-2 | A | Fable (the directing session's model) | 39 of 39 | 1 | kept | Reader-A-consent-sample-dev-2.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-2 | B | Sonnet | 36 of 39 | 1 | set aside whole; re-read | Reader-B-consent-sample-dev-2.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-2 | B | Opus | 39 of 39 | 4 | the re-read | Reader-B-opus-consent-sample-dev-2.txt | 2027-01-02 01:15 |
| consent-sample | development | consent-sample-dev-3 | A | Fable (the directing session's model) | 30 of 32 | 0 | kept | Reader-A-consent-sample-dev-3.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-3 | B | Sonnet | ? | 4 | kept | Reader-B-consent-sample-dev-3.txt | 2027-01-02 00:13 |
| consent-sample | development | consent-sample-dev-3b | A | Fable (the directing session's model) | 2 of 2 | 1 | the batch's rows its first reader left unread | Reader-A-consent-sample-dev-3b-rows-84-85.txt | 2027-01-02 01:15 |
| consent-sample | development | consent-sample-dev-3b | B | Opus | 2 | 1 | the batch's rows its first reader left unread | Reader-B-opus-consent-sample-dev-3b-rows-84-85.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-1 | A | Fable (the directing session's model) | 37 of 37 | 6 | kept | Reader-A-2026-dev-1.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-1 | B | Opus | 37 of 37 | 4 | kept | Reader-B-opus-2026-dev-1.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-10 | A | Fable (the directing session's model) | 63 of 63 | 0 | kept | Reader-A-2026-dev-10.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-10 | B | Opus | 63 of 63 | 2 | kept | Reader-B-opus-2026-dev-10.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-11 | A | Fable (the directing session's model) | 4 of 4 | 0 | kept | Reader-A-2026-dev-11.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-11 | B | Opus | 4 | 0 | kept | Reader-B-opus-2026-dev-11.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-12 | A | Fable (the directing session's model) | 78 of 78 | 0 | kept | Reader-A-2026-dev-12.txt | 2027-01-02 01:19 |
| 2026 | development | 2026-dev-12 | B | Opus | 78 of 78 | 0 | kept | Reader-B-opus-2026-dev-12.txt | 2027-01-02 01:19 |
| 2026 | development | 2026-dev-2 | A | Fable (the directing session's model) | 4 of 4 | 0 | kept | Reader-A-2026-dev-2.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-2 | B | Opus | 4 | 0 | kept | Reader-B-opus-2026-dev-2.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-3 | A | Fable (the directing session's model) | 82 of 82 | 0 | kept | Reader-A-2026-dev-3.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-3 | B | Opus | 82 of 82 | 1 | kept | Reader-B-opus-2026-dev-3.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-4 | A | Fable (the directing session's model) | 38 of 38 | 0 | kept | Reader-A-2026-dev-4.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-4 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2026-dev-4.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-5 | A | Fable (the directing session's model) | 3 of 3 | 0 | kept | Reader-A-2026-dev-5.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-5 | B | Opus | 3 | 0 | kept | Reader-B-opus-2026-dev-5.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-6 | A | Fable (the directing session's model) | 40 of 40 | 1 | kept | Reader-A-2026-dev-6.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-6 | B | Opus | 40 | 1 | kept | Reader-B-opus-2026-dev-6.txt | 2027-01-02 01:15 |
| 2026 | development | 2026-dev-7 | A | Fable (the directing session's model) | 47 of 47 | 0 | kept | Reader-A-2026-dev-7.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-7 | B | Opus | 47 of 47 | 1 | kept | Reader-B-opus-2026-dev-7.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-8 | A | Fable (the directing session's model) | 20 of 20 | 0 | kept | Reader-A-2026-dev-8.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-8 | B | Opus | 20 of 20 | 0 | kept | Reader-B-opus-2026-dev-8.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-9 | A | Fable (the directing session's model) | 81 of 81 | 0 | kept | Reader-A-2026-dev-9.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-9 | B | Opus | 81 of 81 | 0 | kept | Reader-B-opus-2026-dev-9.txt | 2027-01-02 01:17 |
| 2026 | development | 2026-dev-c1 | C | Fable (the directing session's model) | 1 | 1 | kept | Reader-C-2026-dev-row-415.txt | 2027-01-02 01:34 |
| 2026 | held | 2026-held-1 | A | Fable (the directing session's model) | 35 of 35 | 0 | kept | Reader-A-2026-held-1.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-1 | B | Opus | 35 | 0 | kept | Reader-B-opus-2026-held-1.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-2 | A | Fable (the directing session's model) | 37 of 37 | 0 | kept | Reader-A-2026-held-2.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-2 | B | Opus | 37 of 37 | 0 | kept | Reader-B-opus-2026-held-2.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-3 | A | Fable (the directing session's model) | 39 of 39 | 0 | kept | Reader-A-2026-held-3.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-3 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2026-held-3.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-4 | A | Fable (the directing session's model) | 18 of 18 | 0 | kept | Reader-A-2026-held-4.txt | 2027-01-02 01:19 |
| 2026 | held | 2026-held-4 | B | Opus | 18 of 18 | 0 | kept | Reader-B-opus-2026-held-4.txt | 2027-01-02 01:19 |
| 2025 | development | 2025-dev-1 | A | Fable (the directing session's model) | 32 of 32 | 1 | kept | Reader-A-2025-dev-1.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-1 | B | Opus | 32 of 32 | 1 | kept | Reader-B-opus-2025-dev-1.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-2 | A | Fable (the directing session's model) | 39 of 39 | 1 | kept | Reader-A-2025-dev-2.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-2 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2025-dev-2.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-3 | A | Fable (the directing session's model) | 38 of 38 | 1 | kept | Reader-A-2025-dev-3.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-3 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2025-dev-3.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-4 | A | Fable (the directing session's model) | 3 | 0 | kept | Reader-A-2025-dev-4.txt | 2027-01-02 01:33 |
| 2025 | development | 2025-dev-4 | B | Opus | 3 of 3 | 0 | kept | Reader-B-opus-2025-dev-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-1 | A | Fable (the directing session's model) | 40 of 40 | 0 | kept | Reader-A-2025-held-1.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-1 | B | Opus | 40 | 0 | kept | Reader-B-opus-2025-held-1.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-2 | A | Fable (the directing session's model) | 35 of 35 | 2 | kept | Reader-A-2025-held-2.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-2 | B | Opus | 35 of 35 | 2 | kept | Reader-B-opus-2025-held-2.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-3 | A | Fable (the directing session's model) | 39 of 39 | 0 | kept | Reader-A-2025-held-3.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-3 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2025-held-3.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-4 | A | Fable (the directing session's model) | 30 of 30 | 3 | kept | Reader-A-2025-held-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-4 | B | Opus | 30 of 30 | 2 | kept | Reader-B-opus-2025-held-4.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | A | Fable (the directing session's model) | 33 of 33 | 0 | kept | Reader-A-2025-held-5.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | B | Opus | 33 of 33 | 0 | set aside whole; re-read | Reader-B-opus-2025-held-5.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-5 | B | Opus | 33 of 33 | 0 | the re-read | Reader-B-opus-again-2025-held-5.txt | 2027-01-02 01:38 |
| 2025 | held | 2025-held-6 | A | Fable (the directing session's model) | 18 of 18 | 1 | kept | Reader-A-2025-held-6.txt | 2027-01-02 01:33 |
| 2025 | held | 2025-held-6 | B | Opus | 18 of 18 | 1 | kept | Reader-B-opus-2025-held-6.txt | 2027-01-02 01:33 |
| 2024 | development | 2024-dev-1 | A | Fable (the directing session's model) | 25 of 25 | 0 | kept | Reader-A-2024-dev-1.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-1 | B | Opus | 25 of 25 | 0 | kept | Reader-B-opus-2024-dev-1.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-2 | A | Fable (the directing session's model) | 39 of 39 | 17 | kept | Reader-A-2024-dev-2.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-2 | B | Opus | 39 of 39 | 16 | kept | Reader-B-opus-2024-dev-2.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-3 | A | Fable (the directing session's model) | 40 of 40 | 0 | kept | Reader-A-2024-dev-3.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-3 | B | Opus | 40 | 0 | kept | Reader-B-opus-2024-dev-3.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-4 | A | Fable (the directing session's model) | 54 of 54 | 0 | kept | Reader-A-2024-dev-4.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-4 | B | Opus | 54 of 54 | 0 | kept | Reader-B-opus-2024-dev-4.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-5 | A | Fable (the directing session's model) | 61 of 61 | 0 | kept | Reader-A-2024-dev-5.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-5 | B | Opus | 61 of 61 | 0 | kept | Reader-B-opus-2024-dev-5.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-6 | A | Fable (the directing session's model) | 36 of 36 | 4 | kept | Reader-A-2024-dev-6.txt | 2027-01-02 01:36 |
| 2024 | development | 2024-dev-6 | B | Opus | 36 of 36 | 4 | kept | Reader-B-opus-2024-dev-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-1 | A | Fable (the directing session's model) | 36 of 36 | 3 | kept | Reader-A-2024-held-1.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-1 | B | Opus | 36 of 36 | 0 | kept | Reader-B-opus-2024-held-1.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-2 | A | Fable (the directing session's model) | 33 of 33 | 0 | kept | Reader-A-2024-held-2.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-2 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2024-held-2.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-3 | A | Fable (the directing session's model) | 33 of 33 | 1 | kept | Reader-A-2024-held-3.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-3 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2024-held-3.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-4 | A | Fable (the directing session's model) | 39 of 39 | 2 | kept | Reader-A-2024-held-4.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-4 | B | Opus | 39 of 39 | 1 | kept | Reader-B-opus-2024-held-4.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-5 | A | Fable (the directing session's model) | 40 of 40 | 3 | kept | Reader-A-2024-held-5.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-5 | B | Opus | 40 of 40 | 2 | kept | Reader-B-opus-2024-held-5.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-6 | A | Fable (the directing session's model) | 29 of 29 | 0 | kept | Reader-A-2024-held-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-6 | B | Opus | 29 of 29 | 0 | kept | Reader-B-opus-2024-held-6.txt | 2027-01-02 01:36 |
| 2024 | held | 2024-held-c1 | C | Fable (the directing session's model) | 3 of 3 | 3 | kept | Reader-C-2024-held-rows-131-162-165.txt | 2027-01-02 01:53 |
| 2022 | development | 2022-dev-1 | A | Fable (the directing session's model) | 39 of 39 | 0 | kept | Reader-A-2022-dev-1.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-1 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2022-dev-1.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-2 | A | Fable (the directing session's model) | 27 of 27 | 0 | kept | Reader-A-2022-dev-2.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-2 | B | Opus | 27 of 27 | 0 | kept | Reader-B-opus-2022-dev-2.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-3 | A | Fable (the directing session's model) | 26 of 26 | 0 | kept | Reader-A-2022-dev-3.txt | 2027-01-02 01:51 |
| 2022 | development | 2022-dev-3 | B | Opus | 26 of 26 | 0 | kept | Reader-B-opus-2022-dev-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | A | Fable (the directing session's model) | 39 of 39 | 4 | kept | Reader-A-2022-held-1.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | B | Opus | 39 of 39 | 2 | set aside whole; re-read | Reader-B-opus-2022-held-1.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-1 | B | Opus | 39 of 39 | 4 | kept; rows 3 and 4 lifted out and re-read as 2022-held-1b | Reader-B-opus-again-2022-held-1.txt | 2027-01-02 01:57 |
| 2022 | held | 2022-held-1b | B | Opus | 2 | 0 | the lifted rows' fresh reading (rows 3 and 4) | Reader-B-opus-2022-held-1b-rows-3-4.txt | 2027-01-02 02:05 |
| 2022 | held | 2022-held-2 | A | Fable (the directing session's model) | 40 of 40 | 4 | kept | Reader-A-2022-held-2.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-2 | B | Opus | 40 of 40 | 4 | kept | Reader-B-opus-2022-held-2.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | A | Fable (the directing session's model) | 39 of 39 | 5 | kept | Reader-A-2022-held-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | B | Opus | 39 of 39 | 1 | set aside whole; re-read | Reader-B-opus-2022-held-3.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-3 | B | Opus | 39 of 39 | 1 | the re-read | Reader-B-opus-again-2022-held-3.txt | 2027-01-02 01:56 |
| 2022 | held | 2022-held-4 | A | Fable (the directing session's model) | 38 of 38 | 0 | kept | Reader-A-2022-held-4.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-4 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2022-held-4.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-5 | A | Fable (the directing session's model) | 39 of 39 | 0 | kept | Reader-A-2022-held-5.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-5 | B | Opus | 39 of 39 | 0 | kept | Reader-B-opus-2022-held-5.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-6 | A | Fable (the directing session's model) | 33 of 33 | 0 | kept | Reader-A-2022-held-6.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-6 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2022-held-6.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-7 | A | Fable (the directing session's model) | 11 of 11 | 0 | kept | Reader-A-2022-held-7.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-7 | B | Opus | 11 of 11 | 0 | kept | Reader-B-opus-2022-held-7.txt | 2027-01-02 01:51 |
| 2022 | held | 2022-held-c1 | C | Fable (the directing session's model) | running |  | running | Reader-C-2022-held-rows-47-48.txt | 2027-01-02 02:08 |
| 2021 | development | 2021-dev-1 | A | Fable (the directing session's model) | running |  | running | Reader-A-2021-dev-1.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-1 | B | Opus | 40 of 40 | 0 | set aside whole; re-read | Reader-B-opus-2021-dev-1.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-1 | B | Opus | 40 of 40 | 0 | the re-read | Reader-B-opus-again-2021-dev-1.txt | 2027-01-02 02:01 |
| 2021 | development | 2021-dev-2 | A | Fable (the directing session's model) | 20 of 20 | 4 | kept | Reader-A-2021-dev-2.txt | 2027-01-02 01:53 |
| 2021 | development | 2021-dev-2 | B | Opus | 20 of 20 | 4 | kept | Reader-B-opus-2021-dev-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-1 | A | Fable (the directing session's model) | 30 of 30 | 1 | kept | Reader-A-2021-held-1.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-1 | B | Opus | 30 of 30 | 1 | kept | Reader-B-opus-2021-held-1.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-2 | A | Fable (the directing session's model) | 38 of 38 | 0 | kept | Reader-A-2021-held-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-2 | B | Opus | 38 of 38 | 0 | kept | Reader-B-opus-2021-held-2.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-3 | A | Fable (the directing session's model) | 33 of 33 | 1 | kept | Reader-A-2021-held-3.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-3 | B | Opus | 33 of 33 | 0 | kept | Reader-B-opus-2021-held-3.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-4 | A | Fable (the directing session's model) | 37 of 37 | 2 | kept | Reader-A-2021-held-4.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-4 | B | Opus | 37 of 37 | 0 | kept | Reader-B-opus-2021-held-4.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | A | Fable (the directing session's model) | 38 of 38 | 0 | kept | Reader-A-2021-held-5.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | B | Opus | 38 of 38 | 0 | set aside whole; re-read | Reader-B-opus-2021-held-5.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-5 | B | Opus | 38 of 38 | 0 | the re-read | Reader-B-opus-again-2021-held-5.txt | 2027-01-02 02:01 |
| 2021 | held | 2021-held-6 | A | Fable (the directing session's model) | 22 of 22 | 0 | kept | Reader-A-2021-held-6.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-6 | B | Opus | 22 of 22 | 0 | set aside whole; re-read | Reader-B-opus-2021-held-6.txt | 2027-01-02 01:53 |
| 2021 | held | 2021-held-6 | B | Opus | 22 of 22 | 0 | the re-read | Reader-B-opus-again-2021-held-6.txt | 2027-01-02 02:01 |
| consent-sample | held | consent-sample-held-1 | A | Fable (the directing session's model) | running |  | running | Reader-A-consent-sample-held-1.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-1 | B | Opus | 40 of 40 | 0 | kept | Reader-B-opus-consent-sample-held-1.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-2 | A | Fable (the directing session's model) | running |  | running | Reader-A-consent-sample-held-2.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-2 | B | Opus | 40 | 0 | kept | Reader-B-opus-consent-sample-held-2.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-3 | A | Fable (the directing session's model) | running |  | running | Reader-A-consent-sample-held-3.txt | 2027-01-02 01:57 |
| consent-sample | held | consent-sample-held-3 | B | Opus | 22 of 22 | 0 | kept | Reader-B-opus-consent-sample-held-3.txt | 2027-01-02 01:57 |
| 2020 | development | 2020-dev-1 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-dev-1.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-1 | B | Opus | running |  | running | Reader-B-opus-2020-dev-1.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-2 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-dev-2.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-2 | B | Opus | running |  | running | Reader-B-opus-2020-dev-2.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-3 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-dev-3.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-3 | B | Opus | running |  | running | Reader-B-opus-2020-dev-3.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-4 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-dev-4.txt | 2027-01-02 02:06 |
| 2020 | development | 2020-dev-4 | B | Opus | running |  | running | Reader-B-opus-2020-dev-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-1 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-held-1.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-1 | B | Opus | running |  | running | Reader-B-opus-2020-held-1.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-2 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-held-2.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-2 | B | Opus | running |  | running | Reader-B-opus-2020-held-2.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-3 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-held-3.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-3 | B | Opus | running |  | running | Reader-B-opus-2020-held-3.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-4 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-held-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-4 | B | Opus | running |  | running | Reader-B-opus-2020-held-4.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-5 | A | Fable (the directing session's model) | running |  | running | Reader-A-2020-held-5.txt | 2027-01-02 02:06 |
| 2020 | held | 2020-held-5 | B | Opus | running |  | running | Reader-B-opus-2020-held-5.txt | 2027-01-02 02:06 |
