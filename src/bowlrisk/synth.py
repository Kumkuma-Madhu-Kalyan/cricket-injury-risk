"""Synthetic bowlers with known answers.

A simple 3D skeleton is moved through one delivery, then projected to a side, back or front
camera. Real footage will differ. Use this to test code and to try the app without video.

World axes (metres): X toward the batter, Y up, Z toward the bowler's right.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .pose.names import MEDIAPIPE_33
from .pose.types import PoseSeq

LEG, UPPER, FORE, TORSO, HALF_SH, HALF_HIP, ANKLE_H = 0.45, 0.30, 0.35, 0.50, 0.20, 0.10, 0.08
ARM = UPPER + FORE


@dataclass
class Spec:
    fps: float = 60.0
    seconds: float = 4.0
    ffc_s: float = 2.0                 # time of front-foot contact
    bfc_before_s: float = 0.14         # back-foot contact this long before FFC
    rel_after_s: float = 0.05          # release this long after FFC
    hand: str = "right"
    view: str = "side"                 # side, back or front
    knee_ffc_deg: float = 160.0
    knee_rel_deg: float = 170.0
    lat_ffc_deg: float = 15.0          # trunk lean away from the bowling arm
    lat_rel_deg: float = 30.0
    fwd_ffc_deg: float = 10.0
    fwd_rel_deg: float = 25.0
    psi_bfc_deg: float = 75.0          # shoulder line: 0 = square to the pitch, 90 = side-on
    psi_ffc_deg: float = 35.0
    psi_rel_deg: float = -10.0
    noise_px: float = 0.0
    scale: float = 150.0               # pixels per metre
    seed: int = 0


def _track(t, keys):
    return np.interp(t, [k[0] for k in keys], [k[1] for k in keys])


def _knee(hip, ankle):
    """Knee position for a two-bone leg in the X-Y plane, bending toward +X."""
    mid, vec = (hip + ankle) / 2, ankle - hip
    d = np.linalg.norm(vec, axis=-1, keepdims=True)
    h = np.sqrt(np.clip(LEG ** 2 - (d / 2) ** 2, 0, None))
    perp = np.stack([-vec[..., 1], vec[..., 0], np.zeros_like(vec[..., 0])], axis=-1)
    perp = perp / np.maximum(np.linalg.norm(perp, axis=-1, keepdims=True), 1e-9)
    perp = np.where(perp[..., :1] < 0, -perp, perp)
    return mid + h * perp


def delivery(spec: Spec = Spec()) -> tuple[PoseSeq, dict]:
    """Return (PoseSeq in MediaPipe naming, truth). truth holds event frames and joint values."""
    s = spec
    t = np.arange(0, s.seconds, 1 / s.fps)
    tf, tb, tr = s.ffc_s, s.ffc_s - s.bfc_before_s, s.ffc_s + s.rel_after_s
    sgn = 1.0 if s.hand == "right" else -1.0

    # pelvis path
    dx_f = 0.40
    d_ffc = 2 * LEG * np.sin(np.radians(s.knee_ffc_deg) / 2)
    x_land = 0.42 + dx_f
    dx_rel = x_land - 0.57
    d_rel = 2 * LEG * np.sin(np.radians(s.knee_rel_deg) / 2)
    px = _track(t, [(tb - 1.0, -5.0), (tb - 0.5, -2.4), (tb, 0.0), (tf, 0.42), (tr, 0.57), (tr + 0.3, 0.9), (1e3, 0.9)])
    py = _track(t, [(tb - 1.0, 0.95), (tb, ANKLE_H + 0.88), (tf, ANKLE_H + np.sqrt(d_ffc ** 2 - dx_f ** 2)),
                    (tr, ANKLE_H + np.sqrt(d_rel ** 2 - dx_rel ** 2)), (tr + 0.3, 0.9), (1e3, 0.9)])
    pelvis = np.stack([px, py, np.zeros_like(px)], axis=-1)

    # feet
    u = np.clip((t - (tf - 0.30)) / 0.30, 0, 1)
    front_x = np.where(t < tf - 0.30, x_land - 1.2 - 5.0 * (tf - 0.30 - t), x_land - 1.2 * (1 - u) ** 2)
    front_y = ANKLE_H + 0.35 * np.sin(np.pi * u)
    v = np.clip((t - (tb - 0.25)) / 0.25, 0, 1)
    back_x = np.where(t < tb - 0.25, -0.9 - 5.0 * (tb - 0.25 - t),
                      np.where(t <= tf + 0.15, -0.9 * (1 - v) ** 2, 1.5 * (t - tf - 0.15)))
    back_y = ANKLE_H + 0.25 * np.sin(np.pi * v)
    front_ankle = np.stack([front_x, front_y, np.full_like(t, -sgn * HALF_HIP)], axis=-1)
    back_ankle = np.stack([back_x, back_y, np.full_like(t, sgn * HALF_HIP)], axis=-1)
    z_hip = np.array([0, 0, sgn * HALF_HIP])
    front_hip, back_hip = pelvis - z_hip, pelvis + z_hip          # front leg is on the side opposite the bowling arm

    # trunk and shoulders
    def key(pre, bfc, ffc, rel, post):
        return [(tb - 1.0, pre), (tb, bfc), (tf, ffc), (tr, rel), (tr + 0.3, post), (1e3, post)]
    lat = np.radians(_track(t, key(s.lat_ffc_deg / 2, s.lat_ffc_deg / 2, s.lat_ffc_deg, s.lat_rel_deg, 10)))
    fwd = np.radians(_track(t, key(s.fwd_ffc_deg / 2, s.fwd_ffc_deg / 2, s.fwd_ffc_deg, s.fwd_rel_deg, 15)))
    psi = np.radians(_track(t, key(s.psi_bfc_deg, s.psi_bfc_deg, s.psi_ffc_deg, s.psi_rel_deg, 0)))
    trunk = TORSO * np.stack([np.sin(fwd), np.cos(fwd) * np.cos(lat), -sgn * np.cos(fwd) * np.sin(lat)], axis=-1)
    mid_sh = pelvis + trunk
    r_off = HALF_SH * np.stack([-sgn * np.sin(psi), np.zeros_like(psi), np.cos(psi)], axis=-1)
    r_sh, l_sh = mid_sh + r_off, mid_sh - r_off

    # arms: angle from straight down, forward-up positive; 180 = overhead
    alpha = np.radians(_track(t, [(tr - 1.0, -30), (tb, 40), (tr, 180), (tr + 0.3, 320), (1e3, 320)]))
    nb_alpha = np.radians(60.0)
    bowl_sh, other_sh = (r_sh, l_sh) if s.hand == "right" else (l_sh, r_sh)

    def arm(shoulder, ang):
        d = np.stack([np.sin(ang), -np.cos(ang), np.zeros_like(ang)], axis=-1)
        return shoulder + UPPER * d, shoulder + ARM * d
    bowl_elbow, bowl_wrist = arm(bowl_sh, alpha)
    oth_elbow, oth_wrist = arm(other_sh, np.full_like(t, nb_alpha))
    if s.hand == "right":
        r_el, r_wr, l_el, l_wr = bowl_elbow, bowl_wrist, oth_elbow, oth_wrist
    else:
        l_el, l_wr, r_el, r_wr = bowl_elbow, bowl_wrist, oth_elbow, oth_wrist

    nose = mid_sh + 0.28 * trunk / TORSO + np.array([0.08, 0, 0])
    if s.hand == "right":
        l_hip, r_hip, l_ank, r_ank = front_hip, back_hip, front_ankle, back_ankle
    else:
        r_hip, l_hip, r_ank, l_ank = front_hip, back_hip, front_ankle, back_ankle
    j = {"nose": nose, "left_shoulder": l_sh, "right_shoulder": r_sh, "left_elbow": l_el, "right_elbow": r_el,
         "left_wrist": l_wr, "right_wrist": r_wr, "left_hip": l_hip, "right_hip": r_hip,
         "left_knee": _knee(l_hip, l_ank), "right_knee": _knee(r_hip, r_ank),
         "left_ankle": l_ank, "right_ankle": r_ank}
    j["left_heel"], j["right_heel"] = l_ank + [-0.07, -ANKLE_H, 0], r_ank + [-0.07, -ANKLE_H, 0]
    j["left_foot_index"], j["right_foot_index"] = l_ank + [0.15, -0.07, 0], r_ank + [0.15, -0.07, 0]
    fallback = {"eye": "nose", "ear": "nose", "mouth": "nose", "pinky": "wrist", "index": "wrist", "thumb": "wrist"}
    full = {}
    for name in MEDIAPIPE_33:
        if name in j:
            full[name] = j[name]
        else:
            part = next(k for k in fallback if k in name)
            side = "left_" if name.startswith("left") else "right_" if name.startswith("right") else ""
            full[name] = j[side + "wrist"] if fallback[part] == "wrist" else j["nose"]

    # camera
    right, up, away = {"side": ([1, 0, 0], [0, 1, 0], [0, 0, -1]),
                       "back": ([0, 0, 1], [0, 1, 0], [1, 0, 0]),
                       "front": ([0, 0, -1], [0, 1, 0], [-1, 0, 0])}[s.view]
    right, up, away = (np.array(a, float) for a in (right, up, away))
    cx, cy = 640 - (0.4 * s.scale if s.view == "side" else 0), 600
    pts = np.stack([full[n] for n in MEDIAPIPE_33], axis=1)                   # (T, 33, 3)
    xy = np.stack([cx + s.scale * (pts @ right), cy - s.scale * (pts @ up)], axis=-1)
    rng = np.random.default_rng(s.seed)
    if s.noise_px:
        xy = xy + rng.normal(0, s.noise_px, xy.shape)
    rel = pts - pelvis[:, None, :]
    world = np.stack([rel @ right, -(rel @ up), rel @ away], axis=-1)         # camera-style axes, hip origin
    seq = PoseSeq("synthetic", MEDIAPIPE_33, s.fps, 1280, 720, xy, np.ones(xy.shape[:2]), world,
                  {"view": s.view, "hand": s.hand})
    f = lambda sec: int(round(sec * s.fps))      # noqa: E731
    truth = {"bfc": f(tb), "ffc": f(tf), "release": f(tr), "hand": s.hand, "view": s.view,
             "knee_ffc_deg": s.knee_ffc_deg, "knee_rel_deg": s.knee_rel_deg,
             "lat_ffc_deg": s.lat_ffc_deg, "lat_rel_deg": s.lat_rel_deg,
             "fwd_rel_deg": s.fwd_rel_deg, "rotation_deg": abs(s.psi_ffc_deg - s.psi_bfc_deg),
             "stride_torso": (x_land - 0.0) / TORSO, "bfc_to_ffc_s": s.bfc_before_s, "ffc_to_rel_s": s.rel_after_s}
    return seq, truth


def idle(spec: Spec, seconds: float) -> PoseSeq:
    """The bowler standing still: the first frame of a delivery, repeated."""
    seq, _ = delivery(spec)
    n = int(seconds * spec.fps)
    return PoseSeq("synthetic", seq.names, seq.fps, seq.width, seq.height, np.repeat(seq.xy[:1], n, axis=0),
                   np.ones((n, len(seq.names))), np.repeat(seq.world[:1], n, axis=0), dict(seq.meta))


def concat(parts: list[PoseSeq]) -> PoseSeq:
    first = parts[0]
    return PoseSeq("synthetic", first.names, first.fps, first.width, first.height,
                   np.concatenate([p.xy for p in parts]), np.concatenate([p.conf for p in parts]),
                   np.concatenate([p.world for p in parts]), dict(first.meta))


def as_runner(full: PoseSeq):
    """Behave like a pose model run: runner(start, stop, step) -> PoseSeq of those frames."""
    def run(start: int = 0, stop: int | None = None, step: int = 1) -> PoseSeq:
        idx = np.arange(start, full.n_frames if stop is None else min(stop, full.n_frames), step)
        return PoseSeq(full.model, full.names, full.fps, full.width, full.height, full.xy[idx], full.conf[idx],
                       None if full.world is None else full.world[idx], dict(full.meta), idx)
    return run
