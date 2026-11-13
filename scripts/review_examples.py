"""Pictures for the reviewer: one delivery per overall level (low, moderate, high), skeleton at front-foot contact with the
trunk line, and the numbers behind the level. Output reports/review_M10_examples.png"""
import itertools
import json

import cv2
import numpy as np
import pandas as pd

from bowlrisk.ingest.video import frames
from bowlrisk.pose.draw import draw_pose
from bowlrisk.pose.types import PoseSeq

m = pd.read_csv("data/processed/metrics.csv")
s = pd.read_csv("data/processed/scores.csv")
d = m.merge(s[["clip_id", "overall", "score"]], on="clip_id")
d = d[d.release_ok & d.lat_flex_release_deg.notna() & d.shoulder_rot_2d_deg.notna()]
tiles, picks = [], []
for level in ("low", "moderate", "high"):
    g = d[d.overall == level]
    r = g.iloc[len(g) // 2]
    picks.append(r)
    seq = PoseSeq.load(f"data/processed/pose_clean/{r.clip_id}_d0.npz")
    f = int(r.ffc_frame)
    _, _, rgb = next(itertools.islice(frames(f"data/interim/clips/{r.clip_id}.mp4"), f, f + 1))
    img = draw_pose(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), seq.xy[f], seq.conf[f], seq.names)
    row = int(np.argmin(np.abs(seq.frame_numbers - f)))
    mh = (seq.xy[row, seq.index("left_hip")] + seq.xy[row, seq.index("right_hip")]) / 2
    ms = (seq.xy[row, seq.index("left_shoulder")] + seq.xy[row, seq.index("right_shoulder")]) / 2
    cv2.line(img, tuple(int(v) for v in mh), tuple(int(v) for v in ms), (0, 0, 255), 8)
    cv2.line(img, (int(mh[0]), int(mh[1])), (int(mh[0]), int(mh[1] - 400)), (255, 255, 0), 4)
    pts = seq.xy[row][~np.isnan(seq.xy[row]).any(axis=1)]
    x0, y0 = np.maximum(pts.min(axis=0) - 150, 0).astype(int)
    x1, y1 = (pts.max(axis=0) + 150).astype(int)
    crop = img[y0:min(y1, img.shape[0]), x0:min(x1, img.shape[1])]
    crop = cv2.resize(crop, (int(crop.shape[1] * 850 / crop.shape[0]), 850))
    txt = [f"{r.clip_id[:26]} ({r.hand}-arm)", f"overall {level}, score {int(r.score)}",
           f"lean at FFC {r.lat_flex_ffc_deg:.0f} deg, at release {r.lat_flex_release_deg:.0f} deg",
           f"shoulder rot 2D {r.shoulder_rot_2d_deg:.0f} deg"]
    for i, t in enumerate(txt):
        cv2.putText(crop, t, (6, 28 + 28 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    tiles.append(crop)
w = sum(t.shape[1] for t in tiles)
canvas = np.zeros((850, w, 3), np.uint8)
x = 0
for t in tiles:
    canvas[:, x:x + t.shape[1]] = t
    x += t.shape[1]
cv2.imwrite("reports/review_M10_examples.png", canvas)
print([(p.clip_id, p.overall) for p in picks])
