"""Local server for the front end: `uv run python frontend/server.py` → http://127.0.0.1:8600

Standard library only (no new dependencies). Serves frontend/static and a small JSON API backed by
frontend/core.py, which calls the real ppc_optimizer pipeline. Binds to 127.0.0.1 only.
"""

from __future__ import annotations

import json
import mimetypes
import sys
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from core import SIM_POLICIES, Core  # noqa: E402

STATIC = Path(__file__).resolve().parent / "static"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8600
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ALLOWED_ORIGINS = {f"http://{h}" for h in ALLOWED_HOSTS}
MAX_BODY = 1_000_000
print("loading models and the simulated account …", flush=True)
CORE = Core()
print(f"ready in {CORE.load_seconds:.1f}s", flush=True)


class Handler(BaseHTTPRequestHandler):
    server_version = "ppc-console"

    def log_message(self, format, *args):  # noqa: A002  # one compact line per request
        sys.stderr.write(
            f"{time.strftime('%H:%M:%S')} {self.command} {self.path.split('?')[0]} {args[1] if len(args) > 1 else ''}\n"
        )

    def _json(self, obj, code: int = 200) -> None:
        body = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("request too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def _trusted(self, post: bool = False) -> bool:
        """Answer only this console: blocks DNS rebinding and cross-site form posts."""
        if self.headers.get("Host", "") not in ALLOWED_HOSTS:
            self._json({"error": "forbidden host"}, 403)
            return False
        if post:
            origin = self.headers.get("Origin")
            ctype = self.headers.get("Content-Type", "").split(";")[0].strip()
            if (origin and origin not in ALLOWED_ORIGINS) or ctype != "application/json":
                self._json({"error": "forbidden request"}, 403)
                return False
        return True

    def do_GET(self) -> None:  # noqa: N802
        if not self._trusted():
            return
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == "/api/meta":
                return self._json({"products": CORE.products(), "policies": SIM_POLICIES,
                                   "n_weeks": CORE.n_weeks, "load_seconds": CORE.load_seconds,
                                   "model": CORE.forecaster.model_name,
                                   "scenarios": ["base", "weak_relevance_link", "high_noise", "short_history"]})  # fmt: skip
            if u.path == "/api/examples":
                return self._json(CORE.examples(q["product_id"]))
            if u.path == "/api/account":
                return self._json(CORE.account())
            if u.path == "/api/unit":
                return self._json(CORE.unit_history(q["key"]))
            if u.path == "/api/sim":
                job = CORE.jobs.get(q.get("id", ""))
                if not job:
                    return self._json({"error": "unknown job"}, 404)
                return self._json({k: v for k, v in job.items() if k != "cancel"})
            if u.path == "/api/committed":
                return self._json(CORE.committed())
            return self._static(u.path)
        except Exception as e:
            traceback.print_exc()
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)

    def do_POST(self) -> None:  # noqa: N802
        if not self._trusted(post=True):
            return
        u = urlparse(self.path)
        try:
            b = self._body()
            if u.path == "/api/relevance":
                return self._json(CORE.relevance(b["product_id"], str(b["term"])[:200]))
            if u.path == "/api/score":
                bid = min(max(float(b.get("bid", 1.0)), 0.2), 4.0)
                return self._json(
                    CORE.score_term(
                        b["product_id"],
                        str(b["term"])[:200],
                        bid,
                        b.get("weeks", []),
                        b.get("match_type", "auto"),
                    )
                )
            if u.path == "/api/sim":
                seeds = [int(s) for s in b.get("seeds", [3000])][:40]
                asked = set(b.get("policies", SIM_POLICIES))
                pols = [p for p in SIM_POLICIES if p in asked] or SIM_POLICIES
                scen = b.get("scenario", "base")
                if scen not in ("base", "weak_relevance_link", "high_noise", "short_history"):
                    raise ValueError("unknown scenario")
                jid = CORE.start_sim(seeds, scen, pols)
                if jid is None:
                    return self._json({"error": "a simulation is already running"}, 409)
                return self._json({"id": jid})
            if u.path == "/api/sim/cancel":
                job = CORE.jobs.get(b.get("id", ""))
                if job:
                    job["cancel"] = True
                return self._json({"ok": True})
            return self._json({"error": "not found"}, 404)
        except Exception as e:
            traceback.print_exc()
            return self._json({"error": f"{type(e).__name__}: {e}"}, 400)

    def _static(self, path: str) -> None:
        rel = "index.html" if path in ("", "/") else path.lstrip("/")
        f = (STATIC / rel).resolve()
        if STATIC.resolve() not in f.parents or not f.is_file():
            return self._json({"error": "not found"}, 404)
        data = f.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        )
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"front end on http://127.0.0.1:{PORT}", flush=True)
    httpd.serve_forever()
