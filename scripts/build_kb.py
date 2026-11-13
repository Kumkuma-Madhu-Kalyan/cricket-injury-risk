"""Check the knowledge-base cards, build the search index, and test that searching finds what you expect.

    python scripts/build_kb.py                         check cards, build the index with the Ollama embedding model
    python scripts/build_kb.py --hash                  build with plain word matching instead (no Ollama needed)
    python scripts/build_kb.py --query "front knee landing"      try a search
    python scripts/build_kb.py --for-bowler bowler1              which cards would the coach get for this bowler (needs reports/bowler_summary.json)
Reads evidence/kb/*.md, evidence/sources.csv, evidence/regions.yaml, and (if present) evidence/kb_checks.yaml.
"""
import argparse
from pathlib import Path

import pandas as pd

from bowlrisk.config import load_config
from bowlrisk.rag import cards, embed, evaluate, index
from bowlrisk.risk import score

ap = argparse.ArgumentParser()
ap.add_argument("--hash", action="store_true")
ap.add_argument("--query")
ap.add_argument("--for-bowler")
a = ap.parse_args()
cfg = load_config()
regions = score.load_regions(cfg.regions)
ids = set(pd.read_csv(cfg.sources)["source_id"]) if Path(cfg.sources).exists() else None
if ids is None:
    print(f"warning: {cfg.sources} not found, so card sources are not checked")
cs, problems = cards.load_cards(cfg.kb_dir, ids, set(regions))
print(f"{len(cs)} cards passed; {len(problems)} problem(s)")
for p in problems:
    print("  -", p)
by_type = {}
for c in cs:
    for t in c.injury_types or ["(region only)"]:
        by_type[t] = by_type.get(t, 0) + 1
print("cards per injury type:", by_type or "none")
if not cs:
    raise SystemExit("no cards to index")
emb, eid = (embed.HashEmbedder(), "hash") if a.hash else (embed.OllamaEmbedder(cfg.embed_model), f"ollama:{cfg.embed_model}")
ix = index.ensure_index(cs, cfg.chroma_dir, emb, eid)
print(f"index ready: {ix.count()} cards, embedder {eid}")
if a.query:
    for h in ix.search(a.query, k=5):
        print(f"  {h.distance:.3f}  {h.id}: {h.title}")
if a.for_bowler:
    import json
    summary = json.loads(Path("reports/bowler_summary.json").read_text())
    if a.for_bowler not in summary:
        raise SystemExit(f"no bowler '{a.for_bowler}' in reports/bowler_summary.json; have: {', '.join(summary)}")
    hits = index.retrieve_for(summary[a.for_bowler], ix)
    print(f"\ncards the coach would get for {a.for_bowler}: {len(hits)}")
    for h in hits:
        print(f"  {h.distance:.3f}  {h.id} ({h.kind}): {h.title}")
checks = Path("evidence/kb_checks.yaml")
if checks.exists():
    res = evaluate.run_checks(ix, evaluate.load_checks(checks))
    print(f"\nsearch checks: {res['hits']} of {res['n']} found an expected card in the top {res['k']}")
    for r in res["rows"]:
        if not r["hit"]:
            print(f"  MISSED: {r['query']!r} expected {r['expected']} got {r['top']}")
