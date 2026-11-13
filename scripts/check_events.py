"""Compare detected events with the three event frames chosen by eye per clip in M5 (reports/label_work/chosen_frames.json:
back-foot contact, front-foot contact, release; each +/- 2 frames). Tries 8 settings on the 12 clips:
camera compensation (yes/no) x foot point (heel/toe average or ankle) x back-foot peak (last or highest).
Writes reports/event_errors.csv (one row per setting, clip, event) and reports/event_settings.csv (summary)."""
import json
import sys

import numpy as np
import pandas as pd

from bowlrisk.events import pipeline
from bowlrisk.ingest import manifest
from bowlrisk.pose.types import PoseSeq

truth = json.load(open("reports/label_work/chosen_frames.json"))
hand = {r["clip_id"]: r["bowler_hand"] for r in manifest.read("data/manifest.csv")}
rows = []
for comp in (True, False):
    for use_feet in (True, False):
        for back_peak in ("last", "highest"):
            for clip, (bfc, ffc, rel) in truth.items():
                raw = PoseSeq.load(f"data/processed/pose/mp_full/{clip}.npz")
                cam = np.load(f"data/processed/camera/{clip}.npy") if comp else None
                found = pipeline.detect_cached(raw, hand[clip], cam, use_feet=use_feet, back_peak=back_peak)
                best = min(found, key=lambda c: abs(c.delivery.release - rel))
                d = best.delivery
                for ev, true, got in (("bfc", bfc, d.bfc), ("ffc", ffc, d.ffc), ("release", rel, d.release)):
                    rows.append({"camera_comp": comp, "use_feet": use_feet, "back_peak": back_peak, "clip_id": clip,
                                 "event": ev, "true": true, "found": got,
                                 "error_frames": np.nan if got is None else got - true})
df = pd.DataFrame(rows)
df.to_csv("reports/event_errors.csv", index=False)


def summ(g):
    e = g["error_frames"]
    return pd.Series({"n": len(e), "found": int(e.notna().sum()), "bias": e.mean(), "mean_abs": e.abs().mean(),
                      "within1": (e.abs() <= 1).sum() / len(e), "within2": (e.abs() <= 2).sum() / len(e)})


s = df.groupby(["camera_comp", "use_feet", "back_peak", "event"]).apply(summ, include_groups=False).round(2)
s.to_csv("reports/event_settings.csv")
pd.set_option("display.width", 200)
print(s.to_string())
