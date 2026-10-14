# Decisions
Format: date | decision | why | what I turned down

2026-10-14 | Scope: cricket fast bowling only | Q5 | batting, i will implement in future
2026-10-14 | Video: record 1080p at 60 FPS. Accept MP4 or MOV, at least 720p and 30 FPS. Below 50 FPS is flagged low reliability | Q6. At 30 FPS one frame is 33 ms, so timing is coarse | accepting any video
2026-10-14 | Upload cap: 10 minutes | Q11 | longer videos (trim them)
2026-10-14 | Pose model: decided by the bake-off in M5. Default is MediaPipe Pose Landmarker (heavy) | Q7 | choosing one without comparing
2026-10-14 | LLM: local, through Ollama | Q8 | GPT-4o or any cloud API
2026-10-14 | UI and storage: Streamlit, SQLite, ChromaDB, files on disk | Q9. One person, one laptop | Next.js, FastAPI, Celery, Redis, PostgreSQL, S3
2026-10-14 | Score: indicative and rule-based. XGBoost is optional (M12) | Q15. My data has no injury outcomes | a "probability of injury"
2026-10-14 | Tests: pytest | Q13 | unittest (the proposal used it), MLflow, SportsPose
2026-10-14 | Data: my own clips and Creative Commons or open-licence clips only | Q17 to Q19, and M3 | broadcast match footage
2026-10-14 | Title: Computer Vision-Based Injury Risk Assessment Platform for Sports Players | Q15 | none

| 2026-10-14 | M1 | Python 3.11.9 in `.venv`, installed with winget | One version for every library; the venv keeps this project's packages separate | A library needs a different Python |
| 2026-10-14 | M1 | PyTorch installed first, from the PyTorch site, CUDA 12.6 build (torch 2.14.1+cu126) | pip's default Windows build is CPU-only and gave "Torch not compiled with CUDA enabled"; after the reinstall, `torch.cuda.is_available()` is True on the RTX 4060 | GPU or driver changes, or a library needs another torch |
| 2026-10-14 | M1 | Keep `opencv-contrib-python` only; uninstall `opencv-python` | Two OpenCV packages overwrite each other's files and break imports | A library pins a different OpenCV |
| 2026-10-14 | M1 | Pose runs: YOLO on the GPU, MediaPipe on the CPU | YOLOv8n-pose on person.jpg: <NVIDIA GeForce RTX 4060 Laptop GPU (8 GB) Intel(R) Iris(R) Xe Graphics (128 MB)> per image on the GPU; MediaPipe heavy: <12th Gen Intel(R) Core(TM) i5-12500H (2.50 GHz)> per image on the CPU. MediaPipe in Python on Windows normally runs on the CPU | M5 shows MediaPipe is too slow on a full video |
| 2026-10-14 | M1 | Environment frozen in `requirements.lock.txt`; model files (`*.pt`, `models/`) and `runs/` kept out of git | Anyone can rebuild the same setup. Weights are large and can be downloaded again | |