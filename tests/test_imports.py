"""Smoke test: every module imports and the configs parse (bootstrap DoD)."""

import importlib
import pkgutil

import pytest

import ppc_optimizer
from ppc_optimizer.config import load_config

MODULES = [m.name for m in pkgutil.walk_packages(ppc_optimizer.__path__, "ppc_optimizer.")]


@pytest.mark.parametrize("name", MODULES)
def test_module_imports(name: str) -> None:
    importlib.import_module(name)


@pytest.mark.parametrize(
    "cfg", ["simulator.yaml", "forecasting.yaml", "relevance.yaml", "decision.yaml"]
)
def test_configs_parse(cfg: str) -> None:
    assert isinstance(load_config(cfg), dict)
