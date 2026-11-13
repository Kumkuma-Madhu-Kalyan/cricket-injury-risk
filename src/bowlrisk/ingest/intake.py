"""Run every manifest clip through probing, checks and normalising."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from .video import check, image_quality, prepare, probe

VIDEO_SUFFIXES = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
MIN_BRIGHTNESS = 40.0     # starting value on a 0-255 scale; check by eye
MIN_SHARPNESS = 30.0      # variance of the Laplacian; depends on resolution; check by eye


def find_raw(raw_dir, clip_id: str) -> Path | None:
    for path in sorted(Path(raw_dir).rglob(f"{clip_id}.*")):
        if path.suffix.lower() in VIDEO_SUFFIXES:
            return path
    return None


def decide(row: dict, errors: list[str]) -> tuple[str, str]:
    """Return (accepted, reason). accepted is 'yes', 'no' or '' (still undecided)."""
    reasons = list(errors)
    if row.get("camera_static") == "no":
        reasons.append("camera moves")
    if row.get("real_speed") == "no":
        reasons.append("not real speed")
    if reasons:
        return "no", "; ".join(reasons)
    manual = ("view", "deliveries_n", "camera_static", "real_speed", "bowler_id")
    if row.get("view") not in ("back", "side", "front") or any(not row.get(k) for k in manual):
        return "", ""
    return "yes", ""


def process(rows: list[dict], raw_dir, out_dir, root=".") -> list[dict]:
    """Rows may carry a `path` (relative to root) to the original file; otherwise the file is searched for in raw_dir."""
    out_dir = Path(out_dir)
    for row in rows:
        cid = row["clip_id"]
        src = Path(root) / row["path"] if row.get("path") else find_raw(raw_dir, cid)
        if src is not None and not Path(src).exists():
            src = None
        if src is None:
            row["accepted"], row["reject_reason"] = "no", "file not found"
            continue
        raw_info = probe(src)
        report = check(raw_info)
        notes = [n for n in (row.get("notes") or "").split("; ")
                 if n and not n.startswith(("warn:", "view and manual"))]
        notes += [f"warn: {w}" for w in report.warnings]
        if report.ok:
            dst = out_dir / f"{cid}.mp4"
            info = probe(dst) if dst.exists() else prepare(src, dst, info=raw_info)
            quality = image_quality(dst)
            if quality["brightness"] < MIN_BRIGHTNESS:
                notes.append(f"warn: dark (brightness {quality['brightness']:.0f})")
            if quality["sharpness"] < MIN_SHARPNESS:
                notes.append(f"warn: possibly blurry (sharpness {quality['sharpness']:.0f})")
        else:
            info = raw_info
        row.update(fps=f"{info.avg_fps or info.fps:.2f}", width=info.width, height=info.height,
                   duration_s=f"{info.duration_s:.1f}")
        row["accepted"], row["reject_reason"] = decide(row, report.errors)
        row["notes"] = "; ".join(notes)
    return rows


def summarise(rows: list[dict]) -> dict:
    accepted = [r for r in rows if r.get("accepted") == "yes"]
    return {
        "total": len(rows),
        "accepted": len(accepted),
        "rejected": sum(r.get("accepted") == "no" for r in rows),
        "undecided": sum(not r.get("accepted") for r in rows),
        "accepted_by_view": dict(Counter(r["view"] for r in accepted)),
        "accepted_bowlers": len({r["bowler_id"] for r in accepted if r.get("bowler_id")}),
    }
