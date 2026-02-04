"""Calendar: upcoming events, add reminder, holidays. Depends on integrations.google_calendar."""

from __future__ import annotations

import logging
from datetime import datetime

from langchain_core.tools import tool

from utils.exceptions import AssistantError, CalendarError, ToolError

logger = logging.getLogger(__name__)


def _calendar_error_message(e: Exception) -> str:
    """User-safe message for calendar failures."""
    if isinstance(e, AssistantError):
        return e.message
    return (
        "Could not access calendar. Run google_calendar_events.py once to sign in and cache the token."
    )


@tool
def get_calendar_schedule(max_results: int = 15) -> str:
    """
    Get upcoming events from the user's primary Google Calendar.

    Args:
        max_results: Maximum number of events to return; default 15.

    Returns:
        Formatted list of events (summary and time range) or an error message.
    """
    try:
        from integrations.google_calendar import fetch_upcoming_events, get_calendar_service
    except ImportError as e:
        return f"Calendar not available: {e}. Install google-api-python-client, google-auth, google-auth-oauthlib."
    try:
        service = get_calendar_service()
        events = fetch_upcoming_events(service, max_results=max_results)
    except Exception as e:
        logger.exception("get_calendar_schedule failed")
        return _calendar_error_message(e)
    if not events:
        return "No upcoming events on your calendar."
    lines = ["Upcoming events (primary calendar):"]
    for ev in events:
        lines.append(f"  • {ev['summary']} — {ev['time_range']}")
    return "\n".join(lines)


@tool
def add_calendar_reminder(
    title: str,
    date: str,
    time: str = "",
    description: str = "",
) -> str:
    """
    Add a reminder or event to the user's Google Calendar.

    Args:
        title: Reminder/event title.
        date: YYYY-MM-DD.
        time: Optional HH:MM (24h); omit for all-day.
        description: Optional description.

    Returns:
        Confirmation message or user-safe error.
    """
    title, date = title.strip(), date.strip()
    if not title:
        return "Please provide a title for the reminder."
    if not date:
        return "Please provide a date (YYYY-MM-DD) for the reminder."
    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        return f"Invalid date '{date}'. Use YYYY-MM-DD (e.g. 2025-02-15)."
    time_str = time.strip() or None
    if time_str:
        try:
            datetime.strptime(time_str, "%H:%M")
        except ValueError:
            try:
                datetime.strptime(time_str, "%H:%M:%S")
            except ValueError:
                return f"Invalid time '{time}'. Use HH:MM 24h (e.g. 14:30)."
    try:
        from integrations.google_calendar import create_event, get_calendar_service
    except ImportError as e:
        return f"Calendar not available: {e}."
    try:
        service = get_calendar_service()
        create_event(
            service,
            summary=title,
            start_date=date,
            start_time=time_str,
            description=description.strip() or None,
        )
    except CalendarError as e:
        return e.message
    except Exception as e:
        logger.exception("add_calendar_reminder failed")
        return _calendar_error_message(e)
    when = f"{date} at {time_str}" if time_str else f"{date} (all day)"
    return f"Added reminder '{title}' for {when}. It's on your calendar with a 10-minute popup reminder."


@tool
def get_holidays(country: str, year: int | None = None) -> str:
    """
    Get public holidays for a country from Google's holiday calendar.

    Args:
        country: e.g. 'india', 'us', 'uk', 'canada', 'australia', 'germany', 'japan'.
        year: Optional; default current year.

    Returns:
        Formatted list of holidays or an error message.
    """
    try:
        from integrations.google_calendar import fetch_holidays, get_calendar_service
    except ImportError as e:
        return f"Holidays not available: {e}."
    try:
        service = get_calendar_service()
        y = year or datetime.now().year
        events = fetch_holidays(
            service,
            country,
            time_min=f"{y}-01-01",
            time_max=f"{y}-12-31",
        )
    except ValueError as e:
        return str(e)
    except Exception as e:
        logger.exception("get_holidays failed")
        return _calendar_error_message(e)
    if not events:
        return f"No holidays found for {country} in {y}."
    lines = [f"Holidays in {country} ({y}):"]
    for ev in events:
        lines.append(f"  • {ev['summary']} — {ev['time_range']}")
    return "\n".join(lines)
