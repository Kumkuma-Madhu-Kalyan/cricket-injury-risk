"""Helpers for hand-labelling without a window: contact sheets (to choose frames) and gridded frames (to read joint coordinates).
Usage: make_label_sheets.py sheet <clip_id> [step]      -> reports/label_work/<clip>_sheet.png
       make_label_sheets.py frame <clip_id> <frame>     -> reports/label_work/<clip>_f<frame>.png  (100 px grid, full frame)"""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "data" / "interim" / "clips"
OUT = ROOT / "reports" / "label_work"
OUT.mkdir(parents=True, exist_ok=True)


def read_frame(path, n):
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def sheet(clip, step=3, cols=7, scale=0.2):
    path = CLIPS / f"{clip}.mp4"
    cap = cv2.VideoCapture(str(path))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    tiles = []
    for n in range(0, total, step):
        f = read_frame(path, n)
        if f is None:
            continue
        f = cv2.resize(f, None, fx=scale, fy=scale)
        cv2.putText(f, str(n), (6, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        tiles.append(f)
    h, w = tiles[0].shape[:2]
    while len(tiles) % cols:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)]
    cv2.imwrite(str(OUT / f"{clip}_sheet.png"), np.vstack(rows))
    print(clip, "frames:", total)


def gridded(clip, n, crop=None):
    f = read_frame(CLIPS / f"{clip}.mp4", n)
    h, w = f.shape[:2]
    for x in range(0, w, 100):
        cv2.line(f, (x, 0), (x, h), (0, 255, 255) if x % 500 == 0 else (255, 255, 0), 1)
        if x % 200 == 0:
            cv2.putText(f, str(x), (x + 3, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    for y in range(0, h, 100):
        cv2.line(f, (0, y), (w, y), (0, 255, 255) if y % 500 == 0 else (255, 255, 0), 1)
        if y % 200 == 0:
            cv2.putText(f, str(y), (3, y - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
    if crop:
        x0, y0, x1, y1 = crop
        f = f[y0:y1, x0:x1]
    cv2.imwrite(str(OUT / f"{clip}_f{n}.png"), f)


if __name__ == "__main__":
    if sys.argv[1] == "sheet":
        sheet(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3)
    else:
        gridded(sys.argv[2], int(sys.argv[3]), tuple(map(int, sys.argv[4].split(","))) if len(sys.argv) > 4 else None)


def composite(clip, frames, scale=0.5):
    """Three gridded frames side by side (coordinates on the grid are full-frame pixels)."""
    tiles = []
    for n in frames:
        gridded(clip, n)
        im = cv2.imread(str(OUT / f"{clip}_f{n}.png"))
        im = cv2.resize(im, None, fx=scale, fy=scale)
        cv2.putText(im, f"frame {n}", (10, im.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
        tiles.append(im)
    cv2.imwrite(str(OUT / f"{clip}_label.png"), np.hstack(tiles))
