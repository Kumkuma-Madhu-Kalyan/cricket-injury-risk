"""Optional: does a learned model agree with an expert better than the rules do?

You need expert labels (low, moderate or high concern per delivery) from a coach or physiotherapist.
There are no injury outcomes in open data, so the model is learning an EXPERT's judgement, not injuries.
Always split by bowler: deliveries from one bowler look alike, and a random split leaks that.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix
from sklearn.model_selection import GroupKFold

LEVEL_ID = {"low": 0, "moderate": 1, "high": 2}


def make_xgb(seed: int = 0):
    from xgboost import XGBClassifier
    # small and shallow on purpose: with a few hundred rows anything bigger just memorises
    return XGBClassifier(n_estimators=80, max_depth=2, learning_rate=0.1, min_child_weight=1, subsample=0.9,
                         random_state=seed, n_jobs=1, verbosity=0)


def grouped_splits(groups: np.ndarray, n_splits: int = 5):
    n_groups = len(np.unique(groups))
    if n_groups < 3:
        raise ValueError(f"need at least 3 bowlers to split by bowler, have {n_groups}")
    return list(GroupKFold(n_splits=min(n_splits, n_groups)).split(np.zeros(len(groups)), groups=groups))


def out_of_fold(df: pd.DataFrame, features: list[str], label: str, group: str, make_model=make_xgb,
                n_splits: int = 5) -> np.ndarray:
    """Predicted label id for every row, each predicted by a model that never saw that bowler."""
    y = df[label].map(LEVEL_ID).to_numpy()
    X = df[features].to_numpy(float)
    pred = np.full(len(df), -1)
    for tr, te in grouped_splits(df[group].to_numpy(), n_splits):
        if len(np.unique(y[tr])) < 2:            # a fold whose training bowlers all got one label: predict that label
            pred[te] = y[tr][0]
            continue
        classes = np.unique(y[tr])
        model = make_model()
        model.fit(X[tr], np.searchsorted(classes, y[tr]))      # xgboost wants classes 0..n-1 with none missing
        pred[te] = classes[model.predict(X[te]).astype(int)]
    return pred


def compare(df: pd.DataFrame, features: list[str], *, rules_col: str = "overall", label: str = "expert_level",
            group: str = "bowler_id", min_rows: int = 30) -> dict:
    """Agreement of the rules and of the model with the expert, plus a 'always the commonest label' baseline."""
    d = df.dropna(subset=[label, rules_col]).copy()
    if len(d) < min_rows:
        raise ValueError(f"only {len(d)} labelled deliveries; this comparison needs about {min_rows} or more")
    y = d[label].map(LEVEL_ID).to_numpy()
    out = {"n": int(len(d)), "n_bowlers": int(d[group].nunique()), "label_counts": d[label].value_counts().to_dict()}
    preds = {"rules": d[rules_col].map(LEVEL_ID).to_numpy(),
             "model": out_of_fold(d, features, label, group),
             "commonest": np.full(len(d), np.bincount(y).argmax())}
    for name, p in preds.items():
        out[name] = {"accuracy": float((p == y).mean()),
                     "kappa": float(cohen_kappa_score(y, p, weights="linear")) if len(set(p)) > 1 or len(set(y)) > 1 else 0.0,
                     "within_one": float((np.abs(p - y) <= 1).mean()),
                     "confusion": confusion_matrix(y, p, labels=[0, 1, 2]).tolist()}
    return out
