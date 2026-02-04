"""Current date, day, year, month, or time (local)."""

from __future__ import annotations

import logging
from datetime import datetime

from langchain_core.tools import tool

logger = logging.getLogger(__name__)


@tool
def get_datetime(what: str) -> str:
    """
    Get current date, day, year, month, or time in local timezone.

    Args:
        what: One of 'date', 'day', 'year', 'month', 'time', 'all'.

    Returns:
        Requested value(s) as a human-readable string.
    """
    now = datetime.now()
    w = what.strip().lower()
    if w == "date":
        return now.strftime("%Y-%m-%d") + f" ({now.strftime('%A, %B %d, %Y')})"
    if w == "day":
        return now.strftime("%A")
    if w == "year":
        return str(now.year)
    if w == "month":
        return now.strftime("%B") + f" ({now.month})"
    if w == "time":
        return now.strftime("%H:%M:%S") + f" ({now.strftime('%I:%M %p')})"
    if w == "all":
        return now.strftime("%A, %B %d, %Y, %I:%M:%S %p")
    return f"Unknown option '{what}'. Use one of: date, day, year, month, time, all"
