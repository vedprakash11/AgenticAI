from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain.chat_models import init_chat_model
from langchain_core.tools import tool
from langchain_core.messages import SystemMessage, HumanMessage
import os
from dotenv import load_dotenv
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
from langchain_groq import ChatGroq
groq_client = ChatGroq(api_key=GROQ_API_KEY, model="llama-3.1-8b-instant")


@tool
def compound_interest(
    principal: float,
    rate_percent: float,
    time_years: float,
    compounds_per_year: int = 1,
) -> str:
    """Calculate compound interest. Principal is the initial amount, rate_percent is the annual interest rate as a percentage (e.g. 5 for 5%), time_years is the duration in years, and compounds_per_year is how many times per year interest is compounded (default 1 for annual)."""
    r = rate_percent / 100.0
    amount = principal * (1 + r / compounds_per_year) ** (compounds_per_year * time_years)
    interest = amount - principal
    return (
        f"Principal: {principal}, Rate: {rate_percent}%, Time: {time_years} years, "
        f"Compounds/year: {compounds_per_year} → Final amount: {amount:.2f}, Interest earned: {interest:.2f}"
    )


SYSTEM_INSTRUCTIONS = """You are a helpful assistant with access to a compound interest calculator tool.

When the user asks to calculate compound interest (or similar), you MUST have these values before calling the tool:
- principal (initial amount in dollars or local currency)
- rate_percent (annual interest rate as a percentage, e.g. 5 for 5%)
- time_years (duration in years)
- compounds_per_year (optional; default is 1 for annual compounding)

If the user does not provide any of these (principal, rate, or time), do NOT call the tool and do NOT invent or guess values. Instead, reply by asking the user for the missing information in a friendly way. Only call the compound_interest tool when you have at least principal, rate_percent, and time_years from the user."""


class State(TypedDict):
    messages: Annotated[list, add_messages]


llm = init_chat_model(model="llama-3.1-8b-instant", model_provider="groq", temperature=0.0)
tools = [compound_interest]
llm_with_tools = llm.bind_tools(tools)
tool_node = ToolNode(tools)


def chatbot(state: State):
    messages_with_system = [SystemMessage(content=SYSTEM_INSTRUCTIONS)] + list(state["messages"])
    return {"messages": [llm_with_tools.invoke(messages_with_system)]}


def should_continue(state: State):
    last = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return "end"


graph_builder = StateGraph(State)
graph_builder.add_node("groqchatbot", chatbot)
graph_builder.add_node("tools", tool_node)
graph_builder.add_edge(START, "groqchatbot")
graph_builder.add_conditional_edges("groqchatbot", should_continue, {"tools": "tools", "end": END})
graph_builder.add_edge("tools", "groqchatbot")


graph = graph_builder.compile()

messages = []
while True:
    user_input = input("You: ").strip()
    if not user_input:
        continue
    messages.append(HumanMessage(content=user_input))
    result = graph.invoke({"messages": messages})
    messages = result["messages"]
    last_message = messages[-1]
    bot_reply = last_message.content if hasattr(last_message, "content") and last_message.content else str(last_message)
    print("Bot:", bot_reply)