"""Compare the shape of two deliveries with dynamic time warping (DTW).

DTW lets two curves of the same movement match even when one is a little slower. Use it to ask
'which of my other deliveries does this one look like?', not to decide anything about injury.
"""
from __future__ import annotations

import numpy as np

from ..events.detect import SIDES, Delivery, point
from ..pose.types import PoseSeq
from ..signal.angles import joint_angle, tilt_from_vertical


def dtw(a: np.ndarray, b: np.ndarray, band: float = 0.2) -> tuple[float, list[tuple[int, int]]]:
    """DTW distance between (n, d) and (m, d) curves, with a Sakoe-Chiba band of `band` x length.

    Returns (cost per step along the path, path). 0 = identical shape."""
    a, b = np.atleast_2d(np.asarray(a, float).T).T, np.atleast_2d(np.asarray(b, float).T).T
    n, m = len(a), len(b)
    w = max(int(band * max(n, m)), abs(n - m))
    D = np.full((n + 1, m + 1), np.inf)
    D[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(max(1, i - w), min(m, i + w) + 1):
            c = np.linalg.norm(a[i - 1] - b[j - 1])
            D[i, j] = c + min(D[i - 1, j], D[i, j - 1], D[i - 1, j - 1])
    path, i, j = [], n, m
    while (i, j) != (0, 0):
        path.append((i - 1, j - 1))
        i, j = min(((i - 1, j), (i, j - 1), (i - 1, j - 1)), key=lambda ij: D[ij])
    return float(D[n, m] / len(path)), path[::-1]


def delivery_curve(seq: PoseSeq, d: Delivery, view: str, hand: str, *, pre_s: float = 0.3, post_s: float = 0.2,
                   n: int = 40) -> np.ndarray:
    """(n, k) curves from `pre_s` before front-foot contact to `post_s` after release, resampled to n points.

    back/front view: trunk lean. side view: front knee angle and trunk forward lean. Each in degrees."""
    mid_hip = (point(seq, "left_hip") + point(seq, "right_hip")) / 2
    mid_sh = (point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
    if view in ("back", "front"):
        sign = (1.0 if view == "front" else -1.0) * (1.0 if hand == "right" else -1.0)
        cols = [sign * tilt_from_vertical(mid_hip, mid_sh)]
    elif view == "side":
        f = SIDES[hand]["front"]
        cols = [joint_angle(point(seq, f"{f}_hip"), point(seq, f"{f}_knee"), point(seq, f"{f}_ankle")),
                tilt_from_vertical(mid_hip, mid_sh)]
    else:
        raise ValueError(f"no curve defined for view '{view}'")
    rows = seq.frame_numbers
    lo = int(np.argmin(np.abs(rows - (d.ffc - pre_s * seq.fps))))
    hi = int(np.argmin(np.abs(rows - (d.release + post_s * seq.fps))))
    idx = np.linspace(lo, hi, n)
    return np.stack([np.interp(idx, np.arange(len(c)), c) for c in cols], axis=1)


def nearest(curves: list[np.ndarray], i: int, k: int = 3, band: float = 0.2) -> list[tuple[int, float]]:
    """The k deliveries whose curve is closest in shape to delivery i: [(index, DTW cost)], closest first."""
    costs = [(j, dtw(curves[i], c, band)[0]) for j, c in enumerate(curves) if j != i]
    return sorted(costs, key=lambda t: t[1])[:k]
