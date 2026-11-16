# Final checklist (M17)

- [x] pytest (2026-11-17): 193 passed, 1 failed by design (earlier measurement: 190 passed; coverage 94% was measured before the coach rework) (demo-mode test); coverage 94% (`pytest -q --cov=bowlrisk`); weak modules: the real-video runners (`mediapipe_runner` 51%, `yolo_runner` 42%) are run by the bake-off, not unit-tested; `camera.py` 59% (`camera_motion_px` is exercised only by intake).
- [x] reports/results.md exists; M12 not produced because there are no expert labels (said in the file).
- [x] reports/limitations.md exists, no square brackets left.
- [x] Fresh clone passes the tests (190 of 191) using the README steps (torch is installed first from the PyTorch index); the app in demo mode was not started in the clone.
- [x] requirements.lock.txt committed (LF line endings, PyTorch index line); no video, model file or dataset is tracked by Git.
- [ ] Demo recording (Xbox Game Bar): for the owner to do.
- [ ] Report tables (technology, targets, roles): for the owner to update; a status report is in ../doc/.
- [x] Wording search done: every hit for predict/diagnos/probab/accura is a negation or a rule.
- [ ] Reviewer replies recorded: none from a qualified human (the filled answer sheet is AI advice); M10 content missing, M15 pending.
- [~] Spot-check of about 10 hand-labelled frames: done by an AI only (8 good, 2 unsure, 0 wrong); a person should still look at Steyn f12 and Malinga f26.
- [x] Answer-sheet decisions applied (2026-11-17): pain screen, relative wording, confidence label, scope line, load index hidden, app no longer re-encodes (24 of 24 same), fixed-rule plan with relevant citations; see DECISIONS.md.
- [ ] Clean clone re-tested after the latest changes (see the last line of DECISIONS.md).
