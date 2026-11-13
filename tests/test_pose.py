from types import SimpleNamespace

import numpy as np
import pytest

from bowlrisk.pose import evaluate, labels
from bowlrisk.pose.mediapipe_runner import landmarks_to_arrays
from bowlrisk.pose.names import COCO_17, EVAL_JOINTS, MEDIAPIPE_33
from bowlrisk.pose.types import PoseSeq
from bowlrisk.pose.yolo_runner import pick_person

GT = {"left_shoulder": (110, 100), "right_shoulder": (90, 100), "left_hip": (108, 200),
      "right_hip": (92, 200), "left_knee": (110, 280), "right_knee": (90, 280),
      "left_ankle": (112, 360), "right_ankle": (88, 360)}      # torso length 100


def make_seq(model, names, offset, drop_frame=None, n=3):
    xy = np.full((n, len(names), 2), np.nan)
    for t in range(n):
        if t == drop_frame:
            continue
        for j, p in GT.items():
            xy[t, names.index(j)] = np.array(p) + offset
    return PoseSeq(model, names, 60.0, 640, 480, xy, np.ones((n, len(names))), None,
                   {"sec_per_frame": 0.05})


def test_name_lists():
    assert len(MEDIAPIPE_33) == 33 and len(COCO_17) == 17
    assert all(j in MEDIAPIPE_33 and j in COCO_17 for j in EVAL_JOINTS)
    assert MEDIAPIPE_33.index("left_hip") == 23 and MEDIAPIPE_33.index("right_ankle") == 28


def test_poseseq_roundtrip(tmp_path):
    seq = make_seq("m", MEDIAPIPE_33, 0.0)
    seq.world = np.zeros((3, 33, 3))
    seq.save(tmp_path / "a.npz")
    back = PoseSeq.load(tmp_path / "a.npz")
    assert back.model == "m" and back.names == MEDIAPIPE_33 and back.fps == 60.0
    assert back.world.shape == (3, 33, 3) and back.has_feet
    assert np.allclose(back.xy, seq.xy, equal_nan=True)
    seq.world = None
    seq.save(tmp_path / "b.npz")
    assert PoseSeq.load(tmp_path / "b.npz").world is None


def test_detected_flag():
    seq = make_seq("m", COCO_17, 0.0, drop_frame=1)
    assert seq.detected.tolist() == [True, False, True]


def test_mediapipe_parsing_and_empty_result():
    lm = [SimpleNamespace(x=0.5, y=0.25, z=0.0, visibility=0.9) for _ in range(33)]
    wl = [SimpleNamespace(x=0.1, y=0.2, z=0.3) for _ in range(33)]
    xy, conf, world = landmarks_to_arrays(SimpleNamespace(pose_landmarks=[lm], pose_world_landmarks=[wl]), 200, 100)
    assert np.allclose(xy[0], (100, 25)) and conf[5] == 0.9 and np.allclose(world[3], (0.1, 0.2, 0.3))
    xy, conf, world = landmarks_to_arrays(SimpleNamespace(pose_landmarks=[], pose_world_landmarks=[]), 200, 100)
    assert np.isnan(xy).all() and conf.sum() == 0


def test_pick_person_takes_largest_box():
    boxes = np.array([[0, 0, 10, 10], [0, 0, 100, 200]], float)
    kp = np.stack([np.full((17, 2), 1.0), np.full((17, 2), 2.0)])
    conf = np.stack([np.full(17, 0.1), np.full(17, 0.8)])
    xy, c = pick_person(boxes, kp, conf)
    assert xy[0, 0] == 2.0 and c[0] == 0.8
    xy, c = pick_person(np.zeros((0, 4)), np.zeros((0, 17, 2)), np.zeros((0, 17)))
    assert np.isnan(xy).all()


def test_torso_length():
    assert evaluate.torso_length(GT) == pytest.approx(100.0)
    assert evaluate.torso_length({"left_knee": (0, 0)}) is None


def test_pck_counts_misses_as_wrong():
    labs = [{"clip_id": "c", "frame": f, "view": "back", "points": GT} for f in (0, 1, 2)]
    good = make_seq("good", COCO_17, 5.0)                 # 5 px off in x and y = 7.1 px, torso 100 -> 0.07
    meh = make_seq("meh", MEDIAPIPE_33, 12.0, drop_frame=2)   # 17 px = 0.17 off, one frame missed
    seqs = {("good", "c"): good, ("meh", "c"): meh}
    err = evaluate.errors_table(labs, seqs)
    assert len(err) == 2 * 3 * 8
    s = evaluate.summarise(err, seqs)
    assert s.loc["good", "pck10"] == pytest.approx(1.0) and s.loc["good", "detect_rate"] == 1.0
    assert s.loc["meh", "pck10"] == 0.0
    assert s.loc["meh", "pck20"] == pytest.approx(2 / 3)
    assert s.loc["meh", "detect_rate"] == pytest.approx(2 / 3)
    assert bool(s.loc["meh", "has_feet"]) and not bool(s.loc["good", "has_feet"])


def test_decide_rule():
    import pandas as pd
    def table(rows):
        return pd.DataFrame(rows, columns=["model", "detect_rate", "pck20", "sec_per_frame", "has_feet"]).set_index("model")
    # close scores -> prefer the model with feet
    assert evaluate.decide(table([("yolo", 0.99, 0.90, 0.03, False), ("mp", 0.98, 0.88, 0.06, True)]))[0] == "mp"
    # yolo clearly better -> yolo
    assert evaluate.decide(table([("yolo", 0.99, 0.95, 0.03, False), ("mp", 0.98, 0.80, 0.06, True)]))[0] == "yolo"
    # poor detection is excluded even if its score is high
    assert evaluate.decide(table([("yolo", 0.70, 0.99, 0.03, False), ("mp", 0.95, 0.70, 0.06, True)]))[0] == "mp"
    assert evaluate.decide(table([("a", 0.5, 0.9, 0.1, True)]))[0] == "none"


def test_labels_add_replace_and_reject(tmp_path):
    path = tmp_path / "labels.json"
    labels.add(path, "c1", 10, "back", GT)
    labels.add(path, "c1", 10, "back", GT)             # same frame replaces
    labels.add(path, "c1", 20, "back", GT)
    assert len(labels.load(path)) == 2
    with pytest.raises(ValueError):
        labels.add(path, "c1", 30, "back", {"nose": (1, 1)})


def test_run_bakeoff_with_fake_runners(tmp_path):
    import pandas as pd
    from bowlrisk.pose import bakeoff
    lab = tmp_path / "labels.json"
    labels.add(lab, "c1", 1, "back", GT)
    calls = []

    def fake(model, names, offset):
        def runner(path):
            calls.append((model, path.name))
            return make_seq(model, names, offset)
        return runner

    runners = {"yolo": fake("yolo", COCO_17, 25.0), "mp": fake("mp", MEDIAPIPE_33, 5.0)}
    errors, summary, chosen, reasons = bakeoff.run_bakeoff(lab, tmp_path / "clips", tmp_path / "pose", runners)
    assert chosen == "mp" and set(summary.index) == {"yolo", "mp"}
    assert (tmp_path / "pose" / "mp" / "c1.npz").exists()
    n_calls = len(calls)
    bakeoff.run_bakeoff(lab, tmp_path / "clips", tmp_path / "pose", runners)
    assert len(calls) == n_calls                       # second run used the cache
    table = bakeoff.breakdown(errors, "view")
    assert isinstance(table, pd.DataFrame) and "back" in table.columns


def test_draw_pose_marks_pixels():
    from bowlrisk.pose.draw import draw_pose
    seq = make_seq("m", COCO_17, 0.0)
    blank = np.zeros((480, 640, 3), np.uint8)
    img = draw_pose(blank, seq.xy[0], seq.conf[0], seq.names)
    assert img.sum() > 0 and blank.sum() == 0          # drew on a copy
    seq.conf[0, :] = 0.0
    assert draw_pose(blank, seq.xy[0], seq.conf[0], seq.names).sum() == 0   # weak points skipped


def test_poseseq_frame_numbers_and_eff_fps(tmp_path):
    seq = make_seq("m", COCO_17, 0.0, n=4)
    assert seq.frame_numbers.tolist() == [0, 1, 2, 3] and seq.eff_fps == pytest.approx(60.0)
    seq.frame_idx = np.array([30, 36, 42, 48])
    assert seq.eff_fps == pytest.approx(10.0)
    assert seq.times[1] == pytest.approx(0.6)
    seq.save(tmp_path / "s.npz")
    assert PoseSeq.load(tmp_path / "s.npz").frame_idx.tolist() == [30, 36, 42, 48]
