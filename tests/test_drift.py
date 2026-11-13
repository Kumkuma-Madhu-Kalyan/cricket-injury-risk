import numpy as np
import pandas as pd
import pytest

from bowlrisk.risk import drift
from bowlrisk.risk.score import MetricSpec


def spec(name="m", region="r", direction="higher_riskier", evidence="B", bands=None, margin=0.0, **kw):
    return MetricSpec(name, region, direction, evidence, bands, margin, **kw)


def test_drift_detects_a_real_change_and_ignores_noise():
    rng = np.random.default_rng(1)
    n = 24
    steady = rng.normal(20, 1.0, n)
    drifting = np.concatenate([rng.normal(20, 1.0, 12), rng.normal(26, 1.0, 12)])
    df = pd.DataFrame({"clip_id": ["s"] * n + ["d"] * n, "delivery": list(range(n)) * 2, "bowler_id": ["b"] * 2 * n,
                       "a": np.concatenate([steady, drifting])})
    t = drift.drift_table(df, {"a": spec("a")}).set_index("spell")
    assert not t.loc["s", "drifts"] and t.loc["d", "drifts"]
    assert bool(t.loc["d", "toward_riskier"]) and t.loc["d", "effect"] == pytest.approx(6, abs=1.5)


def test_drift_direction_for_lower_is_riskier():
    n = 20
    df = pd.DataFrame({"clip_id": "s", "delivery": range(n), "bowler_id": "b", "a": [170.0] * 10 + [150.0] * 10})
    t = drift.drift_table(df, {"a": spec("a", direction="lower_riskier")})
    assert bool(t.loc[0, "drifts"]) and bool(t.loc[0, "toward_riskier"])


def test_drift_needs_enough_deliveries_and_respects_the_measurement_margin():
    short = pd.DataFrame({"clip_id": "s", "delivery": range(8), "bowler_id": "b", "a": np.arange(8.0)})
    assert "needs 12" in drift.drift_table(short, {"a": spec("a")}).loc[0, "note"]
    n = 20
    small = pd.DataFrame({"clip_id": "s", "delivery": range(n), "bowler_id": "b", "a": [20.0] * 10 + [21.0] * 10})
    assert not drift.drift_table(small, {"a": spec("a", margin=2.0)}).loc[0, "drifts"]   # a 1 degree change with 2 degrees of error


def test_drift_orders_by_delivery_number_not_row_order():
    n = 20
    df = pd.DataFrame({"clip_id": "s", "delivery": range(n), "bowler_id": "b", "a": [10.0] * 10 + [30.0] * 10})
    shuffled = df.sample(frac=1, random_state=0)
    assert drift.drift_table(shuffled, {"a": spec("a")}).loc[0, "effect"] == pytest.approx(20.0)


def test_a_metric_with_no_spread_at_all_is_not_flagged_for_a_tiny_change():
    n = 20
    df = pd.DataFrame({"clip_id": "s", "delivery": range(n), "bowler_id": "b", "a": [20.0] * 10 + [20.001] * 10})
    assert not drift.drift_table(df, {"a": spec("a")}).loc[0, "drifts"]


def test_plot_spell_writes_a_png(tmp_path):
    n = 20
    df = pd.DataFrame({"clip_id": "s", "delivery": range(n), "bowler_id": "b", "a": [20.0 + (i > 9) * 6 + (i % 3) * 0.3 for i in range(n)]})
    row = drift.drift_table(df, {"a": spec("a")}).iloc[0]
    out = tmp_path / "d.png"
    drift.plot_spell(df, "a", row, out)
    assert out.stat().st_size > 2000
