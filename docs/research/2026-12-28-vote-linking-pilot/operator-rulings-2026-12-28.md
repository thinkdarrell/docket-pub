# **Birmingham Vote Linking: Rulings & Decisions**

**Date:** December 28, 2026  
**Reference:** `birmingham-vote-linking-status.md` (Sections 6–9)  
**Status:** Rulings issued for pilot closeout and next steps

# **Executive Summary**

The overall architecture and accuracy bar (97% overall, 95% per automated method) remain the right approach. The pilot succeeded in validating full item-text restoration while surfacing six concrete, fixable parser bugs and several underlying data-integrity issues before anything touches production.

**Core decision:** Let the Section 7 proposals stand, mend the six failure modes in the minutes reader, and re-measure on a fresh sample drawn from the reserve quarter before running the rematch.

# **1\. Rulings on the Hand-Check (Section 7\)**

## **Decision 1: Do the proposals stand?**

**Ruling: Yes — let the proposals stand as written.**

* The reader scored 83/90 (92%) on the by-year sample against the 86/90 threshold.  
* The misses include high-impact errors: 5 votes tied to the wrong document and 2 motions misread from the chair's declaration (for example, row 60 logging a failed amendment as the ordinance itself failing, and row 16 logging an Executive Session motion as an adopted item).  
* Even if borderline rows were overturned, a parser that confuses a failed amendment with a failed ordinance should not feed the rematch step.

## **Decision 2: Denial resolutions — passed or failed? (Rows 15, 97, 98, 99, 100\)**

**Ruling: Side with the reader (`adoption, passed`) at the data layer; handle clarity in the UI.**

* When the presiding officer declares "the motion to approve the application NOT adopted and the above resolution adopted," the resolution itself is a denial resolution and was formally adopted.  
* Training the parser to record these as `failed` forces it to contradict the parliamentary record and guess semantic intent, which introduces brittle edge cases.  
* Keep the stored vote strictly faithful to the minutes (`adoption, passed`), and ensure the UI / item summary clearly surfaces that what passed was a denial so readers are not misled.

## **Decision 3: Does an `unknown` kind of motion count as wrong?**

**Ruling: Yes — keep counting `unknown` as wrong when the minutes explicitly state the motion.**

* The 7 `unknown` misses used standard parliamentary phrasing (e.g., "made a motion that said resolution be adopted," "called for the vote on the original motion to adopt," "motion to refer").  
* Treating `unknown` as right would artificially inflate parser accuracy and push easily automatable votes into the manual Step 5 review queue.  
* Flipping all 7 would only raise the by-year score from 83/90 to 84/90, which still falls below the 86/90 bar.

# **2\. Pilot Findings & Items to Verify (Section 6\)**

* **32 wrong stored results (production accuracy issue):** Ties stored as "passed," denial resolutions stored as "failed," and "NOT adopted" on 9-0 votes affect live site accuracy today. Track these as a dedicated follow-up fix once the minutes reader is validated so they do not get buried in the linking work.  
* **Verify 2010 item-number matching before Step 2:** The pilot restored 96.0% of 2010 item text, but 1,819 of 2,018 rows matched on item number alone. Because the diagnosis showed the legacy item-number rule failed 13/13 times by confusing video-player row positions with printed item numbers, explicitly confirm that the pilot matched printed item numbers from the title against the PDF (not row positions) before running Step 2 across 2008–2013.  
* **Stored resolution numbers:** Where both exist, the reader and stored data agree 469 to 1, and the reader recovers 447 missing resolution numbers. This should be preserved and leveraged for cross-meeting matter linking.

# **3\. Guardrails for Next Steps (Section 8\)**

The five-step sequence after this ruling is approved, with two specific guardrails:

* **Draw the fresh re-measurement sample from the reserve quarter.** Because the initial 120 rows have now been inspected, the re-measurement sample must come strictly from the untouched reserve quarter (not the tuning half or previously seen held-out quarter) so the 86/90 verification remains genuinely blind.  
* **Prioritize document-boundary and declaration fixes.** Among the six failure modes, the 5 "wrong document" errors and 2 "motion taken from declaration" errors actively produce false records. Ensure the mend specifically tightens how floor motions and Executive Session motions are prevented from attaching to the nearest prior resolution.

# **4\. Decisions on Pilot & Implementation Choices (Section 9\)**

| Choice | Decision | Notes / Conditions |
| :---- | :---- | :---- |
| Twin meetings (78 votes) left out of samples | Accept for pilot | Appropriate so duplicates do not skew pilot metrics, but a deduplication and cleanup plan is required before Steps 4–5 run in production. |
| Trial copy uses unapproved Step 1 rulings (17 kept, 23 procedural) | Accept | Acceptable on the local copy; both lists in Section 5 look clean and will become official upon merging PR \#236. |
| Vote caption \= first 400 characters of document | Accept with caveat | Fine for display, provided the Step 4 rematch compares against the full document text rather than the 400-character caption so trailing case numbers are not truncated. |
| Old text rules stay on after the hide (\~336 re-links) | Consider overruling / pause | Because the old text rules were roughly 50% wrong, letting them re-link \~336 freed votes before Step 4 adds temporary noise that will be overwritten. Leaving those votes in `waiting` until Step 4 is cleaner unless a short-term bump in linked count is specifically desired. |
| Punctuation mend stays in shared Granicus comparison code | Accept | Normalizing `â€œ` mojibake in comparison logic is good hygiene and left 2010/2022 outputs byte-for-byte unchanged. Confirm it only normalizes during comparison and does not unexpectedly mutate stored display text. |

