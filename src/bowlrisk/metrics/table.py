"""One row per delivery: metrics, load index, and the bookkeeping the later steps need."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..events.detect import Delivery
from ..pose.types import PoseSeq
from .compute import ALL_METRICS, compute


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
        load = {"load_index": np.nan, "reliable": True, "note": ""}
        if with_load and r["ffc"] is not None:
            load = landing_load(seq, r["ffc"], r["hand"])
        rows.append({"clip_id": r["clip_id"], "delivery": r["delivery"], "bowler_id": m.get("bowler_id", ""),
                     "view": m.get("view", ""), "hand": r["hand"], "fps": seq.fps, "ffc_frame": r["ffc"],
                     **{k: res.values[k] for k in ALL_METRICS}, **({"load_index": load["load_index"]} if with_load else {}),
                     "flags": "; ".join(d.flags + res.flags + ([] if load["reliable"] else [load["note"]]))})
    return pd.DataFrame(rows)
