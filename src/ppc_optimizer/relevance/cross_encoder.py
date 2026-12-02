"""R4: optional cross-encoder relevance (T-B4) — upper-bound reference, slow on CPU."""

from __future__ import annotations

import numpy as np

from ppc_optimizer.relevance.embeddings import _device


def cross_encoder_scores(queries: list[str], product_texts: list[str], cfg: dict) -> np.ndarray:
    """Raw relevance logits from a MS-MARCO cross-encoder for each pair."""
    from sentence_transformers import CrossEncoder

    model = CrossEncoder(
        cfg.get("model", "cross-encoder/ms-marco-MiniLM-L-6-v2"), device=_device(), max_length=256
    )
    return np.asarray(
        model.predict(
            list(zip(queries, product_texts, strict=True)),
            batch_size=cfg.get("batch_size", 64),
            show_progress_bar=False,
        ),
        dtype=float,
    )
