import numpy as np
import pytest

from bowlrisk import synth
from bowlrisk.signal import angles, clean


def test_interpolate_fills_short_gaps_only():
    x = np.array([0, 1, np.nan, np.nan, 4, 5, np.nan, np.nan, np.nan, 9, 10.0])
    y = clean.interpolate_gaps(x, max_gap=2)
    assert y[:6].tolist() == [0, 1, 2, 3, 4, 5]
    assert np.isnan(y[6:9]).all() and y[9] == 9


def test_interpolate_never_extrapolates_at_the_edges():
    y = clean.interpolate_gaps(np.array([np.nan, 1, 2, np.nan]), max_gap=3)
    assert np.isnan(y[0]) and np.isnan(y[3])


def test_lowpass_reduces_noise_and_keeps_the_signal():
    t = np.arange(0, 3, 1 / 60)
    sig = np.sin(2 * np.pi * 1.0 * t)
    noisy = sig + np.random.default_rng(1).normal(0, 0.1, len(t))
    out = clean.lowpass(noisy, 60, cutoff_hz=6)
    assert np.sqrt(np.mean((out - sig) ** 2)) < 0.6 * np.sqrt(np.mean((noisy - sig) ** 2))


def test_lowpass_leaves_short_runs_and_does_not_bridge_gaps():
    x = np.concatenate([np.ones(40), np.full(5, np.nan), np.arange(10.0)])
    out = clean.lowpass(x, 60, cutoff_hz=6)
    assert np.isnan(out[40:45]).all()
    assert out[45:].tolist() == list(np.arange(10.0))      # 10 rows: too short to filter, unchanged


def test_default_cutoff_depends_on_frame_rate():
    assert clean.default_cutoff(60) == 10.0
    assert clean.default_cutoff(30) == pytest.approx(10.0)  # M6: 10 Hz chosen from plots at 30 FPS (was 6 Hz)


def test_clean_masks_weak_points_and_records_what_it_did():
    seq, _ = synth.delivery(synth.Spec())
    seq.conf[100:103, 5] = 0.1                       # three weak rows on one joint
    out = clean.clean(seq)
    assert not np.isnan(out.xy[100:103, 5]).any()    # short gap was bridged
    info = out.meta["clean"]
    assert info["share_masked"] > 0 and info["share_still_missing"] == 0
    assert seq.conf[100, 5] == 0.1 and out is not seq


def test_clean_without_smoothing_keeps_values():
    seq, _ = synth.delivery(synth.Spec())
    out = clean.clean(seq, smooth=False)
    assert np.allclose(out.xy, seq.xy)


def test_angle_functions():
    assert angles.joint_angle([0, 1], [0, 0], [1, 0]) == pytest.approx(90.0)
    assert angles.joint_angle([-1, 0], [0, 0], [1, 0]) == pytest.approx(180.0)
    assert angles.tilt_from_vertical([0, 0], [0, -1]) == pytest.approx(0.0)       # straight up in the picture
    assert angles.tilt_from_vertical([0, 0], [1, -1]) == pytest.approx(45.0)      # leaning to image right
    assert angles.tilt_from_vertical([0, 0], [-1, -1]) == pytest.approx(-45.0)
    both = angles.joint_angle(np.array([[0, 1], [0, 1.0]]), np.array([[0, 0], [0, 0.0]]), np.array([[1, 0], [0, -1.0]]))
    assert both.tolist() == pytest.approx([90.0, 180.0])


def test_angle_errors_between_labels_and_model():
    from bowlrisk.pose import angle_check
    from bowlrisk.pose.names import EVAL_JOINTS
    seq, t = synth.delivery(synth.Spec(view="side"))
    f = t["ffc"]
    pts = {n: tuple(seq.xy[f, seq.index(n)]) for n in EVAL_JOINTS}
    labels = [{"clip_id": "c", "frame": f, "view": "side", "points": pts}]
    exact = angle_check.angle_errors(labels, {"c": seq})
    assert set(exact["angle"]) == {"left_knee", "right_knee", "trunk_lean"}
    assert exact["error_deg"].abs().max() < 1e-6
    moved = synth.delivery(synth.Spec(view="side"))[0]
    moved.xy[f, moved.index("left_knee")] += [0.0, 30.0]                      # model puts the knee 30 px too low
    off = angle_check.angle_errors(labels, {"c": moved}).set_index("angle")
    assert abs(off.loc["left_knee", "error_deg"]) > 3 and abs(off.loc["right_knee", "error_deg"]) < 1e-6


def test_plot_clean_script_runs_and_reports_coverage(tmp_path):
    import os, subprocess, sys
    from pathlib import Path
    seq, _ = synth.delivery(synth.Spec())
    seq.save(tmp_path / "data" / "processed" / "pose" / "m" / "c1.npz")
    repo = Path(__file__).resolve().parents[1]
    env = {**os.environ, "PYTHONPATH": str(repo / "src")}
    out = subprocess.run([sys.executable, str(repo / "scripts" / "plot_clean.py"), "m", "c1", "left_ankle"],
                         cwd=tmp_path, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert (tmp_path / "reports" / "clean_c1_left_ankle.png").exists() and "per joint" in out.stdout
