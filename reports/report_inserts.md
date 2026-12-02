# Text for the dissertation tables, the viva and the recording

Drafted 2026-11-17 from `Open items and your answers - filled.docx` (answers written by an AI in an expert role, **not by a human reviewer**) and from the measured results in `reports/results.md`. Check every sentence before you paste it into the report.

## 1. Technology table (what was built)
| Used | Not used |
|---|---|
| Python 3.11 library `bowlrisk`, Streamlit app, MediaPipe Pose Landmarker (full), OpenCV and ffmpeg, SciPy filtering, Ollama with `llama3.1:8b` and `nomic-embed-text`, ChromaDB, SQLite, Three.js r160 (3D body in the browser), Plotly, pytest | FastAPI, Celery, Redis, PostgreSQL, S3, GPT-4o, AWS |

## 2. Targets table (each as measured, not measured, or replaced)
| Target | Status | Number |
|---|---|---|
| Choose a pose model by measurement | Measured | MediaPipe full, PCK@0.2 0.71 on 35 frames (tie with YOLOv8x 0.71, MediaPipe heavy 0.69, YOLOv8m 0.60); labels made by an AI assistant and spot-checked by an AI (8 good, 2 unsure, 0 wrong of 10) |
| Joint-angle error | Measured | Trunk lean median 3.3 deg (n=35); knee angle from behind 12 to 16 deg, not usable |
| Event timing (foot contact, release) | Not met | 2.3 to 2.8 frames (67 to 100 ms) mean error, about half within 2 frames; guide target was 1 frame and 80% within 2 |
| Metrics robust to event timing | Not met | event-timing range is 0.55 to 2.0 times the real spread between deliveries |
| Indicative score and levels | Built, not validated | 122 low, 30 moderate, 17 high, 14 not assessed; confidence low for all; levels marked relative to the 183 deliveries |
| Front-leg region | Not assessed | needs a side view; none available |
| Landing-load index | Replaced (force not possible from video) | relative index; 36% of values outside a plausible range; hidden in the app |
| Technique drift | Replaced by a short-spell version | 36 bowler spells of 2 to 6 clips, first 2 versus last 2; 6 of 144 pairs flagged |
| Learned model against expert labels | Not measured | no expert labels |
| Injury prediction | Not claimed | no injury outcomes exist |
| Local coach with checks | Measured | see the coach audit in `reports/results.md` (exercises chosen by fixed rules; the model only writes the explanation) |
| Reproducibility of the same clip | Measured | same overall level and score on 24 of 24 re-runs after the app stopped re-encoding clips (it was 20 of 24 before) |
| Expert review of thresholds and plans | Not completed | no human reviewer's answer recorded |

## 3. Roles table
The repository shows the owner's work only, but the project synopsis names a second author and a guide. **Write exactly who did what; do not write "built alone" unless that is true of the whole project.** For the software in this repository: design decisions, data work and running were done by the owner with an AI coding assistant (Claude Code), which wrote code, ran the experiments and made the pose labels. Fill in the guide's and second author's contributions yourself.

## 4. Viva crib
- **Joint angles:** MediaPipe points filtered at 10 Hz. They are 2D angles from a broadcast-style camera, not laboratory measurements.
- **Level:** a metric compared with a laboratory reference band (3D, not directly comparable) or ranked against the 183 deliveries in this project. It is not a risk level.
- **Score:** 100 times the highest region index, rounded to 5. It is not a probability.
- **Injury types:** taken from the evidence pack and shown only for a moderate or high region. They are "linked in studies to this pattern", not a diagnosis.
- **Plan:** the exercises are chosen by fixed rules from an 18-exercise library; the local model only writes the explanation from retrieved cards; code checks the text. It is a starter routine, not a prescription, and the exercises are unreviewed.
- **How do you know it predicts injury?** It does not; there are no injury outcomes in the data.
- **How accurate is it?** Pose PCK@0.2 0.71 on 35 frames; event timing off by 67 to 100 ms; trunk lean error about 3 deg; same clip gives the same level on re-run (24 of 24 after the fix).
- **Who checked the exercises?** Nobody qualified yet; the app says so. An AI gave advice in an expert role, which is recorded as advice only.
- **Why are all clips from behind?** That is the dataset (Kaggle, broadcast footage). Side-view footage is the first piece of future work.

## 5. Screen recording script (3 to 5 minutes, Windows key + G)
Updated 2026-12-02 for the 3D views.

Before recording:
- Restart Streamlit (`streamlit run app/streamlit_app.py`) and run one clip once to check it works. On this laptop Windows Smart App Control has sometimes blocked the pose library; restarting the laptop cleared it once.
- Maximise the browser window so the video and the 3D body sit side by side at a good size.
- Have two short clips ready: one that came out moderate or high ("unusual in this sample") and one ordinary low clip. Check the bowling arm for each. The footage is private academic material: keep the recording private too.

Show, in order:
1. The words "indicative" and "not a diagnosis", the data-scope line and the "not yet reviewed" notice.
2. Choose camera view and bowling arm, upload the moderate or high clip, answer the pain question "No current pain and no past stress fracture", tick consent, press **Analyse video**.
3. **Your video and the 3D body:** press play, then 0.25x; use **Back foot lands**, **Front foot lands** and **Release**; drag the body to turn it, or press Behind, Side and Front. Say: "The body repeats the pose the model estimated from one camera. Depth is approximate. It is a picture of the data, not a measurement."
4. **Where the pattern sits on the body:** the still heat-map body. Say: "This is a generic body, not the bowler's pose. The colour repeats the region level and adds no evidence."
5. The score line, the "Confidence: LOW" marker, the "relative to the 183 deliveries" wording and the injury types "linked in studies to this pattern".
6. **Write a 2-week plan:** point to the unreviewed-exercise warning and the background reading.
7. **Save this session**, then open **History**.
8. Upload the low clip and show the difference.
9. Answer "Yes" to the pain question and show "see a physiotherapist or doctor" with no plan.

Do not demonstrate a long video as a strength: on a stitched 40 s test the app found 4 of 6 deliveries (see limitations).

## 6. Future work (first item first)
1. Side-view footage at 100 to 120 FPS (side-on camera at right angles to the run-up plus a rear camera, fast shutter, fixed tripod, a 1 m scale in frame, 5 to 10 bowlers with 6 or more deliveries each, written consent including a parent or guardian and club for under-18s, clips kept private). This is needed for the front-leg region and for better event timing.
2. Within-bowler change as the headline result when 4 or more deliveries exist.
3. Action classification (side-on, semi-open, front-on, mixed) as a descriptor.
4. Optional workload entry, an age or level selector, a shoulder region.
5. If an expert is found: two independent raters, blind to the scores, 60 deliveries from 5 or more bowlers, to compare rules and a learned model.
