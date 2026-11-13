"""Demo metrics from simulated bowlers, so the scoring and the app can be tried before you have real footage.

These numbers come from a computer-made skeleton. They are NOT real bowlers. Never put them in a report.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import synth
from .events.detect import Delivery
from .load.proxy import landing_load
from .metrics.compute import ALL_METRICS, compute

# name: (lateral flexion at FFC, at release, front knee at FFC, shoulder line at BFC / FFC) typical of that simulated bowler
PROFILES = {
    "demo_A": dict(lat_ffc_deg=8, lat_rel_deg=15, knee_ffc_deg=168, psi_bfc_deg=60, psi_ffc_deg=45),
    "demo_B": dict(lat_ffc_deg=22, lat_rel_deg=32, knee_ffc_deg=158, psi_bfc_deg=80, psi_ffc_deg=40),
    "demo_C": dict(lat_ffc_deg=34, lat_rel_deg=48, knee_ffc_deg=150, psi_bfc_deg=88, psi_ffc_deg=30),
}


def demo_metrics(per_clip: int = 14, seed: int = 0, fatigue_deg: float = 0.5) -> pd.DataFrame:
    """One row per delivery: three simulated bowlers x three views. `fatigue_deg` is how much the lean grows per delivery."""
    rng = np.random.default_rng(seed)
    rows = []
    for bowler, prof in PROFILES.items():
        for view in ("back", "side", "front"):
            clip = f"{bowler}_{view}"
            for i in range(per_clip):
                drift = fatigue_deg * i if bowler == "demo_B" else 0.0
                spec = synth.Spec(view=view, hand="right", fps=60.0,
                                  lat_ffc_deg=prof["lat_ffc_deg"] + drift + rng.normal(0, 1.5),
                                  lat_rel_deg=prof["lat_rel_deg"] + drift + rng.normal(0, 1.5),
                                  knee_ffc_deg=prof["knee_ffc_deg"] + rng.normal(0, 2.0),
                                  psi_bfc_deg=prof["psi_bfc_deg"] + rng.normal(0, 3.0),
                                  psi_ffc_deg=prof["psi_ffc_deg"] + rng.normal(0, 3.0),
                                  seed=int(rng.integers(1e6)))
                seq, t = synth.delivery(spec)
                d = Delivery(release=t["release"], ffc=t["ffc"], bfc=t["bfc"])
                vals = compute(seq, d, view, "right", half_window=0).values
                load = landing_load(seq, t["ffc"], "right")
                rows.append({"clip_id": clip, "delivery": i, "bowler_id": bowler, "view": view, "hand": "right",
                             "fps": seq.fps, "ffc_frame": t["ffc"], **{k: vals[k] for k in ALL_METRICS},
                             "load_index": load["load_index"], "flags": "DEMO DATA: simulated skeleton"})
    return pd.DataFrame(rows)
