"""Compare detected events with the three frames you labelled per clip in M5.

    python scripts/check_events.py

Tries four settings (feet or ankles only; last or highest back-foot peak) on the saved
windows and prints how far each is from your labels, in frames.
"""
import json
from pathlib import Path

import pandas as pd

from bowlrisk.events import detect, validate
from bowlrisk.pose import labels
from bowlrisk.pose.types import PoseSeq

truth = validate.truth_from_labels(labels.load("data/labels/pose_gt.json"))
saved = {c: json.loads(p.read_text()) for c in truth if (p := Path(f"data/processed/deliveries/{c}.json")).exists()}
print(f"{len(truth)} clips have three labelled frames; {len(saved)} have detected deliveries")

fps, variants = {}, {}
for use_feet in (True, False):
    for back_peak in ("last", "highest"):
        records = []
        for clip, recs in saved.items():
            for r in recs:
                seq = PoseSeq.load(r["pose_file"])
                fps[clip] = seq.fps
                d = detect.detect_events(seq, r["hand"], r["release"], use_feet=use_feet, back_peak=back_peak)
                records.append({"clip_id": clip, "bfc": d.bfc, "ffc": d.ffc, "release": d.release})
        variants[(use_feet, back_peak)] = validate.event_errors(records, truth, fps)

for (use_feet, back_peak), errors in variants.items():
    print(f"\nuse_feet={use_feet}  back_peak={back_peak}")
    print(validate.summarise(errors).round(2).to_string())
best = pd.concat({k: v.groupby("event")["error_frames"].apply(lambda e: e.abs().mean()) for k, v in variants.items()}, axis=1)
print("\nmean absolute error in frames, by setting\n", best.round(2).to_string())
