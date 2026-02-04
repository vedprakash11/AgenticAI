"""
Google Calendar integration: read events, add reminders, and read holidays.
Run this script once to sign in; it writes token.pkl with permission to:
- Read your calendar (including upcoming events)
- Create events/reminders (write)
- Read holiday calendars (public country holiday calendars)
"""

from __future__ import annotations

import json
import os
import pickle
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------

# Single scope: view and edit events on all calendars (read + write).
# Covers: your events, adding reminders, and reading holiday calendars.
# If you had calendar.readonly before, delete token.pkl and run this script again.
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]
SCRIPT_DIR = Path(__file__).resolve().parent
CREDENTIALS_PATH = SCRIPT_DIR / "credentials.json"
TOKEN_PATH = SCRIPT_DIR / "token.pkl"

# -----------------------------------------------------------------------------
# Credentials loading
# -----------------------------------------------------------------------------


def _load_credentials_dict() -> dict:
    """Load OAuth client config from credentials.json or .env."""
    if CREDENTIALS_PATH.exists():
        with open(CREDENTIALS_PATH, encoding="utf-8") as f:
            return json.load(f)

    load_dotenv(SCRIPT_DIR / ".env")
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise FileNotFoundError(
            f"Missing credentials: put OAuth config in {CREDENTIALS_PATH} or set "
            "GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env"
        )
    return {
        "installed": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": ["http://localhost"],
        }
    }


def _get_credentials() -> Credentials:
    """Obtain valid user credentials, using cached token or running OAuth flow."""
    creds = None
    if TOKEN_PATH.exists():
        with open(TOKEN_PATH, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_config(
                _load_credentials_dict(), SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "wb") as f:
            pickle.dump(creds, f)
        print("Token saved to token.pkl (calendar read + write, holiday calendars).")

    return creds


# -----------------------------------------------------------------------------
# Calendar service
# -----------------------------------------------------------------------------


def get_calendar_service():
    """
    Return a reusable Google Calendar API service (read + write).
    Token in token.pkl allows: reading events, adding reminders, reading holidays.
    """
    creds = _get_credentials()
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


# -----------------------------------------------------------------------------
# Events fetching
# -----------------------------------------------------------------------------


def _format_event_time(start: dict, end: dict) -> str:
    """Return a human-readable time range for an event (dateTime or all-day date)."""
    if "dateTime" in start:
        return f"{start['dateTime']} – {end.get('dateTime', '')}"
    # All-day: start/end are 'date' (YYYY-MM-DD)
    start_date = start.get("date", "?")
    end_date = end.get("date", "?")
    if start_date == end_date:
        return f"All day ({start_date})"
    return f"All day {start_date} – {end_date}"


def fetch_upcoming_events(
    service,
    calendar_id: str = "primary",
    max_results: int = 50,
    time_min: str | None = None,
) -> list[dict]:
    """
    Fetch upcoming events from the given calendar.

    Handles both dateTime (timed) and date (all-day) events.
    Returns list of event dicts with normalized 'start_display' and 'end_display'
    for consistent handling downstream.

    Args:
        service: Calendar API service from get_calendar_service().
        calendar_id: Calendar ID (default 'primary').
        max_results: Maximum number of events to return.
        time_min: RFC3339 datetime string for lower bound; if None, uses now.

    Returns:
        List of event dicts; each includes summary, start_display, end_display,
        and is_all_day.
    """
    if time_min is None:
        time_min = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    try:
        events_result = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min,
                maxResults=max_results,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
    except HttpError as e:
        raise RuntimeError(f"Calendar API error: {e}") from e

    events = events_result.get("items", [])
    normalized = []

    for ev in events:
        start = ev.get("start", {})
        end = ev.get("end", {})

        if "dateTime" in start:
            start_display = start["dateTime"]
            end_display = end.get("dateTime", "")
            is_all_day = False
        else:
            start_display = start.get("date", "")
            end_display = end.get("date", "")
            is_all_day = True

        normalized.append({
            "id": ev.get("id"),
            "summary": ev.get("summary", "(No title)"),
            "start": start,
            "end": end,
            "start_display": start_display,
            "end_display": end_display,
            "is_all_day": is_all_day,
            "time_range": _format_event_time(start, end),
            "description": ev.get("description", ""),
        })

    return normalized


# -----------------------------------------------------------------------------
# Holiday calendars (read-only, public country calendars)
# -----------------------------------------------------------------------------

# Google holiday calendar IDs (en.{country}#holiday@group.v.calendar.google.com)
HOLIDAY_CALENDAR_IDS = {
    "india": "en.indian#holiday@group.v.calendar.google.com",
    "in": "en.indian#holiday@group.v.calendar.google.com",
    "us": "en.usa#holiday@group.v.calendar.google.com",
    "usa": "en.usa#holiday@group.v.calendar.google.com",
    "uk": "en.uk#holiday@group.v.calendar.google.com",
    "united kingdom": "en.uk#holiday@group.v.calendar.google.com",
    "canada": "en.canadian#holiday@group.v.calendar.google.com",
    "ca": "en.canadian#holiday@group.v.calendar.google.com",
    "australia": "en.australian#holiday@group.v.calendar.google.com",
    "au": "en.australian#holiday@group.v.calendar.google.com",
    "germany": "en.german#holiday@group.v.calendar.google.com",
    "de": "en.german#holiday@group.v.calendar.google.com",
    "japan": "en.japanese#holiday@group.v.calendar.google.com",
    "jp": "en.japanese#holiday@group.v.calendar.google.com",
}


def fetch_holidays(
    service,
    country: str,
    time_min: str | None = None,
    time_max: str | None = None,
) -> list[dict]:
    """
    Fetch public holidays for a country from Google's holiday calendar.

    Args:
        service: Calendar API service from get_calendar_service().
        country: Country key (e.g. 'india', 'in', 'us', 'uk', 'canada', 'australia', 'germany', 'japan').
        time_min: Start of range (RFC3339 or YYYY-MM-DD); default start of current year.
        time_max: End of range (RFC3339 or YYYY-MM-DD); default end of current year.

    Returns:
        List of event dicts with summary, start, end, time_range (same shape as fetch_upcoming_events).
    """
    calendar_id = HOLIDAY_CALENDAR_IDS.get(country.strip().lower())
    if not calendar_id:
        supported = ", ".join(sorted(set(HOLIDAY_CALENDAR_IDS.keys())))
        raise ValueError(f"Unknown country '{country}'. Supported: {supported}")

    now = datetime.now(timezone.utc)
    if time_min is None:
        time_min = now.replace(month=1, day=1).strftime("%Y-%m-%dT00:00:00Z")
    elif len(time_min) == 10:
        time_min = f"{time_min}T00:00:00Z"
    if time_max is None:
        time_max = now.replace(month=12, day=31, hour=23, minute=59).strftime("%Y-%m-%dT23:59:59Z")
    elif len(time_max) == 10:
        time_max = f"{time_max}T23:59:59Z"

    try:
        events_result = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min,
                timeMax=time_max,
                singleEvents=True,
                orderBy="startTime",
            )
            .execute()
        )
    except HttpError as e:
        raise RuntimeError(f"Calendar API error reading holidays: {e}") from e

    events = events_result.get("items", [])
    normalized = []
    for ev in events:
        start = ev.get("start", {})
        end = ev.get("end", {})
        if "dateTime" in start:
            start_display = start["dateTime"]
            end_display = end.get("dateTime", "")
            is_all_day = False
        else:
            start_display = start.get("date", "")
            end_display = end.get("date", "")
            is_all_day = True
        normalized.append({
            "id": ev.get("id"),
            "summary": ev.get("summary", "(No title)"),
            "start": start,
            "end": end,
            "start_display": start_display,
            "end_display": end_display,
            "is_all_day": is_all_day,
            "time_range": _format_event_time(start, end),
            "description": ev.get("description", ""),
        })
    return normalized


# -----------------------------------------------------------------------------
# Create event / reminder
# -----------------------------------------------------------------------------

# Default timezone for new events (ISO; use local for user's machine)
DEFAULT_TIMEZONE = "UTC"


def create_event(
    service,
    summary: str,
    start_date: str,
    start_time: str | None = None,
    duration_minutes: int = 60,
    description: str | None = None,
    calendar_id: str = "primary",
) -> dict:
    """
    Create a calendar event (or all-day reminder).

    Args:
        service: Calendar API service from get_calendar_service().
        summary: Event title.
        start_date: Date as YYYY-MM-DD.
        start_time: Time as HH:MM (24h), or None for all-day.
        duration_minutes: Length in minutes (for timed events).
        description: Optional description.
        calendar_id: Calendar ID (default 'primary').

    Returns:
        The created event dict from the API.
    """
    body = {"summary": summary}
    if description:
        body["description"] = description

    if start_time is None or start_time.strip() == "":
        # All-day event
        body["start"] = {"date": start_date}
        # End is next day for all-day
        try:
            dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = dt + timedelta(days=1)
            body["end"] = {"date": end_dt.strftime("%Y-%m-%d")}
        except ValueError:
            body["end"] = {"date": start_date}
    else:
        # Timed event: build RFC3339 with local timezone offset
        start_dt_str = f"{start_date}T{start_time.strip()}:00"
        try:
            local_dt = datetime.strptime(start_dt_str, "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            local_dt = datetime.strptime(f"{start_date}T{start_time.strip()}", "%Y-%m-%dT%H:%M")
        local_dt = local_dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
        end_dt = local_dt + timedelta(minutes=duration_minutes)
        body["start"] = {"dateTime": local_dt.isoformat()}
        body["end"] = {"dateTime": end_dt.isoformat()}

    # Default reminder: popup 10 minutes before
    body["reminders"] = {"useDefault": False, "overrides": [{"method": "popup", "minutes": 10}]}

    try:
        created = (
            service.events()
            .insert(calendarId=calendar_id, body=body)
            .execute()
        )
        return created
    except HttpError as e:
        raise RuntimeError(f"Calendar API error: {e}") from e


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------


def main() -> None:
    service = get_calendar_service()
    events = fetch_upcoming_events(service, max_results=20)

    if not events:
        print("No upcoming events found.")
        return

    print(f"Upcoming events (primary calendar):\n")
    for ev in events:
        print(f"  • {ev['summary']}")
        print(f"    {ev['time_range']}")
        if ev.get("description"):
            desc = ev["description"].strip()
            if len(desc) > 80:
                desc = desc[:77] + "..."
            print(f"    {desc}")
        print()


if __name__ == "__main__":
    main()
