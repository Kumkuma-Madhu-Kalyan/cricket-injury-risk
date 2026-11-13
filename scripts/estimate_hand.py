"""Estimate the bowling arm of every accepted clip from pose, and compare with the bowler's known handedness.
The bowling arm has the fastest wrist relative to its own shoulder (in torso lengths per second), which does not
depend on camera pan. Writes reports/bowler_hand_check.csv (clip-level votes)."""
import numpy as np
import pandas as pd

from bowlrisk.ingest import manifest
from bowlrisk.pose.types import PoseSeq
from bowlrisk.signal.clean import clean
from bowlrisk.events import detect

rows = [r for r in manifest.read("data/manifest.csv") if r["accepted"] == "yes"]
out = []
for r in rows:
    s = clean(PoseSeq.load(f"data/processed/pose/mp_full/{r['clip_id']}.npz"))
    L = detect.torso_length(s)
    sp = {}
    for side in ("left", "right"):
        rel = s.xy[:, s.index(f"{side}_wrist")] - s.xy[:, s.index(f"{side}_shoulder")]
        v = np.linalg.norm(np.gradient(rel, axis=0), axis=1) * s.eff_fps / L
        sp[side] = float(np.nanmax(v))
    h = {side: float(np.nanmax(detect.arm_height(s, side))) for side in ("left", "right")}
    out.append({"clip_id": r["clip_id"], "bowler": r["bowler_name"], "speed_L": sp["left"], "speed_R": sp["right"],
                "vote": "left" if sp["left"] > sp["right"] else "right"})
d = pd.DataFrame(out)
d.to_csv("reports/bowler_hand_check.csv", index=False)
g = d.groupby("bowler").vote.agg(lambda v: f"L{(v=='left').sum()}-R{(v=='right').sum()}")
print(g.to_string())
