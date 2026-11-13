"""How often does the local model write a plan that passes the checks? Run it on your own scored clips.

    python scripts/coach_audit.py            (needs Ollama running with your model, evidence/kb and evidence/exercise_library.yaml)

Writes reports/coach_audit.csv: one row per clip, with the number of attempts, whether the library fallback was used and why.
"""
from pathlib import Path

import pandas as pd

from bowlrisk import analyse
from bowlrisk.coach import library as exlib
from bowlrisk.coach import llm, plan
from bowlrisk.config import load_config
from bowlrisk.rag import cards, embed, index
from bowlrisk.risk import batch, score

cfg = load_config()
specs, regions = score.load_specs(cfg.thresholds), score.load_regions(cfg.regions)
df = pd.read_csv(cfg.dataset_metrics)
ids = set(pd.read_csv(cfg.sources)["source_id"])
cs, problems = cards.load_cards(cfg.kb_dir, ids, set(regions))
exercises, lib_problems = exlib.load_library(cfg.exercise_library, ids, set(regions))
print("card problems:", problems or "none", "| library problems:", lib_problems or "none")
chat = llm.OllamaChat(cfg.llm_model)
ok, msg = chat.check()
print(msg)
if not ok:
    raise SystemExit(1)
ix = index.ensure_index(cs, cfg.chroma_dir, embed.OllamaEmbedder(cfg.embed_model), f"ollama:{cfg.embed_model}")
rows = []
for clip, g in df.groupby("clip_id"):
    a = batch.bowler_summary(g.assign(bowler_id=clip), specs, regions)[clip]
    hits = index.retrieve_for(a, ix)
    res = plan.make_plan(a, hits, exercises, chat)
    rows.append({"clip_id": clip, "overall": a["overall"], "n_hits": len(hits), "tries": res["tries"], "source": res["source"],
                 "first_try_ok": res["source"] == "llm" and res["tries"] == 1, "problems": " | ".join(res["problems"])[:300]})
    print(rows[-1])
out = pd.DataFrame(rows)
out.to_csv("reports/coach_audit.csv", index=False)
print(f"\nplan passed on the first try for {int(out['first_try_ok'].sum())} of {len(out)} clips; "
      f"fell back to the library for {int((out['source'] == 'fallback').sum())}")
