"""Hosted console: a WSGI `app` for a Vercel Python Function (copied to app.py by build_vercel.py).

Serves frontend/static and the same JSON API as the local server (frontend/api.py), backed by the
real ppc_optimizer pipeline. The bundle is kept under Vercel's 500 MB Python limit by leaving out
torch (MiniLM runs in numpy, frontend/minilm.py), pyarrow (data ships as pickles) and LightGBM
(only M4 needs it, and M4 is not the selected model; any attempt to train it fails loudly).
"""

from __future__ import annotations

import json
import mimetypes
import sys
import types
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "frontend")]

import pandas as pd  # noqa: E402

try:
    import pyarrow  # noqa: F401
except ImportError:
    # Read the .pkl copies that build_vercel.py wrote next to each .parquet. They are this
    # project's own build artefacts, deployed with the code; nothing is ever unpickled from a request.
    _read_parquet = pd.read_parquet

    def _read(path, *args, **kwargs):
        pkl = Path(path).with_suffix(".pkl")
        return pd.read_pickle(pkl) if pkl.exists() else _read_parquet(path, *args, **kwargs)

    pd.read_parquet = _read

try:
    import lightgbm  # noqa: F401
except (ImportError, OSError):
    stub = types.ModuleType("lightgbm")

    def _missing(name):
        raise ImportError(f"lightgbm.{name}: LightGBM is not installed in the hosted build")

    stub.__getattr__ = _missing
    sys.modules["lightgbm"] = stub

from api import MAX_BODY, route  # noqa: E402
from core import Core  # noqa: E402

STATIC = ROOT / "frontend" / "static"
CORE = Core()


def _send(start_response, code: int, body: bytes, ctype: str, cache: str = "no-store"):
    reason = {200: "OK", 400: "Bad Request", 403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed",
              413: "Payload Too Large", 429: "Too Many Requests", 500: "Internal Server Error"}  # fmt: skip
    start_response(f"{code} {reason.get(code, '')}", [("Content-Type", ctype), ("Content-Length", str(len(body))),
                                                    ("Cache-Control", cache), ("X-Content-Type-Options", "nosniff")])  # fmt: skip
    return [body]


def _json(start_response, obj, code: int = 200):
    return _send(start_response, code, json.dumps(obj, default=str).encode(), "application/json")


def _static(start_response, path: str):
    rel = "index.html" if path in ("", "/") else path.lstrip("/")
    f = (STATIC / rel).resolve()
    if STATIC.resolve() not in f.parents or not f.is_file():
        return _json(start_response, {"error": "not found"}, 404)
    ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
    cache = "no-cache" if f.suffix == ".html" else "public, max-age=3600"
    return _send(start_response, 200, f.read_bytes(), ctype, cache)


def app(environ, start_response):
    method, path = environ.get("REQUEST_METHOD", "GET"), environ.get("PATH_INFO") or "/"
    if method == "GET" and not path.startswith("/api/"):
        return _static(start_response, path)
    body = {}
    if method == "POST":
        # same-site JSON only: blocks cross-site form posts against the API
        host = environ.get("HTTP_HOST", "")
        origin = environ.get("HTTP_ORIGIN")
        ctype = environ.get("CONTENT_TYPE", "").split(";")[0].strip()
        if (
            origin and origin not in (f"https://{host}", f"http://{host}")
        ) or ctype != "application/json":
            return _json(start_response, {"error": "forbidden request"}, 403)
        n = int(environ.get("CONTENT_LENGTH") or 0)
        if n > MAX_BODY:
            return _json(start_response, {"error": "request too large"}, 413)
        try:
            body = json.loads(environ["wsgi.input"].read(n) or b"{}")
        except ValueError:
            return _json(start_response, {"error": "invalid JSON"}, 400)
    q = {k: v[0] for k, v in parse_qs(environ.get("QUERY_STRING", "")).items()}
    code, obj = route(CORE, method, path, q, body, hosted=True)
    return _json(start_response, obj, code)
