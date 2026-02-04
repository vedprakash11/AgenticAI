"""Unit tests for core assistant logic (state, prompts, graph build)."""

from __future__ import annotations

from unittest.mock import patch

import pytest

from core.prompts import build_system_instructions
from core.state import State


def test_build_system_instructions_contains_assistant_name() -> None:
    """System instructions must include the assistant name from config."""
    with patch("core.prompts.ASSISTANT_NAME", "TestAssistant"):
        with patch("core.prompts.USER_NAME", ""):
            instructions = build_system_instructions()
    assert "TestAssistant" in instructions
    assert "personal assistant" in instructions.lower()


def test_build_system_instructions_includes_user_name_when_set() -> None:
    with patch("core.prompts.ASSISTANT_NAME", "A"):
        with patch("core.prompts.USER_NAME", "Alice"):
            instructions = build_system_instructions()
    assert "Alice" in instructions


def test_state_typed_dict_messages_key() -> None:
    """State must have 'messages' key for LangGraph."""
    state: State = {"messages": []}
    assert "messages" in state
    assert state["messages"] == []
