"""
Structured exceptions. User-facing messages are safe; internal details are not exposed.
"""

from __future__ import annotations


class AssistantError(Exception):
    """Base for all assistant errors. Use .message for user-safe text."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConfigError(AssistantError):
    """Missing or invalid configuration (e.g. API key, credentials)."""


class ToolError(AssistantError):
    """Tool execution failed (e.g. file not found, invalid input)."""


class CalendarError(AssistantError):
    """Google Calendar API or OAuth error."""
