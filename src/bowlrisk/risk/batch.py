"""Score every delivery in data/processed/metrics.csv, and each bowler's typical technique."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .score import MetricSpec, assess


def build_references(df: pd.DataFrame, specs: dict[str, MetricSpec], bowler_id: str | None = None) -> dict:
    """Reference values for the percentile fallback: the whole dataset, or just this bowler's deliveries."""
    refs = {}
    for name, spec in specs.items():
        if name not in df.columns:
            continue
        rows = df[df["bowler_id"] == bowler_id] if (spec.reference == "bowler" and bowler_id is not None) else df
        refs[name] = rows[name].to_numpy(float)
    return refs


def score_table(df: pd.DataFrame, specs: dict[str, MetricSpec], regions: dict) -> pd.DataFrame:
    """One row per delivery: overall level, 0-100 score, per-region levels, confidence, and the full detail as JSON."""
    out = []
    for _, r in df.iterrows():
        res = assess({k: r.get(k) for k in specs}, specs, regions, build_references(df, specs, r.get("bowler_id")),
                     fps=r.get("fps"))
        row = {"clip_id": r["clip_id"], "delivery": r["delivery"], "bowler_id": r.get("bowler_id", ""),
               "view": r.get("view", ""), "overall": res["overall"], "score": res["score"],
               "confidence": res["confidence"], "relative": res["relative"],
               "n_borderline": sum(m["borderline"] for m in res["metrics"].values() if m["level"]),
               "detail": json.dumps(res)}
        row.update({f"{rid}_level": e["level"] for rid, e in res["regions"].items()})
        out.append(row)
    return pd.DataFrame(out)


def bowler_summary(df: pd.DataFrame, specs: dict[str, MetricSpec], regions: dict, *, min_deliveries: int = 5) -> dict:
    """Assess each bowler on the median of each metric over all their deliveries (all views together).

    A bowler with fewer than min_deliveries values for a metric gets no level for it: a median of two is not a pattern."""
    out = {}
    for bowler, g in df.groupby("bowler_id"):
        med = {k: (float(g[k].median()) if g[k].notna().sum() >= min_deliveries else float("nan"))
               for k in specs if k in g.columns}
        out[bowler] = assess(med, specs, regions, build_references(df, specs, bowler), fps=float(g["fps"].min()),
                           n_deliveries=int(len(g)))
        out[bowler]["n_deliveries"] = int(len(g))
    return out
