"""all-MiniLM-L6-v2 in plain numpy, so the hosted console runs the real relevance model without torch.

`export()` (run locally, needs sentence-transformers) writes the model's weights and tokenizer to a
folder; `NumpyMiniLM(folder).encode(texts)` then reproduces SentenceTransformer.encode with
normalize_embeddings=True: BERT forward pass, mean pooling over real tokens, L2 normalisation.
`check()` compares the two on the catalogue and real search terms.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.special import erf

MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def export(out: Path, model_name: str = MODEL) -> None:
    from sentence_transformers import SentenceTransformer

    st = SentenceTransformer(model_name, device="cpu")
    bert = st[0].auto_model
    out.mkdir(parents=True, exist_ok=True)
    np.savez(out / "weights.npz", **{k: v.detach().cpu().numpy().astype(np.float32)
                                     for k, v in bert.state_dict().items()})  # fmt: skip
    st.tokenizer.backend_tokenizer.save(str(out / "tokenizer.json"))
    cfg = bert.config
    (out / "config.json").write_text(json.dumps({
        "layers": cfg.num_hidden_layers, "heads": cfg.num_attention_heads, "eps": cfg.layer_norm_eps,
        "max_seq_length": st.max_seq_length, "model": model_name,
    }))  # fmt: skip


def _ln(x, g, b, eps):
    m = x.mean(-1, keepdims=True)
    v = ((x - m) ** 2).mean(-1, keepdims=True)
    return (x - m) / np.sqrt(v + eps) * g + b


class NumpyMiniLM:
    def __init__(self, folder: Path) -> None:
        from tokenizers import Tokenizer

        folder = Path(folder)
        self.cfg = json.loads((folder / "config.json").read_text())
        with np.load(folder / "weights.npz") as z:
            self.w = {k: z[k] for k in z.files}
        self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tok.no_padding()
        self.tok.enable_truncation(self.cfg["max_seq_length"])
        self.p = "" if "embeddings.word_embeddings.weight" in self.w else "bert."

    def _w(self, name):
        return self.w[self.p + name]

    def _embed_one(self, text: str) -> np.ndarray:
        enc = self.tok.encode(text)
        ids, types = np.array(enc.ids), np.array(enc.type_ids)
        n, eps, heads = len(ids), self.cfg["eps"], self.cfg["heads"]
        x = (self._w("embeddings.word_embeddings.weight")[ids]
             + self._w("embeddings.position_embeddings.weight")[:n]
             + self._w("embeddings.token_type_embeddings.weight")[types])  # fmt: skip
        x = _ln(
            x, self._w("embeddings.LayerNorm.weight"), self._w("embeddings.LayerNorm.bias"), eps
        )
        d = x.shape[1]
        hd = d // heads
        for i in range(self.cfg["layers"]):
            L = f"encoder.layer.{i}."

            def lin(h, name, L=L):
                return h @ self._w(L + name + ".weight").T + self._w(L + name + ".bias")

            q = lin(x, "attention.self.query").reshape(n, heads, hd).transpose(1, 0, 2)
            k = lin(x, "attention.self.key").reshape(n, heads, hd).transpose(1, 0, 2)
            v = lin(x, "attention.self.value").reshape(n, heads, hd).transpose(1, 0, 2)
            s = q @ k.transpose(0, 2, 1) / np.sqrt(hd)
            s = np.exp(s - s.max(-1, keepdims=True))
            a = (s / s.sum(-1, keepdims=True)) @ v
            a = a.transpose(1, 0, 2).reshape(n, d)
            x = _ln(lin(a, "attention.output.dense") + x,
                    self._w(L + "attention.output.LayerNorm.weight"),
                    self._w(L + "attention.output.LayerNorm.bias"), eps)  # fmt: skip
            h = lin(x, "intermediate.dense")
            h = 0.5 * h * (1.0 + erf(h / np.sqrt(2.0)))  # exact GELU, as in BERT
            x = _ln(lin(h, "output.dense") + x, self._w(L + "output.LayerNorm.weight"),
                    self._w(L + "output.LayerNorm.bias"), eps)  # fmt: skip
        e = x.mean(0)  # mean pooling; no padding, so every token is real
        return e / max(np.linalg.norm(e), 1e-12)

    def encode(self, texts, normalize_embeddings: bool = True, convert_to_numpy: bool = True, **_):
        return np.stack([self._embed_one(t) for t in texts]).astype(np.float32)


def check(folder: Path) -> float:
    """Largest absolute cosine difference against sentence-transformers on real catalogue text."""
    import pandas as pd
    from sentence_transformers import SentenceTransformer

    from ppc_optimizer.paths import PROCESSED, SYNTHETIC

    texts = pd.read_parquet(SYNTHETIC / "products.parquet")["text"].tolist()
    terms = (
        pd.read_parquet(PROCESSED / "relevance.parquet")["search_term"].drop_duplicates().tolist()
    )
    st = SentenceTransformer(MODEL, device="cpu")
    mine = NumpyMiniLM(folder)
    a = st.encode(texts + terms[:200], normalize_embeddings=True, convert_to_numpy=True)
    b = mine.encode(texts + terms[:200])
    ref = a[: len(texts)] @ a[len(texts) :].T
    got = b[: len(texts)] @ b[len(texts) :].T
    return float(np.abs(ref - got).max())


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("models/minilm_numpy")
    export(folder)
    print("max |cosine difference| vs sentence-transformers:", check(folder))
