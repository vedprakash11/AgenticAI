"""Calendar tools: schedule, reminders, holidays. Depend on integrations.google_calendar."""

from __future__ import annotations

import logging
import time
from datetime import datetime

from langchain_core.tools import tool

from utils.metrics import record_tool_call
from utils.validation import validate_date_yyyy_mm_dd, validate_time_hh_mm

logger = logging.getLogger(__name__)


def _user_safe_calendar_error(e: Exception) -> str:
    """Return a user-safe message for calendar/tool errors."""
    from utils.exceptions import AssistantError
    if isinstance(e, AssistantError):
        return e.message
    return "Could not complete the calendar action. Ensure token.pkl exists (run google_calendar_events.py once) and you have write access for reminders."


@tool
def get_calendar_schedule(max_results: int = 15) -> str:
    """Get upcoming events, meetings, or schedule from the user's primary Google Calendar. Optional argument: max_results (default 15) — how many events to return. Use when the user asks about their schedule, meetings, events, calendar, or what they have coming up."""
    start = time.perf_counter()
    try:
        from integrations.google_calendar import get_calendar_service, fetch_upcoming_events
    except ImportError as e:
        return f"Calendar not available: {e}. Install google-api-python-client, google-auth, google-auth-oauthlib and add credentials."
    try:
        service = get_calendar_service()
        events = fetch_upcoming_events(service, max_results=max_results)
    except Exception as e:
        logger.exception("get_calendar_schedule failed")
        return _user_safe_calendar_error(e)
    if not events:
        out = "No upcoming events on your calendar."
    else:
        lines = ["Upcoming events (primary calendar):"]
        for ev in events:
            lines.append(f"  • {ev['summary']} — {ev['time_range']}")
        out = "\n".join(lines)
    record_tool_call("get_calendar_schedule", (time.perf_counter() - start) * 1000)
    return out


@tool
def add_calendar_reminder(
    title: str,
    date: str,
    time: str = "",
    description: str = "",
) -> str:
    """Add a reminder or event to the user's Google Calendar. Arguments: title (reminder/event title), date (YYYY-MM-DD), time (optional, HH:MM in 24h format; omit or leave empty for all-day), description (optional). Use when the user asks to add a reminder, create an event, or put something on their calendar."""
    start = time.perf_counter()
    title = title.strip()
    date = date.strip()
    if not title:
        return "Error: Please provide a title for the reminder."
    ok, msg = validate_date_yyyy_mm_dd(date)
    if not ok:
        return f"Error: {msg}"
    ok, time_str, err = validate_time_hh_mm(time if time else None)
    if not ok:
        return f"Error: {err}"
    try:
        from integrations.google_calendar import get_calendar_service, create_event
    except ImportError as e:
        return f"Calendar not available: {e}. Install Google Calendar dependencies and add credentials."
    try:
        service = get_calendar_service()
        create_event(
            service,
            summary=title,
            start_date=date,
            start_time=time_str,
            description=description.strip() or None,
        )
    except Exception as e:
        logger.exception("add_calendar_reminder failed")
        return _user_safe_calendar_error(e)
    when = f"{date} at {time_str}" if time_str else f"{date} (all day)"
    record_tool_call("add_calendar_reminder", (time.perf_counter() - start) * 1000)
    return f"Added reminder '{title}' for {when}. It's on your calendar with a 10-minute popup reminder."


@tool
def get_holidays(country: str, year: int | None = None) -> str:
    """Get public holidays for a country. Argument: country (e.g. 'india', 'us', 'uk', 'canada', 'australia', 'germany', 'japan'). Optional: year (default current year). Use when the user asks about holidays, public holidays, or bank holidays for a country."""
    start = time.perf_counter()
    try:
        from integrations.google_calendar import get_calendar_service, fetch_holidays
    except ImportError as e:
        return f"Holidays not available: {e}. Install Google Calendar dependencies and run google_calendar_events.py to create token.pkl."
    try:
        service = get_calendar_service()
        y = year or datetime.now().year
        time_min = f"{y}-01-01"
        time_max = f"{y}-12-31"
        events = fetch_holidays(service, country, time_min=time_min, time_max=time_max)
    except ValueError as e:
        return str(e)
    except Exception as e:
        logger.exception("get_holidays failed")
        return _user_safe_calendar_error(e)
    if not events:
        out = f"No holidays found for {country} in {y}."
    else:
        lines = [f"Holidays in {country} ({y}):"]
        for ev in events:
            lines.append(f"  • {ev['summary']} — {ev['time_range']}")
        out = "\n".join(lines)
    record_tool_call("get_holidays", (time.perf_counter() - start) * 1000)
    return out
