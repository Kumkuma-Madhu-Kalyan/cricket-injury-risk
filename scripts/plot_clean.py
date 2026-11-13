"""See what cleaning does to one joint, and how much data was missing.

    python scripts/plot_clean.py mp_heavy own_001 left_ankle y

Saves reports/clean_<clip>_<joint>.png with the raw track and three cutoffs.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from bowlrisk.pose.types import PoseSeq
from bowlrisk.signal import clean

model, clip, joint = sys.argv[1], sys.argv[2], sys.argv[3]
axis = {"x": 0, "y": 1}[sys.argv[4] if len(sys.argv) > 4 else "y"]
seq = PoseSeq.load(f"data/processed/pose/{model}/{clip}.npz")
k = seq.index(joint)

fig, ax = plt.subplots(figsize=(11, 4))
ax.plot(seq.times, seq.xy[:, k, axis], color="0.7", lw=1, label="raw")
for cutoff, color in ((6, "tab:blue"), (10, "tab:green"), (14, "tab:red")):
    c = clean.clean(seq, cutoff_hz=cutoff)
    ax.plot(c.times, c.xy[:, k, axis], color=color, lw=1.2, label=f"{cutoff} Hz")
ax.set_xlabel("seconds"); ax.set_ylabel(f"{joint} {'xy'[axis]} (pixels)"); ax.legend()
out = Path("reports") / f"clean_{clip}_{joint}.png"
out.parent.mkdir(exist_ok=True)
fig.savefig(out, dpi=110, bbox_inches="tight")
print("saved", out)

c = clean.clean(seq)
print(f"\nfs = {seq.eff_fps:.0f} Hz, default cutoff {c.meta['clean']['cutoff_hz']:.1f} Hz")
print(f"share of keypoints under the confidence limit: {c.meta['clean']['share_masked']:.1%}")
print(f"share still missing after filling short gaps:  {c.meta['clean']['share_still_missing']:.1%}")
print("\nshare of frames below the confidence limit, per joint")
for name in ("left_shoulder", "right_shoulder", "left_hip", "right_hip", "left_knee", "right_knee",
             "left_ankle", "right_ankle", "left_wrist", "right_wrist"):
    print(f"  {name:15s} {np.mean(seq.conf[:, seq.index(name)] < 0.5):.1%}")
