"""Check that searching the cards finds what you expect. Write the questions yourself, from what you know each card says.

evidence/kb_checks.yaml:

    - query: "lateral trunk flexion and bone stress"
      injury_types: ["lumbar bone stress injury (stress reaction or stress fracture)"]   # optional filter
      expect: [farhart2023-lateral-flexion]                                              # any of these in the top k counts
"""
from __future__ import annotations

from pathlib import Path

import yaml


def load_checks(path) -> list[dict]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or []
    for i, c in enumerate(raw):
        if "query" not in c or not c.get("expect"):
            raise ValueError(f"check {i + 1} needs a 'query' and a non-empty 'expect' list")
    return raw


def run_checks(index, checks: list[dict], k: int = 3) -> dict:
    rows = []
    for c in checks:
        hits = index.search(c["query"], injury_types=c.get("injury_types"), regions=c.get("regions"), k=k)
        ids = [h.id for h in hits]
        rank = next((i + 1 for i, x in enumerate(ids) if x in c["expect"]), None)
        rows.append({"query": c["query"], "expected": c["expect"], "top": ids, "rank": rank, "hit": rank is not None})
    n_hit = sum(r["hit"] for r in rows)
    return {"k": k, "n": len(rows), "hits": n_hit, "hit_rate": (n_hit / len(rows)) if rows else float("nan"), "rows": rows}
