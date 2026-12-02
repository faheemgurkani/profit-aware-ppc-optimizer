"""`ppc` command-line interface. Each command maps to a pipeline stage (see Makefile).

Task: T-C10 — commands are wired to stubs during bootstrap.
"""

from __future__ import annotations

import typer

from ppc_optimizer.config import load_config

app = typer.Typer(help="Profit-aware Amazon PPC optimizer pipeline.", no_args_is_help=True)


def _todo(task: str) -> None:
    typer.secho(
        f"Not implemented yet ({task}). See docs/04-plan/implementation-plan.md", fg="yellow"
    )
    raise typer.Exit(code=1)


@app.command()
def simulate(config: str = "simulator.yaml", seed: int = 42) -> None:
    """Generate synthetic Search Term reports + ground truth (T-A4)."""
    load_config(config)
    _todo("T-A4")


@app.command("build-features")
def build_features(config: str = "forecasting.yaml") -> None:
    """Build the leakage-safe modelling table (T-A6)."""
    load_config(config)
    _todo("T-A6")


@app.command()
def train(config: str = "forecasting.yaml") -> None:
    """Train and evaluate forecasting models (T-A7..T-A11)."""
    load_config(config)
    _todo("T-A7..T-A11")


@app.command()
def relevance(config: str = "relevance.yaml") -> None:
    """Score and evaluate relevance models (T-B2..T-B5, T-B7)."""
    load_config(config)
    _todo("T-B2..T-B7")


@app.command()
def recommend(config: str = "decision.yaml") -> None:
    """Produce recommendations for the latest week (T-C4)."""
    load_config(config)
    _todo("T-C4")


@app.command()
def evaluate(config: str = "decision.yaml") -> None:
    """Policy evaluation and ablations in the simulator (T-C7, T-C8)."""
    load_config(config)
    _todo("T-C7/T-C8")


if __name__ == "__main__":
    app()
