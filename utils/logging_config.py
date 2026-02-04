"""Configure logging: console + file, INFO/WARNING/ERROR."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from utils.config import PROJECT_ROOT

LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOG_DIR / "assistant.log"

# Max size per log file, keep 3 backups
_FILE_HANDLER = None


def setup_logging(
    level: int = logging.INFO,
    log_to_file: bool = True,
) -> None:
    """
    Configure root logger: console and optional file.

    Args:
        level: Logging level (default INFO).
        log_to_file: If True, also log to logs/assistant.log.
    """
    root = logging.getLogger()
    root.setLevel(level)
    if root.handlers:
        return  # Already configured

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console = logging.StreamHandler(sys.stdout)
    console.setLevel(level)
    console.setFormatter(fmt)
    root.addHandler(console)

    if log_to_file:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        try:
            from logging.handlers import RotatingFileHandler
            file_handler = RotatingFileHandler(
                LOG_FILE,
                maxBytes=2 * 1024 * 1024,  # 2 MB
                backupCount=3,
                encoding="utf-8",
            )
            file_handler.setLevel(level)
            file_handler.setFormatter(fmt)
            root.addHandler(file_handler)
        except OSError:
            root.debug("Could not create log file %s", LOG_FILE)
