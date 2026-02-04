"""File search and read tools. Paths resolved against filesystem; no network."""

from __future__ import annotations

import fnmatch
import logging
from pathlib import Path

from langchain_core.tools import tool

from utils.config import READ_FILE_MAX_CHARS

logger = logging.getLogger(__name__)

MAX_SEARCH_RESULTS = 50


@tool
def search_file(folder_path: str, filename: str) -> str:
    """
    Search for files matching a name or glob pattern in a folder (recursive).

    Args:
        folder_path: Directory to search (e.g. '.' or absolute path).
        filename: Exact name or pattern (e.g. '*.py', 'chatbot.py').

    Returns:
        Newline-separated list of matching paths, or an error message.
    """
    folder = Path(folder_path).resolve()
    if not folder.is_dir():
        return f"Error: Folder not found or not a directory: {folder_path}"
    matches = [
        str(p)
        for p in folder.rglob("*")
        if p.is_file() and fnmatch.fnmatch(p.name, filename)
    ]
    if not matches:
        return f"No files matching '{filename}' found in {folder_path}"
    lines = ["Found:", *matches[:MAX_SEARCH_RESULTS]]
    if len(matches) > MAX_SEARCH_RESULTS:
        lines.append(f"... and {len(matches) - MAX_SEARCH_RESULTS} more.")
    logger.info("search_file", extra={"folder": str(folder), "pattern": filename, "count": len(matches)})
    return "\n".join(lines)


@tool
def read_file(file_path: str) -> str:
    """
    Read text content of a file. Truncates at READ_FILE_MAX_CHARS to stay within token limits.

    Args:
        file_path: Path to the file (e.g. 'chatbot.py' or absolute path).

    Returns:
        File content or a user-safe error string. Binary or permission-denied files return an error.
    """
    path = Path(file_path).resolve()
    if not path.exists():
        return f"Error: File not found: {file_path}"
    if not path.is_file():
        return f"Error: Not a file (may be a directory): {file_path}"
    try:
        raw = path.read_bytes()
    except PermissionError:
        return f"Error: Permission denied reading: {file_path}"
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        text = raw.decode("utf-8", errors="replace")
        if sum(1 for c in text if c == "\ufffd") > min(100, len(text) // 10):
            return f"Error: File appears to be binary or non-text: {file_path}"
    if len(text) > READ_FILE_MAX_CHARS:
        text = text[:READ_FILE_MAX_CHARS] + "\n\n[Content truncated for length.]"
    logger.info("read_file", extra={"path": str(path), "chars": len(text)})
    return text
