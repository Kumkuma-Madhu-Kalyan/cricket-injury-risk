"""Zoomed, gridded crops of the chosen frames for hand labelling without a window.
Grid lines every 50 px (full-frame pixel coordinates), bold every 100 px with numbers on all four edges
and inside the picture every 200 px. Output: reports/label_work/crops/<clip>_f<frame>.png
Usage: make_label_crops.py [clip_id frame]   (no arguments = every frame in BOXES)
The crop boxes were chosen by eye from the composites; they only set the zoom, no model output is used."""
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
CLIPS = ROOT / "data" / "interim" / "clips"
OUT = ROOT / "reports" / "label_work" / "crops"
OUT.mkdir(parents=True, exist_ok=True)

BOXES = {
    ("mustafizur_rahman_delivery_06", 18): (60, 600, 460, 1680), ("mustafizur_rahman_delivery_06", 24): (160, 780, 540, 1780),
    ("mustafizur_rahman_delivery_06", 26): (160, 580, 580, 1820),
    ("josh_hazlewood_delivery_03", 12): (290, 300, 650, 1500), ("josh_hazlewood_delivery_03", 17): (280, 520, 680, 1560),
    ("josh_hazlewood_delivery_03", 20): (220, 420, 710, 1600),
    ("sam_curran_delivery_06", 22): (230, 880, 550, 1820), ("sam_curran_delivery_06", 27): (160, 820, 520, 1900),
    ("sam_curran_delivery_06", 30): (140, 950, 570, 1920),
    ("wahab_riaz_delivery_02", 6): (280, 300, 660, 1620), ("wahab_riaz_delivery_02", 12): (100, 580, 580, 1760),
    ("wahab_riaz_delivery_02", 15): (140, 480, 560, 1820),
    ("chris_woakes_delivery_01", 28): (500, 500, 920, 1720), ("chris_woakes_delivery_01", 33): (540, 720, 910, 1860),
    ("chris_woakes_delivery_01", 36): (500, 480, 940, 1880),
    ("dale_steyn_delivery_01", 12): (410, 220, 890, 1760), ("dale_steyn_delivery_01", 17): (440, 600, 960, 1920),
    ("dale_steyn_delivery_01", 19): (370, 320, 900, 1920),
    ("shaheen_afridi_delivery_06", 15): (150, 60, 740, 1540), ("shaheen_afridi_delivery_06", 20): (280, 40, 700, 1640),
    ("shaheen_afridi_delivery_06", 23): (360, 160, 880, 1670),
    ("mohammed_shami_delivery_04", 9): (490, 260, 840, 1560), ("mohammed_shami_delivery_04", 12): (450, 500, 860, 1600),
    ("mohammed_shami_delivery_04", 14): (410, 180, 900, 1600),
    ("dj_bravo_delivery_01", 15): (450, 520, 850, 1540), ("dj_bravo_delivery_01", 20): (440, 370, 880, 1620),
    ("dj_bravo_delivery_01", 23): (480, 580, 840, 1650),
    ("lasith_malinga_delivery_02", 18): (470, 640, 740, 1430), ("lasith_malinga_delivery_02", 23): (420, 440, 740, 1500),
    ("lasith_malinga_delivery_02", 26): (200, 570, 720, 1600),
    ("haris_rauf_delivery_01", 20): (500, 350, 860, 1860), ("haris_rauf_delivery_01", 24): (500, 460, 860, 1920),
    ("haris_rauf_delivery_01", 27): (400, 750, 880, 1920),
    ("james_anderson_delivery_01", 40): (600, 510, 1060, 1780), ("james_anderson_delivery_01", 46): (580, 620, 1080, 1900),
    ("james_anderson_delivery_01", 50): (420, 390, 1060, 1920),
}


def read_frame(path, n):
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, n)
    ok, f = cap.read()
    cap.release()
    return f if ok else None


def crop(clip, n, box, max_h=1500, max_s=1.6):
    f = read_frame(CLIPS / f"{clip}.mp4", n)
    H, W = f.shape[:2]
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    s = min(max_s, max_h / (y1 - y0))
    im = cv2.resize(f[y0:y1, x0:x1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    ov = im.copy()
    for x in range((x0 // 50 + 1) * 50, x1, 50):
        X = int((x - x0) * s)
        big = x % 100 == 0
        cv2.line(ov, (X, 0), (X, im.shape[0]), (0, 255, 255) if big else (255, 255, 0), 2 if big else 1)
    for y in range((y0 // 50 + 1) * 50, y1, 50):
        Y = int((y - y0) * s)
        big = y % 100 == 0
        cv2.line(ov, (0, Y), (im.shape[1], Y), (0, 255, 255) if big else (255, 255, 0), 2 if big else 1)
    im = cv2.addWeighted(ov, 0.55, im, 0.45, 0)
    for x in range((x0 // 100 + 1) * 100, x1, 100):
        X = int((x - x0) * s)
        for Y in (14, im.shape[0] - 6):
            cv2.putText(im, str(x), (X + 2, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
    for y in range((y0 // 100 + 1) * 100, y1, 100):
        Y = int((y - y0) * s)
        cv2.putText(im, str(y), (2, Y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
        cv2.putText(im, str(y), (im.shape[1] - 38, Y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1, cv2.LINE_AA)
    # interior labels at every 200 px crossing
    for x in range((x0 // 200 + 1) * 200, x1, 200):
        for y in range((y0 // 200 + 1) * 200, y1, 200):
            cv2.putText(im, f"{x},{y}", (int((x - x0) * s) + 3, int((y - y0) * s) - 4),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 0, 255), 1, cv2.LINE_AA)
    p = OUT / f"{clip}_f{n}.png"
    cv2.imwrite(str(p), im)
    return p


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        k = (sys.argv[1], int(sys.argv[2]))
        print(crop(*k, BOXES[k]))
    else:
        for k, b in BOXES.items():
            crop(*k, b)
        print(len(BOXES), "crops in", OUT)
