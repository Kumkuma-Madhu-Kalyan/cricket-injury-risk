"""Hand-labelled keypoints used to compare pose models."""
from __future__ import annotations

import json
from pathlib import Path

from .names import EVAL_JOINTS


def load(path) -> list[dict]:
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def add(path, clip_id: str, frame: int, view: str, points: dict[str, tuple[float, float]]) -> None:
    """Add or replace one labelled frame. points maps joint name -> (x, y) in pixels."""
    unknown = set(points) - set(EVAL_JOINTS)
    if unknown:
        raise ValueError(f"unknown joints: {sorted(unknown)}")
    entries = [e for e in load(path) if not (e["clip_id"] == clip_id and e["frame"] == frame)]
    entries.append({"clip_id": clip_id, "frame": int(frame), "view": view,
                    "points": {k: [float(v[0]), float(v[1])] for k, v in points.items()}})
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(entries, indent=1), encoding="utf-8")
