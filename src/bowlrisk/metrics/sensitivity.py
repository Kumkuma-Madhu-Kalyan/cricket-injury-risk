"""How much do the metrics move if the event frames are a little off?"""
from __future__ import annotations

import pandas as pd

from ..events.detect import Delivery
from ..pose.types import PoseSeq
from .compute import ALL_METRICS, compute

TIMING = ("bfc_to_ffc_ms", "ffc_to_release_ms")


def shifted_metrics(seq: PoseSeq, d: Delivery, view: str, hand: str, shifts=(-2, -1, 0, 1, 2)) -> pd.DataFrame:
    """Recompute the metrics with every event moved by the same number of frames."""
    rows = []
    for k in shifts:
        moved = Delivery(release=d.release + k, ffc=None if d.ffc is None else d.ffc + k,
                         bfc=None if d.bfc is None else d.bfc + k)
        rows.append({"shift": k, **compute(seq, moved, view, hand).values})
    return pd.DataFrame(rows).set_index("shift")


def timing_uncertainty(seq: PoseSeq, d: Delivery, view: str, hand: str, frames: int = 2) -> dict[str, float]:
    """Largest minus smallest value of each metric when events move by up to +/- `frames`.

    Angles and strides: all events move together. Timing metrics (a difference between two
    events): each event may be off by +/- `frames` on its own, so the spread is 4 x frames.
    """
    table = shifted_metrics(seq, d, view, hand, tuple(range(-frames, frames + 1)))
    out = {m: float(table[m].max() - table[m].min()) for m in ALL_METRICS}
    for m in TIMING:
        out[m] = 4 * frames * 1000.0 / seq.fps
    return out
