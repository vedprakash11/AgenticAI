"""
Build and run the assistant graph. Composes LLM, tools, and state; no tool implementations here.
"""

from __future__ import annotations

import logging
from pathlib import Path

from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from core.prompts import build_system_instructions
from core.state import State
from tools import ALL_TOOLS
from utils.config import ASSISTANT_NAME, USER_NAME, require_groq_key

logger = logging.getLogger(__name__)


def build_graph():
    """
    Compile the LangGraph: START -> chatbot <-> tools -> END.
    Requires GROQ_API_KEY. Tools are bound to the LLM; ToolNode executes them.
    """
    require_groq_key()
    llm = init_chat_model(
        model="llama-3.1-8b-instant",
        model_provider="groq",
        temperature=0.0,
    )
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    tool_node = ToolNode(ALL_TOOLS)
    system_instructions = build_system_instructions()

    def chatbot_node(state: State):
        messages = [SystemMessage(content=system_instructions)] + list(state["messages"])
        return {"messages": [llm_with_tools.invoke(messages)]}

    builder = StateGraph(State)
    builder.add_node("groqchatbot", chatbot_node)
    builder.add_node("tools", tool_node)
    builder.add_edge(START, "groqchatbot")
    builder.add_conditional_edges(
        "groqchatbot",
        tools_condition,
        path_map={"tools": "tools", "__end__": END},
    )
    builder.add_edge("tools", "groqchatbot")
    return builder.compile()


def run_cli() -> None:
    """Run the command-line chat loop. Writes graph image to agent_graph.png when possible."""
    graph = build_graph()
    try:
        png_bytes = graph.get_graph().draw_mermaid_png()
        (Path(__file__).resolve().parent.parent / "agent_graph.png").write_bytes(png_bytes)
        logger.info("Graph image written to agent_graph.png")
    except Exception as e:
        logger.debug("Could not write graph image: %s", e)
    greeting = f"Hi{f', {USER_NAME}' if USER_NAME else ''}! I'm {ASSISTANT_NAME}, your personal assistant."
    print("\n" + "=" * 60)
    print(greeting)
    print("I can help with your calendar, weather, files, time, and more.")
    print("Type your request below (or 'quit' to exit).")
    print("=" * 60 + "\n")
    messages = []
    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit", "bye", "q"):
            print(f"{ASSISTANT_NAME}: Goodbye! See you soon.")
            break
        messages.append(HumanMessage(content=user_input))
        try:
            result = graph.invoke({"messages": messages})
            messages = result["messages"]
            last = messages[-1]
            reply = (
                last.content
                if hasattr(last, "content") and last.content
                else str(last)
            )
            print(f"{ASSISTANT_NAME}:", reply)
        except Exception as e:
            logger.exception("CLI invoke failed")
            print(f"{ASSISTANT_NAME}: Sorry, something went wrong. Please try again.")
