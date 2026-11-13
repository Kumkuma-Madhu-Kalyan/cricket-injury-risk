"""Save the deliveries found in one clip, ready for the metrics step."""
from __future__ import annotations

import json
from pathlib import Path

from .pipeline import process_clip


def extract_clip(runner, n_frames: int, fps: float, hand: str, clip_id: str, out_dir, **kw) -> list[dict]:
    """Run the two-pass search; write cleaned pose windows and a JSON list of events."""
    out = Path(out_dir)
    records = []
    for k, cd in enumerate(process_clip(runner, n_frames, fps, hand, **kw)):
        pose_file = out / "pose_clean" / f"{clip_id}_d{k}.npz"
        cd.seq.save(pose_file)
        records.append({"clip_id": clip_id, "delivery": k, "hand": hand, "bfc": cd.delivery.bfc,
                        "ffc": cd.delivery.ffc, "release": cd.delivery.release, "flags": cd.delivery.flags,
                        "window": list(cd.window), "pose_file": str(pose_file)})
    path = out / "deliveries" / f"{clip_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=1), encoding="utf-8")
    return records


def extract_clip_cached(raw, hand: str, clip_id: str, out_dir, cam=None, **kw) -> list[dict]:
    """Same output as extract_clip, for a short clip whose raw pose is already computed (M7 path: one whole-clip pass,
    optional camera compensation)."""
    from .pipeline import detect_cached
    out = Path(out_dir)
    records = []
    for k, cd in enumerate(detect_cached(raw, hand, cam, **kw)):
        pose_file = out / "pose_clean" / f"{clip_id}_d{k}.npz"
        cd.seq.save(pose_file)
        records.append({"clip_id": clip_id, "delivery": k, "hand": hand, "bfc": cd.delivery.bfc, "ffc": cd.delivery.ffc,
                        "release": cd.delivery.release, "flags": cd.delivery.flags, "window": list(cd.window),
                        "pose_file": str(pose_file)})
    path = out / "deliveries" / f"{clip_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=1), encoding="utf-8")
    return records
