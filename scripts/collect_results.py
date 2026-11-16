"""Gather the result tables you have produced into one Markdown file for the report. Lists what is missing.

    python scripts/collect_results.py       ->  reports/results.md
"""
from pathlib import Path

import pandas as pd

TABLES = [("bakeoff_summary.csv", "M5: pose model comparison"), ("angle_errors.csv", "M6: joint-angle error against your labels"),
          ("event_errors_final.csv", "M7: detected events against the frames chosen by eye (12 clips)"),
          ("metric_sensitivity.csv", "M8: how much event timing moves each metric"), ("drift.csv", "M11: change across spells"),
          ("similar_deliveries.csv", "M13: closest deliveries by DTW (within each bowler)"),
          ("coach_audit.csv", "M15: how often the coach plan passed its checks"),
          ("app_vs_batch.csv", "M16: the same clip through the app path and the batch path (before the fix: the app re-encoded clips)"),
          ("app_vs_batch_after_D3.csv", "M16: the same 24 clips after the app stopped re-encoding")]
out = ["# Results\n", "Generated from the CSV files in reports/. A missing table means that step has not been run.\n"]
for name, title in TABLES:
    p = Path("reports") / name
    out.append(f"\n## {title}\n")
    if not p.exists():
        out.append(f"_Not produced yet ({name})._\n")
        continue
    df = pd.read_csv(p)
    out.append(f"{len(df)} rows from `{name}`.\n\n" + df.head(25).round(2).to_markdown(index=False) + "\n")
audit = Path("reports/coach_audit.csv")
if audit.exists():
    a = pd.read_csv(audit)
    out.append(f"\n**Coach audit summary:** {len(a)} plans; valid on the first try {int(a['first_try_ok'].sum())}; valid within 3 tries "
               f"{int((a['source'] == 'llm').sum())}; fell back to the library {int((a['source'] == 'fallback').sum())}; median {a['seconds'].median():.0f} s.\n")
out.append("\n_Not produced: M12 (rules vs learned model vs baseline): no expert labels exist, so it was not run._\n")
scores = Path("data/processed/scores.csv")
out.append("\n## M10: score distribution\n")
if scores.exists():
    s = pd.read_csv(scores)
    out.append(pd.crosstab(s["view"], s["overall"].fillna("not assessed")).to_markdown() + "\n")
else:
    out.append("_Not produced yet (scores.csv)._\n")
out.append("""
## Reading the tables as a sceptic (numbers are from the tables above)

- **Bake-off:** mp_full won by the fixed rule, but it is a tie: PCK@0.2 0.708 (mp_full), 0.708 (yolov8x), 0.694 (mp_heavy), 0.603 (yolov8m) on 35 frames labelled by an AI assistant. mp_full was chosen for heel/toe points and speed, not because it won by a margin.
- **Angle error:** the trunk-lean error (median 3.3 deg) is smaller than the 8 to 12 deg bands, but the 8 to 17 deg margins used for "borderline" come from event timing, not from this error. Knee angle from behind (median 12 to 16 deg) is not usable.
- **Events:** 2.3 to 2.8 frames mean error; only about half within 2 frames. This misses the guide's own target.
- **Sensitivity:** every metric's event-timing range is 0.55 to 2.0 times the real spread between deliveries; the release-based metrics move the most. All of them are treated with extra caution.
- **Score distribution:** 122 low, 30 moderate, 17 high, 14 not assessed. They do not all fall in one level, but all "high" come from a percentile (relative) metric, and 84% of deliveries have a borderline metric. Bands were not moved.
- **Drift:** 36 bowler spells (2 to 6 clips each) with K=2; 6 of 144 spell-metric pairs flagged, none checked in the video.
- **Coach (exercises chosen by fixed rules, the model only writes text):** 67 plans (47 moderate or high, 20 low): 57 valid on the first try, all 67 within 3 tries, none fell back to fixed text. An earlier design where the model chose the exercises had 45 of 47 within 3 tries, but quoted angles and cited weakly related cards.
- **App vs batch:** before the fix the same clip gave the same overall level in 20 of 24 re-runs (83%) and the same score in 12; after the app stopped re-encoding, 24 of 24 give the same level and score. A one-frame event change can still change a level.
""")
Path("reports/results.md").write_text("\n".join(out), encoding="utf-8")
print("wrote reports/results.md")
