"""M3: build data/manifest.csv for the back-view clip set. Run from the repository root.

Clips stay where they are (data/cricket video clips/dataset/<bowler>/delivery_NN.mp4); each row keeps the path.
Bowler type (fast or spin) is from general cricket knowledge, not from the dataset: check it."""
import re
import sys
from pathlib import Path

from bowlrisk.ingest import manifest, video

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT.parent / "data" / "cricket video clips" / "dataset"
URL = "https://www.kaggle.com/datasets/raiyansayeed/cricket-bowling-video-dataset"
SPIN = {"Adil Rasheed", "Ish Sodhi", "Keshav Maharaj", "Mehidy Hasan Miraz", "Moeen Ali", "Mohammad Nabi",
        "Mujeeb Ur Rahman", "Rashid Khan", "Ravichandran Ashwin", "Ravindra Jadeja", "Sakib Al Hasan",
        "Shadab Khan", "Taijul Islam", "Wanindu Hasaranga"}
slug = lambda s: re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")      # noqa: E731

rows = []
for bd in sorted(p for p in CLIPS.iterdir() if p.is_dir()):
    for f in sorted(bd.glob("*.mp4")):
        rel = f.relative_to(ROOT.parent).as_posix()
        rows.append({
            "clip_id": f"{slug(bd.name)}_{f.stem}", "source": "other", "bowler_id": slug(bd.name),
            "url": URL, "uploader": "Raiyan Sayeed (Kaggle)",
            "licence": "not stated on the dataset note; private academic use only, not redistributable",
            "retrieved_on": "2026-10-13", "view": "back", "deliveries_n": "1",
            "camera_static": "", "real_speed": "yes", "bowler_hand": "", "pace": "spin" if bd.name in SPIN else "fast",
            "accepted": "", "reject_reason": "", "notes": "view and real_speed are my own checks on sample frames",
            "path": rel, "bowler_name": bd.name,
            "bowler_type": "spin (out of fast-bowling scope)" if bd.name in SPIN else "fast or fast-medium"})
manifest.write(ROOT / "data" / "manifest.csv", rows)
print(len(rows), "clips,", len({r["bowler_id"] for r in rows}), "bowlers,", sum(r["pace"] == "spin" for r in rows), "spin clips")
