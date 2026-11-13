import numpy as np
import pandas as pd
import pytest

from bowlrisk import analyse, synth
from bowlrisk.risk import score

ROOT_SPECS = score.load_specs("evidence/demo_thresholds.yaml")
ROOT_REGIONS = score.load_regions("evidence/demo_regions.yaml")


def clip(n=5, view="back", **kw):
    gap = synth.idle(synth.Spec(view=view), 8.0)
    parts = [gap]
    for k in range(n):
        parts += [synth.delivery(synth.Spec(view=view, seed=k, **kw))[0], gap]
    return synth.concat(parts)


def run(full, view="back", **kw):
    return analyse.analyse_clip(synth.as_runner(full), full.n_frames, 60.0, view, "right", specs=ROOT_SPECS,
                                regions=ROOT_REGIONS, out_dir=kw.pop("out_dir"), **kw)


def test_analyse_clip_finds_every_delivery_and_scores_the_clip(tmp_path):
    r = run(clip(5, lat_ffc_deg=34, lat_rel_deg=48), out_dir=tmp_path)
    assert r["ok"] and r["n_deliveries"] == 5 and len(r["per_delivery"]) == 5
    a = r["assessment"]
    assert a["regions"]["lower_back"]["level"] == "high" and a["regions"]["front_leg"]["level"] is None   # no side view: not assessed
    # the simulated lean changes 14 degrees in 3 frames, so a detected contact one frame late reads about 5 degrees high
    assert r["metrics_median"]["lat_flex_ffc_deg"] == pytest.approx(34, abs=8)
    assert (tmp_path / "deliveries" / "upload.json").exists()


def test_a_straighter_bowler_scores_lower(tmp_path):
    low = run(clip(4, lat_ffc_deg=6, lat_rel_deg=12), out_dir=tmp_path / "a")["assessment"]
    high = run(clip(4, lat_ffc_deg=34, lat_rel_deg=48), out_dir=tmp_path / "b")["assessment"]
    assert low["score"] < high["score"] and low["overall"] == "low"


def test_side_view_assesses_the_front_leg_and_grade_c_alone_cannot_make_it_high(tmp_path):
    r = run(clip(5, view="side", knee_ffc_deg=145, lat_ffc_deg=0, lat_rel_deg=0), view="side", out_dir=tmp_path)
    leg = r["assessment"]["regions"]["front_leg"]
    assert r["assessment"]["metrics"]["front_knee_ffc_deg"]["level"] == "high"        # 145 degrees is under the demo's 150 line
    assert leg["level"] == "moderate" and leg["capped"]                                # but the knee metric is grade C
    assert r["assessment"]["regions"]["lower_back"]["metrics"] == ["shoulder_rot_3d_deg"]  # the only back metric a side clip can give


def test_no_arm_action_gives_a_clear_reason_not_a_crash(tmp_path):
    r = run(synth.idle(synth.Spec(), 30.0), out_dir=tmp_path)
    assert not r["ok"] and "arm never went overhead" in r["reason"]


def test_a_single_delivery_is_not_enough_to_call_a_pattern_in_the_aggregate(tmp_path):
    r = run(clip(1, lat_ffc_deg=34, lat_rel_deg=48), out_dir=tmp_path)
    assert r["ok"] and r["n_deliveries"] == 1                          # still shown, with low confidence because few metrics
    assert r["assessment"]["confidence"] == "low"


def test_dataset_reference_changes_percentile_levels_only_for_metrics_without_bands(tmp_path):
    ds = pd.DataFrame({"clip_id": "x", "delivery": range(30), "bowler_id": "other", "view": "back", "fps": 60.0,
                       "load_index": np.linspace(0.5, 0.9, 30)})
    r = run(clip(4, lat_ffc_deg=10, lat_rel_deg=15), out_dir=tmp_path, dataset=ds)
    assert r["assessment"]["metrics"]["lat_flex_ffc_deg"]["basis"] == "bands"
