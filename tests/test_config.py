"""Tests for configuration loading and validation."""

from __future__ import annotations

import pytest

from utils.config import PROJECT_ROOT, READ_FILE_MAX_CHARS, get_env
from utils.exceptions import ConfigError


def test_project_root_is_directory() -> None:
    """Project root must be a directory for paths to resolve."""
    assert PROJECT_ROOT.is_dir()


def test_read_file_max_chars_positive() -> None:
    """Limit must be large enough for typical file reads."""
    assert READ_FILE_MAX_CHARS >= 1000


def test_get_env_returns_default_when_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("NONEXISTENT_KEY", raising=False)
    assert get_env("NONEXISTENT_KEY", default="fallback") == "fallback"


def test_get_env_required_raises_when_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MISSING_REQUIRED", raising=False)
    with pytest.raises(ConfigError) as exc_info:
        get_env("MISSING_REQUIRED", required=True)
    assert "MISSING_REQUIRED" in str(exc_info.value)