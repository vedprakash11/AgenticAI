"""
Configuration loaded from environment. No hardcoded secrets.
Single source of truth for API keys, paths, and limits.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Project root: when frozen (PyInstaller), use exe dir; else parent of utils/
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

_ENV_PATH = PROJECT_ROOT / ".env"
load_dotenv(_ENV_PATH)


def get_env(key: str, default: str | None = None, required: bool = False) -> str:
    """
    Get an environment variable.

    Args:
        key: Environment variable name.
        default: Default value if not set.
        required: If True, raise ConfigError when missing.

    Returns:
        The value (or default), stripped.

    Raises:
        ConfigError: When required=True and the variable is unset or empty.
    """
    value = os.getenv(key, default)
    if required and (value is None or (isinstance(value, str) and not value.strip())):
        from utils.exceptions import ConfigError
        raise ConfigError(f"Missing required config: {key}. Set it in .env or environment.")
    return (value or "").strip()


# -----------------------------------------------------------------------------
# Assistant config (secrets via get_secret for production override)
# -----------------------------------------------------------------------------
def _get_secret(key: str, default: str = "") -> str:
    from utils.secrets import get_secret
    return get_secret(key, default)

GROQ_API_KEY = _get_secret("GROQ_API_KEY")
OPENAI_WEATHER_KEY = _get_secret("OPENAI_WEATHER_KEY")
ASSISTANT_NAME = get_env("ASSISTANT_NAME", "Assistant")
USER_NAME = get_env("USER_NAME", "")

# Paths (credentials and token under project root)
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.pkl"

# Limits (avoid token/rate limits)
READ_FILE_MAX_CHARS = 5000
MAX_MESSAGES_IN_CONTEXT = 12


def require_groq_key() -> str:
    """Return GROQ_API_KEY or raise ConfigError. Call before starting the LLM."""
    if not GROQ_API_KEY:
        from utils.exceptions import ConfigError
        raise ConfigError("GROQ_API_KEY is not set. Add it to .env (see .env.example).")
    return GROQ_API_KEY
