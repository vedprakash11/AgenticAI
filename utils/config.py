"""
Configuration loaded from environment. No hardcoded secrets or paths.
Uses PROJECT_ROOT for all paths so behavior is consistent (dev, frozen, tests).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from utils.exceptions import ConfigError

# Project root: when frozen (e.g. PyInstaller), use executable dir; else parent of utils/.
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

_ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(_ENV_PATH)


def _get_env(key: str, default: str = "", required: bool = False) -> str:
    value = (os.getenv(key) or "").strip() or default
    if required and not value:
        raise ConfigError(f"Missing required config: {key}. Set it in .env or environment.")
    return value


# ---------------------------------------------------------------------------
# API keys and app identity (from .env)
# ---------------------------------------------------------------------------
GROQ_API_KEY = _get_env("GROQ_API_KEY")
OPENAI_WEATHER_KEY = _get_env("OPENAI_WEATHER_KEY")
ASSISTANT_NAME = _get_env("ASSISTANT_NAME", "Assistant")
USER_NAME = _get_env("USER_NAME", "")

# Paths (all under PROJECT_ROOT)
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.pkl"

# Limits (avoid token overflows and large context)
READ_FILE_MAX_CHARS = 4000


def require_groq_key() -> str:
    """Return GROQ_API_KEY or raise ConfigError. Call before starting the LLM."""
    if not GROQ_API_KEY:
        raise ConfigError("GROQ_API_KEY is not set. Add it to .env (see .env.example).")
    return GROQ_API_KEY
