# Review package for M10 (risk score and injury types)

Status: **pending**. Nobody qualified has reviewed the thresholds yet. Written 2026-11-13. Every screen and report must say "thresholds unreviewed" until a coach or physiotherapist has answered.

Please look at: `evidence/thresholds.yaml`, `evidence/regions.yaml`, `reports/bowler_summary.json`, `reports/review_M10_examples.png`, `data/processed/scores.csv`.

## What the score is
An ordering of deliveries by how far the measured technique sits toward patterns that some studies link with injury. It is **not a diagnosis and not a probability of injury**. There are no injury outcomes in the data (183 single-delivery back-view clips of 36 pace bowlers from one Kaggle set, all 30 FPS). Injury types are worded "linked in studies to this pattern". Red flags say "see a clinician".

## How a level is built (unchanged from the guide)
1. Metric to level: sourced bands where `thresholds.yaml` has them; otherwise the value's percentile among all 183 deliveries (below 50th = low, to 80th = moderate, above = high). That second kind is **relative** and by construction always calls about 20% of deliveries "high".
2. Levels to region: low 0, moderate 1, high 2; weights by evidence letter A 1.0, B 0.6, C 0.2; region index <1/3 low, <2/3 moderate, else high; a region is held at moderate unless a grade A or B metric is high.
3. Overall = highest region; score = 100 x highest region index, rounded to the nearest 5.

## Metrics a back camera gives, and what they use
| metric | grade | basis in this data | margin used for "borderline" |
|---|---|---|---|
| lat_flex_ffc_deg (trunk lean at front-foot contact) | B | **percentile (relative)**, no sourced band applies to a 2D angle | 10.9 deg |
| lat_flex_release_deg | B | bands 40/48 deg from the reviewed M2 pack (3D lab angles) | 8.1 deg |
| shoulder_rot_2d_deg | C (lowered from B in M8) | bands 30/40 deg from the pack | 11.8 deg |
| shoulder_rot_3d_deg | C | percentile (relative) | 16.9 deg |
| bfc_to_ffc_ms, ffc_to_release_ms, load_index | C | shown, not scored (direction none) | - |

Not computable from behind (need a side view): front knee angle at contact and its change, forward trunk lean, stride length. So the **front-leg region is "not assessed"** for every delivery and every bowler, and the app says why.

## Results on the real data
- 183 deliveries: **122 low, 30 moderate, 17 high, 14 not assessed** (no front-foot contact found). Scores: low 0-30, moderate 35-60, high 70-100.
- **Confidence is "low" for all 183** (30 FPS, percentile levels). **153 of 183 (84%) have at least one borderline metric**, so most levels are inside the measurement error. All 169 assessed deliveries use at least one relative (percentile) level.
- All 17 "high" deliveries are driven by lat_flex_ffc_deg (a percentile, so "high" means "among the top 20% of these 183 deliveries", not "dangerous"); only 3 also have a high 2D shoulder rotation and 1 a high release lean.
- Per bowler (median over 5-6 clips; bowlers with fewer than 5 clips get no level): 15 low, 6 moderate, 1 high, 14 not assessed.
- Event timing: the foot-contact times are 2 to 3 frames (67-100 ms) from my eye-chosen frames on 12 clips (only about half within 2 frames). Moving the events by 2 frames changes every metric by about as much as the real spread between deliveries (sensitivity ratio 0.55 to 2.0). Angle error (trunk lean, model vs my hand labels) median 3.3 deg.

## Things I would like you to judge
1. Are the **bands** (30/40 deg shoulder counter-rotation; 40/48 deg lateral flexion at release) acceptable to quote for a 2D image-plane angle, or should they be dropped to "relative" for all metrics? Our 2D release lean has median 23 deg, so the 40 deg line is almost never reached.
2. Is **ordering within the dataset** a sensible use of the lean at front-foot contact, given that the papers disagree about both its size and its direction (Bayne 2016 vs Alway 2021 vs Ranson 2008, see `conflicts` in thresholds.yaml)?
3. The **injury types** per region (`regions.yaml`): lower back = lumbar bone stress injury, lumbar disc degeneration, side strain; front leg = hamstring strain, posterior ankle impingement, front-knee pain, shin/foot bone stress. They are shown only for a region that came out moderate or high.
4. Wording on screens.

## Known weaknesses (please read before judging the numbers)
- The pose model is MediaPipe full; hand-labelled frames (35, back view) gave PCK@0.2 of 0.71, and **the hand labels were made by an AI assistant from gridded crops**, not by a person clicking; the owner is spot-checking about 10.
- The back camera is above and behind and pans or zooms in most clips. A "trunk lean" in the picture mixes lateral flexion with forward bend and twist. The 'high' example in the picture file (Kagiso Rabada, lean 59 deg) shows this: the trunk is bent forward and twisted, and the 2D tilt is large.
- The landing-load index is noisy (36% outside a plausible range) and is not used.
- The bowling arm of each bowler was filled from public knowledge, not from the dataset.
- Spin bowlers (76 clips) were excluded by a name list from general knowledge.
