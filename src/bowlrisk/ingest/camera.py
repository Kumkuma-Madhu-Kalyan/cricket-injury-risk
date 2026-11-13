"""Rough camera-movement check: how far the background drifts per frame."""
from __future__ import annotations

import cv2
import numpy as np


def camera_motion_px(path, max_frames: int = 60) -> float:
    """Median per-frame shift (pixels) of background points in the left and right edge strips.

    The bowler is in the middle of a back-view frame, so the edge strips are mostly pitch and outfield.
    Close to 0 for a fixed camera; a pan or a zoom gives a larger value. Returns nan if it cannot be measured."""
    cap = cv2.VideoCapture(str(path))
    prev, shifts = None, []
    n = 0
    while n < max_frames:
        ok, bgr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, (g.shape[1] // 2, g.shape[0] // 2))
        if prev is not None:
            h, w = g.shape
            mask = np.zeros_like(g)
            mask[:, : int(w * 0.2)] = 255
            mask[:, int(w * 0.8):] = 255
            pts = cv2.goodFeaturesToTrack(prev, maxCorners=80, qualityLevel=0.01, minDistance=8, mask=mask)
            if pts is not None and len(pts) >= 8:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None)
                good = st.ravel() == 1
                if good.sum() >= 8:
                    d = (nxt[good] - pts[good]).reshape(-1, 2)
                    shifts.append(float(np.median(np.linalg.norm(d, axis=1))) * 2.0)   # back to full-size pixels
        prev = g
        n += 1
    cap.release()
    return float(np.median(shifts)) if shifts else float("nan")


def background_shift(path, bowler_boxes: np.ndarray | None = None, scale: float = 0.25) -> np.ndarray:
    """Per-frame background displacement (T, 2) in full-size pixels: row t is how far the background moved
    from frame t-1 to frame t (row 0 is zero). Needed on panning footage: a foot planted on the ground still
    moves in the picture by this amount. Features are taken everywhere except inside the bowler's box
    (bowler_boxes (T, 4) = x0, y0, x1, y1 in full-size pixels, NaN allowed); the median flow vector is used.
    Rows with too few features are filled from the previous row."""
    cap = cv2.VideoCapture(str(path))
    prev, out, t = None, [], 0
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        g = cv2.resize(g, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        shift = np.zeros(2)
        if prev is not None:
            mask = np.full(g.shape, 255, np.uint8)
            mask[g < 8] = 0                                  # black bars
            if bowler_boxes is not None and t < len(bowler_boxes) and not np.isnan(bowler_boxes[t]).any():
                x0, y0, x1, y1 = (bowler_boxes[t] * scale).astype(int)
                mask[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = 0
            pts = cv2.goodFeaturesToTrack(prev, maxCorners=200, qualityLevel=0.005, minDistance=6, mask=mask)
            shift = np.array(out[-1]) if out else np.zeros(2)
            if pts is not None and len(pts) >= 8:
                nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None)
                good = st.ravel() == 1
                if good.sum() >= 8:
                    shift = np.median((nxt[good] - pts[good]).reshape(-1, 2), axis=0) / scale
        out.append(tuple(shift))
        prev = g
        t += 1
    cap.release()
    return np.array(out, float)


def bowler_boxes_from_pose(seq, margin: float = 0.25) -> np.ndarray:
    """(T, 4) box around the pose keypoints, padded by margin of its size."""
    boxes = np.full((seq.n_frames, 4), np.nan)
    for t in range(seq.n_frames):
        p = seq.xy[t][~np.isnan(seq.xy[t]).any(axis=1)]
        if len(p) >= 4:
            lo, hi = p.min(axis=0), p.max(axis=0)
            pad = (hi - lo) * margin
            boxes[t] = [lo[0] - pad[0], lo[1] - pad[1], hi[0] + pad[0], hi[1] + pad[1]]
    return boxes
