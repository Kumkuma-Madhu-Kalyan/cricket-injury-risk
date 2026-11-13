import json

import numpy as np
import pandas as pd
import pytest
import yaml

from bowlrisk import synth
from bowlrisk.events import detect
from bowlrisk.metrics import compute
from bowlrisk.risk import batch, score
from bowlrisk.risk.score import MetricSpec

UP = {"low": [0, 20], "moderate": [20, 30], "high": [30, 90]}


def spec(name="m", region="r", direction="higher_riskier", evidence="B", bands=UP, margin=0.0, **kw):
    return MetricSpec(name, region, direction, evidence, bands, margin, **kw)


REGIONS = {"back": {"label": "Lower back", "injury_types": ["lumbar stress reaction"]},
           "leg": {"label": "Front leg", "injury_types": ["knee overload"]}}


@pytest.mark.parametrize("value,level", [(5, "low"), (19.9, "low"), (20, "moderate"), (29.9, "moderate"),
                                         (30, "high"), (95, "high"), (-4, "low")])
def test_band_levels_and_edges_go_to_the_riskier_band(value, level):
    assert score.metric_level(value, spec(), None)[0] == level


def test_bands_that_run_downwards_for_a_lower_is_riskier_metric():
    s = spec(direction="lower_riskier", bands={"low": [165, 180], "moderate": [150, 165], "high": [0, 150]})
    assert [score.metric_level(v, s)[0] for v in (170, 165, 155, 150, 120)] == ["low", "moderate", "moderate", "high", "high"]


def test_borderline_when_within_the_measurement_margin():
    s = spec(margin=2.0)
    assert score.metric_level(19, s)[2] is True       # 1 degree under the 20 cut, error 2 degrees
    assert score.metric_level(10, s)[2] is False


def test_nan_and_none_give_no_level():
    for v in (float("nan"), None):
        assert score.metric_level(v, spec()) == (None, "none", False)


def test_unfinished_bands_fall_back_to_percentiles_and_never_invent_cutoffs():
    s = spec(bands=None)
    ref = np.arange(100.0)
    assert score.metric_level(10, s, ref)[:2] == ("low", "percentile")
    assert score.metric_level(60, s, ref)[0] == "moderate"
    assert score.metric_level(90, s, ref)[0] == "high"
    assert score.metric_level(60, s, ref[:5]) == (None, "none", False)           # too few reference deliveries
    assert score.metric_level(60, spec(bands=None, direction="none"), ref) == (None, "none", False)
    low_is_risky = spec(bands=None, direction="lower_riskier")
    assert score.metric_level(5, low_is_risky, ref)[0] == "high"


def test_load_specs_reads_the_yaml_and_skips_unfinished_blocks(tmp_path):
    p = tmp_path / "t.yaml"
    p.write_text(yaml.safe_dump({
        "lat_flex_ffc_deg": {"region": "back", "direction": "higher_riskier", "evidence": "B", "angle_error_deg": 3.0,
                             "timing_uncertainty": 8.0, "bands": {"low": [0, 20], "moderate": [20, 30], "high": [30, 90]}},
        "front_knee_ffc_deg": {"region": "leg", "direction": "lower_riskier", "evidence": "C",
                               "bands": {"low": None, "moderate": None, "high": None}},
        "will_not_use": ["peak force above 7 x body weight"],
        "no_region_yet": {"evidence": "B"}}))
    specs = score.load_specs(p)
    assert set(specs) == {"lat_flex_ffc_deg", "front_knee_ffc_deg"}
    assert specs["lat_flex_ffc_deg"].margin == 4.0                      # max(angle error 3, half of 8)
    assert specs["front_knee_ffc_deg"].bands is None


def test_region_combines_by_evidence_weight():
    specs = {"a": spec("a", "back", evidence="B"), "b": spec("b", "back", evidence="C")}
    res = score.assess({"a": 35, "b": 5}, specs, REGIONS)                # B high (0.6 x 2), C low (0.2 x 0)
    assert res["regions"]["back"]["index"] == pytest.approx(0.6 * 2 / (2 * 0.8))
    assert res["regions"]["back"]["level"] == "high"                     # 0.75 is above 2/3, and the grade B metric is high


def test_a_region_cannot_be_high_on_grade_c_evidence_alone():
    specs = {"a": spec("a", "back", evidence="C"), "b": spec("b", "back", evidence="C")}
    res = score.assess({"a": 35, "b": 35}, specs, REGIONS)
    assert res["regions"]["back"]["level"] == "moderate" and res["regions"]["back"]["capped"]
    assert any("held at moderate" in n for n in res["notes"])


def test_injury_types_only_listed_for_moderate_or_high_regions():
    specs = {"a": spec("a", "back", evidence="A"), "k": spec("k", "leg", evidence="A")}
    res = score.assess({"a": 35, "k": 5}, specs, REGIONS)
    assert res["regions"]["back"]["injury_types"] == ["lumbar stress reaction"]
    assert res["regions"]["leg"]["level"] == "low" and res["regions"]["leg"]["injury_types"] == []
    assert res["overall"] == "high"


def test_regions_without_data_are_not_assessed_not_low():
    res = score.assess({"a": 5}, {"a": spec("a", "back", evidence="A")}, REGIONS)
    assert res["regions"]["leg"]["level"] is None and res["regions"]["leg"]["index"] is None


def test_nothing_scored_gives_no_overall_and_no_score():
    res = score.assess({}, {"a": spec("a", "back")}, REGIONS)
    assert res["overall"] is None and res["score"] is None and res["confidence"] == "low"


def test_score_is_rounded_and_labelled_indicative():
    specs = {"a": spec("a", "back", evidence="A"), "b": spec("b", "back", evidence="A"), "c": spec("c", "back", evidence="A")}
    res = score.assess({"a": 35, "b": 25, "c": 5}, specs, REGIONS)       # (2+1+0)/6 = 0.5 -> 50
    assert res["score"] == 50
    assert "not a probability" in res["disclaimer"]


def test_confidence_is_low_for_few_metrics_low_fps_or_relative_levels():
    specs = {k: spec(k, "back", evidence="A") for k in "abc"}
    vals = {"a": 5, "b": 5, "c": 5}
    assert score.assess(vals, specs, REGIONS, fps=60)["confidence"] == "medium"
    assert score.assess(vals, specs, REGIONS, fps=30)["confidence"] == "low"
    assert score.assess({"a": 5}, specs, REGIONS, fps=60)["confidence"] == "low"
    rel = {k: spec(k, "back", evidence="A", bands=None) for k in "abc"}
    r = score.assess(vals, rel, REGIONS, {k: np.arange(100.0) for k in "abc"}, fps=60)
    assert r["relative"] and r["confidence"] == "low"
    mixed = {**{k: spec(k, "back", evidence="A") for k in "abc"}, "d": spec("d", "back", evidence="C", bands=None)}
    m = score.assess({**vals, "d": 50}, mixed, REGIONS, {"d": np.arange(100.0)}, fps=60)
    assert m["relative"] and m["confidence"] == "medium"                 # one relative metric out of four does not drag it down


def test_confidence_is_low_with_fewer_than_five_deliveries():
    specs = {k: spec(k, "back", evidence="A") for k in "abc"}
    vals = {"a": 5, "b": 5, "c": 5}
    assert score.assess(vals, specs, REGIONS, fps=60, n_deliveries=12)["confidence"] == "medium"
    r = score.assess(vals, specs, REGIONS, fps=60, n_deliveries=3)
    assert r["confidence"] == "low" and any("only 3 deliveries" in n for n in r["notes"])


def test_confidence_drops_when_half_the_levels_are_borderline():
    specs = {k: spec(k, "back", evidence="A", margin=3.0) for k in "abc"}
    assert score.assess({"a": 19, "b": 21, "c": 5}, specs, REGIONS, fps=60)["confidence"] == "low"


def _table(n_per=12, bowlers=("b1", "b2")):
    rng = np.random.default_rng(0)
    rows = []
    for b in bowlers:
        for i in range(n_per):
            rows.append({"clip_id": f"{b}_c1", "delivery": i, "bowler_id": b, "view": "back", "fps": 60.0,
                         "a": 15 + 12 * (b == "b2") + rng.normal(0, 1), "load_index": rng.normal(2.0, 0.2) + i * 0.0})
    return pd.DataFrame(rows)


def test_score_table_and_bowler_summary():
    specs = {"a": spec("a", "back", evidence="A", margin=1.0)}
    df = _table()
    out = batch.score_table(df, specs, REGIONS)
    assert len(out) == 24 and out.loc[out.bowler_id == "b1", "overall"].eq("low").all()
    assert out.loc[out.bowler_id == "b2", "overall"].eq("moderate").all()
    assert json.loads(out["detail"].iloc[0])["disclaimer"]
    summ = batch.bowler_summary(df, specs, REGIONS)
    assert summ["b2"]["regions"]["back"]["level"] == "moderate" and summ["b2"]["n_deliveries"] == 12


def test_bowler_summary_ignores_metrics_with_too_few_deliveries():
    specs = {"a": spec("a", "back", evidence="A")}
    df = _table(n_per=3)
    assert batch.bowler_summary(df, specs, REGIONS)["b1"]["overall"] is None


def test_bowler_reference_uses_only_that_bowlers_deliveries():
    s = {"load_index": spec("load_index", "leg", evidence="C", bands=None, reference="bowler")}
    df = _table()
    refs = batch.build_references(df, s, "b1")
    assert len(refs["load_index"]) == 12


def test_end_to_end_on_simulated_bowlers_more_lean_means_a_higher_level():
    """Simulated bowlers -> metrics -> levels, using bands I made up for the test (not real thresholds)."""
    specs = {"lat_flex_ffc_deg": MetricSpec("lat_flex_ffc_deg", "back", "higher_riskier", "B",
                                             {"low": [0, 20], "moderate": [20, 30], "high": [30, 90]}, 2.0),
             "lat_flex_release_deg": MetricSpec("lat_flex_release_deg", "back", "higher_riskier", "B",
                                                 {"low": [0, 25], "moderate": [25, 40], "high": [40, 90]}, 2.0)}
    regions = {"back": {"label": "Lower back", "injury_types": ["x"]}}
    levels = []
    for ffc, rel in [(8, 15), (24, 33), (36, 48)]:
        seq, t = synth.delivery(synth.Spec(view="back", lat_ffc_deg=ffc, lat_rel_deg=rel))
        d = detect.Delivery(release=t["release"], ffc=t["ffc"], bfc=t["bfc"])
        vals = compute.compute(seq, d, "back", "right", half_window=0).values
        levels.append(score.assess(vals, specs, regions, fps=seq.fps))
    assert [r["overall"] for r in levels] == ["low", "moderate", "high"]
    assert levels[0]["score"] < levels[1]["score"] < levels[2]["score"]
