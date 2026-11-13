"""Gate 3 helper: run the app's analysis function (analyse.analyse_video) on real clips and time it.
    python scripts/gate3_check.py clip_id [clip_id ...]
The app itself is tested separately in the browser (reports/gate3_screens)."""
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

from bowlrisk import analyse
from bowlrisk.config import load_config
from bowlrisk.ingest import manifest
from bowlrisk.risk import score

cfg = load_config()
specs, regions = score.load_specs(cfg.thresholds), score.load_regions(cfg.regions)
rows = {r["clip_id"]: r for r in manifest.read("data/manifest.csv")}
ds = pd.read_csv(cfg.dataset_metrics)
for clip in sys.argv[1:]:
    t0 = time.time()
    r = analyse.analyse_video(Path("data/interim/clips") / f"{clip}.mp4", "back", rows[clip]["bowler_hand"], pose_model=cfg.pose_model,
                              model_name=cfg.pose_model_name, specs=specs, regions=regions, out_dir=tempfile.mkdtemp(),
                              clip_id="upload", bowler_id="test", dataset=ds)
    a = r["assessment"]
    print(clip, f"{time.time() - t0:.1f} s", "ok" if r["ok"] else r["reason"], "| deliveries", r.get("n_deliveries"),
          "| overall", a and a["overall"], "score", a and a["score"], "conf", a and a["confidence"])
