"""
Entry point for the assistant. Exposes graph and config for CLI and UI.
Run directly for CLI; import graph, ASSISTANT_NAME, USER_NAME for app.py.
"""

from __future__ import annotations

from utils.config import ASSISTANT_NAME, USER_NAME
from utils.logging_config import setup_logging

setup_logging()

from core.assistant import build_graph, run_cli

graph = build_graph()

if __name__ == "__main__":
    run_cli()
