import numpy as np
import pytest

from bowlrisk import synth
from bowlrisk.events import batch, detect
from bowlrisk.metrics import compute, sensitivity, table
from bowlrisk.signal.clean import clean


def truth_delivery(truth):
    return detect.Delivery(release=truth["release"], ffc=truth["ffc"], bfc=truth["bfc"])


@pytest.mark.parametrize("view", ["back", "front"])
@pytest.mark.parametrize("hand", ["right", "left"])
def test_lateral_flexion_sign_and_size_back_and_front(view, hand):
    seq, t = synth.delivery(synth.Spec(view=view, hand=hand))
    r = compute.compute(seq, truth_delivery(t), view, hand, half_window=0)
    assert r.values["lat_flex_ffc_deg"] == pytest.approx(15.0, abs=0.5)        # leaning away from the bowling arm = positive
    assert r.values["lat_flex_release_deg"] == pytest.approx(30.0, abs=0.5)
    assert r.values["shoulder_rot_2d_deg"] == pytest.approx(40.0, abs=6.0)      # a proxy: foreshortening of the shoulder line
    assert r.values["shoulder_rot_3d_deg"] == pytest.approx(40.0, abs=3.0)
    assert np.isnan(r.values["front_knee_ffc_deg"])                             # side-view metrics are not computed here


def test_leaning_the_other_way_gives_a_negative_value():
    seq, t = synth.delivery(synth.Spec(view="back", lat_ffc_deg=-15.0, lat_rel_deg=-30.0))
    r = compute.compute(seq, truth_delivery(t), "back", "right", half_window=0)
    assert r.values["lat_flex_ffc_deg"] == pytest.approx(-15.0, abs=0.5)


@pytest.mark.parametrize("hand", ["right", "left"])
def test_side_view_metrics(hand):
    seq, t = synth.delivery(synth.Spec(view="side", hand=hand, lat_ffc_deg=0, lat_rel_deg=0))
    r = compute.compute(seq, truth_delivery(t), "side", hand, half_window=0)
    assert r.values["front_knee_ffc_deg"] == pytest.approx(160.0, abs=0.5)
    assert r.values["front_knee_change_deg"] == pytest.approx(10.0, abs=0.5)    # extending after contact
    assert r.values["trunk_fwd_release_deg"] == pytest.approx(25.0, abs=0.5)
    assert r.values["stride_torso"] == pytest.approx(t["stride_torso"], rel=0.05)
    assert np.isnan(r.values["lat_flex_ffc_deg"])


def test_timing_metrics_and_missing_events():
    seq, t = synth.delivery(synth.Spec())
    r = compute.compute(seq, truth_delivery(t), "side", "right")
    assert r.values["bfc_to_ffc_ms"] == pytest.approx(133.3, abs=1) and r.values["ffc_to_release_ms"] == pytest.approx(50.0, abs=1)
    no_ffc = compute.compute(seq, detect.Delivery(release=t["release"]), "side", "right")
    assert np.isnan(list(no_ffc.values.values())).all() and no_ffc.flags
    no_bfc = compute.compute(seq, detect.Delivery(release=t["release"], ffc=t["ffc"]), "back", "right")
    assert np.isnan(no_bfc.values["shoulder_rot_2d_deg"]) and not np.isnan(no_bfc.values["lat_flex_ffc_deg"])
    assert any("back-foot" in f for f in no_bfc.flags)


def test_detected_events_give_metrics_close_to_truth():
    seq, t = synth.delivery(synth.Spec(view="side", noise_px=1.0))
    cs = clean(seq)
    d = detect.detect_events(cs, "right", detect.find_release_candidates(cs, "right")[0])
    r = compute.compute(cs, d, "side", "right")
    assert r.values["front_knee_ffc_deg"] == pytest.approx(160.0, abs=6.0)     # one frame of event error moves it a few degrees
    assert r.values["stride_torso"] == pytest.approx(t["stride_torso"], rel=0.1)


def test_metrics_table_without_load(tmp_path):
    seq, _ = synth.delivery(synth.Spec(view="back"))
    rec = batch.extract_clip(synth.as_runner(seq), seq.n_frames, 60.0, "right", "c1", tmp_path)
    df = table.build_table(rec, {"c1": {"view": "back", "bowler_id": "b01"}})
    assert len(df) == 1 and df.loc[0, "bowler_id"] == "b01"
    assert df.loc[0, "lat_flex_ffc_deg"] > 0 and np.isnan(df.loc[0, "front_knee_ffc_deg"])
    assert "load_index" not in df.columns


def test_timing_uncertainty_is_larger_where_the_body_moves_fast():
    seq, t = synth.delivery(synth.Spec(view="back"))
    d = truth_delivery(t)
    u = sensitivity.timing_uncertainty(seq, d, "back", "right", frames=2)
    assert u["shoulder_rot_3d_deg"] > 10 and u["lat_flex_ffc_deg"] > 3       # the synthetic bowler turns fast at contact
    assert u["bfc_to_ffc_ms"] == pytest.approx(133.3, abs=1)                 # each event +/-2 frames: the gap can differ by 8 frames = 133 ms at 60 FPS
    table = sensitivity.shifted_metrics(seq, d, "back", "right")
    assert list(table.index) == [-2, -1, 0, 1, 2]
