"""File search and file read tools."""

from __future__ import annotations

import fnmatch
import logging
from pathlib import Path

from langchain_core.tools import tool

from utils.config import READ_FILE_MAX_CHARS
from utils.exceptions import ToolError

logger = logging.getLogger(__name__)

MAX_SEARCH_RESULTS = 50


@tool
def search_file(folder_path: str, filename: str) -> str:
    """Search for a file or files matching a name (or pattern) within a folder. folder_path is the directory to search in (e.g. '.' for current directory, or an absolute path). filename is the exact file name or a glob pattern (e.g. 'chatbot.py', '*.txt'). Searches the folder and all subfolders recursively."""
    folder = Path(folder_path).resolve()
    if not folder.is_dir():
        return f"Error: Folder not found or not a directory: {folder_path}"
    matches = []
    for path in folder.rglob("*"):
        if path.is_file() and fnmatch.fnmatch(path.name, filename):
            matches.append(str(path))
    logger.info("search_file completed", extra={"folder_path": folder_path, "filename": filename, "match_count": len(matches)})
    if not matches:
        return f"No files matching '{filename}' found in {folder_path}"
    lines = ["Found:", *matches[:MAX_SEARCH_RESULTS]]
    if len(matches) > MAX_SEARCH_RESULTS:
        lines.append(f"... and {len(matches) - MAX_SEARCH_RESULTS} more.")
    return "\n".join(lines)


@tool
def read_file(file_path: str) -> str:
    """Read the text content of a file. Argument: file_path (path to the file, e.g. 'chatbot.py' or full path). Works for text files (code, txt, json, etc.). Returns file content or an error if the file cannot be read (missing, binary, or permission denied). Large files are truncated."""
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
        try:
            text = raw.decode("utf-8", errors="replace")
            if sum(1 for c in text if c == "\ufffd") > min(100, len(text) // 10):
                return f"Error: File appears to be binary or non-text: {file_path}"
        except Exception:
            return f"Error: Could not read as text: {file_path}"
    if len(text) > READ_FILE_MAX_CHARS:
        text = text[:READ_FILE_MAX_CHARS] + "\n\n[Content truncated for length.]"
    logger.info("read_file completed", extra={"file_path": file_path, "chars_read": len(text)})
    return text
