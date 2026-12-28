"""TF-IDF and BM25 for one (term, product text) pair, with the corpus statistics computed once.

`ppc_optimizer.relevance.tfidf` refits both vectorisers on the full ~29k-text corpus for every
call (about 5 s), which is right for batch scoring but slow for a live console. This module counts
the corpus once at start-up and then applies the same formulas to a single pair, giving the same
scores (checked by `check()` against the library functions):

- TF-IDF: sklearn's TfidfVectorizer as configured (word 1-2 grams, sublinear tf, min_df, smooth
  idf, l2 norm), fitted on corpus + the query, so the query's own n-grams count toward df.
- BM25: Robertson-Zaragoza on the corpus (k1, b), query terms as a binary set.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
from sklearn.feature_extraction.text import CountVectorizer

from ppc_optimizer.relevance.tfidf import TOKEN


class Lexical:
    def __init__(self, corpus: list[str], tfidf_cfg: dict, bm25_cfg: dict) -> None:
        corpus = list(dict.fromkeys(corpus))
        self.n = len(corpus)
        self.t = tfidf_cfg
        grams = CountVectorizer(analyzer=tfidf_cfg.get("analyzer", "word"), token_pattern=TOKEN,
                                ngram_range=tuple(tfidf_cfg.get("ngram_range", (1, 2))))  # fmt: skip
        X = grams.fit_transform(corpus)
        self.gram_df = dict(
            zip(grams.get_feature_names_out(), np.diff((X > 0).tocsc().indptr), strict=True)
        )
        self.grams = grams.build_analyzer()
        self.k1, self.b = bm25_cfg.get("k1", 1.5), bm25_cfg.get("b", 0.75)
        words = CountVectorizer(token_pattern=TOKEN, lowercase=True)
        C = words.fit_transform(corpus)
        df = np.diff((C > 0).tocsc().indptr)
        self.word_idf = dict(
            zip(
                words.get_feature_names_out(),
                np.log1p((self.n - df + 0.5) / (df + 0.5)),
                strict=True,
            )
        )
        self.avgdl = C.sum() / self.n
        self.words = words.build_analyzer()

    def tfidf(self, term: str, text: str) -> float:
        qg = Counter(self.grams(term))
        n, min_df, sub = self.n + 1, self.t.get("min_df", 2), self.t.get("sublinear_tf", True)

        def vec(counts: Counter) -> dict:
            v = {}
            for g, tf in counts.items():
                df = self.gram_df.get(g, 0) + (g in qg)
                if df >= min_df:
                    v[g] = (1 + np.log(tf) if sub else tf) * (np.log((1 + n) / (1 + df)) + 1)
            norm = np.sqrt(sum(x * x for x in v.values())) or 1.0
            return {g: x / norm for g, x in v.items()}

        q, d = vec(qg), vec(Counter(self.grams(text)))
        return float(sum(x * d[g] for g, x in q.items() if g in d))

    def bm25(self, term: str, text: str) -> float:
        tf = Counter(w for w in self.words(text) if w in self.word_idf)
        dl = sum(tf.values())
        norm = self.k1 * (1 - self.b + self.b * dl / self.avgdl)
        return float(sum(tf[w] * (self.k1 + 1) / (tf[w] + norm) * self.word_idf[w]
                         for w in set(self.words(term)) if w in tf))  # fmt: skip


def check(
    lex: Lexical, pairs: list[tuple[str, str]], tfidf_cfg: dict, bm25_cfg: dict, corpus
) -> tuple[float, float]:
    """Largest absolute difference from the library scorers over the given pairs."""
    from ppc_optimizer.relevance.tfidf import bm25_scores, tfidf_scores

    dt = max(abs(lex.tfidf(q, d) - tfidf_scores([q], [d], tfidf_cfg, corpus)[0]) for q, d in pairs)
    db = max(abs(lex.bm25(q, d) - bm25_scores([q], [d], bm25_cfg, corpus)[0]) for q, d in pairs)
    return dt, db
