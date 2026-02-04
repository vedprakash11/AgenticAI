"""Weather and forecast via OpenWeatherMap API."""

from __future__ import annotations

import json
import logging
import urllib.request
import urllib.parse

from langchain_core.tools import tool

from utils.config import OPENAI_WEATHER_KEY

logger = logging.getLogger(__name__)

OPENWEATHER_BASE = "https://api.openweathermap.org/data/2.5"
REQUEST_TIMEOUT = 10


def _fetch_json(url: str) -> dict | None:
    """Fetch JSON from URL. Returns None on any error (timeout, HTTP, decode)."""
    try:
        with urllib.request.urlopen(url, timeout=REQUEST_TIMEOUT) as resp:
            return json.loads(resp.read().decode())
    except Exception as e:
        logger.warning("weather_api_fetch_failed", extra={"url": url[:80], "error": str(e)})
        return None


@tool
def get_weather(location: str) -> str:
    """
    Get current weather and temperature for a city.

    Args:
        location: City name (e.g. 'London', 'New Delhi,IN').

    Returns:
        Temperature in Celsius, conditions, humidity, wind; optional short forecast.
    """
    if not OPENAI_WEATHER_KEY:
        return "Error: Weather API key (OPENAI_WEATHER_KEY) is not set."
    location_enc = urllib.parse.quote(location.strip())
    current_url = f"{OPENWEATHER_BASE}/weather?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric"
    forecast_url = f"{OPENWEATHER_BASE}/forecast?q={location_enc}&appid={OPENAI_WEATHER_KEY}&units=metric&cnt=5"
    current = _fetch_json(current_url)
    if not current:
        return f"Could not get weather for '{location}'. Check the location name and API key."
    main = current.get("main", {})
    weather_list = current.get("weather") or [{}]
    desc = weather_list[0].get("description", "N/A")
    lines = [
        f"Weather in {current.get('name', location)}:",
        f"  Temperature: {main.get('temp')}°C (feels like {main.get('feels_like')}°C)",
        f"  Conditions: {desc}",
        f"  Humidity: {main.get('humidity')}%",
        f"  Wind speed: {current.get('wind', {}).get('speed')} m/s",
    ]
    forecast = _fetch_json(forecast_url)
    if forecast and forecast.get("list"):
        lines.append("  Forecast (next ~24h):")
        for entry in forecast["list"][:3]:
            t = entry.get("main", {}).get("temp")
            dt = entry.get("dt_txt", "")[:16]
            lines.append(f"    {dt}: {t}°C")
    return "\n".join(lines)
