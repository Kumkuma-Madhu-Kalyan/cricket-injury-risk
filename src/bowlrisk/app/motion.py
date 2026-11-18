"""Turn the pose found in a video into the frames the 3D body plays back.

The 3D joints are MediaPipe's *world* landmarks: an estimate of the body in metres from ONE camera, with the pelvis as the
origin. So the body is drawn in place (no run-up travel) and depth is approximate. It is a picture of the pose the model
found, not a measurement."""
from __future__ import annotations

import warnings

import numpy as np

from ..signal.clean import interpolate_gaps, lowpass

# joints sent to the browser, in this order (MediaPipe names)
JOINTS = ["nose", "left_ear", "right_ear", "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
          "left_wrist", "right_wrist", "left_index", "right_index", "left_hip", "right_hip", "left_knee", "right_knee",
          "left_ankle", "right_ankle", "left_heel", "right_heel", "left_foot_index", "right_foot_index"]
FOOT = ("left_ankle", "right_ankle", "left_heel", "right_heel", "left_foot_index", "right_foot_index")


def to_scene_axes(world: np.ndarray) -> np.ndarray:
    """MediaPipe world (x right, y down, z away from the camera) -> viewer axes (x right, y up, z toward the camera),
    so the default camera looks at the body the way the video does."""
    out = np.array(world, dtype=float, copy=True)
    out[..., 1] *= -1
    out[..., 2] *= -1
    return out


def _fill_edges(x: np.ndarray) -> np.ndarray:
    """Repeat the nearest found row into leading and trailing gaps so the body does not vanish at the ends."""
    out = x.copy()
    ok = ~np.isnan(out).reshape(len(out), -1).any(axis=1)
    if not ok.any():
        return out
    first, last = np.flatnonzero(ok)[[0, -1]]
    out[:first] = out[first]
    out[last + 1:] = out[last]
    return out


def seq_to_frames(seq, n_frames: int, fps: float) -> tuple[np.ndarray, np.ndarray]:
    """(n_frames, J, 3) joints in viewer axes and an (n_frames,) 'valid' mask, from one pose window (a PoseSeq with world
    landmarks and frame_idx). Rows of the video the window does not cover stay invalid (NaN)."""
    names = list(seq.names)
    cols = [names.index(j) for j in JOINTS]
    w = to_scene_axes(seq.world[:, cols, :])
    fn = seq.frame_numbers.astype(int)
    keep = (fn >= 0) & (fn < n_frames)
    out = np.full((n_frames, len(JOINTS), 3), np.nan)
    out[fn[keep]] = w[keep]
    return out, ~np.isnan(out).reshape(n_frames, -1).any(axis=1)


def build_motion(windows: list, n_frames: int, fps: float, events: list[dict] | None = None, hand: str = "right",
                 smooth_hz: float = 6.0) -> dict | None:
    """windows: cleaned PoseSeq windows (each with .world and .frame_idx). events: one dict per delivery with frame numbers
    'bfc', 'ffc' and 'release'. Returns a JSON-ready dict for the browser, or None when no window has 3D landmarks."""
    windows = [w for w in windows if getattr(w, "world", None) is not None]
    if not windows or n_frames < 2:
        return None
    pts = np.full((n_frames, len(JOINTS), 3), np.nan)
    for seq in windows:
        part, ok = seq_to_frames(seq, n_frames, fps)
        pts[ok] = part[ok]
    valid = ~np.isnan(pts).reshape(n_frames, -1).any(axis=1)
    if valid.sum() < 2:
        return None
    # fill short gaps, then smooth each run of found frames lightly (the pose was already low-passed once)
    pts = interpolate_gaps(pts, max_gap=max(1, int(round(0.15 * fps))))
    valid = ~np.isnan(pts).reshape(n_frames, -1).any(axis=1)
    pts = lowpass(pts, fps, min(smooth_hz, 0.8 * fps / 2)) if fps > 8 else pts
    # the floor: lowest foot point in each frame, smoothed, so the body stands on the ground instead of floating or sinking
    fi = [JOINTS.index(n) for n in FOOT]
    with warnings.catch_warnings():                      # rows with no pose at all are all-NaN: that is expected here
        warnings.simplefilter("ignore", RuntimeWarning)
        low = np.nanmin(pts[:, fi, 1], axis=1)
    low = np.where(np.isnan(low), np.nanmedian(low), low)
    k = 5
    low = np.convolve(np.pad(low, (k // 2, k // 2), mode="edge"), np.ones(k) / k, mode="valid")
    pts[:, :, 1] -= low[:, None]
    pts = _fill_edges(pts)
    covered = np.zeros(n_frames, dtype=bool)          # rows inside a pose window: held at the ends, so the body stays while the person does
    for seq in windows:
        fn = seq.frame_numbers.astype(int)
        covered[max(0, fn.min()):min(n_frames, fn.max() + 1)] = True
    valid = covered & ~np.isnan(pts).reshape(n_frames, -1).any(axis=1)
    # body size from the legs (hip to knee to ankle is about 49% of standing height), median over the found frames
    leg = []
    for side in ("left", "right"):
        h, k, a = (pts[valid, JOINTS.index(f"{side}_{n}"), :] for n in ("hip", "knee", "ankle"))
        leg.append(np.linalg.norm(h - k, axis=1) + np.linalg.norm(k - a, axis=1))
    height = float(np.nanmedian(np.concatenate(leg))) / 0.49
    height = float(np.clip(height, 1.4, 2.1)) if np.isfinite(height) else 1.75
    return {"fps": float(fps), "n": int(n_frames), "joints": JOINTS, "hand": hand, "height": round(height, 3),
            "valid": [bool(v) for v in valid],
            # rows the pose does not cover are sent empty, so a long video with a few deliveries stays small
            "frames": [[round(float(c), 3) for c in row.reshape(-1)] if ok else [] for row, ok in zip(pts, valid)],
            "events": [{"n": i + 1, **{k: (None if e.get(k) is None else int(e[k])) for k in ("bfc", "ffc", "release")}}
                       for i, e in enumerate(events or [])]}
