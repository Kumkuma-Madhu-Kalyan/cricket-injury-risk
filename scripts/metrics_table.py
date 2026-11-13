"""One row per delivery with all metrics (and the load index with --load).

    python scripts/metrics_table.py            ->  data/processed/metrics.csv
    python scripts/metrics_table.py --load
"""
import json
import sys
from pathlib import Path

import pandas as pd
from scipy.stats import spearmanr

from bowlrisk.ingest import manifest
from bowlrisk.metrics import table

with_load = "--load" in sys.argv
rows = {r["clip_id"]: r for r in manifest.read("data/manifest.csv")}
records = [rec for p in sorted(Path("data/processed/deliveries").glob("*.json")) for rec in json.loads(p.read_text())]
df = table.build_table(records, rows, with_load=with_load)
df.to_csv("data/processed/metrics.csv", index=False)
print(f"{len(df)} deliveries from {df['clip_id'].nunique()} clips")
cols = [c for c in df.columns if c.endswith(("_deg", "_ms", "_torso", "index"))]
print(df.groupby("view")[cols].agg(["count", "mean", "std"]).round(1).T.to_string())
both = df.dropna(subset=["shoulder_rot_2d_deg", "shoulder_rot_3d_deg"])
if len(both) >= 8:
    rho = spearmanr(both["shoulder_rot_2d_deg"], both["shoulder_rot_3d_deg"])[0]
    print(f"\nshoulder rotation, 2D proxy vs 3D estimate: Spearman rho = {rho:.2f} over {len(both)} deliveries")
flags = df["flags"].replace("", pd.NA).dropna()
print("\nmost common flags:\n", flags.value_counts().head(8).to_string() if len(flags) else "none")
