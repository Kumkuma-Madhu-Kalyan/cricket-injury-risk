# Limitations

Every number below was measured in this project on the data named; where something was not measured it says so.

1. **No injury outcomes.** The data hold no injury outcomes, so the score has not been tested against injury. It orders deliveries by how
   far their technique sits toward patterns that some studies link with injury. It is not a diagnosis and not a probability of injury.
2. **2D angles against 3D lab bands.** Most studies behind the bands measured angles in three dimensions in laboratories. This project
   measures angles projected onto a broadcast camera's picture, so the bands are used as an ordering and not as clinical cut-offs. The
   2D release lean has a median of 23 degrees, so the 40-degree line is almost never reached; the lean at front-foot contact has no sourced
   band and is a percentile among the project's own deliveries ("relative"), which calls about a fifth of deliveries "high" by construction.
3. **Conflicting literature.** The 2023 review used in M2 found no low-risk-of-bias study among the 25 it included, and the papers
   conflict on both the size and the direction of the lean and the shoulder counter-rotation (see `conflicts` in `evidence/thresholds.yaml`).
4. **Data.** 183 accepted clips from 36 pace bowlers (259 clips and 50 bowlers downloaded; 76 spin clips excluded by a name list from general
   knowledge), all one delivery per clip, all **back view**, all **30 FPS** (so all "low reliability"), 1080x1920, from one Kaggle set
   (Raiyan Sayeed, licence not stated, private academic use only, not redistributed). The camera pans or zooms in most clips (median
   background shift 17 px per frame). Which arm each bowler uses was filled from public knowledge (39 left-arm clips, 144 right-arm), not
   from the data.
5. **Pose.** MediaPipe full was chosen by the bake-off rule on 35 hand-labelled frames from 12 clips (PCK@0.2 = 0.71; it is a tie with
   yolov8x at 0.71 and mp_heavy at 0.69). **The labels were made by an AI assistant (Claude Code) from gridded crops, not by a person
   clicking**, with one labeller and skipped joints; the owner is spot-checking about 10. Hips are the weakest joint (about 0.5). The
   far leg and blurred, dark or interlaced clips are the weakest cases.
6. **Angle error and event timing.** Trunk-lean error against my labels: median 3.3 degrees (mean 5.4, worst 15.5, n = 35, includes my own
   labelling error). Knee angle from behind: median 12 to 16 degrees, not usable. Detected foot-contact and release frames differ from the
   frames I chose by eye by 2.3 to 2.8 frames on average (67 to 100 ms), only about half within 2 frames, on 12 clips (those frames are
   themselves +/- 2 frames). Moving every event by up to 2 frames changes the lean at front-foot contact by 21.9 degrees (p10 to p90
   spread between deliveries 29.3), the lean at release by 16.2 (15.5), the 2D shoulder rotation by 23.6 (34.6): **event-timing noise is
   about as large as the real differences between deliveries (ratio 0.55 to 1.04 for the angle metrics)**.
7. **Scores.** 122 low, 30 moderate, 17 high, 14 not assessed (183 deliveries). Confidence is "low" for all of them and 153 of 183 (84%)
   have a metric within its measurement margin of a band edge, so most levels are inside the measurement error. All "high" results come
   from the relative lean at front-foot contact. Bands were not moved to spread the scores.
8. **Back view only.** A back camera cannot give the front-knee angle, the forward trunk lean or the stride length, so the front-leg region
   is "not assessed" for every delivery. The lean seen from above and behind mixes lateral bend with forward bend and twist (the
   highest example, lean 59 degrees, is a bent-forward, twisted posture).
9. **Landing load.** A relative index, not a force; 36% of values fall outside a plausible 0.5 to 6 range; not used in any level.
10. **Drift.** Each clip is one delivery, so a "spell" is a bowler's 2 to 6 clips, which may come from different matches or cameras. The
    guide's 6-versus-6 rule was changed to 2-versus-2 (at least 4 deliveries). Six of 144 spell-metric pairs were flagged; none of the
    causes was checked in the video. It shows that technique changed, not that the bowler was tired.
11. **No learned-model comparison.** M12 (rules versus XGBoost versus baseline against expert labels) was not done: there are no expert
    labels. Nothing is claimed about a learned model.
12. **Retrieval and coach.** Card search found an expected card in the top 3 for 13 of 13 test queries with real embeddings (11 of 13 at
    rank 1); the word-matching fallback scores the same, so 13 queries do not separate them. The coaching plan is written by `llama3.1:8b` (Ollama, local), checked by seven rules plus a wording rule against preventive claims, and fell back to the exercise library in 2 of 47 audited plans (45 valid within 3 tries, 23 on the first try); only moderate and high deliveries were audited, and in the app 3 of 3 early plans fell back because the server held an old copy of the code (after a restart the model wrote a valid plan in 2 attempts). The citations are checked to exist, not to support the sentence. The 18 exercises are NOT reviewed (reviewed: false).
13. **Review.** Expert review of the thresholds and the plans was **not done**: the owner reported that the reviewer has seen the M10 package, but no reply was recorded; the M15 package (`reports/review_M15.md`) is pending. The thresholds shown on screen are marked unreviewed.
14. **Not tested:** side or front views, frame rates other than 30, night footage, phones, bowlers other than these 36 (and any spin
    bowler), women's or junior bowlers, long videos (only 0.5 to 3.5 s clips were run end to end; the coarse-pass code for long videos
    is covered by tests on simulated bowlers only).
15. **Reproducibility.** The same clip run through the app (re-encoded by ffmpeg, then pose) and through the batch path gave the same overall
    level in 20 of 24 re-runs (83%) and the same score in 12; the front-foot-contact frame differed on 10. A one-frame event change can change a
    level (Rauf 05: moderate 60 in the batch, high 100 in the app, because front-foot contact moved from frame 19 to 20).
16. **Demo and clean install.** The app was driven in a browser by script (no human file dialog). A fresh clone with a new virtual environment
    passed 190 of 191 tests (the one failure is the demo-mode test, by design). The screen recording is not made.
