"""T-A7/T-A10/T-A11: EB prior recovery, intervals, metrics."""

import numpy as np

from ppc_optimizer.evaluation.metrics import binomial_log_loss, brier_per_click
from ppc_optimizer.forecasting.baselines import eb_posterior, fit_beta_prior
from ppc_optimizer.forecasting.evaluate import rolling_origin_splits
from ppc_optimizer.forecasting.uncertainty import beta_interval, hybrid_interval


def test_fit_beta_prior_recovers_mean_and_strength():
    rng = np.random.default_rng(1)
    a, b = 3.0, 27.0
    theta = rng.beta(a, b, 20000)
    clicks = rng.integers(20, 200, 20000)
    orders = rng.binomial(clicks, theta)
    ah, bh = fit_beta_prior(orders, clicks)
    assert abs(ah / (ah + bh) - 0.1) < 0.005
    assert abs((ah + bh) - 30) / 30 < 0.10


def test_eb_posterior_shrinks_sparse_terms():
    a, b = eb_posterior(np.array([0, 0]), np.array([2, 200]), 2.0, 18.0)
    mean = a / (a + b)
    assert mean[0] > mean[1]  # 0/2 is shrunk far less towards zero than 0/200


def test_intervals_contain_point_and_narrow_with_data():
    lo1, hi1 = beta_interval(np.array([3.0]), np.array([27.0]), 0.8)
    lo2, hi2 = beta_interval(np.array([30.0]), np.array([270.0]), 0.8)
    assert hi2 - lo2 < hi1 - lo1
    lo, hi = hybrid_interval(np.array([0.2]), np.array([3.0]), np.array([27.0]), 0.8)
    assert lo[0] < 0.2 < hi[0]


def test_rolling_origin_splits_never_overlap_and_keep_holdout():
    folds, test = rolling_origin_splits(np.arange(25), n_folds=3, min_train_weeks=10, test_weeks=4)
    assert list(test) == [21, 22, 23, 24]
    for tr, va in folds:
        assert tr.max() < va.min() and va.max() < test.min()


def test_perfect_prediction_minimises_brier_and_log_loss():
    o, k = np.array([10.0]), np.array([100.0])
    assert binomial_log_loss(o, k, np.array([0.1])) < binomial_log_loss(o, k, np.array([0.2]))
    assert brier_per_click(o, k, np.array([0.1])) < brier_per_click(o, k, np.array([0.3]))
