"""Structured logging: console and optional file. Call once at application startup."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from utils.config import PROJECT_ROOT

LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "assistant.log"


def setup_logging(
    level: int = logging.INFO,
    log_to_file: bool = True,
) -> None:
    """
    Configure the root logger. Console at INFO; optional file in logs/assistant.log.
    Idempotent: safe to call multiple times (handlers not duplicated).
    """
    root = logging.getLogger()
    if root.handlers:
        return
    root.setLevel(level)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(formatter)
    root.addHandler(console)
    if log_to_file:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
