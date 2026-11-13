"""Turn text into vectors. Two choices: a local model through Ollama, or a plain word-hashing fallback."""
from __future__ import annotations

import hashlib
import re

import numpy as np


def _unit(v: np.ndarray) -> list[float]:
    n = np.linalg.norm(v)
    return (v / n if n else v).tolist()


class HashEmbedder:
    """No model, no download. Texts that share words land close together. Good enough for tests and as a fallback,
    but it knows nothing about meaning ('hip' and 'pelvis' are unrelated to it)."""

    def __init__(self, dim: int = 384):
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = np.zeros(self.dim)
            for w in re.findall(r"[a-z0-9]+", t.lower()):
                h = int(hashlib.md5(w.encode()).hexdigest(), 16)
                v[h % self.dim] += 1.0 if (h >> 64) % 2 else -1.0
            out.append(_unit(v))
        return out


class OllamaEmbedder:
    """Embeddings from a local model served by Ollama, e.g. 'nomic-embed-text' (run: ollama pull nomic-embed-text)."""

    def __init__(self, model: str = "nomic-embed-text", host: str | None = None, client=None):
        if client is None:
            import ollama
            client = ollama.Client(host=host) if host else ollama.Client()
        self.client, self.model = client, model

    def embed(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embed(model=self.model, input=list(texts))
        vecs = resp["embeddings"] if isinstance(resp, dict) else resp.embeddings
        return [_unit(np.asarray(v, float)) for v in vecs]
