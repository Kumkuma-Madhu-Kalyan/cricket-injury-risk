"""Clip manifest: one row per clip, with provenance and licence."""
from __future__ import annotations

import csv
import json
from pathlib import Path

COLUMNS = [
    "clip_id", "source", "bowler_id", "url", "uploader", "licence", "retrieved_on",
    "view", "fps", "width", "height", "duration_s", "deliveries_n",
    "camera_static", "real_speed", "bowler_hand", "pace",
    "accepted", "reject_reason", "notes",
    "path", "bowler_name", "bowler_type", "camera_motion_px",
]
SOURCES = {"own", "yt", "ucf101", "other"}
VIEWS = {"back", "side", "front", "other"}


def read(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, rows: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({c: row.get(c, "") for c in COLUMNS})


def validate(rows: list[dict]) -> list[str]:
    """Return a list of problems; an empty list means the manifest is usable."""
    problems, seen = [], set()
    for n, row in enumerate(rows, start=2):  # line 1 is the header
        cid = (row.get("clip_id") or "").strip()
        if not cid:
            problems.append(f"line {n}: clip_id is empty")
        elif cid in seen:
            problems.append(f"line {n}: duplicate clip_id {cid}")
        seen.add(cid)
        if row.get("source") not in SOURCES:
            problems.append(f"line {n} ({cid}): source must be one of {sorted(SOURCES)}")
        if row.get("view") not in VIEWS:
            problems.append(f"line {n} ({cid}): view must be one of {sorted(VIEWS)}")
        if row.get("source") == "yt" and not (row.get("url") and row.get("licence")):
            problems.append(f"line {n} ({cid}): a YouTube clip needs url and licence")
        if row.get("accepted") == "no" and not row.get("reject_reason"):
            problems.append(f"line {n} ({cid}): a rejected clip needs a reject_reason")
    return problems


def rows_from_ytdlp(info_dir, existing_ids: set[str], retrieved_on: str) -> list[dict]:
    """Build manifest rows from the .info.json files that yt-dlp wrote next to each download."""
    new = []
    for path in sorted(Path(info_dir).glob("*.info.json")):
        info = json.loads(path.read_text(encoding="utf-8"))
        clip_id = info["id"]
        if clip_id in existing_ids:
            continue
        new.append({
            "clip_id": clip_id, "source": "yt", "bowler_id": "",
            "url": info.get("webpage_url", ""), "uploader": info.get("uploader") or "",
            "licence": info.get("license") or "", "retrieved_on": retrieved_on,
            "view": "other",   # you set this by watching the clip
            "notes": "view and manual columns not yet filled",
        })
    return new
