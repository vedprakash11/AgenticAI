"""Custom exceptions for the assistant. Fail gracefully; no raw stack traces to users."""

from __future__ import annotations


class AssistantError(Exception):
    """Base exception for assistant-related errors."""

    def __init__(self, message: str, *args: object) -> None:
        self.message = message
        super().__init__(message, *args)


class ConfigError(AssistantError):
    """Raised when required configuration (env, credentials) is missing or invalid."""


class CalendarError(AssistantError):
    """Raised when calendar API or OAuth fails."""


class ToolError(AssistantError):
    """Raised when a tool execution fails (file not found, invalid input, etc.)."""
