"""How much do the metrics change if the events are 1 or 2 frames off?

    python scripts/metric_sensitivity.py
"""
import json
from pathlib import Path

import pandas as pd

from bowlrisk.events.detect import Delivery
from bowlrisk.ingest import manifest
from bowlrisk.metrics import sensitivity
from bowlrisk.metrics.compute import ALL_METRICS
from bowlrisk.pose.types import PoseSeq

rows = {r["clip_id"]: r for r in manifest.read("data/manifest.csv")}
records = [rec for p in sorted(Path("data/processed/deliveries").glob("*.json")) for rec in json.loads(p.read_text())]
unc = []
for r in records:
    if r["ffc"] is None:
        continue
    seq = PoseSeq.load(r["pose_file"])
    d = Delivery(release=r["release"], ffc=r["ffc"], bfc=r["bfc"])
    unc.append({"view": rows[r["clip_id"]]["view"], **sensitivity.timing_uncertainty(seq, d, rows[r["clip_id"]]["view"], r["hand"])})
unc = pd.DataFrame(unc)
metrics = pd.read_csv("data/processed/metrics.csv")
out = []
for view, d in unc.groupby("view"):
    m = metrics[metrics["view"] == view]
    for name in ALL_METRICS:
        if d[name].notna().any():
            spread = m[name].quantile(0.9) - m[name].quantile(0.1)
            out.append({"view": view, "metric": name, "n": int(d[name].notna().sum()),
                        "median_range_if_events_off_by_2": round(d[name].median(), 1),
                        "spread_between_deliveries_p10_p90": round(spread, 1),
                        "ratio": round(d[name].median() / spread, 2) if spread > 1e-6 else float("nan")})
table = pd.DataFrame(out)
table.to_csv("reports/metric_sensitivity.csv", index=False)
print(table.to_string(index=False))
print("\nratio = event-timing uncertainty / real spread between deliveries. Near or above 0.5: mostly noise.")
