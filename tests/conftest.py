"""Pytest fixtures. Ensures project root is on path and env is loaded for tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Project root on path so "from utils...", "from core...", "from tools..." work
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(autouse=True)
def _reset_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Avoid tests leaking env into each other; tests that need GROQ set it explicitly."""
    pass  # Optional: monkeypatch.delenv("GROQ_API_KEY", raising=False) for isolated tests