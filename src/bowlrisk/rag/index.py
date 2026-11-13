"""Store the cards as vectors in ChromaDB and find the ones that match an assessment."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from ._chroma_compat import ensure_chroma_importable

ensure_chroma_importable()
import chromadb  # noqa: E402
from chromadb.config import Settings  # noqa: E402

from .cards import Card


@dataclass
class Hit:
    id: str
    title: str
    source: str
    kind: str
    text: str
    limits: str
    injury_types: list[str]
    regions: list[str]
    distance: float


def _pack(items: list[str]) -> str:
    return "|" + "|".join(items) + "|" if items else ""


def _unpack(s: str) -> list[str]:
    return [x for x in s.split("|") if x]


class KnowledgeIndex:
    def __init__(self, path, embedder, name: str = "bowlrisk_kb"):
        self.client = chromadb.PersistentClient(path=str(path), settings=Settings(anonymized_telemetry=False))
        self.embedder, self.name = embedder, name

    @property
    def _col(self):
        return self.client.get_or_create_collection(self.name, configuration={"hnsw": {"space": "cosine"}})

    def count(self) -> int:
        return self._col.count()

    def build(self, cards: list[Card]) -> int:
        """Replace the whole collection with these cards."""
        try:
            self.client.delete_collection(self.name)
        except Exception:                                  # first build: nothing to delete
            pass
        col = self._col
        if cards:
            docs = [f"{c.title}. {c.body}" for c in cards]
            col.add(ids=[c.id for c in cards], documents=docs, embeddings=self.embedder.embed(docs),
                    metadatas=[{"title": c.title, "source": c.source, "kind": c.kind, "limits": c.limits, "body": c.body,
                                "injury_types": _pack(c.injury_types), "regions": _pack(c.regions)} for c in cards])
        return len(cards)

    def search(self, query: str, *, injury_types: list[str] | None = None, regions: list[str] | None = None,
               k: int = 4) -> list[Hit]:
        """Closest cards to `query`. If injury_types is given, only cards that list one of them; same for regions."""
        n = self.count()
        if n == 0:
            return []
        res = self._col.query(query_embeddings=self.embedder.embed([query]), n_results=min(n, max(k * 8, 40)))
        hits = []
        for cid, meta, dist in zip(res["ids"][0], res["metadatas"][0], res["distances"][0]):
            its, regs = _unpack(meta["injury_types"]), _unpack(meta["regions"])
            if injury_types is not None and not set(injury_types) & set(its):
                continue
            if regions is not None and not set(regions) & set(regs):
                continue
            hits.append(Hit(cid, meta["title"], meta["source"], meta["kind"], meta["body"], meta["limits"], its, regs, float(dist)))
        return hits[:k]


def retrieve_for(assessment: dict, index: KnowledgeIndex, *, k_per: int = 3, max_total: int = 6) -> list[Hit]:
    """Cards for every region that came out moderate or high. By injury type where the region has one,
    otherwise by region. Nothing flagged means nothing retrieved."""
    found: dict[str, Hit] = {}
    for rid, reg in assessment["regions"].items():
        if reg["level"] not in ("moderate", "high"):
            continue
        flagged = ", ".join(m.replace("_", " ") for m in reg["metrics"])
        if reg["injury_types"]:
            for it in reg["injury_types"]:
                for h in index.search(f"{it}. {flagged}", injury_types=[it], k=k_per):
                    found.setdefault(h.id, h)
        else:
            for h in index.search(f"{reg['label']}. {flagged}", regions=[rid], k=k_per):
                found.setdefault(h.id, h)
    return sorted(found.values(), key=lambda h: h.distance)[:max_total]


def ensure_index(cards: list[Card], chroma_dir, embedder, embedder_id: str) -> KnowledgeIndex:
    """Open the index, rebuilding it if the cards or the embedding model changed since it was built.

    Vectors from one embedding model cannot be searched with another, so the model's name is part of the stamp."""
    stamp = hashlib.sha256(("|".join(sorted(f"{c.id}:{c.title}:{c.body}:{c.injury_types}:{c.regions}" for c in cards))
                            + "||" + embedder_id).encode()).hexdigest()
    marker = Path(chroma_dir) / "stamp.txt"
    ix = KnowledgeIndex(chroma_dir, embedder)
    if not marker.exists() or marker.read_text() != stamp or ix.count() != len(cards):
        ix.build(cards)
        marker.write_text(stamp)
    return ix
