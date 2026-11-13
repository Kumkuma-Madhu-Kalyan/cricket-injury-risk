"""Check detected events against the frames you labelled by hand in M5."""
from __future__ import annotations

import numpy as np
import pandas as pd

EVENTS = ("bfc", "ffc", "release")


def truth_from_labels(labels: list[dict]) -> dict[str, dict[str, int]]:
    """Clips with exactly three labelled frames: earliest = back-foot contact, then front-foot contact, then release."""
    frames: dict[str, list[int]] = {}
    for e in labels:
        frames.setdefault(e["clip_id"], []).append(int(e["frame"]))
    return {c: dict(zip(EVENTS, sorted(f))) for c, f in frames.items() if len(f) == 3}


def event_errors(records: list[dict], truth: dict[str, dict[str, int]], fps: dict[str, float]) -> pd.DataFrame:
    """One row per (clip, event): detected - labelled, in frames and milliseconds. Detected deliveries are
    matched to the labelled one by the nearest release frame."""
    rows = []
    for clip, t in truth.items():
        mine = [r for r in records if r["clip_id"] == clip]
        if not mine:
            rows += [{"clip_id": clip, "event": ev, "error_frames": np.nan, "error_ms": np.nan} for ev in EVENTS]
            continue
        best = min(mine, key=lambda r: abs(r["release"] - t["release"]))
        for ev in EVENTS:
            got = best.get(ev)
            err = np.nan if got is None else got - t[ev]
            rows.append({"clip_id": clip, "event": ev, "error_frames": err,
                         "error_ms": err / fps[clip] * 1000 if got is not None else np.nan})
    return pd.DataFrame(rows)


def summarise(errors: pd.DataFrame) -> pd.DataFrame:
    out = []
    for ev, d in errors.groupby("event"):
        e = d["error_frames"]
        out.append({"event": ev, "clips": len(d), "found": int(e.notna().sum()),
                    "bias_frames": float(e.mean()), "mean_abs_frames": float(e.abs().mean()),
                    "within_1": float((e.abs() <= 1).sum() / len(d)), "within_2": float((e.abs() <= 2).sum() / len(d))})
    return pd.DataFrame(out).set_index("event").loc[list(EVENTS)]
