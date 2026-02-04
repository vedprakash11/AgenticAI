"""
Google Calendar integration: read events, add reminders, read holidays.
Uses config for paths; raises CalendarError on API/auth failures.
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

from utils.config import CREDENTIALS_PATH, PROJECT_ROOT, TOKEN_PATH
from utils.exceptions import CalendarError

SCOPES = ["https://www.googleapis.com/auth/calendar.events"]

# Holiday calendar IDs (public country calendars)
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


def _load_credentials_dict() -> dict:
    """Load OAuth client config from credentials.json or .env."""
    if CREDENTIALS_PATH.exists():
        with open(CREDENTIALS_PATH, encoding="utf-8") as f:
            return json.load(f)
    load_dotenv(PROJECT_ROOT / ".env")
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        raise CalendarError(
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
            flow = InstalledAppFlow.from_client_config(_load_credentials_dict(), SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_PATH, "wb") as f:
            pickle.dump(creds, f)
    return creds


def get_calendar_service():
    """Return Google Calendar API service (read + write). Token at TOKEN_PATH."""
    creds = _get_credentials()
    return build("calendar", "v3", credentials=creds, cache_discovery=False)


def _format_event_time(start: dict, end: dict) -> str:
    """Human-readable time range for an event (dateTime or all-day)."""
    if "dateTime" in start:
        return f"{start['dateTime']} – {end.get('dateTime', '')}"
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
    Handles both dateTime and date (all-day) events.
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
        raise CalendarError(f"Calendar API error: {e}") from e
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


def fetch_holidays(
    service,
    country: str,
    time_min: str | None = None,
    time_max: str | None = None,
) -> list[dict]:
    """Fetch public holidays for a country from Google's holiday calendar."""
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
        raise CalendarError(f"Calendar API error reading holidays: {e}") from e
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


def create_event(
    service,
    summary: str,
    start_date: str,
    start_time: str | None = None,
    duration_minutes: int = 60,
    description: str | None = None,
    calendar_id: str = "primary",
) -> dict:
    """Create a calendar event (or all-day reminder). Returns created event dict."""
    body = {"summary": summary}
    if description:
        body["description"] = description
    if start_time is None or start_time.strip() == "":
        body["start"] = {"date": start_date}
        try:
            dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = dt + timedelta(days=1)
            body["end"] = {"date": end_dt.strftime("%Y-%m-%d")}
        except ValueError:
            body["end"] = {"date": start_date}
    else:
        start_dt_str = f"{start_date}T{start_time.strip()}:00"
        try:
            local_dt = datetime.strptime(start_dt_str, "%Y-%m-%dT%H:%M:%S")
        except ValueError:
            local_dt = datetime.strptime(f"{start_date}T{start_time.strip()}", "%Y-%m-%dT%H:%M")
        local_dt = local_dt.replace(tzinfo=datetime.now().astimezone().tzinfo)
        end_dt = local_dt + timedelta(minutes=duration_minutes)
        body["start"] = {"dateTime": local_dt.isoformat()}
        body["end"] = {"dateTime": end_dt.isoformat()}
    body["reminders"] = {"useDefault": False, "overrides": [{"method": "popup", "minutes": 10}]}
    try:
        return (
            service.events()
            .insert(calendarId=calendar_id, body=body)
            .execute()
        )
    except HttpError as e:
        raise CalendarError(f"Calendar API error: {e}") from e
