"""M13 (stretch): which of a bowler's other deliveries does each delivery look like?  (DTW on the trunk-lean curve)

    python scripts/similar_deliveries.py                 every bowler with at least 3 usable deliveries -> reports/similar_deliveries.csv
    python scripts/similar_deliveries.py james_anderson  one bowler

Real data: one delivery per clip, so the 'spell' is a bowler's clips (2 to 6). Only deliveries with front-foot contact and a
reliable release are used. The comparison is only between deliveries in this dataset, never with professionals as a benchmark."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from bowlrisk.compare import dtw
from bowlrisk.events.detect import Delivery
from bowlrisk.pose.types import PoseSeq

m = pd.read_csv("data/processed/metrics.csv")
m = m[m.ffc_frame.notna() & m.release_ok]
want = sys.argv[1] if len(sys.argv) > 1 else None
rows = []
for bowler, g in m.groupby("bowler_id"):
    if want and bowler != want:
        continue
    curves, keep = [], []
    for _, r in g.iterrows():
        rec = json.loads(Path(f"data/processed/deliveries/{r.clip_id}.json").read_text())[0]
        seq = PoseSeq.load(rec["pose_file"])
        c = dtw.delivery_curve(seq, Delivery(rec["release"], rec["ffc"], rec["bfc"]), "back", rec["hand"])
        if not np.isfinite(c).all():          # a missing joint inside the window: skip the delivery
            continue
        curves.append(c)
        keep.append(int(r.delivery_no))
    if len(curves) < 3:
        continue
    for i, k in enumerate(keep):
        near = dtw.nearest(curves, i, k=2)
        rows.append({"bowler": bowler, "delivery": k, "n_compared": len(curves) - 1,
                     "closest": keep[near[0][0]], "closest_cost_deg": round(near[0][1], 1),
                     "second": keep[near[1][0]] if len(near) > 1 else None,
                     "second_cost_deg": round(near[1][1], 1) if len(near) > 1 else None})
d = pd.DataFrame(rows)
d.to_csv("reports/similar_deliveries.csv", index=False)
print(d.head(12).to_string(index=False))
print(f"\n{d.bowler.nunique()} bowlers, {len(d)} deliveries compared; median closest cost {d.closest_cost_deg.median():.1f} deg, "
      f"p90 {d.closest_cost_deg.quantile(.9):.1f} deg")
print("cost = average difference between two trunk-lean curves after time-warping, in degrees. No published cost means 'similar'.")
