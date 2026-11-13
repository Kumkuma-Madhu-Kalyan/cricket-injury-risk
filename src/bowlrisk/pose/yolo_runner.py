"""Run YOLOv8-Pose over a video and return a PoseSeq."""
from __future__ import annotations

from pathlib import Path
from time import perf_counter

import numpy as np

from ..ingest.video import frames, probe
from .names import COCO_17
from .types import PoseSeq


def pick_person(boxes_xyxy: np.ndarray, kp_xy: np.ndarray, kp_conf: np.ndarray):
    """Choose the person with the largest box (the bowler is the biggest figure).

    boxes_xyxy (N,4), kp_xy (N,17,2), kp_conf (N,17) -> (xy[17,2], conf[17]); NaN if N == 0.
    """
    if len(boxes_xyxy) == 0:
        return np.full((len(COCO_17), 2), np.nan), np.zeros(len(COCO_17))
    areas = (boxes_xyxy[:, 2] - boxes_xyxy[:, 0]) * (boxes_xyxy[:, 3] - boxes_xyxy[:, 1])
    i = int(np.argmax(areas))
    return kp_xy[i].astype(float), kp_conf[i].astype(float)


def run(video_path, weights: str = "yolov8m-pose.pt", *, imgsz: int = 960,
        model_name: str | None = None, start: int = 0, stop: int | None = None,
        step: int = 1) -> PoseSeq:
    import torch
    from ultralytics import YOLO

    device = 0 if torch.cuda.is_available() else "cpu"
    model = YOLO(weights)
    info = probe(video_path)
    xs, cs, idx = [], [], []
    infer_s = 0.0
    for i, _, rgb in frames(video_path, step=step, start=start, stop=stop):
        bgr = np.ascontiguousarray(rgb[..., ::-1])      # ultralytics expects BGR arrays
        t0 = perf_counter()
        result = model.predict(bgr, imgsz=imgsz, device=device, verbose=False)[0]
        infer_s += perf_counter() - t0
        if result.keypoints is None or len(result.boxes) == 0:
            xy, conf = pick_person(np.zeros((0, 4)), np.zeros((0, 17, 2)), np.zeros((0, 17)))
        else:
            kp_conf = (result.keypoints.conf.cpu().numpy() if result.keypoints.conf is not None
                       else np.ones(result.keypoints.xy.shape[:2]))
            xy, conf = pick_person(result.boxes.xyxy.cpu().numpy(),
                                   result.keypoints.xy.cpu().numpy(), kp_conf)
        xs.append(xy); cs.append(conf); idx.append(i)
    n = max(len(xs), 1)
    return PoseSeq(model_name or Path(weights).stem, COCO_17, info.avg_fps or info.fps, info.width, info.height,
                   np.array(xs), np.array(cs), None,
                   {"sec_per_frame": infer_s / n, "clip": Path(video_path).stem,
                    "device": str(device)}, np.array(idx, dtype=int))
