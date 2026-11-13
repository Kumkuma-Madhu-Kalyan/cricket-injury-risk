"""Find deliveries and their three key moments: back-foot contact, front-foot contact, release.

Everything works in units of torso length, so it does not depend on how big the bowler is
in the picture. Frame numbers are always numbers in the video file.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy.signal import find_peaks

from ..pose.types import PoseSeq

SIDES = {"right": {"wrist": "right_wrist", "front": "left", "back": "right"},
         "left": {"wrist": "left_wrist", "front": "right", "back": "left"}}


@dataclass
class Delivery:
    release: int
    ffc: int | None = None          # front-foot contact
    bfc: int | None = None          # back-foot contact
    flags: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.ffc is not None and self.bfc is not None


def point(seq: PoseSeq, name: str) -> np.ndarray:
    return seq.xy[:, seq.index(name), :]


def torso_length(seq: PoseSeq) -> float:
    """Median shoulder-midpoint to hip-midpoint distance in pixels."""
    mid_s = (point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
    mid_h = (point(seq, "left_hip") + point(seq, "right_hip")) / 2
    return float(np.nanmedian(np.linalg.norm(mid_s - mid_h, axis=1)))


def foot_point(seq: PoseSeq, side: str, use_feet: bool = True) -> np.ndarray:
    """Where the foot is: average of ankle, heel and toe if the model has them, else the ankle."""
    names = [f"{side}_ankle"]
    if use_feet and seq.has_feet:
        names += [f"{side}_heel", f"{side}_foot_index"]
    return np.nanmean(np.stack([point(seq, n) for n in names]), axis=0)


def arm_height(seq: PoseSeq, hand: str) -> np.ndarray:
    """Bowling wrist height above the mid-shoulder, in torso lengths. Positive = above the shoulders."""
    mid_sh = (point(seq, "left_shoulder") + point(seq, "right_shoulder")) / 2
    wrist = point(seq, SIDES[hand]["wrist"])
    return -(wrist[:, 1] - mid_sh[:, 1]) / torso_length(seq)       # image y points down


def speed(track: np.ndarray, fs: float, length: float, cam: np.ndarray | None = None) -> np.ndarray:
    """Speed of a (T, 2) track in torso lengths per second.

    cam (T, 2) is the background displacement per row (ingest.camera.background_shift). When given, the speed is
    measured against the ground, so a foot planted on a panning camera's picture reads as stopped."""
    if cam is not None:
        track = track - np.cumsum(cam, axis=0)
    return np.linalg.norm(np.gradient(track, axis=0), axis=1) * fs / length


def find_release_candidates(seq: PoseSeq, hand: str, *, overhead: float = 0.8, prominence: float = 0.5,
                            min_gap_s: float = 3.0) -> list[int]:
    """Frame numbers where the bowling arm is clearly overhead. Works on coarse or fine data."""
    h = np.nan_to_num(arm_height(seq, hand), nan=-10.0)
    peaks, _ = find_peaks(h, height=overhead, prominence=prominence,
                          distance=max(1, int(min_gap_s * seq.eff_fps)))
    return [int(seq.frame_numbers[p]) for p in peaks]


def _last_peak_then_plant(v: np.ndarray, lo: int, hi: int, plant_frac: float, use_last: bool) -> int | None:
    """In v[lo:hi] find a speed peak, then the first row after it where speed fell below plant_frac x peak."""
    seg = np.nan_to_num(v[lo:hi], nan=0.0)
    if len(seg) < 3 or seg.max() <= 0:
        return None
    peaks, _ = find_peaks(seg, prominence=0.25 * seg.max())
    if len(peaks) == 0:
        return None
    p = peaks[-1] if use_last else peaks[int(np.argmax(seg[peaks]))]
    below = np.flatnonzero(seg[p:] < plant_frac * seg[p])
    return int(lo + p + below[0]) if len(below) else None


def detect_events(seq: PoseSeq, hand: str, release_hint: int, *, use_feet: bool = True,
                  plant_frac: float = 0.25, back_peak: str = "last", cam: np.ndarray | None = None) -> Delivery:
    """Refine one delivery around a release hint (a frame number). Needs data at full frame rate.

    back_peak: "last" uses the last speed peak of the back foot before front-foot contact,
    "highest" uses the largest one. Try both when you check events against your own labels.
    """
    fs = seq.eff_fps
    rows = seq.frame_numbers
    row_of = lambda frame: int(np.argmin(np.abs(rows - frame)))        # noqa: E731
    sec = lambda s: max(1, int(round(s * fs)))                          # noqa: E731
    n, L = len(rows), torso_length(seq)
    side = SIDES[hand]
    h = np.nan_to_num(arm_height(seq, hand), nan=-10.0)

    r0 = row_of(release_hint)
    lo, hi = max(0, r0 - sec(0.15)), min(n, r0 + sec(0.15) + 1)
    release_row = lo + int(np.argmax(h[lo:hi]))
    out = Delivery(release=int(rows[release_row]))

    v_front = speed(foot_point(seq, side["front"], use_feet), fs, L, cam)
    ffc_row = _last_peak_then_plant(v_front, max(0, release_row - sec(0.6)), min(n, release_row + sec(0.1) + 1),
                                    plant_frac, use_last=True)
    if ffc_row is None:
        out.flags.append("no front-foot plant found")
        return out
    out.ffc = int(rows[ffc_row])

    v_back = speed(foot_point(seq, side["back"], use_feet), fs, L, cam)
    bfc_row = _last_peak_then_plant(v_back, max(0, ffc_row - sec(0.7)), max(0, ffc_row - 1),
                                    plant_frac, use_last=(back_peak == "last"))
    if bfc_row is None or bfc_row >= ffc_row:
        out.flags.append("no back-foot plant found")
    else:
        out.bfc = int(rows[bfc_row])
    if out.ffc is not None and out.release < out.ffc - sec(0.05):
        out.flags.append("release before front-foot contact")
    return out


def windows_from_candidates(candidates: list[int], fps: float, n_frames: int, *, before_s: float = 1.5,
                            after_s: float = 1.0) -> list[tuple[int, int]]:
    """Frame ranges (start, stop) to re-run at full rate around each candidate. Overlaps are merged."""
    spans = sorted((max(0, c - int(before_s * fps)), min(n_frames, c + int(after_s * fps))) for c in candidates)
    merged: list[list[int]] = []
    for a, b in spans:
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [(a, b) for a, b in merged]
