"""
Shared validation for tool arguments (e.g. date/time formats).
Validates before tool logic runs to fail fast and return clear errors.
"""

from __future__ import annotations

from datetime import datetime


def validate_date_yyyy_mm_dd(value: str) -> tuple[bool, str]:
    """
    Validate date string as YYYY-MM-DD.

    Returns:
        (True, value) if valid, (False, error_message) otherwise.
    """
    if not value or not value.strip():
        return False, "Please provide a date (YYYY-MM-DD)."
    s = value.strip()
    try:
        datetime.strptime(s, "%Y-%m-%d")
        return True, s
    except ValueError:
        return False, f"Invalid date '{s}'. Use YYYY-MM-DD (e.g. 2025-02-15)."


def validate_time_hh_mm(value: str | None) -> tuple[bool, str | None, str]:
    """
    Validate optional time string as HH:MM or HH:MM:SS (24h).

    Returns:
        (True, normalized_time_or_None, "") if valid,
        (False, None, error_message) otherwise.
    """
    if not value or not value.strip():
        return True, None, ""
    s = value.strip()
    for fmt in ("%H:%M", "%H:%M:%S"):
        try:
            datetime.strptime(s, fmt)
            return True, s, ""
        except ValueError:
            continue
    return False, None, f"Invalid time '{s}'. Use HH:MM 24h (e.g. 14:30)."
