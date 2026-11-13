"""How wrong are angles computed from the pose model, compared with angles from your own clicks?"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..signal.angles import joint_angle, tilt_from_vertical
from .evaluate import TORSO
from .types import PoseSeq


def angle_errors(labels: list[dict], seqs: dict[str, PoseSeq]) -> pd.DataFrame:
    """How wrong are angles computed from the model, compared with angles from your clicks?

    seqs maps clip_id to the chosen model's PoseSeq. Angles: left and right knee (hip-knee-ankle)
    and trunk lean from vertical (mid-hip to mid-shoulder). One row per labelled frame and angle.
    """
    def from_points(get):
        out = {}
        for side in ("left", "right"):
            names = [f"{side}_hip", f"{side}_knee", f"{side}_ankle"]
            if all(n is not None for n in map(get, names)):
                out[f"{side}_knee"] = float(joint_angle(*[get(n) for n in names]))
        if all(get(n) is not None for n in TORSO):
            hip = (get("left_hip") + get("right_hip")) / 2
            sh = (get("left_shoulder") + get("right_shoulder")) / 2
            out["trunk_lean"] = float(tilt_from_vertical(hip, sh))
        return out

    rows = []
    for lab in labels:
        seq = seqs.get(lab["clip_id"])
        if seq is None or lab["frame"] >= seq.n_frames:
            continue
        pts = {k: np.asarray(v, float) for k, v in lab["points"].items()}
        truth = from_points(lambda n: pts.get(n))
        model = from_points(lambda n: (lambda p: None if np.isnan(p).any() else p)(seq.xy[lab["frame"], seq.index(n)]))
        for name, t in truth.items():
            if name in model:
                rows.append({"clip_id": lab["clip_id"], "frame": lab["frame"], "view": lab["view"], "angle": name,
                             "truth_deg": t, "model_deg": model[name], "error_deg": model[name] - t})
    return pd.DataFrame(rows)
