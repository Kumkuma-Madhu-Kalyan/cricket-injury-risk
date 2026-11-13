import numpy as np
import pytest

from bowlrisk import synth
from bowlrisk.events import batch
from bowlrisk.load import proxy
from bowlrisk.metrics import table
from bowlrisk.signal.clean import clean


def test_centre_of_mass_sits_between_hips_and_shoulders():
    seq, t = synth.delivery(synth.Spec())
    com = proxy.centre_of_mass(seq)[t["ffc"]]
    hip_y = (seq.xy[t["ffc"], seq.index("left_hip"), 1] + seq.xy[t["ffc"], seq.index("right_hip"), 1]) / 2
    sh_y = (seq.xy[t["ffc"], seq.index("left_shoulder"), 1] + seq.xy[t["ffc"], seq.index("right_shoulder"), 1]) / 2
    assert sh_y < com[1] < hip_y                                                 # y points down: shoulders are higher in the picture


def test_load_index_recovers_a_known_braking():
    fs, v0, a, tf = 60.0, 1.0, 10.0, 0.5            # moving down at 1 m/s, braked over 0.1 s at 10 m/s2
    t = np.arange(0, 1, 1 / fs); tau = v0 / a
    drop = np.where(t <= tf, v0 * (tf - t), np.where(t < tf + tau, -v0 * (t - tf) + 0.5 * a * (t - tf) ** 2, -v0 * tau + 0.5 * a * tau ** 2))
    idx = proxy.load_index((drop + 1.0) / 0.5, fs, torso_m=0.5)
    assert idx.max() == pytest.approx(1 + a / proxy.G, rel=0.03)
    assert idx[5:20].max() == pytest.approx(1.0, abs=0.05)                       # steady motion = 1.0, nothing special


def test_load_index_is_independent_of_picture_scale():
    seq, t = synth.delivery(synth.Spec(view="side"))
    cs = clean(seq)
    a = proxy.landing_load(cs, t["ffc"], "right")["load_index"]
    big = clean(synth.delivery(synth.Spec(view="side", scale=300.0))[0])
    b = proxy.landing_load(big, t["ffc"], "right")["load_index"]
    assert a == pytest.approx(b, rel=0.02)


def test_landing_load_flags_low_frame_rate():
    seq, t = synth.delivery(synth.Spec(fps=30.0))
    out = proxy.landing_load(clean(seq), t["ffc"], "right")
    assert out["reliable"] is False and "rough" in out["note"]


def test_metrics_table_with_load(tmp_path):
    seq, _ = synth.delivery(synth.Spec(view="back"))
    rec = batch.extract_clip(synth.as_runner(seq), seq.n_frames, 60.0, "right", "c1", tmp_path)
    df = table.build_table(rec, {"c1": {"view": "back", "bowler_id": "b01"}}, with_load=True)
    assert "load_index" in df.columns and df.loc[0, "load_index"] > 1.0
