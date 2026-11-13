"""M4: probe, check, normalise and screen every clip in the manifest. Run from the repository root.

Resumable: clips already done are skipped, so a run that is stopped (or hits --budget seconds) can be repeated.
Screening: spin bowlers are outside the fast-bowling scope and are rejected. A camera that pans or zooms
(background shift above CAMERA_PAN_PX pixels per frame) is flagged in the notes but NOT rejected.
History: I first set 5 px per frame as a reject rule before looking at the numbers. On the real clips the median
was 17 px per frame (broadcast cameras follow the bowler), so that rule would have kept 26 of 259 clips. 2D joint
angles do not change when the camera pans, so the rule was changed to a flag. See DECISIONS.md."""
import argparse
import json
import sys
import time
from pathlib import Path

from bowlrisk.ingest import camera, intake, manifest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST, OUT = ROOT / "data" / "manifest.csv", ROOT / "data" / "interim" / "clips"
CAMERA_PAN_PX = 5.0

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=str(ROOT.parent), help="folder the manifest paths are relative to")
ap.add_argument("--budget", type=float, default=1e9, help="stop after this many seconds (re-run to continue)")
args = ap.parse_args()
t0 = time.time()
rows = manifest.read(MANIFEST)
done = left = 0
for row in rows:
    if row.get("camera_motion_px") and row.get("accepted") in ("yes", "no"):
        done += 1
        continue
    if time.time() - t0 > args.budget:
        left += 1
        continue
    intake.process([row], ROOT / "data" / "raw", OUT, root=args.root)
    dst = OUT / f"{row['clip_id']}.mp4"
    if dst.exists():
        motion = camera.camera_motion_px(dst)
        row["camera_motion_px"] = f"{motion:.2f}"
        row["camera_static"] = "no" if motion > CAMERA_PAN_PX else "yes"
    else:
        row["camera_motion_px"] = "n/a"
    done += 1
    manifest.write(MANIFEST, rows)
def final_decision(row):
    reasons = [r for r in (row.get("reject_reason") or "").split("; ")
               if r and r not in ("camera moves", "spin bowler (out of fast-bowling scope)")]
    if row.get("pace") == "spin":
        reasons.append("spin bowler (out of fast-bowling scope)")
    notes = [n for n in (row.get("notes") or "").split("; ") if n and not n.startswith("warn: camera pans")]
    if row.get("camera_static") == "no":
        notes.append(f"warn: camera pans or zooms ({row.get('camera_motion_px')} px per frame)")
    row["notes"] = "; ".join(notes)
    row["accepted"], row["reject_reason"] = ("no", "; ".join(reasons)) if reasons else ("yes", "")


for row in rows:
    if row.get("camera_motion_px"):
        final_decision(row)
manifest.write(MANIFEST, rows)
print(f"done {done}, left {left}")
if not left:
    print(json.dumps(intake.summarise(rows), indent=2))
    problems = manifest.validate(rows)
    print("\n".join(problems) if problems else "manifest valid")
