from typing import Literal
from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from app.agents.customer_support.nodes import call_support_model, fallback_node
from app.agents.customer_support.state import SupportAgentState
from app.tools import ALL_SUPPORT_TOOLS

MAX_TOOL_STEPS_PER_TURN = 4


def _count_recent_tool_messages(messages: list) -> int:
    count = 0
    for msg in reversed(messages):
        if isinstance(msg, ToolMessage):
            count += 1
        elif not isinstance(msg, AIMessage):
            break
    return count


def route_after_agent(state: SupportAgentState) -> Literal["tools", "fallback", "__end__"]:
    messages = state.get("messages", [])
    if not messages:
        return "fallback"

    last_message = messages[-1]
    if not isinstance(last_message, AIMessage):
        return "fallback"

    if getattr(last_message, "tool_calls", None):
        if _count_recent_tool_messages(messages) >= MAX_TOOL_STEPS_PER_TURN:
            return "fallback"
        return "tools"

    content = (
        last_message.content
        if isinstance(last_message.content, str)
        else "".join(
            block.get("text", "")
            for block in last_message.content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    ).strip()

    if not content or "[FALLBACK]" in content.upper():
        return "fallback"

    return "__end__"


def build_customer_support_graph(checkpointer: BaseCheckpointSaver):
    workflow = StateGraph(SupportAgentState)
    workflow.add_node("agent", call_support_model)
    workflow.add_node("tools", ToolNode(ALL_SUPPORT_TOOLS))
    workflow.add_node("fallback", fallback_node)

    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            "fallback": "fallback",
            "__end__": END,
        },
    )
    workflow.add_edge("tools", "agent")
    workflow.add_edge("fallback", END)

    return workflow.compile(checkpointer=checkpointer)