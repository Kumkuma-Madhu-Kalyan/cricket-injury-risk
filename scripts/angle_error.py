"""How big is the angle error of the chosen model on YOUR labelled frames?

    python scripts/angle_error.py mp_heavy
"""
import sys
from pathlib import Path

from bowlrisk.pose import angle_check, labels
from bowlrisk.pose.types import PoseSeq

model = sys.argv[1] if len(sys.argv) > 1 else "mp_heavy"
entries = labels.load("data/labels/pose_gt.json")
seqs = {p.stem: PoseSeq.load(p) for p in Path(f"data/processed/pose/{model}").glob("*.npz")}
df = angle_check.angle_errors(entries, seqs)
Path("reports").mkdir(exist_ok=True)
df.to_csv("reports/angle_errors.csv", index=False)
df["abs_error"] = df["error_deg"].abs()
print(df.groupby(["angle", "view"])["abs_error"].agg(["count", "median", "mean", "max"]).round(1).to_string())
print("\nbias (model minus you), degrees\n", df.groupby("angle")["error_deg"].mean().round(1).to_string())
