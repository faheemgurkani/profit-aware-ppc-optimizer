"""Generate the synthetic PPC dataset (T-A4). Thin wrapper around `ppc simulate`."""

from ppc_optimizer.cli import app

if __name__ == "__main__":
    app(["simulate"])
