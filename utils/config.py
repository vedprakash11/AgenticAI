"""Load configuration from environment. Never hardcode secrets."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from utils.exceptions import ConfigError

# Project root: when frozen (PyInstaller), use exe dir; else parent of utils/
if getattr(sys, "frozen", False):
    PROJECT_ROOT = Path(sys.executable).resolve().parent
else:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Load .env from project root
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
        The value (or default).

    Raises:
        ConfigError: When required=True and the variable is unset.
    """
    value = os.getenv(key, default)
    if required and (value is None or (isinstance(value, str) and not value.strip())):
        raise ConfigError(f"Missing required config: {key}. Set it in .env or environment.")
    return (value or "").strip()


# Assistant config
GROQ_API_KEY = get_env("GROQ_API_KEY", required=False)  # Required for chat/LLM
OPENAI_WEATHER_KEY = get_env("OPENAI_WEATHER_KEY", required=False)
ASSISTANT_NAME = get_env("ASSISTANT_NAME", "Assistant")
USER_NAME = get_env("USER_NAME", "")

# Paths (credentials and token under project root)
CREDENTIALS_PATH = PROJECT_ROOT / "credentials.json"
TOKEN_PATH = PROJECT_ROOT / "token.pkl"

# Request size limits to avoid 429 (Groq TPM ~6K tokens)
READ_FILE_MAX_CHARS = 4000
MAX_MESSAGES_IN_CONTEXT = 12


def require_groq_key() -> str:
    """Return GROQ_API_KEY or raise ConfigError. Use before starting the LLM."""
    if not GROQ_API_KEY:
        raise ConfigError("GROQ_API_KEY is not set. Add it to .env (see .env.example).")
    return GROQ_API_KEY
