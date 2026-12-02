"""Lexical relevance scorers R1 (TF-IDF cosine) and R2 (BM25) for (query, product-text) pairs (T-B2).

Both are computed *pairwise* (each query against its own product text) with corpus statistics
from the full product-text collection. BM25 is implemented on sparse matrices so that IDF and
document lengths come from the whole corpus (Robertson & Zaragoza, 2009).
"""

from __future__ import annotations

import numpy as np
from scipy import sparse
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

TOKEN = r"(?u)\b\w+\b"


def tfidf_scores(
    queries: list[str], product_texts: list[str], cfg: dict, corpus: list[str] | None = None
) -> np.ndarray:
    """Cosine similarity between each query and its paired product text."""
    vec = TfidfVectorizer(
        analyzer=cfg.get("analyzer", "word"),
        ngram_range=tuple(cfg.get("ngram_range", (1, 2))),
        sublinear_tf=cfg.get("sublinear_tf", True),
        min_df=cfg.get("min_df", 2),
        token_pattern=TOKEN,
    )
    corpus = list(dict.fromkeys(corpus or product_texts))
    vec.fit(corpus + list(dict.fromkeys(queries)))
    Q = vec.transform(queries)
    D = vec.transform(product_texts)
    return np.asarray(Q.multiply(D).sum(axis=1)).ravel()


def bm25_scores(
    queries: list[str], product_texts: list[str], cfg: dict, corpus: list[str] | None = None
) -> np.ndarray:
    """Raw BM25 score of each query against its paired product text."""
    k1, b = cfg.get("k1", 1.5), cfg.get("b", 0.75)
    cv = CountVectorizer(token_pattern=TOKEN, lowercase=True)
    corpus = list(dict.fromkeys(corpus or product_texts))
    C = cv.fit_transform(corpus)
    n_docs = C.shape[0]
    df = np.asarray((C > 0).sum(axis=0)).ravel()
    idf = np.log1p((n_docs - df + 0.5) / (df + 0.5))
    avgdl = C.sum() / n_docs
    D = cv.transform(product_texts).tocsr().astype(float)
    dl = np.asarray(D.sum(axis=1)).ravel()
    norm = k1 * (1 - b + b * dl / avgdl)
    D = D.tocoo()
    vals = D.data * (k1 + 1) / (D.data + norm[D.row])
    W = sparse.csr_matrix((vals * idf[D.col], (D.row, D.col)), shape=D.shape)
    Q = (cv.transform(queries) > 0).astype(float)
    return np.asarray(Q.multiply(W).sum(axis=1)).ravel()
