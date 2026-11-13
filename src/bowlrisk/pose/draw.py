"""Draw a skeleton on a frame, to look at what a model actually found."""
from __future__ import annotations

import cv2
import numpy as np

BONES = [
    ("left_shoulder", "right_shoulder"), ("left_hip", "right_hip"),
    ("left_shoulder", "left_hip"), ("right_shoulder", "right_hip"),
    ("left_shoulder", "left_elbow"), ("left_elbow", "left_wrist"),
    ("right_shoulder", "right_elbow"), ("right_elbow", "right_wrist"),
    ("left_hip", "left_knee"), ("left_knee", "left_ankle"),
    ("right_hip", "right_knee"), ("right_knee", "right_ankle"),
    ("left_ankle", "left_heel"), ("left_heel", "left_foot_index"), ("left_ankle", "left_foot_index"),
    ("right_ankle", "right_heel"), ("right_heel", "right_foot_index"), ("right_ankle", "right_foot_index"),
]


def draw_pose(bgr: np.ndarray, xy: np.ndarray, conf: np.ndarray, names: list[str],
              min_conf: float = 0.3) -> np.ndarray:
    """Return a copy of the frame with bones (green) and joints (red). Weak points are skipped."""
    img = bgr.copy()
    index = {n: i for i, n in enumerate(names)}

    def ok(i):
        return not np.isnan(xy[i]).any() and conf[i] >= min_conf

    for a, b in BONES:
        if a in index and b in index and ok(index[a]) and ok(index[b]):
            cv2.line(img, tuple(int(v) for v in xy[index[a]]), tuple(int(v) for v in xy[index[b]]),
                     (0, 220, 0), 3)
    for i in range(len(names)):
        if ok(i):
            cv2.circle(img, tuple(int(v) for v in xy[i]), 5, (0, 0, 255), -1)
    return img
