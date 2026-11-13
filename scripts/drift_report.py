"""Has technique changed between a bowler's first and last deliveries in a spell?

    python scripts/drift_report.py            or   python scripts/drift_report.py --demo

Real data: every clip is ONE delivery, so a bowler's 2 to 6 clips (ordered by delivery number in the file name) are treated as
a short spell, and the guide's 6-versus-6 rule is changed to K=2 (first 2 against last 2, at least 4 deliveries with the metric).
The clips of one bowler may come from different matches or cameras, so a drift here is only "the numbers differ".
"""
import argparse
from pathlib import Path

import pandas as pd

from bowlrisk.risk import drift, score

ap = argparse.ArgumentParser()
ap.add_argument("--thresholds", default="evidence/thresholds.yaml")
ap.add_argument("--demo", action="store_true")
ap.add_argument("--k", type=int, default=2)
a = ap.parse_args()
if a.demo:
    from bowlrisk import demo
    df, a.thresholds, group, order, a.k = demo.demo_metrics(per_clip=24), "evidence/demo_thresholds.yaml", "clip_id", "delivery", 6
else:
    df = pd.read_csv("data/processed/metrics.csv")
    group, order = "bowler_id", "delivery_no"
    df["delivery"] = df["delivery_no"]
specs = {k: v for k, v in score.load_specs(a.thresholds).items() if v.direction != "none" or k.endswith("_ms")}
t = drift.drift_table(df, specs, k=a.k, group=group, order=order)
t.to_csv("reports/drift.csv", index=False)
ok = t[t["note"] == ""]
print(f"K={a.k}: {t['spell'].nunique()} spells, {len(ok)} spell-metric pairs had enough deliveries; {len(t) - len(ok)} did not")
flag = ok[ok["drifts"]]
print(flag[["spell", "metric", "n", "early", "late", "effect", "noise", "z", "toward_riskier"]].round(1).to_string(index=False)
      if len(flag) else "no metric drifted")
for _, row in flag.iterrows():
    g = df[df[group] == row["spell"]]
    path = Path("reports") / f"drift_{row['spell']}_{row['metric']}.png"
    drift.plot_spell(g, row["metric"], row, path, k=a.k)
print("\nThis shows technique CHANGED across the spell. It does not show fatigue.")
