# Review package for M15 (local coach and exercise library)

**UPDATE 2026-11-17: the plan design changed after the owner's decision.** The exercises, weeks, sessions and doses are now chosen by fixed rules in code (warm-up first, one exercise per flagged region taking turns, 5 per session, 3 sessions a week for 2 weeks; the prone trunk-extensor hold is never automatic; Nordic hamstring and drop landing start in week 2). The local model only writes a summary and one finding per flagged region, from levels (no measured values), so the plan text has no angles; citations must list the flagged region and contain a word tied to the flagged metric and appear as "background reading". Every plan opens with "General strength and control work... not treatment... has not been shown to prevent injury". A pain screen comes first; a yes shows "see a physiotherapist or doctor" and no plan. New audit: 67 plans (47 moderate or high, 20 low), 57 valid first try, all 67 within 3 tries, none fell back (`reports/coach_audit.csv`). The sections below describe the earlier version and the readings that led to this change. An AI wrote advice on the 18 exercises (15 approve, 3 change: prone trunk hold, Nordic hamstring, drop landing); that advice is applied as rules but **all 18 stay reviewed: false** until a qualified person answers.

Status: **pending**. No coach or physiotherapist has reviewed the plans or the exercises. All 18 exercises in
`evidence/exercise_library.yaml` are `reviewed: false`, and the app says so in a warning on every plan.

## How the plan is made
A local language model (Ollama `llama3.1:8b`, 4.9 GB on disk, runs 100% on the RTX 4060; Meta's licence for the model applies, read it before
using the model for anything beyond this project) is handed only: the facts of the assessment (levels, rounded metrics, grades, whether a level is
relative), the evidence cards that retrieval found, and the list of exercise ids. Plain code then applies seven checks (one finding per flagged
region; citations must be retrieved card ids; exactly 2 weeks of 3 sessions of 4 to 6 exercises; ids in the library with none repeated in a
session; an exercise for each flagged region; no number that is not in the facts; no forbidden wording) and asks again up to 3 times, then builds the plan
from the library with no model. **Sets, repetitions, instructions and cautions are always copied from the library, never written by the model.**

## Measured (scripts/coach_audit.py, reports/coach_audit.csv)
47 real deliveries whose overall level was moderate or high (low ones have no flagged region, so no model plan was run):
**23 valid on the first try (49%), 45 valid within 3 tries (96%), 2 fell back to the library (4%), median 34 s per plan.**
Changes to the prompt (one at a time, kept by first-try pass count): baseline 0 of 9 first-try, 5 of 9 within 3 tries (the model wrote 2 to 3 exercises
per session); after telling it that every session MUST list 4 to 6 exercises, 7 of 9 first-try and 9 of 9 within 3 tries; on all 47 this gave 30 first-try,
47 within 3 tries. Then, after reading plans, I added a wording rule (see below) which lowered the figures to the ones above. The checks were not edited to make the model pass.

## What I found reading three plans (reports/review_M15_plans.json)
The three plans are Rauf 05 (moderate, score 60), Mahmud 01 (high, 90), Ferguson 05 (high, 70).
1. The first version of the plans said things like "to reduce the risk of lumbar stress fractures" and "to prevent potential injuries". The exercises are
   "coach or physio supervised; not proven to prevent injury", so I added a rule that rejects "prevent", "reduce the risk/chance/injury" and "protect against"
   (test `test_preventive_claims_are_rejected`) and re-ran the audit. The plans above pass it.
2. A "high" level that comes from a percentile is relative. The facts now say so and the model is told to say "relative to other videos in this project";
   two of the three plans now do, but this is a prompt instruction, not a check.
3. **The checks verify that a cited card exists, not that it supports the sentence.** The shoulder-rotation findings cite the internal-oblique and side-of-body cards
   (alway2026, orchard2010), which are about injuries on the non-bowling side and say nothing about shoulder rotation; only the morton2014 disc card mentions
   counter-rotation. Please judge whether the citations are acceptable.
4. Numbers such as "71.7 degrees" are 2D proxy values, shown with a degree sign; they are not laboratory angles.
5. The summary and findings are generic and sometimes repeat the same region three times.

## What I would like you to judge
- Are the 18 exercises (9 lower back, 9 front leg, 5 general; each tied to a source id and carrying the caution "coach/physio supervised; not proven to prevent
  injury") safe and sensible as general exercises? Which may be marked `reviewed: true`?
- Is the wording acceptable for a bowler to read?
- Should the plan carry numbers at all?
