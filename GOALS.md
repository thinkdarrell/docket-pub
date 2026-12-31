# Goals

## Purpose

docket.pub ingests, parses, and indexes the public meeting records of Alabama municipalities and publishes them as a searchable site. A resident can find what their council voted on, who sponsored it, what it cost, and read the city's own document that says so. Every fact on the site links back to that source document. The project is in a private development phase: the site is live at https://docket.pub but has not been announced.

## Outcomes

- A resident can open any Birmingham City Council meeting back to 2005 and see its agenda items, the vote of each member, the dollar amounts involved, and a link to the official minutes or the video.
- A reader can search across cities and land on an item page whose headline and "why it matters" text trace to the source text, with the AI prompt version and generation time stored beside them.
- A journalist can subscribe to editorial coverage by RSS and cite docket.pub item and meeting pages as stable permalinks.
- New meetings, votes, summaries, and video OCR appear within a day of the city publishing them without an operator touching anything.

## Success conditions

- Every citizen-facing data point renders a source badge and a link that resolves to the city's own document.
- Facts derived from video OCR and facts from official minutes are labelled distinctly everywhere they appear, and a disagreement between them is shown as a disagreement.
- Every scheduled worker task pings its Healthchecks.io check on schedule; a missed ping pages the operator.
- The published verify command in `AGENTS.md` passes on `main`.
- Daily AI spend stays under `AI_DAILY_BUDGET_USD`; the admin dashboard at `/admin/ai` shows it.
- No AI-generated sentence is shown without its prompt version and generated-at timestamp stored on the same row.

## Scope

Alabama municipalities whose meeting platforms the adapters support: Granicus (Birmingham), CivicClerk (Vestavia Hills, Mobile), generic HTML archives (Homewood), and CivicPlus (adapter exists, no city yet produces data). Birmingham is the deep case and the only city with video OCR and transcripts; Mobile has votes read from its council minutes, each linked to the page of the minutes it is printed on (plan `mobile-votes-from-minutes`; on production since the operator's backfill of 2026-11-22). One operator runs the project.

The repository is the project's only memory. Multi-file or multi-session work runs under a plan in `plans/active/` following `plans/PLANS.md`. Design specs and plans written before this convention arrived live under `docs/superpowers/` and are history, not current behaviour.

The agent harness artifacts and the procedures under `skills/` come from the harness blueprint at https://github.com/bholzer/factory-loop, checked out at /Users/darrellnance/projects/factory-loop; the adopter guide is https://github.com/bholzer/factory-loop/blob/main/docs/guide/adopting.md.

Related repositories: `thinkdarrell/al-municipal-meetings` is the original Birmingham scraper and remains a research sandbox; `thinkdarrell/docket-pub-site` is the separate landing page; `thinkdarrell/docket-pub-archived` is a read-only pre-consolidation skeleton.

## Non-goals

- A public REST API: deferred until public launch because of the security surface it opens; the security checklist in `docs/SECURITY_CHECKLIST.md` gates launch.
- Replacing Flask and HTMX with a JavaScript frontend such as Astro: the current stack renders everything the outcomes need; re-evaluate only if a concrete rendering limit appears.
- Coverage outside Alabama: depth in one state's records is the product.
- Editorial opinion beyond what the records support: summaries describe what the body did; the editorial coverage feature cites outside journalism rather than writing it.
- Absorbing `al-municipal-meetings` into this repository: the video OCR pipeline was ported in 2026-05; the rest stays a sandbox.
- Running our own language models: summaries use the Anthropic API behind a daily budget cap.
- Autonomous choice of what to build next: the operator states goals; the factory plans and executes them.
- Deploying from inside any automated loop: a human deploys from `main` after a pull request merges.

## Constraints

- The production Postgres volume on Railway is 1 GB. Bulk changes are one targeted SQL statement; decision `0026` in `docs/decisions/` records why.
- The Railway worker idles near 954 MB; an OCR scan adds roughly 750 MB. Nothing may spawn a second heavy Python process on the worker.
- Daily AI spend is capped by `AI_DAILY_BUDGET_USD` and every batch respects it.
- Scraping city sites uses polite delays of at least one second between requests.
- `railway up` deploys whatever is in the local working tree, so deploys happen only from a clean `main` after merge, through `scripts/deploy.sh`.
- Local Postgres is version 18 (CI runs the postgres:16 container); Railway runs 18.3. Dumps and restores against Railway use the postgresql@18 binaries.
- Commits in this repository use the `hello@docket.pub` identity and the `thinkdarrell` GitHub account.

## Known unknowns

- Will Hoover (CivicPlus) or Montgomery ever publish data the adapters can read?
- Can every Birmingham vote be linked to the agenda item it decided, or ruled to have no item, with 97 percent of the links right, without a language-model fallback? Not known. What is observed: 6,534 of Birmingham's 10,520 votes (62.1%) had an active link on 2026-12-27 at 04:32 UTC, the evening of 2026-12-26 in Birmingham (`docs/research/2026-12-26-vote-link-baseline/`), and 6,537 on 2026-12-28; the diagnosis of 2026-12-27 (`docs/research/2026-12-27-unlinked-votes-diagnosis/`) found about a third of the one-to-one links from minutes votes pointing at an agenda heading such as `ROLL CALL`, and 49 of 100 sampled links reading wrong; and on 2026-12-28, 3,577 active links on 2,702 votes pointed at a heading. So the linked share overstates what is rightly linked. The true baseline, the share linked once the links to headings are hidden, was taken on 2026-12-28 at 22:14 UTC: 4,685 of 10,520 votes linked (44.5%), 23 ruled to have no item, 305 whose source is missing and 5,507 waiting; after the next daily matching, on 2026-12-29, 4,749 (45.1%) (the Record of `docs/runbooks/birmingham-heading-links.md`).
- Does a factory workflow run survive a multi-hour plan without being cut off? Not yet measured. The plan that built the factory recorded its live runs: 903 and 1008 seconds for one milestone each (about 630 of those seconds in the four `./tools/verify` runs a milestone incurs: preflight, the session's start and end, the judge), and about 17 minutes for `cycle-plan` to author one plan. The first run with several milestones, on `plans/completed/calibration-float-scores.md`, executed two (627 and 576 seconds) and halted at the closing review after 33 minutes in all; the longest run measured is the one that executed the last milestone of `plans/completed/factory-workflows.md` and its closing sequence, 52 minutes from launch to result with status `complete` (2026-10-11), so about an hour is survived. The run on `plans/completed/factory-enforcement.md` (2026-10-17 to 18) executed four milestones and reached the closing review's halt in a span the commit timestamps bound between 48 and 68 minutes (the plan's revision commit at 23:33Z, the M1 session's first commit at 23:53Z, the review record at 00:41Z; the launch and halt times themselves were not recorded), so about that long is survived with four milestone sessions in one run. The work on `plans/completed/search-finds-what-was-said.md` (2026-11-05 UTC) was eight milestone sessions back to back, then the closing review and the retro: the first session began at 01:18Z by its own record, the eighth closed with a commit at 03:40Z, no session began more than four minutes after the one before it closed, the review record was committed at 03:57Z, and the retro was still running at 04:07Z, so two hours fifty minutes from the first session to that point. The launch time was not recorded, and neither was whether one launch covered all of it; if one did, a run of that length with eight milestone sessions is survived, and a longer one has not been measured. One cut-off recorded is of another kind: on `plans/completed/mobile-votes-from-minutes.md` (2026-11-22 UTC) the M2 session stopped at a usage limit, not at a length. It had committed its failing tests at 02:58Z, about half an hour after the M1 session's opening verify ended (02:32Z), and left five modified files and one new one in the tree; the operator's session committed them at 03:07Z as a draft marked untested, a second M2 session read the draft against the milestone, ran verify and the tests on it and changed nothing under `src/`, and the six milestones closed at 05:51Z with the review record at 06:05Z. So a session cut off by a usage limit was resumed by a draft commit and a fresh session for the same milestone; whether one launch covered the rest was not recorded. A session ended inside its milestone again the next day, and what ended it is not in the repository: on `plans/completed/minutes-open-at-the-vote-page.md` (2026-11-23 UTC) the first M2b session committed its failing tests at 04:02Z and ended with the milestone's code in the tree, uncommitted, and no line of the plan saying so; a second M2b session found four modified files at 04:18Z by its own record, read them against the milestone, ran verify and the removal check on them, and committed them at 04:29Z. So a tree left by an ended session was picked up with no draft commit between. The six milestone sessions ran from M1's first commit at 02:59Z to M5's close at 05:52Z, with the review record at 06:02Z, while authoring sessions in another window committed a revision of the plan (03:50Z) and the operator's readings (04:36Z) to the same branch between milestones, and a second launch in the same worktree halted in its preflight (two runs of `./tools/verify` in one checkout shared the throwaway database then; a second run is refused since decision `0143`); whether one launch covered the six sessions was not recorded.
- What does public launch require beyond `docs/SECURITY_CHECKLIST.md`, and when?
- How long does a venv build per worktree take with a cold pip cache? With a warm cache it took 18 seconds in `.claude/worktrees/factory-workflows` (and 15 seconds in `cycle-plan`'s first live run), not the two to four minutes first feared, so the warm case is a non-issue.
