"""Save a picture of what a model found on one frame:

    python scripts/show_pose.py own_001 mp_heavy 120
    python scripts/show_pose.py own_001 mp_heavy 2521 data/processed/pose_clean/own_001_d0.npz

The frame is the frame number in the video file. The optional last argument is a pose file;
without it the bake-off file for that model is used.
"""
import itertools
import sys
from pathlib import Path

import cv2
import numpy as np

from bowlrisk.ingest.video import frames
from bowlrisk.pose.draw import draw_pose
from bowlrisk.pose.types import PoseSeq

clip, model, frame = sys.argv[1], sys.argv[2], int(sys.argv[3])
pose_file = sys.argv[4] if len(sys.argv) > 4 else f"data/processed/pose/{model}/{clip}.npz"
seq = PoseSeq.load(pose_file)
row = int(np.argmin(np.abs(seq.frame_numbers - frame)))
if abs(seq.frame_numbers[row] - frame) > 0:
    print(f"frame {frame} is not in this pose file; using {seq.frame_numbers[row]}")
    frame = int(seq.frame_numbers[row])
_, _, rgb = next(itertools.islice(frames(f"data/interim/clips/{clip}.mp4"), frame, frame + 1))
img = draw_pose(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), seq.xy[row], seq.conf[row], seq.names)
out = Path("reports") / f"pose_{clip}_{model}_{frame}.png"
out.parent.mkdir(exist_ok=True)
cv2.imwrite(str(out), img)
print("saved", out)
