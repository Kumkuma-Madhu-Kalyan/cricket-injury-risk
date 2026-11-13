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
