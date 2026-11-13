"""Find the delivery and its events in every accepted clip from the cached mp_full pose (run scripts/run_pose_all.py and
scripts/compute_camera.py first). Settings chosen in M7: camera-compensated foot speed, heel/toe foot point, last
back-foot peak, plant_frac 0.4.
Writes data/processed/deliveries/<clip>.json and data/processed/pose_clean/<clip>_d<k>.npz; delete a JSON to redo a clip."""
import json
from pathlib import Path

import numpy as np

from bowlrisk.events import pipeline
from bowlrisk.ingest import manifest
from bowlrisk.pose.types import PoseSeq

OUT = Path("data/processed")
rows = [r for r in manifest.read("data/manifest.csv") if r["accepted"] == "yes" and r["bowler_hand"] in ("right", "left")]
tot = {"clips": 0, "deliveries": 0, "bfc": 0, "ffc": 0}
for r in rows:
    cid = r["clip_id"]
    f = OUT / "deliveries" / f"{cid}.json"
    if f.exists():
        continue
    raw = PoseSeq.load(OUT / "pose" / "mp_full" / f"{cid}.npz")
    cam = np.load(OUT / "camera" / f"{cid}.npy")
    recs = []
    for k, cd in enumerate(pipeline.detect_cached(raw, r["bowler_hand"], cam)):
        pf = OUT / "pose_clean" / f"{cid}_d{k}.npz"
        cd.seq.save(pf)
        d = cd.delivery
        recs.append({"clip_id": cid, "bowler": r["bowler_name"], "delivery": k, "hand": r["bowler_hand"], "bfc": d.bfc,
                     "ffc": d.ffc, "release": d.release, "flags": d.flags, "fps": raw.fps, "pose_file": str(pf)})
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(recs, indent=1), encoding="utf-8")
    print(cid, [(x["bfc"], x["ffc"], x["release"]) for x in recs], [x["flags"] for x in recs if x["flags"]])
