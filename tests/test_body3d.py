"""The 3D body: the playback data built from pose, and the files the browser loads."""
import json
import os
import time
from pathlib import Path

import numpy as np
import pytest

from bowlrisk import analyse, synth
from bowlrisk.app import body3d, motion
from bowlrisk.risk import score
from bowlrisk.signal.clean import clean

ROOT_SPECS = score.load_specs("evidence/demo_thresholds.yaml")
ROOT_REGIONS = score.load_regions("evidence/demo_regions.yaml")


def window(**kw):
    return clean(synth.delivery(synth.Spec(view="back", seed=1, **kw))[0])


def test_scene_axes_flip_height_and_depth_only():
    w = np.array([[1.0, 2.0, 3.0]])
    assert motion.to_scene_axes(w).tolist() == [[1.0, -2.0, -3.0]]


def test_motion_payload_is_complete_and_valid_json():
    w = window()
    m = motion.build_motion([w], w.n_frames, w.fps, [{"bfc": 10, "ffc": 20, "release": 30}], "right")
    assert m["n"] == w.n_frames == len(m["frames"]) == len(m["valid"]) and m["hand"] == "right"
    assert m["joints"] == motion.JOINTS and all(len(r) == 3 * len(motion.JOINTS) for r, ok in zip(m["frames"], m["valid"]) if ok)
    assert m["events"] == [{"n": 1, "bfc": 10, "ffc": 20, "release": 30}]
    assert 1.4 <= m["height"] <= 2.1
    json.dumps(m, allow_nan=False)                       # NaN would break the browser's JSON.parse


def test_the_lowest_foot_point_stands_on_the_floor_and_the_head_is_above_it():
    w = window()
    m = motion.build_motion([w], w.n_frames, w.fps)
    f = np.array([r for r, ok in zip(m["frames"], m["valid"]) if ok]).reshape(-1, len(motion.JOINTS), 3)
    feet = [motion.JOINTS.index(n) for n in motion.FOOT]
    assert np.abs(f[:, feet, 1].min(axis=1)).max() < 0.15         # smoothed floor: within a few cm to a hand's width
    assert (f[:, motion.JOINTS.index("nose"), 1] > f[:, motion.JOINTS.index("left_ankle"), 1]).all()


def test_rows_outside_the_pose_windows_are_empty_and_hidden():
    w = window()
    n = w.n_frames + 200                                  # a longer video than the one window
    m = motion.build_motion([w], n, w.fps)
    assert m["valid"][0] is True and m["valid"][-1] is False and m["frames"][-1] == []
    assert sum(m["valid"]) == w.n_frames


def test_no_world_landmarks_gives_no_motion():
    w = window()
    w.world = None
    assert motion.build_motion([w], w.n_frames, w.fps) is None
    assert motion.build_motion([], 10, 30.0) is None


def test_analyse_clip_returns_the_motion_for_its_deliveries(tmp_path):
    gap = synth.idle(synth.Spec(view="back"), 8.0)
    full = synth.concat([gap, synth.delivery(synth.Spec(view="back", seed=0))[0], gap, synth.delivery(synth.Spec(view="back", seed=1))[0], gap])
    r = analyse.analyse_clip(synth.as_runner(full), full.n_frames, 60.0, "back", "right", specs=ROOT_SPECS, regions=ROOT_REGIONS,
                             out_dir=tmp_path)
    m = r["motion"]
    assert m is not None and m["n"] == full.n_frames and len(m["events"]) == r["n_deliveries"]
    assert 0 < sum(m["valid"]) <= m["n"]
    json.dumps(m, allow_nan=False)


def test_regions_payload_carries_level_and_joints():
    p = body3d.regions_payload({"lower_back": {"level": "high"}, "front_leg": {"level": None}}, ROOT_REGIONS)
    ids = {r["id"]: r for r in p}
    assert ids["lower_back"]["level"] == "high" and ids["front_leg"]["level"] is None
    assert ids["lower_back"]["label"] and ids["front_leg"]["joints"]


def test_publish_video_copies_once_and_removes_old_copies(tmp_path):
    src = tmp_path / "clip.mp4"
    src.write_bytes(b"abc")
    static = tmp_path / "static"
    url = body3d.publish_video(src, static)
    assert url.startswith("/app/static/uploads/") and url.endswith(".mp4")
    assert (static / "uploads" / url.rsplit("/", 1)[1]).read_bytes() == b"abc"
    assert body3d.publish_video(src, static) == url                # same clip: same address, no second copy
    old = static / "uploads" / "old.mp4"
    old.write_bytes(b"x")
    long_ago = time.time() - 2 * 24 * 3600
    os.utime(old, (long_ago, long_ago))
    body3d.publish_video(src, static)
    assert not old.exists()


def test_the_browser_files_exist_and_use_only_v2_component_calls():
    d = Path("src/bowlrisk/app")
    for name in ("body3d.js", "body3d.css", "body3d_motion.html", "body3d_heat.html"):
        assert (d / name).read_text(encoding="utf-8").strip()
    js = (d / "body3d.js").read_text(encoding="utf-8")
    assert "export default function" in js and "Streamlit." not in js
    assert body3d.three_available(Path("app/static")), "app/static/three.module.min.js is missing"
    assert Path("app/static/THREE_LICENSE.txt").exists()


@pytest.mark.parametrize("hand", ["right", "left"])
def test_motion_keeps_the_hand_for_the_browser(hand):
    w = window()
    assert motion.build_motion([w], w.n_frames, w.fps, hand=hand)["hand"] == hand
