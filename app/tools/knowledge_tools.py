from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from app.knowledge.retriever import search_store_policies

KnowledgeCategory = Literal["all", "refund", "activation", "payments", "general"]


class PolicyQueryInput(BaseModel):
    topic_query: str = Field(
        description="A question or keywords related to store policies, refund, key activation, or payments."
    )
    category: KnowledgeCategory = Field(
        default="all",
        description="Category of the document to refine the search: 'refund' (reembolso/cancelamento), 'activation' (ativação Steam/Epic/GOG), 'payments' (formas de pagamento), or 'all'.",
    )


@tool(args_schema=PolicyQueryInput)
def consult_store_policies(
    topic_query: str,
    category: KnowledgeCategory = "all",
) -> str:
    """
    Consult the official Aurora store documentation regarding refund, cancellation, digital key activation, and payment policies.

    Args:
        topic_query (str): A question or keywords related to store policies, refund, key activation, or payments.
        category (KnowledgeCategory): The category of the document to refine the search: 'refund' (refund/cancellation), 'activation' (Steam/Epic/GOG activation), 'payments' (payment methods), or 'all'.
    Returns:
        str: A summary of the relevant store policies based on the query and category.
    """
    return search_store_policies(query=topic_query, category=category)