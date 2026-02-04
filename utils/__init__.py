"""Shared utilities: config, exceptions, logging."""

from utils.config import (
    ASSISTANT_NAME,
    CREDENTIALS_PATH,
    GROQ_API_KEY,
    OPENAI_WEATHER_KEY,
    PROJECT_ROOT,
    READ_FILE_MAX_CHARS,
    TOKEN_PATH,
    USER_NAME,
    get_env,
    require_groq_key,
)
from utils.exceptions import AssistantError, CalendarError, ConfigError, ToolError
from utils.logging_config import setup_logging

__all__ = [
    "ASSISTANT_NAME",
    "AssistantError",
    "CalendarError",
    "ConfigError",
    "CREDENTIALS_PATH",
    "get_env",
    "GROQ_API_KEY",
    "OPENAI_WEATHER_KEY",
    "PROJECT_ROOT",
    "READ_FILE_MAX_CHARS",
    "require_groq_key",
    "setup_logging",
    "TOKEN_PATH",
    "ToolError",
    "USER_NAME",
]
