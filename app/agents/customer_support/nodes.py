from typing import Literal
from langchain_core.messages import AIMessage, SystemMessage
from app.agents.customer_support.prompts import CUSTOMER_SUPPORT_SYSTEM_PROMPT
from app.agents.customer_support.state import SupportAgentState
from app.llm.llm_factory import get_llm
from app.tools import ALL_SUPPORT_TOOLS
import os

SUPPORT_EMAIL = os.getenv("SUPPORT_EMAIL")
if not SUPPORT_EMAIL:
    raise ValueError("SUPPORT_EMAIL environment variable is not set.")


def call_support_model(state: SupportAgentState) -> dict:
    llm = get_llm().bind_tools(ALL_SUPPORT_TOOLS)
    messages = [
        SystemMessage(content=CUSTOMER_SUPPORT_SYSTEM_PROMPT),
        *state["messages"],
    ]

    response = llm.invoke(messages)
    return {"messages": [response]}


def route_after_model(state: SupportAgentState) -> Literal["tools", "__end__"]:
    last_message = state["messages"][-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "tools"
    return "__end__"

FALLBACK_SUPPORT_MESSAGE = (
    "We couldn't find enough information to safely resolve your request.\n\n"
    "But don't worry! Our support team will be happy to review your case "
    "and provide further assistance.\n\n"
    "You can contact us through our official support channels:\n"
    f"- **Email:** {SUPPORT_EMAIL}\n"
    f"- **Support Center:** Log in to your account, go to **My Orders**, "
    "and select **Open Ticket**.\n\n"
    "Our team will get back to you as soon as possible.\n\n"
    "To help us investigate your request, we recommend providing your "
    "**order number** (e.g., `ORD-XXXX`) and briefly describing the issue.\n\n"
    "Thank you for your understanding and for choosing AuroraWebStore!"
)


def fallback_node(state: SupportAgentState) -> dict:
    return {"messages": [AIMessage(content=FALLBACK_SUPPORT_MESSAGE)]}