"""Background (camera) shift per frame for every accepted clip -> data/processed/camera/<clip>.npy (T, 2)."""
from pathlib import Path

import numpy as np

from bowlrisk.ingest import manifest
from bowlrisk.ingest.camera import background_shift, bowler_boxes_from_pose
from bowlrisk.pose.types import PoseSeq

out = Path("data/processed/camera"); out.mkdir(parents=True, exist_ok=True)
rows = [r for r in manifest.read("data/manifest.csv") if r["accepted"] == "yes"]
for i, r in enumerate(rows):
    f = out / f"{r['clip_id']}.npy"
    if f.exists():
        continue
    s = PoseSeq.load(f"data/processed/pose/mp_full/{r['clip_id']}.npz")
    np.save(f, background_shift(f"data/interim/clips/{r['clip_id']}.mp4", bowler_boxes_from_pose(s)))
print("done", len(rows))
