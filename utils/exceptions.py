"""Application-specific exceptions. User-facing messages are safe; no internal leaks."""

from __future__ import annotations


class AssistantError(Exception):
    """Base for all assistant errors. Subclasses expose a safe .message to users."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConfigError(AssistantError):
    """Missing or invalid configuration (e.g. API key, credentials path)."""


class ToolError(AssistantError):
    """Tool execution failed (invalid input, file not found, permission denied, etc.)."""


class CalendarError(AssistantError):
    """Google Calendar API or OAuth error."""
