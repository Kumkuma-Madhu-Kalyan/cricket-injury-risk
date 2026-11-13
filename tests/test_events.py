import json

import numpy as np
import pandas as pd
import pytest

from bowlrisk import synth
from bowlrisk.events import batch, detect, pipeline, validate
from bowlrisk.signal.clean import clean


@pytest.mark.parametrize("view", ["side", "back", "front"])
@pytest.mark.parametrize("hand", ["right", "left"])
@pytest.mark.parametrize("noise", [0.0, 1.5])
def test_events_within_two_frames_on_synthetic_deliveries(view, hand, noise):
    seq, truth = synth.delivery(synth.Spec(view=view, hand=hand, noise_px=noise))
    cs = clean(seq)
    cands = detect.find_release_candidates(cs, hand)
    assert len(cands) == 1
    d = detect.detect_events(cs, hand, cands[0])
    assert d.complete and not d.flags
    for ev in ("bfc", "ffc", "release"):
        assert abs(getattr(d, ev) - truth[ev]) <= 2, ev


def test_idle_bowler_produces_no_candidates():
    spec = synth.Spec()
    assert detect.find_release_candidates(clean(synth.idle(spec, 20.0)), "right") == []


def test_wrong_hand_does_not_find_the_delivery():
    seq, _ = synth.delivery(synth.Spec(hand="right"))
    assert detect.find_release_candidates(clean(seq), "left") == []


def test_windows_merge_when_they_overlap():
    w = detect.windows_from_candidates([1000, 1060, 5000], 60.0, 6000)
    assert w == [(910, 1120), (4910, 5060)]
    assert detect.windows_from_candidates([10], 60.0, 100) == [(0, 70)]


def test_two_pass_finds_both_deliveries_in_a_long_clip():
    spec = synth.Spec(view="back")
    d1, t1 = synth.delivery(spec)
    d2, t2 = synth.delivery(synth.Spec(view="back", ffc_s=2.3))
    gap = synth.idle(spec, 40.0)
    full = synth.concat([gap, d1, gap, d2, gap])
    off1, off2 = gap.n_frames, gap.n_frames * 2 + d1.n_frames
    calls = []
    runner = synth.as_runner(full)

    def spy(start, stop, step):
        calls.append((start, stop, step))
        return runner(start, stop, step)

    found = pipeline.process_clip(spy, full.n_frames, 60.0, "right")
    assert len(found) == 2
    for cd, (off, t) in zip(found, [(off1, t1), (off2, t2)]):
        assert abs(cd.delivery.ffc - (off + t["ffc"])) <= 2 and abs(cd.delivery.release - (off + t["release"])) <= 2
    assert calls[0][2] == 3 and all(c[2] == 1 for c in calls[1:])         # one coarse pass, then fine windows
    fine_rows = sum(stop - start for start, stop, step in calls[1:])
    assert fine_rows < 0.1 * full.n_frames                                  # only the windows were re-run


def test_short_clip_skips_the_coarse_pass():
    seq, _ = synth.delivery(synth.Spec())
    calls = []
    runner = synth.as_runner(seq)
    pipeline.process_clip(lambda a, b, s: (calls.append(s), runner(a, b, s))[1], seq.n_frames, 60.0, "right")
    assert calls == [1]


def test_extract_clip_writes_files(tmp_path):
    seq, _ = synth.delivery(synth.Spec())
    rec = batch.extract_clip(synth.as_runner(seq), seq.n_frames, 60.0, "right", "c1", tmp_path)
    assert len(rec) == 1 and rec[0]["ffc"] is not None
    saved = json.loads((tmp_path / "deliveries" / "c1.json").read_text())
    assert saved[0]["pose_file"].endswith("c1_d0.npz") and (tmp_path / "pose_clean" / "c1_d0.npz").exists()


def test_validation_against_labels():
    labels = [{"clip_id": "c1", "frame": f, "view": "side", "points": {}} for f in (112, 120, 123)]
    labels += [{"clip_id": "c2", "frame": f, "view": "side", "points": {}} for f in (10, 20)]    # only two: ignored
    truth = validate.truth_from_labels(labels)
    assert list(truth) == ["c1"] and truth["c1"] == {"bfc": 112, "ffc": 120, "release": 123}
    recs = [{"clip_id": "c1", "bfc": 110, "ffc": 121, "release": 123}]
    err = validate.event_errors(recs, truth, {"c1": 60.0})
    assert err.set_index("event")["error_frames"].to_dict() == {"bfc": -2, "ffc": 1, "release": 0}
    assert err.set_index("event").loc["bfc", "error_ms"] == pytest.approx(-2 / 60 * 1000)
    s = validate.summarise(err)
    assert s.loc["ffc", "within_1"] == 1.0 and s.loc["bfc", "within_1"] == 0.0 and s.loc["bfc", "within_2"] == 1.0
    missing = validate.event_errors([], truth, {"c1": 60.0})
    assert missing["error_frames"].isna().all()
