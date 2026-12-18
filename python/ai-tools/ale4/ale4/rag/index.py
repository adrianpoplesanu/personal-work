"""Local embedding index over chunks: sentence-transformers + NumPy cosine similarity."""

from __future__ import annotations

import json
from typing import Callable

import numpy as np

from ale4.config import get_paths
from ale4.utils import read_jsonl

EmbedFn = Callable[[list[str]], np.ndarray]


def sentence_transformer_embedder(model_name: str) -> EmbedFn:
    model = None

    def embed(texts: list[str]) -> np.ndarray:
        nonlocal model
        if model is None:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(model_name)
        return model.encode(
            texts, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=len(texts) > 64
        ).astype(np.float32)

    return embed


class Retriever:
    def __init__(self, chunks: list[dict], embeddings: np.ndarray, embed_fn: EmbedFn):
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")
        self.chunks = chunks
        self.embeddings = embeddings
        self.embed_fn = embed_fn

    @classmethod
    def load(cls, cfg: dict) -> "Retriever | None":
        paths = get_paths(cfg)
        emb_path = paths.index_dir / "embeddings.npy"
        meta_path = paths.index_dir / "meta.json"
        if not emb_path.exists() or not meta_path.exists():
            return None
        meta = json.loads(meta_path.read_text())
        chunks = read_jsonl(paths.chunks)
        if [c["id"] for c in chunks] != meta["ids"]:
            print("Warning: chunks changed since the index was built; run `ale4 index` again. RAG disabled.")
            return None
        return cls(chunks, np.load(emb_path), sentence_transformer_embedder(meta["model"]))

    def search(self, query: str, k: int, exclude_ids: set[str] | frozenset = frozenset()) -> list[dict]:
        if k <= 0:
            return []
        scores = self.embeddings @ self.embed_fn([query])[0]
        results = []
        for i in np.argsort(-scores):
            chunk = self.chunks[i]
            if chunk["id"] in exclude_ids:
                continue
            results.append({**chunk, "score": float(scores[i])})
            if len(results) == k:
                break
        return results


def build_index(cfg: dict) -> None:
    paths = get_paths(cfg)
    chunks = read_jsonl(paths.chunks)
    if not chunks:
        raise FileNotFoundError(f"No chunks at {paths.chunks}; run `ale4 ingest` first.")
    model_name = cfg["rag"]["embedding_model"]
    embeddings = sentence_transformer_embedder(model_name)([c["text"] for c in chunks])
    paths.index_dir.mkdir(parents=True, exist_ok=True)
    np.save(paths.index_dir / "embeddings.npy", embeddings)
    (paths.index_dir / "meta.json").write_text(
        json.dumps({"model": model_name, "ids": [c["id"] for c in chunks]})
    )
    print(f"Indexed {len(chunks)} chunks ({embeddings.shape[1]}-dim) -> {paths.index_dir}")
