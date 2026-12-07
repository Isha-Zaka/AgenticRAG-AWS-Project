from typing import Annotated, TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage

class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    question: str
    query: str
    documents: list[dict]
    sufficient: bool
    attempts: int
    answer: str
    citations: list[dict]
    trace: list[str]
