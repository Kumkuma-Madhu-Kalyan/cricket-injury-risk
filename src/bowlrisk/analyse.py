"""One clip in, one assessment out. The app calls this; so can a script or a test."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .events import batch
from .metrics import table
from .risk import batch as rbatch
from .risk import drift
from .risk.score import MetricSpec, assess

MIN_DELIVERIES = 3          # my choice: fewer deliveries than this and the clip-level median is not a pattern


def analyse_clip(runner, n_frames: int, fps: float, view: str, hand: str, *, specs: dict[str, MetricSpec], regions: dict,
                 out_dir, clip_id: str = "upload", bowler_id: str = "user", dataset: pd.DataFrame | None = None,
                 cam_fn=None, short_clip_s: float = 20.0, **extract_kw) -> dict:
    """runner(start, stop, step) -> PoseSeq. Returns the table of deliveries, the clip-level assessment and the drift table.

    dataset: other deliveries (e.g. your metrics.csv) used as the reference for percentile levels."""
    if n_frames / fps <= short_clip_s:
        # short clip (all of ours): one whole-clip pass, foot speed measured against the ground when cam_fn is given
        raw = runner(0, n_frames, 1)
        cam = cam_fn(raw) if cam_fn is not None else None
        records = batch.extract_clip_cached(raw, hand, clip_id, out_dir, cam)
    else:                                       # long clip: coarse pass, then windows (no camera compensation)
        records = batch.extract_clip(runner, n_frames, fps, hand, clip_id, out_dir, **extract_kw)
    if not records:
        return {"ok": False, "reason": "no deliveries found: the bowling arm never went overhead in this clip",
                "deliveries": pd.DataFrame(), "assessment": None, "per_delivery": pd.DataFrame(), "drift": pd.DataFrame(),
                "flags": [], "view": view, "hand": hand, "fps": fps}
    df = table.build_table(records, {clip_id: {"view": view, "bowler_id": bowler_id}}, with_load=True)
    ref = pd.concat([dataset, df], ignore_index=True) if dataset is not None and len(dataset) else df
    per_delivery = rbatch.score_table(df.assign(bowler_id=bowler_id), specs, regions)
    # clip-level assessment: the median of each metric, with the reference built from the dataset plus this clip
    med = {k: (float(df[k].median()) if df[k].notna().sum() >= min(MIN_DELIVERIES, len(df)) else float("nan")) for k in specs if k in df}
    assessment = assess(med, specs, regions, rbatch.build_references(ref, specs, bowler_id), fps=float(df["fps"].min()),
                        n_deliveries=len(df))
    dr = drift.drift_table(df, specs)
    flags = sorted({f for s in df["flags"] for f in str(s).split("; ") if f})
    motion = _motion(records, n_frames, fps, hand, flags)
    return {"ok": True, "reason": "", "deliveries": df, "assessment": assessment, "per_delivery": per_delivery, "drift": dr,
            "flags": flags, "view": view, "hand": hand, "fps": fps, "n_deliveries": int(len(df)), "motion": motion,
            "metrics_median": {k: (None if not np.isfinite(v) else v) for k, v in med.items()}}


def _motion(records: list[dict], n_frames: int, fps: float, hand: str, flags: list[str]) -> dict | None:
    """The 3D playback data (app/motion.py) from the cleaned pose windows saved for each delivery. It never stops the analysis:
    if it fails, the app just has no 3D playback and the reason is added to the warnings."""
    try:
        from .app import motion
        from .pose.types import PoseSeq
        windows, seen = [], set()
        for r in records:
            if tuple(r["window"]) not in seen:
                seen.add(tuple(r["window"]))
                windows.append(PoseSeq.load(r["pose_file"]))
        return motion.build_motion(windows, n_frames, fps, records, hand)
    except Exception as e:                                  # noqa: BLE001
        flags.append(f"3D playback not available: {e}")
        return None


def analyse_video(path, view: str, hand: str, *, pose_model: str, model_name: str, specs, regions, out_dir, clip_id="upload",
                  bowler_id="user", dataset=None, max_minutes: float = 10.0) -> dict:
    """Normalise the video, run pose on it, and analyse. Needs ffmpeg and the pose model file."""
    from .ingest import video
    from .pose import mediapipe_runner
    info = video.probe(path)
    if info.duration_s > max_minutes * 60:
        raise ValueError(f"video is {info.duration_s / 60:.1f} minutes; the limit is {max_minutes:g}")
    norm = Path(out_dir) / "normalised" / f"{clip_id}.mp4"
    info = video.prepare(path, norm)        # copies an upright constant-rate H.264 clip unchanged, as the batch path does (D3)
    fps = info.avg_fps or info.fps
    n_frames = int(round(info.duration_s * fps))
    runner = lambda start, stop, step: mediapipe_runner.run(norm, pose_model, model_name=model_name,       # noqa: E731
                                                            start=start, stop=stop, step=step)
    from .ingest.camera import background_shift, bowler_boxes_from_pose
    cam_fn = lambda raw: background_shift(norm, bowler_boxes_from_pose(raw))                            # noqa: E731
    res = analyse_clip(runner, n_frames, fps, view, hand, specs=specs, regions=regions, out_dir=out_dir, clip_id=clip_id,
                       bowler_id=bowler_id, dataset=dataset, cam_fn=cam_fn)
    res["video_path"] = str(norm)           # the clip the pose was found in (upright H.264), shown beside the 3D body
    return res
