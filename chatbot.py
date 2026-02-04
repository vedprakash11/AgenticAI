from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain.chat_models import init_chat_model
import os
from dotenv import load_dotenv
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
from langchain_groq import ChatGroq
groq_client = ChatGroq(api_key=GROQ_API_KEY, model="llama-3.1-8b-instant")
class State(TypedDict):
    messages:Annotated[list, add_messages]

llm = init_chat_model(model="llama-3.1-8b-instant", model_provider="groq", temperature=0.0)
def chatbot(state:State):
    return {"messages": [llm.invoke(state["messages"])]}
graph_builder = StateGraph(State)
graph_builder.add_node("groqchatbot",chatbot)
graph_builder.add_edge(START,"groqchatbot")
graph_builder.add_edge("groqchatbot",END)


graph = graph_builder.compile()
from IPython.display import Image, display_markdown
try:
    display_markdown(Image(graph.draw_mermaid_png()), raw=True)
except:
    pass
result = graph.invoke({"messages": [{"role": "user", "content": "Hello, how are you?"}]})
print(result["messages"][0].content) 