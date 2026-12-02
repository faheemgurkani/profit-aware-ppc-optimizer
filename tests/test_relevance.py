"""T-B2/T-B5: lexical scorers, calibration, agreement statistics."""

import numpy as np

from ppc_optimizer.relevance.evaluate import cohen_kappa, fleiss_kappa
from ppc_optimizer.relevance.tfidf import bm25_scores, tfidf_scores
from ppc_optimizer.relevance.thresholds import PlattCalibrator, tune_threshold

Q = ["wireless earbuds", "wireless earbuds", "kids bicycle"]
T = [
    "Anker wireless earbuds bluetooth",
    "Kids bicycle 16 inch with training wheels",
    "Kids bicycle 16 inch with training wheels",
]


def test_lexical_scores_rank_matching_pairs_higher():
    for f in (tfidf_scores, bm25_scores):
        s = f(Q, T, {"min_df": 1})
        assert s[0] > s[1] and s[2] > s[1]


def test_calibration_outputs_probabilities_and_threshold_in_range():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 500)
    raw = y + rng.normal(0, 0.8, 500)
    p = PlattCalibrator().fit(raw, y).transform(raw)
    assert ((p >= 0) & (p <= 1)).all()
    thr = tune_threshold(p, y)
    assert 0 < thr < 1


def test_kappa_statistics():
    a = np.array([1, 1, 0, 0, 1])
    assert cohen_kappa(a, a) == 1.0
    ratings = np.array([[3, 0], [0, 3], [3, 0], [0, 3]])
    assert fleiss_kappa(ratings) == 1.0
