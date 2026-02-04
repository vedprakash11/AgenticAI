"""Current date, day, year, month, or time."""

from __future__ import annotations

import logging
import time
from datetime import datetime

from langchain_core.tools import tool

from utils.metrics import record_tool_call

logger = logging.getLogger(__name__)


@tool
def get_datetime(what: str) -> str:
    """Get current date, day, year, month, or time. Argument: what — one of 'date' (full date), 'day' (weekday name), 'year', 'month', 'time' (current time), or 'all' (date and time). Returns the requested value(s) for the current moment in local time."""
    start = time.perf_counter()
    now = datetime.now()
    w = what.strip().lower()
    logger.info("get_datetime invoked", extra={"what": w})
    if w == "date":
        out = now.strftime("%Y-%m-%d") + f" ({now.strftime('%A, %B %d, %Y')})"
    elif w == "day":
        out = now.strftime("%A")
    elif w == "year":
        out = str(now.year)
    elif w == "month":
        out = now.strftime("%B") + f" ({now.month})"
    elif w == "time":
        out = now.strftime("%H:%M:%S") + f" ({now.strftime('%I:%M %p')})"
    elif w == "all":
        out = now.strftime("%A, %B %d, %Y, %I:%M:%S %p")
    else:
        out = f"Unknown option '{what}'. Use one of: date, day, year, month, time, all"
    record_tool_call("get_datetime", (time.perf_counter() - start) * 1000)
    return out
