from typing import Literal
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from app.knowledge.retriever import search_store_policies

KnowledgeCategory = Literal["all", "refund", "activation", "payments", "general"]


class PolicyQueryInput(BaseModel):
    topic_query: str = Field(
        description="Pergunta ou termos-chave sobre regras da loja, reembolso, ativação de chave ou pagamentos."
    )
    category: KnowledgeCategory = Field(
        default="all",
        description="Categoria do documento para refinar a busca: 'refund' (reembolso/cancelamento), 'activation' (ativação Steam/Epic/GOG), 'payments' (formas de pagamento) ou 'all'.",
    )


@tool(args_schema=PolicyQueryInput)
def consult_store_policies(
    topic_query: str,
    category: KnowledgeCategory = "all",
) -> str:
    """Consulta a documentação oficial da Aurora sobre políticas de reembolso, cancelamento, ativação de chaves digitais e pagamentos."""
    return search_store_policies(query=topic_query, category=category)