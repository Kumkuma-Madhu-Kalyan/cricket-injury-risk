"""M12 (stretch): does a model agree with your expert better than the rules do?

Needs data/processed/scores.csv (M10) and data/processed/expert_labels.csv with columns clip_id, delivery, expert_level
(low, moderate or high concern, from a coach or physiotherapist).

    python scripts/compare_with_expert.py
"""
import json

import pandas as pd

from bowlrisk.ml import learn
from bowlrisk.risk import score

scores = pd.read_csv("data/processed/scores.csv")
metrics = pd.read_csv("data/processed/metrics.csv")
labels = pd.read_csv("data/processed/expert_labels.csv")
df = metrics.merge(scores[["clip_id", "delivery", "overall"]], on=["clip_id", "delivery"]).merge(labels, on=["clip_id", "delivery"])
specs = score.load_specs("evidence/thresholds.yaml")
features = [k for k, s in specs.items() if s.direction != "none" and k in df.columns and df[k].notna().any()]
print(f"{len(df)} labelled deliveries, {df['bowler_id'].nunique()} bowlers; features: {features}")
res = learn.compare(df, features)
json.dump(res, open("reports/model_vs_rules.json", "w"), indent=1)
for name in ("rules", "model", "commonest"):
    r = res[name]
    print(f"{name:10s} accuracy {r['accuracy']:.2f}   weighted kappa {r['kappa']:.2f}   within one level {r['within_one']:.2f}")
print("\nlabel counts:", res["label_counts"])
print("The model is learning ONE expert's judgement on a small set of bowlers. It is not injury prediction.")
