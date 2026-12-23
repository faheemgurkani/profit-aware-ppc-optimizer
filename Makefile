# profit-aware-ppc-optimizer — common tasks. Run `make help`.
.PHONY: help setup lint format test esci simulate features train relevance recommend evaluate sensitivity annotation app console all clean

SEED ?= 42

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  %-12s %s\n",$$1,$$2}'

setup:  ## Create the environment and install hooks
	uv sync
	uv run pre-commit install

lint:  ## Ruff lint
	uv run ruff check .

format:  ## Ruff format
	uv run ruff format .

test:  ## Run unit tests
	uv run pytest

esci:  ## Download the ESCI Shopping Queries Dataset (T-A1)
	uv run python scripts/download_esci.py

simulate:  ## Generate synthetic Search Term reports (T-A3)
	uv run ppc simulate --config configs/simulator.yaml --seed $(SEED)

features:  ## Build leakage-safe features (T-A5)
	uv run ppc build-features --config configs/forecasting.yaml

train:  ## Train + evaluate forecasting models (T-A6..A9)
	uv run ppc train --config configs/forecasting.yaml

relevance:  ## Score + evaluate relevance models (T-B2..B5)
	uv run ppc relevance --config configs/relevance.yaml

recommend:  ## Generate recommendations (T-C4)
	uv run ppc recommend --config configs/decision.yaml

evaluate:  ## Policy evaluation + ablations in the simulator (T-C7, T-C8)
	uv run ppc evaluate --config configs/decision.yaml

annotation:  ## In-domain annotation agreement (T-B6)
	uv run ppc annotation

sensitivity:  ## Policy comparison under perturbed simulator assumptions
	uv run ppc sensitivity --config configs/decision.yaml

app:  ## Launch the Streamlit dashboard (T-C9)
	uv run streamlit run app/Home.py

console:  ## Launch the demo console (live pipeline, account view, simulator) at http://127.0.0.1:8600
	uv run python frontend/server.py

all: simulate relevance features train recommend evaluate sensitivity annotation  ## Full pipeline

clean:  ## Remove generated artefacts (keeps raw/external data)
	rm -rf data/interim/* data/processed/* data/synthetic/* models/* reports/figures/*
	find reports/tables -type f ! -name experiment_log.md ! -name .gitkeep -delete  # keep the hand-written decision log
	touch data/interim/.gitkeep data/processed/.gitkeep data/synthetic/.gitkeep models/.gitkeep reports/figures/.gitkeep reports/tables/.gitkeep
