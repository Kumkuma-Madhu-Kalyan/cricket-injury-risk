# Cricket Injury Risk: bowling technique check from video

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![Runs locally](https://img.shields.io/badge/runs-100%25%20locally-brightgreen)
![Status](https://img.shields.io/badge/status-MSc%20project-lightgrey)

Upload a video of a fast bowler and get an **indicative technique pattern**: a level for each body region, a 0 to 100 score,
a 3D body with the regions coloured, and a two-week **starter routine** of strength and control exercises.
Everything runs on one laptop. No video leaves the machine.

> **Not a diagnosis and not a prediction of injury.** The data contain no injury outcomes, and the thresholds and exercises have
> **not yet been reviewed by a coach or physiotherapist** (the next stage of the project).

MSc Data Science project, CHRIST (Deemed to be University), Bengaluru. Kumkuma Madhu Kalyan and George P Skariah.

## Highlights

- Finds the delivery and its key moments (back foot lands, front foot lands, release) from an ordinary back-view video.
- Measures shoulder rotation and sideways lean of the trunk, and compares them with the project's 183 clips and with published lab ranges.
- Shows a 3D body that repeats the bowler's pose, and a second body with the lower back coloured by level.
- Writes a 3 sessions a week, 2-week starter routine. The exercises are picked by **fixed rules** from an 18-exercise library; a local language model only writes the explanation, and plain code checks it.
- Asks about pain and injury history first. A "yes" gives "see a physiotherapist or doctor" and no plan.
- Keeps a history of saved sessions in a local SQLite file.

## Screenshots

Taken from the running app on real clips from the project's data set. The input video is hidden here because the clips are private academic material.

| | |
|---|---|
| ![Upload form](docs/images/01-upload-form.jpg) | ![Video and 3D body](docs/images/02-video-and-3d-body.jpg) |
| **1. Upload a clip.** Choose the view and bowling arm, answer the pain question, tick consent. | **2. The pose found in the video**, repeated as a 3D body you can turn and slow down. |
| ![High pattern heat map](docs/images/03-heat-map-high.jpg) | ![Moderate pattern heat map](docs/images/04-heat-map-moderate.jpg) |
| **3. A high pattern (score 100).** Lower back coloured red. Confidence is shown as large as the level, and it is low. | **4. A moderate pattern (score 60).** The same view for another delivery. |
| ![Metrics table](docs/images/05-metrics-table.jpg) | ![Two-week plan](docs/images/06-two-week-plan.jpg) |
| **5. The numbers behind a level**, with the basis and evidence grade for each. | **6. The 2-week starter routine**, with the "not reviewed" warning at the top. |
| ![Plan sessions](docs/images/07-plan-sessions.jpg) | ![History](docs/images/08-history.jpg) |
| **7. Each session** lists exercises, doses and cautions. Full text: [example plan](docs/plans/two_week_plan_high_example.md). | **8. History** of saved sessions. |

## Quick start

You need Windows or Linux, Python 3.11, [Ollama](https://ollama.com) and ffmpeg. The commands below are the Windows ones I used.

```powershell
git clone https://github.com/Kumkuma-Madhu-Kalyan/cricket-injury-risk.git
cd cricket-injury-risk
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.lock.txt
pip install -e .
ollama pull llama3.1:8b
ollama pull nomic-embed-text
python -m streamlit run app/streamlit_app.py     # http://localhost:8501
```

Also download `pose_landmarker_full.task` from MediaPipe into `models/`. The full install notes (including the CUDA build of PyTorch) are in
[docs/TECHNICAL_NOTES.md](docs/TECHNICAL_NOTES.md).

## How to use it

1. Press **Try a simulated bowler** to see the app without a video, or upload a clip.
2. Pick **back** view and the bowling arm, answer the pain question, tick the consent box, press **Analyse video**.
3. Read the level, the confidence and the 3D body. Open **Metrics** for the numbers.
4. Press **Write a 2-week plan** (about 8 minutes on my laptop with the local model), then **Save this session**.
5. Open **History** to look at earlier sessions.

## How it works

```mermaid
flowchart LR
    A[Video] --> B[Pose: MediaPipe, 33 points]
    B --> C[Clean the signal: 10 Hz Butterworth]
    C --> D[Events: foot lands, release]
    D --> E[Metrics: shoulder rotation, lean]
    E --> F[Rules: level and 0-100 score]
    F --> G[Knowledge base: 54 cards, ChromaDB]
    F --> H[Exercise rules: 18-exercise library]
    G --> I[Local LLM writes the text only]
    H --> I
    I --> J[Streamlit app: 3D body, plan, history]
```

The score is a **rule-based ordering within this project's 183 clips**. It is not learned from injuries, because there are no injury labels in the data.

## Tech stack

Python 3.11, MediaPipe Pose, NumPy / SciPy / pandas, OpenCV, ChromaDB with `nomic-embed-text`, Ollama (`llama3.1:8b`), Streamlit, Three.js, SQLite, pytest.

## Project structure

```
src/bowlrisk/     the library: pose, signal, events, metrics, scoring, RAG, plan rules
app/              Streamlit app and the 3D viewer
scripts/          the pipeline steps (manifest, intake, events, scoring, knowledge base)
tests/            unit tests on simulated bowlers
reports/          results, limitations, diagrams
docs/             report, screenshots, technical notes
DECISIONS.md      every design decision
```

## Tests

```powershell
pytest -q
```

See [docs/TECHNICAL_NOTES.md](docs/TECHNICAL_NOTES.md) for what the tests cover and what was run on real clips.

## Known limitations

- Back view only, 30 FPS, one Kaggle data set of adult professional pace and medium-pace bowlers. Not validated for juniors, women or club bowlers.
- Confidence is **low** on every clip I tried; event timing is accurate to about 2 to 3 frames.
- Front-leg metrics need a side view, so that region shows "not assessed".
- Levels marked "relative" are relative to the project's own 183 clips, not sourced cut-offs.
- Thresholds and exercises are **unreviewed** by a coach or physiotherapist. Validation with them is the next stage.
- Not tested against real injury outcomes.

Details and numbers: `reports/limitations.md`.

## Data and privacy

The bowling clips are broadcast or social-media footage used for private academic study. They are **not** in this repository and must not be redistributed.
The app deletes an upload's working folder after the analysis.
