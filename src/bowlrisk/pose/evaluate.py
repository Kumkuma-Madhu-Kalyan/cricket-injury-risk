"""Compare pose models against hand labels (PCK) and apply the decision rule."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .names import EVAL_JOINTS
from .types import PoseSeq

TORSO = ("left_shoulder", "right_shoulder", "left_hip", "right_hip")


def torso_length(points: dict) -> float | None:
    """Distance from the mid-shoulder to the mid-hip, the yardstick for 'close enough'."""
    if not all(j in points for j in TORSO):
        return None
    p = {j: np.asarray(points[j], float) for j in TORSO}
    mid_s = (p["left_shoulder"] + p["right_shoulder"]) / 2
    mid_h = (p["left_hip"] + p["right_hip"]) / 2
    length = float(np.linalg.norm(mid_s - mid_h))
    return length if length > 1e-6 else None


def errors_table(labels: list[dict], seqs: dict[tuple[str, str], PoseSeq]) -> pd.DataFrame:
    """One row per (model, labelled frame, joint). err_torso is NaN when the model found nothing."""
    rows = []
    for (model, clip_id), seq in seqs.items():
        for lab in (e for e in labels if e["clip_id"] == clip_id):
            ref = torso_length(lab["points"])
            if ref is None or lab["frame"] >= seq.n_frames:
                continue
            for joint in EVAL_JOINTS:
                if joint not in lab["points"] or joint not in seq.names:
                    continue
                pred = seq.xy[lab["frame"], seq.index(joint)]
                found = not np.isnan(pred).any()
                err = float(np.linalg.norm(pred - np.asarray(lab["points"][joint]))) if found else np.nan
                rows.append({"model": model, "clip_id": clip_id, "view": lab["view"],
                             "frame": lab["frame"], "joint": joint, "found": found,
                             "err_px": err, "err_torso": err / ref if found else np.nan})
    return pd.DataFrame(rows)


def pck(df: pd.DataFrame, thr: float) -> float:
    """Share of labelled joints predicted within thr x torso length. A miss counts as wrong."""
    return float((df["err_torso"] <= thr).mean()) if len(df) else float("nan")


def summarise(errors: pd.DataFrame, seqs: dict[tuple[str, str], PoseSeq]) -> pd.DataFrame:
    out = []
    for model, df in errors.groupby("model"):
        mine = [s for (m, _), s in seqs.items() if m == model]
        out.append({
            "model": model,
            "joints_scored": len(df),
            "detect_rate": float(df["found"].mean()),
            "pck10": pck(df, 0.10),
            "pck20": pck(df, 0.20),
            "median_err_torso": float(df["err_torso"].median()),
            "sec_per_frame": float(np.mean([s.meta.get("sec_per_frame", np.nan) for s in mine])),
            "has_feet": bool(mine[0].has_feet),
        })
    return pd.DataFrame(out).set_index("model").sort_values("pck20", ascending=False)


def decide(summary: pd.DataFrame, *, min_detect: float = 0.90, margin: float = 0.03,
           slow_s: float = 0.5) -> tuple[str, list[str]]:
    """The bake-off rule, written down before looking at the numbers."""
    why = []
    ok = summary[summary["detect_rate"] >= min_detect]
    if ok.empty:
        return "none", [f"no model found the bowler in {min_detect:.0%} of labelled joints"]
    best = ok["pck20"].max()
    close = ok[ok["pck20"] >= best - margin]
    why.append(f"best PCK@0.2 is {best:.2f}; models within {margin:.2f} of it: {', '.join(close.index)}")
    with_feet = close[close["has_feet"]]
    pool = with_feet if not with_feet.empty else close
    if not with_feet.empty and len(close) > len(with_feet):
        why.append("preferred a model with heel and toe points, which M7 uses to find foot contact")
    if with_feet.empty:
        why.append("no close model has heel and toe points; M7 must use ankles only")
    chosen = pool.sort_values(["pck20", "sec_per_frame"], ascending=[False, True]).index[0]
    why.append(f"chosen: {chosen}")
    if summary.loc[chosen, "sec_per_frame"] > slow_s:
        why.append(f"warning: {summary.loc[chosen, 'sec_per_frame']:.2f} s per frame is slow for many clips")
    return chosen, why

