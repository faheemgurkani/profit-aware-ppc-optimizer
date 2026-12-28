"""The console's JSON API, shared by the local server (server.py) and the hosted app (vercel_app.py).

`route(core, method, path, query, body)` returns (status, payload). Transport, host checks and
static files are the caller's job.
"""

from __future__ import annotations

import traceback

from core import SIM_POLICIES, BusyError, Core

SCENARIOS = ["base", "weak_relevance_link", "high_noise", "short_history"]
MAX_BODY = 1_000_000


def _policies(asked) -> list[str]:
    asked = set(asked or SIM_POLICIES)
    return [p for p in SIM_POLICIES if p in asked] or SIM_POLICIES  # dedupe, keep canonical order


def route(core: Core, method: str, path: str, q: dict, b: dict, hosted: bool) -> tuple[int, object]:
    try:
        if method == "GET":
            if path == "/api/meta":
                return 200, {"products": core.products(), "policies": SIM_POLICIES,
                             "n_weeks": core.n_weeks, "load_seconds": core.load_seconds,
                             "model": core.forecaster.model_name, "scenarios": SCENARIOS,
                             "hosted": hosted, "cached_stores": len(core.sim_cache)}  # fmt: skip
            if path == "/api/examples":
                return 200, core.examples(q["product_id"])
            if path == "/api/account":
                return 200, core.account()
            if path == "/api/unit":
                return 200, core.unit_history(q["key"])
            if path == "/api/committed":
                return 200, core.committed()
            return 404, {"error": "not found"}
        if method == "POST":
            if path == "/api/relevance":
                return 200, core.relevance(b["product_id"], str(b["term"])[:200])
            if path == "/api/score":
                bid = min(max(float(b.get("bid", 1.0)), 0.2), 4.0)
                return 200, core.score_term(b["product_id"], str(b["term"])[:200], bid,
                                            b.get("weeks", []), b.get("match_type", "auto"))  # fmt: skip
            if path == "/api/sim/seed":
                scen = b.get("scenario", "base")
                if scen not in SCENARIOS:
                    raise ValueError("unknown scenario")
                seed = int(b.get("seed", 3000))
                if not 0 <= seed <= 99_999:
                    raise ValueError("seed out of range")
                pols = _policies(b.get("policies"))
                rows = None if b.get("live") else core.cached_seed(seed, scen, pols)
                if rows is not None:
                    return 200, {"seed": seed, "rows": rows, "cached": True}
                return 200, {"seed": seed, "rows": core.run_seed(seed, scen, pols), "cached": False}
            if path == "/api/sim/paired":
                rows = list(b.get("rows", []))[: 40 * len(SIM_POLICIES)]
                return 200, {"paired": Core.paired(rows)}
            return 404, {"error": "not found"}
        return 405, {"error": "method not allowed"}
    except BusyError as e:
        return 429, {"error": str(e)}
    except Exception as e:  # surfaced to the UI, never swallowed
        traceback.print_exc()
        return (500 if method == "GET" else 400), {"error": f"{type(e).__name__}: {e}"}
