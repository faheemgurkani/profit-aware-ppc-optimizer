# ADR-0002: Python 3.12, uv, src layout, config-driven pipeline

- **Status:** accepted
- **Date:** 2026-12-02

## Context
Three people develop in parallel on macOS and Windows laptops and need identical environments and importable code that notebooks can share.

## Decision
- Pin Python 3.12 in `.python-version`; `requires-python >=3.11,<3.13` keeps the torch and sentence-transformers wheels available.
- Use **uv** for environment and lock management (`uv sync`, `uv.lock` committed). The `uv_build` backend with `module-name = "ppc_optimizer"` under `src/`.
- All parameters live in `configs/*.yaml`. The CLI is `ppc` (Typer), and the Makefile wraps it.
- Quality gates: ruff (lint and format), pytest, pre-commit with nbstripout.

## Consequences
- `uv sync` reproduces the environment in about 2 minutes. Notebooks import from the package and contain no copy-pasted logic.
- Team members need uv installed (`brew install uv` or the official installer).
