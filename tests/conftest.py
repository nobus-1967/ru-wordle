"""Shared pytest fixtures for the ru-wordle test suite."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "src" / "ru-wordle.py"


def load_app_module() -> ModuleType:
    """Load the hyphenated application script as an importable module."""
    spec = importlib.util.spec_from_file_location("ru_wordle", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load application module from {MODULE_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


app_module = load_app_module()


@pytest.fixture(scope="session")
def app() -> ModuleType:
    """Return the loaded application module for tests that need its symbols."""
    return app_module


@pytest.fixture(scope="session")
def root() -> Path:
    """Return the project root directory."""
    return ROOT
