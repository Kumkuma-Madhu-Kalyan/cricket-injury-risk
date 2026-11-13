"""Run the chosen pose model (default mp_full) over every accepted clip once and cache the raw result in
data/processed/pose/<model>/<clip>.npz (the same place the bake-off uses). Clips already done are skipped."""
import sys
from pathlib import Path

from bowlrisk.ingest import manifest
from bowlrisk.pose import mediapipe_runner

model = sys.argv[1] if len(sys.argv) > 1 else "mp_full"
weights = {"mp_full": "models/pose_landmarker_full.task", "mp_heavy": "models/pose_landmarker_heavy.task"}[model]
rows = [r for r in manifest.read("data/manifest.csv") if r["accepted"] == "yes"]
out = Path("data/processed/pose") / model
for i, r in enumerate(rows):
    f = out / f"{r['clip_id']}.npz"
    if f.exists():
        continue
    seq = mediapipe_runner.run(Path("data/interim/clips") / f"{r['clip_id']}.mp4", weights, model_name=model)
    seq.save(f)
    print(i + 1, len(rows), r["clip_id"], seq.n_frames, f"{seq.meta['sec_per_frame']:.3f}s/frame", flush=True)
