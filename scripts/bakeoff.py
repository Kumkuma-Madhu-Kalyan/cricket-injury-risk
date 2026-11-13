"""Score the candidate pose models on your hand labels.  Run from the repository root."""
import functools
from pathlib import Path

from bowlrisk.pose import bakeoff, mediapipe_runner, yolo_runner

LABELS = "data/labels/pose_gt.json"
CLIPS = "data/interim/clips"
OUT = "data/processed/pose"
MODELS = Path("models")

RUNNERS = {
    "mp_heavy": functools.partial(mediapipe_runner.run, model_path=MODELS / "pose_landmarker_heavy.task"),
    "mp_full": functools.partial(mediapipe_runner.run, model_path=MODELS / "pose_landmarker_full.task"),
    "yolov8m": functools.partial(yolo_runner.run, weights="yolov8m-pose.pt"),
    "yolov8x": functools.partial(yolo_runner.run, weights="yolov8x-pose.pt"),
}

errors, summary, chosen, reasons = bakeoff.run_bakeoff(LABELS, CLIPS, OUT, RUNNERS)
Path("reports").mkdir(exist_ok=True)
errors.to_csv("reports/bakeoff_errors.csv", index=False)
summary.to_csv("reports/bakeoff_summary.csv")
print(summary.round(3).to_string())
print("\nPCK@0.2 by view\n", bakeoff.breakdown(errors, "view").to_string())
print("\nPCK@0.2 by joint\n", bakeoff.breakdown(errors, "joint").to_string())
print("\nDecision:", chosen)
print("\n".join(f"  - {r}" for r in reasons))
