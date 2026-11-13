"""Delivery metrics that depend on the camera view.

Image y points down. Every angle is measured in the picture, so it is a 2D projection of
the real body angle. Use these as an ordering (more or less), not as laboratory values.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..events.detect import SIDES, Delivery, foot_point, point, torso_length
from ..pose.types import PoseSeq
from ..signal.angles import joint_angle, tilt_from_vertical

BACK_FRONT = ("lat_flex_ffc_deg", "lat_flex_release_deg", "shoulder_rot_2d_deg")
SIDE = ("front_knee_ffc_deg", "front_knee_change_deg", "trunk_fwd_release_deg", "stride_torso")
ANY_VIEW = ("shoulder_rot_3d_deg", "bfc_to_ffc_ms", "ffc_to_release_ms")
ALL_METRICS = BACK_FRONT + SIDE + ANY_VIEW


@dataclass
class MetricResult:
    values: dict[str, float] = field(default_factory=dict)       # NaN where not computable
    flags: list[str] = field(default_factory=list)


def _med(series: np.ndarray, row: int, hw: int) -> float:
    seg = series[max(0, row - hw): row + hw + 1]
    return float(np.nanmedian(seg)) if np.isfinite(seg).any() else float("nan")


def _angle_wrap(a: float) -> float:
    return (a + 180.0) % 360.0 - 180.0


def compute(seq: PoseSeq, d: Delivery, view: str, hand: str, *, half_window: int = 1) -> MetricResult:
    """Metrics for one delivery. `view` is back, front, side (anything else gets timing only)."""
    res = MetricResult({m: float("nan") for m in ALL_METRICS})
    if d.ffc is None:
        res.flags.append("no front-foot contact: all metrics skipped")
        return res
    rows = seq.frame_numbers
    row_of = lambda f: int(np.argmin(np.abs(rows - f)))                 # noqa: E731
    r_f, r_r = row_of(d.ffc), row_of(d.release)
    r_b = row_of(d.bfc) if d.bfc is not None else None
    hw, fs = half_window, seq.eff_fps
    side = SIDES[hand]

    mid_hip = (point(seq, "left_hip") + point(seq, "right_hip")) / 2
    mid_sh = (point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
    L = torso_length(seq)

    if r_b is not None:
        res.values["bfc_to_ffc_ms"] = (d.ffc - d.bfc) / seq.fps * 1000
    res.values["ffc_to_release_ms"] = (d.release - d.ffc) / seq.fps * 1000

    if view in ("back", "front"):
        # lean toward the side away from the bowling arm is positive
        sign = (1.0 if view == "front" else -1.0) * (1.0 if hand == "right" else -1.0)
        lean = sign * tilt_from_vertical(mid_hip, mid_sh)
        res.values["lat_flex_ffc_deg"] = _med(lean, r_f, hw)
        res.values["lat_flex_release_deg"] = _med(lean, r_r, hw)
        if r_b is not None:
            width = np.linalg.norm(point(seq, "right_shoulder") - point(seq, "left_shoulder"), axis=1)
            ratio = width / np.linalg.norm(mid_sh - mid_hip, axis=1)
            ref = np.nanpercentile(ratio, 95)
            theta = np.degrees(np.arccos(np.clip(ratio / ref, 0, 1)))
            res.values["shoulder_rot_2d_deg"] = abs(_med(theta, r_b, hw) - _med(theta, r_f, hw))

    if view == "side":
        f_leg = side["front"]
        knee = joint_angle(point(seq, f"{f_leg}_hip"), point(seq, f"{f_leg}_knee"), point(seq, f"{f_leg}_ankle"))
        res.values["front_knee_ffc_deg"] = _med(knee, r_f, hw)
        res.values["front_knee_change_deg"] = _med(knee, r_r, hw) - _med(knee, r_f, hw)
        a_f, a_b = point(seq, f"{f_leg}_ankle"), point(seq, f"{side['back']}_ankle")
        forward = np.sign(np.nanmedian(a_f[r_f - hw: r_f + hw + 1, 0] - a_b[r_f - hw: r_f + hw + 1, 0]))
        res.values["trunk_fwd_release_deg"] = _med(forward * tilt_from_vertical(mid_hip, mid_sh), r_r, hw)
        res.values["stride_torso"] = abs(_med(a_f[:, 0] - a_b[:, 0], r_f, hw)) / L

    if seq.world is not None and r_b is not None:
        w = seq.world
        vec = w[:, seq.index("right_shoulder")] - w[:, seq.index("left_shoulder")]
        ang = np.degrees(np.arctan2(vec[:, 2], vec[:, 0]))
        res.values["shoulder_rot_3d_deg"] = abs(_angle_wrap(_med(ang, r_f, hw) - _med(ang, r_b, hw)))

    if d.bfc is None:
        res.flags.append("no back-foot contact: shoulder rotation and stride time skipped")
    low = seq.conf[[r_b if r_b is not None else r_f, r_f, r_r]].min(axis=0) < 0.5 if seq.conf is not None else None
    if low is not None and low.any():
        # arm joints are not confidence-checked in M6 (MediaPipe's wrist visibility is low in most frames), and no
        # kept metric uses them, so only torso and leg joints are flagged here
        arm = ("elbow", "wrist", "pinky", "index", "thumb")
        bad_joints = [n for n, bad in zip(seq.names, low) if bad and not any(a in n for a in arm)
                      and not any(k in n for k in ("eye", "ear", "mouth", "nose"))]
        if bad_joints:
            res.flags.append("some joints had low confidence at an event: " + ", ".join(bad_joints)[:200])
    return res
