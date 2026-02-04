"""Assistant tools. Each module exposes LangChain @tool functions; collected here for the graph."""

from __future__ import annotations

from tools.calendar_tools import (
    add_calendar_reminder,
    get_calendar_schedule,
    get_holidays,
)
from tools.datetime_tool import get_datetime
from tools.file_tools import read_file, search_file
from tools.finance import compound_interest
from tools.weather import get_weather

ALL_TOOLS = [
    compound_interest,
    search_file,
    read_file,
    get_weather,
    get_datetime,
    get_calendar_schedule,
    add_calendar_reminder,
    get_holidays,
]

__all__ = ["ALL_TOOLS"]
