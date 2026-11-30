# Aurora AI

Aurora AI is an independent Python service designed to provide AI-powered customer support for **AuroraWebStore**.

**Main purpose:** AI-powered customer support for AuroraWebStore.

## Planned Technology Stack

- **Python 3.13**
- **FastAPI**
- **LangChain**
- **LangGraph**
- **PostgreSQL**
- **pgvector**

## High-Level Architecture

- **Independent AI service:** Decoupled service responsible for AI workflows and customer support orchestration.
- **Communication with AuroraWebStore through REST API:** Integrates with the AuroraWebStore backend via REST endpoints.
- **RAG-based knowledge retrieval:** Uses retrieval-augmented generation to surface relevant store knowledge and policies.
- **LLM provider abstraction:** Supports pluggable LLM providers behind a unified interface.
- **Customer support agent with human handoff:** Automated support agent capable of escalating conversations to human agents when needed.
