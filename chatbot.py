"""
Entry point for the assistant. Exposes graph and config for CLI and desktop UI.
Run directly for CLI: python chatbot.py
Import from app.py for the desktop app: from chatbot import graph, ASSISTANT_NAME, USER_NAME
"""

from __future__ import annotations

from utils.config import ASSISTANT_NAME, USER_NAME
from utils.logging_config import setup_logging

# One-time logging setup (CLI and UI both use it)
setup_logging()

from core.assistant import build_graph, run_cli

graph = build_graph()

if __name__ == "__main__":
    run_cli()
