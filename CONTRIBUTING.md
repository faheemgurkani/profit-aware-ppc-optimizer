# Contributing

## Setup
```bash
make setup     # uv sync + pre-commit install
make test lint
```

## Branches and PRs
- `main` is protected: no direct pushes.
- Branch per task: `feat/T-A4-simulator`, `fix/T-C2-step-clip`, `docs/T-X2-litreview`.
- Open a PR that links its issue (`Closes #N`). It needs **1 approval from another workstream**. Squash-merge.
- Keep PRs small: under about 400 changed lines of code, excluding notebooks and data.

## Commits
Conventional style: `feat(simulation): add attribution lag`, `fix(decision): clip bids after rules`, `docs(plan): update M2 dates`, `test(features): leakage guard`, `chore: …`.

## Definition of Done
1. Logic lives in `src/ppc_optimizer/`. Notebooks only import and plot.
2. Tests are added or updated, and `make test lint` passes.
3. No magic numbers: parameters go in `configs/*.yaml`.
4. The design doc is updated if behaviour or interfaces changed.
5. Outputs are reproducible via `make`.
6. Experiment runs are logged in `reports/tables/experiment_log.md`.

## Notebooks
- One owner per notebook. Outputs are stripped by the nbstripout pre-commit hook.
- Name them `NN_topic.ipynb`. Never commit data.

## Data rules
- Never commit `data/` contents. The exception is `data/labels/*.csv` (annotations, no personal data).
- Never commit real seller reports or credentials. `.env` is gitignored.
- Label simulated results as **SIMULATED** in every figure and table.
