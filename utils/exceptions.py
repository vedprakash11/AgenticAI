"""Structured exceptions for the assistant. User-facing messages are safe."""

from __future__ import annotations


class AssistantError(Exception):
    """Base for all assistant errors. Do not expose internals to users."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ConfigError(AssistantError):
    """Missing or invalid configuration (e.g. API key, credentials)."""


class ToolError(AssistantError):
    """Tool execution failed (file not found, invalid input, etc.)."""


class CalendarError(AssistantError):
    """Google Calendar API or OAuth error."""
