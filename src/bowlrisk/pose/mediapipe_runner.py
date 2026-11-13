"""Run MediaPipe Pose Landmarker over a video and return a PoseSeq."""
from __future__ import annotations

from pathlib import Path
from time import perf_counter

import numpy as np

from ..ingest.video import frames, probe
from .names import MEDIAPIPE_33
from .types import PoseSeq


def landmarks_to_arrays(result, width: int, height: int):
    """One frame's result -> (xy[33,2] in pixels, conf[33], world[33,3]). NaN if no person."""
    k = len(MEDIAPIPE_33)
    xy = np.full((k, 2), np.nan)
    conf = np.zeros(k)
    world = np.full((k, 3), np.nan)
    if result.pose_landmarks:
        for i, p in enumerate(result.pose_landmarks[0]):
            xy[i] = (p.x * width, p.y * height)
            conf[i] = p.visibility or 0.0
        for i, p in enumerate(result.pose_world_landmarks[0]):
            world[i] = (p.x, p.y, p.z)
    return xy, conf, world


def run(video_path, model_path, *, model_name: str | None = None,
        start: int = 0, stop: int | None = None, step: int = 1) -> PoseSeq:
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    options = vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(model_path)),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    info = probe(video_path)
    xs, cs, ws, idx = [], [], [], []
    last_ts, infer_s = -1, 0.0
    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        for i, t, rgb in frames(video_path, step=step, start=start, stop=stop):
            ts = max(int(round(t * 1000)), last_ts + 1)   # timestamps must increase
            last_ts = ts
            image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            t0 = perf_counter()
            result = landmarker.detect_for_video(image, ts)
            infer_s += perf_counter() - t0
            xy, conf, world = landmarks_to_arrays(result, info.width, info.height)
            xs.append(xy); cs.append(conf); ws.append(world); idx.append(i)
    n = max(len(xs), 1)
    name = model_name or Path(model_path).stem
    return PoseSeq(name, MEDIAPIPE_33, info.avg_fps or info.fps, info.width, info.height,
                   np.array(xs), np.array(cs), np.array(ws),
                   {"sec_per_frame": infer_s / n, "clip": Path(video_path).stem},
                   np.array(idx, dtype=int))
