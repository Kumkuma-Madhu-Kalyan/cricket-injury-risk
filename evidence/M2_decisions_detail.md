# DECISIONS - Milestone 2 evidence pack (rebuilt from scratch, 2026-10-28 to 2026-10-29)

Project: Computer Vision-Based Injury Risk Assessment Platform for Sports Players (cricket fast bowling only).
Author: Kumkuma Madhu Kalyan. Pack built from all 300 papers in `papers/all in one` (54 Core, 107 Useful, 139 Background).

## D1. How the 300 papers are used (reviewer's reply, as relayed by the student)
The reviewer said this is an upcoming personal college project, that accuracy of each paper's information is not the concern,
that the evidence should be whatever best solves the user's problem, that grades A/B/C should not be worried about, and that all
300 papers act as the question-and-answer bank. So:
- Every paper was read (full text for the cricket papers; only the relevant chapters for the very large non-cricket books).
- Every paper is in `sources.csv` (300 rows, unique source_id, first column) and `source_map.csv` (paper number, tier, PDF file, pages, population, depth, notes).
- `qa_bank.jsonl` / `qa_bank.csv` hold 6,326 question-and-answer entries, each with source paper and PDF page range.
- `kb/` holds 54 short cards in my own words, one source each, built from the bank. `thresholds.yaml`, `regions.yaml` and `exercise_library.yaml` draw only on papers in `sources.csv`.
- The earlier graded pack (300 papers, no grade A, 19-item will-not-use list) is superseded and not used.

## D2. The `evidence` letter is a weight code, not a grade
`score.py` requires a letter A, B or C on every scored metric and uses it as a weight (A 1.0, B 0.6, C 0.2).
Following D1, I did not grade papers. The letter now means how the metric is measured:
- B = measured directly from the video in 2D, with bands that come from numbers in the papers (shoulder_rot_2d_deg, lat_flex_release_deg, lat_flex_ffc_deg, front_knee_ffc_deg).
- C = estimated or proxy quantities (monocular 3D rotation, load_index) and descriptive metrics with no band.
- No metric is A, because none of them has a validated cut-off for phone video.
Consequence for the code: a region is capped at "moderate" unless an A or B metric in it is high. Because the directly measured metrics are B,
one B metric alone (for example the front knee) can make a region "high". The metric carries `contested: true` where the papers disagree and the app should
say "papers disagree". The score is therefore a technique-pattern indicator, never a probability. Confidence is never "high" (code rule).

## D3. Bands chosen (all in thresholds.yaml, with `literature` lines and source ids)
- `shoulder_rot_2d_deg`: low 0-30, moderate 30-40, high 40-180. Edges: 30 deg (mixed-action rule, portus2004/ranson2008/ferdinands2010) and 40 deg (foster1989; sims2021).
- `lat_flex_release_deg`: low 0-40, moderate 40-48, high 48-90. 40 deg from krishna2018 and arumugam2023; 48 deg is the lower injured-group mean (stuelcken2010 48.6; bayne via bandara2019thesis 49.8) against non-injured means 42.0 and 40.2.
- `front_knee_ffc_deg` (interior angle, 180 = straight): low 0-167, moderate 167-173, high 173-180. Equivalent to 13 deg flexion (krishna2018, arumugam2023) and 6.6 deg flexion (harnett2022 citing Crewe 2013).
- No band was invented where papers gave none: lat_flex_ffc_deg, shoulder_rot_3d_deg and all descriptive metrics have `bands: null`, so the code falls back to percentiles of the bowler's own data and says so.
These are group-level lines from lab data. Applying them to a phone-video estimate is an approximation; the real error is unknown until M6/M7 measure it. `angle_error_deg` and `timing_uncertainty` are `null` for the same reason.

## D4. Front-knee direction differs from the starter template
The starter's `front_knee_ffc_deg` said `lower_riskier`. In `compute.py` the knee angle is the interior hip-knee-ankle angle (180 = straight), and the papers flag a straighter front knee,
so I set `higher_riskier`. Check this against `compute.py` if the convention is ever changed. The same file records that the papers also disagree on the front knee
(injury versus bowling speed; knee flexion absorbing force), see `conflicts`.

## D5. Papers that disagree stay side by side
Nothing was averaged into one number. Each contested metric lists `literature` (source, PDF page, value, population) and `conflicts` (claim, against). Main conflicts:
- Shoulder counter-rotation: cut-offs of 10, 20, 25, 30, 40, 44 deg; foster1989, portus and ferdinands2010 against alway2021, lucente2022, sims2021, dennis2005thesis, ranson2007thesis, schaefer2017thesis, stuelcken2010.
- Lateral flexion direction (toward or away from the bowling arm) differs between bayne (bandara2019thesis, forrest2017, farhart2023) and alway2021, ranson2008 (via arun2025), senington2020, sims2021.
- Front knee, stride, workload shape (u-shaped in dennis2005thesis at 123-188 deliveries a week, 3-4 days rest, against one-sided in other cohorts), and the time window of load (21-28 day lag against 17 days/100 overs in sporthealth2015).
- Some papers restate each other or share a dataset; this is flagged in the N notes of the reading log and in `source_map.csv`.

## D6. "Will not use as a trigger" list
19 items in `thresholds.yaml` (`will_not_use_as_a_trigger`), each with the reason and the papers. They include any single counter-rotation cut-off as a yes/no line, the mixed-action label alone,
hip-shoulder separation 30 deg, a workload ratio threshold as a trigger, a 3D estimate as a diagnosis, imaging/clinical/lab tests as app outputs, and population averages applied to one bowler.

## D7. Safety wording in the app (product decision, not an evidence grade)
- Always: "Indicative technique pattern, not a diagnosis and not a probability of injury." No numeric injury probability. Confidence never "high".
- Never clear anyone to bowl; never say "you have", "you will get injured", "guarantee", "definitely", "certainly" (the coach audit already checks this).
- Red flags show a "see a clinician" message and no score: age under about 20 with persistent back pain, night pain, pain over about 4 weeks, any numbness or weakness, bladder/bowel/saddle symptoms, fever or weight loss, gait change, recent trauma, one-sided pain on extension, sudden pain over the lower ribs opposite the bowling arm (alway2026abdomen p16).
- Imaging, clinical and lab tests stay examiner-only. Every exercise carries "coach/physio supervised; not proven to prevent injury" and `reviewed: false`.

## D8. Camera and video-input rules (from the papers)
- Record in 2D with the camera still: back or front view for lateral flexion and shoulder rotation, side view for knee and trunk lean.
- A phone at 25-30 fps gives 33-40 ms per frame, and foot impact lasts about 10-40 ms (zatsiorsky2000book p592), so foot-contact timing can be one frame off. souaifi2025ai p29 asks for 200 Hz or more in overhead sports. Treat timing metrics as coarse.
- Pose-estimation joint-angle error is about 2-8 deg (choo2022pn p11-13); about 5 deg is the commonly cited limit. Bands narrower than about 5 deg are inside the noise (hence the margin in `score.py`).
- Record delivery type, handedness, sex, age/maturation and bowling action with each clip; the papers show these change the numbers (`population_flags` in thresholds.yaml).
- Several deliveries per bowler are needed before a pattern is shown (code rule).

## D9. Regions and knowledge-base cards
- Two regions: lower_back (lumbar bone stress injury, lumbar disc degeneration, side strain) and front_leg (hamstring strain, posterior ankle impingement, front-knee pain, lower-limb bone stress injury). Every injury type has 5 or more cards and a source in `regions.yaml` comments.
- No shoulder region: shoulder injuries are in the papers (for example vadamalai2026case) but the app has no shoulder metric, so they are a known scope gap, not carded.
- 54 cards, bodies 58-103 words, each with `limits`. `kb_checks.yaml` (13 checks) was written before the first search was run. Result with the word-matching embedder (`build_kb.py --hash`): 13 of 13 found an expected card in the top 3.
  Honest caveat: the queries share many words with the cards, so this is a generous test, and the Ollama nomic-embed-text path was not run here (no Ollama in the build environment). Re-run `python scripts/build_kb.py` on your machine.
- Pages in card headers are PDF page indexes, not printed page numbers.

## D10. Validation run (build environment, 2026-10-29)
- `score.load_specs` reads 11 metric blocks; documentation sections without `region` are skipped. `assess` returns sensible levels for test values.
- `build_kb.py --hash`: 54 cards passed, 0 problems. Exercise library: 18 loaded, 0 problems (9 lower_back, 9 front_leg, 5 general).
- Starter test suite: 185 of 186 pass. The one failure, `test_app_runs_in_demo_mode...`, expects DEMO MODE and now fails only because real evidence files exist (the app starts in real mode with no errors).
- Not done: Ollama embeddings, a real Ollama coach plan, real phone videos (M6/M7).

## D11. Known limits of the reading
Table text in PDFs is flattened by extraction (numbers in some tables were mapped by order or missing); reference lists, consent forms and appendices were mostly skipped;
very large non-cricket books were read only in relevant chapters; a few PDFs contain unrelated articles or are duplicates (see `source_map.csv` notes). Page locators are PDF page indexes.
A spot-check of the cards against the PDFs found and fixed several wording errors (for example a prospective study mislabelled as retrospective); more may remain, so please spot-check the numbers you use in the report.
