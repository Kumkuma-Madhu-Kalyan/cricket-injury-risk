"""How often does the local model write a plan that passes the checks? Runs on the real scored deliveries.

    python scripts/coach_audit.py [--all] [--limit N]

Needs Ollama running with the model, evidence/kb and evidence/exercise_library.yaml.
By default only deliveries whose overall level is moderate or high are used (the others have no flagged region, so no
model plan is needed); --all adds the low ones. Assessments come from data/processed/scores_detail.json (M10).
Writes reports/coach_audit.csv: one row per delivery with attempts, source (llm or fallback), seconds, and the problems."""
import argparse
import json
import time

import pandas as pd

from bowlrisk.coach import library as exlib
from bowlrisk.coach import llm, plan
from bowlrisk.config import load_config
from bowlrisk.rag import cards, embed, index
from bowlrisk.risk import score

ap = argparse.ArgumentParser()
ap.add_argument("--all", action="store_true")
ap.add_argument("--limit", type=int)
ap.add_argument("--low", type=int, default=0, help="also audit this many low-level deliveries (evenly spread)")
a = ap.parse_args()
cfg = load_config()
regions = score.load_regions(cfg.regions)
ids = set(pd.read_csv(cfg.sources)["source_id"])
cs, problems = cards.load_cards(cfg.kb_dir, ids, set(regions))
exercises, lib_problems = exlib.load_library(cfg.exercise_library, ids, set(regions))
print("card problems:", problems or "none", "| library problems:", lib_problems or "none", f"| {len(exercises)} exercises")
chat = llm.OllamaChat(cfg.llm_model)
ok, msg = chat.check()
print(msg)
if not ok:
    raise SystemExit(1)
ix = index.ensure_index(cs, cfg.chroma_dir, embed.OllamaEmbedder(cfg.embed_model), f"ollama:{cfg.embed_model}")
detail = json.load(open("data/processed/scores_detail.json"))
items = []
for r in detail:
    d = json.loads(r["detail"]) if isinstance(r["detail"], str) else r["detail"]
    if d["overall"] in ("moderate", "high") or (a.all and d["overall"] == "low"):
        items.append((r["clip_id"], d))
if a.low:
    lows = [(r["clip_id"], (json.loads(r["detail"]) if isinstance(r["detail"], str) else r["detail"])) for r in detail]
    lows = [x for x in lows if x[1]["overall"] == "low"]
    step = max(1, len(lows) // a.low)
    items += lows[::step][: a.low]
if a.limit:
    items = items[: a.limit]
print(f"{len(items)} deliveries to plan")
rows = []
for clip, d in items:
    hits = index.retrieve_for(d, ix)
    t0 = time.time()
    res = plan.make_plan(d, hits, exercises, chat)
    rows.append({"clip_id": clip, "overall": d["overall"], "n_hits": len(hits), "tries": res["tries"], "source": res["source"],
                 "first_try_ok": res["source"] == "llm" and res["tries"] == 1, "seconds": round(time.time() - t0, 1),
                 "problems": " | ".join(res["problems"])[:300]})
    print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv("reports/coach_audit.csv", index=False)
out = pd.DataFrame(rows)
print(f"\n{len(out)} plans: valid on the first try {int(out['first_try_ok'].sum())}; valid within 3 tries {int((out['source'] == 'llm').sum())}; "
      f"fell back to the library {int((out['source'] == 'fallback').sum())}; median {out['seconds'].median():.0f} s per plan")
