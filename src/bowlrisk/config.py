"""Settings in one place. Put a config.yaml next to the app to change any of them."""
from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml


@dataclass
class Config:
    pose_model: str = "models/pose_landmarker_heavy.task"
    pose_model_name: str = "mp_heavy"
    thresholds: str = "evidence/thresholds.yaml"
    regions: str = "evidence/regions.yaml"
    sources: str = "evidence/sources.csv"
    kb_dir: str = "evidence/kb"
    exercise_library: str = "evidence/exercise_library.yaml"
    chroma_dir: str = "data/processed/chroma"
    db_path: str = "data/app.sqlite"
    dataset_metrics: str = "data/processed/metrics.csv"
    llm_model: str = "llama3.1:8b"
    embed_model: str = "nomic-embed-text"
    max_upload_minutes: float = 10.0


def load_config(path="config.yaml") -> Config:
    p = Path(path)
    raw = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {}
    known = {f.name for f in fields(Config)}
    unknown = set(raw or {}) - known
    if unknown:
        raise ValueError(f"unknown setting(s) in {path}: {', '.join(sorted(unknown))}")
    return Config(**(raw or {}))
