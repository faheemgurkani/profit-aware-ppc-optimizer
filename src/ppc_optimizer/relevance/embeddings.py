"""R3: Sentence-Transformers bi-encoder relevance (T-B3). Default: all-MiniLM-L6-v2."""

from __future__ import annotations

import numpy as np


def _device() -> str:
    import torch

    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def encode_unique(texts: list[str], model, batch_size: int) -> tuple[np.ndarray, dict[str, int]]:
    uniq = list(dict.fromkeys(texts))
    emb = model.encode(
        uniq,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=False,
        convert_to_numpy=True,
    )
    return emb, {t: i for i, t in enumerate(uniq)}


def embedding_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Cosine similarity of normalised embeddings for each (query, product text) pair."""
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(
        cfg.get("model", "sentence-transformers/all-MiniLM-L6-v2"), device=_device()
    )
    bs = cfg.get("batch_size", 128)
    qe, qi = encode_unique(queries, model, bs)
    pe, pi = encode_unique(product_texts, model, bs)
    q = qe[[qi[x] for x in queries]]
    p = pe[[pi[x] for x in product_texts]]
    return np.sum(q * p, axis=1)
