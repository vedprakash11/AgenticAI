"""Weather and forecast tool via OpenWeatherMap API. Uses TTL cache and retry with backoff."""

from __future__ import annotations

import json
import logging
import time
import urllib.parse
import urllib.request

from langchain_core.tools import tool

from utils.cache import weather_cache
from utils.config import OPENAI_WEATHER_KEY
from utils.metrics import record_tool_call
from utils.retry import with_retry

logger = logging.getLogger(__name__)

OPENWEATHER_BASE = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT = 10
WEATHER_RETRY_ATTEMPTS = 3
WEATHER_RETRY_BASE_DELAY = 1.0


def _fetch_weather_json(url: str) -> dict | None:
    """Fetch JSON from OpenWeatherMap. Returns None on error. Used inside retry."""
    try:
        with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        logger.warning("Weather API request failed: %s", e)
        return None


def _weather_result_for_location(location: str) -> str:
    """Compute weather result for location (no cache). Used by get_weather."""
    location_enc = urllib.parse.quote(location.strip())
    current_url = f"{OPENWEATHER_BASE}/weather?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric"
    forecast_url = f"{OPENWEATHER_BASE}/forecast?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric&cnt=5"

    def _fetch_current() -> dict:
        out = _fetch_weather_json(current_url)
        if out is None:
            raise ValueError("Weather API returned no data")
        return out

    try:
        current = with_retry(
            _fetch_current,
            max_attempts=WEATHER_RETRY_ATTEMPTS,
            base_delay=WEATHER_RETRY_BASE_DELAY,
            retryable_exceptions=(ValueError, OSError),
        )
    except Exception:
        return f"Could not get weather for '{location}'. Check the location name and API key."
    temp = current.get("main", {}).get("temp")
    feels = current.get("main", {}).get("feels_like")
    desc = (current.get("weather") or [{}])[0].get("description", "N/A")
    humidity = current.get("main", {}).get("humidity")
    wind = current.get("wind", {}).get("speed")
    lines = [
        f"Weather in {current.get('name', location)}:",
        f"  Temperature: {temp}°C (feels like {feels}°C)",
        f"  Conditions: {desc}",
        f"  Humidity: {humidity}%",
        f"  Wind speed: {wind} m/s",
    ]
    forecast = _fetch_weather_json(forecast_url)
    if forecast and forecast.get("list"):
        lines.append("  Forecast (next ~24h):")
        for entry in forecast["list"][:3]:
            t = entry.get("main", {}).get("temp")
            dt = entry.get("dt_txt", "")[:16]
            lines.append(f"    {dt}: {t}°C")
    return "\n".join(lines)


@tool
def get_weather(location: str) -> str:
    """Get current weather and temperature for a city. Argument: location (e.g. 'London', 'New York', 'New Delhi,IN'). Returns temperature in Celsius and conditions."""
    start = time.perf_counter()
    if not OPENAI_WEATHER_KEY:
        return "Error: Weather API key (OPENAI_WEATHER_KEY) is not set."
    cache_key = location.strip().lower()
    cached = weather_cache.get(cache_key)
    if cached is not None:
        elapsed_ms = (time.perf_counter() - start) * 1000
        record_tool_call("get_weather", elapsed_ms)
        logger.info("get_weather cache hit", extra={"location": location})
        return cached
    result = _weather_result_for_location(location)
    weather_cache.set(cache_key, result)
    elapsed_ms = (time.perf_counter() - start) * 1000
    record_tool_call("get_weather", elapsed_ms)
    logger.info("get_weather completed", extra={"location": location})
    return result
