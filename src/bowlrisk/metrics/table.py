"""One row per delivery: metrics, load index, and the bookkeeping the later steps need."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..events.detect import Delivery
from ..pose.types import PoseSeq
from .compute import ALL_METRICS, compute


def _delivery_no(clip_id: str, fallback) -> int:
    """Delivery number from names like bowler_delivery_03; otherwise the order within the clip."""
    tail = clip_id.rsplit("_", 1)[-1]
    return int(tail) if tail.isdigit() else int(fallback)


def build_table(records: list[dict], manifest: dict[str, dict], *, with_load: bool = False) -> pd.DataFrame:
    """records come from events.batch.extract_clip; manifest maps clip_id to its manifest row.

    with_load adds the landing-load index from M9.
    """
    if with_load:
        from ..load.proxy import landing_load
    rows = []
    for r in records:
        m = manifest[r["clip_id"]]
        seq = PoseSeq.load(r["pose_file"])
        d = Delivery(release=r["release"], ffc=r["ffc"], bfc=r["bfc"], flags=list(r["flags"]))
        res = compute(seq, d, m.get("view", "other"), r["hand"])
        # M8: an unreliable release (arm never overhead, or release before front-foot contact) means every metric
        # read at release or timed from release is dropped, instead of reporting a number we do not trust
        release_ok = not any(("arm below" in f) or ("release before" in f) for f in d.flags)
        if r["ffc"] is not None and not (-1 <= (r["release"] - r["ffc"]) <= 10):
            release_ok = False                      # release more than 1 frame before or 10 frames after contact
            res.flags.append("release-to-contact gap implausible")
        if not release_ok:
            res.values["lat_flex_release_deg"] = float("nan")
            res.values["ffc_to_release_ms"] = float("nan")
            res.flags.append("release unreliable: release metrics skipped")
        load = {"load_index": np.nan, "reliable": True, "note": ""}
        if with_load and r["ffc"] is not None:
            load = landing_load(seq, r["ffc"], r["hand"])
        rows.append({"clip_id": r["clip_id"], "delivery": r["delivery"], "bowler_id": m.get("bowler_id", ""),
                     "bowler_name": m.get("bowler_name", ""), "delivery_no": _delivery_no(r["clip_id"], r["delivery"]),
                     "bfc_frame": r["bfc"], "release_frame": r["release"], "release_ok": release_ok,
                     "view": m.get("view", ""), "hand": r["hand"], "fps": seq.fps, "ffc_frame": r["ffc"],
                     **{k: res.values[k] for k in ALL_METRICS}, **({"load_index": load["load_index"],
                    "load_ok": bool(np.isfinite(load["load_index"]) and 0.5 <= load["load_index"] <= 6.0)} if with_load else {}),
                     "flags": "; ".join(d.flags + res.flags + ([] if load["reliable"] else [load["note"]]))})
    return pd.DataFrame(rows)
