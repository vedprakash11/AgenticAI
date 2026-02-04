"""Graph state for the assistant. Single source of truth for conversation state."""

from __future__ import annotations

from typing import Annotated

from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class State(TypedDict):
    """Conversation state. Messages are appended via add_messages reducer."""

    messages: Annotated[list, add_messages]
