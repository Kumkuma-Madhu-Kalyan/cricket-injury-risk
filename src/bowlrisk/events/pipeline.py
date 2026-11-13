"""From a video's pose runs to a list of deliveries, using a coarse pass then a fine pass."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..pose.types import PoseSeq
from ..signal.clean import clean
from . import detect


@dataclass
class ClipDelivery:
    delivery: detect.Delivery
    seq: PoseSeq                 # cleaned, full frame rate, covers the window around the delivery
    window: tuple[int, int]


def process_clip(runner: Callable[..., PoseSeq], n_frames: int, fps: float, hand: str, *,
                 short_clip_s: float = 20.0, coarse_fps: float = 20.0, use_feet: bool = True,
                 back_peak: str = "last") -> list[ClipDelivery]:
    """runner(start, stop, step) must return a raw PoseSeq. Returns one ClipDelivery per delivery found.

    Short clips are analysed at full rate straight away. Long clips get a coarse pass first
    (about coarse_fps rows per second) to find where the arm goes overhead, then only the
    windows around those moments are re-run at full rate.
    """
    if n_frames / fps <= short_clip_s:
        windows = [(0, n_frames)]
    else:
        step = max(1, round(fps / coarse_fps))
        coarse = clean(runner(0, n_frames, step), smooth=False)
        windows = detect.windows_from_candidates(detect.find_release_candidates(coarse, hand), fps, n_frames)
    found: list[ClipDelivery] = []
    for start, stop in windows:
        fine = clean(runner(start, stop, 1))
        for hint in detect.find_release_candidates(fine, hand):
            d = detect.detect_events(fine, hand, hint, use_feet=use_feet, back_peak=back_peak)
            found.append(ClipDelivery(d, fine, (start, stop)))
    return found


def detect_cached(raw: PoseSeq, hand: str, cam: "np.ndarray | None" = None, *, use_feet: bool = True,
                  back_peak: str = "last", overhead: float = 0.8,
                  plant_frac: float = 0.4) -> list[ClipDelivery]:
    """Whole-clip detection from an already computed raw pose (our clips are single deliveries of 0.5 to
    3.5 s, so no coarse pass is needed). cam is the per-frame background shift (ingest.camera.background_shift)
    or None. Returns one ClipDelivery per overhead peak; if the arm never gets above `overhead` torso lengths the
    highest point of the bowling wrist is taken as the release hint and the delivery is flagged."""
    import numpy as np
    seq = clean(raw)
    cam_rows = None if cam is None else cam[seq.frame_numbers.clip(0, len(cam) - 1)]
    hints = detect.find_release_candidates(seq, hand, overhead=overhead, min_gap_s=1.0)
    flags = []
    if not hints:
        h = np.nan_to_num(detect.arm_height(seq, hand), nan=-10.0)
        hints = [int(seq.frame_numbers[int(np.argmax(h))])]
        flags.append(f"arm below {overhead} torso lengths; used its highest point")
    out = []
    for hint in hints:
        d = detect.detect_events(seq, hand, hint, use_feet=use_feet, back_peak=back_peak, cam=cam_rows,
                                 plant_frac=plant_frac)
        d.flags = flags + d.flags
        out.append(ClipDelivery(d, seq, (0, seq.n_frames)))
    return out
