# Draft changes to the dissertation

Drafted 2026-12-02 by an AI assistant (Claude Code) from `Mini_Project_Dissertation.docx` (the August 2026 development-phase version) and the
measured results in this repository. **Your original file was not changed.** Check every sentence and rewrite it in your own words before you
use it. Paragraph numbers are not given; find each place by its heading.

## 0. Read this first

The current report describes the **plan**. The project that was **built** is different. Fix these before anything else.

1. **Systems that do not exist.** FastAPI, Celery, Redis, PostgreSQL, pgvector, AWS S3, EC2, Docker, JWT login, user accounts, encryption at
   rest, Next.js, GPT-4o, OpenAI embeddings, an XGBoost risk classifier, SHAP, a professional reference library, a skeleton-overlay video.
   None of these are in the software. Remove them or move them to future work.
2. **Claims the data cannot support.** "Predict", "prevent", "preventable", "injury risk score", "clinically relevant", "elite-standard",
   "proactive alerts", "democratises". There are no injury outcomes in the data, so nothing about injury was tested. Use "indicative technique
   pattern".
3. **"Successfully achieved its seven core objectives"** (Conclusion). Not true. Use the objectives table in section 3 below.
4. **Every `[TO BE ADDED]`** must be filled or removed.
5. **References.** I did not check any of them. Open each one and confirm that it exists and says what your sentence says. Start with the two
   "Farahani" entries (the text describes a systematic review of motion capture; the list gives a paper on neural networks and one on modelling),
   the market-size figures, and the "[TO BE ADDED]" DTW citation. The papers the software actually uses are listed in `evidence/sources.csv`.
6. **Authors and division of labour.** The report names two authors and Appendix D splits tasks that include a backend, Docker and XGBoost, which
   were not built. This repository shows one owner's work. Write what each person really did. I cannot know that.
7. **AI assistance.** An AI coding assistant wrote code, ran the experiments, labelled the pose frames and drafted text. Your declaration says
   the work is your own. **Check your university's rule on AI use and declare it.** A draft sentence is in section 12; ask your guide.
8. **Dates.** The cover says August 2026 and the project deadline (30 November 2026) has passed. Confirm the date to print with your guide.
9. **Pictures.** The reference list says images were generated with Google Gemini. Replace diagrams that show systems you did not build, and
   label any generated picture as an illustration.

## 1. Title and abstract

Keep the title only if your guide accepts it; "technique assessment" is closer to what was done than "injury risk assessment".

**Draft abstract**

> Fast bowlers have a high rate of overuse injury, and three-dimensional motion capture is not available to most players. This project builds and
> evaluates a local software tool that takes a video of a fast bowler, estimates body landmarks with MediaPipe Pose Landmarker, finds back-foot
> contact, front-foot contact and ball release, computes a small set of technique measures, and shows an indicative technique pattern for body
> regions, linked to injury types that published studies associate with such patterns. The data are 183 back-view clips, at 30 frames per
> second, of 36 professional pace and medium-pace bowlers. MediaPipe was selected by a fixed rule on 35 hand-labelled frames (PCK@0.2 = 0.71,
> a tie with YOLOv8x). Median trunk-lean error was 3.3 degrees, but detected events differed from frames chosen by eye by 67 to 100 ms on
> average, and this timing error is about as large as the differences between deliveries. Confidence was therefore low for every delivery. A
> starter exercise routine is built by fixed rules, with a local language model (llama3.1:8b) writing only the explanation, and the result is
> shown with the video beside a three-dimensional body. The data contain no injury outcomes, so the tool is not a diagnosis, not a probability
> of injury and has not been shown to prevent injury. The thresholds and exercises have not been reviewed by a qualified coach or
> physiotherapist.

## 2. Chapter 1: Introduction

- **Background and Motivation:** keep the first paragraph if its sources check out. In the second, delete "detectable, quantifiable, and ...
  preventable". Delete the market-size paragraph unless you have read that report.
- **Problem Statement:** keep the cost of laboratory systems. Delete "players spend ... for injuries that could have been predicted and prevented".

**Draft aim**

> To build and honestly evaluate a tool that estimates, from ordinary video of a cricket fast bowler, a small set of technique measures and shows
> an indicative technique pattern, and to find out how far single-camera, 30 FPS footage can support such measures.

## 3. Objectives (replace the list, and use this table in the Conclusion)

| Original objective | What happened |
|---|---|
| Compare YOLOv8-Pose and MediaPipe on 60 to 120 FPS video | Done on 30 FPS video: four model variants, 35 labelled frames; MediaPipe full chosen (tie) |
| Joint angles, filtering, ground reaction force | Angles and filtering done. Force could not be estimated from this video; a relative load index was tried and rejected |
| Fatigue drift with real-time alerts | Replaced: change between the first and last deliveries of a short set of clips. No alerts, no claim of fatigue |
| DTW comparison with professionals | Partly: DTW finds the most similar deliveries of the same bowler. No professional reference library |
| XGBoost Injury Risk Score 0 to 100 | Not done: no expert labels or injury outcomes. Replaced by a rule-based indicative score, not validated |
| RAG coach | Done locally (ChromaDB, Ollama). Exercises chosen by fixed rules; the model writes only the explanation. Not reviewed |
| Containerised cloud web application | Not done. Local Streamlit application on one laptop |

**Scope.** In: back, side or front view video of one fast bowler (only the back view was evaluated); up to 10 minutes (long videos were barely
tested); lower back region; front leg region only with a side view. Out: batting, fielding, spin bowling, shoulder injuries, diagnosis,
prediction, live analysis.

**Beneficiaries.** The tool is validated for no user group. Write "possible future users" and name coaches and physiotherapists only.

## 4. Chapter 2: Literature review

- Keep the biomechanics, motion-capture, pose-estimation, DTW and retrieval sections after checking the references.
- Add that the studies **disagree** on trunk lean and shoulder counter-rotation, and that a 2023 review found no low-risk-of-bias study among the
  25 it included (see `reports/limitations.md` item 3 and the `conflicts` entries in `evidence/thresholds.yaml`).
- Add that most published cut-offs come from three-dimensional laboratory measurements and are not directly comparable with 2D video angles.
- Shorten the XGBoost and SHAP text, or move it to future work.
- Delete "a novel contribution of this project" (DTW) and "no existing system integrates..." unless you have searched for this properly.
- Table 2.1: change the last column to what this project really does for each row.

## 5. Chapters 3 and 4: analysis and design

**Draft functional requirements** (replace Table 3.1)

| ID | Requirement | State |
|---|---|---|
| FR-01 | Accept an uploaded video of a fast bowler | Built |
| FR-02 | Estimate body landmarks in each frame | Built |
| FR-03 | Find deliveries and three key events | Built; below the accuracy target |
| FR-04 | Compute technique measures suited to the camera view | Built |
| FR-05 | Show a level per body region, a 0 to 100 score and a confidence | Built; not validated |
| FR-06 | Ask about pain and injury history before any assessment | Built |
| FR-07 | Show the video beside a 3D body, and a heat-map body | Built |
| FR-08 | Write a two-week starter routine with background reading | Built; exercises unreviewed |
| FR-09 | Save sessions and show history | Built |

**Non-functional:** runs locally with no data sent out; analysis of a 0.7 to 2.1 s clip took 2 to 9 s (CPU); no login, no encryption.

**Hardware used:** Windows 11 laptop, Intel Core i5-12500H, NVIDIA RTX 4060 laptop GPU (8 GB). **Software:** Python 3.11, MediaPipe, Ultralytics
(bake-off only), OpenCV, ffmpeg, SciPy, NumPy, pandas, Streamlit, Three.js r160, Plotly, SQLite, ChromaDB, Ollama (`llama3.1:8b`,
`nomic-embed-text`), pytest. Take exact versions from `requirements.lock.txt`.

**Draft architecture** (replace chapter 4's services, API, database tables and cloud sections)

> The system is one Python library (`bowlrisk`) with a Streamlit user interface, running on a single computer. A video passes through intake
> checks, pose estimation, filtering, event detection, view-dependent measures, and rule-based scoring. Rules and cut-offs are kept in two
> readable files (`evidence/thresholds.yaml` and `evidence/regions.yaml`). Sessions are stored in a local SQLite file. Evidence cards are
> indexed in ChromaDB and retrieved for a local language model that writes the explanation. The 3D views are drawn in the browser with
> Three.js. No account, server or cloud service is used.

Draw a new block diagram and data-flow diagram with exactly these steps. For the database, list the one sessions table in `src/bowlrisk/app/db.py`.

## 6. Chapter 5: Methodology and dataset

**Draft dataset section** (replace the three datasets)

> The video data are the public Kaggle set "cricket-bowling-video-dataset" by Raiyan Sayeed (licence not stated; used privately for study and
> not redistributed): 259 clips of 50 bowlers, filmed from behind, 1080 x 1920 pixels, 30 FPS, 0.5 to 3.5 s, one delivery each. Spin bowlers (14
> bowlers, 76 clips) were excluded as out of scope using a name list based on general knowledge. 183 clips of 36 pace and medium-pace bowlers
> were accepted (39 left-arm and 144 right-arm clips; the bowling arm was also taken from public knowledge). The camera pans or zooms in most
> clips (median background shift 17 pixels per frame). The knowledge base was built from a set of 300 papers, summarised into 54 evidence cards,
> with a library of 18 exercises.

**Remove** yt-dlp collection, amateur data, data augmentation and resizing to 640 or 256 pixels (not done).

**Draft method**

> *Pose.* MediaPipe Pose Landmarker (full), 33 landmarks, run on every frame.
> *Filtering.* A fourth-order zero-phase Butterworth filter with a 10 Hz cut-off. The planned rule would have given 6 Hz at 30 FPS; plots of
> ankle and wrist tracks led to 10 Hz (see DECISIONS.md).
> *Events.* Release is the highest bowling-wrist position, relative to the shoulders, near a point where the arm is clearly overhead. Front-foot
> and back-foot contact are where the speed of the foot falls below a set share of its preceding peak (40% for clips of 20 s or less, 25% for
> longer videos). In the short clips, foot speed is corrected for camera movement estimated from the background. Videos longer than 20 s are first
> scanned coarsely and then analysed around each delivery found, without the camera correction.
> *Measures (back view).* Trunk lean at front-foot contact and at release, a 2D and a model-3D estimate of shoulder rotation, and two phase
> durations. Front-knee angle, forward lean and stride length need a side view and were not assessed.
> *Levels and score.* Each measure is compared with a band taken from published studies where one matches, otherwise with the 50th and 80th
> percentiles of this project's own deliveries ("relative"). A region index below one third is low, below two thirds moderate, otherwise high.
> The score is 100 times the highest region index, rounded to 5. It is an ordering, not a probability.
> *Change over a set.* With at least four deliveries, the first two and last two are compared; a difference of two noise units is flagged.
> *Similar deliveries.* Dynamic time warping on joint-angle curves within each bowler.
> *Coach.* Code chooses the exercises, weeks and doses by fixed rules. The language model writes a one-sentence summary and one finding per
> flagged region from retrieved evidence cards, and code rejects wrong wording, numbers and citations.
> *3D views.* The moving body repeats MediaPipe's estimated 3D landmarks. The still body is a generic figure coloured by region level.

**Remove** the vGRF equation as a method (report it only as the rejected load index, `src/bowlrisk/load/proxy.py`), the 12-feature table, the
XGBoost training section and Table 5.3, and the OpenAI/pgvector pipeline.

## 7. Chapter 6: Implementation

Replace the six phases with the real order of work: evidence pack; data and intake; pose comparison; filtering and angles; events; measures;
load index (failed); scoring; drift; similar deliveries; knowledge base; coach; application; 3D views; testing. Development was on Windows 11
with Git (no Docker, no CI pipeline, no linter configuration is claimed). Add two or three short code extracts you can explain in the viva, for
example event detection (`events/detect.py`), the level rule (`risk/score.py`) and the plan checks (`coach/plan.py`).

## 8. Chapter 7: Testing (rename from "Testing Plan")

Delete the "not yet executed" note, the API integration tests, the load tests and the planned test-case tables.

> Automated tests were written with pytest. All 209 tests passed on the development laptop (2 December 2026), with 93% code coverage; a fresh installation earlier the same day passed all 205 tests that existed then. They cover angle calculation, filtering, event detection on simulated bowlers, scoring,
> drift, DTW, retrieval, plan checks, the 3D data and the application flow. Real-video model runners are only partly covered. The application
> was also exercised in a browser on real clips by script. No usability study, load test or test with users was done.

Also report: a clip of a left-arm bowler gave the left wrist as the higher one at release in the 3D data; on videos made by joining short clips,
the long-video method found 4 of 6 deliveries with 5 s pauses between them, and 6 of 24 when clips were joined back to back (the method assumes
deliveries are at least 3 s apart, so that second test is harsher than a real session). These are artificial videos, not real continuous footage.

## 9. Chapter 8: Evaluation (rename from "Evaluation Plan"; these are the results)

Delete the planned targets (PCK@0.5 of 85%, recall 85%, and so on): the study used a different metric and labels, so they cannot be compared.

**8.1 Pose model comparison** (35 frames, 12 clips, 219 joints)

| Model | PCK@0.1 | PCK@0.2 | Median error (torso lengths) | Seconds per frame |
|---|---|---|---|---|
| MediaPipe full | 0.33 | 0.71 | 0.14 | 0.02 |
| YOLOv8x | 0.27 | 0.71 | 0.15 | 0.06 |
| MediaPipe heavy | 0.28 | 0.69 | 0.15 | 0.05 |
| YOLOv8m | 0.23 | 0.60 | 0.17 | 0.04 |

State plainly: PCK is normalised by torso length at 0.2; the labels were made by an AI assistant, with one labeller; an AI second look at 10 of
them found 8 good, 2 unsure, 0 wrong; no person has checked them.

**8.2 Angle error** (against the same labels): trunk lean median 3.3 degrees, mean 5.4, worst 15.5 (n = 35). Knee angle from behind median 12 to
16 degrees: not usable.

**8.3 Event timing** (12 clips, frames chosen by eye, themselves about 2 frames uncertain): mean absolute difference 2.3 to 2.8 frames
(67 to 100 ms), about half within 2 frames. The target of 1 frame was not met.

**8.4 Sensitivity to event timing** (events moved by up to 2 frames)

| Measure | Change from timing | Spread between deliveries (p10 to p90) | Ratio |
|---|---|---|---|
| Lean at front-foot contact (deg) | 21.9 | 29.3 | 0.75 |
| Lean at release (deg) | 16.2 | 15.5 | 1.04 |
| Shoulder rotation 2D (deg) | 23.6 | 34.6 | 0.68 |
| Shoulder rotation 3D (deg) | 33.8 | 61.4 | 0.55 |
| Back-foot to front-foot (ms) | 266.7 | 366.7 | 0.73 |
| Front-foot to release (ms) | 266.7 | 133.3 | 2.00 |

**8.5 Scores** (183 deliveries): 122 low, 30 moderate, 17 high, 14 not assessed. Confidence low for all; 153 (84%) have a measure within its
error margin of a band edge. All "high" results come from the relative lean measure.

**8.6 Other results**

- Landing-load index: 36% of values outside a plausible range. Rejected and hidden.
- Change over a set: 6 of 144 pairs flagged; causes not checked in the video.
- Similar deliveries: 95 deliveries compared; not checked in the video.
- Retrieval: expected card in the top 3 for 13 of 13 test queries (11 first); word matching did equally well, so the test is weak.
- Coach: 67 plans, 57 valid on the first try, all 67 within 3 tries, no fixed-text fallback, median 4 s.
- Repeatability: after the application stopped re-encoding clips, 24 of 24 re-runs gave the same level and score (before: 20 and 12).

**8.7 Not evaluated:** injury prediction, a learned classifier, side or front views, other frame rates, phones, night footage, women, juniors,
club players, expert agreement, usability.

## 10. Chapter 9: Discussion

Replace "anticipated" text. **Draft**

> The main finding is a limit. With one camera behind the bowler at 30 FPS, trunk lean could be measured with a median error of about 3 degrees,
> but the moment at which to measure it was uncertain by two to three frames, and that uncertainty moved the measures about as much as bowlers
> differ from each other. The levels are therefore weak evidence, and the application says so. Front-leg mechanics could not be assessed at all
> from behind. The published cut-offs come mostly from laboratory 3D measurements and conflict with each other. The tool is useful for showing
> how such a pipeline behaves and what footage it would need, not for judging a player's risk.

- **Comparison with related work:** remove "no existing system occupies".
- **Ethics (replace):** video stays on the local computer and is not sent to the internet. Be accurate about copies: the working folder with the
  upload is deleted when the analysis ends (unless the app is closed or crashes during it); one copy for playback is kept and is removed only
  when a video is analysed at least a day later. The app can be opened from other computers on the same network if the firewall allows. Then: consent box; pain question with referral; no diagnosis wording; unreviewed exercises labelled; footage of identifiable professional players used
  privately for study only; data are adult male professional bowlers (check this is true of all 36 before you write "male").
- **Limitations (replace):** summarise `reports/limitations.md` (all 19 items matter; do not drop items 1, 5, 6, 8 and 13).

## 11. Chapter 10: Conclusion and future scope

**Draft conclusion**

> A local tool was built that turns a bowling video into measures, an indicative technique pattern, a 3D view and a starter routine. Several
> planned parts were not possible or were not built (see the objectives table). The pose estimate was adequate for trunk lean, but event timing
> was not accurate enough for confident levels, and no injury outcomes or expert labels were available to validate anything. The next step is
> better data, not a bigger model.

**Future work:** use section 6 of `reports/report_inserts.md`.

## 12. Declaration of AI assistance (draft; follow your university's rule)

> An AI coding assistant (Claude Code) was used to write and test code, run experiments, produce the hand labels for pose evaluation, summarise
> literature and draft text. I directed the work, made the project decisions and checked the content. I am responsible for what is submitted.

Only sign it if the last two sentences are true. Read the code and the decisions you will be asked about in the viva.

## 13. Appendices

- **A. Installation and user manual:** replace Docker, AWS and OpenAI with the steps in `README.md` and the screen steps in section 5 of
  `reports/report_inserts.md`. There is no account to create.
- **B. Mathematics:** replace the centre-of-mass derivation with the joint-angle formula, the Butterworth filter and the score rule.
- **C. Gantt chart:** make it from the dated entries in `LOG.md`. Check the dates against your own memory first.
- **D. Division of labour:** write it yourselves (see section 0, item 6).
- **Add:** screenshots of the application (no identifiable player unless your guide agrees).
