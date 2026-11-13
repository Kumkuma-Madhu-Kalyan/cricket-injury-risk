"""Indicative technique-risk pattern from the delivery metrics.

This is NOT a probability of injury. It orders deliveries by how far their measured technique
sits toward patterns that some studies link with injury. Every rule lives in
evidence/thresholds.yaml and evidence/regions.yaml, so you can read it and change it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import yaml

GRADE_WEIGHT = {"A": 1.0, "B": 0.6, "C": 0.2}   # my choice: how much a metric counts, by evidence grade
LEVELS = ["low", "moderate", "high"]
POINTS = {"low": 0, "moderate": 1, "high": 2}
REGION_CUTS = (1 / 3, 2 / 3)                   # my choice: region index below 1/3 low, below 2/3 moderate
PERCENTILES = (50, 80)                         # used only where a metric has no sourced bands
MIN_REFERENCE = 10                             # deliveries needed before a percentile means anything
MIN_DELIVERIES_FOR_MEDIUM = 5                  # my choice: fewer deliveries than this and confidence stays low
ROUND_TO = 5                                   # the 0-100 score is rounded: more digits would be false precision


@dataclass
class MetricSpec:
    name: str
    region: str
    direction: str = "none"                    # higher_riskier | lower_riskier | none
    evidence: str = "C"
    bands: dict | None = None                  # {"low": [lo, hi], "moderate": [...], "high": [...]}
    margin: float = 0.0                        # distance to a band edge that counts as borderline
    reference: str = "dataset"                 # for percentile fallback: dataset | bowler
    sources: list = field(default_factory=list)


def _clean_bands(bands) -> dict | None:
    if not bands:
        return None
    try:
        out = {k: [float(x) for x in bands[k]] for k in LEVELS}
    except (KeyError, TypeError, ValueError):   # a missing level or a null counts as "not filled in yet"
        return None
    return out


def load_specs(path) -> dict[str, MetricSpec]:
    raw = yaml.safe_load(open(path, encoding="utf-8")) or {}
    specs = {}
    for name, d in raw.items():
        if not isinstance(d, dict) or "region" not in d:   # skips the 'will_not_use' notes and half-written blocks
            continue
        margin = max(d.get("angle_error_deg") or 0.0, 0.5 * (d.get("timing_uncertainty") or 0.0))
        specs[name] = MetricSpec(name, d["region"], d.get("direction", "none"), d.get("evidence", "C"),
                                 _clean_bands(d.get("bands")), float(margin), d.get("reference", "dataset"),
                                 d.get("sources") or [])
    return specs


def load_regions(path) -> dict:
    return yaml.safe_load(open(path, encoding="utf-8")) or {}


def _from_bands(value: float, bands: dict, margin: float):
    """Work out the level from the bands. A value exactly on an edge goes to the riskier band.
    A value beyond the whole scale takes the nearest end band (so 95 on a 0-90 scale is still 'high').
    Bands may run upwards (low first) or downwards (for a 'lower is riskier' metric such as a stiff knee)."""
    edges = [bands["moderate"][0], bands["high"][0]]           # the two cut points
    if edges[0] > edges[1]:                                    # bands listed from riskiest to safest
        edges = [bands["moderate"][1], bands["high"][1]]
        level = "low" if value > edges[0] else "moderate" if value > edges[1] else "high"
    else:
        level = "low" if value < edges[0] else "moderate" if value < edges[1] else "high"
    return level, min(abs(value - e) for e in edges) <= margin


def _from_percentiles(value: float, ref: np.ndarray, direction: str, margin: float):
    sign = -1.0 if direction == "lower_riskier" else 1.0
    ref, v = sign * ref[np.isfinite(ref)], sign * value
    if len(ref) < MIN_REFERENCE:
        return None, False
    cuts = np.percentile(ref, PERCENTILES)
    level = "low" if v < cuts[0] else "moderate" if v < cuts[1] else "high"
    return level, bool(np.min(np.abs(v - cuts)) <= margin)


def metric_level(value, spec: MetricSpec, reference: np.ndarray | None = None):
    """Return (level or None, basis, borderline). basis is 'bands', 'percentile' or 'none'."""
    if value is None or not math.isfinite(value):
        return None, "none", False
    if spec.bands:
        level, border = _from_bands(value, spec.bands, spec.margin)
        return level, "bands", border
    if spec.direction in ("higher_riskier", "lower_riskier") and reference is not None:
        level, border = _from_percentiles(value, np.asarray(reference, float), spec.direction, spec.margin)
        if level:
            return level, "percentile", border
    return None, "none", False


def _region_level(index: float) -> str:
    return LEVELS[0] if index < REGION_CUTS[0] else LEVELS[1] if index < REGION_CUTS[1] else LEVELS[2]


def assess(values: dict, specs: dict[str, MetricSpec], regions: dict,
           references: dict[str, np.ndarray] | None = None, *, fps: float | None = None,
           n_deliveries: int | None = None) -> dict:
    """Assess one delivery (leave n_deliveries out), or the medians over n_deliveries deliveries."""
    references = references or {}
    metrics, per_region = {}, {r: [] for r in regions}
    for name, spec in specs.items():
        v = values.get(name)
        v = None if v is None or not math.isfinite(v) else float(v)
        level, basis, border = metric_level(v, spec, references.get(name))
        metrics[name] = {"value": v, "level": level, "basis": basis, "borderline": border,
                         "evidence": spec.evidence, "region": spec.region}
        if level and spec.region in per_region:
            per_region[spec.region].append((spec, level))

    out, notes = {}, []
    for rid, cfg in regions.items():
        items = per_region[rid]
        e = {"label": cfg.get("label", rid), "index": None, "level": None, "n_scored": len(items),
             "capped": False, "injury_types": [], "metrics": [s.name for s, _ in items]}
        if items:
            w = np.array([GRADE_WEIGHT[s.evidence] for s, _ in items])
            p = np.array([POINTS[l] for _, l in items], float)
            e["index"] = float((w * p).sum() / (2 * w.sum()))
            level = _region_level(e["index"])
            if level == "high" and not any(l == "high" and s.evidence in ("A", "B") for s, l in items):
                level, e["capped"] = "moderate", True       # only grade C metrics are high: not enough to say high
                notes.append(f"{e['label']}: held at moderate, because no grade A or B metric is high")
            e["level"] = level
            if level != "low":
                e["injury_types"] = list(cfg.get("injury_types") or [])
        out[rid] = e

    scored = [e for e in out.values() if e["level"]]
    n_scored = sum(e["n_scored"] for e in scored)
    n_border = sum(m["borderline"] for m in metrics.values() if m["level"])
    n_rel = sum(m["basis"] == "percentile" for m in metrics.values() if m["level"])
    relative = n_rel > 0
    low_fps = fps is not None and fps < 50
    top = max((e["index"] for e in scored), default=None)
    if relative:
        notes.append("some levels are relative to your own data (percentiles), not sourced cut-offs")
    if low_fps:
        notes.append("frame rate below 50: event timing is coarse")
    few = n_deliveries is not None and n_deliveries < MIN_DELIVERIES_FOR_MEDIUM
    if few:
        notes.append(f"only {n_deliveries} deliveries: a pattern needs at least {MIN_DELIVERIES_FOR_MEDIUM}")
    # confidence is low when few metrics were scored, the frame rate is low, or half or more of the scored
    # metrics are only relative (percentile) or sit near a band edge, or there are few deliveries. It is never higher than "medium".
    n_levels = sum(1 for m in metrics.values() if m["level"])
    half = lambda n: n_levels > 0 and n / n_levels >= 0.5                           # noqa: E731
    confidence = "low" if (n_scored < 3 or low_fps or few or half(n_rel) or half(n_border)) else "medium"
    return {"metrics": metrics, "regions": out,
            "overall": max((e["level"] for e in scored), key=LEVELS.index) if scored else None,
            "score": None if top is None else int(ROUND_TO * round(100 * top / ROUND_TO)),
            "confidence": confidence, "relative": relative, "notes": notes,
            "disclaimer": "Indicative technique pattern, not a diagnosis and not a probability of injury."}
