"""
Tool registry: all assistant tools in one place.
Adding a new tool = implement in a module, then add to ALL_TOOLS list.
"""

from __future__ import annotations

from langchain_core.tools import BaseTool

from tools.calendar_tools import add_calendar_reminder, get_calendar_schedule, get_holidays
from tools.datetime_tool import get_datetime
from tools.file_tools import read_file, search_file
from tools.finance import compound_interest
from tools.weather import get_weather

ALL_TOOLS: list[BaseTool] = [
    compound_interest,
    search_file,
    read_file,
    get_weather,
    get_datetime,
    get_calendar_schedule,
    add_calendar_reminder,
    get_holidays,
]


def get_all_tools() -> list[BaseTool]:
    """Return all tools for the graph. Single place to register new tools."""
    return list(ALL_TOOLS)
