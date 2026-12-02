"""Relevance experiment and simulator-term scoring (T-B1, T-B5, T-B7).

1. ESCI subset (US, small, fixed-seed query sample) with a query-grouped 70/15/15 split.
2. Raw scores for R1 TF-IDF, R2 BM25, R3 MiniLM (+ R4 cross-encoder on a subsample, R5 hybrid).
3. Platt calibration and macro-F1 threshold on val; metrics with query-bootstrap CIs on test.
4. The best scorer on *val* macro-F1 scores every (simulator term, product) pair.
"""

from __future__ import annotations

import pickle
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ppc_optimizer.data.esci_loader import load_examples, load_products, product_text
from ppc_optimizer.paths import MODELS, PROCESSED
from ppc_optimizer.relevance.cross_encoder import cross_encoder_scores
from ppc_optimizer.relevance.embeddings import embedding_scores
from ppc_optimizer.relevance.evaluate import evaluate_relevance, mcnemar, per_class_positive_rate
from ppc_optimizer.relevance.tfidf import bm25_scores, tfidf_scores
from ppc_optimizer.relevance.thresholds import PlattCalibrator, tune_threshold

BASE_SCORERS = ["R1_tfidf", "R2_bm25", "R3_minilm"]


def prepare_esci_split(cfg: dict) -> pd.DataFrame:
    path = PROCESSED / "esci_relevance.parquet"
    if path.exists():
        return pd.read_parquet(path)
    e = cfg["esci"]
    ex = load_examples(version=e["version"], locale=e["locale"])
    rng = np.random.default_rng(cfg["seed"])
    qids = ex["query_id"].unique()
    qids = rng.choice(qids, size=min(e["sample_queries"], len(qids)), replace=False)
    ex = ex[ex["query_id"].isin(qids)].copy()
    perm = rng.permutation(qids)
    n = len(perm)
    s = e["split"]
    cut1, cut2 = int(s["train"] * n), int((s["train"] + s["val"]) * n)
    split = {
        q: ("train" if i < cut1 else "val" if i < cut2 else "test") for i, q in enumerate(perm)
    }
    ex["rel_split"] = ex["query_id"].map(split)
    prods = load_products(locale=e["locale"], product_ids=ex["product_id"].unique().tolist())
    prods["text"] = product_text(prods)
    ex = ex.merge(prods[["product_id", "text", "product_title"]], on="product_id", how="inner")
    ex["label"] = ex["esci_label"].map(e["label_map"]).astype(int)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    ex.to_parquet(path, index=False)
    return ex


def raw_scores(
    df: pd.DataFrame, cfg: dict, corpus: list[str] | None = None
) -> tuple[dict[str, np.ndarray], dict[str, float]]:
    q, t = df["query"].tolist(), df["text"].tolist()
    m = cfg["models"]
    out, secs = {}, {}
    for name, fn, _c in [
        ("R1_tfidf", lambda: tfidf_scores(q, t, m["tfidf"], corpus), None),
        ("R2_bm25", lambda: bm25_scores(q, t, m["bm25"], corpus), None),
        ("R3_minilm", lambda: embedding_scores(q, t, m["bi_encoder"]), None),
    ]:
        t0 = time.perf_counter()
        out[name] = fn()
        secs[name] = time.perf_counter() - t0
    return out, secs


def run_relevance_experiment(cfg: dict) -> dict:
    df = prepare_esci_split(cfg)
    df = df[df["rel_split"].isin(["val", "test"])].reset_index(drop=True)
    corpus = df["text"].drop_duplicates().tolist()
    raw, secs = raw_scores(df, cfg, corpus)
    val = (df["rel_split"] == "val").to_numpy()
    test = ~val
    y = df["label"].to_numpy()
    cal, thr, cal_scores = {}, {}, {}
    for name, s in raw.items():
        cal[name] = PlattCalibrator().fit(s[val], y[val])
        cal_scores[name] = cal[name].transform(s)
        thr[name] = tune_threshold(cal_scores[name][val], y[val])
    # R5 hybrid: logistic regression on the three raw scores, fitted on val
    Xh = np.column_stack([raw[n] for n in BASE_SCORERS])
    hyb = LogisticRegression(max_iter=1000).fit(Xh[val], y[val])
    cal_scores["R5_hybrid"] = hyb.predict_proba(Xh)[:, 1]
    thr["R5_hybrid"] = tune_threshold(cal_scores["R5_hybrid"][val], y[val])

    # R4 cross-encoder on a fixed subsample (val for calibration, test for evaluation)
    ce_cfg = cfg["models"]["cross_encoder"]
    ce_result = None
    if ce_cfg.get("enabled", False):
        rng = np.random.default_rng(cfg["seed"])
        sub_q = {
            sp: rng.choice(
                df.loc[df["rel_split"] == sp, "query_id"].unique(),
                ce_cfg.get("n_queries", 300),
                replace=False,
            )
            for sp in ("val", "test")
        }
        sub = df["query_id"].isin(np.concatenate(list(sub_q.values()))).to_numpy()
        t0 = time.perf_counter()
        ce = cross_encoder_scores(
            df.loc[sub, "query"].tolist(), df.loc[sub, "text"].tolist(), ce_cfg
        )
        secs["R4_cross_encoder"] = time.perf_counter() - t0
        dsub = df[sub].reset_index(drop=True)
        v2 = (dsub["rel_split"] == "val").to_numpy()
        c4 = PlattCalibrator().fit(ce[v2], dsub["label"].to_numpy()[v2])
        s4 = c4.transform(ce)
        t4 = tune_threshold(s4[v2], dsub["label"].to_numpy()[v2])
        ref = {n: cal_scores[n][sub][~v2] for n in [*BASE_SCORERS, "R5_hybrid"]}
        ce_result = evaluate_relevance({"R4_cross_encoder": s4[~v2], **ref}, dsub["label"].to_numpy()[~v2],
                                       {"R4_cross_encoder": t4, **{n: thr[n] for n in ref}},
                                       dsub["query_id"].to_numpy()[~v2], reps=300, seed=cfg["seed"])  # fmt: skip

    test_scores = {n: s[test] for n, s in cal_scores.items()}
    metrics = evaluate_relevance(
        test_scores, y[test], thr, df.loc[test, "query_id"].to_numpy(), reps=1000, seed=cfg["seed"]
    )
    n_pairs = len(df)
    metrics["pairs_per_sec"] = metrics["scorer"].map(
        lambda n: n_pairs / secs[n] if n in secs else np.nan
    )
    val_f1 = {
        n: evaluate_relevance({n: s[val]}, y[val], {n: thr[n]})["macro_f1"].iloc[0]
        for n, s in cal_scores.items()
    }
    selected = max(
        BASE_SCORERS, key=lambda n: val_f1[n]
    )  # hybrid needs all three scorers; keep single-scorer choice
    mc = mcnemar(
        y[test],
        cal_scores["R1_tfidf"][test] >= thr["R1_tfidf"],
        cal_scores["R3_minilm"][test] >= thr["R3_minilm"],
    )
    per_class = per_class_positive_rate(df.loc[test, "esci_label"].to_numpy(), test_scores, thr)
    MODELS.mkdir(parents=True, exist_ok=True)
    with open(MODELS / "relevance_calibrators.pkl", "wb") as fh:
        pickle.dump(
            {
                "calibrators": cal,
                "thresholds": thr,
                "selected": selected,
                "hybrid": hyb,
                "corpus": corpus,
            },
            fh,
        )
    errors = df[test].assign(
        score=test_scores[selected], pred=test_scores[selected] >= thr[selected]
    )
    errors = errors[errors["pred"] != (errors["label"] == 1)]
    return {
        "metrics": metrics, "val_macro_f1": val_f1, "selected": selected, "mcnemar_tfidf_vs_minilm": mc,
        "per_class": per_class, "cross_encoder": ce_result, "errors": errors, "n_pairs": n_pairs,
        "n_queries": int(df["query_id"].nunique()), "label_balance": float(y.mean()),
    }  # fmt: skip


def score_terms(pairs: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Score (product_id, search_term, text) pairs with the selected, calibrated scorer."""
    with open(MODELS / "relevance_calibrators.pkl", "rb") as fh:
        art = pickle.load(fh)
    q, t = pairs["search_term"].tolist(), pairs["text"].tolist()
    corpus = art["corpus"] + pairs["text"].drop_duplicates().tolist()
    m = cfg["models"]
    raw = {
        "R1_tfidf": tfidf_scores(q, t, m["tfidf"], corpus),
        "R2_bm25": bm25_scores(q, t, m["bm25"], corpus),
        "R3_minilm": embedding_scores(q, t, m["bi_encoder"]),
    }
    out = pairs[["product_id", "search_term"]].copy()
    for n, s in raw.items():
        out[f"{n}_prob"] = art["calibrators"][n].transform(s)
    out["relevance_score"] = out[f"{art['selected']}_prob"]
    out["relevant"] = out["relevance_score"] >= art["thresholds"][art["selected"]]
    out["scorer"] = art["selected"]
    return out
