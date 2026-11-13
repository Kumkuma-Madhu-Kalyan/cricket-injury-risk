import numpy as np
import pandas as pd
import pytest

from bowlrisk.ml import learn


def _labelled(n_bowlers=8, per=12, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for b in range(n_bowlers):
        base = rng.uniform(5, 40)
        for i in range(per):
            x = base + rng.normal(0, 2)
            y = rng.normal(30, 5)
            level = "low" if x < 20 else "moderate" if x < 30 else "high"
            rows.append({"bowler_id": f"b{b}", "x": x, "y": y, "overall": level, "expert_level": level})
    return pd.DataFrame(rows)


def test_grouped_splits_never_put_a_bowler_in_both_train_and_test():
    g = np.repeat([f"b{i}" for i in range(7)], 5)
    for tr, te in learn.grouped_splits(g, 5):
        assert not set(g[tr]) & set(g[te])


def test_grouped_splits_refuse_fewer_than_three_bowlers():
    with pytest.raises(ValueError, match="at least 3 bowlers"):
        learn.grouped_splits(np.array(["a", "a", "b", "b"]))


def test_compare_model_recovers_a_simple_expert_rule_and_beats_the_commonest_label():
    df = _labelled()
    res = learn.compare(df, ["x", "y"])
    assert res["n"] == 96 and res["n_bowlers"] == 8
    assert res["rules"]["accuracy"] == 1.0
    assert res["model"]["accuracy"] > res["commonest"]["accuracy"] + 0.2
    assert res["model"]["within_one"] >= 0.9
    assert np.array(res["model"]["confusion"]).sum() == 96


def test_compare_refuses_too_few_labels():
    with pytest.raises(ValueError, match="labelled deliveries"):
        learn.compare(_labelled(n_bowlers=3, per=5), ["x"])


def test_compare_copes_with_missing_metric_values():
    df = _labelled()
    df.loc[df.sample(frac=0.2, random_state=1).index, "x"] = np.nan
    assert "model" in learn.compare(df, ["x", "y"])


def test_compare_handles_a_fold_where_the_training_bowlers_all_got_one_label():
    df = _labelled()
    df["expert_level"] = "low"
    df.loc[df.bowler_id == "b0", "expert_level"] = "high"
    assert learn.compare(df, ["x", "y"])["n"] == 96
