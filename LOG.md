
## 2026-10-29 M2 evidence pack
- Rebuilt from all 300 papers (no grading). Files copied to `evidence/`: sources.csv, source_map.csv, thresholds.yaml, regions.yaml, kb/ (54 cards), kb_checks.yaml, exercise_library.yaml, qa_bank.jsonl/.csv, M2_decisions_detail.md.
- Copy checked byte for byte against the validated pack (sha256 identical).
- Still to do before tagging m02-done: run `python scripts/build_kb.py` with Ollama running (needs the starter code in this repo), send the pack and `evidence/M2_decisions_detail.md` to the reviewer, record his reply in DECISIONS.md, spot-check the numbers you will quote.

2026-11-13 M2 closed, M3 started
- Reviewer OK recorded (doc/reviewer_reply_m2.txt). Source note read (data/source_info/dataset.txt.txt).
- Starter code copied into the repo for adaptation (src/, tests/, scripts/, app/). Starter tests on the real evidence: 183 pass; 1 expected failure (demo-mode check, real evidence now exists); 2 fail only because the test fixtures need ffmpeg 5.1+.
- data/manifest.csv built for the 259 clips (scripts/make_manifest.py).

2026-11-13 M3 and M4 done
- Manifest: 259 clips, 50 bowlers (starter schema plus path, bowler_name, bowler_type, camera_motion_px). Source: Kaggle raiyansayeed/cricket-bowling-video-dataset.
- Intake: all clips 1080x1920 at 30 FPS (flagged low reliability), 0.5 to 3.5 s. 183 accepted (36 pace bowlers, back view); 76 spin clips rejected as out of scope. 183 clips copied to data/interim/clips.
- Changed from the starter: ffmpeg flag fallback for versions before 5.1, minimum clip length 0.5 s, row `path` support, copy-instead-of-re-encode, camera movement as a flag.

2026-11-13 M5 labelling started (Claude Code session)
- Setup: deps installed in .venv; pytest 186 passed, 1 failed (demo-mode test, expected). chromadb needs the grpc shim (see DECISIONS).
- 36 crops made, 35 frames labelled (219 joints) before any model ran. Bake-off launched with scripts/bakeoff.py (mp_heavy, mp_full, yolov8m, yolov8x).

2026-11-13 M6 done
- scripts/plot_clean.py on 6 clips x 2 joints; clean.py cutoff and arm-joint rule changed (see DECISIONS); angle_errors.csv written; thresholds.yaml entries filled in M8.

2026-11-13 M7-M10 done; stopped at the M10 reviewer gate
- M7 events (183 clips), M8 metrics+sensitivity, M9 load index (descriptive), M10 scores + review package (status pending).
- Next after the gate: M11 drift, M12/M13, M14 RAG (chroma shim), M15 coach (gate), M16 app, M17 results.

2026-11-13 M11 to M17 done (after the owner said the M10 reviewer had seen the package)
- M11 drift (K=2), M12 skipped (no expert labels), M13 DTW, M14 Chroma + Ollama hit rate, M15 coach audit (45/47 within 3 tries, wording rule added), M16 app tested in a browser on real clips, M17 results, limitations, README, lock file, clean-clone test, Word status report.
- App analysis 2 to 9 s per 0.7 to 2.1 s 30 FPS clip (CPU MediaPipe); a coach plan 30 s to 2 min (llama3.1:8b, GPU).

2026-11-17 Applied the answered open-items sheet
- Sheet was filled by an AI in an expert role (not a human review); decisions D1 to D6 and Part E applied (see DECISIONS.md). App: pain screen, relative wording, large confidence, scope line, load index hidden, no re-encode (24 of 24 same as batch). Coach: fixed-rule exercises, model writes text only, relevance-filtered citations; audit 67 plans, 57 first try, 67 within 3 tries.
- New: reports/report_inserts.md (tables, viva crib, recording script, future work). Word status report regenerated.

2026-11-18 3D video body and heat-map body
- Owner asked for: the full uploaded video with a 3D body video showing the performance, the same kind of still 3D body with the heat map, and a clean smooth look like the reference picture.
- New: src/bowlrisk/app/{motion.py,body3d.py,body3d.js,body3d.css,body3d_*.html}, app/static/three.module.min.js (Three.js r160, MIT), tests/test_body3d.py (11 tests). analyse results now carry `motion` and `video_path`. Checked in a browser on two real clips (Mark Wood 01, Bumrah 06): the video and the body agree at ball release; a Streamlit rerun does not restart playback.
- Tests: 205, 204 pass (the one failure is the known demo-mode test). Restart Streamlit after pulling this (static serving is a server setting, and library modules are not reloaded).

2026-12-02 App check ("not working")
- The app starts and the simulated bowler, heat body and History work. Analysing a video failed with WinError 4551: Windows Smart App Control (state 1, on) blocks the unsigned `.venv/.../mediapipe/tasks/c/libmediapipe.dll` (Code Integrity events 3033/3077). It loaded on earlier days; it was blocked on every retry over about 5 minutes today. The file is unchanged since 14 Oct. Not a code fault; nothing was changed in Windows settings.
- App change: that error now shows a plain explanation instead of the raw message. First page load after a cold start took over a minute.

2026-12-02 Fix all the errors
- Fixed: `test_app_runs_in_demo_mode...` (removes thresholds.yaml and regions.yaml in its temporary copy so the app really is in demo mode). tests/test_app.py: 10 pass; the rest of the suite: 198 pass.
- Not fixable in code: WinError 4551. Smart App Control (on) now also blocks scikit-learn's `sparsefuncs_fast` DLL (tests/test_learn.py cannot be collected) as well as `libmediapipe.dll` (video analysis). Retrying for several minutes did not clear it. Only the owner can change that setting.

2026-12-02 After the laptop restart
- The Windows block cleared: `libmediapipe.dll` loads (numpy's `mtrand` was blocked once, then loaded on retry). pytest: 205 passed. A real clip (Mark Wood 01) went through the app: analysis finished, the video and the 3D body agree at ball release (frame 72, "ball release" badge), no errors in the page. The block is intermittent and may come back.

2026-12-02 Open items: left-arm and long-video test, clean install, documents
- Left arm (6 Starc clips, hand=left): one delivery each; the left wrist is the higher one in 3D at release.
- Long videos made by joining short left-arm clips: 5 s pauses (39.8 s, 6 deliveries): app found 4 of 6 (releases at frames 233, 605, 811, 1036; single-clip releases at 38, 223, 417, 596, 811, 1036); the short-clip method on the whole video found 5 of 6. Back to back (34.5 s, 24 deliveries): 6 found (3 s minimum gap between deliveries). A detection limit; not retuned without ground truth.
- 3D view: in a narrow window a bent-over body ran off the pane; the camera now stands further back when the pane is narrow (body3d.js). Checked in the browser on the long left-arm video.
- Clean clone (commit 7e6f02e): new venv from the lock file (all from the pip cache): 205 of 205 tests, coverage 93%; one real clip (Mark Wood 01) analysed after copying the pose model. Smart App Control blocked torch's shm.dll in that venv (YOLO comparison only). The temporary clone was deleted.
- Updated reports/checklist.md, limitations.md (14, 16, 18), report_inserts.md (technology table, recording script), README. New reports/dissertation_changes.md (draft; the original dissertation is unchanged), with a Word copy in ../doc/. New status report ../doc/Injury Risk Platform Status Report 2026-12-02.docx (the 17 Nov one is kept).

2026-12-02 Interview material
- Owner has an interview tomorrow. Added reports/diagrams/{workflow,architecture}.png and reports/project_manual.md (plain-language manual, score example computed with the real rules, interview answers); Word and PDF copies in ../doc/ ("Project Manual and Interview Guide").
- Corrected two statements in reports/dissertation_changes.md: the foot-plant share is 40% of peak speed for clips of 20 s or less (25% for longer), and uploads are not deleted from the temporary folder (limitations 19). Not changed in code.

2026-12-02 Upload clean-up
- The app now deletes the folder holding an upload and its converted copy when the analysis ends or fails (src/bowlrisk/app/tempfiles.py). The 3D view plays the published copy in app/static/uploads/.
- Tests: 209 pass, coverage 93%. Real clip (adil_rasheed 01, used only as a functional test; that bowler is a spinner and not in the analysed data) in the browser: result shown, plan written, video still playable after the rerun, no bowlrisk_* folder left.
- Found 22 older temporary folders with videos (147 MB) from testing on 2026-12-02. Not deleted: waiting for the owner.
- Added reports/diagrams/architecture_prompt.md (the owner did not like the drawn architecture diagram and asked for a prompt).
