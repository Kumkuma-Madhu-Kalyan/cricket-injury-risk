"""Has technique changed between a bowler's first and last deliveries in a spell?

    python scripts/drift_report.py            or   python scripts/drift_report.py --demo
"""
import argparse

import pandas as pd

from bowlrisk.risk import drift, score

ap = argparse.ArgumentParser()
ap.add_argument("--thresholds", default="evidence/thresholds.yaml")
ap.add_argument("--demo", action="store_true")
a = ap.parse_args()
if a.demo:
    from bowlrisk import demo
    df, a.thresholds = demo.demo_metrics(per_clip=24), "evidence/demo_thresholds.yaml"
else:
    df = pd.read_csv("data/processed/metrics.csv")
specs = score.load_specs(a.thresholds)
t = drift.drift_table(df, specs)
t.to_csv("reports/drift.csv", index=False)
ok = t[t["note"] == ""]
print(f"{len(ok)} spell-metric pairs had enough deliveries; {len(t) - len(ok)} did not")
print(ok[ok["drifts"]][["spell", "metric", "early", "late", "effect", "noise", "z", "toward_riskier"]].round(1).to_string(index=False)
      or "no metric drifted")
from pathlib import Path

for _, row in ok[ok["drifts"]].iterrows():
    g = df[df["clip_id"] == row["spell"]]
    path = Path("reports") / f"drift_{row['spell']}_{row['metric']}.png"
    drift.plot_spell(g, row["metric"], row, path)
    print("saved", path)
print("\nThis shows technique CHANGED across the spell. It does not show fatigue.")
