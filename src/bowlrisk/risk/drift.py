"""Change in technique across a spell, measured against the bowler's own first deliveries.

This shows that technique CHANGED, not that the bowler is tired. Tiredness is only one possible cause.
There is no published drift number to compare against, so the rule below is mine and is stated here:
a metric 'drifts' when the late median differs from the early median by at least 2 noise units.
Noise = the larger of (a) the robust spread of the deliveries within the spell and (b) the measurement margin.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .score import MetricSpec

K_DEFAULT = 6               # my choice: compare the first 6 with the last 6 deliveries
Z_FLAG = 2.0                # my choice: flag at 2 noise units
NOISE_FLOOR_FRAC = 0.01     # my choice: noise is never below 1% of the metric's size (guards against zero-spread data)


def _mad(x: np.ndarray) -> float:
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def drift_table(df: pd.DataFrame, specs: dict[str, MetricSpec], *, k: int = K_DEFAULT,
                group: str = "clip_id", order: str = "delivery") -> pd.DataFrame:
    """One row per (spell, metric). A spell is one clip. Needs at least 2k deliveries with the metric present."""
    rows = []
    for gid, g in df.sort_values([group, order]).groupby(group):
        for name, spec in specs.items():
            if name not in g.columns:
                continue
            x = g[name].dropna().to_numpy(float)
            row = {"spell": gid, "bowler_id": g["bowler_id"].iloc[0], "metric": name, "n": len(x), "early": np.nan,
                   "late": np.nan, "effect": np.nan, "noise": np.nan, "z": np.nan, "drifts": False,
                   "toward_riskier": None, "note": ""}
            if len(x) < 2 * k:
                row["note"] = f"needs {2 * k} deliveries with this metric, has {len(x)}"
                rows.append(row)
                continue
            early, late = x[:k], x[-k:]
            resid = np.concatenate([early - np.median(early), late - np.median(late)])
            noise = max(_mad(resid), spec.margin, NOISE_FLOOR_FRAC * abs(float(np.median(x))), 1e-9)
            effect = float(np.median(late) - np.median(early))
            z = effect / noise
            row.update(early=float(np.median(early)), late=float(np.median(late)), effect=effect, noise=float(noise), z=float(z),
                       drifts=bool(abs(z) >= Z_FLAG))
            if row["drifts"] and spec.direction != "none":
                row["toward_riskier"] = bool((effect > 0) == (spec.direction == "higher_riskier"))
            rows.append(row)
    return pd.DataFrame(rows)


def plot_spell(g: pd.DataFrame, metric: str, row: pd.Series, path, k: int = K_DEFAULT) -> None:
    """Metric against delivery number for one spell, with the early and late medians. Saves a PNG."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = g.sort_values("delivery")
    x = g.loc[g[metric].notna(), "delivery"].to_numpy()
    y = g[metric].dropna().to_numpy(float)
    fig, ax = plt.subplots(figsize=(7, 3.5))
    ax.plot(x, y, "o-", color="#455a64")
    ax.hlines(row["early"], x[0], x[k - 1], colors="#2e7d32", lw=3, label=f"first {k}: median {row['early']:.1f}")
    ax.hlines(row["late"], x[-k], x[-1], colors="#c62828", lw=3, label=f"last {k}: median {row['late']:.1f}")
    ax.set_xlabel("delivery number in the spell")
    ax.set_ylabel(metric)
    ax.set_title(f"{row['spell']}: change {row['effect']:+.1f} (noise {row['noise']:.1f})", fontsize=10)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
