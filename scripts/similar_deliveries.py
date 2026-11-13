"""M13 (stretch): which of this bowler's other deliveries does each delivery look like?

    python scripts/similar_deliveries.py clip_id
"""
import json
import sys
from pathlib import Path

from bowlrisk.compare import dtw
from bowlrisk.events.detect import Delivery
from bowlrisk.ingest import manifest
from bowlrisk.pose.types import PoseSeq

clip = sys.argv[1]
row = {r["clip_id"]: r for r in manifest.read("data/manifest.csv")}[clip]
records = json.loads(Path(f"data/processed/deliveries/{clip}.json").read_text())
curves, keep = [], []
for r in records:
    if r["ffc"] is None:
        continue
    seq = PoseSeq.load(r["pose_file"])
    curves.append(dtw.delivery_curve(seq, Delivery(r["release"], r["ffc"], r["bfc"]), row["view"], r["hand"]))
    keep.append(r["delivery"])
print(f"{len(curves)} deliveries with a front-foot contact in {clip} ({row['view']} view)")
for i, k in enumerate(keep):
    near = dtw.nearest(curves, i, k=2)
    print(f"delivery {k}: closest are " + ", ".join(f"{keep[j]} (cost {c:.1f} deg)" for j, c in near))
print("\ncost = average difference between the two curves after time-warping, in degrees.")
