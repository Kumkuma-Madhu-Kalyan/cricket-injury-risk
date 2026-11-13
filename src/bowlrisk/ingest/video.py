"""Video intake: probe, quality checks, normalising, frame reading."""
from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import cv2
import numpy as np

COMMON_FPS = (24, 25, 30, 50, 60, 100, 120, 240)


@dataclass(frozen=True)
class VideoInfo:
    path: str
    width: int          # after applying rotation
    height: int         # after applying rotation
    fps: float          # nominal (r_frame_rate)
    avg_fps: float      # measured average
    duration_s: float
    codec: str
    rotation: int
    is_vfr: bool        # variable frame rate


@dataclass
class QualityReport:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _frac(text: str) -> float:
    try:
        value = Fraction(text)
    except (ValueError, ZeroDivisionError):
        return 0.0
    return float(value)


def probe(path) -> VideoInfo:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-print_format", "json", "-show_streams", "-show_format", str(path)])
    data = json.loads(out)
    stream = data["streams"][0]
    rotation = 0
    for side in stream.get("side_data_list", []):
        if "rotation" in side:
            rotation = int(round(float(side["rotation"]))) % 360
    if "rotate" in stream.get("tags", {}):
        rotation = int(stream["tags"]["rotate"]) % 360
    width, height = int(stream["width"]), int(stream["height"])
    if rotation in (90, 270):
        width, height = height, width
    fps = _frac(stream.get("r_frame_rate", "0/1"))
    avg = _frac(stream.get("avg_frame_rate", "0/1"))
    duration = float(stream.get("duration") or data["format"].get("duration") or 0)
    is_vfr = fps > 0 and abs(fps - avg) / fps > 0.01
    return VideoInfo(str(path), width, height, fps, avg, duration,
                     stream.get("codec_name", "?"), rotation, is_vfr)


def check(info: VideoInfo, *, max_duration_s: float = 600.0, min_short_side: int = 720,
          min_fps: float = 30.0, good_fps: float = 50.0,
          good_short_side: int = 1080, min_duration_s: float = 0.5) -> QualityReport:
    report = QualityReport()
    fps = info.avg_fps or info.fps
    short_side = min(info.width, info.height)
    if short_side < min_short_side:
        report.errors.append(f"resolution too low: short side {short_side}px < {min_short_side}px")
    elif short_side < good_short_side:
        report.warnings.append(f"resolution below 1080p (short side {short_side}px)")
    if fps < min_fps:
        report.errors.append(f"frame rate too low: {fps:.1f} < {min_fps:.0f} FPS")
    elif fps < good_fps:
        report.warnings.append(f"low reliability: {fps:.1f} FPS < {good_fps:.0f} for timing and force metrics")
    if info.duration_s > max_duration_s:
        report.errors.append(f"too long: {info.duration_s:.0f}s > {max_duration_s:.0f}s")
    if info.duration_s < min_duration_s:
        report.errors.append(f"shorter than {min_duration_s:g} second")
    if info.is_vfr:
        report.warnings.append("variable frame rate; normalise before analysis")
    return report


def snap_fps(fps: float) -> float:
    for common in COMMON_FPS:
        if abs(fps - common) / common < 0.02:
            return float(common)
    return round(fps, 3)


_FPS_MODE_OK: list[bool] = []


def _ffmpeg_has_fps_mode() -> bool:
    if not _FPS_MODE_OK:
        out = subprocess.run(["ffmpeg", "-hide_banner", "-h", "full"], capture_output=True, text=True).stdout
        _FPS_MODE_OK.append("-fps_mode" in out)
    return _FPS_MODE_OK[0]


def normalise(src, dst, *, crf: int = 18) -> VideoInfo:
    """Re-encode to constant-frame-rate H.264 MP4 without audio."""
    info = probe(src)
    target = snap_fps(info.avg_fps or info.fps)
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    # -fps_mode needs ffmpeg 5.1+; older versions use -vsync, which does the same
    sync = ["-fps_mode", "cfr"] if _ffmpeg_has_fps_mode() else ["-vsync", "cfr"]
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-an", *sync, "-r", f"{target:g}",
                           "-c:v", "libx264", "-crf", str(crf), "-preset", "medium", "-pix_fmt", "yuv420p", str(dst)])
    return probe(dst)


def prepare(src, dst, *, crf: int = 18, info: VideoInfo | None = None) -> VideoInfo:
    """Put a clip in data/interim/clips. A clip that is already constant-rate, upright H.264 is copied unchanged
    (re-encoding it would only cost time and a little quality); anything else is normalised."""
    info = info or probe(src)
    if info.codec == "h264" and not info.is_vfr and info.rotation == 0:
        Path(dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return VideoInfo(str(dst), info.width, info.height, info.fps, info.avg_fps, info.duration_s,
                         info.codec, info.rotation, info.is_vfr)
    return normalise(src, dst, crf=crf)


def frames(path, step: int = 1, start: int = 0, stop: int | None = None):
    """Yield (frame_index, time_s, rgb_frame) for frames start <= i < stop, every `step`-th.

    The index is always the frame number in the file, so it stays comparable between a coarse
    pass (step=6) and a fine pass. Time is index / fps (constant frame rate).
    """
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS)
    index = 0
    try:
        while stop is None or index < stop:
            if index < start or (index - start) % step:
                if not cap.grab():          # skip without decoding to a picture
                    break
            else:
                ok, bgr = cap.read()
                if not ok:
                    break
                yield index, index / fps, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            index += 1
    finally:
        cap.release()


def image_quality(path, samples: int = 8) -> dict:
    """Mean brightness (0-255) and sharpness (variance of Laplacian) on sampled frames."""
    cap = cv2.VideoCapture(str(path))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    picks = np.linspace(0, max(n - 1, 0), num=min(samples, max(n, 1)), dtype=int)
    bright, sharp = [], []
    for i in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, bgr = cap.read()
        if not ok:
            continue
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        bright.append(float(gray.mean()))
        sharp.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
    cap.release()
    return {"brightness": float(np.mean(bright)) if bright else 0.0,
            "sharpness": float(np.mean(sharp)) if sharp else 0.0}
