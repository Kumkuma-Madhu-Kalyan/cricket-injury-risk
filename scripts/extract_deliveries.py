"""Find the deliveries in every accepted clip, using one pose model.

    python scripts/extract_deliveries.py mp_heavy
    python scripts/extract_deliveries.py mp_heavy --no-feet --back-peak highest     (other settings)

Needs: accepted clips with bowler_hand (right or left) in data/manifest.csv.
Writes: data/processed/deliveries/<clip>.json and data/processed/pose_clean/<clip>_d<k>.npz
"""
import sys
from pathlib import Path

from bowlrisk.events import batch
from bowlrisk.ingest import manifest, video
from bowlrisk.pose import mediapipe_runner, yolo_runner

args = [a for a in sys.argv[1:] if not a.startswith("--")]
MODEL = args[0] if args else "mp_heavy"
SETTINGS = {"use_feet": "--no-feet" not in sys.argv,
            "back_peak": sys.argv[sys.argv.index("--back-peak") + 1] if "--back-peak" in sys.argv else "last"}
RUNNERS = {
    "mp_heavy": (mediapipe_runner.run, "models/pose_landmarker_heavy.task"),
    "mp_full": (mediapipe_runner.run, "models/pose_landmarker_full.task"),
    "yolov8m": (yolo_runner.run, "yolov8m-pose.pt"),
    "yolov8x": (yolo_runner.run, "yolov8x-pose.pt"),
}
OUT = Path("data/processed")

run_model, weights = RUNNERS[MODEL]
rows = [r for r in manifest.read("data/manifest.csv")
        if r["accepted"] == "yes" and r["bowler_hand"] in ("right", "left")]
print(f"{len(rows)} clips to look at with {MODEL}; settings {SETTINGS}")
for r in rows:
    clip_id = r["clip_id"]
    if (OUT / "deliveries" / f"{clip_id}.json").exists():
        continue                                                  # already done; delete the file to redo
    path = Path("data/interim/clips") / f"{clip_id}.mp4"
    info = video.probe(path)
    n_frames = int(round(info.duration_s * (info.avg_fps or info.fps)))
    runner = lambda start, stop, step, path=path: run_model(     # noqa: E731
        path, weights, model_name=MODEL, start=start, stop=stop, step=step)
    found = batch.extract_clip(runner, n_frames, info.avg_fps or info.fps, r["bowler_hand"], clip_id, OUT,
                               **SETTINGS)
    note = f" (you counted {r['deliveries_n']})" if r["deliveries_n"] else ""
    print(f"{clip_id}: found {len(found)} deliveries{note}; flags: {[f['flags'] for f in found if f['flags']]}")
