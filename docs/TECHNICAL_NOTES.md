# Computer Vision-Based Injury Risk Assessment Platform for Sports Players (cricket fast bowling)

MSc Data Science project (Kumkuma Madhu Kalyan, CHRIST). Everything runs locally on one Windows laptop.

**What it is.** A video of a fast bowler goes in. Out come the detected delivery and its key moments, a few joint-angle metrics, an
**indicative technique pattern** (a level per body region and a 0 to 100 score), the injury types that some studies link with that
pattern, a 3D body with coloured regions, and a two-week **starter routine**: the exercises are chosen by fixed rules from an 18-exercise
library, and a local language model only writes the explanation, checked by plain code.

**What it is not.** It is **not a diagnosis and not a probability of injury**. The data contain no injury outcomes, so nothing here was
tested against injuries. Injury types are worded "linked in studies to this pattern". The exercises are "coach or physio supervised;
not proven to prevent injury". The app asks a pain and injury-history question first; a "yes" shows "see a physiotherapist or doctor" and no
plan. Levels marked "relative" are relative to the 183 deliveries in this project, not a sourced limit, and the app shows **confidence: low** as
large as the level. The data are adult professional pace and medium-pace bowlers on broadcast footage (back view, 30 FPS); it is not validated
for juniors, women or club bowlers. The thresholds and exercises have **not been reviewed by a qualified coach or physiotherapist** (see
`DECISIONS.md`; the filled answer sheet was written by an AI and is advice only).

## Install (what I actually did on Windows 11, Python 3.11)

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
# PyTorch first, CUDA build (pip's default Windows build is CPU only):
pip install torch==2.14.1+cu126 torchvision==0.29.1+cu126 --index-url https://download.pytorch.org/whl/cu126
pip install -r requirements.lock.txt
pip install -e .
```

You must download these yourself (they are not in Git):

| What | Where it goes |
|---|---|
| MediaPipe Pose Landmarker **full** (`pose_landmarker_full.task`) and optionally **heavy** | `models/` (from `storage.googleapis.com/mediapipe-models/pose_landmarker/...`) |
| Ollama, then `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text` | system |
| ffmpeg and ffprobe on the PATH (5.1 or newer for the intake tests) | system |
| The video data (Kaggle `raiyansayeed/cricket-bowling-video-dataset`, private academic use only) | `../data/` (never redistribute) |

On a laptop with a Windows Application Control policy, some DLLs (torch, grpc) can be blocked intermittently; retrying works. ChromaDB
is made importable without grpc by `src/bowlrisk/rag/_chroma_compat.py`.

## Run

```powershell
pytest -q                                   # 209 tests, all pass when Windows does not block a DLL (see below)
streamlit run app/streamlit_app.py          # http://localhost:8501
```

In the app press **Try a simulated bowler** (no video needed), then **Write a 2-week plan** and **Save this session**; open **History**.
To analyse a clip choose the view (the whole data set is back view) and the bowling arm, answer the pain question, tick the consent box and
press **Analyse video**. If Ollama is not running the explanation is fixed text and the app says so. Restart Streamlit after editing code or settings (it
does not reload library modules). The result page shows the video beside a 3D body that repeats the pose found in it (drag to turn, speed buttons
for slow motion), and a still 3D body with the regions coloured. The 3D library is `app/static/three.module.min.js` (Three.js, MIT licence, shipped
unchanged; the app fetches nothing from the internet). The upload's working folder is deleted after the analysis. One playback copy stays in `app/static/uploads/` (git-ignored) until a video is analysed a day or more later. Text for the report tables, the viva and the screen recording is in `reports/report_inserts.md`.

## Pipeline (milestones M0 to M17, see `DECISIONS.md` for every decision and `LOG.md` for each session)

| Step | Script | Output |
|---|---|---|
| M3/M4 manifest and intake | `scripts/make_manifest.py`, `scripts/intake.py` | `data/manifest.csv`, `data/interim/clips/` |
| M5 pose bake-off | `scripts/write_pose_gt.py`, `scripts/bakeoff.py` | `data/labels/pose_gt.json`, `reports/bakeoff_summary.csv` |
| M6 angle error | `scripts/angle_error.py mp_full` | `reports/angle_errors.csv` |
| M7 events | `scripts/run_pose_all.py`, `scripts/compute_camera.py`, `scripts/extract_deliveries.py` | `data/processed/deliveries/*.json` |
| M8/M9 metrics, sensitivity | `scripts/metrics_table.py --load`, `scripts/metric_sensitivity.py` | `data/processed/metrics.csv`, `reports/metric_sensitivity.csv` |
| M10 score | `scripts/score_deliveries.py` | `data/processed/scores.csv`, `reports/bowler_summary.json` |
| M11 drift, M13 similar deliveries | `scripts/drift_report.py`, `scripts/similar_deliveries.py` | `reports/drift.csv`, `reports/similar_deliveries.csv` |
| M14 knowledge base | `scripts/build_kb.py` | Chroma index in `data/processed/chroma` |
| M15 coach audit | `scripts/coach_audit.py` | `reports/coach_audit.csv` |
| M17 results | `scripts/collect_results.py` | `reports/results.md`; limitations in `reports/limitations.md` |

## What the tests cover, and what was run

Tests (`pytest -q`) cover the library on simulated bowlers and fakes: signal cleaning, angles, events, metrics, scoring, drift, DTW,
retrieval, the coach checks, the database and the app in demo mode. The real-video runners (`mediapipe_runner`, `yolo_runner`) are only
covered by running them (the bake-off and the 183-clip extraction), not by unit tests. The demo-mode app test removes the real evidence files in its temporary copy, so it runs in demo mode (it used to fail by design). If
Windows Smart App Control blocks a DLL (`WinError 4551`), tests that import scikit-learn (`tests/test_learn.py`) or the app's video analysis
cannot run until the block clears.

Run on real clips: pose bake-off (35 hand-labelled frames, 12 clips), events and metrics on all 183 accepted clips (36 pace bowlers),
scoring, drift, DTW, Chroma retrieval with real embeddings, and the coach audit (67 plans); the app was exercised in a browser on real clips,
and on 24 clips it gives the same level and score as the batch path.
Not run: any side-view or front-view clip (none in the data), any frame rate other than 30, a human check of the hand labels or the bowling-arm
list, expert-labelled comparison of rules against a learned model (no expert labels), review by a coach or physiotherapist, real continuous
long videos. Long videos made by joining short clips were tried on 2026-12-02 and deliveries were missed (4 of 6 with pauses between them;
`reports/limitations.md` item 14).
A fresh clone passed all 205 tests with 93% coverage on 2026-12-02 (`reports/checklist.md`).

## Limitations (details and numbers in `reports/limitations.md`)

30 FPS single-delivery back-view clips from one Kaggle set; event timing 2 to 3 frames (67 to 100 ms) from my labels; event-timing noise
is as large as the real differences between deliveries (so a one-frame change can change a level); most levels are borderline and confidence is
"low" everywhere; front-leg metrics need a side view; the hand labels were made by an AI assistant and checked only by an AI.
