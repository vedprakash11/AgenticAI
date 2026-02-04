"""Tests for core assistant (graph build, state)."""

from __future__ import annotations

import os

import pytest

from core.prompts import build_system_instructions
from core.state import State


def test_state_typed_dict() -> None:
    """State is a TypedDict with messages key."""
    state: State = {"messages": []}
    assert "messages" in state
    assert isinstance(state["messages"], list)


def test_build_system_instructions_contains_assistant_name() -> None:
    """System prompt includes placeholder for assistant name."""
    instructions = build_system_instructions()
    assert "assistant" in instructions.lower() or "Assistant" in instructions
    assert "compound_interest" in instructions
    assert "get_weather" in instructions


@pytest.mark.skipif(not os.getenv("GROQ_API_KEY"), reason="GROQ_API_KEY not set")
def test_build_graph_smoke() -> None:
    """Graph builds when GROQ_API_KEY is set (integration smoke test)."""
    from core.assistant import build_graph
    graph = build_graph()
    assert graph is not None
    assert hasattr(graph, "invoke")