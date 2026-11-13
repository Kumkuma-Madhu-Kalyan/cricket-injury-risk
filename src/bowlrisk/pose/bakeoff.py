"""Run every candidate model on the labelled clips and score them."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

import pandas as pd

from . import evaluate, labels
from .types import PoseSeq


def run_bakeoff(labels_path, clips_dir, out_dir, runners: dict[str, Callable[[Path], PoseSeq]]):
    """runners maps a model key to a function(video_path) -> PoseSeq.

    Results are cached in out_dir/<model>/<clip>.npz, so a re-run only scores.
    Returns (errors, summary, chosen, reasons).
    """
    entries = labels.load(labels_path)
    clip_ids = sorted({e["clip_id"] for e in entries})
    seqs: dict[tuple[str, str], PoseSeq] = {}
    for model, runner in runners.items():
        for clip_id in clip_ids:
            cache = Path(out_dir) / model / f"{clip_id}.npz"
            if cache.exists():
                seq = PoseSeq.load(cache)
            else:
                seq = runner(Path(clips_dir) / f"{clip_id}.mp4")
                seq.model = model
                seq.save(cache)
            seqs[(model, clip_id)] = seq
    errors = evaluate.errors_table(entries, seqs)
    summary = evaluate.summarise(errors, seqs)
    chosen, reasons = evaluate.decide(summary)
    return errors, summary, chosen, reasons


def breakdown(errors: pd.DataFrame, by: str) -> pd.DataFrame:
    """PCK@0.2 for each model split by 'view' or 'joint'."""
    table = errors.groupby(["model", by]).apply(lambda d: evaluate.pck(d, 0.2), include_groups=False)
    return table.unstack(by).round(2)
