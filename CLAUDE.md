# Injury Risk Platform: project brief for Claude Code

Computer-vision injury-risk assessment for cricket FAST BOWLING. MSc Data Science project (Kumkuma Madhu Kalyan, CHRIST). Deadline 30 Nov 2026.
Output is an **indicative technique pattern**, never a diagnosis and never a probability of injury. No injury outcomes exist in the data.
Wording rule for the app: "injury types linked in studies to this pattern". No percentages. Red flags say "see a clinician". Exercises: "coach/physio supervised; not proven to prevent injury".

## Setup
- Windows laptop, Python 3.11 venv at `.venv`, RTX 4060 (torch CUDA), MediaPipe, ultralytics, Ollama (llama3.1:8b, nomic-embed-text). Stack: Streamlit + `bowlrisk` library + SQLite + ChromaDB. All local.
- Build guide: `../doc/project guide/Injury Risk Platform Build Guide.docx` (milestones M0-M17). Reference code: `../bowlrisk-starter/` (already copied into `src/`, `tests/`, `scripts/`, `app/`).
- Work rules: small steps; write every decision in `DECISIONS.md` and every session in `LOG.md`; one commit and tag per milestone (local commits are allowed, do NOT push). Never invent results: if something is not measured on real clips, say so.

## First steps on this laptop
1. Activate `.venv` and install what the starter needs: `pip install -e . pyyaml scikit-learn xgboost chromadb ollama streamlit plotly` (check `ollama list` shows llama3.1:8b and nomic-embed-text).
2. `pytest -q` (expect the failures listed under Known gotchas).
3. Continue M5. Run everything natively here (MediaPipe on CPU, YOLO on the GPU, Ollama). Claude Code can read images, so hand labels can be made from the gridded composites in `reports/label_work/`; the user can also run `scripts/label_frames.py` for a clicking window.

## Data
- Only the Kaggle set raiyansayeed/cricket-bowling-video-dataset, in `../data/cricket video clips/dataset/<bowler>/delivery_NN.mp4`: 259 clips, 50 bowlers, back view, 1080x1920, 30 FPS, 0.5-3.5 s, one delivery per clip. Private academic use only; do not redistribute.
- `data/manifest.csv` (M3). `scripts/intake.py` fills it and copies accepted clips to `data/interim/clips/` (M4): 183 accepted (36 pace bowlers); 76 spin clips rejected as out of scope. Camera pan is a flag, not a reject.
- All clips are 30 FPS so every one is "low reliability"; event timing is +/- 33 ms.

## Status (13 Nov 2026)
- M0, M1, M2, M3, M4 done and tagged (m01-done .. m04-done). M2 evidence pack: `evidence/` (300 papers, 54 cards, thresholds.yaml, regions.yaml, 18 exercises). Reviewer OK recorded. The Ollama search index is built in M14.
- M5 (pose bake-off) IN PROGRESS. Clips chosen: `reports/label_work/chosen_frames.json` (12 clips, 3 frames each: back-foot contact, front-foot contact, release; frames picked by eye, +/- 2 frames). Contact sheets and gridded composites are in `reports/label_work/` (`scripts/make_label_sheets.py`). Hand labels (8 joints per frame: shoulders, hips, knees, ankles) go to `data/labels/pose_gt.json` via the starter's label format (`src/bowlrisk/pose/labels.py`). Labels must be made BEFORE looking at model output. Decision rule is `pose/evaluate.decide` and must not change after seeing results. The MediaPipe "full" model cannot be downloaded in the cloud workspace: download `pose_landmarker_full.task` into `models/` if you can, else compare mp_heavy with YOLO only.
- M6-M17 not started. Order: M6 filtering and angles, M7 events (use heel/toe if MediaPipe wins), M8 view-aware metrics (back-view metrics only), M9 landing load, M10 score (reviewer gate), M11 drift (each bowler's 2-6 clips = a short spell), M12 and M13 stretch, M14 RAG (build the Chroma index with Ollama; `scripts/build_kb.py`), M15 coach (reviewer gate), M16 Streamlit app with 3D heatmap, M17 tests/results/limitations/README.

## Known gotchas
- Starter tests: 183 pass on the real evidence; `test_app_runs_in_demo_mode...` was fixed on 2026-12-02 (it removes the real evidence in its temp copy); two intake tests need ffmpeg 5.1+.
- Spin bowlers are excluded by a name list in `scripts/make_manifest.py` (from general knowledge, not from the dataset). The folder "Tim Saudi" is taken to be Tim Southee.
- Some clips are interlaced or very soft (sharpness warnings). The bowler can be near the frame edge.

## What the user must do
Reviewer gates at M10 and M15; spot-check about 10 hand-labelled frames; run the final app and screen recording; viva.
