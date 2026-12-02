"""Relevance evaluation: P/R/F1, macro-F1, PR-AUC, ROC-AUC with query-bootstrap CIs, McNemar,
per-ESCI-class error analysis, and inter-annotator agreement (T-B5, T-B6)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_fscore_support,
    roc_auc_score,
)


def _point_metrics(y: np.ndarray, s: np.ndarray, thr: float) -> dict:
    pred = s >= thr
    p, r, f, _ = precision_recall_fscore_support(y, pred, labels=[1, 0], zero_division=0)
    return {
        "precision_rel": p[0], "recall_rel": r[0], "f1_rel": f[0],
        "precision_irr": p[1], "recall_irr": r[1], "f1_irr": f[1],
        "macro_f1": f1_score(y, pred, average="macro"),
        "pr_auc": average_precision_score(y, s),
        "roc_auc": roc_auc_score(y, s),
    }  # fmt: skip


def evaluate_relevance(
    scores: dict[str, np.ndarray],
    labels: np.ndarray,
    thresholds: dict[str, float],
    groups: np.ndarray | None = None,
    reps: int = 1000,
    seed: int = 42,
) -> pd.DataFrame:
    """Metrics table per scorer; 95 % CIs from bootstrap over query groups when given."""
    rows = []
    rng = np.random.default_rng(seed)
    if groups is not None:
        uniq, inv = np.unique(groups, return_inverse=True)
        members = pd.Series(np.arange(len(groups))).groupby(inv).apply(np.array).to_list()
        boot_idx = [
            np.concatenate([members[g] for g in rng.integers(0, len(uniq), len(uniq))])
            for _ in range(reps)
        ]
    for name, s in scores.items():
        m = _point_metrics(labels, s, thresholds[name])
        row = {"scorer": name, "threshold": thresholds[name], **m}
        if groups is not None:
            bm = np.array(
                [
                    [
                        f1_score(labels[i], s[i] >= thresholds[name], average="macro"),
                        average_precision_score(labels[i], s[i]),
                    ]
                    for i in boot_idx
                ]
            )
            row["macro_f1_ci"] = (
                f"[{np.quantile(bm[:, 0], 0.025):.3f}, {np.quantile(bm[:, 0], 0.975):.3f}]"
            )
            row["pr_auc_ci"] = (
                f"[{np.quantile(bm[:, 1], 0.025):.3f}, {np.quantile(bm[:, 1], 0.975):.3f}]"
            )
        rows.append(row)
    return pd.DataFrame(rows)


def mcnemar(y: np.ndarray, pred_a: np.ndarray, pred_b: np.ndarray) -> dict:
    """Exact McNemar test on paired correct/incorrect decisions."""
    ca, cb = pred_a == y, pred_b == y
    b = int(np.sum(ca & ~cb))
    c = int(np.sum(~ca & cb))
    p = stats.binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
    return {"a_only_correct": b, "b_only_correct": c, "p_value": float(p)}


def per_class_positive_rate(
    esci_label: np.ndarray, scores: dict[str, np.ndarray], thresholds: dict[str, float]
) -> pd.DataFrame:
    """Share predicted *relevant* within each ESCI class (E/S should be high, C/I low)."""
    out = {
        name: pd.Series(s >= thresholds[name]).groupby(esci_label).mean()
        for name, s in scores.items()
    }
    return pd.DataFrame(out).T.reindex(columns=["E", "S", "C", "I"])


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float:
    a, b = np.asarray(a), np.asarray(b)
    cats = np.union1d(a, b)
    po = np.mean(a == b)
    pe = sum(np.mean(a == c) * np.mean(b == c) for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def fleiss_kappa(ratings: np.ndarray) -> float:
    """Fleiss' kappa for an (items × categories) matrix of rater counts."""
    r = np.asarray(ratings, float)
    n = r.sum(axis=1)[0]
    p_j = r.sum(axis=0) / r.sum()
    p_i = (np.sum(r**2, axis=1) - n) / (n * (n - 1))
    pbar, pe = p_i.mean(), np.sum(p_j**2)
    return float((pbar - pe) / (1 - pe)) if pe < 1 else 1.0
