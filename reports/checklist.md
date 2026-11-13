# Final checklist (M17)

- [x] pytest: 190 passed, 1 failed by design (demo-mode test); coverage 94% (`pytest -q --cov=bowlrisk`); weak modules: the real-video runners (`mediapipe_runner` 51%, `yolo_runner` 42%) are run by the bake-off, not unit-tested; `camera.py` 59% (`camera_motion_px` is exercised only by intake).
- [x] reports/results.md exists; M12 not produced because there are no expert labels (said in the file).
- [x] reports/limitations.md exists, no square brackets left.
- [x] Fresh clone passes the tests (190 of 191) using the README steps (torch is installed first from the PyTorch index); the app in demo mode was not started in the clone.
- [x] requirements.lock.txt committed (LF line endings, PyTorch index line); no video, model file or dataset is tracked by Git.
- [ ] Demo recording (Xbox Game Bar): for the owner to do.
- [ ] Report tables (technology, targets, roles): for the owner to update; a status report is in ../doc/.
- [x] Wording search done: every hit for predict/diagnos/probab/accura is a negation or a rule.
- [ ] Reviewer replies recorded (M10 content missing, M15 pending).
- [ ] Spot-check of about 10 hand-labelled frames.
