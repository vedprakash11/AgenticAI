"""
Simple in-memory TTL cache. Thread-safe for single-process use.
Used for weather results to reduce API calls.
"""

from __future__ import annotations

import threading
import time
from typing import TypeVar

KT = TypeVar("KT")
VT = TypeVar("VT")


class TTLCache:
    """
    In-memory cache with per-entry TTL. Entries expire after ttl_seconds.
    Not distributed; suitable for single-process scaling.
    """

    __slots__ = ("_cache", "_ttl_seconds", "_max_size", "_lock")

    def __init__(self, ttl_seconds: float = 600, max_size: int = 100) -> None:
        """
        Args:
            ttl_seconds: Time-to-live per entry (default 10 minutes).
            max_size: Maximum number of entries; oldest are evicted when full.
        """
        self._cache: dict[KT, tuple[VT, float]] = {}
        self._ttl_seconds = ttl_seconds
        self._max_size = max_size
        self._lock = threading.Lock()

    def get(self, key: KT) -> VT | None:
        """Return value if present and not expired, else None."""
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            value, expiry = entry
            if time.monotonic() > expiry:
                del self._cache[key]
                return None
            return value

    def set(self, key: KT, value: VT) -> None:
        """Store value with TTL. Evicts oldest if at max_size."""
        expiry = time.monotonic() + self._ttl_seconds
        with self._lock:
            if key not in self._cache and len(self._cache) >= self._max_size:
                # Evict oldest by expiry
                oldest = min(self._cache.items(), key=lambda e: e[1][1])
                del self._cache[oldest[0]]
            self._cache[key] = (value, expiry)


# Default weather cache: 10 minutes TTL, up to 50 locations
WEATHER_CACHE_TTL_SECONDS = 600
WEATHER_CACHE_MAX_SIZE = 50

weather_cache: TTLCache[str, str] = TTLCache(
    ttl_seconds=WEATHER_CACHE_TTL_SECONDS,
    max_size=WEATHER_CACHE_MAX_SIZE,
)
