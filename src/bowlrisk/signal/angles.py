"""Angles from points. Image coordinates: x to the right, y DOWN."""
from __future__ import annotations

import numpy as np


def angle_between(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Unsigned angle in degrees (0 to 180) between vectors, along the last axis."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    dot = np.sum(u * v, axis=-1)
    norm = np.linalg.norm(u, axis=-1) * np.linalg.norm(v, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        cos = np.clip(dot / norm, -1.0, 1.0)
    return np.degrees(np.arccos(cos))


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Interior angle at b between the segments b->a and b->c. 180 = straight."""
    return angle_between(np.asarray(a, float) - b, np.asarray(c, float) - b)


def tilt_from_vertical(low: np.ndarray, high: np.ndarray) -> np.ndarray:
    """Signed lean of the line low->high from straight up, in degrees.

    Positive when `high` is to the image right of `low`. Works on (..., 2) arrays.
    """
    d = np.asarray(high, float) - np.asarray(low, float)
    return np.degrees(np.arctan2(d[..., 0], -d[..., 1]))     # -y because image y points down
