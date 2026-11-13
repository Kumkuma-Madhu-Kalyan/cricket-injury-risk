"""Click the 8 joints on chosen frames.  Run from the repository root:

    python scripts/label_frames.py own_001 back

Keys while browsing:  d / a = next / previous frame,  w / s = 10 frames forward / back,
l = label this frame,  q = quit.
While labelling: left-click each joint in the order shown,  u = joint not visible,
z = undo,  Esc = cancel this frame.
"""
import itertools
import sys

import cv2

from bowlrisk.ingest.video import frames
from bowlrisk.pose import labels
from bowlrisk.pose.names import EVAL_JOINTS

LABELS = "data/labels/pose_gt.json"
SHOW_H = 900     # the picture is shown at most this tall; clicks are scaled back to full size


def exact_frame(path, index):
    """Decode up to frame `index` exactly the way the pose runners do (sequentially)."""
    for _, _, rgb in itertools.islice(frames(path), index, index + 1):
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    return None


def label_one(path, clip_id, index, view):
    bgr = exact_frame(path, index)
    if bgr is None:
        print("frame not found"); return
    scale = min(1.0, SHOW_H / bgr.shape[0])
    points, state = {}, {"i": 0}

    def draw():
        img = cv2.resize(bgr, None, fx=scale, fy=scale)
        for name, (x, y) in points.items():
            cv2.circle(img, (int(x * scale), int(y * scale)), 5, (0, 255, 0), -1)
            cv2.putText(img, name, (int(x * scale) + 6, int(y * scale)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
        todo = EVAL_JOINTS[state["i"]] if state["i"] < len(EVAL_JOINTS) else "done"
        cv2.putText(img, f"frame {index}  click: {todo}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
        cv2.imshow("label", img)

    def on_mouse(event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN and state["i"] < len(EVAL_JOINTS):
            points[EVAL_JOINTS[state["i"]]] = (x / scale, y / scale)
            state["i"] += 1
            draw()

    draw()
    cv2.setMouseCallback("label", on_mouse)
    while state["i"] < len(EVAL_JOINTS):
        key = cv2.waitKey(30) & 0xFF
        if key == 27:
            return
        if key == ord("u"):
            state["i"] += 1; draw()
        if key == ord("z") and state["i"] > 0:
            state["i"] -= 1; points.pop(EVAL_JOINTS[state["i"]], None); draw()
    missing = [j for j in ("left_shoulder", "right_shoulder", "left_hip", "right_hip") if j not in points]
    if missing:
        print(f"not saved: label all four torso points (missing {missing})"); return
    labels.add(LABELS, clip_id, index, view, points)
    print(f"saved {clip_id} frame {index} with {len(points)} joints")


def main(clip_id, view):
    path = f"data/interim/clips/{clip_id}.mp4"
    cap = cv2.VideoCapture(path)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    index = 0
    while True:
        cap.set(cv2.CAP_PROP_POS_FRAMES, index)
        ok, bgr = cap.read()
        if ok:
            img = cv2.resize(bgr, None, fx=min(1.0, SHOW_H / bgr.shape[0]), fy=min(1.0, SHOW_H / bgr.shape[0]))
            cv2.putText(img, f"{clip_id}  frame {index}/{total - 1}", (10, 25), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            cv2.imshow("label", img)
        key = cv2.waitKey(30) & 0xFF
        if key == ord("q"):
            break
        step = {ord("d"): 1, ord("a"): -1, ord("w"): 10, ord("s"): -10}.get(key, 0)
        index = min(max(index + step, 0), total - 1)
        if key == ord("l"):
            label_one(path, clip_id, index, view)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
