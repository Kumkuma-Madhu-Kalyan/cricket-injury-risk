"""Skeleton pictures for the bake-off: the chosen model's skeleton (red) and the hand labels (green dots),
cropped around the bowler, for several frames side by side. Output reports/bakeoff_pictures_<name>.png
    python scripts/bakeoff_pictures.py <name> <model> clip:frame clip:frame ...
"""
import itertools
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from make_label_crops import BOXES  # noqa: E402

from bowlrisk.ingest.video import frames  # noqa: E402
from bowlrisk.pose import labels  # noqa: E402
from bowlrisk.pose.draw import draw_pose  # noqa: E402
from bowlrisk.pose.types import PoseSeq  # noqa: E402

name, model = sys.argv[1], sys.argv[2]
gt = labels.load("data/labels/pose_gt.json")
tiles = []
for spec in sys.argv[3:]:
    clip, frame = spec.rsplit(":", 1)
    frame = int(frame)
    seq = PoseSeq.load(f"data/processed/pose/{model}/{clip}.npz")
    _, _, rgb = next(itertools.islice(frames(f"data/interim/clips/{clip}.mp4"), frame, frame + 1))
    img = draw_pose(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), seq.xy[frame], seq.conf[frame], seq.names)
    for e in gt:
        if e["clip_id"] == clip and e["frame"] == frame:
            for j, (x, y) in e["points"].items():
                cv2.circle(img, (int(x), int(y)), 14, (0, 255, 0), 4)
    x0, y0, x1, y1 = BOXES[(clip, frame)]
    crop = img[max(0, y0 - 100):min(img.shape[0], y1 + 100), max(0, x0 - 150):min(img.shape[1], x1 + 150)]
    crop = cv2.resize(crop, (int(crop.shape[1] * 900 / crop.shape[0]), 900))
    cv2.putText(crop, f"{clip[:16]} f{frame} {model}", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
    tiles.append(crop)
w = sum(t.shape[1] for t in tiles)
canvas = np.zeros((900, w, 3), np.uint8)
x = 0
for t in tiles:
    canvas[:, x:x + t.shape[1]] = t
    x += t.shape[1]
out = Path("reports") / f"bakeoff_pictures_{name}.png"
cv2.imwrite(str(out), canvas)
print("saved", out, canvas.shape)
