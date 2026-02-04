"""
Secrets abstraction: read from env by default, pluggable for production (e.g. AWS Secrets Manager).
Avoids hardcoded secrets and allows swapping .env for a secrets manager.
"""

from __future__ import annotations

import os
from typing import Callable

# Optional: set to a callable(key: str) -> str | None to use a secrets manager
_secrets_provider: Callable[[str], str | None] | None = None


def set_secrets_provider(provider: Callable[[str], str | None] | None) -> None:
    """
    Set the secrets provider. If set, get_secret(key) calls provider(key) first.
    Use for production: e.g. AWS Secrets Manager, HashiCorp Vault.
    """
    global _secrets_provider
    _secrets_provider = provider


def get_secret(key: str, default: str | None = None) -> str:
    """
    Get a secret by key. Tries the configured provider first, then os.environ.
    Returns default if unset; otherwise returns stripped value.
    """
    value: str | None = None
    if _secrets_provider is not None:
        value = _secrets_provider(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        value = os.getenv(key, default)
    return (value or "").strip()
