"""The 3D body views for the Streamlit app.

motion_view: the uploaded video beside a 3D body that repeats the pose found in it (played from the video's own clock).
heat_view:   a still 3D body whose regions are coloured by level.

Everything runs in the browser from files on this computer: the 3D library (app/static/three.module.min.js, MIT licence) and
a copy of the video (app/static/uploads/, deleted after a day and never committed)."""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from pathlib import Path

import streamlit as st

_DIR = Path(__file__).parent
_JS = (_DIR / "body3d.js").read_text(encoding="utf-8")
_CSS = (_DIR / "body3d.css").read_text(encoding="utf-8")
STATIC_DIR = Path("app/static")                  # Streamlit serves this folder at /app/static (needs enableStaticServing)
THREE_FILE = "three.module.min.js"
KEEP_SECONDS = 24 * 3600

_MOTION = st.components.v2.component("bowlrisk_motion3d", html=(_DIR / "body3d_motion.html").read_text(encoding="utf-8"),
                                     css=_CSS, js=_JS)
_HEAT = st.components.v2.component("bowlrisk_heat3d", html=(_DIR / "body3d_heat.html").read_text(encoding="utf-8"),
                                   css=_CSS, js=_JS)


def three_available(static_dir: Path = STATIC_DIR) -> bool:
    return (Path(static_dir) / THREE_FILE).exists()


def publish_video(src, static_dir: Path = STATIC_DIR) -> str:
    """Copy a browser-playable (H.264 mp4) video into the static folder and return the address the page can load it from.
    Copies older than a day are removed, so uploaded videos do not pile up."""
    up = Path(static_dir) / "uploads"
    up.mkdir(parents=True, exist_ok=True)
    now = time.time()
    for f in up.glob("*.mp4"):
        if now - f.stat().st_mtime > KEEP_SECONDS:
            f.unlink(missing_ok=True)
    src = Path(src)
    name = hashlib.sha1(f"{src.resolve()}|{src.stat().st_size}|{src.stat().st_mtime_ns}".encode()).hexdigest()[:12] + ".mp4"
    dst = up / name
    if not dst.exists():
        shutil.copyfile(src, dst)
    return f"/app/static/uploads/{name}"


def regions_payload(regions: dict, region_cfg: dict) -> list[dict]:
    """The regions to colour: id, label, level (None = not assessed) and the joints that define where they sit."""
    return [{"id": rid, "label": cfg.get("label", rid), "level": (regions.get(rid) or {}).get("level"),
             "joints": list(cfg.get("joints") or [])} for rid, cfg in region_cfg.items()]


def _sig(obj) -> str:
    return hashlib.sha1(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def motion_view(motion: dict, video_url: str | None, regions: list[dict], hand: str, *, key: str) -> None:
    data = {"mode": "motion", "motion": motion, "video_url": video_url, "regions": regions, "hand": hand,
            "three_url": f"/app/static/{THREE_FILE}"}
    data["sig"] = _sig(data)
    _MOTION(key=key, data=data, width="stretch", height="content")


def heat_view(regions: list[dict], hand: str, *, key: str) -> None:
    data = {"mode": "heat", "motion": None, "regions": regions, "hand": hand, "three_url": f"/app/static/{THREE_FILE}"}
    data["sig"] = _sig(data)
    _HEAT(key=key, data=data, width="stretch", height="content")
