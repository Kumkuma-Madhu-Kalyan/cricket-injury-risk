import numpy as np
import pytest

from bowlrisk import synth
from bowlrisk.compare import dtw as D
from bowlrisk.events import detect


def test_dtw_zero_for_identical_and_small_for_a_slowed_copy():
    t = np.linspace(0, 1, 60)
    a = np.sin(2 * np.pi * t)
    slowed = np.sin(2 * np.pi * t ** 1.2)
    different = np.cos(2 * np.pi * t) * 2
    assert D.dtw(a, a)[0] == 0.0
    near, far = D.dtw(a, slowed)[0], D.dtw(a, different)[0]
    assert near < 0.25 * far
    assert near < float(np.mean(np.abs(a - slowed)))               # warping helps


def test_dtw_path_starts_and_ends_at_the_corners_and_handles_different_lengths():
    a, b = np.arange(20.0), np.arange(30.0) * 20 / 30
    cost, path = D.dtw(a, b, band=0.1)
    assert path[0] == (0, 0) and path[-1] == (19, 29) and cost < 1.0


def test_dtw_multicolumn_curves():
    t = np.linspace(0, 1, 40)
    a = np.stack([np.sin(t * 6), np.cos(t * 6)], axis=1)
    assert D.dtw(a, a)[0] == 0.0 and D.dtw(a, a[::-1].copy())[0] > 0.1


def _curve(**kw):
    spec = synth.Spec(view="back", **kw)
    seq, t = synth.delivery(spec)
    d = detect.Delivery(release=t["release"], ffc=t["ffc"], bfc=t["bfc"])
    return D.delivery_curve(seq, d, "back", "right")


def test_nearest_finds_the_delivery_with_a_similar_action():
    curves = [_curve(lat_ffc_deg=10, lat_rel_deg=20), _curve(lat_ffc_deg=11, lat_rel_deg=21),
              _curve(lat_ffc_deg=30, lat_rel_deg=55), _curve(lat_ffc_deg=-10, lat_rel_deg=-5)]
    found = D.nearest(curves, 0, k=3)
    assert found[0][0] == 1                                  # the 11/21 degree delivery is the closest to the 10/20 one
    assert [c for _, c in found] == sorted(c for _, c in found)


def test_side_view_curve_has_knee_and_trunk_columns_and_other_views_are_refused():
    seq, t = synth.delivery(synth.Spec(view="side"))
    d = detect.Delivery(release=t["release"], ffc=t["ffc"], bfc=t["bfc"])
    c = D.delivery_curve(seq, d, "side", "right", n=30)
    assert c.shape == (30, 2) and np.isfinite(c).all()
    with pytest.raises(ValueError):
        D.delivery_curve(seq, d, "other", "right")


