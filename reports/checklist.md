# Final checklist (M17)

Updated 2026-12-02.

- [x] Clean clone (2026-12-02, commit 7e6f02e): new Python 3.11 venv, `pip install -r requirements.lock.txt`, `pip install -e .`, `pytest`: **205 of 205 tests pass**; one real clip was then analysed end to end with the pose model copied into `models/`. All packages came from the pip cache of this laptop, so this does not prove a first-time download works. Windows Smart App Control blocked `torch` from loading in the new venv (used only for the YOLO pose comparison; the app and the tests ran without it).
- [x] Coverage 93% (`pytest --cov=bowlrisk`, 2076 statements). Weak: `_chroma_compat.py` 38%, `yolo_runner` 42%, `mediapipe_runner` 51%, `camera.py` 59%, `analyse.py` 68%. The browser code (`body3d.js`) is not covered by any unit test.
- [x] Upload clean-up added after that clone (2026-12-02): 209 of 209 tests pass on this laptop, coverage 93%; after a real clip no `bowlrisk_*` folder was left and the video still played after a page rerun.
- [x] reports/results.md exists; M12 not produced because there are no expert labels (said in the file).
- [x] reports/limitations.md exists and records the long-video misses (item 14) and the 3D body's limits (item 18).
- [x] requirements.lock.txt committed (LF line endings, PyTorch index line); no video, model file or dataset is tracked by Git.
- [x] 3D views: uploaded video beside a moving 3D body, still heat-map body; left-arm and long-video checks done 2026-12-02.
- [x] Wording search done (2026-11): every hit for predict/diagnos/probab/accura is a negation or a rule.
- [x] Answer-sheet decisions applied (2026-11-17); see DECISIONS.md.
- [ ] Long videos: deliveries are missed (4 of 6 on a stitched test). Not fixed; no real long footage with ground truth.
- [ ] Demo recording (Xbox Game Bar): for the owner. Script in reports/report_inserts.md section 5.
- [ ] Dissertation: still describes the plan. Draft changes in reports/dissertation_changes.md; the owner must check, rewrite, verify references, state who did what and declare AI help.
- [ ] Reviewer replies from a qualified human: none (the filled answer sheet is AI advice); M10 content missing, M15 pending.
- [~] Spot-check of about 10 hand-labelled frames: done by an AI only (8 good, 2 unsure, 0 wrong); a person should still look at Steyn f12 and Malinga f26.
