"""A relative landing-load index from video. NOT a force measurement.

Video at 30 to 60 FPS cannot capture the first few tens of milliseconds of impact, so the
number is a smoothed, relative index. Compare a bowler with himself, not with published
values in times body weight.
"""
from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter

from ..events.detect import SIDES, point
from ..pose.types import PoseSeq

G = 9.81
# share of body mass and where each segment's centre sits: (mass fraction, joint A, joint B)
SEGMENTS = [
    (0.081, "nose", "nose"),
    (0.497, "mid_shoulder", "mid_hip"),
    (0.028, "left_shoulder", "left_elbow"), (0.028, "right_shoulder", "right_elbow"),
    (0.022, "left_elbow", "left_wrist"), (0.022, "right_elbow", "right_wrist"),
    (0.100, "left_hip", "left_knee"), (0.100, "right_hip", "right_knee"),
    (0.061, "left_knee", "left_ankle"), (0.061, "right_knee", "right_ankle"),
]


def _p(seq: PoseSeq, name: str) -> np.ndarray:
    if name == "mid_shoulder":
        return (point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
    if name == "mid_hip":
        return (point(seq, "left_hip") + point(seq, "right_hip")) / 2
    return point(seq, name)


def centre_of_mass(seq: PoseSeq) -> np.ndarray:
    """(T, 2) pixel position of the whole-body centre of mass. NaN if any segment is missing."""
    assert abs(sum(m for m, _, _ in SEGMENTS) - 1.0) < 1e-9
    return sum(m * (_p(seq, a) + _p(seq, b)) / 2 for m, a, b in SEGMENTS)


def load_index(h_torso: np.ndarray, fs: float, torso_m: float = 0.50, *, smooth_s: float = 0.1) -> np.ndarray:
    """From the centre-of-mass height above the planted foot (in torso lengths) to a per-row index.

    index = 1 + (upward acceleration of the centre of mass) / g.
    1.0 = standing still. Larger = stronger braking.
    """
    win = max(5, 2 * int(round(smooth_s * fs / 2)) + 1)
    acc = savgol_filter(h_torso, win, 3, deriv=2, delta=1 / fs) * torso_m
    return 1.0 + acc / G


def landing_load(seq: PoseSeq, ffc_frame: int, hand: str, *, window_s: float = 0.15,
                 torso_m: float = 0.50) -> dict:
    """Peak of the load index in the window after front-foot contact."""
    fs = seq.eff_fps
    rows = seq.frame_numbers
    r_f = int(np.argmin(np.abs(rows - ffc_frame)))
    com = centre_of_mass(seq)
    ankle = point(seq, f"{SIDES[hand]['front']}_ankle")
    torso = np.linalg.norm((point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
                           - (point(seq, "left_hip") + point(seq, "right_hip")) / 2, axis=1)
    h = (ankle[:, 1] - com[:, 1]) / torso                    # image y points down
    stop = min(len(h), r_f + max(2, int(round(window_s * fs))) + 1)
    near = slice(max(0, r_f - 3), min(len(h), stop + 3))        # only the joints near landing have to be present
    if np.isnan(h[near]).any() or np.isfinite(h).sum() < 8:
        return {"load_index": float("nan"), "reliable": False, "note": "missing joints near landing"}
    good = np.isfinite(h)
    h = np.interp(np.arange(len(h)), np.flatnonzero(good), h[good])   # fill far-away gaps so the filter can run
    idx = load_index(h, fs, torso_m)
    return {"load_index": float(np.max(idx[r_f:stop])), "reliable": seq.fps >= 50,
            "note": "relative index" + ("" if seq.fps >= 50 else "; frame rate below 50, treat as rough")}
