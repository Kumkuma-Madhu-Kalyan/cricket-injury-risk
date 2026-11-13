"""Risk level and 0-100 indicative score for every delivery, and for each bowler's typical technique.

    python scripts/score_deliveries.py                                   uses evidence/thresholds.yaml + regions.yaml
    python scripts/score_deliveries.py --demo                            simulated bowlers + made-up demo bands (not real)
"""
import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd

from bowlrisk.risk import batch, score

ap = argparse.ArgumentParser()
ap.add_argument("--metrics", default="data/processed/metrics.csv")
ap.add_argument("--thresholds", default="evidence/thresholds.yaml")
ap.add_argument("--regions", default="evidence/regions.yaml")
ap.add_argument("--out", default="data/processed/scores.csv")
ap.add_argument("--demo", action="store_true")
a = ap.parse_args()

if a.demo:
    from bowlrisk import demo
    df = demo.demo_metrics()
    a.thresholds, a.regions, a.out = "evidence/demo_thresholds.yaml", "evidence/demo_regions.yaml", "data/processed/demo_scores.csv"
else:
    df = pd.read_csv(a.metrics)
specs, regions = score.load_specs(a.thresholds), score.load_regions(a.regions)

print(f"{len(df)} deliveries, {df['bowler_id'].nunique()} bowlers, {len(specs)} metrics in {a.thresholds}")
for s in specs.values():
    state = "bands" if s.bands else ("percentile fallback" if s.direction != "none" else "not scored")
    print(f"  {s.name:24s} region={s.region:11s} grade {s.evidence}  {state}  margin={s.margin:.1f}")
missing = [s.name for s in specs.values() if s.name not in df.columns]
if missing:
    print("  not in the metrics table (skipped):", ", ".join(missing))

out = batch.score_table(df, specs, regions)
Path(a.out).parent.mkdir(parents=True, exist_ok=True)
out.drop(columns=["detail"]).to_csv(a.out, index=False)
out[["clip_id", "delivery", "detail"]].to_json(a.out.replace(".csv", "_detail.json"), orient="records", indent=1)
print("\noverall level per view:")
print(pd.crosstab(out["view"], out["overall"].fillna("not assessed")).to_string())
print("\nconfidence:", dict(Counter(out["confidence"])), "| deliveries with any borderline metric:", int((out["n_borderline"] > 0).sum()))

summary = batch.bowler_summary(df, specs, regions)
Path("reports").mkdir(exist_ok=True)
Path("reports/bowler_summary.json").write_text(json.dumps(summary, indent=1))
print("\nper bowler (median technique over all views):")
for b, r in summary.items():
    regs = ", ".join(f"{e['label']}: {e['level'] or 'not assessed'}" for e in r["regions"].values())
    print(f"  {b}: overall {r['overall']}, score {r['score']}, confidence {r['confidence']} | {regs}")
    for n in r["notes"]:
        print("     note:", n)
print(f"\nwrote {a.out}, {a.out.replace('.csv', '_detail.json')} and reports/bowler_summary.json")
