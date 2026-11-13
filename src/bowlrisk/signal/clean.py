"""Clean joint tracks: drop weak points, fill short gaps, smooth."""
from __future__ import annotations

import copy

import numpy as np
from scipy.signal import butter, filtfilt

from ..pose.types import PoseSeq

ORDER = 4


ARM_JOINTS = ("elbow", "wrist", "pinky", "index", "thumb")


def default_cutoff(fs: float) -> float:
    """Cutoff in Hz. The guide's starting rule was 10 Hz but never above 40% of Nyquist (6 Hz at 30 FPS).
    On our 30 FPS clips the plots (reports/clean_montage_*.png) showed 6 Hz rounding the foot-plant minima while
    10 and 14 Hz were nearly identical and the raw MediaPipe tracks were already smooth, so M6 chose 10 Hz at
    every frame rate (67% of Nyquist at 30 FPS). See DECISIONS.md."""
    return min(10.0, 0.8 * fs / 2)


def interpolate_gaps(x: np.ndarray, max_gap: int) -> np.ndarray:
    """Fill runs of NaN no longer than max_gap rows by straight lines. Edges and long gaps stay NaN.

    x has shape (T,) or (T, ...). Each column is treated on its own.
    """
    out = np.array(x, dtype=float, copy=True)
    flat = out.reshape(out.shape[0], -1)
    for col in range(flat.shape[1]):
        y = flat[:, col]
        bad = np.isnan(y)
        if not bad.any() or bad.all():
            continue
        good_idx = np.flatnonzero(~bad)
        edges = np.flatnonzero(np.diff(np.concatenate(([0], bad.astype(int), [0]))))
        for start, stop in zip(edges[::2], edges[1::2]):       # runs [start, stop)
            if start == 0 or stop == len(y) or stop - start > max_gap:
                continue
            y[start:stop] = np.interp(np.arange(start, stop), good_idx, y[good_idx])
    return out


def lowpass(x: np.ndarray, fs: float, cutoff_hz: float | None = None, order: int = ORDER) -> np.ndarray:
    """Zero-phase Butterworth low-pass on every unbroken run of data.

    A run shorter than the filter needs (3 x (order + 1) + 1 rows) is left unchanged.
    """
    cutoff = min(cutoff_hz or default_cutoff(fs), 0.8 * fs / 2)
    b, a = butter(order, cutoff, btype="low", fs=fs)
    need = 3 * max(len(a), len(b)) + 1
    out = np.array(x, dtype=float, copy=True)
    flat = out.reshape(out.shape[0], -1)
    for col in range(flat.shape[1]):
        y = flat[:, col]
        ok = ~np.isnan(y)
        edges = np.flatnonzero(np.diff(np.concatenate(([0], ok.astype(int), [0]))))
        for start, stop in zip(edges[::2], edges[1::2]):
            if stop - start >= need:
                y[start:stop] = filtfilt(b, a, y[start:stop])
    return out


def clean(seq: PoseSeq, *, min_conf: float = 0.5, max_gap_s: float = 0.15,
          cutoff_hz: float | None = None, smooth: bool = True, arm_min_conf: float = 0.0) -> PoseSeq:
    """Return a cleaned copy. Records what it did in meta['clean'].

    smooth=False skips the low-pass filter. Use that for a coarse pass at a low frame rate,
    where a filter would flatten the fast arm swing you are looking for.
    """
    fs = seq.eff_fps
    max_gap = max(1, int(round(max_gap_s * fs)))
    xy = seq.xy.copy()
    limit = np.full(len(seq.names), min_conf)
    for i, n in enumerate(seq.names):        # MediaPipe gives the raised wrist a visibility below 0.5 in about 70% of
        if any(a in n for a in ARM_JOINTS):  # frames although the track is smooth, so arm joints use arm_min_conf
            limit[i] = arm_min_conf          # (they are only used to time the release, never in an angle)
    xy[seq.conf < limit[None, :]] = np.nan
    masked = float(np.isnan(xy).any(axis=2).mean())
    xy = interpolate_gaps(xy, max_gap)
    still_missing = float(np.isnan(xy).any(axis=2).mean())
    if smooth:
        xy = lowpass(xy, fs, cutoff_hz)
    world = None
    if seq.world is not None:
        world = interpolate_gaps(seq.world, max_gap)
        world = lowpass(world, fs, cutoff_hz) if smooth else world
    out = copy.copy(seq)
    out.xy, out.world = xy, world
    out.meta = {**seq.meta, "clean": {"min_conf": min_conf, "max_gap_rows": max_gap, "arm_min_conf": arm_min_conf,
                                       "cutoff_hz": (cutoff_hz or default_cutoff(fs)) if smooth else None, "fs": fs,
                                       "share_masked": masked, "share_still_missing": still_missing}}
    return out
