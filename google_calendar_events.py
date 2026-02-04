"""
Standalone script to sign in and cache Google Calendar token (token.pkl).
Run once to authorize; then the assistant can read events and add reminders.
Delegates to integrations.google_calendar.
"""

from __future__ import annotations

import logging

from utils.logging_config import setup_logging

setup_logging()

from integrations.google_calendar import fetch_upcoming_events, get_calendar_service


def main() -> None:
    """Print upcoming events from primary calendar; token is cached on first run."""
    service = get_calendar_service()
    events = fetch_upcoming_events(service, max_results=20)
    if not events:
        print("No upcoming events found.")
        return
    print("Upcoming events (primary calendar):\n")
    for ev in events:
        print(f"  • {ev['summary']}")
        print(f"    {ev['time_range']}")
        if ev.get("description"):
            desc = ev["description"].strip()
            if len(desc) > 80:
                desc = desc[:77] + "..."
            print(f"    {desc}")
        print()
    print("Token saved. You can now use calendar tools in the assistant.")


if __name__ == "__main__":
    main()
