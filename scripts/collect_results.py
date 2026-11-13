"""Gather the result tables you have produced into one Markdown file for the report. Lists what is missing.

    python scripts/collect_results.py       ->  reports/results.md
"""
from pathlib import Path

import pandas as pd

TABLES = [("bakeoff_summary.csv", "M5: pose model comparison"), ("angle_errors.csv", "M6: joint-angle error against your labels"),
          ("metric_sensitivity.csv", "M8: how much event timing moves each metric"), ("drift.csv", "M11: change across spells"),
          ("coach_audit.csv", "M15: how often the coach plan passed its checks")]
out = ["# Results\n", "Generated from the CSV files in reports/. A missing table means that step has not been run.\n"]
for name, title in TABLES:
    p = Path("reports") / name
    out.append(f"\n## {title}\n")
    if not p.exists():
        out.append(f"_Not produced yet ({name})._\n")
        continue
    df = pd.read_csv(p)
    out.append(f"{len(df)} rows from `{name}`.\n\n" + df.head(25).round(2).to_markdown(index=False) + "\n")
scores = Path("data/processed/scores.csv")
out.append("\n## M10: score distribution\n")
if scores.exists():
    s = pd.read_csv(scores)
    out.append(pd.crosstab(s["view"], s["overall"].fillna("not assessed")).to_markdown() + "\n")
else:
    out.append("_Not produced yet (scores.csv)._\n")
Path("reports/results.md").write_text("\n".join(out), encoding="utf-8")
print("wrote reports/results.md")
